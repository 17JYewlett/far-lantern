"""Where Marmalade's edge tag goes in a story flight, and when it shows instead of her plate (eruption_flight
draws both, on the kit's grid).

    behind(avoid, point, was)                   the HUD edge pieces her caldera is behind (with a margin each way)
    stop_short(start, end, pieces)              her plate's leader stops short of a piece she is just under
    spot(pen, target, size, behind, blocks)     (rect, arrow, first) or None: where the tag goes, the way its arrow
                                                points ((1, 0) right, (0, 1) down) and whether the arrow sits at the
                                                tag's left end (else its right, as on the storm's tag)

Off screen, the tag sits where the line from the middle of the view to her leaves it (as the storm's tag on Red
Dust does). With her caldera behind one of the HUD's edge pieces (the bottom strip, the jar, a decal), it sits
just past them the shortest way out, its arrow pointing back at her: straight down at her from above the strip or
the jar. Either way it keeps clear of `blocks`: what the overlay has drawn and the HUD's edge pieces (review,
round 2: placed by the off-screen rule, the tag of a caldera behind the jar sat on the jar's lid, its arrow
pointing left). eruption_flight imports these and keeps the tag's numbers by name.
"""
from __future__ import annotations

import math

import pygame

from game.ui import kit

# --------------------------------------------------------------------------
# Tuning (logical pixels)
# --------------------------------------------------------------------------
TAG_PAD = 3                    # inside her edge tag
TAG_BOTTOM = 58                # off screen, the tag stays this far above the window's bottom (the strip)
TAG_STEPS = (0, 1, -1, 2, -2, 3, -3, 4, -4)   # off screen: its spots along the edge, in tag lengths ...
TAG_INWARD = (0, 1, 2)         # ... then those a row (or a column) further in, till one is clear (the jar stands
                               # above TAG_BOTTOM on the left)
TAG_GAP = 2                    # between the tag and the HUD piece she is behind
BEHIND_IN = 2                  # her caldera goes behind a HUD piece this far inside it ...
BEHIND_OUT = 3                 # ... and comes out this far outside it: no plate-tag-plate flicker as she grazes the
                               # jar's corner (review, round 2). Inside by less, her plate stays: its leader stops
                               # short of the piece (stop_short)


def behind(avoid: list[pygame.Rect], point: tuple[int, int], was: bool) -> list[pygame.Rect]:
    """The HUD edge pieces (`avoid`, the overlay's) her caldera `point` is behind: BEHIND_IN px inside one, or,
    behind last frame (`was`), until BEHIND_OUT px outside them."""
    grow = 2 * BEHIND_OUT if was else -2 * BEHIND_IN
    return [r for r in avoid if r.w and r.h and r.inflate(grow, grow).collidepoint(point)]


def stop_short(start: tuple[int, int], end: tuple[int, int], pieces: list[pygame.Rect]) -> tuple[int, int]:
    """Where her plate's leader from `start` (on the plate) to `end` (her caldera) stops: at `end`, or, with her
    caldera just under a HUD piece (less than BEHIND_IN inside: her plate stays), at its last pixel before it."""
    under = [r for r in pieces if r.w and r.h and r.collidepoint(end)]
    if not under:
        return end
    (sx, sy), (ex, ey) = start, end
    n = max(abs(ex - sx), abs(ey - sy))
    last = start
    for i in range(1, n + 1):
        p = (round(sx + (ex - sx) * i / n), round(sy + (ey - sy) * i / n))
        if any(r.collidepoint(p) for r in under):
            break
        last = p
    return last


def tag_size(label: str) -> tuple[int, int]:
    """The tag's logical size: the label, and the arrowhead's square beside it."""
    return kit.text_width(label) - 1 + 3 * TAG_PAD + 2 * kit.ARROW_LEN + 1, kit.CAP + 2 * TAG_PAD


def spot(pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], behind: list[pygame.Rect],
         blocks: list[pygame.Rect]) -> tuple[pygame.Rect, tuple[float, float], bool] | None:
    """Where the tag goes for her caldera `target` (logical), clear of `blocks`: beside the pieces she is behind
    (`behind`), else (and when no spot there is clear) at the edge of the view. None when no spot is clear."""
    found = _beside(pen, target, size, blocks) if behind else None
    return found if found is not None else _at_edge(pen, target, size, blocks)


