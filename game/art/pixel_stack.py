"""Pixel drawers for the stack parts (two cells, 32 art pixels, wide), and the two style exemplars.

Read the style guide in game/art/pixel.py first, then these two drawers:
draw_nose (a round, pointed, striped body: Grid.lathe with pixel.ogive) and
draw_tank_s (a cylinder with collars, a decal stripe, seams and rivets). Every
other stack part should look as if it came off the same sprue.

Coordinates are art pixels, x right from the part's left edge, y up from its
bottom edge; the hull axis is g.cx = 16.0 (between columns 15 and 16). Hulls
run the full width, x 0..31, wherever they meet a neighbour. Each hull part
ends in a steel collar top and bottom (pixel.collar). The automatic inner line
makes the bottom row the joint seam and leaves the top row plain.

Each drawer is `draw_<id>(g: Grid) -> None`; add it to PIXEL_STACK.
"""
from __future__ import annotations

import math
from typing import Callable

from game import config

from . import style
from .pixel import DARK, DEEP, HI, LIGHT, MID, Grid, collar, glow, ogive  # noqa: F401

COLLAR_PX = 3            # every hull part ends in a ring this many rows tall, top and bottom


# ---------------------------------------------------------------------------
# Exemplar 1: the nose cone
# ---------------------------------------------------------------------------
def draw_nose(g: Grid) -> None:
    """Nose Cone: a coral ogive that ends in a needle point, cream bands and a cream tip, on a steel collar."""
    top = g.h                                            # the tip is the top edge of the top row
    R = g.w / 2.0
    shoulder = COLLAR_PX                                 # the ogive starts above the collar
    g.lathe(0, shoulder - 1, R, "trim", top_light=False)
    g.lathe(shoulder, top - 1, ogive(shoulder, top, R, needle=2.0, shoulder=3.0), "trim")
    collar(g, 0, shoulder - 1)                           # the ring it sits on (row 0 becomes the joint line)
    g.band(shoulder, shoulder + 2, "hull")               # a cream base band
    g.band(13, 14, "hull")                               # a cream racing stripe
    g.band(23, top - 1, "hull")                          # the cream tip
    g.seam(shoulder + 3)                                 # the band's edge casts a line on the coral
    g.seam(15)


# ---------------------------------------------------------------------------
# Exemplar 2: the short tank
# ---------------------------------------------------------------------------
def draw_tank_s(g: Grid) -> None:
    """Short Tank: a cool-white drum with a teal decal stripe, panel seams, rivets and a filler cap."""
    W, H = g.w, g.h
    g.lathe(0, H - 1, W / 2.0, "hull_alt", top_light=False)
    # the decal: a broad teal stripe with a pinstripe under it (flat, so it keeps the drum's shading)
    g.band(18, 23, "trim_alt")
    g.band(15, 15, "trim_alt")
    # one panel seam round the drum (round bodies take ring seams; vertical lines fight the highlight)
    g.seam(10)
    # the filler cap, on the shadow side: a round hatch, 4 x 4 with its corners off, in a deep ring
    x, y = 24, 4                                         # its bottom-left corner
    g.hline(y + 3, x + 1, x + 2, "hull_alt", DEEP)
    g.hline(y, x + 1, x + 2, "hull_alt", DEEP)
    g.vline(x, y + 1, y + 2, "hull_alt", DEEP)
    g.vline(x + 3, y + 1, y + 2, "hull_alt", DEEP)
    g.px(x + 1, y + 2, "steel", LIGHT)                   # lit from the upper left
    g.px(x + 2, y + 2, "steel", MID)
    g.px(x + 1, y + 1, "steel", MID)
    g.px(x + 2, y + 1, "steel", DARK)
    # collars top and bottom, each with a row of rivets
    collar(g, 0, COLLAR_PX - 1)
    collar(g, H - COLLAR_PX, H - 1)
    g.rivets(1, step=4)
    g.rivets(H - 2, step=4)


# ---------------------------------------------------------------------------
# Small shapes the drawers share
# ---------------------------------------------------------------------------
def _disc(cx: float, cy: float, d: int) -> list[tuple[int, int]]:
    """The pixels (x, y) of a round disc d (even) pixels across, centred on the pixel corner (cx, cy)."""
    r = d / 2.0
    out = []
    for j in range(d):
        yc = j + 0.5 - r
        half = int(math.floor(math.sqrt(max(r * r - yc * yc, 0.0)) + 0.35))
        y = int(math.floor(cy - r)) + j
        out.extend((x, y) for x in range(int(math.floor(cx)) - half, int(math.floor(cx)) + half))
    return out


def _lit(x: int, y: int, cx: float, cy: float) -> float:
    """How much the pixel at (x, y) faces the upper-left light, seen from (cx, cy): -1 .. 1."""
    dx, dy = x + 0.5 - cx, y + 0.5 - cy
    n = math.hypot(dx, dy) or 1.0
    return (-dx + dy) / (n * math.sqrt(2.0))


