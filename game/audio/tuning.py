"""Tunables and data tables for the audio module.

Everything a designer might want to nudge lives here: levels, pitches, easing
times, the orbit-resolve mapping and the feature switches. The synthesis code in
loops.py / oneshots.py and the gain logic in mixing.py only read these values.

The five headline knobs (master volume, the two feature switches, the root
note and the orbit distance scale) are defined in the "Audio" section at the
end of game/config.py and only mirrored here. Change those there.

Levels are linear amplitude, where 1.0 is digital full scale. Every clip is
rendered AT ITS MIX LEVEL (a quiet pad is stored quiet), so a layer at gain 1.0
uses the mixer channel's whole 0..128 volume range and fades stay smooth.

Nobody has listened to these sounds yet: they were tuned by numbers and
spectrograms (see tools/audio_check.py). Expect to adjust levels after the
first human listening pass. That is what this file is for.
"""
from __future__ import annotations

from .. import config

# --------------------------------------------------------------------------
# Mixer
# --------------------------------------------------------------------------
SAMPLE_RATE = 44100
SAMPLE_SIZE = -16             # signed 16-bit
CHANNELS = 2
BUFFER = 512                  # about 12 ms of latency
MASTER_VOLUME: float = getattr(config, "AUDIO_MASTER_VOLUME", 0.6)      # default master, 0..1
MASTER_EASE_S = 0.08          # set_master() glides over about this long, so a volume slider cannot click
ONESHOT_CHANNELS = 12         # simultaneous one-shots before the oldest is reused
ONESHOT_MIN_GAP_S = 0.04      # the same name will not retrigger faster than this
STOP_FADE_MS = 250            # stop_all() fades instead of cutting

# --------------------------------------------------------------------------
# Feature switches (set a layer's trim to 0.0 to remove it from the mix)
# --------------------------------------------------------------------------
ORBIT_RESOLVE_ENABLED: bool = getattr(config, "AUDIO_ORBIT_RESOLVE", True)   # "the orbit is the instrument"
LANDING_TICK_ENABLED: bool = getattr(config, "AUDIO_LANDING_TICK", False)    # optional extra, off by default

# --------------------------------------------------------------------------
# Pitch
# --------------------------------------------------------------------------
SEED = 2026                   # the bank is deterministic for a given seed and sample rate
ROOT_HZ: float = getattr(config, "AUDIO_ROOT_HZ", 155.56)   # set in config: E flat 3, the music's key (was D3)

# The upper note of each pre-rendered two-note interval, as a ratio to the root.
# Ordered from "periapsis far below the atmosphere top" (close, uneasy) to "at
# the atmosphere top" (a clean fifth). The resolved major chord comes after.
ORBIT_INTERVALS: tuple[tuple[str, float], ...] = (
    ("minor second", 16 / 15),
    ("major second", 9 / 8),
    ("minor third", 6 / 5),
    ("fourth", 4 / 3),
    ("fifth", 3 / 2),
)

# --------------------------------------------------------------------------
# Layers (one looping mixer channel each, in this order)
# --------------------------------------------------------------------------
ORBIT_UPPER_LAYERS: tuple[str, ...] = tuple(f"orbit_upper_{i}" for i in range(len(ORBIT_INTERVALS)))
LAYERS: tuple[str, ...] = (
    "engine",        # open-air rumble
    "engine_hull",   # the same engine heard through the hull, for thin air and vacuum
    "wind",          # aerodynamic rush
    "pad",           # quiet warm ambience
    "orbit_root",    # drone under the intervals
    *ORBIT_UPPER_LAYERS,
    "orbit_chord",   # the resolved major chord
)
WORLD_LAYERS: frozenset[str] = frozenset({"engine", "engine_hull", "wind"})   # everything else is "music"

# Loop length in samples is 2 ** this (2**18 is 5.9 s, 2**19 is 11.9 s at 44.1 kHz).
LOOP_LENGTH_POW2: dict[str, int] = {
    "engine": 18, "engine_hull": 18, "wind": 19, "pad": 19,
    "orbit_root": 18, "orbit_upper": 18, "orbit_chord": 19,
}

# RMS level of each loop at layer gain 1.0, before the master volume.
LOOP_RMS: dict[str, float] = {
    "engine": 0.170,
    "engine_hull": 0.120,
    "wind": 0.100,
    "pad": 0.042,
    "orbit_root": 0.045,
    "orbit_upper": 0.040,
    "orbit_chord": 0.070,
}
LOOP_CEILING = 0.92           # soft limiter ceiling for loops

# Extra per-layer multiplier applied at run time (0.0 mutes a layer).
LAYER_TRIM: dict[str, float] = {name: 1.0 for name in LAYERS}

# Volume easing per layer: (attack seconds, release seconds). Roughly the time to
# cover two thirds of a change; the fade is S-shaped (see LayerMixer.step).
LAYER_EASE: dict[str, tuple[float, float]] = {
    "engine": (0.12, 0.25),
    "engine_hull": (0.14, 0.30),
    "wind": (0.25, 0.50),
    "pad": (1.5, 1.5),
    "orbit_root": (1.2, 1.6),
    "orbit_upper": (0.45, 0.60),
    "orbit_chord": (1.0, 2.0),
}

# --------------------------------------------------------------------------
# Normalising raw sim values (used by AudioState.from_flight)
# --------------------------------------------------------------------------
AIR_REFERENCE_DENSITY = 1.2   # kg/m^3 that counts as air = 1.0 (the home world at ground level)
Q_REFERENCE_PA = 150.0        # dynamic pressure that counts as 1.0. A normal ascent from the home world
                              # peaks near 70 Pa (a moderate wind); a fast re-entry goes well past 150.

