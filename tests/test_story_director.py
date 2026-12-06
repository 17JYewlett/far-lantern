"""The story director and the story run, headless: real worlds, a stand-in flight scene, no window.

The director is driven exactly as FlightScene drives it (story_director.py):
build_world, attach, then update(dt, sim_dt, events) after each world step.
"""
from __future__ import annotations

import math

import pygame
import pytest

from game import config
from game.content.story import flow as engine
from game.content.story import text
from game.content.story import tuning as story_tuning
from game.saves import SaveStore
from game.scenes import story_director as sd
from game.scenes.session import Session
from game.scenes.story_flow import StoryFlow, start_story
from game.sim import missions
from game.sim.orbit import wrap_angle
from game.ui.state import HudState

DT = 1.0 / 60.0


class FakeAudio:
    def play(self, *args, **kwargs) -> None:
        pass


class FakeReport:
    def __init__(self) -> None:
        self.enabled = True
        self.clock = None
        self.label = ""

    def use_clock(self, clock, label: str = "") -> None:
        self.clock, self.label = clock, label


class FakeHud:
    def __init__(self) -> None:
        self.toasts: list[str] = []

    def toast(self, text: str, kind: str = "info", seconds: float = 3.0) -> None:
        self.toasts.append(text)

    def clear_toasts(self) -> None:
        self.toasts.clear()


class FakeApp:
    def __init__(self) -> None:
        self.session = Session.start(SaveStore(None), 7)
        self.switched: list[tuple[str, dict]] = []

    def has_scene(self, name: str) -> bool:
        return False

    def switch(self, name: str, **kwargs) -> None:
        self.switched.append((name, kwargs))


class FakeScene:
    """What the director touches on a FlightScene."""

    def __init__(self, director: sd.StoryDirector) -> None:
        self.world = director.build_world()
        self.system = self.world.system
        self.design = self.world.vessel.design.copy()
        self.report = FakeReport()
        self.audio = FakeAudio()
        self.hud = FakeHud()
        self.hints_on = True
        self.autopilot = None
        self.throttle = 0.0
        self.restarts = 0
        director.attach(self)

    def restart(self) -> None:
        self.world.load_design(self.design)
        self.autopilot = None
        self.throttle = 0.0
        self.restarts += 1

    def settle(self) -> None:
        pass


def run_at(story_id: str, beat: str | None = None) -> StoryFlow:
    """A fresh run, put straight at a beat (as the story scene's `beat=` option does). Frost Morning's
    launches come after the meeting, which stopped the clock."""
    app = FakeApp()
    state = engine.start(story_id)
    if beat in ("afternoon_launch", "dawn_launch"):
        state.clock.stop()
    if beat is not None:
        b = engine.story_of(state).beat(beat)
        state.beat = b.id
        if b.kind == "flight":
            state.start_quest(b.quest)
    return StoryFlow(app, state)


def fly(director: sd.StoryDirector, scene: FakeScene, seconds: float, pilot=None) -> bool:
    """Step the world and the director like the flight scene does. True once the story has left."""
    world = scene.world
    for _ in range(int(round(seconds / DT))):
        if pilot is not None:
            pilot(scene, director)
        if scene.autopilot is not None:
            if scene.autopilot.done:
                scene.autopilot = None
            else:
                scene.autopilot.update(DT)
        else:
            world.vessel.input_throttle = scene.throttle
        before = world.time
        world.step(DT)
        if director.update(DT, world.time - before, world.drain_events()):
            return True
    return False


def fly_until(director: sd.StoryDirector, scene: FakeScene, done, limit: float, pilot=None) -> None:
    for _ in range(int(limit / 0.5)):
        if done(director):
            return
        fly(director, scene, 0.5, pilot)
    assert done(director), f"not reached after {limit} s: {director.phase}"


def press(director: sd.StoryDirector, key: int) -> bool:
    return director.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))


