"""The Sprue and Decals kit: one pixel grid and the pieces every screen is drawn with.

The interface is pixel art drawn at a LOGICAL resolution (800 x 450 at the
default 1600 x 900 window) and scaled up by K, a whole number:
``K = max(1, round(window_height / 380))``, so 2 at 1600x900, 1280x720 and
1024x576, 3 at 1920x1080, 4 at 2560x1440. Everything here is drawn at
logical size with every pixel on or off, then scaled by K with
nearest-neighbour, and placed at a logical position times K. One screen, one
pixel size.

Two ways to use it. Functions return K-scaled Surfaces (cached when static):

    k = kit.set_window(app.size)                  # once, when the window is known
    surf = kit.decal(120, 40, k)                  # logical w, h -> Surface of (120k, 40k)
    kit.place(ui, surf, 8, 300, k)                # blit at logical (8, 300)

or a Pen draws them straight onto a screen Surface in logical coordinates:

    pen = kit.Pen(ui)                             # K from the Surface's size
    pen.strip(300, 60, crosses=(150, 300, 450))
    pen.readout(40, 308, "12", "ALTITUDE", "0084", "m")
    pen.clock(pen.w - 8, 8, "DAWN IN", "03:18", state="warning", align="right")
    pen.callout(400, 140, 1, "Space", "Light the engine", target=(330, 190))

Pieces: decal (notched corners), the bottom strip (registration crosses on its
top edge), numbered readout, hazard bar and hazard tape, keycap, circled
number, call-out (leader with a filled arrowhead, pointing anywhere), sprue
frame (number tab, gate stubs), roundel, tick box, solid and dashed lines,
notch mark, the stencil clock decal (normal, warning, danger), the paper
sheet (registration marks), and the kit-box lid for the menu.

Colours are roles in ``game/theme.py``; text is the pixel face
(``fonts.pixel_face``), big numbers and titles are ``stencil`` glyphs.
Positions and sizes are logical pixels unless a name says otherwise.
"""
from __future__ import annotations

import math
import re
from functools import lru_cache

import pygame

from game import theme
from game.ui import fonts, glyphs, stencil
from game.ui.draw import blank, clear, disc_mask, line_k, paint, poly_mask, ring_mask, upscale

RGB = tuple[int, int, int]

# --------------------------------------------------------------------------
# The grid and the kit's measures (logical pixels)
# --------------------------------------------------------------------------
LOGICAL_HEIGHT = 380          # K = round(window height / this): 2 at 1600x900 (800x450 logical), 720p and 576p; 3 at 1080p
SMALL, MEDIUM, LARGE = stencil.SMALL, stencil.MEDIUM, stencil.LARGE   # stencil heights: 10, 16, 24
CAP = fonts.CAP               # capital height of the pixel face: 10
TEXT_H = fonts.ASCENT + fonts.DESCENT   # height of a text Surface: 15
CAP_TOP = fonts.ASCENT - fonts.CAP      # rows above the capitals in a text Surface: 2
CROSS_ARM = 2                 # registration cross: 5 x 5
STRIP_OVER = CROSS_ARM        # rows a strip's crosses reach above its top edge
KEY_PAD_X, KEY_PAD_Y = 4, 2   # keycap: text inset inside its 1 px outline
KEY_H = CAP + 2 * KEY_PAD_Y + 2
CIRCLE_D = 15                 # circled step number
CALLOUT_GAP = 3               # circle to keycap, keycap row to label
LEADER_GAP = 2                # circle edge to the start of the leader
ARROW_LEN, ARROW_HALF, ARROW_STEPS = 5, 3, 32   # filled arrowhead; directions it is baked in
READOUT_GAP = 3               # readout label to its value
UNIT_GAP = 3                  # value to unit
HAZARD_PERIOD = 4             # hazard bar: 3 yellow pixels, 1 ink
TAPE_PERIOD = 6               # hazard tape: diagonal stripes, half ink
DASH = (3, 2)                 # dashed line: on, off
SPRUE_BAR = 4                 # sprue frame bar thickness
SPRUE_TAB = 13                # number tab, square
GATE_LEN, GATE_T = 3, 2       # gate stub
TICK = 9                      # tick box
ROUNDEL_D, ROUNDEL_RINGS = 17, (3, 2)   # diameter; cobalt ring, paper ring widths
CLOCK_PAD, CLOCK_GAP = 4, 3   # clock decal: inner padding, label to value
SHEET_INSET, SHEET_MARK = 4, 9          # paper sheet: registration mark inset and size
LID_BAND, LID_SIDE, LID_TAPE = 6, 0.3, 6  # kit-box lid: frame band, side panel share, tape band height
LID_SCALE_TOP, LID_SCALE_PAD = 9, 6       # the scale printed on the lid: below the tape, in from the panel's edge

