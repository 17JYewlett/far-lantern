"""The flight HUD, in Sprue and Decals, on the kit's pixel grid.

Layout (everything hugs an edge; the middle of the screen belongs to the world)::

    +----------------------------------------------------------------+
    | [(o) EARTH     ]          [ toasts ]           [T+    PAR 01:00]|
    | [ In flight AIR]                                [00:41          ]|
    | +-[T I T L E]-+                                [Round Earth BEST]|
    | +-------------+                                [>>1X][HIGH  LOW ]|
    |                                                          [ruler]|
    |  _1_ [A D] Steer  [W S] Throttle  [Z X] Full / off  [Space]      |
    | |   |[T] Steer help  [, .] Time  [M] Map  [R] Retry  [B] ...     |
    | |jar|12 ALTITUDE  13 SPEED  14 FUEL   15 THROTTLE  (o) 16 STEER |
    | |   |0084 m       005.1 m/s [////] 27% [///] 42%       HOLD     |
    +----------------------------------------------------------------+

The bottom decal strip carries the numbered readouts and the attitude
roundel; the lantern hangs in its sprue frame as part No. 1 at its left end.
For the first flights the key hints ride on top of it as a strip of
instruction sheet (one to three rows) and fold down behind it after liftoff.
The stencil clock decal top right is the loudest readout. The title card is
pressed onto the left edge under the world tag (or another edge, if the
vessel or its markers are there); toasts keep to the top edge, stepping
aside from the vessel and its markers. Nothing sits in the middle. Everything is laid
out in LOGICAL pixels (``game/ui/kit.py``: K screen pixels each) and drawn
with kit pieces, so the HUD has one pixel size and no antialiasing.

How it stays cheap: the strip, its labels and the dial face are baked once
into one Surface; the decals are cached by what they show; numbers are drawn
glyph by glyph from the stencil cache. The scene clears the UI surface, calls
``update(dt)`` once per frame and then ``draw(surface, state)``. The flame in
the jar is NOT drawn here: the scene draws it with GPU particles inside
``Hud.lantern_rect``; this module draws the frame, the glass and the wax.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game.ui import hud_parts as parts
from game.ui import kit, lantern, stencil, style
from game.ui.attitude import AttitudeRing
from game.ui.draw import blank, upscale
from game.ui.hud_draw import HudDrawMixin, brake_height  # noqa: F401  (public here, as before)
from game.ui.state import HudState

# Values that ease toward their targets (see style.NUMBER_EASE_RATE). HIGH and LOW are not eased: the same
# numbers are printed on the trajectory's markers, and the two must agree at every moment of a burn.
_EASED = ("altitude", "speed", "vertical_speed", "horizontal_speed", "fuel_frac", "throttle", "twr", "delta_v")


@dataclass
class _Toast:
    surf: pygame.Surface
    seconds: float
    age: float = 0.0
    y: float | None = None        # eased slot position (logical pixels from the stack top)
    key: tuple[str, str] = ("", "")     # (text, kind): a repeat of a live toast refreshes it instead of stacking
    lines: tuple[str, ...] = ()   # what it says, wrapped (a toast in the same moment joins these)
    kind: str = "info"
    keys: tuple[tuple[str, str], ...] = ()   # every (text, kind) it carries
    born: float = 0.0             # Hud._time when it arrived (waiting or not): toasts in one moment join

    @property
    def news(self) -> bool:
        """It carries news (style.TOAST_KEEP): while it waits, no newer toast takes its place."""
        return any(kind in style.TOAST_KEEP for _, kind in self.keys)


@dataclass
class _Cell:
    """One readout on the bottom strip (logical pixels)."""

    name: str
    x: int
    w: int


class Hud(HudDrawMixin):
    """Flight heads-up display. See the module docstring for the layout.

    Attributes:
        lantern_rect: SCREEN rectangle inside the jar where the scene draws the
            living flame (with ``space="screen"`` particles).
        size: the window size this HUD was laid out for.
        k: screen pixels per logical pixel; ``lw``, ``lh``: the logical canvas.
        reveal: 0..1; below 1 the pieces stand off their edges (the scene eases
            it in when arriving from the workshop). 1 = in place.
        aside: 0..1; above 0 every piece slides off its edge, all the way out
            at 1 (the scene raises it while the flight card takes the floor).
            Pieces move in whole logical pixels: no fade.
    """

    lantern_rect: pygame.Rect

    def __init__(self, size: tuple[int, int], labels: dict[str, str] | None = None) -> None:
        self.size = (int(size[0]), int(size[1]))
        self.k = kit.k_for(self.size)
        self.lw, self.lh = kit.logical_size(self.size, self.k)
        self.labels = dict(style.LABELS)
        if labels:
            self.labels.update(labels)
        self.reveal = 1.0
        self.aside = 0.0
        self._time = 0.0
        self._shown: dict[str, float | None] = {}
        self._target: dict[str, float | None] = {}
        self._toasts: list[_Toast] = []
        self._hint_show = 0.0
        self._hint_target = 1.0
        self._ruler_show = 0.0
        self._ruler_target = 0.0
        self._title_cache: dict[tuple, pygame.Surface] = {}
        self._occ: list[pygame.Rect] = []          # logical rects covered on the last draw (see occupied())
        self._reserved: list[pygame.Rect] = []     # logical rects another layer draws over the HUD (see reserve())
        self._clear: list[pygame.Rect] = []        # logical rects of the vessel, its markers and labels (keep_clear())
        self._clear_hard: list[pygame.Rect] = []   # ... the vessel and its markers only (the title keeps clear)
        self._toast_bottom = 0                      # logical bottom of the toast stack on the last draw
        self._toast_rects: list[pygame.Rect] = []  # where the toasts were on the last draw
        self._toast_cx: int | None = None          # the toasts' centre while they step aside from the vessel ...
        self._toast_for: _Toast | None = None      # ... for this toast (a new one starts in the middle again)
        self._toast_low = False                    # ... or it found no room up there and rests on the bottom strip
        self._title_rect: pygame.Rect | None = None
        self._title_side = "left"
        self._title_xy: tuple[int, int] | None = None   # where the showing title card was placed (None: none showing)
        self._keys_top: int | None = None          # logical top of the key strip on the last draw (None: folded)
        self._ring = AttitudeRing(self.k)
        self._layout()
        self._bake()

    # ------------------------------------------------------------------ layout
    def _head(self, name: str, label_key: str) -> tuple[str, str]:
        """(part number, label) for a strip readout; narrow canvases drop the number."""
        num = style.HUD_PARTS.get(name, "") if self.lw >= style.HUD_NUMBERS_MIN_W else ""
        return num, self.labels[label_key]

    def _head_w(self, name: str, label_key: str) -> int:
        num, label = self._head(name, label_key)
        return kit.text_width(f"{num} {label}" if num else label) - 1

    def _layout(self) -> None:
        W, H = self.lw, self.lh
        E = style.HUD_EDGE
        self._strip = pygame.Rect(0, H - style.HUD_STRIP_H, W, style.HUD_STRIP_H)
        self._frame, self._body, flame = lantern.layout(H)
        self._flame = flame
        self.lantern_rect = kit.rect_to_screen(flame, self.k)

        unit_m, unit_s = kit.text_width("km") - 1, kit.text_width("m/s") - 1
        sub_speed = 5 + 2 + stencil.width("00.0", stencil.SMALL) + 3 + unit_s
        pct = stencil.width("100%", stencil.SMALL)
        dial_text = max(self._head_w("attitude", "steer"), kit.text_width("PROGRADE") - 1)
        fixed = {
            "altitude": max(self._head_w("altitude", "altitude"),
                            stencil.width("0000", stencil.MEDIUM) + kit.UNIT_GAP + unit_m, sub_speed),
            "speed": max(self._head_w("speed", "speed"),
                         stencil.width("000.0", stencil.MEDIUM) + kit.UNIT_GAP + unit_s, sub_speed),
            "attitude": style.HUD_DIAL_D + 4 + dial_text,
        }
        subs = {"fuel": 7 + 2 + stencil.width("0000", stencil.SMALL) + 3 + unit_s,
                "throttle": kit.text_width(self.labels["twr"]) - 1 + 3 + stencil.width("00.0", stencil.SMALL)}
        x0 = self._frame.right + 6
        x1 = W - E - 2
        avail = x1 - x0
        names = ("altitude", "speed", "fuel", "throttle", "attitude")

        def widths(bar: int) -> dict[str, int]:
            out = dict(fixed)
            for n in ("fuel", "throttle"):
                out[n] = max(self._head_w(n, n), bar + 3 + pct, subs[n])
            return out

        lo, hi = style.HUD_BAR_W
        bar = lo
        w = widths(bar)
        slack = avail - sum(w.values()) - (len(names) - 1) * style.HUD_CELL_GAP_MIN
        if slack > 0:
            bar = min(hi, lo + slack // 4)
            w = widths(bar)
        self._bar_w = bar
        gap = max(4, (avail - sum(w.values())) // (len(names) - 1))
        cells, x = {}, x0
        for n in names:
            cells[n] = _Cell(n, x, w[n])
            x += w[n] + gap
        cells["attitude"].x = x1 - w["attitude"]            # the roundel closes the strip at the right
        self._cells = cells
        self._dial_xy = (cells["attitude"].x, self._strip.y + (style.HUD_STRIP_H - style.HUD_DIAL_D) // 2)
        # registration crosses on the strip's top edge, midway between neighbouring readouts
        self._crosses = tuple((cells[a].x + cells[a].w + cells[b].x) // 2 for a, b in zip(names, names[1:]))

        self._tag_xy = (E, E)
        self._tag_bottom = H // 2                 # (until the first draw measures them: far enough to step aside)
        self._right_bottom = H // 2
        self._toast_top = E
        # toasts sit between the world tag and the clock; the draw keeps these up to date
        self._toast_lane = (min(W // 3, 150), W - max(W // 5, 100))
        self._toast_corners = self._toast_lane

    # -------------------------------------------------------------------- bake
    def _bake(self) -> None:
        """The strip with its labels, crosses and the dial face, as one Surface."""
        k, s = self.k, self._strip
        rows = style.HUD_STRIP_ROWS
        layer = blank(self.lw, s.h + kit.STRIP_OVER)
        layer.blit(kit.strip(self.lw, s.h, 1, self._crosses), (0, 0))
        oy = kit.STRIP_OVER
        for n, key in (("altitude", "altitude"), ("speed", "speed"), ("fuel", "fuel"), ("throttle", "throttle")):
            num, label = self._head(n, key)
            layer.blit(kit.readout_head(num, label, 1), (self._cells[n].x, oy + rows[0] - kit.CAP_TOP))
        c = self._cells["attitude"]
        num, label = self._head("attitude", "steer")
        tx = c.x + style.HUD_DIAL_D + 4
        layer.blit(kit.readout_head(num, label, 1), (tx, oy + rows[0] - kit.CAP_TOP))
        ink_soft = kit.role("ink_soft")
        fx = self._cells["fuel"].x
        layer.blit(parts.delta_glyph(1, ink_soft), (fx, oy + rows[2]))
        layer.blit(kit.text("v", ink_soft), (fx + 7, oy + rows[2] - kit.CAP_TOP))
        layer.blit(kit.text(self.labels["twr"], ink_soft), (self._cells["throttle"].x, oy + rows[2] - kit.CAP_TOP))
        self._strip_bare = upscale(layer, k)
        glass = self._body.inflate(-2, -2).move(0, oy - s.y)      # the jar's glass: the flame shows through it
        layer.fill((0, 0, 0, 0), glass)
        self._strip_surf = upscale(layer, k)
        self._dial_face = self._ring.face()
        self._jar_surf = lantern.bake_jar(k)
        self._dv_x = fx + 7 + kit.text_width("v") + 2
        self._twr_x = self._cells["throttle"].x + kit.text_width(self.labels["twr"]) - 1 + 3
        self._sas_x = tx

    def _title(self, text: str, sub: str) -> pygame.Surface:
        """The title card (without its letters), cached by (text, sub)."""
        key = (text, sub)
        hit = self._title_cache.get(key)
        if hit is not None:
            return hit
        surf = parts.title_card(text, sub, self.k)
        if len(self._title_cache) > 4:
            self._title_cache.clear()
        self._title_cache[key] = surf
        return surf

    # ------------------------------------------------------------------ public
    def toast(self, text: str, kind: str = "info", seconds: float = 3.0) -> None:
        """Show a short message at top centre, pressed on like a decal. kind is one
        of "info", "good", "warn", "danger", "discovery" (see style.TOAST_KINDS).

        One toast at a time (style.TOAST_MAX). A newer one waits its turn, and the
        one up peels off early, once it has been up style.TOAST_MIN_READ_S (2.5 s)
        or its own time is up. Toasts with news (style.TOAST_KEEP: good, discovery,
        danger) wait their turn however many come after them, so a world waking or
        a goal made is always read; a plain note (info, warn) waiting gives its
        place to any newer toast. At most style.TOAST_QUEUE wait (plain ones go
        first). Toasts that arrive in the same moment (within style.TOAST_JOIN_S of
        the first one's arrival, up or waiting) join into one decal, so a world
        waking and the count of worlds awake read as one note; when they do not fit
        (style.HUD_TOAST_MAX_LINES) they wait in turn, and never push each other
        out. The same text and kind as a toast that is still up (and not yet
        peeling off) restarts that toast's clock instead of adding a second copy;
        while others wait behind it, a repeat of the one up changes nothing."""
        key = (str(text), kind)
        seconds = max(0.5, float(seconds))
        for i, old in enumerate(self._toasts):
            if key in old.keys and i < style.TOAST_MAX < len(self._toasts):
                return                                      # up already, and others wait: it does not hold them
            if key in old.keys and old.age < old.seconds - style.TOAST_OUT:
                old.age = min(old.age, style.TOAST_IN)      # it stays where it is: only its clock restarts
                old.seconds = seconds
                return
        kind = kind if kind in style.TOAST_KINDS else "info"
        last = self._toasts[-1] if self._toasts else None
        joining = last is not None and self._time - last.born <= style.TOAST_JOIN_S
        lines = parts.toast_lines(str(text), self._toast_text_w(last.kind if joining else kind))
        if joining and len(last.lines) + len(lines) <= style.HUD_TOAST_MAX_LINES:
            last.lines = last.lines + lines             # the same moment: one decal says both
            last.keys = last.keys + (key,)
            last.surf = parts.toast_decal(last.lines, last.kind, self.k)
            last.seconds = max(last.seconds, seconds)
            return
        new = _Toast(surf=parts.toast_decal(lines, kind, self.k), seconds=seconds, key=key, lines=lines,
                     kind=kind, keys=(key,), born=self._time)
        up, waiting = self._toasts[:style.TOAST_MAX], self._toasts[style.TOAST_MAX:]
        # a plain note waiting gives way to this newer toast; news, and toasts of this same moment, keep their turn
        waiting = [t for t in waiting if t.news or self._time - t.born <= style.TOAST_JOIN_S] + [new]
        while len(waiting) > style.TOAST_QUEUE:                 # too many waiting: a plain one goes first
            del waiting[next((i for i, t in enumerate(waiting) if not t.news), 0)]
        self._toasts = up + waiting
        self._hurry()

    def _hurry(self) -> None:
        """While a toast waits, the one up leaves early, peeling off before the next presses on, but not
        before it has been read (style.TOAST_MIN_READ_S): a world waking is not wiped by the split timed on
        that landing. A toast never gains time from this."""
        if len(self._toasts) > style.TOAST_MAX:
            for old in self._toasts[:style.TOAST_MAX]:
                old.seconds = min(old.seconds, max(old.age, style.TOAST_MIN_READ_S) + style.TOAST_OUT)

    def _toast_text_w(self, kind: str) -> int:
        """Logical width a toast's text may wrap to, between the corners (and anything reserved)."""
        lo, hi = self._toast_lane
        width = max(120, min(style.HUD_TOAST_MAX_W, hi - lo - 2 * style.HUD_GAP))
        return width - 2 * style.HUD_PAD - 2 - (kit.TICK + 4 if kind != "info" else 0)

    def keep_clear(self, rects: list[pygame.Rect], labels: list[pygame.Rect] = ()) -> None:
        """SCREEN rects of what the player is watching on the world: ``rects`` the vessel and its
        trajectory's markers, ``labels`` the markers' labels. Toasts slide along the top edge out of
        the way of both (wrapping narrower if they must); the title card picks an edge clear of
        ``rects`` (the labels step round it by themselves). Replaces the previous set; call every
        frame before ``draw``."""
        k = self.k

        def logical(rs) -> list[pygame.Rect]:
            out = []
            for r in rs:
                r = pygame.Rect(r)
                if r.w <= 0 or r.h <= 0:
                    continue
                x0, y0 = r.x // k, r.y // k
                x1, y1 = -(-r.right // k), -(-r.bottom // k)
                out.append(pygame.Rect(x0, y0, x1 - x0, y1 - y0).inflate(2 * style.HUD_CLEAR_PAD,
                                                                          2 * style.HUD_CLEAR_PAD))
            return out

        self._clear_hard = logical(rects)
        self._clear = self._clear_hard + logical(labels)

    def reserve(self, rects: list[pygame.Rect]) -> None:
        """LOGICAL rects that another layer draws over the HUD's layer (the story's objectives and
        radio strip). Toasts keep clear of them and ``occupied()`` includes them, so labels on
        the world step out of their way. Replaces the previous reservation; call every frame."""
        self._reserved = [pygame.Rect(r) for r in rects if r.w > 0 and r.h > 0]

    def update(self, dt: float) -> None:
        """Advance easing, slides and toasts by dt real seconds."""
        dt = max(0.0, min(0.25, float(dt)))
        self._time += dt
        k = 1.0 - math.exp(-style.NUMBER_EASE_RATE * dt)
        shown, target = self._shown, self._target
        for name in _EASED:
            tv = target.get(name)
            sv = shown.get(name)
            if tv is None or sv is None or not math.isfinite(tv) or not math.isfinite(sv):
                shown[name] = tv
            else:
                shown[name] = sv + (tv - sv) * k
        ks = 1.0 - math.exp(-style.HUD_SLIDE_RATE * dt)
        self._hint_show += (self._hint_target - self._hint_show) * ks
        self._ruler_show += (self._ruler_target - self._ruler_show) * ks
        if self._toasts:
            slot = 0.0
            kt = 1.0 - math.exp(-14.0 * dt)
            for t in self._toasts[:style.TOAST_MAX]:      # the rest wait their turn (age 0)
                t.age += dt
                if t.y is None:
                    t.y = slot
                t.y += (slot - t.y) * kt
                slot += t.surf.get_height() // self.k + style.HUD_GAP
            self._toasts = [t for t in self._toasts if t.age < t.seconds]
            self._hurry()                                 # the next one up leaves once read, if others wait

    def clear_toasts(self) -> None:
        """Drop every toast immediately (for scene changes)."""
        self._toasts.clear()

    def snap(self) -> None:
        """Make the eased numbers jump to their targets on the next draw (use
        after teleporting the vessel, e.g. a screenshot preset)."""
        self._shown.clear()

    def occupied(self) -> list[pygame.Rect]:
        """SCREEN rectangles the HUD covered on its last draw (strip, jar, decals, key strip,
        ruler, title card, toasts) and those reserved by another layer, so labels on the world
        can step out of their way."""
        k = self.k
        return [kit.rect_to_screen(r, k) for r in self._occ + self._reserved]

    def prime_title(self, text: str, sub: str = "") -> None:
        """Bake a big title ahead of time, so showing it later does not hitch.
        Touches nothing else: the readouts keep their values."""
        self._title(text, sub)

    # -------------------------------------------------------------------- draw
    def draw(self, surface: pygame.Surface, state: HudState) -> None:
        """Draw the whole HUD onto a cleared straight-alpha surface."""
        target, shown = self._target, self._shown
        for name in _EASED:
            v = getattr(state, name)
            target[name] = v
            if name not in shown or shown[name] is None or v is None:
                shown[name] = v
        self._hint_target = 1.0 if (state.show_hints and state.hints) else 0.0
        e = 1.0 - (1.0 - max(0.0, min(1.0, self.reveal))) ** 3
        off = int(round((1.0 - e) * style.HUD_INTRO_PX))
        a = max(0.0, min(1.0, self.aside))
        if a >= 1.0:                                  # stepped right off the edges: nothing on screen
            self._occ = []
            self._title_xy = None
            self._keys_top = None
            return
        ea = 1.0 - (1.0 - a) ** 3
        down, up = self._aside_reach(state)           # just far enough for the pieces on each edge to leave it
        down, up = int(round(ea * down)), int(round(ea * up))
        self._occ = [pygame.Rect(0, self._strip.y - kit.STRIP_OVER, self.lw, self._strip.h + kit.STRIP_OVER)]
        if state.show_lantern:
            self._occ.append(self._frame.copy())
        keys = self._draw_hints(surface, state, off + down)     # under the strip: it folds down behind it
        self._draw_strip(surface, state, off + down, down)
        self._draw_tag(surface, state, -off - up)
        bottom = self._draw_right(surface, state, -off - up)
        if keys is not None:
            self._occ.append(keys)
        self._draw_ruler(surface, state, bottom, off + down)
        self._place_title(state)                      # before the toasts: they keep out of its way
        self._draw_toasts(surface, -off - up)
        self._draw_title(surface, state, ea)

    def _aside_reach(self, state: HudState) -> tuple[int, int]:
        """(down, up): logical pixels the bottom pieces (strip, key strip, jar) and the top pieces
        (world tag, clock column, toasts) travel to be wholly off their edges (the ruler rides
        right with the bottom ones, the title card slides off its own edge)."""
        keys_h = 0 if self._keys_top is None else self._strip.y - self._keys_top
        low = min(self._strip.y - kit.STRIP_OVER - 1, self._strip.y - keys_h,
                  self._frame.top if state.show_lantern else self.lh)
        stack = sum(t.surf.get_height() // self.k + style.HUD_GAP for t in self._toasts[:style.TOAST_MAX])
        high = max(self._tag_bottom, self._right_bottom, self._toast_top + stack + style.HUD_TOAST_DROP)
        down = max(self.lh - low, style.HUD_RULER_W + style.HUD_EDGE) + 1
        return down, high + 1
