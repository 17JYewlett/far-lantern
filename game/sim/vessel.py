"""The flying rocket: one rigid body whose properties are computed from its parts.

There is no joint solver. Mass, centre of mass, moment of inertia, thrust and
torque all come from where the parts sit on the grid, so an off-centre engine
spins the craft and fins low down keep the nose forward without special cases.

The forces themselves are applied in `flight.py`; ground contact is in
`contact.py`; `world.py` owns time, events, staging and warp.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import design as design_mod
from .bodies import Body
from .design import (Cell, DesignStats, PlacedPart, RocketDesign,  # noqa: F401  (re-exported)
                     starter_designs)

SAS_MODES = ("off", "hold", "prograde", "retrograde", "up")

NOZZLE_WIDTH_FRACTION = 0.72      # plume width as a fraction of the engine's width


@dataclass
class Plume:
    """One running engine, for particles and light."""

    x: float                  # nozzle position, relative to vessel.body
    y: float
    angle: float              # direction the exhaust travels
    power: float              # 0..1
    size: float               # nozzle width in metres


@dataclass
class EngineState:
    """Cached facts about one engine that is able to fire."""

    key: Cell                 # (gx, gy) of the part, also its key in Vessel.part_fuel
    index: int                # index into design.parts
    nozzle_gx: float          # nozzle position in grid coordinates (bottom centre of the part)
    nozzle_gy: float
    thrust: float             # N at full throttle
    exhaust_velocity: float
    gimbal: float             # radians
    throttleable: bool        # False = booster
    tanks: list[Cell]         # tanks it draws from, lowest row first (empty for boosters)
    width_m: float
    power: float = 0.0        # 0..1, what it did in the last step


@dataclass
class Chunk:
    """A group of parts that has just come loose (becomes Debris in the world)."""

    parts: list[PlacedPart]
    fuel: dict[Cell, float]
    x: float
    y: float
    vx: float
    vy: float
    mass: float


class Vessel:
    """State of the player's rocket. Positions and velocities are relative to `body`."""

    def __init__(self, design: RocketDesign, body: Body) -> None:
        self.design: RocketDesign = design.copy()
        self.body: Body = body
        self.x = 0.0
        self.y = body.radius
        self.vx = 0.0
        self.vy = 0.0
        self.angle = math.pi / 2.0
        self.angular_velocity = 0.0

        self.input_throttle = 0.0        # written by the scene, 0..1
        self.input_steer = 0.0           # written by the scene, -1..1, positive = counter-clockwise
        self.sas_mode = "hold"
        self._hold_angle: float | None = None
        self._hold_exact = False         # True when SAS captured the target itself (no angle wrapping needed)

        self.throttle = 0.0              # what the engines are doing, 0..1 (thrust / available thrust)
        self.throttle_command = 0.0      # the eased throttle the throttleable engines follow
        self.thrust_now = 0.0            # N, all engines
        self.landed = False              # resting and pinned to the ground
        self.destroyed = False
        self.in_contact = False          # touching the ground this step
        self.lifted_off = False          # set by flight.advance when thrust (not a wiggle) frees a landed vessel
        self.boosters_lit = False

        self.part_fuel: dict[Cell, float] = {
            p.key: p.pdef.fuel_capacity for p in self.design.parts if p.pdef.fuel_capacity > 0.0
        }
        self.fuel = 0.0                  # kg in tanks (boosters excluded)
        self.fuel_capacity = 0.0
        self.booster_fuel = 0.0
        self.stage_fuel = 0.0            # kg the engines that can fire right now can reach
        self.stage_fuel_capacity = 0.0
        self.mass = 0.0
        self.inertia = 1.0
        self.air_density = 0.0           # kg/m^3 where the vessel is (0 in vacuum)
        self.dynamic_pressure = 0.0      # Pa

        # caches, rebuilt by rebuild()
        self._com_gx = 0.0
        self._com_gy = 0.0
        self._engines: list[EngineState] = []
        self._aero: list[tuple[float, float, float, float, float]] = []
        self._contact_points: list[tuple[float, float, int]] = []
        self._tolerance: list[float] = []
        self._reaction_torque = 0.0
        self._max_thrust = 0.0
        self._bound_radius = 1.0
        self._bottom_offset = 0.0
        self._mass_items: list[tuple[Cell | None, float, float, float, float]] = []
        self._stage_tanks: list[Cell] = []
        self._mass_dirty = 0.0           # kg burned since the mass properties were last refreshed
        self._felt_x = 0.0               # smoothed proper acceleration, world axes
        self._felt_y = 0.0
        self._empty_boosters: list[int] = []
        self._fuel_out = False

        # Pushes from outside the engines (an open canopy, the escape motor, a leaking joint), in the
        # vessel frame. game/sim/features.py sets them before every step; flight.advance adds them in.
        self.ext_fwd = 0.0               # N toward the nose
        self.ext_right = 0.0             # N toward the right of the nose
        self.ext_torque = 0.0            # N m, positive = counter-clockwise
        # Plumes that are not engines, for the renderer: (gx, gy, angle from the heading, power, size m).
        self.extra_plumes: list[tuple[float, float, float, float, float]] = []
        self.cargo_mass = 0.0            # kg carried in the pod (crew, samples): see set_cargo
        self.hanging = False             # under an open canopy this step (SAS "hold" lets the canopy steer)
        self.rebuild()

    @property
    def hold_angle(self) -> float | None:
        """Heading that SAS "hold" steers to. None means "capture wherever the nose settles".

        Autopilots write this every step to fly a pitch programme.
        """
        return self._hold_angle

    @hold_angle.setter
    def hold_angle(self, value: float | None) -> None:
        self._hold_angle = value
        self._hold_exact = False

    # ============================================================= topology
    def rebuild(self) -> None:
        """Recompute every cache after the part list changed (staging, damage, a new design)."""
        placed = self.design.parts
        occ = design_mod.occupancy(placed)
        adj = design_mod.adjacency(placed, occ)
        blocked = design_mod.blocked_engines(placed, occ)
        cell = config.CELL_M

        live = {p.key for p in placed}
        self.part_fuel = {k: f for k, f in self.part_fuel.items() if k in live}

        group_of: dict[int, list[int]] = {}
        for group in design_mod.fuel_groups(placed, adj):
            for i in group:
                group_of[i] = group

        self._engines = []
        self._max_thrust = 0.0
        stage_tanks: set[Cell] = set()
        for i, p in enumerate(placed):
            d = p.pdef
            if d.thrust <= 0.0 or i in blocked:
                continue
            tanks: list[Cell] = []
            if d.throttleable:
                group = group_of.get(i, [])
                tank_parts = [placed[j] for j in group
                              if placed[j].pdef.fuel_capacity > 0.0 and placed[j].pdef.thrust <= 0.0]
                tank_parts.sort(key=lambda q: (q.gy, q.gx))
                tanks = [q.key for q in tank_parts]
                stage_tanks.update(tanks)
            self._engines.append(EngineState(
                key=p.key, index=i, nozzle_gx=p.gx + 0.5 * d.width, nozzle_gy=float(p.gy),
                thrust=d.thrust, exhaust_velocity=d.exhaust_velocity, gimbal=math.radians(d.gimbal_deg),
                throttleable=d.throttleable, tanks=tanks, width_m=d.width * cell,
            ))
            self._max_thrust += d.thrust
        self._stage_tanks = sorted(stage_tanks)

        self._aero = design_mod.aero_table(placed, occ)
        self._reaction_torque = sum(p.pdef.reaction_torque for p in placed)
        self._tolerance = [p.pdef.impact_tolerance for p in placed]

        # Contact points: the outline corners of the parts. A corner shared by
        # several parts belongs to the toughest of them (so a leg beside an
        # engine takes the knock).
        corners: dict[tuple[int, int], int] = {}
        for i, p in enumerate(placed):
            d = p.pdef
            for cx, cy in ((p.gx, p.gy), (p.gx + d.width, p.gy), (p.gx, p.gy + d.height),
                           (p.gx + d.width, p.gy + d.height)):
                if ((cx - 1, cy - 1) in occ and (cx, cy - 1) in occ and (cx - 1, cy) in occ and (cx, cy) in occ):
                    continue        # buried inside the rocket
                j = corners.get((cx, cy))
                if j is None or self._tolerance[i] > self._tolerance[j]:
                    corners[(cx, cy)] = i
        self._contact_points = [(float(cx), float(cy), i) for (cx, cy), i in sorted(corners.items())]

        self._mass_items = []
        holder = design_mod.keeper_index(placed) if self.cargo_mass > 0.0 else None
        for i, p in enumerate(placed):
            d = p.pdef
            cx, cy = p.centre()
            dry = d.dry_mass + (self.cargo_mass if i == holder else 0.0)
            self._mass_items.append((p.key if d.fuel_capacity > 0.0 else None, dry, cx, cy,
                                     (d.width * d.width + d.height * d.height) / 12.0))
        self.fuel_capacity = sum(p.pdef.fuel_capacity for p in placed if p.pdef.thrust <= 0.0)
        capacity = {p.key: p.pdef.fuel_capacity for p in placed}
        self.stage_fuel_capacity = sum(capacity[k] for k in self._stage_tanks)
        self._fuel_out = False
        self.refresh_mass(shift=False)

    def refresh_mass(self, shift: bool = True) -> None:
        """Recompute mass, centre of mass and inertia from the parts and their fuel.

        With `shift` the vessel's position follows the centre of mass as it
        moves through the hull (fuel draining), so no part jumps on screen.
        """
        fuel = self.part_fuel
        m = sx = sy = 0.0
        for key, dry, cx, cy, _ in self._mass_items:
            mi = dry + (fuel.get(key, 0.0) if key is not None else 0.0)
            m += mi
            sx += mi * cx
            sy += mi * cy
        if m <= 0.0:
            self.mass = 0.0
            self.inertia = 1.0
            return
        cgx, cgy = sx / m, sy / m
        inertia = 0.0
        for key, dry, cx, cy, shape in self._mass_items:
            mi = dry + (fuel.get(key, 0.0) if key is not None else 0.0)
            dx, dy = cx - cgx, cy - cgy
            inertia += mi * (shape + dx * dx + dy * dy)
        cell = config.CELL_M
        if shift:
            d_right = (cgx - self._com_gx) * cell
            d_fwd = (cgy - self._com_gy) * cell
            ca, sa = math.cos(self.angle), math.sin(self.angle)
            dx = d_fwd * ca + d_right * sa
            dy = d_fwd * sa - d_right * ca
            self.x += dx
            self.y += dy
            if not self.landed:
                self.vx -= self.angular_velocity * dy
                self.vy += self.angular_velocity * dx
        self._com_gx, self._com_gy = cgx, cgy
        self.mass = m
        self.inertia = max(inertia * cell * cell, 1e-3)
        self._mass_dirty = 0.0

        far = 0.0
        low = math.inf
        for cx, cy, _ in self._contact_points:
            d2 = (cx - cgx) ** 2 + (cy - cgy) ** 2
            if d2 > far:
                far = d2
            if cy < low:
                low = cy
        self._bound_radius = math.sqrt(far) * cell + 0.01
        self._bottom_offset = (cgy - low) * cell if low != math.inf else 0.0

        tank_fuel = booster_fuel = 0.0
        for p in self.design.parts:
            d = p.pdef
            if d.fuel_capacity > 0.0:
                if d.thrust > 0.0:
                    booster_fuel += fuel.get(p.key, 0.0)
                else:
                    tank_fuel += fuel.get(p.key, 0.0)
        self.fuel = tank_fuel
        self.booster_fuel = booster_fuel
        self.stage_fuel = sum(fuel.get(k, 0.0) for k in self._stage_tanks)

    def split(self, removed: list[int], attach_removed: bool) -> list[Chunk]:
        """Remove parts and let go of whatever is no longer attached to the pod.

        `removed` are indices into `design.parts` (a fired decoupler, or parts
        that broke). Returns the loose groups with the position and velocity
        their centres of mass had at the moment of separation. The vessel keeps
        the group with the pod and moves to its new centre of mass.
        """
        placed = self.design.parts
        kept, dropped = design_mod.split_without(placed, removed, attach_removed)
        chunks = [self.make_chunk(group) for group in dropped]
        self.design.parts = [placed[i] for i in kept]
        self.rebuild_keep_position()
        return chunks

    def make_chunk(self, indices: list[int]) -> Chunk:
        """Describe a group of this vessel's parts as a free-flying piece (does not remove them)."""
        placed = self.design.parts
        sub = [placed[i] for i in indices]
        sub_fuel = {p.key: self.part_fuel.get(p.key, 0.0) for p in sub if p.pdef.fuel_capacity > 0.0}
        mass, cgx, cgy, _ = design_mod.mass_properties(sub, sub_fuel)
        px, py = self.grid_to_local(cgx, cgy)
        rx, ry = px - self.x, py - self.y
        return Chunk(sub, sub_fuel, px, py,
                     self.vx - self.angular_velocity * ry, self.vy + self.angular_velocity * rx, mass)

    def rebuild_keep_position(self) -> None:
        """`rebuild()` after parts were removed, keeping the surviving parts where they are."""
        old_gx, old_gy = self._com_gx, self._com_gy
        self.rebuild()
        cell = config.CELL_M
        d_right = (self._com_gx - old_gx) * cell
        d_fwd = (self._com_gy - old_gy) * cell
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        dx = d_fwd * ca + d_right * sa
        dy = d_fwd * sa - d_right * ca
        self.x += dx
        self.y += dy
        self.vx -= self.angular_velocity * dy
        self.vy += self.angular_velocity * dx

    # ============================================================== queries
    def radius(self) -> float:
        """Distance from the body centre to the centre of mass."""
        return math.hypot(self.x, self.y)

    def altitude_asl(self) -> float:
        """Height of the centre of mass above the body's base radius (what the atmosphere uses)."""
        return math.hypot(self.x, self.y) - self.body.radius

    def altitude(self) -> float:
        """Height of the rocket's base above the terrain directly below (0 when standing upright)."""
        r = math.hypot(self.x, self.y)
        return r - self.body.surface_radius(math.atan2(self.y, self.x)) - self._bottom_offset

    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)

    def vertical_speed(self) -> float:
        """Speed away from the body centre (negative when falling)."""
        r = math.hypot(self.x, self.y)
        return (self.x * self.vx + self.y * self.vy) / r if r > 0.0 else 0.0

    def tangential_speed(self) -> float:
        """Signed sideways speed: positive is counter-clockwise around the body."""
        r = math.hypot(self.x, self.y)
        return (self.x * self.vy - self.y * self.vx) / r if r > 0.0 else 0.0

    def horizontal_speed(self) -> float:
        """Sideways speed over the ground (never negative)."""
        return abs(self.tangential_speed())

    def up_angle(self) -> float:
        """World angle of the direction away from the body centre."""
        return math.atan2(self.y, self.x)

    def tilt(self) -> float:
        """Angle between the nose and straight up, radians, 0..pi."""
        return abs(_wrap(self.angle - math.atan2(self.y, self.x)))

    def com_grid(self) -> tuple[float, float]:
        """Centre of mass in grid coordinates (changes as fuel drains and stages drop)."""
        return (self._com_gx, self._com_gy)

    def grid_to_local(self, gx: float, gy: float) -> tuple[float, float]:
        """A grid point's position relative to `body` (the convention in docs/ARCHITECTURE.md)."""
        cell = config.CELL_M
        right = (gx - self._com_gx) * cell
        fwd = (gy - self._com_gy) * cell
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        return (self.x + fwd * ca + right * sa, self.y + fwd * sa - right * ca)

    def felt_acceleration(self) -> tuple[float, float]:
        """Proper acceleration in the vessel frame: (toward the nose, toward the left), m/s^2.

        Gravity is not felt: about +g forward when standing on the pad, large
        under thrust, about zero in free fall. Lightly smoothed.
        """
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        return (self._felt_x * ca + self._felt_y * sa, -self._felt_x * sa + self._felt_y * ca)

    def plumes(self) -> list[Plume]:
        """One entry per engine that is firing right now."""
        out: list[Plume] = []
        if self.destroyed:
            return out
        for e in self._engines:
            if e.power <= 0.0:
                continue
            x, y = self.grid_to_local(e.nozzle_gx, e.nozzle_gy)
            out.append(Plume(x, y, self.angle + math.pi, e.power, e.width_m * NOZZLE_WIDTH_FRACTION))
        for gx, gy, rel, power, size in self.extra_plumes:      # escape motor, leaking joints
            x, y = self.grid_to_local(gx, gy)
            out.append(Plume(x, y, self.angle + rel, power, size))
        return out

    def world_position(self, t: float) -> tuple[float, float]:
        bx, by = self.body.position_at(t)
        return (bx + self.x, by + self.y)

    def world_velocity(self, t: float) -> tuple[float, float]:
        bx, by = self.body.velocity_at(t)
        return (bx + self.vx, by + self.vy)

    # ------------------------------------------------------------- extras
    @property
    def fuel_fraction(self) -> float:
        """Tank propellant left, 0..1."""
        return self.fuel / self.fuel_capacity if self.fuel_capacity > 0.0 else 0.0

    @property
    def max_thrust(self) -> float:
        """Thrust in N of every engine that can fire right now, at full throttle."""
        return self._max_thrust

    @property
    def stages_left(self) -> int:
        """Decouplers that have not fired yet."""
        return sum(1 for p in self.design.parts if p.pdef.is_decoupler)

    def has_legs(self) -> bool:
        return any(p.pdef.is_leg for p in self.design.parts)

    def set_cargo(self, kg: float) -> None:
        """Carry `kg` of extra mass in the pod (crew boarding, a sample), or in the top part without one.

        The parts stay where they are on screen; mass, centre of mass and inertia follow.
        """
        self.cargo_mass = max(0.0, float(kg))
        self.rebuild_keep_position()

    def set_fuel_fraction(self, fraction: float) -> None:
        """Fill every tank and booster to the same fraction (for presets and tests)."""
        fraction = max(0.0, min(1.0, fraction))
        for p in self.design.parts:
            if p.pdef.fuel_capacity > 0.0:
                self.part_fuel[p.key] = p.pdef.fuel_capacity * fraction
        self._fuel_out = False
        self.refresh_mass(shift=True)

    def delta_v_left(self) -> float:
        """Vacuum delta-v the engines that can fire right now still have (current stage only)."""
        flow = thrust = 0.0
        for e in self._engines:
            if e.throttleable:
                thrust += e.thrust
                flow += e.thrust / e.exhaust_velocity
        if flow <= 0.0 or self.stage_fuel <= 0.0 or self.mass <= self.stage_fuel:
            return 0.0
        return (thrust / flow) * math.log(self.mass / (self.mass - self.stage_fuel))


def _wrap(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi
