"""Marmalade, Warm Ground's volcano next door: her place, her stage on the clock, her eruption, her pictures.

Headless: real worlds and the real story director with a stand-in flight scene (as tests/test_story_director.py
drives it), no window and no GL.
"""
from __future__ import annotations

import math
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # the overlay's frames below: never a window

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game import theme  # noqa: E402
from game.content.story import flow as engine  # noqa: E402
from game.content.story import stories, text  # noqa: E402
from game.content.story import tuning as T  # noqa: E402
from game.content.story.clock import Clock  # noqa: E402
from game.content.story.script import load  # noqa: E402
from game.render import particles as P  # noqa: E402
from game.saves import SaveStore  # noqa: E402
from game.scenes import eruption, eruption_flight, io_volcano, mars_base  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from game.scenes import story_stage  # noqa: E402
from game.scenes import tuning as scene_tuning  # noqa: E402
from game.scenes.flight_effects import ScreenFeel  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.scenes.story_flow import StoryFlow  # noqa: E402
from game.sim import generate_system, missions  # noqa: E402

DT = 1.0 / 60.0
STORY = "io_eruption"


def io_system():
    return generate_system(7, system="sol")


def marmalade(system=None) -> eruption.Marmalade:
    story = stories.get(STORY)
    return eruption.Marmalade.for_story(STORY, story.sites, system or io_system())


# ----------------------------------------------------------------------------
# where she stands
# ----------------------------------------------------------------------------
def test_she_stands_next_door_past_the_camp_on_the_far_side_from_where_descents_rest():
    camp, vent = T.IO_SITES["camp"], T.IO_SITES["vent"]
    io = io_system().get("io")
    along = math.remainder(vent.angle - camp.angle, 2.0 * math.pi) * io.radius
    assert along == pytest.approx(T.IO_VENT_FROM_CAMP_M) and 15.0 <= along <= 22.0     # counter-clockwise, close
    half_cone = io_volcano.CONE_M[0] / 2.0
    half_camp = mars_base.CELLS[0] / 2.0
    assert along - half_cone > half_camp                     # her skirt clears the camp's domes
    # a descent cut on the mark rests about 2 m short of the camp (clockwise): never on her cone ...
    for short in (2.0, 8.0, 30.0):
        assert abs(-short - along) > half_cone
        assert not eruption.on_her(STORY, T.IO_SITES, "io", camp.angle - short / io.radius, io.radius)
    # ... but an X cut early rests past the camp, and 14 to 24 m past it is on her (with CONE_CLEAR_M to spare)
    for past in (14.0, 18.0, 24.0, along + half_cone + eruption.CONE_CLEAR_M - 0.1):
        assert eruption.on_her(STORY, T.IO_SITES, "io", camp.angle + past / io.radius, io.radius), past
    assert not eruption.on_her(STORY, T.IO_SITES, "io", camp.angle + (along + half_cone + 2.5) / io.radius, io.radius)
    assert not eruption.on_her(STORY, T.IO_SITES, "mars", vent.angle, io.radius)     # another world
    assert not eruption.on_her("red_dust", stories.get("red_dust").sites, "io", vent.angle, io.radius)
    # the camp scene frames about 56 m: she stands inside it, beside the domes
    assert along + half_cone < 28.0
    # the ground under her is level with the camp's (drawn only: she has no ground of her own)
    assert abs(io.surface_radius(vent.angle) - io.surface_radius(camp.angle)) < 1.0


def test_she_is_drawn_only_the_world_and_its_ground_never_change():
    world = missions.mission_world("io_lander")
    io = world.system.get("io")
    before = np.array(io.terrain, copy=True)
    m = marmalade(world.system)
    m.wake()
    for _ in range(120):
        m.update(DT, 2.0)
    assert np.array_equal(np.asarray(io.terrain), before)
    assert "vent" not in (getattr(world.system, "sites", None) or {})      # no site the sim lands on or hits
    assert m.particle_count() > 0


def test_only_warm_ground_has_her():
    for sid in stories.STORY_ORDER:
        story = stories.get(sid)
        found = eruption.Marmalade.for_story(sid, story.sites, io_system())
        assert (found is not None) == (sid == STORY), sid
    assert marmalade().away > 0                               # she throws her bombs away from the camp


# ----------------------------------------------------------------------------
# her stage on the clock
# ----------------------------------------------------------------------------
@pytest.mark.parametrize("left, stage, heat", [
    (180.0, "asleep", 0.0), (61.0, "asleep", 0.0), (60.0, "stirring", 0.0), (30.0, "stirring", 0.5),
    (0.5, "stirring", pytest.approx(1.0 - 0.5 / 60.0)), (0.0, "awake", 1.0),
])
def test_the_clock_sets_her_stage(left, stage, heat):
    total, warn = T.CLOCK_S[STORY], T.CLOCK_WARN_S[STORY]
    assert eruption.stage_for(left, total, warn) == stage
    assert eruption.heat_for(left, total, warn) == heat


def test_no_clock_keeps_her_asleep():
    assert eruption.stage_for(0.0, 0.0, 60.0) == "asleep" and eruption.heat_for(0.0, 0.0, 60.0) == 0.0


def test_she_wakes_once_when_the_clock_runs_out_and_stays_awake():
    m = marmalade()
    clock = Clock.for_story(STORY)
    assert not m.follow(clock) and m.stage == "asleep"
    clock.spend(clock.left - 10.0)
    assert not m.follow(clock) and m.stage == "stirring" and 0.8 < m.heat < 1.0
    clock.spend(20.0)
    assert m.follow(clock) and m.awake and m.stage == "awake"
    assert not m.follow(clock) and m.stage == "awake"


