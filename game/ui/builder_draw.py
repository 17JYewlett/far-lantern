"""The drawing half of the workshop UI (``BuilderUI.faces``).

One pass a frame, back to front: the cutting mat; the held part's footprint
(or the outline a right click would remove); the balance markers; the notes'
circled numbers in the gutter with leaders to the parts they mean; the sprues;
the decal sheet; the name's box-art label and the menu button; the bottom
strip (starters as box-art tabs, mirror, clear, LAUNCH); then the call-outs
(a blocked spot, the first steps on an empty pad), a message under the name,
and a part's card on top; last, a pad's pointer (``BuilderUI.pointer``).

Hot red is LAUNCH's alone, and only while the rocket can fly. Logical pixels
throughout (``kit``), scaled by K.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING

import pygame

from game import config
from game.ui import builder_overlay as overlay
from game.ui import builder_sprue as sprue
from game.ui import callouts, fonts, kit, stencil, style
from game.ui.builder_sheet import fit
from game.ui.draw import blank, upscale
from game.ui.state import BuilderState

if TYPE_CHECKING:
    from game.ui.builder import BuilderUI, Button


def _face(dest: pygame.Surface, b: "Button", k: int, fill: str = "paper", edge: str | None = None) -> pygame.Rect:
    """A button's decal: paper with an ink-soft edge (ink when hovered); pressed sits 1 px lower."""
    r = b.lrect.move(0, 1 if b.down and b.hover else 0)
    e = edge or ("ink" if b.hover else "ink_soft")
    kit.place(dest, kit.decal(r.w, r.h, k, kit.role(fill), kit.role(e)), r.x, r.y, k)
    return r


def balanced(text: str, max_w: int) -> list[str]:
    """Word-wrap to max_w, then narrow the measure while the line count holds, so a short
    last word is not left alone on the second line."""
    face = fonts.pixel_face(1)
    lines = face.wrap(text, max_w)
    if len(lines) < 2:
        return lines
    lo, hi = max_w // 2, max_w
    while lo < hi:
        mid = (lo + hi) // 2
        if len(face.wrap(text, mid)) == len(lines):
            hi = mid
        else:
            lo = mid + 1
    return face.wrap(text, hi)


# The pad's pointer, tip at the top left: "#" ink, "o" paper.
POINTER = ("#.......", "##......", "#o#.....", "#oo#....", "#ooo#...", "#oooo#..", "#ooooo#.", "#oo####.",
           "#o#o#...", "##.#o#..", "#...#o#.", "....##..")


@lru_cache(maxsize=4)
def pointer_arrow(k: int) -> pygame.Surface:
    s = blank(len(POINTER[0]), len(POINTER))
    ink, paper = kit.role("ink"), kit.role("paper")
    for y, row in enumerate(POINTER):
        for x, ch in enumerate(row):
            if ch != ".":
                s.set_at((x, y), ink if ch == "#" else paper)
    return upscale(s, k)