def _ball(g: Grid, cx: float, cy: float, d: int, ramp: str) -> None:
    """A little sphere lit from the upper left: a LIGHT cap, one HI glint, a DARK underside."""
    pts = _disc(cx, cy, d)
    for x, y in pts:
        f = _lit(x, y, cx, cy)
        r = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / (d / 2.0)
        shade = LIGHT if f > 0.35 and r > 0.3 else (DARK if f < -0.3 and r > 0.45 else MID)
        g.px(x, y, ramp, shade)
    g.px(int(math.floor(cx - d * 0.25)), int(math.floor(cy + d * 0.12)), ramp, HI)


def _bell_half_width(y_exit: int, y_throat: int, r_exit: float, r_throat: float):
    """Half-width (px) of a bell as a function of height: r_throat at the top of row y_throat, flaring
    out (fast at first, then easing) to r_exit at the bottom of row y_exit."""
    span = float(y_throat + 1 - y_exit)

    def hw(y: float) -> float:
        t = min(max((y_throat + 1 - y) / span, 0.0), 1.0)
        return r_throat + (r_exit - r_throat) * (BELL_FLARE * (2.0 * t - t * t) + (1.0 - BELL_FLARE) * t)

    return hw


BELL_FLARE = 0.6          # 0: a straight cone, 1: a round-shouldered bell


def _bell(g: Grid, y_exit: int, y_throat: int, r_exit: float, r_throat: float, rib: int | None,
          ember_rows: int) -> None:
    """A flared engine bell in dark metal from row y_exit up to row y_throat: an optional raised rib, a
    steel lip with the glowing inside showing through the mouth, and a hot ring at the throat."""
    hw = _bell_half_width(y_exit, y_throat, r_exit, r_throat)
    g.lathe(y_exit, y_throat, hw, "metal_dark", top_light=False)
    if rib is not None:
        collar(g, rib, rib, "metal")
    hot = glow("flame_mid", style.EMBER_GLOW)
    # the throat: the top rows of the bell glow like a pilot light (shading kept)
    for y in range(y_throat - ember_rows + 1, y_throat + 1):
        r = hw(y + 0.5)
        x0, x1 = math.floor(g.cx - r + 0.5), math.ceil(g.cx + r - 0.5) - 1
        g.recolor(x0, y, x1, y, "ember")
        g.glow[g._box(x0, y, x1, y)] = hot
    # the mouth, seen from a little below: a steel lip ring, and inside it the glowing far wall
    r = hw(y_exit + 0.5)
    x0, x1 = math.floor(g.cx - r + 0.5), math.ceil(g.cx + r - 0.5) - 1
    collar(g, y_exit, y_exit + 3, "steel", x0, x1, shadow=False)
    for y, inset, shade in ((y_exit + 1, 2, MID), (y_exit + 2, 3, DARK)):
        for x in range(x0 + inset, x1 - inset + 1):
            g.px(x, y, "ember", DARK if x > g.cx + r * 0.45 else shade, glow=hot)


# ---------------------------------------------------------------------------
# The tall tank
# ---------------------------------------------------------------------------
def draw_tank_l(g: Grid) -> None:
    """Tall Tank: a cool-white cylinder with a coral decal band, ring seams, a teal gauge and a filler cap."""
    W, H = g.w, g.h
    g.lathe(0, H - 1, W / 2.0, "hull_alt", top_light=False)
    # the decal: a broad coral band near the top with a pinstripe under it
    g.band(46, 51, "trim")
    g.band(43, 43, "trim")
    # two panel seams round the drum
    g.seam(22)
    g.seam(38)
    # a teal sight gauge on the lit side: a framed strip with tick marks
    x0, x1, y0, y1 = 5, 9, 6, 18
    g.recolor(x0, y0, x1, y1, "trim_alt")
    g.shift(x0, y0, x1, y0, 2)
    g.shift(x0, y1, x1, y1, 2)
    g.shift(x0, y0, x0, y1, 2)
    g.shift(x1, y0, x1, y1, 2)
    for y in (9, 12, 15):
        g.hline(y, x0 + 1, x0 + 2, "trim_alt", DEEP)
    # the filler cap on the shadow side, as on the short tank
    x, y = 23, 9
    g.hline(y + 3, x + 1, x + 2, "hull_alt", DEEP)
    g.hline(y, x + 1, x + 2, "hull_alt", DEEP)
    g.vline(x, y + 1, y + 2, "hull_alt", DEEP)
    g.vline(x + 3, y + 1, y + 2, "hull_alt", DEEP)
    g.px(x + 1, y + 2, "steel", LIGHT)
    g.px(x + 2, y + 2, "steel", MID)
    g.px(x + 1, y + 1, "steel", MID)
    g.px(x + 2, y + 1, "steel", DARK)
    # collars top and bottom, each with a row of rivets
    collar(g, 0, COLLAR_PX - 1)
    collar(g, H - COLLAR_PX, H - 1)
    g.rivets(1, step=4)
    g.rivets(H - 2, step=4)


