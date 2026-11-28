"""Controller button pictures (game/ui/glyphs.py, Stage 7.5b): every picture bakes at K 2 and 3, at both cap
heights (kit.KEY_H and the HUD's HUD_KEY_H), plain and filled, on the pixel grid, in its two colours only."""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # never a window from a test
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game.input import defaults  # noqa: E402
from game.ui import glyphs, hud_parts, kit, style  # noqa: E402

HEIGHTS = (kit.KEY_H, style.HUD_KEY_H)


@pytest.fixture(scope="module", autouse=True)
def _fonts():
    pygame.font.init()
    yield


def _labels() -> list[str]:
    out = [f"pad:{s}:{inp}" for s in glyphs.STYLES for inp in defaults.PAD_INPUTS]
    out += ["pad:south", "pad:xbox:r2  pad:xbox:l2", "pad:playstation:dpad_up  pad:playstation:dpad_down"]
    return out


def _check(surf: pygame.Surface, k: int, height: int, allowed: set[tuple[int, int, int]]) -> None:
    w, h = surf.get_size()
    assert h == height * k and w % k == 0 and w >= height * k // 2
    rgb = pygame.surfarray.array3d(surf)
    alpha = pygame.surfarray.array_alpha(surf)
    assert set(np.unique(alpha)) <= {0, 255}                               # every pixel on or off
    blocks = alpha.reshape(w // k, k, h // k, k)
    assert (blocks == blocks[:, :1, :, :1]).all()                          # one K x K block, one value
    rgb_blocks = rgb.reshape(w // k, k, h // k, k, 3)
    assert (rgb_blocks == rgb_blocks[:, :1, :, :1]).all()
    shown = {tuple(int(c) for c in px) for px in rgb[alpha == 255]}
    assert shown and shown <= allowed


@pytest.mark.parametrize("k", [2, 3])
@pytest.mark.parametrize("height", HEIGHTS)
@pytest.mark.parametrize("filled", [False, True])
def test_every_picture_bakes_on_the_grid_in_its_colours(k, height, filled):
    ink, paper = kit.role("ink"), kit.role("paper")
    for label in _labels():
        if filled:
            surf = glyphs.glyph(label, k, height, paper, ink)
            _check(surf, k, height, {ink, paper})
        else:
            surf = glyphs.glyph(label, k, height, ink)
            _check(surf, k, height, {ink})
        assert surf.get_width() == glyphs.width(label, height) * k


def test_the_key_caps_draw_a_picture_for_a_pad_label():
    k = 2
    assert kit.keycap("pad:playstation:south", k).get_size() == (kit.KEY_H * k, kit.KEY_H * k)   # round
    assert hud_parts.small_key("pad:xbox:north", k).get_height() == style.HUD_KEY_H * k
    plain = kit.keycap("pad:xbox:r2", k)
    filled = kit.keycap("pad:xbox:r2", k, kit.role("paper"), kit.role("ink"))
    assert plain.get_size() == filled.get_size()
    # the two styles differ, and a picture is not the keyboard's key of the same letter
    a = pygame.image.tobytes(kit.keycap("pad:xbox:south", 1), "RGBA")
    assert a != pygame.image.tobytes(kit.keycap("pad:playstation:south", 1), "RGBA")
    assert a != pygame.image.tobytes(kit.keycap("A", 1), "RGBA")
    assert glyphs.parse("pad:r2") == ("xbox", "r2") and glyphs.parse("pad:playstation:l1") == ("playstation", "l1")
