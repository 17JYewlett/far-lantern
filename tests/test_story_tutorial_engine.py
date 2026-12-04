"""The story engine taught to teach, headless: the teaching steps (steps.py), the "stalled" moment, a step's
own key call-out, the map view the director passes in, and a flight clock that warp does not spend.

The old stories must look and play exactly as before: their objectives name no call-out, and the call-out
chosen by kind is checked against a copy of the rule as it was.
"""
from __future__ import annotations

import dataclasses
import math
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # never a window from a test

import pygame
import pytest

from game import config
from game.content import strings
from game.content.story import flow as engine
from game.content.story import quests, steps, stories, text, tuning
from game.content.story.quests import Flight, Objective, Quest, QuestTracker, Start, StoryEvent, Trigger
from game.saves import SaveStore
from game.scenes import flight_controls as keys
from game.scenes import story_director as sd
from game.scenes import story_overlay as so
from game.scenes import tuning as scene_tuning
from game.scenes.session import Session
from game.scenes.story_flow import StoryFlow
from game.sim import World, generate_system, starter_designs
from game.sim.events import SimEvent
from game.sim.vessel import SAS_MODES
from game.ui import style

DT = config.PHYSICS_DT
FRAME = 1.0 / 60.0
OLD_STORIES = ("frost_morning", "red_dust")
TAUGHT_QUESTS = frozenset({"cold_soak"})   # Frost Morning's joint test is taught step by step too (Stage 4)
KEYED_STEPS = {("up", "lift"): "full"}     # Red Dust's climb lifts off on its own plate, "Z  Full power"


def quest_of(*objectives: Objective, triggers=(), **flight) -> Quest:
    return Quest("test", Flight("sol", Start("pad", "earth"), "day", "long_lantern",
                                tuple(objectives), tuple(triggers), **flight))


def obj(id_: str, kind: str, body: str = "earth", **kw) -> Objective:
    return Objective("test", id_, kind, body, **kw)


def kinds(out: list[StoryEvent]) -> list[str]:
    return [e.knot if e.kind == "radio" else e.kind for e in out]


def ev(kind: str, t: float = 0.0, **data) -> SimEvent:
    return SimEvent(kind, t, data)


def world_of(name: str = "Starter") -> World:
    return World(generate_system(), starter_designs()[name])


def in_orbit(name: str = "Starter") -> World:
    world = world_of(name)
    world.place_in_orbit("earth", world.system.home.low_orbit_altitude)
    world.drain_events()
    return world


def climb(world: World, tracker: QuestTracker, seconds: float, until=None, **observe) -> list[StoryEvent]:
    """Step the real sim and feed the tracker every step, like the director does."""
    out: list[StoryEvent] = []
    for _ in range(int(round(seconds / DT))):
        world.simulate(DT)
        out += tracker.observe(world.drain_events(), world, **observe)
        if until is not None and until():
            break
    return out


def t_press(mode: str) -> str:
    """What one press of T does to the steering help (flight_controls.FlightControls.key_down)."""
    modes = scene_tuning.SAS_CYCLE
    return modes[(modes.index(mode) + 1) % len(modes)] if mode in modes else modes[0]


# ============================================================================ the teaching steps
def test_the_new_kinds_are_objective_kinds_and_the_docstrings_list_them():
    for kind in ("liftoff",) + steps.STATE_KINDS:
        assert kind in quests.OBJECTIVE_KINDS
    for kind in quests.OBJECTIVE_KINDS:
        assert f'"{kind}"' in quests.__doc__, kind
    for kind in steps.STATE_KINDS:
        assert f'"{kind}"' in steps.__doc__, kind
    assert '"stalled:<id>"' in quests.__doc__ and "liftoff" in quests.EVENT_OBJECTIVES


def test_liftoff_ticks_on_the_real_liftoff():
    world = world_of()
    tracker = QuestTracker(quest_of(obj("go", "liftoff")))
    assert tracker.observe([], world) == []
    world.vessel.input_throttle = 1.0
    out = climb(world, tracker, 3.0, until=lambda: tracker.finished)
    assert kinds(out) == ["objective_done", "quest_done"] and tracker.done == ["go"]
    assert not world.vessel.landed


