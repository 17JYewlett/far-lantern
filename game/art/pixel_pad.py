"""Pixel drawers for the launch pad and the open parachute canopy (not parts).

Read the style guide in game/art/pixel.py first. Keys of PIXEL_PAD:

    "pad"     the launch pad on a 128 x 96 grid (style.PAD_SIZE_CELLS at style.ART_PX per cell),
              origin bottom centre (x = 64 is the ground point under the rocket). Keep the layout
              of game/art/pad.py and the README's geometry table: platforms PAD_DECK_CELLS tall
              (y 0..4) either side of the trench, the blast plate PAD_PLATE_CELLS tall (y 0),
              the gantry on the left, the lantern the one strong glow.
    "canopy"  the open canopy on a 48 x 55 grid (CANOPY_CELLS at style.CANOPY_ART_PX per cell,
              the lines meeting at the bottom centre). render_canopy() bakes at 24 ppm in flight,
              so each art pixel is 2 x 2 texels, the sprite shader's block.

Each drawer is `draw_<name>(g: Grid) -> None`. The grid has no margin and is
not a stack part (every edge gets the inner line); the finished sprite is inked.
Until a key is here, the smooth drawing is used.

How the outline shapes these two pictures: both are lone sprites, so every
pixel next to a transparent one becomes ink. A member two pixels thick or less
is ink all through; one three thick shows a one-pixel core of its colour
between two ink lines. So the gantry's lattice, the arm, the poles and the
sphere's legs are three or four pixels thick and read as outlined kit parts,
while the canopy's rigging lines are one pixel thick and read as ink
strings. Where one shape rests on another inside the
silhouette (a plate on the deck, the pipe on the deck) nothing is inked, so
the drawers paint the contact line themselves, a DEEP row.

The pad (left to right): a pennant on a pole and a coral lattice gantry with
a service arm and its bumper, a jar lantern hanging from a crane hook (the
only strong glow), the flame trench with its blast plate between two hazard-
striped platforms, a feed pipe, a fuel sphere on legs, and a bollard light.
The canopy: a dome of seven coral and cream gores whose seams curve toward
the crown vent, a hem that hangs in points at the line attachments (scallops
between), and the rigging lines meeting at a swivel at the bottom centre.
"""
from __future__ import annotations

import math
from typing import Callable

import numpy as np

from . import style
from .pixel import DARK, DEEP, HI, LIGHT, MID, Grid, glow

# --- the pad's layout, in art pixels (style.ART_PX per cell). x from the pad's left edge (the rocket's
# --- ground point is x = 64), y up from the ground. Ranges are inclusive rows or columns. -------------
PX = style.ART_PX
DECK_TOP = int(round(style.PAD_DECK_CELLS * PX)) - 1   # 4: the platforms are rows 0..4
PLATE_TOP = max(0, int(round(style.PAD_PLATE_CELLS * PX)) - 1)   # 0: the blast plate is row 0
TRENCH_HALF = style.PAD_TRENCH_HALF_CELLS * PX       # 21.6: half the flame trench at the ground
TRENCH_LEAN = 0.34 * PX                               # the trench walls lean out this far by the deck top
DECK_END = (3.70 * PX, 3.52 * PX)                     # the platforms' outer ends from the centre: ground, top
PLATE_OVER = 0.2 * PX                                 # the blast plate runs this far under each platform
DASH = 3                                              # hazard dash width (and gap), slanted one pixel per row
DASH_CORAL = (style.PAD_TRENCH_HALF_CELLS + 0.95) * PX   # dashes this close to the centre are coral, not cream

