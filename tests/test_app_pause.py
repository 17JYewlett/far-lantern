"""Pause (game/pause.py, game/ui/pause_plate.py, App.escape and App.step), headless.

A bare App (no window, no GL context) runs the real scenes on a stand-in renderer that draws nothing in the
world but lets the HUD and the plate draw onto the UI surface: a free flight in orbit or on the pad, Red Dust's
first flight. Events are posted and delivered by App.step, as in a scripted run.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from types import SimpleNamespace  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

import game.app as app_mod  # noqa: E402
from game import config  # noqa: E402
from game import pause as app_pause  # noqa: E402
from game.content import strings  # noqa: E402
from game.input import device as input_device  # noqa: E402
from game.input.pad import BUTTON_OF, Pads  # noqa: E402
from game.saves import SaveStore  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.ui import fonts, kit, pause_plate, style  # noqa: E402
from game.ui.now_playing import NowPlaying  # noqa: E402

DT = 1.0 / 60.0
SIZES = [(1600, 900), (1280, 720), (1024, 576), (1920, 1080)]
needs_pause = pytest.mark.skipif(not getattr(config, "PAUSE", True), reason="config.PAUSE is off")
needs_story = pytest.mark.skipif(not config.STORY_MODE, reason="config.STORY_MODE is off")


@pytest.fixture(autouse=True)
def _pygame():
    pygame.init()
    pygame.event.clear()
    yield
    pygame.event.clear()
    fonts.set_ui_scale(None)


class FakeRenderer:
    """Takes every renderer call and draws nothing (the HUD and the plate draw on the UI surface)."""

    def __init__(self) -> None:
        self.ui_hook = None

    def __getattr__(self, name):
        return lambda *a, **k: None


class FakeAudio:
    def __init__(self) -> None:
        self.states: list = []
        self.played: list[str] = []

    def play(self, name, volume: float = 1.0) -> None:
        self.played.append(name)

    def update(self, dt, state) -> None:
        self.states.append(state)

    def __getattr__(self, name):
        return lambda *a, **k: None


def bare(size=(1280, 720), **options) -> app_mod.App:
    """An App with no window: the real event loop, scenes and pause, a renderer that draws nothing."""
    app = app_mod.App.__new__(app_mod.App)
    app.options = app_mod.AppOptions(size=size, hidden=True, frames=1, audio=False, **options)
    app.size = size
    kit.set_window(size)
    app.session = Session.start(SaveStore(None), 7)
    app.pads = Pads(enabled=bool(getattr(config, "CONTROLLER", True)), start=False)
    app.tracker = input_device.Device()
    app.pause = app_pause.Pause(*app_pause.wanted(app.options))
    app.scene, app.scene_name = None, ""
    app.esc_offered = 0.0
    app.running = True
    app.audio = FakeAudio()
    app.ui = pygame.Surface(size, pygame.SRCALPHA)
    app.show_stats = False
    app.renderer = FakeRenderer()
    app.window = SimpleNamespace(flip=lambda: None)
    app.ctx = SimpleNamespace(finish=lambda: None)
    app._classes = {}
    app.music = None
    app.now_playing = NowPlaying()
    return app


def steps(app, n: int = 1) -> None:
    for _ in range(n):
        app.step(DT)


def key(app, k: int, mod: int = 0) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=""))
    steps(app)


def pad(app, name: str) -> None:
    for kind in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP):
        pygame.event.post(pygame.event.Event(kind, instance_id=4, button=BUTTON_OF[name]))
        steps(app)


def flight(preset: str = "orbit", size=(1280, 720), **options) -> app_mod.App:
    app = bare(size, pause=True, **options)
    app.switch("flight", preset=preset)
    steps(app, 5)
    return app


def red_dust(size=(1280, 720)) -> app_mod.App:
    """Red Dust's first flight, reached by playing its opening scene with no screen."""
    return story_flight("red_dust", size)


