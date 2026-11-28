"""The rocket model: rigid body from parts, engines and fuel, staging, boosters, SAS, air."""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import PlacedPart, Plume, RocketDesign, World, generate_system, parts
from game.sim import design as design_mod

DT = config.PHYSICS_DT


def build(rows, name="test"):
    d = RocketDesign(name)
    d.parts = [PlacedPart(*row) for row in rows]
    return d


def in_orbit(design, altitude=300.0):
    """A world with this design coasting in vacuum above the home world."""
    world = World(generate_system(), design)
    world.place_in_orbit("earth", altitude)
    world.drain_events()
    return world


def kinds(world):
    return [e.kind for e in world.drain_events()]


# -------------------------------------------------------------- rigid body
def test_mass_properties_come_from_the_parts(make_world):
    w = make_world("Starter")
    v = w.vessel
    cat = parts.CATALOG
    items = [("engine", 5.0, 1.0), ("tank_l", 5.0, 4.0), ("pod", 5.0, 7.0), ("fin", 3.5, 1.0), ("fin", 6.5, 1.0)]
    mass = sum(cat[p].dry_mass + cat[p].fuel_capacity for p, _, _ in items)
    com_y = sum((cat[p].dry_mass + cat[p].fuel_capacity) * y for p, _, y in items) / mass
    assert v.mass == pytest.approx(mass)
    assert v.com_grid() == pytest.approx((5.0, com_y))
    inertia = 0.0
    for p, x, y in items:
        d = cat[p]
        m = d.dry_mass + d.fuel_capacity
        inertia += m * ((d.width ** 2 + d.height ** 2) / 12.0 + (x - 5.0) ** 2 + (y - com_y) ** 2)
    assert v.inertia == pytest.approx(inertia)
    assert v.fuel == pytest.approx(cat["tank_l"].fuel_capacity) == pytest.approx(v.fuel_capacity)
    assert v.fuel_fraction == pytest.approx(1.0)
    assert design_mod.mass_properties(v.design.parts)[0] == pytest.approx(mass)


def test_grid_to_world_follows_the_documented_convention(make_world):
    w = make_world("Starter")
    v = w.vessel
    assert v.angle == pytest.approx(math.pi / 2)                 # standing on top of the world, nose up
    cx, cy = v.com_grid()
    assert v.grid_to_local(cx, cy) == pytest.approx((v.x, v.y))
    nose = v.grid_to_local(cx, cy + 3.0)
    right = v.grid_to_local(cx + 2.0, cy)
    assert nose == pytest.approx((v.x, v.y + 3.0 * config.CELL_M))      # +gy is toward the nose (up here)
    assert right == pytest.approx((v.x + 2.0 * config.CELL_M, v.y))     # +gx is to the right of the nose
    v.angle = 0.0                                                  # nose along +x: right is now -y
    assert v.grid_to_local(cx, cy + 1.0) == pytest.approx((v.x + 1.0, v.y))
    assert v.grid_to_local(cx + 1.0, cy) == pytest.approx((v.x, v.y - 1.0))


def test_flight_readouts(make_world):
    w = make_world("Starter")
    v = w.vessel
    assert v.altitude() == pytest.approx(0.0, abs=0.01)           # standing: base on the ground
    assert v.up_angle() == pytest.approx(math.pi / 2, abs=1e-6)
    w.place_in_orbit("earth", 200.0)
    assert v.speed() == pytest.approx(86.6, abs=0.05)
    assert v.horizontal_speed() == pytest.approx(v.speed()) and v.tangential_speed() > 0.0
    assert v.vertical_speed() == pytest.approx(0.0, abs=1e-9)
    assert v.altitude_asl() == pytest.approx(200.0)
    w.place_in_orbit("earth", 200.0, ccw=False)
    assert v.tangential_speed() == pytest.approx(-86.6, abs=0.05)
    t = 123.0
    hx, hy = w.system.home.position_at(t)
    hvx, hvy = w.system.home.velocity_at(t)
    assert v.world_position(t) == pytest.approx((hx + v.x, hy + v.y))
    assert v.world_velocity(t) == pytest.approx((hvx + v.vx, hvy + v.vy))


