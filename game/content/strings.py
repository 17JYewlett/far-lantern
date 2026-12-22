"""Every player-facing string in the game, in one place.

A writer can edit this file without reading any code. Nothing else in the
project should contain text the player reads. The exceptions: part names and
descriptions and world names, which are data rows in game/sim/parts.py and
game/sim/system_gen.py; the workshop's ready-made sentences in
game/sim/design.py; the UI's own default labels in game/ui/style.py, which the
scenes can override with HUD_LABELS below; and the stories, which have their
own scripts and labels in game/content/story/.

Tone: warm, gentle, a little funny. Short sentences. A failed flight is
"briefly airborne", never a disaster.

`{name}` fields are filled with str.format by the helpers at the bottom.

A sentence that names a key writes it as a key word, `{key:ACTION}` (an
action id from game/input/actions.py, or `esc`): the scene that shows it says
the key of the device in use ("Space", "Cross", "A"), from KEY_WORDS and
PAD_WORDS at the bottom (game/content/key_words.py). In a str.format template
(a string with {fields}, and the report card's rule hints) write it doubled,
`{{key:cut_engine}}`, so the format leaves it for the scene. Key caps, the
first half of a hint pair ("Space", "Light the engine"), stay plain keys.
"""
from __future__ import annotations

from game import config

# --------------------------------------------------------------------------
# Title
# --------------------------------------------------------------------------
# The game's name is config.TITLE; a trailing note in brackets ("(working title)") is left off here.
TITLE = config.TITLE.split("(")[0].strip() or config.TITLE
TITLE_SUB = ""                # a small line under the big title; empty = none (it was hard to read over a bright world)

# --------------------------------------------------------------------------
# HUD
# --------------------------------------------------------------------------
# Overrides for the UI's built-in labels (keys are in game/ui/style.LABELS).
HUD_LABELS: dict[str, str] = {}

# Key hints, shown for the first few flights of a run (HINT_FLIGHTS in game/scenes/tuning.py) on a strip of
# instruction sheet riding on the bottom strip: (key cap, what it does). Keep the words short: the strip is
# one to three rows (the fewest that fit), and the flight keys should stay two rows deep at 1024 x 576.
# The K entry is how the player hides them, and K brings them back (F1 works too, but on a Mac F1 dims the
# screen unless Fn is held, so the strip names K). The story's call-outs borrow the
# A, W and Z entries of HINTS_FLIGHT (game/scenes/story_overlay.py).
HINTS_PAD: list[tuple[str, str]] = [
    ("Space", "Light the engine"),
    ("A  D", "Lean"),
    ("W  S", "Throttle"),
    ("T", "Steer help"),
    ("M", "Map"),
    ("B", "Workshop"),
    ("K", "Hide keys"),
]
HINTS_FLIGHT: list[tuple[str, str]] = [
    ("A  D", "Steer"),
    ("W  S", "Throttle"),
    ("Z  X", "Full / off"),
    ("Space", "Next stage"),
    ("T", "Steer help"),
    (",  .", "Time"),
    ("M", "Map"),
    ("R", "Retry"),
    ("B", "Workshop"),
    ("K", "Hide keys"),
]
# Down on a world after a flight: the flight keys, but Space lights the engine again (flight_controls.launch_or_stage).
HINTS_LANDED: list[tuple[str, str]] = [(cap, "Engine on" if cap == "Space" else words) for cap, words in HINTS_FLIGHT]
HINTS_CRASHED: list[tuple[str, str]] = [
    ("R", "Strike a match, try again"),
    ("B", "Workshop"),
    ("M", "Map"),
    ("K", "Hide keys"),
]
# The very first thing a new player sees: one key, pulsing, in the middle of the screen.
OPENING_HINT: tuple[str, str] = ("Space", "Light the engine")

# Labels drawn next to things in the world.
MARKER_APOAPSIS = "HIGH"
MARKER_PERIAPSIS = "LOW"
MARKER_ENCOUNTER = "MEET {body}"

# The frame-time overlay (F3).
STATS_OVERLAY = "update {update:5.2f} ms   draw {draw:5.2f} ms   {fps:3.0f} fps"

# --------------------------------------------------------------------------
# Flying: toasts
# --------------------------------------------------------------------------
LIFTOFF = "Liftoff."
LIFTOFF_AGAIN = "Up we go again."
STAGED = "Stage away."
NOTHING_TO_STAGE = "Nothing left to let go of."
BOOSTERS_AWAY = "Boosters spent. Off they tumble."
FUEL_OUT = "The tanks are dry."
FUEL_OUT_STAGE = "This stage is dry. {key:stage} lets it go."
ATMO_EXIT = "Out of the air. Stars ahead."
ATMO_ENTER = "Back into the air."
ORBIT_REACHED = "In orbit around {body}. You can let go now."
ORBIT_REACHED_BURNING = "In orbit around {body}! {{key:cut_engine}}, engine off, before it runs away."   # still burning
HIGH_ENOUGH = "High enough! {key:cut_engine} now, then burn flat at the top."   # a climb burning past a good high point
ESCAPING = "You are leaving {body} for good. {{key:cut_engine}} cuts the engine."
MEET_AHEAD = "On course to meet {body}. {{key:cut_engine}} keeps it."      # once per moon per flight, burning from an orbit
SOI_ENTER = "Now in {body}'s keeping."
SOI_EXIT = "Leaving {old}. Now in {body}'s keeping."    # home from a moon, or out to the Sun for the first time
HARD_TOUCHDOWN = "Oof. That was a firm one."
LANDED = "Down safe on {body}."
LANDED_PAD = "Back on the pad, safe and sound."
LANDED_TIPPED = "Down on {body}, more or less sideways."
TIPPED_OVER = "Over she goes. Steer to wiggle upright."
PART_LOST = "The {part} has left us."
PARTS_LOST = "{count} parts have left us. We press on."

