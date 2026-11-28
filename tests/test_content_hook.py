"""The hook (game/content/discoveries.py and lantern.py): waking worlds and the flame instrument.

These are the checks the content layer's README lists as "checked so far" by
hand, kept here so they stay true. A fake particle sink stands in for the
renderer's ParticleSystem, so nothing needs a window.
"""
from __future__ import annotations

import json
import math

import pytest

from game import config
from game.content import Discoveries, LanternFlame, LanternInput, danger_score, strings, tuning
from game.sim import generate_system
from game.sim.events import SimEvent


class Sink:
    """Counts what the flame emits (the part of ParticleSystem that LanternFlame uses)."""

    def __init__(self) -> None:
        self.count = 0
        self.batches = 0
        self.emitted = 0

    def emit(self, x, y, vx, vy, life, size, color, **kwargs) -> None:
        self.batches += 1
        n = len(x) if hasattr(x, "__len__") else 1
        self.emitted += n
        self.count += n

    def update(self, dt: float) -> None:
        pass

    def clear(self) -> None:
        self.count = 0


def landed(body: str, upright: bool = True) -> SimEvent:
    return SimEvent("landed", 10.0, {"body": body, "angle": 1.0, "upright": upright, "on_pad": False})


# ----------------------------------------------------------------------------
# waking worlds
# ----------------------------------------------------------------------------
# With the hook switched off in config the generator leaves every world awake: nothing to test.
needs_hook = pytest.mark.skipif(not config.HOOK_AWAKEN, reason="config.HOOK_AWAKEN is off")


@pytest.fixture
def fresh_system():
    return generate_system()            # its own copy: these tests change how worlds look


@needs_hook
def test_other_worlds_start_dormant_and_home_is_awake(fresh_system):
    hook = Discoveries(fresh_system, enabled=True)
    home = fresh_system.home
    assert hook.is_awake(home.id) and home.visual.awaken == 1.0
    assert not hook.is_awake("moon") and fresh_system.get("moon").visual.awaken < 0.5
    awake, total = hook.progress()
    assert awake == 0 and total == len(hook.candidates()) >= 3


@needs_hook
def test_first_landing_wakes_a_world_once(fresh_system):
    hook = Discoveries(fresh_system, enabled=True)
    found = hook.on_event(landed("moon"))
    assert len(found) == 1 and found[0].body_id == "moon" and found[0].line == strings.AWAKEN["moon"]
    assert found[0].awake == 1 and not found[0].echo
    assert hook.on_event(landed("moon")) == []          # a second landing is not news
    assert hook.on_event(landed(fresh_system.home.id)) == []        # nor is landing at home
    assert hook.on_event(SimEvent("touchdown", 1.0, {"body": "mars"})) == []      # only coming to rest counts


@needs_hook
def test_waking_only_ever_brightens_and_finishes(fresh_system):
    hook = Discoveries(fresh_system, enabled=True)
    visual = fresh_system.get("moon").visual
    start = visual.awaken
    hook.on_event(landed("moon"))
    seen = [start]
    for _ in range(int((tuning.AWAKEN_SECONDS + 1.0) * 60)):
        hook.update(1.0 / 60.0)
        seen.append(visual.awaken)
    assert all(b >= a - 1e-12 for a, b in zip(seen, seen[1:]))
    assert seen[-1] == pytest.approx(1.0)
    assert seen[30] < 0.9                               # it blooms over seconds, it does not snap


@needs_hook
def test_a_moon_wakes_its_giant_a_moment_later(fresh_system):
    hook = Discoveries(fresh_system, enabled=True)
    assert [d.body_id for d in hook.on_event(landed("io"))] == ["io"]
    echoes = []
    for _ in range(int((tuning.AWAKEN_ECHO_DELAY + 0.5) * 60)):
        echoes += hook.update(1.0 / 60.0)
    assert [d.body_id for d in echoes] == ["jupiter"] and echoes[0].echo
    assert hook.is_awake("jupiter")
    assert not hook.is_awake("europa")                  # its other moon sleeps on until it is landed on


@needs_hook
def test_awake_worlds_round_trip_through_json(fresh_system):
    hook = Discoveries(fresh_system, enabled=True)
    hook.on_event(landed("moon"))
    saved = json.loads(json.dumps(hook.to_dict()))
    other = generate_system()
    again = Discoveries(other, enabled=True)
    again.load(saved)
    assert again.is_awake("moon") and other.get("moon").visual.awaken == 1.0
    assert not again.is_awake("mars")
    assert again.on_event(landed("moon")) == []         # already awake after loading


@needs_hook
def test_a_world_woken_before_the_worlds_were_renamed_is_still_awake(fresh_system):
    """A save from when the Moon was Nib (system_gen.LEGACY_IDS): the world it became wakes, by its new id."""
    hook = Discoveries(fresh_system, enabled=True)
    hook.load({"awake": ["nib"]})
    assert hook.is_awake("moon") and fresh_system.get("moon").visual.awaken == 1.0
    assert "nib" not in hook.awake and hook.to_dict() == {"awake": sorted({fresh_system.home.id, "moon"})}
    assert not hook.is_awake("mars") and hook.on_event(landed("moon")) == []
    assert hook.wake("nib") == []                     # nor by its old name (that once woke it a second time)
    gone = Discoveries(generate_system(), enabled=True)
    gone.load({"awake": ["corra"]})                   # Tarn's second moon has no successor: nothing wakes
    assert gone.to_dict() == {"awake": [gone.system.home.id]} and not gone.is_awake("europa")


