"""Flights between planets (game/sim/interplanetary.py): Earth to Mars, the way the "Land on Mars" goal was timed."""
from __future__ import annotations

import math
import time

import pytest

from game.sim import World, autopilot, generate_system, interplanetary, starter_designs
from game.sim.system_gen import MARS_PHASE_DEG


def in_low_orbit(design: str = "Explorer") -> World:
    world = World(generate_system(), starter_designs()[design])
    assert autopilot.fly_to_orbit(world, 200.0)
    return world


def test_the_half_ellipse_to_mars_wants_mars_an_eighth_of_the_way_ahead():
    system = generate_system()
    lead = math.degrees(interplanetary.hohmann_lead(system.get("earth"), system.get("mars")))
    assert 40.0 < lead < 50.0                             # the goal hint says "an eighth of the way round"
    with pytest.raises(ValueError):
        interplanetary.hohmann_lead(system.get("earth"), system.get("moon"))     # a moon is not a planet's neighbour


def test_the_first_window_opens_a_little_after_liftoff_and_the_next_a_day_later():
    world = in_low_orbit()
    wall = time.perf_counter()
    plan = interplanetary.plan_departure(world, "mars")
    assert time.perf_counter() - wall < 1.0               # planned on paper with the map's own prediction: quick
    assert plan is not None and plan.target_id == "mars"
    assert 600.0 < plan.burn_time < 2400.0, MARS_PHASE_DEG    # long enough to reach orbit first, short enough to wait
    assert 30.0 < plan.delta_v < 40.0                     # a little over the escape from low orbit
    assert 20000.0 < plan.arrival_time - plan.burn_time < 35000.0
    later = interplanetary.plan_departure(world, "mars", after=plan.burn_time + 10000.0)
    assert later is not None and later.burn_time - plan.burn_time > 60000.0     # the next one is about a day later


def test_a_plan_needs_a_planet_round_the_same_star():
    world = in_low_orbit()
    with pytest.raises(ValueError):
        interplanetary.plan_departure(world, "moon")
    with pytest.raises(ValueError):
        interplanetary.plan_departure(world, "io")            # Jupiter's moon: not round the same star


def test_explorer_flies_to_mars_and_lands_on_it():
    world = in_low_orbit()
    plan = interplanetary.plan_departure(world, "mars")
    events = []
    assert interplanetary.fly_interplanetary(world, "mars")
    events += world.drain_events()
    assert world.vessel.body.id == "mars"
    assert world.time == pytest.approx(plan.arrival_time, rel=0.1)       # the flight goes where the plan said
    soi = [(e.data["from"], e.data["to"]) for e in events if e.kind == "soi_change"]
    assert soi == [("earth", "sol"), ("sol", "mars")]
    world.stage()                                          # leave the spent first stage behind
    assert autopilot.fly_landing(world, timeout=30000.0, coast_warp=5)
    v = world.vessel
    assert v.landed and not v.destroyed and v.body.id == "mars" and v.delta_v_left() > 50.0
    assert world.time < 40000.0                            # inside the goal's par (12 hours), with room to spare


def test_a_faster_arc_gets_there_sooner_for_about_the_same_burn():
    slow, fast = in_low_orbit(), in_low_orbit()
    mars = slow.system.get("mars")
    slow_plan = interplanetary.plan_departure(slow, "mars")
    fast_plan = interplanetary.plan_departure(fast, "mars", reach=1.15 * mars.orbit_radius)
    assert slow_plan is not None and fast_plan is not None
    assert fast_plan.delta_v < slow_plan.delta_v + 1.0     # from low orbit, a faster arc costs almost nothing more
    assert interplanetary.fly_interplanetary(slow, "mars")
    assert interplanetary.fly_interplanetary(fast, "mars", reach=1.15 * mars.orbit_radius)
    assert fast.time < 0.85 * slow.time
