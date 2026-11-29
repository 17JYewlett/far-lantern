"""The workshop's decal sheet: the rocket's numbers, the next goal, the notes.

A pale-blue waterslide decal sheet down the right edge, printed in navy:

    21 WET MASS      22 DELTA-V          numbered readouts in stencil figures
    23 THRUST / WEIGHT  [bar with a notch where thrust meets weight]
    24 HEIGHT        25 STAGES
    26 NEXT GOAL                [G]      the free-flight goal, its par and your best
       Round Earth            [<] [>]
       PAR 01:00   BEST 00:37
    27 NOTES                             the launch reason (hazard tag), then each
       (1) Top-heavy in the air ...      warning, numbered like its call-out on the mat
    key: centre of mass, centre of pressure, thrust line

The sheet is baked once per change (``bake``); the goal arrows are buttons the
BuilderUI hit-tests at ``Sheet.arrows``. Logical pixels on the kit's grid.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from game.ui import builder_overlay as overlay
from game.ui import fonts, kit, stencil, style
from game.ui.draw import blank, upscale
from game.ui.state import BuilderState


@dataclass(frozen=True)
class GoalRow:
    """One free-flight goal as the picker shows it (the scene fills these from game/content/goals.py)."""

    id: str
    name: str                # "Round Earth"
    blurb: str = ""          # one line saying what it asks
    par: str = ""            # "01:00"
    best: str = ""           # "00:37", or a blank like "--:--" when never done


def fmt_mass(kg: float | None) -> tuple[str, str]:
    """Stencil-safe mass: whole kilograms below ten tonnes, then tonnes to one place."""
    if kg is None:
        return ("--", "kg")
    if abs(kg) < 9999.5:
        return (f"{int(round(kg))}", "kg")
    return (f"{kg / 1000.0:.1f}", "t")


class Sheet:
    """Lays out and bakes the decal sheet inside a logical rect."""

    def __init__(self, rect: pygame.Rect, k: int, labels: dict[str, str], compact: bool) -> None:
        self.rect, self.k, self.labels, self.compact = rect, k, labels, compact
        pad = style.WS_SHEET_PAD
        self.x0, self.x1 = rect.x + pad, rect.right - pad
        self.vh = stencil.SMALL if compact else stencil.MEDIUM          # readout figure height
        rh = kit.readout_height(self.vh)
        gap = 4 if compact else 6
        y = rect.y + pad
        self.rows = [y, y + rh + gap, y + 2 * (rh + gap)]
        self.goal_top = self.rows[2] + rh + gap + 4
        self.goal_h = kit.KEY_H + 2 + style.WS_LINE + 2 + stencil.SMALL
        aw = kit.KEY_H
        ny = self.goal_top + kit.KEY_H + 2
        self.arrows = {"prev": pygame.Rect(self.x1 - 2 * aw - 2, ny - 3, aw, aw),
                       "next": pygame.Rect(self.x1 - aw, ny - 3, aw, aw)}
        self.key_h = 3 * style.WS_LINE if not compact else style.WS_LINE
        self._cache: tuple | None = None
        self._layer: pygame.Surface | None = None
        self.shown = 0                       # warnings listed on the last bake (the mat numbers only those)
        self.goal_key_rect = pygame.Rect(0, 0, 0, 0)

    # ------------------------------------------------------------------ bake
    def layer(self, state: BuilderState, goal: GoalRow | None, reason: str, shake: int) -> pygame.Surface:
        key = (state.wet_mass, state.twr, state.delta_v, state.height_m, state.stage_count,
               tuple(state.warnings), state.show_markers, goal, reason, shake)
        if key != self._cache or self._layer is None:
            self._cache = key
            self._layer = self._bake(state, goal, reason, shake)
        return self._layer

    def _bake(self, state: BuilderState, goal: GoalRow | None, reason: str, shake: int) -> pygame.Surface:
        r, L = self.rect, self.labels
        s = blank(r.w, r.h)
        s.blit(kit.decal(r.w, r.h, 1), (0, 0))
        ox, oy = -r.x, -r.y
        x0, x1 = self.x0 + ox, self.x1 + ox
        col = (x1 - x0) // 2 + 4
        mass, mass_u = fmt_mass(state.wet_mass)
        dv = "--" if state.delta_v is None else f"{int(round(state.delta_v))}"
        twr = "--" if state.twr is None else f"{state.twr:.2f}"
        height = "--" if state.height_m is None else f"{state.height_m:g}"
        stages = "--" if state.stage_count is None else str(state.stage_count)
        y0, y1, y2 = (y + oy for y in self.rows)
        kit.draw_readout(s, x0, y0, "21", L["wet_mass"], mass, mass_u, 1, self.vh)
        kit.draw_readout(s, x0 + col, y0, "22", L["delta_v"], dv, "m/s", 1, self.vh)
        tr = kit.draw_readout(s, x0, y1, "23", L["thrust_to_weight"], twr, "", 1, self.vh)
        self._twr_bar(s, x0 + stencil.width("0.00", self.vh) + 6, y1 + kit.CAP + kit.READOUT_GAP, x1, state.twr)
        kit.draw_readout(s, x0, y2, "24", L["height"], height, "m", 1, self.vh)
        kit.draw_readout(s, x0 + col, y2, "25", L["stages"], stages, "", 1, self.vh)
        del tr
        y = self.goal_top + oy
        self._rule(s, x0, x1, y - 4)
        if goal is not None:
            blurb = not self.compact and not reason and not state.warnings
            self._goal(s, x0, x1, y, goal, blurb)
            y += self.goal_h + (2 * style.WS_LINE + 2 if blurb else 0) + 6
            self._rule(s, x0, x1, y - 4)
        bottom = r.h - style.WS_SHEET_PAD - self.key_h - 4
        self._notes(s, x0, x1, y, bottom, state, reason, shake)
        if state.show_markers:
            self._key(s, x0, x1, bottom + 4)
        return upscale(s, self.k)

    @staticmethod
    def _rule(s: pygame.Surface, x0: int, x1: int, y: int) -> None:
        s.fill(kit.role("decal_edge"), (x0, y, x1 - x0, 1))

    def _twr_bar(self, s: pygame.Surface, x: int, y: int, x1: int, twr: float | None) -> None:
        """Thrust against weight: full at twice the weight, a notch at 1 where they meet."""
        w, h = x1 - x, 7
        if w < 20:
            return
        frac = 0.0 if twr is None else max(0.0, min(1.0, twr / 2.0))
        warn = twr is not None and twr < style.TWR_OK
        colour = kit.role("hazard") if warn else kit.role("decal_mark")
        by = y + (self.vh - h) // 2 + 1
        s.blit(kit.hazard_bar(w, h, int(round(frac * (w - 2))), 1, colour), (x, by))
        mx = x + 1 + (w - 2) // 2
        ink = kit.role("ink")
        for i in range(3):                                   # the notch: thrust meets weight here
            s.fill(ink, (mx - 2 + i, by - 3 + i, 5 - 2 * i, 1))
        s.fill(ink, (mx, by, 1, h))

    def _goal(self, s: pygame.Surface, x0: int, x1: int, y: int, goal: GoalRow, blurb: bool) -> None:
        L = self.labels
        ink, soft = kit.role("ink"), kit.role("ink_soft")
        head = kit.readout_head("26", L["goal"], 1)
        s.blit(head, (x0, y + (kit.KEY_H - kit.CAP) // 2 - kit.CAP_TOP))
        cap = kit.keycap(L["goal_key"], 1, ink)
        s.blit(cap, (x1 - cap.get_width(), y))
        y += kit.KEY_H + 2
        room = self.arrows["prev"].x + (-self.rect.x) - x0 - 4
        s.blit(kit.text(_fit(goal.name, room), ink), (x0, y - kit.CAP_TOP))
        y += style.WS_LINE + 2
        x = x0
        for label, value in ((L["par"], goal.par), (L["best"], goal.best)):
            t = kit.text(label, soft)
            s.blit(t, (x, y - kit.CAP_TOP))
            x += t.get_width() + 3
            s.blit(stencil.render(value or "--:--", stencil.SMALL, ink), (x, y))
            x += stencil.width(value or "--:--", stencil.SMALL) + 10
        if blurb and goal.blurb:
            y += stencil.SMALL + 4
            for line in fonts.pixel_face(1).wrap(goal.blurb, x1 - x0)[:2]:
                s.blit(kit.text(line, soft), (x0, y - kit.CAP_TOP))
                y += style.WS_LINE

    def _notes(self, s: pygame.Surface, x0: int, x1: int, y: int, bottom: int, state: BuilderState,
               reason: str, shake: int) -> None:
        L = self.labels
        ink, soft = kit.role("ink"), kit.role("ink_soft")
        s.blit(kit.readout_head("27", L["notes"], 1), (x0, y - kit.CAP_TOP))
        y += kit.CAP + 5
        face = fonts.pixel_face(1)
        tx = x0 + kit.CIRCLE_D + 3
        # The launch reason always has a warning that says the same, except on an empty pad: it is
        # listed (with a hazard tag) only when no warning explains it.
        items = [("!", reason)] if reason and not state.warnings else []
        items += [(str(i + 1), w) for i, w in enumerate(state.warnings)]
        self.shown = 0
        if not items:
            s.blit(kit.text(L["notes_none"], soft), (x0, y - kit.CAP_TOP))
            return
        line = style.WS_LINE
        for n, (mark, text) in enumerate(items):
            lines = face.wrap(text, x1 - tx)
            need = max(kit.CIRCLE_D, len(lines) * line)
            if y + need > bottom - (line if n < len(items) - 1 else 0):
                s.blit(kit.text(f"+ {len(items) - n}", soft), (tx, y - kit.CAP_TOP))
                return
            dx = shake
            if mark == "!":
                tag = kit.decal(kit.CIRCLE_D, kit.CIRCLE_D, 1, kit.role("hazard"), ink)
                s.blit(tag, (x0 + dx, y - 3))
                s.blit(kit.text("!", ink), (x0 + dx + (kit.CIRCLE_D - kit.text_width("!") + 1) // 2,
                                            y - 3 + (kit.CIRCLE_D - kit.CAP) // 2 - kit.CAP_TOP))
            else:
                s.blit(kit.circled(mark, 1, ink), (x0 + dx, y - 3))
                self.shown += 1
            for ln in lines:
                s.blit(kit.text(ln, ink), (tx + dx, y - kit.CAP_TOP))
                y += line
            y = max(y, y - len(lines) * line + kit.CIRCLE_D) + 3

    def _key(self, s: pygame.Surface, x0: int, x1: int, y: int) -> None:
        """The marker key: what the three marks on the rocket mean."""
        L, k = self.labels, 1
        soft = kit.role("ink_soft")
        entries = (("com", L["com"], L["com_short"]), ("cop", L["cop"], L["cop_short"]),
                   ("thrust", L["thrust"], L["thrust_short"]))
        x = x0
        for kind, long_label, short in entries:
            label = short if self.compact else long_label
            mx, my = x + overlay.MARK_D // 2, y + kit.CAP // 2
            if kind == "thrust":
                overlay.thrust_line(s, mx, my + 5, None, 9, k)
            else:
                overlay.place_marker(s, kind, mx, my, k)
            s.blit(kit.text(label, soft), (x + overlay.MARK_D + 4, y - kit.CAP_TOP))
            if self.compact:
                x += overlay.MARK_D + 4 + kit.text_width(label) + 8
            else:
                y += style.WS_LINE


def _fit(text: str, max_w: int) -> str:
    """Shorten text with trailing dots until it fits max_w logical pixels."""
    if kit.text_width(text) <= max_w:
        return text
    while text and kit.text_width(text + "...") > max_w:
        text = text[:-1]
    return text.rstrip() + "..."


def fit(text: str, max_w: int) -> str:
    return _fit(text, max_w)