def story_flight(story_id: str, size=(1280, 720)) -> app_mod.App:
    """A story's first flight, reached by playing its opening scenes with no screen."""
    from game.scenes.menu import start_story

    app = bare(size, pause=True)
    assert start_story(app, story_id)
    flow = app.session.story
    for _ in range(14):
        if app.scene_name == "story_flight":
            break
        flow.play_scene()
        flow.advance("done")
        flow.go()
    assert app.scene_name == "story_flight"
    steps(app, 30)
    return app


# ----------------------------------------------------------------------------
# who it is on for
# ----------------------------------------------------------------------------
def test_pausing_is_off_in_a_scripted_run_unless_asked(monkeypatch):
    monkeypatch.setattr(config, "PAUSE", True)
    played = app_mod.AppOptions()
    scripted = app_mod.AppOptions(hidden=True, frames=10)
    assert app_pause.wanted(played) == (True, True)
    assert app_pause.wanted(scripted) == (False, False)
    assert app_pause.wanted(app_mod.AppOptions(hidden=True, frames=1, pause=True)) == (True, False)
    assert app_pause.wanted(app_mod.AppOptions(hidden=True, frames=1, pause_away=True)) == (False, True)
    monkeypatch.setattr(config, "PAUSE", False)
    assert app_pause.wanted(played) == (False, False)
    assert app_pause.wanted(app_mod.AppOptions(pause=True, pause_away=True)) == (False, False)


# ----------------------------------------------------------------------------
# free flight
# ----------------------------------------------------------------------------
@needs_pause
def test_one_esc_holds_a_free_flight_and_nothing_moves():
    app = flight("orbit")
    world = app.scene.world
    key(app, pygame.K_ESCAPE)
    assert app.paused and app.scene_name == "flight"
    t, clock = world.time, app.session.clock
    steps(app, 120)
    assert world.time == t and app.session.clock == clock
    assert app.audio.states and all(s.paused for s in app.audio.states[-120:])


@needs_pause
def test_nothing_moves_on_the_ui_while_paused():
    app = flight("orbit")
    key(app, pygame.K_ESCAPE)
    steps(app, 2)
    before = pygame.image.tobytes(app.ui, "RGBA")
    steps(app, 60)
    assert pygame.image.tobytes(app.ui, "RGBA") == before        # the HUD animates in update, never in draw


@needs_pause
def test_space_carries_on_and_does_not_light_the_engine():
    app = flight("pad")
    key(app, pygame.K_ESCAPE)
    assert app.paused
    key(app, pygame.K_SPACE)
    assert not app.paused
    steps(app, 10)
    assert app.scene.throttle < 0.05 and app.scene.liftoffs == 0 and app.scene.world.on_pad()
    key(app, pygame.K_SPACE)                                   # not paused: Space lights it as ever
    assert app.scene.throttle > 0.9


@needs_pause
def test_a_modifier_a_stick_or_a_click_off_the_plate_does_not_carry_on():
    app = flight("orbit")
    key(app, pygame.K_ESCAPE)
    key(app, pygame.K_LSHIFT)
    key(app, pygame.K_TAB, mod=pygame.KMOD_META)               # a system shortcut
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(2, 2), button=1))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(640, 360), button=4))   # the wheel
    steps(app, 2)
    assert app.paused


@needs_pause
def test_r_flies_again_from_the_pad_and_b_goes_to_the_workshop():
    app = flight("orbit")
    assert not app.scene.world.on_pad()
    key(app, pygame.K_ESCAPE)
    key(app, pygame.K_r)
    assert not app.paused and app.scene.world.on_pad()
    key(app, pygame.K_ESCAPE)
    key(app, pygame.K_b)
    assert not app.paused and app.scene_name == "build"


@needs_pause
def test_a_second_esc_while_paused_goes_to_the_menu_however_long_it_took():
    app = flight("orbit")
    key(app, pygame.K_ESCAPE)
    steps(app, int(app_mod.ESC_AGAIN_S / DT) + 30)            # long past the old two-press window
    assert app.paused
    key(app, pygame.K_ESCAPE)
    assert app.scene_name == "menu" and not app.paused


