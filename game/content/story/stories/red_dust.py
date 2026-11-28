"""Red Dust: a rescue on Mars in an invented 2042. About four minutes (docs/STORY.md, story 2).

    call -> down (flight) -> boarding -> up (flight) -> ending_rescued -> card
    the storm (the clock) first, at any point: ending_snug -> card

STORM IN 03:45 (tuning.CLOCK_S) is set in the call and runs while the lander
flies (a scene holds the clock), until it is back in orbit. When it runs out
mid-flight the director ends the flight
(Beat.interrupt: radio_storm_hits plays first) and the story goes to
ending_snug: the lander rides it out on the ground and the rescue flies when it
clears. Landing far from the base or a little too hard is a radio line, not a
failure: hop over, or lift off and set down again (or R). A bump that knocks
the engine off is a failure (keep_parts): the hint card offers R. The climb
starts with the tanks topped up to tuning.CLIMB_FUEL and the steering help on
"hold" (story_director.START_STEERING), however the landing went.

An invented crew, an invented base and an invented year, not based on any real
mission or person. The crew are people in helmets whose tinted visors hide
their faces, so the narration never describes one.

The rocket is game.sim.mission_designs()["red_dust_lander"]: game.sim.mission_world
("red_dust_lander") starts it in a low orbit of Mars. The climb home starts
where the descent landed, with the three crew aboard (Vessel.set_cargo, three
times game.sim.missions.CREW_MASS_KG). The base is the system's "base" site.
"""
from __future__ import annotations

from game.content.story import tuning as T
from game.content.story.cast import CastMember, HelmetStyle, Voice, narrator
from game.content.story.model import FACE_WORDS, Beat, FaceRule, Story, frozen
from game.content.story.quests import Flight, Objective, Quest, Start, Trigger

ID = "red_dust"
SYSTEM = "red_dust"                 # game.sim.SYSTEMS: a sun, a toy Mars, Phobos, Deimos, a distant Earth
MARS = "mars"                       # the toy Mars's body id
ENGINE = "engine_s"                 # the lander's one engine: a bump that knocks it off fails the flight (R)

CAST = (
    # The pilot of the rescue lander: the player.
    CastMember(ID, "YOU", "helmet_pilot", Voice(base_hz=300.0, syllables_per_s=11.0, spread=0.16),
               helmet=HelmetStyle("hull", "trim", "metal_dark"), steadiness=0.5),
    # Leads the base crew. Calm, counts everything.
    CastMember(ID, "RHEE", "helmet_commander", Voice(base_hz=175.0, syllables_per_s=8.0, spread=0.08),
               helmet=HelmetStyle("hull_alt", "trim_alt", "metal_dark"), steadiness=0.85),
    # The base's engineer. Jokes when scared.
    CastMember(ID, "JUNO", "helmet_engineer", Voice(base_hz=240.0, syllables_per_s=12.0, spread=0.2),
               helmet=HelmetStyle("trim_alt", "window_glow", "metal_dark"), steadiness=0.35),
    # The youngest scientist, first time off Earth.
    CastMember(ID, "PIP", "helmet_scientist", Voice(base_hz=380.0, syllables_per_s=13.0, spread=0.22),
               helmet=HelmetStyle("hull", "flame_calm", "metal_dark"), steadiness=0.3),
    # Earth, twenty minutes behind: only ever arrives late.
    CastMember(ID, "MISSION", "radio", Voice(base_hz=200.0, syllables_per_s=9.0, spread=0.05, volume=0.8,
                                             radio=True), steadiness=0.9),
    narrator(ID),
)

STORM = (Trigger("clock:warning", "radio_storm_warning"), Trigger("clock:out", "radio_storm_hits"))

DOWN = Quest("down", Flight(
    SYSTEM, Start("orbit", MARS, altitude=T.DESCENT_ORBIT_ALT_M), "day", design="red_dust_lander",
    objectives=(Objective("down", "land", "land_near", MARS, site="base", radius=T.BASE_RADIUS_M,
                          max_speed=T.BASE_MAX_TOUCHDOWN),),
    triggers=(
        Trigger("deorbit", "radio_deorbit"), Trigger("event:chute_open", "radio_chute_open"),
        Trigger("near:base", "radio_near_base"), Trigger("objective:land", "radio_landed_ok"),
        Trigger("off_target", "radio_landed_far", once=False), Trigger("too_fast", "radio_too_fast", once=False),
        Trigger("event:crash", "radio_crashed"),
        Trigger("after_start", "radio_earth_late", delay=T.EARTH_LATE_AFTER_START_S),
    ) + STORM,
    fail_on=("crashed", "part_lost"),
    keep_parts=(ENGINE,),
))

UP = Quest("up", Flight(
    SYSTEM, Start("landed", MARS, site="base"), "afternoon", design="red_dust_lander",
    objectives=(Objective("up", "orbit", "reach_orbit", MARS),),
    triggers=(
        Trigger("event:liftoff", "radio_liftoff"), Trigger("objective:orbit", "radio_orbit"),
        Trigger("event:crash", "radio_crashed"),
        Trigger("after_liftoff", "radio_earth_late", delay=T.EARTH_LATE_AFTER_LIFTOFF_S),
    ) + STORM,
    fail_on=("crashed", "part_lost"),
    keep_parts=(ENGINE,),
    fuel=T.CLIMB_FUEL,
))

BEATS = (
    Beat("call", "scene", knot="call", next="down", on_out="ending_snug"),
    Beat("down", "flight", quest="down", next="boarding", on_out="ending_snug", interrupt=True),
    Beat("boarding", "scene", knot="boarding", next="up", on_out="ending_snug"),
    Beat("up", "flight", quest="up", next="ending_rescued", on_out="ending_snug", interrupt=True, stops_clock=True),
    Beat("ending_rescued", "scene", knot="ending_rescued", next="card", ending="rescued", stops_clock=True),
    Beat("ending_snug", "scene", knot="ending_snug", next="card", ending="snug", stops_clock=True),
    Beat("card", "card"),
)

STORY = Story(
    ID,
    cast=frozen({m.key: m for m in CAST}),
    beats=BEATS,
    quests=frozen({q.id: q for q in (DOWN, UP)}),
    sites=frozen(T.RED_SITES),
    endings=("rescued", "snug"),
    radio_knots=("radio_deorbit", "radio_chute_open", "radio_near_base", "radio_landed_ok", "radio_landed_far",
                 "radio_too_fast", "radio_crashed", "radio_liftoff", "radio_orbit", "radio_storm_warning",
                 "radio_storm_hits", "radio_earth_late"),
    places=("base", "orbit"),
    demos=("boarding",),
    faces=FaceRule(FACE_WORDS, narration_only=True,
                   why="the visors hide every face: show it in the helmet or the body (a tilt, a wave, a hop)"),
)
