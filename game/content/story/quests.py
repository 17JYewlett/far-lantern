"""A story flight as data (`Quest`, `Flight`), and `QuestTracker`, which watches one and says how it is going.

Each story (stories/) lists its quests: one per flight beat. A `Flight` is the
setup (the sim system, where it starts, the time of day, the rocket), the
objectives, what counts as failing, a failure to inject, and a triggers table
that maps moments to radio knots.

`QuestTracker(quest, clock=state.clock).observe(events, world)` takes a frame's
`SimEvent`s and the `World` (read, never changed) and returns `StoryEvent`s:
objective_done, quest_done, quest_failed (a FAIL_REASONS reason), radio, and
quest_off_target (a soft landing away from the site, when the tracker is told
`off_target_ends=True`: flow.tracker does so for a beat with Beat.on_off_target).
Two optional keywords carry what the world cannot say: `map_view` (True while
the map is open; the director reads it off the camera) and `real_dt` (real
seconds since the last call, for the "stalled" moments; without it they count
sim seconds).

Objective kinds (`Objective.kind`, OBJECTIVE_KINDS), each on the world it names:
    "above_air"                  climbed above the air (the atmo_exit event, or the height)
    "soak"                       tuning.SOAK_S sim seconds in all above the air, counted while the step is in
                                 hand (Frost Morning's cold soak: the joint is pulsed up there; no key)
    "reach_orbit"                in orbit (the orbit_reached event, or World.situation())
    "land_near", "land_anywhere" came to rest at `site` within `radius` (or anywhere), touching down no
                                 faster than `max_speed`
    "chute_open", "escape_fired", "liftoff"    the sim event of the same name
    The teaching steps (their rules are in steps.py):
    "lean"                       after liftoff, the nose `angle` degrees off straight up (None: tuning.LEAN_DEG)
    "steering"                   the steering help on `sas` (a game.sim.vessel.SAS_MODES mode), and for
                                 PROGRADE and RETRO the nose come round to it
    "engine_off"                 flying with the engine cut and the high point tuning.HIGH_POINT_CLEAR_M above the air
                                 (on a small world, at its own HIGH: tuning.ENGINE_OFF_HIGH_BY_WORLD, Io's 40)
    "cut"                        flying with the engine cut
    "warp"                       time sped up (World.warp_index > 0), or the top reached without it
    "map"                        the map open (`map_view`)
    "deorbit"                    flying with the low point dipped into the air (the "deorbit" moment's rule)
    "ease"                       under an open canopy, low, the throttle at least tuning.EASE_THROTTLE
    "throttle"                   the throttle at least `throttle` (Warm Ground's climb: "W to 25%")
    "lap"                        once in hand, a full 360 degrees swept round `body` from where the step came
                                 into hand, not counting while landed (Round Before Tea's "once more round";
                                 no key: steps.NO_KEY_KINDS; text.OBJECTIVE_DEFAULTS has its label)
A "chute_open" step in hand also ticks while a canopy is already open (it may have
opened while the step before was still in hand).
An objective may name its own key call-out (`callout`, a text.CALLOUTS key, or
steps.LANDING_CALLOUT); the overlay shows it while that step is in hand, instead
of the one it picks by kind: its key once the key is due (steps.callout_now),
before that a plate with no key (text.CALLOUT_WAITS).

Trigger moments (`Trigger.on`):
    "event:<sim event kind>"     a SimEvent this frame
    "objective:<id>"             an objective was ticked
    "missed:<id>"                an objective's deadline passed
    "too_fast"                   came to rest at a landing objective's place after touching down faster
                                 than it allows (the hardest touchdown since liftoff counts)
    "off_target"                 came to rest away from every landing place
    "landed_early"               came to rest at a landing place before the objectives it waits for (if it
                                 also touched down too hard and the flight fails on "too_fast": that instead)
    "part_lost"                  a kept part is gone after liftoff, or one the rocket started with has come off
    "adrift"                     leaving the world, or in orbit with an empty tank (steps.adrift)
    "passed"                     still in orbit (engine off, the low point clear), a landing step's site left more
                                 than its radius behind, having had it ahead: the next pass is a lap away
                                 (passing.py). Once a pass; watched only when fail_on or a trigger names it
    "start", "after_start"       the first frame watched; `delay` seconds after it
    "after_liftoff"              `delay` seconds after the first liftoff
    "deorbit"                    the predicted low point first dips into the ground or the air
    "stalled:<id>"               an objective has been the step in hand, its key due (steps.key_due), for
                                 `delay` seconds and is not done (real seconds when the director gives them;
                                 seconds spent waiting on the world do not count); once per attempt, or every
                                 `delay` seconds with once=False
    "near:<site>"                within tuning.NEAR_BASE_M of a site (along the ground), below NEAR_BASE_ALT_M
                                 (on a small world, its own pair: tuning.NEAR_BY_WORLD, Io's camp)
    "clock:warning|danger|out"   the story clock is at or past that moment; once per run (Clock.announced), and
                                 never once a later moment has been heard (no warning after the out)
A landing that breaks the rocket is a crash, not "too_fast". A flight fails
for "adrift" or "passed" only when its fail_on names it. A trigger with
`airborne` plays only while the vessel is flying (True) or only while it is
landed or touching the ground (False); skipped, it keeps its moment, so a clock
moment is announced by the trigger that plays (Warm Ground's eruption: "Pull
up" in the air, "Stay put" on the ground). A trigger with `after_moment` plays
only once that moment has come earlier in the flight (AFTER_MOMENTS: a moment
without an argument, or "event:", "objective:" or "missed:" with one); skipped,
it is not used up, and waits for its own moment to come again (Red Dust's
"Then C for the chute" on the first engine cut after the deorbit, never on a
cut in orbit before it). The moment it waits for is watched for even when
nothing else listens ("adrift", "passed" and "deorbit" are looked for only then).
A trigger with `chute` plays only while World.chute_state() is that word
(CHUTE_STATES; "packed": a chute still to arm, as descent.py's C plate reads
it); skipped, it is not used up either (Red Dust's "Then C for the chute" is
not said to a pilot who armed the chute in orbit, whose plate shows no C). Its
radio event carries the word (StoryEvent.chute), and the director checks it
again as each line comes up: a line kept waiting behind another (up to the
radio's cut) is left out if the chute has changed meanwhile.

Where a flight starts (`Start`): "pad", "orbit" (at `altitude`), or "landed":
standing at `site`. A "landed" start with `where="last"` (START_WHERE) starts
where the previous flight of this run came to rest instead (the rocket it left,
or after a resume the place StoryState.rest saved), and at `site` only when no
flight has come to rest yet. A plain "landed" start keeps the rocket the
previous flight left at rest on that world, if there is one (Red Dust's climb).

What the rocket carries (`Flight.loadouts`, `Loadout`): at the start and on
each retry, every loadout whose run variable has its value applies: its fuel
replaces the tank fill (the last one given wins) and its cargo_kg is added to
the pod (Vessel.set_cargo). `Flight.crew` people board too (CREW_MASS_KG each)
and `Flight.steering` is the steering help already on.

Two helps for a hard flight (game/scenes/story_climb.py does them):
`Flight.max_throttle` caps the pilot's throttle (W stops there, Z and Space
give it; the crew's autopilot is not capped), and `Flight.hand_over` is the
flight the crew fly instead, a watched flight from the same start: once
`hand_over_after` attempts have failed, the hint card offers it
(text.HAND_OVER_LABELS) beside "Fly it again". Its radio knots are the
quest's too (Quest.radio_knots).

STORY_PARTS and STORY_EVENTS are what the stories need from game.sim;
PENDING_PARTS and PENDING_EVENTS are the ones it does not have yet (worked
out, so they empty themselves as the sim catches up). Until a part exists the
tracker does not require it, so a stand-in rocket can fly the flight.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game.content.story import passing, steps, text, tuning
from game.content.story.clock import MOMENTS as CLOCK_MOMENTS
from game.sim.events import EVENT_KINDS, SimEvent
from game.sim.orbit import wrap_angle
from game.sim.parts import CATALOG

STORY_PARTS = frozenset({"canister", "parachute", "escape_tower"})
STORY_EVENTS = frozenset({"chute_open", "chute_torn", "escape_fired"})   # expected data keys: body
PENDING_PARTS = frozenset(STORY_PARTS - set(CATALOG))
PENDING_EVENTS = frozenset(STORY_EVENTS - set(EVENT_KINDS))
OBJECTIVE_KINDS = ("above_air", "soak", "reach_orbit", "land_near", "land_anywhere", "chute_open", "escape_fired",
                   "liftoff", "lap") + steps.STATE_KINDS
EVENT_OBJECTIVES = ("chute_open", "escape_fired", "liftoff")       # ticked by the sim event of the same name
LANDING_KINDS = ("land_near", "land_anywhere")
FAIL_REASONS = ("crashed", "part_lost", "off_target", "too_fast", "landed_early", "missed", "adrift", "passed")
START_KINDS = ("pad", "orbit", "landed")
START_WHERE = ("last",)                     # Start.where: "last", where the run's previous flight came to rest
MOMENT_NAMES = ("start", "after_start", "after_liftoff", "deorbit", "too_fast", "off_target", "landed_early",
                "part_lost", "adrift", "passed")  # Trigger.on without an argument; the rest are "<kind>:<argument>"
DELAY_MOMENTS = ("after_start", "after_liftoff")    # with "stalled:<id>", the moments that read Trigger.delay
AFTER_MOMENTS = tuple(m for m in MOMENT_NAMES if m not in DELAY_MOMENTS)   # Trigger.after_moment: one of these,
                                                    # or "event:<kind>", "objective:<id>", "missed:<id>" (the moments
                                                    # the tracker remembers: the ones it announces, as they come)
CHUTE_STATES = ("none", "packed", "armed", "open", "spent")     # Trigger.chute: World.chute_state()'s words


@dataclass(frozen=True)
class Objective:
    quest: str                                # the quest it belongs to (with id, the text.OBJECTIVES key)
    id: str
    kind: str                                 # OBJECTIVE_KINDS
    body: str
    site: str | None = None                   # land_near: a Story.sites name
    radius: float = 0.0                       # land_near: metres along the ground from the site
    max_speed: float = math.inf               # landing kinds: the sim's touchdown speed
    parts: tuple[str, ...] = ()               # part ids that must still be on the vessel
    after: tuple[str, ...] | None = None      # objectives to finish first (None: the previous one, if ordered)
    deadline: float | None = None             # seconds after `deadline_from` (it can be missed after that)
    deadline_from: str = "liftoff"            # a sim event kind; the deadline counts from its first one
    angle: float | None = None                # lean: degrees off straight up (None: tuning.LEAN_DEG)
    sas: str | None = None                    # steering: the steering help mode wanted (Vessel.sas_mode)
    callout: str | None = None                # a text.CALLOUTS key: this step's own key call-out (None: by kind)
    throttle: float | None = None             # throttle: the throttle it asks for, 0..1 (the HUD's THROTTLE)

    @property
    def label(self) -> str:
        """text.OBJECTIVES["<quest>.<id>"], else the kind's own (text.OBJECTIVE_DEFAULTS), its numbers filled in."""
        key = f"{self.quest}.{self.id}"
        defaults = getattr(text, "OBJECTIVE_DEFAULTS", {})
        words = text.OBJECTIVES[key] if key in text.OBJECTIVES or self.kind not in defaults else defaults[self.kind]
        return words.format(radius=self.radius, speed=self.max_speed, angle=steps.lean_deg(self), soak=tuning.SOAK_S)