def test_her_stages_have_their_own_particles():
    m = marmalade()
    m.update(4.0, eruption.P.MARMALADE_REF_ZOOM)
    for _ in range(240):
        m.update(DT)
    asleep = m.particle_count()
    m.stage, m.heat = "stirring", 1.0
    for _ in range(240):
        m.update(DT)
    assert 0 < asleep < m.particle_count()
    m.wake()
    for _ in range(240):
        m.update(DT)
    assert m.particle_count() > 1000


# ----------------------------------------------------------------------------
# her eruption
# ----------------------------------------------------------------------------
def test_the_eruption_stays_inside_its_pools_and_above_her_ground():
    m = marmalade()
    m.wake(forward_s=30.0)
    for name, p in m.systems.items():
        assert p.count <= P.MARMALADE_SYSTEMS[name]["capacity"]
        pos = p.pos[:p.count]
        r = np.hypot(pos[:, 0], pos[:, 1])
        assert (r >= m.ground_r - eruption.GROUND_SINK_M - 1e-6).all(), name       # nothing sinks into Io
        reach = np.hypot(pos[:, 0] - m.vent[0], pos[:, 1] - m.vent[1])
        assert p.count == 0 or reach.max() < 200.0, name                            # Io pulls it all back
    assert m.systems["fixed"].count == 0                                             # the rings are long gone


def test_sizes_grow_as_the_view_widens_and_come_back():
    m = marmalade()
    m.wake(forward_s=5.0)
    fine = m.systems["fine"]
    n = fine.count
    near = fine.size0[:n].copy()
    m.update(0.0, 1.8)                     # the whole moon in view
    grown = fine.size0[:n] / near
    assert grown.min() == pytest.approx(grown.max()) and grown.min() > 5.0
    m.update(0.0, P.MARMALADE_REF_ZOOM)
    assert np.allclose(fine.size0[:n], near, rtol=1e-4)


def test_the_first_blast_can_be_left_out():
    loud, quiet = marmalade(), marmalade()
    loud.wake()
    quiet.wake(blast=False)
    for _ in range(180):
        loud.update(DT)
        quiet.update(DT)
    assert quiet.particle_count() < loud.particle_count()


# ----------------------------------------------------------------------------
# her pictures
# ----------------------------------------------------------------------------
def test_three_pictures_and_only_the_awake_one_burns_in_the_hot_red():
    hot = np.clip(np.asarray(theme.ACTIVE.hot, np.float32) / 255.0 * 1.2, 0.0, 1.0)
    for stage in io_volcano.STAGES:
        g = io_volcano.cone_grid(stage, 150.0)
        cx = int(g.cx)
        assert g.opaque(cx, io_volcano.SINK - 1)                   # she stands on the ground line ...
        assert not g.opaque(cx, io_volcano.TOP + 1)                # ... and is no taller than her rim
        assert not g.opaque(0, io_volcano.SINK + 4)                # a cone, not a box
        glow = g.glow[g.drawn]
        burning = int(np.isclose(glow, hot, atol=1e-3).all(axis=1).sum())
        assert (burning > 0) == (stage == "awake"), stage         # the hot red only while she erupts
        assert glow.max() > 0.0                                    # the caldera always glows a little
    s = io_volcano.cone_sprites("asleep", 150.0, ppm=32)
    assert s.size == (int(io_volcano.CONE_M[0] * 32), int(io_volcano.CONE_M[1] * 32))


def test_the_foot_follows_the_curve_of_the_world():
    def foot(g):
        cx = int(g.cx)
        return [min(y for y in range(g.h) if g.opaque(x, y)) for x in (cx, cx - 100, cx + 100)]

    middle, left, right = foot(io_volcano.cone_grid("asleep", 150.0))
    assert middle == io_volcano.SINK - 1                  # one row under the ground line at her middle ...
    assert left < middle and right < middle               # ... and lower toward her edges, where Io curves away
    assert foot(io_volcano.cone_grid("asleep", 1e6)) == [middle] * 3     # on flat ground, a flat foot


# ----------------------------------------------------------------------------
# the stage: the camp follows the clock, the escape endings see her from orbit
# ----------------------------------------------------------------------------
def test_the_marmalade_place_and_the_endings_that_use_it():
    look = story_stage.PLACES[(STORY, "marmalade")]
    assert look.volcano == "erupting" and look.aim and not look.sail and not look.landed
    assert story_stage.PLACES[(STORY, "camp")].volcano == "follow"
    assert "marmalade" in stories.get(STORY).places
    script = load(stories.get(STORY).script_path)
    backdrops = {}
    for name, knot in script.knots.items():
        for step in knot.nodes:
            if getattr(step, "verb", None) == "backdrop":
                backdrops[name] = tuple(step.args)
    assert backdrops["ending_lifted_data"][0] == backdrops["ending_lifted"][0] == "marmalade"
    assert backdrops["sheltered_air"][0] == "marmalade"
    assert backdrops["ending_ash"] == ("io_orbit", "night")          # the lost ending, as it was


def test_io_orbit_is_as_it_was():
    assert story_stage.PLACES[(STORY, "io_orbit")] == story_stage.Look("io_lander", zoom=1.6, lift=0.10,
                                                                          landed=False)
    assert (STORY, "io_orbit", "night") in story_stage.EMPTY_AT


# ----------------------------------------------------------------------------
# in flight: the descent feels her wake, the climb does not
# ----------------------------------------------------------------------------
class FakeAudio:
    def __init__(self) -> None:
        self.played: list[tuple[str, float]] = []

    def play(self, name: str, volume: float = 1.0) -> None:
        self.played.append((name, volume))


class FakeFeel:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def kick(self, amount):
        self.calls.append("kick")

    def quake(self, amount):
        self.calls.append("quake")

    def flash_to(self, amount):
        self.calls.append("flash")

    def show_title(self, title, sub=""):
        self.calls.append(f"title:{title}/{sub}")


class FakeHud:
    def toast(self, *a, **k):
        pass

    def clear_toasts(self):
        pass


