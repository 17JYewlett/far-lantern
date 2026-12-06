"""Story mode's numbers: clocks, places, objective limits, the abort's timing, run-time budgets, the format.

Everything a designer might nudge while tuning the stories lives here, not
inside the logic or the story modules (stories/). Values marked "first guess"
have not been flown by a person yet.

Units: metres, seconds, degrees Celsius. Angles are world angles in radians
(what `vessel.up_angle()` reports and `World.place_landed` takes).
"""
from __future__ import annotations

from dataclasses import dataclass

from game.sim import missions as _missions
from game.sim.system_gen import MARS_BASE_ANGLE, PAD_ANGLE, SYSTEM as _SOL


@dataclass(frozen=True)
class Site:
    """A named place on a world's surface."""

    body: str            # body id, e.g. "earth"
    angle: float         # world angle of the place, radians


# ==========================================================================
# The run-time rule (docs/DECISIONS.md, entry 33)
# ==========================================================================
RUN_TIME_MAX_S = 300.0             # every story, played start to finish by someone new, in at most 5 minutes
RUN_TIME_S: dict[str, float] = {   # the run time the story picker shows
    "frost_morning": 270.0,        # typical first run about 4:00 to 4:30
    "red_dust": 240.0,             # the picker's "About 4 min". 2026-11-30 review: the smoke's hop route takes 3:48, so
                                   # a first run is more like 4:00 to 4:30; 270 would say "About 5 min" (a pinned test
                                   # in tests/test_story_stories.py reads "About 4 min": the person's call)
    "round_before_tea": 180.0,     # the tutorial: a first run about 3:00 (the scripted smoke pilot, quick, takes 1:53;
                                   # with Gauge's dare, once more round at 10x, 2:07)
    "io_eruption": 240.0,          # Warm Ground: a first run about 3:30 to 4:00 (the smoke's pilot, quick, about 3:00)
}

# ==========================================================================
# The clocks (clock.py). Spent only in flight (2026-11-28 playtest: a scene holds the clock, so reading
# costs no flying time; docs/DECISIONS.md, entry 48). Time warp spends them, except in a flight with
# Flight.warp_spends_clock False (Round Before Tea's: real seconds, so its lesson in warp keeps the tea).
# Shortened to keep the pressure: each is the old clock less the reading the smoke's scripted winning run
# spent on it (tools/story_smoke.py), to a multiple of 15 s, so about as much is left at the end as before:
#   frost_held   225 s less 79 s of talk = 146 -> 150; left at the meeting's end 122 s before, about 126 now
#   red_rescued  270 s less 47 s of talk = 223 -> 225; left in orbit 145 s before, about 147 now
#   tea_home     240 s less 25 s of talk = 215 -> 210; left at home 168 s before, about 163 now
# ==========================================================================
CLOCK_S: dict[str, float] = {      # DAWN IN 02:30, STORM IN 03:45, TEA IN 03:30 (the whole run, failures included, stays near 5 minutes)
    "frost_morning": 150.0,        # final (Stage 7, 2026-11-28). The dawn clock only bounds the flying before the meeting
                                   # (the meeting stops it; launch, ending and card follow). The smoke's frost_held flies the
                                   # joint test by its call-outs (Space after 0.9 s, 22.7 s to the pad) and spends 24.1 s:
                                   # 120 + 24.1 = 144 -> 150, so 02:06 is left at the meeting (Gauge's "two and a half minutes")
    "red_dust": 225.0,             # leaves room for one missed landing before the snug ending (the scripted descent is 54 s)
    "round_before_tea": 210.0,     # flying only: a crash and a second go still make it (the scripted pilot flies 47 s)
    "io_eruption": 180.0,          # ERUPTION IN 03:00, held in the call. The descent (a 25 s coast, then the burn and the
                                   # fall: the smoke's pilot lands in about 40 s) and the camp's two spends (Fenn's case,
                                   # @spend 40; the full tank, @spend 30) share it: a clean descent leaves room for both
                                   # (about 70 s left at liftoff), one retry for one of them, two retries for neither
}
CLOCK_WARN_S: dict[str, float] = {     # seconds left when the clock decal turns to its warning state
    "frost_morning": 60.0,             # a round minute, so the radio can say it
    "red_dust": 60.0,
    "round_before_tea": 60.0,
    "io_eruption": 60.0,
}
CLOCK_DANGER_S: dict[str, float] = {   # seconds left when it turns to danger (the hot red)
    "frost_morning": 30.0,
    "red_dust": 30.0,
    "round_before_tea": 30.0,
    "io_eruption": 30.0,
}