@dataclass(frozen=True)
class Trigger:
    on: str                                   # a moment (see the module docstring)
    radio: str                                # the radio knot to play
    delay: float = 0.0                        # "after_start", "after_liftoff" and "stalled:<id>" only
    unless: str | None = None                 # skip once this objective is done
    after: str | None = None                  # only once this objective is done
    once: bool = True                         # at most once per flight
    airborne: bool | None = None              # True: only while flying; False: only landed or touching the ground;
                                              # None: either (a skipped trigger keeps its moment for a later frame)
    after_moment: str | None = None           # only once this moment has come earlier in the flight (AFTER_MOMENTS,
                                              # or "event:", "objective:", "missed:" ones); skipped, not used up
    chute: str | None = None                  # only while World.chute_state() is this (CHUTE_STATES: "packed", a
                                              # chute still to arm, as descent's C plate); skipped, not used up


@dataclass(frozen=True)
class FailurePlan:
    """A failure the director injects: World.inject_failure(part, kind, at_time) at liftoff + after_liftoff."""

    part: str
    kind: str
    after_liftoff: float


@dataclass(frozen=True)
class Start:
    """Where a flight begins: on the pad, in a circular orbit, or standing at a site."""

    kind: str                                 # START_KINDS
    body: str
    site: str | None = None                   # "landed": a Story.sites name (with where="last": the fallback)
    altitude: float | None = None             # "orbit": metres above the base radius (None: the body's low orbit)
    where: str | None = None                  # "landed": "last" starts where the run's previous flight came to rest


