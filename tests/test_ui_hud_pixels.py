"""The flight HUD on the kit's pixel grid (game/ui/hud.py, hud_draw.py, hud_parts.py, attitude.py, lantern.py).

Headless: a Hud bakes plain pygame Surfaces, so it needs fonts but no window.
Checks one pixel size everywhere, the clock decal's states, the candle under
the flame, toasts clear of the corners, and nothing leaving the window.
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # never a window from a test
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game import theme  # noqa: E402
from game.ui import Hud, HudState, kit, style  # noqa: E402

SIZES = [(1600, 900), (1280, 720), (1024, 576), (1920, 1080)]
HINTS = [("A  D", "Steer"), ("W  S", "Throttle"), ("Z  X", "Full power, off"), ("Space", "Next stage"),
         ("T", "Steer help"), (",  .", "Time"), ("M", "Map"), ("R", "Retry"), ("B", "Workshop"), ("K", "Hide keys")]


@pytest.fixture(scope="module", autouse=True)
def _fonts():
    pygame.font.init()


def _busy(**kw) -> HudState:
    """Every piece of the HUD at once: clock, goal, high/low, hints, ruler, candle, title."""
    s = HudState(body_name="Tarn", situation="flying", in_atmosphere=True, mission_time=41.0,
                 altitude=84.0, speed=55.7, vertical_speed=-9.0, horizontal_speed=48.1,
                 apoapsis_alt=455.0, periapsis_alt=-391.0, time_to_ap=41.0, time_to_pe=97.0,
                 warp_label="10x", fuel_frac=0.05, throttle=0.8, twr=2.4, delta_v=318.0, sas_mode="hold",
                 heading=math.radians(20), prograde=math.radians(55), brake_decel=5.0,
                 hints=list(HINTS), show_hints=True, title_text="Far Lantern", title_alpha=1.0,
                 clock_label="T+", clock_seconds=41.0, clock_text="00:41", clock_running=True,
                 goal_id="orbit", goal_name="Round Tarn", goal_par=60.0, goal_best=37.0,
                 candle=0.7, wick_height=0.69, show_lantern=True)
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def _draw(size, state: HudState, toasts=(), frames: int = 30) -> tuple[Hud, pygame.Surface]:
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, state)
    for text, kind in toasts:
        hud.toast(text, kind, 1e9)
    for _ in range(frames):
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, state)
    return hud, ui


# ------------------------------------------------------------------------- one pixel size
@pytest.mark.parametrize("size", SIZES)
def test_the_whole_hud_is_one_pixel_size_with_no_soft_edges(size):
    _, ui = _draw(size, _busy(), toasts=[("A plume at the side of the left booster!", "danger"),
                                          ("First orbit of Tarn", "discovery")])
    k = kit.k_for(size)
    rgba = np.dstack([pygame.surfarray.pixels3d(ui), pygame.surfarray.pixels_alpha(ui)]).copy()
    alpha = rgba[..., 3]
    assert set(np.unique(alpha)) <= {0, 255}                   # no antialiasing, no fades
    w, h = size
    lw, lh = w // k, h // k
    blocks = rgba[:lw * k, :lh * k].reshape(lw, k, lh, k, 4)
    corner = blocks[:, :1, :, :1, :]
    assert np.all(blocks == corner)                            # every k x k block is one colour


@pytest.mark.parametrize("size", SIZES)
def test_nothing_leaves_the_window_and_the_strip_cells_do_not_touch(size):
    hud, _ = _draw(size, _busy())
    window = pygame.Rect(0, 0, *size)
    for r in hud.occupied():
        assert window.contains(r), r
    cells = sorted(hud._cells.values(), key=lambda c: c.x)
    for a, b in zip(cells, cells[1:]):
        assert a.x + a.w + 4 <= b.x, (a, b)
    assert cells[-1].x + cells[-1].w <= hud.lw
    assert cells[0].x >= hud._frame.right                       # the readouts start beside the lantern


# ------------------------------------------------------------------------- the key strip
def _keys_rect(hud: Hud) -> pygame.Rect:
    """The key strip's logical rect on the last draw (it rides on top of the bottom strip)."""
    rects = [r for r in hud._occ if r.bottom == hud._strip.y and r.right == hud.lw and r.x > 0]
    assert len(rects) == 1, hud._occ
    return rects[0]


