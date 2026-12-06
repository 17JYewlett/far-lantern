"""A descent from orbit to a landing place, taught one key at a time on its plate. Pure, no pygame.

The descents in tuning.DESCENTS (by quest id: Warm Ground's io_down, Red Dust's
down) have one step, the landing (land_near), and its plate follows the radio's
way down. steps.callout_now, key_pressed, key_due and wait_label hand such a
step here when they are given the story's sites; story_overlay passes them.

    in orbit, the engine off    "Burn at 30 m out" (no key: text.CALLOUT_WAITS["descend"]), then the burn's
                                key once the place is that close ahead along the ground (Descent.burn_at_m):
                                Warm Ground's "W  To 25%", Red Dust's "Z  Full power"
    burning                     the burn's key, drawn pressed once the throttle is up to Descent.throttle,
                                while the touchdown mark is still past the place; "X  Engine off" from
                                tuning.DESCENT_X_LEAD_S before the mark reaches it (a person's reaction; on
                                Mars Descent.aim_past_m past it, as the canopy and the brake shorten the
                                rest), or at once for a burn begun far too early (tuning.DESCENT_EARLY) or
                                past the place
    coming down                 "C  Parachute" while a chute is still packed on a world with air (Red Dust:
                                it opens by itself in the air), else "Gently down"
    near the ground             below Descent.land_below_m: W while it would come down too fast, S while it
                                would stop above the ground or hover, X at the ground with the engine on
                                (landing_key), else "Gently down"

One rule throughout (docs/DECISIONS.md, entry 47): a key on a plate means
press it now, and drawn pressed it means it is at work. Everything is read from
the World each frame; nothing is remembered.

    plan(obj, sites)              (the Site, the tuning.Descent) for a descent's landing step, else None
    phase(obj, world, sites)      "orbit", "burn", "down" or "landing" (None: not a descent, or not flying)
    key_now(obj, world, sites)    the text.CALLOUTS key due now, or None while it waits
    pressed(obj, world, sites)    the burn's key at work
    wait_label(obj, world, sites) what the plate says while no key is due
"""
from __future__ import annotations

import math

from game.content.story import steps, text, tuning
from game.sim import prediction
from game.sim.orbit import wrap_angle

ENGINE_OFF = "engine_off"            # text.CALLOUTS: "X  Engine off"
CHUTE = "chute"                      # "C  Parachute"
SOFTER, SLOWER = "softer", "slower"  # "W  A touch more", "S  Less throttle"
WAIT_BURN, WAIT_DOWN = "descend", "land"     # text.CALLOUT_WAITS: before the burn, and on the way down
LEAD_SAMPLES = 64                    # the touchdown mark ahead of time (mark_past): samples of its predicted path


def plan(obj, sites):
    """(the Site, its tuning.Descent) for a landing step of a descent in tuning.DESCENTS whose place is in
    `sites` (the story's), else None."""
    d = getattr(tuning, "DESCENTS", {}).get(getattr(obj, "quest", None))
    if d is None or sites is None or getattr(obj, "kind", None) != "land_near" or not getattr(obj, "site", None):
        return None
    site = sites.get(obj.site)
    return None if site is None else (site, d)


def ahead_m(world, site_angle: float) -> float:
    """Metres along the ground from under the rocket to the place, the way it is going round (negative:
    behind it)."""
    v = world.vessel
    way = 1.0 if v.tangential_speed() >= 0.0 else -1.0
    return wrap_angle(site_angle - v.up_angle()) * v.body.radius * way


def mark_past(world, site_angle: float, lead_s: float = 0.0) -> float | None:
    """Metres the touchdown mark lies past the place, the way the rocket is going (negative: short of it),
    or None while the path meets no ground. With `lead_s`, where the mark will be that many seconds on at
    the thrust now (the engine pushing along the nose).

    The mark is measured from under the rocket, the way it is going, and the place as ahead_m. A mark more
    than a quarter of the way round behind the rocket is ahead of it, most of the way round (the first
    moment of a gentle burn meets the ground about half-way round): far past the place, never "short of
    it" by wrapping round the back. Only a mark just behind (the burn has turned the rocket back) is short."""
    v = world.vessel
    body = v.body
    if lead_s > 0.0 and v.thrust_now > 0.0 and v.mass > 0.0:
        x, y, vx, vy = world.state()
        a = v.thrust_now / v.mass
        ax, ay = a * math.cos(v.angle), a * math.sin(v.angle)
        state = (x + vx * lead_s, y + vy * lead_s, vx + ax * lead_s, vy + ay * lead_s)
        patches = prediction.predict(world.system, body, state, world.time, 1, LEAD_SAMPLES)
    else:
        patches = world.predict()
    way = 1.0 if v.tangential_speed() >= 0.0 else -1.0
    for patch in patches:
        if patch.body_id == body.id and patch.end == "impact" and patch.end_point is not None:
            angle = math.atan2(patch.end_point[1], patch.end_point[0])
            mark = wrap_angle(angle - v.up_angle()) * way
            if mark < -0.5 * math.pi:
                mark += 2.0 * math.pi
            return mark * body.radius - ahead_m(world, site_angle)
    return None


def _flying(world, site) -> bool:
    v = world.vessel
    return not (v.destroyed or v.landed or v.body.id != site.body)


def phase(obj, world, sites) -> str | None:
    """Where a descent is: "orbit" (the engine off, the low point still clear), "burn" (the engine on,
    above the land height), "down" (the engine off and coming down, above it) or "landing" (below it).
    None when `obj` is not a descent's landing step or the rocket is not flying there."""
    found = plan(obj, sites)
    if found is None or not _flying(world, found[0]):
        return None
    v = world.vessel
    if v.altitude() < found[1].land_below_m:
        return "landing"
    if v.input_throttle > 0.0:
        return "burn"
    return "down" if steps.low_point_dips(world) else "orbit"


