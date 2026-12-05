"""The teaching steps: when a tutorial flight's objective is done, and when its key is due. Pure, no pygame.

QuestTracker (quests.py) asks `done(obj, world, ...)` once a frame for each
objective in hand whose kind is in STATE_KINDS; the rules are here so the
tracker stays small. Each rule only reads the World and the vessel, never
changes them. The map is the one piece of interface state a step needs; the
director passes it in as a plain value (`map_view`), so nothing here reads
pygame.

    "lean"         after liftoff, the nose at least Objective.angle off straight up (Vessel.tilt)
    "steering"     the steering help on Objective.sas (Vessel.sas_mode, one of game.sim.vessel.SAS_MODES)
                   and, for PROGRADE and RETRO, the nose come round to within tuning.STEER_ALIGN_DEG of
                   that direction: burning before then pushes the wrong way
    "engine_off"   flying with the engine cut (no throttle asked for, no thrust) and the high point
                   tuning.HIGH_POINT_CLEAR_M above the air (the ground on an airless world): room to
                   close the orbit there. A small world has its own HIGH (engine_off_high: Io's 40 m,
                   tuning.ENGINE_OFF_HIGH_BY_WORLD): at 100 m up Io's pull is nearly behind you
    "cut"          flying with the engine cut, wherever the high point is (the way down)
    "warp"         time sped up (World.warp_index > 0), or the top reached without it: a climb does
                   not wait at its high point, so the lesson in faster time never blocks the burn there
    "map"          the map open (`map_view` True)
    "deorbit"      flying, the predicted low point below the air or the ground (the "deorbit" moment's rule)
    "ease"         under an open canopy and below tuning.EASE_ALT_M, the throttle at least
                   tuning.EASE_THROTTLE: a touch of W, so the landing is soft
    "throttle"     the throttle at least Objective.throttle (Warm Ground's climb: W to 25 %, where the
                   flight's cap stops it: Flight.max_throttle)

`sweep(vessel, last, now)` is the "lap" step's measure (quests.py): the angle
swept round the world since the last frame, the way the rocket is going round.

`callout_now(obj, world)` says which call-out a step that names its own
(Objective.callout) shows now: the key, once it is due (a text.CALLOUTS key), or
None while the step waits on the world (the plate then reads
text.CALLOUT_WAITS[obj.callout], with no key). A step of a kind in NO_KEY_KINDS
("above_air", "soak": Frost Morning's climb and cold soak; "lap", the tutorial's once more round)
never has a key due:
its own call-out is only a CALLOUT_WAITS label. One rule throughout: a key on a
plate means press it now; drawn pressed (`key_pressed`: Z at full power for a
burn, or any throttle with fuel left for a burn whose key is W (THROTTLE_BURNS: W is a lever, and a
capped flight's Z gives less than full), A or D held, W opening the throttle), it means it is at work. `key_due(obj,
world)` is the test for the "stalled" moments (quests.py): a helper line counts
only the seconds a key was due and nobody pressed it. `steering_lost` finds a ticked steering step whose
mode was changed again before the burn it was for, so its call-out can show
again. `adrift(world)` is the "adrift" failure: leaving the world, or stuck in
orbit with an empty tank.

A descent from orbit (tuning.DESCENTS, by quest: Warm Ground's and Red Dust's
landing from orbit) has its own plates, in descent.py: callout_now, key_pressed,
key_due and wait_label hand its landing step there when given the story's
`sites` (story_overlay passes them), and keep their own rules without.

`check_quest(quest, sites)` lists what is wrong with a quest's objectives and
triggers as sentences: unknown kinds and moments, a steering step with no mode,
a call-out text.py does not have, a moment that names a step the flight lacks,
a throttle cap or a throttle step out of 0..1, and a crew's flight (Flight.hand_over)
that is not the same rocket from the same start, or has no words for the card.
A call-out only in text.CALLOUT_WAITS is a plate with no key at all (the crew's
flight: "Hale is flying").
"""
from __future__ import annotations

