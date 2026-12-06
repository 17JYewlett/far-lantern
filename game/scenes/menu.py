"""The menu: the lid of a model-kit box. LEARN TO FLY, FREE FLIGHT or STORY, then the story picker.

    app.switch("menu")                      the lid: LEARN TO FLY (0), FREE FLIGHT (1), STORY (2), Controls (C),
                                            Quit (Esc)
    app.switch("menu", select="controls")   the lid with that row chosen (the Controls page comes back so)
    app.switch("menu", page="stories")      straight onto the story picker (where a story run comes back to)
    app.switch("stories")                   the same, by scene name (`--scene stories`, tools/shots.py)
    start_story(app, "red_dust")            begin or resume a story run (the picker and `--story NAME`)
    start_story(app, "red_dust", resume=False)     begin it again from the top (the picker's "Start over")

The lid is drawn by game/ui/menu.py. Behind it the real renderer draws the box
art: the rocket FREE FLIGHT will fly, on its pad; on the picker, the
highlighted story's last flight with its clock decal. Keys: the number on a
kit, Up / Down and Enter, the mouse; C opens the Controls page (a small row
over Quit, when the App has the "controls" scene); Esc goes back from the
picker; on the lid the first Esc (or Options / Menu) only says "again to quit"
in the caption strip (strings.MENU_QUIT_AGAIN, "... Your progress is saved.";
MENU_QUIT_AGAIN_UNSAVED, without it, in a --fresh or scripted run whose saves
are in memory; through `notify`) and a second
within ESC_AGAIN_S quits (App.escape), while the Quit row (Enter, Cross / A, a
click) quits at once. A story run put down with Esc carries on when
its story is picked; while there is one, the picker also offers "Start over" (R), which
begins that story again from the top. Picking a kit opens the box: the lid slides off and, for free
flight, the camera eases onto the framing the flight scene starts with, so a
first-time player lands on the pad (the cold open, DECISIONS entry 18) and
anyone else in the workshop, which eases in from there (entry 32). Two key
presses reach the pad or a story's first scene. Numbers: the tuning table
below; words: strings.py ("Menu") and game/content/story/text.py.

Kit 0 is the tutorial, a short story (TUTORIAL_STORY) that teaches a first
flight over the radio: one number means "learn to fly" on the lid and on the
picker, where the other stories keep keys 1, 2, 3, ... in the listing's order
(stories.listing(): Frost Morning 1, Red Dust 2, then any story added after
them; kit_0 .. kit_9 are actions, so up to nine besides the tutorial). The
lid highlights it for a first-time player (no launch yet, the tutorial not
played) and FREE FLIGHT for everyone else. It shows only with config.TUTORIAL
on, story mode on and the story in the listing (`tutorial_on()`); otherwise
the menu is as it was.
Which kits there are, their keys and who counts as new: game/scenes/menu_kits.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

import pygame

from game import config
from game.audio import AudioState
from game.content import Discoveries, strings
from game.content.story import stories as story_list
from game.content.story import text as story_text
from game.content.story.clock import format_seconds
from game.content.story.records import StoryProgress
from game.input import bindings as input_bindings
from game.input import device as input_device
from game.input.defaults import KEYBOARD as _DEFAULT_KEYS
from game.render import Camera, Renderer, sun_shade
from game.scenes import flight_view as view
from game.scenes import tuning
from game.scenes.base import BaseScene
from game.scenes.flight_camera import FlightCamera
from game.scenes.menu_kits import (TUTORIAL_KEY, TUTORIAL_STORY, first_launch, picker_stories,  # noqa: F401
                                   story_mode_on, tutorial_on)
from game.sim import RocketDesign, World, generate_system, mission_designs, starter_designs
from game.sim import clock as sim_clock
from game.sim import missions
from game.sim import parts as parts_catalog
from game.ui.menu import WINDOW_PAD as MENU_WINDOW_PAD
from game.ui.menu import MenuItem, MenuUI, MenuView

Frame = tuple[float, float, float, float]       # camera x, y, zoom, rotation

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
SLIDE_S = 0.45                # the lid slides off when a kit is picked (seconds)
EASE_S = 0.6                  # free flight: the camera eases onto the flight's first framing meanwhile
ART_ROCKET_SHARE = 0.30       # the rocket's height as a share of the window's height
ART_MIN_HEIGHT_M = 8.0        # a stubby rocket is framed as if it were this tall
ART_X_SHARE = 0.36            # the pad, across the window from its left edge (room for the call-out)
ART_GROUND_SHARE = 0.22       # the pad's ground point, up from the window's bottom edge
ART_PALE_SKY_DEG = -6.0       # sun higher than this (degrees; civil twilight): a pale sky, so the call-out is navy ink
ART_WIDE: dict[str, tuple[float, float]] = {    # a story whose box shows a neighbour beside its rocket: the rocket
    "io_eruption": (0.70, 38.0),                # this far across the window, which spans this many metres (Warm
}                                               # Ground: Marmalade, 11 to 25 m to its left, and the camp's domes)
ART_VOLCANO_SETTLE_S = 6.0    # ... and her puffs already rising when the box is shown (seconds run forward)
ART_TOP_ROOM = 46             # her name plate (eruption_flight.draw_box_plate) keeps out of the window's top band this
                              # deep, right of its middle: the NOW PLAYING card shows there (game/ui/now_playing.py)
NOTE_S = 3.0                  # a message (from the App, or "not ready") shows this long in the caption
WARM_S = 0.4                  # on the lid this long: bake the stories' box art, one per frame (no hitch on 2)
# The keys are actions of the "menu" and "picker" contexts (game/input); these are their defaults (tests read them).
KIT_ACTION = "kit_"           # kit_0 .. kit_9: the number key picks the kit with that key ("0" is LEARN TO FLY)
DIGITS = {k: str(n) for n in range(10) for k in _DEFAULT_KEYS[f"{KIT_ACTION}{n}"]}
RESTART_KEY = _DEFAULT_KEYS["picker_restart"][0]   # the picker's "Start over" (its key cap is strings.PICKER_RESTART_KEY)
CONTROLS_KEY = pygame.K_c     # the lid's Controls row (its cap is strings.MENU_CONTROLS_KEY; not an action, as Esc)
MUSIC_KEY = pygame.K_m        # the lid's Music row (its cap is strings.MENU_MUSIC_KEY)
CONTROLS_SCENE = "controls"   # the scene it opens; the row is there only when the App has it


def _smooth(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _blend(a: Frame, b: Frame, k: float) -> Frame:
    zoom = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * k)
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, zoom, a[3] + (b[3] - a[3]) * k)


def start_story(app: Any, story_id: str, seed: int | None = None, resume: bool = True) -> bool:
    """Begin (or, with `resume`, carry on) a run of a story: the story director's ``story_flow.start_story``
    owns the run. False, and nothing changes, when story mode is off or there is no such story."""
    if not story_mode_on() or story_list.find(story_id) is None:
        return False
    from game.scenes import story_flow          # loaded only when a story is played
    if resume:
        story_flow.start_story(app, story_id, seed=seed)
    else:
        story_flow.start_story(app, story_id, seed=seed, resume=False)
    return True


@dataclass
class BoxArt:
    """One picture for the lid's window: a rocket standing on its pad (or at the Mars base)."""

    world: World                  # world.system is the sky it stands under
    t: float                      # sim time: the time of day the picture shows
    frame: Frame                  # the camera, with the pad framed in the lid's window
    flight_frame: Frame           # the camera the flight scene starts with
    on_sky: bool                  # the sky is dark enough for sky ink (else navy ink)
    label: str                    # what the call-out says about the rocket
    target: tuple[int, int]       # screen point the call-out points at (with the box-art camera)
    site: tuple[str, float] | None = None   # (body, angle) it stands at away from the home pad (Io's camp)
    base: bool = False            # ... with the base sprite there (story_director.BASE_SITES)
    volcano: Any = None           # the story's volcano beside it, asleep at a full clock (eruption.Marmalade)
    volcano_target: tuple[int, int] | None = None   # screen point of her caldera (with the box-art camera): her plate's


