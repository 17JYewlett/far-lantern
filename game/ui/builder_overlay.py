"""What the workshop draws on and around the build grid, in the Sprue and Decals kit.

The cutting mat (a ruled frame with the grid points inside an open middle, so
the rocket on the pad shows through), the balance markers (centre of mass,
centre of pressure, thrust line), the held part's footprint, and call-outs
and notes printed on small paper plates (game/ui/callouts.py) so their one ink
reads over the sky, the hull, the ground and the mat's own lines alike. The rocket itself is NOT drawn here: the GPU draws it underneath.

Line grammar: solid is what exists now, dashed is what is predicted, a notch
marks where two things meet. So the footprint of a part not yet placed is
dashed, the mirror axis (where the twin will go) is dashed while mirroring is
on, and the centreline is notched top and bottom where the two halves meet.

Everything is in logical pixels on the kit's grid (``game/ui/kit.py``): baked
at logical size, scaled by K with nearest-neighbour, placed at multiples of K.
Static pieces are cached; ``kit.clear_caches`` does not reach them, so
``clear_caches`` here does.
"""
from __future__ import annotations

from functools import lru_cache

import pygame

from game import config
from game.ui import callouts, kit, style
from game.ui.draw import blank, disc_mask, paint, poly_mask, ring_mask, upscale

HALO = ((1, 0), (-1, 0), (0, 1), (0, -1))
UP = kit.ARROW_STEPS * 3 // 4            # arrowhead step pointing up the screen
LEFT, RIGHT = kit.ARROW_STEPS // 2, 0


# --------------------------------------------------------------------------
# The cutting mat
# --------------------------------------------------------------------------
def mat_rect(grid: pygame.Rect) -> pygame.Rect:
    """The mat around a logical grid rect: the ruler band on the left, a thin band elsewhere."""
    r, b = style.WS_MAT_RULER, style.WS_MAT_BAND
    return pygame.Rect(grid.x - r, grid.y - b, grid.w + r + b, grid.h + 2 * b)


