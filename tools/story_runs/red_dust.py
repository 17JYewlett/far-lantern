"""Red Dust's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    red_rescued      Red Dust the intended way: the descent flown like the call says (steering help on
                     retrograde, full power when the base is 10 degrees ahead, then the sim's landing
                     autopilot standing in for the pilot's hands), boarding (Pip's samples, the rock
                     comes), the climb flown by the gravity-turn autopilot: Rescued. Timed.
    red_heavy        the same with Juno's engine aboard: the heavy climb, flown the same way. Timed.
    red_hop          down far from the base on purpose (soft), hop over (fly_hop), the spare tank, no
                     rock: Rescued. Timed.
    red_walk         down far on purpose with plenty of clock, they walk over (two @spend), the samples
                     and the rock: Rescued. Timed.
    red_apart        down far on purpose but slow (the clock set low as the descent begins, SLOW_CLOCK_S),
                     they walk, and the storm catches them on the way: A Week Apart.
    red_hop_storm    down far on purpose, hop over, and the storm forced during the hop: A Week Apart.
    red_snug         the storm forced during the descent: Snug.
    red_grounded     the descent flown as red_rescued, but the pilot's own hands from BRAKE_FROM_M up, W held
                     from there to the ground, and the storm forced the moment the legs first touch (before the
                     lander comes to rest): it must stand through the hold with its engine off (checked every
                     frame: never STAND_LIFT_M up, never STAND_TILT_DEG over; game/scenes/story_hold.py), then
                     Snug.
    red_silence      the climb crashed on purpose (the sim's own crash, 1 s after liftoff): the route to
                     the lost ending, Still Calling (Juno's engine came, the rock stayed).

A run that wants the descent down away from the base (Run(off_target=("down",)))
gets the burn OFF_TARGET_LEAD_DEG earlier, so it comes down short of it (about
530 m), softly: the far scene follows.
"""
from __future__ import annotations

import math
import sys

import pygame

from game.sim import missions
from game.sim.autopilot import GravityTurnAutopilot, LandingAutopilot
from game.sim.orbit import wrap_angle
from .spec import HELD, Run, key

OFF_TARGET_LEAD_DEG = 25.0       # Run.off_target: the descent's burn this much earlier, so it lands short
CLIMB_AFTER_S = 1.5              # the climb: the gravity-turn autopilot takes it this long into the beat
HOP_AFTER_S = 1.5                # the hop: the hop pilot takes it this long into the beat (and after a far landing)
SLOW_CLOCK_S = {"red_apart": 70.0}   # run name -> the storm clock left as its descent begins (a slow pilot)
GROUNDED_RUNS = ("red_grounded",)    # runs whose pilot takes over from the landing autopilot BRAKE_FROM_M up, W held
BRAKE_FROM_M = 0.6               # ... to the ground (its 29 % comes to 49 % at the touch, over the hover: from 2 m it
                                 # stopped short and climbed away), and whose storm comes as the legs first touch
STAND_LIFT_M = 0.3               # ... the lander then stays on its legs through the hold: never this high (before
STAND_TILT_DEG = 8.0             # DECISIONS entry 86 the 49 % stayed on through the hold), nor tipped this far

RUNS = {
    "red_rescued": Run(ending="rescued", choices="held", timed=True),
    "red_heavy": Run(ending="rescued", choices="heavy", timed=True),
    "red_hop": Run(ending="rescued", choices="hop", off_target=("down",), timed=True),
    "red_walk": Run(ending="rescued", choices="walk", off_target=("down",), timed=True),
    "red_apart": Run(ending="apart", choices="walk", off_target=("down",)),
    "red_hop_storm": Run(ending="apart", choices="hop", off_target=("down",), clock_out="hop"),
    "red_snug": Run(ending="snug", choices="held", clock_out="down"),
    "red_grounded": Run(ending="snug", choices="held"),
    "red_silence": Run(ending="silence", choices="lost", crash={"up": 1}),
}
CHOICES = {
    "held": ("cargo_samples", "rock_yes"),
    "heavy": ("cargo_engine", "rock_yes"),
    "hop": ("hop_go", "cargo_tank", "rock_no"),
    "walk": ("walk_go", "cargo_samples", "rock_yes"),
    "lost": ("cargo_engine", "rock_no"),
}


