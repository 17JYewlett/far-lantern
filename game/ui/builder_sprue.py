"""The workshop's parts palette: numbered parts on plastic sprues.

Each part hangs in its own opening of a sprue frame, held by a gate, with a
number tab in the opening's corner. The number on the tab is the key that
picks it: the first sprue carries the first ten parts (keys 1-9 and 0), a
second, smaller sprue the rest (Shift with 1-9), with a Shift keycap on it.
Hovering a part brings up its card: an instruction-sheet slip with the name,
size, description and numbers.

Logical pixels on the kit's grid (game/ui/kit.py). The frames are cached;
tabs, icons and highlights are drawn each frame (a few blits).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from game.ui import fonts, kit, style
from game.ui.draw import blank, upscale


@dataclass
class Cell:
    part_id: str
    rect: pygame.Rect        # the opening, logical
    tab: str                 # the number on its tab: its key
    sprue: int               # 0 = the first sprue (digit keys), 1 = the second (Shift + digit)


@dataclass
class Layout:
    frames: list[tuple[pygame.Rect, int]]        # (frame rect, rows)
    cells: list[Cell]
    shift_at: tuple[int, int] | None             # top-left of the Shift keycap over the second sprue
    cell: int
    rect: pygame.Rect                            # everything, logical


def key_label(index: int) -> str:
    """The digit on the tab of the index-th part of its sprue (0-based): 1..9, then 0."""
    return str((index + 1) % 10)


def opening_w(cell: int) -> int:
    """An opening is the part's square plus a column on its left for the tab and the gate."""
    return cell + style.WS_SPRUE_TAB[0] + 1


def frame_size(rows: int, cell: int) -> tuple[int, int]:
    b, r, cols = kit.SPRUE_BAR, style.WS_SPRUE_RUNNER, style.WS_SPRUE_COLS
    return 2 * b + cols * opening_w(cell) + (cols - 1) * r, 2 * b + rows * cell + max(0, rows - 1) * r


def max_width() -> int:
    return frame_size(1, style.WS_SPRUE_CELL[1])[0]