# ==========================================================================
# Frost Morning
# ==========================================================================
FROST_SITES: dict[str, Site] = {
    "pad": Site("earth", PAD_ANGLE),
}
# Beat 2, the Cold Booster Joint Test (quest "cold_soak"): lift off in the Sample Kettle, carry the pressurised
# test joint above the air, soak it there while Gauge pulses the pressure, then the chute and home to the pad.
SOAK_S = 3.0                       # "soak": sim seconds in all above the air (Earth's top, 140 m). The Sample Kettle
                                   # flown straight up (10 % fuel) leaves the air 4.2 s after liftoff, tops out at
                                   # 197 m at 8.4 s and is back in the air at 12.6 s: 8.5 s above it, so 3 s ticks
                                   # just before the top, and the pressure-pulse radio line ends before the canopy
                                   # opens at 140 m (measured 2026-11-28, Stage 4)
SOAK_CHUTE_STALL_S = 5.0           # the C after the soak: its helper line ("stalled:chute") after this many real
                                   # seconds, once the pulse line has been heard. C pressed even 7 s after the soak
                                   # ticks (90 m up, falling) still lands at 4.6 m/s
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
DESCENT_FUEL = 0.75                # the descent's tanks (six months to get here): the scripted landing uses 0.31,
                                   # so it lands with about 0.44, about what the hop starts with (HOP_FUEL)
CLIMB_FUEL = 0.5                   # the climb home starts with the tanks this full, the base topping them up (R too).
                                   # Flown by the gravity-turn autopilot (seed 7) with the crew and the rock, orbit
                                   # with left: the engine 0.19 (26 s), the samples 0.23 (20 s), nothing 0.25 (18 s).
                                   # 2026-11-30, review: 0.4 -> 0.5. The climb is final (a crash: ending_silence), and
                                   # at 0.4 the engine climb left 0.11 (sloppier climbs, steep or to 250-400 m, left
                                   # 0.03-0.08): no margin for a first pilot. The heavy climb is still the tightest
ENGINE_KG = 400.0                  # cargo 1: Juno's broken ascent engine, heavy (the tight climb)
SAMPLES_KG = 120.0                 # cargo 2: Pip's year of samples (a little tight)
TANK_FUEL = 0.7                    # cargo 3: the base's spare tank tops the climb up to this: 0.41 left, comfortable
HOP_FUEL = 0.4                     # the hop over from a far landing (R too): a hop of 100-950 m, cut when the path
                                   # meets the base and braked on RETRO, uses 0.14-0.28 and takes 20-60 s
WALK_S = 90.0                      # the walk's storm clock: its two "@spend 45" (Rhee: "a minute and a half")
ROCK_MASS_KG = 5.0                 # Pip's Mars rock ("Four Minutes"), carried on the climb when took_rock is 1
EARTH_LATE_AFTER_START_S = 25.0    # Mission's first late message, seconds into the descent
EARTH_LATE_AFTER_LIFTOFF_S = 10.0  # and its second, seconds after the climb home lifts off

# ==========================================================================
# Io (the "io_eruption" story, in the sim's "sol" system: Io is radius 150 m, gravity 1.0, airless, a moon
# of Jupiter). The rocket is game.sim.mission_designs()["io_lander"]; its start is MISSION_STARTS["io_lander"]
# (a 40 m orbit, 90 degrees short of the camp, the tank IO_FUEL full). Flown headless 2026-11-30, seed 7.
# ==========================================================================
_IO_RADIUS_M = next(b.radius for b in _SOL if b.id == "io")
IO_VENT_FROM_CAMP_M = 18.0         # Marmalade, next door: the vent is this far from the camp along the ground,
                                   # counter-clockwise, the way the descent's orbit and the climb both go. So she
                                   # stands past the camp, on the far side from where a descent cut on the mark comes
                                   # to rest (the smoke's X on the mark rests about 2 m short of it; an X 0.3 to
                                   # 0.45 s early rests 14 to 24 m past it, on her cone, and then the climb starts at
                                   # the camp instead: story_director.landing_place, eruption.on_her, measured
                                   # 2026-12-01): her cone (14 m wide, drawn only,
                                   # game/scenes/io_volcano.py) runs 11 to 25 m past it, 3 m beyond the camp's domes,
                                   # in the camp scene's frame beside them, and a climb that leans over early leans
                                   # toward her. The ground there is level with the camp (seed 7: within 0.1 m).
                                   # 2026-12-01: 190 -> 18 (the person: "more visuals of the eruption")