class FakeReport:
    enabled = True

    def use_clock(self, clock, label=""):
        pass


class FakeApp:
    def __init__(self) -> None:
        self.session = Session.start(SaveStore(None), 7)

    def has_scene(self, name):
        return False

    def switch(self, name, **kwargs):
        pass


class FakeScene:
    def __init__(self, director) -> None:
        self.world = director.build_world()
        self.system = self.world.system
        self.report, self.audio, self.hud, self.feel = FakeReport(), FakeAudio(), FakeHud(), FakeFeel()
        self.hints_on, self.autopilot, self.throttle = True, None, 0.0
        director.attach(self)


def at(beat: str, rest=None, kept=None):
    """A director (and its stand-in scene) at this beat; `rest`: StoryState.rest (a resumed run), `kept`: the world
    the last flight left (StoryFlow.kept_world)."""
    state = engine.start(STORY)
    b = engine.story_of(state).beat(beat)
    state.beat = b.id
    state.start_quest(b.quest)
    if rest is not None:
        state.set_rest(*rest)
    run = StoryFlow(FakeApp(), state)
    run.kept_world = kept
    d = sd.StoryDirector(run)
    return d, FakeScene(d)


def fly(d, scene, seconds: float, watch=None) -> bool:
    """Step the flight as FlightScene.update does: an autopilot (the scene's) flies, else the scene's throttle.
    `watch(world)` after every frame."""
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


def test_the_descent_feels_her_wake_and_holds_seven_seconds():
    d, scene = at("down")
    assert d.eruption is not None and d.eruption.volcano.stage == "asleep"
    fly(d, scene, 0.5)
    d.state.clock.left = 0.1
    fly(d, scene, 0.2)
    assert d.phase == "leaving" and d.outcome == "interrupted" and d.next_beat.id == "ending_sheltered"
    fly(d, scene, 0.1)
    assert d.eruption.volcano.awake
    assert scene.feel.calls[:3] == ["kick", "quake", "flash"]
    assert f"title:{text.MARMALADE_TITLE}/{text.MARMALADE_TITLE_SUB}" in scene.feel.calls
    assert ("rumble", 1.0) in scene.audio.played
    assert T.OUT_HOLD_BY_STORY_S[STORY] == pytest.approx(7.0) and T.OUT_HOLD_BY_STORY_S[STORY] > sd.OUT_HOLD_S
    assert not fly(d, scene, 6.0)                  # still holding on her
    assert fly(d, scene, 1.5)


def test_the_climb_is_quiet_when_she_wakes_under_it():
    d, scene = at("up")
    fly(d, scene, 0.5)
    d.state.clock.left = 0.1
    fly(d, scene, 0.5)
    assert d.eruption.volcano.awake and not d.eruption.volcano.blast
    assert scene.feel.calls == []                  # no knock, no shake, no flash, no title
    assert [name for name, _ in scene.audio.played].count("rumble") == 1
    assert d.phase != "leaving"                    # the clock out does not stop the climb


def test_a_quake_keeps_its_size_zoomed_out_and_a_knock_does_not():
    class R:
        shake, flash = (0.0, 0.0), 0.0

    def size(feel, zoom):
        r = R()
        feel.apply(r, zoom)
        return math.hypot(*r.shake)

    quake, knock = ScreenFeel(seed=3), ScreenFeel(seed=3)
    quake.quake(1.0)
    knock.kick(1.0)
    quake.update(DT)
    knock.update(DT)
    full = scene_tuning.SHAKE_FULL_ZOOM
    assert size(quake, 1.8) == pytest.approx(size(quake, full))
    assert size(knock, 1.8) < 0.5 * size(knock, full)
    for _ in range(int(4.0 / DT)):
        quake.update(DT)
    assert quake.quaking == 0.0


# ----------------------------------------------------------------------------
# the clock out low in the descent: the lander pulls up through the hold, as Lark asks
# ----------------------------------------------------------------------------
def falling(world, alt: float, sink: float, side: float = 0.0, fuel: float | None = None) -> None:
    """The lander `alt` metres over the ground (its base), 10 m short of the camp, sinking and sliding (m/s), its
    nose along its retrograde as the descent flies it, the throttle shut."""
    v = world.vessel
    io = v.body
    a = T.IO_SITES["camp"].angle - 10.0 / io.radius
    world.place_in_orbit("io", 40.0, angle=a)          # (airborne, the velocity in step with the position)
    if fuel is not None:
        v.set_fuel_fraction(fuel)
    r = io.surface_radius(a) + v._bottom_offset + alt
    up, along = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    v.x, v.y = r * up[0], r * up[1]
    v.vx, v.vy = -sink * up[0] + side * along[0], -sink * up[1] + side * along[1]
    v.angle = v.hold_angle = math.atan2(-v.vy, -v.vx)
    v.sas_mode = "retrograde"
    v.input_throttle = 0.0


class Watch:
    """Every frame of the hold: did the lander touch the ground, lose a part or crash?"""

    def __init__(self, world) -> None:
        self.parts = len(world.vessel.design.parts)
        self.touched = self.lost = self.crashed = False
        self.lowest = math.inf

    def __call__(self, world) -> None:
        v = world.vessel
        self.crashed |= v.destroyed
        self.touched |= v.landed or v.in_contact
        self.lost |= len(v.design.parts) < self.parts
        if not v.destroyed:
            self.lowest = min(self.lowest, v.altitude())