import math

from game.content.story import text, tuning
from game.sim import orbit as sim_orbit
from game.sim.flight import PROGRADE_MIN_SPEED
from game.sim.vessel import SAS_MODES

STATE_KINDS = ("lean", "steering", "engine_off", "cut", "warp", "map", "deorbit", "ease", "throttle")
NO_KEY_KINDS = ("above_air", "soak", "lap")     # steps that wait on the world alone: no key is ever due
PATH_MODES = ("prograde", "retrograde")         # steering help modes that follow the path: the nose must come round
BURN_KINDS = ("reach_orbit", "deorbit")         # the burns a steering step lines the nose up for
LANDING_CALLOUT = "land"                        # a landing step's own call-out: the throttle while it comes down
FUEL_EMPTY = 0.005                              # a tank with less than this is empty
FULL_THROTTLE = 0.99                            # a burn's Z is pressed while the throttle is at least this
THROTTLE_BURNS = ("sideways",)                  # burn call-outs whose key is W: pressed while any throttle is open


def air_floor(body) -> float:
    """Height above the base radius that counts as clear of the world: the top of its air, or of its hills."""
    return max(body.atmosphere_height if body.atmosphere_density0 > 0.0 else 0.0, body.terrain_max)


def low_point_dips(world) -> bool:
    """Does the predicted low point dip into the air or the ground?"""
    try:
        _, pe = world.apsides()
    except (ValueError, ZeroDivisionError):
        return False
    return pe < air_floor(world.vessel.body)


def high_point_clear(world, margin: float = 0.0) -> bool:
    """Is the predicted high point more than `margin` metres above the air (or the ground)? An escape
    path counts."""
    try:
        ap, _ = world.apsides()
    except (ValueError, ZeroDivisionError):
        return False
    return ap > air_floor(world.vessel.body) + margin


def engine_off_high(body) -> float:
    """The HIGH (metres above the base radius) an "engine_off" step waits for on this world: its own on a
    small world (tuning.ENGINE_OFF_HIGH_BY_WORLD), else the air (or the hills) plus HIGH_POINT_CLEAR_M."""
    own = getattr(tuning, "ENGINE_OFF_HIGH_BY_WORLD", {}).get(getattr(body, "id", None))
    return float(own) if own is not None else air_floor(body) + tuning.HIGH_POINT_CLEAR_M


def high_point_ready(world) -> bool:
    """Has the predicted high point passed this world's engine-off HIGH (engine_off_high)? An escape path
    counts."""
    body = world.vessel.body
    return high_point_clear(world, engine_off_high(body) - air_floor(body))


def throttle_wanted(obj) -> float:
    """The throttle a "throttle" step asks for (Objective.throttle; 1.0 when it names none)."""
    want = getattr(obj, "throttle", None)
    return 1.0 if want is None else float(want)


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
        # still climbing, but past the top by a hair (climbing, the top is never more than half a lap away): it is
        # now, not a lap on. Without this the top's plate blinked back to waiting for one frame, at the very top
        return 0.0
    return t


def top_key_s(body) -> float:
    """Sim seconds before the high point a climb's burn there is due: tuning.TOP_KEY_S, or a small world's own
    (tuning.TOP_KEY_BY_WORLD: Io's coast is slow, and a burn begun 2 s early there still points upwards)."""
    own = getattr(tuning, "TOP_KEY_BY_WORLD", {}).get(getattr(body, "id", None))
    return float(own) if own is not None else tuning.TOP_KEY_S


def at_top(world) -> bool:
    """Is the high point top_key_s away or less (tuning.TOP_KEY_S on most worlds), or already passed
    (falling)?"""
    v = world.vessel
    if v.landed or v.destroyed or v.in_contact:
        return False
    if v.vertical_speed() <= 0.0:
        return True
    t = to_top(world)
    return t is not None and t <= top_key_s(v.body)


