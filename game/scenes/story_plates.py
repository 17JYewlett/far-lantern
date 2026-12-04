"""Where a story flight's plates and their leaders go, beside story_overlay.py: geometry, and the decals kept whole.

    crosses(a, b)               do two leader segments (x0, y0, x1, y1), logical pixels, cross?
    edge_start(x, y, size, target)   where a label plate's leader starts: the plate's point nearest the target
    site_left(point, vessel)    a landing place's plate goes on its far side from the lander (True: to its left),
                                so its leader never runs through the lander or meets the lander's own in an X
    lander_box(vessel)          the box round the lander that a landing place's leader keeps out of (LANDER_BOX)
    stop_above(start, end, floor)   a leader to a place behind the HUD's bottom strip stops at the strip's top
    Keep(pen, rects)            the decals' pixels as first drawn (the objectives, the radio line); restore(over)
                                puts them back once the call-outs are drawn, so a leader that had to cross one
                                passes under it and never strikes through its words. A plate drawn since (`over`:
                                one with nowhere clear to go) stays on top: only leaders pass under

Logical pixels on the kit's grid (game/ui/kit.py) throughout.
"""
from __future__ import annotations

import pygame

from game.ui import kit

LANDER_BOX = 8               # logical px round the lander's point: a landing place's leader keeps out of it


def _side(ax: float, ay: float, bx: float, by: float, px: float, py: float) -> float:
    return (bx - ax) * (py - ay) - (by - ay) * (px - ax)


def crosses(a, b) -> bool:
    """Do segments `a` and `b` ((x0, y0, x1, y1) each) cross? Touching at an end counts (two leaders to the
    same point meet there)."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    d1 = _side(bx0, by0, bx1, by1, ax0, ay0)
    d2 = _side(bx0, by0, bx1, by1, ax1, ay1)
    d3 = _side(ax0, ay0, ax1, ay1, bx0, by0)
    d4 = _side(ax0, ay0, ax1, ay1, bx1, by1)
    if ((d1 > 0) != (d2 > 0) and d1 != 0 and d2 != 0) and ((d3 > 0) != (d4 > 0) and d3 != 0 and d4 != 0):
        return True

    def on(px, py, x0, y0, x1, y1) -> bool:
        return min(x0, x1) <= px <= max(x0, x1) and min(y0, y1) <= py <= max(y0, y1)
    return ((d1 == 0 and on(ax0, ay0, bx0, by0, bx1, by1)) or (d2 == 0 and on(ax1, ay1, bx0, by0, bx1, by1))
            or (d3 == 0 and on(bx0, by0, ax0, ay0, ax1, ay1)) or (d4 == 0 and on(bx1, by1, ax0, ay0, ax1, ay1)))


def edge_start(x: int, y: int, size: tuple[int, int], target: tuple[int, int]) -> tuple[int, int]:
    """Where a label plate at (x, y) of `size` starts its leader to `target`: the plate's nearest point."""
    w, h = size
    return max(x, min(x + w - 1, target[0])), max(y, min(y + h - 1, target[1]))


def site_left(point: tuple[int, int], vessel: tuple[int, int] | None) -> bool:
    """Does a landing place's plate go to its left (away from a lander to its right, or with no lander)?"""
    return vessel is None or point[0] <= vessel[0]


def lander_box(vessel: tuple[int, int]) -> pygame.Rect:
    """The box round the lander's point (LANDER_BOX each way) a landing place's leader keeps out of."""
    return pygame.Rect(vessel[0] - LANDER_BOX, vessel[1] - LANDER_BOX, 2 * LANDER_BOX + 1, 2 * LANDER_BOX + 1)


def stop_above(start: tuple[int, int], end: tuple[int, int], floor: int) -> tuple[int, int]:
    """Where a leader from `start` to `end` stops: at `end`, or where it meets the line y = `floor` when `end`
    is below it (a landing place behind the HUD's bottom strip; its beacon stands above it)."""
    (sx, sy), (ex, ey) = start, end
    if ey <= floor or sy >= floor:
        return end
    t = (floor - sy) / (ey - sy)
    return int(round(sx + (ex - sx) * t)), floor


def minus(box: pygame.Rect, holes) -> list[pygame.Rect]:
    """`box` less the `holes` (rects in the same space), as rects that do not overlap."""
    pieces = [pygame.Rect(box)]
    for hole in holes:
        out = []
        for p in pieces:
            c = p.clip(hole)
            if not (c.w and c.h):
                out.append(p)
                continue
            if c.top > p.top:
                out.append(pygame.Rect(p.left, p.top, p.w, c.top - p.top))
            if c.bottom < p.bottom:
                out.append(pygame.Rect(p.left, c.bottom, p.w, p.bottom - c.bottom))
            if c.left > p.left:
                out.append(pygame.Rect(p.left, c.top, c.left - p.left, c.h))
            if c.right < p.right:
                out.append(pygame.Rect(c.right, c.top, p.right - c.right, c.h))
        pieces = out
    return pieces


class Keep:
    """The pixels of some decals as drawn, to put back over anything drawn across them since."""

    def __init__(self, pen: kit.Pen, rects) -> None:
        self.dest = pen.dest
        self.k = pen.k
        self.saved: list[tuple[pygame.Rect, pygame.Surface]] = []
        bounds = self.dest.get_rect()
        for r in rects:
            if not (r.w and r.h):
                continue
            box = kit.rect_to_screen(r, pen.k).clip(bounds)
            if box.w and box.h:
                self.saved.append((box, self.dest.subsurface(box).copy()))

    def restore(self, over=()) -> None:
        """Put the decals back as they were drawn: a leader across one now passes under it. The plates in
        `over` (logical rects drawn since: a plate that found no clear spot covers part of a decal) stay
        on top of it."""
        holes = [kit.rect_to_screen(r, self.k) for r in over if r.w and r.h]
        for box, pixels in self.saved:
            for piece in minus(box, holes):           # the decal is opaque: its notched corners keep what is under
                self.dest.blit(pixels, piece.topleft, piece.move(-box.x, -box.y))
