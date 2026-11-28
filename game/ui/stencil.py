"""Stencil glyphs drawn in code: the face of big numbers and titles.

Each glyph is built on the pixel grid from a few strokes (stems, bars, 1:1
and 2:1 diagonals), then given stencil bridges where a counter would
otherwise fall out of the plate (the two halves of 0, the apex of A, the gap
between the stem and the bowl of B, D, P, R), chamfered outer corners and,
at the big size, filled inner corners. No antialiasing: every pixel is on or
off.

    surf = stencil.render("05:42", 24, theme.ACTIVE.ink)    # a logical-resolution Surface
    w = stencil.width("05:42", 24)

Heights (logical pixels) are the keys of ``METRICS``; 10 sits beside the
pixel face's capitals, 16 is a readout, 24 is the clock. Digits are tabular
(one width per height), so a running clock never shifts. Lower case is drawn
as capitals; anything outside the set is a blank of one digit width.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass

import numpy as np
import pygame

CHARSET = "0123456789:.-%+/ABCDEFGHIJKLMNOPQRSTUVWXYZ "


@dataclass(frozen=True)
class Metrics:
    w: int          # width of a digit and of most capitals
    s: int          # stem width (vertical strokes)
    b: int          # bar height (horizontal strokes)
    gap: int        # stencil bridge
    c: int          # outer corner chamfer
    ic: int         # inner corner fill (0 = square counters)
    track: int      # space between glyphs


# Height -> metrics. Stems a little heavier than bars, bridges about half a stem.
METRICS: dict[int, Metrics] = {
    10: Metrics(w=7, s=2, b=2, gap=1, c=1, ic=0, track=1),
    16: Metrics(w=11, s=3, b=2, gap=1, c=1, ic=1, track=2),
    24: Metrics(w=16, s=4, b=3, gap=2, c=2, ic=1, track=3),
}
HEIGHTS = tuple(sorted(METRICS))
SMALL, MEDIUM, LARGE = HEIGHTS

_CACHE_MAX = 400
_masks: dict[tuple[str, int], np.ndarray] = {}
_text_cache: "OrderedDict[tuple, pygame.Surface]" = OrderedDict()


class _G:
    """A glyph under construction: a boolean (h, w) array and the stroke grid."""

    def __init__(self, h: int, m: Metrics, w: int | None = None) -> None:
        self.H, self.m = h, m
        self.W = w if w is not None else m.w
        self.s, self.b, self.gap = m.s, m.b, m.gap
        self.a = np.zeros((h, self.W), bool)
        self.m0 = (h - m.b) // 2                 # top of the middle bar
        self.m1 = self.m0 + m.b
        self.sx0 = (self.W - m.gap) // 2         # the centre bridge
        self.sx1 = self.sx0 + m.gap

    # strokes ----------------------------------------------------------------
    def r(self, x0: int, y0: int, x1: int, y1: int, on: bool = True) -> "_G":
        self.a[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = on
        return self

    def cut(self, x0: int, y0: int, x1: int, y1: int) -> "_G":
        return self.r(x0, y0, x1, y1, False)

    def poly(self, pts, on: bool = True) -> "_G":
        """Fill (or clear) every pixel whose centre is inside the polygon."""
        ys, xs = np.mgrid[0:self.H, 0:self.W]
        px, py = xs + 0.5, ys + 0.5
        inside = np.zeros(self.a.shape, bool)
        n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            if y0 == y1:
                continue
            cross = ((y0 <= py) & (py < y1)) | ((y1 <= py) & (py < y0))
            xi = x0 + (py - y0) * (x1 - x0) / (y1 - y0)
            inside ^= cross & (px < xi)
        self.a[inside] = on
        return self

    def diag(self, x0: int, y0: int, x1: int, y1: int, t: int | None = None) -> "_G":
        """A stroke from row y0 to row y1 with constant horizontal thickness t,
        its left edge running from x0 to x1 (each row gets exactly t pixels)."""
        t = self.s if t is None else t
        return self.poly([(x0, y0), (x0 + t, y0), (x1 + t, y1), (x1, y1)])

    # corners ----------------------------------------------------------------
    def corner(self, x: int, y: int, sx: int, sy: int, n: int, on: bool = False) -> "_G":
        """Clear (or fill) the n-step triangle at grid corner (x, y); (sx, sy) points into it."""
        for i in range(n):
            row = y + i if sy > 0 else y - 1 - i
            if 0 <= row < self.H:
                span = n - i
                lo, hi = (x, x + span) if sx > 0 else (x - span, x)
                self.a[row, max(0, lo):max(0, hi)] = on
        return self

    def round(self, which: str = "tl tr bl br", n: int | None = None) -> "_G":
        n = self.m.c if n is None else n
        W, H = self.W, self.H
        spots = {"tl": (0, 0, 1, 1), "tr": (W, 0, -1, 1), "bl": (0, H, 1, -1), "br": (W, H, -1, -1)}
        for k in which.split():
            self.corner(*spots[k], n)
        return self

    def inner(self, x: int, y: int, sx: int, sy: int) -> "_G":
        """Soften a counter's inner corner at the big sizes."""
        return self.corner(x, y, sx, sy, self.m.ic, on=True) if self.m.ic else self

    # common shapes ------------------------------------------------------------
    def box(self) -> "_G":
        W, H, s, b = self.W, self.H, self.s, self.b
        self.r(0, 0, s, H).r(W - s, 0, W, H).r(0, 0, W, b).r(0, H - b, W, H)
        return self.inner(s, b, 1, 1).inner(W - s, b, -1, 1).inner(s, H - b, 1, -1).inner(W - s, H - b, -1, -1)

    def bridge(self, y0: int, y1: int, x0: int | None = None) -> "_G":
        x0 = self.sx0 if x0 is None else x0
        return self.cut(x0, y0, x0 + self.gap, y1)

    def top_bridge(self) -> "_G":
        return self.bridge(0, self.b)

    def bottom_bridge(self) -> "_G":
        return self.bridge(self.H - self.b, self.H)

    def stem_bridge(self) -> "_G":
        """Separate the left stem from everything to its right (B, D, P, R, K)."""
        return self.cut(self.s, 0, self.s + self.gap, self.H)

    def waist(self, side: str = "lr") -> "_G":
        """Pinch the outside of the middle bar: two bowls instead of one box."""
        if self.s >= 3:
            if "l" in side:
                self.corner(0, self.m0, 1, -1, 1).corner(0, self.m1, 1, 1, 1).cut(0, self.m0, 1, self.m1)
            if "r" in side:
                self.corner(self.W, self.m0, -1, -1, 1).corner(self.W, self.m1, -1, 1, 1).cut(self.W - 1, self.m0, self.W, self.m1)
        return self


