"""Every short label the player reads in story mode (the dialogue itself lives in scripts/).

Story mode keeps its words beside its scripts instead of in
game/content/strings.py, so a writer can work on a whole story in one folder
(docs/DECISIONS.md, entry 35). Story titles and blurbs, the clock's labels,
quest and objective labels, evidence names, the chart's axes, failure hints,
endings and the cast's names are here.

Tone: cozy and wondrous, warm, short. British spelling. `{name}` fields are
filled with str.format by the code that shows them (numbers come from
tuning.py, so a label never disagrees with the rule it describes).

A key is written as a key word, `{key:ACTION}` (game/content/key_words.py), so
the line says the key of the device in use: "{key:parachute} for the chute" is
"C for the chute" on the keyboard and "D-pad down for the chute" on a pad. In
OBJECTIVES, which are str.format templates, it is doubled: `{{key:throttle_up}}`.
The key caps in CALLOUTS stay plain keys (the scene swaps in the device's).
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# The story picker (stories.listing())
# --------------------------------------------------------------------------
STORY_TITLES: dict[str, str] = {
    "frost_morning": "Frost Morning",
    "red_dust": "Red Dust",
    "round_before_tea": "Round Before Tea",
    "io_eruption": "Warm Ground",
}
STORY_BLURBS: dict[str, str] = {
    "frost_morning": "Race a frozen dawn to stop a launch that is in too much of a hurry.",
    "red_dust": "Mars, 2042. Bring three people home before the dust storm.",
    "round_before_tea": "Your first flight, by radio. Once round Earth and home before tea.",
    "io_eruption": "Io, 2071. A volcano is waking. Lift three people out before it does.",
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
    "round_before_tea": "TEA IN",
    "io_eruption": "ERUPTION IN",
}
CLOCK_OUT_LABELS: dict[str, str] = {          # once it has run out
    "frost_morning": "DAWN",
    "red_dust": "STORM",
    "round_before_tea": "TEA",
    "io_eruption": "ERUPTION",
}
CLOCK_READOUT = "{m:02d}:{s:02d}"             # minutes and seconds left, rounded up
CLOCK_SPENT = "{label} -{time}"               # a scene's @spend, a moment at the top: "STORM IN -00:30"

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
        "EMBER": "Ember",                     # aboard the Long Lantern with Votive: her first flight
        "MOSS": "Moss",                       # ... and his last, before he retires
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
    "io_eruption": {
        "YOU": "You",
        "HALE": "Chief Hale",
        "FENN": "Fenn",
        "WREN": "Wren",
        "LARK": "Lark",
        "NARRATOR": "",
    },
    "round_before_tea": {
        "YOU": "You",
        "TALLOW": "Tallow",
        "GAUGE": "Gauge",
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
        "EMBER": "Navigator, first flight",
        "MOSS": "Flight engineer, last flight",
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
    "io_eruption": {
        "YOU": "Pilot, the Tinderbox",
        "HALE": "Camp chief, last week on Io",
        "FENN": "Volcanologist",
        "WREN": "Surveyor, first posting",
        "LARK": "The ship, high above Io",
        "NARRATOR": "",
    },
    "round_before_tea": {
        "YOU": "Apprentice, first flight",
        "TALLOW": "Seal engineer, your teacher",
        "GAUGE": "Keeper of the weather",
        "NARRATOR": "",
    },
}

# --------------------------------------------------------------------------
# Quests (the flights) and their objectives
# --------------------------------------------------------------------------
QUEST_TITLES: dict[str, str] = {
    "cold_soak": "Cold Joint Test",
    "afternoon_launch": "The Afternoon Launch",
    "dawn_launch": "The Dawn Launch",
    "down": "Down",
    "hop": "Hop Over",                      # Red Dust: down far from the base, a short hop over
    "up": "Up",
    "first_up": "Up and Round",
    "first_home": "Down for Tea",
    "io_down": "Down to the Camp",          # Warm Ground
    "io_up": "Up Before She Wakes",
    "second_round": "Round Again",          # Round Before Tea: Gauge's dare, once more round
}
QUEST_TEACHES: dict[str, str] = {
    "cold_soak": "Fly a test joint above the air, where it's colder than dawn, and bring it home.",
    "afternoon_launch": "They waited. Watch the Long Lantern climb in the sun.",
    "dawn_launch": "Watch the boosters. If one leaks, fire the escape tower and pull the crew clear.",
    "down": "Leave orbit and land beside the base.",
    "hop": "Lift gently, lean towards the beacon, and land beside the base.",
    "up": "Everyone aboard. Back to orbit before the storm.",
    "first_up": "Lift off, lean over, and go once round Earth.",
    "first_home": "Leave orbit, open the parachute, and land.",
    "io_down": "A gentle burn, never full power, and down beside the camp.",
    "io_up": "Three aboard. Up at 25%, engine off at HIGH 40, and burn sideways at the top.",
    "second_round": "Gauge's dare: once more round Earth, and still home for tea.",
}

# Objective labels, keyed "<quest>.<objective>" (stories/). Numbers come from tuning.py.
OBJECTIVES: dict[str, str] = {
    # Frost Morning's Cold Booster Joint Test, one step a box, each but the last on one row at 1024x576 (a test
    # checks). 140 m is the top of Earth's air in the sim (a test checks).
    "cold_soak.light": "Lift off from the pad",
    "cold_soak.above_air": "Up past the air, 140 m",
    "cold_soak.soak": "Soak the joint for {soak:.0f} s",            # tuning.SOAK_S
    "cold_soak.chute": "Open the parachute",
    "cold_soak.home": "Land within {radius:.0f} m of the pad, under {speed:.0f} m/s",
    "afternoon_launch.orbit": "Watch the Long Lantern reach orbit",   # the crew's autopilot flies it
    "dawn_launch.abort": "Fire the escape tower",
    "dawn_launch.chute": "Open the parachute",
    "dawn_launch.pod_down": "Land the crew pod slower than {speed:.0f} m/s",
    "down.land": "Land within {radius:.0f} m of the base, slower than {speed:.0f} m/s",
    "hop.land": "Land within {radius:.0f} m of the base, slower than {speed:.0f} m/s",
    "up.lift": "Lift off on full power",                  # its plate: "Z  Full power", the descent's Z
    "up.orbit": "Climb back to orbit",
    # Round Before Tea: one step a key, in order (each shows its own call-out, CALLOUTS below). Each label
    # fits one row of the objectives decal (a test checks), so six steps stay small at 1024x576.
    "first_up.light": "Light the engine",
    "first_up.lean": "Lean over a little",
    "first_up.off": "Engine off at HIGH 240 m",          # tuning.TEA_HIGH_POINT_M (a test checks)
    "first_up.prograde": "Steer help: PROGRADE",        # as the HUD names the mode
    "first_up.warp": "Faster time to the top",
    "first_up.orbit": "Full power into orbit",
    "first_home.retro": "Steer help: RETRO",
    "first_home.burn": "Burn until the line dips",
    "first_home.off": "Engine off",
    "first_home.chute": "Open the parachute",
    "first_home.ease": "Below 40 m: {{key:throttle_up}} to 20%",     # tuning.EASE_ALT_M, EASE_THROTTLE (a test checks)
    "first_home.land": "Land slower than {speed:.0f} m/s",
    # Warm Ground (Io): the descent's one step (its call-out is the landing's own); the climb's five, taught one
    # plate at a time (numbers: tuning.IO_CLIMB_MAX_THROTTLE and IO_OFF_HIGH_M, a test checks); the crew's one
    "io_down.land": "Within {radius:.0f} m of the camp, under {speed:.0f} m/s",
    "io_up.lift": "Lift off gently",
    "io_up.power": "{{key:throttle_up}} to 25%",
    "io_up.lean": "Lean over a little",
    "io_up.off": "Engine off at HIGH 40 m",
    "io_up.orbit": "Burn sideways up top",
    "io_up.crew": "Hale flies you up",                    # "Let Hale fly it" (Flight.hand_over): nothing to press
}
# An objective's label by kind, when OBJECTIVES has none for it (story engine: quests.Objective.label).
OBJECTIVE_DEFAULTS: dict[str, str] = {
    "lap": "Once more round",                       # "lap": a full turn round the world, engine off or on
}

# Kind hints when a flight does not work out, by failure reason (quests.FAIL_REASONS).
FAIL_HINTS: dict[str, str] = {
    "crashed": "A puff of smoke, and nobody hurt. Strike a match and try again.",
    "part_lost": "The canister broke on touchdown. Press {key:parachute} sooner for a softer landing.",
    "off_target": "A lovely landing, just somewhere else. The line shows where you will come down.",
    "too_fast": "Down, but a little hard. Press {key:parachute} sooner, so the parachute opens higher up.",
    "landed_early": "Back down before every step was ticked. The numbered list shows what is left.",
    "missed": "Ten seconds back, and a second go. Watch the side of the booster.",
    "adrift": "Off and away, with no way home. Strike a match and try again.",
    "passed": "Past the landing place. Back to the run-in, not round again: burn a little sooner.",
}
# A quest's own hint for a reason, where the general one above would be wrong (Red Dust has no canister).
# "<reason>:<objective>" is the hint when that objective was the step in hand (the director looks that up
# first, then "<reason>"): the same crash means a different slip at a different step.
QUEST_FAIL_HINTS: dict[str, dict[str, str]] = {
    "cold_soak": {        # the Cold Booster Joint Test's steps: light, above_air, soak, chute, home
        "crashed:chute": "A puff of smoke, and nobody hurt. {key:parachute} for the chute before it falls back into the air.",
        "landed_early:soak": "Back down before the cold soak was done. Fly straight up: it needs time above the air.",
    },
    "dawn_launch": {      # the first missed abort; the second is the beat's route to ending_lost (no card)
        "missed": "Ten seconds back. This is the last chance: when the plume shows, press {key:escape_tower} at once.",
    },
    "io_down": {          # Warm Ground's descent: numbers as the script says them (30 m out, 25%)
        "crashed": "A puff of smoke, and nobody hurt. At 30 metres out, {key:throttle_up} to 25%. Never full power.",
        "part_lost": "That bump knocked the engine off. Near the ground, a touch of {key:throttle_up} lands it softly.",
        "off_target": "A lovely landing, just too far to walk. Wait until the camp is 30 metres off.",
        "too_fast": "Down, but a little hard. Near the ground, {key:throttle_up} when the call-out asks for it.",
        "adrift": "Off past Io's pull, and Lark fetched you. Gently on {key:throttle_up}: never full power here.",
        # the camp gone by in orbit (quests "passed"): the card flies the run-in again by itself, not a 110 s lap.
        # Three lines of the card at 1024x576 (a test checks)
        "passed": "Past the camp. Back to the run-in, not round again: at 30 metres out, {key:throttle_up} to 25%.",
    },
    "io_up": {            # Warm Ground's climb (a crash is the route to ending_ash: no card). Numbers: tuning.IO_OFF_HIGH_M
        "off_target": "Back on the ground, and safe. {key:cut_engine} at HIGH 40, coast up, then {key:throttle_up} at the top.",
        "off_target:power": "Back on the ground, and safe. Keep {key:throttle_up} on to 25%, then lean a little.",
        "off_target:lean": "Back on the ground, and safe. Keep the engine on, lean a little, then {key:cut_engine} at HIGH 40.",
        "off_target:off": "Back on the ground, and safe. Keep the engine on until HIGH reads 40, then {key:cut_engine}.",
        "off_target:orbit": "Short of orbit, and safe. Hold {key:throttle_up} as soon as its plate shows, just before the top.",
        "part_lost": "She tipped and lost her engine. Lift off on {key:throttle_up}, gently, and lean a little at a time.",
        "part_lost:orbit": "She came down sideways and lost her engine. Just before the top, hold {key:throttle_up} until it ticks.",
        "adrift": "Off past Io's pull, and Lark fetched you all. Cut the engine sooner: {key:cut_engine} at HIGH 40.",
        "adrift:lean": "Off past Io's pull, and Lark fetched you all. Lean a little first, then {key:cut_engine} at HIGH 40.",
        "adrift:orbit": "Off past Io's pull, and Lark fetched you all. {key:throttle_up} as its plate shows, just before the top.",
        # not a reason: story_climb.Climb's own card for a dry tank short of orbit (a late X spent the tank on the
        # way up, or the burn at the top came too early or too late), "dry:<step in hand>"
        "dry:orbit": "Out of fuel, short of orbit. Save fuel: {key:cut_engine} right at HIGH 40, then {key:throttle_up} as its plate shows.",
    },
    "down": {   # Red Dust's descent: near the ground its plate ("W  A touch more") and Juno's radio say throttle_up
             "part_lost": "That bump knocked the engine off. Start braking sooner: {key:throttle_up} as soon as the call-out asks.",
             # the base gone by in orbit (quests "passed"): the card flies the run-in again by itself, not a 149 s lap
             "passed": "Past the base. Back to the run-in, not round again: {key:full_throttle} when the base is just ahead."},
    "hop": {"part_lost": "That bump knocked the engine off. Brake sooner: {key:sas} to RETRO, then {key:throttle_up}."},
    "up": {"part_lost": "She tipped and lost her engine. Lean over gently: tap {key:steer_left} or {key:steer_right}, a little at a time."},
    "first_up": {         # numbers: tuning.TEA_HIGH_POINT_M (a test checks)
        "crashed": "A puff of smoke, and nobody hurt. After {key:cut_engine}: {key:sas}, {key:warp_faster}, then {key:full_throttle} at the very top.",
        "crashed:lean": "A puff of smoke, and nobody hurt. Lean a little: let go of {key:steer_left} or {key:steer_right} as the box ticks.",
        "crashed:off": "A puff of smoke, and nobody hurt. Let go of {key:steer_left} or {key:steer_right} as box 2 ticks, and burn on to HIGH 240.",
        "off_target": "Back on the ground, safe. After {key:cut_engine}: {key:sas} to PROGRADE, {key:warp_faster}, then {key:full_throttle} at the top.",
        "off_target:lean": "Back on the ground, safe. Keep the engine on, and hold {key:steer_left} or {key:steer_right} until box 2 ticks.",
        "off_target:off": "Back on the ground, safe. Keep the engine on until HIGH passes 240.",
        "adrift": "Off she goes, out past Earth's pull. {key:full_throttle} only at the very top: time slows itself there.",
        "adrift:lean": "Straight up, she leaves Earth behind. Hold {key:steer_left} or {key:steer_right} until box 2 ticks, then let go.",
        "adrift:off": "Off she goes, out past Earth's pull. {key:cut_engine} as soon as HIGH passes 240.",
    },
    "first_home": {       # numbers: tuning.EASE_ALT_M (a test checks)
        "crashed": "A puff of smoke, and nobody hurt. {key:parachute} for the parachute, and {key:throttle_up} near the ground.",
        "too_fast": "Down, but a little hard. Below 40 metres, {key:throttle_up} until box 5 ticks, then let go.",
        "too_fast:land": "Down, but a little hard. Let go of {key:throttle_up} as box 5 ticks, then keep that touch on to the ground.",
        "adrift": "Round and round, and the tank is dry. {key:sas} until RETRO, let the nose come round, then {key:full_throttle}.",
    },
    "second_round": {     # Gauge's dare, once more round: no engine needed, only time
        "crashed": "A puff of smoke, and nobody hurt. Round again needs no engine: just {key:warp_faster}, and wait.",
        "off_target": "Back on the ground, safe. Round again needs no engine: leave it off, and {key:warp_faster}.",
        "adrift": "Off she drifts, with no way home. Round again needs no engine: just {key:warp_faster}, and wait.",
    },
}
FAIL_HINT_AGAIN = "When the plume shows, press {key:escape_tower} straight away. You have about three seconds."
COUNTDOWN_LABEL = "T-"             # the launch countdown on the clock decal before a story liftoff
SKIP_LABEL = "Go on without it"               # leave a skippable flight unfinished (flow outcome "skipped")
RETRY_LABEL = "Fly it again"
HAND_OVER_LABELS: dict[str, str] = {          # the hint card's third line, once the crew can fly it (Flight.hand_over)
    "io_up": "Let Hale fly it",
}

# --------------------------------------------------------------------------
# Endings and the story card
# --------------------------------------------------------------------------
ENDING_TITLES: dict[str, str] = {
    "held": "Held",
    "pulled_away": "Pulled Away",
    "lost": "Remembered",                   # Frost Morning: the crew lost off-screen. LOST ENDING: approved by a person, 2026-11-30
    "rescued": "Rescued",
    "apart": "A Week Apart",                # Red Dust: the storm came between you; nobody lost
    "snug": "Snug",
    "silence": "Still Calling",             # Red Dust: the climb crashed, off-screen. LOST ENDING: approved by a person, 2026-11-30
    "twice": "Twice Round",                 # Round Before Tea with Gauge's dare done
    "home": "Home for Tea",
    "tea": "Tea First",
    "lifted_data": "Every Tremble",         # Warm Ground, best first
    "lifted": "Lifted Clear",
    "sheltered": "Sheltered",
    "ash": "A Light Left On",               # Warm Ground: the crew lost off-screen. LOST ENDING: approved by a person, 2026-11-30
}
ENDING_LINES: dict[str, str] = {
    "held": "They waited for the afternoon. The Long Lantern flew in the sun.",
    "pulled_away": "They flew at dawn. You pulled them clear, and everyone came home.",
    # LOST ENDING: wording approved by a person (2026-11-30); never change without one
    "lost": "They flew in the cold and did not come home. Now every chart shows every flight.",
    "rescued": "Up and away before the storm. All four of you going home.",    # Rhee: "Still four"
    "apart": "The storm came between you. A week of radio across the dust, then home together.",
    "snug": "The storm came first. You rode it out together, snug, and flew when it cleared.",
    # LOST ENDING: wording approved by a person (2026-11-30); never change without one
    "silence": "The lander never reached orbit, and nobody came home. Earth is still calling, twenty minutes late.",
    "twice": "Twice round Earth on Gauge's dare, and still home before the tea was poured.",
    "home": "Once round Earth and down again before the tea was poured. A proper first flight.",
    "tea": "The tea was poured first, so Tallow called you in. You will finish after.",
    "lifted_data": "Up before she woke, all three aboard, and every tremble she made on the way.",
    "lifted": "Up before she woke, all three aboard. Her readings stayed behind in the ash.",
    "sheltered": "She woke first. Everyone waited it out in the old lava tube. The camp is under the ash.",
    # LOST ENDING: wording approved by a person (2026-11-30); never change without one
    "ash": "The Tinderbox did not come back up. Lark keeps four bunks made up, and a light on.",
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
    "first_flight": "Teaspoon",
    "io_lander": "Tinderbox",          # Warm Ground's rescue lander, from the ship Lark
}

# --------------------------------------------------------------------------
# Places (stories/, Story.sites)
# --------------------------------------------------------------------------
SITE_NAMES: dict[str, str] = {
    "pad": "The pad",
    "base": "The base",
    "camp": "Saffron Camp",           # Warm Ground's survey camp on Io
}

# --------------------------------------------------------------------------
# Evidence (evidence.py)
# --------------------------------------------------------------------------
EVIDENCE_BOARD_TITLE = "Evidence"
EVIDENCE_TITLES: dict[str, str] = {
    "stiff_seal": "The scorched test seal",         # the seal out of the joint that flew the cold soak
    "chart_damaged": "Chart of the damaged flights",    # Sconce's (the meeting's opener)
    "chart_all": "Chart of every flight",           # Gauge's, all twelve
    "memo": "Tallow's memo, last winter",           # found in the records room; Sconce initialled it
}
EVIDENCE_LINES: dict[str, str] = {
    "stiff_seal": "From the joint that flew. Cold kept it slow, and hot gas got past it.",
    "chart_damaged": "Sconce's chart: only the flights that came back sooty. The dots wander about.",
    "chart_all": "Gauge's chart: all twelve flights. Every cold one came back damaged.",
    "memo": "Tallow warned last winter: the seals don't like the cold. Sconce initialled it as read.",
}
# The memo (game/ui/evidence.py draw_memo): a picture, so few words and short ones. The words that must
# read at 1024x576 are the heading, the body and the initials; the To and From rows go first when short.
MEMO_HEADING = "Memo"
MEMO_WHEN = "Last winter"
MEMO_TO = "To: Director Sconce"
MEMO_FROM = "From: Tallow, seals"
MEMO_BODY = "The seals don't like the cold. Please, no frosty launches."
MEMO_READ = "Read:"
MEMO_INITIALS = "D.S."                              # Director Sconce, in his pen: he signed it and forgot
# The seal diagram (game/ui/evidence.py draw_demo): its heading, and a caption under each numbered panel. Each
# caption fits its panel at 1024x576 (about 68 logical pixels; a test checks).
DEMO_HEADING = "Booster joint seal"
DEMO_CAPTIONS: dict[str, tuple[str, str, str]] = {
    "seal_squeeze": ("Joint ring", "Squeezed", "Pops back"),     # the shop: warm, it springs back
    "seal_cup": ("Squeezed", "Ice water", "Stays flat"),         # the meeting: the scorched seal in meltwater
    "seal_stiff": ("Squeezed", "Let go", "Stays flat"),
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

# --------------------------------------------------------------------------
# Teaching call-outs (story engine): a flight step's own key call-out, named by Objective.callout and
# shown by story_overlay.py while that step is in hand. (key cap, what it does), the shape of
# strings.HINTS_FLIGHT. Each key cap is the binding in game/scenes/flight_controls.py, and the steering
# help's words name the mode as the HUD shows it (game/ui/style.py SAS_LABELS); a test checks both.
# --------------------------------------------------------------------------
CALLOUTS: dict[str, tuple[str, str]] = {
    "light": ("Space", "Light the engine"),
    "ease": ("W", "Until it ticks"),                # a touch of throttle under the canopy
    "slower": ("S", "Less throttle"),               # a landing step: climbing on the engine
    "softer": ("W", "A touch more"),                # ... falling too fast near the ground
    "lean": ("A  D", "Lean over"),
    "lean_little": ("A  D", "Lean a little"),        # Warm Ground's climb
    "quarter": ("W", "To 25%"),                      # ... where its cap stops W (tuning.IO_CLIMB_MAX_THROTTLE)
    "sideways": ("W", "Burn sideways"),              # ... at the top, the nose sideways by itself (PROGRADE)
    "prograde": ("T", "Until PROGRADE"),             # T steps the steering help: HOLD, PROGRADE, RETRO, UP, OFF
    "retrograde": ("T", "Until RETRO"),
    "engine_off": ("X", "Engine off"),
    "warp": (".", "Faster time"),
    "full": ("Z", "Full power"),
    "burn": ("Z", "Burn"),
    "map": ("M", "Map"),
    "chute": ("C", "Parachute"),
}
# What a step's own call-out says while its key is not due yet (steps.callout_now is None): the plate has
# no key then, because a key on a plate means press it now. {high}: the high point the X waits for (the
# air's top plus tuning.HIGH_POINT_CLEAR_M); {alt}: tuning.EASE_ALT_M.
CALLOUT_WAITS: dict[str, str] = {
    "engine_off": "Wait for HIGH {high:.0f}",
    "full": "Coast to the top",
    "prograde": "Nose coming round",
    "retrograde": "Nose coming round",
    "chute": "Opens in the air",
    "ease": "Wait for {alt:.0f} m",
    "land": "Gently down",                          # steps.LANDING_CALLOUT: S or W only when one is due
    "descend": "Burn at {burn:.0f} m out",          # a descent from orbit before its burn (tuning.DESCENTS: descent.py)
    "climb": "Up past {air:.0f} m",                 # Frost Morning's climb above the air: no key (steps.NO_KEY_KINDS)
    "soak": "Soaking in the cold",                 # ... and its cold soak, while Gauge pulses the joint
    "lap": "Once more round",                       # a "lap" step: no key (steps.NO_KEY_KINDS)
    "sideways": "Coasting to the top",              # Warm Ground's climb, after the X: the nose turns by itself
    "crew": "Hale is flying",                       # ... and when Hale flies it: a plate with no key ever
}

# --------------------------------------------------------------------------
# Warm Ground: Marmalade (the volcano next door: game/scenes/eruption.py, eruption_flight.py, menu.py)
# --------------------------------------------------------------------------
MARMALADE_NAME = "Marmalade"                  # her plate beside her in flight and on the box art, and her edge tag
MARMALADE_TITLE = "Marmalade"                 # the big title when she wakes in the descent ...
MARMALADE_TITLE_SUB = "is awake"              # ... and the line under it
