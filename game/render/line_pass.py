"""Glowing polylines: trajectories, orbit circles, markers.

The points are turned into pixels on the CPU (double precision), extruded into
a triangle strip with mitred joins using numpy, and uploaded to one reusable
vertex buffer. A dozen 600-point lines per frame cost well under a millisecond.
"""
from __future__ import annotations

import moderngl
import numpy as np

from game import config
from game.render.frame import FrameState
from game.render.gl_utils import Uniforms, make_program

MITER_LIMIT = 3.0


def build_strip(px: np.ndarray, closed: bool, half_extent: float) -> tuple[np.ndarray, float]:
    """Extrude a pixel-space polyline into a triangle strip.

    Returns (vertices, total_length). Vertices are float32 rows of
    (x, y, signed distance across in pixels, distance along in pixels), two per
    input point, ready for GL_TRIANGLE_STRIP.
    """
    pts = np.asarray(px, dtype=np.float64)
    if closed:
        pts = np.concatenate([pts, pts[:1]], axis=0)
    # drop repeated points: they have no direction
    seg = np.diff(pts, axis=0)
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    keep = np.concatenate([[True], seg_len > 1e-6])
    pts = pts[keep]
    n = len(pts)
    if n < 2:
        return np.zeros((0, 4), dtype=np.float32), 0.0
    seg = np.diff(pts, axis=0)
    seg_len = np.hypot(seg[:, 0], seg[:, 1])
    tan = seg / seg_len[:, None]
    nrm = np.stack([-tan[:, 1], tan[:, 0]], axis=1)              # left-hand normals, one per segment

    # normal at each point: average of the two neighbouring segment normals
    n_prev = np.empty((n, 2))
    n_next = np.empty((n, 2))
    n_prev[1:] = nrm
    n_next[:-1] = nrm
    if closed:
        n_prev[0] = nrm[-1]
        n_next[-1] = nrm[0]
    else:
        n_prev[0] = nrm[0]
        n_next[-1] = nrm[-1]
    miter = n_prev + n_next
    m_len = np.hypot(miter[:, 0], miter[:, 1])
    flat = m_len < 1e-6                                          # a 180 degree turn
    miter[flat] = n_next[flat]
    m_len[flat] = 1.0
    miter /= m_len[:, None]
    cos_half = np.clip(np.einsum("ij,ij->i", miter, n_next), 1.0 / MITER_LIMIT, 1.0)
    reach = (half_extent / cos_half)[:, None]

    arc = np.concatenate([[0.0], np.cumsum(seg_len)])
    out = np.empty((n * 2, 4), dtype=np.float32)
    out[0::2, :2] = pts + miter * reach
    out[1::2, :2] = pts - miter * reach
    out[0::2, 2] = half_extent
    out[1::2, 2] = -half_extent
    out[0::2, 3] = arc
    out[1::2, 3] = arc
    return out, float(arc[-1])


class LinePass:
    def __init__(self, ctx: moderngl.Context) -> None:
        self.ctx = ctx
        self._prog = make_program(ctx, "line.vert", "line.frag")
        self._u = Uniforms(self._prog)
        self._capacity = 0
        self._vbo: moderngl.Buffer | None = None
        self._vao: moderngl.VertexArray | None = None
        self._reserve(1300)

    def _reserve(self, vertices: int) -> None:
        if vertices <= self._capacity:
            return
        if self._vao is not None:
            self._vao.release()
            self._vbo.release()
        self._capacity = int(vertices * 1.5)
        self._vbo = self.ctx.buffer(reserve=self._capacity * 16, dynamic=True)
        self._vao = self.ctx.vertex_array(self._prog, [(self._vbo, "2f 1f 1f", "in_pos", "in_side", "in_arc")])

    def release(self) -> None:
        if self._vao is not None:
            self._vao.release()
            self._vbo.release()
            self._vao = self._vbo = None

    def draw(self, frame: FrameState, points, color: tuple[float, float, float, float], width_px: float,
             closed: bool, dashed: bool, fade: float, origin: tuple[float, float], space: str) -> None:
        pts = np.asarray(points, dtype=np.float64)
        if pts.ndim != 2 or pts.shape[0] < 2 or pts.shape[1] < 2:
            return
        if space == "screen":
            px = np.empty((len(pts), 2), dtype=np.float64)
            px[:, 0] = (pts[:, 0] + origin[0]) * frame.scale
            px[:, 1] = frame.height - (pts[:, 1] + origin[1]) * frame.scale
        else:
            px = frame.to_px_array(pts[:, :2], origin)

        # quick reject: bounding box entirely off screen
        margin = 64.0
        if (px[:, 0].max() < -margin or px[:, 0].min() > frame.width + margin
                or px[:, 1].max() < -margin or px[:, 1].min() > frame.height + margin):
            return

        half = max(width_px, 0.5) * 0.5 * frame.scale
        sigma = (half * 2.2 + 1.5 * frame.scale)
        glow = float(config.LINE_GLOW)
        half_extent = half + 1.0 + (sigma * 2.6 if glow > 0.0 else 0.0)
        verts, total = build_strip(px, closed, half_extent)
        if len(verts) < 4:
            return
        self._reserve(len(verts))
        self._vbo.orphan()
        self._vbo.write(verts.tobytes())

        gain = float(config.LINE_HDR_GAIN)
        dash = config.LINE_DASH_PX if dashed else (0.0, 0.0)
        self._u.set(
            u_res=(float(frame.width), float(frame.height)),
            u_color=(float(color[0]) * gain, float(color[1]) * gain, float(color[2]) * gain,
                     float(color[3]) if len(color) > 3 else 1.0),
            u_half_width=half, u_glow_sigma=sigma, u_glow=glow,
            u_dash=(dash[0] * frame.scale, dash[1] * frame.scale),
            u_total=total, u_fade=float(max(0.0, min(1.0, fade))),
        )
        self._vao.render(moderngl.TRIANGLE_STRIP, vertices=len(verts))
