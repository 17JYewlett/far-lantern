"""The lint's meeting check: play every path through the scene where the case is made (Story.meeting).

The meeting is played from its knot once for each combination of the
evidence earned before it (for Frost Morning: with and without the stiff
seal; the charts are the meeting's own). On every path:

- the decision variable ends 0 or 1, and nothing breaks at run time
- the decision only ends 1 when every must-show item was shown (with @show, or a demo in
  Story.demo_shows; an entry of MeetingRule.must_show that is a tuple is met by any one of its items):
  weak moves, the opener or a hunch can never hold the launch
- the decision only ends 1 when every must-hear knot spoke a line on that path (Frost Morning:
  Tallow's "it worked last time", whether the player asks him or he speaks up on his own)
- with all the earned evidence in hand, some path does end 1; and when must_show has alternatives, with
  each smallest hand that meets it too (Frost Morning: the stiff seal alone, and the records-room memo
  alone). The meeting is played from a bare state with only that evidence, so a meeting that should know
  what the player found earlier reads its `ev_` variable
- the opener is the director's: the scene shows it before its first choice on every path, and a
  segment that shows it never raises the score
- nothing is shown before it has been found
- no menu is a dead end that can never reach the end (a softlock)

Returns the longest read, so the budget check can use it.
"""
from __future__ import annotations

from itertools import combinations, product

from game.content.story import tuning
from game.content.story.lint import Report, commands_in, reachable
from game.content.story.model import Story
from game.content.story.paths import explore
from game.content.story.state import StoryState


def _entry(entry) -> str:
    """A must_show entry as a writer reads it: 'chart_all', or ('stiff_seal' or 'memo') for alternatives."""
    if isinstance(entry, str):
        return f"'{entry}'"
    return "(" + " or ".join(f"'{i}'" for i in entry) + ")"


def _names(items) -> str:
    return " or ".join(_entry(i) for i in items)


def _hands(must, earned) -> set[frozenset[str]]:
    """The smallest sets of earned evidence that meet every must_show entry (the meeting's own items need
    nothing earned)."""
    picks = []
    for entry in must:
        items = (entry,) if isinstance(entry, str) else tuple(entry)
        if any(i not in earned for i in items):
            continue                                  # one of the meeting's own will do
        picks.append(items)
    hands = {frozenset(p) for p in product(*picks)}
    return {h for h in hands if not any(o < h for o in hands)}


def check_meeting(rep: Report, story: Story) -> float | None:
    rule = story.meeting
    script = rep.script
    knot = script.knots.get(rule.knot)
    if knot is None:
        return None
    line = knot.source_line
    reached = reachable(script, [rule.knot])
    scored = [c for verb in ("add", "set") for c in commands_in(script, reached, verb) if c.args[0] == rule.score]
    if not scored:
        rep.add(line, f"the meeting must keep its score in '{rule.score}' (e.g. '@add {rule.score} 1')")
    if not [c for c in commands_in(script, reached, "set") if c.args[0] == rule.decision]:
        rep.add(line, f"the meeting must decide with '@set {rule.decision}' (1: the launch waits; 0: it goes at dawn)")
        return None
    earned = [e for e, src in story.evidence.items() if src != f"scene:{rule.knot}"]
    must = tuple(rule.must_show)
    hear = tuple(rule.must_hear)
    needed = {frozenset(earned)}                      # the hands some path must be able to hold with
    if any(not isinstance(e, str) for e in must):
        needed |= _hands(must, earned)
    for name in hear:
        if name not in script.knots:
            rep.add(line, f"the meeting's must-hear knot '{name}' is not in the script")
        elif name not in reached:
            rep.add(script.knots[name].source_line, f"the meeting must hear '{name}', but it is not part of "
                                                    "the meeting")
    held_without: set[tuple] = set()
    unheard: set[tuple[str, ...]] = set()
    holdable: set[frozenset[str]] = set()
    longest = 0.0
    for n in range(len(earned) + 1):
        for subset in combinations(earned, n):
            state = StoryState()
            for ev in subset:
                state.add_evidence(ev)
            paths = explore(script, rule.knot, state, shows=story.demo_shows, max_states=tuning.LINT_MAX_STATES,
                            hear=hear)
            if not paths.finished:
                rep.add(line, f"the meeting has too many paths to check ({tuning.LINT_MAX_STATES}+): "
                              "guard repeated choices with variables")
                return None
            longest = max(longest, paths.longest())
            if rule.opener is not None and rule.opener not in paths.start.shown and paths.start.error is None:
                rep.add(line, f"the meeting must open with '@show {rule.opener}' before its first choice: "
                              "the director puts it on the table, it is never the player's move")
            for before, seg in paths.segments():
                if seg.error is not None:
                    rep.add(seg.error.line, f"in the meeting: {seg.error.message}")
                for item, at in seg.unfound:
                    rep.add(at, f"in the meeting: this shows '{item}' on a path where it has not been found")
                if rule.opener in seg.shown and seg.after.get(rule.score, 0) > before.get(rule.score, 0):
                    rep.add(seg.shown[rule.opener], f"in the meeting: showing the opener ('{rule.opener}') raises "
                                                    f"'{rule.score}'; it is the director's case, so it never should")
            for at in paths.stuck():
                rep.add(at, "in the meeting: once here the meeting can never end (every choice leads back round)")
            outcomes = set()
            for shown, heard, seg in paths.outcomes():
                value = seg.after.get(rule.decision, 0)
                outcomes.add(value)
                if value == 1:
                    missing = rule.unshown(shown)
                    deaf = tuple(h for h in hear if h not in heard)
                    if missing:
                        held_without.add(missing)
                    if deaf:
                        unheard.add(deaf)
                    if not missing and not deaf:
                        holdable.add(frozenset(subset))
            if outcomes - {0, 1}:
                rep.add(line, f"the meeting can end with {rule.decision} = {sorted(outcomes - {0, 1})}; "
                              "it must end 0 or 1")
    for missing in sorted(held_without, key=lambda m: (len(m), [must.index(x) for x in m])):
        rep.add(line, f"the player can end the meeting with {rule.decision} = 1 without showing {_names(missing)}; "
                      f"that must be impossible (it needs {' and '.join(_entry(m) for m in must)} shown)")
    for deaf in sorted(unheard, key=lambda m: (len(m), [hear.index(x) for x in m])):
        rep.add(line, f"the player can end the meeting with {rule.decision} = 1 without hearing {_names(deaf)}; "
                      "every path that holds must hear it")
    for hand in sorted(needed - holdable, key=lambda h: (-len(h), sorted(earned.index(e) for e in h))):
        items = [e for e in earned if e in hand]
        label = " and ".join(f"'{e}'" for e in items) if items else "everything" if not earned else \
            "no earned evidence"
        heard_too = f" and hearing {' and '.join(repr(h) for h in hear)}" if hear else ""
        rep.add(line, f"with {label} in hand, the player can never end the meeting with {rule.decision} = 1 "
                      f"while showing {' and '.join(_entry(m) for m in must)}{heard_too}")
    return longest
