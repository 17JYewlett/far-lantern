"""Pieces both cards draw with: the flight card (game/ui/report.py) and the story card
(game/ui/story_card.py). A page of the kit's instruction sheet on the pixel grid: the decal seal,
the box-art label, keys in boxes, word wrap with an ellipsis, the bake (``Baked``) and its one
motion (``draw_baked``: the page rises, then one decal slides on). Logical pixels; times in style.CARD_*.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from game.ui import fonts, kit, stencil, style
from game.ui.draw import blank, upscale

CLOCK_BLANK = "--:--"


def ink(name: str) -> tuple[int, int, int]:
    return kit.role(name)


@lru_cache(maxsize=64)
def seal(text: str, kind: str = "info", k: int = 1, height: int = stencil.MEDIUM) -> pygame.Surface:
    """A decal seal: a double-edged decal with notched corners and the text in
    stencil. Colours from style.SEAL_KINDS."""
    fill_role, ink_role = style.SEAL_KINDS.get(kind, style.SEAL_KINDS["info"])
    fill, col = ink(fill_role), ink(ink_role)
    edge = 2 + style.SEAL_PAD                     # outer edge, gap, inner edge, padding
    word = stencil.render(text.upper(), height, col)
    w, h = word.get_width() + 2 * (edge + 1), height + 2 * (edge + 1)
    s = blank(w, h)
    s.fill(fill)
    pygame.draw.rect(s, col, s.get_rect(), 1)
    pygame.draw.rect(s, col, s.get_rect().inflate(-4, -4), 1)
    kit._notch(s)
    s.blit(word, (edge + 1, edge + 1))
    return upscale(s, k)


KEY = (255, 0, 255)            # the transparent colour of baked card surfaces (never a theme colour)


def keyed(surf: pygame.Surface) -> pygame.Surface:
    """An on-or-off alpha Surface as an opaque one with a colour key: the same pixels, blitted
    about three times faster (copied pixels land fully opaque on the UI layer)."""
    out = pygame.Surface(surf.get_size())
    out.fill(KEY)
    out.blit(surf, (0, 0))
    out.set_colorkey(KEY, pygame.RLEACCEL)
    return out


def ease_out(t: float) -> float:
    """Exponential ease-out, 0 at 0 and exactly 1 from 1 on."""
    if t >= 1.0:
        return 1.0
    if t <= 0.0:
        return 0.0
    return (1.0 - 2.0 ** (-10.0 * t)) / (1.0 - 2.0 ** -10.0)


def wrap(text: str, width: int, max_lines: int) -> list[str]:
    """Word-wrap pixel-face text to a logical width; past max_lines the last line ends in '...'."""
    if not text:
        return []
    face = fonts.pixel_face(1)
    lines = face.wrap(text, width)
    if len(lines) > max_lines > 0:
        lines = lines[:max_lines]
        last = lines[-1].rstrip(" .,;:")
        while " " in last and face.width(last + "...") > width:
            last = last.rsplit(" ", 1)[0].rstrip(" .,;:")
        lines[-1] = last + "..."
    return lines


def clock_text(seconds) -> str:
    """'00:41' for a time in seconds (whole seconds, as the content layer's fmt_clock); '--:--' for None."""
    if not isinstance(seconds, (int, float)) or not math.isfinite(seconds):
        return CLOCK_BLANK
    s = int(max(0.0, float(seconds)))
    return f"{s // 60:02d}:{s % 60:02d}" if s < 3600 else f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def keys_width(hints: list[tuple[str, str]]) -> int:
    w = 0
    for key, label in hints:
        w += kit.keycap(key).get_width() + 4 + kit.text_width(label) + 12
    return max(0, w - 12)


def draw_keys(pen: kit.Pen, x: int, y: int, hints: list[tuple[str, str]]) -> int:
    """Keys in boxes with their labels, in a row; returns the x after the last label."""
    for key, label in hints:
        r = pen.keycap(x, y, key)
        pen.text(r.right + 4, y + (kit.KEY_H - kit.CAP) // 2, label, ink("ink"))
        x = r.right + 4 + kit.text_width(label) + 12
    return x - 12


def label_width(name: str, max_w: int, heights=(stencil.MEDIUM, stencil.SMALL)) -> int:
    """Logical width ``label_box`` will give a name within ``max_w``."""
    name = name.upper()
    for height in heights:
        if stencil.width(name, height) + 2 * style.CARD_LABEL_PAD + 2 <= max_w:
            break
    return stencil.width(name, height) + 2 * style.CARD_LABEL_PAD + 2


def label_box(pen: kit.Pen, x: int, y: int, name: str, max_w: int,
              heights=(stencil.MEDIUM, stencil.SMALL)) -> pygame.Rect:
    """The box-art label: the name in paper stencil on an ink band (the largest height that fits)."""
    name = name.upper()
    for height in heights:
        if stencil.width(name, height) + 2 * style.CARD_LABEL_PAD + 2 <= max_w:
            break
    tw = stencil.width(name, height)
    w, h = tw + 2 * style.CARD_LABEL_PAD + 2, height + 2 * style.CARD_LABEL_PAD - 2
    r = pen.decal(x, y, w, h, fill=ink("ink"), edge=ink("ink_deep"))
    pen.stencil(x + 1 + style.CARD_LABEL_PAD, y + style.CARD_LABEL_PAD - 1, name, height, ink("paper"))
    return r


@dataclass
class Baked:
    """A card ready to draw: K-scaled page surfaces and the decal that slides on."""

    before: pygame.Surface        # the page as it rises (the old best still printed, when there is a new one)
    final: pygame.Surface         # the page once the decal has landed, the decal in place
    piece: pygame.Surface | None  # the decal that slides on
    piece_xy: tuple[int, int]     # its resting place, logical, relative to the page
    page_xy: tuple[int, int]      # the page's resting place, logical
    k: int


def draw_baked(surface: pygame.Surface, b: Baked, t: float) -> None:
    """The one motion: the page rises, then the decal slides on. Shared by both cards."""
    k = b.k
    x, y = b.page_xy
    lh = surface.get_height() // k
    rise = int(round((1.0 - ease_out(t / style.CARD_RISE)) * (lh - y)))
    st = (t - style.CARD_SEAL_AT) / style.CARD_SEAL_TIME
    if st >= 1.0 or b.piece is None:                # (the decal starts after the page has risen)
        surface.blit(b.final, (x * k, (y + rise) * k))
        return
    surface.blit(b.before, (x * k, (y + rise) * k))
    if st > 0.0:
        e = 1.0 - ease_out(st)
        dx, dy = style.CARD_SEAL_TRAVEL
        px, py = b.piece_xy
        surface.blit(b.piece, ((x + px + int(round(dx * e))) * k, (y + rise + py + int(round(dy * e))) * k))


def page_size(size: tuple[int, int], k: int, width: int) -> tuple[int, int, int]:
    """(page width, the canvas's logical width and height) for a window."""
    lw, lh = kit.logical_size(size, k)
    return min(width, lw - 2 * style.CARD_MARGIN), lw, lh


def finish(layer: pygame.Surface, w: int, h: int) -> pygame.Surface:
    """The paper sheet (registration marks) with a content layer printed on it, logical size."""
    page = kit.sheet(w, h, 1).copy()
    pygame.draw.rect(page, ink("ink_deep"), page.get_rect(), 1)     # the cut edge, so a pale sky cannot swallow it
    kit._notch(page)
    page.blit(layer, (0, 0), (0, 0, w, h))
    return page
