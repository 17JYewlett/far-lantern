"""Story mode across scenes: one run of one story, beat by beat, from the menu back to the menu.

    start_story(app, "red_dust")          the menu's entry point (game/scenes/menu.py, --story NAME)
    app.switch("story_flight", state=state, progress=progress)     a flight beat (StoryFlightScene)
    app.session.story                     the run being played (a StoryFlow), between scenes

A story is a list of beats (the story engine, game/content/story/flow.py): a
scene, a flight, a scene, a flight or an ending, then the story card. Two
scenes play them, handing the run (its StoryState and StoryProgress) to each
other at every change of kind:

    scene, card   "story" (game/scenes/story.py): plays scene beats one after another, the meeting's
                  two outcomes, too_late and the endings, and the card; at a flight beat it switches to
                  FLIGHT_SCENE with state= and progress=
    flight        FLIGHT_SCENE, StoryFlightScene below: the flight scene with a StoryDirector
                  (story_director.py); when the flight is over it switches back to "story"

The order, the branches (held or not, too_late when dawn comes before the
meeting, ending_snug when the storm comes first), the clock and the rewards
are the engine's. The clock runs only in flight: a scene counts its time into
the run's (StoryState.pass_time) and the clock holds. This module keeps what a flight needs across the scenes
between flights in a StoryFlow (app.session.story): the sandbox session the
flights fly in, and the rocket the last flight left standing (`kept_world`:
the lander where 'down' left it for the climb home, or where a far landing
stopped for a hop; a landed start takes it, StoryDirector.build_world). It
saves the run after every beat and every failure (session.save_story;
screenshot runs keep an in-memory store), so a route's count (Beat.on_fail)
survives a trip to the menu. With no "story" scene, a scene beat is played with no
screen (`play_scene`) so a story can always be finished.
"""
from __future__ import annotations

from typing import Any, Callable

from game import config
from game.content.story import flow as engine
from game.content.story import paths, stories, tuning
from game.content.story.model import Beat
from game.content.story.records import StoryProgress
from game.content.story.runner import End, MenuBeat, Runner
from game.content.story.script import Command, Line, Script, load
from game.content.story.state import StoryState
from game.saves import SaveStore
from game.scenes.flight import FlightScene
from game.scenes.session import Session

STORY_SCENE = "story"                      # scene beats and the card (game/scenes/story.py)
FLIGHT_SCENE = "story_flight"              # flight beats: StoryFlightScene (game.app.SCENES must list it)
MENU_SCENES = ("menu", "build", "flight")  # where a run goes when it ends with no story scene: the first there
MENU_PAGE = "stories"                      # the menu opens on its story picker
SCENE_STEP_LIMIT = 2000                    # play_scene: beats in one scene before it is called a loop

_SCRIPTS: dict[str, Script] = {}           # parsed scripts by story id (they never change while running)


def script_for(story_id: str) -> Script:
    """The story's parsed script (read once)."""
    if story_id not in _SCRIPTS:
        _SCRIPTS[story_id] = load(stories.get(story_id).script_path)
    return _SCRIPTS[story_id]


def start_story(app: Any, story_id: str, seed: int | None = None, *, resume: bool = True) -> "StoryFlow":
    """Begin (or resume, at the start of its saved beat) a run of a story and enter that beat.
    Raises KeyError for an unknown story."""
    stories.get(story_id)
    progress = app.session.story_progress()
    current = progress.current
    if resume and current is not None and current.story == story_id and not current.finished:
        state = current
    else:
        state = engine.start(story_id)
    run = StoryFlow(app, state, progress, seed=seed)
    app.session.story = run
    run.save()
    run.go()
    return run


def run_for(app: Any, state: StoryState | None, progress: StoryProgress | None = None,
            seed: int | None = None) -> "StoryFlow":
    """The session's run if it is this state's (it keeps the landed lander and the sandbox), else a new one."""
    run = getattr(app.session, "story", None)
    if isinstance(run, StoryFlow) and (state is None or run.state is state):
        if progress is not None:
            run.progress = progress
        return run
    if state is None:
        raise ValueError("a story flight needs the run's StoryState (state=)")
    run = StoryFlow(app, state, progress, seed=seed)
    app.session.story = run
    return run


