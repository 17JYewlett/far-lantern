"""Time warp: physics warp, analytic rails warp, the events it stops for, and sphere-of-influence changes."""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import World, generate_system, starter_designs
from game.sim import orbit as O

DT = config.PHYSICS_DT
FRAME = 1.0 / 60.0
TOP = len(config.WARP_LEVELS) - 1
FIRST_RAILS = next(i for i, level in enumerate(config.WARP_LEVELS) if level > config.PHYSICS_WARP_MAX)


def orbiting(name="Starter", altitude=250.0, body="earth", boost=1.0):
    w = World(generate_system(), starter_designs()[name])
    w.place_in_orbit(body, altitude)
    w.vessel.vx *= boost
    w.vessel.vy *= boost
    w.drain_events()
    return w


def absolute(w):
    return w.vessel.world_position(w.time) + w.vessel.world_velocity(w.time)


# ------------------------------------------------------------- physics warp
def test_warp_levels_and_physics_warp_run_more_fixed_steps(make_world):
    w = make_world("Starter")
    assert w.warp == 1.0 and not w.on_rails
    assert w.set_warp(-1)[0] is False and w.set_warp(len(config.WARP_LEVELS))[0] is False
    for index, level in enumerate(config.WARP_LEVELS):
        if level > config.PHYSICS_WARP_MAX:
            continue
        w = make_world("Starter")
        w.vessel.input_throttle = 1.0                       # physics warp is allowed with the engine on, in the air
        assert w.set_warp(index) == (True, "")
        assert w.warp == float(level)
        for _ in range(120):
            w.step(FRAME)
        assert w.time == pytest.approx(2.0 * level, abs=DT * 1.01)
        assert not w.vessel.landed


def test_step_clamps_hitches_and_honours_time_scale(make_world):
    w = make_world("Starter")
    w.step(5.0)                                             # a five second hitch
    assert w.time == pytest.approx(config.MAX_FRAME_DT, abs=DT)
    w = make_world("Starter")
    w.time_scale = config.SLOW_MO_SCALE
    for _ in range(240):
        w.step(FRAME)
    assert w.time == pytest.approx(4.0 * config.SLOW_MO_SCALE, abs=DT * 1.01)
    assert 0.0 <= w.step_fraction < 1.0
    w.step(0.0)
    w.step(-1.0)


# ---------------------------------------------------------------- refusals
def test_rails_warp_is_refused_with_a_readable_reason(make_world):
    # engine on
    w = orbiting()
    w.vessel.input_throttle = 1.0
    w.step(FRAME)
    ok, why = w.set_warp(FIRST_RAILS)
    assert not ok and "engine" in why.lower() and w.warp == 1.0 and w.warp_message == why
    # in the atmosphere
    w = make_world("Starter")
    v = w.vessel
    v.input_throttle = 1.0
    w.simulate(5.0)
    v.input_throttle = 0.0
    w.simulate(0.5)
    assert 0.0 < v.altitude_asl() < 140.0 and v.thrust_now == 0.0
    ok, why = w.set_warp(TOP)
    assert not ok and "air" in why.lower()
    # skimming an airless moon, lower than its hills allow
    w = orbiting("Hopper", altitude=10.0, body="moon")
    ok, why = w.set_warp(FIRST_RAILS)
    assert not ok and "ground" in why.lower()
    # every refusal leaves physics warp available
    assert w.set_warp(FIRST_RAILS - 1) == (True, "")


def test_an_open_throttle_on_dry_tanks_does_not_block_rails_warp():
    """Nothing can burn, so "cut the engine first" would be a puzzle (2026-11-28 playtest)."""
    w = orbiting()
    v = w.vessel
    v.set_fuel_fraction(0.0)
    v.input_throttle = 1.0
    w.step(FRAME)
    assert v.stage_fuel == 0.0 and v.thrust_now == 0.0
    assert w.set_warp(FIRST_RAILS) == (True, "")


def test_a_landed_vessel_may_warp(make_world):
    w = make_world("Starter")
    v = w.vessel
    assert w.set_warp(TOP) == (True, "")
    local = (v.x, v.y, v.angle)
    start = v.world_position(w.time)
    for _ in range(60):
        w.step(FRAME)
    assert w.time == pytest.approx(config.WARP_LEVELS[TOP], rel=1e-9)
    assert (v.x, v.y, v.angle) == local and v.landed            # pinned to the ground it stands on
    end = v.world_position(w.time)
    moved = math.hypot(end[0] - start[0], end[1] - start[1])
    assert moved == pytest.approx(w.system.home.orbit_speed * w.time, rel=0.01)    # the world carried it along
    assert w.warp_index == TOP and w.drain_events() == []
    v.input_throttle = 1.0                                       # lighting the engine drops out of warp
    w.step(FRAME)
    assert w.warp_index == 0
    assert [e.data["reason"] for e in w.drain_events() if e.kind == "warp_dropped"] == ["engine"]


