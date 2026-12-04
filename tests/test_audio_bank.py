"""The synthesised sound bank, checked by numbers (nobody can listen in a test run).

Pure numpy: no audio device is touched.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import config  # noqa: E402
from game.audio import SOUND_NAMES, analysis, build_bank, dsp, tuning  # noqa: E402
from game.audio.loops import root_hz  # noqa: E402

PEAK_LIMIT = 0.98


@pytest.fixture(scope="module")
def bank():
    return build_bank()


@pytest.fixture(scope="module")
def stats(bank):
    return {name: analysis.measure(clip) for name, clip in bank.clips.items()}


def test_bank_has_every_layer_and_every_one_shot(bank):
    assert [c.name for c in bank.loops()] == list(tuning.LAYERS)
    assert {c.name for c in bank.one_shots()} == set(SOUND_NAMES)
    for clip in bank.clips.values():
        assert clip.samples.dtype == np.float32
        assert clip.samples.ndim == 2 and clip.samples.shape[1] == 2
        assert np.isfinite(clip.samples).all()
        assert clip.sample_rate == tuning.SAMPLE_RATE


def test_synthesis_is_fast(bank):
    # The budget is one second (tools/audio_check.py enforces that and measures about 0.3 s).
    # The limit here is looser so a busy machine does not fail the suite.
    assert min(bank.build_seconds, build_bank().build_seconds) < 2.0


def test_bank_is_deterministic(bank):
    again = build_bank()
    for name, clip in bank.clips.items():
        assert np.array_equal(clip.samples, again.clips[name].samples), name


def test_no_clip_can_clip(stats):
    for s in stats.values():
        assert s.peak <= PEAK_LIMIT, f"{s.name} peaks at {s.peak:.3f}"
        assert s.rms > 0.005, f"{s.name} is silent"


def test_no_dc_offset(stats):
    for s in stats.values():
        assert s.dc < 0.002, f"{s.name} has DC {s.dc:.5f}"


def test_loops_have_no_seam(stats):
    for s in stats.values():
        if s.loop:
            # the jump from the last sample to the first is no bigger than an ordinary step inside the loop
            assert s.seam_ratio < 4.0, f"{s.name} seam ratio {s.seam_ratio:.2f}"
            assert s.seam_jump <= s.max_step + 1e-9, s.name


def test_loops_are_long_enough_not_to_sound_like_loops(bank):
    for clip in bank.loops():
        assert clip.duration > 5.0, clip.name


def test_one_shots_start_and_end_at_zero(stats):
    for s in stats.values():
        if not s.loop:
            assert s.edge < 0.002, f"{s.name} starts or ends at {s.edge:.4f}"
            assert s.duration <= 4.0, s.name


def test_one_shot_levels_match_the_table(stats):
    for name, peak in tuning.ONESHOT_PEAK.items():
        assert stats[name].peak == pytest.approx(peak, rel=1e-3), name


def test_loop_levels_match_the_table(stats):
    for name in tuning.LAYERS:
        key = "orbit_upper" if name.startswith("orbit_upper") else name
        assert stats[name].rms == pytest.approx(tuning.LOOP_RMS[key], rel=0.05), name


def test_spectral_balance(stats):
    assert stats["engine"].below_400 > 0.80             # rumble mostly below 400 Hz
    assert stats["engine_hull"].below_400 > 0.90        # the hull version is muffled...
    assert stats["engine_hull"].centroid_hz < stats["engine"].centroid_hz      # ...and darker than open air
    assert stats["wind"].centroid_hz > stats["engine"].centroid_hz
    assert stats["wind"].above_4k < 0.03                # a whoosh, not a hiss
    assert stats["pad"].below_400 > 0.85                # warm
    for name in ("toast", "tick", "click", "awaken", "touchdown_soft", "error", "place"):
        assert stats[name].above_4k < 0.05, f"{name} is piercing"
    assert stats["crash"].below_400 > 0.70 and stats["crash"].above_4k < 0.01   # a dull thud, not a bang


def test_the_flight_moments_are_soft_edged(stats):
    # the parachute, the escape tower, a dry tank and a leak (oneshots_flight.py): nothing piercing, a dull dry tank
    for name in ("chute_open", "escape_fire", "escape_jettison", "fuel_out", "leak"):
        assert stats[name].above_4k < 0.02, f"{name} is piercing"
    assert stats["fuel_out"].below_400 > 0.80                       # three dull pops
    assert stats["leak"].centroid_hz < 2500.0                       # a hiss, not a whistle
    assert stats["leak"].duration == pytest.approx(tuning.LEAK_S, abs=0.01)
    assert stats["leak"].duration >= config.SIM_LEAK_BREAKUP_S       # it lasts until the stack comes apart
    assert stats["escape_fire"].duration >= tuning.ESCAPE_RUSH_S     # and the rush through the burn


def test_the_escape_rush_is_the_towers_burn():
    # game/audio reads only game.config, so tuning copies the burn from the part's row: keep the two together
    from game.sim import parts
    assert tuning.ESCAPE_RUSH_S == pytest.approx(parts.get("escape_tower").escape_burn)


def _strongest_hz(samples: np.ndarray, sr: int, lo: float, hi: float) -> float:
    freqs, power = analysis.power_spectrum(samples, sr)
    band = (freqs >= lo) & (freqs < hi)
    return float(freqs[band][np.argmax(power[band])])


def test_orbit_intervals_are_in_tune(bank):
    sr = bank.sample_rate
    root = _strongest_hz(bank.clips["orbit_root"].samples, sr, 50.0, 400.0)
    assert root == pytest.approx(tuning.ROOT_HZ, abs=0.5)
    assert root == pytest.approx(root_hz(sr), abs=1e-6)
    previous = root
    for i, (_label, ratio) in enumerate(tuning.ORBIT_INTERVALS):
        upper = _strongest_hz(bank.clips[f"orbit_upper_{i}"].samples, sr, 50.0, 400.0)
        assert upper / root == pytest.approx(ratio, abs=0.002)
        assert upper > previous                          # the line only ever rises toward the fifth
        previous = upper
    fifth = _strongest_hz(bank.clips[f"orbit_upper_{len(tuning.ORBIT_INTERVALS) - 1}"].samples, sr, 50.0, 400.0)
    assert fifth / root == pytest.approx(1.5, abs=1e-9)  # exactly 3:2, so the fifth never beats


def test_resolved_chord_is_major(bank):
    sr = bank.sample_rate
    root = root_hz(sr)
    freqs, power = analysis.power_spectrum(bank.clips["orbit_chord"].samples, sr)

    def energy_near(hz: float) -> float:
        return float(power[(freqs > hz - 1.5) & (freqs < hz + 1.5)].sum())

    total = float(power.sum())
    for ratio in (1.0, 1.5, 2.0, 2.5):                   # root, fifth, octave, major third above it
        assert energy_near(root * ratio) / total > 0.02, ratio
    assert energy_near(root * 2.4) / total < 1e-4        # and no minor third


def test_bank_builds_at_other_sample_rates():
    for rate in (22050, 48000):
        bank = build_bank(rate)
        for clip in bank.clips.values():
            s = analysis.measure(clip)
            assert s.peak <= PEAK_LIMIT, (rate, clip.name)
            assert s.dc < 0.002, (rate, clip.name)
            if clip.loop:
                assert s.seam_ratio < 4.0, (rate, clip.name)
        assert root_hz(rate) == pytest.approx(tuning.ROOT_HZ, abs=0.5)


def test_crossfade_loop_removes_a_seam():
    rng = np.random.default_rng(1)
    raw = np.cumsum(rng.standard_normal(6000)).astype(np.float32)      # a random walk: ends far from where it starts
    raw /= np.abs(raw).max()
    looped = dsp.crossfade_loop(raw, 1000)
    assert len(looped) == 5000
    assert abs(float(looped[0] - looped[-1])) < 0.1
    assert abs(float(raw[0] - raw[4999])) > abs(float(looped[0] - looped[-1]))


def test_soft_limit_never_passes_the_ceiling():
    x = np.linspace(-5.0, 5.0, 1001, dtype=np.float32)
    y = dsp.soft_limit(x, knee=0.7, ceiling=0.92)
    assert float(np.abs(y).max()) <= 0.92
    quiet = np.abs(x) < 0.7
    assert np.array_equal(y[quiet], x[quiet])                           # untouched below the knee
    assert np.all(np.diff(y) >= 0.0)                                    # still monotonic


def test_click_detector_finds_a_volume_jump_and_ignores_clean_audio():
    sr, buffer = 44100, 512
    t = np.arange(sr, dtype=np.float32) / sr
    clean = (0.3 * np.sin(2 * np.pi * 220.0 * t) + 0.1 * np.sin(2 * np.pi * 555.0 * t)).astype(np.float32)
    stereo = np.stack([clean, clean], axis=1)
    clicks, _largest = analysis.find_clicks(stereo, sr, buffer)
    assert clicks == []
    jumped = stereo.copy()
    jumped[buffer * 40:] *= 0.3                       # the volume drops by two thirds between two buffers
    clicks, largest = analysis.find_clicks(jumped, sr, buffer)
    assert clicks and largest > 0.02
    assert all(abs(when - buffer * 40 / sr) < 0.001 for when, _size, _ratio in clicks)
    faded = stereo.copy()                             # the same drop spread over many buffers is not a click
    steps = np.repeat(np.linspace(1.0, 0.3, 40), buffer)[: sr - buffer * 20]
    faded[buffer * 20: buffer * 20 + len(steps)] *= steps[:, None]
    faded[buffer * 20 + len(steps):] *= 0.3
    assert analysis.find_clicks(faded, sr, buffer)[0] == []