def fly_down(p, scene, d, f, t) -> None:
    """Burn when the base is MissionStart.burn_lead_deg ahead (the steering help is already on
    retrograde), cut at no sideways speed, then the sim's landing autopilot brakes it down."""
    world = scene.world
    v = world.vessel
    if p.name in SLOW_CLOCK_S and not f.get("slow"):
        f["slow"] = True                       # a slow pilot: most of the storm clock already gone
        d.state.clock.left = min(d.state.clock.left, SLOW_CLOCK_S[p.name])
    lead = missions.MISSION_STARTS["red_dust_lander"].burn_lead_deg
    if p.off_target("down"):
        lead += OFF_TARGET_LEAD_DEG
    ahead = math.degrees(wrap_angle(world.system.pad_angle - v.up_angle()))
    if not f.get("chute"):
        f["chute"] = True
        key(pygame.K_c)
    if not f.get("burn") and ahead <= lead:
        f["burn"] = True
        key(pygame.K_z)
        p.shot("down_burn")
    elif f.get("burn") and not f.get("cut") and v.horizontal_speed() < missions.LANDING_HANDOVER_SPEED:
        f["cut"] = True                        # (no X: a pilot key would send the autopilot away)
        pilot = LandingAutopilot(world)
        pilot.phase = "fall"
        scene.autopilot = pilot
    if f.get("cut") and not f.get("map") and v.altitude() < 60.0:
        f["map"] = True
        p.shot("down_low")
    if p.name in GROUNDED_RUNS and f.get("cut"):
        _grounded(p, scene, d, f)


def _grounded(p, scene, d, f) -> None:
    """GROUNDED_RUNS: the pilot's own hands from BRAKE_FROM_M up, W held hard to the ground; the storm as the legs
    first touch (before the lander comes to rest), then every frame of the hold watched (_stays_put)."""
    v = scene.world.vessel
    if not f.get("braking") and not v.landed and v.altitude() < BRAKE_FROM_M:
        f["braking"] = True
        scene.autopilot = None                        # the landing autopilot lets go: the pilot's W from here
        scene.throttle = v.input_throttle
        HELD.add(pygame.K_w)
    if f.get("braking") and not f.get("grounded") and v.in_contact and not v.landed:
        f["grounded"] = True
        d.state.clock.left = 0.0                      # the storm, as the legs touch with W still held
        _stays_put(p, scene, d)
        p.shot("down_touch")


def _stays_put(p, scene, d) -> None:
    """Watch every frame of the storm's hold that follows: the lander keeps its engine off and stands on its legs
    (story_hold.py). A frame that breaks it stops the smoke."""
    update = d.update

    def watched(dt, sim_dt, events):
        left = update(dt, sim_dt, events)
        if d.phase == "leaving":
            v = scene.world.vessel
            tilt = abs(math.degrees(wrap_angle(v.angle - v.up_angle())))
            if v.destroyed or v.input_throttle > 0.0 or v.altitude() > STAND_LIFT_M or tilt > STAND_TILT_DEG:
                failure = getattr(sys.modules.get(type(p).__module__), "SmokeFailure", AssertionError)
                raise failure(f"{p.name}: the lander did not stay put in the storm's hold (height "
                              f"{v.altitude():.2f} m, tilt {tilt:.0f} deg, throttle {v.input_throttle:.2f})")
        return left
    d.update = watched                                # the flight scene calls this every frame


