"""The flight tracker: it reads real flights, ticks objectives, fails kindly, and plays the right radio knots."""
from __future__ import annotations

import math

import pytest

from game import config
from game.content.story import stories, tuning
from game.content.story.clock import Clock
from game.content.story.quests import Flight, Objective, Quest, QuestTracker, Start, StoryEvent, Trigger
from game.sim import World, generate_system, starter_designs
from game.sim.events import SimEvent

DT = config.PHYSICS_DT
PAD = math.pi / 2
FROST = stories.get("frost_morning")
RED = stories.get("red_dust")


def quest_of(*objectives: Objective, triggers=(), **flight) -> Quest:
    return Quest("test", Flight("sol", Start("pad", "earth"), "day", "long_lantern",
                                tuple(objectives), tuple(triggers), **flight))


def obj(id_: str, kind: str, body: str = "earth", **kw) -> Objective:
    return Objective("test", id_, kind, body, **kw)


def kinds(out: list[StoryEvent]) -> list[str]:
    return [e.knot if e.kind == "radio" else e.kind for e in out]


def tracker_for(story, quest_id: str, clock=None) -> QuestTracker:
    return QuestTracker(story.quests[quest_id], sites=story.sites, clock=clock)


def drop(world: World, body_id: str, angle: float, speed: float, tracker: QuestTracker, seconds: float = 8.0):
    """Stand the vessel on a body, lift it so it arrives at `speed`, let go, and feed the tracker every step."""
    world.place_landed(body_id, angle)
    v = world.vessel
    up = v.up_angle()
    h = max(speed * speed / (2.0 * v.body.surface_gravity), 0.05)
    v.x += math.cos(up) * h
    v.y += math.sin(up) * h
    v.landed = False
    v.in_contact = False
    world._air_time = 1.0                       # it has been flying for a while (as tests/test_sim_contact.py does)
    out: list[StoryEvent] = []
    for _ in range(int(seconds / DT)):
        world.simulate(DT)
        out += tracker.observe(world.drain_events(), world)
    return out


def ev(kind: str, t: float = 0.0, **data) -> SimEvent:
    return SimEvent(kind, t, data)


def world_of(name: str = "Starter") -> World:
    return World(generate_system(), starter_designs()[name])


# ================================================================ real flights
def test_above_air_ticks_when_a_starter_climbs_out_of_earths_air():
    q = quest_of(obj("up", "above_air", parts=("pod",)),
                 triggers=(Trigger("event:liftoff", "radio_liftoff"), Trigger("objective:up", "radio_up")))
    world = world_of()
    tracker = QuestTracker(q)
    world.vessel.input_throttle = 1.0
    out: list[StoryEvent] = []
    for _ in range(int(20.0 / DT)):
        world.simulate(DT)
        out += tracker.observe(world.drain_events(), world)
        if tracker.finished:
            break
    assert kinds(out) == ["radio_liftoff", "objective_done", "radio_up", "quest_done"]
    assert world.vessel.altitude_asl() >= world.vessel.body.atmosphere_height
    assert tracker.succeeded and tracker.done == ["up"]


def test_above_air_waits_for_its_required_parts():
    q = quest_of(obj("up", "above_air", parts=("leg",)))        # the Starter has no legs
    world = world_of()
    tracker = QuestTracker(q)
    world.vessel.input_throttle = 1.0
    for _ in range(int(12.0 / DT)):
        world.simulate(DT)
        tracker.observe(world.drain_events(), world)
    assert world.vessel.altitude_asl() > world.vessel.body.atmosphere_height
    assert tracker.done == [] and not tracker.finished


def _landing_quest(site: str, radius: float, max_speed: float, body: str = "earth") -> Quest:
    return quest_of(obj("land", "land_near", body, site=site, radius=radius, max_speed=max_speed),
                    triggers=(Trigger("objective:land", "radio_ok"), Trigger("off_target", "radio_far"),
                              Trigger("too_fast", "radio_fast"), Trigger("event:crash", "radio_crashed")),
                    fail_on=("crashed", "off_target", "too_fast"))


def test_land_near_ticks_for_a_gentle_hopper_landing_beside_the_pad():
    tracker = QuestTracker(_landing_quest("pad", 200.0, 6.0), sites=FROST.sites)
    out = drop(world_of("Hopper"), "earth", PAD + 0.05, 1.5, tracker)          # 50 m from the pad
    assert kinds(out) == ["objective_done", "radio_ok", "quest_done"] and tracker.succeeded


def test_land_near_measures_the_radius_along_the_ground():
    tracker = QuestTracker(_landing_quest("pad", 200.0, 6.0), sites=FROST.sites)
    out = drop(world_of("Hopper"), "earth", PAD + 0.25, 1.5, tracker)          # 250 m away along Earth's surface
    assert kinds(out) == ["radio_far", "quest_failed"] and tracker.failed_reason == "off_target"


def test_land_near_on_the_moon_with_custom_sites():
    sites = {"crater": tuning.Site("moon", 1.0)}
    tracker = QuestTracker(_landing_quest("crater", 30.0, 6.0, body="moon"), sites=sites)
    out = drop(world_of("Hopper"), "moon", 1.05, 2.0, tracker)                 # 13 m from the crater on a 260 m moon
    assert kinds(out) == ["objective_done", "radio_ok", "quest_done"]


