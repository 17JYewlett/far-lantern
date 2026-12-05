"""What Warm Ground's descent lander does in the hold as Marmalade wakes (eruption_flight.EruptionFlight.clock_out).

The pilot's hands are off through the hold, so the game flies it, as Lark says:

    needs_pull_up(world)    airborne on a path that dips under the low orbit: it pulls up ...
    PullUp(world)           ... the scene's autopilot: the nose up, a steady climb, then a lean along its orbit;
                            PullUp.can_climb(world, hold) says whether its tank keeps it up through the hold
    on_the_ground(world)    touching the ground or standing on it: it stays put ...
    stay_put(scene)         ... the engine cut and the steering help on STAY_PUT_STEERING

eruption_flight imports these and keeps their names (eruption_flight.PullUp, stay_put, ...).
"""
from __future__ import annotations

import math

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
# The pull-up: the clock out in a loud flight while the lander is airborne and its path dips under the low orbit.
# The pilot's hands are off in the hold, so it pulls up by itself, as Lark asks ("Pull up, pilot"). Measured
# 2026-12-01 through the real scene (scratch probe): from 3 to 40 m above the ground, sinking 1 to 6 m/s,
# sliding 0 or 4 m/s either way, with the descent's whole tank (12 %) and with 3 % (12 m/s): no touchdown, no lost
# part, no crash in the hold (two 3 % starts get the short hold). With 2 % two starts in 45, and with 1 % (4 m/s)
# twelve, cannot be saved: they set down inside the short hold, softly and upright, nothing lost.
PULL_UP_CLIMB_MS = 5.0         # it climbs at this (vertical m/s). On Io's 1 m/s^2 that coasts on up for 10 s more if
                               # the tank runs dry, so once climbing it stays up through any hold
PULL_UP_GAIN = 3.0             # 1/s: how hard the throttle closes the gap to that climb
PULL_UP_LEAN_FROM_M = 10.0     # climbing, this high above the ground: the nose leans the way it was going round ...
PULL_UP_LEAN_PER_M = 1.5       # ... this many degrees a metre higher ...
PULL_UP_LEAN_DEG = 25.0        # ... at most: it climbs away along its orbit
PULL_UP_TILT_MIN = 0.3         # the nose further from straight up than this (cosine): no throttle until it turns
PULL_UP_MARGIN_MS = 1.0        # the long hold when its delta-v covers its fall, a climb that coasts on past the hold,
                               # and this; else the hold is the director's OUT_HOLD_S (3.5 s): it climbs all the same
                               # while the tank lasts and coasts on up (hovering instead kept it up for less time)
PULL_UP_DRIFT_COST = 0.5       # ... and this much a m/s of sideways drift (its nose starts along its retrograde, so the
                               # first of the burn goes sideways: 1 % of a tank, 4 m/s sideways, ran dry and set down)
STAY_PUT_STEERING = "up"       # the clock out with the lander on the ground: its steering help (the nose straight up;
                               # on its legs the sim lets go, so it settles onto them). RETRO, as the descent flies,
                               # turned it nose-down on a bounce: 4 % of throttle at the touch cartwheeled it twice


def on_the_ground(world) -> bool:
    """Is the lander, in one piece, touching the ground or standing on it (where a Trigger with airborne=False
    plays: Lark's "Stay put, pilot. Engine off.")?"""
    v = world.vessel
    return not v.destroyed and (v.landed or v.in_contact)


def stay_put(scene) -> None:
    """Lark's "Stay put, pilot. Engine off." for a lander on the ground as she wakes: the engine cut (the pilot's
    hands are off through the hold, so it stays cut) and the steering help on STAY_PUT_STEERING, so a leg's
    bounce turns the nose up, never over: it stands where it touched down until the cut. A landing autopilot
    (a scripted run's) lets go too."""
    world = scene.world
    v = world.vessel
    scene.autopilot = None
    scene.throttle = 0.0
    v.input_throttle = 0.0
    v.sas_mode = STAY_PUT_STEERING
    world.set_warp(0)


def needs_pull_up(world) -> bool:
    """Is the lander airborne (off the ground, in one piece) on a path that dips under its world's low orbit
    (falling toward the ground, or on its way down)? One standing on the ground, in its orbit or leaving the
    world's pull is left as it is."""
    v = world.vessel
    if v.destroyed or v.landed or v.in_contact:
        return False
    o = world.orbit()
    return bool(o.closed) and o.rp - v.body.radius < v.body.low_orbit_altitude


class PullUp:
    """The lander's own pull-up, flown through the vessel's inputs like the sim's autopilots (game/sim/autopilot.py):
    the nose straight up and the throttle holding a steady climb (PULL_UP_CLIMB_MS), then, high enough, a lean
    the way it was going round, so it climbs away along its orbit. A tank that runs dry first leaves it coasting
    on up, or falling back (can_climb says which, for the hold). `done` once it is wrecked (failed) or dry."""

    def __init__(self, world) -> None:
        self.world = world
        self.done = False
        self.failed = False
        self.sign = 1.0 if world.vessel.tangential_speed() >= 0.0 else -1.0

    @staticmethod
    def can_climb(world, hold: float) -> bool:
        """Can its tank stop the fall and keep it off the ground for `hold` seconds? Its delta-v must cover the
        fall, a climb that coasts on (Io's pull) until the hold is over, from this high, and PULL_UP_MARGIN_MS."""
        v = world.vessel
        r = v.radius()
        g = v.body.mu / (r * r) if r > 0.0 else 0.0
        t = max(hold, 1e-6)
        stay = max(0.0, 0.5 * g * t - max(0.0, v.altitude()) / t)
        drift = PULL_UP_DRIFT_COST * abs(v.tangential_speed())     # (the nose starts along its retrograde)
        need = max(0.0, -v.vertical_speed()) + stay + drift + PULL_UP_MARGIN_MS
        return v.delta_v_left() >= need

    def update(self, dt: float) -> None:
        if self.done:
            return
        v = self.world.vessel
        if v.destroyed:
            v.input_throttle = 0.0
            self.done = self.failed = True
            return
        up = v.up_angle()
        vs = v.vertical_speed()
        h = v.altitude()
        lean = 0.0
        if vs >= 0.5 * PULL_UP_CLIMB_MS and h > PULL_UP_LEAN_FROM_M:
            lean = math.radians(min(PULL_UP_LEAN_DEG, PULL_UP_LEAN_PER_M * (h - PULL_UP_LEAN_FROM_M)))
        v.sas_mode = "hold"
        v.hold_angle = up + self.sign * lean
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        upward = math.cos(math.remainder(v.angle - up, 2.0 * math.pi))
        if accel <= 0.0 or v.delta_v_left() <= 0.0:
            v.input_throttle = 0.0
            self.done = True                          # dry: it coasts on (up, once it is climbing)
            return
        if upward < PULL_UP_TILT_MIN:
            v.input_throttle = 0.0                    # turn the nose first: thrust now would push it sideways
            return
        r = v.radius()
        g = v.body.mu / (r * r)
        want = g + PULL_UP_GAIN * (PULL_UP_CLIMB_MS - vs)
        v.input_throttle = max(0.0, min(1.0, want / (accel * upward)))
