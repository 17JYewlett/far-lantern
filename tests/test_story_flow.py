"""The story clock, the flow from beat to beat (too_late, snug, retries, rewards), and records across runs."""
from __future__ import annotations

import json

import pytest

from game.content.story import flow, tuning
from game.content.story.clock import Clock, format_seconds
from game.content.story.flow import FlowError
from game.content.story.records import StoryProgress
from game.content.story.state import StoryState


def ids_after(state: StoryState, *outcomes: str) -> list[str]:
    out = []
    for o in outcomes:
        beat = flow.advance(state, o)
        out.append(beat.id if beat is not None else None)
    return out


# ===================================================================== clock
def test_a_story_clock_counts_down_through_its_states():
    c = Clock.for_story("red_dust")
    assert (c.total, c.left, c.state, c.fraction, c.out, c.readout()) == (tuning.CLOCK_S["red_dust"], tuning.CLOCK_S["red_dust"], "calm", 1.0, False, format_seconds(tuning.CLOCK_S["red_dust"], round_up=True))
    warn, danger = tuning.CLOCK_WARN_S["red_dust"], tuning.CLOCK_DANGER_S["red_dust"]
    assert c.spend(tuning.CLOCK_S["red_dust"] - warn - 0.5) == ()
    assert c.spend(1.0) == ("warning",) and c.state == "warning" and c.reached("warning") and not c.reached("danger")
    assert c.spend(warn - danger) == ("danger",) and c.state == "danger"
    assert c.readout() == format_seconds(c.left, round_up=True)
    assert c.spend(1000.0) == ("out",) and c.out and c.left == 0.0 and c.fraction == 0.0 and c.readout() == "00:00"
    assert c.spend(5.0) == ()                                          # never below zero, never twice


def test_one_big_spend_crosses_every_threshold_in_order():
    c = Clock.for_story("frost_morning")
    assert c.spend(500.0) == ("warning", "danger", "out")


def test_the_clock_rounds_up_and_ignores_nonsense():
    c = Clock.for_story("frost_morning")
    c.spend(0.2)
    assert c.readout() == format_seconds(tuning.CLOCK_S["frost_morning"], round_up=True)          # 0.2 s spent still reads the full clock
    c.spend(59.8)
    assert c.readout() == format_seconds(tuning.CLOCK_S["frost_morning"] - 60.0, round_up=True)
    for bad in (0.0, -3.0, float("nan")):
        assert c.spend(bad) == () and c.left == pytest.approx(tuning.CLOCK_S["frost_morning"] - 60.0)
    assert format_seconds(61.4) == "01:01" and format_seconds(61.6) == "01:02" and format_seconds(float("inf")) == "00:00"


def test_a_stopped_clock_and_no_clock_do_not_move():
    c = Clock.for_story("frost_morning")
    c.stop()
    assert c.spend(100.0) == () and c.left == tuning.CLOCK_S["frost_morning"]
    none = Clock()
    assert none.spend(10.0) == () and none.state == "calm" and none.fraction == 1.0 and not none.out


def test_the_clock_survives_save_and_load():
    c = Clock.for_story("red_dust")
    c.spend(100.0)
    c.announce("warning")
    back = Clock.from_dict(json.loads(json.dumps(c.to_dict())), "red_dust")
    assert back == c
    assert Clock.from_dict({"left": 9999, "running": "yes", "announced": ["warning", "warning", "boo"]},
                           "red_dust") == Clock(tuning.CLOCK_S["red_dust"], tuning.CLOCK_S["red_dust"], c.warn_at, c.danger_at, True, ["warning"])
    assert Clock.from_dict({"left": -5}, "red_dust").left == 0.0
    assert Clock.from_dict(None, "nope") == Clock()


# ====================================================================== flow
def test_frost_morning_held():
    s = flow.start("frost_morning")
    assert flow.current(s).id == "shop" and s.clock.running
    assert ids_after(s, "done") == ["cold_soak"] and s.quest_status("cold_soak") == "active"
    assert ids_after(s, "failed") == ["cold_soak"]                     # a retry, on the same clock
    assert ids_after(s, "done") == ["meeting"]
    assert s.has_evidence("stiff_seal") and s.get("ev_stiff_seal") == 1 and s.quest_status("cold_soak") == "done"
    s.set("held", 1)                                                    # what the meeting decided
    assert ids_after(s, "done", "done", "done", "done", "done") == [
        "held", "afternoon_launch", "ending_held", "credits", "card"]
    assert not s.clock.running and s.finished and s.ending == "held"
    assert flow.advance(s) is None and flow.next_beat(s) is None


def test_frost_morning_pulled_away():
    s = flow.start("frost_morning")
    assert ids_after(s, "done", "done", "done", "done") == ["cold_soak", "meeting", "launched", "dawn_launch"]
    assert not s.clock.running                                          # the meeting stopped it
    s.spend(1000.0)
    assert s.clock.left == tuning.CLOCK_S["frost_morning"] and flow.current(s).id == "dawn_launch"
    assert ids_after(s, "failed", "done", "done", "done") == ["dawn_launch", "ending_pulled_away", "credits", "card"]
    assert s.ending == "pulled_away"


def test_skipping_the_cold_soak_goes_on_without_the_seal():
    s = flow.start("frost_morning")
    flow.advance(s)
    assert flow.advance(s, "skipped").id == "meeting" and not s.has_evidence("stiff_seal")
    with pytest.raises(FlowError):
        flow.advance(s, "skipped")                                      # a scene cannot be skipped