# --------------------------------------------------------------------------
# The glyphs. Each takes a _G and draws on it; widths other than m.w are in _width().
# --------------------------------------------------------------------------
def _digit_one(g: _G) -> None:
    """A stem a little right of centre and a 45-degree flag hanging off its top."""
    x0 = (g.W - g.s) // 2 + (1 if g.s >= 3 else 0)
    g.r(x0, 0, x0 + g.s, g.H)
    for j in range(min(x0, g.s)):
        t = g.b + 1 if g.s >= 3 else g.b - j
        g.r(x0 - 1 - j, j + 1, x0 - j, j + 1 + t)


def _seven(g: _G) -> None:
    W, H, s, b = g.W, g.H, g.s, g.b
    dx = (H - g.m0) // 2
    g.r(0, 0, W, b).r(W - s, 0, W, g.m0).diag(W - s, g.m0, W - s - dx, H).round("tl").inner(W - s, b, -1, 1)


def _six(g: _G) -> None:
    W, H, s, b = g.W, g.H, g.s, g.b
    g.r(0, 0, W, b).r(0, 0, s, H).r(0, g.m0, W, g.m1).r(W - s, g.m0, W, H).r(0, H - b, W, H)
    g.round().corner(W, g.m0, -1, 1, g.m.c).bottom_bridge()
    g.inner(s, g.m1, 1, 1).inner(W - s, g.m1, -1, 1).inner(s, H - b, 1, -1).inner(W - s, H - b, -1, -1)


