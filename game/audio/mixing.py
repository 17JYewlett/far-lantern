"""What the game tells the audio, and how that becomes a volume per layer.

Pure Python: no pygame, no numpy. `LayerMixer` is the whole "brain" of the
continuous sound, so it can be unit-tested and replayed offline (offline.py
renders a scripted flight to a WAV with exactly this logic).

The scene fills an `AudioState` every frame from sim values and hands it to
`AudioEngine.update`. Nothing here imports the sim.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .. import config
from . import tuning


@dataclass
class AudioState:
    """A snapshot of the flight, in the audio module's own terms.

    The defaults describe "sitting quietly on the ground", which is also right
    for the build scene: `AudioEngine.update(dt, AudioState())` gives a faint pad.
    """

    throttle: float = 0.0              # 0..1, what the engines are actually doing (0 when out of fuel)
    air: float = 1.0                   # 0..1, local air density as a fraction of the home world at ground level
    dynamic_pressure: float = 0.0      # 0..1, aerodynamic pressure where 1.0 is a hard push (full wind)
    speed: float = 0.0                 # m/s (reserved; not used by the current gain laws)
    altitude: float = 0.0              # metres above the terrain below
    vertical_speed: float = 0.0        # m/s, positive is up
    landed: bool = True
    # Metres the periapsis sits above the atmosphere top (or above the terrain on an
    # airless world). Negative while sub-orbital. None when it does not apply
    # (landed, crashed, in the builder): the orbit tones are then silent.
    periapsis_clearance: float | None = None
    warp: float = 1.0                  # time-warp multiplier
    paused: bool = False
    # Optional: the clearance (a positive number of metres) that counts as "far
    # below". Defaults to tuning.ORBIT_FAR_M; pass the body's radius to make the
    # interval mapping fit worlds of any size.
    clearance_scale: float | None = None

    @classmethod
    def from_flight(cls, *, throttle: float, air_density: float, dynamic_pressure: float, speed: float = 0.0,
                    altitude: float = 0.0, vertical_speed: float = 0.0, landed: bool = False,
                    periapsis_clearance: float | None = None, warp: float = 1.0, paused: bool = False,
                    clearance_scale: float | None = None) -> "AudioState":
        """Build a state from raw sim values.

        `air_density` is in kg/m^3 and `dynamic_pressure` in pascals; they are
        normalised here with tuning.AIR_REFERENCE_DENSITY and
        tuning.Q_REFERENCE_PA, so scenes need no audio constants of their own.
        """
        return cls(
            throttle=throttle,
            air=_unit(_num(air_density) / tuning.AIR_REFERENCE_DENSITY),
            dynamic_pressure=_unit(_num(dynamic_pressure) / tuning.Q_REFERENCE_PA),
            speed=speed, altitude=altitude, vertical_speed=vertical_speed, landed=landed,
            periapsis_clearance=periapsis_clearance, warp=warp, paused=paused, clearance_scale=clearance_scale,
        )


def _num(value: object, default: float = 0.0) -> float:
    """A finite float, or `default` for None / NaN / inf / junk."""
    try:
        x = float(value)        # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return x if math.isfinite(x) else default


def _unit(value: object, default: float = 0.0) -> float:
    return min(1.0, max(0.0, _num(value, default)))


def _smoothstep(lo: float, hi: float, x: float) -> float:
    if hi <= lo:
        return 1.0 if x >= hi else 0.0
    t = min(1.0, max(0.0, (x - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def _warp_duck_full() -> float:
    """The warp multiplier at which ducking is complete: the first on-rails level."""
    above = [w for w in config.WARP_LEVELS if w > config.PHYSICS_WARP_MAX]
    return float(min(above)) if above else float(max(config.WARP_LEVELS)) + 1.0


def orbit_position(clearance: float, scale: float | None = None) -> float:
    """Where along the interval list the orbit sits: 0.0 = first (uneasy) .. N-1 = the fifth."""
    far = scale if scale and scale > 0.0 else tuning.ORBIT_FAR_M
    u = min(1.0, max(0.0, 1.0 + clearance / far))
    return (u ** tuning.ORBIT_CURVE) * (len(tuning.ORBIT_INTERVALS) - 1)


class LayerMixer:
    """Turns AudioState into an eased gain (0..1) for every continuous layer."""

    def __init__(self) -> None:
        self.gains: dict[str, float] = {name: 0.0 for name in tuning.LAYERS}
        self._lead: dict[str, float] = {name: 0.0 for name in tuning.LAYERS}     # first smoothing stage
        self.duck: dict[str, float] = {"world": 1.0, "music": 1.0}
        self.resolved = False             # is the orbit currently "clear"?
        self.resolve_age = 0.0            # seconds since it resolved
        self.tick_due = False             # set by step() when the landing tick should sound
        self.tick_volume = 1.0
        self._tick_timer = 0.0

    def reset(self) -> None:
        """Drop every gain to zero (used after stop_all so layers fade back in)."""
        for name in self.gains:
            self.gains[name] = 0.0
            self._lead[name] = 0.0
        self.resolved = False
        self.resolve_age = 0.0
        self.tick_due = False
        self._tick_timer = 0.0

    # ------------------------------------------------------------------
    def targets(self, state: AudioState, dt: float = 0.0) -> dict[str, float]:
        """Un-eased, un-ducked gain per layer for this state. Advances the resolve timer by dt."""
        throttle = _unit(state.throttle)
        air = _unit(state.air, 1.0)
        out = {name: 0.0 for name in tuning.LAYERS}

        # Engine: one level, split between the open-air and the through-the-hull loop.
        level = throttle ** tuning.THROTTLE_CURVE if throttle > 1e-3 else 0.0
        openness = min(1.0, air / tuning.AIR_OPEN_FULL) ** tuning.AIR_OPEN_CURVE
        out["engine"] = level * math.sin(openness * math.pi / 2.0)
        out["engine_hull"] = level * math.cos(openness * math.pi / 2.0)

        out["wind"] = _unit(state.dynamic_pressure) ** tuning.WIND_CURVE

        thin = 1.0 - _smoothstep(tuning.PAD_AIR_LO, tuning.PAD_AIR_HI, air)
        out["pad"] = tuning.PAD_GROUND + (1.0 - tuning.PAD_GROUND) * thin

        self._orbit_targets(state, air, dt, out)
        return out

    def _orbit_targets(self, state: AudioState, air: float, dt: float, out: dict[str, float]) -> None:
        clearance = state.periapsis_clearance
        active = (tuning.ORBIT_RESOLVE_ENABLED and clearance is not None and not state.landed
                  and math.isfinite(_num(clearance, math.nan)))
        if not active:
            self.resolved = False
            self.resolve_age = 0.0
            return
        clearance = float(clearance)         # type: ignore[arg-type]
        if clearance >= 0.0:
            if not self.resolved:
                self.resolve_age = 0.0
            self.resolved = True
        elif clearance < -tuning.ORBIT_HYSTERESIS_M:
            self.resolved = False

        presence = 1.0 - _smoothstep(tuning.ORBIT_AIR_LO, tuning.ORBIT_AIR_HI, air)
        if self.resolved:
            self.resolve_age += dt
            settle = math.exp(-max(0.0, self.resolve_age - tuning.CHORD_HOLD_S) / tuning.CHORD_SETTLE_S)
            out["orbit_chord"] = presence * (tuning.CHORD_SUSTAIN + (1.0 - tuning.CHORD_SUSTAIN) * settle)
            return
        # Unresolved: the drone plus one or two neighbouring upper notes, equal-power cross-faded.
        presence *= _smoothstep(tuning.ORBIT_ALT_LO, tuning.ORBIT_ALT_HI, _num(state.altitude))
        out["orbit_root"] = presence
        position = orbit_position(clearance, state.clearance_scale)
        # Each interval has a plateau where it plays alone; neighbours only overlap in
        # a band ORBIT_BLEND wide around the halfway point. Two upper notes together
        # are a rougher cluster than either interval, so the overlap is kept short.
        # The two weights always add up to 1, and sin/cos keeps the loudness even.
        blend = max(1e-6, min(1.0, tuning.ORBIT_BLEND))
        for i, name in enumerate(tuning.ORBIT_UPPER_LAYERS):
            weight = min(1.0, max(0.0, (0.5 + 0.5 * blend - abs(position - i)) / blend))
            out[name] = presence * math.sin(weight * math.pi / 2.0)

    def _duck_targets(self, state: AudioState) -> dict[str, float]:
        if state.paused:
            return dict(tuning.DUCK_PAUSED)
        warp = max(1.0, _num(state.warp, 1.0))
        amount = min(1.0, math.log(warp) / math.log(_warp_duck_full()))
        return {group: 1.0 + (floor - 1.0) * amount for group, floor in tuning.DUCK_WARP.items()}

    def _update_tick(self, dt: float, state: AudioState) -> None:
        self.tick_due = False
        if not tuning.LANDING_TICK_ENABLED or state.paused or state.landed or _num(state.warp, 1.0) > 1.01:
            self._tick_timer = 0.0
            return
        altitude = _num(state.altitude)
        descent = -_num(state.vertical_speed)
        if descent < tuning.TICK_MIN_DESCENT or not (tuning.TICK_MIN_ALT < altitude < tuning.TICK_MAX_ALT):
            self._tick_timer = 0.0
            return
        time_to_impact = altitude / max(descent, 1e-6)
        if time_to_impact > tuning.TICK_MAX_TTI:
            self._tick_timer = 0.0
            return
        interval = min(tuning.TICK_MAX_INTERVAL,
                       max(tuning.TICK_MIN_INTERVAL, time_to_impact * tuning.TICK_INTERVAL_PER_TTI))
        self._tick_timer += dt
        if self._tick_timer >= interval:
            self._tick_timer = 0.0
            self.tick_due = True
            self.tick_volume = 0.5 + 0.5 * (1.0 - time_to_impact / tuning.TICK_MAX_TTI)

    # ------------------------------------------------------------------
    def step(self, dt: float, state: AudioState) -> dict[str, float]:
        """Advance by dt seconds and return the gain (0..1, before master volume) of every layer."""
        dt = min(0.25, max(0.0, _num(dt)))
        targets = self.targets(state, dt)
        for group, target in self._duck_targets(state).items():
            alpha = 1.0 - math.exp(-dt / tuning.DUCK_EASE_S[group])
            self.duck[group] += (target - self.duck[group]) * alpha
        out: dict[str, float] = {}
        for name in tuning.LAYERS:
            ease_key = "orbit_upper" if name.startswith("orbit_upper") else name
            attack, release = tuning.LAYER_EASE[ease_key]
            current = self.gains[name]
            target = targets[name]
            # Two one-pole stages in a row give an S-shaped fade that starts gently.
            # The mixer applies volume in steps, so a fade that leaps on its first
            # frame can be heard as a tick; this one cannot.
            alpha = 1.0 - math.exp(-dt / (0.5 * (attack if target > current else release)))
            lead = self._lead[name] + (target - self._lead[name]) * alpha
            current += (lead - current) * alpha
            if target == 0.0 and current < 1e-4 and lead < 1e-4:
                current = lead = 0.0
            self._lead[name] = lead
            self.gains[name] = current
            group = "world" if name in tuning.WORLD_LAYERS else "music"
            out[name] = min(1.0, max(0.0, current * self.duck[group] * tuning.LAYER_TRIM.get(name, 1.0)))
        self._update_tick(dt, state)
        return out