def test_lean_counts_only_after_liftoff_and_past_the_angle():
    world = world_of()
    v = world.vessel
    tracker = QuestTracker(quest_of(obj("lean", "lean"), obj("later", "map")))
    v.angle = v.up_angle() + math.radians(30.0)          # tipped on the pad: not leaning over in flight
    assert tracker.observe([], world) == []
    v.angle = v.up_angle()
    v.input_throttle = 1.0
    climb(world, tracker, 2.0, until=lambda: not v.landed and tracker._liftoff is not None)
    assert tracker.done == [] and not v.landed
    v.input_steer = 1.0                                   # hold A
    climb(world, tracker, 4.0, until=lambda: bool(tracker.done))
    assert tracker.done == ["lean"]
    assert v.tilt() >= math.radians(tuning.LEAN_DEG)
    assert math.degrees(v.tilt()) < tuning.LEAN_DEG + 5.0   # ticked as it got there, not long after


def test_a_lean_step_can_ask_for_its_own_angle():
    world = in_orbit()
    v = world.vessel
    tracker = QuestTracker(quest_of(obj("lean", "lean", angle=25.0), obj("later", "map")))
    v.angle = v.up_angle() + math.radians(20.0)
    assert tracker.observe([ev("liftoff", world.time, body="earth")], world) == []
    assert tracker.observe([], world) == [] and steps.lean_deg(tracker.flight.objectives[0]) == 25.0
    v.angle = v.up_angle() - math.radians(26.0)           # either way round
    assert kinds(tracker.observe([], world)) == ["objective_done"]


def test_steering_ticks_once_t_reaches_the_mode_and_the_nose_has_come_round():
    for wanted, presses in (("prograde", 1), ("retrograde", 2)):
        world = in_orbit()
        v = world.vessel
        v.angle = v.up_angle()                            # nose up, as after a climb (orbit placing points it prograde)
        assert v.sas_mode == "hold"                       # where a flight's steering help starts
        tracker = QuestTracker(quest_of(obj("help", "steering", sas=wanted), obj("later", "map")))
        assert tracker.observe([], world) == []
        for i in range(presses):
            assert tracker.done == []
            v.sas_mode = t_press(v.sas_mode)
            tracker.observe([], world)
        assert v.sas_mode == wanted and steps.nose_off_path(v, wanted) > tuning.STEER_ALIGN_DEG
        assert tracker.done == []                         # the mode is set, but the nose still points up
        assert not steps.key_due(tracker.flight.objectives[0], world)       # nothing to press: it is turning
        climb(world, tracker, 20.0, until=lambda: bool(tracker.done))
        assert tracker.done == ["help"], (wanted, v.sas_mode)
        assert steps.nose_off_path(v, wanted) <= tuning.STEER_ALIGN_DEG


def test_a_steering_mode_that_holds_or_points_up_ticks_on_the_mode_alone():
    world = in_orbit()
    v = world.vessel
    for mode in ("up", "hold"):
        tracker = QuestTracker(quest_of(obj("help", "steering", sas=mode), obj("later", "map")))
        v.sas_mode = mode
        assert kinds(tracker.observe([], world)) == ["objective_done"]


def test_engine_off_waits_for_the_high_point_above_the_air():
    early = world_of()
    tracker = QuestTracker(quest_of(obj("off", "engine_off"), obj("later", "map")))
    early.vessel.input_throttle = 1.0
    climb(early, tracker, 20.0, until=lambda: steps.high_point_clear(early))
    assert not early.vessel.landed and not steps.high_point_clear(early, tuning.HIGH_POINT_CLEAR_M)
    early.vessel.input_throttle = 0.0                    # cut just above the air: no room to close the orbit
    climb(early, tracker, 1.0)
    assert tracker.done == [] and not steps.high_point_clear(early, tuning.HIGH_POINT_CLEAR_M)

    world = world_of()
    v = world.vessel
    tracker = QuestTracker(quest_of(obj("off", "engine_off"), obj("later", "map")))
    v.input_throttle = 1.0
    climb(world, tracker, 20.0, until=lambda: steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M))
    assert steps.high_point_clear(world, tuning.HIGH_POINT_CLEAR_M) and v.thrust_now > 0.0
    climb(world, tracker, 0.2)
    assert tracker.done == []                             # high enough, but the engine is still burning
    v.input_throttle = 0.0                                # X
    climb(world, tracker, 1.0, until=lambda: bool(tracker.done))
    assert tracker.done == ["off"]


