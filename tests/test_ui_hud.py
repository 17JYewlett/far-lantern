"""The flight HUD's logic (game/ui/hud.py), headless: titles, toasts, the landing aid's marker.

A Hud bakes its panels into plain pygame Surfaces, so it needs fonts but no
window. Nothing here opens one.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # belt and braces: never a window from a test
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.ui import Hud, HudState, style  # noqa: E402
from game.ui import hud_parts as parts  # noqa: E402
from game.ui.hud import brake_height  # noqa: E402

SIZE = (1600, 900)


@pytest.fixture(scope="module")
def hud_size():
    pygame.font.init()
    return SIZE


def _flying() -> HudState:
    return HudState(body_name="Tarn", situation="flying", altitude=2238.0, speed=18.8,
                    vertical_speed=-4.0, horizontal_speed=18.0, fuel_frac=0.4, throttle=0.0)


def _settled(hud: Hud) -> None:
    hud.draw(pygame.Surface(SIZE, pygame.SRCALPHA), _flying())
    for _ in range(240):                           # long enough for the eased numbers to arrive
        hud.update(1.0 / 60.0)


# ------------------------------------------------------------------------- titles
def test_prime_title_leaves_the_readouts_alone(hud_size):
    hud = Hud(hud_size)
    _settled(hud)
    shown, target = dict(hud._shown), dict(hud._target)
    hud.prime_title("NIB", "is waking")
    assert hud._shown == shown and hud._target == target
    hud.update(1.0 / 60.0)
    assert hud._shown["altitude"] == pytest.approx(2238.0, rel=1e-3)
    assert hud._shown["fuel_frac"] == pytest.approx(0.4, rel=1e-3)
    assert any(k[0] == "NIB" for k in hud._title_cache)     # and the title is baked


def test_scene_prime_title_bakes_once_without_touching_the_readouts(hud_size):
    from game.scenes.flight import FlightScene
    hud = Hud(hud_size)
    _settled(hud)
    calls = []
    real = hud._title
    hud._title = lambda text, sub: calls.append((text, sub)) or real(text, sub)
    shown = dict(hud._shown)
    scene = SimpleNamespace(_primed=set(), hud=hud)
    FlightScene.prime_title(scene, "NIB", "is waking")
    FlightScene.prime_title(scene, "NIB", "is waking")
    assert calls == [("NIB", "is waking")]
    assert hud._shown == shown


# ------------------------------------------------------------------------- toasts
def test_a_repeated_toast_refreshes_instead_of_stacking(hud_size):
    hud = Hud(hud_size)
    hud.toast("Time will not go any faster than that.", "info", 3.0)
    for _ in range(5):
        hud.update(0.2)
        hud.toast("Time will not go any faster than that.", "info", 3.0)
    assert len(hud._toasts) == 1
    assert hud._toasts[0].age <= style.TOAST_IN + 1e-9       # its clock restarted, past the slide-in


def test_toasts_in_the_same_moment_join_one_decal(hud_size):
    hud = Hud(hud_size)
    hud.toast("Nib stirs. Dust glitters where you landed.", "discovery", 6.0)
    hud.toast("1 of 5 worlds awake.", "info", 6.0)
    assert len(hud._toasts) == 1                   # one decal says both: one note in the top band
    t = hud._toasts[0]
    assert t.kind == "discovery" and t.lines[-1] == "1 of 5 worlds awake." and len(t.lines) >= 2
    hud.toast("1 of 5 worlds awake.", "info", 6.0)      # a repeat of either refreshes the joined decal
    assert len(hud._toasts) == 1


def test_a_later_toast_waits_for_the_one_before_to_peel_off(hud_size):
    hud = Hud(hud_size)
    ui = pygame.Surface(SIZE, pygame.SRCALPHA)
    hud.toast("Liftoff.", "info", 5.0)
    for _ in range(30):
        hud.update(1.0 / 60.0)
    hud.toast("Out of the air. Stars ahead.", "info", 3.0)
    first, second = hud._toasts
    leaves = style.TOAST_MIN_READ_S + style.TOAST_OUT
    assert first.seconds == pytest.approx(leaves)                   # the first leaves early, once it has been read
    hud.update(1.0 / 60.0)
    assert second.age == 0.0                                        # ... and the second waits its turn
    hud.draw(ui, _flying())
    sizes = [(t.surf.get_width() // hud.k, t.surf.get_height() // hud.k) for t in (first, second)]
    assert [(r.w, r.h) for r in hud._occ if (r.w, r.h) in sizes] == [sizes[0]]     # one toast on screen
    while first.age < leaves - 0.05:
        hud.update(1.0 / 60.0)
        assert first in hud._toasts and second.age == 0.0          # still up, still waiting
    for _ in range(40):
        hud.update(1.0 / 60.0)
    assert hud._toasts == [second] and second.age > 0.0
    hud.toast("Stage away.", "info")
    hud.toast("Back into the air.", "warn")         # a third in the same moment joins the waiting one
    assert len(hud._toasts) == 2


def test_a_toast_is_read_for_its_minimum_before_a_newer_one_takes_its_place(hud_size):
    """2026-12-03: the world-waking line was wiped after a third of a second by the goal split timed on the
    same landing. A toast now stays TOAST_MIN_READ_S before a newer one replaces it, and a plain note waiting
    gives way to a still newer one (joining counts from a toast's arrival, not its time on screen)."""
    hud = Hud(hud_size)
    dt = 1.0 / 60.0
    hud.toast("The Moon stirs. Dust glitters where you landed.", "discovery", 6.0)
    for _ in range(18):                                             # 0.3 s: past the moment toasts join in
        hud.update(dt)
    hud.toast("On the way: Land on the Moon in 01:42.", "info", 5.0)
    first, second = hud._toasts
    frames = 18
    while first in hud._toasts:
        hud.update(dt)
        frames += 1
    assert frames * dt >= style.TOAST_MIN_READ_S                    # read, then it peels off
    hud.update(dt)
    assert hud._toasts == [second] and second.age > 0.0             # ... and the second shows after it
    hud.toast("A short note.", "info", 1.0)                         # a toast whose own time is shorter ...
    hud.update(0.5)
    hud.toast("Another note.", "info", 3.0)
    assert hud._toasts[0].seconds <= 5.0                            # ... never gains time from the minimum
    newest = Hud(hud_size)
    newest.toast("Up.", "info", 3.0)
    for _ in range(30):
        newest.update(dt)
    newest.toast("Waiting.", "info", 3.0)
    waiting = newest._toasts[1]
    for _ in range(30):
        newest.update(dt)
    assert newest._toasts[1] is waiting and waiting.age == 0.0      # it really waits, half a second now
    newest.toast("Newer still.", "warn", 3.0)                       # not the same moment: it does not join ...
    assert [(t.lines, t.kind) for t in newest._toasts] == [(("Up.",), "info"), (("Newer still.",), "warn")]
    # ... and it takes the place of the plain note waiting, not of the one up


def _fronts(hud: Hud, seconds: float) -> list[tuple[str, float]]:
    """Run the HUD at 60 frames a second: each toast that came to the front, and the seconds it was up."""
    fronts: list = []
    for _ in range(int(seconds * 60)):
        hud.update(1.0 / 60.0)
        if hud._toasts:
            t = hud._toasts[0]
            if not fronts or fronts[-1][0] is not t:
                fronts.append([t, 0.0])
            fronts[-1][1] = t.age
    return [(" ".join(t.lines), up) for t, up in fronts]


def test_a_waiting_toast_with_news_is_never_pushed_out(hud_size):
    """2026-12-04 (the verifier's firm landing): parts broke off, then a firm touchdown woke the Moon. The
    waking line waited behind the parts toast and the goal split, arriving with it, took its place. News
    (style.TOAST_KEEP) now keeps its turn; a plain note waiting gives way."""
    dt = 1.0 / 60.0
    hud = Hud(hud_size)
    hud.toast("3 parts have left us. We press on.", "warn", 3.0)
    for _ in range(24):
        hud.update(dt)
    hud.toast("Oof. That was firm.", "warn", 2.5)                   # waits: a plain note
    for _ in range(24):                                             # the parts line has been up 0.8 s
        hud.update(dt)
    wake = "The Moon stirs.\nDust glitters where you landed.\nThe Moon is awake."
    split = "On the way: Land on the Moon\nand wake a world in 00:07."
    hud.toast(wake, "discovery", 6.0)                               # in one frame: three lines ...
    hud.toast(split, "info", 5.0)                                   # ... and two, too many for one decal
    assert [len(t.lines) for t in hud._toasts] == [1, 3, 2]         # the plain note gave way; both wait
    for _ in range(24):
        hud.update(dt)
    hud.toast("This is already normal time.", "warn", 3.0)          # a later plain note: the split gives way,
    assert [t.lines[0] for t in hud._toasts] == ["3 parts have left us. We press on.", "The Moon stirs.",
                                                 "This is already normal time."]     # the waking line does not
    fronts = _fronts(hud, 12.0)
    assert [line.split(".")[0] for line, _ in fronts] == ["3 parts have left us", "The Moon stirs",
                                                          "This is already normal time"]
    assert fronts[1][1] >= style.TOAST_MIN_READ_S                   # the waking line is read


def test_a_goal_made_waits_its_turn_behind_the_orbit_and_is_read(hud_size):
    """2026-12-04 (the verifier's autopilot orbit at 1024 x 576): "In orbit" was up, "Round Earth in 00:37"
    waited, and the autopilot's "done" took its place. The goal made now comes to the front, then the next
    goal; the autopilot's plain note gives way to that."""
    dt = 1.0 / 60.0
    hud = Hud(hud_size)
    hud.toast("In orbit around Earth! X, engine off, and enjoy the view.", "good", 5.0)
    for _ in range(18):
        hud.update(dt)
    hud.toast("Round Earth in 00:37. Nippy!", "good", 5.0)
    for _ in range(23):
        hud.update(dt)
    hud.toast("Autopilot done. She is yours.", "info", 3.0)
    for _ in range(120):
        hud.update(dt)
    hud.toast("Next: Home again. Up above the air, then back down by the pad.", "info", 5.0)
    fronts = [line for line, _ in _fronts(hud, 15.0)]
    assert fronts == ["In orbit around Earth! X, engine off, and enjoy the view.", "Round Earth in 00:37. Nippy!",
                      "Next: Home again. Up above the air, then back down by the pad."]


def test_a_full_queue_lets_a_plain_note_go_first(hud_size):
    hud = Hud(hud_size)
    hud.toast("Up.", "info", 3.0)
    for i in range(style.TOAST_QUEUE):
        for _ in range(30):
            hud.update(1.0 / 60.0)
        hud.toast(f"News {i}.", "good", 3.0)
    for _ in range(30):
        hud.update(1.0 / 60.0)
    hud.toast("A plain note.", "info", 3.0)                         # no room: the plain note is the one to go
    assert [t.lines[0] for t in hud._toasts] == ["Up."] + [f"News {i}." for i in range(style.TOAST_QUEUE)]
    hud.toast("More news.", "danger", 3.0)                          # all news: the oldest waiting goes
    assert [t.lines[0] for t in hud._toasts][1:] == [f"News {i}." for i in range(1, style.TOAST_QUEUE)] + \
        ["More news."]


def test_a_toast_up_is_not_held_by_its_own_repeats_while_another_waits(hud_size):
    hud = Hud(hud_size)
    hud.toast("Time will not go any faster than that.", "warn", 3.0)
    for _ in range(30):
        hud.update(1.0 / 60.0)
    hud.toast("Steering: free.", "info", 2.0)
    for frame in range(60 * 4):                                     # pressed again and again, every few frames
        hud.update(1.0 / 60.0)
        if frame % 7 == 0:
            hud.toast("Time will not go any faster than that.", "warn", 3.0)
        if hud._toasts[0].lines[0].startswith("Steering"):
            break
    assert hud._toasts[0].lines[0] == "Steering: free."             # it came up, after the first had its read
    assert hud._toasts[0].age < 0.5 and frame / 60.0 < style.TOAST_MIN_READ_S + style.TOAST_OUT


ESC_NOTE = "Esc again for the menu. Your rocket will wait."


def _up(hud: Hud, text: str) -> bool:
    return bool(hud._toasts) and any(t == text for t, _ in hud._toasts[0].keys)


def test_an_answer_to_a_press_comes_up_at_once_and_a_later_note_does_not_wipe_it(hud_size):
    """2026-12-04 (the verifier's Esc in orbit, round 2): "Esc again for the menu" waited behind "In orbit" and
    the goal made for their reads, then a plain note took its place, so it showed after the App's window for the
    second Esc had closed, or never. An answer (now=True) comes up at once; up or waiting, a later note does not
    take its place; the news it went ahead of keeps its turn."""
    dt = 1.0 / 60.0
    hud = Hud(hud_size)
    hud.toast("In orbit around Earth! X, engine off, and enjoy the view.", "good", 5.0)
    for _ in range(18):                                             # up 0.3 s
        hud.update(dt)
    hud.toast("Round Earth in 00:37. Nippy!", "good", 5.0)          # news, waiting its turn
    hud.toast(ESC_NOTE, "info", 3.0, now=True)                      # the same moment: an answer does not join it
    assert [t.keys[0][0] for t in hud._toasts] == ["In orbit around Earth! X, engine off, and enjoy the view.",
                                                   ESC_NOTE, "Round Earth in 00:37. Nippy!"]
    for _ in range(18):                                             # the orbit line peels off ...
        hud.update(dt)
    hud.toast("The autopilot has done its bit.", "info", 3.0)       # ... a later plain note: the answer stays
    frames = 18
    while not _up(hud, ESC_NOTE):
        hud.update(dt)
        frames += 1
    assert frames <= round((style.TOAST_OUT + dt) / dt)            # up within the peel, and a frame
    fronts = _fronts(hud, 12.0)
    assert [line for line, _ in fronts] == [" ".join(parts.toast_lines(text, hud._toast_text_w(kind))) for text, kind
                                            in ((ESC_NOTE, "info"), ("Round Earth in 00:37. Nippy!", "good"),
                                                ("The autopilot has done its bit.", "info"))]
    assert fronts[0][1] >= style.TOAST_MIN_READ_S                   # read: the later notes wait for it


def test_a_newer_answer_replaces_the_last_at_once(hud_size):
    """The steering help pressed three times, 0.3 s apart: the toast names the mode the rocket is in, within a
    peel of the last press (it named a mode the rocket had left for 1.4 s). An answer still waiting gives way
    to a newer answer."""
    dt = 1.0 / 60.0
    hud = Hud(hud_size)
    modes = ["Steering help: point the way we are going.", "Steering help: point backwards, for braking.",
             "Steering help: point straight up."]
    seen = []
    for i, line in enumerate(modes):
        hud.toast(line, "info", 2.0, now=True)
        for _ in range(18 if i < 2 else 0):
            hud.update(dt)
            seen.append(" ".join(hud._toasts[0].lines))
    frames = 0
    while not _up(hud, modes[2]):
        hud.update(dt)
        frames += 1
        seen.append(" ".join(hud._toasts[0].lines))
    assert frames <= round((style.TOAST_OUT + dt) / dt)
    assert not any(line == modes[1] for line in seen)               # the middle answer was already old: skipped


def test_answering_marks_what_is_said_until_the_next_update(hud_size):
    """The flight marks a press as it hands it on (FlightReport): what is said before the next update answers
    it. Answers to one press that do not fit one decal are read in turn."""
    dt = 1.0 / 60.0
    hud = Hud(hud_size)
    hud.toast("Out of the air. Stars ahead.", "info", 3.0)
    for _ in range(30):
        hud.update(dt)
    hud.answering()
    torn, hint = "The chute tore off.\nToo fast for it.\nGone for good.", "Open it slower.\nIt likes a gentle sky."
    hud.toast(torn, "warn", 3.0)                                    # three lines and two: too many for one decal
    hud.toast(hint, "info", 4.0)
    assert [(t.keys[0][0], t.now) for t in hud._toasts] == [("Out of the air. Stars ahead.", False),
                                                            (torn, True), (hint, True)]
    for _ in range(30):                                             # a later moment: the mark has gone, and
        hud.update(dt)                                              # the note before has peeled off
    hud.toast("This one answers nothing.", "info", 3.0)
    assert not hud._toasts[-1].now
    fronts = _fronts(hud, 12.0)
    assert [line.split(".")[0] for line, _ in fronts] == ["The chute tore off", "Open it slower",
                                                          "This one answers nothing"]
    assert fronts[0][1] >= style.TOAST_MIN_READ_S                   # answers to one press are read in turn


def test_with_no_read_time_a_newer_toast_replaces_the_one_up_at_once(hud_size):
    """A story flight (FlightReport.use_clock) sets read_s to 0: its toasts answer the player's keys, so each
    newer one takes the place of the one up at once, as before."""
    hud = Hud(hud_size)
    hud.read_s = 0.0
    hud.toast("Steering help: point the way we are going.", "info", 2.0)
    for _ in range(18):
        hud.update(1.0 / 60.0)
    hud.toast("Fuel is gone. Coasting now.", "warn", 4.0)
    up = hud._toasts[0]
    assert up.seconds == pytest.approx(up.age + style.TOAST_OUT)


def test_reserved_rects_push_toasts_aside_and_count_as_occupied(hud_size):
    from game.ui import kit
    hud = Hud(hud_size)
    ui = pygame.Surface(SIZE, pygame.SRCALPHA)
    panel = pygame.Rect(8, 4, 200, 120)            # a story's objectives and radio strip, top left
    hud.reserve([panel])
    hud.draw(ui, _flying())                        # the first draw lays out the lane
    hud.toast("The autopilot has done its bit. Over to you.", "info", 9.0)
    for _ in range(20):
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, _flying())
    toast = hud._occ[-1]
    assert not toast.colliderect(panel), (toast, panel)
    assert kit.rect_to_screen(panel, hud.k) in hud.occupied()       # labels on the world step out of its way
    hud.reserve([])
    assert kit.rect_to_screen(panel, hud.k) not in hud.occupied()


# ------------------------------------------------------------------------- landing aid
def test_brake_marker_leads_the_physics_by_the_reaction_time():
    descent, safe, decel = 27.0, 6.0, 12.0
    physics = (descent ** 2 - safe ** 2) / (2.0 * decel)
    assert style.LANDING_AID_REACTION > 0.0
    assert brake_height(descent, safe, decel) == pytest.approx(physics + descent * style.LANDING_AID_REACTION)


def test_brake_marker_is_zero_when_already_slow_enough():
    assert brake_height(5.0, 6.0, 12.0) == 0.0
    assert brake_height(6.0, 6.0, 12.0) == 0.0
