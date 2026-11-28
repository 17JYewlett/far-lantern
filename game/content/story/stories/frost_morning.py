"""Frost Morning: one flight before dawn, the meeting, the launch. About five minutes (docs/STORY.md, story 1).

    shop -> cold_soak (flight) -> meeting -> held -> afternoon_launch (flight) -> ending_held -> credits -> card
                                          `-> launched -> dawn_launch (flight) -> ending_pulled_away -^
    dawn (the clock) before the meeting: too_late -> launched -> ...

DAWN IN 02:30 (tuning.CLOCK_S) is set in the shop and runs only while the
cold soak is flown (a scene holds the clock); the meeting stops it. If the clock
is already out when the meeting reaches a choice, the kettle boils there
(Beat.out_knot): Sconce decides with what has been shown so far. The stiff seal is
earned only when the cold-soak canister comes home safely: flow.advance adds
it when that flight succeeds; the script never does. Gauge brings both charts
to the meeting, which adds them. The launch is held only on a path where the
player showed the stiff seal (the meltwater cup) and the chart of every flight.

The rockets are game.sim.mission_designs() "cold_soak" and "long_lantern"
(game.sim.mission_world(design, time_of_day=flight.time) sets one up). The
dawn launch: the director injects the leak (World.inject_failure("booster",
"joint_leak", liftoff + tuning.SEAL_LEAK_AFTER_LIFTOFF_S)); the sim's "failure"
event plays radio_seal_leak and opens the abort window (tuning.ABORT_WINDOW_S);
after World.fire_escape() world.vessel is the crew pod.
"""
from __future__ import annotations

from game.content.story import tuning as T
from game.content.story.cast import CastMember, FlameStyle, Voice, narrator
from game.content.story.model import FACE_WORDS, HAND_WORDS, NOD_WORDS, Beat, FaceRule, MeetingRule, Story, frozen
from game.content.story.quests import FailurePlan, Flight, Objective, Quest, Start, Trigger

ID = "frost_morning"
SYSTEM = "sol"                     # game.sim.SYSTEMS
HOME = "earth"

CAST = (
    # The free-flight lantern jar: the player.
    CastMember(ID, "YOU", "lantern", Voice(base_hz=330.0, syllables_per_s=11.0, spread=0.18),
               flame=FlameStyle("flame_core", "flame_mid", "flame_edge", "hull_alt"), steadiness=0.5),
    # Dented copper jar, sooty glass, slow steady flame. Low and slow.
    CastMember(ID, "TALLOW", "copper_dented", Voice(base_hz=150.0, syllables_per_s=7.5, spread=0.10),
               flame=FlameStyle("flame_core", "window_glow", "flame_edge", "smoke"), steadiness=0.9),
    # Tall polished jar, bright tidy flame that gutters under stress.
    CastMember(ID, "SCONCE", "tall_polished", Voice(base_hz=210.0, syllables_per_s=10.0, spread=0.12),
               flame=FlameStyle("sun", "ui_accent", "flame_mid", "hull"), steadiness=0.7),
    # Squat travel jar, calm blue-white flame.
    CastMember(ID, "VOTIVE", "squat_travel", Voice(base_hz=185.0, syllables_per_s=8.5, spread=0.08),
               flame=FlameStyle("flame_core", "flame_calm", "orbit_line", "hull_alt"), steadiness=0.85),
    # Thin jar with a thermometer on the side. Quick and precise.
    CastMember(ID, "GAUGE", "thin_thermometer", Voice(base_hz=290.0, syllables_per_s=12.0, spread=0.06),
               flame=FlameStyle("flame_core", "marker_pe", "trim_alt", "hull_alt"), steadiness=0.6),
    narrator(ID),
)

COLD_SOAK = Quest("cold_soak", Flight(
    SYSTEM, Start("pad", HOME), "night", design="cold_soak",
    objectives=(
        Objective("cold_soak", "above_air", "above_air", HOME, parts=("canister",)),
        Objective("cold_soak", "chute", "chute_open", HOME),
        Objective("cold_soak", "home", "land_near", HOME, site="pad", radius=T.HOME_RADIUS_M,
                  max_speed=T.HOME_MAX_TOUCHDOWN, parts=("canister",)),
    ),
    triggers=(
        Trigger("event:liftoff", "radio_liftoff"), Trigger("objective:above_air", "radio_above_air"),
        Trigger("objective:chute", "radio_chute_open"), Trigger("objective:home", "radio_landed_ok"),
        Trigger("off_target", "radio_landed_far"), Trigger("too_fast", "radio_too_fast"),
        Trigger("event:crash", "radio_crashed"), Trigger("clock:warning", "radio_dawn_warning"),
    ),
    fail_on=("crashed", "part_lost", "off_target", "too_fast", "landed_early"),
    keep_parts=("canister",),
))

