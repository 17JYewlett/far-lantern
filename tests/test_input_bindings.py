"""One table of controls (game/input, Stage 7.5a): the defaults are the keys the code used, every key cap the
player reads names an action bound to that key, and Bindings presses, holds, draws caps, rebinds and saves."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content import strings  # noqa: E402
from game.content.story import text  # noqa: E402
from game.input import actions, defaults  # noqa: E402
from game.input.bindings import Bindings, key_for_cap, of  # noqa: E402
from game.scenes import flight_controls as keys  # noqa: E402
from game.scenes import flight_report, menu, story_director  # noqa: E402
from game.scenes.flight_controls import FlightControls  # noqa: E402
from game.scenes.menu_kits import TUTORIAL_KEY  # noqa: E402
from game.ui import builder, dialogue, style  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def keydown(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0)


def test_every_action_has_one_context_and_no_input_is_bound_twice_in_one():
    assert len(actions.ALL) == sum(len(a) for a in actions.ACTIONS.values())        # ids are unique
    assert set(defaults.KEYBOARD) == set(defaults.PAD) == set(actions.ALL)
    assert actions.HELD | actions.PILOT | actions.FIXED <= set(actions.ALL)
    b = Bindings()
    for device in actions.DEVICES:
        for context, acts in actions.ACTIONS.items():
            seen = [i for a in acts for i in b.inputs(a, device)]
            assert len(seen) == len(set(seen)), (device, context)
            reserved = defaults.RESERVED_KEYS if device == "keyboard" else defaults.RESERVED_PAD
            assert not set(seen) & set(reserved), (device, context)          # Esc, F3, F12 stay the App's
    assert all(i in defaults.PAD_INPUTS for row in defaults.PAD.values() for i in row)


def test_the_old_key_tuples_are_the_default_bindings():
    b = Bindings()
    assert keys.LAUNCH_OR_STAGE == b.keys("stage") == (pygame.K_SPACE,)
    assert keys.STEER_LEFT == (pygame.K_a, pygame.K_LEFT) and keys.RESTART == (pygame.K_r,)
    assert set(keys.PILOT_KEYS) == {k for a in actions.PILOT for k in b.keys(a)}
    assert flight_report.DISMISS_KEYS == (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)
    assert story_director.RETRY_KEYS == (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER)
    assert story_director.SKIP_KEYS == (pygame.K_g,) and menu.RESTART_KEY == pygame.K_r
    assert menu.DIGITS[pygame.K_0] == menu.DIGITS[pygame.K_KP0] == TUTORIAL_KEY
    workshop = b.context_keys("workshop")
    assert {a: workshop[a] for a in builder.DEFAULT_KEYS} == builder.DEFAULT_KEYS     # the UI's own defaults agree


def _caps_read() -> dict[str, list[str]]:
    """Every default key cap the player reads, by the context it is pressed in."""
    flight = [cap for hints in (strings.HINTS_PAD, strings.HINTS_FLIGHT, strings.HINTS_CRASHED) for cap, _ in hints]
    flight += [strings.OPENING_HINT[0], strings.HINT_CHUTE[0], strings.HINT_ESCAPE[0], "H"]     # "H" brings the HUD back
    flight += [cap for cap, _ in text.CALLOUTS.values()]
    card = [cap for hints in (strings.REPORT_HINTS_CRASH, strings.REPORT_HINTS_LANDED, strings.REPORT_HINTS_ADRIFT)
            for cap, _ in hints]
    labels = dialogue.LABELS
    return {
        "flight": flight,
        "flight_card": card,
        "story_hint": [story_director.RETRY_KEY_CAP, story_director.SKIP_KEY_CAP],
        "story_end": [labels["menu_key"], labels["again_key"]],
        "story": [labels["next_key"]] + [str(n) for n in range(1, 10)],
        "workshop": [style.LABELS[k] for k in ("launch_key", "mirror_key", "goal_key", "reroll_key")],
        "picker": [strings.PICKER_RESTART_KEY],
        "menu": [TUTORIAL_KEY, "1", "2"],
    }


def test_every_default_cap_names_an_action_bound_to_that_key():
    b = Bindings()
    for context, caps in _caps_read().items():
        for cap in caps:
            acts = defaults.CAP_ACTIONS[context].get(cap)
            assert acts, f"{cap!r} ({context}) stands for no action in defaults.CAP_ACTIONS"
            assert all(actions.context_of(a) == context for a in acts), (context, cap)
            assert b.caps(acts) == cap, (context, cap)                         # the cap drawn is the cap written
            for token, action in zip(cap.split(), acts, strict=True):
                assert key_for_cap(token) in b.keys(action), (context, cap, action)
    for cap in (strings.MENU_QUIT_KEY, strings.MENU_BACK_KEY):
        assert cap in defaults.APP_CAPS                                           # Esc: the App's, not an action


def test_pressed_asks_one_context_and_held_reads_the_keys_on_every_call(monkeypatch):
    b = Bindings()
    space = keydown(pygame.K_SPACE)
    assert (b.pressed(space, "flight"), b.pressed(space, "flight_card"), b.pressed(space, "story_hint")) == \
        ("stage", "card_carry_on", "story_retry")
    assert b.pressed(keydown(pygame.K_q), "flight") is None
    assert b.pressed(pygame.event.Event(pygame.MOUSEMOTION, pos=(0, 0), rel=(0, 0), buttons=(0, 0, 0)), "menu") is None
    down: set[int] = set()

    class Held:
        def __getitem__(self, key):
            return key in down

    monkeypatch.setattr(pygame.key, "get_pressed", lambda: Held())
    assert not b.held("throttle_up")
    down.add(pygame.K_RSHIFT)
    assert b.held("throttle_up") and b.amount("throttle_up") == 1.0 and not b.held("throttle_down")


def test_caps_follow_the_device_and_a_rebind():
    b = Bindings()
    assert b.swap_caps(strings.HINTS_FLIGHT, "flight") == strings.HINTS_FLIGHT    # no visible change on the keyboard
    assert (b.cap("stage", "playstation"), b.cap("card_again", "xbox"), b.cap("restart", "xbox")) == \
        ("pad:south", "pad:north", "")
    assert b.caps(("steer_left", "steer_right"), "xbox") == "pad:lstick"          # the stick, not two arrows
    pad = dict(b.swap_caps(strings.HINTS_FLIGHT, "flight", "generic"))             # any other pad: the Xbox table
    assert pad["pad:south"] == "Next stage" and "Retry" not in pad.values()        # R is not set on a pad
    b.rebind("stage", "keyboard", pygame.K_q)
    assert b.swap_cap(strings.OPENING_HINT, "flight") == ("Q", strings.OPENING_HINT[1])
    assert b.swap_cap(("Esc", "Quit"), "menu") == ("Esc", "Quit")                  # an App key stays as it is


def test_rebind_swaps_a_clash_refuses_app_inputs_and_round_trips():
    b = Bindings()
    assert b.rebind("map", "keyboard", pygame.K_t) == "sas"                        # T was the steering help's
    assert b.keys("map") == (pygame.K_t,) and b.keys("sas") == (pygame.K_m,)
    assert b.rebind("steer_left", "keyboard", pygame.K_j) is None and b.keys("steer_left") == (pygame.K_j, pygame.K_LEFT)
    assert b.rebind("stage", "playstation", "west") == "sas" and b.inputs("sas", "playstation") == ("south",)
    assert b.inputs("stage", "xbox") == ("south",)                                 # each family has its own table
    for action, device, new in (("stage", "keyboard", pygame.K_ESCAPE), ("stage", "xbox", "start"),
                                ("menu_up", "keyboard", pygame.K_j), ("stage", "xbox", "nonsense")):
        with pytest.raises(ValueError):
            b.rebind(action, device, new)
    saved = b.to_dict()
    assert saved["keyboard"]["map"] == ["t"] and "stage" not in saved["keyboard"]  # only the changes are kept
    back = Bindings.from_dict(saved)
    assert back.tables == b.tables and back.pressed(keydown(pygame.K_t), "flight") == "map"
    odd = Bindings.from_dict({"keyboard": {"stage": ["escape"], "nope": ["a"], "map": "m", "sas": [],
                                           "menu_up": ["j"]}, "xbox": {"stage": ["start"]}, "pictures": "rainbow"})
    assert odd.tables == Bindings().tables and odd.pictures == "auto"              # bad rows keep their defaults
    clash = Bindings.from_dict({"keyboard": {"map": ["t"]}})                       # T is still the steering help's
    assert clash.keys("map") == (pygame.K_m,) and clash.keys("sas") == (pygame.K_t,)
    b.reset("keyboard")
    assert b.keys("map") == (pygame.K_m,) and b.inputs("stage", "playstation") == ("west",)


def test_a_pad_source_feeds_pressed_and_held(monkeypatch):
    class Pad:
        def __init__(self, values):
            self.values = values

        def value(self, inp):
            return self.values.get(inp, 0.0)

    class Source:
        def pads(self):
            return [("playstation", Pad({"r2": 0.4})), ("xbox", Pad({"r2": 0.9, "lstick_left": 0.7}))]

        def press_of(self, event):
            return ("playstation", event.inp) if event.type == pygame.USEREVENT else None

    class NoKeys:
        def __getitem__(self, key):
            return False

    b = Bindings()
    b.rebind("throttle_up", "xbox", "rstick_up")       # on the Xbox table only: its RT is zoom now
    b.pad = Source()
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: NoKeys())
    assert b.amount("throttle_up") == pytest.approx(0.4)        # each pad reads its own family's table
    assert b.amount("steer_left") == pytest.approx(0.7) and b.held("steer_left")
    assert b.pressed(pygame.event.Event(pygame.USEREVENT, inp="north"), "flight_card") == "card_again"


def test_the_scenes_read_the_runs_bindings():
    said = SimpleNamespace(toast=lambda *a, **k: None, play=lambda *a, **k: None)
    bindings = Bindings()
    bindings.rebind("map", "keyboard", pygame.K_q)
    toggled = []
    scene = SimpleNamespace(app=SimpleNamespace(session=SimpleNamespace(bindings=bindings)), hud=said, audio=said,
                            world=SimpleNamespace(vessel=None), take_over=lambda: None,
                            cam=SimpleNamespace(toggle_map=lambda: toggled.append(True)))
    controls = FlightControls(scene)
    controls.key_down(pygame.K_m)
    assert not toggled
    controls.handle_event(keydown(pygame.K_q))
    assert toggled == [True]
    assert of(None) is of(SimpleNamespace()) and of(scene.app) is bindings      # no session: the defaults
    pygame.font.init()
    ui = builder.BuilderUI((1280, 720), lambda part_id, size: pygame.Surface((size, size), pygame.SRCALPHA))
    ui.set_keys({"mirror": (pygame.K_q,)})
    assert ui.handle_event(keydown(pygame.K_q)).kind == "toggle_symmetry" and ui.handle_event(keydown(pygame.K_m)) is None


def test_the_action_list_imports_without_pygame():
    code = ("import sys; import game.input.actions; "
            "bad = [m for m in ('pygame', 'moderngl') if m in sys.modules]; print(bad); sys.exit(1 if bad else 0)")
    done = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
