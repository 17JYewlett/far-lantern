"""Cosmetic description of a celestial body.

This is the ONLY thing the simulation and the renderer share about how a world
looks. The sim's system generator fills it in (via make_visual); the renderer
turns it into shader uniforms. The simulation never reads these values, so
changing the art direction can never change the physics.

Colours are linear RGB in 0..1 (values above 1 are allowed for emissive / stars
and feed the bloom pass).

Contract: fields may be ADDED (with defaults) by the render module. Existing
field names and meanings are frozen.
"""
from __future__ import annotations

import colorsys
import random
from dataclasses import dataclass, replace

RGB = tuple[float, float, float]

VISUAL_KINDS = ("star", "terra", "desert", "ice", "lava", "gas", "moon", "dark", "mars", "jupiter")
# (new kinds go on the end: a kind's place in this tuple seeds its looks)


@dataclass
class BodyVisual:
    kind: str = "terra"
    seed: float = 0.0

    # Surface colour ramp, lowest elevation to highest.
    color_deep: RGB = (0.03, 0.10, 0.25)
    color_low: RGB = (0.10, 0.35, 0.20)
    color_high: RGB = (0.45, 0.40, 0.28)
    color_peak: RGB = (0.95, 0.95, 1.00)

    sea_level: float = 0.0          # 0..1: fraction of the height range drawn as flat "sea" (0 = none)
    roughness: float = 0.5          # 0..1: contrast of the surface noise
    feature_scale: float = 1.0      # larger = bigger continents / broader bands
    banding: float = 0.0            # 0..1: gas-giant latitude bands
    craters: float = 0.0            # 0..1: crater density

    cloud_cover: float = 0.0        # 0..1
    cloud_color: RGB = (1.0, 1.0, 1.0)

    atmosphere_color: RGB = (0.40, 0.62, 1.00)
    atmosphere_density: float = 0.0  # 0 = airless; visual strength of halo and sky
    atmosphere_height: float = 0.0   # metres above the base radius where the halo has faded out

    emissive_color: RGB = (0.0, 0.0, 0.0)   # lava, night-side lights, bioluminescence, star surface
    emissive_strength: float = 0.0          # HDR multiplier

    ring_inner: float = 0.0         # in body radii; 0 = no ring
    ring_outer: float = 0.0
    ring_color: RGB = (0.8, 0.75, 0.65)

    # Runtime state driven by the content layer (the "worlds wake up" idea).
    # 0 = dormant (desaturated, dim, no lights), 1 = fully alive.
    awaken: float = 1.0

    # --- added by the render module (cosmetic only; defaults keep older data working) ---
    color_soil: RGB = (0.30, 0.21, 0.14)    # the cut earth shown under the surface in close-ups
    emissive_style: int = 0                 # 0 = night lights on land, 1 = molten seas and cracks, 2 = glowing veins
    ring_tilt: float = -0.32                # radians: direction of the ring's long axis on screen
    ring_squash: float = 0.30               # 0..1: how edge-on the ring is seen (1 = a full circle)


def _hsv(h: float, s: float, v: float) -> RGB:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, v))
    return (r, g, b)


