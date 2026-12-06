"""Warm Ground's climb from Io, taught: the throttle cap, Io's own engine-off HIGH and top, the steps, PROGRADE by
itself after the X (never while an autopilot flies), the engine off in orbit, and "Let Hale fly it" after two
missed climbs. Headless: real worlds, the story director with a stand-in flight scene (test_story_director.py),
no window and no GL.

game/scenes/story_climb.py, game/scenes/flight_controls.py (throttle_cap), game/content/story/steps.py,
game/content/story/stories/io_eruption.py.
"""
from __future__ import annotations

import math
import os
import re
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content.key_words import keyboard as said_on_keys  # noqa: E402
from game.content.story import steps, stories, text  # noqa: E402
from game.content.story import tuning as T  # noqa: E402
from game.content.story.quests import Flight, Objective, Quest, Start  # noqa: E402
from game.scenes import story_climb  # noqa: E402
from game.scenes import story_overlay as so  # noqa: E402
from game.scenes import tuning as scene_tuning  # noqa: E402
from game.scenes.flight_controls import FlightControls, throttle_cap  # noqa: E402
from game.sim import mission_world  # noqa: E402
from test_story_director import DT, FakeScene, fly, press, run_at  # noqa: E402

from game.scenes import story_director as sd  # noqa: E402

STORY = stories.get("io_eruption")
UP = STORY.quests["io_up"].flight


# ============================================================================ the climb as data
def test_the_climb_is_five_taught_steps_with_the_crews_flight_behind_it():
    assert [(o.id, o.kind, o.callout) for o in UP.objectives] == [
        ("lift", "liftoff", "ease"), ("power", "throttle", "quarter"), ("lean", "lean", "lean_little"),
        ("off", "engine_off", "engine_off"), ("orbit", "reach_orbit", "sideways")]
    assert UP.max_throttle == T.IO_CLIMB_MAX_THROTTLE == UP.objectives[1].throttle == 0.25
    assert UP.objectives[2].angle == T.IO_LEAN_DEG
    crew = UP.hand_over
    assert crew is not None and crew.autopilot and crew.max_throttle is None and crew.hand_over is None
    assert UP.hand_over_after == T.IO_HAND_OVER_AFTER == 2
    assert (crew.start, crew.design, crew.crew, crew.loadouts, crew.fuel) == (UP.start, UP.design, UP.crew,
                                                                           UP.loadouts, UP.fuel)
    assert [o.callout for o in crew.objectives] == ["crew"] and "crew" not in text.CALLOUTS   # a plate, no key
    assert steps.check_quest(STORY.quests["io_up"], STORY.sites) == []
    assert "radio_up_hale_flies" in STORY.quests["io_up"].radio_knots


def test_the_numbers_on_the_boxes_and_plates_are_the_rules():
    assert f"{T.IO_CLIMB_MAX_THROTTLE:.0%}" in said_on_keys(text.OBJECTIVES["io_up.power"])
    assert f"{T.IO_CLIMB_MAX_THROTTLE:.0%}" in text.CALLOUTS["quarter"][1]
    assert f"HIGH {T.IO_OFF_HIGH_M:.0f} m" in text.OBJECTIVES["io_up.off"]
    for reason, hint in text.QUEST_FAIL_HINTS["io_up"].items():
        assert "never full power" not in hint                  # the cap says that: name the real mistake
        assert all(float(n) == T.IO_OFF_HIGH_M for n in re.findall(r"HIGH (?:reads )?(\d+)", hint)), reason
        kind, _, step = reason.partition(":")
        assert (kind in UP.fail_on or kind == story_climb.DRY_HINT) and kind != "crashed", reason
        assert not step or step in {o.id for o in UP.objectives}, reason
    assert "cut_engine" in text.QUEST_FAIL_HINTS["io_up"]["adrift"]       # adrift: cut the engine sooner
    # a dry tank (the climb's own card): a late X spent it, or the burn at the top was out of time, so it asks for both
    dry = text.QUEST_FAIL_HINTS["io_up"][f"{story_climb.DRY_HINT}:orbit"]
    assert "{key:cut_engine}" in dry and f"HIGH {T.IO_OFF_HIGH_M:.0f}" in dry and "{key:throttle_up}" in dry
    assert "plate" in dry and "Back on the ground" not in dry
    assert text.HAND_OVER_LABELS["io_up"] == "Let Hale fly it"
    # the burn at the top: early and late both miss it, so each card asks for W when its plate shows, just before
    # the top (off_target:orbit is landing back after it; a dry tank in the air has its own card, above)
    for key in ("adrift:orbit", "off_target:orbit", "part_lost:orbit"):
        hint = text.QUEST_FAIL_HINTS["io_up"][key]
        assert "{key:throttle_up}" in hint and "just before the top" in hint.lower() and "very top" not in hint, key


