"""The launch pad: a low deck, a small coral gantry with a hanging lamp, and a fuel sphere.

Layout, in cells (the sprite is style.PAD_SIZE_CELLS, 8 wide by 6 tall):

    * origin = bottom centre of the image = the ground point under the rocket (x = 4, y = 0)
    * two platforms style.PAD_DECK_CELLS tall flank a flame trench; the trench floor is a blast
      plate only style.PAD_PLATE_CELLS tall, so a rocket whose tail is at y = 0 stands ON it
    * the gantry stands on the LEFT platform (x 0.6..1.6); its arm reaches to x = 2.96, just
      short of a two-cell hull centred on x = 4
    * a lantern hangs from a hook at the top of the gantry and is the only strong emissive;
      a small windsock flies from the other corner
    * a small fuel sphere and a bollard light sit on the right (x > 5.6)
"""
from __future__ import annotations

import numpy as np

from game import config, theme

from . import style
from .brush import ball, plate, tube
from .canvas import Canvas, sd_box, sd_polygon
from .palette import mix, role
from .spriteset import Layers, SpriteSet

_cache: dict[tuple, Layers] = {}


def pad_layers(ppm: int = config.SPRITE_PPM) -> Layers:
    """Cached float layers of the pad. Treat as read-only."""
    from . import pixel
    pixel_pad = bool(getattr(config, "PIXEL_ART_PARTS", False)) and "pad" in pixel.PIXEL_PAD
    key = (int(ppm), theme.ACTIVE, pixel_pad)
    if key not in _cache:
        w, h = style.PAD_SIZE_CELLS
        if pixel_pad:              # hand-drawn pixel art (game/art/pixel_pad.py), inked
            _cache[key] = pixel.sprite_layers("pad", w * style.ART_PX, h * style.ART_PX, style.ART_PX, int(ppm),
                                              size=(w * int(ppm), h * int(ppm)))
            return _cache[key]
        canvas = Canvas(w, h, int(ppm))
        draw_pad(canvas)
        _cache[key] = canvas.finish()
    return _cache[key]


def render_pad(ppm: int = config.SPRITE_PPM) -> SpriteSet:
    """Sprites for the launch pad: 8*ppm by 6*ppm pixels, origin at the bottom centre.

    Draw it with its bottom-centre on the pad's ground point, behind the rocket.
    The lamp (and a small bollard light) glow in the emissive map.
    """
    return pad_layers(ppm).to_sprites()


def clear_cache() -> None:
    """Forget the baked pad."""
    _cache.clear()


def draw_pad(c: Canvas) -> None:
    """Paint the whole pad onto an 8 x 6 cell canvas."""
    _gantry(c.window(0.0, 0.0, 3.2, 6.0))
    _fuel_sphere(c.window(5.0, 0.0, 8.0, 2.4))
    _deck(c.window(0.0, 0.0, 8.0, 0.8))


def _deck(c: Canvas) -> None:
    """Two low platforms with a flame trench between them; the rocket stands on the blast plate in the trench."""
    metal, dark, cream, coral = role("metal"), role("metal_dark"), role("hull"), role("trim")
    top, plate_h, half = style.PAD_DECK_CELLS, style.PAD_PLATE_CELLS, style.PAD_TRENCH_HALF_CELLS
    cx = style.PAD_SIZE_CELLS[0] * 0.5

    # blast plate at ground level, scorched in the middle
    m = plate(c, sd_box(c, cx - half - 0.2, 0.0, cx + half + 0.2, plate_h, 0.02), mix(dark, metal, 0.45),
              bevel=0.03, height=0.008, tilt=(0.0, 0.2))
    c.occlude(m * np.exp(-((c.X - cx) / 0.75) ** 2), 0.45)

    for side in (-1.0, 1.0):
        inner, ramp, outer_top, outer = cx + side * half, cx + side * (half + 0.34), cx + side * 3.52, cx + side * 3.70
        slab = sd_polygon(c, [(outer, 0.0), (inner, 0.0), (ramp, top), (outer_top, top)], 0.012)
        m = plate(c, slab, mix(dark, metal, 0.55), bevel=0.05, height=0.012, tilt=(0.0, 0.12))
        # lighter walking surface along the top edge
        c.tint(m * c.span_y(top - 0.07, top + 0.1), mix(metal, cream, 0.38))
        # slanted dashes on the front face: cream along the platform, coral where it drops into the trench
        face = m * c.span_y(0.05, top - 0.11)
        period = 0.46
        t = (c.X - c.Y * 0.9 * side) / period
        dash = c.cov((np.abs(t - np.floor(t) - 0.5) - 0.25) * period * 0.74)
        near_trench = np.abs(c.X - cx) < half + 0.95
        c.tint(face * dash * ~near_trench, mix(cream, metal, 0.25))
        c.tint(face * dash * near_trench, coral)


