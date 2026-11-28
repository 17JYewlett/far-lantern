"""The workshop UI in Sprue and Decals (game/ui/builder*.py), headless.

Every state draws at the three window sizes on one pixel grid (alpha only 0 or
255, every K x K block one colour); the layout keeps its pieces apart and on
the grid; every key, click and button still answers as before, plus Shift for
the second sprue, G and the arrows for the goal, and MENU. No window is opened.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game import art, config  # noqa: E402
from game.scenes.build_info import part_infos  # noqa: E402
from game.ui import BuilderAction, BuilderState, BuilderUI, fonts, kit  # noqa: E402
from game.ui.builder import GoalRow  # noqa: E402

SIZES = [(1280, 720), (1024, 576), (1920, 1080)]
GOALS = [GoalRow("orbit", "Round Earth", "Get into orbit round Earth.", "01:00", "00:37"),
         GoalRow("home", "Home again", "Up and back down by the pad.", "01:00", "--:--")]


@pytest.fixture(autouse=True)
def _fonts():
    pygame.font.init()
    yield
    fonts.set_ui_scale(None)


def make(size=(1280, 720), menu=True) -> BuilderUI:
    ui = BuilderUI(size, art.part_icon)
    ui.set_parts(part_infos())
    ui.menu_enabled = menu
    ui.set_goals(GOALS, "orbit")
    return ui


def move(ui: BuilderUI, pos) -> BuilderAction | None:
    return ui.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(int(pos[0]), int(pos[1])), rel=(0, 0),
                                              buttons=(0, 0, 0)))


def click(ui: BuilderUI, pos, button: int = 1) -> BuilderAction | None:
    p = (int(pos[0]), int(pos[1]))
    move(ui, p)
    out = ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=p, button=button))
    ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=p, button=button))
    return out


def key(ui: BuilderUI, k: int, mod: int = 0) -> BuilderAction | None:
    return ui.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=""))


def ready_state(**kw) -> BuilderState:
    base = dict(design_name="Patient Kettle Mk II", wet_mass=2150.0, twr=1.29, delta_v=256.0, height_m=8.0,
                stage_count=1, com=(5.0, 4.0), cop=(5.0, 2.5), thrust=(5.0, 0.0), launch_ok=True,
                symmetry=True, designs=["Starter", "Explorer", "Hopper"])
    base.update(kw)
    return BuilderState(**base)


def states() -> dict[str, tuple[BuilderState, object]]:
    """name -> (state, set-up applied to the UI before drawing)."""
    warn = ["Bell Engine is blocked by the part below it.", "No engine that can fire.",
            "Top-heavy in the air: add fins low down."]
    return {
        "empty": (BuilderState(design_name="Sleepy Whistle Mk I", launch_ok=False,
                               launch_reason="Nothing here yet. Start with a pod.",
                               designs=["Starter", "Explorer", "Hopper"]), None),
        "ready": (ready_state(), None),
        "invalid": (ready_state(twr=0.0, delta_v=0.0, warnings=warn, launch_ok=False,
                                launch_reason="The engine is blocked. It needs open space below it."),
                    lambda ui: ui.set_note_targets([(6.0, 3.0), None, (5.0, 2.5)])),
        "held": (ready_state(selected_part="fin", hover=(3, 4), hover_mirror=(6, 4), hover_ok=True), None),
        "mirror_off": (ready_state(selected_part="pod", hover=(4, 9), symmetry=False), None),
        "blocked": (ready_state(selected_part="tank_s", hover=(4, 3), hover_ok=False,
                                hover_note="Something is already there"), None),
        "remove": (ready_state(hover=(4, 2), hover_size=(2, 4)), None),
        "tooltip": (ready_state(), lambda ui: move(ui, ui.part_rect("escape_tower").center)),
        "notice": (ready_state(), lambda ui: ui.notify("Starter is on the pad, christened Patient Kettle Mk I.")),
        "sliding": (ready_state(), lambda ui: setattr(ui, "reveal", 0.55)),
        "no_goals": (ready_state(), lambda ui: ui.set_goals([], "")),
        "long_name": (ready_state(design_name="Thoughtful Teaspoon Mk VIII"), None),
    }


def _grid_pure(surf: pygame.Surface, k: int) -> tuple[bool, bool]:
    """(alpha only 0 or 255, every k x k block one colour)."""
    a = pygame.surfarray.array_alpha(surf)
    rgba = np.dstack([pygame.surfarray.array3d(surf), a])
    w, h = surf.get_size()
    blocks = rgba.reshape(w // k, k, h // k, k, 4)
    return bool(np.isin(a, (0, 255)).all()), bool((blocks == blocks[:, :1, :, :1, :]).all())


@pytest.mark.parametrize("size", SIZES)
def test_every_state_draws_on_one_pixel_grid(size):
    k = kit.k_for(size)
    for name, (state, setup) in states().items():
        ui = make(size)
        if setup is not None:
            setup(ui)
        ui.update(0.1)
        surf = pygame.Surface(size, pygame.SRCALPHA)
        ui.draw(surf, state)
        solid, blocky = _grid_pure(surf, k)
        assert solid, f"{name} at {size}: a pixel is neither clear nor solid"
        assert blocky, f"{name} at {size}: mixed pixel sizes"


@pytest.mark.parametrize("size", SIZES)
def test_layout_stays_on_the_grid_and_apart(size):
    ui = make(size)
    ui.draw(pygame.Surface(size, pygame.SRCALPHA), ready_state())
    k = kit.k_for(size)
    W, H = size
    g = ui.grid_rect
    assert ui.cell_px % k == 0 and g.x % k == 0 and g.y % k == 0
    assert g.w == config.GRID_W * ui.cell_px and g.h == config.GRID_H * ui.cell_px
    assert ui.cell_px >= 6 * k
    screen = pygame.Rect(0, 0, W, H)
    rects = {"grid": g}
    for bid, name in (("launch", None), ("clear", None), ("toggle_symmetry", None), ("reroll_name", None),
                      ("menu", None), ("goal_prev", None), ("goal_next", None), ("load_design", "Starter"),
                      ("load_design", "Explorer"), ("load_design", "Hopper")):
        r = ui.button_rect(bid, name)
        assert r is not None, bid
        assert screen.contains(r), bid
        assert r.x % k == 0 and r.y % k == 0
        rects[f"{bid}:{name}"] = r
    for pid in ("pod", "fin", "leg", "escape_tower"):
        r = ui.part_rect(pid)
        assert r is not None and screen.contains(r)
        rects[pid] = r
    names = list(rects)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            assert not rects[a].colliderect(rects[b]), f"{a} overlaps {b} at {size}"


def test_number_keys_and_shift_pick_the_two_sprues():
    ui = make()
    order = ui._order
    assert len(order) == len(part_infos()) > 10
    keys = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
            pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0)
    for i, kc in enumerate(keys):
        assert key(ui, kc) == BuilderAction("select_part", part_id=order[i])
    assert key(ui, pygame.K_KP3) == BuilderAction("select_part", part_id=order[2])
    for i in range(len(order) - 10):
        assert key(ui, keys[i], pygame.KMOD_LSHIFT) == BuilderAction("select_part", part_id=order[10 + i])
    assert key(ui, keys[len(order) - 10], pygame.KMOD_SHIFT) is None


def test_tabs_carry_the_keys():
    ui = make()
    tabs = [(c.part_id, c.tab, c.sprue) for c in ui._sprue.cells]
    assert [t for _, t, s in tabs if s == 0] == list("1234567890")
    assert [t for _, t, s in tabs if s == 1] == [str(i + 1) for i in range(len(tabs) - 10)]
    assert [p for p, _, _ in tabs] == ui._order


def test_keys_launch_mirror_escape_and_goal():
    ui = make()
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state(launch_ok=False, launch_reason="No."))
    assert key(ui, pygame.K_RETURN) is None                  # refused: the reason shakes instead
    assert ui._nudge > 0
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state())
    assert key(ui, pygame.K_KP_ENTER) == BuilderAction("launch")
    assert key(ui, pygame.K_m) == BuilderAction("toggle_symmetry")
    assert key(ui, pygame.K_g) == BuilderAction("pick_goal", name="home")
    assert key(ui, pygame.K_g) == BuilderAction("pick_goal", name="orbit")
    key(ui, pygame.K_1)
    assert key(ui, pygame.K_ESCAPE) == BuilderAction("select_part", part_id=None)
    assert key(ui, pygame.K_ESCAPE) is None


def test_mouse_picks_places_removes_and_presses():
    ui = make()
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state())
    assert click(ui, ui.part_rect("fin").center) == BuilderAction("select_part", part_id="fin")
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state(selected_part="fin"))
    spot = ui.grid_to_screen(3.5, 4.5)
    assert click(ui, spot) == BuilderAction("place", part_id="fin", gx=3, gy=4)
    assert click(ui, spot, 3) == BuilderAction("remove", gx=3, gy=4)
    assert click(ui, (2, 700), 3) == BuilderAction("select_part", part_id=None)
    assert click(ui, ui.part_rect("pod").center) == BuilderAction("select_part", part_id="pod")
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state(selected_part="pod"))
    assert click(ui, ui.part_rect("pod").center) == BuilderAction("select_part", part_id=None)
    for bid, want in (("clear", "clear"), ("toggle_symmetry", "toggle_symmetry"), ("reroll_name", "reroll_name"),
                      ("menu", "menu"), ("launch", "launch")):
        assert click(ui, ui.button_rect(bid).center) == BuilderAction(want), bid
    assert click(ui, ui.button_rect("load_design", "Hopper").center) == BuilderAction("load_design", name="Hopper")
    assert click(ui, ui.button_rect("goal_next").center) == BuilderAction("pick_goal", name="home")
    assert click(ui, ui.button_rect("goal_prev").center) == BuilderAction("pick_goal", name="orbit")


def test_hover_reports_the_footprint_and_leaving():
    ui = make()
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state())
    key(ui, pygame.K_1)
    a = move(ui, ui.grid_to_screen(5.0, 9.0))
    assert a is not None and a.kind == "hover" and a.gx is not None
    assert move(ui, ui.grid_to_screen(5.0, 9.0)) is None     # same cell: quiet
    assert move(ui, (2, 2)) == BuilderAction("hover")


def test_menu_and_goal_buttons_only_when_there_is_something_to_do():
    ui = make(menu=False)
    ui.set_goals(GOALS[:1], "orbit")
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state())
    assert ui.button_rect("menu") is None
    assert ui.button_rect("goal_next") is None
    ui.set_goals([], "")
    assert key(ui, pygame.K_g) is None


def test_grid_mapping_round_trips():
    for size in SIZES:
        ui = make(size)
        for gx, gy in ((0, 0), (4, 7), (9, 17)):
            sx, sy = ui.grid_to_screen(gx + 0.5, gy + 0.5)
            assert ui.screen_to_grid(sx, sy) == (gx, gy)
            assert ui.in_grid(gx, gy)
        assert ui.footprint_origin(*ui.grid_to_screen(5.0, 2.0), 2, 4) == (4, 0)
        assert not ui.in_grid(config.GRID_W, 0)


def test_labels_can_be_overridden():
    ui = BuilderUI((1280, 720), art.part_icon, labels={"launch": "Go", "notes_none": "All good."})
    ui.set_parts(part_infos())
    ui.draw(pygame.Surface((1280, 720), pygame.SRCALPHA), ready_state())
    assert ui.labels["launch"] == "Go" and ui.labels["clear"]


def test_a_broken_icon_provider_never_breaks_the_workshop():
    def boom(part_id, size):
        raise RuntimeError(part_id)
    ui = BuilderUI((1024, 576), boom)
    ui.set_parts(part_infos())
    surf = pygame.Surface((1024, 576), pygame.SRCALPHA)
    ui.draw(surf, ready_state())
    assert all(icon.get_width() % 2 == 0 for icon in ui._icons.values())
