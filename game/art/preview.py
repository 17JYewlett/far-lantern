"""CPU-lit previews of sprites: palette icons and the contact-sheet tool.

The game lights sprites in a shader. This file does the same sum in numpy so a
sprite can be shown lit without a GL context (builder palette icons) and so the
normal maps can be checked by eye (tools/parts_sheet.py).

    lit = albedo * (ambient + sun * max(0, n . L)) + emissive      (in linear light)
"""
from __future__ import annotations

import numpy as np
import pygame

from game.sim import parts as catalog

from . import style
from .bake import overdraw_px, part_layers
from .palette import linear_to_srgb, role, srgb_to_linear
from .spriteset import Layers, SpriteSet, array_to_surface, surface_to_array

Vec3 = tuple[float, float, float]


def lit_array(albedo: np.ndarray, normal: np.ndarray, emissive: np.ndarray, light: Vec3 = style.PREVIEW_LIGHT,
              sun_gain: float = style.PREVIEW_SUN_GAIN, ambient_gain: float = style.PREVIEW_AMBIENT_GAIN,
              emissive_gain: float = style.PREVIEW_EMISSIVE_GAIN) -> np.ndarray:
    """Light float arrays: sRGB albedo [h,w,3], unit normals [h,w,3] (+y up), sRGB emissive [h,w,3] -> sRGB [h,w,3]."""
    L = np.asarray(light, np.float32)
    L = L / np.linalg.norm(L)
    ndl = np.clip(normal @ L, 0.0, 1.0)[..., None]
    sun = srgb_to_linear(role("sun")) * sun_gain
    ambient = srgb_to_linear(role("ambient")) * ambient_gain
    lit = srgb_to_linear(albedo) * (ambient + sun * ndl) + srgb_to_linear(emissive) * emissive_gain
    return linear_to_srgb(lit)


def lit_preview(sprites: SpriteSet, light: Vec3 = style.PREVIEW_LIGHT, **gains: float) -> pygame.Surface:
    """A lit picture of a SpriteSet, decoded from its three surfaces exactly as a shader would read them.

    `light` is the direction TO the light in image space: +x right, +y up, +z toward the viewer.
    Keyword gains (sun_gain, ambient_gain, emissive_gain) are passed to lit_array.
    """
    albedo = surface_to_array(sprites.albedo)
    normal = surface_to_array(sprites.normal)[..., :3] * 2.0 - 1.0
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    emissive = surface_to_array(sprites.emissive)[..., :3]
    rgb = lit_array(albedo[..., :3], normal, emissive, light, **gains)
    return array_to_surface(np.dstack([rgb, albedo[..., 3]]))


def icon_ppm(part_id: str, size: int) -> int:
    """Pixels per cell used for a part's palette icon of the given size."""
    part = catalog.CATALOG[part_id]
    cells = max(part.width, part.height, style.ICON_REF_CELLS)
    return max(4, int(size * style.ICON_FILL / cells))


def part_icon(part_id: str, size: int) -> pygame.Surface:
    """A square, centred, lit preview of a part on a transparent background, for the builder palette.

    Parts up to about two cells share one scale so their relative sizes read
    correctly; taller parts shrink to fit. Glowing bits get a soft halo.
    Side parts are shown in their right-hand (unflipped) orientation.
    """
    size = int(size)
    ppm = icon_ppm(part_id, size)
    if _pixel_icon(part_id):
        return _pixel_part_icon(part_id, size, ppm)
    layers = part_layers(part_id, ppm, False).cropped(overdraw_px(ppm))
    w, h = layers.size
    rgb = lit_array(layers.rgb, layers.normal, layers.emissive)

    out_rgb = np.zeros((size, size, 3), np.float32)
    out_a = np.zeros((size, size), np.float32)
    glow = np.zeros((size, size, 3), np.float32)
    x0, y0 = (size - w) // 2, (size - h) // 2
    sx0, sy0 = max(-x0, 0), max(-y0, 0)                     # crop if the part is somehow larger than the icon
    dx0, dy0 = max(x0, 0), max(y0, 0)
    cw, ch = min(w - sx0, size - dx0), min(h - sy0, size - dy0)
    dst = (slice(dy0, dy0 + ch), slice(dx0, dx0 + cw))
    src = (slice(sy0, sy0 + ch), slice(sx0, sx0 + cw))
    out_rgb[dst], out_a[dst] = rgb[src], layers.alpha[src]
    glow[dst] = layers.emissive[src] * layers.alpha[src][..., None]

    if style.ICON_HALO > 0.0 and glow.any():
        halo = _blur(glow, max(1.0, size / 22.0)) * style.ICON_HALO
        strength = halo.max(axis=-1)
        # screen the halo over the lit part, and let it spill softly past the silhouette
        out_rgb = 1.0 - (1.0 - out_rgb * out_a[..., None]) * (1.0 - halo)
        new_a = np.maximum(out_a, np.clip(strength * 1.6, 0.0, 1.0))
        out_rgb = np.where(new_a[..., None] > 1e-4, out_rgb / np.maximum(new_a, 1e-4)[..., None], 0.0)
        out_a = new_a
    return array_to_surface(np.dstack([np.clip(out_rgb, 0.0, 1.0), out_a]))