# Crashes, by the sim's cause code. Gentle, never grim.
CRASH: dict[str, str] = {
    "impact": "Briefly airborne. The flame blew out.",
    "pod": "The pod took a knock. The flame blew out.",
    "gas": "No ground on {body}, only weather. The flame blew out.",
    "star": "Too close to {body}. Much too close.",
}
CRASH_DEFAULT = "The flame blew out."
CRASH_HINT = "Press {key:restart} to strike a match and try again."
RESTART = "A match strikes. Back on the pad."
ON_PAD = "{name} is ready on the pad."

# Steering help (SAS). The sim's mode ids are the keys.
SAS_MODE: dict[str, str] = {
    "off": "Steering help off. You have the stick.",
    "hold": "Steering help: hold this heading.",
    "prograde": "Steering help: point the way we are going.",
    "retrograde": "Steering help: point backwards, for braking.",
    "up": "Steering help: point straight up.",
}

# Time warp. Keys are the sim's stable reason codes (game/sim/events.py).
WARP_REFUSED: dict[str, str] = {
    "engine": "Cut the engine first, then time can hurry.",
    "contact": "Not while we are touching the ground.",
    "atmosphere": "Too deep in the air to hurry time.",
    "ground": "Too close to the ground to hurry time.",
    "soi_exit": "About to leave this world's pull. Hold on.",
    "soi_enter": "About to arrive somewhere new. Hold on.",
    "destroyed": "There is nothing left to hurry.",
    "motor": "Something else is still pushing. Let it finish first.",
    "range": "Time will not go any faster than that.",
}
WARP_DROPPED: dict[str, str] = {
    "engine": "Engine lit. Back to normal time.",
    "contact": "Touching the ground. Back to normal time.",
    "atmosphere": "Reaching the air. Back to normal time.",
    "ground": "Getting close to the ground. Back to normal time.",
    "soi_exit": "Leaving this world's pull.",
    "soi_enter": "Arriving somewhere new.",
    "motor": "Something is pushing. Back to normal time.",
}
WARP_SLOWEST = "This is already normal time."

# Autopilot (the ascent preset).
AUTOPILOT_ON = "The autopilot is flying. Touch the controls to take over."
AUTOPILOT_OFF = "You have the controls."
AUTOPILOT_DONE = "The autopilot has done its bit. Over to you."

# Odds and ends.
HUD_HIDDEN = "HUD hidden. {key:hide_hud} brings it back."
SCREENSHOT_SAVED = "Saved {name}"
NO_WORKSHOP = "The workshop is not available. Flying instead."

# --------------------------------------------------------------------------
# The hook: waking worlds
# --------------------------------------------------------------------------
# One line per world id (see game/sim/system_gen.py), with fallbacks by kind. A world's name may
# start with "the" ("the Moon"): a line that opens with {body} gets its first letter raised.
AWAKEN: dict[str, str] = {
    "moon": "The Moon stirs. Dust glitters where you landed.",
    "mercury": "Mercury wakes, warm right through. The embers remember.",
    "mars": "Mars wakes. The red dust remembers rain.",
    "jupiter": "Jupiter turns to look. Its bands begin to glow.",
    "io": "Io wakes with a sulphur sneeze.",
    "europa": "Europa wakes. Light runs through the ice.",
}
AWAKEN_BY_KIND: dict[str, str] = {
    "dark": "{body} opens its eyes. Violet veins light the dark.",
    "gas": "{body} turns to look. Its bands begin to glow.",
}
AWAKEN_DEFAULT = "{body} wakes up."
AWAKEN_TIPPED = "{body} wakes up, even for a sideways visitor."
AWAKEN_TITLE_SUB = "is awake"
AWAKEN_PROGRESS = "{awake} of {total} worlds awake."
AWAKEN_ALL = "Every world is awake. The whole sky is lit."


# --------------------------------------------------------------------------
# Rocket names (game/content/names.py picks one word from each list)
# --------------------------------------------------------------------------
NAME_ADJECTIVES: tuple[str, ...] = (
    "Patient", "Gentle", "Hopeful", "Humble", "Modest", "Plucky", "Cheerful", "Earnest",
    "Quiet", "Steady", "Tidy", "Polite", "Sleepy", "Curious", "Brave", "Little",
    "Faithful", "Dapper", "Mellow", "Sturdy", "Thoughtful", "Kindly", "Hardy", "Snug",
)
NAME_NOUNS: tuple[str, ...] = (
    "Kettle", "Teapot", "Biscuit", "Mitten", "Button", "Thimble", "Acorn", "Pebble",
    "Sparrow", "Crumpet", "Teaspoon", "Candle", "Matchbox", "Pinecone", "Dumpling", "Wren",
    "Bobbin", "Satchel", "Turnip", "Kite", "Whistle", "Slipper", "Ladle", "Barrow",
)
NAME_FORMAT = "{adjective} {noun}"
NAME_WITH_MARK = "{base} Mk {mark}"

