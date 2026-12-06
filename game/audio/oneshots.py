"""The one-shot sounds, by name.

Each builder returns a float32 stereo array (n, 2) normalised to its peak in
tuning.ONESHOT_PEAK, with both ends faded to zero and no DC.

House style: soft attacks, low-passed noise, pitches taken from the same root
as the ambient layers (config.AUDIO_ROOT_HZ, E flat 3, the key the six music
tracks share; major, just intonation) so nothing clashes with the pad or the
music. Failure sounds drop in pitch and stay dull rather than sharp: gentle
and a little funny, never harsh.

To add a sound: write a builder, add it to `builders()` and give it a peak in
tuning.ONESHOT_PEAK. AudioEngine.play() picks it up by name. The parachute,
escape tower, dry tank and leak are in oneshots_flight.py, merged in below.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

from . import dsp, oneshots_flight, tuning
from .loops import root_hz

Builder = Callable[[int, np.random.Generator], np.ndarray]


def _band(lo: float, hi: float, order: float = 2.0) -> dsp.Shape:
    return lambda f: dsp.bandpass(f, lo, hi, order)


def _done(shot: dsp.Shot, name: str, fade_out: float = 0.03) -> np.ndarray:
    return dsp.finish_shot(shot.buf, shot.sr, tuning.ONESHOT_PEAK[name], fade_out=fade_out)


# --------------------------------------------------------------------------
# Interface
# --------------------------------------------------------------------------
def click(sr: int, rng: np.random.Generator) -> np.ndarray:
    """UI click: a tiny soft tick."""
    s = dsp.Shot(0.06, sr)
    s.add(dsp.sweep(s.n, sr, 1250.0, 760.0, 0.012) * dsp.env_ad(s.n, sr, 0.0008, 0.008))
    s.add(dsp.burst(s.n, sr, rng, _band(1200.0, 3600.0)) * dsp.env_ad(s.n, sr, 0.0004, 0.002), gain=0.12)
    return _done(s, "click", fade_out=0.01)


def place(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A part snapping onto the rocket: a woody 'tok' on the fifth."""
    root = root_hz(sr)
    s = dsp.Shot(0.22, sr)
    s.add(dsp.tone(s.n, sr, root * 3.0) * dsp.env_ad(s.n, sr, 0.002, 0.040))
    s.add(dsp.tone(s.n, sr, root * 6.0) * dsp.env_ad(s.n, sr, 0.001, 0.016), gain=0.28)
    s.add(dsp.sweep(s.n, sr, 150.0, 92.0, 0.03) * dsp.env_ad(s.n, sr, 0.002, 0.028), gain=0.8)
    s.add(dsp.burst(s.n, sr, rng, _band(900.0, 3000.0)) * dsp.env_ad(s.n, sr, 0.0004, 0.003), gain=0.10)
    return _done(s, "place", fade_out=0.02)


