"""The Controls page, drawn as a decal sheet: three tabs, a list of rows, a side panel and a key strip.

    ui = ControlsUI(size)
    ui.draw(surface, view)              # ControlsView: plain data the Controls scene fills in
    ui.fit_scroll(rows, selected, scroll)    # the first row to show so the chosen one is in the list
    ui.tab_at(pos), ui.row_at(pos)      # what is under a screen position (a mouse event's pos), or None
    ui.list_rows(rows, scroll)          # how many rows from `scroll` fit in the list

One kit.sheet covers the window but a margin of sky. Along its top: the
page's name in stencil and the tabs, each a decal with its number on a
square of sprue plastic (the number is its key). Under a rule, the list:
group headings in stencil, then a row per control, its key cap or button
picture in a column and its words beside it; the chosen row is a decal with
the kit's notch, its cap inked in. Beside the list, the side panel (a decal)
says more about the chosen row: every key it has, why it is fixed, or the
question while it waits for a key, with a hazard bar running down. A note
(what the last change did) sits on a paper plate at the panel's foot, and
the key strip runs along the sheet's foot.

Everything is drawn with the kit's pieces on one pixel grid, and baked into
one Surface when the view changes; the countdown bar is drawn over it every
frame. ``draw`` expects a cleared surface, as the App hands every scene. The UI never imports game/input or game/content: caps and words arrive
in the view ("pad:xbox:south" draws a button picture, game/ui/glyphs.py).
The numbers are style.CTL_*.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from game.ui import fonts, kit, stencil
from game.ui import style as S


@dataclass(frozen=True)
class ControlsRow:
    """One line of the list."""

    kind: str                          # "head" (a group's heading), "action", "pictures" or "reset"
    label: str                         # the words (a heading's group name)
    cap: str = ""                      # the key cap or button picture; "" when the row has none on this tab
    also: tuple[str, ...] = ()         # the row's other keys, shown faintly when the list is wide
    fixed: bool = False                # shown, never changed (marked with ``ControlsView.fixed_mark``)
    choices: tuple[str, ...] = ()      # the pictures row: its choices ...
    chosen: int = -1                   # ... and which is set
    waiting: bool = False              # this row is asking for a key or a button now

    @property
    def selectable(self) -> bool:
        return self.kind != "head"


@dataclass
class ControlsView:
    """What the page shows this frame."""

    title: str = ""
    tabs: tuple[tuple[str, str], ...] = ()       # (number, name)
    tab: int = 0
    rows: tuple[ControlsRow, ...] = ()
    selected: int = 0                            # index into rows
    scroll: int = 0                              # the first row shown (ControlsUI.fit_scroll)
    fixed_mark: str = "fixed"
    not_set: str = "not set"
    side_title: str = ""                         # the chosen row's group
    side_label: str = ""                         # its words
    caps_label: str = ""                         # "Keys:"
    caps: tuple[str, ...] = ()                   # every key it has
    side_lines: tuple[str, ...] = ()             # why it is fixed, how to change it, or the question
    note: str = ""                               # what the last change did (a paper plate at the panel's foot)
    hints: tuple[tuple[str, str], ...] = ()      # the key strip: (cap, words)
    countdown: float | None = None               # 0..1 of the wait left, while a row asks for a key


def _role(name: str) -> tuple[int, int, int]:
    return kit.role(name)


def _width(s: str) -> int:
    """A string's ink width in the pixel face (logical pixels)."""
    return max(0, kit.text_width(s) - 1)


def fit(s: str, w: int) -> str:
    """The words cut to ``w`` logical pixels, ending "..." when anything was left off."""
    if _width(s) <= w:
        return s
    words = s.split()
    while words:
        words.pop()
        cut = " ".join(words).rstrip(",;:") + "..."
        if _width(cut) <= w:
            return cut
    return "..."


def wrap(s: str, w: int) -> list[str]:
    return fonts.pixel_face(1).wrap(s, max(8, w)) if s else []


def cap_width(cap: str) -> int:
    return kit.keycap(cap).get_width() if cap else 0


