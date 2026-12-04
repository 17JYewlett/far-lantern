"""Be Fast in free flight: the goals, the clock, the candle, the bests and the card (game/content/goals.py).

The goals are checked against a real World flown by the sim's own autopilots,
so a retuned sim that makes a par unfair fails here. Headless: no pygame
except the one HudState test, which imports the scenes' glue inside the test.
"""
from __future__ import annotations

import json
import math

import pytest

from game import config
from game.content import Discoveries, FlightSummary, LanternFlame, LanternInput, build_report, strings, tuning
from game.content import goals as G
from game.content.lantern import candle_for_countdown, candle_for_par, flame_scale, wick_fraction
from game.content.logbook import Records
from game.saves import SaveStore
from game.scenes.session import Session
from game.sim import World, autopilot, generate_system, starter_designs
from game.sim.autopilot import GravityTurnAutopilot, LandingAutopilot
from game.sim.interplanetary import fly_interplanetary

DT = config.PHYSICS_DT


def feed(world: World, tracker: G.GoalTracker, discoveries: Discoveries | None = None) -> list[G.GoalResult]:
    """Hand the world's events to the tracker as the flight scene does: the hook first, then the tracker."""
    met: list[G.GoalResult] = []
    for event in world.drain_events():
        for found in (discoveries.on_event(event) if discoveries is not None else []):
            met += tracker.note_woke(found.body_id)
        met += tracker.note(event)
    met += tracker.update(world.time)
    return met


def armed(design: str, goal: str, asleep=()) -> tuple[World, G.GoalTracker]:
    world = World(generate_system(), starter_designs()[design])
    tracker = G.GoalTracker(world.system, enabled=True)            # on whatever config.FLIGHT_CLOCK says
    tracker.begin(goal, armed=world.on_pad(), asleep=asleep)
    return world, tracker


def fly(world: World, tracker: G.GoalTracker, pilot, timeout: float = 300.0) -> list[G.GoalResult]:
    met: list[G.GoalResult] = []
    end = world.time + timeout
    while not pilot.done and world.time < end:
        pilot.update(DT)
        world.simulate(DT)
        met += feed(world, tracker)
    return met


def hop(world: World, tracker: G.GoalTracker, high_point: float) -> list[G.GoalResult]:
    """Straight up until the high point is `high_point` metres up, engine off, then land with the autopilot."""
    v = world.vessel
    v.sas_mode = "up"
    met: list[G.GoalResult] = []
    while world.time < 120.0:
        o = world.orbit()
        top = o.ra - v.body.radius if o.closed else math.inf
        v.input_throttle = 1.0 if top < high_point else 0.0
        world.simulate(DT)
        met += feed(world, tracker)
        if top >= high_point:
            break
    v.input_throttle = 0.0
    return met + fly(world, tracker, LandingAutopilot(world), 200.0)


# ----------------------------------------------------------------------------
# the table and its wording
# ----------------------------------------------------------------------------
def test_every_goal_has_times_and_wording():
    for goal in G.GOALS:
        times = G.times_for(goal, asleep=("moon", "mars"))
        assert times is not None and times[0] > times[1] > times[2] > 0.0, goal.id
        for table in (strings.GOAL_NAMES, strings.GOAL_BLURBS, strings.GOAL_EPITHETS, strings.GOAL_HINTS):
            assert goal.id in table, goal.id
        assert len(strings.GOAL_EPITHETS[goal.id]) == 3
        assert all(e.startswith("the ") for e in strings.GOAL_EPITHETS[goal.id])
    epithets = [e for three in strings.GOAL_EPITHETS.values() for e in three] + [strings.GOAL_EPITHET_SLOW]
    assert len(epithets) == len(set(epithets))
    assert len(strings.GOAL_TIER_NAMES) == 4
    names = {"earth": "Earth", "moon": "the Moon", "mars": "Mars"}
    assert G.goal_name("orbit", names) == "Round Earth" and G.goal_name("land_moon", names) == "Land on the Moon"
    assert "Mars" in G.goal_blurb("land_mars", names)
    # with no names given, the Solar System's own (game/sim/system_gen.SYSTEM), articles and all
    assert G.goal_name("orbit") == "Round Earth" and G.goal_name("land_moon") == "Land on the Moon"
    assert G.goal_name("land_mars") == "Land on Mars" and "the Moon" in G.goal_blurb("land_moon")


