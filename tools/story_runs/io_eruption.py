"""Warm Ground's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    io_data          the case taken, round the plume (a full tank): Every Tremble (lifted_data). Timed.
    io_lifted        the case left, straight up through the ash (three quarters of a tank): Lifted Clear.
                     Timed.
    io_tight         the case taken and through the ash: the tight climb still makes orbit when it is
                     flown well: Every Tremble. Timed.
    io_sheltered     the eruption forced during the descent: Sheltered (from the air).
    io_late          a slow pilot: misses the burn on the first pass and goes round once more (in faster
                     time, which spends the clock), so Fenn's forty seconds run it out at the camp: the
                     eruption comes first there (erupts), and Sheltered from the lava tube, with the case.
    io_ash           the climb crashed on purpose (the sim's own crash, 1 s after liftoff): the route to
                     the lost ending, A Light Left On (no hint card, no retry).
    io_hale          the climb missed twice (W all the way and never X: off past Io's pull; then X too soon,
                     right after 25 %: back down), and on the second hint card G, "Let Hale fly it": the crew
                     fly it up while the pilot watches. Every Tremble, as if flown. Timed.

The descent is flown the way the radio says: the steering help is already on
retrograde; W to 25 % when the camp is 30 metres off (BURN_AT_M); X when the
touchdown mark (the predicted impact) reaches the camp; then the sim's landing
autopilot stands in for the pilot's touch of W near the ground. The climb is
flown by its plates, as a first pilot would (Player.follow_plates: the key on
the step's plate TEA_REACT_S after it shows, W and A held while theirs shows):
W until it lifts, W on to 25 %, A to lean a little, X once HIGH reads 40, then
nothing while it coasts (the steering help turns to PROGRADE by itself), and W
when its plate shows, just before the top (TEA_REACT_S later: 0.3 s before it),
until the orbit ticks (the engine stops by itself).
"""
from __future__ import annotations

import math

import pygame

from game.content.story import tuning as T
from game.sim.autopilot import LandingAutopilot
from game.sim.orbit import wrap_angle
from .spec import HELD, Run, key

BURN_AT_M = 30.0                 # the descent: W to BURN_THROTTLE when the camp is this far ahead (the call's words)
BURN_THROTTLE = 0.25             # ... "W to 25%"
FUMBLE_RUNS = ("io_hale",)       # runs whose first two climbs are missed on purpose: adrift, then back down
LATE_RUNS = ("io_late",)         # runs whose pilot lets the first pass go by and goes round again ...
LATE_WARP = 3                    # ... at this faster time (config.WARP_LEVELS: 10x; it spends the clock) ...
LATE_SLOW_M = 100.0              # ... back to 1x when the camp is this far ahead again

RUNS = {
    "io_data": Run(ending="lifted_data", choices="careful", timed=True),
    "io_lifted": Run(ending="lifted", choices="hasty", timed=True),
    "io_tight": Run(ending="lifted_data", choices="greedy", timed=True),
    "io_sheltered": Run(ending="sheltered", choices="careful", clock_out="io_down"),
    "io_late": Run(ending="sheltered", choices="careful"),
    "io_ash": Run(ending="ash", choices="greedy", crash={"io_up": 1}),
    "io_hale": Run(ending="lifted_data", choices="careful", timed=True, hand_over=("io_up",)),
}
CHOICES = {
    "careful": ("case_yes", "way_round"),       # the data, and the long way round on a full tank
    "hasty": ("case_no", "way_ash"),            # no data, straight up through the ash
    "greedy": ("case_yes", "way_ash"),          # the data, and through the ash: tight
}


def _impact_angle(world) -> float | None:
    """World angle of the touchdown mark (where the predicted path meets Io), or None."""
    for patch in world.predict():
        if patch.body_id == "io" and patch.end == "impact" and patch.end_point is not None:
            return math.atan2(patch.end_point[1], patch.end_point[0])
    return None


def fly_down(p, scene, d, f, t) -> None:
    """W to 25% at 30 m out, X when the touchdown mark reaches the camp, then the landing autopilot."""
    world = scene.world
    v = world.vessel
    camp = T.IO_SITES["camp"].angle
    ahead_m = wrap_angle(camp - v.up_angle()) * v.body.radius
    if p.name in LATE_RUNS and not f.get("round"):       # once round again first, in faster time
        f["passed"] = f.get("passed") or ahead_m < 0.0
        if f["passed"] and 0.0 < ahead_m <= LATE_SLOW_M:
            world.set_warp(0)
            f["round"] = True
        elif f["passed"] and world.warp_index == 0:
            world.set_warp(LATE_WARP)
        return
    if not f.get("burn") and 0.0 < ahead_m <= BURN_AT_M:
        f["burn"] = True
        scene.throttle = BURN_THROTTLE
        p.shot("down_burn")
    elif f.get("burn") and not f.get("cut"):
        mark = _impact_angle(world)
        if mark is not None and wrap_angle(camp - mark) >= 0.0:      # the mark at the camp, or short of it
            f["cut"] = True
            key(pygame.K_x)
    elif f.get("cut") and not f.get("pilot") and v.input_throttle == 0.0:
        f["pilot"] = True
        pilot = LandingAutopilot(world)
        pilot.phase = "fall"
        scene.autopilot = pilot
    if f.get("pilot") and not f.get("low") and v.altitude() < 15.0:
        f["low"] = True
        p.shot("down_low")


def fly_up(p, scene, d, f, t) -> None:
    """The climb by its plates (Player.follow_plates). A fumbling run (FUMBLE_RUNS) misses its first two: W held
    all the way with no X (adrift), then X straight after 25 % (back down). Once Hale flies it: hands off."""
    if d.watched:
        if d.liftoff_time is not None and not f.get("hale_shot"):
            f["hale_shot"] = True
            p.shot("io_up_hale_flying")
        return
    if p.name in FUMBLE_RUNS and d.attempts == 1:
        HELD.add(pygame.K_w)                            # all the way, and never X: off past Io's pull
        return
    if p.name in FUMBLE_RUNS and d.attempts == 2 and "power" in d.tracker.done:
        if not f.get("cut"):
            f["cut"] = True
            HELD.clear()
            key(pygame.K_x)                             # lost her nerve: the engine off too soon, back down
        return
    p.follow_plates(d, f, scene.world)


FLYING = {"io_down": fly_down, "io_up": fly_up}