# Clock states -> (fill, ink, edge) theme roles.
CLOCK_STATES: dict[str, tuple[str, str, str]] = {
    "normal": ("decal", "ink", "decal_edge"),
    "warning": ("hazard", "ink", "ink"),
    "danger": ("hot", "paper", "hot_dark"),
}

# The tick inside a tick box, as (x, y) pixels of a TICK x TICK box.
TICK_PIXELS = ((6, 2), (5, 3), (6, 3), (2, 4), (4, 4), (5, 4), (2, 5), (3, 5), (4, 5), (3, 6))


def role(name: str) -> RGB:
    """RGB of a theme role."""
    c = getattr(theme.ACTIVE, name)
    return (c[0], c[1], c[2])


def _col(color, default: str) -> RGB:
    return role(default) if color is None else (int(color[0]), int(color[1]), int(color[2]))


# --------------------------------------------------------------------------
# K and coordinates
# --------------------------------------------------------------------------
def k_for(size: tuple[int, int]) -> int:
    """Screen pixels per logical pixel for a window size (2 at 900p, 720p and 576p; 3 at 1080p)."""
    return max(1, int(size[1] / LOGICAL_HEIGHT + 0.5))


def set_window(size: tuple[int, int]) -> int:
    """Tell the kit (and the fonts) the window size. Returns K."""
    k = k_for(size)
    fonts.set_ui_scale(k)
    return k


def current_k() -> int:
    """K as last set by ``set_window`` (else from the open window or the default size)."""
    return fonts.ui_scale()


