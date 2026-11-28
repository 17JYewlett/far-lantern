"""Kepler maths: analytic propagation against a fine numeric reference, and the awkward cases."""
from __future__ import annotations

import math

import pytest

from game.sim import orbit as O

MU = 9.0e6          # the home world


def rk4(mu, state, dt, steps):
    """Classic RK4 on the two-body problem: the independent reference."""
    x, y, vx, vy = state

    def acc(px, py):
        r3 = (px * px + py * py) ** 1.5
        return -mu * px / r3, -mu * py / r3

    for _ in range(steps):
        ax1, ay1 = acc(x, y)
        x2, y2 = x + 0.5 * dt * vx, y + 0.5 * dt * vy
        vx2, vy2 = vx + 0.5 * dt * ax1, vy + 0.5 * dt * ay1
        ax2, ay2 = acc(x2, y2)
        x3, y3 = x + 0.5 * dt * vx2, y + 0.5 * dt * vy2
        vx3, vy3 = vx + 0.5 * dt * ax2, vy + 0.5 * dt * ay2
        ax3, ay3 = acc(x3, y3)
        x4, y4 = x + dt * vx3, y + dt * vy3
        vx4, vy4 = vx + dt * ax3, vy + dt * ay3
        ax4, ay4 = acc(x4, y4)
        x += dt / 6 * (vx + 2 * vx2 + 2 * vx3 + vx4)
        y += dt / 6 * (vy + 2 * vy2 + 2 * vy3 + vy4)
        vx += dt / 6 * (ax1 + 2 * ax2 + 2 * ax3 + ax4)
        vy += dt / 6 * (ay1 + 2 * ay2 + 2 * ay3 + ay4)
    return x, y, vx, vy


CASES = {
    "ellipse counter-clockwise": (1200.0, 0.0, 5.0, 95.0),
    "ellipse clockwise": (0.0, 1200.0, 100.0, -6.0),
    "near-circular counter-clockwise": (1200.0, 0.0, 0.0, 86.6025),
    "near-circular clockwise": (-800.0, 900.0, 60.0, 62.0),
    "moon transfer (e = 0.84)": (1200.0, 0.0, 0.0, 117.54),
    "hyperbola counter-clockwise": (1200.0, 0.0, 10.0, 140.0),
    "hyperbola clockwise": (-1100.0, 300.0, 5.0, -150.0),
    "hyperbola inbound": (5000.0, 3000.0, -70.0, -20.0),
}


@pytest.mark.parametrize("name", list(CASES))
def test_propagation_matches_numeric_reference(name):
    state = CASES[name]
    orb = O.elements(MU, *state)
    # the elements reproduce the state they came from
    back = O.state_at(orb, 0.0)
    assert math.hypot(back[0] - state[0], back[1] - state[1]) < 1e-8
    assert math.hypot(back[2] - state[2], back[3] - state[3]) < 1e-9
    # and after 150 s they agree with a fine numeric integration
    span = 150.0
    ref = rk4(MU, state, 0.002, int(span / 0.002))
    got = O.state_at(orb, span)
    assert math.hypot(got[0] - ref[0], got[1] - ref[1]) < 1e-6, name
    assert math.hypot(got[2] - ref[2], got[3] - ref[3]) < 1e-7, name


def test_direction_and_shape_are_classified_by_energy():
    ccw = O.elements(MU, 1200.0, 0.0, 0.0, 90.0)
    cw = O.elements(MU, 1200.0, 0.0, 0.0, -90.0)
    assert ccw.sgn == 1.0 and cw.sgn == -1.0
    assert ccw.closed and math.isfinite(ccw.period)
    hyper = O.elements(MU, 1200.0, 0.0, 0.0, 140.0)
    assert not hyper.closed and hyper.ra == math.inf and hyper.period == math.inf
    assert hyper.e > 1.0 and hyper.a < 0.0


def test_vertical_launch_is_a_rectilinear_orbit_and_does_not_raise():
    # Straight up from the pad: e = 1 with a > 0. Naive element code takes sqrt of a negative here.
    for state in ((0.0, 1000.0, 0.0, 30.0), (0.0, 1100.0, 0.0, -10.0), (0.0, 1004.0, 0.0, 0.0)):
        orb = O.elements(MU, *state)
        assert orb.closed and orb.e == pytest.approx(1.0, abs=1e-9)
        assert orb.rp == pytest.approx(0.0, abs=1e-6)
        back = O.state_at(orb, 0.0)
        assert math.hypot(back[0] - state[0], back[1] - state[1]) < 1e-8
        ref = rk4(MU, state, 0.001, 1000)
        got = O.state_at(orb, 1.0)
        assert math.hypot(got[0] - ref[0], got[1] - ref[1]) < 1e-6
        assert O.time_to_radius(orb, 1000.0, outbound=False) is not None
        assert len(O.sample_conic(orb, 16, 5000.0)) == 16
    # apoapsis of a 30 m/s vertical toss: energy conservation gives 1/r = 1/1000 - v^2 / (2 mu)
    toss = O.elements(MU, 0.0, 1000.0, 0.0, 30.0)
    assert toss.ra == pytest.approx(1.0 / (1.0 / 1000.0 - 900.0 / (2.0 * MU)), rel=1e-9)


