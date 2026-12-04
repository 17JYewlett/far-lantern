"""The HUD's toast queue meeting a call to act, a press after R, and a pause (game/ui/hud_toasts.py), headless.

2026-12-04, the cross-lane review of a first free flight: "High enough! X now" waited 2.5 s behind "Out of the
air", or was dropped, while the rocket ran away; after R, an Explorer's liftoff lines came as three toasts over
8.5 s; and a pause froze a toast halfway through its peel. The last test flies the Explorer as the review did,
in a real flight scene with no window.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # belt and braces: never a window from a test
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content import strings  # noqa: E402
from game.ui import Hud, style  # noqa: E402

SIZE = (1600, 900)
DT = 1.0 / 60.0
HIGH = "High enough! X now, then burn flat at the top."


@pytest.fixture(scope="module")
def hud_size():
    pygame.font.init()
    return SIZE


def _run(hud: Hud, seconds: float) -> None:
    for _ in range(int(round(seconds * 60))):
        hud.update(DT)


def _up(hud: Hud) -> str:
    return " ".join(t for t, _ in hud._toasts[0].keys) if hud._toasts else ""


# ------------------------------------------------------------------------- a call to act
def test_a_call_to_act_is_up_on_the_frame_it_is_said_and_read_before_a_plain_note(hud_size):
    hud = Hud(hud_size)
    hud.toast("Out of the air. Stars ahead.", "info", 3.0)
    _run(hud, 0.35)                                                 # up a third of a second: not read yet
    hud.urge(HIGH, "info", 5.0)
    assert _up(hud) == HIGH and len(hud._toasts) == 1               # the plain note made way on this frame
    _run(hud, 0.5)
    hud.toast("Boosters spent. Off they tumble.", "info", 2.5)      # a later plain note waits for it to be read
    up = 0.5
    while _up(hud) == HIGH:
        hud.update(DT)
        up += DT
    assert up >= style.TOAST_MIN_READ_S


def test_a_call_to_act_waiting_is_never_pushed_out_and_goes_ahead_of_plain_notes(hud_size):
    hud = Hud(hud_size)
    hud.urge("You are leaving Earth for good. X cuts the engine.", "warn", 6.0)
    _run(hud, 0.5)
    hud.urge("This stage is dry. Space lets it go.", "warn", 4.0)   # a second call to act: the first is read first
    assert [t.urgent for t in hud._toasts] == [True, True]
    _run(hud, 0.5)
    for note in ("Out of the air. Stars ahead.", "Boosters spent. Off they tumble.", "The tanks are dry."):
        hud.toast(note, "info", 3.0)
        _run(hud, 0.4)
    assert [t.keys[0][0] for t in hud._toasts][:2] == ["You are leaving Earth for good. X cuts the engine.",
                                                       "This stage is dry. Space lets it go."]
    while _up(hud).startswith("You are"):
        hud.update(DT)
    assert _up(hud) == "This stage is dry. Space lets it go."       # then the waiting call to act, not a note


def test_news_cut_short_by_a_call_to_act_comes_back_after_it(hud_size):
    hud = Hud(hud_size)
    hud.toast("Round Earth in 00:37. Nippy!", "good", 5.0)
    _run(hud, 0.5)
    hud.urge("You are leaving Earth for good. X cuts the engine.", "warn", 3.0)
    assert _up(hud).startswith("You are")
    seen = []
    for _ in range(60 * 8):
        hud.update(DT)
        if hud._toasts and (not seen or seen[-1] != _up(hud)):
            seen.append(_up(hud))
    assert seen[-1] == "Round Earth in 00:37. Nippy!"               # the news is read after all


def test_a_press_still_answers_at_once_over_a_call_to_act(hud_size):
    """The player acted: "Space lets it go", Space, and "Stage away" comes up within a peel."""
    hud = Hud(hud_size)
    hud.urge("This stage is dry. Space lets it go.", "warn", 4.0)
    _run(hud, 0.3)
    hud.toast("Stage away.", "info", 2.0, now=True)
    frames = 0
    while _up(hud) != "Stage away.":
        hud.update(DT)
        frames += 1
    assert frames <= round((style.TOAST_OUT + DT) / DT)


def test_flight_says_a_line_that_names_a_key_as_a_call_to_act(hud_size):
    from game.scenes.flight_effects import say
    hud = Hud(hud_size)
    scene = SimpleNamespace(hud=hud, app=None, director=None)
    say(scene, "liftoff", strings.LIFTOFF, "info", 2.5)
    _run(hud, 0.4)
    say(scene, "high_enough", strings.HIGH_ENOUGH, "info", 5.0)
    assert hud._toasts[0].urgent and "High enough" in _up(hud)
    plain = SimpleNamespace(hud=SimpleNamespace(toast=lambda *a: said.append(a)), app=None, director=None)
    said = []
    say(plain, "high_enough", strings.HIGH_ENOUGH, "info", 5.0)    # a HUD with no urge: a toast, as before
    assert len(said) == 1


# ------------------------------------------------------------------------- one press, one decal
def test_answers_to_one_press_join_one_decal_behind_the_toast_up(hud_size):
    """R, then Space a second later: the liftoff, the goal and the par all answer the Space (an Explorer lifts
    off on that frame). They wait behind R's line as one decal and come up within its peel."""
    hud = Hud(hud_size)
    hud.toast(strings.RESTART, "info", 3.0, now=True)
    _run(hud, 1.0)
    hud.answering()
    for line in (strings.LIFTOFF_AGAIN, "The goal: Get into orbit round Earth.", "Par 01:00."):
        hud.toast(line, "info", 5.0)
    assert len(hud._toasts) == 2 and len(hud._toasts[1].lines) == 3
    frames = 0
    while not _up(hud).startswith(strings.LIFTOFF_AGAIN):
        hud.update(DT)
        frames += 1
    assert frames <= round((style.TOAST_OUT + DT) / DT)


