"""The hook, part two: the pilot is a small living flame in a lantern.

`LanternFlame` is a mascot that is also an instrument. It is a little cloud of
screen-space particles that the flight scene draws inside `Hud.lantern_rect`
(the glass jar itself is drawn by the UI on top). It has no face. It says
three things:

  * how hard and which way the rocket is being pushed: the flame is pressed
    flat by a hard burn and leans away from sideways acceleration
  * free fall: after about a second with no push at all it stands up, rounds
    into a calm blue sphere, which is what real flames do in microgravity
  * danger: one smoothed score (closing speed against altitude, fuel margin,
    spin) makes it shrink, whiten and flicker

A crash only blows it out (`snuff`); `relight` strikes a match.

Be Fast: the flame also stands on a candle that burns down with the clock.
`LanternInput.candle` (0..1, None for the plain flame) sets how much candle is
left; the wick sits on top of the wax (`wick_fraction`, `LanternFlame.wick_y`)
and the flame shrinks with it (`flame_scale`). `candle_for_par` is free
flight's curve (full at liftoff, an ember after twice par, never out) and
`candle_for_countdown` a story's (out when its clock runs out). The HUD draws
the wax from the wick down, so it must use the same candle value.

This module never imports the renderer. It writes into any object that has
the `emit / update / clear` methods of `game.render.ParticleSystem`, in UI
pixels (origin top-left, +y down); the scene owns those objects and draws
them with `space="screen"`. That keeps `game.content` importable headless.

Switch: `config.HOOK_LANTERN` (the scene simply does not create a flame).
All numbers are in game/content/tuning.py; colours are theme roles.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Protocol

from game import config, theme
from game.content import tuning

SHAPE_DISC = 0     # matches game.render.particles.SHAPE_DISC (bright heart, soft tail)
SHAPE_PUFF = 2     # matches game.render.particles.SHAPE_PUFF (flat soft blob: smoke)

RGBA = tuple[float, float, float, float]


class ParticleSink(Protocol):
    """The part of game.render.ParticleSystem the flame needs."""

    count: int

    def emit(self, x: Any, y: Any, vx: Any, vy: Any, life: Any, size: Any, color: Any, **kwargs: Any) -> None: ...
    def update(self, dt: float) -> None: ...
    def clear(self) -> None: ...


@dataclass
class LanternInput:
    """What the flame is told each frame. The scene fills it from the vessel."""

    felt_forward: float = 9.0          # m/s^2 toward the nose: vessel.felt_acceleration()[0]
    felt_left: float = 0.0             # m/s^2 toward the left: vessel.felt_acceleration()[1]
    altitude: float = 0.0              # metres above the terrain
    vertical_speed: float = 0.0        # m/s, positive is up
    brake_decel: float | None = None   # m/s^2 the engines can slow a fall by (thrust / mass - gravity); None = none
    safe_speed: float = config.SAFE_LANDING_SPEED   # m/s the craft can touch down at
    fuel_fraction: float = 1.0         # 0..1 of what the running stage can reach
    spin: float = 0.0                  # rad/s
    grounded: bool = True              # resting on the ground: nothing to fear
    in_orbit: bool = False             # a stable orbit: running low on fuel matters less
    candle: float | None = None        # Be Fast: 0..1 of the candle left; None = no candle (the plain flame)


def _ramp(x: float, lo: float, hi: float) -> float:
    """0 at lo, 1 at hi, clamped; works for descending ranges too (lo > hi)."""
    if lo == hi:
        return 1.0 if x >= hi else 0.0
    return max(0.0, min(1.0, (x - lo) / (hi - lo)))


def _mix(a: tuple[float, ...], b: tuple[float, ...], t: float) -> tuple[float, ...]:
    return tuple(x + (y - x) * t for x, y in zip(a, b))


# ---------------------------------------------------------------------- the candle
def candle_for_par(elapsed: float, par: float | None) -> float:
    """Free flight: full at liftoff, burning down evenly to an ember after CANDLE_BURN_PARS pars; never out."""
    ember = tuning.CANDLE_EMBER
    if par is None or par <= 0.0:
        return 1.0
    burnt = max(0.0, float(elapsed)) / (par * tuning.CANDLE_BURN_PARS)
    return max(ember, 1.0 - (1.0 - ember) * burnt)


def candle_for_countdown(left: float, limit: float) -> float:
    """A story's clock: the share of the time still left, down to 0 when it runs out."""
    if limit <= 0.0:
        return 0.0
    return max(0.0, min(1.0, float(left) / float(limit)))