# ============================================================================ worlds
@pytest.mark.parametrize("story_id, beat, system, start, design", [
    ("frost_morning", "cold_soak", "sol", "pad", "cold_soak"),
    ("frost_morning", "afternoon_launch", "sol", "pad", "long_lantern"),
    ("frost_morning", "dawn_launch", "sol", "pad", "long_lantern"),
    ("red_dust", "down", "red_dust", "orbit", "red_dust_lander"),
    ("red_dust", "up", "red_dust", "landed", "red_dust_lander"),
])
def test_each_flight_starts_in_its_system_at_its_time_with_its_rocket(story_id, beat, system, start, design):
    run = run_at(story_id, beat)
    d = sd.StoryDirector(run)
    world = d.build_world()
    flight = d.flight
    assert world.system.name == system and flight.design == design
    assert world.vessel.design.name == text.DESIGN_NAMES[design]
    from game.sim import clock as sim_clock
    assert sim_clock.time_of_day(world.system, world.time) == flight.time
    if start == "pad":
        assert world.on_pad() and world.vessel.landed
    elif start == "orbit":
        assert world.situation() == "orbiting" and world.vessel.body.id == "mars"
    else:
        assert world.vessel.landed and world.vessel.body.id == "mars"
        site = run.story.sites["base"]
        assert abs(wrap_angle(world.vessel.up_angle() - site.angle)) * world.vessel.body.radius < 5.0
    if design == "cold_soak":
        assert world.vessel.fuel_fraction == pytest.approx(missions.MISSION_STARTS["cold_soak"].fuel)


def test_attach_shows_the_story_clock_and_stands_the_report_card_down():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    assert scene.report.enabled is False
    assert scene.report.clock is run.state.clock and scene.report.label == "DAWN IN"
    assert d.phase == "flying" and d.tracker is not None


# ============================================================================ the radio
def test_the_radio_plays_lines_in_turn_and_the_newest_message_wins():
    radio = sd.Radio()
    a = [sd.RadioLine("TALLOW", "Tallow", None, "one", 1.0), sd.RadioLine("TALLOW", "Tallow", None, "two", 1.0)]
    radio.play(a)
    assert radio.line.text == "one"
    radio.update(1.01)
    assert radio.line.text == "two"
    radio.play([sd.RadioLine("GAUGE", "Gauge", None, "urgent", 2.0)])
    assert radio.line.text == "two" and radio.left <= sd.RADIO_CUT_S
    radio.update(sd.RADIO_CUT_S + 0.01)
    assert radio.line.text == "urgent"
    radio.update(2.01)
    assert radio.line is None


def test_radio_knots_play_on_the_runs_state():
    run = run_at("frost_morning", "dawn_launch")
    d = sd.StoryDirector(run)
    lines = d.radio_lines("radio_abort_missed")
    assert lines and run.state.get("abort_misses") == 1
    assert all(len(line.text) <= story_tuning.RADIO_LINE_MAX_CHARS for line in lines)
    assert lines[0].name == text.CAST_NAMES["frost_morning"][lines[0].speaker]
    d.radio_lines("radio_abort_missed")
    assert run.state.get("abort_misses") == 2           # the second miss reaches the plainer hint


# ============================================================================ Frost Morning
def cold_soak_pilot(scene, d):
    v = scene.world.vessel
    if v.landed and d.liftoff_time is None:
        scene.throttle = 1.0
    elif d.liftoff_time is not None and scene.world.chute_state() == "packed":
        scene.world.deploy_parachutes()


def test_the_cold_soak_flown_home_earns_the_stiff_seal_and_goes_to_the_meeting():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    left = fly(d, scene, 70.0, cold_soak_pilot)
    assert left, f"still flying: {d.phase} {d.tracker.done}"
    assert d.outcome == "done" and run.state.has_evidence("stiff_seal")
    assert d.next_beat.id == "meeting"
    assert run.state.clock.spent > 20.0                                 # sim seconds were spent in flight ...
    assert run.state.elapsed > run.state.clock.spent + 20.0             # ... the meeting's talk is run time only
    heard = [line.text for line in d.radio.heard]
    assert any("Straight up" in t for t in heard)