IO_SITES: dict[str, Site] = {
    "camp": Site("io", _missions.IO_CAMP_ANGLE),           # the survey camp: land here, climb from here
    "vent": Site("io", _missions.IO_CAMP_ANGLE + IO_VENT_FROM_CAMP_M / _IO_RADIUS_M),   # the volcano
}
IO_ORBIT_ALT_M = _missions.IO_ORBIT_ALT_M          # the descent's start orbit and the climb's target (40 m)
IO_CAMP_RADIUS_M = 100.0           # land this close to the camp (along the ground: a ninth of the way round Io)
IO_MAX_TOUCHDOWN = 5.0             # m/s, as Red Dust's base. The legs take 6; past that the Wick engine (2.5 m/s
                                   # without legs) hits the ground and comes off: "part_lost" with keep_parts
IO_NEAR_CAMP_M = 80.0              # a "near:camp" for Io wants these: within 80 m (30 degrees) and below 60 m, it
IO_NEAR_CAMP_ALT_M = 60.0          # fires 7 s before the burn point, as Red Dust's "near:base" does before its burn.
                                   # NEAR_BASE_M (600 m) is most of the way round Io: it would fire at once.
NEAR_BY_WORLD: dict[str, tuple[float, float]] = {  # "near:<site>" on a small world (quests.py): (ground m, height m);
    "io": (IO_NEAR_CAMP_M, IO_NEAR_CAMP_ALT_M),    # a world not listed uses NEAR_BASE_M, NEAR_BASE_ALT_M
}
IO_CLIMB_FUEL = _missions.IO_FUEL  # the climb from the camp, the tank topped up again (0.12 of 720 kg)
IO_PLUME_FUEL = 0.09               # the "through the plume" shortcut's climb: three quarters of the full fill
IO_CASE_KG = 120.0                 # the crew's heavy data case, carried on the climb as cargo (on top of the crew)
# The climb, taught (quest io_up, the tutorial's way in two burns): W to 25 %, lean a little, X when HIGH reads
# IO_OFF_HIGH_M, coast to the top (the steering help turns to PROGRADE by itself), burn sideways there. With the
# crew aboard the lander's thrust to weight is 18.9 at full power (17 with the case), and a full tank is more than
# Io's escape speed: one steady burn, however gentle, either falls back or leaves Io's pull.
# Measured 2026-12-01 through the real scene, director and keys (no drawing), seed 7, on the four loadouts: 36
# scripted pilots who do what the plates say (reaction 0.3 to 1.0 s, letting go of a key 0.1 to 0.6 s late, A or
# D, W or Z at the top) reached orbit 144 times in 144, the X at HIGH 52 to 178 (the lean plate comes first, so a
# slow pilot's X is late), with at least 33 % of the fuel left on a full tank, 13 % through the ash and 2.6 %
# through the ash with the case (the tight climb is tight). 36 more who also let go of W at 17 % and press it
# again: 132 in 144; the slowest of them (an X at HIGH 224 to 253) ran the tightest tank dry short of orbit (12,
# at once its own card, "dry:orbit": X right at HIGH 40). Six who wait at the top for Hale's "now" and act 0.3 to 1.0 s after it, W or Z: 24 in 24
# (17 when the nudge came 0.2 s before the top and the nose followed the path down). An X 2 s after its plate
# leaves Io's pull. Nobody crashed (story_climb.FALL_GUARD_S).
IO_CLIMB_MAX_THROTTLE = 0.25       # Flight.max_throttle on the climb: W stops at 25 % and Z or Space give 25 %. At 25 %
                                   # HIGH runs from 40 m to the adrift line (Io's pull ends 921 m up) in about 2 s
