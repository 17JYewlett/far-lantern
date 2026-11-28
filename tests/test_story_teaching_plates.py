"""When a teaching step's key is due, what its call-out says until then, and the guards around a first flight.

game/content/story/steps.py (key_due, callout_now, wait_label, steering_lost,
adrift and the "cut", "warp" and "ease" kinds), the tracker's use of them
(quests.py: the "adrift" failure, a chute step ticked by state, helper lines
that count only while a key is due), story_overlay.callout_for with a world,
and the director's guards (no burn in faster time, HOLD under the canopy, a
hint card worded for the step in hand, a stale radio line replaced at once).
Headless: no window, no GL.
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest  # noqa: E402

from game import config  # noqa: E402
from game.content.story import steps, text, tuning  # noqa: E402
from game.content.story.quests import Flight, Objective, Quest, QuestTracker, Start, Trigger  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from game.scenes import story_overlay as so  # noqa: E402
from game.sim import World, generate_system, mission_designs  # noqa: E402
from game.sim.events import SimEvent  # noqa: E402
from test_story_director import FakeScene, fly, run_at  # noqa: E402

DT = config.PHYSICS_DT
FRAME = 1.0 / 60.0


def quest_of(*objectives: Objective, triggers=(), **flight) -> Quest:
    return Quest("test", Flight("sol", Start("pad", "earth"), "day", "first_flight",
                                tuple(objectives), tuple(triggers), **flight))


def obj(id_: str, kind: str, **kw) -> Objective:
    return Objective("test", id_, kind, "earth", **kw)


def kinds(out) -> list[str]:
    return [e.knot if e.kind == "radio" else e.kind for e in out]


def teaspoon() -> World:
    return World(generate_system(), mission_designs()["first_flight"])


def in_orbit(altitude: float = 280.0) -> World:
    world = teaspoon()
    world.place_in_orbit("earth", altitude)
    world.drain_events()
    return world


def falling(altitude: float, speed: float = 7.0) -> World:
    """The Teaspoon in the air above the pad, falling straight down at `speed`."""
    world = teaspoon()
    world.place_in_orbit("earth", altitude)
    v = world.vessel
    up = v.up_angle()
    v.vx, v.vy = -math.cos(up) * speed, -math.sin(up) * speed
    v.angle = up
    world.invalidate_prediction()
    world.drain_events()
    return world


def climbing(world: World, seconds: float, until=None) -> None:
    for _ in range(int(round(seconds / DT))):
        world.simulate(DT)
        if until is not None and until():
            return


def launched() -> World:
    """The Teaspoon off the pad at full power, leaned over a little (as the tutorial's climb)."""
    world = teaspoon()
    world.place_on_pad()
    v = world.vessel
    v.input_throttle = 1.0
    climbing(world, 1.0)
    v.input_steer = 1.0
    climbing(world, 0.8)
    v.input_steer = 0.0
    world.drain_events()
    return world


# ============================================================================ when a key is due
def test_the_x_waits_for_the_high_point_and_its_plate_says_so():
    world = launched()
    o = obj("off", "engine_off", callout="engine_off")
    assert not steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M)
    assert not steps.key_due(o, world) and steps.callout_now(o, world) is None
    high = world.system.home.atmosphere_height + tuning.HIGH_POINT_CLEAR_M
    assert so.callout_for(o, world.vessel, crewed=False, lifted=True, world=world) == (None, f"Wait for HIGH {high:.0f}")
    climbing(world, 20.0, until=lambda: steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M))
    assert steps.key_due(o, world)
    assert so.callout_for(o, world.vessel, crewed=False, lifted=True, world=world) == text.CALLOUTS["engine_off"]


def test_the_z_at_the_top_shows_its_key_only_near_the_top():
    world = launched()
    climbing(world, 20.0, until=lambda: steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M))
    world.vessel.input_throttle = 0.0                     # coasting up
    o = obj("orbit", "reach_orbit", callout="full")
    assert steps.to_top(world) > tuning.TOP_KEY_S + 1.0
    assert steps.callout_now(o, world) is None
    assert so.callout_for(o, world.vessel, crewed=False, lifted=True, world=world) == (None, "Coast to the top")
    climbing(world, 30.0, until=lambda: steps.key_due(o, world))
    assert steps.to_top(world) <= tuning.TOP_KEY_S
    assert so.callout_for(o, world.vessel, crewed=False, lifted=True, world=world) == text.CALLOUTS["full"]
    climbing(world, tuning.TOP_KEY_S + 1.0)
    assert world.vessel.vertical_speed() < 0.0 and steps.key_due(o, world)       # past the top: still Z, now