# ----------------------------------------------------------- thrust, torque
def test_centred_engine_pushes_straight_and_off_centre_engine_spins():
    straight = in_orbit(build([("engine_s", 4, 0), ("tank_s", 4, 1), ("pod", 4, 3)]))
    v = straight.vessel
    v.sas_mode = "off"
    v.input_throttle = 1.0
    speed0 = v.speed()
    straight.simulate(1.0)
    assert abs(v.angular_velocity) < 1e-9
    assert v.speed() > speed0 + 5.0

    # engine hung to the RIGHT of the centre of mass: it pushes the right side forward, nose swings left (CCW)
    right = in_orbit(build([("pod", 4, 4), ("tank_s", 4, 2), ("girder", 4, 1), ("girder", 6, 1), ("engine_s", 6, 0)]))
    v = right.vessel
    assert v.design.stats().thrust_offset > 1.0
    v.sas_mode = "off"
    v.input_throttle = 1.0
    right.simulate(0.5)
    assert v.angular_velocity > 0.5
    # mirrored: clockwise
    left = in_orbit(build([("pod", 4, 4), ("tank_s", 4, 2), ("girder", 4, 1), ("girder", 2, 1), ("engine_s", 2, 0)]))
    v = left.vessel
    v.sas_mode = "off"
    v.input_throttle = 1.0
    left.simulate(0.5)
    assert v.angular_velocity < -0.5


def test_steering_with_gyro_and_gimbal(designs):
    w = in_orbit(designs["Starter"])
    v = w.vessel
    v.sas_mode = "off"
    v.input_steer = 1.0
    w.simulate(0.5)
    gyro_only = v.angular_velocity
    assert gyro_only > 0.2                                  # positive steer is counter-clockwise
    w2 = in_orbit(designs["Starter"])
    v2 = w2.vessel
    v2.sas_mode = "off"
    v2.input_steer = 1.0
    v2.input_throttle = 1.0
    w2.simulate(0.5)
    assert v2.angular_velocity > gyro_only * 1.2            # the gimballed engine adds authority
    v2.input_steer = -1.0
    w2.simulate(2.0)
    assert v2.angular_velocity < 0.0
    # manual steering is rate limited so nothing can be spun into a blur
    w3 = in_orbit(designs["Hopper"])
    w3.vessel.sas_mode = "off"
    w3.vessel.input_steer = 1.0
    w3.simulate(6.0)
    assert w3.vessel.angular_velocity <= config.SIM_STEER_MAX_RATE + 1e-6


def test_the_nose_stops_near_where_the_steer_key_is_released(make_world):
    # A first-flight player leaning over: full throttle, then the steer key held for a whole second.
    w = make_world("Starter")
    v = w.vessel
    v.input_throttle = 1.0
    w.simulate(3.0)                                              # about two seconds after liftoff
    start = v.angle
    v.input_steer = -1.0
    w.simulate(1.0)
    held = abs(v.angle - start)
    assert abs(v.angular_velocity) <= config.SIM_STEER_MAX_RATE + 1e-6     # a held key settles at a steady turn
    v.input_steer = 0.0
    w.simulate(2.5)                                              # SAS "hold" stops the spin
    total = abs(v.angle - start)
    assert math.radians(20.0) < held < total < math.radians(50.0)          # leaned, not flipped
    assert total - held < math.radians(20.0)                               # the coast after release is short
    assert abs(v.angular_velocity) < 0.02 and not v.destroyed


# ------------------------------------------------------------------- fuel
def test_tanks_side_by_side_drain_together_so_a_mirrored_rocket_flies_straight(make_world):
    # Three cores, as the workshop builds them with symmetry on: a tall tank and an engine each side.
    d = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6),
               ("tank_l", 2, 2), ("tank_l", 6, 2), ("engine", 2, 0), ("engine", 6, 0)])
    assert d.validate()[0] and d.stats().thrust_offset == pytest.approx(0.0, abs=1e-9)
    w = make_world(design=d)
    v = w.vessel
    cap = parts.get("tank_l").fuel_capacity
    v.input_throttle = 1.0
    w.simulate(10.0)
    left, mid, right = v.part_fuel[(2, 2)], v.part_fuel[(4, 2)], v.part_fuel[(6, 2)]
    assert 0.0 < mid < 0.5 * cap
    assert left == pytest.approx(mid, abs=1e-6) and right == pytest.approx(mid, abs=1e-6)
    assert v.com_grid()[0] == pytest.approx(5.0, abs=1e-6)       # still on the centreline
    assert abs(v.angle - v.up_angle()) < math.radians(1.0)       # hands off, it flew straight up
    w.drain_events()
    w.simulate(6.0)                                              # run them dry: all three end together
    assert v.fuel == pytest.approx(0.0, abs=1e-6) and all(f == 0.0 for f in v.part_fuel.values())
    assert kinds(w).count("fuel_out") == 1


