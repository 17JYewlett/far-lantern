"""The solar systems, as data tables plus a seeded terrain generator.

There are two named systems (`SYSTEMS`):

    "sol"        the default: a pocket-sized Solar System. The Sun, Mercury, Earth (home)
                 and the Moon, Mars, and Jupiter with Io and Europa
    "red_dust"   a sun, a toy Mars (home: red desert, thin air), Phobos, Deimos and a distant Earth

`generate_system(seed, system="sol")` builds one. To add or retune a world,
edit its table (`SYSTEM` for the Solar System, `RED_DUST` for Red Dust's).
Everything else (mu, orbital period, sphere of influence, speeds) is derived
by formula in `generate_system`, so a table cannot get out of step with the
physics. `tools/sim_report.py` prints the derived numbers.

Scale: tiny storybook planets. Earth is about 1 km in radius, so a whole world
fits on screen and low orbit takes about a minute and a half. The worlds keep
their real order and rough sizes, not their real distances. Red Dust's Mars is
bigger than this one on purpose (its landing and climb are each about a minute;
its numbers are in RED_DUST).

The worlds were renamed from invented ones on 2026-11-28 (the playtest asked for
the real Solar System). `LEGACY_IDS` maps the old ids to the new, so a save or a
caller that still says "tarn" or "nib" finds Earth or the Moon
(`SolarSystem.get`, `generate_system`).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import numpy as np

from game import config
from game.visuals import make_visual

from . import orbit
from .bodies import TWO_PI, Body, SolarSystem


@dataclass(frozen=True)
class BodySpec:
    """One row of the system table. Distances in metres, angles in degrees."""

    id: str
    name: str
    kind: str                    # a game.visuals.VISUAL_KINDS entry
    parent: str | None
    radius: float
    gravity: float               # surface gravity, m/s^2 (mu = gravity * radius^2)
    orbit_radius: float = 0.0
    phase_deg: float = 0.0       # where it is on its orbit at t = 0
    atmo_height: float = 0.0     # top of the atmosphere above the base radius
    atmo_density: float = 0.0    # kg/m^3 at altitude 0 (0 = no drag)
    atmo_scale: float = 1.0      # scale height
    terrain: str = "none"        # "hills" | "craters" | "ridges" | "none"
    terrain_amp: float = 0.0     # heights stay within roughly +/- this many metres
    landable: bool = True
    home: bool = False
    clockwise: bool = False


# --------------------------------------------------------------------------
# THE SYSTEM TABLE: a pocket-sized Solar System (parents before children)
# --------------------------------------------------------------------------
# A body's terrain and look are seeded by its row number (and its look by its kind),
# so Earth (row 2) and the Moon (row 3) keep the ground and the looks the story and
# goal timings were measured on. Mars sits where it can be reached with a single
# burn from a low orbit of Earth (about 8 hours on the clock, half a minute at the
# top warp), clear of Jupiter's sphere of influence. Its first transfer window
# opens about 20 minutes (on the clock) into a new flight: a flight scene starts its
# World at t = 0 (R keeps the clock running, and the next window is a day later;
# time warp works on the pad, and a goal's clock starts at liftoff). Measured in
# tests/test_sim_interplanetary.py.
MARS_PHASE_DEG = 300.0       # where Mars is at t = 0: sets when the first transfer window opens

SYSTEM: tuple[BodySpec, ...] = (
    BodySpec("sol", "the Sun", "star", None, radius=6000.0, gravity=40.0,
             atmo_height=2500.0, landable=False),                       # mu = 1.44e9; the "atmosphere" is the corona
    BodySpec("mercury", "Mercury", "lava", "sol", radius=400.0, gravity=3.6,
             orbit_radius=180_000.0, phase_deg=20.0,
             terrain="craters", terrain_amp=8.0),                        # scorched and airless
    BodySpec("earth", "Earth", "terra", "sol", radius=1000.0, gravity=9.0,
             orbit_radius=400_000.0, phase_deg=245.0,
             atmo_height=140.0, atmo_density=1.2, atmo_scale=28.0,
             terrain="hills", terrain_amp=10.0, home=True),              # mu = 9.0e6
    BodySpec("moon", "the Moon", "moon", "earth", radius=260.0, gravity=1.8,
             orbit_radius=14_000.0, phase_deg=55.0,
             terrain="craters", terrain_amp=8.0),
    BodySpec("mars", "Mars", "mars", "sol", radius=540.0, gravity=3.4,
             orbit_radius=610_000.0, phase_deg=MARS_PHASE_DEG,
             atmo_height=60.0, atmo_density=0.12, atmo_scale=18.0,
             terrain="craters", terrain_amp=10.0),                       # mu = 9.9e5; a tenth of Earth's air
    BodySpec("jupiter", "Jupiter", "jupiter", "sol", radius=4000.0, gravity=12.0,
             orbit_radius=1_400_000.0, phase_deg=310.0,
             atmo_height=600.0, atmo_density=3.0, atmo_scale=130.0,
             landable=False),
    BodySpec("io", "Io", "desert", "jupiter", radius=150.0, gravity=1.0,
             orbit_radius=40_000.0, phase_deg=100.0,
             terrain="hills", terrain_amp=6.0),                          # sulphur plains, airless
    BodySpec("europa", "Europa", "ice", "jupiter", radius=170.0, gravity=1.2,
             orbit_radius=64_000.0, phase_deg=220.0,
             terrain="ridges", terrain_amp=5.0),                         # cracked ice, airless
)

# The ids the worlds had before they took real names, and the system's old name. Corra,
# the old home world's second moon, has no successor: what a save says about it is dropped.
LEGACY_IDS: dict[str, str] = {
    "auren": "sol", "kiln": "mercury", "tarn": "earth", "nib": "moon",
    "gloam": "jupiter", "mote": "io",
}
LEGACY_SYSTEMS: dict[str, str] = {"tarn": "sol"}

# Launch pad on the home world.
PAD_ANGLE = math.pi / 2.0     # world angle (top of the planet)
PAD_HEIGHT = 3.0              # metres above the base radius: a low plateau
PAD_FLAT_M = 28.0             # half-width of the perfectly flat part, along the ground
PAD_BLEND_M = 70.0            # distance over which the pad blends into the hills

# --------------------------------------------------------------------------
# THE RED DUST TABLE: a toy Mars and its neighbours (parents before children)
# --------------------------------------------------------------------------
# Mars is sized so that, with the Red Dust Lander, a landing from low orbit and
# the climb back each take about a minute (measured in tests/test_sim_missions.py).
# The air is a tenth as dense as Earth's at the ground and thins out much lower
# down, so a parachute only takes the edge off and the engine does the rest.
RED_DUST: tuple[BodySpec, ...] = (
    BodySpec("sol", "the Sun", "star", None, radius=6000.0, gravity=40.0,
             atmo_height=2500.0, landable=False),
    BodySpec("earth", "Earth", "terra", "sol", radius=1000.0, gravity=9.0,
             orbit_radius=330_000.0, phase_deg=150.0,
             atmo_height=140.0, atmo_density=1.2, atmo_scale=28.0,
             terrain="hills", terrain_amp=10.0),
    BodySpec("mars", "Mars", "mars", "sol", radius=1200.0, gravity=3.0,
             orbit_radius=500_000.0, phase_deg=200.0,
             atmo_height=90.0, atmo_density=0.12, atmo_scale=22.0,
             terrain="craters", terrain_amp=12.0, home=True),               # mu = 4.32e6
    BodySpec("phobos", "Phobos", "moon", "mars", radius=40.0, gravity=0.3,
             orbit_radius=3_400.0, phase_deg=40.0,
             terrain="craters", terrain_amp=4.0),
    BodySpec("deimos", "Deimos", "moon", "mars", radius=25.0, gravity=0.2,
             orbit_radius=8_400.0, phase_deg=230.0,
             terrain="craters", terrain_amp=3.0),
)
MARS_BASE_ANGLE = math.pi / 2.0   # the base on Mars is that system's "pad": the lander lands and launches there
MARS_BASE_HEIGHT = 2.0


@dataclass(frozen=True)
class SystemDef:
    """One named system: its table, where its pad is, and its named sites."""

    name: str
    bodies: tuple[BodySpec, ...]
    pad_angle: float                       # world angle of the flat launch site on the home world
    pad_height: float                      # metres above the base radius
    sites: tuple[tuple[str, str, float], ...]   # (site name, body id, world angle); "pad" is always added
    dormant: bool                          # with config.HOOK_AWAKEN, non-home worlds start asleep
    aliases: tuple[tuple[str, str], ...] = ()   # (old id, id): old body ids SolarSystem.get still answers to


SYSTEMS: dict[str, SystemDef] = {
    "sol": SystemDef("sol", SYSTEM, PAD_ANGLE, PAD_HEIGHT, (), dormant=True,
                     aliases=tuple(LEGACY_IDS.items())),
    "red_dust": SystemDef("red_dust", RED_DUST, MARS_BASE_ANGLE, MARS_BASE_HEIGHT,
                          (("base", "mars", MARS_BASE_ANGLE),), dormant=False),
}

# How dormant a world looks before the content layer wakes it (BodyVisual.awaken).
DORMANT_AWAKEN = 0.15


# ------------------------------------------------------------------- terrain
def _smoothstep(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _hills(rng: random.Random, n: int, amp: float, waves: tuple[int, ...] = (2, 3, 5, 8, 13, 21, 34)) -> np.ndarray:
    """Rolling hills: a few sine octaves with integer wave numbers (so the ring wraps)."""
    th = np.arange(n) * (TWO_PI / n)
    h = np.zeros(n)
    for k in waves:
        k2 = k + rng.randint(0, 1)
        h += (1.0 / k2 ** 0.85) * np.sin(k2 * th + rng.uniform(0.0, TWO_PI))
    peak = float(np.abs(h).max())
    return h * (amp / peak) if peak > 0.0 else h


def _craters(rng: random.Random, n: int, amp: float, radius: float, count: int) -> np.ndarray:
    """A few crater bowls with raised rims on a gently uneven plain."""
    th = np.arange(n) * (TWO_PI / n)
    h = _hills(rng, n, amp * 0.22, waves=(2, 3, 5, 9))
    circumference = TWO_PI * radius
    for _ in range(count):
        centre = rng.uniform(0.0, TWO_PI)
        half_w = rng.uniform(0.018, 0.055) * circumference      # crater radius along the ground, metres
        depth = min(amp * 0.7, 0.085 * half_w) * rng.uniform(0.7, 1.0)
        rim = depth * 0.28
        d = np.abs((th - centre + math.pi) % TWO_PI - math.pi) * radius / half_w   # 0 at centre, 1 at rim
        bowl = np.where(d < 1.0, -depth * (1.0 - d * d), 0.0)
        lip = rim * np.exp(-((d - 1.0) / 0.32) ** 2)
        h += bowl + lip
    peak = float(np.abs(h).max())
    if peak > amp:
        h *= amp / peak
    return h


def _ridges(rng: random.Random, n: int, amp: float, radius: float) -> np.ndarray:
    """Soft pressure ridges (folded sines) plus a couple of shallow dimples: an ice moon."""
    th = np.arange(n) * (TWO_PI / n)
    h = np.zeros(n)
    for k in (3, 5, 8, 12):
        k2 = k + rng.randint(0, 1)
        h += (1.0 / k2 ** 0.7) * (1.0 - 2.0 * np.abs(np.sin(0.5 * k2 * th + rng.uniform(0.0, TWO_PI))))
    h -= h.mean()
    peak = float(np.abs(h).max())
    h *= (amp * 0.75 / peak) if peak > 0.0 else 1.0
    h += _craters(rng, n, amp * 0.5, radius, 2) * 0.6
    peak = float(np.abs(h).max())
    if peak > amp:
        h *= amp / peak
    return h


def _flatten_pad(h: np.ndarray, radius: float, angle: float, height: float, flat_m: float, blend_m: float) -> np.ndarray:
    """Blend the heights toward `height` around `angle` so there is a level launch pad."""
    n = len(h)
    th = np.arange(n) * (TWO_PI / n)
    along = np.abs((th - angle + math.pi) % TWO_PI - math.pi) * radius     # metres from the pad centre
    k = _smoothstep((along - flat_m) / blend_m)                            # 0 on the pad, 1 far away
    return height + (h - height) * k


def make_terrain(spec: BodySpec, seed: int, pad_angle: float = PAD_ANGLE, pad_height: float = PAD_HEIGHT) -> np.ndarray:
    """Deterministic heightmap for one body: float32[config.TERRAIN_SAMPLES], wrapping.

    The home world gets a flat pad at `pad_angle`."""
    n = config.TERRAIN_SAMPLES
    rng = random.Random(seed * 7919 + 13)
    if spec.terrain == "hills":
        h = _hills(rng, n, spec.terrain_amp)
    elif spec.terrain == "craters":
        h = _craters(rng, n, spec.terrain_amp, spec.radius, count=rng.randint(4, 6))
    elif spec.terrain == "ridges":
        h = _ridges(rng, n, spec.terrain_amp, spec.radius)
    else:
        h = np.zeros(n)
    if spec.home:
        h = _flatten_pad(h, spec.radius, pad_angle, pad_height, PAD_FLAT_M, PAD_BLEND_M)
    return h.astype(np.float32)


# -------------------------------------------------------------------- system
def generate_system(seed: int = config.DEFAULT_SEED, system: str = "sol") -> SolarSystem:
    """Build a named system from its table (`SYSTEMS`). The same seed always gives the same worlds.

    An old system name (`LEGACY_SYSTEMS`: "tarn") builds the system it became."""
    try:
        sysdef = SYSTEMS[LEGACY_SYSTEMS.get(system, system)]
    except KeyError:
        raise ValueError(f"unknown system {system!r}; expected one of {sorted(SYSTEMS)}") from None
    by_id: dict[str, Body] = {}
    bodies: list[Body] = []
    root: Body | None = None
    home: Body | None = None
    for index, spec in enumerate(sysdef.bodies):
        body_seed = seed * 1000 + index
        parent = by_id[spec.parent] if spec.parent else None
        mu = spec.gravity * spec.radius * spec.radius
        if parent is not None:
            period = orbit.circular_period(parent.mu, spec.orbit_radius)
            if spec.clockwise:
                period = -period
            soi = orbit.soi_radius(spec.orbit_radius, mu, parent.mu)
        else:
            period = 0.0
            soi = math.inf
        visual = make_visual(spec.kind, body_seed, spec.atmo_height)
        is_star = spec.kind == "star"
        if config.HOOK_AWAKEN and sysdef.dormant and not spec.home and not is_star:
            visual.awaken = DORMANT_AWAKEN
        body = Body(
            id=spec.id, name=spec.name, radius=spec.radius, mu=mu, parent=parent,
            orbit_radius=spec.orbit_radius, orbit_period=period,
            orbit_phase=math.radians(spec.phase_deg), soi_radius=soi,
            atmosphere_height=spec.atmo_height, atmosphere_density0=spec.atmo_density,
            atmosphere_scale_height=spec.atmo_scale,
            terrain=make_terrain(spec, body_seed, sysdef.pad_angle, sysdef.pad_height), visual=visual,
            is_star=is_star, landable=spec.landable,
        )
        if parent is not None:
            parent.children.append(body)
        else:
            root = body
        if spec.home:
            home = body
        by_id[spec.id] = body
        bodies.append(body)
    if root is None or home is None:
        raise ValueError(f"system {system!r} needs one body with no parent and one with home=True")
    sites = {"pad": (home.id, sysdef.pad_angle)}
    sites.update({name: (body_id, angle) for name, body_id, angle in sysdef.sites})
    return SolarSystem(seed=seed, bodies=bodies, root=root, home=home, pad_angle=sysdef.pad_angle,
                       name=sysdef.name, sites=sites, aliases=dict(sysdef.aliases))
