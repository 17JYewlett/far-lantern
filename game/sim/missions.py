"""Ready-made rockets for flights that are not built in the workshop, and how each one starts.

    mission_designs()                  {"cold_soak", "long_lantern", "red_dust_lander", "first_flight"}: fresh copies
    MISSION_STARTS[id]                 which system, pad or orbit, tank fill, where in the orbit
    mission_world(id, seed, time_of_day=None, start_time=None) -> World     a World set up for it
    start_mission(world, id)           put an existing World's vessel back at that start
    fly_site_landing(world, burn_lead_deg)   scripted pilot: from orbit down onto the pad or base
    CREW_MASS_KG                       one person boarding (Vessel.set_cargo takes the total)

The ids are stable; the names on the designs are plain labels the content layer
may replace. Every design is flown end to end in tests/test_sim_missions.py:

    cold_soak         legs, Wick engine, short tank (10 % full), sample canister and
                      parachute on top; no pod (validate() says so: it never goes
                      through the workshop). Full throttle straight up with the
                      parachute armed: out of Tarn's air (140 m), about 200 m up, back
                      on the pad on its legs at about 4.6 m/s, 23 s after liftoff. A
                      lean of under a second still comes down within 200 m
    long_lantern      escape tower, parachute, pod, a core stage (bell engine, tall and
                      short tank) and two boosters with fins. Reaches orbit in about
                      18 s on the gravity-turn autopilot; or fire the tower in the
                      first seconds and the pod comes down on its parachute
    red_dust_lander   parachute, pod, tall tank, Wick engine and legs. From a low orbit
                      of Red Dust's Mars: kill the sideways speed when the base is
                      `burn_lead_deg` ahead and it lands by the base; then three crew
                      board and it climbs back to orbit in about 21 s
    first_flight      the tutorial's rocket (Round Before Tea): legs, Wick engine,
                      short tank, two fins, pod and parachute. Gentle on purpose
                      (thrust to weight 1.3 on the pad), so the high point grows slowly
                      enough for a first pilot to cut the engine on time. Lean 25
                      degrees, X once the high point is 240 m, then flat out at the
                      top: orbit with about a fifth of the tank left.
                      Its start is a low orbit `orbit_lead_deg` short of the pad (the
                      story puts the climb on the pad itself): burn back, open the
                      chute and land on its legs, in daylight near home;
                      the chute alone touches down at 6 to 8 m/s, so the last few
                      metres want a touch of throttle (about a quarter) to land under 6
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import clock
from . import orbit as orb_mod
from .autopilot import LandingAutopilot
from .design import RocketDesign, _build
from .system_gen import generate_system
from .world import World

CREW_MASS_KG = 80.0           # one person and their suit (three board the lander at the base)
LANDING_HANDOVER_SPEED = 1.5  # m/s of sideways speed left when fly_site_landing hands over to LandingAutopilot


@dataclass(frozen=True)
class MissionStart:
    """Where and how a mission rocket starts. Measured, not guessed: see tests/test_sim_missions.py."""

    system: str                       # a system_gen.SYSTEMS name
    start: str                        # "pad" (standing on the pad, engines off) | "orbit" (low circular orbit)
    fuel: float = 1.0                 # fraction every tank starts at (Vessel.set_fuel_fraction)
    orbit_lead_deg: float = 0.0       # orbit starts: this many degrees before the pad, going counter-clockwise
    burn_lead_deg: float = 0.0        # landing advice: kill the sideways speed when the pad is this far ahead


MISSION_STARTS: dict[str, MissionStart] = {
    "cold_soak": MissionStart("tarn", "pad", fuel=0.10),   # 2026-11-28 playtest: was 0.15 (507 m, a 33 s coast)
    "long_lantern": MissionStart("tarn", "pad"),
    "red_dust_lander": MissionStart("red_dust", "orbit", orbit_lead_deg=90.0, burn_lead_deg=10.0),
    # Round Before Tea: its climb is put on the pad (Start "pad"); the home flight raises this orbit and burns
    # back from it, so it comes down in daylight near the pad
    "first_flight": MissionStart("tarn", "orbit", orbit_lead_deg=100.0),
}


def mission_designs() -> dict[str, RocketDesign]:
    """Fresh copies of the mission rockets (see the module docstring)."""
    cx = config.GRID_W // 2 - 1          # left column of a two-wide stack on the centreline
    left, right = cx - 1, cx + 2         # columns for side-mounted parts
    cold_soak = _build("Cold Soak", [
        ("leg", left, 0, True),
        ("leg", right, 0, False),
        ("engine_s", cx, 1),
        ("tank_s", cx, 2),
        ("canister", cx, 4),
        ("parachute", cx, 5),
    ])
    long_lantern = _build("Long Lantern", [
        ("engine", cx, 0),
        ("tank_l", cx, 2),
        ("tank_s", cx, 6),
        ("pod", cx, 8),
        ("parachute", cx, 10),
        ("escape_tower", cx, 11),
        ("booster", left, 1, True),
        ("booster", right, 1, False),
        ("fin", left - 1, 1, True),
        ("fin", right + 1, 1, False),
    ])
    red_dust_lander = _build("Red Dust Lander", [
        ("leg", left, 0, True),
        ("leg", right, 0, False),
        ("engine_s", cx, 1),
        ("tank_l", cx, 2),
        ("pod", cx, 6),
        ("parachute", cx, 8),
    ])
    first_flight = _build("First Flight", [
        ("leg", left, 0, True),
        ("leg", right, 0, False),
        ("engine_s", cx, 1),
        ("tank_s", cx, 2),
        ("fin", left, 2, True),
        ("fin", right, 2, False),
        ("pod", cx, 4),
        ("parachute", cx, 6),
    ])
    return {"cold_soak": cold_soak, "long_lantern": long_lantern, "red_dust_lander": red_dust_lander,
            "first_flight": first_flight}


def start_mission(world: World, mission_id: str) -> None:
    """Put the world's vessel at its mission start (pad or orbit) with its starting fuel.

    Like every place_* call this repacks the parachutes and forgets planned failures.
    """
    spec = MISSION_STARTS[mission_id]
    if spec.start == "orbit":
        home = world.system.home
        world.place_in_orbit(home.id, home.low_orbit_altitude,
                             angle=world.system.pad_angle - math.radians(spec.orbit_lead_deg))
    else:
        world.place_on_pad()
    if spec.fuel < 1.0:
        world.vessel.set_fuel_fraction(spec.fuel)


def mission_world(mission_id: str, seed: int = config.DEFAULT_SEED, time_of_day: str | None = None,
                  start_time: float | None = None) -> World:
    """A new World in the mission's system with its rocket at the start.

    `time_of_day` ("night", "dawn", "day", "afternoon") sets the clock with
    clock.start_time; `start_time` sets it directly (it wins if both are given).
    """
    spec = MISSION_STARTS[mission_id]
    system = generate_system(seed, system=spec.system)
    t0 = 0.0
    if start_time is not None:
        t0 = float(start_time)
    elif time_of_day is not None:
        t0 = clock.start_time(system, time_of_day)
    world = World(system, mission_designs()[mission_id], start_time=t0)
    start_mission(world, mission_id)
    return world


def fly_site_landing(world: World, burn_lead_deg: float, timeout: float = 300.0, chute: bool = True) -> bool:
    """Land on the pad's site from a low orbit the way a player is told to (tests and tools use it).

    Steering help on retrograde; coast until the pad is `burn_lead_deg` ahead;
    full throttle until the sideways speed is gone; then LandingAutopilot brakes
    straight down. With `chute` the parachute is armed at the start. True if it
    ends up standing. Steps the world itself at 1x.
    """
    v = world.vessel
    base = world.system.pad_angle
    v.sas_mode = "retrograde"
    if chute:
        world.deploy_parachutes()
    pilot: LandingAutopilot | None = None
    burning = False
    dt = config.PHYSICS_DT
    end = world.time + timeout
    while world.time < end and not (v.landed or v.destroyed):
        if pilot is not None:
            pilot.update(dt)
        elif burning:
            v.input_throttle = 1.0
            if v.horizontal_speed() < LANDING_HANDOVER_SPEED:
                v.input_throttle = 0.0
                pilot = LandingAutopilot(world)
                pilot.phase = "fall"
        elif math.degrees(orb_mod.wrap_angle(base - v.up_angle())) <= burn_lead_deg:
            burning = True
        world.simulate(dt)
    return v.landed and not v.destroyed
