"""Which track plays where (game/music.py pick_track), with stand-in apps: no window, no mixer.

Frost Morning's ending is decided by the run's beat, so the track holds through the ending's
diverted knots, the dedication and the card (it used to flip back and forth four times).
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402

from game import music  # noqa: E402
from game.content.story import stories  # noqa: E402
from game.content.story.state import StoryState  # noqa: E402

VESSEL = music.STORY_TRACKS["frost_morning"]


def _story_app(sid: str, beat: str, knot: str = "", scene_name: str = "story", ending: str | None = None):
    state = StoryState.new(sid)
    state.beat = beat
    state.ending = ending
    runner = SimpleNamespace(knot=knot)
    scene = SimpleNamespace(story=stories.find(sid), state=state, player=SimpleNamespace(runner=runner),
                            report=None, director=None)
    return SimpleNamespace(scene=scene, scene_name=scene_name, session=SimpleNamespace(story=None))


def test_the_music_files_are_there():
    for track in (music.BACKGROUND, music.FAILURE, *music.STORY_TRACKS.values()):
        assert (music.MUSIC_DIR / f"{track}.mp3").is_file(), track


@pytest.mark.parametrize("beat, knot, ending", [
    ("ending_held", "ending_held", "held"),
    ("ending_held", "held_end_ember", "held"),           # a knot the ending diverts to: it used to flip back
    ("ending_pulled_away", "pulled_end", "pulled_away"),
    ("credits", "credits", "held"),                     # the dedication
    ("card", "", "held"),                                # the ending card, to the end of the run
])
def test_frost_mornings_ending_holds_drift_toward_stillness(beat, knot, ending):
    assert music.pick_track(_story_app("frost_morning", beat, knot, ending=ending)) == music.FAILURE


@pytest.mark.parametrize("beat, knot", [
    ("shop", "shop"),
    ("meeting", "show_chart_all"),
    ("launched", "launched"),
    ("too_late", "too_late"),
])
def test_frost_mornings_talking_scenes_play_its_own_track(beat, knot):
    assert music.pick_track(_story_app("frost_morning", beat, knot)) == VESSEL


def test_frost_mornings_flight_plays_its_own_track():
    app = _story_app("frost_morning", "dawn_launch", scene_name="story_flight")
    assert music.pick_track(app) == VESSEL


def test_without_a_run_state_the_knot_still_decides():
    app = _story_app("frost_morning", "shop", "ending_held")
    app.scene.state = None
    assert music.pick_track(app) == music.FAILURE
    app.scene.player.runner.knot = "shop"
    assert music.pick_track(app) == VESSEL


def test_a_lost_ending_plays_the_failure_track_to_the_end_of_the_run():
    for beat in ("ending_lost", "credits", "card"):
        app = _story_app("frost_morning", beat, ending="lost")
        assert music.pick_track(app) == music.FAILURE, beat


def test_other_stories_endings_keep_their_own_track():
    # only Frost Morning's endings play Drift Toward Stillness (the person's plan); a lost ending aside
    app = _story_app("red_dust", "ending_rescued", "ending_rescued", ending="rescued")
    assert music.pick_track(app) == music.STORY_TRACKS["red_dust"]
    app = _story_app("round_before_tea", "card", ending="home")
    assert music.pick_track(app) == music.STORY_TRACKS["round_before_tea"]


def test_the_beats_after_an_ending_are_found_from_the_story():
    assert music._ending_beats("frost_morning") == frozenset(
        {"ending_held", "ending_pulled_away", "ending_lost", "credits", "card"})
    assert "dawn_launch" not in music._ending_beats("frost_morning")
    assert music._ending_beats("no_such_story") == frozenset()


def test_menu_workshop_and_free_flight_play_the_background():
    for name in ("menu", "stories", "build", "flight", "controls"):
        app = SimpleNamespace(scene=SimpleNamespace(report=None), scene_name=name)
        assert music.pick_track(app) == music.BACKGROUND, name


def test_a_failed_flight_plays_the_failure_track():
    report = SimpleNamespace(phase="card", report={"kind": "crash"})
    app = SimpleNamespace(scene=SimpleNamespace(report=report), scene_name="flight")
    assert music.pick_track(app) == music.FAILURE
    report.report = {"kind": "landed"}
    assert music.pick_track(app) == music.BACKGROUND
