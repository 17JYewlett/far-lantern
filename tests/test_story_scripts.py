"""The real scripts: both parse and lint clean, every meeting path is walked, and each story plays through."""
from __future__ import annotations

import pytest

from game.content.story import flow, stories
from game.content.story.lint import check_file
from game.content.story.runner import End, MenuBeat, Runner
from game.content.story.script import Command, Line, load
from game.content.story.state import StoryState

IDS = list(stories.STORY_ORDER)
MAX_PATHS = 5000


def script_of(story_id: str):
    path = stories.get(story_id).script_path
    if not path.exists():
        pytest.skip(f"{path.name} is not written yet")
    return load(path)


@pytest.mark.parametrize("story_id", IDS)
def test_the_script_parses_and_lints_clean(story_id):
    script = script_of(story_id)
    assert [str(p) for p in check_file(stories.get(story_id).script_path)] == []
    ids = [ln.line_id for ln in script.lines()]
    assert len(ids) == len(set(ids)) and all(i.startswith(story_id + ".") for i in ids)


def test_only_the_two_story_scripts_remain():
    folder = stories.get("frost_morning").script_path.parent
    assert sorted(p.stem for p in folder.glob("*.story")) == sorted(IDS)


# ------------------------------------------------------------------ the meeting, walked path by path
def _walk(script, knot: str, state: StoryState):
    """Every complete path, unmerged: (choices taken, evidence shown, final variables)."""
    shows = stories.get("frost_morning").demo_shows
    out, todo = [], [(Runner(script, state.copy(), knot), (), frozenset())]
    while todo:
        assert len(out) < MAX_PATHS, "the meeting has more paths than a player could try"
        r, taken, shown = todo.pop()
        while True:
            beat = r.step()
            if isinstance(beat, Command) and beat.verb == "show":
                assert r.state.has_evidence(beat.args[0]), (taken, beat)
                shown |= {beat.args[0]}
            elif isinstance(beat, Command) and beat.verb == "demo" and beat.args[0] in shows:
                assert r.state.has_evidence(shows[beat.args[0]]), (taken, beat)
                shown |= {shows[beat.args[0]]}
            elif isinstance(beat, MenuBeat):
                for c in beat.choices:
                    fork = r.copy()
                    fork.choose(c.index)
                    todo.append((fork, taken + (c.target,), shown))
                break
            elif isinstance(beat, End):
                out.append((taken, shown, dict(r.state.vars)))
                break
    return out


@pytest.mark.parametrize("with_seal", [True, False])
def test_every_meeting_path_holds_only_with_the_seal_and_the_full_chart(with_seal):
    script = script_of("frost_morning")
    state = StoryState.new("frost_morning")
    if with_seal:
        state.add_evidence("stiff_seal")
    paths = _walk(script, "meeting", state)
    assert paths
    held = [p for p in paths if p[2].get("held") == 1]
    assert all(p[2].get("held", 0) in (0, 1) for p in paths)
    assert all({"stiff_seal", "chart_all"} <= p[1] for p in held), [p[0] for p in held]
    assert bool(held) is with_seal
    if with_seal:
        assert any(p[2].get("held") == 0 for p in paths)             # the case can still be lost


def test_the_trap_alone_never_holds_the_launch():
    script = script_of("frost_morning")
    state = StoryState.new("frost_morning")
    state.add_evidence("stiff_seal")
    for taken, shown, final in _walk(script, "meeting", state):
        if "chart_damaged" in shown and "chart_all" not in shown:
            assert final.get("held") == 0, taken


# ------------------------------------------------------------------ playing each story through
def _play_scene(script, state: StoryState, knot: str, prefer: tuple[str, ...]) -> list[str]:
    """Run a scene to its END, choosing the first preferred target on offer (else the first choice)."""
    r = Runner(script, state, knot)
    seen = []
    for _ in range(500):
        beat = r.step()
        if isinstance(beat, End):
            return seen
        if isinstance(beat, MenuBeat):
            pick = next((c for p in prefer for c in beat.choices if c.target == p), beat.choices[0])
            r.choose(pick.index)
        elif isinstance(beat, Line):
            seen.append(beat.line_id)
    raise AssertionError(f"the '{knot}' scene never ended")


def _play(story_id: str, prefer=(), clock_out_at: str | None = None) -> StoryState:
    script = script_of(story_id)
    state = flow.start(story_id)
    for _ in range(50):
        beat = flow.current(state)
        if beat.kind == "card":
            flow.advance(state)
            return state
        if beat.id == clock_out_at:
            state.spend(state.clock.left)
        if beat.kind == "scene":
            assert _play_scene(script, state, beat.knot, prefer), beat.id        # every scene says something
            flow.advance(state, "done")
        else:
            flow.advance(state, "interrupted" if flow.interrupted(state) else "done")
    raise AssertionError("the story never reached its card")


@pytest.mark.parametrize("story_id, prefer, clock_out_at, ending", [
    ("frost_morning", ("show_seal", "show_chart_all"), None, "held"),
    ("frost_morning", ("show_chart_damaged", "ask_tallow"), None, "pulled_away"),
    ("frost_morning", (), "cold_soak", "pulled_away"),                        # dawn first: too_late
    ("red_dust", (), None, "rescued"),
    ("red_dust", ("rock_yes",), "down", "snug"),
    ("red_dust", ("rock_no",), "up", "snug"),
])
def test_each_story_plays_through_to_its_ending(story_id, prefer, clock_out_at, ending):
    state = _play(story_id, prefer, clock_out_at)
    assert state.finished and state.ending == ending


@pytest.mark.parametrize("story_id", IDS)
def test_every_radio_knot_plays_cleanly_and_only_speaks(story_id):
    script = script_of(story_id)
    state = StoryState.new(story_id)
    for knot in stories.get(story_id).radio_knots:
        for _ in range(3):                                                    # counters in radio knots move on
            r = Runner(script, state, knot)
            beats = []
            while not isinstance(beat := r.step(), End):
                beats.append(beat)
            assert beats and all(isinstance(b, Line) for b in beats), knot