class ControlsUI:
    """Lays out and draws the page. Remembers the rects of the last draw for the mouse."""

    def __init__(self, size: tuple[int, int]) -> None:
        self.size = (int(size[0]), int(size[1]))
        self.k = kit.k_for(self.size)
        self.w, self.h = kit.logical_size(self.size, self.k)
        m = S.CTL_MARGIN
        ix, iy = S.CTL_INSET
        self.sheet = pygame.Rect(m, m, self.w - 2 * m, self.h - 2 * m)
        self.inner = self.sheet.inflate(-2 * ix, -2 * iy)
        self.head_y = self.inner.y
        self.foot = pygame.Rect(self.inner.x, self.inner.bottom - kit.KEY_H, self.inner.w, kit.KEY_H)
        side_w = max(S.CTL_SIDE_W[0], min(S.CTL_SIDE_W[1], int(self.inner.w * S.CTL_SIDE_SHARE)))
        self._body_top = self.head_y + kit.KEY_H + 2 * S.CTL_RULE_GAP + 1     # moved down if the tabs wrap
        bottom = self.foot.y - S.CTL_FOOT_GAP
        self.list = pygame.Rect(self.inner.x, self._body_top, self.inner.w - side_w - S.CTL_COLUMN_GAP,
                                bottom - self._body_top)
        self.side = pygame.Rect(self.list.right + S.CTL_COLUMN_GAP, self._body_top, side_w, bottom - self._body_top)
        self._tab_rects: list[pygame.Rect] = []
        self._row_rects: list[tuple[int, pygame.Rect]] = []
        self._countdown: pygame.Rect | None = None
        self._baked: pygame.Surface | None = None
        self._baked_key: tuple | None = None
        self._tabs_key: tuple | None = None

    # ---------------------------------------------------------------- geometry
    @staticmethod
    def row_h(row: ControlsRow) -> int:
        return S.CTL_HEAD_H if row.kind == "head" else S.CTL_ROW_H

    def list_rows(self, rows: tuple[ControlsRow, ...] | list[ControlsRow], scroll: int) -> int:
        """How many rows, from ``scroll``, the list has room for."""
        y, n = 0, 0
        for row in rows[scroll:]:
            y += self.row_h(row)
            if y > self.list.h:
                break
            n += 1
        return n

    def max_scroll(self, rows) -> int:
        """The furthest the list scrolls: its last row at the bottom of the list."""
        rows = list(rows)
        for start in range(len(rows) - 1, -1, -1):
            if self.list_rows(rows, start) < len(rows) - start:
                return start + 1
        return 0

    def fit_scroll(self, rows, selected: int, scroll: int) -> int:
        """The first row to show: ``scroll`` moved as little as it must for the chosen row (and the heading
        just above it) to be in the list, and no further down than the list's end needs."""
        rows = list(rows)
        if not rows:
            return 0
        last = len(rows) - 1
        top = self.max_scroll(rows)
        scroll = max(0, min(scroll, top))
        selected = max(0, min(selected, last))
        want = selected - 1 if selected > 0 and rows[selected - 1].kind == "head" else selected
        if want < scroll:
            scroll = want
        while scroll < selected and scroll + self.list_rows(rows, scroll) <= selected:
            scroll += 1
        return max(0, min(scroll, top))

    def _layout_tabs(self, view: ControlsView) -> None:
        """The tabs along the top, right-aligned on the title's row (or on a row of their own under it)."""
        key = (view.title, view.tabs)
        if key == self._tabs_key:
            return
        self._tabs_key = key
        widths = [self._tab_w(name) for _n, name in view.tabs]
        total = sum(widths) + S.CTL_TAB_GAP * max(0, len(widths) - 1)
        title_w = stencil.width(view.title.upper(), kit.MEDIUM)
        y = self.head_y
        if title_w + 2 * S.CTL_TAB_GAP + total > self.inner.w:      # no room beside the title
            y += kit.MEDIUM + S.CTL_RULE_GAP
        x = self.inner.right - total
        self._tab_rects = []
        for w in widths:
            self._tab_rects.append(pygame.Rect(x, y, w, kit.KEY_H))
            x += w + S.CTL_TAB_GAP
        top = max(y + kit.KEY_H, self.head_y + kit.MEDIUM) + 2 * S.CTL_RULE_GAP + 1
        if top != self._body_top:
            shift = top - self._body_top
            self._body_top = top
            self.list.y += shift
            self.list.h -= shift
            self.side.y += shift
            self.side.h -= shift

    @staticmethod
    def _tab_w(name: str) -> int:
        return 2 + 2 * S.CTL_TAB_PAD + S.CTL_TAB_NUMBER + S.CTL_TAB_PAD + _width(name.upper())

    def tab_at(self, pos: tuple[int, int]) -> int | None:
        x, y = kit.to_logical(pos[0], self.k), kit.to_logical(pos[1], self.k)
        for i, r in enumerate(self._tab_rects):
            if r.collidepoint(x, y):
                return i
        return None

    def row_at(self, pos: tuple[int, int]) -> int | None:
        """The row (an index into the view's rows) under a screen position, as last drawn; never a heading."""
        x, y = kit.to_logical(pos[0], self.k), kit.to_logical(pos[1], self.k)
        for i, r in self._row_rects:
            if r.collidepoint(x, y):
                return i
        return None

    # -------------------------------------------------------------------- draw
    def draw(self, surface: pygame.Surface, view: ControlsView) -> None:
        """The page. Baked when the view changes; the countdown bar is drawn over it every frame."""
        self._layout_tabs(view)
        key = (view.title, view.tabs, view.tab, view.rows, view.selected, view.scroll, view.side_title,
               view.side_label, view.caps_label, view.caps, view.side_lines, view.note, view.hints,
               view.countdown is None)
        if key != self._baked_key:
            if self._baked is None:
                self._baked = pygame.Surface(self.size, pygame.SRCALPHA)
            self._baked.fill((0, 0, 0, 0))
            pen = kit.Pen(self._baked, self.k)
            pen.sheet(self.sheet.x, self.sheet.y, self.sheet.w, self.sheet.h)
            self._header(pen, view)
            self._list(pen, view)
            self._side(pen, view)
            self._hints(pen, view.hints)
            self._baked_key = key
        # The App clears the UI surface before a scene draws, so the larger of the two is the page itself: an
        # exact copy at about a quarter of the cost of blending a whole window (4 ms at 1920x1080)
        surface.blit(self._baked, (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
        if view.countdown is not None and self._countdown is not None:
            r = self._countdown
            kit.Pen(surface, self.k).hazard_bar(r.x, r.y, r.w, r.h, view.countdown)

    def _header(self, pen: kit.Pen, view: ControlsView) -> None:
        ink = _role("ink")
        pen.stencil(self.inner.x, self.head_y, view.title.upper(), kit.MEDIUM, ink)
        for i, ((number, name), r) in enumerate(zip(view.tabs, self._tab_rects)):
            chosen = i == view.tab
            pen.decal(r.x, r.y, r.w, r.h, _role("decal") if chosen else _role("paper"),
                      _role("ink") if chosen else _role("paper_rule"))
            n = S.CTL_TAB_NUMBER
            nx, ny = r.x + 1 + S.CTL_TAB_PAD, r.y + (r.h - n) // 2
            pen.decal(nx, ny, n, n, _role("sprue"), _role("sprue_dark"))
            pen.line(nx + 1, ny, nx + n - 2, ny, _role("sprue_light"))
            pen.line(nx, ny + 1, nx, ny + n - 2, _role("sprue_light"))
            pen.text(nx + (n - _width(number)) // 2 + (n - _width(number)) % 2, ny + 1, number, ink)
            pen.text(nx + n + S.CTL_TAB_PAD, r.y + (r.h - kit.CAP) // 2, name.upper(),
                     ink if chosen else _role("ink_soft"))
            if chosen:
                pen.notch(r.centerx, r.bottom + 2, "down", ink)
        rule = self.list.y - S.CTL_RULE_GAP - 1
        pen.line(self.inner.x, rule, self.inner.right - 1, rule, _role("paper_rule"))

    def _cap_col(self, rows: tuple[ControlsRow, ...]) -> int:
        widest = max((cap_width(r.cap) for r in rows if r.kind == "action"), default=0)
        lo, hi = S.CTL_CAP_COL
        return max(lo, min(hi, widest))

    def _list(self, pen: kit.Pen, view: ControlsView) -> None:
        rows = view.rows
        box = self.list
        right = box.right - S.CTL_SCROLL_W - 2               # rows end clear of the scroll bar
        col = self._cap_col(rows)
        self._row_rects = []
        y = box.y
        shown = self.list_rows(rows, view.scroll)
        for i in range(view.scroll, view.scroll + shown):
            row = rows[i]
            h = self.row_h(row)
            if row.kind == "head":
                self._heading(pen, box.x, y, right, row.label)
            else:
                r = pygame.Rect(box.x, y, right - box.x, h)
                self._row(pen, r, row, i == view.selected, col, view)
                self._row_rects.append((i, r))
            y += h
        self._scrollbar(pen, view, shown)

    @staticmethod
    def _heading(pen: kit.Pen, x: int, y: int, right: int, label: str) -> None:
        ty = y + (S.CTL_HEAD_H - kit.SMALL) // 2 + 1
        w = pen.stencil(x + 1, ty, label.upper(), kit.SMALL, _role("ink")).w
        mid = ty + kit.SMALL // 2
        pen.line(x + 1 + w + 4, mid, right - 1, mid, _role("paper_rule"))

    def _row(self, pen: kit.Pen, r: pygame.Rect, row: ControlsRow, chosen: bool, col: int,
             view: ControlsView) -> None:
        ink, soft = _role("ink"), _role("ink_soft")
        if chosen:
            pen.decal(r.x, r.y, r.w, r.h, _role("decal"), ink)
            pen.notch(r.x - 1, r.y + r.h // 2, "right", ink)
        cy = r.y + (r.h - kit.KEY_H) // 2
        ty = r.y + (r.h - kit.CAP) // 2
        x = r.x + S.CTL_ROW_INDENT
        tail = r.right - 1 - S.CTL_TAIL_PAD
        if row.kind == "pictures":
            shown = row.choices                     # all three, or just the one set when the words would not fit
            if _width(row.label) + S.CTL_LABEL_GAP + self._choices_w(shown) > tail - x and 0 <= row.chosen < len(shown):
                shown = (row.choices[row.chosen],)
            self._choices(pen, shown, row.chosen if len(shown) > 1 else 0, r, tail)
            pen.text(x, ty, fit(row.label, tail - x - self._choices_w(shown) - S.CTL_LABEL_GAP), ink)
            return
        if row.kind == "reset":
            pen.text(x, ty, fit(row.label, tail - x), ink)
            return
        if row.waiting:
            pen.blit(kit.keycap("...", pen.k, ink, _role("hazard")), x, cy)
            cw = cap_width("...")
        elif row.cap:
            surf = kit.keycap(row.cap, pen.k, _role("paper"), ink) if chosen else kit.keycap(row.cap, pen.k, ink)
            pen.blit(surf, x, cy)
            cw = cap_width(row.cap)
        else:
            pen.text(x, ty, view.not_set, soft)
            cw = _width(view.not_set)
        lx = x + max(col, cw) + S.CTL_LABEL_GAP
        if row.fixed:
            mark = view.fixed_mark
            pen.text(tail, ty, mark, _role("decal_mark"), align="right")
            tail -= _width(mark) + S.CTL_LABEL_GAP
        elif row.also and r.w >= S.CTL_ALSO_W:
            ax = tail
            words_end = lx + _width(row.label) + S.CTL_LABEL_GAP
            for cap in reversed(row.also):
                w = cap_width(cap)
                if ax - w < words_end:
                    break
                ax -= w
                pen.blit(kit.keycap(cap, pen.k, soft), ax, cy)
                ax -= S.CTL_HINT_GAP[0]
            tail = ax
        pen.text(lx, ty, fit(row.label, tail - lx), soft if row.fixed else ink)

    @staticmethod
    def _choices_w(choices: tuple[str, ...]) -> int:
        return sum(cap_width(c) for c in choices) + S.CTL_HINT_GAP[0] * max(0, len(choices) - 1)

    def _choices(self, pen: kit.Pen, choices: tuple[str, ...], chosen: int, r: pygame.Rect, right: int) -> None:
        """The pictures row's choices, right-aligned, the one set inked in."""
        x = right - self._choices_w(choices)
        cy = r.y + (r.h - kit.KEY_H) // 2
        ink = _role("ink")
        for i, choice in enumerate(choices):
            surf = kit.keycap(choice, pen.k, _role("paper"), ink) if i == chosen else \
                kit.keycap(choice, pen.k, _role("ink_soft"))
            x += pen.blit(surf, x, cy).w + S.CTL_HINT_GAP[0]

    def _scrollbar(self, pen: kit.Pen, view: ControlsView, shown: int) -> None:
        total = len(view.rows)
        if shown >= total or total == 0:
            return
        box = self.list
        x = box.right - S.CTL_SCROLL_W
        pen.decal(x, box.y, S.CTL_SCROLL_W, box.h, _role("paper_rule"), False, notch=False)
        h = max(6, box.h * shown // total)
        y = box.y + (box.h - h) * view.scroll // max(1, total - shown)
        pen.decal(x, y, S.CTL_SCROLL_W, h, _role("ink"), False, notch=False)

    def _side(self, pen: kit.Pen, view: ControlsView) -> None:
        box = self.side
        pen.decal(box.x, box.y, box.w, box.h, _role("decal"), _role("decal_edge"))
        pad = S.CTL_SIDE_PAD
        x, w = box.x + 1 + pad, box.w - 2 - 2 * pad
        y = box.y + 1 + pad
        if view.side_title:
            pen.text(x, y, fit(view.side_title.upper(), w), _role("decal_mark"))
            y += S.CTL_LINE
        for line in wrap(view.side_label, w):
            pen.text(x, y, line, _role("ink"))
            y += S.CTL_LINE
        if view.caps_label:
            y += 2
            pen.text(x, y, view.caps_label, _role("ink_soft"))
            y += S.CTL_LINE
            cx = x
            for cap in view.caps:
                cw = cap_width(cap)
                if cx > x and cx + cw > x + w:
                    cx, y = x, y + kit.KEY_H + 2
                pen.keycap(cx, y, cap, _role("ink"))
                cx += cw + S.CTL_HINT_GAP[0]
            if view.caps:
                y += kit.KEY_H + 4
        self._countdown = None
        for line in (ln for text in view.side_lines for ln in wrap(text, w)):
            if y + kit.CAP > box.bottom - 1 - pad:
                break
            pen.text(x, y, line, _role("ink"))
            y += S.CTL_LINE
        if view.countdown is not None:
            self._countdown = pygame.Rect(x, y + 1, w, S.CTL_COUNTDOWN_H)
            y += S.CTL_COUNTDOWN_H + 4
        if view.note:
            lines = wrap(view.note, w - 2 - 2 * S.CTL_NOTE_PAD)
            h = 2 + 2 * S.CTL_NOTE_PAD + len(lines) * S.CTL_LINE - (S.CTL_LINE - kit.CAP)
            top = max(y, box.bottom - 1 - pad - h)
            pen.decal(x, top, w, h, _role("paper"), _role("ink"))
            ty = top + 1 + S.CTL_NOTE_PAD
            for line in lines:
                pen.text(x + 1 + S.CTL_NOTE_PAD, ty, line, _role("ink"))
                ty += S.CTL_LINE

    def _hints(self, pen: kit.Pen, hints: tuple[tuple[str, str], ...]) -> None:
        """The key strip along the sheet's foot: a cap and its words, one hint after another."""
        x, y = self.foot.x, self.foot.y
        gap, step = S.CTL_HINT_GAP
        for cap, words in hints:
            cw = cap_width(cap)
            if x + cw + gap + _width(words) > self.foot.right:
                break
            pen.keycap(x, y, cap, _role("ink"))
            x += cw + gap
            x = pen.text(x, y + (kit.KEY_H - kit.CAP) // 2, words, _role("ink_soft")).right + step

