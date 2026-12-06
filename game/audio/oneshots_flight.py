"""The flight's later one-shots: the parachute, the escape tower, a dry tank and a leak.

Merged into oneshots.builders(), so AudioEngine.play() knows them by name. Same house
style as oneshots.py: soft attacks, band-limited noise, nothing above a few kHz, and
failure sounds that stay dull and a little funny rather than sharp. Each builder
returns a float32 stereo array (n, 2) at its peak in tuning.ONESHOT_PEAK.

Nobody has heard these: they were shaped by numbers (length, peak, spectrum) like
the rest of the bank. tools/audio_check.py writes them as WAVs for the listening pass.
"""
from __future__ import annotations

import numpy as np

from . import dsp, tuning
from .loops import root_hz


def _band(lo: float, hi: float, order: float = 2.0) -> dsp.Shape:
    return lambda f: dsp.bandpass(f, lo, hi, order)


def _done(shot: dsp.Shot, name: str, fade_out: float = 0.03) -> np.ndarray:
    return dsp.finish_shot(shot.buf, shot.sr, tuning.ONESHOT_PEAK[name], fade_out=fade_out)


def chute_open(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A canopy catching the air: a cloth 'fwump', a soft thump as the lines take the weight, and a flutter
    that slows and settles."""
    s = dsp.Shot(0.9, sr)
    s.add(dsp.burst(s.n, sr, rng, _band(200.0, 1200.0, 2.5)) * dsp.env_ad(s.n, sr, 0.012, 0.15), gain=0.8)
    s.add(dsp.sweep(s.n, sr, 140.0, 70.0, 0.06) * dsp.env_ad(s.n, sr, 0.006, 0.09, delay=0.02), gain=0.5)
    t = dsp.seconds(s.n, sr)
    rate = 5.0 + 7.0 * np.exp(-t / 0.25)                                  # 12 Hz settling to 5 Hz
    flutter = 0.5 + 0.5 * np.sin(np.cumsum(rate, dtype=np.float64) * (2.0 * np.pi / sr)).astype(np.float32)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(300.0, 1500.0, 2.5)) * flutter * dsp.env_ad(s.n, sr, 0.05, 0.30, 0.08),
                 dsp.burst(s.n, sr, rng, _band(300.0, 1500.0, 2.5)) * flutter * dsp.env_ad(s.n, sr, 0.05, 0.30, 0.08),
                 gain=0.30)
    return _done(s, "chute_open", fade_out=0.12)


def escape_fire(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The escape motor: a quick crack, a low kick, and a bright rush that holds through the burn and dulls."""
    s = dsp.Shot(tuning.ESCAPE_RUSH_S + 0.1, sr)
    s.add(dsp.sweep(s.n, sr, 1400.0, 500.0, 0.02) * dsp.env_ad(s.n, sr, 0.001, 0.025), gain=0.5)
    s.add(dsp.sweep(s.n, sr, 120.0, 55.0, 0.06) * dsp.env_ad(s.n, sr, 0.003, 0.12), gain=0.8)
    hold = max(0.1, tuning.ESCAPE_RUSH_S - 0.55)
    rush = dsp.env_asr(s.n, sr, 0.03, hold, 0.5)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(400.0, 2000.0, 2.5)) * rush,
                 dsp.burst(s.n, sr, rng, _band(400.0, 2000.0, 2.5)) * rush, gain=0.22)
    body = dsp.env_asr(s.n, sr, 0.05, hold, 0.6)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(90.0, 450.0, 1.5)) * body,
                 dsp.burst(s.n, sr, rng, _band(90.0, 450.0, 1.5)) * body, gain=0.20)
    return _done(s, "escape_fire", fade_out=0.2)


def escape_jettison(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The spent tower letting go: a light latch tick, a small downward pop and a whoosh falling away."""
    s = dsp.Shot(0.6, sr)
    s.add(dsp.burst(s.n, sr, rng, _band(900.0, 2800.0)) * dsp.env_ad(s.n, sr, 0.0005, 0.005), gain=0.12)
    s.add(dsp.sweep(s.n, sr, 430.0, 180.0, 0.04) * dsp.env_ad(s.n, sr, 0.002, 0.05))
    for lo, hi, centre, gain in ((700.0, 2000.0, 0.12, 0.07), (300.0, 900.0, 0.24, 0.09)):
        s.add(dsp.burst(s.n, sr, rng, _band(lo, hi, 1.5)) * dsp.env_bump(s.n, sr, centre, 0.30), gain=gain)
    return _done(s, "escape_jettison", fade_out=0.08)


def fuel_out(sr: int, rng: np.random.Generator) -> np.ndarray:
    """An engine running dry: three dull pops, each softer, lower and later than the last ('putt, putt... putt')."""
    root = root_hz(sr)
    s = dsp.Shot(1.0, sr)
    # each pop starts on the root, then a minor third, then a fourth below it, and slides down an octave
    for at, gain, drop in ((0.0, 1.0, 1.0), (0.2, 0.72, 5 / 6), (0.5, 0.48, 3 / 4)):
        n = s.n - int(at * sr)
        pop = dsp.sweep(n, sr, root * drop, root * drop * 0.5, 0.03) * dsp.env_ad(n, sr, 0.002, 0.05)
        pop += 0.25 * dsp.burst(n, sr, rng, _band(150.0, 700.0, 1.5)) * dsp.env_ad(n, sr, 0.003, 0.035)
        s.add(pop, gain=gain, at=at)
    return _done(s, "fuel_out", fade_out=0.08)


def leak(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Hot gas getting past a seal: a hiss that grows over the leak's ramp (config.SIM_LEAK_RAMP_S) and sputters,
    until the stack comes apart (config.SIM_LEAK_BREAKUP_S). Urgent, but soft-edged: no whistle, no alarm."""
    s = dsp.Shot(tuning.LEAK_S, sr)
    sputter = 0.75 + 0.25 * np.clip(dsp.slow_noise(s.n, sr, rng, 6.0, 14.0), -2.0, 2.0) / 2.0
    grow = dsp.env_asr(s.n, sr, tuning.LEAK_RAMP_S, max(0.1, tuning.LEAK_S - tuning.LEAK_RAMP_S - 0.35), 0.35)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(700.0, 2200.0, 3.0)) * grow * sputter,
                 dsp.burst(s.n, sr, rng, _band(700.0, 2200.0, 3.0)) * grow * sputter, gain=0.6)
    s.add(dsp.burst(s.n, sr, rng, _band(120.0, 500.0, 1.5)) * grow * sputter, gain=0.25)
    return _done(s, "leak", fade_out=0.3)


def builders() -> dict:
    """One-shot name -> builder, for oneshots.builders()."""
    return {
        "chute_open": chute_open,
        "escape_fire": escape_fire,
        "escape_jettison": escape_jettison,
        "fuel_out": fuel_out,
        "leak": leak,
    }