def lean_deg(obj) -> float:
    """The lean a "lean" step asks for, in degrees (Objective.angle, else tuning.LEAN_DEG)."""
    angle = getattr(obj, "angle", None)
    return float(tuning.LEAN_DEG if angle is None else angle)


def nose_off_path(v, mode: str) -> float:
    """Degrees between the nose and the direction a path-following steering help points it (0 when
    there is too little speed for the path to mean anything)."""
    if v.vx * v.vx + v.vy * v.vy <= PROGRADE_MIN_SPEED * PROGRADE_MIN_SPEED:
        return 0.0
    want = math.atan2(v.vy, v.vx) + (math.pi if mode == "retrograde" else 0.0)
    return abs(math.degrees(math.remainder(v.angle - want, math.tau)))


def steered(obj, v) -> bool:
    """Is a steering step's mode on, and (for PROGRADE and RETRO) the nose round to it?"""
    if obj.sas is None or v.sas_mode != obj.sas:
        return False
    return obj.sas not in PATH_MODES or nose_off_path(v, obj.sas) <= tuning.STEER_ALIGN_DEG


def _flying(v) -> bool:
    return not v.landed and not v.in_contact


def _cut(v) -> bool:
    return v.input_throttle <= 0.0 and v.thrust_now <= 0.0


def done(obj, world, *, lifted: bool, map_view: bool | None) -> bool:
    """Is this state step done now? `lifted`: the flight has lifted off. `map_view`: the map is open
    (None when the director does not say, so a "map" step waits)."""
    v = world.vessel
    if v.destroyed:
        return False
    kind = obj.kind
    if kind == "lean":
        return lifted and _flying(v) and v.tilt() >= math.radians(lean_deg(obj))
    if kind == "steering":
        return steered(obj, v)
    if kind == "engine_off":
        return _flying(v) and _cut(v) and high_point_ready(world)
    if kind == "cut":
        return _flying(v) and _cut(v)
    if kind == "warp":
        if world.warp_index > 0:
            return True
        t = to_top(world)
        return lifted and _flying(v) and t is not None and t <= tuning.TOP_KEY_S
    if kind == "map":
        return map_view is True
    if kind == "deorbit":
        return _flying(v) and low_point_dips(world)
    if kind == "ease":
        return (_flying(v) and world.chute_open() and v.altitude() < tuning.EASE_ALT_M
                and v.input_throttle >= tuning.EASE_THROTTLE)
    if kind == "throttle":
        return v.input_throttle >= throttle_wanted(obj) - 1e-9
    return False


# ============================================================================ when a key is due
def key_pressed(obj, world, sites=None) -> bool:
    """Is this step's key pressed and at work (Z at full power for a burn, or any throttle with fuel left for a W
    burn: THROTTLE_BURNS; A or D held for a lean, W opening the throttle under the canopy)? Its call-out shows the
    key pressed then, and no helper line counts the time. A "throttle" step is never drawn pressed: until
    the throttle reaches its mark W is still to press (and then the step ticks). A descent's (given `sites`):
    descent.pressed."""
    if _descent_of(obj, sites):
        return _descent().pressed(obj, world, sites)
    v = world.vessel
    kind = obj.kind
    if kind in BURN_KINDS:
        if getattr(obj, "callout", None) in THROTTLE_BURNS:
            return v.input_throttle > 0.0 and not dry(v)          # a dry tank burns nothing
        return v.input_throttle >= FULL_THROTTLE
    if kind == "lean":
        return abs(v.input_steer) > 0.01
    if kind == "ease":
        return v.input_throttle > 0.0
    return False