def wick_fraction(candle: float | None) -> float:
    """Where the wick sits, as a fraction of the jar's height from its top (the top of the wax)."""
    if candle is None:
        return tuning.LANTERN_BASE
    c = max(0.0, min(1.0, candle))
    return tuning.CANDLE_WICK_EMPTY + (tuning.CANDLE_WICK_FULL - tuning.CANDLE_WICK_EMPTY) * c


def flame_scale(candle: float | None) -> float:
    """How big the flame is on this much candle, as a fraction of the plain flame."""
    if candle is None:
        return 1.0
    c = max(0.0, min(1.0, candle))
    return tuning.CANDLE_FLAME_EMBER + (tuning.CANDLE_FLAME_FULL - tuning.CANDLE_FLAME_EMBER) * c


def danger_score(inp: LanternInput) -> float:
    """One number, 0 (all is well) to 1 (brace): the worst of three worries.

    * closing: the braking needed to stop at the ground against the braking
      available (or, with no engine, the seconds left before the ground)
    * fuel: the running stage is nearly dry
    * spin: tumbling
    """
    if inp.grounded:
        return 0.0
    worst = _ramp(abs(inp.spin), *tuning.LANTERN_SPIN_RANGE)
    fuel = _ramp(inp.fuel_fraction, *tuning.LANTERN_FUEL_RANGE) * tuning.LANTERN_FUEL_WEIGHT
    if inp.in_orbit:
        fuel *= 0.4
    worst = max(worst, fuel)
    fall = -inp.vertical_speed
    if fall > inp.safe_speed and inp.altitude >= 0.0:
        height = max(inp.altitude, 0.5)
        if inp.brake_decel is not None and inp.brake_decel > 0.3:
            needed = (fall * fall - inp.safe_speed * inp.safe_speed) / (2.0 * height)
            worst = max(worst, _ramp(needed / inp.brake_decel, *tuning.LANTERN_BRAKE_RANGE))
        else:
            worst = max(worst, _ramp(height / fall, *tuning.LANTERN_IMPACT_SECONDS))
    return max(0.0, min(1.0, worst))


