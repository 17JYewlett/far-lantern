"""The escape tower and injected failures: separation, the motor, jettison, joint leaks and break-up."""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import World, generate_system, parts, starter_designs
from game.sim import orbit as O
from game.sim.missions import mission_designs

DT = config.PHYSICS_DT
POD_GROUP = ["pod", "parachute", "escape_tower"]


def lantern(system=None):
    return World(system or generate_system(), mission_designs()["long_lantern"])


def climb(w, seconds):
    """Full throttle straight up (the steering help holds the pad heading)."""
    w.vessel.input_throttle = 1.0
    events = []
    end = w.time + seconds
    while w.time < end - 1e-9:
        w.simulate(DT)
        events.extend(w.drain_events())
    return events


def fly(w, seconds, on_step=None):
    events = []
    end = w.time + seconds
    while w.time < end - 1e-9:
        if on_step is not None:
            on_step(w)
        w.simulate(DT)
        events.extend(w.drain_events())
        if w.vessel.destroyed or any(e.kind == "landed" for e in events):
            break
    return events


def kinds(events):
    return [e.kind for e in events]


def abort_run(leak_after: float, react: float | None, seconds: float = 120.0):
    """Liftoff at t = 0, a leak `leak_after` s later, the tower fired `react` s after that (None: never)."""
    w = lantern()
    assert w.inject_failure("booster", "joint_leak", leak_after)
    state = {"fired": False}

    def pilot(world):
        if react is not None and not state["fired"] and world.time >= leak_after + react:
            world.vessel.input_throttle = 0.0
            state["fired"] = world.fire_escape()
            world.deploy_parachutes()

    w.vessel.input_throttle = 1.0
    return w, fly(w, seconds, pilot)


# ------------------------------------------------------------------ the tower
def test_the_tower_row_is_a_motor_that_is_not_an_engine():
    p = parts.get("escape_tower")
    assert (p.category, p.width, p.height, p.mount) == ("utility", 2, 2, "stack")
    assert p.escape_thrust > 0.0 and 0.5 < p.escape_burn < 3.0 and p.thrust == 0.0
    assert mission_designs()["long_lantern"].validate()[0]


def test_firing_separates_the_pod_group_and_drops_the_rest():
    w = lantern()
    climb(w, 2.0)
    before = len(w.debris)
    assert w.escape_ready() and w.fire_escape()
    events = w.drain_events()
    fired = next(e for e in events if e.kind == "escape_fired")
    assert sorted(p.part_id for p in w.vessel.design.parts) == sorted(POD_GROUP)
    assert fired.data["dropped_parts"] == 7 and fired.data["thrust"] == parts.get("escape_tower").escape_thrust
    assert len(w.debris) == before + 1 and len(w.debris[-1].design.parts) == 7
    assert w.escape_burning() and not w.escape_ready() and not w.fire_escape()     # it fires once


def test_the_motor_pulls_up_and_to_the_right_then_the_tower_lets_go():
    w = lantern()
    climb(w, 2.0)
    v = w.vessel
    w.fire_escape()
    w.drain_events()
    v0 = v.speed()
    assert len(v.plumes()) == 0                              # plumes appear with the first burning step
    w.simulate(DT)
    assert len(v.plumes()) == 2
    ext_fwd, ext_right = v.ext_fwd, v.ext_right
    assert ext_fwd > 0.0 and ext_right == pytest.approx(ext_fwd * config.SIM_ESCAPE_SIDE_FRACTION)
    events = fly(w, parts.get("escape_tower").escape_burn + 0.05)
    assert "escape_jettisoned" in kinds(events)
    assert sorted(p.part_id for p in v.design.parts) == ["parachute", "pod"]
    assert any([p.part_id for p in d.design.parts] == ["escape_tower"] for d in w.debris)
    assert v.speed() > v0 + 10.0 and not w.escape_burning() and not w.chute_blocked((4, 10))


def test_the_tower_needs_a_pod_below_it():
    assert not World(generate_system(), starter_designs()["Starter"]).fire_escape()
    w = World(generate_system(), mission_designs()["cold_soak"])        # no pod at all
    assert not w.escape_ready() and not w.fire_escape()


def test_a_pad_abort_comes_down_safely_on_the_chute():
    w = lantern()
    assert w.fire_escape()
    w.deploy_parachutes()
    events = fly(w, 60.0)
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["speed"] < 6.0 and touch.data["safe"] and touch.data["under_chute"]
    assert "landed" in kinds(events) and not w.vessel.destroyed


def test_rails_warp_waits_for_the_escape_motor():
    w = lantern()
    w.place_in_orbit("earth", 400.0)
    w.fire_escape()
    w.simulate(DT)
    ok, reason = w.set_warp(4)
    assert not ok and "escape motor" in reason
    fly(w, 2.0)
    assert w.set_warp(4)[0]