def key_due(obj, world, sites=None) -> bool:
    """Is this step's key due now (rather than waiting on the world: a high point to reach, a nose to
    come round, a canopy to open), and not already pressed (key_pressed)? Kinds with nothing to wait
    for: always, until pressed. A descent's (given `sites`): its plate has a key (descent.key_now)."""
    if _descent_of(obj, sites):
        d = _descent()
        return d.key_now(obj, world, sites) is not None and not d.pressed(obj, world, sites)
    v = world.vessel
    if v.destroyed or key_pressed(obj, world):
        return False
    kind = obj.kind
    if kind in NO_KEY_KINDS:
        return False                                      # the climb, the cold soak: nothing to press
    if kind == "engine_off":
        return high_point_ready(world)
    if kind == "reach_orbit":
        return at_top(world)
    if kind == "steering":
        return v.sas_mode != obj.sas                      # pressed: the nose is coming round
    if kind == "chute_open":
        return world.chute_state() == "packed"            # armed: it opens by itself in the air
    if kind == "ease":
        return _flying(v) and v.altitude() < tuning.EASE_ALT_M
    if kind in ("land_near", "land_anywhere"):
        return landing_key(world, obj.max_speed) is not None
    return True


def landing_key(world, max_speed: float) -> str | None:
    """On the way down, the throttle key due (a text.CALLOUTS key), or None: S while it climbs on the
    engine, or the throttle is past tuning.EASE_MAX_THROTTLE (about a hover: too much), W while it falls
    faster than `max_speed` near the ground with less than the touch of throttle (tuning.EASE_THROTTLE)
    and fuel left. With the touch on, it is left to settle: the air thickens near the ground, and more
    would only make it hover. With the tank dry (the Sample Kettle after its climb) neither is asked for:
    the throttle can do nothing."""
    v = world.vessel
    if v.destroyed or not _flying(v) or v.fuel_fraction <= FUEL_EMPTY:
        return None
    vs = v.vertical_speed()
    if v.input_throttle > 0.0 and (vs > tuning.CLIMB_MS or v.input_throttle > tuning.EASE_MAX_THROTTLE):
        return "slower"
    if vs < -max_speed and v.altitude() < tuning.EASE_ALT_M and v.input_throttle < tuning.EASE_THROTTLE:
        return "softer"
    return None


def callout_now(obj, world, sites=None) -> str | None:
    """The text.CALLOUTS key a step that names its own call-out shows now (due, or pressed and at work:
    key_pressed), or None while it waits (its plate then reads text.CALLOUT_WAITS[obj.callout], with no
    key). A descent's landing step (given the story's `sites`): descent.key_now, with or without a
    call-out of its own."""
    if _descent_of(obj, sites):
        return _descent().key_now(obj, world, sites)
    own = getattr(obj, "callout", None)
    if own is None:
        return None
    if own == LANDING_CALLOUT:
        return landing_key(world, obj.max_speed)
    return own if key_due(obj, world) or key_pressed(obj, world) else None


def wait_label(obj, world, sites=None) -> str:
    """What a step's own call-out says while it waits (text.CALLOUT_WAITS), its numbers filled in: {high}
    the high point the X waits for (engine_off_high), {alt} tuning.EASE_ALT_M, {air} the top of the air,
    {soak} tuning.SOAK_S, {burn} a descent's burn distance. A descent's (given `sites`): descent.wait_label."""
    if _descent_of(obj, sites):
        return _descent().wait_label(obj, world, sites)
    body = world.vessel.body
    air = air_floor(body)
    own = getattr(tuning, "DESCENTS", {}).get(getattr(obj, "quest", None))
    return text.CALLOUT_WAITS.get(obj.callout, "").format(
        high=engine_off_high(body), alt=tuning.EASE_ALT_M, air=air, soak=tuning.SOAK_S,
        burn=own.burn_at_m if own is not None else 0.0)


def _descent():
    from game.content.story import descent                # descent imports this module
    return descent


def _descent_of(obj, sites) -> bool:
    """Is `obj` a descent's landing step whose place is in `sites` (descent.plan)?"""
    return sites is not None and _descent().plan(obj, sites) is not None


