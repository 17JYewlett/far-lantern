"""Story flights that forgive a new pilot fairly: the hint card holds the story clock, a landing site gone by in
orbit flies the run-in again by itself, Marmalade waking over a lander already on the ground says "Stay put", and
Red Dust's climb starts with a keyed plate.

Headless: real worlds, the story director with test_story_director's stand-in flight scene, no window, no GL.
game/scenes/story_director.py, game/content/story/quests.py and passing.py, stories/io_eruption.py and
red_dust.py, scripts/io_eruption.story.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content.key_words import keyboard as said_on_keys  # noqa: E402
from game.content.story import passing, stories, text  # noqa: E402
from game.content.story import tuning as T  # noqa: E402
from game.content.story.runner import End, Runner  # noqa: E402
from game.content.story.script import Line  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from game.scenes import story_overlay as so  # noqa: E402
from test_story_director import DT, FakeScene, abort_pilot, fly, fly_until, run_at  # noqa: E402

IO = stories.get("io_eruption")
RED = stories.get("red_dust")


def crash_now(scene) -> None:
    """The sim's own crash, as an impact calls it (the story smoke's Run.crash)."""
    scene.world._crash("impact", max(scene.world.vessel.speed(), 20.0))


def card_seconds(d, scene, pilot=None) -> float:
    """Fly on with nobody pressing anything until the hint card has gone by itself: how long it was up."""
    up = d.timer
    while d.phase == "failed":
        up = d.timer + DT
        assert not fly(d, scene, DT, pilot)
    return up


# ============================================================================ the card holds the clock
def test_the_hint_card_holds_the_clock_but_counts_the_run_time():
    run = run_at("io_eruption", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    fly(d, scene, 2.0)
    crash_now(scene)
    fly_until(d, scene, lambda d: d.phase == "failed", 2.0)
    clock, elapsed = run.state.clock.left, run.state.elapsed
    assert d.fail_reason == "crashed" and 0.0 < clock < run.state.clock.total
    assert not fly(d, scene, 10.0)                           # the card up for 10 s: nobody presses anything
    assert d.phase == "failed" and d.card_up
    assert run.state.clock.left == clock                     # held: the pilot's hands are off
    assert run.state.elapsed == pytest.approx(elapsed + 10.0, abs=DT)     # the run's time still counts


def test_red_dusts_storm_holds_with_the_clock_while_the_card_is_up():
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    fly(d, scene, 2.0)
    crash_now(scene)
    fly_until(d, scene, lambda d: d.phase == "failed", 2.0)
    front = d.storm.front_angle()
    fly(d, scene, 5.0)
    assert d.storm.front_angle() == pytest.approx(front)


def test_frost_mornings_missed_abort_still_restarts_by_itself_after_the_card():
    run = run_at("frost_morning", "dawn_launch")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    pilot = abort_pilot(miss_first=True)
    fly_until(d, scene, lambda d: d.phase == "failed", sd.COUNTDOWN_S + 10.0, pilot)
    assert d.fail_reason == "missed" and d.fail_reason in sd.AUTO_RETRY_REASONS
    assert card_seconds(d, scene, pilot) == pytest.approx(sd.auto_retry_after("missed"), abs=DT) and d.attempts == 2


# ============================================================================ a missed pass: back to the run-in
@pytest.mark.parametrize("story_id, beat, site", [("io_eruption", "down", "camp"), ("red_dust", "down", "base")])
def test_a_burn_missed_altogether_goes_back_to_the_run_in_by_itself(story_id, beat, site):
    run = run_at(story_id, beat)
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    story = stories.get(story_id)
    world = scene.world
    start_ahead = passing.ahead_m(world.vessel, story.sites[site].angle)
    assert start_ahead > 0.0                                 # the run-in: the site ahead at the start
    left = run.state.clock.left
    fly_until(d, scene, lambda d: d.phase == "failed", 60.0)          # nobody touches a key
    assert d.fail_reason == "passed" and d.fail_reason in sd.AUTO_RETRY_REASONS
    assert d.fail_hint == text.QUEST_FAIL_HINTS[d.quest.id]["passed"]
    spent = left - run.state.clock.left
    lap = 110.0 if story_id == "io_eruption" else 149.0
    assert 30.0 < spent < 45.0 and spent < lap / 2.0       # about the run-in, not a lap
    assert card_seconds(d, scene) == pytest.approx(sd.auto_retry_after("passed"), abs=DT)   # then the run-in by itself
    assert d.attempts == 2 and d.phase == "flying" and scene.restarts == 1
    assert passing.ahead_m(scene.world.vessel, story.sites[site].angle) == pytest.approx(start_ahead, abs=1.0)
    assert left - run.state.clock.left == pytest.approx(spent, abs=0.1)   # the card cost the clock nothing


def test_the_passed_cards_fit_three_lines_and_say_the_lap_and_the_burn():
    pygame.init()
    from game.ui import fonts, kit
    kit.set_window((1024, 576))
    room = so.CARD_W - 2 * so.CARD_PAD_X
    io = said_on_keys(text.QUEST_FAIL_HINTS["io_down"]["passed"])
    red = said_on_keys(text.QUEST_FAIL_HINTS["down"]["passed"])
    for hint in (io, red, said_on_keys(text.FAIL_HINTS["passed"])):
        assert len(fonts.pixel_face(1).wrap(hint, room)) <= 3, hint
    assert io.startswith("Past the camp.") and "not round again" in io and "at 30 metres out, W to 25%" in io
    assert red.startswith("Past the base.") and "not round again" in red and "Z when the base is just ahead" in red


# ============================================================================ she wakes over a lander on the ground
def _lines(run, knot: str) -> list[str]:
    runner = Runner(run.script, run.state, knot)
    out = []
    for _ in range(40):
        beat = runner.step()
        if isinstance(beat, Line):
            out.append(beat.text)
        elif isinstance(beat, End) or beat is None:
            break
    return out


@pytest.mark.parametrize("touching", ["landed", "in_contact", "air"])
def test_marmalade_waking_says_stay_put_to_a_lander_on_the_ground_and_the_ending_agrees(touching):
    run = run_at("io_eruption", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    world = scene.world
    v = world.vessel
    if touching != "air":
        world.place_landed("io", IO.sites["camp"].angle - 30.0 / v.body.radius)
        if touching == "in_contact":                         # touching down, not yet at rest
            v.landed, v.in_contact = False, True
    d.update(DT, DT, [])                                     # (the approach's own lines, heard on the way down)
    d.radio.clear()
    d.radio.heard.clear()
    run.state.clock.left = 0.0                               # she goes now
    d.update(DT, DT, [])
    said = " ".join(line.text for line in d.radio.heard + d.radio.queue)
    assert d.phase == "leaving" and d.next_beat.id == "ending_sheltered"
    if touching == "air":
        assert "Pull up, pilot" in said and "Stay put" not in said and run.state.get("grounded") == 0
    else:
        assert "Stay put, pilot" in said and "Pull up" not in said and run.state.get("grounded") == 1
    assert run.state.clock.announced.count("out") == 1
    ending = " ".join(_lines(run, "ending_sheltered"))
    if touching == "air":
        assert "before you are down" in ending and "Circle up there" in ending
    else:
        assert "as you touch down" in ending and "Sit tight in the lander" in ending
        assert "before you are down" not in ending


# ============================================================================ Red Dust's climb: a key on the ground
def test_red_dusts_climb_shows_z_full_power_on_the_ground_then_its_steering_hint():
    run = run_at("red_dust", "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    v = scene.world.vessel
    assert v.landed and d.own_callout() == "full"
    fly(d, scene, 45 * DT)
    number, (cap, words), pressed = so.step_callout(d)
    assert (number, cap, words, pressed) == (so.OBJ_FIRST_NUMBER, "Z", "Full power", False)
    assert [o.label for o in d.flight.objectives] == ["Lift off on full power", "Climb back to orbit"]
    scene.throttle = 1.0
    fly_until(d, scene, lambda d: "lift" in d.tracker.done, 5.0)
    fly(d, scene, 0.5)
    number, (cap, words), _ = so.step_callout(d)
    assert number == so.OBJ_FIRST_NUMBER + 1 and (cap, words) != ("Z", "Full power")
    assert not v.landed and d.phase == "flying"