def _at_edge(pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], blocks: list[pygame.Rect]):
    """Where the line from the middle of the view to her leaves it, stepped along that edge, then a row (or a
    column) in from it, till it is clear; its arrow square to the edge."""
    from game.scenes import story_overlay as so
    w, h = size
    left, right = so.MARGIN, pen.w - so.MARGIN
    top, bottom = so.CALLOUT_TOP, pen.h - TAG_BOTTOM
    cx, cy = pen.w / 2.0, (top + bottom) / 2.0
    dx, dy = target[0] - cx, target[1] - cy
    if dx == 0 and dy == 0:
        return None
    scale = min((right - cx) / dx if dx > 0 else (left - cx) / dx if dx < 0 else math.inf,
                (bottom - cy) / dy if dy > 0 else (top - cy) / dy if dy < 0 else math.inf)
    ex, ey = cx + dx * scale, cy + dy * scale
    dist = max(1.0, math.hypot(dx, dy))
    ux, uy = dx / dist, dy / dist
    x = int(max(left, min(right - w, ex - w / 2 - ux * w / 2)))
    y = int(max(top, min(bottom - h, ey - h / 2 - uy * h / 2)))
    along_x = abs(ux) < abs(uy)                       # on the top or bottom edge: step sideways, else up or down
    arrow = (math.copysign(1.0, ux), 0.0) if abs(ux) >= abs(uy) else (0.0, math.copysign(1.0, uy))
    for inward in TAG_INWARD:
        for step in TAG_STEPS:
            if along_x:
                nx = int(max(left, min(right - w, x + step * (w + 2))))
                ny = int(max(top, min(bottom - h, y - math.copysign(inward * (h + 2), uy))))
            else:
                nx = int(max(left, min(right - w, x - math.copysign(inward * (w + 2), ux))))
                ny = int(max(top, min(bottom - h, y + step * (h + 2))))
            rect = pygame.Rect(nx, ny, w, h)
            if rect.collidelist(blocks) < 0:
                return rect, arrow, False
    return None


def _beside(pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], blocks: list[pygame.Rect]):
    """Just past what covers her, the shortest way out (above the strip or the jar, beside a decal on a side
    edge), its arrow pointing back at her from the end of the tag nearer her; pushed further that way past
    anything else it would cover. None when every way runs off the view."""
    from game.scenes import story_overlay as so
    w, h = size
    lo_x, hi_x, lo_y, hi_y = so.MARGIN, pen.w - so.MARGIN - w, so.CALLOUT_TOP, pen.h - so.MARGIN - h
    near = TAG_PAD + kit.ARROW_LEN                    # the arrow's middle from its end of the tag
    ways = []
    for way in ((0, -1), (0, 1), (-1, 0), (1, 0)):    # up first: the strip and the jar are on the bottom edge
        out = _way_out(target, way, blocks, (pen.w, pen.h))
        if out is not None:
            ways.append((abs(out[0] - target[0]) + abs(out[1] - target[1]), way, out))
    for _, (ox, oy), (fx, fy) in sorted(ways, key=lambda way: way[0]):
        if oy:                                        # above (below) them, the arrow over her: by the window's
            first = target[0] - (w - 1 - near) < lo_x  # left edge, at the tag's left end
            x = target[0] - near if first else target[0] - (w - 1 - near)
            x, y = max(lo_x, min(hi_x, x)), (fy - TAG_GAP - h + 1 if oy < 0 else fy + TAG_GAP)
        else:                                         # beside them, the arrow at the end nearer her
            first = ox > 0
            x, y = (fx - TAG_GAP - w + 1 if ox < 0 else fx + TAG_GAP), max(lo_y, min(hi_y, target[1] - h // 2))
        for _ in range(len(blocks) + 1):
            if not (lo_x <= x <= hi_x and lo_y <= y <= hi_y):
                break
            rect = pygame.Rect(x, y, w, h)
            hits = [r for r in blocks if r.colliderect(rect)]
            if not hits:
                return rect, (float(-ox), float(-oy)), first
            if oy:
                y = min(r.top for r in hits) - TAG_GAP - h if oy < 0 else max(r.bottom for r in hits) + TAG_GAP
            else:
                x = min(r.left for r in hits) - TAG_GAP - w if ox < 0 else max(r.right for r in hits) + TAG_GAP
    return None


def _way_out(point: tuple[int, int], way: tuple[int, int], blocks: list[pygame.Rect],
             size: tuple[int, int]) -> tuple[int, int] | None:
    """The first point from `point` going `way` (a unit step) that is under none of `blocks` (`point` itself when
    it is under none); None when that way leaves the window (`size`) first."""
    px, py = point
    while 0 <= px < size[0] and 0 <= py < size[1]:
        hit = next((r for r in blocks if r.collidepoint(px, py)), None)
        if hit is None:
            return px, py
        px = (hit.left - 1 if way[0] < 0 else hit.right) if way[0] else px
        py = (hit.top - 1 if way[1] < 0 else hit.bottom) if way[1] else py
    return None
