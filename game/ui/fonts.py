"""Fonts: the bundled pixel face, cached text, the digit atlas.

Type is Jersey 10 (``assets/fonts/Jersey10-Regular.ttf``, SIL Open Font
License), a pixel face with one native size: capitals are 10 font pixels tall,
lower case 8, descenders 2. It is rendered at that size with antialiasing off
and scaled up by a whole number with nearest-neighbour, so every glyph sits on
the interface's pixel grid (``game/ui/kit.py``: K screen pixels per logical
pixel, 2 at 1280x720, 3 at 1920x1080).

Two ways in:

    fonts.pixel_face(k)        # the face at scale k: one font pixel = k screen pixels (k=1 to bake logical surfaces)
    fonts.face("ui", 14)       # the earlier API: a size in screen pixels at 720p, snapped to the
                               # nearest whole multiple of K (every size below about 40 px is 1 x K)

Every Surface a Face returns has the same height (``face.height``) with the
baseline at ``face.ascent`` and the tops of the capitals at ``face.cap_top``.
``face.mid`` is the visual middle of the capitals, for centring on a line.

The font file is found from the theme's chains (``theme.ACTIVE.fonts_ui``...):
the first entry that is an existing font file or a system font wins. If the
bundled file is missing, the system chains are used (antialiased, not pixel)
and one warning is printed.
"""
from __future__ import annotations

import math
import warnings
from collections import OrderedDict
from pathlib import Path

from game import paths

import pygame

from game import config, theme

try:  # pragma: no cover - depends on how pygame was built
    import pygame.freetype as _ft
except Exception:  # noqa: BLE001
    _ft = None

Color = tuple[int, int, int]

ROOT = paths.bundle_root()        # the project folder, or the PyInstaller bundle (game/paths.py)

# Jersey 10's grid: 1400 units per em, 75 units per font pixel.
NATIVE_SIZE = 1400 / 75       # freetype size at which one font pixel is one pixel
CAP = 10                      # capital height, font pixels
X_HEIGHT = 8
ASCENT = 12                   # baseline from the top of the line box (2 px over the capitals for accents)
DESCENT = 3
LEGACY_CAP = 0.7              # cap height per px of size of the system faces the old ``face(role, px)`` sizes assumed

_ROLE_ATTR = {"ui": "fonts_ui", "display": "fonts_display", "mono": "fonts_mono"}
_TEXT_CACHE_MAX = 900
_text_cache: "OrderedDict[tuple, pygame.Surface]" = OrderedDict()
_face_cache: dict[tuple, "Face"] = {}
_resolve_cache: dict[tuple, tuple] = {}
_ui_k: int | None = None
_warned = False


def _ensure_init() -> None:
    if not pygame.font.get_init():
        pygame.font.init()
    if _ft is not None and not _ft.get_init():
        _ft.init()


# --------------------------------------------------------------------------
# The UI scale
# --------------------------------------------------------------------------
def set_ui_scale(k: int | None) -> None:
    """Screen pixels per logical pixel for ``face(role, px)``; None = work it out again."""
    global _ui_k
    _ui_k = None if k is None else max(1, int(k))


def ui_scale() -> int:
    """The current K: set by ``kit.set_window``, else from the open window, else ``config.WINDOW_SIZE``."""
    if _ui_k is not None:
        return _ui_k
    from game.ui import kit      # kit imports this module; import late
    size = config.WINDOW_SIZE
    try:
        surf = pygame.display.get_surface() if pygame.display.get_init() else None
        if surf is not None and surf.get_height() >= 200:
            size = surf.get_size()
    except Exception:  # noqa: BLE001
        pass
    return kit.k_for(size)


# --------------------------------------------------------------------------
# Finding the font
# --------------------------------------------------------------------------
def _resolve(role: str) -> tuple[str, str | None]:
    """("pixel", path) for a font file, ("system", path_or_None) otherwise."""
    key = (role, theme.ACTIVE.name)
    hit = _resolve_cache.get(key)
    if hit is not None:
        return hit
    _ensure_init()
    chain = getattr(theme.ACTIVE, _ROLE_ATTR.get(role, "fonts_ui"))
    result: tuple[str, str | None] | None = None
    missing = []
    for name in chain:
        if name.lower().endswith((".ttf", ".otf")):
            path = Path(name) if Path(name).is_absolute() else ROOT / name
            if path.is_file() and _ft is not None:
                result = ("pixel", str(path))
                break
            missing.append(str(path))
            continue
        try:
            found = pygame.font.match_font(name)
        except Exception:  # noqa: BLE001
            found = None
        if found:
            result = ("system", found)
            break
    if result is None:
        result = ("system", None)
    if missing and result[0] != "pixel":
        global _warned
        if not _warned:
            _warned = True
            warnings.warn(f"font file not found, using system fonts: {missing[0]}", RuntimeWarning, stacklevel=3)
    _resolve_cache[key] = result
    return result


