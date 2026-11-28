"""The flight camera: one continuous zoom from the rocket to the whole solar system.

There is no separate map scene (DECISIONS.md, entry 12). The camera follows
from where the vessel is plus three numbers, so nothing can get out of step:

    half-height   metres from the screen centre to its top edge (the zoom);
                  eased toward its target
    focus         slides from the vessel to the centre of the world it is
                  around, then to that world's parent, as the view widens.
                  A pure function of the half-height, except for a short
                  carry when another world captures the vessel (below)
    up            the local "away from the ground" near the surface, so the
                  ground is always down for launches and landings; fixed to
                  world +y once you are high or zoomed out

The framing follows altitude by itself (close on the pad, the whole world in
view from orbit). The mouse wheel and the - / = keys multiply that framing;
M swaps to a second framing, the map, which fits the moons' orbits.

Two pieces of state are carried from frame to frame besides the zoom:

    roll          the camera's rotation, always within half a turn. It is
                  moved by this frame's change of "up" and of its weight,
                  the short way round, so laps of a low orbit cannot bank
                  whole turns that would spin the view on the way down.
                  With no lap in between it equals (up * weight) exactly.
    carry         on the one frame the vessel's world changes (a sphere of
                  influence is crossed) the focus would jump from the vessel
                  to the new world's centre. The difference is kept and
                  eased away at CAM_SOI_EASE_RATE. It is zero at all other
                  times, so the steady whole-world view never drifts.

All numbers are in game/scenes/tuning.py.
"""
from __future__ import annotations

import math

from game.render import Camera
from game.scenes import tuning
from game.sim.bodies import Body
from game.sim.world import World

_TWO_PI = 2.0 * math.pi

# The map round a planet frames at least this many radii of its biggest moon, so that every moon is
# small enough on the map to get its full marker glow (game/render/body_pass.py: full once the true
# disc is under half of config.BODY_MIN_RADIUS_PX) and outshines the background stars. It only
# matters for a big moon close in: Earth's Moon, 14 km out (the map spans about 36 km round Earth).
# (A camera number, kept here beside the rule it serves; game/scenes/tuning.py holds the rest.)
MAP_MOON_RADII = 125.0


def _wrap(a: float) -> float:
    return (a + math.pi) % _TWO_PI - math.pi


def _smoothstep(lo: float, hi: float, x: float) -> float:
    if hi <= lo:
        return 1.0 if x >= hi else 0.0
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


