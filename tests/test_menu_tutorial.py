"""Kit 0, the tutorial, on the menu (game/scenes/menu.py, game/ui/menu.py), headless.

The tutorial is a short story (menu.TUTORIAL_STORY) that teaches a first
flight. On the lid it is kit 0, LEARN TO FLY, highlighted for a first-time
player; on the story picker it is listed first, also as kit 0, and the other
stories keep keys 1 and 2. With config.TUTORIAL off the menu is exactly as it
was. Each test here turns the switches it needs on (config.TUTORIAL and
config.STORY_MODE), so they run whatever config.py says; the `tutorial`
fixture uses the real story when it is in the listing and otherwise a
stand-in (Frost Morning under the tutorial's id), so the menu is tested
before and after the story lands. The menu's stand-in App is
tests/test_menu.py's.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import dataclasses  # noqa: E402

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game import config  # noqa: E402
from game.content import strings  # noqa: E402
from game.content.story import stories as story_list  # noqa: E402
from game.content.story import text as story_text  # noqa: E402
from game.content.story import tuning as story_tuning  # noqa: E402
from game.content.story.clock import format_seconds  # noqa: E402
from game.content.story.records import StoryProgress  # noqa: E402
from game.content.story.state import StoryState  # noqa: E402
from game.scenes import menu  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.ui import fonts, kit  # noqa: E402
from game.ui.menu import Fit, MenuItem, MenuUI, MenuView  # noqa: E402
from test_menu import SIZES, FakeApp, _one_grid, item, make_menu, press, run  # noqa: E402

TUT = menu.TUTORIAL_STORY
TUT_ID = f"story:{TUT}"


@pytest.fixture(autouse=True)
def _pygame():
    pygame.init()
    yield
    fonts.set_ui_scale(None)


@pytest.fixture
def tutorial(monkeypatch):
    """Kit 0 on offer: both switches on and the tutorial story in the listing (a stand-in if it is not)."""
    monkeypatch.setattr(config, "TUTORIAL", True)
    monkeypatch.setattr(config, "STORY_MODE", True)
    if story_list.find(TUT) is None:
        stand_in = dataclasses.replace(story_list.get("frost_morning"), id=TUT)
        monkeypatch.setitem(story_list.STORIES, TUT, stand_in)
        monkeypatch.setattr(story_list, "STORY_ORDER", story_list.STORY_ORDER + (TUT,))   # last: the menu lifts it
        for table, value in ((story_text.STORY_TITLES, "Round Before Tea"),
                             (story_text.STORY_BLURBS, "Your first flight, by radio. Once round Earth and home before tea."),
                             (story_text.CLOCK_LABELS, "TEA IN"), (story_text.CLOCK_OUT_LABELS, "TEA"),
                             (story_tuning.RUN_TIME_S, 180.0), (story_tuning.CLOCK_S, 240.0),
                             (story_tuning.CLOCK_WARN_S, 60.0), (story_tuning.CLOCK_DANGER_S, 20.0)):
            monkeypatch.setitem(table, TUT, value)
    return story_list.get(TUT)


def without_the_story(monkeypatch) -> None:
    """The listing as it was before the tutorial story existed."""
    monkeypatch.delitem(story_list.STORIES, TUT)
    monkeypatch.setattr(story_list, "STORY_ORDER", tuple(s for s in story_list.STORY_ORDER if s != TUT))


def finished(session: Session, story_id: str, ending: str | None = None, elapsed: float = 200.0) -> None:
    """Count a finished run of a story in the session's story progress."""
    progress = StoryProgress.from_dict(session.stories)
    state = StoryState.from_dict({"story": story_id})
    state.ending, state.elapsed = ending or story_list.get(story_id).endings[0], elapsed
    progress.finish(state)
    session.stories = progress.to_dict()


def put_down(session: Session, story_id: str, left: float = 130.0) -> None:
    """A run of a story put down with Esc, its clock at `left` seconds."""
    progress = StoryProgress.from_dict(session.stories)
    state = StoryState.from_dict({"story": story_id})
    state.clock.left = left
    progress.current = state
    session.stories = progress.to_dict()


