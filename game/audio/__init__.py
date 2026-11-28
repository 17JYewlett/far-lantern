"""Procedural audio: every sound is synthesised with numpy at start-up.

There are no audio files. See README.md in this folder for the design, the
layer list and how to tune or replace things.

    from game.audio import AudioEngine, AudioState

    audio = AudioEngine(enabled=not args.no_audio)
    audio.update(dt, AudioState(throttle=..., air=..., ...))     # every frame
    audio.play("stage")                                          # on events

Imports allowed here: pygame, numpy, game.config.
"""
from __future__ import annotations

from . import tuning
from .bank import Clip, SoundBank, build_bank
from .engine import AudioEngine
from .mixing import AudioState, LayerMixer

# Names accepted by AudioEngine.play().
SOUND_NAMES: tuple[str, ...] = tuple(tuning.ONESHOT_PEAK)
# Suggested sim-event -> sound mapping used by AudioEngine.play_event().
EVENT_SOUNDS: dict[str, str] = tuning.EVENT_SOUNDS

__all__ = [
    "AudioEngine", "AudioState", "LayerMixer", "SoundBank", "Clip", "build_bank",
    "SOUND_NAMES", "EVENT_SOUNDS", "tuning",
]