@pytest.mark.parametrize("alt, sink, side", [(3.0, 6.0, 4.0), (8.0, 3.0, -4.0), (20.0, 4.1, 0.0), (40.0, 6.0, 4.0)])
def test_a_lander_low_and_falling_when_she_wakes_pulls_up_and_climbs_away(alt, sink, side):
    d, scene = at("down")
    falling(scene.world, alt, sink, side)
    d.state.clock.left = 0.01
    watch = Watch(scene.world)
    assert not fly(d, scene, 0.05, watch)
    assert d.phase == "leaving" and d.outcome == "interrupted"
    assert d.hold == pytest.approx(T.OUT_HOLD_BY_STORY_S[STORY])          # the whole hold: it can climb
    assert isinstance(scene.autopilot, eruption_flight.PullUp)
    assert not fly(d, scene, d.hold - 0.3, watch)
    v = scene.world.vessel
    assert not (watch.touched or watch.lost or watch.crashed), (watch.touched, watch.lost, watch.crashed)
    assert v.vertical_speed() > 0.0 and v.altitude() > alt              # climbing away, as Lark asks
    assert fly(d, scene, 1.0)                                            # and the cut comes after the hold


def test_a_lander_too_dry_to_climb_clear_gets_the_short_hold():
    d, scene = at("down")
    falling(scene.world, 8.0, 3.0, 0.0, fuel=0.01)                       # about 4 m/s left in the tank
    assert not eruption_flight.PullUp.can_climb(scene.world, T.OUT_HOLD_BY_STORY_S[STORY])
    d.state.clock.left = 0.01
    watch = Watch(scene.world)
    fly(d, scene, 0.05, watch)
    assert d.hold == pytest.approx(sd.OUT_HOLD_S)
    assert isinstance(scene.autopilot, eruption_flight.PullUp)          # it still does what it can
    fly(d, scene, d.hold, watch)
    assert not (watch.touched or watch.lost or watch.crashed)            # (from 8 m it is still up when the cut comes)


def test_a_lander_in_orbit_or_standing_when_she_wakes_is_left_as_it_is():
    d, scene = at("down")                                # in its 40 m orbit
    d.state.clock.left = 0.01
    fly(d, scene, 0.05)
    assert d.hold == pytest.approx(T.OUT_HOLD_BY_STORY_S[STORY]) and scene.autopilot is None
    d, scene = at("down")
    io = scene.world.vessel.body
    scene.world.place_landed("io", T.IO_SITES["camp"].angle - 10.0 / io.radius)
    fly(d, scene, 0.2)
    d.state.clock.left = 0.01
    watch = Watch(scene.world)
    fly(d, scene, 0.05, watch)
    assert d.phase == "leaving" and d.hold == pytest.approx(T.OUT_HOLD_BY_STORY_S[STORY])
    assert scene.autopilot is None                       # standing: it stays where it stands, as before
    fly(d, scene, 6.0, watch)
    assert scene.world.vessel.landed and not (watch.lost or watch.crashed)


class Stand:
    """Every frame of the hold: how high the lander's base rose and how far its nose tipped from straight up."""

    def __init__(self, world) -> None:
        self.parts = len(world.vessel.design.parts)
        self.highest = self.tilt = 0.0
        self.crashed = self.lost = self.burned = False

    def __call__(self, world) -> None:
        v = world.vessel
        self.crashed |= v.destroyed
        self.lost |= len(v.design.parts) < self.parts
        self.burned |= v.input_throttle > 0.0
        self.highest = max(self.highest, v.altitude())
        self.tilt = max(self.tilt, abs(math.degrees(math.remainder(v.angle - v.up_angle(), 2.0 * math.pi))))


@pytest.mark.parametrize("throttle", [0.0, 0.04, 0.06])
def test_a_lander_touching_down_when_she_wakes_stays_put_with_its_engine_off(throttle):
    """Lark's "Stay put, pilot. Engine off.": a lander whose legs touch as the clock runs out, the pilot's touch
    of W still on and RETRO as the descent flies it, has its engine cut and stands through the whole hold (the
    pilot's hands are off): it never lifts off or tips. 4 % left on lifted it 2.8 m and cartwheeled it twice."""
    d, scene = at("down")
    falling(scene.world, 0.5, 0.8)                       # just above the ground, sinking
    scene.throttle = throttle
    v = scene.world.vessel
    for _ in range(int(3.0 / DT)):
        if v.in_contact:
            break
        fly(d, scene, DT)
    assert v.in_contact and not v.landed and d.phase == "flying"
    d.state.clock.left = 0.001                           # she goes as the legs touch
    stand = Stand(scene.world)
    assert not fly(d, scene, DT, stand)
    assert d.phase == "leaving" and d.outcome == "interrupted"
    assert d.hold == pytest.approx(T.OUT_HOLD_BY_STORY_S[STORY])
    assert scene.autopilot is None and scene.throttle == 0.0 and v.input_throttle == 0.0
    assert v.sas_mode == eruption_flight.STAY_PUT_STEERING
    stand = Stand(scene.world)
    assert not fly(d, scene, d.hold - 0.3, stand)
    assert not (stand.crashed or stand.lost or stand.burned)
    assert stand.highest < 0.3 and stand.tilt < 8.0, (stand.highest, stand.tilt)
    assert v.landed                                      # standing on its legs as the cut comes
    assert fly(d, scene, 1.0)


def _marks_frame(size, told: list):
    """The descent standing beside the camp, its camera on the lander, and an overlay that tells the stand-in HUD
    what to keep its title card off (Hud.keep_title_off): into `told`, a list a frame."""
    from game.scenes import story_overlay as so
    from game.scenes.flight_camera import FlightCamera
    from game.ui import kit
    pygame.init()
    kit.set_window(size)
    d, scene = at("down")
    scene.world.place_landed("io", T.IO_SITES["camp"].angle)
    scene.cam = FlightCamera(size)
    scene.cam.update(0.0, scene.world)
    scene.cam.snap()
    scene.hud.keep_title_off = lambda rects: told.append(list(rects))
    return d, scene, so.Overlay(d), pygame.Surface(size, pygame.SRCALPHA)


class _Particles:
    """A stand-in renderer for her particles (Marmalade.draw)."""

    def draw_particles(self, *args, **kwargs) -> None:
        pass


