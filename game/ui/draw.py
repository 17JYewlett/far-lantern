"""Bake-time drawing: pixel rasterisers for the kit, and the older distance-field Canvas.

The interface is pixel art on one grid (``game/ui/kit.py``). The pixel
helpers at the bottom of this file draw at LOGICAL resolution, every pixel on
or off (no antialiasing), and ``upscale`` turns a logical Surface into screen
pixels with nearest-neighbour; ``line_k`` draws a logical line straight onto a
screen-sized Surface.

``Canvas`` is the first mockup's shape baker (numpy distance fields). It stays
for the widgets not yet redrawn, restyled to Sprue and Decals: ``glass`` is a
flat opaque decal with a hard 1 px edge, ``shadow`` draws nothing and
``vgrad`` is a flat colour, so nothing it bakes has a soft shadow or a
gradient.

A "distance field" here is a float array the size of the canvas holding, for
every pixel centre, the distance in pixels to a shape's edge (negative inside).
``cov(d)`` turns that into coverage. Fields combine with ``np.minimum``
(union) and ``np.maximum`` (intersection).
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
import pygame

from game import theme

RGB = tuple[int, int, int]


def cov(d: np.ndarray) -> np.ndarray:
    """Anti-aliased coverage (0..1) of a distance field."""
    return np.clip(0.5 - d, 0.0, 1.0)


def band(d: np.ndarray, width: float) -> np.ndarray:
    """Coverage of a stroke of the given width lying just inside the edge."""
    return np.clip(0.5 - (np.abs(d + width * 0.5) - width * 0.5), 0.0, 1.0)


def smooth(t: np.ndarray) -> np.ndarray:
    """Smoothstep of an array already scaled to 0..1."""
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smooth_union(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Union of two distance fields with the inside corners rounded by about k
    pixels (how the attitude dial melts into the bar under it)."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


class Canvas:
    """A premultiplied float RGBA canvas for drawing shapes once."""

    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = max(1, int(w)), max(1, int(h))
        ys, xs = np.mgrid[0:self.h, 0:self.w]
        self.x = xs.astype(np.float32) + 0.5
        self.y = ys.astype(np.float32) + 0.5
        self.rgb = np.zeros((self.h, self.w, 3), np.float32)   # premultiplied 0..255
        self.a = np.zeros((self.h, self.w), np.float32)        # 0..1

    # -- distance fields ------------------------------------------------------
    def round_rect(self, x: float, y: float, w: float, h: float, r: float) -> np.ndarray:
        r = min(r, w * 0.5, h * 0.5)
        qx = np.abs(self.x - (x + w * 0.5)) - (w * 0.5 - r)
        qy = np.abs(self.y - (y + h * 0.5)) - (h * 0.5 - r)
        outside = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0))
        return outside + np.minimum(np.maximum(qx, qy), 0.0) - r

    def circle(self, cx: float, cy: float, r: float) -> np.ndarray:
        return np.hypot(self.x - cx, self.y - cy) - r

    def segment(self, x0: float, y0: float, x1: float, y1: float, r: float = 0.0) -> np.ndarray:
        """Distance to a line segment; with r > 0 it is a capsule."""
        px, py = self.x - x0, self.y - y0
        dx, dy = x1 - x0, y1 - y0
        ll = dx * dx + dy * dy
        t = np.clip((px * dx + py * dy) / ll, 0.0, 1.0) if ll > 1e-9 else 0.0
        return np.hypot(px - t * dx, py - t * dy) - r

    def convex(self, points: Sequence[tuple[float, float]]) -> np.ndarray:
        """Distance field of a convex polygon (exact inside, close enough outside)."""
        pts = [(float(px), float(py)) for px, py in points]
        area = 0.0
        for i, (ax, ay) in enumerate(pts):
            bx, by = pts[(i + 1) % len(pts)]
            area += ax * by - bx * ay
        sign = 1.0 if area > 0 else -1.0
        d = np.full((self.h, self.w), -1e9, np.float32)
        for i, (ax, ay) in enumerate(pts):
            bx, by = pts[(i + 1) % len(pts)]
            ex, ey = bx - ax, by - ay
            ln = math.hypot(ex, ey) or 1.0
            nx, ny = ey / ln * sign, -ex / ln * sign
            d = np.maximum(d, (self.x - ax) * nx + (self.y - ay) * ny)
        return d

    # -- painting ---------------------------------------------------------------
    def fill(self, coverage: np.ndarray, color, alpha: float = 1.0) -> None:
        """Composite a colour over the canvas through a coverage mask.

        color is an RGB tuple (0..255) or an (h, w, 3) array for gradients.
        """
        a = np.clip(coverage, 0.0, 1.0)
        if alpha != 1.0:
            a = a * alpha
        # only touch the bounding box of the shape: most fills are small marks
        # on a big canvas, and this keeps bake times (and load hitches) short
        rows = np.flatnonzero(a.max(axis=1) > 0.0)
        if rows.size == 0:
            return
        cols = np.flatnonzero(a.max(axis=0) > 0.0)
        y0, y1, x0, x1 = int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1
        a = a[y0:y1, x0:x1]
        col = np.asarray(color, np.float32)
        if col.ndim == 3:
            col = col[y0:y1, x0:x1]
        inv = 1.0 - a
        # one channel at a time: several times faster than broadcasting (h, w, 1)
        for k in range(3):
            ch = self.rgb[y0:y1, x0:x1, k]
            ch *= inv
            ch += a * (col[..., k] if col.ndim == 3 else float(col[k]))
        al = self.a[y0:y1, x0:x1]
        al *= inv
        al += a

    def erase(self, coverage: np.ndarray) -> None:
        """Cut a hole (multiply what is there by 1 - coverage)."""
        k = 1.0 - np.clip(coverage, 0.0, 1.0)
        for ch in range(3):
            self.rgb[..., ch] *= k
        self.a *= k

    def vgrad(self, top: RGB, bottom: RGB, y0: float, y1: float) -> np.ndarray:
        """A colour array for ``fill``. Sprue and Decals has no gradients: it is
        flat, the colour half way between top and bottom."""
        flat = (np.asarray(top, np.float32) + np.asarray(bottom, np.float32)) * 0.5
        return np.broadcast_to(flat, (self.h, self.w, 3)).copy()

    def shadow(self, d: np.ndarray, strength: float = 0.30, dy: int = 5, blur: float = 14.0,
               color: RGB | None = None) -> None:
        """No soft shadows in this world: kept so older callers still run."""
        return None

    def glass(self, d: np.ndarray, fill=None, edge=None, *, shadow: float = 0.30,
              sheen: float = 0.10, edge_width: float = 1.0) -> None:
        """The standard panel, restyled as a flat opaque decal with a hard edge.
        ``shadow`` and ``sheen`` are accepted and ignored."""
        th = theme.ACTIVE
        fill = fill if fill is not None else th.ui_panel
        edge = edge if edge is not None else th.ui_panel_edge
        inside = (d < 0.0).astype(np.float32)
        self.fill(inside, fill[:3])
        rim = ((d < 0.0) & (d >= -max(1.0, round(edge_width)))).astype(np.float32)
        self.fill(rim, edge[:3])

    def glow(self, cx: float, cy: float, radius: float, color: RGB, alpha: float = 1.0) -> None:
        """Soft round glow that fades to nothing at radius."""
        d = np.hypot(self.x - cx, self.y - cy) / max(1e-6, radius)
        self.fill(np.clip(1.0 - d, 0.0, 1.0) ** 2 * alpha, color)

    # -- output ---------------------------------------------------------------
    def surface(self) -> pygame.Surface:
        """Convert to a straight-alpha SRCALPHA Surface in pygame's native layout."""
        a = np.clip(self.a, 0.0, 1.0)
        inv = np.where(a > 1e-4, 1.0 / np.maximum(a, 1e-4), 0.0).astype(np.float32)
        surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        px = pygame.surfarray.pixels3d(surf)
        for k in range(3):
            px[:, :, k] = np.clip(self.rgb[..., k] * inv + 0.5, 0.0, 255.0).astype(np.uint8).T
        del px
        pa = pygame.surfarray.pixels_alpha(surf)
        pa[:] = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8).T
        del pa
        return surf