def test_hook_switched_off_does_nothing(fresh_system):
    hook = Discoveries(fresh_system, enabled=False)
    assert hook.on_event(landed("moon")) == [] and hook.wake("moon") == []


@needs_hook
def test_sideways_landing_still_counts(fresh_system):
    found = Discoveries(fresh_system, enabled=True).on_event(landed("europa", upright=False))
    assert len(found) == 1 and found[0].line


# ----------------------------------------------------------------------------
# the flame instrument
# ----------------------------------------------------------------------------
def test_danger_is_zero_when_all_is_well():
    assert danger_score(LanternInput()) == 0.0                              # on the pad
    assert danger_score(LanternInput(grounded=False, in_orbit=True, altitude=200.0, felt_forward=0.0)) == 0.0
    assert danger_score(LanternInput(grounded=True, vertical_speed=-90.0, spin=9.0, fuel_fraction=0.0)) == 0.0


def test_danger_rises_with_a_fall_that_cannot_be_stopped():
    safe = LanternInput(grounded=False, altitude=500.0, vertical_speed=-10.0, brake_decel=8.0)
    late = LanternInput(grounded=False, altitude=20.0, vertical_speed=-60.0, brake_decel=8.0)
    no_engine = LanternInput(grounded=False, altitude=30.0, vertical_speed=-40.0, brake_decel=None)
    assert danger_score(safe) < 0.2
    assert danger_score(late) == 1.0
    assert danger_score(no_engine) == 1.0
    # monotonic in height for a fixed fall
    scores = [danger_score(LanternInput(grounded=False, altitude=h, vertical_speed=-40.0, brake_decel=8.0))
              for h in (800.0, 400.0, 200.0, 100.0, 50.0)]
    assert scores == sorted(scores)


def test_low_fuel_worries_but_never_panics_alone():
    dry = danger_score(LanternInput(grounded=False, altitude=300.0, vertical_speed=20.0, fuel_fraction=0.0))
    assert 0.3 < dry <= tuning.LANTERN_FUEL_WEIGHT + 1e-9
    in_orbit = danger_score(LanternInput(grounded=False, in_orbit=True, altitude=300.0, fuel_fraction=0.0))
    assert in_orbit < dry


def test_tumbling_is_frightening():
    lo, hi = tuning.LANTERN_SPIN_RANGE
    assert danger_score(LanternInput(grounded=False, altitude=300.0, spin=lo * 0.9)) == 0.0
    assert danger_score(LanternInput(grounded=False, altitude=300.0, spin=-hi)) == 1.0


def burn(flame: LanternFlame, inp: LanternInput, seconds: float) -> None:
    for _ in range(int(seconds * 60)):
        flame.update(1.0 / 60.0, (36.0, 606.0, 74.0, 76.0), inp)


def test_flame_emits_in_one_batch_per_frame_and_stops_when_snuffed():
    sink = Sink()
    flame = LanternFlame(sink, reference_gravity=9.0)
    burn(flame, LanternInput(), 1.0)
    assert flame.lit
    assert sink.batches <= 60 + 2                       # one emit call a frame, not one per particle
    assert sink.emitted == pytest.approx(tuning.LANTERN_RATE, rel=0.25)
    flame.snuff()
    assert not flame.lit
    before = sink.emitted
    burn(flame, LanternInput(), 1.0)
    assert sink.emitted - before <= 40                  # a puff of smoke at most, then nothing
    flame.relight()
    assert flame.lit
    burn(flame, LanternInput(), 0.5)
    assert sink.emitted - before > 60


def test_flame_rounds_into_a_calm_sphere_in_free_fall_and_leans_under_push():
    flame = LanternFlame(Sink(), reference_gravity=9.0)
    burn(flame, LanternInput(), 1.0)
    assert flame.calm < 0.1                             # standing on the pad: an ordinary flame
    burn(flame, LanternInput(felt_forward=0.0, grounded=False, in_orbit=True, altitude=200.0), 2.0)
    assert flame.calm > 0.9                             # coasting: the blue sphere
    pushed = LanternInput(felt_forward=20.0, felt_left=6.0, grounded=False, altitude=50.0, vertical_speed=30.0)
    burn(flame, pushed, 1.0)
    assert flame.calm < 0.1 and abs(flame.lean) > 0.2 and flame.squash > 0.0
    lean_left = flame.lean
    burn(flame, LanternInput(felt_forward=20.0, felt_left=-6.0, grounded=False, altitude=50.0, vertical_speed=30.0), 1.0)
    assert math.copysign(1.0, flame.lean) == -math.copysign(1.0, lean_left)     # it leans away from the push


def test_hook_switches_exist_in_config():
    assert isinstance(config.HOOK_AWAKEN, bool) and isinstance(config.HOOK_LANTERN, bool)
    assert isinstance(config.FLIGHT_REPORT, bool) and isinstance(config.COLD_OPEN, bool)