# ---------------------------------------------------------------- exactness
def test_rails_warp_is_exact_over_a_hundred_orbits():
    w = orbiting(boost=1.05)                                     # an eccentric orbit, well clear of the air
    v = w.vessel
    start = w.orbit()
    t0 = w.time
    assert start.rp - 1000.0 > 200.0 and start.e > 0.05
    assert w.set_warp(TOP) == (True, "")
    frames = 0
    while w.time - t0 < 100.0 * start.period:
        w.step(FRAME)
        frames += 1
        assert w.warp_index == TOP, w.warp_message
    assert frames < 1000                                         # 100 orbits in a few hundred frames
    end = w.orbit()
    assert end.ra == pytest.approx(start.ra, abs=1e-6)
    assert end.rp == pytest.approx(start.rp, abs=1e-6)
    exact = O.state_at(start, w.time - t0)
    assert math.hypot(v.x - exact[0], v.y - exact[1]) < 1e-6
    assert math.hypot(v.vx - exact[2], v.vy - exact[3]) < 1e-7
    assert w.situation() == "orbiting" and w.drain_events() == []


def test_fixed_step_physics_also_holds_an_orbit():
    w = orbiting(boost=1.05)
    v = w.vessel
    start = w.orbit()
    steps = int(3.0 * start.period / DT)
    for _ in range(steps):
        w._physics_step(DT)
    end = w.orbit()
    assert end.ra == pytest.approx(start.ra, abs=0.01) and end.rp == pytest.approx(start.rp, abs=0.01)
    exact = O.state_at(start, steps * DT)
    assert math.hypot(v.x - exact[0], v.y - exact[1]) < 0.05     # centimetres after three orbits


def test_rails_and_physics_agree():
    a, b = orbiting(boost=1.03), orbiting(boost=1.03)
    assert b.set_warp(FIRST_RAILS)[0]
    for _ in range(600):                                         # 100 s of sim time each way
        b.step(FRAME)
    a.simulate(b.time - a.time)
    assert a.time == pytest.approx(b.time, abs=DT)
    drift = math.hypot(a.vessel.x - b.vessel.x, a.vessel.y - b.vessel.y)
    assert drift < a.vessel.speed() * DT + 0.05


# ------------------------------------------------------------------ clamps
def test_rails_warp_stops_just_above_the_atmosphere():
    w = orbiting(altitude=400.0, boost=0.9)                      # periapsis is underground
    v = w.vessel
    assert w.orbit().rp < 1000.0
    assert w.set_warp(TOP - 1) == (True, "")
    for _ in range(3000):
        w.step(FRAME)
        if w.warp_index == 0:
            break
    top = w.system.home.atmosphere_height
    assert w.warp_index == 0
    assert top < v.altitude_asl() < top + 2.0 * config.SIM_RAILS_MARGIN + 0.5      # never skipped into the air
    assert v.vertical_speed() < 0.0
    drops = [e for e in w.drain_events() if e.kind == "warp_dropped"]
    assert len(drops) == 1 and drops[0].data["reason"] == "atmosphere" and drops[0].data["message"]
    ok, why = w.set_warp(FIRST_RAILS)
    assert not ok and why
    w.simulate(1.0)
    assert "atmo_enter" in [e.kind for e in w.drain_events()]


def test_rails_warp_stops_above_the_hills_of_an_airless_moon():
    w = orbiting("Hopper", altitude=600.0, body="moon", boost=0.5)
    v = w.vessel
    moon = w.system.get("moon")
    assert w.set_warp(TOP)[0]
    for _ in range(3000):
        w.step(FRAME)
        if w.warp_index == 0:
            break
    assert w.warp_index == 0 and not v.destroyed
    assert [e.data["reason"] for e in w.drain_events() if e.kind == "warp_dropped"] == ["ground"]
    # with no air to slow the fall it lets go early: well above the floor, with time to brake
    floor = moon.terrain_max + config.SIM_RAILS_GROUND_CLEARANCE
    assert v.altitude_asl() > floor + 2.0 * config.SIM_RAILS_MARGIN and v.vertical_speed() < 0.0
    ok, why = w.set_warp(FIRST_RAILS)                            # asking again this close is refused
    assert not ok and "ground" in why.lower() and w._rails is None
    assert w.set_warp(FIRST_RAILS - 1) == (True, "")             # physics warp is still there
    assert w.set_warp(0) == (True, "")
    fall = 0.0
    while v.altitude_asl() > floor + config.SIM_RAILS_MARGIN and fall < 2.0 * config.SIM_RAILS_GROUND_LEAD:
        w.simulate(DT)
        fall += DT
    assert fall == pytest.approx(config.SIM_RAILS_GROUND_LEAD, abs=0.5)
    assert not v.destroyed


