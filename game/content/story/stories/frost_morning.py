"""Frost Morning: a test flight (or the records) before dawn, the meeting, the launch (docs/STORY.md, story 1).

    shop -> cold_soak (flight) -> meeting -> held -> afternoon_launch (flight) -> ending_held -> credits -> card
       `-> records (scene) ---^         `-> launched -> dawn_launch (flight) -> ending_pulled_away -^
                                                                 `-> (second missed abort) ending_lost -^
    dawn (the clock) before the meeting: too_late -> launched -> ...

The shop asks for a word of luck to one of the crew (the script's crew_friend:
1 Ember, 2 Moss), who speaks again on the pad and in every ending; then the
fork: fly the cold test, or search the records (searched 1, the shop beat's
branch). The records room finds Tallow's memo from last winter (evidence
"memo"), and its search spends the dawn clock with @spend, as a flight would.

DAWN IN 02:30 (tuning.CLOCK_S) is set in the shop and runs only
while the cold soak is flown (a scene holds the clock; the records room
spends it with @spend); the meeting stops it.

The cold soak is the Cold Booster Joint Test, taught a step at a time like
Round Before Tea's flights: each objective names its own call-out
(Objective.callout) and the objective panel numbers them. The Sample Kettle
(10 % fuel) carries a pressurised test joint (the canister):

    light       Space: lift off (a helper line after tuning.STALL_S on the pad)
    above_air   up past the top of the air, 140 m (no key: the plate says what it waits for)
    soak        tuning.SOAK_S sim seconds in all above the air (no key); its radio line is the pressure
                pulse: Gauge pressures the joint in the cold and hot gas blows past the stiffened seal
    chute       C (a helper line after tuning.SOAK_CHUTE_STALL_S); the canopy opens in the air
    home        land within tuning.HOME_RADIUS_M of the pad, under HOME_MAX_TOUCHDOWN, with the canister

The stiff seal is earned only when the canister comes home safely: flow.advance
adds it when that flight succeeds; the script never does. A failed test can be
flown again (R) or left (G, "Go on without it"): then the meeting has no seal.

The meeting (Story.meeting, checked path by path by lint_meeting.py): Sconce
opens it himself with the chart of damaged flights only (MeetingRule.opener:
flight 4, scorched at plus 24, "so it's not the cold"); it is no choice of the
player's and never raises the score. The player answers with Gauge's chart of
every flight, the seal in meltwater (only when earned) or Tallow's memo (only
when found), and Tallow, in any order. The launch is held only on a path that
showed the seal or the memo and the full chart (MeetingRule.must_show's
alternatives), and every such path hears Tallow's "it worked last time"
(MeetingRule.must_hear): asked, or speaking up on his own before Sconce
decides. Without the seal or the memo the kettle boils once the rest is shown, and Sconce
says what he was missing. If the clock is already out when the meeting reaches
a choice, the kettle boils there (Beat.out_knot; in play the cold soak's own
clock-out goes to too_late first).

The rockets are game.sim.mission_designs() "cold_soak" and "long_lantern"
(game.sim.mission_world(design, time_of_day=flight.time) sets one up). The
dawn launch: the director injects the leak (World.inject_failure("booster",
"joint_leak", liftoff + tuning.SEAL_LEAK_AFTER_LIFTOFF_S)); the sim's "failure"
event plays radio_seal_leak and opens the abort window (tuning.ABORT_WINDOW_S);
after World.fire_escape() world.vessel is the crew pod, and its canopy has its
own urgent line (radio_abort_chute), not the cold soak's. The first missed
abort goes back ten seconds (Flight.retry_rewind); the second is the beat's
route (Beat.on_fail) to ending_lost, which the game cuts away to before
anything is seen (Story.lost_endings: the failure track plays from there).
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
    # Aboard the Long Lantern with Votive (listed after the first five, so their part numbers keep).
    # Ember: small new jar with a first-flight tag, clear glass, a quick bright yellow flame. High and quick.
    CastMember(ID, "EMBER", "new_tagged", Voice(base_hz=265.0, syllables_per_s=12.5, spread=0.16),
               flame=FlameStyle("flame_core", "hazard", "flame_mid", "sky_ink"), steadiness=0.35),
    # Moss: wide old preserving jar, mossy foot, taped crack, a low amber flame that hardly moves. Low, slow, dry.
    CastMember(ID, "MOSS", "old_mended", Voice(base_hz=140.0, syllables_per_s=6.5, spread=0.05),
               flame=FlameStyle("window_glow", "flame_mid", "trim", "sprue_light"), steadiness=0.95),
    narrator(ID),
)

COLD_SOAK = Quest("cold_soak", Flight(
    SYSTEM, Start("pad", HOME), "night", design="cold_soak",
    objectives=(
        Objective("cold_soak", "light", "liftoff", HOME, callout="light"),
        Objective("cold_soak", "above_air", "above_air", HOME, parts=("canister",), callout="climb"),
        Objective("cold_soak", "soak", "soak", HOME, parts=("canister",), callout="soak"),
        Objective("cold_soak", "chute", "chute_open", HOME, callout="chute"),
        Objective("cold_soak", "home", "land_near", HOME, site="pad", radius=T.HOME_RADIUS_M,
                  max_speed=T.HOME_MAX_TOUCHDOWN, parts=("canister",), callout="land"),
    ),
    triggers=(
        Trigger("stalled:light", "radio_light_stall", delay=T.STALL_S),
        Trigger("event:liftoff", "radio_liftoff"), Trigger("objective:above_air", "radio_above_air"),
        Trigger("objective:soak", "radio_pressure_pulse"),
        Trigger("stalled:chute", "radio_chute_stall", delay=T.SOAK_CHUTE_STALL_S),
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
        Trigger("objective:abort", "radio_abort_fired"), Trigger("objective:chute", "radio_abort_chute"),
        Trigger("objective:pod_down", "radio_pod_down"), Trigger("missed:abort", "radio_abort_missed"),
        Trigger("event:crash", "radio_abort_missed", unless="abort"),
        Trigger("event:crash", "radio_crashed", after="abort"), Trigger("too_fast", "radio_too_fast"),
    ),
    fail_on=("crashed", "missed", "too_fast", "landed_early"),
    failure=FailurePlan("booster", "joint_leak", T.SEAL_LEAK_AFTER_LIFTOFF_S),
    retry_rewind=T.RETRY_REWIND_S,
))

BEATS = (
    Beat("shop", "scene", knot="shop", next="cold_soak", branch=(("searched", "records"),), on_out="too_late"),
    Beat("cold_soak", "flight", quest="cold_soak", next="meeting", on_out="too_late", interrupt=True,
         rewards=("stiff_seal",), skippable=True),
    Beat("records", "scene", knot="records", next="meeting", on_out="too_late"),     # @spend: the search costs dawn
    Beat("meeting", "scene", knot="meeting", next="launched", branch=(("held", "held"),), stops_clock=True,
         out_knot="kettle_boils"),
    Beat("too_late", "scene", knot="too_late", next="launched", stops_clock=True),
    Beat("held", "scene", knot="held", next="afternoon_launch"),
    Beat("afternoon_launch", "flight", quest="afternoon_launch", next="ending_held"),
    Beat("launched", "scene", knot="launched", next="dawn_launch"),
    Beat("dawn_launch", "flight", quest="dawn_launch", next="ending_pulled_away",
         on_fail=(("missed", 2, "ending_lost"),)),          # the first miss rewinds ten seconds; the second is lost
    Beat("ending_held", "scene", knot="ending_held", next="credits", ending="held"),
    Beat("ending_pulled_away", "scene", knot="ending_pulled_away", next="credits", ending="pulled_away"),
    Beat("ending_lost", "scene", knot="ending_lost", next="credits", ending="lost"),
    Beat("credits", "scene", knot="credits", next="card"),
    Beat("card", "card"),
)

STORY = Story(
    ID,
    cast=frozen({m.key: m for m in CAST}),
    beats=BEATS,
    quests=frozen({q.id: q for q in (COLD_SOAK, AFTERNOON_LAUNCH, DAWN_LAUNCH)}),
    sites=frozen(T.FROST_SITES),
    endings=("held", "pulled_away", "lost"),                  # best first: the picker shows the best reached
    lost_endings=("lost",),                                   # told off-screen; the failure track plays
    radio_knots=("radio_light_stall", "radio_liftoff", "radio_above_air", "radio_pressure_pulse",
                 "radio_chute_stall", "radio_chute_open", "radio_landed_ok", "radio_landed_far",
                 "radio_too_fast", "radio_crashed", "radio_dawn_warning", "radio_liftoff_held", "radio_orbit_held",
                 "radio_liftoff_dawn", "radio_seal_leak", "radio_abort_fired", "radio_abort_chute",
                 "radio_pod_down", "radio_abort_missed"),
    places=("pad", "shop", "records", "meeting", "test_pad"),     # test_pad: the Sample Kettle on the pad
    demos=("seal_squeeze", "seal_cup", "seal_stiff"),
    demo_shows=frozen({"seal_cup": "stiff_seal"}),            # the meltwater cup shows the stiff seal
    evidence=frozen({"stiff_seal": "flight:cold_soak", "chart_damaged": "scene:meeting",
                     "chart_all": "scene:meeting", "memo": "scene:records"}),
    meeting=MeetingRule("meeting", score="heard", decision="held", must_show=(("stiff_seal", "memo"), "chart_all"),
                        opener="chart_damaged", must_hear=("ask_tallow",)),
    faces=FaceRule(FACE_WORDS + HAND_WORDS + NOD_WORDS, narration_only=False,
                   why="the lantern-folk have no faces and no hands: show it in the flame "
                       "(it sinks, leans, gutters, brightens)"),
    dedication="credits",
)