def test_every_climb_label_fits_one_row_of_the_objectives_decal():
    pygame.init()
    from game.ui import fonts, kit
    kit.set_window((1024, 576))
    room = so.OBJ_W_MAX - 2 * so.OBJ_PAD - kit.text_width("00 ") - kit.TICK - so.OBJ_PAD
    for o in UP.objectives + UP.hand_over.objectives:
        assert len(fonts.pixel_face(1).wrap(said_on_keys(o.label), room)) == 1, o.label


def test_every_climb_hint_fits_three_lines_of_the_card():
    pygame.init()
    from game.ui import fonts, kit
    kit.set_window((1024, 576))
    room = so.CARD_W - 2 * so.CARD_PAD_X
    for key, hint in text.QUEST_FAIL_HINTS["io_up"].items():     # a fourth line reaches the objectives decal
        assert len(fonts.pixel_face(1).wrap(said_on_keys(hint), room)) <= 3, key


def test_the_quest_check_knows_the_cap_and_the_hand_over():
    def quest(**flight):
        return Quest("io_up", Flight("sol", Start("landed", "io", site="camp"), "day", "io_lander",
                                     (Objective("io_up", "orbit", "reach_orbit", "io"),), **flight))
    assert any("max_throttle" in p for p in steps.check_quest(quest(max_throttle=1.5)))
    assert any("go together" in p for p in steps.check_quest(quest(hand_over_after=2)))
    other = Flight("sol", Start("orbit", "io"), "day", "io_lander", (), autopilot=True)
    assert any("same start" in p for p in steps.check_quest(quest(hand_over=other, hand_over_after=2)))
    throttle = Objective("io_up", "go", "throttle", "io")
    assert any("throttle it asks for" in p for p in steps.check_quest(
        Quest("io_up", Flight("sol", Start("pad", "earth"), "day", "io_lander", (throttle,)))))


# ============================================================================ the steps on Io
def _io_world(height: float = 0.0, up_speed: float = 0.0):
    """The Io lander over the camp, `height` m up, climbing at `up_speed` (0, 0: standing at the camp)."""
    world = mission_world("io_lander")
    world.place_landed("io", T.IO_SITES["camp"].angle)
    if height > 0.0:
        v = world.vessel
        a = v.up_angle()
        r = v.radius() + height
        v.x, v.y = math.cos(a) * r, math.sin(a) * r
        v.vx, v.vy = math.cos(a) * up_speed, math.sin(a) * up_speed
        v.landed = v.in_contact = False
        world.invalidate_prediction()
    world.drain_events()
    return world


def test_io_has_its_own_engine_off_high_and_top_and_earth_keeps_its_own():
    io = _io_world().vessel.body
    earth = mission_world("first_flight").vessel.body
    assert steps.engine_off_high(io) == T.IO_OFF_HIGH_M == 40.0
    assert steps.engine_off_high(earth) == earth.atmosphere_height + T.HIGH_POINT_CLEAR_M == 240.0
    assert steps.top_key_s(io) == T.TOP_KEY_BY_WORLD["io"] < T.TOP_KEY_S == steps.top_key_s(earth)


def test_the_x_waits_for_high_40_on_io_and_its_plate_says_so():
    off = UP.objectives[3]
    low = _io_world(5.0, 4.0)                           # a little up, HIGH about 13 m
    assert not steps.high_point_ready(low) and not steps.key_due(off, low)
    assert steps.wait_label(off, low) == "Wait for HIGH 40"
    high = _io_world(10.0, 9.0)                         # HIGH past 40
    assert high.apsides()[0] > T.IO_OFF_HIGH_M and steps.high_point_ready(high) and steps.key_due(off, high)
    assert so.callout_for(off, high.vessel, crewed=False, lifted=True, world=high) == text.CALLOUTS["engine_off"]
    high.vessel.input_throttle = 0.25
    assert not steps.done(off, high, lifted=True, map_view=None)          # the engine still on
    high.vessel.input_throttle = 0.0
    assert steps.done(off, high, lifted=True, map_view=None)


