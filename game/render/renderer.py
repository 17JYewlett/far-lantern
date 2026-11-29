"""The Renderer: the one object scenes talk to.

A frame, in the order scenes should call things:

    renderer.begin_frame(camera, time, sun)
    renderer.draw_background()
    renderer.draw_body(...)            # far to near
    renderer.draw_polyline(...)
    renderer.draw_sprite(...)
    renderer.draw_particles(...)
    renderer.end_frame(ui)             # bloom, tonemap, grain, UI on top, to the window
    pygame.display.flip()              # the caller flips

Everything is drawn into a floating-point (HDR) target in linear light, so
"brightness above 1" is meaningful: it is what makes flames, the star and the
trajectory line glow once the bloom pass has run.

All positions are absolute world coordinates as Python floats. See
game/render/frame.py for where the camera is subtracted.
"""
from __future__ import annotations

import math
from time import perf_counter
from typing import Any, Sequence

import moderngl
import numpy as np
import pygame

from game import config
from game.render.background_pass import BackgroundPass
from game.render.body_pass import BodyPass
from game.render.camera import Camera
from game.render.frame import FrameState
from game.render.line_pass import LinePass
from game.render.particle_pass import ParticlePass
from game.render.particles import ParticleSystem
from game.render.post import PostChain, PostParams
from game.render.sprite_pass import SpriteHandle, SpritePass
from game.visuals import BodyVisual

RGB = tuple[float, float, float]


def _srgb8_to_linear(color: Sequence[int]) -> RGB:
    out = []
    for c in color[:3]:
        v = c / 255.0
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2])


def sun_shade(point: tuple[float, float], sun: tuple[float, float] | None,
              occluders: Sequence[tuple[tuple[float, float], float]], softness: float = 0.12) -> float:
    """How much direct sunlight reaches `point`: 1 in the open, 0 deep in a world's shadow.

    occluders is a list of (centre, radius). Use the result as the `shade`
    argument of draw_sprite so a vessel behind a planet (or on its night side)
    goes dark and is lit only by ambient light and its own engine glow.
    softness is the width of the shadow edge as a fraction of the radius.
    """
    if sun is None:
        return 1.0
    sx, sy = sun[0] - point[0], sun[1] - point[1]
    dist = math.hypot(sx, sy)
    if dist < 1e-9:
        return 1.0
    sx, sy = sx / dist, sy / dist
    shade = 1.0
    for (cx, cy), radius in occluders:
        rx, ry = cx - point[0], cy - point[1]
        along = rx * sx + ry * sy                 # distance to the occluder's centre, toward the sun
        if along <= 0.0 or along >= dist or radius <= 0.0:
            continue                               # it is behind us, or beyond the sun
        across = abs(rx * sy - ry * sx)           # how far the sun ray passes from its centre
        edge = radius * softness
        t = (across - (radius - edge)) / max(2.0 * edge, 1e-9)
        t = max(0.0, min(1.0, t))
        shade = min(shade, t * t * (3.0 - 2.0 * t))
    return shade


