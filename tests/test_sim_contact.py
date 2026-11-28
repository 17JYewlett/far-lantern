"""Ground contact: standing, landing, breaking, tipping, lifting off, and things you cannot land on."""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import PlacedPart, RocketDesign, World, flight, generate_system, parts, starter_designs

DT = config.PHYSICS_DT


def drop(name, body_id="earth", speed=2.0, angle=math.pi / 2, side=0.0, tilt_deg=0.0, seconds=8.0, design=None):
    """Stand a design on a body, lift it so it arrives at `speed`, let go, and return (world, events)."""
    world = World(generate_system(), design if design is not None else starter_designs()[name])
    world.place_landed(body_id, angle)
    v = world.vessel
    up = v.up_angle()
    g = v.body.surface_gravity
    if speed * speed / (2.0 * g) > 12.0:
        height, push = 3.0, speed          # too high to free-fall: start close and already moving
    else:
        height, push = speed * speed / (2.0 * g), 0.0
    v.x += math.cos(up) * height
    v.y += math.sin(up) * height
    v.vx = -math.cos(up) * push - math.sin(up) * side
    v.vy = -math.sin(up) * push + math.cos(up) * side
    v.angle += math.radians(tilt_deg)
    v.landed = False
    v.in_contact = False
    v.sas_mode = "off"
    world._air_time = 1.0                  # it has been "flying" for a while
    events = []
    for _ in range(int(seconds / DT)):
        world.simulate(DT)
        events.extend(world.drain_events())
    return world, events


def kinds(events):
    return [e.kind for e in events]


# ---------------------------------------------------------------- standing
def test_on_the_pad_the_vessel_is_pinned_and_perfectly_still(make_world):
    w = make_world("Starter")
    v = w.vessel
    assert v.landed and w.situation() == "landed" and w.on_pad()
    assert v.body is w.system.home
    assert v.up_angle() == pytest.approx(w.system.pad_angle, abs=1e-9)
    state = (v.x, v.y, v.angle)
    w.simulate(5.0)
    assert (v.x, v.y, v.angle) == state                      # not a micron of jitter
    assert v.vx == 0.0 and v.vy == 0.0 and v.angular_velocity == 0.0
    assert w.drain_events() == []
    assert v.altitude() == pytest.approx(0.0, abs=0.01)


def test_unpinned_rest_is_stable_and_gets_pinned_again(make_world):
    w = make_world("Starter")
    v = w.vessel
    x0, y0, a0 = v.x, v.y, v.angle
    v.landed = False
    w.simulate(3.0)
    assert v.landed
    assert math.hypot(v.x - x0, v.y - y0) < 0.02 and abs(v.angle - a0) < 0.01
    assert "landed" in kinds(w.drain_events())


def test_stays_pinned_until_thrust_exceeds_weight(make_world):
    w = make_world("Starter")
    v = w.vessel
    foot0 = v.grid_to_local(5.0, 0.0)
    v.input_throttle = 0.6                                   # thrust-to-weight is about 1.29 at full throttle
    w.simulate(2.0)
    # (the centre of mass creeps up the hull as the tank drains, so check a point on the hull)
    assert v.landed and v.grid_to_local(5.0, 0.0) == pytest.approx(foot0, abs=1e-9) and v.thrust_now > 0.0
    assert v.fuel < v.fuel_capacity                          # it does burn fuel sitting there
    ev = kinds(w.drain_events())
    assert "engine_on" in ev and "liftoff" not in ev
    v.input_throttle = 1.0
    w.simulate(1.5)
    assert not v.landed and v.altitude() > 0.3 and v.vertical_speed() > 0.0
    events = w.drain_events()
    lift = [e for e in events if e.kind == "liftoff"]
    assert len(lift) == 1 and lift[0].data["body"] == "earth" and lift[0].data["from_pad"] is True
    assert w.situation() == "flying"


