"""Every short label the player reads in story mode (the dialogue itself lives in scripts/).

Story mode keeps its words beside its scripts instead of in
game/content/strings.py, so a writer can work on a whole story in one folder
(docs/DECISIONS.md, entry 35). Story titles and blurbs, the clock's labels,
quest and objective labels, evidence names, the chart's axes, failure hints,
endings and the cast's names are here.

Tone: cozy and wondrous, warm, short. British spelling. `{name}` fields are
filled with str.format by the code that shows them (numbers come from
tuning.py, so a label never disagrees with the rule it describes).
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# The story picker (stories.listing())
# --------------------------------------------------------------------------
STORY_TITLES: dict[str, str] = {
    "frost_morning": "Frost Morning",
    "red_dust": "Red Dust",
}
STORY_BLURBS: dict[str, str] = {
    "frost_morning": "Race a frozen dawn to stop a launch that is in too much of a hurry.",
    "red_dust": "Mars, 2042. Bring three people home before the dust storm.",
}
RUN_TIME_LABEL = "About {minutes} min"
BEST_TIME_LABEL = "Best {time}"
NO_BEST_LABEL = "Not flown yet"
ENDING_REACHED_LABEL = "Ending: {title}"

# --------------------------------------------------------------------------
# The clock (clock.py): the stencil decal top right
# --------------------------------------------------------------------------
CLOCK_LABELS: dict[str, str] = {
    "frost_morning": "DAWN IN",
    "red_dust": "STORM IN",
}
CLOCK_OUT_LABELS: dict[str, str] = {          # once it has run out
    "frost_morning": "DAWN",
    "red_dust": "STORM",
}
CLOCK_READOUT = "{m:02d}:{s:02d}"             # minutes and seconds left, rounded up

# --------------------------------------------------------------------------
# The cast (keys are the scripts' speaker names; see cast.py and stories/)
# --------------------------------------------------------------------------
CAST_NAMES: dict[str, dict[str, str]] = {
    "frost_morning": {
        "YOU": "You",
        "TALLOW": "Tallow",
        "SCONCE": "Director Sconce",
        "VOTIVE": "Captain Votive",
        "GAUGE": "Gauge",
        "NARRATOR": "",                       # scene-setting text has no name plate
    },
    "red_dust": {
        "YOU": "You",
        "RHEE": "Commander Rhee",
        "JUNO": "Juno",
        "PIP": "Pip",
        "MISSION": "Mission",
        "NARRATOR": "",
    },
}
CAST_ROLES: dict[str, dict[str, str]] = {
    "frost_morning": {
        "YOU": "Apprentice, booster shop",
        "TALLOW": "Seal engineer",
        "SCONCE": "Launch director",
        "VOTIVE": "Captain of the Long Lantern",
        "GAUGE": "Keeper of the weather",
        "NARRATOR": "",
    },
    "red_dust": {
        "YOU": "Pilot, rescue lander",
        "RHEE": "Base commander",
        "JUNO": "Base engineer",
        "PIP": "Scientist, first time off Earth",
        "MISSION": "Earth, twenty minutes behind",
        "NARRATOR": "",
    },
}

# --------------------------------------------------------------------------
# Quests (the flights) and their objectives
# --------------------------------------------------------------------------
QUEST_TITLES: dict[str, str] = {
    "cold_soak": "Cold Soak",
    "afternoon_launch": "The Afternoon Launch",
    "dawn_launch": "The Dawn Launch",
    "down": "Down",
    "up": "Up",
}
QUEST_TEACHES: dict[str, str] = {
    "cold_soak": "Take a seal up into the freezing night and bring it home.",
    "afternoon_launch": "They waited. Watch the Long Lantern climb in the sun.",
    "dawn_launch": "Watch the booster. If the seal goes, pull the crew clear.",
    "down": "Leave orbit and land beside the base.",
    "up": "Everyone aboard. Back to orbit before the storm.",
}

# Objective labels, keyed "<quest>.<objective>" (stories/). Numbers come from tuning.py.
OBJECTIVES: dict[str, str] = {
    "cold_soak.above_air": "Carry the seal above the air",
    "cold_soak.chute": "Open the parachute",
    "cold_soak.home": "Land within {radius:.0f} m of the pad, slower than {speed:.0f} m/s",
    "afternoon_launch.orbit": "Watch the Long Lantern reach orbit",   # the crew's autopilot flies it
    "dawn_launch.abort": "Fire the escape tower",
    "dawn_launch.chute": "Open the parachute",
    "dawn_launch.pod_down": "Land the crew pod slower than {speed:.0f} m/s",
    "down.land": "Land within {radius:.0f} m of the base, slower than {speed:.0f} m/s",
    "up.orbit": "Climb back to orbit",
}

# Kind hints when a flight does not work out, by failure reason (quests.FAIL_REASONS).
FAIL_HINTS: dict[str, str] = {
    "crashed": "A puff of smoke, and nobody hurt. Strike a match and try again.",
    "part_lost": "The canister broke on touchdown. Press C sooner for a softer landing.",
    "off_target": "A lovely landing, just somewhere else. The line shows where you will come down.",
    "too_fast": "Down, but a little hard. Press C sooner, so the parachute opens higher up.",
    "landed_early": "Back down before every step was ticked. The numbered list shows what is left.",
    "missed": "Ten seconds back, and a second go. Watch the side of the booster.",
}
# A quest's own hint for a reason, where the general one above would be wrong (Red Dust has no canister).
QUEST_FAIL_HINTS: dict[str, dict[str, str]] = {
    "down": {"part_lost": "That bump knocked the engine off. Start braking sooner: Z is full power."},
    "up": {"part_lost": "She tipped and lost her engine. Lean over gently: tap A or D, a little at a time."},
}
FAIL_HINT_AGAIN = "When the plume shows, press E straight away. You have about three seconds."
COUNTDOWN_LABEL = "T-"             # the launch countdown on the clock decal before a story liftoff
SKIP_LABEL = "Go on without it"               # leave a skippable flight unfinished (flow outcome "skipped")
RETRY_LABEL = "Fly it again"

# --------------------------------------------------------------------------
# Endings and the story card
# --------------------------------------------------------------------------
ENDING_TITLES: dict[str, str] = {
    "held": "Held",
    "pulled_away": "Pulled Away",
    "rescued": "Rescued",
    "snug": "Snug",
}
ENDING_LINES: dict[str, str] = {
    "held": "They waited for the afternoon. The Long Lantern flew in the sun.",
    "pulled_away": "They flew at dawn. You pulled them clear, and everyone came home.",
    "rescued": "Up and away before the storm. Three people going home.",
    "snug": "The storm came first. You rode it out together, snug, and flew when it cleared.",
}
ENDING_CARD = "Your ending: {title}"
CARD_TIME_LABEL = "Time {time}"
CARD_BEST_LABEL = "Best {time}"
CARD_NEW_BEST = "New best"

# The stories' own rockets, by game.sim.mission_designs() id (stories/, Flight.design).
DESIGN_NAMES: dict[str, str] = {
    "cold_soak": "Sample Kettle",
    "long_lantern": "Long Lantern",
    "red_dust_lander": "Second Wind",
}

# --------------------------------------------------------------------------
# Places (stories/, Story.sites)
# --------------------------------------------------------------------------
SITE_NAMES: dict[str, str] = {
    "pad": "The pad",
    "base": "The base",
}

# --------------------------------------------------------------------------
# Evidence (evidence.py)
# --------------------------------------------------------------------------
EVIDENCE_BOARD_TITLE = "Evidence"
EVIDENCE_TITLES: dict[str, str] = {
    "stiff_seal": "The stiff seal",
    "chart_damaged": "Chart of the damaged flights",
    "chart_all": "Chart of every flight",
}
EVIDENCE_LINES: dict[str, str] = {
    "stiff_seal": "One trip above the air, and it no longer springs back.",
    "chart_damaged": "Only the flights that came back sooty. The dots wander about.",
    "chart_all": "Every flight, warm and cold. The cold ones are all at the top.",
}

# --------------------------------------------------------------------------
# The chart (evidence.FLIGHTS)
# --------------------------------------------------------------------------
CHART_TITLE_DAMAGED = "Seal damage, damaged flights only"
CHART_TITLE_ALL = "Seal damage, every flight"
CHART_X_LABEL = "Launch morning (°C)"
CHART_Y_LABEL = "Seal damage"
CHART_FORECAST_LABEL = "Tomorrow at dawn"
CHART_FLIGHT_LABEL = "Flight {n}"
DAMAGE_LABELS: tuple[str, ...] = ("Clean", "Sooty", "Scorched", "Badly scorched")