@needs_pause
def test_a_click_on_a_row_does_what_it_says():
    app = flight("orbit")
    key(app, pygame.K_ESCAPE)
    app._draw_over(app.ui)
    plate = app.pause.plate
    assert plate is not None and [rid for rid, _ in plate.rows] == ["carry_on", "again", "workshop", "menu"]
    k = kit.current_k()
    rect = dict(plate.rows)["carry_on"]
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(rect.centerx * k, rect.centery * k),
                                         button=1))
    steps(app)
    assert not app.paused


@needs_pause
def test_the_pad_holds_and_carries_on_with_its_own_buttons():
    if not app_mod.config.CONTROLLER:
        pytest.skip("config.CONTROLLER is off")
    app = flight("pad")
    pygame.event.post(pygame.event.Event(pygame.CONTROLLERDEVICEADDED, device_index=0, instance_id=4,
                                         name="DualSense Wireless Controller"))
    steps(app)
    pad(app, "start")                                          # Options: Esc
    assert app.paused and app.device == "playstation"
    app._draw_over(app.ui)
    caps = [cap for _, cap, _ in app.pause.rows(app)]
    assert caps == ["pad:playstation:south", "pad:playstation:north", "pad:playstation:east",
                    "pad:playstation:start"]
    pad(app, "south")                                          # Cross carries on, and does not light the engine
    assert not app.paused
    steps(app, 5)
    assert app.scene.throttle < 0.05


@needs_pause
def test_with_the_report_card_up_esc_is_the_cards():
    app = flight("orbit")
    app.scene.report.phase, app.scene.report.report = "card", {"kind": "landed"}
    assert not app_pause.Pause.can_hold(app)
    assert not app.pause.hold(app) and not app.paused


@needs_pause
def test_config_pause_off_keeps_the_note(monkeypatch):
    monkeypatch.setattr(config, "PAUSE", False)
    app = flight("orbit")
    notes = []
    app.scene.notify = lambda text, kind="info": notes.append(text)
    key(app, pygame.K_ESCAPE)
    assert not app.paused and app.scene_name == "flight"
    assert notes and notes[-1].startswith("Esc again for the menu")
    key(app, pygame.K_ESCAPE)
    assert app.scene_name == "menu"


@needs_pause
def test_the_workshop_keeps_the_note():
    app = bare(pause=True)
    app.switch("build")
    steps(app, 2)
    key(app, pygame.K_ESCAPE)
    assert not app.paused and app.scene_name == "build" and app.esc_offered > 0.0


# ----------------------------------------------------------------------------
# leaving the window
# ----------------------------------------------------------------------------
@needs_pause
def test_leaving_the_window_holds_a_flight_when_asked(monkeypatch):
    held = []
    monkeypatch.setattr(app_pause.pygame.mixer, "get_init", lambda: (44100, -16, 2))
    monkeypatch.setattr(app_pause.pygame.mixer, "pause", lambda: held.append("pause"))
    monkeypatch.setattr(app_pause.pygame.mixer, "unpause", lambda: held.append("unpause"))
    monkeypatch.setattr(app_pause.pygame.mixer.music, "pause", lambda: held.append("music pause"))
    monkeypatch.setattr(app_pause.pygame.mixer.music, "unpause", lambda: held.append("music unpause"))
    app = flight("orbit", pause_away=True)
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    steps(app)
    assert app.paused and held == ["pause", "music pause"]
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSGAINED))
    steps(app)
    assert app.paused and held[-2:] == ["unpause", "music unpause"]       # the sound goes on; a key resumes
    key(app, pygame.K_w)
    assert not app.paused


@needs_pause
def test_a_scripted_run_ignores_the_window():
    app = bare()                                               # scripted, asks for nothing
    app.switch("flight", preset="orbit")
    steps(app, 2)
    for kind in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED):
        pygame.event.post(pygame.event.Event(kind))
    t = app.scene.world.time
    steps(app, 10)
    assert not app.paused and app.scene.world.time > t


