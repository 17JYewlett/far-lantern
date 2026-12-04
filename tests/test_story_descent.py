"""A descent from orbit taught on its landing plate, key by key, the radio's way (game/content/story/descent.py).

Warm Ground's io_down and Red Dust's down (tuning.DESCENTS): no key while it
waits for the burn ("Burn at 30 m out"), the burn's key at the burn point,
drawn pressed at its throttle, X before the touchdown mark reaches the place,
C while a chute is packed on Mars, W and S near the ground. Red Dust's hop,
the tutorial's landing and Frost Morning are as they were. Real worlds, the
director's stand-in scene, no window.
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest  # noqa: E402

from game.content.story import descent, steps, text, tuning  # noqa: E402
from game.content.story import flow as engine  # noqa: E402
from game.content.story import stories  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from game.scenes import story_overlay as so  # noqa: E402
from test_story_director import FakeScene, run_at  # noqa: E402

DT = 1.0 / 60.0
STORIES = [("io_eruption", "io_down", "W", "To 25%", "Burn at 30 m out"),
           ("red_dust", "down", "Z", "Full power", "Burn at 400 m out")]


def descent_at(story_id: str):
    """(director, scene, world, the landing step, the story's sites) at the start of a descent."""
    d = sd.StoryDirector(run_at(story_id, "down"))
    scene = FakeScene(d)
    o = next(o for o in d.flight.objectives if o.kind == "land_near")
    return d, scene, scene.world, o, d.story.sites


def step_until(world, done, seconds: float) -> bool:
    for _ in range(int(round(seconds / DT))):
        if done():
            return True
        world.step(DT)
    return done()


def to_the_burn(world, o, sites) -> None:
    """Coast round until the burn's key shows."""
    assert step_until(world, lambda: descent.key_now(o, world, sites) is not None, 120.0)


def falling(world, altitude: float, speed: float) -> None:
    """Just above the ground at `altitude`, falling straight down at `speed` (negative: climbing), with C
    pressed where there is air (so the chute's key is not asked for)."""
    world.place_in_orbit(world.vessel.body.id, altitude)
    v = world.vessel
    up = v.up_angle()
    v.vx, v.vy = -math.cos(up) * speed, -math.sin(up) * speed
    v.angle = up
    if v.body.atmosphere_density0 > 0.0:
        world.deploy_parachutes()
    world.invalidate_prediction()
    world.drain_events()


# ============================================================================ the table
def test_each_descent_is_a_real_landing_step_and_its_keys_are_call_outs():
    found = set()
    for story_id in stories.STORY_ORDER:
        story = engine.story_of(engine.start(story_id))
        for b in story.beats:
            if b.kind != "flight" or b.quest not in tuning.DESCENTS:
                continue
            d = sd.StoryDirector(run_at(story_id, b.id))
            FakeScene(d)
            landing = [o for o in d.flight.objectives if o.kind == "land_near"]
            assert len(landing) == 1 and landing[0].site in story.sites, (story_id, b.quest)
            assert descent.plan(landing[0], story.sites) is not None
            found.add(b.quest)
    assert found == set(tuning.DESCENTS)
    for d in tuning.DESCENTS.values():
        assert d.burn in text.CALLOUTS and 0.0 < d.throttle <= 1.0 and d.burn_at_m > 0.0 and d.land_below_m > 0.0
    for key in (descent.ENGINE_OFF, descent.CHUTE, descent.SOFTER, descent.SLOWER):
        assert key in text.CALLOUTS
    assert descent.WAIT_BURN in text.CALLOUT_WAITS and descent.WAIT_DOWN in text.CALLOUT_WAITS


def test_the_numbers_the_radio_says_are_the_tables():
    """Hale says 30 metres out and 25% (tuning.DESCENTS["io_down"]); the plate waits with the same number."""
    io = tuning.DESCENTS["io_down"]
    assert io.burn_at_m == 30.0 and io.throttle == tuning.IO_CLIMB_MAX_THROTTLE == 0.25
    assert text.CALLOUTS[io.burn] == ("W", "To 25%")
    assert text.CALLOUT_WAITS["descend"].format(burn=io.burn_at_m) == "Burn at 30 m out"
    mars = tuning.DESCENTS["down"]
    assert text.CALLOUTS[mars.burn] == ("Z", "Full power") and mars.throttle == 1.0


# ============================================================================ the way down
@pytest.mark.parametrize("story_id, quest, cap, words, waiting", STORIES)
def test_in_orbit_the_plate_waits_with_no_key(story_id, quest, cap, words, waiting):
    d, scene, world, o, sites = descent_at(story_id)
    assert descent.phase(o, world, sites) == "orbit"
    assert steps.callout_now(o, world, sites) is None and not steps.key_due(o, world, sites)
    assert steps.wait_label(o, world, sites) == waiting
    assert so.callout_for(o, world.vessel, crewed=True, lifted=True, world=world, sites=sites) == (None, waiting)
    assert so.step_callout(d)[1] == (None, waiting)


@pytest.mark.parametrize("story_id, quest, cap, words, waiting", STORIES)
def test_the_burns_key_shows_at_the_burn_point_and_is_pressed_at_its_throttle(story_id, quest, cap, words, waiting):
    d, scene, world, o, sites = descent_at(story_id)
    burn = tuning.DESCENTS[quest]
    site = sites[o.site]
    to_the_burn(world, o, sites)
    ahead = descent.ahead_m(world, site.angle)
    assert burn.burn_at_m - 5.0 < ahead <= burn.burn_at_m           # the radio's "30 metres out", "just ahead"
    assert so.step_callout(d)[1:] == ((cap, words), False)          # due: not yet pressed
    assert steps.key_due(o, world, sites)
    world.vessel.input_throttle = burn.throttle / 2.0               # on its way up
    assert descent.key_now(o, world, sites) == burn.burn and not steps.key_pressed(o, world, sites)
    world.vessel.input_throttle = burn.throttle
    assert so.step_callout(d)[1:] == ((cap, words), True)           # at work
    assert not steps.key_due(o, world, sites)


@pytest.mark.parametrize("story_id, quest, cap, words, waiting", STORIES)
def test_x_shows_just_before_the_touchdown_mark_reaches_the_place(story_id, quest, cap, words, waiting):
    d, scene, world, o, sites = descent_at(story_id)
    burn = tuning.DESCENTS[quest]
    site = sites[o.site]
    to_the_burn(world, o, sites)
    world.vessel.input_throttle = burn.throttle
    assert step_until(world, lambda: descent.key_now(o, world, sites) == descent.ENGINE_OFF, 20.0)
    assert so.step_callout(d)[1] == text.CALLOUTS["engine_off"]
    past = descent.mark_past(world, site.angle)
    assert past is not None and past > 0.0                         # the mark is still past the place ...
    assert descent.mark_past(world, site.angle, tuning.DESCENT_X_LEAD_S) <= 0.0   # ... and nearly there
    world.vessel.input_throttle = 0.0                              # X at once: down past the place, inside it
    world.step(DT)
    assert 0.0 < descent.mark_past(world, site.angle) < 100.0      # the camp's and the base's 100 m


@pytest.mark.parametrize("story_id, quest, cap, words, waiting", STORIES)
def test_a_burn_far_too_early_or_past_the_place_gets_x(story_id, quest, cap, words, waiting):
    d, scene, world, o, sites = descent_at(story_id)
    burn = tuning.DESCENTS[quest]
    site = sites[o.site]
    assert descent.ahead_m(world, site.angle) > tuning.DESCENT_EARLY * burn.burn_at_m
    world.vessel.input_throttle = burn.throttle                    # straight away, the place far ahead
    assert descent.key_now(o, world, sites) == descent.ENGINE_OFF
    world.vessel.input_throttle = 0.0
    assert step_until(world, lambda: descent.ahead_m(world, site.angle) < -5.0, 200.0)
    assert descent.key_now(o, world, sites) is None                # gone past in orbit: no burn asked for
    assert steps.wait_label(o, world, sites) == waiting
    world.vessel.input_throttle = burn.throttle
    assert descent.key_now(o, world, sites) == descent.ENGINE_OFF


def test_on_mars_the_chute_comes_after_the_burn_and_on_io_there_is_none():
    for story_id, want in (("red_dust", descent.CHUTE), ("io_eruption", None)):
        d, scene, world, o, sites = descent_at(story_id)
        burn = tuning.DESCENTS[o.quest]
        to_the_burn(world, o, sites)
        world.vessel.input_throttle = burn.throttle
        assert step_until(world, lambda: descent.key_now(o, world, sites) == descent.ENGINE_OFF, 20.0)
        world.vessel.input_throttle = 0.0
        world.step(DT)
        assert descent.phase(o, world, sites) == "down"
        assert descent.key_now(o, world, sites) == want
        if want is None:
            assert steps.wait_label(o, world, sites) == text.CALLOUT_WAITS["land"]
        else:
            world.deploy_parachutes()                              # C: armed, it opens by itself in the air
            assert descent.key_now(o, world, sites) is None
            assert so.step_callout(d)[1] == (None, text.CALLOUT_WAITS["land"])


@pytest.mark.parametrize("story_id", ["io_eruption", "red_dust"])
def test_near_the_ground_w_softens_a_fast_fall_and_s_stops_a_climb(story_id):
    d, scene, world, o, sites = descent_at(story_id)
    burn = tuning.DESCENTS[o.quest]
    low = burn.land_below_m / 2.0
    falling(world, low, o.max_speed * 1.5)
    assert descent.phase(o, world, sites) == "landing"
    assert descent.key_now(o, world, sites) == descent.SOFTER
    assert so.step_callout(d)[1] == text.CALLOUTS["softer"]
    falling(world, low, o.max_speed * 0.5)                         # gently: nothing to press
    assert descent.key_now(o, world, sites) is None
    assert steps.wait_label(o, world, sites) == text.CALLOUT_WAITS["land"]
    falling(world, low, -2.0)                                      # climbing on the engine
    world.vessel.input_throttle = 1.0
    world.step(DT)
    assert world.vessel.vertical_speed() > tuning.CLIMB_MS
    assert descent.key_now(o, world, sites) == descent.SLOWER
    falling(world, low, o.max_speed * 0.1)                         # the engine holds a slow fall: it would climb
    world.vessel.input_throttle = 1.0
    v = world.vessel
    assert step_until(world, lambda: v.thrust_now > v.mass * v.body.mu / (v.x * v.x + v.y * v.y), 1.0)  # spooled up
    assert -v.vertical_speed() < o.max_speed * tuning.DESCENT_FALL_LOW
    assert descent.key_now(o, world, sites) == descent.SLOWER


def test_the_burns_key_waits_while_the_tank_is_dry():
    d, scene, world, o, sites = descent_at("io_eruption")
    to_the_burn(world, o, sites)
    world.vessel.set_fuel_fraction(0.0)
    assert descent.key_now(o, world, sites) is None
    assert steps.wait_label(o, world, sites) == "Burn at 30 m out"


# ============================================================================ as before elsewhere
def test_without_the_sites_a_descents_step_is_as_before():
    d, scene, world, o, sites = descent_at("io_eruption")
    assert steps.callout_now(o, world) == steps.callout_now(o, world, None)
    assert so.callout_for(o, world.vessel, crewed=True, lifted=True, world=world)[1] != "Burn at 30 m out"


@pytest.mark.parametrize("story_id, beat", [("red_dust", "hop"), ("round_before_tea", "home"),
                                            ("round_before_tea", "up"), ("frost_morning", "afternoon_launch")])
def test_other_steps_ignore_the_sites(story_id, beat):
    d = sd.StoryDirector(run_at(story_id, beat))
    scene = FakeScene(d)
    world = scene.world
    sites = d.story.sites
    for o in d.flight.objectives:
        assert descent.plan(o, sites) is None
        assert steps.callout_now(o, world, sites) == steps.callout_now(o, world)
        assert steps.key_pressed(o, world, sites) == steps.key_pressed(o, world)
        assert steps.wait_label(o, world, sites) == steps.wait_label(o, world)
        for lifted in (False, True):
            assert so.callout_for(o, world.vessel, crewed=True, lifted=lifted, world=world, sites=sites) == \
                so.callout_for(o, world.vessel, crewed=True, lifted=lifted, world=world)


def test_once_down_the_plate_goes():
    d, scene, world, o, sites = descent_at("io_eruption")
    world.vessel.landed = True
    assert descent.phase(o, world, sites) is None and descent.key_now(o, world, sites) is None
    assert so.callout_for(o, world.vessel, crewed=True, lifted=True, world=world, sites=sites) is None


def test_the_waiting_plate_is_no_wider_than_the_opening_one():
    import pygame
    from game.content import strings
    from game.ui import callouts, kit
    pygame.font.init()
    kit.set_window((1024, 576))
    widest = callouts.plate_size(*strings.OPENING_HINT)[0]       # as test_story_tutorial_engine's other plates
    for b in tuning.DESCENTS.values():
        label = text.CALLOUT_WAITS["descend"].format(burn=b.burn_at_m)
        assert callouts.plate_size(None, label)[0] <= widest, label
