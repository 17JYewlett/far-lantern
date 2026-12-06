"""Where the flight HUD's toasts and title card go, and drawing them.

A mixin for ``Hud`` (through ``HudDrawMixin``). Everything is in LOGICAL pixels.
The middle of the frame belongs to the world, so:

* toasts keep to the top edge, between the world tag and the clock column; when a
  toast comes up it takes the stretch of that lane nearest the middle that is clear
  of the vessel, its markers and their labels (``Hud.keep_clear``), wrapping its
  words narrower if it must, and with no room up there it rests on the bottom strip
  (or the key strip). After that it stays put unless the vessel or a marker runs
  into it, so it never hops about;
* the title card is pressed onto an edge, chosen when it starts: the left edge
  under the world tag, else the right edge under the clock column, else the left
  edge above the bottom strip, whichever is clear of the vessel and its markers, the
  HUD's pieces, the panels another layer draws over the HUD (``Hud.reserve``: a
  story's objectives and radio strip), what it must never cover (``keep_title_off``:
  the volcano it announces) and the toasts. With none clear, the first
  clear of the HUD's pieces and those panels (a marker may pass under it), then one
  slid along its edge past them. It is placed again only if a panel runs into it (a
  longer radio line), along its own edge first. Its letters still arrive one by one.
"""
from __future__ import annotations

import math

import pygame

from game.ui import kit, stencil, style
from game.ui import hud_parts as parts
from game.ui.state import HudState


