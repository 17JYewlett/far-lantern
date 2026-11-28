"""Higher-level painters built on Canvas: the vocabulary every part is drawn with.

    lathe      a solid of revolution from a radius profile (tanks, pods, bells)
    tube       a round strut between two points
    plate      a flat shape with a bevelled edge (fins, brackets, beams)
    ball       a sphere or flattened dome
    mouth      the glowing opening of a nozzle
    band, seam, vseam, ring, rivets, dashes
               decorations that follow a lathe body around its curve

Profiles are callables `r(y)` taking an array of heights (cells) and returning
the radius at each. Angles around a body are in degrees: 0 faces the viewer,
+90 is the right-hand silhouette.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from . import style
from .canvas import Canvas, sd_ellipse, sd_segment

Profile = Callable[[np.ndarray], np.ndarray]


# ---------------------------------------------------------------------------
# Radius profiles
# ---------------------------------------------------------------------------
def const(r: float) -> Profile:
    """A straight cylinder."""
    return lambda y: np.full_like(y, r)


def piecewise(points: list[tuple[float, float]]) -> Profile:
    """Straight segments through (y, radius) points."""
    ys, rs = zip(*sorted(points))
    return lambda y: np.interp(y, ys, rs)


def dome(y_base: float, y_top: float, r_base: float, n: float = 2.3) -> Profile:
    """A superellipse cap from r_base at y_base to a point at y_top. n ~1.6 is pointy, ~2.5 is plump."""
    def profile(y: np.ndarray) -> np.ndarray:
        t = np.clip((y - y_base) / (y_top - y_base), 0.0, 1.0)
        return r_base * (1.0 - t ** n) ** (1.0 / n)
    return profile


def bell(y_throat: float, y_exit: float, r_throat: float, r_exit: float) -> Profile:
    """An engine bell: narrow at y_throat, flaring quickly then easing out to r_exit at y_exit (below)."""
    def profile(y: np.ndarray) -> np.ndarray:
        t = np.clip((y_throat - y) / (y_throat - y_exit), 0.0, 1.0)
        return r_throat + (r_exit - r_throat) * (2.0 * t - t * t)
    return profile


# ---------------------------------------------------------------------------
# Solids
# ---------------------------------------------------------------------------
@dataclass
class Body:
    """What `lathe` returns, so decorations can follow the same surface."""

    m: np.ndarray      # coverage of the body
    u: np.ndarray      # -1..1 across its width at each pixel
    cx: float          # axis position
    r: np.ndarray      # radius per row, shape (rows, 1)


def lathe(c: Canvas, cx: float, profile: Profile, y0: float, y1: float, color,
          rim_ao: float = style.RIM_AO, emissive=None) -> Body:
    """Paint a solid of revolution about the vertical line x = cx, between heights y0 and y1.

    The normal is that of the true 3D surface: a cylinder normal across the
    width, tilted up or down where the radius changes with height.
    """
    ys = c.Y[:, 0].astype(np.float64)
    r = np.maximum(np.asarray(profile(ys), np.float64), 0.0)
    slope = np.clip(np.gradient(r, ys), -4.0, 4.0) if len(ys) > 1 else np.zeros_like(r)
    r2 = r[:, None].astype(np.float32)
    s2 = slope[:, None].astype(np.float32)
    k = 1.0 / np.sqrt(1.0 + s2 * s2)
    dx = c.X - cx
    d = (np.abs(dx) - r2) * k
    d = np.maximum(d, np.maximum(y0 - c.Y, c.Y - y1))
    m = c.cov(d)
    u = np.clip(dx / np.maximum(r2, 1e-4), -1.0, 1.0)
    side = u * style.EDGE_NORMAL
    n = np.stack([side * k, -s2 * k * np.ones_like(side), np.sqrt(1.0 - side * side) * k], axis=-1)
    n[..., 2] = np.maximum(n[..., 2], style.MIN_NORMAL_Z)
    c.paint(m, color, normal=n, emissive=emissive)
    if rim_ao:
        c.occlude(m * np.abs(u) ** style.RIM_AO_POWER, rim_ao)
    return Body(m, u, cx, r2)


def tube(c: Canvas, a: tuple[float, float], b: tuple[float, float], r: float, color,
         roundness: float = 0.9, ao: float = 0.22) -> None:
    """A round strut from a to b with radius r (hemispherical ends).

    Only the pixels near the strut are touched, so trusses made of many tubes stay cheap on a big canvas.
    """
    reach = r + 2.0 * c.px
    c = c.window(min(a[0], b[0]) - reach, min(a[1], b[1]) - reach, max(a[0], b[0]) + reach, max(a[1], b[1]) + reach)
    if c.alpha.size == 0:
        return
    dist, dx, dy = sd_segment(c, a, b)
    m = c.cov(dist - r)
    ux, uy = dx / r, dy / r
    mag = np.maximum(np.hypot(ux, uy), 1e-6)
    lim = np.minimum(1.0, 1.0 / mag) * roundness
    ux, uy = ux * lim, uy * lim
    n = np.stack([ux, uy, np.sqrt(np.maximum(1.0 - ux * ux - uy * uy, 0.0))], axis=-1)
    c.paint(m, color, normal=n)
    c.occlude(m * np.clip(dist / r, 0.0, 1.0) ** 3, ao)


def plate(c: Canvas, d: np.ndarray, color, bevel: float = 0.035, height: float = 0.012,
          tilt: tuple[float, float] = (0.0, 0.0), edge_ao: float = 0.14) -> np.ndarray:
    """A flat shape from a signed distance d, with a chamfered edge.

    `tilt` leans the whole face (x, y components of the normal), which is what
    lets a fin catch the light differently on the two sides of the rocket.
    """
    m = c.cov(d)
    n = np.array([tilt[0], tilt[1], 1.0], np.float32)
    c.paint(m, color, normal=n / np.linalg.norm(n))
    bevel = max(bevel, 1.6 / c.ppm)
    t = np.clip(-d / bevel, 0.0, 1.0)
    c.emboss(height * t * t * (3.0 - 2.0 * t) * (m > 0))
    if edge_ao:
        c.occlude(m * (1.0 - t) ** 2, edge_ao)
    return m


def ball(c: Canvas, cx: float, cy: float, rx: float, color, ry: float | None = None,
         emissive=None, ao: float = style.RIM_AO, bulge: float = style.EDGE_NORMAL) -> np.ndarray:
    """A sphere (or an ellipsoid when ry is given). bulge < 1 flattens the shading toward a disc."""
    ry = rx if ry is None else ry
    ex, ey = (c.X - cx) / rx, (c.Y - cy) / ry
    rho = np.hypot(ex, ey)
    m = c.cov(sd_ellipse(c, cx, cy, rx, ry))
    lim = np.minimum(1.0, 1.0 / np.maximum(rho, 1e-6)) * bulge
    nx, ny = ex * lim, ey * lim
    n = np.stack([nx, ny, np.sqrt(np.maximum(1.0 - nx * nx - ny * ny, 0.0))], axis=-1)
    c.paint(m, color, normal=n, emissive=emissive)
    if ao:
        c.occlude(m * np.clip(rho, 0.0, 1.0) ** style.RIM_AO_POWER, ao)
    return m


def mouth(c: Canvas, cx: float, cy: float, rx: float, ry: float, rim_color, inner_color,
          glow_color, glow: float) -> None:
    """The open end of a nozzle seen from slightly below: a rim, a dark interior and a warm ember."""
    ex, ey = (c.X - cx) / rx, (c.Y - cy) / ry
    rho = np.hypot(ex, ey)
    d = sd_ellipse(c, cx, cy, rx, ry)
    rim_n = np.array([0.0, -0.45, 0.89], np.float32)
    c.paint(c.cov(d), rim_color, normal=rim_n)
    lip = max(0.16, 2.2 / (c.ppm * max(ry, 1e-3)))      # rim thickness as a fraction of the ellipse
    inner = c.cov(sd_ellipse(c, cx, cy, rx * (1.0 - lip * ry / rx), ry * (1.0 - lip)))
    fall = np.clip(1.0 - (rho / (1.0 - lip)) ** 2, 0.0, 1.0)
    ember = np.asarray(glow_color, np.float32) * (glow * (0.35 + 0.65 * fall))[..., None]
    c.paint(inner, inner_color, normal=np.array([0.0, -0.2, 0.98], np.float32), emissive=ember)


# ---------------------------------------------------------------------------
# Decorations that follow a lathe body
# ---------------------------------------------------------------------------
def band(c: Canvas, body: Body, y0: float, y1: float, color, strength: float = 1.0) -> np.ndarray:
    """A painted band around the body between two heights. Returns its coverage."""
    m = body.m * c.span_y(y0, y1) * strength
    c.tint(m, color)
    return m


def ring(c: Canvas, body: Body, y0: float, y1: float, color, raise_by: float = 0.012) -> np.ndarray:
    """A raised collar: a band that also stands proud of the surface and shadows its edges."""
    m = band(c, body, y0, y1, color)
    mid, half = (y0 + y1) * 0.5, max((y1 - y0) * 0.5, c.hair)
    t = np.clip(1.0 - np.abs(c.Y - mid) / half, 0.0, 1.0)
    c.emboss(raise_by * np.sqrt(t) * body.m)
    edge = np.exp(-((np.abs(c.Y - mid) - half) / c.hair) ** 2) * body.m
    c.occlude(edge, 0.22)
    return m


def seam(c: Canvas, body: Body, y: float, dark: float = 0.30, depth: float = 0.007) -> None:
    """A horizontal panel line: a thin dark groove."""
    g = np.exp(-((c.Y - y) / c.hair) ** 2) * body.m
    c.occlude(g, dark)
    c.emboss(-depth * g)


def vseam(c: Canvas, body: Body, deg: float, y0: float, y1: float, dark: float = 0.24, depth: float = 0.006) -> None:
    """A vertical panel line at an angle around the body (foreshortened toward the silhouette)."""
    phi = math.radians(deg)
    x = body.cx + body.r * math.sin(phi)
    w = c.hair * max(math.cos(phi), 0.45)
    g = np.exp(-((c.X - x) / w) ** 2) * body.m * c.span_y(y0, y1)
    c.occlude(g, dark)
    c.emboss(-depth * g)


def rivets(c: Canvas, body: Body, y: float, count: int, radius: float = 0.024, start_deg: float = -80.0,
           end_deg: float = 80.0) -> None:
    """A row of small domed rivets around the body. Skipped at low resolution."""
    if not c.detail or count < 1:
        return
    row = np.abs(c.Y[:, 0] - y) < radius * 2.5
    if not row.any():
        return
    X, Y = c.X[row], c.Y[row]
    r_row = body.r[row]
    bump = np.zeros_like(X)
    shade = np.zeros_like(X)
    for i in range(count):
        phi = math.radians(start_deg + (end_deg - start_deg) * (i + 0.5) / count)
        rx = radius * max(math.cos(phi), 0.3)
        q = np.hypot((X - (body.cx + r_row * math.sin(phi))) / rx, (Y - y) / radius)
        bump += np.clip(1.0 - q * q, 0.0, 1.0)
        shade += np.exp(-((q - 1.15) / 0.35) ** 2)
    c.bump[row] += bump * radius * 0.55 * body.m[row]
    c.ao[row] *= 1.0 - 0.10 * np.clip(shade, 0.0, 1.0) * body.m[row]


def dashes(c: Canvas, body: Body, y0: float, y1: float, color, count: int, duty: float = 0.55,
           phase: float = 0.0) -> np.ndarray:
    """A dashed band: `count` dashes around the visible half, narrowing toward the silhouette."""
    phi = np.arcsin(np.clip(body.u, -1.0, 1.0))
    t = (phi / math.pi + 0.5) * count + phase
    off = np.abs(t - np.floor(t) - 0.5) - duty * 0.5                 # in dash periods
    d = off * (math.pi / count) * body.r * np.maximum(np.cos(phi), 0.05)   # back to cells across the image
    m = body.m * c.span_y(y0, y1) * c.cov(d)
    c.tint(m, color)
    return m
