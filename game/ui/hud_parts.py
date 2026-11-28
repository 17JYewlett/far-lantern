"""Baked pieces of the flight HUD, drawn with the kit on its pixel grid.

Everything here is built from ``game/ui/kit.py`` pieces at LOGICAL size and
scaled by K (nearest-neighbour), so the HUD has one pixel size. Functions
return K-scaled Surfaces, cached by what they show; the Hud blits them and
draws the changing numbers on top with cached stencil glyphs.

Two additions to the kit's vocabulary live here, in its style:

* ``outlined`` / ``sky_text``: marks drawn straight on the world (map labels,
  call-outs) are sky ink with a 1 px deep-ink outline, so they read on the
  bright day sky, the night side and Mars alike (the outline gives 17:1
  against the fill whatever is behind it);
* ``small_key``: a key cap HUD_KEY_H tall, so the key strip above the bottom
  strip stays two rows deep at 576p (kit.keycap is 16).

Positions and sizes are logical pixels unless a name says otherwise.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pygame

from game.ui import fonts, glyphs, kit, stencil, style
from game.ui.draw import blank, disc_mask, paint, upscale

RGB = tuple[int, int, int]
role = kit.role
CAP, CAP_TOP, TEXT_H = kit.CAP, kit.CAP_TOP, kit.TEXT_H
AIR_CHIP_PAD = 3              # the world tag's air chip: its edge to the letters


# --------------------------------------------------------------------------
# Marks on the world: sky ink with a hard outline
# --------------------------------------------------------------------------
def outlined(surf: pygame.Surface, color: RGB | None = None) -> pygame.Surface:
    """A logical Surface with a 1 px outline (deep ink) round every opaque
    pixel; the result is 2 px wider and taller (the original sits at 1, 1)."""
    w, h = surf.get_size()
    a = pygame.surfarray.array_alpha(surf).T > 0                  # (h, w)
    m = np.zeros((h + 2, w + 2), bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            m[dy:dy + h, dx:dx + w] |= a
    out = blank(w + 2, h + 2)
    paint(out, m, color or role("ink_deep"))
    out.blit(surf, (1, 1))
    return out


@lru_cache(maxsize=512)
def sky_text(s: str, k: int, soft: bool = False) -> pygame.Surface:
    """Pixel-face text for the world (sky ink, or the softer sky ink), outlined.
    Blit at (x - 1, y - CAP_TOP - 1) for capitals starting at (x, y)."""
    t = kit.text(s, role("sky_ink_soft" if soft else "sky_ink"), 1)
    return upscale(outlined(t), k)


# --------------------------------------------------------------------------
# Numbers for stencil digits (the stencil has no comma)
# --------------------------------------------------------------------------
def fmt_distance(m: float | None) -> tuple[str, str]:
    """Metres -> (four-ish stencil characters, unit): '0084' m, '13.1' km, '1234' km, '12.3' Mm."""
    if m is None or m != m:
        return ("----", "m")
    if m == float("inf") or m == float("-inf"):
        return ("----", "km")
    a = abs(m)
    sign = "-" if m < 0 else ""
    if a < 9999.5:
        return (f"{sign}{int(round(a)):04d}", "m")
    km = a / 1000.0
    if km < 99.95:
        return (f"{sign}{km:04.1f}", "km")
    if km < 9999.5:
        return (f"{sign}{int(round(km))}", "km")
    return (f"{sign}{km / 1000.0:.1f}", "Mm")


def fmt_short_distance(m: float | None) -> str:
    """The number of ``fmt_distance`` without its leading zeros ('455', '-391', '13.1')."""
    num = fmt_distance(m)[0]
    sign = "-" if num.startswith("-") else ""
    body = num.lstrip("-").lstrip("0")
    if not body or body.startswith("."):
        body = "0" + body
    return sign + body


def fmt_speed(v: float | None) -> tuple[str, str]:
    """m/s -> ('005.1', 'm/s'), or km/s above 999.9."""
    if v is None or v != v or v in (float("inf"), float("-inf")):
        return ("---.-", "m/s")
    a = abs(v)
    if a < 999.95:
        return (f"{a:05.1f}", "m/s")
    return (f"{a / 1000.0:.2f}", "km/s")


def fmt_small_speed(v: float | None) -> str:
    """A short speed for the small line: '3.2', '18', '1.2k'."""
    if v is None or v != v or v in (float("inf"), float("-inf")):
        return "--"
    a = abs(v)
    if a < 99.95:
        return f"{a:.1f}"
    if a < 9999.5:
        return f"{int(round(a))}"
    return f"{a / 1000.0:.1f}K"


def fmt_clock(seconds: float | None) -> str:
    """Seconds -> 'MM:SS' (hours run on as minutes: '75:00')."""
    if seconds is None or seconds != seconds or seconds in (float("inf"), float("-inf")):
        return "--:--"
    s = int(max(0.0, seconds))
    return f"{s // 60:02d}:{s % 60:02d}"


# --------------------------------------------------------------------------
# Small marks
# --------------------------------------------------------------------------
@lru_cache(maxsize=16)
def delta_glyph(k: int, color: RGB | None = None) -> pygame.Surface:
    """A capital delta as wide as the pixel face's capitals (7 x CAP), drawn
    here because the bundled face has none. Blit at the capitals' top."""
    w = 7
    s = blank(w, CAP)
    col = color or role("ink")
    for y in range(CAP):
        half = (y * 3) // (CAP - 1)                   # 0 at the apex, 3 at the base
        s.set_at((3 - half, y), col)
        s.set_at((3 + half, y), col)
    s.fill(col, (0, CAP - 1, w, 1))
    return upscale(s, k)


