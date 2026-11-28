"""The lantern: a jar hanging in a sprue frame as part No. 1, with the Be Fast candle in it.

This is the HUD half of the "carry the light" hook, and the only
hook-specific drawing in ``game/ui``. It draws the FRAME, the GLASS and the
WAX only. The flame itself belongs to the flight scene, which draws it with
GPU particles (``space="screen"``) inside ``Hud.lantern_rect`` so it can glow
through the bloom pass; the UI layer is composited on top, so the glass's
highlights sit in front of the flame, and the wax in front of its foot. The
inside of the jar is left clear for the flame to show through.

Pixel art on the kit's grid (``game/ui/kit.py``): everything is laid out in
logical pixels and scaled by K.

The candle (``HudState.candle``, ``wick_height``): the wax runs from the wick,
``wick_height`` of the flame rectangle down from its top, to the jar's floor.
``game/content/lantern.py`` starts the flame at exactly that height, so the
flame sits on the wick.

Switching it off: ``HudState.show_lantern`` (defaults to
``config.HOOK_LANTERN``). Swapping the hook: replace ``bake_jar`` (and
``draw_candle``) with another part on the sprue and keep ``layout`` returning
the inner rectangle; nothing else in the HUD knows what the part looks like.
"""
from __future__ import annotations

from functools import lru_cache

import pygame

from game.ui import kit, style
from game.ui.draw import blank, upscale

# The jar inside its frame, in logical pixels from the frame's top-left (frame HUD_JAR = 46 x 68).
_BODY = pygame.Rect(7, 21, 32, 42)       # the glass: 1 px ink outline; its sides meet the sprue's gates
_LID = pygame.Rect(14, 17, 18, 4)        # the lid (clear of the number tab in the frame's top-right corner)
_WAX_W = 8                               # the candle's width


def layout(height: int, edge: int = style.HUD_EDGE) -> tuple[pygame.Rect, pygame.Rect, pygame.Rect]:
    """Where the lantern sits on a logical canvas ``height`` tall: (sprue frame,
    glass body, inner rectangle for the flame), logical pixels. Bottom left,
    standing in the bottom strip."""
    fw, fh = style.HUD_JAR
    frame = pygame.Rect(edge, height - 2 - fh, fw, fh)
    body = _BODY.move(frame.x, frame.y)
    return frame, body, body.inflate(-2, -2)


@lru_cache(maxsize=8)
def bake_jar(k: int) -> pygame.Surface:
    """The sprue frame (part No. 1, gates left and right) with the jar hanging
    in it, K-scaled. The glass is clear. Blit at the frame's logical position."""
    fw, fh = style.HUD_JAR
    s = blank(fw, fh)
    ink, deep, paper = kit.role("ink"), kit.role("ink_deep"), kit.role("paper")
    b, lid = _BODY, _LID
    # the glass: an outline with its corners cut, a thick floor
    pygame.draw.rect(s, ink, b, 1)
    for x, y in ((b.x, b.y), (b.right - 1, b.y), (b.x, b.bottom - 1), (b.right - 1, b.bottom - 1)):
        s.set_at((x, y), (0, 0, 0, 0))
    s.set_at((b.x + 1, b.y + 1), ink)
    s.set_at((b.right - 2, b.y + 1), ink)
    s.set_at((b.x + 1, b.bottom - 2), ink)
    s.set_at((b.right - 2, b.bottom - 2), ink)
    s.fill(kit.role("ink_soft"), (b.x + 2, b.bottom - 2, b.w - 4, 1))
    # highlights on the glass: a long one at the left, a short one at the right
    s.fill(paper, (b.x + 2, b.y + 4, 1, 9))
    s.fill(paper, (b.right - 3, b.bottom - 12, 1, 4))
    # the lid: deep ink with a paper rim, and a bail ring on top
    s.fill(deep, lid)
    s.fill(paper, (lid.x + 1, lid.y, lid.w - 2, 1))
    s.fill(deep, (lid.x + 2, b.y, lid.w - 4, 1))
    mid = lid.centerx
    for x, y in ((mid - 3, lid.y - 1), (mid - 2, lid.y - 2), (mid - 1, lid.y - 3), (mid, lid.y - 3),
                 (mid + 1, lid.y - 3), (mid + 2, lid.y - 2), (mid + 3, lid.y - 1)):
        s.set_at((x, y), ink)
    frame = kit.sprue(fw, fh, 1, style.HUD_PARTS["lantern"], "lr")
    s.blit(frame, (0, 0))
    return upscale(s, k)


def draw_candle(surface: pygame.Surface, k: int, flame: pygame.Rect, body: pygame.Rect,
                wick_height: float | None) -> None:
    """The wax from the wick down to the jar's floor, and the wick. ``flame``
    and ``body`` are the logical rects from ``layout``; nothing is drawn when
    ``wick_height`` is None (the plain flame)."""
    if wick_height is None:
        return
    top = flame.y + int(flame.h * max(0.0, min(1.0, float(wick_height))))
    floor = body.bottom - 2                      # the glass floor's row
    if floor - top < 1:
        top = floor - 1
    x = flame.centerx - _WAX_W // 2
    h = floor - top
    ink, paper = kit.role("ink"), kit.role("paper")
    sx, sy = x * k, top * k
    surface.fill(ink, (sx, sy, k, h * k))                           # sides
    surface.fill(ink, (sx + (_WAX_W - 1) * k, sy, k, h * k))
    surface.fill(paper, (sx + k, sy, (_WAX_W - 2) * k, h * k))      # wax
    surface.fill(kit.role("paper_rule"), (sx + (_WAX_W - 2) * k, sy + k, k, (h - 1) * k))
    if h > 4:                                                       # a drip down the front
        surface.fill(kit.role("paper_rule"), (sx + 2 * k, sy + k, k, 2 * k))
    wick = flame.centerx
    surface.fill(kit.role("ink_deep"), (wick * k, (top - 2) * k, k, 2 * k))