def test_the_cold_soak_is_taught_a_step_at_a_time_and_its_radio_fits_between_the_steps():
    """The Cold Booster Joint Test flown straight up: each step ticks in turn, each radio line has said its
    piece before the next step's line cuts it (a ticked step with its own call-out cuts the radio at once),
    and the pressure pulse is heard before the canopy opens."""
    from game.scenes import story_overlay as so
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    assert [o.id for o in d.flight.objectives] == ["light", "above_air", "soak", "chute", "home"]
    assert so.step_callout(d)[:2] == (1, text.CALLOUTS["light"])               # Space, on the pad
    ticked: dict[str, float] = {}
    plates: dict[str, tuple] = {}
    real_on_event = d._on_story_event

    def watch(se):
        if se.kind == "objective_done":
            ticked[se.objective] = scene.world.time
        real_on_event(se)
    d._on_story_event = watch

    def pilot(scene, d):
        step = d.step_in_hand()
        if step is not None and step.id not in plates:
            plates[step.id] = so.step_callout(d)
        if scene.world.vessel.landed and d.liftoff_time is None:
            scene.throttle = 1.0                                               # Space
        elif step is not None and step.id == "chute" and scene.world.chute_state() == "packed":
            scene.world.deploy_parachutes()                                    # C, once its plate shows it
    assert fly(d, scene, 70.0, pilot) and d.outcome == "done" and run.state.has_evidence("stiff_seal")
    assert list(ticked) == ["light", "above_air", "soak", "chute", "home"]
    assert plates["above_air"][1][0] is None and plates["soak"][1] == (None, text.CALLOUT_WAITS["soak"])
    assert plates["above_air"][1][1] == "Up past 140 m" and plates["chute"][1] == text.CALLOUTS["chute"]
    soak = ticked["soak"] - ticked["above_air"]
    assert soak == pytest.approx(story_tuning.SOAK_S, abs=0.05)
    seconds = {k: sum(line.seconds for line in d.radio_lines(k))
               for k in ("radio_liftoff", "radio_above_air", "radio_pressure_pulse")}
    assert seconds["radio_liftoff"] <= ticked["above_air"] - ticked["light"] + 0.1
    assert seconds["radio_above_air"] <= soak + 0.1
    assert seconds["radio_pressure_pulse"] <= ticked["chute"] - ticked["soak"]
    heard = [line.text for line in d.radio.heard]
    assert any("past the seal" in t for t in heard)


def test_dawn_coming_during_the_cold_soak_cuts_it_short_to_too_late():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    run.state.clock.left = 1.0
    assert fly(d, scene, 10.0)
    assert d.outcome == "interrupted" and d.next_beat.id == "too_late"
    assert not run.state.has_evidence("stiff_seal")


def test_a_failed_cold_soak_offers_a_retry_and_a_way_on_without_it():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)

    def crash(scene, d):                                # full throttle, no parachute: a lob, then a puff
        if scene.world.vessel.landed and d.liftoff_time is None:
            scene.throttle = 1.0
    fly_until(d, scene, lambda d: d.phase == "failed", 90.0, crash)
    assert d.fail_reason == "crashed" and d.timer < sd.FAIL_CARD_AFTER_S
    assert d.fail_hint == text.QUEST_FAIL_HINTS["cold_soak"]["crashed:chute"]     # worded for the step in hand
    assert press(d, pygame.K_r)                         # too soon: the card is not up yet, the key is kept
    d.timer = sd.FAIL_CARD_AFTER_S
    assert d.card_up
    assert press(d, pygame.K_r)
    assert d.phase == "flying" and d.attempts == 2 and scene.restarts == 1
    assert scene.world.on_pad() and scene.world.vessel.fuel_fraction == pytest.approx(
        missions.MISSION_STARTS["cold_soak"].fuel)
    fly_until(d, scene, lambda d: d.phase == "failed", 90.0, crash)
    d.timer = sd.FAIL_CARD_AFTER_S
    assert press(d, sd.SKIP_KEYS[0])
    assert fly(d, scene, 0.1)
    assert d.outcome == "skipped" and d.next_beat.id == "meeting" and not run.state.has_evidence("stiff_seal")


