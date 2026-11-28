"""Flight telemetry: what the flight report knows about a flight.

    Sample            one moment of a flight: plain numbers the scene reads off the World
    FlightRecorder    a ring buffer of the last ~10 s of Samples plus whole-flight totals;
                      `note(event)` feeds it the sim's events
    FlightSummary     the handful of facts the report's rules look at (`recorder.summary()`)

Nothing here judges anything: the rules are in game/content/report.py and the
firsts in game/content/logbook.py. Plain Python, no pygame, so tests can feed
it made-up flights.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

from game.content import strings, tuning
from game.sim.events import SimEvent

ADRIFT = "adrift"             # an outcome (and the id of its rule): leaving the home world with dry tanks


@dataclass
class Sample:
    """One moment of a flight. Every field has a default so tests can set only what they need."""

    time: float = 0.0               # sim seconds
    body_id: str = ""               # the world whose pull the vessel is in
    altitude: float = 0.0           # metres above the terrain directly below
    height_home: float = 0.0        # metres above the home world's surface, wherever the vessel is
    speed: float = 0.0              # m/s relative to that world
    vertical_speed: float = 0.0     # m/s, positive = climbing
    horizontal_speed: float = 0.0   # m/s along the ground, never negative
    throttle: float = 0.0           # what the engines are doing, 0..1
    fuel: float = 1.0               # fuel the running stage can reach, 0..1
    tilt: float = 0.0               # radians between the nose and straight up, 0..pi
    spin: float = 0.0               # rad/s
    engine_ok: bool = True          # an engine could fire right now (it exists and has fuel)
    grounded: bool = False          # standing on, or touching, the ground


@dataclass
class FlightSummary:
    """What the rules look at. Built by `FlightRecorder.summary()`; tests may also build one by hand."""

    outcome: str = "crash"          # "crash" | "landed" | "adrift" | "aloft"
    cause: str = ""                 # the sim's crash cause: "impact" | "pod" | "gas" | "star"
    body_id: str = ""               # where it ended
    home_id: str = ""
    flight_time: float = 0.0        # seconds since liftoff
    max_height: float = 0.0         # metres above the home world's surface
    max_speed: float = 0.0
    arrival_speed: float = 0.0      # m/s at the crash or the touchdown
    arrival_vertical: float = 0.0   # the downward part of it (never negative)
    arrival_horizontal: float = 0.0
    arrival_tilt_deg: float = 0.0   # lean from straight up at that moment
    fuel_left: float = 1.0          # 0..1, the running stage
    fuel_ran_out: bool = False      # the running stage ran dry before the end
    stage_waiting: bool = False     # ... while another stage was still attached, never let go
    engine_ok: bool = True          # an engine could still fire at the end
    throttle_late: float = 0.0      # mean throttle over the last tuning.REPORT_LATE_SECONDS
    dive_fraction: float = 0.0      # share of those seconds spent burning with the nose at the ground
    max_spin: float = 0.0           # fastest spin while airborne in the buffer, rad/s
    staged_away: bool = False       # a stage that still had fuel was let go inside the buffer
    lifted_off: bool = True
    left_atmosphere: bool = False
    reached_orbit: bool = False
    visited: tuple[str, ...] = ()   # other worlds whose pull it entered, in order
    parts_start: int = 0
    parts_left: int = 0             # still attached at the end
    parts_dropped: int = 0          # let go on purpose on the way: stages and spent boosters
    has_legs: bool = False
    upright: bool = True            # landed outcomes: standing rather than lying
    on_pad: bool = False
    woke: bool = False              # the landing woke the world (the hook)

    @property
    def at_home(self) -> bool:
        """Did it end on (or around) the home world?"""
        return self.body_id == self.home_id

    @property
    def parts_lost(self) -> int:
        """Parts that broke off on the way (not the ones let go on purpose)."""
        return max(0, self.parts_start - self.parts_dropped - self.parts_left)


class FlightRecorder:
    """Remembers the last few seconds of a flight in detail and the whole flight in outline.

    The scene calls `record(sample)` once per frame while the vessel exists and
    `note(event)` for every sim event. `summary()` can be asked at any moment.
    """

    def __init__(self, home_id: str = "", seconds: float | None = None, interval: float | None = None) -> None:
        self.home_id = home_id
        self.seconds = float(tuning.REPORT_BUFFER_SECONDS if seconds is None else seconds)
        self.interval = float(tuning.REPORT_SAMPLE_INTERVAL if interval is None else interval)
        self.samples: deque[Sample] = deque()
        self.reset()

    # ------------------------------------------------------------------ set-up
    def reset(self, parts: int = 0, has_legs: bool = False) -> None:
        """Forget everything: a new rocket is on the pad."""
        self.samples.clear()
        self.last: Sample | None = None         # the most recent sample, whether or not it was kept
        self.start_time: float | None = None    # time of the first sample
        self.liftoff_time: float | None = None
        self.liftoffs = 0
        self.max_height = 0.0
        self.max_speed = 0.0
        self.left_atmosphere = False
        self.orbits: set[str] = set()
        self.visited: list[str] = []
        self.woke: set[str] = set()
        self.parts_start = int(parts)
        self.parts_lost = 0                     # broken off
        self.parts_dropped = 0                  # let go on purpose (stages, spent boosters)
        self.has_legs = bool(has_legs)
        self.crash: dict | None = None          # the crash event's data (plus "time")
        self.touchdown: dict | None = None      # the hardest touchdown since the last liftoff
        self.landed: dict | None = None         # the last "landed" event's data (plus "time")
        self.adrift_time: float | None = None   # when the scene called it: leaving for good, nothing to burn
        self._dry = False                       # the running stage has run out
        self._stage_waiting = False             # ... with another stage still attached above it
        self._stage_time: float | None = None   # when a stage was last let go ...
        self._stage_wet = False                 # ... and whether it still had fuel
        # A crash is often a second-long sequence (fins, engine, tank, then the pod). What the
        # rules should judge is the moment BEFORE the first knock, so that moment is kept aside.
        self._impact: Sample | None = None
        self._impact_time = 0.0
        self._impact_dry = False
        self.events: dict[str, int] = {}

    # ------------------------------------------------------------------ feeding
    def record(self, sample: Sample) -> None:
        """Take this frame's telemetry. One sample per `interval` seconds is kept for `seconds` seconds."""
        if self.last is not None and sample.time < self.last.time:
            self.samples.clear()                # time went backwards: a new world
        if self.start_time is None:
            self.start_time = sample.time
        self.last = sample
        self.max_speed = max(self.max_speed, sample.speed)
        self.max_height = max(self.max_height, sample.height_home)
        if not self.samples or sample.time - self.samples[-1].time >= self.interval - 1e-9:
            self.samples.append(sample)
            horizon = sample.time - self.seconds
            while len(self.samples) > 1 and self.samples[0].time < horizon:
                self.samples.popleft()

    def note(self, event: SimEvent) -> None:
        """Take a sim event. Unknown kinds are only counted."""
        kind, data = event.kind, event.data
        self.events[kind] = self.events.get(kind, 0) + 1
        if kind == "liftoff":
            self.liftoffs += 1
            if self.liftoff_time is None:
                self.liftoff_time = event.time
            self.touchdown = None
            self.landed = None
        elif kind == "fuel_out":
            self._dry = True
            self._stage_waiting = int(data.get("stages_left", 0)) > 0
        elif kind == "staged":
            self._stage_time = event.time
            self._stage_wet = not self._dry
            self._dry = False                   # a fresh stage, perhaps with fuel of its own
            self._stage_waiting = False
            self.parts_dropped += int(data.get("dropped_parts", 0))
        elif kind == "booster_dropped":
            self.parts_dropped += len(data.get("parts", ()))
        elif kind == "atmo_exit":
            if data.get("body", self.home_id) == self.home_id:
                self.left_atmosphere = True
        elif kind == "orbit_reached":
            self.orbits.add(str(data.get("body", "")))
        elif kind == "soi_change":
            target = str(data.get("to", ""))
            if target and target != self.home_id and target not in self.visited:
                self.visited.append(target)
        elif kind == "part_destroyed":
            self._mark_impact(event.time)
            self.parts_lost += 1
        elif kind == "touchdown":
            self._mark_impact(event.time)
            if self.touchdown is None or float(data.get("speed", 0.0)) > float(self.touchdown.get("speed", 0.0)):
                self.touchdown = dict(data)
        elif kind == "landed":
            self.landed = dict(data, time=event.time)
        elif kind == "crash":
            self.crash = dict(data, time=event.time)

    def _mark_impact(self, time: float) -> None:
        """Keep the last sample before the ground was first touched (the first knock of a sequence wins)."""
        if self.last is None:
            return
        if self._impact is None or time - self._impact_time > tuning.REPORT_IMPACT_SECONDS:
            self._impact, self._impact_time, self._impact_dry = self.last, time, self._dry

    def note_woke(self, body_id: str) -> None:
        """The content layer says this landing woke a world (the hook)."""
        self.woke.add(body_id)

    def mark_adrift(self, time: float | None = None) -> None:
        """The scene says the flight is over in the gentlest way: coasting away with dry tanks."""
        self.adrift_time = time if time is not None else (self.last.time if self.last is not None else 0.0)

    def window(self, seconds: float | None = None) -> list[Sample]:
        """The remembered samples from the last `seconds` (default: the whole buffer), oldest first."""
        out = list(self.samples)
        if self.last is not None and (not out or out[-1] is not self.last):
            out.append(self.last)
        if not out:
            return out
        horizon = out[-1].time - (self.seconds if seconds is None else min(seconds, self.seconds)) - 1e-9
        return [s for s in out if s.time >= horizon]

    # ----------------------------------------------------------------- summary
    def summary(self) -> FlightSummary:
        """Boil the flight down to the facts the rules use."""
        last = self.last or Sample()
        dry = self._dry
        end_time = last.time
        if self.crash is not None:
            outcome, end_time = "crash", float(self.crash.get("time", end_time))
        elif self.landed is not None:
            outcome, end_time = "landed", float(self.landed.get("time", end_time))
        elif self.adrift_time is not None:
            outcome, end_time = ADRIFT, self.adrift_time
        else:
            outcome = "aloft"
        began = self.liftoff_time if self.liftoff_time is not None else self.start_time
        flight_time = max(0.0, end_time - began) if began is not None else 0.0
        if (outcome == "crash" and self._impact is not None
                and end_time - self._impact_time <= tuning.REPORT_IMPACT_SECONDS):
            last, dry = self._impact, self._impact_dry       # judge the moment before the first knock
        buffer = [x for x in self.window() if x.time <= last.time]
        late = [x for x in buffer if x.time >= last.time - tuning.REPORT_LATE_SECONDS]
        airborne = [x for x in buffer if not x.grounded]

        dive_tilt = math.radians(tuning.REPORT_DIVE_TILT_DEG)
        throttle_late = sum(s.throttle for s in late) / len(late) if late else 0.0
        diving = sum(1 for s in late if s.throttle >= tuning.REPORT_BURNING and s.tilt >= dive_tilt
                     and s.vertical_speed < 0.0)
        staged_late = self._stage_time is not None and end_time - self._stage_time <= self.seconds

        s = FlightSummary(
            outcome=outcome, home_id=self.home_id, body_id=last.body_id or self.home_id,
            flight_time=flight_time, max_height=self.max_height, max_speed=self.max_speed,
            arrival_speed=last.speed, arrival_vertical=max(0.0, -last.vertical_speed),
            arrival_horizontal=last.horizontal_speed, arrival_tilt_deg=math.degrees(last.tilt),
            fuel_left=max(0.0, min(1.0, last.fuel)),
            fuel_ran_out=dry or (last.fuel <= tuning.REPORT_DRY_FUEL and not last.engine_ok),
            stage_waiting=self._stage_waiting,
            engine_ok=last.engine_ok, throttle_late=throttle_late,
            dive_fraction=diving / len(late) if late else 0.0,
            max_spin=max((abs(x.spin) for x in airborne), default=0.0),
            staged_away=staged_late and self._stage_wet and not last.engine_ok,
            lifted_off=self.liftoffs > 0, left_atmosphere=self.left_atmosphere,
            reached_orbit=bool(self.orbits), visited=tuple(self.visited),
            parts_start=self.parts_start,
            parts_left=max(0, self.parts_start - self.parts_lost - self.parts_dropped),
            parts_dropped=self.parts_dropped, has_legs=self.has_legs,
        )
        if outcome == "crash":
            crash = self.crash or {}
            s.cause = str(crash.get("cause", ""))
            s.body_id = str(crash.get("body", s.body_id))
            if self.last is None:               # no telemetry at all: trust the event
                s.arrival_speed = float(crash.get("speed", 0.0))
                s.arrival_vertical = s.arrival_speed
        elif outcome == "landed":
            landed = self.landed or {}
            touch = self.touchdown or {}
            s.body_id = str(landed.get("body", s.body_id))
            s.upright = bool(landed.get("upright", True))
            s.on_pad = bool(landed.get("on_pad", False))
            s.arrival_vertical = float(touch.get("speed", 0.0))
            s.arrival_horizontal = float(touch.get("side_speed", 0.0))
            s.arrival_speed = math.hypot(s.arrival_vertical, s.arrival_horizontal)
            s.arrival_tilt_deg = float(touch.get("tilt_deg", landed.get("tilt_deg", 0.0)))
            if "parts" in landed and self.parts_start <= 0:
                s.parts_start = s.parts_left = int(landed["parts"])
            s.woke = s.body_id in self.woke
        return s


