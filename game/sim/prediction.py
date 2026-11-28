"""Trajectory prediction with patched conics.

Inside one sphere of influence the path is a conic, so the line the player sees
is sampled straight from the orbit's elements: no stepping, no drift. A patch
ends when the path closes on itself, hits the ground, leaves the sphere of
influence, or enters a moon's. The next patch then starts in the new frame.

The encounter search is cheap because the conic is sampled uniformly in
eccentric (or hyperbolic) anomaly: Kepler's equation gives the time of every
sample directly, so the moon's position at each sample is one cosine away.

The conic ignores air. Inside an atmosphere it is the "vacuum prediction".
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from game import config

from . import orbit as orb_mod
from .bodies import Body, SolarSystem
from .orbit import TWO_PI, Orbit

State = tuple[float, float, float, float]

_BISECT_STEPS = 18


@dataclass
class TrajectoryPatch:
    """One conic arc inside one body's sphere of influence."""

    body_id: str
    points: list[tuple[float, float]]            # relative to that body's centre
    periapsis: tuple[float, float] | None        # position, relative to the body; None if not on this arc
    apoapsis: tuple[float, float] | None
    pe_alt: float                                # above the base radius (can be negative)
    ap_alt: float                                # math.inf when escaping
    end: str                                     # "closed" | "impact" | "escape" | "encounter"
    # --- extras ---
    start_time: float = 0.0                      # sim time at the first point
    end_time: float = math.inf                   # sim time at the last point (start + period for "closed")
    period: float = math.inf                     # seconds; math.inf for an open path
    eccentricity: float = 0.0
    time_to_pe: float | None = None              # seconds from start_time; None if the arc never gets there
    time_to_ap: float | None = None
    next_body_id: str | None = None              # where the next patch is (the moon met, or the parent)
    end_point: tuple[float, float] | None = None # last point of the arc (impact site, exit point, encounter)


# ------------------------------------------------------------------ helpers
def _child_distance(o: Orbit, u: float, epoch: float, child: Body) -> float:
    x, y, _, _ = orb_mod.state_at_anomaly(o, u)
    cx, cy = child.local_position_at(epoch + orb_mod.time_at_anomaly(o, u))
    return math.hypot(x - cx, y - cy)


def _search_encounter(o: Orbit, epoch: float, body: Body, u: np.ndarray, x: np.ndarray, y: np.ndarray,
                      t: np.ndarray, exclude: Body | None) -> tuple[float, Body] | None:
    """First sample-resolved entry into a child's sphere of influence: (anomaly, child) or None."""
    best: tuple[float, Body] | None = None
    rp, ra = o.rp, o.ra
    for child in body.children:
        if child is exclude:
            continue
        soi = child.soi_radius
        if rp > child.orbit_radius + soi or ra < child.orbit_radius - soi:
            continue
        th = child.orbit_phase + child.mean_motion * (epoch + t)
        dx = x - child.orbit_radius * np.cos(th)
        dy = y - child.orbit_radius * np.sin(th)
        inside = dx * dx + dy * dy < soi * soi
        if not inside.any():
            continue
        i = int(np.argmax(inside))
        if i == 0:
            u_hit = float(u[0])
        else:
            lo, hi = float(u[i - 1]), float(u[i])       # outside at lo, inside at hi
            for _ in range(_BISECT_STEPS):
                mid = 0.5 * (lo + hi)
                if _child_distance(o, mid, epoch, child) < soi:
                    hi = mid
                else:
                    lo = mid
            u_hit = hi
        if best is None or u_hit < best[0]:
            best = (u_hit, child)
    return best


def _span_end(o: Orbit, u0: float, limit_radius: float) -> tuple[float, str]:
    """Where a patch would end if nothing got in the way: (anomaly, "closed" | "escape")."""
    if o.closed and o.ra <= limit_radius:
        return (u0 + TWO_PI, "closed")
    ux = orb_mod.anomaly_at_radius(o, limit_radius)
    if ux is None or ux <= u0:
        # already outside the limit, or a degenerate conic: draw a short stub
        return (u0 + (0.5 if o.closed else 0.25), "escape")
    return (ux, "escape")


def find_encounter(o: Orbit, epoch: float, body: Body, horizon: float,
                   exclude: Body | None = None, samples: int | None = None) -> tuple[float, Body] | None:
    """Seconds until the orbit enters one of `body`'s children's spheres of influence, within `horizon`.

    Returns (seconds from epoch, child) or None. Used by rails warp to stop in time.
    """
    if not body.children or horizon <= 0.0:
        return None
    samples = samples or config.SIM_PREDICT_SEARCH_SAMPLES
    u0 = orb_mod.anomaly_at(o, 0.0)
    if o.closed and horizon >= o.period:
        u1 = u0 + TWO_PI
    else:
        u1 = orb_mod.anomaly_at(o, horizon)
    if u1 <= u0:
        return None
    u = np.linspace(u0, u1, samples)
    x, y, t, _ = orb_mod.sample_anomalies(o, u0, u1, samples)
    hit = _search_encounter(o, epoch, body, u, x, y, t, exclude)
    if hit is None:
        return None
    return (max(0.0, orb_mod.time_at_anomaly(o, hit[0])), hit[1])


