"""The Controls page (game/scenes/controls.py, game/ui/controls.py) and saving the controls, headless.

The page runs on a stand-in App with a stand-in renderer. Checked: every
action is listed once, in its group; a change takes effect, shows in the hints
and key words, and comes back from saves/controls.json; a clash swaps; the
game's own inputs and the fixed rows' keys are refused; reset; a pad tab with
no pad cannot wait for a button; and the lid's Controls row. tools/shots-style
pictures of the page are taken by hand (hidden), not here.
"""
from __future__ import annotations

import json
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import types  # noqa: E402

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

import game.app as app_mod  # noqa: E402
from game.content import strings  # noqa: E402
from game.input import actions  # noqa: E402
from game.input.device import Device  # noqa: E402
from game.input.pad import BUTTON_OF, Pads  # noqa: E402
from game.saves import SaveStore  # noqa: E402
from game.scenes import controls, key_text, menu  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.ui import fonts, kit  # noqa: E402


@pytest.fixture(autouse=True)
def _pygame():
    pygame.init()
    yield
    fonts.set_ui_scale(None)


class FakeRenderer:
    def __getattr__(self, name):
        return lambda *a, **k: None


class FakeApp:
    """What the page needs from the App: a session, the pads, and a record of switches."""

    def __init__(self, size=(1024, 576), session: Session | None = None) -> None:
        self.size = size
        self.renderer = FakeRenderer()
        self.audio = types.SimpleNamespace(play=lambda *a, **k: None, update=lambda *a, **k: None)
        self.session = session or Session.start(seed=1)
        self.pads = Pads(enabled=True, start=False)
        self.session.bindings.pad = self.pads
        self.tracker = Device()
        self.device = "keyboard"
        self.switched: list[tuple[str, dict]] = []
        self.scenes = {"flight", "build", "menu", "controls"}

    def switch(self, name: str, **kwargs) -> None:
        self.switched.append((name, kwargs))

    def has_scene(self, name: str) -> bool:
        return name in self.scenes

    def free_flight_scene(self) -> str:
        return "flight"

    def quit(self) -> None:
        pass


def page(tab: str | None = None, app: FakeApp | None = None) -> controls.ControlsScene:
    scene = controls.ControlsScene()
    scene.enter(app or FakeApp(), tab=tab)
    return scene


