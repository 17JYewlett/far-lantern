"""The parachute, the escape tower, a leak, a break-up and a dry tank have sounds (game/scenes/flight_effects.py).

A stand-in flight scene records every sound, knock, toast and particle burst; no window, no mixer.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402

from game.audio import SOUND_NAMES, tuning  # noqa: E402
from game.content import strings  # noqa: E402
from game.scenes.flight_controls import FlightControls  # noqa: E402
from game.scenes.flight_effects import EventReactions  # noqa: E402
from game.scenes.story_director import STORY_TOASTS  # noqa: E402
from game.sim.events import SimEvent  # noqa: E402


class Recorder:
    def __init__(self) -> None:
        self.sounds: list[tuple[str, float]] = []
        self.toasts: list[str] = []
        self.kicks: list[float] = []
        self.bursts: list[str] = []


def stand_in(director=None, chute: str = "packed", rec: Recorder | None = None):
    rec = rec or Recorder()
    body = SimpleNamespace(id="earth")
    vessel = SimpleNamespace(body=body, vx=0.0, vy=0.0, throttle=0.0, destroyed=False)
    world = SimpleNamespace(vessel=vessel, chute_state=lambda: chute, situation=lambda: "flying")
    scene = SimpleNamespace(
        app=None, director=director, world=world, icon_scale=1.0, throttle=0.5,
        audio=SimpleNamespace(play=lambda name, volume=1.0: rec.sounds.append((name, volume))),
        feel=SimpleNamespace(kick=rec.kicks.append, flash_to=lambda a: None),
        hud=SimpleNamespace(toast=lambda text, kind="info", seconds=3.0: rec.toasts.append(text)),
        particles=SimpleNamespace(emit_burst=lambda x, y, vx, vy, kind, scale, up=None, tint=None:
                                  rec.bursts.append(kind)),
        discoveries=SimpleNamespace(on_event=lambda e: []),
    )
    return scene, rec


def event(kind: str, **data) -> SimEvent:
    base = {"x": 0.0, "y": 1000.0, "body": "earth"}
    base.update(data)
    return SimEvent(kind, 12.0, base)


class Director:
    """A story's director, flying: it lets through only STORY_TOASTS (StoryDirector.allows_toast)."""

    phase = "flying"

    def allows_toast(self, topic: str) -> bool:
        return topic in STORY_TOASTS


def names(rec: Recorder) -> list[str]:
    return [n for n, _ in rec.sounds]


@pytest.mark.parametrize("kind, data, sound", [
    ("chute_open", {"auto": False, "speed": 40.0, "q": 300.0}, "chute_open"),
    ("chute_open", {"auto": True, "speed": 40.0, "q": 300.0}, "chute_open"),
    ("escape_fired", {"thrust": 10000.0, "burn": 1.5}, "escape_fire"),
    ("escape_jettisoned", {"speed": 30.0, "altitude": 400.0}, "escape_jettison"),
    ("failure", {"failure": "joint_leak", "part_id": "booster", "breakup_in": 3.5}, "leak"),
    ("fuel_out", {"stages_left": 0}, "fuel_out"),
])
def test_each_moment_plays_its_own_sound_once(kind, data, sound):
    scene, rec = stand_in()
    EventReactions(scene).handle_all([event(kind, **data)])
    assert names(rec).count(sound) == 1, rec.sounds
    assert sound in SOUND_NAMES and sound in tuning.ONESHOT_PEAK
    assert tuning.EVENT_SOUNDS[kind] == sound


def test_an_abandoned_stack_coming_apart_is_a_distant_thud_and_the_rockets_own_is_the_crashs():
    scene, rec = stand_in()
    EventReactions(scene).handle_all([event("breakup", failure="joint_leak", part_id="booster", on_vessel=False,
                                            pieces=3)])
    assert rec.sounds == [("touchdown_hard", 0.6)]
    scene, rec = stand_in()
    EventReactions(scene).handle_all([event("breakup", failure="joint_leak", part_id="booster", on_vessel=True,
                                            pieces=4)])
    assert rec.sounds == []                         # the "crash" that follows has its own sound


def test_only_a_chute_that_opened_by_itself_is_announced():
    scene, rec = stand_in()
    EventReactions(scene).handle_all([event("chute_open", auto=False)])
    assert rec.toasts == [] and rec.kicks == [0.12]  # C's own toast already said "Parachute open."
    EventReactions(scene).handle_all([event("chute_open", auto=True)])
    assert rec.toasts == [strings.CHUTE_AUTO_OPEN]


def test_in_a_story_the_sounds_play_but_the_new_toasts_stay_quiet():
    scene, rec = stand_in(director=Director())
    reactions = EventReactions(scene)
    reactions.handle_all([event("chute_open", auto=True)])
    reactions.handle_all([event("escape_jettisoned")])
    assert names(rec) == ["chute_open", "escape_jettison"]
    assert rec.toasts == []
    assert "chute_auto" not in STORY_TOASTS and "escape_jettisoned" not in STORY_TOASTS


def test_the_escape_tower_kicks_puffs_and_says_the_chute_is_free_only_when_there_is_one():
    scene, rec = stand_in()
    EventReactions(scene).handle_all([event("escape_fired")])
    assert rec.kicks == [0.3] and rec.bursts == ["puff"]
    EventReactions(scene).handle_all([event("escape_jettisoned")])
    assert rec.toasts == [strings.ESCAPE_JETTISONED]
    scene, rec = stand_in(chute="none")
    EventReactions(scene).handle_all([event("escape_jettisoned")])
    assert names(rec) == ["escape_jettison"] and rec.toasts == []


def test_the_escape_puff_stays_home_when_the_event_is_on_another_world():
    scene, rec = stand_in()
    EventReactions(scene).handle_all([event("escape_fired", body="moon")])
    assert names(rec) == ["escape_fire"] and rec.bursts == []


# ---------------------------------------------------------------- the keys
def controls(result: str = "open", fires: bool = True):
    scene, rec = stand_in()
    scene.world.deploy_parachutes = lambda: result
    scene.world.chute_safe_speed = lambda: 60.0
    scene.world.fire_escape = lambda: fires
    return scene, rec, FlightControls(scene)


def test_e_leaves_the_sound_to_the_escape_event():
    scene, rec, c = controls()
    c.escape()
    assert rec.sounds == [] and scene.throttle == 0.0       # no borrowed decoupler "stage" any more
    assert rec.toasts == [strings.ESCAPE_FIRED]
    scene, rec, c = controls(fires=False)
    c.escape()
    assert names(rec) == ["error"]


@pytest.mark.parametrize("result, sounds", [
    ("open", []),                  # the "chute_open" event plays the canopy
    ("armed", ["click"]),
    ("torn", ["error"]),
    ("none", ["error"]),
])
def test_c_clicks_only_when_it_arms_the_chute(result, sounds):
    scene, rec, c = controls(result)
    c.parachute()
    assert names(rec) == sounds
