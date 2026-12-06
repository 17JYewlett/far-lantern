"""The sound while the game is held (game/pause.py): a held flight's one-shots wait with it, and while the
window is away no new sound starts.

    held = HeldSound()
    held.hold_shots() / held.release_shots(resume)    a flight is held (Esc, Options / Menu, or the window): the
                                                      sound engine's one-shot channels pause (a leak's hiss, the
                                                      escape tower's rush, Marmalade's rumble), and go on when it
                                                      does, or fade out (resume False: the flight is being left)
    held.mute(audio) / held.unmute(audio)             the window is away: the engine's master volume is 0, so no
                                                      new sound starts (a talking scene's murmur types on in
                                                      silence); it comes back as it was, the layers gliding up
    held.after_unpause()                              pygame.mixer.unpause let every channel go: a flight still
                                                      held keeps its one-shots waiting

Under an Esc pause the music plays on (DECISIONS entry 71) and the engine's looping layers duck by themselves
(`AudioState(paused=True)`): only the one-shots, timed to the world, are held. They are the engine's own
channels by its layout (game/audio/engine.py: every mixer channel after the len(LAYERS) looping ones); a paused
channel stays busy, so the engine plays the pause's click on another. Nothing here raises: with no mixer
there is nothing to hold.
"""
from __future__ import annotations

from typing import Any

import pygame

from game.audio import tuning as audio_tuning


def shot_channels() -> list[pygame.mixer.Channel]:
    """The sound engine's one-shot channels (none without a mixer)."""
    try:
        if pygame.mixer.get_init() is None:
            return []
        return [pygame.mixer.Channel(i) for i in range(len(audio_tuning.LAYERS), pygame.mixer.get_num_channels())]
    except Exception:  # noqa: BLE001 - sound must never stop the game
        return []


class HeldSound:
    """Whether a held flight's one-shots are paused, and the master volume kept while the window is away."""

    def __init__(self) -> None:
        self.shots = False                  # the one-shot channels are paused with a held flight
        self.master: float | None = None    # the engine's master volume, kept while muted (None: not muted)

    def hold_shots(self) -> None:
        """Pause every one-shot playing now; the ones started after (the pause's click) play."""
        if not self.shots:
            self.shots = True
            self._pause()

    def release_shots(self, resume: bool = True) -> None:
        """Let them go on where they were (`resume`), or fade them out: the flight they belong to is left."""
        if not self.shots:
            return
        self.shots = False
        for channel in shot_channels():
            try:
                channel.unpause()
                if not resume:
                    channel.fadeout(audio_tuning.STOP_FADE_MS)
            except Exception:  # noqa: BLE001
                pass

    def after_unpause(self) -> None:
        """pygame.mixer.unpause let every channel go: the one-shots of a flight still held wait on."""
        if self.shots:
            self._pause()

    def mute(self, audio: Any) -> None:
        """No new sound from the engine (play and play_murmur stay silent at master 0) until `unmute`."""
        master = getattr(audio, "master", None)
        set_master = getattr(audio, "set_master", None)
        if self.master is not None or isinstance(master, bool) or not isinstance(master, (int, float)) \
                or not callable(set_master):
            return
        self.master = float(master)
        set_master(0.0)

    def unmute(self, audio: Any) -> None:
        """The master volume as it was before `mute`."""
        if self.master is None:
            return
        set_master = getattr(audio, "set_master", None)
        if callable(set_master):
            set_master(self.master)
        self.master = None

    @staticmethod
    def _pause() -> None:
        for channel in shot_channels():
            try:
                channel.pause()
            except Exception:  # noqa: BLE001
                pass