def keydown(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def pad_button(name: str, down: bool = True, iid: int = 3) -> pygame.event.Event:
    kind = pygame.CONTROLLERBUTTONDOWN if down else pygame.CONTROLLERBUTTONUP
    return pygame.event.Event(kind, instance_id=iid, button=BUTTON_OF[name])


def feed(scene: controls.ControlsScene, event: pygame.event.Event) -> None:
    """One event as the App delivers it: the pads read it first, then the scene."""
    scene.app.pads.handle(event)
    scene.handle_event(event)


def plug_in(app: FakeApp, name: str = "DualSense Wireless Controller", iid: int = 3) -> None:
    app.pads.handle(pygame.event.Event(pygame.CONTROLLERDEVICEADDED, device_index=0, instance_id=iid, name=name))


def change(scene: controls.ControlsScene, action: str) -> None:
    """Choose the row of an action and ask to change it."""
    scene.selected = next(i for i, r in enumerate(scene.rows) if r.acts == (action,))
    scene.activate()


# ----------------------------------------------------------------------------
# the rows
# ----------------------------------------------------------------------------
def test_every_action_appears_once_in_its_group_and_the_menus_are_fixed():
    listed: set[str] = set()
    for tab in controls.TABS:
        rows = controls.page_rows(tab)
        acts = [a for r in rows for a in r.acts]
        assert len(acts) == len(set(acts)), tab                        # once per tab
        listed |= set(acts)
        heads = [r.group for r in rows if r.kind == "head"]
        assert heads == [g for g, _ in controls.GROUPS]                 # Flight, Cards, Workshop, Story, Menus
        for r in rows:
            for a in r.acts:
                assert r.group == controls.GROUP_OF[actions.context_of(a)], (tab, a)
            if r.group == "menus" and r.kind == "action":
                assert r.fixed and r.action is None, (tab, r.label)    # shown, never changed
        assert rows[-1].kind == "reset"
        assert any(r.kind == "pictures" for r in rows) == (tab != "keyboard")
    assert listed == set(actions.ALL)                                   # every action is on some tab
    assert set(actions.ALL) <= set(strings.ACTION_LABELS)


def test_the_page_opens_on_the_device_used_last():
    app = FakeApp()
    assert page(app=app).tab == "keyboard"
    app.tracker.current = "playstation"
    assert page(app=app).tab == "playstation"
    app.tracker.current = "generic"                                     # any other pad reads the Xbox table
    assert page(app=app).tab == "xbox"
    assert page("playstation", app).tab == "playstation"


# ----------------------------------------------------------------------------
# changing a control
# ----------------------------------------------------------------------------
def test_a_change_takes_effect_shows_everywhere_and_comes_back_from_the_save(tmp_path):
    store = SaveStore(tmp_path)
    app = FakeApp(session=Session.start(store, seed=1))
    scene = page("keyboard", app)
    change(scene, "map")
    assert scene.capturing
    scene.handle_event(keydown(pygame.K_n))
    assert not scene.capturing
    b = app.session.bindings
    assert b.pressed(keydown(pygame.K_n), "flight") == "map"
    assert b.pressed(keydown(pygame.K_m), "flight") is None
    assert ("N", "Map") in b.swap_caps([("M", "Map")], "flight")         # the key strip's cap
    assert key_text.fill(app, "{key:map} opens the map.") == "N opens the map."     # and the key words
    saved = json.loads((tmp_path / "controls.json").read_text())
    assert saved["keyboard"] == {"map": ["n"]} and saved["version"] == 1
    again = Session.start(SaveStore(tmp_path), seed=1).bindings
    assert again.cap("map") == "N" and again.cap("mirror") == "M"        # the workshop's M is another context


def test_a_saved_file_is_read_leniently(tmp_path):
    (tmp_path / "controls.json").write_text(json.dumps({
        "version": 1, "keyboard": {"map": ["n"], "no_such_action": ["q"], "stage": ["escape"], "kit_1": ["q"]},
        "xbox": {"restart": ["rstick_left"], "sas": ["not_a_button"], "card_again": ["south"]},
        "pictures": "purple"}))
    b = Session.start(SaveStore(tmp_path), seed=1).bindings
    assert b.cap("map") == "N" and b.inputs("restart", "xbox") == ("rstick_left",)    # what can be used is kept
    assert b.cap("stage") == "Space" and b.cap("kit_1") == "1"          # the game's own key, a fixed row: not
    assert b.inputs("sas", "xbox") == ("west",)                         # nor a button that is not one
    assert b.inputs("card_again", "xbox") == ("north",)                 # a context that would clash keeps its own
    assert b.pictures == "auto"
    (tmp_path / "controls.json").write_text("not json")
    assert Session.start(SaveStore(tmp_path), seed=1).bindings.cap("map") == "M"


def test_a_clash_swaps_the_two_instead(tmp_path):
    app = FakeApp(session=Session.start(SaveStore(tmp_path), seed=1))
    scene = page("keyboard", app)
    change(scene, "steer_left")
    scene.handle_event(keydown(pygame.K_d))                             # D is Steer right's
    b = app.session.bindings
    assert b.cap("steer_left") == "D" and b.cap("steer_right") == "A"
    assert "swapped" in scene.view().note
    flight = [i for a in actions.ACTIONS["flight"] for i in b.keys(a)]
    assert len(flight) == len(set(flight))                              # a clash is never kept, nor saved
    again = Session.start(SaveStore(tmp_path), seed=1).bindings
    assert again.cap("steer_left") == "D" and again.cap("steer_right") == "A"


def test_the_keyboard_tab_lists_the_choice_steps_so_a_swap_never_lands_out_of_sight():
    rows = controls.page_rows("keyboard")
    shown = {r.action for r in rows if r.action}
    assert {"choice_up", "choice_down"} <= shown                        # Up and Down step a story's choices
    for tab in controls.TABS:                                           # every key or button a tab can swap with
        on_tab = {a for r in controls.page_rows(tab) for a in r.acts}
        for context in ("flight", "flight_card", "story_hint", "story_end", "workshop", "story"):
            for a in actions.ACTIONS[context]:
                if Session.start(seed=1).bindings.inputs(a, tab):
                    assert a in on_tab, (tab, a)                        # ... is on a row of that tab
    app = FakeApp()
    scene = page("keyboard", app)
    change(scene, "story_next")
    scene.handle_event(keydown(pygame.K_UP))                            # the up arrow was Choice above's
    b = app.session.bindings
    assert b.inputs("story_next", "keyboard")[0] == pygame.K_UP
    assert b.inputs("choice_up", "keyboard") == (pygame.K_SPACE,)
    note = scene.view().note
    assert strings.ACTION_LABELS["choice_up"] in note and "Space" in note
    assert strings.ACTION_LABELS["choice_up"] in [r.label for r in scene.rows]    # ... a row the player can see
    # the arrows in other contexts do not clash: Up throttles in flight and steps the choices in a story
    change(scene, "choice_down")
    scene.handle_event(keydown(pygame.K_w))
    assert b.inputs("choice_down", "keyboard") == (pygame.K_w,) and b.cap("throttle_up") == "W"


def test_the_swap_note_says_what_moved_when_a_spare_key_was_taken():
    app = FakeApp()
    scene = page("keyboard", app)
    b = app.session.bindings
    change(scene, "throttle_up")
    scene.handle_event(keydown(pygame.K_DOWN))                          # the down arrow: Throttle down's fourth key
    assert b.inputs("throttle_up", "keyboard")[0] == pygame.K_DOWN
    assert b.cap("throttle_down") == "S"                                # its row still reads S ...
    assert b.inputs("throttle_down", "keyboard")[-1] == pygame.K_w      # ... and W took the arrow's place
    note = scene.view().note
    assert "swapped" in note and "W" in note
    assert "is now W" not in note                                       # not "Throttle down is now W": it is still S
    # the head of the other row: the old words were right there, and still are
    change(scene, "steer_left")
    scene.handle_event(keydown(pygame.K_d))
    assert b.cap("steer_right") == "A" and "A" in scene.view().note
    # a row with no button takes one of two from another: the other keeps the rest, and is not "none now"
    plug_in(app)
    pad = page("playstation", app)
    change(pad, "restart")                                              # not set on a pad
    feed(pad, pad_button("dpad_left"))                                  # Steer left's second button
    assert b.inputs("restart", "playstation") == ("dpad_left",)
    assert b.inputs("steer_left", "playstation") == ("lstick_left",)
    assert "none" not in pad.view().note
    change(pad, "hide_hud")                                             # not set either
    feed(pad, pad_button("l3"))                                         # Hide the key hints' only button
    assert b.inputs("hide_hints", "playstation") == ()
    assert pad.view().note == strings.CONTROLS_TAKEN.format(key="L3", other=strings.ACTION_LABELS["hide_hints"])


@pytest.mark.parametrize("tab,name", [("playstation", "DualSense Wireless Controller"),
                                      ("xbox", "Xbox Wireless Controller")])
def test_a_row_with_nothing_that_takes_a_spare_says_what_the_other_still_has(tab, name):
    app = FakeApp()
    plug_in(app, name)
    pad = page(tab, app)
    b = app.session.bindings
    for row, button, other, kept in (("restart", "dpad_left", "steer_left", "lstick_left"),
                                     ("to_workshop", "dpad_right", "steer_right", "lstick_right")):
        assert b.inputs(row, tab) == () and len(b.inputs(other, tab)) == 2     # nothing to give back
        change(pad, row)
        feed(pad, pad_button(button))
        assert b.inputs(row, tab) == (button,) and b.inputs(other, tab) == (kept,)
        note = pad.view().note
        assert note == strings.CONTROLS_TAKEN_SPARE.format(key=pad.word(button), other=pad.label(other),
                                                           first=pad.word(kept))
        assert pad.label(other) in note and pad.word(kept) in note              # who lost it, and what it keeps
        assert "swapped" not in note and "none" not in note


def test_the_stick_that_moves_the_pointer_cannot_also_press_a_workshop_button():
    app = FakeApp()
    plug_in(app)
    pad = page("playstation", app)
    before = app.session.bindings.inputs("mirror", "playstation")
    change(pad, "mirror")
    assert not pad.take("lstick_left") and pad.capturing
    assert strings.ACTION_LABELS["move_pointer"] in pad.view().note
    assert app.session.bindings.inputs("mirror", "playstation") == before
    change(pad, "steer_left")                                           # in flight the same push is free to use
    assert pad.take("lstick_up")


def test_the_games_own_inputs_and_the_fixed_rows_keys_are_refused():
    app = FakeApp()
    scene = page("keyboard", app)
    change(scene, "sas")
    for k in (pygame.K_F12, pygame.K_ESCAPE):
        assert not scene.take(k)
        assert scene.capturing and "belongs to the game" in scene.view().note
    change(scene, "mirror")
    assert not scene.take(pygame.K_1)                                   # a sprue part's number: fixed
    assert app.session.bindings.cap("mirror") == "M" and app.session.bindings.cap("part_1") == "1"
    assert scene.on_escape() and not scene.capturing and not app.switched     # Esc cancels, stays on the page
    # the App hands F3 and F12 to a page that is waiting for a key, instead of using them
    bare = app_mod.App.__new__(app_mod.App)
    bare.pads, bare.tracker, bare.scene, bare.show_stats = Pads(enabled=False), Device(), scene, False
    change(scene, "sas")
    bare._handle_event(keydown(pygame.K_F3))
    assert not bare.show_stats and scene.capturing and "F3" in scene.view().note
    # a pad's Home button is the system's
    plug_in(app)
    pad = page("playstation", app)
    change(pad, "map")
    assert not pad.take("guide") and pad.capturing
    assert app.session.bindings.inputs("map", "playstation") == ("back",)


def test_reset_puts_one_tab_back():
    app = FakeApp()
    scene = page("keyboard", app)
    b = app.session.bindings
    b.rebind("map", "keyboard", pygame.K_n)
    b.rebind("map", "xbox", "north")
    scene.selected = len(scene.rows) - 1                                # Reset to defaults: the last row
    scene.activate()
    assert b.cap("map") == "M"
    assert b.inputs("map", "xbox")[0] == "north"                        # only this tab
    assert app.session.store.read("controls")["keyboard"] == {}


def test_a_pad_tab_with_no_pad_cannot_wait_for_a_button():
    app = FakeApp()
    scene = page("playstation", app)
    change(scene, "stage")
    assert not scene.capturing
    assert strings.CONTROLS_NO_PAD in scene.view().side_lines
    plug_in(app)                                                        # a pad: now it can
    change(scene, "stage")
    assert scene.capturing
    feed(scene, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q, mod=0, unicode=""))    # not this tab's kind
    assert scene.capturing
    feed(scene, pad_button("north"))
    b = app.session.bindings
    assert b.inputs("stage", "playstation")[0] == "north"
    assert b.inputs("full_throttle", "playstation")[0] == "south"       # Triangle's old action took Cross
    assert b.inputs("stage", "xbox")[0] == "south"                      # the Xbox table is its own


