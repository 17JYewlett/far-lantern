"""Warm Ground: a rescue from a survey camp on Io, beside a volcano that is waking up. About four minutes.

    call -> down (flight) -> camp -> up (flight) -> ending_lifted_data (the data case came)
                                                -> ending_lifted      (it stayed behind)
    the eruption (the clock) first, before the crew are aboard: ending_sheltered -> card
    a crash on the climb: ending_ash, the crew lost (cut away before the impact, told afterwards, never shown)

ERUPTION IN 03:00 (tuning.CLOCK_S) is set in the call and runs while the lander
flies (a scene holds it). Two choices at the camp spend it at once (@spend): the
volcanologist's data case, and the careful way out (a full tank, round the
plume). Either can run it out, and then the eruption comes before the crew are
aboard: everyone shelters in the old lava tube (ending_sheltered). It can run
out in the descent too (the director ends the flight: radio_erupts, "Pull up"
to a lander in the air; radio_erupts_landed, "Stay put", to one already
touching down, which sets `grounded`, so sheltered_air tells it from the
ground: sheltered_down). The hint card holds the clock. Once the
crew are aboard nothing the clock does stops the climb: it can erupt under
them (radio_erupts_below), and the climb's tension is the fuel.

The descent is a powered landing on the engine alone (Io has no air, so no
parachute): the steering help starts on retrograde (Flight.steering), the
radio teaches a gentle burn (W to 25 %, never full power: thrust to weight is
24 here, and a second of Z throws the lander out of Io's pull, "adrift"),
and the camp's plate teaches it key by key as the radio says (descent.py,
tuning.DESCENTS["io_down"]: W to 25 % 30 m out, X as the touchdown mark reaches
the camp, then W, S and X near the ground; the step's own call-out,
steps.LANDING_CALLOUT, is what it shows without the story's sites). Every
failure in the descent is a puff of smoke and R. A burn missed altogether is
one too: once the camp is more than its 100 m behind with the engine off and
the lander still in orbit ("passed", passing.py), the hint card says so and,
once it has been read, flies the run-in again by itself
(story_director.AUTO_RETRY_READ_S), not round a 110 s lap of Io in silence.
The climb starts where the descent came to rest (Start(where="last")),
three crew aboard (Flight.crew), the steering help on hold, the tank at the
camp's last fuel: the full fill round the plume, three quarters through the
ash (Loadout "plume"), the data case as cargo (Loadout "case"). Through the
ash with the case is tight. A soft landing back, drifting off past Io's pull
(Lark fetches them), or the engine knocked off with the crew safe (a tip at
liftoff, a hard set-down) is a retry; a crash is the lost ending (Beat.on_fail,
Story.lost_endings), cut away before the impact once nothing can stop it.

Marmalade stands next door, IO_VENT_FROM_CAMP_M past the camp (the "vent"
site), a toy volcano drawn only (game/scenes/io_volcano.py: no ground, no
collision). The clock drives her (game/scenes/eruption.py): a lazy sulphur
puff now and then, her caldera glowing in the last minute, and at 00:00 her
eruption, a shock ring, lava bombs on slow arcs and a gold fountain dome. In
the descent that moment knocks the camera, flashes, says MARMALADE is awake
and holds the flight OUT_HOLD_BY_STORY_S before the cut; on the climb she
erupts quietly behind the pilot (no knock, no shake); in the camp's `erupts`
the backdrop shakes. The escape endings see her from orbit (the "marmalade"
place); the lost ending keeps io_orbit at night, as it was.

An invented crew, an invented camp and an invented year: nothing real but Io and
Jupiter. The crew are people in helmets whose tinted visors hide their faces,
so the narration never describes one.

The rocket is game.sim.mission_designs()["io_lander"] (the Tinderbox):
game.sim.mission_world("io_lander") starts it in a 40 m orbit of Io, a quarter
of a lap short of the camp. The camp is tuning.IO_SITES["camp"].

The climb is taught the tutorial's way, in two burns, one plate at a time,
Hale talking it through (one steady burn cannot work on Io: a full tank is
more than Io's escape speed, so a burn either falls back or leaves Io's pull):

    lift    "W  Until it ticks": lift off on W
    power   "W  To 25%": the throttle stops there (Flight.max_throttle, tuning.IO_CLIMB_MAX_THROTTLE: W, Z and
            Space all give 25 %), and the step ticks at it ("throttle")
    lean    "A D  Lean a little" (tuning.IO_LEAN_DEG); either side reaches orbit
    off     "Wait for HIGH 40", then "X  Engine off" (Io's own engine-off HIGH: tuning.ENGINE_OFF_HIGH_BY_WORLD).
            As it ticks, the steering help turns to PROGRADE by itself (game/scenes/story_climb.py), and to UP
            if it then falls back with no thrust, so it lands on its legs (a retry) and never nose first
    orbit   "Coasting to the top" (faster time stops itself near the top: story_director.WARP_TO_HIGH_POINT),
            then "W  Burn sideways" (Io's own lead before the top: tuning.TOP_KEY_BY_WORLD; Hale's "Nearly
            at the top" IO_TOP_STALL_S after it, still before the top), until the orbit ticks; the engine stops
            by itself then. Past the top the nose is held level (story_climb.LEVEL_AT_TOP), so a late burn
            still goes sideways; a dry tank short of orbit ends the attempt at once (a retry, in the air or not)

A hint card names the real mistake for the step in hand (text.QUEST_FAIL_HINTS
"io_up": cut the engine sooner, keep it on until HIGH 40, W when its plate
shows, just before the top). After two missed climbs (tuning.IO_HAND_OVER_AFTER) the card offers a
way out beside "Fly it again": "Let Hale fly it" (the hint card's story_skip
key, G). The crew fly the same lander up from the same place (CREW_CLIMB,
Flight.hand_over: the gravity-turn autopilot after a short countdown, the
pilot's keys quiet, ERUPTION IN still on the clock), and the story goes on as
if the pilot had flown it: the case still picks Every Tremble.
"""
from __future__ import annotations

