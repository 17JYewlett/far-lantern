"""Keys that suit a Mac's keyboard (2026-12-03, game/input/defaults.py and game/scenes/story.py).

- K hides and brings back the key hints: on a Mac the top row is brightness and media keys unless Fn is
  held, so the strip's old F1 dimmed the screen instead. F1 still works.
- Up and Down throttle in flight, beside Left and Right steering.
- Up and Down light a story choice and Space or Enter picks it, as on the lid and the Controls page;
  Space never picks a choice the mouse is only resting on.
- R3 (the zoom stick pressed in) no longer hides the whole HUD mid-flight.

Headless: the story scene runs on a stand-in App with no window and no GL, as tests/test_story_ui.py does.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")     # never a window from a test
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.audio import AudioEngine  # noqa: E402
from game.content import key_words, strings  # noqa: E402
from game.input import defaults  # noqa: E402
from game.input.bindings import Bindings  # noqa: E402
from game.scenes import flight_controls  # noqa: E402
from game.scenes.flight_controls import FlightControls  # noqa: E402
from game.scenes.session import Session  # noqa: E402

FRAME = 1.0 / 60.0


def keydown(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0)


# ---------------------------------------------------------------------------- the key hints
def test_k_hides_the_key_hints_and_f1_still_does():
    b = Bindings()
    assert b.pressed(keydown(pygame.K_k), "flight") == "hide_hints"
    assert b.pressed(keydown(pygame.K_F1), "flight") == "hide_hints"
    assert b.cap("hide_hints") == "K" == key_words.DEFAULT_CAPS["hide_hints"]
    for context in ("flight_card", "story_hint"):                # asked before the flight's own keys: K is free
        assert b.pressed(keydown(pygame.K_k), context) is None
    for hints in (strings.HINTS_PAD, strings.HINTS_FLIGHT, strings.HINTS_LANDED, strings.HINTS_CRASHED):
        assert ("K", "Hide keys") in hints and not any(cap == "F1" for cap, _ in hints)


# ---------------------------------------------------------------------------- throttle on the arrows
class Held:
    """Stands in for pygame.key.get_pressed()."""

    def __init__(self, *keys: int) -> None:
        self.keys = set(keys)

    def __getitem__(self, key: int) -> bool:
        return key in self.keys


def _controls(throttle: float = 0.0):
    hud = SimpleNamespace(clear_toasts=lambda: None)
    scene = SimpleNamespace(throttle=throttle, steer=0.0, cam=SimpleNamespace(zoom_input=0.0), hud=hud,
                            hud_visible=True, hud_note=0.0, world=SimpleNamespace(vessel=SimpleNamespace()))
    return scene, FlightControls(scene)


def test_up_and_down_throttle_like_w_and_s(monkeypatch):
    b = Bindings()
    assert b.keys("throttle_up")[0] == pygame.K_w and b.keys("throttle_down")[0] == pygame.K_s   # the caps stay
    assert b.cap("throttle_up") == "W" and b.cap("throttle_down") == "S"
    rates = {}
    for key in (pygame.K_UP, pygame.K_w):
        scene, controls = _controls()
        monkeypatch.setattr(flight_controls.pygame.key, "get_pressed", lambda key=key: Held(key))
        for _ in range(30):                                      # held for half a second
            controls.update(FRAME)
        rates[key] = scene.throttle
    assert rates[pygame.K_UP] > 0.0 and rates[pygame.K_UP] == pytest.approx(rates[pygame.K_w])
    scene, controls = _controls(throttle=1.0)
    monkeypatch.setattr(flight_controls.pygame.key, "get_pressed", lambda: Held(pygame.K_DOWN))
    for _ in range(30):
        controls.update(FRAME)
    assert scene.throttle < 1.0


def test_no_key_is_bound_twice_in_a_context_with_the_arrows():
    """Up and Down are the throttle's in flight, a choice's in a story, the menu's on the lid: separate contexts."""
    b = Bindings()
    assert b.pressed(keydown(pygame.K_UP), "flight") == "throttle_up"
    assert b.pressed(keydown(pygame.K_DOWN), "flight") == "throttle_down"
    assert b.pressed(keydown(pygame.K_UP), "story") == "choice_up"
    assert b.pressed(keydown(pygame.K_DOWN), "story") == "choice_down"
    assert b.pressed(keydown(pygame.K_UP), "menu") == "menu_up"
    for context in ("flight_card", "story_hint", "story_end", "workshop", "controls"):
        assert b.pressed(keydown(pygame.K_UP), context) is None, context
        assert b.pressed(keydown(pygame.K_DOWN), context) is None, context


# ---------------------------------------------------------------------------- a story's choices
class _Renderer:
    exposure = 1.0

    def set_terrain(self, *_a) -> None:
        pass

    def release_sprite(self, *_a) -> None:
        pass


