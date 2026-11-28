"""The world clock: the sun's height over the pad, and starting a World at a time of day."""
from __future__ import annotations

import math

import pytest

from game import config
from game.sim import World, clock, generate_system, starter_designs


@pytest.fixture(scope="module", params=["tarn", "red_dust"])
def named(request):
    return generate_system(system=request.param)


def test_every_named_time_of_day_has_its_sun_height_and_direction(named):
    for name, (elevation, rising) in config.SIM_TIME_OF_DAY.items():
        t = clock.start_time(named, name)
        assert 0.0 <= t < clock.day_length(named)
        assert math.degrees(clock.sun_elevation(named, t)) == pytest.approx(elevation, abs=1e-6)
        assert clock.sun_rising(named, t) is rising
        assert clock.time_of_day(named, t) == name


def test_start_time_after_a_moment_comes_round_again(named):
    first = clock.start_time(named, "dawn")
    later = clock.start_time(named, "dawn", after=first + 1.0)
    assert later == pytest.approx(first + clock.day_length(named), rel=1e-9)
    assert clock.start_time(named, "dawn", after=first) == pytest.approx(first)


def test_a_story_lasts_minutes_while_the_sun_moves_a_few_degrees(named):
    t = clock.start_time(named, "dawn")
    moved = math.degrees(clock.sun_elevation(named, t + 300.0) - clock.sun_elevation(named, t))
    assert 0.0 < moved < 4.0                                  # dawn stays dawn for a whole story


def test_tarns_default_clock_is_the_morning_the_game_always_had():
    system = generate_system()
    assert math.degrees(clock.sun_elevation(system, 0.0)) == pytest.approx(65.0)
    assert clock.sun_rising(system, 0.0) and clock.time_of_day(system, 0.0) == "day"
    assert clock.day_length(system) == pytest.approx(system.home.orbit_period)


def test_a_world_can_start_at_a_chosen_time():
    system = generate_system()
    t0 = clock.start_time(system, "night")
    w = World(system, starter_designs()["Starter"], start_time=t0)
    assert w.time == pytest.approx(t0)
    assert w.on_pad() and w.vessel.up_angle() == pytest.approx(system.pad_angle)
    w.vessel.input_throttle = 1.0
    w.simulate(3.0)
    assert w.time == pytest.approx(t0 + 3.0) and any(e.kind == "liftoff" for e in w.drain_events())


def test_clock_errors_are_clear():
    system = generate_system()
    with pytest.raises(ValueError):
        clock.start_time(system, "teatime")
    with pytest.raises(ValueError):
        system.home = system.get("nib")        # a moon's sky is not modelled
        clock.sun_elevation(system, 0.0)
