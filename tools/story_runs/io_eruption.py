"""Warm Ground's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    io_data          the case taken, round the plume (a full tank): Every Tremble (lifted_data). Timed.
    io_lifted        the case left, straight up through the ash (three quarters of a tank): Lifted Clear.
                     Timed.
    io_tight         the case taken and through the ash: the tight climb still makes orbit when it is
                     flown well: Every Tremble. Timed.
    io_sheltered     the eruption forced during the descent: Sheltered (from the air).
    io_grounded      the descent flown as the radio says, and the eruption forced the moment the lander first
                     touches the ground (before it comes to rest), the pilot's touch of W still on: Lark's "Stay
                     put, pilot. Engine off.", and the lander must stand through the hold with its engine off
                     (checked every frame: never STAND_LIFT_M up, never STAND_TILT_DEG over), then Sheltered told
                     from the ground (sheltered_down).
    io_late          a slow pilot: lets the camp go by with no burn while the clock has more than LATE_LAND_AT_S
                     left as a run-in begins (three passes: each time the hint card says "Past the camp" and
                     flies the run-in again by itself, about 40 s of clock a pass, the card itself none), then
                     lands, so Fenn's forty seconds run the clock out at the camp: the eruption comes first
                     there (erupts), and Sheltered from the lava tube, with the case. Timed.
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
import sys

import pygame

from game.content.story import tuning as T
from game.sim.autopilot import LandingAutopilot
from game.sim.orbit import wrap_angle
from .spec import HELD, Run, key

BURN_AT_M = 30.0                 # the descent: W to BURN_THROTTLE when the camp is this far ahead (the call's words)
BURN_THROTTLE = 0.25             # ... "W to 25%"
FUMBLE_RUNS = ("io_hale",)       # runs whose first two climbs are missed on purpose: adrift, then back down
LATE_RUNS = ("io_late",)         # runs whose pilot lets the camp go by (no burn: the card flies the run-in again) ...
LATE_LAND_AT_S = 75.0            # ... until a run-in begins with this little clock left: then it lands, with about
                                 # 28 s left, so Fenn's forty run it out at the camp (a pass costs 39 s of clock)
GROUNDED_RUNS = ("io_grounded",)   # runs whose clock is run out the moment the lander first touches the ground
STAND_LIFT_M = 0.3               # ... and whose lander then stays on its legs through the hold: never this high (a
STAND_TILT_DEG = 8.0             # 4 % throttle left on lifted it 2.8 m and cartwheeled it), nor tipped this far

RUNS = {
    "io_data": Run(ending="lifted_data", choices="careful", timed=True),
    "io_lifted": Run(ending="lifted", choices="hasty", timed=True),
    "io_tight": Run(ending="lifted_data", choices="greedy", timed=True),
    "io_sheltered": Run(ending="sheltered", choices="careful", clock_out="io_down"),
    "io_grounded": Run(ending="sheltered", choices="careful"),
    "io_late": Run(ending="sheltered", choices="careful", timed=True),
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
    """W to 25% at 30 m out, X when the touchdown mark reaches the camp, then the landing autopilot. A late pilot
    (LATE_RUNS) lets the camp go by while the clock is long; a grounded run (GROUNDED_RUNS) runs it out at the
    first touch of the ground."""
    world = scene.world
    v = world.vessel
    camp = T.IO_SITES["camp"].angle
    ahead_m = wrap_angle(camp - v.up_angle()) * v.body.radius
    if p.name in LATE_RUNS and f.setdefault("late", d.state.clock.left > LATE_LAND_AT_S):
        return                                            # no burn: past the camp, and the card's run-in again
    if p.name in GROUNDED_RUNS and v.in_contact and not v.landed and not f.get("grounded"):
        f["grounded"] = True
        scene.autopilot = None                            # the pilot's own hands: the touch of W stays on ...
        scene.throttle = v.input_throttle
        d.state.clock.left = 0.0                          # ... as she goes with the legs touching: "Stay put, pilot"
        _stays_put(p, scene, d)
        p.shot("down_touch")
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


def _stays_put(p, scene, d) -> None:
    """Watch every frame of the eruption's hold that follows: the lander keeps its engine off and stands on its
    legs, as Lark says (eruption_flight.stay_put). A frame that breaks it stops the smoke."""
    update = d.update

    def watched(dt, sim_dt, events):
        left = update(dt, sim_dt, events)
        if d.phase == "leaving":
            v = scene.world.vessel
            tilt = abs(math.degrees(wrap_angle(v.angle - v.up_angle())))
            if v.destroyed or v.input_throttle > 0.0 or v.altitude() > STAND_LIFT_M or tilt > STAND_TILT_DEG:
                failure = getattr(sys.modules.get(type(p).__module__), "SmokeFailure", AssertionError)
                raise failure(f"{p.name}: the lander did not stay put in the eruption's hold (height "
                              f"{v.altitude():.2f} m, tilt {tilt:.0f} deg, throttle {v.input_throttle:.2f})")
        return left
    d.update = watched                                    # the flight scene calls this every frame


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
