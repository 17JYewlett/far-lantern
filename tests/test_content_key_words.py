"""Key words in sentences (game/content/key_words.py): each device's words, and the lint that keeps keys as key words."""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content import key_words, strings  # noqa: E402
from game.content.story import paths, stories  # noqa: E402
from game.content.story.lint import lint  # noqa: E402
from game.content.story.script import parse_text  # noqa: E402
from game.input import actions  # noqa: E402
from game.input.bindings import Bindings  # noqa: E402
from game.input.defaults import PAD_INPUTS  # noqa: E402


def say(text: str, device: str, b: Bindings | None = None) -> str:
    return key_words.fill(text, key_words.words(device, (b or Bindings()).cap))


def test_a_sentence_says_the_keys_of_the_device_in_use():
    line = "{key:stage} lights the engine. Then {key:warp_faster}, and {key:cut_engine}."
    assert say(line, "keyboard") == "Space lights the engine. Then the full stop key, and X."
    assert say(line, "playstation") == "Cross lights the engine. Then R1, and Circle."
    assert say(line, "xbox") == "A lights the engine. Then RB, and B."
    assert say(line, "generic") == say(line, "xbox")                # any other pad says Xbox's words
    assert key_words.keyboard(line) == say(line, "keyboard")         # the default words, without the bindings


def test_a_key_word_that_opens_a_sentence_gets_a_capital():
    assert say("{key:warp_faster}, for faster time. {key:warp_slower} slows it.", "keyboard") == \
        "The full stop key, for faster time. The comma key slows it."
    assert say("Hold {key:steer_left} or {key:steer_right}.", "playstation") == "Hold stick left or stick right."


def test_a_template_doubles_its_braces_and_fill_reads_both():
    said = strings.ESCAPING.format(body="Tarn")                      # str.format leaves the key word for the scene
    assert key_words.keyboard(said) == "You are leaving Tarn for good. X cuts the engine."
    assert say("{{key:map}} or {key:map}", "xbox") == "The View button or the View button"


def test_a_rebound_key_an_unset_button_esc_and_an_unknown_id():
    b = Bindings()
    b.rebind("parachute", "keyboard", pygame.K_p)
    assert say("{key:parachute} for the chute.", "keyboard", b) == "P for the chute."
    assert say("Or {key:restart} to try again.", "playstation") == "Or R on the keyboard to try again."   # no button
    assert say(strings.MENU_ESC_AGAIN, "keyboard").startswith("Esc again for the menu.")
    assert say(strings.MENU_ESC_AGAIN, "playstation").startswith("The Options button again for the menu.")
    assert say("{key:nope} stays", "keyboard") == "{key:nope} stays"             # left for the lint to find


def test_the_word_tables_cover_the_defaults():
    b = Bindings()
    for action in actions.ALL:
        assert key_words.DEFAULT_CAPS.get(action, "") == b.cap(action, "keyboard"), action
    for family in ("playstation", "xbox"):
        assert set(PAD_INPUTS) <= set(strings.PAD_WORDS[family]), family


def test_a_line_costs_what_the_keyboard_says():
    assert paths.line_cost("{key:warp_faster} speeds up time.") == paths.line_cost("the full stop key speeds up time.")


TEA = open(stories.get("round_before_tea").script_path, encoding="utf-8").read()


@pytest.mark.parametrize("old, new, fragment", [
    ("{key:parachute} for the chute, please", "C for the chute, please", "'C' names a key"),
    ("{key:story_retry} to fly again", "R to fly again", "'R' names a key"),
    ("{key:stage} lights the engine", "Space lights the engine", "'Space' names a key"),
    ("{key:warp_faster} speeds up time", "The full stop key speeds up time", "names a key"),
    ("{key:parachute} for the chute, please", "{key:parashoot} for the chute, please", "names no action"),
    ("{key:parachute} for the chute, please", "{parachute} for the chute, please", "a brace that is not a key word"),
])
def test_the_lint_wants_every_key_as_a_key_word(old, new, fragment):
    assert lint(parse_text(TEA, "round_before_tea"), "round_before_tea") == []
    bad = TEA.replace(old, new, 1)
    assert bad != TEA
    found = [p.message for p in lint(parse_text(bad, "round_before_tea"), "round_before_tea")]
    assert any(fragment in m for m in found), found