def played_everything(session: Session) -> None:
    """The fullest picker there is: every ending of every story reached, and a run put down."""
    for sid in story_list.STORY_ORDER:
        for ending in story_list.get(sid).endings:
            finished(session, sid, ending)
    put_down(session, "red_dust")


def drawn(scene: menu.MenuScene, size: tuple[int, int]) -> np.ndarray:
    ui = pygame.Surface(size, pygame.SRCALPHA)
    scene.draw(scene.renderer, ui)
    return np.dstack([pygame.surfarray.array3d(ui), pygame.surfarray.array_alpha(ui)])


# ----------------------------------------------------------------------------
# the lid
# ----------------------------------------------------------------------------
def test_kit_zero_comes_first_on_the_lid(tutorial):
    scene = make_menu()
    assert [it.id for it in scene.items()] == [TUT_ID, "free", "story", "quit"]
    assert [it.key for it in scene.items()][:3] == ["0", "1", "2"]
    kit0 = scene.items()[0]
    assert (kit0.title, kit0.lines) == (strings.MENU_TUTORIAL, (strings.MENU_TUTORIAL_LINE,))
    assert kit0.note == next(i for i in story_list.listing() if i.id == TUT).run_time_label
    assert not kit0.small


def test_kit_zero_is_highlighted_for_a_first_timer_only(tutorial):
    def chosen(session):
        scene = make_menu(FakeApp(session=session))
        return scene.items()[scene.selected].id

    assert chosen(Session.start(seed=1)) == TUT_ID                    # never launched, never learned
    launched = Session.start(seed=1)
    launched.seen_opening = True
    assert chosen(launched) == "free"
    learned = Session.start(seed=1)
    finished(learned, TUT)
    assert chosen(learned) == "free"
    halfway = Session.start(seed=1)                    # a tutorial run put down counts as saved progress
    put_down(halfway, TUT)
    assert chosen(halfway) == "free"
    other = Session.start(seed=1)                      # another story played to an ending: that is flying
    finished(other, "red_dust")
    assert chosen(other) == "free"
    begun = Session.start(seed=1)                      # another story only begun: still a first-time flyer
    put_down(begun, "red_dust")
    assert chosen(begun) == TUT_ID
    assert menu.first_launch(Session.start(seed=1)) and not menu.first_launch(launched)


def test_back_from_the_picker_highlights_the_same_kit_again(tutorial):
    scene = make_menu()
    press(scene, pygame.K_2)
    assert scene.page == "stories"
    assert scene.on_escape() and scene.page == "main"
    assert scene.items()[scene.selected].id == TUT_ID


@pytest.mark.parametrize("key", [pygame.K_0, pygame.K_KP0, pygame.K_RETURN])
def test_zero_or_enter_starts_the_tutorial(tutorial, monkeypatch, key):
    started: list = []
    monkeypatch.setattr(menu, "start_story", lambda app, sid, seed=None: started.append(sid) or True)
    scene = make_menu()
    press(scene, key)                                   # Enter: the highlighted kit, kit 0 for a first-timer
    run(scene, menu.SLIDE_S + 0.2)
    assert started == [TUT] and not scene.app.switched


def test_zero_starts_it_for_a_returning_player_too(tutorial, monkeypatch):
    started: list = []
    monkeypatch.setattr(menu, "start_story", lambda app, sid, seed=None: started.append(sid) or True)
    session = Session.start(seed=1)
    session.seen_opening = True
    scene = make_menu(FakeApp(session=session))
    press(scene, pygame.K_RETURN)                       # Enter is FREE FLIGHT for them ...
    run(scene, 2.0)
    assert scene.app.switched[-1][0] == "build" and not started
    scene = make_menu(FakeApp(session=session))
    press(scene, pygame.K_0)                            # ... and 0 is still the tutorial
    run(scene, menu.SLIDE_S + 0.2)
    assert started == [TUT]


def test_the_box_shows_the_tutorials_clock_and_blurb(tutorial):
    scene = make_menu()
    v = scene.view()
    assert v.clock == (tutorial.clock_label, format_seconds(tutorial.clock_seconds, round_up=True))
    assert v.caption == tutorial.blurb and v.sticker == ()        # the caption takes the sticker's place
    assert v.callout == ("", scene.art(TUT_ID).label)
    assert MenuUI._kit_number(v) == "0"
    press(scene, pygame.K_DOWN)                                    # FREE FLIGHT: the lid's own box art
    v = scene.view()
    assert v.clock is None and v.sticker == strings.MENU_STICKER and v.callout == ("", scene.art("free").label)