def _away_site(story, flight, system) -> tuple[tuple[str, float] | None, bool]:
    """Where a story's box art stands its rocket when that is not the home pad: the site of a landed start
    on another world, (body, angle), and whether the flight scene draws a base there; else (None, False)."""
    start = flight.start
    place = story.sites.get(start.site) if start.kind == "landed" and start.site else None
    if place is None or place.body == system.home.id:
        return None, False
    from game.scenes.story_director import BASE_SITES     # the story's flight scene draws the same base
    return (place.body, place.angle), start.site in BASE_SITES.get(story.id, ())


def best_ending(story_id: str, rec) -> str | None:
    """The best ending a story's record has reached (a story lists its endings best first), or None."""
    order = story_list.get(story_id).endings
    reached = [e for e in rec.endings if e in order]
    return min(reached, key=order.index) if reached else rec.last_ending


class MenuScene(BaseScene):
    """The title (the kit-box lid) and the story picker."""

    name = "menu"
    start_page = "main"

    # ------------------------------------------------------------------ set-up
    def enter(self, app: Any, page: str | None = None, design: RocketDesign | str | None = None,
              seed: int | None = None, select: str | None = None, **_unused: Any) -> None:
        """page "main" (the lid) or "stories" (the picker); design and seed are passed on to free flight;
        select: the id of the item to choose first (as the Controls page comes back to its row)."""
        super().enter(app)
        self.renderer: Renderer = app.renderer
        self.audio = app.audio
        self.size = (int(app.size[0]), int(app.size[1]))
        self.session = app.session
        self.seed = seed
        self.design_arg = design
        self.ui = MenuUI(self.size)
        self.sprites = view.SpriteCache(self.renderer)
        self._terrain: set[str] = set()
        self._arts: dict[str, BoxArt] = {}
        self.cam = Camera(size=self.size)
        self.page, self.selected = "main", 0
        self._items: list[MenuItem] = []
        self._paused_at: dict[str, str] = {}       # story id -> the clock of a run that was put down
        self._leaving: MenuItem | None = None      # the kit being opened (the lid is sliding off)
        self._leave_t = 0.0
        self._opened = False                        # the lid is off and the kit's scene was asked for
        self._from: Frame | None = None
        self._note = ""
        self._note_age = 0.0
        self._idle = 0.0                            # seconds on the menu (the stories' art is baked after WARM_S)
        self._volcano_plate: pygame.Rect | None = None   # where the box art's volcano plate was drawn (logical)
        want = page or self.start_page
        self.set_page("stories" if want == "stories" and story_mode_on() else "main", sound=False)
        ids = [it.id for it in self._items]
        if select in ids:
            self.selected = ids.index(select)

    def exit(self) -> None:
        """Free the GPU sprites (the terrain stays with the renderer, keyed by world id)."""
        self.sprites.release()

    def notify(self, text: str, kind: str = "info") -> None:
        """A message from the App, shown for a moment in the caption strip."""
        self._note, self._note_age = text, 0.0

    # ----------------------------------------------------------------- the kits
    def items(self) -> list[MenuItem]:
        """The choices on the current page, in order (made when the page opens)."""
        return self._items

    def _make_items(self) -> list[MenuItem]:
        progress = StoryProgress.from_dict(self.session.stories)
        run = progress.current                     # a run put down with Esc: picking its story carries it on
        self._paused_at = {run.story: run.clock.readout()} if run is not None and not run.finished else {}
        if self.page == "stories":
            out = []
            for key, info in picker_stories():
                rec = progress.record(info.id)
                lines: list[str] = [strings.PICKER_TUTORIAL_LINE] if key == TUTORIAL_KEY else []
                if info.id in self._paused_at:
                    lines.append(strings.PICKER_PAUSED.format(label=info.clock_label, time=self._paused_at[info.id]))
                ending = best_ending(info.id, rec)       # the best ending reached, and the best time to it
                if ending is not None:
                    title = story_text.ENDING_TITLES.get(ending, ending)
                    lines.append(story_text.ENDING_REACHED_LABEL.format(title=title))
                best = rec.best_by_ending.get(ending, rec.best) if ending is not None else rec.best
                lines.append(story_text.BEST_TIME_LABEL.format(time=format_seconds(best))
                             if best is not None else story_text.NO_BEST_LABEL)
                out.append(MenuItem(f"story:{info.id}", key, info.title, tuple(lines), info.run_time_label))
                if info.id in self._paused_at:      # under its card: begin that run again from the top
                    out.append(MenuItem(f"restart:{info.id}", strings.PICKER_RESTART_KEY, strings.PICKER_RESTART,
                                        small=True))
            out.append(MenuItem("back", strings.MENU_BACK_KEY, strings.MENU_BACK, small=True))
            return out
        first = self.app is not None and self.app.free_flight_scene() != "build"
        out = []
        if tutorial_on():                           # kit 0: learn to fly (the tutorial story, started at once)
            info = next(i for i in story_list.listing() if i.id == TUTORIAL_STORY)
            out.append(MenuItem(f"story:{TUTORIAL_STORY}", TUTORIAL_KEY, strings.MENU_TUTORIAL,
                                (strings.MENU_TUTORIAL_LINE,), info.run_time_label))
        out.append(MenuItem("free", "1", strings.MENU_FREE,
                            (strings.MENU_FREE_FIRST if first else strings.MENU_FREE_AGAIN,), strings.MENU_FREE_NOTE))
        if story_mode_on():
            line = strings.MENU_STORY_LINE_TUTORIAL if tutorial_on() else strings.MENU_STORY_LINE
            out.append(MenuItem("story", "2", strings.MENU_STORY, (line,), strings.MENU_STORY_NOTE))
        music = getattr(self.app, "music", None)
        if music is not None and self.page == "main":   # the settings row: music on or off (game/music.py)
            out.append(MenuItem("music", strings.MENU_MUSIC_KEY,
                                strings.MENU_MUSIC_ON if music.on else strings.MENU_MUSIC_OFF, small=True))
        if self._controls_on():                     # a small row, like Quit: the lid is full at 1024x576
            out.append(MenuItem("controls", strings.MENU_CONTROLS_KEY, strings.MENU_CONTROLS, small=True))
        out.append(MenuItem("quit", strings.MENU_QUIT_KEY, strings.MENU_QUIT, small=True))
        return out

    def _controls_on(self) -> bool:
        """Is there a Controls page to open? (A test's stand-in App may have no such scene.)"""
        has = getattr(self.app, "has_scene", None)
        return bool(callable(has) and has(CONTROLS_SCENE))

    def contents(self) -> tuple[str, ...]:
        """The lid's contents list: the parts and worlds in free flight (and the flame, with the hook on)."""
        worlds = sum(1 for b in self.art("free").world.system.bodies if not b.is_star)
        lines = [strings.MENU_CONTENTS_TITLE,
                 strings.MENU_CONTENTS_PARTS.format(parts=len(parts_catalog.PALETTE_ORDER), worlds=worlds)]
        if config.HOOK_LANTERN:
            lines.append(strings.MENU_CONTENTS_FLAME)
        return tuple(lines)

    def set_page(self, page: str, sound: bool = True) -> None:
        self.page = page
        self._items = self._make_items()
        self.selected = self._default_selection()
        if sound:
            self.audio.play("click")

    def _default_selection(self) -> int:
        """The kit highlighted when a page opens: on the lid, the tutorial for a first-time player and
        FREE FLIGHT for everyone else; on the picker, kit 1 (the tutorial, kit 0, sits above it)."""
        ids = [it.id for it in self._items]
        keys = [it.key for it in self._items]
        if self.page == "stories":
            return keys.index("1") if "1" in keys else 0
        tutorial = f"story:{TUTORIAL_STORY}"
        if tutorial in ids and first_launch(self.session):
            return ids.index(tutorial)
        return ids.index("free") if "free" in ids else 0

    def _art_key(self) -> str:
        """Which picture the window shows: the free-flight rocket, or the highlighted story's."""
        items = self.items()
        item = items[min(self.selected, len(items) - 1)]
        if item.id.startswith("story:"):                # a story's kit (the tutorial, kit 0, on the lid too)
            return item.id
        if self.page == "stories":
            if item.id.startswith("restart:"):
                return "story:" + item.id.split(":", 1)[1]
            return items[0].id if items[0].id.startswith("story:") else "free"     # on Back: the first story
        return "free"

    # ----------------------------------------------------------------- box art
    def art(self, key: str | None = None) -> BoxArt:
        """The box art for a key ("free" or "story:<id>"), built on first use."""
        key = key or self._art_key()
        hit = self._arts.get(key)
        if hit is None:
            hit = self._arts[key] = self._make_art(key)
        return hit

    def _free_design(self) -> RocketDesign:
        if self.design_arg is not None:
            from game.scenes.flight import pick_design      # one place knows the starter names
            design = pick_design(self.design_arg)
        else:
            design = self.session.current_design().copy()
        return design if design.parts and design.validate()[0] else starter_designs()["Starter"]

    def _make_art(self, key: str) -> BoxArt:
        seed = config.DEFAULT_SEED if self.seed is None else int(self.seed)
        site, base, wide, volcano = None, False, None, None
        if key.startswith("story:"):
            story = story_list.get(key.split(":", 1)[1])
            flight = None
            for beat in story.beats:                        # the story's last flight is its box art
                if beat.kind == "flight" and beat.quest:
                    flight = story.quests[beat.quest].flight
            system = generate_system(seed, system=flight.system)
            design = mission_designs()[flight.design]
            t = sim_clock.start_time(system, flight.time)
            label = story_text.DESIGN_NAMES.get(flight.design, design.name)
            site, base = _away_site(story, flight, system)
            if site is not None:                            # a landed start on another world (Io's camp)
                t = missions.site_start_time(system, site[0], site[1], flight.time)
                spec = missions.MISSION_STARTS.get(flight.design)
                if spec is not None and spec.awake and spec.body == site[0]:
                    system.get(site[0]).visual.awaken = 1.0     # shown as its story shows it
            from game.scenes import eruption              # Warm Ground's Marmalade, next door, asleep
            volcano = eruption.Marmalade.for_story(story.id, story.sites, system)
            wide = ART_WIDE.get(story.id)
        else:
            system = generate_system(seed)
            Discoveries(system).load(self.session.awake)    # the same sky the flight scene will show
            design = self._free_design()
            t = 0.0                                         # the pad as a new flight finds it
            label = self.session.name.full if self.design_arg is None else design.name
        world = World(system, design, start_time=t)
        if site is not None:
            world.place_landed(*site)
        for body in system.bodies:
            if not body.is_star and body.landable and body.id not in self._terrain:
                self.renderer.set_terrain(body.id, body.terrain)
                self._terrain.add(body.id)
        cam = FlightCamera(self.size)
        cam.update(0.0, world)
        c = cam.camera
        airless = site is not None and system.get(site[0]).atmosphere_height <= 0.0     # Io: always space-dark
        on_sky = airless or math.degrees(sim_clock.sun_elevation(system, t)) < ART_PALE_SKY_DEG
        frame = self._box_frame(world, site, wide)
        caldera = None
        if volcano is not None:
            volcano.settle(ART_VOLCANO_SETTLE_S, frame[2])   # her puffs already rising
            art_cam = Camera(x=frame[0], y=frame[1], zoom=frame[2], rotation=frame[3], size=self.size)
            sx, sy = art_cam.world_to_screen(*volcano.caldera_point(t))
            caldera = (int(sx), int(sy))
        return BoxArt(world, t, frame, (c.x, c.y, c.zoom, c.rotation), on_sky, label, self._target(world, t, frame),
                      site, base, volcano, caldera)

    def _box_frame(self, world: World, site: tuple[str, float] | None = None,
                   wide: tuple[float, float] | None = None) -> Frame:
        """A camera that stands the pad (or `site`, (body, angle)) in the lid's window, the rocket filling
        ART_ROCKET_SHARE of it; or, with `wide` (ART_WIDE), the rocket that far across a window spanning that
        many metres (room for a neighbour)."""
        win = self.ui.window_screen
        x0, y0, x1, y1 = world.vessel.design.bounds()
        height = max((y1 - y0) * config.CELL_M, ART_MIN_HEIGHT_M)
        zoom = ART_ROCKET_SHARE * win.h / height if wide is None else win.w / wide[1]
        system = world.system
        rotation = (system.pad_angle if site is None else site[1]) - math.pi * 0.5
        share = ART_X_SHARE if wide is None else wide[0]
        sx, sy = win.x + share * win.w, win.bottom - ART_GROUND_SHARE * win.h
        w, h = self.size
        rx, ry = (sx - w * 0.5) / zoom, (h * 0.5 - sy) / zoom       # the pad point, in camera axes
        c, s = math.cos(rotation), math.sin(rotation)
        px, py = (view.pad_position(system, world.time) if site is None
                  else view.site_position(system, world.time, *site))
        return (px - (rx * c - ry * s), py - (rx * s + ry * c), zoom, rotation)

    def _target(self, world: World, t: float, frame: Frame) -> tuple[int, int]:
        """Screen point the call-out points at in the box art: the rocket's side, two thirds of the way up."""
        v = world.vessel
        x0, y0, x1, y1 = v.design.bounds()
        lx, ly = v.grid_to_local(x1, y0 + 0.68 * (y1 - y0))
        bx, by = v.body.position_at(t)
        cam = Camera(x=frame[0], y=frame[1], zoom=frame[2], rotation=frame[3], size=self.size)
        sx, sy = cam.world_to_screen(bx + lx, by + ly)
        return (int(sx), int(sy))

    # ------------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        if self._leaving is not None:
            return
        if event.type == pygame.MOUSEMOTION:
            hit = self.ui.item_at(event.pos)
            if hit is not None and hit != self.selected:
                self.selected = hit
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            hit = self.ui.item_at(event.pos)
            if hit is not None:
                self.selected = hit
                self.activate()
        elif event.type == pygame.KEYDOWN and event.key == MUSIC_KEY and self.page == "main" \
                and any(it.id == "music" for it in self.items()):
            self.selected = next(j for j, it in enumerate(self.items()) if it.id == "music")
            self.activate()
        elif event.type == pygame.KEYDOWN and event.key == CONTROLS_KEY and self.page == "main" \
                and any(it.id == "controls" for it in self.items()):
            self.selected = next(j for j, it in enumerate(self.items()) if it.id == "controls")
            self.activate()
        else:
            b = input_bindings.of(self.app)
            action = b.pressed(event, "menu") or b.pressed(event, "picker")
            if action is not None:
                self.act(action)

    def act(self, action: str) -> None:
        """One "menu" or "picker" action (game/input/actions.py)."""
        items = self.items()
        if action.startswith(KIT_ACTION):
            digit = action[len(KIT_ACTION):]
            numbered = [j for j, it in enumerate(items) if it.key == digit]
            if numbered:
                self.selected = numbered[0]
                self.activate()
        elif action == "menu_up":
            self.selected = (self.selected - 1) % len(items)
            self.audio.play("click", 0.5)
        elif action == "menu_down":
            self.selected = (self.selected + 1) % len(items)
            self.audio.play("click", 0.5)
        elif action == "menu_choose":
            self.activate()
        elif action == "menu_back" and self.page == "stories":
            self.set_page("main")
        elif action == "picker_restart":
            again = [j for j, it in enumerate(items) if it.id.startswith("restart:")]
            if again:
                self.selected = again[0]
                self.activate()

    def on_escape(self) -> bool:
        """Esc on the picker goes back to the lid; on the lid it is the App's (asked once, then quit)."""
        if self._leaving is not None:
            return True
        if self.page == "stories":
            self.set_page("main")
            return True
        return False

    def activate(self) -> None:
        """Do what the selected item says."""
        items = self.items()
        item = items[max(0, min(self.selected, len(items) - 1))]
        if item.id == "quit":
            if self.app is not None:
                self.app.quit()
        elif item.id == "story":
            self.set_page("stories")
        elif item.id == "back":
            self.set_page("main")
        elif item.id == "music":
            if self.app is not None:
                self.audio.play("click")
                self.app.toggle_music()
                keep = self.selected
                self._items = self._make_items()
                self.selected = min(keep, len(self._items) - 1)
        elif item.id == "controls":
            if self.app is not None:
                self.audio.play("click")
                self.app.switch(CONTROLS_SCENE, seed=self.seed, design=self.design_arg)
        elif item.id == "free" or item.id.startswith(("story:", "restart:")):
            self.audio.play("place")
            self._leaving, self._leave_t = item, 0.0
            self._from = (self.cam.x, self.cam.y, self.cam.zoom, self.cam.rotation)

    def _finish(self, item: MenuItem) -> None:
        """The lid is off: go to the scene the kit opens."""
        app = self.app
        if app is None:
            return
        if item.id == "free":
            scene = app.free_flight_scene()
            if scene == "build":
                app.switch("build", design=self.design_arg, seed=self.seed)
            else:
                app.switch(scene, preset="pad", design=self.design_arg, seed=self.seed, intro=True)
            return
        sid = item.id.split(":", 1)[1]
        started = (start_story(app, sid, seed=self.seed, resume=False) if item.id.startswith("restart:")
                   else start_story(app, sid, seed=self.seed))
        if not started:
            self._leaving, self._opened = None, False      # nothing to open yet: put the lid back
            self.notify(strings.MENU_STORY_NOT_READY)

    # ------------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        self.session.clock += dt
        self._note_age += dt
        art = self.art()
        frame = art.frame
        leaving = self._leaving
        if leaving is not None:
            self._leave_t += dt
            if leaving.id == "free" and self._from is not None:
                frame = _blend(self._from, art.flight_frame, _smooth(self._leave_t / EASE_S))
            if self._leave_t >= (max(SLIDE_S, EASE_S) if leaving.id == "free" else SLIDE_S) and not self._opened:
                self.cam.x, self.cam.y, self.cam.zoom, self.cam.rotation = frame
                self._opened = True                  # once: the next scene takes over from here
                self._finish(leaving)
                return
        self.cam.x, self.cam.y, self.cam.zoom, self.cam.rotation = frame
        if art.volcano is not None:
            art.volcano.update(dt, self.cam.zoom)        # Marmalade's lazy puffs
        self._idle += dt
        if self._idle >= WARM_S and leaving is None and story_mode_on():
            shown = [info.id for _key, info in picker_stories()]        # the kits the menu can show
            missing = [f"story:{sid}" for sid in shown if f"story:{sid}" not in self._arts]
            if missing:
                self.art(missing[0])
        self.audio.update(dt, AudioState())

    @property
    def slide(self) -> float:
        """How far the lid has slid off (0..1)."""
        return _smooth(self._leave_t / SLIDE_S) if self._leaving is not None else 0.0

    # -------------------------------------------------------------------- draw
    def view(self) -> MenuView:
        """What the lid shows this frame (plain data for game/ui/menu.py)."""
        items = self.items()
        self.selected = max(0, min(self.selected, len(items) - 1))
        item = items[self.selected]
        art = self.art()
        v = MenuView(items=list(items), selected=self.selected, scale=strings.MENU_SCALE, slide=self.slide,
                     callout_on_sky=art.on_sky)
        if self.page == "stories":
            v.title, v.tagline = strings.PICKER_TITLE, strings.PICKER_TAGLINE
            n = len(picker_stories())
            v.contents = (strings.MENU_CONTENTS_TITLE, strings.PICKER_CONTENTS.format(n=n), strings.PICKER_CONTENTS_JOKE)
            self._story_print(v, item, art)
        else:
            v.title, v.tagline = strings.TITLE, strings.MENU_TAGLINE
            v.contents = self.contents()
            if item.id.startswith("story:"):                    # kit 0: the tutorial's box, as the picker shows it
                self._story_print(v, item, art)                 # (its caption in the sticker's place)
            else:
                v.sticker = strings.MENU_STICKER
                if item.id == "free":
                    v.callout = ("", art.label)                 # the model's name; its key is on the card
        if v.callout is not None:
            v.callout_target = art.target
        if self._note and self._note_age < NOTE_S:
            v.caption = self._note
        self._pad_caps(v)
        return v

    def _pad_caps(self, v: MenuView) -> None:
        """On a pad: the chosen card shows the button that picks it, and the plain rows the buttons that do
        what they say (Back, Start over; Quit is Options / Menu, the App's Esc). The kits keep their numbers,
        and the call-out keeps the chosen kit's number."""
        device = input_device.of(self.app)
        if device == input_device.KEYBOARD:
            return
        if v.callout_number is None:
            v.callout_number = next((it.key for it in reversed(v.items[:v.selected + 1]) if it.key.isdigit()), "1")
        caps = {"back": input_device.cap(self.app, "menu_back"),
                "quit": input_device.picture("pad:start", device)}
        items = []
        for i, item in enumerate(v.items):
            key = caps.get(item.id) or (input_device.cap(self.app, "picker_restart")
                                        if item.id.startswith("restart:") else "")
            if i == v.selected:
                key = input_device.cap(self.app, "menu_choose") or key
            items.append(replace(item, key=key) if key else item)
        v.items = items

    def _story_print(self, v: MenuView, item: MenuItem, art: BoxArt) -> None:
        """What a story's box prints over its art: the clock decal, the blurb and the model's name."""
        sid = self._art_key().split(":", 1)[-1]
        story = story_list.find(sid)
        if story is None:
            return
        full = format_seconds(story.clock_seconds, round_up=True)
        again = item.id.startswith("restart:")             # starting over: the clock is full again
        v.clock = (story.clock_label, full if again else self._paused_at.get(sid, full))
        v.caption = story.blurb
        if item.id.startswith("story:") or again:
            v.callout = ("", art.label)                     # the model's name; its key is on the card

    def draw(self, renderer: Renderer, ui: pygame.Surface) -> None:
        art = self.art()
        system, t = art.world.system, art.t
        sun = system.root.position_at(t)
        renderer.shake = (0.0, 0.0)
        renderer.flash = 0.0
        renderer.begin_frame(self.cam, self.session.clock, sun)
        renderer.draw_background()
        view.draw_bodies(renderer, self.cam, system, t)
        occluders = [(b.position_at(t), b.radius) for b in system.bodies if not b.is_star]
        ground = view.pad_position(system, t, 4.0) if art.site is None else view.site_position(system, t, *art.site)
        shade = max(tuning.SHADE_MIN, sun_shade(ground, sun, occluders))
        view.draw_pad(renderer, self.sprites, system, t, self.cam.zoom, shade)     # as the flight scene draws it
        if art.base and art.site is not None:
            view.draw_site_base(renderer, self.sprites, system, t, self.cam.zoom, *art.site, shade=shade)
        if art.volcano is not None:
            art.volcano.draw_cone(renderer, self.sprites, system, t, shade)
        v = art.world.vessel
        sprite = self.sprites.design(v.design)
        if sprite is not None:
            bx, by = v.body.position_at(t)
            anchor = v.com_grid()
            lx, ly = v.grid_to_local(*anchor)
            view.draw_craft(renderer, sprite, (bx + lx, by + ly), v.angle, anchor, 1.0, shade)
        if art.volcano is not None:
            art.volcano.draw(renderer, t)
        shown = self.view()
        self.ui.draw(ui, shown)
        self._volcano_plate = self._draw_volcano_plate(ui, art, shown.slide)
        renderer.end_frame(ui)

    def _draw_volcano_plate(self, ui: pygame.Surface, art: BoxArt, slide: float) -> pygame.Rect | None:
        """The story's volcano's name plate on the box art (Warm Ground: MARMALADE, as in flight), pointing at her
        caldera, printed on the lid's window like the call-out (it slides off with the lid), clear of the lid's
        print there (the clock, the call-out, the caption) and of the NOW PLAYING card's corner. Its logical rect
        (at the lid's offset), or None."""
        if art.volcano is None or art.volcano_target is None:
            return None
        from game.scenes import eruption_flight
        k = self.ui.k
        off = max(0, min(self.ui.w + 1, int(round(slide * (self.ui.w + 1)))))     # as MenuUI.draw slides the lid
        if off > self.ui.w:
            return None
        win = self.ui.window
        bounds = win.inflate(-2 * MENU_WINDOW_PAD, -2 * MENU_WINDOW_PAD).move(-off, 0)
        # what the lid printed over the window, screen px at rest (after its four bands: as game/music.py reads it)
        printed = [pygame.Rect(r.x // k, r.y // k, -(-r.right // k) - r.x // k, -(-r.bottom // k) - r.y // k)
                   for r in list(getattr(self.ui, "_areas", ()))[4:]]
        blocks = [r.move(-off, 0) for r in printed]
        blocks.append(pygame.Rect(win.centerx - off, win.y, win.right - win.centerx, ART_TOP_ROOM))
        playing = getattr(getattr(self.app, "now_playing", None), "last_rect", None)
        if playing is not None:
            blocks.append(pygame.Rect(playing))
        target = (art.volcano_target[0] // k - off, art.volcano_target[1] // k)
        camp_x = art.target[0] // k - off                 # the rocket's call-out point: it stands at the camp
        return eruption_flight.draw_box_plate(ui, k, target, bounds, blocks, away_left=target[0] <= camp_x)


class StoryPickerScene(MenuScene):
    """The menu, opened on the story picker (`--scene stories`)."""

    name = "stories"
    start_page = "stories"
