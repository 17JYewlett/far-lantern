"""Call-outs over the world: an instruction-sheet call-out printed on a small paper plate.

The kit's own call-out (``kit.draw_callout``) is one ink straight onto the
page; that suits the menu's box art, whose sky is known. Over the flight's
world (a pale day sky, the night, Mars sand) and over the workshop's busy mat
one ink cannot read everywhere, so these pieces put the one ink on a plate of
paper instead of outlining the letters:

    plate = callout_plate(1, "Space", "Light the engine", k)          # cached, K-scaled
    rect = draw_plate_callout(ui, x, y, 1, "Space", "Light the engine", k, target=(320, 190))
    rect = draw_plate_text(ui, x, y, "Must touch another part", k)      # a label on its own plate
    draw_cased_arrow(ui, x0, y0, x1, y1, k)                             # a leader that reads anywhere

A plate is one row: the circled step number, the key in a single-ruled box,
the label. The leader leaves the circle, runs under the plate's edge and ends
in a filled arrowhead on the target; it is the plate's ink cased in the
plate's paper (1 px each side), so it reads on dark and pale ground alike.
Colours are theme roles (ink on paper; ``color`` swaps the ink, e.g. hot red
for the abort window). Positions and sizes are logical pixels.
"""
from __future__ import annotations

from functools import lru_cache

import pygame

from game.ui import kit
from game.ui.draw import blank, upscale

RGB = tuple[int, int, int]

PLATE_PAD = 3                  # plate edge to its contents
TEXT_PAD = (4, 3, 4)           # a text plate: sides, above the capitals, below them (room for descenders)
CASE = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))


def _rgb(color, default: str) -> RGB:
    return kit.role(default) if color is None else (int(color[0]), int(color[1]), int(color[2]))


def _row_h() -> int:
    return max(kit.CIRCLE_D, kit.KEY_H)


def plate_size(key: str | None, label: str) -> tuple[int, int]:
    """Logical (w, h) of a call-out plate."""
    w = PLATE_PAD + kit.CIRCLE_D
    if key:
        w += kit.CALLOUT_GAP + kit.keycap(key, 1).get_width()
    if label:
        w += kit.CALLOUT_GAP + kit.text_width(label) - 1
    return w + PLATE_PAD, _row_h() + 2 * PLATE_PAD


def circle_centre(x: int, y: int) -> tuple[float, float]:
    """Logical centre of the circled number of a plate whose top-left is (x, y)."""
    oy = (_row_h() - kit.CIRCLE_D) // 2
    return x + PLATE_PAD + kit.CIRCLE_D / 2.0, y + PLATE_PAD + oy + kit.CIRCLE_D / 2.0