def test_tiers_and_marks():
    times = tuning.GOAL_TIMES["orbit"]
    par, quick, fastest = times
    assert G.tier_for(times, fastest) == 3 and G.tier_for(times, fastest + 0.1) == 2
    assert G.tier_for(times, par) == 1 and G.tier_for(times, par + 0.1) == 0
    assert [G.tier_mark(times, t) for t in (0, 1, 2, 3)] == [None, par, quick, fastest]


def test_a_wake_is_timed_like_landing_on_the_nearest_sleeping_world():
    moon, mars = tuning.GOAL_TIMES["land_moon"], tuning.GOAL_TIMES["land_mars"]
    wake = G.get("wake")
    assert G.times_for(wake, ("moon", "mars")) == moon
    assert G.times_for(wake, ("mars",)) == mars
    assert G.times_for(wake, ()) is None and "wake" not in G.available(())      # every world awake, or the hook off


def test_the_default_goal_is_the_first_not_yet_done():
    records = Records()
    assert G.default_goal(records, ("moon",)) == "orbit"
    records.note_goal("orbit", 50.0)
    assert G.default_goal(records, ("moon",)) == "home"
    assert G.default_goal(records, ("moon",), chosen="land_mars") == "land_mars"
    assert G.default_goal(records, (), chosen="wake") == "home"          # nothing left asleep to wake


def test_the_next_goal_is_the_first_never_done_and_not_met_this_flight():
    records = Records()
    assert G.next_goal(records, ("moon", "mars")) == "orbit"                 # fresh: the first goal
    assert G.next_goal(None, ("moon",)) == "orbit"
    records.note_goal("orbit", 50.0)
    assert G.next_goal(records, ("moon", "mars")) == "home"                  # orbit done: the next in order
    assert G.next_goal(records, ("moon", "mars"), met=("home",)) == "land_moon"     # met this flight: skipped
    for goal_id in ("home", "land_moon", "land_mars"):
        records.note_goal(goal_id, 100.0)
    assert G.next_goal(records, ("mars",)) == "wake"
    assert G.next_goal(records, ()) is None                                  # nothing left asleep: no wake
    records.note_goal("wake", 100.0)
    assert G.next_goal(records, ("mars",)) is None                           # every goal done: nothing to say


# ----------------------------------------------------------------------------
# the clock
# ----------------------------------------------------------------------------
class Countdown:
    """A stand-in for story mode's countdown (game/content/story/clock.Clock): the fields countdown_face reads."""

    def __init__(self, total: float, left: float, state: str = "calm", running: bool = True) -> None:
        self.total, self.left, self.state, self.running = total, left, state, running

    def readout(self) -> str:
        return G.fmt_clock(self.left, countdown=True)


def test_the_stopwatch_warns_past_par():
    watch = G.Stopwatch("T+", warn_at=60.0)
    watch.start()
    watch.sync(59.0)
    assert watch.state == "calm" and watch.running
    watch.sync(61.0)
    assert watch.state == "warning"
    watch.reset()
    assert watch.elapsed == 0.0 and not watch.running


def test_a_story_countdown_shows_on_the_same_face():
    face = G.countdown_face(Countdown(300.0, 300.0), "DAWN IN")
    assert face.label == "DAWN IN" and face.countdown and face.text == "05:00" and face.candle == 1.0
    face = G.countdown_face(Countdown(240.0, 12.4, "danger"), "STORM IN")
    assert face.text == "00:13" and face.state == "danger" and face.candle == pytest.approx(12.4 / 240.0)
    face = G.countdown_face(Countdown(240.0, 0.0, "out", running=False), "STORM IN")
    assert face.candle == 0.0 and face.text == "00:00" and not face.running and face.goal_name == ""
    assert G.countdown_face(Countdown(0.0, 0.0), "DAWN IN").label == ""        # a story with no clock
    story = pytest.importorskip("game.content.story.clock")
    real = story.Clock(total=300.0, left=300.0, warn_at=60.0, danger_at=20.0)
    real.spend(250.0)
    face = G.countdown_face(real, "DAWN IN")
    assert face.state == real.state and face.text == real.readout() and face.candle == pytest.approx(real.fraction)


