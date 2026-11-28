"""Scripted flights between planets: from a low orbit of one world to another round the same star.

The moon autopilot (`autopilot.TransferAutopilot`) waits for a phase angle and
burns until the prediction shows the moon. Between planets that is not enough:
the rocket must leave its world's sphere of influence going the right way, at
the right time and at the right speed, and a small sphere a long way off is
easy to miss. So the burn is planned first, on paper, with the same
patched-conic prediction the map draws (`prediction.predict` is pure), and
then flown:

    hohmann_lead(origin, target)          how far the target must lead the origin when a half-ellipse leaves
    plan_departure(world, target_id)      the burn: when (sim time) and how much (prograde, m/s)
    PlanetTransferAutopilot(world, plan)  flies it: burn prograde, cut when the prediction meets the target
    fly_interplanetary(world, target_id)  the whole leg: plan, wait (warping), burn, coast into the
                                          target's sphere of influence (warping). True when it is there

The planner works in four steps:

  1. the window: a first guess, when the target leads the vessel's world by
     the angle a half-ellipse between their orbits needs (the climb out of the
     world's sphere of influence, thousands of seconds, is left to step 3);
  2. the burn point: over one lap of the low orbit, the point where the least
     prograde speed lifts the far side of the star-centred arc out to the
     target's orbit;
  3. the timing: how far ahead of or behind the target that arc arrives; move
     the departure so that the miss closes, and repeat;
  4. the speed: from there, try arcs reaching a little short of the target's
     orbit to a little past it until the prediction meets the target's sphere.

A rocket that only just escapes its world (the case at this toy scale: Earth's
sphere of influence is 52 km, and the speed to Mars is a few metres per second
on top of escape) leaves on a long ellipse, so the best burn point is on the
side facing the star, not the far side as for a fast escape. The search finds
that by itself.

Used by tests/test_sim_interplanetary.py and tools/sim_report.py --fly, which
measure the "Land on Mars" goal (game/content/tuning.py, GOAL_TIMES).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import orbit as orb_mod
from . import prediction
from .autopilot import _Autopilot
from .bodies import TWO_PI, Body
from .world import World

State = tuple[float, float, float, float]

BURN_POINTS = 36              # candidate burn points round one lap of the low orbit
DV_BISECT_STEPS = 22          # bisection steps for the speed that reaches a given distance from the star
TIMING_ROUNDS = 5             # step 3 at most this many times
ARRIVAL_RADII = (-0.6, -0.3, 0.0, 0.3, 0.6, 1.0, 1.5)   # step 4: aim this many target spheres past its orbit
CHECK_INTERVAL = 0.05         # seconds between live predictions while burning
OVERSHOOT_SPHERES = 3.0       # while burning: the far side this many target spheres past the plan's is a miss
ARRIVAL_SLACK = 0.25          # while burning: a meeting this share of the trip later than planned is a later lap


@dataclass(frozen=True)
class DeparturePlan:
    """A planned burn from a low orbit towards another planet."""

    target_id: str
    burn_time: float          # sim time of the middle of the burn
    delta_v: float            # prograde speed to add, m/s (as if all at once)
    arrival_time: float       # predicted sim time of entering the target's sphere of influence
    aim: float                # metres past the target's orbit that the star-centred arc's far side reaches


def hohmann_lead(origin: Body, target: Body) -> float:
    """Radians the target must lead the origin by (counter-clockwise) when a half-ellipse leaves the origin's orbit."""
    star = origin.parent
    if star is None or target.parent is not star:
        raise ValueError("both worlds must circle the same star")
    a = 0.5 * (origin.orbit_radius + target.orbit_radius)
    half = math.pi * math.sqrt(a ** 3 / star.mu)
    return math.pi - target.mean_motion * half


def _angle(p: tuple[float, float]) -> float:
    return math.atan2(p[1], p[0])