@lru_cache(maxsize=64)
def callout_plate(n, key: str | None, label: str, k: int = 1, color: RGB | None = None,
                  pressed: bool = False) -> pygame.Surface:
    """The plate: paper, a 1 px edge (the ink's colour when it is not plain ink), notched corners;
    on it the circled number, the key in a single-ruled box (filled while ``pressed``) and the label."""
    ink = _rgb(color, "ink")
    plain = color is None or ink == kit.role("ink")
    w, h = plate_size(key, label)
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1, kit.role("paper"), kit.role("decal_edge") if plain else ink), (0, 0))
    row = _row_h()
    x, y = PLATE_PAD, PLATE_PAD
    s.blit(kit.circled(n, 1, ink), (x, y + (row - kit.CIRCLE_D) // 2))
    x += kit.CIRCLE_D + kit.CALLOUT_GAP
    if key:
        cap = kit.keycap(key, 1, kit.role("paper") if pressed else ink, fill=ink if pressed else None)
        s.blit(cap, (x, y + (row - kit.KEY_H) // 2))
        x += cap.get_width() + kit.CALLOUT_GAP
    if label:
        s.blit(kit.text(label, ink), (x, y + (row - kit.CAP) // 2 - kit.CAP_TOP))
    return upscale(s, k)


def draw_cased_arrow(dest: pygame.Surface, x0: int, y0: int, x1: int, y1: int, k: int, color=None,
                     casing=None) -> None:
    """A leader ending in a filled arrowhead at (x1, y1), in ``color`` (ink) cased in ``casing`` (paper)."""
    ink, case = _rgb(color, "ink"), _rgb(casing, "paper")
    for dx, dy in CASE:
        kit.draw_arrow(dest, x0 + dx, y0 + dy, x1 + dx, y1 + dy, k, case)
    kit.draw_arrow(dest, x0, y0, x1, y1, k, ink)


def leader_start(cx: float, cy: float, target: tuple[int, int]) -> tuple[int, int] | None:
    """Where a leader from a circle centred at (cx, cy) to ``target`` starts (None when they are too close)."""
    dx, dy = target[0] - cx, target[1] - cy
    dist = (dx * dx + dy * dy) ** 0.5
    r = kit.CIRCLE_D / 2.0 + kit.LEADER_GAP
    if dist <= r + kit.ARROW_LEN + 2:
        return None
    return int(cx + dx / dist * r), int(cy + dy / dist * r)


def draw_plate_callout(dest: pygame.Surface, x: int, y: int, n, key: str | None, label: str, k: int,
                       target: tuple[int, int] | None = None, color=None, pressed: bool = False) -> pygame.Rect:
    """A call-out plate with its top-left at logical (x, y) and a cased leader to ``target``.
    The leader is drawn first, so the plate covers the part of it that starts under the plate.
    Returns the plate's logical rect (not the leader)."""
    if target is not None:
        cx, cy = circle_centre(x, y)
        start = leader_start(cx, cy, target)
        if start is not None:
            draw_cased_arrow(dest, start[0], start[1], int(target[0]), int(target[1]), k, color)
    plate = callout_plate(n, key, label, k, None if color is None else _rgb(color, "ink"), pressed)
    dest.blit(plate, (x * k, y * k))
    return pygame.Rect(x, y, plate.get_width() // k, plate.get_height() // k)


def text_plate_size(lines: tuple[str, ...] | list[str], pitch: int = 12) -> tuple[int, int]:
    """Logical (w, h) of a text plate for these lines at ``pitch`` rows apart."""
    side, top, bottom = TEXT_PAD
    tw = max((kit.text_width(s) - 1 for s in lines), default=0)
    return tw + 2 * side, top + kit.CAP + (len(lines) - 1) * pitch + bottom


def draw_plate_text(dest: pygame.Surface, x: int, y: int, s: str, k: int, align: str = "left",
                    ink=None) -> pygame.Rect:
    """Pixel-face text with its capitals' top at logical (x, y), on a small paper plate.
    Returns the text's rect (x, y, width, CAP), as kit text would be placed."""
    w = kit.text_width(s)
    x = x - w if align == "right" else x - w // 2 if align == "center" else x
    draw_plate_lines(dest, x, y, [s], k, ink=ink)
    return pygame.Rect(x, y, w, kit.CAP)


def draw_plate_lines(dest: pygame.Surface, x: int, y: int, lines: list[str], k: int, pitch: int = 12,
                     ink=None, xs: list[int] | None = None) -> pygame.Rect:
    """Several lines on one plate: the first line's capitals start at (x, y) (or at (xs[i], y + i * pitch)
    when each line has its own x). Returns the plate's logical rect."""
    side, top, _ = TEXT_PAD
    xs = list(xs) if xs is not None else [x] * len(lines)
    left = min(xs)
    right = max(lx + kit.text_width(s) - 1 for lx, s in zip(xs, lines))
    _, h = text_plate_size(lines, pitch)
    w = right - left + 2 * side
    rect = pygame.Rect(left - side, y - top, w, h)
    dest.blit(kit.decal(w, h, k, kit.role("paper"), kit.role("decal_edge")), (rect.x * k, rect.y * k))
    col = _rgb(ink, "ink")
    for i, (lx, s) in enumerate(zip(xs, lines)):
        dest.blit(kit.text(s, col, k), (lx * k, (y + i * pitch - kit.CAP_TOP) * k))
    return rect


def clear_caches() -> None:
    callout_plate.cache_clear()
