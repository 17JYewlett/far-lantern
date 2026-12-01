"""The lint's meeting check (lint_meeting.py) and the lint tool: every path through the meeting is played."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from test_story_lint import FROST, RED, line_of, messages, only, problems

from game.content.story import tuning
from game.content.story.lint import check_file

ROOT = Path(__file__).resolve().parents[1]
PROOF = "('stiff_seal' or 'memo')"                 # the seal from the cold soak, or Tallow's memo from the records
NEEDS = f"that must be impossible (it needs {PROOF} and 'chart_all' shown)"


def test_the_meeting_must_keep_score_in_heard():
    bad = (FROST.replace("@add heard 2", "@add listened 2").replace("heard >= 4", "listened >= 4")
           .replace("@set heard 0", "@set listened 0"))
    assert only(bad, "keep its score in 'heard'")[0] == line_of(bad, "=== meeting")


def test_the_meeting_must_decide_held():
    bad = FROST.replace("@set held 0", "@set dawn 1").replace("@set held\n", "@set afternoon\n")
    assert "must decide with '@set held'" in only(bad, "@set held")[1]


def test_the_launch_must_be_holdable_with_the_seal_or_the_memo_earned():
    bad = FROST.replace("heard >= 4", "heard >= 5")
    got = messages(bad)
    assert {line for line, _ in got} == {line_of(bad, "=== meeting")}
    assert all("can never end the meeting with held = 1" in msg for _, msg in got)
    hands = sorted(msg.split(" in hand")[0] for _, msg in got)       # each hand that should hold, and the full one
    assert hands == ["with 'memo'", "with 'stiff_seal'", "with 'stiff_seal' and 'memo'"]


def test_holding_needs_both_the_seal_and_the_full_chart_shown():
    weak = FROST.replace("heard >= 4", "heard >= 2")              # either strong move alone would do
    got = messages(weak)
    line = line_of(weak, "=== meeting")
    assert (line, f"the player can end the meeting with held = 1 without showing {PROOF}; {NEEDS}") in got
    assert (line, f"the player can end the meeting with held = 1 without showing 'chart_all'; {NEEDS}") in got


def test_holding_must_be_impossible_with_neither_strong_move_however_the_meeting_is_written():
    # Not monotone: a hunch that only counts when nothing strong has been shown, and decides at once.
    odd = (FROST.replace("* That's everything. -> decide",
                         "* Just a hunch. -> hunch @if not shown_all and not shown_cup and not shown_memo "
                         "and not hunched\n"
                         "* That's everything. -> decide")
           .replace("=== show_all", "=== hunch\n@set hunched\n@add heard 4\nYOU: It feels wrong.\n-> decide\n\n"
                                    "=== show_all"))
    assert messages(odd) == [(line_of(odd, "=== meeting"), "the player can end the meeting with held = 1 without "
                                                           f"showing {PROOF} or 'chart_all'; {NEEDS}")]


def test_the_damaged_chart_cannot_carry_the_meeting():
    opener = FROST.replace("@show chart_damaged\n", "@show chart_damaged\n@add heard 4\n")
    got = messages(opener)
    assert (line_of(opener, "@show chart_damaged"), "in the meeting: showing the opener ('chart_damaged') raises "
                                                    "'heard'; it is the director's case, so it never should") in got
    assert any(f"without showing {PROOF} or 'chart_all'" in m for _, m in got)


def test_the_opener_may_cost_a_point_and_win_it_back():
    fair = FROST.replace("@show chart_damaged\n", "@show chart_damaged\n@add heard -1\n@add heard 1\n")
    assert problems(fair) == []


def test_the_director_opens_with_the_damaged_chart_before_any_choice():
    missing = FROST.replace("@show chart_damaged\n", "")
    assert messages(missing) == [(line_of(missing, "=== meeting"), "the meeting must open with '@show chart_damaged' "
                                  "before its first choice: the director puts it on the table, it is never the "
                                  "player's move")]
    a_choice = (missing.replace("* That's everything. -> decide",
                                "* The damaged flights. -> show_damaged @if not shown_damaged\n"
                                "* That's everything. -> decide")
                .replace("=== show_all", "=== show_damaged\n@set shown_damaged\n@show chart_damaged\n"
                                         "SCONCE (firm): Noise.\n-> pick\n\n=== show_all"))
    assert [m for _, m in messages(a_choice)] == [m for _, m in messages(missing)]


def test_every_path_that_holds_hears_tallow():
    deaf = FROST.replace("@if asked and heard >= 4 -> wait_it", "@if heard >= 4 -> wait_it")
    assert messages(deaf) == [(line_of(deaf, "=== meeting"), "the player can end the meeting with held = 1 without "
                                                             "hearing 'ask_tallow'; every path that holds must hear it")]
    gone = FROST.replace("=== ask_tallow\n@set asked\nTALLOW: It worked last time. That's what worries me.\n",
                         "=== ask_tallow\n@set asked\n")
    got = [m for _, m in messages(gone)]
    assert "the player can end the meeting with held = 1 without hearing 'ask_tallow'; every path that holds must " \
           "hear it" in got                                       # asked, but nothing said: not heard
    assert any(f"can never end the meeting with held = 1 while showing {PROOF} and 'chart_all' and hearing "
               "'ask_tallow'" in m for m in got)


def test_nothing_is_shown_before_it_is_found():
    bad = FROST.replace("show_cup @if ev_stiff_seal and not shown_cup", "show_cup @if not shown_cup")
    got = messages(bad)
    assert (line_of(bad, "@demo seal_cup"), "in the meeting: this shows 'stiff_seal' on a path where it has not "
                                            "been found") in got


def test_a_meeting_path_that_can_never_end_is_a_softlock():
    stuck = (FROST.replace("* That's everything. -> decide", "* Wait and see. -> stall\n* That's everything. -> decide")
             .replace("=== show_all", "=== stall\nSCONCE: Hm.\n* Hm. -> stall_more\n* Hmm. -> stall_more\n\n"
                                      "=== stall_more\nSCONCE: Well.\n-> stall\n\n=== show_all"))
    assert messages(stuck) == [(line_of(stuck, "* Hm. -> stall_more"),
                                "in the meeting: once here the meeting can never end (every choice leads back round)")]


def test_held_must_end_zero_or_one():
    bad = FROST.replace("@set held\n", "@set held 2\n")
    assert any("held = [2]" in m for _, m in messages(bad))


def test_run_time_errors_in_the_meeting_are_reported():
    bad = FROST.replace("* That's everything. -> decide", "* That's everything. -> decide @if never")
    assert (line_of(bad, "* Every flight."), "in the meeting: no choice in this menu can be shown right now") \
        in messages(bad)


def test_a_meeting_with_endless_paths_is_reported(monkeypatch):
    monkeypatch.setattr(tuning, "LINT_MAX_STATES", 2)
    assert any("too many paths" in m for _, m in messages(FROST))


def test_red_dust_has_no_meeting_to_check():
    assert problems(RED, "red_dust") == []


# ---------------------------------------------------------------- files
def test_check_file_turns_a_parse_error_into_a_problem(tmp_path):
    p = tmp_path / "red_dust.story"
    p.write_text("=== call\nRHEE: Hi.\n-> nowhere\n", encoding="utf-8")
    (problem,) = check_file(p)
    assert (problem.path, problem.line) == (str(p), 3) and "nowhere" in problem.message
    p.write_text(RED, encoding="utf-8")
    assert check_file(p) == []


def test_the_tool_exits_one_on_problems_and_zero_when_clean(tmp_path):
    good = tmp_path / "red_dust.story"
    good.write_text(RED, encoding="utf-8")
    bad = tmp_path / "frost_morning.story"
    bad.write_text(FROST.replace("GAUGE (small):", "GAUGE (sad):"), encoding="utf-8")
    tool = [sys.executable, str(ROOT / "tools" / "story_lint.py")]
    ok = subprocess.run(tool + [str(good)], capture_output=True, text=True, timeout=60)
    assert ok.returncode == 0 and "no problems" in ok.stdout, ok.stdout + ok.stderr
    fail = subprocess.run(tool + [str(good), str(bad)], capture_output=True, text=True, timeout=60)
    assert fail.returncode == 1
    assert "unknown mood 'sad'" in fail.stdout and "1 problem in 2 script(s)" in fail.stdout
