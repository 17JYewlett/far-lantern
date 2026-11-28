"""Drawing functions for side-mounted parts (one cell wide).

All are drawn for the RIGHT-hand side of the rocket: the hull they hang on is
just left of x = 0 and they reach out toward +x. The baker mirrors them (and
the x component of their normals) when flip is true.

Roots and brackets are allowed to poke a little past x = 0 into the overdraw
margin. In a lone part sprite that margin is cropped off; in a composed design
the neighbouring hull is drawn over it, so the joint has no hairline gap.
"""
from __future__ import annotations

import numpy as np

from . import style
from .brush import ball, band, bell, const, dome, lathe, mouth, plate, ring, rivets, seam, tube
from .canvas import Canvas, sd_box, sd_polygon
from .palette import mix, role, scale

# Heights (cells above the part's bottom edge) where side parts grip the hull.
# The bell engine keeps a full-width housing above y = 1.24, so anything that
# attaches at or above FIN_ROOT_BOTTOM also works next to an engine.
FIN_ROOT_BOTTOM = 1.02


def _bracket(c: Canvas, y: float, reach: float = 0.16, half: float = 0.075) -> None:
    """A small dark clamp bridging from the hull (left of x = 0) to the part."""
    plate(c, sd_box(c, -0.12, y - half, reach, y + half, 0.025), mix(role("metal_dark"), role("metal"), 0.35),
          bevel=0.03, height=0.008)


def draw_booster(c: Canvas) -> None:
    """Kindling Booster: a slim cream cylinder with its own coral nose, a band of stripes and a small nozzle."""
    cx = 0.5
    R = 0.5 - style.HULL_INSET
    cream, coral, metal, dark = role("hull"), role("trim"), role("metal"), role("metal_dark")
    _bracket(c, 2.86)
    _bracket(c, 0.92)

    # nozzle
    y_throat, y_exit, r_exit = 0.52, 0.08, 0.34
    nz = lathe(c, cx, bell(y_throat, y_exit, 0.15, r_exit), y_exit, y_throat, mix(dark, metal, 0.22))
    t = np.clip((c.Y - y_exit) / (y_throat - y_exit), 0.0, 1.0)
    c.tint(nz.m * (1.0 - t) * 0.35, mix(dark, metal, 0.75))
    g = np.clip(1.0 - ((c.Y - (y_throat - 0.06)) / 0.09) ** 2, 0.0, 1.0) * nz.m
    c.tint(g * 0.7, mix(dark, role("flame_edge"), 0.55))
    c.glow(g, mix(role("flame_edge"), role("flame_mid"), 0.45) * style.EMBER_GLOW)
    mouth(c, cx, y_exit, r_exit, max(r_exit * 0.13, 1.5 / c.ppm), mix(metal, cream, 0.25), scale(dark, 0.55),
          mix(role("flame_edge"), role("flame_mid"), 0.5), style.EMBER_GLOW)

    # body
    y_body, y_nose, top = 0.46, 3.10, 3.95
    b = lathe(c, cx, const(R), y_body, y_nose, cream)
    ring(c, b, y_body, y_body + 0.13, mix(dark, metal, 0.3))
    band(c, b, 0.74, 0.86, role("trim_alt"))
    for i in range(3):                       # the band of stripes
        y = 2.30 + i * 0.20
        band(c, b, y, y + 0.11, coral)
    seam(c, b, 1.62, dark=0.22)
    rivets(c, b, 0.66, 5)

    # nose
    n = lathe(c, cx, dome(y_nose, top, R, 1.75), y_nose, top, coral)
    band(c, n, top - 0.24, top, cream)
    seam(c, b, y_nose - 0.01, dark=0.3)
    ring(c, b, y_nose - 0.11, y_nose, mix(cream, metal, 0.62), raise_by=0.008)


