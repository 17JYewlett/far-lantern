"""Render what the game would sound like, without an audio device.

`mixdown` replays a scripted sequence of AudioStates through the real
LayerMixer and sums the real clips exactly as the mixer would (per-frame volume
steps, 129 volume levels, master volume). The result can be written to a WAV
for a human to listen to, and checked for clipping by a machine.

`demo_flight` is a made-up but plausible flight that visits every layer: pad,
launch, max-Q, thin air, a coast, the burn that resolves the orbit, warp,
pause, de-orbit, re-entry and a soft landing.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np

from . import tuning
from .bank import SoundBank
from .mixing import AudioState, LayerMixer

Script = Callable[[float], AudioState]


@dataclass(frozen=True)
class Cue:
    """A one-shot at a moment in the script."""

    time: float
    name: str
    volume: float = 1.0


def _add_looped(out: np.ndarray, loop: np.ndarray, i0: int, i1: int, gain: float) -> None:
    """out[i0:i1] += the loop (wrapping as needed) * gain."""
    n = len(loop)
    pos = i0
    while pos < i1:
        start = pos % n
        count = min(i1 - pos, n - start)
        out[pos:pos + count] += loop[start:start + count] * np.float32(gain)
        pos += count


def _quantise(volume: float) -> float:
    """SDL_mixer volumes have 129 steps."""
    return int(min(1.0, max(0.0, volume)) * 128.0 + 0.5) / 128.0


def mixdown(bank: SoundBank, script: Script, duration: float, cues: Sequence[Cue] = (), fps: int = 60,
            master: float = tuning.MASTER_VOLUME) -> tuple[np.ndarray, list[dict[str, float]]]:
    """Mix `duration` seconds of the script.

    Returns (stereo float32 samples, per-frame layer gains). The samples are NOT
    clipped, so a peak above 1.0 means the real mixer would have clipped there.
    """
    sr = bank.sample_rate
    out = np.zeros((int(duration * sr), 2), dtype=np.float32)
    mixer = LayerMixer()
    history: list[dict[str, float]] = []
    shots = [(c.time, c.name, c.volume) for c in cues]
    frames = int(duration * fps)
    for frame in range(frames):
        t = frame / fps
        gains = mixer.step(1.0 / fps, script(t))
        history.append(gains)
        i0, i1 = int(round(frame * sr / fps)), min(len(out), int(round((frame + 1) * sr / fps)))
        for name, gain in gains.items():
            volume = _quantise(gain * master)
            if volume > 0.0:
                _add_looped(out, bank.clips[name].samples, i0, i1, volume)
        if mixer.tick_due:
            shots.append((t, "tick", mixer.tick_volume))
    for at, name, volume in shots:
        clip = bank.clips.get(name)
        if clip is None:
            continue
        i0 = int(at * sr)
        part = clip.samples[: max(0, len(out) - i0)]
        out[i0:i0 + len(part)] += part * np.float32(_quantise(volume * master))
    return out, history


# --------------------------------------------------------------------------
# A scripted flight for listening and for the clipping check
# --------------------------------------------------------------------------
_ATMO_TOP = 160.0        # metres; toy numbers in the spirit of the 1 km home world
_SCALE_HEIGHT = 35.0
_PE_START = -1160.0      # periapsis clearance on the pad: minus (radius + atmosphere)
DEMO_SECONDS = 76.0


def _air(altitude: float) -> float:
    return math.exp(-altitude / _SCALE_HEIGHT) if altitude < _ATMO_TOP else 0.0


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * min(1.0, max(0.0, t))


def _demo_state(t: float) -> AudioState:
    if t < 2.0:                                           # waiting on the pad
        return AudioState()
    if t < 24.0:                                          # ascent burn
        climb = t - 2.0
        altitude = min(300.0, 0.55 * climb * climb)
        speed = 6.0 * climb
        air = _air(altitude)
        clearance = _lerp(_PE_START, -380.0, ((t - 8.0) / 16.0)) if t > 8.0 else _PE_START
        return AudioState(throttle=1.0, air=air, dynamic_pressure=min(1.0, air * speed * speed / 850.0),
                          speed=speed, altitude=altitude, vertical_speed=1.1 * climb, landed=False,
                          periapsis_clearance=clearance)
    if t < 30.0:                                          # coast: engine off, the uneasy interval is exposed
        return AudioState(throttle=0.0, air=0.0, speed=140.0, altitude=300.0, landed=False, periapsis_clearance=-380.0)
    if t < 36.0:                                          # circularisation burn: the interval climbs and resolves
        return AudioState(throttle=0.6, air=0.0, speed=150.0, altitude=300.0, landed=False,
                          periapsis_clearance=_lerp(-380.0, 40.0, (t - 30.0) / 5.6))
    if t < 54.0:                                          # in orbit, with a stretch of warp and a pause
        return AudioState(throttle=0.0, air=0.0, speed=160.0, altitude=300.0, landed=False, periapsis_clearance=40.0,
                          warp=50.0 if 44.0 <= t < 48.0 else 1.0, paused=50.0 <= t < 52.0)
    if t < 58.0:                                          # retro burn: the orbit un-resolves
        return AudioState(throttle=0.5, air=0.0, speed=150.0, altitude=300.0, landed=False,
                          periapsis_clearance=_lerp(40.0, -500.0, (t - 54.0) / 4.0))
    if t < 70.0:                                          # re-entry and a braking burn at the end
        fall = (t - 58.0) / 12.0
        altitude = 300.0 * (1.0 - fall) ** 1.6
        speed = _lerp(150.0, 4.0, fall ** 0.8)
        air = _air(altitude)
        return AudioState(throttle=0.7 if t > 66.5 else 0.0, air=air,
                          dynamic_pressure=min(1.0, air * speed * speed / 850.0), speed=speed, altitude=altitude,
                          vertical_speed=-max(2.0, 40.0 * (1.0 - fall)), landed=False,
                          periapsis_clearance=_lerp(-500.0, -1100.0, fall))
    return AudioState()                                   # landed


def demo_flight() -> tuple[Script, list[Cue], float]:
    """(script, cues, duration in seconds) for the demonstration flight."""
    cues = [
        Cue(0.6, "click"), Cue(1.0, "place"), Cue(1.4, "error"),
        Cue(2.0, "launch"), Cue(14.0, "booster_drop"), Cue(24.0, "stage"),
        Cue(36.4, "toast"),
        Cue(70.0, "touchdown_soft"), Cue(71.2, "awaken"),
    ]
    return _demo_state, cues, DEMO_SECONDS
