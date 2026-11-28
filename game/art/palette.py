"""Colour access for the part art.

Drawing code asks for a theme ROLE by name and gets a float sRGB triple. No
colour literal appears anywhere in game/art, so re-skinning the rockets is a
matter of pointing `theme.ACTIVE` at another Theme.
"""
from __future__ import annotations

import numpy as np

from game import theme

RGB = np.ndarray  # float32[3], sRGB in 0..1


def role(name: str) -> RGB:
    """The active theme's colour for a role (e.g. "hull", "trim"), as float sRGB 0..1."""
    value = getattr(theme.ACTIVE, name)
    return np.asarray(value[:3], dtype=np.float32) / 255.0


def mix(a: RGB, b: RGB, t: float) -> RGB:
    """Blend from a (t=0) to b (t=1)."""
    return (a * (1.0 - t) + b * t).astype(np.float32)


def scale(color: RGB, k: float) -> RGB:
    """Darken (k < 1) or lighten (k > 1) a colour, clamped to 0..1."""
    return np.clip(color * k, 0.0, 1.0).astype(np.float32)


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    """sRGB 0..1 -> linear 0..1 (array version of theme.linear)."""
    c = np.asarray(c, dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def linear_to_srgb(c: np.ndarray) -> np.ndarray:
    """linear 0..1 -> sRGB 0..1."""
    c = np.clip(np.asarray(c, dtype=np.float32), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1.0 / 2.4) - 0.055).astype(np.float32)