# --------------------------------------------------------------------------
# The workshop
# --------------------------------------------------------------------------
# Overrides for the builder's built-in labels (keys are in game/ui/style.LABELS).
BUILDER_LABELS: dict[str, str] = {}
BUILD_NEW_MARK = "Changed since it last flew. Now {name}."
BUILD_LOADED = "{design} is on the pad, christened {name}."
BUILD_CLEARED = "A clean pad. Start with a pod."
BUILD_RENAMED = "Now called {name}."
BUILD_SAVE_FAILED = "Could not save the design ({error}). It will still fly."
# Tooltip lines under a part's description. Unused fields are skipped.
PART_STAT_MASS = "Mass {mass:,.0f} kg"
PART_STAT_FUEL = "Fuel {fuel:,.0f} kg"
PART_STAT_THRUST = "Thrust {thrust:,.0f} kN"
PART_STAT_EXHAUST = "Exhaust {speed:,.0f} m/s"
PART_STAT_FIXED_THROTTLE = "Burns flat out"
PART_STAT_TORQUE = "Gyro {torque:,.0f} kN m"
PART_STAT_FIN = "Fin area {area:g} m2"
PART_STAT_DRAG = "Drag x{drag:g}"
PART_STAT_IMPACT = "Takes {speed:g} m/s"

# --------------------------------------------------------------------------
# The flight report card (game/content/report.py chooses; this is the wording)
# --------------------------------------------------------------------------
# One entry per rule id. "cause" has two phrasings (the card alternates), "hint" is the
# recommendation line and must be real advice, "epithet" is the title the rocket earns.
# {body} is the world it happened on; {legs} and {bare} are the safe landing speeds.
REPORT_CRASH: dict[str, dict] = {
    "star": {
        "cause": ("Flew into {body}. It is, as suspected, quite warm.",
                  "Went to see {body} up close. A little too close."),
        "hint": "Admire {body} from a long way off. Aim for a world with ground.",
        "epithet": "the Sun-Kissed",
    },
    "gas": {
        "cause": ("No ground on {body}. Only weather, all the way down.",
                  "Tried to land on {body}. There was nowhere to stand."),
        "hint": "Orbit {body} instead, or set down on one of its moons.",
        "epithet": "the Cloud Diver",
    },
    "staged_away": {
        "cause": ("Let go of the engine while it was still needed.",
                  "The stage with the engine left early. It waved."),
        "hint": "{{key:stage}} lets go of everything below the ring. Save it for when that tank is dry.",
        "epithet": "the Generous",
    },
    "tumble": {
        "cause": ("Lost the argument about which end goes first.",
                  "Spun like a sycamore seed, with similar results."),
        "hint": "Put fins low down, and keep the centre of mass above the centre of pressure.",
        "epithet": "the Dizzy",
    },
    "powered_dive": {
        "cause": ("Flew beautifully, in the wrong direction.",
                  "Full power, nose down. Very committed."),
        "hint": "{{key:sas}} cycles the steering help. 'Up' points the nose at the sky and keeps it there.",
        "epithet": "the Determined",
    },
    "pad_return": {
        "cause": ("Came back to the pad rather sooner than planned.",
                  "A short flight. The pad was pleased to see it again."),
        "hint": "{{key:full_throttle}} gives full power. Keep it on until you are well clear of the ground.",
        "epithet": "the Homesick",
    },
    "sideways": {
        "cause": ("Arrived gently enough, but lying down.",
                  "Touched down on its side. Very nearly a landing."),
        "hint": "Set the steering help to 'up' with {{key:sas}} for the last few metres.",
        "epithet": "the Reclining",
    },
    "unstaged": {
        "cause": ("The stage below ran dry with a full one waiting above it.",
                  "Carried an empty stage all the way down. The full one never got its turn."),
        "hint": "{{key:stage}} lets go of a dry stage. The next engine lights by itself.",
        "epithet": "the Overpacked",
    },
    "dry": {
        "cause": ("Not enough rocket.",
                  "The tanks ran dry before the sky ran out."),
        "hint": "Add a tank, or lean over sooner. Going sideways fast is what keeps you up.",
        "epithet": "the Briefly Airborne",
    },
    "skid": {
        "cause": ("Met the ground at a run.",
                  "Came in low and sideways, like a skipped stone."),
        "hint": "Point backwards along your path ({{key:sas}}, 'retrograde') and burn until the drift is gone.",
        "epithet": "the Skipping Stone",
    },
    "late_burn": {
        "cause": ("Braked a little too late.",
                  "The engine was willing. The ground was nearer than it looked."),
        "hint": "Start the burn when the marker on the landing bar reaches you, not after.",
        "epithet": "the Nearly Gentle",
    },
    "fell_back": {
        "cause": ("Went up, saw the stars, and came straight back down.",
                  "A fine arc. Staying up needs one more push at the top."),
        "hint": "At the high point, press {{key:sas}} for 'prograde' and burn until LOW climbs out of the air.",
        "epithet": "the Boomerang",
    },
    "no_brakes": {
        "cause": ("Arrived with fuel to spare, and speed to spare.",
                  "Forgot the brakes. There was still fuel to brake with."),
        "hint": "Point retrograde with {{key:sas}} and burn before the ground arrives. The landing bar shows when.",
        "epithet": "the Punctual",
    },
    # not a crash: drifting away from the home world with nothing to do (the rule id is report.ADRIFT).
    # The tanks are usually empty, but not always: the card also comes when the engine was cut too late.
    "adrift": {
        "cause": ("Plenty of rocket, and nobody said stop.",
                  "Left {body} behind, without enough in the tanks to come back."),
        "hint": "Cut the engine ({{key:cut_engine}}) once the high point clears the air, then burn flat at the top.",
        "epithet": "the Far-Flung",
    },
    "unknown": {
        "cause": ("The ground and the rocket had a small disagreement.",
                  "Several little things, all at once."),
        "hint": "Try again. The flame does not mind, and neither does the pad.",
        "epithet": "the Undaunted",
    },
}
REPORT_LANDED: dict[str, dict] = {
    "landed_tipped": {
        "cause": ("Down in one piece, more or less horizontal.",
                  "A landing, technically. It is having a lie down."),
        "hint": "Steer to wiggle upright. Next time, steering help 'up' keeps the nose skyward.",
        "epithet": "the Sideways",
    },
    "landed_rough": {
        "cause": ("Landed, and only a little shorter than before.",
                  "Down safe. Some parts chose to stay behind."),
        "hint": "Landing legs can take {legs} m/s. A bare engine only {bare}. Slower is kinder.",
        "epithet": "the Slightly Shorter",
    },
    "woke_world": {
        "cause": ("Set down softly on {body}, and {body} woke up.",
                  "A gentle landing, and {body} opened its eyes."),
        "hint": "Other worlds are still asleep. The map ({{key:map}}) shows where they are.",
        "hint_all_awake": "That was the last one sleeping. Every light in the sky is yours now.",
        "epithet": "the Lamplighter",
    },
    "landed_far": {
        "cause": ("Set down softly on {body}, a long way from the pad.",
                  "Safe and sound on {body}. Quite a trip."),
        "hint": "There is more sky to see. {{key:card_carry_on}} carries on from here.",
        "epithet": "the Far-Travelled",
    },
    "home_from_orbit": {
        "cause": ("Round {body} and home again, in one piece.",
                  "Up into orbit, and down again in time for tea."),
        "hint": "Next, go further: from orbit, burn along your path until the map ({{key:map}}) says MEET.",
        "epithet": "the Merry-Go-Round",
    },
    "home_from_space": {
        "cause": ("Up past the air and home again, in one piece.",
                  "There and back, and {body} was glad to have you."),
        "hint": "Next, try staying up: lean over after liftoff and burn sideways until the path closes.",
        "epithet": "the Homecoming",
    },
    "hop": {
        "cause": ("A short hop, neatly done.",
                  "Up, and down again, with everything still attached."),
        "hint": "Lean over a little after liftoff ({{key:steer_left}} or {{key:steer_right}}) and keep burning. That is how orbits begin.",
        "epithet": "the Careful",
    },
}

