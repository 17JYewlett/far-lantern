"""The flight report (game/content/report.py): recorder, cause rules, firsts, the card dict.

Most tests feed the recorder made-up telemetry: a list of `Sample`s and a few
`SimEvent`s, exactly what the flight scene feeds it. Three at the end fly the
real simulation, to prove the events and numbers the rules expect are the
ones the sim produces.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from game import config
from game.content import strings, tuning
from game.content import report as rp
from game.content.key_words import keyboard as said_on_keys      # key words, as the keyboard says them
from game.content.report import FlightRecorder, FlightSummary, Logbook, Sample, build_report, classify
from game.sim.events import SimEvent

ROOT = Path(__file__).resolve().parents[1]
HOME = "earth"
NAMES = {"earth": "Earth", "moon": "the Moon", "jupiter": "Jupiter", "sol": "the Sun"}


# ----------------------------------------------------------------------------
# helpers: synthetic flights
# ----------------------------------------------------------------------------
def ev(kind: str, time: float = 0.0, **data) -> SimEvent:
    return SimEvent(kind, time, data)


def fall(rec: FlightRecorder, *, start: float = 0.0, seconds: float = 8.0, speed: float = 40.0,
         sideways: float = 0.0, throttle: float = 0.0, late_throttle: float | None = None,
         fuel: float = 0.5, engine_ok: bool = True, tilt_deg: float = 0.0, spin: float = 0.0,
         height: float = 300.0, body: str = HOME, step: float = 0.05) -> float:
    """Feed a descent: `seconds` of falling at `speed`, ending at the ground. Returns the end time."""
    n = int(round(seconds / step))
    t = start
    for i in range(n + 1):
        t = start + i * step
        left = seconds - i * step
        thr = late_throttle if (late_throttle is not None and left <= tuning.REPORT_LATE_SECONDS) else throttle
        rec.record(Sample(time=t, body_id=body, altitude=max(0.0, speed * left), height_home=height,
                          speed=math.hypot(speed, sideways), vertical_speed=-speed, horizontal_speed=sideways,
                          throttle=thr, fuel=fuel, tilt=math.radians(tilt_deg), spin=spin, engine_ok=engine_ok))
    return t


def crashed(rec: FlightRecorder, time: float, cause: str = "impact", body: str = HOME, speed: float = 40.0) -> FlightSummary:
    rec.note(ev("crash", time, cause=cause, body=body, speed=speed))
    return rec.summary()


def new_recorder(parts: int = 5, lifted: bool = True) -> FlightRecorder:
    rec = FlightRecorder(HOME)
    rec.reset(parts=parts)
    if lifted:
        rec.note(ev("liftoff", 0.0, body=HOME))
    return rec


# ----------------------------------------------------------------------------
# the recorder
# ----------------------------------------------------------------------------
def test_ring_buffer_keeps_about_ten_seconds():
    rec = FlightRecorder(HOME)
    for i in range(3000):                               # 50 s at 60 samples a second
        rec.record(Sample(time=i / 60.0, speed=float(i)))
    window = rec.window()
    span = window[-1].time - window[0].time
    assert tuning.REPORT_BUFFER_SECONDS - 0.5 <= span <= tuning.REPORT_BUFFER_SECONDS + 0.01
    # one sample per interval, not one per frame
    expected = tuning.REPORT_BUFFER_SECONDS / tuning.REPORT_SAMPLE_INTERVAL
    assert expected * 0.9 <= len(window) <= expected + 3
    assert window[-1] is rec.last                       # the newest sample is always included
    assert rec.max_speed == 2999.0                      # totals cover the whole flight, not just the buffer


def test_window_can_be_shortened_and_survives_time_going_backwards():
    rec = FlightRecorder(HOME)
    for i in range(600):
        rec.record(Sample(time=i / 60.0))
    late = rec.window(2.0)
    assert late and late[-1].time - late[0].time <= 2.0 + 1e-9
    rec.record(Sample(time=0.5))                        # a new world: time restarts
    assert [s.time for s in rec.window()] == [0.5]


def test_reset_forgets_everything():
    rec = new_recorder()
    end = fall(rec)
    crashed(rec, end)
    rec.reset(parts=3)
    s = rec.summary()
    assert s.outcome == "aloft" and s.parts_start == 3 and not s.lifted_off and s.max_height == 0.0
    assert rec.window() == []


def test_summary_without_any_telemetry_does_not_raise():
    rec = FlightRecorder(HOME)
    assert rec.summary().outcome == "aloft"
    rec.note(ev("crash", 1.0, cause="impact", body=HOME, speed=33.0))
    s = rec.summary()
    assert s.outcome == "crash" and s.arrival_speed == 33.0
    assert classify(s) in strings.REPORT_CRASH


def test_events_fill_the_whole_flight_facts():
    rec = new_recorder()
    rec.record(Sample(time=1.0, body_id=HOME, height_home=10.0, speed=5.0))
    rec.note(ev("atmo_exit", 8.0, body=HOME))
    rec.note(ev("orbit_reached", 40.0, body=HOME))
    rec.note(ev("soi_change", 600.0, **{"from": HOME, "to": "moon"}))
    rec.note(ev("soi_change", 900.0, **{"from": "moon", "to": HOME}))      # coming home is not a visit
    rec.note(ev("soi_change", 950.0, **{"from": HOME, "to": "moon"}))      # nor is a second arrival
    rec.record(Sample(time=1000.0, body_id="moon", height_home=13000.0, speed=20.0))
    s = rec.summary()
    assert s.lifted_off and s.left_atmosphere and s.reached_orbit
    assert s.visited == ("moon",)
    assert s.max_height == 13000.0 and s.max_speed == 20.0
    assert s.outcome == "aloft" and not s.at_home


# ----------------------------------------------------------------------------
# crash rules, one by one, from telemetry
# ----------------------------------------------------------------------------
def test_dry_tanks_is_not_enough_rocket():
    rec = new_recorder()
    rec.note(ev("fuel_out", 5.0, stages_left=0))
    end = fall(rec, start=20.0, fuel=0.0, engine_ok=False)
    s = crashed(rec, end)
    assert s.fuel_ran_out and classify(s) == "dry"
    card = build_report(s, name="Patient Kettle Mk I", flight_no=1, body_name="Earth")
    assert card["cause"] == "Not enough rocket."
    assert card["epithet"] == "the Briefly Airborne"
    assert "tank" in card["recommendation"]            # a real hint, not just a joke


def test_fuel_left_but_never_braked():
    rec = new_recorder()
    end = fall(rec, start=20.0, fuel=0.6, throttle=0.0)
    assert classify(crashed(rec, end)) == "no_brakes"


def test_braking_too_late():
    rec = new_recorder()
    end = fall(rec, start=20.0, fuel=0.6, throttle=0.0, late_throttle=1.0)
    s = crashed(rec, end)
    assert s.throttle_late >= tuning.REPORT_BURNING and classify(s) == "late_burn"


def test_tumbling():
    rec = new_recorder()
    end = fall(rec, start=20.0, spin=tuning.REPORT_SPIN + 1.0)
    assert classify(crashed(rec, end)) == "tumble"


def test_powered_dive():
    rec = new_recorder()
    end = fall(rec, start=20.0, throttle=1.0, tilt_deg=170.0)
    s = crashed(rec, end)
    assert s.dive_fraction >= tuning.REPORT_DIVE_FRACTION and classify(s) == "powered_dive"


def test_burning_nose_up_is_not_a_dive():
    rec = new_recorder()
    end = fall(rec, start=20.0, throttle=1.0, tilt_deg=5.0)
    s = crashed(rec, end)
    assert s.dive_fraction == 0.0 and classify(s) == "late_burn"


def test_came_straight_back_to_the_pad():
    rec = new_recorder()
    end = fall(rec, start=1.0, seconds=3.0, speed=12.0, height=15.0)
    s = crashed(rec, end)
    assert s.flight_time < tuning.REPORT_PAD_SECONDS and classify(s) == "pad_return"


def test_a_short_flight_that_ran_dry_is_about_the_fuel_not_the_pad():
    rec = new_recorder()
    rec.note(ev("fuel_out", 1.5, stages_left=0))
    end = fall(rec, start=1.0, seconds=3.0, speed=12.0, height=15.0, fuel=0.0, engine_ok=False)
    assert classify(crashed(rec, end)) == "dry"


def test_slow_but_lying_down():
    rec = new_recorder()
    end = fall(rec, start=30.0, speed=9.0, tilt_deg=70.0, late_throttle=0.2)
    assert classify(crashed(rec, end, cause="pod")) == "sideways"


def test_sideways_speed_is_the_skid():
    rec = new_recorder()
    end = fall(rec, start=30.0, speed=4.0, sideways=45.0, throttle=0.2)
    assert classify(crashed(rec, end)) == "skid"


def test_let_go_of_the_engine():
    rec = new_recorder()
    fall(rec, start=20.0, seconds=4.0, speed=30.0, fuel=0.7, engine_ok=True)
    rec.note(ev("staged", 24.0, stages_left=0))
    end = fall(rec, start=24.05, seconds=5.0, speed=40.0, fuel=0.0, engine_ok=False)
    s = crashed(rec, end)
    assert s.staged_away and classify(s) == "staged_away"


def test_dropping_a_dry_stage_is_not_letting_go_of_the_engine():
    rec = new_recorder()
    rec.note(ev("fuel_out", 20.0, stages_left=1))
    fall(rec, start=20.0, seconds=4.0, speed=30.0, fuel=0.0, engine_ok=False)
    rec.note(ev("staged", 24.0, stages_left=0))
    end = fall(rec, start=24.05, seconds=5.0, speed=40.0, fuel=0.0, engine_ok=False)
    s = crashed(rec, end)
    assert not s.staged_away and classify(s) == "dry"


@pytest.mark.parametrize("cause, rule, body", [("star", "star", "sol"), ("gas", "gas", "jupiter")])
def test_worlds_without_ground(cause, rule, body):
    rec = new_recorder()
    end = fall(rec, start=100.0, spin=9.0, fuel=0.0, engine_ok=False, body=body)   # everything else is wrong too
    s = crashed(rec, end, cause=cause, body=body)
    assert classify(s) == rule                          # ... but the specific cause wins
    for flight_no in (1, 2):                            # both phrasings
        card = build_report(s, name="X", flight_no=flight_no, body_name=NAMES[body])
        assert NAMES[body] in card["cause"] and "{" not in card["cause"] + card["recommendation"]
        assert card["cause"][0].isupper() and card["recommendation"][0].isupper()     # "the Sun" never opens a line


def test_nothing_fits_falls_back_to_the_generic_line():
    # no engine keeps "no_brakes" out, and an idle throttle keeps "late_burn" out
    s = FlightSummary(outcome="crash", cause="impact", body_id=HOME, home_id=HOME, flight_time=60.0,
                      max_height=500.0, arrival_speed=30.0, arrival_vertical=30.0, fuel_left=0.5,
                      engine_ok=False, throttle_late=0.0)
    assert classify(s) == rp.FALLBACK_CRASH
    card = build_report(s, name="X", flight_no=3)
    assert card["cause"] in strings.REPORT_CRASH["unknown"]["cause"]
    assert card["recommendation"] and card["epithet"]


def test_a_burn_in_the_last_half_second_is_a_late_burn_not_a_mystery():
    """Z half a second before the ground gives a mean late throttle between COASTING and BURNING."""
    assert tuning.REPORT_COASTING < 0.23 < tuning.REPORT_BURNING
    s = FlightSummary(outcome="crash", cause="impact", body_id="moon", home_id=HOME, flight_time=60.0,
                      max_height=500.0, arrival_speed=27.0, arrival_vertical=27.0, fuel_left=0.8,
                      engine_ok=True, throttle_late=0.23)
    assert classify(s) == "late_burn"
    # from telemetry: coasting, then full throttle for the last 0.5 s
    rec = new_recorder()
    end = fall(rec, start=20.0, body="moon", fuel=0.8, throttle=0.0)
    for i in range(1, 11):
        rec.record(Sample(time=end + 0.05 * i, body_id="moon", altitude=13.0 - i, height_home=300.0, speed=27.0,
                          vertical_speed=-27.0, throttle=1.0, fuel=0.8))
    s = crashed(rec, end + 0.5, body="moon")
    assert tuning.REPORT_COASTING < s.throttle_late < tuning.REPORT_BURNING
    assert classify(s) == "late_burn"


def test_above_the_air_and_back_down_with_fuel_is_about_the_second_burn():
    """Went to space, never made orbit, fell home with a working engine: teach the burn at the high point."""
    s = FlightSummary(outcome="crash", cause="impact", body_id=HOME, home_id=HOME, flight_time=30.0,
                      max_height=300.0, arrival_speed=70.0, arrival_vertical=70.0, fuel_left=0.4,
                      engine_ok=True, throttle_late=0.0, left_atmosphere=True)
    assert classify(s) == "fell_back"
    card = build_report(s, name="X", flight_no=1, body_name="Earth")
    assert card["epithet"] == "the Boomerang" and "high point" in card["recommendation"]
    # having been in orbit, or coming down on another world, it is plain "no brakes" again
    fields = dict(s.__dict__)
    assert classify(FlightSummary(**{**fields, "reached_orbit": True})) == "no_brakes"
    assert classify(FlightSummary(**{**fields, "body_id": "moon"})) == "no_brakes"
    assert classify(FlightSummary(**{**fields, "left_atmosphere": False})) == "no_brakes"
    # a late braking burn is still the more useful thing to say
    assert classify(FlightSummary(**{**fields, "throttle_late": 0.9})) == "late_burn"


def test_a_dry_stage_that_was_never_let_go_is_about_space_not_about_tanks():
    def crash_with(stages_left: int) -> FlightSummary:
        rec = new_recorder(parts=12)
        rec.note(ev("fuel_out", 5.0, stages_left=stages_left))
        end = fall(rec, start=20.0, seconds=3.0, fuel=0.0, engine_ok=False, body="moon")
        return crashed(rec, end, body="moon")

    s = crash_with(1)
    assert s.fuel_ran_out and s.stage_waiting and classify(s) == "unstaged"
    card = build_report(s, name="X", flight_no=1, body_name="the Moon")
    assert "Space" in said_on_keys(card["recommendation"]) and card["epithet"] == "the Overpacked"
    s = crash_with(0)
    assert not s.stage_waiting and classify(s) == "dry"
    # letting the dry stage go clears it: what happens next is judged on the new stage
    rec = new_recorder(parts=12)
    rec.note(ev("fuel_out", 5.0, stages_left=1))
    rec.note(ev("staged", 6.0, stages_left=0, dropped_parts=3))
    assert not rec.summary().stage_waiting


def test_priority_order_of_the_crash_rules():
    assert [r.id for r in rp.CRASH_RULES] == [
        "star", "gas", "staged_away", "tumble", "powered_dive", "pad_return",
        "sideways", "unstaged", "dry", "skid", "late_burn", "fell_back", "no_brakes"]
    # a tumbling, dry, sideways arrival is called a tumble: the specific beats the general
    rec = new_recorder()
    rec.note(ev("fuel_out", 5.0, stages_left=0))
    end = fall(rec, start=30.0, spin=5.0, fuel=0.0, engine_ok=False, sideways=60.0, speed=5.0)
    assert classify(crashed(rec, end)) == "tumble"
    # dry and skidding is about the fuel
    rec = new_recorder()
    rec.note(ev("fuel_out", 5.0, stages_left=0))
    end = fall(rec, start=30.0, fuel=0.0, engine_ok=False, sideways=60.0, speed=5.0)
    assert classify(crashed(rec, end)) == "dry"


def test_a_crash_is_judged_by_the_moment_before_the_first_knock():
    """Fins, engine and tank break off a moment before the pod does. That must not read as 'ran dry'."""
    rec = new_recorder()
    end = fall(rec, start=20.0, fuel=0.7, throttle=0.0, speed=19.0)
    rec.note(ev("part_destroyed", end + 0.02, part_id="engine"))
    rec.note(ev("touchdown", end + 0.02, speed=19.0, side_speed=0.0, tilt_deg=0.0))
    # the wreck tumbles on for a few frames with no engine and no tank
    for i in range(1, 20):
        rec.record(Sample(time=end + 0.02 * i, body_id=HOME, speed=6.0, vertical_speed=3.0, fuel=0.0,
                          engine_ok=False, spin=9.0, tilt=2.5, throttle=0.0))
    rec.note(ev("fuel_out", end + 0.1, stages_left=0))
    rec.note(ev("part_destroyed", end + 0.3, part_id="tank_l"))
    s = crashed(rec, end + 0.4, cause="pod", speed=12.0)
    assert not s.fuel_ran_out and s.engine_ok and s.max_spin < 1.0
    assert s.arrival_speed == pytest.approx(19.0)
    assert classify(s) == "no_brakes"
    assert s.parts_left == s.parts_start - 2            # the stat row still counts what broke


def test_parts_let_go_on_purpose_are_not_still_attached_and_not_broken():
    """An Explorer lands on five parts: two boosters fell away and a stage was dropped. Nothing broke."""
    rec = new_recorder(parts=12)
    rec.note(ev("booster_dropped", 8.0, parts=["booster", "decoupler"], side=1.0))
    rec.note(ev("booster_dropped", 8.0, parts=["booster", "decoupler"], side=-1.0))
    rec.note(ev("staged", 30.0, stages_left=0, dropped_parts=3))
    s = rec.summary()
    assert s.parts_start == 12 and s.parts_dropped == 7 and s.parts_left == 5
    assert s.parts_lost == 0                            # "lost" keeps meaning "broke off"
    s = landed(rec, 900.0, body="moon", parts=5)
    assert s.parts_left == 5 and s.parts_lost == 0
    assert classify(s) == "landed_far" and rp.stamp_for(s) == "textbook"
    card = build_report(s, name="X", flight_no=1, body_name="the Moon")
    assert (strings.REPORT_STATS["parts"], "5 of 12") in card["stats"]
    # one leg breaks on the way down: that one is lost, the seven let go are still not
    rec.note(ev("liftoff", 950.0, body="moon"))
    rec.note(ev("part_destroyed", 960.0, part_id="leg"))
    s = landed(rec, 961.0, body="moon", parts=4)
    assert s.parts_left == 4 and s.parts_lost == 1 and classify(s) == "landed_rough"
    # a summary built by hand, as older tests do, still reads as before
    assert FlightSummary(parts_start=5, parts_left=3).parts_lost == 2


def test_an_old_knock_is_forgotten():
    """A hard touchdown, then a long flight, then a crash: the crash is judged on its own."""
    rec = new_recorder()
    fall(rec, start=5.0, seconds=2.0, speed=3.0, fuel=0.9)
    rec.note(ev("touchdown", 7.0, speed=3.0))
    rec.note(ev("fuel_out", 30.0, stages_left=0))
    end = fall(rec, start=60.0, fuel=0.0, engine_ok=False)
    assert classify(crashed(rec, end)) == "dry"


# ----------------------------------------------------------------------------
# the gentle endings
# ----------------------------------------------------------------------------
def landed(rec: FlightRecorder, time: float, body: str = HOME, *, upright: bool = True, on_pad: bool = False,
           speed: float = 1.5, parts: int = 5) -> FlightSummary:
    rec.record(Sample(time=time - 0.5, body_id=body, altitude=3.0, height_home=3.0, speed=speed, vertical_speed=-speed))
    rec.note(ev("touchdown", time - 0.2, body=body, speed=speed, side_speed=0.2, tilt_deg=2.0, safe=True))
    rec.record(Sample(time=time, body_id=body, grounded=True))
    rec.note(ev("landed", time, body=body, upright=upright, on_pad=on_pad, tilt_deg=2.0, parts=parts))
    return rec.summary()


def test_landing_rules():
    rec = new_recorder()
    assert classify(landed(rec, 20.0, on_pad=True)) == "hop"

    rec = new_recorder()
    rec.note(ev("atmo_exit", 9.0, body=HOME))
    assert classify(landed(rec, 300.0)) == "home_from_space"

    rec = new_recorder()                                # it has been in orbit: do not tell it how to reach one
    rec.note(ev("atmo_exit", 9.0, body=HOME))
    rec.note(ev("orbit_reached", 40.0, body=HOME))
    assert classify(landed(rec, 300.0)) == "home_from_orbit"

    rec = new_recorder()
    s = landed(rec, 900.0, body="moon")
    assert not s.at_home and classify(s) == "landed_far"

    rec = new_recorder()
    rec.note_woke("moon")
    s = landed(rec, 900.0, body="moon")
    assert s.woke and classify(s) == "woke_world"
    # "other worlds are still asleep" is not said of the last one to wake
    some = build_report(s, name="X", flight_no=1, body_name="the Moon")["recommendation"]
    every = build_report(s, name="X", flight_no=1, body_name="the Moon", all_awake=True)["recommendation"]
    assert "still asleep" in some and every and "still asleep" not in every

    rec = new_recorder()
    rec.note_woke("moon")
    assert classify(landed(rec, 900.0, body="moon", upright=False)) == "landed_tipped"

    rec = new_recorder()
    rec.note(ev("part_destroyed", 19.0, part_id="fin"))
    s = landed(rec, 20.0)
    assert s.parts_lost == 1 and classify(s) == "landed_rough"


def test_landing_summary_uses_the_touchdown():
    rec = new_recorder()
    s = landed(rec, 20.0, speed=2.0)
    assert s.outcome == "landed" and s.upright
    assert s.arrival_vertical == pytest.approx(2.0) and s.arrival_horizontal == pytest.approx(0.2)
    card = build_report(s, name="X", flight_no=2, body_name="Earth")
    assert card["kind"] == "landed" and card["stamp"] == "TEXTBOOK"
    assert ("Space", "Carry on") in card["hints"]       # a celebration can be put away


def test_taking_off_again_clears_the_landing():
    rec = new_recorder()
    landed(rec, 20.0)
    rec.note(ev("liftoff", 25.0, body=HOME))
    assert rec.summary().outcome == "aloft"


def test_rough_landing_hint_quotes_the_real_landing_speeds():
    rec = new_recorder()
    rec.note(ev("part_destroyed", 19.0, part_id="engine"))
    card = build_report(landed(rec, 20.0), name="X", flight_no=1, body_name="Earth")
    assert f"{config.SAFE_LANDING_SPEED:g}" in card["recommendation"]
    assert f"{config.SAFE_LANDING_SPEED_NO_LEGS:g}" in card["recommendation"]
    assert card["stamp"] == "CLOSE ENOUGH"


def test_adrift_is_its_own_ending():
    rec = new_recorder()
    rec.note(ev("atmo_exit", 8.0, body=HOME))
    rec.note(ev("fuel_out", 13.0, stages_left=0))
    for i in range(100):
        rec.record(Sample(time=13.0 + i * 0.1, body_id=HOME, altitude=900.0 + 15.0 * i, height_home=900.0 + 15.0 * i,
                          speed=150.0, vertical_speed=150.0, fuel=0.0, engine_ok=False))
    rec.mark_adrift(23.0)
    s = rec.summary()
    assert s.outcome == rp.ADRIFT and classify(s) == rp.ADRIFT
    card = build_report(s, name="Tidy Button Mk I", flight_no=1, firsts=["First liftoff"], body_name="Earth")
    assert card["kind"] == "adrift" and card["epithet"] == "the Far-Flung"
    assert not any(label == strings.REPORT_STATS["arrival"] for label, _ in card["stats"])
    assert any(text == "Keep drifting" for _, text in card["hints"])
    # a later crash (into the star, say) takes over
    s = crashed(rec, 5000.0, cause="star", body="sol")
    assert s.outcome == "crash" and classify(s) == "star"


# ----------------------------------------------------------------------------
# wording
# ----------------------------------------------------------------------------
def test_every_rule_has_two_phrasings_a_hint_and_an_epithet():
    crash_ids = [r.id for r in rp.CRASH_RULES] + [rp.FALLBACK_CRASH, rp.ADRIFT]
    landed_ids = [r.id for r in rp.LANDED_RULES] + [rp.FALLBACK_LANDED]
    assert len(set(crash_ids)) == len(crash_ids)
    assert len(rp.CRASH_RULES) >= 10                    # "about ten" prioritised rules
    fill = {"body": "the Moon", "legs": "6", "bare": "2.5"}
    for table, ids in ((strings.REPORT_CRASH, crash_ids), (strings.REPORT_LANDED, landed_ids)):
        for rule_id in ids:
            entry = table[rule_id]
            causes = entry["cause"]
            assert len(causes) == 2 and causes[0] != causes[1], rule_id
            for text in (*causes, entry["hint"]):
                done = said_on_keys(text.format(**fill))    # only known placeholders (and key words)
                assert done.strip() and "{" not in done, rule_id
                assert not done[0].islower(), (rule_id, done)       # a name with its article never opens a line
            assert entry["epithet"].startswith("the "), rule_id
            assert len(entry["hint"]) > 20, rule_id     # a hint, not a shrug
    # no table entry is orphaned: every id is reachable from a rule
    assert set(strings.REPORT_CRASH) == set(crash_ids)
    assert set(strings.REPORT_LANDED) == set(landed_ids)


def test_epithets_are_unique():
    all_entries = list(strings.REPORT_CRASH.values()) + list(strings.REPORT_LANDED.values())
    epithets = [e["epithet"] for e in all_entries]
    assert len(set(epithets)) == len(epithets)


def test_phrasing_alternates_with_the_flight_number():
    s = FlightSummary(outcome="crash", cause="impact", body_id=HOME, home_id=HOME, flight_time=30.0,
                      max_height=200.0, fuel_ran_out=True, engine_ok=False)
    first = build_report(s, name="X", flight_no=1)["cause"]
    second = build_report(s, name="X", flight_no=2)["cause"]
    third = build_report(s, name="X", flight_no=3)["cause"]
    assert first == "Not enough rocket." and second != first and third == first
    assert build_report(s, name="X", flight_no=1, variant=1)["cause"] == second


def test_the_four_stamps():
    assert len(strings.REPORT_STAMPS) == 4
    assert {ink for _, ink in strings.REPORT_STAMPS.values()} == {"good", "warn", "bad", "info"}
    crash = FlightSummary(outcome="crash")
    ok = FlightSummary(outcome="landed", upright=True, parts_start=5, parts_left=5)
    tipped = FlightSummary(outcome="landed", upright=False, parts_start=5, parts_left=5)
    shorter = FlightSummary(outcome="landed", upright=True, parts_start=5, parts_left=3)
    assert rp.stamp_for(ok) == "textbook"
    assert rp.stamp_for(tipped) == "close" and rp.stamp_for(shorter) == "close"
    assert rp.stamp_for(crash) == "try" and rp.stamp_for(crash, new_firsts=2) == "progress"


def test_report_dict_is_what_the_card_draws():
    rec = new_recorder()
    rec.note(ev("fuel_out", 5.0, stages_left=0))
    end = fall(rec, start=20.0, fuel=0.0, engine_ok=False)
    card = build_report(crashed(rec, end), name="Patient Kettle Mk II", flight_no=7,
                        firsts=[f"first {i}" for i in range(9)], body_name="Earth")
    for key in ("name", "epithet", "flight_no", "world", "title", "stats", "cause", "recommendation",
                "firsts", "stamp", "stamp_kind", "hints"):
        assert key in card
    assert card["name"] == "Patient Kettle Mk II" and card["flight_no"] == 7 and card["world"] == "Earth"
    assert 1 <= len(card["stats"]) <= 7                 # the card shows at most seven rows
    assert all(isinstance(a, str) and isinstance(b, str) for a, b in card["stats"])
    assert card["firsts"] == [f"first {i}" for i in range(5, 9)]      # the most recent four
    assert card["stamp_kind"] in ("good", "warn", "bad", "info")
    assert card["hints"] == strings.REPORT_HINTS_CRASH
    json.dumps(card)                                    # plain data all the way down


def test_formatting_helpers():
    assert rp.fmt_distance(412.4) == "412 m" and rp.fmt_distance(14230.0) == "14.2 km"
    assert rp.fmt_speed(4.24) == "4.2 m/s" and rp.fmt_speed(87.4) == "87 m/s"
    assert rp.fmt_duration(41.9) == "0:41" and rp.fmt_duration(725) == "12:05" and rp.fmt_duration(3723) == "1:02:03"


# ----------------------------------------------------------------------------
# firsts and records
# ----------------------------------------------------------------------------
def test_firsts_are_given_once():
    book = Logbook()
    assert book.begin_flight() == 1
    s = FlightSummary(outcome="crash", body_id=HOME, home_id=HOME, lifted_off=True, max_height=80.0)
    assert book.claim(s, NAMES) == ["First liftoff"]
    assert book.claim(s, NAMES) == []                   # asking twice changes nothing

    assert book.begin_flight() == 2
    s = FlightSummary(outcome="crash", body_id=HOME, home_id=HOME, lifted_off=True, left_atmosphere=True,
                      reached_orbit=True, visited=("moon",), max_height=14000.0)
    lines = book.claim(s, NAMES)
    assert lines == ["First time above the air", "First orbit", "First visit to the Moon", "New height record: 14.0 km"]
    assert book.claim(s, NAMES) == []


def test_first_landings():
    book = Logbook()
    hop = FlightSummary(outcome="landed", body_id=HOME, home_id=HOME, lifted_off=True, upright=True,
                        parts_start=5, parts_left=5, max_height=30.0)
    assert book.claim(hop, NAMES) == ["First liftoff", "First landing in one piece"]
    moon = FlightSummary(outcome="landed", body_id="moon", home_id=HOME, lifted_off=True, upright=False,
                         parts_start=5, parts_left=5, max_height=30.0)
    assert book.claim(moon, NAMES) == ["First landing on the Moon"]        # even a sideways one counts
    assert book.claim(moon, NAMES) == []

    book = Logbook()                                    # the very first landing is on the moon: one line says both
    clean = FlightSummary(outcome="landed", body_id="moon", home_id=HOME, lifted_off=False, upright=True,
                          parts_start=5, parts_left=5)
    assert book.claim(clean, NAMES) == ["First landing on the Moon"]
    assert "landing" in book.firsts


def test_a_tipped_or_broken_landing_at_home_is_not_in_one_piece():
    book = Logbook(firsts={"liftoff"})
    tipped = FlightSummary(outcome="landed", body_id=HOME, home_id=HOME, lifted_off=True, upright=False)
    rough = FlightSummary(outcome="landed", body_id=HOME, home_id=HOME, lifted_off=True, parts_start=5, parts_left=4)
    assert book.claim(tipped, NAMES) == [] and book.claim(rough, NAMES) == []


def test_height_record_needs_something_to_beat():
    book = Logbook()
    first = FlightSummary(outcome="crash", lifted_off=True, max_height=300.0, body_id=HOME, home_id=HOME)
    assert "record" not in " ".join(book.claim(first, NAMES)).lower()       # the first flight is just a first flight
    assert book.best_height == 300.0
    barely = FlightSummary(outcome="crash", lifted_off=True, max_height=302.0, body_id=HOME, home_id=HOME)
    assert book.claim(barely, NAMES) == []              # within the margin
    better = FlightSummary(outcome="crash", lifted_off=True, max_height=900.0, body_id=HOME, home_id=HOME)
    assert book.claim(better, NAMES) == ["New height record: 900 m"]
    assert book.best_height == 900.0


def test_logbook_round_trips_through_json():
    book = Logbook()
    book.begin_flight()
    book.claim(FlightSummary(outcome="landed", body_id="moon", home_id=HOME, lifted_off=True, left_atmosphere=True,
                             visited=("moon",), max_height=13000.0), NAMES)
    again = Logbook.from_dict(json.loads(json.dumps(book.to_dict())))
    assert again.flights == 1 and again.firsts == book.firsts and again.best_height == book.best_height
    assert Logbook.from_dict(None).flights == 0
    assert Logbook.from_dict({"flights": "many", "firsts": 7}).firsts == set()


def test_firsts_saved_before_the_worlds_were_renamed_are_not_given_again():
    """A save from when the Moon was Nib (system_gen.LEGACY_IDS): its firsts are the Moon's now."""
    book = Logbook.from_dict({"flights": 2, "firsts": ["reach:nib", "landing:nib", "orbit"]})
    assert book.firsts == {"reach:moon", "landing:moon", "orbit"} and book.flights == 2
    again = FlightSummary(outcome="landed", body_id="moon", home_id=HOME, lifted_off=True, reached_orbit=True,
                          visited=("moon",), upright=True, parts_start=5, parts_left=5)
    assert book.claim(again, NAMES) == ["First liftoff"]          # only that is new: not the Moon's visit or landing
    gone = Logbook.from_dict({"firsts": ["reach:corra", "landing:corra", "orbit"]})
    assert gone.firsts == {"orbit"}                               # Tarn's second moon is gone, and its firsts with it


