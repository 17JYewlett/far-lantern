"""Parachutes: packed, armed, open, torn and spent; drag only in air; safe touchdowns under a canopy."""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import PlacedPart, RocketDesign, World, generate_system, parts
from game.sim.parachute import ChuteState

DT = config.PHYSICS_DT
POD = [("pod", 4, 0), ("parachute", 4, 2)]
CANISTER = [("canister", 4, 0), ("parachute", 4, 1)]


def world_with(rows, body_id="earth", angle=math.pi / 2, system="sol"):
    w = World(generate_system(system=system), RocketDesign("t", [PlacedPart(*r) for r in rows]))
    if w.vessel.body.id != body_id:
        w.place_landed(body_id, angle)
    return w


def lift(w, height, down_speed=0.0, sas="hold"):
    """Raise the vessel `height` metres above where it stands, falling at `down_speed`, and let go."""
    v = w.vessel
    up = v.up_angle()
    v.x += math.cos(up) * height
    v.y += math.sin(up) * height
    v.vx, v.vy = -math.cos(up) * down_speed, -math.sin(up) * down_speed
    v.landed = v.in_contact = False
    v.sas_mode = sas
    w._air_time = 1.0
    return v


def run_until_landed(w, seconds=120.0):
    events = []
    end = w.time + seconds
    while w.time < end:
        w.simulate(DT)
        events.extend(w.drain_events())
        if w.vessel.destroyed or any(e.kind == "landed" for e in events):
            break
    return events


def first(events, kind):
    return next(e for e in events if e.kind == kind)


def test_the_parachute_row_is_a_small_stack_cap_with_a_big_canopy():
    p = parts.get("parachute")
    assert (p.category, p.width, p.height, p.mount) == ("utility", 2, 1, "stack")
    assert p.chute_area > 100.0 and p.drag_coefficient < 1.0 and p.dry_mass < 40.0
    assert "parachute" in parts.PALETTE_ORDER
    assert sum(1 for q in parts.CATALOG.values() if q.chute_area > 0.0) == 1


def test_a_pod_dropped_from_the_top_of_earths_air_lands_under_6_ms_on_its_chute():
    w = world_with(POD)
    lift(w, w.system.home.atmosphere_height - 3.0)
    assert w.deploy_parachutes() == "armed"                 # not falling yet: it waits
    events = run_until_landed(w)
    opened = first(events, "chute_open")
    assert opened.data["auto"] is True and opened.data["q"] < config.SIM_CHUTE_AUTO_Q
    touch = first(events, "touchdown")
    assert touch.data["speed"] < 6.0 and touch.data["safe"] and touch.data["under_chute"]
    landed = first(events, "landed")
    assert landed.data["upright"] and not w.vessel.destroyed
    assert any(e.kind == "chute_spent" for e in events) and w.chute_state() == "spent"
    assert not any(e.kind in ("part_destroyed", "crash") for e in events)


def test_a_canister_on_its_chute_lands_gently_and_survives():
    w = world_with(CANISTER)
    lift(w, 600.0)
    w.deploy_parachutes()
    events = run_until_landed(w)
    touch = first(events, "touchdown")
    assert touch.data["speed"] < 6.0 and touch.data["safe"]
    assert [p.part_id for p in w.vessel.design.parts] == ["canister", "parachute"]
    assert not any(e.kind == "part_destroyed" for e in events)
    assert parts.get("canister").impact_tolerance > 6.0


def test_without_its_chute_the_same_fall_is_a_crash():
    w = world_with(POD)
    lift(w, 300.0)
    events = run_until_landed(w)
    assert any(e.kind in ("crash", "part_destroyed") for e in events)


def test_pressing_while_falling_through_air_opens_at_once():
    w = world_with(POD)
    lift(w, 40.0, down_speed=30.0)
    assert w.deploy_parachutes() == "open"
    opened = first(w.drain_events(), "chute_open")
    assert opened.data["auto"] is False and opened.data["speed"] == pytest.approx(30.0, abs=0.5)
    assert w.chute_open() and w.chute_state() == "open"
    events = run_until_landed(w)
    assert first(events, "touchdown").data["speed"] < 6.0


def test_opening_against_too_much_air_tears_the_canopy():
    w = world_with(POD)
    v = lift(w, 3.0, down_speed=55.0)                       # low and fast: q is far above the limit
    safe = w.chute_safe_speed()
    assert 30.0 < safe < 55.0
    assert w.deploy_parachutes() == "torn"
    events = w.drain_events()
    torn = first(events, "chute_torn")
    assert torn.data["q"] > config.SIM_CHUTE_OPEN_MAX_Q and torn.data["safe_speed"] == pytest.approx(safe)
    assert first(events, "part_destroyed").data["part_id"] == "parachute"
    assert [p.part_id for p in v.design.parts] == ["pod"] and w.chute_state() == "none"
    assert w.deploy_parachutes() == "none"