def rotate_points(points: Sequence[tuple[float, float]], angle: float,
                  origin: tuple[float, float] = (0.0, 0.0)) -> list[tuple[float, float]]:
    """Rotate screen-space points by a counter-clockwise angle (radians, as seen
    on screen where +y is down) and translate them to origin."""
    c, s = math.cos(angle), math.sin(angle)
    ox, oy = origin
    return [(ox + px * c + py * s, oy - px * s + py * c) for px, py in points]


def tint_alpha(surf: pygame.Surface, alpha: float) -> pygame.Surface:
    """Copy of a straight-alpha Surface with its opacity multiplied (0..1)."""
    out = surf.copy()
    a = max(0, min(255, int(round(alpha * 255))))
    out.fill((255, 255, 255, a), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def blit_alpha(dest: pygame.Surface, surf: pygame.Surface, pos: tuple[int, int], alpha: float) -> None:
    """Blit a baked Surface at a fractional opacity without mutating it for
    the opaque case. alpha is 0..1."""
    if alpha <= 0.004:
        return
    if alpha >= 0.996:
        dest.blit(surf, pos)
        return
    surf.set_alpha(int(alpha * 255))
    dest.blit(surf, pos)
    surf.set_alpha(255)      # NOT None: None would switch per-pixel blending off for good


# --------------------------------------------------------------------------
# Pixel rasterisers: logical resolution, every pixel on or off
# --------------------------------------------------------------------------
def blank(w: int, h: int) -> pygame.Surface:
    """A transparent logical Surface."""
    return pygame.Surface((max(1, int(w)), max(1, int(h))), pygame.SRCALPHA)


def upscale(surf: pygame.Surface, k: int) -> pygame.Surface:
    """Logical Surface -> screen pixels, k x k per pixel, nearest-neighbour."""
    return surf if k == 1 else pygame.transform.scale_by(surf, int(k))


def paint(surf: pygame.Surface, mask: np.ndarray, color, x: int = 0, y: int = 0) -> None:
    """Set every pixel where the (h, w) boolean mask is True to an opaque colour,
    with the mask's top-left at (x, y). Clipped to the Surface."""
    sw, sh = surf.get_size()
    mh, mw = mask.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(sw, x + mw), min(sh, y + mh)
    if x1 <= x0 or y1 <= y0:
        return
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x].T
    rgb = pygame.surfarray.pixels3d(surf)
    for i in range(3):
        rgb[x0:x1, y0:y1, i][m] = int(color[i])
    del rgb
    a = pygame.surfarray.pixels_alpha(surf)
    a[x0:x1, y0:y1][m] = 255
    del a