def test_clock_formatting():
    assert G.fmt_clock(300.0, countdown=True) == "05:00" and G.fmt_clock(299.2, countdown=True) == "05:00"
    assert G.fmt_clock(0.2, countdown=True) == "00:01" and G.fmt_clock(0.0, countdown=True) == "00:00"
    assert G.fmt_clock(41.9) == "00:41" and G.fmt_clock(1025.2) == "17:05" and G.fmt_clock(3723) == "1:02:03"
    assert G.fmt_clock(None) == strings.CLOCK_BLANK
    assert G.fmt_gap(0.42) == "0.4 s" and G.fmt_gap(-12.2) == "12 s" and G.fmt_gap(65.0) == "1:05"


# ----------------------------------------------------------------------------
# a real flight: liftoff starts it, warp counts, the goal stops it
# ----------------------------------------------------------------------------
def test_orbit_clock_starts_at_liftoff_and_stops_at_orbit():
    world, tracker = armed("Starter", "orbit")
    world.simulate(3.0)                                 # sitting on the pad does not count
    feed(world, tracker)
    face = tracker.face()
    assert face.label == strings.CLOCK_LABEL and face.seconds == 0.0 and not face.running
    assert face.par == tuning.GOAL_TIMES["orbit"][0] and face.tier_open == 3 and tracker.candle == 1.0
    met = fly(world, tracker, GravityTurnAutopilot(world, 200.0))
    orbit = [r for r in met if r.goal_id == "orbit"]
    assert len(orbit) == 1 and orbit[0].met and orbit[0].new_best and orbit[0].best_before is None
    lift = tracker.liftoff_time
    assert lift is not None and lift >= 3.0
    assert orbit[0].time < orbit[0].par                # the gentle autopilot is inside par
    assert orbit[0].tier == G.tier_for(tuning.GOAL_TIMES["orbit"], orbit[0].time)
    frozen = tracker.elapsed
    assert frozen == pytest.approx(orbit[0].time) and not tracker.running
    world.simulate(5.0)
    feed(world, tracker)
    face = tracker.face()
    assert tracker.elapsed == frozen and face.met and face.state == "met" and face.tier == orbit[0].tier
    assert tracker.records.best("orbit") == pytest.approx(orbit[0].time)
    assert 0.0 < face.candle < 1.0


def test_a_steep_climb_reaches_the_top_tier():
    world, tracker = armed("Starter", "orbit")
    met = fly(world, tracker, GravityTurnAutopilot(world, 200.0, turn_end=105.0))
    assert [r.tier for r in met if r.goal_id == "orbit"] == [3]


def test_time_warp_spends_the_clock():
    world, tracker = armed("Starter", "land_moon", asleep=("moon",))
    fly(world, tracker, GravityTurnAutopilot(world, 200.0, turn_end=105.0))
    assert tracker.running and "orbit" in tracker.results            # a split, but not the goal being timed
    before = tracker.elapsed
    ok, _ = world.set_warp(3)
    assert ok and world.warp == 10
    for _ in range(60):                                 # one real second at 10x
        world.step(1.0 / 60.0)
        feed(world, tracker)
    assert tracker.elapsed - before == pytest.approx(10.0, abs=0.2)


def test_home_again_needs_the_air_left_behind_and_the_pad():
    world, tracker = armed("Starter", "home")
    met = hop(world, tracker, 170.0)
    home = [r for r in met if r.goal_id == "home"]
    assert world.vessel.landed and len(home) == 1
    assert home[0].time < tuning.GOAL_TIMES["home"][2]               # the autopilot's hop beats the top mark
    world, tracker = armed("Starter", "home")
    hop(world, tracker, 60.0)                           # a hop that never leaves the air is not "home again"
    assert world.vessel.landed and "home" not in tracker.results and tracker.running


