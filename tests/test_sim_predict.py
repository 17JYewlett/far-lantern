"""Trajectory prediction: the patches, their ends, the markers, the cache, and never raising."""
from __future__ import annotations

import math
import random

import pytest

from game import config
from game.sim import TrajectoryPatch, World, generate_system, prediction, starter_designs
from game.sim import orbit as O

DT = config.PHYSICS_DT


def orbiting(altitude=250.0, body="earth", boost=1.0, name="Starter"):
    w = World(generate_system(), starter_designs()[name])
    w.place_in_orbit(body, altitude)
    w.vessel.vx *= boost
    w.vessel.vy *= boost
    w.invalidate_prediction()
    return w


def test_landed_and_destroyed_give_no_path(make_world):
    w = make_world("Starter")
    assert w.predict() == []
    w.vessel.destroyed = True
    assert w.predict() == []


def test_closed_orbit_patch():
    w = orbiting(boost=1.05)
    v = w.vessel
    patches = w.predict()
    assert len(patches) == 1
    p = patches[0]
    assert isinstance(p, TrajectoryPatch) and p.body_id == "earth" and p.end == "closed"
    assert len(p.points) == 128
    assert all(isinstance(c, float) for pt in p.points[:4] for c in pt)
    assert p.points[0] == pytest.approx((v.x, v.y), abs=1e-6)          # starts at the ship
    assert p.points[-1] == pytest.approx(p.points[0], abs=1e-6)        # and closes
    o = w.orbit()
    assert p.pe_alt == pytest.approx(o.rp - 1000.0) and p.ap_alt == pytest.approx(o.ra - 1000.0)
    assert p.pe_alt == pytest.approx(250.0, abs=1e-6)                  # we boosted at what is now periapsis
    assert math.hypot(*p.periapsis) == pytest.approx(o.rp) and math.hypot(*p.apoapsis) == pytest.approx(o.ra)
    assert p.periapsis == pytest.approx((v.x, v.y), abs=1e-3)
    assert p.apoapsis[1] < -1000.0                                     # the far side of the world
    assert p.period == pytest.approx(o.period) and p.eccentricity == pytest.approx(o.e)
    assert p.time_to_ap == pytest.approx(o.period / 2.0, rel=1e-6)
    assert p.end_time - p.start_time == pytest.approx(o.period) and p.next_body_id is None
    # every drawn point really is on the orbit
    radii = [math.hypot(x, y) for x, y in p.points]
    assert min(radii) >= o.rp - 1e-6 and max(radii) <= o.ra + 1e-6
    assert w.apsides() == pytest.approx((p.ap_alt, p.pe_alt))
    assert w.predict(samples=32)[0].points[0] == pytest.approx(p.points[0])
    assert len(w.predict(samples=32)[0].points) == 32


def test_suborbital_path_ends_at_the_ground_and_tells_the_truth(make_world):
    w = make_world("Starter")
    v = w.vessel
    v.input_throttle = 1.0
    v.sas_mode = "hold"
    v.hold_angle = math.pi / 2 + 0.5                                   # lean over and burn out of the air
    while v.altitude_asl() < 150.0:
        w.simulate(DT)
    v.input_throttle = 0.0
    w.simulate(0.5)
    assert w.situation() == "suborbital"
    p = w.predict()[0]
    assert p.end == "impact" and p.pe_alt < 0.0 and p.ap_alt > v.altitude_asl()
    assert p.apoapsis is not None and p.periapsis is None              # periapsis is underground
    hit_x, hit_y = p.end_point
    home = w.system.home
    assert math.hypot(hit_x, hit_y) == pytest.approx(home.surface_radius(math.atan2(hit_y, hit_x)), abs=0.5)
    assert p.time_to_ap is not None and 0.0 < p.time_to_ap < p.end_time - p.start_time
    # coast to apoapsis in vacuum: the prediction was right about when and how high
    predicted_ap, t_ap = p.ap_alt, w.time + p.time_to_ap
    best = 0.0
    while w.time < t_ap + 2.0:
        w.simulate(DT)
        best = max(best, v.altitude_asl())
    assert best == pytest.approx(predicted_ap, abs=0.1)


def test_vertical_launch_is_predicted_without_raising(make_world):
    w = make_world("Starter")
    v = w.vessel
    v.sas_mode = "up"
    v.input_throttle = 1.0
    seen = set()
    for i in range(int(6.0 / DT)):
        w.simulate(DT)
        if v.landed:
            assert w.predict() == []                                   # still held down while the engine spools up
        elif i % 10 == 0:
            patches = w.predict()                                      # straight up: a rectilinear orbit
            assert len(patches) == 1 and patches[0].body_id == "earth"
            seen.add(patches[0].end)
            assert patches[0].pe_alt == pytest.approx(-1000.0, abs=5.0)
            assert all(math.isfinite(x) and math.isfinite(y) for x, y in patches[0].points)
    assert seen == {"impact"}
    assert abs(v.tangential_speed()) < 0.5
    w.orbit()
    assert w.situation() == "flying"


