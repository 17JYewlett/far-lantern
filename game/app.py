"""The application: window, OpenGL context, renderer, audio, main loop and scene switching.

    App(AppOptions(...)).run()

One frame:

    events -> pads, last device            (game/input: the controllers' state, and which device was used last)
           -> scene.handle_event           (the App keeps F3 and F12, and Esc unless the scene's on_escape uses it;
                                            a scene that is `capturing` a key, the Controls page, gets F3 and F12;
                                            while the game is paused nothing reaches the scene: game/pause.py)
    scene.update(dt)                       dt is real seconds, clamped to config.MAX_FRAME_DT (skipped while paused)
    ui.fill((0, 0, 0, 0))                  the UI surface is cleared here, once
    scene.draw(renderer, ui)               the scene ends with renderer.end_frame(ui), which draws the App's own
                                           layer on top: the now-playing notice, then the pause plate
    flip

Scenes are looked up by name in `SCENES` and imported on first use: "flight",
"build" (the workshop), "menu" (and "stories", the menu opened on its story
picker), "controls" (the Controls page), and whatever story mode registers.
`app.switch(name, **kwargs)` changes scene; what should outlive a scene (the
rocket, its name, the logbook, the controls) lives in `app.session`
(game/scenes/session.py).

Which scene opens: `--scene` if given; "flight" if a `--preset` was asked for;
`--story NAME` starts that story; otherwise the menu (the lid of a model-kit
box: FREE FLIGHT or STORY). Its FREE FLIGHT (`free_flight_scene`) takes a
first-time player straight to the pad (the cold open) and anyone who has
launched before to the workshop. "Before" is a flag in
saves/progress.json; screenshot runs and `--fresh` keep their saves in memory,
so they always see the first-time opening and never touch a real save.

Esc that a scene does not use (`App.escape`): in a flight the first Esc
pauses (game/pause.py: the world and a story's clock wait under a plate of
choices; Esc again goes to the menu); in the workshop and elsewhere the first
Esc offers the menu with a note and a second within ESC_AGAIN_S goes there; on
the lid the first Esc says "again to quit" and a second within ESC_AGAIN_S
quits. Leaving the window pauses a flight too, and holds the sound until the
window comes back. With config.PAUSE off a flight keeps the note instead.

The window opens at `--size`, or at the largest tested size that fits the
screen (`AppOptions.fit_window`, game/window_size.py); scripts and tests
never change size.

Controllers (config.CONTROLLER): the App owns the pads (`app.pads`,
game/input/pad.py) and the last device used (game/input/device.py), and
reads every event into them before its own keys. Scenes read `app.device`
("keyboard", or the pad family whose pictures to draw). The pad's Options /
Menu button is Esc: both call `press_escape`, the one entry point for the
two-press rule. A pad plugged in or pulled out is said through the scene's
`notify`; the last one pulled out hands back to the keyboard. A scene change
latches what the pads hold (a trigger pulled to launch does not arrive held).
A scripted run never starts SDL's controller support, but reads posted
controller events all the same (tools/pad_smoke.py).

Screenshot mode (`frames` set): every frame advances exactly 1/60 s instead of
following the wall clock, so a run is reproducible; after the last frame the
picture is saved and the average CPU cost of update and draw is printed. The
window can be hidden, which is how the game checks its own looks.
"""
from __future__ import annotations

import gc
import importlib
import os
import time
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Any

import moderngl
import pygame

from game import config, paths, saves, theme, window_size
from game import pause as app_pause
from game.audio import AudioEngine, AudioState
from game.content import strings
from game.input import device as input_device
from game.input.pad import BUTTONS as PAD_BUTTONS
from game.input.pad import Pads
from game.render import GLWindow, Renderer, create_window
from game.scenes import key_text
from game.scenes.base import Scene
from game.scenes.presets import PRESET_NAMES  # noqa: F401  (re-exported for main.py)
from game.scenes.session import Session
from game import ui
from game.ui import fonts, kit
from game import music as music_mod
from game.ui.now_playing import NowPlaying

