"""Simple autopilots that fly a vessel through its normal inputs.

They only write what a player could: `input_throttle`, `sas_mode`,
`hold_angle` and `World.stage()`. Tests use them to prove that a design can do
its job; screenshot presets use them to produce a flight without a player.

    GravityTurnAutopilot   pad -> low circular orbit
    TransferAutopilot      low orbit -> an encounter with a moon
    LandingAutopilot       anywhere near a body -> standing on it

Call `update(dt)` once per physics step (or per frame; they are not fussy),
and stop when `done` is True. `failed` is set if the vessel is lost or runs dry.

`fly_to_orbit`, `fly_transfer` and `fly_landing` at the bottom run a whole leg
in one call (they step the world themselves).
"""
from __future__ import annotations

import math

from game import config

from . import orbit as orb_mod
from .world import World

_TWO_PI = 2.0 * math.pi

TURN_END_ATMOSPHERE_FRACTION = 0.4    # default gravity turn: fully tipped over at this fraction of the atmosphere
TURN_END_MIN = 25.0                   # ... but never lower than this many metres (airless worlds)


class _Autopilot:
    """Shared plumbing: staging when a stage runs dry, and the done/failed flags."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.phase = "idle"
        self.done = False
        self.failed = False
        self.auto_stage = True
        self._stage_cooldown = 0.0

    def _maybe_stage(self, dt: float, wants_thrust: bool) -> None:
        v = self.world.vessel
        self._stage_cooldown = max(0.0, self._stage_cooldown - dt)
        if not (self.auto_stage and wants_thrust) or self._stage_cooldown > 0.0:
            return
        liquid = any(e.throttleable for e in v._engines)
        dry = v.stage_fuel <= 0.0 or not liquid
        if dry and v.booster_fuel <= 0.0 and v.stages_left > 0:
            self.world.stage()
            self._stage_cooldown = 0.5

    def _out_of_options(self) -> bool:
        v = self.world.vessel
        return v.stage_fuel <= 0.0 and v.booster_fuel <= 0.0 and v.stages_left == 0

    def _finish(self, phase: str = "done") -> None:
        v = self.world.vessel
        v.input_throttle = 0.0
        self.phase = phase
        self.done = True
        self.failed = phase == "failed"


class GravityTurnAutopilot(_Autopilot):
    """Fly from the pad to a circular orbit at `target_altitude` (metres above the base radius).

    1. ascent       full throttle, tipping over as the air thins, until the
                    apoapsis reaches the target
    2. coast        engine off, nose along the velocity, up to apoapsis
    3. circularise  burn along the horizon (with a little up or down to hold
                    altitude) until the periapsis is up as well
    """

    def __init__(self, world: World, target_altitude: float, ccw: bool = True, *,
                 turn_start: float = 6.0, turn_end: float | None = None, turn_shape: float = 0.6,
                 max_pitch_deg: float = 86.0, min_climb: float = 4.0, tolerance: float = 12.0) -> None:
        """`turn_end` is the height above the ground where the nose reaches `max_pitch_deg` from vertical.

        The default (40 % of the atmosphere) is a low, efficient ascent that
        sweeps a long way round the world before it coasts up to apoapsis: on
        the home world about 38 s to orbit. A bigger `turn_end` climbs steeper
        and gets there sooner (about 18 s at 105 m) for much the same fuel.
        """
        super().__init__(world)
        body = world.vessel.body
        self.target = float(target_altitude)
        self.sign = 1.0 if ccw else -1.0
        self.turn_start = turn_start
        self.turn_end = turn_end if turn_end is not None else max(TURN_END_ATMOSPHERE_FRACTION * body.atmosphere_height,
                                                                  TURN_END_MIN)
        self.turn_shape = turn_shape
        self.max_pitch = math.radians(max_pitch_deg)
        self.min_climb = min_climb        # m/s of climb rate held while still low
        self.tolerance = tolerance        # metres the periapsis may end below the target
        self._guard_height = max(body.atmosphere_height, body.terrain_max + 20.0)
        self.phase = "ascent"
        self.elapsed = 0.0

    def _apoapsis_throttle(self, ap_target: float) -> float:
        """Throttle that eases off as the speed needed for the target apoapsis is reached."""
        v = self.world.vessel
        body = v.body
        r = v.radius()
        ra = body.radius + ap_target
        speed = v.speed()
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        if speed < 1.0 or accel <= 0.0 or r >= ra:
            return 1.0
        cos_gamma = abs(v.tangential_speed()) / speed
        denom = 1.0 - (r * cos_gamma / ra) ** 2
        if denom <= 1e-9:
            return 1.0
        # vis-viva plus angular momentum: the speed here that coasts up to exactly `ra`
        v_need = math.sqrt(2.0 * body.mu * (1.0 / r - 1.0 / ra) / denom)
        return max(0.0, min(1.0, (v_need - speed) / (accel * 0.3)))

    def update(self, dt: float) -> None:
        if self.done:
            return
        w = self.world
        v = w.vessel
        if v.destroyed:
            self._finish("failed")
            return
        self.elapsed += dt
        body = v.body
        o = w.orbit()
        ap_alt = o.ra - body.radius if o.closed else math.inf
        pe_alt = o.rp - body.radius
        alt = v.altitude_asl()
        up = v.up_angle()
        v.sas_mode = "hold"

        if self.phase == "ascent":
            frac = (alt - body.terrain_height(up) - self.turn_start) / max(1.0, self.turn_end - self.turn_start)
            frac = min(1.0, max(0.0, frac))
            pitch = self.max_pitch * frac ** self.turn_shape
            if alt < self._guard_height:
                # keep climbing while there is still air (or hills): never let the turn flatten the path too early
                sink = self.min_climb - v.vertical_speed()
                if sink > 0.0:
                    pitch = max(0.0, pitch - 0.12 * sink)
            v.hold_angle = up + self.sign * pitch
            # full power until the apoapsis is nearly there, then ease off so it is not overshot
            v.input_throttle = self._apoapsis_throttle(self.target + 1.5)
            self._maybe_stage(dt, True)
            if ap_alt >= self.target + 1.0:
                v.input_throttle = 0.0
                self.phase = "coast"
            elif self._out_of_options():
                self._finish("failed")
            return

        r = v.radius()
        tangent = up + self.sign * math.pi / 2.0
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        if accel <= 0.0:
            self._maybe_stage(dt, True)
            accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0

        if self.phase == "coast":
            v.input_throttle = 0.0
            in_air = alt < body.atmosphere_height
            v.hold_angle = math.atan2(v.vy, v.vx) if in_air and v.speed() > 1.0 else tangent
            if ap_alt < self.target - 4.0 and v.vertical_speed() > 0.0:
                self.phase = "ascent"            # drag ate some apoapsis: burn a little more
                return
            v_circ = math.sqrt(body.mu / max(o.ra, r)) if o.closed else math.sqrt(body.mu / r)
            v_ap = math.sqrt(max(0.0, body.mu * (2.0 / max(o.ra, 1.0) - 1.0 / o.a))) if o.closed else v.speed()
            burn_time = max(0.0, v_circ - v_ap) / accel if accel > 0.0 else 0.0
            t_ap = orb_mod.time_to_apoapsis(o) or 0.0
            if v.vertical_speed() <= 0.0 or t_ap <= 0.5 * burn_time + 0.3:
                self.phase = "circularise"
            return

        if self.phase == "circularise":
            vr = v.vertical_speed()
            # tip the nose a little above or below the horizon to hold the altitude while the orbit rounds out
            pitch = max(-0.45, min(0.45, -vr / 12.0 + (self.target - alt) / 150.0))
            v.hold_angle = tangent - self.sign * pitch
            missing = math.sqrt(body.mu / r) - v.horizontal_speed()
            v.input_throttle = 1.0 if accel <= 0.0 else max(0.08, min(1.0, missing / (accel * 0.35)))
            self._maybe_stage(dt, True)
            floor = max(body.atmosphere_height, body.terrain_max) + 8.0
            if o.closed and pe_alt >= max(floor, self.target - self.tolerance) or (missing <= 0.0 and pe_alt > floor):
                v.sas_mode = "prograde"
                self._finish()
            elif self._out_of_options():
                self._finish("failed")


class TransferAutopilot(_Autopilot):
    """From a low, roughly circular orbit, burn at the right moment to meet a moon.

    Waits for the Hohmann phase angle, burns prograde until the predicted path
    enters the target's sphere of influence, then stops. `done` means the
    encounter is set up; the caller warps to it. `encounter` is True if the
    prediction really shows one.
    """

    def __init__(self, world: World, target_id: str) -> None:
        super().__init__(world)
        self.target = world.system.get(target_id)
        self.phase = "wait"
        self.encounter = False
        self._check = 0.0

    def _phase_error(self) -> float:
        """How far (radians) the vessel still has to travel before the burn point."""
        w = self.world
        v = w.vessel
        body = v.body
        o = w.orbit()
        sgn = o.sgn
        r1 = v.radius()
        r2 = self.target.orbit_radius
        a_t = 0.5 * (r1 + r2)
        t_h = math.pi * math.sqrt(a_t ** 3 / body.mu)
        lead = math.pi - sgn * self.target.mean_motion * t_h             # target ahead of us by this at the burn
        tx, ty = self.target.local_position_at(w.time)
        ahead = sgn * orb_mod.wrap_angle(math.atan2(ty, tx) - v.up_angle())
        # the gap closes at (our rate - the moon's rate)
        return (ahead - lead) % _TWO_PI

    def update(self, dt: float) -> None:
        if self.done:
            return
        w = self.world
        v = w.vessel
        if v.destroyed or v.body is not self.target.parent:
            self._finish("failed" if v.destroyed else "done")
            return
        body = v.body
        o = w.orbit()
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        if self.phase == "wait":
            v.sas_mode = "prograde"
            v.input_throttle = 0.0
            if accel <= 0.0:
                self._maybe_stage(dt, True)
                return
            r1 = v.radius()
            dv, _, _ = orb_mod.hohmann(body.mu, r1, self.target.orbit_radius)
            rate = abs(v.tangential_speed()) / r1 - abs(self.target.mean_motion)
            early = 0.5 * (dv / accel) * rate                            # start half a burn before the ideal point
            err = self._phase_error()
            if err < early + rate * dt * 2.0 or err > _TWO_PI - 0.01:
                self.phase = "burn"
            return
        if self.phase == "burn":
            v.sas_mode = "prograde"
            reach = self.target.orbit_radius
            ra = o.ra if o.closed else math.inf
            v_now = v.speed()
            v_need = math.sqrt(max(0.0, body.mu * (2.0 / v.radius() - 2.0 / (v.radius() + reach))))
            missing = v_need - v_now
            v.input_throttle = 1.0 if accel <= 0.0 else max(0.05, min(1.0, missing / (accel * 0.4)))
            self._maybe_stage(dt, True)
            self._check -= dt
            if self._check <= 0.0:
                self._check = 0.1
                patches = w.predict(2, 48)
                if patches and patches[0].end == "encounter" and patches[0].next_body_id == self.target.id:
                    self.encounter = True
            if (self.encounter and ra >= reach - 0.6 * self.target.soi_radius) or ra >= reach + 0.25 * self.target.soi_radius:
                v.input_throttle = 0.0
                patches = w.predict(2, 48)
                self.encounter = bool(patches) and patches[0].end == "encounter" \
                    and patches[0].next_body_id == self.target.id
                self._finish()
            elif self._out_of_options():
                self._finish("failed")


class LandingAutopilot(_Autopilot):
    """Bring the vessel down onto the body it is at and stand it up.

    1. deorbit   if the path would miss the ground, burn retrograde until it does not
    2. fall      coast, nose retrograde (the caller may time-warp through this)
    3. brake     hold the gentlest constant deceleration that still stops in the height left
    4. settle    last few metres at a walking pace, nose up, until the legs are down
    """

    def __init__(self, world: World, touch_speed: float = 1.2, brake_fraction: float = 0.7) -> None:
        super().__init__(world)
        self.touch_speed = touch_speed
        self.brake_fraction = brake_fraction
        self.phase = "deorbit"
        self.braking = False

    def coasting(self) -> bool:
        """True while it is only waiting to fall (safe for the caller to warp)."""
        return self.phase == "fall" and not self.braking and self.world.vessel.input_throttle == 0.0

    def update(self, dt: float) -> None:
        if self.done:
            return
        w = self.world
        v = w.vessel
        if v.destroyed:
            self._finish("failed")
            return
        if v.landed:
            self._finish()
            return
        body = v.body
        if v.in_contact:
            v.input_throttle = 0.0
            v.sas_mode = "up"
            return
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        if accel <= 0.0:
            self._maybe_stage(dt, True)
        speed = v.speed()
        h = v.altitude()
        g = body.mu / (v.x * v.x + v.y * v.y)

        if self.phase == "deorbit":
            o = w.orbit()
            v.sas_mode = "retrograde"
            if o.rp < 0.45 * body.radius or speed < 0.5:
                v.input_throttle = 0.0
                self.phase = "fall"
            else:
                retro = math.atan2(-v.vy, -v.vx)
                aligned = abs(orb_mod.wrap_angle(v.angle - retro)) < 0.15
                v.input_throttle = 1.0 if aligned else 0.0
                self._maybe_stage(dt, v.input_throttle > 0.0)
                if self._out_of_options():
                    self.phase = "fall"
            return

        # --- fall / brake -----------------------------------------------------
        slow = speed < 2.5
        v.sas_mode = "up" if (slow or h < 1.5) else "retrograde"
        margin = 1.0
        room = max(h - margin, 0.4)
        need = (speed * speed - self.touch_speed ** 2) / (2.0 * room) + g      # deceleration that just makes it
        vr = v.vertical_speed()
        if vr >= 0.0 and h > 3.0:
            need = 0.0                       # going up: let it come back down first
        ratio = need / accel if accel > 0.0 else 0.0
        if not self.braking and ratio >= self.brake_fraction:
            self.braking = True
        if self.braking:
            if speed <= self.touch_speed * 1.05 and vr < 0.0:
                # final descent: hover-ish, drifting down at the touch speed
                ratio = (g + (-vr - self.touch_speed) * 2.0) / accel if accel > 0.0 else 0.0
            v.input_throttle = max(0.0, min(1.0, ratio))
            self._maybe_stage(dt, True)
            if ratio < 0.25 * self.brake_fraction and h > 12.0:
                self.braking = False         # well ahead of the curve again: stop and fall some more
                v.input_throttle = 0.0
        else:
            v.input_throttle = 0.0
        self.phase = "brake" if self.braking else "fall"


# ============================================================================
# Scripted flights (tests, tools and screenshot presets)
# ============================================================================
def run_autopilot(world: World, pilot: _Autopilot, timeout: float = 300.0) -> bool:
    """Step the world at 1x with `pilot` flying until it is done. True if it did not fail."""
    dt = config.PHYSICS_DT
    end = world.time + timeout
    while not pilot.done and world.time < end:
        pilot.update(dt)
        world.simulate(dt)
    return pilot.done and not pilot.failed


def fly_to_orbit(world: World, altitude: float | None = None, ccw: bool = True, timeout: float = 300.0,
                 **options: float) -> bool:
    """Fly the vessel from the ground to a circular orbit. True on success.

    `altitude` defaults to the body's `low_orbit_altitude`. Extra keyword
    options go to `GravityTurnAutopilot` (for example turn_end=105 for a
    steeper, quicker climb).
    """
    body = world.vessel.body
    target = body.low_orbit_altitude if altitude is None else altitude
    return run_autopilot(world, GravityTurnAutopilot(world, target, ccw, **options), timeout)


def fly_transfer(world: World, target_id: str, timeout: float = 600.0, coast_limit: float = 2.0e5) -> bool:
    """From low orbit, burn for `target_id` and warp until the vessel is inside its sphere of influence."""
    pilot = TransferAutopilot(world, target_id)
    if not run_autopilot(world, pilot, timeout) or not pilot.encounter:
        return False
    target = world.system.get(target_id)
    top = len(config.WARP_LEVELS) - 1
    end = world.time + coast_limit
    while world.vessel.body is not target and world.time < end and not world.vessel.destroyed:
        if not world.on_rails:
            world.set_warp(top)            # refused for a moment while the engine winds down: just try again
        world.step(1.0 / config.TARGET_FPS)
    world.set_warp(0)
    return world.vessel.body is target


def fly_landing(world: World, timeout: float = 6000.0, coast_warp: int = 3) -> bool:
    """Land on the body the vessel is at, warping through the long fall. True if it ends up standing."""
    pilot = LandingAutopilot(world)
    dt = config.PHYSICS_DT
    end = world.time + timeout
    while not pilot.done and world.time < end:
        pilot.update(dt)
        if pilot.coasting():
            if not world.on_rails:
                world.set_warp(coast_warp)
        elif world.on_rails:
            world.set_warp(0)
        if world.on_rails:
            world.step(1.0 / config.TARGET_FPS)
        else:
            world.simulate(dt)
    world.set_warp(0)
    return world.vessel.landed and not world.vessel.destroyed
