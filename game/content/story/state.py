"""One run of one story: the beat it is on, the clock, the script variables, the evidence, quests and the ending.

`StoryState.new("red_dust")` starts a run at the story's first beat with a
full clock. The dialogue runner reads and writes the variables; flow.py moves
the beat on; the director spends the clock in flight (`spend`, which also
counts the run's `elapsed` time for the story card), and talking scenes only
count the time (`pass_time`: the clock holds). A scene's `@spend` takes story
time off the clock at once (`spend_clock`), which is not run time. A bare
`StoryState()` has no story and no clock: a plain variable bag, which the lint
and the tests use.

Conditions (a script's @if and choices, a beat's branch) read `values()`: the
variables, plus the game's own names (CONDITION_BUILTINS): `clock_out`, 1 once
the clock has run out. A script never sets those.

The run also keeps how many times each flight has failed and why
(`failures`, "beat:reason" -> count; flow.fail counts, Beat.on_fail reads) and
where its last flight came to rest (`rest`: body id and world angle, or None),
so a resumed run still routes and starts a `where="last"` flight in the right
place.

`to_dict()` gives plain JSON; `from_dict()` never raises: anything missing,
the wrong type or no longer known falls back to the default, so an old or
hand-edited save always loads. The evidence list is the truth: each `ev_`
variable of a known item is rebuilt from it, so a save cannot claim evidence
it does not hold. Save at beat boundaries (after flow.advance): a beat
restarts from its beginning when the run is resumed.

Records across runs (endings reached, best times) are records.py's.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from game.content.story import stories
from game.content.story.clock import Clock
from game.content.story.evidence import EVIDENCE_IDS
from game.content.story.quests import FAIL_REASONS
from game.content.story.script import VAR_NAME

QUEST_STATUSES: tuple[str, ...] = ("todo", "active", "done")
CONDITION_BUILTINS: tuple[str, ...] = ("clock_out",)     # condition names the game sets, never a script
EVIDENCE_VAR_PREFIX = "ev_"          # @evidence add X also sets the variable ev_X to 1
SAVE_VERSION = 2


def evidence_var(evidence_id: str) -> str:
    """The script variable that says an evidence item has been found."""
    return EVIDENCE_VAR_PREFIX + evidence_id


@dataclass
class StoryState:
    story: str = ""                                            # a stories.STORIES id, or "" for a bare state
    vars: dict[str, int] = field(default_factory=dict)
    evidence: list[str] = field(default_factory=list)          # in the order it was found
    quests: dict[str, str] = field(default_factory=dict)       # quest id -> QUEST_STATUSES
    ending: str | None = None
    beat: str = ""                                             # the beat being played (Story.beats)
    clock: Clock = field(default_factory=Clock)
    elapsed: float = 0.0                                       # seconds spent on this run, scenes and flights
    finished: bool = False                                     # the run reached its card
    failures: dict[str, int] = field(default_factory=dict)     # "beat:reason" -> failed flights (flow.fail)
    rest: tuple[str, float] | None = None                      # (body id, world angle) the last flight stopped at

    @classmethod
    def new(cls, story_id: str) -> "StoryState":
        """A fresh run of a story: its first beat, a full clock, every quest still to do."""
        s = stories.get(story_id)
        return cls(story=story_id, quests={q: "todo" for q in s.quests}, beat=s.first_beat.id,
                   clock=Clock.for_story(story_id))

    # ------------------------------------------------------------ variables
    def get(self, name: str) -> int:
        """A variable's value; unset is 0."""
        return self.vars.get(name, 0)

    def set(self, name: str, value: int = 1) -> None:
        self.vars[name] = int(value)

    def add(self, name: str, amount: int) -> None:
        self.vars[name] = self.get(name) + int(amount)

    def values(self) -> dict[str, int]:
        """What conditions read: the variables and the game's own names (CONDITION_BUILTINS)."""
        out = dict(self.vars)
        out["clock_out"] = int(self.clock.out)
        return out

    # ---------------------------------------------------------------- time
    def spend(self, seconds: float) -> tuple[str, ...]:
        """Spend real seconds (a scene) or sim seconds (a flight, so warp spends faster; real seconds when
        the flight sets `Flight.warp_spends_clock = False`).

        Counts the run's elapsed time and runs the clock down; returns the clock moments crossed."""
        if not self.pass_time(seconds):
            return ()
        return self.clock.spend(seconds)

    def spend_clock(self, seconds: float) -> tuple[str, ...]:
        """Story time passing at once while people talk (a scene's @spend): the clock only, never the run's
        time (nobody waited for it). Nothing once the clock has stopped. Returns the moments crossed."""
        if self.finished or not isinstance(seconds, (int, float)) or not math.isfinite(seconds):
            return ()
        return self.clock.spend(float(seconds))

    def pass_time(self, seconds: float) -> bool:
        """Talking time (a scene, the hold after a flight): counts the run's elapsed time, the clock holds.

        The story clock runs only while the player has a flight (docs/DECISIONS.md, entry 48); the run
        time on the story card counts everything. False (nothing counted) when finished or for nonsense."""
        if self.finished or not isinstance(seconds, (int, float)) or not seconds > 0.0 or not math.isfinite(seconds):
            return False
        self.elapsed += float(seconds)
        return True

    # ------------------------------------------------------------- evidence
    def add_evidence(self, evidence_id: str) -> bool:
        """Record an item (once) and set its ev_ variable. Returns True when it is new."""
        self.set(evidence_var(evidence_id), 1)
        if evidence_id in self.evidence:
            return False
        self.evidence.append(evidence_id)
        return True

    def has_evidence(self, evidence_id: str) -> bool:
        return evidence_id in self.evidence

    # --------------------------------------------------------------- quests
    def quest_status(self, quest_id: str) -> str:
        return self.quests.get(quest_id, "todo")

    def start_quest(self, quest_id: str) -> None:
        """Mark a quest active (a finished quest being replayed stays done)."""
        if self.quests.get(quest_id) != "done":
            self.quests[quest_id] = "active"

    def complete_quest(self, quest_id: str) -> None:
        self.quests[quest_id] = "done"

    # ------------------------------------------------------------- endings
    def set_ending(self, name: str) -> None:
        self.ending = name

    # ------------------------------------------------------------ failures
    def failures_of(self, beat_id: str, reason: str) -> int:
        """How many times the flight beat has failed for this reason in this run."""
        return self.failures.get(f"{beat_id}:{reason}", 0)

    def failures_on(self, beat_id: str) -> int:
        """How many times this flight beat has failed, whatever the reason (a hand-over offer reads it)."""
        prefix = f"{beat_id}:"
        return sum(n for key, n in self.failures.items() if key.startswith(prefix))

    def count_failure(self, beat_id: str, reason: str) -> int:
        """Count one more failure of the flight beat for this reason; returns the new count."""
        key = f"{beat_id}:{reason}"
        self.failures[key] = self.failures.get(key, 0) + 1
        return self.failures[key]

    def set_rest(self, body: str | None, angle: float = 0.0) -> None:
        """Where the last flight came to rest (None: it did not: in orbit, crashed, flying)."""
        self.rest = (str(body), float(angle)) if body is not None and math.isfinite(angle) else None

    # -------------------------------------------------------------- saving
    def copy(self) -> "StoryState":
        return StoryState(self.story, dict(self.vars), list(self.evidence), dict(self.quests), self.ending,
                          self.beat, self.clock.copy(), self.elapsed, self.finished, dict(self.failures), self.rest)

    def to_dict(self) -> dict:
        return {
            "version": SAVE_VERSION,
            "story": self.story,
            "beat": self.beat,
            "clock": self.clock.to_dict(),
            "elapsed": self.elapsed,
            "finished": self.finished,
            "vars": dict(sorted(self.vars.items())),
            "evidence": list(self.evidence),
            "quests": dict(self.quests),
            "ending": self.ending,
            "failures": dict(sorted(self.failures.items())),
            "rest": None if self.rest is None else {"body": self.rest[0], "angle": self.rest[1]},
        }

    @classmethod
    def from_dict(cls, data: object) -> "StoryState":
        """Rebuild a state from to_dict() output. Never raises; bad parts fall back to defaults."""
        if not isinstance(data, dict):
            return cls()
        story = stories.find(data.get("story"))
        state = cls.new(story.id) if story is not None else cls()
        known_evidence = tuple(story.evidence) if story is not None else EVIDENCE_IDS
        evidence_vars = {evidence_var(e) for e in EVIDENCE_IDS + known_evidence}   # rebuilt from the list below
        raw_vars = data.get("vars")
        if isinstance(raw_vars, dict):
            for name, value in raw_vars.items():
                number = _as_int(value)
                if isinstance(name, str) and VAR_NAME.match(name) and number is not None \
                        and name not in evidence_vars:
                    state.vars[name] = number
        raw_evidence = data.get("evidence")
        if isinstance(raw_evidence, list):
            for item in raw_evidence:
                if isinstance(item, str) and item in known_evidence:
                    state.add_evidence(item)
        quest_ids = tuple(story.quests) if story is not None else tuple(stories.all_quests())
        raw_quests = data.get("quests")
        if isinstance(raw_quests, dict):
            for q in quest_ids:
                status = raw_quests.get(q)
                if isinstance(status, str) and status in QUEST_STATUSES:
                    state.quests[q] = status
        endings = story.endings if story is not None else stories.vocabulary("endings")
        ending = data.get("ending")
        state.ending = ending if isinstance(ending, str) and ending in endings else None
        if story is None:
            return state
        beat = data.get("beat")
        if isinstance(beat, str) and any(b.id == beat for b in story.beats):
            state.beat = beat
        state.clock = Clock.from_dict(data.get("clock"), story.id)
        elapsed = data.get("elapsed")
        if isinstance(elapsed, (int, float)) and not isinstance(elapsed, bool) and math.isfinite(elapsed):
            state.elapsed = max(0.0, float(elapsed))
        finished = data.get("finished")
        state.finished = finished if isinstance(finished, bool) else False
        raw_failures = data.get("failures")
        if isinstance(raw_failures, dict):
            beats = {b.id for b in story.beats if b.kind == "flight"}
            for key, count in raw_failures.items():
                n = _as_int(count)
                beat, _, reason = key.partition(":") if isinstance(key, str) else ("", "", "")
                if beat in beats and reason in FAIL_REASONS and n is not None and n > 0:
                    state.failures[key] = n
        rest = data.get("rest")
        if isinstance(rest, dict) and isinstance(rest.get("body"), str):
            angle = rest.get("angle")
            if isinstance(angle, (int, float)) and not isinstance(angle, bool) and math.isfinite(angle):
                state.rest = (rest["body"], float(angle))
        return state


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None
