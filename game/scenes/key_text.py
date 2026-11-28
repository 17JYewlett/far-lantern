"""Key words for the scenes: a sentence's {key:ACTION} said in the words of the device in use.

    key_text.word(app)          word(action) -> "Space", "Cross", "RT", "R on the keyboard"
    key_text.fill(app, text)    the sentence with its key words filled (game/content/key_words.py)

The words follow the run's bindings (app.session.bindings, so a rebound key is
said as it now is) and app.device (the keyboard, or the pad family whose
pictures are drawn). A stand-in App (a test's scene with no app) gets the
default keyboard words. Fill where the text is shown, once per line: a story
line picks its words when it starts typing, so a line on screen never changes
length (game/scenes/story.py).
"""
from __future__ import annotations

from typing import Any

from game.content import key_words
from game.input import bindings as input_bindings
from game.input import device as input_device


def word(app: Any) -> key_words.Word:
    """The word function for the device in use now."""
    return key_words.words(input_device.of(app), input_bindings.of(app).cap)


def fill(app: Any, text: str) -> str:
    """The text with its key words in the words of the device in use."""
    if not text or "{" not in text:
        return text
    return key_words.fill(text, word(app))
