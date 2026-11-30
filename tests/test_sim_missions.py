"""The mission rockets, flown end to end. The measured times are what docs/STORY.md budgets.

    Cold Soak        full throttle, parachute armed: back on the pad in about 38 s
    Long Lantern     to orbit on the gravity-turn autopilot in about 18 s
    Red Dust Lander  from low orbit, 90 degrees before the base: down by the base in about
                     54 s; three crew aboard, back in orbit about 21 s after liftoff
    Io Lander        from a 40 m orbit of Io, a quarter of a lap before the camp: a gentle burn,
                     down on the camp in about 38 s; three crew aboard, back in orbit in about
                     11.5 s at either fill, with or without the data case
"""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import autopilot, generate_system
from game.sim import orbit as O
from game.sim.missions import (CREW_MASS_KG, IO_CAMP_ANGLE, IO_FUEL, MISSION_STARTS, fly_site_landing,
                               mission_designs, mission_world, start_mission)

DT = config.PHYSICS_DT


def parts_of(design):
    return sorted((p.part_id, p.gx, p.gy) for p in design.parts)


def from_pad(world):
    return abs(O.wrap_angle(world.vessel.up_angle() - world.system.pad_angle)) * world.vessel.body.radius


def test_the_mission_designs_and_their_parts():
    d = mission_designs()
    assert set(d) == set(MISSION_STARTS) == {"cold_soak", "long_lantern", "red_dust_lander", "first_flight",
                                             "io_lander"}
    assert parts_of(d["cold_soak"]) == sorted([("leg", 3, 0), ("leg", 6, 0), ("engine_s", 4, 1), ("tank_s", 4, 2),
                                                ("canister", 4, 4), ("parachute", 4, 5)])
    assert parts_of(d["long_lantern"]) == sorted([
        ("engine", 4, 0), ("tank_l", 4, 2), ("tank_s", 4, 6), ("pod", 4, 8), ("parachute", 4, 10),
        ("escape_tower", 4, 11), ("booster", 3, 1), ("booster", 6, 1), ("fin", 2, 1), ("fin", 7, 1)])
    assert parts_of(d["red_dust_lander"]) == sorted([("leg", 3, 0), ("leg", 6, 0), ("engine_s", 4, 1),
                                                      ("tank_l", 4, 2), ("pod", 4, 6), ("parachute", 4, 8)])
    assert parts_of(d["io_lander"]) == sorted([("leg", 3, 0), ("leg", 6, 0), ("engine_s", 4, 1), ("girder", 4, 2),
                                                ("tank_s", 4, 3), ("pod", 4, 5)])      # no parachute: Io is airless
    assert d["long_lantern"].validate()[0] and d["red_dust_lander"].validate()[0] and d["io_lander"].validate()[0]
    assert not d["cold_soak"].validate()[0]                  # uncrewed: never goes through the workshop
    for mission_id, design in d.items():
        home = generate_system(system=MISSION_STARTS[mission_id].system).home
        assert design.is_connected() and design.stats(home).warnings in ([], ["No pod: nobody can fly it."])
        # the tutorial's Teaspoon is gentle on purpose (game/sim/missions.py): its high point grows slowly
        # enough for a first pilot to cut on time
        if mission_id == "io_lander":
            # it never flies at Earth (1.3 there, full): on Io, where it flies, it is far too strong if anything
            moon = generate_system(system=MISSION_STARTS[mission_id].system).get("io")
            assert design.stats(home).twr > 1.25 and design.stats(moon).twr > 10.0
            continue
        assert design.stats(home).twr > (1.25 if mission_id == "first_flight" else 1.5)


def test_cold_soak_climbs_out_of_the_air_and_lands_its_canister_on_the_pad():
    w = mission_world("cold_soak", time_of_day="night")
    v = w.vessel
    assert v.fuel_fraction == pytest.approx(MISSION_STARTS["cold_soak"].fuel)
    v.input_throttle = 1.0
    events = []
    start = w.time
    while w.time - start < 120.0 and not (v.landed and any(e.kind == "landed" for e in events)) and not v.destroyed:
        if w.time - start >= 1.0 and w.chute_state() == "packed":
            assert w.deploy_parachutes() == "armed"           # still climbing: it waits
        w.simulate(DT)
        events.extend(w.drain_events())
    kinds = [e.kind for e in events]
    assert "atmo_exit" in kinds and "chute_open" in kinds and "part_destroyed" not in kinds
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["speed"] < 6.0 and touch.data["safe"] and touch.data["on_legs"]
    landed = next(e for e in events if e.kind == "landed")
    assert landed.data["on_pad"] and landed.time - start < 90.0
    assert any(p.part_id == "canister" for p in v.design.parts) and from_pad(w) < 30.0


def test_long_lantern_reaches_orbit_with_its_tower_on():
    w = mission_world("long_lantern", time_of_day="afternoon")
    start = w.time
    assert autopilot.fly_to_orbit(w)
    assert w.situation() == "orbiting" and w.time - start < 30.0
    assert any(p.part_id == "escape_tower" for p in w.vessel.design.parts)


