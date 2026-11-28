"""Putting the vessel somewhere: on the pad, in an orbit, standing on a world.

A mixin for `World` (see world.py). These are what the scene's presets and the
tests use to jump straight to a situation. None of them emits events. Each one
repacks the parachutes and forgets planned failures: inject them after placing.
"""
from __future__ import annotations

import math

from . import contact
from . import design as design_mod
from .bodies import Body
from .design import RocketDesign
from .vessel import Vessel


class PlacementMixin:
    """The placement half of `World`."""

    def load_design(self, design: RocketDesign) -> None:
        """Swap in a new rocket and stand it on the pad (time and the bodies keep going)."""
        self.vessel = Vessel(design, self.system.home)
        self.debris.clear()
        self._events.clear()
        self.warp_index = 0
        self._reset_flags()
        self.place_on_pad()

    def _prepare(self, body: Body, drop_stages: int, fuel_fraction: float | None) -> Vessel:
        v = self.vessel
        v.body = body
        v.destroyed = False
        v.landed = False
        v.in_contact = False
        v.input_throttle = v.throttle = v.throttle_command = v.thrust_now = 0.0
        v.input_steer = 0.0
        v.hold_angle = None
        v.angular_velocity = 0.0
        for _ in range(max(0, drop_stages)):
            idx = design_mod.lowest_decoupler(v.design.parts)
            if idx is None:
                break
            v.split([idx], attach_removed=True)       # the dropped half is simply discarded
        if fuel_fraction is not None:
            v.set_fuel_fraction(fuel_fraction)
        self.warp_index = 0
        self._accumulator = 0.0
        self._synced = False
        self._reset_flags()
        self._reset_features()           # parachutes repacked, no escape burn, no planned failures
        return v

    def _rest_on(self, body: Body, angle: float) -> None:
        """Stand the vessel on the ground at a world angle, aligned with the slope, and pin it."""
        v = self.vessel
        nx, ny = body.surface_normal(angle)
        v.angle = math.atan2(ny, nx)
        ground = body.surface_radius(angle)
        v.x = ground * math.cos(angle) + nx * v._bottom_offset
        v.y = ground * math.sin(angle) + ny * v._bottom_offset
        for _ in range(3):
            gap = contact.clearance(v)
            v.x -= nx * gap
            v.y -= ny * gap
        v.vx = v.vy = 0.0
        v.angular_velocity = 0.0
        v.hold_angle = v.angle
        v.landed = True
        v.in_contact = True
        v._felt_x = nx * body.surface_gravity
        v._felt_y = ny * body.surface_gravity
        self._in_atmo = body.atmosphere_density0 > 0.0 and v.altitude_asl() < body.atmosphere_height
        self._air_time = 0.0

    def place_on_pad(self) -> None:
        """Stand the vessel on the launch pad of the home world, pinned, engines off."""
        self._prepare(self.system.home, 0, None)
        self._rest_on(self.system.home, self.system.pad_angle)

    def place_in_orbit(self, body_id: str, altitude: float, ccw: bool = True, *, angle: float | None = None,
                       drop_stages: int = 0, fuel_fraction: float | None = None) -> None:
        """Put the vessel in a circular orbit `altitude` metres above a body's base radius, facing prograde.

        `angle` is where on the orbit (default: above the top of the body).
        `drop_stages` discards that many lower stages first; `fuel_fraction`
        sets every remaining tank.
        """
        body = self.system.get(body_id)
        v = self._prepare(body, drop_stages, fuel_fraction)
        th = math.pi / 2.0 if angle is None else angle
        r = body.radius + altitude
        speed = math.sqrt(body.mu / r)
        sgn = 1.0 if ccw else -1.0
        v.x, v.y = r * math.cos(th), r * math.sin(th)
        v.vx, v.vy = -sgn * speed * math.sin(th), sgn * speed * math.cos(th)
        v.angle = math.atan2(v.vy, v.vx)
        v.hold_angle = v.angle
        self._in_atmo = body.atmosphere_density0 > 0.0 and altitude < body.atmosphere_height
        self._synced = True              # the velocity just set is the true one for this position
        self._orbit_sent = True          # being placed in orbit is not an achievement
        self._air_time = 10.0
        self._coasting = True

    def place_landed(self, body_id: str, angle: float, *, drop_stages: int = 0,
                     fuel_fraction: float | None = None) -> None:
        """Stand the vessel on a body's surface at a world angle, pinned (no events are emitted)."""
        body = self.system.get(body_id)
        self._prepare(body, drop_stages, fuel_fraction)
        self._rest_on(body, angle)
