"""One run of one story: the beat it is on, the clock, the script variables, the evidence, quests and the ending.

`StoryState.new("red_dust")` starts a run at the story's first beat with a
full clock. The dialogue runner reads and writes the variables; flow.py moves
the beat on; the director spends the clock in flight (`spend`, which also
counts the run's `elapsed` time for the story card), and talking scenes only
count the time (`pass_time`: the clock holds). A bare `StoryState()` has no story
and no clock: a plain variable bag, which the lint and the tests use.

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
from game.content.story.script import VAR_NAME

QUEST_STATUSES: tuple[str, ...] = ("todo", "active", "done")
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

    # ---------------------------------------------------------------- time
    def spend(self, seconds: float) -> tuple[str, ...]:
        """Spend real seconds (a scene) or sim seconds (a flight, so warp spends faster; real seconds when
        the flight sets `Flight.warp_spends_clock = False`).

        Counts the run's elapsed time and runs the clock down; returns the clock moments crossed."""
        if not self.pass_time(seconds):
            return ()
        return self.clock.spend(seconds)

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

    # -------------------------------------------------------------- saving
    def copy(self) -> "StoryState":
        return StoryState(self.story, dict(self.vars), list(self.evidence), dict(self.quests), self.ending,
                          self.beat, self.clock.copy(), self.elapsed, self.finished)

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
        return state


def _as_int(value: object) -> int | None:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None
