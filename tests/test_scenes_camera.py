"""The flight camera (game/scenes/flight_camera.py), headless.

The camera only reads where the vessel is, so these tests move the vessel by
hand (round its orbit, down to the ground, up from the surface) and call
`FlightCamera.update` once per 1/60 s frame. No window, no renderer.
"""
from __future__ import annotations

import math

import pytest

from game.scenes.flight_camera import FlightCamera, _wrap

DT = 1.0 / 60.0
SIZE = (1280, 720)


def _put(world, radius: float, angle: float) -> None:
    v = world.vessel
    v.x, v.y = radius * math.cos(angle), radius * math.sin(angle)


def _weight(fc: FlightCamera) -> float:
    return (1.0 - fc.high) * (1.0 - fc.wide)


class _Turned:
    """How far the picture turned, frame by frame the short way (what the eye sees)."""

    def __init__(self, fc: FlightCamera) -> None:
        self.fc = fc
        self.last = fc.camera.rotation
        self.net = 0.0
        self.total = 0.0

    def tick(self) -> None:
        rot = self.fc.camera.rotation
        assert abs(rot) <= math.pi + 1e-9          # the roll is always kept within half a turn
        d = _wrap(rot - self.last)
        self.last = rot
        self.net += d
        self.total += abs(d)


def _laps(world, fc: FlightCamera, laps: int, frames_per_lap: int = 240) -> float:
    """Carry the vessel round its circular orbit (counter-clockwise). Returns its final angle."""
    v = world.vessel
    r, th0 = v.radius(), v.up_angle()
    th = th0
    for i in range(1, laps * frames_per_lap + 1):
        th = th0 + 2.0 * math.pi * i / frames_per_lap
        _put(world, r, th)
        fc.update(DT, world)
        assert abs(fc.camera.rotation) <= math.pi + 1e-9
    return th


def test_laps_of_a_low_orbit_do_not_spin_the_view_on_the_way_down(make_world):
    world = make_world("Hopper")
    world.place_in_orbit("moon", 40.0)
    fc = FlightCamera(SIZE)
    for _ in range(120):                           # let the zoom settle on the orbit framing
        fc.update(DT, world)
    assert 0.2 < _weight(fc) < 0.8                 # low enough that "ground is down" is partly on

    th = _laps(world, fc, 2)

    body = world.vessel.body
    r0 = world.vessel.radius()
    ground = body.surface_radius(th) + 5.0
    turned = _Turned(fc)
    for i in range(1, 301):                        # straight down to the ground in 5 s
        _put(world, r0 + (ground - r0) * i / 300, th)
        fc.update(DT, world)
        turned.tick()
    for _ in range(240):                           # and a few seconds standing there
        fc.update(DT, world)
        turned.tick()

    # Before the fix the two laps came out here as a whole extra turn of roll.
    assert abs(turned.net) < math.pi
    assert turned.total < math.pi
    # On the ground the ground is down.
    assert _weight(fc) == pytest.approx(1.0)
    assert abs(_wrap(fc.camera.rotation - (world.vessel.up_angle() - math.pi / 2))) < 1e-6


def test_after_laps_a_straight_up_climb_does_not_roll_the_view(make_world):
    world = make_world("Hopper")
    world.place_in_orbit("moon", 40.0)
    fc = FlightCamera(SIZE)
    for _ in range(120):
        fc.update(DT, world)
    _laps(world, fc, 3)

    # back on the ground at the top of the world (as R does: the camera is not snapped)
    angle = math.pi / 2                            # here "ground is down" and "world +y is up" agree
    world.place_landed("moon", angle)
    for _ in range(300):
        fc.update(DT, world)
    turned = _Turned(fc)
    r0 = world.vessel.radius()
    for i in range(1, 601):                        # straight up 300 m in 10 s
        _put(world, r0 + 0.5 * i, angle)
        fc.update(DT, world)
        turned.tick()
        assert fc.camera.rotation == pytest.approx(_wrap(world.vessel.up_angle() - math.pi / 2) * _weight(fc), abs=1e-9)
    assert _weight(fc) < 0.5                       # high enough that stale turns would have shown
    assert turned.total < math.radians(0.5)        # before the fix: three whole turns


def test_ordinary_flight_roll_is_up_times_weight(make_world):
    """With no lap in between, the roll is exactly (up - pi/2) * weight, as it always was."""
    world = make_world("Hopper")
    world.place_landed("moon", 2.0)
    fc = FlightCamera(SIZE)
    fc.update(DT, world)
    r0 = world.vessel.radius()
    for i in range(1, 900):                        # climb and drift a third of the way round
        th = 2.0 + 0.0012 * i
        _put(world, r0 + 2.0 * i, th)
        fc.update(DT, world)
        expect = _wrap(world.vessel.up_angle() - math.pi / 2) * _weight(fc)
        assert fc.camera.rotation == pytest.approx(expect, abs=1e-9)


# ---------------------------------------------------------------------------- a new world takes the vessel
def _vessel_on_screen(fc: FlightCamera, world) -> tuple[float, float]:
    return fc.camera.world_to_screen(*world.vessel.world_position(world.time))


def test_capture_by_another_world_does_not_jump_the_view(make_world):
    world = make_world("Hopper")
    world.place_in_orbit("moon", 2200.0)
    earth, moon = world.system.get("earth"), world.system.get("moon")
    world._switch_body(earth)                      # the same spot, still Earth's: just before the capture
    fc = FlightCamera(SIZE)
    for _ in range(240):
        fc.update(DT, world)
    assert fc._carry == (0.0, 0.0)
    before = _vessel_on_screen(fc, world)

    world._switch_body(moon)                       # the vessel has not moved; only its world changed
    fc.update(DT, world)
    carried = math.hypot(*fc._carry)               # in half-heights: what the view would have jumped
    jump_px = carried * SIZE[1] * 0.5
    assert jump_px > 10.0
    after = _vessel_on_screen(fc, world)
    assert math.hypot(after[0] - before[0], after[1] - before[1]) < 0.2 * jump_px

    for _ in range(300):                           # it eases away
        fc.update(DT, world)
    assert math.hypot(*fc._carry) < 1e-3 * carried


def test_steady_orbit_has_no_carry(make_world):
    world = make_world("Hopper")
    world.place_in_orbit("earth", 200.0)
    fc = FlightCamera(SIZE)
    for _ in range(60):
        fc.update(DT, world)
    _laps(world, fc, 1, frames_per_lap=600)
    assert fc._carry == (0.0, 0.0)


def test_snap_forgets_the_carry(make_world):
    world = make_world("Hopper")
    world.place_in_orbit("moon", 2200.0)
    world._switch_body(world.system.get("earth"))
    fc = FlightCamera(SIZE)
    for _ in range(60):
        fc.update(DT, world)
    world._switch_body(world.system.get("moon"))
    fc.update(DT, world)
    assert fc._carry != (0.0, 0.0)
    fc.snap()
    assert fc._carry == (0.0, 0.0) and fc._last_focus is None
