"""Targeted tests for the top-right NowPlaying banner and its non-overlapping placement."""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game import music  # noqa: E402
from game.ui import Hud, HudState, kit  # noqa: E402
from game.ui.menu import MenuItem, MenuUI, MenuView  # noqa: E402
from game.ui.now_playing import GAP, MARGIN, NowPlaying, place  # noqa: E402

SIZES = [(1600, 900), (1280, 720), (1024, 576), (1920, 1080)]


@pytest.fixture(scope="module", autouse=True)
def _fonts():
    pygame.font.init()


@pytest.mark.parametrize("size", SIZES)
def test_now_playing_places_in_top_right_on_pixel_grid_without_overlap(size):
    k = kit.set_window(size)
    lw, lh = kit.logical_size(size, k)
    np_ui = NowPlaying()
    np_ui.show("Coming Home Through Sunlight", music.ALBUM,
               music.ART_DIR / "Coming_Home_Through_Sunlight.png")
    np_ui.update(0.5)  # settled after SLIDE_S

    # Empty sky: sits flush at the top-right margin.
    ui = pygame.Surface(size, pygame.SRCALPHA)
    rect = np_ui.draw(ui)
    assert rect is not None
    assert rect.right == lw - MARGIN and rect.top == MARGIN
    assert rect.centerx > lw // 2 and rect.centery < lh // 3

    # Every K x K pixel block is uniform and opaque/transparent only (no soft alpha).
    rgba = np.dstack([pygame.surfarray.pixels3d(ui), pygame.surfarray.pixels_alpha(ui)]).copy()
    assert set(np.unique(rgba[..., 3])) <= {0, 255}
    blocks = rgba[:lw * k, :lh * k].reshape(lw, k, lh, k, 4)
    assert np.all(blocks == blocks[:, :1, :, :1, :])


