"""The world: owns the bodies, the vessel, the debris and time.

`World.step(real_dt)` is the only thing a scene has to call every frame. It
picks one of two ways to move time forward:

    physics warp (1x, 2x, 4x)   more fixed steps of flight.advance per frame
    rails warp   (10x and up)   the orbit is evaluated analytically, which is
                                exact at any speed, and clamped so it can never
                                skip past the atmosphere, the ground or a
                                sphere-of-influence change

Everything that happens is reported as a `SimEvent`; the sim never calls into
rendering, audio or content. See docs/PHYSICS.md for the event list.
"""
from __future__ import annotations

import math
from typing import Callable

from game import config

from . import debris as debris_mod
from . import design as design_mod
from . import flight, prediction
from . import orbit as orb_mod
from .bodies import Body, SolarSystem
from .contact import ContactResult
from .debris import Debris
from .design import PlacedPart, RocketDesign
from .events import EVENT_KINDS, SimEvent  # noqa: F401  (EVENT_KINDS is re-exported)
from .features import FeaturesMixin
from .orbit import Orbit
from .placement import PlacementMixin
from .prediction import TrajectoryPatch  # noqa: F401  (re-exported: the frozen interface puts it here)
from .vessel import Chunk, Vessel
from .warp import WarpMixin, _Rails

ORBIT_CHECK_STEPS = 30        # physics steps between checks for "orbit reached"
PAD_HALF_WIDTH_M = 30.0       # how far from the pad centre still counts as "on the pad"


