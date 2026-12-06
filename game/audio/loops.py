"""The continuous layers: seamless loops, one per mixer channel.

Each builder returns a float32 stereo array (n, 2) already at its mix level
(tuning.LOOP_RMS). All loops are periodic by construction (see dsp.py), so they
repeat with no seam. Slow movement inside a loop (crackle, gusts, breathing,
chorus) is also built from whole cycles, so it loops cleanly too.

The pitched loops share one root note. `root_hz()` snaps it to an FFT bin so
the pad, the drone, the intervals and the chord are exactly in tune with each
other, and so the fifth is a perfect 3:2 with no beating.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

from . import dsp, tuning

Builder = Callable[[int, np.random.Generator], np.ndarray]


def _length(key: str) -> int:
    return 1 << tuning.LOOP_LENGTH_POW2[key]


def root_hz(sr: int) -> float:
    """tuning.ROOT_HZ snapped to an even bin of the shortest pitched loop.

    Even, so that 3/2 of it (the fifth) and 1/2 of it (the pad's low octave)
    also land exactly on bins.
    """
    n = _length("orbit_root")
    k = 2 * int(round(tuning.ROOT_HZ * n / sr / 2.0))
    return k * sr / n


# --------------------------------------------------------------------------
# Noise layers
# --------------------------------------------------------------------------
def engine(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Open-air engine rumble: brown-ish noise with a throaty low end and a slow crackle."""
    n = _length("engine")

    def shape(f: np.ndarray) -> np.ndarray:
        return (dsp.highpass(f, 28.0, 2.0) * dsp.lowpass(f, 120.0, 1.0) * dsp.lowpass(f, 1400.0, 1.0)
                * dsp.resonance(f, 52.0, 2.5, 1.9) * dsp.resonance(f, 96.0, 3.0, 1.5))

    x = dsp.stereo_noise(n, sr, shape, rng, width=0.55, width_from_hz=180.0, f_max=9000.0)
    crackle = 1.0 + 0.30 * dsp.slow_noise(n, sr, rng, 3.0, 22.0) + 0.10 * dsp.slow_noise(n, sr, rng, 0.2, 0.9)
    x = x * np.clip(crackle, 0.25, 2.2)[:, None]
    return dsp.finish_loop(x, tuning.LOOP_RMS["engine"], tuning.LOOP_CEILING)


def engine_hull(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The engine heard through the structure: a muffled, nearly mono thrum."""
    n = _length("engine_hull")

    def shape(f: np.ndarray) -> np.ndarray:
        # The slope above 140 Hz is gentle on purpose: laptop speakers reproduce
        # almost nothing under 200 Hz, and the vacuum engine must not vanish on them.
        return (dsp.highpass(f, 30.0, 2.0) * dsp.lowpass(f, 140.0, 1.2) * dsp.lowpass(f, 600.0, 2.0)
                * dsp.resonance(f, 47.0, 4.0, 2.2) * dsp.resonance(f, 94.0, 5.0, 1.6))

    x = dsp.stereo_noise(n, sr, shape, rng, width=0.2, width_from_hz=120.0, f_max=4000.0)
    throb = 1.0 + 0.22 * dsp.slow_noise(n, sr, rng, 2.0, 10.0)
    x = x * np.clip(throb, 0.35, 2.0)[:, None]
    return dsp.finish_loop(x, tuning.LOOP_RMS["engine_hull"], tuning.LOOP_CEILING)


# (low Hz, high Hz, level, gust depth, flutter depth): three bands that gust independently.
_WIND_BANDS: tuple[tuple[float, float, float, float, float], ...] = (
    (120.0, 380.0, 0.75, 0.35, 0.28),     # low buffet
    (350.0, 1100.0, 1.00, 0.45, 0.0),     # the main whoosh
    (900.0, 2300.0, 0.36, 0.55, 0.0),     # air on top
)


def wind(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Aerodynamic rush: three noise bands whose balance drifts, so the timbre keeps moving."""
    n = _length("wind")
    out = np.zeros((n, 2), dtype=np.float32)
    for lo, hi, level, gust_depth, flutter_depth in _WIND_BANDS:
        band = dsp.stereo_noise(n, sr, lambda f, lo=lo, hi=hi: dsp.highpass(f, lo, 1.5) * dsp.lowpass(f, hi, 2.5),
                                rng, width=0.7, f_max=min(hi * 8.0, sr * 0.45))
        env = 1.0 + gust_depth * dsp.slow_noise(n, sr, rng, 0.08, 0.7)
        if flutter_depth > 0.0:
            env = env * (1.0 + flutter_depth * dsp.slow_noise(n, sr, rng, 4.0, 12.0))
        out += band * (np.float32(level) * np.clip(env, 0.15, 2.4))[:, None]
    return dsp.finish_loop(out, tuning.LOOP_RMS["wind"], tuning.LOOP_CEILING)


# --------------------------------------------------------------------------
# Pitched layers
# --------------------------------------------------------------------------
_CHORUS_WEIGHTS = (1.0, 0.45, 0.35)      # centre and two detuned copies; the sum never cancels to silence


def _chorus(spec_l: np.ndarray, spec_r: np.ndarray, n: int, sr: int, freq: float, amp: float,
            rng: np.random.Generator) -> None:
    """Add one note as three slightly detuned, differently panned sines.

    The detune is a few FFT bins (a fraction of a hertz), which gives a slow,
    seamless shimmer instead of a static organ tone.
    """
    k = dsp.bin_of(freq, n, sr)
    offsets = (0, int(rng.integers(1, 4)), -int(rng.integers(1, 4)))
    for offset, weight in zip(offsets, _CHORUS_WEIGHTS):
        phase = rng.uniform(0.0, dsp.TWO_PI)
        angle = (rng.uniform(-0.6, 0.6) + 1.0) * np.pi / 4.0
        value = amp * weight * (n / 2.0) * np.exp(1j * phase)
        spec_l[k + offset] += np.complex64(value * np.cos(angle))
        spec_r[k + offset] += np.complex64(value * np.sin(angle))


def _chorus_loop(n: int, sr: int, notes: tuple[tuple[float, float], ...], rng: np.random.Generator) -> np.ndarray:
    """A stereo loop of (ratio to root, amplitude) notes with slow chorus."""
    root = root_hz(sr)
    spec = np.zeros((2, n // 2 + 1), dtype=np.complex64)
    for ratio, amp in notes:
        _chorus(spec[0], spec[1], n, sr, root * ratio, amp, rng)
    return dsp.render_spectrum(spec, n).T


# (ratio to root, amplitude). Stacked fifths: on the E flat root (config.AUDIO_ROOT_HZ), E flat 2, B flat 2,
# E flat 3, B flat 3, E flat 4, F4, B flat 4. No third, so it suits any mood (and every music track's key).
_PAD_NOTES: tuple[tuple[float, float], ...] = (
    (0.5, 0.45), (0.75, 0.70), (1.0, 1.00), (1.5, 0.55), (2.0, 0.24), (2.25, 0.15), (3.0, 0.07),
)
_PAD_AIR = 0.09      # level of the soft breath of noise, relative to the tones


def pad(sr: int, rng: np.random.Generator) -> np.ndarray:
    """Quiet warm ambience: open fifths with slow chorus and a faint breath of low-passed noise."""
    n = _length("pad")
    tones = _chorus_loop(n, sr, _PAD_NOTES, rng)
    tones /= np.float32(max(float(tones.std()), 1e-12))
    air = dsp.stereo_noise(n, sr, lambda f: dsp.highpass(f, 180.0, 1.0) * dsp.lowpass(f, 650.0, 2.0), rng,
                           width=0.8, f_max=8000.0)
    swell = 1.0 + 0.35 * dsp.slow_noise(n, sr, rng, 0.05, 0.3)
    x = tones + np.float32(_PAD_AIR) * air * np.clip(swell, 0.3, 2.0)[:, None]
    return dsp.finish_loop(x, tuning.LOOP_RMS["pad"], tuning.LOOP_CEILING)


def _steady_voice(n: int, sr: int, freq: float, partials: tuple[tuple[float, float], ...], pan: float,
                  breath_phase: float) -> np.ndarray:
    """A still, pure voice (no chorus) that breathes gently once per loop."""
    spec = np.zeros(n // 2 + 1, dtype=np.complex64)
    fundamental = dsp.bin_of(freq, n, sr) * sr / n        # snap the note first, so its harmonics stay exact multiples
    for mult, amp in partials:
        dsp.add_partial(spec, n, sr, fundamental * mult, amp, phase=-np.pi / 2.0)      # sine phase: starts at zero
    mono = dsp.render_spectrum(spec, n)
    turn = dsp.TWO_PI * np.arange(n, dtype=np.float32) / n            # one whole turn per loop, so it stays seamless
    breath = 1.0 + 0.11 * np.sin(turn + breath_phase) + 0.05 * np.sin(2.0 * turn + 2.3 * breath_phase)
    mono = mono * breath.astype(np.float32)
    angle = (pan + 1.0) * np.pi / 4.0
    return np.stack([mono * np.float32(np.cos(angle)), mono * np.float32(np.sin(angle))], axis=1)


# (harmonic, amplitude). The harmonics carry the pitch on small speakers, which barely reproduce 150 Hz.
_ROOT_PARTIALS: tuple[tuple[float, float], ...] = ((1.0, 1.0), (2.0, 0.45), (3.0, 0.18), (4.0, 0.07))
_UPPER_PARTIALS: tuple[tuple[float, float], ...] = ((1.0, 1.0), (2.0, 0.36), (3.0, 0.12), (4.0, 0.04))


def orbit_root(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The drone under the orbit intervals."""
    n = _length("orbit_root")
    x = _steady_voice(n, sr, root_hz(sr), _ROOT_PARTIALS, pan=-0.12, breath_phase=0.0)
    return dsp.finish_loop(x, tuning.LOOP_RMS["orbit_root"], tuning.LOOP_CEILING)


def orbit_upper(index: int) -> Builder:
    """Builder for the upper note of interval `index` in tuning.ORBIT_INTERVALS."""
    ratio = tuning.ORBIT_INTERVALS[index][1]

    def build(sr: int, rng: np.random.Generator) -> np.ndarray:
        n = _length("orbit_upper")
        x = _steady_voice(n, sr, root_hz(sr) * ratio, _UPPER_PARTIALS, pan=0.12, breath_phase=1.3 + 0.7 * index)
        return dsp.finish_loop(x, tuning.LOOP_RMS["orbit_upper"], tuning.LOOP_CEILING)

    return build


# The root's major chord, open voicing: on E flat, E flat 3, B flat 3, E flat 4, G4, B flat 4, E flat 5, G5.
_CHORD_NOTES: tuple[tuple[float, float], ...] = (
    (1.0, 1.00), (1.5, 0.75), (2.0, 0.55), (2.5, 0.45), (3.0, 0.26), (4.0, 0.10), (5.0, 0.05),
)


def orbit_chord(sr: int, rng: np.random.Generator) -> np.ndarray:
    """The resolved soft major chord, with the same slow chorus as the pad."""
    n = _length("orbit_chord")
    x = _chorus_loop(n, sr, _CHORD_NOTES, rng)
    return dsp.finish_loop(x, tuning.LOOP_RMS["orbit_chord"], tuning.LOOP_CEILING)


def builders() -> dict[str, Builder]:
    """Layer name -> builder, in tuning.LAYERS order."""
    table: dict[str, Builder] = {
        "engine": engine,
        "engine_hull": engine_hull,
        "wind": wind,
        "pad": pad,
        "orbit_root": orbit_root,
        "orbit_chord": orbit_chord,
    }
    for i, name in enumerate(tuning.ORBIT_UPPER_LAYERS):
        table[name] = orbit_upper(i)
    return {name: table[name] for name in tuning.LAYERS}
