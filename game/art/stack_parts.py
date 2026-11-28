"""Drawing functions for the parts that sit in the vertical stack (all two cells wide).

Each function paints one part onto a Canvas whose cell size matches the part's
row in game/sim/parts.py. Coordinates are cells: x right from the part's left
edge, y up from its bottom edge. The hull axis is at x = 1.

Family rules, so any stack of these reads as one rocket:
  * hulls are round, full width (minus style.HULL_INSET) wherever they meet a neighbour
  * every hull part ends in a thin collar, top and bottom
  * cream / cool-white bodies, coral and teal accents, dark metal for anything hot
"""
from __future__ import annotations

import math

import numpy as np

from game import config

from . import style
from .brush import (ball, band, bell, const, dashes, dome, lathe, mouth, piecewise, plate, ring, rivets, seam,
                    tube, vseam)
from .canvas import Canvas, sd_box, sd_circle
from .palette import mix, role, scale

CX = 1.0                           # hull axis for two-wide parts
COLLAR = 0.085                     # height of the ring every hull part ends in
COLLAR_MIX = 0.50                  # how far a collar's colour leans from the body colour toward metal


def hull_radius() -> float:
    """Radius of a full-width two-cell hull."""
    return 1.0 - style.HULL_INSET


# ---------------------------------------------------------------------------
# Tanks
# ---------------------------------------------------------------------------
def _tank_shell(c: Canvas, body_color):
    """The shared tank body: a plain cylinder. Returns (body, height, collar colour)."""
    b = lathe(c, CX, const(hull_radius()), 0.0, c.h, body_color)
    return b, c.h, mix(body_color, role("metal"), COLLAR_MIX)


def _tank_ends(c: Canvas, b, h: float, collar_color) -> None:
    """Collars and rivet rows at both ends of a tank."""
    ring(c, b, 0.0, COLLAR, collar_color)
    ring(c, b, h - COLLAR, h, collar_color)
    rivets(c, b, COLLAR + 0.075, 9)
    rivets(c, b, h - COLLAR - 0.075, 9)


def _panel(c: Canvas, b, y0: float, y1: float, deg0: float, deg1: float, darker: float) -> None:
    """Give one hull panel (between two seam angles and two heights) a slightly different tone."""
    x0 = b.cx + b.r * math.sin(math.radians(deg0))
    x1 = b.cx + b.r * math.sin(math.radians(deg1))
    c.occlude(b.m * c.span_y(y0, y1) * c.cov(np.maximum(x0 - c.X, c.X - x1)), darker)


def draw_tank_s(c: Canvas) -> None:
    """Short Tank: cool-white drum with a teal stripe."""
    body, teal = role("hull_alt"), role("trim_alt")
    b, h, collar = _tank_shell(c, body)
    _panel(c, b, COLLAR, 0.62, -42.0, 24.0, 0.05)
    band(c, b, 1.14, 1.50, teal)
    band(c, b, 1.00, 1.07, teal)
    seam(c, b, 0.62)
    vseam(c, b, -42.0, COLLAR, 0.62)
    vseam(c, b, 24.0, COLLAR, 0.62)
    vseam(c, b, -8.0, 1.50, h - COLLAR)
    _filler_cap(c, b, 40.0, 0.36)
    _tank_ends(c, b, h, collar)


def draw_tank_l(c: Canvas) -> None:
    """Tall Tank: cool-white cylinder, coral stripes, two panel seams."""
    body, coral = role("hull_alt"), role("trim")
    b, h, collar = _tank_shell(c, body)
    _panel(c, b, 1.30, 2.52, -38.0, 30.0, 0.05)
    _panel(c, b, COLLAR, 1.30, 12.0, 90.0, 0.04)
    band(c, b, 2.92, 3.34, coral)
    band(c, b, 2.74, 2.82, coral)
    seam(c, b, 1.30)
    seam(c, b, 2.52)
    vseam(c, b, -38.0, 1.30, 2.52)
    vseam(c, b, 30.0, 1.30, 2.52)
    vseam(c, b, 12.0, COLLAR, 1.30)
    vseam(c, b, -18.0, 3.34, h - COLLAR)
    # a small teal gauge strip: breaks up the big white panel and ties to the short tank
    gauge = b.m * c.cov(sd_box(c, CX - 0.50, 0.50, CX - 0.36, 1.06, 0.03))
    c.tint(gauge, mix(role("trim_alt"), role("metal_dark"), 0.25))
    c.emboss(-0.004 * gauge)
    _filler_cap(c, b, 40.0, 0.72)
    _tank_ends(c, b, h, collar)


