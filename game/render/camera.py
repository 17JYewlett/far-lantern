"""The 2D camera: a world point, a zoom and a rotation.

Everything here is plain Python floats (doubles). The renderer subtracts the
camera position from world positions in double precision before any value is
handed to the GPU as a 32-bit float, which is why a rocket 100 km from the
origin does not jitter.

Conventions (see docs/ARCHITECTURE.md):
  * world +y is up, angles are counter-clockwise from +x
  * screen pixels have their origin at the top-left, +y down
  * rotation = 0 means world +y is screen-up; rotation = r means the world
    direction at angle (r + pi/2) is screen-up
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config


@dataclass
class Camera:
    x: float = 0.0                 # world point at the screen centre
    y: float = 0.0
    zoom: float = 1.0              # pixels per metre
    rotation: float = 0.0          # 0 = world +y is screen-up
    size: tuple[int, int] = config.WINDOW_SIZE

    def set_up_direction(self, world_angle: float) -> None:
        """Rotate the view so the world direction at `world_angle` points up on screen.

        Pass `vessel.up_angle()` to keep the ground under the rocket level.
        """
        self.rotation = world_angle - math.pi * 0.5

    def basis(self) -> tuple[float, float, float, float]:
        """(right_x, right_y, up_x, up_y): the world directions of screen-right and screen-up."""
        c, s = math.cos(self.rotation), math.sin(self.rotation)
        return (c, s, -s, c)

    def world_to_screen(self, wx: float, wy: float) -> tuple[float, float]:
        """World metres -> screen pixels (origin top-left, +y down)."""
        c, s = math.cos(self.rotation), math.sin(self.rotation)
        dx, dy = wx - self.x, wy - self.y
        rx = dx * c + dy * s
        ry = -dx * s + dy * c
        return (self.size[0] * 0.5 + rx * self.zoom, self.size[1] * 0.5 - ry * self.zoom)

    def screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        """Screen pixels -> world metres. Inverse of world_to_screen."""
        c, s = math.cos(self.rotation), math.sin(self.rotation)
        rx = (sx - self.size[0] * 0.5) / self.zoom
        ry = (self.size[1] * 0.5 - sy) / self.zoom
        return (self.x + rx * c - ry * s, self.y + rx * s + ry * c)

    # --- extra helpers (not part of the frozen interface) ---------------------
    def visible_radius(self) -> float:
        """Radius in metres of the circle around the camera that covers the whole screen."""
        return 0.5 * math.hypot(self.size[0], self.size[1]) / max(self.zoom, 1e-12)

    def fit(self, radius_m: float, margin: float = 1.15) -> None:
        """Set the zoom so a circle of `radius_m` metres around the camera point fits on screen."""
        self.zoom = min(self.size) * 0.5 / max(radius_m * margin, 1e-9)