def test_a_landing_faster_than_the_objective_allows_says_so_then_fails():
    sites = {"crater": tuning.Site("moon", 1.0)}
    tracker = QuestTracker(_landing_quest("crater", 30.0, 3.0, body="moon"), sites=sites)
    out = drop(world_of("Hopper"), "moon", 1.0, 5.0, tracker)                  # the legs take it; the objective does not
    assert kinds(out) == ["radio_fast", "quest_failed"] and out[-1].reason == "too_fast"


def test_a_crash_plays_its_radio_line_and_fails():
    tracker = QuestTracker(_landing_quest("pad", 200.0, 6.0), sites=FROST.sites)
    out = drop(world_of(), "earth", PAD, 20.0, tracker)
    assert kinds(out) == ["radio_crashed", "quest_failed"] and out[-1].reason == "crashed"


def test_near_a_site_fires_once_when_low_and_close():
    sites = {"base": tuning.Site("earth", PAD + 0.1)}
    q = quest_of(obj("land", "land_anywhere"), triggers=(Trigger("near:base", "radio_near"),))
    tracker = QuestTracker(q, sites=sites)
    world = world_of("Hopper")
    out = drop(world, "earth", PAD + 0.1 + 300.0 / world.system.get("earth").radius, 1.0, tracker, seconds=1.0)
    assert "radio_near" in kinds(out)
    far = QuestTracker(q, sites=sites)
    assert "radio_near" not in kinds(drop(world_of("Hopper"), "earth", PAD + 1.5, 1.0, far, seconds=1.0))


def test_deorbit_fires_when_the_low_point_dips_into_the_air():
    q = quest_of(obj("land", "land_anywhere"), triggers=(Trigger("deorbit", "radio_deorbit"),))
    tracker = QuestTracker(q)
    world = world_of()
    world.place_in_orbit("earth", world.system.home.low_orbit_altitude)
    assert tracker.observe(world.drain_events(), world) == []              # a good orbit: nothing yet
    v = world.vessel
    v.vx *= 0.8
    v.vy *= 0.8
    world.invalidate_prediction()
    world.simulate(DT)
    assert kinds(tracker.observe(world.drain_events(), world)) == ["radio_deorbit"]
    world.simulate(DT)
    assert tracker.observe(world.drain_events(), world) == []              # once


def test_an_after_moment_trigger_waits_for_its_moment_and_is_not_used_up_before_it():
    """Trigger.after_moment (Red Dust's "Then C for the chute"): an engine cut in orbit, before the deorbit, says
    nothing and leaves the line; the first cut after the deorbit plays it, once."""
    from game.content.story import steps
    q = quest_of(obj("land", "land_anywhere"),
                 triggers=(Trigger("deorbit", "radio_deorbit"),
                           Trigger("event:engine_off", "radio_chute", airborne=True, after_moment="deorbit")))
    assert steps.check_quest(q) == []
    tracker = QuestTracker(q)
    world = world_of()
    world.place_in_orbit("earth", world.system.home.low_orbit_altitude)
    assert kinds(tracker.observe([ev("engine_off", world.time)], world)) == []     # in orbit: too soon
    v = world.vessel
    v.vx *= 0.8
    v.vy *= 0.8
    world.invalidate_prediction()
    world.simulate(DT)
    assert kinds(tracker.observe(world.drain_events(), world)) == ["radio_deorbit"]
    assert kinds(tracker.observe([ev("engine_off", world.time)], world)) == ["radio_chute"]
    assert kinds(tracker.observe([ev("engine_off", world.time)], world)) == []     # once


def test_a_trigger_that_waits_for_adrift_or_passed_has_the_tracker_watch_for_it():
    """The "adrift" and "passed" rules run only when something listens for them. A trigger that waits for one
    (after_moment), with nothing else listening, listens too (review, round 2): else the moment never came and
    the trigger never played, and check_quest accepted it."""
    from game.content.story import steps
    q = quest_of(obj("land", "land_anywhere"),
                 triggers=(Trigger("event:engine_off", "radio_gone", after_moment="adrift"),))
    assert steps.check_quest(q) == [] and "adrift" not in q.flight.fail_on
    tracker = QuestTracker(q)
    world = world_of()
    world.place_in_orbit("earth", world.system.home.low_orbit_altitude)
    assert kinds(tracker.observe([ev("engine_off", world.time)], world)) == []     # in orbit: not adrift yet
    v = world.vessel
    v.vx *= 2.0
    v.vy *= 2.0
    world.invalidate_prediction()
    world.simulate(DT)
    assert steps.adrift(world)
    assert kinds(tracker.observe(world.drain_events(), world)) == []               # the moment: nothing plays on it
    assert kinds(tracker.observe([ev("engine_off", world.time)], world)) == ["radio_gone"]
    passed = quest_of(obj("land", "land_near", site="pad", radius=100.0),
                      triggers=(Trigger("event:engine_off", "radio_by", after_moment="passed"),))
    assert QuestTracker(passed)._pass_watch and not QuestTracker(quest_of(obj("land", "land_anywhere")))._pass_watch