def _filler_cap(c: Canvas, b, deg: float, y: float) -> None:
    """A little round hatch on a tank, squashed by the curve of the hull."""
    phi = math.radians(deg)
    x = b.cx + hull_radius() * math.sin(phi)
    rx, ry = 0.105 * math.cos(phi), 0.105
    q = np.hypot((c.X - x) / rx, (c.Y - y) / ry)
    disc = np.clip((1.0 - q) * ry * c.scale + 0.5, 0.0, 1.0) * b.m
    c.tint(disc, mix(role("hull_alt"), role("metal"), 0.72))
    c.emboss(0.010 * np.clip(1.0 - q * q, 0.0, 1.0) * b.m)
    c.occlude(np.exp(-((q - 1.1) / 0.28) ** 2) * b.m, 0.25)


# ---------------------------------------------------------------------------
# Pod and nose
# ---------------------------------------------------------------------------
def draw_pod(c: Canvas) -> None:
    """Lantern Pod: a plump cream capsule with one big round porthole that glows.

    The porthole is the only strongly emissive thing on the rocket, so it is
    where the eye goes. With config.HOOK_LANTERN on, a small flame shape burns
    brighter inside it and the cap carries a lantern-style carrying loop.
    """
    R = hull_radius()
    cream, coral, metal, dark = role("hull"), role("trim"), role("metal"), role("metal_dark")
    shoulder, top = 0.72, 1.80

    # cap and (optionally) the lantern's carrying loop, behind the hull
    if config.HOOK_LANTERN:
        loop = np.abs(sd_circle(c, CX, 1.855, 0.085)) - 0.028
        plate(c, loop, metal, bevel=0.03, height=0.01, edge_ao=0.1)
    lathe(c, CX, const(0.24), 1.70, 1.84, dark)

    def profile(y: np.ndarray) -> np.ndarray:
        return np.where(y < shoulder, R, dome(shoulder, top, R, 2.35)(y))

    b = lathe(c, CX, profile, 0.0, top, cream)
    band(c, b, 0.14, 0.34, coral)
    seam(c, b, shoulder, dark=0.22)
    ring(c, b, 0.0, COLLAR, mix(cream, metal, COLLAR_MIX))
    rivets(c, b, 0.50, 9)
    # a soft tan crown where the dome meets its cap
    band(c, b, 1.62, top, mix(cream, metal, 0.45), strength=0.9)

    _porthole(c, CX, 0.98, 0.43, 0.315)


