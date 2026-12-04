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
    same landing. A toast now stays TOAST_MIN_READ_S before a newer one replaces it, and a still newer one
    replaces the one waiting."""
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
    newest.update(0.5)
    newest.toast("Waiting.", "info", 3.0)
    newest.update(0.5)
    newest.toast("Newer still.", "info", 3.0)                       # supersedes the one waiting, not the one up
    assert [t.lines[0] for t in newest._toasts] == ["Up.", "Newer still."]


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
