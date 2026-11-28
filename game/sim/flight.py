"""One fixed physics step for a vessel: engines, steering, air, gravity, ground.

Integrator: semi-implicit (symplectic) Euler at config.PHYSICS_DT.

    1. burn fuel, sum thrust, drag and control torque
    2. v += a dt, omega += alpha dt
    3. ground contact impulses (contact.py)
    4. x += v dt, angle += omega dt

The step is never scaled for time warp. Low warp runs more steps; high warp
leaves this file entirely and uses the analytic orbit (world.py, orbit.py).

Hot loop: plain floats and `math`, no numpy, no allocation beyond a few tuples.
"""
from __future__ import annotations

import math

from game import config

from . import contact
from .contact import ContactResult
from .vessel import Vessel

FELT_SMOOTHING = 0.06          # seconds; felt acceleration is low-passed so contact impulses do not spike
MASS_REFRESH_FRACTION = 0.002  # recompute centre of mass after burning this fraction of the vessel's mass
LIFTOFF_THRUST_RATIO = 1.0     # a landed vessel is released when thrust exceeds this many weights
PROGRADE_MIN_SPEED = 0.5       # m/s below which prograde/retrograde SAS just holds the heading

_TWO_PI = 2.0 * math.pi


def _wrap(a: float) -> float:
    return (a + math.pi) % _TWO_PI - math.pi


# ------------------------------------------------------------------ engines
def run_engines(v: Vessel, dt: float) -> float:
    """Ease the throttle, burn propellant and set each engine's power. Returns kg burned."""
    want = 0.0 if v.destroyed else min(1.0, max(0.0, v.input_throttle))
    cmd = v.throttle_command
    slew = config.SIM_THROTTLE_SLEW * dt
    if want > cmd + slew:
        cmd += slew
    elif want < cmd - slew:
        cmd -= slew
    else:
        cmd = want
    v.throttle_command = cmd
    if want > 0.0:
        v.boosters_lit = True

    fuel = v.part_fuel
    total = 0.0
    burned = 0.0
    liquid_wanted = False
    liquid_fed = False
    for e in v._engines:
        if e.throttleable:
            if cmd <= 0.0:
                e.power = 0.0
                continue
            liquid_wanted = True
            need = e.thrust * cmd / e.exhaust_velocity * dt
            left = need
            # Lowest row first; tanks side by side (same gy, e.tanks is sorted by it) drain together,
            # so a mirrored rocket stays balanced as it empties.
            tanks = e.tanks
            n = len(tanks)
            i = 0
            while i < n and left > 0.0:
                j = i + 1
                while j < n and tanks[j][1] == tanks[i][1]:
                    j += 1
                if j == i + 1:                          # the only tank on its row
                    k = tanks[i]
                    have = fuel[k]
                    if have >= left:
                        fuel[k] = have - left
                        left = 0.0
                    elif have > 0.0:
                        fuel[k] = 0.0
                        left -= have
                else:                                   # equal shares; a tank that runs short passes the rest on
                    for _ in range(j - i):
                        live = [k for k in tanks[i:j] if fuel[k] > 0.0]
                        if not live:
                            break
                        share = left / len(live)
                        took = 0.0
                        short = False
                        for k in live:
                            have = fuel[k]
                            if have > share:
                                fuel[k] = have - share
                                took += share
                            else:
                                fuel[k] = 0.0
                                took += have
                                short = True
                        if not short:
                            left = 0.0
                            break
                        left = left - took if left > took else 0.0
                i = j
            got = need - left
            if got > 0.0:
                liquid_fed = True
                e.power = cmd * got / need
                burned += got
                v.fuel -= got
                v.stage_fuel -= got
                total += e.thrust * e.power
            else:
                e.power = 0.0
        else:
            have = fuel.get(e.key, 0.0)
            if have <= 0.0:
                e.power = 0.0
                if v.boosters_lit:
                    v._empty_boosters.append(e.index)
                continue
            if not v.boosters_lit:
                e.power = 0.0
                continue
            need = e.thrust / e.exhaust_velocity * dt
            got = have if have < need else need
            fuel[e.key] = have - got
            e.power = got / need
            burned += got
            v.booster_fuel -= got
            total += e.thrust * e.power
    v.thrust_now = total
    v.throttle = total / v._max_thrust if v._max_thrust > 0.0 else 0.0
    if liquid_wanted and not liquid_fed and cmd > 0.01:
        v._fuel_out = True
    if burned > 0.0:
        v.mass -= burned
        v._mass_dirty += burned
        if v.fuel < 0.0:
            v.fuel = 0.0
        if v.stage_fuel < 0.0:
            v.stage_fuel = 0.0
        if v._mass_dirty > MASS_REFRESH_FRACTION * v.mass:
            v.refresh_mass(shift=True)
    return burned