# ------------------------------------------------------------------ predict
def predict(system: SolarSystem, body: Body, state: State, time: float,
            max_patches: int = 3, samples: int = 128) -> list[TrajectoryPatch]:
    """Predicted path as a list of patches. Never raises; returns what it has if the maths degenerates."""
    patches: list[TrajectoryPatch] = []
    exclude: Body | None = None
    samples = max(8, int(samples))
    try:
        for _ in range(max(1, max_patches)):
            patch, nxt = _one_patch(system, body, state, time, exclude, samples)
            patches.append(patch)
            if nxt is None:
                break
            exclude, body, state, time = nxt
    except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError, IndexError):
        pass
    return patches


def _one_patch(system: SolarSystem, body: Body, state: State, time: float, exclude: Body | None, samples: int
               ) -> tuple[TrajectoryPatch, tuple[Body | None, Body, State, float] | None]:
    o = orb_mod.elements(body.mu, *state)
    u0 = orb_mod.anomaly_at(o, 0.0)
    has_soi = math.isfinite(body.soi_radius)
    limit = body.soi_radius * config.SIM_SOI_EXIT_FACTOR if has_soi else system.extent
    u1, end = _span_end(o, u0, limit)
    next_body: Body | None = body.parent if end == "escape" and has_soi else None

    k = config.SIM_PREDICT_SEARCH_SAMPLES
    u = np.linspace(u0, u1, k)
    x, y, t, r = orb_mod.sample_anomalies(o, u0, u1, k)

    # ---- ground ----------------------------------------------------------------
    base = body.radius
    if o.rp < base + body.terrain_max:
        ground = base + body.terrain_heights(np.arctan2(y, x))
        below = r < ground
        below[0] = False
        if below.any():
            i = int(np.argmax(below))
            lo, hi = float(u[i - 1]), float(u[i])
            for _ in range(_BISECT_STEPS):
                mid = 0.5 * (lo + hi)
                sx, sy, _, _ = orb_mod.state_at_anomaly(o, mid)
                if math.hypot(sx, sy) < body.surface_radius(math.atan2(sy, sx)):
                    hi = mid
                else:
                    lo = mid
            u1, end, next_body = hi, "impact", None
            keep = u <= u1
            u, x, y, t = u[keep], x[keep], y[keep], t[keep]

    # ---- moons -----------------------------------------------------------------
    if body.children and len(u) > 1:
        hit = _search_encounter(o, time, body, u, x, y, t, exclude)
        if hit is not None and hit[0] < u1:
            u1, end, next_body = hit[0], "encounter", hit[1]

    # ---- the drawn arc ---------------------------------------------------------
    px, py, _, _ = orb_mod.sample_anomalies(o, u0, u1, samples)
    points = list(zip(px.tolist(), py.tolist()))
    t_end = orb_mod.time_at_anomaly(o, u1)

    rp = o.rp
    closed_loop = end == "closed"
    periapsis = apoapsis = None
    time_to_pe = time_to_ap = None
    if o.closed:
        k_pe = math.ceil(u0 / TWO_PI - 1e-12) * TWO_PI                 # next periapsis anomaly at or after u0
        k_ap = math.ceil((u0 - math.pi) / TWO_PI - 1e-12) * TWO_PI + math.pi
        if k_pe <= u1 + 1e-9:
            periapsis = (rp * math.cos(o.w), rp * math.sin(o.w))
            time_to_pe = max(0.0, orb_mod.time_at_anomaly(o, k_pe))
        if k_ap <= u1 + 1e-9:
            ra = o.ra
            apoapsis = (-ra * math.cos(o.w), -ra * math.sin(o.w))
            time_to_ap = max(0.0, orb_mod.time_at_anomaly(o, k_ap))
        ap_alt = o.ra - base if o.ra <= limit else math.inf
    else:
        if u0 <= 0.0 <= u1:
            periapsis = (rp * math.cos(o.w), rp * math.sin(o.w))
            time_to_pe = max(0.0, orb_mod.time_at_anomaly(o, 0.0))
        ap_alt = math.inf

    patch = TrajectoryPatch(
        body_id=body.id, points=points, periapsis=periapsis, apoapsis=apoapsis,
        pe_alt=rp - base, ap_alt=ap_alt, end=end,
        start_time=time, end_time=time + (o.period if closed_loop else t_end),
        period=o.period if o.closed else math.inf, eccentricity=o.e,
        time_to_pe=time_to_pe, time_to_ap=time_to_ap,
        next_body_id=next_body.id if next_body is not None else None,
        end_point=points[-1] if points else None,
    )

    if next_body is None or end not in ("escape", "encounter"):
        return patch, None
    sx, sy, svx, svy = orb_mod.state_at_anomaly(o, u1)
    t_abs = time + t_end
    if end == "escape":
        bx, by = body.local_position_at(t_abs)
        bvx, bvy = body.local_velocity_at(t_abs)
        return patch, (body, next_body, (sx + bx, sy + by, svx + bvx, svy + bvy), t_abs)
    cx, cy = next_body.local_position_at(t_abs)
    cvx, cvy = next_body.local_velocity_at(t_abs)
    return patch, (None, next_body, (sx - cx, sy - cy, svx - cvx, svy - cvy), t_abs)