# ----------------------------------------------------------------- landing
def test_a_two_metre_per_second_landing_survives():
    w, events = drop("Starter", speed=2.0)
    v = w.vessel
    assert v.landed and not v.destroyed
    assert len(v.design.parts) == 5 and w.debris == []
    ev = kinds(events)
    assert "part_destroyed" not in ev and "crash" not in ev
    assert ev.index("touchdown") < ev.index("landed")        # touchdown, then landed
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["speed"] == pytest.approx(2.0, abs=0.2)
    assert touch.data["safe"] is True and touch.data["body"] == "earth"
    landed = next(e for e in events if e.kind == "landed")
    assert landed.data["upright"] is True and landed.data["parts"] == 5
    assert w.situation() == "landed"
    # ... and stays exactly put afterwards
    state = (v.x, v.y, v.angle)
    w.simulate(2.0)
    assert (v.x, v.y, v.angle) == state


def test_a_twenty_five_metre_per_second_impact_destroys_the_vessel():
    w, events = drop("Starter", speed=25.0)
    v = w.vessel
    assert v.destroyed and not v.landed
    assert w.situation() == "crashed"
    crash = [e for e in events if e.kind == "crash"]
    assert len(crash) == 1 and crash[0].data["speed"] > 20.0 and crash[0].data["body"] == "earth"
    assert "landed" not in kinds(events)
    assert v.plumes() == [] and w.predict() == []
    w.simulate(1.0)                                          # a wreck does nothing, quietly
    assert w.stage() is False


def test_a_hard_landing_breaks_parts_from_the_bottom_up_but_spares_the_pod():
    w, events = drop("Starter", speed=8.0)
    v = w.vessel
    broken = [e.data["part_id"] for e in events if e.kind == "part_destroyed"]
    assert "engine" in broken and "pod" not in broken
    assert not v.destroyed and v.landed
    assert any(p.pdef.is_command for p in v.design.parts)
    assert len(v.design.parts) < 5
    assert all(e.data["speed"] > 2.0 for e in events if e.kind == "part_destroyed")
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["safe"] is False
    # between gentle and catastrophic the pod is lost last: at 16 m/s it does not make it
    w, events = drop("Starter", speed=16.0)
    assert w.vessel.destroyed
    assert [e.data["cause"] for e in events if e.kind == "crash"] == ["pod"]
    assert "pod" in [e.data["part_id"] for e in events if e.kind == "part_destroyed"]


def test_legs_make_a_faster_touchdown_safe():
    w, events = drop("Hopper", speed=5.0)
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["on_legs"] is True and touch.data["safe"] is True
    assert w.vessel.landed and len(w.vessel.design.parts) == 5
    assert "part_destroyed" not in kinds(events)
    # the same speed without legs costs the engine
    bare = RocketDesign("bare", [PlacedPart("engine_s", 4, 0), PlacedPart("tank_s", 4, 1), PlacedPart("pod", 4, 3)])
    w, events = drop("bare", speed=5.0, design=bare)
    assert "engine_s" in [e.data["part_id"] for e in events if e.kind == "part_destroyed"]
    assert next(e for e in events if e.kind == "touchdown").data["safe"] is False
    # past the leg limit the legs go first
    w, events = drop("Hopper", speed=config.SAFE_LANDING_SPEED + 1.5)
    assert [e.data["part_id"] for e in events if e.kind == "part_destroyed"][:2] == ["leg", "leg"]
    assert not w.vessel.destroyed


def test_low_gravity_landing_with_some_sideways_speed_stays_upright():
    # the Moon on craters; Europa on icy ridges at the gravity of the old ice moon; Mars for the thin-air case
    for body_id, angle in (("moon", 2.0), ("moon", 1.0), ("europa", 0.5), ("mars", 0.5)):
        w, events = drop("Hopper", body_id=body_id, speed=2.0, angle=angle,
                         side=config.SAFE_LANDING_SIDE_SPEED, seconds=25.0)
        v = w.vessel
        assert v.landed and not v.destroyed, body_id
        assert "tipped_over" not in kinds(events) and "part_destroyed" not in kinds(events)
        landed = next(e for e in events if e.kind == "landed")
        assert landed.data["body"] == body_id and landed.data["upright"] is True