def test_w_to_25_ticks_at_the_mark_and_a_w_burn_at_the_top_counts():
    world = _io_world(3.0, 2.0)
    v = world.vessel
    power, orbit = UP.objectives[1], UP.objectives[4]
    v.input_throttle = 0.2
    assert not steps.done(power, world, lifted=True, map_view=None) and steps.key_due(power, world)
    assert not steps.key_pressed(power, world)          # W is still to press until it ticks
    v.input_throttle = 0.25
    assert steps.done(power, world, lifted=True, map_view=None)
    v.input_throttle = 0.1                              # W at the top, opening the throttle: at work
    assert steps.key_pressed(orbit, world)
    full = Objective("io_up", "orbit", "reach_orbit", "io", callout="full")
    assert not steps.key_pressed(full, world)           # a Z burn is pressed at full power only, as before


def test_a_w_burn_with_a_dry_tank_is_not_at_work_but_its_last_drops_are():
    world = _io_world(30.0, 2.0)
    v = world.vessel
    orbit = UP.objectives[4]
    v.input_throttle = 0.25
    v.set_fuel_fraction(0.0)
    v.thrust_now = 0.0
    assert steps.dry(v) and not steps.key_pressed(orbit, world)       # W held on an empty tank burns nothing
    v.set_fuel_fraction(steps.FUEL_EMPTY / 2.0)
    v.thrust_now = 900.0                                               # ... its last drops still burning: at work
    assert not steps.dry(v) and steps.key_pressed(orbit, world)
    v.thrust_now = 0.0
    assert steps.dry(v) and not steps.key_pressed(orbit, world)
    v.set_fuel_fraction(0.05)
    assert not steps.dry(v) and steps.key_pressed(orbit, world)


def test_the_tracker_can_be_told_to_fail_and_says_so_once():
    from game.content.story.quests import QuestTracker
    world = _io_world(30.0, 2.0)
    tracker = QuestTracker(STORY.quests["io_up"])
    tracker.observe([], world)
    assert tracker.fail("too_fast", world.time) == []                 # not a way this flight fails
    out = tracker.fail("off_target", world.time)
    assert [(e.kind, e.reason) for e in out] == [("quest_failed", "off_target")]
    assert tracker.finished and tracker.failed_reason == "off_target"
    assert tracker.fail("adrift", world.time) == []                   # already over


# ============================================================================ the throttle cap (flight controls)
class _Keys:
    def __init__(self, held=()):
        self.held = set(held)

    def __getitem__(self, key):
        return key in self.held


def _controls_scene(cap, landed=True):
    said = SimpleNamespace(toast=lambda *a, **k: None, play=lambda *a, **k: None)
    world = SimpleNamespace(vessel=SimpleNamespace(destroyed=False), situation=lambda: "landed" if landed else "flying",
                            stage=lambda: False)
    director = None if cap == "none" else SimpleNamespace(flight=SimpleNamespace(max_throttle=cap), watched=False,
                                                          phase="flying")
    return SimpleNamespace(app=None, hud=said, audio=said, world=world, director=director, take_over=lambda: None,
                           throttle=0.0, steer=0.0, autopilot=None, cam=SimpleNamespace(zoom_input=0.0))


def test_the_cap_stops_w_and_z_and_space_give_it(monkeypatch):
    scene = _controls_scene(0.25)
    controls = FlightControls(scene)
    assert throttle_cap(scene) == 0.25 and throttle_cap(_controls_scene("none")) == 1.0
    assert throttle_cap(_controls_scene(None)) == 1.0            # a story flight with no cap
    controls.launch_or_stage()                                  # Space on the ground
    assert scene.throttle == 0.25
    scene.throttle = 0.0
    controls.act("full_throttle")                               # Z
    assert scene.throttle == 0.25
    scene.throttle = 0.0
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: _Keys({pygame.K_w}))
    for _ in range(600):                                        # W held for ten seconds
        controls.update(DT)
    assert scene.throttle == 0.25
    free = _controls_scene("none")
    for _ in range(600):
        FlightControls(free).update(DT)
    assert free.throttle == 1.0                                 # free flight: all of it


# ============================================================================ the director's helps
def _climb(case: int = 0, plume: int = 0):
    run = run_at("io_eruption", "up")
    run.state.set("case", case)
    run.state.set("plume", plume)
    d = sd.StoryDirector(run)
    return run, d, FakeScene(d)


