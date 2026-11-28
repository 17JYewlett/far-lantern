"""Injected failures for `World`: `inject_failure(part_key, "joint_leak", at_time)`.

The only kind is "joint_leak". From `at_time` (sim seconds, the World's clock)
the named part leaks hot gas sideways from its lower joint:

    * a plume pointing out from the rocket's side (a Plume like any engine's,
      so the renderer already draws it), growing over config.SIM_LEAK_RAMP_S
    * a sideways shove of config.SIM_LEAK_SIDE_FORCE at the joint (the stack yaws)
    * if the part is a burning engine or booster, config.SIM_LEAK_THRUST_LOSS
      of its thrust goes out of the side instead of out of the nozzle
    * a booster with a failure pending or leaking keeps its grip when it runs
      dry: the joint is what is failing, it cannot be let go cleanly

config.SIM_LEAK_BREAKUP_S after the leak starts, the stack it is on breaks up
("breakup"): every part becomes its own piece of debris, flung apart. If that
stack is still the vessel, the vessel is lost ("crash", cause "breakup"); if
the escape tower pulled the pod off first, only the abandoned debris comes
apart. The leak shows and pushes whether or not the engine is burning.

Deterministic, story-free: the sim does not know what a seal is. Events:
failure, breakup (keys in events.EVENT_DATA).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import partgraph
from .debris import Debris
from .partgraph import Cell, PlacedPart
from .vessel import Chunk

FAILURE_KINDS = ("joint_leak",)
LEAK_JOINT_GY = 1.0        # cells above the part's bottom edge where the leak shows
LEAK_DOWN_TILT = 0.35      # radians the side plume leans back from straight out
PENDING_BUSY_S = 2.0       # rails warp is refused this long before a failure is due


@dataclass
class Failure:
    kind: str
    part: PlacedPart           # tracked by identity: it may move from the vessel into debris
    at_time: float
    state: str = "pending"     # "pending" | "leaking" | "broken" | "void" (its part was gone before it began)
    started: float = 0.0

    @property
    def breakup_time(self) -> float:
        return self.started + config.SIM_LEAK_BREAKUP_S


class FailureMixin:
    """The failure half of `World`'s features (see features.py)."""

    def inject_failure(self, part_key: str | Cell, kind: str = "joint_leak", at_time: float | None = None) -> bool:
        """Plan a failure. `part_key` is a part id ("booster": the first such part, lowest row then
        leftmost) or a (gx, gy) cell; `at_time` is sim time (default: now). False if no such part."""
        if kind not in FAILURE_KINDS:
            raise ValueError(f"unknown failure kind {kind!r}; expected one of {FAILURE_KINDS}")
        placed = sorted(self.vessel.design.parts, key=lambda p: (p.gy, p.gx))
        if isinstance(part_key, str):
            part = next((p for p in placed if p.part_id == part_key), None)
        else:
            part = next((p for p in placed if p.key == tuple(part_key)), None)
        if part is None:
            return False
        self.failures.append(Failure(kind, part, self.time if at_time is None else float(at_time)))
        return True

    def clear_failures(self) -> None:
        self.failures.clear()

    def leaking(self) -> bool:
        """True while a leak is pushing on the vessel."""
        return any(f.state == "leaking" and self._on_vessel(f.part) for f in self.failures)

    def _on_vessel(self, part: PlacedPart) -> bool:
        return any(p is part for p in self.vessel.design.parts)

    def _failure_busy(self) -> bool:
        return any(f.state == "leaking" or (f.state == "pending" and f.at_time - self.time < PENDING_BUSY_S)
                   for f in self.failures)

    def _keep_leaking_boosters(self) -> None:
        """Called right after flight.advance: a failing booster does not drop when it runs dry."""
        v = self.vessel
        if not v._empty_boosters or not self.failures:
            return
        held = {id(f.part) for f in self.failures if f.state in ("pending", "leaking")}
        placed = v.design.parts
        v._empty_boosters[:] = [i for i in v._empty_boosters if i >= len(placed) or id(placed[i]) not in held]

    # ---------------------------------------------------------- per step
    def _failures_before(self, dt: float) -> None:
        if not self.failures:
            return
        v = self.vessel
        for f in self.failures:
            if f.state == "pending" and self.time >= f.at_time:
                if v.destroyed or not self._on_vessel(f.part):
                    f.state = "void"
                    continue
                f.state = "leaking"
                f.started = self.time
                x, y = v.grid_to_local(f.part.gx + 0.5 * f.part.pdef.width, f.part.gy + LEAK_JOINT_GY)
                self._emit("failure", failure=f.kind, part_id=f.part.part_id, part=f.part.key,
                           breakup_in=config.SIM_LEAK_BREAKUP_S, x=x, y=y, body=v.body.id)
            if f.state == "leaking" and not v.destroyed and self._on_vessel(f.part):
                self._leak_push(f)

    def _leak_push(self, f: Failure) -> None:
        v = self.vessel
        p = f.part
        d = p.pdef
        t = min(1.0, (self.time - f.started) / max(config.SIM_LEAK_RAMP_S, 1e-6))
        s = t * t * (3.0 - 2.0 * t)
        com_gx, com_gy = v.com_grid()
        out = 1.0 if p.gx + 0.5 * d.width >= com_gx else -1.0        # which side of the rocket it is on
        jx = p.gx + (d.width if out > 0.0 else 0.0)                    # the outer face of the joint
        jy = p.gy + LEAK_JOINT_GY
        cell = config.CELL_M
        rr, ff = (jx - com_gx) * cell, (jy - com_gy) * cell
        # the plume goes out (and a little back); it shoves the joint the other way
        push = -out * config.SIM_LEAK_SIDE_FORCE * s
        v.ext_right += push
        v.ext_torque += -ff * push
        engine = next((e for e in v._engines if e.index < len(v.design.parts)
                       and v.design.parts[e.index] is p), None)
        if engine is not None and engine.power > 0.0:
            lost = config.SIM_LEAK_THRUST_LOSS * engine.thrust * engine.power * s
            erx = (engine.nozzle_gx - com_gx) * cell
            v.ext_fwd -= lost
            v.ext_torque -= erx * lost
        rel = -out * (math.pi / 2.0 + LEAK_DOWN_TILT)          # right of the nose is -pi/2
        v.extra_plumes.append((jx, jy, rel, s, config.SIM_LEAK_PLUME_SIZE))
        self._predict_version += 1

    def _failures_after(self, dt: float) -> None:
        for f in self.failures:
            if f.state == "leaking" and self.time >= f.breakup_time - 1e-9:
                f.state = "broken"
                if not self.vessel.destroyed and self._on_vessel(f.part):
                    self._break_up_vessel(f)
                else:
                    self._break_up_debris(f)

    # ------------------------------------------------------------ break-up
    def _break_up_vessel(self, f: Failure) -> None:
        v = self.vessel
        placed = v.design.parts
        keep = partgraph.keeper_index(placed)
        pieces = [v.make_chunk([i]) for i in range(len(placed)) if i != keep]
        x, y, speed = v.x, v.y, v.speed()
        self._emit("breakup", failure=f.kind, part_id=f.part.part_id, on_vessel=True, pieces=len(pieces) + 1,
                   x=x, y=y, body=v.body.id)
        for n, c in enumerate(pieces):
            self._fling(c, x, y, n)
            self._add_debris(c, spin=_spin(n))
        if keep is not None:
            v.design.parts = [placed[keep]]
            v.rebuild_keep_position()
        self._crash("breakup", speed)

    def _break_up_debris(self, f: Failure) -> None:
        piece = next((d for d in self.debris if any(p is f.part for p in d.design.parts)), None)
        if piece is None:
            return
        self.debris.remove(piece)
        parts = list(piece.design.parts)
        self._emit("breakup", failure=f.kind, part_id=f.part.part_id, on_vessel=False, pieces=len(parts),
                   x=piece.x, y=piece.y, body=piece.body.id)
        com_gx, com_gy = piece.com_grid()
        ca, sa = math.cos(piece.angle), math.sin(piece.angle)
        cell = config.CELL_M
        for n, p in enumerate(parts):
            cx, cy = p.centre()
            right, fwd = (cx - com_gx) * cell, (cy - com_gy) * cell
            rx, ry = fwd * ca + right * sa, fwd * sa - right * ca
            w = piece.angular_velocity
            mass = max(p.pdef.dry_mass, 1.0)
            c = Chunk([p], {}, piece.x + rx, piece.y + ry, piece.vx - w * ry, piece.vy + w * rx, mass)
            self._fling(c, piece.x, piece.y, n)
            self.debris.append(Debris(self._next_debris_id, piece.body, c, piece.angle, w + _spin(n)))
            self._next_debris_id += 1
        while len(self.debris) > config.SIM_MAX_DEBRIS:
            del self.debris[0]

    def _fling(self, c: Chunk, x: float, y: float, n: int) -> None:
        """Push a piece away from the break-up's centre (straight out, or a fixed spread if it is at the centre)."""
        dx, dy = c.x - x, c.y - y
        d = math.hypot(dx, dy)
        if d < 1e-6:
            a = 2.399963 * n                              # golden-angle spread: deterministic, never all one way
            dx, dy, d = math.cos(a), math.sin(a), 1.0
        kick = config.SIM_BREAKUP_KICK / max(c.mass, 1.0)
        c.vx += dx / d * kick
        c.vy += dy / d * kick


def _spin(n: int) -> float:
    """A deterministic tumble for the n-th piece of a break-up, rad/s."""
    return ((n * 37) % 7 - 3) * 0.45
