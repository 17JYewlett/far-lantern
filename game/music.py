"""Music: the five tracks in assets/music, which one plays where, and the now-playing notice.

The plan (the person's, 2026-11-29):
    menu, workshop, free flight        Lanterns in the Drift
    Round Before Tea (the tutorial)    Coming Home Through Sunlight
    Frost Morning                      A Vessel Left Behind
    Red Dust                           Crossing the Far Frontier
    a failed flight (crash, adrift),   Drift Toward Stillness
    and Frost Morning's endings and
    its dedication (the credits)

`MusicPlayer` streams one track at a time with pygame.mixer.music (the synthesised
sound bank keeps its own channels). Every call is safe without a mixer: a scripted
or silent run simply plays nothing. The App asks `pick_track(app)` every frame and
tells the player; a change of track raises the notice (game/ui/now_playing.py).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pygame

ROOT = Path(__file__).resolve().parent.parent
MUSIC_DIR = ROOT / "assets" / "music"
ART_DIR = MUSIC_DIR / "art"

BACKGROUND = "Lanterns_in_the_Drift"
FAILURE = "Drift_Toward_Stillness"
STORY_TRACKS = {
    "round_before_tea": "Coming_Home_Through_Sunlight",
    "frost_morning": "A_Vessel_Left_Behind",
    "red_dust": "Crossing_the_Far_Frontier",
}
TITLES = {
    "Lanterns_in_the_Drift": "Lanterns in the Drift",
    "Coming_Home_Through_Sunlight": "Coming Home Through Sunlight",
    "A_Vessel_Left_Behind": "A Vessel Left Behind",
    "Crossing_the_Far_Frontier": "Crossing the Far Frontier",
    "Drift_Toward_Stillness": "Drift Toward Stillness",
}
ALBUM = "Far Lantern"

# tuning
VOLUME = 0.55                 # music under the synthesised sound effects
FADE_IN_MS = 1200
FAILED_KINDS = ("crash", "adrift")


def title_of(track: str) -> str:
    return TITLES.get(track, track.replace("_", " "))


def _story_id(app: Any) -> str | None:
    scene = getattr(app, "scene", None)
    story = getattr(scene, "story", None)
    sid = getattr(story, "id", None)
    if sid:
        return sid
    flow = getattr(getattr(app, "session", None), "story", None)
    return getattr(getattr(flow, "story", None), "id", None)


def _knot(scene: Any) -> str:
    runner = getattr(getattr(scene, "player", None), "runner", None)
    try:
        return str(getattr(runner, "knot", "") or "")
    except Exception:
        return ""


def _failed(scene: Any) -> bool:
    report = getattr(scene, "report", None)        # the flight report (game/scenes/flight_report.py)
    if report is None or getattr(report, "phase", "idle") == "idle":
        return False
    card = getattr(report, "report", None) or {}
    return card.get("kind") in FAILED_KINDS


def pick_track(app: Any) -> str:
    """The track the game should be playing now."""
    scene = getattr(app, "scene", None)
    name = getattr(app, "scene_name", "")
    if _failed(scene):
        return FAILURE
    if name in ("story", "story_flight"):
        sid = _story_id(app)
        if sid == "frost_morning" and name == "story":
            knot = _knot(scene)
            if knot.startswith("ending") or knot == "credits":
                return FAILURE                     # the endings and the dedication: Drift Toward Stillness
        return STORY_TRACKS.get(sid or "", BACKGROUND)
    return BACKGROUND


class MusicPlayer:
    """One streamed track at a time. `want(track)` returns True when the track changed."""

    def __init__(self, on: bool = True, enabled: bool = True) -> None:
        self.on = bool(on)
        self.enabled = bool(enabled)
        self.track: str | None = None        # what is playing (or would be, with music off)

    def _ready(self) -> bool:
        return self.enabled and pygame.mixer.get_init() is not None

    def want(self, track: str) -> bool:
        if track == self.track:
            return False
        self.track = track
        if self.on:
            self._play(track)
        return self.on

    def _play(self, track: str) -> None:
        if not self._ready():
            return
        path = MUSIC_DIR / f"{track}.mp3"
        try:
            pygame.mixer.music.load(str(path))         # (fadeout can block in pygame: load stops the old one)
            pygame.mixer.music.set_volume(VOLUME)
            pygame.mixer.music.play(loops=-1, fade_ms=FADE_IN_MS)
        except Exception as exc:                     # a missing file or codec: stay silent
            print(f"music: cannot play {path.name}: {exc}")

    def set_on(self, on: bool) -> None:
        """Music on or off (the lid's Music row and the M key)."""
        self.on = bool(on)
        if not self._ready():
            return
        try:
            if self.on and self.track:
                self._play(self.track)
            else:
                pygame.mixer.music.stop()
        except Exception:
            pass

    def stop(self) -> None:
        if self._ready():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