def test_a_put_down_tutorial_shows_its_clock_on_the_lid(tutorial):
    session = Session.start(seed=1)
    put_down(session, TUT, left=95.0)
    scene = make_menu(FakeApp(session=session))
    scene.selected = 0
    assert scene.view().clock == (tutorial.clock_label, "01:35")


# ----------------------------------------------------------------------------
# the story picker
# ----------------------------------------------------------------------------
def test_the_picker_lists_the_tutorial_first_as_kit_zero(tutorial):
    scene = make_menu(page="stories")
    ids = [it.id for it in scene.items()]
    others = [i.id for i in story_list.listing() if i.id != TUT]
    assert ids == [TUT_ID] + [f"story:{sid}" for sid in others] + ["back"]
    assert [it.key for it in scene.items()][:-1] == ["0"] + [str(n + 1) for n in range(len(others))]
    assert item(scene, "story:frost_morning").key == "1" and item(scene, "story:red_dust").key == "2"
    kit0 = item(scene, TUT_ID)
    assert kit0.title == tutorial.title and kit0.lines == (strings.PICKER_TUTORIAL_LINE, story_text.NO_BEST_LABEL)
    assert scene.items()[scene.selected].key == "1"                 # STORY was chosen: kit 1 is highlighted
    n = len(others) + 1
    assert scene.view().contents[1] == strings.PICKER_CONTENTS.format(n=n)


def test_zero_on_the_picker_starts_the_tutorial_and_r_starts_it_over(tutorial, monkeypatch):
    started: list = []
    monkeypatch.setattr(menu, "start_story",
                        lambda app, sid, seed=None, resume=True: started.append((sid, resume)) or True)
    scene = make_menu(page="stories")
    press(scene, pygame.K_0)
    run(scene, menu.SLIDE_S + 0.2)
    assert started == [(TUT, True)]
    session = Session.start(seed=1)
    put_down(session, TUT)
    scene = make_menu(FakeApp(session=session), page="stories")
    ids = [it.id for it in scene.items()]
    assert ids[:2] == [TUT_ID, f"restart:{TUT}"]                   # its Start over row, right under it
    label = tutorial.clock_label
    assert item(scene, TUT_ID).lines[1] == strings.PICKER_PAUSED.format(label=label, time="02:10")
    press(scene, menu.RESTART_KEY)
    run(scene, menu.SLIDE_S + 0.2)
    assert started[-1] == (TUT, False)


def test_the_tutorials_box_art_is_baked_with_the_others(tutorial):
    scene = make_menu()
    run(scene, menu.WARM_S + 10 * (1 / 60))
    assert {f"story:{info.id}" for _key, info in menu.picker_stories()} <= set(scene._arts)


# ----------------------------------------------------------------------------
# the switches
# ----------------------------------------------------------------------------
def test_with_the_switch_off_there_is_no_kit_zero(tutorial, monkeypatch):
    monkeypatch.setattr(config, "TUTORIAL", False)
    assert not menu.tutorial_on()
    scene = make_menu()
    assert [it.id for it in scene.items()] == ["free", "story", "quit"] and scene.selected == 0
    press(scene, pygame.K_0)
    assert scene._leaving is None
    picker = make_menu(page="stories")
    assert [it.id for it in picker.items()] == ["story:frost_morning", "story:red_dust", "story:io_eruption", "back"]
    assert [it.key for it in picker.items()][:3] == ["1", "2", "3"] and picker.selected == 0
    assert picker.view().contents[1] == strings.PICKER_CONTENTS.format(n=3)
    press(picker, pygame.K_0)
    assert picker._leaving is None
    from game.scenes import story_flow                                # the story itself still starts (--story)

    calls: list = []
    monkeypatch.setattr(story_flow, "start_story", lambda app, story_id, seed=None: calls.append(story_id))
    assert menu.start_story(FakeApp(), TUT) and calls == [TUT]


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("page", ["main", "stories"])
def test_with_the_switch_off_the_menu_is_drawn_as_before(tutorial, monkeypatch, size, page):
    """TUTORIAL off draws, pixel for pixel, the menu of a game that has no tutorial story at all."""
    kit.set_window(size)
    monkeypatch.setattr(config, "TUTORIAL", False)
    off = drawn(make_menu(FakeApp(size=size), page=page), size)
    without_the_story(monkeypatch)
    before = drawn(make_menu(FakeApp(size=size), page=page), size)
    assert np.array_equal(off, before)


