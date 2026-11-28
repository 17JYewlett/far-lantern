"""AudioEngine: the only part of the audio module that touches pygame.mixer.

Layout: the first len(tuning.LAYERS) mixer channels each loop one continuous
layer for as long as the engine runs; `update()` only moves their volumes. The
remaining channels are a small pool for one-shots.

Promise to callers: no public method ever raises. If the mixer cannot start, or
the engine was created with enabled=False, every call is a silent no-op.
"""
from __future__ import annotations

import math
import time

import numpy as np
import pygame

from . import tuning
from .bank import SoundBank, build_bank
from .mixing import AudioState, LayerMixer


def encode(samples: np.ndarray, size: int, channels: int) -> bytes:
    """Float stereo samples -> raw bytes in the mixer's format (16-bit signed or 32-bit float)."""
    x = samples
    if channels == 1:
        x = x.mean(axis=1, keepdims=True)
    elif channels > 2:
        x = np.concatenate([x, np.zeros((len(x), channels - 2), dtype=x.dtype)], axis=1)
    if size == -16:
        return (np.clip(x, -1.0, 1.0) * 32767.0).astype("<i2").tobytes()
    if size == 32:
        return np.ascontiguousarray(x, dtype="<f4").tobytes()
    raise ValueError(f"unsupported mixer sample size {size}")