@dataclass(frozen=True)
class Loadout:
    """What the rocket carries when a run variable has a value (Flight.loadouts): Red Dust's cargo choice.

    At the flight's start and on each retry, a loadout applies when the run's `var` equals `value`: `fuel`
    (0..1, if given) replaces every tank's fill (the last such loadout wins) and `cargo_kg` is added to the
    pod's cargo."""

    var: str                                  # a script variable (@set somewhere in the story's script)
    value: int
    fuel: float | None = None                 # every tank's fill, 0..1 (None: leave the fill alone)
    cargo_kg: float = 0.0                     # extra mass in the pod, kg


@dataclass(frozen=True)
class Flight:
    system: str                               # a game.sim.SYSTEMS name ("sol", "red_dust")
    start: Start
    time: str                                 # runner.BACKDROP_TIMES: the time of day at the start
    design: str                               # a game.sim.mission_designs() id (its name: text.DESIGN_NAMES)
    objectives: tuple[Objective, ...]
    triggers: tuple[Trigger, ...] = ()
    ordered: bool = True                      # objectives wait for the one before them
    fail_on: tuple[str, ...] = ("crashed",)
    keep_parts: tuple[str, ...] = ()          # losing one of these fails the flight
    failure: FailurePlan | None = None
    retry_rewind: float | None = None         # a retry restarts this long before liftoff (None: from the start)
    autopilot: bool = False                   # the player may watch instead of flying (the director's choice)
    fuel: float | None = None                 # every tank's fill at the start, and on a retry (None: the mission's)
    warp_spends_clock: bool = True            # the story clock counts sim seconds, so time warp spends it;
                                              # False: real seconds (a flight that teaches warp)
    loadouts: tuple[Loadout, ...] = ()        # what it carries by the run's variables (fuel, cargo)
    crew: int = 0                             # people aboard from the start, game.sim.missions.CREW_MASS_KG each
    steering: str | None = None               # the steering help already on (a game.sim.vessel.SAS_MODES mode)
    max_throttle: float | None = None         # the most the pilot's keys open the throttle, 0..1 (None: all of it)
    hand_over: "Flight | None" = None         # the flight the crew fly instead (watched), offered on the hint card ...
    hand_over_after: int = 0                  # ... once this many attempts have failed (0: never)

    @property
    def design_name(self) -> str:
        return text.DESIGN_NAMES[self.design]

    def loadouts_for(self, values) -> tuple[Loadout, ...]:
        """The loadouts that apply for these run variables (a mapping; unset is 0), in order."""
        return tuple(lo for lo in self.loadouts if values.get(lo.var, 0) == lo.value)

    def fill_for(self, values) -> float | None:
        """Every tank's fill at the start for these run variables: the last applying loadout's fuel, else
        Flight.fuel (None: the mission's own)."""
        fill = self.fuel
        for lo in self.loadouts_for(values):
            if lo.fuel is not None:
                fill = lo.fuel
        return fill

    def required_parts(self) -> set[str]:
        """Part ids the rocket must carry for this flight."""
        return set(self.keep_parts).union(*(o.parts for o in self.objectives))

    def prerequisites(self, obj: Objective) -> tuple[str, ...]:
        if obj.after is not None:
            return obj.after
        i = self.objectives.index(obj)
        return (self.objectives[i - 1].id,) if self.ordered and i > 0 else ()

    def referenced_parts(self) -> set[str]:
        out = set(self.keep_parts)
        if self.failure is not None:
            out.add(self.failure.part)
        for o in self.objectives:
            out.update(o.parts)
        return out