# Stamp id -> (text, ink). Ink is one of the report card's kinds: good, warn, bad, info.
REPORT_STAMPS: dict[str, tuple[str, str]] = {
    "textbook": ("TEXTBOOK", "good"),
    "close": ("CLOSE ENOUGH", "warn"),
    "try": ("GOOD TRY", "bad"),
    "progress": ("PROGRESS", "info"),
}

# The rows of numbers on the card (at most seven are shown).
REPORT_STATS: dict[str, str] = {
    "time": "Time aloft",
    "height": "Highest point",
    "speed": "Top speed",
    "arrival": "Arrival speed",
    "fuel": "Fuel left",
    "parts": "Parts still attached",
}
REPORT_PARTS_VALUE = "{left} of {total}"
REPORT_FUEL_VALUE = "{percent:.0f} %"

# Firsts. {body} is a world's name, {height} a formatted distance.
REPORT_FIRSTS: dict[str, str] = {
    "liftoff": "First liftoff",
    "space": "First time above the air",
    "orbit": "First orbit",
    "reach": "First visit to {body}",
    "landing": "First landing in one piece",
    "landing_on": "First landing on {body}",
    "record": "New height record: {height}",
}

# Card furniture. The label dicts override the report card's built-in headings.
REPORT_TITLE = "FLIGHT CARD"
REPORT_LABELS_CRASH: dict[str, str] = {"cause": "PROBABLE CAUSE", "recommendation": "RECOMMENDATION"}
REPORT_LABELS_LANDED: dict[str, str] = {"cause": "HOW IT WENT", "recommendation": "WHAT NEXT"}
REPORT_HINTS_CRASH: list[tuple[str, str]] = [("R", "Fly again"), ("B", "Back to the workshop")]
REPORT_HINTS_LANDED: list[tuple[str, str]] = [("Space", "Carry on"), ("R", "Fly again"), ("B", "Workshop")]
REPORT_HINTS_ADRIFT: list[tuple[str, str]] = [("R", "Fly again"), ("B", "Workshop"), ("Space", "Keep drifting")]


# --------------------------------------------------------------------------
# Helpers (formatting only; no game logic)
# --------------------------------------------------------------------------
def opening_capital(text: str) -> str:
    """The text with its first letter raised: a world's name can start a line ("the Moon" -> "The Moon")."""
    return text[:1].upper() + text[1:]


def crash_line(cause: str, body: str) -> str:
    """The toast for a crash with the sim's cause code."""
    return opening_capital(CRASH.get(cause, CRASH_DEFAULT).format(body=body))


def awaken_line(body_id: str, body_name: str, kind: str = "", tipped: bool = False) -> str:
    """The line shown when a world wakes."""
    if tipped and body_id not in AWAKEN:
        return opening_capital(AWAKEN_TIPPED.format(body=body_name))
    line = AWAKEN.get(body_id) or AWAKEN_BY_KIND.get(kind) or AWAKEN_DEFAULT
    return opening_capital(line.format(body=body_name))


def awaken_progress(awake: int, total: int) -> str:
    """How many worlds are awake, or the line for all of them."""
    if total > 0 and awake >= total:
        return AWAKEN_ALL
    return AWAKEN_PROGRESS.format(awake=awake, total=total)


