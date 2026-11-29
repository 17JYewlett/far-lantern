"""Drawing functions for the parachute, the sample canister and the escape tower, plus the open canopy.

Same conventions as stack_parts.py: cells, x right from the part's left edge,
y up from its bottom edge, the hull axis at x = 1. These parts sit on top of a
pod or a canister, so the parachute's mount ring and the tower's struts reach
down into the overdraw margin and tuck over the part below (stack parts are
composed bottom to top). No glow: nothing here burns until it is used.

`render_canopy(ppm)` is not a part: it is the open canopy and its lines, drawn
"up" with the lines meeting at the bottom centre, for the renderer to place at
each of `World.canopies()`: draw_sprite(sprite, anchor, canopy.angle,
(diameter, diameter * aspect), pivot=(0.5, 0.0)), aspect = CANOPY_CELLS[1] / CANOPY_CELLS[0].
"""
from __future__ import annotations

import math

import numpy as np

from . import style
from .brush import ball, band, const, dashes, dome, lathe, piecewise, plate, ring, rivets, seam, tube, vseam
from .canvas import Canvas, sd_box, sd_circle, sd_ellipse
from .palette import mix, role, scale
from .spriteset import SpriteSet
from .stack_parts import COLLAR, COLLAR_MIX, CX, hull_radius

CANOPY_CELLS = (4.0, 4.6)       # canvas of the canopy sprite: width, height (the image's aspect ratio)
CANOPY_GORES = 8                # coloured panels across the visible half of the canopy
_canopy_cache: dict[tuple, SpriteSet] = {}


# ---------------------------------------------------------------------------
# Parachute: a plump fabric pack in a strap, on a small mount ring
# ---------------------------------------------------------------------------
def draw_parachute(c: Canvas) -> None:
    """Parachute: a coral fabric pack with cream gore lines and a strap, on a dark ring that sits on the pod's cap."""
    coral, cream, metal, dark = role("trim"), role("hull"), role("metal"), role("metal_dark")
    # the mount: reaches down onto the pod's small cap (or the canister's lid)
    mount = lathe(c, CX, piecewise([(-0.18, 0.26), (0.06, 0.34), (0.16, 0.44)]), -0.18, 0.16,
                  mix(dark, metal, 0.45))
    rivets(c, mount, 0.02, 5, radius=0.018)

    def profile(y: np.ndarray) -> np.ndarray:
        low = np.interp(y, [0.10, 0.22, 0.46], [0.60, 0.84, 0.88])
        return np.where(y < 0.46, low, dome(0.46, 0.97, 0.88, 2.1)(y))

    b = lathe(c, CX, profile, 0.10, 0.97, coral)
    for deg in (-62.0, -36.0, -12.0, 12.0, 36.0, 62.0):
        vseam(c, b, deg, 0.16, 0.90, dark=0.16, depth=0.004)
    band(c, b, 0.40, 0.52, cream)                              # the strap that holds it packed
    seam(c, b, 0.40, dark=0.14)
    seam(c, b, 0.52, dark=0.14)
    ring(c, b, 0.10, 0.17, mix(coral, metal, 0.45))
    # the release tab on the strap and the riser loop on top
    tab = b.m * c.cov(sd_box(c, CX - 0.09, 0.38, CX + 0.09, 0.54, 0.02))
    c.tint(tab, mix(metal, cream, 0.35))
    c.emboss(0.006 * tab)
    loop = np.abs(sd_circle(c, CX, 1.03, 0.07)) - 0.022
    plate(c, loop, mix(metal, cream, 0.2), bevel=0.02, height=0.008, edge_ao=0.1)


