"""What waits and what moves while a flight is held (game/pause.py, game/pause_sound.py, App.step), headless.

2026-12-04, the cross-lane review of the pause: a toast peeling off as the pause began stayed cut in half, and a
note that came while held (a pad plugged in) never showed, or showed under the plate; a leak's hiss and the
escape tower's rush played on through the pause; the now-playing notice ran out its time while held; and at
1024x576 the plate sat on free flight's call-out, its leader running out from under it. The helpers are
test_app_pause.py's: a bare App on a renderer that draws nothing, the HUD and the plate drawn on the UI surface.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from types import SimpleNamespace  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from game import pause as app_pause  # noqa: E402
from game import pause_sound  # noqa: E402
from game.ui import fonts, style  # noqa: E402
from game.ui import now_playing as np_mod  # noqa: E402
from test_app_pause import DT, FakeAudio, SIZES, flight, key, needs_pause, steps  # noqa: E402

HELD_SIZES = [(1024, 576), (1920, 1080)]


@pytest.fixture(autouse=True)
def _pygame():
    pygame.init()
    pygame.event.clear()
    yield
    pygame.event.clear()
    fonts.set_ui_scale(None)


def frame(app, n: int = 1) -> None:
    """A frame as a person sees it: the step, then the App's layer (the renderer's ui_hook, which a renderer
    that draws nothing never calls)."""
    for _ in range(n):
        app.step(DT)
        app._draw_over(app.ui)


def up(app) -> str:
    hud = app.scene.hud
    return " ".join(t for t, _ in hud._toasts[0].keys) if hud._toasts else ""


class Channel:
    """A stand-in mixer channel: what was done to it, in the shared log."""

    def __init__(self, log: list, i: int) -> None:
        self.log, self.i = log, i

    def pause(self) -> None:
        self.log.append(("pause", self.i))

    def unpause(self) -> None:
        self.log.append(("unpause", self.i))

    def fadeout(self, ms) -> None:
        self.log.append(("fadeout", self.i))


class LoggedAudio(FakeAudio):
    """The sound engine's play and master volume, in the same log as the channels."""

    def __init__(self, log: list) -> None:
        super().__init__()
        self.log, self.master = log, 0.8

    def play(self, name, volume: float = 1.0) -> None:
        super().play(name, volume)
        self.log.append(("play", name))

    def set_master(self, value: float) -> None:
        self.master = float(value)
        self.log.append(("master", self.master))


def _channels(monkeypatch, log: list) -> None:
    fake = [Channel(log, i) for i in (5, 6)]
    monkeypatch.setattr(pause_sound, "shot_channels", lambda: fake)


# ----------------------------------------------------------------------------
# the toasts
# ----------------------------------------------------------------------------
@needs_pause
@pytest.mark.parametrize("size", HELD_SIZES)
def test_a_toast_peeling_off_as_the_pause_starts_is_never_left_cut_in_half(size):
    app = flight("orbit", size)
    key(app, pygame.K_t)                                       # steering help: a toast
    steps(app, 60)
    first = up(app)
    key(app, pygame.K_t)                                       # again: the first peels off for the answer
    assert app.scene.hud._toasts[0].seconds - app.scene.hud._toasts[0].age < style.TOAST_OUT + DT
    key(app, pygame.K_ESCAPE)
    assert app.paused
    frame(app, 60)
    hud = app.scene.hud
    t = hud._toasts[0]
    assert up(app) != first and len(hud._toasts) == 1          # the peel finished; the answer is up
    assert t.age == pytest.approx(style.TOAST_IN)              # dropped in whole, and waits unread
    before = pygame.image.tobytes(app.ui, "RGBA")
    frame(app, 120)
    assert pygame.image.tobytes(app.ui, "RGBA") == before      # and then nothing moves
    key(app, pygame.K_SPACE)                                   # carry on: it is read from there
    assert not app.paused
    steps(app, int((t.seconds - style.TOAST_IN) * 60) - 10)
    assert hud._toasts and hud._toasts[0] is t                 # its whole time on show


@needs_pause
@pytest.mark.parametrize("size", HELD_SIZES)
@pytest.mark.parametrize("preset", ["pad", "landed"])
def test_a_note_that_comes_while_held_shows_and_the_plate_keeps_clear_of_it(size, preset):
    app = flight(preset, size)
    key(app, pygame.K_ESCAPE)
    frame(app, 5)
    app._pad_note(("ready", "Xbox Wireless Controller"))      # plugged in while held
    frame(app, 40)
    hud = app.scene.hud
    assert "Xbox Wireless Controller" in up(app)
    assert hud._toast_rects, "the note is drawn"
    plate = app.pause.plate.rect
    assert plate.collidelist(hud._toast_rects) < 0, (plate, hud._toast_rects)
    for _ in range(30):                                        # placed once for it: it does not jitter
        frame(app)
        assert app.pause.plate.rect == plate