# --------------------------------------------------------------------------
# Gain laws
# --------------------------------------------------------------------------
THROTTLE_CURVE = 0.7          # engine gain = throttle ** this (below 1 keeps low throttle audible)
AIR_OPEN_FULL = 0.5           # air-density fraction at and above which the engine is fully "open air"
AIR_OPEN_CURVE = 0.7          # shape of the open-air / hull cross-fade
WIND_CURVE = 0.7              # wind gain = dynamic_pressure ** this

PAD_GROUND = 0.3              # pad gain in thick air (it is always faintly there)
PAD_AIR_LO = 0.05             # at or below this air density the pad is at full level
PAD_AIR_HI = 0.70             # at or above this it is at PAD_GROUND

# Orbit resolve. periapsis_clearance is metres above the atmosphere top (or the
# terrain on an airless world); negative while sub-orbital.
ORBIT_FAR_M: float = getattr(config, "AUDIO_ORBIT_FAR_M", 1000.0)   # at -ORBIT_FAR_M or lower: the first interval
ORBIT_CURVE = 1.0             # above 1 lingers on the uneasy end, below 1 hurries toward the fifth
ORBIT_BLEND = 0.3             # share of each step spent cross-fading to the next interval (1 = always blending)
ORBIT_HYSTERESIS_M = 15.0     # once resolved, clearance must fall this far below zero to un-resolve
ORBIT_AIR_LO = 0.10           # the tones are fully present at or below this air density...
ORBIT_AIR_HI = 0.55           # ...and silent at or above this one (the engine owns the launch)
ORBIT_ALT_LO = 20.0           # the uneasy intervals fade out near the ground (metres), so a
ORBIT_ALT_HI = 120.0          # landing approach is not scored with dissonance
CHORD_HOLD_S = 2.5            # the resolved chord stays at full level this long...
CHORD_SETTLE_S = 5.0          # ...then settles with this time constant...
CHORD_SUSTAIN = 0.45          # ...to this fraction, where it stays while the orbit is clear

# Ducking. Each value multiplies the group's gain; one-shots are never ducked.
DUCK_PAUSED: dict[str, float] = {"world": 0.0, "music": 0.35}
DUCK_WARP: dict[str, float] = {"world": 0.1, "music": 0.6}    # reached at the first on-rails warp level
# Seconds to ease into and out of a duck. Noise hides volume steps, so the world
# layers can move fast; the pure tones of the music need a slower hand.
DUCK_EASE_S: dict[str, float] = {"world": 0.15, "music": 0.4}

# Optional landing tick (only when LANDING_TICK_ENABLED).
TICK_MAX_ALT = 150.0          # metres above the terrain
TICK_MIN_ALT = 1.5
TICK_MIN_DESCENT = 1.0        # m/s downward before it starts
TICK_MAX_TTI = 12.0           # seconds to impact at which ticking begins
TICK_INTERVAL_PER_TTI = 0.12  # seconds between ticks per second of time to impact
TICK_MIN_INTERVAL = 0.09
TICK_MAX_INTERVAL = 0.9

# --------------------------------------------------------------------------
# One-shots: peak level of each at play(volume=1.0), before the master volume
# --------------------------------------------------------------------------
ONESHOT_PEAK: dict[str, float] = {
    "click": 0.22,
    "place": 0.38,
    "remove": 0.32,
    "error": 0.22,
    "launch": 0.75,
    "stage": 0.50,
    "booster_drop": 0.45,
    "touchdown_soft": 0.42,
    "touchdown_hard": 0.60,
    "crash": 0.72,
    "awaken": 0.50,
    "toast": 0.28,
    "relight": 0.45,
    # extras beyond the required list
    "snuff": 0.30,            # the flame going out: a small "pfft"
    "tick": 0.14,             # the landing tick
    "rumble": 0.72,           # Warm Ground's volcano waking (game/scenes/eruption_flight.py, story_stage.py)
    # the parachute, the escape tower, a dry tank and a leak (oneshots_flight.py; flight_effects.EventReactions)
    "chute_open": 0.45,       # a canopy catching the air
    "escape_fire": 0.65,      # the escape motor firing
    "escape_jettison": 0.35,  # the spent tower letting go
    "fuel_out": 0.35,         # an engine running dry: three dull pops
    "leak": 0.30,             # Frost Morning's seal leak: a hiss that grows to the break-up
}

# Lengths of the flight one-shots that follow the sim (seconds). game/audio reads only game.config, so the escape
# tower's burn is copied here from its part row (game/sim/parts.py escape_burn, 1.5 s; tests/test_audio_bank.py
# checks the two agree); the leak follows config.
ESCAPE_RUSH_S = 1.5
LEAK_RAMP_S: float = getattr(config, "SIM_LEAK_RAMP_S", 1.0)                  # the hiss grows as the leak does
LEAK_S: float = min(3.9, getattr(config, "SIM_LEAK_BREAKUP_S", 3.5) + 0.1)    # ...to the break-up (one-shots <= 4 s)

# A suggested default mapping from sim event kinds to one-shot names, used by
# AudioEngine.play_event(). Scenes are free to ignore it and call play().
EVENT_SOUNDS: dict[str, str] = {
    "liftoff": "launch",
    "staged": "stage",
    "booster_dropped": "booster_drop",
    "landed": "touchdown_soft",
    "crash": "crash",
    "part_destroyed": "touchdown_hard",
    "tipped_over": "touchdown_hard",
    "chute_open": "chute_open",
    "escape_fired": "escape_fire",
    "escape_jettisoned": "escape_jettison",
    "fuel_out": "fuel_out",
    "failure": "leak",
}
