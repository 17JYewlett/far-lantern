"""Builds every sound the game uses, as numpy arrays, in well under a second.

No pygame here: the bank is plain data, so tools and tests can analyse it or
write it to WAV without an audio device. engine.py turns it into mixer Sounds.
"""
from __future__ import annotations

import time
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import loops, oneshots, tuning


@dataclass(frozen=True)
class Clip:
    """One synthesised sound at its mix level."""

    name: str
    samples: np.ndarray        # float32, shape (n, 2), range -1..1
    loop: bool                 # True for the continuous layers
    sample_rate: int

    @property
    def duration(self) -> float:
        """Length in seconds."""
        return len(self.samples) / self.sample_rate


@dataclass
class SoundBank:
    """All clips, keyed by name, plus how long they took to make."""

    sample_rate: int
    clips: dict[str, Clip] = field(default_factory=dict)
    build_seconds: float = 0.0
    timings: dict[str, float] = field(default_factory=dict)      # seconds per clip

    def loops(self) -> list[Clip]:
        """The continuous layers, in tuning.LAYERS order."""
        return [c for c in self.clips.values() if c.loop]

    def one_shots(self) -> list[Clip]:
        """The one-shots, in the order of oneshots.builders()."""
        return [c for c in self.clips.values() if not c.loop]


def build_bank(sample_rate: int = tuning.SAMPLE_RATE, seed: int = tuning.SEED) -> SoundBank:
    """Synthesise every loop and one-shot.

    Deterministic for a given (sample_rate, seed). Each clip has its own random
    stream, so retuning one sound never changes another.
    """
    start = time.perf_counter()
    bank = SoundBank(sample_rate=sample_rate)
    jobs = [(name, fn, True) for name, fn in loops.builders().items()]
    jobs += [(name, fn, False) for name, fn in oneshots.builders().items()]
    for name, build, is_loop in jobs:
        t0 = time.perf_counter()
        samples = build(sample_rate, np.random.default_rng([seed, zlib.crc32(name.encode())]))
        bank.clips[name] = Clip(name=name, samples=samples, loop=is_loop, sample_rate=sample_rate)
        bank.timings[name] = time.perf_counter() - t0
    bank.build_seconds = time.perf_counter() - start
    return bank
