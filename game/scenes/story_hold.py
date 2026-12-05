"""A rocket on the ground when a story clock runs out stays put through the hold (DECISIONS entry 86).

When a story clock runs out mid-flight (StoryDirector.update: flow.interrupted) the flight holds a few seconds
before the next scene (the director's OUT_HOLD_S, or the story's OUT_HOLD_BY_STORY_S), with the pilot's hands
off. A rocket touching the ground or standing on it then stays where it is: its engine is cut, any autopilot
lets go, and its steering help holds the nose straight up. Else a throttle left on (W held as the legs touched,
Z or Space pressed as the clock ran out) lifts it or tips it over in the hold, before a scene that says it is
down: Red Dust's storm, Frost Morning's dawn, Round Before Tea's tea, Marmalade waking on Warm Ground.

    on_the_ground(world)   in one piece, touching the ground or standing on it
    stay_put(scene)        the engine cut, any autopilot let go, the steering help on STAY_PUT_STEERING, 1x
    clock_out(scene)       the clock has just run out: stay_put if on_the_ground (True when it did)
    keep(scene)            every frame of that hold: the same, so one that comes down in the hold stays put too,
                           unless an autopilot is flying it (flying_itself: Warm Ground's pull-up climbs on)

eruption_hold (Warm Ground's descent, Lark's "Stay put, pilot. Engine off.") imports these and keeps their names.
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
STAY_PUT_STEERING = "up"       # the clock out with the lander on the ground: its steering help (the nose straight up;
                               # on its legs the sim lets go, so it settles onto them). RETRO, as the descent flies,
                               # turned it nose-down on a bounce: 4 % of throttle at the touch cartwheeled it twice


def on_the_ground(world) -> bool:
    """Is the rocket, in one piece, touching the ground or standing on it (where a Trigger with airborne=False
    plays: Lark's "Stay put, pilot. Engine off.")?"""
    v = world.vessel
    return not v.destroyed and (v.landed or v.in_contact)


def stay_put(scene) -> None:
    """The rocket on the ground as the clock runs out: the engine cut (the pilot's hands are off through the hold,
    so it stays cut) and the steering help on STAY_PUT_STEERING, so a leg's bounce turns the nose up, never over:
    it stands where it touched down until the cut. An autopilot (Warm Ground's pull-up, a scripted run's) lets go
    too."""
    world = scene.world
    v = world.vessel
    scene.autopilot = None
    scene.throttle = 0.0
    v.input_throttle = 0.0
    v.sas_mode = STAY_PUT_STEERING
    world.set_warp(0)


def clock_out(scene) -> bool:
    """A story clock has just run out mid-flight: a rocket on the ground stays put (stay_put). True when it did."""
    if not on_the_ground(scene.world):
        return False
    stay_put(scene)
    return True


def keep(scene) -> None:
    """One frame of the hold after the clock ran out: a rocket on the ground (still, or come down since) stays
    put. Nothing for one in the air: it flies on as it was. Nothing either while an autopilot flies it (Warm
    Ground's pull-up, set going at the clock out for a lander still in the air): a low, fast lander's legs can
    touch for a frame before the pull-up stops its fall, and it climbs away as Lark asks. A pull-up that runs dry
    is done (the flight scene lets it go), so a lander too dry to climb clear stays put once it comes down."""
    if scene is None or flying_itself(scene):
        return
    if on_the_ground(scene.world):
        stay_put(scene)


def flying_itself(scene) -> bool:
    """Is an autopilot flying the rocket (set, and not yet done)?"""
    autopilot = getattr(scene, "autopilot", None)
    return autopilot is not None and not getattr(autopilot, "done", False)