def test_warp_ticks_when_time_is_sped_up():
    world = in_orbit()
    tracker = QuestTracker(quest_of(obj("fast", "warp"), obj("later", "map")))
    assert tracker.observe([], world) == []
    assert world.set_warp(1)[0]                           # "." once
    assert kinds(tracker.observe([], world)) == ["objective_done"]


def test_the_map_step_needs_the_view_the_director_passes():
    world = in_orbit()
    tracker = QuestTracker(quest_of(obj("map", "map")))
    assert tracker.observe([], world) == []               # no view given: it waits
    assert tracker.observe([], world, map_view=False) == []
    assert kinds(tracker.observe([], world, map_view=True)) == ["objective_done", "quest_done"]


def test_the_deorbit_step_ticks_when_the_low_point_dips_into_the_air():
    world = in_orbit()
    tracker = QuestTracker(quest_of(obj("burn", "deorbit"), obj("later", "map")))
    assert tracker.observe([], world) == []
    v = world.vessel
    v.vx *= 0.8
    v.vy *= 0.8
    world.invalidate_prediction()
    assert kinds(tracker.observe([], world)) == ["objective_done"]
    landed = world_of()                                   # standing on the pad the low point is underground
    assert steps.low_point_dips(landed)
    assert QuestTracker(quest_of(obj("burn", "deorbit"))).observe([], landed) == []


def test_teaching_steps_wait_their_turn_and_tick_one_a_frame():
    world = in_orbit()
    v = world.vessel
    tracker = QuestTracker(quest_of(obj("map", "map"), obj("help", "steering", sas="retrograde"),
                                    obj("fast", "warp")))
    v.sas_mode = "retrograde"
    v.angle = math.atan2(-v.vy, -v.vx)                       # and the nose already round to it
    world.set_warp(1)
    assert tracker.observe([], world, map_view=False) == []     # the later steps are done, but not in hand
    assert tracker.observe([], world, map_view=True) and tracker.done == ["map"]
    tracker.observe([], world, map_view=True)
    assert tracker.done == ["map", "help"]
    out = tracker.observe([], world, map_view=True)
    assert tracker.done == ["map", "help", "fast"] and kinds(out)[-1] == "quest_done"


def test_a_teaching_step_on_another_world_does_not_tick():
    world = in_orbit()
    tracker = QuestTracker(quest_of(obj("map", "map", body="moon")))
    assert tracker.observe([], world, map_view=True) == []


# ============================================================================ the stalled moment
def test_stalled_plays_once_after_a_step_has_been_in_hand_for_its_delay():
    world = in_orbit()
    q = quest_of(obj("map", "map"), triggers=(Trigger("stalled:map", "radio_map_help", delay=12.0),))
    tracker = QuestTracker(q)
    heard = []
    for _ in range(int(round(11.9 / FRAME))):
        heard += kinds(tracker.observe([], world, real_dt=FRAME))
    assert heard == []
    for _ in range(int(round(0.2 / FRAME))):
        heard += kinds(tracker.observe([], world, real_dt=FRAME))
    assert heard == ["radio_map_help"]
    for _ in range(int(round(30.0 / FRAME))):
        heard += kinds(tracker.observe([], world, real_dt=FRAME))
    assert heard == ["radio_map_help"]                    # once per attempt


def test_stalled_counts_from_when_the_step_came_into_hand():
    world = in_orbit()
    q = quest_of(obj("map", "map"), obj("fast", "warp"),
                 triggers=(Trigger("stalled:fast", "radio_warp_help", delay=5.0),))
    tracker = QuestTracker(q)
    for _ in range(10):
        assert tracker.observe([], world, real_dt=1.0) == []      # ten seconds on step 1: step 2 waits
    tracker.observe([], world, map_view=True, real_dt=1.0)
    assert tracker.done == ["map"]
    for _ in range(4):
        assert tracker.observe([], world, real_dt=1.0) == []
    assert kinds(tracker.observe([], world, real_dt=1.0)) == ["radio_warp_help"]


