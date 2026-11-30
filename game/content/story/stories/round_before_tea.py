"""Round Before Tea: your first flight, taught over the radio. About three minutes (the tutorial, kit 0).

    morning -> first_up (flight) -> first_home (flight) -> ending_home -> card
    with Gauge's dare (twice):  ... first_up -> second_round (flight) -> first_home -> ending_twice -> card
    the tea (the clock) first, at any point: ending_tea -> card

Gauge's dare. The morning ends on one choice that carries: "Just once round."
or "Twice round. Why not?" (the script's `twice` variable). Taken, the climb
is followed by the dare's own flight, second_round: once more round Earth
(one "lap" step, no key), starting fresh in the home flight's orbit, so the
lap ends where first_home starts. It counts the clock in real seconds too,
so faster time is how the dare beats the tea (a lap is 96 s at 1x). Then
first_home as always, its first line saying "Twice round", and down before
the tea is ending_twice (Twice Round), the best ending. Declined, the
tutorial is exactly the lesson it was; only a few lines are new.

A gentle prequel to Frost Morning, in its world: Earth, the booster shop, the
lantern-folk, Tallow and Gauge, some while before the Long Lantern flies.
TEA IN 03:30 (tuning.CLOCK_S) is set in the morning scene and runs while the
rocket flies (a scene holds the clock), until it is down again. Both flights
count it in real seconds
(Flight.warp_spends_clock False), so the lesson in faster time never burns the
tea. When it runs out mid-flight the director ends the flight (Beat.interrupt:
radio_tea_poured plays first) and the story goes to ending_tea: Tallow calls
you in, and you finish after (after the dare, Gauge owns his hopeful chart).
Every ending is kind.

Each flight's objectives are the lesson, one key a step, in order, and each
step names its own call-out (Objective.callout). The call-out shows its key
only once the key is due (steps.callout_now); before that its plate has no key
and says what it waits for (text.CALLOUT_WAITS), so a key on a plate always
means "press it now". Every step is ticked on the real event or state:

    first_up    Space (liftoff), A D (lean, tuning.TEA_LEAN_DEG), X (engine off; its key shows once HIGH
                passes TEA_HIGH_POINT_M, the air plus HIGH_POINT_CLEAR_M), T until PROGRADE (ticks once
                the nose has come round), . (faster time; the director drops it back to 1x just before
                the high point and whenever the engine is lit: story_director.WARP_TO_HIGH_POINT; the
                top reached without it ticks it too), Z at the top (its key shows tuning.TOP_KEY_S
                before it) until in orbit
    first_home  T until RETRO (the nose round), Z until the line dips into the air (deorbit), X ("cut"),
                C (the canopy opens; the steering help goes to HOLD then: CHUTE_STEERING), W below
                EASE_ALT_M until the throttle reaches EASE_THROTTLE ("ease"), land under
                TEA_MAX_TOUCHDOWN (its call-out: S if it climbs, W if it falls too fast)
    second_round    the dare only: once more round ("lap"; its plate reads "Once more round", no key).
                Halfway round (TEA_LAP_HALF_S sim seconds, so at any speed of time) Gauge says so

The home flight has no map step (M), though the plan had one: the home
world's map is framed to fit its moons' orbits, so the world and the line
shrink to a dot there, while the flight view at orbit height already shows the
whole world, the line and the air. The map is for the moons, another day.
(Earth's only moon is 14 km out, but the map still spans about 36 km round
Earth, as it did round the old home world: flight_camera.MAP_MOON_RADII.)

A step whose key has been due a few seconds, with nobody pressing it, gets one
radio line that says how ("stalled:<id>"; never while the nose comes round or
the chute waits for the air). A crash is part of the lesson: the hint card,
worded for the step in hand (text.QUEST_FAIL_HINTS "<reason>:<step>"), and R.
Both flights also fail when the rocket is adrift (leaving Earth's pull, or in
orbit with a dry tank), so nobody drifts until the tea is poured. The up
flight fails on coming back down too (off_target: an early X lands it back on
the pad, and the lean is already ticked, so a fresh start is the way on).

The rocket is game.sim.mission_designs()["first_flight"] (the Teaspoon): a
small, gentle rocket on legs with a parachute. Its mission start is a low
orbit some way short of the pad (MissionStart.orbit_lead_deg); the climb puts
it on the pad (story_director.StoryDirector.place), and the home flight raises
that orbit to TEA_HOME_ORBIT_M with its tank at TEA_HOME_FUEL, so a first
burn back comes down in daylight, near home. The cast are
Frost Morning's Tallow and Gauge, with the same jars and voices.
"""
from __future__ import annotations

