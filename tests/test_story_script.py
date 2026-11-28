"""Story script format: every line type, the immutable model, every parse error with its line number."""
from __future__ import annotations

import dataclasses
import subprocess
import sys
from pathlib import Path

import pytest

from game.content.story import script as sc
from game.content.story.script import (Command, ConditionalJump, Jump, Line, Menu, ScriptError, load,
                                       parse_text)

ROOT = Path(__file__).resolve().parents[1]

SAMPLE = """\
# A comment before any knot.

=== shop_night
@backdrop shop night
TALLOW: Ah. The new hands. Can you fly?
   TALLOW (warm):   Trying is how the rest of us started.
NARRATOR: The kettle ticks as it cools.
* I can fly. -> can_fly
# a comment between choices
* I can try. -> can_try @if not flown and tries >= 2
* Leave. -> END

=== can_fly
@set flown
@set tries 3
@add tries -1
@if flown and tries > 1 -> can_try
YOU (bright): Off we go.
-> END

=== can_try
@title Day one
-> END
"""


def parse(text: str, stem: str = "demo"):
    return parse_text(text, stem)


def error_line(text: str) -> tuple[int, str]:
    with pytest.raises(ScriptError) as info:
        parse(text)
    err = info.value
    assert str(err) == f"{err.path}:{err.line}: {err.message}"
    return err.line, err.message


# ------------------------------------------------------------------ line types
def test_every_line_type_parses_into_the_model():
    s = parse(SAMPLE)
    assert list(s.knots) == ["shop_night", "can_fly", "can_try"]
    shop = s.knot("shop_night")
    assert shop.source_line == 3
    kinds = [type(n) for n in shop.nodes]
    assert kinds == [Command, Line, Line, Line, Menu]
    backdrop, l1, l2, narr, menu = shop.nodes
    assert backdrop == Command("backdrop", ("shop", "night"), 4)
    assert (l1.speaker, l1.mood, l1.text, l1.line_id, l1.source_line) == (
        "TALLOW", None, "Ah. The new hands. Can you fly?", "demo.shop_night.1", 5)
    assert (l2.speaker, l2.mood, l2.text, l2.line_id) == (
        "TALLOW", "warm", "Trying is how the rest of us started.", "demo.shop_night.2")
    assert (narr.speaker, narr.line_id) == ("NARRATOR", "demo.shop_night.3")
    assert [c.text for c in menu.choices] == ["I can fly.", "I can try.", "Leave."]
    assert [c.target for c in menu.choices] == ["can_fly", "can_try", "END"]
    assert [c.source_line for c in menu.choices] == [8, 10, 11]
    assert menu.choices[0].condition is None
    cond = menu.choices[1].condition
    assert cond.text == "not flown and tries >= 2"
    assert [(t.var, t.op, t.value) for t in cond.terms] == [("flown", "not", 0), ("tries", ">=", 2)]


def test_commands_jumps_and_conditional_jumps():
    fly = parse(SAMPLE).knot("can_fly")
    assert fly.nodes[0] == Command("set", ("flown",), 14)
    assert fly.nodes[1] == Command("set", ("tries", "3"), 15)
    assert fly.nodes[2] == Command("add", ("tries", "-1"), 16)
    assert fly.nodes[0].builtin and not parse(SAMPLE).knot("can_try").nodes[0].builtin
    cj = fly.nodes[3]
    assert isinstance(cj, ConditionalJump) and cj.target == "can_try" and cj.source_line == 17
    assert cj.condition.variables == ("flown", "tries")
    assert fly.nodes[-1] == Jump("END", 19)
    title = parse(SAMPLE).knot("can_try").nodes[0]
    assert title.verb == "title" and title.text == "Day one"


def test_line_ids_count_spoken_lines_per_knot_and_can_be_looked_up():
    s = parse(SAMPLE, "frost_morning")
    ids = [ln.line_id for ln in s.lines()]
    assert ids == ["frost_morning.shop_night.1", "frost_morning.shop_night.2", "frost_morning.shop_night.3",
                   "frost_morning.can_fly.1"]
    assert s.line("frost_morning.can_fly.1").text == "Off we go."
    with pytest.raises(KeyError):
        s.line("frost_morning.can_fly.2")


