"""The simulation: bodies, orbits, vessels, the world. Pure Python, no pygame.

Quick start:

    from game.sim import World, generate_system, starter_designs
    world = World(generate_system(), starter_designs()["Starter"])
    world.vessel.input_throttle = 1.0
    world.step(1 / 60)
    for event in world.drain_events(): ...

The model is explained in docs/PHYSICS.md; the frozen interface is in
docs/ARCHITECTURE.md section 4.1.

Added for the stories (theme-free): parachutes, the escape tower and injected
failures on `World` (features.py, parachute.py, escape.py, failure.py), named
solar systems (`generate_system(seed, system="red_dust")`), the world clock
(clock.py) and the mission rockets (missions.py).

Added for the "Land on Mars" goal: flights between planets (interplanetary.py).
"""
from . import clock
from .autopilot import GravityTurnAutopilot, LandingAutopilot, TransferAutopilot
from .bodies import Body, SolarSystem
from .interplanetary import PlanetTransferAutopilot, fly_interplanetary, plan_departure
from .design import DesignStats, PlacedPart, RocketDesign, starter_designs
from .missions import MISSION_STARTS, mission_designs, mission_world
from .orbit import Orbit
from .parachute import Canopy
from .prediction import TrajectoryPatch
from .system_gen import SYSTEMS, generate_system
from .vessel import Plume, Vessel
from .world import EVENT_KINDS, Debris, SimEvent, World

__all__ = [
    "Body", "SolarSystem", "generate_system", "SYSTEMS", "clock",
    "PlacedPart", "RocketDesign", "DesignStats", "starter_designs",
    "mission_designs", "mission_world", "MISSION_STARTS",
    "Vessel", "Plume", "Canopy", "World", "SimEvent", "TrajectoryPatch", "Debris", "EVENT_KINDS",
    "Orbit", "GravityTurnAutopilot", "LandingAutopilot", "TransferAutopilot",
    "PlanetTransferAutopilot", "fly_interplanetary", "plan_departure",
]