def steering_lost(objectives, active, vessel):
    """The ticked steering step whose mode has been changed again before the burn it lines the nose up
    for (that burn still to come or in hand), or None. `objectives` in order, `active` the step in hand."""
    if active is None or active.kind == "steering" or active not in objectives:
        return None
    i = objectives.index(active)
    for o in reversed(objectives[:i]):
        if o.kind in BURN_KINDS:
            return None                                   # its burn is behind us
        if o.kind == "steering":
            return o if vessel.sas_mode != o.sas else None
    return None


def sweep(v, last: float, now: float) -> float:
    """Radians swept round the vessel's world from world angle `last` to `now` (counter-clockwise positive),
    taken the way it is going round (its angular momentum), so a long frame at high warp counts in full."""
    step = math.remainder(now - last, math.tau)
    turning = v.x * v.vy - v.y * v.vx             # > 0: going round counter-clockwise
    if turning > 0.0 and step < -math.pi / 2.0:
        step += math.tau
    elif turning < 0.0 and step > math.pi / 2.0:
        step -= math.tau
    return step


def dry(v) -> bool:
    """Is the tank empty (FUEL_EMPTY) with the engine not burning? Its last drops still burn while the throttle is
    open, and they count: on Warm Ground's tight climb a W held through them closed the orbit with 0.2 % left."""
    return v.fuel_fraction <= FUEL_EMPTY and v.thrust_now <= 0.0


def adrift(world) -> bool:
    """Leaving the world, or round and round it with an empty tank: no way home without help."""
    v = world.vessel
    if v.destroyed or v.landed or v.in_contact:
        return False
    s = world.situation()
    return s == "escaping" or (s == "orbiting" and v.fuel_fraction <= FUEL_EMPTY)


# ============================================================================ checking a quest
def check_quest(quest, sites=None) -> list[str]:
    """What is wrong with a quest's objectives and triggers, one sentence each (empty when it is good)."""
    f = quest.flight
    out = _check_flight(quest.id, f, sites)
    cap = f.max_throttle
    if cap is not None and not (isinstance(cap, (int, float)) and 0.0 < cap <= 1.0):
        out.append(f"{quest.id}: max_throttle is a throttle, more than 0 and at most 1 (not {cap!r})")
    crew = f.hand_over
    after = f.hand_over_after
    if not isinstance(after, int) or isinstance(after, bool) or after < 0:
        out.append(f"{quest.id}: hand_over_after counts failed attempts, a whole number from 0")
    elif (crew is None) != (after == 0):
        out.append(f"{quest.id}: hand_over and hand_over_after go together (the crew's flight, and after how "
                   "many failed attempts the card offers it)")
    if crew is not None:
        if (crew.start, crew.design, crew.system) != (f.start, f.design, f.system):
            out.append(f"{quest.id}: the crew's flight (hand_over) flies the same rocket from the same start")
        if not crew.autopilot or crew.hand_over is not None:
            out.append(f"{quest.id}: the crew's flight (hand_over) is flown by the crew (autopilot=True), once")
        if quest.id not in getattr(text, "HAND_OVER_LABELS", {}):
            out.append(f"{quest.id}: the card's words for the hand-over go in text.HAND_OVER_LABELS")
        out.extend(_check_flight(f"{quest.id} (hand_over)", crew, sites))
    return out


