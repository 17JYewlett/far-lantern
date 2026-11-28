"""Tunable numbers for the hook (the content layer's data table).

Everything a designer might want to nudge about the waking worlds and the
lantern flame lives here, not inside the logic. The two on/off switches are in
game/config.py (HOOK_AWAKEN, HOOK_LANTERN).
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# Waking worlds (discoveries.py)
# --------------------------------------------------------------------------
AWAKEN_SECONDS = 4.5          # how long a world takes to bloom from dormant to fully awake
AWAKEN_ECHO_DELAY = 1.6       # seconds before a moon's waking spreads to a giant that cannot be landed on
AWAKEN_EMISSIVE = {           # visual kind -> emissive_strength the world ends up with once awake
    "dark": 2.6,              # the unlit world only shows its veins after it wakes
    "moon": 1.6,              # a woken moon lights warm veins on its night side (colour and style: game/visuals.py)
}

# --------------------------------------------------------------------------
# The lantern flame (lantern.py). Lengths are fractions of the jar's inner
# rectangle (Hud.lantern_rect), so the flame scales with the window.
# --------------------------------------------------------------------------
LANTERN_CAPACITY = 384        # particles in the flame's pool
LANTERN_RATE = 240.0          # flame particles per second
LANTERN_HEIGHT = 0.78         # flame height at rest on the home world, as a fraction of the jar height
LANTERN_WIDTH = 0.20          # particle radius at the base, as a fraction of the jar width
LANTERN_BASE = 0.86           # where the wick sits, as a fraction of the jar height from its top
LANTERN_HDR = 2.4             # brightness multiplier (above 1 feeds the bloom)

LANTERN_FELT_TAU = 0.12       # seconds: low-pass on the felt acceleration (the lean)
LANTERN_CALM_TAU = 0.35       # seconds: how fast the flame rounds into a sphere (about one second to settle)
LANTERN_CALM_G = (0.03, 0.10) # felt acceleration, in home gravities: fully calm below the first, a normal flame above
                              # the second (the smallest moon is 0.11, so standing on any world gives a real flame)
LANTERN_LEAN_GAIN = 0.75      # radians of lean per home gravity of sideways acceleration
LANTERN_LEAN_MAX = 1.15       # radians
LANTERN_SQUASH = 0.85         # how much a hard burn flattens the flame (0 = not at all)

LANTERN_DANGER_TAU = 0.45     # seconds: low-pass on the danger score
LANTERN_DANGER_SHRINK = 0.5   # at full danger the flame is this much smaller
LANTERN_SPIN_RANGE = (1.2, 4.0)       # rad/s: spin that starts to worry the flame, spin that terrifies it
LANTERN_FUEL_RANGE = (0.18, 0.02)     # stage fuel fraction: starts to worry, fully worried
LANTERN_FUEL_WEIGHT = 0.55            # low fuel alone never pushes danger above this
LANTERN_BRAKE_RANGE = (0.45, 1.05)    # needed braking / available braking: starts to worry, too late
LANTERN_IMPACT_SECONDS = (7.0, 1.5)   # with no engine to brake with: seconds to the ground, worry .. terror
LANTERN_BACKDROP_ALPHA = 0.42         # darkness painted behind the flame so it reads against a bright sky

# --------------------------------------------------------------------------
# The flight report (report.py). Thresholds the cause rules use. The wording
# is in strings.py; the order of the rules is in report.py.
# --------------------------------------------------------------------------
REPORT_BUFFER_SECONDS = 10.0  # how much telemetry the recorder remembers
REPORT_SAMPLE_INTERVAL = 0.1  # seconds of flight time between remembered samples
REPORT_LATE_SECONDS = 2.0     # "at the end" means the last this-many seconds before the ground
REPORT_IMPACT_SECONDS = 3.0   # a crash this soon after the first knock is one event: judge the moment before it

REPORT_SPIN = 2.5             # rad/s: spinning faster than this while airborne is a tumble
REPORT_DIVE_TILT_DEG = 100.0  # nose this far from straight up counts as pointing at the ground
REPORT_DIVE_FRACTION = 0.5    # ... for at least this share of the last seconds, with the engine lit
REPORT_BURNING = 0.3          # mean throttle above this counts as "the engine was on"
REPORT_COASTING = 0.08        # mean throttle below this counts as "the engine was off"
REPORT_PAD_SECONDS = 8.0      # a flight shorter than this (or lower than the next number) never really left
REPORT_PAD_HEIGHT = 40.0      # metres
REPORT_SIDEWAYS_TILT_DEG = 35.0   # touched down leaning more than this ...
REPORT_SIDEWAYS_SPEED = 15.0      # ... and slower than this: it was nearly a landing, lying down
REPORT_SKID_SPEED = 6.0       # m/s of sideways speed at the ground before it can be the cause ...
REPORT_SKID_RATIO = 1.5       # ... and it must be this many times the downward speed
REPORT_DRY_FUEL = 0.03        # stage fuel fraction at or below this is an empty tank
REPORT_RECORD_MIN = 20.0      # metres: height records below this are not worth a line
REPORT_RECORD_MARGIN = 5.0    # metres a new record must beat the old one by
REPORT_MAX_FIRSTS = 4         # the card has room for this many "firsts" lines; the most recent are kept

# --------------------------------------------------------------------------
# Be Fast: free-flight goals (goals.py). A goal's time is sim seconds from the
# liftoff off the home pad to the goal; time warp counts. The wording is in
# strings.py ("Be Fast"); the switch is config.FLIGHT_CLOCK.
#
# Measured on 2026-11-27 (seed config.DEFAULT_SEED) with the sim's own
# autopilots, flown the way tools/sim_report.py --fly flies them; the times are
# the goal's event after liftoff:
#   orbit       GravityTurnAutopilot to 200 m. Starter 37.1 s (default turn), 17.3 s (steep, turn_end=105);
#               Hopper 38.6 / 18.1 s; Explorer 17.5 / 14.2 s
#   home        straight up to a 170 m high point, engine off, then LandingAutopilot:
#               Starter 23.2 s (1 m from the pad), Hopper 23.7 s, Explorer 41.9 s (38 m away)
#   land_moon   Explorer, TransferAutopilot (Hohmann) then LandingAutopilot: 1025 s (955 s after a steep
#               climb); a faster arc (a prograde burn to 124 m/s from the 200 m orbit): 621 s
#               (was land_nib: Earth and the Moon kept the old home world's and moon's numbers and ground)
# and on 2026-11-28, when the worlds took real names:
#   land_mars   Explorer, interplanetary.fly_interplanetary then LandingAutopilot (game/sim/interplanetary.py):
#               the half-ellipse 34561 s (35851 s after a steep climb); a faster arc (its far side 15 % past
#               Mars's orbit) 26053 s. The first window opens about 1300 s into a new flight
#               (system_gen.MARS_PHASE_DEG); the next is a day later (wait for it on the pad, under warp)
# Real seconds for those runs, coasting at the warp a player would use (10x while waiting in orbit, the top
# warp out to a moon, 10x on the fall): orbit 15-39, home 23-42, the Moon 79-90; Mars about a minute and a
# half, worked out from its legs (100x to the window, the top warp across and down to the air). A first-time player takes two or three times as
# long, so every goal fits the 4 to 5 minute run-through.
# --------------------------------------------------------------------------
GOAL_TIMES: dict[str, tuple[float, float, float]] = {
    # goal id: (par, tier 2 mark, tier 3 mark). Tier 1 is "at or under par".
    "orbit": (60.0, 40.0, 25.0),          # par 1.6x the gentle autopilot; 2 is about it; 3 needs a steep climb
    "home": (60.0, 40.0, 30.0),           # par 2.6x the autopilot (a hand-flown landing is careful); 3 is it +30 %
    "land_moon": (1200.0, 900.0, 720.0),  # par: Hohmann autopilot +17 %; 3: the faster arc +16 %
    "land_mars": (43200.0, 32400.0, 28800.0),   # 12, 9 and 8 hours. par: the half-ellipse +25 % (the steep
                                                # climb's +20 %); 2: a little better than it; 3: the faster arc +11 %
}
GOAL_HOME_RADIUS_M = 100.0    # "home again": come to rest this close to the pad, along the ground
GOAL_BEST_MARGIN = 0.05       # seconds a new best must beat the old one by (no "new best" for a rounding error)
GOAL_TOAST_SECONDS = 5.0      # how long the "made it" toast stays up

# --------------------------------------------------------------------------
# Be Fast: the candle (lantern.py). The candle burns down with the clock: with
# time against par in free flight, with a story's countdown in story mode.
# Heights are fractions of the jar's inner rectangle (Hud.lantern_rect) from its top.
# --------------------------------------------------------------------------
CANDLE_BURN_PARS = 2.0        # free flight: the candle is down to its ember after this many pars ...
CANDLE_EMBER = 0.08           # ... and this much is left then and ever after (never fully out in free flight)
CANDLE_WICK_FULL = 0.60       # where the wick of a full candle sits
CANDLE_WICK_EMPTY = 0.90      # where it sits when the candle has burnt right down
CANDLE_FLAME_FULL = 0.62      # flame size on a full candle, as a fraction of the plain flame (LANTERN_HEIGHT)
CANDLE_FLAME_EMBER = 0.30     # flame size on a candle burnt right down
CANDLE_BALL_LIFT = 0.24       # the free-fall sphere's centre sits this far above the wick (times the flame size)