def logical_size(size: tuple[int, int], k: int | None = None) -> tuple[int, int]:
    """The logical canvas for a window: its size divided by K, rounded down."""
    k = k or k_for(size)
    return (int(size[0]) // k, int(size[1]) // k)


def to_screen(v: int, k: int) -> int:
    return int(v) * k


def to_logical(v: float, k: int) -> int:
    """A screen coordinate (a mouse position) -> the logical pixel it falls in."""
    return int(v) // k


def snap(v: float, k: int) -> int:
    """A screen coordinate rounded down onto the pixel grid."""
    return int(v) // k * k


def rect_to_screen(r: pygame.Rect, k: int) -> pygame.Rect:
    return pygame.Rect(r.x * k, r.y * k, r.w * k, r.h * k)


def place(dest: pygame.Surface, surf: pygame.Surface, x: int, y: int, k: int) -> None:
    """Blit a K-scaled Surface at a logical position."""
    dest.blit(surf, (int(x) * k, int(y) * k))


# --------------------------------------------------------------------------
# Type
# --------------------------------------------------------------------------
def text(s: str, color=None, k: int = 1) -> pygame.Surface:
    """Pixel-face text at scale k (TEXT_H * k tall, capitals start CAP_TOP * k down). Cached."""
    return fonts.pixel_face(k).text(str(s), _col(color, "ink"))


def text_width(s: str) -> int:
    """Logical width of a string in the pixel face (its advance, right bearing included)."""
    return fonts.pixel_face(1).width(str(s))


@lru_cache(maxsize=1024)
def stencil_glyph(ch: str, height: int, color: RGB, k: int) -> pygame.Surface:
    return upscale(stencil.render(ch, height, color), k)


def draw_stencil(dest: pygame.Surface, s: str, x: int, y: int, height: int, k: int,
                 color=None, align: str = "left") -> int:
    """Stencil text with its top-left at logical (x, y), glyph by glyph from a
    cache (cheap for a value that changes every frame). Returns the logical width."""
    col = _col(color, "ink")
    w = stencil.width(s, height)
    x = x - w if align == "right" else x - w // 2 if align == "center" else x
    track = stencil.METRICS[height].track
    for ch in s:
        g = stencil_glyph(ch.upper(), height, col, k)
        dest.blit(g, (x * k, y * k))
        x += g.get_width() // k + track
    return w


# --------------------------------------------------------------------------
# Decals and the strip
# --------------------------------------------------------------------------
def _notch(s: pygame.Surface) -> None:
    """Cut the four corner pixels: the 1 px notch of a cut decal."""
    w, h = s.get_size()
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        s.set_at(p, (0, 0, 0, 0))


@lru_cache(maxsize=256)
def decal(w: int, h: int, k: int = 1, fill: RGB | None = None, edge: RGB | None | bool = None,
          notch: bool = True) -> pygame.Surface:
    """A waterslide decal: flat fill, 1 px edge (``edge=False`` for none), notched corners."""
    s = blank(w, h)
    s.fill(_col(fill, "decal"))
    if edge is not False:
        pygame.draw.rect(s, _col(edge if edge is not True else None, "decal_edge"), s.get_rect(), 1)
    if notch:
        _notch(s)
    return upscale(s, k)


@lru_cache(maxsize=32)
def cross(k: int = 1, color: RGB | None = None) -> pygame.Surface:
    """A registration cross, (2 * CROSS_ARM + 1) square; place it by its centre."""
    n = 2 * CROSS_ARM + 1
    s = blank(n, n)
    c = _col(color, "decal_edge")
    s.fill(c, (CROSS_ARM, 0, 1, n))
    s.fill(c, (0, CROSS_ARM, n, 1))
    return upscale(s, k)


@lru_cache(maxsize=32)
def strip(w: int, h: int, k: int = 1, crosses: tuple[int, ...] = ()) -> pygame.Surface:
    """The decal strip along the bottom edge: fill, a 1 px top edge, and
    registration crosses centred on that edge at the given x. The Surface is
    STRIP_OVER rows taller than the strip: blit it at y - STRIP_OVER (Pen.strip does)."""
    s = blank(w, h + STRIP_OVER)
    s.fill(role("decal"), (0, STRIP_OVER, w, h))
    s.fill(role("decal_edge"), (0, STRIP_OVER, w, 1))
    c = cross(1)
    for x in crosses:
        s.blit(c, (x - CROSS_ARM, 0))
    return upscale(s, k)


@lru_cache(maxsize=128)
def readout_head(number: str, label: str, k: int = 1, ink: RGB | None = None) -> pygame.Surface:
    """'12 ALTITUDE': the part number in decal_mark, then the label in ink."""
    num = f"{number} " if number else ""
    nw = text_width(num)
    s = blank(nw + text_width(label), TEXT_H)
    if num:
        s.blit(text(num, role("decal_mark")), (0, 0))
    s.blit(text(label, _col(ink, "ink")), (nw, 0))
    return upscale(s, k)


def readout_height(height: int = stencil.MEDIUM) -> int:
    """Logical height of a readout: label capitals, gap, stencil value."""
    return CAP + READOUT_GAP + height


def draw_readout(dest: pygame.Surface, x: int, y: int, number: str, label: str, value: str, unit: str,
                 k: int, height: int = stencil.MEDIUM, ink=None) -> pygame.Rect:
    """A numbered decal readout with the tops of the label's capitals at logical y.
    Returns its logical rect."""
    ink = _col(ink, "ink")
    head = readout_head(number, label, k, ink)
    dest.blit(head, (x * k, (y - CAP_TOP) * k))
    vy = y + CAP + READOUT_GAP
    w = draw_stencil(dest, value, x, vy, height, k, ink)
    if unit:
        u = text(unit, ink, k)
        dest.blit(u, ((x + w + UNIT_GAP) * k, (vy + height - fonts.ASCENT) * k))
        w += UNIT_GAP + u.get_width() // k
    return pygame.Rect(x, y, max(w, head.get_width() // k), readout_height(height))


# --------------------------------------------------------------------------
# Hazard bar and tape
# --------------------------------------------------------------------------
@lru_cache(maxsize=512)
def hazard_bar(w: int, h: int, level: int, k: int = 1, color: RGB | None = None) -> pygame.Surface:
    """A gauge: ink frame, paper inside, ``level`` pixels of hazard yellow
    (or ``color``) striped with ink every HAZARD_PERIOD pixels."""
    s = blank(w, h)
    ink = role("ink")
    s.fill(ink)
    s.fill(role("paper"), (1, 1, w - 2, h - 2))
    level = max(0, min(w - 2, int(level)))
    if level:
        s.fill(_col(color, "hazard"), (1, 1, level, h - 2))
        for x in range(HAZARD_PERIOD, level + 1, HAZARD_PERIOD):
            s.fill(ink, (x, 1, 1, h - 2))
    return upscale(s, k)


def draw_hazard_bar(dest: pygame.Surface, x: int, y: int, w: int, h: int, frac: float | None, k: int,
                    color=None) -> pygame.Rect:
    """A hazard bar filled to ``frac`` (0..1) at logical (x, y)."""
    frac = 0.0 if frac is None else max(0.0, min(1.0, float(frac)))
    col = None if color is None else tuple(int(c) for c in color[:3])
    dest.blit(hazard_bar(w, h, int(round(frac * (w - 2))), k, col), (x * k, y * k))
    return pygame.Rect(x, y, w, h)


@lru_cache(maxsize=64)
def hazard_tape(w: int, h: int, k: int = 1, phase: int = 0) -> pygame.Surface:
    """Diagonal hazard stripes, half yellow and half ink, for warning edges."""
    s = blank(w, h)
    s.fill(role("hazard"))
    ink = role("ink")
    half = TAPE_PERIOD // 2
    for y in range(h):
        for x in range(w):
            if (x + y + phase) % TAPE_PERIOD < half:
                s.set_at((x, y), ink)
    return upscale(s, k)


# --------------------------------------------------------------------------
# Instruction-sheet marks: keycap, circled number, arrowhead, call-out, tick, lines
# --------------------------------------------------------------------------
@lru_cache(maxsize=256)
def keycap(label: str, k: int = 1, color: RGB | None = None, fill: RGB | None = None,
           min_w: int = 0) -> pygame.Surface:
    """A key in a box: 1 px outline with notched corners, the key name in capitals. A label that starts
    with "pad:" is a controller's button picture instead (game/ui/glyphs.py), filled when ``fill`` is."""
    if glyphs.is_pad(label):
        return glyphs.glyph(label, k, KEY_H, _col(color, "ink"), fill, int(min_w))
    t = str(label).upper()
    tw = text_width(t) - 1                       # ink width (the face leaves 1 px after each glyph)
    w, h = max(KEY_H, tw + 2 * KEY_PAD_X + 2, int(min_w)), KEY_H
    s = blank(w, h)
    col = _col(color, "ink")
    if fill is not None:
        s.fill(fill)
    pygame.draw.rect(s, col, s.get_rect(), 1)
    _notch(s)
    s.blit(text(t, col), ((w - tw) // 2, 1 + KEY_PAD_Y - CAP_TOP))
    return upscale(s, k)


@lru_cache(maxsize=64)
def circled(n, k: int = 1, color: RGB | None = None) -> pygame.Surface:
    """A step number in a 1 px circle, CIRCLE_D across."""
    s = blank(CIRCLE_D, CIRCLE_D)
    col = _col(color, "ink")
    paint(s, ring_mask(CIRCLE_D), col)
    t = str(n)
    tw = text_width(t) - 1
    s.blit(text(t, col), ((CIRCLE_D - tw) // 2, (CIRCLE_D - CAP) // 2 - CAP_TOP))
    return upscale(s, k)


@lru_cache(maxsize=256)
def arrowhead(step: int, k: int = 1, color: RGB | None = None) -> pygame.Surface:
    """A filled arrowhead pointing at angle step * 2pi / ARROW_STEPS (screen
    angles, +y down). The tip is the centre pixel: blit at (tip - R) where R = ARROW_LEN."""
    a = (step % ARROW_STEPS) * math.tau / ARROW_STEPS
    r = ARROW_LEN
    n = 2 * r + 1
    ux, uy = math.cos(a), math.sin(a)
    tip = (r + 0.5 + ux * 0.5, r + 0.5 + uy * 0.5)
    bx, by = tip[0] - ux * ARROW_LEN, tip[1] - uy * ARROW_LEN
    pts = [tip, (bx - uy * ARROW_HALF, by + ux * ARROW_HALF), (bx + uy * ARROW_HALF, by - ux * ARROW_HALF)]
    s = blank(n, n)
    paint(s, poly_mask(n, n, pts), _col(color, "ink"))
    return upscale(s, k)


def draw_line(dest: pygame.Surface, x0: int, y0: int, x1: int, y1: int, k: int, color=None,
              dashed: bool = False, phase: int = 0) -> None:
    """A 1 px line in logical coordinates. Solid is what exists now; dashed is predicted."""
    dash, gap = DASH if dashed else (0, 0)
    line_k(dest, x0, y0, x1, y1, _col(color, "ink"), k, dash, gap, phase)


def draw_arrow(dest: pygame.Surface, x0: int, y0: int, x1: int, y1: int, k: int, color=None) -> None:
    """A leader from (x0, y0) ending in a filled arrowhead whose tip is (x1, y1)."""
    col = _col(color, "ink")
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    step = int(round(math.atan2(dy, dx) / math.tau * ARROW_STEPS)) % ARROW_STEPS
    if dist > ARROW_LEN:
        line_k(dest, x0, y0, int(round(x1 - ux * (ARROW_LEN - 1))), int(round(y1 - uy * (ARROW_LEN - 1))), col, k)
    dest.blit(arrowhead(step, k, col), ((x1 - ARROW_LEN) * k, (y1 - ARROW_LEN) * k))


def draw_callout(dest: pygame.Surface, x: int, y: int, n, key: str | None, label: str, k: int,
                 target: tuple[int, int] | None = None, color=None) -> pygame.Rect:
    """An instruction-sheet call-out with its circled number's top-left at (x, y):
    the keycap beside the circle, the label under the keycap (or beside the
    circle when there is no key), and a leader with an arrowhead to ``target``.
    Returns the logical rect of the circle, key and label (not the leader)."""
    col = _col(color, "sky_ink")
    dest.blit(circled(n, k, col), (x * k, y * k))
    kx = x + CIRCLE_D + CALLOUT_GAP
    if key:
        cap = keycap(key, k, col)
        dest.blit(cap, (kx * k, (y + (CIRCLE_D - KEY_H) // 2) * k))
        ly = y + max(CIRCLE_D, KEY_H) + CALLOUT_GAP
        lab = text(label, col, k) if label else None
        if lab is not None:
            dest.blit(lab, (kx * k, (ly - CAP_TOP) * k))
        w = max(cap.get_width(), lab.get_width() if lab else 0) // k
        rect = pygame.Rect(x, y, CIRCLE_D + CALLOUT_GAP + w, (ly + CAP - y) if lab else CIRCLE_D)
    else:
        lab = text(label, col, k)
        dest.blit(lab, (kx * k, (y + (CIRCLE_D - CAP) // 2 - CAP_TOP) * k))
        rect = pygame.Rect(x, y, CIRCLE_D + CALLOUT_GAP + lab.get_width() // k, CIRCLE_D)
    if target is not None:
        cx, cy = x + CIRCLE_D / 2.0, y + CIRCLE_D / 2.0
        dx, dy = target[0] - cx, target[1] - cy
        dist = math.hypot(dx, dy)
        if dist > CIRCLE_D / 2.0 + LEADER_GAP + ARROW_LEN:
            r = CIRCLE_D / 2.0 + LEADER_GAP
            draw_arrow(dest, int(cx + dx / dist * r), int(cy + dy / dist * r), int(target[0]), int(target[1]), k, col)
    return rect


@lru_cache(maxsize=16)
def tickbox(ticked: bool, k: int = 1, color: RGB | None = None) -> pygame.Surface:
    """A TICK x TICK box with a 1 px outline, empty or ticked."""
    s = blank(TICK, TICK)
    col = _col(color, "ink")
    pygame.draw.rect(s, col, s.get_rect(), 1)
    if ticked:
        for p in TICK_PIXELS:
            s.set_at(p, col)
    return upscale(s, k)


@lru_cache(maxsize=16)
def notch_mark(direction: str = "down", k: int = 1, color: RGB | None = None) -> pygame.Surface:
    """A small wedge (5 x 3) pointing where two things meet: 'up', 'down', 'left' or 'right'."""
    s = blank(5, 3)
    col = _col(color, "ink")
    for i in range(3):
        s.fill(col, (i, i, 5 - 2 * i, 1))      # a "down" wedge: 5, 3, 1 pixels
    s = {"down": s, "up": pygame.transform.flip(s, False, True),
         "right": pygame.transform.rotate(s, 90), "left": pygame.transform.rotate(s, -90)}[direction]
    return upscale(s, k)


# --------------------------------------------------------------------------
# Containers: sprue frame, roundel, clock decal, paper sheet, kit-box lid
# --------------------------------------------------------------------------
def _bevel(s: pygame.Surface, r: pygame.Rect, inner: pygame.Rect | None = None) -> None:
    """Plastic: sprue fill, lit top and left, shaded bottom and right; an inner
    opening (if any) is shaded on its top and left and lit on its bottom and right."""
    light, mid, dark = role("sprue_light"), role("sprue"), role("sprue_dark")
    s.fill(mid, r)
    s.fill(light, (r.x, r.y, r.w, 1))
    s.fill(light, (r.x, r.y, 1, r.h))
    s.fill(dark, (r.x, r.bottom - 1, r.w, 1))
    s.fill(dark, (r.right - 1, r.y, 1, r.h))
    if inner is not None:
        s.fill((0, 0, 0, 0), inner)
        o = inner.inflate(2, 2)
        s.fill(dark, (o.x, o.y, o.w - 1, 1))
        s.fill(dark, (o.x, o.y, 1, o.h - 1))
        s.fill(light, (o.x + 1, o.bottom - 1, o.w - 1, 1))
        s.fill(light, (o.right - 1, o.y + 1, 1, o.h - 1))


@lru_cache(maxsize=32)
def sprue(w: int, h: int, k: int = 1, number: str | None = None, gates: str = "lr") -> pygame.Surface:
    """A sprue frame of SPRUE_BAR plastic around an empty middle (where a part
    hangs), a number tab in the top-right inside corner and gate stubs reaching
    in from the middle of the sides named in ``gates`` ('l', 'r', 't', 'b')."""
    s = blank(w, h)
    b = SPRUE_BAR
    _bevel(s, pygame.Rect(0, 0, w, h), pygame.Rect(b, b, w - 2 * b, h - 2 * b))
    _notch(s)
    if number is not None:
        t = SPRUE_TAB
        tab = pygame.Rect(w - b - t, b - 1, t + 1, t + 1)
        _bevel(s, tab)
        tw = text_width(str(number)) - 1
        s.blit(text(str(number), role("ink")), (tab.x + (tab.w - tw) // 2, tab.y + (tab.h - CAP) // 2 - CAP_TOP))
    dark, mid = role("sprue_dark"), role("sprue")
    for side in gates:
        if side in "lr":
            y = (h - GATE_T) // 2
            x = b if side == "l" else w - b - GATE_LEN
            s.fill(mid, (x, y, GATE_LEN, GATE_T))
            s.fill(dark, (x if side == "r" else x + GATE_LEN - 1, y, 1, GATE_T))
        elif side in "tb":
            x = (w - GATE_T) // 2
            y = b if side == "t" else h - b - GATE_LEN
            s.fill(mid, (x, y, GATE_T, GATE_LEN))
            s.fill(dark, (x, y if side == "b" else y + GATE_LEN - 1, GATE_T, 1))
    return upscale(s, k)


@lru_cache(maxsize=32)
def roundel(k: int = 1, centre: RGB | None = None, d: int = ROUNDEL_D) -> pygame.Surface:
    """A roundel decal: an ink-edged cobalt ring, a paper ring, a centre in the
    world's own colour (``centre``; hazard yellow if none)."""
    s = blank(d, d)
    outer, mid = ROUNDEL_RINGS
    paint(s, disc_mask(d), role("ink_deep"))
    paint(s, disc_mask(d - 2), role("roundel"), 1, 1)
    paint(s, disc_mask(d - 2 * outer), role("paper"), outer, outer)
    inset = outer + mid
    paint(s, disc_mask(d - 2 * inset), _col(centre, "hazard"), inset, inset)
    return upscale(s, k)


def clock_size(label: str, template: str = "00:00", note: str = "", height: int = stencil.LARGE) -> tuple[int, int]:
    """Logical size of a clock decal (it does not change as the value ticks)."""
    head = text_width(label) + (text_width(note) + 2 * CLOCK_PAD if note else 0)
    w = max(stencil.width(template, height), head - 1) + 2 * CLOCK_PAD + 2
    return w, CLOCK_PAD * 2 + CAP + CLOCK_GAP + height + 2


@lru_cache(maxsize=256)
def clock(label: str, value: str, state: str = "normal", k: int = 1, note: str = "",
          template: str | None = None, height: int = stencil.LARGE) -> pygame.Surface:
    """The be-fast clock: a decal with a label (and an optional note on the
    same row, right-aligned, such as a par time) over a big stencil value.
    state: 'normal' (decal and ink), 'warning' (hazard yellow) or 'danger'
    (hot red, paper ink). Sized from ``template`` (default: the value with
    every digit as 0), so it never changes size as it counts."""
    fill, ink, edge = (role(r) for r in CLOCK_STATES[state])
    tpl = template or re.sub(r"\d", "0", value)
    w, h = clock_size(label, tpl, note, height)
    s = blank(w, h)
    s.blit(decal(w, h, 1, fill, edge), (0, 0))
    x0, y0 = 1 + CLOCK_PAD, 1 + CLOCK_PAD
    s.blit(text(label, ink), (x0, y0 - CAP_TOP))
    if note:
        nt = text(note, ink)
        s.blit(nt, (w - 1 - CLOCK_PAD - nt.get_width() + 1, y0 - CAP_TOP))
    s.blit(stencil.render(value, height, ink), (x0, y0 + CAP + CLOCK_GAP))
    return upscale(s, k)


def _reg_mark(s: pygame.Surface, cx: int, cy: int, color: RGB) -> None:
    """A printer's registration mark: a ring with a cross through it."""
    r = SHEET_MARK // 2
    paint(s, ring_mask(SHEET_MARK - 2), color, cx - r + 1, cy - r + 1)
    s.fill(color, (cx - r, cy, SHEET_MARK, 1))
    s.fill(color, (cx, cy - r, 1, SHEET_MARK))


@lru_cache(maxsize=16)
def sheet(w: int, h: int, k: int = 1) -> pygame.Surface:
    """An instruction-sheet page: cool white paper, a faint 1 px rule inside
    its edge, registration marks in the four corners."""
    s = blank(w, h)
    s.fill(role("paper"))
    pygame.draw.rect(s, role("paper_rule"), s.get_rect().inflate(-2 * SHEET_INSET + 2, -2 * SHEET_INSET + 2), 1)
    c = SHEET_INSET + SHEET_MARK // 2
    for x, y in ((c, c), (w - 1 - c, c), (c, h - 1 - c), (w - 1 - c, h - 1 - c)):
        _reg_mark(s, x, y, role("ink"))
    _notch(s)
    return upscale(s, k)


def lid_layout(w: int, h: int) -> dict[str, pygame.Rect]:
    """Logical rects of a kit-box lid: 'window' (the box art: the world shows
    through), 'side' (the side panel, where the menu goes), 'badge' (where the
    scale is printed: the side panel's top right, level with the title)."""
    b = LID_BAND
    side_w = int(w * LID_SIDE)
    side = pygame.Rect(b, b, side_w, h - 2 * b)
    window = pygame.Rect(side.right + b // 2, b, w - side.right - b // 2 - b, h - 2 * b)
    bw = stencil.width("1:000", stencil.SMALL)
    badge = pygame.Rect(side.right - LID_SCALE_PAD - bw, side.y + LID_TAPE + LID_SCALE_TOP, bw, stencil.SMALL)
    return {"window": window, "side": side, "badge": badge}


@lru_cache(maxsize=8)
def lid(w: int, h: int, k: int = 1, scale_text: str = "1:72") -> pygame.Surface:
    """The menu's kit-box lid: an ink band round the edge with a paper pinstripe,
    a paper side panel with hazard tape top and bottom, a transparent window
    for the box art, and the scale printed in navy stencil at the panel's top
    right, as a kit box prints it beside its name (no chip: yellow is for
    warnings and the clock's hurry). See ``lid_layout`` for the rects."""
    L = lid_layout(w, h)
    s = blank(w, h)
    s.fill(role("ink_deep"))
    s.fill(role("ink"), (2, 2, w - 4, h - 4))
    s.fill((0, 0, 0, 0), L["window"])
    pygame.draw.rect(s, role("paper"), L["window"].inflate(2, 2), 1)
    pygame.draw.rect(s, role("decal_edge"), s.get_rect().inflate(-6, -6), 1)
    side = L["side"]
    s.fill(role("paper"), side)
    s.blit(hazard_tape(side.w, LID_TAPE), side.topleft)
    s.blit(hazard_tape(side.w, LID_TAPE), (side.x, side.bottom - LID_TAPE))
    s.fill(role("ink"), (side.x, side.y + LID_TAPE, side.w, 1))
    s.fill(role("ink"), (side.x, side.bottom - LID_TAPE - 1, side.w, 1))
    if scale_text:
        bd = L["badge"]
        s.blit(stencil.render(scale_text, stencil.SMALL, role("ink")),
               (bd.right - stencil.width(scale_text, stencil.SMALL), bd.y))
    _notch(s)
    return upscale(s, k)


# --------------------------------------------------------------------------
# Pen: draw the kit onto a screen Surface in logical coordinates
# --------------------------------------------------------------------------
class Pen:
    """Draws kit pieces onto a screen-sized Surface at logical positions.
    Every method takes logical pixels and returns the logical Rect it covered."""

    def __init__(self, dest: pygame.Surface, k: int | None = None) -> None:
        self.dest = dest
        self.k = int(k) if k else k_for(dest.get_size())
        self.w, self.h = logical_size(dest.get_size(), self.k)

    def blit(self, surf: pygame.Surface, x: int, y: int) -> pygame.Rect:
        k = self.k
        self.dest.blit(surf, (int(x) * k, int(y) * k))
        return pygame.Rect(int(x), int(y), surf.get_width() // k, surf.get_height() // k)

    def _ax(self, x: int, w: int, align: str) -> int:
        return x - w if align == "right" else x - w // 2 if align == "center" else x

    def text(self, x: int, y: int, s: str, color=None, align: str = "left") -> pygame.Rect:
        """Pixel-face text with the tops of its capitals at y."""
        t = text(s, color, self.k)
        r = self.blit(t, self._ax(x, t.get_width() // self.k, align), y - CAP_TOP)
        return pygame.Rect(r.x, y, r.w, CAP)

    def stencil(self, x: int, y: int, s: str, height: int = MEDIUM, color=None,
                align: str = "left") -> pygame.Rect:
        w = draw_stencil(self.dest, s, x, y, height, self.k, color, align)
        return pygame.Rect(self._ax(x, w, align), y, w, height)

    def decal(self, x: int, y: int, w: int, h: int, fill=None, edge=None, notch: bool = True) -> pygame.Rect:
        f = None if fill is None else tuple(fill[:3])
        e = edge if edge in (None, False, True) else tuple(edge[:3])
        return self.blit(decal(w, h, self.k, f, e, notch), x, y)

    def strip(self, y: int, h: int, crosses: tuple[int, ...] = ()) -> pygame.Rect:
        """The bottom decal strip across the whole width, its top edge at y."""
        self.blit(strip(self.w, h, self.k, tuple(crosses)), 0, y - STRIP_OVER)
        return pygame.Rect(0, y, self.w, h)

    def cross(self, x: int, y: int, color=None) -> pygame.Rect:
        return self.blit(cross(self.k, None if color is None else tuple(color[:3])), x - CROSS_ARM, y - CROSS_ARM)

    def readout(self, x: int, y: int, number: str, label: str, value: str, unit: str = "",
                height: int = MEDIUM, ink=None) -> pygame.Rect:
        return draw_readout(self.dest, x, y, number, label, value, unit, self.k, height, ink)

    def hazard_bar(self, x: int, y: int, w: int, h: int, frac: float | None, color=None) -> pygame.Rect:
        return draw_hazard_bar(self.dest, x, y, w, h, frac, self.k, color)

    def tape(self, x: int, y: int, w: int, h: int, phase: int = 0) -> pygame.Rect:
        return self.blit(hazard_tape(w, h, self.k, phase % TAPE_PERIOD), x, y)

    def keycap(self, x: int, y: int, label: str, color=None) -> pygame.Rect:
        return self.blit(keycap(label, self.k, None if color is None else tuple(color[:3])), x, y)

    def callout(self, x: int, y: int, n, key: str | None, label: str, target: tuple[int, int] | None = None,
                color=None) -> pygame.Rect:
        return draw_callout(self.dest, x, y, n, key, label, self.k, target, color)

    def arrow(self, x0: int, y0: int, x1: int, y1: int, color=None) -> None:
        draw_arrow(self.dest, x0, y0, x1, y1, self.k, color)

    def line(self, x0: int, y0: int, x1: int, y1: int, color=None, dashed: bool = False, phase: int = 0) -> None:
        draw_line(self.dest, x0, y0, x1, y1, self.k, color, dashed, phase)

    def tick(self, x: int, y: int, ticked: bool, color=None) -> pygame.Rect:
        return self.blit(tickbox(bool(ticked), self.k, None if color is None else tuple(color[:3])), x, y)

    def notch(self, x: int, y: int, direction: str = "down", color=None) -> pygame.Rect:
        """A notch mark whose point is at (x, y)."""
        m = notch_mark(direction, self.k, None if color is None else tuple(color[:3]))
        w, h = m.get_width() // self.k, m.get_height() // self.k
        ox, oy = {"down": (w // 2, h - 1), "up": (w // 2, 0), "right": (w - 1, h // 2), "left": (0, h // 2)}[direction]
        return self.blit(m, x - ox, y - oy)

    def sprue(self, x: int, y: int, w: int, h: int, number: str | None = None, gates: str = "lr") -> pygame.Rect:
        return self.blit(sprue(w, h, self.k, number, gates), x, y)

    def roundel(self, x: int, y: int, centre=None) -> pygame.Rect:
        return self.blit(roundel(self.k, None if centre is None else tuple(centre[:3])), x, y)

    def clock(self, x: int, y: int, label: str, value: str, state: str = "normal", note: str = "",
              template: str | None = None, align: str = "left") -> pygame.Rect:
        """The clock decal at (x, y); with align='right', x is its right edge."""
        surf = clock(label, value, state, self.k, note, template)
        return self.blit(surf, self._ax(x, surf.get_width() // self.k, align), y)

    def sheet(self, x: int, y: int, w: int, h: int) -> pygame.Rect:
        return self.blit(sheet(w, h, self.k), x, y)

    def lid(self, scale_text: str = "1:72") -> dict[str, pygame.Rect]:
        """The kit-box lid over the whole canvas; returns ``lid_layout``."""
        self.blit(lid(self.w, self.h, self.k, scale_text), 0, 0)
        return lid_layout(self.w, self.h)


def clear_caches() -> None:
    """Forget every baked kit piece (after a theme change or pygame.quit)."""
    for fn in (stencil_glyph, decal, cross, strip, readout_head, hazard_bar, hazard_tape, keycap, circled,
               arrowhead, tickbox, notch_mark, sprue, roundel, clock, sheet, lid):
        fn.cache_clear()
    stencil.clear_caches()
    glyphs.clear_caches()