@lru_cache(maxsize=8)
def mat(cols: int, rows: int, cell: int, k: int, mirror: bool) -> pygame.Surface:
    """The cutting mat for a cols x rows grid of `cell` px cells. Blit at ``mat_rect(grid).topleft``."""
    r, b = style.WS_MAT_RULER, style.WS_MAT_BAND
    gw, gh = cols * cell, rows * cell
    w, h = gw + r + b, gh + 2 * b
    s = blank(w, h)
    ink, deep, tick, num = kit.role("ink"), kit.role("ink_deep"), kit.role("decal_edge"), kit.role("paper")
    s.fill(deep)
    s.fill(ink, (1, 1, w - 2, h - 2))
    s.fill((0, 0, 0, 0), (r, b, gw, gh))                 # the open middle: the pad shows through
    pygame.draw.rect(s, deep, (r - 1, b - 1, gw + 2, gh + 2), 1)
    notch(s)
    gx0, gy1 = r, b + gh                                  # grid left, grid bottom (the pad's ground)
    for row in range(rows + 1):                           # ruler: a tick a metre, a number every major
        y = gy1 - row * cell
        major = row % style.WS_MAT_MAJOR == 0
        s.fill(tick, (r - (5 if major else 3) - 1, y, 5 if major else 3, 1))
        if major and 0 < row < rows:
            label = kit.text(str(int(round(row * config.CELL_M))), num)
            s.blit(label, (r - 7 - label.get_width() + 1, y - kit.CAP // 2 - kit.CAP_TOP))
    for col in range(cols + 1):                           # a tick a metre along the top and bottom bands
        x = gx0 + col * cell
        s.fill(tick, (x, 1, 1, b - 2))
        s.fill(tick, (x, h - b + 1, 1, b - 2))
    dots, cross = kit.role("decal_mark"), kit.role("ink")
    for row in range(rows + 1):                           # the grid points; a small cross every major
        for col in range(cols + 1):
            x, y = gx0 + col * cell, gy1 - row * cell
            if row % style.WS_MAT_MAJOR == 0 and col % style.WS_MAT_MAJOR == 0:
                s.fill(cross, (x - 1, y, 3, 1))
                s.fill(cross, (x, y - 1, 1, 3))
            elif 0 < row < rows and 0 < col < cols:
                s.fill(dots, (x, y, 1, 1))
    cx = gx0 + gw // 2                                    # the centreline: notched where the halves meet
    hz = kit.role("hazard")
    _wedge(s, cx, b, "down", hz)
    _wedge(s, cx, h - b - 1, "up", hz)
    if mirror:
        for y in range(b + 4, h - b - 4):
            if (y - b) % sum(kit.DASH) < kit.DASH[0]:
                s.fill(ink, (cx, y, 1, 1))
    return upscale(s, k)


def notch(s: pygame.Surface) -> None:
    """Cut the four corner pixels of a logical Surface: the kit's 1 px decal notch."""
    w, h = s.get_size()
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        s.set_at(p, (0, 0, 0, 0))


def _wedge(s: pygame.Surface, x: int, y: int, direction: str, color) -> None:
    """A 5 x 3 notch whose point is at (x, y), pointing up or down."""
    for i in range(3):
        row = y - i if direction == "down" else y + i
        s.fill(color, (x - i, row, 2 * i + 1, 1))


# --------------------------------------------------------------------------
# Balance markers (ink on a paper halo), placed by their centres
# --------------------------------------------------------------------------
MARK_D = 11


@lru_cache(maxsize=8)
def marker(kind: str, k: int) -> pygame.Surface:
    """'com': the quartered circle of a centre of mass; 'cop': a diamond for the centre of pressure.
    MARK_D square with a 1 px paper halo; blit with its centre on the point."""
    d = MARK_D
    s = blank(d, d)
    ink, paper = kit.role("ink"), kit.role("paper")
    m = d // 2
    if kind == "com":
        paint(s, disc_mask(d), paper)
        inner = d - 2
        disc = disc_mask(inner)
        paint(s, ring_mask(inner), ink, 1, 1)
        for x in range(1, d - 1):                         # two opposite quarters inked in
            for y in range(1, d - 1):
                if disc[y - 1, x - 1] and ((x < m) == (y < m)) and x != m and y != m:
                    s.set_at((x, y), ink)
        s.set_at((m, m), ink)
    else:
        outer = [(m + 0.5, -0.5), (d + 0.5, m + 0.5), (m + 0.5, d + 0.5), (-0.5, m + 0.5)]
        paint(s, poly_mask(d, d, outer), paper)
        inner = [(m + 0.5, 0.5), (d - 0.5, m + 0.5), (m + 0.5, d - 0.5), (0.5, m + 0.5)]
        paint(s, poly_mask(d, d, inner), ink)
        core = [(m + 0.5, 2.5), (d - 2.5, m + 0.5), (m + 0.5, d - 2.5), (2.5, m + 0.5)]
        paint(s, poly_mask(d, d, core), paper)
        s.set_at((m, m), ink)
    return upscale(s, k)


def place_marker(dest: pygame.Surface, kind: str, x: int, y: int, k: int) -> None:
    kit.place(dest, marker(kind, k), x - MARK_D // 2, y - MARK_D // 2, k)


def thrust_line(dest: pygame.Surface, x: int, y_push: int, y_com: int | None, length: int, k: int) -> None:
    """The thrust line: a solid arrow up from where it leaves the engines (the push, now), then a
    dashed line on up to the height of the centre of mass (where the push is aimed, predicted)."""
    ink, paper = kit.role("ink"), kit.role("paper")
    tip = y_push - length
    if y_com is not None and y_com < tip - kit.ARROW_LEN:
        for dx in (-1, 1):
            kit.draw_line(dest, x + dx, tip - kit.ARROW_LEN, x + dx, y_com, k, paper, dashed=True)
        kit.draw_line(dest, x, tip - kit.ARROW_LEN, x, y_com, k, ink, dashed=True)
    for dx, dy in HALO:
        kit.draw_arrow(dest, x + dx, y_push + dy, x + dx, tip + dy, k, paper)
    kit.draw_arrow(dest, x, y_push, x, tip, k, ink)


# --------------------------------------------------------------------------
# The held part's footprint
# --------------------------------------------------------------------------
def footprint(dest: pygame.Surface, r: pygame.Rect, ok: bool, k: int, phase: int = 0) -> None:
    """Where the held part would go: a dashed ink outline on paper (predicted) when it fits,
    a border of hazard tape when it cannot."""
    x0, y0, x1, y1 = r.left, r.top, r.right - 1, r.bottom - 1
    if ok:
        paper, ink = kit.role("paper"), kit.role("ink")
        pygame.draw.rect(dest, paper, kit.rect_to_screen(r, k), k)
        for a, b_ in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            kit.draw_line(dest, *a, *b_, k, ink, dashed=True, phase=phase)
        return
    t = 2
    kit.place(dest, kit.hazard_tape(r.w + 2 * t, t, k, phase % kit.TAPE_PERIOD), x0 - t, y0 - t, k)
    kit.place(dest, kit.hazard_tape(r.w + 2 * t, t, k, phase % kit.TAPE_PERIOD), x0 - t, y1 + 1, k)
    kit.place(dest, kit.hazard_tape(t, r.h, k, phase % kit.TAPE_PERIOD), x0 - t, y0, k)
    kit.place(dest, kit.hazard_tape(t, r.h, k, phase % kit.TAPE_PERIOD), x1 + 1, y0, k)


def outline(dest: pygame.Surface, r: pygame.Rect, k: int) -> None:
    """A solid ink outline on a paper halo: the part a right click would remove."""
    pygame.draw.rect(dest, kit.role("paper"), kit.rect_to_screen(r.inflate(2, 2), k), k)
    pygame.draw.rect(dest, kit.role("ink"), kit.rect_to_screen(r, k), k)


# --------------------------------------------------------------------------
# Text and call-outs on small paper plates (for anything drawn straight on the world)
# --------------------------------------------------------------------------
def plate_text(dest: pygame.Surface, x: int, y: int, s: str, k: int, align: str = "left") -> pygame.Rect:
    """Navy pixel-face text with its capitals' top at y, on a small paper plate (one ink, no outline),
    so it reads over the sky, the hull, the ground and the mat's lines alike. Returns the text's rect."""
    return callouts.draw_plate_text(dest, x, y, s, k, align)


def plate_lines(dest: pygame.Surface, xs: list[int], y: int, lines: list[str], k: int, pitch: int) -> pygame.Rect:
    """Several lines (each at its own x) on one paper plate; returns the plate's rect."""
    return callouts.draw_plate_lines(dest, min(xs), y, lines, k, pitch, xs=xs)


def callout(dest: pygame.Surface, x: int, y: int, n, key: str | None, label: str, k: int,
            target: tuple[int, int] | None = None) -> pygame.Rect:
    """The kit's call-out on a paper plate, its circled number's top-left at (x, y), with a leader
    (ink cased in paper) to ``target``. Returns the plate's rect."""
    oy = (max(kit.CIRCLE_D, kit.KEY_H) - kit.CIRCLE_D) // 2
    return callouts.draw_plate_callout(dest, x - callouts.PLATE_PAD, y - callouts.PLATE_PAD - oy, n, key, label, k,
                                       target)


def leader(dest: pygame.Surface, cx: float, cy: float, target: tuple[int, int], k: int) -> None:
    """An ink leader cased in paper, with an arrowhead, from the edge of a circled number centred
    at (cx, cy) to target."""
    start = callouts.leader_start(cx, cy, target)
    if start is not None:
        callouts.draw_cased_arrow(dest, start[0], start[1], int(target[0]), int(target[1]), k)


@lru_cache(maxsize=16)
def circled(n, k: int) -> pygame.Surface:
    """A circled number in ink on a paper disc (reads anywhere)."""
    d = kit.CIRCLE_D
    s = blank(d + 2, d + 2)
    paint(s, disc_mask(d + 2), kit.role("paper"))
    s.blit(kit.circled(n, 1, kit.role("ink")), (1, 1))
    return upscale(s, k)


# --------------------------------------------------------------------------
# Small icons
# --------------------------------------------------------------------------
@lru_cache(maxsize=8)
def die(k: int, color: tuple[int, int, int] | None = None) -> pygame.Surface:
    """A 9 x 9 die showing three: the 'roll a new name' icon."""
    s = blank(9, 9)
    col = kit.role("ink") if color is None else color
    pygame.draw.rect(s, col, (0, 0, 9, 9), 1)
    for i in (0, 8):
        s.set_at((i, i), (0, 0, 0, 0))
        s.set_at((i, 8 - i), (0, 0, 0, 0))
    for p in (2, 4, 6):
        s.fill(col, (p, p, 1, 1))
    return upscale(s, k)


def pixel_icon(icon: pygame.Surface | None, px: int, k: int) -> pygame.Surface:
    """A part icon on the kit's grid: fitted into px logical pixels with nearest-neighbour,
    every pixel solid or clear (alpha thresholded at style.WS_ICON_ALPHA), then scaled by K."""
    if icon is None:
        s = blank(px, px)
        pygame.draw.rect(s, kit.role("ink_soft"), s.get_rect().inflate(-px // 3, -px // 3), 1)
        return upscale(s, k)
    w, h = icon.get_size()
    if w > px or h > px:
        f = px / max(w, h)
        icon = pygame.transform.scale(icon, (max(1, int(w * f)), max(1, int(h * f))))
    solid = pygame.Surface(icon.get_size(), pygame.SRCALPHA)
    solid.blit(icon, (0, 0))
    icon = solid
    a = pygame.surfarray.pixels_alpha(icon)
    a[a < style.WS_ICON_ALPHA] = 0
    a[a >= style.WS_ICON_ALPHA] = 255
    del a
    return upscale(icon, k)


def clear_caches() -> None:
    for fn in (mat, marker, circled, die):
        fn.cache_clear()
