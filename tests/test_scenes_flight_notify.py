"""The App's notes in a flight (FlightScene.notify): the Esc note, 'Screenshot saved', a pad's '... is ready'.
Each answers something the player just did, so it comes up at once rather than waiting its turn behind a toast
being read (game/ui/hud_toasts.py)."""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
import pytest

from game.content import strings
from game.scenes.flight import FlightScene
from game.ui import Hud, kit, style


@pytest.fixture(autouse=True)
def _fonts():
    pygame.font.init()
    kit.set_window((1280, 720))


def test_an_app_note_comes_up_at_once():
    hud = Hud((1280, 720))
    hud.toast("Liftoff! Lean over a little.", "info", 5.0)
    for _ in range(30):
        hud.update(1 / 60)                                  # up, and being read
    hud.toast("A plain note.", "info", 3.0)                 # a plain note waits its turn behind it
    up = hud._toasts[0]
    assert len(hud._toasts) == 2 and up.seconds > up.age + style.TOAST_OUT + 1.0    # (read first: it stays a while)
    FlightScene.notify(SimpleNamespace(hud=hud, app=None), strings.MENU_ESC_AGAIN)
    first = hud._toasts[1]                                  # first in the queue, ahead of the plain note ...
    said = " ".join(first.lines)
    assert first.now and "again for the menu" in said and "{" not in said     # (key words filled)
    assert up.seconds == pytest.approx(up.age + style.TOAST_OUT)               # ... and the one up peels off now
