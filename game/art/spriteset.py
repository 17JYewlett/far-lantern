"""SpriteSet (the frozen output type) and Layers (its float working form).

A part is baked into `Layers`: four float arrays at final resolution. Layers
are what gets cached, mirrored and composed. Only at the very end are they
quantised into the three pygame Surfaces of a `SpriteSet`.

No pygame display is needed for anything in this file.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pygame

from . import style


@dataclass
class SpriteSet:
    """Three same-sized per-pixel-alpha Surfaces describing one sprite.

    albedo    material colour (sRGB) with baked ambient occlusion and NO directional light.
              Straight (not premultiplied) alpha; colour is bled a few pixels into the
              transparent area so bilinear filtering gives no dark fringe.
    normal    tangent-space normal, rgb = n * 0.5 + 0.5, +x right, +y up in the image,
              +z toward the viewer. Alpha matches the albedo; transparent texels are flat (0, 0, 1).
    emissive  black except things that glow (sRGB, 0..1; scale it up for HDR). Alpha matches the albedo.
    """

    albedo: pygame.Surface
    normal: pygame.Surface
    emissive: pygame.Surface

    @property
    def size(self) -> tuple[int, int]:
        """Pixel size (width, height) shared by the three surfaces."""
        return self.albedo.get_size()

    def copy(self) -> "SpriteSet":
        """Independent copies of the three surfaces."""
        return SpriteSet(self.albedo.copy(), self.normal.copy(), self.emissive.copy())


@dataclass
class Layers:
    """Float working form of a sprite, at final resolution.

    rgb       float32[h, w, 3]  straight sRGB colour, 0..1
    alpha     float32[h, w]     coverage, 0..1
    normal    float32[h, w, 3]  unit vectors, +y UP in the image
    emissive  float32[h, w, 3]  straight sRGB glow colour, 0..1
    """

    rgb: np.ndarray
    alpha: np.ndarray
    normal: np.ndarray
    emissive: np.ndarray

    @property
    def size(self) -> tuple[int, int]:
        """(width, height) in pixels."""
        return self.alpha.shape[1], self.alpha.shape[0]

    @classmethod
    def blank(cls, width: int, height: int) -> "Layers":
        """Fully transparent layers with flat normals."""
        normal = np.zeros((height, width, 3), np.float32)
        normal[..., 2] = 1.0
        return cls(
            np.zeros((height, width, 3), np.float32),
            np.zeros((height, width), np.float32),
            normal,
            np.zeros((height, width, 3), np.float32),
        )

    def flipped(self) -> "Layers":
        """Mirror left-right. The normal's x component is negated as well."""
        normal = self.normal[:, ::-1].copy()
        normal[..., 0] *= -1.0
        return Layers(
            self.rgb[:, ::-1].copy(), self.alpha[:, ::-1].copy(), normal, self.emissive[:, ::-1].copy()
        )

    def cropped(self, margin: int) -> "Layers":
        """Remove `margin` pixels from every side."""
        if margin <= 0:
            return self
        s = (slice(margin, -margin), slice(margin, -margin))
        return Layers(self.rgb[s].copy(), self.alpha[s].copy(), self.normal[s].copy(), self.emissive[s].copy())

    def over(self, src: "Layers", x: int, y: int) -> None:
        """Composite `src` over these layers with its top-left corner at pixel (x, y). Clips to bounds."""
        w, h = self.size
        sw, sh = src.size
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + sw, w), min(y + sh, h)
        if x1 <= x0 or y1 <= y0:
            return
        d = (slice(y0, y1), slice(x0, x1))
        s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x))
        sa = src.alpha[s]
        da = self.alpha[d]
        keep = da * (1.0 - sa)
        out = sa + keep
        inv = 1.0 / np.maximum(out, 1e-6)
        for dst_arr, src_arr in ((self.rgb, src.rgb), (self.normal, src.normal), (self.emissive, src.emissive)):
            dst_arr[d] = (src_arr[s] * sa[..., None] + dst_arr[d] * keep[..., None]) * inv[..., None]
        self.alpha[d] = out

    def renormalise(self) -> None:
        """Make every normal unit length again (after blending); transparent texels become flat."""
        n = self.normal
        length = np.linalg.norm(n, axis=-1, keepdims=True)
        n /= np.maximum(length, 1e-6)
        empty = self.alpha <= 1e-4
        n[empty] = (0.0, 0.0, 1.0)

    def to_sprites(self) -> SpriteSet:
        """Quantise into the three RGBA Surfaces of a SpriteSet."""
        alpha8 = _to_u8(self.alpha)
        albedo = _surface(_to_u8(bleed(self.rgb, self.alpha, style.ALBEDO_BLEED_PASSES)), alpha8)
        normal = self.normal * 0.5 + 0.5
        normal = np.where(alpha8[..., None] == 0, np.float32([0.5, 0.5, 1.0]), normal)
        emissive = self.emissive * (alpha8[..., None] > 0)
        return SpriteSet(albedo, _surface(_to_u8(normal), alpha8), _surface(_to_u8(emissive), alpha8))


def bleed(rgb: np.ndarray, alpha: np.ndarray, passes: int) -> np.ndarray:
    """Dilate colour into fully transparent texels (alpha is untouched).

    With straight alpha, a GPU's bilinear filter mixes in the colour of
    transparent neighbours. Giving those neighbours the edge colour removes the
    dark halo that would otherwise appear around every sprite.
    """
    known = alpha > (0.5 / 255.0)
    out = rgb * known[..., None]
    for _ in range(passes):
        if known.all():
            break
        col = np.pad(out * known[..., None], ((1, 1), (1, 1), (0, 0)))
        cnt = np.pad(known.astype(np.float32), 1)
        h, w = known.shape
        acc = np.zeros_like(out)
        num = np.zeros((h, w), np.float32)
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                if dy == 1 and dx == 1:
                    continue
                acc += col[dy:dy + h, dx:dx + w]
                num += cnt[dy:dy + h, dx:dx + w]
        grow = (~known) & (num > 0)
        out[grow] = acc[grow] / num[grow][:, None]
        known = known | grow
    return out


def surface_to_array(surface: pygame.Surface) -> np.ndarray:
    """A Surface as float32[h, w, 4] RGBA in 0..1 (works without a display)."""
    w, h = surface.get_size()
    raw = np.frombuffer(pygame.image.tobytes(surface, "RGBA"), dtype=np.uint8)
    return raw.reshape(h, w, 4).astype(np.float32) / 255.0


def array_to_surface(rgba: np.ndarray) -> pygame.Surface:
    """float[h, w, 4] RGBA in 0..1 -> per-pixel-alpha Surface."""
    data = _to_u8(rgba)
    h, w = data.shape[:2]
    return pygame.image.frombytes(np.ascontiguousarray(data).tobytes(), (w, h), "RGBA")


def _to_u8(a: np.ndarray) -> np.ndarray:
    return np.rint(np.clip(a, 0.0, 1.0) * 255.0).astype(np.uint8)


def _surface(rgb8: np.ndarray, alpha8: np.ndarray) -> pygame.Surface:
    h, w = alpha8.shape
    rgba = np.dstack([rgb8, alpha8])
    return pygame.image.frombytes(np.ascontiguousarray(rgba).tobytes(), (w, h), "RGBA")