def _two(g: _G) -> None:
    W, H, s, b = g.W, g.H, g.s, g.b
    g.r(0, 0, W, b).r(W - s, 0, W, g.m1).r(0, g.m0, W, g.m1).r(0, g.m0, s, H).r(0, H - b, W, H)
    g.round("tl tr").corner(W, g.m1, -1, -1, g.m.c).corner(0, g.m0, 1, 1, g.m.c).inner(W - s, b, -1, 1).inner(s, g.m1, 1, 1)


def _three(g: _G) -> None:
    W, H, s, b = g.W, g.H, g.s, g.b
    g.r(0, 0, W, b).r(W - s, 0, W, H).r(s, g.m0, W, g.m1).r(0, H - b, W, H)
    g.round("tr br").waist("r").inner(W - s, b, -1, 1).inner(W - s, H - b, -1, -1)


def _five(g: _G) -> None:
    W, H, s, b = g.W, g.H, g.s, g.b
    g.r(0, 0, W, b).r(0, 0, s, g.m1).r(0, g.m0, W, g.m1).r(W - s, g.m0, W, H).r(0, H - b, W, H)
    g.round("br bl").corner(W, g.m0, -1, 1, g.m.c).inner(W - s, g.m1, -1, 1).inner(W - s, H - b, -1, -1)