def _porthole(c: Canvas, x: float, y: float, r_frame: float, r_glass: float) -> None:
    """A round window: a bevelled metal frame around warm glowing glass."""
    metal, dark, glow_col = role("metal"), role("metal_dark"), role("window_glow")
    d_frame = sd_circle(c, x, y, r_frame)
    rho = np.hypot(c.X - x, c.Y - y)
    # soft shadow the frame casts on the hull
    c.occlude(np.exp(-(np.maximum(d_frame, 0.0) / 0.06) ** 2) * (d_frame > -0.02), 0.26)
    frame = c.cov(d_frame)
    c.paint(frame, mix(metal, role("hull"), 0.18))
    t = np.clip((rho - r_glass) / (r_frame - r_glass), 0.0, 1.0)
    arch = np.clip(np.sin(np.pi * t), 0.0, 1.0)
    c.emboss(0.030 * arch ** 0.8 * frame)                        # a round torus of a frame
    c.occlude(frame * (1.0 - arch) * 0.8, 0.30)
    if c.detail:
        for i in range(8):
            a = math.radians(22.5 + 45.0 * i)
            bx, by = x + math.cos(a) * (r_frame + r_glass) * 0.5, y + math.sin(a) * (r_frame + r_glass) * 0.5
            q = np.hypot(c.X - bx, c.Y - by) / 0.026
            c.emboss(0.012 * np.clip(1.0 - q * q, 0.0, 1.0))
            c.occlude(np.clip(1.0 - np.abs(q - 1.2) / 0.5, 0.0, 1.0) * frame, 0.25)

    # glass: dark amber material, slightly domed, lit from inside
    glass = c.cov(sd_circle(c, x, y, r_glass))
    q = np.clip(rho / r_glass, 0.0, 1.0)
    lens = np.stack([(c.X - x) / r_glass * 0.45, (c.Y - y) / r_glass * 0.45, np.ones_like(q)], axis=-1)
    lens /= np.linalg.norm(lens, axis=-1, keepdims=True)
    level = style.WINDOW_GLOW * (1.0 - 0.34 * q ** 2.2)
    light = glow_col * level[..., None]
    if config.HOOK_LANTERN:
        light = _add_flame(c, light, x, y - r_glass * 0.16, r_glass * 0.50)
    c.paint(glass, mix(dark, glow_col, 0.42), normal=lens, emissive=np.clip(light, 0.0, 1.0))
    c.occlude(glass * q ** 6, 0.35)                               # the frame shades the rim of the glass


def _add_flame(c: Canvas, light: np.ndarray, x: float, y: float, size: float) -> np.ndarray:
    """Brighten a teardrop (a little flame, point up) inside the porthole's glow."""
    core = role("flame_core")
    dx, dy = (c.X - x) / size, (c.Y - y) / size
    width = np.where(dy > 0.0, np.clip(1.0 - dy / 1.55, 0.0, 1.0) ** 0.8, 1.0)   # taper to a tip above the bulb
    q = np.hypot(dx / np.maximum(width * 0.62, 1e-3), np.minimum(dy, 0.0) / 0.62)
    q = np.where(dy > 1.55, 2.0, q)
    flame = np.clip(1.15 - q, 0.0, 1.0) ** 0.7
    return light + (core - light) * np.clip(flame, 0.0, 1.0)[..., None]


def draw_nose(c: Canvas) -> None:
    """Nose Cone: a coral ogive with a cream tip and base band."""
    R = hull_radius()
    coral, cream, metal = role("trim"), role("hull"), role("metal")
    top = 1.95
    b = lathe(c, CX, dome(0.0, top, R, 1.62), 0.0, top, coral)
    band(c, b, 1.52, top, cream)
    seam(c, b, 1.52, dark=0.20)
    band(c, b, COLLAR, 0.30, cream)
    seam(c, b, 0.30, dark=0.16)
    vseam(c, b, -30.0, 0.30, 1.52, dark=0.14)
    vseam(c, b, 34.0, 0.30, 1.52, dark=0.14)
    ring(c, b, 0.0, COLLAR, mix(cream, metal, COLLAR_MIX))


# ---------------------------------------------------------------------------
# Engines
# ---------------------------------------------------------------------------
def _throat_glow(c: Canvas, b, y0: float, y1: float) -> None:
    """A band of heat around an engine throat."""
    mid, half = (y0 + y1) * 0.5, (y1 - y0) * 0.5
    g = np.clip(1.0 - ((c.Y - mid) / half) ** 2, 0.0, 1.0) * b.m * (1.0 - 0.55 * np.abs(b.u) ** 2)
    hot = mix(role("flame_edge"), role("flame_mid"), 0.45)
    c.tint(g * 0.7, mix(role("metal_dark"), role("flame_edge"), 0.55))
    c.glow(g, hot * style.EMBER_GLOW)


