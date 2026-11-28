"""The lint's key word check: every key a player reads is a key word, `{key:ACTION}` (game/content/key_words.py).

In every spoken line, choice and @title:

- every key word names an action id from game/input/actions.py, or `esc` (key_words.KNOWN)
- no brace appears that is not part of a key word (no script used braces before key words)
- no key is named bare where a key word belongs (_BARE_KEYS): "Space", the full stop or comma key, or a
  lone capital letter ("C for the chute", "R to fly again", "Plume, then E"). "A" and "I" are words, so a
  lone A counts only before "to" or "is"; "Space" before a capitalised word is a name, not the key

So a line says the player's own key or button: "{key:parachute} for the chute" is "C for the chute" on the
keyboard and "D-pad down for the chute" on a pad.
"""
from __future__ import annotations

import re

from game.content import key_words
from game.content.story.lint import Report
from game.content.story.script import Command, Line, Menu

# Keys named bare where a key word belongs, in what the player reads (key words taken out first).
_BARE_KEYS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?<![A-Za-z0-9])Space(?![A-Za-z0-9])(?!\s+[A-Z])"),
    re.compile(r"\b(?:full stop|comma) key\b|\bthe (?:full stop|comma)\b", re.IGNORECASE),
    re.compile(r"(?<![A-Za-z0-9'’+-])A(?=\s+(?:to|is)\b)"),
    re.compile(r"(?<![A-Za-z0-9'’+-])[B-HJ-Z](?![A-Za-z0-9'’+-])"),
)


def check_key_words(rep: Report) -> None:
    """Every key a player reads is a key word for a known action, and none is named bare."""
    for knot in rep.script.knots.values():
        for node in knot.nodes:
            if isinstance(node, Line):
                check_text(rep, node.text, node.source_line)
            elif isinstance(node, Menu):
                for c in node.choices:
                    check_text(rep, c.text, c.source_line)
            elif isinstance(node, Command) and node.verb == "title":
                check_text(rep, node.text, node.source_line)


def check_text(rep: Report, text: str, line: int) -> None:
    for action in key_words.actions_in(text):
        if action not in key_words.KNOWN:
            rep.add(line, f"'{{key:{action}}}' names no action: use an action id from game/input/actions.py "
                          "(for example {key:stage}, {key:parachute}, {key:story_retry}) or {key:esc}")
    rest = key_words.TOKEN.sub(" ", text)
    if "{" in rest or "}" in rest:
        rep.add(line, "a brace that is not a key word: write a key as {key:ACTION}, and no other braces")
    for pattern in _BARE_KEYS:
        m = pattern.search(rest)
        if m:
            rep.add(line, f"'{m.group(0)}' names a key: write it as a key word, {{key:ACTION}} ({{key:stage}} "
                          "for Space, {key:parachute} for C), so the line says the player's own key or button")
            break