def _bezier(p0, p1, p2, n: int) -> list[tuple[float, float]]:
    """n points along a quadratic curve from p0 to p2, pulled toward p1 (end points included)."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        a, b, c2 = (1 - t) ** 2, 2 * t * (1 - t), t * t
        out.append((a * p0[0] + b * p1[0] + c2 * p2[0], a * p0[1] + b * p1[1] + c2 * p2[1]))
    return out


def draw_fin(c: Canvas) -> None:
    """Fin: a swept coral blade with a curved leading edge, a cream tip stripe and a metal root."""
    coral, cream, metal, dark = role("trim"), role("hull"), role("metal"), role("metal_dark")
    r = 0.045                                              # corner rounding (the outline grows by this much)
    root_top, root_bot = 1.94 - r, FIN_ROOT_BOTTOM + r
    tip_x, tip_top, tip_bot = 0.95 - r, 0.74, 0.06 + r
    pts = [(-0.10, root_top)]
    pts += _bezier((0.04, root_top), (0.60, 1.62), (tip_x, tip_top), 9)        # leading edge, bowing outward
    pts += _bezier((tip_x, tip_bot), (0.50, 0.62), (0.04, root_bot), 9)        # trailing edge, slightly hollow
    pts += [(-0.10, root_bot)]
    d = sd_polygon(c, pts, r)
    m = plate(c, d, coral, bevel=0.06, height=0.022, tilt=(0.22, 0.05))

    # tip stripe, parallel to the tip edge
    c.tint(m * c.span_x(0.59, 0.72), cream)
    # a faint rib following the outline, like a pressed panel
    rib = np.exp(-((d + 0.15) / c.hair) ** 2) * m * (c.X > 0.16) * (c.X < 0.56)
    c.occlude(rib, 0.14)
    c.emboss(-0.004 * rib)
    # the metal root fairing that bolts to the hull
    root = m * c.span_x(-0.2, 0.115)
    c.tint(root, mix(dark, metal, 0.6))
    c.emboss(0.010 * root)
    c.occlude(np.exp(-((c.X - 0.125) / c.hair) ** 2) * m, 0.3)
    if c.detail:
        for y in (1.20, 1.48, 1.76):
            q = np.hypot(c.X - 0.058, c.Y - y) / 0.026
            c.emboss(0.012 * np.clip(1.0 - q * q, 0.0, 1.0))
            c.occlude(np.clip(1.0 - np.abs(q - 1.2) / 0.5, 0.0, 1.0) * m, 0.2)


def draw_leg(c: Canvas) -> None:
    """Landing Leg: a two-strut truss (main strut and brace) meeting at an ankle over a wide foot pad."""
    metal, dark, cream, teal = role("metal"), role("metal_dark"), role("hull"), role("trim_alt")
    strut = mix(metal, cream, 0.38)
    upper, lower = (0.02, 1.80), (0.02, 1.30)
    ankle = (0.68, 0.25)

    # foot pad first (it sits behind the ankle)
    plate(c, sd_box(c, 0.36, 0.03, 0.98, 0.16, 0.05), mix(dark, metal, 0.5), bevel=0.04, height=0.014)
    tube(c, (ankle[0], 0.14), ankle, 0.05, mix(dark, metal, 0.5))

    # brace, then the main strut with its fatter piston sleeve on the upper half
    tube(c, lower, ankle, 0.052, mix(strut, dark, 0.30))
    tube(c, upper, ankle, 0.060, strut)
    mid = (upper[0] + (ankle[0] - upper[0]) * 0.52, upper[1] + (ankle[1] - upper[1]) * 0.52)
    tube(c, upper, mid, 0.090, mix(cream, metal, 0.12))
    # a teal band on the sleeve, drawn as a short fat tube segment
    t0, t1 = 0.36, 0.44
    p0 = (upper[0] + (ankle[0] - upper[0]) * t0, upper[1] + (ankle[1] - upper[1]) * t0)
    p1 = (upper[0] + (ankle[0] - upper[0]) * t1, upper[1] + (ankle[1] - upper[1]) * t1)
    w = c.window(min(p0[0], p1[0]) - 0.15, min(p0[1], p1[1]) - 0.15, max(p0[0], p1[0]) + 0.15, max(p0[1], p1[1]) + 0.15)
    _flat_cut_tube(w, p0, p1, 0.092, teal)

    ball(c, ankle[0], ankle[1], 0.085, mix(dark, metal, 0.45))
    for y in (upper[1], lower[1]):
        plate(c, sd_box(c, -0.12, y - 0.09, 0.10, y + 0.09, 0.03), mix(dark, metal, 0.4), bevel=0.03, height=0.01)
        ball(c, 0.03, y, 0.045, mix(metal, cream, 0.3), ao=0.3)


def _flat_cut_tube(c: Canvas, a: tuple[float, float], b: tuple[float, float], r: float, color) -> None:
    """Recolour a slice of an existing tube between a and b (square-cut ends, keeps the tube's normals)."""
    ax, ay = a
    ex, ey = b[0] - ax, b[1] - ay
    length = float(np.hypot(ex, ey))
    ex, ey = ex / length, ey / length
    along = (c.X - ax) * ex + (c.Y - ay) * ey
    across = np.abs((c.X - ax) * ey - (c.Y - ay) * ex)
    m = c.cov(np.maximum(np.maximum(-along, along - length), across - r)) * (c.alpha > 0)
    c.tint(m, color)


def draw_side_placeholder(c: Canvas) -> None:
    """Fallback for a side part that has a catalogue row but no drawing yet: a small cream pod on a bracket."""
    cream, metal = role("hull"), role("metal")
    _bracket(c, c.h * 0.5)
    b = lathe(c, c.w * 0.5, const(c.w * 0.5 - style.HULL_INSET), 0.06, c.h - 0.06, cream)
    band(c, b, c.h * 0.44, c.h * 0.56, role("trim"))
    ring(c, b, 0.06, 0.16, mix(cream, metal, 0.62))
    ring(c, b, c.h - 0.16, c.h - 0.06, mix(cream, metal, 0.62))


SIDE_DRAWERS = {
    "booster": draw_booster,
    "fin": draw_fin,
    "leg": draw_leg,
}