def test_a_page_left_untouched_gives_up_waiting():
    scene = page("keyboard")
    change(scene, "map")
    scene.update(controls.CAPTURE_S + 0.1)
    assert not scene.capturing and scene.view().note == strings.CONTROLS_TIMED_OUT


# ----------------------------------------------------------------------------
# the way in and out, and the drawing
# ----------------------------------------------------------------------------
def test_the_lid_has_a_controls_row_on_c_and_the_page_goes_back_to_it():
    app = FakeApp()
    lid = menu.MenuScene()
    lid.enter(app)
    ids = [it.id for it in lid.items()]
    assert ids[-2:] == ["controls", "quit"]
    lid.handle_event(keydown(pygame.K_c))
    assert app.switched[-1][0] == "controls"
    scene = page("keyboard", app)
    scene.handle_event(keydown(pygame.K_BACKSPACE))
    assert app.switched[-1] == ("menu", {"select": "controls", "seed": None, "design": None})
    lid.enter(app, select="controls")
    assert lid.items()[lid.selected].id == "controls"
    app.scenes.discard("controls")                                      # no page, no row
    lid.enter(app)
    assert "controls" not in [it.id for it in lid.items()]


@pytest.mark.parametrize("size", [(1024, 576), (1280, 720), (1920, 1080)])
@pytest.mark.parametrize("tab", controls.TABS)
def test_every_tab_draws_on_one_pixel_grid(size, tab):
    kit.set_window(size)
    scene = page(tab, FakeApp(size=size))
    scene.selected = len(scene.rows) - 2                                # far down: the list scrolls
    surface = pygame.Surface(size, pygame.SRCALPHA)
    scene.draw(scene.renderer, surface)
    k = kit.k_for(size)
    rgba = np.dstack([pygame.surfarray.array3d(surface), pygame.surfarray.array_alpha(surface)])
    w, h = size[0] // k * k, size[1] // k * k
    blocks = rgba[:w, :h].reshape(w // k, k, h // k, k, 4)
    assert (blocks == blocks[:, :1, :, :1, :]).all()                   # every K x K block is one colour
    assert scene.scroll > 0 and scene.ui.list.contains(scene.ui._row_rects[-1][1])
    assert scene.ui.row_at(kit.rect_to_screen(scene.ui._row_rects[-1][1], k).center) == scene.ui._row_rects[-1][0]