from game.content.story import tuning as T
from game.content.story.cast import CastMember, FlameStyle, Voice, narrator
from game.content.story.model import FACE_WORDS, HAND_WORDS, NOD_WORDS, Beat, FaceRule, Story, frozen
from game.content.story.quests import Flight, Objective, Quest, Start, Trigger

ID = "round_before_tea"
SYSTEM = "sol"                     # game.sim.SYSTEMS
HOME = "earth"
DESIGN = "first_flight"             # game.sim.mission_designs()

CAST = (
    # The apprentice: the free-flight lantern jar, as in Frost Morning.
    CastMember(ID, "YOU", "lantern", Voice(base_hz=330.0, syllables_per_s=11.0, spread=0.18),
               flame=FlameStyle("flame_core", "flame_mid", "flame_edge", "hull_alt"), steadiness=0.5),
    # Frost Morning's seal engineer: dented copper jar, slow steady flame, low and slow.
    CastMember(ID, "TALLOW", "copper_dented", Voice(base_hz=150.0, syllables_per_s=7.5, spread=0.10),
               flame=FlameStyle("flame_core", "window_glow", "flame_edge", "smoke"), steadiness=0.9),
    # Frost Morning's weather keeper: thin jar with a thermometer. Quick and precise.
    CastMember(ID, "GAUGE", "thin_thermometer", Voice(base_hz=290.0, syllables_per_s=12.0, spread=0.06),
               flame=FlameStyle("flame_core", "marker_pe", "trim_alt", "hull_alt"), steadiness=0.6),
    narrator(ID),
)

TEA = (Trigger("clock:warning", "radio_tea_warning"), Trigger("clock:out", "radio_tea_poured"),
       Trigger("event:crash", "radio_crashed"))

FIRST_UP = Quest("first_up", Flight(
    SYSTEM, Start("pad", HOME), "day", design=DESIGN,
    objectives=(
        Objective("first_up", "light", "liftoff", HOME, callout="light"),
        Objective("first_up", "lean", "lean", HOME, angle=T.TEA_LEAN_DEG, callout="lean"),
        Objective("first_up", "off", "engine_off", HOME, callout="engine_off"),
        Objective("first_up", "prograde", "steering", HOME, sas="prograde", callout="prograde"),
        Objective("first_up", "warp", "warp", HOME, callout="warp"),
        Objective("first_up", "orbit", "reach_orbit", HOME, callout="full"),
    ),
    triggers=(
        Trigger("stalled:light", "radio_light_stall", delay=T.STALL_S),
        Trigger("event:liftoff", "radio_liftoff"),
        Trigger("stalled:lean", "radio_lean_stall", delay=T.TEA_LEAN_STALL_S),
        Trigger("objective:lean", "radio_leaning"),
        Trigger("stalled:off", "radio_off_stall", delay=T.TEA_OFF_STALL_S),
        Trigger("objective:off", "radio_coasting_up"),
        Trigger("stalled:prograde", "radio_prograde_stall", delay=T.TEA_QUICK_STALL_S),
        Trigger("objective:prograde", "radio_prograde"),
        Trigger("stalled:warp", "radio_warp_stall", delay=T.TEA_QUICK_STALL_S),
        Trigger("objective:warp", "radio_warp"),
        Trigger("stalled:orbit", "radio_orbit_stall", delay=T.TEA_QUICK_STALL_S),
        Trigger("objective:orbit", "radio_orbit"),
        Trigger("off_target", "radio_landed_back"),
    ) + TEA,
    fail_on=("crashed", "off_target", "adrift"),
    warp_spends_clock=False,
))