def test_rails_warp_is_not_given_back_on_the_frame_it_dropped_at_the_floor():
    # The event parks the vessel exactly on the floor. Asked again before the next physics step,
    # warp must stay refused: from there the "next" crossing would look a whole lap away.
    for altitude, keep in ((300.0, 0.0), (2200.0, 0.7), (4600.0, 0.5)):
        w = orbiting("Hopper", altitude=altitude, boost=keep)
        assert w.set_warp(FIRST_RAILS)[0]
        for _ in range(20000):
            w.step(FRAME)
            if w.warp_index == 0:
                break
        assert [e.data["reason"] for e in w.drain_events() if e.kind == "warp_dropped"] == ["atmosphere"]
        assert w.vessel.radius() - w._rails_floor(w.system.home) < config.SIM_RAILS_FLOOR_SLACK
        ok, why = w.set_warp(FIRST_RAILS)
        assert not ok and "air" in why.lower(), (altitude, keep)


def test_a_refused_warp_request_leaves_nothing_stale():
    # An orbit that skims the top of the air, flown at 4x (physics warp).
    w = orbiting(altitude=500.0)
    v = w.vessel
    earth = w.system.home
    ra, rp = earth.radius + 500.0, earth.radius + 125.0
    scale = math.sqrt(earth.mu * (2.0 / ra - 2.0 / (ra + rp))) / v.speed()
    v.vx *= scale
    v.vy *= scale
    w.invalidate_prediction()
    assert w.set_warp(FIRST_RAILS - 1)[0]
    floor = w._rails_floor(earth)
    refused = False
    for _ in range(60 * 400):
        w.step(FRAME)
        sink = -v.vertical_speed()
        if not refused and sink > 0.0 and floor < v.radius() < floor + sink * 1.0:
            ok, why = w.set_warp(FIRST_RAILS)                    # a second from the air: no
            assert not ok and "air" in why.lower()
            assert w._rails is None                              # and the orbit it looked at is not kept
            refused = True
        if refused and sink < 0.0 and v.altitude_asl() > 200.0:
            break
    else:
        pytest.fail("the vessel never came back out of the air")
    # climbing out again, with the next dip more than a minute away: yes
    assert w.set_warp(FIRST_RAILS) == (True, "")
    # A refusal while already on rails changes nothing: the warp keeps running and lets go when it would have.
    rails = w._rails
    for _ in range(20000):
        w.step(FRAME)
        if w.warp_index == 0 or rails.event_time - w.time < 0.5 * config.SIM_RAILS_MIN_TIME:
            break
    assert w.warp_index == FIRST_RAILS and rails.event_kind == "atmosphere"
    assert not w.set_warp(FIRST_RAILS + 1)[0]
    assert w.warp_index == FIRST_RAILS and w._rails is rails
    for _ in range(600):
        w.step(FRAME)
        if w.warp_index == 0:
            break
    assert w.warp_index == 0 and w.time == pytest.approx(rails.event_time, abs=1e-9)


def test_sas_hold_picked_during_rails_warp_holds_the_heading_it_has_then():
    w = orbiting("Hopper", altitude=300.0)
    v = w.vessel
    v.sas_mode = "hold"
    v.hold_angle = math.pi
    w.simulate(12.0)
    assert v.angle == pytest.approx(math.pi, abs=0.02)
    assert w.set_warp(FIRST_RAILS + 1)[0]
    for mode in ("prograde", "retrograde", "up", "off", "hold"):   # what the SAS key cycles through
        for _ in range(20):
            w.step(FRAME)
        v.sas_mode = mode
    for _ in range(20):
        w.step(FRAME)
    heading = v.angle
    assert abs(O.wrap_angle(heading - math.pi)) > math.radians(30.0)     # the warp really did turn it
    assert w.set_warp(0)[0]
    w.simulate(10.0)
    assert abs(O.wrap_angle(v.angle - heading)) < math.radians(2.0)      # it did not swing back to the old heading