def test_a_crash_stops_the_clock():
    world, tracker = armed("Starter", "orbit")
    world.vessel.input_throttle = 1.0
    world.vessel.sas_mode = "up"
    for _ in range(int(7.0 / DT)):
        world.simulate(DT)
        feed(world, tracker)
    assert tracker.running
    world.vessel.set_fuel_fraction(0.0)                 # dry, well up: down it comes
    for _ in range(int(30.0 / DT)):
        world.simulate(DT)
        feed(world, tracker)
        if world.vessel.destroyed:
            break
    assert world.vessel.destroyed and tracker.ended and not tracker.running
    frozen = tracker.elapsed
    world.simulate(2.0)
    feed(world, tracker)
    assert tracker.elapsed == frozen and not tracker.met
    card = tracker.card_result()
    assert card is not None and not card.met and card.time == pytest.approx(frozen)


def test_no_clock_without_a_liftoff_from_the_pad():
    world = World(generate_system(), starter_designs()["Starter"])
    world.place_in_orbit(world.system.home.id, 200.0)
    tracker = G.GoalTracker(world.system, enabled=True)
    tracker.begin("orbit", armed=world.on_pad())
    assert tracker.face().label == "" and tracker.candle is None and tracker.card_result() is None
    off = G.GoalTracker(world.system, enabled=False)                  # config.FLIGHT_CLOCK off
    off.begin("orbit", armed=True)
    assert off.face().label == "" and off.candle is None


def test_the_moon_and_mars_landings_beat_par_and_wake_the_world():
    """The Moon by the moon autopilot (a Hohmann arc); Mars by the planner in game/sim/interplanetary.py,
    which waits in low orbit for the window and coasts across, then a long fall warped through."""
    legs = (
        ("moon", lambda world: autopilot.fly_transfer(world, "moon"), {}),
        ("mars", lambda world: fly_interplanetary(world, "mars"), {"timeout": 30000.0, "coast_warp": 5}),
    )
    for target, travel, landing in legs:
        goal = "land_" + target
        world, tracker = armed("Explorer", goal, asleep=("moon", "mars"))
        discoveries = Discoveries(world.system, enabled=True)
        assert autopilot.fly_to_orbit(world, 200.0)
        feed(world, tracker, discoveries)
        assert travel(world), target
        assert world.vessel.body.id == target
        world.stage()
        assert autopilot.fly_landing(world, **landing), target
        assert world.vessel.landed and world.vessel.body.id == target
        feed(world, tracker, discoveries)
        result = tracker.results.get(goal)
        assert result is not None and result.time < result.par, (goal, result)
        assert result.tier >= 1 and not tracker.running and tracker.face().met
        wake = tracker.results.get("wake")
        if config.HOOK_AWAKEN:
            assert wake is not None and wake.time == pytest.approx(result.time)
            assert discoveries.is_awake(target)
            assert tracker.card_result() is result                      # the goal being timed comes first
        assert G.fmt_clock(result.time) == G.fmt_clock(world.time - tracker.liftoff_time)


# ----------------------------------------------------------------------------
# the candle
# ----------------------------------------------------------------------------
def test_the_candle_burns_down_against_par_but_never_out():
    par = 60.0
    curve = [candle_for_par(t, par) for t in (0.0, 30.0, 60.0, 90.0, 120.0, 600.0)]
    assert curve[0] == 1.0 and all(a > b for a, b in zip(curve[:4], curve[1:5]))
    assert curve[2] == pytest.approx(0.5 + 0.5 * tuning.CANDLE_EMBER)
    assert curve[4] == pytest.approx(tuning.CANDLE_EMBER) and curve[5] == tuning.CANDLE_EMBER > 0.0
    assert candle_for_countdown(240.0, 240.0) == 1.0 and candle_for_countdown(0.0, 240.0) == 0.0
    assert wick_fraction(1.0) < wick_fraction(0.5) < wick_fraction(0.0)          # a full candle stands taller
    assert wick_fraction(None) == tuning.LANTERN_BASE and flame_scale(None) == 1.0
    assert flame_scale(0.0) < flame_scale(1.0) <= 1.0


class Sink:
    """The part of ParticleSystem the flame uses; remembers where particles are born."""

    def __init__(self) -> None:
        self.count = 0
        self.ys: list[float] = []

    def emit(self, x, y, vx, vy, life, size, color, **kwargs) -> None:
        ys = list(y) if hasattr(y, "__len__") else [y]
        self.ys += ys
        self.count += len(ys)

    def update(self, dt: float) -> None:
        pass

    def clear(self) -> None:
        self.count = 0
        self.ys = []


