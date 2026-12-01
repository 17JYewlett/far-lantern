"""The dialogue runner (flow, menus, conditions, variables, commands, the loop guard) and StoryState."""
from __future__ import annotations

import json

import pytest

from game.content.story import stories, tuning
from game.content.story.runner import END_BEAT, End, MenuBeat, RunError, Runner, check_command
from game.content.story.script import Command, Line, parse_text
from game.content.story.state import StoryState

FLOW = """\
=== start
TALLOW: One.
@backdrop shop night
TALLOW (warm): Two.
* Fly. -> fly
* Secret. -> secret @if ev_stiff_seal and tries >= 2
* Stay. -> stay @if not flown
* Leave. -> END

=== fly
@set flown
@add tries 3
@add tries -1
@if flown and tries == 2 -> fly_two
YOU: Never said.
-> END

=== fly_two
YOU (bright): Two tries left.
-> start

=== secret
TALLOW (small): You found it.
-> END

=== stay
TALLOW: Then stay.
-> END
"""


def run(text: str, start: str, state: StoryState | None = None) -> Runner:
    return Runner(parse_text(text, "demo"), state if state is not None else StoryState(), start)


def lines_until_menu(r: Runner) -> list:
    out = []
    while True:
        beat = r.step()
        out.append(beat)
        if isinstance(beat, (MenuBeat, End)):
            return out


# --------------------------------------------------------------------- flow
def test_lines_and_game_commands_come_back_in_order():
    r = run(FLOW, "start")
    beats = lines_until_menu(r)
    assert [type(b) for b in beats] == [Line, Command, Line, MenuBeat]
    assert beats[0].text == "One." and beats[0].line_id == "demo.start.1"
    assert beats[1].verb == "backdrop" and beats[1].args == ("shop", "night")
    assert beats[2].mood == "warm"
    assert r.waiting and r.knot == "start"


def test_menus_show_only_choices_whose_condition_holds_with_their_script_index():
    r = run(FLOW, "start")
    menu = lines_until_menu(r)[-1]
    assert [(c.index, c.text) for c in menu.choices] == [(0, "Fly."), (2, "Stay."), (3, "Leave.")]
    assert r.step() is menu                             # asked again while waiting: the same menu
    with pytest.raises(ValueError):
        r.choose(1)                                     # hidden
    with pytest.raises(ValueError):
        r.choose(7)


def test_set_add_and_conditional_jumps():
    r = run(FLOW, "start")
    lines_until_menu(r)
    r.choose(0)                                         # Fly: flown = 1, tries = 3 - 1 = 2, so jump to fly_two
    beat = r.step()
    assert isinstance(beat, Line) and beat.text == "Two tries left."
    assert r.state.vars == {"flown": 1, "tries": 2}
    menu = lines_until_menu(r)[-1]                      # back at the start: "Stay." is hidden now
    assert [c.index for c in menu.choices] == [0, 3]


def test_a_condition_with_and_needs_every_term():
    state = StoryState()
    state.add_evidence("stiff_seal")
    state.set("tries", 1)
    menu = lines_until_menu(run(FLOW, "start", state))[-1]
    assert 1 not in [c.index for c in menu.choices]
    state = StoryState()
    state.add_evidence("stiff_seal")
    state.set("tries", 2)
    r = run(FLOW, "start", state)
    menu = lines_until_menu(r)[-1]
    assert 1 in [c.index for c in menu.choices]
    r.choose(1)
    assert r.step().text == "You found it."
    assert r.step() is END_BEAT


def test_choosing_end_finishes_and_end_repeats():
    r = run(FLOW, "start")
    lines_until_menu(r)
    r.choose(3)
    assert r.step() is END_BEAT and r.done
    assert r.step() is END_BEAT


def test_a_false_conditional_jump_falls_through():
    r = run("=== a\n@if not_set -> b\nTALLOW: Here.\n-> END\n=== b\nTALLOW: There.\n-> END\n", "a")
    assert r.step().text == "Here."


def test_choose_with_no_menu_waiting_is_an_error():
    r = run(FLOW, "start")
    with pytest.raises(RunError):
        r.choose(0)


def test_an_unknown_start_knot_is_an_error():
    with pytest.raises(RunError, match="no knot named 'nope'"):
        run(FLOW, "nope")


