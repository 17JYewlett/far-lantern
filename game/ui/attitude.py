"""The attitude roundel: which way the nose points, and which way we are going.

A small roundel decal in the bottom strip, local "up" at the top. On it:

* the face: paper sky over a sprue-green ground, a 1 px horizon, ticks at the
  quarters on the cobalt ring;
* the rocket in one ink, tilted like the real one (baked at
  ``style.HUD_DIAL_STEPS`` rotations, at logical size, then scaled by K);
* a solid cobalt dot just inside the ring: prograde (the way the vessel is
  moving, which exists now); a hollow ring opposite it: retrograde.

Angles are radians from local up, counter-clockwise positive (see
``game/ui/state.py``). Pixel art on the kit's grid: no antialiasing.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pygame

from game.ui import kit, style
from game.ui.draw import blank, disc_mask, paint, poly_mask, ring_mask, upscale

TAU = math.tau

# The rocket glyph, nose up, in logical pixels about its centre (screen +y is down).
_BODY = [(-3.0, -4.0), (3.0, -4.0), (3.0, 6.0), (-3.0, 6.0)]
_NOSE = [(0.0, -11.0), (1.5, -8.5), (3.0, -4.0), (-3.0, -4.0), (-1.5, -8.5)]
_FINS = ([(-3.0, 1.0), (-6.5, 6.0), (-6.5, 8.5), (-3.0, 6.0)], [(3.0, 1.0), (3.0, 6.0), (6.5, 8.5), (6.5, 6.0)])
_NOZZLE = [(-2.0, 6.0), (2.0, 6.0), (2.5, 8.0), (-2.5, 8.0)]
_GLYPH = 27                    # the baked glyph's square size (odd: one centre pixel)


def _rotate(pts, a: float, c: float):
    """Rotate glyph points by heading a (counter-clockwise on screen) about the canvas centre c."""
    ca, sa = math.cos(a), math.sin(a)
    return [(c + x * ca + y * sa, c - x * sa + y * ca) for x, y in pts]


@lru_cache(maxsize=4 * 128)
def _rocket(step: int, k: int) -> pygame.Surface:
    n = style.HUD_DIAL_STEPS
    a = (step % n) * TAU / n
    c = _GLYPH / 2.0
    s = blank(_GLYPH, _GLYPH)
    ink = kit.role("ink")
    for shape in (_BODY, _NOSE, _NOZZLE, *_FINS):
        paint(s, poly_mask(_GLYPH, _GLYPH, _rotate(shape, a, c)), ink)
    for px, py in ((-0.5, -1.5), (0.5, -1.5), (-0.5, -0.5), (0.5, -0.5)):   # the porthole: paper pixels
        wx, wy = _rotate([(px, py)], a, c)[0]
        s.set_at((int(wx), int(wy)), kit.role("paper"))
    return upscale(s, k)


@lru_cache(maxsize=8)
def _face(d: int, k: int) -> pygame.Surface:
    s = blank(d, d)
    paint(s, disc_mask(d), kit.role("ink_deep"))
    paint(s, disc_mask(d - 2), kit.role("roundel"), 1, 1)
    inner = d - 6
    face = disc_mask(inner)
    sky = face.copy()
    sky[inner // 2:, :] = False
    paint(s, face, kit.role("sprue_light"), 3, 3)
    paint(s, sky, kit.role("paper"), 3, 3)
    row = 3 + inner // 2
    cols = np.nonzero(face[inner // 2])[0]
    s.fill(kit.role("ink_soft"), (3 + int(cols[0]), row, int(cols[-1] - cols[0] + 1), 1))
    mid = d // 2
    paper = kit.role("paper")
    for x, y in ((mid, 1), (mid, d - 2), (1, mid), (d - 2, mid)):     # quarter ticks on the ring
        s.set_at((x, y), paper)
    s.set_at((mid, 2), paper)
    return upscale(s, k)


@lru_cache(maxsize=8)
def _marker(hollow: bool, k: int) -> pygame.Surface:
    if hollow:
        s = blank(5, 5)
        paint(s, ring_mask(5), kit.role("roundel"))
        return upscale(s, k)
    s = blank(3, 3)
    s.fill(kit.role("roundel"))
    return upscale(s, k)


class AttitudeRing:
    """Draws the attitude roundel for one K. The face is ``face()``; ``draw`` adds the moving parts."""

    def __init__(self, k: int, diameter: int = style.HUD_DIAL_D) -> None:
        self.k = int(k)
        self.d = int(diameter)
        self.radius = (self.d - 6) // 2 - 2         # where the prograde markers ride, inside the ring

    def face(self) -> pygame.Surface:
        """The static dial, K-scaled (d * K square)."""
        return _face(self.d, self.k)

    def draw(self, surface: pygame.Surface, x: int, y: int, heading: float | None,
             prograde: float | None, face: bool = True) -> None:
        """Draw the dial with its top-left at logical (x, y)."""
        k = self.k
        if face:
            surface.blit(_face(self.d, k), (x * k, y * k))
        n = style.HUD_DIAL_STEPS
        step = int(round((heading or 0.0) / TAU * n)) % n
        c = x + self.d // 2
        cy = y + self.d // 2
        surface.blit(_rocket(step, k), ((c - _GLYPH // 2) * k, (cy - _GLYPH // 2) * k))
        if prograde is not None and math.isfinite(prograde):
            r = self.radius
            px, py = -math.sin(prograde) * r, -math.cos(prograde) * r
            pro, retro = _marker(False, k), _marker(True, k)
            surface.blit(pro, ((c + int(round(px)) - 1) * k, (cy + int(round(py)) - 1) * k))
            surface.blit(retro, ((c - int(round(px)) - 2) * k, (cy - int(round(py)) - 2) * k))


def clear_caches() -> None:
    for fn in (_rocket, _face, _marker):
        fn.cache_clear()