@pytest.mark.parametrize("size", [(1024, 576), (1280, 720), (1600, 900), (1920, 1080)])
def test_erupting_she_is_kept_clear_of_the_title_card(size):
    """At 1024x576 the "MARMALADE is awake" card went low on the left, over her cone. Each frame, as the world is
    drawn (the director's draw_world, before the HUD places its title card), she tells the HUD where she is while
    she erupts: her cone, the column over it and her caldera (eruption_flight.her_box), as the overlay sees her;
    nothing while she sleeps. The overlay, which draws after the HUD, no longer tells it: a box told a frame late
    left the card on her for a frame when she moved into it (review, round 1)."""
    from game.ui import kit
    told: list = []
    d, scene, ov, ui = _marks_frame(size, told)
    d.draw_world(_Particles())
    assert told == [[]]                                   # asleep: nothing to keep the card off
    m = d.eruption.volcano
    m.wake()
    d.draw_world(_Particles())
    (box,) = told[-1]
    pen = kit.Pen(ui)
    caldera = ov._screen(pen, *m.caldera_point(scene.world.time))
    foot = ov._screen(pen, *m.ground_point(scene.world.time))
    assert box.collidepoint(caldera) and box.collidepoint(foot)
    assert box.h >= 2 * eruption_flight.TITLE_CLEAR_PX and 0 <= box.x and box.right <= pen.w
    assert box == eruption_flight.her_box(lambda x, y: ov._screen(pen, x, y), (pen.w, pen.h), m, scene.world)
    n = len(told)
    ov.draw(ui)
    assert len(told) == n                                 # the overlay leaves it to draw_world


def test_her_caldera_behind_the_strip_gets_her_edge_tag_not_a_plate_whose_leader_points_into_it():
    """Her caldera behind one of the HUD's edge pieces (the bottom strip, the jar): a plate's leader pointed into
    the ALTITUDE readout (review, round 1, a frame before the change too). She gets her edge tag instead, beside
    the piece and clear of it (the real HUD's pieces: the tests below)."""
    from game.ui import kit
    told: list = []
    d, scene, ov, ui = _marks_frame((1024, 576), told)
    m = d.eruption.volcano
    m.wake()
    pen = kit.Pen(ui)
    caldera = ov._screen(pen, *m.caldera_point(scene.world.time))
    assert ov._on_screen(pen, caldera, 8)
    piece = pygame.Rect(caldera[0] - 6, caldera[1] - 6, 13, 13)     # a HUD edge piece over her caldera
    drawn: dict = {}
    real_tag, real_plate = eruption_flight._edge_tag, eruption_flight.draw_plate
    try:
        eruption_flight._edge_tag = lambda *a: drawn.setdefault("tag", real_tag(*a))
        eruption_flight.draw_plate = lambda *a, **kw: drawn.setdefault("plate", real_plate(*a, **kw))
        ov._taken, ov._avoid = [], []
        eruption_flight.draw_marks(ov, pen)
        assert "plate" in drawn and "tag" not in drawn           # in the open: her plate
        drawn.clear()
        ov._taken, ov._avoid = [], [piece]
        eruption_flight.draw_marks(ov, pen)
    finally:
        eruption_flight._edge_tag, eruption_flight.draw_plate = real_tag, real_plate
    assert "tag" in drawn and "plate" not in drawn               # behind it: her tag, beside it
    assert not drawn["tag"].colliderect(piece)


def _real_hud_pieces(ov, pen, size) -> list[pygame.Rect]:
    """The HUD's own edge pieces at this window size, as the overlay sees them (Overlay._hud_pieces): a real Hud,
    drawn headless as in Warm Ground's descent as she wakes (the strip, the jar, the world tag, the ERUPTION clock
    column, the HIGH/LOW decal)."""
    from game.ui.hud import Hud
    from game.ui.state import HudState
    hud = Hud(size)
    hud.draw(pygame.Surface(size, pygame.SRCALPHA), HudState(
        body_name="Io", situation="flying", altitude=6.0, speed=2.4, vertical_speed=-1.9, horizontal_speed=1.2,
        apoapsis_alt=18.0, periapsis_alt=-149.0, time_to_ap=3.0, fuel_frac=0.1, throttle=0.47, twr=28.5,
        delta_v=39.0, clock_label="ERUPTION", clock_seconds=0.0, clock_text="00:00", clock_countdown=True))
    return [r for r in ov._hud_pieces(pen, hud) if r.w and r.h]


_DRAW_PLATE = eruption_flight.draw_plate                # the real one, as the tests below stand in for it


def _marks_at(monkeypatch, d, ov, pen, target, pieces) -> dict:
    """Draw her marks once with her caldera at `target` (logical) and the HUD's edge pieces `pieces`: what was
    drawn, {"plate": its leader's end} or {"tag": its rect}."""
    drawn: dict = {}
    monkeypatch.setattr(eruption_flight, "draw_plate",
                        lambda dest, k, plate, end, hot=False: (drawn.setdefault("plate", end),
                                                                _DRAW_PLATE(dest, k, plate, end, hot)))
    monkeypatch.setattr(ov, "_screen", lambda pen_, wx, wy: target)
    ov._taken, ov._avoid = [], list(pieces)
    eruption_flight.draw_marks(ov, pen)
    if "plate" not in drawn and ov._taken:
        drawn["tag"] = ov._taken[-1]
    return drawn


def _points_at(rect: pygame.Rect, arrow, target) -> bool:
    """Does a tag at `rect` whose arrow points `arrow` (square to an edge) point towards `target`?"""
    ax, ay = arrow
    return ((ay > 0 and target[1] >= rect.bottom) or (ay < 0 and target[1] < rect.top)
            or (ax > 0 and target[0] >= rect.right) or (ax < 0 and target[0] < rect.left))


