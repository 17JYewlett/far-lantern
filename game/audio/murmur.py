"""Story mode's murmur voices: quick syllable chirps while a line of dialogue types out.

Each speaker has a `Voice` (game/content/story/cast.py: base pitch, syllables
a second, pitch spread, volume, radio) and each mood nudges its pitch and pace
(`cast.MOOD_FLAME[mood].pitch` and `.pace`). The dialogue types a line out a
character at a time; the murmur fires one chirp every few characters, so the
voice keeps step with the text:

    m = Murmur(voice, "Squeeze it. Feel it spring back?", chars_per_s=45, key="frost_morning.shop.2")
    for chirp in m.due(characters_shown):        # once a frame
        audio.play_murmur(m.samples(chirp), sample_rate=murmur.SAMPLE_RATE)

Deterministic: the same line (its id as `key`) always makes the same chirps,
and nothing here is random at run time. Pure numpy (no pygame): tests and
tools can render a line to an array. A voice with volume 0 (the narrator)
plans no chirps. The App's audio is off in hidden and --frames runs, so they
are silent; synthesis is skipped there too (see `Murmur.enabled`).

The numbers are the table below (the murmur's own tuning, like the tables at
the top of game/render/particles.py).
"""
from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np

from game.audio import dsp

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
SAMPLE_RATE = 44100            # synthesis rate; AudioEngine.play_murmur resamples to the mixer's if it differs
VOLUME = 0.20                  # the murmur sits quietly under the engine and the music (times Voice.volume)
SYLLABLE_S = (0.045, 0.095)    # a chirp's length, shortest and longest (fast voices make short syllables)
SYLLABLE_FILL = 0.75           # a chirp lasts this share of the gap between syllables
ATTACK_S = 0.005               # rise time of each chirp (no click)
RELEASE_S = 0.018              # fade at its end
GLIDE = 0.10                   # each chirp slides its pitch by up to this fraction (up or down)
QUESTION_RISE = 0.22           # the last syllable before a '?' rises this much
STATEMENT_FALL = -0.12         # ... before '.' or '!' it falls
HARMONICS = (1.0, 0.55, 0.30, 0.16, 0.08)   # partial amplitudes of a bright vowel
DULL_ROLLOFF = 0.45            # a dark vowel (o, u) multiplies each higher partial by this again
PITCH_RANGE_HZ = (70.0, 900.0)
RADIO_HP_HZ = 450.0            # a radio voice is band-limited ...
RADIO_LP_HZ = 2400.0
RADIO_DRIVE = 2.2              # ... and a little overdriven
VOWEL_BRIGHT = {"i": 1.0, "e": 0.85, "y": 0.8, "a": 0.6, "o": 0.25, "u": 0.15}
CONSONANT_BRIGHT = 0.5


@dataclass(frozen=True)
class Chirp:
    """One syllable: it fires when character `at` (0-based) has been shown."""

    at: int
    hz: float
    seconds: float
    glide: float          # fractional pitch change over the chirp (+ rises)
    bright: float         # 0 dark vowel .. 1 bright vowel


def _unit(key: str, i: int, salt: str = "") -> float:
    """A repeatable number in [0, 1) for syllable i of a line."""
    return (zlib.crc32(f"{key}|{i}|{salt}".encode("utf-8")) & 0xFFFFFF) / float(0x1000000)


def _brightness(text: str, i: int) -> float:
    """How bright the vowel nearest the syllable's first letter is."""
    for ch in text[i:i + 4].lower():
        if ch in VOWEL_BRIGHT:
            return VOWEL_BRIGHT[ch]
    return CONSONANT_BRIGHT


