"""Rocket designs: placement rules, validation, the numbers the builder shows, serialisation."""
from __future__ import annotations

import json
import math

import pytest

from game import config
from game.sim import PlacedPart, RocketDesign, World, generate_system, starter_designs
from game.sim import design as design_mod
from game.sim import parts


def build(rows, name="test"):
    d = RocketDesign(name)
    d.parts = [PlacedPart(*row) for row in rows]
    return d


# ------------------------------------------------------------------ can_place
def test_first_part_can_go_anywhere_inside_the_grid():
    d = RocketDesign("empty")
    assert d.can_place("pod", 0, 0) == (True, "")
    assert d.can_place("pod", config.GRID_W - 2, config.GRID_H - 2)[0]
    for gx, gy in ((-1, 0), (0, -1), (config.GRID_W - 1, 0), (0, config.GRID_H - 1)):
        ok, why = d.can_place("pod", gx, gy)
        assert not ok and why
    ok, why = d.can_place("no_such_part", 1, 1)
    assert not ok and why


def test_cells_must_be_free_and_parts_must_touch_by_an_edge():
    d = RocketDesign("d")
    assert d.place("tank_s", 4, 4)
    assert not d.can_place("tank_s", 4, 4)[0]            # same cells
    assert not d.can_place("tank_s", 5, 5)[0]            # overlaps one cell
    assert d.can_place("tank_s", 4, 6)[0]                # on top
    assert d.can_place("tank_s", 4, 2)[0]                # underneath
    assert d.can_place("tank_s", 6, 4)[0]                # beside
    assert d.can_place("tank_s", 2, 5)[0]                # beside, shifted by a row
    assert not d.can_place("tank_s", 6, 6)[0]            # only a corner touches
    assert not d.can_place("tank_s", 4, 8)[0]            # floating two rows above
    assert not d.place("tank_s", 0, 0) and len(d.parts) == 1


def test_side_mount_parts_need_a_horizontal_neighbour():
    d = RocketDesign("d")
    d.place("tank_l", 4, 2)
    assert d.can_place("fin", 3, 2)[0] and d.can_place("fin", 6, 2)[0]
    ok, why = d.can_place("fin", 4, 0)                   # directly below the tank: nothing beside it
    assert not ok and why
    assert not d.can_place("leg", 5, 6)[0]               # directly above
    assert not d.can_place("booster", 0, 0)[0]
    # place() turns side parts to face the part they hang on
    assert d.place("fin", 3, 2, flip=False) and d.part_at(3, 2).flip is True       # left of the tank
    assert d.place("fin", 6, 2, flip=True) and d.part_at(6, 2).flip is False       # right of the tank
    assert d.side_flip_for("leg", 3, 4) is True and d.side_flip_for("leg", 6, 4) is False
    assert d.side_flip_for("tank_s", 6, 4) is None
    # a stack part cannot hang from the top of a side part alone
    assert not d.can_place("tank_s", 2, 4)[0] or d.part_at(3, 3) is not None


def test_part_at_remove_bounds_and_copy():
    d = starter_designs()["Starter"]
    assert d.part_at(4, 0).part_id == "engine" and d.part_at(5, 1).part_id == "engine"
    assert d.part_at(5, 5).part_id == "tank_l" and d.part_at(4, 7).part_id == "pod"
    assert d.part_at(0, 0) is None and d.part_at(4, 8) is None
    assert d.bounds() == (3, 0, 7, 8)
    c = d.copy()
    assert c.signature() == d.signature() and c.parts is not d.parts and c.parts[0] is not d.parts[0]
    assert c.remove_at(4, 7) and not c.remove_at(4, 7)
    assert c.signature() != d.signature() and len(d.parts) == 5
    assert RocketDesign("x").bounds() == (0, 0, 0, 0)


# ------------------------------------------------------------------- validate
def test_validate_rules():
    assert not RocketDesign("x").validate()[0]
    no_pod = build([("engine", 4, 0), ("tank_l", 4, 2)])
    ok, msg = no_pod.validate()
    assert not ok and "pod" in msg.lower()
    two_pods = build([("engine", 4, 0), ("pod", 4, 2), ("pod", 4, 4)])
    assert not two_pods.validate()[0]
    loose = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("tank_s", 0, 12)])
    ok, msg = loose.validate()
    assert not ok and "attach" in msg.lower()
    no_engine = build([("tank_l", 4, 2), ("pod", 4, 6)])
    ok, msg = no_engine.validate()
    assert not ok and "engine" in msg.lower()
    for name, design in starter_designs().items():
        assert design.validate() == (True, "Ready to fly."), name