def warp_refused(code: str, fallback: str = "") -> str:
    """Our wording for a refused warp request; `fallback` is the sim's own sentence."""
    return WARP_REFUSED.get(code) or fallback


def warp_dropped(code: str, fallback: str = "") -> str:
    """Our wording for warp letting go by itself."""
    return WARP_DROPPED.get(code) or fallback


# --------------------------------------------------------------------------
# Be Fast: the free-flight clock, the goals and their times (game/content/goals.py).
# A story's own clock labels ("DAWN IN") are in game/content/story/text.py.
# --------------------------------------------------------------------------
CLOCK_LABEL = "T+"                    # the stopwatch decal in free flight: time since liftoff
CLOCK_BLANK = "--:--"                 # a time that does not exist yet (no best so far)

# One per goal id. {body} is a world's name (the home world for "orbit" and "home"), with its
# article if it has one ("the Moon"), so it never starts a line here.
GOAL_NAMES: dict[str, str] = {
    "orbit": "Round {body}",
    "home": "Home again",
    "land_moon": "Land on {body}",
    "wake": "Wake a world",
    "land_mars": "Land on {body}",
}
GOAL_BLURBS: dict[str, str] = {       # one line each, for a goal picker
    "orbit": "Get into orbit round {body}.",
    "home": "Up above the air, then back down by the pad.",
    "land_moon": "Fly out to {body} and land on it, the right way up.",
    "wake": "Land on a world that is still asleep.",
    "land_mars": "The long way out: across to {body}, and down the right way up.",
}
# Index = tier: 0 made it but over par, 1 at or under par, 2 and 3 quicker still.
GOAL_TIER_NAMES: tuple[str, str, str, str] = ("Over par", "In time", "Nippy", "Like a shot")
# The speed epithet a rocket earns by meeting a goal, for tiers 1, 2 and 3. Each starts with "the ".
GOAL_EPITHETS: dict[str, tuple[str, str, str]] = {
    "orbit": ("the Punctual", "the Whistle-Stop", "the Greased Lightning"),
    "home": ("the Back for Tea", "the Round Tripper", "the Yo-Yo"),
    "land_moon": ("the Moon Visitor", "the Moon Hopper", "the Moonshot"),
    "wake": ("the Early Riser", "the Alarm Clock", "the Dawn Chorus"),
    "land_mars": ("the Long Hauler", "the Red Rover", "the Planet Hopper"),
}
GOAL_EPITHET_SLOW = "the Scenic Route"     # met, but slower than par
# One real tip per goal for getting there sooner (shown on the card when it was met, but over par).
GOAL_HINTS: dict[str, str] = {
    "orbit": "Two short burns: up until the high point clears the air, {key:cut_engine}, then flat at the top.",
    "home": "Go straight up, only just past the air, and keep the fuel for the way down.",
    "land_moon": "Burn a little past the Moon's path: a faster arc gets there in about half the time.",
    "wake": "The nearest sleeping world is the quickest one to wake.",
    "land_mars": "Leave when Mars is an eighth of the way round ahead of Earth. Wait for it on the pad: the clock starts at liftoff.",
}

# Toasts. {goal} is a goal's name; {time} and {par} are clock readings ("00:41").
GOAL_MET = "{goal} in {time}. {tier}!"
GOAL_MET_SLOW = "{goal} in {time}. Par is {par}, but you got there."
GOAL_SPLIT = "On the way: {goal} in {time}."      # another goal met on the way to the one being timed
GOAL_NEW_BEST_TOAST = "A new best for {goal}!"

# The flight card. Row labels, then the lines under the time.
GOAL_CARD_ROWS: dict[str, str] = {"goal": "Goal", "time": "Time", "par": "Par", "best": "Best", "tier": "Speed"}
GOAL_CARD_MET = "{goal} in {time}."
GOAL_CARD_NOT_YET = "{goal}: not yet. {time} on the clock."
GOAL_CARD_FIRST = "Your first time. Now it is the one to beat."
GOAL_CARD_FASTER = "{gap} quicker than your old best."
GOAL_CARD_SLOWER = "{gap} behind your best. So close."


# --------------------------------------------------------------------------
# Parts: the parachute, the escape tower and failures (game/sim; keys in game/scenes/flight_controls.py)
# --------------------------------------------------------------------------
# Key hints for the new parts, the same (key cap, what it does) shape as HINTS_FLIGHT. Add them to a
# hint list only when the rocket carries the part.
HINT_CHUTE: tuple[str, str] = ("C", "Parachute")
HINT_ESCAPE: tuple[str, str] = ("E", "Escape tower")

# What pressing C did: World.deploy_parachutes() returns one of these codes.
CHUTE_RESULT: dict[str, str] = {
    "open": "Parachute open.",
    "armed": "Parachute ready. It opens itself on the way down.",
    "torn": "Too fast for the parachute. It tore away.",
    "none": "No parachute left to open.",
}
CHUTE_TORN_HINT = "A parachute opens safely below {speed:.0f} m/s here, faster where the air is thin."
CHUTE_AUTO_OPEN = "The parachute caught the air."
ESCAPE_FIRED = "Escape tower! Pulling clear."
ESCAPE_NONE = "No escape tower to fire."
ESCAPE_JETTISONED = "Tower away. The parachute is free."
CRASH_BREAKUP = "It came apart in a puff of smoke. The flame blew out."
CRASH.setdefault("breakup", CRASH_BREAKUP)      # the sim's crash cause when a failing stack breaks up