@pytest.mark.parametrize("size", [(1024, 576), (1280, 720), (1600, 900), (1920, 1080)])
def test_her_tag_behind_a_real_hud_piece_keeps_off_every_piece_and_points_at_her(monkeypatch, size):
    """Review, round 2: with her caldera behind the jar, her tag was placed as if she were off screen, at the
    strip's height, so it sat on the jar's lid and its stage badge, its arrow pointing left. Now, behind any of
    the HUD's real edge pieces, her tag keeps off all of them and points at her: straight down from above the
    strip or the jar when she is behind them."""
    from game.scenes import eruption_tag
    from game.scenes import story_overlay as so
    from game.ui import kit
    told: list = []
    d, scene, ov, ui = _marks_frame(size, told)
    d.eruption.volcano.wake()
    pen = kit.Pen(ui)
    pieces = _real_hud_pieces(ov, pen, size)
    window = pygame.Rect(0, 0, pen.w, pen.h)
    floor = [r for r in pieces if r.bottom >= pen.h - so.HUD_EDGE_NEAR]
    assert any(r.w == pen.w for r in floor)                          # the strip is among them (and the jar)
    inset = eruption_tag.BEHIND_IN + 2
    for piece in pieces:
        corners = [(piece.x + inset, piece.y + inset), (piece.right - 1 - inset, piece.y + inset),
                   (piece.x + inset, piece.bottom - 1 - inset), (piece.right - 1 - inset, piece.bottom - 1 - inset)]
        for target in [piece.center] + corners:
            d.eruption.behind = False
            drawn = _marks_at(monkeypatch, d, ov, pen, target, pieces)
            assert "plate" not in drawn and "tag" in drawn, (piece, target)
            tag = drawn["tag"]
            assert window.contains(tag) and tag.collidelist(pieces) < 0, (piece, target, tag)
            if not ov._on_screen(pen, target, so.MARGIN):
                continue                                             # by the window's edge: the off-screen tag
            behind = eruption_tag.behind(pieces, target, False)
            rect, arrow, _ = eruption_tag.spot(pen, target, tag.size, behind, pieces)
            assert rect == tag and _points_at(tag, arrow, target), (piece, target, tag, arrow)
            if any(r in floor for r in behind):
                assert arrow == (0.0, 1.0) and all(tag.bottom <= r.top for r in behind), (piece, target, tag)


@pytest.mark.parametrize("size", [(1024, 576), (1920, 1080)])
def test_her_tag_off_screen_keeps_off_the_hud(monkeypatch, size):
    """Off screen all round the view, her tag steps along the edge (then in from it) till it is clear of the
    HUD's pieces: the jar stands above the tag's bottom line on the left."""
    from game.ui import kit
    told: list = []
    d, scene, ov, ui = _marks_frame(size, told)
    d.eruption.volcano.wake()
    pen = kit.Pen(ui)
    pieces = _real_hud_pieces(ov, pen, size)
    window = pygame.Rect(0, 0, pen.w, pen.h)
    for deg in range(0, 360, 10):
        a = math.radians(deg)
        target = (int(pen.w / 2 + pen.w * math.cos(a)), int(pen.h / 2 + pen.w * math.sin(a)))
        drawn = _marks_at(monkeypatch, d, ov, pen, target, pieces)
        assert "tag" in drawn, (deg, target)
        assert window.contains(drawn["tag"]) and drawn["tag"].collidelist(pieces) < 0, (deg, target, drawn["tag"])


