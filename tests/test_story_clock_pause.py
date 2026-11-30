"""The story clock holds while people talk and runs only in flight; `@demo off` puts the board away; Frost
Morning's backdrops (the Long Lantern in the shop, the Sample Kettle on the test pad).

Headless, no GL: the story scene runs against test_story_ui's stand-in App, the director against
test_story_director's stand-in flight scene.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content.story import flow, paths, stories, tuning  # noqa: E402
from game.content.story.clock import format_seconds  # noqa: E402
from game.content.story.runner import DEMO_OFF, Runner, check_command  # noqa: E402
from game.content.story.script import Command, load, parse_text  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from game.scenes import story_stage  # noqa: E402
from test_story_director import FakeScene, cold_soak_pilot, fly, run_at  # noqa: E402
from test_story_ui import _App, _press  # noqa: E402

FRAME = 1.0 / 60.0


@pytest.fixture(autouse=True)
def _pygame():
    pygame.font.init()
    yield


# ======================================================================= talk holds the clock
@pytest.mark.parametrize("sid", stories.STORY_ORDER)
def test_a_talking_scene_holds_the_clock_but_counts_the_run_time(sid):
    app = _App()
    app.switch("story", story=sid)
    sc = app.scene
    full = tuning.CLOCK_S[sid]
    for _ in range(600):                                          # ten seconds on the first line
        sc.update(FRAME)
    assert sc.state.clock.left == full and sc.state.clock.running
    assert sc.state.clock.readout() == format_seconds(full, round_up=True)     # the decal shows the held value
    assert sc.state.elapsed == pytest.approx(10.0)                # ... and the card's run time still counts it
    first = flow.current(sc.state).id
    for _ in range(200):                                          # read on to the end of the first scene
        if flow.current(sc.state).id != first:
            break
        if sc.player is not None and sc.player.menu is not None:
            _press(sc, pygame.K_1)
        else:
            _press(sc, pygame.K_SPACE)
        sc.update(FRAME)
    assert flow.current(sc.state).id != first and sc.state.clock.left == full


def test_a_flight_spends_the_clock_and_the_hold_after_it_does_not():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    clock = run.state.clock
    for _ in range(140):
        if d.phase == "leaving":
            break
        fly(d, scene, 0.5, cold_soak_pilot)
    assert d.phase == "leaving" and d.outcome == "done"
    assert clock.spent > 10.0                                     # the flight spent sim seconds
    left, elapsed = clock.left, run.state.elapsed
    fly(d, scene, 1.0)                                            # the hold before the meeting: talk
    assert clock.left == left and run.state.elapsed == pytest.approx(elapsed + 1.0)


def test_a_scene_played_with_no_screen_counts_its_reading_as_run_time_only():
    run = run_at("red_dust")
    seconds = run.play_scene()
    assert seconds > 10.0 and run.state.elapsed == pytest.approx(seconds)
    assert run.state.clock.left == tuning.CLOCK_S["red_dust"]


def test_pass_time_counts_the_run_but_never_the_clock():
    s = flow.start("round_before_tea")
    assert s.pass_time(12.5) and s.elapsed == 12.5 and s.clock.left == s.clock.total
    for bad in (0.0, -1.0, float("nan"), float("inf"), "5"):
        assert not s.pass_time(bad)
    assert s.spend(2.0) == () and s.elapsed == 14.5 and s.clock.left == s.clock.total - 2.0


def test_the_clocks_said_aloud_agree_with_tuning():
    """Every scene holds its clock, so the opening lines say the exact length (AGENTS.md section 5, rule 12)."""
    said = {sid: " ".join(n.text for k in load(stories.get(sid).script_path).knots.values() for n in k.nodes
                          if hasattr(n, "speaker")) for sid in stories.STORY_ORDER}
    assert tuning.CLOCK_S["frost_morning"] == 150.0 and "Dawn in two and a half minutes" in said["frost_morning"]
    assert tuning.CLOCK_S["red_dust"] == 225.0 and "take under four minutes" in said["red_dust"]
    assert "You've got under four" in said["red_dust"]
    assert tuning.CLOCK_S["round_before_tea"] == 210.0 and "Tea in three and a half minutes" in said["round_before_tea"]
    for text in said.values():
        assert "four and a half" not in text and "under four minutes. I timed" not in text


# ======================================================================= @demo off
def test_demo_off_parses_and_checks_in_every_story():
    script = parse_text("=== a\n@demo seal_squeeze\nTALLOW: Squeeze it.\n@demo off\n-> END\n", "frost_morning")
    cmds = [n for n in script.knots["a"].nodes if isinstance(n, Command)]
    assert [(c.verb, c.args) for c in cmds] == [("demo", ("seal_squeeze",)), ("demo", (DEMO_OFF,))]
    for sid in stories.STORY_ORDER:
        assert check_command("demo", (DEMO_OFF,), stories.get(sid)) is None
    assert check_command("demo", ("of",), stories.get("frost_morning")) is not None
    assert paths.command_cost(cmds[1]) == 0.0 and paths.command_cost(cmds[0]) == tuning.READ_DEMO_S


def test_demo_off_hides_the_seal_diagram_before_gauge_speaks_and_the_test_pad_follows():
    from game.scenes.story import ScenePlayer
    story = stories.get("frost_morning")
    script = load(story.script_path)
    p = ScenePlayer(story, flow.start("frost_morning"), script, "shop")
    seen = []
    p.next()
    while not p.done:
        if p.menu is not None:                  # the word of luck (Ember), then the fork (the test flight)
            p.choose(0)
            continue
        if p.line is not None:
            seen.append((p.line.speaker, p.demo, p.board, p.backdrop))
        p.next()
    squeeze = [s for s in seen if s[1] == "seal_squeeze"]
    assert squeeze and all(board for _, _, board, _ in squeeze) and squeeze[0][0] == "TALLOW"
    gauge = next(s for s in seen if s[0] == "GAUGE")
    assert gauge[1] is None and gauge[2] is False                 # the board is away before the weather
    on_test_pad = [s for s in seen if s[3] == ("test_pad", "night")]
    assert on_test_pad and on_test_pad[0][0] == "TALLOW" and seen[-1] == on_test_pad[-1]   # Tallow brings the kettle
    assert seen[0][3] == ("shop", "night")


def test_demo_off_in_the_meeting_puts_the_shown_seal_away_too():
    from game.scenes.story import ScenePlayer
    story = stories.get("frost_morning")
    script = parse_text("=== m\n@demo seal_cup\nTALLOW: Oh.\n@demo off\nGAUGE: Weather.\n-> END\n", "frost_morning")
    p = ScenePlayer(story, flow.start("frost_morning"), script, "m")
    p.next()
    assert p.demo == "seal_cup" and p.shown == "stiff_seal" and p.board
    p.next()
    assert p.line.speaker == "GAUGE" and p.demo is None and p.shown is None and not p.board
    assert p.handled == ["demo", "demo"] and p.commands[1].args == (DEMO_OFF,)


def test_the_runner_hands_demo_off_back_as_a_command():
    script = parse_text("=== a\n@demo off\n-> END\n", "red_dust")
    beat = Runner(script, flow.start("red_dust"), "a").step()
    assert isinstance(beat, Command) and beat.verb == "demo" and beat.args == (DEMO_OFF,)


# ======================================================================= Frost Morning's backdrops
def test_the_shop_shows_the_long_lantern_and_the_test_pad_the_sample_kettle():
    places = story_stage.PLACES
    assert places[("frost_morning", "shop")].design == "long_lantern"           # the rocket the picker shows
    assert places[("frost_morning", "test_pad")] == story_stage.Look("cold_soak", zoom=2.4, lift=0.20, exposure=0.9)
    frost = stories.get("frost_morning")
    assert "test_pad" in frost.places and check_command("backdrop", ("test_pad", "night"), frost) is None
    assert ("frost_morning", "shop", "afternoon") in story_stage.EMPTY_AT       # the Long Lantern is gone then
    assert ("frost_morning", "shop", "night") not in story_stage.EMPTY_AT
