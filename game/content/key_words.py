"""Key words: the keys and buttons a sentence names, said in the words of the device in use.

A sentence writes a key as a key word, `{key:ACTION}`, ACTION an action id from
game/input/actions.py (or `esc`, the App's Esc key, which is Options / Menu on a pad):

    TALLOW: {key:stage} lights the engine.     "Space lights the engine."  "Cross lights the engine."
    {key:story_retry} to try again.            "R to try again."           "A to try again."
    {key:warp_faster}, for faster time.        "The full stop key, for faster time."   "R1, for faster time."

    fill(text, word)          the text with each key word replaced by word(action); a key word that opens a
                              sentence gets a capital. The scene gives the word function (game/scenes/key_text.py
                              builds it from the run's bindings and the device in use)
    words(device, cap)        a word function for a device, from cap(action, device) -> "Space", "pad:south" or
                              "" (Bindings.cap)
    keyboard(text)            the text with the default keyboard words: what the story lint and
                              paths.line_cost measure, and what the tests compare
    actions_in(text)          the action ids a text's key words name
    KNOWN                     every id a key word may name

In a str.format template (a string with {fields} that code fills with str.format before showing it:
strings.ESCAPING, the report card's rule hints, text.OBJECTIVES), write a key word with doubled
braces, `{{key:cut_engine}}`, so it survives the format; `fill` reads both forms.

The words are strings.KEY_WORDS (a keyboard key by its cap: "Space", "the full stop key"; a key not
listed is said as its cap: "Z", "Enter") and strings.PAD_WORDS (per pad family, by SDL's input name:
"Cross", "Triangle", "R2"; "A", "Y", "RT"). An action a pad has no button for is said as its key "on
the keyboard" (strings.KEY_WORD_ON_KEYBOARD), which is true: the keyboard is read all the time.

Pure: no pygame. From game/input it imports only actions.py (docs/IMPLEMENTATION_PLAN.md, Stage 7.5).
"""
from __future__ import annotations

import re
from typing import Callable

from game.content import strings
from game.input import actions

Word = Callable[[str], str]

# The App's own keys a sentence may name: (keyboard cap, pad input). They are never actions.
APP_KEYS: dict[str, tuple[str, str]] = {"esc": ("Esc", "start")}
KNOWN: frozenset[str] = frozenset(actions.ALL) | frozenset(APP_KEYS)

# A key word, `{key:stage}`, or doubled as a str.format template writes it, `{{key:stage}}`.
TOKEN = re.compile(r"\{\{key:([A-Za-z0-9_]*)\}\}|\{key:([A-Za-z0-9_]*)\}")
_SENTENCE_END = re.compile(r"(?:^|[.!?]\s+|\n)[\"'(\[‘“]*$")

# Every action's default keyboard cap (the first key of game/input/defaults.KEYBOARD, as Bindings.cap names it;
# a test checks they agree). Pure, so the lint and paths.line_cost can fill a line without the bindings.
DEFAULT_CAPS: dict[str, str] = {
    "stage": "Space", "steer_left": "A", "steer_right": "D", "throttle_up": "W", "throttle_down": "S",
    "full_throttle": "Z", "cut_engine": "X", "sas": "T", "warp_slower": ",", "warp_faster": ".",
    "zoom_in": "=", "zoom_out": "-", "map": "M", "escape_tower": "E", "parachute": "C",
    "hide_hud": "H", "hide_hints": "K", "restart": "R", "to_workshop": "B",
    "card_carry_on": "Space", "card_again": "R", "card_workshop": "B",
    "story_retry": "R", "story_skip": "G", "story_end_menu": "Enter", "story_end_again": "R",
    **{f"part_{n}": str(n % 10) for n in range(1, 11)},
    "mirror": "M", "rename": "Tab", "next_goal": "G", "launch": "Enter",
    **{f"kit_{n}": str(n) for n in range(10)},
    "menu_up": "Up", "menu_down": "Down", "menu_choose": "Enter", "menu_back": "Backspace",
    "picker_restart": "R", "story_next": "Space",
    **{f"choice_{n}": str(n) for n in range(1, 10)},
    "choice_up": "Up", "choice_down": "Down",
    "tab_prev": "Left", "tab_next": "Right",
}


def actions_in(text: str) -> list[str]:
    """The ids the text's key words name, in order (unknown ones too: the lint reports them)."""
    return [m.group(1) if m.group(1) is not None else m.group(2) for m in TOKEN.finditer(text or "")]


def fill(text: str, word: Word) -> str:
    """The text with every key word replaced by word(action). A key word that opens a sentence (the text's
    start, or after . ! ? and a space) is given a capital. An unknown id is left as it is, for the lint."""
    if not text or "{" not in text:
        return text
    out: list[str] = []
    last = 0
    for m in TOKEN.finditer(text):
        out.append(text[last:m.start()])
        action = m.group(1) if m.group(1) is not None else m.group(2)
        said = word(action) if action in KNOWN else m.group(0)
        if said and action in KNOWN and _SENTENCE_END.search("".join(out)):
            said = said[:1].upper() + said[1:]
        out.append(said)
        last = m.end()
    out.append(text[last:])
    return "".join(out)


def keyboard_word(cap: str) -> str:
    """A keyboard key in a sentence, by its cap: strings.KEY_WORDS, or the cap itself ("Z", "Enter")."""
    return strings.KEY_WORDS.get(cap, cap)


def pad_word(device: str, inp: str) -> str:
    """A pad input in a sentence ("south" -> "Cross" or "A"): PlayStation's words, or Xbox's for any other pad."""
    table = strings.PAD_WORDS.get(actions.table_for(device) if device != "keyboard" else "xbox", {})
    return table.get(inp, inp)


def words(device: str, cap: Callable[[str, str], str]) -> Word:
    """The word function for a device. `cap(action, device)` gives the cap the scenes draw (Bindings.cap): a key's
    name, "pad:<input>", or "" when the action is not set there."""
    on_pad = device != "keyboard"

    def word(action: str) -> str:
        if action in APP_KEYS:
            key, inp = APP_KEYS[action]
            return pad_word(device, inp) if on_pad else keyboard_word(key)
        now = cap(action, device)
        if now.startswith("pad:"):
            return pad_word(device, now[4:])
        if now:
            return keyboard_word(now)
        other = cap(action, "xbox" if not on_pad else "keyboard")      # set only on the other device
        if other.startswith("pad:"):
            return strings.KEY_WORD_ON_PAD.format(key=pad_word("xbox", other[4:]))
        if other:
            return strings.KEY_WORD_ON_KEYBOARD.format(key=keyboard_word(other))
        return strings.KEY_WORD_UNSET

    return word


def _default_cap(action: str, device: str) -> str:
    return DEFAULT_CAPS.get(action, "") if device == "keyboard" else ""


KEYBOARD: Word = words("keyboard", _default_cap)


def keyboard(text: str) -> str:
    """The text with the default keyboard words ("Space", "the full stop key")."""
    return fill(text, KEYBOARD)