@pytest.mark.parametrize("quest_id", ["down", "hop", "up"])
def test_leaving_mars_for_good_fails_the_flight_at_once(quest_id):
    """Red Dust: off past Mars's pull there is no way back, so the flight is flown again (DECISIONS entry 87).
    Before, it drifted until the storm and the story said it had sat it out, snug."""
    from game.content.story import text
    from game.sim import mission_world
    world = mission_world("red_dust_lander")
    world.place_in_orbit("mars", world.system.get("mars").low_orbit_altitude)
    tracker = tracker_for(RED, quest_id)
    if quest_id == "down":
        tracker.observe([], world)
        assert not tracker.finished                                                # in orbit: still to fly
    v = world.vessel
    v.vx *= 2.0
    v.vy *= 2.0
    world.invalidate_prediction()
    world.simulate(DT)
    tracker.observe(world.drain_events(), world)
    assert tracker.finished and tracker.failed_reason == "adrift"
    hint = text.QUEST_FAIL_HINTS.get(quest_id, {}).get("adrift") or text.FAIL_HINTS["adrift"]
    assert hint and ("Mars" in hint) == (quest_id == "up")


def test_an_after_moment_the_tracker_cannot_remember_is_a_problem():
    from game.content.story import steps
    for came in ("clock:out", "near:base", "after_start", "event:no_such_event", "objective:nope"):
        q = quest_of(obj("land", "land_anywhere"), triggers=(Trigger("event:engine_off", "r", after_moment=came),))
        assert any("after_moment" in p for p in steps.check_quest(q)), came
    for came in ("deorbit", "event:liftoff", "objective:land", "missed:land", "start"):
        q = quest_of(obj("land", "land_anywhere"), triggers=(Trigger("event:engine_off", "r", after_moment=came),))
        assert steps.check_quest(q) == [], came


# ======================================================== synthetic events
@pytest.mark.parametrize("site_angle, landed_angle", [
    (0.0, 2 * math.pi - 0.05), (0.0, -0.05), (2 * math.pi - 0.025, 0.025), (math.pi, -math.pi + 0.05),
])
def test_land_near_measures_the_short_way_round_across_the_angle_seam(site_angle, landed_angle):
    world = world_of("Hopper")
    radius = world.system.get("earth").radius
    for limit_m, ok in ((0.05 * radius + 1.0, True), (0.05 * radius - 1.0, False)):    # 0.05 rad apart
        tracker = QuestTracker(_landing_quest("spot", limit_m, 6.0), sites={"spot": tuning.Site("earth", site_angle)})
        out = tracker.observe([ev("liftoff", 0.0, body="earth"), ev("touchdown", 5.0, body="earth", speed=1.0),
                               ev("landed", 6.0, body="earth", angle=landed_angle)], world)
        assert tracker.succeeded is ok, (site_angle, landed_angle, limit_m, kinds(out))


def test_a_landing_on_another_world_at_the_pads_angle_is_off_target():
    tracker = QuestTracker(_landing_quest("pad", 200.0, 6.0), sites=FROST.sites)
    out = tracker.observe([ev("liftoff", 0.0, body="earth"), ev("soi_change", 30.0, **{"from": "earth", "to": "moon"}),
                           ev("touchdown", 90.0, body="moon", speed=1.0), ev("landed", 91.0, body="moon", angle=PAD)],
                          world_of("Hopper"))
    assert kinds(out) == ["radio_far", "quest_failed"] and tracker.failed_reason == "off_target"


def test_a_landing_before_its_turn_is_landed_early():
    q = quest_of(obj("chute", "chute_open"), obj("down", "land_anywhere", max_speed=6.0), fail_on=("landed_early",))
    tracker = QuestTracker(q)
    out = tracker.observe([ev("touchdown", 3.0, body="earth", speed=2.0, angle=PAD),
                           ev("landed", 4.0, body="earth", angle=PAD)], world_of())
    assert kinds(out) == ["quest_failed"] and out[0].reason == "landed_early"


def test_start_and_after_start_moments():
    q = quest_of(obj("x", "chute_open"), triggers=(Trigger("start", "radio_hello"),
                                                    Trigger("after_start", "radio_later", delay=5.0)))
    tracker = QuestTracker(q)
    world = world_of()
    world.time = 100.0
    assert kinds(tracker.observe([], world)) == ["radio_hello"]
    world.time = 104.9
    assert tracker.observe([], world) == []
    world.time = 105.0
    assert kinds(tracker.observe([], world)) == ["radio_later"]


def test_clock_moments_play_once_per_run_even_across_flights():
    clock = Clock.for_story("red_dust")
    world = world_of()
    first = tracker_for(RED, "down", clock)
    assert "radio_storm_warning" not in kinds(first.observe([], world))
    clock.spend(clock.total - tuning.CLOCK_WARN_S["red_dust"] + 1.0)
    assert "radio_storm_warning" in kinds(first.observe([], world))
    assert "radio_storm_warning" not in kinds(first.observe([], world))
    second = tracker_for(RED, "up", clock)                                   # the next flight: already heard
    assert "radio_storm_warning" not in kinds(second.observe([], world))
    clock.spend(clock.left)
    assert "radio_storm_hits" in kinds(second.observe([], world)) and clock.announced == ["warning", "out"]


def test_a_warning_that_passed_during_a_scene_plays_when_the_flight_starts():
    clock = Clock.for_story("frost_morning")
    clock.spend(clock.total - tuning.CLOCK_WARN_S["frost_morning"] + 5.0)  # spent in the shop
    assert "radio_dawn_warning" in kinds(tracker_for(FROST, "cold_soak", clock).observe([], world_of()))


