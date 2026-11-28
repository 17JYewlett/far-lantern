"""Celestial bodies on fixed circular rails, and the tree that holds them.

Bodies never integrate: their position is a closed-form function of time, so
time warp cannot make a moon drift. A vessel's state is stored relative to the
body whose sphere of influence it is in (see docs/PHYSICS.md).

Pure: imports only the standard library, numpy, game.config and game.visuals.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from game import config
from game.visuals import BodyVisual

TWO_PI = 2.0 * math.pi


def _flat_terrain() -> np.ndarray:
    return np.zeros(config.TERRAIN_SAMPLES, dtype=np.float32)


@dataclass(eq=False)
class Body:
    """One star, planet or moon.

    `terrain` is the single source of truth for the surface shape: collision
    and drawing both read it. If you edit it in place (crater digging), call
    `refresh_terrain()` afterwards so the fast lookup cache is rebuilt.
    """

    id: str
    name: str
    radius: float
    mu: float
    parent: "Body | None" = None
    orbit_radius: float = 0.0
    orbit_period: float = 0.0          # > 0 is counter-clockwise, 0 means "does not move" (the root)
    orbit_phase: float = 0.0           # angle at t = 0
    soi_radius: float = math.inf       # math.inf for the root
    atmosphere_height: float = 0.0
    atmosphere_density0: float = 0.0
    atmosphere_scale_height: float = 1.0
    terrain: np.ndarray = field(default_factory=_flat_terrain)
    visual: BodyVisual = field(default_factory=BodyVisual)
    children: list["Body"] = field(default_factory=list)
    is_star: bool = False
    # --- extras (not part of the frozen interface) ---------------------------
    landable: bool = True              # False: touching the surface is a crash (gas giant, star)
    terrain_max: float = 0.0           # highest terrain sample, metres above the base radius
    terrain_min: float = 0.0

    def __post_init__(self) -> None:
        self._heights: list[float] = []
        self._n = 0
        self._atmo_floor = 0.0
        self._atmo_norm = 1.0
        self.refresh_terrain()
        self.refresh_atmosphere()

    # ------------------------------------------------------------------ rails
    @property
    def mean_motion(self) -> float:
        """Angular rate of this body around its parent, rad/s (signed)."""
        return TWO_PI / self.orbit_period if self.orbit_period else 0.0

    def local_position_at(self, t: float) -> tuple[float, float]:
        """Position relative to the parent's centre."""
        if self.parent is None:
            return (0.0, 0.0)
        th = self.orbit_phase + self.mean_motion * t
        return (self.orbit_radius * math.cos(th), self.orbit_radius * math.sin(th))

    def local_velocity_at(self, t: float) -> tuple[float, float]:
        """Velocity relative to the parent's centre."""
        if self.parent is None:
            return (0.0, 0.0)
        n = self.mean_motion
        th = self.orbit_phase + n * t
        s = self.orbit_radius * n
        return (-s * math.sin(th), s * math.cos(th))

    def position_at(self, t: float) -> tuple[float, float]:
        """Absolute position (the root star sits at the origin)."""
        x = y = 0.0
        b: Body | None = self
        while b is not None and b.parent is not None:
            px, py = b.local_position_at(t)
            x += px
            y += py
            b = b.parent
        return (x, y)

    def velocity_at(self, t: float) -> tuple[float, float]:
        """Absolute velocity."""
        x = y = 0.0
        b: Body | None = self
        while b is not None and b.parent is not None:
            px, py = b.local_velocity_at(t)
            x += px
            y += py
            b = b.parent
        return (x, y)

    # ---------------------------------------------------------------- terrain
    def refresh_terrain(self) -> None:
        """Rebuild the fast lookup cache after `terrain` has been edited."""
        arr = np.asarray(self.terrain, dtype=np.float32)
        self.terrain = arr
        self._heights = [float(h) for h in arr.tolist()]
        self._n = len(self._heights)
        self.terrain_max = max(self._heights) if self._heights else 0.0
        self.terrain_min = min(self._heights) if self._heights else 0.0
        self._interp_x = np.linspace(0.0, TWO_PI, self._n + 1)
        self._interp_h = np.append(arr.astype(np.float64), float(arr[0]) if self._n else 0.0)

    def terrain_heights(self, angles: np.ndarray) -> np.ndarray:
        """Vectorised `terrain_height` for an array of world angles."""
        return np.interp(np.mod(angles, TWO_PI), self._interp_x, self._interp_h)

    def terrain_height(self, angle: float) -> float:
        """Terrain height in metres above the base radius at a world angle."""
        n = self._n
        u = (angle % TWO_PI) * (n / TWO_PI)
        i = int(u)
        if i >= n:          # angle % TWO_PI can round up to exactly TWO_PI
            i = n - 1
        f = u - i
        hs = self._heights
        h0 = hs[i]
        return h0 + (hs[i + 1 - n] - h0) * f

    def terrain_sample(self, angle: float) -> tuple[float, float]:
        """(height, d height / d angle) at a world angle. Used by the contact solver."""
        n = self._n
        u = (angle % TWO_PI) * (n / TWO_PI)
        i = int(u)
        if i >= n:
            i = n - 1
        f = u - i
        hs = self._heights
        h0 = hs[i]
        dh = hs[i + 1 - n] - h0
        return (h0 + dh * f, dh * (n / TWO_PI))

    def surface_radius(self, angle: float) -> float:
        """Distance from the body centre to the ground at a world angle."""
        return self.radius + self.terrain_height(angle)

    def surface_normal(self, angle: float) -> tuple[float, float]:
        """Unit outward normal of the ground at a world angle."""
        h, dh = self.terrain_sample(angle)
        r = self.radius + h
        c, s = math.cos(angle), math.sin(angle)
        k = dh / r if r > 0.0 else 0.0
        nx = c + k * s           # radial - k * tangent, tangent = (-s, c)
        ny = s - k * c
        inv = 1.0 / math.hypot(nx, ny)
        return (nx * inv, ny * inv)

    # ------------------------------------------------------------- atmosphere
    def refresh_atmosphere(self) -> None:
        """Recompute cached atmosphere constants after changing the atmosphere fields."""
        top = self.atmosphere_height
        scale = max(self.atmosphere_scale_height, 1e-6)
        if top > 0.0 and self.atmosphere_density0 > 0.0:
            self._atmo_floor = math.exp(-top / scale)
            self._atmo_norm = self.atmosphere_density0 / (1.0 - self._atmo_floor)
        else:
            self._atmo_floor = 0.0
            self._atmo_norm = 0.0

    def air_density(self, altitude: float) -> float:
        """Air density in kg/m^3 at an altitude above the base radius.

        An exponential that is shifted so it reaches exactly zero at
        `atmosphere_height` (no step at the edge of the atmosphere).
        """
        if self._atmo_norm == 0.0 or altitude >= self.atmosphere_height:
            return 0.0
        if altitude < -100.0:
            altitude = -100.0
        return self._atmo_norm * (math.exp(-altitude / self.atmosphere_scale_height) - self._atmo_floor)

    # ----------------------------------------------------------------- derived
    @property
    def surface_gravity(self) -> float:
        return self.mu / (self.radius * self.radius)

    def circular_speed(self, altitude: float) -> float:
        """Speed of a circular orbit at an altitude above the base radius."""
        return math.sqrt(self.mu / (self.radius + altitude))

    def circular_period(self, altitude: float) -> float:
        r = self.radius + altitude
        return TWO_PI * math.sqrt(r * r * r / self.mu)

    def escape_speed(self, altitude: float = 0.0) -> float:
        return math.sqrt(2.0 * self.mu / (self.radius + altitude))

    @property
    def orbit_speed(self) -> float:
        """Speed of this body along its own rail."""
        return abs(self.orbit_radius * self.mean_motion)

    @property
    def low_orbit_altitude(self) -> float:
        """A sensible parking-orbit altitude: clear of the air and of the hills."""
        return max(self.atmosphere_height * 1.4, self.terrain_max + 30.0, self.radius * 0.12)

    def __repr__(self) -> str:  # keeps test failures readable
        return f"Body({self.id!r}, radius={self.radius:g}, mu={self.mu:g})"