def test_steering_shows_t_until_the_mode_is_set_then_waits_for_the_nose():
    world = in_orbit()
    v = world.vessel
    v.angle = v.up_angle()
    o = obj("retro", "steering", sas="retrograde", callout="retrograde")
    assert steps.callout_now(o, world) == "retrograde"
    v.sas_mode = "prograde"                               # one press: not there yet, T again
    assert steps.callout_now(o, world) == "retrograde"
    v.sas_mode = "retrograde"
    assert steps.callout_now(o, world) is None
    assert so.callout_for(o, v, crewed=False, lifted=False, world=world) == (None, "Nose coming round")


def test_the_chute_plate_waits_once_armed_and_a_chute_open_early_still_ticks():
    world = in_orbit()
    o = obj("chute", "chute_open", callout="chute")
    assert steps.callout_now(o, world) == "chute"
    assert world.deploy_parachutes() == "armed"           # above the air: armed, it opens by itself
    assert steps.callout_now(o, world) is None and not steps.key_due(o, world)
    assert so.callout_for(o, world.vessel, crewed=False, lifted=False, world=world) == (None, "Opens in the air")

    world = falling(100.0)
    tracker = QuestTracker(quest_of(obj("off", "cut"), obj("chute", "chute_open"), obj("later", "map")))
    world.vessel.input_throttle = 1.0                     # still burning: the X step is in hand
    assert world.deploy_parachutes() == "open"
    tracker.observe(world.drain_events(), world)          # the chute_open event comes while X is in hand
    assert tracker.done == []
    world.vessel.input_throttle = 0.0
    climbing(world, 0.5)
    tracker.observe(world.drain_events(), world)
    tracker.observe([], world)
    assert tracker.done == ["off", "chute"]               # by state: the canopy is open


def test_the_ease_step_wants_w_low_under_the_canopy():
    world = falling(80.0)
    v = world.vessel
    assert world.deploy_parachutes() == "open"
    o = obj("ease", "ease", callout="ease")
    assert not steps.key_due(o, world)
    assert so.callout_for(o, v, crewed=False, lifted=False, world=world) == (None, f"Wait for {tuning.EASE_ALT_M:.0f} m")
    v.input_throttle = 0.5
    assert not steps.done(o, world, lifted=True, map_view=None)      # throttle up too high: it waits for 40 m
    world = falling(tuning.EASE_ALT_M - 5.0)
    v = world.vessel
    world.deploy_parachutes()
    assert steps.key_due(o, world) and steps.callout_now(o, world) == "ease"
    v.input_throttle = tuning.EASE_THROTTLE - 0.05
    assert not steps.done(o, world, lifted=True, map_view=None)
    v.input_throttle = tuning.EASE_THROTTLE
    assert steps.done(o, world, lifted=True, map_view=None)
    assert not steps.done(o, falling(tuning.EASE_ALT_M - 5.0), lifted=True, map_view=None)    # no canopy: no


def test_a_landing_steps_own_call_out_is_s_when_climbing_and_w_when_too_fast():
    o = obj("land", "land_anywhere", max_speed=6.0, callout=steps.LANDING_CALLOUT)
    world = falling(30.0, speed=4.0)
    v = world.vessel
    assert steps.callout_now(o, world) is None
    assert so.callout_for(o, v, crewed=False, lifted=True, world=world) == (None, "Gently down")
    world = falling(30.0, speed=8.0)
    assert steps.callout_now(o, world) == "softer"
    world.vessel.set_fuel_fraction(0.0)
    assert steps.callout_now(o, world) is None            # nothing in the tank: no W to ask for
    world = falling(30.0, speed=-2.0)                     # going up ...
    assert steps.callout_now(o, world) is None            # ... on no engine (a bounce): nothing to press
    world.vessel.input_throttle = 0.6
    assert steps.callout_now(o, world) == "slower"
    world = falling(30.0, speed=4.0)                      # still coming down, but past a hover's throttle
    world.vessel.input_throttle = tuning.EASE_MAX_THROTTLE + 0.05
    assert steps.callout_now(o, world) == "slower"
    world.vessel.input_throttle = tuning.EASE_THROTTLE + 0.1     # the touch: left to settle
    assert steps.callout_now(o, world) is None