# --------------------------------------------------------------------------
# Menu: the title screen is the lid of a model-kit box (game/scenes/menu.py, game/ui/menu.py).
# The game's name on the lid is TITLE above. The story picker's per-story words (titles, blurbs,
# run times, endings, best times) are in game/content/story/text.py.
# --------------------------------------------------------------------------
MENU_TAGLINE = "a model rocket kit"
MENU_SCALE = "1:72"                       # the scale badge on the lid (stencil: digits and ':' only)
MENU_STICKER: tuple[str, ...] = ("Ages 8 to 108", "Batteries not included")   # small print on the box art
MENU_CONTENTS_TITLE = "In the box:"       # the contents list at the foot of the lid's side panel
MENU_CONTENTS_PARTS = "{parts} parts, {worlds} worlds"     # counted from the part catalogue and the home system
MENU_CONTENTS_FLAME = "1 small flame (keep lit)"           # only with config.HOOK_LANTERN
MENU_TUTORIAL = "Learn to fly"            # kit 0 (key 0): the tutorial story; only with config.TUTORIAL
MENU_TUTORIAL_LINE = "First flight, by radio"   # its small print (its note is the story's run time)
MENU_FREE = "Free flight"                 # kit 1 (key 1)
MENU_FREE_NOTE = "Kit No. 1"
MENU_FREE_FIRST = "Straight onto the pad"     # a first-time player: the cold open
MENU_FREE_AGAIN = "Back to your workshop"     # anyone who has launched before
MENU_STORY = "Story"                      # kit 2 (key 2); hidden when config.STORY_MODE is off
MENU_STORY_NOTE = "Kit No. 2"
MENU_STORY_LINE = "Short stories, against the clock"   # no count: the picker's grows (stories.STORY_ORDER)
MENU_QUIT = "Quit"
MENU_QUIT_KEY = "Esc"
PICKER_TITLE = "Story"
PICKER_TAGLINE = "Pick a kit. Mind the clock."
PICKER_CONTENTS = "{n} stories, {n} clocks"   # under MENU_CONTENTS_TITLE on the story picker
PICKER_CONTENTS_JOKE = "Spare time not included"
PICKER_TUTORIAL_LINE = "Learn to fly"         # the first line on the tutorial's card (kit 0) on the story picker
PICKER_PAUSED = "Paused: {label} {time}"     # a run put down with Esc; picking the story carries it on
PICKER_RESTART = "Start over"                 # ... or this row begins that story again from the top
PICKER_RESTART_KEY = "R"                      # its key cap (the key itself is RESTART_KEY in game/scenes/menu.py)
MENU_BACK = "Back"
MENU_BACK_KEY = "Esc"
MENU_ESC_AGAIN = "{key:esc} again for the menu. Your rocket will wait."     # the first Esc in flight or the workshop
MENU_ESC_AGAIN_STORY = "{key:esc} again for the menu. The story waits here."   # ... in a story's flight
MENU_STORY_NOT_READY = "That story is still drying on the sprue. Try free flight!"
MENU_CONTROLS = "Controls"                # a small row on the lid, over Quit: the Controls page (Stage 7.5c)
MENU_MUSIC_ON = "Music: on"               # the lid's settings row (game/music.py): music on or off
MENU_MUSIC_OFF = "Music: off"
MENU_MUSIC_KEY = "M"
MENU_CONTROLS_KEY = "C"                   # its key cap (the key itself is CONTROLS_KEY in game/scenes/menu.py)


# --------------------------------------------------------------------------
# Controls: the Controls page (game/scenes/controls.py, game/ui/controls.py). A row is a key cap or a
# button picture and a line from ACTION_LABELS. Keep the lines short: the list is about 290 logical
# pixels wide at 1024 x 576, the cap takes about 60 of them, and the pixel face is about 6 a letter.
# --------------------------------------------------------------------------
ACTION_LABELS: dict[str, str] = {
    # flight
    "stage": "Light the engine; next stage",
    "steer_left": "Steer left",
    "steer_right": "Steer right",
    "throttle_up": "Throttle up",
    "throttle_down": "Throttle down",
    "full_throttle": "Full power",
    "cut_engine": "Engine off",
    "sas": "Steering help",
    "warp_slower": "Slower time",
    "warp_faster": "Faster time",
    "zoom_in": "Zoom in",
    "zoom_out": "Zoom out",
    "map": "Map",
    "escape_tower": "Escape tower",
    "parachute": "Parachute",
    "hide_hud": "Hide the HUD",
    "hide_hints": "Hide the key hints",
    "restart": "Back to the pad, same rocket",
    "to_workshop": "Back to the workshop",
    # the cards
    "card_carry_on": "Flight card: carry on",
    "card_again": "Flight card: fly again",
    "card_workshop": "Flight card: workshop",
    "story_retry": "Hint card: try again",
    "story_skip": "Hint card: skip, or crew flies",
    "story_end_menu": "Story card: to the stories",
    "story_end_again": "Story card: play again",
    # the workshop
    **{f"part_{n}": f"Part {n % 10} on the sprue" for n in range(1, 11)},
    "part": "A part, by its number",          # the one row for part_1 .. part_10 (fixed: the sprue shows them)
    "prev_part": "Previous part",
    "next_part": "Next part",
    "move_pointer": "Move the pointer",
    "pointer_click": "Pick, place or press",
    "remove_part": "Remove a part",
    "mirror": "Mirror",
    "rename": "A new name",
    "next_goal": "Next goal",
    "launch": "Launch",
    # a story
    "story_next": "Next line",
    **{f"choice_{n}": f"Choice {n}" for n in range(1, 10)},
    "choice": "A choice, by its number",      # the one row for choice_1 .. choice_9 (fixed: the choices show them)
    "choice_up": "Choice above",
    "choice_down": "Choice below",
    # the menus (shown, never changed)
    **{f"kit_{n}": f"Kit {n}" for n in range(10)},
    "kit": "A kit, by its number",            # the one row for kit_0 .. kit_9
    "menu_up": "Up",
    "menu_down": "Down",
    "menu_choose": "Choose",
    "menu_back": "Back",
    "picker_restart": "Start a story over",
    "tab_prev": "Tab to the left",
    "tab_next": "Tab to the right",
}
# The game's own keys, shown at the foot of the Menus group and never changed (they are not actions)
CONTROLS_APP_LABELS: dict[str, str] = {
    "esc": "Back; twice for the menu",
    "f3": "Frame times",
    "f12": "Save a screenshot",
    "controls": "This page, from the lid",
    "music": "Music on or off, on the lid",
}
CONTROLS_TITLE = "Controls"
CONTROLS_TABS: dict[str, str] = {"keyboard": "Keyboard", "playstation": "PlayStation", "xbox": "Xbox"}
CONTROLS_GROUPS: dict[str, str] = {"flight": "Flight", "cards": "Cards", "workshop": "Workshop", "story": "Story",
                                   "menus": "Menus"}