def test_the_flame_sits_on_the_wick_and_shrinks_with_the_candle():
    rect = (100.0, 50.0, 40.0, 100.0)
    heights = {}
    for candle in (None, 1.0, 0.1):
        sink = Sink()
        flame = LanternFlame(sink, seed=3)
        flame.update(0.05, rect, LanternInput(candle=candle))
        for _ in range(10):
            flame.update(1.0 / 60.0, rect, LanternInput(candle=candle))
        assert flame.wick_y() == pytest.approx(rect[1] + rect[3] * wick_fraction(candle))
        lowest = max(sink.ys)
        assert abs(lowest - flame.wick_y()) < rect[3] * 0.1           # born at the wick
        heights[candle] = flame.wick_height
    assert heights[None] == tuning.LANTERN_BASE                    # no candle: the plain flame, as before
    assert heights[1.0] < heights[0.1]


# ----------------------------------------------------------------------------
# the card and the bests
# ----------------------------------------------------------------------------
def result(**kw) -> G.GoalResult:
    base = dict(goal_id="orbit", name="Round Earth", met=True, time=38.0, par=60.0, tier=2, best_before=41.0,
                best=38.0, new_best=True, times=tuning.GOAL_TIMES["orbit"])
    base.update(kw)
    return G.GoalResult(**base)


def test_the_card_tells_the_time_the_par_the_best_and_the_tier():
    card = build_report(FlightSummary(outcome="crash"), name="X", flight_no=1, goal=result())
    goal = card["goal"]
    assert goal["time_text"] == "00:38" and goal["par_text"] == "01:00" and goal["best_text"] == "00:38"
    assert goal["new_best"] and goal["tier"] == 2 and goal["tier_name"] == strings.GOAL_TIER_NAMES[2]
    assert card["speed_epithet"] == goal["epithet"] == strings.GOAL_EPITHETS["orbit"][1]
    assert "3.0 s" in goal["best_line"] and goal["hint"] == "" and len(goal["rows"]) == 4
    first = build_report(FlightSummary(), name="X", flight_no=1, goal=result(best_before=None))["goal"]
    assert first["best_line"] == strings.GOAL_CARD_FIRST
    slow = goal_of(result(time=75.0, tier=0, new_best=False, best=41.0))
    assert slow["epithet"] == strings.GOAL_EPITHET_SLOW and slow["hint"] == strings.GOAL_HINTS["orbit"]
    assert "34 s" in slow["best_line"]
    unmet = goal_of(result(met=False, tier=0, new_best=False, time=12.0))
    assert unmet["line"] == strings.GOAL_CARD_NOT_YET.format(goal="Round Earth", time="00:12")
    assert unmet["epithet"] == "" and unmet["tier_name"] == "" and len(unmet["rows"]) == 3
    assert unmet["hint"] == ""                  # no QUICKER on an unmet goal: the recommendation says how to get there
    assert goal_of(result(tier=1))["hint"] == ""                                 # met within par: nothing to add
    plain = build_report(FlightSummary(), name="X", flight_no=1)
    assert plain["goal"] is None and plain["speed_epithet"] == ""


def goal_of(r: G.GoalResult) -> dict:
    return build_report(FlightSummary(), name="X", flight_no=1, goal=r)["goal"]


def test_bests_round_trip_and_survive_junk():
    records = Records()
    assert records.note_goal("orbit", 41.0) and not records.note_goal("orbit", 41.0)
    assert not records.note_goal("orbit", 41.0 - tuning.GOAL_BEST_MARGIN / 2)        # a rounding error is no best
    assert records.note_goal("orbit", 39.0) and records.best("orbit") == 39.0 and records.best("home") is None
    assert not records.note_goal("home", float("nan")) and records.best("home") is None
    again = Records.from_dict(json.loads(json.dumps(records.to_dict())))
    assert again == records
    junk = Records.from_dict({"goals": {"orbit": "fast", "home": -3, "land_moon": 900, "wake": float("nan")}})
    assert junk.goals == {"land_moon": 900.0}
    assert Records.from_dict(None) == Records() and Records.from_dict({"goals": [1, 2]}) == Records()