def _bell(c: Canvas, y_throat: float, y_exit: float, r_throat: float, r_exit: float, ribs: int) -> None:
    """A flared engine bell with stiffening ribs, a bright lip and a glowing mouth."""
    dark, metal, cream = role("metal_dark"), role("metal"), role("hull")
    b = lathe(c, CX, bell(y_throat, y_exit, r_throat, r_exit), y_exit, y_throat, mix(dark, metal, 0.40))
    # lighter toward the lip, darker and hotter-looking at the throat
    t = np.clip((c.Y - y_exit) / (y_throat - y_exit), 0.0, 1.0)
    c.tint(b.m * (1.0 - t) ** 1.5 * 0.55, mix(metal, cream, 0.12))
    for i in range(ribs):
        y = y_exit + (y_throat - y_exit) * (i + 1.0) / (ribs + 1.25)
        g = np.exp(-((c.Y - y) / (c.hair * 1.3)) ** 2) * b.m
        c.emboss(0.014 * g)
        c.tint(g * 0.55, mix(metal, cream, 0.22))
        c.occlude(np.exp(-((c.Y - y + c.hair * 2.2) / (c.hair * 1.4)) ** 2) * b.m, 0.22)   # shadow under each rib
    _throat_glow(c, b, y_throat - (y_throat - y_exit) * 0.26, y_throat + 0.02)
    ry = max(r_exit * 0.115, 1.6 / c.ppm)
    mouth(c, CX, y_exit, r_exit, ry, mix(metal, cream, 0.38), scale(dark, 0.55),
          mix(role("flame_edge"), role("flame_mid"), 0.5), style.EMBER_GLOW)


def _under_shadow(c: Canvas, y: float, reach: float, strength: float) -> None:
    """Soft shadow on whatever is already painted just below height y (cast by the wider thing above)."""
    c.occlude(np.exp(-(np.maximum(y - c.Y, 0.0) / reach) ** 2) * (c.Y < y), strength)


def draw_engine(c: Canvas) -> None:
    """Bell Engine: a full-width housing (so side parts have something to hold) over a big flared bell."""
    R = hull_radius()
    dark, metal, teal, cream = role("metal_dark"), role("metal"), role("trim_alt"), role("hull")
    _bell(c, 1.02, 0.10, 0.27, 0.80, ribs=3)
    # shoulder: the thrust structure tapering down to the throat
    lathe(c, CX, piecewise([(0.96, 0.33), (1.27, R * 0.90)]), 0.96, 1.27, mix(dark, metal, 0.85))
    _under_shadow(c, 1.26, 0.14, 0.28)
    b = lathe(c, CX, const(R), 1.24, 2.0, mix(metal, cream, 0.20))
    ring(c, b, 1.24, 1.33, mix(dark, metal, 0.35), raise_by=0.008)
    band(c, b, 1.47, 1.56, teal)
    ring(c, b, 2.0 - COLLAR, 2.0, mix(dark, metal, 0.45))
    # a radiator grille: a tight group of slots, quieter than the decoupler's dashes
    for i in range(5):
        phi = math.radians(-24.0 + 12.0 * i)
        x = CX + R * math.sin(phi)
        half = max(0.022 * math.cos(phi), 0.5 / c.ppm)
        slot = b.m * c.cov(sd_box(c, x - half, 1.63, x + half, 1.83, half * 0.9))
        c.tint(slot * 0.9, scale(dark, 0.75))
        c.emboss(-0.006 * slot)
    rivets(c, b, 1.395, 9)


