"""The writer's checker: everything about a story script that parses but is still wrong.

`lint(script, story_id)` returns a list of `Problem`s ("file:line: message"),
empty when the script is good. `check_file(path)` parses and lints one file
(the story id is the file's stem), turning a parse error into a problem too.
`tools/story_lint.py` runs it on every script.

What it checks (the parser has already rejected anything not well formed):

- speakers are the story's cast, moods are known, NARRATOR takes no mood
- spoken lines, radio lines and choices fit (tuning.LINE_MAX_CHARS, RADIO_LINE_MAX_CHARS, CHOICE_MAX_CHARS),
  measured with the longest of the words their key words can be said in (SAID_BY: the keyboard's, and each
  pad's default buttons once tools/story_lint.py adds them with say_with; "R on the keyboard" for an action a
  pad has no button for). paths.line_cost reads them with the keyboard's
- keys are key words, `{key:ACTION}` (game/content/key_words.py): every key word names a known action (or
  `esc`), no other braces appear, and no key is named bare where a key word belongs (lint_keys.py: Space, the
  full stop or comma key, a lone capital letter such as "C for the chute" or "R to fly again")
- game commands have known names and good arguments, with the story's own places, quests, evidence,
  demos and endings (and @spend's seconds); conditions only name evidence variables (ev_*) the story has;
  the game's own condition names (state.CONDITION_BUILTINS: clock_out) are never @set or @add
- nothing sits after a jump where it can never run
- the story's scene (entry) and radio knots exist, every other knot is reached, and no scene runs on
  into another scene (the game starts each scene itself)
- radio knots only speak, @set, @add, @if, and jump to radio knots or END
- evidence: an item earned in flight is never added by a script; an item found in a scene is added
  by that scene and no other; ev_* variables are never set by hand
- each ending scene records its own ending, and nothing else records it
- no real-world names, terms or dates (BANNED_TERMS, BANNED_DATES; whole words, any case, plurals
  too), anywhere in the file, comments included; the only exemption is the block of lines just under
  the "# DEDICATION" (or "# DRAFT") comment in the story's dedication knot, which must have that
  comment. The sim's worlds are not on the list (ALLOWED_WORLDS: Frost Morning may name Earth and Europa)
- the story's FaceRule: no face words (and for the lantern-folk, no hands) in what the player reads
- each scene reads within its run-time budget (tuning.BEAT_BUDGET_S, BUDGET_SLACK) on its longest path
- the meeting (Story.meeting; lint_meeting.py): every path is played; the decision ends 0 or 1, only
  ends 1 when every must-show item (one of each alternative) was shown and every must-hear knot was heard,
  can end 1 when the flight-earned evidence is in hand (and with each alternative alone); the opener is
  shown before the first choice and never raises the score; nothing is shown before it is found; no path
  gets stuck
- the beats and flights (lint_beats.py): routes (Beat.on_fail: known reasons the flight can fail for,
  n >= 1, beats that exist), far landings (Beat.on_off_target only on a flight whose landing step has a
  site), where flights start (Start.where), loadouts (their variables set somewhere in the script, fuel
  0..1), the crew and steering, a "lap" step's world, the lost endings, the meeting rule's items
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from game.content import key_words
from game.content.story import stories, tuning
from game.content.story.cast import MOODS, NARRATOR
from game.content.story.model import Story
from game.content.story.paths import static_longest
from game.content.story.runner import check_command
from game.content.story.script import (END, Command, ConditionalJump, Jump, Line, Menu, Script, ScriptError,
                                       load)
from game.content.story.state import CONDITION_BUILTINS, EVIDENCE_VAR_PREFIX

BANNED_TERMS: tuple[str, ...] = (
    # Frost Morning's real event: names, places, vehicles, mission names
    "Challenger", "Columbia", "NASA", "Thiokol", "Morton", "Boisjoly", "McDonald", "Feynman", "Rogers",
    "McAuliffe", "Scobee", "Onizuka", "Resnik", "McNair", "Jarvis", "Reagan",
    "shuttle", "STS", "51-L", "SRB", "1986", "Florida", "Kennedy", "Canaveral", "astronaut", "O-ring",
    # Red Dust is invented: no real space companies, vehicles, missions, or borrowed fictional crews
    "SpaceX", "Starship", "Musk", "Apollo", "Artemis", "Ares", "Watney",
)
# Worlds are not real-world names here: every story flies the sim's Solar System (game/sim/system_gen.py)
# and may name its worlds. Frost Morning names Earth and Europa (the person's decision, 2026-11-28); Red Dust
# names Mars and Earth; the tutorial names Earth. No banned term may match one of these (a test checks).
ALLOWED_WORLDS: tuple[str, ...] = ("Earth", "Europa", "Mars", "Moon", "Jupiter")
_MONTH = r"jan(?:uary)?\.?"
BANNED_DATES: tuple[tuple[str, str], ...] = (
    ("28 January", rf"(?<![0-9])28(?:th)?[\s,]+(?:of\s+)?{_MONTH}(?![A-Za-z])|(?<![A-Za-z]){_MONTH}[\s,]+28(?:th)?(?![0-9])"),
    ("28/1/86", r"(?<![0-9])(?:28[/.-]0?1|0?1[/.-]28)[/.-](?:19)?86(?![0-9])"),
)
DRAFT_MARK = "# DRAFT"
DEDICATION_MARK = "# DEDICATION"
DEDICATION_MARKS: tuple[str, ...] = (DEDICATION_MARK, DRAFT_MARK)
def _term_pattern(term: str) -> re.Pattern[str]:
    body = r"[-‐-—\s]?".join(re.escape(part) for part in term.split("-"))   # O-ring, O ring, O–ring
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?:['’]s|e?s)?(?![A-Za-z0-9])", re.IGNORECASE)


_BANNED = tuple((t, _term_pattern(t)) for t in BANNED_TERMS) + \
    tuple((label, re.compile(p, re.IGNORECASE)) for label, p in BANNED_DATES)


@dataclass(frozen=True)
class Problem:
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


class Report:
    def __init__(self, script: Script) -> None:
        self.script = script
        self.items: list[Problem] = []

    def add(self, line: int, message: str) -> None:
        p = Problem(self.script.path, line, message)
        if p not in self.items:
            self.items.append(p)


def lint(script: Script, story_id: str) -> list[Problem]:
    """Every problem in a parsed script, in line order."""
    from game.content.story.lint_beats import check_beats
    from game.content.story.lint_keys import check_key_words
    from game.content.story.lint_meeting import check_meeting
    rep = Report(script)
    story = stories.find(story_id)
    _check_banned(rep, story)
    _check_nodes(rep, story)
    check_key_words(rep)
    if story is None:
        rep.add(1, f"unknown story '{story_id}' (known: {', '.join(stories.STORY_ORDER)}); "
                   "name the file after its story")
    else:
        _check_faces(rep, story)
        _check_knots(rep, story)
        _check_evidence(rep, story)
        _check_endings(rep, story)
        check_beats(rep, story)
        meeting_read = check_meeting(rep, story) if story.meeting is not None else None
        _check_budgets(rep, story, meeting_read)
    return sorted(rep.items, key=lambda p: (p.line, p.message))


def check_file(path: str | Path, story_id: str | None = None) -> list[Problem]:
    """Parse and lint one file (the story id defaults to the file's stem)."""
    try:
        script = load(path)
    except ScriptError as exc:
        return [Problem(exc.path, exc.line, exc.message)]
    return lint(script, story_id or script.stem)


# ============================================================================ helpers
def reachable(script: Script, roots) -> set[str]:
    seen: set[str] = set()
    todo = [r for r in roots if r in script.knots]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        todo.extend(t for t, _ in script.knots[name].targets() if t != END and t not in seen)
    return seen


def commands_in(script: Script, knots, verb: str) -> list[Command]:
    return [n for k in knots for n in script.knots[k].nodes if isinstance(n, Command) and n.verb == verb]


# The word functions a line's length is measured with (key_words.fill); the longest saying counts. The
# keyboard's defaults always; tools/story_lint.py adds each pad's (from game/input/defaults.py, which the
# content layer does not import: game/input/__init__.py) with say_with.
SAID_BY: list[key_words.Word] = [key_words.KEYBOARD]


def say_with(*words: key_words.Word) -> None:
    """Measure lines with these word functions too (a pad's default buttons)."""
    SAID_BY.extend(w for w in words if w not in SAID_BY)


def said_length(text: str) -> int:
    """The text's length as its longest saying (SAID_BY)."""
    return max(len(key_words.fill(text, w)) for w in SAID_BY)


# ============================================================================ per node
def _check_nodes(rep: Report, story: Story | None) -> None:
    cast = story.cast if story is not None else {k: None for s in stories.STORIES.values() for k in s.cast}
    evidence = tuple(story.evidence) if story is not None else ()
    for knot in rep.script.knots.values():
        radio = knot.name.startswith("radio_")
        limit = tuning.RADIO_LINE_MAX_CHARS if radio else tuning.LINE_MAX_CHARS
        dead = False
        for node in knot.nodes:
            if dead:
                rep.add(node.source_line, f"this can never run: it comes after a jump in knot '{knot.name}'")
                break
            if isinstance(node, Line):
                if node.speaker not in cast:
                    rep.add(node.source_line, f"unknown speaker '{node.speaker}' (cast: {', '.join(cast)})")
                if node.mood is not None:
                    if node.speaker == NARRATOR:
                        rep.add(node.source_line, "NARRATOR takes no mood")
                    elif node.mood not in MOODS:
                        rep.add(node.source_line, f"unknown mood '{node.mood}' (moods: {', '.join(MOODS)})")
                said = said_length(node.text)                    # as its longest saying of its key words
                if said > limit:
                    what = "radio line" if radio else "line"
                    rep.add(node.source_line, f"{what} is {said} characters; the most is {limit}")
            elif isinstance(node, Menu):
                for c in node.choices:
                    said = said_length(c.text)
                    if said > tuning.CHOICE_MAX_CHARS:
                        rep.add(c.source_line, f"choice is {said} characters; "
                                               f"the most is {tuning.CHOICE_MAX_CHARS}")
                    if c.condition is not None:
                        _check_condition_vars(rep, c.condition.variables, c.source_line, story, evidence)
            elif isinstance(node, ConditionalJump):
                _check_condition_vars(rep, node.condition.variables, node.source_line, story, evidence)
            elif isinstance(node, Command):
                if node.builtin:
                    _check_hand_set(rep, node, story)
                else:
                    problem = check_command(node.verb, node.args, story)
                    if problem is not None:
                        rep.add(node.source_line, problem)
            if isinstance(node, Jump):
                dead = True


def _check_condition_vars(rep: Report, variables, line: int, story: Story | None, evidence) -> None:
    if story is None:
        return
    for var in variables:
        if var.startswith(EVIDENCE_VAR_PREFIX) and var[len(EVIDENCE_VAR_PREFIX):] not in evidence:
            rep.add(line, f"'{var}' names no evidence (known: {', '.join(evidence) or 'none in this story'})")


def _check_hand_set(rep: Report, cmd: Command, story: Story | None) -> None:
    if cmd.verb in ("set", "add") and cmd.args[0] in CONDITION_BUILTINS:
        rep.add(cmd.source_line, f"'{cmd.args[0]}' is the game's own (1 once the clock has run out): "
                                 "a script reads it with @if, never sets it")
        return
    if cmd.verb not in ("set", "add") or not cmd.args[0].startswith(EVIDENCE_VAR_PREFIX):
        return
    var = cmd.args[0]
    item = var[len(EVIDENCE_VAR_PREFIX):]
    source = story.evidence_source(item) if story is not None else None
    if source is None:
        rep.add(cmd.source_line, f"'{var}' is never set by hand: evidence variables follow the evidence")
    elif source[0] == "flight":
        rep.add(cmd.source_line, f"'{var}' is never set by hand: the '{source[1]}' flight earns {item} "
                                 "(the game adds it)")
    else:
        rep.add(cmd.source_line, f"'{var}' is never set by hand: use '@evidence add {item}' "
                                 f"in the '{source[1]}' scene")


# ============================================================================ real-world terms
def _exempt_lines(script: Script, knot_name: str | None) -> set[int]:
    """The block of lines just under the dedication knot's "# DEDICATION" (or "# DRAFT") comment."""
    knot = script.knots.get(knot_name) if knot_name else None
    out: set[int] = set()
    if knot is None:
        return out
    src = script.source
    for i in range(knot.source_line, knot.end_line + 1):
        if src[i - 1].strip().startswith(DEDICATION_MARKS):
            j = i + 1
            while j <= knot.end_line and not src[j - 1].strip():
                j += 1                          # blank lines between the mark and the block
            while j <= knot.end_line and src[j - 1].strip() and not src[j - 1].strip().startswith("==="):
                out.add(j)
                j += 1
    return out


def _check_banned(rep: Report, story: Story | None) -> None:
    script = rep.script
    exempt = _exempt_lines(script, story.dedication if story is not None else None)
    for i, raw in enumerate(script.source, 1):
        if i in exempt:
            continue
        for term, pattern in _BANNED:
            if pattern.search(raw):
                rep.add(i, f"'{term}' is a real-world name or term: the story keeps clear of them "
                           "(docs/STORY.md, 'The line we hold')")
    if story is not None and story.dedication is not None:
        knot = script.knots.get(story.dedication)
        if knot is not None and not any(script.source[i - 1].strip().startswith(DEDICATION_MARKS)
                                        for i in range(knot.source_line, knot.end_line + 1)):
            rep.add(knot.source_line, "the dedication must sit just under '# DEDICATION' "
                                      "(or '# DRAFT: a person must review this wording before it ships')")


def _check_faces(rep: Report, story: Story) -> None:
    rule = story.faces
    if rule is None or not rule.words:
        return
    pattern = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(w) for w in rule.words) + r")(?![A-Za-z])",
                         re.IGNORECASE)

    def check(text: str, line: int) -> None:
        m = pattern.search(text)
        if m:
            rep.add(line, f"'{m.group(1)}': {rule.why}")

    for knot in rep.script.knots.values():
        for node in knot.nodes:
            if isinstance(node, Line) and (not rule.narration_only or node.speaker == NARRATOR):
                check(node.text, node.source_line)
            elif isinstance(node, Menu) and not rule.narration_only:
                for c in node.choices:
                    check(c.text, c.source_line)
            elif isinstance(node, Command) and node.verb == "title":
                check(node.text, node.source_line)