def test_bests_saved_before_the_worlds_were_renamed_still_load():
    """A save from when the Moon was Nib: its best is the Moon's now; Corra's went with Corra (logbook.LEGACY_GOALS)."""
    old = Records.from_dict({"goals": {"land_nib": 900, "land_corra": 3000}})
    assert old.goals == {"land_moon": 900.0} and old.best("land_moon") == 900.0
    both = Records.from_dict({"goals": {"land_nib": 900, "land_moon": 950}})     # the old best and a new one
    assert both.goals == {"land_moon": 900.0}                                    # the better of the two
    assert Records.from_dict({"goals": {"land_moon": 850, "land_nib": 900}}).goals == {"land_moon": 850.0}


def test_the_session_keeps_bests_and_the_chosen_goal(tmp_path):
    session = Session.start(SaveStore(tmp_path), seed=3)
    session.records.note_goal("orbit", 41.25)
    session.goal_id = "home"
    stories = {"version": 1, "records": {"red_dust": {"runs": 1, "endings": ["rescued"], "best": 231.5}}}
    session.stories = stories                           # story mode's own document, kept as it is
    assert session.save_progress()
    again = Session.start(SaveStore(tmp_path), seed=3)
    assert again.records.best("orbit") == 41.25 and again.goal_id == "home" and again.stories == stories
    (tmp_path / "progress.json").write_text(json.dumps({"records": "lost", "goal": 7, "stories": [1],
                                                        "seen_opening": True}))
    broken = Session.start(SaveStore(tmp_path))
    assert broken.records == Records() and broken.goal_id == "" and broken.stories == {} and broken.seen_opening


def test_the_clock_face_fills_the_hud_state():
    pytest.importorskip("pygame")
    from game.scenes import hud_feed
    from game.ui import HudState

    world, tracker = armed("Starter", "orbit")
    state = hud_feed.fill_clock(HudState(), tracker.face())
    assert state.clock_label == strings.CLOCK_LABEL and state.clock_text == "00:00" and not state.clock_running
    assert state.goal_name and state.goal_par == 60.0 and state.candle == 1.0
    assert state.wick_height == pytest.approx(tuning.CANDLE_WICK_FULL)
    state = hud_feed.fill_clock(state, G.countdown_face(Countdown(240.0, 240.0), "STORM IN"))
    assert state.clock_countdown and state.clock_text == "04:00" and state.goal_name == "" and state.candle == 1.0
    state = hud_feed.fill_clock(state, None)
    assert state.clock_label == "" and state.candle is None and state.wick_height is None


def test_the_flight_report_runs_the_clock_and_keeps_the_best():
    """FlightReport (game/scenes/flight_report.py) on a stand-in scene, fed a real autopilot flight."""
    pytest.importorskip("pygame")
    from types import SimpleNamespace

    from game.scenes.flight_report import FlightReport

    world = World(generate_system(), starter_designs()["Starter"])
    toasts: list[tuple[str, str]] = []
    hud = SimpleNamespace(toast=lambda text, kind="info", seconds=3.0: toasts.append((text, kind)),
                          clear_toasts=lambda: None)
    session = Session.start(SaveStore(None), seed=5)
    scene = SimpleNamespace(system=world.system, app=None, world=world, session=session, hud=hud,
                            audio=SimpleNamespace(play=lambda *a, **k: None), design=world.vessel.design,
                            discoveries=Discoveries(world.system))
    report = FlightReport(scene)
    if not getattr(config, "FLIGHT_CLOCK", True):
        assert report.clock_face().label == "" and report.candle is None      # switched off: no clock at all
        return
    assert report.clock_face().goal_id == "orbit" and report.candle == 1.0
    pilot = GravityTurnAutopilot(world, 200.0, turn_end=105.0)
    while not pilot.done and world.time < 120.0:
        pilot.update(DT)
        world.simulate(DT)
        report.handle(world.drain_events())
        report.update(DT)
    face = report.clock_face()
    assert face.met and face.tier == 3 and session.records.best("orbit") == pytest.approx(face.seconds)
    met = strings.GOAL_MET.format(goal=face.goal_name, time=face.text, par="01:00", tier=strings.GOAL_TIER_NAMES[3])
    assert (met, "good") in toasts
    assert json.loads(json.dumps(session.store.read("progress")))["records"]["goals"]["orbit"] > 0.0
    world.load_design(starter_designs()["Starter"])     # R: the same rocket, back on the pad
    report.begin()
    assert report.clock_face().goal_id == "home" and not report.clock_face().running
    storm = Countdown(240.0, 180.0, "calm")             # story mode shows its countdown instead
    report.use_clock(storm, "STORM IN")
    face = report.clock_face()
    assert face.label == "STORM IN" and face.countdown and face.text == "03:00" and face.goal_id == ""
    assert report.candle == pytest.approx(0.75) and not report.goals.armed
    report.begin()                                      # R in a story flight: still the story's clock
    assert report.clock_face().label == "STORM IN" and not report.goals.armed
    report.use_clock(None)
    report.begin()
    assert report.clock_face().label == strings.CLOCK_LABEL