class HudPlaceMixin:
    """Toasts and the title card for ``Hud``. Expects the attributes ``Hud.__init__``,
    ``Hud._layout`` and the strip/tag/column draws of ``HudDrawMixin`` set."""

    # ------------------------------------------------------------------ toasts
    def _free_spans(self, lo: int, hi: int, blocks: list[pygame.Rect]) -> list[tuple[int, int]]:
        """The stretches of [lo, hi] that no rect in ``blocks`` covers (x only)."""
        spans = [(lo, hi)]
        for r in sorted(blocks, key=lambda r: r.x):
            nxt = []
            for a, b in spans:
                if r.right <= a or r.x >= b:
                    nxt.append((a, b))
                    continue
                if r.x > a:
                    nxt.append((a, r.x))
                if r.right < b:
                    nxt.append((r.right, b))
            spans = nxt
        return [(a, b) for a, b in spans if b > a]

    def _rewrap(self, t, room: int) -> None:
        """Wrap a toast's words to fit ``room`` logical pixels wide (decal and all)."""
        tw = room - 2 * style.HUD_PAD - 2 - (kit.TICK + 4 if t.kind != "info" else 0)
        lines: tuple[str, ...] = ()
        for text, _kind in t.keys:
            lines += parts.toast_lines(text, tw)
        if lines != t.lines:
            t.lines = lines
            t.surf = parts.toast_decal(lines, t.kind, self.k)

    def _toast_spot(self, shown: list, lo: int, hi: int) -> tuple[int, int | None]:
        """Where the toasts go: (centre x, bottom y or None for the top edge). Chosen when a toast
        comes up: on the top edge, clear of the vessel, its markers and their labels
        (``keep_clear``), in the stretch of the lane nearest the middle, wrapping the words
        narrower if they must; with no stretch wide enough, just above the bottom strip (or the
        key strip). After that the toast stays put unless the vessel or a marker runs into it
        (the labels step round it by themselves), so it never hops about."""
        k, G = self.k, style.HUD_GAP
        cx = (lo + hi) // 2 if hi - lo < self.lw // 2 + 40 else self.lw // 2
        stack = sum(t.surf.get_height() // k + G for t in shown) - G
        band = pygame.Rect(0, self._toast_top - style.HUD_TOAST_DROP, self.lw, stack + style.HUD_TOAST_DROP)
        widest = max(t.surf.get_width() // k for t in shown)
        bottom = min(self._strip.y, self._strip.y if self._keys_top is None else self._keys_top) - G
        low = pygame.Rect(self.lw // 2 - widest // 2, bottom - stack, widest, stack)

        def fits(c: int, w: int, spans: list[tuple[int, int]]) -> bool:
            return any(a <= c - w // 2 and c + (w - w // 2) <= b for a, b in spans)

        if self._toast_for is not shown[0]:           # a new toast up: choose its place afresh
            self._toast_for, self._toast_cx, self._toast_low = shown[0], None, False
        hard = self._free_spans(lo, hi, [r for r in self._clear_hard if r.colliderect(band)])
        if self._toast_cx is not None and fits(self._toast_cx, widest, hard):
            return self._toast_cx, None
        if self._toast_low and low.collidelist(self._clear_hard + self._reserved) < 0:
            return self.lw // 2, bottom
        blocks = [r for r in self._clear if r.colliderect(band)]
        spans = self._free_spans(lo, hi, blocks)
        roomy = [(a, b) for a, b in spans if b - a >= widest]
        if not roomy:                                   # nowhere wide enough: wrap narrower to the widest stretch
            a, b = max(spans, key=lambda s: s[1] - s[0], default=(lo, lo))
            if b - a >= style.HUD_TOAST_MIN_W:
                for t in shown:
                    if t.surf.get_width() // k > b - a:
                        self._rewrap(t, b - a)
                widest = max(t.surf.get_width() // k for t in shown)
                roomy = [(a, b) for a, b in spans if b - a >= widest]
        if roomy:
            best = None
            for a, b in roomy:
                c = max(a + widest // 2, min(cx, b - (widest - widest // 2)))
                if best is None or abs(c - cx) < abs(best - cx):
                    best = c
            self._toast_cx = best
            return best, None
        # no room on the top edge: just above the bottom strip (and the key strip), in the middle
        self._toast_cx = None
        low = pygame.Rect(self.lw // 2 - widest // 2, bottom - stack, widest, stack)
        self._toast_low = low.collidelist(self._clear + self._reserved) < 0
        return (self.lw // 2, bottom) if self._toast_low else (cx, None)

    def _draw_toasts(self, surface: pygame.Surface, off: int) -> None:
        self._toast_bottom = 0
        self._toast_rects = []
        if not self._toasts:
            self._toast_cx = self._toast_for = None
            self._toast_low = False
            return
        k = self.k
        title = [self._title_rect] if self._title_rect is not None else []
        lo, hi = self._lane(*self._toast_corners, extra=title)
        shown = self._toasts[:style.TOAST_MAX]          # the rest wait for the one before to peel off
        cx, bottom = self._toast_spot(shown, lo, hi)
        if bottom is None:
            for t in shown:                             # a toast wrapped for a wider lane still keeps to this one
                w = t.surf.get_width() // k
                cx = max(lo + w // 2, min(cx, hi - (w - w // 2)))
            top = self._toast_top + off
        else:
            stack = sum(t.surf.get_height() // k + style.HUD_GAP for t in shown) - style.HUD_GAP
            top = bottom - stack - off
        for t in shown:
            w, h = t.surf.get_width() // k, t.surf.get_height() // k
            y = top + int(round(t.y or 0.0))
            if t.age < style.TOAST_IN * 0.5:
                y -= style.HUD_TOAST_DROP                # pressed on: it drops into place
            left = t.seconds - t.age
            surf = t.surf
            if left < style.TOAST_OUT:                   # peeled off from the bottom up
                rows = max(1, int(h * max(0.0, left) / style.TOAST_OUT))
                surf = surf.subsurface((0, 0, w * k, rows * k))
            surface.blit(surf, ((cx - w // 2) * k, y * k))
            rect = pygame.Rect(cx - w // 2, y, w, h)
            self._occ.append(rect)
            self._toast_rects.append(rect)
            self._toast_bottom = max(self._toast_bottom, y + h)

    # ------------------------------------------------------------------- title
    def keep_title_off(self, rects: list[pygame.Rect]) -> None:
        """LOGICAL rects the title card must never cover: what it announces (Marmalade erupting, from
        game/scenes/eruption_flight.py). It is placed clear of them as of a reserved panel, and placed again
        (along its own edge first) if one runs into it; toasts and labels are not told. Replaces the
        previous set; call every frame (an empty list when there is nothing to keep clear)."""
        self._title_off = [pygame.Rect(r) for r in rects if r.w > 0 and r.h > 0]

    def _title_panels(self) -> list[pygame.Rect]:
        """What the title card keeps clear of like a panel: the reserved panels and ``keep_title_off``'s rects."""
        return list(self._reserved) + list(getattr(self, "_title_off", ()))

    def _place_title(self, state: HudState) -> None:
        """Where the title card goes, chosen when it starts: pressed onto the left edge under the world
        tag; if the vessel, its markers, a reserved panel or a toast is there, onto the right edge under
        the clock column, then the left edge above the bottom strip (``_title_spot``). Never the middle
        of the frame, and never under a panel another layer draws over the HUD (``reserve``): it stays
        put unless one of those runs into it (a radio line grows), and then it is placed again. Adds its
        rect to the occupied list (labels and toasts keep clear)."""
        self._title_rect = None
        if state.title_alpha <= 0.05 or not state.title_text:
            self._title_xy = None
            return
        k = self.k
        card = self._title(state.title_text, state.title_sub)
        cw, ch = card.get_width() // k, card.get_height() // k
        keep = None
        if self._title_xy is not None and pygame.Rect(*self._title_xy, cw, ch).collidelist(self._title_panels()) >= 0:
            keep = (self._title_side, *self._title_xy)    # a panel ran into it: along its own edge first
        if self._title_xy is None or keep is not None:
            side, x, y = self._title_spot(state, cw, ch, keep)
            self._title_xy = (x, y)
            self._title_side = side
        x, y = self._title_xy
        self._title_rect = pygame.Rect(x, y, cw, ch)
        self._occ.append(self._title_rect)

    def _title_spot(self, state: HudState, cw: int, ch: int,
                    keep: tuple[str, int, int] | None = None) -> tuple[str, int, int]:
        """(side, x, y) for a title card cw x ch: the first of the three edge spots clear of everything
        (the HUD's pieces, the reserved panels, the vessel and its markers, the toasts); else the first
        clear of the HUD's pieces and the reserved panels only (a marker may pass under it, and the toasts
        step round it); else a spot slid along its edge past the HUD's pieces and the panels in its way;
        else the spot (slid or not) that the reserved panels cover least, then the HUD's pieces (the card
        is drawn over those: the landing ruler, say, which leaves once the fall stops). `keep`: the spot
        it stands at now, which a panel has run into: slid along its own edge first, if that clears it."""
        E, G = style.HUD_EDGE, style.HUD_GAP
        m = kit.CROSS_ARM + 2                         # the crosses stand just off the decal's corners
        bottom = min(self._strip.y, self._frame.top if state.show_lantern else self._strip.y,
                     self._strip.y if self._keys_top is None else self._keys_top)
        inset = 2 - m                                 # the decal 2 px in from the edge: its crosses on the edge
        spots = [("left", E + inset, self._tag_bottom + G + 1),
                 ("right", self.lw - E - cw - inset, self._right_bottom + G + 1),
                 ("left", E + inset, bottom - G - ch - inset)]
        window = pygame.Rect(0, 0, self.lw, self.lh)
        centre = (self.lw // 2, self.lh // 2)
        hud = self._occ[1:]                           # the HUD's own pieces (the bottom strip is under every spot)
        panels = self._title_panels()
        soft = self._clear_hard + list(self._toast_rects)

        def clear(r: pygame.Rect, avoid: list[pygame.Rect]) -> bool:
            return window.contains(r) and not r.collidepoint(centre) and r.collidelist(avoid) < 0

        def rect(spot) -> pygame.Rect:
            return pygame.Rect(spot[1], spot[2], cw, ch)

        def slid(spot, blocks: list[pygame.Rect], top: int, low: int):
            """The spot moved along its edge (down from a spot in the top half, up from one in the bottom
            half) until it is clear of `blocks`, or None when it runs out of edge first."""
            r = rect(spot)
            down = r.centery < self.lh // 2
            for _ in range(8):
                hits = [b for b in blocks if b.colliderect(r)]
                if not hits:
                    return (spot[0], r.x, r.y)
                if down:
                    r.y = max(b.bottom for b in hits) + G
                else:
                    r.bottom = min(b.top for b in hits) - G
                if r.y < top or r.bottom > low:
                    return None
            return None

        top = min(self._tag_bottom, self._right_bottom) + G + 1
        if keep is not None:
            along = slid(keep, hud + panels, top, bottom - G)
            if along is not None and clear(rect(along), hud + panels):
                return along
        for avoid in (hud + panels + soft, hud + panels):
            for spot in spots:
                if clear(rect(spot), avoid):
                    return spot
        moved = [slid(spot, hud + panels, top, bottom - G) for spot in spots]
        moved = [s for s in moved if s is not None]
        for avoid in (hud + panels + soft, hud + panels):
            for spot in moved:
                if clear(rect(spot), avoid):
                    return spot
        past = [slid(spot, panels, top, bottom - G) for spot in spots]     # over the HUD's pieces, if it must
        candidates = [s for s in spots + moved + past if s is not None and window.contains(rect(s))
                      and not rect(s).collidepoint(centre)] or spots

        def covered(spot) -> tuple[int, int]:
            r = rect(spot)
            area = [sum(r.clip(b).w * r.clip(b).h for b in blocks) for blocks in (panels, hud)]
            return area[0], area[1]
        return min(candidates, key=covered)

    def _draw_title(self, surface: pygame.Surface, state: HudState, ea: float = 0.0) -> None:
        """The title card where ``_place_title`` put it: the decal and its crosses, then the letters
        pressed on one by one as title_alpha rises (and lifted off again as it falls). ``ea`` (0..1)
        slides it off its edge."""
        if self._title_xy is None or state.title_alpha <= 0.05 or not state.title_text:
            return
        k = self.k
        text = state.title_text.upper()
        card = self._title(state.title_text, state.title_sub)
        m = kit.CROSS_ARM + 2
        cw = card.get_width() // k
        x0, y0 = self._title_xy
        if ea > 0.0:
            x0 = x0 - int(round(ea * (x0 + cw))) if self._title_side == "left" else \
                x0 + int(round(ea * (self.lw - x0)))
        surface.blit(card, (x0 * k, y0 * k))
        n = int(math.ceil(len(text) * min(1.0, state.title_alpha * 1.25)))
        if n > 0:
            px, py = style.HUD_TITLE_PAD
            w = cw - 2 * m
            tx = x0 + m + (w - stencil.width(text, stencil.LARGE)) // 2
            kit.draw_stencil(surface, text[:n], tx, y0 + m + py, stencil.LARGE, k, kit.role("ink"))