# ===================================================== the stories' flights
def test_cold_soak_wants_the_canister_once_the_sim_has_one():
    tracker = tracker_for(FROST, "cold_soak")
    out = tracker.observe([ev("liftoff", 0.0, body="earth", from_pad=True), ev("atmo_exit", 8.0, body="earth")],
                          world_of())                                        # the Starter has no canister
    from game.content.story.quests import PENDING_PARTS
    if "canister" in PENDING_PARTS:                                         # a stand-in can fly it
        assert kinds(out) == ["radio_liftoff", "objective_done", "objective_done", "radio_above_air"]
    else:                                                                   # the liftoff step needs no part
        assert kinds(out) == ["radio_liftoff", "objective_done", "quest_failed"] and out[-1].reason == "part_lost"


def test_kept_parts_are_only_checked_once_the_rocket_has_flown():
    tracker = tracker_for(FROST, "cold_soak")
    assert tracker.observe([], world_of()) == [] and not tracker.finished
    assert FROST.quests["cold_soak"].flight.required_parts() == {"canister"}
    assert FROST.quests["dawn_launch"].flight.required_parts() == {"pod"}


def test_dawn_launch_runs_end_to_end_on_sim_events():
    tracker = tracker_for(FROST, "dawn_launch")
    world = world_of("Explorer")
    assert kinds(tracker.observe([ev("liftoff", 0.0, body="earth", from_pad=True)], world)) == ["radio_liftoff_dawn"]
    world.time = 30.0
    assert tracker.observe([], world) == []                                  # no leak yet: no window to miss
    leak = world.time = 31.0
    out = tracker.observe([ev("failure", leak, failure="joint_leak", part_id="booster", body="earth")], world)
    assert kinds(out) == ["radio_seal_leak"]
    world.time = leak + tuning.ABORT_WINDOW_S - 0.5
    out = tracker.observe([ev("escape_fired", world.time, body="earth")], world)
    assert kinds(out) == ["objective_done", "radio_abort_fired"]
    world.time = leak + tuning.ABORT_WINDOW_S + 5.0                          # the window no longer matters
    out = tracker.observe([ev("chute_open", world.time, body="earth"), ev("crash", world.time, body="earth")], world)
    assert kinds(out) == ["objective_done", "radio_abort_chute", "radio_crashed", "quest_failed"]


def test_dawn_launch_pod_comes_home_gently():
    tracker = tracker_for(FROST, "dawn_launch")
    world = world_of("Explorer")
    tracker.observe([ev("liftoff", 0.0, body="earth"), ev("escape_fired", 7.0, body="earth"),
                     ev("chute_open", 9.0, body="earth")], world)
    out = tracker.observe([ev("touchdown", 60.0, body="earth", speed=4.0, angle=2.0),
                           ev("landed", 61.0, body="earth", angle=2.0)], world)
    assert kinds(out) == ["objective_done", "radio_pod_down", "quest_done"] and tracker.succeeded


def test_a_missed_abort_plays_its_line_and_fails_with_the_objective():
    tracker = tracker_for(FROST, "dawn_launch")
    world = world_of("Explorer")
    leak = tuning.SEAL_LEAK_AFTER_LIFTOFF_S
    tracker.observe([ev("liftoff", 0.0, body="earth"), ev("failure", leak, failure="joint_leak", body="earth")], world)
    world.time = leak + tuning.ABORT_WINDOW_S
    assert tracker.observe([], world) == []                                  # the window's last moment still counts
    world.time += 0.1
    out = tracker.observe([], world)
    assert kinds(out) == ["radio_abort_missed", "quest_failed"]
    assert (out[-1].reason, out[-1].objective) == ("missed", "abort")
    assert tracker.observe([ev("crash", 30.0, body="earth")], world) == []   # finished: nothing more


def test_the_real_leak_plays_its_line_and_the_real_tower_ticks_the_abort():
    from game.sim import mission_world
    world = mission_world("long_lantern", time_of_day="dawn")
    tracker = tracker_for(FROST, "dawn_launch")
    world.vessel.input_throttle = 1.0
    out: list[StoryEvent] = []
    fired = False
    for _ in range(int(20.0 / DT)):
        world.simulate(DT)
        events = world.drain_events()
        for e in events:
            if e.kind == "liftoff":
                assert world.inject_failure("booster", "joint_leak", e.time + tuning.SEAL_LEAK_AFTER_LIFTOFF_S)
        out += tracker.observe(events, world)
        if "radio_seal_leak" in kinds(out) and not fired:
            fired = world.fire_escape()
        if tracker.done:
            break
    assert kinds(out)[:3] == ["radio_liftoff_dawn", "radio_seal_leak", "objective_done"]
    assert tracker.done == ["abort"] and any(p.part_id == "pod" for p in world.vessel.design.parts)


def test_a_crash_before_the_abort_is_a_missed_abort_too():
    tracker = tracker_for(FROST, "dawn_launch")
    out = tracker.observe([ev("liftoff", 0.0, body="earth"), ev("crash", 3.0, body="earth")], world_of("Explorer"))
    assert kinds(out) == ["radio_liftoff_dawn", "radio_abort_missed", "quest_failed"] and out[-1].reason == "crashed"


