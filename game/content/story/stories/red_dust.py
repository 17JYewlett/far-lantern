"""Red Dust: a rescue on Mars in an invented 2042. About four minutes (docs/STORY.md, story 2).

    call -> down (flight) -> boarding -> up (flight) -> ending_rescued -> card
    down, soft but far from the base: far -> hop (flight) or walk -> boarding
    the storm (the clock) first: before you land, ending_snug; once you are down
        far, ending_apart (the walk, the hop, or the far scene); on the climb, ending_snug
    the climb crashes: ending_silence (a lost ending, told gently; Beat.on_fail)

STORM IN 03:45 (tuning.CLOCK_S) is set in the call and runs while the lander
flies (a scene holds the clock, but the walk spends it with @spend), until it
is back in orbit. When it runs out mid-flight the director ends the flight
(Beat.interrupt: radio_storm_hits plays first) and the story goes to that
beat's on_out. A soft landing more than 100 m from the base ends the descent
(Beat.on_off_target) and the far scene offers the choice that carries: hop
over (a short flight from where the lander stands, Start(where="last"); its
crashes retry) or wait while the crew walk (two @spend of the storm clock: a
pilot down early makes it, a slow one does not, and the walkers turn back:
ending_apart). A hard landing away from the base, or a little too hard by it,
is a radio line, not a failure: hop over, or set down again (or R). A bump
that knocks the engine off is a failure (keep_parts): the hint card offers R.
So is a burn missed altogether: once the base is more than its 100 m behind
with the engine off and the lander still in orbit ("passed", passing.py), the
hint card says so and flies the run-in again by itself
(story_director.AUTO_RETRY_REASONS), not round a 149 s lap of Mars.

At boarding the lander lifts the three crew and one thing more (cargo): Juno's
engine (heavy), Pip's year of samples, or the base's spare tank (more fuel).
The climb (Flight.loadouts) carries it, on "hold" with the tanks at
tuning.CLIMB_FUEL (TANK_FUEL with the tank), however the landing went. Its
first step is the liftoff, with its own plate ("Z  Full power") while the
lander stands on Mars; then "Climb back to orbit", with the steering hint. The
climb is final: a crash on it goes to ending_silence, cut away before the impact
once it is certain (story_director.impact_certain), never shown (a tip on the
ground that only knocks the engine off still retries).

An invented crew, an invented base and an invented year, not based on any real
mission or person. The crew are people in helmets whose tinted visors hide
their faces, so the narration never describes one.

The rocket is game.sim.mission_designs()["red_dust_lander"]: game.sim.mission_world
("red_dust_lander") starts it in a low orbit of Mars, its tanks at
tuning.DESCENT_FUEL. The hop and the climb start where the last flight came to
rest, the climb with the three crew aboard (story_director.CREW_BOARDING, three
times game.sim.missions.CREW_MASS_KG; the rock is EXTRA_CARGO_KG). The base is
the system's "base" site.
"""
from __future__ import annotations

from game.content.story import tuning as T
from game.content.story.cast import CastMember, HelmetStyle, Voice, narrator
from game.content.story.model import FACE_WORDS, Beat, FaceRule, Story, frozen
from game.content.story.quests import Flight, Loadout, Objective, Quest, Start, Trigger

ID = "red_dust"
SYSTEM = "red_dust"                 # game.sim.SYSTEMS: a sun, a toy Mars, Phobos, Deimos, a distant Earth
MARS = "mars"                       # the toy Mars's body id
ENGINE = "engine_s"                 # the lander's one engine: a bump that knocks it off fails the flight (R)
CARGO_ENGINE, CARGO_SAMPLES, CARGO_TANK = 1, 2, 3     # the script's `cargo` (boarding): the one thing more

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

# The out before the warning: a clock that reaches 00:00 in one frame (a script or a test setting it) plays only the
# out's line, as Warm Ground's does; the tracker checks its triggers in this order, and drops a warning once the out
# has been heard (quests.QuestTracker._heard_by_now). Run down second by second, the warning still comes first.
STORM = (Trigger("clock:out", "radio_storm_hits"), Trigger("clock:warning", "radio_storm_warning"))


def _land(quest: str) -> Objective:
    """Land by the base: within BASE_RADIUS_M along the ground, no faster than BASE_MAX_TOUCHDOWN."""
    return Objective(quest, "land", "land_near", MARS, site="base", radius=T.BASE_RADIUS_M,
                     max_speed=T.BASE_MAX_TOUCHDOWN)


DOWN = Quest("down", Flight(
    SYSTEM, Start("orbit", MARS, altitude=T.DESCENT_ORBIT_ALT_M), "day", design="red_dust_lander",
    objectives=(_land("down"),),
    triggers=(
        Trigger("deorbit", "radio_deorbit"),
        # With the C plate: the engine first cut in the air after the deorbit (a cut in orbit before it, a burn begun
        # far too early and stopped on its own X plate, says nothing and leaves the line for the real one), and only
        # while the chute is still packed (armed in orbit, the plate shows no C, and Juno does not ask for it; checked
        # again as the line comes up, after any wait behind the line on the strip: StoryEvent.chute)
        Trigger("event:engine_off", "radio_deorbit_chute", airborne=True, after_moment="deorbit", chute="packed"),
        Trigger("event:chute_open", "radio_chute_open"),
        Trigger("near:base", "radio_near_base"), Trigger("objective:land", "radio_landed_ok"),
        Trigger("off_target", "radio_landed_far", once=False), Trigger("too_fast", "radio_too_fast", once=False),
        Trigger("event:crash", "radio_crashed"),
        Trigger("after_start", "radio_earth_late", delay=T.EARTH_LATE_AFTER_START_S),
    ) + STORM,
    fail_on=("crashed", "part_lost", "adrift", "passed"),     # passed: the base gone by in orbit, back to the run-in
    keep_parts=(ENGINE,),
    fuel=T.DESCENT_FUEL,
))