def _check_flight(name: str, f, sites) -> list[str]:
    """check_quest for one flight (the quest's, or the crew's: Flight.hand_over), named `name`."""
    from game.content.story import quests as q            # quests imports this module
    from game.sim.events import EVENT_KINDS
    from game.content.story.clock import MOMENTS
    ids = [o.id for o in f.objectives]
    out: list[str] = []
    for o in f.objectives:
        where = f"{name}.{o.id}"
        if o.kind not in q.OBJECTIVE_KINDS:
            out.append(f"{where}: unknown kind '{o.kind}' (known: {', '.join(q.OBJECTIVE_KINDS)})")
        if o.kind == "steering" and o.sas not in SAS_MODES:
            out.append(f"{where}: a steering step needs sas, one of {', '.join(SAS_MODES)}")
        if o.kind != "steering" and o.sas is not None:
            out.append(f"{where}: sas is only for a steering step")
        if o.angle is not None and (o.kind != "lean" or not 0.0 < o.angle < 180.0):
            out.append(f"{where}: angle is a lean step's, more than 0 and under 180 degrees")
        if o.kind == "throttle" and o.throttle is None:
            out.append(f"{where}: a throttle step names the throttle it asks for (throttle=, 0 to 1)")
        if o.throttle is not None and (o.kind != "throttle" or not 0.0 < o.throttle <= 1.0):
            out.append(f"{where}: throttle is a throttle step's, more than 0 and at most 1")
        if o.callout is not None:
            if o.callout == LANDING_CALLOUT:
                if o.kind not in q.LANDING_KINDS:
                    out.append(f"{where}: the '{LANDING_CALLOUT}' call-out is a landing step's")
            elif o.kind in NO_KEY_KINDS:
                if o.callout in text.CALLOUTS:
                    out.append(f"{where}: a {o.kind} step has no key: its call-out '{o.callout}' belongs in "
                               "text.CALLOUT_WAITS only")
            elif o.callout not in text.CALLOUTS and o.callout not in text.CALLOUT_WAITS:
                out.append(f"{where}: no call-out '{o.callout}' in text.CALLOUTS")
            if o.callout not in text.CALLOUT_WAITS and _waits(o):
                out.append(f"{where}: a {o.kind} step can wait: '{o.callout}' needs a text.CALLOUT_WAITS label")
    for trig in f.triggers:
        on = trig.on
        moment, _, arg = on.partition(":")
        if on in q.MOMENT_NAMES and not arg:
            pass
        elif moment in ("objective", "missed", "stalled"):
            if arg not in ids:
                out.append(f"{name}: '{on}' names no objective of this flight")
        elif moment == "event":
            if arg not in set(EVENT_KINDS) | q.STORY_EVENTS:
                out.append(f"{name}: '{on}' is not a sim event")
        elif moment == "near":
            if sites is not None and arg not in sites:
                out.append(f"{name}: '{on}' names no site of this story")
        elif moment == "clock":
            if arg not in MOMENTS:
                out.append(f"{name}: '{on}' is not a clock moment ({', '.join(MOMENTS)})")
        else:
            out.append(f"{name}: unknown moment '{on}'")
        if trig.delay < 0.0 or (trig.delay > 0.0 and on not in q.DELAY_MOMENTS and moment != "stalled"):
            out.append(f"{name}: '{on}' takes no delay (only {', '.join(q.DELAY_MOMENTS)} and stalled:<id>)")
        for field_name in ("unless", "after"):
            ref = getattr(trig, field_name)
            if ref is not None and ref not in ids:
                out.append(f"{name}: {field_name}='{ref}' names no objective of this flight")
        came = getattr(trig, "after_moment", None)
        if came is not None:
            kind, _, ref = came.partition(":")
            if not (came in q.AFTER_MOMENTS or (kind == "event" and ref in set(EVENT_KINDS) | q.STORY_EVENTS)
                    or (kind in ("objective", "missed") and ref in ids)):
                out.append(f"{name}: after_moment='{came}' is not a moment the tracker remembers (one of "
                           f"{', '.join(q.AFTER_MOMENTS)}, or event:, objective: or missed: with its argument)")
    return out


WAITING_KINDS = ("engine_off", "reach_orbit", "steering", "chute_open", "ease", "land_near",
                 "land_anywhere") + NO_KEY_KINDS


def _waits(obj) -> bool:
    """Can this step's own call-out be waiting (no key due), so it needs a waiting label?"""
    return obj.kind in WAITING_KINDS
