"""Measurements for checking sounds by numbers instead of by ear.

Used by tools/audio_check.py and the tests. Pure numpy.

What each number is for:
  peak         clipping guard (must stay at or under 0.98)
  rms          loudness
  dc           a constant offset wastes headroom and thumps when a sound starts or stops
  seam         for loops: the jump from the last sample back to the first
  max_step     largest jump between neighbouring samples: a click detector
  edge         for one-shots: how far from zero the first and last samples are
  centroid     "brightness" in Hz
  below_400 / above_4k   share of the energy in the rumble band and in the piercing band
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .bank import Clip


def peak(x: np.ndarray) -> float:
    """Largest absolute sample."""
    return float(np.max(np.abs(x))) if len(x) else 0.0


def rms(x: np.ndarray) -> float:
    """Root-mean-square level over all channels."""
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if len(x) else 0.0


def dc_offset(x: np.ndarray) -> float:
    """Largest per-channel mean, as an absolute value."""
    return float(np.max(np.abs(np.mean(x, axis=0, dtype=np.float64))))


def max_step(x: np.ndarray) -> float:
    """Largest jump between two neighbouring samples."""
    return float(np.max(np.abs(np.diff(x, axis=0)))) if len(x) > 1 else 0.0


def seam(x: np.ndarray) -> tuple[float, float]:
    """(jump, ratio) at the loop point.

    `jump` is |first - last| (worst channel). `ratio` compares it with the RMS
    size of an ordinary sample-to-sample step inside the loop: around 1 means
    the seam is indistinguishable from any other pair of samples, and a click
    would show up as a ratio of tens or hundreds.
    """
    jump = float(np.max(np.abs(x[0] - x[-1])))
    typical = float(np.sqrt(np.mean(np.square(np.diff(x, axis=0), dtype=np.float64))))
    return jump, jump / max(typical, 1e-12)


def edge(x: np.ndarray) -> float:
    """Largest absolute value of the first and last samples (should be about zero for a one-shot)."""
    return float(max(np.max(np.abs(x[0])), np.max(np.abs(x[-1]))))


def power_spectrum(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    """(frequencies, power) summed over channels, for the whole clip."""
    spec = np.fft.rfft(x.astype(np.float32), axis=0)
    power = np.sum(spec.real.astype(np.float64) ** 2 + spec.imag.astype(np.float64) ** 2, axis=-1) if x.ndim == 2 \
        else spec.real.astype(np.float64) ** 2 + spec.imag.astype(np.float64) ** 2
    return np.fft.rfftfreq(len(x), 1.0 / sr), power


def band_fraction(x: np.ndarray, sr: int, lo: float, hi: float) -> float:
    """Share of the clip's energy between lo and hi Hz (0..1)."""
    f, p = power_spectrum(x, sr)
    total = float(p.sum())
    return float(p[(f >= lo) & (f < hi)].sum()) / total if total > 0.0 else 0.0


def centroid(x: np.ndarray, sr: int) -> float:
    """Energy-weighted mean frequency in Hz."""
    f, p = power_spectrum(x, sr)
    total = float(p.sum())
    return float((f * p).sum()) / total if total > 0.0 else 0.0


def spectrogram(x: np.ndarray, sr: int, window: int = 4096,
                hop: int | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Short-time spectrum of the mono mix.

    Returns (frequencies[F], times[T], level_db[F, T]) where 0 dB is a
    full-scale sine. Clips shorter than the window are zero-padded.
    """
    mono = x.mean(axis=1) if x.ndim == 2 else x
    hop = hop or window // 4
    if len(mono) < window:
        mono = np.concatenate([mono, np.zeros(window - len(mono), dtype=mono.dtype)])
    pad = (-(len(mono) - window)) % hop
    if pad:
        mono = np.concatenate([mono, np.zeros(pad, dtype=mono.dtype)])
    frames = np.lib.stride_tricks.sliding_window_view(mono, window)[::hop]
    win = np.hanning(window).astype(np.float32)
    mag = np.abs(np.fft.rfft(frames * win, axis=1)) / (win.sum() / 2.0)
    db = 20.0 * np.log10(np.maximum(mag, 1e-7))
    freqs = np.fft.rfftfreq(window, 1.0 / sr)
    times = (np.arange(len(frames)) * hop + window / 2.0) / sr
    return freqs, times, db.T.astype(np.float32)


@dataclass(frozen=True)
class ClipStats:
    """Everything audio_check prints about one clip."""

    name: str
    loop: bool
    duration: float
    peak: float
    rms: float
    dc: float
    max_step: float
    seam_jump: float           # loops only (0 for one-shots)
    seam_ratio: float          # loops only
    edge: float                # one-shots only (0 for loops)
    centroid_hz: float
    below_400: float           # energy share under 400 Hz
    above_4k: float            # energy share over 4 kHz


def measure(clip: Clip) -> ClipStats:
    """All the numbers for one clip."""
    x = clip.samples
    jump, ratio = seam(x) if clip.loop else (0.0, 0.0)
    return ClipStats(
        name=clip.name, loop=clip.loop, duration=clip.duration,
        peak=peak(x), rms=rms(x), dc=dc_offset(x), max_step=max_step(x),
        seam_jump=jump, seam_ratio=ratio, edge=0.0 if clip.loop else edge(x),
        centroid_hz=centroid(x, clip.sample_rate),
        below_400=band_fraction(x, clip.sample_rate, 0.0, 400.0),
        above_4k=band_fraction(x, clip.sample_rate, 4000.0, clip.sample_rate),
    )


def find_clicks(samples: np.ndarray, sample_rate: int, buffer: int, floor: float = 0.02,
                ratio: float = 3.0) -> tuple[list[tuple[float, float, float]], float]:
    """Look for volume-step clicks in a recording of the mixer's output.

    SDL_mixer changes a channel's volume only between audio buffers, so a click
    made by volume handling can only sit on a buffer boundary. For each boundary
    this compares the "kink" there (the second difference) with the sharpest
    kink in the half buffer on either side. A click is a boundary kink that is
    both larger than `floor` and `ratio` times sharper than its surroundings.

    Returns ([(time in seconds, size, ratio)] for each click, largest boundary kink).
    """
    if len(samples) < 3:
        return [], 0.0
    kink = np.abs(np.diff(samples, n=2, axis=0))
    kink = kink.max(axis=1) if kink.ndim == 2 else kink
    centre = np.arange(len(kink)) + 1
    on_boundary = (centre % buffer == 0) | (centre % buffer == buffer - 1)
    clicks: list[tuple[float, float, float]] = []
    for i in np.nonzero(on_boundary & (kink > floor))[0]:
        lo, hi = max(0, i - buffer // 2), min(len(kink), i + buffer // 2)
        around = kink[lo:hi][~on_boundary[lo:hi]]
        sharpness = float(kink[i]) / max(float(around.max()) if len(around) else 0.0, 1e-9)
        if sharpness > ratio:
            clicks.append((float(i) / sample_rate, float(kink[i]), sharpness))
    return clicks, float(kink[on_boundary].max()) if on_boundary.any() else 0.0
