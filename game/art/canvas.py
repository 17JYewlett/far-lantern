"""A supersampled drawing surface that keeps colour, normals, glow and a detail height field.

All drawing is done in numpy with signed-distance shapes, in CELL coordinates:
x runs right from the part's left edge, y runs UP from the part's bottom edge
(the same sense as the build grid). The canvas is `SUPERSAMPLE` times larger
than the final sprite; `finish()` box-filters it down, which is what gives the
parts their clean anti-aliased edges.

Layers kept while painting:
    rgb       material colour, straight alpha
    alpha     coverage
    normal    surface normal of the big form (cylinder, sphere, flat plate)
    emissive  glow colour
    bump      a small height field for details (seams, bevels, rivets); its
              gradient is folded into the normal map by finish()
    ao        ambient-occlusion multiplier applied to the colour by finish()
"""
from __future__ import annotations

import numpy as np

from . import style
from .spriteset import Layers

FLAT = np.array([0.0, 0.0, 1.0], dtype=np.float32)


class Canvas:
    """Painting target for one part. See the module docstring for conventions."""

    def __init__(self, w: float, h: float, ppm: int, pad_px: int = 0, ss: int = style.SUPERSAMPLE) -> None:
        """A canvas for a part of w by h cells at ppm pixels per cell, with pad_px final pixels of margin."""
        self.w, self.h = float(w), float(h)
        self.ppm, self.ss, self.pad_px = int(ppm), int(ss), int(pad_px)
        self.scale = float(self.ppm * self.ss)          # canvas pixels per cell
        self.px = 1.0 / self.scale                      # size of one canvas pixel, in cells
        self.hair = max(0.02, style.MIN_HAIRLINE_PX / self.ppm)   # thinnest sensible line, in cells
        self.detail = self.ppm >= style.DETAIL_PPM      # whether rivet-sized details are worth drawing
        self.pad = self.pad_px / self.ppm               # margin in cells
        cols = (int(round(self.w * self.ppm)) + 2 * self.pad_px) * self.ss
        rows = (int(round(self.h * self.ppm)) + 2 * self.pad_px) * self.ss
        xs = (np.arange(cols, dtype=np.float32) + 0.5) * self.px - self.pad
        ys = (self.h + self.pad) - (np.arange(rows, dtype=np.float32) + 0.5) * self.px
        self.X, self.Y = np.meshgrid(xs, ys)
        self.rgb = np.zeros((rows, cols, 3), np.float32)
        self.alpha = np.zeros((rows, cols), np.float32)
        self.normal = np.zeros((rows, cols, 3), np.float32)
        self.normal[..., 2] = 1.0
        self.emissive = np.zeros((rows, cols, 3), np.float32)
        self.bump = np.zeros((rows, cols), np.float32)
        self.ao = np.ones((rows, cols), np.float32)

    # ------------------------------------------------------------------ views
    def window(self, x0: float, y0: float, x1: float, y1: float) -> "Canvas":
        """A sub-canvas sharing this canvas's pixels, covering the cell rectangle (x0, y0)-(x1, y1).

        Painting a small feature through a window costs time proportional to
        the window, not the whole canvas. Coordinates stay the same.
        """
        rows, cols = self.alpha.shape
        c0 = int(np.clip(np.floor((x0 + self.pad) * self.scale), 0, cols))
        c1 = int(np.clip(np.ceil((x1 + self.pad) * self.scale), 0, cols))
        r0 = int(np.clip(np.floor((self.h + self.pad - y1) * self.scale), 0, rows))
        r1 = int(np.clip(np.ceil((self.h + self.pad - y0) * self.scale), 0, rows))
        sub = Canvas.__new__(Canvas)
        sub.__dict__.update(self.__dict__)
        s = (slice(r0, r1), slice(c0, c1))
        for name in ("X", "Y", "rgb", "alpha", "normal", "emissive", "bump", "ao"):
            setattr(sub, name, getattr(self, name)[s])
        return sub

    # ------------------------------------------------------------ coverage
    def cov(self, d: np.ndarray, soft: float = 1.0) -> np.ndarray:
        """Anti-aliased coverage (0..1) from a signed distance in cells (negative = inside)."""
        return np.clip(0.5 - d / (self.px * soft), 0.0, 1.0)

    def span_y(self, y0: float, y1: float) -> np.ndarray:
        """Coverage of the horizontal band y0 <= y <= y1."""
        return self.cov(np.maximum(y0 - self.Y, self.Y - y1))

    def span_x(self, x0: float, x1: float) -> np.ndarray:
        """Coverage of the vertical band x0 <= x <= x1."""
        return self.cov(np.maximum(x0 - self.X, self.X - x1))

    # ------------------------------------------------------------- painting
    def paint(self, m: np.ndarray, color, normal=None, emissive=None) -> None:
        """Lay a new opaque surface over what is there, with coverage m.

        Resets the detail height field, the occlusion and the glow underneath it.
        """
        keep = self.alpha * (1.0 - m)
        out = m + keep
        inv = 1.0 / np.maximum(out, 1e-6)
        wn, wk = (m * inv)[..., None], (keep * inv)[..., None]
        self.rgb[...] = np.asarray(color, np.float32) * wn + self.rgb * wk
        self.normal[...] = (FLAT if normal is None else normal) * wn + self.normal * wk
        glow = 0.0 if emissive is None else np.asarray(emissive, np.float32)
        self.emissive[...] = glow * wn + self.emissive * wk
        self.bump *= 1.0 - m
        self.ao[...] = self.ao * (1.0 - m) + m
        self.alpha[...] = out

    def tint(self, m: np.ndarray, color) -> None:
        """Recolour the existing surface (stripes, bands). Alpha and normals are untouched."""
        self.rgb += (np.asarray(color, np.float32) - self.rgb) * m[..., None]

    def occlude(self, m: np.ndarray, strength: float) -> None:
        """Darken by `strength` where m is 1 (baked ambient occlusion)."""
        self.ao *= 1.0 - strength * m

    def glow(self, m: np.ndarray, color) -> None:
        """Set the emissive colour where m is 1."""
        self.emissive += (np.asarray(color, np.float32) - self.emissive) * m[..., None]

    def emboss(self, height: np.ndarray) -> None:
        """Add to the detail height field (cells; positive is toward the viewer)."""
        self.bump += height

    def erase(self, m: np.ndarray) -> None:
        """Cut a hole."""
        self.alpha *= 1.0 - m

    # ----------------------------------------------------------------- bake
    def finish(self) -> Layers:
        """Fold details into the normals, apply occlusion and box-filter down to final resolution."""
        n = self.normal
        if np.any(self.bump):
            d_down, d_right = np.gradient(self.bump, self.px)
            lim = style.BUMP_SLOPE_MAX
            n = n.copy()
            n[..., 0] -= np.clip(d_right * style.BUMP_STRENGTH, -lim, lim)
            n[..., 1] += np.clip(d_down * style.BUMP_STRENGTH, -lim, lim)   # rows run down, +y is up
        n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)

        a = self.alpha
        w = a[..., None]
        alpha = _down(a, self.ss)
        inv = 1.0 / np.maximum(alpha, 1e-6)[..., None]
        rgb = _down(self.rgb * self.ao[..., None] * w, self.ss) * inv
        emissive = _down(self.emissive * w, self.ss) * inv
        layers = Layers(rgb, alpha, _down(n * w, self.ss), emissive)
        layers.renormalise()
        return layers