def test_a_row_of_unequal_tanks_shares_the_draw_and_loses_no_fuel():
    d = build([("engine", 4, 0), ("tank_l", 4, 2), ("tank_s", 2, 2), ("tank_s", 6, 2), ("pod", 4, 6)])
    w = in_orbit(d)
    v = w.vessel
    small, big = parts.get("tank_s").fuel_capacity, parts.get("tank_l").fuel_capacity
    rate = parts.get("engine").thrust / parts.get("engine").exhaust_velocity
    v.input_throttle = 1.0
    w.simulate(10.0)
    burned = v.fuel_capacity - v.fuel
    assert burned == pytest.approx(rate * 10.0, rel=0.02) and burned / 3.0 < small
    # the same kilograms from each tank of the row, whatever its size
    assert small - v.part_fuel[(2, 2)] == pytest.approx(burned / 3.0, abs=1e-6)
    assert small - v.part_fuel[(6, 2)] == pytest.approx(burned / 3.0, abs=1e-6)
    assert big - v.part_fuel[(4, 2)] == pytest.approx(burned / 3.0, abs=1e-6)
    w.simulate(15.0)                                             # the small ones run out; the big one carries on alone
    assert v.part_fuel[(2, 2)] == 0.0 and v.part_fuel[(6, 2)] == 0.0 and 0.0 < v.part_fuel[(4, 2)] < big
    assert v.thrust_now == pytest.approx(parts.get("engine").thrust)          # and the engine never starved
    assert sum(v.part_fuel.values()) == pytest.approx(v.fuel, abs=1e-6)
    assert v.fuel_capacity - v.fuel == pytest.approx(burned + rate * 15.0, abs=1e-6)
    dry = sum(p.pdef.dry_mass for p in v.design.parts)
    assert v.mass == pytest.approx(dry + v.fuel, abs=1e-6)


def test_engines_drain_lowest_tanks_first_and_never_across_a_decoupler(designs):
    d = build([("engine", 4, 0), ("tank_s", 4, 2), ("tank_s", 4, 4), ("decoupler", 4, 6),
               ("engine_s", 4, 7), ("tank_s", 4, 8), ("pod", 4, 10)])
    w = in_orbit(d)
    v = w.vessel
    cap = parts.get("tank_s").fuel_capacity
    assert v.fuel_capacity == pytest.approx(3 * cap) and v.stage_fuel_capacity == pytest.approx(2 * cap)
    v.input_throttle = 1.0
    w.simulate(3.0)
    low, mid, top = v.part_fuel[(4, 2)], v.part_fuel[(4, 4)], v.part_fuel[(4, 8)]
    assert low < cap and mid == pytest.approx(cap) and top == pytest.approx(cap)
    burn_rate = parts.get("engine").thrust / parts.get("engine").exhaust_velocity
    w.simulate(cap / burn_rate)                                  # long enough to empty the lowest tank
    assert v.part_fuel[(4, 2)] == 0.0 and v.part_fuel[(4, 4)] < cap
    assert v.part_fuel[(4, 8)] == pytest.approx(cap)             # above the decoupler: untouched
    w.simulate(2.0 * cap / burn_rate)                            # run the first stage dry
    assert v.stage_fuel == pytest.approx(0.0, abs=1e-6) and v.thrust_now == 0.0 and v.throttle == 0.0
    assert v.fuel == pytest.approx(cap)
    events = kinds(w)
    assert events.count("fuel_out") == 1 and events[-1] in ("fuel_out", "engine_off")
    assert "engine_on" in events and "engine_off" in events
    assert w.stage()
    assert v.stage_fuel == pytest.approx(cap) and v.max_thrust == pytest.approx(parts.get("engine_s").thrust)
    w.simulate(1.0)                                              # throttle is still up: the next stage lights
    assert v.thrust_now > 0.0 and v.part_fuel[(4, 8)] < cap
    assert "engine_on" in kinds(w)


