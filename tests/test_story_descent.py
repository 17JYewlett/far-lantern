"""A descent from orbit taught on its landing plate, key by key, the radio's way (game/content/story/descent.py).

Warm Ground's io_down and Red Dust's down (tuning.DESCENTS): no key while it
waits for the burn ("Burn at 30 m out"), the burn's key at the burn point,
drawn pressed at its throttle, X before the touchdown mark reaches the place,
C while a chute is packed on Mars, W and S near the ground. Red Dust's hop,
the tutorial's landing and Frost Morning are as they were. Real worlds, the
director's stand-in scene, no window.
"""
from __future__ import annotations

import itertools
import math
import os
import re
from pathlib import Path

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
C_LATE_S = 1.2               # a pilot slower to the C plate than Juno's line is to come: the engine spools down
                             # for about 0.2 s after X (engine_off), and the line waits behind Rhee's, RADIO_CUT_S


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


def falling(world, altitude: float, speed: float, throttle: float | None = 0.0) -> None:
    """About `altitude` above the ground below, falling straight down at `speed` (negative: climbing) with
    the throttle at `throttle` (None: the throttle that holds its weight), and C pressed where there is air
    (so the chute's key is not asked for). The speed is held for a quarter of a second, so what the rocket
    feels (descent.braking) has settled."""
    world.place_in_orbit(world.vessel.body.id, altitude)
    v = world.vessel
    lift = altitude - v.altitude()                                 # from the base radius to the hills below
    v.x += math.cos(v.up_angle()) * lift
    v.y += math.sin(v.up_angle()) * lift
    v.angle = v.up_angle()
    v.input_throttle = weight_throttle(world) if throttle is None else throttle
    if v.body.atmosphere_density0 > 0.0:
        world.deploy_parachutes()
    for _ in range(15):
        up = v.up_angle()
        v.vx, v.vy = -math.cos(up) * speed, -math.sin(up) * speed
        world.step(DT)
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
    assert past is not None and past > burn.aim_past_m             # the mark is still past its aim ...
    assert descent.mark_past(world, site.angle, tuning.DESCENT_X_LEAD_S) <= burn.aim_past_m   # ... and nearly there
    world.vessel.input_throttle = 0.0                              # X at once: down past the place, inside it
    world.step(DT)
    assert 0.0 < descent.mark_past(world, site.angle) < 100.0 + burn.aim_past_m   # the camp's and base's 100 m


@pytest.mark.parametrize("story_id, quest, cap, words, waiting", STORIES)
@pytest.mark.parametrize("rate", [1.0, 0.25])
def test_the_first_moment_of_the_burn_never_flashes_x(story_id, quest, cap, words, waiting, rate):
    """The 2026-12-04 review: at the very start of a gentle burn the touchdown mark first meets the ground
    about half-way round the world, and measured round the back it read as short of the place, so X showed
    for a frame or three just as the burn began. The throttle opened from nothing at the burn point, at W's
    rate (game/scenes/tuning.py THROTTLE_RATE and THROTTLE_FINE_FLOOR) and at a quarter of it (a trigger
    half pressed): the burn's key until the first X, and that X only once the place is passed, or the mark
    (DESCENT_X_LEAD_S on) has reached its aim with the mark itself near the place, the throttle well open."""
    d, scene, world, o, sites = descent_at(story_id)
    burn = tuning.DESCENTS[quest]
    site = sites[o.site]
    to_the_burn(world, o, sites)
    v = world.vessel
    quarter = v.body.radius * math.pi / 2.0                        # a quarter of the way round
    throttle = 0.0
    for _ in range(int(12.0 / DT)):
        throttle = min(burn.throttle, throttle + 0.9 * rate * max(0.15, throttle) * DT)
        v.input_throttle = throttle
        world.step(DT)
        key = descent.key_now(o, world, sites)
        if key == burn.burn:
            continue
        assert key == descent.ENGINE_OFF
        if descent.ahead_m(world, site.angle) <= 0.0:
            break                                                  # a slow burn that passed the place
        past = descent.mark_past(world, site.angle)
        lead = descent.mark_past(world, site.angle, tuning.DESCENT_X_LEAD_S)
        assert past is not None and abs(past) < quarter, (round(throttle, 3), past)
        assert lead is not None and lead <= burn.aim_past_m
        assert throttle >= burn.throttle / 2.0, (round(throttle, 3), past, lead)
        break
    else:
        raise AssertionError("no X in the burn")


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