# ---------------------------------------------------------------------------
# Sample canister: an insulated cool-white drum with a frosty teal band and two latches
# ---------------------------------------------------------------------------
def draw_canister(c: Canvas) -> None:
    """Sample Canister: a squat cool-white drum, quilted teal insulation band, two latches, a label plate."""
    R = hull_radius()
    white, teal, metal, dark = role("hull_alt"), role("trim_alt"), role("metal"), role("metal_dark")
    profile = piecewise([(0.0, R * 0.96), (0.10, R), (0.90, R), (1.0, R * 0.96)])
    b = lathe(c, CX, profile, 0.0, 1.0, white)
    frost = mix(teal, white, 0.25)
    band(c, b, 0.30, 0.70, frost)
    dashes(c, b, 0.36, 0.64, scale(frost, 0.86), count=9, duty=0.18)     # the quilting
    seam(c, b, 0.30, dark=0.2)
    seam(c, b, 0.70, dark=0.2)
    collar = mix(white, metal, COLLAR_MIX)
    ring(c, b, 0.0, COLLAR, collar)
    ring(c, b, 1.0 - COLLAR, 1.0, collar)
    for deg in (-58.0, 58.0):                                   # latches over the lid seam
        phi = math.radians(deg)
        x = CX + R * math.sin(phi)
        half = 0.07 * max(math.cos(phi), 0.35)
        latch = b.m * c.cov(sd_box(c, x - half, 0.72, x + half, 0.95, 0.02))
        c.tint(latch, mix(dark, metal, 0.6))
        c.emboss(0.010 * latch)
        c.occlude(np.exp(-((c.Y - 0.715) / c.hair) ** 2) * b.m * c.span_x(x - half, x + half), 0.3)
    label = b.m * c.cov(sd_box(c, CX - 0.24, 0.39, CX + 0.24, 0.61, 0.03))
    c.tint(label, mix(white, role("hull"), 0.5))
    c.emboss(0.004 * label)
    if c.detail:                                                # a small cold-blue window on the label
        win = b.m * c.cov(sd_box(c, CX - 0.08, 0.45, CX + 0.08, 0.55, 0.02))
        c.tint(win, mix(teal, dark, 0.35))
    rivets(c, b, 0.18, 9)
    rivets(c, b, 0.82, 9)


# ---------------------------------------------------------------------------
# Escape tower: an open truss on a collar, a slim motor with canted nozzles, a pointed cap
# ---------------------------------------------------------------------------
def draw_escape_tower(c: Canvas) -> None:
    """Escape Tower: a lattice frame standing over the parachute, a striped motor, two canted nozzles, a coral tip."""
    coral, cream, metal, dark = role("trim"), role("hull"), role("metal"), role("metal_dark")
    strut = mix(metal, cream, 0.30)
    # far-side struts first (darker), then the near ones, from the collar's corners up to the motor
    foot_y, top_y = -0.16, 0.86
    for x0, x1, colour, r in ((CX - 0.40, CX - 0.10, mix(dark, metal, 0.5), 0.035),
                              (CX + 0.40, CX + 0.10, mix(dark, metal, 0.5), 0.035),
                              (CX - 0.66, CX - 0.17, strut, 0.045),
                              (CX + 0.66, CX + 0.17, strut, 0.045)):
        tube(c, (x0, foot_y), (x1, top_y), r, colour)
    for y, half in ((0.22, 0.52), (0.55, 0.36)):                # cross braces
        tube(c, (CX - half, y), (CX + half, y), 0.028, mix(strut, dark, 0.2))
    plate(c, sd_box(c, CX - 0.72, foot_y - 0.04, CX + 0.72, foot_y + 0.10, 0.03), mix(dark, metal, 0.4),
          bevel=0.03, height=0.01)
    # canted nozzles at the bottom of the motor, pointing down and out
    for side in (-1.0, 1.0):
        a = (CX + side * 0.12, 0.92)
        b = (CX + side * 0.34, 0.70)
        tube(c, a, b, 0.055, mix(dark, metal, 0.35))
        ball(c, b[0], b[1], 0.05, scale(dark, 0.7), ry=0.035, ao=0.3)
    # the motor: a slim cream tube with coral rescue bands, then the cap
    motor = lathe(c, CX, const(0.21), 0.82, 1.58, cream)
    band(c, motor, 1.02, 1.12, coral)
    band(c, motor, 1.24, 1.34, coral)
    ring(c, motor, 0.82, 0.90, mix(dark, metal, 0.55), raise_by=0.006)
    ring(c, motor, 1.50, 1.58, mix(dark, metal, 0.55), raise_by=0.006)
    tip = lathe(c, CX, dome(1.58, 1.97, 0.19, 1.7), 1.58, 1.97, coral)
    seam(c, tip, 1.74, dark=0.16)
    if c.detail:
        rivets(c, motor, 0.96, 5, radius=0.016)


