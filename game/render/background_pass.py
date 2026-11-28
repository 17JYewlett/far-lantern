"""Space, nebula and stars.

The nebula is baked once into a texture (see shaders/nebula.frag); each frame
then costs one texture lookup plus three cheap star layers. The bake covers a
square patch of sky somewhat larger than the screen and is redone only when
the camera's parallax drift nears its edge, or when the colours change.
"""
from __future__ import annotations

import math

import moderngl

from game import config
from game.render.frame import FrameState
from game.render.gl_utils import Uniforms, draw_fullscreen, fullscreen_vao, make_program, quality_defines

RGB = tuple[float, float, float]

DRIFT_MARGIN = 0.6          # sky units (screen heights) the view may drift before a re-bake
NEBULA_TEXTURE_SIZE = (512, 768, 1024)      # per quality level


class BackgroundPass:
    def __init__(self, ctx: moderngl.Context, quality: int) -> None:
        self.ctx = ctx
        defines = quality_defines(quality)
        self._prog = make_program(ctx, "fullscreen.vert", "background.frag", defines)
        self._prog_bake = make_program(ctx, "fullscreen.vert", "nebula.frag", defines)
        self._u = Uniforms(self._prog)
        self._u_bake = Uniforms(self._prog_bake)
        self._vao = fullscreen_vao(ctx, self._prog)
        self._vao_bake = fullscreen_vao(ctx, self._prog_bake)
        size = NEBULA_TEXTURE_SIZE[max(0, min(len(NEBULA_TEXTURE_SIZE) - 1, quality))]
        self._tex = ctx.texture((size, size), 4, dtype="f2")
        self._tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self._tex.repeat_x = self._tex.repeat_y = False
        self._fbo = ctx.framebuffer([self._tex])
        self._baked_key: tuple | None = None
        self._centre = (0.0, 0.0)
        self._extent = 1.0
        self.bakes = 0                    # how many times the nebula has been baked (for tests and tuning)

    def release(self) -> None:
        self._fbo.release()
        self._tex.release()

    def _bake(self, centre: tuple[float, float], extent: float, space: RGB,
              nebula: tuple[RGB, RGB, RGB], strength: float) -> None:
        ctx = self.ctx
        size = self._tex.width
        self._fbo.use()
        ctx.viewport = (0, 0, size, size)
        ctx.disable(moderngl.BLEND)
        self._u_bake.set(u_centre=centre, u_extent=extent, u_texel=2.0 * extent / size,
                         u_space=space, u_neb_a=nebula[0], u_neb_b=nebula[1], u_neb_c=nebula[2],
                         u_neb_strength=strength)
        draw_fullscreen(self._vao_bake)
        self._centre, self._extent = centre, extent
        self.bakes += 1

    def draw(self, frame: FrameState, target: moderngl.Framebuffer, space: RGB,
             nebula: tuple[RGB, RGB, RGB]) -> None:
        k = float(config.STAR_PARALLAX)
        offset = (frame.cam_x * k, frame.cam_y * k)
        strength = float(config.NEBULA_STRENGTH)
        # the screen, whatever its rotation, fits in a circle of this radius (in screen heights)
        reach = 0.5 * math.hypot(frame.width / frame.height, 1.0)
        key = (space, nebula, strength, round(reach, 3))
        drift = max(abs(offset[0] - self._centre[0]), abs(offset[1] - self._centre[1]))
        if key != self._baked_key or drift > DRIFT_MARGIN:
            self._bake(offset, reach + DRIFT_MARGIN + 0.05, space, nebula, strength)
            self._baked_key = key
            target.use()
            self.ctx.viewport = (0, 0, frame.width, frame.height)
        self.ctx.disable(moderngl.BLEND)
        self._tex.use(0)
        self._u.set(
            u_res=(float(frame.width), float(frame.height)),
            u_rot=(frame.cos_r, frame.sin_r),
            u_offset=offset,
            u_time=frame.time % 3600.0,
            u_nebula=0, u_neb_centre=self._centre, u_neb_extent=self._extent,
            u_star_density=float(config.STAR_DENSITY),
            u_star_brightness=float(config.STAR_BRIGHTNESS),
        )
        draw_fullscreen(self._vao)
        self.ctx.enable(moderngl.BLEND)