def test_the_afternoon_launch_reaches_orbit():
    tracker = tracker_for(FROST, "afternoon_launch")
    out = tracker.observe([ev("liftoff", 0.0, body="earth"), ev("orbit_reached", 50.0, body="earth")], world_of())
    assert kinds(out) == ["radio_liftoff_held", "objective_done", "radio_orbit_held", "quest_done"]


def test_reach_orbit_also_reads_the_world():
    tracker = tracker_for(FROST, "afternoon_launch")
    world = world_of()
    world.place_in_orbit("earth", world.system.home.low_orbit_altitude)       # placing emits no orbit_reached
    assert kinds(tracker.observe(world.drain_events(), world)) == ["objective_done", "radio_orbit_held", "quest_done"]


def test_red_dust_down_landing_far_or_hard_is_a_line_not_a_failure():
    tracker = tracker_for(RED, "down")
    world = World(generate_system(system="red_dust"), starter_designs()["Hopper"])
    base = RED.sites["base"]
    far = ev("landed", 50.0, body=base.body, angle=base.angle + 1.0)
    out = tracker.observe([ev("touchdown", 49.0, body=base.body, speed=2.0), far], world)
    assert "radio_landed_far" in kinds(out) and not tracker.finished
    out = tracker.observe([ev("liftoff", 60.0, body=base.body), ev("touchdown", 70.0, body=base.body, speed=9.0),
                           ev("landed", 71.0, body=base.body, angle=base.angle)], world)
    assert "radio_too_fast" in kinds(out) and not tracker.finished
    out = tracker.observe([ev("touchdown", 75.0, body=base.body, speed=1.0), far], world)
    assert kinds(out).count("radio_landed_far") == 1                          # every time, not once
    out = tracker.observe([ev("liftoff", 80.0, body=base.body), ev("touchdown", 90.0, body=base.body, speed=2.0),
                           ev("landed", 91.0, body=base.body, angle=base.angle + 0.001)], world)
    assert kinds(out)[-3:] == ["objective_done", "radio_landed_ok", "quest_done"] and tracker.succeeded


def test_red_dust_down_on_the_real_mars_beside_the_base():
    world = World(generate_system(system="red_dust"), starter_designs()["Hopper"])
    out = drop(world, "mars", RED.sites["base"].angle + 0.02, 1.5, tracker := tracker_for(RED, "down"))
    assert kinds(out)[-3:] == ["objective_done", "radio_landed_ok", "quest_done"] and tracker.succeeded


def test_red_dust_up_reaches_orbit_around_mars():
    tracker = tracker_for(RED, "up")
    out = tracker.observe([ev("liftoff", 0.0, body="mars"), ev("orbit_reached", 40.0, body="mars")], world_of())
    assert kinds(out)[:1] == ["radio_liftoff"] and "quest_done" in kinds(out)


# ===================================================== the cold soak (Frost Morning's joint test)
def test_a_soak_counts_sim_seconds_above_the_air_in_all():
    tracker = QuestTracker(quest_of(obj("soak", "soak")))
    world = world_of()
    world.place_in_orbit("earth", 200.0)                         # above the air (its top is 140 m)
    assert tracker.observe([], world) == [] and tracker.soaked("soak") == 0.0
    half = tuning.SOAK_S / 2.0
    world.time += half
    assert tracker.observe([], world) == [] and tracker.soaked("soak") == pytest.approx(half)
    world.place_in_orbit("earth", 100.0)                         # back in the air: those seconds do not count
    world.time += 10.0
    assert tracker.observe([], world) == [] and tracker.soaked("soak") == pytest.approx(half)
    world.place_in_orbit("earth", 200.0)
    world.time += half + 0.01                                    # above it again: the total reaches SOAK_S
    assert kinds(tracker.observe([], world)) == ["objective_done", "quest_done"]


def test_the_sample_kettle_flown_straight_up_passes_the_joint_test():
    from game.sim import mission_world
    world = mission_world("cold_soak", time_of_day="night")
    tracker = tracker_for(FROST, "cold_soak")
    v = world.vessel
    v.input_throttle = 1.0
    out: list[StoryEvent] = []
    for _ in range(int(60.0 / DT)):
        if tracker.is_active(FROST.quests["cold_soak"].flight.objectives[3]) and world.chute_state() == "packed":
            world.deploy_parachutes()                            # C once the chute is the step in hand
        world.simulate(DT)
        out += tracker.observe(world.drain_events(), world)
        if tracker.finished:
            break
    assert tracker.succeeded and tracker.done == ["light", "above_air", "soak", "chute", "home"], kinds(out)
    radio = [e.knot for e in out if e.kind == "radio"]
    assert radio == ["radio_liftoff", "radio_above_air", "radio_pressure_pulse", "radio_chute_open", "radio_landed_ok"]
    times = {e.objective: e.time for e in out if e.kind == "objective_done"}
    assert times["soak"] - times["above_air"] == pytest.approx(tuning.SOAK_S, abs=2 * DT)
    assert tracker.soaked("soak") >= tuning.SOAK_S