def clear(surf: pygame.Surface, mask: np.ndarray, x: int = 0, y: int = 0) -> None:
    """Make every pixel under the mask fully transparent."""
    mh, mw = mask.shape
    a = pygame.surfarray.pixels_alpha(surf)
    sw, sh = surf.get_size()
    x0, y0, x1, y1 = max(0, x), max(0, y), min(sw, x + mw), min(sh, y + mh)
    if x1 > x0 and y1 > y0:
        a[x0:x1, y0:y1][mask[y0 - y:y1 - y, x0 - x:x1 - x].T] = 0
    del a


def poly_mask(w: int, h: int, pts: Sequence[tuple[float, float]]) -> np.ndarray:
    """(h, w) mask of the pixels whose centres are inside the polygon (even-odd rule)."""
    ys, xs = np.mgrid[0:h, 0:w]
    px, py = xs + 0.5, ys + 0.5
    inside = np.zeros((h, w), bool)
    n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if y0 == y1:
            continue
        cross = ((y0 <= py) & (py < y1)) | ((y1 <= py) & (py < y0))
        inside ^= cross & (px < x0 + (py - y0) * (x1 - x0) / (y1 - y0))
    return inside


def disc_mask(d: int) -> np.ndarray:
    """(d, d) mask of a filled pixel circle of diameter d (the classic pixel-art shape)."""
    c = d / 2.0
    ys, xs = np.mgrid[0:d, 0:d]
    return (xs + 0.5 - c) ** 2 + (ys + 0.5 - c) ** 2 <= c * c


def ring_mask(d: int, width: int = 1) -> np.ndarray:
    """(d, d) mask of a pixel ring: the disc minus the disc ``width`` pixels inside it."""
    outer = disc_mask(d)
    inner = np.zeros_like(outer)
    if d - 2 * width > 0:
        inner[width:d - width, width:d - width] = disc_mask(d - 2 * width)
    return outer & ~inner


def line_points(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """Bresenham's line, both ends included."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err, out = dx + dy, []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def line_k(dest: pygame.Surface, x0: int, y0: int, x1: int, y1: int, color, k: int,
           dash: int = 0, gap: int = 0, phase: int = 0) -> None:
    """A one-logical-pixel line drawn straight onto a screen Surface (each pixel
    is a k x k square). ``dash`` > 0 makes it dashed: dash pixels on, gap off,
    starting ``phase`` pixels into the pattern."""
    col = tuple(int(c) for c in color[:3])
    period = dash + gap
    fill = dest.fill
    for i, (x, y) in enumerate(line_points(x0, y0, x1, y1)):
        if dash > 0 and (i + phase) % period >= dash:
            continue
        fill(col, (x * k, y * k, k, k))