@pytest.mark.parametrize("size", SIZES)
def test_now_playing_steps_clear_of_top_right_clock_and_evidence_board(size):
    k = kit.set_window(size)
    lw, lh = kit.logical_size(size, k)
    clock = pygame.Rect(lw - 6 - 90, 6, 90, 47)
    board = pygame.Rect(lw - 6 - 240, 59, 240, 150)
    chapter = pygame.Rect(6, 6, 114, 20)
    stamp = pygame.Rect((lw - 180) // 2, int(lh * 0.16), 180, 30)

    # With only the clock up, hugs the right edge directly under the clock (or clear of stamp at 576p).
    np_clock = NowPlaying()
    np_clock.show("A Vessel Left Behind", music.ALBUM, None)
    np_clock.update(0.5)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    r_clock = np_clock.draw(ui, bounds=pygame.Rect(6, 6, lw - 12, lh - 12), avoid=[clock, chapter])
    assert r_clock is not None
    assert r_clock.right == lw - 6 and r_clock.top == clock.bottom + GAP

    # With the evidence board also open under the clock, steps cleanly beside the clock on the top row.
    avoid = [clock, board, chapter, stamp]
    for title in music.TITLES.values():
        np_ui = NowPlaying()
        np_ui.show(title, music.ALBUM, None)
        np_ui.update(0.5)
        ui = pygame.Surface(size, pygame.SRCALPHA)
        rect = np_ui.draw(ui, bounds=pygame.Rect(6, 6, lw - 12, lh - 12), avoid=avoid)
        assert rect is not None, (size, title)
        assert rect.top == 6 and rect.right == clock.left - GAP
        for obs in avoid:
            assert not rect.colliderect(obs), (size, title, rect, obs)


@pytest.mark.parametrize("size", SIZES)
def test_now_playing_fits_inside_menu_and_story_picker_window_without_touching_clock_or_callout(size):
    k = kit.set_window(size)
    lw, lh = kit.logical_size(size, k)
    mui = MenuUI(size)
    view = MenuView(
        title="FAR LANTERN",
        items=[MenuItem("story:frost_morning", "1", "FROST MORNING", ("Night launch",), "About 5 min")],
        clock=("DAWN IN", "02:30"),
        callout=("Space", "Long Lantern"),
        callout_target=(int(size[0] * 0.62), int(size[1] * 0.55)),
    )
    ui = pygame.Surface(size, pygame.SRCALPHA)
    mui.draw(ui, view)

    fake_scene = type("FakeMenu", (), {"ui": mui, "slide": 0.0})()
    fake_app = type("FakeApp", (), {"scene": fake_scene, "scene_name": "stories", "now_playing": NowPlaying()})()
    fake_app.now_playing.show("Lanterns in the Drift", music.ALBUM,
                              music.ART_DIR / "Lanterns_in_the_Drift.png")
    fake_app.now_playing.update(0.5)
    music.draw_now_playing(fake_app, ui)
    rect = fake_app.now_playing.last_rect
    assert rect is not None
    assert mui.window.inflate(-8, -8).contains(rect)
    for area in mui._areas[4:]:
        lr = pygame.Rect(area.x // k, area.y // k, area.w // k, area.h // k)
        assert not rect.colliderect(lr), (size, rect, lr)


@pytest.mark.parametrize("size", SIZES)
def test_now_playing_avoids_flight_hud_pieces_and_reserves_toast_space(size):
    k = kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    state = HudState(body_name="Earth", situation="flying", in_atmosphere=True,
                     apoapsis_alt=240.0, periapsis_alt=120.0, time_to_ap=20.0, time_to_pe=50.0,
                     warp_label="1x", clock_label="T+", clock_text="00:41",
                     goal_name="Round Earth", goal_par=60.0)
    hud.draw(ui, state)

    fake_scene = type("FakeFlight", (), {
        "hud": hud, "hud_visible": True, "_card_cover": 0.0, "director": None, "report": None,
    })()
    fake_app = type("FakeApp", (), {"scene": fake_scene, "scene_name": "flight", "now_playing": NowPlaying()})()
    fake_app.now_playing.show("Lanterns in the Drift", music.ALBUM, None)
    fake_app.now_playing.update(0.5)
    music.draw_now_playing(fake_app, ui)
    rect = fake_app.now_playing.last_rect
    assert rect is not None
    for occ in hud._occ:
        if occ != rect:
            assert not rect.colliderect(occ), (size, rect, occ)
    assert rect in hud._reserved


def test_the_notice_reserves_one_place_on_the_flight_hud_and_gives_it_back():
    # its place changes as the HUD round it does (gliding back 8 px a step); free flight resets nothing between
    # frames, and every place it took used to stay reserved for good (about 35 ghosts in the pad smoke at
    # 1280x720) for the toasts, the labels on the world and the pause plate to avoid
    from game.ui import now_playing

    size = (1280, 720)
    kit.set_window(size)
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, HudState(body_name="Earth", situation="flying", clock_label="T+", clock_text="00:41"))
    panel = pygame.Rect(10, 200, 40, 20)
    hud.reserve([panel])                                  # another layer's panel stays where it is
    fake_scene = type("FakeFlight", (), {
        "hud": hud, "hud_visible": True, "_card_cover": 0.0, "director": None, "report": None,
    })()
    fake_app = type("FakeApp", (), {"scene": fake_scene, "scene_name": "flight", "now_playing": NowPlaying()})()
    fake_app.now_playing.show("Lanterns in the Drift", music.ALBUM, None)
    places, blocker = set(), None
    for frame in range(int((now_playing.HOLD_S + 2 * now_playing.SLIDE_S) * 60) + 10):
        if frame == 20:                                   # a HUD piece comes up where it rests: it steps aside ...
            blocker = pygame.Rect(fake_app.now_playing.last_rect).move(-4, 0)
            hud._occ.append(blocker)
        elif frame == 30:                                 # ... and goes (it glides back where it can)
            hud._occ.remove(blocker)
        music.draw_now_playing(fake_app, ui)
        mine = [r for r in hud._reserved if r != panel]
        rect = fake_app.now_playing.last_rect
        assert mine == ([rect] if rect is not None else []), mine
        if rect is not None:
            places.add(tuple(rect))
        fake_app.now_playing.update(1 / 60)
    assert len(places) >= 2                               # it moved: one place reserved at a time all the same
    assert not fake_app.now_playing.active
    music.draw_now_playing(fake_app, ui)
    assert hud._reserved == [panel]                       # gone, and its place given back


@pytest.mark.parametrize("size", SIZES)
def test_now_playing_in_the_workshop_stays_off_the_sheet_and_the_mat(size):
    # BuildScene keeps its BuilderUI as `builder`; the plate used to miss it and sit over WET MASS and DELTA-V
    from game import art
    from game.scenes.build_info import part_infos
    from game.ui import BuilderState, BuilderUI

    k = kit.set_window(size)
    bui = BuilderUI(size, art.part_icon)
    bui.set_parts(part_infos())
    bui.menu_enabled = True
    ui = pygame.Surface(size, pygame.SRCALPHA)
    bui.draw(ui, BuilderState(design_name="Patient Kettle Mk II", wet_mass=2150.0, twr=1.29, delta_v=256.0,
                              height_m=8.0, stage_count=1, launch_ok=True, designs=["Starter"]))

    fake_scene = type("FakeBuild", (), {"builder": bui})()
    fake_app = type("FakeApp", (), {"scene": fake_scene, "scene_name": "build", "now_playing": NowPlaying()})()
    lw, lh = kit.logical_size(size, k)
    space = music.now_playing_space(fake_app, lw, lh, k)
    assert space is not None and space[0] is not None, "the workshop gives the notice a space"
    assert any(r == bui.sheet.rect for r in space[1]), "and the sheet is in its avoid list"

    fake_app.now_playing.show("Lanterns in the Drift", music.ALBUM, music.ART_DIR / "Lanterns_in_the_Drift.png")
    fake_app.now_playing.update(0.5)
    music.draw_now_playing(fake_app, ui)
    rect = fake_app.now_playing.last_rect      # None: no room at this size, and no notice (better than a cover)
    if rect is not None:
        for piece in (bui.sheet.rect, bui._sprue.rect, bui._mat, bui.faces.label_rect, bui._menu.lrect):
            assert not rect.colliderect(piece), (size, rect, piece)
        assert rect.bottom <= bui._strip_y


def test_a_notice_for_a_track_that_stopped_slides_away():
    # the background resumed unannounced after a crash: the failure track's notice must not linger over it
    from game.ui import now_playing

    kit.set_window((1280, 720))
    np_ui = NowPlaying()
    np_ui.show(music.title_of(music.FAILURE), music.ALBUM, None)
    np_ui.update(1.0)
    fake_app = type("FakeApp", (), {"scene": None, "scene_name": "flight", "now_playing": np_ui,
                                    "music": type("P", (), {"track": music.BACKGROUND})()})()
    music.draw_now_playing(fake_app, pygame.Surface((1280, 720), pygame.SRCALPHA))
    assert np_ui.t >= now_playing.SLIDE_S + now_playing.HOLD_S        # sliding out now
    np_ui.update(now_playing.SLIDE_S + 0.01)
    assert not np_ui.active
    # the playing track's own notice stays
    np_ui.show(music.title_of(music.BACKGROUND), music.ALBUM, None)
    np_ui.update(1.0)
    music.draw_now_playing(fake_app, pygame.Surface((1280, 720), pygame.SRCALPHA))
    assert np_ui.t == pytest.approx(1.0)