def _phase(origin: Body, target: Body, t: float) -> float:
    """How far the target leads the origin round the star at time t, radians in [0, 2 pi)."""
    return (_angle(target.local_position_at(t)) - _angle(origin.local_position_at(t))) % TWO_PI


def _next_phase_time(origin: Body, target: Body, lead: float, after: float) -> float:
    """The first time at or after `after` when the target leads the origin by `lead`."""
    closing = origin.mean_motion - target.mean_motion          # > 0 for an outer target
    if closing == 0.0:
        return after
    wait = ((_phase(origin, target, after) - lead) / closing) % (TWO_PI / abs(closing))
    return after + wait


class _Planner:
    """Hypothetical burns from the vessel's present orbit, judged with the map's prediction."""

    def __init__(self, world: World, target: Body) -> None:
        self.world = world
        self.system = world.system
        self.body = world.vessel.body
        self.target = target
        self.star = self.body.parent
        if self.star is None or target.parent is not self.star:
            raise ValueError(f"{target.id} does not circle the same star as {self.body.id}")
        self.epoch = world.time
        self.orbit = orb_mod.elements(self.body.mu, *world.state())
        self.lap = self.orbit.period if self.orbit.closed else 0.0
        if not self.lap:
            raise ValueError("plan a departure from a closed orbit")
        escape = math.sqrt(2.0 * self.body.mu / max(1.0, self.orbit.a))
        self.dv_cap = 2.0 * escape + 4.0 * orb_mod.hohmann(self.star.mu, self.body.orbit_radius,
                                                           target.orbit_radius)[0] + 10.0

    def state_after(self, t: float, dv: float) -> State:
        x, y, vx, vy = orb_mod.state_at(self.orbit, t - self.epoch)
        s = math.hypot(vx, vy)
        return (x, y, vx + vx / s * dv, vy + vy / s * dv)

    def patches(self, t: float, dv: float) -> list[prediction.TrajectoryPatch]:
        return prediction.predict(self.system, self.body, self.state_after(t, dv), t, max_patches=3, samples=8)

    def leave(self, t: float, dv: float) -> tuple[float, orb_mod.Orbit] | None:
        """Where the burn leaves the world: (sim time at its sphere's edge, the star-centred orbit from there).

        None if the burn does not leave. Worked out the way the prediction patches it, but without the
        moons on the way out (`encounter` checks the whole path with the real prediction)."""
        o = orb_mod.elements(self.body.mu, *self.state_after(t, dv))
        dt = orb_mod.time_to_radius(o, self.body.soi_radius * config.SIM_SOI_EXIT_FACTOR, outbound=True)
        if dt is None:
            return None
        x, y, vx, vy = orb_mod.state_at(o, dt)
        out = t + dt
        bx, by = self.body.local_position_at(out)
        bvx, bvy = self.body.local_velocity_at(out)
        return out, orb_mod.elements(self.star.mu, x + bx, y + by, vx + bvx, vy + bvy)

    def far_side(self, t: float, dv: float) -> float:
        """Distance from the star at the far side of the arc (-inf: still bound to the world; inf: escapes the star)."""
        left = self.leave(t, dv)
        if left is None:
            return -math.inf
        return left[1].ra if left[1].closed else math.inf

    def dv_for(self, t: float, reach: float) -> float | None:
        """The prograde speed at time t whose arc's far side is `reach` from the star (None if out of range)."""
        lo, hi = 0.0, self.dv_cap
        if self.far_side(t, hi) < reach:
            return None
        for _ in range(DV_BISECT_STEPS):
            mid = 0.5 * (lo + hi)
            if self.far_side(t, mid) < reach:
                lo = mid
            else:
                hi = mid
        return hi

    def encounter(self, t: float, dv: float) -> float | None:
        """Sim time of entering the target's sphere for this burn, by the real prediction; None if it misses."""
        patches = prediction.predict(self.system, self.body, self.state_after(t, dv), t, max_patches=3, samples=8)
        for p in patches:
            if p.end == "encounter" and p.next_body_id == self.target.id:
                return p.end_time
        return None

    def miss(self, t: float, dv: float) -> float | None:
        """Radians the rocket is ahead of the target where it first reaches the target's orbit (None: never does)."""
        left = self.leave(t, dv)
        if left is None:
            return None
        out, arc = left
        dt = orb_mod.time_to_radius(arc, self.target.orbit_radius, outbound=True)
        if dt is None:
            return None
        x, y, _, _ = orb_mod.state_at(arc, dt)
        return orb_mod.wrap_angle(math.atan2(y, x) - _angle(self.target.local_position_at(out + dt)))

    def best_point(self, start: float, reach: float) -> tuple[float, float] | None:
        """Step 2: over one lap from `start`, (burn time, speed) needing the least speed to send the far side to `reach`."""
        best: tuple[float, float] | None = None
        for i in range(BURN_POINTS):
            t = start + self.lap * i / BURN_POINTS
            dv = self.dv_for(t, reach)
            if dv is not None and (best is None or dv < best[1]):
                best = (t, dv)
        return best