# ----------------------------------------------------------------------------
# isolation
# ----------------------------------------------------------------------------
def test_content_imports_without_pygame_or_moderngl():
    code = ("import sys; import game.content, game.content.report, game.content.names; "
            "bad = [m for m in ('pygame', 'moderngl') if m in sys.modules]; "
            "print(bad); sys.exit(1 if bad else 0)")
    done = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr


# ----------------------------------------------------------------------------
# the real simulation
# ----------------------------------------------------------------------------
def sample(world) -> Sample:
    """What the flight scene's adapter (game/scenes/hud_feed.telemetry_sample) sends, rebuilt from sim calls."""
    v = world.vessel
    stage = v.stage_fuel / v.stage_fuel_capacity if v.stage_fuel_capacity > 0.0 else v.fuel_fraction
    return Sample(time=world.time, body_id=v.body.id, altitude=max(0.0, v.altitude()),
                  height_home=max(0.0, v.altitude()), speed=v.speed(), vertical_speed=v.vertical_speed(),
                  horizontal_speed=v.horizontal_speed(), throttle=v.throttle, fuel=stage, tilt=v.tilt(),
                  spin=v.angular_velocity, engine_ok=v.max_thrust > 0.0 and v.stage_fuel > 0.0,
                  grounded=v.landed or v.in_contact)