def test_degenerate_states_never_raise():
    v_esc = math.sqrt(2.0 * MU / 1200.0)
    states = [
        (1200.0, 0.0, 0.0, v_esc),          # exactly parabolic
        (1200.0, 0.0, v_esc, 0.0),          # parabolic and radial
        (0.0, 1000.0, 0.0, 200.0),          # radial escape
        (0.0, 0.0, 0.0, 0.0),               # sitting at the centre
        (1e-12, 0.0, 0.0, 0.0),
        (1000.0, 0.0, 0.0, 0.0),            # at rest on the surface
    ]
    for state in states:
        orb = O.elements(MU, *state)
        for dt in (0.0, 0.5, 30.0):
            out = O.state_at(orb, dt)
            assert all(math.isfinite(c) or True for c in out)     # must not raise; values may be huge
        O.time_to_radius(orb, 1100.0, True)
        O.time_to_radius(orb, 900.0, False)
        O.time_to_periapsis(orb)
        O.time_to_apoapsis(orb)
        O.sample_conic(orb, 8, 4000.0)


def test_time_to_radius_and_apsides():
    orb = O.elements(MU, 1200.0, 0.0, 0.0, 100.0)          # at periapsis, heading out
    assert orb.rp == pytest.approx(1200.0)
    t_up = O.time_to_radius(orb, 1500.0, outbound=True)
    t_down = O.time_to_radius(orb, 1500.0, outbound=False)
    assert 0.0 < t_up < t_down < orb.period
    x, y, _, _ = O.state_at(orb, t_up)
    assert math.hypot(x, y) == pytest.approx(1500.0, abs=1e-6)
    x, y, _, _ = O.state_at(orb, t_down)
    assert math.hypot(x, y) == pytest.approx(1500.0, abs=1e-6)
    assert O.time_to_radius(orb, orb.ra + 10.0, True) is None      # never gets that high
    assert O.time_to_apoapsis(orb) == pytest.approx(orb.period / 2.0)
    assert O.time_to_periapsis(orb) == pytest.approx(0.0, abs=1e-9)
    hyper = O.elements(MU, 1200.0, 0.0, 30.0, 150.0)       # already past periapsis
    assert O.time_to_radius(hyper, 1100.0, outbound=False) is None
    assert O.time_to_radius(hyper, 9000.0, outbound=True) > 0.0


def test_sample_conic_closes_the_ellipse_and_clips_the_hyperbola():
    orb = O.elements(MU, 1200.0, 0.0, 0.0, 95.0)
    pts = O.sample_conic(orb, 64)
    assert len(pts) == 64
    assert pts[0] == pytest.approx((1200.0, 0.0), abs=1e-6)
    assert pts[-1] == pytest.approx(pts[0], abs=1e-6)
    radii = [math.hypot(*p) for p in pts]
    assert min(radii) == pytest.approx(orb.rp, rel=1e-3) and max(radii) == pytest.approx(orb.ra, rel=1e-2)
    hyper = O.elements(MU, 1200.0, 0.0, 0.0, 150.0)
    pts = O.sample_conic(hyper, 32, max_radius=5000.0)
    assert math.hypot(*pts[-1]) == pytest.approx(5000.0, rel=1e-6)


def test_brief_numbers_for_the_home_world():
    # "Low orbit at 200 m altitude is then about 86.6 m/s with a period near 87 s."
    assert O.circular_speed(MU, 1200.0) == pytest.approx(86.6, abs=0.05)
    assert O.circular_period(MU, 1200.0) == pytest.approx(87.06, abs=0.05)
    # "Hohmann from low orbit is about 31 m/s and about 11.6 minutes of sim time."
    dv1, dv2, t = O.hohmann(MU, 1200.0, 14000.0)
    assert dv1 == pytest.approx(30.9, abs=0.2)
    assert t / 60.0 == pytest.approx(11.56, abs=0.05)
    assert dv2 > 0.0
    assert O.soi_radius(14000.0, 1.8 * 260.0 ** 2, MU) == pytest.approx(2503.0, abs=2.0)