class HopPilot:
    """The hop the radio teaches, as a scene autopilot (it sets the throttle and the held heading): lift
    gently, lean towards the base and burn until the coasting path comes down just past it (OVER: the
    braking takes some back), cut, then the sim's landing autopilot brakes it down on retrograde."""

    LIFT_THROTTLE = 0.6          # lift gently ...
    LIFT_M = 3.0                 # ... to this height before leaning
    LEAN_DEG = 45.0              # towards the base
    OVER = 1.2                   # cut when the flat-ground coast reaches this far past the base, over its distance

    def __init__(self, world, base_angle: float) -> None:
        self.world = world
        self.base = base_angle
        self.phase = "lift"
        self.done = False
        self.lander: LandingAutopilot | None = None

    def update(self, dt: float) -> None:
        if self.done:
            return
        v = self.world.vessel
        if v.destroyed or (self.lander is not None and (self.lander.done or v.landed)):
            v.input_throttle = 0.0
            self.done = True
            return
        if self.lander is not None:
            self.lander.update(dt)
            return
        body = v.body
        gap = wrap_angle(self.base - v.up_angle()) * body.radius      # metres along the ground, + is ahead CCW
        side = 1.0 if gap >= 0.0 else -1.0
        v.sas_mode = "hold"
        if self.phase == "lift":
            v.hold_angle = v.up_angle()
            v.input_throttle = self.LIFT_THROTTLE
            if not v.landed and v.altitude() > self.LIFT_M:
                self.phase = "lean"
            return
        v.hold_angle = v.up_angle() + side * math.radians(self.LEAN_DEG)
        v.input_throttle = 1.0
        g = body.mu / v.radius() ** 2
        vz, h = v.vertical_speed(), max(0.0, v.altitude())
        fall = (vz + math.sqrt(max(0.0, vz * vz + 2.0 * g * h))) / g
        if side * v.tangential_speed() * fall * self.OVER >= abs(gap):
            v.input_throttle = 0.0                                       # X: the path comes down at the base
            self.lander = LandingAutopilot(self.world)
            self.lander.phase = "fall"


def fly_hop(p, scene, d, f, t) -> None:
    """The hop over: a HopPilot from where the lander stands, once it has stood a moment (again after a
    landing still far away, up to three hops)."""
    world = scene.world
    v = world.vessel
    if scene.autopilot is not None or not v.landed:
        f.pop("stood", None)
        if not f.get("hop_shot") and isinstance(scene.autopilot, HopPilot) and scene.autopilot.phase == "lean":
            f["hop_shot"] = True
            p.shot("hop_lean")
        return
    stood = f.setdefault("stood", t)
    if t - stood < HOP_AFTER_S or f.get("hops", 0) >= 3:
        return
    f["hops"] = f.get("hops", 0) + 1
    scene.autopilot = HopPilot(world, d.story.sites["base"].angle)


class ClimbPilot(GravityTurnAutopilot):
    """The gravity-turn autopilot to a low orbit, saying how much of the tanks it reached orbit with (the
    scene keeps flying it through the flight's last hold, after the smoke's pilot has stopped)."""

    def __init__(self, world, run: str) -> None:
        super().__init__(world, world.vessel.body.low_orbit_altitude)
        self.run = run
        self.noted = False

    def update(self, dt: float) -> None:
        super().update(dt)
        if not self.noted and not self.failed and (self.done or self.world.situation() == "orbiting"):
            self.noted = True
            v = self.world.vessel
            print(f"   {self.run}: orbit with {v.fuel_fraction:.3f} of the tanks left, {self.elapsed:.1f} s "
                  f"after the climb began (cargo {v.cargo_mass:.0f} kg)")


def fly_up(p, scene, d, f, t) -> None:
    """The climb home: the gravity-turn autopilot to a low orbit."""
    world = scene.world
    v = world.vessel
    if v.landed and not f.get("pilot") and t > CLIMB_AFTER_S:
        f["pilot"] = True
        scene.autopilot = ClimbPilot(world, p.name)


FLYING = {"down": fly_down, "hop": fly_hop, "up": fly_up}