ROOT = Path(__file__).resolve().parents[1]
CAPTURE_DIR = ROOT / "captures"     # F12 in dev; a PyInstaller build uses capture_dir()


def capture_dir() -> Path:
    """Where F12 saves PNGs: the project's captures/ in dev, the user data folder when frozen."""
    return paths.user_data_dir() / "captures" if paths.is_frozen() else CAPTURE_DIR

# scene name -> "module:Class". Imported lazily; a module that does not exist yet is simply unavailable.
SCENES: dict[str, str] = {
    "flight": "game.scenes.flight:FlightScene",
    "build": "game.scenes.build:BuildScene",
    "menu": "game.scenes.menu:MenuScene",               # the title: the lid of a model-kit box
    "stories": "game.scenes.menu:StoryPickerScene",     # the menu, opened on the story picker
    "story": "game.scenes.story:StoryScene",            # story mode's dialogue scenes and card (story_flow.py)
    "story_flight": "game.scenes.story_flow:StoryFlightScene",  # story mode's flights, run by the story director
    "controls": "game.scenes.controls:ControlsScene",   # the Controls page: every control, and changing them
}
SCENE_NAMES = tuple(SCENES)
MENU_SCENE = "menu"               # where a plain start opens, and where Esc offers to go
ESC_AGAIN_S = 2.5                 # a second Esc within this long (seconds) goes to the menu
DEFAULT_SCENE = "flight"
FIXED_DT = 1.0 / 60.0             # frame time used in screenshot mode
WARMUP_FRAMES = 10                # frames left out of the timing average (first-use baking)


@dataclass
class AppOptions:
    """Everything the command line can ask for (see main.py)."""

    size: tuple[int, int] = config.WINDOW_SIZE
    scene: str | None = None          # "flight" or "build"; None = let the opening decide (see App.opening_scene)
    preset: str | None = None         # a flight situation to jump to; None = the pad
    design: str | None = None         # starter design name; None = the rocket on the workbench (or the preset's default)
    seed: int | None = None           # None = config.DEFAULT_SEED
    frames: int = 0                   # > 0: run this many fixed-step frames, then exit
    screenshot: str | None = None     # PNG to save after the last frame (needs frames)
    hidden: bool = False              # do not show the window
    audio: bool = True
    fresh: bool = False               # ignore the save files and write none: play as a first-time player
    story: str | None = None          # start this story at once (`--story NAME`), skipping the menu
    saves_dir: str | None = None      # keep the save files here instead (tools use a scratch folder)
    pause: bool | None = None         # Esc / Options pauses a flight (game/pause.py); None: on unless scripted
    pause_away: bool | None = None    # leaving the window pauses a flight and the sound; None: on unless scripted
    fit_window: bool = False          # open at the largest of config.WINDOW_SIZES that fits the screen
                                      # (main.py asks for it when no --size was given; never in a scripted run)

    @property
    def scripted(self) -> bool:
        """True for a run nobody is watching (hidden or a fixed number of frames)."""
        return self.hidden or self.frames > 0


class NoOpenGL(RuntimeError):
    """The window or its OpenGL 3.3 context could not be made (main.py says so in a box)."""


@dataclass
class FrameStats:
    """CPU milliseconds per frame, averaged over a run (the first WARMUP_FRAMES are left out)."""

    frames: int = 0
    update_ms: float = 0.0
    draw_ms: float = 0.0
    present_ms: float = 0.0
    worst_ms: float = 0.0

    @property
    def total_ms(self) -> float:
        """Update plus draw: the CPU cost of one frame."""
        return self.update_ms + self.draw_ms