from dataclasses import replace

from game.content.story import tuning as T
from game.content.story.cast import CastMember, HelmetStyle, Voice, narrator
from game.content.story.model import FACE_WORDS, Beat, FaceRule, Story, frozen
from game.content.story.quests import Flight, Loadout, Objective, Quest, Start, Trigger
from game.content.story.steps import LANDING_CALLOUT

ID = "io_eruption"
SYSTEM = "sol"                      # the Solar System: Io is a moon of Jupiter (game.sim.system_gen.SYSTEM)
IO = "io"
DESIGN = "io_lander"
ENGINE = "engine_s"                 # the lander's one engine: losing it fails the flight (keep_parts)
CREW = 3                            # Hale, Fenn and Wren board at the camp (CREW_MASS_KG each)

CAST = (
    # The pilot of the rescue lander: the player. Never speaks a line.
    CastMember(ID, "YOU", "helmet_pilot", Voice(base_hz=300.0, syllables_per_s=11.0, spread=0.16),
               helmet=HelmetStyle("hull", "roundel", "metal_dark"), steadiness=0.5),
    # The camp chief. Calm, plain, kind; the last week of a long posting.
    CastMember(ID, "HALE", "helmet_commander", Voice(base_hz=160.0, syllables_per_s=7.5, spread=0.06),
               helmet=HelmetStyle("hull_alt", "hazard", "metal_dark"), steadiness=0.9),
    # The volcanologist. Loves the volcano (Marmalade) far too much; talks fast when it rumbles.
    CastMember(ID, "FENN", "helmet_scientist", Voice(base_hz=255.0, syllables_per_s=13.5, spread=0.24),
               helmet=HelmetStyle("window_glow", "trim", "metal_dark"), steadiness=0.25),
    # The rookie. First posting off Earth; honest about being scared, and brave anyway. Writes to Mum.
    CastMember(ID, "WREN", "helmet_engineer", Voice(base_hz=345.0, syllables_per_s=11.0, spread=0.18),
               helmet=HelmetStyle("paper", "roundel", "metal_dark"), steadiness=0.4),
    # The ship in high orbit, and the one who keeps her: unhurried, kind, sees the volcano from above.
    CastMember(ID, "LARK", "radio", Voice(base_hz=190.0, syllables_per_s=8.5, spread=0.04, volume=0.8,
                                          radio=True), steadiness=0.95),
    narrator(ID),
)

# The descent's only: the clock does not stop the climb, and a warning there cut Hale's teaching lines short
WARNING = (Trigger("clock:warning", "radio_warning"),)

DOWN = Quest("io_down", Flight(
    SYSTEM, Start("orbit", IO, altitude=T.IO_ORBIT_ALT_M), "day", design=DESIGN,
    objectives=(Objective("io_down", "land", "land_near", IO, site="camp", radius=T.IO_CAMP_RADIUS_M,
                          max_speed=T.IO_MAX_TOUCHDOWN, callout=LANDING_CALLOUT),),
    triggers=(
        Trigger("near:camp", "radio_near_camp"), Trigger("deorbit", "radio_burn"),
        Trigger("objective:land", "radio_landed_ok"),
        Trigger("off_target", "radio_landed_far"), Trigger("too_fast", "radio_too_fast"),
        Trigger("event:crash", "radio_crashed"), Trigger("adrift", "radio_adrift"),
        Trigger("clock:out", "radio_erupts", airborne=True),            # "Pull up, pilot"
        Trigger("clock:out", "radio_erupts_landed", airborne=False),    # touching down as she goes: "Stay put"
    ) + WARNING,
    fail_on=("crashed", "part_lost", "off_target", "too_fast", "adrift", "passed"),
    keep_parts=(ENGINE,),
    steering="retrograde",
))

