"""The lint's word rules: real-world names, terms and dates, the dedication's exemption, and the FaceRules."""
from __future__ import annotations

import pytest

from test_story_lint import FROST, RED, line_at, line_of, messages, only, problems

from game.content.story.lint import ALLOWED_WORLDS, BANNED_TERMS


# ----------------------------------------------------- real-world terms
@pytest.mark.parametrize("term", BANNED_TERMS)
def test_every_banned_term_is_caught_in_any_case(term):
    bad = FROST.replace("Can you fly?", f"Can you fly like the {term.upper()}?")
    line, msg = only(bad, f"'{term}' is a real-world name")
    assert line == line_of(bad, "Can you fly like")


@pytest.mark.parametrize("sentence, caught", [
    ("Two shuttles left.", True), ("The astronauts' jars.", True), ("Kennedy's view.", True),
    ("The o ring is stiff.", True), ("O-rings and things.", True), ("Ask the oring maker.", True),
    ("An O–ring.", True), ("Two Starships.", True),
    ("A shuttlecock.", False), ("Rogersville.", False), ("Born in 19867.", False), ("Costs nothing.", False),
    ("Squares and nightmares.", False), ("A musket.", False), ("Flight 28.", False), ("In January, 2042.", False),
])
def test_banned_terms_match_whole_words_and_plurals(sentence, caught):
    bad = FROST.replace("Can you fly?", sentence)
    assert bool(problems(bad)) is caught, problems(bad)


@pytest.mark.parametrize("sentence", ["Launched on 28 January.", "January  28, at dawn.", "Like 51-L.",
                                      "Ask McAuliffe.", "From Cape Canaveral.", "Morton's shop.", "The SRBs.",
                                      "On 28th of Jan.", "Dated 28/01/86."])
def test_more_real_world_names_dates_and_places_are_caught(sentence):
    bad = FROST.replace("Can you fly?", sentence)
    assert len(problems(bad)) == 1 and "real-world name" in problems(bad)[0].message, problems(bad)


@pytest.mark.parametrize("world", ("Earth", "Europa"))
def test_frost_morning_may_name_its_worlds_but_nothing_else_real(world):
    """The person's decision (2026-11-28): Frost Morning may name the worlds it flies (Earth, Europa); real
    people, missions, dates, agencies and vehicles stay banned everywhere but the DRAFT dedication."""
    assert set(("Earth", "Europa")) <= set(ALLOWED_WORLDS)
    assert not any(t.lower() == world.lower() for t in BANNED_TERMS)
    ok = FROST.replace("Can you fly?", f"Can you fly to {world}? {world.upper()}'s sky is cold.")
    assert problems(ok) == []
    bad = FROST.replace("Can you fly?", f"Can you fly to {world} like NASA?")
    line, _ = only(bad, "'NASA' is a real-world name")
    assert line == line_of(bad, f"fly to {world} like")


def test_no_banned_term_matches_an_allowed_world():
    for world in ALLOWED_WORLDS:
        for sentence in (world, f"{world}'s air", f"two {world}s", world.upper()):
            assert problems(FROST.replace("Can you fly?", f"Over {sentence}.")) == [], (world, sentence)


def test_comments_are_checked_too():
    bad = FROST.replace("# frost morning, a placeholder", "# like the Challenger, a placeholder")
    assert only(bad, "'Challenger'")[0] == 1


def test_only_the_draft_block_in_the_credits_is_exempt():
    assert problems(FROST) == []                                 # Challenger and 1986 sit under the mark
    after = FROST.replace("NARRATOR: Made with care.", "NARRATOR: Made with care, not by NASA.")
    assert only(after, "'NASA'")[0] == line_of(after, "not by NASA")
    elsewhere = FROST.replace("Frost on everything.", "Frost on Florida.")
    assert only(elsewhere, "'Florida'")[0] == line_of(elsewhere, "Frost on Florida")
    unmarked = FROST.replace("# DRAFT: a person must review this wording before it ships\n", "")
    got = messages(unmarked)
    assert any("'Challenger'" in m for _, m in got) and any("must sit just under" in m for _, m in got)
    with_gap = FROST.replace("before it ships\n", "before it ships\n\n")
    assert problems(with_gap) == []
    # Red Dust has no dedication: a DRAFT mark there exempts nothing.
    marked = RED.replace("NARRATOR: The storm wins, by a whisker.",
                         "# DRAFT: a person must review this wording\nNARRATOR: Challenger.")
    assert any("'Challenger'" in m for _, m in messages(marked, "red_dust"))


def test_approved_dedication_mark_exempts_only_the_credits_block():
    approved = FROST.replace(
        "# DRAFT: a person must review this wording before it ships",
        "# DEDICATION: wording approved by a person (2026-11-29); never change without a person",
    )
    assert problems(approved) == []
    after = approved.replace("NARRATOR: Made with care.", "NARRATOR: Made with care, not by NASA.")
    assert only(after, "'NASA'")[0] == line_of(after, "not by NASA")
    marked = RED.replace("NARRATOR: The storm wins, by a whisker.",
                         "# DEDICATION: approved\nNARRATOR: Challenger.")
    assert any("'Challenger'" in m for _, m in messages(marked, "red_dust"))


# ------------------------------------------------------------------ faces
@pytest.mark.parametrize("old, new", [
    ("Can you fly?", "Can you fly? He smiles."),
    ("TALLOW (warm): Good.", "TALLOW (warm): Keep an eye on it."),
    ("* I can fly. -> can_fly", "* I can fly, eyes shut. -> can_fly"),
    ("@backdrop shop night", "@backdrop shop night\n@title A wink"),
    ("TALLOW (small): Look. It doesn't come back.", "TALLOW (small): He frowned."),
    ("NARRATOR: Frost on everything.", "NARRATOR: Tallow nods."),
    ("NARRATOR: Frost on everything.", "NARRATOR: Sconce shrugs."),
])
def test_the_flames_have_no_faces(old, new):
    bad = FROST.replace(old, new, 1)
    line, msg = only(bad, "no faces")
    assert line == line_at(bad, new.split("\n")[-1])


def test_face_words_in_comments_and_ordinary_words_are_fine():
    ok = FROST.replace("# frost morning, a placeholder", "# frost morning (no faces, no eyes, no smiles), a placeholder")
    assert problems(ok) == []
    ok = FROST.replace("Can you fly?", "Can you fly? New hands, look sharp. Surface, nose, interface.")
    assert problems(ok) == []


def test_red_dust_visors_hide_faces_in_the_narration_only():
    bad = RED.replace("NARRATOR: The storm wins, by a whisker.", "NARRATOR: Rhee smiles.")
    line, msg = only(bad, "visors hide every face", "red_dust")
    assert line == line_of(bad, "Rhee smiles")
    for ok in ("RHEE (calm): I'm smiling, honestly. Three aboard. Go.", "RHEE (calm): Three aboard. Go."):
        assert problems(RED.replace("RHEE (calm): Three aboard. Go.", ok), "red_dust") == []
    assert problems(RED.replace("NARRATOR: The storm wins, by a whisker.", "NARRATOR: Juno nods and waves."),
                    "red_dust") == []