def test_rails_warp_stops_at_the_edge_of_the_sphere_of_influence():
    w = orbiting(altitude=200.0, boost=1.45)                     # faster than escape speed
    v = w.vessel
    home = w.system.home
    assert w.situation() == "escaping"
    assert w.set_warp(TOP)[0]
    before = absolute(w)
    t_before = w.time
    for _ in range(4000):
        before, t_before = absolute(w), w.time
        w.step(FRAME)
        if v.body is not home:
            break
    assert v.body is w.system.root and w.warp_index == 0
    events = w.drain_events()
    change = next(e for e in events if e.kind == "soi_change")
    assert (change.data["from"], change.data["to"]) == ("earth", "sol")
    assert [e.data["reason"] for e in events if e.kind == "warp_dropped"] == ["soi_exit"]
    # it left from exactly the boundary
    hx, hy = home.local_position_at(w.time)
    assert math.hypot(v.x - hx, v.y - hy) == pytest.approx(home.soi_radius * config.SIM_SOI_EXIT_FACTOR, rel=1e-6)
    # and the frame change did not move it: no jump beyond one frame of travel
    after = absolute(w)
    jump = math.hypot(after[0] - before[0], after[1] - before[1])
    speed = math.hypot(after[2], after[3])
    assert jump <= speed * (w.time - t_before) * 1.05 + 1e-6
    assert w.situation() == "orbiting"                          # around the star now


# ------------------------------------------------- sphere of influence, exact
def test_soi_switch_conserves_the_absolute_state_both_ways():
    w = orbiting()
    v = w.vessel
    home, moon, star = w.system.home, w.system.get("moon"), w.system.root
    w.time = 777.0
    nx, ny = moon.local_position_at(w.time)
    v.x, v.y, v.vx, v.vy = nx + 900.0, ny - 1200.0, 7.0, -11.0
    local0 = (v.x, v.y, v.vx, v.vy)
    abs0 = absolute(w)

    w._switch_body(moon)                                         # down into the moon's frame
    assert v.body is moon
    assert (v.x, v.y) == pytest.approx((900.0, -1200.0), abs=1e-9)
    assert absolute(w) == pytest.approx(abs0, abs=1e-7)

    w._switch_body(home)                                         # and back up
    assert v.body is home
    assert (v.x, v.y, v.vx, v.vy) == pytest.approx(local0, abs=1e-9)
    assert absolute(w) == pytest.approx(abs0, abs=1e-7)

    w._switch_body(star)                                         # up again, to the star
    assert v.body is star and absolute(w) == pytest.approx(abs0, abs=1e-7)
    w._switch_body(home)
    assert (v.x, v.y, v.vx, v.vy) == pytest.approx(local0, abs=1e-7)
    events = [(e.data["from"], e.data["to"]) for e in w.drain_events() if e.kind == "soi_change"]
    assert events == [("earth", "moon"), ("moon", "earth"), ("earth", "sol"), ("sol", "earth")]


def test_flying_through_a_moon_switches_in_and_out_without_a_jump():
    w = orbiting()
    v = w.vessel
    home, moon = w.system.home, w.system.get("moon")
    # start just outside the moon's sphere of influence, on a fast pass that misses the surface
    nx, ny = moon.local_position_at(w.time)
    nvx, nvy = moon.local_velocity_at(w.time)
    r0 = moon.soi_radius + 30.0
    v.x, v.y = nx - r0, ny + 700.0
    v.vx, v.vy = nvx + 40.0, nvy
    bodies, biggest_jump = [v.body.id], 0.0
    for _ in range(int(140.0 / DT)):
        before = absolute(w)
        w._physics_step(DT)
        after = absolute(w)
        step = math.hypot(after[0] - before[0], after[1] - before[1])
        speed = math.hypot(before[2], before[3])
        biggest_jump = max(biggest_jump, abs(step - speed * DT))
        dv = math.hypot(after[2] - before[2], after[3] - before[3])
        assert dv < 0.5 * DT + 1e-9                              # velocity is continuous too (gravity only)
        if v.body.id != bodies[-1]:
            bodies.append(v.body.id)
    assert bodies == ["earth", "moon", "earth"]
    assert biggest_jump < 1e-3
    events = [(e.data["from"], e.data["to"]) for e in w.drain_events() if e.kind == "soi_change"]
    assert events == [("earth", "moon"), ("moon", "earth")]
    assert v.body is home