def test_stalled_with_once_false_nudges_again_every_delay():
    world = in_orbit()
    q = quest_of(obj("map", "map"), triggers=(Trigger("stalled:map", "radio_map_help", delay=4.0, once=False),))
    tracker = QuestTracker(q)
    heard = [k for _ in range(14) for k in kinds(tracker.observe([], world, real_dt=1.0))]
    assert heard == ["radio_map_help"] * 3                # at 4, 8 and 12 seconds


def test_stalled_never_for_a_done_step_and_respects_unless():
    world = in_orbit()
    q = quest_of(obj("map", "map"), obj("fast", "warp"),
                 triggers=(Trigger("stalled:map", "radio_map_help", delay=3.0),
                           Trigger("stalled:fast", "radio_warp_help", delay=3.0, unless="map")))
    tracker = QuestTracker(q)
    tracker.observe([], world, map_view=True, real_dt=1.0)
    heard = [k for _ in range(10) for k in kinds(tracker.observe([], world, real_dt=1.0))]
    assert heard == []


def test_stalled_counts_real_seconds_not_warped_ones():
    q = quest_of(obj("map", "map"), triggers=(Trigger("stalled:map", "radio_map_help", delay=12.0),))
    world = in_orbit()
    warped = QuestTracker(q)
    for _ in range(120):                                  # two real seconds at 1000x
        world.time += 1000.0 * FRAME
        assert warped.observe([], world, real_dt=FRAME) == []
    world = in_orbit()
    sim = QuestTracker(q)                                 # no real seconds given: sim seconds count
    heard = []
    for _ in range(120):
        world.time += 1000.0 * FRAME
        heard += kinds(sim.observe([], world))
    assert heard == ["radio_map_help"]


def test_existing_flights_never_wait_on_a_stall():
    for sid in OLD_STORIES:
        for q in stories.get(sid).quests.values():
            if q.id not in TAUGHT_QUESTS:
                assert not any(t.on.startswith("stalled:") for t in q.flight.triggers), q.id


# ============================================================================ call-outs
def _vessel(landed=False, fuel=0.6, altitude=300.0, vertical=-2.0):
    return SimpleNamespace(landed=landed, fuel_fraction=fuel, altitude=lambda: altitude,
                           vertical_speed=lambda: vertical)


def _old_choice(o, v, *, crewed: bool, lifted: bool):
    """The call-out rule as it was before steps could name their own (story_overlay.Overlay._callouts)."""
    hint = None
    if o.kind == "escape_fired":
        hint = strings.HINT_ESCAPE
    elif o.kind == "chute_open" and not v.landed and lifted:
        hint = strings.HINT_CHUTE
    elif not crewed and not v.landed and v.fuel_fraction > so.FUEL_EMPTY:
        if o.kind in ("land_near", "land_anywhere"):
            late = v.altitude() < so.BRAKE_HINT_ALT_M and v.vertical_speed() < -so.BRAKE_HINT_FALL
            hint = so._hint(so.KEY_FULL if late else so.KEY_THROTTLE)
        elif o.kind == "reach_orbit":
            hint = so._hint(so.KEY_STEER)
    return hint


VESSELS = [_vessel(), _vessel(landed=True), _vessel(fuel=0.0), _vessel(altitude=50.0, vertical=-20.0),
           _vessel(altitude=50.0, vertical=-2.0), _vessel(altitude=500.0, vertical=-20.0)]


@pytest.mark.parametrize("story_id", OLD_STORIES)
def test_the_old_stories_call_outs_are_unchanged(story_id):
    for q in stories.get(story_id).quests.values():
        if q.id in TAUGHT_QUESTS:
            continue
        for o in q.flight.objectives:
            if (q.id, o.id) in KEYED_STEPS:
                assert (o.callout, o.sas, o.angle) == (KEYED_STEPS[q.id, o.id], None, None)
                continue
            assert (o.callout, o.sas, o.angle) == (None, None, None)
            for v in VESSELS:
                for crewed in (False, True):
                    for lifted in (False, True):
                        assert so.callout_for(o, v, crewed=crewed, lifted=lifted) == \
                            _old_choice(o, v, crewed=crewed, lifted=lifted), (q.id, o.id, v, crewed, lifted)


