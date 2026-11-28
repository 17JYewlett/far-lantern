"""The gain logic (LayerMixer) and the offline mixdown. Pure Python and numpy: no audio device."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import config  # noqa: E402
from game.audio import AudioState, LayerMixer, analysis, build_bank, offline, tuning  # noqa: E402
from game.audio.mixing import orbit_position  # noqa: E402

DT = 1.0 / 60.0
SPACE = dict(air=0.0, landed=False, altitude=300.0)


def settle(mixer: LayerMixer, state: AudioState, seconds: float = 12.0) -> dict[str, float]:
    gains: dict[str, float] = {}
    for _ in range(int(seconds / DT)):
        gains = mixer.step(DT, state)
    return gains


def test_default_state_is_quiet_with_a_faint_pad():
    gains = settle(LayerMixer(), AudioState())
    assert gains["pad"] == pytest.approx(tuning.PAD_GROUND, abs=0.01)
    assert all(gains[name] == 0.0 for name in tuning.LAYERS if name != "pad")


def test_engine_follows_throttle():
    levels = [settle(LayerMixer(), AudioState(throttle=t, landed=False))["engine"] for t in (0.0, 0.25, 0.5, 1.0)]
    assert levels[0] == 0.0
    assert levels == sorted(levels)
    assert levels[-1] == pytest.approx(1.0, abs=0.01)


def test_hull_version_takes_over_as_air_thins():
    thick = settle(LayerMixer(), AudioState(throttle=1.0, air=1.0, landed=False))
    thin = settle(LayerMixer(), AudioState(throttle=1.0, air=0.1, landed=False))
    vacuum = settle(LayerMixer(), AudioState(throttle=1.0, air=0.0, landed=False))
    assert thick["engine"] > 0.99 and thick["engine_hull"] < 0.01
    assert 0.0 < thin["engine"] < thick["engine"] and thin["engine_hull"] > thin["engine"]
    assert vacuum["engine"] < 0.01 and vacuum["engine_hull"] > 0.99
    for gains in (thick, thin, vacuum):          # equal power all the way across
        assert gains["engine"] ** 2 + gains["engine_hull"] ** 2 == pytest.approx(1.0, abs=0.02)


def test_wind_follows_dynamic_pressure():
    levels = [settle(LayerMixer(), AudioState(dynamic_pressure=q, landed=False))["wind"] for q in (0.0, 0.2, 0.6, 1.0, 3.0)]
    assert levels[0] == 0.0
    assert levels == sorted(levels)
    assert levels[-1] == pytest.approx(1.0, abs=0.01)       # clamped


def test_pad_opens_up_in_space():
    ground = settle(LayerMixer(), AudioState(air=1.0))["pad"]
    space = settle(LayerMixer(), AudioState(air=0.0))["pad"]
    assert space == pytest.approx(1.0, abs=0.01)
    assert 0.0 < ground < space


def test_orbit_position_runs_from_uneasy_to_the_fifth():
    last = len(tuning.ORBIT_INTERVALS) - 1
    assert orbit_position(-5.0 * tuning.ORBIT_FAR_M) == 0.0
    assert orbit_position(-tuning.ORBIT_FAR_M) == 0.0
    assert orbit_position(0.0) == pytest.approx(last)
    assert orbit_position(500.0) == pytest.approx(last)
    positions = [orbit_position(c) for c in range(-1000, 1, 50)]
    assert positions == sorted(positions)
    assert orbit_position(-100.0, scale=200.0) == pytest.approx(last / 2.0)      # a small world rescales the mapping


def test_each_interval_has_a_plateau_where_it_plays_alone():
    step = tuning.ORBIT_FAR_M / (len(tuning.ORBIT_INTERVALS) - 1)
    for i, name in enumerate(tuning.ORBIT_UPPER_LAYERS[1:-1], start=1):
        for nudge in (-0.25, 0.0, 0.25):                     # a quarter of a step either side of its centre
            clearance = -tuning.ORBIT_FAR_M + (i + nudge) * step
            gains = settle(LayerMixer(), AudioState(periapsis_clearance=clearance, **SPACE), seconds=8.0)
            assert gains[name] > 0.99, (name, nudge)
            assert all(gains[other] < 0.01 for other in tuning.ORBIT_UPPER_LAYERS if other != name), (name, nudge)


def test_orbit_tones_are_silent_when_they_do_not_apply():
    for state in (AudioState(periapsis_clearance=None, **SPACE),
                  AudioState(periapsis_clearance=-300.0, air=0.0, altitude=300.0, landed=True),
                  AudioState(periapsis_clearance=-300.0, air=1.0, altitude=300.0, landed=False),      # thick air
                  AudioState(periapsis_clearance=math.nan, **SPACE)):
        gains = settle(LayerMixer(), state)
        assert all(gains[name] == 0.0 for name in tuning.LAYERS if name.startswith("orbit")), state


def test_far_below_plays_the_first_interval_and_near_the_top_plays_the_fifth():
    far = settle(LayerMixer(), AudioState(periapsis_clearance=-2000.0, **SPACE))
    near = settle(LayerMixer(), AudioState(periapsis_clearance=-1.0, **SPACE))
    uppers = tuning.ORBIT_UPPER_LAYERS
    assert far["orbit_root"] > 0.99 and far[uppers[0]] > 0.99
    assert all(far[name] < 0.01 for name in uppers[1:])
    assert near["orbit_root"] > 0.99 and near[uppers[-1]] > 0.99
    assert all(near[name] < 0.01 for name in uppers[:-1])
    assert far["orbit_chord"] == 0.0 and near["orbit_chord"] == 0.0


def test_cross_fade_between_intervals_keeps_even_loudness():
    for clearance in range(-1000, 0, 37):
        gains = settle(LayerMixer(), AudioState(periapsis_clearance=float(clearance), **SPACE), seconds=8.0)
        power = sum(gains[name] ** 2 for name in tuning.ORBIT_UPPER_LAYERS)
        assert power == pytest.approx(1.0, abs=0.03), clearance
        assert sum(gains[name] > 0.02 for name in tuning.ORBIT_UPPER_LAYERS) <= 2      # never a three-note cluster


def test_orbit_resolves_to_the_chord_when_periapsis_clears():
    mixer = LayerMixer()
    settle(mixer, AudioState(periapsis_clearance=-200.0, **SPACE))
    assert not mixer.resolved
    swell = settle(mixer, AudioState(periapsis_clearance=10.0, **SPACE), seconds=2.5)
    assert mixer.resolved
    assert swell["orbit_chord"] > 0.9
    assert swell["orbit_root"] < 0.3 and all(swell[name] < 0.05 for name in tuning.ORBIT_UPPER_LAYERS)
    later = settle(mixer, AudioState(periapsis_clearance=10.0, **SPACE), seconds=40.0)
    assert later["orbit_chord"] == pytest.approx(tuning.CHORD_SUSTAIN, abs=0.02)     # it settles, it does not drone
    assert later["orbit_root"] == 0.0


def test_resolve_has_hysteresis():
    mixer = LayerMixer()
    settle(mixer, AudioState(periapsis_clearance=5.0, **SPACE), seconds=1.0)
    assert mixer.resolved
    settle(mixer, AudioState(periapsis_clearance=-0.5 * tuning.ORBIT_HYSTERESIS_M, **SPACE), seconds=1.0)
    assert mixer.resolved                        # a wobble around zero does not flicker the chord
    settle(mixer, AudioState(periapsis_clearance=-2.0 * tuning.ORBIT_HYSTERESIS_M, **SPACE), seconds=1.0)
    assert not mixer.resolved


def test_uneasy_intervals_fade_near_the_ground_but_the_chord_does_not():
    low = settle(LayerMixer(), AudioState(periapsis_clearance=-500.0, air=0.0, landed=False, altitude=5.0))
    assert low["orbit_root"] == 0.0
    low_orbit = settle(LayerMixer(), AudioState(periapsis_clearance=8.0, air=0.0, landed=False, altitude=5.0), seconds=2.0)
    assert low_orbit["orbit_chord"] > 0.5


def test_orbit_switch_turns_the_instrument_off(monkeypatch):
    monkeypatch.setattr(tuning, "ORBIT_RESOLVE_ENABLED", False)
    gains = settle(LayerMixer(), AudioState(periapsis_clearance=-300.0, **SPACE))
    assert all(gains[name] == 0.0 for name in tuning.LAYERS if name.startswith("orbit"))


def test_pause_ducks_the_continuous_layers():
    state = dict(throttle=1.0, air=0.0, dynamic_pressure=0.5, landed=False, altitude=300.0, periapsis_clearance=20.0)
    playing = settle(LayerMixer(), AudioState(**state), seconds=3.0)
    mixer = LayerMixer()
    settle(mixer, AudioState(**state), seconds=3.0)
    paused = settle(mixer, AudioState(paused=True, **state), seconds=3.0)
    assert paused["engine_hull"] < 0.01 and paused["wind"] < 0.01
    assert 0.0 < paused["pad"] < 0.5 * playing["pad"]
    assert 0.0 < paused["orbit_chord"] < 0.5 * playing["orbit_chord"]
    resumed = settle(mixer, AudioState(**state), seconds=3.0)
    assert resumed["engine_hull"] == pytest.approx(playing["engine_hull"], abs=0.02)


def test_high_warp_ducks_and_low_warp_ducks_less():
    state = dict(dynamic_pressure=1.0, air=0.0, landed=False, altitude=300.0)
    gains = {w: settle(LayerMixer(), AudioState(warp=w, **state)) for w in config.WARP_LEVELS}
    winds = [gains[w]["wind"] for w in config.WARP_LEVELS]
    pads = [gains[w]["pad"] for w in config.WARP_LEVELS]
    assert winds[0] == pytest.approx(1.0, abs=0.01) and pads[0] == pytest.approx(1.0, abs=0.01)
    assert winds == sorted(winds, reverse=True) and pads == sorted(pads, reverse=True)
    rails = [w for w in config.WARP_LEVELS if w > config.PHYSICS_WARP_MAX]
    for w in rails:                              # every on-rails level is fully ducked
        assert gains[w]["wind"] == pytest.approx(tuning.DUCK_WARP["world"], abs=0.01)
        assert gains[w]["pad"] == pytest.approx(tuning.DUCK_WARP["music"], abs=0.01)


def test_gains_ease_instead_of_jumping():
    mixer = LayerMixer()
    previous = mixer.step(DT, AudioState())
    biggest = 0.0
    hard_cut = [AudioState(throttle=1.0, dynamic_pressure=1.0, landed=False), AudioState(paused=True),
                AudioState(periapsis_clearance=-900.0, **SPACE), AudioState(periapsis_clearance=50.0, **SPACE), AudioState()]
    for state in hard_cut:                       # each change is instantaneous in the input
        for _ in range(90):
            gains = mixer.step(DT, state)
            biggest = max(biggest, max(abs(gains[n] - previous[n]) for n in tuning.LAYERS))
            previous = gains
    assert biggest < 0.2
    first = LayerMixer().step(DT, AudioState(throttle=1.0, landed=False))["engine"]
    assert first < 0.1                           # the very first frame of a fade is the gentlest


def test_all_gains_stay_in_range_for_wild_input():
    mixer = LayerMixer()
    for state in (AudioState(throttle=9.0, air=-3.0, dynamic_pressure=50.0, warp=-4.0, landed=False,
                             periapsis_clearance=1e12, altitude=-1e9),
                  AudioState(throttle=math.nan, air=math.nan, dynamic_pressure=math.inf, warp=math.nan, landed=False,
                             periapsis_clearance=-math.inf, altitude=math.nan, vertical_speed=math.nan)):
        for dt in (DT, 0.0, -1.0, 100.0, math.nan):
            gains = mixer.step(dt, state)
            assert all(0.0 <= g <= 1.0 and math.isfinite(g) for g in gains.values())


def test_landing_tick_is_off_by_default_and_quickens_when_on(monkeypatch):
    def ticks(altitude: float, descent: float, seconds: float = 4.0) -> int:
        mixer, count = LayerMixer(), 0
        for _ in range(int(seconds / DT)):
            mixer.step(DT, AudioState(altitude=altitude, vertical_speed=-descent, landed=False, air=0.0))
            count += mixer.tick_due
        return count

    assert not config.AUDIO_LANDING_TICK
    assert ticks(40.0, 8.0) == 0
    monkeypatch.setattr(tuning, "LANDING_TICK_ENABLED", True)
    slow, fast = ticks(100.0, 10.0), ticks(20.0, 10.0)
    assert 0 < slow < fast
    assert ticks(100.0, -5.0) == 0               # climbing
    assert ticks(5000.0, 10.0) == 0              # far too high
    assert ticks(0.2, 10.0) == 0                 # already on the ground, near enough


def test_demo_flight_mixdown_does_not_clip():
    bank = build_bank()
    script, cues, seconds = offline.demo_flight()
    mix, history = offline.mixdown(bank, script, seconds, cues)
    assert len(history) == int(seconds * 60)
    assert analysis.peak(mix) <= 0.98
    assert analysis.dc_offset(mix) < 0.002
    assert analysis.rms(mix) > 0.02                                             # and it is not silent either
    assert max(h["orbit_chord"] for h in history) > 0.9                         # the flight does reach orbit
    assert max(h["wind"] for h in history) > 0.8
