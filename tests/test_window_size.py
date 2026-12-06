"""The window fits the player's screen (game/window_size.py, App._fit_to_screen, main.py's --size). No window."""
from __future__ import annotations

import pytest

import game.app as app_mod
import main
from game import config
from game.window_size import choose_window_size, fits

SIZES = config.WINDOW_SIZES
MARGIN = config.WINDOW_FIT_MARGIN


@pytest.mark.parametrize("desktop, expected", [
    ((1800, 1169), (1600, 900)),     # this Mac (points)
    ((1512, 982), (1280, 720)),      # a 14-inch MacBook Pro
    ((1470, 956), (1280, 720)),      # a 15-inch MacBook Air
    ((1440, 900), (1280, 720)),      # a 13-inch MacBook Air
    ((1536, 864), (1280, 720)),      # a 1920x1080 laptop at 125 %
    ((1366, 768), (1024, 576)),      # a small laptop
    ((800, 600), (1024, 576)),       # nothing fits: the smallest tested size
    ((2560, 1440), (1600, 900)),     # a big screen still gets 1600x900
])
def test_the_largest_tested_size_that_fits(desktop, expected):
    assert choose_window_size(desktop, SIZES, MARGIN, preferred=config.WINDOW_SIZE) == expected


def test_every_listed_size_is_one_the_interface_is_checked_at():
    assert config.WINDOW_SIZE in SIZES
    assert set(SIZES) <= {(1600, 900), (1280, 720), (1024, 576), (1920, 1080)}


def test_a_preferred_size_that_fits_is_kept_and_the_margin_counts():
    assert choose_window_size((1700, 1100), SIZES, MARGIN, preferred=(1500, 800)) == (1500, 800)
    assert fits((1600, 900), (1640, 1010), MARGIN) and not fits((1600, 900), (1639, 1010), MARGIN)
    assert choose_window_size((1000, 700), [], MARGIN, preferred=(1600, 900)) == (1600, 900)


def test_main_fits_the_window_only_for_a_plain_start(monkeypatch):
    seen = []
    monkeypatch.setattr(app_mod, "run", lambda options: seen.append(options) or 0)
    assert main.main([]) == 0
    assert seen[-1].fit_window and seen[-1].size == config.WINDOW_SIZE
    assert main.main(["--size", "1024x576"]) == 0
    assert not seen[-1].fit_window and seen[-1].size == (1024, 576)
    assert main.main(["--frames", "5", "--hidden"]) == 0
    assert not seen[-1].fit_window and seen[-1].size == config.WINDOW_SIZE


def test_the_app_reads_the_screen_and_keeps_the_size_when_it_cannot(monkeypatch):
    monkeypatch.setattr(app_mod.pygame.display, "get_desktop_sizes", lambda: [(1440, 900), (2560, 1440)])
    assert app_mod.App._fit_to_screen((1600, 900)) == (1280, 720)          # the main screen decides

    def broken():
        raise app_mod.pygame.error("no video")
    monkeypatch.setattr(app_mod.pygame.display, "get_desktop_sizes", broken)
    assert app_mod.App._fit_to_screen((1600, 900)) == (1600, 900)
    monkeypatch.setattr(app_mod.pygame.display, "get_desktop_sizes", lambda: [])
    assert app_mod.App._fit_to_screen((1600, 900)) == (1600, 900)


def test_a_scripted_app_never_changes_size(monkeypatch):
    seen = {}

    def fake_create_window(size, title, **kwargs):
        seen["size"] = size
        raise app_mod.pygame.error("no window here")             # what a failed window raises: NoOpenGL

    monkeypatch.setattr(app_mod.pygame, "init", lambda: (0, 0))
    monkeypatch.setattr(app_mod.pygame.display, "get_desktop_sizes", lambda: [(800, 600)])
    monkeypatch.setattr(app_mod, "create_window", fake_create_window)
    with pytest.raises(app_mod.NoOpenGL):
        app_mod.App(app_mod.AppOptions(hidden=True, frames=1, audio=False, fit_window=True))
    assert seen["size"] == config.WINDOW_SIZE
    with pytest.raises(app_mod.NoOpenGL):
        app_mod.App(app_mod.AppOptions(audio=False, fit_window=True))         # someone playing: it fits
    assert seen["size"] == (1024, 576)
