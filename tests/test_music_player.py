"""The music player (game/music_player.py) with a stand-in pygame.mixer.music: nothing is heard.

Coming back to a track within RESUME_S carries on where it was left and is not announced again;
`forget()` (a new story run) drops that; a player nobody hears keeps game time, not wall time.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from game import music, music_player  # noqa: E402
from game.music_player import LENGTH_S, RESUME_END_S, RESUME_S, SILENT_FRAME_S, MusicPlayer  # noqa: E402

A, B = "Lanterns_in_the_Drift", "Drift_Toward_Stillness"


class FakeMusic:
    """Records every call; get_pos reports `pos_ms`, as pygame's counts from the last play()."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.pos_ms = 0
        self.seek_fails = False

    def load(self, path) -> None:
        self.calls.append(("load", Path(path).stem))

    def set_volume(self, v: float) -> None:
        self.calls.append(("volume", v))

    def play(self, loops: int = 0, start: float = 0.0, fade_ms: int = 0) -> None:
        if start and self.seek_fails:
            raise pygame.error("cannot seek")
        self.calls.append(("play", float(start)))
        self.pos_ms = 0

    def get_pos(self) -> int:
        return self.pos_ms

    def stop(self) -> None:
        self.calls.append(("stop",))

    def plays(self) -> list[float]:
        return [c[1] for c in self.calls if c[0] == "play"]


class Clock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def mixer(monkeypatch):
    fake = FakeMusic()
    monkeypatch.setattr(pygame.mixer, "music", fake)
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: (44100, -16, 2))
    return fake


def _run(player: MusicPlayer, mixer: FakeMusic, clock: Clock, seconds: float) -> None:
    clock.t += seconds
    mixer.pos_ms += int(seconds * 1000)


def test_coming_back_soon_carries_on_where_it_was_left_without_a_notice(mixer):
    clock = Clock()
    p = MusicPlayer(clock=clock)
    assert p.want(A) is True
    _run(p, mixer, clock, 30.0)
    assert p.want(B) is True                      # a new track: announced
    _run(p, mixer, clock, 10.0)
    assert p.want(A) is False                     # back within RESUME_S: no fresh notice
    assert mixer.plays() == [0.0, 0.0, pytest.approx(30.0)]
    _run(p, mixer, clock, 5.0)
    assert p.position() == pytest.approx(35.0)    # get_pos counts from play(): the offset is added
    assert p.want(B) is False                     # and B carries on too
    assert mixer.plays()[-1] == pytest.approx(10.0)


def test_after_resume_s_a_track_starts_again_and_is_announced(mixer):
    clock = Clock()
    p = MusicPlayer(clock=clock)
    p.want(A)
    _run(p, mixer, clock, 30.0)
    p.want(B)
    _run(p, mixer, clock, RESUME_S + 1.0)
    assert p.want(A) is True
    assert mixer.plays()[-1] == 0.0


def test_only_the_track_just_left_carries_on(mixer):
    # Frost Morning replayed: its track, then the ending's, then the menu's, then its own again: from the top.
    # The other stories keep their own track through the ending: forget() gives their replays a fresh start
    clock = Clock()
    p = MusicPlayer(clock=clock)
    p.want(A)
    _run(p, mixer, clock, 30.0)
    p.want(B)
    _run(p, mixer, clock, 10.0)
    assert p.want("A_Vessel_Left_Behind") is True
    _run(p, mixer, clock, 5.0)
    assert p.want(A) is True                      # met again after another track: a fresh start, announced
    assert mixer.plays()[-1] == 0.0


def test_forget_starts_the_track_just_left_from_the_top_with_its_notice(mixer):
    # Red Dust replayed soon after its ending: its track through the card, the menu's, then a new run
    red = music.STORY_TRACKS["red_dust"]
    clock = Clock()
    p = MusicPlayer(clock=clock)
    assert p.want(red) is True
    _run(p, mixer, clock, 90.0)                   # the run, its ending and its card
    assert p.want(A) is True                      # the menu
    _run(p, mixer, clock, 10.0)
    p.forget()                                    # a new run begins (game/music.py pick_track)
    assert p.want(red) is True                    # announced again...
    assert mixer.plays()[-1] == 0.0               # ...and from the top
    _run(p, mixer, clock, 20.0)
    assert p.want(A) is False                     # paused: the menu's track carries on (left 20 s ago)
    assert mixer.plays()[-1] == pytest.approx(10.0)
    _run(p, mixer, clock, 5.0)
    assert p.want(red) is False                   # picked up again without forget(): it carries on too
    assert mixer.plays()[-1] == pytest.approx(20.0)