@pytest.mark.parametrize("size", SIZES)
def test_the_key_hints_ride_on_the_bottom_strip_not_over_the_world(size):
    """An edge strip, never a floating box: its foot on the bottom strip, from the jar to the right edge,
    no taller than two rows for the ten flight keys, and nowhere near the middle of the frame."""
    hud, _ = _draw(size, _busy(), frames=60)
    keys = _keys_rect(hud)
    assert keys.x >= hud._frame.right                     # beside the lantern, not over it
    assert keys.h <= parts_mod().key_strip_height(2)       # ten keys in at most two rows, at every size
    assert keys.top > hud.lh * 0.6                         # down at the bottom edge
    assert not keys.collidepoint(hud.lw // 2, hud.lh // 2)


@pytest.mark.parametrize("size", SIZES)
def test_the_real_key_hints_fit_their_strip_whole(size):
    """Every entry of every hint list is drawn, in rows no wider than the strip; the flight keys take two rows."""
    from game.content import strings
    parts = parts_mod()
    kit.set_window(size)
    hud = Hud(size)
    inner = hud.lw - (hud._frame.right + style.HUD_GAP) - 2 * style.HUD_KEYS_PAD[0]
    for hints in (strings.HINTS_PAD, [*strings.HINTS_PAD, strings.HINT_ESCAPE], strings.HINTS_FLIGHT,
                  strings.HINTS_LANDED, strings.HINTS_CRASHED):
        rows = parts.key_rows(tuple(hints), inner)
        assert [i for row in rows for i in row] == list(range(len(hints)))     # all of them, in order
        for row in rows:
            width = sum(parts.key_item_width(*hints[i]) for i in row) + style.HUD_KEYS_GAP * (len(row) - 1)
            assert width <= inner, (hints, row, width, inner)
    assert len(parts.key_rows(tuple(strings.HINTS_FLIGHT), inner)) <= 2


def test_the_key_strip_folds_down_behind_the_bottom_strip():
    size = (1280, 720)
    hud, _ = _draw(size, _busy(), frames=60)
    up = _keys_rect(hud)
    state = _busy(show_hints=False)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    for _ in range(8):                                     # partway down
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, state)
    part = _keys_rect(hud)
    assert part.bottom == up.bottom and part.h < up.h       # it sinks: its foot stays on the strip
    for _ in range(120):
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, state)
    assert hud._keys_top is None


def parts_mod():
    from game.ui import hud_parts
    return hud_parts


# ------------------------------------------------------------------------- stepping aside for the flight card
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("aside", [0.15, 0.5])
def test_stepping_aside_slides_whole_pixels_no_fade(size, aside):
    """While the flight card comes up the HUD slides off its edges: still one pixel size, no partial alpha."""
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    state = _busy()
    for text, kind in [("Down safe on Nib.", "good")]:
        hud.toast(text, kind, 1e9)
    for _ in range(30):
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, state)
    keys = _keys_rect(hud)
    hud.aside = aside
    ui.fill((0, 0, 0, 0))
    hud.draw(ui, state)
    k = kit.k_for(size)
    rgba = np.dstack([pygame.surfarray.pixels3d(ui), pygame.surfarray.pixels_alpha(ui)]).copy()
    assert set(np.unique(rgba[..., 3])) <= {0, 255}
    w, h = size
    lw, lh = w // k, h // k
    blocks = rgba[:lw * k, :lh * k].reshape(lw, k, lh, k, 4)
    assert np.all(blocks == blocks[:, :1, :, :1, :])
    # the bottom pieces have moved down: the key strip's old top row shows the world now
    alpha = pygame.surfarray.pixels_alpha(ui)
    assert alpha[w // 2, keys.top * k] == 0


@pytest.mark.parametrize("size", SIZES)
def test_all_the_way_aside_nothing_is_drawn(size):
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.toast("Down safe on Nib.", "good", 1e9)
    for aside in (0.999, 1.0):
        hud.aside = aside
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, _busy())
        assert pygame.mask.from_surface(ui).count() == 0, aside