class Renderer:
    """moderngl renderer. Create it after the GL context exists."""

    def __init__(self, ctx: moderngl.Context, size: tuple[int, int],
                 drawable_size: tuple[int, int] | None = None, quality: int | None = None) -> None:
        """
        size           window size in UI pixels (what the UI Surface and the Camera use)
        drawable_size  framebuffer size if it differs (high-DPI); default: read from ctx.screen
        quality        0..2, default config.RENDER_QUALITY
        """
        self.ctx = ctx
        self.size = (int(size[0]), int(size[1]))
        self.quality = int(config.RENDER_QUALITY if quality is None else quality)

        # --- public knobs (plain attributes; change them any time) -------------
        self.exposure: float = float(config.POST_EXPOSURE)
        self.bloom_strength: float = float(config.BLOOM_STRENGTH)
        self.flash: float = 0.0                       # 0..1 additive warm-white flash; the scene decays it
        self.shake: tuple[float, float] = (0.0, 0.0)  # screen offset in window pixels
        self.sun_color: RGB = tuple(config.SUN_COLOR)   # the star's colour; see light_color for what lights surfaces
        self.ambient_color: RGB = tuple(config.AMBIENT_COLOR)
        self.space_color: RGB = tuple(config.SPACE_COLOR)
        self.nebula_colors: tuple[RGB, RGB, RGB] = tuple(tuple(c) for c in config.NEBULA_COLORS)
        self.frame_ms: float = 0.0                    # CPU time of the last frame's draw calls (not GPU time)

        self._drawable = self._detect_drawable(drawable_size)
        self._scene_size = self._internal_size()
        self._post = PostChain(ctx, self._scene_size, self._drawable, self.size)
        self._bodies = BodyPass(ctx, self.quality)
        self._sprites = SpritePass(ctx)
        self._lines = LinePass(ctx)
        self._particles = ParticlePass(ctx)
        self._background = BackgroundPass(ctx, self.quality)

        self._frame: FrameState | None = None
        self._frame_index = 0
        self._tick = perf_counter()

    # ---------------------------------------------------------------- sizes
    def _detect_drawable(self, drawable_size: tuple[int, int] | None) -> tuple[int, int]:
        if drawable_size is not None:
            return (int(drawable_size[0]), int(drawable_size[1]))
        try:
            w, h = self.ctx.screen.size
            if w > 0 and h > 0:
                return (int(w), int(h))
        except Exception:
            pass
        return self.size

    def _internal_size(self) -> tuple[int, int]:
        s = float(config.RENDER_SCALE)
        return (max(16, int(round(self.size[0] * s))), max(16, int(round(self.size[1] * s))))

    def resize(self, size: tuple[int, int], drawable_size: tuple[int, int] | None = None) -> None:
        """Call when the window size changes. Rebuilds the render targets; sprites and terrain are kept."""
        old_ratio = self._drawable[0] / max(self.size[0], 1)
        self.size = (int(size[0]), int(size[1]))
        if drawable_size is not None:
            self._drawable = (int(drawable_size[0]), int(drawable_size[1]))
        else:
            self._drawable = (int(round(self.size[0] * old_ratio)), int(round(self.size[1] * old_ratio)))
        self._scene_size = self._internal_size()
        self._post.resize(self._scene_size, self._drawable, self.size)

    @property
    def light_color(self) -> RGB:
        """Linear RGB of sunlight on surfaces: sun_color softened toward white, times SUN_INTENSITY."""
        w, k = float(config.SUN_WARMTH), float(config.SUN_INTENSITY)
        return tuple((1.0 + (c - 1.0) * w) * k for c in self.sun_color)

    @property
    def internal_size(self) -> tuple[int, int]:
        """Size of the HDR scene target in pixels (window size times config.RENDER_SCALE)."""
        return self._scene_size

    def apply_theme(self, theme: Any) -> None:
        """Take space, nebula, sun and ambient colours from a game.theme.Theme (8-bit sRGB fields).

        The renderer does not import game.theme itself; scenes or the app pass
        `theme.ACTIVE` in. Missing fields keep their current values.
        """
        if hasattr(theme, "space"):
            self.space_color = _srgb8_to_linear(theme.space)
        names = ("nebula_a", "nebula_b", "nebula_c")
        if all(hasattr(theme, n) for n in names):
            self.nebula_colors = tuple(_srgb8_to_linear(getattr(theme, n)) for n in names)
        if hasattr(theme, "sun"):
            self.sun_color = _srgb8_to_linear(theme.sun)
        if hasattr(theme, "ambient"):
            self.ambient_color = _srgb8_to_linear(theme.ambient)

    # -------------------------------------------------------------- sprites
    def create_sprite(self, albedo: pygame.Surface, normal: pygame.Surface | None = None,
                      emissive: pygame.Surface | None = None) -> SpriteHandle:
        """Upload a sprite. Surfaces are straight-alpha, authored nose-up; see sprite_pass.py."""
        return self._sprites.create(albedo, normal, emissive)

    def release_sprite(self, sprite: SpriteHandle) -> None:
        self._sprites.release_sprite(sprite)

    # -------------------------------------------------------------- terrain
    def set_terrain(self, body_id: str, heights: np.ndarray) -> None:
        """Give a body its radial heightmap (metres above the base radius, sample i at angle 2*pi*i/N).

        Call once per body at start-up and again whenever the array is edited.
        Bodies without terrain are drawn as perfect circles.
        """
        self._bodies.set_terrain(body_id, heights)

    # ---------------------------------------------------------------- frame
    def begin_frame(self, camera: Camera, time: float, sun: tuple[float, float] | None) -> None:
        """Start a frame.

        time  seconds, drives cloud drift, twinkle and granulation. Pass real
              (unwarped) time or the clouds will race under time warp.
        sun   absolute world position of the star, or None for a default light
              from the upper left (build scene, menus).
        """
        self._tick = perf_counter()
        w, h = self._scene_size
        self._frame = FrameState(
            cam_x=float(camera.x), cam_y=float(camera.y), zoom=float(camera.zoom),
            scale=w / max(self.size[0], 1),
            cos_r=math.cos(camera.rotation), sin_r=math.sin(camera.rotation),
            width=w, height=h, ui_size=self.size, time=float(time),
            sun=(float(sun[0]), float(sun[1])) if sun is not None else None,
        )
        ctx = self.ctx
        fbo = self._post.scene_fbo
        fbo.use()
        fbo.scissor = None
        ctx.viewport = (0, 0, w, h)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        sc = self.space_color
        fbo.clear(sc[0], sc[1], sc[2], 1.0)
        # Every scene pass writes premultiplied colour: rgb adds light, alpha hides what is behind.
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
        self._bodies.begin_frame()

    def _require_frame(self) -> FrameState:
        if self._frame is None:
            raise RuntimeError("call Renderer.begin_frame() before drawing")
        return self._frame

    def draw_background(self) -> None:
        """Space, nebula and stars. They sit at infinity: they turn with the camera but ignore zoom."""
        frame = self._require_frame()
        self._background.draw(frame, self._post.scene_fbo, self.space_color, self.nebula_colors)

    def draw_body(self, body_id: str, visual: BodyVisual, pos: tuple[float, float], radius: float,
                  is_star: bool = False) -> None:
        """Draw a world or a star. Call far-to-near (the star first, then planets, then moons in front)."""
        frame = self._require_frame()
        gain = float(config.AMBIENT_GAIN_BODY)
        ambient = (self.ambient_color[0] * gain, self.ambient_color[1] * gain, self.ambient_color[2] * gain)
        self._bodies.draw(frame, self._post.scene_fbo, body_id, visual, pos, radius, is_star,
                          self.light_color, ambient)

    def draw_polyline(self, points, color: tuple[float, float, float, float], width_px: float = 2.0,
                      closed: bool = False, dashed: bool = False, *, fade: float = 0.0,
                      origin: tuple[float, float] = (0.0, 0.0), space: str = "world") -> None:
        """A glowing line through `points` ((x, y) pairs or an (N, 2) array).

        color   linear RGBA; rgb is multiplied by config.LINE_HDR_GAIN so lines catch the bloom
        width_px  constant width in window pixels, whatever the zoom
        fade    0..1: how transparent the far end becomes (trajectory tails)
        origin  added to every point, e.g. a body position for points stored relative to it
        space   "world" (metres) or "screen" (UI pixels)
        """
        self._lines.draw(self._require_frame(), points, color, width_px, closed, dashed, fade, origin, space)

    def draw_sprite(self, sprite: SpriteHandle, pos: tuple[float, float], angle: float,
                    size_m: tuple[float, float], pivot: tuple[float, float] = (0.5, 0.5),
                    shade: float = 1.0, glow: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        """Draw a lit sprite.

        pos     world position of the pivot
        angle   heading: the sprite's top (nose) points along (cos angle, sin angle)
        size_m  (width, height) of the whole sprite in metres
        pivot   which point of the sprite sits at `pos`: (0, 0) = left edge at the
                tail, (1, 1) = right edge at the nose. For a vessel use the centre of
                mass: ((com_gx - min_gx) / cells_wide, (com_gy - min_gy) / cells_tall).
        shade   multiplies direct sunlight (0 in a planet's shadow)
        glow    extra linear RGB light from the tail end (engine light on the hull)
        """
        frame = self._require_frame()
        gain = float(config.AMBIENT_GAIN_SPRITE)
        ambient = (self.ambient_color[0] * gain, self.ambient_color[1] * gain, self.ambient_color[2] * gain)
        self._sprites.draw(frame, sprite, pos, angle, size_m, pivot, shade, glow, self.light_color, ambient)

    def draw_particles(self, particles: ParticleSystem, origin: tuple[float, float] = (0.0, 0.0),
                       space: str = "world") -> None:
        """Draw a particle system.

        origin  absolute world position of the system's reference frame (the body centre)
        space   "world": positions and sizes are metres.
                "screen": positions and sizes are UI pixels (origin top-left, +y
                down). They are still drawn before post-processing, so a HUD
                flame blooms like everything else.
        """
        self._particles.draw(self._require_frame(), particles, origin, space)

    def end_frame(self, ui: pygame.Surface | None = None) -> None:
        """Post-process, composite the UI (straight-alpha SRCALPHA, window size) and draw to the window.

        The caller flips the display afterwards.
        """
        frame = self._require_frame()
        hook = getattr(self, "ui_hook", None)       # the App's now-playing notice, over every scene
        if hook is not None and ui is not None:
            try:
                hook(ui)
            except Exception as exc:  # noqa: BLE001
                print(f"ui hook: {exc}")
        lens = (0.0, 0.0, 0.0)
        star = self._bodies.star_px
        if star is not None and config.POST_LENS_GLOW > 0.0:
            lens = (star[0] / frame.width, star[1] / frame.height, float(config.POST_LENS_GLOW))
        self._frame_index += 1
        params = PostParams(
            exposure=self.exposure, bloom_strength=self.bloom_strength, flash=self.flash,
            shake=(float(self.shake[0]), float(self.shake[1])), frame=self._frame_index,
            lens=lens, lens_color=self.sun_color,
        )
        self._post.run(params, ui)
        self._post.present(self.ctx.screen, self._drawable)
        self._frame = None
        self.frame_ms = (perf_counter() - self._tick) * 1000.0

    def read_pixels(self) -> pygame.Surface:
        """The frame most recently finished by end_frame, as an RGB Surface at the drawable size."""
        return self._post.read()

    def release(self) -> None:
        """Free every GL object the renderer created."""
        self._post.release()
        self._background.release()
        self._bodies.release()
        self._sprites.release()
        self._lines.release()
        self._particles.release()

