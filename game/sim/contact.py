"""Ground contact: part corners against the terrain heightmap, resolved with impulses.

The rocket's outline corners are tested against `Body.terrain` (the same array
the renderer draws, so what you see is what you hit). Corners that are under
the ground get a normal impulse and a friction impulse; a few passes over all
of them (sequential impulses) is enough for a rocket to stand, slide, tip over
and lie on its side.

Damage is decided before the impulses: a part whose corner arrives faster than
its `impact_tolerance` breaks. A breaking part soaks up a little speed (a
crumple zone), which is why a hard landing can cost you an engine and still
leave the pod standing on the tank.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from game import config

from .vessel import Vessel


STABLE_MARGIN_M = 0.0      # the centre of mass must be over the support (strictly between the outermost touching corners)


@dataclass
class ContactResult:
    """What happened at the ground during one step."""

    normal_speed: float = 0.0        # fastest approach along the ground normal before the bounce, m/s (>= 0)
    side_speed: float = 0.0          # sideways speed of that same corner, m/s (>= 0)
    broken: list[int] = field(default_factory=list)   # indices into design.parts that broke
    fatal: bool = False              # the impact was hard enough to destroy everything
    impulse_x: float = 0.0           # total impulse applied to the vessel, N s
    impulse_y: float = 0.0
    normal_x: float = 0.0            # ground normal at the deepest corner
    normal_y: float = 1.0
    point_x: float = 0.0             # where the deepest corner is, relative to the body (for dust and sparks)
    point_y: float = 0.0
    on_legs: bool = False            # every touching corner belongs to a landing leg
    points: int = 0                  # corners touching
    support_left: float = 0.0        # touching corners span this far either side of the centre of mass,
    support_right: float = 0.0       # measured along the horizon in metres (left <= 0 <= right means it can stand)

    @property
    def stable(self) -> bool:
        """True when the centre of mass is above the patch of ground the vessel rests on."""
        return self.support_left < -STABLE_MARGIN_M and self.support_right > STABLE_MARGIN_M


def resolve(v: Vessel) -> ContactResult | None:
    """Collide the vessel with the terrain. Edits its velocity (and nudges its position out of the ground).

    Returns None when nothing touches.
    """
    body = v.body
    cell = config.CELL_M
    ca, sa = math.cos(v.angle), math.sin(v.angle)
    x, y = v.x, v.y
    vx, vy, w = v.vx, v.vy, v.angular_velocity
    cgx, cgy = v._com_gx, v._com_gy
    base = body.radius
    rmax = base + body.terrain_max
    rmax2 = rmax * rmax
    sample = body.terrain_sample

    contacts: list[list[float]] = []
    for pgx, pgy, owner in v._contact_points:
        rr = (pgx - cgx) * cell
        ff = (pgy - cgy) * cell
        rx = ff * ca + rr * sa
        ry = ff * sa - rr * ca
        px = x + rx
        py = y + ry
        d2 = px * px + py * py
        if d2 >= rmax2:
            continue
        d = math.sqrt(d2)
        h, dh = sample(math.atan2(py, px))
        pen = base + h - d
        if pen <= 0.0:
            continue
        c = px / d
        s = py / d
        k = dh / (base + h)
        nx = c + k * s
        ny = s - k * c
        inv = 1.0 / math.hypot(nx, ny)
        # rx, ry, nx, ny, penetration, owner, normal impulse, friction impulse
        contacts.append([rx, ry, nx * inv, ny * inv, pen, owner, 0.0, 0.0])
    if not contacts:
        return None

    res = ContactResult(points=len(contacts))
    tolerance = v._tolerance
    side_weight = config.SIM_IMPACT_SIDE_WEIGHT
    placed = v.design.parts

    # ---- damage ------------------------------------------------------------
    broken: set[int] = set()
    worst_broken = 0.0
    on_legs = True
    deepest = contacts[0]
    for c in contacts:
        rx, ry, nx, ny = c[0], c[1], c[2], c[3]
        owner = int(c[5])
        if c[4] > deepest[4]:
            deepest = c
        if not placed[owner].pdef.is_leg:
            on_legs = False
        vcx = vx - w * ry
        vcy = vy + w * rx
        vn = vcx * nx + vcy * ny
        if vn >= 0.0:
            continue
        vt = abs(-vcx * ny + vcy * nx)
        if -vn > res.normal_speed:
            res.normal_speed = -vn
            res.side_speed = vt
        impact = math.hypot(vn, side_weight * vt)
        if impact > config.CRASH_SPEED:
            res.fatal = True
        elif impact > tolerance[owner]:
            broken.add(owner)
            if -vn > worst_broken:
                worst_broken = -vn
    res.normal_x, res.normal_y = deepest[2], deepest[3]
    res.point_x, res.point_y = x + deepest[0], y + deepest[1]
    res.on_legs = on_legs
    if res.fatal:
        return res

    inv_m = 1.0 / v.mass
    inv_i = 1.0 / v.inertia
    start_vx, start_vy = vx, vy
    if broken:
        res.broken = sorted(broken)
        absorb = config.SIM_CRUMPLE_ABSORB * max(tolerance[i] for i in broken)
        dv = min(worst_broken, absorb)
        vx += deepest[2] * dv
        vy += deepest[3] * dv
        contacts = [c for c in contacts if int(c[5]) not in broken]

    # ---- sequential impulses ------------------------------------------------
    friction = config.SIM_CONTACT_FRICTION
    for _ in range(config.SIM_CONTACT_ITERATIONS):
        for c in contacts:
            rx, ry, nx, ny = c[0], c[1], c[2], c[3]
            vn = (vx - w * ry) * nx + (vy + w * rx) * ny
            rn = rx * ny - ry * nx
            j = -vn / (inv_m + rn * rn * inv_i)
            acc = c[6]
            new = acc + j
            if new < 0.0:
                new = 0.0
            j = new - acc
            c[6] = new
            if j != 0.0:
                vx += j * nx * inv_m
                vy += j * ny * inv_m
                w += j * rn * inv_i
            tx, ty = -ny, nx
            vt = (vx - w * ry) * tx + (vy + w * rx) * ty
            rt = rx * ty - ry * tx
            jt = -vt / (inv_m + rt * rt * inv_i)
            lim = friction * c[6]
            acc = c[7]
            new = acc + jt
            if new > lim:
                new = lim
            elif new < -lim:
                new = -lim
            jt = new - acc
            c[7] = new
            if jt != 0.0:
                vx += jt * tx * inv_m
                vy += jt * ty * inv_m
                w += jt * rt * inv_i

    # ---- push out of the ground (position only, adds no energy) --------------
    if contacts:
        r = math.hypot(x, y)
        hx, hy = -y / r, x / r                  # the horizon direction at the centre of mass
        span = [c[0] * hx + c[1] * hy for c in contacts]
        res.support_left = min(span)
        res.support_right = max(span)
        deepest = max(contacts, key=lambda c: c[4])
        over = deepest[4] - config.SIM_CONTACT_SLOP
        if over > 0.0:
            push = over * config.SIM_CONTACT_CORRECTION
            v.x += deepest[2] * push
            v.y += deepest[3] * push

        # rocking from corner to corner dies away instead of going on for ever
        w -= w * min(1.0, config.SIM_CONTACT_SPIN_DAMPING * config.PHYSICS_DT)

    res.impulse_x = (vx - start_vx) * v.mass
    res.impulse_y = (vy - start_vy) * v.mass
    v.vx, v.vy, v.angular_velocity = vx, vy, w
    return res


def clearance(v: Vessel) -> float:
    """Smallest height of any corner above the terrain (negative when sunk in)."""
    body = v.body
    cell = config.CELL_M
    ca, sa = math.cos(v.angle), math.sin(v.angle)
    best = math.inf
    for pgx, pgy, _ in v._contact_points:
        rr = (pgx - v._com_gx) * cell
        ff = (pgy - v._com_gy) * cell
        px = v.x + ff * ca + rr * sa
        py = v.y + ff * sa - rr * ca
        gap = math.hypot(px, py) - body.surface_radius(math.atan2(py, px))
        if gap < best:
            best = gap
    return best