def _report_flight(session: Session | None = None, design: str = "Starter"):
    """A FlightReport on a stand-in scene (as above), with the toasts it says."""
    from types import SimpleNamespace

    from game.scenes.flight_report import FlightReport

    world = World(generate_system(), starter_designs()[design])
    toasts: list[tuple[str, str]] = []
    hud = SimpleNamespace(toast=lambda text, kind="info", seconds=3.0: toasts.append((text, kind)),
                          clear_toasts=lambda: None)
    session = session or Session.start(SaveStore(None), seed=5)
    scene = SimpleNamespace(system=world.system, app=None, world=world, session=session, hud=hud,
                            audio=SimpleNamespace(play=lambda *a, **k: None), design=world.vessel.design,
                            discoveries=Discoveries(world.system))
    return world, FlightReport(scene), toasts, scene


def _to_orbit(world, report, seconds_after: float = 0.0) -> None:
    pilot = GravityTurnAutopilot(world, 200.0, turn_end=105.0)
    while not pilot.done and world.time < 120.0:
        pilot.update(DT)
        world.simulate(DT)
        report.handle(world.drain_events())
        report.update(DT)
    for _ in range(int(seconds_after / DT)):
        report.update(DT)


def test_the_liftoff_says_the_goal_and_meeting_it_says_the_next():
    """2026-12-03: a first-time player starts on the pad and never sees the workshop's goal sheet, and once the
    goal was met nothing said what to try next."""
    pytest.importorskip("pygame")
    from game.scenes import flight_goals

    world, report, toasts, _scene = _report_flight()
    if not getattr(config, "FLIGHT_CLOCK", True):
        _to_orbit(world, report, 5.0)
        assert not toasts or all(not t.startswith(("The goal", "Next")) for t, _ in toasts)
        return
    said = strings.GOAL_LIFTOFF.format(blurb=G.goal_blurb("orbit"))
    par = strings.GOAL_LIFTOFF_PAR.format(par="01:00")
    assert (said, par) == ("The goal: Get into orbit round Earth.", "Par 01:00.")
    _to_orbit(world, report)
    assert (said, "info") in toasts and [t for t, _ in toasts].count(said) == 1
    at = toasts.index((said, "info"))
    assert toasts[at + 1] == (par, "info")                          # the par next: a line of its own
    nxt = strings.GOAL_NEXT.format(goal=G.goal_name("home"), blurb=G.goal_blurb("home"))
    assert not any(t == nxt for t, _ in toasts)                     # not yet: the "made it" toast is read first
    met_at = next(i for i, (t, kind) in enumerate(toasts) if kind == "good" and "Round Earth" in t)
    for _ in range(int(flight_goals.GOAL_NEXT_AFTER_S / DT) + 2):
        report.update(DT)
    assert toasts[-1] == (nxt, "info") and toasts.index((nxt, "info")) > met_at
    assert nxt == "Next: Home again. Up above the air, then back down by the pad."
    # the next flight: the goal now has a best, so the liftoff says nothing more about it
    world.load_design(starter_designs()["Starter"])
    report.begin()
    before = len(toasts)
    _to_orbit(world, report, flight_goals.GOAL_NEXT_AFTER_S + 0.5)
    assert report.goals.goal_id == "home"
    assert (strings.GOAL_LIFTOFF.format(blurb=G.goal_blurb("home")), "info") in toasts[before:]
    assert (strings.GOAL_LIFTOFF_PAR.format(par=G.fmt_clock(report.goals.par)), "info") in toasts[before:]
    # "home" was never done: said at its liftoff