def test_her_caldera_grazing_the_jar_does_not_flicker_between_plate_and_tag(monkeypatch):
    """Review, round 2: as her caldera grazed the jar's corner (its last column and row) her plate turned into the
    tag for one frame and back. She now goes behind a piece only BEHIND_IN px inside it and comes out BEHIND_OUT px
    outside it; and while her plate stays with her just inside, its leader stops short of the piece."""
    from game import config
    from game.scenes import eruption_tag
    from game.ui import kit
    if not config.HOOK_LANTERN:
        pytest.skip("no jar with the lantern switched off")
    told: list = []
    d, scene, ov, ui = _marks_frame((1600, 900), told)
    d.eruption.volcano.wake()
    pen = kit.Pen(ui)
    pieces = _real_hud_pieces(ov, pen, (1600, 900))
    jar = next(r for r in pieces if r.w < pen.w // 4 and r.bottom >= pen.h - 8 and r.left <= 8)
    edge = (jar.right - 1, jar.top)                                  # the jar's top right corner pixel

    def at(n: int) -> tuple[int, int]:                               # n px inside it (outside when negative)
        return edge[0] - n, edge[1] + n

    d.eruption.behind = False
    seen = []
    for n in (-6, 0, eruption_tag.BEHIND_IN - 1, eruption_tag.BEHIND_IN, 0, -eruption_tag.BEHIND_OUT,
              -eruption_tag.BEHIND_OUT - 1):
        drawn = _marks_at(monkeypatch, d, ov, pen, at(n), pieces)
        seen.append("plate" if "plate" in drawn else "tag")
        if "plate" in drawn:                                         # its leader never ends inside a piece
            assert not any(r.collidepoint(drawn["plate"]) for r in pieces), (n, drawn["plate"])
    assert seen == ["plate", "plate", "plate", "tag", "tag", "tag", "plate"]


def test_a_leader_to_a_caldera_just_under_a_piece_stops_short_of_it():
    from game.scenes import eruption_tag
    jar, strip = pygame.Rect(4, 218, 46, 68), pygame.Rect(0, 238, 512, 50)
    assert eruption_tag.stop_short((100, 150), (60, 200), [jar, strip]) == (60, 200)     # clear: to her
    end = eruption_tag.stop_short((100, 150), (48, 219), [jar, strip])
    assert not jar.collidepoint(end) and not strip.collidepoint(end)
    assert abs(end[0] - 48) + abs(end[1] - 219) <= 4                  # just outside, on the way to her
    end = eruption_tag.stop_short((300, 200), (200, 239), [jar, strip])
    assert not strip.collidepoint(end) and end[1] == strip.top - 1


def test_her_plates_leader_goes_round_a_title_card_in_its_way():
    """Her plate takes the first spot whose leader to her caldera crosses nothing drawn (the HUD's title card is
    among the edge pieces it keeps clear of), not merely the first spot clear of them."""
    from game.scenes import story_overlay as so
    from game.scenes import story_plates
    from game.ui import kit
    pygame.init()
    kit.set_window((1024, 576))
    pen = kit.Pen(pygame.Surface((1024, 576), pygame.SRCALPHA))
    ov = so.Overlay(SimpleNamespace(scene=SimpleNamespace(cam=SimpleNamespace(map_mode=False))))
    ov._taken, ov._avoid, ov._lines = [], [], []
    target = (120, 180)
    size = eruption_flight.plate_size()
    first = eruption_flight._spot(ov, pen, target, size, True)
    sx, sy = story_plates.edge_start(*first, size, target)
    mid = ((sx + target[0]) // 2, (sy + target[1]) // 2)
    card = pygame.Rect(mid[0] - 3, mid[1] - 3, 7, 7)       # across that leader, clear of the plate and of her
    assert not card.colliderect(pygame.Rect(*first, *size)) and not card.collidepoint(target)
    ov._avoid = [card]
    second = eruption_flight._spot(ov, pen, target, size, True)
    assert second != first
    seg = (*story_plates.edge_start(*second, size, target), *target)
    assert not card.clipline(*seg) and not card.colliderect(pygame.Rect(*second, *size))


def _hold_frame(size):
    """Warm Ground's descent in its 40 m circular orbit over her, the clock run out: the eruption hold, with a
    real Hud (its title card up) and camera, and the overlay that draws her plate."""
    from game.scenes import story_overlay as so
    from game.scenes.flight_camera import FlightCamera
    from game.ui import kit
    from game.ui.hud import Hud
    pygame.init()
    kit.set_window(size)
    d, scene = at("down")
    vent = T.IO_SITES["vent"]
    scene.world.place_in_orbit("io", T.IO_ORBIT_ALT_M, angle=vent.angle + 0.02)
    scene.hud = Hud(size)
    scene.feel = FakeFeel()
    scene.cam = FlightCamera(size)
    scene.cam.update(0.0, scene.world)
    scene.cam.snap()
    d.state.clock.left = 0.001
    fly(d, scene, 2 * DT)                                 # out, and she wakes the frame after (she follows the clock)
    assert d.phase == "leaving" and d.eruption.volcano.awake
    return d, scene, so.Overlay(d), pygame.Surface(size, pygame.SRCALPHA)


def _hold_draw(d, scene, ov, ui, marker=None) -> dict:
    """One frame drawn as FlightScene.draw does: the world (she tells the HUD where she is), the labels on the
    world out of the HUD's last frame, the HUD, then the overlay with her plate. What was drawn, logical: the
    labels as flight_labels.draw_markers returns them (where each was drawn, then where one wanted to be)."""
    from game.scenes import flight_labels
    from game.ui import kit
    from game.ui.state import HudState
    k = kit.k_for(ui.get_size())
    ui.fill((0, 0, 0, 0))
    d.draw_world(_Particles())
    hud = scene.hud
    labels = flight_labels.draw_markers(ui, scene.cam.camera, [marker] if marker else [], hud.occupied())
    hud.keep_clear([], labels)
    hud.draw(ui, HudState(
        body_name="Io", situation="orbiting", altitude=40.0, speed=10.9, vertical_speed=0.0, horizontal_speed=10.9,
        apoapsis_alt=40.0, periapsis_alt=40.0, time_to_ap=24.0, fuel_frac=0.12, throttle=0.0, twr=38.1,
        delta_v=44.0, clock_label="ERUPTION", clock_seconds=0.0, clock_text="00:00", clock_countdown=True,
        title_text=text.MARMALADE_TITLE, title_sub=text.MARMALADE_TITLE_SUB, title_alpha=1.0))
    drawn: dict = {"labels": [pygame.Rect(r.x // k, r.y // k, -(-r.right // k) - r.x // k,
                                          -(-r.bottom // k) - r.y // k) for r in labels]}
    real = eruption_flight.draw_plate

    def plate(dest, k_, rect, end, hot=False):
        drawn["plate"], drawn["end"] = pygame.Rect(rect), end
        return real(dest, k_, rect, end, hot)
    eruption_flight.draw_plate = plate
    try:
        ov.draw(ui)
    finally:
        eruption_flight.draw_plate = real
    return drawn


def test_at_1920x1080_her_plate_and_leader_keep_clear_of_the_high_label_in_the_hold():
    """Review of 2026-12-05: in Warm Ground's eruption hold at 1920x1080 (the 40 m circular descent orbit) the
    lander's "HIGH 40 m" label stood above its ring right on her caldera, and her plate's leader ended inside it,
    between "40" and "m". While her plate shows it reserves a box round her caldera on the HUD (caldera_box), so
    the label takes another side of its ring, and her plate and its leader keep clear of the labels on the world
    (world_labels): neither crosses it, frame after frame."""
    from game.scenes import flight_labels, story_plates
    from game.ui import kit
    size = (1920, 1080)
    d, scene, ov, ui = _hold_frame(size)
    k = kit.k_for(size)
    assert k == 3
    pen = kit.Pen(ui)
    caldera = ov._screen(pen, *d.eruption.volcano.caldera_point(scene.world.time))
    assert ov._on_screen(pen, caldera, 8)
    for _ in range(3):                                    # the hold under way: the title card settled, her plate up
        _hold_draw(d, scene, ov, ui)
    # HIGH's ring just below her, its label's first place above it, over her caldera (as in the review's frame)
    th = flight_labels._marker_text("HIGH 40 m", (255, 255, 255), k).get_height()
    gap = scene_tuning.MARKER_RADIUS_PX + scene_tuning.MARKER_LABEL_GAP_PX
    marker = flight_labels.Marker(caldera[0] * k + 5 * k, caldera[1] * k + gap + th - 5 * k, "HIGH 40 m",
                                  (255, 255, 255), away=(0.0, -1.0))
    frames = [_hold_draw(d, scene, ov, ui, marker) for _ in range(4)]
    for drawn in frames:
        assert len(drawn["labels"]) == 2, (drawn["labels"], caldera)     # drawn, not at its first place (on her)
        (label, wanted), plate, end = drawn["labels"], drawn["plate"], drawn["end"]
        assert wanted.collidepoint(caldera)               # its first place, on her: it took another
        assert not label.colliderect(eruption_flight.caldera_box(caldera)), (label, caldera)
        assert end == caldera and not plate.colliderect(label), (plate, label)
        sx, sy = story_plates.edge_start(plate.x, plate.y, plate.size, end)
        assert not label.clipline(sx, sy, *end), (plate, label, end)
        assert not label.inflate(2 * kit.ARROW_LEN, 2 * kit.ARROW_LEN).collidepoint(end)    # nor its arrowhead
    assert all(f["labels"] == frames[0]["labels"] and f["plate"] == frames[0]["plate"] for f in frames)  # steady


def test_world_labels_are_what_the_flight_told_the_hud():
    """The labels the flight wrote on the world, logical and unpadded, read back from Hud.keep_clear (the
    vessel's and its markers' own rects left out); none from a HUD that was told none, or from no HUD."""
    from game.ui import kit, style
    from game.ui.hud import Hud
    pygame.init()
    kit.set_window((1920, 1080))
    hud = Hud((1920, 1080))
    assert eruption_flight.world_labels(hud) == [] and eruption_flight.world_labels(None) == []
    hud.keep_clear([pygame.Rect(900, 500, 30, 30)], [pygame.Rect(477, 600, 189, 51), pygame.Rect(1359, 387, 183, 54)])
    assert eruption_flight.world_labels(hud) == [pygame.Rect(159, 200, 63, 17), pygame.Rect(453, 129, 61, 18)]
    assert style.HUD_CLEAR_PAD > 0
    hud.keep_clear([pygame.Rect(900, 500, 30, 30)])
    assert eruption_flight.world_labels(hud) == []


def test_her_plate_tries_her_other_side_when_a_label_is_across_every_leader_on_her_far_side():
    """Only where no camp's plate is up (the hold; `other`): her far side first, then the other, before a leader
    across a label; with the step's call-outs up, the far side only (the camp's leader is not crossed)."""
    from game.scenes import story_overlay as so
    from game.scenes import story_plates
    from game.ui import kit
    pygame.init()
    kit.set_window((1024, 576))
    pen = kit.Pen(pygame.Surface((1024, 576), pygame.SRCALPHA))
    ov = so.Overlay(SimpleNamespace(scene=SimpleNamespace(cam=SimpleNamespace(map_mode=False))))
    ov._taken, ov._avoid, ov._lines = [], [], []
    target = (300, 200)
    size = eruption_flight.plate_size()
    bar = pygame.Rect(target[0] - 20, 80, 6, 300)                 # a label stood across her left
    far = eruption_flight._spot(ov, pen, target, size, True)
    assert far[0] + size[0] <= target[0]                           # nothing in the way: her far side (left)
    moved = eruption_flight._spot(ov, pen, target, size, True, [bar], other=True)
    assert moved[0] > target[0]                                    # the other side, clear of it
    seg = (*story_plates.edge_start(*moved, size, target), *target)
    assert not bar.inflate(2, 2).clipline(*seg) and not bar.colliderect(pygame.Rect(*moved, *size))
    kept = eruption_flight._spot(ov, pen, target, size, True, [bar])
    assert kept == far                                             # no other side: as before (under the label)


def test_the_climb_is_not_pulled_up_when_she_wakes():
    d, scene = at("up")
    fly(d, scene, 0.2)
    d.state.clock.left = 0.01
    fly(d, scene, 0.2)
    assert d.phase != "leaving" and not isinstance(scene.autopilot, eruption_flight.PullUp)


# ----------------------------------------------------------------------------
# a landed start is never made on her cone
# ----------------------------------------------------------------------------
def _from_camp_m(world) -> float:
    io = world.vessel.body
    return math.remainder(world.vessel.up_angle() - T.IO_SITES["camp"].angle, 2.0 * math.pi) * io.radius


@pytest.mark.parametrize("past", [14.0, 18.0, 24.0])
def test_a_descent_that_rests_on_her_cone_leaves_the_climb_at_the_camp(past):
    io = io_system().get("io")
    on_her = T.IO_SITES["camp"].angle + past / io.radius
    kept = missions.mission_world("io_lander")
    kept.place_landed("io", on_her)
    d, scene = at("up", rest=("io", on_her), kept=kept)          # straight on from the descent
    assert scene.world is not kept and scene.world.vessel.landed
    assert abs(_from_camp_m(scene.world)) < 0.5
    d, scene = at("up", rest=("io", on_her))                     # a resumed run: StoryState.rest only
    assert abs(_from_camp_m(scene.world)) < 0.5
    assert d.landing_place(scene.world) == ("io", T.IO_SITES["camp"].angle)


def test_a_descent_that_rests_short_of_the_camp_is_kept_where_it_stands():
    io = io_system().get("io")
    short = T.IO_SITES["camp"].angle - 2.0 / io.radius           # an X on the mark
    kept = missions.mission_world("io_lander")
    kept.place_landed("io", short)
    d, scene = at("up", rest=("io", short), kept=kept)
    assert scene.world is kept
    d, scene = at("up", rest=("io", short))
    assert _from_camp_m(scene.world) == pytest.approx(-2.0, abs=0.3)