def test_story_mode_off_hides_kit_zero_too(tutorial, monkeypatch):
    monkeypatch.setattr(config, "STORY_MODE", False)
    assert not menu.tutorial_on() and menu.TUTORIAL_KEY not in [key for key, _info in menu.picker_stories()]
    scene = make_menu()
    assert [it.id for it in scene.items()] == ["free", "quit"]
    press(scene, pygame.K_0)
    assert scene._leaving is None


def test_without_the_story_there_is_no_kit_zero(tutorial, monkeypatch):
    without_the_story(monkeypatch)
    assert not menu.tutorial_on()
    assert [it.id for it in make_menu().items()] == ["free", "story", "quit"]


# ----------------------------------------------------------------------------
# room on the lid: three kits fit at every size
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("page", ["main", "stories"])
@pytest.mark.parametrize("fullest", [False, True])
def test_the_kits_fit_above_the_tape(tutorial, size, page, fullest):
    kit.set_window(size)
    session = Session.start(seed=1)
    if fullest:
        played_everything(session)
    scene = make_menu(FakeApp(size=size, session=session), page=page)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    scene.draw(scene.renderer, ui)
    assert _one_grid(ui, kit.k_for(size))
    rects, side = scene.ui.item_rects(), scene.ui.side
    assert len(rects) == len(scene.items())
    floor = side.bottom - kit.LID_TAPE - 1                           # the ink line over the hazard tape
    for i, r in enumerate(rects):
        assert side.contains(r) and r.bottom <= floor, (page, size, i, r)
        for other in rects[i + 1:]:
            assert not r.colliderect(other)
    assert scene.ui.plan(scene.view()).names_fit


def test_the_lid_keeps_its_design_where_there_is_room():
    lid = [MenuItem("t", "0", "Learn to fly", ("First flight, by radio",), "About 3 min"),
           MenuItem("free", "1", "Free flight", ("Straight onto the pad",), "Kit No. 1"),
           MenuItem("story", "2", "Story", ("Two short stories, against the clock",), "Kit No. 2"),
           MenuItem("quit", "Esc", "Quit", small=True)]
    view = MenuView(title="FAR LANTERN", tagline="a model rocket kit", items=lid)
    assert MenuUI((1280, 720)).plan(view).fit == Fit()
    tight = MenuUI((1024, 576)).plan(view)
    assert tight.fit.compact and tight.fit.title_max == kit.LARGE      # packed, the big title kept
    assert tight.rects[-1].bottom <= MenuUI((1024, 576))._floor()


def test_a_name_too_long_for_a_compact_card_keeps_its_own_row():
    long = [MenuItem("a", "0", "Round Before Tea", ("Learn to fly", "Ending: Home", "Best 03:20"), "About 3 min"),
            MenuItem("b", "1", "Frost Morning", ("Paused: DAWN IN 02:10", "Ending: Held", "Best 04:12"), "About 5 min"),
            MenuItem("c", "2", "Red Dust", ("Ending: Rescued", "Best 04:00"), "About 4 min"),
            MenuItem("r", "R", "Start over", small=True), MenuItem("back", "Esc", "Back", small=True)]
    ui = MenuUI((1024, 576))
    plan = ui.plan(MenuView(title="STORY", tagline="Pick a kit. Mind the clock.", items=long))
    assert plan.names_fit and not plan.fit.compact and plan.fit.rows == 1
    assert plan.rects[-1].bottom <= ui._floor()


def test_the_kit_list_needs_no_pygame():
    """game/scenes/menu_kits.py decides the kits without pygame, so it can be tested and reused headless."""
    import subprocess
    import sys
    from pathlib import Path

    code = "import sys, game.scenes.menu_kits; print('pygame' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1],
                         capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"