@needs_pause
@pytest.mark.parametrize("size", HELD_SIZES)
def test_held_with_high_enough_up_the_plate_leaves_the_call_to_act_whole(size):
    """2026-12-05 review: held on the run's first free flight at 1024x576 while "High enough! X now" was up, the
    plate sat on the toast's left end: the title card, the HUD, the rocket and the toast leave no spot clear of
    all. The toasts are kept clear (pause.toasts): the plate covers least of the rest, never the call to act."""
    app = flight("pad", size)
    key(app, pygame.K_SPACE)
    for _ in range(int(20 / DT)):
        steps(app)
        if "High enough" in up(app):
            break
    assert "High enough" in up(app)
    steps(app, 50)
    key(app, pygame.K_ESCAPE)
    assert app.paused
    frame(app, 30)
    hud = app.scene.hud
    assert hud._toasts[0].urgent and hud._toast_rects
    assert app.pause.plate.rect.collidelist(hud._toast_rects) < 0, (app.pause.plate.rect, hud._toast_rects)
    assert app.pause.plate.rect.collidelist(app_pause.toasts(app)) < 0


# ----------------------------------------------------------------------------
# the sound
# ----------------------------------------------------------------------------
@needs_pause
def test_the_one_shots_wait_with_a_held_flight_and_go_on_with_it(monkeypatch):
    log: list = []
    _channels(monkeypatch, log)
    app = flight("orbit")
    app.audio = LoggedAudio(log)
    key(app, pygame.K_ESCAPE)
    assert app.paused and app.pause.sound.shots
    assert log.index(("pause", 5)) < log.index(("play", "click"))     # held first: the click itself plays
    del log[:]
    steps(app, 30)
    assert not any(what in ("unpause", "fadeout") for what, _ in log)
    key(app, pygame.K_SPACE)                                   # carry on: they go on where they were
    assert not app.paused and not app.pause.sound.shots
    assert ("unpause", 5) in log and ("unpause", 6) in log and not any(w == "fadeout" for w, _ in log)


@needs_pause
@pytest.mark.parametrize("leave", [pygame.K_r, pygame.K_b])
def test_leaving_the_held_flight_lets_its_one_shots_fade(monkeypatch, leave):
    log: list = []
    _channels(monkeypatch, log)
    app = flight("orbit")
    key(app, pygame.K_ESCAPE)
    del log[:]
    key(app, leave)                                            # fly again, or the workshop
    assert not app.paused and not app.pause.sound.shots
    assert ("unpause", 5) in log and ("fadeout", 5) in log and ("fadeout", 6) in log


@needs_pause
def test_the_menu_from_a_held_flight_lets_its_one_shots_go(monkeypatch):
    log: list = []
    _channels(monkeypatch, log)
    app = flight("orbit")
    key(app, pygame.K_ESCAPE)
    key(app, pygame.K_ESCAPE)                                  # the second Esc: the menu
    assert not app.paused and not app.pause.sound.shots
    assert ("unpause", 5) in log


@needs_pause
def test_away_no_new_sound_starts_and_back_the_held_flights_one_shots_still_wait(monkeypatch):
    log: list = []
    _channels(monkeypatch, log)
    monkeypatch.setattr(app_pause.pygame.mixer, "get_init", lambda: (44100, -16, 2))
    monkeypatch.setattr(app_pause.pygame.mixer, "pause", lambda: log.append(("mixer", "pause")))
    monkeypatch.setattr(app_pause.pygame.mixer, "unpause", lambda: log.append(("mixer", "unpause")))
    monkeypatch.setattr(app_pause.pygame.mixer.music, "pause", lambda: None)
    monkeypatch.setattr(app_pause.pygame.mixer.music, "unpause", lambda: None)
    app = flight("orbit", pause_away=True)
    app.audio = LoggedAudio(log)
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    steps(app)
    assert app.paused and app.audio.master == 0.0             # a murmur's chirps, a click: nothing starts
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSGAINED))
    steps(app)
    assert app.audio.master == pytest.approx(0.8)              # as it was
    back = log.index(("mixer", "unpause"))
    assert ("pause", 5) in log[back:]                          # mixer.unpause let them go: held again
    key(app, pygame.K_w)                                       # a key carries on
    assert not app.paused and ("unpause", 5) in log[back:]


