"""Per-frame camera state shared by the draw passes.

This is where world coordinates become pixels. The subtraction of the camera
position happens here, in Python floats / numpy float64, so that by the time a
number is handed to a shader as a 32-bit float it is already small (a pixel
offset from the screen centre) and precise.

"Target pixels" are pixels of the internal HDR scene target: origin at the
bottom-left, +y up (OpenGL convention), `scale` target pixels per window pixel.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

# Used when begin_frame is given no sun: light from the upper left.
DEFAULT_SUN_DIR = (-0.5145, 0.8575)


@dataclass
class FrameState:
    cam_x: float
    cam_y: float
    zoom: float                    # window pixels per metre
    scale: float                   # target pixels per window pixel (config.RENDER_SCALE)
    cos_r: float                   # camera rotation
    sin_r: float
    width: int                     # target size
    height: int
    ui_size: tuple[int, int]       # window size (UI pixels)
    time: float
    sun: tuple[float, float] | None

    @property
    def ppm(self) -> float:
        """Target pixels per metre."""
        return self.zoom * self.scale

    def to_px(self, wx: float, wy: float) -> tuple[float, float]:
        """Absolute world point -> target pixels."""
        dx, dy = wx - self.cam_x, wy - self.cam_y
        k = self.zoom * self.scale
        return (self.width * 0.5 + (dx * self.cos_r + dy * self.sin_r) * k,
                self.height * 0.5 + (-dx * self.sin_r + dy * self.cos_r) * k)

    def to_px_array(self, points: np.ndarray, origin: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
        """(N, 2) absolute world points (+ origin) -> (N, 2) float64 target pixels."""
        pts = np.asarray(points, dtype=np.float64)
        dx = pts[:, 0] + (origin[0] - self.cam_x)
        dy = pts[:, 1] + (origin[1] - self.cam_y)
        k = self.zoom * self.scale
        out = np.empty((len(pts), 2), dtype=np.float64)
        out[:, 0] = self.width * 0.5 + (dx * self.cos_r + dy * self.sin_r) * k
        out[:, 1] = self.height * 0.5 + (-dx * self.sin_r + dy * self.cos_r) * k
        return out

    def dir_to_px(self, vx: float, vy: float) -> tuple[float, float]:
        """World vector (metres) -> target pixel vector (rotation and zoom, no translation)."""
        k = self.zoom * self.scale
        return ((vx * self.cos_r + vy * self.sin_r) * k, (-vx * self.sin_r + vy * self.cos_r) * k)

    def ui_to_px(self, sx: float, sy: float) -> tuple[float, float]:
        """UI pixel (origin top-left, +y down) -> target pixels."""
        return (sx * self.scale, self.height - sy * self.scale)

    def sun_dir_from(self, wx: float, wy: float) -> tuple[float, float]:
        """Unit vector from a world point toward the sun (world orientation)."""
        if self.sun is None:
            return DEFAULT_SUN_DIR
        dx, dy = self.sun[0] - wx, self.sun[1] - wy
        length = math.hypot(dx, dy)
        if length < 1e-9:
            return DEFAULT_SUN_DIR
        return (dx / length, dy / length)