IO_OFF_HIGH_M = 40.0               # "Engine off at HIGH 40" (ENGINE_OFF_HIGH_BY_WORLD): the HUD's HIGH, metres above
                                   # Io's base radius (the hills top out 5.5 m up). 30 and 35 were no better: a slow
                                   # pilot's X is late because of the lean, not the mark, and a lower top falls sooner
IO_LEAN_DEG = 10.0                 # "Lean a little": the nose this far over ticks the step (the key let go of a moment
                                   # later and the hold's brake add 10 to 45 degrees more). 20 did as well; 30 leaned
                                   # slow pilots so far that their X came too late
IO_OFF_STALL_S = 0.8               # Hale's "now" for the X: real seconds after its key shows (it must come within
                                   # about 2 s of HIGH 40, or she leaves Io's pull)
IO_TOP_STALL_S = 0.6               # ... and for the W at the top: real seconds after its key shows (1.2 s before the top,
                                   # TOP_KEY_BY_WORLD), so "Nearly at the top" comes 0.6 s before it and a pilot who acts
                                   # on it 0.3 to 1.0 s later burns from 0.3 s before the top to 0.4 s after: inside the
                                   # window, 1.4 s before the top to 1.4 s after (story_climb.LEVEL_AT_TOP). It was 1.2:
                                   # the line came 0.2 s before the top, and following it left Io's pull
IO_HAND_OVER_AFTER = 2             # after this many failed climbs (landed back, adrift, the engine knocked off; a crash
                                   # is the lost ending), the hint card offers "Let Hale fly it" (Flight.hand_over)

