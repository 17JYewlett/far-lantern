"""Lit sprites (the rocket, the pad, debris).

Art contract (docs/ARCHITECTURE.md 4.3): sprites are authored nose-up, with
straight (non-premultiplied) per-pixel alpha. The optional normal map is
tangent-space, rgb = n * 0.5 + 0.5, +x right, +y up in the image, +z toward
the viewer. The optional emissive map is colour that glows on its own.

On upload the colour textures are premultiplied by alpha, which is what makes
their mipmaps free of dark or bright fringes at any zoom.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import moderngl
import numpy as np
import pygame

from game import config
from game.render.frame import FrameState
from game.render.gl_utils import Uniforms, make_program

# How far the sprite light leans toward the viewer; without it a flat sprite
# lit exactly from the side would be black.
SPRITE_LIGHT_TILT = 0.70


@dataclass(eq=False)
class SpriteHandle:
    """GPU textures for one sprite. Create with Renderer.create_sprite, free with release_sprite."""

    albedo: moderngl.Texture
    normal: moderngl.Texture | None
    emissive: moderngl.Texture | None
    size: tuple[int, int]              # source size in pixels
    released: bool = False

    def release(self) -> None:
        if self.released:
            return
        self.released = True
        for tex in (self.albedo, self.normal, self.emissive):
            if tex is not None:
                tex.release()


def _texture_from_surface(ctx: moderngl.Context, surf: pygame.Surface, mode: str,
                          mask: pygame.Surface | None = None) -> moderngl.Texture:
    """Upload a Surface as a mipmapped RGBA texture.

    mode "color": premultiply rgb by alpha.
    mode "normal": keep rgb, and write a flat normal wherever `mask` (the albedo)
    is transparent so mipmaps do not pull garbage in at the silhouette.
    """
    w, h = surf.get_size()
    arr = np.frombuffer(pygame.image.tobytes(surf, "RGBA", True), dtype=np.uint8).reshape(h, w, 4).copy()
    if mode == "color":
        a = arr[:, :, 3:4].astype(np.uint16)
        arr[:, :, :3] = ((arr[:, :, :3].astype(np.uint16) * a + 127) // 255).astype(np.uint8)
    else:
        alpha = arr[:, :, 3]
        if mask is not None and mask.get_size() == (w, h):
            alpha = np.frombuffer(pygame.image.tobytes(mask, "RGBA", True), dtype=np.uint8).reshape(h, w, 4)[:, :, 3]
        arr[alpha == 0] = (128, 128, 255, 0)
    tex = ctx.texture((w, h), 4, arr.tobytes())
    tex.repeat_x = tex.repeat_y = False
    tex.build_mipmaps()
    tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    try:
        tex.anisotropy = 8.0
    except Exception:           # anisotropic filtering is optional in GL 3.3
        pass
    return tex


class SpritePass:
    def __init__(self, ctx: moderngl.Context) -> None:
        self.ctx = ctx
        self._prog = make_program(ctx, "sprite.vert", "sprite.frag")
        self._u = Uniforms(self._prog)
        self._vao = ctx.vertex_array(self._prog, [])
        self._handles: list[SpriteHandle] = []

    def create(self, albedo: pygame.Surface, normal: pygame.Surface | None = None,
               emissive: pygame.Surface | None = None) -> SpriteHandle:
        handle = SpriteHandle(
            albedo=_texture_from_surface(self.ctx, albedo, "color"),
            normal=_texture_from_surface(self.ctx, normal, "normal", albedo) if normal is not None else None,
            emissive=_texture_from_surface(self.ctx, emissive, "color") if emissive is not None else None,
            size=albedo.get_size(),
        )
        self._handles.append(handle)
        return handle

    def release_sprite(self, handle: SpriteHandle) -> None:
        handle.release()
        if handle in self._handles:
            self._handles.remove(handle)

    def release(self) -> None:
        for handle in list(self._handles):
            handle.release()
        self._handles.clear()

    def draw(self, frame: FrameState, sprite: SpriteHandle, pos: tuple[float, float], angle: float,
             size_m: tuple[float, float], pivot: tuple[float, float], shade: float,
             glow: tuple[float, float, float], sun_color: tuple[float, float, float],
             ambient: tuple[float, float, float]) -> None:
        if sprite.released:
            return
        ca, sa = math.cos(angle), math.sin(angle)
        right = (sa, -ca)                   # world direction of the sprite's +x
        fwd = (ca, sa)                      # world direction of its nose
        ax = frame.dir_to_px(right[0] * size_m[0], right[1] * size_m[0])
        ay = frame.dir_to_px(fwd[0] * size_m[1], fwd[1] * size_m[1])
        ox, oy = frame.to_px(pos[0], pos[1])

        # Cull: is the sprite's bounding circle on screen at all?
        reach = math.hypot(ax[0], ax[1]) + math.hypot(ay[0], ay[1])
        if ox < -reach or oy < -reach or ox > frame.width + reach or oy > frame.height + reach:
            return

        sx, sy = frame.sun_dir_from(pos[0], pos[1])
        lx = sx * right[0] + sy * right[1]
        ly = sx * fwd[0] + sy * fwd[1]
        inv = 1.0 / math.sqrt(lx * lx + ly * ly + SPRITE_LIGHT_TILT * SPRITE_LIGHT_TILT)

        sprite.albedo.use(0)
        (sprite.normal or sprite.albedo).use(1)
        (sprite.emissive or sprite.albedo).use(2)
        self._u.set(
            u_res=(float(frame.width), float(frame.height)),
            u_origin=(ox, oy), u_ax=ax, u_ay=ay, u_pivot=(float(pivot[0]), float(pivot[1])),
            u_albedo=0, u_normal=1, u_emissive=2,
            u_has_normal=1.0 if sprite.normal is not None else 0.0,
            u_has_emissive=1.0 if sprite.emissive is not None else 0.0,
            u_light=(lx * inv, ly * inv, SPRITE_LIGHT_TILT * inv),
            u_sun_color=sun_color, u_ambient=ambient,
            u_shade=float(shade), u_glow=(float(glow[0]), float(glow[1]), float(glow[2])),
            u_emissive_gain=float(config.SPRITE_EMISSIVE_GAIN),
            u_specular=float(config.SPRITE_SPECULAR),
            u_lod_bias=-0.5,
            u_pixel_scale=(float(config.PIXEL_SPRITE_PPM) / float(config.SPRITE_PPM)
                           if getattr(config, "PIXEL_SPRITES", False) else 0.0),
            u_bands=float(getattr(config, "PIXEL_LIGHT_BANDS", 0.0)) if getattr(config, "PIXEL_SPRITES", False) else 0.0,
        )
        self._vao.render(moderngl.TRIANGLE_STRIP, vertices=4)