def remove(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A part coming off: a small downward 'pop'."""
    s = dsp.Shot(0.22, sr)
    s.add(dsp.sweep(s.n, sr, 540.0, 235.0, 0.035) * dsp.env_ad(s.n, sr, 0.002, 0.045))
    s.add(dsp.burst(s.n, sr, rng, _band(500.0, 2000.0)) * dsp.env_ad(s.n, sr, 0.002, 0.022), gain=0.10)
    return _done(s, "remove", fade_out=0.02)


_HOLLOW: tuple[tuple[float, float], ...] = ((1.0, 1.0), (2.0, 0.15), (3.0, 0.22), (5.0, 0.06))


def error(sr: int, rng: np.random.Generator) -> np.ndarray:
    """'Uh-oh': two soft hollow notes falling a minor third. Polite, not a buzzer."""
    root = root_hz(sr)
    s = dsp.Shot(0.36, sr)
    s.add(dsp.tone(s.n, sr, root * 1.5, _HOLLOW) * dsp.env_asr(s.n, sr, 0.008, 0.055, 0.060))
    s.add(dsp.tone(s.n, sr, root * 1.25, _HOLLOW) * dsp.env_asr(s.n, sr, 0.008, 0.070, 0.110, delay=0.135))
    return _done(s, "error")


def toast(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A notification: one soft ping with a warm octave under it."""
    root = root_hz(sr)
    s = dsp.Shot(0.9, sr)
    s.add(dsp.tone(s.n, sr, root * 6.0, ((1.0, 1.0), (2.0, 0.10))) * dsp.env_ad(s.n, sr, 0.005, 0.20))
    s.add(dsp.tone(s.n, sr, root * 3.0) * dsp.env_ad(s.n, sr, 0.008, 0.26), gain=0.35)
    return _done(s, "toast", fade_out=0.08)


def tick(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The optional landing tick: a very small soft 'tok'."""
    root = root_hz(sr)
    s = dsp.Shot(0.05, sr)
    s.add(dsp.tone(s.n, sr, root * 4.0) * dsp.env_ad(s.n, sr, 0.0008, 0.007))
    s.add(dsp.tone(s.n, sr, root * 8.0) * dsp.env_ad(s.n, sr, 0.0005, 0.003), gain=0.2)
    return _done(s, "tick", fade_out=0.01)


# --------------------------------------------------------------------------
# Flight
# --------------------------------------------------------------------------
def launch(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Ignition 'whoomp': a sub thump, a low burst and a whoosh that swells a moment later."""
    s = dsp.Shot(2.0, sr)
    s.add(dsp.sweep(s.n, sr, 96.0, 36.0, 0.18) * dsp.env_ad(s.n, sr, 0.012, 0.40), gain=0.9)
    s.add(dsp.burst(s.n, sr, rng, _band(30.0, 220.0)) * dsp.env_ad(s.n, sr, 0.030, 0.50), gain=0.30)
    whoosh = dsp.env_ad(s.n, sr, 0.16, 0.45)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(180.0, 900.0, 1.5)) * whoosh,
                 dsp.burst(s.n, sr, rng, _band(180.0, 900.0, 1.5)) * whoosh, gain=0.16)
    air = dsp.env_ad(s.n, sr, 0.25, 0.32)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(700.0, 2600.0)) * air,
                 dsp.burst(s.n, sr, rng, _band(700.0, 2600.0)) * air, gain=0.035)
    return _done(s, "launch", fade_out=0.25)