def test_tipping_over_is_reported():
    w, events = drop("Hopper", body_id="moon", speed=0.5, angle=0.3, tilt_deg=40.0, seconds=25.0)
    ev = kinds(events)
    assert "tipped_over" in ev
    tip = next(e for e in events if e.kind == "tipped_over")
    assert tip.data["tilt_deg"] > config.SIM_TIP_OVER_DEG and tip.data["body"] == "moon"
    assert ev.count("tipped_over") == 1
    v = w.vessel
    assert v.landed and not v.destroyed                       # low gravity: it just ends up lying down
    landed = next(e for e in events if e.kind == "landed")
    assert landed.data["upright"] is False and landed.data["tilt_deg"] > 60.0


def test_a_leaning_rocket_is_not_frozen_mid_fall():
    # 25 degrees over on one corner is not a resting pose: it must rock back (or go over), never get pinned there
    w, events = drop("Starter", speed=0.3, tilt_deg=25.0, seconds=12.0)
    for e in events:
        if e.kind == "landed":
            assert e.data["tilt_deg"] < 3.0
    assert w.vessel.landed and w.vessel.tilt() < math.radians(3.0)


def test_place_landed_stands_on_the_slope_and_can_take_off_again():
    w = World(generate_system(), starter_designs()["Hopper"])
    moon = w.system.get("moon")
    for angle in (0.2, 1.0, 2.7, 4.4):
        w.place_landed("moon", angle)
        v = w.vessel
        assert v.landed and v.body is moon and w.situation() == "landed" and not w.on_pad()
        nx, ny = moon.surface_normal(v.up_angle())
        assert math.cos(v.angle) * nx + math.sin(v.angle) * ny > 0.995      # aligned with the ground
        assert v.altitude() == pytest.approx(0.0, abs=0.35)
        assert w.drain_events() == []
        state = (v.x, v.y, v.angle)
        w.simulate(1.0)
        assert (v.x, v.y, v.angle) == state
    v.input_throttle = 1.0
    w.simulate(2.0)
    assert not v.landed and v.altitude() > 2.0
    lift = next(e for e in w.drain_events() if e.kind == "liftoff")
    assert lift.data["body"] == "moon" and lift.data["from_pad"] is False


def test_a_lopsided_craft_resting_near_the_edge_of_its_support_still_lands():
    # Its centre of mass comes to rest a couple of centimetres inside the outermost touching corner.
    # That is standing, so it must be pinned and reported like any other landing.
    rows = [("pod", 1, 13), ("tank_s", 0, 11), ("booster", 0, 13, True), ("tank_s", 3, 14), ("leg", 3, 12),
            ("engine_s", 1, 10), ("engine_s", 0, 9), ("leg", 3, 10), ("engine_s", 2, 9)]
    lopsided = RocketDesign("lopsided", [PlacedPart(*row) for row in rows])
    assert lopsided.validate()[0]
    w = World(generate_system(), lopsided)
    w.place_landed("io", 0.7)
    w.drain_events()
    v = w.vessel
    up = v.up_angle()
    v.x += 0.3 * math.cos(up)
    v.y += 0.3 * math.sin(up)
    v.landed = False
    v.in_contact = False
    w._air_time = 1.0
    events = []
    for _ in range(int(10.0 / DT)):
        w.simulate(DT)
        events.extend(w.drain_events())
    assert kinds(events).count("landed") == 1 and v.landed and not v.destroyed
    assert "part_destroyed" not in kinds(events)
    # and the pin was honest: let go again, it stays where it stood
    spot = (v.x, v.y, v.angle)
    v.landed = False
    w.simulate(5.0)
    assert v.landed
    assert math.hypot(v.x - spot[0], v.y - spot[1]) < 0.05 and abs(v.angle - spot[2]) < math.radians(2.0)