def test_an_armed_chute_waits_while_climbing_and_opens_on_the_way_down():
    w = world_with(POD)
    v = lift(w, 20.0, down_speed=-30.0)                      # thrown upward
    assert w.deploy_parachutes() == "armed"
    opened_at_climb = []
    while w.time < 12.0:
        w.simulate(DT)
        for e in w.drain_events():
            if e.kind == "chute_open":
                opened_at_climb.append(v.vertical_speed())
        if opened_at_climb:
            break
    assert opened_at_climb and opened_at_climb[0] < 0.0


def test_a_chute_does_nothing_without_air():
    w = world_with(POD, body_id="moon", angle=1.0)
    v = lift(w, 60.0)
    assert w.chute_safe_speed() == math.inf
    assert w.deploy_parachutes() == "armed"
    w.simulate(3.0)
    assert w.chute_state() == "armed" and not any(e.kind == "chute_open" for e in w.drain_events())
    g = v.body.mu / (v.x * v.x + v.y * v.y)                 # gravity up here (a small moon thins out fast)
    assert v.speed() == pytest.approx(g * 3.0, rel=0.05)     # plain free fall


def test_canopy_drag_scales_with_the_air_density():
    w = world_with(POD)
    v = lift(w, 0.0, down_speed=10.0)
    w._chutes[(4, 2)] = ChuteState("open", opened_at=-100.0)  # fully inflated
    pulls = []
    for height in (20.0, 70.0):
        up = v.up_angle()
        r = w.system.home.radius + height + 2.0
        v.x, v.y = r * math.cos(up), r * math.sin(up)
        w._features_before(DT)
        pulls.append((v.ext_fwd, v.body.air_density(v.altitude_asl())))
    (f1, rho1), (f2, rho2) = pulls
    assert f1 > 0.0 and f2 > 0.0                             # falling: the canopy pulls toward the nose
    assert f1 / f2 == pytest.approx(rho1 / rho2, rel=1e-6)


def test_a_tilted_pod_swings_upright_under_its_canopy_with_the_steering_help_on_hold():
    w = world_with(POD)
    v = lift(w, 130.0, down_speed=20.0, sas="hold")
    v.angle += 0.8
    v.vx += 15.0
    v.hold_angle = v.angle                                   # the steering help is holding the tilt
    w.deploy_parachutes()
    w.simulate(8.0)
    assert abs(math.degrees(v.angle - v.up_angle())) < 5.0
    events = run_until_landed(w)
    touch = first(events, "touchdown")
    assert touch.data["safe"] and touch.data["tilt_deg"] < 5.0


def test_canopies_report_an_inflating_canopy_trailing_above_a_falling_pod():
    w = world_with(POD)
    lift(w, 60.0, down_speed=20.0)
    w.deploy_parachutes()
    first_look = w.canopies()
    assert len(first_look) == 1 and first_look[0].inflation < 0.2
    w.simulate(config.SIM_CHUTE_INFLATE_S + 0.1)
    c = w.canopies()[0]
    assert c.inflation == pytest.approx(1.0) and c.diameter > 5.0
    assert abs(math.degrees(c.angle - w.vessel.up_angle())) < 10.0     # above the pod
    assert math.hypot(c.x - c.anchor_x, c.y - c.anchor_y) == pytest.approx(config.SIM_CHUTE_RISER_M)


def test_a_chute_under_another_part_arms_instead_of_opening():
    w = world_with([("pod", 4, 0), ("parachute", 4, 2), ("nose", 4, 3)])
    lift(w, 60.0, down_speed=20.0)
    assert w.chute_blocked((4, 2))
    assert w.deploy_parachutes() == "armed"
    w.simulate(2.0)
    assert w.chute_state() == "armed"


def test_placing_the_vessel_repacks_its_chutes():
    w = world_with(POD)
    lift(w, 40.0, down_speed=10.0)
    w.deploy_parachutes()
    assert w.chute_open()
    w.place_on_pad()
    assert w.chute_state() == "packed" and w.canopies() == []


def test_parachute_flights_are_deterministic():
    def flight():
        w = world_with(POD)
        lift(w, 120.0, down_speed=5.0)
        w.vessel.angle += 0.3
        w.deploy_parachutes()
        run_until_landed(w)
        v = w.vessel
        return (w.time, v.x, v.y, v.angle)
    assert flight() == flight()
