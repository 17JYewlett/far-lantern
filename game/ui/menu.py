"""The title screen and the story picker, drawn as the lid of a model-kit box.

    ui = MenuUI(size)
    ui.draw(surface, view)          # MenuView: plain data the menu scene fills in
    ui.item_at(pos)                 # index of the item under a screen position, or None
    ui.window_screen                # the lid's window (the box art) in screen pixels

Everything is Sprue and Decals pieces from ``game/ui/kit.py`` on one pixel
grid. The lid (``kit.lid``) covers the screen except its window, where the
renderer shows the box art: the rocket on its pad. The lid's side panel holds
the title and the kits, one card per choice (a keycap with its number key, the
kit's name in stencil, a line or two of small print; the scale is printed
level with the title). The window carries what is printed on a real box: a
sticker of small print, a call-out naming the model (its circled number is the
kit's number) and, on the story picker, the story's clock decal and a
one-line caption.

``MenuView.slide`` (0..1) slides the whole lid off to the left, in whole
logical pixels: the box is opened and the world underneath is the game.

Where the side panel's pieces go is measured in ``game/ui/menu_layout.py``,
which also packs the panel tighter, a step at a time, when the kits do not fit
as designed (three kits on the lid at 1024x576, a picker full of records, or
four stories): the kits always stay above the hazard tape. When the packing
leaves some of the chosen kit's small print off its card (``MenuUI.sticker``),
all of it is printed on a sticker under the window's clock decal instead, so
a record is never lost (with no clock, on the sticker's usual place).

The UI never imports the sim or the content layer: words arrive in the view.
The numbers below are this module's tuning table (logical pixels): the
window's; the side panel's are in menu_layout.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from game.ui import kit
from game.ui import menu_layout as layout
from game.ui.menu_layout import (CARD_PAD, LINE_GAP, PANEL_PAD, Fit, PanelPlan,  # noqa: F401 (Fit: callers' type)
                                 balanced_wrap)

# --------------------------------------------------------------------------
# Tuning (logical pixels). The side panel's own numbers, and how it is packed
# when the kits do not fit, are in game/ui/menu_layout.py.
# --------------------------------------------------------------------------
CONTENTS_GAP = 6              # the contents list: clear of the items above and the tape below
WINDOW_PAD = 6                # window decorations: inset from the window's edge
STICKER_PAD = 4               # small-print sticker: inset of its text
CAPTION_PAD = 4               # caption strip: inset of its text
CALLOUT_SHARE = (0.62, 0.30)  # where the call-out's circle sits, as shares of the window (x, y)


@dataclass(frozen=True)
class MenuItem:
    """One choice: a kit card, or a plain row (``small``) such as Quit or Back."""

    id: str                         # what the scene does with it: "free", "story", "quit", "story:<id>", "back"
    key: str                        # the key in the box: "1", "2", "Esc"
    title: str                      # the kit's name (stencil on a card, pixel face on a plain row)
    lines: tuple[str, ...] = ()     # small print under the name
    note: str = ""                  # right of the keycap: "Kit No. 1", "About 5 min"
    small: bool = False


@dataclass
class MenuView:
    """What the lid shows this frame."""

    title: str = ""                                  # one stencil line per word
    tagline: str = ""
    items: list[MenuItem] = field(default_factory=list)
    selected: int = 0
    scale: str = "1:72"                              # printed on the lid, top right of the panel (digits and ':')
    contents: tuple[str, ...] = ()                   # the box's contents, at the foot of the side panel (if room)
    sticker: tuple[str, ...] = ()                    # small print, bottom-left of the window
    clock: tuple[str, str] | None = None             # (label, value): a clock decal, top-left of the window
    caption: str = ""                                # one line on a paper strip along the window's bottom
    callout: tuple[str | None, str] | None = None    # (key or None, label): a call-out pointing at the model
    callout_number: str | None = None                # ... its circled number; None: the chosen kit's own number
    callout_target: tuple[int, int] | None = None    # screen pixels: what the call-out points at
    callout_on_sky: bool = True                      # True: sky ink (a dark sky); False: navy ink (a pale sky)
    slide: float = 0.0                               # 0: the lid is on; 1: slid off to the left


def _role(name: str) -> tuple[int, int, int]:
    return kit.role(name)


class MenuUI:
    """Lays out and draws the lid. Remembers the item rects of the last draw for the mouse."""

    def __init__(self, size: tuple[int, int]) -> None:
        self.size = (int(size[0]), int(size[1]))
        self.k = kit.k_for(self.size)
        self.w, self.h = kit.logical_size(self.size, self.k)
        self.layout = kit.lid_layout(self.w, self.h)
        self._rects: list[pygame.Rect] = []          # logical, lid at rest
        self._offset = 0                             # logical px the lid has slid left in the last draw
        self._baked: pygame.Surface | None = None    # the lid with everything on it, as last drawn
        self._baked_key: tuple | None = None
        self._areas: list[pygame.Rect] = []          # screen rects of the baked lid that are not empty

    # ---------------------------------------------------------------- geometry
    @property
    def window(self) -> pygame.Rect:
        """The lid's window (where the box art shows), logical pixels."""
        return pygame.Rect(self.layout["window"])

    @property
    def window_screen(self) -> pygame.Rect:
        """The lid's window in screen pixels."""
        return kit.rect_to_screen(self.layout["window"], self.k)

    @property
    def side(self) -> pygame.Rect:
        return pygame.Rect(self.layout["side"])

    def item_rects(self) -> list[pygame.Rect]:
        """Logical rects of the items as last drawn (lid at rest)."""
        return [pygame.Rect(r) for r in self._rects]

    def item_at(self, pos: tuple[int, int]) -> int | None:
        """The item under a screen position (a mouse event's pos), or None."""
        x = kit.to_logical(pos[0], self.k) + self._offset
        y = kit.to_logical(pos[1], self.k)
        for i, r in enumerate(self._rects):
            if r.collidepoint(x, y):
                return i
        return None

    def callout_origin(self) -> tuple[int, int]:
        """Logical top-left of the call-out's circle."""
        win = self.window
        return (win.x + int(win.w * CALLOUT_SHARE[0]), win.y + int(win.h * CALLOUT_SHARE[1]))

    # -------------------------------------------------------------------- draw
    def draw(self, surface: pygame.Surface, view: MenuView) -> None:
        """The whole lid, slid ``view.slide`` of the way off to the left.

        The lid and everything printed on it are baked into one Surface when
        the view changes (a new selection, a page, a note); a frame is one blit.
        """
        off = max(0, min(self.w + 1, int(round(view.slide * (self.w + 1)))))
        self._offset = off
        if off > self.w:
            return
        key = (view.title, view.tagline, tuple(view.items), view.selected, view.scale, view.contents, view.sticker,
               view.clock, view.caption, view.callout, view.callout_number, view.callout_target, view.callout_on_sky)
        if key != self._baked_key:
            if self._baked is None:
                self._baked = pygame.Surface(self.size, pygame.SRCALPHA)
            self._baked.fill((0, 0, 0, 0))
            pen = kit.Pen(self._baked, self.k)
            pen.blit(kit.lid(self.w, self.h, self.k, view.scale), 0, 0)
            plan = self.plan(view)
            win = self.window                           # the lid's bands round the window, then the print on it
            bands = [pygame.Rect(0, 0, win.x, self.h), pygame.Rect(win.x, 0, self.w - win.x, win.y),
                     pygame.Rect(win.x, win.bottom, self.w - win.x, self.h - win.bottom),
                     pygame.Rect(win.right, win.y, self.w - win.right, win.h)]
            self._areas = [kit.rect_to_screen(r.clip(pygame.Rect(0, 0, self.w, self.h)), self.k)
                           for r in bands + self._window(pen, view, self.sticker(view, plan))]
            self._panel(pen, view, plan)
            self._baked_key = key
        for area in self._areas:                        # the window's empty middle is never blitted
            surface.blit(self._baked, (area.x - off * self.k, area.y), area)

    def _floor(self) -> int:
        """The lowest logical row an item may reach: above the hazard tape at the panel's foot."""
        return layout.floor(self.side)

    def plan(self, view: MenuView) -> PanelPlan:
        """The side panel's layout for this view: the first packing in ``layout.FITS`` whose items all fit."""
        return layout.plan(view, self.side)

    @staticmethod
    def sticker(view: MenuView, plan: PanelPlan) -> tuple[str, ...]:
        """The small print on the window's sticker: the view's own, or else, when the panel was packed so
        tight that the chosen kit's card lost some of its small print, all of that kit's small print."""
        if view.sticker or not view.items:
            return view.sticker
        item = view.items[max(0, min(view.selected, len(view.items) - 1))]
        return tuple(item.lines) if layout.print_cut(item, plan.fit) else ()

    def _panel(self, pen: kit.Pen, view: MenuView, plan: PanelPlan | None = None) -> None:
        plan = plan or self.plan(view)
        ink, soft = _role("ink"), _role("ink_soft")
        x = self.side.x + PANEL_PAD
        for word, height, y in plan.title:
            pen.stencil(x, y, word, height, ink)
        for line, y in plan.tagline:
            pen.text(x, y, line, soft)
        for i, (item, r) in enumerate(zip(view.items, plan.rects)):
            chosen = i == view.selected
            if item.small:
                self._row(pen, r.x, r.y, r.w, item, chosen)
            else:
                self._card(pen, r.x, r.y, r.w, item, chosen, plan.name_height, plan.fit, plan.notes)
        self._rects = [pygame.Rect(r) for r in plan.rects]
        if view.contents:
            self._contents(pen, x, plan.bottom, self.side.w - 2 * PANEL_PAD, view.contents)

    @staticmethod
    def _contents(pen: kit.Pen, x: int, top: int, w: int, lines: tuple[str, ...]) -> None:
        """The box's contents list, at the foot of the side panel, if there is room for all of it."""
        wrapped = [ln for line in lines for ln in balanced_wrap(line, w)]
        h = len(wrapped) * kit.CAP + (len(wrapped) - 1) * LINE_GAP
        side_bottom = kit.lid_layout(pen.w, pen.h)["side"].bottom - kit.LID_TAPE - 1 - CONTENTS_GAP
        y = side_bottom - h
        if y < top + CONTENTS_GAP:
            return
        pen.line(x, y - CONTENTS_GAP, x + w - 1, y - CONTENTS_GAP, _role("paper_rule"))
        for i, line in enumerate(wrapped):
            pen.text(x, y, line, _role("ink") if i == 0 else _role("ink_soft"))
            y += kit.CAP + LINE_GAP

    @staticmethod
    def _keycap(pen: kit.Pen, x: int, y: int, key: str, chosen: bool) -> pygame.Rect:
        """The item's key; the chosen one is inked in (pressed, about to act)."""
        if chosen:
            return pen.blit(kit.keycap(key, pen.k, _role("paper"), _role("ink")), x, y)
        return pen.keycap(x, y, key, _role("ink"))

    def _card(self, pen: kit.Pen, x: int, y: int, w: int, item: MenuItem, chosen: bool,
              height: int = kit.MEDIUM, fit: Fit = Fit(), notes: bool = True) -> pygame.Rect:
        """A kit card: keycap and note, the name in stencil (``height``), small print. Compact: the
        keycap and the name share a row, with the note at its right end if ``notes``."""
        lines = layout.small_print(item, w, fit)
        h = layout.card_height(item, w, height, fit)
        fill = _role("decal") if chosen else _role("paper")
        edge = _role("ink") if chosen else _role("paper_rule")
        pen.decal(x, y, w, h, fill, edge)
        cx, cy = x + 1 + CARD_PAD, y + 1 + CARD_PAD
        if fit.compact:
            head = max(kit.KEY_H, height)
            cap = self._keycap(pen, cx, cy + (head - kit.KEY_H) // 2, item.key, chosen)
            pen.stencil(cap.right + kit.CALLOUT_GAP, cy + (head - height) // 2, item.title, height, _role("ink"))
            if item.note and notes:
                pen.text(x + w - 1 - CARD_PAD, cy + (head - kit.CAP) // 2, item.note, _role("decal_mark"),
                         align="right")
            ly = cy + head + LINE_GAP
        else:
            self._keycap(pen, cx, cy, item.key, chosen)
            if item.note:
                pen.text(x + w - 1 - CARD_PAD, cy + (kit.KEY_H - kit.CAP) // 2, item.note, _role("decal_mark"),
                         align="right")
            ty = cy + kit.KEY_H + LINE_GAP
            pen.stencil(cx, ty, item.title, height, _role("ink"))
            ly = ty + height + LINE_GAP
        for line in lines:
            pen.text(cx, ly, line, _role("ink_soft"))
            ly += kit.CAP + LINE_GAP
        if chosen:
            pen.notch(x - 1, y + h // 2, "right", _role("ink"))
        return pygame.Rect(x, y, w, h)

    def _row(self, pen: kit.Pen, x: int, y: int, w: int, item: MenuItem, chosen: bool) -> pygame.Rect:
        """A plain row: keycap and a label (Quit, Back)."""
        cap = self._keycap(pen, x + 1, y, item.key, chosen)
        pen.text(cap.right + kit.CALLOUT_GAP + 1, y + (kit.KEY_H - kit.CAP) // 2, item.title, _role("ink"))
        if chosen:
            pen.notch(x - 1, y + kit.KEY_H // 2, "right", _role("ink"))
        return pygame.Rect(x, y, w, kit.KEY_H)

    @staticmethod
    def _kit_number(view: MenuView) -> str:
        """The call-out's circled number: the chosen kit's number key (a row under a kit card, such as
        Start over, belongs to that kit), so the box art and the card carry the same one number."""
        if view.callout_number is not None:
            return view.callout_number
        for item in reversed(view.items[:view.selected + 1]):
            if item.key.isdigit():
                return item.key
        return "1"

    def _window(self, pen: kit.Pen, view: MenuView, sticker: tuple[str, ...] | None = None) -> list[pygame.Rect]:
        """What is printed over the box art: clock, call-out, sticker, caption. Returns the rects it covered.
        ``sticker``: the small print to put on the sticker (``self.sticker``); None: the view's own. A kit's
        small print moved off its card hangs under the clock decal, in the sky, clear of the model."""
        win, areas = self.window, []
        moved = sticker is not None and sticker != view.sticker
        sticker = view.sticker if sticker is None else sticker
        clock = None
        if view.clock is not None:
            clock = pen.clock(win.x + WINDOW_PAD, win.y + WINDOW_PAD, view.clock[0], view.clock[1])
            areas.append(clock)
        if moved and sticker and clock is not None:
            areas.append(self._sticker(pen, win.x + WINDOW_PAD, clock.bottom + WINDOW_PAD, sticker))
            sticker = ()
        if view.callout is not None:
            cx, cy = self.callout_origin()
            target = None
            if view.callout_target is not None:
                target = (kit.to_logical(view.callout_target[0], self.k), kit.to_logical(view.callout_target[1], self.k))
            color = _role("sky_ink") if view.callout_on_sky else _role("ink")
            r = pen.callout(cx, cy, self._kit_number(view), view.callout[0] or None, view.callout[1], target, color)
            if target is not None:                      # the leader and its arrowhead
                r = r.union(pygame.Rect(target, (1, 1)).inflate(2 * kit.ARROW_LEN + 2, 2 * kit.ARROW_LEN + 2))
            areas.append(r)
        bottom = win.bottom - WINDOW_PAD
        if view.caption:
            lines = balanced_wrap(view.caption, win.w - 2 * WINDOW_PAD - 2 * CAPTION_PAD - 2)
            h = 2 + 2 * CAPTION_PAD + len(lines) * kit.CAP + (len(lines) - 1) * LINE_GAP
            top = bottom - h
            areas.append(pen.decal(win.x + WINDOW_PAD, top, win.w - 2 * WINDOW_PAD, h, _role("paper"), _role("ink")))
            ty = top + 1 + CAPTION_PAD
            for line in lines:
                pen.text(win.centerx, ty, line, _role("ink"), align="center")
                ty += kit.CAP + LINE_GAP
            bottom = top - WINDOW_PAD
        if sticker:
            areas.append(self._sticker(pen, win.x + WINDOW_PAD, bottom - self._sticker_h(sticker), sticker))
        return areas

    @staticmethod
    def _sticker_h(lines: tuple[str, ...]) -> int:
        return 2 + 2 * STICKER_PAD + len(lines) * kit.CAP + (len(lines) - 1) * LINE_GAP

    def _sticker(self, pen: kit.Pen, x: int, top: int, lines: tuple[str, ...]) -> pygame.Rect:
        """A paper sticker of small print, top-left at logical (x, top)."""
        w = max(kit.text_width(s) for s in lines) - 1 + 2 * STICKER_PAD + 2
        r = pen.decal(x, top, w, self._sticker_h(lines), _role("paper"), _role("ink"))
        ty = top + 1 + STICKER_PAD
        for line in lines:
            pen.text(x + 1 + STICKER_PAD, ty, line, _role("ink"))
            ty += kit.CAP + LINE_GAP
        return r
