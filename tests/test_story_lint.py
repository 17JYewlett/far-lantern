"""The writer's checker: a good script is clean, and each rule catches a small bad one at the right line."""
from __future__ import annotations

import pytest

from game.content.story import stories, tuning
from game.content.story.lint import lint
from game.content.story.script import parse_text


def radio(story_id: str, speaker: str, skip: str = "") -> str:
    return "".join(f"=== {k}\n{speaker}: Steady now.\n-> END\n\n" for k in stories.get(story_id).radio_knots if k != skip)


SHOP = """\
# frost morning, a placeholder for the lint tests
=== shop
@backdrop shop night
TALLOW: Ah. New hands. Can you fly?
* I can fly. -> can_fly
* I can try. -> can_try

=== can_fly
TALLOW (warm): Good.
-> the_seal

=== can_try
TALLOW (warm): Trying is how the rest of us started.
-> the_seal

=== the_seal
@demo seal_squeeze
@quest start cold_soak
TALLOW (small): Dawn in five minutes.
-> END

"""
MEETING = """\
=== meeting
@backdrop meeting night
@set heard 0
@set held 0
@evidence add chart_damaged
@evidence add chart_all
@show chart_damaged
SCONCE (firm): A warm flight was damaged too. This is noise.
SCONCE (tired): What have you brought me?
-> pick

=== pick
* Every flight. -> show_all @if not shown_all
* The seal in the cup. -> show_cup @if ev_stiff_seal and not shown_cup and not shown_memo
* Tallow's memo. -> show_memo @if ev_memo and not shown_memo and not shown_cup
* Ask Tallow. -> ask_tallow @if not asked
* That's everything. -> decide

=== show_all
@set shown_all
@show chart_all
@add heard 2
SCONCE (worried): Every cold morning, at the top.
-> pick

=== show_cup
@set shown_cup
@demo seal_cup
@add heard 2
TALLOW (small): Look. It doesn't come back.
-> pick

=== show_memo
@set shown_memo
@show memo
@add heard 2
SCONCE (small): I initialled this. I don't remember reading it.
-> pick

=== ask_tallow
@set asked
TALLOW: It worked last time. That's what worries me.
-> pick

=== decide
@if asked and heard >= 4 -> wait_it
@set held 0
SCONCE (tired): We go at dawn.
-> END

=== wait_it
@set held
SCONCE (calm): We wait for the afternoon.
-> END

"""
RECORDS = """\
=== records
@backdrop records night
@spend 30
@evidence add memo
@show memo
NARRATOR: There it is. Tallow's memo from last winter.
-> END

"""
REST = """\
=== too_late
@backdrop pad dawn
GAUGE (small): Dawn. Minus four point nought.
-> END

=== held
@backdrop pad afternoon
VOTIVE (calm): Afternoon it is.
-> END

=== launched
@backdrop pad dawn
TALLOW (firm): Watch the side of the booster.
-> END

=== ending_held
@backdrop pad afternoon
@ending held
NARRATOR: The sun comes up warm.
-> END

=== ending_pulled_away
@backdrop pad dawn
@ending pulled_away
NARRATOR: Frost on everything.
-> END

=== ending_lost
@backdrop shop afternoon
@ending lost
NARRATOR: A placeholder for the lint tests.
-> END

=== credits
@title Thank you
# DRAFT: a person must review this wording before it ships
NARRATOR: For the crew of Challenger, and for every engineer who spoke up.
NARRATOR: Remembered, 1986.

NARRATOR: Made with care.
-> END

"""
FROST = SHOP + RECORDS + MEETING + REST + radio("frost_morning", "TALLOW")

RED = """\
# red dust, a placeholder for the lint tests
=== call
@backdrop orbit day
RHEE (calm): Lander, this is Base. Three of us. Storm in four minutes.
MISSION: Base, this is Earth. A quiet week ahead!
-> END

=== boarding
@backdrop base day
@demo boarding
@set cargo 3
PIP (small): Can my rock come?
* Bring the rock. -> rock_yes
* No time, Pip! -> rock_no

=== rock_yes
@set took_rock
PIP (glad): Thank you!
-> aboard

=== rock_no
PIP: Bye, rock.
-> aboard

=== aboard
RHEE (calm): Three aboard. Go.
-> END

=== far
@backdrop far day
RHEE (calm): Down safe, but past the ridge.
* Hop over to them. -> hop_go
* We'll walk to you. -> walk_go

=== hop_go
@set walked 0
RHEE: A hop it is.
-> END

=== walk_go
@set walked 1
RHEE (warm): Suits on, everyone.
-> END

=== walk
@backdrop far day
@spend 45
PIP (small): Two hundred steps.
-> END

=== ending_rescued
@backdrop orbit day
@ending rescued
NARRATOR: Below you, the storm tucks the base in.
-> END

=== ending_apart
@backdrop far night
@ending apart
NARRATOR: The storm comes between you.
-> END

=== ending_snug
@backdrop base night
@ending snug
NARRATOR: The storm wins, by a whisker.
-> END

=== ending_silence
@backdrop base dawn
@ending silence
NARRATOR: A placeholder for the lint tests.
-> END

""" + radio("red_dust", "RHEE")

