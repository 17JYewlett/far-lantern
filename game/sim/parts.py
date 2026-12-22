"""Rocket part catalogue (pure data).

FROZEN (other modules draw and lay these out): every part's `id`, `category`,
`width`, `height` and `mount`. The simulation owner may tune every other number.

Grid convention: one cell is config.CELL_M metres. A part occupies the cells
[gx, gx+width) x [gy, gy+height). +gy points toward the nose, gy=0 is the tail.

Tuned against these targets (measured numbers are in docs/PHYSICS.md and are
checked by tests/test_sim_tuning.py):
  * the "Starter" design reaches a stable low orbit of the home world with
    roughly 20-35 % of its fuel left when flown with a simple gravity turn
  * getting to orbit takes 35-60 s
  * the "Explorer" two-stage design can land on the nearest moon

How the numbers are used:
  * engines burn `thrust / exhaust_velocity` kg/s at full throttle
  * `drag_coefficient` multiplies the area of the part's top edge that faces
    the air (so a nose cone, at 0.35, shields the stack below it)
  * `fin_area` is side-on area: it pulls the centre of pressure toward the part
  * a part breaks when its corner meets the ground faster than
    `impact_tolerance`. Legs and engines take theirs from the landing rules in
    game/config.py, so "safe landing speed" means the same thing everywhere.
  * `chute_area` is the drag area (Cd times area, m^2) of an open canopy; the
    packed parachute is just a blunt cap (`drag_coefficient`). How it opens,
    tears and lands is in game/sim/parachute.py
  * `escape_thrust` / `escape_burn` are the escape motor: N for that many
    seconds, then the tower lets go (game/sim/escape.py)
"""
from __future__ import annotations

from dataclasses import dataclass

from game import config

# mount values
MOUNT_STACK = "stack"   # sits in the vertical stack
MOUNT_SIDE = "side"     # must have a part horizontally adjacent; drawn mirrored when flip=True


@dataclass(frozen=True)
class PartDef:
    id: str
    name: str
    category: str            # "command" | "tank" | "engine" | "structure" | "aero" | "utility"
    width: int               # cells
    height: int              # cells
    mount: str               # MOUNT_STACK | MOUNT_SIDE
    dry_mass: float          # kg
    description: str = ""
    fuel_capacity: float = 0.0       # kg of propellant held
    thrust: float = 0.0              # N at full throttle
    exhaust_velocity: float = 0.0    # m/s (toy specific impulse)
    throttleable: bool = True        # False = burns flat out once lit (boosters)
    gimbal_deg: float = 0.0          # engine steering authority
    reaction_torque: float = 0.0     # N*m of attitude control with no engine running
    drag_coefficient: float = 1.0    # relative; nose cones lower it for the stack below
    fin_area: float = 0.0            # m^2 of stabilising surface (moves centre of pressure)
    impact_tolerance: float = 6.0    # m/s before the part breaks
    is_leg: bool = False
    is_decoupler: bool = False
    is_command: bool = False
    chute_area: float = 0.0          # m^2 of drag area (Cd x A) when the canopy is fully open; 0 = not a parachute
    escape_thrust: float = 0.0       # N of the escape motor; 0 = not an escape tower
    escape_burn: float = 0.0         # seconds the escape motor burns before the tower lets go


