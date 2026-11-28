"""GPU side of the particle system: one instanced draw call per ParticleSystem."""
from __future__ import annotations

import moderngl
import numpy as np

from game.render.frame import FrameState
from game.render.gl_utils import Uniforms, make_program
from game.render.particles import ParticleSystem

FLOATS_PER_INSTANCE = 11         # x, y, radius, r, g, b, a, blend, shape, streak x, streak y
MIN_RADIUS_PX = 0.9              # smaller particles are drawn this big and dimmed instead (no sparkle-flicker)


class ParticlePass:
    def __init__(self, ctx: moderngl.Context) -> None:
        self.ctx = ctx
        self._prog = make_program(ctx, "particle.vert", "particle.frag")
        self._u = Uniforms(self._prog)
        corners = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self._quad = ctx.buffer(corners.tobytes())
        self._capacity = 0
        self._inst: moderngl.Buffer | None = None
        self._vao: moderngl.VertexArray | None = None
        self._reserve(4096)

    def _reserve(self, count: int) -> None:
        if count <= self._capacity:
            return
        if self._vao is not None:
            self._vao.release()
            self._inst.release()
        self._capacity = int(count)
        self._inst = self.ctx.buffer(reserve=self._capacity * FLOATS_PER_INSTANCE * 4, dynamic=True)
        self._vao = self.ctx.vertex_array(self._prog, [
            (self._quad, "2f", "in_corner"),
            (self._inst, "2f 1f 4f 1f 1f 2f /i", "in_pos", "in_size", "in_color", "in_blend", "in_shape", "in_streak"),
        ])

    def release(self) -> None:
        if self._vao is not None:
            self._vao.release()
            self._inst.release()
            self._quad.release()
            self._vao = self._inst = None

    def draw(self, frame: FrameState, particles: ParticleSystem, origin: tuple[float, float], space: str) -> None:
        n = particles.count
        if n <= 0:
            return
        pos, size, color, blend, shape, streak = particles.snapshot()
        data = np.empty((n, FLOATS_PER_INSTANCE), dtype=np.float32)
        if space == "screen":
            # UI pixels: origin top-left, +y down
            data[:, 0] = (pos[:, 0] + origin[0]) * frame.scale
            data[:, 1] = frame.height - (pos[:, 1] + origin[1]) * frame.scale
            radius = size * frame.scale
            data[:, 9] = streak[:, 0] * frame.scale
            data[:, 10] = -streak[:, 1] * frame.scale
        else:
            data[:, 0:2] = frame.to_px_array(pos, origin)      # float64 maths, then narrowed
            radius = size * frame.ppm
            k = frame.ppm                                       # rotate the streak into screen space
            data[:, 9] = (streak[:, 0] * frame.cos_r + streak[:, 1] * frame.sin_r) * k
            data[:, 10] = (-streak[:, 0] * frame.sin_r + streak[:, 1] * frame.cos_r) * k
        # keep tiny particles visible without letting them sparkle: grow and dim
        small = radius < MIN_RADIUS_PX
        dim = np.where(small, (radius / MIN_RADIUS_PX) ** 2, 1.0)
        data[:, 2] = np.maximum(radius, MIN_RADIUS_PX)
        data[:, 3:7] = color
        data[:, 6] *= dim
        data[:, 7] = blend
        data[:, 8] = shape

        self._reserve(max(n, particles.capacity))
        self._inst.orphan()
        self._inst.write(data.tobytes())
        self._u.set(u_res=(float(frame.width), float(frame.height)))
        self._vao.render(moderngl.TRIANGLE_STRIP, vertices=4, instances=n)
