"""Be Fast in free flight: timed goals, their par times, and the clock.

    Goal          one goal: an id, what counts (a kind and a world), and its times
    GOALS         the table, in the order a goal picker lists them
    next_goal     what to try next once a goal is met (the first never done)
    ClockFace     what the clock decal shows for one frame, in either mode (hud_feed.fill_clock
                  copies it into HudState)
    Stopwatch     free flight's clock: counts up from liftoff
    countdown_face  the face of a story's countdown (game/content/story/clock.Clock)
    GoalResult    one goal met (or not yet): time, par, tier, the best before, a new best
    GoalTracker   watches one flight's SimEvents and runs the clock for the active goal

A goal's time is sim seconds from the liftoff off the home pad: time warp
counts, because warp is a way of being quick. Every goal met on a flight is
timed (a split) and can set a personal best; the active goal is the one the
clock, the par and the candle are about, and the clock stops when it is met
or the flight ends. A liftoff from anywhere but the home pad (a preset that
starts in orbit or on a moon) never starts the clock.

Tiers: 1 is at or under par, 2 and 3 are quicker marks; 0 is met, but slowly.
The numbers (measured with the sim's autopilots) are `tuning.GOAL_TIMES`; the
names, tier titles and speed epithets are in strings.py ("Be Fast").

Story mode has its own countdown (game/content/story/clock.py, spent by its
scenes and flights); `countdown_face` shows it on the same decal, with the
same candle, through the same HudState fields.

Switch: `config.FLIGHT_CLOCK` (off: the tracker never arms; no clock, no candle).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Iterable, Mapping

from game import config
from game.content import strings, tuning
from game.content.lantern import candle_for_countdown, candle_for_par
from game.content.logbook import Records
from game.content.telemetry import fmt_clock, fmt_gap  # noqa: F401  (re-exported)
from game.sim.events import SimEvent
from game.sim.system_gen import SYSTEM

if TYPE_CHECKING:
    from game.sim.bodies import SolarSystem

Times = tuple[float, float, float]      # (par, tier 2 mark, tier 3 mark), seconds


@dataclass(frozen=True)
class Goal:
    """One free-flight goal. `body` "" means the home world; `via` lists the landing goals a wake can be."""

    id: str
    kind: str                    # "orbit" | "home" | "land" | "wake"
    body: str = ""
    via: tuple[str, ...] = ()


GOALS: tuple[Goal, ...] = (
    Goal("orbit", "orbit"),
    Goal("home", "home"),
    Goal("land_moon", "land", "moon"),
    Goal("wake", "wake", via=("land_moon", "land_mars")),
    Goal("land_mars", "land", "mars"),
)
GOAL_IDS: tuple[str, ...] = tuple(g.id for g in GOALS)
_BY_ID = {g.id: g for g in GOALS}


def get(goal_id: str) -> Goal | None:
    return _BY_ID.get(goal_id)


def times_for(goal: Goal, asleep: Iterable[str] = ()) -> Times | None:
    """A goal's (par, tier 2, tier 3). A wake takes the times of landing on the nearest sleeping world it lists;
    None when there is nothing it could be (every world it lists is awake, or the hook is off)."""
    if goal.kind != "wake":
        return tuning.GOAL_TIMES.get(goal.id)
    asleep = set(asleep)
    options = [tuning.GOAL_TIMES[g] for g in goal.via if g in tuning.GOAL_TIMES and _BY_ID[g].body in asleep]
    return min(options, default=None)


def available(asleep: Iterable[str] = ()) -> list[str]:
    """The goal ids a flight can be timed against now, in table order."""
    asleep = tuple(asleep)
    return [g.id for g in GOALS if times_for(g, asleep) is not None]


def default_goal(records: Records | None, asleep: Iterable[str] = (), chosen: str = "") -> str:
    """The goal to time: the chosen one if it is still possible, else the first never done, else the first."""
    ids = available(asleep)
    if chosen in ids:
        return chosen
    for goal_id in ids:
        if records is None or records.best(goal_id) is None:
            return goal_id
    return ids[0] if ids else ""


def next_goal(records: Records | None, asleep: Iterable[str] = (), met: Iterable[str] = ()) -> str | None:
    """What to try next once a goal is met: the first goal in table order that can be timed now, has never been
    done (no best) and was not met this flight (`met`). None when every goal has been done."""
    met = set(met)
    for goal_id in available(asleep):
        if goal_id not in met and (records is None or records.best(goal_id) is None):
            return goal_id
    return None


def tier_for(times: Times, seconds: float) -> int:
    """3, 2 or 1 for a time at or under that tier's mark (1 is par); 0 for slower than par."""
    par, quick, fastest = times
    if seconds <= fastest:
        return 3
    if seconds <= quick:
        return 2
    return 1 if seconds <= par else 0