def fly(world, rec: FlightRecorder, seconds: float, stop=None) -> None:
    """Step the sim at 60 frames a second, feeding the recorder as the scene does."""
    for _ in range(int(seconds * 60)):
        world.step(1.0 / 60.0)
        for event in world.drain_events():
            rec.note(event)
        if not world.vessel.destroyed:
            rec.record(sample(world))
        if stop is not None and stop(world):
            return


def test_real_sim_dry_fall_reads_as_not_enough_rocket(make_world):
    world = make_world("Starter")
    home = world.system.home
    world.place_in_orbit(home.id, 150.0, angle=world.system.pad_angle, fuel_fraction=0.0)
    v = world.vessel
    r = v.radius()
    v.vx, v.vy = -v.x / r * 30.0, -v.y / r * 30.0
    v.angle = v.hold_angle = v.up_angle()
    world.invalidate_prediction()
    rec = FlightRecorder(home.id)
    rec.reset(parts=len(v.design.parts))
    fly(world, rec, 30.0, stop=lambda w: w.vessel.destroyed)
    assert world.vessel.destroyed
    s = rec.summary()
    assert s.outcome == "crash" and s.cause in ("impact", "pod") and s.arrival_speed > 20.0
    assert classify(s) == "dry"


def test_real_sim_engine_cut_early_falls_back_with_fuel(make_world):
    world = make_world("Starter")
    rec = FlightRecorder(world.system.home.id)
    rec.reset(parts=len(world.vessel.design.parts))
    world.vessel.input_throttle = 1.0
    fly(world, rec, 6.0)
    world.vessel.input_throttle = 0.0
    fly(world, rec, 60.0, stop=lambda w: w.vessel.destroyed)
    assert world.vessel.destroyed
    s = rec.summary()
    assert s.lifted_off and not s.fuel_ran_out and s.engine_ok      # judged before the breakup
    assert classify(s) in ("fell_back", "pad_return")              # above the air and back, or never really away
    assert Logbook().claim(s, NAMES)[0] == "First liftoff"


def test_real_sim_gentle_moon_landing_is_a_celebration(make_world):
    world = make_world("Hopper")
    world.place_landed("moon", 1.0)
    v = world.vessel
    r = v.radius()
    v.x += v.x / r * 0.6
    v.y += v.y / r * 0.6
    v.landed = False
    v.in_contact = False
    world.invalidate_prediction()
    rec = FlightRecorder(world.system.home.id)
    rec.reset(parts=len(v.design.parts), has_legs=v.has_legs())
    fly(world, rec, 20.0, stop=lambda w: w.vessel.landed)
    assert world.vessel.landed and not world.vessel.destroyed
    s = rec.summary()
    assert s.outcome == "landed" and s.upright and s.body_id == "moon" and s.parts_lost == 0
    assert classify(s) == "landed_far"
    rec.note_woke("moon")
    card = build_report(rec.summary(), name="Hopeful Acorn Mk I", flight_no=4, body_name="the Moon",
                        firsts=Logbook().claim(rec.summary(), NAMES))
    assert card["rule"] == "woke_world" and card["epithet"] == "the Lamplighter"
    assert card["stamp"] == "TEXTBOOK" and "First landing on the Moon" in card["firsts"]
