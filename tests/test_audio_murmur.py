"""Story mode's murmur voices (game/audio/murmur.py), headless: deterministic, paced, pitched per voice, quiet."""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pytest  # noqa: E402

from game.audio import murmur  # noqa: E402
from game.content.story import stories  # noqa: E402
from game.content.story.cast import MOOD_FLAME  # noqa: E402

LINE = "Squeeze a seal and let go. It springs back into the joint before the fire can."


def _voice(story: str, key: str):
    return stories.get(story).cast[key].voice


def test_same_line_same_chirps_and_samples():
    v = _voice("frost_morning", "TALLOW")
    a = murmur.Murmur(v, LINE, 40.0, MOOD_FLAME["calm"], key="frost_morning.shop.3")
    b = murmur.Murmur(v, LINE, 40.0, MOOD_FLAME["calm"], key="frost_morning.shop.3")
    assert a.chirps == b.chirps and a.chirps
    assert np.array_equal(a.samples(a.chirps[2]), b.samples(b.chirps[2]))


def test_chirps_fire_on_letters_in_order_and_keep_pace():
    v = _voice("frost_morning", "GAUGE")
    chirps = murmur.plan(LINE, v.base_hz, v.syllables_per_s, v.spread, 45.0, key="k")
    ats = [c.at for c in chirps]
    assert ats == sorted(ats) and all(LINE[i].isalpha() for i in ats)
    step = 45.0 / v.syllables_per_s
    assert all(b - a >= step - 1e-9 for a, b in zip(ats, ats[1:]))
    slow = murmur.plan(LINE, v.base_hz, v.syllables_per_s, v.spread, 45.0, pace=0.5, key="k")
    assert len(slow) < len(chirps)


def test_pitch_follows_the_voice_and_the_mood():
    low, high = _voice("frost_morning", "TALLOW"), _voice("red_dust", "PIP")
    lo = murmur.plan(LINE, low.base_hz, low.syllables_per_s, low.spread, 45.0, key="k")
    hi = murmur.plan(LINE, high.base_hz, high.syllables_per_s, high.spread, 45.0, key="k")
    assert np.mean([c.hz for c in hi]) > 1.8 * np.mean([c.hz for c in lo])
    up = murmur.plan(LINE, low.base_hz, low.syllables_per_s, low.spread, 45.0, key="k", pitch=1.1)
    assert all(u.hz > c.hz for u, c in zip(up, lo))


def test_a_question_rises_and_a_statement_falls():
    q = murmur.plan("Can it come?", 200.0, 10.0, 0.0, 45.0, key="q")
    s = murmur.plan("It can come.", 200.0, 10.0, 0.0, 45.0, key="q")
    assert q[-1].glide > 0.0 > s[-1].glide


def test_the_narrator_is_silent_and_a_disabled_murmur_plans_nothing():
    n = stories.get("frost_morning").cast["NARRATOR"].voice
    assert murmur.Murmur(n, LINE, 45.0).chirps == ()
    v = _voice("frost_morning", "TALLOW")
    assert murmur.Murmur(v, LINE, 45.0, enabled=False).due(len(LINE)) == []


def test_due_hands_out_each_chirp_once_as_the_line_types():
    v = _voice("red_dust", "JUNO")
    m = murmur.Murmur(v, LINE, 45.0, key="x")
    seen = []
    for shown in range(0, len(LINE) + 1, 3):
        seen += m.due(shown)
    assert seen == list(m.chirps)
    assert m.due(len(LINE)) == []
    m2 = murmur.Murmur(v, LINE, 45.0, key="x")
    m2.due(10)
    m2.finish()
    assert m2.due(len(LINE)) == []


@pytest.mark.parametrize("key", ["RHEE", "MISSION"])
def test_samples_are_short_quiet_stereo_float(key):
    v = _voice("red_dust", key)
    m = murmur.Murmur(v, LINE, 45.0, key="s")
    for c in m.chirps:
        x = m.samples(c)
        assert x.dtype == np.float32 and x.ndim == 2 and x.shape[1] == 2
        assert murmur.SYLLABLE_S[0] - 1e-3 <= len(x) / murmur.SAMPLE_RATE <= murmur.SYLLABLE_S[1] + 1e-3
        assert np.all(np.isfinite(x))
        assert 0.0 < float(np.max(np.abs(x))) <= murmur.VOLUME * v.volume + 1e-6
        assert abs(float(x[0, 0])) < 0.02 and abs(float(x[-1, 0])) < 0.02     # no click at either end


def test_the_engine_entry_point_is_silent_when_audio_is_off():
    from game.audio import AudioEngine
    eng = AudioEngine(enabled=False)
    eng.play_murmur(np.zeros((100, 2), np.float32), 1.0, murmur.SAMPLE_RATE)      # never raises
    eng.play_murmur("not samples")
    assert not eng.enabled