def test_the_afternoon_launch_is_watched_after_a_countdown():
    run = run_at("frost_morning", "afternoon_launch")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    assert d.watched and d.phase == "countdown" and scene.hints_on is False
    assert press(d, pygame.K_SPACE) and press(d, pygame.K_d) and press(d, pygame.K_b)
    state = HudState()
    d.fill_hud(state)
    assert state.clock_label == sd.COUNTDOWN_LABEL and state.clock_text == "00:05"
    assert fly(d, scene, 60.0)
    assert d.outcome == "done" and d.next_beat.id == "ending_held"


def abort_pilot(miss_first: bool):
    def pilot(scene, d):
        if d.leak_time is None or (miss_first and d.attempts == 1):
            return
        world = scene.world
        if world.escape_ready() and world.time - d.leak_time > 0.8:
            world.fire_escape()
            scene.autopilot = None
        elif not world.escape_ready() and world.chute_state() == "packed" and world.time - d.leak_time > 2.0:
            world.deploy_parachutes()
    return pilot


def test_the_dawn_launch_leaks_and_a_missed_abort_goes_back_ten_seconds_before_liftoff():
    run = run_at("frost_morning", "dawn_launch")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    assert d.crewed and not d.watched and d.phase == "countdown" and d.countdown == sd.COUNTDOWN_S
    pilot = abort_pilot(miss_first=True)
    fly(d, scene, sd.COUNTDOWN_S + 4.0, pilot)
    assert d.liftoff_time is not None and d.leak_time is not None
    assert d.leak_time - d.liftoff_time == pytest.approx(story_tuning.SEAL_LEAK_AFTER_LIFTOFF_S, abs=0.05)
    state = HudState()
    d.fill_hud(state)
    assert state.clock_label == "T+"
    fly_until(d, scene, lambda d: d.phase == "failed", 4.0, pilot)
    assert d.fail_reason == "missed"
    while d.phase == "failed":                          # the hint card, then back to T-10 by itself
        assert fly(d, scene, DT, pilot) is False
    assert d.attempts == 2 and d.phase == "countdown"
    assert d.countdown == pytest.approx(story_tuning.RETRY_REWIND_S, abs=0.05)
    assert fly(d, scene, 90.0, pilot)
    assert d.outcome == "done" and d.next_beat.id == "ending_pulled_away"


def test_the_abort_window_shows_on_the_clock_decal_while_it_is_open():
    run = run_at("frost_morning", "dawn_launch")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    fly(d, scene, sd.COUNTDOWN_S + story_tuning.SEAL_LEAK_AFTER_LIFTOFF_S + 0.6)
    left = d.abort_left()
    assert left is not None and 0.0 < left <= story_tuning.ABORT_WINDOW_S
    state = HudState()
    d.fill_hud(state)
    assert state.clock_state == "danger" and state.show_hints is False


