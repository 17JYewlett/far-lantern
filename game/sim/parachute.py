"""Parachutes for `World`: packed, armed, open, spent; a canopy that opens too fast tears.

Each parachute part (a row with `chute_area` > 0 in parts.py) has a state, keyed
by its (gx, gy) cell like `Vessel.part_fuel`:

    packed   a blunt cap on the stack; its drag is the part row's drag_coefficient
    armed    waiting: it opens by itself on the way down, in air, once the
             dynamic pressure is below config.SIM_CHUTE_AUTO_Q
    open     the canopy pulls against the air at the top of the part; it
             inflates over config.SIM_CHUTE_INFLATE_S
    spent    collapsed for good once the vessel came to rest (no drag, cannot reopen)

A canopy that opens against more than config.SIM_CHUTE_OPEN_MAX_Q tears: the
part is destroyed ("chute_torn", then "part_destroyed"). Dynamic pressure is
0.5 * air density * speed^2, so the same canopy can open much faster where the
air is thin: `World.chute_safe_speed()` says how fast, right now. A parachute
with a part directly on top of it (an escape tower) cannot open; armed, it
opens once that part has gone.

The canopy force is computed from the air speed of its anchor and applied there,
so a vessel hangs nose-up under it; the swing is damped implicitly so a light
canister on a big canopy cannot ring. Drag only exists in air: no air, no help.
Events: chute_armed, chute_open, chute_torn, chute_spent (keys in events.EVENT_DATA).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from .partgraph import Cell, occupancy

START_AREA = 0.06          # fraction of the full canopy the moment it opens (then it grows)
CANOPY_CD = 1.4            # drag coefficient used to turn the drag area into a canopy diameter for drawing
SLOW_CANOPY_SPEED = 2.0    # m/s: below this air speed the drawn canopy blends back to above the nose


@dataclass
class ChuteState:
    state: str = "packed"          # "packed" | "armed" | "open" | "spent"
    opened_at: float = 0.0         # sim time the canopy opened

    def inflation(self, now: float) -> float:
        """0..1: how much of the full canopy is out (smoothstep over SIM_CHUTE_INFLATE_S)."""
        if self.state != "open":
            return 0.0
        t = min(1.0, max(0.0, (now - self.opened_at) / max(config.SIM_CHUTE_INFLATE_S, 1e-6)))
        return START_AREA + (1.0 - START_AREA) * t * t * (3.0 - 2.0 * t)


@dataclass
class Canopy:
    """An open canopy, for drawing. Positions are relative to the vessel's body."""

    part: Cell                     # (gx, gy) of the parachute part
    anchor_x: float                # where the risers meet the part
    anchor_y: float
    x: float                       # suggested canopy centre, config.SIM_CHUTE_RISER_M from the anchor
    y: float
    angle: float                   # world direction from the anchor to the canopy
    diameter: float                # metres, full size times the inflation
    inflation: float               # 0..1


