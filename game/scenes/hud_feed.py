"""Read the simulation and fill the plain dataclasses the UI, the audio, the lantern and the flight report take.

The UI, the audio and the content layer never import the sim (or each other);
this file is the one place that knows how a `World` maps onto `HudState`,
`AudioState`, `LanternInput` and the report's telemetry `Sample`, and how the
Be Fast clock's `ClockFace` maps onto `HudState` (`fill_clock`).
"""
from __future__ import annotations

import math

from game import config
from game.content import strings
from game.audio import AudioState
from game.content import LanternInput, Sample
from game.content.goals import ClockFace
from game.content.lantern import wick_fraction
from game.sim.world import World
from game.ui import HudState
from game.ui import style as ui_style

_TWO_PI = 2.0 * math.pi
TWR_SHOWN_MAX = 99.9          # the HUD has room for four characters


def _wrap(a: float) -> float:
    return (a + math.pi) % _TWO_PI - math.pi


def local_gravity(world: World) -> float:
    """Gravity in m/s^2 where the vessel is."""
    v = world.vessel
    r2 = v.x * v.x + v.y * v.y
    return v.body.mu / r2 if r2 > 0.0 else 0.0


def brake_decel(world: World) -> float | None:
    """m/s^2 the engines can slow a fall by at full throttle, or None if they cannot."""
    v = world.vessel
    if v.mass <= 0.0 or v.max_thrust <= 0.0 or v.stage_fuel <= 0.0:
        return None
    decel = v.max_thrust / v.mass - local_gravity(world)
    return decel if decel > 0.0 else None


def safe_landing_speed(world: World) -> float:
    """m/s the vessel can touch down at: more with legs, or under an open parachute (World._on_contact's rule)."""
    limit = config.SAFE_LANDING_SPEED if world.vessel.has_legs() else config.SAFE_LANDING_SPEED_NO_LEGS
    return max(limit, config.SAFE_LANDING_SPEED_CHUTE) if world.chute_open() else limit


def stage_fuel_fraction(world: World) -> float:
    """Fuel the running stage can still reach, 0..1 (falls back to all tanks for a craft with no stage tanks)."""
    v = world.vessel
    if v.stage_fuel_capacity > 0.0:
        return max(0.0, min(1.0, v.stage_fuel / v.stage_fuel_capacity))
    return v.fuel_fraction


def fill_hud(state: HudState, world: World, *, mission_time: float | None = None) -> HudState:
    """Write everything the HUD shows about the flight into `state` (hints and title are the scene's)."""
    v = world.vessel
    body = v.body
    situation = world.situation()
    grounded = v.landed or v.destroyed
    up = v.up_angle()
    speed = v.speed()

    state.body_name = body.name
    # burning above the air on a path that comes back down is climbing, not coasting
    state.situation = "flying" if situation == "suborbital" and v.thrust_now > 0.0 else situation
    # the air tag is news only while flying through the air (drag, no time warp): standing or resting on a
    # world with air it would read as a stray word beside "Landed"
    state.in_atmosphere = (not grounded and body.atmosphere_density0 > 0.0
                           and v.altitude_asl() < body.atmosphere_height)
    state.mission_time = mission_time
    state.altitude = max(0.0, v.altitude())
    state.speed = speed
    state.vertical_speed = v.vertical_speed()
    state.horizontal_speed = v.horizontal_speed()

    if grounded:
        state.apoapsis_alt = state.periapsis_alt = None
        state.time_to_ap = state.time_to_pe = None
    else:
        ap, pe = world.apsides()
        state.apoapsis_alt, state.periapsis_alt = ap, pe
        patches = world.predict()
        first = patches[0] if patches else None
        state.time_to_ap = first.time_to_ap if first is not None else None
        state.time_to_pe = first.time_to_pe if first is not None else None

    warp = world.warp
    state.warp_label = f"{int(warp)}x" if float(warp).is_integer() else f"{warp:g}x"
    state.warp_active = world.warp_index > 0

    state.fuel_frac = stage_fuel_fraction(world)
    state.throttle = v.input_throttle
    g = local_gravity(world)
    # far from a small moon gravity is nearly nothing and the ratio runs into the hundreds: cap what is shown
    state.twr = min(TWR_SHOWN_MAX, v.max_thrust / (v.mass * g)) if (v.mass > 0.0 and g > 0.0 and v.max_thrust > 0.0) else None
    state.delta_v = v.delta_v_left()
    state.sas_mode = v.sas_mode
    state.heading = _wrap(v.angle - up)
    state.prograde = _wrap(math.atan2(v.vy, v.vx) - up) if speed > 0.5 and not grounded else None

    # The landing aid: only when we really are coming down (a slightly sinking orbit is not a landing).
    # "escaping" is included because every direct arrival at a moon is on an open path, or one whose
    # high point is outside the moon's pull, all the way to the ground; the descent and altitude tests
    # keep the aid off while really leaving.
    state.landing_aid = (situation in ("flying", "suborbital", "escaping")
                         and state.vertical_speed < -ui_style.LANDING_AID_MIN_DESCENT
                         and state.altitude < ui_style.LANDING_AID_ALTITUDE)
    state.safe_landing_speed = safe_landing_speed(world)
    state.brake_decel = brake_decel(world)
    return state