# ---------------------------------------------------------------------------
# The pod
# ---------------------------------------------------------------------------
POD_DRUM = 8              # rows 0..POD_DRUM-1 are the full-width base; the cone rises from here to a point
POD_WINDOW = (16.0, 16.0, 12, 8)   # porthole centre x, y (pixel corners), frame and glass diameters


def draw_pod(g: Grid) -> None:
    """Lantern Pod: a cream capsule whose cone rises to a sharp point, with one big round porthole that
    glows (a little flame burns in it while config.HOOK_LANTERN is on), a coral heat-shield band and tip."""
    W, H = g.w, g.h
    R = W / 2.0
    g.lathe(0, POD_DRUM - 1, R, "hull", top_light=False)
    g.lathe(POD_DRUM, H - 1, ogive(POD_DRUM, H, R, tip=0.6, needle=1.0, shoulder=2.0), "hull")
    collar(g, 0, COLLAR_PX - 1)
    g.band(COLLAR_PX, COLLAR_PX + 2, "trim")              # the heat-shield band
    g.rivets(1, step=4)                                   # rivets round the collar, as on the tanks
    g.seam(POD_DRUM, steps=1)                             # the shoulder where the cone sits on the drum
    g.band(H - 6, H - 1, "trim")                          # the coral tip
    g.seam(H - 7)
    _porthole(g, *POD_WINDOW)


def _porthole(g: Grid, cx: float, cy: float, d_frame: int, d_glass: int) -> None:
    """A round window: a steel frame lit from the upper left round warm glowing glass."""
    frame = _disc(cx, cy, d_frame)
    glass = set(_disc(cx, cy, d_glass))
    # the frame's shadow on the hull, one pixel down and to the right
    for x, y in {(x + 1, y - 1) for x, y in frame} - set(frame):
        if g.opaque(x, y):
            g.shift(x, y, x, y, 1)
    for x, y in frame:
        if (x, y) in glass:
            continue
        f = _lit(x, y, cx, cy)
        outer = math.hypot(x + 0.5 - cx, y + 0.5 - cy) > (d_frame + d_glass) / 4.0
        if outer:
            shade = LIGHT if f > 0.3 else (DARK if f < -0.3 else MID)
        else:                                             # the inner lip faces the other way
            shade = DARK if f > 0.3 else (LIGHT if f < -0.3 else MID)
        g.px(x, y, "steel", shade)
    warm = glow("window_glow", style.WINDOW_GLOW)
    rim = glow("window_glow", style.WINDOW_GLOW * 0.6)
    r = d_glass / 2.0
    for x, y in glass:
        q = math.hypot(x + 0.5 - cx, y + 0.5 - cy) / r
        f = _lit(x, y, cx, cy)
        edge = q > 0.72
        shade = DARK if (edge and f > 0.2) else MID       # the frame shades the top of the glass
        g.px(x, y, "glass", shade, glow=rim if edge else warm)
    if config.HOOK_LANTERN:                               # the little flame burning inside
        core = glow("flame_core", 1.0)
        bx, by = int(math.floor(cx)) - 1, int(math.floor(cy)) - 2
        for x, y in ((bx, by), (bx + 1, by), (bx, by + 1), (bx + 1, by + 1), (bx, by + 2), (bx + 1, by + 2),
                     (bx + 1, by + 3)):
            g.px(x, y, "glass", HI, glow=core)


# ---------------------------------------------------------------------------
# Engines
# ---------------------------------------------------------------------------
ENGINE_HOUSING = 18       # the bell engine's full-width housing starts here (side parts grip from y 17)


def draw_engine(g: Grid) -> None:
    """Bell Engine: a metal housing with a teal band and a radiator grille, over a big flared dark bell
    with a glowing throat and a steel lip (mouth 26 px wide, its centre about 1.6 px up)."""
    W, H = g.w, g.h
    R = W / 2.0
    hb = ENGINE_HOUSING
    # the bell, then the thrust structure that narrows from the housing down to the throat
    _bell(g, 0, hb - 4, 13.0, 4.0, rib=7, ember_rows=2)
    g.lathe(hb - 3, hb - 1, lambda y: 6.0 + (y - (hb - 3)) * 3.0, "metal", top_light=False)
    g.shift(-g.m, hb - 3, g.w + g.m, hb - 1, 1)           # it faces down, in the housing's shadow
    # the housing
    g.lathe(hb, H - 1, R, "metal", top_light=False)
    collar(g, hb, hb + 1, "metal_dark")                    # the heavy ring at its foot
    g.rivets(hb + 3, step=4)
    g.band(hb + 5, hb + 6, "trim_alt")                     # the teal band
    for x in (10, 13, 16, 19, 22):                         # the radiator grille
        g.vseam(x, hb + 8, hb + 9, steps=2)
    collar(g, H - COLLAR_PX, H - 1)