# ==========================================================================
# Run-time budgets per beat, seconds (docs/STORY.md, the beat tables)
# ==========================================================================
BEAT_BUDGET_S: dict[str, dict[str, float]] = {
    "frost_morning": {
        # 2026-11-30 (routes): the shop has the crew's word of luck and the fork (40 -> 56); the cold soak
        # gives 5 s of its allowance for it (the smoke's call-out pilot flies it in 24 s), so every route's
        # budgets still sum under RUN_TIME_MAX_S (the longest, the dawn launch to ending_lost, 298 s)
        "shop": 56.0, "cold_soak": 85.0, "too_late": 15.0, "meeting": 60.0,
        "held": 15.0, "afternoon_launch": 30.0, "launched": 15.0, "dawn_launch": 30.0,
        "ending_held": 20.0, "ending_pulled_away": 20.0, "credits": 20.0, "card": 10.0,
        "records": 25.0, "ending_lost": 22.0,
    },
    "red_dust": {
        "call": 30.0, "down": 90.0, "far": 20.0, "hop": 40.0, "walk": 20.0, "boarding": 30.0, "up": 60.0,
        "ending_rescued": 20.0, "ending_apart": 20.0, "ending_snug": 20.0, "ending_silence": 20.0, "card": 10.0,
    },
    "io_eruption": {         # Warm Ground: every route's budgets sum to at most 260 s
        "call": 35.0, "down": 90.0, "camp": 45.0,                       # the camp has two choices and the demo
        "up": 60.0,          # the climb, taught (2026-12-01, 45 -> 60): the smoke's plate pilot takes 26 s, a slow X
                             # coasts up to a high top (a minute at 1x), and two misses and Hale flying it take 30 s
        "ending_lifted_data": 20.0, "ending_lifted": 20.0, "ending_sheltered": 22.0, "ending_ash": 20.0,
        "card": 10.0,
    },
    "round_before_tea": {
        "morning": 35.0, "up": 60.0, "second_round": 30.0, "home": 60.0,     # morning: + Gauge's dare (was 25)
        "ending_twice": 20.0, "ending_home": 20.0, "ending_tea": 20.0, "card": 10.0,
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
SPEND_MAX_S = 120.0                # the most one @spend takes off the story clock (story time, not reading time)
RUNNER_MAX_JUMPS = 1000            # jumps in a row with no line or menu before the runner calls it a loop
LINT_MAX_STATES = 20000            # how many meeting paths the lint explores before it gives up

# ==========================================================================
# Teaching steps (story engine: quests.py and steps.py, the objective kinds a tutorial flight uses).
# First guesses, not yet flown by a person.
# ==========================================================================
LEAN_DEG = 10.0                    # "lean": the nose this many degrees off straight up, after liftoff, is leaning over
STALL_S = 13.0                     # a sensible delay for a "stalled:<id>" trigger: real seconds with a step in hand
HIGH_POINT_CLEAR_M = 100.0         # "engine_off": the high point at least this far above the air (Earth's top is 140 m,
                                   # so HIGH must pass 240 m; Round Before Tea's Gauge says that number). Cut at 150 m, a
                                   # Starter could not close the orbit by full power at the high point; at 170 m it could.
                                   # 2026-11-28, story agent: 30 -> 100. A scripted novice in the tutorial's rocket (180
                                   # mixes of early and late with the lean, the cut and the burn) closed the orbit 151 times
                                   # in 180 at 30 m with a 15 degree lean, 163 at 80 m with 25 degrees, 169 at 100 m: a
                                   # higher top leaves room to fall during the burn there
ENGINE_OFF_HIGH_BY_WORLD: dict[str, float] = {     # "engine_off" on a small world: the HIGH the X waits for, metres
    "io": IO_OFF_HIGH_M,                           # above the base radius (what the HUD's HIGH reads). Unlisted: the
}                                                  # air (or the hills) plus HIGH_POINT_CLEAR_M (Earth: 240)
STEER_ALIGN_DEG = 15.0            # "steering" on PROGRADE or RETRO ticks once the nose is this close to the path's
                                   # direction: a burn the moment the mode is set went sideways or forwards (a scripted
                                   # pilot pressing Z on the tick pushed the high point to 1.2 km instead of down)
TOP_KEY_S = 2.0                    # a climb's own Z call-out shows its key this many sim seconds before the high point
                                   # (and "warp" ticks there if time was never sped up); the director's faster time stops
                                   # itself at the same moment (story_director.HIGH_POINT_SLOW_S). Z pressed 5 to 8 s
                                   # before the top sent the tutorial's rocket clean out of Earth's pull
TOP_KEY_BY_WORLD: dict[str, float] = {  # ... on a small world, its own (steps.top_key_s). Io's climb coasts slowly and
    "io": 1.2,                     # its top is gentle (about 1 m/s there). Measured 2026-12-01 through the real scene and
}                                  # keys, seed 7, on all four loadouts, a quick pilot's low top (47 m, the tightest): the
                                   # top key begun from 1.4 s before the top to 1.4 s after made orbit, W or Z (W from 2.0 s
                                   # before; sooner, the burn points up and leaves Io's pull or runs the tight tank dry;
                                   # later than 1.4 s the nose has turned UP: story_climb.FALL_GUARD_S). That needs the
                                   # nose held level past the top (story_climb.LEVEL_AT_TOP): following the path down, a
                                   # burn begun at the top or after it left Io's pull, and the window was 1.4 s to 0.4 s
                                   # before it, too narrow for Hale's nudge. At 1.2 s, a pilot who presses 0.3 to 1.0 s
                                   # after the plate burns from 0.9 s before the top to 0.2 s before it. It was 1.4
EASE_ALT_M = 40.0                  # "ease": under an open canopy, below this height (m above the ground) ...
EASE_THROTTLE = 0.2                # ... the throttle at least this (the HUD's THROTTLE reads 20%): the chute alone lands
                                   # a legged rocket at 6 to 7 m/s, over its legs' 6. At 20% the tutorial's rocket comes
                                   # down at about 5.5 m/s, and letting go of W up to about 0.8 s after the tick still
                                   # lands under 6 (scripted, 2026-11-28); much later it hovers until the tank is dry
EASE_MAX_THROTTLE = 0.45           # ... and past this, about a hover for the tutorial's rocket under its canopy, the
                                   # landing's own call-out asks for S (less), before it climbs and burns the tank dry
CLIMB_MS = 0.5                     # a landing step's own call-out: climbing faster than this (m/s) on the engine: S

# ==========================================================================
# The descents from orbit, taught on the landing step's plate (descent.py): the burn's key at the burn point,
# X as the touchdown mark reaches the place, the chute, then W, S and X near the ground, as the radio says.
# Chosen by quest id, so Red Dust's hop, the tutorial and Frost Morning keep their own plates.
# Measured 2026-12-04 through the real plates (story_overlay.step_callout) and the director, seed 7, by a
# scripted pilot who does only what the plate says (a key 0.3 to 1.0 s after it shows, a held key let go 0.1
# to 0.6 s after its plate changes, W and S at the flight scene's rate; the steering help on RETRO
# throughout), 25 mixes a world: Warm Ground 25 landings in 25, Red Dust 24 (the slowest, 1.0 s and 0.6 s,
# loses a part: a moment's climb turns its nose down on RETRO), none climbing more than 3 m after a W. In the
# real App (hidden, 1024x576, 9 of those mixes): Warm Ground 9 in 9, Red Dust 8 in 9. (Before, with W and S
# on raw fall speeds and Red Dust's W from 90 m: Red Dust 1 in 9, the pilot climbing 5 to 16 m again.)
# The smoke lands both with the autopilot; a person has not flown them.
# ==========================================================================
@dataclass(frozen=True)
class Descent:
    """How one descent from orbit is taught (DESCENTS)."""

    burn_at_m: float     # the burn's key shows once the place is this far ahead along the ground ...
    burn: str            # ... this text.CALLOUTS key ...
    throttle: float      # ... drawn pressed once the throttle is up to this
    land_below_m: float  # below this height above the ground, the landing's W, S and X take over from the burn's
    aim_past_m: float = 0.0   # X once the touchdown mark (DESCENT_X_LEAD_S on) is this far past the place


DESCENTS: dict[str, Descent] = {   # by quest id
    "io_down": Descent(30.0, "quarter", IO_CLIMB_MAX_THROTTLE, 25.0),
                                   # Hale: "At 30 metres out, W to 25%" (radio_near_camp; io_eruption.story's
                                   # header: a burn begun 15 to 50 m out lands). The X comes about 33 m up; the
                                   # landing's W is due about 20 m up, so 25 m keeps them apart. The pilots
                                   # above came down 69 m short of the camp to 21 m past it
    "down": Descent(400.0, "full", 1.0, 120.0, 40.0),
                                   # Rhee: "When the base is just ahead, Z for full power" (red_dust.story's
                                   # header: 200 to 600 m on the base's plate lands). Below 120 m (Mars's air
                                   # starts at 90, where the armed chute opens) the landing's keys judge the fall
                                   # from there: W comes at about 105 to 115 m, before Juno's "W to brake" at
                                   # the chute (it was 90 m: W from a closed throttle in thin air came too late
                                   # for a slow pilot). The canopy and the brake on RETRO shorten the slide after
                                   # the X, so it aims 40 m past the base: the pilots above came down 68 to 24 m
                                   # short of it (at 0: 93 to 54 m short, near the zone's 100 m)
}
DESCENT_X_LEAD_S = 0.7             # X shows this long before the touchdown mark reaches the place, at the thrust now:
                                   # a person's reaction. Warm Ground's burn lasts about 1.5 s, and an X 1 s late
                                   # turned the lander back 100 m and more; with 0.7 the scripted pilots above
                                   # landed 66 m short to 2 m past (in the pure sim, 0.5: up to 160 m short;
                                   # 0.9: 20 m past at best)
DESCENT_EARLY = 2.0                # a burn begun more than this many times the burn distance out: X (not yet)
# Near the ground (descent.landing_key), judged DESCENT_LOOK_S on at the push now. Both worlds: W when it would
# come down over 3.5 m/s, S when it will fall slower than 2 m/s with the engine holding it up.
DESCENT_FALL_HIGH = 0.7            # share of the step's touchdown speed: W over it ...
DESCENT_FALL_LOW = 0.4             # ... S under it. 0.3: the Red Dust pilots above stopped higher and climbed more
DESCENT_LOOK_S = 2.0               # s ahead. 1.0 and 1.5: the S came too late to stop a climb (5 to 11 m); 2.5: Red
                                   # Dust's W and S chased each other (a climb of 13 m)
DESCENT_BRAKE = 1.2                # m/s^2: W once, a moment on, a steady brake this hard could no longer bring it
                                   # down softly. Below 1.1 Red Dust's W came late (6 m/s); over 1.3 it chased the S
DESCENT_GROUND_M = 1.0             # the engine on this close to the ground (or touching), and a drop from here soft:
                                   # X, so it settles and never hovers there
DESCENT_HOLD = 0.1                 # "the engine holds it up": its push is no more than this share of its weight short

# ==========================================================================
# Round Before Tea (the tutorial: stories/round_before_tea.py). Earth, the sim's "sol" system.
# Flown by a scripted novice in the pure sim (135 mixes of early and late) before they were set.
# ==========================================================================
TEA_SITES: dict[str, Site] = {}    # no landing place: the home flight lands anywhere on Earth
TEA_LEAN_DEG = 25.0                # "lean": hold A or D until the nose is this far over. A pilot who lets go right at
                                   # 15 degrees has too little sideways speed for the burn at the top; at 30, one slow to
                                   # let go leans so far that the climb sinks
TEA_HIGH_POINT_M = 240.0           # what Gauge says HIGH must pass before X: Earth's air top plus HIGH_POINT_CLEAR_M
TEA_HOME_ORBIT_M = 280.0           # the home flight starts in this circular orbit (above TEA_HIGH_POINT_M, so its X
                                   # step, "engine_off", ticks after the burn back: the high point stays at about 280)
TEA_HOME_FUEL = 0.3                # the home flight's tank fill (what a first climb leaves, about): light enough that a
                                   # touch of W under the chute lands it, with enough for a long burn back. More is
                                   # heavier under the canopy: at 0.4 the 20% touch nears a hover and runs the tank dry
TEA_MAX_TOUCHDOWN = 6.0            # m/s, the legs' safe landing (config.SAFE_LANDING_SPEED); Gauge says it
# The helper lines ("stalled:<id>") count real seconds while a step's key is due and nobody has pressed it
# (steps.key_due): from HIGH 240 for the X, from the top for the Z, from 40 m for the W, never while the nose
# comes round or the chute waits for the air. The climb does not wait, so its helpers come quickly.
TEA_LEAN_STALL_S = 4.0             # the lean: straight up for long, at full power, is the way out of Earth's pull
TEA_OFF_STALL_S = 1.5              # the climb's X, from HIGH 240: the high point runs away fast there (an X 2.5 s late
                                   # still closed the orbit, from a 2.3 km top; much later than 3 s, she leaves Earth)
TEA_QUICK_STALL_S = 3.0            # the climb's T, faster time and Z (from the top), and the X on the way home (the
                                   # tank is dry about 4 s after the line dips): none of them waits
TEA_HOME_STALL_S = 8.0             # the way home's T and Z: in orbit, nothing hurries but the tea
TEA_CHUTE_STALL_S = 6.0            # the chute's C (not once it is armed: it opens by itself in the air)
TEA_EASE_STALL_S = 2.0             # the W under the canopy: the ground is about 6 s below 40 m
TEA_LAP_HALF_S = 48.0              # Gauge's dare (second_round): "Halfway round" this many sim seconds in, half the
                                   # TEA_HOME_ORBIT_M orbit's period (2 pi sqrt(1280^3 / 9e6) = 95.9 s), so it is
                                   # halfway at any speed of time; at 1x the lap takes the 96 s

# ==========================================================================
# Warm Ground: Marmalade (game/scenes/eruption.py and eruption_flight.py; her looks are in game/render/particles.py
# and game/scenes/io_volcano.py)
# ==========================================================================
OUT_HOLD_BY_STORY_S: dict[str, float] = {   # the clock out mid-flight: the flight holds this long before the cut
    "io_eruption": 7.0,            # (story_director.OUT_HOLD_S, 3.5 s, for a story not listed): Marmalade's waking,
}                                  # its title and the radio's two lines are seen before the next scene. A lander low
                                   # and falling pulls up through it by itself (eruption_flight.PullUp: the pilot's
                                   # hands are off); one too dry to climb clear gets OUT_HOLD_S instead