@needs_pause
def test_away_from_a_talking_scene_mutes_and_comes_back(monkeypatch):
    """A talking scene is not held, but its murmur must not chirp on while the mixer is paused."""
    from test_app_pause import bare

    from game.scenes.menu import start_story
    log: list = []
    monkeypatch.setattr(app_pause.pygame.mixer, "get_init", lambda: (44100, -16, 2))
    monkeypatch.setattr(app_pause.pygame.mixer, "pause", lambda: log.append(("mixer", "pause")))
    monkeypatch.setattr(app_pause.pygame.mixer, "unpause", lambda: log.append(("mixer", "unpause")))
    monkeypatch.setattr(app_pause.pygame.mixer.music, "pause", lambda: None)
    monkeypatch.setattr(app_pause.pygame.mixer.music, "unpause", lambda: None)
    app = bare(pause=True, pause_away=True)
    app.audio = LoggedAudio(log)
    if not start_story(app, "red_dust"):
        pytest.skip("no story mode")
    steps(app, 5)
    assert app.scene_name == "story"
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    steps(app)
    assert ("mixer", "pause") in log and app.audio.master == 0.0
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSGAINED))
    steps(app)
    assert app.audio.master == pytest.approx(0.8)


# ----------------------------------------------------------------------------
# the now-playing notice
# ----------------------------------------------------------------------------
@needs_pause
def test_the_notice_finishes_its_slide_and_waits_on_show_while_held():
    app = flight("orbit")
    app.music = SimpleNamespace(want=lambda track: False, track=None)      # the notice, as the music shows it
    app.now_playing.show("Lanterns in the Drift", "Far Lantern", None)
    steps(app, 3)                                              # sliding in
    key(app, pygame.K_ESCAPE)
    steps(app, int(np_mod.SLIDE_S * 60) + 2)
    assert app.now_playing.t == pytest.approx(np_mod.SLIDE_S)  # in, and resting
    steps(app, int((np_mod.HOLD_S + np_mod.SLIDE_S) * 60) + 60)
    assert app.now_playing.t == pytest.approx(np_mod.SLIDE_S)  # still on show: its time waits with the game
    key(app, pygame.K_SPACE)
    steps(app, int((np_mod.HOLD_S + np_mod.SLIDE_S) * 60) + 60)
    assert not 0.0 <= app.now_playing.t <= np_mod.SLIDE_S + np_mod.HOLD_S    # and goes once the game does


@needs_pause
def test_a_notice_leaving_as_the_pause_starts_finishes_leaving():
    app = flight("orbit")
    app.music = SimpleNamespace(want=lambda track: False, track=None)
    app.now_playing.show("Lanterns in the Drift", "Far Lantern", None)
    app.now_playing.t = np_mod.SLIDE_S + np_mod.HOLD_S + 0.05             # sliding out
    key(app, pygame.K_ESCAPE)
    steps(app, int(np_mod.SLIDE_S * 60) + 30)
    assert app.now_playing.t < 0.0                             # gone: it did not stop half out


# ----------------------------------------------------------------------------
# free flight's call-out
# ----------------------------------------------------------------------------
@needs_pause
@pytest.mark.parametrize("size", SIZES)
def test_free_flights_call_out_gives_way_to_the_plate_and_comes_back_where_it_was(size, monkeypatch):
    """At 1024x576 no spot is clear of the HUD, the toast, the notice, the rocket and the call-out at once:
    the plate sat on "A D Lean over a little". Held, the call-out is not drawn; the plate's rows say what to
    do. Carrying on, it is back in the same spot."""
    from game.scenes import flight_view
    drawn = []
    real = flight_view.draw_opening_callout

    def spy(ui, target, *a, **kw):
        plate = real(ui, target, *a, **kw)
        drawn.append(pygame.Rect(plate))
        return plate

    monkeypatch.setattr(flight_view, "draw_opening_callout", spy)
    app = flight("pad", size)
    key(app, pygame.K_SPACE)                                   # lit: the climb's plates follow
    steps(app, 150)                                            # "A D Lean over a little" is up
    assert app.scene.steps.step is not None and drawn
    before = drawn[-1]
    key(app, pygame.K_ESCAPE)
    del drawn[:]
    frame(app, 30)
    assert app.paused and not drawn and app.pause.plate is not None
    key(app, pygame.K_SPACE)
    assert drawn and drawn[0] == before


@needs_pause
def test_a_pad_flight_held_on_the_pad_shows_no_opening_call_out(monkeypatch):
    from game.scenes import flight_view
    drawn = []
    monkeypatch.setattr(flight_view, "draw_opening_callout",
                        lambda *a, **k: drawn.append(a) or pygame.Rect(0, 0, 1, 1))
    app = flight("pad", (1024, 576))
    steps(app, 30)
    assert drawn                                               # "Space lights the engine"
    key(app, pygame.K_ESCAPE)
    del drawn[:]
    frame(app, 10)
    assert not drawn
