"""The Sprue and Decals kit (game/ui/kit.py, stencil.py, fonts.py, theme.py), headless.

One pixel grid: K from the window height, every kit Surface an exact multiple
of K, every k x k block one colour, no antialiased pixels. The stencil set is
complete, the bundled pixel font loads, the palette keeps its contrast. No
window is opened.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game import theme  # noqa: E402
from game.ui import fonts, kit, stencil, widgets  # noqa: E402


@pytest.fixture(autouse=True)
def _fonts():
    pygame.font.init()
    yield
    fonts.set_ui_scale(None)


def _alpha(surf: pygame.Surface) -> np.ndarray:
    return pygame.surfarray.array_alpha(surf)


def _blocks_uniform(surf: pygame.Surface, k: int) -> bool:
    """True when the Surface is a k-times nearest-neighbour enlargement (one pixel size)."""
    rgba = np.dstack([pygame.surfarray.array3d(surf), _alpha(surf)])
    w, h = surf.get_size()
    blocks = rgba.reshape(w // k, k, h // k, k, 4)
    return bool((blocks == blocks[:, :1, :, :1, :]).all())


def _pieces(k: int) -> dict[str, pygame.Surface]:
    th = theme.ACTIVE
    return {
        "decal": kit.decal(30, 12, k),
        "decal_plain": kit.decal(9, 7, k, th.hazard, False, False),
        "cross": kit.cross(k),
        "strip": kit.strip(120, 40, k, (30, 60)),
        "readout_head": kit.readout_head("12", "ALTITUDE", k),
        "hazard_bar": kit.hazard_bar(60, 10, 25, k),
        "hazard_tape": kit.hazard_tape(40, 8, k),
        "keycap": kit.keycap("Space", k),
        "circled": kit.circled(3, k),
        "arrowhead": kit.arrowhead(5, k),
        "tickbox": kit.tickbox(True, k),
        "notch": kit.notch_mark("left", k),
        "sprue": kit.sprue(50, 70, k, "1"),
        "roundel": kit.roundel(k),
        "clock": kit.clock("DAWN IN", "04:59", "warning", k, note="PAR 01:30"),
        "sheet": kit.sheet(120, 90, k),
        "lid": kit.lid(320, 180, k),
        "text": kit.text("Light the engine", None, k),
        "stencil_glyph": kit.stencil_glyph("8", stencil.LARGE, th.ink, k),
    }


# ------------------------------------------------------------------------ K
@pytest.mark.parametrize("size,k", [((1600, 900), 2), ((1280, 720), 2), ((1024, 576), 2), ((1920, 1080), 3),
                                    ((640, 360), 1), ((800, 300), 1), ((2560, 1440), 4)])
def test_k_from_the_window_height(size, k):
    assert kit.k_for(size) == k


def test_set_window_tells_the_fonts():
    assert kit.set_window((1920, 1080)) == 3
    assert fonts.ui_scale() == 3 and kit.current_k() == 3
    assert fonts.face("ui", 14).scale == 3
    assert kit.set_window((1600, 900)) == 2
    assert fonts.ui_scale() == 2 and kit.current_k() == 2
    assert fonts.face("ui", 14).scale == 2
    assert kit.logical_size((1600, 900)) == (800, 450)
    assert kit.logical_size((1280, 720)) == (640, 360)
    assert kit.logical_size((1024, 576)) == (512, 288)
    assert kit.to_logical(37, 2) == 18 and kit.snap(37, 2) == 36


# ------------------------------------------------------------------------ the grid
@pytest.mark.parametrize("k", [1, 2, 3])
def test_kit_surfaces_are_whole_multiples_of_k(k):
    for name, surf in _pieces(k).items():
        w, h = surf.get_size()
        assert w % k == 0 and h % k == 0, name
        assert _blocks_uniform(surf, k), f"{name} mixes pixel sizes at K={k}"


def test_pieces_are_their_logical_size_times_k():
    assert kit.decal(30, 12, 3).get_size() == (90, 36)
    assert kit.strip(120, 40, 2).get_size() == (240, 2 * (40 + kit.STRIP_OVER))
    assert kit.keycap("W", 2).get_height() == 2 * kit.KEY_H
    assert kit.circled(1, 3).get_size() == (3 * kit.CIRCLE_D,) * 2
    assert kit.tickbox(False, 2).get_size() == (2 * kit.TICK,) * 2
    w, h = kit.clock_size("DAWN IN")
    assert kit.clock("DAWN IN", "05:00", "normal", 2).get_size() == (2 * w, 2 * h)


def test_no_antialiasing_anywhere():
    for name, surf in _pieces(2).items():
        assert set(np.unique(_alpha(surf))) <= {0, 255}, name
    assert set(np.unique(_alpha(stencil.render("DAWN IN 05:42", stencil.LARGE, (0, 0, 0))))) <= {0, 255}


def test_decal_corners_are_notched():
    a = _alpha(kit.decal(12, 8, 1))
    assert a[0, 0] == a[11, 0] == a[0, 7] == a[11, 7] == 0
    assert a[1, 0] == a[0, 1] == 255


def test_clock_keeps_its_size_as_it_counts_and_colours_its_state():
    th = theme.ACTIVE
    sizes = {kit.clock("DAWN IN", v, "normal", 2).get_size() for v in ("05:00", "04:11", "01:59", "00:08")}
    assert len(sizes) == 1
    for state, fill in (("normal", th.decal), ("warning", th.hazard), ("danger", th.hot)):
        surf = kit.clock("STORM IN", "00:30", state, 1)
        assert tuple(surf.get_at((3, surf.get_height() - 3)))[:3] == fill


def test_the_pen_draws_on_the_grid():
    th = theme.ACTIVE
    dest = pygame.Surface((1280, 720), pygame.SRCALPHA)
    pen = kit.Pen(dest)
    assert (pen.k, pen.w, pen.h) == (2, 640, 360)
    r = pen.decal(3, 4, 20, 10)
    assert r == pygame.Rect(3, 4, 20, 10)
    assert tuple(dest.get_at((6, 8))) == tuple(dest.get_at((7, 9))) == (0, 0, 0, 0)   # the notch: one logical pixel
    assert tuple(dest.get_at((8, 8)))[:3] == tuple(dest.get_at((6, 10)))[:3] == th.decal_edge
    assert tuple(dest.get_at((5, 9)))[3] == 0                        # nothing left of the decal
    pen.strip(320, 40, crosses=(100, 200))
    rect = pen.readout(40, 326, "12", "ALTITUDE", "0084", "m")
    assert rect.h == kit.readout_height()
    pen.hazard_bar(200, 330, 80, 10, 0.5)
    pen.callout(300, 100, 1, "Space", "Light the engine", target=(250, 200))
    pen.callout(300, 160, 2, None, "Steer", target=(320, 300))
    pen.clock(pen.w - 8, 8, "DAWN IN", "03:18", state="danger", align="right")
    pen.line(0, 0, 50, 30, dashed=True)
    pen.sprue(4, 280, 50, 70, number="1")
    pen.roundel(8, 8)
    pen.tick(100, 100, True)
    pen.notch(120, 120, "up")
    pen.text(10, 30, "on the pad", th.sky_ink_soft, align="center")
    layout = pen.lid()
    assert layout["side"].contains(layout["badge"]) and not layout["window"].colliderect(layout["side"])
    assert _blocks_uniform(dest, 2)


# ------------------------------------------------------------------------ stencil
@pytest.mark.parametrize("height", stencil.HEIGHTS)
def test_stencil_covers_its_set(height):
    widths = set()
    for ch in stencil.CHARSET:
        m = stencil.mask(ch, height)
        assert m.shape[0] == height, ch
        if ch != " ":
            assert m.any(), f"{ch!r} at {height} is blank"
            assert m[:, 0].any() or m[:, -1].any() or ch in "1+-", f"{ch!r} at {height} does not fill its width"
        if ch.isdigit():
            widths.add(m.shape[1])
    assert len(widths) == 1, "digits must be tabular"
    assert stencil.mask("a", height).shape == stencil.mask("A", height).shape
    assert stencil.render("05:42", height, (0, 0, 0)).get_size() == (stencil.width("05:42", height), height)


def test_stencil_counters_are_bridged():
    """A stencil keeps no islands: every counter of 0, 8, A, B, D, O, P, R reaches the outside."""
    from collections import deque
    for height in stencil.HEIGHTS:
        for ch in "04689ABDOPQR":
            m = np.pad(stencil.mask(ch, height), 1)
            seen = np.zeros_like(m)
            todo = deque([(0, 0)])
            seen[0, 0] = True
            while todo:
                y, x = todo.popleft()
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and not m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        todo.append((yy, xx))
            assert (m | seen).all(), f"{ch!r} at {height} has an enclosed counter"


def test_stencil_rejects_an_unknown_height():
    with pytest.raises(ValueError):
        stencil.render("1", 13, (0, 0, 0))


# ------------------------------------------------------------------------ type
def test_the_bundled_pixel_font_loads():
    assert (fonts.ROOT / theme.PIXEL_FONT).is_file()
    assert fonts.has_pixel_face()
    f1, f2 = fonts.pixel_face(1), fonts.pixel_face(2)
    assert f1.pixel and f1.cap_height == fonts.CAP and f1.height == kit.TEXT_H
    h = f1.render("H", (0, 0, 0))
    a = _alpha(h)
    assert set(np.unique(a)) <= {0, 255}
    rows = np.flatnonzero(a.max(axis=0))
    assert rows[0] == kit.CAP_TOP and rows[-1] == fonts.ASCENT - 1          # capitals: rows 2..11
    t2 = f2.text("Light the engine", (0, 0, 0))
    assert t2.get_height() == 2 * kit.TEXT_H and t2.get_width() == 2 * f1.width("Light the engine")
    assert _blocks_uniform(t2, 2)


def test_digits_are_tabular_and_on_the_grid():
    kit.set_window((1920, 1080))
    face = fonts.face("mono", 14)
    d = fonts.Digits(face, (0, 0, 0))
    assert d.width("1111") == d.width("8888")
    dest = pygame.Surface((300, 60), pygame.SRCALPHA)
    d.draw(dest, "12:34", 10.4, 30.2)
    xs = np.flatnonzero(_alpha(dest).max(axis=1))
    assert xs[0] % 3 == 0


def test_a_missing_font_file_falls_back_with_one_warning(monkeypatch):
    fake = theme.replace(theme.ACTIVE, name="no-font-file", fonts_ui=("assets/fonts/missing.ttf", "arial"))
    monkeypatch.setattr(theme, "ACTIVE", fake)
    monkeypatch.setattr(fonts, "_warned", False)
    fonts.clear_caches()
    with pytest.warns(RuntimeWarning, match="font file not found"):
        f = fonts.face("ui", 14)
    assert not f.pixel
    assert f.text("still renders", (0, 0, 0)).get_width() > 10
    monkeypatch.undo()
    fonts.clear_caches()
    assert fonts.has_pixel_face()


# ------------------------------------------------------------------------ palette and widgets
def test_the_palette_keeps_its_contrast():
    th = theme.ACTIVE
    for fg, bg, need in theme.CONTRAST_PAIRS:
        assert theme.contrast(getattr(th, fg), getattr(th, bg)) >= need, (fg, bg)
    for name in ("ink", "decal", "paper", "hazard", "hot", "sprue"):
        assert getattr(th, name) != getattr(theme.COZY_COSMOS, "ui_panel")[:3]
    assert th.ui_text == th.ink and th.ui_panel[:3] == th.decal      # the old roles read on the new decals


def test_the_restyled_widgets_keep_their_signatures_and_the_grid():
    kit.set_window((1280, 720))
    widgets.clear_caches()
    p = widgets.panel(200, 80, 14, fill=(*theme.ACTIVE.ui_panel[:3], 120), edge=(*theme.ACTIVE.ui_accent, 150))
    from game.ui import style
    assert p.get_size() == (200 + 2 * style.SHADOW_PAD, 80 + 2 * style.SHADOW_PAD)
    for surf in (widgets.keycap("Space", 11), widgets.dot(3.0, (1, 2, 3), glow=0.4), widgets.ring_dot(4.0, (1, 2, 3)),
                 widgets.triangle(9, (1, 2, 3), "right"), widgets.bar_track(120, 10), widgets.bar_fill(120, 10, (1, 2, 3)),
                 widgets.button_face(120, 36, "LAUNCH", "primary", "hover"),
                 widgets.button_face(120, 36, "Symmetry", "normal", "idle", 13, True, True),
                 widgets.button_face(120, 36, "Clear", "ghost", "hover"),
                 widgets.label("altitude", 11)):
        assert surf.get_width() % 2 == 0 and surf.get_height() % 2 == 0
        assert set(np.unique(_alpha(surf))) <= {0, 255}
    dest = pygame.Surface((400, 100), pygame.SRCALPHA)
    widgets.draw_bar(dest, 11, 13, 101, 13, 0.4, theme.ACTIVE.hazard)
    widgets.Button("go", pygame.Rect(201, 31, 120, 36), "LAUNCH", kind="primary").draw(dest)
    assert _blocks_uniform(dest, 2)