# ---------------------------------------------------------------------- SAS
def sas_target(v: Vessel, alpha_brake: float) -> tuple[float, float] | None:
    """(target heading, how fast that target itself turns) for the current SAS mode, or None for "off"."""
    mode = v.sas_mode
    if mode == "off":
        return None
    x, y = v.x, v.y
    if mode == "up":
        r2 = x * x + y * y
        return (math.atan2(y, x), (x * v.vy - y * v.vx) / r2 if r2 > 0.0 else 0.0)
    if mode == "prograde" or mode == "retrograde":
        sp2 = v.vx * v.vx + v.vy * v.vy
        if sp2 > PROGRADE_MIN_SPEED * PROGRADE_MIN_SPEED:
            r = math.hypot(x, y)
            # how fast gravity bends the velocity vector
            rate = v.body.mu * (x * v.vy - y * v.vx) / (r * r * r * sp2)
            ang = math.atan2(v.vy, v.vx)
            if mode == "retrograde":
                ang += math.pi
            v._hold_angle = None
            return (ang, rate)
    # "hold", or too slow for prograde to mean anything
    if v._hold_angle is None:
        w = v.angular_velocity
        # aim at the heading where the current spin can be stopped, so releasing the stick never bounces back
        v._hold_angle = v.angle + (w * abs(w) / (2.0 * alpha_brake) if alpha_brake > 0.0 else 0.0)
        v._hold_exact = True
    return (v._hold_angle, 0.0)


def control_command(v: Vessel, torque_max: float) -> float:
    """Steering command in -1..1 (positive = counter-clockwise) from the player or from SAS.

    SAS follows a braking curve: the turn rate it asks for is never more than
    it can stop in the distance left, so it does not overshoot or oscillate
    however little torque the craft has. Close to the target it becomes a
    critically damped spring.
    """
    if torque_max <= 0.0:
        return 0.0
    alpha = torque_max / v.inertia
    steer = v.input_steer
    if steer > 0.01 or steer < -0.01:
        v._hold_angle = None
        if steer > 1.0:
            steer = 1.0
        elif steer < -1.0:
            steer = -1.0
        # light craft are not allowed to be twitchy, and nothing is spun up faster than the rate cap
        if alpha > config.SIM_STEER_MAX_ACCEL and not v.in_contact:      # on the ground it needs all it has
            steer *= config.SIM_STEER_MAX_ACCEL / alpha
        along = v.angular_velocity if steer > 0.0 else -v.angular_velocity
        headroom = (config.SIM_STEER_MAX_RATE - along) / (0.25 * config.SIM_STEER_MAX_RATE)
        if headroom < 1.0:
            steer *= headroom if headroom > -1.0 else -1.0
        return steer
    alpha_brake = alpha * config.SIM_SAS_BRAKE
    target = sas_target(v, alpha_brake)
    if target is None:
        return 0.0
    err = target[0] - v.angle
    if not v._hold_exact or v.sas_mode != "hold":
        err = _wrap(err)
    mag = abs(err)
    w_des = config.SIM_SAS_GAIN * mag
    w_cap = math.sqrt(2.0 * alpha_brake * mag)
    if w_cap < w_des:
        w_des = w_cap
    if err < 0.0:
        w_des = -w_des
    u = (w_des + target[1] - v.angular_velocity) * config.SIM_SAS_DAMPING / alpha
    return 1.0 if u > 1.0 else (-1.0 if u < -1.0 else u)


