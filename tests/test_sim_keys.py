"""The flight keys for the new parts (C parachute, E escape tower): no clashes, and what they ask the World."""
from __future__ import annotations

from types import SimpleNamespace

import pygame

from game.content import strings
from game.scenes import flight_controls
from game.scenes.flight_controls import FlightControls
from game.sim import World, generate_system
from game.sim.missions import mission_designs


class Said:
    def __init__(self) -> None:
        self.toasts: list[tuple[str, str]] = []
        self.sounds: list[str] = []

    def toast(self, text: str, kind: str = "info", seconds: float = 3.0) -> None:
        self.toasts.append((text, kind))

    def play(self, name: str, *args) -> None:
        self.sounds.append(name)


def stub(design_id: str = "long_lantern"):
    said = Said()
    world = World(generate_system(), mission_designs()[design_id])
    scene = SimpleNamespace(world=world, hud=said, audio=said, throttle=1.0, take_over=lambda: None)
    return scene, said


def test_no_flight_key_is_bound_twice_and_the_app_keys_are_left_alone():
    bound = [name for name in dir(flight_controls) if name.isupper() and isinstance(getattr(flight_controls, name), tuple)
             and name != "PILOT_KEYS" and all(isinstance(k, int) for k in getattr(flight_controls, name))]
    seen: dict[int, str] = {}
    for name in bound:
        for key in getattr(flight_controls, name):
            assert key not in seen, f"{pygame.key.name(key)} is bound to {seen.get(key)} and {name}"
            seen[key] = name
    assert flight_controls.DEPLOY_CHUTE == (pygame.K_c,) and flight_controls.FIRE_ESCAPE == (pygame.K_e,)
    for app_key in (pygame.K_ESCAPE, pygame.K_F3, pygame.K_F12):
        assert app_key not in seen
    assert set(flight_controls.DEPLOY_CHUTE + flight_controls.FIRE_ESCAPE) <= set(flight_controls.PILOT_KEYS)
    assert strings.HINT_CHUTE[0] == "C" and strings.HINT_ESCAPE[0] == "E"


def test_c_arms_the_parachute_on_the_pad_and_says_so():
    scene, said = stub("cold_soak")
    FlightControls(scene).key_down(pygame.K_c)
    assert scene.world.chute_state() == "armed"
    assert said.toasts == [(strings.CHUTE_RESULT["armed"], "info")] and said.sounds == ["click"]
    FlightControls(scene).key_down(pygame.K_c)
    assert scene.world.chute_state() == "armed"


def test_e_fires_the_escape_tower_once():
    scene, said = stub("long_lantern")
    controls = FlightControls(scene)
    controls.key_down(pygame.K_e)
    assert scene.world.escape_burning() and scene.throttle == 0.0
    assert said.toasts[-1] == (strings.ESCAPE_FIRED, "warn")
    controls.key_down(pygame.K_e)
    assert said.toasts[-1] == (strings.ESCAPE_NONE, "info") and said.sounds[-1] == "error"


def test_c_without_a_parachute_explains():
    scene, said = stub("long_lantern")
    scene.world = World(generate_system(), mission_designs()["long_lantern"])
    scene.world.vessel.design.parts = [p for p in scene.world.vessel.design.parts if p.part_id != "parachute"]
    scene.world.vessel.rebuild()
    FlightControls(scene).key_down(pygame.K_c)
    assert said.toasts == [(strings.CHUTE_RESULT["none"], "warn")]
