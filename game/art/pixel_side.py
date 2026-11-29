"""Pixel drawers for the side-mounted parts (booster, fin, leg) and the safety parts (parachute, canister,
escape tower).

Read the style guide in game/art/pixel.py first. Side parts are one cell (16 art
pixels) wide and drawn for the RIGHT-hand side of the rocket: the hull they hang
on is just left of x = 0 and they reach out toward +x. Roots and brackets poke
left into the margin (x down to -style.PIXEL_MARGIN) so they tuck under the
hull; the baker mirrors the whole picture for the left-hand side, so its baked
light flips there (accepted). Side parts grip the hull at or above GRIP_Y
(side_parts.FIN_ROOT_BOTTOM, 1.02 cells), so they also work beside the bell
engine. Side parts are not stack parts: every edge of their silhouette gets the
inner line.

The safety parts are two-wide STACK parts (the hull axis at g.cx = 16.0) that sit
on a pod or a canister: the parachute's mount ring and the tower's base ring
reach down into the margin (y down to -4) to tuck over the part below, which
is composed first. Nothing here glows except the booster's throat and mouth.

Each drawer is `draw_<id>(g: Grid) -> None`; it is registered in PIXEL_SIDE.
The README's geometry table holds: booster mouth centre y 1.3 (12 px wide),
leg foot underside on row 0, every grip at y >= GRIP_Y.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from . import style
from .pixel import DARK, DEEP, HI, LIGHT, MID, Grid, collar, cyl_shades, glow, ogive  # noqa: F401
from .side_parts import FIN_ROOT_BOTTOM

GRIP_Y = math.ceil(FIN_ROOT_BOTTOM * style.ART_PX)     # 17: the lowest art row a side part may grip the hull at
EMBER = ("flame_mid", style.EMBER_GLOW)                 # the idle glow of the booster's throat and mouth

Point = tuple[float, float]


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def _rows(table: dict[int, float]) -> Callable[[float], float]:
    """A lathe half-width from a table of whole rows (y -> half-width px); rows not in it stay empty."""
    return lambda yc: float(table.get(math.floor(yc), 0.0))


def _bezier(p0: Point, p1: Point, p2: Point, n: int) -> list[Point]:
    """n points along a quadratic curve from p0 to p2, pulled toward p1 (both ends included)."""
    out = []
    for i in range(n):
        t = i / (n - 1)
        a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
        out.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return out


def _strut(g: Grid, a: Point, b: Point, width: int, ramp: str, shades: Sequence[int] | None = None) -> None:
    """A straight round rod from a to b (a steep one: it is filled row by row), `width` pixels across,
    shaded as a cylinder lit from the left unless `shades` (one per column, left first) is given."""
    (xa, ya), (xb, yb) = a, b
    sh = cyl_shades(width) if shades is None else shades
    for y in range(math.floor(min(ya, yb)), math.ceil(max(ya, yb))):
        t = (y + 0.5 - ya) / (yb - ya)
        x0 = math.floor(xa + (xb - xa) * t - width / 2.0 + 0.5)
        for i in range(width):
            g.px(x0 + i, y, ramp, int(sh[i]))


def _rod(g: Grid, a: Point, b: Point, thick: float, ramp: str) -> np.ndarray:
    """A straight round rod from a to b at any angle, `thick` pixels across (measured square to it):
    its side that faces the upper-left light LIGHT, its far side DARK, MID between. Returns its mask."""
    (xa, ya), (xb, yb) = a, b
    length = math.hypot(xb - xa, yb - ya)
    nx, ny = -(yb - ya) / length, (xb - xa) / length
    if ny - nx < 0:                                     # the normal that faces the upper-left light
        nx, ny = -nx, -ny
    h = thick / 2.0
    mask = g._poly_mask([(xa + nx * h, ya + ny * h), (xb + nx * h, yb + ny * h),
                         (xb - nx * h, yb - ny * h), (xa - nx * h, ya - ny * h)])
    xs, ys = g.coords()
    u = ((xs + 0.5 - xa) * nx + (ys + 0.5 - ya) * ny) / h
    for shade, sel in ((LIGHT, u > 0.34), (DARK, u < -0.34), (MID, np.abs(u) <= 0.34)):
        for r, c in zip(*np.nonzero(mask & sel)):
            g.px(int(c) - g.m, g.h + g.m - 1 - int(r), ramp, shade)
    return mask


def _bar(g: Grid, x0: int, y0: int, x1: int, y1: int, ramp: str) -> None:
    """A flat bar or plate lit from above: its top row LIGHT, its bottom row DARK, MID between."""
    g.rect(x0, y0, x1, y1, ramp, MID)
    g.hline(max(y0, y1), x0, x1, ramp, LIGHT)
    if y1 != y0:
        g.hline(min(y0, y1), x0, x1, ramp, DARK)


def _ring_masks(g: Grid, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(edge, inner): a shape's 4-connected edge pixels (selout's line) and the line just inside it."""
    p = np.pad(mask, 1)
    full = p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    edge = mask & ~full
    q = np.pad(edge, 1)
    touch = q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]
    return edge, mask & ~edge & touch