def test_coming_down_before_the_soak_is_done_fails_kindly_with_its_own_hint():
    from game.content.story import text
    from game.sim import mission_world
    tracker = tracker_for(FROST, "cold_soak")
    world = mission_world("cold_soak", time_of_day="night")      # standing on the pad, canister aboard
    tracker.observe([ev("liftoff", 0.0, body="earth", from_pad=True), ev("atmo_exit", 3.0, body="earth")], world)
    assert tracker.done == ["light", "above_air"] and tracker.soaked("soak") == 0.0     # landed: no soak
    step = next(o for o in tracker.flight.objectives if tracker.is_active(o))
    out = tracker.observe([ev("touchdown", 9.0, body="earth", speed=3.0, angle=PAD),
                           ev("landed", 9.5, body="earth", angle=PAD)], world)
    assert step.id == "soak" and out[-1].kind == "quest_failed" and out[-1].reason == "landed_early"
    assert f"landed_early:{step.id}" in text.QUEST_FAIL_HINTS["cold_soak"]       # the director's hint for it


def test_the_climb_and_the_soak_never_show_a_key_and_their_plates_say_what_they_wait_for():
    from game.content.story import steps, text
    from game.sim import mission_world
    world = mission_world("cold_soak", time_of_day="night")
    world.place_in_orbit("earth", 180.0)
    for kind, name in (("above_air", "climb"), ("soak", "soak")):
        o = obj("x", kind, callout=name)
        assert not steps.key_due(o, world) and steps.callout_now(o, world) is None
        assert steps.wait_label(o, world) == text.CALLOUT_WAITS[name].format(air=140.0)
    assert steps.check_quest(quest_of(obj("up", "above_air", callout="climb"), obj("soak", "soak", callout="soak"))) == []
    problems = steps.check_quest(quest_of(obj("soak", "soak", callout="chute"), obj("up", "above_air", callout="nope")))
    assert any("a soak step has no key" in p for p in problems)
    assert any("'nope' needs a text.CALLOUT_WAITS label" in p for p in problems)


def test_a_dry_tank_asks_for_no_throttle_on_the_way_down():
    from game.content.story import steps
    from game.sim import mission_world
    world = mission_world("cold_soak", time_of_day="night")
    world.place_in_orbit("earth", 30.0)
    v = world.vessel
    v.input_throttle = 1.0                                       # left at full after the climb burnt the tank dry
    land = obj("home", "land_near", site="pad", radius=200.0, max_speed=6.0, callout=steps.LANDING_CALLOUT)
    assert steps.callout_now(land, world) == "slower"           # fuel left: S, less throttle
    v.set_fuel_fraction(0.0)
    assert steps.callout_now(land, world) is None               # the Sample Kettle after its climb: nothing to press


# ================================================== a landing site gone by in orbit ("passed")
IO = stories.get("io_eruption")
IO_CAMP = IO.sites["camp"]


def io_orbit(ahead_m: float, speed_factor: float = 1.0) -> World:
    """The Io lander in its 40 m start orbit with the camp `ahead_m` metres ahead along the ground (negative:
    behind), engine off; `speed_factor` below 1 drops its low point into the ground (on its way down)."""
    from game.sim import mission_world
    world = mission_world("io_lander")
    radius = world.system.get("io").radius
    world.place_in_orbit("io", tuning.IO_ORBIT_ALT_M, angle=IO_CAMP.angle - ahead_m / radius)
    v = world.vessel
    v.vx *= speed_factor
    v.vy *= speed_factor
    v.input_throttle = 0.0
    return world


def coast(world: World, tracker: QuestTracker, seconds: float, pilot=None) -> list[StoryEvent]:
    out: list[StoryEvent] = []
    for _ in range(int(seconds / DT)):
        if pilot is not None:
            pilot(world)
        world.simulate(DT)
        out += tracker.observe(world.drain_events(), world)
        if tracker.finished:
            break
    return out


def failures(out: list[StoryEvent]) -> list[str]:
    return [e.reason for e in out if e.kind == "quest_failed"]


def test_a_lander_coasting_past_the_camp_in_orbit_fails_passed_once_it_is_a_radius_behind():
    from game.content.story import passing
    world = io_orbit(20.0)
    tracker = tracker_for(IO, "io_down")
    assert failures(tracker.observe([], world)) == []        # (Hale's "I see you" plays: it is near the camp)
    radius = tracker.flight.objectives[0].radius
    out = coast(world, tracker, 30.0)
    assert failures(out) == ["passed"] and tracker.failed_reason == "passed"
    behind = passing.ahead_m(world.vessel, IO_CAMP.angle)
    assert -radius - 1.0 < behind < -radius                  # the frame it went more than the radius past
    assert not world.vessel.landed and world.situation() == "orbiting"


def test_burning_past_the_camp_is_not_passed_but_cutting_the_engine_still_in_orbit_is():
    world = io_orbit(20.0)
    tracker = tracker_for(IO, "io_down")
    v = world.vessel
    v.sas_mode = "prograde"                                   # a gentle burn along the way: the orbit grows, never dips
    from game.content.story import passing

    def burn(world):                                          # on from 80 to 150 m past: across the 100 m mark
        v.input_throttle = 0.005 if -150.0 < passing.ahead_m(v, IO_CAMP.angle) < -80.0 else 0.0
    out = coast(world, tracker, 40.0, burn)
    assert failures(out) == ["passed"]                       # only once the engine was off, 150 m past
    assert -152.0 < passing.ahead_m(v, IO_CAMP.angle) < -148.0 and world.situation() == "orbiting"


