"""Headless pixel and layout checks for the labeled seal diagrams (game/ui/evidence.py)."""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game.ui import dialogue, evidence, kit  # noqa: E402

SIZES = [(1600, 900), (1280, 720), (1024, 576), (1920, 1080)]


@pytest.fixture(scope="module", autouse=True)
def _fonts():
    pygame.font.init()


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("demo,held", [
    ("seal_squeeze", []),
    ("seal_cup", ["stiff_seal", "chart_damaged", "chart_all"]),
    ("seal_stiff", ["stiff_seal"]),
])
def test_seal_diagrams_draw_heading_and_captions_inside_the_sheet_on_one_grid(size, demo, held):
    kit.set_window(size)
    k = kit.k_for(size)
    lw, lh = kit.logical_size(size, k)
    r = evidence.board_rect(lw, lh, 59, lh - dialogue.STRIP_H - 6, len(held), "demo")
    assert r.right <= lw and r.bottom <= lh - dialogue.STRIP_H

    surf = pygame.Surface(size, pygame.SRCALPHA)
    pen = kit.Pen(surf, k)
    shown = "stiff_seal" if "stiff_seal" in held else None
    evidence.draw_board(pen, r, ("stiff_seal", "chart_damaged", "chart_all"), held, shown, demo, 9.0)

    alpha = pygame.surfarray.array_alpha(surf)
    assert set(np.unique(alpha)) <= {0, 255}

    # Nothing leaks outside the board sheet
    sr = kit.rect_to_screen(r, k)
    outside = alpha.copy()
    outside[sr.x:sr.right, sr.y:sr.bottom] = 0
    assert not outside.any()

    # Every K x K block is uniform
    rgba = np.dstack([pygame.surfarray.array3d(surf), alpha])
    blocks = rgba[:lw * k, :lh * k].reshape(lw, k, lh, k, 4)
    assert bool((blocks == blocks[:, :1, :, :1, :]).all())

    # Both the standalone heading (top of sheet when held=[]) and bottom caption band contain ink pixels
    rgb = pygame.surfarray.array3d(surf)
    ink = np.array(kit.role("ink"))
    soft = np.array(kit.role("ink_soft"))
    if not held:
        head_band = rgb[sr.x + 14 * k:sr.right - 14 * k, sr.y + 6 * k:sr.y + 20 * k]
        assert int((head_band == ink).all(-1).sum()) > 20 * k * k
    cap_band = rgb[sr.x + 8 * k:sr.right - 8 * k, sr.bottom - (evidence.CLEAR + evidence.DEMO_CAP_H) * k:sr.bottom - evidence.CLEAR * k]
    assert int((cap_band == soft).all(-1).sum()) > 15 * k * k