def test_escape_gives_a_second_patch_around_the_parent():
    w = orbiting(altitude=200.0, boost=1.45)
    patches = w.predict()
    # out of Earth's sphere, round the Sun, and (Jupiter's sphere is wide) on into a flyby of Jupiter
    assert [p.body_id for p in patches] == ["earth", "sol", "jupiter"]
    first, second, third = patches
    assert first.end == "escape" and first.ap_alt == math.inf and first.apoapsis is None
    assert first.next_body_id == "sol" and first.period == math.inf
    home, star, jupiter = w.system.home, w.system.root, w.system.get("jupiter")
    assert math.hypot(*first.end_point) == pytest.approx(home.soi_radius * config.SIM_SOI_EXIT_FACTOR, rel=1e-6)
    assert second.start_time == pytest.approx(first.end_time)
    # the second patch starts where the first ends, seen from the star
    hx, hy = home.local_position_at(first.end_time)
    assert second.points[0] == pytest.approx((first.end_point[0] + hx, first.end_point[1] + hy), rel=1e-9)
    # round the Sun: an ellipse clear of the corona whose far end reaches into Jupiter's sphere
    assert second.end == "encounter" and second.next_body_id == "jupiter"
    assert second.pe_alt > 0.0 and second.eccentricity < 1.0
    assert second.ap_alt + star.radius > jupiter.orbit_radius - jupiter.soi_radius
    jx, jy = jupiter.local_position_at(second.end_time)
    ex, ey = second.end_point
    assert math.hypot(ex - jx, ey - jy) == pytest.approx(jupiter.soi_radius, rel=1e-6)
    assert third.start_time == pytest.approx(second.end_time)
    assert third.points[0] == pytest.approx((ex - jx, ey - jy), rel=1e-9)
    assert third.end == "escape"                                       # a flyby, never a free capture
    assert len(w.predict(max_patches=1)) == 1
    assert [p.end for p in w.predict(max_patches=2)] == ["escape", "encounter"]
    # an ellipse that reaches past the sphere of influence escapes too, here into a closed orbit of the Sun
    w = orbiting(altitude=200.0, boost=1.40)
    assert w.orbit().closed and w.orbit().ra > home.soi_radius
    patches = w.predict()
    first = patches[0]
    assert first.end == "escape" and first.ap_alt == math.inf
    assert [p.body_id for p in patches] == ["earth", "sol"]
    assert patches[1].end == "closed" and patches[1].pe_alt > 0.0
    assert w.situation() == "escaping" and w.apsides()[0] == math.inf


def test_hyperbola_around_the_star_is_clipped_not_infinite():
    w = orbiting(altitude=2000.0, body="sol", boost=1.6)
    patches = w.predict()
    assert len(patches) == 1 and patches[0].end == "escape" and patches[0].next_body_id is None
    assert math.hypot(*patches[0].points[-1]) == pytest.approx(w.system.extent, rel=1e-6)
    assert w.situation() == "escaping"


def test_encounter_patch_matches_the_flight():
    w = orbiting(altitude=200.0)
    v = w.vessel
    moon = w.system.get("moon")
    mu, r1, r2 = w.system.home.mu, 1200.0, moon.orbit_radius
    a_t = 0.5 * (r1 + r2)
    flight = math.pi * math.sqrt(a_t ** 3 / mu)
    th = moon.orbit_phase + moon.mean_motion * (w.time + flight) - math.pi
    speed = math.sqrt(mu * (2.0 / r1 - 1.0 / a_t))
    v.x, v.y = r1 * math.cos(th), r1 * math.sin(th)
    v.vx, v.vy = -speed * math.sin(th), speed * math.cos(th)
    w.invalidate_prediction()
    patches = w.predict()
    assert [p.body_id for p in patches][:2] == ["earth", "moon"]
    first, second = patches[0], patches[1]
    assert first.end == "encounter" and first.next_body_id == "moon"
    assert second.end in ("escape", "impact")                          # a flyby or a hit, never a free capture
    assert math.hypot(*second.points[0]) == pytest.approx(moon.soi_radius, rel=2e-3)
    assert second.eccentricity > 1.0 or second.end == "impact"
    # fly it for real and compare with what was drawn
    while v.body is not moon and w.time < first.end_time + 30.0:
        w._physics_step(DT)
    assert v.body is moon
    assert w.time == pytest.approx(first.end_time, abs=1.0)
    assert (v.x, v.y) == pytest.approx(second.points[0], abs=25.0)
    assert w.orbit().rp - moon.radius == pytest.approx(second.pe_alt, abs=5.0)


