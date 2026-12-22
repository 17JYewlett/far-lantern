"""What is kept between flights and between boots: game/saves.py and game/scenes/session.py.

The session holds content-layer objects (the name tag, the logbook, which
worlds are awake) and the rocket design. Neither module imports pygame, so
this runs headless like the rest of the content tests.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from game import config, saves
from game.content import Discoveries, FlightSummary
from game.saves import SaveStore
from game.scenes.session import Session
from game.sim import generate_system, starter_designs

ROOT = Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------------
# SaveStore
# ----------------------------------------------------------------------------
def test_memory_store_never_touches_disk(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    store = SaveStore(None)
    assert not store.persistent and store.path("x") is None
    assert store.read("x") is None and store.read("x", {"a": 1}) == {"a": 1}
    assert store.write("x", {"b": 2}) and store.read("x") == {"b": 2}
    assert list(tmp_path.iterdir()) == []


def test_disk_store_round_trip(tmp_path):
    store = SaveStore(tmp_path / "saves")
    assert store.persistent and store.read("progress") is None
    assert store.write("progress", {"seen_opening": True, "n": [1, 2, 3]})
    path = tmp_path / "saves" / "progress.json"
    assert path.is_file() and json.loads(path.read_text()) == {"seen_opening": True, "n": [1, 2, 3]}
    assert not list((tmp_path / "saves").glob("*.tmp"))         # the temporary file was moved into place
    assert SaveStore(tmp_path / "saves").read("progress") == {"seen_opening": True, "n": [1, 2, 3]}
    store.delete("progress")
    assert not path.exists() and store.read("progress") is None


def test_reads_are_copies(tmp_path):
    store = SaveStore(tmp_path)
    data = {"list": [1]}
    store.write("a", data)
    data["list"].append(2)                              # changing what was written ...
    got = store.read("a")
    got["list"].append(3)                               # ... or what was read ...
    assert store.read("a") == {"list": [1]}             # ... does not change the store


def test_a_damaged_file_is_not_fatal(tmp_path):
    (tmp_path / "progress.json").write_text("{ this is not json")
    (tmp_path / "last_design.json").write_text("[1, 2, 3]")
    store = SaveStore(tmp_path)
    assert store.read("progress", {"fresh": True}) == {"fresh": True}
    assert store.last_error
    assert store.read("last_design") is None            # valid JSON, but not an object
    assert store.write("progress", {"a": 1}) and not store.last_error     # a good write clears it


def test_an_unwritable_folder_is_reported_not_raised(tmp_path):
    blocker = tmp_path / "not_a_folder"
    blocker.write_text("in the way")
    store = SaveStore(blocker / "saves")
    assert store.write("progress", {"a": 1}) is False and store.last_error
    assert store.read("progress") == {"a": 1}           # the game carries on from memory


def test_default_folder_follows_config_and_the_environment(monkeypatch, tmp_path):
    monkeypatch.delenv(saves.ENV_DIR, raising=False)
    assert saves.default_dir() == saves.ROOT / config.SAVES_DIR
    monkeypatch.setenv(saves.ENV_DIR, str(tmp_path / "elsewhere"))
    assert saves.default_dir() == tmp_path / "elsewhere"


# ----------------------------------------------------------------------------
# Session
# ----------------------------------------------------------------------------
def test_a_new_player_gets_the_cold_open_and_the_starter(monkeypatch):
    monkeypatch.setattr(config, "COLD_OPEN", True)      # the switch under test, whatever config.py says today
    session = Session.start(seed=7)
    assert session.cold_open and not session.seen_opening
    assert session.logbook.flights == 0 and session.awake == {}
    design = session.current_design()
    assert design.signature() == starter_designs()["Starter"].signature()
    assert design.name == session.name.full and design.name.endswith("Mk I")
    assert session.current_design() is design           # the workbench rocket, not a copy


def test_seed_makes_the_first_name_repeatable():
    assert Session.start(seed=7).name.full == Session.start(seed=7).name.full
    assert len({Session.start(seed=s).name.full for s in range(12)}) > 6


def test_design_and_name_survive_a_restart(tmp_path):
    store = SaveStore(tmp_path)
    session = Session.start(store, seed=3)
    design = starter_designs()["Explorer"]
    assert design.place("nose", config.GRID_W // 2 - 1, 12)
    session.name.mark = 4
    session.name.note_flight("something older")
    session.adopt(design)
    assert (tmp_path / "last_design.json").is_file()

    again = Session.start(SaveStore(tmp_path), seed=99)
    assert again.design is not None and again.design.signature() == design.signature()
    assert again.name.to_dict() == session.name.to_dict()
    assert again.design.name == again.name.full == session.name.full
    assert again.current_design().part_at(config.GRID_W // 2 - 1, 12).part_id == "nose"


def test_adopt_can_skip_the_file(tmp_path):
    session = Session.start(SaveStore(tmp_path), seed=1)
    session.adopt(starter_designs()["Hopper"], save=False)
    assert not (tmp_path / "last_design.json").exists()
    assert session.design.name == session.name.full


def test_a_borrowed_rocket_never_replaces_the_saved_one(tmp_path):
    """`--preset` and `--design` hand the session a rocket the player did not choose: it must not be written."""
    session = Session.start(SaveStore(tmp_path), seed=1)
    own = starter_designs()["Hopper"]
    assert own.place("nose", config.GRID_W // 2 - 1, 6)
    session.adopt(own)
    saved = (tmp_path / "last_design.json").read_text()
    assert not session.borrowed

    session.adopt(starter_designs()["Explorer"], save=False)        # what the scenes do for a preset ...
    session.borrowed = True                                         # ... and then they say so
    assert session.save_design() is True                            # "nothing went wrong", and nothing was written
    assert (tmp_path / "last_design.json").read_text() == saved

    session.adopt(session.design)                                   # LAUNCH (or an edit) makes it the player's own
    assert not session.borrowed
    again = Session.start(SaveStore(tmp_path), seed=2)
    assert again.design.signature() == starter_designs()["Explorer"].signature()
    assert not again.borrowed                                       # never read from a file


def test_a_first_flight_keeps_the_rocket_and_its_name(tmp_path):
    """The name tag lives with the design: a first-timer who flies and quits has not been to the workshop."""
    session = Session.start(SaveStore(tmp_path), seed=5)
    design = session.current_design()
    session.name.note_flight(design.signature())                    # what the first liftoff does ...
    assert session.save_design()                                    # ... followed by this (flight_report.py)
    again = Session.start(SaveStore(tmp_path), seed=99)
    assert again.name.full == session.name.full and again.name.flown == design.signature()


def test_progress_survives_a_restart(tmp_path):
    session = Session.start(SaveStore(tmp_path), seed=1)
    assert session.logbook.begin_flight() == 1
    session.logbook.claim(FlightSummary(outcome="landed", body_id="moon", home_id="earth", lifted_off=True,
                                        left_atmosphere=True, max_height=13000.0), {"moon": "the Moon"})
    session.awake = {"awake": ["moon"]}
    session.mark_opening_seen()                         # writes progress.json

    again = Session.start(SaveStore(tmp_path), seed=1)
    assert again.seen_opening and not again.cold_open
    assert again.logbook.flights == 1 and "landing:moon" in again.logbook.firsts
    assert again.logbook.best_height == 13000.0
    assert again.awake == {"awake": ["moon"]}
    # the awake list is what the hook reads back
    system = generate_system()
    if config.HOOK_AWAKEN:
        assert system.get("moon").visual.awaken < 1.0
        Discoveries(system).load(again.awake)
        assert system.get("moon").visual.awaken == 1.0


def test_a_goal_chosen_before_the_worlds_were_renamed_is_the_goal_it_became(tmp_path):
    store = SaveStore(tmp_path)
    store.write(saves.PROGRESS, {"seen_opening": True, "goal": "land_nib",
                                 "records": {"goals": {"orbit": 40, "land_nib": 900}}})
    session = Session.start(store, seed=1)
    assert session.goal_id == "land_moon" and session.records.goals == {"orbit": 40.0, "land_moon": 900.0}
    store.write(saves.PROGRESS, {"seen_opening": True, "goal": "land_corra"})
    assert Session.start(store, seed=1).goal_id == ""      # Corra's goal went with Corra: the first not done is timed


def test_cold_open_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(config, "COLD_OPEN", False)
    assert not Session.start(seed=1).cold_open


def test_a_saved_design_with_no_parts_is_ignored(tmp_path):
    store = SaveStore(tmp_path)
    store.write(saves.LAST_DESIGN, {"design": {"name": "x", "parts": [{"part_id": "no_such_part", "gx": 0, "gy": 0}]},
                                    "name": {"base": "Tidy Button", "mark": 9}})
    session = Session.start(SaveStore(tmp_path), seed=1)
    assert session.design is None and session.name.mark == 1
    assert session.current_design().parts               # falls back to the Starter


_GOOD_DESIGN = {"design": starter_designs()["Hopper"].to_dict(),
                "name": {"base": "Earnest Turnip", "mark": 2, "flown": None}}
_GOOD_PROGRESS = {"seen_opening": True, "logbook": {"flights": 3, "firsts": ["liftoff"], "best_height": 120.0},
                  "awake": {"awake": ["moon"]}}
_A_PART = _GOOD_DESIGN["design"]["parts"][0]
# valid JSON of the wrong shape: a hand edit, or a file from another build. (file, what replaces one key of it)
WRONG_SHAPES = {
    "design_is_a_list": (saves.LAST_DESIGN, {"design": [1, 2]}),
    "design_is_a_string": (saves.LAST_DESIGN, {"design": "Hopper"}),
    "parts_is_null": (saves.LAST_DESIGN, {"design": {"name": "x", "parts": None}}),
    "parts_is_a_number": (saves.LAST_DESIGN, {"design": {"name": "x", "parts": 7}}),
    "a_part_is_a_string": (saves.LAST_DESIGN, {"design": {"name": "x", "parts": ["pod"]}}),
    "a_part_has_no_gx": (saves.LAST_DESIGN, {"design": {"name": "x", "parts": [{"part_id": _A_PART["part_id"], "gy": 0}]}}),
    "a_part_gx_is_a_word": (saves.LAST_DESIGN, {"design": {"name": "x", "parts": [dict(_A_PART, gx="four")]}}),
    "a_part_gx_is_null": (saves.LAST_DESIGN, {"design": {"name": "x", "parts": [dict(_A_PART, gx=None)]}}),
    "name_is_a_list": (saves.LAST_DESIGN, {"name": ["Earnest", "Turnip"]}),
    "name_mark_is_infinite": (saves.LAST_DESIGN, {"name": {"base": "A B", "mark": float("inf")}}),
    "logbook_flights_is_infinite": (saves.PROGRESS, {"logbook": {"flights": float("inf")}}),
    "logbook_is_a_list": (saves.PROGRESS, {"logbook": [1, 2, 3]}),
    "awake_is_a_list": (saves.PROGRESS, {"awake": ["moon"]}),
    "awake_inner_is_a_number": (saves.PROGRESS, {"awake": {"awake": 5}}),
    "awake_inner_is_null": (saves.PROGRESS, {"awake": {"awake": None}}),
    "awake_inner_is_nested": (saves.PROGRESS, {"awake": {"awake": [["moon"], 3, None, "mars"]}}),
}


@pytest.mark.parametrize("case", sorted(WRONG_SHAPES))
def test_a_save_of_the_wrong_shape_never_stops_the_boot(tmp_path, case):
    """game/saves.py promises "a save must never stop the game". That covers shape, not only syntax."""
    name, change = WRONG_SHAPES[case]
    documents = {saves.LAST_DESIGN: json.loads(json.dumps(_GOOD_DESIGN)),
                 saves.PROGRESS: json.loads(json.dumps(_GOOD_PROGRESS))}
    documents[name].update(change)
    store = SaveStore(tmp_path)
    for doc_name, doc in documents.items():
        assert store.write(doc_name, doc)

    session = Session.start(SaveStore(tmp_path), seed=1)            # must not raise
    design = session.current_design()
    assert design.parts and design.name == session.name.full        # there is always a rocket to fly
    assert session.name.mark >= 1 and session.logbook.flights >= 0
    assert set(session.awake) <= {"awake"}
    assert all(isinstance(x, str) for x in session.awake.get("awake", []))
    Discoveries(generate_system()).load(session.awake)              # what both scenes do with it next
    json.dumps(session.awake)                                       # ... and it can be written back
    assert session.save_progress() and session.save_design()
    # the file that was not damaged is still used
    if name == saves.PROGRESS:
        assert session.design is not None and session.name.base == "Earnest Turnip" and session.name.mark == 2
    else:
        assert session.logbook.flights == 3 and session.awake == {"awake": ["moon"]} and session.seen_opening


def test_a_good_save_still_loads_whole(tmp_path):
    store = SaveStore(tmp_path)
    store.write(saves.LAST_DESIGN, _GOOD_DESIGN)
    store.write(saves.PROGRESS, _GOOD_PROGRESS)
    session = Session.start(SaveStore(tmp_path), seed=1)
    assert session.design.signature() == starter_designs()["Hopper"].signature()
    assert session.name.full.startswith("Earnest Turnip") and session.name.mark == 2
    assert session.logbook.flights == 3 and session.logbook.firsts == {"liftoff"}
    assert session.awake == {"awake": ["moon"]} and session.seen_opening


def test_session_and_saves_import_without_pygame():
    code = ("import sys; import game.saves, game.scenes.session; "
            "bad = [m for m in ('pygame', 'moderngl') if m in sys.modules]; "
            "print(bad); sys.exit(1 if bad else 0)")
    done = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