# ---------------------------------------------------------------------------
# The open canopy (not a part)
# ---------------------------------------------------------------------------
def draw_canopy(c: Canvas) -> None:
    """An open canopy seen from the side: a dome of coral and cream gores, a scalloped hem, lines to one point."""
    coral, cream, metal = role("trim"), role("hull"), role("metal")
    w, h = c.w, c.h
    cx = w * 0.5
    hem_y, crown_y, half = h * 0.62, h * 0.985, w * 0.48
    line_col = mix(metal, cream, 0.55)
    # lines first, behind the canopy: from the hem's scallop points to the riser point at the bottom centre
    for i in range(7):
        t = i / 6.0
        x = cx - half * 0.94 + t * half * 1.88
        tube(c, (cx, 0.04), (x, hem_y + 0.04), 0.012, line_col, ao=0.1)
    # dome: an upper half-ellipse with a scalloped hem
    ex, ey = (c.X - cx) / half, (c.Y - hem_y) / (crown_y - hem_y)
    scallop = 0.06 * (1.0 - np.abs(np.cos(np.clip(ex, -1.0, 1.0) * math.pi * 3.0)))
    inside = (ex * ex + np.maximum(ey, 0.0) ** 2 - 1.0) * half
    d = np.maximum(inside, (hem_y - scallop * (crown_y - hem_y)) - c.Y)
    m = c.cov(d)
    nx = np.clip(ex, -1.0, 1.0) * style.EDGE_NORMAL
    ny = np.clip(ey, 0.0, 1.0) * 0.6
    nz = np.sqrt(np.maximum(1.0 - nx * nx - ny * ny, style.MIN_NORMAL_Z ** 2))
    c.paint(m, coral, normal=np.stack([nx, ny, nz], axis=-1))
    gore = np.floor((np.arcsin(np.clip(ex, -1.0, 1.0)) / math.pi + 0.5) * CANOPY_GORES)
    c.tint(m * (gore % 2 == 1), cream)
    c.occlude(m * np.abs(ex) ** 3, style.RIM_AO)
    c.occlude(m * np.exp(-((c.Y - hem_y) / (0.12 * h)) ** 2), 0.25)        # the shaded inside of the hem
    vent = c.cov(sd_ellipse(c, cx, crown_y - 0.06 * h, half * 0.12, 0.035 * h)) * m
    c.tint(vent, mix(coral, role("metal_dark"), 0.35))
    ball(c, cx, 0.05, 0.05, mix(metal, cream, 0.2), ao=0.2)                  # the swivel where the lines meet


def render_canopy(ppm: int = 24) -> SpriteSet:
    """The open canopy as a SpriteSet, CANOPY_CELLS[0] * ppm by CANOPY_CELLS[1] * ppm pixels, cached.

    Draw it with the pivot at the bottom centre (where the lines meet) on the
    parachute's anchor, its "up" along Canopy.angle, scaled so its width is
    Canopy.diameter (the height follows the aspect ratio).
    """
    from game import config, theme
    from . import pixel
    pixel_canopy = bool(getattr(config, "PIXEL_ART_PARTS", False)) and "canopy" in pixel.PIXEL_PAD
    key = (int(ppm), theme.ACTIVE, pixel_canopy)
    hit = _canopy_cache.get(key)
    if hit is None and pixel_canopy:     # hand-drawn pixel art (game/art/pixel_pad.py), inked
        ppc = style.CANOPY_ART_PX
        grid = (int(round(CANOPY_CELLS[0] * ppc)), int(round(CANOPY_CELLS[1] * ppc)))
        size = (int(CANOPY_CELLS[0] * ppm), int(CANOPY_CELLS[1] * ppm))
        hit = _canopy_cache[key] = pixel.sprite_layers("canopy", grid[0], grid[1], ppc, int(ppm), size).to_sprites()
    if hit is None:
        canvas = Canvas(CANOPY_CELLS[0], CANOPY_CELLS[1], int(ppm))
        draw_canopy(canvas)
        hit = _canopy_cache[key] = canvas.finish().to_sprites()
    return hit.copy()


def clear_cache() -> None:
    _canopy_cache.clear()


SAFETY_DRAWERS = {
    "parachute": draw_parachute,
    "canister": draw_canister,
    "escape_tower": draw_escape_tower,
}

__all__ = ["SAFETY_DRAWERS", "render_canopy", "draw_canopy", "CANOPY_CELLS", "clear_cache"]