def test_a_player_nobody_hears_keeps_game_time_not_wall_time(monkeypatch):
    # A scripted run (enabled False) shows the same notices after the same frames, however slowly they ran
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    wall = [5000.0]
    monkeypatch.setattr(music_player, "time", SimpleNamespace(monotonic=lambda: wall[0]))

    def crash_and_r(enabled: bool, pause: float) -> tuple[list[bool], float | None]:
        p = MusicPlayer(enabled=enabled)
        shown = [p.want(A) for _ in range(600)]          # ten seconds of the background
        shown += [p.want(B) for _ in range(300)]         # the failure card
        wall[0] += pause                                 # the machine stalls: no frame passes
        shown.append(p.want(A))                          # R: back to the background
        return shown, p.position()

    quick, slow = crash_and_r(False, 0.0), crash_and_r(False, RESUME_S + 1.0)
    assert quick == slow
    assert quick[0][-1] is False                         # carried on, unannounced
    assert quick[1] == pytest.approx(600 * SILENT_FRAME_S)
    heard = crash_and_r(True, RESUME_S + 1.0)            # a player that can be heard keeps the wall clock
    assert heard[0][-1] is True


def test_the_position_wraps_at_the_tracks_length(mixer):
    clock = Clock()
    p = MusicPlayer(clock=clock)
    p.want(A)
    _run(p, mixer, clock, LENGTH_S[A] + 12.0)     # it looped once
    p.want(B)
    assert p.want(A) is False
    assert mixer.plays()[-1] == pytest.approx(12.0, abs=0.01)


def test_left_near_its_end_it_starts_from_the_top_still_unannounced(mixer):
    clock = Clock()
    p = MusicPlayer(clock=clock)
    p.want(A)
    _run(p, mixer, clock, LENGTH_S[A] - RESUME_END_S / 2)
    p.want(B)
    assert p.want(A) is False
    assert mixer.plays()[-1] == 0.0


def test_a_file_that_cannot_seek_plays_from_the_top(mixer):
    clock = Clock()
    p = MusicPlayer(clock=clock)
    p.want(A)
    _run(p, mixer, clock, 40.0)
    p.want(B)
    mixer.seek_fails = True
    assert p.want(A) is False
    assert mixer.plays()[-1] == 0.0
    _run(p, mixer, clock, 3.0)
    assert p.position() == pytest.approx(3.0)      # and it knows it started from the top


def test_with_music_off_the_mixer_is_never_touched(mixer):
    clock = Clock()
    p = MusicPlayer(on=False, clock=clock)
    assert p.want(A) is False
    _run(p, mixer, clock, 20.0)
    assert p.want(B) is False
    assert p.want(A) is False
    assert mixer.calls == []
    assert p.track == A


def test_music_off_and_on_again_plays_from_the_top(mixer):
    clock = Clock()
    p = MusicPlayer(clock=clock)
    p.want(A)
    _run(p, mixer, clock, 50.0)
    p.set_on(False)
    assert mixer.calls[-1] == ("stop",)
    assert p.position() is None                   # nothing plays: nothing to remember
    p.set_on(True)
    assert mixer.calls[-1] == ("play", 0.0) and mixer.calls[-3] == ("load", A)


def test_without_a_mixer_the_clock_stands_in(monkeypatch):
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    clock = Clock()
    p = MusicPlayer(enabled=False, clock=clock)
    assert p.want(A) is True
    clock.t += 40.0
    assert p.position() == pytest.approx(40.0)
    assert p.want(B) is True
    clock.t += 5.0
    assert p.want(A) is False                     # a scripted run sees the same notices as a real one
    clock.t += 2.0
    assert p.position() == pytest.approx(42.0)


def test_every_track_has_a_length():
    files = {f.stem for f in music.MUSIC_DIR.glob("*.mp3")}
    assert files and set(LENGTH_S) == files
    assert set(LENGTH_S) == set(music.TITLES)
    assert all(150.0 < s < 240.0 for s in LENGTH_S.values())


def test_music_reexports_the_player():
    assert music.MusicPlayer is music_player.MusicPlayer
    assert music.MUSIC_DIR == music_player.MUSIC_DIR