class AudioEngine:
    """Procedural sound for the whole game.

    Typical use, once per frame from a scene:

        audio.update(dt, AudioState(throttle=vessel.throttle, air=..., ...))

    and from event handlers:

        audio.play("stage")
    """

    def __init__(self, enabled: bool = True) -> None:
        self._ok = False
        self._master = min(1.0, max(0.0, tuning.MASTER_VOLUME))     # what was asked for
        self._master_now = self._master                             # what the layers currently use (eased)
        self._mixer = LayerMixer()
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._loop_channels: dict[str, pygame.mixer.Channel] = {}
        self._shot_channels: list[pygame.mixer.Channel] = []
        self._shot_started: list[float] = []
        self._last_played: dict[str, float] = {}
        self._applied: dict[str, int] = {}            # last volume step sent to each loop channel
        self._loops_running = False
        self._restart_at = 0.0
        self.bank: SoundBank | None = None            # kept so tools can inspect what is playing
        self.build_seconds = 0.0                      # how long synthesis took
        self.last_error = ""                          # text of the last swallowed error, for debugging
        if enabled:
            try:
                self._start()
                self._ok = True
            except Exception as exc:                  # no device, no mixer, odd format: stay silent
                self.last_error = repr(exc)
                self._ok = False

    # ------------------------------------------------------------------
    # Frozen interface
    # ------------------------------------------------------------------
    def update(self, dt: float, state: AudioState) -> None:
        """Call once per frame, also while paused, so volumes can ease."""
        if not self._ok:
            return
        try:
            if not self._loops_running:
                if time.perf_counter() < self._restart_at:
                    return                            # still fading out after stop_all()
                self._mixer.reset()                   # so every layer eases in from silence
                self._start_loops()
            gains = self._mixer.step(dt, state)
            self._ease_master(dt)
            self._apply(gains)
            if self._mixer.tick_due:
                self.play("tick", self._mixer.tick_volume)
        except pygame.error as exc:
            self._fail(exc)
        except Exception as exc:                      # a bad state object must not take the game down
            self.last_error = repr(exc)

    def play(self, name: str, volume: float = 1.0) -> None:
        """Play a one-shot by name. Unknown names are ignored. `volume` is 0..1."""
        if not self._ok:
            return
        try:
            sound = self._sounds.get(name)
            if sound is None or name in self._loop_channels:
                return
            level = min(1.0, max(0.0, float(volume))) * self._master
            if not level > 0.0:
                return
            now = time.perf_counter()
            if now - self._last_played.get(name, -1.0) < tuning.ONESHOT_MIN_GAP_S:
                return
            self._last_played[name] = now
            index = self._pick_shot_channel()
            channel = self._shot_channels[index]
            channel.set_volume(level)
            channel.play(sound)
            channel.set_volume(level)
            self._shot_started[index] = now
        except pygame.error as exc:
            self._fail(exc)
        except Exception as exc:
            self.last_error = repr(exc)

    def set_master(self, volume: float) -> None:
        """Master volume, 0..1.

        One-shots use it from the next play(). The continuous layers glide to it
        over the next few update() calls (a sudden jump would click).
        """
        try:
            value = float(volume)
        except (TypeError, ValueError):
            return
        if value == value:                            # ignore NaN
            self._master = min(1.0, max(0.0, value))

    def stop_all(self) -> None:
        """Fade everything out quickly. The layers start again on the next update()."""
        if not self._ok:
            return
        try:
            for channel in self._shot_channels:
                channel.fadeout(tuning.STOP_FADE_MS)
            for channel in self._loop_channels.values():
                channel.fadeout(tuning.STOP_FADE_MS)
            self._loops_running = False
            self._restart_at = time.perf_counter() + tuning.STOP_FADE_MS / 1000.0 + 0.03
            self._mixer.reset()
            self._applied.clear()
        except pygame.error as exc:
            self._fail(exc)

    # ------------------------------------------------------------------
    # Extras
    # ------------------------------------------------------------------
    @property
    def enabled(self) -> bool:
        """True when sound is actually running."""
        return self._ok

    @property
    def master(self) -> float:
        """Current master volume, 0..1."""
        return self._master

    @property
    def names(self) -> tuple[str, ...]:
        """One-shot names that play() accepts right now (empty when disabled)."""
        return tuple(n for n in self._sounds if n not in self._loop_channels)

    def play_event(self, kind: str, volume: float = 1.0) -> None:
        """Play the default sound for a sim event kind (see tuning.EVENT_SOUNDS). Unmapped kinds are ignored."""
        name = tuning.EVENT_SOUNDS.get(kind)
        if name:
            self.play(name, volume)

    def play_murmur(self, samples: np.ndarray, volume: float = 1.0, sample_rate: int | None = None) -> None:
        """Play one short synthesised clip, float (n, 2) or (n,): story mode's murmur (game/audio/murmur.py).

        `sample_rate` is the clip's rate; it is resampled when the mixer runs at another. Never raises."""
        if not self._ok:
            return
        try:
            level = min(1.0, max(0.0, float(volume))) * self._master
            init = pygame.mixer.get_init()
            if not level > 0.0 or not init:
                return
            rate, size, channels = init
            x = np.asarray(samples, dtype=np.float32)
            x = np.stack([x, x], axis=1) if x.ndim == 1 else x
            if sample_rate and int(sample_rate) != rate and len(x) > 1:
                pos = np.linspace(0.0, len(x) - 1.0, max(2, int(len(x) * rate / int(sample_rate))))
                x = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in range(2)], axis=1)
            index = self._pick_shot_channel()
            channel = self._shot_channels[index]
            channel.set_volume(level)
            channel.play(pygame.mixer.Sound(buffer=encode(x, size, channels)))
            self._shot_started[index] = time.perf_counter()
        except pygame.error as exc:
            self._fail(exc)
        except Exception as exc:
            self.last_error = repr(exc)

    def shutdown(self) -> None:
        """Stop everything and close the mixer. Safe to call more than once."""
        was_ok, self._ok = self._ok, False
        if was_ok:
            try:
                pygame.mixer.stop()
                pygame.mixer.quit()
            except pygame.error:
                pass

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    def _start(self) -> None:
        if pygame.mixer.get_init():
            pygame.mixer.quit()                       # make sure our format and small buffer are used
        try:
            pygame.mixer.pre_init(tuning.SAMPLE_RATE, tuning.SAMPLE_SIZE, tuning.CHANNELS, tuning.BUFFER,
                                  allowedchanges=0)   # ask SDL to convert rather than change our format
        except TypeError:
            pygame.mixer.pre_init(tuning.SAMPLE_RATE, tuning.SAMPLE_SIZE, tuning.CHANNELS, tuning.BUFFER)
        pygame.mixer.init()
        rate, size, channels = pygame.mixer.get_init()
        bank = build_bank(rate)                       # synthesise at whatever rate we really got
        self.bank = bank
        self.build_seconds = bank.build_seconds
        for clip in bank.clips.values():
            self._sounds[clip.name] = pygame.mixer.Sound(buffer=encode(clip.samples, size, channels))
        layer_count = len(tuning.LAYERS)
        pygame.mixer.set_num_channels(layer_count + tuning.ONESHOT_CHANNELS)
        pygame.mixer.set_reserved(layer_count)
        self._loop_channels = {name: pygame.mixer.Channel(i) for i, name in enumerate(tuning.LAYERS)}
        self._shot_channels = [pygame.mixer.Channel(layer_count + i) for i in range(tuning.ONESHOT_CHANNELS)]
        self._shot_started = [0.0] * tuning.ONESHOT_CHANNELS

    def _start_loops(self) -> None:
        for name, channel in self._loop_channels.items():
            channel.set_volume(0.0)
            channel.play(self._sounds[name], loops=-1)
            channel.set_volume(0.0)
        self._applied.clear()
        self._loops_running = True

    def _apply(self, gains: dict[str, float]) -> None:
        """Send layer gains (before master) to the loop channels, skipping unchanged volume steps."""
        for name, channel in self._loop_channels.items():
            volume = gains.get(name, 0.0) * self._master_now
            step = int(volume * 128.0 + 0.5)          # SDL_mixer volumes have 129 steps
            if self._applied.get(name) != step:
                channel.set_volume(step / 128.0)
                self._applied[name] = step

    def _ease_master(self, dt: float) -> None:
        """Glide the layers' master volume toward the requested one."""
        gap = self._master - self._master_now
        if abs(gap) < 1e-3:
            self._master_now = self._master
            return
        try:
            seconds = min(0.25, max(0.0, float(dt)))
        except (TypeError, ValueError):
            seconds = 0.0
        if seconds == seconds:                        # not NaN
            self._master_now += gap * (1.0 - math.exp(-seconds / tuning.MASTER_EASE_S))

    def _pick_shot_channel(self) -> int:
        for i, channel in enumerate(self._shot_channels):
            if not channel.get_busy():
                return i
        return min(range(len(self._shot_channels)), key=self._shot_started.__getitem__)   # reuse the oldest

    def _fail(self, exc: Exception) -> None:
        """The mixer went away under us (for example pygame.quit()): go quiet for good."""
        self.last_error = repr(exc)
        self._ok = False