@pytest.mark.parametrize("burnout_step,height,lean_deg",
                         [(110, 2.0, 80.0), (118, 3.0, 100.0), (130, 3.0, 100.0), (132, 2.0, 80.0), (146, 3.0, 80.0)])
def test_boosters_running_dry_on_the_step_a_part_breaks_do_not_confuse_which_part(monkeypatch, burnout_step,
                                                                                 height, lean_deg):
    # The Explorer falls onto its side with the boosters lit, timed so they burn out on the very
    # step the ground breaks something. What the contact solver named is what must be destroyed.
    named: dict[str, object] = {}
    real_advance = flight.advance

    def spy(v, dt):
        before = list(v.design.parts)
        result = real_advance(v, dt)
        named["broken"] = None if result is None else sorted((before[i].part_id, before[i].gx, before[i].gy)
                                                             for i in result.broken)
        named["dry"] = bool(v._empty_boosters)
        return result

    monkeypatch.setattr(flight, "advance", spy)
    w = World(generate_system(), starter_designs()["Explorer"])
    v = w.vessel
    w.place_landed("earth", w.system.pad_angle)
    up = v.up_angle()
    v.x += math.cos(up) * height
    v.y += math.sin(up) * height
    v.angle = up + math.radians(lean_deg)
    v.landed = False
    v.in_contact = False
    w._air_time = 1.0
    v.boosters_lit = True
    booster = parts.get("booster")
    for key in v.part_fuel:
        if v.design.part_at(*key).part_id == "booster":
            v.part_fuel[key] = booster.thrust / booster.exhaust_velocity * DT * burnout_step
    v.refresh_mass(shift=False)
    together = 0
    dropped = []
    for _ in range(burnout_step + 240):
        w.simulate(DT)                                           # must not raise
        events = w.drain_events()
        destroyed = sorted((e.data["part_id"], e.data["gx"], e.data["gy"]) for e in events
                           if e.kind == "part_destroyed")
        if named["broken"] is not None:
            assert destroyed == named["broken"]
            together += bool(named["broken"] and named["dry"])
        dropped.extend(e for e in events if e.kind == "booster_dropped")
        if v.destroyed:
            break
    assert together >= 1                                         # the coincidence really happened
    assert dropped and all("booster" in e.data["parts"] for e in dropped)      # one step later, they still drop
    assert not any(p.part_id == "booster" for p in v.design.parts)


# ------------------------------------------------ worlds you cannot land on
@pytest.mark.parametrize("body_id,cause", [("jupiter", "gas"), ("sol", "star")])
def test_touching_the_gas_giant_or_the_star_ends_the_flight(body_id, cause):
    w = World(generate_system(), starter_designs()["Starter"])
    body = w.system.get(body_id)
    w.place_in_orbit(body_id, 30.0)
    v = w.vessel
    v.vx *= 0.2
    v.vy *= 0.2                                               # nowhere near orbital speed: it falls in
    events = []
    for _ in range(int(40.0 / DT)):
        w.simulate(DT)
        events.extend(w.drain_events())
        if v.destroyed:
            break
    assert v.destroyed
    crash = next(e for e in events if e.kind == "crash")
    assert crash.data["cause"] == cause and crash.data["body"] == body_id
    assert v.radius() <= body.radius + 1.0


# ------------------------------------------------------------------ debris
def test_dropped_stage_falls_and_reports_its_impact():
    w = World(generate_system(), starter_designs()["Explorer"])
    v = w.vessel
    w.place_in_orbit("earth", 60.0)
    v.vx = v.vy = 0.0                                         # hanging 60 m up, about to fall
    assert w.stage()
    lower = w.debris[0]
    v.input_throttle = 1.0                                    # the lander flies away
    v.sas_mode = "up"
    events = []
    for _ in range(int(12.0 / DT)):
        w.simulate(DT)
        events.extend(w.drain_events())
    hits = [e for e in events if e.kind == "debris_impact"]
    assert len(hits) == 1
    assert hits[0].data["body"] == "earth" and hits[0].data["speed"] > 10.0 and hits[0].data["parts"] == 7
    assert lower not in w.debris                               # hit hard: gone
    assert not v.destroyed