GANTRY_X = (9, 26)          # the gantry's base and crown plates (0.6..1.6 cells)
POST_L = (10, 13)           # its coral posts, four pixels thick (ink, lit, body, ink)
POST_R = (22, 25)
GANTRY_BASE = (5, 7)        # base plate rows, on the deck
GANTRY_CROWN = (79, 81)     # crown plate rows (top at 4.95 cells)
PANEL = 12                  # one lattice storey: a rung and a braced bay
RUNG = 3                    # rung thickness in rows
BRACE = 1.6                 # half-thickness (px, across x) of a diagonal brace
ARM_ROWS = (58, 61)         # the service arm, 3.72 cells up
ARM_TIP = 46                # last column of its bumper: just short of a two-cell hull (x 48..79)
BUMPER = (43, 54, 63)       # bumper: first column, bottom row, top row
STAY = ((26, 47), (42, 57))  # the diagonal stay under the arm: from the right post to under the bumper
MAST_X = (17, 19)           # the lantern crane: a mast on the crown plate ...
CRANE_ROWS = (90, 92)       # ... and its jib
LANTERN_X = 32              # the lantern's centre column
LANTERN_GLASS = (28, 36, 76, 84)    # x0, x1, y0, y1 of its glass jar
POLE_X = (10, 12)           # the pennant's pole, on the crown plate's left end
PENNANT = ((9.0, 84.0), (9.0, 94.0), (0.0, 90.0))   # its hoist bottom, hoist top and point (pixel corners)
PENNANT_STRIPE = (88, 89)   # the cream stripe along it (rows)
SPHERE = (105.0, 17.0, 8.6)  # fuel sphere: centre x, centre y, radius
SPHERE_BELT = (15, 18)      # its teal belt rows
SPHERE_LEGS = ((98, 101), (109, 112))    # leg feet columns on the deck
PIPE_ROWS = (5, 7)          # the feed pipe lies on the deck ...
PIPE_X = (84, 96)           # ... from its coupling over the trench to the sphere's stand
PIPE_RISER = (94, 96)       # columns of the pipe's riser up into the sphere
BOLLARD_X = (117, 119)      # bollard post columns
BOLLARD_TOP = 10            # top row of the post; the lamp sits on it
BOLLARD_GLOW = 0.85         # its lamp, as a fraction of style.LAMP_GLOW (the lantern stays the strong one)


