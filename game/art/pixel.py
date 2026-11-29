"""Rocket parts as hand-shaded pixel art: the style guide and the tools every pixel drawer uses.

While config.PIXEL_ART_PARTS is on, bake.part_layers, render_pad, render_canopy
and part_icon take their pictures from the drawers registered here
(PIXEL_DRAWERS for parts, PIXEL_PAD for "pad" and "canopy"). A part with no
pixel drawer yet falls back to its smooth drawing, so the game always runs.

STYLE GUIDE (read it before you draw; copy the two exemplars)
==============================================================

The rockets belong with the interface: Sprue and Decals, a plastic model kit
drawn on an integer pixel grid. So a part is a small picture drawn pixel by
pixel, the way a pixel artist would, never a smooth drawing made blocky.

Grid. One build-grid cell is style.ART_PX (16) art pixels. A two-wide stack
part is 32 art pixels across; the tall tank is 32 x 64. Coordinates are whole
art pixels, x right and y UP from the part's bottom-left pixel (0, 0); the
hull axis of a two-wide part is g.cx = 16.0, between columns 15 and 16. Every
range is INCLUSIVE: g.rect(0, 0, 31, 2, ...) fills columns 0..31 of rows 0..2.
A part may draw into style.PIXEL_MARGIN (4) pixels of margin round its cells
(x or y from -4): side parts tuck their roots under the hull there. Nothing
outside the cells shows on a lone part.

Size and anchors never change. A part fills its cells exactly as its smooth
drawing did: engine mouths, leg feet, the heights where side parts grip
(at or above 1.02 cells, y >= 17) are the numbers in game/art/README.md.
Hulls run the full width of their cells (no inset: the edge is crisp now).

Palette. Paint with RAMP NAMES and SHADES, never colours. Each ramp is built
from a theme role in code (style.PIXEL_RAMPS) with five shades:

    HI     the one-pixel highlight line                  (toward the warm sun)
    LIGHT  the lit side                                  (toward the warm sun)
    MID    the body colour                               (the role itself, or near it)
    DARK   the shadow side                               (toward the navy ink)
    DEEP   seams, joints and the inner outline           (further toward the ink)

Lighter shades warm up and darker shades cool down (hue shifting), which is
what keeps the art from looking muddy. The ramps:

    hull        warm cream: pods, boosters          hull_alt   cool white: tanks
    trim        coral: noses, fins, stripes         trim_alt   teal: accents, decals
    steel       light metal: collars, rings, struts metal      plain metal: housings
    metal_dark  dark metal: bells, nozzles, legs    glass      the porthole's amber glass
    ember       hot engine throats (paint glow=)    ink        the outline (do not paint with it)

Light comes from the UPPER LEFT, and it is baked into the albedo: the shader
sees a flat normal map and only dims the sprite, so whatever shading you draw
is the shading the player sees, at every heading. Round bodies are banded
across their width, left to right (style.CYL_BANDS):

    MID rim | LIGHT | one HI column | LIGHT | MID | DARK

g.lathe does this for you, row by row, so a cone's highlight follows its
curve. Surfaces that face up (a cone's slope, the top of a ring) go one shade
lighter; the band under anything raised goes one shade darker. Flat decals
(stripes, numbers) keep the shading of the body under them: recolour with
g.band / g.recolor, which change the ramp and keep the shade. Use HI for one
line or a few rivet heads per part, not for areas. No dithering, no gradients
of more than the five shades, no anti-aliasing, no single stray pixels.

Outline. Two automatic passes, so do not draw outlines yourself:
  1. Inner line (g.selout, run after your drawer): every pixel on the edge of
     the part's own silhouette becomes the DEEP shade of its own ramp. Stack
     parts keep their TOP row plain, so a joint between two stacked parts is
     exactly one DEEP line (the upper part's bottom row).
  2. Ink (ink_outline, run on the finished sprite): every pixel on the edge of
     the whole sprite's silhouette becomes ink. So an edge that shows against
     space is ink, and an edge another part covers stays the darker shade of
     the local colour (a fin against the hull, one part on another).
Keep one transparent pixel between shapes that should read apart, and give a
1-px gap (not a 1-px line) where the outline should run through a part.

Pointy. The silhouette is a rocket's, not a pill's: nose cones and booster
noses end in a needle two pixels wide that widens slowly, then curves out to
the full width at the shoulder (an ogive, never a dome or a straight cone).
Fins are swept back and end in sharp points. The pod is a capsule that
narrows to a point. The escape tower ends in a spike.

Cozy and toy-like. Chunky collars, fat rivets one pixel big, clear stripes,
a lantern glow. Every part is still readable at 1 art pixel = 1 screen pixel.

Glow. Paint emissive with glow= on a drawing call (a theme role colour as a
float triple: pixel.glow("window_glow", 1.0)). Only the pod porthole, engine
throats and mouths, and the pad's lantern glow. The ink pass clears glow on
the outline.

How to write a drawer
---------------------
    from .pixel import DARK, DEEP, HI, LIGHT, MID, Grid

    def draw_tank_s(g: Grid) -> None:
        g.lathe(0, g.h - 1, g.w / 2, "hull_alt")       # the cylinder, shaded
        g.band(0, 2, "steel")                          # collars (shading kept)
        ...

    PIXEL_STACK = {"tank_s": draw_tank_s}             # in pixel_stack.py

A drawer takes the Grid only, paints, and returns nothing. g.w and g.h are
the part's size in art pixels; read config (HOOK_LANTERN) if you need it.
The baker runs g.selout() afterwards (set g.auto_selout = False to skip it)
and caches the result, then upscales it nearest-neighbour to any ppm.

The exemplars are draw_nose and draw_tank_s in pixel_stack.py. Render with
tools/parts_sheet.py and look at parts_ppm32_x3.png before you call a part
finished.

The helpers (all on Grid; ranges inclusive, colours as (ramp, shade))
--------------------------------------------------------------------
    px(x, y, ramp, shade=MID, glow=None)            one pixel
    rect(x0, y0, x1, y1, ramp, shade=MID, glow=None) a filled box
    hline(y, x0, x1, ...) / vline(x, y0, y1, ...)   a row or column of pixels
    poly(points, ramp, shade=MID, glow=None)        a polygon (vertices on pixel corners, floats fine);
                                                    a pixel is in if its centre is
    lathe(y0, y1, half_width, ramp, axis=None, top_light=True)
                                                    a round body: row by row, half_width (px, a number or
                                                    a function of the row's centre height) about the axis,
                                                    shaded as a cylinder lit from the upper left
    cylinder(x0, y0, x1, y1, ramp)                  a straight round body in a box (lathe of a box)
    band(y0, y1, ramp, x0=None, x1=None)            recolour the drawn pixels of rows y0..y1, keeping shade
    recolor(x0, y0, x1, y1, ramp)                   the same in a box
    shift(x0, y0, x1, y1, steps)                    darken (+) or lighten (-) drawn pixels by whole shades
    seam(y, x0=None, x1=None, steps=1)              a panel line: row y one shade darker (DEEP: steps=2)
    vseam(x, y0, y1, steps=1)                       the same, a column
    rivets(y, step=4, x0=None, x1=None, start=None) rivet heads along a row: two shades lighter, shadow below
    erase(x0, y0, x1, y1) / erase_poly(points)      cut back to transparent
    mirror_x(axis=None)                             copy the left half onto the right, mirrored
    span(y)                                         (left, right) of the drawn pixels in row y, or None
    opaque(x, y)                                    is that pixel drawn?

and in this module:
    ogive(y_base, y_tip, radius, tip=0.6, needle=1.8, shoulder=2.0)
                                                    the half-width function of a pointed nose, for lathe
                                                    (the nose cone uses needle=2.0, shoulder=3.0)
    collar(g, y0, y1, ramp="steel", x0=None, x1=None, shadow=True)
                                                    a raised ring: recoloured, top row lit, shadow below
    glow(role_name, level=1.0)                      an emissive colour for glow=
    cyl_shades(n)                                   the shade of each column of a round body n px wide
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

import numpy as np

from game import config, theme

from . import style
from .palette import mix, role
from .spriteset import Layers

# --- shades -------------------------------------------------------------------------------
HI, LIGHT, MID, DARK, DEEP = 0, 1, 2, 3, 4
SHADES = ("hi", "light", "mid", "dark", "deep")
NO_RAMP = -1

Drawer = Callable[["Grid"], None]
HalfWidth = float | Callable[[float], float]


@dataclass(frozen=True)
class Ramp:
    """Five float sRGB shades of one material, lightest first (index with HI .. DEEP)."""

    hi: np.ndarray
    light: np.ndarray
    mid: np.ndarray
    dark: np.ndarray
    deep: np.ndarray

    def __getitem__(self, shade: int) -> np.ndarray:
        return (self.hi, self.light, self.mid, self.dark, self.deep)[int(shade)]

    def stack(self) -> np.ndarray:
        """float32[5, 3], HI first."""
        return np.stack([self.hi, self.light, self.mid, self.dark, self.deep]).astype(np.float32)


_palette_cache: dict[object, dict[str, Ramp]] = {}


def _base(spec) -> np.ndarray:
    if isinstance(spec, str):
        return role(spec)
    a, b, t = spec
    return mix(role(a), role(b), float(t))


def palette() -> dict[str, Ramp]:
    """Every ramp of the active theme, by name (style.PIXEL_RAMPS), cached per theme."""
    key = theme.ACTIVE
    hit = _palette_cache.get(key)
    if hit is not None:
        return hit
    warm = mix(role("sun"), np.ones(3, np.float32), style.PIXEL_WARM_WHITE)   # the light shades lean here
    cool = role("ink")                                                         # the dark shades lean here
    ramps: dict[str, Ramp] = {}
    for name, (spec, amounts) in style.PIXEL_RAMPS.items():
        base = _base(spec)
        shades = [mix(base, warm, t) if t >= 0.0 else mix(base, cool, -t) for t in amounts]
        ramps[name] = Ramp(*shades)
    ramps["ink"] = Ramp(role("ink_soft"), role("ink_soft"), role("ink"), role("ink_deep"), role("ink_deep"))
    _palette_cache[key] = ramps
    return ramps


def glow(role_name: str, level: float = 1.0) -> np.ndarray:
    """An emissive colour for glow=: a theme role (window_glow, flame_mid, ...) times a level."""
    return np.clip(role(role_name) * float(level), 0.0, 1.0).astype(np.float32)


def cyl_shades(n: int) -> np.ndarray:
    """Shade per column of a round body n pixels wide, lit from the left (style.CYL_BANDS)."""
    if n <= 0:
        return np.zeros(0, np.int8)
    u = (np.arange(n) + 0.5) / n
    b_light, b_mid, b_dark = style.CYL_BANDS
    out = np.where(u < b_light, MID, np.where(u < b_mid, LIGHT, np.where(u < b_dark, MID, DARK))).astype(np.int8)
    if n >= 6:
        out[min(n - 2, max(1, int(round(style.CYL_HI_AT * n - 0.5))))] = HI
    return out


def ogive(y_base: float, y_tip: float, radius: float, tip: float = 0.6, needle: float = 1.8,
          shoulder: float = 2.0) -> Callable[[float], float]:
    """Half-width (px) of a pointed nose as a function of height, for Grid.lathe.

    Full `radius` at y_base, curving in (an ogive: vertical at the shoulder) to a needle `tip`
    half-width at y_tip (the top edge of the top row, e.g. g.h). `needle` > 1 keeps the tip thin
    for longer (sharper); `shoulder` > 1 holds the full width longer before it curves in."""
    length = float(y_tip - y_base)

    def half_width(y: float) -> float:
        t = min(max((y_tip - y) / length, 0.0), 1.0)          # 0 at the tip, 1 at the base
        return tip + (radius - tip) * (1.0 - (1.0 - t) ** shoulder) ** needle

    return half_width


def collar(g: "Grid", y0: int, y1: int, ramp: str = "steel", x0: int | None = None, x1: int | None = None,
           shadow: bool = True) -> None:
    """A raised ring round a hull: rows y0..y1 recoloured (shading kept), its top row a shade lighter
    (it faces the light), and with `shadow` the row under it a shade darker."""
    g.band(y0, y1, ramp, x0, x1)
    lo = -g.m if x0 is None else x0
    hi = g.w + g.m - 1 if x1 is None else x1
    g.shift(lo, max(y0, y1), hi, max(y0, y1), -1)
    if shadow and min(y0, y1) > 0:
        g.seam(min(y0, y1) - 1, lo, hi)


# --- the grid -----------------------------------------------------------------------------
class Grid:
    """A part's picture as art pixels: a ramp and a shade per pixel, plus glow.

    w, h      the part's own size in art pixels (cells * ppc)
    m         margin in art pixels on every side (drawing may use x, y in -m .. w+m-1)
    ppc       art pixels per cell (style.ART_PX for parts)
    cx        the hull axis, w / 2
    stack     a stack part: its top row is a joint, so selout leaves it plain
    """

    def __init__(self, w: int, h: int, margin: int = 0, ppc: float = style.ART_PX, stack: bool = False) -> None:
        self.w, self.h, self.m = int(w), int(h), int(margin)
        self.ppc = float(ppc)
        self.cx = self.w / 2.0
        self.stack = bool(stack)
        self.auto_selout = True
        H, W = self.h + 2 * self.m, self.w + 2 * self.m
        self.ramp = np.full((H, W), NO_RAMP, np.int16)
        self.shade = np.full((H, W), MID, np.int8)
        self.glow = np.zeros((H, W, 3), np.float32)
        self._names: list[str] = []
        self._ids: dict[str, int] = {}
        self.pal = palette()

    # ----------------------------------------------------------------- addressing
    def _rid(self, ramp: str) -> int:
        if ramp not in self.pal:
            raise KeyError(f"no ramp {ramp!r}; the palette has: {', '.join(sorted(self.pal))}")
        rid = self._ids.get(ramp)
        if rid is None:
            rid = self._ids[ramp] = len(self._names)
            self._names.append(ramp)
        return rid

    def _box(self, x0: int, y0: int, x1: int, y1: int) -> tuple[slice, slice] | None:
        """Array slices (rows, cols) of the inclusive art-pixel box, clipped; None if empty."""
        x0, x1 = sorted((int(x0), int(x1)))
        y0, y1 = sorted((int(y0), int(y1)))
        H, W = self.ramp.shape
        c0, c1 = max(x0 + self.m, 0), min(x1 + self.m, W - 1)
        r0, r1 = max(self.h + self.m - 1 - y1, 0), min(self.h + self.m - 1 - y0, H - 1)
        if c1 < c0 or r1 < r0:
            return None
        return slice(r0, r1 + 1), slice(c0, c1 + 1)

    def _rc(self, x: int, y: int) -> tuple[int, int] | None:
        r, c = self.h + self.m - 1 - int(y), int(x) + self.m
        H, W = self.ramp.shape
        return (r, c) if 0 <= r < H and 0 <= c < W else None

    def coords(self) -> tuple[np.ndarray, np.ndarray]:
        """Art-pixel x and y of every array element (y up), as int arrays shaped like the grid."""
        H, W = self.ramp.shape
        xs = np.arange(W) - self.m
        ys = self.h + self.m - 1 - np.arange(H)
        return np.broadcast_to(xs[None, :], (H, W)), np.broadcast_to(ys[:, None], (H, W))

    @property
    def drawn(self) -> np.ndarray:
        """bool[H, W]: which pixels are painted."""
        return self.ramp != NO_RAMP

    def opaque(self, x: int, y: int) -> bool:
        rc = self._rc(x, y)
        return rc is not None and self.ramp[rc] != NO_RAMP

    def span(self, y: int) -> tuple[int, int] | None:
        """(left, right) art-pixel x of the drawn pixels in row y, or None if the row is empty."""
        rc = self._rc(0, y)
        if rc is None:
            return None
        cols = np.flatnonzero(self.ramp[rc[0]] != NO_RAMP)
        if cols.size == 0:
            return None
        return int(cols[0]) - self.m, int(cols[-1]) - self.m

    # ----------------------------------------------------------------- painting
    def _paint(self, sel, ramp: str, shade, glow_rgb) -> None:
        self.ramp[sel] = self._rid(ramp)
        self.shade[sel] = shade
        self.glow[sel] = 0.0 if glow_rgb is None else np.asarray(glow_rgb, np.float32)

    def px(self, x: int, y: int, ramp: str, shade: int = MID, glow=None) -> None:
        rc = self._rc(x, y)
        if rc is not None:
            self._paint(rc, ramp, shade, glow)

    def rect(self, x0: int, y0: int, x1: int, y1: int, ramp: str, shade: int = MID, glow=None) -> None:
        box = self._box(x0, y0, x1, y1)
        if box is not None:
            self._paint(box, ramp, shade, glow)

    def hline(self, y: int, x0: int, x1: int, ramp: str, shade: int = MID, glow=None) -> None:
        self.rect(x0, y, x1, y, ramp, shade, glow)

    def vline(self, x: int, y0: int, y1: int, ramp: str, shade: int = MID, glow=None) -> None:
        self.rect(x, y0, x, y1, ramp, shade, glow)

    def _poly_mask(self, points: Sequence[tuple[float, float]]) -> np.ndarray:
        """bool[H, W]: pixels whose centre lies inside the polygon (even-odd rule)."""
        xs, ys = self.coords()
        px, py = xs + 0.5, ys + 0.5
        inside = np.zeros(self.ramp.shape, bool)
        pts = [(float(x), float(y)) for x, y in points]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
            if ya == yb:
                continue
            crosses = (ya > py) != (yb > py)
            xi = xa + (py - ya) * (xb - xa) / (yb - ya)
            inside ^= crosses & (px < xi)
        return inside

    def poly(self, points: Sequence[tuple[float, float]], ramp: str, shade: int = MID, glow=None) -> None:
        self._paint(self._poly_mask(points), ramp, shade, glow)

    def erase(self, x0: int, y0: int, x1: int, y1: int) -> None:
        box = self._box(x0, y0, x1, y1)
        if box is not None:
            self.ramp[box] = NO_RAMP
            self.glow[box] = 0.0

    def erase_poly(self, points: Sequence[tuple[float, float]]) -> None:
        m = self._poly_mask(points)
        self.ramp[m] = NO_RAMP
        self.glow[m] = 0.0

    def lathe(self, y0: int, y1: int, half_width: HalfWidth, ramp: str, axis: float | None = None,
              top_light: bool = True, glow=None) -> None:
        """A round body: each row y0..y1 filled half_width pixels either side of the axis, shaded as a
        cylinder lit from the upper left. half_width is a number or a function of the row's centre
        height (y + 0.5). With top_light, rows that narrow upward (a cone's slope) go a shade lighter."""
        axis = self.cx if axis is None else float(axis)
        hw = half_width if callable(half_width) else (lambda _y, v=float(half_width): v)
        rid = self._rid(ramp)
        for y in range(int(min(y0, y1)), int(max(y0, y1)) + 1):
            r = float(hw(y + 0.5))
            left, right = math.floor(axis - r + 0.5), math.ceil(axis + r - 0.5) - 1
            if right < left:
                continue
            shades = cyl_shades(right - left + 1)
            if top_light and float(hw(y + 1.5)) < r - 0.45:          # this row's surface faces up
                shades = np.where(shades >= MID, shades - 1, shades).astype(np.int8)
            rc = self._rc(0, y)
            if rc is None:
                continue
            row = rc[0]
            W = self.ramp.shape[1]
            c0, c1 = left + self.m, right + self.m
            k0, k1 = max(c0, 0), min(c1, W - 1)
            if k1 < k0:
                continue
            self.ramp[row, k0:k1 + 1] = rid
            self.shade[row, k0:k1 + 1] = shades[k0 - c0:k1 - c0 + 1]
            self.glow[row, k0:k1 + 1] = 0.0 if glow is None else np.asarray(glow, np.float32)

    def cylinder(self, x0: int, y0: int, x1: int, y1: int, ramp: str, glow=None) -> None:
        """A straight round body filling the box (no top light)."""
        x0, x1 = sorted((int(x0), int(x1)))
        self.lathe(y0, y1, (x1 - x0 + 1) / 2.0, ramp, axis=(x0 + x1 + 1) / 2.0, top_light=False, glow=glow)

    # ----------------------------------------------------------------- recolouring
    def recolor(self, x0: int, y0: int, x1: int, y1: int, ramp: str) -> None:
        """Give the drawn pixels in the box another ramp, keeping their shade (stripes, decals)."""
        box = self._box(x0, y0, x1, y1)
        if box is not None:
            sub = self.ramp[box]
            sub[sub != NO_RAMP] = self._rid(ramp)

    def band(self, y0: int, y1: int, ramp: str, x0: int | None = None, x1: int | None = None) -> None:
        """Recolour rows y0..y1 (optionally only x0..x1), keeping the shading: a stripe round the hull."""
        self.recolor(-self.m if x0 is None else x0, y0, self.w + self.m - 1 if x1 is None else x1, y1, ramp)

    def shift(self, x0: int, y0: int, x1: int, y1: int, steps: int) -> None:
        """Darken (steps > 0) or lighten (steps < 0) the drawn pixels in the box by whole shades."""
        box = self._box(x0, y0, x1, y1)
        if box is None:
            return
        drawn = self.ramp[box] != NO_RAMP
        sh = self.shade[box]
        sh[drawn] = np.clip(sh[drawn].astype(np.int16) + int(steps), HI, DEEP).astype(np.int8)

    def seam(self, y: int, x0: int | None = None, x1: int | None = None, steps: int = 1) -> None:
        """A panel line across row y: one shade darker (steps=2 for a deep groove)."""
        self.shift(-self.m if x0 is None else x0, y, self.w + self.m - 1 if x1 is None else x1, y, steps)

    def vseam(self, x: int, y0: int, y1: int, steps: int = 1) -> None:
        """A vertical panel line."""
        self.shift(x, y0, x, y1, steps)

    def rivets(self, y: int, step: int = 4, x0: int | None = None, x1: int | None = None,
               start: int | None = None) -> None:
        """Rivet heads along row y, inside the drawn span: each two shades lighter, its shadow below."""
        sp = self.span(y)
        if sp is None:
            return
        lo = sp[0] + 2 if x0 is None else x0
        hi = sp[1] - 2 if x1 is None else x1
        first = lo + ((hi - lo) % step) // 2 if start is None else start
        for x in range(first, hi + 1, step):
            if self.opaque(x, y):
                self.shift(x, y, x, y, -2)
            if self.opaque(x, y - 1):
                self.shift(x, y - 1, x, y - 1, +1)

    def mirror_x(self, axis: float | None = None) -> None:
        """Copy the left half (x < axis) onto the right, mirrored about the axis (ramps, shades, glow)."""
        axis = self.cx if axis is None else float(axis)
        a2 = int(round(axis * 2))                       # mirror of column x is a2 - 1 - x
        xs = np.arange(self.ramp.shape[1]) - self.m
        for x in xs[xs < axis]:
            mx = a2 - 1 - x
            c, mc = x + self.m, mx + self.m
            if 0 <= mc < self.ramp.shape[1]:
                self.ramp[:, mc] = self.ramp[:, c]
                self.shade[:, mc] = self.shade[:, c]
                self.glow[:, mc] = self.glow[:, c]

    # ----------------------------------------------------------------- finishing
    def selout(self) -> None:
        """The inner line: drawn pixels with an undrawn 4-neighbour take the DEEP shade of their own ramp.

        For a stack part the row above its top row counts as drawn, so the top row stays plain and a
        joint between two stacked parts is one line (the upper part's bottom row)."""
        d = self.drawn
        H, W = d.shape
        p = np.zeros((H + 2, W + 2), bool)
        p[1:-1, 1:-1] = d
        if self.stack:
            top = self.m                                  # array row of the part's top row (y = h - 1)
            p[top, 1:-1] = True                           # its up-neighbours count as drawn (p is offset by 1)
        edge = d & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        self.shade[edge] = DEEP

    def resolve(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(rgb float32[H, W, 3], alpha float32[H, W], glow float32[H, W, 3]) of the whole grid."""
        H, W = self.ramp.shape
        rgb = np.zeros((H, W, 3), np.float32)
        for rid, name in enumerate(self._names):
            sel = self.ramp == rid
            if sel.any():
                rgb[sel] = self.pal[name].stack()[self.shade[sel]]
        drawn = self.drawn
        return rgb, drawn.astype(np.float32), self.glow * drawn[..., None]


# --- grid -> layers -----------------------------------------------------------------------
def _axis_weights(n_out: int, n_in: int, scale: float, off_out: int, off_in: int) -> np.ndarray:
    """[n_out, n_in] resampling matrix: output pixel X shows art pixels near off_in + (X - off_out) / scale.

    Up (scale >= 1): nearest neighbour (an exact block copy for whole scales). Down: area average."""
    w = np.zeros((n_out, n_in), np.float32)
    X = np.arange(n_out, dtype=np.float64)
    if scale >= 1.0:
        src = np.floor(off_in + (X + 0.5 - off_out) / scale + 1e-9).astype(int)
        ok = (src >= 0) & (src < n_in)
        w[X[ok].astype(int), src[ok]] = 1.0
        return w
    lo = off_in + (X - off_out) / scale
    hi = off_in + (X + 1.0 - off_out) / scale
    for i in range(n_out):
        a, b = max(lo[i], 0.0), min(hi[i], float(n_in))
        for j in range(int(math.floor(a)), int(math.ceil(b))):
            w[i, j] = max(0.0, min(b, j + 1.0) - max(a, float(j)))
    return w * scale                       # each output pixel averages the 1 / scale art pixels it covers


def to_layers(grid: Grid, ppm: float, size: tuple[int, int] | None = None, margin_px: int | None = None) -> Layers:
    """Resolve a grid and scale it to sprite pixels: nearest neighbour up (whole factors are exact
    blocks: ppm 32 -> 2x, 64 -> 4x), area average down. The normal map is flat (0, 0, 1), so the
    renderer's light only dims the baked shading. No bleed, no blur, no soft fringe.

    size      the part's own size in output pixels (default: cells * ppm, rounded)
    margin_px output margin on every side (default: the art margin at this scale, rounded up)
    """
    rgb, alpha, glow_rgb = grid.resolve()
    if size is None:
        size = (int(round(grid.w * ppm / grid.ppc)), int(round(grid.h * ppm / grid.ppc)))
    sx, sy = size[0] / grid.w, size[1] / grid.h
    if margin_px is None:
        margin_px = int(math.ceil(grid.m * max(sx, sy) - 1e-6)) if grid.m else 0
    W, H = size[0] + 2 * margin_px, size[1] + 2 * margin_px
    wx = _axis_weights(W, grid.w + 2 * grid.m, sx, margin_px, grid.m)
    wy = _axis_weights(H, grid.h + 2 * grid.m, sy, margin_px, grid.m)

    def apply(a: np.ndarray) -> np.ndarray:
        if a.ndim == 2:
            return (wy @ a @ wx.T).astype(np.float32)
        return np.einsum("ij,jkc,lk->ilc", wy, a, wx, optimize=True).astype(np.float32)

    a = apply(alpha)
    prem = apply(rgb * alpha[..., None])
    g = apply(glow_rgb)
    inv = 1.0 / np.maximum(a, 1e-6)
    out_rgb = np.clip(prem * inv[..., None], 0.0, 1.0)
    out_glow = np.clip(g * inv[..., None], 0.0, 1.0) * (a > 1e-4)[..., None]
    out_a = np.clip(a, 0.0, 1.0)
    normal = np.zeros((H, W, 3), np.float32)
    normal[..., 2] = 1.0
    return Layers(out_rgb.astype(np.float32), out_a.astype(np.float32), normal, out_glow.astype(np.float32))


def ink_outline(layers: Layers, ppm: float, ppc: float = style.ART_PX) -> None:
    """The outer outline, in place: hard-edge the alpha, then every opaque pixel within one art pixel
    (ppm / ppc output pixels, at least 1) of a transparent one or the image's edge becomes ink.
    Run it on a finished sprite (a lone part, a whole design, the pad), never on a cached part."""
    solid = layers.alpha >= 0.5
    t = max(1, int(round(ppm / ppc)))
    H, W = solid.shape
    p = np.zeros((H + 2 * t, W + 2 * t), bool)
    p[t:t + H, t:t + W] = solid
    keep = solid.copy()
    for d in range(1, t + 1):
        keep &= p[t - d:t - d + H, t:t + W] & p[t + d:t + d + H, t:t + W]
        keep &= p[t:t + H, t - d:t - d + W] & p[t:t + H, t + d:t + d + W]
    edge = solid & ~keep
    layers.alpha[:] = solid.astype(np.float32)
    layers.rgb[edge] = palette()["ink"].mid
    layers.emissive[edge] = 0.0
    layers.emissive[~solid] = 0.0
    layers.normal[...] = (0.0, 0.0, 1.0)


# --- baking -------------------------------------------------------------------------------
_grid_cache: dict[tuple, Grid] = {}


def clear_cache() -> None:
    """Forget every baked pixel grid and the palette (after a theme or style change)."""
    _grid_cache.clear()
    _palette_cache.clear()


def has_drawer(part_id: str) -> bool:
    return part_id in PIXEL_DRAWERS


def register_pixel_drawer(part_id: str, drawer: Drawer) -> None:
    """Add or replace a part's pixel drawer (the caller should also clear game.art's cache)."""
    PIXEL_DRAWERS[part_id] = drawer
    for key in [k for k in _grid_cache if k[0] == part_id]:
        del _grid_cache[key]


def part_grid(part_id: str, width_cells: int, height_cells: int, stack: bool) -> Grid:
    """The drawn, inner-outlined grid of a part (cached; treat as read-only)."""
    key = (part_id, theme.ACTIVE, config.HOOK_LANTERN)
    hit = _grid_cache.get(key)
    if hit is None:
        g = Grid(width_cells * style.ART_PX, height_cells * style.ART_PX, style.PIXEL_MARGIN, stack=stack)
        PIXEL_DRAWERS[part_id](g)
        if g.auto_selout:
            g.selout()
        hit = _grid_cache[key] = g
    return hit


def part_layers(part_id: str, width_cells: int, height_cells: int, stack: bool, ppm: int, margin_px: int) -> Layers:
    """A pixel part at ppm, with margin_px of overdraw margin (no ink yet: that goes on the finished sprite)."""
    g = part_grid(part_id, width_cells, height_cells, stack)
    return to_layers(g, ppm, size=(width_cells * ppm, height_cells * ppm), margin_px=margin_px)


def sprite_layers(name: str, w_px: int, h_px: int, ppc: float, ppm: float,
                  size: tuple[int, int] | None = None) -> Layers:
    """A pad-style sprite (PIXEL_PAD[name]) drawn on a w_px x h_px grid, scaled to ppm and inked."""
    key = (name, w_px, h_px, ppc, theme.ACTIVE)
    g = _grid_cache.get(key)
    if g is None:
        g = Grid(w_px, h_px, 0, ppc=ppc)
        PIXEL_PAD[name](g)
        if g.auto_selout:
            g.selout()
        _grid_cache[key] = g
    layers = to_layers(g, ppm, size=size, margin_px=0)
    ink_outline(layers, ppm, ppc)
    return layers


def flat_icon(layers: Layers) -> np.ndarray:
    """The unlit picture of finished layers, glow screened over the albedo: sRGB float[h, w, 3].
    Pixel art carries its own shading, so a palette icon shows it as drawn."""
    return (1.0 - (1.0 - layers.rgb) * (1.0 - layers.emissive)).astype(np.float32)


# --- the registries (filled by the drawer files; imported last, they import this module) ----
from .pixel_pad import PIXEL_PAD  # noqa: E402
from .pixel_side import PIXEL_SIDE  # noqa: E402
from .pixel_stack import PIXEL_STACK  # noqa: E402

# part id -> pixel drawer. A part missing here is drawn by its smooth drawer (bake.DRAWERS).
PIXEL_DRAWERS: dict[str, Drawer] = {**PIXEL_STACK, **PIXEL_SIDE}

__all__ = [
    "HI", "LIGHT", "MID", "DARK", "DEEP", "SHADES", "Ramp", "Grid", "palette", "glow", "cyl_shades",
    "to_layers", "ink_outline", "part_grid", "part_layers", "sprite_layers", "flat_icon",
    "register_pixel_drawer", "has_drawer", "clear_cache", "PIXEL_DRAWERS", "PIXEL_PAD", "PIXEL_STACK",
    "PIXEL_SIDE",
]