def _four(g: _G) -> None:
    """A closed four: a 2:1 diagonal from the top of the stem to the bar, the
    counter bridged through the bar beside the stem."""
    W, H, s, b = g.W, g.H, g.s, g.b
    y0 = (H * 5 // 8) & ~1
    sx = W - s - (2 if s >= 4 else 1)
    foot = sx - y0 // 2
    t = s - 1 if s >= 3 else s
    g.r(sx, 0, sx + s, H).diag(sx, 0, foot, y0, t=t).r(max(0, foot - 1), y0, W, y0 + b)
    g.cut(sx - g.gap, y0, sx, y0 + b)


def _letter_k(g: _G) -> None:
    """A stem, and arms that meet beside it without touching it (a stencil K)."""
    W, H, s = g.W, g.H, g.s
    x, half = s + g.gap, (H + 1) // 2
    g.r(0, 0, s, H).diag(W - s, 0, x, half).diag(x, H - half, W - s, H)


def _letter_m(g: _G) -> None:
    """Two stems and a V that reaches half way down (one-pixel steps at the small size)."""
    W, H, s = g.W, g.H, g.s
    g.r(0, 0, s, H).r(W - s, 0, W, H)
    if s < 3:
        cx = W // 2
        for y, (a, b) in enumerate(((s, s + 1), (s, s + 2), (cx - 1, cx + 2), (cx, cx + 1))):
            g.r(a, y + 1, b, y + 2).r(W - b, y + 1, W - a, y + 2)
        return
    cx = (W - s) // 2
    g.diag(s, 0, cx, H // 2).diag(W - 2 * s, 0, cx, H // 2).round("tl tr")


def _letter_n(g: _G) -> None:
    W, H, s = g.W, g.H, g.s
    g.r(0, 0, s, H).r(W - s, 0, W, H).diag(0, 0, W - s, H)


def _letter_v(g: _G) -> None:
    W, H, s = g.W, g.H, g.s
    cx = (W - s) // 2
    top = H - 2 * cx
    g.r(0, 0, s, top).r(W - s, 0, W, top).diag(0, top, cx, H).diag(W - s, top, cx, H)


def _letter_w(g: _G) -> None:
    _letter_m(g)
    g.a = g.a[::-1].copy()


def _letter_x(g: _G) -> None:
    W, H, s = g.W, g.H, g.s
    g.diag(0, 0, W - s, H).diag(W - s, 0, 0, H)


def _letter_y(g: _G) -> None:
    W, H, s = g.W, g.H, g.s
    cx = (W - s) // 2
    fork = 2 * cx if H >= 16 else cx + 2
    g.diag(0, 0, cx, fork).diag(W - s, 0, cx, fork).r(cx, fork - 1, cx + s, H)


def _letter_z(g: _G) -> None:
    W, H, s, b = g.W, g.H, g.s, g.b
    g.r(0, 0, W, b).r(0, H - b, W, H).diag(W - s, b, 0, H - b)


def _slash(g: _G) -> None:
    g.diag(g.W - g.s, 0, 0, g.H)


def _percent(g: _G) -> None:
    W, H, s = g.W, g.H, g.s
    d = max(2, s)
    g.r(0, 0, d, d).r(W - d, H - d, W, H).diag(W - s, 0, 0, H)


_GLYPHS = {
    "0": lambda g: g.box().round().top_bridge().bottom_bridge(),
    "1": _digit_one,
    "2": _two,
    "3": _three,
    "4": _four,
    "5": _five,
    "6": _six,
    "7": _seven,
    "8": lambda g: g.box().r(0, g.m0, g.W, g.m1).round().waist().top_bridge().bottom_bridge(),
    "9": lambda g: (_six(g), setattr(g, "a", g.a[::-1, ::-1].copy())),
    ":": lambda g: g.r(0, g.b + (g.m0 - g.b - g.s) // 2, g.W, g.b + (g.m0 - g.b - g.s) // 2 + g.s)
                    .r(0, g.H - g.b - (g.H - g.b - g.m1 - g.s) // 2 - g.s, g.W, g.H - g.b - (g.H - g.b - g.m1 - g.s) // 2),
    ".": lambda g: g.r(0, g.H - g.s, g.W, g.H),
    "-": lambda g: g.r(0, g.m0, g.W, g.m1),
    "+": lambda g: g.r(0, g.m0, g.W, g.m1).r((g.W - g.s) // 2, g.m0 - (g.W - g.s) // 2, (g.W + g.s) // 2, g.m1 + (g.W - g.s) // 2),
    "/": _slash,
    "%": _percent,
    "A": lambda g: g.r(0, 0, g.s, g.H).r(g.W - g.s, 0, g.W, g.H).r(0, 0, g.W, g.b).r(0, g.m0, g.W, g.m1)
                    .round("tl tr").inner(g.s, g.b, 1, 1).inner(g.W - g.s, g.b, -1, 1).top_bridge(),
    "B": lambda g: g.box().r(0, g.m0, g.W, g.m1).round("tr br").waist("r").stem_bridge(),
    "C": lambda g: g.box().cut(g.W - g.s, g.b + g.s // 2 + 1, g.W, g.H - g.b - g.s // 2 - 1).round(),
    "D": lambda g: g.box().round("tr br", g.m.c + 1).stem_bridge(),
    "E": lambda g: g.r(0, 0, g.s, g.H).r(0, 0, g.W, g.b).r(0, g.H - g.b, g.W, g.H).r(0, g.m0, g.W - g.s // 2 - 1, g.m1),
    "F": lambda g: g.r(0, 0, g.s, g.H).r(0, 0, g.W, g.b).r(0, g.m0, g.W - g.s // 2 - 1, g.m1),
    "G": lambda g: g.box().cut(g.W - g.s, g.b + g.s // 2 + 1, g.W, g.m0).r(g.W // 2, g.m0, g.W, g.m1).round(),
    "H": lambda g: g.r(0, 0, g.s, g.H).r(g.W - g.s, 0, g.W, g.H).r(0, g.m0, g.W, g.m1),
    "I": lambda g: g.r((g.W - g.s) // 2, 0, (g.W + g.s) // 2, g.H).r(0, 0, g.W, g.b).r(0, g.H - g.b, g.W, g.H),
    "J": lambda g: g.r(g.W - g.s, 0, g.W, g.H).r(0, g.H - g.b, g.W, g.H).r(0, g.m1, g.s, g.H).round("bl br"),
    "K": _letter_k,
    "L": lambda g: g.r(0, 0, g.s, g.H).r(0, g.H - g.b, g.W, g.H),
    "M": _letter_m,
    "N": _letter_n,
    "O": lambda g: g.box().round(n=g.m.c + (g.s >= 3)).top_bridge().bottom_bridge(),
    "P": lambda g: g.r(0, 0, g.s, g.H).r(0, 0, g.W, g.b).r(0, g.m0, g.W, g.m1).r(g.W - g.s, 0, g.W, g.m1)
                    .round("tr").corner(g.W, g.m1, -1, -1, g.m.c).inner(g.W - g.s, g.b, -1, 1).stem_bridge(),
    "Q": lambda g: g.box().round(n=g.m.c + (g.s >= 3)).top_bridge().bottom_bridge()
                    .diag(g.W - g.s - 2 * ((g.H - g.m1) // 4), g.H - 4 * ((g.H - g.m1) // 4), g.W - g.s, g.H,
                          t=max(2, g.s - 1)),
    "R": lambda g: g.r(0, 0, g.s, g.H).r(0, 0, g.W, g.b).r(0, g.m0, g.W - g.s, g.m1).r(g.W - g.s, 0, g.W, g.m0)
                    .round("tr").inner(g.W - g.s, g.b, -1, 1).stem_bridge().diag(
                        g.W - g.s - (g.H - g.m1 + 1) // 2, g.H - 2 * ((g.H - g.m1 + 1) // 2), g.W - g.s, g.H),
    "S": lambda g: _five(g) or g.round("tl tr bl br").corner(0, g.m1, 1, -1, g.m.c),
    "T": lambda g: g.r(0, 0, g.W, g.b).r((g.W - g.s) // 2, 0, (g.W + g.s) // 2, g.H),
    "U": lambda g: g.r(0, 0, g.s, g.H).r(g.W - g.s, 0, g.W, g.H).r(0, g.H - g.b, g.W, g.H).round("bl br")
                    .inner(g.s, g.H - g.b, 1, -1).inner(g.W - g.s, g.H - g.b, -1, -1),
    "V": _letter_v,
    "W": _letter_w,
    "X": _letter_x,
    "Y": _letter_y,
    "Z": _letter_z,
    " ": lambda g: None,
}


def _width(ch: str, m: Metrics) -> int:
    if ch in ":.":
        return m.s
    if ch == "I":
        return m.s * 3 - (m.s // 2)
    if ch in "MW":
        return m.w + m.s
    if ch == " ":
        return m.w // 2
    if ch in "-+":
        return m.w - m.s
    return m.w


def mask(ch: str, height: int) -> np.ndarray:
    """The glyph as a boolean (height, width) array (True = ink)."""
    ch = ch.upper()
    if ch not in _GLYPHS:
        ch = " "
    key = (ch, height)
    hit = _masks.get(key)
    if hit is None:
        m = METRICS[height]
        g = _G(height, m, _width(ch, m))
        _GLYPHS[ch](g)
        hit = g.a
        _masks[key] = hit
    return hit


def advance(ch: str, height: int) -> int:
    """Width of one glyph without the tracking after it."""
    return mask(ch, height).shape[1]


def width(text: str, height: int) -> int:
    """Width of a string in logical pixels."""
    if not text:
        return 0
    m = METRICS[height]
    return sum(advance(c, height) for c in text) + m.track * (len(text) - 1)


def render(text: str, height: int, color) -> pygame.Surface:
    """A logical-resolution Surface of the string, ink in ``color``, transparent elsewhere."""
    key = (text, height, tuple(color[:3]))
    hit = _text_cache.get(key)
    if hit is not None:
        _text_cache.move_to_end(key)
        return hit
    if height not in METRICS:
        raise ValueError(f"stencil height {height} is not one of {HEIGHTS}")
    w = max(1, width(text, height))
    canvas = np.zeros((height, w), bool)
    x = 0
    for ch in text:
        g = mask(ch, height)
        canvas[:, x:x + g.shape[1]] |= g
        x += g.shape[1] + METRICS[height].track
    surf = pygame.Surface((w, height), pygame.SRCALPHA)
    rgb = pygame.surfarray.pixels3d(surf)
    rgb[:] = np.asarray(color[:3], np.uint8)
    del rgb
    alpha = pygame.surfarray.pixels_alpha(surf)
    alpha[:] = canvas.T * np.uint8(255)
    del alpha
    _text_cache[key] = surf
    if len(_text_cache) > _CACHE_MAX:
        _text_cache.popitem(last=False)
    return surf


def clear_caches() -> None:
    _masks.clear()
    _text_cache.clear()