def stage(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Decoupler: a latch 'ka-chunk' and a short puff of gas."""
    s = dsp.Shot(0.5, sr)
    s.add(dsp.burst(s.n, sr, rng, _band(900.0, 3200.0)) * dsp.env_ad(s.n, sr, 0.0005, 0.006), gain=0.16)
    s.add(dsp.sweep(s.n, sr, 125.0, 62.0, 0.05) * dsp.env_ad(s.n, sr, 0.002, 0.070))
    s.add(dsp.tone(s.n, sr, 311.0) * dsp.env_ad(s.n, sr, 0.001, 0.045), gain=0.16)
    s.add(dsp.tone(s.n, sr, 523.0) * dsp.env_ad(s.n, sr, 0.001, 0.028), gain=0.08)
    s.add(dsp.burst(s.n, sr, rng, _band(500.0, 2600.0, 1.5)) * dsp.env_ad(s.n, sr, 0.020, 0.10, delay=0.03), gain=0.10)
    return _done(s, "stage", fade_out=0.06)


def booster_drop(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Two light clunks, left then right, and a whoosh that dulls as the boosters fall away."""
    s = dsp.Shot(0.78, sr)
    for at, pan in ((0.0, -0.5), (0.085, 0.5)):
        n = s.n - int(at * sr)
        clunk = dsp.sweep(n, sr, 155.0, 80.0, 0.04) * dsp.env_ad(n, sr, 0.002, 0.050)
        clunk += 0.12 * dsp.burst(n, sr, rng, _band(600.0, 2200.0)) * dsp.env_ad(n, sr, 0.0005, 0.008)
        s.add(clunk, pan=pan, at=at)
    for lo, hi, centre, gain in ((900.0, 2600.0, 0.20, 0.06), (350.0, 1100.0, 0.34, 0.10), (150.0, 500.0, 0.50, 0.14)):
        s.add(dsp.burst(s.n, sr, rng, _band(lo, hi, 1.5)) * dsp.env_bump(s.n, sr, centre, 0.42), gain=gain)
    return _done(s, "booster_drop", fade_out=0.1)


def touchdown_soft(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A good landing: a small thump, a puff of dust and a soft strummed major chord."""
    root = root_hz(sr)
    s = dsp.Shot(1.7, sr)
    s.add(dsp.sweep(s.n, sr, 98.0, 60.0, 0.05) * dsp.env_ad(s.n, sr, 0.004, 0.070), gain=0.55)
    s.add(dsp.burst(s.n, sr, rng, _band(200.0, 1200.0, 1.0)) * dsp.env_ad(s.n, sr, 0.030, 0.12), gain=0.05)
    for i, (ratio, gain) in enumerate(((1.0, 0.45), (2.0, 0.60), (2.5, 0.50), (3.0, 0.45))):
        at = 0.03 + 0.024 * i
        s.add(dsp.pluck(s.n - int(at * sr), sr, root * ratio, 0.55), gain=gain, pan=-0.3 + 0.2 * i, at=at)
    return _done(s, "touchdown_soft", fade_out=0.3)


def touchdown_hard(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A rough landing: a heavier thud, a dull crunch and a short rattle."""
    s = dsp.Shot(0.8, sr)
    s.add(dsp.sweep(s.n, sr, 135.0, 46.0, 0.07) * dsp.env_ad(s.n, sr, 0.003, 0.16))
    s.add(dsp.burst(s.n, sr, rng, _band(80.0, 1100.0, 1.5)) * dsp.env_ad(s.n, sr, 0.002, 0.07), gain=0.22)
    s.add(dsp.tone(s.n, sr, 196.0) * dsp.env_ad(s.n, sr, 0.002, 0.09), gain=0.22)
    s.add(dsp.tone(s.n, sr, 277.0) * dsp.env_ad(s.n, sr, 0.002, 0.06), gain=0.12)
    for at, gain, pan in ((0.09, 0.10, -0.4), (0.15, 0.07, 0.4), (0.24, 0.04, -0.2)):
        n = s.n - int(at * sr)
        s.add(dsp.burst(n, sr, rng, _band(700.0, 2400.0)) * dsp.env_ad(n, sr, 0.001, 0.012), gain=gain, pan=pan, at=at)
    return _done(s, "touchdown_hard", fade_out=0.1)


def crash(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A pitch-dropped 'bwoom', a dull noise tail and a few pebbles. Round, not sharp."""
    s = dsp.Shot(1.6, sr)
    s.add(dsp.sweep(s.n, sr, 175.0, 34.0, 0.22) * dsp.env_ad(s.n, sr, 0.004, 0.42))
    s.add(dsp.burst(s.n, sr, rng, _band(40.0, 900.0, 1.5)) * dsp.env_ad(s.n, sr, 0.003, 0.11), gain=0.24)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(400.0, 1600.0, 1.5)) * dsp.env_ad(s.n, sr, 0.010, 0.17),
                 dsp.burst(s.n, sr, rng, _band(400.0, 1600.0, 1.5)) * dsp.env_ad(s.n, sr, 0.010, 0.17), gain=0.07)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(110.0, 600.0, 1.5)) * dsp.env_ad(s.n, sr, 0.050, 0.40),
                 dsp.burst(s.n, sr, rng, _band(110.0, 600.0, 1.5)) * dsp.env_ad(s.n, sr, 0.050, 0.40), gain=0.11)
    for _ in range(6):
        at = float(rng.uniform(0.28, 0.95))
        n = s.n - int(at * sr)
        pebble = dsp.burst(n, sr, rng, _band(700.0, 2400.0)) * dsp.env_ad(n, sr, 0.001, 0.006)
        s.add(pebble, gain=float(rng.uniform(0.02, 0.05)), pan=float(rng.uniform(-0.7, 0.7)), at=at)
    return _done(s, "crash", fade_out=0.3)


# --------------------------------------------------------------------------
# Hook (flame, worlds waking up). Replace these if the hook changes.
# --------------------------------------------------------------------------
def awaken(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A world waking: a warm rising arpeggio over a chord that swells underneath."""
    root = root_hz(sr)
    s = dsp.Shot(3.4, sr)
    at = 0.05
    for i, ratio in enumerate((1.0, 1.5, 2.0, 2.5, 3.0, 4.0)):
        n = s.n - int(at * sr)
        s.add(dsp.pluck(n, sr, root * ratio, 0.95, attack=0.008), gain=0.55 - 0.03 * i,
              pan=(-0.35, 0.35)[i % 2], at=at)
        at += 0.125 + 0.012 * i                       # the steps relax a little as it climbs
    swell = dsp.env_asr(s.n, sr, 0.9, 0.5, 1.9)
    bed = dsp.tone(s.n, sr, root, ((1.0, 1.0), (1.5, 0.7), (2.0, 0.5), (2.5, 0.4), (3.0, 0.2)))
    s.add(bed * swell, gain=0.085)
    return _done(s, "awaken", fade_out=0.5)


def relight(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Match strike: a quick rising scratch ('fwip'), then a small flame catching."""
    root = root_hz(sr)
    s = dsp.Shot(0.7, sr)
    # The scratch: three noise bands, each a little higher and later than the last, read as one upward 'fwip'.
    for lo, hi, centre, gain in ((700.0, 1400.0, 0.030, 0.42), (1200.0, 2200.0, 0.058, 0.40), (1800.0, 3000.0, 0.086, 0.24)):
        s.add(dsp.burst(s.n, sr, rng, _band(lo, hi, 2.5)) * dsp.env_bump(s.n, sr, centre, 0.070), gain=gain)
    # The flame catching: a soft low puff and a warm tone that blooms up to the octave of the root.
    at = 0.085
    n = s.n - int(at * sr)
    s.add(dsp.burst(n, sr, rng, _band(150.0, 700.0, 1.5)) * dsp.env_ad(n, sr, 0.045, 0.14), gain=0.36, at=at)
    s.add(dsp.sweep(n, sr, 180.0, root * 2.0, 0.08) * dsp.env_ad(n, sr, 0.050, 0.15), gain=0.34, at=at)
    return _done(s, "relight", fade_out=0.1)


def rumble(sr: int, rng: np.random.Generator) -> np.ndarray:
    """A volcano waking (Warm Ground's Marmalade): a deep thump, then a long low rumble that trembles and
    rolls away, with a little soft gravel in it. Big, but round and warm: no crack, no hiss."""
    root = root_hz(sr)
    s = dsp.Shot(3.6, sr)
    s.add(dsp.sweep(s.n, sr, 118.0, 44.0, 0.10) * dsp.env_ad(s.n, sr, 0.006, 0.26), gain=0.75)
    s.add(dsp.sweep(s.n, sr, 72.0, 33.0, 0.9) * dsp.env_ad(s.n, sr, 0.09, 1.25), gain=0.85)
    tremble = 0.72 + 0.28 * np.clip(dsp.slow_noise(s.n, sr, rng, 3.0, 9.0), -2.5, 2.5) / 2.5
    roll = dsp.env_asr(s.n, sr, 0.22, 1.1, 2.0)
    s.add_stereo(dsp.burst(s.n, sr, rng, _band(28.0, 150.0, 1.5)) * roll * tremble,
                 dsp.burst(s.n, sr, rng, _band(28.0, 150.0, 1.5)) * roll * tremble, gain=0.55)
    s.add(dsp.tone(s.n, sr, root * 0.5, ((1.0, 1.0), (1.5, 0.35), (2.0, 0.2))) * dsp.env_asr(s.n, sr, 0.5, 0.8, 1.9),
          gain=0.10)
    for _ in range(7):
        at = float(rng.uniform(0.35, 2.2))
        n = s.n - int(at * sr)
        grit = dsp.burst(n, sr, rng, _band(180.0, 700.0, 1.5)) * dsp.env_ad(n, sr, 0.004, 0.05)
        s.add(grit, gain=float(rng.uniform(0.03, 0.07)), pan=float(rng.uniform(-0.6, 0.6)), at=at)
    return _done(s, "rumble", fade_out=0.6)


def snuff(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The flame going out: a small 'pfft' that falls in pitch."""
    s = dsp.Shot(0.36, sr)
    s.add(dsp.burst(s.n, sr, rng, _band(800.0, 2400.0, 2.5)) * dsp.env_ad(s.n, sr, 0.004, 0.030), gain=0.30)
    s.add(dsp.burst(s.n, sr, rng, _band(300.0, 1200.0, 1.5)) * dsp.env_ad(s.n, sr, 0.015, 0.070, delay=0.02), gain=0.40)
    s.add(dsp.sweep(s.n, sr, 520.0, 170.0, 0.06) * dsp.env_ad(s.n, sr, 0.005, 0.075), gain=0.45)
    return _done(s, "snuff", fade_out=0.05)


def builders() -> dict[str, Builder]:
    """One-shot name -> builder. The first thirteen are the names the game relies on."""
    return {
        "click": click,
        "place": place,
        "remove": remove,
        "error": error,
        "launch": launch,
        "stage": stage,
        "booster_drop": booster_drop,
        "touchdown_soft": touchdown_soft,
        "touchdown_hard": touchdown_hard,
        "crash": crash,
        "awaken": awaken,
        "toast": toast,
        "relight": relight,
        "snuff": snuff,
        "tick": tick,
        "rumble": rumble,
        **oneshots_flight.builders(),
    }