class World(WarpMixin, PlacementMixin, FeaturesMixin):
    """Bodies, one vessel, debris and time.

    Warp lives in warp.py, the place_* helpers in placement.py, and parachutes, the escape
    tower and injected failures in features.py; they are mixed in here.
    """

    def __init__(self, system: SolarSystem, design: RocketDesign, *, start_time: float = 0.0) -> None:
        """`start_time` sets the clock, and so where every world is on its rail (clock.start_time picks
        one for a time of day at the pad)."""
        self.system = system
        self.time = float(start_time)
        self.time_scale = 1.0
        self.warp_index = 0
        self.debris: list[Debris] = []
        self.warp_message = ""            # why warp last dropped or was refused (player-readable)
        self._events: list[SimEvent] = []
        self._accumulator = 0.0
        self._steps = 0
        self._rails: _Rails | None = None
        self._predict_cache: tuple[tuple, float, list[TrajectoryPatch]] | None = None
        self._predict_version = 0
        self._coasting = False
        self._synced = False              # True while vessel.vx/vy hold the synced velocity (rails warp)
        self._next_debris_id = 1
        self.vessel = Vessel(design, system.home)
        self._init_features()
        self._reset_flags()
        self.place_on_pad()

    # ================================================================ events
    def _emit(self, kind: str, **data: object) -> None:
        self._events.append(SimEvent(kind, self.time, data))

    def drain_events(self) -> list[SimEvent]:
        """Everything that happened since the last call, oldest first."""
        out = self._events
        self._events = []
        return out

    def _reset_flags(self) -> None:
        self._engine_on = False
        self._fuel_out_sent = False
        self._in_atmo = False
        self._orbit_sent = False
        self._air_time = 0.0
        self._rest_time = 0.0
        self._tipped = False
        self._landed_upright: bool | None = None   # what the last "landed" event said; None once it has flown
        self._rails = None
        self._predict_version += 1

    # ================================================================== step
    def step(self, real_dt: float) -> None:
        """Advance by real_dt * warp * time_scale seconds of sim time."""
        if real_dt <= 0.0:
            return
        real_dt = min(real_dt, config.MAX_FRAME_DT)
        level = config.WARP_LEVELS[self.warp_index]
        if level > config.PHYSICS_WARP_MAX:
            ok, code = self._rails_allowed(entering=False)
            if ok:
                self._rails_step(real_dt * level * self.time_scale)
                return
            self._drop_warp(code)
            level = 1
        self._accumulator += real_dt * level * self.time_scale
        dt = config.PHYSICS_DT
        n = int(self._accumulator / dt + 1e-9)
        if n > config.SIM_MAX_STEPS_PER_FRAME:
            n = config.SIM_MAX_STEPS_PER_FRAME
            self._accumulator = 0.0
        else:
            self._accumulator -= n * dt
        for _ in range(n):
            self._physics_step(dt)

    def simulate(self, seconds: float, on_step: Callable[["World"], None] | None = None) -> None:
        """Run fixed physics steps for `seconds` of sim time, ignoring warp (for tests, presets, autopilots)."""
        dt = config.PHYSICS_DT
        for _ in range(int(round(seconds / dt))):
            if on_step is not None:
                on_step(self)
            self._physics_step(dt)

    def _physics_step(self, dt: float) -> None:
        v = self.vessel
        self._steps += 1
        if self._synced:
            self._to_stored()
        if v.destroyed:
            self.time += dt
            self._step_debris(dt)
            return
        was_landed = v.landed
        self._features_before(dt)
        result = flight.advance(v, dt)
        self._keep_leaking_boosters()
        self.time += dt

        # ---- engines -------------------------------------------------------
        burning = v.thrust_now > 0.0
        if burning != self._engine_on:
            self._engine_on = burning
            self._emit("engine_on" if burning else "engine_off", thrust=v.thrust_now, throttle=v.throttle)
        if v._fuel_out:
            if not self._fuel_out_sent:
                self._fuel_out_sent = True
                self._emit("fuel_out", stages_left=v.stages_left)
        else:
            self._fuel_out_sent = False
        if was_landed and not v.landed:
            self._air_time = 0.0
            self._rest_time = 0.0
            if v.lifted_off:
                v.lifted_off = False
                self._landed_upright = None
                self._emit("liftoff", body=v.body.id, from_pad=self.on_pad(), thrust=v.thrust_now, mass=v.mass)
        if v._empty_boosters:
            if result is not None and result.broken:
                # The contact report indexes this part list, so it must not be rebuilt before the
                # broken parts are handled. run_engines lists the boosters again on the next step.
                v._empty_boosters.clear()
            else:
                self._drop_boosters()

        # ---- ground --------------------------------------------------------
        body = v.body
        if not body.landable and v.radius() < body.radius:
            self._crash("star" if body.is_star else "gas", v.speed())
        elif result is not None:
            self._on_contact(result, dt)
        elif not v.landed:
            v.in_contact = False
            self._air_time += dt
            self._rest_time = 0.0
            if self._air_time > 1.0:
                self._tipped = False
                self._landed_upright = None

        if not v.destroyed:
            # ---- air, spheres of influence, orbit ----------------------------
            if body.atmosphere_density0 > 0.0:
                inside = v.altitude_asl() < body.atmosphere_height
                if inside != self._in_atmo:
                    self._in_atmo = inside
                    self._emit("atmo_enter" if inside else "atmo_exit", body=body.id,
                               altitude=v.altitude_asl(), speed=v.speed())
            if not v.landed:
                self._check_soi()
                if self._steps % ORBIT_CHECK_STEPS == 0:
                    self._check_orbit()
            self._coasting = (v.thrust_now == 0.0 and v.air_density == 0.0 and not v.in_contact)
            if not self._coasting:
                self._predict_version += 1
        self._step_debris(dt)
        self._features_after(dt)

    # ============================================================ ground logic
    def on_pad(self) -> bool:
        """Is the vessel standing on (or just above) the launch pad?"""
        v = self.vessel
        if v.body is not self.system.home:
            return False
        off = abs(orb_mod.wrap_angle(v.up_angle() - self.system.pad_angle)) * v.body.radius
        return off < PAD_HALF_WIDTH_M and v.altitude() < 5.0

    def _surface_tilt_deg(self, nx: float, ny: float) -> float:
        v = self.vessel
        dot = math.cos(v.angle) * nx + math.sin(v.angle) * ny
        return math.degrees(math.acos(max(-1.0, min(1.0, dot))))

    def _on_contact(self, res: ContactResult, dt: float) -> None:
        v = self.vessel
        if res.fatal:
            self._crash("impact", math.hypot(res.normal_speed, res.side_speed))
            return
        if res.broken:
            self._break_parts(res.broken, res.normal_speed)
            if v.destroyed:
                return
        tilt = self._surface_tilt_deg(res.normal_x, res.normal_y)
        first = (not v.in_contact) and self._air_time >= config.SIM_AIRBORNE_TIME
        v.in_contact = True
        self._air_time = 0.0
        if first:
            limit = config.SAFE_LANDING_SPEED if res.on_legs else config.SAFE_LANDING_SPEED_NO_LEGS
            under_chute = self.chute_open()
            if under_chute:
                limit = max(limit, config.SAFE_LANDING_SPEED_CHUTE)
            safe = (not res.broken and res.normal_speed <= limit
                    and res.side_speed <= config.SAFE_LANDING_SIDE_SPEED
                    and tilt <= config.SAFE_LANDING_TILT_DEG)
            self._emit("touchdown", body=v.body.id, speed=res.normal_speed, side_speed=res.side_speed,
                       tilt_deg=tilt, safe=safe, on_legs=res.on_legs, hard=bool(res.broken),
                       angle=v.up_angle(), x=res.point_x, y=res.point_y, under_chute=under_chute)
        if tilt > config.SIM_TIP_OVER_DEG:
            if not self._tipped:
                self._tipped = True
                self._emit("tipped_over", body=v.body.id, tilt_deg=tilt, angle=v.up_angle())
        elif tilt < config.SIM_TIP_OVER_DEG * 0.6:
            self._tipped = False

        if v.speed() < config.SIM_SETTLE_SPEED and abs(v.angular_velocity) < config.SIM_SETTLE_SPIN:
            self._rest_time += dt
            weight = v.mass * v.body.mu / (v.x * v.x + v.y * v.y)
            if self._rest_time >= config.SIM_SETTLE_TIME and v.thrust_now <= weight and res.stable:
                v.landed = True
                v.vx = v.vy = 0.0
                v.angular_velocity = 0.0
                self._rest_time = 0.0
                self._orbit_sent = False
                upright = tilt <= config.SAFE_LANDING_TILT_DEG
                if upright != self._landed_upright:      # a wiggle that changes nothing is not news
                    self._landed_upright = upright
                    self._emit("landed", body=v.body.id, angle=v.up_angle(), tilt_deg=tilt,
                               upright=upright, on_legs=res.on_legs,
                               on_pad=self.on_pad(), parts=len(v.design.parts))
        else:
            self._rest_time = 0.0

    def _break_parts(self, indices: list[int], speed: float) -> None:
        v = self.vessel
        placed = v.design.parts
        pod: PlacedPart | None = None
        for i in indices:
            p = placed[i]
            px, py = v.grid_to_local(*p.centre())
            self._emit("part_destroyed", part_id=p.part_id, gx=p.gx, gy=p.gy, x=px, y=py,
                       body=v.body.id, speed=speed)
            if p.pdef.is_command:
                pod = p
        if pod is not None:
            # The pod is gone: whatever is left of the hull falls as debris.
            adj = design_mod.adjacency(placed)
            for group in design_mod.components(len(placed), adj, skip=indices):
                self._add_debris(v.make_chunk(group), spin=0.0)
            v.design.parts = [pod]
            v.rebuild_keep_position()        # the wreck is just the pod now, still where the pod was
            self._crash("pod", speed)
            return
        for chunk in v.split(indices, attach_removed=False):
            self._add_debris(chunk, spin=0.0)
        self._predict_version += 1

    def _crash(self, cause: str, speed: float) -> None:
        v = self.vessel
        if v.destroyed:
            return
        v.destroyed = True
        v.landed = False
        v.in_contact = False
        v.throttle = v.throttle_command = v.thrust_now = 0.0
        for e in v._engines:
            e.power = 0.0
        if self._engine_on:
            self._engine_on = False
            self._emit("engine_off", thrust=0.0, throttle=0.0)
        self._emit("crash", body=v.body.id, cause=cause, speed=speed, x=v.x, y=v.y, angle=v.up_angle())
        v.vx = v.vy = v.angular_velocity = 0.0
        if self.on_rails:
            self._drop_warp("destroyed")

    # ======================================================= staging, debris
    def stage(self) -> bool:
        """Fire the lowest decoupler. Returns False when there is none left."""
        v = self.vessel
        if v.destroyed:
            return False
        idx = design_mod.lowest_decoupler(v.design.parts)
        if idx is None:
            return False
        dec = v.design.parts[idx]
        chunks = v.split([idx], attach_removed=True)
        impulse = config.SIM_SEPARATION_IMPULSE
        dropped_mass = 0.0
        dropped_parts = 0
        for c in chunks:
            dx, dy = v.x - c.x, v.y - c.y
            d = math.hypot(dx, dy)
            if d < 1e-6:
                dx, dy, d = math.cos(v.angle), math.sin(v.angle), 1.0
            ux, uy = dx / d, dy / d
            c.vx -= ux * impulse / c.mass
            c.vy -= uy * impulse / c.mass
            if not v.landed:
                v.vx += ux * impulse / v.mass
                v.vy += uy * impulse / v.mass
            dropped_mass += c.mass
            dropped_parts += len(c.parts)
            self._add_debris(c, spin=0.0)
        if v.landed:
            v.landed = False            # let it settle onto whatever is left
            self._rest_time = 0.0
        self._rails = None
        self._predict_version += 1
        self._emit("staged", decoupler=(dec.gx, dec.gy), dropped_parts=dropped_parts,
                   dropped_mass=dropped_mass, stages_left=v.stages_left, x=v.x, y=v.y, body=v.body.id)
        return True

    def _drop_boosters(self) -> None:
        v = self.vessel
        indices = sorted(set(v._empty_boosters))
        v._empty_boosters.clear()
        indices = [i for i in indices if i < len(v.design.parts)]
        if not indices:
            return
        ca, sa = math.cos(v.angle), math.sin(v.angle)
        com_gx = v.com_grid()[0]
        for chunk in v.split(indices, attach_removed=True):
            _, cgx, _, _ = design_mod.mass_properties(chunk.parts, chunk.fuel)
            side = 1.0 if cgx >= com_gx else -1.0
            kick = config.SIM_BOOSTER_KICK / chunk.mass
            chunk.vx += side * sa * kick                  # right of the nose is (sin a, -cos a)
            chunk.vy -= side * ca * kick
            self._add_debris(chunk, spin=-0.7 * side)
            self._emit("booster_dropped", x=chunk.x, y=chunk.y, body=v.body.id,
                       parts=[p.part_id for p in chunk.parts], side=side)
        self._predict_version += 1

    def _add_debris(self, chunk: Chunk, spin: float) -> None:
        v = self.vessel
        self.debris.append(Debris(self._next_debris_id, v.body, chunk, v.angle, v.angular_velocity + spin))
        self._next_debris_id += 1
        if len(self.debris) > config.SIM_MAX_DEBRIS:
            del self.debris[0]

    def _step_debris(self, dt: float) -> None:
        debris_mod.step_all(self.debris, dt, self._emit)

    def _debris_on_rails(self, dt: float) -> None:
        debris_mod.coast_all(self.debris, dt)

    # ================================================== spheres of influence
    def _check_soi(self) -> None:
        v = self.vessel
        body = v.body
        x, y = v.x, v.y
        r2 = x * x + y * y
        if body.parent is not None:
            out = body.soi_radius * config.SIM_SOI_EXIT_FACTOR
            if r2 > out * out:
                self._switch_body(body.parent)
                return
        if body.children:
            r = math.sqrt(r2)
            for child in body.children:
                soi = child.soi_radius
                if abs(r - child.orbit_radius) > soi:
                    continue
                cx, cy = child.local_position_at(self.time)
                if (x - cx) ** 2 + (y - cy) ** 2 < soi * soi:
                    self._switch_body(child)
                    return

    def _switch_body(self, new: Body) -> None:
        """Re-express the vessel's state relative to `new` (its parent or one of its children)."""
        v = self.vessel
        old = v.body
        t = self.time
        if new is old.parent:
            bx, by = old.local_position_at(t)
            bvx, bvy = old.local_velocity_at(t)
            v.x += bx
            v.y += by
            v.vx += bvx
            v.vy += bvy
        else:
            bx, by = new.local_position_at(t)
            bvx, bvy = new.local_velocity_at(t)
            v.x -= bx
            v.y -= by
            v.vx -= bvx
            v.vy -= bvy
        v.body = new
        self._orbit_sent = False
        self._in_atmo = new.atmosphere_density0 > 0.0 and v.altitude_asl() < new.atmosphere_height
        self._rails = None
        self._predict_version += 1
        self._emit("soi_change", **{"from": old.id, "to": new.id, "speed": v.speed()})

    def _check_orbit(self) -> None:
        sit = self.situation()
        if sit == "orbiting":
            if not self._orbit_sent:
                self._orbit_sent = True
                v = self.vessel
                o = orb_mod.elements(v.body.mu, *self.state())
                self._emit("orbit_reached", body=v.body.id, pe_alt=o.rp - v.body.radius,
                           ap_alt=o.ra - v.body.radius, period=o.period)
        elif sit != "escaping":
            self._orbit_sent = False

    # ============================================================ prediction
    def predict(self, max_patches: int = 3, samples: int = 128) -> list[TrajectoryPatch]:
        """Predicted path as conic patches. Cached: calling it every frame is cheap.

        Returns [] while landed or destroyed. Treat the result as read-only.
        """
        v = self.vessel
        if v.destroyed or v.landed:
            return []
        key = (max_patches, samples, v.body.id, self._predict_version)
        cache = self._predict_cache
        if cache is not None and cache[0] == key:
            age = self.time - cache[1]
            if age == 0.0 or (self._coasting and 0.0 <= age <= config.SIM_PREDICT_REFRESH):
                return cache[2]
        patches = prediction.predict(self.system, v.body, self.state(), self.time, max_patches, samples)
        self._predict_cache = (key, self.time, patches)
        return patches

    def invalidate_prediction(self) -> None:
        """Forget the cached prediction. Call after editing the vessel's state by hand (cheats, tests)."""
        self._predict_version += 1
        self._rails = None

    def orbit(self) -> Orbit:
        """Kepler elements of the vessel around its current body, right now (cheap; never raises)."""
        return orb_mod.elements(self.vessel.body.mu, *self.state())

    def apsides(self) -> tuple[float, float]:
        """(apoapsis altitude, periapsis altitude) above the base radius, for the HUD.

        The apoapsis is math.inf on an escape path. Works in every situation
        (while landed it is just the current height and minus the radius).
        """
        body = self.vessel.body
        o = self.orbit()
        ap = o.ra - body.radius if o.closed and o.ra <= body.soi_radius else math.inf
        return (ap, o.rp - body.radius)

    def situation(self) -> str:
        """"landed" | "flying" | "suborbital" | "orbiting" | "escaping" | "crashed"."""
        v = self.vessel
        if v.destroyed:
            return "crashed"
        if v.landed:
            return "landed"
        if v.in_contact:
            return "landed" if v.speed() < 1.0 else "flying"
        body = v.body
        has_air = body.atmosphere_density0 > 0.0
        if has_air and v.altitude_asl() < body.atmosphere_height:
            return "flying"
        o = orb_mod.elements(body.mu, *self.state())
        if not o.closed or o.ra > body.soi_radius:
            return "escaping"
        floor = body.radius + max(body.atmosphere_height if has_air else 0.0, body.terrain_max)
        return "orbiting" if o.rp > floor else "suborbital"