def _deck(g: Grid) -> None:
    """Two platforms either side of the trench, hazard-striped, and the blast plate between them."""
    cx = g.w / 2.0
    top = DECK_TOP + 1                                       # pixel-corner height of the deck top
    # the blast plate: one dark row the rocket stands on (on the sprite's bottom edge, so it is inked)
    half = TRENCH_HALF + PLATE_OVER
    g.rect(int(round(cx - half)), 0, int(round(cx + half)) - 1, PLATE_TOP, "metal_dark", DARK)
    for side in (-1.0, 1.0):
        ground_in, top_in = cx + side * TRENCH_HALF, cx + side * (TRENCH_HALF + TRENCH_LEAN)
        ground_out, top_out = cx + side * DECK_END[0], cx + side * DECK_END[1]
        g.poly([(ground_out, 0.0), (ground_in, 0.0), (top_in, float(top)), (top_out, float(top))], "metal", MID)
    # the walking surface: the top row faces up (lit), the one under it is the lip's shadow
    g.shift(0, DECK_TOP, g.w - 1, DECK_TOP, -1)
    g.band(DECK_TOP, DECK_TOP, "steel")
    g.shift(0, DECK_TOP - 1, g.w - 1, DECK_TOP - 1, -1)
    g.band(DECK_TOP - 1, DECK_TOP - 1, "steel")
    # hazard dashes on the face (rows 1 .. DECK_TOP - 2), slanting away from the trench
    for y in range(1, DECK_TOP - 1):
        for x in range(g.w):
            if not g.opaque(x, y) or abs(x + 0.5 - cx) < TRENCH_HALF:
                continue
            side = -1 if x + 0.5 < cx else 1
            u = (x + side * y) if side < 0 else (x - side * y)
            if (u // DASH) % 2 == 0:
                near = abs(x + 0.5 - cx) < DASH_CORAL
                g.px(x, y, "trim" if near else "hull", MID)


def _lattice_holes(g: Grid, x0: int, x1: int, y0: int, y1: int, rising: bool) -> None:
    """Cut the two triangular holes of one braced bay (columns x0..x1, rows y0..y1), leaving a diagonal
    brace from one corner to the other: up and to the right if rising, else up and to the left."""
    L, R, B, T = float(x0), float(x1 + 1), float(y0), float(y1 + 1)
    run = (R - L) / (T - B)                                  # x per y along the brace
    t = BRACE
    if rising:      # brace from (L, B) to (R, T): holes above-left and below-right of it
        g.erase_poly([(L, B + t / run), (L, T), (R - t, T)])
        g.erase_poly([(L + t, B), (R, B), (R, T - t / run)])
    else:           # brace from (R, B) to (L, T)
        g.erase_poly([(R, B + t / run), (R, T), (L + t, T)])
        g.erase_poly([(R - t, B), (L, B), (L, T - t / run)])


def _gantry(g: Grid) -> None:
    """The coral lattice tower on the left platform, its service arm, the lantern crane and the pennant."""
    gx0, gx1 = GANTRY_X
    base0, base1 = GANTRY_BASE
    crown0, crown1 = GANTRY_CROWN
    # the tower as one coral box: posts lit from the left, the bracing steel; then the bays are cut out
    g.rect(POST_L[0], base1 + 1, POST_R[1], crown0 - 1, "steel", MID)
    g.rect(POST_L[0], base1 + 1, POST_L[1], crown0 - 1, "trim", MID)
    g.vline(POST_L[0] + 1, base1 + 1, crown0 - 1, "trim", LIGHT)
    g.rect(POST_R[0], base1 + 1, POST_R[1], crown0 - 1, "trim", MID)
    g.vline(POST_R[1] - 1, base1 + 1, crown0 - 1, "trim", DARK)
    bay_x0, bay_x1 = POST_L[1] + 1, POST_R[0] - 1
    y = base1 + 1 + RUNG
    storey = 0
    while y + PANEL - RUNG - 1 < crown0 - RUNG:
        top = y + PANEL - RUNG - 1
        _lattice_holes(g, bay_x0, bay_x1, y, top, rising=storey % 2 == 0)
        g.shift(bay_x0, top + 1, bay_x1, top + 1, -1)       # the rung above the bay: its top faces up
        y += PANEL
        storey += 1
    if crown0 - 1 - y >= RUNG:                               # the last, shorter bay under the crown
        _lattice_holes(g, bay_x0, bay_x1, y, crown0 - 1, rising=storey % 2 == 0)
    # base and crown plates (dark steel slabs, lit top rows), the deck's contact shadow under the base
    g.rect(gx0, base0, gx1, base1, "metal_dark", MID)
    g.hline(base1, gx0, gx1, "metal_dark", LIGHT)
    g.hline(DECK_TOP, gx0, gx1, "metal", DEEP)
    g.rect(gx0, crown0, gx1, crown1, "metal_dark", MID)
    g.hline(crown1, gx0, gx1, "metal_dark", LIGHT)
    g.hline(crown0, gx0, gx1, "metal_dark", DARK)
    # the service arm: a coral beam from the right post, a diagonal steel stay, a cream bumper
    (sx0, sy0), (sx1, sy1) = STAY
    g.poly([(sx0, sy0), (sx0, sy0 + 3.2), (sx1, sy1 + 3.0), (sx1, sy1)], "steel", MID)
    a0, a1 = ARM_ROWS
    g.rect(POST_R[1] - 1, a0, BUMPER[0] - 1, a1, "trim", MID)
    g.hline(a1 - 1, POST_R[1] + 1, BUMPER[0] - 1, "trim", LIGHT)
    g.rect(BUMPER[0], BUMPER[1], ARM_TIP, BUMPER[2], "hull", MID)
    g.vline(BUMPER[0] + 1, BUMPER[1] + 1, BUMPER[2] - 1, "hull", LIGHT)
    # the lantern crane: a mast up from the crown plate and a jib out over the lantern
    m0, m1 = MAST_X
    j0, j1 = CRANE_ROWS
    g.rect(m0, crown1 + 1, m1, j1, "steel", MID)
    g.vline(m0 + 1, crown1 + 1, j1, "steel", LIGHT)
    g.rect(m0, j0, LANTERN_X + 1, j1, "steel", MID)
    g.hline(j1 - 1, m0 + 1, LANTERN_X + 1, "steel", LIGHT)
    # the pennant: a pole with a spike, flying a coral flag with a cream stripe that ends in a point
    p0, p1 = POLE_X
    g.rect(p0, crown1 + 1, p1, j1 + 1, "steel", MID)
    g.vline(p0 + 1, crown1 + 1, j1 + 1, "steel", LIGHT)
    g.vline(p0 + 1, j1 + 2, j1 + 3, "steel", MID)          # a spike on top
    (hx, hy0), (_, hy1), (tx, ty) = PENNANT
    g.poly([(hx, hy0), (hx, hy1), (tx, ty)], "trim", MID)
    g.band(PENNANT_STRIPE[0], PENNANT_STRIPE[1], "hull", 0, int(hx))
    g.shift(0, int(hy1) - 2, int(hx), int(hy1) - 1, -1)    # its upper edge catches the light
    g.shift(0, int(hy0), int(hx), int(hy0) + 1, +1)        # its lower edge is in shade


def _lantern(g: Grid) -> None:
    """A jar lantern hanging from the crane on a wire: a pointed cap, a glowing jar with a flame, a base."""
    x0, x1, y0, y1 = LANTERN_GLASS
    cx = LANTERN_X
    j0 = CRANE_ROWS[0]
    lamp = glow("window_glow", style.LAMP_GLOW)
    core = glow("flame_core", style.LAMP_GLOW)
    # the base plate and the jar
    g.rect(x0 - 1, y0 - 2, x1 + 1, y0 - 1, "metal_dark", MID)
    g.hline(y0 - 1, x0, x1, "metal_dark", LIGHT)
    g.rect(x0, y0, x1, y1, "glass", MID, glow=lamp)
    g.vline(x0 + 1, y0 + 1, y1 - 1, "glass", LIGHT, glow=lamp)
    # two cage bars, shading only (the jar keeps its glow between them)
    g.vline(cx - 2, y0, y1, "metal_dark", DARK)
    g.vline(cx + 2, y0, y1, "metal_dark", DARK)
    # the flame: a teardrop with a pointed tip, white-hot
    for yy, (a, b) in zip(range(y0 + 2, y0 + 7), ((-1, 1), (-1, 1), (-1, 1), (0, 0), (0, 0))):
        g.hline(yy, cx + a, cx + b, "glass", HI, glow=core)
    # the cap: a brim and a pointed roof, whose tip hangs from the jib
    g.rect(x0 - 1, y1 + 1, x1 + 1, y1 + 2, "metal_dark", MID)
    g.hline(y1 + 2, x0, x1, "metal_dark", LIGHT)
    g.poly([(x0 + 0.0, y1 + 3.0), (x1 + 1.0, y1 + 3.0), (cx + 0.5, j0 + 1.0)], "metal_dark", MID)


def _fuel_sphere(g: Grid) -> None:
    """A cool-white fuel sphere with a teal belt on two splayed legs, a feed pipe and a bollard light."""
    sx, sy, r = SPHERE
    # legs first, behind the sphere: splayed steel struts from the deck up under it
    for (f0, f1), lean in zip(SPHERE_LEGS, (2.0, -2.0)):
        g.poly([(f0, DECK_TOP + 1.0), (f1 + 1.0, DECK_TOP + 1.0), (f1 + 1.0 + lean, sy), (f0 + lean, sy)],
               "steel", MID)
        g.hline(DECK_TOP, f0, f1, "metal", DEEP)               # the foot's contact shadow on the deck
    # the feed pipe along the deck and its riser up into the sphere
    p0, p1 = PIPE_ROWS
    g.rect(PIPE_X[0], p0, PIPE_X[1], p1, "steel", MID)
    g.hline(p1, PIPE_X[0], PIPE_X[1], "steel", LIGHT)
    g.rect(PIPE_RISER[0], p0, PIPE_RISER[1], int(sy) - 4, "steel", MID)
    g.vline(PIPE_RISER[0] + 1, p0, int(sy) - 4, "steel", LIGHT)
    g.hline(DECK_TOP, PIPE_X[0], PIPE_X[1], "metal", DEEP)    # the pipe's shadow on the deck
    g.rect(PIPE_X[0] - 1, p0 - 1, PIPE_X[0] + 1, p1 + 1, "metal_dark", MID)   # the coupling over the trench
    # the sphere: a round body shaded row by row (top rows lit), its lower half in shade
    g.lathe(int(sy - r), int(sy + r) - 1, lambda y: math.sqrt(max(r * r - (y - sy) ** 2, 0.0)) + 0.35,
            "hull_alt", axis=sx)
    sx0, sx1 = int(sx - r) - 1, int(sx + r) + 1
    g.shift(sx0, int(sy - r), sx1, int(sy) - 4, +1)
    g.band(SPHERE_BELT[0], SPHERE_BELT[1], "trim_alt", sx0, sx1)
    g.seam(SPHERE_BELT[0] - 1, int(sx - r), int(sx + r))
    # the filler cap on top
    g.rect(int(sx) - 2, int(sy + r) - 1, int(sx) + 1, int(sy + r) + 1, "metal_dark", MID)
    g.hline(int(sy + r) + 1, int(sx) - 2, int(sx) + 1, "metal_dark", LIGHT)
    # the bollard: a short post and a round lamp (a small second glow)
    b0, b1 = BOLLARD_X
    g.rect(b0, DECK_TOP + 1, b1, BOLLARD_TOP, "metal_dark", MID)
    g.vline(b0 + 1, DECK_TOP + 1, BOLLARD_TOP, "metal_dark", LIGHT)
    g.hline(DECK_TOP, b0, b1, "metal", DEEP)
    lamp = glow("window_glow", style.LAMP_GLOW * BOLLARD_GLOW)
    g.rect(b0 - 1, BOLLARD_TOP + 1, b1 + 1, BOLLARD_TOP + 5, "glass", MID, glow=lamp)
    for x, yy in ((b0 - 1, BOLLARD_TOP + 1), (b1 + 1, BOLLARD_TOP + 1), (b0 - 1, BOLLARD_TOP + 5),
                  (b1 + 1, BOLLARD_TOP + 5)):
        g.erase(x, yy, x, yy)
    g.hline(BOLLARD_TOP + 6, b0, b1, "metal_dark", MID)


def draw_pad(g: Grid) -> None:
    """The launch pad, 8 x 6 cells: the deck and trench, the gantry and its lantern, the fuel sphere."""
    _deck(g)
    _gantry(g)
    _lantern(g)
    _fuel_sphere(g)


# --- the canopy (48 x 55 art pixels at style.CANOPY_ART_PX per cell; the lines meet at x 24, y 0) -------
CANOPY_HEM = 0.62           # the hem points' height, as a fraction of the grid's height
CANOPY_HALF = 0.49          # the dome's half-width, as a fraction of the grid's width
CANOPY_GORES = 7            # panels across the visible half (odd: one sits on the centre line)
SCALLOP = 0.32              # how far the hem bows up between two points, as a fraction of their spacing
SCALLOP_MAX = 3.0           # ... but never more than this many pixels
CANOPY_LIGHT = (-0.55, 0.52, 0.65)   # toward the light: upper left, as everywhere
CANOPY_BANDS = (0.80, 0.50, 0.12)    # dot(n, light) above which a pixel is LIGHT, MID, DARK (below: DEEP)
CANOPY_GLINT = 0.95                  # ... and above which it is the one HI glint
VENT_HALF = 3               # the crown vent's half-width in pixels
CANOPY_FULL = 2.6           # the dome's outline is |x|^FULL + y^2 = 1: above 2 its shoulders fill out (inflated)


def draw_canopy(g: Grid) -> None:
    """The open canopy: coral and cream gores on a lit dome, a pointed hem, the lines to a swivel."""
    w, h = g.w, g.h
    cx = w / 2.0
    hem = CANOPY_HEM * h
    half = CANOPY_HALF * w
    height = h - hem
    # the hem points: where the gore seams meet the hem (equal angles round the dome, seen from the side)
    angles = [-math.pi / 2 + k * math.pi / CANOPY_GORES for k in range(CANOPY_GORES + 1)]
    points = [cx + half * math.sin(a) for a in angles]
    # the rigging lines first (behind the canopy): from each hem point to the swivel at the bottom centre
    for px_ in points[1:-1] + [points[0] + 1.0, points[-1] - 1.0]:
        n = int(max(abs(px_ - cx), hem) * 2)
        for i in range(n + 1):
            t = i / n
            x, y = px_ + (cx - px_) * t, hem + (2.0 - hem) * t
            g.px(int(math.floor(x)), int(math.floor(y)), "steel", MID)
    # the dome, pixel by pixel
    L = np.asarray(CANOPY_LIGHT, np.float64)
    L /= np.linalg.norm(L)
    for y in range(int(hem) - 1, h):
        for x in range(w):
            ex = (x + 0.5 - cx) / half
            ey = (y + 0.5 - hem) / height
            if abs(ex) ** CANOPY_FULL + max(ey, 0.0) ** 2 > 1.0:
                continue
            # the hem: between two points it bows up in an arc; at the points it hangs in a sharp tip
            k = max(0, min(len(points) - 2, int(np.searchsorted(points, x + 0.5)) - 1))
            a, b = points[k], points[k + 1]
            u = min(max((x + 0.5 - a) / max(b - a, 1e-6), 0.0), 1.0)
            lift = min(SCALLOP * (b - a), SCALLOP_MAX) * math.sin(math.pi * u)
            if y + 0.5 < hem + lift:
                continue
            nz = math.sqrt(max(1.0 - ex * ex - max(ey, 0.0) ** 2, 0.0))
            n = np.array([ex, max(ey, 0.0), nz])
            d = float(n @ L / max(np.linalg.norm(n), 1e-6))
            shade = HI if d > CANOPY_GLINT else LIGHT if d > CANOPY_BANDS[0] else MID if d > CANOPY_BANDS[1] \
                else DARK if d > CANOPY_BANDS[2] else DEEP
            cos_lat = math.sqrt(max(1.0 - max(ey, 0.0) ** 2, 1e-6))
            phi = math.asin(min(max(ex / cos_lat, -1.0), 1.0))
            gore = int((phi / math.pi + 0.5) * CANOPY_GORES)
            g.px(x, y, "trim" if gore % 2 == 1 else "hull", shade)
    # the skirt: the row just above the hem shows the canopy's inside, in shade
    for x in range(w):
        sp = None
        for y in range(int(hem) - 1, h):
            if g.opaque(x, y) and g.opaque(x, y + 1):
                sp = y
                break
        if sp is not None:
            g.shift(x, sp, x, sp, +1)
    # the crown vent: a darker cap at the top
    g.shift(int(cx) - VENT_HALF, h - 3, int(cx) + VENT_HALF - 1, h - 2, +1)
    # the swivel where the lines meet
    g.rect(int(cx) - 2, 0, int(cx) + 1, 3, "steel", MID)
    g.erase(int(cx) - 2, 0, int(cx) - 2, 0)
    g.erase(int(cx) + 1, 0, int(cx) + 1, 0)
    g.px(int(cx) - 1, 2, "steel", LIGHT)


PIXEL_PAD: dict[str, Callable[[Grid], None]] = {
    "pad": draw_pad,
    "canopy": draw_canopy,
}

__all__ = ["PIXEL_PAD", "draw_pad", "draw_canopy"]