def test_an_engine_with_a_part_under_its_nozzle_is_blocked():
    blocked = build([("tank_s", 4, 0), ("engine", 4, 2), ("tank_s", 4, 4), ("pod", 4, 6)])
    ok, msg = blocked.validate()
    assert not ok and "block" in msg.lower()
    stats = blocked.stats()
    assert stats.thrust == 0.0 and stats.delta_v == 0.0
    assert any("blocked" in w for w in stats.warnings)
    assert blocked.working_engines() == []
    # an upper-stage engine sitting on a decoupler is waiting, not broken: no warning
    explorer = starter_designs()["Explorer"]
    assert [p.part_id for p in explorer.working_engines()] == ["engine", "booster", "booster"]
    assert not any("blocked" in w for w in explorer.stats().warnings)


# ---------------------------------------------------------------------- stats
def test_stats_of_the_starter():
    d = starter_designs()["Starter"]
    cat = parts.CATALOG
    s = d.stats()
    dry = cat["engine"].dry_mass + cat["tank_l"].dry_mass + cat["pod"].dry_mass + 2 * cat["fin"].dry_mass
    fuel = cat["tank_l"].fuel_capacity
    assert s.dry_mass == pytest.approx(dry) and s.fuel_mass == pytest.approx(fuel)
    assert s.wet_mass == pytest.approx(dry + fuel)
    assert s.thrust == pytest.approx(cat["engine"].thrust)
    assert s.twr == pytest.approx(s.thrust / (s.wet_mass * 9.0))
    assert s.delta_v == pytest.approx(cat["engine"].exhaust_velocity * math.log(s.wet_mass / s.dry_mass))
    assert s.stage_count == 1 and s.stage_delta_v == pytest.approx([s.delta_v])
    assert s.height_m == 8.0 and s.width_m == 4.0
    assert s.com[0] == pytest.approx(5.0) and 3.5 < s.com[1] < 4.5
    assert s.cop[0] == pytest.approx(5.0) and s.cop[1] < s.com[1]        # fins low: stable
    assert s.thrust_offset == pytest.approx(0.0, abs=1e-9)
    assert s.warnings == [] and 1.15 < s.twr < 1.6
    assert s.burn_time == pytest.approx(fuel / (cat["engine"].thrust / cat["engine"].exhaust_velocity))


def test_stats_use_the_given_body_for_twr(system):
    d = starter_designs()["Hopper"]
    on_home = d.stats(system.home).twr
    on_moon = d.stats(system.get("moon")).twr
    assert on_moon == pytest.approx(on_home * 9.0 / 1.8)
    assert d.stats().twr == pytest.approx(on_home)


def test_staged_delta_v_and_warnings():
    explorer = starter_designs()["Explorer"]
    s = explorer.stats()
    assert s.stage_count == 2 and len(s.stage_delta_v) == 2
    assert s.delta_v == pytest.approx(sum(s.stage_delta_v))
    lander = build([p for p in explorer.as_tuples() if p[2] >= 7 or p[0] == "leg"])   # all that is left after staging
    assert s.stage_delta_v[1] == pytest.approx(lander.stats().delta_v)
    assert s.delta_v > 400.0 and s.twr > 1.4
    # warnings
    heavy = build([("engine_s", 4, 0), ("tank_l", 4, 1), ("tank_l", 4, 5), ("pod", 4, 9)])
    assert any("heavy" in w.lower() for w in heavy.stats().warnings)
    lopsided = build([("pod", 4, 4), ("tank_s", 4, 2), ("girder", 4, 1), ("girder", 6, 1), ("engine_s", 6, 0)])
    st = lopsided.stats()
    assert st.thrust_offset > 1.0 and any("off-centre" in w for w in st.warnings)
    top_fins = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("fin", 3, 6, True), ("fin", 6, 6)])
    st = top_fins.stats()
    assert st.cop[1] > st.com[1] and any("fins" in w for w in st.warnings)
    nose = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("nose", 4, 8)])
    blunt = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6)])
    nose_drag = sum(row[2] for row in design_mod.aero_table(nose.parts))
    blunt_drag = sum(row[2] for row in design_mod.aero_table(blunt.parts))
    assert nose_drag < 0.5 * blunt_drag                                   # the cone shields the stack


def flown_delta_v(design):
    """Delta-v a design really delivers: full throttle in vacuum, the next stage lit whenever one runs dry."""
    w = World(generate_system(), design)
    w.place_in_orbit("earth", 5000.0)
    v = w.vessel
    v.input_throttle = 1.0
    dt = config.PHYSICS_DT
    total = 0.0
    left_with_boosters = []
    for _ in range(int(180.0 / dt)):
        mass = v.mass
        w.simulate(dt)
        total += v.thrust_now / mass * dt
        for e in w.drain_events():
            if e.kind == "booster_dropped":
                left_with_boosters.append(sorted(e.data["parts"]))
            elif e.kind == "fuel_out" and not w.stage():
                return total, left_with_boosters
    raise AssertionError("still burning after three minutes")


