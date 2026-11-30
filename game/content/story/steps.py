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
                   close the orbit there
    "cut"          flying with the engine cut, wherever the high point is (the way down)
    "warp"         time sped up (World.warp_index > 0), or the top reached without it: a climb does
                   not wait at its high point, so the lesson in faster time never blocks the burn there
    "map"          the map open (`map_view` True)
    "deorbit"      flying, the predicted low point below the air or the ground (the "deorbit" moment's rule)
    "ease"         under an open canopy and below tuning.EASE_ALT_M, the throttle at least
                   tuning.EASE_THROTTLE: a touch of W, so the landing is soft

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
burn, A or D held, W opening the throttle), it means it is at work. `key_due(obj,
world)` is the test for the "stalled" moments (quests.py): a helper line counts
only the seconds a key was due and nobody pressed it. `steering_lost` finds a ticked steering step whose
mode was changed again before the burn it was for, so its call-out can show
again. `adrift(world)` is the "adrift" failure: leaving the world, or stuck in
orbit with an empty tank.

`check_quest(quest, sites)` lists what is wrong with a quest's objectives and
triggers as sentences: unknown kinds and moments, a steering step with no mode,
a call-out text.py does not have, a moment that names a step the flight lacks.
"""
from __future__ import annotations

import math

from game.content.story import text, tuning
from game.sim import orbit as sim_orbit
from game.sim.flight import PROGRADE_MIN_SPEED
from game.sim.vessel import SAS_MODES

STATE_KINDS = ("lean", "steering", "engine_off", "cut", "warp", "map", "deorbit", "ease")
NO_KEY_KINDS = ("above_air", "soak", "lap")     # steps that wait on the world alone: no key is ever due
PATH_MODES = ("prograde", "retrograde")         # steering help modes that follow the path: the nose must come round
BURN_KINDS = ("reach_orbit", "deorbit")         # the burns a steering step lines the nose up for
LANDING_CALLOUT = "land"                        # a landing step's own call-out: the throttle while it comes down
FUEL_EMPTY = 0.005                              # a tank with less than this is empty
FULL_THROTTLE = 0.99                            # a burn's Z is pressed while the throttle is at least this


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


def to_top(world) -> float | None:
    """Sim seconds to the high point while climbing (None when falling, landed or on an open path)."""
    v = world.vessel
    if v.landed or v.destroyed or v.vertical_speed() <= 0.0:
        return None
    try:
        return sim_orbit.time_to_apoapsis(world.orbit())
    except (ValueError, ZeroDivisionError):
        return None


def at_top(world) -> bool:
    """Is the high point tuning.TOP_KEY_S away or less, or already passed (falling)?"""
    v = world.vessel
    if v.landed or v.destroyed or v.in_contact:
        return False
    if v.vertical_speed() <= 0.0:
        return True
    t = to_top(world)
    return t is not None and t <= tuning.TOP_KEY_S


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
        return _flying(v) and _cut(v) and high_point_clear(world, tuning.HIGH_POINT_CLEAR_M)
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
    return False


# ============================================================================ when a key is due
def key_pressed(obj, world) -> bool:
    """Is this step's key pressed and at work (Z at full power for a burn, A or D held for a lean, W
    opening the throttle under the canopy)? Its call-out shows the key pressed then, and no helper line
    counts the time."""
    v = world.vessel
    kind = obj.kind
    if kind in BURN_KINDS:
        return v.input_throttle >= FULL_THROTTLE
    if kind == "lean":
        return abs(v.input_steer) > 0.01
    if kind == "ease":
        return v.input_throttle > 0.0
    return False


def key_due(obj, world) -> bool:
    """Is this step's key due now (rather than waiting on the world: a high point to reach, a nose to
    come round, a canopy to open), and not already pressed (key_pressed)? Kinds with nothing to wait
    for: always, until pressed."""
    v = world.vessel
    if v.destroyed or key_pressed(obj, world):
        return False
    kind = obj.kind
    if kind in NO_KEY_KINDS:
        return False                                      # the climb, the cold soak: nothing to press
    if kind == "engine_off":
        return high_point_clear(world, tuning.HIGH_POINT_CLEAR_M)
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


def callout_now(obj, world) -> str | None:
    """The text.CALLOUTS key a step that names its own call-out shows now (due, or pressed and at work:
    key_pressed), or None while it waits (its plate then reads text.CALLOUT_WAITS[obj.callout], with no
    key)."""
    own = getattr(obj, "callout", None)
    if own is None:
        return None
    if own == LANDING_CALLOUT:
        return landing_key(world, obj.max_speed)
    return own if key_due(obj, world) or key_pressed(obj, world) else None


def wait_label(obj, world) -> str:
    """What a step's own call-out says while it waits (text.CALLOUT_WAITS), its numbers filled in: {high}
    the high point the X waits for, {alt} tuning.EASE_ALT_M, {air} the top of the air, {soak} tuning.SOAK_S."""
    air = air_floor(world.vessel.body)
    return text.CALLOUT_WAITS.get(obj.callout, "").format(
        high=air + tuning.HIGH_POINT_CLEAR_M, alt=tuning.EASE_ALT_M, air=air, soak=tuning.SOAK_S)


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
    from game.content.story import quests as q            # quests imports this module
    from game.sim.events import EVENT_KINDS
    from game.content.story.clock import MOMENTS
    f = quest.flight
    ids = [o.id for o in f.objectives]
    out: list[str] = []
    for o in f.objectives:
        where = f"{quest.id}.{o.id}"
        if o.kind not in q.OBJECTIVE_KINDS:
            out.append(f"{where}: unknown kind '{o.kind}' (known: {', '.join(q.OBJECTIVE_KINDS)})")
        if o.kind == "steering" and o.sas not in SAS_MODES:
            out.append(f"{where}: a steering step needs sas, one of {', '.join(SAS_MODES)}")
        if o.kind != "steering" and o.sas is not None:
            out.append(f"{where}: sas is only for a steering step")
        if o.angle is not None and (o.kind != "lean" or not 0.0 < o.angle < 180.0):
            out.append(f"{where}: angle is a lean step's, more than 0 and under 180 degrees")
        if o.callout is not None:
            if o.callout == LANDING_CALLOUT:
                if o.kind not in q.LANDING_KINDS:
                    out.append(f"{where}: the '{LANDING_CALLOUT}' call-out is a landing step's")
            elif o.kind in NO_KEY_KINDS:
                if o.callout in text.CALLOUTS:
                    out.append(f"{where}: a {o.kind} step has no key: its call-out '{o.callout}' belongs in "
                               "text.CALLOUT_WAITS only")
            elif o.callout not in text.CALLOUTS:
                out.append(f"{where}: no call-out '{o.callout}' in text.CALLOUTS")
            if o.callout not in text.CALLOUT_WAITS and _waits(o):
                out.append(f"{where}: a {o.kind} step can wait: '{o.callout}' needs a text.CALLOUT_WAITS label")
    for trig in f.triggers:
        on = trig.on
        name, _, arg = on.partition(":")
        if on in q.MOMENT_NAMES and not arg:
            pass
        elif name in ("objective", "missed", "stalled"):
            if arg not in ids:
                out.append(f"{quest.id}: '{on}' names no objective of this flight")
        elif name == "event":
            if arg not in set(EVENT_KINDS) | q.STORY_EVENTS:
                out.append(f"{quest.id}: '{on}' is not a sim event")
        elif name == "near":
            if sites is not None and arg not in sites:
                out.append(f"{quest.id}: '{on}' names no site of this story")
        elif name == "clock":
            if arg not in MOMENTS:
                out.append(f"{quest.id}: '{on}' is not a clock moment ({', '.join(MOMENTS)})")
        else:
            out.append(f"{quest.id}: unknown moment '{on}'")
        if trig.delay < 0.0 or (trig.delay > 0.0 and on not in q.DELAY_MOMENTS and name != "stalled"):
            out.append(f"{quest.id}: '{on}' takes no delay (only {', '.join(q.DELAY_MOMENTS)} and stalled:<id>)")
        for field_name in ("unless", "after"):
            ref = getattr(trig, field_name)
            if ref is not None and ref not in ids:
                out.append(f"{quest.id}: {field_name}='{ref}' names no objective of this flight")
    return out


WAITING_KINDS = ("engine_off", "reach_orbit", "steering", "chute_open", "ease", "land_near",
                 "land_anywhere") + NO_KEY_KINDS


def _waits(obj) -> bool:
    """Can this step's own call-out be waiting (no key due), so it needs a waiting label?"""
    return obj.kind in WAITING_KINDS
