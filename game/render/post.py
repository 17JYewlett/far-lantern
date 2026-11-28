"""Render targets and the post-processing chain.

    scene (RGBA16F, internal size)
        -> bloom: threshold + 13-tap downsample chain, tent upsample chain
        -> final: shake, colour fringe, bloom, lens glow, exposure, tonemap,
                  vignette, flash, sRGB, grain, UI composite, dither
        -> frame (RGBA8, output size)  -> the window

The frame is kept in its own texture so `read()` can always return exactly
what was presented, whatever the window system did with the back buffer.
"""
from __future__ import annotations

from dataclasses import dataclass

import moderngl
import pygame

from game import config
from game.render.gl_utils import Uniforms, draw_fullscreen, fullscreen_vao, make_program


@dataclass
class PostParams:
    """Everything the final pass needs for one frame (filled in by Renderer.end_frame)."""

    exposure: float = 1.0
    bloom_strength: float = 0.5
    flash: float = 0.0
    shake: tuple[float, float] = (0.0, 0.0)       # window pixels, +x right, +y down
    frame: int = 0
    lens: tuple[float, float, float] = (0.0, 0.0, 0.0)   # sun position in uv (origin bottom-left), strength
    lens_color: tuple[float, float, float] = (1.0, 0.8, 0.5)