# ============================================================================ knots
def _check_knots(rep: Report, story: Story) -> None:
    script = rep.script
    entries = story.scene_knots
    for name in entries:
        if name not in script.knots:
            rep.add(1, f"missing scene knot '=== {name}' (the game starts a scene there)")
    for name in story.radio_knots:
        if name not in script.knots:
            rep.add(1, f"missing radio knot '=== {name}' (the flight plays it)")
    for knot in script.knots.values():
        if not knot.name.startswith("radio_"):
            continue
        for node in knot.nodes:
            if isinstance(node, Menu):
                rep.add(node.source_line, "radio knots can't have choices: the pilot is busy flying")
            elif isinstance(node, Command) and not node.builtin:
                rep.add(node.source_line, f"radio knots only speak, @set, @add and @if; '@{node.verb}' "
                                          "is not allowed here")
            elif isinstance(node, (Jump, ConditionalJump)) and node.target != END \
                    and not node.target.startswith("radio_"):
                rep.add(node.source_line, f"radio knots can only jump to other radio knots or END, "
                                          f"not '{node.target}'")
    for name in entries:
        if name in script.knots:
            for other in [e for e in entries if e != name and e in reachable(script, [name])]:
                rep.add(script.knots[name].source_line, f"the '{name}' scene runs on into the '{other}' scene: "
                                                        "end it with '-> END' (the game starts each scene itself)")
    for beat in story.beats:              # (a script without the knot never jumps: story.py checks first)
        if beat.out_knot is None or beat.knot not in script.knots or beat.out_knot not in script.knots:
            continue
        if beat.out_knot not in reachable(script, [beat.knot]):
            rep.add(script.knots[beat.out_knot].source_line,
                    f"'{beat.out_knot}' is not part of the '{beat.knot}' scene, but the '{beat.id}' beat goes there "
                    "when the clock runs out")
    reached = reachable(script, list(entries) + list(story.radio_knots))
    for knot in script.knots.values():
        if knot.name not in reached:
            hint = f" (the flights play: {', '.join(story.radio_knots)})" if knot.name.startswith("radio_") else ""
            rep.add(knot.source_line, f"knot '{knot.name}' is never reached from a scene or radio knot{hint}")


