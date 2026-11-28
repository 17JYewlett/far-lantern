"""Small numpy DSP toolbox used to synthesise the sound bank.

Two families of helpers:

* Loops are built in the FREQUENCY domain: paint a spectrum (shaped noise plus
  sine partials that sit exactly on FFT bins), then take one inverse FFT. The
  result is periodic by construction, so a loop's last sample flows into its
  first with no seam at all. This is stronger than cross-fading the ends, and
  it is fast (a 12 second stereo loop costs a few milliseconds).
* One-shots are built in the time domain from sweeps, plucks and noise bursts
  shaped by envelopes.

Everything is float32 in -1..1. Stereo arrays have shape (n, 2). Pure numpy: no
pygame here, so this file can be used from tests and offline tools.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

Shape = Callable[[np.ndarray], np.ndarray]     # frequency in Hz -> magnitude
TWO_PI = 2.0 * np.pi


# --------------------------------------------------------------------------
# Magnitude shapes (Butterworth-style, zero phase)
# --------------------------------------------------------------------------
def lowpass(f: np.ndarray, cutoff: float, order: float = 2.0) -> np.ndarray:
    """Magnitude of a low-pass: flat below `cutoff`, falling 6*order dB/octave above."""
    return 1.0 / np.sqrt(1.0 + (f / cutoff) ** (2.0 * order))


def highpass(f: np.ndarray, cutoff: float, order: float = 2.0) -> np.ndarray:
    """Magnitude of a high-pass: flat above `cutoff`, falling 6*order dB/octave below."""
    r = (f / cutoff) ** (2.0 * order)
    return np.sqrt(r / (1.0 + r))


def bandpass(f: np.ndarray, lo: float, hi: float, order: float = 2.0) -> np.ndarray:
    """Magnitude of a band-pass between `lo` and `hi` Hz."""
    return highpass(f, lo, order) * lowpass(f, hi, order)


def resonance(f: np.ndarray, centre: float, q: float, gain: float) -> np.ndarray:
    """A bump that is `gain` at `centre` Hz and 1.0 far away. Multiply it into a shape."""
    x = (f / centre - centre / np.maximum(f, 1e-3)) * q
    return 1.0 + (gain - 1.0) / (1.0 + x * x)


# --------------------------------------------------------------------------
# Spectral (periodic) synthesis
# --------------------------------------------------------------------------
def next_pow2(n: int) -> int:
    """Smallest power of two that is >= n."""
    return 1 << max(1, int(n - 1).bit_length())


def noise_spectrum(n: int, sr: int, shape: Shape, rng: np.random.Generator,
                   rms: float | None = 1.0, f_max: float | None = None) -> np.ndarray:
    """Half-spectrum (complex64, n//2+1 bins) of periodic Gaussian noise.

    `shape` gives the magnitude response. The spectrum is scaled so that its
    inverse FFT has exactly the requested RMS; pass rms=None to keep the raw
    density instead (so two spectra built with related shapes stay in
    proportion, e.g. a mid and a side signal). `f_max` skips the bins above
    that frequency (use it when the shape is negligible up there; it saves time).
    """
    bins = n // 2 + 1
    hi = bins - 1 if f_max is None else min(bins - 1, int(f_max * n / sr) + 1)
    f = np.arange(hi, dtype=np.float32) * np.float32(sr / n)
    mag = np.asarray(shape(f), dtype=np.float32)
    mag[0] = 0.0                                        # no DC
    spec = np.zeros(bins, dtype=np.complex64)
    re = rng.standard_normal(hi, dtype=np.float32)
    im = rng.standard_normal(hi, dtype=np.float32)
    spec[:hi] = (re + 1j * im) * mag
    if rms is None:
        return spec
    # Parseval for a real signal: mean(x^2) = 2 * sum |X_k|^2 / n^2 over the positive bins.
    power = 2.0 * float(np.sum(spec.real.astype(np.float64) ** 2 + spec.imag.astype(np.float64) ** 2)) / float(n) ** 2
    if power > 0.0:
        spec *= np.float32(rms / np.sqrt(power))
    return spec


def stereo_noise(n: int, sr: int, shape: Shape, rng: np.random.Generator, width: float = 0.5,
                 width_from_hz: float = 0.0, f_max: float | None = None) -> np.ndarray:
    """Periodic stereo noise, shape (n, 2), unit RMS overall.

    Left and right share a "mid" signal and differ by a "side" signal that is
    `width` times as strong. `width_from_hz` keeps the lows mono (the side
    signal is high-passed there), which is kinder to small speakers.
    """
    mid = noise_spectrum(n, sr, shape, rng, rms=None, f_max=f_max)
    if width_from_hz > 0.0:
        side_shape: Shape = lambda f: shape(f) * highpass(f, width_from_hz, 2.0) * width   # noqa: E731
    else:
        side_shape = lambda f: shape(f) * width                                           # noqa: E731
    side = noise_spectrum(n, sr, side_shape, rng, rms=None, f_max=f_max)
    x = render_spectrum(np.stack([mid + side, mid - side]), n).T
    return x / np.float32(max(float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))), 1e-12))


def add_partial(spec: np.ndarray, n: int, sr: int, freq: float, amp: float, phase: float = 0.0) -> float:
    """Add a sine of peak amplitude `amp` to a half-spectrum, snapped to the nearest bin.

    Snapping means the sine completes a whole number of cycles in the loop.
    Returns the frequency actually used.
    """
    k = int(round(freq * n / sr))
    k = min(max(k, 1), n // 2 - 1)
    spec[k] += np.complex64(amp * (n / 2.0) * np.exp(1j * phase))
    return k * sr / n


def bin_of(freq: float, n: int, sr: int) -> int:
    """Nearest FFT bin index for `freq` in a loop of n samples."""
    return int(round(freq * n / sr))


def render_spectrum(spec: np.ndarray, n: int) -> np.ndarray:
    """Inverse FFT of one half-spectrum, or of a stack of them (last axis)."""
    return np.fft.irfft(spec, n, axis=-1).astype(np.float32, copy=False)


def slow_noise(n: int, sr: int, rng: np.random.Generator, f_lo: float, f_hi: float) -> np.ndarray:
    """Periodic band-limited noise between f_lo and f_hi Hz with unit RMS. For modulation."""
    bins = n // 2 + 1
    k_lo = max(1, int(np.ceil(f_lo * n / sr)))
    k_hi = min(bins - 1, max(k_lo + 1, int(f_hi * n / sr) + 1))
    spec = np.zeros(bins, dtype=np.complex64)
    count = k_hi - k_lo
    spec[k_lo:k_hi] = rng.standard_normal(count, dtype=np.float32) + 1j * rng.standard_normal(count, dtype=np.float32)
    x = render_spectrum(spec, n)
    return x / np.float32(max(float(x.std()), 1e-9))


def soft_limit(x: np.ndarray, knee: float = 0.7, ceiling: float = 0.92) -> np.ndarray:
    """Transparent below `knee`; above it the signal bends smoothly and never passes `ceiling`."""
    a = np.abs(x)
    over = a > knee
    if not over.any():
        return x
    span = ceiling - knee
    y = x.copy()
    y[over] = np.sign(x[over]) * (knee + span * np.tanh((a[over] - knee) / span))
    return y


def finish_loop(stereo: np.ndarray, rms_target: float, ceiling: float = 0.92) -> np.ndarray:
    """Remove DC, scale to the target RMS and soft-limit. Input and output are (n, 2)."""
    x = stereo - stereo.mean(axis=0, keepdims=True)
    level = float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))
    if level > 0.0:
        x = x * np.float32(rms_target / level)
    x = soft_limit(x, knee=ceiling * 0.75, ceiling=ceiling)
    return np.ascontiguousarray(x, dtype=np.float32)


def crossfade_loop(x: np.ndarray, fade: int) -> np.ndarray:
    """Make any clip loopable by equal-power cross-fading its tail into its head.

    Takes n + fade samples and returns n. Not needed for spectral loops (they
    are already periodic); kept for sounds built in the time domain.
    """
    if fade <= 0 or fade >= len(x):
        return x
    n = len(x) - fade
    t = np.linspace(0.0, np.pi / 2.0, fade, dtype=np.float32)
    w_in, w_out = np.sin(t), np.cos(t)
    if x.ndim == 2:
        w_in, w_out = w_in[:, None], w_out[:, None]
    out = x[:n].copy()
    out[:fade] = x[:fade] * w_in + x[n:n + fade] * w_out
    return out


# --------------------------------------------------------------------------
# Time-domain building blocks for one-shots
# --------------------------------------------------------------------------
def seconds(n: int, sr: int) -> np.ndarray:
    """Time axis in seconds for n samples."""
    return np.arange(n, dtype=np.float32) / np.float32(sr)


def env_ad(n: int, sr: int, attack: float, decay: float, delay: float = 0.0) -> np.ndarray:
    """Raised-cosine attack over `attack` seconds, then exponential decay with time constant `decay`."""
    t = seconds(n, sr) - np.float32(delay)
    a = np.clip(t / max(attack, 1e-5), 0.0, 1.0)
    a = 0.5 - 0.5 * np.cos(np.pi * a)
    d = np.exp(-np.clip(t - attack, 0.0, None) / max(decay, 1e-5))
    return (a * d).astype(np.float32)


def env_asr(n: int, sr: int, attack: float, hold: float, release: float, delay: float = 0.0) -> np.ndarray:
    """Raised-cosine attack, flat hold, raised-cosine release. Zero outside."""
    t = seconds(n, sr) - np.float32(delay)
    up = np.clip(t / max(attack, 1e-5), 0.0, 1.0)
    down = np.clip((t - attack - hold) / max(release, 1e-5), 0.0, 1.0)
    return ((0.5 - 0.5 * np.cos(np.pi * up)) * (0.5 + 0.5 * np.cos(np.pi * down))).astype(np.float32)


def env_bump(n: int, sr: int, centre: float, width: float) -> np.ndarray:
    """A single raised-cosine bump of total width `width` seconds centred at `centre`."""
    t = seconds(n, sr)
    x = np.clip((t - centre) / max(width, 1e-5), -0.5, 0.5)
    return (0.5 + 0.5 * np.cos(TWO_PI * x)).astype(np.float32)


def sweep(n: int, sr: int, f_start: float, f_end: float, tau: float, phase: float = 0.0) -> np.ndarray:
    """A sine whose pitch glides exponentially from f_start to f_end with time constant `tau`."""
    t = seconds(n, sr)
    f = f_end + (f_start - f_end) * np.exp(-t / max(tau, 1e-5))
    ph = np.cumsum(f, dtype=np.float64) * (TWO_PI / sr)
    return np.sin(ph + phase).astype(np.float32)


def tone(n: int, sr: int, freq: float, partials: tuple[tuple[float, float], ...] = ((1.0, 1.0),)) -> np.ndarray:
    """A steady tone made of (harmonic multiple, amplitude) partials."""
    t = seconds(n, sr)
    out = np.zeros(n, dtype=np.float32)
    for mult, amp in partials:
        out += np.float32(amp) * np.sin(np.float32(TWO_PI * freq * mult) * t)
    return out


# (harmonic multiple, amplitude, decay scale): a soft mallet / kalimba-like note.
PLUCK_PARTIALS: tuple[tuple[float, float, float], ...] = (
    (1.0, 1.00, 1.00),
    (2.0, 0.30, 0.55),
    (3.0, 0.10, 0.35),
    (4.02, 0.04, 0.20),
)


def pluck(n: int, sr: int, freq: float, decay: float, attack: float = 0.004,
          partials: tuple[tuple[float, float, float], ...] = PLUCK_PARTIALS) -> np.ndarray:
    """A warm plucked/mallet note: each partial decays faster than the one below it."""
    t = seconds(n, sr)
    out = np.zeros(n, dtype=np.float32)
    for mult, amp, decay_scale in partials:
        out += np.float32(amp) * np.sin(np.float32(TWO_PI * freq * mult) * t) * np.exp(-t / np.float32(decay * decay_scale))
    rise = np.clip(t / attack, 0.0, 1.0)
    return out * (0.5 - 0.5 * np.cos(np.pi * rise)).astype(np.float32)


def burst(n: int, sr: int, rng: np.random.Generator, shape: Shape) -> np.ndarray:
    """n samples of unit-RMS noise with the given magnitude shape (for one-shots)."""
    m = next_pow2(n)
    spec = noise_spectrum(m, sr, shape, rng)
    return render_spectrum(spec, m)[:n]


class Shot:
    """A small stereo canvas for layering the parts of a one-shot."""

    def __init__(self, duration: float, sr: int) -> None:
        self.sr = sr
        self.n = int(round(duration * sr))
        self.buf = np.zeros((self.n, 2), dtype=np.float32)

    def add(self, mono: np.ndarray, gain: float = 1.0, pan: float = 0.0, at: float = 0.0) -> None:
        """Mix a mono part in. `pan` is -1 (left) .. +1 (right), equal power. `at` is a start time in seconds."""
        start = int(round(at * self.sr))
        if start >= self.n:
            return
        part = mono[: self.n - start]
        angle = (np.clip(pan, -1.0, 1.0) + 1.0) * np.pi / 4.0
        # centre pan gives 1.0 on both sides, so `gain` reads as the per-channel level
        left, right = np.cos(angle) * np.sqrt(2.0), np.sin(angle) * np.sqrt(2.0)
        self.buf[start:start + len(part), 0] += part * np.float32(gain * left)
        self.buf[start:start + len(part), 1] += part * np.float32(gain * right)

    def add_stereo(self, left: np.ndarray, right: np.ndarray, gain: float = 1.0) -> None:
        """Mix in two decorrelated parts, one per side (for wide noise)."""
        self.buf[: len(left), 0] += left[: self.n] * np.float32(gain)
        self.buf[: len(right), 1] += right[: self.n] * np.float32(gain)


def finish_shot(stereo: np.ndarray, sr: int, peak: float, fade_in: float = 0.002,
                fade_out: float = 0.03, highpass_hz: float = 25.0) -> np.ndarray:
    """Clean a one-shot: remove DC and sub-bass, fade both ends to zero, normalise to `peak`."""
    n = len(stereo)
    m = next_pow2(n + sr // 20)                          # a little zero padding so the filter cannot wrap
    spec = np.fft.rfft(stereo, m, axis=0)
    f = np.arange(m // 2 + 1, dtype=np.float32) * np.float32(sr / m)
    spec *= highpass(f, highpass_hz, 2.0)[:, None]
    spec[0] = 0.0
    x = np.fft.irfft(spec, m, axis=0)[:n].astype(np.float32)
    n_in = max(2, int(fade_in * sr))
    n_out = max(2, int(fade_out * sr))
    x[:n_in] *= (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, n_in, dtype=np.float32)))[:, None]
    x[-n_out:] *= (0.5 + 0.5 * np.cos(np.linspace(0.0, np.pi, n_out, dtype=np.float32)))[:, None]
    top = float(np.max(np.abs(x)))
    if top > 0.0:
        x *= np.float32(peak / top)
    return np.ascontiguousarray(x, dtype=np.float32)
