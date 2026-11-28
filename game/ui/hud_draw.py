"""The flight HUD's per-frame drawing: the strip, the world tag, the clock column,
the key strip and the landing ruler (toasts and the title card: hud_place.py).

A mixin for ``Hud`` (``game/ui/hud.py`` holds the layout, the bakes and the
public methods). Everything is in LOGICAL pixels and goes through kit pieces;
``off`` is how far a piece stands off its edge (``reveal`` < 1 as it arrives
from the workshop, ``aside`` > 0 while the flight card takes the floor).

Placement keeps the middle of the frame for the world: the key strip rides on
the bottom strip, the title card is pressed onto an edge, and toasts keep to
the top edge, stepping aside (and wrapping narrower) from the vessel and its
markers (``Hud.keep_clear``).
"""
from __future__ import annotations

import math

import pygame

from game.ui import fonts, kit, lantern, stencil, style
from game.ui import hud_parts as parts
from game.ui.card_parts import clock_text


def _time_to(seconds: float) -> tuple[str, str]:
    """(number, unit) for the HIGH / LOW decal's "in" time, inside its 00:00 slot: minutes and seconds up to
    99:59, then hours ("8.2" h, "16" h), as a coast round the Sun takes (to Mars, about eight hours)."""
    if seconds < 6000.0:
        return parts.fmt_clock(seconds), ""
    hours = seconds / 3600.0
    return (f"{hours:.1f}" if hours < 9.95 else f"{min(hours, 999.0):.0f}"), "h"
from game.ui.hud_place import HudPlaceMixin
from game.ui.state import HudState


