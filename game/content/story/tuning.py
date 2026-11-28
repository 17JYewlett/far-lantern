"""Story mode's numbers: clocks, places, objective limits, the abort's timing, run-time budgets, the format.

Everything a designer might nudge while tuning the two stories lives here, not
inside the logic or the story modules (stories/). Values marked "first guess"
have not been flown by a person yet.

Units: metres, seconds, degrees Celsius. Angles are world angles in radians
(what `vessel.up_angle()` reports and `World.place_landed` takes).
"""
from __future__ import annotations

from dataclasses import dataclass

from game.sim.system_gen import MARS_BASE_ANGLE, PAD_ANGLE


@dataclass(frozen=True)
class Site:
    """A named place on a world's surface."""

    body: str            # body id, e.g. "tarn"
    angle: float         # world angle of the place, radians


# ==========================================================================
# The run-time rule (docs/DECISIONS.md, entry 33)
# ==========================================================================
RUN_TIME_MAX_S = 300.0             # every story, played start to finish by someone new, in at most 5 minutes
RUN_TIME_S: dict[str, float] = {   # the run time the story picker shows
    "frost_morning": 270.0,        # typical first run about 4:00 to 4:30
    "red_dust": 240.0,             # typical first run about 3:45
}

# ==========================================================================
# The clocks (clock.py). Spent by scenes and flights alike; time warp spends them.
# ==========================================================================
CLOCK_S: dict[str, float] = {      # DAWN IN 03:45, STORM IN 04:30 (2026-11-27: the whole run, failures included, must stay near 5 minutes;
    "frost_morning": 225.0,        # the dawn clock only bounds the time to the meeting, and about 100 s of launch, ending and card follow it;
    "red_dust": 270.0,             # the storm clock leaves room for one missed landing before the snug ending)
}
CLOCK_WARN_S: dict[str, float] = {     # seconds left when the clock decal turns to its warning state
    "frost_morning": 60.0,             # a round minute, so the radio can say it
    "red_dust": 60.0,
}
CLOCK_DANGER_S: dict[str, float] = {   # seconds left when it turns to danger (the hot red)
    "frost_morning": 30.0,
    "red_dust": 30.0,
}

# ==========================================================================
# Frost Morning
# ==========================================================================
FROST_SITES: dict[str, Site] = {
    "pad": Site("tarn", PAD_ANGLE),
}
# Beat 2, Cold Soak: carry the sample canister above the air, open the parachute, land it home.
HOME_RADIUS_M = 200.0              # the canister comes down this close to the pad (along the ground)
HOME_MAX_TOUCHDOWN = 6.0           # m/s, the sim's touchdown speed (along the ground normal)
# Beat 4b, the dawn launch: the joint leaks, the escape tower pulls the crew pod clear.
SEAL_LEAK_AFTER_LIFTOFF_S = 2.0    # the sim measured T+6 as too high for a clean abort (pod thrown to 800 m); T+2 lands in 25-32 s
ABORT_WINDOW_S = 3.0               # docs/THEME.md: "about three seconds" to fire the tower after the leak
POD_MAX_TOUCHDOWN = 6.0            # m/s under the parachute
RETRY_REWIND_S = 10.0              # a missed abort restarts this long before liftoff
HINT_AFTER_MISSES = 2              # the kind hint gets more specific after this many misses

# Launch-morning air at the pad, for Gauge's readout and the chart's forecast marker.
# Colder than any flight on the chart; the afternoon is inside the range the boosters have flown.
LAUNCH_AIR_C: dict[str, float] = {
    "night": -6.0,
    "dawn": -4.0,
    "day": 9.0,
    "afternoon": 13.0,
}
# The chart (evidence.py)
CHART_TEMP_RANGE_C = (-6.0, 30.0)  # x axis; wide enough to show tomorrow's dawn beside the flights
DAMAGE_MAX = 3                     # y axis: 0 clean .. 3 badly scorched (text.DAMAGE_LABELS)
DAMAGED_CHART_UP_TO = 8            # the records' damaged-only chart was drawn after this flight

# ==========================================================================
# Red Dust (the sim's "red_dust" system: see stories/red_dust.py)
# ==========================================================================
RED_SITES: dict[str, Site] = {
    "base": Site("mars", MARS_BASE_ANGLE),     # the system's "base" site, where the lander lands and launches
}
DESCENT_ORBIT_ALT_M: float | None = None   # beat 2 starts in this orbit (None: the body's low orbit)
BASE_RADIUS_M = 100.0              # land this close to the base (along the ground)
BASE_MAX_TOUCHDOWN = 5.0           # m/s
NEAR_BASE_M = 600.0                # "near:base" fires within this ground distance ...
NEAR_BASE_ALT_M = 400.0            # ... and below this height above the ground
CLIMB_FUEL = 0.7                   # the climb home starts with the tanks this full (the base tops them up; R too).
                                   # The autopilot reaches orbit in 22 s with 0.41 left; full tanks made it 39 s
EARTH_LATE_AFTER_START_S = 25.0    # Mission's first late message, seconds into the descent
EARTH_LATE_AFTER_LIFTOFF_S = 10.0  # and its second, seconds after the climb home lifts off

# ==========================================================================
# Run-time budgets per beat, seconds (docs/STORY.md, the beat tables)
# ==========================================================================
BEAT_BUDGET_S: dict[str, dict[str, float]] = {
    "frost_morning": {
        "shop": 40.0, "cold_soak": 90.0, "too_late": 15.0, "meeting": 60.0,
        "held": 15.0, "afternoon_launch": 30.0, "launched": 15.0, "dawn_launch": 30.0,
        "ending_held": 20.0, "ending_pulled_away": 20.0, "credits": 20.0, "card": 10.0,
    },
    "red_dust": {
        "call": 30.0, "down": 90.0, "boarding": 15.0, "up": 60.0,
        "ending_rescued": 20.0, "ending_snug": 20.0, "card": 10.0,
    },
}

# Reading-time estimate the lint compares with a scene's budget (its longest path).
READ_LINE_BASE_S = 1.0             # each spoken line: a beat to notice it
READ_CHARS_PER_S = 20.0            # plus its text at this pace (it types out, then is read)
READ_MENU_S = 3.0                  # each menu: reading the choices and picking
READ_TITLE_S = 2.0                 # a title card
READ_DEMO_S = 3.0                  # a small animation
READ_SHOW_S = 2.0                  # an evidence item put on screen
BUDGET_SLACK = 1.25                # a scene may read this much over its budget before the lint complains

# ==========================================================================
# The script format (script.py, runner.py, lint.py)
# ==========================================================================
LINE_MAX_CHARS = 140               # a spoken line's text
RADIO_LINE_MAX_CHARS = 72          # a radio line ("under about 60": the pilot is flying)
CHOICE_MAX_CHARS = 60              # a choice's text
WAIT_MAX_S = 10.0                  # the longest @wait
RUNNER_MAX_JUMPS = 1000            # jumps in a row with no line or menu before the runner calls it a loop
LINT_MAX_STATES = 20000            # how many meeting paths the lint explores before it gives up