FIRST_HOME = Quest("first_home", Flight(
    SYSTEM, Start("orbit", HOME, altitude=T.TEA_HOME_ORBIT_M), "day", design=DESIGN,
    objectives=(
        Objective("first_home", "retro", "steering", HOME, sas="retrograde", callout="retrograde"),
        Objective("first_home", "burn", "deorbit", HOME, callout="burn"),
        Objective("first_home", "off", "cut", HOME, callout="engine_off"),
        Objective("first_home", "chute", "chute_open", HOME, callout="chute"),
        Objective("first_home", "ease", "ease", HOME, callout="ease"),
        Objective("first_home", "land", "land_anywhere", HOME, max_speed=T.TEA_MAX_TOUCHDOWN, callout="land"),
    ),
    triggers=(
        Trigger("start", "radio_home"),
        Trigger("stalled:retro", "radio_retro_stall", delay=T.TEA_HOME_STALL_S),
        Trigger("objective:retro", "radio_retro"),
        Trigger("stalled:burn", "radio_burn_stall", delay=T.TEA_HOME_STALL_S),
        Trigger("objective:burn", "radio_burn"),
        Trigger("stalled:off", "radio_cut_stall", delay=T.TEA_QUICK_STALL_S),
        Trigger("objective:off", "radio_coasting_down"),
        Trigger("stalled:chute", "radio_chute_stall", delay=T.TEA_CHUTE_STALL_S),
        Trigger("objective:chute", "radio_chute_open"),
        Trigger("stalled:ease", "radio_ease_stall", delay=T.TEA_EASE_STALL_S),
        Trigger("objective:ease", "radio_eased"),
        Trigger("objective:land", "radio_down"),
        Trigger("too_fast", "radio_too_fast"),
    ) + TEA,
    fail_on=("crashed", "too_fast", "landed_early", "adrift"),
    fuel=T.TEA_HOME_FUEL,
    warp_spends_clock=False,
))

# Gauge's dare (the script's `twice`): once more round, from the home flight's own orbit and fill, so the lap
# ends where first_home starts. Nothing to press; a burn that lands it, or leaves Earth, is flown again (R).
SECOND_ROUND = Quest("second_round", Flight(
    SYSTEM, Start("orbit", HOME, altitude=T.TEA_HOME_ORBIT_M), "day", design=DESIGN,
    objectives=(
        Objective("second_round", "lap", "lap", HOME, callout="lap"),
    ),
    triggers=(
        Trigger("start", "radio_again"),
        Trigger("after_start", "radio_halfway", delay=T.TEA_LAP_HALF_S, unless="lap"),
        Trigger("objective:lap", "radio_twice_round"),
        Trigger("off_target", "radio_landed_back"),
    ) + TEA,
    fail_on=("crashed", "off_target", "adrift"),
    fuel=T.TEA_HOME_FUEL,
    warp_spends_clock=False,
))

BEATS = (
    Beat("morning", "scene", knot="morning", next="up", on_out="ending_tea"),
    Beat("up", "flight", quest="first_up", next="home", branch=(("twice", "second_round"),), on_out="ending_tea",
         interrupt=True),
    Beat("second_round", "flight", quest="second_round", next="home", on_out="ending_tea", interrupt=True),
    Beat("home", "flight", quest="first_home", next="ending_home", branch=(("twice", "ending_twice"),),
         on_out="ending_tea", interrupt=True, stops_clock=True),
    Beat("ending_twice", "scene", knot="ending_twice", next="card", ending="twice", stops_clock=True),
    Beat("ending_home", "scene", knot="ending_home", next="card", ending="home", stops_clock=True),
    Beat("ending_tea", "scene", knot="ending_tea", next="card", ending="tea", stops_clock=True),
    Beat("card", "card"),
)

STORY = Story(
    ID,
    cast=frozen({m.key: m for m in CAST}),
    beats=BEATS,
    quests=frozen({q.id: q for q in (FIRST_UP, SECOND_ROUND, FIRST_HOME)}),
    sites=frozen(T.TEA_SITES),
    endings=("twice", "home", "tea"),        # best first: the picker shows the best one reached
    radio_knots=("radio_light_stall", "radio_liftoff", "radio_lean_stall", "radio_leaning", "radio_off_stall",
                 "radio_coasting_up", "radio_prograde_stall", "radio_prograde", "radio_warp_stall", "radio_warp",
                 "radio_orbit_stall", "radio_orbit", "radio_landed_back",
                 "radio_again", "radio_halfway", "radio_twice_round",
                 "radio_home", "radio_retro_stall", "radio_retro", "radio_burn_stall", "radio_burn",
                 "radio_cut_stall", "radio_coasting_down", "radio_chute_stall", "radio_chute_open",
                 "radio_ease_stall", "radio_eased", "radio_down",
                 "radio_too_fast", "radio_tea_warning", "radio_tea_poured", "radio_crashed"),
    places=("shop", "pad"),
    faces=FaceRule(FACE_WORDS + HAND_WORDS + NOD_WORDS, narration_only=False,
                   why="the lantern-folk have no faces and no hands: show it in the flame "
                       "(it sinks, leans, gutters, brightens)"),
)