def plan(text: str, base_hz: float, syllables_per_s: float, spread: float, chars_per_s: float, *,
         pitch: float = 1.0, pace: float = 1.0, key: str = "", volume: float = 1.0) -> tuple[Chirp, ...]:
    """The chirps for a line typed at `chars_per_s`: one every few characters, on letters only.

    A chirp always starts a word that begins after a long enough gap, so short
    words are heard; punctuation and spaces never chirp, which gives commas
    and full stops their pause for free."""
    if volume <= 0.0 or not text or syllables_per_s <= 0.0 or chars_per_s <= 0.0:
        return ()
    rate = syllables_per_s * max(pace, 0.1)
    step = max(1.0, chars_per_s / rate)                      # characters between syllables
    gap_s = step / chars_per_s
    seconds = min(max(gap_s * SYLLABLE_FILL, SYLLABLE_S[0]), SYLLABLE_S[1])
    out: list[Chirp] = []
    since = step                                             # the first letter always speaks
    for i, ch in enumerate(text):
        since += 1.0
        if not ch.isalpha() or since < step:
            continue
        since = 0.0
        n = len(out)
        u = _unit(key, n)
        hz = base_hz * pitch * (1.0 + spread * (2.0 * u - 1.0))
        hz = min(max(hz, PITCH_RANGE_HZ[0]), PITCH_RANGE_HZ[1])
        glide = GLIDE * (2.0 * _unit(key, n, "glide") - 1.0)
        out.append(Chirp(i, hz, seconds, glide, _brightness(text, i)))
    # intonation: the last syllable before each sentence end rises for a question, falls otherwise
    for j, c in enumerate(out):
        nxt = out[j + 1].at if j + 1 < len(out) else len(text)
        tail = text[c.at:nxt]
        mark = next((p for p in tail if p in "?.!"), "")
        if mark:
            bend = QUESTION_RISE if mark == "?" else STATEMENT_FALL
            out[j] = Chirp(c.at, c.hz, c.seconds, bend, c.bright)
    return tuple(out)


def _radio(x: np.ndarray, sr: int) -> np.ndarray:
    """Band-limit a chirp like a small radio speaker (zero-phase, in the frequency domain)."""
    spec = np.fft.rfft(x)
    spec *= dsp.bandpass(np.fft.rfftfreq(len(x), 1.0 / sr), RADIO_HP_HZ, RADIO_LP_HZ)
    return np.fft.irfft(spec, len(x))


def synth(chirp: Chirp, sample_rate: int = SAMPLE_RATE, radio: bool = False, volume: float = 1.0) -> np.ndarray:
    """One syllable as float32 stereo samples, shape (n, 2), within -1..1."""
    sr = int(sample_rate)
    n = max(8, int(chirp.seconds * sr))
    t = np.arange(n, dtype=np.float64) / sr
    freq = chirp.hz * (1.0 + chirp.glide * (t / chirp.seconds))
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    wave = np.zeros(n)
    roll = 1.0
    for h, amp in enumerate(HARMONICS):
        wave += amp * roll * np.sin((h + 1) * phase)
        roll *= 1.0 - (1.0 - DULL_ROLLOFF) * (1.0 - chirp.bright)
    attack = np.clip(t / ATTACK_S, 0.0, 1.0)
    release = np.clip((chirp.seconds - t) / RELEASE_S, 0.0, 1.0)
    body = np.exp(-t / max(chirp.seconds * 0.7, 1e-3))
    edges = attack * release
    wave *= edges * (0.45 + 0.55 * body)
    if radio:                                     # the filter spreads a little energy to the ends: fade again
        wave = np.tanh(_radio(wave, sr) * RADIO_DRIVE) * edges
    peak = float(np.max(np.abs(wave))) or 1.0
    mono = (wave / peak * VOLUME * max(0.0, volume)).astype(np.float32)
    return np.stack([mono, mono], axis=1)


class Murmur:
    """The murmur for one line: which chirps are due as the line types out."""

    def __init__(self, voice, text: str, chars_per_s: float, mood=None, key: str = "",
                 enabled: bool = True) -> None:
        pitch = getattr(mood, "pitch", 1.0)
        pace = getattr(mood, "pace", 1.0)
        self.voice = voice
        self.enabled = bool(enabled)
        self.chirps = plan(text, voice.base_hz, voice.syllables_per_s, voice.spread, chars_per_s,
                           pitch=pitch, pace=pace, key=key, volume=voice.volume) if self.enabled else ()
        self._next = 0

    def due(self, shown: int) -> list[Chirp]:
        """Chirps whose character has appeared since the last call (shown = characters on screen)."""
        out = []
        while self._next < len(self.chirps) and self.chirps[self._next].at < shown:
            out.append(self.chirps[self._next])
            self._next += 1
        return out

    def finish(self) -> None:
        """The player skipped the typing: the rest of the line stays quiet."""
        self._next = len(self.chirps)

    def samples(self, chirp: Chirp, sample_rate: int = SAMPLE_RATE) -> np.ndarray:
        return synth(chirp, sample_rate, radio=bool(getattr(self.voice, "radio", False)),
                     volume=float(getattr(self.voice, "volume", 1.0)))