def _taught_pilot(record=None):
    """A pilot who does what the plates say, at once: 25 %, a lean, X when the plate shows it, W at the top."""
    def pilot(scene, d):
        shown = so.step_callout(d)
        v = scene.world.vessel
        cap = shown[1][0] if shown is not None else None
        v.input_steer = 0.0
        if cap == "W":
            scene.throttle = min(T.IO_CLIMB_MAX_THROTTLE, scene.throttle + 0.02)
        elif cap == "A  D":
            v.input_steer = 1.0
        elif cap == "X":
            scene.throttle = 0.0
        if record is not None:
            record.append((d.tracker.done[:] if d.tracker else [], v.sas_mode))
    return pilot


def test_prograde_comes_on_by_itself_after_the_x_and_the_engine_stops_in_orbit():
    run, d, scene = _climb()
    seen = []
    pilot = _taught_pilot(seen)
    v = scene.world.vessel
    assert v.sas_mode == "hold"
    assert fly(d, scene, 90.0, pilot) or d.phase == "leaving"
    assert d.outcome == "done" and d.next_beat.id == "ending_lifted"
    before = [mode for done, mode in seen if "off" not in done]
    after = [mode for done, mode in seen if "off" in done]
    assert set(before) == {"hold"} and after and set(after) == {"prograde"}
    assert scene.throttle == 0.0 and v.input_throttle == 0.0               # the engine off the moment it ticked
    assert "io_up" in story_climb.PROGRADE_AFTER_CUT and "io_up" in story_climb.ENGINE_STOPS_IN_ORBIT


def test_prograde_stands_aside_while_an_autopilot_flies():
    run, d, scene = _climb()
    v = scene.world.vessel

    class Script:
        done = False

        def update(self, dt):                                   # a stand-in autopilot: 25 %, leaned, cut at HIGH 50
            v.sas_mode = "hold"
            if scene.world.apsides()[0] < 50.0:
                v.input_throttle = 0.25
                v.hold_angle = v.up_angle() + math.radians(20.0)
            else:
                v.input_throttle = 0.0

    scene.autopilot = Script()
    fly(d, scene, 8.0)
    assert "off" in d.tracker.done                              # the X ticked, with the autopilot flying ...
    assert not d.climb.turned and v.sas_mode == "hold"          # ... and the steering help was left alone


def test_falling_back_without_a_burn_turns_the_nose_up_so_it_lands_on_its_legs():
    run, d, scene = _climb()
    v = scene.world.vessel
    modes = []

    def pilot(scene, d):                                        # the plates, but no burn at the top
        shown = so.step_callout(d)
        cap = shown[1][0] if shown is not None else None
        v.input_steer = 1.0 if cap == "A  D" else 0.0
        if cap == "W" and "orbit" not in [o.id for o in UP.objectives if d.tracker.is_active(o)]:
            scene.throttle = min(T.IO_CLIMB_MAX_THROTTLE, scene.throttle + 0.02)
        elif cap == "X":
            scene.throttle = 0.0
        modes.append(v.sas_mode)

    for _ in range(int(120.0 / 0.5)):
        if d.phase in ("failed", "leaving"):
            break
        fly(d, scene, 0.5, pilot)
    assert "prograde" in modes and modes[-1] == "up" and d.climb.guarded
    assert d.phase == "failed" and d.fail_reason in ("off_target", "part_lost")    # a retry, never the lost ending
    assert not v.destroyed
    # the card names the missed burn at the top (the step in hand), never the lift-off's tip
    assert d.step_in_hand().id == "orbit"
    assert d.fail_hint == text.QUEST_FAIL_HINTS["io_up"][f"{d.fail_reason}:orbit"]
    assert "just before the top" in d.fail_hint.lower() and "Lift off" not in d.fail_hint


def test_the_burn_at_the_top_is_due_io_s_own_lead_before_it():
    orbit = UP.objectives[4]
    world = _io_world(30.0, 2.0)                       # climbing, about 3 s below the top
    lead = steps.top_key_s(world.vessel.body)
    assert steps.to_top(world) > lead and not steps.at_top(world) and steps.callout_now(orbit, world) is None
    assert steps.wait_label(orbit, world) == "Coasting to the top"
    for _ in range(600):
        world.simulate(1.0 / 120.0)
        if steps.at_top(world):
            break
    assert 0.0 < steps.to_top(world) <= lead and steps.callout_now(orbit, world) == "sideways"