# ----------------------------------------------------- commands and the state
def test_story_commands_update_the_state_and_are_passed_on():
    text = """\
=== a
@quest start cold_soak
@evidence add stiff_seal
@evidence add stiff_seal
@quest done cold_soak
@ending held
@show stiff_seal
@demo seal_cup
@wait 1.5
@title Day two
-> END
"""
    state = StoryState()
    r = run(text, "a", state)
    beats = []
    while not isinstance(beat := r.step(), End):
        beats.append(beat)
    assert [b.verb for b in beats] == ["quest", "evidence", "evidence", "quest", "ending", "show", "demo",
                                       "wait", "title"]
    assert beats[-1].text == "Day two"
    assert state.evidence == ["stiff_seal"] and state.get("ev_stiff_seal") == 1
    assert state.quests == {"cold_soak": "done"}
    assert state.ending == "held"


@pytest.mark.parametrize("command", [
    "@quest start nowhere", "@evidence add rumour", "@ending happy", "@backdrop moon night", "@wait 0",
    "@wait 11", "@demo juggling", "@show nothing", "@title", "@sing loudly",
])
def test_a_malformed_game_command_fails_at_its_line(command):
    r = run(f"=== a\nTALLOW: Hi.\n{command}\n-> END\n", "a")
    r.step()
    with pytest.raises(RunError) as info:
        r.step()
    assert info.value.line == 3


def test_check_command_accepts_the_spec():
    for verb, args in [("backdrop", ("records", "afternoon")), ("backdrop", ("base", "night")),
                       ("backdrop", ("orbit", "day")), ("title", ("A", "b")), ("wait", ("10",)),
                       ("quest", ("done", "dawn_launch")), ("quest", ("start", "up")), ("evidence", ("add", "chart_all")),
                       ("show", ("chart_damaged",)), ("demo", ("seal_stiff",)), ("demo", ("boarding",)),
                       ("ending", ("pulled_away",)), ("ending", ("snug",)), ("set", ("x",))]:
        assert check_command(verb, args) is None, (verb, args)


def test_check_command_with_a_story_uses_only_that_storys_ids():
    frost, red = stories.get("frost_morning"), stories.get("red_dust")
    assert check_command("backdrop", ("base", "day"), red) is None
    assert "unknown backdrop place 'base'" in check_command("backdrop", ("base", "day"), frost)
    assert "unknown quest 'cold_soak'" in check_command("quest", ("start", "cold_soak"), red)
    assert "unknown evidence 'stiff_seal'" in check_command("show", ("stiff_seal",), red)
    assert "@ending takes one of: rescued, apart, snug, silence" == check_command("ending", ("held",), red)
    assert check_command("demo", ("seal_cup",), frost) is None and check_command("demo", ("seal_cup",), red)


def test_a_runner_checks_commands_against_its_scripts_story():
    r = Runner(parse_text("=== call\n@backdrop shop day\n-> END\n", "red_dust"), StoryState(), "call")
    with pytest.raises(RunError, match="unknown backdrop place 'shop'"):
        r.step()
    r = Runner(parse_text("=== a\n@backdrop shop day\n-> END\n", "demo"), StoryState(), "a")
    assert r.step().verb == "backdrop"                  # an unknown story: any story's ids will do


def test_a_menu_with_no_visible_choice_is_a_run_time_error():
    r = run("=== a\n* One. -> END @if x\n* Two. -> END @if y > 1\n", "a")
    with pytest.raises(RunError) as info:
        r.step()
    assert info.value.line == 2


# --------------------------------------------------------------- loop guard
def test_a_silent_jump_loop_raises_instead_of_hanging():
    r = run("=== a\n@add n 1\n-> b\n=== b\n-> a\n", "a")
    with pytest.raises(RunError, match="loop"):
        r.step()
    assert r.state.get("n") > tuning.RUNNER_MAX_JUMPS // 2


def test_a_loop_of_commands_with_no_line_also_trips_the_guard():
    r = run("=== a\n@wait 1\n-> a\n", "a")
    with pytest.raises(RunError, match="loop"):
        for _ in range(tuning.RUNNER_MAX_JUMPS + 5):
            r.step()


def test_lines_between_jumps_reset_the_guard():
    r = run("=== a\nTALLOW: Again.\n-> a\n", "a")
    for _ in range(tuning.RUNNER_MAX_JUMPS * 3):
        assert r.step().text == "Again."


# ------------------------------------------------------------ determinism
def _transcript(choices: list[int]) -> list[str]:
    r = run(FLOW, "start")
    out = []
    picks = iter(choices)
    while True:
        beat = r.step()
        if isinstance(beat, End):
            return out
        if isinstance(beat, MenuBeat):
            pick = next(picks)
            out.append(f"menu {[c.index for c in beat.choices]} -> {pick}")
            r.choose(pick)
        elif isinstance(beat, Line):
            out.append(beat.line_id + " " + beat.text)
        else:
            out.append("@" + beat.verb)


