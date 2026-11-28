"""Every way through a scene, for the lint: which evidence each path shows, how it ends, how long it reads.

`explore(script, knot, state, shows=..., hear=...)` plays a scene from `knot`
with a copy of `state`, forking at every menu, and merges paths that reach the
same menu with the same variables, the same evidence shown and the same `hear`
knots heard (a knot in `hear` is heard once it speaks a line). The result is a
graph of `Segment`s (what happens between two stops: the start, a menu, the
end) that answers:

    paths.endings()     (evidence shown on the whole path, the final Segment) for every way the scene ends
    paths.outcomes()    (evidence shown, `hear` knots heard, the final Segment) for every way it ends
    paths.segments()    (the variables before it, Segment) for every segment
    paths.stuck()       menu lines from which the scene can never end (every choice leads back round)
    paths.longest()     the longest read, in estimated seconds (tuning.READ_*)

`static_longest(script, knot)` estimates the longest read without running
anything (every jump taken, loops cut), for scenes whose variables come from
elsewhere. Pure: no pygame.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, Mapping

from game.content import key_words
from game.content.story import tuning
from game.content.story.runner import DEMO_OFF, End, MenuBeat, RunError, Runner
from game.content.story.script import END, Command, Line, Menu, Script
from game.content.story.state import StoryState


def line_cost(text: str) -> float:
    """Seconds to read a line, its key words ({key:ACTION}) said as the keyboard says them ("Space", "the full
    stop key"), so a key word costs what the player reads, not the length of its id."""
    return tuning.READ_LINE_BASE_S + len(key_words.keyboard(text)) / tuning.READ_CHARS_PER_S


def command_cost(cmd: Command) -> float:
    if cmd.verb == "wait":
        try:
            return max(0.0, float(cmd.args[0]))
        except (IndexError, ValueError):
            return 0.0
    if cmd.verb == "demo" and cmd.args[:1] == (DEMO_OFF,):
        return 0.0                                  # @demo off puts the board away: nothing new to read
    return {"title": tuning.READ_TITLE_S, "demo": tuning.READ_DEMO_S, "show": tuning.READ_SHOW_S}.get(cmd.verb, 0.0)


@dataclass(frozen=True)
class Segment:
    cost: float                                   # estimated seconds to read it
    shown: Mapping[str, int]                      # evidence shown in it -> the line that showed it
    unfound: tuple[tuple[str, int], ...]          # (evidence, line) shown before it had been found
    after: Mapping[str, int]                      # the variables at its end
    end: bool = False                             # the scene ended here
    node: tuple | None = None                     # the menu it stopped at
    error: RunError | None = None                 # it broke here
    heard: frozenset[str] = frozenset()           # the `hear` knots that spoke a line in it


@dataclass
class _Node:
    line: int
    vars: dict[str, int]
    edges: list[Segment] = field(default_factory=list)


@dataclass
class Paths:
    start: Segment
    before: dict[str, int]
    nodes: dict[tuple, _Node]
    finished: bool                                # False: gave up after tuning.LINT_MAX_STATES menus

    def segments(self) -> Iterator[tuple[dict[str, int], Segment]]:
        yield self.before, self.start
        for node in self.nodes.values():
            for seg in node.edges:
                yield node.vars, seg

    def endings(self) -> Iterator[tuple[frozenset[str], Segment]]:
        for shown, _, seg in self.outcomes():
            yield shown, seg

    def outcomes(self) -> Iterator[tuple[frozenset[str], frozenset[str], Segment]]:
        if self.start.end:
            yield frozenset(self.start.shown), self.start.heard, self.start
        for key, node in self.nodes.items():
            for seg in node.edges:
                if seg.end:
                    yield key[2] | frozenset(seg.shown), key[3] | seg.heard, seg

    def stuck(self) -> list[int]:
        """Lines of the menus from which no choice ever leads to the end (a broken path counts as an end)."""
        if not self.finished:
            return []
        ok: set[tuple] = set()
        changed = True
        while changed:
            changed = False
            for key, node in self.nodes.items():
                if key not in ok and any(s.end or s.error is not None or s.node in ok for s in node.edges):
                    ok.add(key)
                    changed = True
        return sorted({node.line for key, node in self.nodes.items() if key not in ok})

    def longest(self) -> float:
        memo: dict[tuple, float] = {}
        active: set[tuple] = set()

        def best(key: tuple | None) -> float:
            if key is None or key in active or key not in self.nodes:
                return 0.0                        # the end, a loop back, or a menu never explored
            if key not in memo:
                active.add(key)
                memo[key] = max((s.cost + best(s.node) for s in self.nodes[key].edges), default=0.0)
                active.discard(key)
            return memo[key]

        return self.start.cost + best(self.start.node)


def _run(r: Runner, before: tuple[frozenset[str], frozenset[str]], shows: Mapping[str, str],
         hear: frozenset[str]) -> Segment:
    """Run to the next stop. `before`: (evidence shown, `hear` knots heard) on the path so far."""
    shown_before, heard_before = before
    cost = 0.0
    shown: dict[str, int] = {}
    heard: set[str] = set()
    unfound: list[tuple[str, int]] = []
    try:
        while True:
            beat = r.step()
            if isinstance(beat, Line):
                cost += line_cost(beat.text)
                if r.knot in hear:
                    heard.add(r.knot)
            elif isinstance(beat, Command):
                cost += command_cost(beat)
                item = None
                if beat.verb == "show" and beat.args:
                    item = beat.args[0]
                elif beat.verb == "demo" and beat.args:
                    item = shows.get(beat.args[0])
                if item is not None:
                    if not r.state.has_evidence(item):
                        unfound.append((item, beat.source_line))
                    shown.setdefault(item, beat.source_line)
            elif isinstance(beat, MenuBeat):
                cost += tuning.READ_MENU_S
                key = (r.position(), tuple(sorted(r.state.vars.items())), shown_before | frozenset(shown),
                       heard_before | frozenset(heard))
                return Segment(cost, shown, tuple(unfound), dict(r.state.vars), node=key, heard=frozenset(heard))
            elif isinstance(beat, End):
                return Segment(cost, shown, tuple(unfound), dict(r.state.vars), end=True, heard=frozenset(heard))
    except RunError as exc:
        return Segment(cost, shown, tuple(unfound), dict(r.state.vars), error=exc, heard=frozenset(heard))


def explore(script: Script, knot: str, state: StoryState, *, shows: Mapping[str, str] | None = None,
            max_states: int | None = None, hear=()) -> Paths:
    """Every path through the scene that starts at `knot`, from a copy of `state`. `hear`: knots whose
    being heard (a line spoken there) each path keeps track of (Paths.outcomes)."""
    shows = {} if shows is None else shows
    hear = frozenset(hear)
    limit = tuning.LINT_MAX_STATES if max_states is None else max_states
    root = Runner(script, state.copy(), knot)
    before = dict(root.state.vars)
    start = _run(root, (frozenset(), frozenset()), shows, hear)
    nodes: dict[tuple, _Node] = {}
    todo = [(start.node, root)] if start.node is not None else []
    finished = True
    while todo:
        key, r = todo.pop()
        if key in nodes:
            continue
        if len(nodes) >= limit:
            finished = False
            break
        menu = r.step()                           # the menu it stopped at, asked again
        node = _Node(menu.source_line, dict(r.state.vars))
        nodes[key] = node
        for choice in menu.choices:
            fork = r.copy()
            fork.choose(choice.index)
            seg = _run(fork, (key[2], key[3]), shows, hear)
            node.edges.append(seg)
            if seg.node is not None and seg.node not in nodes:
                todo.append((seg.node, fork))
    return Paths(start, before, nodes, finished)


def static_longest(script: Script, knot: str) -> float:
    """The longest read from a knot, taking every jump and cutting loops, in estimated seconds."""
    memo: dict[str, float] = {}
    active: set[str] = set()

    def cost(name: str) -> float:
        total = 0.0
        for n in script.knots[name].nodes:
            if isinstance(n, Line):
                total += line_cost(n.text)
            elif isinstance(n, Command):
                total += command_cost(n)
            elif isinstance(n, Menu):
                total += tuning.READ_MENU_S
        return total

    def best(name: str) -> float:
        if name == END or name in active or name not in script.knots:
            return 0.0
        if name not in memo:
            active.add(name)
            memo[name] = cost(name) + max((best(t) for t, _ in script.knots[name].targets()), default=0.0)
            active.discard(name)
        return memo[name]

    return best(knot)
