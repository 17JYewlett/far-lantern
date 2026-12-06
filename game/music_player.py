"""The music player: one streamed track at a time, and where to carry on when a track comes back.

`MusicPlayer` streams with pygame.mixer.music (the synthesised sound bank keeps its own
channels). Every call is safe without a mixer: a scripted or silent run plays nothing,
and the clock stands in for the stream's position. Which track plays where, and the
now-playing notice, are game/music.py's.

Coming straight back to the track just left, less than RESUME_S later (the background
after a crash and R, a story's own track after its failure card, a paused story picked up
again from the menu), carries on where it was left and is not announced again: `want`
returns False. Left within RESUME_END_S of its end, it starts again from the top, still
unannounced. Only the last track left is remembered, and `forget()` drops it: game/music.py
calls it when a story run starts at its first beat, so a story replayed after its ending
starts its track from the top, with its notice (every story, not only Frost Morning, whose
ending already changes track).

The clock is the wall clock only for a player that can be heard. One made with `enabled`
False (a scripted or --no-audio run) counts SILENT_FRAME_S for each `want` call instead, and
the App calls `want` once a frame: what a scripted run shows depends on its frames, never on
how fast the machine ran them (scripted runs stay repeatable).
"""

from __future__ import annotations

import time
from typing import Callable

import pygame

from game import paths

ROOT = paths.bundle_root()        # the project folder, or the PyInstaller bundle (game/paths.py)
MUSIC_DIR = ROOT / "assets" / "music"

LENGTH_S = {                  # seconds, measured from the files (2026-12-03): a remembered position wraps at these
    "Lanterns_in_the_Drift": 179.44,
    "Coming_Home_Through_Sunlight": 178.93,
    "A_Vessel_Left_Behind": 165.40,
    "Crossing_the_Far_Frontier": 180.35,
    "Seven_Stars_and_You": 179.72,
    "Drift_Toward_Stillness": 177.19,
}

# tuning
VOLUME = 0.55                 # music under the synthesised sound effects
FADE_IN_MS = 1200
RESUME_S = 120.0              # the track just left, back within this, carries on where it was, unannounced
RESUME_END_S = 5.0            # ...from the top when it was left this close to its end
SILENT_FRAME_S = 1.0 / 60.0   # a player not heard counts each want() (one a frame) as this: game time, not wall time


class MusicPlayer:
    """One streamed track at a time. `want(track)` returns True when a new track should be announced.

    Leaving a track remembers where it was (its start offset plus get_pos, wrapped at LENGTH_S; the clock
    when there is no mixer). Coming straight back to it within RESUME_S plays on from there and returns
    False: no fresh notice. `clock` is injectable for tests; by default it is time.monotonic for a player
    that can be heard (`enabled`) and the frame count times SILENT_FRAME_S for one that cannot."""

    def __init__(self, on: bool = True, enabled: bool = True,
                 clock: Callable[[], float] | None = None) -> None:
        self.on = bool(on)
        self.enabled = bool(enabled)
        self.track: str | None = None        # what is playing (or would be, with music off)
        self._frames = 0                     # want() calls so far: the silent player's clock
        if clock is None:
            clock = time.monotonic if self.enabled else self._frame_time
        self._clock = clock
        self._start = 0.0                    # where in the track the current play began, seconds
        self._began: float | None = None     # clock time it began; None: nothing is playing
        self._left: tuple[str, float, float] | None = None    # the track just left: (track, position, clock)

    def _ready(self) -> bool:
        return self.enabled and pygame.mixer.get_init() is not None

    def _frame_time(self) -> float:
        return self._frames * SILENT_FRAME_S

    def position(self) -> float | None:
        """Seconds into the playing track, or None when nothing plays."""
        if self.track is None or self._began is None:
            return None
        ran = None
        if self._ready():
            try:
                ms = pygame.mixer.music.get_pos()       # counts from play(), not from its start offset
                ran = ms / 1000.0 if ms >= 0 else None
            except Exception:
                ran = None
        if ran is None:
            ran = max(0.0, self._clock() - self._began)
        length = LENGTH_S.get(self.track, 0.0)
        pos = self._start + ran
        return pos % length if length > 0.0 else pos

    def _resume_at(self, track: str, now: float) -> float | None:
        """Where to carry on with `track`, or None to start it fresh (and announce it)."""
        if self._left is None:
            return None
        left, pos, when = self._left
        if left != track or now - when >= RESUME_S:
            return None
        return 0.0 if pos >= LENGTH_S.get(track, float("inf")) - RESUME_END_S else pos

    def forget(self) -> None:
        """Drop the track just left: the next change of track starts from the top and is announced."""
        self._left = None

    def want(self, track: str) -> bool:
        self._frames += 1                    # the App asks once a frame
        if track == self.track:
            return False
        now = self._clock()
        resume = self._resume_at(track, now)
        pos = self.position()
        self._left = (self.track, pos, now) if pos is not None and self.track is not None else None
        self.track = track
        self._began = None
        if self.on:
            self._play(track, resume or 0.0)
        return self.on and resume is None

    def _play(self, track: str, start: float = 0.0) -> None:
        self._start, self._began = 0.0, self._clock()
        if not self._ready():
            self._start = start                       # no mixer: the clock stands in for get_pos
            return
        path = MUSIC_DIR / f"{track}.mp3"
        try:
            pygame.mixer.music.load(str(path))         # (fadeout can block in pygame: load stops the old one)
            pygame.mixer.music.set_volume(VOLUME)
            if start > 0.0:
                try:
                    pygame.mixer.music.play(loops=-1, start=start, fade_ms=FADE_IN_MS)
                    self._start = start
                    return
                except Exception:                    # no seeking in this file or codec: from the top
                    pass
            pygame.mixer.music.play(loops=-1, fade_ms=FADE_IN_MS)
        except Exception as exc:                     # a missing file or codec: stay silent
            self._began = None
            print(f"music: cannot play {path.name}: {exc}")

    def set_on(self, on: bool) -> None:
        """Music on or off (the lid's Music row and the M key)."""
        self.on = bool(on)
        self._began = None
        if self.on and self.track:
            self._play(self.track)                   # from the top, as before (it never raises)
        elif self._ready():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

    def stop(self) -> None:
        if self._ready():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