def weight_throttle(world) -> float:
    """The throttle at which the engine holds the rocket's weight."""
    v = world.vessel
    return v.mass * v.body.mu / (v.x * v.x + v.y * v.y) / v.max_thrust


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
    falling(world, low, o.max_speed * 0.1, throttle=1.0)          # the engine holds a slow fall: it would climb
    v = world.vessel
    assert -v.vertical_speed() < o.max_speed * tuning.DESCENT_FALL_LOW
    assert descent.key_now(o, world, sites) == descent.SLOWER


@pytest.mark.parametrize("story_id", ["io_eruption", "red_dust"])
def test_s_comes_before_a_hard_brake_stops_the_fall_above_the_ground(story_id):
    """At full power, falling at the touchdown speed well above the ground: it will stop and climb within
    the look-ahead, so S shows now, while it is still falling (DESCENT_LOOK_S)."""
    d, scene, world, o, sites = descent_at(story_id)
    falling(world, 15.0, o.max_speed, throttle=1.0)
    v = world.vessel
    assert -v.vertical_speed() > o.max_speed * tuning.DESCENT_FALL_LOW       # still falling, not slowly yet
    assert descent.key_now(o, world, sites) == descent.SLOWER


@pytest.mark.parametrize("story_id", ["io_eruption", "red_dust"])
def test_held_up_just_above_the_ground_the_plate_asks_for_s_or_x(story_id):
    """The 2026-12-04 review: hovering a metre or two up with the engine holding the lander, the plate said
    "Gently down" for a minute. Now S just above the ground, X within DESCENT_GROUND_M of it and touching, and
    the one key through a bounce (in contact or not)."""
    d, scene, world, o, sites = descent_at(story_id)
    falling(world, 2.0 * tuning.DESCENT_GROUND_M, 0.2, throttle=None)
    assert descent.key_now(o, world, sites) == descent.SLOWER
    falling(world, 0.5 * tuning.DESCENT_GROUND_M, 0.2, throttle=None)
    assert descent.key_now(o, world, sites) == descent.ENGINE_OFF
    v = world.vessel
    v.in_contact = True                                            # a bounce: touching, then not
    assert descent.key_now(o, world, sites) == descent.ENGINE_OFF
    v.in_contact = False
    assert descent.key_now(o, world, sites) == descent.ENGINE_OFF
    v.input_throttle = 0.0                                         # X pressed: nothing more to do
    v.in_contact = True
    assert descent.key_now(o, world, sites) is None
    assert so.step_callout(d)[1] == (None, text.CALLOUT_WAITS["land"])


def test_on_mars_the_w_comes_before_the_air_and_its_chute():
    """Red Dust's lander falls from the X into Mars's air (90 m) at about 14 m/s; from a closed throttle W
    takes seconds to bite, so the plate asks for it above the air (Descent.land_below_m, 120 m)."""
    d, scene, world, o, sites = descent_at("red_dust")
    burn = tuning.DESCENTS[o.quest]
    to_the_burn(world, o, sites)
    world.vessel.input_throttle = burn.throttle
    assert step_until(world, lambda: descent.key_now(o, world, sites) == descent.ENGINE_OFF, 20.0)
    world.vessel.input_throttle = 0.0
    world.deploy_parachutes()
    assert step_until(world, lambda: descent.key_now(o, world, sites) == descent.SOFTER, 20.0)
    assert world.vessel.altitude() > world.vessel.body.atmosphere_height + 10.0, world.vessel.altitude()
    assert world.chute_state() != "open"