@dataclass(frozen=True)
class Quest:
    id: str                                   # what @quest start|done names; also the flight beat's quest
    flight: Flight

    @property
    def title(self) -> str:
        return text.QUEST_TITLES[self.id]

    @property
    def teaches(self) -> str:
        return text.QUEST_TEACHES[self.id]

    @property
    def radio_knots(self) -> tuple[str, ...]:
        """Every knot a trigger plays, the crew's flight (Flight.hand_over) included."""
        flights = (self.flight,) + ((self.flight.hand_over,) if self.flight.hand_over is not None else ())
        return tuple(dict.fromkeys(t.radio for f in flights for t in f.triggers))


def _real(parts: tuple[str, ...]) -> tuple[str, ...]:
    """The parts the sim has: a pending part cannot be required yet, so a stand-in rocket can still fly."""
    return tuple(p for p in parts if p not in PENDING_PARTS)


# ============================================================================ the tracker
@dataclass(frozen=True)
class StoryEvent:
    kind: str                       # "objective_done" | "quest_done" | "quest_failed" | "radio" | "quest_off_target"
    time: float
    objective: str | None = None    # objective_done, and quest_failed for "missed"
    reason: str | None = None       # quest_failed: FAIL_REASONS
    knot: str | None = None         # radio
    chute: str | None = None        # radio, from a Trigger.chute: spoken only while the chute is still this