class PostChain:
    """Owns the HDR scene target, the bloom mip chain and the final LDR frame."""

    def __init__(self, ctx: moderngl.Context, scene_size: tuple[int, int],
                 out_size: tuple[int, int], ui_size: tuple[int, int]) -> None:
        self.ctx = ctx
        self.scene_size = scene_size
        self.out_size = out_size
        self.ui_size = ui_size

        self._prog_down = make_program(ctx, "fullscreen.vert", "bloom_down.frag")
        self._prog_up = make_program(ctx, "fullscreen.vert", "bloom_up.frag")
        self._prog_final = make_program(ctx, "fullscreen.vert", "final.frag")
        self._prog_present = make_program(ctx, "fullscreen.vert", "present.frag")
        self._u_down = Uniforms(self._prog_down)
        self._u_up = Uniforms(self._prog_up)
        self._u_final = Uniforms(self._prog_final)
        self._u_present = Uniforms(self._prog_present)
        self._vao_down = fullscreen_vao(ctx, self._prog_down)
        self._vao_up = fullscreen_vao(ctx, self._prog_up)
        self._vao_final = fullscreen_vao(ctx, self._prog_final)
        self._vao_present = fullscreen_vao(ctx, self._prog_present)

        self.scene_tex: moderngl.Texture | None = None
        self.scene_fbo: moderngl.Framebuffer | None = None
        self._bloom: list[tuple[moderngl.Texture, moderngl.Framebuffer]] = []
        self.frame_tex: moderngl.Texture | None = None
        self.frame_fbo: moderngl.Framebuffer | None = None
        self._ui_tex: moderngl.Texture | None = None
        self._ui_pbo: moderngl.Buffer | None = None
        self._ui_swizzle = "RGBA"
        self._build_targets()

    # ------------------------------------------------------------------ setup
    def _build_targets(self) -> None:
        ctx = self.ctx
        self._release_targets()
        w, h = self.scene_size
        self.scene_tex = ctx.texture((w, h), 4, dtype="f2")
        self.scene_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.scene_tex.repeat_x = self.scene_tex.repeat_y = False
        self.scene_fbo = ctx.framebuffer([self.scene_tex])

        levels = max(1, int(config.BLOOM_LEVELS))
        bw, bh = w, h
        for _ in range(levels):
            bw, bh = max(2, bw // 2), max(2, bh // 2)
            tex = ctx.texture((bw, bh), 4, dtype="f2")
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex.repeat_x = tex.repeat_y = False
            self._bloom.append((tex, ctx.framebuffer([tex])))
            if min(bw, bh) <= 4:
                break

        self.frame_tex = ctx.texture(self.out_size, 4)
        self.frame_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.frame_tex.repeat_x = self.frame_tex.repeat_y = False
        self.frame_fbo = ctx.framebuffer([self.frame_tex])

        self._ui_tex = ctx.texture(self.ui_size, 4)
        # 1:1 with the output this is exact; if the drawable is bigger, linear keeps text smooth.
        self._ui_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self._ui_tex.repeat_x = self._ui_tex.repeat_y = False
        self._ui_swizzle = "RGBA"
        # The UI goes to the GPU through a pixel buffer that is orphaned every
        # frame. Writing straight into a texture the previous frame is still
        # using makes the driver wait for that frame (about 1.3 ms measured).
        self._ui_pbo = ctx.buffer(reserve=self.ui_size[0] * self.ui_size[1] * 4, dynamic=True)

    def _release_targets(self) -> None:
        for obj in (self.scene_fbo, self.scene_tex, self.frame_fbo, self.frame_tex, self._ui_tex, self._ui_pbo):
            if obj is not None:
                obj.release()
        for tex, fbo in self._bloom:
            fbo.release()
            tex.release()
        self._bloom = []
        self.scene_tex = self.scene_fbo = self.frame_tex = self.frame_fbo = self._ui_tex = self._ui_pbo = None

    def resize(self, scene_size: tuple[int, int], out_size: tuple[int, int], ui_size: tuple[int, int]) -> None:
        self.scene_size, self.out_size, self.ui_size = scene_size, out_size, ui_size
        self._build_targets()

    def release(self) -> None:
        self._release_targets()

    # ------------------------------------------------------------------- frame
    def _upload_ui(self, ui: pygame.Surface) -> bool:
        """Copy the UI surface into its texture (rescaled first if it is not the window size)."""
        tex = self._ui_tex
        if ui.get_size() != self.ui_size:
            ui = pygame.transform.smoothscale(ui, self.ui_size)
        swizzle = "RGBA"
        data: object
        # Fast path: hand the surface memory to GL as-is and reorder channels on
        # the GPU. pygame's 32-bit SRCALPHA surfaces are B,G,R,A in memory.
        if ui.get_bytesize() == 4 and ui.get_pitch() == ui.get_width() * 4:
            masks = tuple(m & 0xFFFFFFFF for m in ui.get_masks())
            if masks == (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000):
                swizzle = "BGRA"
            elif masks == (0x000000FF, 0x0000FF00, 0x00FF0000, 0xFF000000):
                swizzle = "RGBA"
            else:
                swizzle = ""
            data = ui.get_buffer() if swizzle else None      # zero-copy view of the surface memory
        else:
            data = None
        if data is None:
            data = pygame.image.tobytes(ui, "RGBA", False)
            swizzle = "RGBA"
        if swizzle != self._ui_swizzle:
            tex.swizzle = swizzle
            self._ui_swizzle = swizzle
        self._ui_pbo.orphan()
        self._ui_pbo.write(data)
        tex.write(self._ui_pbo)
        return True

    def _run_bloom(self) -> None:
        ctx = self.ctx
        ctx.disable(moderngl.BLEND)
        src = self.scene_tex
        for i, (tex, fbo) in enumerate(self._bloom):
            fbo.use()
            ctx.viewport = (0, 0, tex.width, tex.height)
            src.use(0)
            self._u_down.set(u_src=0, u_texel=(1.0 / src.width, 1.0 / src.height),
                             u_prefilter=1.0 if i == 0 else 0.0,
                             u_threshold=float(config.BLOOM_THRESHOLD), u_knee=float(config.BLOOM_KNEE))
            draw_fullscreen(self._vao_down)
            src = tex
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        for i in range(len(self._bloom) - 2, -1, -1):
            tex, fbo = self._bloom[i]
            lower = self._bloom[i + 1][0]
            fbo.use()
            ctx.viewport = (0, 0, tex.width, tex.height)
            lower.use(0)
            self._u_up.set(u_src=0, u_texel=(1.0 / lower.width, 1.0 / lower.height),
                           u_scatter=float(config.BLOOM_SCATTER))
            draw_fullscreen(self._vao_up)
        ctx.disable(moderngl.BLEND)

    def run(self, params: PostParams, ui: pygame.Surface | None) -> None:
        """Bloom, tonemap and composite into the frame texture."""
        ctx = self.ctx
        self.scene_fbo.scissor = None
        bloom_on = bool(config.BLOOM_ENABLED) and params.bloom_strength > 0.0 and bool(self._bloom)
        if bloom_on:
            self._run_bloom()
        has_ui = ui is not None and self._upload_ui(ui)

        ctx.disable(moderngl.BLEND)
        self.frame_fbo.use()
        ctx.viewport = (0, 0, self.out_size[0], self.out_size[1])
        self.scene_tex.use(0)
        self._bloom[0][0].use(1)
        self._ui_tex.use(2)
        uw, uh = self.ui_size
        shake_len = (params.shake[0] ** 2 + params.shake[1] ** 2) ** 0.5
        chroma_px = config.POST_CHROMA + config.POST_CHROMA_KICK * params.flash + 0.6 * shake_len
        self._u_final.set(
            u_scene=0, u_bloom=1, u_ui=2,
            u_has_ui=1.0 if has_ui else 0.0,
            u_out_size=(float(self.out_size[0]), float(self.out_size[1])),
            # shake is in window pixels with +y down; uv has +y up. Moving the
            # picture by +s means sampling at -s.
            u_shake=(-params.shake[0] / uw, params.shake[1] / uh),
            u_chroma=chroma_px / uw,
            u_exposure=float(params.exposure),
            u_bloom_strength=float(params.bloom_strength) if bloom_on else 0.0,
            u_flash=float(max(0.0, min(1.0, params.flash))),
            u_vignette=float(config.POST_VIGNETTE),
            u_grain=float(config.POST_GRAIN),
            u_dither=float(config.POST_DITHER),
            u_frame=float(params.frame % 1024),
            u_flash_color=(1.0, 0.96, 0.88),
            u_vignette_tint=(0.36, 0.40, 0.56),
            u_lens_pos=params.lens if bloom_on else (0.0, 0.0, 0.0),
            u_lens_color=params.lens_color,
        )
        draw_fullscreen(self._vao_final)

    def present(self, target: moderngl.Framebuffer, size: tuple[int, int]) -> None:
        """Draw the finished frame into `target` (normally ctx.screen)."""
        ctx = self.ctx
        ctx.disable(moderngl.BLEND)
        target.use()
        ctx.viewport = (0, 0, size[0], size[1])
        self.frame_tex.use(0)
        self._u_present.set(u_src=0)
        draw_fullscreen(self._vao_present)

    def read(self) -> pygame.Surface:
        """The finished frame as an RGB pygame Surface (top row first)."""
        raw = self.frame_fbo.read(components=3, alignment=1)
        return pygame.image.frombytes(raw, self.out_size, "RGB", True)