def _check_evidence(rep: Report, story: Story) -> None:
    script = rep.script
    entries = [e for e in story.scene_knots if e in script.knots]
    scene_of = {e: reachable(script, [e]) for e in entries}
    for knot in script.knots.values():
        for n in knot.nodes:
            if not (isinstance(n, Command) and n.verb == "evidence" and len(n.args) == 2):
                continue
            source = story.evidence_source(n.args[1])
            if source is None:
                continue                                    # unknown: _check_nodes said so
            item = n.args[1]
            if source[0] == "flight":
                rep.add(n.source_line, f"'{item}' is earned in flight: the game adds it when the '{source[1]}' "
                                       "flight succeeds, so a script never adds it")
                continue
            owner = source[1]
            scenes = [e for e in entries if knot.name in scene_of[e]]
            if owner not in scenes:
                rep.add(n.source_line, f"'{item}' belongs to the '{owner}' scene, not here")
            for other in scenes:
                if other != owner:
                    rep.add(n.source_line, f"'{item}' would also be added by the '{other}' scene: "
                                           f"add it only in the '{owner}' scene")
    for item, src in story.evidence.items():
        kind, _, owner = src.partition(":")
        if kind != "scene" or owner not in script.knots:
            continue
        added = {c.args[1] for c in commands_in(script, scene_of.get(owner, set()), "evidence") if len(c.args) == 2}
        if item not in added:
            rep.add(script.knots[owner].source_line, f"the '{owner}' scene must add '@evidence add {item}'")


