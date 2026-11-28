"""Shared UI building blocks: number formatting, panels, key caps, bars, buttons.

Restyled to Sprue and Decals: every piece here is now drawn by the kit
(``game/ui/kit.py``) on the pixel grid, at the current K, so every screen
that still calls these changes character with them. Panels are decals, key
caps are keys in a box, bars are hazard gauges, buttons are decals (LAUNCH is
the hot red one), dots and arrowheads are pixel shapes.

Everything that returns a Surface is baked once and cached; callers blit the
result every frame. Sizes and positions here are SCREEN pixels (the earlier
API); they are rounded down onto the grid. Panels come back with
``style.SHADOW_PAD`` transparent pixels on every side (kept so older layouts
line up), so blit them at ``(x - SHADOW_PAD, y - SHADOW_PAD)`` or use
``blit_panel``. New code should use ``kit`` directly, in logical pixels.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

import pygame

from game import theme
from game.ui import fonts, kit, stencil, style
from game.ui.draw import blank, disc_mask, paint, ring_mask, upscale

RGB = tuple[int, int, int]


# --------------------------------------------------------------------------
# Number formatting (pure functions; the HUD and builder share them)
# --------------------------------------------------------------------------
def group(n: float) -> str:
    """Integer with thousands separators: 12345.6 -> '12,346'."""
    return f"{int(round(n)):,}"


def fmt_distance(m: float | None) -> tuple[str, str]:
    """Metres -> (number, unit) with a stable number of characters."""
    if m is None or isinstance(m, float) and math.isnan(m):
        return ("--", "m")
    if math.isinf(m):
        return ("--", "km")
    a = abs(m)
    if a < 9999.5:
        return (group(m), "m")
    km = m / 1000.0
    if abs(km) < 999.95:
        return (f"{km:,.1f}", "km")
    if abs(km) < 99999.5:
        return (group(km), "km")
    return (f"{km / 1000.0:,.1f}", "Mm")


def fmt_speed(v: float | None) -> tuple[str, str]:
    """Metres per second -> (number, unit)."""
    if v is None or isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return ("--", "m/s")
    a = abs(v)
    if a < 999.95:
        return (f"{v:.1f}", "m/s")
    if a < 9999.5:
        return (group(v), "m/s")
    return (f"{v / 1000.0:,.2f}", "km/s")


def fmt_time(seconds: float | None) -> str:
    """Seconds -> 'MM:SS', 'H:MM:SS' or 'Nd HH:MM' for long spans."""
    if seconds is None or isinstance(seconds, float) and (math.isnan(seconds) or math.isinf(seconds)):
        return "--:--"
    s = int(max(0.0, seconds))
    if s < 3600:
        return f"{s // 60:02d}:{s % 60:02d}"
    if s < 86400:
        return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return f"{s // 86400}d {(s % 86400) // 3600:02d}:{(s % 3600) // 60:02d}"


def fmt_mass(kg: float | None) -> tuple[str, str]:
    """Kilograms -> (number, unit), switching to tonnes above 10,000 kg."""
    if kg is None:
        return ("--", "kg")
    if abs(kg) < 9999.5:
        return (group(kg), "kg")
    return (f"{kg / 1000.0:,.1f}", "t")


# --------------------------------------------------------------------------
# Panels: decals on the pixel grid
# --------------------------------------------------------------------------
def _k() -> int:
    return kit.current_k()


def _rgb(c) -> RGB | None:
    return None if c is None else (int(c[0]), int(c[1]), int(c[2]))


@lru_cache(maxsize=128)
def panel(w: int, h: int, radius: int, fill: tuple | None = None, edge: tuple | None = None,
          shadow: float = 0.30, sheen: float = 0.10) -> pygame.Surface:
    """A decal panel of inner size (w, h) screen pixels (rounded down to the
    pixel grid): flat opaque fill, 1 px edge, notched corners. The Surface is
    larger by SHADOW_PAD on every side (kept so older layouts still line up;
    nothing is drawn there). ``radius``, ``shadow`` and ``sheen`` are ignored.
    Cached: do not draw on the result, copy it first."""
    k = _k()
    pad = style.SHADOW_PAD
    out = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    out.blit(kit.decal(max(3, w // k), max(3, h // k), k, _rgb(fill), _rgb(edge)), (pad, pad))
    return out


def panel_copy(w: int, h: int, radius: int, **kw) -> pygame.Surface:
    """A private copy of a panel that the caller may draw text onto."""
    return panel(int(w), int(h), int(radius), **kw).copy()


def blit_panel(dest: pygame.Surface, surf: pygame.Surface, x: int, y: int) -> None:
    """Blit a baked panel so its inner rectangle starts at (x, y)."""
    dest.blit(surf, (x - style.SHADOW_PAD, y - style.SHADOW_PAD))


# --------------------------------------------------------------------------
# Small sprites
# --------------------------------------------------------------------------
def keycap(label: str, px: int = 11, min_w: int = 0) -> pygame.Surface:
    """A key in a box (kit.keycap) in ink, at the current K. ``px`` is ignored:
    the pixel face has one size."""
    k = _k()
    return kit.keycap(str(label), k, None, None, -(-int(min_w) // k))


@lru_cache(maxsize=64)
def dot(radius: float, color: RGB, glow: float = 0.0) -> pygame.Surface:
    """A small filled pixel dot, centred in its sprite. ``glow`` is ignored (no halos)."""
    k = _k()
    d = max(2, int(round(2 * radius / k)))
    s = blank(d, d)
    paint(s, disc_mask(d), color)
    return upscale(s, k)


@lru_cache(maxsize=64)
def ring_dot(radius: float, color: RGB, width: float = 1.5) -> pygame.Surface:
    """A small hollow pixel ring, centred in its sprite."""
    k = _k()
    d = max(4, int(round(2 * radius / k)))
    s = blank(d, d)
    paint(s, ring_mask(d, 1), color)
    return upscale(s, k)


@lru_cache(maxsize=64)
def triangle(size: int, color: RGB, direction: str = "up") -> pygame.Surface:
    """A small solid pixel wedge: direction is 'up', 'down', 'left' or 'right'."""
    k = _k()
    n = max(3, int(round(size / k)) | 1)          # odd, so the point is one pixel
    h = (n + 1) // 2
    s = blank(n, h)
    for i in range(h):
        s.fill(color, (i, h - 1 - i, n - 2 * i, 1))   # an "up" wedge: widest row at the bottom
    s = {"up": s, "down": pygame.transform.flip(s, False, True),
         "left": pygame.transform.rotate(s, 90), "right": pygame.transform.rotate(s, -90)}[direction]
    return upscale(s, k)


@lru_cache(maxsize=64)
def bar_track(w: int, h: int) -> pygame.Surface:
    """The empty gauge: ink frame, paper inside (kit.hazard_bar at zero)."""
    k = _k()
    return kit.hazard_bar(max(3, w // k), max(3, h // k), 0, k)


@lru_cache(maxsize=64)
def bar_fill(w: int, h: int, color: RGB) -> pygame.Surface:
    """The full gauge in a colour, striped with ink; blit a left slice of it for a level."""
    k = _k()
    lw = max(3, w // k)
    return kit.hazard_bar(lw, max(3, h // k), lw - 2, k, _rgb(color))


def draw_bar(dest: pygame.Surface, x: int, y: int, w: int, h: int, frac: float, color: RGB) -> None:
    """Draw a horizontal level gauge at (x, y), snapped to the pixel grid."""
    k = _k()
    kit.draw_hazard_bar(dest, x // k, y // k, max(3, w // k), max(3, h // k), frac, k, _rgb(color))


# --------------------------------------------------------------------------
# Buttons (used by the builder)
# --------------------------------------------------------------------------
# kind -> state -> (fill role, edge role, text role)
_BUTTON = {
    "normal": {"idle": ("decal", "decal_edge", "ink"), "hover": ("decal", "ink", "ink"),
               "down": ("decal_edge", "ink", "ink"), "disabled": ("decal", "decal_edge", "ink_soft")},
    "primary": {"idle": ("hot", "hot_dark", "paper"), "hover": ("hot", "ink", "paper"),
                "down": ("hot_dark", "ink", "paper"), "disabled": ("decal", "decal_edge", "ink_soft")},
}


@lru_cache(maxsize=256)
def button_face(w: int, h: int, label: str, kind: str = "normal", state: str = "idle",
                px: int = 13, toggled: bool = False, indicator: bool = False) -> pygame.Surface:
    """Bake one visual state of a button, as a decal on the pixel grid.

    kind: 'normal' (a decal), 'primary' (hot red: the one action that fires
    something, LAUNCH; its label in stencil capitals) or 'ghost' (text only,
    underlined on hover). state: 'idle', 'hover', 'down' or 'disabled'. A
    toggle with ``indicator`` carries a tick box; one without is inked in.
    ``px`` is ignored: the pixel face has one size.
    """
    k = _k()
    lw, lh = max(4, w // k), max(4, h // k)
    s = blank(lw, lh)
    if kind == "ghost":
        text_col = kit.role("ink_soft" if state == "disabled" else "ink")
        if state in ("hover", "down"):
            s.fill(text_col, (2, lh - 3, lw - 4, 1))
    else:
        fill, edge, ink = (kit.role(r) for r in _BUTTON["primary" if kind == "primary" else "normal"][state])
        if toggled and not indicator and kind != "primary" and state != "disabled":
            fill, ink = kit.role("ink"), kit.role("decal")
        s.blit(kit.decal(lw, lh, 1, fill, edge), (0, 0))
        text_col = ink
    big = kind == "primary" and all(c in stencil.CHARSET for c in label.upper())
    if big:
        t = stencil.render(label.upper(), stencil.SMALL, text_col)
        tw, ty = t.get_width(), (lh - stencil.SMALL) // 2
    else:
        t = kit.text(label, text_col)
        tw, ty = t.get_width() - 1, (lh - kit.CAP) // 2 - kit.CAP_TOP
    tx = (lw - tw) // 2
    if indicator and kind == "normal":
        box = kit.tickbox(bool(toggled), 1, text_col)
        gap = box.get_width() + 4
        tx = max(3, (lw - tw - gap) // 2) + gap
        s.blit(box, (tx - gap, (lh - box.get_height()) // 2))
    s.blit(t, (tx, ty))
    return upscale(s, k)


@dataclass
class Button:
    """A clickable rectangle with a baked face per state."""

    id: str
    rect: pygame.Rect
    label: str
    kind: str = "normal"
    px: int = 13
    enabled: bool = True
    toggled: bool = False
    payload: str | None = None
    indicator: bool = False          # draw a tick box (for toggles)
    hover: bool = field(default=False, repr=False)
    down: bool = field(default=False, repr=False)

    def draw(self, dest: pygame.Surface) -> None:
        if not self.enabled:
            state = "disabled"
        elif self.down and self.hover:
            state = "down"
        elif self.hover:
            state = "hover"
        else:
            state = "idle"
        face = button_face(self.rect.w, self.rect.h, self.label, self.kind, state, self.px, self.toggled, self.indicator)
        k = _k()
        dest.blit(face, (self.rect.x // k * k, self.rect.y // k * k + (k if state == "down" else 0)))


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------
def label(text: str, px: int, color: RGB | None = None) -> pygame.Surface:
    """A label: capitals in the pixel face, soft ink by default, no letter-spacing."""
    th = theme.ACTIVE
    return fonts.face("ui", px).text(text.upper(), color or th.ui_text_dim)


def blit_mid(dest: pygame.Surface, surf: pygame.Surface, face: fonts.Face, x: float, cy: float,
             align: str = "left") -> None:
    """Blit a text Surface so its capitals are vertically centred on cy,
    snapped to the face's pixel grid."""
    w = surf.get_width()
    if align == "right":
        x -= w
    elif align == "center":
        x -= w / 2
    n = max(1, getattr(face, "scale", 1))
    dest.blit(surf, (int(round(x / n)) * n, int(round((cy - face.mid) / n)) * n))


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float, overshoot: float = 1.2) -> float:
    """Ease out with a small overshoot; 0 -> 0, 1 -> 1."""
    t = max(0.0, min(1.0, t)) - 1.0
    return 1.0 + t * t * ((overshoot + 1.0) * t + overshoot)


def clear_caches() -> None:
    """Forget every baked sprite and string. Call after pointing
    ``theme.ACTIVE`` at another theme, then rebuild Hud / BuilderUI /
    ReportCard (they keep their own baked panels)."""
    for fn in (panel, dot, ring_dot, triangle, bar_track, bar_fill, button_face):
        fn.cache_clear()
    from game.ui import callouts               # (it imports kit, as this module does)
    callouts.clear_caches()
    kit.clear_caches()
    fonts.clear_caches()