class FlightCamera:
    """Owns a `game.render.Camera` and moves it. Call `update` once per frame."""

    def __init__(self, size: tuple[int, int]) -> None:
        self.camera = Camera(size=(int(size[0]), int(size[1])))
        self.map_mode = False
        self.flight_zoom = 1.0          # the player's multiplier in the flight view (bigger = closer)
        self.map_zoom = 1.0             # ... and in the map view
        self.zoom_input = 0.0           # -1 / +1 while a zoom key is held (set by the scene)
        self.high = 0.0                 # 0 near the ground .. 1 high up (read by the scene for fades)
        self.wide = 0.0                 # 0 = looking at the vessel .. 1 = the view is centred on its world
        self._log_half: float | None = None
        self._roll = 0.0                # the camera's rotation, kept within half a turn (see the module docstring)
        self._weight = 0.0              # last frame's share of "the ground is down" in that rotation (0..1)
        self._last_up: float | None = None     # last frame's (up_angle - pi/2): the rotation that puts the ground down
        self._carry = (0.0, 0.0)        # focus offset still being eased away after a change of world, in half-heights
        self._last_focus: tuple[str, float, float] | None = None    # (body id, focus - vessel in half-heights) last frame

    # ---------------------------------------------------------------- controls
    def zoom_by(self, notches: float) -> None:
        """Zoom in (positive) or out (negative) by mouse-wheel notches."""
        factor = tuning.CAM_ZOOM_STEP ** notches
        if self.map_mode:
            lo, hi = tuning.CAM_MAP_ZOOM_RANGE
            self.map_zoom = max(lo, min(hi, self.map_zoom * factor))
        else:
            lo, hi = tuning.CAM_FLIGHT_ZOOM_RANGE
            self.flight_zoom = max(lo, min(hi, self.flight_zoom * factor))

    def toggle_map(self) -> bool:
        """Swap between the flight framing and the map framing. Returns the new map_mode."""
        self.map_mode = not self.map_mode
        return self.map_mode

    def snap(self) -> None:
        """Forget the eased state: the next update jumps straight to its targets (after a teleport)."""
        self._log_half = None
        self._last_up = None
        self._carry = (0.0, 0.0)
        self._last_focus = None

    # ----------------------------------------------------------------- queries
    @property
    def half_height(self) -> float:
        """Metres from the centre of the screen to its top edge, right now."""
        return 0.5 * self.camera.size[1] / max(self.camera.zoom, 1e-12)

    def icon_scale(self, length_m: float, min_px: float) -> float:
        """How much to enlarge something `length_m` long so it never draws smaller than `min_px`."""
        on_screen = length_m * self.camera.zoom
        return max(1.0, min_px / on_screen) if on_screen > 1e-9 else 1.0

    # ------------------------------------------------------------------ targets
    @staticmethod
    def _altitude_blend(body: Body, altitude: float) -> float:
        """0 near the ground, 1 once high enough that the whole world should be in view."""
        lo = body.radius * tuning.CAM_LOW_ALTITUDE[0] + tuning.CAM_LOW_ALTITUDE[1]
        ka, kb, kc = tuning.CAM_HIGH_ALTITUDE
        hi = max(body.radius * ka, body.atmosphere_height * kb) + kc
        return _smoothstep(lo, hi, altitude)

    def _flight_half_height(self, body: Body, altitude: float, above_ground: float, high: float) -> float:
        if not tuning.CAM_FOLLOW_ALTITUDE:
            return tuning.CAM_GROUND_HALF_HEIGHT        # a fixed zoom: only the wheel changes it
        ground = tuning.CAM_GROUND_HALF_HEIGHT + tuning.CAM_GROUND_PER_ALTITUDE * above_ground
        world = (body.radius + altitude) * tuning.CAM_WORLD_FRAME
        # blend in log space so the pull-back has a steady pace
        return math.exp(math.log(ground) * (1.0 - high) + math.log(world) * high)

    @staticmethod
    def _map_half_height(world: World) -> float:
        """Half-height that fits the vessel's planet and the orbits of its moons (or the whole system)."""
        v = world.vessel
        t = world.time
        top = v.body
        while top.parent is not None and not top.parent.is_star:
            top = top.parent
        vx, vy = v.world_position(t)
        tx, ty = top.position_at(t)
        away = math.hypot(vx - tx, vy - ty)
        if top.is_star:
            reach = max(world.system.extent, away * 1.1)
        else:
            reach = max((c.orbit_radius + min(c.soi_radius, c.orbit_radius * 0.2) for c in top.children),
                        default=top.radius * 6.0)
            reach = max(reach, MAP_MOON_RADII * max((c.radius for c in top.children), default=0.0))
            reach = max(reach, away * 1.15)
        return reach * tuning.CAM_MAP_MARGIN

    # ------------------------------------------------------------------- update
    def update(self, dt: float, world: World) -> None:
        """Move the camera for this frame. dt is real seconds."""
        cam = self.camera
        v = world.vessel
        body = v.body
        t = world.time
        px, py = v.world_position(t)
        altitude = max(0.0, v.radius() - body.radius)

        # --- zoom ---------------------------------------------------------------
        if self.zoom_input and dt > 0.0:
            self.zoom_by(self.zoom_input * dt * math.log(tuning.CAM_ZOOM_KEY_RATE) / math.log(tuning.CAM_ZOOM_STEP))
        high = self._altitude_blend(body, altitude)
        if self.map_mode:
            target = self._map_half_height(world) / self.map_zoom
        else:
            target = self._flight_half_height(body, altitude, max(0.0, v.altitude()), high) / self.flight_zoom
        log_target = math.log(max(target, 1.0))
        if self._log_half is None:
            self._log_half = log_target
        else:
            self._log_half += (log_target - self._log_half) * (1.0 - math.exp(-tuning.CAM_EASE_RATE * dt))
        half = math.exp(self._log_half)
        cam.zoom = 0.5 * cam.size[1] / half

        # --- focus: frame whatever fits -------------------------------------------
        fx, fy = px, py
        wide = 0.0
        first = True
        b: Body | None = body
        lo, hi = tuning.CAM_FOCUS_RANGE
        while b is not None:
            bx, by = b.position_at(t)
            dist = max(math.hypot(bx - px, by - py), 1.0)
            f = _smoothstep(lo, hi, half / dist)
            if first:
                wide, first = f, False
            if f <= 0.0:
                break
            fx += (bx - fx) * f
            fy += (by - fy) * f
            b = b.parent

        # --- a new world took the vessel: keep the picture where it was, ease the difference away --
        tx, ty = (fx - px) / half, (fy - py) / half
        if self._last_focus is not None and self._last_focus[0] != body.id:
            self._carry = (self._last_focus[1] - tx, self._last_focus[2] - ty)
        k = math.exp(-tuning.CAM_SOI_EASE_RATE * dt)
        self._carry = (self._carry[0] * k, self._carry[1] * k)
        self._last_focus = (body.id, tx + self._carry[0], ty + self._carry[1])
        fx += self._carry[0] * half
        fy += self._carry[1] * half

        # --- up: radial near the ground, fixed when high or wide ---------------------
        up = v.up_angle() - math.pi * 0.5
        weight = (1.0 - high) * (1.0 - wide)
        if self._last_up is None:
            self._roll = _wrap(up) * weight
        else:
            if weight > self._weight:       # nearer the ground: close that share of the gap to "the ground is down"
                self._roll += _wrap(self._last_up - self._roll) * (weight - self._weight) / (1.0 - self._weight)
            elif weight < self._weight:     # pulling back: the same share of the way to "world +y is up"
                self._roll = _wrap(self._roll) * weight / self._weight
            self._roll = _wrap(self._roll + _wrap(up - self._last_up) * weight)
        self._last_up = up
        self._weight = weight
        cam.rotation = self._roll

        # near the ground, sit the vessel a little below centre so there is more sky than soil
        offset = tuning.CAM_GROUND_OFFSET * half * weight
        _, _, ux, uy = cam.basis()
        cam.x = fx + ux * offset
        cam.y = fy + uy * offset
        self.high = high
        self.wide = wide