# --------------------------------------------------------------------- step
def advance(v: Vessel, dt: float) -> ContactResult | None:
    """Advance a vessel by one fixed step. Returns the ground contact report, if it touched."""
    body = v.body
    run_engines(v, dt)

    x, y = v.x, v.y
    r2 = x * x + y * y
    r = math.sqrt(r2)
    g_acc = body.mu / r2
    mass = v.mass
    k_felt = dt / FELT_SMOOTHING

    if v.landed:
        wiggle = False
        if v.input_steer > 0.01 or v.input_steer < -0.01:
            # lying on its side, the player may use the gyro to try to roll back onto the legs
            wiggle = abs(_wrap(v.angle - math.atan2(y, x))) > math.radians(config.SIM_RIGHTING_TILT_DEG)
        if v.thrust_now <= mass * g_acc * LIFTOFF_THRUST_RATIO and not wiggle:
            # Pinned to the ground: nothing moves. The pilot feels the ground pushing up.
            v._felt_x += (g_acc * x / r - v._felt_x) * k_felt
            v._felt_y += (g_acc * y / r - v._felt_y) * k_felt
            v.air_density = body.air_density(r - body.radius)
            v.dynamic_pressure = 0.0
            return None
        v.landed = False
        v.lifted_off = not wiggle
        v._hold_angle = None        # lifting off: SAS "hold" keeps whatever heading it left the ground with

    ca, sa = math.cos(v.angle), math.sin(v.angle)
    cell = config.CELL_M
    cgx, cgy = v._com_gx, v._com_gy
    inertia = v.inertia
    w = v.angular_velocity

    # ---- control authority and command ---------------------------------------
    gimbal_max = 0.0
    for e in v._engines:
        if e.power > 0.0 and e.gimbal > 0.0:
            gimbal_max += e.thrust * e.power * math.sin(e.gimbal) * abs(e.nozzle_gy - cgy) * cell
    torque_max = v._reaction_torque + gimbal_max
    floor = inertia * config.SIM_SAS_MIN_ACCEL
    if torque_max < floor:
        torque_max = floor
    u = control_command(v, torque_max)
    hands_off = -0.01 <= v.input_steer <= 0.01
    if (v.in_contact and v.thrust_now <= mass * g_acc and hands_off) or (v.hanging and hands_off and v.sas_mode == "hold"):
        # Standing on the ground: SAS lets go so the craft can settle onto its feet instead of
        # balancing on one leg against the slope. Hanging under an open canopy, "hold" lets go
        # too, so the canopy can swing the nose up (the other modes still do what they say).
        u = 0.0
        v._hold_angle = None

    # ---- thrust ----------------------------------------------------------------
    f_fwd = 0.0            # force along the nose
    f_right = 0.0          # force toward the right of the nose
    torque = u * (torque_max - gimbal_max)      # reaction wheel (plus the ease assist)
    for e in v._engines:
        p = e.power
        if p <= 0.0:
            continue
        t = e.thrust * p
        rr = (e.nozzle_gx - cgx) * cell
        ff = (e.nozzle_gy - cgy) * cell
        if e.gimbal > 0.0 and u != 0.0:
            d = u * e.gimbal if ff <= 0.0 else -u * e.gimbal
            tf = t * math.cos(d)
            tr = t * math.sin(d)
        else:
            tf = t
            tr = 0.0
        f_fwd += tf
        f_right += tr
        torque += rr * tf - ff * tr
    # pushes from outside the engines: an open canopy, the escape motor, a leaking joint (features.py)
    f_fwd += v.ext_fwd
    f_right += v.ext_right
    torque += v.ext_torque

    # ---- air -------------------------------------------------------------------
    alt = r - body.radius
    rho = body.air_density(alt) if alt < body.atmosphere_height else 0.0
    v.air_density = rho
    if rho > 0.0:
        vf = v.vx * ca + v.vy * sa             # speed along the nose
        vr = v.vx * sa - v.vy * ca             # speed toward the right
        half_rho = 0.5 * rho
        spin_area = 0.0
        for cx, cy, cda_f, cda_a, a_lat in v._aero:
            rr = (cx - cgx) * cell
            ff = (cy - cgy) * cell
            uf = vf + w * rr                   # this part's own velocity, including the spin
            ur = vr - w * ff
            k = half_rho * math.sqrt(uf * uf + ur * ur)
            df = -k * (cda_f if uf > 0.0 else cda_a) * uf
            dr = -k * a_lat * ur
            f_fwd += df
            f_right += dr
            torque += rr * df - ff * dr
            spin_area += a_lat * ff * ff
        torque -= config.SIM_AERO_SPIN_DAMPING * rho * spin_area * w
        v.dynamic_pressure = half_rho * (v.vx * v.vx + v.vy * v.vy)
    else:
        v.dynamic_pressure = 0.0

    # ---- integrate velocities ------------------------------------------------------
    ax = (f_fwd * ca + f_right * sa) / mass
    ay = (f_fwd * sa - f_right * ca) / mass
    gk = -g_acc / r
    v.vx += (gk * x + ax) * dt
    v.vy += (gk * y + ay) * dt
    v.angular_velocity = w + torque / inertia * dt

    # ---- ground ----------------------------------------------------------------------
    result: ContactResult | None = None
    if body.landable and r - v._bound_radius < body.radius + body.terrain_max + 0.05:
        result = contact.resolve(v)
        if result is not None and not result.fatal:
            ax += result.impulse_x / (mass * dt)
            ay += result.impulse_y / (mass * dt)

    # ---- integrate positions ---------------------------------------------------------
    v.x += v.vx * dt
    v.y += v.vy * dt
    v.angle += v.angular_velocity * dt

    v._felt_x += (ax - v._felt_x) * k_felt
    v._felt_y += (ay - v._felt_y) * k_felt
    return result