# ------------------------------------------------------------------------- toasts keep clear of the vessel
@pytest.mark.parametrize("size", SIZES)
def test_a_toast_steps_aside_from_the_vessel_and_its_markers(size):
    """The rocket climbing at the top centre with its HIGH marker above it: the toast keeps to the top
    edge but takes the stretch of the lane beside them, wrapping narrower if it must."""
    state = _busy(show_hints=False, title_alpha=0.0)
    kit.set_window(size)
    hud = Hud(size)
    k = hud.k
    w, h = size
    rocket = pygame.Rect(w // 2 - 10, 30, 20, 90)                 # screen px: nose near the top
    marker = pygame.Rect(w // 2 - 8, 8, 16, 16)
    label = pygame.Rect(w // 2 + 12, 6, 130, 22)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.keep_clear([rocket, marker, label])
    hud.draw(ui, state)
    hud.toast("High enough! X now, then burn flat at the top.", "info", 1e9)
    for _ in range(20):
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.keep_clear([rocket, marker, label])
        hud.draw(ui, state)
    toast = kit.rect_to_screen(hud._toast_rects[0], k)
    for r in (rocket, marker, label):
        assert not toast.colliderect(r), (toast, r)
    on_top = hud._toast_rects[0].y <= style.HUD_EDGE + 1
    on_bottom = hud._toast_rects[0].bottom == hud._strip.y - style.HUD_GAP      # no room beside them: on the strip
    assert on_top or on_bottom
    if hud.lw >= 600:
        assert on_top                                              # at 720p and 1080p there is room up there
    # and once the rocket has gone it stays where it stepped to (no jump back to the middle)
    x = hud._toast_rects[0].x
    hud.keep_clear([])
    hud.update(1.0 / 60.0)
    ui.fill((0, 0, 0, 0))
    hud.draw(ui, state)
    assert hud._toast_rects[0].x == x


# ------------------------------------------------------------------------- the title card on an edge
@pytest.mark.parametrize("size", SIZES)
def test_the_title_card_sits_on_an_edge_clear_of_the_middle_and_the_keys(size):
    state = _busy(title_text="Far Lantern", title_alpha=1.0)
    hud, _ = _draw(size, state, toasts=[("High enough! X now, then burn flat at the top.", "info")], frames=40)
    t = hud._title_rect
    assert t is not None
    assert t.x <= style.HUD_EDGE or t.right >= hud.lw - style.HUD_EDGE       # pressed onto the left or right edge
    assert not t.collidepoint(hud.lw // 2, hud.lh // 2)
    assert not t.colliderect(_keys_rect(hud))
    for r in hud._toast_rects:
        assert not t.colliderect(r), (t, r)


@pytest.mark.parametrize("size", SIZES)
def test_the_title_card_moves_to_another_edge_when_the_vessel_is_there(size):
    state = _busy(title_text="Far Lantern", title_alpha=1.0, show_hints=False)
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, _busy(title_alpha=0.0, show_hints=False))     # lays out the corners
    k = hud.k
    rocket = pygame.Rect(40 * k, (hud._tag_bottom + 10) * k, 30 * k, 40 * k)   # under the world tag
    hud.keep_clear([rocket])
    ui.fill((0, 0, 0, 0))
    hud.draw(ui, state)
    t = kit.rect_to_screen(hud._title_rect, k)
    assert not t.colliderect(rocket)
    assert not hud._title_rect.collidepoint(hud.lw // 2, hud.lh // 2)


def _story_panels(hud: Hud, radio_w: int) -> list[pygame.Rect]:
    """A story's objectives and radio strip (story_overlay), as Hud.reserve gets them: logical, under the tag."""
    objectives = pygame.Rect(8, hud._tag_bottom + 4, 159, 46)
    return [objectives, pygame.Rect(8, objectives.bottom + 4, radio_w, 18)]


@pytest.mark.parametrize("size", SIZES)
def test_the_title_card_is_never_under_a_panel_another_layer_draws(size):
    """The objectives and a wide radio line (reserved) take the left spot, and the vessel's markers sit under the
    other two: the card goes where no panel covers it (over a marker if it must), still on an edge."""
    state = _busy(title_text="Marmalade", title_sub="is awake", title_alpha=1.0, show_hints=False)
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, _busy(title_alpha=0.0, show_hints=False))     # lays out the corners
    k = hud.k
    panels = _story_panels(hud, min(440, hud.lw - 16))
    markers = [pygame.Rect((hud.lw - 70) * k, (hud._right_bottom + 12) * k, 24 * k, 24 * k),   # under the right spot
               pygame.Rect(30 * k, (hud._strip.y - 60) * k, 24 * k, 24 * k)]                 # and the low left one
    hud.reserve(panels)
    hud.keep_clear(markers)
    ui.fill((0, 0, 0, 0))
    hud.draw(ui, state)
    t = hud._title_rect
    assert t is not None and t.collidelist(panels) < 0, (t, panels)
    assert t.x <= style.HUD_EDGE or t.right >= hud.lw - style.HUD_EDGE
    assert not t.collidepoint(hud.lw // 2, hud.lh // 2)
    assert not t.colliderect(hud._strip)


@pytest.mark.parametrize("size", SIZES)
def test_the_title_card_steps_aside_when_a_panel_grows_into_it(size):
    """Placed beside a short radio line, the card stays put until a longer line runs into it; then it moves to a
    spot clear of the panels (and stays there)."""
    state = _busy(title_text="Marmalade", title_sub="is awake", title_alpha=1.0, show_hints=False)
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, _busy(title_alpha=0.0, show_hints=False))
    hud.reserve(_story_panels(hud, 120))
    hud.draw(ui, state)
    first = hud._title_rect.copy()
    hud.draw(ui, state)
    assert hud._title_rect == first                           # chosen once: it does not wander
    wide = _story_panels(hud, hud.lw - 16)                    # a long line, as wide as the window lets it be
    if first.collidelist(wide) < 0:
        wide = [first.inflate(4, 4)]                          # (it was already clear of the strip: a panel on it)
    hud.reserve(wide)
    hud.draw(ui, state)
    moved = hud._title_rect.copy()
    assert moved.collidelist(wide) < 0 and moved != first
    hud.draw(ui, state)
    assert hud._title_rect == moved


@pytest.mark.parametrize("size", SIZES)
def test_the_title_card_never_covers_what_it_announces(size):
    """The objectives and the radio line take the left spot and the landing ruler stands under the right one
    (Warm Ground's descent at 1024x576), so the card went low on the left, over Marmalade erupting there. Kept off
    her (Hud.keep_title_off, from game/scenes/eruption_flight.py) it goes elsewhere, and moves off her if it was
    placed before she was there; neither moves the toasts' own lane (only the title is told)."""
    state = _busy(title_text="Marmalade", title_sub="is awake", title_alpha=1.0, show_hints=False)
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, _busy(title_alpha=0.0, show_hints=False))
    hud.reserve(_story_panels(hud, min(440, hud.lw - 16)))
    hud.draw(ui, state)
    first = hud._title_rect.copy()
    her = first.inflate(-first.w // 2, -first.h // 2)           # she stands where the card went
    hud.keep_title_off([her])
    hud.draw(ui, state)
    moved = hud._title_rect.copy()
    assert not moved.colliderect(her) and moved != first
    assert moved.x <= style.HUD_EDGE or moved.right >= hud.lw - style.HUD_EDGE
    assert moved.collidelist(_story_panels(hud, min(440, hud.lw - 16))) < 0
    assert kit.rect_to_screen(her, hud.k) not in hud.occupied()
    hud.draw(ui, state)
    assert hud._title_rect == moved                              # and it stays there
    fresh = Hud(size)                                            # placed with her known from the start
    fresh.draw(ui, _busy(title_alpha=0.0, show_hints=False))
    fresh.reserve(_story_panels(fresh, min(440, fresh.lw - 16)))
    fresh.keep_title_off([her])
    fresh.draw(ui, state)
    assert not fresh._title_rect.colliderect(her)
    fresh.keep_title_off([])                                     # she is gone: nothing changes by itself
    fresh.draw(ui, state)
    assert not fresh._title_rect.colliderect(her)


@pytest.mark.parametrize("size", SIZES)
def test_toasts_stay_clear_of_the_world_tag_and_the_clock(size):
    state = _busy(show_hints=False, title_alpha=0.0)
    toasts = [("A plume at the side of the left booster! Fire the escape tower now.", "danger"),
              ("Tidy Button Mk I is ready on the pad.", "info")]
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, state)                         # the first draw tells the toasts where the corners are
    for text, kind in toasts:
        hud.toast(text, kind, 1e9)
    for _ in range(40):
        hud.update(1.0 / 60.0)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, state)
    tag = hud._occ[2 if state.show_lantern else 1]              # strip, jar, then the world tag
    toast_rects = hud._occ[-len(hud._toasts[:style.TOAST_MAX]):]   # (toasts in one moment join one decal)
    clock = next(r for r in hud._occ if r.y == style.HUD_EDGE and r.right == hud.lw - style.HUD_EDGE)
    for r in toast_rects:
        assert not r.colliderect(tag) and not r.colliderect(clock), (r, tag, clock)


# ------------------------------------------------------------------------- the clock decal
def test_the_clock_is_hidden_without_a_label():
    hud, _ = _draw((1280, 720), _busy(clock_label="", goal_name="", show_hints=False))
    right = hud.lw - style.HUD_EDGE
    assert not any(r.y == style.HUD_EDGE and r.right == right and r.h > 40 for r in hud._occ)
    hud, _ = _draw((1280, 720), _busy(show_hints=False))
    assert any(r.y == style.HUD_EDGE and r.right == right and r.h > 40 for r in hud._occ)


@pytest.mark.parametrize("seconds, running, state, met, want", [
    (10.0, True, "calm", False, "normal"),
    (49.0, True, "calm", False, "warning"),         # par is near: hazard
    (61.0, True, "warning", False, "danger"),       # past par: hot red
    (37.0, False, "met", True, "normal"),           # met in time: frozen, calm
])
def test_free_flight_clock_turns_hazard_near_par_and_hot_past_it(seconds, running, state, met, want):
    hud = Hud((1280, 720))
    s = _busy(clock_seconds=seconds, clock_running=running, clock_state=state, goal_met=met)
    assert hud._clock_state(s) == want


@pytest.mark.parametrize("state, want", [("calm", "normal"), ("warning", "warning"), ("danger", "danger"),
                                         ("out", "danger")])
def test_a_story_countdown_keeps_its_own_states(state, want):
    hud = Hud((1280, 720))
    s = _busy(clock_label="STORM IN", clock_countdown=True, clock_state=state, goal_par=None, goal_name="")
    assert hud._clock_state(s) == want


def test_the_clock_paints_its_state_colour():
    size = (1280, 720)
    for seconds, role in ((10.0, "decal"), (70.0, "hot")):
        hud, ui = _draw(size, _busy(clock_seconds=seconds, clock_text="00:10", show_hints=False))
        k = hud.k
        clock = next(r for r in hud.occupied() if r.y == style.HUD_EDGE * k and r.right == (hud.lw - style.HUD_EDGE) * k)
        assert tuple(ui.get_at((clock.x + 2 * k, clock.bottom - 2 * k)))[:3] == theme.ACTIVE.__getattribute__(role)[:3]


# ------------------------------------------------------------------------- the lantern and its candle
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("wick", [0.6, 0.75, 0.9])
def test_the_wax_ends_where_the_flame_is_born(size, wick):
    hud, ui = _draw(size, _busy(wick_height=wick, show_hints=False))
    r, k = hud.lantern_rect, hud.k
    born = r.y + r.h * wick                    # game/content/lantern.LanternFlame.wick_y for this rect
    x = r.centerx + k
    paper = tuple(theme.ACTIVE.paper[:3])
    top = next(y for y in range(r.y, r.bottom) if tuple(ui.get_at((x, y)))[:3] == paper and ui.get_at((x, y))[3])
    assert abs(top - born) <= k


def test_no_candle_no_wax_and_the_glass_stays_clear():
    hud, ui = _draw((1280, 720), _busy(candle=None, wick_height=None, show_hints=False))
    r = hud.lantern_rect
    inner = ui.subsurface(r.inflate(-8, -8))
    assert pygame.mask.from_surface(inner).count() == 0       # the flame shows through: nothing drawn inside


def test_without_the_lantern_the_strip_is_whole():
    hud, ui = _draw((1280, 720), _busy(show_lantern=False, show_hints=False))
    r = hud.lantern_rect
    y = (hud._strip.y + 10) * hud.k
    assert tuple(ui.get_at((r.centerx, y)))[:3] == theme.ACTIVE.decal[:3]


# ------------------------------------------------------------------------- the attitude roundel
def test_the_rocket_on_the_roundel_turns_with_the_heading():
    from game.ui import attitude
    k = 1
    upright = pygame.mask.from_surface(attitude._rocket(0, k))
    lying = pygame.mask.from_surface(attitude._rocket(style.HUD_DIAL_STEPS // 4, k))    # +90 deg: nose to the left
    ux, uy = upright.centroid()
    top = min(y for x in range(upright.get_size()[0]) for y in range(upright.get_size()[1]) if upright.get_at((x, y)))
    left = min(x for x in range(lying.get_size()[0]) for y in range(lying.get_size()[1]) if lying.get_at((x, y)))
    assert top < uy - 5                       # nose up
    assert left < lying.centroid()[0] - 5     # nose to the left


# ------------------------------------------------------------------------- toasts: every glyph inside its decal
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("toasts", [
    [("The autopilot has done its bit. Over to you.", "info")],
    [("Press R to strike a match and try again.", "info")],
    [("It came apart in a puff of smoke. The flame blew out.", "danger")],
    [("Nib stirs. Dust glitters where you landed.", "discovery"), ("1 of 5 worlds awake.", "info")],
])
def test_every_toast_glyph_sits_inside_its_decal(size, toasts):
    """The text is wrapped and measured with the same face, and the decal is as tall as the lines drawn:
    no ink pixel touches the decal's edge or leaves it."""
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, _busy(show_hints=False, title_alpha=0.0))
    for text, kind in toasts:
        hud.toast(text, kind, 1e9)
    (t,) = hud._toasts
    k = hud.k
    logical = pygame.transform.scale(t.surf, (t.surf.get_width() // k, t.surf.get_height() // k))
    w, h = logical.get_size()
    ink = kit.role("ink")
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            c = logical.get_at((x, y))
            if c.a and tuple(c)[:3] == ink:
                xs.append(x)
                ys.append(y)
    assert xs, "no text drawn"
    assert min(xs) >= 2 and max(xs) <= w - 3, (min(xs), max(xs), w)          # clear of the 1 px edge, sides
    assert min(ys) >= 2 and max(ys) <= h - 3, (min(ys), max(ys), h)          # and top and bottom (descenders)
    assert h == style.HUD_TOAST_H + style.HUD_TOAST_LINE * (len(t.lines) - 1)   # as tall as the lines drawn
    assert all(kit.text_width(line) - 1 <= w - 2 * style.HUD_PAD for line in t.lines)


# ------------------------------------------------------------------------- the landing ruler's label
def test_the_rulers_label_fits_inside_its_decal():
    """2026-12-03: LAND (31 logical px wide) was printed over both edges of a 30 px ruler. Now every column of
    the edge and of the decal beside it is as it is with no label, and the label's ink keeps inside them."""
    from game.content import strings
    hud_parts = parts_mod()
    labels = {style.LABELS["landing"], strings.HUD_LABELS.get("landing", style.LABELS["landing"])}
    w = style.HUD_RULER_W
    for label in labels:
        assert kit.text_width(label) - 1 + 2 * 2 <= w, label       # the ink, a pixel of decal and the edge each side
        face = hud_parts.ruler_face(style.HUD_RULER_H[0], label, 1)
        bare = hud_parts.ruler_face(style.HUD_RULER_H[0], "", 1)
        ink = kit.role("ink")
        xs = [x for y in range(kit.CAP + style.HUD_PAD + 2) for x in range(w)
              if tuple(face.get_at((x, y)))[:3] == ink and tuple(bare.get_at((x, y)))[:3] != ink]
        assert xs, f"{label!r} drew nothing"
        assert min(xs) >= 2 and max(xs) <= w - 3, (label, min(xs), max(xs), w)
        for x in (0, 1, w - 2, w - 1):                              # the edge, unbroken, and decal blue inside it
            for y in range(face.get_height()):
                assert face.get_at((x, y)) == bare.get_at((x, y)), (label, x, y)
        assert bare.get_at((1, 4)) != bare.get_at((0, 4))           # (the decal is not all one colour)


# ------------------------------------------------------------------------- empty fuel: a warning, not a fire
@pytest.mark.parametrize("size", SIZES)
def test_empty_fuel_is_hazard_taped_never_hot_red(size):
    hud, ui = _draw(size, _busy(fuel_frac=0.0, throttle=0.0, show_hints=False, title_alpha=0.0))
    c, k = hud._cells["fuel"], hud.k
    y0 = hud._strip.y + style.HUD_STRIP_ROWS[1]
    cell = pygame.Rect(c.x * k, (y0 - 3) * k, (c.w + 2) * k, (stencil_medium() + 6) * k)
    px = pygame.surfarray.array3d(ui.subsurface(cell)).reshape(-1, 3)
    hot = np.array(kit.role("hot"))
    hazard = np.array(kit.role("hazard"))
    assert not (px == hot).all(-1).any()                     # hot red is for what burns now
    assert (px == hazard).all(-1).sum() > 20 * k * k          # the empty gauge and its number are hazard yellow


def stencil_medium() -> int:
    from game.ui import stencil
    return stencil.MEDIUM


# ------------------------------------------------------------------------- the world tag's air chip
def test_the_air_chip_shows_only_while_flying_in_air():
    from game.ui import hud_parts as parts
    roundel = np.array(kit.role("roundel"))

    def chip_pixels(situation: str, air: bool) -> int:
        hud, ui = _draw((1280, 720), _busy(situation=situation, in_atmosphere=air, show_hints=False,
                                           title_alpha=0.0, mission_time=None, clock_label=""))
        tag = next(r for r in hud.occupied() if r.topleft == (style.HUD_EDGE * hud.k, style.HUD_EDGE * hud.k))
        px = pygame.surfarray.array3d(ui.subsurface(tag)).reshape(-1, 3)
        return int((px == roundel).all(-1).sum())

    landed, flying, vacuum = chip_pixels("landed", True), chip_pixels("flying", True), chip_pixels("flying", False)
    assert landed == vacuum                       # on the ground (and out of the air) no chip: just the roundel
    assert flying > landed + 40                   # in flight in air: the cobalt-ruled chip
    assert parts.AIR_CHIP_PAD > 0
