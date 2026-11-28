"""Rocket designs: parts on a build grid, placement rules, and the numbers the builder shows.

A design is pure data (a list of `PlacedPart`). Everything else here is derived
from it: which parts are attached to which, which engines are blocked, which
tanks feed which engines, mass, thrust, delta-v and the warnings.

`game/sim/vessel.py` re-exports the public names, so callers can import
`PlacedPart`, `RocketDesign`, `DesignStats` and `starter_designs` from either.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, Sequence

from game import config

from . import parts as parts_mod
from .bodies import Body
from .partgraph import (Cell, PlacedPart, adjacency, aero_table, blocked_engines,  # noqa: F401  (re-exported)
                        components, fuel_groups, keeper_index, lowest_decoupler, mass_properties,
                        occupancy, split_without)
from .parts import MOUNT_SIDE

THRUST_OFFSET_WARN_M = 0.12   # warn when the thrust line misses the centre of mass by more than this
STATS_GRAVITY = 9.0           # used for the thrust-to-weight readout when no body is given


@dataclass
class DesignStats:
    """What the builder shows next to a design. All of it is derived."""

    wet_mass: float
    dry_mass: float
    fuel_mass: float
    thrust: float                 # N at liftoff (every engine that can fire in the first stage)
    twr: float                    # thrust / weight on the given body
    delta_v: float                # m/s in vacuum, all stages
    com: tuple[float, float]      # centre of mass, grid coordinates
    cop: tuple[float, float]      # centre of pressure, grid coordinates
    thrust_offset: float          # metres the thrust line sits to the right (+) of the centre of mass
    height_m: float
    width_m: float
    stage_count: int
    warnings: list[str] = field(default_factory=list)
    # --- extras ---
    stage_delta_v: list[float] = field(default_factory=list)   # first stage first
    burn_time: float = 0.0        # seconds of first-stage thrust at full throttle
    part_count: int = 0


# ============================================================================
# RocketDesign
# ============================================================================
class RocketDesign:
    """A named list of parts on the build grid."""

    def __init__(self, name: str = "Untitled", parts: Iterable[PlacedPart] | None = None) -> None:
        self.name = name
        self.parts: list[PlacedPart] = list(parts) if parts is not None else []

    # ---------------------------------------------------------------- basics
    def copy(self) -> "RocketDesign":
        return RocketDesign(self.name, [PlacedPart(p.part_id, p.gx, p.gy, p.flip) for p in self.parts])

    def part_at(self, gx: int, gy: int) -> PlacedPart | None:
        for p in self.parts:
            d = p.pdef
            if p.gx <= gx < p.gx + d.width and p.gy <= gy < p.gy + d.height:
                return p
        return None

    def bounds(self) -> tuple[int, int, int, int]:
        """(min_gx, min_gy, max_gx, max_gy) with the max values exclusive. Empty design: all zeros."""
        if not self.parts:
            return (0, 0, 0, 0)
        x0 = min(p.gx for p in self.parts)
        y0 = min(p.gy for p in self.parts)
        x1 = max(p.gx + p.pdef.width for p in self.parts)
        y1 = max(p.gy + p.pdef.height for p in self.parts)
        return (x0, y0, x1, y1)

    def signature(self) -> str:
        """Stable key for sprite caches: same parts in the same places gives the same string."""
        items = sorted((p.gy, p.gx, p.part_id, p.flip) for p in self.parts)
        return ";".join(f"{pid}@{gx},{gy}{'f' if flip else ''}" for gy, gx, pid, flip in items)

    def as_tuples(self) -> list[tuple[str, int, int, bool]]:
        """(part_id, gx, gy, flip) tuples, the shape `game.art.render_design` takes."""
        return [(p.part_id, p.gx, p.gy, p.flip) for p in self.parts]

    # ------------------------------------------------------------- placement
    def side_flip_for(self, part_id: str, gx: int, gy: int) -> bool | None:
        """Which way a side-mounted part should face at this spot.

        Returns False (hangs on the right of a neighbour), True (hangs on the
        left), or None when it does not matter or there is no neighbour.
        """
        d = parts_mod.CATALOG.get(part_id)
        if d is None or d.mount != MOUNT_SIDE:
            return None
        occ = occupancy(self.parts)
        left = any((gx - 1, gy + j) in occ for j in range(d.height))
        right = any((gx + d.width, gy + j) in occ for j in range(d.height))
        if left and not right:
            return False
        if right and not left:
            return True
        return None

    def can_place(self, part_id: str, gx: int, gy: int, flip: bool = False) -> tuple[bool, str]:
        """Would this part fit here? Returns (ok, short reason for the player)."""
        d = parts_mod.CATALOG.get(part_id)
        if d is None:
            return (False, "Unknown part")
        if gx < 0 or gy < 0 or gx + d.width > config.GRID_W or gy + d.height > config.GRID_H:
            return (False, "Outside the workshop")
        occ = occupancy(self.parts)
        cells = [(gx + i, gy + j) for j in range(d.height) for i in range(d.width)]
        if any(c in occ for c in cells):
            return (False, "Something is already there")
        if not self.parts:
            return (True, "")
        side_touch = False
        stack_touch = False
        for (cx, cy) in cells:
            if (cx - 1, cy) in occ or (cx + 1, cy) in occ:
                side_touch = True
            for ny in (cy - 1, cy + 1):
                j = occ.get((cx, ny))
                if j is not None and self.parts[j].pdef.mount != MOUNT_SIDE:
                    stack_touch = True
        if d.mount == MOUNT_SIDE:
            if not side_touch:
                return (False, "Needs something beside it to hang on")
            return (True, "")
        if not (side_touch or stack_touch):
            return (False, "Must touch another part")
        return (True, "")

    def place(self, part_id: str, gx: int, gy: int, flip: bool = False) -> bool:
        """Add a part if `can_place` allows it. Side parts are turned to face their neighbour."""
        ok, _ = self.can_place(part_id, gx, gy, flip)
        if not ok:
            return False
        auto = self.side_flip_for(part_id, gx, gy)
        if auto is not None:
            flip = auto
        self.parts.append(PlacedPart(part_id, gx, gy, flip))
        return True

    def remove_at(self, gx: int, gy: int) -> bool:
        p = self.part_at(gx, gy)
        if p is None:
            return False
        self.parts.remove(p)
        return True

    # ------------------------------------------------------------ validation
    def is_connected(self) -> bool:
        if len(self.parts) <= 1:
            return True
        return len(components(len(self.parts), adjacency(self.parts))) == 1

    def working_engines(self) -> list[PlacedPart]:
        """Engines that can fire right now (nothing under the nozzle)."""
        blocked = blocked_engines(self.parts)
        return [p for i, p in enumerate(self.parts) if p.pdef.thrust > 0.0 and i not in blocked]

    def validate(self) -> tuple[bool, str]:
        """Can this fly? Returns (ok, message for the player)."""
        if not self.parts:
            return (False, "Nothing here yet. Start with a pod.")
        pods = [p for p in self.parts if p.pdef.is_command]
        if not pods:
            return (False, "It needs a pod for the pilot.")
        if len(pods) > 1:
            return (False, "Only one pod, please.")
        if not self.is_connected():
            return (False, "Some parts are not attached to the rest.")
        if not self.working_engines():
            if any(p.pdef.thrust > 0.0 for p in self.parts):
                return (False, "The engine is blocked. It needs open space below it.")
            return (False, "It needs an engine.")
        return (True, "Ready to fly.")

    # ----------------------------------------------------------------- stats
    def stats(self, body: Body | None = None) -> DesignStats:
        """Mass, thrust, delta-v, balance points and warnings. `body` sets the gravity for TWR (default 9 m/s^2)."""
        gravity = body.surface_gravity if body is not None else STATS_GRAVITY
        placed = self.parts
        x0, y0, x1, y1 = self.bounds()
        warnings: list[str] = []
        if not placed:
            return DesignStats(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, (0.0, 0.0), (0.0, 0.0), 0.0, 0.0, 0.0, 0,
                               ["Nothing here yet."])
        occ = occupancy(placed)
        wet, cgx, cgy, _ = mass_properties(placed)
        dry = sum(p.pdef.dry_mass for p in placed)
        fuel_mass = wet - dry

        blocked = blocked_engines(placed, occ)
        thrust = 0.0
        thrust_x = 0.0
        burn_time = 0.0
        for i, p in enumerate(placed):
            d = p.pdef
            if d.thrust > 0.0 and i not in blocked:
                thrust += d.thrust
                thrust_x += d.thrust * (p.gx + 0.5 * d.width)
        thrust_offset = (thrust_x / thrust - cgx) * config.CELL_M if thrust > 0.0 else 0.0

        table = aero_table(placed, occ)
        lat = sum(row[4] for row in table)
        if lat > 0.0:
            cop = (sum(row[0] * row[4] for row in table) / lat, sum(row[1] * row[4] for row in table) / lat)
        else:
            cop = (cgx, cgy)

        stage_dv, burn_time = _staged_delta_v(placed)
        stage_count = 1 + sum(1 for p in placed if p.pdef.is_decoupler)
        twr = thrust / (wet * gravity) if wet > 0.0 and gravity > 0.0 else 0.0

        pods = sum(1 for p in placed if p.pdef.is_command)
        if pods == 0:
            warnings.append("No pod: nobody can fly it.")
        elif pods > 1:
            warnings.append("More than one pod.")
        if not self.is_connected():
            warnings.append("Some parts are not attached.")
        for i in sorted(blocked):
            # An engine waiting above a decoupler is normal: it lights after staging.
            below = {occ.get((placed[i].gx + dx, placed[i].gy - 1)) for dx in range(placed[i].pdef.width)}
            if not any(j is not None and placed[j].pdef.is_decoupler for j in below):
                warnings.append(f"{placed[i].pdef.name} is blocked by the part below it.")
        if thrust <= 0.0:
            warnings.append("No engine that can fire.")
        elif twr < 1.0:
            warnings.append("Too heavy to lift off: thrust is less than weight.")
        elif twr < 1.15:
            warnings.append("Barely lifts off: thrust is only just above weight.")
        if thrust > 0.0 and abs(thrust_offset) > THRUST_OFFSET_WARN_M:
            warnings.append("Thrust is off-centre: it will want to spin.")
        if cop[1] > cgy + 0.25:
            warnings.append("Top-heavy in the air: add fins low down.")
        if thrust > 0.0 and fuel_mass <= 0.0:
            warnings.append("No fuel.")

        return DesignStats(
            wet_mass=wet, dry_mass=dry, fuel_mass=fuel_mass, thrust=thrust, twr=twr,
            delta_v=sum(stage_dv), com=(cgx, cgy), cop=cop, thrust_offset=thrust_offset,
            height_m=(y1 - y0) * config.CELL_M, width_m=(x1 - x0) * config.CELL_M,
            stage_count=stage_count, warnings=warnings,
            stage_delta_v=stage_dv, burn_time=burn_time, part_count=len(placed),
        )

    # --------------------------------------------------------- serialisation
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "parts": [{"part_id": p.part_id, "gx": p.gx, "gy": p.gy, "flip": p.flip} for p in self.parts],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "RocketDesign":
        out = cls(str(d.get("name", "Untitled")))
        for item in d.get("parts", []):
            if item.get("part_id") in parts_mod.CATALOG:
                out.parts.append(PlacedPart(str(item["part_id"]), int(item["gx"]), int(item["gy"]),
                                            bool(item.get("flip", False))))
        return out

    def __repr__(self) -> str:
        return f"RocketDesign({self.name!r}, {len(self.parts)} parts)"


# ============================================================================
# Delta-v with staging
# ============================================================================
def _liquid_stage(current: Sequence[PlacedPart], fuel: dict[Cell, float]) -> tuple[float, float, list[Cell]]:
    """(thrust, flow, tanks) of the liquid engines that can fire now and the tanks they reach."""
    occ = occupancy(current)
    adj = adjacency(current, occ)
    blocked = blocked_engines(current, occ)
    thrust = flow = 0.0
    tanks: list[Cell] = []
    for group in fuel_groups(current, adj):
        engines = [current[i] for i in group
                   if current[i].pdef.thrust > 0.0 and current[i].pdef.throttleable and i not in blocked]
        if not engines:
            continue
        group_tanks = [current[i].key for i in group
                       if current[i].pdef.fuel_capacity > 0.0 and current[i].pdef.thrust <= 0.0]
        if sum(fuel.get(k, 0.0) for k in group_tanks) <= 0.0:
            continue
        tanks.extend(group_tanks)
        for e in engines:
            thrust += e.pdef.thrust
            flow += e.pdef.thrust / e.pdef.exhaust_velocity
    return thrust, flow, tanks


def _drain(fuel: dict[Cell, float], tanks: Sequence[Cell], amount: float) -> None:
    """Take `amount` kg out of `tanks` in the order the flight draws it (flight.run_engines):
    lowest row first, the tanks of a row together."""
    rows: dict[int, list[Cell]] = {}
    for k in tanks:
        rows.setdefault(k[1], []).append(k)
    for gy in sorted(rows):
        row = rows[gy]
        for _ in range(len(row)):
            live = [k for k in row if fuel.get(k, 0.0) > 0.0]
            if not live or amount <= 0.0:
                break
            share = amount / len(live)
            for k in live:
                take = min(fuel[k], share)
                fuel[k] -= take
                amount -= take
        if amount <= 1e-9:
            return


def _staged_delta_v(placed: Sequence[PlacedPart]) -> tuple[list[float], float]:
    """Vacuum delta-v of each stage (first stage first) and the first stage's burn time.

    Mirrors what the flight sim does: engines with a part under the nozzle wait,
    boosters burn alongside the liquid engines and drop when empty (taking
    whatever hangs on them along), tanks feed only the engines on their side of
    a decoupler. Engines that burn at the same time are treated as one pool.
    """
    current = [PlacedPart(p.part_id, p.gx, p.gy, p.flip) for p in placed]
    fuel: dict[Cell, float] = {p.key: p.pdef.fuel_capacity for p in current if p.pdef.fuel_capacity > 0.0}
    out: list[float] = []
    first_burn = 0.0
    for stage in range(len(placed) + 1):
        if not current:
            break
        blocked = blocked_engines(current, occupancy(current))
        mass = sum(p.pdef.dry_mass + fuel.get(p.key, 0.0) for p in current)
        boosters = [p for i, p in enumerate(current)
                    if p.pdef.thrust > 0.0 and not p.pdef.throttleable and i not in blocked and fuel.get(p.key, 0.0) > 0.0]
        liquid_thrust, liquid_flow, tanks = _liquid_stage(current, fuel)
        liquid_fuel = sum(fuel.get(k, 0.0) for k in tanks)
        dv = 0.0
        burn = 0.0
        if boosters:
            flow_b = sum(b.pdef.thrust / b.pdef.exhaust_velocity for b in boosters)
            thrust_b = sum(b.pdef.thrust for b in boosters)
            t_b = min(fuel[b.key] / (b.pdef.thrust / b.pdef.exhaust_velocity) for b in boosters)
            used_liquid = min(liquid_fuel, liquid_flow * t_b)
            used = flow_b * t_b + used_liquid
            share = used_liquid / (liquid_flow * t_b) if liquid_flow > 0.0 else 0.0
            impulse = (thrust_b + liquid_thrust * share) * t_b
            if used > 0.0 and mass > used:
                dv += (impulse / used) * math.log(mass / (mass - used))
            mass -= used + sum(b.pdef.dry_mass for b in boosters)
            for b in boosters:      # a booster with fuel left over still drops with the rest
                mass -= max(0.0, fuel[b.key] - (b.pdef.thrust / b.pdef.exhaust_velocity) * t_b)
                fuel[b.key] = 0.0
            burn += t_b
            # Whatever hangs on a spent booster leaves with it, as in World._drop_boosters.
            _drain(fuel, tanks, used_liquid)
            kept, _ = split_without(current, [i for i, p in enumerate(current) if p in boosters])
            keep = {current[i].key for i in kept}
            for p in current:
                if p.key not in keep and p not in boosters:
                    mass -= p.pdef.dry_mass + fuel.pop(p.key, 0.0)
            current = [current[i] for i in kept]
            liquid_thrust, liquid_flow, tanks = _liquid_stage(current, fuel)
            liquid_fuel = sum(fuel.get(k, 0.0) for k in tanks)
        if liquid_flow > 0.0 and liquid_fuel > 0.0 and mass > liquid_fuel:
            dv += (liquid_thrust / liquid_flow) * math.log(mass / (mass - liquid_fuel))
            burn += liquid_fuel / liquid_flow
        for k in tanks:
            fuel[k] = 0.0
        out.append(dv)
        if stage == 0:
            first_burn = burn
        dec = lowest_decoupler(current)
        if dec is None:
            break
        kept, _ = split_without(current, [dec])
        current = [current[i] for i in kept]
    return out, first_burn


# ============================================================================
# Starter designs
# ============================================================================
def _build(name: str, rows: Sequence[tuple[str, int, int] | tuple[str, int, int, bool]]) -> RocketDesign:
    design = RocketDesign(name)
    for row in rows:
        design.parts.append(PlacedPart(row[0], row[1], row[2], bool(row[3]) if len(row) > 3 else False))
    return design


def starter_designs() -> dict[str, RocketDesign]:
    """Ready-made rockets. Fresh copies every call, so callers may edit them freely.

    "Starter"  one stage: reaches low orbit of the home world with fuel to spare.
    "Explorer" two stages with boosters and a legged lander: reaches and lands on the near moon.
    "Hopper"   a tiny legged lander for practising touchdowns.
    """
    cx = config.GRID_W // 2 - 1          # left column of a two-wide stack on the centreline
    left, right = cx - 1, cx + 2         # columns for side-mounted parts
    starter = _build("Starter", [
        ("engine", cx, 0),
        ("tank_l", cx, 2),
        ("pod", cx, 6),
        ("fin", left, 0, True),
        ("fin", right, 0, False),
    ])
    explorer = _build("Explorer", [
        # first stage
        ("engine", cx, 0),
        ("tank_l", cx, 2),
        ("booster", left, 1, True),
        ("booster", right, 1, False),
        ("fin", left - 1, 1, True),
        ("fin", right + 1, 1, False),
        ("decoupler", cx, 6),
        # lander
        ("engine_s", cx, 7),
        ("tank_s", cx, 8),
        ("pod", cx, 10),
        ("leg", left, 6, True),
        ("leg", right, 6, False),
    ])
    hopper = _build("Hopper", [
        ("engine_s", cx, 1),
        ("tank_s", cx, 2),
        ("pod", cx, 4),
        ("leg", left, 0, True),
        ("leg", right, 0, False),
    ])
    return {"Starter": starter, "Explorer": explorer, "Hopper": hopper}
