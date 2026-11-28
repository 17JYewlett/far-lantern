"""The part graph: where parts sit, what is attached to what, and what follows from that.

Small pure functions over a list of `PlacedPart`s. `RocketDesign` (design.py)
uses them for the builder's numbers, `Vessel` (vessel.py) for its flight
caches and `World` (world.py) for staging and break-up. Keeping them here means
the builder and the flight sim cannot disagree about which engine is blocked or
which tank feeds which engine.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from game import config

from . import parts as parts_mod
from .parts import MOUNT_SIDE, PartDef

Cell = tuple[int, int]

# --- aerodynamic model constants (see docs/PHYSICS.md, "Aerodynamics") --------
AERO_DEPTH_M = 1.0            # the 2D rocket is treated as this deep, to turn cell edges into areas
AERO_BASE_CD = 1.15           # drag coefficient of a flat tail flying backwards
AERO_LATERAL_CD = 1.0         # broadside drag coefficient of a stack part
AERO_SIDE_PART_LATERAL = 0.35 # side parts (legs, boosters) are slimmer than a stack part
AERO_FIN_CD = 2.2             # how hard a square metre of fin pushes when it meets the air side-on

# --- structure -----------------------------------------------------------------
ENGINE_CLEARANCE_CELLS = 1    # an engine needs this many free cells below its nozzle


@dataclass
class PlacedPart:
    """One part on the grid. (gx, gy) is its bottom-left cell.

    For side-mounted parts `flip=False` means the part hangs on the RIGHT of
    its neighbour and reaches toward +gx; `flip=True` is the mirror image.
    """

    part_id: str
    gx: int
    gy: int
    flip: bool = False

    @property
    def pdef(self) -> PartDef:
        return parts_mod.CATALOG[self.part_id]

    @property
    def key(self) -> Cell:
        return (self.gx, self.gy)

    def cells(self) -> list[Cell]:
        d = self.pdef
        return [(self.gx + i, self.gy + j) for j in range(d.height) for i in range(d.width)]

    def centre(self) -> tuple[float, float]:
        d = self.pdef
        return (self.gx + 0.5 * d.width, self.gy + 0.5 * d.height)


def occupancy(placed: Sequence[PlacedPart]) -> dict[Cell, int]:
    """Map every occupied cell to the index of the part that fills it."""
    occ: dict[Cell, int] = {}
    for i, p in enumerate(placed):
        for c in p.cells():
            occ[c] = i
    return occ


def adjacency(placed: Sequence[PlacedPart], occ: dict[Cell, int] | None = None) -> list[set[int]]:
    """Which parts are attached to which.

    Two parts are attached when they share a cell edge, except that a
    side-mounted part (fin, leg, booster) only grips sideways: it is not held
    by whatever happens to sit above or below it.
    """
    occ = occupancy(placed) if occ is None else occ
    adj: list[set[int]] = [set() for _ in placed]
    for (cx, cy), i in occ.items():
        j = occ.get((cx + 1, cy))
        if j is not None and j != i:
            adj[i].add(j)
            adj[j].add(i)
        j = occ.get((cx, cy + 1))
        if j is not None and j != i:
            if placed[i].pdef.mount != MOUNT_SIDE and placed[j].pdef.mount != MOUNT_SIDE:
                adj[i].add(j)
                adj[j].add(i)
    return adj


def components(count: int, adj: list[set[int]], skip: Iterable[int] = ()) -> list[list[int]]:
    """Connected groups of part indices, ignoring the indices in `skip`. Deterministic order."""
    seen = set(skip)
    out: list[list[int]] = []
    for start in range(count):
        if start in seen:
            continue
        group = [start]
        seen.add(start)
        k = 0
        while k < len(group):
            for j in sorted(adj[group[k]]):
                if j not in seen:
                    seen.add(j)
                    group.append(j)
            k += 1
        out.append(sorted(group))
    return out


def blocked_engines(placed: Sequence[PlacedPart], occ: dict[Cell, int] | None = None) -> set[int]:
    """Indices of engines with a part directly below the nozzle (they cannot fire)."""
    occ = occupancy(placed) if occ is None else occ
    out: set[int] = set()
    for i, p in enumerate(placed):
        d = p.pdef
        if d.thrust <= 0.0:
            continue
        for dx in range(d.width):
            for dy in range(1, ENGINE_CLEARANCE_CELLS + 1):
                if (p.gx + dx, p.gy - dy) in occ:
                    out.add(i)
    return out


def fuel_groups(placed: Sequence[PlacedPart], adj: list[set[int]]) -> list[list[int]]:
    """Groups of parts that share propellant: connected without crossing a decoupler."""
    barriers = [i for i, p in enumerate(placed) if p.pdef.is_decoupler]
    return components(len(placed), adj, skip=barriers)


def lowest_decoupler(placed: Sequence[PlacedPart]) -> int | None:
    """Index of the decoupler that staging fires next (lowest, then leftmost)."""
    best: int | None = None
    for i, p in enumerate(placed):
        if p.pdef.is_decoupler and (best is None or (p.gy, p.gx) < (placed[best].gy, placed[best].gx)):
            best = i
    return best


def keeper_index(placed: Sequence[PlacedPart]) -> int | None:
    """The part that defines "the vessel" after a split: the command pod, else the topmost part."""
    best: int | None = None
    for i, p in enumerate(placed):
        if p.pdef.is_command:
            return i
        top = p.gy + p.pdef.height
        if best is None or top > placed[best].gy + placed[best].pdef.height:
            best = i
    return best


def split_without(placed: Sequence[PlacedPart], removed: Iterable[int], attach_removed: bool = True
                  ) -> tuple[list[int], list[list[int]]]:
    """Split a design after some parts stop holding it together.

    `removed` are part indices that no longer connect anything (a fired
    decoupler, or destroyed parts). Returns (kept, dropped_groups): the indices
    that stay with the command pod, and each loose group. With
    `attach_removed` the removed parts ride along with the loose group below
    them (that is where a spent decoupler goes); otherwise they simply vanish.
    """
    removed = sorted(set(removed))
    occ = occupancy(placed)
    adj = adjacency(placed, occ)
    groups = components(len(placed), adj, skip=removed)
    keep = keeper_index([p for i, p in enumerate(placed) if i not in removed])
    kept: list[int] = []
    dropped: list[list[int]] = []
    if keep is not None:
        survivors = [i for i in range(len(placed)) if i not in removed]
        keep_global = survivors[keep]
        for g in groups:
            if keep_global in g:
                kept = g
            else:
                dropped.append(g)
    else:
        dropped = groups
    if attach_removed:
        for r in removed:
            target: list[int] | None = None
            below = [j for j in adj[r] if j not in removed and placed[j].gy < placed[r].gy]
            for g in dropped:
                if any(j in g for j in below):
                    target = g
                    break
            if target is None:
                for g in dropped:
                    if any(j in g for j in adj[r]):
                        target = g
                        break
            if target is None:
                dropped.append([r])
            else:
                target.append(r)
                target.sort()
    return kept, dropped


def aero_table(placed: Sequence[PlacedPart], occ: dict[Cell, int] | None = None
               ) -> list[tuple[float, float, float, float, float]]:
    """Per-part drag areas: (centre gx, centre gy, CdA nose-first, CdA tail-first, lateral CdA).

    A part's nose-first area is the width of its top edge that has nothing
    above it in the same column, times its drag coefficient: a nose cone
    shields everything below it, and a blunt pod on top pays full price.
    """
    occ = occupancy(placed) if occ is None else occ
    top: dict[int, int] = {}
    bottom: dict[int, int] = {}
    for (cx, cy) in occ:
        if cx not in top or cy > top[cx]:
            top[cx] = cy
        if cx not in bottom or cy < bottom[cx]:
            bottom[cx] = cy
    cell_area = config.CELL_M * AERO_DEPTH_M
    out = []
    for p in placed:
        d = p.pdef
        fwd = aft = 0
        for dx in range(d.width):
            col = p.gx + dx
            if top[col] == p.gy + d.height - 1:
                fwd += 1
            if bottom[col] == p.gy:
                aft += 1
        side = d.mount == MOUNT_SIDE
        base_cd = AERO_BASE_CD * (d.drag_coefficient if side else 1.0)
        lateral = d.height * cell_area * AERO_LATERAL_CD * (AERO_SIDE_PART_LATERAL if side else 1.0)
        lateral += d.fin_area * AERO_FIN_CD
        cx, cy = p.centre()
        out.append((cx, cy, fwd * cell_area * d.drag_coefficient, aft * cell_area * base_cd, lateral))
    return out


def mass_properties(placed: Sequence[PlacedPart], fuel: dict[Cell, float] | None = None
                    ) -> tuple[float, float, float, float]:
    """(mass, com_gx, com_gy, moment of inertia about the centre of mass in kg m^2).

    `fuel` maps a part's (gx, gy) to the propellant it holds; missing means full.
    Each part is a uniform rectangle.
    """
    m = sx = sy = 0.0
    items = []
    for p in placed:
        d = p.pdef
        mi = d.dry_mass + (d.fuel_capacity if fuel is None else fuel.get((p.gx, p.gy), 0.0))
        cx = p.gx + 0.5 * d.width
        cy = p.gy + 0.5 * d.height
        m += mi
        sx += mi * cx
        sy += mi * cy
        items.append((mi, cx, cy, d.width, d.height))
    if m <= 0.0:
        return (0.0, 0.0, 0.0, 1.0)
    cgx, cgy = sx / m, sy / m
    cell2 = config.CELL_M * config.CELL_M
    inertia = 0.0
    for mi, cx, cy, w, h in items:
        dx, dy = cx - cgx, cy - cgy
        inertia += mi * ((w * w + h * h) / 12.0 + dx * dx + dy * dy) * cell2
    return (m, cgx, cgy, max(inertia, 1e-6))