# Down softly but far: one short hop over, from where the lander stands (R starts it there again).
HOP = Quest("hop", Flight(
    SYSTEM, Start("landed", MARS, site="base", where="last"), "day", design="red_dust_lander",
    objectives=(_land("hop"),),
    triggers=(
        Trigger("start", "radio_hop_lift"), Trigger("event:liftoff", "radio_hop_lean"),
        Trigger("event:engine_off", "radio_hop_cut"), Trigger("objective:land", "radio_landed_ok"),
        Trigger("off_target", "radio_hop_far", once=False), Trigger("too_fast", "radio_too_fast", once=False),
        Trigger("event:crash", "radio_crashed"),
    ) + STORM,
    fail_on=("crashed", "part_lost", "adrift"),
    keep_parts=(ENGINE,),
    fuel=T.HOP_FUEL,
    steering="hold",
))

UP = Quest("up", Flight(
    SYSTEM, Start("landed", MARS, site="base", where="last"), "afternoon", design="red_dust_lander",
    # Lift off first, on its own plate ("Z  Full power", the descent's Z), so the lander standing on Mars has a key
    # on screen; then the climb's own steering hint, by kind
    objectives=(Objective("up", "lift", "liftoff", MARS, callout="full"),
                Objective("up", "orbit", "reach_orbit", MARS)),
    triggers=(
        Trigger("event:liftoff", "radio_liftoff"), Trigger("objective:orbit", "radio_orbit"),
        Trigger("event:crash", "radio_crashed"),
        Trigger("after_liftoff", "radio_earth_late", delay=T.EARTH_LATE_AFTER_LIFTOFF_S),
    ) + STORM,
    fail_on=("crashed", "part_lost", "adrift"),     # adrift: off past Mars's pull, not a drift until the storm
    keep_parts=(ENGINE,),
    fuel=T.CLIMB_FUEL,
    loadouts=(
        Loadout("cargo", CARGO_ENGINE, cargo_kg=T.ENGINE_KG),       # Juno's broken ascent engine: heavy
        Loadout("cargo", CARGO_SAMPLES, cargo_kg=T.SAMPLES_KG),     # Pip's year of samples
        Loadout("cargo", CARGO_TANK, fuel=T.TANK_FUEL),             # the base's spare tank: the careful choice
    ),
))

BEATS = (
    Beat("call", "scene", knot="call", next="down", on_out="ending_snug"),
    Beat("down", "flight", quest="down", next="boarding", on_out="ending_snug", interrupt=True,
         on_off_target="far"),
    Beat("far", "scene", knot="far", next="hop", branch=(("walked", "walk"),), on_out="ending_apart"),
    Beat("hop", "flight", quest="hop", next="boarding", on_out="ending_apart", interrupt=True),
    Beat("walk", "scene", knot="walk", next="boarding", on_out="ending_apart"),
    Beat("boarding", "scene", knot="boarding", next="up", on_out="ending_snug"),
    Beat("up", "flight", quest="up", next="ending_rescued", on_out="ending_snug", interrupt=True, stops_clock=True,
         on_fail=(("crashed", 1, "ending_silence"),)),
    Beat("ending_rescued", "scene", knot="ending_rescued", next="card", ending="rescued", stops_clock=True),
    Beat("ending_apart", "scene", knot="ending_apart", next="card", ending="apart", stops_clock=True),
    Beat("ending_snug", "scene", knot="ending_snug", next="card", ending="snug", stops_clock=True),
    Beat("ending_silence", "scene", knot="ending_silence", next="card", ending="silence", stops_clock=True),
    Beat("card", "card"),
)

STORY = Story(
    ID,
    cast=frozen({m.key: m for m in CAST}),
    beats=BEATS,
    quests=frozen({q.id: q for q in (DOWN, HOP, UP)}),
    sites=frozen(T.RED_SITES),
    endings=("rescued", "apart", "snug", "silence"),      # best first: the picker shows the best one reached
    lost_endings=("silence",),
    radio_knots=("radio_deorbit", "radio_deorbit_chute", "radio_chute_open", "radio_near_base", "radio_landed_ok",
                 "radio_landed_far", "radio_too_fast", "radio_crashed", "radio_hop_lift", "radio_hop_lean",
                 "radio_hop_cut", "radio_hop_far", "radio_liftoff", "radio_orbit", "radio_storm_warning",
                 "radio_storm_hits", "radio_earth_late"),
    places=("base", "far", "orbit"),                      # far: the lander alone past the ridge
    demos=("boarding",),
    faces=FaceRule(FACE_WORDS, narration_only=True,
                   why="the visors hide every face: show it in the helmet or the body (a tilt, a wave, a hop)"),
)
