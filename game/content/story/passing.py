"""A landing step's site gone by in orbit: the rule behind the tracker's "passed" moment (quests.py). Pure, no pygame.

A lander going round its world with the engine off and its low point clear of
the ground (still in orbit, not on its way down) that leaves the landing
step's site more than the step's radius behind cannot come down there on this
pass: the next pass is a whole lap away (Io's 40 m orbit takes 110 s, most of
ERUPTION IN 03:00; Mars's 144 m orbit 149 s of STORM IN 03:45). QuestTracker
says so with the "passed" moment, and a flight whose fail_on names "passed"
ends the attempt there; the director's hint card then flies the run-in again
by itself (story_director.AUTO_RETRY_REASONS), about 40 s from the start to
past the site, instead of a lap in silence.

    ahead_m(vessel, site_angle)   metres along the ground to the site, the way the vessel goes round: + ahead,
                                  - behind, within half a lap either way (None with no sideways speed at all)
    SitePass()                    one per landing step and attempt: .update(vessel, site_angle, radius, dips)
                                  is True on the frame the site is left behind

The site counts as passed only once it has been ahead (so a flight that starts
just past it waits until it has come round ahead again: half a lap on), never
while the engine is on (a late burn may still be coming down), never while the
low point dips into the ground or the air (`dips`, called last: it is coming
down, and where it lands is the landing's business), and never on the ground.
"""
from __future__ import annotations

from typing import Callable

from game.sim.orbit import wrap_angle


def ahead_m(v, site_angle: float) -> float | None:
    """Metres along the ground from the vessel to the site, the way it goes round its world (its sideways
    speed's sign): + ahead, - behind, within half a lap. None when it has no sideways speed (no way round)."""
    side = v.tangential_speed()
    if side == 0.0:
        return None
    return wrap_angle(site_angle - v.up_angle()) * v.body.radius * (1.0 if side > 0.0 else -1.0)


class SitePass:
    """Watches one landing step's site go by (see the module docstring)."""

    def __init__(self) -> None:
        self.armed = False            # the site has been ahead since it was last passed (or since the start)

    def update(self, v, site_angle: float, radius: float, dips: Callable[[], bool]) -> bool:
        """One frame: True on the frame the vessel, flying with its engine off and its low point clear
        (`dips()` False), leaves the site more than `radius` metres behind, having had it ahead. Once: it is
        armed again only when the site has come round ahead."""
        if v.destroyed or v.landed or v.in_contact:
            return False
        ahead = ahead_m(v, site_angle)
        if ahead is None:
            return False
        if ahead > 0.0:
            self.armed = True
            return False
        if not self.armed or ahead >= -radius or v.input_throttle > 0.0 or dips():
            return False
        self.armed = False
        return True