def test_throttle_follows_the_input_and_burns_at_the_catalogue_rate(designs):
    w = in_orbit(designs["Starter"])
    v = w.vessel
    eng = parts.get("engine")
    v.input_throttle = 0.5
    w.simulate(2.0)
    assert v.throttle == pytest.approx(0.5) and v.thrust_now == pytest.approx(0.5 * eng.thrust)
    f0, m0 = v.fuel, v.mass
    w.simulate(1.0)
    assert f0 - v.fuel == pytest.approx(0.5 * eng.thrust / eng.exhaust_velocity, rel=1e-6)
    assert m0 - v.mass == pytest.approx(f0 - v.fuel)
    assert v.delta_v_left() == pytest.approx(eng.exhaust_velocity * math.log(v.mass / (v.mass - v.fuel)))
    v.input_throttle = 0.0
    w.simulate(0.5)
    assert v.throttle == 0.0 and v.thrust_now == 0.0


# --------------------------------------------------------------- boosters
def test_boosters_light_at_liftoff_ignore_the_throttle_and_drop_when_empty(make_world):
    w = make_world("Explorer")
    v = w.vessel
    booster = parts.get("booster")
    assert v.booster_fuel == pytest.approx(2 * booster.fuel_capacity)
    w.simulate(0.5)
    assert v.thrust_now == 0.0 and v.booster_fuel == pytest.approx(2 * booster.fuel_capacity)   # not lit yet
    n_parts = len(v.design.parts)
    v.input_throttle = 0.4
    v.sas_mode = "up"
    w.simulate(1.0)
    v.input_throttle = 0.0                                     # cut the main engine: boosters keep burning
    w.simulate(1.0)
    assert v.thrust_now == pytest.approx(2 * booster.thrust)
    burn = booster.fuel_capacity / (booster.thrust / booster.exhaust_velocity)
    w.simulate(burn)
    events = w.drain_events()
    dropped = [e for e in events if e.kind == "booster_dropped"]
    assert len(dropped) == 2 and {e.data["side"] for e in dropped} == {-1.0, 1.0}
    assert all("booster" in e.data["parts"] for e in dropped)
    assert [e.kind for e in events].index("liftoff") < [e.kind for e in events].index("booster_dropped")
    assert v.booster_fuel == 0.0 and v.thrust_now == 0.0
    assert not any(p.part_id == "booster" for p in v.design.parts)
    assert len(v.design.parts) == n_parts - 4                   # two boosters and the fins that hung on them
    assert len(w.debris) == 2
    assert all(any(p.part_id == "booster" for p in d.design.parts) for d in w.debris)
    left, right = sorted(w.debris, key=lambda d: d.com_grid()[0])
    assert left.angular_velocity != right.angular_velocity     # they tumble away to either side


# ---------------------------------------------------------------- staging
def test_staging_splits_at_the_lowest_decoupler(designs):
    w = in_orbit(designs["Explorer"])
    v = w.vessel
    mass0 = v.mass
    px0, py0 = v.mass * v.vx, v.mass * v.vy
    pod_before = v.grid_to_local(*next(p for p in v.design.parts if p.pdef.is_command).centre())
    assert v.stages_left == 1
    assert v.max_thrust == pytest.approx(parts.get("engine").thrust + 2 * parts.get("booster").thrust)
    assert w.stage() is True
    ids = sorted(p.part_id for p in v.design.parts)
    assert ids == ["engine_s", "leg", "leg", "pod", "tank_s"]             # the legs stay with the lander
    assert len(w.debris) == 1
    lower = w.debris[0]
    assert sorted(p.part_id for p in lower.design.parts) == [
        "booster", "booster", "decoupler", "engine", "fin", "fin", "tank_l"]
    assert v.mass + lower.mass == pytest.approx(mass0)
    # momentum is conserved and the two halves are pushed apart along the axis
    assert v.mass * v.vx + lower.mass * lower.vx == pytest.approx(px0, rel=1e-9)
    assert v.mass * v.vy + lower.mass * lower.vy == pytest.approx(py0, rel=1e-9)
    sep = (v.vx - lower.vx) * math.cos(v.angle) + (v.vy - lower.vy) * math.sin(v.angle)
    assert sep == pytest.approx(config.SIM_SEPARATION_IMPULSE * (1 / v.mass + 1 / lower.mass), rel=1e-6)
    # nothing jumped: the pod is where it was, and the debris is behind the vessel
    pod_after = v.grid_to_local(*next(p for p in v.design.parts if p.pdef.is_command).centre())
    assert pod_after == pytest.approx(pod_before, abs=1e-9)
    behind = (lower.x - v.x) * math.cos(v.angle) + (lower.y - v.y) * math.sin(v.angle)
    assert behind < -3.0
    # the upper engine was blocked by the decoupler and is now free
    assert v.max_thrust == pytest.approx(parts.get("engine_s").thrust)
    assert v.stages_left == 0 and v.fuel_capacity == pytest.approx(parts.get("tank_s").fuel_capacity)
    ev = [e for e in w.drain_events() if e.kind == "staged"]
    assert len(ev) == 1 and ev[0].data["decoupler"] == (4, 6) and ev[0].data["stages_left"] == 0
    assert ev[0].data["dropped_parts"] == 7
    assert w.stage() is False and len(w.debris) == 1                       # nothing left to fire
    w.simulate(2.0)
    assert math.hypot(lower.x - v.x, lower.y - v.y) > 5.0                  # drifting apart


