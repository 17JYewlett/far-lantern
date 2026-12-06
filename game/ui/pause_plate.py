"""The pause plate: what a held flight shows over the frozen world.

    rows = [("carry_on", "Space", "Carry on"), ("again", "R", "Fly again"), ("menu", "Esc", "Menu")]
    w, h = plate_size("PAUSED", rows)                         logical size
    x, y = place((w, h), bounds, avoid, gap, prefer, keep)    where it sits: high, near the middle, clear of avoid
    plate = draw(ui, x, y, "PAUSED", rows, k)                 -> Plate(rect, rows): the rows' rects, for clicks

One paper plate on the kit's grid, as the call-out plates are (paper, a 1 px
decal edge, notched corners): the stencil title, then a row per choice, its
key in a single-ruled box (a pad's button picture when the cap says `pad:`),
right-aligned in a column as in a key legend, and its words, all in navy ink. No hot red: nothing is burning while the
game waits.

Where it goes: the frame's centre belongs to the world, so the plate sits as
high as it can, as near the middle as it can, clear of everything in `avoid`
(the HUD's pieces and what other layers reserved on it, the now-playing
notice, the rocket) and `gap` pixels from each, as the HUD's pieces keep
apart; and, where it can, clear of everything in `prefer` too (what is
already drawn on the UI layer: a call-out's leader, a label on the world). It
looks first in the top DEPTH of the frame, then lower down; only with no spot
clear anywhere does it give up the gap and sit flush, and only then does it
give up `prefer`; only with nothing clear at all does it take the spot that
covers least, and even then never one over a rect in `keep` (the toasts up:
"High enough! X now" is read through the pause) while a spot clear of them is
left. The search is exact, not on a grid: a highest spot always has
its top on the frame's top or on the bottom of something it keeps clear of,
and the spot nearest the middle on that row has a side on the middle or
against something, so those are the only places it tries (about a thousand,
for a few dozen rects). game/pause.py decides when it shows, which rows it
has (and their caps, for the device in use) and what `avoid` and `prefer`
hold; this module only measures, places and draws. Logical pixels throughout.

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
DEPTH = 0.45             # the plate's top stays in this top share of the bounds if it can
FALLBACK_STEP = 8        # with nothing clear anywhere, the least-cover search moves this far at a time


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


def _highest_clear(w: int, h: int, bounds: pygame.Rect, rects: list[pygame.Rect], lowest: int,
                   mid: int) -> tuple[int, int] | None:
    """The highest top-left in `bounds` (top no lower than `lowest`), then the one nearest `mid`, where a w x h
    plate overlaps none of `rects`; None when there is none. Exact: see the module's note."""
    left, right = bounds.left, max(bounds.left, bounds.right - w)
    ys = sorted({bounds.top} | {r.bottom for r in rects if bounds.top < r.bottom <= lowest})
    xs = {left, right, mid} | {r.right for r in rects} | {r.left - w for r in rects}
    xs = sorted((x for x in xs if left <= x <= right), key=lambda x: (abs(x - mid), x))
    for y in ys:
        for x in xs:
            if pygame.Rect(x, y, w, h).collidelist(rects) < 0:
                return x, y
    return None


def place(size: tuple[int, int], bounds: pygame.Rect, avoid: list[pygame.Rect], gap: int = 0,
          prefer: list[pygame.Rect] | tuple = (), keep: list[pygame.Rect] | tuple = ()) -> tuple[int, int]:
    """Top-left of the plate: the highest spot in `bounds`, then the one nearest the middle, that is clear of
    every rect in `avoid` (and, if it can be, in `prefer`) by `gap` pixels. With `prefer` and then without it,
    it tries in turn: the top DEPTH of the bounds with the gap, all of them with the gap, the top DEPTH flush,
    all of them flush. With nothing clear of `avoid`, the spot that covers least of it; but never one over a
    rect in `keep` (a toast: it is read through the pause) while a spot clear of them is left, `gap` from them
    if it can be."""
    w, h = size
    left, right = bounds.left, max(bounds.left, bounds.right - w)
    mid = max(left, min(right, bounds.centerx - w // 2))
    floor = max(bounds.top, bounds.bottom - h)                  # the lowest top that keeps the plate inside
    band = max(bounds.top, min(floor, bounds.top + int(bounds.h * DEPTH)))
    kept = [pygame.Rect(a) for a in keep if a.w > 0 and a.h > 0]
    hard = [pygame.Rect(a) for a in avoid if a.w > 0 and a.h > 0]
    hard += [r for r in kept if r not in hard]
    soft = [pygame.Rect(a) for a in prefer if a.w > 0 and a.h > 0]
    for rects in ((hard + soft, hard) if soft else (hard,)):
        spaced = [r.inflate(2 * gap, 2 * gap) for r in rects] if gap > 0 else rects
        for blocks, lowest in ((spaced, band), (spaced, floor), (rects, band), (rects, floor)):
            spot = _highest_clear(w, h, bounds, blocks, lowest, mid)
            if spot is not None:
                return spot
    kept_spaced = [r.inflate(2 * gap, 2 * gap) for r in kept] if gap > 0 else kept
    xs = set(range(left, right + 1, FALLBACK_STEP)) | {mid}
    ys = set(range(bounds.top, floor + 1, FALLBACK_STEP))
    for r in kept_spaced + kept:                                # and flush against each kept rect, beside or above
        xs |= {r.right, r.left - w}
        ys |= {r.bottom, r.top - h}
    best, best_rank = (mid, bounds.top), None
    for y in sorted(v for v in ys if bounds.top <= v <= floor):
        for x in sorted(v for v in xs if left <= v <= right):
            r = pygame.Rect(x, y, w, h)
            rank = (_cover(r, kept), _cover(r, hard), _cover(r, kept_spaced), y, abs(x - mid))
            if best_rank is None or rank < best_rank:
                best, best_rank = (x, y), rank
    return best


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
