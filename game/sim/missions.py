"""Ready-made rockets for flights that are not built in the workshop, and how each one starts.

    mission_designs()                  {"cold_soak", "long_lantern", "red_dust_lander", "first_flight",
                                        "io_lander"}: fresh copies
    MISSION_STARTS[id]                 which system, pad or orbit (round which world), tank fill, where
    mission_world(id, seed, time_of_day=None, start_time=None) -> World     a World set up for it
    start_mission(world, id)           put an existing World's vessel back at that start
    site_start_time(system, body_id, angle, time_of_day)   a time of day at a place on any world
    fly_site_landing(world, burn_lead_deg, site_angle=None, burn_throttle=1.0)
                                       scripted pilot: from orbit down onto the pad, base or a site
    CREW_MASS_KG                       one person boarding (Vessel.set_cargo takes the total)
    IO_CAMP_ANGLE, IO_ORBIT_ALT_M, IO_FUEL   the Io story's camp, start orbit and tank fill

The ids are stable; the names on the designs are plain labels the content layer
may replace. The first four are flown end to end in tests/test_sim_missions.py:

    cold_soak         legs, Wick engine, short tank (10 % full), sample canister and
                      parachute on top; no pod (validate() says so: it never goes
                      through the workshop). Full throttle straight up with the
                      parachute armed: out of Earth's air (140 m), about 200 m up, back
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
    io_lander         the Io story's crew lander: legs, Wick engine, a girder, short
                      tank and pod; no parachute (Io is airless). 545 kg dry, the tank
                      12 % full (IO_FUEL, 86 kg): thrust to weight about 24 on Io. Its
                      start is a 40 m orbit of the Solar System's Io, a quarter of a lap
                      short of the camp (IO_CAMP_ANGLE), and Io starts awake. Flown
                      headless (not yet in the tests): a gentle burn (0.3 throttle) when
                      the camp is 7 degrees ahead, then the landing autopilot, lands on
                      the camp at 1.2 m/s 38 s after the start with 0.62 of the fill
                      left; with three crew it climbs back to orbit in 11.5 s with 0.41
                      left (0.12 at three quarters of the fill with 120 kg more aboard)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import clock
from . import orbit as orb_mod
from .autopilot import LandingAutopilot
from .bodies import Body, SolarSystem
from .design import RocketDesign, _build
from .system_gen import generate_system
from .world import World

CREW_MASS_KG = 80.0           # one person and their suit (three board the lander at the base)
LANDING_HANDOVER_SPEED = 1.5  # m/s of sideways speed left when fly_site_landing hands over to LandingAutopilot

# The Io story's survey camp (the "sol" system's Io: radius 150 m, gravity 1.0, airless). Io is not a home
# world, so it has no flattened pad: the camp stands on the broadest level ground of the default seed's
# terrain (config.DEFAULT_SEED, 7: within 2.5 degrees of level for 20 m either side, 2.2 m above the base
# radius). Another seed gives other hills (up to about 12 degrees, inside the legs' 20).
IO_CAMP_ANGLE = math.radians(186.0)
IO_ORBIT_ALT_M = 40.0         # the Io lander's start: a circular orbit this high (a lap is 110 s at 10.9 m/s;
                              # rails warp is allowed above 19 m, and Jupiter's pull never reaches inside Io's
                              # sphere of influence, 1070 m from its centre, so the orbit stays put)
IO_FUEL = 0.12                # the Io lander's tank fill (of 720 kg): the tank is far bigger than Io needs, so
                              # it is filled for the descent with room to hover, and for the climb with three
                              # crew and a margin a story can spend (the numbers are in the docstring above)
SHADOW_CLEAR_S = 900.0        # a start time for a moon's site keeps its planet's shadow at least this far off


@dataclass(frozen=True)
class MissionStart:
    """Where and how a mission rocket starts. Measured, not guessed: see tests/test_sim_missions.py."""

    system: str                       # a system_gen.SYSTEMS name
    start: str                        # "pad" (standing on the pad, engines off) | "orbit" (low circular orbit)
    fuel: float = 1.0                 # fraction every tank starts at (Vessel.set_fuel_fraction)
    orbit_lead_deg: float = 0.0       # orbit starts: this many degrees before the pad, going counter-clockwise
    burn_lead_deg: float = 0.0        # landing advice: kill the sideways speed when the pad is this far ahead
    body: str | None = None           # orbit starts: the world to go round (None: the home world)
    altitude: float | None = None     # orbit starts: metres above its base radius (None: its low_orbit_altitude)
    site_angle: float | None = None   # the world angle on `body` the leads count from, and where a time of day
                                      # is told (None: the pad; site_start_time)
    burn_throttle: float = 1.0        # landing advice: the throttle for that burn (fly_site_landing)
    awake: bool = False               # `body` starts awake: with config.HOOK_AWAKEN the Solar System's other
                                      # worlds start asleep (grey), and a story's stage is shown as it is


MISSION_STARTS: dict[str, MissionStart] = {
    "cold_soak": MissionStart("sol", "pad", fuel=0.10),   # 2026-11-28 playtest: was 0.15 (507 m, a 33 s coast)
    "long_lantern": MissionStart("sol", "pad"),
    "red_dust_lander": MissionStart("red_dust", "orbit", orbit_lead_deg=90.0, burn_lead_deg=10.0),
    # Round Before Tea: its climb is put on the pad (Start "pad"); the home flight raises this orbit and burns
    # back from it, so it comes down in daylight near the pad
    "first_flight": MissionStart("sol", "orbit", orbit_lead_deg=100.0),
    # The Io story: a crew lander round Io, a quarter of a lap short of the survey camp. Its tank is filled
    # only a little (the tank is far bigger than Io needs), so the climb back has a margin a choice can spend.
    # Thrust to weight is about 24 on Io: the burn that stops it is a gentle one (full power stops it in half
    # a second and the engine's wind-down sends it backwards, 25 m short of the camp)
    "io_lander": MissionStart("sol", "orbit", fuel=IO_FUEL, orbit_lead_deg=90.0, burn_lead_deg=7.0,
                              body="io", altitude=IO_ORBIT_ALT_M, site_angle=IO_CAMP_ANGLE, burn_throttle=0.3,
                              awake=True),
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
    io_lander = _build("Io Lander", [
        ("leg", left, 0, True),
        ("leg", right, 0, False),
        ("engine_s", cx, 1),
        ("girder", cx, 2),
        ("tank_s", cx, 3),
        ("pod", cx, 5),
    ])
    return {"cold_soak": cold_soak, "long_lantern": long_lantern, "red_dust_lander": red_dust_lander,
            "first_flight": first_flight, "io_lander": io_lander}


def start_mission(world: World, mission_id: str) -> None:
    """Put the world's vessel at its mission start (pad or orbit) with its starting fuel.

    Like every place_* call this repacks the parachutes and forgets planned failures.
    """
    spec = MISSION_STARTS[mission_id]
    if spec.start == "orbit":
        body = world.system.get(spec.body) if spec.body is not None else world.system.home
        altitude = spec.altitude if spec.altitude is not None else body.low_orbit_altitude
        ref = spec.site_angle if spec.site_angle is not None else world.system.pad_angle
        world.place_in_orbit(body.id, altitude, angle=ref - math.radians(spec.orbit_lead_deg))
    else:
        world.place_on_pad()
    if spec.fuel < 1.0:
        world.vessel.set_fuel_fraction(spec.fuel)


def mission_world(mission_id: str, seed: int = config.DEFAULT_SEED, time_of_day: str | None = None,
                  start_time: float | None = None) -> World:
    """A new World in the mission's system with its rocket at the start.

    `time_of_day` ("night", "dawn", "day", "afternoon") sets the clock with
    clock.start_time (the pad's), or with site_start_time for a mission that
    starts round another world (MissionStart.body: told at its site_angle);
    `start_time` sets it directly (it wins if both are given).
    """
    spec = MISSION_STARTS[mission_id]
    system = generate_system(seed, system=spec.system)
    t0 = 0.0
    if start_time is not None:
        t0 = float(start_time)
    elif time_of_day is not None and spec.body is not None:
        angle = spec.site_angle if spec.site_angle is not None else system.pad_angle
        t0 = site_start_time(system, spec.body, angle, time_of_day)
    elif time_of_day is not None:
        t0 = clock.start_time(system, time_of_day)
    if spec.awake and spec.body is not None:
        system.get(spec.body).visual.awaken = 1.0
    world = World(system, mission_designs()[mission_id], start_time=t0)
    start_mission(world, mission_id)
    return world


def _shadowed_within(body: Body, t: float, seconds: float) -> bool:
    """Will a moon be in its planet's shadow at some point in the next `seconds` (sampled every 10 s)?"""
    planet = body.parent
    for k in range(int(seconds // 10.0) + 1):
        s = t + 10.0 * k
        px, py = planet.position_at(s)                    # the star is at the origin: the shadow points along this
        mx, my = body.local_position_at(s)
        d = math.hypot(px, py)
        along = (mx * px + my * py) / d
        if along > 0.0 and abs(mx * py - my * px) / d < planet.radius + body.radius:
            return True
    return False


def site_start_time(system: SolarSystem, body_id: str, angle: float, time_of_day: str, after: float = 0.0) -> float:
    """A start time for a named time of day at a world angle on any world (clock.start_time is the pad's).

    Worlds do not spin, so the sun's height over a place is set by where its
    planet (the world itself, or the planet a moon goes round) is on its rail
    round the star: the same sum as clock.start_time_for, with that planet in
    the home world's place. A moon's own lap is far shorter: the time moves to
    the nearest moment (within half a lap) when the planet's shadow is at least
    SHADOW_CLEAR_S away, so a flight or a scene does not open in an eclipse.
    That moves the sun a little: about a degree at Io.
    """
    elevation, rising = config.SIM_TIME_OF_DAY[time_of_day]
    body = system.get(body_id)
    top = body
    while top.parent is not None and top.parent is not system.root:
        top = top.parent
    e = math.radians(max(-90.0, min(90.0, elevation)))
    n = top.mean_motion
    if n == 0.0:
        return after                                       # the star itself: no days there
    turn = 1.0 if n > 0.0 else -1.0
    off = -(math.pi / 2.0 - e) * turn if rising else (math.pi / 2.0 - e) * turn
    period = abs(top.orbit_period)
    t = ((angle + off - math.pi - top.orbit_phase) / n) % period
    if t < after:
        t += math.ceil((after - t) / period) * period
    if top is body or not _shadowed_within(body, t, SHADOW_CLEAR_S):
        return t
    lap = abs(body.orbit_period)
    for k in range(1, int(lap / 20.0) + 1):               # 10 s steps, nearest first, either way
        for shift in (10.0 * k, -10.0 * k):
            if t + shift >= after and not _shadowed_within(body, t + shift, SHADOW_CLEAR_S):
                return t + shift
    return t


def fly_site_landing(world: World, burn_lead_deg: float, timeout: float = 300.0, chute: bool = True,
                     site_angle: float | None = None, burn_throttle: float = 1.0) -> bool:
    """Land on the pad's site from a low orbit the way a player is told to (tests and tools use it).

    Steering help on retrograde; coast until the pad (or `site_angle`, on the
    world the rocket goes round) is `burn_lead_deg` ahead; full throttle (or
    `burn_throttle`: on a small moon full power stops the rocket in half a
    second and the engine's wind-down sends it backwards) until the sideways
    speed is gone; then LandingAutopilot brakes straight down. With `chute`
    the parachute is armed at the start. True if it ends up standing. Steps
    the world itself at 1x.
    """
    v = world.vessel
    base = world.system.pad_angle if site_angle is None else site_angle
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
            v.input_throttle = burn_throttle
            if v.horizontal_speed() < LANDING_HANDOVER_SPEED:
                v.input_throttle = 0.0
                pilot = LandingAutopilot(world)
                pilot.phase = "fall"
        elif math.degrees(orb_mod.wrap_angle(base - v.up_angle())) <= burn_lead_deg:
            burning = True
        world.simulate(dt)
    return v.landed and not v.destroyed
