"""Marmalade, Warm Ground's volcano next door: her place, her stage on the clock, her eruption, her pictures.

Headless: real worlds and the real story director with a stand-in flight scene (as tests/test_story_director.py
drives it), no window and no GL.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from game import theme
from game.content.story import flow as engine
from game.content.story import stories, text
from game.content.story import tuning as T
from game.content.story.clock import Clock
from game.content.story.script import load
from game.render import particles as P
from game.saves import SaveStore
from game.scenes import eruption, io_volcano, mars_base
from game.scenes import story_director as sd
from game.scenes import story_stage
from game.scenes import tuning as scene_tuning
from game.scenes.flight_effects import ScreenFeel
from game.scenes.session import Session
from game.scenes.story_flow import StoryFlow
from game.sim import generate_system, missions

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
    # the scripted descent comes to rest 8 to 30 m short of the camp (clockwise): never inside her cone
    for short in (8.0, 30.0):
        assert abs(-short - along) > half_cone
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


def at(beat: str):
    state = engine.start(STORY)
    b = engine.story_of(state).beat(beat)
    state.beat = b.id
    state.start_quest(b.quest)
    d = sd.StoryDirector(StoryFlow(FakeApp(), state))
    return d, FakeScene(d)


def fly(d, scene, seconds: float) -> bool:
    world = scene.world
    for _ in range(int(round(seconds / DT))):
        before = world.time
        world.step(DT)
        if d.update(DT, world.time - before, world.drain_events()):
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
