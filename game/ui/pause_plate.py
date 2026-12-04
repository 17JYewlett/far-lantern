"""The pause plate: what a held flight shows over the frozen world.

    rows = [("carry_on", "Space", "Carry on"), ("again", "R", "Fly again"), ("menu", "Esc", "Menu")]
    w, h = plate_size("PAUSED", rows)                     logical size
    x, y = place((w, h), bounds, avoid)                   where it sits: high, near the middle, clear of avoid
    plate = draw(ui, x, y, "PAUSED", rows, k)             -> Plate(rect, rows): the rows' rects, for clicks

One paper plate on the kit's grid, as the call-out plates are (paper, a 1 px
decal edge, notched corners): the stencil title, then a row per choice, its
key in a single-ruled box (a pad's button picture when the cap says `pad:`),
right-aligned in a column as in a key legend, and its words, all in navy ink. No hot red: nothing is burning while the
game waits.

Where it goes: the frame's centre belongs to the world, so the plate sits as
high as it can, as near the middle as it can, clear of everything in `avoid`
(the HUD's pieces and what other layers reserved on it, the now-playing
notice, the rocket). With no clear spot in the top part of the frame it takes
the spot that covers least. game/pause.py decides when it shows, which rows
it has (and their caps, for the device in use) and what `avoid` holds; this
module only measures, places and draws. Logical pixels throughout.

Imports: pygame and game/ui only (never game/input: the caps arrive as data).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from game.ui import kit, stencil

Row = tuple[str, str, str]           # (choice id, key cap, words)

# --------------------------------------------------------------------------
# Measures (logical pixels)
# --------------------------------------------------------------------------
PAD = 5                  # plate edge to its contents
TITLE_H = kit.MEDIUM     # the stencil title's height
TITLE_GAP = 5            # title to the first row
ROW_GAP = 2              # between rows
KEY_GAP = 4              # the key column to the words
STEP = 4                 # the placement search moves this far at a time
DEPTH = 0.45             # the plate's top stays in this top share of the bounds while it searches


@dataclass
class Plate:
    """What was drawn: the plate's logical rect and each row's (id, logical rect)."""

    rect: pygame.Rect
    rows: list[tuple[str, pygame.Rect]] = field(default_factory=list)

    def row_at(self, x: int, y: int) -> str | None:
        """The id of the row under a logical point, or None."""
        for rid, r in self.rows:
            if r.collidepoint(x, y):
                return rid
        return None


def _key_w(rows: list[Row]) -> int:
    return max((kit.keycap(cap, 1).get_width() for _, cap, _ in rows if cap), default=0)


def plate_size(title: str, rows: list[Row]) -> tuple[int, int]:
    """Logical (w, h) of the plate for this title and these rows."""
    key_w = _key_w(rows)
    words_w = max((kit.text_width(words) - 1 for _, _, words in rows), default=0)
    w = max(stencil.width(title, TITLE_H), key_w + KEY_GAP + words_w) + 2 * PAD
    h = PAD + TITLE_H + TITLE_GAP + len(rows) * kit.KEY_H + max(0, len(rows) - 1) * ROW_GAP + PAD
    return w, h


def _cover(r: pygame.Rect, avoid: list[pygame.Rect]) -> int:
    """How many logical pixels of `r` the avoid rects cover (overlaps counted twice: good enough to rank)."""
    total = 0
    for a in avoid:
        c = r.clip(a)
        total += c.w * c.h
    return total


def place(size: tuple[int, int], bounds: pygame.Rect, avoid: list[pygame.Rect]) -> tuple[int, int]:
    """Top-left of the plate: the highest spot in the top DEPTH of `bounds`, then the one nearest the middle,
    that is clear of every rect in `avoid`; with none clear, the spot there that covers least of them."""
    w, h = size
    left, right = bounds.left, max(bounds.left, bounds.right - w)
    mid = bounds.centerx - w // 2
    xs = sorted(set(range(left, right + 1, STEP)) | {max(left, min(right, mid))}, key=lambda x: (abs(x - mid), x))
    bottom = max(bounds.top, min(bounds.bottom - h, bounds.top + int(bounds.h * DEPTH)))
    ys = list(range(bounds.top, bottom + 1, STEP))
    hard = [pygame.Rect(a) for a in avoid if a.w > 0 and a.h > 0]
    for y in ys:
        for x in xs:
            if pygame.Rect(x, y, w, h).collidelist(hard) < 0:
                return x, y
    best = (ys[0], xs[0])
    best_cover = None
    for y in ys[::2]:
        for x in xs[::2]:
            cover = _cover(pygame.Rect(x, y, w, h), hard)
            if best_cover is None or cover < best_cover:
                best, best_cover = (y, x), cover
    return best[1], best[0]


def draw(dest: pygame.Surface, x: int, y: int, title: str, rows: list[Row], k: int) -> Plate:
    """Draw the plate with its top-left at logical (x, y) onto a screen-sized surface. Returns what was drawn."""
    w, h = plate_size(title, rows)
    pen = kit.Pen(dest, k)
    ink = kit.role("ink")
    rect = pen.decal(x, y, w, h, fill=kit.role("paper"), edge=kit.role("decal_edge"))
    pen.stencil(x + PAD, y + PAD, title, TITLE_H, ink)
    key_w = _key_w(rows)
    ry = y + PAD + TITLE_H + TITLE_GAP
    out = Plate(rect)
    for rid, cap, words in rows:
        if cap:                                        # right-aligned in the key column, as a key legend is
            cw = kit.keycap(cap, 1).get_width()
            pen.keycap(x + PAD + key_w - cw, ry, cap, ink)
        pen.text(x + PAD + key_w + KEY_GAP, ry + (kit.KEY_H - kit.CAP) // 2, words, ink)
        out.rows.append((rid, pygame.Rect(x, ry - ROW_GAP // 2, w, kit.KEY_H + ROW_GAP)))
        ry += kit.KEY_H + ROW_GAP
    return out