def test_two_decouplers_fire_bottom_first():
    d = build([("engine", 4, 0), ("tank_s", 4, 2), ("decoupler", 4, 4), ("engine_s", 4, 5), ("tank_s", 4, 6),
               ("decoupler", 4, 8), ("engine_s", 4, 9), ("tank_s", 4, 10), ("pod", 4, 12)])
    assert d.stats().stage_count == 3 and len(d.stats().stage_delta_v) == 3
    w = in_orbit(d)
    assert w.stage() and min(p.gy for p in w.vessel.design.parts) == 5
    assert w.stage() and min(p.gy for p in w.vessel.design.parts) == 9
    assert not w.stage() and len(w.debris) == 2


# --------------------------------------------------- felt acceleration, plumes
def test_felt_acceleration(make_world, designs):
    w = make_world("Starter")
    v = w.vessel
    w.simulate(1.0)
    fwd, left = v.felt_acceleration()
    assert fwd == pytest.approx(9.0, abs=0.2) and left == pytest.approx(0.0, abs=0.05)   # the pad pushes up
    w = in_orbit(designs["Starter"])
    v = w.vessel
    w.simulate(1.0)
    fwd, left = v.felt_acceleration()
    assert abs(fwd) < 0.01 and abs(left) < 0.01                    # free fall: weightless
    v.input_throttle = 1.0
    w.simulate(1.0)
    fwd, left = v.felt_acceleration()
    assert fwd == pytest.approx(v.thrust_now / v.mass, rel=0.05) and fwd > 10.0
    assert abs(left) < 0.2


def test_plumes(make_world):
    w = make_world("Explorer")
    v = w.vessel
    assert v.plumes() == []
    v.input_throttle = 1.0
    w.simulate(0.5)
    plumes = v.plumes()
    assert len(plumes) == 3 and all(isinstance(p, Plume) for p in plumes)      # main engine and two boosters
    for p in plumes:
        assert p.angle == pytest.approx(v.angle + math.pi)                      # exhaust goes out the tail
        assert 0.9 <= p.power <= 1.0 and 0.5 <= p.size <= 2.0
        assert math.hypot(p.x - v.x, p.y - v.y) < 8.0
        along = (p.x - v.x) * math.cos(v.angle) + (p.y - v.y) * math.sin(v.angle)
        assert along < 0.0                                                       # nozzles are behind the centre of mass
    main = max(plumes, key=lambda p: p.size)
    assert main.size == pytest.approx(2.0 * 0.72)
    v.input_throttle = 0.5
    w.simulate(0.5)
    powers = sorted(round(p.power, 2) for p in v.plumes())
    assert powers == [0.5, 1.0, 1.0]                                             # boosters cannot throttle


# -------------------------------------------------------------------- SAS
def tower():
    """A deliberately clumsy craft: huge inertia, one small gyro."""
    return build([("engine", 4, 0), ("tank_l", 4, 2), ("tank_l", 4, 6), ("tank_l", 4, 10), ("pod", 4, 14),
                  ("booster", 3, 0, True), ("booster", 6, 0, False), ("tank_l", 2, 4), ("tank_l", 6, 4)])


@pytest.mark.parametrize("name", ["Starter", "Explorer", "Hopper", "Tower"])
def test_sas_hold_never_overshoots_or_oscillates(name, designs):
    design = tower() if name == "Tower" else designs[name]
    w = in_orbit(design)
    v = w.vessel
    v.sas_mode = "hold"
    start = v.angle
    v.hold_angle = start + math.radians(120.0)
    errors, rates = [], []
    for _ in range(int(25.0 / DT)):
        w.simulate(DT)
        errors.append(v.hold_angle - v.angle)
        rates.append(v.angular_velocity)
    assert min(errors) > -math.radians(0.02), "overshot the target"
    assert min(rates) > -1e-3, "turned back on itself"
    assert abs(errors[-1]) < math.radians(0.05) and abs(rates[-1]) < 1e-3
    # the error only ever shrinks
    assert all(b <= a + 1e-9 for a, b in zip(errors, errors[1:]))