def _knot_text(story_id: str, knot: str) -> str:
    """A knot's lines as the script writes them (key words and all)."""
    path = Path(stories.__file__).parent.parent / "scripts" / f"{story_id}.story"
    block = path.read_text(encoding="utf-8").split(f"=== {knot}\n", 1)[1]
    return block.split("-> END", 1)[0]


@pytest.mark.parametrize("story_id, quest, radio", [("io_eruption", "io_down", "radio_burn"),
                                                    ("red_dust", "down", "radio_chute_open")])
def test_a_bump_that_knocks_the_engine_off_names_the_key_its_plate_and_radio_ask_for(story_id, quest, radio):
    """Red Dust's card said "Start braking sooner: Z is full power" while its plate near the ground ("W  A touch
    more") and Juno ("W to brake on the engine") said W. The card names the plate's key there, as a key word, and
    fits three lines of the card at 1024x576."""
    import pygame
    from game.content.key_words import keyboard as said_on_keys
    from game.input.defaults import CAP_ACTIONS
    from game.ui import fonts, kit
    hint = text.QUEST_FAIL_HINTS[quest]["part_lost"]
    (action,) = CAP_ACTIONS["flight"][text.CALLOUTS[descent.SOFTER][0]]
    assert re.findall(r"\{key:(\w+)\}", hint) == [action]
    assert "{key:" + action + "}" in _knot_text(story_id, radio)
    pygame.init()
    kit.set_window((1024, 576))
    assert len(fonts.pixel_face(1).wrap(said_on_keys(hint), so.CARD_W - 2 * so.CARD_PAD_X)) <= 3


@pytest.mark.parametrize("react", [0.3, 0.5, 0.8, 1.0, 1.2])
def test_on_mars_juno_asks_for_the_chute_as_the_plate_does(react):
    """Juno's "Then C for the chute" played after Rhee's line in radio_deorbit: 2.5 s after the C plate, once C
    had been pressed, and on into the W plate. Now its own knot, played as the engine is cut after the burn, it
    comes with the C plate (within the radio's cut, RADIO_CUT_S, of the engine going off) and before the plate
    asks for W. The pilot presses C `react` seconds after its plate (entry 81's pilots: 0.3 to 1.0 s), with Rhee's
    "Keep burning" still on the strip at the cut, so Juno's line waits behind it (Radio.play). When it first shows,
    the chute is still packed and the plate still shows C; a pilot who pressed C while it waited never hears it
    (review of 2026-12-05, round 2: it was spoken all the same, after C, with no C on the plate). Pressed before
    the engine has gone off, the trigger itself leaves it out (Trigger.chute; the tests below)."""
    from test_story_director import fly
    d, scene, world, o, sites = descent_at("red_dust")
    burn = tuning.DESCENTS[o.quest]
    seen: dict[str, float] = {}
    shown: dict[str, str | None] = {}

    def pilot(scene, d):                                  # does what the plate says, at once (C: `react` on)
        now = world.time
        key = descent.key_now(o, world, sites)
        cap = text.CALLOUTS[key][0] if key is not None else None
        line = d.radio.line                               # as the last frame left it: Juno's line as it first shows
        if line is not None and "for the chute" in line.text and "juno" not in seen:
            seen["juno"] = now
            shown.update(chute=world.chute_state(), plate=cap)
        seen.setdefault(f"plate:{cap}", now)
        if cap == "Z" and "cut" not in seen:
            scene.throttle = burn.throttle
        elif cap == "X" and "cut" not in seen:
            scene.throttle = 0.0
            seen["cut"] = now
            shown["strip"] = line.text if line is not None else None
        elif cap == "C" and now >= seen["plate:C"] + react and "C" not in seen:
            world.deploy_parachutes()                     # C: armed, it opens itself in the air
            seen["C"] = now

    for _ in range(int(150.0 / 0.5)):
        fly(d, scene, 0.5, pilot)
        if "plate:W" in seen and ("juno" in seen or world.time > seen["cut"] + 4.0):
            break
    assert _knot_text("red_dust", "radio_deorbit").count(":") == 2          # Rhee alone (and his key word)
    assert shown["strip"] is not None and "Keep burning" in shown["strip"], shown   # a line on the strip at X
    heard = any("for the chute" in line.text for line in d.radio.heard)
    assert heard == ("juno" in seen), seen
    if heard:
        assert shown["chute"] == "packed" and shown["plate"] == "C", (shown, seen)   # the line and the plate agree
        assert seen["cut"] <= seen["juno"] <= seen["cut"] + sd.RADIO_CUT_S + 0.5, seen  # (the engine spools down)
        assert seen["plate:C"] <= seen["juno"] < seen["plate:W"], seen
    else:
        assert seen["C"] < seen["cut"] + sd.RADIO_CUT_S + 0.5, seen         # C pressed while the line waited
    if react >= 1.2:
        assert heard, seen                                # slower than the wait: heard, with the C plate