def fill_clock(state: HudState, face: ClockFace | None) -> HudState:
    """Write the clock decal, the goal and the candle into `state` (None or an empty face hides them).

    Free flight passes `FlightReport.clock_face()`; a story passes its countdown's `Clock.face()`.
    """
    face = face if face is not None else ClockFace()
    state.clock_label = face.label
    state.clock_seconds = face.seconds
    state.clock_text = face.text
    state.clock_countdown = face.countdown
    state.clock_running = face.running
    state.clock_state = face.state
    state.goal_id = face.goal_id
    state.goal_name = face.goal_name
    state.goal_par = face.par
    state.goal_best = face.best
    state.goal_tier = face.tier
    state.goal_tier_name = strings.GOAL_TIER_NAMES[face.tier] if face.met and 0 <= face.tier <= 3 else ""
    state.goal_tier_open = face.tier_open
    state.goal_next_mark = face.next_mark
    state.goal_met = face.met
    state.candle = face.candle
    state.wick_height = wick_fraction(face.candle) if face.candle is not None else None
    return state


def audio_state(world: World, paused: bool = False) -> AudioState:
    """What the continuous sound layers need (the recipe from tools/audio_check.py)."""
    v = world.vessel
    body = v.body
    speed = v.speed()
    density = body.air_density(v.altitude_asl())
    has_air = body.atmosphere_density0 > 0.0
    ceiling = body.atmosphere_height if has_air else body.terrain_max
    clearance = None
    if not v.landed and not v.destroyed:
        patches = world.predict()
        if patches:
            clearance = patches[0].pe_alt - ceiling
    return AudioState.from_flight(
        throttle=0.0 if v.destroyed else v.throttle, air_density=density,
        dynamic_pressure=0.5 * density * speed * speed, speed=speed, altitude=max(0.0, v.altitude()),
        vertical_speed=v.vertical_speed(), landed=v.landed or v.destroyed, periapsis_clearance=clearance,
        warp=world.warp, paused=paused, clearance_scale=body.radius + ceiling,
    )


def lantern_input(world: World, candle: float | None = None) -> LanternInput:
    """What the flame instrument feels. `candle` is the Be Fast candle left (None: the plain flame)."""
    v = world.vessel
    forward, left = v.felt_acceleration()
    situation = world.situation()
    return LanternInput(
        felt_forward=forward, felt_left=left,
        altitude=max(0.0, v.altitude()), vertical_speed=v.vertical_speed(),
        brake_decel=brake_decel(world), safe_speed=safe_landing_speed(world),
        fuel_fraction=stage_fuel_fraction(world), spin=v.angular_velocity,
        grounded=v.landed or v.destroyed or situation == "landed",
        in_orbit=situation == "orbiting", candle=candle,
    )


def telemetry_sample(world: World) -> Sample:
    """One moment of the flight for the report's recorder (game/content/report.py)."""
    v = world.vessel
    body = v.body
    home = world.system.home
    if body is home:
        height_home = v.altitude()              # the same number the HUD's ALTITUDE shows
    else:
        t = world.time
        px, py = v.world_position(t)
        hx, hy = home.position_at(t)
        height_home = math.hypot(px - hx, py - hy) - home.radius
    return Sample(
        time=world.time, body_id=body.id, altitude=max(0.0, v.altitude()), height_home=max(0.0, height_home),
        speed=v.speed(), vertical_speed=v.vertical_speed(), horizontal_speed=v.horizontal_speed(),
        throttle=v.throttle, fuel=stage_fuel_fraction(world), tilt=v.tilt(), spin=v.angular_velocity,
        engine_ok=v.max_thrust > 0.0 and v.stage_fuel > 0.0,
        grounded=v.landed or v.in_contact,
    )