@pytest.mark.parametrize("name", ["Starter", "Hopper", "Tower"])
def test_releasing_the_stick_stops_without_bouncing_back(name, designs):
    design = tower() if name == "Tower" else designs[name]
    w = in_orbit(design)
    v = w.vessel
    v.sas_mode = "hold"
    v.input_steer = 1.0
    w.simulate(1.5)
    assert v.angular_velocity > 0.3
    v.input_steer = 0.0
    rates = []
    for _ in range(int(20.0 / DT)):
        w.simulate(DT)
        rates.append(v.angular_velocity)
    assert min(rates) > -1e-3                               # never reverses
    assert abs(rates[-1]) < 1e-3
    assert v.hold_angle == pytest.approx(v.angle, abs=1e-3)


def test_sas_modes_point_where_they_say(designs):
    w = in_orbit(designs["Starter"])
    v = w.vessel

    def settle(mode, seconds=14.0):
        v.sas_mode = mode
        w.simulate(seconds)

    def err(target):
        return abs((target - v.angle + math.pi) % (2 * math.pi) - math.pi)

    settle("retrograde")
    assert err(math.atan2(-v.vy, -v.vx)) < math.radians(0.2)
    settle("up")
    assert err(v.up_angle()) < math.radians(0.2)
    settle("prograde")
    assert err(math.atan2(v.vy, v.vx)) < math.radians(0.2)
    # the target itself turns once per orbit and the nose keeps up with it
    w.simulate(20.0)
    assert err(math.atan2(v.vy, v.vx)) < math.radians(0.2)
    v.sas_mode = "off"
    v.angular_velocity = 0.3
    a0 = v.angle
    w.simulate(2.0)
    assert v.angle - a0 == pytest.approx(0.6, abs=1e-6)     # off means off: it just keeps spinning


# -------------------------------------------------------------------- air
def angle_of_attack_after(design, seconds=2.0, start_deg=15.0):
    w = World(generate_system(), design)
    v = w.vessel
    v.landed = False
    v.in_contact = False
    v.y += 40.0
    v.vy = 60.0
    v.angle = math.pi / 2 + math.radians(start_deg)
    v.sas_mode = "off"
    decel = None
    for i in range(int(seconds / DT)):
        vy0 = v.vy
        w.simulate(DT)
        if i == 0:
            decel = -(v.vy - vy0) / DT - w.system.home.mu / (v.x ** 2 + v.y ** 2)
    aoa = (v.angle - math.atan2(v.vy, v.vx) + math.pi) % (2 * math.pi) - math.pi
    return math.degrees(aoa), decel


def test_fins_low_down_keep_the_nose_forward():
    body = [("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6)]
    low, _ = angle_of_attack_after(build(body + [("fin", 3, 0, True), ("fin", 6, 0)]))
    none, _ = angle_of_attack_after(build(body))
    high, _ = angle_of_attack_after(build(body + [("fin", 3, 6, True), ("fin", 6, 6)]))
    assert low < 8.0            # weathervanes back toward the airflow
    assert 12.0 < none < 18.0   # no fins: neither helps nor hurts
    assert high > 20.0          # fins at the top: it wants to swap ends


def test_a_nose_cone_cuts_drag_and_air_slows_things_down(make_world):
    body = [("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("fin", 3, 0, True), ("fin", 6, 0)]
    _, blunt = angle_of_attack_after(build(body), seconds=DT, start_deg=0.0)
    _, pointy = angle_of_attack_after(build(body + [("nose", 4, 8)]), seconds=DT, start_deg=0.0)
    assert 0.0 < pointy < 0.75 * blunt
    # dropped from the top of the atmosphere, a rocket arrives slower than it would in a vacuum
    w = make_world("Starter")
    v = w.vessel
    v.landed = False
    v.in_contact = False
    v.y += 120.0
    v.sas_mode = "off"
    while v.altitude() > 5.0:
        w.simulate(DT)
    vacuum = math.sqrt(2.0 * 9.0 * 115.0)
    assert 0.5 * vacuum < -v.vertical_speed() < 0.97 * vacuum
    assert 0.6 < v.air_density < 1.2 and v.dynamic_pressure > 100.0
