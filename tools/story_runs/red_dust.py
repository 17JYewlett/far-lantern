"""Red Dust's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    red_rescued      Red Dust the intended way: the descent flown like the call says (steering help on
                     retrograde, full power when the base is 10 degrees ahead, then the sim's landing
                     autopilot standing in for the pilot's hands), boarding (the rock comes), the climb
                     flown by the gravity-turn autopilot: Rescued. Timed.
    red_snug         the storm forced during the descent: Snug.

A run that wants the descent down away from the base (Run(off_target=("down",)))
gets the burn OFF_TARGET_LEAD_DEG earlier, so it comes down short of it.
"""
from __future__ import annotations

import math

import pygame

from game.sim import missions
from game.sim.autopilot import GravityTurnAutopilot, LandingAutopilot
from game.sim.orbit import wrap_angle
from .spec import Run, key

OFF_TARGET_LEAD_DEG = 25.0       # Run.off_target: the descent's burn this much earlier, so it lands short
CLIMB_AFTER_S = 1.5              # the climb: the gravity-turn autopilot takes it this long into the beat

RUNS = {
    "red_rescued": Run(ending="rescued", choices="held", timed=True),
    "red_snug": Run(ending="snug", choices="held", clock_out="down"),
}
CHOICES = {
    "held": ("rock_yes",),
    "lost": ("rock_no",),
}


def fly_down(p, scene, d, f, t) -> None:
    """Burn when the base is MissionStart.burn_lead_deg ahead (the steering help is already on
    retrograde), cut at no sideways speed, then the sim's landing autopilot brakes it down."""
    world = scene.world
    v = world.vessel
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


def fly_up(p, scene, d, f, t) -> None:
    """The climb home: the gravity-turn autopilot to a low orbit."""
    world = scene.world
    v = world.vessel
    if v.landed and not f.get("pilot") and t > CLIMB_AFTER_S:
        f["pilot"] = True
        scene.autopilot = GravityTurnAutopilot(world, v.body.low_orbit_altitude)


FLYING = {"down": fly_down, "up": fly_up}
