"""Free flight's nudges: a line said once a flight when the player could use a key they may not know.

    CoastNudge   a long, safe coast at normal time: "The full stop key hurries time, the comma key slows it."

The warp keys are on the key strip, which folds away tuning.HINT_FOLD_SECONDS after liftoff, before most
first orbits; a trip to the Moon is about eleven minutes at normal time. So after
tuning.COAST_HINT_SECONDS of coasting at normal time where hurrying is safe, the flight says so, once
(strings.COAST_HINT, topic "coast"). Safe means an orbit, or a path that meets a moon (or leaves a world
with a meeting ahead). Never a coast up to a high point: warp does not stop there (game/sim/warp.py), and a
beginner who hurried would sail past the burn. A pilot who has already hurried time this flight is not told.

Free flight only, with the key hints on, as the cold open's call-out (K hides them; F1 still works): no
story director (a story's own words teach faster time; "coast" is not in STORY_TOASTS either), no flight
card. A restart re-arms it (`reset`).

Pure: no pygame. The scene passes its `say` (flight_effects.say) in, so the rule is tested with a stub.
"""
from __future__ import annotations

from typing import Any, Callable

from game.content import strings
from game.scenes import tuning

TOPIC = "coast"


def coast_is_safe(world) -> bool:
    """Is the vessel on a path that faster time cannot spoil? In orbit, on a path whose first arc meets a moon,
    or leaving a world with a meeting ahead. Never suborbital (a burn is due at the top)."""
    situation = world.situation()
    if situation == "orbiting":
        return True
    if situation not in ("suborbital", "escaping"):
        return False
    patches = world.predict()
    if not patches:
        return False
    if patches[0].end == "encounter":
        return True
    return situation == "escaping" and any(p.end == "encounter" for p in patches)


def coasting(scene: Any) -> bool:
    """Is this a free flight coasting at normal time, engine off, with nothing else on screen to read?"""
    world = scene.world
    v = world.vessel
    report = getattr(scene, "report", None)
    return (scene.director is None and bool(getattr(scene, "hints_on", True))
            and not v.landed and not v.destroyed
            and v.input_throttle <= 0.0 and v.thrust_now <= 0.0
            and world.warp_index == 0 and not getattr(report, "busy", False))


class CoastNudge:
    """Counts the seconds of a safe coast at normal time; says COAST_HINT once a flight."""

    def __init__(self) -> None:
        self.coasted = 0.0
        self.said = False

    def reset(self) -> None:
        """A new flight (a restart): it may be said again."""
        self.coasted = 0.0
        self.said = False

    def update(self, scene: Any, dt: float, say: Callable[..., None]) -> bool:
        """Advance by dt real seconds. Returns True on the frame the line is said (through `say`, which is
        flight_effects.say: it fills the key words for the device in use)."""
        if self.said:
            return False
        if scene.world.warp_index > 0:
            self.said = True                # the pilot has found faster time already: nothing to say
            return False
        if not (coasting(scene) and coast_is_safe(scene.world)):
            self.coasted = 0.0
            return False
        self.coasted += dt
        if self.coasted < tuning.COAST_HINT_SECONDS:
            return False
        self.said = True
        say(scene, TOPIC, strings.COAST_HINT, "info", tuning.COAST_HINT_TOAST_S)
        return True
