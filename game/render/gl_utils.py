"""Small moderngl helpers shared by the render passes.

Shaders live as plain .glsl/.vert/.frag files in game/render/shaders/ so they
can be edited (and hot-reloaded by hand) without touching Python. Two tiny
conveniences are layered on top of GLSL:

  * `#include "file.glsl"` pastes another file from the shaders folder.
  * a block of `#define`s (the quality level, see QUALITY_DEFINES) is inserted
    right after the `#version` line.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping

import moderngl

from game import paths

SHADER_DIR = paths.bundle_root() / "game" / "render" / "shaders"    # dev or PyInstaller bundle (game/paths.py)

_INCLUDE = re.compile(r'^\s*#include\s+"([^"]+)"\s*$', re.MULTILINE)

# Octave counts per config.RENDER_QUALITY level (0 low, 1 medium, 2 high).
QUALITY_DEFINES: tuple[dict[str, int], ...] = (
    {"Q_SURFACE_OCT": 3, "Q_CLOUD_OCT": 2, "Q_NEBULA_OCT": 3},
    {"Q_SURFACE_OCT": 5, "Q_CLOUD_OCT": 3, "Q_NEBULA_OCT": 4},
    {"Q_SURFACE_OCT": 6, "Q_CLOUD_OCT": 4, "Q_NEBULA_OCT": 5},
)


def quality_defines(level: int) -> dict[str, int]:
    """The #define block for a quality level, clamped to the known range."""
    return dict(QUALITY_DEFINES[max(0, min(len(QUALITY_DEFINES) - 1, int(level)))])


def load_source(name: str, defines: Mapping[str, Any] | None = None) -> str:
    """Read a shader file, resolve its #includes and inject #defines."""
    seen: set[str] = set()

    def read(fname: str) -> str:
        if fname in seen:          # include guard: each file is pasted once
            return ""
        seen.add(fname)
        text = (SHADER_DIR / fname).read_text(encoding="utf-8")
        return _INCLUDE.sub(lambda m: read(m.group(1)), text)

    text = read(name)
    if defines:
        block = "".join(f"#define {k} {v}\n" for k, v in defines.items())
        head, sep, tail = text.partition("\n")
        if head.lstrip().startswith("#version"):
            text = head + sep + block + tail
        else:
            text = block + text
    return text


def make_program(ctx: moderngl.Context, vert: str, frag: str,
                 defines: Mapping[str, Any] | None = None) -> moderngl.Program:
    """Compile and link a program from two files in the shaders folder."""
    try:
        return ctx.program(vertex_shader=load_source(vert, defines),
                           fragment_shader=load_source(frag, defines))
    except moderngl.Error as exc:  # make the failing file obvious
        raise RuntimeError(f"shader build failed for {vert} + {frag}:\n{exc}") from exc


class Uniforms:
    """Set uniforms by name, silently skipping ones the compiler optimised away.

    Looking a uniform up through moderngl costs a dict access per call; this
    wrapper caches the Uniform objects once so a pass can set forty values per
    body without it showing up in a profile.
    """

    def __init__(self, program: moderngl.Program) -> None:
        self.program = program
        self._members: dict[str, Any] = {}
        for name in program:
            member = program[name]
            if isinstance(member, moderngl.Uniform):
                self._members[name] = member

    def set(self, **values: Any) -> None:
        members = self._members
        for name, value in values.items():
            member = members.get(name)
            if member is not None:
                member.value = value

    def __contains__(self, name: str) -> bool:
        return name in self._members


def fullscreen_vao(ctx: moderngl.Context, program: moderngl.Program) -> moderngl.VertexArray:
    """A vertex array with no buffers; fullscreen.vert builds one big triangle from gl_VertexID."""
    return ctx.vertex_array(program, [])


def draw_fullscreen(vao: moderngl.VertexArray) -> None:
    vao.render(moderngl.TRIANGLES, vertices=3)