def make_visual(kind: str, seed: int, atmosphere_height: float = 0.0) -> BodyVisual:
    """Deterministic visual for a body of the given kind.

    kind is one of VISUAL_KINDS. The same (kind, seed) always gives the same look.
    atmosphere_height is in metres and should match the sim's atmosphere height.
    """
    if kind not in VISUAL_KINDS:
        raise ValueError(f"unknown visual kind {kind!r}; expected one of {VISUAL_KINDS}")
    # VISUAL_KINDS.index is stable across runs (str hash() is salted per process).
    rng = random.Random(VISUAL_KINDS.index(kind) * 7919 + seed * 104729 + 1)
    j = lambda amount: (rng.random() - 0.5) * 2.0 * amount  # noqa: E731
    base = BodyVisual(kind=kind, seed=rng.random() * 1000.0)

    if kind == "star":
        return replace(
            base,
            color_deep=(1.0, 0.50, 0.14), color_low=(1.0, 0.70, 0.28),
            color_high=(1.0, 0.86, 0.56), color_peak=(1.0, 0.97, 0.86),
            roughness=0.6, feature_scale=1.6,
            atmosphere_color=(1.0, 0.66, 0.32), atmosphere_density=1.0,
            atmosphere_height=atmosphere_height,
            emissive_color=(1.0, 0.78, 0.46), emissive_strength=6.0,
        )
    if kind == "terra":
        h = 0.30 + j(0.04)
        return replace(
            base,
            color_deep=_hsv(0.61 + j(0.02), 0.88, 0.36), color_low=_hsv(h, 0.66, 0.44),
            color_high=_hsv(0.10 + j(0.02), 0.50, 0.46), color_peak=(0.94, 0.96, 1.0),
            color_soil=(0.36, 0.21, 0.11),
            sea_level=0.50 + j(0.06), roughness=0.55, feature_scale=1.2,
            cloud_cover=0.45 + j(0.1), cloud_color=(1.0, 0.98, 0.95),
            atmosphere_color=(0.36, 0.62, 1.0), atmosphere_density=1.0,
            atmosphere_height=atmosphere_height,
            emissive_color=(1.0, 0.74, 0.38), emissive_strength=1.2, emissive_style=0,
        )
    if kind == "desert":
        h = 0.065 + j(0.02)
        return replace(
            base,
            color_deep=_hsv(h - 0.03, 0.72, 0.30), color_low=_hsv(h, 0.62, 0.58),
            color_high=_hsv(h + 0.03, 0.46, 0.78), color_peak=_hsv(h + 0.05, 0.20, 0.94),
            color_soil=(0.44, 0.22, 0.10),
            roughness=0.75, feature_scale=1.5, banding=0.16, craters=0.15,   # a little banding reads as dune fields
            cloud_cover=0.07, cloud_color=(1.0, 0.88, 0.74),
            atmosphere_color=(1.0, 0.64, 0.40), atmosphere_density=0.5,
            atmosphere_height=atmosphere_height,
        )
    if kind == "ice":
        h = 0.56 + j(0.03)
        return replace(
            base,
            color_deep=_hsv(h + 0.03, 0.62, 0.46), color_low=_hsv(h, 0.32, 0.78),
            color_high=_hsv(h - 0.02, 0.11, 0.93), color_peak=(1.0, 1.0, 1.0),
            color_soil=(0.34, 0.50, 0.62),
            roughness=0.45, feature_scale=1.0, craters=0.1,
            cloud_cover=0.18,
            atmosphere_color=(0.62, 0.86, 1.0), atmosphere_density=0.35,
            atmosphere_height=atmosphere_height,
            emissive_color=(0.35, 0.95, 1.0), emissive_strength=0.8, emissive_style=2,
        )
    if kind == "lava":
        return replace(
            base,
            color_deep=(0.55, 0.13, 0.03), color_low=(0.13, 0.055, 0.05),
            color_high=(0.085, 0.075, 0.085), color_peak=(0.25, 0.21, 0.21),
            color_soil=(0.10, 0.07, 0.07),
            sea_level=0.40 + j(0.04), roughness=0.85, feature_scale=0.9, craters=0.2,
            atmosphere_color=(1.0, 0.40, 0.20), atmosphere_density=0.4,
            atmosphere_height=atmosphere_height,
            emissive_color=(1.0, 0.36, 0.06), emissive_strength=3.0, emissive_style=1,
        )
    if kind == "gas":
        h = rng.choice((0.08, 0.52, 0.78, 0.93)) + j(0.03)
        return replace(
            base,
            color_deep=_hsv(h, 0.62, 0.36), color_low=_hsv(h + 0.03, 0.48, 0.64),
            color_high=_hsv(h + 0.07, 0.30, 0.86), color_peak=_hsv(h + 0.10, 0.12, 0.98),
            roughness=0.5, feature_scale=2.0, banding=0.9,
            atmosphere_color=_hsv(h + 0.05, 0.45, 1.0), atmosphere_density=0.9,
            atmosphere_height=atmosphere_height,
            ring_inner=1.45, ring_outer=2.15 + j(0.2), ring_color=_hsv(h + 0.08, 0.22, 0.88),
        )
    if kind == "moon":
        v = 0.42 + j(0.07)
        t = j(0.03)
        return replace(
            base,
            color_deep=(v * 0.36, v * 0.36 + t, v * 0.42), color_low=(v * 0.66, v * 0.65 + t, v * 0.68),
            color_high=(v * 0.94, v * 0.94 + t, v * 0.93), color_peak=(v * 1.25, v * 1.25, v * 1.22),
            color_soil=(v * 0.56, v * 0.54, v * 0.56),
            roughness=0.6, feature_scale=0.8, craters=0.8,
            # warm veins on the night side, unlit while the moon sleeps: the content layer raises
            # emissive_strength when it wakes (game/content/tuning.py, AWAKEN_EMISSIVE)
            emissive_color=(1.0, 0.80, 0.48), emissive_strength=0.0, emissive_style=2,
        )
    if kind == "mars":
        # Red Dust's Mars: rust plains, darker basalt lowlands, pale dust on the heights, a thin
        # butterscotch sky. No lights, no sea; a little banding reads as wind-streaked dust.
        r = j(0.02)
        return replace(
            base,
            color_deep=(0.16 + r, 0.055, 0.035), color_low=(0.46 + r, 0.15, 0.065),
            color_high=(0.70 + r, 0.33, 0.15), color_peak=(0.93, 0.80, 0.68),
            color_soil=(0.34, 0.12, 0.055),
            roughness=0.7, feature_scale=1.35, banding=0.10, craters=0.45,
            cloud_cover=0.05, cloud_color=(1.0, 0.78, 0.58),
            atmosphere_color=(1.0, 0.58, 0.36), atmosphere_density=0.45,
            atmosphere_height=atmosphere_height,
        )
    if kind == "jupiter":
        # the Solar System's Jupiter: cream zones and tan-brown belts with a rusty tint, and no bright
        # ring (that is the plain "gas" giant's, whose colours are left to chance)
        t = j(0.015)
        return replace(
            base,
            color_deep=(0.40 + t, 0.22, 0.12), color_low=(0.68 + t, 0.47, 0.30),
            color_high=(0.88, 0.78 + t, 0.62), color_peak=(0.98, 0.95, 0.88),
            roughness=0.5, feature_scale=2.0, banding=1.0,
            atmosphere_color=(1.0, 0.84, 0.64), atmosphere_density=0.9,
            atmosphere_height=atmosphere_height,
        )
    # "dark": an unlit, nearly invisible world. It shows mainly by hiding stars.
    # Raise emissive_strength (the content layer does, on awakening) and violet veins appear.
    return replace(
        base,
        color_deep=(0.004, 0.004, 0.006), color_low=(0.008, 0.008, 0.012),
        color_high=(0.012, 0.012, 0.018), color_peak=(0.02, 0.02, 0.03),
        color_soil=(0.02, 0.02, 0.035),
        roughness=0.3, craters=0.4,
        emissive_color=(0.55, 0.35, 1.0), emissive_strength=0.0, emissive_style=2,
    )
