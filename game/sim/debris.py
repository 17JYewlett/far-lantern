"""Debris: dropped stages, spent boosters and pieces that broke off.

A piece has the same position and angle fields as a Vessel (relative to its
`body`) plus the `design` to draw. It is deliberately simple: a point mass
with one drag area that tumbles at a steady rate. It does not collide with the
vessel or with other pieces.
"""
from __future__ import annotations

import math
from typing import Callable

from game import config

from . import orbit as orb_mod
from . import partgraph
from .bodies import Body
from .design import RocketDesign
from .vessel import Chunk


class Debris:
    """A dropped stage, a spent booster or a piece that broke off.

    Has the same position and angle fields as a Vessel (relative to `body`),
    plus the `design` to draw. It falls under gravity and simple drag, tumbles,
    and either comes to rest or is removed when it hits the ground.
    """

    def __init__(self, ident: int, body: Body, chunk: Chunk, angle: float, angular_velocity: float) -> None:
        self.id = ident
        self.body = body
        self.design = RocketDesign("debris", chunk.parts)
        self.x, self.y = chunk.x, chunk.y
        self.vx, self.vy = chunk.vx, chunk.vy
        self.angle = angle
        self.angular_velocity = angular_velocity
        self.mass = max(chunk.mass, 1.0)
        self.age = 0.0
        self.resting = False
        _, cgx, cgy, _ = partgraph.mass_properties(chunk.parts, chunk.fuel)
        self._com = (cgx, cgy)
        x0, y0, x1, y1 = self.design.bounds()
        self.width_m = (x1 - x0) * config.CELL_M
        self.height_m = (y1 - y0) * config.CELL_M
        self.size = 0.5 * max(self.width_m, self.height_m)
        self.drag_area = 0.5 * sum(row[4] for row in partgraph.aero_table(chunk.parts)) + 0.2

    def com_grid(self) -> tuple[float, float]:
        return self._com

    def altitude(self) -> float:
        return math.hypot(self.x, self.y) - self.body.surface_radius(math.atan2(self.y, self.x))

    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)

    def world_position(self, t: float) -> tuple[float, float]:
        bx, by = self.body.position_at(t)
        return (bx + self.x, by + self.y)

    def world_velocity(self, t: float) -> tuple[float, float]:
        bx, by = self.body.velocity_at(t)
        return (bx + self.vx, by + self.vy)


def step_all(pieces: list[Debris], dt: float, emit: Callable[..., None]) -> None:
    """One fixed step for every piece: gravity, simple drag, tumble, and the ground."""
    if not pieces:
        return
    gone: list[Debris] = []
    for d in pieces:
        d.age += dt
        if d.resting:
            continue
        body = d.body
        x, y = d.x, d.y
        r2 = x * x + y * y
        r = math.sqrt(r2)
        k = -body.mu / (r2 * r)
        ax, ay = k * x, k * y
        alt = r - body.radius
        if alt < body.atmosphere_height:
            rho = body.air_density(alt)
            if rho > 0.0:
                q = 0.5 * rho * math.hypot(d.vx, d.vy) * d.drag_area / d.mass
                ax -= q * d.vx
                ay -= q * d.vy
                d.angular_velocity -= d.angular_velocity * min(1.0, 0.6 * rho * dt)
        d.vx += ax * dt
        d.vy += ay * dt
        d.x += d.vx * dt
        d.y += d.vy * dt
        d.angle += d.angular_velocity * dt
        if r - d.size < body.radius + body.terrain_max + 0.5:
            rr = math.hypot(d.x, d.y)
            th = math.atan2(d.y, d.x)
            ground = body.surface_radius(th)
            half = 0.5 * min(d.width_m, d.height_m)
            if rr - half < ground:
                speed = math.hypot(d.vx, d.vy)
                stays = speed <= config.SIM_DEBRIS_REST_SPEED and body.landable
                emit("debris_impact", body=body.id, x=d.x, y=d.y, speed=speed, mass=d.mass,
                           parts=len(d.design.parts), id=d.id, resting=stays)
                if not stays:
                    gone.append(d)
                else:
                    d.resting = True
                    d.vx = d.vy = d.angular_velocity = 0.0
                    d.x = (ground + half) * math.cos(th)
                    d.y = (ground + half) * math.sin(th)
                    if d.height_m >= d.width_m:       # long pieces end up lying down
                        lie = th if abs(orb_mod.wrap_angle(d.angle - th)) < math.pi / 2 else th + math.pi
                        d.angle = lie + math.pi / 2.0
                    else:
                        d.angle = th
        elif r > body.soi_radius:
            gone.append(d)
    for d in gone:
        pieces.remove(d)


def coast_all(pieces: list[Debris], dt: float) -> None:
    """Move every piece analytically during rails warp. Pieces that would hit something just vanish."""
    gone: list[Debris] = []
    for d in pieces:
        d.age += dt
        if d.resting:
            continue
        body = d.body
        o = orb_mod.elements(body.mu, d.x, d.y, d.vx, d.vy)
        floor = body.radius + max(body.atmosphere_height, body.terrain_max)
        t_hit = orb_mod.time_to_radius(o, floor, outbound=False) if o.rp < floor else None
        t_out = None
        if math.isfinite(body.soi_radius) and (not o.closed or o.ra > body.soi_radius):
            t_out = orb_mod.time_to_radius(o, body.soi_radius, outbound=True)
        if (t_hit is not None and t_hit <= dt) or (t_out is not None and t_out <= dt) \
                or math.hypot(d.x, d.y) < floor:
            gone.append(d)
            continue
        d.x, d.y, d.vx, d.vy = orb_mod.state_at(o, dt)
        d.angle += d.angular_velocity * dt
    for d in gone:
        pieces.remove(d)