def tier_mark(times: Times, tier: int) -> float | None:
    """The time a tier must be beaten by (None for tier 0)."""
    return {1: times[0], 2: times[1], 3: times[2]}.get(tier)


def goal_name(goal_id: str, names: Mapping[str, str] | None = None, home_id: str = "earth") -> str:
    """The goal, ready to print ("Land on the Moon"). `names` maps world ids to their names (default: the
    Solar System's own, game/sim/system_gen.SYSTEM)."""
    return _fill(strings.GOAL_NAMES.get(goal_id, goal_id), goal_id, names, home_id)


def goal_blurb(goal_id: str, names: Mapping[str, str] | None = None, home_id: str = "earth") -> str:
    """One line saying what the goal asks, for a goal picker."""
    return _fill(strings.GOAL_BLURBS.get(goal_id, ""), goal_id, names, home_id)


_WORLD_NAMES = {spec.id: spec.name for spec in SYSTEM}


def _fill(text: str, goal_id: str, names: Mapping[str, str] | None, home_id: str) -> str:
    goal = _BY_ID.get(goal_id)
    body = (goal.body if goal is not None else "") or home_id
    known = _WORLD_NAMES if names is None else names
    return text.format(body=known.get(body, _WORLD_NAMES.get(body, body.capitalize())))


# ============================================================================
# The clock
# ============================================================================
@dataclass
class ClockFace:
    """What the clock decal shows for one frame. hud_feed.fill_clock copies it into HudState."""

    label: str = ""                    # "T+", or a story's "DAWN IN"; "" hides the clock
    seconds: float | None = None       # elapsed (counting up) or left (counting down)
    text: str = ""                     # `seconds` ready to print
    countdown: bool = False
    running: bool = False
    state: str = "calm"                # "calm" | "warning" | "danger" | "met" | "out"
    goal_id: str = ""
    goal_name: str = ""
    par: float | None = None
    best: float | None = None
    tier: int = 0                      # the tier reached, once the goal is met
    tier_open: int = 0                 # while running: the best tier still in reach
    next_mark: float | None = None     # while running: when `tier_open` is lost (seconds on the clock)
    met: bool = False
    candle: float | None = None        # 0..1 of the candle left; None = no candle


@dataclass
class Stopwatch:
    """Free flight's clock: counts up while running. `warn_at` is when its face turns "warning" (par)."""

    label: str = ""
    elapsed: float = 0.0
    running: bool = False
    warn_at: float | None = None

    @property
    def state(self) -> str:
        return "warning" if self.warn_at is not None and self.elapsed >= self.warn_at else "calm"

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def reset(self) -> None:
        self.elapsed, self.running = 0.0, False

    def sync(self, elapsed: float) -> None:
        """Set the time on the clock: it follows the sim's own time, so time warp counts."""
        self.elapsed = max(0.0, float(elapsed))


def countdown_face(clock: object, label: str) -> ClockFace:
    """The face of a story's countdown (game/content/story/clock.Clock: `left`, `total`, `state`, `running`,
    `readout()`). The candle burns down with it and is out at zero. An empty face if it has no time at all."""
    total = float(getattr(clock, "total", 0.0) or 0.0)
    if total <= 0.0:
        return ClockFace()
    left = max(0.0, float(getattr(clock, "left", 0.0)))
    readout = getattr(clock, "readout", None)
    return ClockFace(label=label, seconds=left, text=readout() if callable(readout) else fmt_clock(left, True),
                     countdown=True, running=bool(getattr(clock, "running", False)),
                     state=str(getattr(clock, "state", "calm")), candle=candle_for_countdown(left, total))


def _number(value: object) -> float | None:
    try:
        x = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


