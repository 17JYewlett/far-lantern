"""CPU particle system: numpy structure-of-arrays, no GL in this file.

A ParticleSystem lives in whatever reference frame the caller chooses (the
flight scene uses "metres relative to the body the vessel is orbiting") and is
drawn with `Renderer.draw_particles(particles, origin=frame_origin)`. Call
`shift()` when that frame changes, e.g. on a sphere-of-influence change.

Colours are linear RGB(A) floats. Values above 1 are HDR and bloom. Additive
particles (fire, sparks, light) add light; alpha-blended ones (smoke, dust)
cover what is behind them.

The effect recipes (`emit_exhaust`, the BURSTS table) are data: tune the
numbers here or in game/config.py, there is no logic to rewrite.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from game import config

SHAPE_DISC = 0      # bright heart, soft tail (fire, sparks, motes)
SHAPE_RING = 1      # thin expanding ring (shockwave, awaken ripple)
SHAPE_PUFF = 2      # flat soft blob (smoke, dust)

# ---------------------------------------------------------------------------
# Burst recipes. Each layer of a burst is emitted once.
#   n        particles (multiplied by sqrt(scale))
#   speed    (min, max) m/s        life  (min, max) s
#   size     (start_min, start_max, end multiplier)   in metres, multiplied by scale
#   c0, c1   RGBA at birth and death (alpha fades between them)
#   pattern  "radial" all directions | "fan" along the ground both ways (needs up) |
#            "ring" born on a ring and drifting outward | "up" a fountain along up
#   lift     extra speed along `up` (m/s)
#   radius   birth radius (m, multiplied by scale)
#   streak   seconds of motion blur along the particle's own velocity (sparks)
# ---------------------------------------------------------------------------
BURSTS: dict[str, list[dict[str, Any]]] = {
    # A warm, round "poof" rather than a gritty fireball: failure is gentle here.
    "explosion": [
        dict(n=1, speed=(0, 0), life=(0.25, 0.25), size=(3.0, 3.0, 3.6), c0=(9.0, 7.0, 4.4, 1.0), c1=(3.0, 1.2, 0.3, 0.0)),
        dict(n=1, speed=(0, 0), life=(0.60, 0.60), size=(1.5, 1.5, 13.0), c0=(3.0, 2.2, 1.3, 0.9), c1=(1.4, 0.6, 0.2, 0.0),
             shape=SHAPE_RING),
        dict(n=30, speed=(2.0, 14.0), life=(0.50, 1.20), size=(1.0, 2.0, 2.0), c0=(2.7, 1.25, 0.34, 0.90),
             c1=(1.4, 0.22, 0.04, 0.0), drag=3.2, radius=0.7, additive=0.55),
        dict(n=14, speed=(1.0, 6.0), life=(1.4, 2.8), size=(1.2, 2.2, 2.6), c0=(0.60, 0.55, 0.60, 0.50),
             c1=(0.50, 0.48, 0.56, 0.0), drag=2.2, additive=False, shape=SHAPE_PUFF, gravity=-0.12, radius=0.9, fade_in=0.15),
        dict(n=44, speed=(7.0, 30.0), life=(0.6, 1.5), size=(0.14, 0.26, 0.3), c0=(6.0, 3.6, 1.2, 1.0),
             c1=(3.0, 0.7, 0.1, 0.0), drag=0.9, gravity=1.0, streak=0.035),
        # a scatter of pastel motes: the "a little funny" part
        dict(n=20, speed=(3.0, 13.0), life=(1.2, 2.4), size=(0.22, 0.40, 0.5), palette="pastel", drag=1.6, gravity=0.25),
    ],
    "dust": [
        dict(n=20, speed=(2.0, 9.0), life=(0.8, 1.9), size=(0.5, 1.1, 2.6), c0=(0.56, 0.47, 0.36, 0.50),
             c1=(0.50, 0.44, 0.38, 0.0), drag=2.6, additive=False, shape=SHAPE_PUFF, pattern="fan", lift=1.2, fade_in=0.1),
    ],
    "sparks": [
        dict(n=26, speed=(5.0, 22.0), life=(0.4, 1.1), size=(0.12, 0.22, 0.3), c0=(6.0, 3.8, 1.3, 1.0),
             c1=(3.0, 0.6, 0.1, 0.0), drag=1.0, gravity=1.0, streak=0.035),
        dict(n=1, speed=(0, 0), life=(0.12, 0.12), size=(0.9, 0.9, 2.0), c0=(6.0, 4.4, 2.6, 0.9), c1=(2.0, 0.8, 0.2, 0.0)),
    ],
    "puff": [
        dict(n=10, speed=(1.0, 5.0), life=(0.5, 1.2), size=(0.35, 0.7, 2.4), c0=(0.92, 0.92, 0.96, 0.45),
             c1=(0.85, 0.86, 0.92, 0.0), drag=3.0, additive=False, shape=SHAPE_PUFF),
        dict(n=6, speed=(2.0, 8.0), life=(0.3, 0.7), size=(0.10, 0.18, 0.4), c0=(3.4, 3.1, 2.8, 0.9),
             c1=(1.6, 1.4, 1.2, 0.0), drag=1.5),
    ],
    # The hook: a world waking up. A soft ripple, a warm bloom of light and a
    # ring of motes that drift outward and rise.
    "awaken": [
        dict(n=1, speed=(0, 0), life=(1.5, 1.5), size=(1.5, 1.5, 12.0), c0=(2.8, 1.9, 0.95, 0.80), c1=(1.6, 0.8, 0.4, 0.0),
             shape=SHAPE_RING),
        dict(n=1, speed=(0, 0), life=(2.4, 2.4), size=(0.8, 0.8, 26.0), c0=(1.7, 1.25, 0.75, 0.50), c1=(1.1, 0.7, 0.55, 0.0),
             shape=SHAPE_RING, delay=0.25),
        dict(n=1, speed=(0, 0), life=(1.6, 1.6), size=(4.0, 4.0, 2.6), c0=(1.9, 1.2, 0.55, 0.50), c1=(1.4, 0.7, 0.3, 0.0),
             fade_in=0.2),
        dict(n=64, speed=(1.2, 4.2), life=(1.8, 3.4), size=(0.24, 0.50, 0.35), c0=(4.4, 2.5, 0.75, 1.0),
             c1=(3.0, 1.1, 0.4, 0.0), drag=0.75, pattern="ring", radius=2.2, lift=3.0, gravity=-0.06, fade_in=0.12),
        dict(n=24, speed=(0.8, 3.0), life=(2.2, 3.8), size=(0.18, 0.36, 0.4), palette="pastel",
             drag=0.6, pattern="ring", radius=3.4, lift=3.8, gravity=-0.06, fade_in=0.2),
    ],
}

# The three nested flames of an exhaust plume (see emit_exhaust).
#   reach = life multiplier, width = radius and spread multiplier, fan / swell / thin = vacuum behaviour,
#   c0 / c1 = linear RGB at birth and death (alpha is set in emit_exhaust).
EXHAUST_LAYERS = {
    "reach": np.array([0.50, 0.80, 1.15], dtype=np.float32),
    "width": np.array([0.60, 0.85, 1.10], dtype=np.float32),
    "fan": np.array([0.12, 0.40, 1.00], dtype=np.float32),      # share of the vacuum half-angle
    "swell": np.array([1.2, 3.0, 9.0], dtype=np.float32),       # end radius multiplier added in vacuum
    "thin": np.array([0.20, 0.50, 0.77], dtype=np.float32),     # alpha lost in vacuum
    "c0": np.array([(2.6, 2.3, 1.7, 1.0), (2.3, 1.35, 0.42, 1.0), (1.7, 0.62, 0.14, 1.0)], dtype=np.float32),
    "c1": np.array([(2.2, 1.3, 0.5, 0.0), (1.7, 0.50, 0.08, 0.0), (1.15, 0.16, 0.03, 0.0)], dtype=np.float32),
}

# Exhaust smoke: a pale, slightly lilac steam rather than soot (linear RGB).
SMOKE_COLOR = (0.60, 0.57, 0.64)

# Red Dust's storm front (game/scenes/story_overlay.py, Storm): soft puffs of red dust hugging the ground,
# most of them in the wall at the front, drifting toward the base. Sizes in metres, rate per second.
#   front_bias / low_bias  > 1 crowds the puffs toward the front edge / the ground
STORM_DUST: dict[str, Any] = dict(
    capacity=900, rate=110.0, life=(3.5, 6.5), size=(16.0, 34.0, 1.7),
    c0=(0.55, 0.24, 0.12, 0.75), c1=(0.42, 0.18, 0.10, 0.0), drag=0.3, fade_in=0.3,
    drift=(3.0, 11.0), front_bias=2.2, low_bias=2.0,
)

# Marmalade, the toy volcano next door to Warm Ground's camp (game/scenes/eruption.py). Each layer is born at her
# caldera and flies out along her "up" (her ground's normal), pulled back by Io's own gravity (1 m/s^2, so a bomb
# or a glint flies a slow arc for many seconds), so a fan of equal speeds draws the fountain dome: gold glints on
# ballistic arcs over a tall column, and fine sulphur puffs. Never a mushroom cloud. Units: metres (at the camp's
# framing; the eruption grows them as the view widens: "grow"), m/s, seconds, linear RGBA (HDR above 1).
#   rate      per second (a burst layer has n instead)  speed (min, max)  cone (min, max) degrees off her up
#   life      (min, max) seconds, or with "land" that share of each particle's own flight time (it fades before it
#             lands: a glint), more than 1 to splash and roll a little (a bomb)
#   size      (start min, start max, end multiplier)    gravity  multiplier on Io's pull (negative rises)
#   away      share thrown to her far side from the camp (bombs: she throws them the other way)
#   grow      which of her particle systems: "fine" (dots: grow most when zoomed out), "soft" (puffs, the column),
#             "fixed" (the rings: already big). delay: seconds after the moment (a burst)
#   ramp      seconds a sustained layer of the eruption takes to reach its full rate; until (fade from, stop at):
#             seconds after the moment over which it dies away (the first blast)
_SULPHUR = (0.86, 0.70, 0.32)
_GOLD = (4.6, 3.1, 1.05)
MARMALADE_ASLEEP: list[dict[str, Any]] = [        # from the start: a lazy sulphur puff now and then
    dict(rate=1.3, speed=(0.5, 1.1), cone=(0, 14), life=(4.0, 6.5), size=(0.30, 0.55, 3.4), gravity=-0.04,
         drag=0.20, c0=(*_SULPHUR, 0.50), c1=(0.78, 0.70, 0.48, 0.0), additive=False, shape=SHAPE_PUFF,
         fade_in=0.15, grow="soft"),
]
MARMALADE_STIRRING: list[dict[str, Any]] = [      # the last minute (CLOCK_WARN_S): harder puffs, embers, a glow
    dict(rate=5.0, speed=(1.4, 3.4), cone=(0, 16), life=(3.5, 6.0), size=(0.45, 0.90, 3.4), gravity=-0.03,
         drag=0.30, c0=(*_SULPHUR, 0.60), c1=(0.80, 0.70, 0.46, 0.0), additive=False, shape=SHAPE_PUFF,
         fade_in=0.12, grow="soft"),
    dict(rate=7.0, speed=(1.8, 4.2), cone=(0, 22), life=(1.2, 2.6), size=(0.07, 0.13, 0.5), gravity=1.0,
         c0=(3.4, 1.4, 0.35, 1.0), c1=(1.6, 0.35, 0.05, 0.0), streak=0.05, grow="fine"),
    dict(rate=3.0, speed=(0.0, 0.2), cone=(0, 90), life=(0.8, 1.2), size=(1.4, 1.8, 1.4), gravity=0.0,
         c0=(1.3, 0.55, 0.14, 0.45), c1=(1.0, 0.35, 0.08, 0.0), fade_in=0.4, grow="soft"),
]
MARMALADE_WAKES: list[dict[str, Any]] = [         # the moment she goes (00:00), once
    dict(n=1, speed=(0, 0), cone=(0, 0), life=(1.6, 1.6), size=(1.4, 1.4, 34.0), c0=(3.4, 2.2, 0.9, 0.9),
         c1=(1.6, 0.8, 0.3, 0.0), gravity=0.0, shape=SHAPE_RING, grow="fixed"),                 # the shock ring
    dict(n=1, speed=(0, 0), cone=(0, 0), life=(2.8, 2.8), size=(1.2, 1.2, 70.0), c0=(2.2, 1.4, 0.6, 0.6),
         c1=(1.1, 0.6, 0.4, 0.0), gravity=0.0, shape=SHAPE_RING, delay=0.3, grow="fixed"),
    dict(n=1, speed=(0, 0), cone=(0, 0), life=(1.4, 1.4), size=(5.0, 5.0, 2.6), c0=(4.5, 2.6, 0.9, 0.75),
         c1=(2.0, 0.8, 0.2, 0.0), gravity=0.0, grow="fixed"),
    dict(n=70, speed=(4.0, 8.5), cone=(12, 70), life=(1.05, 1.25), land=True, size=(0.14, 0.28, 0.7),
         gravity=1.0, c0=(5.0, 1.7, 0.35, 1.0), c1=(2.0, 0.35, 0.05, 0.4), streak=0.06, away=0.75, grow="fine"),
    dict(n=26, speed=(2.0, 6.0), cone=(60, 88), life=(2.5, 5.0), size=(1.0, 2.0, 2.8), gravity=0.3, drag=0.8,
         c0=(*_SULPHUR, 0.55), c1=(0.75, 0.66, 0.46, 0.0), additive=False, shape=SHAPE_PUFF, fade_in=0.1,
         grow="soft"),
]
MARMALADE_ERUPTION: list[dict[str, Any]] = [      # then on and on: the column, the gold umbrella, puffs, bombs
    dict(rate=150.0, ramp=0.3, until=(5.0, 9.0), speed=(12.5, 16.0), cone=(0, 16), life=(0.42, 0.58), land=True,
         size=(0.09, 0.15, 0.6), gravity=1.0, c0=(*_GOLD, 1.0), c1=(2.4, 1.2, 0.35, 0.0), streak=0.07,
         grow="fine"),                                   # the first blast: a tall jet at once, dying away by 9 s
    dict(rate=30.0, ramp=0.3, until=(5.0, 9.0), speed=(11.0, 14.0), cone=(0, 5), life=(0.16, 0.30), land=True,
         size=(0.55, 0.9, 3.0), gravity=1.0, c0=(4.6, 2.0, 0.5, 0.9), c1=(2.6, 1.8, 0.8, 0.0), grow="soft"),
    dict(rate=70.0, ramp=1.0, speed=(7.6, 8.6), cone=(0, 4), life=(0.15, 0.32), land=True,       # the column
         size=(0.40, 0.70, 2.6), gravity=1.0, c0=(4.4, 1.9, 0.45, 0.9), c1=(2.6, 1.9, 0.8, 0.0), grow="soft"),
    dict(rate=170.0, ramp=2.2, delay=0.4, speed=(7.0, 7.3), cone=(10, 52), life=(0.90, 1.0), land=True,
         size=(0.07, 0.12, 0.8), gravity=1.0, c0=(*_GOLD, 1.0), c1=(2.6, 1.6, 0.45, 0.0), streak=0.07,
         grow="fine"),                                                                              # the umbrella
    dict(rate=16.0, ramp=2.0, delay=0.6, speed=(6.6, 7.6), cone=(0, 40), life=(0.55, 0.85), land=True,
         size=(0.6, 1.1, 4.5), gravity=1.0, drag=0.04, c0=(0.95, 0.80, 0.40, 0.34), c1=(0.86, 0.78, 0.52, 0.0),
         additive=False, shape=SHAPE_PUFF, fade_in=0.25, grow="soft"),                             # sulphur haze
    dict(rate=6.0, ramp=0.5, speed=(4.0, 8.0), cone=(15, 65), life=(1.05, 1.3), land=True, size=(0.12, 0.24, 0.7),
         gravity=1.0, c0=(5.0, 1.6, 0.35, 1.0), c1=(2.0, 0.35, 0.05, 0.4), streak=0.06, away=0.75, grow="fine"),
]
MARMALADE_SYSTEMS: dict[str, dict[str, float]] = {    # her particle systems: capacity, and how they grow zoomed out:
    "soft": dict(capacity=1200, grow=0.60, most=8.0),    # sizes times (MARMALADE_REF_ZOOM / zoom) ** grow, at most
    "fine": dict(capacity=2800, grow=0.85, most=14.0),   # `most` (never smaller than at the camp's framing)
    "fixed": dict(capacity=16, grow=0.0, most=1.0),
}
MARMALADE_REF_ZOOM = 28.0          # px a metre at which her particles are their table sizes (the camp scene's framing)
MARMALADE_PULSE = (3.1, 0.22)      # the eruption's rates swell and ebb: (period seconds, share)

# HDR pastel accents (linear RGB) used by layers with palette="pastel".
PASTEL = np.array([
    (1.6, 3.2, 3.0),    # teal
    (3.4, 1.5, 2.0),    # rose
    (3.4, 2.9, 1.5),    # cream gold
    (1.9, 2.3, 3.6),    # sky
], dtype=np.float32)


class ParticleSystem:
    """A fixed-capacity pool of particles. When it is full the oldest are dropped."""

    def __init__(self, capacity: int = config.PARTICLE_CAPACITY, seed: int = 1) -> None:
        self.capacity = int(capacity)
        self.count = 0
        self.rng = np.random.default_rng(seed)
        n = self.capacity
        self.pos = np.zeros((n, 2), dtype=np.float64)     # metres (or UI pixels for screen-space systems)
        self.vel = np.zeros((n, 2), dtype=np.float32)
        self.age = np.zeros(n, dtype=np.float32)
        self.life = np.ones(n, dtype=np.float32)
        self.size0 = np.zeros(n, dtype=np.float32)        # radius at birth
        self.size1 = np.zeros(n, dtype=np.float32)        # radius at death
        self.col0 = np.zeros((n, 4), dtype=np.float32)
        self.col1 = np.zeros((n, 4), dtype=np.float32)
        self.drag = np.zeros(n, dtype=np.float32)         # 1/s: velocity decays by exp(-drag * dt)
        self.grav = np.zeros(n, dtype=np.float32)         # multiplier on the gravity passed to update()
        self.blend = np.zeros(n, dtype=np.float32)        # 0 additive, 1 alpha blended
        self.shape = np.zeros(n, dtype=np.float32)
        self.fade_in = np.zeros(n, dtype=np.float32)      # fraction of life spent fading in
        self.streak = np.zeros((n, 2), dtype=np.float32)  # stretch vector in metres (0 = round)
        self._exhaust_debt = 0.0
        self._smoke_debt = 0.0

    # ------------------------------------------------------------------ pool
    def _alloc(self, n: int) -> slice:
        """Make room for n new particles at the end and return their slice."""
        n = min(n, self.capacity)
        overflow = self.count + n - self.capacity
        if overflow > 0:                                   # drop the oldest
            keep = self.count - overflow
            for arr in self._arrays():
                arr[:keep] = arr[overflow:self.count]
            self.count = keep
        start = self.count
        self.count += n
        return slice(start, start + n)

    def _arrays(self) -> tuple[np.ndarray, ...]:
        return (self.pos, self.vel, self.age, self.life, self.size0, self.size1, self.col0, self.col1,
                self.drag, self.grav, self.blend, self.shape, self.fade_in, self.streak)

    @staticmethod
    def _rgba(color: Any, n: int) -> np.ndarray:
        c = np.asarray(color, dtype=np.float32)
        if c.ndim == 1:
            c = np.broadcast_to(c, (n, c.shape[0]))
        if c.shape[1] == 3:
            c = np.concatenate([c, np.ones((n, 1), dtype=np.float32)], axis=1)
        return c

    # ------------------------------------------------------------------ emit
    def emit(self, x, y, vx, vy, life, size, color, *, size_end=None, color_end=None, drag=0.0,
             additive: bool | float = True, gravity=0.0, shape: int = SHAPE_DISC, fade_in=0.0, age=0.0,
             streak: float = 0.0, streak_base: tuple[float, float] = (0.0, 0.0)) -> None:
        """Add particles. Every argument may be a number or an array of the same length.

        size is the radius in metres (pixels for a screen-space system).
        color is (r, g, b) or (r, g, b, a), linear, HDR allowed. color_end
        defaults to the same colour with alpha 0 (a plain fade-out); size_end
        defaults to size. gravity multiplies the gravity vector given to
        update() (negative values rise). fade_in is the fraction of life spent
        fading in. additive: True adds light (fire, sparks), False covers what
        is behind (smoke, dust); a number in between does some of each, which
        keeps flames readable against a bright sky. streak (seconds) stretches
        each particle along its velocity relative to streak_base (pass the
        vessel velocity there), giving plumes and sparks a sense of motion.
        """
        total = int(np.broadcast(x, y, vx, vy, life, size).size)
        if np.ndim(color) == 2:
            total = max(total, len(color))
        if total <= 0:
            return
        n = min(total, self.capacity)                # keep only what fits
        c0 = self._rgba(color, total)
        if color_end is None:
            c1 = c0.copy()
            c1[:, 3] = 0.0
        else:
            c1 = self._rgba(color_end, total)
        s = self._alloc(n)

        def fit(v):
            return np.broadcast_to(np.asarray(v, dtype=np.float64), (total,))[:n]

        self.pos[s, 0] = fit(x)
        self.pos[s, 1] = fit(y)
        self.vel[s, 0] = fit(vx)
        self.vel[s, 1] = fit(vy)
        self.age[s] = fit(age)
        self.life[s] = np.maximum(fit(life), 1e-3)
        self.size0[s] = fit(size)
        self.size1[s] = fit(size if size_end is None else size_end)
        self.col0[s] = c0[:n]
        self.col1[s] = c1[:n]
        self.drag[s] = fit(drag)
        self.grav[s] = fit(gravity)
        self.blend[s] = 1.0 - float(additive)
        self.shape[s] = float(shape)
        self.fade_in[s] = fit(fade_in)
        if streak:
            self.streak[s, 0] = (fit(vx) - streak_base[0]) * streak
            self.streak[s, 1] = (fit(vy) - streak_base[1]) * streak
        else:
            self.streak[s] = 0.0

    def emit_exhaust(self, x, y, angle, base_vx, base_vy, power, air: float, size: float = 1.0,
                     dt: float = 1 / 60) -> None:
        """Feed one engine's plume for one frame.

        x, y      nozzle position            angle  direction the exhaust travels
        base_v*   the vessel's velocity      power  0..1 (throttle)
        air       0 = vacuum .. 1 = dense air at the ground
        size      nozzle width in metres     dt     frame time, so the rate is frame-rate independent

        Dense air squeezes the plume into a pencil with a smoke trail; in vacuum
        it balloons into a wide, faint fan and there is no smoke.
        """
        power = float(max(0.0, min(1.0, power)))
        if power <= 0.01 or dt <= 0.0:
            return
        air = float(max(0.0, min(1.0, air)))
        vac = (1.0 - air) ** 0.8
        rng = self.rng

        self._exhaust_debt += config.EXHAUST_RATE * (0.35 + 0.65 * power) * (1.0 + 0.5 * vac) * dt
        n = int(self._exhaust_debt)
        self._exhaust_debt -= n
        if n > 0:
            lo, hi = config.EXHAUST_HALF_ANGLE_DEG
            half = math.radians(lo + (hi - lo) * vac)
            # Three nested flames share the particles: a short white-hot core, a
            # yellow body and a long orange envelope. Where they overlap near the
            # nozzle the sum is white; further out only the orange is left.
            layer = rng.integers(0, 3, n)                           # 0 core, 1 body, 2 envelope
            reach = np.take(EXHAUST_LAYERS["reach"], layer)
            width = np.take(EXHAUST_LAYERS["width"], layer)
            fan = np.take(EXHAUST_LAYERS["fan"], layer)             # how much of the vacuum spread a layer takes
            swell = np.take(EXHAUST_LAYERS["swell"], layer)         # how much it balloons in vacuum
            # most particles near the axis, a few out wide
            cone = math.radians(lo) + (half - math.radians(lo)) * fan
            spread = (rng.random(n) + rng.random(n) - 1.0) * cone * 1.35 * (0.5 + 0.5 * width)
            a = angle + spread
            speed = config.EXHAUST_SPEED * size * (0.45 + 0.55 * power) * rng.uniform(0.80, 1.05, n)
            speed *= 1.0 + 0.35 * vac
            rvx, rvy = np.cos(a) * speed, np.sin(a) * speed
            sub = rng.random(n) * dt                                # spread births across the frame
            side = (rng.random(n) - 0.5) * size * 0.40 * width      # start across the nozzle mouth
            px = x + rvx * sub - math.sin(angle) * side
            py = y + rvy * sub + math.cos(angle) * side
            life = rng.uniform(0.34, 0.50, n) * (0.75 + 0.35 * power) * (1.0 + 0.6 * vac) * reach
            r0 = size * rng.uniform(0.42, 0.56, n) * width
            r1 = r0 * (0.55 + swell * vac)                          # taper in air, balloon in vacuum
            heat = (0.70 + 0.30 * power) * (1.0 - 0.28 * vac)
            c0 = EXHAUST_LAYERS["c0"][layer] * heat
            c1 = EXHAUST_LAYERS["c1"][layer] * heat
            if vac > 0.0:                                           # paler and a touch cooler in vacuum
                c0[:, 2] *= 1.0 + 0.5 * vac
                c1[:, 1] *= 1.0 + 0.9 * vac
                c1[:, 2] *= 1.0 + 5.0 * vac
            c0[:, 3] = 0.85 - np.take(EXHAUST_LAYERS["thin"], layer) * vac   # the outer layers become a thin veil
            c1[:, 3] = 0.0
            # In air the flame half-covers what is behind it, so it stays a saturated
            # orange against a bright sky. In vacuum it only adds light.
            self.emit(px, py, base_vx + rvx, base_vy + rvy, life, r0, c0, size_end=r1, color_end=c1,
                      drag=0.5 + 1.3 * air, additive=0.42 + 0.58 * vac, age=sub,
                      streak=0.030 - 0.020 * vac, streak_base=(base_vx, base_vy))

        if air > 0.05:
            self._smoke_debt += 70.0 * air * (0.3 + 0.7 * power) * dt
            m = int(self._smoke_debt)
            self._smoke_debt -= m
            if m > 0:
                a = angle + (rng.random(m) - 0.5) * 0.30
                speed = config.EXHAUST_SPEED * size * rng.uniform(0.30, 0.60, m)
                rvx, rvy = np.cos(a) * speed, np.sin(a) * speed
                start = rng.uniform(5.0, 9.0, m) * size             # smoke appears where the flame ends
                px = x + np.cos(a) * start
                py = y + np.sin(a) * start
                grey = rng.uniform(0.85, 1.1, m)
                c0 = np.stack([grey * SMOKE_COLOR[0], grey * SMOKE_COLOR[1], grey * SMOKE_COLOR[2],
                               np.full(m, 0.24 * air)], axis=1)
                c1 = np.stack([grey * SMOKE_COLOR[0] * 0.9, grey * SMOKE_COLOR[1] * 0.9, grey * SMOKE_COLOR[2],
                               np.zeros(m)], axis=1)
                self.emit(px, py, base_vx + rvx, base_vy + rvy, rng.uniform(1.4, 2.8, m),
                          size * rng.uniform(0.60, 0.95, m), c0, size_end=size * rng.uniform(2.2, 3.6, m),
                          color_end=c1, drag=1.8, additive=False, gravity=-0.10, shape=SHAPE_PUFF, fade_in=0.25)

    def emit_burst(self, x, y, base_vx, base_vy, kind: str, scale: float = 1.0, *,
                   up: float | None = None, tint: tuple[float, float, float] | None = None) -> None:
        """A one-off effect: "explosion" | "dust" | "sparks" | "puff" | "awaken".

        up is the world angle of "away from the ground" (vessel.up_angle()).
        Give it for dust (so it fans out along the surface) and awaken (so the
        motes rise). tint multiplies the colour of alpha-blended layers, e.g.
        the ground colour for dust.
        """
        layers = BURSTS.get(kind)
        if layers is None:
            raise ValueError(f"unknown burst kind {kind!r}; expected one of {sorted(BURSTS)}")
        rng = self.rng
        ux, uy = (math.cos(up), math.sin(up)) if up is not None else (0.0, 0.0)
        for layer in layers:
            n = max(1, int(round(layer["n"] * (math.sqrt(scale) if layer["n"] > 1 else 1.0))))
            pattern = layer.get("pattern", "radial")
            speed = rng.uniform(layer["speed"][0], layer["speed"][1], n) * math.sqrt(scale)
            ang = rng.uniform(0.0, 2.0 * math.pi, n)
            radius = layer.get("radius", 0.0) * scale
            if pattern == "fan" and up is not None:
                side = np.where(rng.random(n) < 0.5, -1.0, 1.0)
                ang = up + side * (math.pi * 0.5 - rng.uniform(0.0, 0.5, n))
            elif pattern == "up" and up is not None:
                ang = up + rng.normal(0.0, 0.35, n)
            dx, dy = np.cos(ang), np.sin(ang)
            birth = rng.uniform(0.3, 1.0, n) * radius if pattern != "ring" else rng.uniform(0.85, 1.15, n) * radius
            px, py = x + dx * birth, y + dy * birth
            lift = layer.get("lift", 0.0) * rng.uniform(0.5, 1.0, n) * math.sqrt(scale)
            vx = base_vx + dx * speed + ux * lift
            vy = base_vy + dy * speed + uy * lift
            life = rng.uniform(layer["life"][0], layer["life"][1], n)
            s_lo, s_hi, s_mul = layer["size"]
            size = rng.uniform(s_lo, s_hi, n) * scale
            additive = layer.get("additive", True)
            covering = additive is False
            if layer.get("palette") == "pastel":
                rgb = PASTEL[rng.integers(0, len(PASTEL), n)]
                c0 = np.concatenate([rgb, np.ones((n, 1), dtype=np.float32)], axis=1)
                c1 = np.concatenate([rgb * 0.6, np.zeros((n, 1), dtype=np.float32)], axis=1)
            else:
                c0 = np.broadcast_to(np.asarray(layer["c0"], dtype=np.float32), (n, 4)).copy()
                c1 = np.broadcast_to(np.asarray(layer["c1"], dtype=np.float32), (n, 4)).copy()
                c0[:, :3] *= rng.uniform(0.85, 1.1, (n, 1)).astype(np.float32)
            if tint is not None and covering:
                t = np.asarray(tint, dtype=np.float32)
                c0[:, :3] = c0[:, :3] * 0.25 + t * 0.75
                c1[:, :3] = c1[:, :3] * 0.25 + t * 0.75
            self.emit(px, py, vx, vy, life, size, c0, size_end=size * s_mul, color_end=c1,
                      drag=layer.get("drag", 0.0), additive=additive, gravity=layer.get("gravity", 0.0),
                      shape=layer.get("shape", SHAPE_DISC), fade_in=layer.get("fade_in", 0.0),
                      age=-layer.get("delay", 0.0), streak=layer.get("streak", 0.0),
                      streak_base=(base_vx, base_vy))

    # ---------------------------------------------------------------- update
    def update(self, dt: float, gravity: tuple[float, float] = (0.0, 0.0),
               ground: tuple[float, float, float] | None = None) -> None:
        """Advance every particle by dt seconds and drop the dead ones.

        gravity  acceleration in m/s^2, scaled per particle (smoke rises, sparks fall).
        ground   optional (centre_x, centre_y, radius) of a round floor in this
                 system's frame, e.g. (0, 0, body.surface_radius(angle)) for a
                 body-relative system. Particles that reach it stop sinking and
                 spill sideways, so exhaust splashes across the pad instead of
                 passing through the ground.
        """
        n = self.count
        if n == 0 or dt <= 0.0:
            return
        s = slice(0, n)
        self.age[s] += dt
        alive = self.age[s] < self.life[s]
        if not alive.all():
            keep = int(alive.sum())
            for arr in self._arrays():
                arr[:keep] = arr[s][alive]
            self.count = n = keep
            if n == 0:
                return
            s = slice(0, n)
        vel = self.vel[s]
        if gravity[0] != 0.0 or gravity[1] != 0.0:
            g = self.grav[s] * dt
            vel[:, 0] += g * gravity[0]
            vel[:, 1] += g * gravity[1]
        decay = np.exp(-self.drag[s] * dt)[:, None]
        vel *= decay
        self.streak[s] *= decay
        born = (self.age[s] >= 0.0)[:, None]           # delayed particles wait in place
        self.pos[s] += vel * born * dt
        if ground is not None:
            self._collide(s, ground)

    def _collide(self, s: slice, ground: tuple[float, float, float]) -> None:
        """Keep particles above a round floor; turn their inward speed into sideways spill."""
        cx, cy, radius = ground
        rel = self.pos[s] - (cx, cy)
        dist = np.hypot(rel[:, 0], rel[:, 1])
        hit = dist < radius
        if not hit.any():
            return
        idx = np.nonzero(hit)[0]
        d = np.maximum(dist[idx], 1e-6)
        nx, ny = rel[idx, 0] / d, rel[idx, 1] / d                 # outward normal
        self.pos[idx, 0] = cx + nx * radius
        self.pos[idx, 1] = cy + ny * radius
        vx, vy = self.vel[idx, 0], self.vel[idx, 1]
        vn = vx * nx + vy * ny                                    # < 0 when moving into the ground
        tx, ty = -ny, nx
        vt = vx * tx + vy * ty
        # which way it spills: keep its sideways direction, or pick one if it came straight down
        side = np.where(np.abs(vt) > 0.15 * np.abs(vn), np.sign(vt), np.where(self.rng.random(len(idx)) < 0.5, -1.0, 1.0))
        vt = vt + side * np.maximum(-vn, 0.0) * 0.55
        bounce = np.maximum(vn, 0.0) + np.maximum(-vn, 0.0) * 0.08
        self.vel[idx, 0] = (tx * vt + nx * bounce).astype(np.float32)
        self.vel[idx, 1] = (ty * vt + ny * bounce).astype(np.float32)
        self.streak[idx] *= 0.3

    def shift(self, dx: float, dy: float) -> None:
        """Move every particle, e.g. after the reference frame changes to another body."""
        self.pos[: self.count, 0] += dx
        self.pos[: self.count, 1] += dy

    def clear(self) -> None:
        self.count = 0
        self._exhaust_debt = 0.0
        self._smoke_debt = 0.0

    # ------------------------------------------------------------- snapshot
    def snapshot(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """What the renderer needs: (positions f64 (n,2), radius, rgba, blend, shape, streak) at the current age."""
        n = self.count
        s = slice(0, n)
        t = np.clip(self.age[s] / self.life[s], 0.0, 1.0)
        size = self.size0[s] + (self.size1[s] - self.size0[s]) * t
        color = self.col0[s] + (self.col1[s] - self.col0[s]) * t[:, None]
        fade = self.fade_in[s]
        ramp = np.where(fade > 0.0, np.minimum(t / np.maximum(fade, 1e-4), 1.0), 1.0)
        color[:, 3] *= ramp * (self.age[s] >= 0.0)
        return self.pos[s], size, color, self.blend[s], self.shape[s], self.streak[s]