class ParachuteMixin:
    """The parachute half of `World`'s features (see features.py)."""

    # ------------------------------------------------------------- queries
    def _chute_parts(self) -> list[tuple[int, Cell]]:
        return [(i, p.key) for i, p in enumerate(self.vessel.design.parts) if p.pdef.chute_area > 0.0]

    def _chute(self, key: Cell) -> ChuteState:
        st = self._chutes.get(key)
        if st is None:
            st = self._chutes[key] = ChuteState()
        return st

    def chute_blocked(self, key: Cell) -> bool:
        """True when a part sits directly on top of this parachute (it cannot open)."""
        placed = self.vessel.design.parts
        occ = occupancy(placed)
        for p in placed:
            if p.key == key:
                d = p.pdef
                return any((p.gx + dx, p.gy + d.height) in occ for dx in range(d.width))
        return False

    def chute_states(self) -> dict[Cell, str]:
        """State of every parachute still on the vessel: {(gx, gy): "packed" | "armed" | "open" | "spent"}."""
        return {key: self._chute(key).state for _, key in self._chute_parts()}

    def chute_state(self) -> str:
        """One word for the HUD: "none", or the liveliest state among the vessel's parachutes."""
        states = set(self.chute_states().values())
        for s in ("open", "armed", "packed", "spent"):
            if s in states:
                return s
        return "none"

    def chute_open(self) -> bool:
        """Is any canopy open right now?"""
        return self.chute_state() == "open"

    def chute_safe_speed(self) -> float:
        """Fastest air speed (m/s) a canopy may open at in the air the vessel is in now (inf in vacuum)."""
        v = self.vessel
        rho = v.body.air_density(v.altitude_asl())
        return math.sqrt(2.0 * config.SIM_CHUTE_OPEN_MAX_Q / rho) if rho > 0.0 else math.inf

    def canopies(self) -> list[Canopy]:
        """Every open canopy, for the renderer. The canopy trails opposite the anchor's air speed."""
        v = self.vessel
        out: list[Canopy] = []
        if v.destroyed:
            return out
        for p in v.design.parts:
            d = p.pdef
            st = self._chutes.get(p.key)
            if d.chute_area <= 0.0 or st is None or st.state != "open":
                continue
            ax, ay = v.grid_to_local(p.gx + 0.5 * d.width, p.gy + d.height)
            ux, uy = self._anchor_air_velocity(ax, ay)
            speed = math.hypot(ux, uy)
            nose = v.angle
            trail = math.atan2(-uy, -ux) if speed > 1e-6 else nose
            k = min(1.0, speed / SLOW_CANOPY_SPEED)
            ang = nose + _wrap(trail - nose) * k
            infl = st.inflation(self.time)
            full = 2.0 * math.sqrt(d.chute_area / (math.pi * CANOPY_CD))
            r = config.SIM_CHUTE_RISER_M
            out.append(Canopy(p.key, ax, ay, ax + r * math.cos(ang), ay + r * math.sin(ang), ang,
                              full * math.sqrt(infl), infl))
        return out

    # ------------------------------------------------------------- actions
    def deploy_parachutes(self) -> str:
        """The parachute key. Returns what happened: "open", "armed", "torn" or "none".

        Falling through air, an unblocked packed or armed canopy opens now (and
        tears if the air is pushing too hard). Otherwise (above the air, still
        climbing, on the ground, or under a part that has not gone yet) it is
        armed and opens by itself on the way down once it safely can.
        """
        v = self.vessel
        if v.destroyed:
            return "none"
        results: list[str] = []
        falling = (not v.landed and v.vertical_speed() < 0.0
                   and v.body.air_density(v.altitude_asl()) > 0.0)
        for _, key in self._chute_parts():
            st = self._chute(key)
            if st.state not in ("packed", "armed"):
                continue
            if falling and not self.chute_blocked(key):
                results.append(self._open_chute(key, auto=False))
            elif st.state == "packed":
                self._arm_chute(key)
                results.append("armed")
            else:
                results.append("armed")
        for best in ("open", "armed", "torn"):
            if best in results:
                return best
        return "none"

    def arm_parachutes(self) -> int:
        """Arm every packed parachute (they open by themselves when safe). Returns how many were armed."""
        n = 0
        for _, key in self._chute_parts():
            if self._chute(key).state == "packed":
                self._arm_chute(key)
                n += 1
        return n

    def _arm_chute(self, key: Cell) -> None:
        self._chute(key).state = "armed"
        x, y = self._part_point(key)
        self._emit("chute_armed", part=key, x=x, y=y, body=self.vessel.body.id)

    def _open_chute(self, key: Cell, auto: bool) -> str:
        """Open one canopy now, or tear it if the air is pushing too hard. Returns "open" or "torn"."""
        v = self.vessel
        speed = v.speed()
        rho = v.body.air_density(v.altitude_asl())
        q = 0.5 * rho * speed * speed
        x, y = self._part_point(key)
        if q > config.SIM_CHUTE_OPEN_MAX_Q:
            self._emit("chute_torn", part=key, speed=speed, q=q, safe_speed=self.chute_safe_speed(),
                       x=x, y=y, body=v.body.id)
            idx = next(i for i, p in enumerate(v.design.parts) if p.key == key)
            self._chutes.pop(key, None)
            self._break_parts([idx], speed)            # "part_destroyed"; anything held only by it falls
            return "torn"
        st = self._chute(key)
        st.state = "open"
        st.opened_at = self.time
        self._predict_version += 1
        self._emit("chute_open", part=key, speed=speed, q=q, auto=auto, x=x, y=y, body=v.body.id)
        return "open"

    # ---------------------------------------------------------- per step
    def _anchor_air_velocity(self, ax: float, ay: float) -> tuple[float, float]:
        v = self.vessel
        rx, ry = ax - v.x, ay - v.y
        return (v.vx - v.angular_velocity * ry, v.vy + v.angular_velocity * rx)

    def _part_point(self, key: Cell) -> tuple[float, float]:
        v = self.vessel
        for p in v.design.parts:
            if p.key == key:
                return v.grid_to_local(*p.centre())
        return (v.x, v.y)

    def _chutes_before(self, dt: float) -> None:
        """Add every open canopy's pull to the vessel's outside forces, and damp the swing."""
        v = self.vessel
        if v.landed or not self._chutes:
            return
        rho = v.body.air_density(v.altitude_asl())
        if rho <= 0.0:
            return
        ca, sa = math.cos(v.angle), math.sin(v.angle)
        damping = 0.0
        for p in v.design.parts:
            d = p.pdef
            st = self._chutes.get(p.key)
            if d.chute_area <= 0.0 or st is None or st.state != "open":
                continue
            ax, ay = v.grid_to_local(p.gx + 0.5 * d.width, p.gy + d.height)
            rx, ry = ax - v.x, ay - v.y
            k = 0.5 * rho * d.chute_area * st.inflation(self.time)
            speed = v.speed()                       # the pull uses the centre's air speed ...
            if speed < 1e-6:
                continue
            f = k * speed
            # never more than stops the vessel in one step (an explicit step must not reverse it)
            f = min(f, 0.9 * v.mass / dt)
            fx, fy = -f * v.vx, -f * v.vy
            v.hanging = True
            v.ext_fwd += fx * ca + fy * sa
            v.ext_right += fx * sa - fy * ca
            v.ext_torque += rx * fy - ry * fx
            damping += k * speed * (rx * rx + ry * ry)     # ... and the swing is damped separately
        if damping > 0.0:
            v.angular_velocity /= 1.0 + damping / v.inertia * dt     # implicit: stable at any stiffness

    def _chutes_after(self, dt: float) -> None:
        """Armed canopies open when safe; open ones collapse once the vessel is at rest."""
        v = self.vessel
        live = {key for _, key in self._chute_parts()}
        for key in [k for k in self._chutes if k not in live]:
            del self._chutes[key]
        if v.destroyed or not self._chutes:
            return
        for key in list(self._chutes):
            st = self._chutes[key]
            if st.state == "armed" and not v.landed and v.vertical_speed() < 0.0:
                rho = v.body.air_density(v.altitude_asl())
                speed = v.speed()
                if rho > 0.0 and 0.5 * rho * speed * speed <= config.SIM_CHUTE_AUTO_Q \
                        and not self.chute_blocked(key):
                    self._open_chute(key, auto=True)
            elif st.state == "open" and v.landed and config.SIM_CHUTE_LANDED_SPENT:
                st.state = "spent"
                x, y = self._part_point(key)
                self._emit("chute_spent", part=key, x=x, y=y, body=v.body.id)


def _wrap(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi
