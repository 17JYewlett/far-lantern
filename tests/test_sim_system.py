"""The generated solar system: scale, derived values, terrain and visuals."""
from __future__ import annotations

import math

import numpy as np
import pytest

from game import config
from game.sim import generate_system
from game.sim import orbit as O
from game.sim.system_gen import PAD_ANGLE, PAD_FLAT_M, PAD_HEIGHT, SYSTEM
from game.visuals import VISUAL_KINDS


def test_tree_shape_and_lookup(system):
    assert system.root.is_star and system.root.parent is None
    assert system.root.soi_radius == math.inf
    assert system.name == "sol" and system.root.id == "sol"
    assert system.home.id == "earth" and system.home.parent is system.root
    assert [b.id for b in system.bodies] == [s.id for s in SYSTEM]
    seen = set()
    for body in system.bodies:
        assert system.get(body.id) is body
        if body.parent is not None:
            assert body.parent.id in seen, "parents must come before children"
            assert body in body.parent.children
        seen.add(body.id)
    # the Sun's four planets in their real order, Earth with its one moon, Jupiter with two
    assert [c.id for c in system.root.children] == ["mercury", "earth", "mars", "jupiter"]
    assert {c.id for c in system.home.children} == {"moon"}
    assert {c.id for c in system.get("jupiter").children} == {"io", "europa"}
    assert system.get("mercury").children == [] and system.get("mars").children == []
    kinds = {b.visual.kind for b in system.bodies}
    assert kinds <= set(VISUAL_KINDS) and {"star", "terra", "moon", "jupiter", "lava", "mars", "desert", "ice"} <= kinds
    jupiter = system.get("jupiter").visual           # the real one's tan and cream bands, not a ringed giant
    assert jupiter.banding >= 0.9 and jupiter.ring_outer == 0.0 and not system.get("jupiter").landable
    # names carry their article where English wants one
    assert system.root.name == "the Sun" and system.get("moon").name == "the Moon"
    assert [b.name for b in system.bodies[1:]] == ["Mercury", "Earth", "the Moon", "Mars", "Jupiter", "Io", "Europa"]


def test_legacy_ids_still_resolve():
    old = generate_system(system="tarn")
    assert old.name == "sol" and [b.id for b in old.bodies] == [s.id for s in SYSTEM]
    assert np.array_equal(old.home.terrain, generate_system().home.terrain)
    moon = old.get("nib")
    assert moon.id == "moon" and moon is old.get("moon")
    assert old.get("tarn") is old.home and old.home.id == "earth"
    assert old.get("auren") is old.root and old.get("gloam").id == "jupiter"
    assert old.get("kiln").id == "mercury" and old.get("mote").id == "io"
    with pytest.raises(KeyError):
        old.get("corra")                                          # Tarn's second moon has no successor
    with pytest.raises(KeyError):
        old.get("pluto")
    with pytest.raises(ValueError):
        generate_system(system="nib")                             # a body id is not a system name