GOOD = {"frost_morning": FROST, "red_dust": RED}


def problems(text: str, story_id: str = "frost_morning") -> list:
    return lint(parse_text(text, story_id), story_id)


def messages(text: str, story_id: str = "frost_morning") -> list[tuple[int, str]]:
    return [(p.line, p.message) for p in problems(text, story_id)]


def line_of(text: str, fragment: str) -> int:
    for i, line in enumerate(text.splitlines(), 1):
        if fragment in line:
            return i
    raise AssertionError(fragment)


def line_at(text: str, old: str) -> int:
    """The line where the first `old` starts in `text` (where a replace(old, new, 1) puts new)."""
    return text.count("\n", 0, text.index(old)) + 1


def only(text: str, fragment: str, story_id: str = "frost_morning") -> tuple[int, str]:
    got = messages(text, story_id)
    assert len(got) == 1, got
    assert fragment in got[0][1], got
    return got[0]


# -------------------------------------------------------------- good scripts
@pytest.mark.parametrize("story_id", list(GOOD))
def test_a_good_script_has_no_problems(story_id):
    assert problems(GOOD[story_id], story_id) == []


def test_problems_read_file_colon_line():
    bad = FROST.replace("TALLOW (small): Look", "TALOW (small): Look")
    (p,) = problems(bad)
    assert str(p) == f"frost_morning.story:{line_of(bad, 'TALOW')}: {p.message}"


def test_an_unknown_story_id_is_a_problem():
    assert any("unknown story 'quest4'" in m for _, m in messages(FROST, "quest4"))


# ------------------------------------------------------------ per-node rules
@pytest.mark.parametrize("old, new, fragment", [
    ("TALLOW (small): Look", "TALOW (small): Look", "unknown speaker 'TALOW'"),
    ("TALLOW (small): Look", "RHEE (small): Look", "unknown speaker 'RHEE'"),            # Red Dust's cast
    ("TALLOW (small): Look", "TALLOW (sad): Look", "unknown mood 'sad'"),
    ("TALLOW (small): Look", "NARRATOR (small): Look", "NARRATOR takes no mood"),
    ("It doesn't come back.", "x" * (tuning.LINE_MAX_CHARS + 1), "characters; the most is"),
    ("* I can try.", "* " + "y" * (tuning.CHOICE_MAX_CHARS + 1), "choice is"),
    ("@demo seal_squeeze", "@sparkle", "unknown command '@sparkle'"),
    ("@backdrop shop night", "@backdrop moon night", "unknown backdrop place 'moon'"),
    ("@backdrop shop night", "@backdrop base night", "unknown backdrop place 'base'"),   # Red Dust's place
    ("@backdrop shop night", "@backdrop shop noon", "unknown backdrop time 'noon'"),
    ("@demo seal_squeeze", "@wait 0", "@wait takes"),
    ("@demo seal_squeeze", "@wait 10.5", "@wait takes"),
    ("@demo seal_squeeze", "@wait soon", "@wait takes"),
    ("@demo seal_squeeze", "@title", "@title needs"),
    ("@quest start cold_soak", "@quest start cold_soap", "unknown quest 'cold_soap'"),
    ("@quest start cold_soak", "@quest start down", "unknown quest 'down'"),              # Red Dust's quest
    ("@quest start cold_soak", "@quest finish cold_soak", "@quest takes"),
    ("@demo seal_squeeze", "@show rumour", "unknown evidence 'rumour'"),
    ("@demo seal_squeeze", "@demo juggling", "@demo takes"),
    ("@demo seal_squeeze", "@demo boarding", "@demo takes"),                             # Red Dust's demo
    ("@demo seal_squeeze", "@ending happy", "@ending takes"),
    ("@demo seal_squeeze", "@ending rescued", "@ending takes"),                          # Red Dust's ending
    ("* I can try. -> can_try", "* I can try. -> can_try @if ev_rumour", "'ev_rumour' names no evidence"),
])
def test_each_node_rule_names_its_line(old, new, fragment):
    bad = FROST.replace(old, new, 1)
    assert bad != FROST
    line, _ = only(bad, fragment)
    assert line == line_at(FROST, old)