def test_dawn_before_the_meeting_is_too_late():
    s = flow.start("frost_morning")
    flow.advance(s)                                                     # into the cold soak
    assert not flow.interrupted(s)
    assert s.spend(tuning.CLOCK_S["frost_morning"]) == ("warning", "danger", "out")
    assert flow.interrupted(s)
    assert ids_after(s, "interrupted") == ["too_late"] and not s.has_evidence("stiff_seal")
    assert ids_after(s, "done", "done") == ["launched", "dawn_launch"]


def test_dawn_during_the_shop_still_leads_to_too_late_and_a_late_success_still_counts():
    """A scene no longer spends the clock, but one that finds it out (a save) still goes to too_late."""
    s = flow.start("frost_morning")
    s.spend(400.0)
    assert not flow.interrupted(s)                                      # scenes finish; the clock decides after
    assert flow.advance(s).id == "too_late"
    s = flow.start("frost_morning")
    flow.advance(s)
    s.spend(400.0)
    assert flow.advance(s, "done").id == "too_late" and s.has_evidence("stiff_seal")


def test_dawn_during_the_meeting_does_not_overrule_it():
    s = flow.start("frost_morning")
    flow.advance(s)
    flow.advance(s)
    s.spend(400.0)
    s.set("held", 1)
    assert not flow.interrupted(s) and flow.advance(s).id == "held"


def test_red_dust_rescued():
    s = flow.start("red_dust")
    assert ids_after(s, "done", "done", "done", "done", "done") == [
        "down", "boarding", "up", "ending_rescued", "card"]
    assert s.ending == "rescued" and s.finished and not s.clock.running


@pytest.mark.parametrize("beats_done", [0, 1, 2, 3])
def test_red_dust_the_storm_first_is_snug_wherever_it_comes(beats_done):
    s = flow.start("red_dust")
    for _ in range(beats_done):
        flow.advance(s)
    s.spend(tuning.CLOCK_S["red_dust"])
    beat = flow.current(s)
    assert flow.interrupted(s) is (beat.kind == "flight")
    assert flow.advance(s, "interrupted" if beat.kind == "flight" else "done").id == "ending_snug"
    assert ids_after(s, "done") == ["card"] and s.ending == "snug"


def test_outcomes_that_do_not_fit_are_refused():
    s = flow.start("red_dust")
    with pytest.raises(FlowError):
        flow.advance(s, "failed")                                       # a scene cannot fail
    with pytest.raises(FlowError):
        flow.advance(s, "gave_up")
    flow.advance(s)
    with pytest.raises(FlowError):
        flow.advance(s, "interrupted")                                  # time is left
    with pytest.raises(FlowError):
        flow.advance(s, "skipped")                                      # the descent cannot be skipped
    with pytest.raises(FlowError):
        flow.tracker(flow.start("red_dust"))                            # the call is not a flight


def test_the_tracker_comes_wired_to_the_story():
    s = flow.start("frost_morning")
    flow.advance(s)
    t = flow.tracker(s)
    assert t.quest.id == "cold_soak" and t.clock is s.clock and t.sites["pad"].body == "earth"


def test_elapsed_time_counts_every_beat_and_stops_at_the_card():
    s = flow.start("red_dust")
    for spent, flying in ((20.0, False), (70.0, True), (10.0, False), (50.0, True), (15.0, False)):
        if flying:
            s.spend(spent)                                              # a flight: the clock and the run's time
        else:
            assert s.pass_time(spent)                                   # a scene: the run's time; the clock holds
        flow.advance(s)
    assert flow.current(s).kind == "card" and s.elapsed == 165.0
    assert s.clock.spent == 120.0
    s.spend(30.0)
    assert s.elapsed == 165.0 and not s.pass_time(30.0)


# ================================================================== saving
def test_a_run_survives_save_and_load_mid_story():
    s = flow.start("frost_morning")
    flow.advance(s)
    s.spend(77.0)
    flow.advance(s)
    back = StoryState.from_dict(json.loads(json.dumps(s.to_dict())))
    assert back == s and flow.current(back).id == "meeting" and back.clock.left == tuning.CLOCK_S["frost_morning"] - 77.0
    assert back.has_evidence("stiff_seal") and back.elapsed == 77.0


# ================================================================= records
def test_records_keep_endings_and_best_times():
    p = StoryProgress()
    s = flow.start("red_dust")
    p.current = s
    s.spend(200.0)
    for _ in range(5):
        flow.advance(s)
    assert p.finish(s) is True and p.current is None
    rec = p.record("red_dust")
    assert (rec.runs, rec.endings, rec.last_ending, rec.best) == (1, ["rescued"], "rescued", 200.0)
    slow = flow.start("red_dust")
    slow.spend(300.0)
    flow.advance(slow)
    flow.advance(slow)
    assert p.finish(slow) is False and rec.endings == ["rescued", "snug"] and rec.last_ending == "snug"
    assert rec.best_by_ending == {"rescued": 200.0, "snug": 300.0} and rec.runs == 2


def test_progress_round_trips_and_survives_garbage():
    p = StoryProgress()
    p.finish(_finished("frost_morning", 250.0))
    p.current = flow.start("red_dust")
    back = StoryProgress.from_dict(json.loads(json.dumps(p.to_dict())))
    assert back.records == p.records and back.current == p.current
    for junk in (None, [], {"records": {"nope": {}, "red_dust": {"runs": -1, "best": "fast", "endings": ["held"]}}},
                 {"current": {"story": "red_dust", "finished": True}}):
        got = StoryProgress.from_dict(junk)
        assert got.current is None and all(r.runs >= 0 and r.best is None for r in got.records.values())
        assert "nope" not in got.records and all(not r.endings for r in got.records.values())


def _finished(story_id: str, seconds: float) -> StoryState:
    s = flow.start(story_id)
    s.spend(seconds)
    s.ending = "held" if story_id == "frost_morning" else "rescued"
    s.finished = True
    return s
