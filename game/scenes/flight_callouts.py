"""Free flight's numbered call-outs after the opening's Space: the next step, on a plate pointed at the rocket.

The cold open teaches one key on call-out No. 1 (FlightScene._opening: Space, before the first liftoff). These
carry it on through the climb, one plate at a time, numbered like the steps of a kit's instruction sheet. The
words are strings.FLIGHT_STEPS; the numbers are in tuning.py (STEP_*):

    2  A D  Lean over a little    from STEP_LEAN_FROM_S after liftoff, until the pilot has steered for
                                  STEP_LEAN_STEER_S in all, or STEP_LEAN_UNTIL_S have passed
    3  X    Engine off            from "High enough!" (FlightScene._high_enough_hint) until the engine is cut,
                                  or the rocket is leaving for good (the escape toast says so)
    4  A D  Turn the nose flat    the whole coast up to a high point above the air with the low point still
                                  in it (or past the top and still above the air), the nose more than
                                  STEP_FLAT_DEG off the horizon ahead (once flat, it stays flat until it is
                                  STEP_FLAT_SLACK_DEG further off: the horizon turns as the rocket goes round)
       -    Coast to the top      ... the nose flat, the top more than STEP_TOP_BURN_S away: no key yet
       Z    Burn flat at the top  ... the top STEP_TOP_BURN_S away or less; drawn pressed while it burns flat
                                  above the air (burning with the nose off flat: the nose's plate again;
                                  burning back in the air, the top missed: no plate)
       X    In orbit. Engine off  ... the low point out of the air, the engine still burning
       X    Engine off            ... the burn went on past orbit onto a path that leaves: cut it now
    5  C    Parachute             any free flight: falling (faster than STEP_CHUTE_FALL_MS) with a packed
                                  parachute, through air slow enough for it to open; or above the air of a
                                  world that has air, on the way down, where C arms it to open by itself
                                  (never toward an airless world: there it would never open)

One rule, as in the stories (DECISIONS entry 47): a key on a plate means press it now; drawn pressed, it is at
work. A plate with no key says what it waits for.

Steps 2 to 4 are taught only on the run's first free flight, flown from the pad (Session.flights still 0 when
it begins), and only while the rocket can still burn (an engine with fuel, or a stage still to light: after
the escape tower has pulled the pod clear, only step 5 is left); step 5 on any free flight. Every plate needs
the key hints on (K hides them, F1 too, and they go after tuning.HINT_FLIGHTS flights), no story director (a
story has its own call-outs), no autopilot, no flight card and an unbroken rocket. The toasts stay as they
were ("High enough! X now, ..."): the plate is where the eye is, the toast is the sentence.

Pure: no pygame. `StepState` holds the few numbers the rule reads; `next_step(state)` is the rule, tested with
plain numbers. `FlightSteps` keeps what a flight remembers (when it lifted off, how long the pilot has steered,
which steps are done), reads a StepState from the scene each frame (`update`), and `step` is the plate to
draw (FlightScene._draw_opening_hint draws it, with the device's cap). `FlightSteps.spot` is where the plate
sat last frame (`PlateSpot`): flight_labels keeps the plate there while it stays clear (and, just after it
moves, for tuning.STEP_CALLOUT_SETTLE_S whatever runs into it), so it does not hop from one side of the rocket
to the other as the labels and toasts round it move; a new step forgets it. A call to act ("High enough! X
now") and the title card are where it never sits past that settle: it takes a spot over anything else first,
and with none open to it (the side it keeps to, tuning.STEP_CALLOUT_SIDE_S, all over one) it stands aside, not
drawn, for at least tuning.STEP_CALLOUT_ASIDE_S and until its spot is clear (`PlateSpot.aside`). While a
flight is held (Esc) no plate is drawn: the pause plate's rows say what to do, and at 1024x576 there is no
room for both.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, NamedTuple

from game.content import strings
from game.scenes import tuning
from game.sim import orbit as sim_orbit

STEER_EPS = 0.01                 # |input_steer| above this is the pilot steering (A, D, or the stick)
SIDE_MIN_MS = 1.0                # sideways speed below this: "ahead" is the side the nose leans to


class Step(NamedTuple):
    """A plate to draw: its circled number, its id in strings.FLIGHT_STEPS, the key cap (a plain keyboard cap,
    or None for a plate with no key) and the words, and whether the key is drawn pressed (at work)."""

    number: int
    id: str
    cap: str | None
    words: str
    pressed: bool = False


@dataclass
class PlateSpot:
    """Where the step's plate sat last frame, round the rocket, so it stays put (flight_labels._callout_spot reads
    and writes it): which of its spots (`key`, None for none yet), and since when (the scene's clock, real seconds)
    a spot with a clearer leader has been on offer (`since`, None while none is). When it last took a new spot
    (`moved`: it settles there for tuning.STEP_CALLOUT_SETTLE_S) and last changed side of the rocket (`turned`:
    it keeps to that side for tuning.STEP_CALLOUT_SIDE_S). And where the rocket was then (`target`, logical
    pixels, at `at` on the clock): a plate that must move looks where the rocket is going. `aside`: since when
    it has stood aside, not drawn, because a call to act or the title card was where it would sit (None while
    it is drawn; flight_labels._aside)."""

    key: tuple[int, int, int] | None = None
    since: float | None = None
    target: tuple[int, int] | None = None
    at: float | None = None
    moved: float | None = None
    turned: float | None = None
    aside: float | None = None

    def forget(self) -> None:
        """A new step: the plate picks its place afresh (where the rocket is going still counts)."""
        self.key = None
        self.since = None
        self.moved = None
        self.turned = None
        self.aside = None


@dataclass
class StepState:
    """One frame of the flight, as the steps read it (FlightSteps.read builds it from the scene)."""

    hints: bool = True               # key hints on, free flight, no autopilot, no card, the rocket whole
    teach: bool = False              # this flight teaches the climb (steps 2 to 4)
    lifted: float | None = None      # real seconds since this flight's liftoff (None before it)
    steered: float = 0.0             # real seconds the pilot has steered since liftoff
    steering: bool = False           # steering now
    high_enough: bool = False        # "High enough!" has been said this flight
    burning: bool = False            # a throttle asked for, or thrust
    situation: str = "landed"        # World.situation()
    to_top: float | None = None      # sim seconds to the high point while climbing (None when falling or landed)
    vertical_speed: float = 0.0
    high_clear: bool = False         # the predicted high point is above the air (or the hills)
    low_in_air: bool = True          # the predicted low point is in the air or the ground
    off_flat_deg: float = 90.0       # degrees between the nose and the horizon ahead
    flat_held: bool = False          # the nose was flat last frame (it stays flat within the slack)
    in_air: bool = False             # there is air where the rocket is
    has_air: bool = False            # the world it is round has air at all (an airless world never opens a canopy)
    speed: float = 0.0
    chute_safe_speed: float = math.inf
    chute: str = "none"              # World.chute_state(): "none" | "packed" | "armed" | "open" | "spent"
    can_burn: bool = True            # an engine with fuel in this stage, or a stage still to light
    # what the flight remembers (FlightSteps keeps it)
    cut_done: bool = False           # step 3 is over: the engine was cut after "High enough!" (or it is escaping)
    top_started: bool = False        # step 4 has been shown
    top_done: bool = False           # step 4 is over: in orbit or leaving with the engine cut (or down)


def is_flat(s: StepState) -> bool:
    """Is the nose flat enough to burn: within STEP_FLAT_DEG of the horizon ahead, or within the slack more
    while it was flat last frame?"""
    limit = tuning.STEP_FLAT_DEG + (tuning.STEP_FLAT_SLACK_DEG if s.flat_held else 0.0)
    return s.off_flat_deg <= limit


def _step(number: int, step_id: str, pressed: bool = False) -> Step:
    cap, words = strings.FLIGHT_STEPS[step_id]
    return Step(number, step_id, cap, words, bool(pressed) and cap is not None)


def _top_step(s: StepState) -> Step | None:
    """Step 4: burn flat at the top (its faces: the nose, a wait, the burn, the cut once in orbit)."""
    if s.top_done:
        return None
    if s.top_started and s.burning:
        if s.situation == "orbiting":
            return _step(4, "in_orbit")
        if s.situation == "escaping":
            return _step(4, "engine_off")      # burnt on past orbit, onto a path that leaves: X still, now
        if s.situation not in ("flying", "suborbital") or s.in_air:
            return None                        # back in the air (the top missed): a burn there is no burn at the top
        if not is_flat(s):
            return _step(4, "nose_flat", pressed=s.steering)    # Z before the nose is flat, or it wandered
        return _step(4, "burn_top", pressed=True)
    if s.burning or not s.low_in_air:
        return None
    climbing = s.to_top is not None and s.high_clear and s.situation in ("flying", "suborbital")
    past_top = s.to_top is None and s.vertical_speed <= 0.0 and s.situation == "suborbital"
    if not (climbing or past_top):
        return None
    if not is_flat(s):
        return _step(4, "nose_flat", pressed=s.steering)
    if s.to_top is not None and s.to_top > tuning.STEP_TOP_BURN_S:
        return _step(4, "coast_top")
    return _step(4, "burn_top")


def _chute_due(s: StepState) -> bool:
    """Step 5: falling with a packed parachute, where C opens it safely (in air, slow enough) or arms it (above
    the air of a world that has air, on the way down: it opens by itself once it safely can). Never toward an
    airless world (the Moon, Mercury, Io, Europa): C would only arm it, and it would never open."""
    if s.chute != "packed" or s.situation in ("landed", "crashed") or s.vertical_speed >= -tuning.STEP_CHUTE_FALL_MS:
        return False
    if s.in_air:
        return s.speed < s.chute_safe_speed
    return s.has_air and s.low_in_air


def next_step(s: StepState) -> Step | None:
    """The plate for this frame, or None. One at a time: the engine off first, then the top, the parachute
    and the lean. A rocket with nothing left to burn (a pod the escape tower pulled clear, the last tank dry) is
    taught the parachute only."""
    if not s.hints:
        return None
    if s.teach and s.lifted is not None and s.can_burn:
        if s.high_enough and not s.cut_done and s.burning and s.situation != "escaping":
            return _step(3, "engine_off")
        top = _top_step(s)
        if top is not None:
            return top
    if _chute_due(s):
        return _step(5, "chute")
    if (s.teach and s.lifted is not None and not s.high_enough and s.can_burn
            and tuning.STEP_LEAN_FROM_S <= s.lifted < tuning.STEP_LEAN_UNTIL_S
            and s.steered < tuning.STEP_LEAN_STEER_S):
        return _step(2, "lean", pressed=s.steering)
    return None


# ============================================================================ reading the flight
def to_top(world) -> float | None:
    """Sim seconds to the high point while climbing (None when falling, landed or on an open path)."""
    v = world.vessel
    if v.landed or v.destroyed or v.vertical_speed() <= 0.0:
        return None
    try:
        orb = world.orbit()
        t = sim_orbit.time_to_apoapsis(orb)
    except (ValueError, ZeroDivisionError):
        return None
    if t is not None and orb.n > 0.0 and t > math.pi / orb.n:
        return 0.0                    # climbing, the top is never more than half a lap away: past it by a hair
    return t


def air_top(body) -> float:
    """Height above the base radius that counts as clear of the world: the top of its air, or of its hills."""
    return max(body.atmosphere_height if body.atmosphere_density0 > 0.0 else 0.0, body.terrain_max)


def off_flat_deg(v) -> float:
    """Degrees between the nose and the horizon ahead: the side the rocket is going round (counter-clockwise
    when its sideways speed is positive), or the side the nose leans to while it hardly moves sideways."""
    up = v.up_angle()
    side_speed = v.tangential_speed()
    if abs(side_speed) > SIDE_MIN_MS:
        side = 1.0 if side_speed > 0.0 else -1.0
    else:
        side = 1.0 if math.remainder(v.angle - up, math.tau) >= 0.0 else -1.0
    return abs(math.degrees(math.remainder(v.angle - (up + side * math.pi / 2.0), math.tau)))


class FlightSteps:
    """What one flight remembers of its steps, and the plate to draw now (`step`)."""

    def __init__(self) -> None:
        self.teach = False
        self.step: Step | None = None
        self.spot = PlateSpot()         # where the plate sat last frame (flight_labels keeps it there while clear)
        self._start_liftoffs = 0
        self._reset()

    def _reset(self) -> None:
        self.lifted: float | None = None
        self.steered = 0.0
        self.cut_done = False
        self.top_started = False
        self.top_done = False
        self.flat = False
        self.step = None
        self._spot_number: int | None = None
        self.spot.forget()

    def begin(self, scene: Any) -> None:
        """A flight begins (the scene's enter, after its preset; and every restart): does it teach the climb?
        Only the run's first free flight, from the pad."""
        self._reset()
        self._start_liftoffs = scene.liftoffs
        session = getattr(scene, "session", None)
        self.teach = (scene.director is None and getattr(session, "flights", 1) == 0
                      and scene.world.on_pad() and scene.world.vessel.landed)

    def update(self, scene: Any, dt: float) -> Step | None:
        """Read this frame, pick its plate and remember what is done. Returns the plate (also `step`)."""
        s = self.read(scene, dt)
        self.step = next_step(s)
        self.flat = is_flat(s)
        if self.step is not None and self.step.number != self._spot_number:
            self._spot_number = self.step.number      # a new step: its plate picks its place afresh (its faces,
            self.spot.forget()                        # 4's nose, coast, burn and cut, keep the one it has)
        if s.high_enough and (not s.burning or s.situation == "escaping"):
            self.cut_done = True
        if self.step is not None and self.step.number == 4:
            self.top_started = True
        if self.top_started and ((s.situation in ("orbiting", "escaping") and not s.burning)
                                 or s.situation in ("landed", "crashed")):
            self.top_done = True
        return self.step

    def read(self, scene: Any, dt: float) -> StepState:
        """The StepState for this frame (advancing the liftoff and steering clocks by dt real seconds)."""
        world = scene.world
        v = world.vessel
        if self.lifted is None:
            if scene.liftoffs > self._start_liftoffs:
                self.lifted = 0.0
        else:
            self.lifted += dt
        steering = abs(v.input_steer) > STEER_EPS
        if self.lifted is not None and steering:
            self.steered += dt
        report = getattr(scene, "report", None)
        hints = (bool(scene.hints_on) and scene.director is None and scene.autopilot is None
                 and not getattr(report, "busy", False) and not v.destroyed)
        s = StepState(hints=hints, teach=self.teach, lifted=self.lifted, steered=self.steered, steering=steering,
                      high_enough=bool(getattr(scene, "_warned_high", False)),
                      burning=v.input_throttle > 0.0 or v.thrust_now > 0.0,
                      cut_done=self.cut_done, top_started=self.top_started, top_done=self.top_done,
                      flat_held=self.flat)
        if v.destroyed:
            s.situation = "crashed"
            return s
        s.situation = world.situation()
        s.vertical_speed = v.vertical_speed()
        s.speed = v.speed()
        s.can_burn = (v.max_thrust > 0.0 and v.stage_fuel > 0.0) or v.stages_left > 0
        if s.situation == "landed":
            return s
        body = v.body
        floor = air_top(body)
        try:
            ap, pe = world.apsides()
        except (ValueError, ZeroDivisionError):
            ap, pe = 0.0, 0.0
        s.high_clear = ap > floor
        s.low_in_air = pe < floor
        s.to_top = to_top(world)
        s.off_flat_deg = off_flat_deg(v)
        s.in_air = body.air_density(v.altitude_asl()) > 0.0
        s.has_air = body.atmosphere_density0 > 0.0
        s.chute = world.chute_state()
        if s.chute == "packed" and s.in_air:
            s.chute_safe_speed = world.chute_safe_speed()
        return s
