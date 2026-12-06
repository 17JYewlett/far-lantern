"""A rocket on the ground when a story clock runs out stays put through the hold (DECISIONS entry 86): Red Dust's
storm, Frost Morning's dawn, Round Before Tea's tea (Warm Ground's Marmalade is tests/test_scenes_eruption.py).
Its engine is cut and its nose held up, so a throttle left on (W held as the legs touched, Z as the clock ran out)
never lifts it or tips it over before the scene that says it is down. An autopilot flying the hold (Warm Ground's
pull-up) flies on, though a low, fast lander's legs touch for a frame.

Headless: real worlds, the story director with test_story_director's stand-in flight scene, no window, no GL.
game/scenes/story_hold.py, story_director.py, eruption_hold.py.
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest  # noqa: E402

import test_scenes_eruption as er  # noqa: E402 (Warm Ground's director, stand-in scene and falling lander)
from game.scenes import eruption_flight, eruption_hold, story_hold  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from test_story_director import DT, FakeScene, run_at  # noqa: E402

STAND_LIFT_M = 0.3       # standing: its base never this far over where it touched (tests/test_scenes_eruption.py's)
STAND_TILT_DEG = 8.0     # ... nor its nose this far from straight up


class Stand:
    """Every frame: how high the rocket's base rose over the ground and how far its nose tipped from straight up,
    and whether its engine burned, from the first frame it touched the ground."""

    def __init__(self) -> None:
        self.touched = False
        self.highest = self.tilt = 0.0
        self.burned = self.crashed = False

    def __call__(self, world) -> None:
        v = world.vessel
        self.crashed |= v.destroyed
        self.touched |= v.landed or v.in_contact
        if not self.touched:
            return
        self.burned |= v.input_throttle > 0.0
        self.highest = max(self.highest, v.altitude())
        self.tilt = max(self.tilt, abs(math.degrees(math.remainder(v.angle - v.up_angle(), 2.0 * math.pi))))


def fly(d, scene, seconds: float, watch=None) -> bool:
    """Step the flight as FlightScene.update does (an autopilot flies, else the scene's throttle; the pilot's
    keys are locked in the hold, so the scene's throttle is left where it was), then `watch(world)`."""
    world = scene.world
    for _ in range(int(round(seconds / DT))):
        v = world.vessel
        if scene.autopilot is not None:
            if scene.autopilot.done:
                scene.autopilot = None
            else:
                scene.autopilot.update(DT * world.warp)
            scene.throttle = v.input_throttle
        else:
            v.input_throttle = scene.throttle
        before = world.time
        world.step(DT)
        left = d.update(DT, world.time - before, world.drain_events())
        if watch is not None:
            watch(world)
        if left:
            return True
    return False


def at(story_id: str, beat: str):
    d = sd.StoryDirector(run_at(story_id, beat))
    return d, FakeScene(d)


def hover(world) -> float:
    """The throttle that holds the rocket's weight up, here."""
    v = world.vessel
    g = v.body.mu / v.radius() ** 2
    return v.mass * g / v.max_thrust


def above_the_ground(world, offset_m: float, alt: float, sink: float, steering: str) -> None:
    """The rocket `alt` metres over the ground (its base), `offset_m` along it from the system's pad (Red Dust's
    base, Earth's pad), sinking at `sink` m/s, on this steering help, its engine off."""
    v = world.vessel
    body = v.body                                          # (each of these flights starts on or round its home)
    a = world.system.pad_angle + offset_m / body.radius
    world.place_in_orbit(body.id, 40.0, angle=a)          # (airborne, then put where it is wanted)
    r = body.surface_radius(a) + v._bottom_offset + alt
    v.x, v.y = r * math.cos(a), r * math.sin(a)
    v.vx, v.vy = -sink * math.cos(a), -sink * math.sin(a)
    v.angle = v.hold_angle = a if steering != "retrograde" else math.atan2(-v.vy, -v.vx)
    v.sas_mode = steering
    v.input_throttle = 0.0


def touch_down(d, scene) -> None:
    """Fly on with the engine off until the legs first touch (in contact, not yet at rest)."""
    v = scene.world.vessel
    for _ in range(int(3.0 / DT)):
        if v.in_contact:
            break
        fly(d, scene, DT)
    assert v.in_contact and not v.landed and d.phase == "flying"


def assert_stood(d, scene, stand: Stand) -> None:
    v = scene.world.vessel
    assert not (stand.crashed or stand.burned), (stand.crashed, stand.burned)
    assert stand.highest < STAND_LIFT_M and stand.tilt < STAND_TILT_DEG, (stand.highest, stand.tilt)
    assert v.landed and v.sas_mode == story_hold.STAY_PUT_STEERING      # standing on its legs as the cut comes
    assert scene.autopilot is None and scene.throttle == 0.0


# ============================================================================ the legs touch as it runs out
@pytest.mark.parametrize("story_id, beat, offset_m, steering, ending", [
    ("red_dust", "down", -300.0, "retrograde", "ending_snug"),      # the storm, as the descent flies it
    ("red_dust", "down", -300.0, "hold", "ending_snug"),
    ("red_dust", "down", -30.0, "retrograde", "ending_snug"),       # by the base (not yet at rest: not landed)
    ("round_before_tea", "home", 200.0, "retrograde", "ending_tea"),
    ("frost_morning", "cold_soak", 20.0, "hold", "too_late"),        # dawn, the Sample Kettle by the pad
])
def test_a_lander_touching_down_with_the_throttle_on_as_the_clock_runs_out_stays_put(
        story_id, beat, offset_m, steering, ending):
    """W held hard as the legs touch (1.5 times the hover throttle), the clock out that frame: the engine is cut
    and the nose held up for the whole hold (the pilot's hands are off). Before entry 86 it lifted off again in the
    hold: Red Dust's lander 2 m, cartwheeling on RETRO, and 9.5 m on HOLD; the Sample Kettle 32 m."""
    d, scene = at(story_id, beat)
    above_the_ground(scene.world, offset_m, 1.0, 2.0, steering)
    touch_down(d, scene)
    scene.throttle = 1.5 * hover(scene.world)                # the pilot braking hard, W held
    d.state.clock.left = 0.0                                 # ... as the clock runs out
    stand = Stand()
    assert not fly(d, scene, DT, stand)
    assert d.phase == "leaving" and d.outcome == "interrupted" and d.next_beat.id == ending
    assert d.hold == pytest.approx(sd.OUT_HOLD_S)
    assert scene.throttle == 0.0 and scene.world.vessel.input_throttle == 0.0
    assert not fly(d, scene, d.hold - 0.3, stand)
    assert_stood(d, scene, stand)
    assert fly(d, scene, 1.0)                                # and the cut comes after the hold


# ============================================================================ the engine lit as it runs out
@pytest.mark.parametrize("story_id, beat, ending", [
    ("red_dust", "up", "ending_snug"),            # Z on the climb's first frame: the storm got there first
    ("red_dust", "hop", "ending_apart"),
    ("frost_morning", "cold_soak", "too_late"),   # the Sample Kettle lit on the pad as dawn comes
    ("round_before_tea", "up", "ending_tea"),
])
def test_a_rocket_standing_when_its_engine_is_lit_as_the_clock_runs_out_stays_on_the_ground(story_id, beat, ending):
    """Full power on the frame the clock runs out: it never lifts off in the hold. Before entry 86 it climbed away
    through the hold (Red Dust's lander 33 m on the climb, Frost Morning's Sample Kettle 102 m) before the scene
    that said it never left."""
    d, scene = at(story_id, beat)
    v = scene.world.vessel
    fly(d, scene, 0.5)
    assert v.landed and d.phase == "flying"
    scene.throttle = 1.0
    d.state.clock.left = 0.0
    stand = Stand()
    assert not fly(d, scene, DT, stand)
    assert d.phase == "leaving" and d.outcome == "interrupted" and d.next_beat.id == ending
    assert not fly(d, scene, d.hold - 0.3, stand)
    assert_stood(d, scene, stand)


# ============================================================================ coming down in the hold
@pytest.mark.parametrize("steering", ["retrograde", "hold"])
def test_a_lander_that_comes_down_in_the_hold_stays_put_from_the_touch(steering):
    """In the air as the storm comes, braking hard but late (1.5 m up, sinking 4 m/s, 1.3 times the hover
    throttle): its throttle is left as it was, it touches down in the hold with the engine on, and from the touch
    it stays put (story_hold.keep). Before entry 86 it bounced up again, 1.5 m and cartwheeling on RETRO, 4 m on
    HOLD."""
    d, scene = at("red_dust", "down")
    world = scene.world
    above_the_ground(world, -300.0, 1.5, 4.0, steering)
    scene.throttle = throttle = 1.3 * hover(world)
    d.state.clock.left = 0.0
    assert not fly(d, scene, DT)
    v = world.vessel
    assert d.phase == "leaving" and not (v.landed or v.in_contact)
    assert scene.throttle == throttle and v.sas_mode == steering        # in the air: left as it was
    stand = Stand()
    assert not fly(d, scene, d.hold - 0.3, stand)
    assert stand.touched
    assert_stood(d, scene, stand)


# ============================================================================ Warm Ground's pull-up flies on
class Climb:
    """Every frame of Warm Ground's hold: did the legs touch, the lander crash or lose a part; its highest point."""

    def __init__(self, world) -> None:
        self.parts = len(world.vessel.design.parts)
        self.touched = self.crashed = self.lost = False
        self.highest = 0.0

    def __call__(self, world) -> None:
        v = world.vessel
        self.crashed |= v.destroyed
        self.lost |= len(v.design.parts) < self.parts
        self.touched |= v.landed or v.in_contact
        self.highest = max(self.highest, v.altitude())


@pytest.mark.parametrize("alt, sink", [(0.4, 3.0), (0.47, 4.0)])
def test_a_low_fast_lander_pulling_up_when_she_wakes_climbs_on_though_its_legs_touch(alt, sink):
    """Marmalade wakes with the lander just over the camp's ground and sinking fast: it is in the air, so it pulls
    up (PullUp, Lark's "She's going. Pull up, pilot."), but its legs touch for a frame before the pull-up stops
    the fall. The pull-up flies on (story_hold.keep leaves an autopilot that is flying) and climbs away, as the
    ending that follows says ("Circle up there, pilot."). Before this the touch let the pull-up go and cut the
    engine: the lander sat on the ground, never over 0.3 m, for the whole 7 s hold."""
    d, scene = er.at("down")
    world = scene.world
    er.falling(world, alt, sink)
    d.state.clock.left = 0.0
    assert not er.fly(d, scene, DT)
    v = world.vessel
    assert d.phase == "leaving" and d.outcome == "interrupted"
    assert d.hold == pytest.approx(er.T.OUT_HOLD_BY_STORY_S[er.STORY])
    assert isinstance(scene.autopilot, eruption_flight.PullUp) and not (v.landed or v.in_contact)
    climb = Climb(world)
    assert not er.fly(d, scene, d.hold - 0.3, climb)
    assert climb.touched                                                 # the case: its legs touched once
    assert not (climb.crashed or climb.lost), (climb.crashed, climb.lost)
    assert isinstance(scene.autopilot, eruption_flight.PullUp)          # still flying it
    assert climb.highest > 10.0 and v.vertical_speed() > 0.0, (climb.highest, v.vertical_speed())
    assert er.fly(d, scene, 1.0)                                         # and the cut comes after the hold


def test_a_pull_up_that_runs_dry_and_comes_down_in_the_hold_stays_put():
    """A pull-up too dry to climb clear (about 1 m/s in the tank) does what it can, runs dry and lets go; the
    lander comes down in the hold and stays put from the touch (story_hold.keep): the engine off, the nose up."""
    d, scene = er.at("down")
    world = scene.world
    er.falling(world, 1.0, 2.0, 0.0, fuel=0.003)
    assert not eruption_flight.PullUp.can_climb(world, er.T.OUT_HOLD_BY_STORY_S[er.STORY])
    d.state.clock.left = 0.0
    assert not er.fly(d, scene, DT)
    assert isinstance(scene.autopilot, eruption_flight.PullUp)
    assert d.hold == pytest.approx(sd.OUT_HOLD_S)                       # the short hold
    stand = Stand()
    assert not er.fly(d, scene, d.hold - 0.3, stand)
    v = world.vessel
    assert stand.touched and not (stand.crashed or stand.burned), (stand.touched, stand.crashed, stand.burned)
    assert stand.highest < STAND_LIFT_M and stand.tilt < STAND_TILT_DEG, (stand.highest, stand.tilt)
    assert scene.autopilot is None and scene.throttle == 0.0 and v.sas_mode == story_hold.STAY_PUT_STEERING


def test_a_rocket_in_the_air_as_the_clock_runs_out_is_left_as_it_was():
    """Red Dust's lander in its orbit as the storm comes: no engine cut, no steering change, for the whole hold."""
    d, scene = at("red_dust", "down")
    scene.throttle = 0.3
    v = scene.world.vessel
    v.sas_mode = "retrograde"
    d.state.clock.left = 0.0
    assert not fly(d, scene, DT)
    assert d.phase == "leaving" and d.outcome == "interrupted"
    assert not fly(d, scene, d.hold - 0.3)
    assert scene.throttle == 0.3 and v.input_throttle == 0.3 and v.sas_mode == "retrograde"
    assert not (v.landed or v.in_contact)


def test_a_flight_left_otherwise_is_not_held_on_the_ground():
    """Only the clock's hold: a lander done at the base keeps whatever the landing left (the climb refits it)."""
    d, scene = at("red_dust", "down")
    v = scene.world.vessel
    scene.world.place_landed("mars", scene.world.system.pad_angle)
    v.sas_mode = "hold"
    d._leave("done", sd.DONE_HOLD_S)
    fly(d, scene, 0.5)
    assert v.sas_mode == "hold"


def test_warm_grounds_hold_keeps_the_shared_names():
    """eruption_hold (and eruption_flight) keep stay_put, on_the_ground and STAY_PUT_STEERING by name."""
    assert eruption_hold.stay_put is story_hold.stay_put is eruption_flight.stay_put
    assert eruption_hold.on_the_ground is story_hold.on_the_ground is eruption_flight.on_the_ground
    assert eruption_hold.STAY_PUT_STEERING == story_hold.STAY_PUT_STEERING == eruption_flight.STAY_PUT_STEERING
