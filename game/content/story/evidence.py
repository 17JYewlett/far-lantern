"""Frost Morning's evidence, and the chart of past flights it is built from.

`EVIDENCE` is the catalogue: what each item is called and which story it
belongs to. Where each item comes from (the cold-soak flight, or the meeting,
where Sconce opens with the records' damaged-only chart and Gauge brings the
chart of every flight) is the story's data (stories/frost_morning.py,
`Story.evidence`). `FLIGHTS` is the record of the
twelve earlier flights of the Long Lantern's booster family: launch-morning
temperature and how badly the joint seals came back. All of it is invented.

The data is shaped to teach one thing. The records' damaged-only chart
(`chart_points("chart_damaged")`, drawn after flight tuning.DAMAGED_CHART_UP_TO)
shows only the flights that came back sooty: the dots wander about, and the
worst of them is on a warm morning, so it looks like noise (Sconce's case,
"so it's not the cold"). The chart of every
flight (`chart_points("chart_all")`) makes the picture plain: every cold
morning came back damaged, the two coldest (flown since the old chart was
drawn) badly, and nearly every warm one came back clean. `trend()` gives the
correlation so a test can hold the data to that shape.

The memo (`memo`) is a paper, not a chart: Tallow's warning from last winter
that the seals do not like the cold, with Director Sconce's initials at the
foot (he signed it as read, and forgot). It is found in the records room, so
Story.evidence gives it a scene source (for example "scene:records"); its
words are text.MEMO_* and game/ui/evidence.py draws it (draw_memo).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game.content.story import text, tuning


@dataclass(frozen=True)
class Evidence:
    """One item on the evidence board."""

    id: str
    story: str            # the story it belongs to

    @property
    def title(self) -> str:
        return text.EVIDENCE_TITLES[self.id]

    @property
    def line(self) -> str:
        return text.EVIDENCE_LINES[self.id]


EVIDENCE: dict[str, Evidence] = {
    e.id: e
    for e in (
        Evidence("stiff_seal", "frost_morning"),      # earned in flight: the test joint came home safely
        Evidence("chart_damaged", "frost_morning"),   # the meeting: Sconce opens with it (MeetingRule.opener)
        Evidence("chart_all", "frost_morning"),       # the meeting: Gauge's answer (every flight)
        Evidence("memo", "frost_morning"),            # the records room: Tallow's warning from last winter
    )
}
EVIDENCE_IDS: tuple[str, ...] = tuple(EVIDENCE)


@dataclass(frozen=True)
class FlightRecord:
    """One earlier flight on the chart."""

    number: int           # 1..12, in the order they flew
    temp_c: float         # air at the pad on launch morning
    damage: int           # 0 clean .. tuning.DAMAGE_MAX badly scorched

    @property
    def label(self) -> str:
        return text.CHART_FLIGHT_LABEL.format(n=self.number)

    @property
    def on_damaged_chart(self) -> bool:
        """On the records' old chart of damaged flights (drawn after flight DAMAGED_CHART_UP_TO)."""
        return self.damage > 0 and self.number <= tuning.DAMAGED_CHART_UP_TO


FLIGHTS: tuple[FlightRecord, ...] = (
    FlightRecord(1, 22.0, 0),
    FlightRecord(2, 19.0, 0),
    FlightRecord(3, 13.0, 2),
    FlightRecord(4, 24.0, 2),       # the warm damaged flight: the director's point, which the full chart answers
    FlightRecord(5, 21.0, 0),
    FlightRecord(6, 16.0, 1),
    FlightRecord(7, 26.0, 0),
    FlightRecord(8, 18.0, 1),
    FlightRecord(9, 6.0, 3),        # the coldest flight before tomorrow; newer than the damaged-only chart
    FlightRecord(10, 20.0, 0),
    FlightRecord(11, 23.0, 0),
    FlightRecord(12, 8.0, 3),       # the second coldest; newer than the damaged-only chart
)


def chart_points(chart_id: str) -> list[FlightRecord]:
    """The flights a chart shows: "chart_damaged" (the old damaged-only chart) or "chart_all" (every flight)."""
    if chart_id == "chart_damaged":
        return [f for f in FLIGHTS if f.on_damaged_chart]
    if chart_id == "chart_all":
        return list(FLIGHTS)
    raise KeyError(f"not a chart: {chart_id!r}")


def trend(points: list[FlightRecord]) -> float:
    """Pearson correlation of temperature against damage (-1: colder means worse; 0: no pattern)."""
    n = len(points)
    if n < 2:
        return 0.0
    mx = sum(p.temp_c for p in points) / n
    my = sum(p.damage for p in points) / n
    sxy = sum((p.temp_c - mx) * (p.damage - my) for p in points)
    sxx = sum((p.temp_c - mx) ** 2 for p in points)
    syy = sum((p.damage - my) ** 2 for p in points)
    if sxx <= 0.0 or syy <= 0.0:
        return 0.0
    return sxy / math.sqrt(sxx * syy)


def chart_range() -> tuple[tuple[float, float], tuple[int, int]]:
    """((x min, x max) in degrees C, (0, damage max)) for drawing either chart on the same axes."""
    return (tuning.CHART_TEMP_RANGE_C, (0, tuning.DAMAGE_MAX))