def test_the_same_choices_always_give_the_same_transcript():
    a = _transcript([0, 3])
    assert a == _transcript([0, 3])
    assert a[-1] == "menu [0, 3] -> 3"


def test_copy_is_independent():
    r = run(FLOW, "start")
    lines_until_menu(r)
    fork = r.copy()
    fork.choose(0)
    fork.step()
    assert fork.state.get("flown") == 1 and r.state.get("flown") == 0
    assert r.waiting and not fork.waiting


# ==================================================================== state
def test_a_bare_state_is_a_variable_bag():
    s = StoryState()
    assert s.story == "" and s.quests == {} and s.ending is None and s.evidence == [] and s.get("x") == 0
    assert s.clock.total == 0 and s.clock.state == "calm" and s.spend(5.0) == () and s.elapsed == 5.0


def test_quests_go_active_then_done_and_replays_stay_done():
    s = StoryState.new("frost_morning")
    assert s.quests == {"cold_soak": "todo", "afternoon_launch": "todo", "dawn_launch": "todo"}
    s.start_quest("cold_soak")
    assert s.quest_status("cold_soak") == "active"
    s.complete_quest("cold_soak")
    s.start_quest("cold_soak")
    assert s.quest_status("cold_soak") == "done"


def test_state_round_trips_through_json():
    s = StoryState.new("frost_morning")
    s.set("heard", 3)
    s.add("held", 1)
    s.add_evidence("chart_damaged")
    s.add_evidence("stiff_seal")
    s.complete_quest("cold_soak")
    s.set_ending("pulled_away")
    s.beat = "meeting"
    s.spend(42.5)
    back = StoryState.from_dict(json.loads(json.dumps(s.to_dict())))
    assert back == s
    assert back.evidence == ["chart_damaged", "stiff_seal"] and back.clock.left == tuning.CLOCK_S["frost_morning"] - 42.5


@pytest.mark.parametrize("data", [None, [], "story", 3, {"vars": "x", "evidence": {}, "quests": [], "ending": 4}])
def test_from_dict_falls_back_to_a_fresh_state_for_garbage(data):
    assert StoryState.from_dict(data) == StoryState()


def test_from_dict_keeps_what_it_can():
    s = StoryState.from_dict({
        "story": "frost_morning", "beat": "nowhere", "clock": {"left": "soon"}, "elapsed": float("nan"),
        "vars": {"heard": 2, "flag": True, "half": 1.0, "bad": "3", "Bad Name": 1, 5: 1, "frac": 1.5},
        "evidence": ["stiff_seal", "rumour", 7, "stiff_seal", "chart_all"],
        "quests": {"cold_soak": "done", "dawn_launch": "flying", "afternoon_launch": "active", "up": "done"},
        "ending": "rescued",
    })
    assert s.vars == {"heard": 2, "flag": 1, "half": 1, "ev_stiff_seal": 1, "ev_chart_all": 1}
    assert s.evidence == ["stiff_seal", "chart_all"]
    assert s.quests == {"cold_soak": "done", "afternoon_launch": "active", "dawn_launch": "todo"}
    assert s.ending is None                                  # Red Dust's ending, not this story's
    assert s.beat == "shop" and s.clock.left == tuning.CLOCK_S["frost_morning"] and s.elapsed == 0.0


def test_from_dict_trusts_the_evidence_list_over_stray_evidence_variables():
    # A hand-edited save that sets ev_chart_all without the chart would let the meeting offer it.
    s = StoryState.from_dict({"story": "frost_morning", "evidence": ["stiff_seal"],
                              "vars": {"ev_chart_all": 1, "ev_stiff_seal": 0, "ev_unknown": 1, "heard": 2}})
    assert s.evidence == ["stiff_seal"]
    assert s.vars == {"ev_stiff_seal": 1, "ev_unknown": 1, "heard": 2}
    assert all(s.get("ev_" + e) == int(s.has_evidence(e)) for e in ("stiff_seal", "chart_all"))


def test_red_dust_has_no_evidence_to_load():
    s = StoryState.from_dict({"story": "red_dust", "evidence": ["stiff_seal"], "vars": {"ev_stiff_seal": 1}})
    assert s.evidence == [] and s.vars == {}


def test_choose_takes_a_whole_number_index():
    r = run(FLOW, "start")
    lines_until_menu(r)
    for bad in (True, 1.0, "1"):
        with pytest.raises(TypeError):
            r.choose(bad)
    assert r.waiting