# ============================================================================ Red Dust
def test_red_dust_down_starts_on_retrograde_and_a_landing_is_kept_for_the_climb_home():
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    v = scene.world.vessel
    assert v.sas_mode == "retrograde" and d.storm is not None
    lead = missions.MISSION_STARTS["red_dust_lander"].burn_lead_deg
    from game.sim.autopilot import LandingAutopilot

    step = {"burn": False, "cut": False}

    def pilot(scene, d):                                # burn when the base is ahead, then the landing autopilot
        w = scene.world
        ahead = math.degrees(wrap_angle(w.system.pad_angle - w.vessel.up_angle()))
        if not step["burn"] and ahead <= lead:
            step["burn"] = True
            scene.throttle = 1.0
        elif step["burn"] and not step["cut"] and w.vessel.horizontal_speed() < missions.LANDING_HANDOVER_SPEED:
            step["cut"] = True
            scene.throttle = 0.0
            scene.autopilot = LandingAutopilot(w)
            scene.autopilot.phase = "fall"
    assert fly(d, scene, 120.0, pilot)
    assert d.outcome == "done" and d.next_beat.id == "boarding" and run.kept_world is scene.world
    assert run.beat.id == "up"                          # boarding was read with no screen (no story scene here)
    dry = scene.world.vessel.mass
    up = sd.StoryDirector(run)
    climb = FakeScene(up)
    assert climb.world is scene.world and run.kept_world is None and climb.world.vessel.landed
    v = climb.world.vessel
    carried = run.story.quests["up"].flight.loadouts_for(run.state.values())
    expected_cargo = sd.CREW_BOARDING["up"] * missions.CREW_MASS_KG + (
        story_tuning.ROCK_MASS_KG if run.state.get("took_rock") > 0 else 0.0
    ) + sum(lo.cargo_kg for lo in carried)
    assert run.state.get("took_rock") == 1              # boarding's default first choice takes Pip's rock
    assert [lo.cargo_kg for lo in carried] == [story_tuning.ENGINE_KG]    # ... and its cargo, Juno's engine
    assert v.cargo_mass == pytest.approx(expected_cargo) and v.mass > dry
    # the base tops the tanks up and the engine is off, so the climb is the climb R would give
    assert v.fuel_fraction == pytest.approx(story_tuning.CLIMB_FUEL) == pytest.approx(up.start_fuel)
    assert v.input_throttle == 0.0 and v.sas_mode == "hold"


def test_the_storm_reaches_the_base_when_the_clock_runs_out_and_that_is_the_snug_ending():
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    storm = d.storm
    clock = run.state.clock
    fly(d, scene, 0.5)
    far = abs(wrap_angle(storm.front_angle() - storm.site_angle))
    clock.left = 1.0
    assert fly(d, scene, 10.0)
    assert abs(wrap_angle(storm.front_angle() - storm.site_angle)) < 1e-6 < far
    assert d.outcome == "interrupted" and d.next_beat.id == "ending_snug"
    assert any("storm" in line.text.lower() for line in d.radio.heard)


# ============================================================================ the run
def test_a_whole_story_can_be_walked_with_no_screen_and_is_saved_after_every_beat():
    app = FakeApp()
    run = start_story(app, "red_dust")
    assert app.session.story is run and run.beat.id == "down"          # the call was read with no screen
    assert app.switched[-1][0] == "flight" and app.switched[-1][1]["director"].beat.id == "down"
    saved = app.session.story_progress()
    assert saved.current is not None and saved.current.beat == "down"
    assert run.state.elapsed > 0.0


def test_story_flights_fly_in_a_sandbox_session():
    app = FakeApp()
    app.session.awake = {"awake": ["moon"]}
    run = StoryFlow(app, engine.start("frost_morning"))
    assert run.session is not app.session
    assert run.session.title_shown and run.session.seen_opening
    assert run.session.awake == {"awake": ["moon"]} and run.session.store.persistent is False


def test_keys_the_story_keeps_from_the_flight_controls():
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    FakeScene(d)
    assert press(d, pygame.K_b)                         # no workshop in a story
    assert not press(d, pygame.K_w) and not press(d, pygame.K_m)
    assert d.on_escape() is False                       # Esc is the App's: it offers the menu


def test_rumble_and_exhaust_measure_air_against_earth_on_every_world():
    from game.scenes import flight
    from game.sim import generate_system
    earth = generate_system(config.DEFAULT_SEED).home
    mars = generate_system(config.DEFAULT_SEED, system="red_dust").home
    assert earth.id == "earth" and flight.AIR_REFERENCE == pytest.approx(earth.atmosphere_density0)
    assert mars.atmosphere_density0 / flight.AIR_REFERENCE < 0.2