# ============================================================================
# One flight
# ============================================================================
@dataclass
class GoalResult:
    """A goal on one flight: met (with its split), or not yet (with the time so far)."""

    goal_id: str
    name: str
    met: bool
    time: float                        # seconds from liftoff
    par: float
    tier: int = 0                      # 0..3; 0 if not met or slower than par
    best_before: float | None = None   # the personal best before this flight's time
    best: float | None = None          # the personal best now
    new_best: bool = False             # this time is the new best (the first time always is)
    times: Times = field(default=(0.0, 0.0, 0.0))


class GoalTracker:
    """The clock and the goals for one flight scene. Feed it every SimEvent and the sim time each frame."""

    def __init__(self, system: "SolarSystem", records: Records | None = None, names: Mapping[str, str] | None = None,
                 enabled: bool | None = None) -> None:
        self.home_id = system.home.id
        self.home_radius = system.home.radius
        self.pad_angle = system.pad_angle
        self.names = dict(names) if names is not None else {b.id: b.name for b in system.bodies}
        self.records = records if records is not None else Records()
        self.enabled = bool(getattr(config, "FLIGHT_CLOCK", True) if enabled is None else enabled)
        self.clock = Stopwatch(label=strings.CLOCK_LABEL)
        self.begin(armed=False)

    # ------------------------------------------------------------------ flights
    def begin(self, goal_id: str = "", *, armed: bool = True, asleep: Iterable[str] = ()) -> None:
        """A rocket stands ready. `armed`: it is on the home pad, so its liftoff starts the clock.

        `goal_id` is the goal the player chose ("" picks `default_goal`); `asleep`
        the worlds still asleep (what a wake can be).
        """
        self.asleep = tuple(asleep)
        self.times: dict[str, Times] = {}
        for goal in GOALS:
            times = times_for(goal, self.asleep)
            if times is not None:
                self.times[goal.id] = times
        self.goal_id = default_goal(self.records, self.asleep, goal_id) if self.enabled else ""
        self.armed = bool(armed and self.goal_id)
        self.liftoff_time: float | None = None
        self.ended = False
        self.left_air = False
        self.results: dict[str, GoalResult] = {}         # goals met this flight, in the order met
        self._pending_wakes: list[str] = []
        self._landed_at: dict[str, float] = {}
        self.clock.reset()
        self.clock.warn_at = self.par

    @property
    def par(self) -> float | None:
        """The active goal's par, seconds."""
        times = self.times.get(self.goal_id)
        return times[0] if times else None

    @property
    def running(self) -> bool:
        return self.clock.running

    @property
    def met(self) -> bool:
        """Has the active goal been met this flight?"""
        return self.goal_id in self.results

    @property
    def elapsed(self) -> float:
        """Seconds on the clock."""
        return self.clock.elapsed

    def note(self, event: SimEvent) -> list[GoalResult]:
        """One sim event. Returns the goals it met (usually none)."""
        kind, data = event.kind, event.data
        if not self.armed:
            return []
        if kind == "liftoff":
            if self.liftoff_time is None and data.get("from_pad", True) and data.get("body", self.home_id) == self.home_id:
                self.liftoff_time = event.time
                self.clock.start()
            return []
        if self.liftoff_time is None or self.ended:
            return []
        if kind == "atmo_exit" and data.get("body") == self.home_id:
            self.left_air = True
        elif kind == "orbit_reached":
            return self._meet_kind("orbit", str(data.get("body", "")), event.time)
        elif kind == "landed":
            body = str(data.get("body", ""))
            self._landed_at[body] = event.time
            met = self._wakes(event.time, body)
            if data.get("upright", True):
                met += self._meet_kind("land", body, event.time)
                if body == self.home_id and self.left_air and self._near_pad(data.get("angle")):
                    met += self._meet("home", event.time)
            return met
        elif kind == "crash":
            self.end(event.time)
        return []

    def note_woke(self, body_id: str, time: float | None = None) -> list[GoalResult]:
        """The hook says a world woke. Matched with that world's landing event (it may come later this frame)."""
        if not self.armed or self.liftoff_time is None or self.ended:
            return []
        if time is not None:
            return self._meet("wake", time)
        self._pending_wakes.append(body_id)
        return self._wakes(None, None)

    def update(self, now: float) -> list[GoalResult]:
        """Once a frame with the sim time: the clock follows it. A wake with no landing to match is timed now."""
        met = self._wakes(now, None, flush=True)
        if self.running and self.liftoff_time is not None:
            self.clock.sync(now - self.liftoff_time)
        return met

    def end(self, time: float | None = None) -> None:
        """The flight is over (a crash, adrift): the clock stops where it is."""
        if self.liftoff_time is not None and self.running and time is not None:
            self.clock.sync(time - self.liftoff_time)
        self.clock.stop()
        self.ended = True

    # ------------------------------------------------------------------ meeting
    def _near_pad(self, angle: object) -> bool:
        a = _number(angle)
        if a is None:
            return False
        return abs((a - self.pad_angle + math.pi) % (2.0 * math.pi) - math.pi) * self.home_radius <= tuning.GOAL_HOME_RADIUS_M

    def _wakes(self, time: float | None, body: str | None, flush: bool = False) -> list[GoalResult]:
        """Time the pending wakes: against `body`'s landing (now or earlier this flight), or at `time` if flushing."""
        met: list[GoalResult] = []
        for woke in list(self._pending_wakes):
            at = self._landed_at.get(woke)
            if at is None and (flush or woke == body):
                at = time
            if at is not None:
                self._pending_wakes.remove(woke)
                met += self._meet("wake", at)
        return met

    def _meet_kind(self, kind: str, body: str, time: float) -> list[GoalResult]:
        out: list[GoalResult] = []
        for goal in GOALS:
            if goal.kind == kind and (goal.body or self.home_id) == body:
                out += self._meet(goal.id, time)
        return out

    def _meet(self, goal_id: str, time: float) -> list[GoalResult]:
        times = self.times.get(goal_id)
        if times is None or goal_id in self.results or self.liftoff_time is None:
            return []
        seconds = max(0.0, time - self.liftoff_time)
        before = self.records.best(goal_id)
        new_best = self.records.note_goal(goal_id, seconds)
        result = GoalResult(goal_id, goal_name(goal_id, self.names, self.home_id), True, seconds, times[0],
                            tier_for(times, seconds), before, self.records.best(goal_id), new_best, times)
        self.results[goal_id] = result
        if goal_id == self.goal_id:
            self.clock.sync(seconds)
            self.clock.stop()
        return [result]

    # ------------------------------------------------------------------ reading
    @property
    def candle(self) -> float | None:
        """0..1 of the candle left: full on the pad, burning down with time against par. None with no clock."""
        if not self.armed:
            return None
        return candle_for_par(self.clock.elapsed, self.par)

    def result(self, goal_id: str | None = None) -> GoalResult | None:
        """A goal's result this flight: its split if met, else the time so far (None if it cannot be timed)."""
        goal_id = goal_id or self.goal_id
        if goal_id in self.results:
            return self.results[goal_id]
        times = self.times.get(goal_id)
        if times is None or not self.armed:
            return None
        best = self.records.best(goal_id)
        return GoalResult(goal_id, goal_name(goal_id, self.names, self.home_id), False, self.clock.elapsed, times[0], 0,
                          best, best, False, times)

    def card_result(self) -> GoalResult | None:
        """The goal the flight card is about: the active goal if met, else the latest goal met, else the active one."""
        if self.liftoff_time is None:
            return None
        if self.met or not self.results:
            return self.result()
        return list(self.results.values())[-1]

    def splits(self) -> list[GoalResult]:
        """Every goal met this flight, in the order met."""
        return list(self.results.values())

    def face(self) -> ClockFace:
        """What the clock decal shows now. Empty (label "") when there is no clock for this flight."""
        if not self.armed:
            return ClockFace()
        times = self.times[self.goal_id]
        elapsed = self.clock.elapsed
        result = self.results.get(self.goal_id)
        tier_open = 0 if result is not None else tier_for(times, elapsed)
        return ClockFace(
            label=self.clock.label, seconds=elapsed, text=fmt_clock(elapsed), countdown=False,
            running=self.running, state="met" if result is not None else self.clock.state,
            goal_id=self.goal_id, goal_name=goal_name(self.goal_id, self.names, self.home_id), par=times[0],
            best=self.records.best(self.goal_id), tier=result.tier if result is not None else 0,
            tier_open=tier_open, next_mark=tier_mark(times, tier_open), met=result is not None,
            candle=self.candle)
