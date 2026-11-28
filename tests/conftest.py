"""Shared pytest setup: make `game` importable from any working directory, plus a few sim fixtures."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def system():
    """One generated solar system for tests that only read it."""
    from game.sim import generate_system
    return generate_system()


@pytest.fixture
def designs():
    """Fresh copies of the starter designs."""
    from game.sim import starter_designs
    return starter_designs()


@pytest.fixture
def make_world():
    """Factory: make_world("Starter") gives a new World (own system, own vessel) on the pad."""
    from game.sim import World, generate_system, starter_designs

    def _make(name: str = "Starter", design=None, seed: int | None = None):
        system = generate_system() if seed is None else generate_system(seed)
        return World(system, design if design is not None else starter_designs()[name])

    return _make