def test_a_story_flight_says_only_the_answers_to_the_players_own_keys():
    """Free flight's narration ("Back on the pad", "the autopilot has done its bit", crash lines) stays quiet in
    a story: the radio, the objectives and the hint card tell it. Nothing at all while the flight is over."""
    from game.content import strings
    from game.scenes.flight_effects import say

    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    scene.director = d
    for topic, line in (("landed", strings.LANDED_PAD), ("autopilot", strings.AUTOPILOT_DONE),
                        ("crash", strings.CRASH_HINT), ("liftoff", strings.LIFTOFF), ("restart", strings.RESTART),
                        ("chute_open", strings.CHUTE_RESULT["open"]), ("awaken", "Mars is awake")):
        say(scene, topic, line)
    assert scene.hud.toasts == []
    say(scene, "warp", strings.WARP_SLOWEST)
    say(scene, "chute_armed", strings.CHUTE_RESULT["armed"])
    assert scene.hud.toasts == [strings.WARP_SLOWEST, strings.CHUTE_RESULT["armed"]]
    d.phase = "leaving"
    say(scene, "warp", strings.WARP_SLOWEST)
    assert len(scene.hud.toasts) == 2
    free = FakeHud()                                    # free flight: every topic is said
    say(type("Free", (), {"hud": free, "director": None})(), "landed", strings.LANDED_PAD)
    assert free.toasts == [strings.LANDED_PAD]


def test_the_hint_card_clears_the_toasts():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    scene.hud.toast("Steering help: hold this heading.")

    def crash(scene, d):
        if scene.world.vessel.landed and d.liftoff_time is None:
            scene.throttle = 1.0
    fly_until(d, scene, lambda d: d.phase == "failed", 90.0, crash)
    assert scene.hud.toasts == []


@pytest.mark.parametrize("story_id, beat, wanted", [
    ("frost_morning", "cold_soak", False),              # on the pad: its own step plate shows Space instead
    ("red_dust", "up", False),                          # standing at the base: its own plate shows Z instead
    ("red_dust", "hop", True),                          # standing where the descent came down: no plate of its own
    ("red_dust", "down", False),                        # from orbit: never, nor once it has landed
    ("frost_morning", "afternoon_launch", False),       # the crew fly
    ("frost_morning", "dawn_launch", False),
])
def test_the_space_call_out_only_where_lighting_the_engine_is_the_next_step(story_id, beat, wanted):
    run = run_at(story_id, beat)
    if beat in ("up", "hop"):
        down = sd.StoryDirector(run_at("red_dust", "down"))
        world = down.build_world()
        world.place_landed("mars", run.story.sites["base"].angle)
        run.kept_world = world
    d = sd.StoryDirector(run)
    FakeScene(d)
    if d.phase == "countdown":
        d.phase = "flying"
    assert d.wants_opening_hint() is wanted
    d.phase = "leaving"
    assert d.wants_opening_hint() is False


# ============================================================================ 2026-11-28 playtest fixes
def test_the_climb_home_starts_on_hold_with_full_tanks_and_lifts_off_upright():
    """The descent's retrograde steering help flipped the lander nose-down at liftoff; a clumsy landing's
    last few litres made orbit impossible. The climb now starts as R would start it."""
    run = run_at("red_dust", "up")
    world = sd.StoryDirector(run_at("red_dust", "down")).build_world()
    world.place_landed("mars", run.story.sites["base"].angle)
    v = world.vessel
    v.set_fuel_fraction(0.04)
    v.sas_mode, v.input_throttle = "retrograde", 0.08
    run.kept_world = world
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    assert scene.world is world and v.sas_mode == "hold" and v.input_throttle == 0.0
    assert v.fuel_fraction == pytest.approx(story_tuning.CLIMB_FUEL)
    d.retry()                                           # R gives the same climb
    assert scene.world.vessel.fuel_fraction == pytest.approx(story_tuning.CLIMB_FUEL)
    v = scene.world.vessel
    assert v.landed and v.sas_mode == "hold"
    scene.throttle = 1.0
    fly(d, scene, 4.0)
    assert not v.landed and v.altitude() > 10.0
    assert abs(math.degrees(wrap_angle(v.angle - v.up_angle()))) < 5.0