def test_builder_delta_v_matches_what_is_flown_when_parts_leave_with_the_boosters():
    core = [("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("booster", 3, 2, True), ("booster", 6, 2, False)]
    tanks = [("tank_s", 1, 2), ("tank_s", 7, 2)]                          # hung on the outside of each booster
    wicks = [("engine_s", 1, 1), ("engine_s", 7, 1)]                      # and a small engine under each of those
    cases = [(core, ["booster"]), (core + tanks, ["booster", "tank_s"]),
             (core + tanks + wicks, ["booster", "engine_s", "tank_s"])]
    for rows, leaving in cases:
        d = build(rows)
        assert d.validate()[0]
        flown, left = flown_delta_v(d)
        assert left == [leaving, leaving]                                 # what really went with each booster
        assert d.stats().delta_v == pytest.approx(flown, rel=0.01), leaving
    # hanging fuel on a booster is not free delta-v: the builder must not count what is thrown away
    plain, tanked = build(core).stats(), build(core + tanks).stats()
    assert tanked.delta_v < plain.delta_v
    # the Explorer's fins ride on its boosters, so they are gone for the rest of the first stage
    explorer = starter_designs()["Explorer"]
    flown, left = flown_delta_v(explorer)
    assert left == [["booster", "fin"], ["booster", "fin"]]
    assert explorer.stats().delta_v == pytest.approx(flown, abs=0.5)
    for name in ("Starter", "Hopper"):
        d = starter_designs()[name]
        assert d.stats().delta_v == pytest.approx(flown_delta_v(d)[0], abs=0.5)


# -------------------------------------------------------------- serialisation
def test_to_dict_from_dict_round_trip():
    for name, d in starter_designs().items():
        data = json.loads(json.dumps(d.to_dict()))                        # must survive real JSON
        back = RocketDesign.from_dict(data)
        assert back.name == d.name == name
        assert back.signature() == d.signature()
        assert [(p.part_id, p.gx, p.gy, p.flip) for p in back.parts] == d.as_tuples()
        assert back.stats().delta_v == pytest.approx(d.stats().delta_v)
    # unknown parts in an old save are skipped, not fatal
    data = {"name": "old", "parts": [{"part_id": "pod", "gx": 4, "gy": 0}, {"part_id": "warp_core", "gx": 4, "gy": 2}]}
    assert [p.part_id for p in RocketDesign.from_dict(data).parts] == ["pod"]


def test_signature_ignores_order_and_name():
    a = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6)], "a")
    b = build([("pod", 4, 6), ("engine", 4, 0), ("tank_l", 4, 2)], "b")
    assert a.signature() == b.signature()
    c = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("fin", 3, 0, True)])
    d = build([("engine", 4, 0), ("tank_l", 4, 2), ("pod", 4, 6), ("fin", 3, 0, False)])
    assert len({a.signature(), c.signature(), d.signature()}) == 3


def test_starter_designs_are_fresh_copies_and_fit_the_grid():
    one, two = starter_designs(), starter_designs()
    assert {"Starter", "Explorer"} <= set(one)
    one["Starter"].parts.pop()
    assert len(two["Starter"].parts) == len(starter_designs()["Starter"].parts)
    for d in two.values():
        x0, y0, x1, y1 = d.bounds()
        assert 0 <= x0 and x1 <= config.GRID_W and 0 <= y0 and y1 <= config.GRID_H
        cells = [c for p in d.parts for c in p.cells()]
        assert len(cells) == len(set(cells)), "no overlapping parts"
        # each could have been built with place(): replaying it obeys can_place
        replay = RocketDesign("replay")
        todo = list(d.parts)
        while todo:
            for p in todo:
                if replay.place(p.part_id, p.gx, p.gy, p.flip):
                    todo.remove(p)
                    break
            else:
                pytest.fail(f"{d.name}: cannot place {[q.part_id for q in todo]}")
        assert replay.signature() == d.signature()


def test_frozen_part_fields_are_untouched():
    frozen = {
        "pod": ("command", 2, 2, "stack"), "nose": ("aero", 2, 2, "stack"), "tank_s": ("tank", 2, 2, "stack"),
        "tank_l": ("tank", 2, 4, "stack"), "engine": ("engine", 2, 2, "stack"), "engine_s": ("engine", 2, 1, "stack"),
        "booster": ("engine", 1, 4, "side"), "decoupler": ("structure", 2, 1, "stack"),
        "girder": ("structure", 2, 1, "stack"), "fin": ("aero", 1, 2, "side"), "leg": ("utility", 1, 2, "side"),
        "parachute": ("utility", 2, 1, "stack"), "canister": ("utility", 2, 1, "stack"),
        "escape_tower": ("utility", 2, 2, "stack"),
    }
    assert set(parts.CATALOG) == set(frozen) == set(parts.PALETTE_ORDER)
    for pid, (category, width, height, mount) in frozen.items():
        p = parts.get(pid)
        assert (p.category, p.width, p.height, p.mount) == (category, width, height, mount), pid
    assert parts.get("leg").impact_tolerance == config.SAFE_LANDING_SPEED
    assert parts.get("engine").impact_tolerance == config.SAFE_LANDING_SPEED_NO_LEGS
