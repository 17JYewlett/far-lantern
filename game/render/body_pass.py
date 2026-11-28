"""Draws worlds and stars: turns a BodyVisual into shader uniforms.

One fullscreen triangle per body, scissored to the body's bounding box clipped
to the screen. That is the whole trick for huge bodies: when the camera is ten
metres above the ground the "quad" is tens of thousands of pixels across, but
only the pixels that are actually on screen are ever shaded.
"""
from __future__ import annotations

import math

import moderngl
import numpy as np

from game import config
from game.render.frame import FrameState
from game.render.gl_utils import Uniforms, draw_fullscreen, fullscreen_vao, make_program, quality_defines
from game.visuals import BodyVisual

TWO_PI = 2.0 * math.pi

# How much slower than the ground the backdrop ridges scroll (0 = glued to the ground).
HILL_PARALLAX = (0.45, 0.22)      # far layer, near layer


def _smoothstep(lo: float, hi: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - lo) / (hi - lo))) if hi != lo else float(x >= hi)
    return t * t * (3.0 - 2.0 * t)


class BodyPass:
    """Owns the planet and star programs and the per-body terrain textures."""

    def __init__(self, ctx: moderngl.Context, quality: int) -> None:
        self.ctx = ctx
        defines = quality_defines(quality)
        self._prog_body = make_program(ctx, "fullscreen.vert", "body.frag", defines)
        self._prog_star = make_program(ctx, "fullscreen.vert", "star.frag", defines)
        self._u_body = Uniforms(self._prog_body)
        self._u_star = Uniforms(self._prog_star)
        self._vao_body = fullscreen_vao(ctx, self._prog_body)
        self._vao_star = fullscreen_vao(ctx, self._prog_star)
        self._terrain: dict[str, tuple[moderngl.Texture, float, float]] = {}
        self._flat = ctx.texture((4, 1), 1, np.zeros(4, dtype="f4").tobytes(), dtype="f4")
        self._flat.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self._cam_angle: dict[str, tuple[float, float]] = {}     # body id -> (last angle, unwrapped angle)
        self.star_px: tuple[float, float] | None = None          # where the last star was drawn (target pixels)

    # -------------------------------------------------------------- terrain
    def set_terrain(self, body_id: str, heights: np.ndarray) -> None:
        """Upload (or replace) a body's radial heightmap. Cheap enough to call when terrain is edited."""
        data = np.ascontiguousarray(np.asarray(heights, dtype=np.float32).reshape(-1))
        if data.size < 2:
            self.clear_terrain(body_id)
            return
        lo, hi = float(data.min()), float(data.max())
        old = self._terrain.get(body_id)
        if old is not None and old[0].width == data.size:
            old[0].write(data.tobytes())
            self._terrain[body_id] = (old[0], lo, hi)
            return
        if old is not None:
            old[0].release()
        tex = self.ctx.texture((data.size, 1), 1, data.tobytes(), dtype="f4")
        tex.filter = (moderngl.NEAREST, moderngl.NEAREST)      # the shader interpolates by hand, like the sim
        tex.repeat_x = True
        tex.repeat_y = False
        self._terrain[body_id] = (tex, lo, hi)

    def clear_terrain(self, body_id: str) -> None:
        old = self._terrain.pop(body_id, None)
        if old is not None:
            old[0].release()

    def release(self) -> None:
        for tex, _, _ in self._terrain.values():
            tex.release()
        self._terrain.clear()
        self._flat.release()

    # ----------------------------------------------------------------- draw
    def begin_frame(self) -> None:
        self.star_px = None

    def _scissor(self, frame: FrameState, fbo: moderngl.Framebuffer,
                 cx: float, cy: float, extent_px: float) -> bool:
        """Clip the body's bounding box to the target. Returns False if nothing is visible."""
        x0 = max(0, int(math.floor(cx - extent_px)))
        y0 = max(0, int(math.floor(cy - extent_px)))
        x1 = min(frame.width, int(math.ceil(cx + extent_px)))
        y1 = min(frame.height, int(math.ceil(cy + extent_px)))
        if x1 <= x0 or y1 <= y0:
            return False
        fbo.scissor = (x0, y0, x1 - x0, y1 - y0)
        return True

    def draw(self, frame: FrameState, fbo: moderngl.Framebuffer, body_id: str, visual: BodyVisual,
             pos: tuple[float, float], radius: float, is_star: bool,
             sun_color: tuple[float, float, float], ambient: tuple[float, float, float]) -> None:
        if radius <= 0.0:
            return
        cx, cy = frame.to_px(pos[0], pos[1])
        if is_star:
            self._draw_star(frame, fbo, visual, cx, cy, radius)
        else:
            self._draw_world(frame, fbo, body_id, visual, pos, cx, cy, radius, sun_color, ambient)
        fbo.scissor = None

    def _draw_star(self, frame: FrameState, fbo: moderngl.Framebuffer, v: BodyVisual,
                   cx: float, cy: float, radius: float) -> None:
        r_px = max(radius * frame.ppm, config.STAR_MIN_RADIUS_PX * frame.scale)
        extent = float(config.STAR_CORONA_RADII)
        self.star_px = (cx, cy)
        if not self._scissor(frame, fbo, cx, cy, r_px * extent + 2.0):
            return
        self._u_star.set(
            u_center=(cx, cy), u_radius=r_px, u_extent=extent,
            u_rot=(frame.cos_r, frame.sin_r), u_time=frame.time % 3600.0, u_seed=float(v.seed),
            u_c_deep=v.color_deep, u_c_low=v.color_low, u_c_high=v.color_high, u_c_peak=v.color_peak,
            u_rough=float(v.roughness), u_fscale=float(v.feature_scale),
            u_atm_color=v.atmosphere_color, u_atm_density=float(v.atmosphere_density),
            u_emissive=v.emissive_color, u_emissive_strength=float(v.emissive_strength),
            u_awaken=float(v.awaken),
        )
        draw_fullscreen(self._vao_star)

    def _hill_shift(self, body_id: str, frame: FrameState, pos: tuple[float, float]) -> tuple[float, float]:
        """Parallax angles for the backdrop ridges, from the camera's (unwrapped) angle round the body."""
        ang = math.atan2(frame.cam_y - pos[1], frame.cam_x - pos[0])
        last, total = self._cam_angle.get(body_id, (ang, ang))
        delta = (ang - last + math.pi) % TWO_PI - math.pi
        total += delta
        self._cam_angle[body_id] = (ang, total)
        return ((HILL_PARALLAX[0] * total) % TWO_PI, (HILL_PARALLAX[1] * total) % TWO_PI)

    def _draw_world(self, frame: FrameState, fbo: moderngl.Framebuffer, body_id: str, v: BodyVisual,
                    pos: tuple[float, float], cx: float, cy: float, radius: float,
                    sun_color: tuple[float, float, float], ambient: tuple[float, float, float]) -> None:
        r_px = radius * frame.ppm
        min_px = config.BODY_MIN_RADIUS_PX * frame.scale
        marker = 0.0
        if r_px < min_px:
            marker = min(1.0, (1.0 - r_px / min_px) * 2.0)     # fades in as the world shrinks below the minimum
            r_px = min_px
        ppm = r_px / radius                     # effective scale; equals frame.ppm unless clamped

        terrain = self._terrain.get(body_id)
        t_lo, t_hi = (terrain[1], terrain[2]) if terrain else (0.0, 0.0)
        atm_h = max(float(v.atmosphere_height), 0.0) if v.atmosphere_density > 0.0 else 0.0
        extent_m = radius + max(atm_h, 0.0) + max(t_hi, 0.0)
        if v.ring_outer > 0.0:
            extent_m = max(extent_m, radius * float(v.ring_outer))
        if not self._scissor(frame, fbo, cx, cy, max(extent_m * ppm, r_px * 4.0 if marker > 0.0 else 0.0) + 2.0):
            return

        # Close-up layers (soil band, ridges) fade in once the band is thick enough on screen.
        band_depth = min(max(config.GROUND_BAND_DEPTH * radius, 55.0), 220.0)
        solid = float(v.banding) < 0.5
        lo_px, hi_px = config.GROUND_BAND_PX
        closeup = _smoothstep(lo_px * frame.scale, hi_px * frame.scale, band_depth * ppm)
        detail = closeup if solid else 0.0
        # Backdrop ridges only make sense where the horizon is nearly flat on screen;
        # round a small moon they would read as a second outline.
        hills = _smoothstep(1.2, 4.0, r_px / frame.height) if (config.HILLS_ENABLED and detail > 0.0) else 0.0
        hill_shift = self._hill_shift(body_id, frame, pos) if hills > 0.0 else (0.0, 0.0)

        sx, sy = frame.sun_dir_from(pos[0], pos[1])
        (terrain[0] if terrain else self._flat).use(0)
        self._u_body.set(
            u_center=(cx, cy), u_radius=r_px, u_ppm=ppm, u_radius_m=float(radius),
            u_rot=(frame.cos_r, frame.sin_r), u_time=frame.time % 3600.0,
            u_detail=detail, u_closeup=closeup, u_band_depth=band_depth, u_hill_shift=hill_shift,
            u_hills=hills,
            u_sky_clouds=1.0 if config.SKY_CLOUDS_ENABLED else 0.0,
            u_marker=marker,
            u_sun2=(sx, sy), u_sun_tilt=float(config.SUN_TILT),
            u_sun_color=sun_color, u_ambient=ambient,
            u_seed=float(v.seed),
            u_c_deep=v.color_deep, u_c_low=v.color_low, u_c_high=v.color_high, u_c_peak=v.color_peak,
            u_c_soil=getattr(v, "color_soil", (0.30, 0.21, 0.14)),
            u_sea=float(v.sea_level), u_rough=float(v.roughness), u_fscale=float(v.feature_scale),
            u_banding=float(v.banding), u_craters=float(v.craters),
            u_cloud_cover=float(v.cloud_cover), u_cloud_color=v.cloud_color,
            u_atm_color=v.atmosphere_color, u_atm_density=float(v.atmosphere_density) if atm_h > 0.0 else 0.0,
            u_atm_height=atm_h,
            u_emissive=v.emissive_color, u_emissive_strength=float(v.emissive_strength),
            u_emissive_style=float(getattr(v, "emissive_style", 0)),
            u_ring_in=float(v.ring_inner), u_ring_out=float(v.ring_outer), u_ring_color=v.ring_color,
            u_ring_tilt=float(getattr(v, "ring_tilt", -0.32)), u_ring_squash=float(getattr(v, "ring_squash", 0.30)),
            u_awaken=float(v.awaken),
            u_terrain=0, u_terrain_on=1.0 if terrain else 0.0, u_terrain_range=(t_lo, t_hi),
        )
        draw_fullscreen(self._vao_body)