def test_a_step_with_its_own_call_out_always_shows_it():
    for kind in ("map", "chute_open", "land_anywhere", "reach_orbit", "lean"):
        o = obj("x", kind, callout="map")
        for v in VESSELS:
            assert so.callout_for(o, v, crewed=False, lifted=False) == text.CALLOUTS["map"]
    o = obj("x", "reach_orbit", callout="no_such_call_out")      # a typo falls back to the rule by kind
    assert so.callout_for(o, _vessel(), crewed=False, lifted=True) == so._hint(so.KEY_STEER)
    assert so.callout_for(obj("x", "map"), _vessel(), crewed=False, lifted=True) is None


# Which binding (flight_controls.py) each call-out teaches. A new call-out needs a row here.
CALLOUT_BINDINGS = {
    "light": keys.LAUNCH_OR_STAGE,
    "ease": keys.THROTTLE_UP,
    "slower": keys.THROTTLE_DOWN,
    "softer": keys.THROTTLE_UP,
    "lean": keys.STEER_LEFT + keys.STEER_RIGHT,
    "prograde": keys.CYCLE_SAS,
    "retrograde": keys.CYCLE_SAS,
    "engine_off": keys.CUT_ENGINE,
    "warp": keys.WARP_FASTER,
    "full": keys.FULL_THROTTLE,
    "burn": keys.FULL_THROTTLE,
    "map": keys.TOGGLE_MAP,
    "chute": keys.DEPLOY_CHUTE,
    "lean_little": keys.STEER_LEFT + keys.STEER_RIGHT,     # Warm Ground's climb
    "quarter": keys.THROTTLE_UP,
    "sideways": keys.THROTTLE_UP,
}
CAP_KEYS = {"Space": pygame.K_SPACE, ".": pygame.K_PERIOD, ",": pygame.K_COMMA, "A": pygame.K_a,
            "D": pygame.K_d, "T": pygame.K_t, "X": pygame.K_x, "Z": pygame.K_z, "W": pygame.K_w, "S": pygame.K_s,
            "M": pygame.K_m, "C": pygame.K_c}                   # a key cap as the player reads it


def test_every_call_out_names_the_real_key():
    assert set(text.CALLOUTS) == set(CALLOUT_BINDINGS)
    for name, (cap, words) in text.CALLOUTS.items():
        assert words and len(words) <= 24, name             # short: it sits on a plate beside the rocket
        assert cap.split(), name
        for token in cap.split():
            assert CAP_KEYS.get(token) in CALLOUT_BINDINGS[name], (name, token)


def test_the_steering_call_outs_name_the_mode_as_the_hud_shows_it():
    for mode in ("prograde", "retrograde"):
        assert style.SAS_LABELS[mode] in text.CALLOUTS[mode][1]
        start, presses = "hold", 0
        while start != mode:                              # T from "hold" reaches it
            start, presses = t_press(start), presses + 1
            assert presses <= len(scene_tuning.SAS_CYCLE)
    assert set(scene_tuning.SAS_CYCLE) == set(SAS_MODES)


def test_the_call_out_plates_are_no_wider_than_the_opening_one():
    from game.ui import callouts, kit
    pygame.font.init()
    kit.set_window((1024, 576))
    widest = callouts.plate_size(*strings.OPENING_HINT)[0]       # the plate every first flight already shows
    for cap, words in text.CALLOUTS.values():
        assert callouts.plate_size(cap, words)[0] <= widest, (cap, words)
    world = in_orbit()
    for name in text.CALLOUT_WAITS:                                # the plates with no key, numbers filled in
        label = steps.wait_label(obj("x", "map", callout=name), world)
        assert label and callouts.plate_size(None, label)[0] <= widest, label


# ============================================================================ the director
class FakeAudio:
    def play(self, *args, **kwargs) -> None:
        pass


class FakeReport:
    enabled = True

    def use_clock(self, clock, label: str = "") -> None:
        pass


class FakeHud:
    def toast(self, *args, **kwargs) -> None:
        pass

    def clear_toasts(self) -> None:
        pass


class FakeApp:
    def __init__(self) -> None:
        self.session = Session.start(SaveStore(None), 7)

    def has_scene(self, name: str) -> bool:
        return False

    def switch(self, name: str, **kwargs) -> None:
        pass