CATALOG: dict[str, PartDef] = {
    p.id: p
    for p in (
        PartDef(
            id="pod", name="Lantern Pod", category="command", width=2, height=2, mount=MOUNT_STACK,
            dry_mass=300.0, reaction_torque=9000.0, impact_tolerance=12.0, is_command=True,
            description="Where the pilot rides. Has a small gyro for turning.",
        ),
        PartDef(
            id="nose", name="Nose Cone", category="aero", width=2, height=2, mount=MOUNT_STACK,
            dry_mass=40.0, drag_coefficient=0.35, impact_tolerance=6.0,
            description="Pointy. Cuts drag for everything below it.",
        ),
        PartDef(
            id="tank_s", name="Short Tank", category="tank", width=2, height=2, mount=MOUNT_STACK,
            dry_mass=80.0, fuel_capacity=720.0, impact_tolerance=8.0,
            description="A little fuel.",
        ),
        PartDef(
            id="tank_l", name="Tall Tank", category="tank", width=2, height=4, mount=MOUNT_STACK,
            dry_mass=150.0, fuel_capacity=1450.0, impact_tolerance=8.0,
            description="A lot of fuel.",
        ),
        PartDef(
            id="engine", name="Bell Engine", category="engine", width=2, height=2, mount=MOUNT_STACK,
            dry_mass=220.0, thrust=25000.0, exhaust_velocity=228.0, gimbal_deg=5.0,
            impact_tolerance=config.SAFE_LANDING_SPEED_NO_LEGS,
            description="The main engine. Needs open space below it.",
        ),
        PartDef(
            id="engine_s", name="Wick Engine", category="engine", width=2, height=1, mount=MOUNT_STACK,
            dry_mass=90.0, thrust=15000.0, exhaust_velocity=300.0, gimbal_deg=4.0,
            impact_tolerance=config.SAFE_LANDING_SPEED_NO_LEGS,
            description="Small, efficient, gentle. Good for landers.",
        ),
        PartDef(
            id="booster", name="Kindling Booster", category="engine", width=1, height=4, mount=MOUNT_SIDE,
            dry_mass=90.0, fuel_capacity=520.0, thrust=20000.0, exhaust_velocity=220.0,
            throttleable=False, drag_coefficient=0.5, impact_tolerance=5.0,
            description="Burns flat out once lit, then drops away on its own.",
        ),
        PartDef(
            id="decoupler", name="Ring Decoupler", category="structure", width=2, height=1, mount=MOUNT_STACK,
            dry_mass=30.0, is_decoupler=True, impact_tolerance=8.0,
            description="Press {key:stage} to let go of everything below it.",
        ),
        PartDef(
            id="girder", name="Girder", category="structure", width=2, height=1, mount=MOUNT_STACK,
            dry_mass=25.0, impact_tolerance=8.0,
            description="Just structure.",
        ),
        PartDef(
            id="fin", name="Fin", category="aero", width=1, height=2, mount=MOUNT_SIDE,
            dry_mass=15.0, fin_area=1.6, drag_coefficient=0.15, impact_tolerance=4.0,
            description="Put these low down to keep the pointy end forward.",
        ),
        PartDef(
            id="leg", name="Landing Leg", category="utility", width=1, height=2, mount=MOUNT_SIDE,
            dry_mass=25.0, drag_coefficient=0.4, impact_tolerance=config.SAFE_LANDING_SPEED, is_leg=True,
            description="Lets you touch down without breaking things.",
        ),
        # --- added for the stories (theme-agnostic: any rocket may carry them) --------------
        PartDef(
            id="parachute", name="Parachute", category="utility", width=2, height=1, mount=MOUNT_STACK,
            dry_mass=25.0, drag_coefficient=0.6, impact_tolerance=8.0, chute_area=270.0,
            description="Opens in the air and lowers you gently. Too fast and it tears.",
        ),
        PartDef(
            id="canister", name="Sample Canister", category="utility", width=2, height=1, mount=MOUNT_STACK,
            dry_mass=60.0, impact_tolerance=config.SAFE_LANDING_SPEED_CHUTE + 0.5,
            description="A cold little box for samples. Bring it home gently.",
        ),
        PartDef(
            id="escape_tower", name="Escape Tower", category="utility", width=2, height=2, mount=MOUNT_STACK,
            dry_mass=110.0, drag_coefficient=0.35, impact_tolerance=6.0,
            escape_thrust=10000.0, escape_burn=1.5,
            description="Sits on top of the pod. {key:escape_tower} pulls it clear of a rocket in trouble.",
        ),
    )
}

# Display order in the builder palette.
PALETTE_ORDER: tuple[str, ...] = (
    "pod", "nose", "tank_s", "tank_l", "engine", "engine_s",
    "booster", "decoupler", "girder", "fin", "leg",
    "parachute", "canister", "escape_tower",
)


def get(part_id: str) -> PartDef:
    return CATALOG[part_id]