# ----------------------------------------------------------------------------
# a story flight
# ----------------------------------------------------------------------------
@needs_pause
@needs_story
def test_the_story_clock_waits_while_paused_and_the_second_esc_saves_the_run():
    app = red_dust()
    director = app.scene.director
    steps(app, 30)
    left = director.state.clock.left
    key(app, pygame.K_ESCAPE)
    assert app.paused
    steps(app, 600)
    assert director.state.clock.left == left
    assert [rid for rid, _, _ in app.pause.rows(app)] == ["carry_on", "again", "menu"]     # no workshop in a story
    key(app, pygame.K_ESCAPE)
    assert app.scene_name == "menu" and app.scene.page == "stories"
    assert app.session.story_progress().current is not None              # the picker resumes the run


@needs_pause
@needs_story
def test_r_in_a_story_flies_this_flight_again():
    app = red_dust()
    director = app.scene.director
    calls = []
    director.retry = lambda: calls.append("retry")
    key(app, pygame.K_ESCAPE)
    key(app, pygame.K_r)
    assert calls == ["retry"] and not app.paused
    director.watched = True                                    # while the crew fly, R only carries on
    key(app, pygame.K_ESCAPE)
    assert "again" not in [rid for rid, _, _ in app.pause.rows(app)]
    key(app, pygame.K_r)
    assert calls == ["retry"] and not app.paused


# ----------------------------------------------------------------------------
# the plate
# ----------------------------------------------------------------------------
def _clear_of(app) -> tuple[pygame.Rect, list[pygame.Rect]]:
    """Pause with the now-playing notice resting, draw one frame; (the plate, what it must keep clear of)."""
    app.now_playing.show("Lanterns in the Drift", "Far Lantern", None)
    for _ in range(40):                                        # the notice slides in and rests
        app.now_playing.update(DT)
    app.step(DT)
    key(app, pygame.K_ESCAPE)
    app.ui.fill((0, 0, 0, 0))
    app.scene.draw(app.renderer, app.ui)
    app._draw_over(app.ui)
    taken = app_pause.avoid(app, kit.current_k())              # the HUD, the story's panels, the notice, the rocket
    assert app.now_playing.last_rect is not None and pygame.Rect(app.now_playing.last_rect) in taken
    return app.pause.plate.rect, taken


def _gap(a: pygame.Rect, b: pygame.Rect) -> int:
    """Logical pixels between two rects (-1 when they overlap)."""
    if a.colliderect(b):
        return -1
    return max(b.left - a.right, a.left - b.right, b.top - a.bottom, a.top - b.bottom)


def _assert_clear(size, plate: pygame.Rect, taken: list[pygame.Rect]) -> None:
    lw, lh = kit.logical_size(size)
    assert pygame.Rect(0, 0, lw, lh).contains(plate)
    assert plate.collidelist(taken) < 0, (plate, taken[plate.collidelist(taken)])
    near = min(taken, key=lambda r: _gap(plate, r))
    assert _gap(plate, near) >= style.HUD_GAP, (plate, near)      # pieces sit HUD_GAP apart (DESIGN.md)


@needs_pause
@pytest.mark.parametrize("size", SIZES)
def test_the_plate_keeps_clear_of_the_hud_and_the_notice_in_free_flight(size):
    for preset in ("orbit", "pad"):
        app = flight(preset, size)
        _assert_clear(size, *_clear_of(app))


@needs_pause
@needs_story
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("story_id", ["red_dust", "round_before_tea", "io_eruption", "frost_morning"])
def test_the_plate_keeps_clear_of_a_story_flights_panels(story_id, size):
    """Every story's first flight, the tutorial's among them: the call-outs and panels are crowded at
    1024x576, where the plate once covered Round Before Tea's first call-out."""
    app = story_flight(story_id, size)
    _assert_clear(size, *_clear_of(app))


