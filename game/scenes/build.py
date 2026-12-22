"""The workshop scene: build the rocket where it will stand.

The workshop IS the launch pad. The same renderer draws the same home world;
the camera sits at the pad at exactly `BuilderUI.cell_px` pixels per grid
cell, placed so the bottom centre of the build grid is the pad's ground point.
The rocket is one GPU sprite drawn under the (mostly transparent) UI grid, lit
by the same sun that will light it in flight.

    mouse / keys -> BuilderUI.handle_event -> BuilderAction -> BuildScene._apply -> RocketDesign
    RocketDesign -> stats(), validate()    -> BuilderState   -> BuilderUI.draw

    left click      pick a part on the sprue, place it on the grid, press a button
    right click     remove the part under the cursor (off the grid: put the held part away)
    1-9, 0          pick one of the first sprue's parts; Shift + 1-9 the second sprue's
    M               mirror symmetry on / off (parts are placed and removed in pairs across the centreline)
    G               the next free-flight goal to be timed against (saved in progress.json)
    Tab             roll a new name
    Enter           LAUNCH
    Esc             put the held part away (with nothing held, the App offers the menu: Esc again goes there)
    MENU button     back to the menu (shown when there is a menu scene)

On a pad (build_pad.py): the left stick moves a pointer, Cross / A clicks,
Circle / B removes a part or puts the held one away, L1 / R1 step through the
parts; mirror, the next goal, a new name and LAUNCH (R2 / RT pulled fully) have
their own buttons (the "workshop" actions in game/input).

LAUNCH does not cut: the panels slide off the edges (BuilderUI.reveal) while
the camera pulls back to the very framing the flight scene starts with, then
the scenes swap unseen. Arriving, they slide in as the camera settles.

The rocket being built is `app.session.design`, so it survives the trip to a
flight and back, and it is written to saves/last_design.json on every change.
Its generated name lives in `app.session.name` (game/content/names.py).

The editing rules (placement, mirror symmetry) are pure functions in
build_edit.py; the parts list, where each warning points and the goal rows are
in build_info.py. Numbers are in game/scenes/tuning.py (BUILD_*); wording in
game/content/strings.py.
"""
from __future__ import annotations

import math
from typing import Any

import pygame

from game import art, config, theme
from game.audio import AudioState
from game.content import Discoveries, strings
from game.input import bindings as input_bindings
from game.render import Camera, Renderer, sun_shade
from game.scenes import build_edit as edit
from game.scenes import build_info as info
from game.scenes.build_pad import BuildPad
from game.scenes import flight_view as view
from game.scenes import key_text
from game.scenes import tuning
from game.scenes.base import BaseScene
from game.scenes.flight_camera import FlightCamera
from game.scenes.session import Session
from game.sim import RocketDesign, World, generate_system, starter_designs
from game.sim import parts as parts_catalog
from game.ui import BuilderAction, BuilderState, BuilderUI
from game.ui.draw import blit_alpha

Frame = tuple[float, float, float, float]       # camera x, y, zoom, rotation
GRID_FOOT = (config.GRID_W * 0.5, 0.0)          # the grid point that sits on the pad's ground point


# ============================================================================
# Small pure helpers
# ============================================================================
part_infos = info.part_infos          # the palette (kept importable from here)


def _smooth(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _blend(a: Frame, b: Frame, k: float) -> Frame:
    """Between two camera framings: position and rotation linearly, zoom by ratio."""
    zoom = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * k)
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, zoom, a[3] + (b[3] - a[3]) * k)