def _check_endings(rep: Report, story: Story) -> None:
    script = rep.script
    knots = story.ending_knots()
    for name, knot in knots.items():
        if knot not in script.knots:
            continue
        found = {c.args[0] for c in commands_in(script, reachable(script, [knot]), "ending") if c.args}
        if name not in found:
            rep.add(script.knots[knot].source_line, f"the '{knot}' scene must record '@ending {name}'")
        for other in sorted(found - {name}):
            rep.add(script.knots[knot].source_line, f"the '{knot}' scene records the wrong ending '{other}'")
    for knot in script.knots.values():
        for c in knot.nodes:
            if isinstance(c, Command) and c.verb == "ending" and c.args and c.args[0] in knots:
                home = knots[c.args[0]]
                if home in script.knots and knot.name not in reachable(script, [home]):
                    rep.add(c.source_line, f"'@ending {c.args[0]}' belongs in the '{home}' scene")


def _check_budgets(rep: Report, story: Story, meeting_read: float | None) -> None:
    script = rep.script
    for beat in story.beats:
        if beat.kind != "scene" or beat.knot not in script.knots:
            continue
        if story.meeting is not None and beat.knot == story.meeting.knot:
            if meeting_read is None:
                continue
            read = meeting_read
        else:
            read = static_longest(script, beat.knot)
        budget = story.budget(beat.id)
        if read > budget * tuning.BUDGET_SLACK:
            rep.add(script.knots[beat.knot].source_line,
                    f"the '{beat.knot}' scene reads in about {read:.0f} s on its longest path; its budget is "
                    f"{budget:.0f} s (docs/STORY.md, 'Writing for five minutes'): cut a line or two")
