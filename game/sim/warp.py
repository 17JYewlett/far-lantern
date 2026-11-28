"""Time warp for `World`: the two tiers, the rails orbit, and the events rails warp stops for.

This is a mixin so that `world.py` stays readable; it only makes sense as part
of `World` and uses its fields freely.

    physics warp (1x, 2x, 4x)   handled in World.step: more fixed steps per frame
    rails warp   (10x and up)   handled here: the orbit is evaluated analytically,
                                clamped to the next event, then dropped to 1x

See docs/PHYSICS.md section 5.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config

from . import flight, prediction
from . import orbit as orb_mod
from .bodies import Body
from .events import WARP_DROPS, WARP_REFUSALS
from .orbit import Orbit


@dataclass
class _Rails:
    """The analytic orbit a vessel follows during rails warp, and when it must let go."""

    orbit: Orbit
    epoch: float              # sim time the elements were taken at
    event_time: float         # sim time of the next event (math.inf if none)
    event_kind: str           # "atmosphere" | "ground" | "soi_exit" | "soi_enter" | "recheck" | "none"
    event_body: Body | None
    last_time: float


class WarpMixin:
    """The warp half of `World`."""

    # ================================================================== warp
    @property
    def warp(self) -> float:
        """Current time multiplier (config.WARP_LEVELS[warp_index])."""
        return float(config.WARP_LEVELS[self.warp_index])

    @property
    def on_rails(self) -> bool:
        """True while time is advancing analytically (warp above config.PHYSICS_WARP_MAX)."""
        return config.WARP_LEVELS[self.warp_index] > config.PHYSICS_WARP_MAX

    @property
    def step_fraction(self) -> float:
        """How far into the next physics step the clock is, 0..1 (for render interpolation in slow motion)."""
        return self._accumulator / config.PHYSICS_DT

    def set_warp(self, index: int) -> tuple[bool, str]:
        """Ask for a warp level. Returns (ok, short reason for the player when refused)."""
        if index < 0 or index >= len(config.WARP_LEVELS):
            return (False, WARP_REFUSALS["range"])
        if config.WARP_LEVELS[index] > config.PHYSICS_WARP_MAX:
            ok, code = self._rails_allowed()
            if not ok:
                self.warp_message = WARP_REFUSALS[code]
                return (False, self.warp_message)
        else:
            self._rails = None
        self.warp_index = index
        self.warp_message = ""
        return (True, "")

    def _rails_floor(self, body: Body) -> float:
        """Radius below which rails warp is not allowed around `body`."""
        return body.radius + max(body.atmosphere_height,
                                 body.terrain_max + config.SIM_RAILS_GROUND_CLEARANCE) + config.SIM_RAILS_MARGIN

    def _rails_allowed(self, entering: bool = True) -> tuple[bool, str]:
        """Can time run on rails? (ok, reason code). `entering` adds the checks made when warp is requested."""
        v = self.vessel
        if v.destroyed:
            return (False, "destroyed")
        # A throttle that has been closed counts as off even while the engine is still winding down, and an
        # open one counts as off when the tanks it draws on are dry (nothing can burn: "cut the engine first"
        # would make no sense); a burning booster cannot be shut off, so it always blocks warp.
        if (v.input_throttle > 0.0 and v.stage_fuel > 0.0) or any(e.power > 0.0 and not e.throttleable
                                                                  for e in v._engines):
            return (False, "engine")
        if self._features_busy():              # the escape motor, a leak, or a failure about to start
            return (False, "motor")
        if v.landed:
            return (True, "")
        if not entering and self._rails is not None:
            return (True, "")
        if v.in_contact:
            return (False, "contact")
        body = v.body
        # The slack matters right after a drop: the event parks the vessel exactly on the floor, and
        # from there the time to "reach" it again would come out as a whole lap.
        if v.radius() < self._rails_floor(body) + config.SIM_RAILS_FLOOR_SLACK:
            return (False, "atmosphere" if body.atmosphere_height > 0.0 else "ground")
        if self._rails is None:
            self._enter_rails()
        rails = self._rails
        assert rails is not None
        if rails.event_kind in ("atmosphere", "ground", "soi_exit", "soi_enter") \
                and rails.event_time - self.time < config.SIM_RAILS_MIN_TIME:
            if not self.on_rails:
                self._rails = None          # refused while flying on physics: this orbit is stale by the next request
            return (False, rails.event_kind)
        return (True, "")

    def _drop_warp(self, code: str) -> None:
        self.warp_index = 0
        self._rails = None
        self._accumulator = 0.0
        self.warp_message = WARP_DROPS.get(code, "")
        self._emit("warp_dropped", reason=code, message=self.warp_message)

    # ================================================================= rails
    def _enter_rails(self) -> None:
        v = self.vessel
        self._to_synced()
        o = orb_mod.elements(v.body.mu, v.x, v.y, v.vx, v.vy)
        dt, kind, other = self._next_rails_event(o)
        self._rails = _Rails(o, self.time, self.time + dt, kind, other, self.time)

    def _next_rails_event(self, o: Orbit) -> tuple[float, str, Body | None]:
        """(seconds from now, kind, body) of the first thing rails warp must stop for."""
        v = self.vessel
        body = v.body
        best: tuple[float, str, Body | None] = (math.inf, "none", None)
        floor = self._rails_floor(body)
        if o.rp < floor:
            t = orb_mod.time_to_radius(o, floor, outbound=False)
            if t is not None:
                if body.atmosphere_height > 0.0:
                    best = (t, "atmosphere", None)
                else:
                    # No air to slow the fall: let go early enough to brake before the ground.
                    best = (max(0.0, t - config.SIM_RAILS_GROUND_LEAD), "ground", None)
        if body.parent is not None:
            out = body.soi_radius * config.SIM_SOI_EXIT_FACTOR
            if not o.closed or o.ra > out:
                t = orb_mod.time_to_radius(o, out, outbound=True)
                if t is not None and t < best[0]:
                    best = (t, "soi_exit", body.parent)
        if body.children:
            if math.isfinite(best[0]):
                horizon = best[0]
            elif o.closed:
                horizon = o.period
            else:
                horizon = orb_mod.time_to_radius(o, self.system.extent, outbound=True) or 0.0
            # A finer search than the drawn path: rails warp looks only once per lap, so a short
            # pass through a small moon's sphere must not fall between two samples.
            hit = prediction.find_encounter(o, self.time, body, horizon,
                                            samples=config.SIM_RAILS_SEARCH_SAMPLES)
            if hit is not None and hit[0] < best[0]:
                best = (hit[0], "soi_enter", hit[1])
            elif not math.isfinite(best[0]) and o.closed:
                best = (o.period, "recheck", None)      # moons move: look again after one lap
        return best

    def _apply_rails(self) -> None:
        v = self.vessel
        rails = self._rails
        assert rails is not None
        v.x, v.y, v.vx, v.vy = orb_mod.state_at(rails.orbit, self.time - rails.epoch)
        dt = self.time - rails.last_time
        rails.last_time = self.time
        if v.sas_mode != "hold":
            v._hold_angle = None        # "hold" picked again later captures the heading it has then
        if v.sas_mode == "off":
            v.angle += v.angular_velocity * dt
        else:
            v.angular_velocity = 0.0
            if v.sas_mode == "up":
                v.angle = v.up_angle()
            elif v.sas_mode in ("prograde", "retrograde") and v.speed() > flight.PROGRADE_MIN_SPEED:
                v.angle = math.atan2(v.vy, v.vx) + (math.pi if v.sas_mode == "retrograde" else 0.0)

    def _rails_step(self, sim_dt: float) -> None:
        v = self.vessel
        self._accumulator = 0.0
        v.throttle_command = v.throttle = v.thrust_now = 0.0
        for e in v._engines:
            e.power = 0.0
        if self._engine_on:
            self._engine_on = False
            self._emit("engine_off", thrust=0.0, throttle=0.0)
        if v.landed or v.destroyed:
            self.time += sim_dt
            self._debris_on_rails(sim_dt)
            return
        self._to_synced()
        if self._rails is None:
            self._enter_rails()
        start = self.time
        target = self.time + sim_dt
        v.air_density = v.dynamic_pressure = 0.0
        v._felt_x = v._felt_y = 0.0
        for _ in range(8):
            rails = self._rails
            assert rails is not None
            if rails.event_time > target:
                self.time = target
                self._apply_rails()
                break
            self.time = rails.event_time
            self._apply_rails()
            kind = rails.event_kind
            if kind == "recheck":
                self._enter_rails()
                continue
            if kind in ("soi_exit", "soi_enter") and rails.event_body is not None:
                self._switch_body(rails.event_body)
            self._drop_warp(kind)
            break
        self._coasting = True
        self._debris_on_rails(self.time - start)

    # ------------------------------------------------- half-step bookkeeping
    # The fixed-step integrator is a leapfrog: after a step the stored velocity
    # belongs half a step *before* the stored position. Orbit maths wants both
    # at the same instant, so readers add half a step of gravity ("synced"),
    # and rails warp keeps the vessel synced while it is in charge.
    def _half_kick(self) -> tuple[float, float]:
        v = self.vessel
        r2 = v.x * v.x + v.y * v.y
        if r2 <= 0.0 or v.landed or v.destroyed:
            return (0.0, 0.0)
        k = -0.5 * config.PHYSICS_DT * v.body.mu / (r2 * math.sqrt(r2))
        return (k * v.x, k * v.y)

    def _to_synced(self) -> None:
        if not self._synced:
            hx, hy = self._half_kick()
            self.vessel.vx += hx
            self.vessel.vy += hy
            self._synced = True

    def _to_stored(self) -> None:
        if self._synced:
            hx, hy = self._half_kick()
            self.vessel.vx -= hx
            self.vessel.vy -= hy
            self._synced = False

    def state(self) -> tuple[float, float, float, float]:
        """(x, y, vx, vy) relative to the current body with position and velocity at the same instant.

        Use this (not the raw vessel fields) for orbit maths; the difference is
        half a physics step of gravity, a few centimetres per second.
        """
        v = self.vessel
        if self._synced:
            return (v.x, v.y, v.vx, v.vy)
        hx, hy = self._half_kick()
        return (v.x, v.y, v.vx + hx, v.vy + hy)