@pytest.mark.parametrize("cond, values, expected", [
    ("a", {}, False), ("a", {"a": 2}, True), ("not a", {}, True), ("not a", {"a": 1}, False),
    ("a >= 2", {"a": 2}, True), ("a > 2", {"a": 2}, False), ("a < 0", {"a": -1}, True),
    ("a <= -1", {"a": -1}, True), ("a == 3", {"a": 3}, True), ("a != 3", {"a": 3}, False),
    ("a and b", {"a": 1}, False), ("a and b", {"a": 1, "b": 1}, True),
    ("a and not b and c>=2", {"a": 1, "c": 2}, True),
])
def test_conditions(cond, values, expected):
    s = parse(f"=== k\n@if {cond} -> k2\n-> END\n=== k2\n-> END\n")
    assert s.knot("k").nodes[0].condition.holds(values) is expected


def test_the_model_is_immutable():
    s = parse(SAMPLE)
    with pytest.raises(TypeError):
        s.knots["new"] = s.knot("can_try")              # a read-only mapping
    with pytest.raises(dataclasses.FrozenInstanceError):
        s.knot("can_try").nodes[0].verb = "wait"
    assert isinstance(s.knot("can_try").nodes, tuple)


def test_end_lines_cover_trailing_comments_and_blanks():
    s = parse(SAMPLE)
    assert s.knot("shop_night").end_line == 12          # the blank line before "=== can_fly"
    assert s.knot("can_try").end_line == 23


def test_byte_order_mark_and_crlf_are_fine():
    s = parse("﻿=== a\r\nTALLOW: Hi.\r\n-> END\r\n")
    assert s.knot("a").nodes[0].text == "Hi."


def test_only_newlines_end_a_line():
    # str.splitlines() also breaks at U+2028, U+0085 and form feeds, which no editor shows as a new line:
    # the text was cut in two and every line number after it was off by one.
    text = "=== a\nTALLOW: One two\x0cthree\x85four.\n-> nope\n"
    line, message = error_line(text)
    assert (line, "no knot named 'nope'" in message) == (3, True)
    s = parse("=== a\rTALLOW: Old Mac line ends.\r-> END\r")
    assert s.knot("a").nodes[0].source_line == 2 and len(s.source) == 3


def test_knot_names_follow_the_spec_pattern_even_and_or_not():
    s = parse("=== a\n-> and\n=== and\n-> not\n=== not\n-> END\n")      # [a-z][a-z0-9_]* is the whole rule
    assert list(s.knots) == ["a", "and", "not"]


def test_load_reads_utf8_and_uses_the_stem(tmp_path):
    p = tmp_path / "frost_morning.story"
    p.write_text("=== shop\nGAUGE: Minus four, °C. Brr.\n-> END\n", encoding="utf-8")
    s = load(p)
    assert s.stem == "frost_morning" and s.path == str(p)
    assert next(s.lines()).line_id == "frost_morning.shop.1"
    bad = tmp_path / "bad.story"
    bad.write_bytes(b"=== a\nTALLOW: \xff\xfe\n-> END\n")
    with pytest.raises(ScriptError, match="not UTF-8"):
        load(bad)