@needs_pause
@needs_story
def test_the_plate_keeps_off_a_call_outs_leader():
    """The leader from a call-out to the rocket is reserved by nobody; the plate reads the UI layer for it."""
    app = story_flight("round_before_tea", (1024, 576))
    seen = []
    real = app_pause.drawn

    def spy(ui, k, known=()):
        seen.extend(real(ui, k, known))
        return seen

    app_pause.drawn = spy
    try:
        plate, taken = _clear_of(app)
    finally:
        app_pause.drawn = real
    assert seen, "the leader between the call-out and the rocket is drawn but not reserved"
    assert plate.collidelist(seen) < 0


def test_the_plate_measures_what_it_draws():
    kit.set_window((1280, 720))
    rows = [(rid, cap, words) for rid, (cap, words) in strings.PAUSE_ROWS.items()]
    w, h = pause_plate.plate_size(strings.PAUSE_TITLE, rows)
    ui = pygame.Surface((1280, 720), pygame.SRCALPHA)
    plate = pause_plate.draw(ui, 10, 20, strings.PAUSE_TITLE, rows, 2)
    assert plate.rect == pygame.Rect(10, 20, w, h)
    assert [rid for rid, _ in plate.rows] == list(strings.PAUSE_ROWS)
    assert all(plate.rect.contains(r) for _, r in plate.rows)
    assert plate.row_at(*dict(plate.rows)["menu"].center) == "menu" and plate.row_at(0, 0) is None
    # one colour per K x K block (the kit's grid), and no hot red
    hot = tuple(kit.role("hot"))
    for y in range(40, 40 + 2 * h, 2):
        for x in range(20, 20 + 2 * w, 2):
            c = ui.get_at((x, y))
            assert ui.get_at((x + 1, y)) == c and ui.get_at((x, y + 1)) == c
            assert tuple(c)[:3] != hot


def test_placing_prefers_high_and_central_and_steps_round_what_is_taken():
    bounds = pygame.Rect(4, 4, 504, 280)
    assert pause_plate.place((100, 60), bounds, []) == (206, 4)
    x, y = pause_plate.place((100, 60), bounds, [pygame.Rect(180, 0, 150, 40)])
    assert y == 4 and (x + 100 <= 180 or x >= 330)
    x, y = pause_plate.place((100, 60), bounds, [pygame.Rect(0, 0, 512, 30)])
    assert y == 30
    # nowhere is clear: the spot that covers least
    x, y = pause_plate.place((100, 60), bounds, [pygame.Rect(0, 0, 512, 288)])
    assert bounds.contains(pygame.Rect(x, y, 100, 60))


def test_placing_finds_a_slot_off_any_grid():
    """Round Before Tea at 1024x576: the only clear room up top is a slot exactly the plate's height, at odd
    offsets. The search is exact, so it is found; with the gap it is too tight, and the plate goes lower,
    clear, rather than over the call-out."""
    bounds = pygame.Rect(4, 4, 504, 280)
    taken = [pygame.Rect(171, 4, 241, 34), pygame.Rect(8, 46, 195, 98), pygame.Rect(290, 121, 178, 22),
             pygame.Rect(236, 121, 39, 83), pygame.Rect(418, 4, 90, 47), pygame.Rect(473, 54, 35, 18),
             pygame.Rect(4, 4, 92, 38), pygame.Rect(0, 238, 512, 50), pygame.Rect(4, 218, 46, 68)]
    assert pause_plate.place((118, 83), bounds, taken) == (203, 38)
    x, y = pause_plate.place((118, 83), bounds, taken, gap=3)
    plate = pygame.Rect(x, y, 118, 83)
    assert bounds.contains(plate)
    assert plate.collidelist([r.inflate(6, 6) for r in taken]) < 0