class BuildScene(BaseScene):
    """Build, name and launch a rocket."""

    name = "build"

    # ------------------------------------------------------------------ set-up
    def enter(self, app: Any, design: RocketDesign | str | None = None, seed: int | None = None,
              from_flight: bool = False, **_unused: Any) -> None:
        """
        design       a RocketDesign (the flight scene's B key passes the one it flew), a starter
                     design name, or None for the rocket already on the workbench
        seed         solar-system seed, default config.DEFAULT_SEED
        from_flight  True when arriving from a flight: a match strikes
        """
        super().enter(app)
        self.renderer: Renderer = app.renderer
        self.audio = app.audio
        self.size: tuple[int, int] = (int(app.size[0]), int(app.size[1]))
        self.session: Session = getattr(app, "session", None) or Session.start()
        self.system = generate_system(config.DEFAULT_SEED if seed is None else int(seed))
        self.discoveries = Discoveries(self.system)
        self.discoveries.load(self.session.awake)               # the same sky the flight scene will show
        for body in self.system.bodies:
            if not body.is_star and body.landable:
                self.renderer.set_terrain(body.id, body.terrain)

        self.builder = BuilderUI(self.size, art.part_icon, labels=strings.BUILDER_LABELS or None)
        self.builder.set_keys(input_bindings.of(app).context_keys("workshop"))     # its keys, from the bindings
        self.set_parts()
        self.builder.menu_enabled = bool(getattr(app, "has_scene", lambda _n: False)("menu"))
        self.sprites = view.SpriteCache(self.renderer)
        self.sprites.pad()

        if isinstance(design, RocketDesign):
            self.design = self.session.adopt(design.copy(), save=False)
        elif isinstance(design, str):
            from game.scenes.flight import pick_design          # one place knows the starter names
            self.design = self.session.adopt(pick_design(design), save=False)
            self.session.borrowed = True        # `--design NAME`: shown, but not the player's until it is edited
        else:
            self.design = self.session.current_design()

        self.state = BuilderState(designs=list(starter_designs()))
        self.selected: str | None = None                # part id held by the cursor
        self.hover: tuple[int, int] | None = None       # footprint origin under the cursor (from the UI)
        self.symmetry = self.session.mirror             # as the player left it (it outlives the scene)
        self._quiet_cell: tuple[int, int] | None = None     # a part was just placed here: no "blocked" shout
        self._ghosts: dict[tuple, pygame.Surface] = {}
        self._save_warned = False
        self.pad = BuildPad(self)                       # a pad's pointer and buttons

        # camera: settle from the flight scene's pad framing onto the grid
        self.cam = Camera(size=self.size)
        self._pad_pos = view.pad_position(self.system, 0.0)
        self._work = self._workshop_frame()
        self._anchor_pos = self._pad_pos                    # where GRID_FOOT is drawn ...
        self._anchor_angle = self.system.pad_angle          # ... and which way the nose points
        far, _, _ = self._flight_frame()
        self._ease_from, self._ease_to = far, self._work
        self._ease_time, self._ease_span = 0.0, tuning.BUILD_EASE_IN
        self._launching = False
        self._launch_pos, self._launch_angle = self._pad_pos, self._anchor_angle
        self._ui_alpha = 0.0
        self._flash = tuning.BUILD_FLASH if from_flight else 0.0
        if from_flight:
            self.audio.play("relight", 0.7)
        self._set_camera(far)
        self._refresh()
        self._refresh_goals()

    def exit(self) -> None:
        """Keep the design (unless it is a borrowed `--preset` / `--design` rocket), free the GPU sprites."""
        self.session.save_design()
        self.sprites.release()

    def notify(self, text: str, kind: str = "info") -> None:
        """A message from the App (for example "screenshot saved"), shown as a one-line note."""
        self._say(text)

    def set_parts(self) -> None:
        """Give the sprue its parts, their descriptions naming the keys of the device in use (build_pad.py
        calls it again when the device changes)."""
        self.builder.set_parts(info.part_infos(lambda text: key_text.fill(self.app, text)))

    # ------------------------------------------------------------------ camera
    def _workshop_frame(self) -> Frame:
        """The framing that puts the pad's ground point under the build grid's bottom centre, one cell per cell."""
        zoom = self.builder.cell_px / config.CELL_M
        rotation = self.system.pad_angle - math.pi * 0.5
        sx, sy = self.builder.grid_to_screen(*GRID_FOOT)
        w, h = self.size
        rx, ry = (sx - w * 0.5) / zoom, (h * 0.5 - sy) / zoom       # the pad point, in camera axes
        c, s = math.cos(rotation), math.sin(rotation)
        px, py = self._pad_pos
        return (px - (rx * c - ry * s), py - (rx * s + ry * c), zoom, rotation)

    def _flight_frame(self) -> tuple[Frame, tuple[float, float], float]:
        """What the flight scene will show first: its camera, and where GRID_FOOT and the nose end up.

        Found by standing the rocket on the pad in a throwaway World, exactly as
        the flight scene does. A design that cannot stand yet borrows the Starter.
        """
        for design in (self.design, starter_designs()["Starter"]):
            try:
                if not design.validate()[0]:
                    continue
                world = World(self.system, design)
                camera = FlightCamera(self.size)
                camera.update(0.0, world)
            except Exception:  # noqa: BLE001 - a strange half-built design must not break the workshop
                continue
            v = world.vessel
            bx, by = v.body.position_at(world.time)
            lx, ly = v.grid_to_local(*GRID_FOOT)
            cam = camera.camera
            return (cam.x, cam.y, cam.zoom, cam.rotation), (bx + lx, by + ly), v.angle
        return self._work, self._pad_pos, self.system.pad_angle

    def _set_camera(self, frame: Frame) -> None:
        self.cam.x, self.cam.y, self.cam.zoom, self.cam.rotation = frame

    # ------------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        """Mouse and keys go to the builder UI; what it answers is applied to the design."""
        if self._launching:
            return
        if self.pad.handle_event(event):
            return                                      # a pad's pointer and buttons (build_pad.py)
        if input_bindings.of(self.app).pressed(event, "workshop") == "rename":
            self._apply(BuilderAction("reroll_name"))
            return
        action = self.builder.handle_event(event)
        if action is not None:
            self._apply(action)

    def on_escape(self) -> bool:
        """Esc puts the held part away. Returns False when nothing is held: the App then offers the menu."""
        if self._launching or self.selected is None:
            return False
        self.selected = None
        return True

    def _apply(self, action: BuilderAction) -> None:
        """Carry out one thing the player asked for."""
        kind = action.kind
        if kind == "hover":
            self.hover = (action.gx, action.gy) if action.gx is not None and action.gy is not None else None
            if self.hover != self._quiet_cell:
                self._quiet_cell = None
        elif kind == "select_part":
            self.selected = action.part_id
            self._quiet_cell = None
            self.audio.play("click")
        elif kind == "place" and action.part_id and action.gx is not None and action.gy is not None:
            self._place(action.part_id, action.gx, action.gy)
        elif kind == "remove" and action.gx is not None and action.gy is not None:
            self._remove(action.gx, action.gy)
        elif kind == "toggle_symmetry":
            self.symmetry = self.session.mirror = not self.symmetry
            self.audio.play("click")
        elif kind == "reroll_name":
            self._say(strings.BUILD_RENAMED.format(name=self.session.name.reroll(self.session.rng)))
            self.audio.play("click")
            self._refresh()
            self._save()
        elif kind == "clear":
            if self.design.parts:
                self.design.parts.clear()
                self.session.name.rename(self.session.rng)
                self._say(strings.BUILD_CLEARED)
                self.audio.play("remove")
                self._changed()
        elif kind == "load_design" and action.name:
            self._load(action.name)
        elif kind == "launch":
            self._begin_launch()
        elif kind == "pick_goal" and action.name:
            self.session.goal_id = action.name
            self.session.save_progress()
            self.audio.play("click")
            self._refresh_goals()
        elif kind == "menu" and self.app is not None and self.builder.menu_enabled:
            self.audio.play("click")
            self.app.switch("menu", seed=self.system.seed)       # the same worlds, as Esc keeps them

    # ----------------------------------------------------------------- editing
    def _place(self, part_id: str, gx: int, gy: int) -> None:
        if not edit.place(self.design, part_id, gx, gy, self.symmetry):
            self.audio.play("error")            # the footprint already shows the reason
            return
        self._quiet_cell = (gx, gy)
        self.audio.play("place")
        self._changed()

    def _remove(self, gx: int, gy: int) -> None:
        if not edit.remove(self.design, gx, gy, self.symmetry):
            if self.selected is not None:       # a right click on empty grid puts the held part away
                self.selected = None
            return
        self._quiet_cell = None
        self.audio.play("remove")
        self._changed()

    def _load(self, name: str) -> None:
        starters = starter_designs()
        if name not in starters:
            return
        self.design.parts[:] = starters[name].parts
        self.session.name.rename(self.session.rng)
        self._say(strings.BUILD_LOADED.format(design=name, name=self.session.name.full))
        self.audio.play("place")
        self._changed()

    def _changed(self) -> None:
        """The design was edited: maybe a new mark number, fresh stats, save."""
        if self.session.name.note_edit(self.design.signature()):
            self._say(strings.BUILD_NEW_MARK.format(name=self.session.name.full))
        self._refresh()
        self._save()

    def _save(self) -> None:
        self.session.borrowed = False           # an edit or a new name makes the rocket the player's own
        if not self.session.save_design() and not self._save_warned:
            self._save_warned = True            # say it once; the game carries on without the file
            self._say(strings.BUILD_SAVE_FAILED.format(error=self.session.store.last_error))

    def _refresh(self) -> None:
        """Recompute everything the panels show about the design (called on change, not per frame)."""
        design, st = self.design, self.state
        design.name = st.design_name = self.session.name.full
        if design.parts:
            stats = design.stats(self.system.home)
            st.wet_mass, st.twr, st.delta_v = stats.wet_mass, stats.twr, stats.delta_v
            st.height_m, st.stage_count = stats.height_m, stats.stage_count
            st.warnings = list(stats.warnings)
            st.com, st.cop = stats.com, stats.cop
            st.thrust = edit.thrust_point(design, stats)
            self.builder.set_note_targets(info.warning_targets(design, stats, st.thrust))
        else:
            st.wet_mass = st.twr = st.delta_v = st.height_m = st.stage_count = None
            st.warnings = []
            st.com = st.cop = st.thrust = None
            self.builder.set_note_targets([])
        ok, reason = design.validate()
        st.launch_ok, st.launch_reason = ok, ("" if ok else reason)

    def _refresh_goals(self) -> None:
        """The goal picker on the decal sheet: what can be timed now, the par, the player's best."""
        names = {b.id: b.name for b in self.system.bodies}
        rows, chosen = info.goal_rows(self.session.records, self.session.goal_id,
                                      info.asleep(self.system, self.discoveries), names, self.system.home.id)
        self.builder.set_goals(rows, chosen)

    # ------------------------------------------------------------------ launch
    def _begin_launch(self) -> None:
        """LAUNCH: check the design, then ease the camera back to the flight framing."""
        ok, reason = self.design.validate()
        if not ok:
            self.audio.play("error")
            self._say(reason)
            return
        self.session.adopt(self.design)
        frame, pos, angle = self._flight_frame()
        self._ease_from = (self.cam.x, self.cam.y, self.cam.zoom, self.cam.rotation)
        self._ease_to = frame
        self._launch_pos, self._launch_angle = pos, angle
        self._ease_time, self._ease_span = 0.0, tuning.BUILD_EASE_OUT
        self._launching = True
        self.selected = None
        self.hover = None
        self.audio.play("click")

    # ------------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        """Camera ease, small animations, the quiet workshop hum."""
        self.session.clock += dt
        if not self._launching:
            self.pad.update(dt)
        self.builder.update(dt)
        self._flash = max(0.0, self._flash - tuning.FLASH_DECAY * dt)
        self._ease_time = min(self._ease_span, self._ease_time + dt)
        t = self._ease_time / self._ease_span if self._ease_span > 0.0 else 1.0      # a span of 0 is a plain cut
        k = _smooth(t)
        self._set_camera(_blend(self._ease_from, self._ease_to, k))
        if self._launching:
            self._ui_alpha = max(0.0, 1.0 - 4.0 * t)            # the panels are gone before the camera has moved far
            px, py = self._pad_pos
            self._anchor_pos = (px + (self._launch_pos[0] - px) * k, py + (self._launch_pos[1] - py) * k)
            self._anchor_angle = self.system.pad_angle + (self._launch_angle - self.system.pad_angle) * k
            if t >= 1.0 and self.app is not None:
                self.app.switch("flight", design=self.design, intro=True, seed=self.system.seed)
                return
        else:
            self._ui_alpha = _smooth((t - 0.35) / 0.65)         # ... and arrive once the rocket is nearly in place
        self.audio.update(dt, AudioState())

    @property
    def settled(self) -> bool:
        """Is the camera resting on the grid (so things drawn on the grid line up with the rocket)?"""
        return not self._launching and self._ease_time >= self._ease_span

    # -------------------------------------------------------------------- draw
    def draw(self, renderer: Renderer, ui: pygame.Surface) -> None:
        """The pad and the rocket on the GPU, the workshop panels on the UI surface."""
        system = self.system
        t = 0.0                                             # the pad as a new flight will find it
        cam = self.cam
        sun = system.root.position_at(t)
        renderer.shake = (0.0, 0.0)
        renderer.flash = self._flash
        renderer.begin_frame(cam, self.session.clock, sun)
        renderer.draw_background()
        view.draw_bodies(renderer, cam, system, t)
        occluders = [(b.position_at(t), b.radius) for b in system.bodies if not b.is_star]
        shade = max(tuning.SHADE_MIN, sun_shade(view.pad_position(system, t, 4.0), sun, occluders))
        view.draw_pad(renderer, self.sprites, system, t, cam.zoom, shade)
        sprite = self.sprites.design(self.design)
        if sprite is not None:
            view.draw_craft(renderer, sprite, self._anchor_pos, self._anchor_angle, GRID_FOOT, 1.0, shade)

        if self._ui_alpha > 0.004:                         # the panels slide in from the edges (and out on LAUNCH)
            self.builder.reveal = self._ui_alpha
            self._draw_ui(ui)
        renderer.end_frame(ui)

    def _draw_ui(self, surface: pygame.Surface) -> None:
        st = self.state
        st.selected_part = self.selected
        st.symmetry = self.symmetry
        st.hover = st.hover_mirror = st.hover_size = None
        st.hover_ok, st.hover_note = True, ""
        snapped: list[tuple[int, int, bool]] = []           # ghosts to draw on the grid: gx, gy, can it go there
        settled = self.settled      # while the camera eases, the rocket is not under the grid yet
        if settled and self.hover is not None and self.hover != self._quiet_cell:
            gx, gy = self.hover
            if self.selected is not None:
                ok, why = self.design.can_place(self.selected, gx, gy)
                st.hover, st.hover_ok, st.hover_note = (gx, gy), ok, ("" if ok else why)
                snapped.append((gx, gy, ok))
                twin = edit.mirror_gx(self.selected, gx) if self.symmetry else None
                if twin is not None:
                    st.hover_mirror = (twin, gy)
                    snapped.append((twin, gy, ok and self.design.can_place(self.selected, twin, gy)[0]))
            else:
                part = self.design.part_at(gx, gy)          # nothing held: outline what a right click would remove
                if part is not None:
                    st.hover, st.hover_size = (part.gx, part.gy), (part.pdef.width, part.pdef.height)
        for gx, gy, ok in snapped:
            self._draw_ghost(surface, gx, gy, ok)
        markers = (st.com, st.cop, st.thrust)
        if not settled:
            st.com = st.cop = st.thrust = None              # they would float beside the moving rocket
        self.builder.draw(surface, st)
        st.com, st.cop, st.thrust = markers

    # ------------------------------------------------------------------ ghosts
    def _ghost(self, part_id: str, flip: bool, cell_px: int) -> pygame.Surface:
        """A lit picture of one part at `cell_px` pixels per cell (cached)."""
        key = (part_id, flip, cell_px, theme.ACTIVE)
        hit = self._ghosts.get(key)
        if hit is None:
            hit = self._ghosts[key] = art.lit_preview(art.render_part(part_id, cell_px, flip))
        return hit

    def _draw_ghost(self, surface: pygame.Surface, gx: int, gy: int, ok: bool) -> None:
        """The held part, drawn where it would go (fainter where it cannot)."""
        part_id = self.selected
        if part_id is None:
            return
        d = parts_catalog.CATALOG[part_id]
        ghost = self._ghost(part_id, edit.ghost_flip(self.design, part_id, gx, gy), self.builder.cell_px)
        x, y = self.builder.grid_to_screen(gx, gy + d.height)
        blit_alpha(surface, ghost, (int(round(x)), int(round(y))), tuning.BUILD_GHOST_ALPHA[0 if ok else 1])

    # ------------------------------------------------------------------- notes
    def _say(self, text: str) -> None:
        """Show a one-line message under the name label for a few seconds."""
        if text:
            self.builder.notify(text, tuning.BUILD_NOTE_SECONDS)