class App:
    """Owns the window and everything a scene needs. One instance per process."""

    def __init__(self, options: AppOptions | None = None) -> None:
        self.options = options or AppOptions()
        opts = self.options
        self.size: tuple[int, int] = (int(opts.size[0]), int(opts.size[1]))
        if opts.scripted or not opts.audio:
            os.environ.setdefault("SDL_AUDIODRIVER", "dummy")     # never open the real sound device
        pygame.init()
        ui.clear_caches()       # fonts baked before an earlier pygame.quit() in this process would be dead
        if opts.fit_window and not opts.scripted:
            self.size = self._fit_to_screen(self.size)
        # high_dpi=None: the window follows config.HIGH_DPI (off by default; see docs/GRAPHICS.md)
        try:
            self.window: GLWindow = create_window(self.size, config.TITLE, hidden=opts.hidden, high_dpi=None)
        except (pygame.error, moderngl.Error) as err:      # no window, or no 3.3 core context
            raise NoOpenGL(f"could not open an OpenGL 3.3 window: {err}") from err
        if int(getattr(self.window.ctx, "version_code", 330)) < 330:
            raise NoOpenGL(f"OpenGL {self.window.ctx.version_code} is too old: the game needs 3.3")
        self.ctx = self.window.ctx
        self.renderer = Renderer(self.ctx, self.size, self.window.drawable_size)
        self.renderer.apply_theme(theme.ACTIVE)
        kit.set_window(self.size)          # the UI's pixel grid: K = round(height / kit.LOGICAL_HEIGHT), 380 (kit.k_for)
        self.ui = pygame.Surface(self.size, pygame.SRCALPHA)
        # A run nobody is watching is silent: a hidden window must not make noise either.
        self.audio = AudioEngine(enabled=opts.audio and not opts.scripted)
        self.session = self._start_session()
        # music (game/music.py): streamed tracks, and the now-playing notice drawn over every scene
        self.music = music_mod.MusicPlayer(on=getattr(self.session, "music_on", True),
                                           enabled=opts.audio and not opts.scripted)
        self.now_playing = NowPlaying()
        self.pause = app_pause.Pause(*app_pause.wanted(opts))     # Esc in a flight, or leaving the window
        self.renderer.ui_hook = self._draw_over
        # controllers: never started in a scripted run (posted controller events still count)
        self.pads = Pads(enabled=bool(getattr(config, "CONTROLLER", True)), start=not opts.scripted)
        self.tracker = input_device.Device()          # the device used last
        self._wire_pads()
        self.clock = pygame.time.Clock()
        self.scene: Scene | None = None
        self.scene_name = ""
        self.running = False
        self.show_stats = False
        self.esc_offered = 0.0          # seconds left in which a second Esc goes to the menu
        self.stats = FrameStats()
        self._classes: dict[str, type | None] = {}
        self._smooth = [0.0, 0.0, float(config.TARGET_FPS)]     # update ms, draw ms, fps for the F3 overlay
        self._sum = [0.0, 0.0, 0.0]

    # ----------------------------------------------------------------- session
    def _start_session(self) -> Session:
        """The state that outlives scenes. Where it is saved depends on what kind of run this is."""
        opts = self.options
        if opts.saves_dir:
            store = saves.SaveStore(opts.saves_dir)
        elif opts.fresh or (opts.scripted and saves.ENV_DIR not in os.environ):
            store = saves.SaveStore(None)           # nobody's real saves are read or written
        else:
            store = saves.SaveStore(saves.default_dir())
        # a scripted run is repeatable, down to the rocket's generated name
        seed = (config.DEFAULT_SEED if opts.seed is None else int(opts.seed)) if opts.scripted else None
        return Session.start(store, seed)

    @staticmethod
    def _fit_to_screen(size: tuple[int, int]) -> tuple[int, int]:
        """The asked-for size if it fits the main screen, else the largest of config.WINDOW_SIZES that does
        (game/window_size.py). The size is kept when the screen cannot be read."""
        try:
            desktops = pygame.display.get_desktop_sizes()
        except Exception:  # noqa: BLE001
            return size
        if not desktops:
            return size
        return window_size.choose_window_size(tuple(desktops[0]), config.WINDOW_SIZES, config.WINDOW_FIT_MARGIN,
                                              preferred=size)

    # ------------------------------------------------------------------ pause
    @property
    def paused(self) -> bool:
        """Is the game held (game/pause.py)? Nothing reaches the scene and its update is skipped."""
        pause = getattr(self, "pause", None)
        return bool(pause is not None and pause.held)

    def _draw_over(self, ui: pygame.Surface) -> None:
        """The App's layer over every scene (the renderer's ui_hook): the now-playing notice, then the pause
        plate, which keeps clear of it."""
        music_mod.draw_now_playing(self, ui)
        pause = getattr(self, "pause", None)
        if pause is not None and pause.held:
            pause.draw(self, ui)

    # ---------------------------------------------------------------- devices
    def _wire_pads(self) -> None:
        """Give the run's bindings the pads to read (none with config.CONTROLLER off)."""
        bindings = getattr(self.session, "bindings", None)
        if bindings is not None and hasattr(bindings, "pad"):
            want = self.pads if self.pads.enabled else None
            if bindings.pad is not want:
                bindings.pad = want

    @property
    def device(self) -> str:
        """The device whose keys and buttons the scenes draw: "keyboard", or a pad family ("playstation",
        "xbox", "generic"; the Controls page's "Button pictures" choice decides for a pad when it is set)."""
        pictures = getattr(getattr(self.session, "bindings", None), "pictures", "auto")
        return input_device.shown(self.tracker.current, pictures)

    def _pad_note(self, note: tuple[str, str]) -> None:
        """A pad was plugged in (say its name) or pulled out (the last one hands back to the keyboard)."""
        what, name = note
        if what == "ready":
            self._notify(strings.PAD_READY.format(name=name or "A controller"), "good")
        elif what == "gone" and self.pads.connected == 0:
            self.tracker.to_keyboard()
            self._notify(strings.PAD_GONE, "info")

    def opening_scene(self) -> str:
        """The scene a run starts in when the command line does not say."""
        opts = self.options
        if opts.scene:
            return opts.scene
        if opts.preset:
            return DEFAULT_SCENE
        if self.has_scene(MENU_SCENE):
            return MENU_SCENE
        return self.free_flight_scene()

    def free_flight_scene(self) -> str:
        """What FREE FLIGHT opens: the pad for a first-time player (the cold open), the workshop after that."""
        if self.session.cold_open or not self.has_scene("build"):
            return DEFAULT_SCENE
        return "build"

    def begin(self) -> None:
        """Enter the first scene: `--story NAME` starts that story; otherwise `opening_scene()`."""
        opts = self.options
        if opts.story and not opts.scene and not opts.preset:
            from game.scenes.menu import start_story      # scenes are imported lazily
            if start_story(self, opts.story, seed=opts.seed):
                return
            print(f"story {opts.story!r} cannot start yet; opening the menu")
        self.switch(self.opening_scene(), preset=opts.preset, design=opts.design, seed=opts.seed)

    # ------------------------------------------------------------------ scenes
    def _scene_class(self, name: str) -> type | None:
        if name not in self._classes:
            cls = None
            target = SCENES.get(name)
            if target is not None:
                module_name, class_name = target.split(":")
                try:
                    cls = getattr(importlib.import_module(module_name), class_name)
                except ModuleNotFoundError as err:
                    if err.name != module_name:         # the scene exists but something it needs is missing
                        raise
            self._classes[name] = cls
        return self._classes[name]

    def has_scene(self, name: str) -> bool:
        """Is there a scene with this name (its module exists)?"""
        return self._scene_class(name) is not None

    def switch(self, name: str, **kwargs: Any) -> None:
        """Leave the current scene and enter another. kwargs go to the new scene's `enter`.

        Asking for a scene that does not exist falls back to the flight scene with a note.
        """
        cls = self._scene_class(name)
        note = ""
        if cls is None:
            note = strings.NO_WORKSHOP if name == "build" else ""
            print(f"scene {name!r} is not available; using {DEFAULT_SCENE!r}")
            name = DEFAULT_SCENE
            cls = self._scene_class(name)
            if cls is None:
                raise RuntimeError(f"no scene named {name!r}")
        pads = getattr(self, "pads", None)   # (a test's bare App has none)
        if pads is not None:
            pads.latch()                     # a button or trigger held now is not pressed in the next scene
        pause = getattr(self, "pause", None)
        if pause is not None:
            pause.release()                  # a new scene starts running
        if self.scene is not None:
            old, self.scene = self.scene, None
            old.exit()
            del old                          # so the collection below can free it
        scene = cls()
        scene.enter(self, **kwargs)          # may raise (an unknown design, say): then no scene is active
        self.scene = scene
        self.scene_name = name
        # A scene and its helpers hold each other (reactions, controls, report), so a scene that
        # was left is only freed by the cycle collector. Run it now: a scene change is a frame where
        # nothing moves, and waiting let dead scenes (HUD, surfaces, a World each) pile up. (When the
        # old scene asked for the change itself, its method is still running and it goes at the next.)
        gc.collect()
        self.esc_offered = 0.0
        if note:
            self._notify(note, "warn")

    def press_escape(self) -> None:
        """Esc, from the key or the pad's Options / Menu button: the scene may use it first (a held part, a
        card: its on_escape); otherwise the App's rule (`escape`). While paused it is always the App's."""
        if self.paused:
            self.escape()
            return
        used = getattr(self.scene, "on_escape", None)
        if used is None or not used():
            self.escape()

    def escape(self) -> None:
        """Esc that the scene did not use.

        Paused: the menu, with no time limit. On the lid (or with no menu at
        all): the first Esc says "again to quit" and a second within
        ESC_AGAIN_S quits. In a flight, with pausing on: pause (game/pause.py).
        Elsewhere (the workshop, or a flight with config.PAUSE off): the first
        Esc says so (the scene's notify) and a second within ESC_AGAIN_S goes
        to the menu, keeping the session.
        """
        pause = getattr(self, "pause", None)
        if pause is not None and pause.held:
            self._to_menu()
        elif self.scene_name in (MENU_SCENE, "stories") or not self.has_scene(MENU_SCENE):
            if self.esc_offered > 0.0:
                self.quit()
            else:
                self.esc_offered = ESC_AGAIN_S
                store = getattr(self.session, "store", None)     # --fresh, scripted: in memory, so not saved
                saved = getattr(store, "persistent", False) and not getattr(store, "last_error", "")
                self._notify(strings.MENU_QUIT_AGAIN if saved else strings.MENU_QUIT_AGAIN_UNSAVED)
        elif pause is not None and pause.on and pause.hold(self):
            self.esc_offered = ESC_AGAIN_S            # (kept as it was, for tools that read it)
        elif self.esc_offered > 0.0:
            self._to_menu()
        else:
            self.esc_offered = ESC_AGAIN_S
            in_story = callable(getattr(getattr(self.session, "story", None), "to_menu", None))
            self._notify(strings.MENU_ESC_AGAIN_STORY if in_story else strings.MENU_ESC_AGAIN)

    def _to_menu(self) -> None:
        """The second Esc: the menu, keeping the session; a story being played is saved and the picker opens."""
        run = getattr(self.session, "story", None)
        if callable(getattr(run, "to_menu", None)):
            run.to_menu()                                        # saved; the story picker resumes it
        else:
            seed = getattr(getattr(self.scene, "system", None), "seed", self.options.seed)
            self.switch(MENU_SCENE, seed=seed)

    def _notify(self, text: str, kind: str = "info") -> None:
        """A note for the scene to show; its key words are the device's ("Esc again", "The Options button
        again": game/scenes/key_text.py)."""
        notify = getattr(self.scene, "notify", None)
        if notify is not None:
            notify(key_text.fill(self, text), kind)

    def quit(self) -> None:
        """Ask the main loop to stop after this frame."""
        self.running = False

    # ---------------------------------------------------------------- pictures
    def save_frame(self, path: str | Path) -> Path:
        """Save the frame most recently drawn as a PNG. Creates the folder if needed."""
        path = Path(path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(self.renderer.read_pixels(), str(path))
        return path

    def capture(self) -> Path:
        """F12: save a timestamped PNG into captures/ in the project folder."""
        stamp = time.strftime("%Y%m%d_%H%M%S")
        path = capture_dir() / f"far_lantern_{stamp}.png"
        n = 1
        while path.exists():
            n += 1
            path = capture_dir() / f"far_lantern_{stamp}_{n}.png"
        return self.save_frame(path)

    def _draw_stats(self) -> None:
        """F3: a small frame-time line. Drawn before the scene so the HUD stays on top of it."""
        th = theme.ACTIVE
        face = fonts.face("mono", max(10, int(round(11 * self.size[1] / 720))))
        text = face.text(strings.STATS_OVERLAY.format(update=self._smooth[0], draw=self._smooth[1],
                                                       fps=self._smooth[2]), th.ui_text_dim)
        pad = 8
        box = pygame.Surface((text.get_width() + 2 * pad, text.get_height() + pad), pygame.SRCALPHA)
        box.fill((*th.ui_panel[:3], th.ui_panel[3]))
        box.blit(text, (pad, pad // 2))
        self.ui.blit(box, (20, int(round(86 * self.size[1] / 720))))      # under the world chip, clear of the HUD

    # -------------------------------------------------------------------- loop
    def _handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit()
            return
        pause = getattr(self, "pause", None)  # (a test's stand-in App has none)
        if pause is not None and event.type in app_pause.WINDOW_EVENTS:
            pause.window_event(self, event)   # the window was left (hold a flight, and the sound) or came back
        if self.pads.enabled:                 # the pads and the last device see every event first
            note = self.pads.handle(event)
            self.tracker.observe(event, self.pads)
            if note is not None:
                self._pad_note(note)
            if event.type == pygame.CONTROLLERBUTTONDOWN and PAD_BUTTONS.get(event.button) == "start":
                if self.pads.press_of(event) is not None:     # Options / Menu: Esc (not one held through a switch)
                    self.press_escape()
                return
        else:
            self.tracker.observe(event)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                # a scene may have something smaller for Esc to close first (a held part, a card)
                self.press_escape()
                return
            if event.key in (pygame.K_F3, pygame.K_F12) and getattr(self.scene, "capturing", False):
                self.scene.handle_event(event)        # the Controls page is asking for a key: it refuses these
                return
            if event.key == pygame.K_F3:
                self.show_stats = not self.show_stats
                return
            if event.key == pygame.K_F12:
                path = self.capture()
                self._notify(strings.SCREENSHOT_SAVED.format(name=path.name), "good")
                return
        if pause is not None and pause.held:
            pause.handle_event(self, event)   # paused: a key carries on (or flies again, ...); the scene gets nothing
            return
        if self.scene is not None:
            self.scene.handle_event(event)

    def _update_music(self, dt: float) -> None:
        """Play the track the moment wants (game/music.py) and show the notice when it changes."""
        music = getattr(self, "music", None)
        if music is None:
            return
        try:
            track = music_mod.pick_track(self)
            if music.want(track):
                self.now_playing.show(music_mod.title_of(track), music_mod.ALBUM,
                                      music_mod.ART_DIR / f"{track}.png")
        except Exception as exc:  # noqa: BLE001 - music must never stop the game
            print(f"music: {exc}")
        if self.paused:
            music_mod.hold_notice(self.now_playing, dt)         # held: it finishes a slide, but waits on show
        else:
            self.now_playing.update(dt)

    def toggle_music(self) -> bool:
        """Music on or off (the lid's Music row, key M on the lid). Saved with the progress."""
        on = not self.music.on
        self.music.set_on(on)
        self.session.music_on = on
        try:
            self.session.save_progress()
        except Exception:  # noqa: BLE001
            pass
        if on and self.music.track:
            self.now_playing.show(music_mod.title_of(self.music.track), music_mod.ALBUM,
                                  music_mod.ART_DIR / f"{self.music.track}.png")
        return on

    def step(self, dt: float, finish: bool = False) -> tuple[float, float, float]:
        """One whole frame: pending events, update, draw, flip. A scene must be active.

        Returns the milliseconds spent in (update, draw, present). `finish`
        waits for the GPU before flipping, so "present" is its real cost rather
        than a queue. `run` calls this in a loop; tools that drive the game
        themselves (tools/smoke.py) call it directly and feed input with
        `pygame.event.post`.
        """
        self.esc_offered = max(0.0, self.esc_offered - dt)
        self._wire_pads()
        for event in pygame.event.get():
            self._handle_event(event)
        scene = self.scene
        if scene is None:
            raise RuntimeError("App.step needs an active scene: call switch() first")
        t0 = perf_counter()
        if self.paused:
            self.audio.update(dt, AudioState(paused=True))       # the scene waits; its sound eases down
            self.pause.update(self, dt)                          # ... and its toasts finish moving
        else:
            scene.update(dt)
        self._update_music(dt)
        t1 = perf_counter()
        self.ui.fill((0, 0, 0, 0))
        if self.show_stats:
            self._draw_stats()
        (self.scene or scene).draw(self.renderer, self.ui)       # update may have switched scene
        t2 = perf_counter()
        if finish:
            self.ctx.finish()
        self.window.flip()
        t3 = perf_counter()
        return ((t1 - t0) * 1e3, (t2 - t1) * 1e3, (t3 - t2) * 1e3)

    def run(self) -> int:
        """Run until the window closes (or for `options.frames` frames). Returns a process exit code."""
        opts = self.options
        count = 0
        fixed = opts.frames > 0
        try:
            if self.scene is None:
                self.begin()
            self.running = True
            while self.running:
                if fixed:
                    dt = FIXED_DT
                else:
                    dt = min(self.clock.tick(config.TARGET_FPS) / 1000.0, config.MAX_FRAME_DT)
                update_ms, draw_ms, present_ms = self.step(dt, finish=fixed)
                count += 1
                self._record(count, update_ms, draw_ms, present_ms, dt)
                if fixed and count >= opts.frames:
                    break
            if opts.screenshot:
                print(f"saved {self.save_frame(opts.screenshot)}")
            if fixed:
                self._finish_stats()
                print(self.report())
        except Exception as err:
            if hasattr(err, "add_note"):      # where it happened, for the crash note (main.py)
                err.add_note(f"Far Lantern: in the scene {self.scene_name or '(none yet)'!r} after {count} frames")
            raise
        finally:
            self.shutdown()
        return 0

    def _record(self, count: int, update_ms: float, draw_ms: float, present_ms: float, dt: float) -> None:
        k = 0.1
        self._smooth[0] += (update_ms - self._smooth[0]) * k
        self._smooth[1] += (draw_ms - self._smooth[1]) * k
        if dt > 0.0:
            self._smooth[2] += (1.0 / dt - self._smooth[2]) * k
        if count > WARMUP_FRAMES or self.options.frames <= WARMUP_FRAMES:
            self.stats.frames += 1
            self._sum[0] += update_ms
            self._sum[1] += draw_ms
            self._sum[2] += present_ms
            self.stats.worst_ms = max(self.stats.worst_ms, update_ms + draw_ms)

    def _finish_stats(self) -> None:
        n = max(self.stats.frames, 1)
        self.stats.update_ms = self._sum[0] / n
        self.stats.draw_ms = self._sum[1] / n
        self.stats.present_ms = self._sum[2] / n

    def report(self) -> str:
        """One line of timing for a finished screenshot run."""
        s = self.stats
        return (f"frames {s.frames} (after {WARMUP_FRAMES} warm-up)  "
                f"update {s.update_ms:.2f} ms  draw {s.draw_ms:.2f} ms  "
                f"cpu total {s.total_ms:.2f} ms  worst {s.worst_ms:.2f} ms  "
                f"gpu finish + flip {s.present_ms:.2f} ms")

    def shutdown(self) -> None:
        """Leave the scene, stop the sound and close the window. Safe to call twice."""
        if self.scene is not None:
            try:
                self.scene.exit()
            finally:
                self.scene = None
        shut = getattr(self.audio, "shutdown", None)
        if shut is not None:
            shut()
        self.pads.close()
        pygame.quit()


def run(options: AppOptions | None = None) -> int:
    """Create the App and run it. This is what main.py calls."""
    return App(options).run()