class HudDrawMixin(HudPlaceMixin):
    """Drawing for ``Hud``. Expects the attributes ``Hud.__init__`` and ``Hud._layout`` set.
    Where toasts and the title card go is ``HudPlaceMixin`` (hud_place.py)."""

    # ------------------------------------------------------------------ pieces
    def _value(self, surface: pygame.Surface, x: int, y: int, text: str, unit: str,
               color=None) -> int:
        """A stencil value with its unit on the value's baseline; returns the logical width."""
        k = self.k
        ink = color or kit.role("ink")
        w = kit.draw_stencil(surface, text, x, y, stencil.MEDIUM, k, ink)
        if unit:
            u = kit.text(unit, ink, k)
            surface.blit(u, ((x + w + kit.UNIT_GAP) * k, (y + stencil.MEDIUM - fonts.ASCENT) * k))
            w += kit.UNIT_GAP + u.get_width() // k
        return w

    def _small(self, surface: pygame.Surface, x: int, y: int, number: str, unit: str = "", color=None) -> int:
        """A small stencil number (capitals' height) and a unit in the pixel face; returns the width."""
        k = self.k
        col = color or kit.role("ink_soft")
        w = kit.draw_stencil(surface, number, x, y, stencil.SMALL, k, col)
        if unit:
            u = kit.text(unit, col, k)
            surface.blit(u, ((x + w + 3) * k, (y - kit.CAP_TOP) * k))
            w += 3 + u.get_width() // k
        return w

    def _sub_speed(self, surface: pygame.Surface, x: int, y: int, v: float | None, direction: str) -> None:
        """The small line under a readout: a notch for the direction and a speed."""
        k = self.k
        m = kit.notch_mark(direction, k, kit.role("ink_soft"))
        mw, mh = m.get_width() // k, m.get_height() // k
        surface.blit(m, ((x + (5 - mw) // 2) * k, (y + (kit.CAP - mh) // 2) * k))
        self._small(surface, x + 7, y, parts.fmt_small_speed(v), "m/s")

    # ------------------------------------------------------------------- strip
    def _draw_strip(self, surface: pygame.Surface, state: HudState, off: int, jar_off: int = 0) -> None:
        """The bottom strip, ``off`` below its place; the jar ``jar_off`` below its own (it stays put
        while the pieces slide in from the workshop, because the flame is drawn there)."""
        k, sh = self.k, self._shown
        y0 = self._strip.y + off
        rows = style.HUD_STRIP_ROWS
        strip = self._strip_surf if state.show_lantern else self._strip_bare
        surface.blit(strip, (0, (y0 - kit.STRIP_OVER) * k))
        cells = self._cells

        c = cells["altitude"]
        self._value(surface, c.x, y0 + rows[1], *parts.fmt_distance(sh["altitude"]))
        vs = sh["vertical_speed"]
        self._sub_speed(surface, c.x, y0 + rows[2], vs, "up" if (vs or 0.0) >= 0.0 else "down")
        c = cells["speed"]
        self._value(surface, c.x, y0 + rows[1], *parts.fmt_speed(sh["speed"]))
        self._sub_speed(surface, c.x, y0 + rows[2], sh["horizontal_speed"], "right")

        bar_y = y0 + rows[1] + (stencil.MEDIUM - style.HUD_BAR_H) // 2
        pct_y = y0 + rows[1] + (stencil.MEDIUM - stencil.SMALL) // 2
        fuel = sh["fuel_frac"]
        c = cells["fuel"]
        low = fuel is not None and fuel <= style.FUEL_LOW
        critical = fuel is not None and fuel <= style.FUEL_CRITICAL
        hot = kit.role("hot")
        kit.draw_hazard_bar(surface, c.x, bar_y, self._bar_w, style.HUD_BAR_H, fuel, k)
        if critical:                                    # nearly dry: the empty gauge is hazard-taped (a warning,
            level = int(round(max(0.0, min(1.0, fuel)) * (self._bar_w - 2)))     # not a fire: never hot red)
            gap = self._bar_w - 2 - level
            if gap > 0:
                surface.blit(kit.hazard_tape(gap, style.HUD_BAR_H - 2, k), ((c.x + 1 + level) * k, (bar_y + 1) * k))
        pct = "--" if fuel is None else f"{int(round(fuel * 100))}%"
        px, ink = c.x + self._bar_w + 3, kit.role("ink")
        if low:                                         # and its number on a hazard chip
            surface.blit(kit.decal(stencil.width(pct, stencil.SMALL) + 4, stencil.SMALL + 4, k, kit.role("hazard"),
                                   kit.role("ink")), ((px - 2) * k, (pct_y - 2) * k))
        kit.draw_stencil(surface, pct, px, pct_y, stencil.SMALL, k, ink)
        dv = sh["delta_v"]
        self._small(surface, self._dv_x, y0 + rows[2], "--" if dv is None else f"{int(round(dv))}", "m/s")

        thr = sh["throttle"]
        c = cells["throttle"]
        burning = (state.throttle or 0.0) > 0.005
        kit.draw_hazard_bar(surface, c.x, bar_y, self._bar_w, style.HUD_BAR_H, thr, k, hot if burning else None)
        kit.draw_stencil(surface, "--" if thr is None else f"{int(round(thr * 100))}%",
                         c.x + self._bar_w + 3, pct_y, stencil.SMALL, k, kit.role("ink"))
        twr = sh["twr"]
        self._small(surface, self._twr_x, y0 + rows[2], "--" if twr is None else f"{twr:.1f}")

        dx, dy = self._dial_xy
        surface.blit(self._dial_face, (dx * k, (dy + off) * k))
        self._ring.draw(surface, dx, dy + off, state.heading, state.prograde, face=False)
        sas_on = state.sas_mode not in ("off", "", None)
        mode = style.SAS_LABELS.get(state.sas_mode or "off", str(state.sas_mode).upper())
        t = kit.text(mode, kit.role("roundel") if sas_on else kit.role("ink_soft"), k)
        surface.blit(t, (self._sas_x * k, (y0 + rows[1] + (stencil.MEDIUM - kit.CAP) // 2 - kit.CAP_TOP) * k))

        if state.show_lantern:                          # the jar stays put: the flame is drawn there
            f = self._frame
            surface.blit(self._jar_surf, (f.x * k, (f.y + jar_off) * k))
            lantern.draw_candle(surface, k, self._flame.move(0, jar_off), self._body.move(0, jar_off),
                                state.wick_height)

    # ---------------------------------------------------------------- world tag
    def _draw_tag(self, surface: pygame.Surface, state: HudState, off: int) -> None:
        k, P = self.k, style.HUD_PAD
        sit = style.SITUATIONS.get(state.situation, (state.situation, ""))[0]
        flying = state.situation not in ("landed", "crashed")       # on the ground the air goes without saying
        air = self.labels["atmosphere"] if state.in_atmosphere and flying else ""
        centre = kit.role(style.HUD_SITUATION_ROLES.get(state.situation, "decal"))
        show_time = state.mission_time is not None and not state.clock_label
        time_w = stencil.width("T+ 00:00", stencil.SMALL) if show_time else 0
        tag = parts.world_tag(state.body_name or "", sit, air, centre, k, time_w)
        x, y = self._tag_xy[0], self._tag_xy[1] + off
        surface.blit(tag, (x * k, y * k))
        tw, th = tag.get_width() // k, tag.get_height() // k
        self._occ.append(pygame.Rect(x, y, tw, th))
        if show_time:
            text = self.labels["mission_time"] + " " + parts.fmt_clock(state.mission_time)
            kit.draw_stencil(surface, text, x + parts.world_tag_time_x(tw, time_w), y + P + kit.ROUNDEL_D + 3,
                             stencil.SMALL, k, kit.role("ink_soft"))
        self._tag_bottom = self._tag_xy[1] + th
        self._tag_right = x + tw

    # ------------------------------------------------------- clock and orbit
    def _clock_state(self, state: HudState) -> str:
        """HudState.clock_state -> the kit clock's 'normal' | 'warning' | 'danger'."""
        s = state.clock_state
        if state.clock_countdown:
            return {"warning": "warning", "danger": "danger", "out": "danger"}.get(s, "normal")
        if s == "met":
            return "normal"
        par, sec = state.goal_par, state.clock_seconds
        if par and sec is not None:
            if sec >= par:
                return "danger"                          # past par: hot red
            if state.clock_running and sec >= par * style.HUD_CLOCK_NEAR:
                return "warning"                         # par is near: hazard yellow
            return "normal"
        return "danger" if s in ("warning", "danger") else "normal"

    def _draw_right(self, surface: pygame.Surface, state: HudState, off: int) -> int:
        """The clock decal, the goal tab, the warp tag and the high/low decal,
        stacked at the top right. Returns the column's logical bottom (without ``off``)."""
        k, G, P = self.k, style.HUD_GAP, style.HUD_PAD
        right = self.lw - style.HUD_EDGE
        y = style.HUD_EDGE
        if state.clock_label:
            note = ""
            if state.goal_par and not state.clock_countdown:
                note = f"{self.labels['par']} {clock_text(state.goal_par)}"     # hours as on the card: 12:00:00
            text = state.clock_text or parts.fmt_clock(state.clock_seconds)
            surf = kit.clock(state.clock_label, text, self._clock_state(state), k, note)
            cw, ch = surf.get_width() // k, surf.get_height() // k
            top_left = right - cw
            surface.blit(surf, ((right - cw) * k, (y + off) * k))
            self._occ.append(pygame.Rect(right - cw, y + off, cw, ch))
            y += ch
            if state.goal_name and not state.clock_countdown:
                if state.goal_met:
                    rt = state.goal_tier_name
                else:
                    rt = f"{self.labels['best']} {clock_text(state.goal_best)}" if state.goal_best else ""
                tw = max(cw, parts.goal_tab_width(state.goal_name, rt, state.goal_met))
                tab = parts.goal_tab(state.goal_name, rt, state.goal_met, tw, k)
                surface.blit(tab, ((right - tw) * k, (y - 1 + off) * k))      # they share an edge row
                self._occ.append(pygame.Rect(right - tw, y - 1 + off, tw, tab.get_height() // k))
                y += tab.get_height() // k - 1
            y += G
        else:
            top_left = None
        x = right
        row_h = 0
        if state.apoapsis_alt is not None or state.periapsis_alt is not None:
            labels = (self.labels["apoapsis"], self.labels["periapsis"])
            label_w = max(kit.text_width(t) for t in labels) - 1
            vx = P + 8 + label_w + 5
            num_w = stencil.width("0000", stencil.SMALL) + 3 + kit.text_width("km") - 1
            tx = vx + num_w + 6
            aw = tx + kit.text_width(self.labels["time_to"]) - 1 + 3 + stencil.width("00:00", stencil.SMALL) + P
            face = parts.apsides_face(labels, aw, k)
            ax = right - aw
            surface.blit(face, (ax * k, (y + off) * k))
            self._occ.append(pygame.Rect(ax, y + off, aw, face.get_height() // k))
            # not eased (hud._EASED): the trajectory's HIGH and LOW markers print the same numbers this frame
            for i, (raw, value, tto) in enumerate(((state.apoapsis_alt, state.apoapsis_alt, state.time_to_ap),
                                                   (state.periapsis_alt, state.periapsis_alt, state.time_to_pe))):
                ry = y + off + P + i * (kit.CAP + 4)
                if raw is None:
                    continue
                if math.isinf(raw):
                    t = kit.text(self.labels["escape"], kit.role("ink_soft"), k)
                    surface.blit(t, ((ax + vx) * k, (ry - kit.CAP_TOP) * k))
                    continue
                unit = parts.fmt_distance(value)[1]
                self._small(surface, ax + vx, ry, parts.fmt_short_distance(value), unit, kit.role("ink"))
                if tto is not None:
                    t = kit.text(self.labels["time_to"], kit.role("ink_soft"), k)
                    surface.blit(t, ((ax + tx) * k, (ry - kit.CAP_TOP) * k))
                    self._small(surface, ax + tx + t.get_width() // k - 1 + 3, ry, *_time_to(tto))
            x = ax - G
            row_h = face.get_height() // k
        active = state.warp_active
        if active is None:
            active = state.warp_label.strip().lower() not in ("1x", "1×", "1", "", "x1")
        warp = parts.warp_tag(state.warp_label, bool(active), k)
        ww = warp.get_width() // k
        surface.blit(warp, ((x - ww) * k, (y + off) * k))
        self._occ.append(pygame.Rect(x - ww, y + off, ww, warp.get_height() // k))
        if top_left is None:
            top_left = x - ww
        self._toast_corners = (self._tag_right + style.HUD_GAP, top_left - style.HUD_GAP)
        self._toast_lane = self._lane(*self._toast_corners)
        self._right_bottom = y + max(row_h, warp.get_height() // k)
        return self._right_bottom

    def _lane(self, lo: int, hi: int, extra: list[pygame.Rect] = ()) -> tuple[int, int]:
        """The toasts' lane between the corners, narrowed by any reserved rect in the toasts' band
        (the story's objectives under the world tag) and by ``extra`` (the title card), unless that
        would leave it too narrow."""
        stack = sum(t.surf.get_height() // self.k + style.HUD_GAP for t in self._toasts[:style.TOAST_MAX])
        band = pygame.Rect(0, self._toast_top, self.lw, max(stack - style.HUD_GAP, style.HUD_TOAST_H))
        nlo, nhi = lo, hi
        for r in list(self._reserved) + list(extra):
            if r.colliderect(band):
                if r.centerx < self.lw // 2:
                    nlo = max(nlo, r.right + style.HUD_GAP)
                else:
                    nhi = min(nhi, r.x - style.HUD_GAP)
        return (nlo, nhi) if nhi - nlo >= style.HUD_TOAST_MIN_W else (lo, hi)

    # --------------------------------------------------------------- key strip
    def _draw_hints(self, surface: pygame.Surface, state: HudState, off: int) -> pygame.Rect | None:
        """The key hints: a strip of instruction sheet riding on top of the bottom strip, right of
        the jar to the window's right edge, as many rows as it needs (style.HUD_KEYS_MAX_ROWS at
        most). It folds by sinking behind the strip, so draw it before the strip. Returns the
        logical rect it shows this frame (None when folded) and keeps its top in ``_keys_top``."""
        self._keys_top = None
        if self._hint_show <= 0.02 or not state.hints:
            return None
        k = self.k
        hints = tuple((str(h[0]), str(h[1])) for h in state.hints)
        x0 = self._frame.right + style.HUD_GAP if state.show_lantern else 0
        w = self.lw - x0
        sheet = parts.key_strip(hints, w, k)
        h = sheet.get_height() // k
        e = 1.0 - (1.0 - min(1.0, self._hint_show)) ** 3
        shown = int(round(e * h))
        if shown <= 0:
            return None
        top = self._strip.y - shown
        surface.blit(sheet, (x0 * k, (top + off) * k))
        self._keys_top = top
        return pygame.Rect(x0, top + off, w, shown)

    # ----------------------------------------------------------- landing ruler
    def _draw_ruler(self, surface: pygame.Surface, state: HudState, top: int, off: int) -> None:
        """The landing aid: the ship's height on a square-root ruler, a mark where a full
        braking burn must start (dashed: predicted), and the descent speed under the ground."""
        alt, vs = state.altitude, state.vertical_speed
        want = state.landing_aid
        if want is None:
            want = (alt is not None and vs is not None and alt < style.LANDING_AID_ALTITUDE
                    and vs < -style.LANDING_AID_MIN_DESCENT and state.situation not in ("landed", "crashed"))
        self._ruler_target = 1.0 if want else 0.0
        if self._ruler_show <= 0.02:
            return
        k, G, P = self.k, style.HUD_GAP, style.HUD_PAD
        lo, hi = style.HUD_RULER_H
        bottom = min(self._strip.y, self._strip.y if self._keys_top is None else self._keys_top) - G
        h = max(lo, min(hi, bottom - (top + G)))
        w = style.HUD_RULER_W
        e = 1.0 - (1.0 - min(1.0, self._ruler_show)) ** 3
        x = self.lw - style.HUD_EDGE - w + int(round((1.0 - e) * (w + style.HUD_EDGE))) + off
        y = bottom - h
        surface.blit(parts.ruler_face(h, self.labels["landing"], k), (x * k, y * k))
        self._occ.append(pygame.Rect(x, y, w, h))
        if alt is None or vs is None or self._ruler_show < 0.5:
            return
        rt, rb = parts.ruler_span(h)
        rt, rb = y + rt, y + rb
        descent = max(0.0, -vs)
        safe = max(0.1, state.safe_landing_speed)
        status = "good"
        if state.brake_decel is not None and state.brake_decel > 0.05:
            h_brake = brake_height(descent, safe, state.brake_decel)
            margin = alt - h_brake
            if margin < 0:
                status = "danger"
            elif margin < 0.35 * h_brake + 4.0 and descent > safe:
                status = "warn"
            by = parts.ruler_y(h_brake, rt, rb)
            if status == "good":
                kit.draw_line(surface, x + 2, by, x + w - 3, by, k, kit.role("ink"), dashed=True)
            else:
                band = kit.hazard_tape(w - 4, 3, k) if status == "warn" else kit.decal(w - 4, 3, k, kit.role("hot"), False, False)
                surface.blit(band, ((x + 2) * k, (by - 1) * k))
        elif descent > safe * 2.5:
            status = "danger"
        elif descent > safe:
            status = "warn"
        sy = parts.ruler_y(alt, rt, rb)
        kit.draw_line(surface, x + P + 2, sy, x + w - 3, sy, k, kit.role("ink"))
        m = kit.notch_mark("right", k, kit.role("ink"))
        surface.blit(m, ((x + 1) * k, (sy - 2) * k))
        fill, ink = {"good": (None, kit.role("ink")), "warn": (kit.role("hazard"), kit.role("ink")),
                     "danger": (kit.role("hot"), kit.role("paper"))}[status]
        bh = stencil.SMALL + 4
        box = kit.decal(w - 4, bh, k, fill, kit.role("ink") if fill else None)
        bx, byy = x + 2, y + h - P - bh + 2
        surface.blit(box, (bx * k, byy * k))
        kit.draw_stencil(surface, parts.fmt_small_speed(descent), bx + (w - 4) // 2, byy + 2, stencil.SMALL, k,
                         ink, align="center")


def brake_height(descent: float, safe: float, decel: float) -> float:
    """Height (metres) at which the landing aid says a full braking burn has to start.

    `descent` is the speed toward the ground, `safe` the touchdown speed the
    legs take and `decel` the deceleration available at full throttle (all
    positive). The physics is (v^2 - safe^2) / (2 * decel); on top of that goes
    the distance fallen in style.LANDING_AID_REACTION seconds, because nobody
    presses on the exact frame and the throttle takes a moment to open. Zero
    when the vessel is already slow enough to touch down. (Imported by hud.py.)
    """
    h = max(0.0, (descent * descent - safe * safe) / (2.0 * decel))
    if h > 0.0:
        h += descent * style.LANDING_AID_REACTION
    return h
