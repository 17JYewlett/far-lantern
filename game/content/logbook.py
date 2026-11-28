"""The logbook: firsts and records across flights.

`Logbook.claim(summary)` is asked at the end of every flight what was done for
the first time. It returns the lines for the report card ("First orbit",
"First landing on Nib", "New height record: 412 m") and remembers them, so
each is only ever given once. JSON-safe through `to_dict` / `from_dict`; the
scenes keep it in saves/progress.json.

The wording is in game/content/strings.py (`REPORT_FIRSTS`).

`Records` (Be Fast) keeps the personal bests: the fastest time for each
free-flight goal (game/content/goals.py). The session keeps it in
saves/progress.json under "records". Story mode keeps its own endings and
best times (game/content/story/records.py), in the same file under "stories".
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping

from game.content import strings, tuning
from game.content.telemetry import FlightSummary, fmt_distance


@dataclass
class Logbook:
    """What has been done before, across flights. JSON-safe through `to_dict` / `from_dict`."""

    flights: int = 0
    firsts: set[str] = field(default_factory=set)
    best_height: float = 0.0

    def begin_flight(self) -> int:
        """Count a new flight and return its number (1 for the very first)."""
        self.flights += 1
        return self.flights

    def claim(self, summary: FlightSummary, names: Mapping[str, str] | None = None) -> list[str]:
        """Record what this flight achieved. Returns the lines for anything done for the first time.

        Safe to call more than once for the same flight: a first is only ever
        returned once. `names` maps world ids to display names.
        """
        names = names or {}
        label = strings.REPORT_FIRSTS
        lines: list[str] = []

        def first(key: str, text: str) -> bool:
            if key in self.firsts:
                return False
            self.firsts.add(key)
            lines.append(text)
            return True

        new_liftoff = summary.lifted_off and first("liftoff", label["liftoff"])
        if summary.left_atmosphere:
            first("space", label["space"])
        if summary.reached_orbit:
            first("orbit", label["orbit"])
        for body_id in summary.visited:
            first("reach:" + body_id, label["reach"].format(body=names.get(body_id, body_id)))
        if summary.outcome == "landed":
            clean = summary.upright and summary.parts_lost == 0
            if not summary.at_home:
                body = names.get(summary.body_id, summary.body_id)
                if first("landing:" + summary.body_id, label["landing_on"].format(body=body)) and clean:
                    self.firsts.add("landing")          # one line says both
            elif clean and summary.lifted_off:
                first("landing", label["landing"])
        # the height record: worth a line only once there is an earlier flight to beat
        beaten = summary.max_height > self.best_height + tuning.REPORT_RECORD_MARGIN
        if beaten and summary.max_height >= tuning.REPORT_RECORD_MIN and self.best_height > 0.0 and not new_liftoff:
            lines.append(label["record"].format(height=fmt_distance(summary.max_height)))
        self.best_height = max(self.best_height, summary.max_height)
        return lines

    def to_dict(self) -> dict:
        """JSON-safe copy."""
        return {"flights": self.flights, "firsts": sorted(self.firsts), "best_height": round(self.best_height, 2)}

    @classmethod
    def from_dict(cls, data: dict | None) -> "Logbook":
        """Restore from `to_dict()`. Missing or broken data gives an empty logbook."""
        data = data if isinstance(data, dict) else {}
        try:
            flights = max(0, int(data.get("flights", 0)))
            best = max(0.0, float(data.get("best_height", 0.0)))
        except (TypeError, ValueError):
            flights, best = 0, 0.0
        firsts = data.get("firsts", ())
        return cls(flights=flights, best_height=best,
                   firsts={str(x) for x in firsts} if isinstance(firsts, (list, tuple, set)) else set())


# ============================================================================
# Be Fast: personal bests for the free-flight goals
# ============================================================================
def _seconds(value: object) -> float | None:
    """A time read from a save: a finite, non-negative number of seconds, or None."""
    try:
        t = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return t if math.isfinite(t) and t >= 0.0 else None


@dataclass
class Records:
    """Personal bests across flights and boots: goal id (game/content/goals.py) -> the fastest time,
    sim seconds from liftoff. JSON-safe through `to_dict` / `from_dict`."""

    goals: dict[str, float] = field(default_factory=dict)

    def best(self, goal_id: str) -> float | None:
        """The personal best for a goal, or None if it has never been done."""
        return self.goals.get(goal_id)

    def note_goal(self, goal_id: str, seconds: float) -> bool:
        """A goal was met in `seconds`. Returns True if that is a new best (the first time always is)."""
        t = _seconds(seconds)
        if t is None:
            return False
        old = self.goals.get(goal_id)
        if old is not None and t >= old - tuning.GOAL_BEST_MARGIN:
            return False
        self.goals[goal_id] = t
        return True

    def to_dict(self) -> dict:
        """JSON-safe copy."""
        return {"goals": {k: round(v, 3) for k, v in sorted(self.goals.items())}}

    @classmethod
    def from_dict(cls, data: object) -> "Records":
        """Restore from `to_dict()`. Anything missing, broken or of the wrong type is left out."""
        data = data if isinstance(data, dict) else {}
        goals_in = data.get("goals")
        goals: dict[str, float] = {}
        if isinstance(goals_in, dict):
            for key, value in goals_in.items():
                t = _seconds(value)
                if t is not None:
                    goals[str(key)] = t
        return cls(goals=goals)
