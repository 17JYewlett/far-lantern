"""Call-outs over the world, the menu's box-art call-out and scale, and the story card (headless).

Over the flight's world and the workshop's mat a call-out is one navy ink on a
small paper plate (game/ui/callouts.py), never outlined lettering. The menu's
call-out carries one number, the kit's own. The scale is printed on the lid,
not on a yellow chip. The story card has no kicker over its heading and keeps
everything on its page. No window is opened.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game.ui import callouts, dialogue, kit  # noqa: E402
from game.ui.menu import MenuItem, MenuUI, MenuView  # noqa: E402

SIZES = [(1280, 720), (1024, 576), (1920, 1080)]


@pytest.fixture(autouse=True)
def _fonts():
    pygame.font.init()


def _colours(surf: pygame.Surface) -> set[tuple[int, int, int]]:
    rgb = pygame.surfarray.array3d(surf).reshape(-1, 3)
    alpha = pygame.surfarray.array_alpha(surf).reshape(-1)
    return {tuple(int(v) for v in c) for c in np.unique(rgb[alpha > 0], axis=0)}


@pytest.mark.parametrize("size", SIZES)
def test_the_opening_call_out_is_one_ink_on_a_paper_plate(size):
    from game.scenes.flight_labels import draw_opening_callout
    kit.set_window(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    target = (size[0] * 0.5, size[1] * 0.6)
    draw_opening_callout(ui, target, "Space", "Light the engine", 0.0)
    allowed = {kit.role(r) for r in ("ink", "paper", "decal_edge")}
    assert _colours(ui) <= allowed                     # no sky-ink lettering, no deep-ink outline
    assert set(np.unique(pygame.surfarray.array_alpha(ui))) <= {0, 255}
    k = kit.k_for(size)
    w, h = callouts.plate_size("Space", "Light the engine")
    plate = callouts.callout_plate(1, "Space", "Light the engine", k)
    assert plate.get_size() == (w * k, h * k)


def test_a_plate_holds_its_circle_key_and_label():
    k = 2
    surf = callouts.callout_plate(3, "W  S", "Throttle", k)
    w, h = surf.get_size()
    edge = pygame.surfarray.array3d(surf)
    paper = np.array(kit.role("paper"))
    inner = edge[2 * k:w - 2 * k, 2 * k:h - 2 * k]
    assert (inner == paper).all(-1).mean() > 0.5        # paper behind the ink
    hot = callouts.callout_plate(1, "E", "Escape tower", k, kit.role("hot"))
    assert kit.role("hot") in _colours(hot) and kit.role("ink") not in _colours(hot)


def test_a_cased_leader_reads_on_any_ground():
    ui = pygame.Surface((200, 120), pygame.SRCALPHA)
    callouts.draw_cased_arrow(ui, 10, 10, 80, 50, 1)
    cols = _colours(ui)
    assert kit.role("ink") in cols and kit.role("paper") in cols and len(cols) == 2


@pytest.mark.parametrize("size", SIZES)
def test_the_box_art_call_out_carries_one_number_the_kits_own(size):
    ui = MenuUI(size)
    items = [MenuItem("story:frost_morning", "1", "Frost Morning"), MenuItem("restart:frost_morning", "N", "Start over",
             small=True), MenuItem("story:red_dust", "2", "Red Dust"), MenuItem("back", "Esc", "Back", small=True)]
    view = MenuView(title="Story", items=items, callout=("", "Long Lantern"), callout_target=(900, 400))
    for selected, number in ((0, "1"), (1, "1"), (2, "2")):
        view.selected = selected
        assert MenuUI._kit_number(view) == number
    seen: list = []
    real = kit.Pen.callout

    def spy(pen, x, y, n, key, label, target=None, color=None):
        seen.append((n, key, label))
        return real(pen, x, y, n, key, label, target, color)

    kit.Pen.callout = spy
    try:
        view.selected = 2
        ui.draw(pygame.Surface(size, pygame.SRCALPHA), view)
    finally:
        kit.Pen.callout = real
    assert seen == [("2", None, "Long Lantern")]       # no keycap beside the circled number


@pytest.mark.parametrize("size", SIZES)
def test_the_scale_is_printed_on_the_lid_not_a_yellow_chip(size):
    k = kit.k_for(size)
    w, h = kit.logical_size(size, k)
    lid = kit.lid(w, h, k, "1:72")
    layout = kit.lid_layout(w, h)
    window = kit.rect_to_screen(layout["window"], k)
    assert kit.role("hazard") not in _colours(lid.subsurface(window.inflate(-2 * k, -2 * k)))
    badge = kit.rect_to_screen(layout["badge"], k)
    assert layout["side"].contains(layout["badge"])
    assert kit.role("ink") in _colours(lid.subsurface(badge))


@pytest.mark.parametrize("size", SIZES)
def test_the_story_card_keeps_to_its_page_without_a_kicker(size):
    from game.content.story import text
    kit.set_window(size)
    for ending, story in (("rescued", "Red Dust"), ("pulled_away", "Frost Morning"), ("held", "Frost Morning")):
        card = dialogue.Card(story, text.ENDING_TITLES.get(ending, ending), text.ENDING_LINES.get(ending, ""),
                             "04:08", "03:30", True)
        ui = pygame.Surface(size, pygame.SRCALPHA)
        drawn: list[str] = []
        real = kit.Pen.text

        def spy(pen, x, y, s, color=None, align="left"):
            drawn.append(s)
            return real(pen, x, y, s, color, align)

        kit.Pen.text = spy
        try:
            page = dialogue.draw_card(kit.Pen(ui), card)
        finally:
            kit.Pen.text = real
        k = kit.k_for(size)
        mask = pygame.mask.from_surface(ui)
        box = mask.get_bounding_rects()[0]
        assert kit.rect_to_screen(page, k).contains(box), (box, page)      # nothing spills off the page
        assert not any(s.startswith(text.ENDING_CARD.split("{")[0]) for s in drawn)   # no "Your ending:" kicker
        assert story.upper() in drawn                                       # the story names the number line
