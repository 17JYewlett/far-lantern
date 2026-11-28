"""The story script format: reads a `.story` file into an immutable `Script`.

A script is a list of knots (named blocks). Each knot is a tuple of nodes:

    Line(speaker, mood, text, line_id, source_line)      SPEAKER: text  /  SPEAKER (mood): text
    Menu(choices)                                         * text -> knot [@if CONDITION], two or more in a row
    Jump(target)                                          -> knot  /  -> END
    ConditionalJump(condition, target)                    @if CONDITION -> knot
    Command(verb, args)                                   @set var [N], @add var N, and the game's commands

Files are UTF-8, one per story, named after it (scripts/frost_morning.story).
Blank lines and lines starting with "#" are ignored; "=== name" starts a knot
(names are [a-z][a-z0-9_]*). A CONDITION is terms joined by " and ": "var",
"not var" or "var OP N" (OP one of >= <= > < == !=, N a whole number); unset
variables are 0. Every knot ends with a jump or a menu, and a menu ends its
knot. Line ids are "<stem>.<knot>.<n>", n counting the knot's spoken lines from
1; they are stable, so recorded voice files can be matched to lines later.
docs/STORY.md ("The script format") introduces the format for writers.

The parser rejects what is not well formed (bad lines, bad names, duplicate knots,
missing jump targets, a menu that does not end its knot, a knot that runs off
its end, malformed @set/@add/@if). What a well-formed script *means* (cast
keys, moods, command arguments, required knots, text lengths, the real-world
terms we never use) is checked by lint.py, so a writer gets every problem in
one list instead of one at a time. The game commands' vocabulary and
`check_command` live in runner.py, which hands those commands to the game.

Errors raise `ScriptError` with "file:line: message". Pure: no pygame.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Iterator, Mapping, Union

END = "END"
NAME = re.compile(r"[a-z][a-z0-9_]*\Z")            # knot names and script stems
VAR_NAME = re.compile(r"[a-z_][a-z0-9_]*\Z")       # script variables
RESERVED = frozenset({"and", "not"})              # words of the condition grammar: never variable names

BUILTIN_VERBS = frozenset({"set", "add", "if"})

_SPOKEN = re.compile(r"(?P<speaker>[A-Z][A-Z0-9_]*)\s*(?:\((?P<mood>[^()]*)\))?\s*:\s*(?P<text>.*)\Z")
_CHOICE = re.compile(r"(?P<text>.*?)\s*->\s*(?P<target>\S+)(?:\s+@if(?:\s+(?P<cond>.*))?)?\Z")
_TERM = re.compile(r"(?:not\s+(?P<neg>\S+)|(?P<var>[^\s<>=!]+)(?:\s*(?P<op>>=|<=|==|!=|>|<)\s*(?P<num>\S+))?)\Z")
_INT = re.compile(r"[-+]?\d+\Z")
_VERB = re.compile(r"[a-z][a-z_]*\Z")
_NEWLINE = re.compile(r"\r\n|\r|\n")      # only these end a line (str.splitlines also splits at U+2028, U+0085, \f ...)


class ScriptError(ValueError):
    """A script that is not well formed. str() is "file:line: message"."""

    def __init__(self, path: str, line: int, message: str) -> None:
        super().__init__(f"{path}:{line}: {message}")
        self.path = path
        self.line = line
        self.message = message


# ============================================================================ the model
@dataclass(frozen=True)
class Term:
    """One part of a condition: `var` (op "set"), `not var` (op "not") or `var OP N`."""

    var: str
    op: str
    value: int = 0

    def holds(self, values: Mapping[str, int]) -> bool:
        v = values.get(self.var, 0)
        op = self.op
        if op == "set":
            return v != 0
        if op == "not":
            return v == 0
        n = self.value
        return {">=": v >= n, "<=": v <= n, "==": v == n, "!=": v != n, ">": v > n, "<": v < n}[op]


@dataclass(frozen=True)
class Condition:
    """Terms joined by "and"; true when every term holds. Unset variables are 0."""

    terms: tuple[Term, ...]
    text: str

    def holds(self, values: Mapping[str, int]) -> bool:
        return all(t.holds(values) for t in self.terms)

    @property
    def variables(self) -> tuple[str, ...]:
        return tuple(t.var for t in self.terms)


@dataclass(frozen=True)
class Line:
    speaker: str
    mood: str | None
    text: str
    line_id: str            # "<stem>.<knot>.<n>", n counting spoken lines in the knot from 1
    source_line: int


@dataclass(frozen=True)
class Choice:
    text: str
    target: str             # a knot name or END
    condition: Condition | None
    source_line: int


@dataclass(frozen=True)
class Menu:
    choices: tuple[Choice, ...]
    source_line: int


@dataclass(frozen=True)
class Jump:
    target: str
    source_line: int


@dataclass(frozen=True)
class ConditionalJump:
    condition: Condition
    target: str
    source_line: int


@dataclass(frozen=True)
class Command:
    verb: str
    args: tuple[str, ...]
    source_line: int

    @property
    def text(self) -> str:
        """The arguments joined back with spaces (what @title shows)."""
        return " ".join(self.args)

    @property
    def builtin(self) -> bool:
        return self.verb in BUILTIN_VERBS


Node = Union[Line, Menu, Jump, ConditionalJump, Command]


@dataclass(frozen=True)
class Knot:
    name: str
    nodes: tuple[Node, ...]
    source_line: int        # the "=== name" line
    end_line: int           # the last line that belongs to the knot (comments and blanks included)

    @property
    def lines(self) -> tuple[Line, ...]:
        return tuple(n for n in self.nodes if isinstance(n, Line))

    def targets(self) -> Iterator[tuple[str, int]]:
        """Every (target, source_line) this knot can jump to, END included."""
        for n in self.nodes:
            if isinstance(n, (Jump, ConditionalJump)):
                yield n.target, n.source_line
            elif isinstance(n, Menu):
                for c in n.choices:
                    yield c.target, c.source_line


@dataclass(frozen=True, eq=False)
class Script:
    stem: str
    path: str                       # used in messages
    knots: Mapping[str, Knot]       # read-only, in file order
    source: tuple[str, ...]         # the raw lines, for lint

    def knot(self, name: str) -> Knot:
        return self.knots[name]

    def lines(self) -> Iterator[Line]:
        for k in self.knots.values():
            yield from k.lines

    def line(self, line_id: str) -> Line:
        for ln in self.lines():
            if ln.line_id == line_id:
                return ln
        raise KeyError(line_id)


# ============================================================================ parsing
class _KnotBuilder:
    def __init__(self, name: str, line: int) -> None:
        self.name = name
        self.line = line
        self.nodes: list[Node] = []
        self.choices: list[Choice] = []
        self.spoken = 0
        self.last = line


class _Parser:
    def __init__(self, text: str, stem: str, path: str) -> None:
        self.stem = stem
        self.path = path
        lines = _NEWLINE.split(text.removeprefix("\ufeff"))
        if lines and not lines[-1]:
            lines.pop()                                  # the newline at the end of the file ends a line
        self.raw = tuple(lines)
        self.knots: dict[str, Knot] = {}

    def fail(self, line: int, message: str) -> ScriptError:
        return ScriptError(self.path, line, message)

    def parse(self) -> Script:
        if not NAME.match(self.stem):
            raise self.fail(1, f"the file name '{self.stem}' must be lower case letters, digits and _")
        cur: _KnotBuilder | None = None
        for i, raw in enumerate(self.raw, 1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("==="):
                self._finish(cur)
                cur = self._start_knot(s, i)
                continue
            if cur is None:
                raise self.fail(i, "this line is outside a knot: start one with '=== name' first")
            if s.startswith("*"):
                cur.choices.append(self._choice(s[1:].strip(), i))
            elif cur.choices:
                raise self.fail(i, "a menu ends its knot: after the choices, start a new knot with '=== name'")
            elif s.startswith("->"):
                cur.nodes.append(Jump(self._target(s[2:].strip(), i, "->"), i))
            elif s.startswith("@"):
                cur.nodes.append(self._command(s[1:].strip(), i))
            else:
                cur.nodes.append(self._spoken(s, i, cur))
            cur.last = i
        self._finish(cur)
        if not self.knots:
            raise self.fail(1, "no knots: a script needs at least one '=== name'")
        for knot in self.knots.values():
            for target, line in knot.targets():
                if target != END and target not in self.knots:
                    raise self.fail(line, f"no knot named '{target}' in this file")
        return Script(self.stem, self.path, MappingProxyType(dict(self.knots)), self.raw)

    def _start_knot(self, s: str, i: int) -> _KnotBuilder:
        name = s[3:].strip()
        if not name:
            raise self.fail(i, "a knot needs a name: '=== name'")
        if not NAME.match(name):
            raise self.fail(i, f"knot name '{name}' must be lower case letters, digits and _, starting with a letter")
        if name in self.knots:
            raise self.fail(i, f"there is already a knot named '{name}' (line {self.knots[name].source_line})")
        self.knots[name] = Knot(name, (), i, i)          # placeholder, so duplicates are caught at once
        return _KnotBuilder(name, i)

    def _finish(self, cur: _KnotBuilder | None) -> None:
        if cur is None:
            return
        if cur.choices:
            if len(cur.choices) < 2:
                raise self.fail(cur.choices[0].source_line, "a menu needs at least two choices")
            cur.nodes.append(Menu(tuple(cur.choices), cur.choices[0].source_line))
        if not cur.nodes:
            raise self.fail(cur.line, f"knot '{cur.name}' is empty")
        if not isinstance(cur.nodes[-1], (Jump, Menu)):
            raise self.fail(cur.last, f"knot '{cur.name}' runs off its end: finish it with '-> knot', "
                                      "'-> END' or a menu")
        end = cur.last
        for j in range(cur.last + 1, len(self.raw) + 1):     # trailing comments and blanks belong to it
            if self.raw[j - 1].strip().startswith("==="):
                break
            end = j
        self.knots[cur.name] = Knot(cur.name, tuple(cur.nodes), cur.line, end)

    def _target(self, token: str, i: int, what: str) -> str:
        if not token or " " in token:
            raise self.fail(i, f"'{what}' needs exactly one knot name (or END) after it")
        if token != END and not NAME.match(token):
            raise self.fail(i, f"'{token}' is not a knot name")
        return token

    def _condition(self, text: str, i: int) -> Condition:
        text = text.strip()
        if not text:
            raise self.fail(i, "@if needs a condition")
        terms = []
        for part in re.split(r"\s+and\s+", text):
            m = _TERM.match(part.strip())
            if not m:
                raise self.fail(i, f"can't read the condition '{part.strip()}' (try 'var', 'not var' or 'var >= 2')")
            var = m.group("neg") or m.group("var")
            if not VAR_NAME.match(var) or var in RESERVED:
                raise self.fail(i, f"'{var}' is not a variable name (lower case letters, digits and _)")
            if m.group("neg"):
                terms.append(Term(var, "not"))
            elif m.group("op"):
                if not _INT.match(m.group("num")):
                    raise self.fail(i, f"'{m.group('num')}' is not a whole number")
                terms.append(Term(var, m.group("op"), int(m.group("num"))))
            else:
                terms.append(Term(var, "set"))
        return Condition(tuple(terms), text)

    def _choice(self, body: str, i: int) -> Choice:
        m = _CHOICE.match(body)
        if not m:
            raise self.fail(i, "a choice is '* text -> knot', optionally followed by '@if condition'")
        text = m.group("text").strip()
        if not text:
            raise self.fail(i, "a choice needs some text before '->'")
        if "@if" in text.split():
            raise self.fail(i, "the condition goes after the knot: '* text -> knot @if condition'")
        target = self._target(m.group("target"), i, "->")
        cond = None
        if "@if" in body[m.end("target"):]:
            cond = self._condition(m.group("cond") or "", i)
        return Choice(text, target, cond, i)

    def _var(self, token: str, i: int) -> str:
        if not VAR_NAME.match(token) or token in RESERVED:
            raise self.fail(i, f"'{token}' is not a variable name (lower case letters, digits and _)")
        return token

    def _command(self, body: str, i: int) -> Node:
        parts = body.split(None, 1)
        verb = parts[0] if parts else ""
        rest = parts[1].strip() if len(parts) > 1 else ""
        if not _VERB.match(verb):
            raise self.fail(i, f"'@{verb}' is not a command name")
        if verb == "if":
            cond_text, arrow, target = rest.rpartition("->")
            if not arrow:
                raise self.fail(i, "@if needs a jump: '@if condition -> knot'")
            return ConditionalJump(self._condition(cond_text, i), self._target(target.strip(), i, "@if"), i)
        args = tuple(rest.split())
        if verb == "set":
            if len(args) not in (1, 2):
                raise self.fail(i, "@set takes a variable and an optional whole number: '@set var' or '@set var 2'")
            self._var(args[0], i)
            if len(args) == 2 and not _INT.match(args[1]):
                raise self.fail(i, f"'{args[1]}' is not a whole number")
        elif verb == "add":
            if len(args) != 2 or not _INT.match(args[1]):
                raise self.fail(i, "@add takes a variable and a whole number: '@add heard 1'")
            self._var(args[0], i)
        return Command(verb, args, i)

    def _spoken(self, s: str, i: int, cur: _KnotBuilder) -> Line:
        m = _SPOKEN.match(s)
        if not m:
            raise self.fail(i, "can't read this line: expected 'SPEAKER: text', '* choice -> knot', "
                               "'-> knot', '@command' or '# comment'")
        text = m.group("text").strip()
        if not text:
            raise self.fail(i, f"{m.group('speaker')} has nothing to say: add text after ':'")
        mood = m.group("mood")
        if mood is not None:
            mood = mood.strip()
            if not mood:
                raise self.fail(i, "empty mood '()': name one, or leave the brackets out")
        cur.spoken += 1
        return Line(m.group("speaker"), mood, text, f"{self.stem}.{cur.name}.{cur.spoken}", i)


def parse_condition(text: str, where: str = "<condition>") -> Condition:
    """Read one condition ("held", "not held and tries >= 2") outside a script, e.g. a beat's branch."""
    return _Parser("", "condition", where)._condition(text, 1)


def parse_text(text: str, stem: str, path: str | None = None) -> Script:
    """Parse a script's text. `stem` names the line ids; `path` is used in messages (default '<stem>.story')."""
    return _Parser(text, stem, path or f"{stem}.story").parse()


def load(path: str | Path) -> Script:
    """Read and parse a .story file (UTF-8). The file's stem is the script's stem."""
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise ScriptError(str(p), 1, f"not UTF-8 text ({exc.reason})") from None
    return parse_text(text, p.stem, str(p))