def _chute(world) -> str | None:
    """C while a chute is still packed on a world with air (above the air it arms, and opens by itself)."""
    body = world.vessel.body
    return CHUTE if world.chute_state() == "packed" and body.atmosphere_density0 > 0.0 else None


def braking(world) -> float:
    """The rocket's push upward now, less its weight (m/s^2; positive: a fall is slowing). Read from what it
    feels (the engine, the canopy and the air together: Vessel.felt_acceleration), along straight up."""
    v = world.vessel
    fwd, left = v.felt_acceleration()
    ca, sa = math.cos(v.angle), math.sin(v.angle)
    ax, ay = fwd * ca - left * sa, fwd * sa + left * ca
    r2 = v.x * v.x + v.y * v.y
    r = math.sqrt(r2)
    return (ax * v.x + ay * v.y) / r - v.body.mu / r2 if r > 0.0 else 0.0


def landing_key(world, max_speed: float) -> str | None:
    """Near the ground, the throttle key due, or None ("Gently down"). Judged from where the fall will be
    tuning.DESCENT_LOOK_S on at the push now (braking), so a key comes while there is still time to act on
    it, and in fall speeds, which change slowly, so a key let go of a moment late does not call for the
    other at once (2026-12-04 review: raw speed bands made a pilot who follows the plate climb and fall
    again, and hover just above the ground under "Gently down"):

        X  the engine on, touching or within DESCENT_GROUND_M of the ground, and a drop from here (the engine
           off) comes down no faster than DESCENT_FALL_HIGH of `max_speed`: it settles, never hovers there
           (and a bounce keeps one key, not a flicker)
        S  climbing on the engine; or a moment on it will fall slower than DESCENT_FALL_LOW of `max_speed`
           while the engine holds it up (its push no more than DESCENT_HOLD of its weight short): it is
           coming to a stop above the ground, or hovering
        W  it would meet the ground faster than DESCENT_FALL_HIGH of `max_speed` within the look-ahead, or a
           moment on it will be falling faster than a steady DESCENT_BRAKE could still bring down that softly

    Nothing with the tank dry. (The tutorial's landing under its canopy has its own: steps.landing_key.)"""
    v = world.vessel
    if v.destroyed or v.landed or v.fuel_fraction <= steps.FUEL_EMPTY:
        return None
    on = v.input_throttle > 0.0
    vs = v.vertical_speed()
    fall = -vs
    height = max(0.0, v.altitude())
    g = v.body.mu / (v.x * v.x + v.y * v.y)
    soft = max_speed * tuning.DESCENT_FALL_HIGH
    if on and (v.in_contact or height < tuning.DESCENT_GROUND_M) and \
            math.sqrt(max(0.0, fall) ** 2 + 2.0 * g * height) <= soft:
        return ENGINE_OFF                                 # down, or nearly: the engine off lets it settle
    if v.in_contact:
        return None
    if on and vs > tuning.CLIMB_MS:
        return SLOWER
    push = braking(world)
    look = tuning.DESCENT_LOOK_S
    later = fall - push * look                            # the fall a moment on, at the push now ...
    left = height - fall * look + 0.5 * push * look * look     # ... and the height then
    if left <= 0.0:                                       # the ground sooner: how fast it meets it
        if max(0.0, fall) ** 2 - 2.0 * push * height > soft * soft:
            return SOFTER
    elif later > math.sqrt(soft * soft + 2.0 * tuning.DESCENT_BRAKE * left):
        return SOFTER                                     # faster than a steady brake could still land softly
    if on and later < max_speed * tuning.DESCENT_FALL_LOW and push > -tuning.DESCENT_HOLD * g:
        return SLOWER                                     # slowing to a stop, or held up: it would hover or climb
    return None


def key_now(obj, world, sites) -> str | None:
    """The text.CALLOUTS key the descent's plate shows now (module docstring), or None while it waits."""
    p = phase(obj, world, sites)
    if p is None:
        return None
    site, d = plan(obj, sites)
    if p == "landing":
        return _chute(world) or landing_key(world, obj.max_speed)
    if p == "down":
        return _chute(world)
    if world.vessel.fuel_fraction <= steps.FUEL_EMPTY:
        return None                                       # the tank dry: no burn to ask for
    ahead = ahead_m(world, site.angle)
    if p == "orbit":
        return d.burn if 0.0 < ahead <= d.burn_at_m else None
    if ahead <= 0.0 or (not steps.low_point_dips(world) and ahead > tuning.DESCENT_EARLY * d.burn_at_m):
        return ENGINE_OFF                                 # past the place, or far too early: not this way
    past = mark_past(world, site.angle, tuning.DESCENT_X_LEAD_S)
    return d.burn if past is None or past > d.aim_past_m else ENGINE_OFF


def pressed(obj, world, sites) -> bool:
    """Is the burn's key at work: on its plate, with the throttle up to Descent.throttle?"""
    found = plan(obj, sites)
    if found is None:
        return False
    d = found[1]
    want = min(d.throttle, steps.FULL_THROTTLE)
    return key_now(obj, world, sites) == d.burn and world.vessel.input_throttle >= want - 1e-9


def wait_label(obj, world, sites) -> str:
    """What the plate says while no key is due: "Burn at 30 m out" in orbit, "Gently down" after."""
    found = plan(obj, sites)
    if found is not None and phase(obj, world, sites) == "orbit":
        return text.CALLOUT_WAITS[WAIT_BURN].format(burn=found[1].burn_at_m)
    return text.CALLOUT_WAITS[WAIT_DOWN]
