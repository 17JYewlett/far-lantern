"""Small rules of the flight scene that can be checked without a window.

The scenes need a GL context to run whole (tools/smoke.py does that, hidden).
The rules below are single methods that only read the World and a few
attributes, so they are called here on stand-in objects: the adrift ending,
the landing aid, the toasts that say "you are leaving", "on course to meet" and
"Space lets it go", the fine throttle, the HUD-hidden note, and what is carried
across a scene change.
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import pygame
import pytest

from game import config
from game.content import strings
from game.content.key_words import keyboard as said_on_keys      # a toast's key words, as the keyboard says them
from game.saves import SaveStore
from game.scenes import flight_controls, hud_feed, tuning
from game.scenes.flight import FlightScene
from game.scenes.flight_controls import FlightControls
from game.scenes.flight_report import FlightReport
from game.scenes.session import Session
from game.sim import starter_designs
from game.sim.system_gen import SYSTEM
from game.ui import HudState

FRAME = 1.0 / 60.0
WORLD_NAMES = {spec.id: spec.name for spec in SYSTEM}      # "moon" -> "the Moon"


def patch(end: str, **more) -> SimpleNamespace:
    """A stand-in TrajectoryPatch: only the fields the rules read."""
    return SimpleNamespace(end=end, next_body_id=more.pop("next_body_id", None), **more)


def thrown(world, body_id: str, altitude: float, speed: float, fuel: float = 0.0):
    """Put the vessel `altitude` metres above a world, moving straight up at `speed` (down if negative)."""
    world.place_in_orbit(body_id, altitude, fuel_fraction=fuel)
    v = world.vessel
    r = v.radius()
    v.vx, v.vy = v.x / r * speed, v.y / r * speed
    world.invalidate_prediction()
    return v


def lost(world, engine_ok: bool, orbits=()) -> bool:
    """FlightReport._is_lost for this world, with a recorder that has seen these orbits."""
    report = SimpleNamespace(scene=SimpleNamespace(world=world), recorder=SimpleNamespace(orbits=set(orbits)))
    return FlightReport._is_lost(report, engine_ok)


# ----------------------------------------------------------------------------
# the adrift ending (FlightReport._is_lost)
# ----------------------------------------------------------------------------
def test_dry_tanks_leaving_the_home_world_is_adrift(make_world):
    world = make_world("Starter")
    v = thrown(world, world.system.home.id, 400.0, 300.0)
    assert world.situation() == "escaping" and v.stages_left == 0
    world.predict = lambda *a, **k: [patch("escape"), patch("closed")]
    assert lost(world, engine_ok=False)
    # a path that meets a world only after the home world has been left is not a plan (it was treated as one)
    world.predict = lambda *a, **k: [patch("escape"), patch("encounter"), patch("escape")]
    assert lost(world, engine_ok=False)
    # nor is flying past a moon with nothing to brake with ...
    world.predict = lambda *a, **k: [patch("encounter", next_body_id="moon"), patch("escape"), patch("escape")]
    assert lost(world, engine_ok=False)
    # ... but arriving at one is: the path hits it, or stays
    for arrival in ("impact", "closed"):
        world.predict = lambda *a, arrival=arrival, **k: [patch("encounter", next_body_id="moon"), patch(arrival)]
        assert not lost(world, engine_ok=False)


def test_an_engine_that_can_still_burn_is_not_adrift_unless_the_player_gave_up(make_world):
    world = make_world("Starter")
    v = thrown(world, world.system.home.id, 400.0, 300.0, fuel=0.2)
    world.predict = lambda *a, **k: [patch("escape"), patch("closed")]
    v.input_throttle = 1.0
    assert not lost(world, engine_ok=True)                  # the throttle is open: still flying
    v.input_throttle = 0.0                                  # obeyed "X cuts the engine", too late to stay
    assert lost(world, engine_ok=True)
    assert not lost(world, engine_ok=True, orbits={"earth"})     # a flight that made orbit is leaving on purpose
    # with fuel left, a moon on the way out is somewhere to brake: a plan
    world.predict = lambda *a, **k: [patch("encounter", next_body_id="moon"), patch("escape"), patch("escape")]
    assert not lost(world, engine_ok=True)
    world.predict = lambda *a, **k: [patch("escape"), patch("encounter"), patch("escape")]
    assert lost(world, engine_ok=True)


def test_adrift_is_only_about_the_home_world_and_a_silent_engine(make_world):
    world = make_world("Starter")
    v = thrown(world, "moon", 300.0, 200.0)
    assert world.situation() == "escaping"
    assert not lost(world, engine_ok=False)                 # leaving a moon: the home world will catch it
    v = thrown(world, world.system.home.id, 400.0, 300.0)
    v.thrust_now = 1000.0
    assert not lost(world, engine_ok=False)                 # something is still burning (a booster, say)
    v.thrust_now = 0.0
    world.place_in_orbit(world.system.home.id, 400.0, fuel_fraction=0.0)
    assert world.situation() == "orbiting" and not lost(world, engine_ok=False)      # dry in orbit is an orbit


def test_a_dry_stage_with_another_waiting_is_not_adrift(make_world):
    world = make_world("Explorer")
    v = thrown(world, world.system.home.id, 400.0, 300.0)
    assert v.stages_left > 0
    v.input_throttle = 1.0
    world.predict = lambda *a, **k: [patch("escape"), patch("closed")]
    assert not lost(world, engine_ok=False)                 # Space is the answer, and the scene says so again


def test_a_dry_lob_whose_top_is_a_minute_away_is_adrift(make_world):
    world = make_world("Starter")
    home = world.system.home
    v = thrown(world, home.id, 400.0, 0.0)
    escape = (2.0 * home.mu / v.radius()) ** 0.5
    v = thrown(world, home.id, 400.0, escape * 0.9)         # very nearly away: a long way up, a long way down
    assert world.situation() == "suborbital"
    first = world.predict()[0]
    assert first.time_to_ap is not None and first.time_to_ap > tuning.REPORT_ADRIFT_LOB_SECONDS
    assert lost(world, engine_ok=False)
    assert not lost(world, engine_ok=True)                  # with fuel it is a plan, however high
    # a small hop is over soon: the crash card will do
    thrown(world, home.id, 400.0, escape * 0.3)
    first = world.predict()[0]
    assert world.situation() == "suborbital"
    assert first.time_to_ap is not None and first.time_to_ap < tuning.REPORT_ADRIFT_LOB_SECONDS
    assert not lost(world, engine_ok=False)
    # and on the way down there is nothing left to wait for but the ground
    thrown(world, home.id, 400.0, -escape * 0.5)
    assert world.situation() == "suborbital" and not lost(world, engine_ok=False)


def test_the_adrift_card_waits_a_few_seconds_and_comes_once():
    shown = []
    report = SimpleNamespace(_adrift_told=False, enabled=True, _adrift=0.0, report=None,
                             scene=SimpleNamespace(world=SimpleNamespace(time=42.0)),
                             recorder=SimpleNamespace(mark_adrift=shown.append),
                             _is_lost=lambda engine_ok: True, _make=lambda: {"kind": "adrift"},
                             _prepare=lambda: None, _show=lambda: shown.append("card"))
    frames = int(tuning.REPORT_ADRIFT_SECONDS / FRAME)
    for _ in range(frames - 2):
        FlightReport._watch_adrift(report, FRAME, False)
    assert shown == []
    for _ in range(4):
        FlightReport._watch_adrift(report, FRAME, False)
    assert shown == [42.0, "card"] and report._adrift_told
    # a moment of not being lost starts the count again
    report._adrift_told, report._adrift = False, 3.0
    report._is_lost = lambda engine_ok: False
    FlightReport._watch_adrift(report, FRAME, False)
    assert report._adrift == 0.0
    # switched off (config.FLIGHT_REPORT): never
    report.enabled, report._is_lost, report._adrift = False, (lambda engine_ok: True), 99.0
    FlightReport._watch_adrift(report, FRAME, False)
    assert shown == [42.0, "card"]


# ----------------------------------------------------------------------------
# the first liftoff saves the rocket (FlightReport._on_liftoff)
# ----------------------------------------------------------------------------
def liftoff(session: Session) -> None:
    design = session.current_design()
    report = SimpleNamespace(flight_no=0, _open=False, phase="idle", report=None,
                             scene=SimpleNamespace(session=session, design=design),
                             words=SimpleNamespace(liftoff=lambda: None))      # the goal's toast: flight_goals.py
    report._number = lambda: setattr(report, "flight_no", session.logbook.begin_flight())
    FlightReport._on_liftoff(report)
    assert report.flight_no == 1 and report._open


def test_the_first_liftoff_writes_the_rocket_and_that_it_has_flown(tmp_path):
    session = Session.start(SaveStore(tmp_path), seed=4)
    liftoff(session)
    saved = json.loads((tmp_path / "last_design.json").read_text())
    assert saved["name"]["base"] == session.name.base and saved["name"]["flown"] == session.design.signature()
    assert json.loads((tmp_path / "progress.json").read_text())["seen_opening"] is True
    again = Session.start(SaveStore(tmp_path), seed=77)
    assert again.name.full == session.name.full              # the rocket on the first card keeps its name


def test_the_liftoff_of_a_borrowed_rocket_leaves_the_saved_one_alone(tmp_path):
    session = Session.start(SaveStore(tmp_path), seed=4)
    own = starter_designs()["Hopper"]
    session.adopt(own)
    before = (tmp_path / "last_design.json").read_text()
    session.adopt(starter_designs()["Explorer"], save=False)        # FlightScene.enter for `--preset moon` ...
    session.borrowed = True                                         # ... which then marks it
    liftoff(session)
    assert (tmp_path / "last_design.json").read_text() == before


# ----------------------------------------------------------------------------
# the landing aid (hud_feed.fill_hud)
# ----------------------------------------------------------------------------
def test_the_landing_aid_shows_on_a_direct_arrival_at_a_moon(make_world):
    """Falling onto the Moon faster than its escape speed is "escaping" to the sim, all the way to the ground."""
    world = make_world("Hopper")
    thrown(world, "moon", 200.0, -40.0)
    state = hud_feed.fill_hud(HudState(), world)
    assert world.situation() == "escaping" and state.vertical_speed < 0.0
    assert state.landing_aid
    thrown(world, "moon", 200.0, 40.0)                       # the same speed, going away
    assert world.situation() == "escaping"
    assert not hud_feed.fill_hud(HudState(), world).landing_aid


def test_the_landing_aid_knows_a_parachute_makes_a_faster_touchdown_safe(make_world, monkeypatch):
    """The ruler and the flame must not cry danger at a speed World._on_contact calls safe."""
    world = make_world("Starter")
    legs = world.vessel.has_legs()
    plain = config.SAFE_LANDING_SPEED if legs else config.SAFE_LANDING_SPEED_NO_LEGS
    assert hud_feed.safe_landing_speed(world) == plain
    monkeypatch.setattr(world, "chute_open", lambda: True)
    assert hud_feed.safe_landing_speed(world) == max(plain, config.SAFE_LANDING_SPEED_CHUTE)


# ----------------------------------------------------------------------------
# toasts raised by the scene itself
# ----------------------------------------------------------------------------
class Said:
    """Collects hud.toast and audio.play calls."""

    def __init__(self) -> None:
        self.toasts: list[tuple[str, str]] = []
        self.sounds: list[str] = []

    def toast(self, text: str, kind: str = "info", seconds: float = 3.0) -> None:
        self.toasts.append((text, kind))

    def play(self, name: str, *args) -> None:
        self.sounds.append(name)


def flight_stub(patches, situation: str = "escaping", **vessel):
    said = Said()
    home = SimpleNamespace(name="Earth")
    fields = dict(landed=False, destroyed=False, throttle=1.0, input_throttle=1.0, thrust_now=0.0, body=home,
                  stages_left=0, stage_fuel=0.0)
    fields.update(vessel)
    world = SimpleNamespace(vessel=SimpleNamespace(**fields), situation=lambda: situation, predict=lambda: patches)
    system = SimpleNamespace(home=home, get=lambda body_id: SimpleNamespace(name=WORLD_NAMES[body_id]))
    scene = SimpleNamespace(world=world, system=system, hud=said, audio=said, report=SimpleNamespace(busy=False),
                            _warned_escape=False, _met=set(), _stage_wait=0.0)
    return scene, said


def test_the_leaving_for_good_warning_looks_only_at_the_path_round_the_home_world():
    scene, said = flight_stub([patch("escape"), patch("encounter"), patch("escape")])
    FlightScene._escape_hint(scene)
    FlightScene._escape_hint(scene)
    assert said.toasts == [(said_on_keys(strings.ESCAPING.format(body="Earth")), "warn")]      # once
    scene, said = flight_stub([patch("encounter", next_body_id="moon"), patch("escape")])
    FlightScene._escape_hint(scene)
    assert said.toasts == [] and not scene._warned_escape                      # on the way to a moon


def test_a_burn_that_finds_a_moon_says_so_once_per_moon():
    scene, said = flight_stub([patch("encounter", next_body_id="moon"), patch("escape")], "orbiting", throttle=0.18)
    for _ in range(5):
        FlightScene._meet_hint(scene)
    assert said.toasts == [(said_on_keys(strings.MEET_AHEAD.format(body="the Moon")), "good")] and said.sounds == ["toast"]
    scene.world.predict = lambda: [patch("encounter", next_body_id="mars")]
    FlightScene._meet_hint(scene)
    assert len(said.toasts) == 2 and "Mars" in said.toasts[1][0]
    # coasting past a moon is not news, and neither is a path that meets nothing
    scene, said = flight_stub([patch("encounter", next_body_id="moon")], "orbiting", throttle=0.0)
    FlightScene._meet_hint(scene)
    scene, quiet = flight_stub([patch("escape")], "orbiting", throttle=1.0)
    FlightScene._meet_hint(scene)
    assert said.toasts == [] and quiet.toasts == []
    # a climb from the pad whose high point sweeps past a moon on its way out is not a transfer
    for situation in ("flying", "suborbital", "escaping"):
        scene, climb = flight_stub([patch("encounter", next_body_id="moon"), patch("escape")], situation)
        FlightScene._meet_hint(scene)
        assert climb.toasts == [] and not scene._met, situation


def test_a_dry_stage_carried_with_the_throttle_open_is_mentioned_again():
    scene, said = flight_stub([], stages_left=1)
    seconds = 3.0 * tuning.STAGE_REMINDER_SECONDS + 1.0
    for _ in range(int(seconds / FRAME)):
        FlightScene._stage_reminder(scene, FRAME)
    assert said.toasts == [(said_on_keys(strings.FUEL_OUT_STAGE), "warn")] * 3
    for change in (dict(input_throttle=0.0), dict(stages_left=0), dict(stage_fuel=10.0), dict(thrust_now=5.0),
                   dict(landed=True), dict(destroyed=True)):
        scene, said = flight_stub([], **{"stages_left": 1, **change})
        for _ in range(int(seconds / FRAME)):
            FlightScene._stage_reminder(scene, FRAME)
        assert said.toasts == [], change
    scene, said = flight_stub([], stages_left=1)
    scene.report.busy = True                                # a card is up: it has the floor
    for _ in range(int(seconds / FRAME)):
        FlightScene._stage_reminder(scene, FRAME)
    assert said.toasts == []


# ----------------------------------------------------------------------------
# controls
# ----------------------------------------------------------------------------
class Held:
    """Stands in for pygame.key.get_pressed()."""

    def __init__(self, *keys: int) -> None:
        self.keys = set(keys)

    def __getitem__(self, key: int) -> bool:
        return key in self.keys


def controls_stub(throttle: float = 0.0):
    hud = SimpleNamespace(clear_toasts=lambda: None)
    scene = SimpleNamespace(throttle=throttle, steer=0.0, cam=SimpleNamespace(zoom_input=0.0), hud=hud,
                            hud_visible=True, hud_note=0.0, world=SimpleNamespace(vessel=SimpleNamespace()))
    return scene, FlightControls(scene)


def test_w_and_s_are_gentle_near_zero_throttle(monkeypatch):
    scene, controls = controls_stub()
    monkeypatch.setattr(flight_controls.pygame.key, "get_pressed", lambda: Held(pygame.K_w))
    for _ in range(6):
        controls.update(FRAME)
    assert scene.throttle == pytest.approx(6 * tuning.THROTTLE_RATE * tuning.THROTTLE_FINE_FLOOR * FRAME)
    assert scene.throttle < 0.02                            # a tenth of a second of W is not a whole moon hover
    frames = 6
    while scene.throttle < 1.0 and frames < 1000:
        controls.update(FRAME)
        frames += 1
    assert scene.throttle == 1.0 and 2.0 < frames * FRAME < 5.0     # ... and full power is still a few seconds away
    monkeypatch.setattr(flight_controls.pygame.key, "get_pressed", lambda: Held(pygame.K_s))
    controls.update(FRAME)
    assert scene.throttle == pytest.approx(1.0 - tuning.THROTTLE_RATE * FRAME)   # at full throttle: the old rate
    frames = 0
    while scene.throttle > 0.0 and frames < 1000:
        controls.update(FRAME)
        frames += 1
    assert scene.throttle == 0.0 and frames < 1000          # S always reaches engine off
    monkeypatch.setattr(flight_controls.pygame.key, "get_pressed", lambda: Held(pygame.K_w, pygame.K_s))
    controls.update(FRAME)
    assert scene.throttle == 0.0                            # both held: nothing


def test_hiding_the_hud_leaves_a_note_that_says_how_to_get_it_back():
    scene, controls = controls_stub()
    controls.key_down(pygame.K_h)
    assert not scene.hud_visible and scene.hud_note == tuning.HUD_HIDDEN_NOTE_SECONDS > 0.0
    assert "H brings it back" in said_on_keys(strings.HUD_HIDDEN)
    controls.key_down(pygame.K_h)
    assert scene.hud_visible and scene.hud_note == 0.0


def test_the_key_hints_say_how_to_hide_them_and_find_them_again():
    for hints in (strings.HINTS_PAD, strings.HINTS_FLIGHT, strings.HINTS_LANDED, strings.HINTS_CRASHED):
        assert any(key == "K" for key, _ in hints)          # K, not F1: on a Mac F1 dims the screen
    assert tuning.HINT_FLIGHTS >= 2                         # one flight can be over in eighteen seconds


def hints_stub(**fields):
    """A stand-in FlightScene for the key-hint rules (FlightScene._hints_showing and toggle_hints)."""
    scene = SimpleNamespace(hints_on=True, hints_pinned=False, hint_clock=0.0, cam=SimpleNamespace(map_mode=False),
                            report=SimpleNamespace(showing=False), _opening=lambda: False,
                            world=SimpleNamespace(vessel=None))
    for name, value in fields.items():
        setattr(scene, name, value)
    scene._hints_showing = lambda: FlightScene._hints_showing(scene)
    scene.toggle_hints = lambda: FlightScene.toggle_hints(scene)
    return scene


def test_the_key_hints_fold_away_after_liftoff_and_never_cover_the_map_or_the_card():
    scene = hints_stub()
    assert FlightScene._hints_showing(scene)                 # on the pad, and just after liftoff
    scene.hint_clock = tuning.HINT_FOLD_SECONDS + 0.1
    assert not FlightScene._hints_showing(scene)             # folded away: the world has the view back
    for change in (dict(cam=SimpleNamespace(map_mode=True)), dict(report=SimpleNamespace(showing=True)),
                   dict(_opening=lambda: True), dict(hints_on=False)):
        assert not FlightScene._hints_showing(hints_stub(**change)), change


@pytest.mark.parametrize("key", [pygame.K_k, pygame.K_F1])     # K on the strip; F1 still works
def test_k_brings_the_key_hints_back_to_stay_and_hides_them_again(key):
    scene = hints_stub(hint_clock=tuning.HINT_FOLD_SECONDS + 5.0, cam=SimpleNamespace(map_mode=True))
    assert not FlightScene._hints_showing(scene)
    FlightControls(scene).key_down(key)
    assert scene.hints_on and scene.hints_pinned and FlightScene._hints_showing(scene)   # asked for: the map too
    scene.report.showing = True
    assert not FlightScene._hints_showing(scene)             # ... but never over the flight card
    scene.report.showing = False
    FlightControls(scene).key_down(key)
    assert not scene.hints_on and not FlightScene._hints_showing(scene)


def test_k_during_the_opening_call_out_hides_it_and_pins_nothing():
    scene = hints_stub()
    scene._opening = lambda: scene.hints_on                  # the Space call-out is up while the hints are on
    FlightScene.toggle_hints(scene)
    assert not scene.hints_on and not scene.hints_pinned


def test_f1_after_a_crash_puts_the_crash_keys_away_and_back():
    scene = SimpleNamespace(world=SimpleNamespace(vessel=SimpleNamespace(destroyed=True)), crash_keys_hidden=False,
                            hints_on=False, hints_pinned=False)
    FlightScene.toggle_hints(scene)
    assert scene.crash_keys_hidden and not scene.hints_on      # the crash keys go; the flight keys are untouched
    FlightScene.toggle_hints(scene)
    assert not scene.crash_keys_hidden

def test_a_story_decides_whether_the_space_call_out_is_the_next_step(make_world):
    world = make_world("Starter")
    director = SimpleNamespace(wants_opening_hint=lambda: False)
    scene = SimpleNamespace(director=director, hints_on=True, liftoffs=0, autopilot=None, throttle=0.0,
                            report=SimpleNamespace(busy=False), world=world)
    assert world.on_pad() and world.vessel.landed
    assert not FlightScene._opening(scene)                   # landed at the end of a flight: not "light the engine"
    director.wants_opening_hint = lambda: True
    assert FlightScene._opening(scene)
    scene.director = None
    assert FlightScene._opening(scene)                       # free flight: the cold open's call-out


def test_the_air_tag_shows_only_while_flying_through_the_air(make_world):
    world = make_world("Starter")
    assert world.vessel.landed
    assert not hud_feed.fill_hud(HudState(), world).in_atmosphere       # "Landed", not "Landed ATMOSPHERE"
    home = world.system.home
    thrown(world, home.id, 0.5 * home.atmosphere_height, 20.0)
    assert hud_feed.fill_hud(HudState(), world).in_atmosphere


# ----------------------------------------------------------------------------
# scene changes
# ----------------------------------------------------------------------------
def test_going_to_the_workshop_keeps_the_solar_system_seed():
    asked = {}
    app = SimpleNamespace(has_scene=lambda name: True, switch=lambda name, **kwargs: asked.update(kwargs, scene=name))
    scene = SimpleNamespace(app=app, design="the rocket", system=SimpleNamespace(seed=11))
    FlightScene.to_workshop(scene)
    assert asked == {"scene": "build", "design": "the rocket", "from_flight": True, "seed": 11}


def test_a_climb_burning_past_a_good_high_point_is_told_to_cut_and_burn_flat_once():
    """2026-11-28 playtest: a first-timer at full throttle went from a 1 km high point to escape in about 2 s
    with nothing on screen saying when to stop."""
    home = SimpleNamespace(name="Earth", low_orbit_altitude=196.0)
    for ap, situation, throttle, wanted in ((150.0, "flying", 1.0, False), (500.0, "flying", 1.0, True),
                                            (500.0, "suborbital", 0.0, False), (500.0, "orbiting", 1.0, False)):
        scene, said = flight_stub([], situation, throttle=throttle, body=home)
        scene.system.home = home
        scene.world.apsides = lambda ap=ap: (ap, -900.0)
        scene._warned_high = False
        FlightScene._high_enough_hint(scene)
        FlightScene._high_enough_hint(scene)
        assert said.toasts == ([(said_on_keys(strings.HIGH_ENOUGH), "info")] if wanted else []), (ap, situation, throttle)


def test_the_orbit_and_adrift_hints_agree_on_how_to_make_an_orbit():
    goal, adrift = said_on_keys(strings.GOAL_HINTS["orbit"]), said_on_keys(strings.REPORT_CRASH["adrift"]["hint"].format())
    for hint in (goal, adrift):
        assert "X" in hint and "flat at the top" in hint and "lean over later" not in hint