class _App:
    """Just what StoryScene uses: no window, no GL (tests/test_story_ui.py has the same)."""

    def __init__(self, size=(1024, 576)):
        self.size = size
        self.renderer = _Renderer()
        self.audio = AudioEngine(enabled=False)
        self.session = Session.start()
        self.options = SimpleNamespace(story=None)
        self.scene = None

    def has_scene(self, name: str) -> bool:
        return name == "story"

    def switch(self, name: str, **kwargs) -> None:
        from game.scenes.story import StoryScene
        scene = StoryScene()
        scene.enter(self, **kwargs)
        self.scene = scene

    def quit(self) -> None:
        pass


def _at_first_choice(story: str = "frost_morning"):
    """A run of the story, Space pressed through its lines until its first menu is up."""
    app = _App()
    app.switch("story", story=story)
    for _ in range(2000):
        sc = app.scene
        sc.update(FRAME)
        p = sc.player
        if p is not None and p.menu is not None:
            return app, sc, p
        sc.handle_event(keydown(pygame.K_SPACE))
    raise AssertionError("no choice in the story")


def _after(sc) -> tuple:
    """Where a run is after a choice: the line on screen (or the menu's first choice) and the run's state."""
    p = sc.player
    shown = p.line.text if p.line is not None else p.menu.choices[0].text if p.menu is not None else None
    return shown, p.runner.knot, sc.state.to_dict()


def _answered_with(digit: int) -> tuple:
    _, ref, _p = _at_first_choice()
    ref.handle_event(keydown(pygame.K_0 + digit))
    return _after(ref)


def test_down_then_enter_answers_a_story_choice():
    app, sc, p = _at_first_choice()
    menu = p.menu
    assert len(menu.choices) >= 2 and sc.hover is None          # on the keyboard nothing is lit at first
    sc.handle_event(keydown(pygame.K_DOWN))
    assert sc.hover == 0                                        # Down lights the first choice ...
    sc.handle_event(keydown(pygame.K_DOWN))
    assert sc.hover == 1                                        # ... and the next
    sc.handle_event(keydown(pygame.K_UP))
    sc.handle_event(keydown(pygame.K_UP))
    assert sc.hover == len(menu.choices) - 1                    # round the top end
    sc.handle_event(keydown(pygame.K_DOWN))
    sc.handle_event(keydown(pygame.K_DOWN))
    assert sc.hover == 1
    sc.handle_event(keydown(pygame.K_RETURN))
    assert p.menu is not menu                                   # answered ...
    assert _after(sc) == _answered_with(2) != _answered_with(1)     # ... with choice 2, the one lit
    assert sc.hover is None and not sc._key_hover


def test_up_lights_the_last_choice_and_space_picks_it():
    app, sc, p = _at_first_choice()
    menu = p.menu
    sc.handle_event(keydown(pygame.K_UP))
    assert sc.hover == len(menu.choices) - 1
    sc.handle_event(keydown(pygame.K_SPACE))
    assert p.menu is not menu and _after(sc) == _answered_with(len(menu.choices))


def test_space_never_picks_a_choice_the_mouse_rests_on():
    app, sc, p = _at_first_choice()
    menu = p.menu
    sc.choice_rects = [pygame.Rect(10, 10 + 20 * i, 100, 16) for i in range(len(menu.choices))]
    k = 2                                                       # 1024 x 576: two screen pixels a logical one
    sc.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(20 * k, 32 * k), rel=(0, 0), buttons=(0, 0, 0)))
    assert sc.hover == 1 and not sc._key_hover
    for key in (pygame.K_SPACE, pygame.K_RETURN):
        sc.handle_event(keydown(key))
        assert p.menu is menu                                   # the mouse resting there is no answer
    sc.handle_event(keydown(pygame.K_DOWN))                     # the arrows carry on from what is lit
    assert sc.hover == 2 % len(menu.choices) and sc._key_hover
    sc.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(20 * k, 12 * k), rel=(0, 0), buttons=(0, 0, 0)))
    assert sc.hover == 0 and not sc._key_hover                  # the mouse moved: it has the highlight again
    sc.handle_event(keydown(pygame.K_SPACE))
    assert p.menu is menu


# ---------------------------------------------------------------------------- R3 on a pad
def test_the_zoom_sticks_click_no_longer_hides_the_hud():
    class Source:
        def pads(self):
            return []

        def press_of(self, event):
            return (event.family, event.inp) if event.type == pygame.USEREVENT else None

    assert defaults.PAD["hide_hud"] == ()
    for family in ("playstation", "xbox"):
        b = Bindings()
        b.pad = Source()
        r3 = pygame.event.Event(pygame.USEREVENT, family=family, inp="r3")
        assert b.pressed(r3, "flight") is None                  # pressing the zoom stick in does nothing
        assert b.cap("hide_hud", family) == ""                  # the Controls page shows it unset ...
        assert b.rebind("hide_hud", family, "r3") is None       # ... and can still set it
        assert b.pressed(r3, "flight") == "hide_hud"
    words = key_words.words("playstation", Bindings().cap)
    assert key_words.fill(strings.HUD_HIDDEN, words) == "HUD hidden. H on the keyboard brings it back."