def test_red_dust_has_its_own_vocabulary():
    for old, new, fragment in [("PIP (small)", "TALLOW (small)", "unknown speaker 'TALLOW'"),
                               ("@demo boarding", "@demo seal_cup", "@demo takes"),
                               ("@backdrop base day", "@backdrop shop day", "unknown backdrop place 'shop'"),
                               ("@backdrop base day", "@show stiff_seal", "unknown evidence 'stiff_seal'")]:
        bad = RED.replace(old, new, 1)
        line, _ = only(bad, fragment, "red_dust")
        assert line == line_at(RED, old)


def test_unknown_evidence_ids_in_add_are_caught():
    bad = FROST.replace("@evidence add chart_all", "@evidence add chart_al")
    got = messages(bad)
    assert (line_of(bad, "add chart_al"),
            "unknown evidence 'chart_al' (known: stiff_seal, chart_damaged, chart_all, memo)") in got
    assert any("must add '@evidence add chart_all'" in m for _, m in got)


def test_lines_after_a_jump_can_never_run():
    jump = "TALLOW (warm): Good.\n-> the_seal\n"
    bad = FROST.replace(jump, jump + "@set lost\n-> END\n")
    line, _ = only(bad, "can never run")
    assert line == line_of(bad, "@set lost")


def test_radio_lines_are_short():
    knot = "=== radio_crashed\nTALLOW: Steady now.\n"
    bad = FROST.replace(knot, "=== radio_crashed\nTALLOW: " + "z" * (tuning.RADIO_LINE_MAX_CHARS + 1) + "\n")
    line, msg = only(bad, "radio line is")
    assert line == line_at(FROST, knot) + 1 and f"the most is {tuning.RADIO_LINE_MAX_CHARS}" in msg


# ------------------------------------------------------------------- knots
def test_missing_scene_and_radio_knots_are_reported():
    bad = FROST.replace("=== launched", "=== launch")
    got = messages(bad)
    assert (1, "missing scene knot '=== launched' (the game starts a scene there)") in got
    assert any("knot 'launch' is never reached" in m for _, m in got)
    bad = FROST.split("=== radio_")[0] + radio("frost_morning", "TALLOW", skip="radio_too_fast")
    assert only(bad, "missing radio knot '=== radio_too_fast'")[0] == 1
    bad = RED.split("=== radio_")[0] + radio("red_dust", "RHEE", skip="radio_storm_hits")
    assert only(bad, "missing radio knot '=== radio_storm_hits'", "red_dust")[0] == 1


def test_an_unreached_knot_is_reported_at_its_header():
    bad = FROST + "=== spare\nTALLOW: Nobody hears this.\n-> END\n"
    line, _ = only(bad, "knot 'spare' is never reached")
    assert line == line_of(bad, "=== spare")
    bad = FROST + "=== radio_lift_off\nTALLOW: Typo.\n-> END\n"
    msg = only(bad, "never reached")[1]
    assert "(the flights play: " in msg and " radio_liftoff, " in msg


@pytest.mark.parametrize("body, fragment", [
    ("* Yes. -> END\n* No. -> END\n", "can't have choices"),
    ("@backdrop pad night\n-> END\n", "'@backdrop' is not allowed"),
    ("@title Whee\n-> END\n", "'@title' is not allowed"),
    ("@demo seal_cup\n-> END\n", "'@demo' is not allowed"),
    ("-> can_fly\n", "only jump to other radio knots or END"),
    ("@if heard > 1 -> the_seal\n-> END\n", "only jump to other radio knots or END"),
])
def test_radio_knots_only_speak_set_add_and_if(body, fragment):
    knot = "=== radio_crashed\nTALLOW: Steady now.\n-> END\n"
    bad = FROST.replace(knot, "=== radio_crashed\nTALLOW: Steady now.\n" + body)
    line, _ = only(bad, fragment)
    assert line == line_at(FROST, knot) + 2


def test_radio_knots_may_set_add_if_and_chain():
    ok = FROST.replace("=== radio_crashed\nTALLOW: Steady now.\n-> END\n",
                       "=== radio_crashed\n@add crashes 1\n@if crashes >= 2 -> radio_crashed_again\n"
                       "TALLOW: Steady now.\n-> END\n"
                       "=== radio_crashed_again\n@set hinted\nTALLOW: Again?\n-> END\n")
    assert problems(ok) == []