def _dist_to(g: Grid, line: Sequence[Point]) -> np.ndarray:
    """Distance (art px) from every pixel centre of the grid to a polyline."""
    xs, ys = g.coords()
    px, py = xs + 0.5, ys + 0.5
    best = np.full(xs.shape, np.inf)
    for (xa, ya), (xb, yb) in zip(line, line[1:]):
        dx, dy = xb - xa, yb - ya
        t = np.clip(((px - xa) * dx + (py - ya) * dy) / max(dx * dx + dy * dy, 1e-9), 0.0, 1.0)
        best = np.minimum(best, np.hypot(px - (xa + t * dx), py - (ya + t * dy)))
    return best


def _set(g: Grid, mask: np.ndarray, ramp: str | None = None, shade: int | None = None) -> None:
    """Repaint the drawn pixels under a grid-shaped mask: a new ramp (shade kept) and/or a new shade."""
    for r, c in zip(*np.nonzero(mask & g.drawn)):
        x, y = int(c) - g.m, g.h + g.m - 1 - int(r)
        if ramp is not None:
            g.recolor(x, y, x, y, ramp)
        if shade is not None:
            g.shade[r, c] = shade


# ---------------------------------------------------------------------------
# Kindling Booster: 1 x 4 cells (16 x 64 art px)
# ---------------------------------------------------------------------------
BOOSTER_R = 7            # body half-width: x 1..14, a one-pixel slit between it and the hull
BOOSTER_BELL = {0: 6, 1: 6, 2: 6, 3: 5, 4: 5, 5: 4, 6: 4, 7: 3}   # nozzle half-width per row: a flared bell,
                                                                  # its mouth 12 px wide round y 1.3
BOOSTER_BODY = (8, 43)   # cream body rows
BOOSTER_NOSE = 44        # the pointed coral nose runs from here to the top edge (64)
BOOSTER_CLAMPS = ((GRIP_Y, GRIP_Y + 2), (41, 43))   # steel straps whose arms reach under the hull


def draw_booster(g: Grid) -> None:
    """Kindling Booster: a slim cream rocket with a long needle-pointed coral nose, coral stripes, two
    clamp straps that reach under the hull, and its own small bell with an ember throat and mouth."""
    top = g.h
    body0, body1 = BOOSTER_BODY
    # the arms of the clamps first: they bridge the slit and tuck under the hull
    for y0, y1 in BOOSTER_CLAMPS:
        _bar(g, -g.m, y0, 1, y1, "steel")
    # the nozzle: a small flared bell, an ember lip inside its mouth and a glowing throat
    g.lathe(0, 7, _rows(BOOSTER_BELL), "metal_dark")
    collar(g, 3, 3, "steel")                                             # one stiffening rib
    g.hline(1, 3, 12, "ember", MID, glow=glow(*EMBER))                 # the hot mouth, seen just inside the rim
    g.hline(7, 5, 10, "ember", LIGHT, glow=glow(*EMBER))               # the throat, where the bell meets the body
    # the body and the nose
    g.lathe(body0, body1, BOOSTER_R, "hull", top_light=False)
    g.lathe(BOOSTER_NOSE, top - 1, ogive(BOOSTER_NOSE, top, BOOSTER_R, needle=1.5, shoulder=2.0), "trim")
    g.band(56, top - 1, "hull")                                          # a cream tip, as on the nose cone
    g.seam(55)
    # rings and straps
    collar(g, body0, body0 + 2)                                          # the tail ring over the nozzle
    for y0, y1 in BOOSTER_CLAMPS:
        collar(g, y0, y1)
    g.rivets(body0 + 1, step=4)
    g.rivets(GRIP_Y + 1, step=4)
    # the decals: a teal pinstripe low down and a band of three coral stripes
    g.band(12, 13, "trim_alt")
    for y in (28, 32, 36):
        g.band(y, y + 1, "trim")
    g.seam(23)                                                           # one ring seam between the decals


