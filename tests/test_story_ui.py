"""Story mode's screens, headless: portraits, the evidence board, the dialogue strip and the story scene.

No window and no GL: the scene runs against a stand-in App and draws onto a
plain Surface (its backdrop needs the real renderer and is not drawn here;
tools render it hidden). Every entry knot of both stories is played and drawn
at the three logical canvases (1280x720, 1024x576, 1920x1080).
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game.audio import AudioEngine  # noqa: E402
from game.content.story import flow, stories  # noqa: E402
from game.content.story.cast import MOOD_FLAME  # noqa: E402
from game.content.story.records import StoryProgress  # noqa: E402
from game.content.story.script import Line, Menu, load  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.ui import dialogue, evidence, kit, portraits  # noqa: E402

SIZES = ((1280, 720), (1024, 576), (1920, 1080))
STORY_IDS = stories.STORY_ORDER


@pytest.fixture(autouse=True)
def _pygame():
    pygame.font.init()
    yield


def _blocks_uniform(surf: pygame.Surface, k: int) -> bool:
    rgba = np.dstack([pygame.surfarray.array3d(surf), pygame.surfarray.array_alpha(surf)])
    w, h = surf.get_size()
    blocks = rgba[: w // k * k, : h // k * k].reshape(w // k, k, h // k, k, 4)
    return bool((blocks == blocks[:, :1, :, :1, :]).all())


def _members():
    return [m for sid in STORY_IDS for m in stories.get(sid).cast.values() if m.portrait]


# ------------------------------------------------------------------ typing
def test_typewriter_types_at_its_pace_and_finishes():
    tw = dialogue.Typewriter(90, 45.0)
    assert tw.shown == 0 and not tw.done
    assert tw.update(1.0) == 45
    tw.finish()
    assert tw.done and tw.shown == 90
    assert dialogue.Typewriter(0, 45.0).done


# ------------------------------------------------------------------ portraits
@pytest.mark.parametrize("member", _members(), ids=lambda m: f"{m.story}.{m.key}")
def test_every_portrait_is_pixel_art_and_mood_shows(member):
    calm = portraits.figure(member, MOOD_FLAME["calm"], 0.5)
    alpha = pygame.surfarray.array_alpha(calm)
    assert calm.get_size() == (portraits.INNER_W, portraits.INNER_H)
    assert set(np.unique(alpha)) <= {0, 255}                      # every pixel on or off
    if member.flame is not None or member.helmet is not None:     # a mood changes the part (the radio has none)
        small = portraits.figure(member, MOOD_FLAME["small"], 0.5)
        assert pygame.image.tobytes(calm, "RGBA") != pygame.image.tobytes(small, "RGBA")
    for k in (1, 2, 3):
        surf = pygame.Surface((portraits.FRAME_W * k, portraits.FRAME_H * k), pygame.SRCALPHA)
        portraits.draw_portrait(kit.Pen(surf, k), 0, 0, member, MOOD_FLAME["glad"], 1.3, 1.0, "4")
        assert _blocks_uniform(surf, k)


def test_a_flame_portrait_moves_while_talking():
    tallow = stories.get("frost_morning").cast["TALLOW"]
    frames = {pygame.image.tobytes(portraits.figure(tallow, MOOD_FLAME["calm"], i / 10, 1.0), "RGBA")
              for i in range(10)}
    assert len(frames) > 3


# ------------------------------------------------------------------ the strip
@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("sid", STORY_IDS)
def test_every_line_and_menu_fits_the_strip(size, sid):
    lay = dialogue.Layout.for_canvas(*kit.logical_size(size))
    script = load(stories.get(sid).script_path)
    cast = stories.get(sid).cast
    face = kit.fonts.pixel_face(1)
    for knot in script.knots.values():
        for node in knot.nodes:
            if isinstance(node, Line):
                narrator = cast[node.speaker].portrait is None
                assert len(lay.wrap(node.text, narrator)) <= dialogue.MAX_ROWS, node.line_id
            elif isinstance(node, Menu):
                rows = len(node.choices)
                assert dialogue.CHOICE_TOP + rows * dialogue.CHOICE_PITCH <= dialogue.STRIP_H
                for c in node.choices:
                    room = lay.text_w - kit.CIRCLE_D - kit.CALLOUT_GAP - kit.KEY_H - 5
                    assert face.width(c.text) <= room, c.text


# ------------------------------------------------------------------ the board
@pytest.mark.parametrize("size", [(640, 360), (512, 288)])
@pytest.mark.parametrize("shown,demo", [("chart_all", None), ("chart_damaged", None), ("stiff_seal", "seal_cup"),
                                        (None, "seal_squeeze"), (None, None)])
def test_the_board_stays_inside_its_sheet(size, shown, demo):
    w, h = size
    held = ["stiff_seal", "chart_damaged", "chart_all"] if demo != "seal_squeeze" else []
    diagram = "demo" if demo else "chart" if shown in evidence.CHARTS else None
    r = evidence.board_rect(w, h, 59, h - dialogue.STRIP_H - 6, len(held), diagram)
    assert r.right <= w and r.bottom <= h - dialogue.STRIP_H
    surf = pygame.Surface(size, pygame.SRCALPHA)
    evidence.draw_board(kit.Pen(surf, 1), r, ("stiff_seal", "chart_damaged", "chart_all"), held, shown, demo, 9.0)
    alpha = pygame.surfarray.array_alpha(surf)
    outside = alpha.copy()
    outside[r.x:r.right, r.y:r.bottom] = 0
    assert not outside.any()
    assert set(np.unique(alpha)) <= {0, 255}


def test_the_charts_show_their_flights():
    from game.content.story import evidence as ev
    assert len(ev.chart_points("chart_all")) > len(ev.chart_points("chart_damaged")) > 0
    a = pygame.Surface((640, 360), pygame.SRCALPHA)
    b = pygame.Surface((640, 360), pygame.SRCALPHA)
    r = pygame.Rect(10, 10, 240, 150)
    evidence.draw_chart(kit.Pen(a, 1), r, "chart_all")
    evidence.draw_chart(kit.Pen(b, 1), r, "chart_damaged")
    assert pygame.image.tobytes(a, "RGBA") != pygame.image.tobytes(b, "RGBA")


# ------------------------------------------------------------------ the scene
class _Renderer:
    exposure = 1.0

    def set_terrain(self, *_a) -> None:
        pass

    def release_sprite(self, *_a) -> None:
        pass


class _App:
    """Just what StoryScene uses: no window, no GL. Flights are passed over (there is no story_flight)."""

    def __init__(self, size=(1280, 720)):
        self.size = size
        self.renderer = _Renderer()
        self.audio = AudioEngine(enabled=False)
        self.session = Session.start()
        self.options = SimpleNamespace(story=None)
        self.scene = None
        self.quitted = False
        self.switched: list[str] = []

    def has_scene(self, name: str) -> bool:
        return name == "story"

    def switch(self, name: str, **kwargs) -> None:
        from game.scenes.story import StoryScene
        self.switched.append(name)
        scene = StoryScene()
        scene.enter(self, **kwargs)
        self.scene = scene

    def quit(self) -> None:
        self.quitted = True


def _press(scene, key) -> None:
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))


def _draw(app) -> None:
    surf = pygame.Surface(app.size, pygame.SRCALPHA)
    sc = app.scene
    pen = kit.Pen(surf)
    if sc.card is not None:
        dialogue.draw_card(pen, sc.card)
    elif sc.player is not None:
        sc._draw_scene(pen)
        lay = sc.lay
        strip = pygame.surfarray.array_alpha(surf)[:, lay.strip_top * pen.k:]
        assert strip.all()                                        # the strip is drawn edge to edge
    assert set(np.unique(pygame.surfarray.array_alpha(surf))) <= {0, 255}


def _play(app, choose=0, limit=4000) -> list[str]:
    """Play the run to its card: Space through lines, a choice from each menu. Returns knots seen."""
    seen = []
    for _ in range(limit):
        sc = app.scene
        if sc.card is not None:
            return seen
        sc.update(1 / 60)
        sc = app.scene
        p = sc.player
        if p is None:
            continue
        if p.runner.knot not in seen:
            seen.append(p.runner.knot)
            _draw(app)
        if p.menu is not None:
            _press(sc, pygame.K_1 + min(choose, len(p.menu.choices) - 1))
            _draw(app)
        else:
            _press(sc, pygame.K_SPACE)
    raise AssertionError("the run never reached its card")


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("sid", STORY_IDS)
def test_a_whole_run_reaches_the_card_and_is_saved(size, sid):
    app = _App(size)
    app.switch("story", story=sid)
    seen = _play(app)
    sc = app.scene
    story = stories.get(sid)
    assert seen[0] == story.first_beat.knot
    assert sc.state.finished and sc.state.ending in story.endings
    _draw(app)
    progress = StoryProgress.from_dict(app.session.stories)
    assert progress.record(sid).runs == 1 and progress.current is None
    _press(sc, pygame.K_r)                                        # play it again: a fresh run
    assert app.scene.card is None and app.scene.state.beat == story.first_beat.id
    _press(app.scene, pygame.K_RETURN)
    assert app.scene.card is None


def _opens_on(script, knot: str) -> set[str]:
    """The knots a scene entered at `knot` can open on: the knot itself, or, for a knot that only routes (no
    line and no menu: Warm Ground's ending_sheltered is @ending and two jumps), the knots it jumps to."""
    nodes = script.knots[knot].nodes
    if any(isinstance(n, (Line, Menu)) for n in nodes):
        return {knot}
    out = {knot}
    for n in nodes:
        target = getattr(n, "target", None)
        if target is not None and target in script.knots:
            out |= _opens_on(script, target)
    return out


@pytest.mark.parametrize("sid", STORY_IDS)
def test_every_entry_knot_plays_and_draws_at_every_size(sid):
    story = stories.get(sid)
    script = load(story.script_path)
    for size in SIZES:
        for beat in (b for b in story.beats if b.kind == "scene"):
            app = _App(size)
            state = flow.start(sid)
            state.beat = beat.id
            if sid == "frost_morning":
                state.add_evidence("stiff_seal")
            app.switch("story", state=state)
            sc = app.scene
            assert sc.player is not None and sc.player.runner.knot in _opens_on(script, beat.knot)
            opened = sc.player.runner.knot
            for _ in range(60):
                if app.scene.player is None or app.scene.player.runner.knot != opened:
                    break
                app.scene.update(0.25)
                _draw(app)
                p = app.scene.player
                if p is not None and p.menu is not None:
                    _press(app.scene, pygame.K_1)
                else:
                    _press(app.scene, pygame.K_SPACE)
                    _press(app.scene, pygame.K_SPACE)


def test_every_game_command_in_the_scripts_is_handled():
    from game.scenes.story import ScenePlayer
    verbs = set()
    for sid in STORY_IDS:
        story = stories.get(sid)
        script = load(story.script_path)
        verbs |= {n.verb for k in script.knots.values() for n in k.nodes
                  if hasattr(n, "verb") and not n.builtin}
        for knot in story.scene_knots:
            state = flow.start(sid)
            state.add_evidence("stiff_seal") if sid == "frost_morning" else None
            p = ScenePlayer(story, state, script, knot)
            p.next()
            for _ in range(200):
                if p.done:
                    break
                if p.menu is not None:
                    p.choose(0)
                elif p.wait > 0:
                    p.update(p.wait + 0.01)
                else:
                    p.next()
            assert p.done, knot
    assert verbs <= {"backdrop", "title", "wait", "quest", "evidence", "show", "demo", "ending", "spend"}


def test_the_meltwater_cup_puts_the_stiff_seal_on_the_board():
    from game.scenes.story import ScenePlayer
    story = stories.get("frost_morning")
    state = flow.start("frost_morning")
    state.add_evidence("stiff_seal")
    p = ScenePlayer(story, state, load(story.script_path), "meeting")
    p.next()
    while p.menu is None:
        p.next()
    first = [c.text for c in p.menu.choices]
    p.choose(0)                                                   # the seal comes first when it was earned
    assert p.demo == "seal_cup" and p.shown == "stiff_seal" and p.board
    assert "seal" in first[0].lower()


def test_escape_keeps_the_run_and_numbers_pick_choices():
    app = _App()
    state = flow.start("red_dust")
    state.beat = "boarding"
    app.switch("story", state=state)
    sc = app.scene
    for _ in range(10):
        if sc.player.menu is not None:
            break
        _press(sc, pygame.K_SPACE)
        _press(sc, pygame.K_SPACE)
    assert sc.player.menu is not None
    _press(sc, pygame.K_2)                                        # "No time, Pip!"
    assert sc.state.get("took_rock") == 0
    assert sc.on_escape() is False                                # no menu scene here: the App quits
    saved = StoryProgress.from_dict(app.session.stories)
    assert saved.current is not None and saved.current.beat == "boarding"


# ------------------------------------------------------------------ 2026-11-28 playtest fixes
def test_dawn_during_the_meeting_boils_the_kettle_at_the_next_choice():
    """The meeting does not spend the clock (it runs only in flight), but a clock that is out still boils the
    kettle at the next choice (Beat.out_knot), and Sconce decides with what has been shown."""
    app = _App()
    app.switch("story", story="frost_morning", beat="meeting")
    sc = app.scene
    assert flow.current(sc.state).out_knot == "kettle_boils"
    for _ in range(10):
        if sc.player.menu is not None:
            break
        _press(sc, pygame.K_SPACE)
        _press(sc, pygame.K_SPACE)
    assert sc.player.menu is not None
    left = sc.state.clock.left
    for _ in range(120):
        sc.update(1 / 60)
    assert sc.player.menu is not None and sc.state.clock.left == left    # talk holds the clock: the choice stays
    sc.state.clock.left = 0.0                                     # out already (a save, or a future flight before it)
    sc.update(1 / 60)
    assert sc.state.clock.out and sc.player.menu is None
    assert sc.player.runner.knot == "kettle_boils" and sc.player.line.speaker == "NARRATOR"
    _draw(app)
    for _ in range(20):
        if flow.current(sc.state).id != "meeting":
            break
        _press(sc, pygame.K_SPACE)
        _press(sc, pygame.K_SPACE)
    assert flow.current(sc.state).id == "launched" and sc.state.get("held") == 0


@pytest.mark.parametrize("size", SIZES)
def test_a_narrator_line_stops_short_of_the_next_key(size):
    """The dedication ran into the [SPACE] cap that shares its first row."""
    w, h = kit.logical_size(size)
    lay = dialogue.Layout.for_canvas(w, h)
    cap_x = w - dialogue.EDGE - kit.keycap(dialogue.label("next_key"), 1).get_width()
    script = load(stories.get("frost_morning").script_path)
    lines = [n.text for n in script.knots["credits"].nodes if isinstance(n, Line) and n.speaker == "NARRATOR"]
    assert any(len(t) > 90 for t in lines)
    for text in lines:
        for row in lay.wrap(text, narrator=True):
            assert dialogue.text_x(lay, True) + kit.text_width(row) < cap_x - 4, (size, row)


def test_the_clock_is_put_away_once_an_ending_plays():
    app = _App()
    app.switch("story", story="frost_morning", beat="shop")
    assert app.scene._shows_clock()
    app.switch("story", story="frost_morning", beat="ending_held")
    assert not app.scene._shows_clock()
    _draw(app)


@pytest.mark.parametrize("ending, stamped", [("snug", False), ("rescued", True)])
def test_new_best_is_only_stamped_on_the_best_ending(ending, stamped):
    app = _App()
    state = flow.start("red_dust")
    state.beat = f"ending_{ending}"
    app.switch("story", state=state)
    _play(app)
    card = app.scene.card
    assert app.scene.state.ending == ending and card.new_best is stamped
