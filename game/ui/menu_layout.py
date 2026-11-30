"""The menu lid's side panel, measured: where the title, the tagline and each kit go (game/ui/menu.py draws it).

    plan = menu_layout.plan(view, side)     # PanelPlan: the packing used, title and tagline rows, item rects
    menu_layout.floor(side)                 # the lowest row an item may reach (above the hazard tape)
    menu_layout.card_height(item, w, name_height, fit), menu_layout.small_print(item, w, fit)
    menu_layout.print_cut(item, fit)        # some of the card's small print is not on it
    menu_layout.balanced_wrap(text, max_width)

The panel is laid out as designed when the kits fit. When they do not (three
kits on the lid at 1024x576, or a story picker full of records), it is packed
tighter one step at a time (``FITS``) until they do: the tagline goes, the
title drops a size, then the cards go compact (the keycap beside the kit's
name, the note only if it fits there), then each card keeps its first line of
small print, and as a last resort (four stories on the picker at 1024x576)
the cards show their keys, notes and names only. The first packing that fits
is used, so a roomy window looks exactly as designed. A card whose small
print is cut (``print_cut``) has all of it printed on the box's sticker while
it is the chosen kit (game/ui/menu.py), so nothing is lost.

Pure measurement in logical pixels: nothing is drawn here. ``view`` is a
``game.ui.menu.MenuView`` (its title, tagline and items are read). The
numbers below are the side panel's tuning table.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pygame

from game.ui import fonts, kit, stencil

# --------------------------------------------------------------------------
# Tuning (logical pixels)
# --------------------------------------------------------------------------
PANEL_PAD = 6                 # side panel: text inset from its edges
TITLE_TOP = kit.LID_SCALE_TOP     # hazard tape to the title (level with the scale printed on the lid)
TITLE_GAP = 4                 # between title lines
TAGLINE_GAP = 6               # title to the tagline
ITEMS_GAP = 10                # tagline to the first kit card
CARD_PAD = 4                  # kit card: inset of its contents
CARD_GAP = 5                  # between kit cards
LINE_GAP = 3                  # between rows inside a card
ROW_GAP = 7                   # before a plain row (Quit, Back)
FLOOR_GAP = 3                 # the last item: clear of the ink line over the hazard tape at the panel's foot
NOTE_GAP = 6                  # compact card: the kit's name to its note
TIGHT_GAP = 3                 # between items in the last resorts below (CARD_GAP otherwise)
NAMES_ONLY = -1               # small print lines per card: none (the chosen kit's goes on the box instead)
# Packing the side panel when the kits do not fit, tried in order until they do: (tagline shown, the
# title's largest stencil height, compact cards, small print lines per card (0 for all, NAMES_ONLY for
# none), gap between items)
FITS = (
    (True, kit.LARGE, False, 0, CARD_GAP),      # as designed
    (False, kit.LARGE, False, 0, CARD_GAP),     # no tagline
    (True, kit.MEDIUM, False, 0, CARD_GAP),     # the title a size smaller
    (False, kit.MEDIUM, False, 0, CARD_GAP),    # both
    (True, kit.LARGE, True, 0, CARD_GAP),       # compact cards: keycap and name share a row
    (False, kit.LARGE, True, 0, CARD_GAP),
    (False, kit.MEDIUM, True, 0, CARD_GAP),
    (False, kit.MEDIUM, True, 2, CARD_GAP),     # a picker of four full of records: two lines a card
    (False, kit.MEDIUM, True, 1, TIGHT_GAP),    # last resorts: each card's first line of small print only
    (False, kit.MEDIUM, False, 1, TIGHT_GAP),   # ... with the names on their own rows (too long for compact)
    (False, kit.MEDIUM, True, NAMES_ONLY, TIGHT_GAP),    # more kits than that (four stories at 1024x576):
    (False, kit.MEDIUM, False, NAMES_ONLY, TIGHT_GAP),   # names only, the chosen kit's print on the box
)


@dataclass(frozen=True)
class Fit:
    """How tightly the side panel is packed (one row of ``FITS``)."""

    tagline: bool = True
    title_max: int = kit.LARGE
    compact: bool = False
    rows: int = 0
    gap: int = CARD_GAP


@dataclass
class PanelPlan:
    """Where everything on the side panel goes, measured before anything is drawn (logical pixels)."""

    fit: Fit
    title: list[tuple[str, int, int]]      # (word, stencil height, y)
    tagline: list[tuple[str, int]]         # (line, y)
    rects: list[pygame.Rect]               # one per item
    name_height: int                       # the kits' names: one stencil height for the page
    notes: bool                            # compact cards: the notes fit beside the names
    bottom: int                            # below the last item (where the contents list may start)
    names_fit: bool = True                 # every kit's name fits its card (at the SMALL height at least)


def balanced_wrap(text: str, max_width: int) -> list[str]:
    """Word wrap to at most ``max_width`` logical pixels with the lines as even as they can be
    (no lone word on the last line): the narrowest width that needs no more lines than the greedy wrap."""
    face = fonts.pixel_face(1)
    lines = face.wrap(text, max_width)
    if len(lines) < 2:
        return lines
    lo, hi = 1, max_width
    while lo < hi:
        mid = (lo + hi) // 2
        if len(face.wrap(text, mid)) <= len(lines):
            hi = mid
        else:
            lo = mid + 1
    return face.wrap(text, lo)


def floor(side: pygame.Rect) -> int:
    """The lowest logical row an item may reach: above the hazard tape at the side panel's foot."""
    return side.bottom - kit.LID_TAPE - 1 - FLOOR_GAP