def test_no_next_goal_line_when_the_player_picked_the_goal():
    """A goal picked in the workshop stays picked (goals.default_goal), so the next flight times it again."""
    pytest.importorskip("pygame")
    if not getattr(config, "FLIGHT_CLOCK", True):
        return
    session = Session.start(SaveStore(None), seed=5)
    session.goal_id = "orbit"
    world, report, toasts, _scene = _report_flight(session)
    _to_orbit(world, report, 5.0)
    assert any(kind == "good" and "Round Earth" in t for t, kind in toasts)
    assert not any(t.startswith("Next") for t, _ in toasts)


def test_splits_met_in_one_moment_read_as_one_line():
    from game.scenes.flight_goals import split_lines

    def met(goal_id: str, time: float) -> G.GoalResult:
        return result(goal_id=goal_id, name=G.goal_name(goal_id), time=time)

    assert split_lines([]) == []
    assert split_lines([met("land_moon", 102.0)]) == [strings.GOAL_SPLIT.format(goal="Land on the Moon", time="01:42")]
    both = split_lines([met("wake", 102.0), met("land_moon", 102.0)])          # met in this order (the tracker's)
    assert both == ["On the way: Land on the Moon and wake a world in 01:42."]  # said in the table's
    assert len(split_lines([met("orbit", 40.0), met("home", 90.0)])) == 2       # two moments: two lines


def test_a_press_the_flight_answers_and_an_unused_esc_bring_their_toast_up_at_once():
    """2026-12-04 (the verifier, round 2): the toast queue held back "Esc again for the menu" and the steering
    help's answer behind toasts with news. FlightReport, which sees every flight press first, marks the HUD
    (Hud.answering), so what the flight says to that press, or the App's Esc note, comes up at once. A story
    flight (use_clock) keeps the old rule: each newer toast replaces the one up at once."""
    pygame = pytest.importorskip("pygame")
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from game.ui import Hud, style

    pygame.font.init()
    _world, report, _toasts, scene = _report_flight()
    hud = scene.hud = Hud((1024, 576))
    hud.toast("In orbit around Earth! X, engine off, and enjoy the view.", "good", 5.0)
    for _ in range(18):
        hud.update(1.0 / 60.0)
    assert report.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t, mod=0, unicode="")) is False
    hud.toast(strings.SAS_MODE["prograde"], "info", 2.0)           # what the flight controls say next
    assert hud._toasts[1].now and hud._toasts[0].seconds == pytest.approx(hud._toasts[0].age + style.TOAST_OUT)
    for _ in range(30):
        hud.update(1.0 / 60.0)
    hud.toast("Out of the air. Stars ahead.", "info", 3.0)          # a later frame: it answers nothing
    assert not hud._toasts[-1].now
    for _ in range(30):
        hud.update(1.0 / 60.0)
    assert report.on_escape() is False                              # no card to put away: the App's note follows
    hud.toast(strings.MENU_ESC_AGAIN, "info", 3.0)
    assert [(t.keys[0][0], t.now) for t in hud._toasts] == [(strings.SAS_MODE["prograde"], True),
                                                            (strings.MENU_ESC_AGAIN, True)]   # the plain note gave way
    assert hud._toasts[0].seconds == pytest.approx(hud._toasts[0].age + style.TOAST_OUT)   # an older answer: at once
    hud.update(1.0 / 60.0)
    report.handle_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_t, mod=0, unicode=""))
    report.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(5, 5), rel=(1, 1), buttons=(0, 0, 0)))
    assert not hud._answering                                       # only a press marks it
    assert hud.read_s == style.TOAST_MIN_READ_S
    report.use_clock(Countdown(240.0, 180.0, "calm"), "STORM IN")
    assert hud.read_s == 0.0
    report.use_clock(None)
    assert hud.read_s == style.TOAST_MIN_READ_S
