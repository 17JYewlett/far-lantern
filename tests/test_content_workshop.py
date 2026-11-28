"""The workshop's editing rules (game/scenes/build_edit.py): placement, removal, mirror symmetry.

Pure functions on a RocketDesign, tested headless. The clicks that call them
are exercised end to end by tools/smoke.py.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from game import config
from game.scenes import build_edit as edit
from game.sim import RocketDesign, starter_designs

ROOT = Path(__file__).resolve().parents[1]
CX = config.GRID_W // 2 - 1          # left column of a two-wide part on the centreline


def test_mirror_columns():
    assert edit.mirror_gx("pod", CX) is None                    # on the centreline: its own mirror
    assert edit.mirror_gx("fin", CX - 1) == CX + 2              # one-wide, hugging the hull
    assert edit.mirror_gx("fin", 0) == config.GRID_W - 1
    assert edit.mirror_gx("tank_s", 0) == config.GRID_W - 2     # two-wide, at the edge
    assert edit.mirror_gx("tank_s", CX - 1) == CX + 1           # two-wide, one off centre: side by side
    for part in ("fin", "tank_s", "booster"):
        for gx in range(config.GRID_W):
            twin = edit.mirror_gx(part, gx)
            if twin is not None:
                assert edit.mirror_gx(part, twin) == gx         # mirroring twice comes back


def test_side_parts_face_the_hull_by_default():
    assert edit.default_flip("fin", CX - 1) is True             # left of the centreline: hangs leftward
    assert edit.default_flip("fin", CX + 2) is False


def test_symmetric_placement_adds_a_pair():
    design = starter_designs()["Starter"]
    count = len(design.parts)
    assert edit.place(design, "fin", CX - 1, 3, symmetry=True) == 2
    left, right = design.part_at(CX - 1, 3), design.part_at(CX + 2, 3)
    assert left.part_id == right.part_id == "fin" and left.flip and not right.flip
    assert len(design.parts) == count + 2
    assert abs(design.stats().thrust_offset) < 1e-9             # a mirrored rocket stays balanced


def test_placing_on_the_right_mirrors_to_the_left():
    design = starter_designs()["Starter"]
    assert edit.place(design, "leg", CX + 2, 4, symmetry=True) == 2
    assert design.part_at(CX - 1, 4).flip and not design.part_at(CX + 2, 4).flip


def test_symmetry_off_places_one():
    design = starter_designs()["Starter"]
    assert edit.place(design, "fin", CX - 1, 3, symmetry=False) == 1
    assert design.part_at(CX + 2, 3) is None


def test_centreline_parts_are_placed_once():
    design = starter_designs()["Starter"]
    assert edit.place(design, "nose", CX, 8, symmetry=True) == 1
    assert sum(1 for p in design.parts if p.part_id == "nose") == 1


def test_a_refused_spot_changes_nothing():
    design = starter_designs()["Starter"]
    before = design.signature()
    assert edit.place(design, "nose", CX, 6) == 0               # the pod is there
    assert edit.place(design, "fin", 0, 15) == 0                # nothing to hang on
    assert edit.place(design, "tank_s", config.GRID_W - 1, 0) == 0      # off the grid
    assert design.signature() == before


def test_the_twin_is_skipped_when_its_spot_is_taken():
    design = starter_designs()["Starter"]
    assert edit.place(design, "fin", CX + 2, 3, symmetry=False) == 1
    assert edit.place(design, "leg", CX - 1, 3, symmetry=True) == 1     # the mirror cell holds a fin
    assert design.part_at(CX - 1, 3).part_id == "leg" and design.part_at(CX + 2, 3).part_id == "fin"


def test_symmetric_removal_takes_the_twin():
    design = starter_designs()["Starter"]
    edit.place(design, "fin", CX - 1, 3)
    assert edit.remove(design, CX + 2, 4, symmetry=True) == 2   # any cell of either fin will do
    assert design.signature() == starter_designs()["Starter"].signature()


def test_removal_leaves_a_different_part_at_the_mirror_alone():
    design = starter_designs()["Starter"]
    edit.place(design, "fin", CX + 2, 3, symmetry=False)
    edit.place(design, "leg", CX - 1, 3, symmetry=False)
    assert edit.remove(design, CX - 1, 3, symmetry=True) == 1
    assert design.part_at(CX + 2, 3).part_id == "fin"
    assert edit.remove(design, 0, 17) == 0                      # nothing there


def test_first_part_can_go_anywhere_and_the_rest_must_touch():
    design = RocketDesign("blank")
    assert edit.place(design, "pod", CX, 6) == 1
    assert edit.place(design, "tank_s", CX, 10) == 0            # floating
    assert edit.place(design, "tank_s", CX, 4) == 1


def test_thrust_point_sits_under_the_engines():
    design = starter_designs()["Starter"]
    stats = design.stats()
    x, y = edit.thrust_point(design, stats)
    assert x == config.GRID_W / 2 and y == 0.0                  # centred, at the bottom of the bell
    design.remove_at(CX, 0)                                     # no engine
    assert edit.thrust_point(design, design.stats()) is None


def test_ghost_flip_matches_what_placing_does():
    design = starter_designs()["Starter"]
    for gx in (CX - 1, CX + 2):
        predicted = edit.ghost_flip(design, "fin", gx, 3)
        trial = design.copy()
        edit.place(trial, "fin", gx, 3, symmetry=False)
        assert trial.part_at(gx, 3).flip == predicted


def test_editing_rules_import_without_pygame():
    code = ("import sys; import game.scenes.build_edit; "
            "bad = [m for m in ('pygame', 'moderngl') if m in sys.modules]; sys.exit(1 if bad else 0)")
    done = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