def test_home_world_matches_the_brief(system):
    home = system.home
    assert home.radius == pytest.approx(1000.0)
    assert home.surface_gravity == pytest.approx(9.0)
    assert home.mu == pytest.approx(9.0e6)
    assert home.atmosphere_height == pytest.approx(140.0)
    assert home.atmosphere_scale_height == pytest.approx(28.0)
    assert home.circular_speed(200.0) == pytest.approx(86.6, abs=0.05)
    assert home.circular_period(200.0) == pytest.approx(87.06, abs=0.05)
    assert home.visual.awaken == 1.0
    moon = system.get("moon")
    assert moon.radius == pytest.approx(260.0) and moon.surface_gravity == pytest.approx(1.8)
    assert moon.orbit_radius == pytest.approx(14_000.0)
    assert moon.atmosphere_height == 0.0 and moon.visual.kind == "moon"
    # the far landing: Mars, a planet of its own with a tenth of Earth's air
    mars = system.get("mars")
    assert mars.parent is system.root and mars.landable and mars.visual.kind == "mars"
    assert mars.orbit_radius == pytest.approx(610_000.0) and mars.radius == pytest.approx(540.0)
    assert mars.surface_gravity == pytest.approx(3.4) and mars.atmosphere_height == pytest.approx(60.0)
    assert mars.atmosphere_density0 == pytest.approx(0.1 * home.atmosphere_density0)
    # Jupiter's ice moon, airless
    europa = system.get("europa")
    assert europa.parent is system.get("jupiter") and europa.visual.kind == "ice"
    assert europa.orbit_radius == pytest.approx(64_000.0) and europa.radius == pytest.approx(170.0)
    assert europa.atmosphere_height == 0.0
    # Mercury is airless now; Jupiter is further out, so its sphere of influence is wide
    mercury, jupiter = system.get("mercury"), system.get("jupiter")
    assert mercury.atmosphere_height == 0.0 and mercury.radius == pytest.approx(400.0)
    assert mercury.orbit_radius < home.orbit_radius < mars.orbit_radius < jupiter.orbit_radius
    assert jupiter.orbit_radius == pytest.approx(1_400_000.0) and jupiter.soi_radius == pytest.approx(625_000.0, rel=0.01)
    # Mars's whole sphere of influence is clear of Earth's and of Jupiter's
    assert mars.orbit_radius - mars.soi_radius > home.orbit_radius + home.soi_radius
    assert mars.orbit_radius + mars.soi_radius < jupiter.orbit_radius - jupiter.soi_radius


def test_derived_values_come_from_the_formulas(system):
    for body in system.bodies:
        if body.parent is None:
            continue
        parent = body.parent
        assert body.orbit_period == pytest.approx(O.circular_period(parent.mu, body.orbit_radius))
        assert body.soi_radius == pytest.approx(body.orbit_radius * (body.mu / parent.mu) ** 0.4)
        assert body.orbit_speed == pytest.approx(math.sqrt(parent.mu / body.orbit_radius))
        # a moon's whole sphere of influence fits inside its parent's
        if parent.parent is not None:
            assert body.orbit_radius + body.soi_radius < parent.soi_radius
        # the sphere of influence clears the surface and the air with room for an orbit
        assert body.soi_radius > 3.0 * (body.radius + body.atmosphere_height)


def test_rails_are_circular_and_consistent(system):
    moon = system.get("moon")
    for t in (0.0, 123.4, 5000.0):
        x, y = moon.local_position_at(t)
        vx, vy = moon.local_velocity_at(t)
        assert math.hypot(x, y) == pytest.approx(moon.orbit_radius)
        assert x * vx + y * vy == pytest.approx(0.0, abs=1e-6)          # velocity is tangent
        assert x * vy - y * vx > 0.0                                    # counter-clockwise
        # velocity is the time derivative of position
        h = 1e-3
        x2, y2 = moon.local_position_at(t + h)
        assert (x2 - x) / h == pytest.approx(vx, abs=1e-3) and (y2 - y) / h == pytest.approx(vy, abs=1e-3)
        # absolute = parent's absolute + local
        px, py = system.home.position_at(t)
        ax, ay = moon.position_at(t)
        assert (ax, ay) == pytest.approx((px + x, py + y))
    assert system.root.position_at(99.0) == (0.0, 0.0)
    back = moon.local_position_at(moon.orbit_period)
    assert back == pytest.approx(moon.local_position_at(0.0), abs=1e-6)


def test_terrain_is_gentle_seeded_and_wraps(system):
    n = config.TERRAIN_SAMPLES
    for body in system.bodies:
        t = body.terrain
        assert t.dtype == np.float32 and t.shape == (n,)
        spec = next(s for s in SYSTEM if s.id == body.id)
        assert float(np.abs(t).max()) <= spec.terrain_amp + 1e-3
        # slope between neighbouring samples, including across the wrap
        step = 2.0 * math.pi * body.radius / n
        slope = np.abs(np.diff(np.append(t, t[0]))) / step
        assert float(slope.max()) < 0.45, body.id
        assert body.terrain_max == pytest.approx(float(t.max())) and body.terrain_min == pytest.approx(float(t.min()))
    assert not system.get("jupiter").landable and not system.root.landable
    assert float(np.abs(system.get("jupiter").terrain).max()) == 0.0
    assert float(np.abs(system.root.terrain).max()) == 0.0
    home = system.home
    assert -11.0 <= home.terrain_min and home.terrain_max <= 11.0 and home.terrain_max - home.terrain_min > 6.0
    moon = system.get("moon")
    assert moon.terrain_max - moon.terrain_min > 2.0