def _gantry(c: Canvas) -> None:
    metal, dark, cream, coral = role("metal"), role("metal_dark"), role("hull"), role("trim")
    base, top = style.PAD_DECK_CELLS, 4.95
    xl, xr = 0.78, 1.46
    brace = mix(metal, cream, 0.2)

    # lattice behind the posts: a zigzag and rungs
    n = 6
    step = (top - base) / n
    for i in range(n):
        y0, y1 = base + i * step, base + (i + 1) * step
        a, b = ((xl, y0), (xr, y1)) if i % 2 == 0 else ((xr, y0), (xl, y1))
        tube(c, a, b, 0.036, brace, ao=0.3)
        tube(c, (xl, y1), (xr, y1), 0.032, mix(brace, dark, 0.25), ao=0.3)
    for x in (xl, xr):
        tube(c, (x, base), (x, top), 0.062, coral)
    plate(c, sd_box(c, xl - 0.16, base - 0.02, xr + 0.16, base + 0.13, 0.03), mix(dark, metal, 0.4), bevel=0.03)
    plate(c, sd_box(c, xl - 0.13, top - 0.02, xr + 0.13, top + 0.12, 0.03), mix(dark, metal, 0.4), bevel=0.03)

    # service arm reaching toward the rocket, with a diagonal stay and a soft cream bumper
    arm_y, arm_x = 3.72, 2.84
    tube(c, (xr, arm_y - 0.62), (arm_x - 0.12, arm_y - 0.03), 0.034, brace, ao=0.3)
    plate(c, sd_box(c, xr - 0.04, arm_y - 0.075, arm_x, arm_y + 0.075, 0.03), coral, bevel=0.04, height=0.014)
    plate(c, sd_box(c, arm_x - 0.03, arm_y - 0.16, arm_x + 0.12, arm_y + 0.16, 0.05), mix(cream, metal, 0.15),
          bevel=0.04, height=0.014)

    # lamp: a mast, a curled hook and a hanging lantern (the pad's one strong glow)
    mast_x = (xl + xr) * 0.5 + 0.12
    hook = [(mast_x, top + 0.10), (mast_x, 5.50), (mast_x + 0.16, 5.74), (mast_x + 0.44, 5.82), (mast_x + 0.70, 5.72)]
    for p, q in zip(hook, hook[1:]):
        tube(c, p, q, 0.042, mix(dark, metal, 0.55))
    _lantern(c, hook[-1][0], 5.10, hook[-1][1])

    # windsock on a short pole: coral and cream rings, drooping a little in still air
    pole_x, sock_y = xl - 0.04, 5.52
    tube(c, (pole_x, top + 0.10), (pole_x, sock_y + 0.16), 0.028, mix(dark, metal, 0.55))
    sock = sd_polygon(c, [(pole_x, sock_y + 0.13), (pole_x, sock_y - 0.13), (pole_x - 0.58, sock_y - 0.20),
                          (pole_x - 0.62, sock_y - 0.07)], 0.02)
    m = plate(c, sock, coral, bevel=0.07, height=0.02)
    t = (pole_x - c.X) / 0.15
    c.tint(m * c.cov((np.abs(t - np.floor(t) - 0.5) - 0.25) * 0.15) * (t > 0.5), cream)


def _lantern(c: Canvas, x: float, y: float, hang_y: float, w: float = 0.18, h: float = 0.25) -> None:
    """A caged lantern centred on (x, y), half-size (w, h), hanging by a wire from height hang_y."""
    metal, dark, glow, core = role("metal"), role("metal_dark"), role("window_glow"), role("flame_core")
    frame = mix(dark, metal, 0.38)
    tube(c, (x, hang_y), (x, y + h + 0.10), 0.02, mix(dark, metal, 0.5))
    cap = [(x - w * 0.5, y + h + 0.12), (x + w * 0.5, y + h + 0.12), (x + w * 1.25, y + h - 0.01), (x - w * 1.25, y + h - 0.01)]
    plate(c, sd_polygon(c, cap, 0.015), frame, bevel=0.03)
    q = np.hypot((c.X - x) / w, (c.Y - y) / h)
    light = glow * (style.LAMP_GLOW * (1.0 - 0.25 * np.clip(q, 0.0, 1.0) ** 2))[..., None]
    hot = np.clip(1.0 - np.hypot((c.X - x) / (w * 0.5), (c.Y - (y - h * 0.1)) / (h * 0.55)), 0.0, 1.0)[..., None]
    c.paint(c.cov(sd_box(c, x - w, y - h, x + w, y + h, w * 0.45)), mix(dark, glow, 0.5),
            emissive=np.clip(light + (core - light) * hot, 0.0, 1.0))
    for bx in (x - w, x + w):                                    # cage bars
        tube(c, (bx, y - h * 0.9), (bx, y + h * 0.9), 0.018, frame, ao=0.0)
    plate(c, sd_box(c, x - w * 1.15, y - h - 0.08, x + w * 1.15, y - h + 0.01, 0.02), frame, bevel=0.03)


def _fuel_sphere(c: Canvas) -> None:
    metal, dark, cream, teal, glow = role("metal"), role("metal_dark"), role("hull"), role("trim_alt"), role("window_glow")
    base = style.PAD_DECK_CELLS
    sx, sy, r = 6.72, 1.02, 0.56
    for dx in (-0.36, 0.36):                                     # stand
        tube(c, (sx + dx * 0.7, sy - 0.25), (sx + dx, base), 0.045, mix(metal, cream, 0.2))
    tube(c, (sx - 0.30, base + 0.30), (sx + 0.30, base + 0.30), 0.03, mix(dark, metal, 0.5), ao=0.3)
    m = ball(c, sx, sy, r, role("hull_alt"))
    belt = m * c.span_y(sy - 0.10, sy + 0.10)
    c.tint(belt, teal)
    c.occlude(m * np.exp(-((np.abs(c.Y - sy) - 0.10) / c.hair) ** 2), 0.2)
    ball(c, sx, sy + r - 0.02, 0.10, mix(dark, metal, 0.5), ry=0.06)
    # feed pipe along the deck toward the rocket
    pipe = mix(metal, cream, 0.25)
    tube(c, (sx - r * 0.82, sy - 0.30), (5.55, base + 0.10), 0.04, pipe)
    tube(c, (5.55, base + 0.10), (5.20, base + 0.10), 0.04, pipe)
    # bollard light
    bx = 7.42
    tube(c, (bx, base), (bx, base + 0.42), 0.035, mix(dark, metal, 0.5))
    ball(c, bx, base + 0.50, 0.075, mix(dark, glow, 0.5), emissive=glow * 0.85, ao=0.0)