def key_width(key: str) -> int:
    """A keycap's width, logical pixels."""
    return kit.keycap(key).get_width()


def small_print(item: Any, w: int, fit: Fit) -> list[str]:
    """A card's small print wrapped to a card ``w`` wide: its first ``fit.rows`` lines, if set, else all
    (none with NAMES_ONLY)."""
    if fit.rows < 0:
        return []
    kept = item.lines[:fit.rows] if fit.rows else item.lines
    return [ln for line in kept for ln in balanced_wrap(line, w - 2 * CARD_PAD - 2)]


def print_cut(item: Any, fit: Fit) -> bool:
    """Does this packing leave some of a kit card's small print off the card?"""
    return not item.small and bool(item.lines) and fit.rows != 0 and len(item.lines) > max(fit.rows, 0)


def card_height(item: Any, w: int, name_height: int, fit: Fit) -> int:
    """A kit card's height: its keycap row and name (one row when compact) and its small print."""
    rows = len(small_print(item, w, fit))
    head = max(kit.KEY_H, name_height) if fit.compact else kit.KEY_H + LINE_GAP + name_height
    return 2 + 2 * CARD_PAD + head + rows * (LINE_GAP + kit.CAP)


def plan(view: Any, side: pygame.Rect) -> PanelPlan:
    """The side panel's layout for this view: the first packing in ``FITS`` whose items all fit
    (or the last one, if none does)."""
    out = None
    for row in FITS:
        out = plan_with(view, side, Fit(*row))
        if out.names_fit and (not out.rects or out.rects[-1].bottom <= floor(side)):
            return out
    return out


def plan_with(view: Any, side: pygame.Rect, fit: Fit) -> PanelPlan:
    """The side panel's layout for this view with one packing, whether it fits or not."""
    x = side.x + PANEL_PAD
    inner = side.w - 2 * PANEL_PAD
    y = side.y + kit.LID_TAPE + TITLE_TOP
    title = []
    for word in view.title.split():
        big = fit.title_max >= kit.LARGE and stencil.width(word, kit.LARGE) <= inner
        height = kit.LARGE if big else kit.MEDIUM
        title.append((word, height, y))
        y += height + TITLE_GAP
    y += TAGLINE_GAP - TITLE_GAP
    tagline = []
    if view.tagline and fit.tagline:
        for line in balanced_wrap(view.tagline, inner):
            tagline.append((line, y))
            y += kit.CAP + LINE_GAP
    y += ITEMS_GAP - LINE_GAP
    cards = [it for it in view.items if not it.small]
    room = inner - 2 * CARD_PAD - 2
    if fit.compact:                     # each name beside its keycap
        rooms = [room - key_width(it.key) - kit.CALLOUT_GAP for it in cards]
    else:
        rooms = [room] * len(cards)
    height = kit.MEDIUM if all(stencil.width(it.title, kit.MEDIUM) <= r for it, r in zip(cards, rooms)) else kit.SMALL
    names_fit = all(stencil.width(it.title, height) <= r for it, r in zip(cards, rooms))
    notes = not fit.compact or all(
        not it.note or stencil.width(it.title, height) + NOTE_GAP + kit.text_width(it.note) - 1 <= r
        for it, r in zip(cards, rooms))
    rects = []
    for item in view.items:
        if item.small:
            y += ROW_GAP - CARD_GAP
            h = kit.KEY_H
        else:
            h = card_height(item, inner, height, fit)
        rects.append(pygame.Rect(x, y, inner, h))
        y += h + fit.gap
    return PanelPlan(fit, title, tagline, rects, height, notes, y, names_fit)