def test_taking_pips_rock_adds_its_mass_to_the_climb_home_and_keeps_it_on_retry():
    crew_kg = 3 * missions.CREW_MASS_KG

    run_no_rock = run_at("red_dust", "up")
    d_no_rock = sd.StoryDirector(run_no_rock)
    scene_no_rock = FakeScene(d_no_rock)
    base_mass = scene_no_rock.world.vessel.mass
    assert scene_no_rock.world.vessel.cargo_mass == pytest.approx(crew_kg)

    run_rock = run_at("red_dust", "up")
    run_rock.state.set("took_rock", 1)
    d_rock = sd.StoryDirector(run_rock)
    scene_rock = FakeScene(d_rock)
    assert scene_rock.world.vessel.cargo_mass == pytest.approx(crew_kg + story_tuning.ROCK_MASS_KG)
    assert scene_rock.world.vessel.mass == pytest.approx(base_mass + story_tuning.ROCK_MASS_KG)
    d_rock.retry()
    assert scene_rock.world.vessel.cargo_mass == pytest.approx(crew_kg + story_tuning.ROCK_MASS_KG)


def test_coming_to_rest_on_retrograde_switches_the_steering_help_to_hold():
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    w = scene.world
    w.place_landed("mars", run.story.sites["base"].angle + 1.0)      # far from the base: off target
    w.vessel.sas_mode = "retrograde"
    from game.sim.events import SimEvent
    d.update(DT, DT, [SimEvent("landed", w.time, {"body": "mars", "angle": w.vessel.up_angle()})])
    assert w.vessel.sas_mode == "hold"
    # a soft landing away from the base ends the descent (Beat.on_off_target): the lander is kept for the hop
    assert d.phase == "leaving" and d.outcome == "off_target" and run.kept_world is w


def _drop_on_the_base(scene, run, speed: float, tilt_deg: float) -> None:
    w = scene.world
    v = w.vessel
    w.place_landed("mars", run.story.sites["base"].angle)
    up = v.up_angle()
    r = math.hypot(v.x, v.y) + 6.0
    v.x, v.y = r * math.cos(up), r * math.sin(up)
    v.vx, v.vy = -speed * math.cos(up), -speed * math.sin(up)
    v.angle = up + math.radians(tilt_deg)
    v.landed = False
    v.sas_mode = "off"


def test_a_bump_that_knocks_the_landers_engine_off_is_a_failure_with_r_on_the_card():
    run = run_at("red_dust", "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    _drop_on_the_base(scene, run, 14.0, 50.0)
    fly_until(d, scene, lambda d: d.phase == "failed", 6.0)
    assert d.fail_reason == "part_lost" and d.fail_hint == text.QUEST_FAIL_HINTS["down"]["part_lost"]
    assert "engine_s" not in {p.part_id for p in scene.world.vessel.design.parts}
    d.timer = sd.FAIL_CARD_AFTER_S
    assert press(d, pygame.K_r)
    assert d.phase == "flying" and "engine_s" in {p.part_id for p in scene.world.vessel.design.parts}


def test_a_failure_drops_time_warp_so_the_card_does_not_spend_the_clock():
    run = run_at("frost_morning", "cold_soak")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)

    def lob(scene, d):                                  # full throttle, no parachute: a lob, then a puff
        if scene.world.vessel.landed and d.liftoff_time is None:
            scene.throttle = 1.0
    fly(d, scene, 2.0, lob)
    assert scene.world.set_warp(1)[0] and scene.world.warp > 1.0
    fly_until(d, scene, lambda d: d.phase == "failed", 90.0, lob)
    assert scene.world.warp == 1.0