def test_time_slows_before_the_top_on_the_climb():
    assert "io_up" in sd.WARP_TO_HIGH_POINT


# ============================================================================ the burn at the top
def _w(scene) -> None:
    """W held for one frame: the throttle opens as the flight controls open it (it takes 1.7 s to 25 %)."""
    rate = scene_tuning.THROTTLE_RATE * max(scene_tuning.THROTTLE_FINE_FLOOR, scene.throttle)
    scene.throttle = min(T.IO_CLIMB_MAX_THROTTLE, scene.throttle + rate * DT)


def _nose_above_level(v) -> float:
    """Degrees the nose points above the local horizontal (negative: below it)."""
    return 90.0 - math.degrees(abs(math.remainder(v.angle - math.atan2(v.y, v.x), math.tau)))


def _top_pilot(burn_now, st):
    """The plates at once up to the X (the real W, A while its plate shows, X at once), then the burn at the top only
    when burn_now(scene, d, st) says so, W held from then on. st["top"]: the sim time of the top; st["burn"]: of the
    first W at the top; st["low"]: the lowest the nose pointed (_nose_above_level) while the W was on there."""
    def pilot(scene, d):
        if d.phase != "flying":
            return                                        # the flight is over: the keys are locked (flight_controls)
        v = scene.world.vessel
        shown = so.step_callout(d)
        cap = shown[1][0] if shown is not None else None
        top_step = d.tracker is not None and "off" in d.tracker.done
        v.input_steer = 1.0 if cap == "A  D" else 0.0
        if top_step:
            if st.get("top") is None and v.vertical_speed() <= 0.0:
                st["top"] = scene.world.time
            if st.get("burn") is not None or burn_now(scene, d, st):
                st.setdefault("burn", scene.world.time)
                _w(scene)
                if not v.landed and v.input_throttle > 0.0:
                    st["low"] = min(st.get("low", 90.0), _nose_above_level(v))
                st.setdefault("modes", set()).add(v.sas_mode)
        elif cap == "W":
            _w(scene)
        elif cap == "X":
            scene.throttle = 0.0
    return pilot


def _fly_out(d, scene, pilot, limit: float = 90.0) -> None:
    for _ in range(int(limit / 0.5)):
        if d.phase in ("failed", "leaving"):
            return
        fly(d, scene, 0.5, pilot)


@pytest.mark.parametrize("case, plume", [(0, 0), (1, 1)])
def test_a_burn_begun_past_the_top_stays_level_and_still_makes_orbit(case, plume):
    """Io's top is slow, so past it the path bends down fast: on PROGRADE a W begun there pointed at the ground and,
    held until it ticked, left Io's pull. The nose is held level instead, and the steering help reads PROGRADE."""
    run, d, scene = _climb(case, plume)
    st = {}
    late = _top_pilot(lambda scene, d, st: st.get("top") is not None and scene.world.time - st["top"] >= 0.8, st)
    _fly_out(d, scene, late)
    assert st["burn"] - st["top"] >= 0.8 and st["modes"] == {"prograde"}
    assert st["low"] >= -1.0                                               # level, never at the ground
    assert d.phase == "leaving" and d.outcome == "done", (d.phase, d.fail_reason)


def test_without_the_level_nose_a_burn_past_the_top_leaves_ios_pull(monkeypatch):
    """What story_climb.LEVEL_AT_TOP is for: the same late W, following the path down."""
    monkeypatch.setattr(story_climb, "LEVEL_AT_TOP", frozenset())
    run, d, scene = _climb()
    st = {}
    late = _top_pilot(lambda scene, d, st: st.get("top") is not None and scene.world.time - st["top"] >= 0.8, st)
    _fly_out(d, scene, late)
    assert st["low"] < -10.0 and d.phase == "failed" and d.fail_reason == "adrift"
    assert d.fail_hint == text.QUEST_FAIL_HINTS["io_up"]["adrift:orbit"]


