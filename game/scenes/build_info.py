"""What the workshop scene tells the builder UI besides the design's numbers.

Pure helpers (no pygame): the parts list for the sprue, where each warning's
call-out should point, and the free-flight goals for the picker on the decal
sheet. build.py calls them; tests call them directly.
"""
from __future__ import annotations

from typing import Callable, Iterable

from game import config
from game.content import goals, key_words, strings
from game.sim import RocketDesign
from game.sim import parts as parts_catalog
from game.sim.design import DesignStats, adjacency, blocked_engines, components
from game.ui import PartInfo
from game.ui.builder_sheet import GoalRow

GridPoint = tuple[float, float]

# Which part a warning means, found from words in the sim's ready-made sentence
# (game/sim/design.py, DesignStats.warnings). A sentence that matches none of
# these is still listed on the decal sheet; it just has no leader on the mat.
WARNING_TARGETS: tuple[tuple[str, str], ...] = (
    ("is blocked", "blocked_engine"),
    ("off-centre", "thrust"),
    ("top-heavy", "cop"),
    ("lift off", "thrust"),
    ("lifts off", "thrust"),
    ("no fuel", "thrust"),
    ("not attached", "loose_part"),
    ("more than one pod", "second_pod"),
)


def part_infos(say: Callable[[str], str] = key_words.keyboard) -> list[PartInfo]:
    """The palette: one `PartInfo` per catalogue row, in display order, with tooltip lines. `say` fills a
    description's key words (`{key:stage}`) for the device in use; the default is the keyboard's."""
    out = []
    for part_id in parts_catalog.PALETTE_ORDER:
        d = parts_catalog.CATALOG[part_id]
        lines = [strings.PART_STAT_MASS.format(mass=d.dry_mass)]
        if d.fuel_capacity > 0.0:
            lines.append(strings.PART_STAT_FUEL.format(fuel=d.fuel_capacity))
        if d.thrust > 0.0:
            lines.append(strings.PART_STAT_THRUST.format(thrust=d.thrust / 1000.0))
            lines.append(strings.PART_STAT_EXHAUST.format(speed=d.exhaust_velocity))
            if not d.throttleable:
                lines.append(strings.PART_STAT_FIXED_THROTTLE)
        if d.reaction_torque > 0.0:
            lines.append(strings.PART_STAT_TORQUE.format(torque=d.reaction_torque / 1000.0))
        if d.fin_area > 0.0:
            lines.append(strings.PART_STAT_FIN.format(area=d.fin_area))
        if d.drag_coefficient < 1.0 and d.category == "aero" and d.fin_area <= 0.0:
            lines.append(strings.PART_STAT_DRAG.format(drag=d.drag_coefficient))
        if d.is_leg:
            lines.append(strings.PART_STAT_IMPACT.format(speed=d.impact_tolerance))
        out.append(PartInfo(d.id, d.name, d.category, say(d.description), d.width, d.height, lines))
    return out


def _side(p) -> GridPoint:
    """The middle of a part's right-hand side: where a leader from the gutter lands."""
    return (p.gx + p.pdef.width, p.gy + p.pdef.height * 0.5)


def warning_targets(design: RocketDesign, stats: DesignStats | None,
                    thrust: GridPoint | None) -> list[GridPoint | None]:
    """For each of stats.warnings, the grid point its call-out should point at (None: no pointer)."""
    if stats is None or not design.parts:
        return []
    placed = design.parts
    out: list[GridPoint | None] = []
    for text in stats.warnings:
        low = text.lower()
        kind = next((k for words, k in WARNING_TARGETS if words in low), "")
        target: GridPoint | None = None
        if kind == "blocked_engine":
            hits = [placed[i] for i in sorted(blocked_engines(placed)) if placed[i].pdef.name.lower() in low]
            target = _side(max(hits, key=lambda p: p.gx)) if hits else None
        elif kind == "thrust":
            target = thrust
        elif kind == "cop":
            target = stats.cop
        elif kind == "loose_part":
            groups = components(len(placed), adjacency(placed))
            if len(groups) > 1:
                pods = {i for i, p in enumerate(placed) if p.pdef.is_command}
                main = max(groups, key=lambda g: (bool(pods & set(g)), len(g)))
                loose = [placed[i] for g in groups if g is not main for i in g]
                target = _side(max(loose, key=lambda p: (p.gx, p.gy))) if loose else None
        elif kind == "second_pod":
            pods = sorted((p for p in placed if p.pdef.is_command), key=lambda p: -p.gy)
            target = _side(pods[1]) if len(pods) > 1 else None
        out.append(target)
    return out


def asleep(system, discoveries) -> list[str]:
    """The landable worlds still asleep (a "wake a world" goal can be one of them)."""
    return [b.id for b in system.bodies if not b.is_star and b.landable
            and not (discoveries.is_awake(b.id) if discoveries is not None else b.visual.awaken >= 0.999)]


def goal_rows(records, chosen: str, sleeping: Iterable[str], names: dict[str, str],
              home_id: str) -> tuple[list[GoalRow], str]:
    """The goals the picker offers, ready to print, and the one a flight would be timed against."""
    if not getattr(config, "FLIGHT_CLOCK", True):
        return [], ""
    sleeping = list(sleeping)
    rows = []
    for goal_id in goals.available(sleeping):
        goal = goals.get(goal_id)
        times = goals.times_for(goal, sleeping) if goal is not None else None
        best = records.best(goal_id) if records is not None else None
        rows.append(GoalRow(
            id=goal_id,
            name=goals.goal_name(goal_id, names, home_id),
            blurb=goals.goal_blurb(goal_id, names, home_id),
            par=goals.fmt_clock(times[0]) if times else strings.CLOCK_BLANK,
            best=goals.fmt_clock(best) if best is not None else strings.CLOCK_BLANK,
        ))
    return rows, goals.default_goal(records, sleeping, chosen)