CONTROLS_SPAN = "{first}-{last}"          # the cap of a numbered row: "1-0", "0-9"
CONTROLS_FIXED = "fixed"                  # marks a row that cannot be changed
CONTROLS_NOT_SET = "not set"              # a row with no key or button on this tab
CONTROLS_PICTURES = "Button pictures"     # the pad tabs' row: which pictures a pad shows
CONTROLS_PICTURE_CHOICES: dict[str, str] = {"auto": "Auto", "playstation": "PlayStation", "xbox": "Xbox"}
CONTROLS_RESET = "Reset to defaults"      # the last row of every tab
CONTROLS_INPUTS = {"keyboard": "Keys:", "pad": "Buttons:"}     # the side panel: every input the row has ...
CONTROLS_INPUTS_NONE = {"keyboard": "No key yet.", "pad": "No button yet."}   # ... or that it has none
# The side panel's line about the chosen row
CONTROLS_CHANGE = "{key:menu_choose} changes it."
CONTROLS_WHY_FIXED = "The menus keep their keys, so nobody gets lost."
CONTROLS_WHY_NUMBERS = "The number keys follow the numbers on screen."
CONTROLS_WHY_STICK = "The left stick always moves the pointer."
CONTROLS_WHY_APP = "The game keeps this one for itself."
CONTROLS_WHY_PICTURES = "For a controller that shows the wrong pictures. {key:menu_choose} picks the next."
CONTROLS_WHY_RESET = "Every control on this tab back as it came. {key:menu_choose} does it."
CONTROLS_NO_PAD = "Plug in a controller to change these."
# Changing a row: the side panel asks, then a note says what happened
CONTROLS_ASK_KEY = "Press a key for {action}."
CONTROLS_ASK_BUTTON = "Press a button for {action}."
CONTROLS_ASK_CANCEL: dict[str, str] = {"keyboard": "Esc cancels.", "playstation": "Options cancels.",
                                       "xbox": "Menu cancels."}
CONTROLS_DONE = "{action}: now {key}."
CONTROLS_SWAPPED = "{key} was on {other}, so they swapped: {other} has {old} in its place."
CONTROLS_TAKEN = "{key} was on {other}, which has none now."
CONTROLS_TAKEN_SPARE = "{key} was on {other}, which still has {first}."   # the other keeps its other inputs
CONTROLS_RESERVED = "{key} belongs to the game itself. Try another."
CONTROLS_RESERVED_FIXED = "{key} is for {other}, which stays as it is. Try another."
CONTROLS_TIMED_OUT = "Nothing pressed, so nothing changed."
CONTROLS_CANCELLED = "Left as it was."
CONTROLS_RESET_DONE = "{tab} controls are back as they came."
CONTROLS_PICTURES_SET = "Button pictures: {choice}."
CONTROLS_NOT_SAVED = "Changed, but it could not be saved."
# The key strip along the page's foot: (what the keys do), by the actions in game/scenes/controls.py
CONTROLS_HINTS: dict[str, str] = {"move": "Pick", "change": "Change", "tab": "Tab", "back": "Back",
                                  "cancel": "Cancel"}


# --------------------------------------------------------------------------
# Controllers (game/input/pad.py; the App shows these through the scene's notify)
# --------------------------------------------------------------------------
PAD_READY = "{name} is ready."                                      # a pad was plugged in
PAD_GONE = "The controller is unplugged. The keyboard has it now."  # the last pad was pulled out