@pytest.mark.parametrize("case, plume", [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_hales_nudge_comes_before_the_top_and_a_pilot_a_second_behind_it_makes_orbit(case, plume):
    """The pilot waits at the top for Hale's "now" (radio_up_top_stall) and holds W a whole second after it shows."""
    assert T.IO_TOP_STALL_S < steps.top_key_s(_io_world().vessel.body)     # the nudge comes before the top
    run, d, scene = _climb(case, plume)
    st = {}

    def after_hale(scene, d, st):
        line = d.radio.line
        if st.get("nudge") is None and line is not None and "now, sideways" in line.text:
            st["nudge"] = scene.world.time
            st["climbing"] = scene.world.vessel.vertical_speed() > 0.0
        return st.get("nudge") is not None and scene.world.time - st["nudge"] >= 1.0

    _fly_out(d, scene, _top_pilot(after_hale, st))
    assert st["climbing"]
    assert d.phase == "leaving" and d.outcome == "done", (d.phase, d.fail_reason, st)
    assert any("Nearly at the top" in line.text for line in d.radio.heard)


def test_a_dry_tank_short_of_orbit_ends_at_once_in_the_air_and_r_flies_it_again():
    """The tight climb, its last drops burned at the top short of orbit: the card at once, in the air (it once skimmed
    along Io for minutes with W drawn pressed), worded for the air too; the attempt is a retry, never the lost
    ending, whatever the lander does while the card is up; R flies it again."""
    run, d, scene = _climb(1, 1)
    v = scene.world.vessel
    st = {}

    def drained(scene, d, st):
        if not st.get("drained"):
            st["drained"] = True
            v.set_fuel_fraction(0.008)                    # half a second of W at 25 %: not enough to make orbit
        return steps.at_top(scene.world)

    _fly_out(d, scene, _top_pilot(drained, st))
    assert st.get("burn") is not None                                       # its last drops burned first
    assert d.phase == "failed" and d.fail_reason == "off_target" and d.step_in_hand().id == "orbit"
    assert not (v.landed or v.in_contact) and scene.world.situation() == "suborbital" and steps.dry(v)
    assert d.fail_hint == text.QUEST_FAIL_HINTS["io_up"][f"{story_climb.DRY_HINT}:orbit"]     # its own words
    assert not any("Back down" in line.text for line in d.radio.heard)     # no "landed back" line in the air
    fly(d, scene, 60.0)                                                     # the card stays up a long while
    assert d.phase == "failed" and run.state.beat == "up" and run.state.failures_of("up", "crashed") == 0
    assert press(d, pygame.K_r) and d.phase == "flying" and d.attempts == 2
    assert scene.world.vessel.fuel_fraction > 0.05                          # the tank as it was at the camp


def test_a_dry_card_high_up_brings_the_lander_down_on_its_legs_behind_it():
    """A late X (HIGH about 300, not 40) and the last drops burned at the top: the dry card comes high up. Behind it
    no after_step runs, so the fall guard never would: the nose turns UP as the card comes, and the lander comes
    down on its legs (it once fell nose first and blew up on screen, the crew aboard, with no cut-away)."""
    run, d, scene = _climb(1, 1)
    v = scene.world.vessel
    st = {}

    def pilot(scene, d):
        if d.phase != "flying":
            return
        shown = so.step_callout(d)
        cap = shown[1][0] if shown is not None else None
        v.input_steer = 1.0 if cap == "A  D" else 0.0
        if d.tracker is not None and "off" in d.tracker.done:
            if not st.get("drained") and v.vertical_speed() <= 0.0:
                st["drained"] = True
                v.set_fuel_fraction(0.008)                # its last drops, burned at the top
            if st.get("drained"):
                _w(scene)
        elif cap == "X" and scene.world.apsides()[0] >= 300.0:
            scene.throttle = 0.0                          # the X, far too late
        elif cap in ("W", "X"):
            _w(scene)

    _fly_out(d, scene, pilot)
    assert st.get("drained") and d.phase == "failed" and d.fail_reason == "off_target"
    assert not (v.landed or v.in_contact) and v.sas_mode == "up" and d.climb.guarded
    tilt_at_touch = None
    for _ in range(int(240.0 / DT)):                      # the card left up until it is down and still
        if v.landed or v.destroyed:
            break
        if tilt_at_touch is None and v.in_contact:
            tilt_at_touch = abs(math.degrees(math.remainder(v.angle - math.atan2(v.y, v.x), math.tau)))
        fly(d, scene, DT)
    assert tilt_at_touch is not None and tilt_at_touch < 10.0    # nose up, legs first, never nose first
    fly(d, scene, 5.0)
    assert v.landed and not v.destroyed                          # from 300 m it may tip as it settles, but whole
    assert run.state.beat == "up" and run.state.failures_of("up", "crashed") == 0
    assert press(d, pygame.K_r) and d.phase == "flying"


# ============================================================================ "Let Hale fly it"
def _miss(d, scene) -> None:
    """One climb missed: 25 % all the way and never X, off past Io's pull; the card comes up."""
    def pilot(scene, d):
        scene.throttle = T.IO_CLIMB_MAX_THROTTLE
    for _ in range(int(30.0 / 0.5)):
        if d.phase == "failed" and d.card_up:
            return
        fly(d, scene, 0.5, pilot)
    assert d.phase == "failed" and d.card_up, d.phase


def test_the_crew_fly_it_only_after_two_missed_climbs_and_the_story_goes_on_as_if_flown():
    run, d, scene = _climb(case=1, plume=1)                        # the tight one: the case, through the ash
    _miss(d, scene)
    assert d.fail_reason == "adrift" and not d.climb.offered()     # once: only "Fly it again"
    press(d, pygame.K_g)
    assert d.phase == "failed" and not d.climb.handed_over         # G does nothing yet
    press(d, pygame.K_r)
    assert d.phase == "flying" and d.attempts == 2
    _miss(d, scene)
    assert d.climb.offered() and d.climb.offer_label() == "Let Hale fly it"
    press(d, pygame.K_g)
    assert d.climb.handed_over and d.watched and d.phase == "countdown" and d.flight is UP.hand_over
    assert so.step_callout(d)[1] == (None, text.CALLOUT_WAITS["crew"])      # "Hale is flying", no key
    assert press(d, pygame.K_w) and press(d, pygame.K_r)                   # the pilot's keys are quiet, R too
    fly(d, scene, 4.0)
    assert scene.autopilot is not None or d.liftoff_time is not None     # the crew lift off after the countdown
    for _ in range(60):
        if d.phase == "leaving":
            break
        fly(d, scene, 0.5)
    assert d.phase == "leaving" and d.outcome == "done" and d.next_beat.id == "ending_lifted_data"
    assert scene.autopilot is None and scene.world.vessel.input_throttle == 0.0      # the engine off in orbit
    heard = [line.text for line in d.radio.heard]
    assert any("I have her" in t for t in heard)


def test_while_hale_flies_it_the_eruption_line_asks_nothing_of_the_pilot():
    climb_out = {t.on: t.radio for t in UP.triggers}["clock:out"]
    crew_out = {t.on: t.radio for t in UP.hand_over.triggers}["clock:out"]
    assert (climb_out, crew_out) == ("radio_erupts_below", "radio_erupts_below_crew")
    assert crew_out in STORY.radio_knots and crew_out in STORY.quests["io_up"].radio_knots
    run, d, scene = _climb()
    _miss(d, scene)
    press(d, pygame.K_r)
    _miss(d, scene)
    press(d, pygame.K_g)
    fly(d, scene, 4.0)                                             # the crew have lifted off
    assert d.watched and d.phase == "flying"
    run.state.clock.left = 0.5                                     # Marmalade goes while Hale flies
    fly(d, scene, 6.0)
    heard = [(line.speaker, line.text) for line in d.radio.heard]
    assert ("HALE", "Hold on, everyone. Up we go.") in heard and any(s == "FENN" for s, _ in heard[-2:])
    assert not any("pilot" in t.lower() or "Gently" in t for _, t in heard[-2:])    # hands off: nothing to do


def test_a_crash_is_never_a_card_and_a_quest_without_a_crew_flight_never_offers():
    run, d, scene = _climb()
    assert d.climb.offered() is False
    run.state.failures["up:adrift"] = 5
    assert d.climb.offered() is False                              # not on a card
    red = run_at("red_dust", "up")
    rd = sd.StoryDirector(red)
    FakeScene(rd)
    red.state.failures["up:off_target"] = 5
    rd.phase = "failed"
    assert not rd.climb.offered()                                  # Red Dust's climb has no crew's flight


def test_the_hand_over_count_survives_a_resume():
    state = run_at("io_eruption", "up").state
    state.count_failure("up", "adrift")
    state.count_failure("up", "off_target")
    from game.content.story.state import StoryState
    again = StoryState.from_dict(state.to_dict())
    assert again.failures_on("up") == 2 and again.failures_on("down") == 0