@lru_cache(maxsize=64)
def small_key(label: str, k: int, color: RGB | None = None) -> pygame.Surface:
    """A key cap HUD_KEY_H tall: 1 px outline, notched corners, the key in capitals. A "pad:" label is a
    controller's button picture at this height instead (game/ui/glyphs.py)."""
    if glyphs.is_pad(label):
        return glyphs.glyph(label, k, style.HUD_KEY_H, color or role("ink"))
    t = str(label).upper()
    tw = kit.text_width(t) - 1
    h = style.HUD_KEY_H
    w = max(h, tw + 2 * kit.KEY_PAD_X + 2)
    s = blank(w, h)
    col = color or role("ink")
    pygame.draw.rect(s, col, s.get_rect(), 1)
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        s.set_at(p, (0, 0, 0, 0))
    s.blit(kit.text(t, col), ((w - tw) // 2, (h - CAP) // 2 - CAP_TOP))
    return upscale(s, k)


@lru_cache(maxsize=16)
def swatch(kind: str, k: int) -> pygame.Surface:
    """The mark at the left of a toast: a tick (good), a hazard chip (warn), a
    hot chip (danger), a tiny roundel (discovery); 'info' has none (1 x 1 clear)."""
    if kind == "good":
        return kit.tickbox(True, k)
    if kind == "discovery":                           # a roundel the size of a tick box
        d = kit.TICK
        s = blank(d, d)
        for inset, name in ((0, "ink_deep"), (1, "roundel"), (2, "paper"), (3, "hazard")):
            paint(s, disc_mask(d - 2 * inset), role(name), inset, inset)
        return upscale(s, k)
    if kind in ("warn", "danger"):
        s = blank(kit.TICK, kit.TICK)
        s.fill(role("ink"))
        s.fill(role("hazard" if kind == "warn" else "hot"), (1, 1, kit.TICK - 2, kit.TICK - 2))
        if kind == "warn":
            for i in range(1, kit.TICK - 1):
                if (i % 3) == 0:
                    s.fill(role("ink"), (i, 1, 1, kit.TICK - 2))
        else:
            s.fill(role("paper"), (kit.TICK // 2, 2, 1, kit.TICK - 6))      # an exclamation mark
            s.set_at((kit.TICK // 2, kit.TICK - 3), role("paper"))
        return upscale(s, k)
    return blank(1, 1)


# --------------------------------------------------------------------------
# Decals
# --------------------------------------------------------------------------
@lru_cache(maxsize=64)
def world_tag(name: str, situation: str, air: str, centre: RGB, k: int, time_w: int = 0) -> pygame.Surface:
    """Top left: a decal with the roundel (centre in ``centre``), the world's
    name in stencil and, under it, the situation and, while flying in air, the
    air chip (a small cobalt-ruled tag, so it reads as a state, not a word).
    ``time_w`` leaves room at the right end of the second row for the mission time."""
    P = style.HUD_PAD
    rd = kit.ROUNDEL_D
    nx = P + rd + P
    name_w = stencil.width(name.upper(), stencil.MEDIUM)
    sit_w = kit.text_width(situation) - 1
    chip_w = kit.text_width(air) - 1 + 2 * AIR_CHIP_PAD if air else 0
    air_w = chip_w + 2 * P if air else 0
    row_w = sit_w + air_w + (time_w + 2 * P if time_w else 0)
    w = nx + max(name_w, row_w) + P
    h = P + rd + 3 + CAP + P
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1), (0, 0))
    s.blit(kit.roundel(1, centre), (P, P))
    s.blit(stencil.render(name.upper(), stencil.MEDIUM, role("ink")), (nx, P + 1))
    ry = P + rd + 3
    s.blit(kit.text(situation, role("ink_soft")), (nx, ry - CAP_TOP))
    if air:
        cx, cy = nx + sit_w + 2 * P, ry - AIR_CHIP_PAD + 1
        s.blit(kit.decal(chip_w, CAP + 2 * AIR_CHIP_PAD - 2, 1, role("paper"), role("roundel")), (cx, cy))
        s.blit(kit.text(air, role("roundel")), (cx + AIR_CHIP_PAD, ry - CAP_TOP))
    return upscale(s, k)


def world_tag_time_x(tag_w: int, time_w: int) -> int:
    """Logical x (inside the tag) where the mission time starts."""
    return tag_w - style.HUD_PAD - time_w


@lru_cache(maxsize=32)
def warp_tag(label: str, active: bool, k: int) -> pygame.Surface:
    """The time-warp level: two arrowheads and the level in stencil, on a
    plain decal at 1x, on a hazard decal while time runs fast."""
    P = style.HUD_PAD
    text = label.strip().upper().replace("×", "X")
    tw = stencil.width(text, stencil.SMALL)
    w = P + 9 + 3 + tw + P
    h = P + stencil.SMALL + P
    s = blank(w, h)
    fill, edge = (role("hazard"), role("ink")) if active else (None, None)
    s.blit(kit.decal(w, h, 1, fill, edge), (0, 0))
    ink = role("ink") if active else role("ink_soft")
    cy = h // 2
    for i in (0, 4):                                   # two small right-pointing wedges
        for j in range(3):
            s.fill(ink, (P + i + j, cy - 2 + j, 1, 5 - 2 * j))
    s.blit(stencil.render(text, stencil.SMALL, ink), (P + 9 + 3, P))
    return upscale(s, k)


@lru_cache(maxsize=32)
def goal_tab(name: str, right: str, met: bool, w: int, k: int) -> pygame.Surface:
    """The strip of decal under the clock: the goal's name, and at the right
    the best time (or, once met, a tick and the tier reached)."""
    P = style.HUD_PAD
    h = P + CAP + P - 1
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1), (0, 0))
    s.blit(kit.text(name, role("ink")), (P, P - 1 - CAP_TOP))
    x = w - P
    if right:
        rt = kit.text(right, role("ink_soft"))
        x -= rt.get_width() - 1
        s.blit(rt, (x, P - 1 - CAP_TOP))
    if met:
        s.blit(kit.tickbox(True, 1, role("sprue_ink")), (x - 3 - kit.TICK, (h - kit.TICK) // 2))
    return upscale(s, k)


def goal_tab_width(name: str, right: str, met: bool) -> int:
    P = style.HUD_PAD
    return P + kit.text_width(name) + 2 * P + (kit.text_width(right) if right else 0) \
        + (kit.TICK + 3 if met else 0) + P


@lru_cache(maxsize=16)
def apsides_face(labels: tuple[str, str], w: int, k: int) -> pygame.Surface:
    """The high and low point decal: an up notch and HIGH, a down notch and LOW;
    the numbers are drawn over it each frame."""
    P = style.HUD_PAD
    h = P + CAP + 4 + CAP + P
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1), (0, 0))
    for i, (text, d) in enumerate(zip(labels, ("up", "down"))):
        y = P + i * (CAP + 4)
        m = kit.notch_mark(d, 1, role("ink"))
        s.blit(m, (P, y + (CAP - m.get_height()) // 2))
        s.blit(kit.text(text, role("ink")), (P + 8, y - CAP_TOP))
    return upscale(s, k)


def key_item_width(key: str, text: str) -> int:
    """Logical width of one entry on the key strip: the key in its box, a gap, what it does."""
    return small_key(key, 1).get_width() + style.HUD_KEYS_LABEL_GAP + kit.text_width(text) - 1


def key_rows(hints: tuple[tuple[str, str], ...], width: int) -> tuple[tuple[int, ...], ...]:
    """The key strip's entries split into rows (indices, in order), for an inside width of
    ``width`` logical pixels: the fewest rows (up to HUD_KEYS_MAX_ROWS) whose widest row fits,
    split as evenly as the entries allow. When nothing fits, the most rows, split evenly."""
    n = len(hints)
    if n == 0:
        return ()
    widths = [key_item_width(key, text) for key, text in hints]
    gap = style.HUD_KEYS_GAP

    def row_w(a: int, b: int) -> int:
        return sum(widths[a:b]) + gap * (b - a - 1)

    def _split(start: int, rows: int) -> tuple[int, tuple[tuple[int, ...], ...]]:
        """Entries ``start``.. in ``rows`` contiguous rows, the widest row as narrow as it can be."""
        if rows <= 1:
            return row_w(start, n), (tuple(range(start, n)),)
        top: tuple[int, tuple[tuple[int, ...], ...]] = (10 ** 9, ())
        for cut in range(start + 1, n - rows + 2):
            w0 = row_w(start, cut)
            if w0 >= top[0]:
                break                               # the first row only grows from here
            rest_w, rest = _split(cut, rows - 1)
            cand = (max(w0, rest_w), (tuple(range(start, cut)),) + rest)
            if cand[0] < top[0]:
                top = cand
        return top

    most = max(1, min(style.HUD_KEYS_MAX_ROWS, n))
    for rows in range(1, most + 1):
        w, split = _split(0, rows)
        if w <= width:
            return split
    return _split(0, most)[1]


def key_strip_height(rows: int) -> int:
    """Logical height of the key strip with this many rows."""
    _, py = style.HUD_KEYS_PAD
    return py + rows * style.HUD_KEY_H + max(0, rows - 1) * style.HUD_KEYS_ROW_GAP + py


@lru_cache(maxsize=16)
def key_strip(hints: tuple[tuple[str, str], ...], w: int, k: int) -> pygame.Surface:
    """The key hints as a strip of instruction sheet tucked along the top of the bottom
    decal strip: paper with an ink rule along its top and left edges (the corner notched;
    its right end runs off the window like the strip's), and on each row the keys in
    boxes, each with what it does. ``w`` is its logical width; it is as tall as its rows."""
    px, py = style.HUD_KEYS_PAD
    rows = key_rows(hints, w - 2 * px)
    h = key_strip_height(len(rows))
    s = blank(w, h)
    s.fill(role("paper"))
    edge = role("ink_soft")
    s.fill(edge, (0, 0, w, 1))
    s.fill(edge, (0, 0, 1, h))
    s.set_at((0, 0), (0, 0, 0, 0))
    ink = role("ink")
    for r, row in enumerate(rows):
        y = py + r * (style.HUD_KEY_H + style.HUD_KEYS_ROW_GAP)
        x = px
        for i in row:
            key, text = hints[i]
            cap = small_key(key, 1)
            s.blit(cap, (x, y))
            x += cap.get_width() + style.HUD_KEYS_LABEL_GAP
            s.blit(kit.text(text, ink), (x, y + (style.HUD_KEY_H - CAP) // 2 - CAP_TOP))
            x += kit.text_width(text) - 1 + style.HUD_KEYS_GAP
    return upscale(s, k)


def toast_lines(text: str, max_w: int) -> tuple[str, ...]:
    """A toast's words in at most three lines of the pixel face."""
    face = fonts.pixel_face(1)
    lines = face.wrap(str(text), max(40, max_w)) or [""]
    if len(lines) > 3:
        lines = [lines[0], lines[1], " ".join(lines[2:])]
    return tuple(lines)


@lru_cache(maxsize=48)
def toast_decal(lines: tuple[str, ...], kind: str, k: int) -> pygame.Surface:
    """A toast: one or two lines of ink on a decal, the kind's mark at the left."""
    P = style.HUD_PAD
    mark = swatch(kind, 1)
    mw = mark.get_width() + 4 if kind != "info" else 0
    tw = max(kit.text_width(t) - 1 for t in lines)
    w = P + 1 + mw + tw + P + 1
    h = style.HUD_TOAST_H + style.HUD_TOAST_LINE * (len(lines) - 1)
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1), (0, 0))
    if mw:
        s.blit(mark, (P + 1, P))
    for i, t in enumerate(lines):
        s.blit(kit.text(t, role("ink")), (P + 1 + mw, P + i * style.HUD_TOAST_LINE - CAP_TOP))
    return upscale(s, k)


def title_size(text: str, sub: str) -> tuple[int, int]:
    """Logical size of the title card."""
    px, py = style.HUD_TITLE_PAD
    tw = stencil.width(text.upper(), stencil.LARGE)
    sw = kit.text_width(sub) - 1 if sub else 0
    h = py + stencil.LARGE + (4 + CAP if sub else 0) + py
    return max(tw, sw) + 2 * px, h


@lru_cache(maxsize=8)
def title_card(text: str, sub: str, k: int) -> pygame.Surface:
    """The title card, without its letters (they are pressed on one by one):
    a decal with the sub line, and registration crosses just off its corners.
    The Surface is 2 * (CROSS_ARM + 2) bigger each way than ``title_size``."""
    w, h = title_size(text, sub)
    m = kit.CROSS_ARM + 2
    s = blank(w + 2 * m, h + 2 * m)
    s.blit(kit.decal(w, h, 1, None, role("ink")), (m, m))
    if sub:
        st = kit.text(sub, role("ink_soft"))
        s.blit(st, (m + (w - st.get_width()) // 2, m + h - style.HUD_TITLE_PAD[1] - CAP - CAP_TOP))
    c = kit.cross(1, role("sky_ink"))
    for x, y in ((m - 2, m - 2), (m + w + 1, m - 2), (m - 2, m + h + 1), (m + w + 1, m + h + 1)):
        s.blit(outlined(c), (x - kit.CROSS_ARM - 1, y - kit.CROSS_ARM - 1))
    return upscale(s, k)


@lru_cache(maxsize=8)
def ruler_face(h: int, label: str, k: int) -> pygame.Surface:
    """The landing ruler: a tall decal with LAND at the top, a ticked scale
    (square-root metres, HUD_RULER_MARKS) and the hatched ground at the
    bottom; the box for the descent speed sits under the ground."""
    P = style.HUD_PAD
    w = style.HUD_RULER_W
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1), (0, 0))
    s.blit(kit.text(label, role("ink")), ((w - kit.text_width(label) + 1) // 2, P - CAP_TOP))
    top, bot = ruler_span(h)
    ink, soft = role("ink"), role("ink_soft")
    s.fill(soft, (P, top, 1, bot - top))
    for metres in style.HUD_RULER_MARKS:
        y = ruler_y(metres, top, bot)
        s.fill(soft, (P, y, 5 if metres in (50, 200) else 3, 1))
    s.fill(ink, (2, bot, w - 4, 1))                       # the ground and its hatching
    for x in range(3, w - 3, 3):
        s.set_at((x, bot + 1), soft)
        s.set_at((x - 1, bot + 2), soft)
    return upscale(s, k)


def ruler_span(h: int) -> tuple[int, int]:
    """Logical y of the top of the scale (the highest mark) and of the ground, inside the ruler."""
    P = style.HUD_PAD
    return P + CAP + 5, h - P - stencil.SMALL - 2 * 2 - 4


def ruler_y(metres: float, top: int, bot: int) -> int:
    span = style.LANDING_AID_ALTITUDE
    f = max(0.0, min(1.0, metres / span)) ** 0.5
    return int(round(bot - f * (bot - top)))