class StoryFlow:
    """One story run, kept in app.session.story while it is being played."""

    def __init__(self, app: Any, state: StoryState, progress: StoryProgress | None = None,
                 seed: int | None = None) -> None:
        self.app = app
        self.state = state
        self.story = stories.get(state.story)
        self.script = script_for(self.story.id)
        self.progress = progress if progress is not None else app.session.story_progress()
        self.seed = config.DEFAULT_SEED if seed is None else int(seed)
        self.session = self._sandbox()
        self.kept_world = None             # the rocket the last flight left standing, for a landed start
        self.log: list[tuple[str, str, float]] = []    # (beat, outcome, run time then), for tools

    def _sandbox(self) -> Session:
        """The session story flights fly in: in memory, the opening and the title seen, the awake list."""
        real = self.app.session
        sandbox = Session.start(SaveStore(None), self.seed)
        sandbox.seen_opening = True
        sandbox.title_shown = True         # the game's big title belongs to free flight's first climb
        sandbox.awake = dict(getattr(real, "awake", {}) or {})
        sandbox.clock = getattr(real, "clock", 0.0)
        return sandbox

    # ------------------------------------------------------------------ queries
    @property
    def beat(self) -> Beat:
        return engine.current(self.state)

    def spend(self, seconds: float) -> tuple[str, ...]:
        """Spend the clock: only a flight does (the director, sim seconds, or real seconds when the flight
        sets `Flight.warp_spends_clock = False`). Scenes count their time with `state.pass_time`."""
        return self.state.spend(seconds)

    # ------------------------------------------------------------------ moving on
    def advance(self, outcome: str = "done", reason: str | None = None) -> Beat | None:
        """Finish the current beat with one of the engine's outcomes, save, and return the beat now
        being played. `reason`: a failure's (a route counted by fail() is taken). The story card counts
        the run itself (records.StoryProgress.finish)."""
        before = self.beat.id
        nxt = engine.advance(self.state, outcome, reason=reason)
        self.log.append((before, outcome, self.state.elapsed))
        self.save()
        return nxt

    def fail(self, reason: str) -> Beat | None:
        """A flight attempt failed for this reason: count it (flow.fail), save, and return the beat a route
        sends the run to (Beat.on_fail), or None when the flight is flown again."""
        target = engine.fail(self.state, reason)
        self.save()
        return target

    def save(self) -> None:
        """Keep the run (to resume at this beat) and the story records in the session's progress."""
        if not self.state.finished:
            self.progress.current = self.state
        self.app.session.save_story(self.progress)

    def go(self) -> None:
        """Enter the scene the current beat needs."""
        app = self.app
        beat = self.beat
        if beat.kind == "flight":
            if app.has_scene(FLIGHT_SCENE):
                app.switch(FLIGHT_SCENE, state=self.state, progress=self.progress, seed=self.seed)
            else:                          # FLIGHT_SCENE not registered: the same scene by its parts
                from game.scenes.story_director import StoryDirector
                self.session.clock = app.session.clock
                app.switch("flight", director=StoryDirector(self), seed=self.seed)
            return
        if app.has_scene(STORY_SCENE):
            app.switch(STORY_SCENE, state=self.state, progress=self.progress)
            return
        if beat.kind == "card":            # no story scene to show it: count the run, back to the picker
            self.progress.finish(self.state)
            self.save()
            self.to_menu()
            return
        self.play_scene()                  # no story scene: play it with no screen, so the story goes on
        self.advance("done")
        self.go()

    def to_menu(self) -> None:
        """Save and go back to the menu's story picker (the run resumes from its current beat)."""
        self.save()
        self.put_down()
        app = self.app
        for name in MENU_SCENES:
            if app.has_scene(name):
                if name == "menu":
                    app.switch(name, page=MENU_PAGE, seed=self.seed)
                else:
                    app.switch(name)
                return

    def put_down(self) -> None:
        """The run is no longer being played (it was saved at its last beat)."""
        if getattr(self.app.session, "story", None) is self:
            self.app.session.story = None

    # ------------------------------------------------------------------ no screen
    def play_scene(self, choose: Callable[[MenuBeat], int] | None = None, spend: bool = True) -> float:
        """Play the current scene beat to its End with no screen: lines are read, the first choice (or
        `choose(menu) -> ShownChoice.index`) is taken. Returns the seconds a new player would take (the
        lint's reading estimate, tuning.READ_*), counted into the run's time when `spend` (the clock
        holds: it runs only in flight). Tools and tests use it; so does a story with no "story" scene."""
        beat = self.beat
        if beat.kind != "scene":
            raise engine.FlowError(f"the '{beat.id}' beat is a {beat.kind}, not a scene")
        runner = Runner(self.script, self.state, beat.knot)
        seconds = 0.0
        for _ in range(SCENE_STEP_LIMIT):
            step = runner.step()
            if isinstance(step, Line):
                seconds += paths.line_cost(step.text)
            elif isinstance(step, MenuBeat):
                seconds += tuning.READ_MENU_S
                runner.choose(choose(step) if choose is not None else step.choices[0].index)
            elif isinstance(step, Command):
                seconds += paths.command_cost(step)
            elif isinstance(step, End):
                break
        if spend:
            self.state.pass_time(seconds)
        return seconds


class StoryFlightScene(FlightScene):
    """A story's flight beat: the flight scene with a StoryDirector. The story scene enters it with the
    run's state and progress, and the director hands back to the story scene when the flight is over."""

    name = FLIGHT_SCENE

    def enter(self, app: Any, state: StoryState | None = None, progress: StoryProgress | None = None,
              seed: int | None = None, director: Any = None, **kwargs: Any) -> None:
        if director is None:
            from game.scenes.story_director import StoryDirector
            run = run_for(app, state, progress, seed)
            run.session.clock = app.session.clock
            director = StoryDirector(run)
        kwargs.pop("preset", None)
        kwargs.pop("design", None)
        super().enter(app, director=director, seed=seed, **kwargs)
