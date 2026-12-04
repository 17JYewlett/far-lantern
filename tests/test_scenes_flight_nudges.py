"""The coast nudge (game/scenes/flight_nudges.py): a long, safe coast at normal time says, once a flight, that time
can be hurried. Never on a coast up to a burn, in a story, with the hints hidden, or once warp has been used."""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pytest

from game.content import strings
from game.content.key_words import keyboard as said_on_keys
from game.scenes import flight_nudges, tuning
from game.scenes.flight_effects import say
from game.scenes.flight_nudges import CoastNudge

DT = 1.0 / 60.0
STEPS = int(tuning.COAST_HINT_SECONDS / DT) + 2


def stub(world, **fields):
    """A stand-in FlightScene: what the nudge reads, and a HUD that keeps its toasts."""
    toasts = []
    scene = SimpleNamespace(world=world, director=None, hints_on=True, report=SimpleNamespace(busy=False), app=None,
                            toasts=toasts, hud=SimpleNamespace(toast=lambda text, kind, seconds: toasts.append(text)))
    for name, value in fields.items():
        setattr(scene, name, value)
    return scene


def coast(scene, nudge, steps=STEPS):
    for _ in range(steps):
        nudge.update(scene, DT, say)
    return [t for t in scene.toasts if "hurries time" in t]


@pytest.fixture
def orbiting(make_world):
    world = make_world("Starter")
    world.place_in_orbit(world.system.home.id, world.system.home.low_orbit_altitude)
    assert world.situation() == "orbiting"
    world.vessel.input_throttle = 0.0
    return world


def test_a_long_coast_in_orbit_says_once_how_to_hurry_time(orbiting):
    scene, nudge = stub(orbiting), CoastNudge()
    assert coast(scene, nudge, STEPS - 4) == []                 # not yet: a moment's coast is no long coast
    said = coast(scene, nudge, 10)
    assert said == [said_on_keys(strings.COAST_HINT)]           # key words filled for the keyboard
    assert "{" not in said[0] and "full stop key" in said[0] and "comma key" in said[0]
    assert said[0].startswith("The full stop key hurries time")
    assert coast(scene, nudge, STEPS * 3) == said               # once a flight


def test_a_restart_rearms_it(orbiting):
    scene, nudge = stub(orbiting), CoastNudge()
    coast(scene, nudge)
    nudge.reset()
    assert len(coast(scene, nudge)) == 2


def test_the_nudge_stays_up_for_its_tuned_time(orbiting):
    said = []
    scene = stub(orbiting, hud=SimpleNamespace(toast=lambda text, kind, seconds: said.append((kind, seconds))))
    coast(scene, CoastNudge())
    assert said == [("info", tuning.COAST_HINT_TOAST_S)]


def test_a_coast_up_to_the_high_point_says_nothing(make_world):
    world = make_world("Starter")
    home = world.system.home
    world.place_in_orbit(home.id, home.atmosphere_height + 60.0)
    v = world.vessel
    r = v.radius()
    v.vx, v.vy = v.x / r * 60.0, v.y / r * 60.0                 # straight up, well clear of the air: a lob
    world.invalidate_prediction()
    assert world.situation() == "suborbital"
    assert not flight_nudges.coast_is_safe(world)
    assert coast(stub(world), CoastNudge(), STEPS) == []


def test_an_open_throttle_starts_the_count_again(orbiting):
    scene, nudge = stub(orbiting), CoastNudge()
    coast(scene, nudge, STEPS - 30)
    orbiting.vessel.input_throttle = 0.5
    nudge.update(scene, DT, say)
    assert nudge.coasted == 0.0
    orbiting.vessel.input_throttle = 0.0
    assert coast(scene, nudge, STEPS - 30) == []
    assert len(coast(scene, nudge, 40)) == 1


@pytest.mark.parametrize("change", [dict(director=SimpleNamespace(allows_toast=lambda topic: True)),
                                    dict(hints_on=False), dict(report=SimpleNamespace(busy=True))])
def test_no_nudge_in_a_story_with_the_hints_hidden_or_a_card_up(orbiting, change):
    assert coast(stub(orbiting, **change), CoastNudge()) == []


def test_a_story_would_filter_the_topic_anyway():
    from game.scenes.story_director import STORY_TOASTS
    assert flight_nudges.TOPIC not in STORY_TOASTS


def test_a_pilot_who_has_hurried_time_already_is_not_told(orbiting):
    scene, nudge = stub(orbiting), CoastNudge()
    orbiting.warp_index = 1
    nudge.update(scene, DT, say)
    orbiting.warp_index = 0
    assert coast(scene, nudge) == []


def test_a_path_that_meets_a_moon_is_safe_to_hurry(orbiting):
    patches = [SimpleNamespace(end="encounter")]
    world = SimpleNamespace(situation=lambda: "suborbital", predict=lambda: patches)
    assert flight_nudges.coast_is_safe(world)
    world.situation = lambda: "escaping"
    patches[:] = [SimpleNamespace(end="escape"), SimpleNamespace(end="encounter")]
    assert flight_nudges.coast_is_safe(world)
    patches[:] = [SimpleNamespace(end="escape"), SimpleNamespace(end="closed")]
    assert not flight_nudges.coast_is_safe(world)
    world.situation = lambda: "flying"
    assert not flight_nudges.coast_is_safe(world)