# ---------------------------------------------------------------------------
# Fin: 1 x 2 cells (16 x 32 art px)
# ---------------------------------------------------------------------------
FIN_ROOT_TOP = 32        # the leading edge leaves the hull at the top of the cell
FIN_TIP = (16.0, 0.0)    # the point, swept back to the bottom outer corner
FIN_LEAD_PULL = (11.0, 29.0)   # the leading edge bows out toward this point ...
FIN_TRAIL_PULL = (5.0, 5.0)    # ... and the trailing edge toward this one: a broad blade with a sharp point
FIN_TIP_CREAM = 7.0            # the cream tip: pixels this close to the point
FIN_STRIPE = (9.0, 11.0)       # and a cream stripe across the blade, this far from the point


def draw_fin(g: Grid) -> None:
    """Fin: a broad coral blade swept back to a sharp point, bevelled (lit along the leading edge,
    shadowed along the trailing edge), a cream tip and a cream stripe across it, a riveted steel root."""
    lead = _bezier((0.0, FIN_ROOT_TOP), FIN_LEAD_PULL, FIN_TIP, 15)
    trail = _bezier(FIN_TIP, FIN_TRAIL_PULL, (0.0, float(GRIP_Y)), 15)
    g.poly([(-g.m, FIN_ROOT_TOP)] + lead + trail[1:] + [(-g.m, GRIP_Y)], "trim")
    blade = g.drawn.copy()
    _, inner = _ring_masks(g, blade)
    d_lead, d_trail = _dist_to(g, lead), _dist_to(g, trail)
    xs, ys = g.coords()
    lit = inner & (d_lead < d_trail) & (xs >= 3)
    _set(g, lit, shade=LIGHT)                                            # the bevel that faces the light
    _set(g, inner & (d_trail <= d_lead) & (xs >= 3), shade=DARK)       # the bevel that faces away
    _set(g, lit & (ys >= 21), shade=HI)                                  # one glint near the root
    # the cream tip and the stripe across the blade (decals: the shading under them is kept)
    d_tip = np.hypot(xs + 0.5 - FIN_TIP[0], ys + 0.5 - FIN_TIP[1])
    _set(g, blade & ((d_tip < FIN_TIP_CREAM) | ((d_tip >= FIN_STRIPE[0]) & (d_tip < FIN_STRIPE[1]))), ramp="hull")
    # the root fairing that bolts to the hull, with three rivets
    g.recolor(-g.m, GRIP_Y, 2, FIN_ROOT_TOP - 1, "steel")
    g.vseam(3, GRIP_Y, FIN_ROOT_TOP - 1)
    for y in (21, 25, 29):
        g.px(1, y, "steel", HI)
        g.px(1, y - 1, "steel", DARK)


# ---------------------------------------------------------------------------
# Landing Leg: 1 x 2 cells (16 x 32 art px)
# ---------------------------------------------------------------------------
LEG_ANKLE = (12.0, 6.0)        # the bottom of the main strut, over the foot
LEG_UPPER = (-2.0, 28.0)       # the main strut's mount, under the hull
LEG_LOWER = (-2.0, 18.0)       # the stay's mount, at GRIP_Y and up
LEG_STAY_AT = 0.55             # the stay meets the main strut this far down it
LEG_SLEEVE = 0.45              # the cream sleeve covers this much of the main strut
LEG_THICK = (5.0, 7.0, 4.0)    # piston, sleeve and stay thickness, square to each rod
LEG_FOOT = (5, 15)             # the foot pad's columns; its underside is row 0