def _down(a: np.ndarray, ss: int) -> np.ndarray:
    """Box-filter an array down by an integer factor.

    The sum of the ss * ss strided slices, scaled once: the same box filter as
    ``reshape(...).mean(axis=(1, 3))`` to float rounding, about 2.5 times faster
    (it is a good part of every part, pad and base bake)."""
    if ss == 1:
        return a.astype(np.float32)
    rows, cols = a.shape[0] // ss, a.shape[1] // ss
    b = a.reshape(rows, ss, cols, ss, *a.shape[2:])
    out = np.zeros((rows, cols) + a.shape[2:], np.float32)
    for i in range(ss):
        for j in range(ss):
            out += b[:, i, :, j]
    out *= np.float32(1.0 / (ss * ss))
    return out


# ---------------------------------------------------------------------------
# Signed-distance shapes. All return distance in cells, negative inside.
# ---------------------------------------------------------------------------
def sd_circle(c: Canvas, cx: float, cy: float, r: float) -> np.ndarray:
    """Circle."""
    return np.hypot(c.X - cx, c.Y - cy) - r


def sd_ellipse(c: Canvas, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    """Ellipse (first-order approximation; exact enough for anti-aliasing)."""
    ex, ey = (c.X - cx) / rx, (c.Y - cy) / ry
    rho = np.hypot(ex, ey)
    grad = np.hypot(ex / rx, ey / ry)
    return (rho - 1.0) * rho / np.maximum(grad, 1e-6)


def sd_box(c: Canvas, x0: float, y0: float, x1: float, y1: float, r: float = 0.0) -> np.ndarray:
    """Axis-aligned rectangle with corner radius r."""
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    qx = np.abs(c.X - cx) - ((x1 - x0) * 0.5 - r)
    qy = np.abs(c.Y - cy) - ((y1 - y0) * 0.5 - r)
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - r


def sd_segment(c: Canvas, a: tuple[float, float], b: tuple[float, float]):
    """Distance to the segment a-b, plus the offset vector (dx, dy) from the nearest point on it."""
    pax, pay = c.X - a[0], c.Y - a[1]
    bax, bay = b[0] - a[0], b[1] - a[1]
    t = np.clip((pax * bax + pay * bay) / max(bax * bax + bay * bay, 1e-9), 0.0, 1.0)
    dx, dy = pax - bax * t, pay - bay * t
    return np.hypot(dx, dy), dx, dy


def sd_polygon(c: Canvas, pts: list[tuple[float, float]], r: float = 0.0) -> np.ndarray:
    """Simple polygon (any winding), optionally grown by r for rounded corners."""
    px, py = c.X, c.Y
    d2 = np.full(px.shape, np.inf, np.float32)
    inside = np.zeros(px.shape, bool)
    j = len(pts) - 1
    for i in range(len(pts)):
        vix, viy = pts[i]
        vjx, vjy = pts[j]
        ex, ey = vjx - vix, vjy - viy
        wx, wy = px - vix, py - viy
        t = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-9), 0.0, 1.0)
        bx, by = wx - ex * t, wy - ey * t
        d2 = np.minimum(d2, bx * bx + by * by)
        c1, c2, c3 = py >= viy, py < vjy, ex * wy > ey * wx
        inside ^= (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        j = i
    return np.where(inside, -1.0, 1.0) * np.sqrt(d2) - r