def plan_departure(world: World, target_id: str, after: float | None = None,
                   reach: float | None = None) -> DeparturePlan | None:
    """Plan a burn from the vessel's present low orbit that meets `target_id`, at or after `after` (default: now).

    `reach` is how far from the star the arc's far side should be: the target's
    own orbit (the default) is the slow, cheap half-ellipse; further out is a
    faster arc that crosses the target's orbit on the way. Returns None if no
    burn within the search meets it (the vessel must be in a closed orbit round
    a world that circles the same star as the target)."""
    target = world.system.get(target_id)
    reach = target.orbit_radius if reach is None else max(reach, target.orbit_radius)
    plan = _Planner(world, target)
    origin = plan.body
    closing = origin.mean_motion - target.mean_motion          # how fast the phase between them changes
    synodic = TWO_PI / abs(closing) if closing else math.inf
    earliest = world.time if after is None else max(world.time, after)
    start = _next_phase_time(origin, target, hohmann_lead(origin, target), earliest)
    point = None
    for _ in range(TIMING_ROUNDS):
        point = plan.best_point(start, reach)
        if point is None:
            return None
        t, dv = point
        miss = plan.miss(t, dv)
        if miss is None:
            return None
        shift = -miss / closing if closing else 0.0             # leaving later moves the miss by `closing` per second
        if abs(shift) < 0.5 * plan.lap:
            break
        start = t + shift - 0.5 * plan.lap
        while start < earliest:                    # that window is behind us: the next one
            start += synodic
    if point is None:
        return None
    t0, _ = point
    # step 4: the burn point and its neighbours a lap either side, aiming short of the orbit to past it
    for t in (t0, t0 + plan.lap, t0 - plan.lap, t0 + 2.0 * plan.lap):
        if t < earliest:
            continue
        for k in ARRIVAL_RADII:
            far = reach + k * target.soi_radius
            dv = plan.dv_for(t, far)
            if dv is None:
                continue
            arrive = plan.encounter(t, dv)
            if arrive is not None:
                return DeparturePlan(target.id, t, dv, arrive, far - target.orbit_radius)
    return None