def draw_leg(g: Grid) -> None:
    """Landing Leg: a fat cream sleeve with a teal band over a steel piston, held out by a dark stay,
    on a round knuckle over a wide, chamfered foot pad; two steel mounts tuck under the hull."""
    (ux, uy), (ax, ay) = LEG_UPPER, LEG_ANKLE
    piston, sleeve, stay = LEG_THICK

    def along(t: float) -> Point:
        return ux + (ax - ux) * t, uy + (ay - uy) * t

    _rod(g, LEG_LOWER, along(LEG_STAY_AT), stay, "metal_dark")          # the stay, behind
    _rod(g, LEG_UPPER, (ax, ay + 1), piston, "steel")
    cover = _rod(g, LEG_UPPER, along(LEG_SLEEVE), sleeve, "hull")
    xs, ys = g.coords()                                                  # the teal band round the sleeve
    length = math.hypot(ax - ux, ay - uy)
    s = ((xs + 0.5 - ux) * (ax - ux) + (ys + 0.5 - uy) * (ay - uy)) / length
    _set(g, cover & (s >= 6.0) & (s < 8.0), ramp="trim_alt")
    # the mounts (they reach under the hull), each with a bolt head
    _bar(g, -g.m, 25, 1, 30, "steel")
    _bar(g, -g.m, GRIP_Y, 1, GRIP_Y + 4, "steel")
    g.px(0, 28, "steel", HI)
    g.px(0, GRIP_Y + 2, "steel", HI)
    g.erase(-g.m, -g.m, -1, GRIP_Y - 1)                                 # nothing grips the hull below GRIP_Y
    # the foot pad: a flat disc seen side on, chamfered, its top lit, and the post up to the knuckle
    f0, f1 = LEG_FOOT
    g.rect(f0 + 1, 0, f1 - 1, 2, "metal_dark", MID)
    g.hline(2, f0 + 1, f1 - 1, "steel", LIGHT)
    g.hline(1, f0, f1, "metal_dark", MID)
    g.hline(0, f0, f1, "metal_dark", DARK)
    kx = int(ax) - 1
    g.rect(kx - 1, 3, kx + 1, int(ay), "metal", MID)
    g.vline(kx - 1, 3, int(ay), "metal", LIGHT)
    g.vline(kx + 1, 3, int(ay), "metal", DARK)
    # the knuckle: a round 4 x 4 joint, its corners off, lit from the upper left
    ky = int(ay) - 1
    g.rect(kx - 2, ky + 1, kx + 1, ky + 2, "metal_dark", MID)
    g.hline(ky, kx - 1, kx, "metal_dark", DARK)
    g.hline(ky + 3, kx - 1, kx, "metal_dark", MID)
    g.px(kx - 1, ky + 2, "steel", LIGHT)
    g.px(kx + 1, ky + 1, "metal_dark", DARK)


# ---------------------------------------------------------------------------
# Parachute: 2 x 1 cells (32 x 16 art px), a stack part
# ---------------------------------------------------------------------------
CHUTE_R = 5              # the housing's half-width: x 11..20, as wide as the pod's point four rows down
CHUTE_CAP = 10           # the pointed cap runs from here to the top edge


def draw_parachute(g: Grid) -> None:
    """Parachute: a slim coral housing for the folded chute, a dark ring that slips over the point of the
    part below, a cream strap with a steel buckle, and a pointed cap with a cream tip."""
    top = g.h
    g.lathe(-g.m, CHUTE_CAP - 1, CHUTE_R, "trim", top_light=False)
    g.lathe(CHUTE_CAP, top - 1, ogive(CHUTE_CAP, top, CHUTE_R, tip=0.6, needle=1.6, shoulder=1.8), "trim")
    g.band(-g.m, -2, "metal_dark")                                        # the ring over the part below
    collar(g, -1, 0, "steel")
    g.band(4, 5, "hull")                                                  # the strap that holds it packed
    g.seam(3)
    g.rect(15, 4, 16, 5, "steel", MID)                                    # its buckle
    g.px(15, 5, "steel", HI)
    collar(g, CHUTE_CAP - 1, CHUTE_CAP - 1, "steel")                      # the seam under the cap
    g.band(top - 3, top - 1, "hull")                                      # the cream tip
    g.rivets(-1, step=3)


# ---------------------------------------------------------------------------
# Sample Canister: 2 x 1 cells (32 x 16 art px), a stack part
# ---------------------------------------------------------------------------
def draw_canister(g: Grid) -> None:
    """Sample Canister: a squat cool-white drum, a quilted teal insulation band, a cream label with a
    cold little window, two dark latches over the lid seam, steel collars top and bottom."""
    W, H = g.w, g.h
    g.lathe(0, H - 1, W / 2.0, "hull_alt", top_light=False)
    # the quilted band: teal, stitched in short deep lines either side of the label
    g.band(4, 10, "trim_alt")
    for x in (3, 7, 24, 28):
        g.vseam(x, 6, 8, steps=2)
    g.seam(3)
    # the label plate with a window
    g.rect(11, 5, 20, 9, "hull", MID)
    g.hline(9, 11, 20, "hull", LIGHT)
    g.vline(11, 5, 9, "hull", LIGHT)
    g.hline(5, 11, 20, "hull", DARK)
    g.rect(14, 6, 17, 7, "trim_alt", DARK)
    g.px(14, 7, "trim_alt", LIGHT)
    # collars, rivets, and the latches over the lid seam
    collar(g, 0, 2)
    collar(g, H - 3, H - 1)
    g.rivets(1, step=4)
    for x in (5, 25):
        g.rect(x, 11, x + 1, 14, "metal_dark", MID)
        g.vline(x, 11, 14, "metal_dark", LIGHT)
        g.px(x, 14, "metal_dark", HI)