def test_the_radio_leaves_out_a_line_out_of_date_by_the_time_it_comes_up():
    """RadioLine.still (a Trigger.chute line: StoryEvent.chute): checked as the line would come up, after its
    wait behind the line on screen, and again if played at once; left out, the line it cut short gets its time
    back; once up, it stays its time."""
    radio = sd.Radio()
    packed = {"now": True}
    asks = sd.RadioLine("JUNO", "Juno", None, "Then C for the chute.", 3.0, still=lambda: packed["now"])
    radio.play([sd.RadioLine("RHEE", "Rhee", None, "Keep burning.", 4.0)])
    radio.update(1.0)
    radio.play([asks])
    assert radio.line.text == "Keep burning." and radio.left <= sd.RADIO_CUT_S
    packed["now"] = False                                 # C pressed while it waited
    radio.update(sd.RADIO_CUT_S + 0.01)
    assert radio.line.text == "Keep burning." and [line.text for line in radio.heard] == ["Keep burning."]
    radio.update(3.0 - sd.RADIO_CUT_S - 0.02)             # Rhee's line keeps its 4 s in all ...
    assert radio.line.text == "Keep burning."
    radio.update(0.02)
    assert radio.line is None                             # ... and Juno's is never heard
    radio.play([asks])                                    # played at once, out of date already: not heard either
    assert radio.line is None
    packed["now"] = True
    radio.play([asks, sd.RadioLine("RHEE", "Rhee", None, "Copy.", 2.0)])
    assert radio.line is asks
    packed["now"] = False                                 # on screen: it stays, and the next line follows it
    radio.update(3.01)
    assert radio.line.text == "Copy."
    assert asks == sd.RadioLine("JUNO", "Juno", None, "Then C for the chute.", 3.0)   # `still` is not compared