class FakeScene:
    def __init__(self, director: sd.StoryDirector) -> None:
        self.world = director.build_world()
        self.system = self.world.system
        self.report, self.audio, self.hud = FakeReport(), FakeAudio(), FakeHud()
        self.hints_on, self.autopilot, self.throttle = True, None, 0.0
        director.attach(self)


def director_at(story_id: str, beat: str) -> tuple[sd.StoryDirector, FakeScene]:
    state = engine.start(story_id)
    b = engine.story_of(state).beat(beat)
    state.beat = b.id
    state.start_quest(b.quest)
    d = sd.StoryDirector(StoryFlow(FakeApp(), state))
    return d, FakeScene(d)


def test_the_director_tells_the_tracker_when_the_map_is_open():
    d, scene = director_at("red_dust", "down")
    d.tracker = QuestTracker(quest_of(obj("map", "map", body="mars"), obj("fast", "warp", body="mars")))
    assert d.map_view is False                            # a scene with no camera: no map
    d.update(FRAME, FRAME, [])
    assert d.tracker.done == []
    scene.cam = SimpleNamespace(map_mode=True)
    assert d.map_view is True
    d.update(FRAME, FRAME, [])
    assert d.tracker.done == ["map"]


def test_the_director_gives_the_tracker_real_seconds_for_a_stall():
    d, scene = director_at("red_dust", "down")
    q = quest_of(obj("map", "map", body="mars"),
                 triggers=(Trigger("stalled:map", "radio_earth_late", delay=2.0),))
    d.tracker = QuestTracker(q)
    for _ in range(int(round(1.9 / FRAME))):
        d.update(FRAME, 10.0 * FRAME, [])                 # warped sim seconds, real frames
    assert d.radio.heard == []
    for _ in range(int(round(0.2 / FRAME))):
        d.update(FRAME, 10.0 * FRAME, [])
    assert d.radio.heard and d.radio.heard[0].speaker == "MISSION"


def test_warp_spends_the_clock_unless_the_flight_teaches_warp():
    d, _ = director_at("red_dust", "down")
    clock = d.state.clock
    left = clock.left
    d.update(FRAME, 1.0, [])                              # a frame at 60x: a second of sim time
    assert left - clock.left == pytest.approx(1.0)
    d.flight = dataclasses.replace(d.flight, warp_spends_clock=False)
    left = clock.left
    d.update(FRAME, 1.0, [])
    assert left - clock.left == pytest.approx(FRAME)
    for sid in OLD_STORIES:                               # the old stories keep spending sim seconds
        assert all(q.flight.warp_spends_clock for q in stories.get(sid).quests.values())


def test_the_space_call_out_steps_aside_for_a_steps_own_call_out():
    d, _ = director_at("frost_morning", "cold_soak")
    assert d.own_callout() == "light" and not d.wants_opening_hint()     # one call-out at a time
    first, *rest = d.flight.objectives
    d.flight = dataclasses.replace(d.flight, objectives=(dataclasses.replace(first, callout=None), *rest))
    d.tracker = QuestTracker(Quest(d.quest.id, d.flight))
    assert d.wants_opening_hint() and d.own_callout() is None            # no own plate: the scene's SPACE


# ============================================================================ checking a quest
def test_every_story_passes_the_quest_check():
    for sid in stories.STORY_ORDER:
        story = stories.get(sid)
        for q in story.quests.values():
            assert steps.check_quest(q, story.sites) == [], (sid, q.id)


def test_the_quest_check_says_what_is_wrong():
    bad = quest_of(obj("help", "steering"), obj("lean", "lean", angle=0.0), obj("x", "flying_lessons"),
                   obj("y", "map", sas="prograde", callout="nope"),
                   triggers=(Trigger("stalled:nobody", "radio_x", delay=5.0), Trigger("wobble", "radio_y"),
                             Trigger("event:liftoff", "radio_z", delay=3.0), Trigger("clock:noon", "radio_w")))
    problems = steps.check_quest(bad, {})
    text_ = "\n".join(problems)
    for expected in ("needs sas", "angle is a lean step's", "unknown kind 'flying_lessons'", "sas is only",
                     "no call-out 'nope'", "'stalled:nobody' names no objective", "unknown moment 'wobble'",
                     "'event:liftoff' takes no delay", "'clock:noon' is not a clock moment"):
        assert expected in text_, (expected, problems)