@dataclass(eq=False)
class SolarSystem:
    """The whole tree. `bodies` lists parents before children."""

    seed: int
    bodies: list[Body]
    root: Body
    home: Body
    pad_angle: float = math.pi / 2.0   # world angle of the launch pad on `home`
    # --- extras (not part of the frozen interface) ---------------------------
    name: str = "sol"                  # which table in system_gen.SYSTEMS built it
    sites: dict[str, tuple[str, float]] = field(default_factory=dict)   # name -> (body id, world angle)
    aliases: dict[str, str] = field(default_factory=dict)   # old body id -> id (system_gen.LEGACY_IDS)

    def __post_init__(self) -> None:
        self._by_id = {b.id: b for b in self.bodies}

    def get(self, body_id: str) -> Body:
        """The body with this id; an old id in `aliases` ("nib") finds the body it became. KeyError if neither."""
        body = self._by_id.get(body_id)
        if body is None:
            body = self._by_id[self.aliases.get(body_id, body_id)]
        return body

    def site(self, name: str) -> tuple[Body, float]:
        """A named place on a surface ("pad" always exists): (body, world angle)."""
        if name == "pad" and name not in self.sites:
            return (self.home, self.pad_angle)
        body_id, angle = self.sites[name]
        return (self.get(body_id), angle)

    @property
    def extent(self) -> float:
        """Radius that comfortably contains every orbit (used to clip escape paths around the star)."""
        far = 0.0
        for b in self.bodies:
            if b.parent is self.root:
                far = max(far, b.orbit_radius + (b.soi_radius if math.isfinite(b.soi_radius) else 0.0))
        return max(far, self.root.radius * 10.0)
