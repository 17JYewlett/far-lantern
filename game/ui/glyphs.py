"""Button pictures for controllers, drawn in code in the kit's pixel style.

    glyph("pad:playstation:south", k, height, color, fill)    -> a K-scaled Surface (cached)
    glyph("pad:xbox:r2  pad:xbox:l2", k, height)               two inputs on one cap
    width("pad:xbox:lstick", height)                            its logical width
    is_pad(label)                                               does a cap name a pad input?

A cap that starts with ``pad:`` is a picture instead of a key name:
``pad:<style>:<input>``, or ``pad:<input>`` in the Xbox style. The style is
"playstation" or "xbox"; the inputs are SDL's position names
(game/input/defaults.py): south, east, west, north, l1, r1, l2, r2, l3, r3,
back, start, guide, dpad_up / down / left / right, lstick, rstick and a stick
pushed one way (lstick_up, rstick_down, ...). Two inputs on one cap are joined
by two spaces, as "W  S" is on a keyboard cap. ``kit.keycap`` (KEY_H tall) and
``hud_parts.small_key`` (style.HUD_KEY_H tall) draw a picture when their label
is one.

The pictures, one ink on the cap colour, every pixel on the K grid:

* the face buttons are round: a cross, circle, square and triangle in the
  PlayStation style, the letters A, B, X and Y (drawn here, not a console's
  type) in the Xbox style;
* the shoulders, triggers, stick clicks and the small middle buttons are
  pills (a key cap with rounder corners) with their name in the pixel face:
  L1 R1 L2 R2 L3 R3, CREATE, OPTIONS; LB RB LT RT LS RS, VIEW, MENU;
* the D-pad is a cross with the arm to press filled;
* a stick is a ring round its top, an L or an R beside it; pushed one way,
  the top sits off centre that way.

``fill`` is the filled version (a pressed call-out, the chosen menu card): the
whole shape is ``fill`` and its mark is cut into it in ``color``, as
``kit.keycap(key, k, paper, ink)`` fills a key cap. Nothing here imports kit
(kit imports this); colours default to theme roles. No console maker's logo,
colours or fonts.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pygame

from game import theme
from game.ui import fonts
from game.ui.draw import blank, disc_mask, paint, ring_mask, upscale

RGB = tuple[int, int, int]
PREFIX = "pad:"
JOIN = "  "                   # two inputs on one cap
STYLES = ("playstation", "xbox")
DEFAULT_STYLE = "xbox"        # "pad:south" with no style; any pad that is neither family uses the Xbox pictures

# --------------------------------------------------------------------------
# Measures (logical pixels)
# --------------------------------------------------------------------------
CAP_H = fonts.CAP + 2 * 2 + 2    # kit.KEY_H, the default height (kit imports this module, not the other way)
PILL_PAD_X = 4                # a pill's name: inset from its outline (kit.KEY_PAD_X)
GAP = 2                       # two pictures on one cap
STICK_TOP_D = 6               # a stick's top, inside its ring
STICK_PUSH = {16: 3, 14: 2}   # how far a pushed stick's top sits off centre, by cap height (else 2)
STICK_LETTER_GAP = 1          # the stick's L or R to its ring
DPAD_ARM = 6                  # the D-pad's arms: this wide

FACE = ("south", "east", "west", "north")
DPAD = ("dpad_up", "dpad_down", "dpad_left", "dpad_right", "dpad")
STICK_DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
# The words on the pills, by style
PILL_WORDS: dict[str, dict[str, str]] = {
    "playstation": {"l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2", "l3": "L3", "r3": "R3",
                    "back": "CREATE", "start": "OPTIONS", "guide": "HOME"},
    "xbox": {"l1": "LB", "r1": "RB", "l2": "LT", "r2": "RT", "l3": "LS", "r3": "RS",
             "back": "VIEW", "start": "MENU", "guide": "HOME"},
}

# The face buttons' marks, by style and size ("L": caps 16 tall and up, "S": shorter). "#" is ink.
_PS_L = {
    "south": ("#......#", ".#....#.", "..#..#..", "...##...", "...##...", "..#..#..", ".#....#.", "#......#"),
    "east": ("..####..", ".#....#.", "#......#", "#......#", "#......#", "#......#", ".#....#.", "..####.."),
    "west": ("######", "#....#", "#....#", "#....#", "#....#", "######"),
    "north": ("...##...", "...##...", "..#..#..", "..#..#..", ".#....#.", ".#....#.", "#......#", "########"),
}
_PS_S = {
    "south": ("#....#", ".#..#.", "..##..", "..##..", ".#..#.", "#....#"),
    "east": (".####.", "#....#", "#....#", "#....#", "#....#", ".####."),
    "west": ("######", "#....#", "#....#", "#....#", "#....#", "######"),
    "north": ("..##..", "..##..", ".#..#.", ".#..#.", "#....#", "######"),
}
_XBOX = {                     # A B X Y, 6 x 8 (the Xbox letters are drawn here, not set in a console's type)
    "south": ("..##..", ".#..#.", "#....#", "#....#", "######", "#....#", "#....#", "#....#"),
    "east": ("#####.", "#....#", "#....#", "#####.", "#....#", "#....#", "#....#", "#####."),
    "west": ("#....#", "#....#", ".#..#.", "..##..", "..##..", ".#..#.", "#....#", "#....#"),
    "north": ("#....#", "#....#", ".#..#.", "..##..", "..##..", "..##..", "..##..", "..##.."),
}


def is_pad(label: object) -> bool:
    """Does this cap name a pad input (a picture) rather than a key?"""
    return isinstance(label, str) and label.startswith(PREFIX)


def parse(token: str) -> tuple[str, str]:
    """One picture's (style, input): "pad:playstation:south" -> ("playstation", "south");
    "pad:r2" -> ("xbox", "r2")."""
    body = token[len(PREFIX):] if token.startswith(PREFIX) else token
    style, _, inp = body.partition(":")
    if not inp:
        style, inp = DEFAULT_STYLE, style
    return (style if style in STYLES else DEFAULT_STYLE), inp


def kind(inp: str) -> str:
    """"face", "pill", "dpad" or "stick"."""
    if inp in FACE:
        return "face"
    if inp in DPAD:
        return "dpad"
    if inp.startswith(("lstick", "rstick")):
        return "stick"
    return "pill"


def _role(name: str) -> RGB:
    c = getattr(theme.ACTIVE, name)
    return (int(c[0]), int(c[1]), int(c[2]))


def _bitmap(rows: tuple[str, ...]) -> np.ndarray:
    return np.array([[ch == "#" for ch in row] for row in rows], dtype=bool)


def _put(dest: np.ndarray, mask: np.ndarray, x: int, y: int) -> None:
    """OR a mask into a bigger one with its top-left at (x, y), clipped."""
    h, w = dest.shape
    mh, mw = mask.shape
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + mw), min(h, y + mh)
    if x1 > x0 and y1 > y0:
        dest[y0:y1, x0:x1] |= mask[y0 - y:y1 - y, x0 - x:x1 - x]


def _text_mask(s: str) -> np.ndarray:
    """The pixel face's ink for a string, as an (h, w) mask (CAP tall, from the capitals' top)."""
    surf = fonts.pixel_face(1).text(s, (255, 255, 255))
    alpha = pygame.surfarray.array_alpha(surf).T > 127
    top = fonts.ASCENT - fonts.CAP
    rows = alpha[top:top + fonts.CAP]
    w = max(1, fonts.pixel_face(1).width(s) - 1)
    out = np.zeros((fonts.CAP, w), dtype=bool)
    _put(out, rows[:, :w], 0, 0)
    return out


def _outline(shape: np.ndarray) -> np.ndarray:
    """The pixels of a shape with a neighbour (4-way) outside it: its 1 px edge."""
    padded = np.pad(shape, 1, constant_values=False)
    inner = padded[1:-1, 1:-1] & padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    return shape & ~inner


# --------------------------------------------------------------------------
# One picture: masks (shape, edge, mark, outside), each (h, w)
# --------------------------------------------------------------------------
Masks = tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]


def _face(style: str, inp: str, h: int) -> Masks:
    """A round button with its mark."""
    shape = disc_mask(h)
    edge = ring_mask(h, 1)
    table = _XBOX if style == "xbox" else (_PS_L if h >= 16 else _PS_S)
    mark_bits = _bitmap(table[inp])
    mark = np.zeros((h, h), dtype=bool)
    mh, mw = mark_bits.shape
    _put(mark, mark_bits, (h - mw) // 2, (h - mh) // 2)
    return shape, edge, mark, np.zeros_like(shape)


def _pill(words: str, h: int) -> Masks:
    """A key cap with corners rounded by two pixels, its name in the pixel face."""
    t = _text_mask(words)
    w = max(h, t.shape[1] + 2 * PILL_PAD_X + 2)
    shape = np.ones((h, w), dtype=bool)
    for x, y in ((0, 0), (1, 0), (0, 1)):         # round each corner off by two pixels
        for cx, cy in ((x, y), (w - 1 - x, y), (x, h - 1 - y), (w - 1 - x, h - 1 - y)):
            shape[cy, cx] = False
    edge = _outline(shape)
    mark = np.zeros((h, w), dtype=bool)
    _put(mark, t, (w - t.shape[1]) // 2, (h - fonts.CAP) // 2)
    return shape, edge, mark, np.zeros_like(shape)


def _dpad(inp: str, h: int) -> Masks:
    """A cross the cap's height; the arm to press is filled."""
    a = DPAD_ARM
    lo = (h - a) // 2
    shape = np.zeros((h, h), dtype=bool)
    shape[lo:lo + a, :] = True
    shape[:, lo:lo + a] = True
    edge = _outline(shape)
    mark = np.zeros_like(shape)
    arm = {"dpad_up": (slice(1, lo), slice(lo + 1, lo + a - 1)),
           "dpad_down": (slice(lo + a, h - 1), slice(lo + 1, lo + a - 1)),
           "dpad_left": (slice(lo + 1, lo + a - 1), slice(1, lo)),
           "dpad_right": (slice(lo + 1, lo + a - 1), slice(lo + a, h - 1))}.get(inp)
    if arm is not None:
        mark[arm] = True
    return shape, edge, mark, np.zeros_like(shape)


