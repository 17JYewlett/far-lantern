"""The flight scene: fly the rocket.

This file is the wiring. It owns a `World` and passes values between the
modules, which never talk to each other directly:

    keys / wheel   -> vessel.input_*, world.stage(), world.set_warp(), camera
    world.step     -> SimEvents -> flight_effects.EventReactions (particles, sound, toasts, the hook)
                                -> flight_report.FlightReport (telemetry, slow motion, the report card)
    world          -> hud_feed -> HudState, AudioState, LanternInput
    world          -> flight_view (worlds, trajectory, sprites) -> Renderer

What outlives the scene (the design and its name, the logbook, which worlds are
awake) is in `app.session` (session.py).

Helpers, one job each: flight_controls.py, flight_camera.py, flight_view.py,
flight_effects.py, flight_report.py, hud_feed.py, presets.py; numbers in
tuning.py. See README.md in this folder (it lists the controls).
"""
from __future__ import annotations

from typing import Any

import math

import pygame

from game import config
from game.content import Discoveries, LanternFlame, strings
from game.content import tuning as content_tuning
from game.input import device as input_device
from game.render import ParticleSystem, Renderer, sun_shade
from game.scenes import flight_view as view
from game.scenes import hud_feed, key_text, presets, tuning
from game.scenes.base import BaseScene
from game.scenes.flight_callouts import FlightSteps
from game.scenes.flight_camera import FlightCamera
from game.scenes.flight_controls import FlightControls
from game.scenes.flight_effects import EventReactions, ScreenFeel, say
from game.scenes.flight_nudges import CoastNudge
from game.scenes.flight_report import FlightReport
from game.scenes.session import Session
from game.sim import RocketDesign, World, generate_system, starter_designs
from game.sim.system_gen import SYSTEM as _HOME_SYSTEM
from game.sim.events import SimEvent
from game.ui import Hud, HudState


# Rumble and the exhaust's shape measure the air against Earth's (the Solar System's home world) on every
# world, so the thin air of Red Dust's Mars reads as thin rather than as a full home atmosphere.
AIR_REFERENCE = next(spec.atmo_density for spec in _HOME_SYSTEM if spec.home)


def pick_design(design: RocketDesign | str | None, fallback: str = "Starter") -> RocketDesign:
    """A RocketDesign from a design object, a starter name (any case) or None."""
    if isinstance(design, RocketDesign):
        return design.copy()
    starters = starter_designs()
    wanted = (design or fallback).strip().lower()
    for name, value in starters.items():
        if name.lower() == wanted:
            return value
    raise ValueError(f"unknown design {design!r}; starter designs are: {', '.join(starters)}")