# The climb, taught one plate at a time (the tutorial's way, in two burns): W until it ticks, W to 25 % (where
# the cap stops it), lean a little, X at HIGH 40, coast to the top (the steering help turns to PROGRADE by
# itself: game/scenes/story_climb.py), and W at the top, sideways, until the orbit ticks (the engine stops then).
CLIMB = Flight(
    SYSTEM, Start("landed", IO, site="camp", where="last"), "day", design=DESIGN,
    objectives=(
        Objective("io_up", "lift", "liftoff", IO, callout="ease"),        # "W  Until it ticks", not Space
        Objective("io_up", "power", "throttle", IO, throttle=T.IO_CLIMB_MAX_THROTTLE, callout="quarter"),
        Objective("io_up", "lean", "lean", IO, angle=T.IO_LEAN_DEG, callout="lean_little"),
        Objective("io_up", "off", "engine_off", IO, callout="engine_off"),     # "Wait for HIGH 40", then X
        Objective("io_up", "orbit", "reach_orbit", IO, callout="sideways"),   # "Coasting to the top", then W
    ),
    triggers=(
        Trigger("start", "radio_up_start"), Trigger("objective:lift", "radio_liftoff"),
        Trigger("objective:power", "radio_up_power"), Trigger("objective:lean", "radio_up_leaning"),
        Trigger("stalled:off", "radio_up_off_stall", delay=T.IO_OFF_STALL_S),
        Trigger("objective:off", "radio_up_coasting"),
        Trigger("stalled:orbit", "radio_up_top_stall", delay=T.IO_TOP_STALL_S),
        Trigger("objective:orbit", "radio_orbit"),
        Trigger("off_target", "radio_landed_back"), Trigger("adrift", "radio_adrift_up"),
        Trigger("clock:out", "radio_erupts_below"),
    ),
    fail_on=("crashed", "part_lost", "off_target", "adrift"),
    keep_parts=(ENGINE,),
    fuel=T.IO_CLIMB_FUEL,
    loadouts=(Loadout("case", 1, cargo_kg=T.IO_CASE_KG), Loadout("plume", 1, fuel=T.IO_PLUME_FUEL)),
    crew=CREW,
    steering="hold",
    max_throttle=T.IO_CLIMB_MAX_THROTTLE,
)
# "Let Hale fly it" (the hint card, after IO_HAND_OVER_AFTER failed climbs): the same rocket from the same place,
# the crew's autopilot flying, the pilot's keys quiet. A plate with no key says who is flying.
CREW_CLIMB = replace(
    CLIMB,
    objectives=(Objective("io_up", "crew", "reach_orbit", IO, callout="crew"),),
    triggers=(
        Trigger("start", "radio_up_hale_flies"), Trigger("objective:crew", "radio_orbit"),
        Trigger("off_target", "radio_landed_back"), Trigger("adrift", "radio_adrift_up"),
        Trigger("clock:out", "radio_erupts_below_crew"),          # Hale flying: nothing asked of the pilot
    ),
    max_throttle=None,
    autopilot=True,
)
UP = Quest("io_up", replace(CLIMB, hand_over=CREW_CLIMB, hand_over_after=T.IO_HAND_OVER_AFTER))

BEATS = (
    Beat("call", "scene", knot="call", next="down", on_out="ending_sheltered"),
    Beat("down", "flight", quest="io_down", next="camp", on_out="ending_sheltered", interrupt=True),
    Beat("camp", "scene", knot="camp", next="up", on_out="ending_sheltered"),
    # Aboard: the clock no longer ends the climb (no on_out). A crash is the loss; the engine knocked off on the
    # ground (the crew safe) is a retry, as on Red Dust's climb.
    Beat("up", "flight", quest="io_up", next="ending_lifted", branch=(("case", "ending_lifted_data"),),
         stops_clock=True, on_fail=(("crashed", 1, "ending_ash"),)),
    Beat("ending_lifted_data", "scene", knot="ending_lifted_data", next="card", ending="lifted_data",
         stops_clock=True),
    Beat("ending_lifted", "scene", knot="ending_lifted", next="card", ending="lifted", stops_clock=True),
    Beat("ending_sheltered", "scene", knot="ending_sheltered", next="card", ending="sheltered", stops_clock=True),
    Beat("ending_ash", "scene", knot="ending_ash", next="card", ending="ash", stops_clock=True),
    Beat("card", "card"),
)

STORY = Story(
    ID,
    cast=frozen({m.key: m for m in CAST}),
    beats=BEATS,
    quests=frozen({q.id: q for q in (DOWN, UP)}),
    sites=frozen(T.IO_SITES),
    endings=("lifted_data", "lifted", "sheltered", "ash"),       # best first (the picker shows the best reached)
    radio_knots=("radio_near_camp", "radio_burn", "radio_landed_ok", "radio_landed_far", "radio_too_fast",
                 "radio_crashed", "radio_adrift", "radio_erupts", "radio_erupts_landed", "radio_up_start",
                 "radio_liftoff",
                 "radio_up_power", "radio_up_leaning", "radio_up_off_stall", "radio_up_coasting",
                 "radio_up_top_stall",
                 "radio_orbit", "radio_landed_back", "radio_adrift_up", "radio_erupts_below",
                 "radio_up_hale_flies", "radio_erupts_below_crew", "radio_warning"),
    places=("camp", "io_orbit", "marmalade"),
    demos=("boarding",),
    faces=FaceRule(FACE_WORDS, narration_only=True,
                   why="the visors hide every face: show it in the helmet or the body (a tilt, a wave, a hop)"),
    lost_endings=("ash",),
)
