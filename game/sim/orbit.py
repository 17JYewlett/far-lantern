"""Two-body orbit maths in 2D: elements, analytic propagation, event times.

Everything here is closed-form (plus one Newton solve of Kepler's equation), so
a state can be advanced by any amount of time with no accumulated error. That
is what makes rails warp exact and the trajectory line free.

Conventions
    * state (x, y, vx, vy) is relative to the attracting body, +y up
    * `w` is the world angle of the periapsis direction
    * `sgn` is +1 for counter-clockwise motion, -1 for clockwise
    * the "anomaly" u is the eccentric anomaly E for ellipses and the
      hyperbolic anomaly H for hyperbolas; it grows with time in both cases

Gotchas that are handled (see docs/PHYSICS.md):
    * a vertical launch is a rectilinear orbit (e = 1 with a > 0); ellipse or
      hyperbola is decided by the sign of the energy, never by e
    * near-parabolic energy is nudged away from zero so `a` stays finite
    * near-circular orbits use the true anomaly (well conditioned when e -> 0),
      eccentric ones use (r, r.v) (well conditioned when e -> 1)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

TWO_PI = 2.0 * math.pi

_ENERGY_FLOOR = 1e-9      # |energy| is kept above this fraction of mu / r
_TRUE_ANOMALY_BELOW_E = 0.3


@dataclass(slots=True)
class Orbit:
    """Kepler elements of one conic, valid at the instant they were computed (dt = 0)."""

    mu: float
    a: float          # semi-major axis; negative for a hyperbola
    e: float          # eccentricity
    w: float          # world angle of periapsis
    sgn: float        # +1 counter-clockwise, -1 clockwise
    m0: float         # mean anomaly at dt = 0
    n: float          # mean motion, rad/s (always > 0)
    p: float          # semi-latus rectum
    b: float          # semi-minor axis (>= 0); sqrt(|a| p)
    energy: float     # specific orbital energy

    @property
    def closed(self) -> bool:
        return self.energy < 0.0

    @property
    def period(self) -> float:
        """Orbital period in seconds (math.inf for a hyperbola)."""
        return TWO_PI / self.n if self.energy < 0.0 else math.inf

    @property
    def rp(self) -> float:
        """Periapsis radius."""
        return self.p / (1.0 + self.e) if self.p > 0.0 else 0.0

    @property
    def ra(self) -> float:
        """Apoapsis radius (math.inf for a hyperbola)."""
        if self.energy >= 0.0:
            return math.inf
        return 2.0 * self.a - self.rp


# ------------------------------------------------------------------ elements
def elements(mu: float, x: float, y: float, vx: float, vy: float) -> Orbit:
    """Kepler elements from a state vector. Never raises for a finite state."""
    r = math.hypot(x, y)
    if r < 1e-9:
        x, y, r = 1e-9, 0.0, 1e-9
    v2 = vx * vx + vy * vy
    h = x * vy - y * vx
    rv = x * vx + y * vy
    energy = 0.5 * v2 - mu / r
    floor = _ENERGY_FLOOR * mu / r
    if abs(energy) < floor:
        energy = -floor if energy <= 0.0 else floor
    a = -mu / (2.0 * energy)
    p = h * h / mu
    k = v2 - mu / r
    ex = (k * x - rv * vx) / mu
    ey = (k * y - rv * vy) / mu
    e_vec = math.hypot(ex, ey)
    sgn = 1.0 if h >= 0.0 else -1.0
    theta = math.atan2(y, x)

    if energy < 0.0:
        n = math.sqrt(mu / (a * a * a))
        b = math.sqrt(max(0.0, a * p))
        if e_vec < _TRUE_ANOMALY_BELOW_E:
            e = e_vec
            w = math.atan2(ey, ex) if e > 1e-11 else theta
            nu = sgn * (theta - w)
            big_e = 2.0 * math.atan2(math.sqrt(1.0 - e) * math.sin(0.5 * nu),
                                     math.sqrt(1.0 + e) * math.cos(0.5 * nu))
            m0 = big_e - e * math.sin(big_e)
        else:
            se = rv / math.sqrt(mu * a)       # e sin E
            ce = 1.0 - r / a                  # e cos E
            e = math.hypot(se, ce)
            w = math.atan2(ey, ex)
            big_e = math.atan2(se, ce)
            m0 = big_e - se
        return Orbit(mu, a, e, w, sgn, m0, n, p, b, energy)

    aa = -a
    n = math.sqrt(mu / (aa * aa * aa))
    b = math.sqrt(max(0.0, aa * p))
    sh_e = rv / math.sqrt(mu * aa)            # e sinh H
    e = math.sqrt(1.0 + p / aa)               # sum of positives: well conditioned at any distance
    w = math.atan2(ey, ex) if e_vec > 1e-11 else theta
    big_h = math.asinh(sh_e / e)
    m0 = sh_e - big_h
    return Orbit(mu, a, e, w, sgn, m0, n, p, b, energy)


# -------------------------------------------------------------- Kepler solve
def _solve_ellipse(m: float, e: float) -> float:
    """Eccentric anomaly for a mean anomaly in [-pi, pi]. Monotone Newton, always converges."""
    if e < 0.7:
        big_e = m + e * math.sin(m)
    else:
        # f(E) = E - e sin E - M is convex on [0, pi]; starting at the far end
        # Newton walks down monotonically and cannot overshoot.
        big_e = math.pi if m >= 0.0 else -math.pi
    for _ in range(60):
        f = big_e - e * math.sin(big_e) - m
        fp = 1.0 - e * math.cos(big_e)
        if fp < 1e-14:
            break
        d = f / fp
        big_e -= d
        if abs(d) < 1e-14:
            break
    return big_e


def _solve_hyperbola(m: float, e: float) -> float:
    """Hyperbolic anomaly H with e sinh H - H = M. Monotone Newton from an upper bound."""
    if m == 0.0:
        return 0.0
    am = abs(m)
    # e sinh H - H >= (e - 0.5) sinh H once H >= 2.2, and >= (e - 1) sinh H always.
    hi = max(2.2, math.asinh(am / (e - 0.5)))
    if e > 1.0 + 1e-12:
        hi = min(hi, math.asinh(am / (e - 1.0)))
    big_h = hi
    for _ in range(80):
        f = e * math.sinh(big_h) - big_h - am
        fp = e * math.cosh(big_h) - 1.0
        if fp < 1e-14:
            break
        d = f / fp
        big_h -= d
        if abs(d) < 1e-14:
            break
    return big_h if m > 0.0 else -big_h


def anomaly_at(orb: Orbit, dt: float) -> float:
    """Eccentric (ellipse) or hyperbolic (hyperbola) anomaly after dt seconds.

    For an ellipse the result is unwrapped: it keeps growing past 2 pi so that
    it is monotone in dt (useful for sampling "from now, forward").
    """
    m = orb.m0 + orb.n * dt
    if orb.energy < 0.0:
        turns = math.floor((m + math.pi) / TWO_PI)
        return _solve_ellipse(m - turns * TWO_PI, orb.e) + turns * TWO_PI
    return _solve_hyperbola(m, orb.e)


def time_at_anomaly(orb: Orbit, u: float) -> float:
    """Seconds from dt = 0 until the anomaly equals u (Kepler's equation, no solve needed)."""
    if orb.energy < 0.0:
        return (u - orb.e * math.sin(u) - orb.m0) / orb.n
    return (orb.e * math.sinh(u) - u - orb.m0) / orb.n


def state_at_anomaly(orb: Orbit, u: float) -> tuple[float, float, float, float]:
    """State vector (x, y, vx, vy) at an anomaly value."""
    a, e, b = orb.a, orb.e, orb.b
    if orb.energy < 0.0:
        cu, su = math.cos(u), math.sin(u)
        px = a * (cu - e)
        py = b * su
        r = a * (1.0 - e * cu)
        k = math.sqrt(orb.mu * a) / r if r > 1e-12 else 0.0
        pvx = -k * su
        pvy = k * (b / a) * cu
    else:
        aa = -a
        cu, su = math.cosh(u), math.sinh(u)
        px = aa * (e - cu)
        py = b * su
        r = aa * (e * cu - 1.0)
        k = math.sqrt(orb.mu * aa) / r if r > 1e-12 else 0.0
        pvx = -k * su
        pvy = k * (b / aa) * cu
    py *= orb.sgn
    pvy *= orb.sgn
    c, s = math.cos(orb.w), math.sin(orb.w)
    return (c * px - s * py, s * px + c * py, c * pvx - s * pvy, s * pvx + c * pvy)


def state_at(orb: Orbit, dt: float) -> tuple[float, float, float, float]:
    """State vector after dt seconds of unpowered flight. Exact for any dt."""
    return state_at_anomaly(orb, anomaly_at(orb, dt))


def radius_at_anomaly(orb: Orbit, u: float) -> float:
    if orb.energy < 0.0:
        return orb.a * (1.0 - orb.e * math.cos(u))
    return -orb.a * (orb.e * math.cosh(u) - 1.0)


# --------------------------------------------------------------- event times
def anomaly_at_radius(orb: Orbit, radius: float) -> float | None:
    """The positive (outbound) anomaly at which the orbit is at `radius`, or None if it never is."""
    if orb.e < 1e-12:
        return None
    if orb.energy < 0.0:
        c = (1.0 - radius / orb.a) / orb.e
        if c > 1.0 or c < -1.0:
            return None
        return math.acos(c)
    c = (1.0 - radius / orb.a) / orb.e     # a < 0, so this is (1 + r/|a|) / e
    if c < 1.0:
        return None
    return math.acosh(c)


def time_to_radius(orb: Orbit, radius: float, outbound: bool) -> float | None:
    """Seconds until the next crossing of `radius` going outward or inward.

    Returns None if the orbit never crosses that radius in that direction (or,
    for a hyperbola, if the crossing is already in the past).
    """
    u = anomaly_at_radius(orb, radius)
    if u is None:
        return None
    if not outbound:
        u = -u
    if orb.energy < 0.0:
        m_t = u - orb.e * math.sin(u)
        dm = (m_t - orb.m0) % TWO_PI
        return dm / orb.n
    m_t = orb.e * math.sinh(u) - u
    dt = (m_t - orb.m0) / orb.n
    return dt if dt >= 0.0 else None


def time_to_periapsis(orb: Orbit) -> float | None:
    """Seconds until the next periapsis (None for a hyperbola that has already passed it)."""
    if orb.energy < 0.0:
        return ((-orb.m0) % TWO_PI) / orb.n
    dt = -orb.m0 / orb.n
    return dt if dt >= 0.0 else None


def time_to_apoapsis(orb: Orbit) -> float | None:
    """Seconds until the next apoapsis (None for a hyperbola)."""
    if orb.energy >= 0.0:
        return None
    return ((math.pi - orb.m0) % TWO_PI) / orb.n


# ------------------------------------------------------------------ sampling
def sample_anomalies(orb: Orbit, u0: float, u1: float, count: int
                     ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Sample the conic uniformly in anomaly from u0 to u1.

    Returns (x, y, t, r) arrays: positions relative to the body, seconds from
    dt = 0, and radii. Because time comes straight out of Kepler's equation no
    solve is needed, which is what makes the encounter search cheap.
    """
    u = np.linspace(u0, u1, count)
    a, e, b = orb.a, orb.e, orb.b
    if orb.energy < 0.0:
        cu, su = np.cos(u), np.sin(u)
        px = a * (cu - e)
        t = (u - e * su - orb.m0) / orb.n
        r = a * (1.0 - e * cu)
    else:
        aa = -a
        cu, su = np.cosh(u), np.sinh(u)
        px = aa * (e - cu)
        t = (e * su - u - orb.m0) / orb.n
        r = aa * (e * cu - 1.0)
    py = (orb.sgn * b) * su
    c, s = math.cos(orb.w), math.sin(orb.w)
    return (c * px - s * py, s * px + c * py, t, r)


def sample_conic(orb: Orbit, count: int = 128, max_radius: float = math.inf) -> list[tuple[float, float]]:
    """Points along the conic starting at the current position.

    An ellipse gives one full lap. A hyperbola (or an ellipse that reaches past
    `max_radius`) is drawn out to `max_radius`.
    """
    u0 = anomaly_at(orb, 0.0)
    u1 = u0 + TWO_PI if orb.energy < 0.0 else None
    if math.isfinite(max_radius):
        ux = anomaly_at_radius(orb, max_radius)
        if ux is not None and ux > u0:
            u1 = ux
    if u1 is None:
        u1 = max(u0 + 1.0, 4.0)
    x, y, _, _ = sample_anomalies(orb, u0, u1, count)
    return list(zip(x.tolist(), y.tolist()))


# ----------------------------------------------------------- handy formulas
def circular_speed(mu: float, r: float) -> float:
    return math.sqrt(mu / r)


def circular_period(mu: float, r: float) -> float:
    return TWO_PI * math.sqrt(r * r * r / mu)


def soi_radius(orbit_radius: float, mu: float, mu_parent: float) -> float:
    """Sphere of influence of a body orbiting at `orbit_radius` (Laplace's formula)."""
    return orbit_radius * (mu / mu_parent) ** 0.4


def hohmann(mu: float, r1: float, r2: float) -> tuple[float, float, float]:
    """(departure delta-v, arrival delta-v, flight time) between two circular orbits."""
    at = 0.5 * (r1 + r2)
    v1 = math.sqrt(mu / r1)
    v2 = math.sqrt(mu / r2)
    vp = math.sqrt(mu * (2.0 / r1 - 1.0 / at))
    va = math.sqrt(mu * (2.0 / r2 - 1.0 / at))
    return (abs(vp - v1), abs(v2 - va), math.pi * math.sqrt(at ** 3 / mu))


def capture_delta_v(mu: float, v_inf: float, r_periapsis: float) -> float:
    """Burn needed at periapsis to drop from a flyby (excess speed v_inf) into a circular orbit."""
    return math.sqrt(v_inf * v_inf + 2.0 * mu / r_periapsis) - math.sqrt(mu / r_periapsis)


def wrap_angle(a: float) -> float:
    """Wrap an angle to (-pi, pi]."""
    a = (a + math.pi) % TWO_PI - math.pi
    return a if a != -math.pi else math.pi
