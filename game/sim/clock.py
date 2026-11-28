"""The world clock: what time of day it is at the pad, and when to start a World for one.

Worlds do not spin (docs/PHYSICS.md), so the sun's height over the pad is set
by where the home world is on its rail around the star: the pad's "day" is the
home world's year (about 11.6 hours on Earth, 16 on Red Dust's Mars). A story
picks the time of day by starting its World at the right moment:

    t0 = clock.start_time(system, "dawn")
    world = World(system, design, start_time=t0)

Named times are the table config.SIM_TIME_OF_DAY: (sun elevation in degrees,
rising?). Pure functions; the home world must orbit the star directly (both
systems' homes do).
"""
from __future__ import annotations

import math

from game import config

from .bodies import TWO_PI, Body, SolarSystem

TIMES_OF_DAY = tuple(config.SIM_TIME_OF_DAY)


def _check(system: SolarSystem) -> Body:
    home = system.home
    if home.parent is not system.root or not home.orbit_period:
        raise ValueError("the world clock needs a home world on a rail around the star")
    return home


def sun_offset(system: SolarSystem, t: float, angle: float | None = None) -> float:
    """Signed angle (radians, -pi..pi) from straight up at the pad (or at `angle` on the home world) to the sun.

    Negative before noon (the sun still climbing), positive after it, for a
    home world going round counter-clockwise; the other way round for a clockwise one.
    """
    home = _check(system)
    up = system.pad_angle if angle is None else angle
    hx, hy = home.position_at(t)
    sx, sy = system.root.position_at(t)
    sun = math.atan2(sy - hy, sx - hx)
    return (sun - up + math.pi) % TWO_PI - math.pi


def sun_elevation(system: SolarSystem, t: float, angle: float | None = None) -> float:
    """Height of the sun above the pad's horizon, radians (negative at night)."""
    return math.pi / 2.0 - abs(sun_offset(system, t, angle))


def sun_rising(system: SolarSystem, t: float, angle: float | None = None) -> bool:
    """True from midnight to noon at the pad (the sun is climbing)."""
    home = _check(system)
    off = sun_offset(system, t, angle)
    return off < 0.0 if home.orbit_period > 0.0 else off > 0.0


def start_time_for(system: SolarSystem, elevation_deg: float, rising: bool = True, after: float = 0.0,
                   angle: float | None = None) -> float:
    """The first sim time at or after `after` when the sun stands at `elevation_deg` over the pad.

    `rising` picks the morning (True) or the evening (False) crossing.
    Elevations outside -90..90 are clamped.
    """
    home = _check(system)
    e = math.radians(max(-90.0, min(90.0, elevation_deg)))
    n = home.mean_motion
    turn = 1.0 if n > 0.0 else -1.0
    off = -(math.pi / 2.0 - e) * turn if rising else (math.pi / 2.0 - e) * turn
    up = system.pad_angle if angle is None else angle
    # the sun is seen along (home angle + pi); its offset from up is that minus `up`
    theta = up + off - math.pi
    t = ((theta - home.orbit_phase) / n) % abs(home.orbit_period)
    period = abs(home.orbit_period)
    if t < after:
        t += math.ceil((after - t) / period) * period
    return t


def start_time(system: SolarSystem, time_of_day: str, after: float = 0.0) -> float:
    """Start time for a named time of day ("night", "dawn", "day", "afternoon"; config.SIM_TIME_OF_DAY)."""
    try:
        elevation, rising = config.SIM_TIME_OF_DAY[time_of_day]
    except KeyError:
        raise ValueError(f"unknown time of day {time_of_day!r}; expected one of {TIMES_OF_DAY}") from None
    return start_time_for(system, elevation, rising, after)


def time_of_day(system: SolarSystem, t: float) -> str:
    """The named time of day closest to the sun's position at the pad at time t."""
    e = math.degrees(sun_elevation(system, t))
    rising = sun_rising(system, t)
    best, gap = TIMES_OF_DAY[0], math.inf
    for name, (elev, up) in config.SIM_TIME_OF_DAY.items():
        d = abs(elev - e) + (0.0 if up == rising else 30.0)
        if d < gap:
            best, gap = name, d
    return best


def day_length(system: SolarSystem) -> float:
    """Seconds from one noon at the pad to the next (the home world's year)."""
    return abs(_check(system).orbit_period)