# ---------------------------------------------------------------------- errors
@pytest.mark.parametrize("text, line, fragment", [
    ("TALLOW: Hi.\n", 1, "outside a knot"),
    ("# c\n\n=== Shop\n-> END\n", 3, "knot name"),
    ("=== \n-> END\n", 1, "needs a name"),
    ("=== a\n-> END\n=== a\n-> END\n", 3, "already a knot named 'a'"),
    ("=== a\n=== b\n-> END\n", 1, "empty"),
    ("=== a\nTALLOW: Hi.\n\n# trailing\n", 2, "runs off its end"),
    ("=== a\n@set x\n=== b\n-> END\n", 2, "runs off its end"),
    ("=== a\n* Only one. -> END\n", 2, "at least two choices"),
    ("=== a\n* One. -> END\n* Two. -> END\nTALLOW: More?\n", 4, "a menu ends its knot"),
    ("=== a\n* One. -> END\n* Two. -> END\n-> END\n", 4, "a menu ends its knot"),
    ("=== a\n* No arrow\n* Two. -> END\n", 2, "a choice is"),
    ("=== a\n* -> END\n* Two. -> END\n", 2, "needs some text"),
    ("=== a\n* One. -> END @if\n* Two. -> END\n", 2, "needs a condition"),
    ("=== a\n* One. @if seen -> END\n* Two. -> END\n", 2, "after the knot"),     # not a choice that reads "@if seen"
    ("=== a\n* One. -> END\n* Two. -> nowhere\n", 3, "no knot named 'nowhere'"),
    ("=== a\n-> b c\n", 2, "exactly one knot name"),
    ("=== a\n->\n", 2, "exactly one knot name"),
    ("=== a\n-> Bad\n", 2, "not a knot name"),
    ("=== a\nTALLOW: Hi.\n-> missing\n", 3, "no knot named 'missing'"),
    ("=== a\ntallow: hi\n-> END\n", 2, "can't read this line"),
    ("=== a\nJust some words\n-> END\n", 2, "can't read this line"),
    ("=== a\nTALLOW:   \n-> END\n", 2, "nothing to say"),
    ("=== a\nTALLOW (): Hi.\n-> END\n", 2, "empty mood"),
    ("=== a\n@set\n-> END\n", 2, "@set takes"),
    ("=== a\n@set x y\n-> END\n", 2, "not a whole number"),
    ("=== a\n@set X\n-> END\n", 2, "not a variable name"),
    ("=== a\n@add x\n-> END\n", 2, "@add takes"),
    ("=== a\n@add x 1.5\n-> END\n", 2, "@add takes"),
    ("=== a\n@if x\n-> END\n", 2, "needs a jump"),
    ("=== a\n@if -> END\n-> END\n", 2, "needs a condition"),
    ("=== a\n@if held = 1 -> END\n-> END\n", 2, "can't read the condition"),
    ("=== a\n@if held >= one -> END\n-> END\n", 2, "not a whole number"),
    ("=== a\n@if held and -> END\n-> END\n", 2, "can't read the condition"),
    ("=== a\n@if not -> END\n-> END\n", 2, "not a variable name"),
    ("=== a\n@if x -> nope\n-> END\n", 2, "no knot named 'nope'"),
    ("=== a\n@Wait 2\n-> END\n", 2, "not a command name"),
    ("=== a\n@\n-> END\n", 2, "not a command name"),
    ("# only comments\n\n", 1, "no knots"),
])
def test_parse_errors_name_the_line(text, line, fragment):
    got_line, message = error_line(text)
    assert got_line == line
    assert fragment in message


def test_the_file_and_line_lead_the_message(tmp_path):
    p = tmp_path / "frost_morning.story"
    p.write_text("=== intro\nTALLOW: Hi.\n-> nowhere\n", encoding="utf-8")
    with pytest.raises(ScriptError) as info:
        load(p)
    assert str(info.value).startswith(f"{p}:3: ")


def test_a_bad_stem_is_refused():
    with pytest.raises(ScriptError, match="file name"):
        parse_text("=== a\n-> END\n", "Frost Morning")


def test_parse_text_labels_messages_with_the_stem_by_default():
    with pytest.raises(ScriptError) as info:
        parse_text("oops\n", "frost_morning")
    assert str(info.value).startswith("frost_morning.story:1: ")


def test_end_is_a_reserved_target_not_a_knot():
    s = parse("=== a\n* Go. -> END\n* Stay. -> a\n")
    assert s.knot("a").nodes[0].choices[0].target == sc.END


# ------------------------------------------------------------- import hygiene
def test_importing_the_story_package_loads_neither_pygame_nor_moderngl():
    code = ("import sys, game.content.story, game.content.story.lint, game.content.story.cast; "
            "print(sorted(m for m in ('pygame', 'moderngl') if m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"