def test_a_plain_note_still_joins_a_waiting_toast_of_its_moment(hud_size):
    hud = Hud(hud_size)
    hud.toast("Up.", "info", 3.0)
    _run(hud, 0.5)
    hud.toast("Stage away.", "info")
    hud.toast("Back into the air.", "warn")
    assert len(hud._toasts) == 2 and len(hud._toasts[1].lines) == 2


# ------------------------------------------------------------------------- held
def test_held_a_toast_peeling_off_finishes_and_the_next_waits_unread(hud_size):
    hud = Hud(hud_size)
    hud.toast("Steering help: point the way we are going.", "info", 2.0, now=True)
    _run(hud, 1.0)
    hud.toast("Steering help: point straight up.", "info", 2.0, now=True)     # the first starts to peel off
    hud.update(DT)
    for _ in range(60):                                             # a second held
        hud.settle(DT)
    t = hud._toasts[0]
    assert _up(hud) == "Steering help: point straight up." and len(hud._toasts) == 1
    assert t.age == pytest.approx(style.TOAST_IN)                   # pressed on, and waits: no time read
    left = t.seconds - t.age
    assert left > style.TOAST_OUT                                   # whole, not cut in half
    for _ in range(600):
        hud.settle(DT)
    assert hud._toasts == [t] and t.seconds - t.age == pytest.approx(left)


def test_held_a_note_that_comes_takes_its_place(hud_size):
    hud = Hud(hud_size)
    hud.toast("Out of the air. Stars ahead.", "info", 3.0)
    _run(hud, 1.0)
    for _ in range(30):
        hud.settle(DT)
    hud.toast("The controller is unplugged.", "info", 3.0, now=True)    # the App's note while held
    for _ in range(40):
        hud.settle(DT)
    assert _up(hud) == "The controller is unplugged." and len(hud._toasts) == 1


# ------------------------------------------------------------------------- a real flight
def _bare_app(size=(1280, 720)):
    """An App with no window or GL context: the real scenes on a renderer that draws nothing."""
    import game.app as app_mod
    from game import pause as app_pause
    from game.input import device as input_device
    from game.input.pad import Pads
    from game.saves import SaveStore
    from game.scenes.session import Session
    from game.ui import kit
    from game.ui.now_playing import NowPlaying

    class Nothing:
        ui_hook = None

        def __getattr__(self, name):
            return lambda *a, **k: None

    app = app_mod.App.__new__(app_mod.App)
    app.options = app_mod.AppOptions(size=size, hidden=True, frames=1, audio=False)
    app.size = size
    kit.set_window(size)
    app.session = Session.start(SaveStore(None), 7)
    app.pads = Pads(enabled=False, start=False)
    app.tracker = input_device.Device()
    app.pause = app_pause.Pause(*app_pause.wanted(app.options))
    app.scene, app.scene_name = None, ""
    app.esc_offered = 0.0
    app.running = True
    app.audio = Nothing()
    app.ui = pygame.Surface(size, pygame.SRCALPHA)
    app.show_stats = False
    app.renderer = Nothing()
    app.window = SimpleNamespace(flip=lambda: None)
    app.ctx = SimpleNamespace(finish=lambda: None)
    app._classes = {}
    app.music = None
    app.now_playing = NowPlaying()
    return app


def test_after_r_the_explorers_high_enough_is_up_on_the_frame_it_is_said():
    """The review's Explorer: R, Space a second later, full throttle straight up. 'High enough' was dropped
    behind the liftoff lines (three toasts in turn); now it is up on the frame it is said, and read."""
    pygame.init()
    pygame.event.clear()
    app = _bare_app()
    app.switch("flight", preset="pad", design="Explorer")
    scene = app.scene

    def key(k):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=""))
        app.step(DT)

    for _ in range(30):
        app.step(DT)
    key(pygame.K_r)
    for _ in range(60):
        app.step(DT)
    key(pygame.K_SPACE)
    assert scene.liftoffs >= 1
    said = up = None
    for frame in range(60 * 30):
        app.step(DT)
        if said is None and scene._warned_high:
            said = frame
        if said is not None and up is None and any("High enough" in t for t, _ in scene.hud._toasts[0].keys):
            up = frame
        if up is not None and frame - up > 60 * style.TOAST_MIN_READ_S:
            break
    assert said is not None and up == said                          # on screen on the frame it was said
    assert any("High enough" in t for t, _ in scene.hud._toasts[0].keys)   # and still up, read
    pygame.event.clear()