def test_on_mars_a_burn_cut_in_orbit_before_the_deorbit_leaves_junos_chute_line_for_the_real_cut():
    """A pilot who presses Z far too early and obeys the plate's own X ("not this way") cuts the engine in
    orbit, before the deorbit and Rhee's "Keep burning": Juno said "Then C for the chute" there (review, round
    1), and the real X after the burn then had no line. The line waits for a cut after the deorbit
    (Trigger.after_moment): none in orbit, and it comes with the C plate after the real burn (C pressed
    C_LATE_S after its plate: sooner, while the line waits behind Rhee's, and it is left out, as above)."""
    from test_story_director import fly
    d, scene, world, o, sites = descent_at("red_dust")
    burn = tuning.DESCENTS[o.quest]
    seen: dict[str, float] = {}

    def heard(words: str) -> bool:
        return any(words in line.text for line in d.radio.heard)

    def pilot(scene, d):
        now = world.time
        key = descent.key_now(o, world, sites)
        cap = text.CALLOUTS[key][0] if key is not None else None
        if "early" not in seen:                           # Z at once, far too early ...
            scene.throttle = burn.throttle
            seen["early"] = now
        elif "early_cut" not in seen:
            if cap == "X":                                # ... and X when the plate asks for it
                scene.throttle = 0.0
                seen["early_cut"] = now
        elif "burn" not in seen:
            if cap == "Z":                                # then the real burn, when the plate says
                scene.throttle = burn.throttle
                seen["burn"] = now
        elif "cut" not in seen:
            if cap == "X":
                scene.throttle = 0.0
                seen["cut"] = now
        elif cap == "C":
            seen.setdefault("plate:C", now)
            if now >= seen["plate:C"] + C_LATE_S:
                world.deploy_parachutes()
        if heard("for the chute"):
            seen.setdefault("juno", now)
        if heard("Keep burning"):
            seen.setdefault("rhee", now)

    for _ in range(int(150.0 / 0.5)):
        fly(d, scene, 0.5, pilot)
        if "juno" in seen and "plate:C" in seen:
            break
    assert seen["early"] < seen["early_cut"] < seen["burn"] < seen["rhee"] < seen["cut"], seen
    assert seen["burn"] - seen["early_cut"] > 5.0, seen                    # a while in orbit, cut, and silent
    assert seen["cut"] <= seen["juno"] <= seen["cut"] + sd.RADIO_CUT_S + 0.5, seen
    assert seen["plate:C"] <= seen["juno"] + 0.5, seen


@pytest.mark.parametrize("when", ["orbit", "at_once"])
def test_on_mars_a_chute_armed_before_the_cut_hears_no_then_c_for_the_chute(when):
    """A pilot who presses C in orbit (Round Before Tea teaches C on the way home) has the chute armed before the
    burn: the plate shows no C on the way down, and Juno said "Then C for the chute" all the same (review of
    2026-12-05). The line plays only while a chute is still packed (Trigger.chute): here none, and the rest of
    the way down is as before (Rhee's "Keep burning" after the burn, "Chute's out!" when it opens). The same for
    a pilot who presses C the frame its plate shows, before the engine has spooled down after X ("at_once"):
    armed as the engine goes off, the C plate gone, and no line asking for it."""
    from test_story_director import fly
    d, scene, world, o, sites = descent_at("red_dust")
    burn = tuning.DESCENTS[o.quest]
    seen: dict[str, float] = {}

    def heard(words: str) -> bool:
        return any(words in line.text for line in d.radio.heard)

    def pilot(scene, d):                                  # C in orbit, or the moment its plate shows; else the plate
        now = world.time
        if when == "orbit" and "armed" not in seen:
            world.deploy_parachutes()
            seen["armed"] = now
        key = descent.key_now(o, world, sites)
        cap = text.CALLOUTS[key][0] if key is not None else None
        seen.setdefault(f"plate:{cap}", now)
        if cap == "Z" and "cut" not in seen:
            scene.throttle = burn.throttle
        elif cap == "X" and "cut" not in seen:
            scene.throttle = 0.0
            seen["cut"] = now
        elif cap == "C" and "armed" not in seen:
            world.deploy_parachutes()
            seen["armed"] = now
            seen["thrust_at_c"] = world.vessel.thrust_now
        for words in ("for the chute", "Keep burning", "Chute's out"):
            if heard(words):
                seen.setdefault(words, now)

    for _ in range(int(150.0 / 0.5)):
        fly(d, scene, 0.5, pilot)
        if "Chute's out" in seen and "cut" in seen and world.time > seen["cut"] + 4.0:
            break
    assert world.chute_state() in ("armed", "open"), world.chute_state()
    assert seen["plate:Z"] < seen["Keep burning"] < seen["cut"] < seen["Chute's out"], seen
    if when == "orbit":
        assert seen["armed"] < seen["plate:Z"] and "plate:C" not in seen, seen      # the plate never asks for C ...
    else:
        assert seen["cut"] < seen["plate:C"] == seen["armed"] and seen["thrust_at_c"] > 0.0, seen  # (spooling down)
    assert "for the chute" not in seen, seen              # ... and nor does Juno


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
        for crewed, lifted in itertools.product((False, True), (False, True)):
            assert so.callout_for(o, world.vessel, crewed=crewed, lifted=lifted, world=world, sites=sites) == \
                so.callout_for(o, world.vessel, crewed=crewed, lifted=lifted, world=world)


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


