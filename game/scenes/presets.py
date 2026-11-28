"""Jump straight to a situation: the `--preset` flag.

Presets exist so every part of the game can be looked at (and screenshotted
by a script) without flying there first. Each one is a few lines that call the
sim's `place_*` helpers; add a new one by adding a function to `PRESETS`.

    pad      on the launch pad, ready to go (the default)
    ascent   the autopilot flies a gravity turn from the pad
    orbit    a low circular orbit of the home world
    moon     a low orbit of the near moon, lower stage already dropped
    landed   standing on the near moon; the landing wakes it (the hook)
    map      in orbit, zoomed out to show the moons' orbits
    crash    falling toward the pad with dry tanks: slow motion, then the flight report card
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from game.content import strings
from game.scenes import tuning
from game.sim.autopilot import GravityTurnAutopilot
from game.sim.events import SimEvent

if TYPE_CHECKING:
    from game.scenes.flight import FlightScene

PRESET_NAMES = ("pad", "ascent", "orbit", "moon", "landed", "map", "crash")


def default_design(preset: str) -> str:
    """The starter design a preset uses when --design is not given."""
    return tuning.PRESET_MOON_DESIGN if preset in ("moon", "landed") else "Starter"


def _drop_for_moon(scene: "FlightScene") -> int:
    """Lower stages to discard so a lander arrives at the moon as it would after a real flight."""
    return 1 if scene.world.vessel.stages_left > 0 else 0


def _pad(scene: "FlightScene") -> None:
    """Nothing to do: a new World starts on the pad."""


def _ascent(scene: "FlightScene") -> None:
    scene.autopilot = GravityTurnAutopilot(scene.world, tuning.PRESET_ORBIT_ALTITUDE)
    scene.hud.toast(strings.AUTOPILOT_ON, "info", 4.0)


def _orbit(scene: "FlightScene") -> None:
    scene.world.place_in_orbit(scene.world.system.home.id, tuning.PRESET_ORBIT_ALTITUDE)


def _moon(scene: "FlightScene") -> None:
    scene.world.place_in_orbit(tuning.PRESET_MOON_ID, tuning.PRESET_MOON_ALTITUDE, drop_stages=_drop_for_moon(scene))


def _landed(scene: "FlightScene") -> None:
    world = scene.world
    world.place_landed(tuning.PRESET_MOON_ID, tuning.PRESET_LANDED_ANGLE, drop_stages=_drop_for_moon(scene))
    # place_landed is silent, so tell the content layer by hand: the landing wakes the moon
    v = world.vessel
    scene.pending_events.append(SimEvent("landed", world.time, dict(
        body=v.body.id, angle=v.up_angle(), tilt_deg=0.0, upright=True, on_legs=v.has_legs(),
        on_pad=False, parts=len(v.design.parts))))


def _map(scene: "FlightScene") -> None:
    _orbit(scene)
    scene.cam.map_mode = True


def _crash(scene: "FlightScene") -> None:
    """An honest first flight, seen from its last seconds: tanks dry, coming down nose first."""
    world = scene.world
    home = world.system.home
    world.place_in_orbit(home.id, tuning.PRESET_CRASH_ALTITUDE, angle=world.system.pad_angle, fuel_fraction=0.0)
    v = world.vessel
    r = max(v.radius(), 1e-9)
    ux, uy = v.x / r, v.y / r
    v.vx, v.vy = -ux * tuning.PRESET_CRASH_SPEED, -uy * tuning.PRESET_CRASH_SPEED     # straight down
    v.angle = v.hold_angle = v.up_angle()
    world.invalidate_prediction()


PRESETS: dict[str, Callable[["FlightScene"], None]] = {
    "pad": _pad, "ascent": _ascent, "orbit": _orbit, "moon": _moon, "landed": _landed, "map": _map,
    "crash": _crash,
}


def apply(scene: "FlightScene", name: str) -> None:
    """Put the scene's world into the named situation. Unknown names fall back to the pad."""
    PRESETS.get(name, _pad)(scene)
    scene.settle()