def test_gently_dropped_debris_comes_to_rest():
    w = World(generate_system(), starter_designs()["Explorer"])
    w.place_landed("moon", 1.0)
    v = w.vessel
    assert w.stage()
    v.input_throttle = 1.0
    events = []
    for _ in range(int(6.0 / DT)):
        w.simulate(DT)
        events.extend(w.drain_events())
    assert len(w.debris) == 1 and w.debris[0].resting
    d = w.debris[0]
    assert (d.vx, d.vy, d.angular_velocity) == (0.0, 0.0, 0.0)
    assert d.altitude() < 4.0
    assert d.com_grid()[1] < 6.0 and d.world_position(w.time) != v.world_position(w.time)
    assert v.altitude() > 5.0


def test_a_tipped_lander_can_be_wiggled_upright_in_low_gravity():
    w, events = drop("Hopper", body_id="moon", speed=0.5, angle=0.3, tilt_deg=40.0, seconds=25.0)
    v = w.vessel
    assert v.landed and math.degrees(v.tilt()) > 60.0          # lying on its side
    first_landed = [e for e in events if e.kind == "landed"]
    assert len(first_landed) == 1 and first_landed[0].data["upright"] is False
    lying = v.angle - v.up_angle()
    v.sas_mode = "up"
    steer = -1.0 if lying > 0.0 else 1.0                        # roll back toward straight up
    more = []
    for _ in range(int(20.0 / DT)):
        v.input_steer = steer if math.degrees(v.tilt()) > 12.0 else 0.0
        w.simulate(DT)
        more.extend(w.drain_events())
    v.input_steer = 0.0
    for _ in range(int(6.0 / DT)):
        w.simulate(DT)
        more.extend(w.drain_events())
    assert v.landed and math.degrees(v.tilt()) < 10.0 and not v.destroyed
    again = [e for e in more if e.kind == "landed"]
    assert len(again) == 1 and again[0].data["upright"] is True    # one new report, now standing
    assert "liftoff" not in kinds(more)                          # a wiggle is not a launch
    # an upright landed vessel ignores the stick completely
    state = (v.x, v.y, v.angle)
    v.input_steer = 1.0
    w.simulate(1.0)
    assert (v.x, v.y, v.angle) == state and v.landed


def test_losing_the_pod_first_leaves_the_rest_as_debris():
    # an upside-down idea: the pod is at the bottom, so it takes the hit before anything else can crumple
    odd = RocketDesign("odd", [PlacedPart("pod", 4, 0), PlacedPart("tank_s", 4, 2), PlacedPart("girder", 4, 4),
                               PlacedPart("girder", 6, 4), PlacedPart("engine_s", 6, 3)])
    assert odd.validate()[0]
    w, events = drop("odd", speed=14.0, design=odd, seconds=3.0)
    v = w.vessel
    assert v.destroyed
    crash = next(e for e in events if e.kind == "crash")
    assert crash.data["cause"] == "pod"
    assert [p.part_id for p in v.design.parts] == ["pod"]              # the wreck is just the pod
    px, py = v.grid_to_local(*v.design.parts[0].centre())
    assert math.hypot(px, py) == pytest.approx(v.body.surface_radius(math.atan2(py, px)) + 1.0, abs=1.0)
    leftover = sum(len(d.design.parts) for d in w.debris)
    hits = [e for e in events if e.kind == "debris_impact"]
    assert leftover + sum(e.data["parts"] for e in hits if not e.data["resting"]) == 4      # everything else fell off
    assert all(e.kind in ("touchdown", "part_destroyed", "crash", "debris_impact") for e in events)