# ============================================================================
# Formatting (shared by the card and the logbook)
# ============================================================================
def fmt_distance(metres: float) -> str:
    """ "412 m", "14.2 km"."""
    if abs(metres) < 9999.5:
        return f"{metres:,.0f} m"
    return f"{metres / 1000.0:,.1f} km"


def fmt_speed(speed: float) -> str:
    """ "4.2 m/s" for small speeds, "87 m/s" otherwise."""
    return f"{speed:.1f} m/s" if abs(speed) < 9.95 else f"{speed:,.0f} m/s"


def fmt_duration(seconds: float) -> str:
    """ "0:41", "12:05", "1:02:03"."""
    total = int(max(0.0, seconds))
    if total < 3600:
        return f"{total // 60}:{total % 60:02d}"
    return f"{total // 3600}:{(total % 3600) // 60:02d}:{total % 60:02d}"


def fmt_gap(seconds: float) -> str:
    """A difference between two times: "0.4 s", "12 s", "1:05"."""
    s = abs(float(seconds))
    if s < 9.95:
        return f"{s:.1f} s"
    if s < 59.5:
        return f"{s:.0f} s"
    total = int(round(s))
    return f"{total // 60}:{total % 60:02d}"


def fmt_clock(seconds: float | None, countdown: bool = False) -> str:
    """ "00:41", "17:05", "1:02:03". A countdown rounds up, so it reads 05:00 at the start and 00:00 only at the end."""
    if seconds is None or not math.isfinite(seconds):
        return strings.CLOCK_BLANK
    s = max(0.0, float(seconds))
    total = int(math.ceil(s - 1e-6)) if countdown else int(s)
    if total < 3600:
        return f"{total // 60:02d}:{total % 60:02d}"
    return f"{total // 3600}:{(total % 3600) // 60:02d}:{total % 60:02d}"