# ---------------------------------------------------------------------------
# Escape Tower: 2 x 2 cells (32 x 32 art px), a stack part
# ---------------------------------------------------------------------------
TOWER_MOTOR = (13, 23)     # the motor's rows; the lattice stands under it, the cap and spike above
TOWER_FRAME = (6.0, 4.0)   # the lattice's half-width at its foot and under the motor
TOWER_BAYS = 2             # bays of the lattice, each with one brace (a zig-zag: no crossings to clot)
TOWER_FOOT = (4, 7)        # half-widths of the dark cap that slips over the point below, and the steel ring


def draw_escape_tower(g: Grid) -> None:
    """Escape Tower: a tapering steel lattice on a ring and a dark cap that slips over the point below,
    a slim cream motor with coral bands and two canted nozzles, and a coral cap ending in a needle spike."""
    top = g.h
    m0, m1 = TOWER_MOTOR
    lo, hi = TOWER_FRAME
    # the lattice as a pixel artist draws one this small: a tapering panel whose gaps are the deep shadow
    # of the far side, steel legs down both edges, a steel rung and a zig-zag of steel braces
    g.lathe(0, m0 - 1, lambda yc: lo + (hi - lo) * yc / m0, "metal_dark", top_light=False)
    g.shift(-g.m, 0, g.w + g.m - 1, m0 - 1, DEEP)
    for y in range(m0):
        left, right = g.span(y)
        g.px(left, y, "steel", MID)
        g.px(left + 1, y, "steel", LIGHT)
        g.hline(y, right - 1, right, "steel", DARK)
    rungs = [round(i * m0 / TOWER_BAYS) for i in range(TOWER_BAYS + 1)]
    for i in range(TOWER_BAYS):
        y0, y1 = rungs[i], rungs[i + 1] - 1
        if i > 0:
            left, right = g.span(y0)
            g.hline(y0, left + 1, right - 1, "steel", MID)
            y0 += 1
        n = max(y1 - y0, 1)
        for k in range(y1 - y0 + 1):                        # one brace per bay, leaning the other way each bay
            left, right = g.span(y0 + k)
            a, b = left + 2, right - 2
            g.px(round(a + (b - a) * k / n) if i % 2 == 0 else round(b - (b - a) * k / n), y0 + k, "steel", MID)
    # the foot: a dark cap over the point of the part below, under a lit steel ring
    cap, ring = TOWER_FOOT
    g.lathe(-g.m, -2, cap, "metal_dark", top_light=False)
    g.lathe(-1, 0, ring, "steel", top_light=False)
    collar(g, -1, 0, "steel", shadow=False)
    # the canted nozzles at the foot of the motor, pointing down and out
    for x0, x1, tip in ((11, 12, 11), (19, 20, 20)):
        g.rect(x0, m0, x1, m0 + 1, "metal_dark", MID)
        g.px(tip, m0 - 1, "metal_dark", DARK)
    # the motor: a slim cream rocket with coral rescue bands and dark rings
    g.lathe(m0, m1, 3.0, "hull", top_light=False)
    g.band(16, 17, "trim")
    g.band(20, 21, "trim")
    collar(g, m0, m0 + 1, "metal")
    collar(g, m1, m1, "metal")
    # the cap and its spike
    g.lathe(m1 + 1, top - 1, ogive(m1 + 1, top, 3.0, tip=0.6, needle=2.4, shoulder=1.6), "trim")
    g.band(top - 3, top - 1, "steel")


PIXEL_SIDE: dict[str, Callable[[Grid], None]] = {
    "booster": draw_booster,
    "fin": draw_fin,
    "leg": draw_leg,
    "parachute": draw_parachute,
    "canister": draw_canister,
    "escape_tower": draw_escape_tower,
}

__all__ = ["PIXEL_SIDE", "GRIP_Y", "draw_booster", "draw_fin", "draw_leg", "draw_parachute", "draw_canister",
           "draw_escape_tower"]
