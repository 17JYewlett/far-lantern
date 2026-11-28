"""The second solar system: a toy Mars, its moons and a distant Earth, beside the default Solar System."""
from __future__ import annotations

import math

import numpy as np
import pytest

from game.sim import World, generate_system, starter_designs
from game.sim.system_gen import MARS_BASE_ANGLE, MARS_BASE_HEIGHT, RED_DUST, SYSTEM, SYSTEMS
from game.visuals import VISUAL_KINDS


@pytest.fixture(scope="module")
def red():
    return generate_system(system="red_dust")


def test_systems_are_named_and_sol_is_the_default():
    assert set(SYSTEMS) == {"sol", "red_dust"}
    a, b = generate_system(), generate_system(system="sol")
    assert a.name == b.name == "sol" and a.home.id == "earth"
    assert [x.id for x in a.bodies] == [s.id for s in SYSTEM]
    assert np.array_equal(a.home.terrain, b.home.terrain)
    assert a.sites == {"pad": ("earth", a.pad_angle)}
    old = generate_system(system="tarn")                     # the old name still builds it
    assert old.name == "sol" and np.array_equal(old.home.terrain, a.home.terrain)
    with pytest.raises(ValueError):
        generate_system(system="pluto")


def test_red_dust_has_a_sun_mars_two_moons_and_a_distant_earth(red):
    assert red.name == "red_dust" and red.root.id == "sol" and red.root.is_star
    assert [b.id for b in red.bodies] == [s.id for s in RED_DUST]
    assert {b.name for b in red.bodies} == {"the Sun", "Earth", "Mars", "Phobos", "Deimos"}
    mars = red.home
    assert mars.id == "mars" and mars.parent is red.root
    assert {c.id for c in mars.children} == {"phobos", "deimos"}
    earth = red.get("earth")
    assert earth.parent is red.root and earth.orbit_radius < mars.orbit_radius
    assert mars.visual.kind == "mars" and "mars" in VISUAL_KINDS
    for b in red.bodies:
        assert b.visual.awaken == 1.0                         # nothing here is asleep


def test_mars_is_small_with_thin_shallow_air(red):
    mars, earth = red.home, generate_system().home
    assert mars.surface_gravity < 0.5 * earth.surface_gravity
    assert mars.atmosphere_density0 <= 0.15 * earth.atmosphere_density0
    assert mars.atmosphere_height < earth.atmosphere_height
    period = mars.circular_period(mars.low_orbit_altitude)
    assert 120.0 < period < 180.0                            # flights of about a minute each way


def test_the_base_is_a_flat_pad_on_mars(red):
    body, angle = red.site("base")
    assert body is red.home and angle == pytest.approx(MARS_BASE_ANGLE) == pytest.approx(red.pad_angle)
    for metres in (-20.0, 0.0, 20.0):
        assert body.terrain_height(angle + metres / body.radius) == pytest.approx(MARS_BASE_HEIGHT, abs=1e-4)
    assert red.site("pad") == (body, angle)


def test_a_world_works_on_mars(red):
    w = World(generate_system(system="red_dust"), starter_designs()["Hopper"])
    assert w.vessel.body.id == "mars" and w.on_pad() and w.situation() == "landed"
    w.place_in_orbit("mars", w.system.home.low_orbit_altitude)
    assert w.situation() == "orbiting"
    assert w.set_warp(4)[0]
    w.step(1.0)
    assert w.situation() == "orbiting"


def test_red_dust_is_deterministic():
    a, b = generate_system(3, system="red_dust"), generate_system(3, system="red_dust")
    for x, y in zip(a.bodies, b.bodies):
        assert np.array_equal(x.terrain, y.terrain) and x.visual == y.visual
    assert not np.array_equal(a.home.terrain, generate_system(4, system="red_dust").home.terrain)


def test_the_moons_are_well_clear_of_low_orbit(red):
    mars = red.home
    low = mars.radius + mars.low_orbit_altitude
    for moon in mars.children:
        assert moon.orbit_radius - moon.soi_radius > 2.0 * low
        assert moon.soi_radius > moon.radius
    assert math.isfinite(mars.soi_radius) and mars.soi_radius > 20.0 * low