# --------------------------------------------------------------------------
# Key words: how a sentence says a key (game/content/key_words.py fills {key:ACTION} with these)
# --------------------------------------------------------------------------
# A keyboard key by its cap (as the key strip prints it). A key not listed is said as its cap: "Z", "Enter".
KEY_WORDS: dict[str, str] = {
    "Space": "Space",
    ".": "the full stop key", ",": "the comma key",
    "=": "the equals key", "-": "the minus key", "+": "the plus key", "/": "the slash key",
    ";": "the semicolon key", "'": "the quote key", "#": "the hash key", "`": "the backquote key",
    "[": "the left bracket key", "]": "the right bracket key", "\\": "the backslash key",
    "Up": "the up arrow", "Down": "the down arrow", "Left": "the left arrow", "Right": "the right arrow",
}
# A pad's inputs by SDL's position names (game/input/defaults.py), per family; any other pad says Xbox's.
_PAD_STICK_WORDS: dict[str, str] = {
    "dpad_up": "D-pad up", "dpad_down": "D-pad down", "dpad_left": "D-pad left", "dpad_right": "D-pad right",
    "lstick_left": "stick left", "lstick_right": "stick right", "lstick_up": "stick up", "lstick_down": "stick down",
    "rstick_left": "right stick left", "rstick_right": "right stick right",
    "rstick_up": "right stick up", "rstick_down": "right stick down",
    "lstick": "the left stick", "rstick": "the right stick", "guide": "the Home button",
}
PAD_WORDS: dict[str, dict[str, str]] = {
    "playstation": {
        "south": "Cross", "east": "Circle", "west": "Square", "north": "Triangle",
        "back": "the Create button", "start": "the Options button",
        "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2", "l3": "L3", "r3": "R3",
        **_PAD_STICK_WORDS,
    },
    "xbox": {
        "south": "A", "east": "B", "west": "X", "north": "Y",
        "back": "the View button", "start": "the Menu button",
        "l1": "LB", "r1": "RB", "l2": "LT", "r2": "RT", "l3": "LS", "r3": "RS",
        **_PAD_STICK_WORDS,
    },
}
KEY_WORD_ON_KEYBOARD = "{key} on the keyboard"   # an action the pad has no button for ("R on the keyboard")
KEY_WORD_ON_PAD = "{key} on a controller"        # ... and one only a pad has (no sentence names one today)
KEY_WORD_UNSET = "its key"                       # an action with no key or button at all

# --- app-shell ---
# Pause (game/pause.py, drawn by game/ui/pause_plate.py; DECISIONS entry 71): the first Esc or Options / Menu in a
# flight, or leaving the window, holds the game. The plate's rows, in order, as (default key cap, words); the caps
# are swapped for the device in use through the "flight_card" actions (Esc becomes Options / Menu on a pad), and a
# row that cannot be done now is left out (no workshop in a story, no flying again while the crew fly).
PAUSE_TITLE = "PAUSED"
PAUSE_ROWS: dict[str, tuple[str, str]] = {
    "carry_on": ("Space", "Carry on"),
    "again": ("R", "Fly again"),
    "workshop": ("B", "Workshop"),
    "menu": ("Esc", "Menu"),
}
# Esc or Options / Menu on the lid asks once before quitting (App.escape; DECISIONS entry 72)
MENU_QUIT_AGAIN = "{key:esc} again to quit. Your progress is saved."
MENU_QUIT_AGAIN_UNSAVED = "{key:esc} again to quit."     # ... in a run that keeps its saves in memory (--fresh, scripted)
# The box a crash leaves (main.py; DECISIONS entry 74). CRASH_NOTE_SAVED follows the body when a note was written.
CRASH_TITLE = "Far Lantern had to stop"
CRASH_BODY = "Something went wrong and the game had to stop. Sorry about that."
CRASH_NO_GL = ("Far Lantern could not open its window. It needs graphics that can do OpenGL 3.3, "
               "and this computer did not offer it.")
CRASH_NOTE_SAVED = "A note about what happened is saved here:\n{path}\nSending it to whoever shared the game helps them mend it."
CRASH_NOTE_TERMINAL = "The details are in the terminal."

# --- hud-goals-keys ---
# Be Fast in free flight (game/scenes/flight_goals.py). {goal} is a goal's name (GOAL_NAMES), {blurb} its
# line (GOAL_BLURBS, which ends with a full stop), {par} and {time} clock readings ("01:00").
GOAL_SPLITS = "On the way: {goals} in {time}."     # two or more goals met on the way, in the same moment
GOAL_SPLITS_JOIN = " and "                          # ... their names joined with this
GOAL_LIFTOFF = "The goal: {blurb}"                  # under "Liftoff.", while the goal has no best yet ...
GOAL_LIFTOFF_PAR = "Par {par}."                     # ... and its par, said next (a line of its own)
GOAL_NEXT = "Next: {goal}. {blurb}"                 # once the goal is met: the one the next flight will time

# --- free-flight-teaching ---
# --------------------------------------------------------------------------
# Free flight's climb, taught on numbered call-outs after the opening's Space (game/scenes/flight_callouts.py),
# one plate at a time, pointed at the rocket: (key cap, what it says). The cap is a plain keyboard cap the scene
# swaps for the device in use; None is a plate with no key (it says what it waits for). A key on a plate means
# press it now.
# --------------------------------------------------------------------------
FLIGHT_STEPS: dict[str, tuple[str | None, str]] = {
    "lean": ("A  D", "Lean over a little"),          # 2: just after liftoff
    "engine_off": ("X", "Engine off"),               # 3: from "High enough!"
    "nose_flat": ("A  D", "Turn the nose flat"),     # 4: coasting up to the high point, the nose not yet flat ...
    "coast_top": (None, "Coast to the top"),         # ... flat, with the top still a way off
    "burn_top": ("Z", "Burn flat at the top"),       # ... at the top (drawn pressed while it burns)
    "in_orbit": ("X", "In orbit. Engine off"),       # ... the low point out of the air, the engine still burning
    "chute": ("C", "Parachute"),                     # 5: any free flight, falling with a packed parachute
}
# A safe coast at normal time (an orbit, or a moon met ahead), once a flight (game/scenes/flight_nudges.py)
COAST_HINT = "{key:warp_faster} hurries time, {key:warp_slower} slows it."   # short: three lines at most at 1024x576