def test_red_dust_lander_lands_by_the_base_and_takes_three_crew_back_to_orbit():
    w = mission_world("red_dust_lander", time_of_day="afternoon")
    assert w.situation() == "orbiting" and w.vessel.body.id == "mars"
    start = w.time
    assert fly_site_landing(w, MISSION_STARTS["red_dust_lander"].burn_lead_deg)
    events = w.drain_events()
    touch = next(e for e in events if e.kind == "touchdown")
    assert touch.data["speed"] < 5.0 and touch.data["safe"]
    assert from_pad(w) < 100.0 and w.time - start < 90.0
    down = w.time - start

    v = w.vessel
    dry = v.mass
    v.set_cargo(3 * CREW_MASS_KG)
    assert v.mass == pytest.approx(dry + 3 * CREW_MASS_KG) and v.landed
    up = w.time
    assert autopilot.fly_to_orbit(w)
    assert w.situation() == "orbiting" and w.time - up < 90.0 and v.delta_v_left() > 50.0
    assert down + (w.time - up) < 150.0                      # both flights fit the four-minute storm


def _from_camp(world):
    return abs(O.wrap_angle(world.vessel.up_angle() - IO_CAMP_ANGLE)) * world.vessel.body.radius


def _land_on_the_camp(world):
    spec = MISSION_STARTS["io_lander"]
    return fly_site_landing(world, spec.burn_lead_deg, chute=False, site_angle=spec.site_angle,
                            burn_throttle=spec.burn_throttle)


def test_io_lander_starts_round_an_awake_io_and_lands_gently_on_the_camp():
    w = mission_world("io_lander", time_of_day="day")
    v = w.vessel
    assert w.situation() == "orbiting" and v.body.id == "io" and w.system.get("io").visual.awaken == 1.0
    assert v.fuel_fraction == pytest.approx(IO_FUEL)
    ahead = math.degrees(O.wrap_angle(IO_CAMP_ANGLE - v.up_angle()))
    assert ahead == pytest.approx(MISSION_STARTS["io_lander"].orbit_lead_deg, abs=0.5)
    start = w.time
    assert _land_on_the_camp(w)
    touch = next(e for e in w.drain_events() if e.kind == "touchdown")
    assert touch.data["speed"] < 5.0 and touch.data["safe"]
    assert _from_camp(w) < 100.0 and w.time - start < 60.0
    assert any(p.part_id == "engine_s" for p in v.design.parts)


@pytest.mark.parametrize("fill, case_kg", [(IO_FUEL, 0.0), (0.09, 0.0), (IO_FUEL, 120.0), (0.09, 120.0)])
def test_io_lander_lifts_three_crew_back_to_orbit_at_either_fill(fill, case_kg):
    # the Io story's climb (game/content/story/tuning.py IO_CLIMB_FUEL, IO_PLUME_FUEL, IO_CASE_KG): through the
    # ash with the data case is the tight one, but flown well it makes orbit
    w = mission_world("io_lander", time_of_day="day")
    assert _land_on_the_camp(w)
    v = w.vessel
    v.set_fuel_fraction(fill)
    v.set_cargo(3 * CREW_MASS_KG + case_kg)
    up = w.time
    assert autopilot.fly_to_orbit(w, MISSION_STARTS["io_lander"].altitude)
    assert w.situation() == "orbiting" and v.body.id == "io" and w.time - up < 30.0
    assert v.fuel_fraction > 0.05 * fill


@pytest.mark.parametrize("lead", [8.0, 12.0])
def test_the_base_landing_forgives_a_few_degrees_of_timing(lead):
    w = mission_world("red_dust_lander")
    assert fly_site_landing(w, lead)
    assert from_pad(w) < 100.0


def test_the_chute_takes_the_edge_off_on_mars_but_the_engine_does_the_landing():
    w = mission_world("red_dust_lander")
    start_mission(w, "red_dust_lander")
    w.deploy_parachutes()
    v = w.vessel
    v.vx, v.vy = 0.0, 0.0                                     # dropped from low orbit height, engine off
    w.invalidate_prediction()
    events = []
    while not v.landed and not v.destroyed and w.time < 400000.0:
        w.simulate(DT)
        events.extend(w.drain_events())
        if any(e.kind in ("touchdown", "crash") for e in events):
            break
    assert any(e.kind == "chute_open" for e in events)
    hit = next(e for e in events if e.kind in ("touchdown", "crash"))
    assert hit.kind == "crash" or hit.data["speed"] > 10.0    # on its own the canopy is not enough


def test_start_mission_puts_the_rocket_back_and_mission_world_sets_the_clock():
    w = mission_world("cold_soak", start_time=1234.0)
    assert w.time == pytest.approx(1234.0) and w.on_pad()
    w.vessel.set_fuel_fraction(1.0)
    start_mission(w, "cold_soak")
    assert MISSION_STARTS["cold_soak"].fuel < 1.0
    assert w.vessel.fuel_fraction == pytest.approx(MISSION_STARTS["cold_soak"].fuel)
    lander = mission_world("red_dust_lander")
    ahead = math.degrees(O.wrap_angle(lander.system.pad_angle - lander.vessel.up_angle()))
    assert ahead == pytest.approx(MISSION_STARTS["red_dust_lander"].orbit_lead_deg)
    assert generate_system(system="red_dust").name == MISSION_STARTS["red_dust_lander"].system