class PlanetTransferAutopilot(_Autopilot):
    """Fly a `DeparturePlan`: from just before its burn time, burn prograde until the prediction meets the target.

    The caller brings the vessel to just before `burn_start` (fly_interplanetary
    warps there). `done` means the burn is over; `encounter` says whether the
    prediction shows the target at the end of it.
    """

    def __init__(self, world: World, plan: DeparturePlan) -> None:
        super().__init__(world)
        self.plan = plan
        self.target = world.system.get(plan.target_id)
        self.encounter = False
        self.applied = 0.0
        self._check = 0.0
        v = world.vessel
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        self.burn_start = plan.burn_time - 0.5 * (plan.delta_v / accel if accel > 0.0 else 0.0)
        self.phase = "wait"

    def update(self, dt: float) -> None:
        if self.done:
            return
        w = self.world
        v = w.vessel
        if v.destroyed:
            self._finish("failed")
            return
        v.sas_mode = "prograde"
        if self.phase == "wait":
            v.input_throttle = 0.0
            if w.time >= self.burn_start:
                self.phase = "burn"
            return
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        # count what the engines really gave in the last step (the throttle takes a moment to open), not
        # what was asked of them, or the burn eases off early and finishes in a long trickle
        self.applied += (v.thrust_now / v.mass if v.mass > 0.0 else 0.0) * dt
        left = self.plan.delta_v - self.applied
        # full power, easing off over the last half second of the planned speed; then a trickle
        # until the prediction agrees (a burn spread over seconds is not quite the planned kick)
        throttle = 1.0 if accel <= 0.0 else max(0.02, min(1.0, left / (0.5 * accel)))
        v.input_throttle = throttle
        self._maybe_stage(dt, True)
        self._check -= dt
        if self._check > 0.0 and left > 0.5 * accel:
            return                                 # far from the planned speed: look now and then; near it, every step
        self._check = CHECK_INTERVAL
        patches = w.predict(3, 16)
        late = self.plan.arrival_time + ARRIVAL_SLACK * max(0.0, self.plan.arrival_time - self.plan.burn_time)
        meets = any(p.end == "encounter" and p.next_body_id == self.target.id and p.end_time <= late
                    for p in patches)
        star = self.target.parent
        arc = next((p for p in patches if star is not None and p.body_id == star.id), None)
        far = arc.ap_alt + star.radius if arc is not None and star is not None else -math.inf
        if meets:
            v.input_throttle = 0.0
            self.encounter = True
            self._finish()
        elif far > self.target.orbit_radius + self.plan.aim + OVERSHOOT_SPHERES * self.target.soi_radius:
            v.input_throttle = 0.0
            self._finish("failed")
        elif self._out_of_options():
            self._finish("failed")


def _warp_until(world: World, until: float) -> None:
    """Advance time to just before `until`: rails warp while it is far off, then real physics steps."""
    levels = config.WARP_LEVELS
    frame = 1.0 / config.TARGET_FPS
    while world.time < until and not world.vessel.destroyed:
        left = until - world.time
        index = 0
        for i in range(len(levels) - 1, 0, -1):
            if levels[i] > config.PHYSICS_WARP_MAX and levels[i] * frame * 4.0 < left:
                index = i
                break
        if index == 0:
            world.set_warp(0)
            world.simulate(config.PHYSICS_DT)       # one whole step (a shorter one would be no step at all)
            continue
        if world.warp_index != index:
            ok, _ = world.set_warp(index)
            if not ok:
                world.set_warp(0)
                world.simulate(config.PHYSICS_DT)
                continue
        world.step(frame)
    world.set_warp(0)


def fly_interplanetary(world: World, target_id: str, reach: float | None = None, coast_limit: float = 2.0e5) -> bool:
    """From a low orbit: plan the departure, wait for it, burn, and coast (warping) into the target's sphere.

    `reach` as for plan_departure. True when the vessel is inside the target's sphere of influence."""
    plan = plan_departure(world, target_id, reach=reach)
    if plan is None:
        return False
    pilot = PlanetTransferAutopilot(world, plan)
    _warp_until(world, pilot.burn_start - 2.0)
    dt = config.PHYSICS_DT
    end = world.time + 120.0
    while not pilot.done and world.time < end:
        pilot.update(dt)
        world.simulate(dt)
    if not pilot.done or pilot.failed or not pilot.encounter:
        return False
    target = world.system.get(target_id)
    top = len(config.WARP_LEVELS) - 1
    stop = world.time + coast_limit
    while world.vessel.body is not target and world.time < stop and not world.vessel.destroyed:
        if not world.on_rails:
            world.set_warp(top)            # refused for a moment as the engine winds down or at a sphere's edge
        world.step(1.0 / config.TARGET_FPS)
    world.set_warp(0)
    return world.vessel.body is target