def test_placing_keeps_the_gap_when_there_is_room_and_gives_it_up_when_not():
    bounds = pygame.Rect(0, 0, 300, 200)
    x, y = pause_plate.place((100, 50), bounds, [pygame.Rect(0, 0, 300, 20)], gap=3)
    assert (x, y) == (100, 23)
    # a slot exactly 50 high: flush is the only way in, and nothing else is clear
    walls = [pygame.Rect(0, 0, 300, 20), pygame.Rect(0, 70, 300, 130)]
    assert pause_plate.place((100, 50), bounds, walls, gap=3) == (100, 20)


def test_placing_never_covers_a_toast_while_a_spot_clear_of_it_is_left():
    """2026-12-05 review, the run's first free flight held at 1024x576 with "High enough! X now" up (the rects
    are that frame's): the HUD, the title card, the rocket and the toast leave no spot clear of all, and the
    spot that covered least sat on the toast's left end. A toast is kept (`keep`): it covers least of the rest."""
    bounds = pygame.Rect(4, 4, 504, 280)
    hud = [pygame.Rect(0, 238, 512, 50), pygame.Rect(4, 218, 46, 68), pygame.Rect(4, 4, 92, 38),
           pygame.Rect(418, 4, 90, 47), pygame.Rect(412, 50, 96, 17), pygame.Rect(357, 70, 151, 32),
           pygame.Rect(319, 70, 35, 18), pygame.Rect(53, 204, 459, 36)]
    title, toast, rocket = pygame.Rect(2, 46, 230, 46), pygame.Rect(118, 171, 277, 30), pygame.Rect(244, 3, 24, 52)
    size = (125, 101)
    old = pygame.Rect(pause_plate.place(size, bounds, hud + [title, toast, rocket], gap=3), size)
    assert old.colliderect(toast)                               # as it was: over the call to act's first letters
    plate = pygame.Rect(pause_plate.place(size, bounds, hud + [title, toast, rocket], gap=3, keep=[toast]), size)
    assert bounds.contains(plate) and not plate.colliderect(toast) and not plate.colliderect(rocket)
    # a kept rect need not be in avoid; and with no spot clear of it at all, the plate still sits inside
    plate = pygame.Rect(pause_plate.place(size, bounds, hud + [title, rocket], gap=3, keep=[toast]), size)
    assert not plate.colliderect(toast)
    x, y = pause_plate.place((100, 60), bounds, [], keep=[pygame.Rect(0, 0, 512, 288)])
    assert bounds.contains(pygame.Rect(x, y, 100, 60))


def test_placing_keeps_clear_of_what_it_prefers_to_while_it_can():
    bounds = pygame.Rect(0, 0, 300, 200)
    leader = pygame.Rect(120, 0, 10, 40)                       # drawn, reserved by nobody
    x, y = pause_plate.place((100, 50), bounds, [], prefer=[leader])
    assert pygame.Rect(x, y, 100, 50).collidelist([leader]) < 0 and y == 0
    # with nowhere clear of it, the plate still keeps clear of what it must
    everywhere = [pygame.Rect(0, 0, 300, 200)]
    must = [pygame.Rect(0, 0, 300, 20)]
    x, y = pause_plate.place((100, 50), bounds, must, prefer=everywhere)
    assert (x, y) == (100, 20)


def test_what_is_drawn_outside_the_known_rects():
    k = 2
    ui = pygame.Surface((200, 100), pygame.SRCALPHA)
    ui.fill((0, 0, 0, 0))
    ui.fill((255, 255, 255, 255), pygame.Rect(0, 0, 40, 20))     # a decal at logical (0, 0, 20, 10)
    ui.fill((255, 255, 255, 255), pygame.Rect(100, 60, 6, 20))   # a line at logical (50, 30, 3, 10)
    assert sorted(map(tuple, app_pause.drawn(ui, k))) == [(0, 0, 20, 10), (50, 30, 3, 10)]
    assert [tuple(r) for r in app_pause.drawn(ui, k, [pygame.Rect(0, 0, 20, 10)])] == [(50, 30, 3, 10)]
