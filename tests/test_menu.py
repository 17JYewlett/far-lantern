"""The menu (game/scenes/menu.py, game/ui/menu.py) and how the App opens on it, headless.

The menu scene runs here on a stand-in App and a stand-in renderer that
draws nothing, so its rules can be checked without a window: what opens a
plain start, FREE FLIGHT's cold open or workshop, the story picker with its
records, Esc offering the menu, `--story`, and the lid drawn on one pixel grid
at the three window sizes. tools/smoke.py drives the real thing, hidden.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import types  # noqa: E402

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

import game.app as app_mod  # noqa: E402
from game import config  # noqa: E402
from game import pause as app_pause  # noqa: E402
from game.content import strings  # noqa: E402
from game.content.story import stories as story_list  # noqa: E402

# These tests are about story mode's menu items: they do not apply when the switch is off
needs_story = pytest.mark.skipif(not config.STORY_MODE, reason="config.STORY_MODE is off")
from game.content.story import text as story_text  # noqa: E402
from game.content.story.clock import format_seconds  # noqa: E402
from game.content.story.records import StoryProgress  # noqa: E402
from game.content.story.state import StoryState  # noqa: E402
from game.scenes import menu  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.ui import fonts, kit  # noqa: E402
from game.ui.menu import MenuItem, MenuUI, MenuView, balanced_wrap  # noqa: E402

SIZES = [(1280, 720), (1024, 576), (1920, 1080)]
FRAME = 1.0 / 60.0


@pytest.fixture(autouse=True)
def _pygame():
    pygame.init()
    yield
    fonts.set_ui_scale(None)


class FakeRenderer:
    """Takes every renderer call and draws nothing."""

    def __init__(self) -> None:
        self.terrain: list[str] = []

    def set_terrain(self, body_id, heights) -> None:
        self.terrain.append(body_id)

    def create_sprite(self, *surfaces):
        return object()

    def __getattr__(self, name):
        return lambda *a, **k: None


class FakeApp:
    """What the menu scene needs from the App; records switches and quits."""

    def __init__(self, size=(1280, 720), session: Session | None = None, scenes=("flight", "build", "menu")) -> None:
        self.size = size
        self.renderer = FakeRenderer()
        self.audio = types.SimpleNamespace(play=lambda *a, **k: None, update=lambda *a, **k: None)
        self.session = session or Session.start(seed=1)
        self.scenes = set(scenes)
        self.switched: list[tuple[str, dict]] = []
        self.quitted = False

    def has_scene(self, name: str) -> bool:
        return name in self.scenes

    def free_flight_scene(self) -> str:
        return app_mod.App.free_flight_scene(self)

    def switch(self, name: str, **kwargs) -> None:
        self.switched.append((name, kwargs))

    def quit(self) -> None:
        self.quitted = True


def make_menu(app: FakeApp | None = None, **kwargs) -> menu.MenuScene:
    scene = menu.MenuScene()
    scene.enter(app or FakeApp(), **kwargs)
    return scene


def press(scene: menu.MenuScene, key: int) -> None:
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))


def item(scene: menu.MenuScene, item_id: str):
    """The item with this id on the current page."""
    return next(it for it in scene.items() if it.id == item_id)


def run(scene: menu.MenuScene, seconds: float) -> None:
    for _ in range(int(seconds / FRAME) + 1):
        if scene.app.switched:
            return
        scene.update(FRAME)


def bare_app(**options) -> app_mod.App:
    """An App with no window: only what opening_scene, free_flight_scene and escape touch."""
    app = app_mod.App.__new__(app_mod.App)
    app.options = app_mod.AppOptions(**options)
    app.session = Session.start(seed=1)
    app._classes = {}
    app.scene, app.scene_name = None, ""
    app.esc_offered = 0.0
    app.pause = app_pause.Pause(*app_pause.wanted(app.options))
    return app


# ----------------------------------------------------------------------------
# what opens
# ----------------------------------------------------------------------------
def test_a_plain_start_opens_the_menu_and_flags_skip_it():
    assert bare_app().opening_scene() == "menu"
    assert bare_app(scene="build").opening_scene() == "build"
    assert bare_app(scene="stories").opening_scene() == "stories"
    assert bare_app(preset="orbit").opening_scene() == "flight"


def test_free_flight_is_the_cold_open_first_then_the_workshop(monkeypatch):
    monkeypatch.setattr(config, "COLD_OPEN", True)          # the cold open itself (the switch may be off)
    app = bare_app()
    assert app.session.cold_open and app.free_flight_scene() == "flight"
    app.session.seen_opening = True
    assert app.free_flight_scene() == "build"
    monkeypatch.setattr(config, "COLD_OPEN", False)
    assert bare_app().free_flight_scene() == "build"


def test_esc_offers_the_menu_and_a_second_esc_goes_there(monkeypatch):
    monkeypatch.setattr(config, "PAUSE", False)    # the rule a flight had before pausing (tests/test_app_pause.py)
    app = bare_app()
    seen: list = []
    app.switch = lambda name, **kw: seen.append(("switch", name))
    app._notify = lambda text, kind="info": seen.append(("note", text))
    app.quit = lambda: seen.append(("quit",))
    app.scene_name = "flight"
    app.escape()
    assert seen == [("note", strings.MENU_ESC_AGAIN)] and app.esc_offered > 0.0
    app.escape()
    assert seen[-1] == ("switch", "menu")
    seen.clear()
    app.esc_offered = 0.0                      # the offer ran out: offered again, not taken
    app.escape()
    assert seen == [("note", strings.MENU_ESC_AGAIN)]
    seen.clear()
    app.esc_offered = 0.0
    app.session.story = types.SimpleNamespace(to_menu=lambda: seen.append(("to_menu",)))
    app.escape()
    app.escape()                               # in a story: the run is kept and the picker opens
    assert seen == [("note", strings.MENU_ESC_AGAIN_STORY), ("to_menu",)]
    app.session.story = None


def test_esc_on_the_lid_asks_once_before_quitting():
    app = bare_app()
    seen: list = []
    app.switch = lambda name, **kw: seen.append(("switch", name))
    app._notify = lambda text, kind="info": seen.append(("note", text))
    app.quit = lambda: seen.append(("quit",))
    for name in ("menu", "stories"):                # the lid, opened as itself or from --scene stories
        seen.clear()
        app.scene_name, app.esc_offered = name, 0.0
        app.escape()
        assert seen == [("note", strings.MENU_QUIT_AGAIN_UNSAVED)] and app.esc_offered > 0.0
        app.escape()                               # a second within ESC_AGAIN_S quits
        assert seen[-1] == ("quit",)
    seen.clear()
    app.esc_offered = 0.0                          # too late: asked again, not quit
    app.escape()
    assert seen == [("note", strings.MENU_QUIT_AGAIN_UNSAVED)]
    assert strings.MENU_QUIT_AGAIN.startswith("{key:esc} again to quit")
    assert strings.MENU_QUIT_AGAIN_UNSAVED.startswith("{key:esc} again to quit")


def test_the_quit_note_says_the_progress_is_saved_only_when_it_is(tmp_path):
    from game import saves

    app = bare_app()                               # --fresh and scripted runs keep their saves in memory
    notes: list = []
    app._notify = lambda text, kind="info": notes.append(text)
    app.scene_name = "menu"
    assert not app.session.store.persistent
    app.escape()
    assert notes == [strings.MENU_QUIT_AGAIN_UNSAVED] and "saved" not in notes[0]
    app.session = Session.start(saves.SaveStore(tmp_path), seed=1)     # a run that writes its saves
    app.esc_offered = 0.0
    app.escape()
    assert notes[-1] == strings.MENU_QUIT_AGAIN and "saved" in notes[-1]


def test_three_quick_escs_from_a_flight_never_quit(monkeypatch):
    """Esc, Esc, Esc from a free flight: pause, the menu, a note on the lid (or with no pausing: a note, the
    menu, a note)."""
    for pause in (True, False):
        monkeypatch.setattr(config, "PAUSE", pause)
        app = bare_app()
        quits: list = []
        app.quit = lambda: quits.append(True)
        app._notify = lambda text, kind="info": None
        held = types.SimpleNamespace(report=types.SimpleNamespace(showing=False), director=None,
                                     restart=lambda: None, to_workshop=lambda: None)
        app.scene, app.scene_name = held, "flight"

        def to_menu(name, **kw):
            app.scene_name, app.esc_offered = name, 0.0      # what App.switch does
            app.pause.release()
        app.switch = to_menu
        for _ in range(3):
            app.escape()
        assert app.scene_name == "menu" and not quits


def test_enter_on_the_quit_row_still_quits_at_once():
    app = FakeApp()
    scene = make_menu(app)
    scene.selected = next(j for j, it in enumerate(scene.items()) if it.id == "quit")
    press(scene, pygame.K_RETURN)
    assert app.quitted


# ----------------------------------------------------------------------------
# the lid
# ----------------------------------------------------------------------------
@needs_story
def test_the_lid_has_two_kits_and_quit(monkeypatch):
    monkeypatch.setattr(config, "COLD_OPEN", True)          # a first-timer's lid (the switch may be off)
    monkeypatch.setattr(config, "TUTORIAL", False)          # kit 0 (the tutorial): tests/test_menu_tutorial.py
    scene = make_menu()
    assert [it.id for it in scene.items()] == ["free", "story", "quit"]
    assert [it.key for it in scene.items()][:2] == ["1", "2"]
    assert scene.items()[0].lines == (strings.MENU_FREE_FIRST,)
    assert scene.selected == 0


def test_story_is_hidden_when_story_mode_is_off(monkeypatch):
    monkeypatch.setattr(config, "STORY_MODE", False)
    scene = make_menu()
    assert [it.id for it in scene.items()] == ["free", "quit"]
    press(scene, pygame.K_2)
    assert scene.page == "main" and scene._leaving is None
    assert not menu.start_story(FakeApp(), "red_dust")


def test_one_key_opens_the_pad_for_a_first_timer(monkeypatch):
    monkeypatch.setattr(config, "COLD_OPEN", True)          # the cold open itself (the switch may be off)
    scene = make_menu()
    press(scene, pygame.K_1)
    run(scene, menu.SLIDE_S + menu.EASE_S + 0.2)
    name, kwargs = scene.app.switched[-1]
    assert name == "flight" and kwargs["preset"] == "pad" and kwargs["intro"] is True


def test_the_box_opens_onto_the_flights_first_framing():
    scene = make_menu()
    press(scene, pygame.K_1)
    run(scene, menu.SLIDE_S + menu.EASE_S + 0.2)
    cam = scene.cam
    assert (cam.x, cam.y, cam.zoom, cam.rotation) == pytest.approx(scene.art("free").flight_frame)


def test_a_returning_player_gets_the_workshop():
    session = Session.start(seed=1)
    session.seen_opening = True
    scene = make_menu(FakeApp(session=session))
    assert item(scene, "free").lines == (strings.MENU_FREE_AGAIN,)
    assert scene.items()[scene.selected].id == "free"           # a returning player's kit is highlighted
    press(scene, pygame.K_1)
    run(scene, 2.0)
    assert scene.app.switched[-1][0] == "build"


def test_design_and_seed_are_passed_on():
    scene = make_menu(design="Explorer", seed=11)
    press(scene, pygame.K_1)
    run(scene, 2.0)
    _, kwargs = scene.app.switched[-1]
    assert kwargs["design"] == "Explorer" and kwargs["seed"] == 11


@needs_story
def test_arrows_and_enter_and_quit():
    scene = make_menu()
    for _ in range(len(scene.items()) - 1 - scene.selected):        # down to the last row
        press(scene, pygame.K_DOWN)
    assert scene.items()[scene.selected].id == "quit"
    press(scene, pygame.K_RETURN)
    assert scene.app.quitted
    assert not scene.on_escape()               # Esc on the lid is the App's: it quits


# ----------------------------------------------------------------------------
# the story picker
# ----------------------------------------------------------------------------
@needs_story
def test_two_opens_the_picker_and_esc_comes_back():
    scene = make_menu()
    press(scene, pygame.K_2)
    assert scene.page == "stories"
    ids = [it.id for it in scene.items()]
    assert ids == [f"story:{info.id}" for _key, info in menu.picker_stories()] + ["back"]
    assert scene.on_escape() and scene.page == "main"


@needs_story
def test_the_picker_shows_run_time_ending_and_best():
    session = Session.start(seed=1)
    progress = StoryProgress()
    state = StoryState.from_dict({"story": "frost_morning"})
    state.ending, state.elapsed = "held", 252.0
    progress.finish(state)
    session.stories = progress.to_dict()
    scene = make_menu(FakeApp(session=session), page="stories")
    frost, red = item(scene, "story:frost_morning"), item(scene, "story:red_dust")
    assert frost.note == next(i for i in story_list.listing() if i.id == "frost_morning").run_time_label
    held = story_text.ENDING_REACHED_LABEL.format(title=story_text.ENDING_TITLES["held"])
    assert frost.lines == (held, story_text.BEST_TIME_LABEL.format(time="04:12"))
    assert red.lines == (story_text.NO_BEST_LABEL,)
    v = scene.view()
    frost_story = story_list.get("frost_morning")
    assert v.clock == (frost_story.clock_label, format_seconds(frost_story.clock_seconds, round_up=True))
    assert v.caption == story_list.get("frost_morning").blurb


@needs_story
def test_two_keypresses_start_a_story(monkeypatch):
    started: list = []
    monkeypatch.setattr(menu, "start_story", lambda app, sid, seed=None: started.append(sid) or True)
    scene = make_menu()
    press(scene, pygame.K_2)
    press(scene, pygame.K_2)
    run(scene, menu.SLIDE_S + 0.2)
    assert started == ["red_dust"]


@needs_story
def test_a_story_that_cannot_start_puts_the_lid_back(monkeypatch):
    monkeypatch.setattr(menu, "start_story", lambda app, sid, seed=None: False)
    scene = make_menu(page="stories")
    press(scene, pygame.K_1)
    run(scene, menu.SLIDE_S + 0.2)
    assert scene._leaving is None and scene.view().caption == strings.MENU_STORY_NOT_READY


@needs_story
def test_start_story_hands_the_run_to_the_story_flow(monkeypatch):
    from game.scenes import story_flow

    calls: list = []
    monkeypatch.setattr(story_flow, "start_story", lambda app, story_id, seed=None: calls.append((story_id, seed)))
    app = FakeApp()
    assert menu.start_story(app, "frost_morning", seed=5) and calls == [("frost_morning", 5)]
    assert not menu.start_story(app, "no_such_story") and len(calls) == 1


@needs_story
def test_a_put_down_run_shows_its_clock_on_the_picker():
    session = Session.start(seed=1)
    progress = StoryProgress()
    state = StoryState.from_dict({"story": "red_dust"})
    state.clock.left = 130.0
    progress.current = state
    session.stories = progress.to_dict()
    scene = make_menu(FakeApp(session=session), page="stories")
    red = item(scene, "story:red_dust")
    label = story_list.get("red_dust").clock_label
    assert red.lines[0] == strings.PICKER_PAUSED.format(label=label, time="02:10")
    press(scene, pygame.K_DOWN)
    assert scene.view().clock == (label, "02:10")


@needs_story
def test_a_put_down_run_can_be_started_over(monkeypatch):
    started: list = []
    monkeypatch.setattr(menu, "start_story",
                        lambda app, sid, seed=None, resume=True: started.append((sid, resume)) or True)
    session = Session.start(seed=1)
    progress = StoryProgress()
    state = StoryState.from_dict({"story": "red_dust"})
    state.clock.left = 130.0
    progress.current = state
    session.stories = progress.to_dict()
    scene = make_menu(FakeApp(session=session), page="stories")
    ids = [it.id for it in scene.items()]
    assert ids[ids.index("story:red_dust") + 1] == "restart:red_dust"         # right under the card it starts over
    assert ids[-1] == "back" and len(ids) == len(menu.picker_stories()) + 2
    again = scene.items()[ids.index("restart:red_dust")]
    assert (again.key, again.title, again.small) == (strings.PICKER_RESTART_KEY, strings.PICKER_RESTART, True)
    scene.selected = ids.index("restart:red_dust")
    red = story_list.get("red_dust")
    assert scene.view().clock == (red.clock_label, format_seconds(red.clock_seconds, round_up=True))  # a full clock
    press(scene, menu.RESTART_KEY)
    run(scene, menu.SLIDE_S + 0.2)
    assert started == [("red_dust", False)]
    fresh = make_menu(page="stories")                   # nothing put down: nothing to start over
    assert all(not it.id.startswith("restart:") for it in fresh.items())


@needs_story
def test_start_over_begins_the_story_from_the_top(monkeypatch):
    from game.scenes import story_flow

    calls: list = []
    monkeypatch.setattr(story_flow, "start_story",
                        lambda app, story_id, seed=None, resume=True: calls.append((story_id, resume)))
    assert menu.start_story(FakeApp(), "red_dust", resume=False) and calls == [("red_dust", False)]


def test_the_box_art_call_out_names_the_model_without_a_second_key():
    scene = make_menu()
    assert scene.view().callout == ("", scene.art().label)
    picker = make_menu(page="stories")
    assert picker.view().callout == ("", picker.art().label)


@needs_story
def test_the_picker_scene_opens_on_the_picker():
    scene = menu.StoryPickerScene()
    scene.enter(FakeApp())
    assert scene.page == "stories"


# ----------------------------------------------------------------------------
# drawing: one pixel grid, at every size
# ----------------------------------------------------------------------------
def _one_grid(surf: pygame.Surface, k: int) -> bool:
    rgba = np.dstack([pygame.surfarray.array3d(surf), pygame.surfarray.array_alpha(surf)])
    w, h = surf.get_size()
    w, h = w // k * k, h // k * k
    blocks = rgba[:w, :h].reshape(w // k, k, h // k, k, 4)
    return bool((blocks == blocks[:, :1, :, :1, :]).all())


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("page", ["main", "stories"])
def test_the_whole_menu_draws_on_one_pixel_grid(size, page):
    kit.set_window(size)
    scene = make_menu(FakeApp(size=size), page=page)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    scene.draw(scene.renderer, ui)
    k = kit.k_for(size)
    assert _one_grid(ui, k)
    alpha = pygame.surfarray.array_alpha(ui)
    assert set(np.unique(alpha)) <= {0, 255}            # no antialiased pixels
    rects = scene.ui.item_rects()
    side = scene.ui.side
    assert len(rects) == len(scene.items())
    for i, r in enumerate(rects):
        assert side.contains(r), (page, size, r)
        for other in rects[i + 1:]:
            assert not r.colliderect(other)


@needs_story
@pytest.mark.parametrize("size", SIZES)
def test_the_mouse_finds_the_items(size):
    kit.set_window(size)
    scene = make_menu(FakeApp(size=size))
    scene.draw(scene.renderer, pygame.Surface(size, pygame.SRCALPHA))
    k = kit.k_for(size)
    for i, r in enumerate(scene.ui.item_rects()):
        pos = (r.centerx * k, r.centery * k)
        assert scene.ui.item_at(pos) == i
        scene.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0), buttons=(0, 0, 0)))
        assert scene.selected == i
    win = scene.ui.window_screen
    assert scene.ui.item_at(win.center) is None
    story = scene.ui.item_rects()[[it.id for it in scene.items()].index("story")]
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(story.centerx * k, story.centery * k),
                                          button=1))
    assert scene.page == "stories"


def test_the_lid_slides_off_in_whole_pixels():
    size = (1280, 720)
    ui = MenuUI(size)
    view = MenuView(title="FAR LANTERN", items=[MenuItem("free", "1", "Free flight")], slide=0.5)
    surf = pygame.Surface(size, pygame.SRCALPHA)
    ui.draw(surf, view)
    assert _one_grid(surf, 2)
    assert pygame.surfarray.array_alpha(surf)[-4:, :].max() == 0       # the right edge shows the world
    view.slide = 1.0
    surf.fill((0, 0, 0, 0))
    ui.draw(surf, view)
    assert pygame.surfarray.array_alpha(surf).max() == 0 and ui.item_at((40, 300)) is None


def test_the_caption_wraps_evenly():
    lines = balanced_wrap("Race a frozen dawn to stop a launch that is in too much of a hurry.", 300)
    assert len(lines) == 2
    widths = [kit.text_width(s) for s in lines]
    assert max(widths) - min(widths) < 60


# ----------------------------------------------------------------------------
# the command line
# ----------------------------------------------------------------------------
@needs_story
def test_story_flag():
    import main

    parser = main.build_parser()
    assert parser.parse_args(["--story", "red_dust"]).story == "red_dust"
    with pytest.raises(SystemExit):
        parser.parse_args(["--story", "no_such_story"])
    with pytest.raises(SystemExit):
        main.main(["--story", "red_dust", "--preset", "orbit"])
    assert "menu" in app_mod.SCENE_NAMES and "stories" in app_mod.SCENE_NAMES


@needs_story
def test_the_picker_shows_the_best_ending_reached_and_the_best_time_to_it():
    """2026-11-28 playtest: the picker showed the last ending, so a second-best run hid an earlier win."""
    session = Session.start(seed=1)
    progress = StoryProgress()
    for ending, elapsed in (("held", 252.0), ("pulled_away", 200.0)):
        state = StoryState.from_dict({"story": "frost_morning"})
        state.ending, state.elapsed = ending, elapsed
        progress.finish(state)
    session.stories = progress.to_dict()
    frost = item(make_menu(FakeApp(session=session), page="stories"), "story:frost_morning")
    held = story_text.ENDING_REACHED_LABEL.format(title=story_text.ENDING_TITLES["held"])
    assert frost.lines == (held, story_text.BEST_TIME_LABEL.format(time="04:12"))
