"""The Mars base bake: each feature painted through its own window gives the same layers as painting over the
whole canvas, and the faster box filter (canvas._down) is the same filter.

`_full_canvas_draw` below is game/scenes/mars_base.py's drawing as it was before the windows (2026-12-03), kept
here as the reference: a window drawn too tight would clip a feature, and these tests would see it.
"""
from __future__ import annotations

import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np
import pytest

from game import config
from game.art import canvas as canvas_mod
from game.art.brush import ball, plate, tube
from game.art.canvas import Canvas, sd_box, sd_polygon
from game.art.palette import mix, role
from game.scenes import mars_base

CELLS = mars_base.CELLS


def _full_canvas_draw(c: Canvas) -> None:
    """The base as it was drawn before the windows: every feature but the habitat over the whole canvas."""
    metal, dark, cream = role("metal"), role("metal_dark"), role("hull")
    coral, teal, glow = role("trim"), role("trim_alt"), role("window_glow")
    footing = mix(dark, metal, 0.45)
    cx = CELLS[0] * 0.5
    hab = c.window(0.0, 0.0, 5.0, 2.4)
    for x, r, ry in ((0.9, 0.62, 0.56), (3.0, 1.75, 1.55)):
        plate(hab, sd_box(hab, x - r - 0.05, 0.0, x + r + 0.05, 0.16, 0.03), footing, bevel=0.03)
        m = ball(hab, x, 0.1, r, cream, ry=ry)
        hab.tint(m * hab.span_y(0.1 + ry * 0.42, 0.1 + ry * 0.55), teal)
        hab.occlude(m * np.exp(-((hab.Y - 0.1) / 0.12) ** 2), 0.35)
    for wx in (2.45, 3.55):
        ball(hab, wx, 0.55, 0.16, mix(dark, glow, 0.5), emissive=glow * 0.9, ao=0.0)
    tube(c, (1.45, 0.24), (1.35, 0.24), 0.12, mix(cream, metal, 0.35))
    tube(c, (4.6, 0.28), (cx - 1.7, 0.28), 0.15, mix(cream, metal, 0.35))
    ball(c, cx - 1.7, 0.28, 0.19, mix(dark, metal, 0.5), ry=0.22)
    m = plate(c, sd_box(c, cx - 1.6, 0.0, cx + 1.6, 0.07, 0.02), mix(dark, metal, 0.55), bevel=0.02,
              height=0.006)
    for side in (-1.0, 1.0):
        x0 = cx + side * 1.6
        c.tint(m * c.span_x(min(x0, x0 - side * 0.35), max(x0, x0 - side * 0.35)), coral)
    gx0, gx1 = cx + 2.2, cx + 3.9
    plate(c, sd_box(c, gx0 - 0.05, 0.0, gx1 + 0.05, 0.12, 0.02), footing, bevel=0.03)
    plate(c, sd_box(c, gx0, 0.12, gx1, 0.85, 0.12), mix(teal, cream, 0.55), bevel=0.05, height=0.01,
          tilt=(0.0, 0.1))
    gm = c.cov(sd_box(c, gx0 + 0.12, 0.24, gx1 - 0.12, 0.72, 0.06))
    c.glow(gm * 0.35, glow)
    for x in (gx0 + 0.55, gx0 + 1.15):
        tube(c, (x, 0.14), (x, 0.84), 0.025, mix(dark, metal, 0.5), ao=0.1)
    px0, px1 = cx + 4.3, cx + 5.9
    tube(c, ((px0 + px1) / 2, 0.0), ((px0 + px1) / 2, 0.62), 0.045, mix(dark, metal, 0.5))
    panel = sd_polygon(c, [(px0, 0.52), (px1, 0.8), (px1, 1.02), (px0, 0.74)], 0.01)
    pm = plate(c, panel, mix(dark, role("roundel"), 0.35), bevel=0.02, height=0.006, tilt=(0.0, 0.3))
    t = (c.X - px0) / 0.27
    c.occlude(pm * c.cov((np.abs(t - np.floor(t) - 0.5) - 0.45) * 0.27), 0.5)
    mast = CELLS[0] - 0.9
    tube(c, (mast, 0.0), (mast, 3.3), 0.055, mix(dark, metal, 0.55))
    for y in (0.6, 1.3, 2.0, 2.7):
        tube(c, (mast - 0.2, y - 0.28), (mast + 0.2, y + 0.28), 0.025, mix(metal, cream, 0.2), ao=0.3)
    ball(c, mast - 0.34, 2.6, 0.42, mix(cream, metal, 0.25), ry=0.15)
    tube(c, (mast - 0.34, 2.6), (mast, 2.6), 0.03, mix(dark, metal, 0.5))
    ball(c, mast, 3.42, 0.1, mix(dark, glow, 0.5), emissive=glow, ao=0.0)


def _bake(draw, ppm: int = config.SPRITE_PPM):
    c = Canvas(CELLS[0], CELLS[1], ppm)
    started = time.perf_counter()
    draw(c)
    layers = c.finish()
    return layers, time.perf_counter() - started


def _mean_down(a: np.ndarray, ss: int) -> np.ndarray:
    """canvas._down as it was: reshape and mean."""
    if ss == 1:
        return a.astype(np.float32)
    rows, cols = a.shape[0] // ss, a.shape[1] // ss
    return a.reshape(rows, ss, cols, ss, *a.shape[2:]).mean(axis=(1, 3), dtype=np.float32)


@pytest.mark.parametrize("ppm", [config.SPRITE_PPM, 12])
def test_windowed_base_matches_the_full_canvas_drawing(ppm):
    old, _ = _bake(_full_canvas_draw, ppm)
    new, _ = _bake(mars_base._draw, ppm)
    for name in ("rgb", "alpha", "normal", "emissive"):
        a, b = getattr(old, name), getattr(new, name)
        assert a.shape == b.shape, name
        assert np.allclose(a, b, atol=1e-5), (name, float(np.max(np.abs(a - b))))


def test_windowed_base_bakes_much_faster():
    """Each feature costs its own few pixels, not the whole canvas: at least twice as fast (it was about 4x
    on an M3 Pro: 620 ms to 140 ms with the faster _down). The best of two, so another process's load
    does not decide it."""
    old = min(_bake(_full_canvas_draw)[1] for _ in range(2))
    new = min(_bake(mars_base._draw)[1] for _ in range(2))
    assert new * 2.0 < old, (new, old)


def test_base_layers_are_cached_and_cleared():
    mars_base.clear_cache()
    first = mars_base.base_layers()
    assert mars_base.base_layers() is first
    mars_base.clear_cache()
    assert mars_base.base_layers() is not first


@pytest.mark.parametrize("ss", [1, 2, 3, 4])
@pytest.mark.parametrize("channels", [None, 3])
def test_down_is_the_same_box_filter_as_the_mean(ss, channels):
    rng = np.random.default_rng(ss * 10 + (channels or 0))
    shape = (6 * ss, 10 * ss) + (() if channels is None else (channels,))
    a = rng.random(shape, dtype=np.float32)
    got = canvas_mod._down(a, ss)
    want = _mean_down(a, ss)
    assert got.dtype == np.float32 and got.shape == want.shape
    assert np.allclose(got, want, atol=1e-6)


def test_down_takes_float64_and_returns_float32():
    a = np.arange(36, dtype=np.float64).reshape(6, 6)
    got = canvas_mod._down(a, 3)
    assert got.dtype == np.float32
    assert np.allclose(got, [[7.0, 10.0], [25.0, 28.0]])
