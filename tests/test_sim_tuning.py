"""The tuning targets, proved by flying: Starter to orbit, Explorer to the Moon. Plus determinism and speed.

If a change to game/sim/parts.py or game/sim/system_gen.py breaks one of these,
`tools/sim_report.py` prints the numbers to retune against.
"""
from __future__ import annotations

import math
import time

import pytest

from game import config
from game.sim import (EVENT_KINDS, GravityTurnAutopilot, World, autopilot, generate_system, starter_designs)

DT = config.PHYSICS_DT
ORBIT_ALTITUDE = 200.0


def fly(pilot, world, timeout, watch=None):
    events = []
    end = world.time + timeout
    while not pilot.done and world.time < end:
        pilot.update(DT)
        world.simulate(DT)
        events.extend(world.drain_events())
        if watch is not None:
            watch(world)
    return events


# --------------------------------------------------------------- the Starter
@pytest.fixture(scope="module")
def starter_flight():
    world = World(generate_system(), starter_designs()["Starter"])
    situations = []
    peak = {"q": 0.0, "g": 0.0}

    def watch(w):
        s = w.situation()
        if not situations or situations[-1] != s:
            situations.append(s)
        peak["q"] = max(peak["q"], w.vessel.dynamic_pressure)
        peak["g"] = max(peak["g"], w.vessel.felt_acceleration()[0])

    pilot = GravityTurnAutopilot(world, ORBIT_ALTITUDE)
    events = fly(pilot, world, 240.0, watch)
    return world, pilot, events, situations, peak


def test_starter_reaches_a_stable_low_orbit(starter_flight):
    world, pilot, events, situations, _ = starter_flight
    v = world.vessel
    home = world.system.home
    assert pilot.done and not pilot.failed and not v.destroyed
    assert world.situation() == "orbiting"
    o = world.orbit()
    assert o.closed
    assert o.rp - home.radius > home.atmosphere_height + 30.0          # periapsis well clear of the air
    assert o.rp - home.radius == pytest.approx(ORBIT_ALTITUDE, abs=15.0)
    assert o.ra - home.radius == pytest.approx(ORBIT_ALTITUDE, abs=15.0)
    assert o.period == pytest.approx(home.circular_period(ORBIT_ALTITUDE), rel=0.03)
    # it stays up: ten more orbits on rails change nothing
    assert world.set_warp(len(config.WARP_LEVELS) - 1) == (True, "")
    t0 = world.time
    while world.time < t0 + 10.0 * o.period:
        world.step(1.0 / 60.0)
    assert world.warp_index == len(config.WARP_LEVELS) - 1 and world.situation() == "orbiting"
    assert world.orbit().rp == pytest.approx(o.rp, abs=1e-6)


def test_starter_time_to_orbit_is_35_to_60_seconds(starter_flight):
    world, pilot, events, _, _ = starter_flight
    reached = next(e for e in events if e.kind == "orbit_reached")
    assert reached.data["body"] == "earth"
    assert 30.0 <= reached.time <= 60.0
    assert 35.0 <= pilot.elapsed <= 60.0, f"took {pilot.elapsed:.1f} s"


def test_starter_arrives_with_20_to_35_percent_fuel(starter_flight):
    world, pilot, _, _, _ = starter_flight
    v = world.vessel
    assert 0.20 <= v.fuel_fraction <= 0.35, f"{v.fuel_fraction:.1%} left"
    assert v.delta_v_left() > 60.0                                      # enough for the Moon transfer (31 m/s) twice


def test_starter_ascent_tells_a_sensible_story(starter_flight):
    world, pilot, events, situations, peak = starter_flight
    kinds = [e.kind for e in events]
    assert set(kinds) <= set(EVENT_KINDS)
    for needed in ("engine_on", "liftoff", "engine_off", "atmo_exit", "orbit_reached"):
        assert needed in kinds, needed
    assert kinds.index("liftoff") < kinds.index("atmo_exit") < kinds.index("orbit_reached")
    assert kinds.count("liftoff") == 1 and kinds.count("orbit_reached") == 1 and kinds.count("atmo_exit") == 1
    assert kinds.count("engine_on") <= 3                                 # no throttle chatter
    for bad in ("crash", "part_destroyed", "fuel_out", "tipped_over", "touchdown"):
        assert bad not in kinds, bad
    assert situations == ["landed", "flying", "suborbital", "orbiting"]
    assert all(e.time <= later.time for e, later in zip(events, events[1:]))
    assert 1.5 * 9.0 < peak["g"] < 4.0 * 9.0                             # a firm push, not a squash
    assert 50.0 < peak["q"] < 1500.0