def test_launch_pad_is_flat(system):
    home = system.home
    assert system.pad_angle == pytest.approx(PAD_ANGLE) == pytest.approx(math.pi / 2)
    for metres in (-PAD_FLAT_M * 0.9, -5.0, 0.0, 5.0, PAD_FLAT_M * 0.9):
        angle = PAD_ANGLE + metres / home.radius
        assert home.terrain_height(angle) == pytest.approx(PAD_HEIGHT, abs=0.01)
        nx, ny = home.surface_normal(angle)
        assert nx * math.cos(angle) + ny * math.sin(angle) == pytest.approx(1.0, abs=1e-5)
    assert home.terrain_height(PAD_ANGLE) == pytest.approx(PAD_HEIGHT, abs=1e-6)


def test_terrain_lookup_interpolates_and_wraps(system):
    moon = system.get("moon")
    n = config.TERRAIN_SAMPLES
    step = 2.0 * math.pi / n
    for i in (0, 1, 17, n - 1):
        assert moon.terrain_height(i * step) == pytest.approx(float(moon.terrain[i]), abs=1e-5)
        mid = 0.5 * (float(moon.terrain[i]) + float(moon.terrain[(i + 1) % n]))
        assert moon.terrain_height((i + 0.5) * step) == pytest.approx(mid, abs=1e-5)
    assert moon.terrain_height(-0.3) == pytest.approx(moon.terrain_height(2 * math.pi - 0.3), abs=1e-6)
    assert moon.terrain_height(7.0) == pytest.approx(moon.terrain_height(7.0 - 2 * math.pi), abs=1e-6)
    assert moon.surface_radius(1.0) == pytest.approx(moon.radius + moon.terrain_height(1.0))
    angles = np.array([0.1, 1.0, 3.0, 6.2, -0.5, 9.0])
    assert moon.terrain_heights(angles) == pytest.approx([moon.terrain_height(a) for a in angles], abs=1e-5)
    nx, ny = moon.surface_normal(1.0)
    assert math.hypot(nx, ny) == pytest.approx(1.0)
    # editing the terrain and refreshing is how a future crater-digging mechanic works
    fresh = generate_system().get("moon")
    fresh.terrain[5] = -7.5
    fresh.refresh_terrain()
    assert fresh.terrain_height(5 * step) == pytest.approx(-7.5)


def test_atmosphere_density(system):
    home = system.home
    assert home.air_density(0.0) == pytest.approx(home.atmosphere_density0)
    assert home.air_density(home.atmosphere_height) == 0.0
    assert home.air_density(home.atmosphere_height - 0.01) < 1e-3          # no step at the top
    assert home.air_density(500.0) == 0.0
    assert home.air_density(28.0) == pytest.approx(home.atmosphere_density0 * math.exp(-1.0), rel=0.03)
    samples = [home.air_density(h) for h in range(0, 141, 10)]
    assert all(a > b for a, b in zip(samples, samples[1:]))
    assert system.get("moon").air_density(0.0) == 0.0
    assert system.get("mercury").air_density(0.0) == 0.0 and system.get("europa").air_density(0.0) == 0.0
    mars = system.get("mars")
    assert mars.air_density(0.0) == pytest.approx(mars.atmosphere_density0) and mars.air_density(mars.atmosphere_height) == 0.0
    assert system.root.air_density(100.0) == 0.0                             # the corona has no drag


def test_same_seed_same_system_and_dormant_worlds():
    a, b, c = generate_system(11), generate_system(11), generate_system(12)
    for ba, bb in zip(a.bodies, b.bodies):
        assert np.array_equal(ba.terrain, bb.terrain)
        assert ba.visual == bb.visual
    assert not np.array_equal(a.home.terrain, c.home.terrain)
    for body in a.bodies:
        if body is a.home or body.is_star:
            assert body.visual.awaken == 1.0
        elif config.HOOK_AWAKEN:
            assert body.visual.awaken == pytest.approx(0.15)
        assert body.visual.atmosphere_height == pytest.approx(body.atmosphere_height)