def draw_engine_s(c: Canvas) -> None:
    """Wick Engine: a mount plate, two little teal fuel spheres and a small bell."""
    R = hull_radius()
    dark, metal, teal, cream = role("metal_dark"), role("metal"), role("trim_alt"), role("hull")
    for sx in (-1.0, 1.0):
        tube(c, (CX + sx * 0.50, 0.74), (CX + sx * 0.22, 0.50), 0.035, mix(metal, cream, 0.15))
    _bell(c, 0.60, 0.07, 0.17, 0.46, ribs=2)
    lathe(c, CX, piecewise([(0.54, 0.22), (0.72, 0.52)]), 0.54, 0.72, mix(dark, metal, 0.85))
    for sx in (-1.0, 1.0):
        ball(c, CX + sx * 0.66, 0.545, 0.185, teal)      # tucked up under the mount plate
    _under_shadow(c, 0.71, 0.12, 0.28)
    b = lathe(c, CX, const(R), 0.70, 1.0, mix(metal, cream, 0.20))
    ring(c, b, 0.70, 0.78, mix(dark, metal, 0.35), raise_by=0.008)
    ring(c, b, 1.0 - COLLAR, 1.0, mix(dark, metal, 0.45))
    rivets(c, b, 0.845, 9)


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------
def draw_decoupler(c: Canvas) -> None:
    """Ring Decoupler: a dark waisted ring with a dashed cream band (the line it splits along)."""
    R = hull_radius()
    dark, metal, cream = role("metal_dark"), role("metal"), role("hull")
    waist = R * 0.93
    profile = piecewise([(0.0, R), (0.17, R), (0.24, waist), (0.76, waist), (0.83, R), (1.0, R)])
    b = lathe(c, CX, profile, 0.0, 1.0, mix(dark, metal, 0.12))
    ring(c, b, 0.0, 0.17, mix(dark, metal, 0.7), raise_by=0.006)
    ring(c, b, 0.83, 1.0, mix(dark, metal, 0.7), raise_by=0.006)
    dashes(c, b, 0.435, 0.565, cream, count=11, duty=0.52)
    rivets(c, b, 0.085, 7)
    rivets(c, b, 0.915, 7)


def draw_girder(c: Canvas) -> None:
    """Girder: an open truss. A darker far-side lattice shows through the near one for depth."""
    metal, dark = role("metal"), role("metal_dark")
    near, far = mix(metal, role("hull"), 0.16), mix(dark, metal, 0.35)
    x0, x1 = style.HULL_INSET + 0.04, 2.0 - style.HULL_INSET - 0.04
    lo, hi = 0.13, 0.87
    span = x1 - x0
    # far side (mirrored zigzag), then near side
    far_pts = [(x0 + span * i / 4.0, hi if i % 2 == 0 else lo) for i in range(5)]
    for p, q in zip(far_pts, far_pts[1:]):
        tube(c, p, q, 0.040, far, ao=0.3)
    for x in (x0 + 0.03, x1 - 0.03):
        tube(c, (x, lo), (x, hi), 0.055, mix(near, dark, 0.2))
    near_pts = [(x0 + span * i / 4.0, lo if i % 2 == 0 else hi) for i in range(5)]
    for p, q in zip(near_pts, near_pts[1:]):
        tube(c, p, q, 0.052, near)
    for y0, y1 in ((0.0, 0.15), (0.85, 1.0)):
        plate(c, sd_box(c, x0 - 0.04, y0, x1 + 0.04, y1, 0.02), mix(near, dark, 0.12), bevel=0.04, height=0.012)
    if c.detail:
        for x, y in near_pts:
            ball(c, x, 0.075 if y == lo else 0.925, 0.032, near, ao=0.3)


def draw_stack_placeholder(c: Canvas) -> None:
    """Fallback for a stack part that has a catalogue row but no drawing yet: a plain hull segment."""
    cream, metal = role("hull"), role("metal")
    r = min(c.w * 0.5, 1.0) - style.HULL_INSET
    b = lathe(c, c.w * 0.5, const(r), 0.0, c.h, cream)
    band(c, b, c.h * 0.42, c.h * 0.58, role("trim_alt"))
    ring(c, b, 0.0, COLLAR, mix(cream, metal, COLLAR_MIX))
    ring(c, b, c.h - COLLAR, c.h, mix(cream, metal, COLLAR_MIX))


# Kept for symmetry with side_parts; the registry imports this table.
STACK_DRAWERS = {
    "pod": draw_pod,
    "nose": draw_nose,
    "tank_s": draw_tank_s,
    "tank_l": draw_tank_l,
    "engine": draw_engine,
    "engine_s": draw_engine_s,
    "decoupler": draw_decoupler,
    "girder": draw_girder,
}

__all__ = ["STACK_DRAWERS", "draw_stack_placeholder", "hull_radius", "CX"]