def test_a_steeper_climb_also_works_and_is_quicker():
    world = World(generate_system(), starter_designs()["Starter"])
    pilot = GravityTurnAutopilot(world, ORBIT_ALTITUDE, turn_end=105.0)
    fly(pilot, world, 240.0)
    assert pilot.done and not pilot.failed and world.situation() == "orbiting"
    assert 12.0 < pilot.elapsed < 30.0
    assert 0.20 <= world.vessel.fuel_fraction <= 0.36                    # fuel use barely depends on the profile
    # and the other way round the world
    world = World(generate_system(), starter_designs()["Starter"])
    pilot = GravityTurnAutopilot(world, ORBIT_ALTITUDE, ccw=False)
    fly(pilot, world, 240.0)
    assert pilot.done and world.orbit().sgn == -1.0 and world.situation() == "orbiting"


# -------------------------------------------------------------- the Explorer
@pytest.fixture(scope="module")
def explorer_mission():
    world = World(generate_system(), starter_designs()["Explorer"])
    log = {"events": []}

    def grab():
        log["events"].extend(world.drain_events())

    log["orbit"] = autopilot.fly_to_orbit(world, ORBIT_ALTITUDE)
    grab()
    log["t_orbit"] = world.time
    log["fuel_in_orbit"] = world.vessel.fuel
    log["stages_in_orbit"] = world.vessel.stages_left
    log["transfer"] = autopilot.fly_transfer(world, "moon")
    grab()
    log["t_arrival"] = world.time
    log["arrival_speed"] = world.vessel.speed()
    world.stage()                                                        # leave the spent first stage behind
    log["landing"] = autopilot.fly_landing(world)
    grab()
    return world, log


def test_explorer_reaches_orbit_then_the_moon(explorer_mission):
    world, log = explorer_mission
    assert log["orbit"] and log["transfer"]
    assert log["stages_in_orbit"] == 1                                   # still on the first stage in orbit
    kinds = [e.kind for e in log["events"]]
    assert kinds.count("booster_dropped") == 2
    soi = [(e.data["from"], e.data["to"]) for e in log["events"] if e.kind == "soi_change"]
    assert soi == [("earth", "moon")]
    # a Hohmann transfer takes about 11.6 minutes; the Moon's pull begins a little before that
    assert 8.0 * 60.0 < log["t_arrival"] - log["t_orbit"] < 14.0 * 60.0
    assert 8.0 < log["arrival_speed"] < 22.0                             # about 15 m/s of excess speed
    assert set(kinds) <= set(EVENT_KINDS)


def test_explorer_lands_on_the_moon_in_one_piece(explorer_mission):
    world, log = explorer_mission
    v = world.vessel
    assert log["landing"]
    assert v.landed and not v.destroyed and v.body.id == "moon"
    assert world.situation() == "landed"
    assert sorted(p.part_id for p in v.design.parts) == ["engine_s", "leg", "leg", "pod", "tank_s"]
    touch = [e for e in log["events"] if e.kind == "touchdown"]
    landed = [e for e in log["events"] if e.kind == "landed"]
    assert len(touch) == 1 and touch[0].data["safe"] is True and touch[0].data["on_legs"] is True
    assert touch[0].data["speed"] < config.SAFE_LANDING_SPEED
    assert len(landed) == 1 and landed[0].data["body"] == "moon" and landed[0].data["upright"] is True
    kinds = [e.kind for e in log["events"]]
    for bad in ("crash", "part_destroyed", "tipped_over"):
        assert bad not in kinds, bad
    assert "staged" in kinds


def test_explorer_has_fuel_to_spare_for_the_trip_home(explorer_mission):
    world, _ = explorer_mission
    v = world.vessel
    moon = world.system.get("moon")
    # Leaving needs low orbit (about 20 m/s plus losses) and a kick out of the Moon's pull (about 12 m/s).
    way_home = moon.circular_speed(40.0) * 1.5 + 15.0
    assert v.delta_v_left() > way_home + 50.0
    assert v.fuel_fraction > 0.5