def test_a_lander_on_its_way_down_past_the_camp_is_not_passed():
    from game.content.story import passing, steps
    world = io_orbit(5.0, speed_factor=0.93)                 # slowed: the low point 5 m under the ground
    assert steps.low_point_dips(world)
    tracker = tracker_for(IO, "io_down")
    v = world.vessel
    furthest = 0.0

    def watch(world):
        nonlocal furthest
        if not (v.landed or v.in_contact or v.destroyed):
            furthest = min(furthest, passing.ahead_m(v, IO_CAMP.angle))
    out = coast(world, tracker, 30.0, watch)
    assert furthest < -2.0 * tracker.flight.objectives[0].radius          # well past the camp, still flying ...
    assert "passed" not in failures(out) and "passed" not in kinds(out)    # ... and coming down: not "passed"


def test_starting_just_past_the_camp_waits_until_it_has_come_round_ahead():
    tracker = tracker_for(IO, "io_down")
    radius = tracker.flight.objectives[0].radius
    world = io_orbit(-radius - 1.0)                           # a radius and a metre past already: not this pass
    assert coast(world, tracker, 10.0) == [] and not tracker.finished
    world.place_in_orbit("io", tuning.IO_ORBIT_ALT_M, angle=IO_CAMP.angle - 10.0 / world.vessel.body.radius)
    assert failures(coast(world, tracker, 15.0)) == ["passed"]     # (half a lap on, the camp is ahead again)


def test_a_flight_that_does_not_fail_on_passed_never_does_and_a_passed_trigger_plays_once():
    landing = obj("land", "land_near", "io", site="camp", radius=100.0, max_speed=5.0)
    quiet = QuestTracker(quest_of(landing, fail_on=("crashed",)), sites=IO.sites)
    world = io_orbit(20.0)
    assert coast(world, quiet, 30.0) == [] and not quiet.finished
    told = QuestTracker(quest_of(landing, triggers=(Trigger("passed", "radio_passed"),), fail_on=("crashed",)),
                        sites=IO.sites)
    world = io_orbit(20.0)
    out = coast(world, told, 30.0)
    assert kinds(out) == ["radio_passed"] and not told.finished


def test_red_dusts_descent_fails_passed_past_the_base_and_its_hop_does_not():
    assert "passed" in RED.quests["down"].flight.fail_on and "passed" not in RED.quests["hop"].flight.fail_on
    from game.sim import missions
    world = missions.mission_world("red_dust_lander")
    missions.start_mission(world, "red_dust_lander")
    base = RED.sites["base"]
    radius = world.system.get("mars").radius
    world.place_in_orbit("mars", world.system.get("mars").low_orbit_altitude, angle=base.angle - 50.0 / radius)
    tracker = tracker_for(RED, "down")
    assert failures(coast(world, tracker, 5.0)) == ["passed"]       # 56 m/s: 150 m along the ground in under 3 s


def test_the_site_pass_rule_on_its_own():
    from types import SimpleNamespace
    from game.content.story.passing import SitePass, ahead_m
    body = SimpleNamespace(radius=100.0)

    def at(angle: float, side: float = 1.0, throttle: float = 0.0, **kw):
        return SimpleNamespace(x=100 * math.cos(angle), y=100 * math.sin(angle), body=body, input_throttle=throttle,
                               destroyed=kw.get("destroyed", False), landed=kw.get("landed", False),
                               in_contact=kw.get("in_contact", False), up_angle=lambda: angle,
                               tangential_speed=lambda: side)
    assert ahead_m(at(0.0), 0.5) == pytest.approx(50.0) and ahead_m(at(0.0, side=-1.0), 0.5) == pytest.approx(-50.0)
    assert ahead_m(at(0.0, side=0.0), 0.5) is None
    never = lambda: False                                                    # noqa: E731
    p = SitePass()
    assert not p.update(at(-0.3), 0.0, 20.0, never) and p.armed              # ahead: armed
    assert not p.update(at(0.1), 0.0, 20.0, never)                           # 10 m past: inside the radius
    assert not p.update(at(0.3, throttle=0.5), 0.0, 20.0, never)             # burning
    assert not p.update(at(0.3), 0.0, 20.0, lambda: True)                    # on its way down
    assert not p.update(at(0.3, in_contact=True), 0.0, 20.0, never)          # touching the ground
    assert p.update(at(0.3), 0.0, 20.0, never) and not p.armed               # in orbit, 30 m past: passed
    assert not p.update(at(0.35), 0.0, 20.0, never)                          # once a pass
    assert not p.update(at(-3.0), 0.0, 20.0, never) and p.armed             # round ahead again
    assert p.update(at(0.25), 0.0, 20.0, never)


# ================================================== a trigger for the air or the ground (Trigger.airborne)
def _out_now(tracker: QuestTracker, world: World) -> list[str]:
    tracker.clock.spend(tracker.clock.left)
    return kinds(tracker.observe([], world))


def test_the_eruption_says_pull_up_to_a_lander_in_the_air():
    tracker = tracker_for(IO, "io_down", Clock.for_story("io_eruption"))
    said = _out_now(tracker, io_orbit(200.0))
    assert "radio_erupts" in said and "radio_erupts_landed" not in said and tracker.clock.announced.count("out") == 1
    # the clock ran down past the warning too in that one frame: she has gone, so no "Under a minute" after it
    # (the newest line would win the radio strip)
    assert "radio_warning" not in said and tracker.clock.announced == ["out"]
    later = tracker_for(IO, "io_up", tracker.clock)                    # nor in a later flight
    assert "radio_warning" not in kinds(later.observe([], io_orbit(200.0)))


