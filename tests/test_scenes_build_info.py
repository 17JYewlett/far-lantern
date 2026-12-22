"""What the workshop scene tells its UI (game/scenes/build_info.py): the parts, where each warning
points, and the goals on the decal sheet. Pure: no window."""
from __future__ import annotations

import pytest

from game import config
from game.content.logbook import Records
from game.scenes import build_info as info
from game.scenes.build_edit import thrust_point
from game.sim import RocketDesign
from game.sim import parts as P


def test_part_infos_cover_the_palette():
    infos = info.part_infos()
    assert [p.id for p in infos] == list(P.PALETTE_ORDER)
    assert all(p.stat_lines for p in infos)
    assert not any("{" in p.description for p in infos)         # key words are said, not shown
    ring = next(p for p in info.part_infos(lambda text: text.replace("{key:stage}", "Cross")) if p.id == "decoupler")
    assert "Cross" in ring.description


def _targets(design: RocketDesign):
    stats = design.stats()
    return stats, info.warning_targets(design, stats, thrust_point(design, stats))


def test_a_blocked_engine_is_pointed_at(designs):
    d = designs["Starter"]
    for p in d.parts:
        p.gy += 2
    eng = next(p for p in d.parts if p.part_id == "engine")
    d.place("tank_s", eng.gx, 0, False)
    stats, targets = _targets(d)
    assert len(targets) == len(stats.warnings)
    i = next(i for i, w in enumerate(stats.warnings) if "blocked" in w)
    assert targets[i] == (eng.gx + eng.pdef.width, eng.gy + eng.pdef.height / 2)


def test_top_heavy_points_at_the_centre_of_pressure(designs):
    d = designs["Starter"]
    d.parts[:] = [p for p in d.parts if p.part_id != "fin"]
    d.place("fin", 3, 6, True)                             # fins up by the pod: the air pushes high
    d.place("fin", 6, 6, False)
    stats, targets = _targets(d)
    hits = [t for w, t in zip(stats.warnings, targets) if "Top-heavy" in w]
    assert hits == [stats.cop]


def test_loose_parts_and_two_pods_are_pointed_at():
    d = RocketDesign("Test")
    cx = config.GRID_W // 2 - 1
    d.place("engine", cx, 0, False)
    d.place("tank_l", cx, 2, False)
    d.place("pod", cx, 6, False)
    d.place("pod", cx, 8, False)
    d.parts.append(type(d.parts[0])("girder", 0, 14, False))
    stats, targets = _targets(d)
    by = dict(zip(stats.warnings, targets))
    loose = next(t for w, t in by.items() if "not attached" in w)
    assert loose == (0 + P.CATALOG["girder"].width, 14 + P.CATALOG["girder"].height / 2)
    second = next(t for w, t in by.items() if "More than one pod" in w)
    assert second is not None and second[1] < 8 + 1


def test_an_unknown_sentence_has_no_pointer_and_empty_has_none(designs):
    d = designs["Starter"]
    stats = d.stats()
    stats.warnings.append("Something nobody planned for.")
    assert info.warning_targets(d, stats, None)[-1] is None
    assert info.warning_targets(RocketDesign("Empty"), None, None) == []


@pytest.mark.skipif(not config.FLIGHT_CLOCK, reason="timed goals are off with config.FLIGHT_CLOCK False")
def test_goal_rows_follow_the_goals_and_the_records(system):
    records = Records()
    records.note_goal("orbit", 37.2)
    names = {b.id: b.name for b in system.bodies}
    rows, chosen = info.goal_rows(records, "", info.asleep(system, None), names, system.home.id)
    assert rows and rows[0].id == "orbit"
    assert rows[0].best == "00:38" or rows[0].best == "00:37"
    assert rows[0].par == "01:00"
    assert chosen == rows[1].id                            # the first goal never done
    rows2, chosen2 = info.goal_rows(records, "orbit", [], names, system.home.id)
    assert chosen2 == "orbit" and all(r.id != "wake" for r in rows2)


def test_goal_rows_stand_down_without_the_clock(system, monkeypatch):
    monkeypatch.setattr(config, "FLIGHT_CLOCK", False, raising=False)
    assert info.goal_rows(Records(), "", [], {}, system.home.id) == ([], "")
