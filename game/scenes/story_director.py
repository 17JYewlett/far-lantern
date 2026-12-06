"""The story director: runs one story flight inside the flight scene (docs/STORY.md, "Story director").

    app.switch("flight", director=StoryDirector(run))     # run: story_flow.StoryFlow

FlightScene (game/scenes/flight.py) calls these hooks; `director` is None in free flight:

    build_world()                 the story's system and time of day, the ready-made rocket at its start
                                  (the pad, low orbit, standing at a site, or where the last flight came
                                  to rest: Start(where="last"))
    attach(scene)                 the story clock and the candle, no report card; a crewed launch counts down
    handle_event(event) -> bool   R / Space / Enter and G on the hint card ("story_hint" actions); R retries;
                                  pilot keys while the crew fly; B (no workshop in a story)
    update(dt, sim_dt, events) -> bool    True when the story moved on and the scene was left
    fill_hud(state)               the launch clock (T- / T+) once the story clock has stopped
    draw_world(renderer), draw(ui)        the storm; the radio strip, objectives, call-outs, hint card
    allows_toast(topic) -> bool   which of the flight scene's toasts a story lets through (STORY_TOASTS)
    wants_opening_hint() -> bool  whether the scene's SPACE call-out is the next step
    on_escape() -> bool, exit()

The rules are the story engine's: `flow.tracker(state)` watches each attempt,
`flow.advance(state, outcome)` moves the story on. The director wires them to
the scene: it spends the clock with sim seconds (warp spends it; a flight with
Flight.warp_spends_clock False spends real seconds, so a lesson in warp does
not burn the clock; in the tutorial's climb, WARP_TO_HIGH_POINT, faster time
stops itself just before the high point, where the burn is made), tells the
tracker each frame whether the map is open and how many real seconds passed
(a "map" step, the "stalled" moments), plants the
seal leak at liftoff (Flight.failure), plays radio knots without pausing,
ticks objectives, shows a kind hint card on a failure and restarts the attempt
(a missed abort goes back to ten seconds before liftoff by itself, and a landing
site passed in orbit back to the run-in, once there has been time to read the
card: AUTO_RETRY_READ_S); the card is read at 1x warp, and the
clock holds while it is up: the pilot's hands are off), and keeps the landed lander for the climb home (refit: engine
off, the flight's fuel, the steering help on hold). When the clock runs out mid-flight, a rocket on the ground
stays put through the hold: the engine cut, the nose held up (story_hold.py, DECISIONS entry 86). Coming to
rest, a steering help that follows the path (retrograde) becomes hold, so a hop never flips the rocket. Story
flights fly in a sandbox session (StoryFlow.session): free flight's logbook, rocket, name, worlds and bests never
see them.

The story's own turns (all opt-in, in the story module):

    Beat.on_fail          the moment a flight fails, the director hands the reason to the flow
                          (StoryFlow.fail); when a route takes it (the n-th such failure), there is no hint
                          card and no retry: the radio stops and the flight is left at once, the same
                          "leaving" path the clock running out takes, held only ROUTED_HOLD_S, so a loss
                          is never seen lingering (the abort's own auto-retry defers to it too). A crash
                          route is taken before the impact, once nothing can stop it (impact_certain,
                          ROUTED_IMPACT_LOOKAHEAD_S ahead); a crash it could not foresee leaves the scene in
                          the impact frame itself, so the wreck is never drawn
    Beat.on_off_target    a soft landing away from the site ends the flight (quest_off_target): the
                          engine off, the rocket kept where it stands for the next flight
    Start(where="last")   the next landed flight starts where this one came to rest (StoryFlow.kept_world;
                          after a resume, StoryState.rest); every flight that ends notes where it stopped
    Flight.loadouts       on each attempt, by the run's variables: the tank fill and extra cargo
    Flight.crew, .steering    people aboard (CREW_MASS_KG each) and the steering help already on; the
                          tables CREW_BOARDING and START_STEERING below win for the quests they name
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Callable

import pygame

from game import config
from game.content import strings
from game.content.story import flow as story_flow
from game.content.story import text
from game.content.story import tuning as story_tuning
from game.content.story.clock import format_seconds
from game.content.story.runner import End, MenuBeat, Runner
from game.content.story.script import Line
from game.input import actions as input_actions
from game.input import bindings as input_bindings
from game.input import pad as input_pad
from game.input.defaults import KEYBOARD as _DEFAULT_KEYS
from game.scenes import key_text
from game.scenes import story_climb
from game.scenes import story_hold
from game.sim import missions
from game.sim import orbit as sim_orbit
from game.sim.autopilot import GravityTurnAutopilot
from game.sim.events import SimEvent

if TYPE_CHECKING:
    from game.scenes.flight import FlightScene
    from game.scenes.story_flow import StoryFlow
    from game.sim import World

# --------------------------------------------------------------------------
# Tuning (seconds unless named otherwise). First guesses, set by script: see
# tools/story_smoke.py for the run times they give.
# --------------------------------------------------------------------------
RADIO_HOLD_S = 1.4            # a radio line stays up at least this long ...
RADIO_CHARS_PER_S = 16.0      # ... plus its text, read at this pace
RADIO_CUT_S = 0.8             # a newer message cuts the line on screen to at most this much more
RADIO_MAX_LINES = 32          # a radio knot longer than this is a script bug: stop reading it
FAIL_CARD_AFTER_S = 1.0       # after a failure the hint card waits this long (the puff of smoke first)
AUTO_RETRY_READ_S: dict[str, float] = {   # failures that restart by themselves (and on R), unless a route takes
    "missed": 7.0,            # them: no key needed, so a pad's player is never stuck on a card. The card is up this
    "passed": 7.0,            # long (after FAIL_CARD_AFTER_S), its bar running down, then the flight restarts by
}                             # itself: the reason's longest hint at the radio's pace (line_seconds), on any device.
# Frost Morning's last-chance abort card reads in 6.9 s ("D-pad up"), Red Dust's base gone by in 7.0 s ("Triangle")
# (tests/test_story_auto_retry.py checks every hint). They were up 2.5 s, before anyone could read them.
AUTO_RETRY_REASONS = tuple(AUTO_RETRY_READ_S)
DONE_HOLD_S = 2.5             # a flight done: the tick and the last radio line have this long
OUT_HOLD_S = 3.5              # the clock ran out mid-flight: its radio line has this long
COUNTDOWN_S = 5.0             # a crewed launch counts down from this (a retry from Flight.retry_rewind)
ROUTED_HOLD_S = 0.3           # a failure a route takes (Beat.on_fail): the flight is left this soon. Under the half
                              # second between a missed abort (3 s after the leak) and the break-up (3.5 s), so the
                              # loss is told in the next scene, never seen
ROUTED_IMPACT_LOOKAHEAD_S = 0.6   # a crash a route takes ("crashed"): it is taken this many sim seconds before the
                              # impact, once nothing can stop it (impact_certain), so the flight is left (ROUTED_HOLD_S)
                              # before the rocket hits; a crash it could not see coming is left in the impact frame
CREW_BOARDING: dict[str, int] = {"up": 3}  # people who board before a flight (quest id), CREW_MASS_KG each
EXTRA_CARGO_KG: dict[str, tuple[str, float]] = {
    "up": ("took_rock", story_tuning.ROCK_MASS_KG),   # extra cargo (state var, kg) carried when var > 0
}
START_STEERING: dict[str, str] = {"down": "retrograde", "up": "hold"}   # steering help already set (quest id).
# The climb is "hold" (straight up, A and D lean it), never the descent's retrograde: retrograde of a climb
# is straight down, so the lander would flip over as it lifted off.
WARP_TO_HIGH_POINT = frozenset({"first_up", "io_up"})   # quests (id) whose faster time stops before the high point:
HIGH_POINT_SLOW_S = story_tuning.TOP_KEY_S     # ... this many sim seconds before it, so a first pilot burns there at
                              # 1x (Round Before Tea's step "Faster time to the top"), and as soon as the engine is lit
                              # (a burn is never flown faster). The slowing is the cue, and the Z call-out shows its key
                              # then: a scripted novice closed the orbit every time burning up to 1.5 s early, but half
                              # the time 1 s late
CHUTE_STEERING = frozenset({"first_home"})     # quests (id) whose path-following steering help becomes HOLD when the
                              # canopy opens: HOLD lets the canopy hang the rocket nose up, while RETRO turns it nose down
                              # the moment a touch of throttle makes it climb (a scripted pilot flipped and hit at 16 m/s)
BASE_SITES: dict[str, tuple[str, ...]] = {    # a story's sites (Story.sites names) where the flight scene draws the
    "io_eruption": ("camp",),                  # base sprite (domes, airlock, landing plate): Io's survey camp. The
}                                              # home world's base (Red Dust's Mars) is drawn by draw_pad already
GROUND_STEERING = "hold"      # coming to rest, a steering help that follows the path ...
PATH_STEERING = ("prograde", "retrograde")   # ... becomes this, so a hop does not flip the rocket over
# The countdown's label until text.py has one (story engine owner: please add text.COUNTDOWN_LABEL).
COUNTDOWN_LABEL = getattr(text, "COUNTDOWN_LABEL", "T-")
# The flight scene's toasts a story lets through (flight_effects.say topics): only the answers to the
# player's own keys and a warning that helps them fly. Free flight's narration ("Liftoff.", "Back on the
# pad", crash lines, "the autopilot has done its bit") stays quiet: the radio, the objectives and the hint
# card tell the story, and nothing is said while the hint card is up or the flight is over.
STORY_TOASTS = frozenset({"steering", "stage_none", "chute_armed", "chute_torn", "chute_none", "escape_none",
                          "warp", "fuel", "escaping"})

# Keys: the hint card's actions ("story_retry", "story_skip") and the flight's own are in game/input. These are
# their default keys and the hint card's key caps (tests and tools/story_smoke.py read them).
RETRY_KEYS = _DEFAULT_KEYS["story_retry"]
SKIP_KEYS = _DEFAULT_KEYS["story_skip"]
SKIP_KEY_CAP = "G"
RETRY_KEY_CAP = "R"


@dataclass
class RadioLine:
    """One spoken line in the radio strip."""

    speaker: str                  # the script's cast key ("TALLOW")
    name: str                     # its name plate ("Tallow"; "" for the narrator)
    mood: str | None
    text: str
    seconds: float                # how long it stays up
    still: Callable[[], bool] | None = field(default=None, repr=False, compare=False)
                                  # None, or: spoken only if this is still true as it comes up (a line kept
                                  # waiting behind another, up to RADIO_CUT_S, may be out of date by then:
                                  # Red Dust's "Then C for the chute", the chute armed meanwhile; Trigger.chute)


class Radio:
    """The one-line strip: lines play in turn without pausing anything. The newest message wins: it
    replaces whatever was waiting and cuts the line on screen short. A line whose `still` is false by the
    time it would come up is left out, unheard, and a line it cut short gets its time back."""

    def __init__(self) -> None:
        self.queue: list[RadioLine] = []
        self.line: RadioLine | None = None
        self.left = 0.0
        self.age = 0.0                # seconds the current line has been up
        self.heard: list[RadioLine] = []
        self.cut_back = 0.0           # seconds a newer message cut from the line on screen: given back to it if
                                      # that message is left out as it would come up (its `still` false)

    def play(self, lines: list[RadioLine], now: bool = False) -> None:
        """Play these lines next. `now`: replace the line on screen at once (it is out of date), rather than
        cutting it short to RADIO_CUT_S."""
        if not lines:
            return
        self.queue = list(lines)
        if self.line is None or now:
            self._next()
        else:
            cut = min(self.left, RADIO_CUT_S)
            self.cut_back += self.left - cut
            self.left = cut

    def update(self, dt: float) -> None:
        if self.line is None:
            return
        self.left -= dt
        self.age += dt
        if self.left <= 0.0:
            self._next()

    def clear(self) -> None:
        self.queue.clear()
        self.line = None
        self.cut_back = 0.0

    def _next(self) -> None:
        while self.queue and self.queue[0].still is not None and not self.queue[0].still():
            self.queue.pop(0)         # out of date while it waited (the chute armed meanwhile): left out ...
        if not self.queue and self.line is not None and self.cut_back > 0.0:
            self.left, self.cut_back = self.left + self.cut_back, 0.0     # ... and the line it cut short
            return                                                    # stays its time
        self.cut_back = 0.0
        self.line = self.queue.pop(0) if self.queue else None
        self.left = self.line.seconds if self.line is not None else 0.0
        self.age = 0.0
        if self.line is not None:
            self.heard.append(self.line)


def line_seconds(line_text: str) -> float:
    return RADIO_HOLD_S + len(line_text) / RADIO_CHARS_PER_S


def auto_retry_after(reason: str | None) -> float | None:
    """Seconds after a failure when its flight restarts by itself (the puff of smoke, then the hint card for its
    reading time: AUTO_RETRY_READ_S), or None when the card waits for a key."""
    read = AUTO_RETRY_READ_S.get(reason) if reason is not None else None
    return None if read is None else FAIL_CARD_AFTER_S + read


def auto_retry_left(reason: str | None, timer: float) -> float | None:
    """The hint card's countdown bar, `timer` seconds after the failure: the share of its reading time still to
    run (1.0 as the card shows, 0.0 as the flight restarts by itself), or None when the card waits for a key."""
    after = auto_retry_after(reason)
    if after is None:
        return None
    return min(1.0, max(0.0, (after - timer) / (after - FAIL_CARD_AFTER_S)))


def impact_certain(world: "World", lookahead_s: float) -> bool:
    """Will the rocket hit the ground within `lookahead_s` sim seconds (at its speed now), faster than
    config.CRASH_SPEED (an impact that destroys it at once) even at full power from now on? Falling straight
    down only counts; an open or armed parachute (its drag) never does, so it is never called too soon."""
    v = world.vessel
    if v.landed or v.destroyed or v.in_contact:
        return False
    fall, height = -v.vertical_speed(), v.altitude()
    if fall <= 0.0 or height <= 0.0 or height / fall >= lookahead_s:
        return False
    if world.chute_state() in ("open", "armed"):
        return False
    r2 = v.x * v.x + v.y * v.y
    gravity = v.body.mu / r2 if r2 > 0.0 else 0.0
    power = v.max_thrust / v.mass if v.mass > 0.0 and v.stage_fuel > 0.0 else 0.0
    return fall * fall - 2.0 * (power - gravity) * height > config.CRASH_SPEED ** 2


class StoryDirector:
    """One story flight beat, from the scene opening until the story moves on."""

    def __init__(self, run: "StoryFlow") -> None:
        self.run = run
        self.state = run.state
        self.story = run.story
        self.beat = story_flow.current(self.state)
        if self.beat.kind != "flight":
            raise ValueError(f"the '{self.beat.id}' beat is a {self.beat.kind}, not a flight")
        self.quest = self.story.quests[self.beat.quest]
        self.flight = self.quest.flight
        self.session = run.session                 # the sandbox the flight scene flies in
        # A crewed launch: the crew fly (the autopilot) after a countdown. Watched: no pilot keys at all.
        self.watched = bool(self.flight.autopilot)
        self.crewed = self.watched or self.flight.failure is not None
        self.scene: "FlightScene | None" = None
        self.radio = Radio()
        self.tracker = None
        self.phase = "flying"         # countdown | flying | failed | leaving
        self.timer = 0.0              # seconds in the current phase (real time)
        self.hold = 0.0               # leaving: seconds before the next beat
        self.countdown = 0.0
        self.attempts = 0
        self.liftoff_time: float | None = None
        self.leak_time: float | None = None
        self.planted = False
        self.fail_reason: str | None = None
        self.fail_hint = ""
        self.outcome: str | None = None           # how this flight ended: done, failed, skipped, interrupted
        self.next_beat = None
        self.storm = None             # story_overlay.Storm on Red Dust
        self.eruption = None          # eruption_flight.EruptionFlight on Warm Ground: Marmalade, next door to the camp
        self._overlay = None
        self._cut_radio = False       # a step with its own call-out just ticked: its next line replaces the strip
        self._cut_now = False         # a route took a crash in its impact frame: the next scene is drawn this frame
        self.climb = story_climb.Climb(self)      # a taught climb's helps and the hand-over (story_climb.py)

    # ------------------------------------------------------------------ set-up
    def build_world(self) -> "World":
        """The World this flight starts in (FlightScene.enter calls it)."""
        f = self.flight
        world = self._kept_world()
        if world is None:
            world = missions.mission_world(f.design, self.run.seed, time_of_day=f.time)
            self.place(world)
        else:
            self.refit(world)
        self.run.kept_world = None
        world.vessel.design.name = f.design_name
        return world

    def _kept_world(self) -> "World | None":
        """The rocket the previous flight left, for a landed start: standing on this flight's world (a
        rocket still flying, gone, on another world, or on the story's volcano is not kept), else None."""
        start = self.flight.start
        kept = self.run.kept_world
        if start.kind != "landed" or kept is None:
            return None
        v = kept.vessel
        if v.destroyed or not v.landed or v.body.id != start.body:
            return None
        if self._on_volcano(v.body.id, v.up_angle(), kept):
            return None                               # rested on Marmalade's cone: the climb starts at the camp
        return kept

    def _on_volcano(self, body_id: str, angle: float, world: "World") -> bool:
        """Is this place (body, world angle) on the story's volcano (eruption.on_her: Warm Ground's
        Marmalade, her cone and a little more)? A landed start is never made there."""
        from game.scenes import eruption              # (only Warm Ground has one: VOLCANO_SITES)
        if eruption.site_of(self.story.id, self.story.sites) is None:
            return False
        try:
            radius = world.system.get(body_id).radius
        except KeyError:
            return False
        return eruption.on_her(self.story.id, self.story.sites, body_id, angle, radius)

    def landing_place(self, world: "World") -> tuple[str, float]:
        """(body, world angle) a landed start stands at: with where="last", where the run's last flight came
        to rest (StoryState.rest, on this flight's world, and not on the story's volcano); else, or before
        any has, its site."""
        start = self.flight.start
        rest = self.state.rest
        if (start.where == "last" and rest is not None and rest[0] == start.body
                and not self._on_volcano(rest[0], rest[1], world)):
            return rest
        site = self.story.sites.get(start.site) if start.site else None
        if site is not None:
            return site.body, site.angle
        return start.body, world.vessel.up_angle()          # no site (the lint asks for one): straight below

    def place(self, world: "World") -> None:
        """Put the rocket at this flight's start: the pad, the mission's orbit, or standing at its place."""
        f = self.flight
        start = f.start
        missions.start_mission(world, f.design)              # pad or orbit, with the mission's fuel
        if start.kind == "pad" and missions.MISSION_STARTS[f.design].start != "pad":
            world.place_on_pad()                             # a rocket whose mission starts in orbit, from the pad
        elif start.kind == "orbit" and start.altitude is not None:
            world.place_in_orbit(start.body, start.altitude, angle=world.vessel.up_angle())
        elif start.kind == "landed":
            world.place_landed(*self.landing_place(world))
        fill = f.fill_for(self.state.values())
        if fill is not None:
            world.vessel.set_fuel_fraction(fill)

    def refit(self, world: "World") -> None:
        """The rocket where the last flight left it, readied like a fresh start: the engine off and the
        tanks at the flight's fill (the base tops them up), so the climb is the same climb however the
        landing went, and the same as the one R gives."""
        v = world.vessel
        v.input_throttle = 0.0
        world.set_warp(0)
        v.set_fuel_fraction(self.start_fuel)

    @property
    def start_fuel(self) -> float:
        """Every tank's fill at this flight's start: a loadout's (Flight.loadouts), the flight's own
        (Flight.fuel), else the mission's."""
        f = self.flight
        fill = f.fill_for(self.state.values())
        return fill if fill is not None else missions.MISSION_STARTS[f.design].fuel

    def attach(self, scene: "FlightScene") -> None:
        """The scene exists (FlightScene.enter calls this before the flight's record begins)."""
        from game.scenes import story_overlay         # drawing (and the storm) only when a scene needs it
        self.scene = scene
        scene.report.enabled = False                  # the story's hint card, not the free-flight report card
        scene.report.use_clock(self.state.clock, self.story.clock_label)
        if self.crewed:
            scene.hints_on = False                    # nothing to press until the tower call-out says so
        self._overlay = story_overlay.Overlay(self)
        self.storm = story_overlay.Storm.for_story(self.story, scene.system)
        from game.scenes import eruption_flight       # Marmalade (Warm Ground): her cone, her clock, her eruption
        self.eruption = eruption_flight.attach(self, scene)
        self._begin_attempt(first=True)

    def _begin_attempt(self, first: bool) -> None:
        f = self.flight
        world = self.scene.world
        self.tracker = story_flow.tracker(self.state)          # a new tracker for every attempt
        self.attempts += 1
        self.phase = "countdown" if self.crewed else "flying"
        self.countdown = COUNTDOWN_S if first or f.retry_rewind is None else float(f.retry_rewind)
        self.timer = 0.0
        self.liftoff_time = self.leak_time = None
        self.planted = False
        self.fail_reason = None
        self.fail_hint = ""
        crew = CREW_BOARDING.get(self.quest.id, f.crew)
        cargo_kg = crew * missions.CREW_MASS_KG
        extra = EXTRA_CARGO_KG.get(self.quest.id)
        if extra is not None and self.state.get(extra[0]) > 0:
            cargo_kg += extra[1]
        cargo_kg += sum(lo.cargo_kg for lo in f.loadouts_for(self.state.values()))
        if cargo_kg > 0.0 or world.vessel.cargo_mass > 0.0:     # (a kept rocket may carry the last flight's)
            world.vessel.set_cargo(cargo_kg)
        steering = START_STEERING.get(self.quest.id, f.steering)
        if steering is not None:
            world.vessel.sas_mode = steering
        self.climb.begin()                            # handed over: the crew's flight, watched (story_climb.py)

    # ------------------------------------------------------------------ frames
    def update(self, dt: float, sim_dt: float, events: list[SimEvent]) -> bool:
        """One frame, after the world stepped. True when the story has left this scene."""
        scene = self.scene
        if scene is None:
            return False
        if self.eruption is not None:
            self.eruption.update(dt)                  # Marmalade follows the clock, and erupts on while the flight holds
        if self.phase == "leaving":
            return self._leaving(dt)
        world = scene.world
        # sim seconds: warp spends the clock faster, unless this flight teaches warp (real seconds then). The hint
        # card holds it, as talk does (DECISIONS entry 48): the pilot's hands are off, so only the run's time counts
        if self.phase == "failed":
            self.state.pass_time(dt)
        else:
            self.state.spend(sim_dt if self.flight.warp_spends_clock else dt)
        if self.phase == "countdown":
            self.countdown -= sim_dt
            if self.countdown <= 0.0:
                self._light(world)
        for e in events:
            if e.kind == "liftoff" and self.liftoff_time is None:
                self.liftoff_time = e.time
                plan = self.flight.failure
                if plan is not None and not self.planted:
                    self.planted = world.inject_failure(plan.part, plan.kind, e.time + plan.after_liftoff)
            elif e.kind == "failure" and self.leak_time is None:
                self.leak_time = e.time
            elif e.kind == "landed" and world.vessel.sas_mode in PATH_STEERING:
                world.vessel.sas_mode = GROUND_STEERING        # resting: a hop must not flip it nose-down
            elif (e.kind == "chute_open" and self.quest.id in CHUTE_STEERING
                  and world.vessel.sas_mode in PATH_STEERING):
                world.vessel.sas_mode = GROUND_STEERING        # hanging: the canopy keeps it nose up
        self._cut_radio = False
        if self._crash_route_due(world, dt):
            self.run.fail("crashed")                  # counted: the route takes it, before the rocket hits
            self._routed("crashed")
            return False
        for se in self.tracker.observe(events, world, map_view=self.map_view, real_dt=dt):
            self._on_story_event(se)
        self.climb.after_step(world, sim_dt)          # PROGRADE after the X; the engine off in orbit (story_climb.py)
        if self._cut_now:
            self.run.go()                             # it has hit: the next scene is drawn this frame, not the wreck
            return True
        if self.quest.id in WARP_TO_HIGH_POINT:
            self._slow_at_high_point(world, dt)
        self.radio.update(dt)
        if self.crewed and scene.autopilot is not None and scene.autopilot.done:
            scene.autopilot = None                    # the crew's autopilot: no "over to you" toast
        if self.storm is not None:
            self.storm.update(dt, sim_dt, self.state.clock, world.time)
        if self.phase != "leaving" and story_flow.interrupted(self.state):
            hold = story_tuning.OUT_HOLD_BY_STORY_S.get(self.story.id, OUT_HOLD_S)
            if self.eruption is not None:             # Warm Ground's descent: a low lander pulls up through the hold
                hold = self.eruption.clock_out(hold, OUT_HOLD_S)
            story_hold.clock_out(scene)               # a rocket on the ground stays put through it (story_hold.py)
            self._leave("interrupted", hold)
        elif self.phase == "failed":
            self.timer += dt
            after = auto_retry_after(self.fail_reason)
            if after is not None and self.timer >= after:
                self.retry()
        return False

    def _leaving(self, dt: float) -> bool:
        self.timer += dt
        if self.outcome == "interrupted":
            story_hold.keep(self.scene)               # the clock's hold: on the ground (or come down since), it stays
        self.radio.update(dt)
        self.state.pass_time(dt)                      # the run's time; the clock holds once the flight is over
        if self.timer < self.hold:
            return False
        self.run.go()
        return True

    def _slow_at_high_point(self, world: "World", dt: float) -> None:
        """Faster time stops itself HIGH_POINT_SLOW_S before the high point while climbing (after the tracker
        has seen it, so a warp step still ticks), however fast it runs: the next frame's sim seconds count.
        It stops too whenever the engine is lit, so no burn is flown faster than 1x."""
        v = world.vessel
        if world.warp_index == 0 or v.landed or v.destroyed:
            return
        if v.input_throttle > 0.0 or v.thrust_now > 0.0:
            world.set_warp(0)
            return
        if v.vertical_speed() <= 0.0:
            return
        to_top = sim_orbit.time_to_apoapsis(world.orbit())
        if to_top is not None and to_top <= HIGH_POINT_SLOW_S + world.warp * max(dt, 0.0):
            world.set_warp(0)

    def _light(self, world: "World") -> None:
        """The countdown reached zero: the crew fly the rocket up."""
        self.phase = "flying"
        self.scene.autopilot = GravityTurnAutopilot(world, world.vessel.body.low_orbit_altitude)

    def _on_story_event(self, se) -> None:
        scene = self.scene
        if se.kind == "radio":
            lines = self.radio_lines(se.knot)
            chute = getattr(se, "chute", None)        # a Trigger.chute line: still so as each line comes up
            if chute is not None:
                lines = [replace(line, still=lambda: self._chute_is(chute)) for line in lines]
            self.radio.play(lines, now=self._cut_radio)
            self._cut_radio = False
        elif se.kind == "objective_done":
            scene.audio.play("toast", 0.5)
            done = next((o for o in self.flight.objectives if o.id == se.objective), None)
            # a step with its own call-out: its line is stale once its box ticks, so the next one shows at once
            self._cut_radio = done is not None and done.callout is not None
        elif se.kind == "quest_done":
            self.run.kept_world = scene.world          # the climb home starts where this landed
            self._leave("done", DONE_HOLD_S)
        elif se.kind == "quest_off_target" and self.phase != "leaving":
            scene.throttle = 0.0                       # down somewhere else: it stays where it stands
            scene.world.vessel.input_throttle = 0.0
            scene.world.set_warp(0)
            self.run.kept_world = scene.world          # the next flight (a hop, the climb) starts here
            self._leave("off_target", DONE_HOLD_S)
        elif se.kind == "quest_failed" and self.phase != "leaving":
            if self.run.fail(se.reason) is not None:  # counted; a route (Beat.on_fail) takes this one
                self._routed(se.reason, hit=scene.world.vessel.destroyed)
                return
            self.phase = "failed"
            self.timer = 0.0
            input_pad.latch(getattr(self.run, "app", None))     # a button held as the hint card opens: not pressed
            scene.hud.clear_toasts()                  # the hint card speaks now, and only it
            scene.world.set_warp(0)                   # the card is read at 1x (and the clock holds meanwhile)
            self.fail_reason = se.reason
            hints = text.QUEST_FAIL_HINTS.get(self.quest.id, {})
            step = self.step_in_hand()
            hint = (hints.get(f"{se.reason}:{step.id}") if step is not None else None) or hints.get(se.reason) \
                or text.FAIL_HINTS.get(se.reason, text.FAIL_HINTS["crashed"])
            if se.reason == "missed" and self.state.get("abort_misses") >= story_tuning.HINT_AFTER_MISSES:
                hint = text.FAIL_HINT_AGAIN
            self.fail_hint = hint

    def _chute_is(self, word: str) -> bool:
        """Is the flight's chute `word` now (World.chute_state(): "packed", "armed", ...)?"""
        chute_state = getattr(self.scene.world, "chute_state", None) if self.scene is not None else None
        return callable(chute_state) and chute_state() == word

    def _routed(self, reason: str, hit: bool = False) -> None:
        """A failure a route takes (Beat.on_fail): no hint card, no retry, no line left on the radio, and the
        flight left at once by the leaving path (the pilot's hands stay off: flight_controls._story_locked).
        `hit`: the rocket is already wrecked (a crash nobody saw coming): the scene is left this frame."""
        scene = self.scene
        input_pad.latch(getattr(self.run, "app", None))
        scene.hud.clear_toasts()
        scene.world.set_warp(0)
        self.radio.clear()
        self.fail_reason = reason
        self._leave("failed", 0.0 if hit else ROUTED_HOLD_S, reason=reason)
        self._cut_now = hit

    def _crash_route_due(self, world: "World", dt: float) -> bool:
        """Is a crash this flight's route takes (a ("crashed", n, beat) in Beat.on_fail, for the next crash)
        now certain (impact_certain)? Then it is taken before the impact, never seen. The clock decides first."""
        beat = self.beat
        if self.phase != "flying" or not any(r == "crashed" for r, _, _ in beat.on_fail):
            return False
        if self.state.clock.out and beat.on_out is not None:
            return False
        if beat.route("crashed", self.state.failures_of(beat.id, "crashed") + 1) is None:
            return False
        return impact_certain(world, ROUTED_IMPACT_LOOKAHEAD_S + world.warp * max(dt, 0.0))

    def radio_lines(self, knot: str) -> list[RadioLine]:
        """Play a radio knot to its end on the run's state (its @set and @add apply now) and return its lines,
        their key words said for the device in use now ("Cross lights the engine": key_text.py)."""
        names = text.CAST_NAMES.get(self.story.id, {})
        runner = Runner(self.run.script, self.state, knot)
        app = getattr(self.run, "app", None)
        out: list[RadioLine] = []
        for _ in range(RADIO_MAX_LINES):
            beat = runner.step()
            if isinstance(beat, Line):
                said = key_text.fill(app, beat.text)
                out.append(RadioLine(beat.speaker, names.get(beat.speaker, ""), beat.mood, said, line_seconds(said)))
            elif isinstance(beat, (End, MenuBeat)):
                break                                 # radio knots have no menus (the lint checks)
        return out

    # ------------------------------------------------------------- the story
    def _leave(self, outcome: str, hold: float, reason: str | None = None) -> None:
        """This flight is over: move the story on now (and save it), switch scene after `hold` seconds.
        `reason`: a failure's, for a route (flow.advance)."""
        self.phase = "leaving"
        self.timer = 0.0
        self.hold = hold
        self.outcome = outcome
        self._note_rest()
        self.next_beat = self.run.advance(outcome, reason=reason)

    def _note_rest(self) -> None:
        """Where this flight stopped, for a later Start(where="last") (StoryState.rest): the place it stands,
        or None when it is not standing on a world (flying, in orbit, gone)."""
        world = self.scene.world if self.scene is not None else None
        v = world.vessel if world is not None else None
        if v is not None and v.landed and not v.destroyed:
            self.state.set_rest(v.body.id, v.up_angle())
        else:
            self.state.set_rest(None)

    def retry(self) -> None:
        """Fly this flight again: the same rocket at its start, a new tracker (the clock goes on where it was)."""
        scene = self.scene
        if scene is None or self.phase == "leaving":
            return
        ahead = story_flow.next_beat(self.state, "failed", reason=self.fail_reason)
        if ahead is None or ahead.id != self.beat.id:
            self._note_rest()                         # leaving after all (the clock ran out meanwhile)
        nxt = self.run.advance("failed", reason=self.fail_reason)   # the same beat, unless the clock ran out
        if nxt is None or nxt.id != self.beat.id:
            self.phase, self.timer, self.hold, self.outcome, self.next_beat = "leaving", 0.0, 0.0, "failed", nxt
            return
        input_pad.latch(getattr(self.run, "app", None))     # ... nor held as it closes
        scene.restart()                               # the rocket back on the pad, the record restarted
        self.place(scene.world)
        scene.settle()
        self.radio.clear()
        self._begin_attempt(first=False)

    def skip(self) -> None:
        """Go on without this flight (a skippable flight, from the hint card): no rewards. Where the card offers
        the crew flying it instead (Flight.hand_over), they fly it (story_climb.py)."""
        if self.climb.offered():
            self.climb.hand_over()
        elif self.beat.skippable and self.phase == "failed":
            self._leave("skipped", 0.0)

    # -------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> bool:
        """A pygame event. True when the story used it up and the flight controls must not see it."""
        b = input_bindings.of(getattr(self.run, "app", None))
        flight = b.pressed(event, "flight")           # what it would do in the flight
        card = b.pressed(event, "story_hint") if self.phase == "failed" else None
        if flight is None and card is None:
            return False
        pilot = flight in input_actions.PILOT
        if flight == "to_workshop":
            return True                               # no workshop in a story: the rocket is ready-made
        if self.phase == "leaving":
            return pilot or flight == "restart"
        if self.phase == "failed":
            if card == "story_retry":
                if self.timer >= FAIL_CARD_AFTER_S:
                    self.retry()
                return True
            if card == "story_skip" and (self.beat.skippable or self.climb.offered()):
                if self.timer >= FAIL_CARD_AFTER_S:
                    self.skip()
                return True
            return pilot
        if flight == "restart":
            if not self.watched:
                self.retry()                          # strike a match: this flight from its start
            return True
        if self.watched or self.phase == "countdown":
            return pilot
        return False

    def allows_toast(self, topic: str) -> bool:
        """May the flight scene say this toast (flight_effects.say)? See STORY_TOASTS."""
        return topic in STORY_TOASTS and self.phase in ("countdown", "flying")

    def wants_opening_hint(self) -> bool:
        """Is lighting the engine the next step (the flight scene's SPACE call-out)? Only in a flight the
        player flies from the ground, before anything has happened: not after 'down' has landed, never
        while the crew fly, and not while the step in hand shows its own call-out (one at a time)."""
        return (self.phase == "flying" and not self.crewed and self.flight.start.kind != "orbit"
                and self.own_callout() is None)

    def step_in_hand(self):
        """The first objective in hand (not done, its prerequisites done), or None."""
        if self.tracker is None:
            return None
        return next((o for o in self.tracker.flight.objectives if self.tracker.is_active(o)), None)

    def own_callout(self) -> str | None:
        """The step in hand's own call-out (Objective.callout: a text.CALLOUTS or text.CALLOUT_WAITS key), or
        None."""
        o = self.step_in_hand()
        if o is None or o.callout is None:
            return None
        return o.callout if o.callout in text.CALLOUTS or o.callout in text.CALLOUT_WAITS else None

    @property
    def map_view(self) -> bool:
        """Is the flight scene's map open? (A scene with no camera, as in the headless tests: no.)"""
        return bool(getattr(getattr(self.scene, "cam", None), "map_mode", False))

    def on_escape(self) -> bool:
        """Esc: the App's own rule (the first Esc offers the menu, a second goes there). The run was saved at
        the start of this beat, so the story picker resumes it from here."""
        return False

    # -------------------------------------------------------------- display
    @property
    def card_up(self) -> bool:
        """Is the hint card on screen?"""
        return self.phase == "failed" and self.timer >= FAIL_CARD_AFTER_S

    def abort_left(self) -> float | None:
        """Seconds left to fire the escape tower after the leak (None when no window is open)."""
        if self.leak_time is None or self.scene is None or self.phase != "flying":
            return None
        obj = self.abort_objective
        if obj is None or obj.id in (self.tracker.done if self.tracker else ()):
            return None
        left = self.leak_time + obj.deadline - self.scene.world.time
        return left if left > 0.0 else None

    @property
    def abort_objective(self):
        """The objective with a deadline counted from the sim's failure event (the escape tower), or None."""
        return next((o for o in self.flight.objectives if o.deadline is not None and o.deadline_from == "failure"),
                    None)

    def fill_hud(self, state: Any) -> None:
        """The clock decal: the story's countdown while it runs; the launch clock once it has stopped."""
        state.show_hints = False                      # the call-outs teach the keys a story flight needs
        clock = self.state.clock
        if clock.out:
            state.clock_label = self.story.clock_out_label
        if clock.running or not self.crewed or self.scene is None:
            return
        if self.phase == "countdown" or self.liftoff_time is None:
            seconds = max(0.0, self.countdown)
            state.clock_label, state.clock_state = COUNTDOWN_LABEL, "warning"
            state.clock_text = format_seconds(seconds, round_up=True)
        else:
            seconds = max(0.0, self.scene.world.time - self.liftoff_time)
            state.clock_label = strings.CLOCK_LABEL
            state.clock_state = "danger" if self.abort_left() is not None else "calm"
            state.clock_text = format_seconds(math.floor(seconds))
        state.clock_seconds = seconds
        state.clock_countdown = self.phase == "countdown"
        state.clock_running = True

    def base_sites(self) -> list[tuple[str, float]]:
        """(body id, world angle) of each of this story's sites the flight scene draws a base at (BASE_SITES),
        on a world of this flight's system."""
        if self.scene is None:
            return []
        system = self.scene.world.system
        out = []
        for name in BASE_SITES.get(self.story.id, ()):
            site = self.story.sites.get(name)
            if site is not None and any(b.id == site.body for b in system.bodies):
                out.append((site.body, site.angle))
        return out

    def draw_world(self, renderer: Any) -> None:
        if self.storm is not None and self.scene is not None:
            self.storm.draw(renderer, self.scene.world.time)
        if self.eruption is not None and self.scene is not None:
            self.eruption.draw(renderer)                  # Marmalade's puffs, glow and eruption

    def draw(self, ui: pygame.Surface) -> None:
        if self._overlay is not None:
            self._overlay.draw(ui)

    def exit(self) -> None:
        """The flight scene is closing: hand the shared real-time clock back (clouds drift on). Left by
        anything but the story itself (Esc twice to the menu), the run is put down; it resumes from here."""
        self.run.app.session.clock = self.session.clock
        if self.phase != "leaving":
            self.run.put_down()