def _stick(inp: str, h: int) -> Masks:
    """L or R, then a ring with the stick's top in it (off centre the way it is pushed)."""
    side = "L" if inp.startswith("l") else "R"
    letter = _text_mask(side)
    lw = letter.shape[1]
    w = lw + STICK_LETTER_GAP + h
    ox = lw + STICK_LETTER_GAP
    shape = np.zeros((h, w), dtype=bool)
    _put(shape, disc_mask(h), ox, 0)
    edge = np.zeros_like(shape)
    _put(edge, ring_mask(h, 1), ox, 0)
    dx, dy = STICK_DIRS.get(inp.partition("_")[2], (0, 0))
    push = STICK_PUSH.get(h, 2)
    mark = np.zeros_like(shape)
    top = (h - STICK_TOP_D) // 2
    _put(mark, disc_mask(STICK_TOP_D), ox + top + dx * push, top + dy * push)
    outside = np.zeros_like(shape)
    _put(outside, letter, 0, (h - fonts.CAP) // 2)
    return shape, edge, mark, outside


def _masks(style: str, inp: str, h: int) -> Masks:
    k = kind(inp)
    if k == "face":
        return _face(style, inp, h)
    if k == "dpad":
        return _dpad(inp, h)
    if k == "stick":
        return _stick(inp, h)
    return _pill(PILL_WORDS[style].get(inp, inp.upper()), h)


def _cap_masks(label: str, h: int) -> Masks:
    """Every picture on one cap, side by side; pills of one cap share one pill ("RT  LT")."""
    tokens = [parse(t) for t in label.split(JOIN) if t]
    if len(tokens) > 1 and all(kind(inp) == "pill" for _s, inp in tokens):
        words = JOIN.join(PILL_WORDS[s].get(inp, inp.upper()) for s, inp in tokens)
        return _pill(words, h)
    parts = [_masks(s, inp, h) for s, inp in tokens] or [_masks(DEFAULT_STYLE, "south", h)]
    w = sum(p[0].shape[1] for p in parts) + GAP * (len(parts) - 1)
    out = [np.zeros((h, w), dtype=bool) for _ in range(4)]
    x = 0
    for p in parts:
        for i in range(4):
            _put(out[i], p[i], x, 0)
        x += p[0].shape[1] + GAP
    return out[0], out[1], out[2], out[3]


# --------------------------------------------------------------------------
# The picture
# --------------------------------------------------------------------------
def width(label: str, height: int = CAP_H) -> int:
    """Logical width of a picture cap."""
    return _cap_masks(label, int(height))[0].shape[1]


@lru_cache(maxsize=256)
def glyph(label: str, k: int = 1, height: int = CAP_H, color: RGB | None = None, fill: RGB | None = None,
          min_w: int = 0) -> pygame.Surface:
    """A pad cap's picture, ``height`` logical pixels tall, scaled by ``k``. Plain: the outline and the
    mark in ``color`` (ink) on nothing. Filled: the shape in ``fill`` with the mark in ``color``. Wider
    than its picture when ``min_w`` asks (centred)."""
    h = int(height)
    col = _role("ink") if color is None else (int(color[0]), int(color[1]), int(color[2]))
    shape, edge, mark, outside = _cap_masks(label, h)
    w = shape.shape[1]
    full = max(w, int(min_w))
    ox = (full - w) // 2
    s = blank(full, h)
    if fill is not None:                        # the shape inked in, edge and all; the mark cut into it
        f = (int(fill[0]), int(fill[1]), int(fill[2]))
        paint(s, (shape & ~mark) | outside, f, ox)     # beside the shape (a stick's letter): the fill's colour
        paint(s, mark & shape, col, ox)
    else:
        paint(s, edge | mark | outside, col, ox)
    return upscale(s, k)


def clear_caches() -> None:
    glyph.cache_clear()