def draw_engine_s(g: Grid) -> None:
    """Wick Engine: a mount plate, two little teal fuel spheres and a small bell (mouth 14 px wide)."""
    W, H = g.w, g.h
    R = W / 2.0
    _ball(g, 5.0, 7.0, 8, "trim_alt")
    _ball(g, 27.0, 7.0, 8, "trim_alt")
    _bell(g, 0, 8, 7.0, 3.0, rib=None, ember_rows=2)
    g.lathe(9, 10, lambda y: 4.0 + (y - 9) * 3.0, "metal", top_light=False)
    g.shift(-g.m, 9, g.w + g.m, 10, 1)
    g.lathe(11, H - 1, R, "metal", top_light=False)
    collar(g, 11, 11, "metal_dark")
    collar(g, H - COLLAR_PX, H - 1)


# ---------------------------------------------------------------------------
# Structure
# ---------------------------------------------------------------------------
def draw_decoupler(g: Grid) -> None:
    """Ring Decoupler: two metal rings round a dark waist striped with a cream hazard band (where it splits)."""
    W, H = g.w, g.h
    R = W / 2.0
    ring = 4
    g.lathe(0, H - 1, lambda y: R if (y < ring or y > H - 1 - ring) else R - 1.0, "metal_dark", top_light=False)
    collar(g, 0, ring - 1, "metal")
    collar(g, H - ring, H - 1, "metal")
    # the hazard band: 45-degree stripes, three pixels on, three off
    for y in range(ring + 1, H - ring - 1):
        sp = g.span(y)
        for x in range(sp[0], sp[1] + 1):
            if (x + y) % 6 < 3:
                g.recolor(x, y, x, y, "hull")
    g.rivets(1, step=4)
    g.rivets(H - 3, step=4)


def draw_girder(g: Grid) -> None:
    """Girder: an open box truss between two end plates. The near lattice is steel; the far side's lattice
    shows through it, dimmer, against the shadowed inside."""
    W, H = g.w, g.h
    plate = 2
    lo, top = plate, H - plate                             # the lattice fills rows lo .. top - 1
    g.rect(0, lo, W - 1, top - 1, "metal_dark", DEEP)      # the inside of the box, in shadow

    def strut(x_a: float, y_a: float, x_b: float, y_b: float, ramp: str, left: int, right: int) -> None:
        """A strut two pixels thick between two lattice vertices (its left edge from (x_a, y_a))."""
        g.poly([(x_a, y_a), (x_a + 1, y_a), (x_b + 1, y_b), (x_b, y_b)], ramp, left)
        g.poly([(x_a + 1, y_a), (x_a + 2, y_a), (x_b + 2, y_b), (x_b + 1, y_b)], ramp, right)

    xs = [4, 10, 16, 22, 28]                               # two rows up per pixel across: clean steps
    for i in range(4):                                     # the far side: the mirrored zigzag, dim
        ya, yb = (top, lo) if i % 2 == 0 else (lo, top)
        strut(xs[i], ya, xs[i + 1], yb, "metal", DARK, DARK)
    for i in range(4):                                     # the near side: lit where it faces the light
        rising = i % 2 == 0
        ya, yb = (lo, top) if rising else (top, lo)
        strut(xs[i], ya, xs[i + 1], yb, "steel", LIGHT if rising else MID, MID)
    g.rect(0, lo, 2, top - 1, "steel", MID)                # the corner posts
    g.vline(1, lo, top - 1, "steel", LIGHT)
    g.rect(W - 3, lo, W - 1, top - 1, "steel", DARK)
    g.rect(0, 0, W - 1, plate - 1, "metal", MID)           # the end plates
    g.rect(0, top, W - 1, H - 1, "metal", MID)
    g.hline(H - 1, 0, W - 1, "metal", LIGHT)
    g.rivets(H - 1, step=4)


PIXEL_STACK: dict[str, Callable[[Grid], None]] = {
    "nose": draw_nose,
    "tank_s": draw_tank_s,
    "tank_l": draw_tank_l,
    "pod": draw_pod,
    "engine": draw_engine,
    "engine_s": draw_engine_s,
    "decoupler": draw_decoupler,
    "girder": draw_girder,
}

__all__ = ["PIXEL_STACK", "COLLAR_PX", "draw_nose", "draw_tank_s", "draw_tank_l", "draw_pod", "draw_engine",
           "draw_engine_s", "draw_decoupler", "draw_girder"]