AFTERNOON_LAUNCH = Quest("afternoon_launch", Flight(
    SYSTEM, Start("pad", HOME), "afternoon", design="long_lantern",
    objectives=(Objective("afternoon_launch", "orbit", "reach_orbit", HOME),),
    triggers=(Trigger("event:liftoff", "radio_liftoff_held"), Trigger("objective:orbit", "radio_orbit_held"),
              Trigger("event:crash", "radio_crashed")),
    autopilot=True,
))

DAWN_LAUNCH = Quest("dawn_launch", Flight(
    SYSTEM, Start("pad", HOME), "dawn", design="long_lantern",
    objectives=(
        Objective("dawn_launch", "abort", "escape_fired", HOME, deadline=T.ABORT_WINDOW_S, deadline_from="failure"),
        Objective("dawn_launch", "chute", "chute_open", HOME),
        Objective("dawn_launch", "pod_down", "land_anywhere", HOME, max_speed=T.POD_MAX_TOUCHDOWN, parts=("pod",)),
    ),
    triggers=(
        Trigger("event:liftoff", "radio_liftoff_dawn"),
        Trigger("event:failure", "radio_seal_leak"),
        Trigger("objective:abort", "radio_abort_fired"), Trigger("objective:chute", "radio_chute_open"),
        Trigger("objective:pod_down", "radio_pod_down"), Trigger("missed:abort", "radio_abort_missed"),
        Trigger("event:crash", "radio_abort_missed", unless="abort"),
        Trigger("event:crash", "radio_crashed", after="abort"), Trigger("too_fast", "radio_too_fast"),
    ),
    fail_on=("crashed", "missed", "too_fast", "landed_early"),
    failure=FailurePlan("booster", "joint_leak", T.SEAL_LEAK_AFTER_LIFTOFF_S),
    retry_rewind=T.RETRY_REWIND_S,
))

BEATS = (
    Beat("shop", "scene", knot="shop", next="cold_soak", on_out="too_late"),
    Beat("cold_soak", "flight", quest="cold_soak", next="meeting", on_out="too_late", interrupt=True,
         rewards=("stiff_seal",), skippable=True),
    Beat("meeting", "scene", knot="meeting", next="launched", branch=(("held", "held"),), stops_clock=True,
         out_knot="kettle_boils"),
    Beat("too_late", "scene", knot="too_late", next="launched", stops_clock=True),
    Beat("held", "scene", knot="held", next="afternoon_launch"),
    Beat("afternoon_launch", "flight", quest="afternoon_launch", next="ending_held"),
    Beat("launched", "scene", knot="launched", next="dawn_launch"),
    Beat("dawn_launch", "flight", quest="dawn_launch", next="ending_pulled_away"),
    Beat("ending_held", "scene", knot="ending_held", next="credits", ending="held"),
    Beat("ending_pulled_away", "scene", knot="ending_pulled_away", next="credits", ending="pulled_away"),
    Beat("credits", "scene", knot="credits", next="card"),
    Beat("card", "card"),
)

STORY = Story(
    ID,
    cast=frozen({m.key: m for m in CAST}),
    beats=BEATS,
    quests=frozen({q.id: q for q in (COLD_SOAK, AFTERNOON_LAUNCH, DAWN_LAUNCH)}),
    sites=frozen(T.FROST_SITES),
    endings=("held", "pulled_away"),
    radio_knots=("radio_liftoff", "radio_above_air", "radio_chute_open", "radio_landed_ok", "radio_landed_far",
                 "radio_too_fast", "radio_crashed", "radio_dawn_warning", "radio_liftoff_held", "radio_orbit_held",
                 "radio_liftoff_dawn", "radio_seal_leak", "radio_abort_fired", "radio_pod_down",
                 "radio_abort_missed"),
    places=("pad", "shop", "records", "meeting", "test_pad"),     # test_pad: the Sample Kettle on the pad
    demos=("seal_squeeze", "seal_cup", "seal_stiff"),
    demo_shows=frozen({"seal_cup": "stiff_seal"}),            # the meltwater cup shows the stiff seal
    evidence=frozen({"stiff_seal": "flight:cold_soak", "chart_damaged": "scene:meeting",
                     "chart_all": "scene:meeting"}),
    meeting=MeetingRule("meeting", score="heard", decision="held", must_show=("stiff_seal", "chart_all"),
                        trap="chart_damaged"),
    faces=FaceRule(FACE_WORDS + HAND_WORDS + NOD_WORDS, narration_only=False,
                   why="the lantern-folk have no faces and no hands: show it in the flame "
                       "(it sinks, leans, gutters, brightens)"),
    dedication="credits",
)