# --------------------------------------------------------------------------
# Face
# --------------------------------------------------------------------------
class Face:
    """One font at one size, with a uniform line box.

    ``scale`` > 0 asks for the pixel face at that many screen pixels per font
    pixel (``px`` is then ignored); otherwise ``px`` is a size in screen pixels
    and the pixel face snaps it to a whole multiple of the UI scale.
    """

    def __init__(self, role: str, px: int, weight: str = "regular", scale: int = 0) -> None:
        _ensure_init()
        self.role, self.px, self.weight = role, int(px), weight
        kind, path = _resolve(role)
        self.pixel = kind == "pixel"
        self._ft = None
        self._pg = None
        if self.pixel:
            if scale <= 0:
                k = ui_scale()
                scale = k * max(1, int(LEGACY_CAP * self.px / (CAP * k) + 0.5))
            self.scale = int(scale)
            f = _ft.Font(path, NATIVE_SIZE)
            f.antialiased, f.kerning, f.pad, f.origin = False, False, False, False
            self._ft = f
            n = self.scale
            self.ascent, self.height = ASCENT * n, (ASCENT + DESCENT) * n
            self.cap_height = float(CAP * n)
        else:
            self.scale = 1
            if scale > 0:
                self.px = int(round(NATIVE_SIZE * scale * 0.75))
            self._system(path)
        self.cap_top = int(round(self.ascent - self.cap_height))
        #: y inside the line box of the visual middle of capitals and digits
        self.mid = self.ascent - self.cap_height / 2.0
        self._key = (role, self.px, weight, self.scale)
        self._adv: dict[str, float] = {}

    def _system(self, path: str | None) -> None:
        try:
            if _ft is None:
                raise RuntimeError("no freetype")
            f = _ft.Font(path, self.px)
            f.kerning, f.pad, f.origin, f.antialiased = True, False, False, True
            f.strong = self.weight in ("bold", "demi")
            self._ft = f
            self.ascent = int(math.ceil(f.get_sized_ascender(self.px)))
            self.height = self.ascent + int(math.ceil(-f.get_sized_descender(self.px))) + 1
            self.cap_height = float(f.get_rect("H", size=self.px).y)
        except Exception:  # noqa: BLE001
            self._ft = None
            self._pg = pygame.font.Font(None, int(self.px * 1.25))
            self.ascent, self.height = self._pg.get_ascent(), self._pg.get_height()
            self.cap_height = self.ascent * 0.7

    # -- measuring ----------------------------------------------------------
    def advance(self, ch: str) -> float:
        """Horizontal advance of one character in screen pixels."""
        a = self._adv.get(ch)
        if a is None:
            if self._ft is not None:
                m = self._ft.get_metrics(ch) if self.pixel else self._ft.get_metrics(ch, size=self.px)
                a = float(m[0][4]) if m and m[0] else CAP * 0.5
                a = round(a) * self.scale if self.pixel else a
            else:
                a = float(self._pg.size(ch)[0])
            self._adv[ch] = a
        return a

    def _track(self, tracking: float) -> int:
        """Letter spacing on the pixel grid: whole font pixels, never negative."""
        return max(0, int(round(tracking / self.scale))) * self.scale

    def width(self, text: str, tracking: float = 0.0) -> int:
        """Pixel width of a string as ``text()`` would render it."""
        if not text:
            return 0
        if self.pixel or tracking:
            t = self._track(tracking) if self.pixel else tracking
            return int(math.ceil(sum(self.advance(c) for c in text) + t * (len(text) - 1)))
        if self._ft is not None:
            r = self._ft.get_rect(text, size=self.px)
            return int(max(0, r.x) + r.width + max(0, -r.x))
        return self._pg.size(text)[0]

    def wrap(self, text: str, max_width: int) -> list[str]:
        """Greedy word wrap to a pixel width. Always returns at least one line."""
        lines: list[str] = []
        for para in str(text).split("\n"):
            cur = ""
            for word in para.split():
                trial = word if not cur else cur + " " + word
                if cur and self.width(trial) > max_width:
                    lines.append(cur)
                    cur = word
                else:
                    cur = trial
            lines.append(cur)
        return lines or [""]

    # -- rendering ----------------------------------------------------------
    def _blank(self, w: int) -> pygame.Surface:
        return pygame.Surface((max(1, int(w)), self.height), pygame.SRCALPHA)

    def render(self, text: str, color: Color, tracking: float = 0.0) -> pygame.Surface:
        """Render without caching. Prefer ``text()``."""
        text = str(text)
        color = (int(color[0]), int(color[1]), int(color[2]))
        if self.pixel:
            return self._render_pixel(text, color, self._track(tracking))
        if not text.strip():
            return self._blank(self.width(text, tracking) or 1)
        if self._ft is None:
            return self._pg.render(text, True, color)
        out = self._blank(self.width(text, tracking) + 2)
        pen = 0.0
        for run in (list(text) if tracking else [text]):
            surf, r = self._ft.render(run, fgcolor=color, size=self.px)
            out.blit(surf, (int(round(pen)) + r.x, self.ascent - r.y))
            pen += (self.advance(run) + tracking) if tracking else 0
        return out

    def _render_pixel(self, text: str, color: Color, track: int) -> pygame.Surface:
        """Glyph by glyph at the native size, then scaled by a whole number."""
        n = self.scale
        w = self.width(text, track) // n
        out = pygame.Surface((max(1, w), ASCENT + DESCENT), pygame.SRCALPHA)
        pen = 0
        for ch in text:
            if ch != " ":
                try:
                    surf, r = self._ft.render(ch, fgcolor=color)
                    out.blit(surf, (pen + r.x, ASCENT - r.y))
                except Exception:  # noqa: BLE001 - a character the face lacks
                    pass
            pen += int(self.advance(ch)) // n + track // n
        return out if n == 1 else pygame.transform.scale_by(out, n)

    def text(self, text: str, color: Color, tracking: float = 0.0) -> pygame.Surface:
        """Cached render of a string. Treat the result as read-only."""
        key = (self._key, text, tuple(color[:3]), tracking)
        hit = _text_cache.get(key)
        if hit is not None:
            _text_cache.move_to_end(key)
            return hit
        surf = self.render(text, color, tracking)
        _text_cache[key] = surf
        if len(_text_cache) > _TEXT_CACHE_MAX:
            _text_cache.popitem(last=False)
        return surf


