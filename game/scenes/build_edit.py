"""Editing a rocket design in the workshop: placing and removing parts, with mirror symmetry.

Pure functions on a `RocketDesign` (no pygame, no UI), so the rules can be
tested headless. The workshop scene (build.py) calls them when the builder UI
reports a click.

Symmetry mirrors across the grid's centreline, which runs between columns
`GRID_W / 2 - 1` and `GRID_W / 2`. A part that straddles the centreline is its
own mirror image and is placed once.
"""
from __future__ import annotations

from game import config
from game.sim import RocketDesign
from game.sim import parts as parts_catalog
from game.sim.design import DesignStats


def mirror_gx(part_id: str, gx: int) -> int | None:
    """Column of the mirror image of a part whose left column is `gx`.

    None when the part sits on the centreline (it is its own mirror) or the
    two footprints would overlap.
    """
    width = parts_catalog.CATALOG[part_id].width
    other = config.GRID_W - gx - width
    return None if abs(other - gx) < width else other


def default_flip(part_id: str, gx: int) -> bool:
    """Which way a side part faces when no neighbour decides it: left of the centreline hangs leftward.

    (`RocketDesign.place` overrides this whenever exactly one side has a neighbour.)
    """
    width = parts_catalog.CATALOG[part_id].width
    return gx + width * 0.5 < config.GRID_W * 0.5


def ghost_flip(design: RocketDesign, part_id: str, gx: int, gy: int) -> bool:
    """The flip a part would get if it were placed here (for drawing the preview)."""
    flip = design.side_flip_for(part_id, gx, gy)
    return default_flip(part_id, gx) if flip is None else flip


def place(design: RocketDesign, part_id: str, gx: int, gy: int, symmetry: bool = True) -> int:
    """Place a part whose footprint's bottom-left cell is (gx, gy). Returns how many parts were added.

    0 means the spot was refused (`design.can_place` says why). With symmetry
    on, the mirror twin is added too when it fits; if it does not, the part is
    still placed on its own.
    """
    if not design.can_place(part_id, gx, gy)[0]:
        return 0
    design.place(part_id, gx, gy, default_flip(part_id, gx))
    twin = mirror_gx(part_id, gx) if symmetry else None
    if twin is not None and design.can_place(part_id, twin, gy)[0]:
        design.place(part_id, twin, gy, default_flip(part_id, twin))
        return 2
    return 1


def remove(design: RocketDesign, gx: int, gy: int, symmetry: bool = True) -> int:
    """Remove the part covering cell (gx, gy). Returns how many parts were removed.

    With symmetry on, the same kind of part at the mirrored position goes too.
    """
    part = design.part_at(gx, gy)
    if part is None:
        return 0
    twin = mirror_gx(part.part_id, part.gx) if symmetry else None
    design.parts.remove(part)
    if twin is not None:
        other = design.part_at(twin, part.gy)
        if other is not None and other.part_id == part.part_id and (other.gx, other.gy) == (twin, part.gy):
            design.parts.remove(other)
            return 2
    return 1


def thrust_point(design: RocketDesign, stats: DesignStats) -> tuple[float, float] | None:
    """Where the thrust line leaves the rocket, in grid coordinates (None with no engine able to fire)."""
    engines = design.working_engines()
    if stats.thrust <= 0.0 or not engines:
        return None
    return (stats.com[0] + stats.thrust_offset / config.CELL_M, float(min(p.gy for p in engines)))
