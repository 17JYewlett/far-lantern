"""The Mars base: what stands where the launch pad would on Red Dust's home world.

Drawn once with game.art's painting tools (Canvas, plate, ball, tube) into a
SpriteSet CELLS wide, origin at the bottom centre, so it is placed like the
pad: the lander stands on the landing plate in the middle. Left: the habitat
dome with lit windows, a small store dome and an airlock tube to the plate.
Right: a greenhouse, a solar panel and a mast with a dish and a warm lamp
(the base's one strong glow). Colours are rocket-art roles from the theme.

Every feature is painted through a ``Canvas.window`` that bounds it (the tubes
window themselves), so each costs time for its own few pixels rather than the
whole 16 x 6 cell canvas: the first bake used to take most of a second, the
hitch when Red Dust starts and when Warm Ground's camp first comes into view.
The windows only bound what is painted; the layers are the same as painting
over the whole canvas (tests/test_scenes_mars_base.py keeps that drawing to check).
"""
from __future__ import annotations

import numpy as np

from game import config, theme
from game.art.brush import ball, plate, tube
from game.art.canvas import Canvas, sd_box, sd_polygon
from game.art.palette import mix, role
from game.art.spriteset import Layers, SpriteSet

_cache: dict[tuple, Layers] = {}


CELLS = (16, 6)                 # width, height of the base sprite, in cells (the pad's is art.PAD_SIZE_CELLS)


def base_layers(ppm: int = config.SPRITE_PPM) -> Layers:
    """Cached float layers of the base (read-only)."""
    key = (int(ppm), theme.ACTIVE)
    if key not in _cache:
        c = Canvas(CELLS[0], CELLS[1], int(ppm))
        _draw(c)
        _cache[key] = c.finish()
    return _cache[key]


def render_base(ppm: int = config.SPRITE_PPM) -> SpriteSet:
    """Sprites for the Mars base, CELLS in size, origin at the bottom centre."""
    return base_layers(ppm).to_sprites()


def _draw(c: Canvas) -> None:
    metal, dark, cream = role("metal"), role("metal_dark"), role("hull")
    coral, teal, glow = role("trim"), role("trim_alt"), role("window_glow")
    footing = mix(dark, metal, 0.45)
    cx = CELLS[0] * 0.5

    # the store dome and the habitat: cream domes on dark footings, a teal band, lit round windows
    hab = c.window(0.0, 0.0, 5.0, 2.4)
    for x, r, ry in ((0.9, 0.62, 0.56), (3.0, 1.75, 1.55)):
        plate(hab, sd_box(hab, x - r - 0.05, 0.0, x + r + 0.05, 0.16, 0.03), footing, bevel=0.03)
        m = ball(hab, x, 0.1, r, cream, ry=ry)
        hab.tint(m * hab.span_y(0.1 + ry * 0.42, 0.1 + ry * 0.55), teal)
        hab.occlude(m * np.exp(-((hab.Y - 0.1) / 0.12) ** 2), 0.35)
    for wx in (2.45, 3.55):
        ball(hab, wx, 0.55, 0.16, mix(dark, glow, 0.5), emissive=glow * 0.9, ao=0.0)
    tube(c, (1.45, 0.24), (1.35, 0.24), 0.12, mix(cream, metal, 0.35))

    # the airlock tube from the habitat to the landing plate
    tube(c, (4.6, 0.28), (cx - 1.7, 0.28), 0.15, mix(cream, metal, 0.35))
    lock = c.window(cx - 2.0, 0.0, cx - 1.4, 0.6)
    ball(lock, cx - 1.7, 0.28, 0.19, mix(dark, metal, 0.5), ry=0.22)

    # the landing plate the lander stands on, with coral corner marks
    pad = c.window(cx - 1.7, 0.0, cx + 1.7, 0.2)
    m = plate(pad, sd_box(pad, cx - 1.6, 0.0, cx + 1.6, 0.07, 0.02), mix(dark, metal, 0.55), bevel=0.02,
              height=0.006)
    for side in (-1.0, 1.0):
        x0 = cx + side * 1.6
        pad.tint(m * pad.span_x(min(x0, x0 - side * 0.35), max(x0, x0 - side * 0.35)), coral)

    # the greenhouse: a low glass box with a warm glow inside
    gx0, gx1 = cx + 2.2, cx + 3.9
    house = c.window(gx0 - 0.2, 0.0, gx1 + 0.2, 1.0)
    plate(house, sd_box(house, gx0 - 0.05, 0.0, gx1 + 0.05, 0.12, 0.02), footing, bevel=0.03)
    plate(house, sd_box(house, gx0, 0.12, gx1, 0.85, 0.12), mix(teal, cream, 0.55), bevel=0.05, height=0.01,
          tilt=(0.0, 0.1))
    gm = house.cov(sd_box(house, gx0 + 0.12, 0.24, gx1 - 0.12, 0.72, 0.06))
    house.glow(gm * 0.35, glow)
    for x in (gx0 + 0.55, gx0 + 1.15):
        tube(c, (x, 0.14), (x, 0.84), 0.025, mix(dark, metal, 0.5), ao=0.1)

    # a solar panel on a short leg, leaning to the sky
    px0, px1 = cx + 4.3, cx + 5.9
    tube(c, ((px0 + px1) / 2, 0.0), ((px0 + px1) / 2, 0.62), 0.045, mix(dark, metal, 0.5))
    sun = c.window(px0 - 0.2, 0.3, px1 + 0.2, 1.2)
    panel = sd_polygon(sun, [(px0, 0.52), (px1, 0.8), (px1, 1.02), (px0, 0.74)], 0.01)
    pm = plate(sun, panel, mix(dark, role("roundel"), 0.35), bevel=0.02, height=0.006, tilt=(0.0, 0.3))
    t = (sun.X - px0) / 0.27
    sun.occlude(pm * sun.cov((np.abs(t - np.floor(t) - 0.5) - 0.45) * 0.27), 0.5)

    # the mast: a lattice post, a dish and the lamp
    mast = CELLS[0] - 0.9
    tube(c, (mast, 0.0), (mast, 3.3), 0.055, mix(dark, metal, 0.55))
    for y in (0.6, 1.3, 2.0, 2.7):
        tube(c, (mast - 0.2, y - 0.28), (mast + 0.2, y + 0.28), 0.025, mix(metal, cream, 0.2), ao=0.3)
    dish = c.window(mast - 0.94, 2.3, mast + 0.26, 2.9)
    ball(dish, mast - 0.34, 2.6, 0.42, mix(cream, metal, 0.25), ry=0.15)
    tube(c, (mast - 0.34, 2.6), (mast, 2.6), 0.03, mix(dark, metal, 0.5))
    lamp = c.window(mast - 0.3, 3.1, mast + 0.3, 3.75)
    ball(lamp, mast, 3.42, 0.1, mix(dark, glow, 0.5), emissive=glow, ao=0.0)


def clear_cache() -> None:
    _cache.clear()