class FlightScene(BaseScene):
    """Fly a design from the pad (or from a preset situation)."""

    name = "flight"
    director: Any = None                # story mode's StoryDirector (game/scenes/story_director.py), else None

    # ------------------------------------------------------------------ set-up
    def enter(self, app: Any, preset: str | None = "pad", design: RocketDesign | str | None = None,
              seed: int | None = None, intro: bool = False, director: Any = None, **_unused: Any) -> None:
        """
        preset  one of presets.PRESET_NAMES (None means "pad")
        design  a RocketDesign (from the workshop), a starter design name, or None: the rocket on the
                workbench for the pad, the preset's own default otherwise
        seed    solar-system seed, default config.DEFAULT_SEED
        intro   True when arriving from the workshop: the HUD fades in instead of popping
        director  story mode (story_director.StoryDirector): it builds the world, runs the flight and
                draws its overlay through the hooks below; None for free flight
        """
        super().enter(app)
        preset = preset or "pad"
        self.director = director
        self.renderer: Renderer = app.renderer
        self.audio = app.audio
        size = app.size
        self.session: Session = (director.session if director is not None
                                 else getattr(app, "session", None) or Session.start())
        self.system = generate_system(config.DEFAULT_SEED if seed is None else int(seed))
        if design is None and preset == "pad":
            self.design = self.session.current_design().copy()
        else:
            self.design = pick_design(design, presets.default_design(preset))
            if self.session.design is None or self.session.design.signature() != self.design.signature():
                self.session.adopt(self.design.copy(), save=False)      # B takes this rocket to the workshop
                self.session.borrowed = True      # ... but it is not the player's: their saved rocket is kept
        self.design.name = self.session.name.full
        self.world = World(self.system, self.design)
        if director is not None:        # story mode: the story's system, time of day and ready-made rocket
            self.world = director.build_world()
            self.system, self.design = self.world.system, self.world.vessel.design.copy()

        self.cam = FlightCamera(size)
        self.sprites = view.SpriteCache(self.renderer)
        self.particles = ParticleSystem(seed=2)
        self.hud = Hud(size, labels=strings.HUD_LABELS or None)
        self.hud_state = HudState()
        self.feel = ScreenFeel()
        self.discoveries = Discoveries(self.system)
        self.discoveries.load(self.session.awake)       # worlds woken on earlier flights stay awake
        self.lantern: LanternFlame | None = None
        if config.HOOK_LANTERN:
            self.lantern = LanternFlame(ParticleSystem(content_tuning.LANTERN_CAPACITY, seed=4),
                                        ParticleSystem(4, seed=5),
                                        reference_gravity=self.system.home.surface_gravity)
        self.reactions = EventReactions(self)
        self.controls = FlightControls(self)
        self.report = FlightReport(self)
        self.autopilot: Any = None
        self.pending_events: list[SimEvent] = []     # events to play next frame (presets use this)

        self.throttle = 0.0
        self.steer = 0.0
        self.hud_visible = True
        self.hud_note = 0.0             # seconds left of the "H brings it back" line after H hid the HUD
        self.hints_on = self.session.flights < tuning.HINT_FLIGHTS     # key hints: the first few flights of a run
        self.hints_pinned = False       # K asked for the key hints: they stay up (map view too) until K again
        self.crash_keys_hidden = False  # K after a crash put the crash keys away (F1 still works for both)
        self.hint_clock = 0.0           # real seconds off the ground: the hints fold away after HINT_FOLD_SECONDS
        self.flights = 0                # restarts so far in this scene
        self.liftoffs = 0
        self.mission_start: float | None = None
        self.icon_scale = 1.0           # how much the vessel is enlarged on screen right now
        self.icon_anchor = self.world.vessel.com_grid()     # grid point the enlarged icon grows around
        self._warned_escape = False
        self._warned_high = False       # "High enough! X now" has been said this flight
        self._met: set[str] = set()     # moons the "on course to meet" toast has named this flight
        self._stage_wait = 0.0          # seconds a dry stage has been carried with the throttle open
        self._hud_note_pill: pygame.Surface | None = None
        self._primed: set[tuple[str, str]] = set()
        self._hud_alpha = 0.0 if intro else 1.0      # the HUD slides in when arriving from the workshop
        self._card_cover = 0.0          # 0..1: the HUD slides off its edges while the flight card is up (the page has the floor)
        self._opening_alpha = 0.0       # the single pulsing "Space" hint before the first liftoff
        self._opening_hint: pygame.Surface | None = None
        self.steps = FlightSteps()      # ... and free flight's next step after it, on the same plate (flight_callouts.py)
        self.coast = CoastNudge()       # ". hurries time, , slows it", once a flight (flight_nudges.py)
        self.prime_title(strings.TITLE, strings.TITLE_SUB)

        for body in self.system.bodies:
            if not body.is_star and body.landable:
                self.renderer.set_terrain(body.id, body.terrain)
        self.sprites.pad(view.has_base(self.system))     # bake it now: on first use mid-flight it cost a 0.2 s hitch
        presets.apply(self, preset)
        if director is not None:
            director.attach(self)       # the story clock, the countdown, the leak (before the record begins)
        self.steps.begin(self)          # the run's first free flight from the pad teaches the climb
        self.report.begin()             # the preset may have moved the vessel: start the record from here
        if preset == "pad" and director is None and not self._opening():
            # (while the SPACE call-out greets the flight it is the only thing said: the name waits for later)
            self.hud.toast(strings.ON_PAD.format(name=self.design.name), "info", 4.0)

    @property
    def title_shown(self) -> bool:
        """Has the game's title had its moment this run? (Kept in the session so it shows once.)"""
        return self.session.title_shown

    @title_shown.setter
    def title_shown(self, value: bool) -> None:
        self.session.title_shown = bool(value)

    @property
    def _clock(self) -> float:
        """Real seconds since the game started (drives clouds and twinkle; shared by every scene)."""
        return self.session.clock

    def settle(self) -> None:
        """Snap everything that eases (camera, HUD numbers, flame) after the vessel was teleported."""
        self.particles.clear()
        self.cam.snap()
        self.cam.update(0.0, self.world)
        self.hud.snap()
        v = self.world.vessel
        self.throttle = v.input_throttle
        if self.lantern is not None:
            feel = hud_feed.lantern_input(self.world)
            if not v.landed:                          # the sim's felt acceleration is stale after a teleport
                feel.felt_forward = v.thrust_now / v.mass if v.mass > 0.0 else 0.0
                feel.felt_left = 0.0
            self.lantern.settle(feel)
        self._update_icon_scale()
        self.prime_title(v.body.name, strings.AWAKEN_TITLE_SUB)

    def prime_title(self, text: str, sub: str = "") -> None:
        """Bake a big title ahead of time (it costs tens of milliseconds) so showing it later does not hitch."""
        key = (text, sub)
        if key in self._primed:
            return
        self._primed.add(key)
        self.hud.prime_title(text, sub)     # bakes the title only: the live readouts keep their values

    def exit(self) -> None:
        """Hand what should outlive the scene to the session, free the GPU sprites, fade the sound out."""
        self.report.close()
        self.world.time_scale = 1.0
        self.session.awake = self.discoveries.to_dict()
        self.session.save_progress()
        self.sprites.release()
        self.audio.stop_all()
        if self.director is not None:
            self.director.exit()

    def notify(self, text: str, kind: str = "info") -> None:
        """A message from the App (for example "screenshot saved"), shown as a toast; its key words are the
        device's. It answers something the player just did (Esc, F12, plugging a pad in), so it comes up at
        once, ahead of any toast waiting its turn."""
        self.hud.toast(key_text.fill(self.app, text), kind, 3.0, now=True)

    # ------------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        """Keys and the mouse wheel: see flight_controls.py. A report card on screen gets first refusal."""
        if self.director is not None and self.director.handle_event(event):
            return                      # a key the story uses (its hint card, keys held while the crew fly)
        if self.report.handle_event(event):
            return                      # the card's own keys ("flight_card" actions) come first
        self.controls.handle_event(event)

    def on_escape(self) -> bool:
        """Esc: put a celebration card away rather than quit. Returns True if Esc was used up."""
        if self.director is not None:
            return self.director.on_escape()          # story mode: no report card to put away
        return self.report.on_escape()

    def to_workshop(self) -> None:
        """B: back to the workshop with the rocket that was launched (not what is left of it)."""
        if self.app is not None and self.app.has_scene("build"):
            self.app.switch("build", design=self.design, from_flight=True, seed=self.system.seed)

    def take_over(self) -> None:
        """The player touched the controls: the autopilot (if any) lets go."""
        if self.autopilot is not None:
            self.autopilot = None
            say(self, "autopilot", strings.AUTOPILOT_OFF, "info", 2.5)

    def restart(self) -> None:
        """Strike a match: the same design, back on the pad."""
        self.report.close()             # the logbook keeps what the flight being abandoned achieved
        self.world.load_design(self.design)
        self.report.begin()
        self.particles.clear()
        self.autopilot = None
        self.throttle = 0.0
        self.mission_start = None
        self._warned_escape = False
        self._warned_high = False
        self._met.clear()
        self._stage_wait = 0.0
        self.hint_clock = 0.0
        self.crash_keys_hidden = False
        self.cam.map_mode = False       # back on the pad means looking at the pad
        self.flights += 1
        if self.session.flights >= tuning.HINT_FLIGHTS and not self.hints_pinned:
            self.hints_on = False
        self.steps.begin(self)
        self.coast.reset()
        if self.lantern is not None:
            self.lantern.relight()
        self.audio.play("relight")
        self.hud.clear_toasts()
        say(self, "restart", strings.RESTART, "info", 3.0)

    # ------------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        """One frame of game logic: input, sim step, events, particles, camera, HUD, flame, sound."""
        self.session.clock += dt
        self.controls.update(dt)
        world = self.world
        v = world.vessel

        if self.autopilot is not None:
            if self.autopilot.done:
                self.autopilot = None
                say(self, "autopilot", strings.AUTOPILOT_DONE, "info", 3.0)
            else:
                self.autopilot.update(dt * world.warp)
            self.throttle = v.input_throttle
        else:
            v.input_throttle = self.throttle
        v.input_steer = self.steer

        before = world.time
        world.step(dt)
        sim_dt = world.time - before

        events = self.pending_events + world.drain_events()
        self.pending_events = []
        self.reactions.handle_all(events)
        self.report.handle(events)
        if self.director is not None and self.director.update(dt, sim_dt, events):
            return                      # the story moved on to its next beat: this scene has been left
        for found in self.discoveries.update(dt):
            self.reactions.announce(found)
        v = world.vessel
        self._high_enough_hint()
        self._escape_hint()
        self._meet_hint()
        self.steps.update(self, dt)     # free flight's next step, on a plate pointed at the rocket
        self.coast.update(self, dt, say)
        self._stage_reminder(dt)
        self.report.update(dt)
        self.hud_note = max(0.0, self.hud_note - dt)
        if not v.landed:
            self.hint_clock += dt

        self.cam.update(dt, world)
        self._update_icon_scale()
        self._feed_exhaust(sim_dt)
        gravity = hud_feed.local_gravity(world)
        radius = max(v.radius(), 1e-6)
        self.particles.update(sim_dt, (-gravity * v.x / radius, -gravity * v.y / radius),
                              ground=(0.0, 0.0, v.body.surface_radius(v.up_angle())))

        air = min(1.0, v.air_density / max(AIR_REFERENCE, 1e-9))
        self.feel.rumble = 0.0 if v.destroyed else v.throttle * (0.35 + 0.65 * air)
        self.feel.update(dt)
        self.hud.update(dt)
        self._hud_alpha = min(1.0, self._hud_alpha + dt / max(tuning.HUD_FADE_IN, 1e-6))
        step = dt / max(tuning.HUD_CARD_SLIDE, 1e-6)
        self._card_cover = (min(1.0, self._card_cover + step) if self.report.showing
                            else max(0.0, self._card_cover - step))
        target = 1.0 if self._opening() else 0.0
        self._opening_alpha += (target - self._opening_alpha) * min(1.0, dt * 6.0)
        if self.lantern is not None:
            self.lantern.update(dt, tuple(self.hud.lantern_rect), hud_feed.lantern_input(world, candle=self.report.candle))
        self.audio.update(dt, hud_feed.audio_state(world))

    def _update_icon_scale(self) -> None:
        """The vessel becomes an icon when zoomed out: smaller on the map than beside a world that fills the view.

        The icon grows around `icon_anchor`, a grid point on the hull's axis: the
        foot while standing on the ground (so an enlarged rocket still stands ON
        the world, not half inside it), sliding to the centre of mass as it climbs.
        """
        v = self.world.vessel
        w, h = self.design_size_m()
        small, large = tuning.VESSEL_MIN_PX
        body_px = v.body.radius * self.cam.camera.zoom
        min_px = max(small, min(large, body_px * tuning.VESSEL_ICON_BODY_FRACTION))
        self.icon_scale = k = self.cam.icon_scale(max(w, h), min_px)
        com_gx, com_gy = v.com_grid()
        foot_gy = v.design.bounds()[1]
        climb = max(0.0, min(1.0, v.altitude() / max(h * k, 1e-6))) if k > 1.0 else 1.0
        self.icon_anchor = (com_gx, foot_gy + (com_gy - foot_gy) * climb)

    def design_size_m(self) -> tuple[float, float]:
        """(width, height) in metres of what is left of the vessel."""
        x0, y0, x1, y1 = self.world.vessel.design.bounds()
        return (max(x1 - x0, 1) * config.CELL_M, max(y1 - y0, 1) * config.CELL_M)

    def _escape_hint(self) -> None:
        """A first-time player who just holds the throttle leaves the home world for good: say so once."""
        world = self.world
        v = world.vessel
        if self._warned_escape or v.landed or v.destroyed or v.throttle <= 0.0:
            return
        if v.body is self.system.home and world.situation() == "escaping":
            patches = world.predict()
            if patches and patches[0].end == "encounter":
                return                                # on the way to a moon: that is a plan, not a mistake
            # (only the path round the home world counts: a meeting after it has been left is no plan)
            self._warned_escape = True
            say(self, "escaping", strings.ESCAPING.format(body=v.body.name), "warn", 6.0)

    def _high_enough_hint(self) -> None:
        """A climb still burning when its high point is already plenty is about to run away: say how an
        orbit is made (X now, then burn flat at the top), once per flight, round the home world only."""
        world = self.world
        v = world.vessel
        if self._warned_high or self._warned_escape or v.landed or v.destroyed or v.throttle <= 0.0:
            return
        home = self.system.home
        if v.body is not home or world.situation() not in ("flying", "suborbital"):
            return
        ap, _pe = world.apsides()
        if ap > home.low_orbit_altitude * tuning.HIGH_ENOUGH_ORBITS:
            self._warned_high = True
            say(self, "high_enough", strings.HIGH_ENOUGH, "info", 5.0)

    def _meet_hint(self) -> None:
        """A burn has just put the path through a moon's pull: say so once per moon, so the player can stop.

        Only from an orbit (a transfer burn). A straight-up climb sweeps its high
        point past a moon for a fraction of a second on the way to escaping, and
        "on course to meet" would then sit beside "leaving for good".
        """
        world = self.world
        v = world.vessel
        if v.landed or v.destroyed or v.throttle <= 0.0 or world.situation() != "orbiting":
            return
        patches = world.predict()
        if not patches or patches[0].end != "encounter":
            return
        target = patches[0].next_body_id
        if not target or target in self._met:
            return
        self._met.add(target)
        say(self, "meet", strings.MEET_AHEAD.format(body=self.system.get(target).name), "good", 4.0)
        self.audio.play("toast")

    def _stage_reminder(self, dt: float) -> None:
        """A dry stage carried with the throttle open and a full one waiting: say "Space" again every few seconds.

        The sim's `fuel_out` event gives one toast (flight_effects.py). Without
        this a hands-off player would coast on for good with nothing on screen.
        """
        v = self.world.vessel
        waiting = (not v.landed and not v.destroyed and not self.report.busy and v.stages_left > 0
                   and v.stage_fuel <= 0.0 and v.input_throttle > 0.0 and v.thrust_now <= 0.0)
        if not waiting:
            self._stage_wait = 0.0
            return
        self._stage_wait += dt
        if self._stage_wait >= tuning.STAGE_REMINDER_SECONDS:
            self._stage_wait = 0.0
            say(self, "fuel", strings.FUEL_OUT_STAGE, "warn", 4.0)

    def _feed_exhaust(self, sim_dt: float) -> None:
        """One plume per running engine. When the vessel is drawn as an enlarged icon the plume grows with it."""
        if sim_dt <= 0.0:
            return
        v = self.world.vessel
        plumes = v.plumes()
        if not plumes:
            return
        k = self.icon_scale
        zoom = self.cam.camera.zoom
        air = min(1.0, v.air_density / max(AIR_REFERENCE, 1e-9)) ** tuning.EXHAUST_AIR_POWER
        air = max(air, tuning.EXHAUST_AIR_FLOOR)
        ax, ay = v.grid_to_local(*self.icon_anchor)      # the point the icon grows around
        for p in plumes:
            size = p.size * k
            if size * zoom < tuning.EXHAUST_MIN_PX:
                continue
            x = ax + (p.x - ax) * k
            y = ay + (p.y - ay) * k
            self.particles.emit_exhaust(x, y, p.angle, v.vx, v.vy, p.power, air, size, sim_dt)

    # -------------------------------------------------------------------- draw
    def draw(self, renderer: Renderer, ui: pygame.Surface) -> None:
        """One frame of drawing, in the order from docs/ARCHITECTURE.md; ends with renderer.end_frame(ui)."""
        world = self.world
        system = self.system
        v = world.vessel
        t = world.time
        cam = self.cam.camera
        sun = system.root.position_at(t)

        self.feel.apply(renderer, cam.zoom)
        renderer.begin_frame(cam, self._clock, sun)
        renderer.draw_background()
        view.draw_orbit_rings(renderer, cam, system, t)
        bodies = view.draw_bodies(renderer, cam, system, t)
        markers = view.draw_trajectory(renderer, cam, world, max(self.cam.high, self.cam.wide))

        occluders = [(b.position_at(t), b.radius) for b in system.bodies if not b.is_star]
        view.draw_pad(renderer, self.sprites, system, t, cam.zoom,
                      shade=self._shade(view.pad_position(system, t, 4.0), sun, occluders))
        for body_id, angle in getattr(self.director, "base_sites", tuple)():
            view.draw_site_base(renderer, self.sprites, system, t, cam.zoom, body_id, angle,    # Io's camp
                                self._shade(view.site_position(system, t, body_id, angle), sun, occluders))
        self._draw_debris(renderer, sun, occluders)
        if not v.destroyed:
            sprite = self.sprites.design(v.design)
            view.draw_canopies(renderer, self.sprites, world, v.grid_to_local(*self.icon_anchor), self.icon_scale,
                               self._shade(v.world_position(t), sun, occluders))
            if sprite is not None:
                bx, by = v.body.position_at(t)
                lx, ly = v.grid_to_local(*self.icon_anchor)
                pos = (bx + lx, by + ly)
                thr = v.throttle
                glow = tuple(c * thr for c in tuning.ENGINE_GLOW)
                view.draw_craft(renderer, sprite, pos, v.angle, self.icon_anchor, self.icon_scale,
                                self._shade(pos, sun, occluders), glow)
        renderer.draw_particles(self.particles, origin=v.body.position_at(t))
        if self.director is not None:
            self.director.draw_world(renderer)        # story mode: the dust storm

        aside = self._card_cover                      # the flight card is the page now: the HUD slides off its edges
        if self.hud_visible and aside < 1.0:          # (whole pixels, no fade: the kit's pixels are on or off)
            settled = aside <= 0.0
            if self.lantern is not None and settled:  # the jar slides away with the strip: the flame goes first
                if self.lantern.backdrop is not None:
                    renderer.draw_particles(self.lantern.backdrop, space="screen")
                renderer.draw_particles(self.lantern.particles, space="screen")
            if settled:
                covered = self.hud.occupied()         # last frame's HUD: labels step out of its way
                view.draw_body_labels(ui, cam, bodies, covered)
                labels = view.draw_markers(ui, cam, markers, covered)
                self.hud.keep_clear(self._watched(markers), labels)      # ... and toasts step out of theirs
            self.hud.reveal = self._hud_alpha         # arriving from the workshop, the pieces slide in from their edges
            self.hud.aside = aside
            self.hud.draw(ui, self._hud_state())
            if settled:
                self._draw_opening_hint(ui, self.hud.occupied() + labels)   # this frame's HUD and toasts
        elif self.hud_note > 0.0 and not self.hud_visible:
            self._draw_hud_note(ui)                   # H just hid everything: say how to get it back
        if self.director is not None:
            self.director.draw(ui)                    # story mode: radio strip, objectives, call-outs, hint card
        else:
            self.hud.reserve([])                      # free flight reserves nothing: only the now-playing card, drawn
                                                      # after this, puts back its one place (music._reserve_notice)
        self.report.draw(ui)
        renderer.end_frame(ui)

    def _watched(self, markers: list) -> list[pygame.Rect]:
        """Screen rects of what the player is watching on the world: the vessel (and just past its
        nose) and the rings of its trajectory's markers. The HUD's toasts and title card keep clear."""
        rects = []
        r = tuning.MARKER_RADIUS_PX + 1.0
        for m in markers:
            rects.append(pygame.Rect(int(m.sx - r), int(m.sy - r), int(2 * r) + 1, int(2 * r) + 1))
        box = view.vessel_screen_rect(self.cam.camera, self.world, self.icon_anchor, self.icon_scale)
        if box is not None:
            rects.append(pygame.Rect(box))
        return rects

    # ----------------------------------------------------------------- opening
    def _opening(self) -> bool:
        """Should the single pulsing "Space" hint be up? Only before the first liftoff, on the pad, engine idle.

        In a story the director says whether lighting the engine is the next step (not after a landing
        that ends the flight, and never while the crew fly)."""
        world = self.world
        if self.director is not None and not self.director.wants_opening_hint():
            return False
        return (self.hints_on and self.liftoffs == 0 and self.autopilot is None and not self.report.busy
                and world.vessel.landed and self.throttle < 0.05 and world.on_pad())

    def toggle_hints(self) -> None:
        """K (F1 still works): hide the key hints if they are showing (the opening's one call-out counts), else
        bring them back and keep them up (map view too). After a crash it puts the crash keys away and brings
        them back."""
        vessel = getattr(self.world, "vessel", None)
        if vessel is not None and vessel.destroyed:
            self.crash_keys_hidden = not self.crash_keys_hidden
            return
        if self._hints_showing() or self._opening():
            self.hints_on = self.hints_pinned = False
        else:
            self.hints_on = self.hints_pinned = True

    def _hints_showing(self) -> bool:
        """Is the key-hint panel up? The first flights of a run show it on the pad and for a little while
        after liftoff; then it folds away, and it never covers the map or the flight card unless K asked."""
        if not self.hints_on or self.report.showing or self._opening():
            return False
        if self.hints_pinned:
            return True
        return not self.cam.map_mode and self.hint_clock < tuning.HINT_FOLD_SECONDS

    def _draw_opening_hint(self, ui: pygame.Surface, avoid: list = ()) -> None:
        """Call-out No. 1 pointing at the rocket, its key blinking: the whole tutorial for the first seconds.
        After liftoff, free flight's next step on the same plate (flight_callouts.py), clear of ``avoid``
        (screen rects: the HUD and its toasts, the trajectory's labels) and of the rocket, in the device's
        own cap. The plate gives way to a toast, not the toast to it: toasts keep their place on the top
        edge, and the plate moves round them."""
        step = self.steps.step if self._opening_alpha <= 0.5 else None
        if (self._opening_alpha <= 0.5 and step is None) or getattr(self.app, "paused", False):
            return                                  # held: the pause plate's rows say what to do (game/pause.py)
        target = view.vessel_screen_point(self.cam.camera, self.world, self.icon_anchor, self.icon_scale)
        if step is None:
            cap, words = input_device.swap_cap(self.app, strings.OPENING_HINT, "flight") or strings.OPENING_HINT
            view.draw_opening_callout(ui, target, cap, key_text.fill(self.app, words), self._clock)
            return
        box = view.vessel_screen_rect(self.cam.camera, self.world, self.icon_anchor, self.icon_scale)
        view.draw_opening_callout(ui, target, input_device.swap_key(self.app, step.cap, "flight"),
                                  key_text.fill(self.app, step.words), self._clock, number=step.number,
                                  pressed=step.pressed or None, avoid=list(avoid) + ([box] if box else []),
                                  place=self.steps.spot, hud=self.hud)   # it keeps last frame's spot while clear

    def _draw_hud_note(self, ui: pygame.Surface) -> None:
        """The one line left on screen after H hid the HUD, where the opening hint sits, until it runs out."""
        view.draw_key_note(ui, input_device.swap_key(self.app, "H", "flight") or "H",
                           key_text.fill(self.app, strings.HUD_HIDDEN))

    @staticmethod
    def _shade(pos: tuple[float, float], sun: tuple[float, float], occluders: list) -> float:
        """Sunlight on a sprite: dimmed in a world's shadow, but never so dark that the rocket is lost."""
        return max(tuning.SHADE_MIN, sun_shade(pos, sun, occluders))

    def _draw_debris(self, renderer: Renderer, sun: tuple[float, float], occluders: list) -> None:
        debris = self.world.debris
        self.sprites.prune_debris({d.id for d in debris})
        if not debris:
            return
        t = self.world.time
        zoom = self.cam.camera.zoom
        for d in debris:
            sprite = self.sprites.debris(d.id, d.design)
            if sprite is None:
                continue
            w, h = sprite.size_m
            scale = min(self.icon_scale, max(1.0, tuning.DEBRIS_MIN_PX / max(max(w, h) * zoom, 1e-9)))
            pos = d.world_position(t)
            view.draw_craft(renderer, sprite, pos, d.angle, d.com_grid(), scale, self._shade(pos, sun, occluders))

    def _hud_state(self) -> HudState:
        world = self.world
        v = world.vessel
        state = self.hud_state
        mission = world.time - self.mission_start if self.mission_start is not None else None
        hud_feed.fill_hud(state, world, mission_time=mission)
        hud_feed.fill_clock(state, self.report.clock_face())       # Be Fast: the clock, the goal, the candle
        if v.destroyed:
            hints, state.show_hints = strings.HINTS_CRASHED, not (self.report.showing or self.crash_keys_hidden)
        else:
            # Space lights the engine on the ground: before this flight's liftoff (R too), and after a landing
            hints = (strings.HINTS_FLIGHT if not v.landed else
                     strings.HINTS_PAD if self.mission_start is None else strings.HINTS_LANDED)
            if hints is strings.HINTS_PAD and self.director is None and world.escape_ready():
                hints = [*hints[:-1], strings.HINT_ESCAPE, hints[-1]]     # a tower aboard (a story has its own plate)
            # while the single pulsing "Space" hint is up it is the only hint on screen
            state.show_hints = self._hints_showing()
        # the caps of the device in use (a rebound key, or a pad's pictures; rows a pad lacks drop out)
        state.hints = input_device.swap_caps(self.app, hints, "flight")
        state.title_text = self.feel.title
        state.title_sub = self.feel.title_sub
        state.title_alpha = self.feel.title_alpha
        state.show_lantern = self.lantern is not None
        if self.director is not None:
            self.director.fill_hud(state)             # story mode: the launch countdown, the abort window
        return state