def test_explorer_delta_v_budget_covers_the_mission():
    """The same claim by arithmetic, independent of the autopilots."""
    system = generate_system()
    home, moon = system.home, system.get("moon")
    stats = starter_designs()["Explorer"].stats(home)
    r_park = home.radius + ORBIT_ALTITUDE
    to_orbit = 175.0                                                      # measured: about 150 m/s, with margin
    a_t = 0.5 * (r_park + moon.orbit_radius)
    depart = math.sqrt(home.mu * (2 / r_park - 1 / a_t)) - math.sqrt(home.mu / r_park)
    v_inf = moon.orbit_speed - math.sqrt(home.mu * (2 / moon.orbit_radius - 1 / a_t))
    # straight down from the edge of the sphere of influence: kill the excess, then the fall, plus gravity losses
    fall = math.sqrt(2 * moon.mu * (1 / moon.radius - 1 / moon.soi_radius))
    land = v_inf + fall * 1.35
    need = to_orbit + depart + land
    assert depart == pytest.approx(30.9, abs=0.3) and 14.0 < v_inf < 16.5 and 25.0 < fall < 31.0
    assert stats.delta_v > need * 1.25, (stats.delta_v, need)
    assert stats.stage_delta_v[0] > to_orbit                              # the first stage alone makes orbit
    assert stats.stage_delta_v[1] > depart + land                         # the lander alone can do the rest


# --------------------------------------------------------------- determinism
def snapshot(world):
    v = world.vessel
    return (world.time, v.body.id, v.x, v.y, v.vx, v.vy, v.angle, v.angular_velocity, v.fuel, v.mass,
            len(v.design.parts), len(world.debris), tuple((d.x, d.y, d.angle) for d in world.debris))


def scripted_run(seed):
    world = World(generate_system(seed), starter_designs()["Explorer"])
    v = world.vessel
    trace = []
    for i in range(int(14.0 / DT)):
        t = i * DT
        v.input_throttle = 1.0 if t < 9.0 else 0.3
        v.input_steer = 0.4 if 2.0 < t < 3.0 else (-0.2 if 5.0 < t < 5.5 else 0.0)
        if i == int(10.0 / DT):
            world.stage()
        world.step(DT)
        trace.extend((e.kind, e.time) for e in world.drain_events())
    world.set_warp(2)
    for _ in range(120):
        world.step(1.0 / 60.0)
    trace.append(tuple((p.end, p.pe_alt, p.ap_alt, len(p.points)) for p in world.predict()))
    return snapshot(world), trace


def test_same_seed_and_inputs_give_exactly_the_same_flight():
    a, b = scripted_run(7), scripted_run(7)
    assert a == b                                                         # bit for bit, events included
    c = scripted_run(8)
    assert c[0][:2] == a[0][:2]                                           # same clock and world; terrain differs


def test_autopilot_flights_repeat_exactly(starter_flight):
    world, pilot, _, _, _ = starter_flight
    again = World(generate_system(), starter_designs()["Starter"])
    pilot2 = GravityTurnAutopilot(again, ORBIT_ALTITUDE)
    fly(pilot2, again, 240.0)
    assert pilot2.elapsed == pilot.elapsed
    assert again.vessel.fuel == pytest.approx(world.vessel.fuel, abs=0.0) or again.vessel.fuel == world.vessel.fuel


# --------------------------------------------------------------- performance
def test_sim_cost_is_far_below_one_millisecond_per_frame_at_4x():
    """Budget: under 1 ms of sim per frame at 4x physics warp (8 fixed steps per 60 Hz frame)."""
    world = World(generate_system(), starter_designs()["Explorer"])
    world.vessel.input_throttle = 1.0                                     # powered, in the air, boosters lit: the worst case
    assert world.set_warp(config.WARP_LEVELS.index(config.PHYSICS_WARP_MAX))[0]
    frames = 240
    start = time.perf_counter()
    for _ in range(frames):
        world.step(1.0 / 60.0)
        world.predict()
        world.drain_events()
    per_frame_ms = (time.perf_counter() - start) / frames * 1000.0
    assert world.time == pytest.approx(frames / 60.0 * config.PHYSICS_WARP_MAX, abs=0.01)
    assert per_frame_ms < 1.0, f"{per_frame_ms:.3f} ms per frame"