def test_a_scene_must_not_run_on_into_another_scene():
    bad = FROST.replace("SCONCE (calm): We wait for the afternoon.\n-> END", "SCONCE (calm): We wait.\n-> held")
    line, msg = only(bad, "runs on into the 'held' scene")
    assert line == line_of(bad, "=== meeting")


# ---------------------------------------------------------------- evidence
def test_evidence_earned_in_flight_is_never_added_by_a_script():
    bad = FROST.replace("@quest start cold_soak", "@quest start cold_soak\n@evidence add stiff_seal")
    line, msg = only(bad, "'stiff_seal' is earned in flight")
    assert line == line_of(bad, "@evidence add stiff_seal") and "'cold_soak' flight succeeds" in msg


def test_evidence_must_come_from_the_scene_that_owns_it():
    moved = FROST.replace("@evidence add chart_all\n", "").replace(
        "@quest start cold_soak", "@quest start cold_soak\n@evidence add chart_all")
    got = messages(moved)
    assert (line_of(moved, "@evidence add chart_all"), "'chart_all' belongs to the 'meeting' scene, not here") in got
    assert (line_of(moved, "=== meeting"), "the 'meeting' scene must add '@evidence add chart_all'") in got
    assert any("this shows 'chart_all' on a path where it has not been found" in m for _, m in got)


def test_evidence_added_by_a_knot_two_scenes_share_is_caught():
    shared = (FROST.replace("@evidence add chart_all\n", "")
              .replace("TALLOW (small): Dawn in five minutes.\n-> END", "TALLOW (small): Dawn in five minutes.\n-> charts")
              .replace("SCONCE (tired): What have you brought me?\n-> pick",
                       "SCONCE (tired): What have you brought me?\n@set in_meeting\n-> charts")
              + "=== charts\n@evidence add chart_all\n@if in_meeting -> pick\nGAUGE: Pinned.\n-> END\n")
    line, msg = only(shared, "would also be added by the 'shop' scene")
    assert line == line_of(shared, "@evidence add chart_all") and "only in the 'meeting' scene" in msg


def test_evidence_variables_are_not_set_by_hand():
    bad = FROST.replace("@quest start cold_soak", "@quest start cold_soak\n@set ev_stiff_seal")
    line, msg = only(bad, "'ev_stiff_seal' is never set by hand")
    assert line == line_of(bad, "@set ev_stiff_seal") and "the 'cold_soak' flight earns stiff_seal" in msg
    added = FROST.replace("@demo seal_squeeze", "@add ev_chart_all 1")
    line, msg = only(added, "'ev_chart_all' is never set by hand")
    assert line == line_of(added, "@add ev_chart_all") and "'@evidence add chart_all' in the 'meeting' scene" in msg


# ------------------------------------------------------------------ endings
def test_each_ending_scene_records_its_own_ending():
    bad = FROST.replace("@ending pulled_away", "@ending held")
    got = messages(bad)
    line = line_of(bad, "=== ending_pulled_away")
    assert (line, "the 'ending_pulled_away' scene must record '@ending pulled_away'") in got
    assert (line, "the 'ending_pulled_away' scene records the wrong ending 'held'") in got
    stray = FROST.replace("SCONCE (calm): We wait for the afternoon.", "@ending held\nSCONCE (calm): We wait.")
    assert only(stray, "belongs in the 'ending_held' scene")[0] == line_of(stray, "@ending held")
    red = RED.replace("@ending snug", "@ending rescued")
    assert any("must record '@ending snug'" in m for _, m in messages(red, "red_dust"))


# ------------------------------------------------------------ budgets
def test_a_scene_that_reads_too_long_is_reported():
    budget = tuning.BEAT_BUDGET_S["frost_morning"]["shop"]             # 56 s since the routes (it was 40)
    long = "".join(f"TALLOW: This is a long line of shop talk, number {i}, about seals and kettles.\n"
                   for i in range(20))
    bad = FROST.replace("TALLOW (small): Dawn in five minutes.\n", "TALLOW (small): Dawn in five minutes.\n" + long)
    line, msg = only(bad, "the 'shop' scene reads in about")
    assert line == line_of(bad, "=== shop") and f"its budget is {budget:.0f} s" in msg


def test_the_meeting_budget_counts_its_longest_path():
    talk = "".join(f"SCONCE: I hear you, and I am thinking about it very carefully, point {i}.\n" for i in range(12))
    bad = FROST.replace("SCONCE (worried): Every cold morning, at the top.\n",
                        "SCONCE (worried): Every cold morning, at the top.\n" + talk)
    line, msg = only(bad, "the 'meeting' scene reads in about")
    assert line == line_of(bad, "=== meeting") and "its budget is 60 s" in msg
