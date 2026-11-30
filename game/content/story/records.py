"""Story mode across runs: the endings each story has reached, its best times, and the run in progress.

    progress = StoryProgress.from_dict(saved)        # never raises
    progress.current = state                          # the run to resume (save it after each flow.advance)
    new_best = progress.finish(state)                 # at the card: count the run, keep its time and ending
    rec = progress.record("red_dust")                 # StoryRecord: runs, endings, last_ending, best, best_by_ending
    progress.to_dict()                                # plain JSON, for the session's story save

The story picker shows a story's last ending and its best time; the story
card shows this run's time (state.elapsed), the best, and whether it is new.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from game.content.story import stories
from game.content.story.state import StoryState

SAVE_VERSION = 1


@dataclass
class StoryRecord:
    runs: int = 0                                         # finished runs
    endings: list[str] = field(default_factory=list)      # every ending reached, in the order first reached
    last_ending: str | None = None
    best: float | None = None                             # the quickest finished run, seconds
    best_by_ending: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"runs": self.runs, "endings": list(self.endings), "last_ending": self.last_ending,
                "best": self.best, "best_by_ending": dict(self.best_by_ending)}

    @classmethod
    def from_dict(cls, data: object, endings: tuple[str, ...]) -> "StoryRecord":
        rec = cls()
        if not isinstance(data, dict):
            return rec
        runs = data.get("runs")
        if isinstance(runs, int) and not isinstance(runs, bool) and runs >= 0:
            rec.runs = runs
        raw = data.get("endings")
        if isinstance(raw, list):
            rec.endings = [e for i, e in enumerate(raw) if isinstance(e, str) and e in endings and e not in raw[:i]]
        last = data.get("last_ending")
        rec.last_ending = last if isinstance(last, str) and last in endings else None
        rec.best = _seconds(data.get("best"))
        raw_best = data.get("best_by_ending")
        if isinstance(raw_best, dict):
            for e in endings:
                t = _seconds(raw_best.get(e))
                if t is not None:
                    rec.best_by_ending[e] = t
        return rec


@dataclass
class StoryProgress:
    records: dict[str, StoryRecord] = field(default_factory=dict)
    current: StoryState | None = None                     # a run in progress, to resume

    def record(self, story_id: str) -> StoryRecord:
        return self.records.setdefault(story_id, StoryRecord())

    def finish(self, state: StoryState) -> bool:
        """Count a finished run (its ending and elapsed time). True when it is the story's new best time.
        A lost ending (Story.lost_endings) is counted as reached, but its time is never a best."""
        rec = self.record(state.story)
        rec.runs += 1
        lost = state.ending in getattr(stories.find(state.story), "lost_endings", ())
        if state.ending is not None:
            if state.ending not in rec.endings:
                rec.endings.append(state.ending)
            rec.last_ending = state.ending
            prev = rec.best_by_ending.get(state.ending)
            if not lost and (prev is None or state.elapsed < prev):
                rec.best_by_ending[state.ending] = state.elapsed
        new_best = not lost and (rec.best is None or state.elapsed < rec.best)
        if new_best:
            rec.best = state.elapsed
        if self.current is state:
            self.current = None
        return new_best

    def to_dict(self) -> dict:
        return {"version": SAVE_VERSION, "records": {k: r.to_dict() for k, r in self.records.items()},
                "current": self.current.to_dict() if self.current is not None else None}

    @classmethod
    def from_dict(cls, data: object) -> "StoryProgress":
        """Never raises; unknown stories and bad parts are dropped."""
        progress = cls()
        if not isinstance(data, dict):
            return progress
        raw = data.get("records")
        if isinstance(raw, dict):
            for sid, rec in raw.items():
                story = stories.find(sid)
                if story is not None:
                    progress.records[sid] = StoryRecord.from_dict(rec, story.endings)
        current = data.get("current")
        if isinstance(current, dict) and stories.find(current.get("story")) is not None:
            state = StoryState.from_dict(current)
            progress.current = None if state.finished else state
        return progress


def _seconds(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0:
        return float(value)
    return None
