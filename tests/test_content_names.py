"""Rocket names (game/content/names.py): the generator, the mark number, saving."""
from __future__ import annotations

import json
import random

from game.content import strings
from game.content.names import NameTag, full_name, random_base, roman


def test_roman_numerals():
    assert [roman(n) for n in (1, 2, 3, 4, 5, 9, 14, 40, 90, 400, 1994)] == [
        "I", "II", "III", "IV", "V", "IX", "XIV", "XL", "XC", "CD", "MCMXCIV"]
    assert roman(0) == "I" and roman(-3) == "I"         # there is no Mk 0


def test_a_name_is_an_adjective_and_a_noun_from_the_lists():
    rng = random.Random(3)
    for _ in range(50):
        adjective, noun = random_base(rng).split(" ")
        assert adjective in strings.NAME_ADJECTIVES and noun in strings.NAME_NOUNS


def test_names_are_repeatable_for_a_seed_and_varied_across_seeds():
    assert random_base(random.Random(7)) == random_base(random.Random(7))
    assert len({random_base(random.Random(seed)) for seed in range(40)}) > 20


def test_word_lists_are_usable():
    for words in (strings.NAME_ADJECTIVES, strings.NAME_NOUNS):
        assert len(words) >= 12 and len(set(words)) == len(words)
        assert all(w == w.strip() and w[0].isupper() and " " not in w for w in words)


def test_reroll_never_returns_the_same_name():
    rng = random.Random(1)
    tag = NameTag(base="Patient Kettle")
    for _ in range(30):
        before = tag.base
        tag.reroll(rng)
        assert tag.base != before


def test_full_name_carries_the_mark():
    assert full_name("Patient Kettle", 1) == "Patient Kettle Mk I"
    assert NameTag(base="Patient Kettle", mark=4).full == "Patient Kettle Mk IV"
    assert NameTag(base="Patient Kettle", mark=0).mark == 1


def test_mark_goes_up_once_when_a_flown_design_changes():
    tag = NameTag(base="Patient Kettle")
    assert not tag.note_edit("a")                       # never flown: edits are free
    assert not tag.note_edit("b")
    tag.note_flight("b")
    assert not tag.note_edit("b")                       # nothing changed since the flight
    assert tag.note_edit("c") and tag.mark == 2         # changed after flying: Mk II
    assert not tag.note_edit("d") and tag.mark == 2     # still the same visit to the workshop
    tag.note_flight("d")
    assert tag.note_edit("e") and tag.full == "Patient Kettle Mk III"


def test_reroll_keeps_the_mark_and_rename_starts_over():
    rng = random.Random(5)
    tag = NameTag(base="Patient Kettle", mark=3, flown="sig")
    tag.reroll(rng)
    assert tag.mark == 3 and tag.flown == "sig" and tag.base != "Patient Kettle"
    tag.rename(rng)
    assert tag.mark == 1 and tag.flown is None
    assert not tag.note_edit("anything")                # a brand-new rocket has not flown


def test_tag_round_trips_through_json():
    tag = NameTag(base="Humble Biscuit", mark=6, flown="pod@4,6;engine@4,0")
    again = NameTag.from_dict(json.loads(json.dumps(tag.to_dict())))
    assert again == tag


def test_broken_save_data_gives_a_fresh_name():
    rng = random.Random(2)
    for bad in (None, {}, {"base": ""}, {"base": 7, "mark": "x"}, "nonsense"):
        tag = NameTag.from_dict(bad, rng)
        assert tag.base and tag.mark == 1 and tag.flown is None
    assert NameTag.from_dict({"base": "Tidy Button", "mark": "3"}).full == "Tidy Button Mk III"


def test_default_tag_has_a_name():
    assert NameTag().full.endswith("Mk I") and len(NameTag().base.split(" ")) == 2