def test_a_hard_landing_before_its_turn_is_too_fast_when_the_flight_fails_on_it():
    def landing(fail_on):
        q = quest_of(obj("ease", "map"), obj("land", "land_anywhere", max_speed=6.0), fail_on=fail_on)
        tracker = QuestTracker(q)
        tracker.observe([SimEvent("touchdown", 3.0, {"body": "earth", "speed": 7.5}),
                         SimEvent("landed", 4.0, {"body": "earth", "angle": 0.0})], teaspoon())
        return tracker.failed_reason
    assert landing(("too_fast", "landed_early")) == "too_fast"
    assert landing(("landed_early",)) == "landed_early"            # as before, where too_fast is not a failure


def test_cut_ticks_with_the_engine_off_wherever_the_high_point_is():
    world = falling(100.0)
    o = obj("off", "cut")
    world.vessel.input_throttle = 1.0
    world.simulate(DT * 5)
    assert not steps.done(o, world, lifted=False, map_view=None)
    world.vessel.input_throttle = 0.0
    world.simulate(DT * 20)
    assert steps.done(o, world, lifted=False, map_view=None)
    assert not steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M)      # where "engine_off" would wait


def test_faster_time_ticks_at_the_top_even_if_time_was_never_sped_up():
    world = launched()
    climbing(world, 20.0, until=lambda: steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M))
    world.vessel.input_throttle = 0.0
    o = obj("warp", "warp")
    assert world.warp_index == 0 and not steps.done(o, world, lifted=True, map_view=None)
    climbing(world, 30.0, until=lambda: steps.done(o, world, lifted=True, map_view=None))
    assert steps.to_top(world) <= tuning.TOP_KEY_S


def test_a_steering_step_changed_again_before_its_burn_shows_again():
    world = in_orbit()
    v = world.vessel
    retro = obj("retro", "steering", sas="retrograde")
    burn = obj("burn", "deorbit")
    off = obj("off", "cut")
    objectives = [retro, burn, off]
    v.sas_mode = "retrograde"
    assert steps.steering_lost(objectives, burn, v) is None
    v.sas_mode = "up"                                     # T once too often
    assert steps.steering_lost(objectives, burn, v) is retro
    assert steps.steering_lost(objectives, off, v) is None       # its burn is done: the mode is the pilot's
    assert steps.steering_lost(objectives, retro, v) is None


# ============================================================================ adrift
def test_adrift_is_leaving_the_world_or_round_it_with_an_empty_tank():
    world = in_orbit()
    assert not steps.adrift(world)
    world.vessel.set_fuel_fraction(0.0)
    assert steps.adrift(world)
    world = in_orbit()
    v = world.vessel
    v.vx *= 1.6
    v.vy *= 1.6
    world.invalidate_prediction()
    assert world.situation() == "escaping" and steps.adrift(world)
    assert not steps.adrift(falling(60.0))


def test_a_flight_fails_adrift_only_when_it_says_so():
    def escaping() -> World:
        world = in_orbit()
        world.vessel.vx *= 1.6
        world.vessel.vy *= 1.6
        world.invalidate_prediction()
        return world
    tracker = QuestTracker(quest_of(obj("orbit", "map"), fail_on=("crashed", "adrift")))
    out = tracker.observe([], escaping())
    assert kinds(out) == ["quest_failed"] and tracker.failed_reason == "adrift"
    tracker = QuestTracker(quest_of(obj("orbit", "map")))                    # an old flight: no such failure
    assert tracker.observe([], escaping()) == []
    tracker = QuestTracker(quest_of(obj("orbit", "reach_orbit"), fail_on=("adrift",)))
    world = in_orbit()
    world.vessel.set_fuel_fraction(0.0)
    assert kinds(tracker.observe([], world)) == ["objective_done", "quest_done"]    # round: done, not adrift