# ------------------------------------------------------------------ failures
def test_inject_failure_finds_parts_by_id_or_cell_and_checks_the_kind():
    w = lantern()
    assert w.inject_failure("booster", "joint_leak", 5.0)
    assert w.failures[-1].part.key == (3, 1)                 # lowest row, then leftmost
    assert w.inject_failure((6, 1), "joint_leak", 5.0) and w.failures[-1].part.key == (6, 1)
    assert not w.inject_failure("decoupler", "joint_leak", 5.0)
    with pytest.raises(ValueError):
        w.inject_failure("booster", "fire", 5.0)
    w.clear_failures()
    assert w.failures == []


def test_a_joint_leak_shows_a_side_plume_and_shoves_the_stack():
    w = lantern()
    v = w.vessel
    w.inject_failure("booster", "joint_leak", 2.0)
    events = climb(w, 1.9)
    assert "failure" not in kinds(events)
    plumes_before = len(v.plumes())
    events = climb(w, 1.5)
    leak = next(e for e in events if e.kind == "failure")
    assert leak.data["failure"] == "joint_leak" and leak.data["part_id"] == "booster"
    assert leak.data["breakup_in"] == config.SIM_LEAK_BREAKUP_S and leak.time == pytest.approx(2.0, abs=DT)
    assert len(v.plumes()) == plumes_before + 1
    side = v.plumes()[-1]
    # the left booster leaks out of the left side: its plume points away from the centreline
    left = (math.cos(v.angle + math.pi / 2), math.sin(v.angle + math.pi / 2))
    assert math.cos(side.angle) * left[0] + math.sin(side.angle) * left[1] > 0.8
    assert v.ext_right > 0.0 and v.ext_fwd < 0.0             # pushed toward the right, thrust lost
    assert w.leaking()


def test_a_leaking_booster_keeps_its_grip_when_its_partner_drops():
    w = lantern()
    w.inject_failure("booster", "joint_leak", 6.5)           # after the boosters run dry
    events = climb(w, 6.4)
    drops = [e for e in events if e.kind == "booster_dropped"]
    assert len(drops) == 1 and drops[0].data["side"] > 0.0   # the right one went; the left one is held
    assert sum(p.part_id == "booster" for p in w.vessel.design.parts) == 1


def test_a_missed_abort_breaks_the_stack_up():
    w, events = abort_run(2.0, None, seconds=20.0)
    breakup = next(e for e in events if e.kind == "breakup")
    assert breakup.data["on_vessel"] is True and breakup.time == pytest.approx(2.0 + config.SIM_LEAK_BREAKUP_S, abs=2 * DT)
    crash = next(e for e in events if e.kind == "crash")
    assert crash.data["cause"] == "breakup" and w.vessel.destroyed
    assert breakup.data["pieces"] == 10


@pytest.mark.parametrize("react", [0.5, 1.5, 3.0])
def test_firing_within_the_window_brings_the_pod_down_gently(react):
    w, events = abort_run(2.0, react)
    assert "crash" not in kinds(events)
    breakup = next(e for e in events if e.kind == "breakup")
    assert breakup.data["on_vessel"] is False                # only the abandoned stack comes apart
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["speed"] < 6.0 and touch.data["safe"] and touch.data["under_chute"]
    landed = next(e for e in events if e.kind == "landed")
    assert landed.data["upright"] and landed.time < 2.0 + react + 60.0
    assert sorted(p.part_id for p in w.vessel.design.parts) == ["parachute", "pod"]


def test_a_failure_whose_part_has_gone_never_starts():
    w = lantern()
    climb(w, 1.0)
    w.inject_failure("booster", "joint_leak", 3.0)
    w.fire_escape()
    events = fly(w, 6.0)
    assert "failure" not in kinds(events) and "breakup" not in kinds(events)
    assert w.failures[0].state == "void"


def test_placing_forgets_planned_failures_and_aborts_are_deterministic():
    w = lantern()
    w.inject_failure("booster", "joint_leak", 3.0)
    w.place_on_pad()
    assert w.failures == []

    def outcome():
        world, _ = abort_run(2.0, 1.0, seconds=60.0)
        v = world.vessel
        return (world.time, v.x, v.y, v.angle, len(world.debris))
    assert outcome() == outcome()


def test_the_abort_lands_well_away_from_the_falling_stack():
    w, events = abort_run(2.0, 1.0)
    pad = w.system.pad_angle
    metres = abs(O.wrap_angle(w.vessel.up_angle() - pad)) * w.system.home.radius
    assert 40.0 < metres < 600.0