def _pixel_icon(part_id: str) -> bool:
    from game import config

    from . import pixel
    return bool(getattr(config, "PIXEL_ART_PARTS", False)) and pixel.has_drawer(part_id)


def _pixel_part_icon(part_id: str, size: int, ppm: int) -> pygame.Surface:
    """A pixel part's icon: its art as drawn (the shading is baked, so no light), inked, centred.
    At ppm of ART_PX or more the scale is a whole number of art pixels; below, the art is averaged
    down and inked one icon pixel thick, so it stays crisp when the builder thresholds its alpha."""
    from . import pixel
    if ppm >= style.ART_PX:                 # the nearest whole number of screen pixels per art pixel that fits
        part = catalog.CATALOG[part_id]
        fits = max(1, size // (max(part.width, part.height) * style.ART_PX))
        ppm = min(max(1, int(round(ppm / style.ART_PX))), fits) * style.ART_PX
    layers = part_layers(part_id, ppm, False).cropped(overdraw_px(ppm))
    layers = Layers(layers.rgb.copy(), layers.alpha.copy(), layers.normal.copy(), layers.emissive.copy())
    pixel.ink_outline(layers, ppm)
    w, h = layers.size
    out = np.zeros((size, size, 4), np.float32)
    x0, y0 = (size - w) // 2, (size - h) // 2
    sx0, sy0 = max(-x0, 0), max(-y0, 0)
    dx0, dy0 = max(x0, 0), max(y0, 0)
    cw, ch = min(w - sx0, size - dx0), min(h - sy0, size - dy0)
    out[dy0:dy0 + ch, dx0:dx0 + cw, :3] = pixel.flat_icon(layers)[sy0:sy0 + ch, sx0:sx0 + cw]
    out[dy0:dy0 + ch, dx0:dx0 + cw, 3] = layers.alpha[sy0:sy0 + ch, sx0:sx0 + cw]
    return array_to_surface(out)


def layers_from_sprites(sprites: SpriteSet) -> Layers:
    """Decode a SpriteSet back into float Layers (handy for tools and tests)."""
    albedo = surface_to_array(sprites.albedo)
    normal = surface_to_array(sprites.normal)[..., :3] * 2.0 - 1.0
    normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    return Layers(albedo[..., :3].copy(), albedo[..., 3].copy(), normal, surface_to_array(sprites.emissive)[..., :3].copy())


def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    """Separable gaussian blur of an [h, w, c] array."""
    radius = max(1, int(sigma * 2.5))
    k = np.exp(-0.5 * (np.arange(-radius, radius + 1) / sigma) ** 2).astype(np.float32)
    k /= k.sum()
    out = a
    for axis in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[axis] = (radius, radius)
        padded = np.pad(out, pad)
        acc = np.zeros_like(out)
        for i, weight in enumerate(k):
            sl = [slice(None)] * out.ndim
            sl[axis] = slice(i, i + out.shape[axis])
            acc += padded[tuple(sl)] * weight
        out = acc
    return out


__all__ = ["lit_array", "lit_preview", "part_icon", "icon_ppm", "layers_from_sprites"]
