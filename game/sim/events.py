"""What the simulation reports: `SimEvent`, the list of event kinds, and the warp reason lines.

The sim never calls into rendering, audio or content. It appends events and
the scenes and the content layer react. The data keys of every kind are listed
in docs/PHYSICS.md section 9.
"""
from __future__ import annotations

from dataclasses import dataclass, field

EVENT_KINDS = (
    "liftoff", "engine_on", "engine_off", "fuel_out", "staged", "booster_dropped",
    "atmo_exit", "atmo_enter", "orbit_reached", "soi_change", "touchdown",
    "landed", "crash", "part_destroyed", "tipped_over", "debris_impact",
    "warp_dropped",          # extra: rails warp let go by itself (see docs/PHYSICS.md)
    # parachutes, the escape tower and injected failures (data keys in EVENT_DATA below)
    "chute_armed", "chute_open", "chute_torn", "chute_spent",
    "escape_fired", "escape_jettisoned", "failure", "breakup",
)

# Data keys of the kinds added for parachutes, the escape tower and failures. Every event that
# happens at a place also carries x, y (metres, relative to the centre of `body`) and body.
EVENT_DATA = {
    "chute_armed": "part (gx, gy) of the parachute; it opens by itself on the way down once the air allows",
    "chute_open": "part, speed (m/s), q (Pa: dynamic pressure it opened against), auto (opened by itself), x, y, body",
    "chute_torn": "part, speed, q, safe_speed (m/s it could have opened at in this air), x, y, body",
    "chute_spent": "part, x, y, body: the canopy collapsed for good when the vessel came to rest",
    "escape_fired": "part (the tower), thrust (N), burn (s), dropped_parts, dropped_mass (kg), speed, altitude, x, y, body",
    "escape_jettisoned": "part (the tower), speed, altitude, x, y, body: the motor is spent and the tower falls away",
    "failure": "failure ('joint_leak'), part_id, part (gx, gy), breakup_in (s), x, y, body",
    "breakup": "failure, part_id, on_vessel (True: the rocket itself came apart; a 'crash' with cause 'breakup' "
               "follows), pieces, x, y, body",
}


@dataclass
class SimEvent:
    """Something that happened in the sim. `data` keys per kind are listed in docs/PHYSICS.md."""

    kind: str
    time: float
    data: dict = field(default_factory=dict)


# Short player-readable lines. The reason *codes* (the keys) are stable; the content layer may
# map them to its own wording.
WARP_REFUSALS = {
    "engine": "Cut the engine to warp faster.",
    "contact": "Not while touching the ground.",
    "atmosphere": "Too deep in the air to warp faster.",
    "ground": "Too close to the ground to warp faster.",
    "soi_exit": "About to leave this world's pull.",
    "soi_enter": "About to arrive at a new world.",
    "destroyed": "There is nothing left to warp.",
    "range": "No such warp level.",
    "motor": "Not while the escape motor or a leak is pushing.",
}
WARP_DROPS = {
    "engine": "Engine lit: back to normal time.",
    "contact": "Touching the ground: back to normal time.",
    "atmosphere": "Reaching the air: back to normal time.",
    "ground": "Getting close to the ground: back to normal time.",
    "soi_exit": "Leaving this world's pull.",
    "soi_enter": "Arriving at a new world.",
    "destroyed": "",
    "motor": "Something is pushing: back to normal time.",
}