def test_prediction_is_cached_until_something_changes():
    w = orbiting()
    v = w.vessel
    first = w.predict()
    assert w.predict() is first                                        # same frame: same object
    w.simulate(0.1)
    assert w.predict() is first                                        # coasting: reused for a moment
    w.simulate(config.SIM_PREDICT_REFRESH * 2)
    second = w.predict()
    assert second is not first and second[0].pe_alt == pytest.approx(first[0].pe_alt, abs=0.01)
    v.input_throttle = 1.0
    w.simulate(0.5)
    third = w.predict()
    assert third is not second and third[0].ap_alt > second[0].ap_alt + 5.0     # the burn shows up at once
    assert w.predict(max_patches=1) is not third
    v.input_throttle = 0.0
    w.simulate(0.5)
    before = w.predict()
    assert w.stage() is False
    v.vx += 3.0
    w.invalidate_prediction()
    assert w.predict() is not before


def test_predict_never_raises_on_awkward_states(system):
    rng = random.Random(5)
    ends = set()
    for body in system.bodies:
        escape = math.sqrt(2.0 * body.mu / body.radius)
        states = [
            (0.0, body.radius + 5.0, 0.0, 0.0),                        # at rest just above the ground
            (0.0, body.radius + 5.0, 0.0, 30.0),                       # straight up
            (0.0, body.radius + 5.0, 0.0, -30.0),                      # straight down
            (body.radius * 1.2, 0.0, 0.0, math.sqrt(2.0 * body.mu / (body.radius * 1.2))),   # exactly parabolic
            (body.radius * 1.2, 0.0, math.sqrt(2.0 * body.mu / (body.radius * 1.2)), 0.0),   # parabolic, radial
            (0.0, 0.0, 0.0, 0.0),                                      # at the centre
            (1e-9, 0.0, 0.0, 1e-9),
            (body.radius * 0.5, 0.0, 0.0, 10.0),                       # underground
            (0.0, body.radius * 3.0, escape * 5.0, 0.0),               # absurdly fast
        ]
        for _ in range(150):
            r = body.radius * (1.0 + rng.random() ** 2 * 50.0)
            th = rng.uniform(0.0, 2.0 * math.pi)
            sp = rng.choice([0.0, 1e-9, rng.uniform(0.0, 3.0) * math.sqrt(body.mu / r), math.sqrt(2.0 * body.mu / r)])
            d = rng.choice([th, th + math.pi, th + math.pi / 2, rng.uniform(0.0, 2.0 * math.pi)])
            states.append((r * math.cos(th), r * math.sin(th), sp * math.cos(d), sp * math.sin(d)))
        for state in states:
            patches = prediction.predict(system, body, state, rng.uniform(0.0, 1e5), 3, 48)
            assert 1 <= len(patches) <= 3
            for p in patches:
                ends.add(p.end)
                assert p.end in ("closed", "impact", "escape", "encounter")
                assert math.isfinite(p.pe_alt) and not math.isnan(p.ap_alt)
                assert all(math.isfinite(x) and math.isfinite(y) for x, y in p.points)
    assert ends == {"closed", "impact", "escape", "encounter"}


def test_find_encounter_agrees_with_the_patch():
    w = orbiting(altitude=200.0)
    moon = w.system.get("moon")
    mu, r1 = w.system.home.mu, 1200.0
    a_t = 0.5 * (r1 + moon.orbit_radius)
    flight = math.pi * math.sqrt(a_t ** 3 / mu)
    th = moon.orbit_phase + moon.mean_motion * flight - math.pi
    speed = math.sqrt(mu * (2.0 / r1 - 1.0 / a_t))
    state = (r1 * math.cos(th), r1 * math.sin(th), -speed * math.sin(th), speed * math.cos(th))
    o = O.elements(mu, *state)
    hit = prediction.find_encounter(o, 0.0, w.system.home, o.period)
    assert hit is not None and hit[1] is moon and 0.0 < hit[0] < flight
    x, y, _, _ = O.state_at(o, hit[0])
    nx, ny = moon.local_position_at(hit[0])
    assert math.hypot(x - nx, y - ny) == pytest.approx(moon.soi_radius, rel=1e-3)
    assert prediction.find_encounter(o, 0.0, w.system.home, hit[0] * 0.5) is None       # not within that horizon
    assert prediction.find_encounter(o, 0.0, w.system.home, o.period, exclude=moon) is None
    assert prediction.find_encounter(o, 0.0, moon, 100.0) is None                       # a moon has no moons
