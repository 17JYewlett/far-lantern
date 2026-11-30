"""The dialogue runner: steps through a parsed script one beat at a time.

    runner = Runner(script, state, "shop")      # a scene's entry knot (Story.scene_knots) or a radio knot
    beat = runner.step()
    Line        show it (speaker, mood, text, line_id), then call step() again
    MenuBeat    show its choices (only the visible ones); call choose(choice.index)
    Command     a game command (@backdrop, @title, @wait, @quest, @evidence, @show, @demo, @ending, @spend);
                the ones that change story progress have already been applied to `state`.
                `@demo off` (DEMO_OFF) puts the evidence board away, diagram and all; `@spend 30` has
                already taken 30 s off the story clock (StoryState.spend_clock: story time, not run time)
    End         the scene is over; step() keeps returning End

Game commands are checked against the story the script is named after
(stories.find(script.stem): its places, quests, evidence, demos and endings),
or every story's when the stem names none.

Built-ins (@set, @add, @if, jumps) are applied silently and never returned.
Conditions read StoryState.values(): the variables and `clock_out` (1 once the
clock has run out, so "@if clock_out -> knot" follows an @spend that ran it
out). `state` is the caller's StoryState and is changed in place. The runner is
deterministic: no randomness, no clock. A run of jumps with no spoken line or
menu between them raises RunError after tuning.RUNNER_MAX_JUMPS, so a loop in a
script fails loudly instead of hanging the game.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Union

from game.content.story import stories, tuning
from game.content.story.evidence import EVIDENCE_IDS
from game.content.story.model import Story
from game.content.story.script import BUILTIN_VERBS, END, Command, ConditionalJump, Jump, Line, Menu, Script
from game.content.story.state import StoryState

BACKDROP_PLACES: tuple[str, ...] = stories.vocabulary("places")     # every story's; Story.places is one story's
BACKDROP_TIMES: tuple[str, ...] = ("night", "dawn", "day", "afternoon")
DEMOS: tuple[str, ...] = stories.vocabulary("demos")
DEMO_OFF = "off"                   # @demo off: the board is put away (any story; never a demo's name)
ENDINGS: tuple[str, ...] = stories.vocabulary("endings")
QUEST_IDS: tuple[str, ...] = tuple(stories.all_quests())
GAME_VERBS: tuple[str, ...] = ("backdrop", "title", "wait", "quest", "evidence", "show", "demo", "ending", "spend")


# ============================================================================ the game's commands
def check_command(verb: str, args: tuple[str, ...], story: Story | None = None) -> str | None:
    """Why a game command is malformed, or None when it is fine (built-ins are the parser's job).

    With a story, ids are checked against that story's places, quests, evidence, demos and endings;
    without one, against every story's."""
    if verb in BUILTIN_VERBS:
        return None
    places = story.places if story else BACKDROP_PLACES
    quests = tuple(story.quests) if story else QUEST_IDS
    evidence = tuple(story.evidence) if story else EVIDENCE_IDS
    demos = story.demos if story else DEMOS
    endings = story.endings if story else ENDINGS
    if verb not in GAME_VERBS:
        return f"unknown command '@{verb}' (known: {', '.join('@' + v for v in GAME_VERBS)})"
    n = len(args)
    if verb == "backdrop":
        if n != 2:
            return "@backdrop takes a place and a time, e.g. '@backdrop pad night'"
        if args[0] not in places:
            return f"unknown backdrop place '{args[0]}' (known: {', '.join(places)})"
        if args[1] not in BACKDROP_TIMES:
            return f"unknown backdrop time '{args[1]}' (known: {', '.join(BACKDROP_TIMES)})"
    elif verb == "title":
        if n == 0:
            return "@title needs some text"
    elif verb == "wait":
        try:
            seconds = float(args[0]) if n == 1 else None
        except ValueError:
            seconds = None
        if seconds is None or not 0.0 < seconds <= tuning.WAIT_MAX_S:
            return f"@wait takes one number of seconds, more than 0 and at most {tuning.WAIT_MAX_S:g}"
    elif verb == "quest":
        if n != 2 or args[0] not in ("start", "done"):
            return "@quest takes 'start' or 'done' and a quest id, e.g. '@quest start cold_soak'"
        if args[1] not in quests:
            return f"unknown quest '{args[1]}' (known: {', '.join(quests) or 'none'})"
    elif verb == "evidence":
        if n != 2 or args[0] != "add":
            return "@evidence takes 'add' and an evidence id, e.g. '@evidence add stiff_seal'"
        if args[1] not in evidence:
            return f"unknown evidence '{args[1]}' (known: {', '.join(evidence) or 'none'})"
    elif verb == "show":
        if n != 1:
            return "@show takes one evidence id"
        if args[0] not in evidence:
            return f"unknown evidence '{args[0]}' (known: {', '.join(evidence) or 'none'})"
    elif verb == "demo":
        if n != 1 or (args[0] not in demos and args[0] != DEMO_OFF):
            return f"@demo takes one of: {', '.join(demos + (DEMO_OFF,))}"
    elif verb == "ending":
        if n != 1 or args[0] not in endings:
            return f"@ending takes one of: {', '.join(endings)}"
    elif verb == "spend":
        try:
            seconds = float(args[0]) if n == 1 else None
        except ValueError:
            seconds = None
        if seconds is None or not 0.0 < seconds <= tuning.SPEND_MAX_S:
            return f"@spend takes one number of seconds, more than 0 and at most {tuning.SPEND_MAX_S:g}"
    return None


class RunError(RuntimeError):
    """Something a script does at run time that cannot work. str() is "file:line: message"."""

    def __init__(self, path: str, line: int, message: str) -> None:
        super().__init__(f"{path}:{line}: {message}")
        self.path = path
        self.line = line
        self.message = message


@dataclass(frozen=True)
class ShownChoice:
    index: int              # the choice's position in the script's menu (0-based); pass it to choose()
    text: str
    target: str
    source_line: int


@dataclass(frozen=True)
class MenuBeat:
    choices: tuple[ShownChoice, ...]    # only the choices whose condition holds, in script order
    source_line: int


@dataclass(frozen=True)
class End:
    """The scene is over."""


END_BEAT = End()
Beat = Union[Line, MenuBeat, Command, End]


class Runner:
    def __init__(self, script: Script, state: StoryState, start_knot: str) -> None:
        if start_knot not in script.knots:
            raise RunError(script.path, 1, f"no knot named '{start_knot}' to start from")
        self.script = script
        self.state = state
        self.story = stories.find(script.stem)          # the story whose ids the commands use (None: any story's)
        self._knot = script.knots[start_knot]
        self._pc = 0
        self._menu: tuple[MenuBeat, Menu] | None = None
        self._done = False
        self._silent_jumps = 0

    # ------------------------------------------------------------- queries
    @property
    def knot(self) -> str:
        """The knot being run."""
        return self._knot.name

    @property
    def done(self) -> bool:
        return self._done

    @property
    def waiting(self) -> bool:
        """True while a menu is waiting for choose()."""
        return self._menu is not None

    # -------------------------------------------------------------- stepping
    def step(self) -> Beat:
        """The next beat. While a menu is waiting it is returned again."""
        if self._menu is not None:
            return self._menu[0]
        if self._done:
            return END_BEAT
        while True:
            nodes = self._knot.nodes
            if self._pc >= len(nodes):       # the parser makes this impossible; guard anyway
                raise RunError(self.script.path, self._knot.end_line, f"knot '{self._knot.name}' ran off its end")
            node = nodes[self._pc]
            self._pc += 1
            if isinstance(node, Line):
                self._silent_jumps = 0
                return node
            if isinstance(node, Menu):
                return self._show(node)
            if isinstance(node, Jump):
                if self._jump(node.target, node.source_line):
                    return END_BEAT
            elif isinstance(node, ConditionalJump):
                if node.condition.holds(self.state.values()) and self._jump(node.target, node.source_line):
                    return END_BEAT
            elif isinstance(node, Command):
                if node.builtin:
                    self._builtin(node)
                else:
                    self._game(node)
                    return node

    def choose(self, index: int) -> None:
        """Pick a shown choice by its `index` (ShownChoice.index)."""
        if self._menu is None:
            raise RunError(self.script.path, 1, "choose() called with no menu waiting")
        if isinstance(index, bool) or not isinstance(index, int):     # True == 1 would pick a choice
            raise TypeError(f"choose() takes a ShownChoice.index (a whole number), not {index!r}")
        beat, _ = self._menu
        for choice in beat.choices:
            if choice.index == index:
                self._menu = None
                self._silent_jumps = 0
                self._jump(choice.target, choice.source_line)
                return
        raise ValueError(f"choice {index} is not one of the shown choices {[c.index for c in beat.choices]}")

    def goto(self, knot: str) -> None:
        """Leave whatever is waiting (a menu) and go on from the start of `knot` (the game's own jump:
        Beat.out_knot when the clock runs out mid-scene)."""
        if knot not in self.script.knots:
            raise RunError(self.script.path, 1, f"no knot named '{knot}' to go to")
        self._menu = None
        self._done = False
        self._silent_jumps = 0
        self._knot = self.script.knots[knot]
        self._pc = 0

    def copy(self) -> "Runner":
        """An independent runner at the same point, with a copy of the state (used to explore branches)."""
        other = Runner.__new__(Runner)
        other.script = self.script
        other.story = self.story
        other.state = self.state.copy()
        other._knot = self._knot
        other._pc = self._pc
        other._menu = self._menu
        other._done = self._done
        other._silent_jumps = self._silent_jumps
        return other

    def position(self) -> tuple[str, int, bool]:
        """(knot, node index, done): with the state's variables, everything that decides what comes next."""
        return (self._knot.name, self._pc, self._done)

    # -------------------------------------------------------------- internals
    def _show(self, menu: Menu) -> MenuBeat:
        values = self.state.values()
        shown = tuple(ShownChoice(i, c.text, c.target, c.source_line)
                      for i, c in enumerate(menu.choices)
                      if c.condition is None or c.condition.holds(values))
        if not shown:
            raise RunError(self.script.path, menu.source_line, "no choice in this menu can be shown right now")
        beat = MenuBeat(shown, menu.source_line)
        self._menu = (beat, menu)
        self._silent_jumps = 0
        return beat

    def _jump(self, target: str, line: int) -> bool:
        """Go to a knot; True when the target is END."""
        if target == END:
            self._done = True
            return True
        self._silent_jumps += 1
        if self._silent_jumps > tuning.RUNNER_MAX_JUMPS:
            raise RunError(self.script.path, line,
                           f"more than {tuning.RUNNER_MAX_JUMPS} jumps with no line or menu between them: a loop?")
        self._knot = self.script.knots[target]
        self._pc = 0
        return False

    def _builtin(self, cmd: Command) -> None:
        if cmd.verb == "set":
            self.state.set(cmd.args[0], int(cmd.args[1]) if len(cmd.args) > 1 else 1)
        elif cmd.verb == "add":
            self.state.add(cmd.args[0], int(cmd.args[1]))

    def _game(self, cmd: Command) -> None:
        problem = check_command(cmd.verb, cmd.args, self.story)
        if problem is not None:
            raise RunError(self.script.path, cmd.source_line, problem)
        if cmd.verb == "quest":
            if cmd.args[0] == "start":
                self.state.start_quest(cmd.args[1])
            else:
                self.state.complete_quest(cmd.args[1])
        elif cmd.verb == "evidence":
            self.state.add_evidence(cmd.args[1])
        elif cmd.verb == "ending":
            self.state.set_ending(cmd.args[0])
        elif cmd.verb == "spend":
            self.state.spend_clock(float(cmd.args[0]))