def face(role: str, px: int, weight: str = "regular") -> Face:
    """Shared Face for a theme font role ("ui", "display" or "mono") at a 720p-scaled pixel size."""
    key = (role, int(px), weight, theme.ACTIVE.name, ui_scale())
    f = _face_cache.get(key)
    if f is None:
        f = Face(role, int(px), weight)
        _face_cache[key] = f
    return f


def pixel_face(scale: int = 1, role: str = "ui") -> Face:
    """The pixel face at ``scale`` screen pixels per font pixel (1: for baking logical surfaces)."""
    key = (role, "pixel", int(scale), theme.ACTIVE.name)
    f = _face_cache.get(key)
    if f is None:
        f = Face(role, 0, "regular", scale=max(1, int(scale)))
        _face_cache[key] = f
    return f


def has_pixel_face() -> bool:
    """True when the bundled pixel font was found (else the system fallback is in use)."""
    return _resolve("ui")[0] == "pixel"


def clear_caches() -> None:
    """Forget every cached face and string (call after swapping theme.ACTIVE)."""
    _text_cache.clear()
    _face_cache.clear()
    _resolve_cache.clear()


def cache_size() -> int:
    """Number of strings currently cached (for the performance report)."""
    return len(_text_cache)


class Digits:
    """Fast, jitter-free drawing of changing numbers.

    Glyphs are rendered once and blitted from a small atlas, so a value that
    changes every frame never touches the font renderer or the text cache.
    Digits share one cell width (tabular figures), and with the pixel face
    every glyph lands on the pixel grid.
    """

    def __init__(self, face_: Face, color: Color) -> None:
        self.face = face_
        self.color = tuple(color[:3])
        self.cell = int(math.ceil(max(face_.advance(d) for d in "0123456789")))
        self._glyphs: dict[str, tuple[pygame.Surface, int, int]] = {}

    def _glyph(self, ch: str) -> tuple[pygame.Surface, int, int]:
        g = self._glyphs.get(ch)
        if g is None:
            surf = self.face.render(ch, self.color)
            n = self.face.scale
            if ch.isdigit():
                adv = self.cell
                off = (self.cell - int(round(self.face.advance(ch)))) // (2 * n) * n
            else:
                adv = int(math.ceil(self.face.advance(ch)))
                off = 0
            g = (surf, adv, off)
            self._glyphs[ch] = g
        return g

    def width(self, text: str) -> int:
        return sum(self._glyph(c)[1] for c in text)

    def draw(self, surface: pygame.Surface, text: str, x: float, cy: float, align: str = "left") -> int:
        """Draw text with its capitals centred on cy. Returns the width drawn.

        align is "left" (x is the left edge), "right" (x is the right edge) or
        "center". The pixel face snaps the position to its grid.
        """
        w = self.width(text)
        if align == "right":
            x -= w
        elif align == "center":
            x -= w / 2
        n = self.face.scale
        px = int(round(x / n)) * n
        y = int(round((cy - self.face.mid) / n)) * n
        blit = surface.blit
        for ch in text:
            surf, adv, off = self._glyph(ch)
            if ch != " ":
                blit(surf, (px + off, y))
            px += adv
        return w
