"""The story clock: one countdown per story run (lengths in tuning.CLOCK_S: TEA IN 03:30, DAWN IN 02:30, STORM IN 03:45). Pure, deterministic.

Only flights spend it: the story director, with sim seconds (so time warp
spends it faster), unless the flight sets `Flight.warp_spends_clock = False`
(Round Before Tea's two flights), when it spends real seconds. While people
talk (a story scene, the hold after a flight) the clock holds and its decal
shows the time left; the scene counts its seconds into the run's time only
(`StoryState.pass_time`). A scene's `@spend SECONDS` is the one way a scene
takes time off it: story time passing at once (`StoryState.spend_clock`). It
never runs backwards and stops at 00:00; the story decides what that means
(stories/, `Beat.on_out`, and flow.py; a script can ask with `@if clock_out`).

    clock = Clock.for_story("red_dust")
    moments = clock.spend(dt)       # the thresholds crossed this call: "warning", "danger", "out"
    clock.left, clock.total         # seconds
    clock.state                     # "calm" | "warning" | "danger" | "out"
    clock.fraction                  # 1.0 full .. 0.0 out: the candle's height
    clock.out                       # time ran out
    clock.readout()                 # "03:30", whole seconds rounded up (format_seconds for run times)
    clock.stop()                    # the deciding beat is over: spend() does nothing from now on

`announced` remembers which moments the radio has already played this run
(QuestTracker adds to it), so a warning is heard once a run: never again in a
retry or a later flight. Save with
`to_dict()`; `from_dict(data, story)` takes the length and thresholds from the
story's tuning, not from the save, and never raises.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from game.content.story import text, tuning

STATES: tuple[str, ...] = ("calm", "warning", "danger", "out")
MOMENTS: tuple[str, ...] = ("warning", "danger", "out")       # the thresholds, in the order they are crossed


def format_seconds(seconds: float, *, round_up: bool = False) -> str:
    """"MM:SS" (text.CLOCK_READOUT). The clock rounds up (00:01 until it is out); run times round to nearest."""
    s = max(0.0, float(seconds)) if math.isfinite(seconds) else 0.0
    whole = int(math.ceil(s - 1e-9)) if round_up else int(math.floor(s + 0.5))
    return text.CLOCK_READOUT.format(m=whole // 60, s=whole % 60)


@dataclass
class Clock:
    total: float = 0.0              # seconds at the start of the run (0: no clock)
    left: float = 0.0
    warn_at: float = 0.0            # seconds left when it turns "warning"
    danger_at: float = 0.0          # seconds left when it turns "danger"
    running: bool = True
    announced: list[str] = field(default_factory=list)      # moments the radio has played this run

    @classmethod
    def for_story(cls, story_id: str) -> "Clock":
        total = tuning.CLOCK_S[story_id]
        return cls(total, total, tuning.CLOCK_WARN_S[story_id], tuning.CLOCK_DANGER_S[story_id])

    # --------------------------------------------------------------- reading
    @property
    def out(self) -> bool:
        return self.total > 0.0 and self.left <= 0.0

    @property
    def state(self) -> str:
        if self.total <= 0.0:
            return "calm"
        if self.left <= 0.0:
            return "out"
        if self.left <= self.danger_at:
            return "danger"
        if self.left <= self.warn_at:
            return "warning"
        return "calm"

    @property
    def fraction(self) -> float:
        """How much candle is left: 1.0 at the start, 0.0 when the clock runs out (1.0 with no clock)."""
        if self.total <= 0.0:
            return 1.0
        return max(0.0, min(1.0, self.left / self.total))

    @property
    def spent(self) -> float:
        return self.total - self.left

    def reached(self, moment: str) -> bool:
        """True once the clock is at or past a moment ("warning", "danger" or "out")."""
        return STATES.index(self.state) >= STATES.index(moment)

    def readout(self) -> str:
        return format_seconds(self.left, round_up=True)

    # --------------------------------------------------------------- changing
    def spend(self, seconds: float) -> tuple[str, ...]:
        """Take seconds off (ignored when stopped, with no clock, or for a non-positive amount).

        Returns the moments crossed by this call, in order."""
        if not self.running or self.total <= 0.0 or not seconds > 0.0 or self.left <= 0.0:
            return ()
        before = self.left
        self.left = max(0.0, self.left - float(seconds))
        crossed = []
        for moment, at in (("warning", self.warn_at), ("danger", self.danger_at), ("out", 0.0)):
            if before > at >= self.left:
                crossed.append(moment)
        return tuple(crossed)

    def stop(self) -> None:
        self.running = False

    def announce(self, moment: str) -> bool:
        """Mark a moment as played on the radio. Returns False if it already was."""
        if moment in self.announced:
            return False
        self.announced.append(moment)
        return True

    # --------------------------------------------------------------- saving
    def copy(self) -> "Clock":
        return Clock(self.total, self.left, self.warn_at, self.danger_at, self.running, list(self.announced))

    def to_dict(self) -> dict:
        return {"left": self.left, "running": self.running, "announced": list(self.announced)}

    @classmethod
    def from_dict(cls, data: object, story_id: str | None) -> "Clock":
        """A story's clock with the saved time left. Never raises; bad parts fall back to a full clock."""
        clock = cls.for_story(story_id) if story_id in tuning.CLOCK_S else cls()
        if not isinstance(data, dict):
            return clock
        left = data.get("left")
        if isinstance(left, (int, float)) and not isinstance(left, bool) and math.isfinite(left):
            clock.left = max(0.0, min(clock.total, float(left)))
        running = data.get("running")
        if isinstance(running, bool):
            clock.running = running
        announced = data.get("announced")
        if isinstance(announced, list):
            clock.announced = [m for i, m in enumerate(announced)
                               if isinstance(m, str) and m in MOMENTS and m not in announced[:i]]
        return clock
