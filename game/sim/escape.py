"""The escape tower for `World`: pull the pod clear of a rocket in trouble.

`World.fire_escape()` does, in one step:

    1. separate the pod group (the command pod and every part attached to it
       that sits no lower than the pod's own bottom row: its parachute, the
       tower, anything beside it) from the rest of the stack, which becomes
       debris pushed back and away (config.SIM_ESCAPE_DROP_KICK)
    2. light the tower's motor: the part row's `escape_thrust` for
       `escape_burn` seconds, pushing through the centre of mass along the
       nose with a sideways share (config.SIM_ESCAPE_SIDE_FRACTION) toward the
       right of the nose, so the pod climbs off the rocket's line
    3. when the burn ends, the spent tower lets go ("escape_jettisoned") and
       falls as debris; a parachute it was sitting on can open from then on

The tower needs a pod below it in the same stack, and fires once. It works on
the pad, too. Events: escape_fired, escape_jettisoned (keys in events.EVENT_DATA).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import design as design_mod
from .partgraph import PlacedPart

NOZZLE_SPLAY = 0.55        # radians each of the tower's two drawn plumes leans out from straight back
NOZZLE_SIZE = 0.35         # metres: width of each drawn plume


@dataclass
class EscapeBurn:
    part: PlacedPart           # the tower (still on the vessel while it burns)
    thrust: float
    ends: float                # sim time the motor stops and the tower lets go


class EscapeMixin:
    """The escape-tower half of `World`'s features (see features.py)."""

    def escape_ready(self) -> bool:
        """Can the escape tower fire now? (a tower above a pod, not fired yet, the vessel intact)"""
        return self._escape_plan() is not None

    def escape_burning(self) -> bool:
        """True while the escape motor is pushing."""
        return self._escape is not None

    def _escape_plan(self) -> tuple[int, list[int]] | None:
        """(tower index, pod-group indices), or None when there is nothing to fire."""
        v = self.vessel
        if v.destroyed or self._escape is not None:
            return None
        placed = v.design.parts
        pod = next((i for i, p in enumerate(placed) if p.pdef.is_command), None)
        if pod is None:
            return None
        group = pod_group(placed, pod)
        towers = [i for i in group if placed[i].pdef.escape_thrust > 0.0]
        if not towers:
            return None
        tower = max(towers, key=lambda i: (placed[i].gy, -placed[i].gx))
        return tower, group

    def fire_escape(self) -> bool:
        """Fire the escape tower (see the module docstring). False when there is none to fire."""
        plan = self._escape_plan()
        if plan is None:
            return False
        tower_i, group = plan
        v = self.vessel
        placed = v.design.parts
        tower = placed[tower_i]
        keep = set(group)
        rest = [i for i in range(len(placed)) if i not in keep]
        chunks = []
        if rest:
            adj = design_mod.adjacency(placed)
            for comp in design_mod.components(len(placed), adj, skip=group):
                chunks.append(v.make_chunk(comp))
        v.design.parts = [placed[i] for i in sorted(keep)]
        v.rebuild_keep_position()
        ca, sa = math.cos(v.angle), math.sin(v.angle)
        dropped_mass = 0.0
        dropped_parts = 0
        for c in chunks:
            dx, dy = c.x - v.x, c.y - v.y
            d = math.hypot(dx, dy)
            ux, uy = (dx / d, dy / d) if d > 1e-6 else (-ca, -sa)
            kick = config.SIM_ESCAPE_DROP_KICK / max(c.mass, 1.0)
            c.vx += ux * kick
            c.vy += uy * kick
            dropped_mass += c.mass
            dropped_parts += len(c.parts)
            self._add_debris(c, spin=0.0)
        if v.landed:
            v.landed = False                    # the motor lifts it; contact sorts out the rest
            self._rest_time = 0.0
        d = tower.pdef
        self._escape = EscapeBurn(tower, d.escape_thrust, self.time + d.escape_burn)
        self._rails = None
        self._predict_version += 1
        x, y = v.grid_to_local(*tower.centre())
        self._emit("escape_fired", part=tower.key, thrust=d.escape_thrust, burn=d.escape_burn,
                   dropped_parts=dropped_parts, dropped_mass=dropped_mass, speed=v.speed(),
                   altitude=v.altitude(), x=x, y=y, body=v.body.id)
        return True

    # ---------------------------------------------------------- per step
    def _escape_before(self, dt: float) -> None:
        burn = self._escape
        if burn is None:
            return
        v = self.vessel
        side = config.SIM_ESCAPE_SIDE_FRACTION
        norm = 1.0 / math.sqrt(1.0 + side * side)
        v.ext_fwd += burn.thrust * norm
        v.ext_right += burn.thrust * side * norm
        p = burn.part
        w = p.pdef.width
        y = p.gy + 0.3
        v.extra_plumes.append((p.gx + 0.2 * w, y, math.pi - NOZZLE_SPLAY, 1.0, NOZZLE_SIZE))
        v.extra_plumes.append((p.gx + 0.8 * w, y, math.pi + NOZZLE_SPLAY, 1.0, NOZZLE_SIZE))
        self._predict_version += 1

    def _escape_after(self, dt: float) -> None:
        burn = self._escape
        if burn is None or self.time < burn.ends - 1e-9:
            return
        self._escape = None
        v = self.vessel
        placed = v.design.parts
        idx = next((i for i, p in enumerate(placed) if p is burn.part), None)
        if idx is None or v.destroyed:
            return
        x, y = v.grid_to_local(*burn.part.centre())
        chunk = v.make_chunk([idx])
        kept, dropped = design_mod.split_without(placed, [idx], attach_removed=False)
        loose = [v.make_chunk(g) for g in dropped]
        v.design.parts = [placed[i] for i in kept]
        v.rebuild_keep_position()
        kick = config.SIM_ESCAPE_JETTISON_KICK / max(chunk.mass, 1.0)
        chunk.vx += math.cos(v.angle) * kick
        chunk.vy += math.sin(v.angle) * kick
        self._add_debris(chunk, spin=0.6)
        for c in loose:
            self._add_debris(c, spin=0.0)
        self._predict_version += 1
        self._emit("escape_jettisoned", part=burn.part.key, speed=v.speed(), altitude=v.altitude(),
                   x=x, y=y, body=v.body.id)


def pod_group(placed: list[PlacedPart], pod: int) -> list[int]:
    """Indices of the pod and every part attached to it that sits no lower than the pod's bottom row."""
    floor = placed[pod].gy
    adj = design_mod.adjacency(placed)
    seen = {pod}
    stack = [pod]
    while stack:
        i = stack.pop()
        for j in adj[i]:
            if j not in seen and placed[j].gy >= floor:
                seen.add(j)
                stack.append(j)
    return sorted(seen)