def layout(part_ids: list[str], x: int, y: int, h_avail: int) -> Layout:
    """Lay the parts out on one or two sprues inside a column h_avail tall at (x, y)."""
    cols, b, r = style.WS_SPRUE_COLS, kit.SPRUE_BAR, style.WS_SPRUE_RUNNER
    main = part_ids[:style.WS_SPRUE_MAIN]
    rest = part_ids[style.WS_SPRUE_MAIN:style.WS_SPRUE_MAIN + 9]
    groups = [g for g in (main, rest) if g]
    rows = [math.ceil(len(g) / cols) for g in groups]
    between = (kit.KEY_H + 2 * style.WS_GAP) if len(groups) > 1 else 0
    fixed = sum(2 * b + (n - 1) * r for n in rows) + between
    lo, hi = style.WS_SPRUE_CELL
    cell = max(lo, min(hi, (h_avail - fixed) // max(1, sum(rows))))
    frames, cells, shift_at = [], [], None
    top = y
    for i, (group, n) in enumerate(zip(groups, rows)):
        if i == 1:
            shift_at = (x, top + style.WS_GAP)
            top += between
        w, h = frame_size(n, cell)
        frames.append((pygame.Rect(x, top, w, h), n))
        for j, pid in enumerate(group):
            row, col = divmod(j, cols)
            ow = opening_w(cell)
            cells.append(Cell(pid, pygame.Rect(x + b + col * (ow + r), top + b + row * (cell + r), ow, cell),
                              key_label(j), i))
        top += h
    w = frame_size(1, cell)[0]
    return Layout(frames, cells, shift_at, cell, pygame.Rect(x, y, w, top - y))


# --------------------------------------------------------------------------
# Plastic
# --------------------------------------------------------------------------
def bevel(s: pygame.Surface, r: pygame.Rect) -> None:
    """Moulded plastic: sprue fill, lit top and left, shaded bottom and right (the kit's bevel)."""
    light, mid, dark = kit.role("sprue_light"), kit.role("sprue"), kit.role("sprue_dark")
    s.fill(mid, r)
    s.fill(light, (r.x, r.y, r.w, 1))
    s.fill(light, (r.x, r.y, 1, r.h))
    s.fill(dark, (r.x, r.bottom - 1, r.w, 1))
    s.fill(dark, (r.right - 1, r.y, 1, r.h))


def hole(s: pygame.Surface, r: pygame.Rect) -> None:
    """Cut an opening: clear it and shade its rim (dark above and left, lit below and right)."""
    light, dark = kit.role("sprue_light"), kit.role("sprue_dark")
    s.fill((0, 0, 0, 0), r)
    o = r.inflate(2, 2)
    s.fill(dark, (o.x, o.y, o.w - 1, 1))
    s.fill(dark, (o.x, o.y, 1, o.h - 1))
    s.fill(light, (o.x + 1, o.bottom - 1, o.w - 1, 1))
    s.fill(light, (o.right - 1, o.y + 1, 1, o.h - 1))


@lru_cache(maxsize=8)
def frame(rows: int, cell: int, k: int) -> pygame.Surface:
    """A sprue frame with rows x WS_SPRUE_COLS openings, a gate reaching into each from its left."""
    w, h = frame_size(rows, cell)
    s = blank(w, h)
    bevel(s, pygame.Rect(0, 0, w, h))
    b, r = kit.SPRUE_BAR, style.WS_SPRUE_RUNNER
    mid, dark = kit.role("sprue"), kit.role("sprue_dark")
    ow = opening_w(cell)
    tab_w = style.WS_SPRUE_TAB[0]
    for row in range(rows):
        for col in range(style.WS_SPRUE_COLS):
            o = pygame.Rect(b + col * (ow + r), b + row * (cell + r), ow, cell)
            hole(s, o)
            gy = o.y + max(style.WS_SPRUE_TAB[1] + 2, o.h // 2 + 2)      # the gate: from the tab to the part
            s.fill(mid, (o.x + tab_w // 2 - 1, o.y + style.WS_SPRUE_TAB[1], kit.GATE_T, gy - o.y - style.WS_SPRUE_TAB[1]))
            s.fill(mid, (o.x + tab_w // 2 - 1, gy, tab_w // 2 + 2, kit.GATE_T))
            s.fill(dark, (o.x + tab_w + 1, gy, 1, kit.GATE_T))
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        s.set_at(p, (0, 0, 0, 0))
    return upscale(s, k)


@lru_cache(maxsize=64)
def tab(label: str, state: str, k: int) -> pygame.Surface:
    """A number tab: plastic with an ink digit; 'held' is inked in with a paper digit."""
    tw, th = style.WS_SPRUE_TAB
    w = max(tw, kit.text_width(label) + 3)
    s = blank(w, th)
    if state == "held":
        s.fill(kit.role("ink"))
        ink = kit.role("paper")
    else:
        bevel(s, pygame.Rect(0, 0, w, th))
        if state == "hover":
            s.fill(kit.role("sprue_light"), (1, 1, w - 2, th - 2))
        ink = kit.role("ink")
    tx = (w - (kit.text_width(label) - 1)) // 2
    s.blit(kit.text(label, ink), (tx, (th - kit.CAP) // 2 - kit.CAP_TOP))
    return upscale(s, k)


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------
def draw(dest: pygame.Surface, lay: Layout, icons: dict[str, pygame.Surface], k: int,
         hover: str | None, held: str | None, shift_label: str) -> None:
    """The sprues, every part on them, the held and hovered openings marked."""
    for rect, rows in lay.frames:
        kit.place(dest, frame(rows, lay.cell, k), rect.x, rect.y, k)
    if lay.shift_at is not None:
        kit.place(dest, kit.keycap(shift_label, k, kit.role("ink"), kit.role("paper")), *lay.shift_at, k)
    for c in lay.cells:
        o = c.rect
        if c.part_id == held:
            pygame.draw.rect(dest, kit.role("paper"), kit.rect_to_screen(o, k))
            pygame.draw.rect(dest, kit.role("ink"), kit.rect_to_screen(o, k), k)
        elif c.part_id == hover:
            pygame.draw.rect(dest, kit.role("decal"), kit.rect_to_screen(o, k))
        icon = icons.get(c.part_id)
        if icon is not None:
            iw, ih = icon.get_width() // k, icon.get_height() // k
            ix = o.x + style.WS_SPRUE_TAB[0] + 1
            kit.place(dest, icon, ix + (o.right - ix - iw) // 2, o.y + (o.h - ih) // 2, k)
        state = "held" if c.part_id == held else "hover" if c.part_id == hover else "rest"
        kit.place(dest, tab(c.tab, state, k), o.x, o.y, k)


@lru_cache(maxsize=32)
def card(name: str, description: str, stat_lines: tuple[str, ...], tab_label: str, keys: tuple[str, ...],
         meta: str, k: int) -> pygame.Surface:
    """A part's tooltip: an instruction-sheet slip with the number, name, keys, size and notes."""
    w = style.WS_TIP_W
    pad = style.WS_SHEET_PAD
    inner = w - 2 * pad
    face = fonts.pixel_face(1)
    desc = face.wrap(description, inner) if description else []
    stats = [ln for line in stat_lines for ln in face.wrap(line, inner)]
    line = style.WS_LINE
    h = pad + style.WS_SPRUE_TAB[1] + 4 + line + 2 + (len(desc) * line + 4 if desc else 0)
    h += (len(stats) * line + 4 if stats else 0) + pad - 4
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1, kit.role("paper"), kit.role("ink")), (0, 0))
    ink, soft = kit.role("ink"), kit.role("ink_soft")
    x, y = pad, pad
    t = tab(tab_label, "rest", 1)
    s.blit(t, (x, y))
    s.blit(kit.text(name, ink), (x + t.get_width() + 4, y + (style.WS_SPRUE_TAB[1] - kit.CAP) // 2 - kit.CAP_TOP))
    y += style.WS_SPRUE_TAB[1] + 4
    s.blit(kit.text(meta, soft), (x, y - kit.CAP_TOP))
    kx = w - pad
    for key in reversed(keys):                      # the keys that pick it, on the size row
        cap = kit.keycap(key, 1, ink)
        kx -= cap.get_width()
        s.blit(cap, (kx, y + (kit.CAP - kit.KEY_H) // 2))
        kx -= 2
    y += line + 2
    for ln in desc:
        s.blit(kit.text(ln, ink), (x, y - kit.CAP_TOP))
        y += line
    if desc:
        y += 4
    if stats:
        s.fill(kit.role("paper_rule"), (x, y - 3, inner, 1))
        for ln in stats:
            s.blit(kit.text(ln, soft), (x, y - kit.CAP_TOP))
            y += line
    return upscale(s, k)


def clear_caches() -> None:
    for fn in (frame, tab, card):
        fn.cache_clear()