class QuestTracker:
    """Watches one flight. Call observe() once per frame with that frame's events, after spending the clock.

    `off_target_ends`: a soft landing away from the landing step's site ends the flight (quest_off_target)
    instead of being a radio line or a failure (flow.tracker passes Beat.on_off_target is not None)."""

    def __init__(self, quest: Quest, *, sites=None, clock=None, off_target_ends: bool = False):
        self.quest = quest
        self.flight = quest.flight
        self.sites = {} if sites is None else sites
        self.clock = clock                    # the run's Clock (clock.py), or None for no clock moments
        self.off_target_ends = bool(off_target_ends)
        self.done: list[str] = []
        self.finished = False
        self.failed_reason: str | None = None
        self.landed_away = False              # it ended with a soft landing away from the site (quest_off_target)
        self._lap_angle: dict[str, float] = {}    # "lap" objective id -> the world angle at the last frame
        self._swept: dict[str, float] = {}    # ... and radians swept round its world so far (signed)
        self._start: float | None = None
        self._liftoff: float | None = None
        self._seen: dict[str, float] = {}     # sim event kind -> the time of its first one
        self._touchdown = 0.0                 # hardest touchdown since the last liftoff
        self._deorbited = not any("deorbit" in (t.on, t.after_moment) for t in self.flight.triggers)  # none listens
        self._came: set[str] = set()          # the moments this flight has had so far (Trigger.after_moment)
        self._fired: set[int] = set()
        self._had: frozenset[str] = frozenset()   # kept parts the vessel carried when watching began
        self._frame_dt = 0.0                  # seconds since the last observe(): real ones when it is given them
        self._sim_dt = 0.0                    # sim seconds since the last observe() (a "soak" step counts these)
        self._last_time: float | None = None  # world.time at the last observe()
        self._soaked: dict[str, float] = {}   # "soak" objective id -> sim seconds above the air while in hand
        self._due: dict[str, float] = {}      # objective id -> seconds it has been in hand with its key due
        self._nudged: dict[int, float] = {}   # "stalled:" trigger index -> its objective's _due when it last played
        self._stall_ids = frozenset(t.on[8:] for t in self.flight.triggers if t.on.startswith("stalled:"))
        self._adrift_watch = self._watches("adrift")  # (a trigger that waits for one is watching too)
        self._pass_watch = self._watches("passed")
        self._passes: dict[str, passing.SitePass] = {}   # landing objective id -> its site going by ("passed")
        self._where: str | None = None        # this frame: "air", "ground" (landed or touching) or None (gone)
        self._chute_watch = any(t.chute is not None for t in self.flight.triggers)
        self._chute: str | None = None        # this frame: World.chute_state(), read only when a trigger asks
        self._map_view: bool | None = None

    def _watches(self, moment: str) -> bool:
        """Is anything listening for this moment (the "adrift" and "passed" rules run only then): the flight fails
        on it, or a trigger plays on it or waits for it (Trigger.after_moment)?"""
        return moment in self.flight.fail_on or any(moment in (t.on, t.after_moment) for t in self.flight.triggers)

    @property
    def succeeded(self) -> bool:
        return self.finished and self.failed_reason is None and not self.landed_away

    def is_active(self, obj: Objective) -> bool:
        return obj.id not in self.done and all(p in self.done for p in self.flight.prerequisites(obj))

    def observe(self, events: list[SimEvent], world, *, map_view: bool | None = None,
                real_dt: float | None = None) -> list[StoryEvent]:
        """One frame. `map_view`: the map is open (None: not known). `real_dt`: real seconds since the
        last call (None: the sim seconds since then)."""
        out: list[StoryEvent] = []
        self._map_view = map_view
        v = world.vessel
        self._where = None if v.destroyed else "ground" if v.landed or v.in_contact else "air"
        if self._chute_watch:
            chute_state = getattr(world, "chute_state", None)
            self._chute = chute_state() if callable(chute_state) else None
        self._sim_dt = 0.0 if self._last_time is None else max(0.0, world.time - self._last_time)
        self._frame_dt = max(0.0, float(real_dt)) if real_dt is not None else self._sim_dt
        self._last_time = world.time
        if self._start is None:
            self._start = world.time
            aboard = {p.part_id for p in world.vessel.design.parts}
            self._had = frozenset(p for p in _real(self.flight.keep_parts) if p in aboard)
            self._moment("start", world.time, out)
        for e in events:
            if self.finished:
                break
            self._on_event(e, world, out)
        if not self.finished:
            self._on_state(world, out)
        return out

    # ------------------------------------------------------------ events
    def _on_event(self, e: SimEvent, world, out: list[StoryEvent]) -> None:
        d = e.data
        self._seen.setdefault(e.kind, e.time)
        if e.kind == "liftoff":
            if self._liftoff is None:
                self._liftoff = e.time
            self._touchdown = 0.0
        elif e.kind == "touchdown":
            self._touchdown = max(self._touchdown, float(d.get("speed", 0.0)))
        self._moment("event:" + e.kind, e.time, out)
        for obj in [o for o in self.flight.objectives if self.is_active(o)]:
            if self.finished:
                return
            hit = ((e.kind == "atmo_exit" and obj.kind == "above_air" and d.get("body") == obj.body)
                   or (e.kind == "orbit_reached" and obj.kind == "reach_orbit" and d.get("body") == obj.body)
                   or (e.kind == obj.kind and obj.kind in EVENT_OBJECTIVES and d.get("body", obj.body) == obj.body))
            if hit and self._parts_ok(obj, world):
                self._complete(obj, e.time, out)
        if self.finished:
            return
        if e.kind == "landed":
            self._on_landed(e, world, out)
        elif e.kind == "crash":
            self._fail("crashed", e.time, out)

    def _on_landed(self, e: SimEvent, world, out: list[StoryEvent]) -> None:
        landing = [o for o in self.flight.objectives if o.kind in LANDING_KINDS and self._at_place(o, e.data, world)]
        reason = None
        for obj in landing:
            if not self.is_active(obj):
                continue
            if self._touchdown > obj.max_speed:
                reason = reason or "too_fast"
            elif not self._parts_ok(obj, world):
                reason = reason or "part_lost"
            else:
                self._complete(obj, e.time, out)
                return
        if reason is None:
            early = [o for o in landing if o.id not in self.done]
            if early and "too_fast" in self.flight.fail_on and any(self._touchdown > o.max_speed for o in early):
                reason = "too_fast"                # hard, as well as early: the hard landing is what to fix
            elif early:
                reason = "landed_early"            # at a landing place whose turn has not come
            elif landing:
                return                             # back at a place already ticked off: nothing to say
            else:
                reason = "off_target"
        self._moment(reason, e.time, out)
        if reason == "off_target" and self.off_target_ends and self._soft_away(e.data, world):
            self.finished = self.landed_away = True    # down safely, somewhere else: the story goes on from here
            out.append(StoryEvent("quest_off_target", e.time))
            return
        self._fail(reason, e.time, out)

    def _soft_away(self, data: dict, world) -> bool:
        """Came to rest softly (no faster than it allows, every kept part aboard) on the world of a landing
        step in hand that has a site, away from that site: what Beat.on_off_target is for."""
        present = {p.part_id for p in world.vessel.design.parts}
        if any(p not in present for p in _real(self.flight.keep_parts)):
            return False
        return any(o.kind == "land_near" and o.site and self.is_active(o) and data.get("body") == o.body
                   and self._touchdown <= o.max_speed and self._parts_ok(o, world)
                   for o in self.flight.objectives)

    # ------------------------------------------------------------- state
    def _on_state(self, world, out: list[StoryEvent]) -> None:
        v = world.vessel
        t = world.time
        present = {p.part_id for p in v.design.parts}
        gone = [p for p in _real(self.flight.keep_parts) if p not in present]
        # A kept part is lost once the rocket has flown, or as soon as one it started with comes off (a flight
        # that starts in orbit never lifts off: a hard landing can still knock its engine away).
        if gone and not v.destroyed and (self._liftoff is not None or any(p in self._had for p in gone)):
            self._moment("part_lost", t, out)
            if self._fail("part_lost", t, out):
                return
        for obj in [o for o in self.flight.objectives if self.is_active(o)]:
            if self.finished:
                return
            if obj.kind == "lap":
                if self._lapped(obj, world):
                    self._complete(obj, t, out)
                continue
            if v.destroyed or v.body.id != obj.body or not self._parts_ok(obj, world):
                continue
            if obj.kind == "above_air":
                if self._above_air(v):
                    self._complete(obj, t, out)
            elif obj.kind == "soak":
                if self._above_air(v):
                    self._soaked[obj.id] = self._soaked.get(obj.id, 0.0) + self._sim_dt
                if self._soaked.get(obj.id, 0.0) >= tuning.SOAK_S:
                    self._complete(obj, t, out)
            elif obj.kind == "reach_orbit" and world.situation() == "orbiting":
                self._complete(obj, t, out)
            elif obj.kind == "chute_open" and world.chute_open():
                self._complete(obj, t, out)          # it opened while the step before was in hand
            elif obj.kind in steps.STATE_KINDS and steps.done(obj, world, lifted=self._liftoff is not None,
                                                                map_view=self._map_view):
                self._complete(obj, t, out)
        if self.finished:
            return
        if self._adrift_watch and steps.adrift(world):
            self._moment("adrift", t, out)
            if self._fail("adrift", t, out):
                return
        if self._pass_watch and self._passed(world):
            self._moment("passed", t, out)
            if self._fail("passed", t, out):
                return
        self._timed(world, t, out)

    def _timed(self, world, t: float, out: list[StoryEvent]) -> None:
        v = world.vessel
        for i, trig in enumerate(self.flight.triggers):
            on = trig.on
            if on == "after_start" and t - self._start >= trig.delay:
                self._fire(i, trig, t, out)
            elif on == "after_liftoff" and self._liftoff is not None and t - self._liftoff >= trig.delay:
                self._fire(i, trig, t, out)
            elif on.startswith("clock:") and self.clock is not None and self.clock.reached(on[6:]):
                if i not in self._fired and self._fire(i, trig, t, out):
                    self.clock.announce(on[6:])
            elif on.startswith("near:") and not v.destroyed and not v.landed and self._near(on[5:], world):
                self._fire(i, trig, t, out)
        if not self._deorbited and not v.destroyed and not v.landed and self._dips(world):
            self._deorbited = True
            self._moment("deorbit", t, out)
        self._stalls(world, t, out)
        for obj in self.flight.objectives:
            began = self._seen.get(obj.deadline_from)
            if obj.deadline is not None and began is not None and obj.id not in self.done \
                    and t - began > obj.deadline:
                self._moment("missed:" + obj.id, t, out)
                if self._fail("missed", t, out, objective=obj.id):
                    return

    # ----------------------------------------------------------- helpers
    @staticmethod
    def _above_air(v) -> bool:
        top = v.body.atmosphere_height
        return not v.landed and top > 0.0 and v.altitude_asl() >= top

    def soaked(self, objective_id: str) -> float:
        """Sim seconds a "soak" step has had above the air so far (0 until it is in hand)."""
        return self._soaked.get(objective_id, 0.0)

    def lapped(self, objective_id: str) -> float:
        """How much of its full turn a "lap" step has swept so far, 0..1 (0 until it is in hand)."""
        return min(1.0, abs(self._swept.get(objective_id, 0.0)) / math.tau)

    def _lapped(self, obj: Objective, world) -> bool:
        """A "lap" step in hand: add this frame's sweep round its world (steps.sweep); True at a full turn.
        Landed, gone or on another world, nothing counts (and the next sweep starts from there)."""
        v = world.vessel
        if v.destroyed or v.body.id != obj.body or not self._parts_ok(obj, world):
            self._lap_angle.pop(obj.id, None)
            return False
        angle = v.up_angle()
        last = self._lap_angle.get(obj.id)
        self._lap_angle[obj.id] = angle
        self._swept.setdefault(obj.id, 0.0)
        if last is None or v.landed or v.in_contact:
            return False
        self._swept[obj.id] += steps.sweep(v, last, angle)
        return abs(self._swept[obj.id]) >= math.tau

    def _at_place(self, obj: Objective, data: dict, world) -> bool:
        if data.get("body") != obj.body:
            return False
        if obj.kind == "land_anywhere":
            return True
        site = self.sites.get(obj.site)
        if site is None or site.body != obj.body or "angle" not in data:
            return False
        try:
            radius = world.system.get(obj.body).radius
        except KeyError:
            return False                          # a world from another system
        return abs(wrap_angle(float(data["angle"]) - site.angle)) * radius <= obj.radius

    def _near(self, site_name: str, world) -> bool:
        site = self.sites.get(site_name)
        v = world.vessel
        if site is None or v.body.id != site.body:
            return False
        ground = abs(wrap_angle(v.up_angle() - site.angle)) * v.body.radius
        near_m, near_alt_m = getattr(tuning, "NEAR_BY_WORLD", {}).get(site.body,
                                                                      (tuning.NEAR_BASE_M, tuning.NEAR_BASE_ALT_M))
        return ground <= near_m and v.altitude() <= near_alt_m

    def _stalls(self, world, t: float, out: list[StoryEvent]) -> None:
        """"stalled:<id>": a step in hand with its key due for `delay` seconds (again every `delay` with
        once=False) and not done. Seconds waiting on the world (steps.key_due False) do not count."""
        for obj in self.flight.objectives:
            if not self.is_active(obj) or obj.id not in self._stall_ids:
                continue
            if obj.id not in self._due:
                self._due[obj.id] = 0.0               # it came into hand this frame: it counts from now
            elif steps.key_due(obj, world):
                self._due[obj.id] += self._frame_dt
        for i, trig in enumerate(self.flight.triggers):
            if not trig.on.startswith("stalled:"):
                continue
            oid = trig.on[8:]
            due = self._due.get(oid)
            if due is None or oid in self.done:
                continue
            if due - self._nudged.get(i, 0.0) >= trig.delay and self._fire(i, trig, t, out):
                self._nudged[i] = due

    def _dips(self, world) -> bool:
        return steps.low_point_dips(world)

    def _passed(self, world) -> bool:
        """Has the vessel, still in orbit with the engine off, left a landing step in hand's site behind this
        frame (passing.SitePass, one per step)?"""
        v = world.vessel
        hit = False
        for obj in self.flight.objectives:
            if obj.kind != "land_near" or not obj.site or not self.is_active(obj):
                continue
            site = self.sites.get(obj.site)
            if site is None or site.body != obj.body or v.body.id != obj.body:
                continue
            watch = self._passes.setdefault(obj.id, passing.SitePass())
            hit = watch.update(v, site.angle, obj.radius, lambda: self._dips(world)) or hit
        return hit

    def _parts_ok(self, obj: Objective, world) -> bool:
        if not obj.parts:
            return True
        present = {p.part_id for p in world.vessel.design.parts}
        return all(p in present for p in _real(obj.parts))

    def _complete(self, obj: Objective, t: float, out: list[StoryEvent]) -> None:
        self.done.append(obj.id)
        out.append(StoryEvent("objective_done", t, objective=obj.id))
        self._moment("objective:" + obj.id, t, out)
        if all(o.id in self.done for o in self.flight.objectives):
            self.finished = True
            out.append(StoryEvent("quest_done", t))

    def fail(self, reason: str, t: float) -> list[StoryEvent]:
        """End the flight now for `reason` (a FAIL_REASONS reason), from outside the tracker: what a helper that
        sees the end sooner says (game/scenes/story_climb.py: a dry tank short of orbit, "off_target"). The
        quest_failed event, as observe() would give it, with no moment and so no radio line; nothing when the
        flight does not fail for that reason or is already over."""
        out: list[StoryEvent] = []
        self._fail(reason, t, out)
        return out

    def _fail(self, reason: str, t: float, out: list[StoryEvent], objective: str | None = None) -> bool:
        if reason not in self.flight.fail_on or self.finished:
            return False
        self.finished = True
        self.failed_reason = reason
        out.append(StoryEvent("quest_failed", t, objective=objective, reason=reason))
        return True

    def _heard_by_now(self, moment: str) -> bool:
        """Has the radio played this clock moment this run, or one after it? A warning is never said once the
        clock's out has been (a clock that ran down past both in one frame: the out's line, not the warning)."""
        later = CLOCK_MOMENTS[CLOCK_MOMENTS.index(moment):] if moment in CLOCK_MOMENTS else (moment,)
        return any(m in self.clock.announced for m in later)

    def _moment(self, name: str, t: float, out: list[StoryEvent]) -> None:
        for i, trig in enumerate(self.flight.triggers):
            if trig.on == name:
                self._fire(i, trig, t, out)
        self._came.add(name)                  # after its own triggers: after_moment means an earlier one

    def _fire(self, i: int, trig: Trigger, t: float, out: list[StoryEvent]) -> bool:
        if (trig.once and i in self._fired) or (trig.unless is not None and trig.unless in self.done) \
                or (trig.after is not None and trig.after not in self.done):
            return False
        if trig.airborne is not None and self._where != ("air" if trig.airborne else "ground"):
            return False                      # not for where the vessel is: unfired, so the moment waits for it
        if trig.after_moment is not None and trig.after_moment not in self._came:
            return False                      # too soon (Red Dust's chute line on a cut before the deorbit): unfired
        if trig.chute is not None and self._chute != trig.chute:
            return False                      # not with the chute as it is (that line, the chute armed): unfired
        if trig.on.startswith("clock:") and self.clock is not None and self._heard_by_now(trig.on[6:]):
            self._fired.add(i)
            return False                      # already heard this run (in an earlier flight), or overtaken
        self._fired.add(i)
        out.append(StoryEvent("radio", t, knot=trig.radio, chute=trig.chute))
        return True