# ============================================================================ helper lines
def test_a_helper_line_counts_only_while_the_key_is_due():
    world = in_orbit()
    v = world.vessel
    v.angle = v.up_angle()
    q = quest_of(obj("retro", "steering", sas="retrograde"), obj("later", "map"),
                 triggers=(Trigger("stalled:retro", "radio_retro_help", delay=3.0),))
    tracker = QuestTracker(q)
    v.sas_mode = "retrograde"                             # pressed at once: the nose is coming round
    heard = []
    for _ in range(int(round(2.0 / FRAME))):
        v.angle = v.up_angle()                            # held off the path: it never comes round
        heard += kinds(tracker.observe([], world, real_dt=FRAME))
    for _ in range(int(round(10.0 / FRAME))):
        v.angle = v.up_angle()
        heard += kinds(tracker.observe([], world, real_dt=FRAME))
    assert heard == []                                    # the key was pressed: no nagging
    v.sas_mode = "up"                                     # now the key is due again ...
    for _ in range(int(round(3.1 / FRAME))):
        heard += kinds(tracker.observe([], world, real_dt=FRAME))
    assert heard == ["radio_retro_help"]                  # ... and three seconds of it bring the line


def test_the_chute_helper_never_nags_once_c_is_pressed():
    world = in_orbit()
    q = quest_of(obj("chute", "chute_open"), triggers=(Trigger("stalled:chute", "radio_chute_help", delay=2.0),))
    tracker = QuestTracker(q)
    world.deploy_parachutes()
    heard = [k for _ in range(int(round(6.0 / FRAME))) for k in kinds(tracker.observe([], world, real_dt=FRAME))]
    assert heard == []