class LanternFlame:
    """The living flame. Call `update` every frame, then draw `backdrop` and `particles`."""

    def __init__(self, particles: ParticleSink, backdrop: ParticleSink | None = None,
                 reference_gravity: float = 9.0, seed: int = 11) -> None:
        """
        particles          a screen-space particle system for the flame itself
        backdrop           optional second system, drawn first: one soft dark blob so the
                           flame reads against a bright sky
        reference_gravity  m/s^2 that counts as "one gravity" (the home world's surface)
        """
        self.particles = particles
        self.backdrop = backdrop
        self.g_ref = max(float(reference_gravity), 1e-3)
        self.rng = random.Random(seed)
        self.lit = True
        self.calm = 0.0               # 0 = an ordinary flame, 1 = the free-fall sphere
        self.danger = 0.0             # smoothed danger score, 0..1
        self._fwd = 1.0               # filtered felt acceleration, in gravities
        self._left = 0.0
        self._debt = 0.0
        self._time = 0.0
        self._flare = 0.0             # seconds of extra brightness left after a relight
        self.candle: float | None = None      # Be Fast: the candle left (from LanternInput.candle); None = no candle
        self._colors: tuple[Any, dict[str, tuple[float, ...]]] | None = None
        self._rect: tuple[float, float, float, float] | None = None

    # ---------------------------------------------------------------- queries
    @property
    def lean(self) -> float:
        """Current lean in radians, positive = toward the right of the jar."""
        return max(-tuning.LANTERN_LEAN_MAX, min(tuning.LANTERN_LEAN_MAX, tuning.LANTERN_LEAN_GAIN * self._left))

    @property
    def squash(self) -> float:
        """Height multiplier from the push along the nose: below 1 in a hard burn."""
        excess = self._fwd - 1.0
        if excess > 0.0:
            return 1.0 / (1.0 + tuning.LANTERN_SQUASH * excess)
        return 1.0 + 0.2 * min(1.0, -excess)

    @property
    def wick_height(self) -> float:
        """Where the wick sits, as a fraction of the jar rectangle's height from its top (the top of the wax)."""
        return wick_fraction(self.candle)

    def wick_y(self, rect: tuple[float, float, float, float] | None = None) -> float:
        """The wick's y in UI pixels for `rect` (default: the rectangle of the last update)."""
        x, y, w, h = rect or self._rect or (0.0, 0.0, 1.0, 1.0)
        return float(y) + float(h) * self.wick_height

    # ----------------------------------------------------------------- events
    def snuff(self) -> None:
        """Blow the flame out: a puff of smoke, then nothing until `relight`."""
        if not self.lit:
            return
        self.lit = False
        self._smoke()

    def relight(self) -> None:
        """Strike a match: a few sparks and the flame is back."""
        self.lit = True
        self._flare = 0.6
        self.calm = 0.0
        self.danger = 0.0
        self._fwd, self._left = 1.0, 0.0
        self._sparks()

    def settle(self, inp: LanternInput) -> None:
        """Jump the filters to where `inp` would take them (after a teleport, so no slow drift on screen)."""
        self._fwd = inp.felt_forward / self.g_ref
        self._left = inp.felt_left / self.g_ref
        self.calm = 1.0 - _ramp(math.hypot(self._fwd, self._left), *tuning.LANTERN_CALM_G)
        self.danger = danger_score(inp)
        self.candle = inp.candle
        self.particles.clear()        # no half-and-half flame left over from before the jump

    # ------------------------------------------------------------------- time
    def update(self, dt: float, rect: tuple[float, float, float, float], inp: LanternInput) -> None:
        """Advance the flame by dt real seconds inside `rect` = (x, y, width, height) in UI pixels."""
        dt = max(0.0, min(0.1, float(dt)))
        self._time += dt
        self._rect = (float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3]))
        self.candle = None if inp.candle is None else max(0.0, min(1.0, float(inp.candle)))
        if dt > 0.0:
            k = 1.0 - math.exp(-dt / tuning.LANTERN_FELT_TAU)
            self._fwd += (inp.felt_forward / self.g_ref - self._fwd) * k
            self._left += (inp.felt_left / self.g_ref - self._left) * k
            calm_target = 1.0 - _ramp(math.hypot(self._fwd, self._left), *tuning.LANTERN_CALM_G)
            self.calm += (calm_target - self.calm) * (1.0 - math.exp(-dt / tuning.LANTERN_CALM_TAU))
            target = danger_score(inp) if self.lit else 0.0
            self.danger += (target - self.danger) * (1.0 - math.exp(-dt / tuning.LANTERN_DANGER_TAU))
            self._flare = max(0.0, self._flare - dt)
        self._keep_backdrop()
        if self.lit and dt > 0.0:
            rate = tuning.LANTERN_RATE * (1.0 + 0.5 * self.danger)
            self._debt += rate * dt
            n = int(self._debt)
            self._debt -= n
            if n > 0:
                self._emit(n)
        self.particles.update(dt)

    # --------------------------------------------------------------- particles
    def _geometry(self) -> tuple[float, float, float, float, float, float]:
        """(centre x, centre y, wick x, wick y, jar width, jar height) for the current rect."""
        x, y, w, h = self._rect or (0.0, 0.0, 1.0, 1.0)
        if self.candle is None:
            return (x + w * 0.5, y + h * 0.52, x + w * 0.5, y + h * tuning.LANTERN_BASE, w, h)
        wick = y + h * wick_fraction(self.candle)
        ball = wick - h * tuning.CANDLE_BALL_LIFT * flame_scale(self.candle)
        return (x + w * 0.5, ball, x + w * 0.5, wick, w, h)

    def _palette(self) -> dict[str, tuple[float, ...]]:
        """The flame's theme colours as linear floats (re-read if the theme object changes)."""
        th = theme.ACTIVE
        if self._colors is None or self._colors[0] is not th:
            self._colors = (th, {name: theme.linear(getattr(th, name))
                                 for name in ("flame_core", "flame_mid", "flame_edge", "flame_calm")})
        return self._colors[1]

    def _emit(self, count: int) -> None:
        """Add `count` flame particles in one batch."""
        rng = self.rng
        pal = self._palette()
        c_core, c_mid, c_edge, c_calm = pal["flame_core"], pal["flame_mid"], pal["flame_edge"], pal["flame_calm"]
        cx, cy, bx, by, w, h = self._geometry()
        calm, danger = self.calm, self.danger
        warm = 1.0 - calm
        scale = (1.0 - tuning.LANTERN_DANGER_SHRINK * danger) * (1.0 + 0.5 * self._flare) * flame_scale(self.candle)
        lazy = 0.72 + 0.28 * max(0.0, min(1.0, self._fwd))        # weak gravity: a shorter, lazier flame
        squash = self.squash
        height = h * tuning.LANTERN_HEIGHT * squash * lazy * scale
        spread = 1.0 + 0.9 * max(0.0, 1.0 - squash)                # a flattened flame is a wider one
        # A living flame never holds still: two slow sways plus jitter that grows with danger.
        sway = 0.06 * math.sin(self._time * 2.3) + 0.04 * math.sin(self._time * 5.1 + 1.0)
        lean = self.lean + sway
        jitter = 0.05 + 0.32 * danger
        hdr = tuning.LANTERN_HDR
        ball = w * 0.12 * scale
        drift = w * 0.05

        xs, ys, vxs, vys, lives, sizes, ends, cols, cols_end = [], [], [], [], [], [], [], [], []
        for _ in range(count):
            core = rng.random() < 0.34                             # a third are the small white-hot heart
            theta = lean + rng.gauss(0.0, jitter)
            dir_x, dir_y = math.sin(theta), -math.cos(theta)
            life = rng.uniform(0.40, 0.66) * (0.55 if core else 1.0)
            reach = height * rng.uniform(0.70, 1.05) * (0.55 if core else 1.0)
            speed = reach / life
            r0 = w * tuning.LANTERN_WIDTH * scale * spread * (0.62 if core else 1.0) * rng.uniform(0.85, 1.1)
            if core:
                warm0, warm1, alpha = _mix(c_core, c_mid, 0.15), c_mid, 0.50
            else:
                warm0, warm1, alpha = _mix(c_mid, c_edge, 0.30), c_edge, 0.36
            if danger > 0.0:                                       # danger whitens
                warm0 = _mix(warm0, c_core, 0.75 * danger)
                warm1 = _mix(warm1, c_mid, 0.60 * danger)
            col0, col1 = warm0, warm1
            if calm > 0.0:                                         # free fall turns it blue
                col0 = _mix(warm0, _mix(c_calm, c_core, 0.55 if core else 0.12), calm)
                col1 = _mix(warm1, c_calm, calm)
            # where it is born and how it moves: a rising flame, or a ball that barely drifts
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rad = ball * math.sqrt(rng.random())
            xs.append((bx + rng.gauss(0.0, r0 * 0.22 * spread)) * warm + (cx + math.cos(ang) * rad) * calm)
            ys.append((by + rng.gauss(0.0, r0 * 0.10)) * warm + (cy + math.sin(ang) * rad) * calm)
            vxs.append(dir_x * speed * warm + rng.gauss(0.0, drift) * calm)
            vys.append(dir_y * speed * warm + rng.gauss(0.0, drift) * calm)
            lives.append(life * (1.0 + 0.5 * calm))
            sizes.append(r0 * warm + w * (0.11 if core else 0.20) * scale * calm)
            ends.append(r0 * 0.20 * warm + w * (0.05 if core else 0.13) * scale * calm)
            cols.append((col0[0] * hdr, col0[1] * hdr, col0[2] * hdr, alpha * (1.0 - 0.3 * calm)))
            cols_end.append((col1[0] * hdr * 0.75, col1[1] * hdr * 0.75, col1[2] * hdr * 0.75, 0.0))
        self.particles.emit(xs, ys, vxs, vys, lives, sizes, cols, size_end=ends, color_end=cols_end,
                            drag=0.0, additive=True, shape=SHAPE_DISC, fade_in=0.10)

    def _smoke(self) -> None:
        """The flame going out: a small grey puff that rises and thins."""
        if self._rect is None:
            return
        rng = self.rng
        _, _, bx, by, w, h = self._geometry()
        th = theme.ACTIVE
        smoke = theme.linear(tuple(int(a + (b - a) * 0.45) for a, b in zip(th.smoke, th.ui_text)))
        pale = theme.linear(tuple(int(a + (b - a) * 0.75) for a, b in zip(th.smoke, th.ui_text)))
        for _ in range(16):
            self.particles.emit(bx + rng.gauss(0.0, w * 0.05), by - h * 0.12 + rng.gauss(0.0, h * 0.04),
                                rng.gauss(0.0, w * 0.10), -h * rng.uniform(0.35, 0.75),
                                rng.uniform(0.9, 1.7), w * rng.uniform(0.07, 0.12), (*pale, 0.42),
                                size_end=w * rng.uniform(0.20, 0.30), color_end=(*smoke, 0.0),
                                drag=1.3, additive=False, shape=SHAPE_PUFF, fade_in=0.15)

    def _sparks(self) -> None:
        """A match strike: quick bright motes thrown from the wick."""
        if self._rect is None:
            return
        rng = self.rng
        _, _, bx, by, w, h = self._geometry()
        hot = theme.linear(theme.ACTIVE.flame_core)
        mid = theme.linear(theme.ACTIVE.flame_mid)
        for _ in range(18):
            ang = rng.uniform(-2.6, -0.5)                        # upward fan (screen y is down)
            speed = h * rng.uniform(0.8, 2.2)
            self.particles.emit(bx, by, math.cos(ang) * speed, math.sin(ang) * speed, rng.uniform(0.18, 0.42),
                                w * rng.uniform(0.018, 0.035), (hot[0] * 3.0, hot[1] * 3.0, hot[2] * 3.0, 1.0),
                                size_end=w * 0.008, color_end=(mid[0] * 1.5, mid[1] * 1.5, mid[2] * 1.5, 0.0),
                                drag=2.2, additive=True, shape=SHAPE_DISC, streak=0.03)

    def _keep_backdrop(self) -> None:
        """Maintain one soft dark blob behind the flame (a separate system, so it is drawn first)."""
        if self.backdrop is None or self._rect is None:
            return
        if self.backdrop.count > 0:
            return
        cx, cy, _, _, w, h = self._geometry()
        dark = theme.linear(theme.ACTIVE.space)
        rgba = (*dark, tuning.LANTERN_BACKDROP_ALPHA)
        # one very long-lived particle whose colour never fades (colour_end = colour)
        self.backdrop.emit(cx, cy + h * 0.06, 0.0, 0.0, 1.0e9, max(w, h) * 0.78, rgba, color_end=rgba,
                           additive=False, shape=SHAPE_PUFF)