# ============================================================================ a pilot who follows the plate
W_RATE, W_FLOOR = 0.9, 0.15         # W and S at the flight scene's rate (game/scenes/tuning.py THROTTLE_RATE, ..._FLOOR)


def plate_pilot(story_id: str, react: float, let_go: float, limit: float = 150.0) -> dict:
    """Fly a descent doing only what its plate says (story_overlay.step_callout): a key `react` seconds after
    it shows (Z, X and C pressed; W and S held), a held key let go of `let_go` seconds after its plate
    changes. What happened: landed, the land step ticked, metres past the place, the most it climbed after
    the first W, and the longest "Gently down" under 2 m with the throttle up and fuel left."""
    d = sd.StoryDirector(run_at(story_id, "down"))
    scene = FakeScene(d)
    world, v = scene.world, scene.world.vessel
    o = next(o for o in d.flight.objectives if o.kind == "land_near")
    site = d.story.sites[o.site]
    plate, plate_t, held, release_t, t = None, 0.0, None, None, 0.0
    lowest, climb, idle, idle_most = None, 0.0, 0.0, 0.0
    for _ in range(int(limit / DT)):
        shown = so.step_callout(d)
        cap = shown[1][0] if shown else None
        now = shown[1] if shown else None
        if now != plate:
            plate, plate_t = now, t
            if held is not None:
                release_t = t + let_go
        if cap == "W" or lowest is not None:
            lowest = v.altitude() if lowest is None else min(lowest, v.altitude())
            climb = max(climb, v.altitude() - lowest)
        idle = idle + DT if (shown and cap is None and v.altitude() < 2.0 and scene.throttle > 0.0
                             and v.fuel_fraction > steps.FUEL_EMPTY) else 0.0
        idle_most = max(idle_most, idle)
        if release_t is not None and t >= release_t:
            held, release_t = None, None
        if cap is not None and t - plate_t >= react:
            if cap in ("W", "S"):
                held, release_t = cap, None
            else:
                scene.throttle = {"Z": 1.0, "X": 0.0}.get(cap, scene.throttle)
                if cap == "C":
                    world.deploy_parachutes()
                plate_t = t
        step = W_RATE * max(W_FLOOR, scene.throttle) * DT
        if held == "W":
            scene.throttle = min(1.0, scene.throttle + step)
        elif held == "S":
            scene.throttle = max(0.0, scene.throttle - step)
        v.input_throttle = scene.throttle
        world.step(DT)
        d.update(DT, DT, world.drain_events())
        t += DT
        if d.fail_reason is not None or v.destroyed or v.landed:
            break
    return {"landed": v.landed and d.fail_reason is None, "ticked": "land" in d.tracker.done,
            "past": -descent.ahead_m(world, site.angle), "climb": climb, "idle": idle_most}


@pytest.mark.parametrize("story_id", ["io_eruption", "red_dust"])
@pytest.mark.parametrize("react, let_go", [(0.3, 0.1), (0.6, 0.3), (1.0, 0.3)])
def test_a_pilot_who_does_what_the_plate_says_lands(story_id, react, let_go):
    """The 2026-12-04 review: following the plate on Red Dust's descent mostly lost a part, the pilot
    climbing 5 to 16 m after a W and falling again, or hovering just above the ground for a minute under
    "Gently down". Quick, middling and slow pilots now land in the zone, gently, never climbing more than
    3 m after a W, never left hovering low without a key."""
    r = plate_pilot(story_id, react, let_go)
    assert r["landed"] and r["ticked"], r
    assert abs(r["past"]) < 100.0, r
    assert r["climb"] < 3.0, r
    assert r["idle"] < 2.0, r