class Faces:
    def __init__(self, ui: "BuilderUI") -> None:
        self.ui = ui
        L = ui.labels
        ui._menu.lrect.w = 4 + kit.ARROW_LEN + 3 + kit.text_width(L["menu"]) + 3
        self.label_rect = pygame.Rect(0, 0, 0, 0)
        self._temp: pygame.Surface | None = None          # scratch for the slide-in

    def draw(self, surface: pygame.Surface, state: BuilderState) -> None:
        ui, k = self.ui, self.ui.k
        reveal = max(0.0, min(1.0, float(ui.reveal)))
        sheet = self._sheet_layer(state)
        mat = overlay.mat(config.GRID_W, config.GRID_H, ui._cell, k, bool(state.symmetry))
        if reveal < 1.0:
            self._sliding(surface, state, mat, sheet, reveal)
            return
        kit.place(surface, mat, ui._mat.x, ui._mat.y, k)
        self._footprints(surface, state)
        self._markers(surface, state)
        self._note_marks(surface, state)
        sprue.draw(surface, ui._sprue, ui._icons, k, ui._hover_part, state.selected_part, ui.labels["shift"])
        self._sheet(surface, sheet)
        self._label(surface, state)
        if ui.menu_enabled:
            self._menu(surface)
        self._strip(surface, state)
        self._blocked(surface, state)
        self._first_steps(surface, state)
        self._notice(surface)
        self._carried(surface, state)
        self._card(surface)
        self._pointer(surface)

    def _pointer(self, dest: pygame.Surface) -> None:
        """A pad's pointer: an arrow, ink round paper, its tip on the pointer's logical pixel."""
        p = self.ui.pointer
        if p is None:
            return
        k = self.ui.k
        kit.place(dest, pointer_arrow(k), kit.to_logical(p[0], k), kit.to_logical(p[1], k), k)

    def _sliding(self, surface: pygame.Surface, state: BuilderState, mat: pygame.Surface,
                 sheet: pygame.Surface, reveal: float) -> None:
        """The workshop arriving (or leaving on LAUNCH): the sprue slides in from the left, the sheet
        from the right, the strip up from the bottom and the label down from the top, in whole
        logical pixels; the mat is ruled in from the ground up."""
        ui, k = self.ui, self.ui.k
        hide = 1.0 - reveal
        m = ui._mat
        rows = int(round(m.h * max(0.0, (reveal - 0.4) / 0.6)))     # once the rocket is nearly in place
        if rows > 0:
            surface.blit(mat, (m.x * k, (m.bottom - rows) * k), pygame.Rect(0, (m.h - rows) * k, m.w * k, rows * k))
        temp = self._temp
        if temp is None or temp.get_size() != surface.get_size():
            temp = self._temp = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        temp.fill((0, 0, 0, 0))
        sprue.draw(temp, ui._sprue, ui._icons, k, None, state.selected_part, ui.labels["shift"])
        if ui.menu_enabled:
            self._menu(temp)
        dx = int(round(hide * (ui._sprue.rect.right + style.WS_MARGIN)))
        surface.blit(temp, (-dx * k, 0), pygame.Rect(0, 0, (ui._sprue.rect.right + 1) * k, ui._strip_y * k))
        r = ui.sheet.rect
        kit.place(surface, sheet, r.x + int(round(hide * (ui.W - r.x))), r.y, k)
        temp.fill((0, 0, 0, 0))
        self._label(temp, state)
        lr = self.label_rect
        dy = int(round(hide * (lr.bottom + 2)))
        surface.blit(temp, (0, -dy * k), pygame.Rect(0, 0, surface.get_width(), (lr.bottom + 1) * k))
        temp.fill((0, 0, 0, 0))
        self._strip(temp, state)
        sy = ui._strip_y - kit.STRIP_OVER
        dy = int(round(hide * (ui.H - sy)))
        surface.blit(temp, (0, (sy + dy) * k), pygame.Rect(0, sy * k, surface.get_width(), (ui.H - sy) * k))

    # ------------------------------------------------------------------ the mat
    def _footprints(self, dest: pygame.Surface, state: BuilderState) -> None:
        ui, k = self.ui, self.ui.k
        if state.hover is None or not (state.selected_part or state.hover_size):
            return
        w, h = state.hover_size or ui._selected_size()
        if state.selected_part:
            origins = [state.hover]
            if state.hover_mirror is not None and state.hover_mirror != state.hover:
                origins.append(state.hover_mirror)
            for gx, gy in origins:
                overlay.footprint(dest, ui.cells_rect(gx, gy, w, h), bool(state.hover_ok), k)
            return
        r = ui.cells_rect(*state.hover, w, h)                 # nothing held: what a right click removes
        overlay.outline(dest, r, k)
        text = ui.labels["remove"]
        tw = kit.text_width(text)
        pad = callouts.TEXT_PAD[0]                            # its paper plate reaches this far round it
        x = r.x - 6 - pad - tw                                # beside it: the left gutter, else the right
        if x - pad < ui._sprue.rect.right + style.WS_GAP:
            x = min(r.right + 6 + pad, ui.sheet.rect.x - style.WS_GAP - pad - tw)
        overlay.plate_text(dest, x, r.centery - kit.CAP // 2, text, k)

    def _markers(self, dest: pygame.Surface, state: BuilderState) -> None:
        ui, k = self.ui, self.ui.k
        if not state.show_markers:
            return
        if state.thrust is not None:
            tx, ty = ui.grid_to_logical(*state.thrust)
            y_com = ui.grid_to_logical(*state.com)[1] if state.com is not None else None
            overlay.thrust_line(dest, tx, ty, y_com, max(8, int(ui._cell * 1.5)), k)
        for point, kind in ((state.cop, "cop"), (state.com, "com")):
            if point is not None:
                overlay.place_marker(dest, kind, *ui.grid_to_logical(*point), k)

    def _note_marks(self, dest: pygame.Surface, state: BuilderState) -> None:
        """Each warning that means a part: its number in the gutter, a leader to the part."""
        ui, k = self.ui, self.ui.k
        marks = []
        for i, _ in enumerate(state.warnings[:ui.sheet.shown]):
            target = ui._targets[i] if i < len(ui._targets) else None
            if target is not None:
                marks.append((i + 1, ui.grid_to_logical(*target)))
        if not marks:
            return
        d = kit.CIRCLE_D
        gutter = ui.sheet.rect.x - ui._mat.right
        x = ui._mat.right + max(4, (gutter - d) // 2) if gutter >= d + 8 else ui._mat.right - style.WS_MAT_BAND - d - 2
        y_min = ui._grid.y
        for n, (tx, ty) in sorted(marks, key=lambda m: m[1][1]):
            y = max(y_min, min(ui._grid.bottom - d, ty - d // 2))
            y_min = y + d + 2
            overlay.leader(dest, x + d / 2.0, y + d / 2.0, (tx, ty), k)
            kit.place(dest, overlay.circled(str(n), k), x - 1, y - 1, k)

    # ---------------------------------------------------------------- the sheet
    def _sheet_layer(self, state: BuilderState) -> pygame.Surface:
        ui = self.ui
        reason = "" if state.launch_ok else state.launch_reason
        shake = int(round(math.sin(ui._nudge * 28.0) * ui._nudge * style.WS_SHAKE)) if ui._nudge > 0 else 0
        return ui.sheet.layer(state, ui._goal(), reason, shake)

    def _sheet(self, dest: pygame.Surface, layer: pygame.Surface) -> None:
        ui, k = self.ui, self.ui.k
        r = ui.sheet.rect
        kit.place(dest, layer, r.x, r.y, k)
        if len(ui._goals) > 1:
            for b, step in ((ui._goal_prev, overlay.LEFT), (ui._goal_next, overlay.RIGHT)):
                f = _face(dest, b, k)
                tip = f.centerx + (2 if step == overlay.RIGHT else -3)     # centre the arrowhead's body
                kit.place(dest, kit.arrowhead(step, k, kit.role("ink")), tip - kit.ARROW_LEN,
                          f.centery - kit.ARROW_LEN, k)

    # ------------------------------------------------------- name label, menu
    def _label(self, dest: pygame.Surface, state: BuilderState) -> None:
        ui, k, L = self.ui, self.ui.k, self.ui.labels
        M, G = style.WS_MARGIN, style.WS_GAP
        lo = (ui._menu.lrect.right + G) if ui.menu_enabled else M
        hi = ui.sheet.rect.x - G
        name = state.design_name.upper()
        cap = kit.keycap(L["reroll_key"], k, kit.role("ink"))
        rw = 3 + 9 + 3 + cap.get_width() // k + 3
        for height in (stencil.MEDIUM, stencil.SMALL):
            nw = stencil.width(name, height)
            if nw + 20 + 2 + rw <= hi - lo:
                break
        else:
            while name and stencil.width(name + "...", height) + 20 + 2 + rw > hi - lo:
                name = name[:-1]
            name = name.rstrip() + "..."
            nw = stencil.width(name, height)
        lw, lh = nw + 20, style.WS_LABEL_H
        total = lw + 2 + rw
        x = max(lo, min(hi - total, ui._grid.centerx - total // 2))
        y = M
        ink, deep, paper = kit.role("ink"), kit.role("ink_deep"), kit.role("paper")
        kit.place(dest, kit.decal(lw, lh, k, ink, deep), x, y, k)
        pygame.draw.rect(dest, paper, kit.rect_to_screen(pygame.Rect(x + 2, y + 2, lw - 4, lh - 4), k), k)
        kit.place(dest, kit.hazard_tape(3, lh - 8, k), x + 4, y + 4, k)
        kit.place(dest, kit.hazard_tape(3, lh - 8, k), x + lw - 7, y + 4, k)
        kit.draw_stencil(dest, name, x + 10, y + (lh - height) // 2, height, k, paper)
        self.label_rect = pygame.Rect(x, y, total, lh)
        b = ui._btn_reroll
        b.lrect = pygame.Rect(x + lw + 2, y + (lh - kit.KEY_H - 2) // 2, rw, kit.KEY_H + 2)
        f = _face(dest, b, k)
        kit.place(dest, overlay.die(k), f.x + 3, f.y + (f.h - 9) // 2, k)
        kit.place(dest, cap, f.x + 15, f.y + 1, k)

    def _menu(self, dest: pygame.Surface) -> None:
        ui, k = self.ui, self.ui.k
        f = _face(dest, ui._menu, k)
        tip = f.x + 4                                           # the arrowhead's tip; its body runs right
        kit.place(dest, kit.arrowhead(overlay.LEFT, k, kit.role("ink")), tip - kit.ARROW_LEN, f.centery - kit.ARROW_LEN, k)
        kit.Pen(dest, k).text(tip + kit.ARROW_LEN + 3, f.y + (f.h - kit.CAP) // 2, ui.labels["menu"])

    # ---------------------------------------------------------------- the strip
    def _strip(self, dest: pygame.Surface, state: BuilderState) -> None:
        ui, k, L = self.ui, self.ui.k, self.ui.labels
        pen = kit.Pen(dest, k)
        pen.strip(ui._strip_y, style.WS_STRIP_H, crosses=(ui._mat.x, ui._grid.centerx, ui._mat.right))
        ink, deep, paper = kit.role("ink"), kit.role("ink_deep"), kit.role("paper")
        for b in ui._design_buttons:                       # starters: little kit boxes
            r = b.lrect.move(0, (1 if b.down else -1) if b.hover else 0)
            kit.place(dest, kit.decal(r.w, r.h, k, ink, deep), r.x, r.y, k)
            pygame.draw.rect(dest, kit.role("hazard") if b.hover else paper,
                             kit.rect_to_screen(r.inflate(-4, -4), k), k)
            pen.stencil(r.x + 6, r.y + (r.h - stencil.SMALL) // 2, b.payload.upper(), stencil.SMALL, paper)
        b = ui._btn_sym                                     # mirror: tick, word, key
        cap = kit.keycap(L["mirror_key"], k, ink)
        cw = cap.get_width() // k
        face = pygame.Rect(b.lrect.x, b.lrect.y, b.lrect.w - cw - 2, b.lrect.h)
        r = face.move(0, 1 if b.down and b.hover else 0)
        kit.place(dest, kit.decal(r.w, r.h, k, paper, kit.role("ink" if b.hover else "ink_soft")), r.x, r.y, k)
        pen.tick(r.x + 3, r.y + (r.h - kit.TICK) // 2, bool(state.symmetry), ink)
        pen.text(r.x + 3 + kit.TICK + 4, r.y + (r.h - kit.CAP) // 2, L["mirror"], ink)
        kit.place(dest, cap, b.lrect.right - cw, b.lrect.y + (b.lrect.h - kit.KEY_H) // 2, k)
        f = _face(dest, ui._btn_clear, k)                   # clear
        pen.text(f.centerx, f.y + (f.h - kit.CAP) // 2, L["clear"].upper(), ink, align="center")
        self._launch(dest, pen, state)

    def _launch(self, dest: pygame.Surface, pen: kit.Pen, state: BuilderState) -> None:
        """LAUNCH: the one hot action. Hot red only while the rocket can fly."""
        ui, k, L = self.ui, self.ui.k, self.ui.labels
        b = ui._btn_launch
        ok = bool(state.launch_ok)
        r = b.lrect.move(0, 1 if ok and b.down and b.hover else 0)
        if ok:
            fill, edge, ink = ("hot_dark" if b.hover else "hot"), "hot_dark", kit.role("paper")
        else:
            fill, edge, ink = "decal", "decal_edge", kit.role("ink_soft")
        kit.place(dest, kit.decal(r.w, r.h, k, kit.role(fill), kit.role(edge)), r.x, r.y, k)
        cap = kit.keycap(L["launch_key"], k, ink)
        cw = cap.get_width() // k
        text_w = r.w - cw - 4
        pen.stencil(r.x + text_w // 2 + 1, r.y + (r.h - stencil.MEDIUM) // 2, L["launch"].upper(), stencil.MEDIUM,
                    ink, align="center")
        kit.place(dest, cap, r.right - cw - 4, r.y + (r.h - kit.KEY_H) // 2, k)

    # ------------------------------------------------------------------ call-outs
    def _blocked(self, dest: pygame.Surface, state: BuilderState) -> None:
        """Why the held part cannot go here: a hazard tag, the reason, a leader to the spot."""
        ui, k = self.ui, self.ui.k
        if not (state.selected_part and state.hover is not None and not state.hover_ok and state.hover_note):
            return
        w, h = state.hover_size or ui._selected_size()
        fp = ui.cells_rect(*state.hover, w, h)
        text = fit(state.hover_note, ui.W - 2 * style.WS_MARGIN - kit.CIRCLE_D - 4)
        d = kit.CIRCLE_D
        tw = kit.text_width(text)
        x = fp.centerx - d // 2
        above = fp.y - d - 12
        y = above if above >= style.WS_MARGIN + style.WS_LABEL_H + kit.CAP + 8 else fp.bottom + 12
        tip = (fp.centerx, fp.y - 3) if y < fp.y else (fp.centerx, fp.bottom + 2)
        overlay.leader(dest, x + d / 2.0, y + d / 2.0, tip, k)
        kit.place(dest, kit.decal(d, d, k, kit.role("hazard"), kit.role("ink")), x, y, k)
        kit.Pen(dest, k).text(x + (d - kit.text_width("!") + 1) // 2, y + (d - kit.CAP) // 2, "!")
        pad = callouts.TEXT_PAD[0]                                # the reason's paper plate, round its text
        lo, hi = ui._sprue.rect.right + style.WS_GAP + pad, ui.sheet.rect.x - style.WS_GAP - pad
        ty = y + (d - kit.CAP) // 2
        if x + d + 2 + pad + tw <= hi:                            # beside the tag, right or left ...
            tx = x + d + 2 + pad
        elif x - 2 - pad - tw >= lo:
            tx = x - 2 - pad - tw
        else:                                                     # ... or on the row above it
            tx = max(lo, min(hi - tw, x + d // 2 - tw // 2))
            ty = y - kit.CAP - 4 - callouts.TEXT_PAD[2]
        overlay.plate_text(dest, tx, ty, text, k)

    def _first_steps(self, dest: pygame.Surface, state: BuilderState) -> None:
        """On an empty pad: (1) pick the pod off the sprue, (2) put it on the pad."""
        ui, k, L = self.ui, self.ui.k, self.ui.labels
        if state.wet_mass is not None:
            return
        pod = next((c for c in ui._sprue.cells if ui._by_id[c.part_id].category == "command"), None)
        if pod is not None and not state.selected_part:
            cy = pod.rect.centery
            overlay.callout(dest, ui._sprue.rect.right + 18, cy - kit.CIRCLE_D // 2, 1, None, L["first_pick"], k,
                            (pod.rect.right - 3, cy))
        g, c = ui._grid, ui._cell
        overlay.callout(dest, g.x + 2, g.bottom - 6 * c, 2, None, L["first_place"], k,
                        (g.centerx, g.bottom - c))

    def _notice(self, dest: pygame.Surface) -> None:
        ui = self.ui
        if not ui._note or ui._note_left <= 0.0:
            return
        lo, hi = ui._sprue.rect.right + style.WS_GAP, ui.sheet.rect.x - style.WS_GAP
        pad = callouts.TEXT_PAD[0]
        lines = [fit(line, hi - lo - 2 * pad) for line in balanced(ui._note, hi - lo - 2 * pad)[:2]]
        xs = []
        for line in lines:
            tw = kit.text_width(line)
            xs.append(max(lo + pad, min(hi - pad - tw, self.label_rect.centerx - tw // 2)))
        if lines:                                     # one paper plate under the name carries the note
            overlay.plate_lines(dest, xs, self.label_rect.bottom + 6 + callouts.TEXT_PAD[1], lines, ui.k,
                                style.WS_LINE)

    def _carried(self, dest: pygame.Surface, state: BuilderState) -> None:
        """Off the grid, the held part rides beside the cursor as its sprue picture."""
        ui, k = self.ui, self.ui.k
        icon = ui._icons.get(state.selected_part) if state.selected_part else None
        mx, my = ui._ml
        if icon is None or mx < 0 or ui.grid_rect.collidepoint(ui._mouse):
            return
        kit.place(dest, icon, mx + 6, my + 5, k)

    def _card(self, dest: pygame.Surface) -> None:
        """The hovered part's card, beside the sprue, notched where it meets the part."""
        ui, k = self.ui, self.ui.k
        pid = ui._hover_part
        cell = next((c for c in ui._sprue.cells if c.part_id == pid), None)
        if cell is None:
            return
        p = ui._by_id[pid]
        cats = dict(style.CATEGORIES)
        keys = (ui.labels["shift"], cell.tab) if cell.sprue else (cell.tab,)
        meta = f"{cats.get(p.category, p.category.upper())}   {p.width} x {p.height}"
        surf = sprue.card(p.name, p.description, tuple(p.stat_lines), cell.tab, keys, meta, k)
        h = surf.get_height() // k
        x = ui._sprue.rect.right + style.WS_GAP + 2
        y = max(style.WS_MARGIN, min(ui._strip_y - style.WS_GAP - h, cell.rect.y))
        kit.place(dest, surf, x, y, k)
        kit.Pen(dest, k).notch(x - 1, max(y + 4, min(y + h - 5, cell.rect.centery)), "left", kit.role("ink"))