# ============================================================================ the director's guards
def test_no_burn_is_flown_in_faster_time_on_the_tutorials_climb():
    run = run_at("round_before_tea", "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    world = scene.world
    world.place_in_orbit("earth", 260.0)
    world.set_warp(1)
    fly(d, scene, 0.2)
    assert world.warp_index == 1
    scene.throttle = 1.0                                  # Z, too early
    fly(d, scene, 0.2)
    assert world.warp_index == 0


def test_the_canopy_opening_puts_the_steering_help_on_hold_on_the_way_home():
    run = run_at("round_before_tea", "home")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    world = scene.world
    world.vessel.sas_mode = "retrograde"
    d.update(FRAME, FRAME, [SimEvent("chute_open", world.time, {"body": "earth"})])
    assert world.vessel.sas_mode == sd.GROUND_STEERING
    run = run_at("red_dust", "down")                      # other stories: as before
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    scene.world.vessel.sas_mode = "retrograde"
    d.update(FRAME, FRAME, [SimEvent("chute_open", scene.world.time, {"body": "mars"})])
    assert scene.world.vessel.sas_mode == "retrograde"


@pytest.mark.parametrize("step, reason, key", [("off", "off_target", "off_target:off"),
                                                ("orbit", "off_target", "off_target"),
                                                ("lean", "adrift", "adrift:lean")])
def test_the_hint_card_is_worded_for_the_step_in_hand(step, reason, key):
    from game.content.story.quests import StoryEvent
    run = run_at("round_before_tea", "up")
    d = sd.StoryDirector(run)
    FakeScene(d)
    ids = [o.id for o in d.flight.objectives]
    d.tracker.done = ids[:ids.index(step)]
    d._on_story_event(StoryEvent("quest_failed", 0.0, reason=reason))
    assert d.fail_hint == text.QUEST_FAIL_HINTS["first_up"][key]


def test_a_ticked_steps_radio_line_gives_way_at_once():
    run = run_at("round_before_tea", "up")
    d = sd.StoryDirector(run)
    FakeScene(d)
    d.radio.play([sd.RadioLine("TALLOW", "Tallow", None, "Up she goes.", 3.0)])
    from game.content.story.quests import StoryEvent
    d._on_story_event(StoryEvent("objective_done", 0.0, objective="lean"))
    d._on_story_event(StoryEvent("radio", 0.0, knot="radio_leaning"))
    assert "HIGH passes 240" in d.radio.line.text              # not left on the old line for RADIO_CUT_S
    d.radio.play([sd.RadioLine("GAUGE", "Gauge", None, "Another.", 3.0)])
    assert "HIGH passes 240" in d.radio.line.text and d.radio.left <= sd.RADIO_CUT_S   # otherwise: cut short


def test_the_quest_check_knows_waiting_plates_and_the_landing_call_out():
    q = quest_of(obj("land", "land_anywhere", callout=steps.LANDING_CALLOUT),
                 obj("chute", "chute_open", callout="chute"))
    assert steps.check_quest(q) == []
    q = quest_of(obj("go", "map", callout=steps.LANDING_CALLOUT), obj("lean", "reach_orbit", callout="lean"))
    problems = steps.check_quest(q)
    assert any("landing step's" in p for p in problems) and any("CALLOUT_WAITS" in p for p in problems)


# ============================================================================ where a plate goes
def test_call_outs_keep_clear_of_the_huds_pieces_on_the_edges():
    from types import SimpleNamespace

    import pygame
    from game.ui import kit
    pygame.init()
    kit.set_window((1024, 576))
    pen = kit.Pen(pygame.Surface((1024, 576)))
    k = pen.k
    decal = pygame.Rect(pen.w - 150, 40, 146, 30)               # HIGH/LOW, on the right edge
    toast = pygame.Rect(pen.w // 2 - 40, 40, 80, 14)            # a toast, in the middle: it steps aside instead
    mine = pygame.Rect(8, 46, 100, 60)                          # what the overlay reserved last frame
    ov = so.Overlay(SimpleNamespace())
    ov._reserved = [mine]
    hud = SimpleNamespace(occupied=lambda: [kit.rect_to_screen(r, k) for r in (decal, toast, mine)])
    assert ov._hud_pieces(pen, hud) == [decal]
    ov._avoid, ov._taken, ov._lines = [decal], [], []
    size = (110, 17)
    target = (decal.left - 20, decal.bottom + 50)               # the first spot, up and to the right, is on it
    x, y = ov._near(pen, target, size)
    assert not pygame.Rect(x, y, *size).colliderect(decal)
    radio = pygame.Rect(8, target[1] - 70, 300, 14)             # a leader across the radio strip is the last resort
    ov._taken, ov._lines = [radio], [radio]
    x, y = ov._near(pen, target, size, leader=True)
    cx, cy = so.callouts.circle_centre(x, y)
    assert not radio.clipline(int(cx), int(cy), *target)


def test_mars_base_landing_guide_draws_purple_beacon_brackets_and_distance():
    """Red Dust's descent draws the purple approach guide, base beacon, brackets and live distance on the grid."""
    import numpy as np
    import pygame
    from game import theme
    from game.scenes.flight_camera import FlightCamera
    from game.ui import kit

    pygame.init()
    size = (1600, 900)
    kit.set_window(size)
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    scene.cam = FlightCamera(size)
    scene.cam.update(0.0, scene.world)
    scene.cam.snap()
    ui = pygame.Surface(size, pygame.SRCALPHA)
    so.Overlay(d).draw(ui)

    alpha = pygame.surfarray.array_alpha(ui)
    assert set(np.unique(alpha)) <= {0, 255}                      # crisp pixel grid, no antialiasing
    rgb = pygame.surfarray.array3d(ui)
    purple = np.array(theme.ACTIVE.guide_line[:3])
    assert int((rgb == purple).all(-1).sum()) > 40                # purple guide arc + beacon drawn

    # Deorbit onto an impact trajectory: touchdown mark appears too, and nothing enters the bottom strip
    v = scene.world.vessel
    v.vx, v.vy = 0.0, 0.0
    scene.world.invalidate_prediction()
    ui2 = pygame.Surface(size, pygame.SRCALPHA)
    ov = so.Overlay(d)
    ov.draw(ui2)
    assert "km" in ov._site_distance_label("base", "The base") or "m" in ov._site_distance_label("base", "The base")
    k = kit.k_for(size)
    strip_top_px = (size[1] // k - so.GUIDE_STRIP_CLEAR) * k
    guide_below = (pygame.surfarray.array3d(ui2)[:, strip_top_px:] == purple).all(-1)
    assert not guide_below.any()