@pytest.mark.parametrize("quest_id", ["down", "hop", "up"])
def test_red_dusts_storm_jumping_to_zero_says_only_that_it_has_come(quest_id):
    """As Warm Ground's eruption (DECISIONS entry 83): a clock that runs out in one frame (a script, a test) plays
    the out's line alone, never "Under a minute to the storm" a moment after it (it cut the storm's line short)."""
    from game.sim import mission_world
    tracker = tracker_for(RED, quest_id, Clock.for_story("red_dust"))
    said = _out_now(tracker, mission_world("red_dust_lander"))
    assert "radio_storm_hits" in said and "radio_storm_warning" not in said
    assert tracker.clock.announced == ["out"]


def test_red_dusts_storm_run_down_still_warns_first():
    from game.sim import mission_world
    tracker = tracker_for(RED, "down", Clock.for_story("red_dust"))
    world = mission_world("red_dust_lander")
    clock = tracker.clock
    clock.spend(clock.left - tuning.CLOCK_WARN_S["red_dust"] - 1.0)       # a second before a minute is left
    assert kinds(tracker.observe([], world)) == []
    clock.spend(2.0)                                                   # under a minute
    assert "radio_storm_warning" in kinds(tracker.observe([], world))
    clock.spend(clock.left)
    assert "radio_storm_hits" in kinds(tracker.observe([], world)) and clock.announced[0] == "warning"


@pytest.mark.parametrize("touching", ["landed", "in_contact"])
def test_the_eruption_says_stay_put_to_a_lander_on_the_ground_and_only_once(touching):
    from game.sim import mission_world
    world = mission_world("io_lander")
    world.place_landed("io", IO_CAMP.angle + 0.3)
    v = world.vessel
    if touching == "in_contact":                              # touching down, not yet at rest
        v.landed, v.in_contact = False, True
    tracker = tracker_for(IO, "io_down", Clock.for_story("io_eruption"))
    said = _out_now(tracker, world)
    assert "radio_erupts_landed" in said and "radio_erupts" not in said
    assert tracker.clock.announced.count("out") == 1
    v.landed = v.in_contact = False                           # (lifted again: the moment has been said)
    assert "radio_erupts" not in kinds(tracker.observe([], world))
    assert tracker.clock.announced.count("out") == 1


def test_an_airborne_trigger_waits_for_its_place_and_an_unmarked_one_plays_anywhere():
    q = quest_of(obj("home", "land_anywhere"), triggers=(Trigger("start", "radio_ground", airborne=False),
                                                   Trigger("start", "radio_air", airborne=True),
                                                   Trigger("start", "radio_any")))
    on_pad = QuestTracker(q)
    assert kinds(on_pad.observe([], world_of())) == ["radio_ground", "radio_any"]
    world = world_of()
    world.place_in_orbit("earth", 200.0)
    assert kinds(QuestTracker(q).observe([], world)) == ["radio_air", "radio_any"]


# ================================================== a trigger for the chute as it is (Trigger.chute)
def test_a_chute_trigger_plays_only_while_the_chute_is_so_and_is_not_used_up_before():
    """Trigger.chute (Red Dust's "Then C for the chute", chute="packed"): with the chute armed the moment passes
    in silence and the trigger is left; with it packed it plays. A world without a chute has the word "none"."""
    from game.sim import mission_world
    q = quest_of(obj("land", "land_anywhere", body="mars"),
                 triggers=(Trigger("event:engine_off", "radio_chute", chute="packed"),
                           Trigger("event:engine_off", "radio_any")))
    world = mission_world("red_dust_lander")
    assert world.chute_state() == "packed"
    packed = QuestTracker(q)
    out = packed.observe([ev("engine_off", world.time)], world)
    assert kinds(out) == ["radio_chute", "radio_any"]
    assert [e.chute for e in out] == ["packed", None]             # the word goes with it: the director checks it
                                                                  # again as the line comes up (RadioLine.still)
    world.deploy_parachutes()                                     # C: armed (open, in the air and falling)
    assert world.chute_state() in ("armed", "open")
    armed = QuestTracker(q)
    assert kinds(armed.observe([ev("engine_off", world.time)], world)) == ["radio_any"]
    assert kinds(armed.observe([ev("engine_off", world.time)], world)) == []          # left, not used up ...
    later = mission_world("red_dust_lander")                      # ... (it would play once the word is right)
    assert kinds(armed.observe([ev("engine_off", later.time)], later)) == ["radio_chute"]
    bare = QuestTracker(quest_of(obj("land", "land_anywhere"),
                                 triggers=(Trigger("event:engine_off", "r", chute="none"),)))
    assert world_of().chute_state() == "none"
    assert kinds(bare.observe([ev("engine_off", 0.0)], world_of())) == ["r"]


def test_every_storys_chute_trigger_names_a_word_the_world_says():
    from game.content.story import quests
    used = [t.chute for s in map(stories.get, stories.STORY_ORDER) for qu in s.quests.values()
            for t in qu.flight.triggers if t.chute is not None]
    assert used and all(c in quests.CHUTE_STATES for c in used), used