def test_warp_meets_a_moon_and_drops_at_its_doorstep():
    w = orbiting()
    v = w.vessel
    moon = w.system.get("moon")
    # a textbook Hohmann transfer, started when the moon is the right angle ahead
    mu, r1, r2 = w.system.home.mu, 1200.0, moon.orbit_radius
    a_t = 0.5 * (r1 + r2)
    flight = math.pi * math.sqrt(a_t ** 3 / mu)
    moon_now = moon.orbit_phase + moon.mean_motion * w.time
    th = moon_now + moon.mean_motion * flight - math.pi          # we arrive opposite to where we start
    speed = math.sqrt(mu * (2.0 / r1 - 1.0 / a_t))
    v.x, v.y = r1 * math.cos(th), r1 * math.sin(th)
    v.vx, v.vy = -speed * math.sin(th), speed * math.cos(th)
    w.invalidate_prediction()
    patches = w.predict()
    assert patches[0].end == "encounter" and patches[0].next_body_id == "moon"
    predicted = patches[0].end_time
    assert w.set_warp(TOP)[0]
    for _ in range(4000):
        w.step(FRAME)
        if v.body is moon:
            break
    assert v.body is moon and w.warp_index == 0
    assert w.time == pytest.approx(predicted, abs=2.0)           # the line on the map told the truth
    assert w.time < flight                                       # the moon's pull starts before apoapsis
    assert v.radius() == pytest.approx(moon.soi_radius, rel=2e-3)
    events = w.drain_events()
    assert [e.data["reason"] for e in events if e.kind == "warp_dropped"] == ["soi_enter"]
    assert [(e.data["from"], e.data["to"]) for e in events if e.kind == "soi_change"] == [("earth", "moon")]


def test_top_warp_does_not_miss_a_fast_pass_through_a_small_moon():
    # A retrograde orbit of the gas giant that clips the edge of its little moon's sphere for a few
    # seconds: shorter than the gap between two samples of the search the drawn path uses.
    w = World(generate_system(), starter_designs()["Hopper"])
    v = w.vessel
    jupiter, io = w.system.get("jupiter"), w.system.get("io")
    w.place_in_orbit("jupiter", 20409.0, ccw=False, angle=4.0 * 6.283 / 24.0)
    rp, ra = jupiter.radius + 20409.0, jupiter.radius + 41195.0
    scale = math.sqrt(jupiter.mu * (2.0 / rp - 2.0 / (rp + ra))) / v.speed()
    v.vx *= scale
    v.vy *= scale
    w.invalidate_prediction()
    w.drain_events()
    # when is the path first inside the moon's sphere? (a plain half-second scan, independent of the search)
    start, t0 = w.orbit(), w.time
    first = None
    for i in range(int(10.0 * start.period / 0.5)):
        x, y, _, _ = O.state_at(start, 0.5 * i)
        mx, my = io.local_position_at(t0 + 0.5 * i)
        if math.hypot(x - mx, y - my) < io.soi_radius:
            first = 0.5 * i
            break
    assert first is not None and first > 2.0 * start.period      # several laps in, so the search ran more than once
    assert w.set_warp(TOP)[0]
    for _ in range(4000):
        w.step(FRAME)
        if v.body is not jupiter:
            break
    assert v.body is io and w.warp_index == 0
    assert w.time - t0 == pytest.approx(first, abs=2.0)          # on that pass, not laps later
    assert v.radius() == pytest.approx(io.soi_radius, rel=5e-3)
    assert [e.data["reason"] for e in w.drain_events() if e.kind == "warp_dropped"] == ["soi_enter"]


def test_debris_survives_or_vanishes_sensibly_during_warp():
    w = orbiting("Explorer", altitude=300.0)
    assert w.stage()
    stage = w.debris[0]
    assert w.set_warp(FIRST_RAILS)[0]
    for _ in range(120):
        w.step(FRAME)
    assert stage in w.debris                                     # in orbit beside us: still there
    assert math.hypot(stage.x, stage.y) == pytest.approx(1300.0, abs=40.0)
    assert math.hypot(stage.x - w.vessel.x, stage.y - w.vessel.y) < 800.0
    stage.vx *= 0.5
    stage.vy *= 0.5                                              # now it is going to come down
    for _ in range(600):
        w.step(FRAME)
    assert stage not in w.debris                                 # removed quietly, nothing left stuck in the ground
    assert "debris_impact" not in [e.kind for e in w.drain_events()]
