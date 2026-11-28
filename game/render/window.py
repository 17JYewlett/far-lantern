"""Open the game window with an OpenGL 3.3 core context (the settings verified on macOS).

Optional helper: game/app.py may use it or do the same thing by hand. It
exists so the context attributes and the high-DPI finding live in one place.

High-DPI (see docs/GRAPHICS.md, "High-DPI"): `pygame.display.set_mode` cannot
ask for a Retina drawable in pygame-ce 2.5.8, but `pygame.Window(opengl=True,
allow_high_dpi=True)` can. That second path has side effects (no display
surface, so `Surface.convert_alpha()` and `pygame.display.flip()` stop
working), so it is off unless `config.HIGH_DPI` is set or `high_dpi=True` is
passed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import moderngl
import pygame

from game import config


@dataclass
class GLWindow:
    """What create_window returns. Call `flip()` once per frame after Renderer.end_frame."""

    ctx: moderngl.Context
    size: tuple[int, int]              # logical window size (UI pixels, mouse coordinates)
    drawable_size: tuple[int, int]     # framebuffer pixels (2x `size` on a Retina display in high-DPI mode)
    high_dpi: bool
    window: Any = None                 # the pygame.Window in high-DPI mode, else None

    def flip(self) -> None:
        if self.window is not None:
            self.window.flip()
        else:
            pygame.display.flip()


def set_gl_attributes() -> None:
    """Request OpenGL 3.3 core, forward compatible (required on macOS)."""
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG, True)


def create_window(size: tuple[int, int] = config.WINDOW_SIZE, title: str = config.TITLE,
                  hidden: bool = False, high_dpi: bool | None = None, resizable: bool = False) -> GLWindow:
    """Create the window and its moderngl context.

    pygame must already be initialised. `high_dpi=None` means "use config.HIGH_DPI".
    """
    if high_dpi is None:
        high_dpi = bool(config.HIGH_DPI)
    set_gl_attributes()
    if high_dpi and hasattr(pygame, "Window"):
        try:
            window = pygame.Window(title, size, opengl=True, allow_high_dpi=True,
                                   hidden=hidden, resizable=resizable)
            ctx = moderngl.create_context()
            return GLWindow(ctx, tuple(window.size), tuple(ctx.screen.size), True, window)
        except (pygame.error, TypeError):
            pass                        # fall back to the plain path below
    flags = pygame.OPENGL | pygame.DOUBLEBUF
    if hidden:
        flags |= pygame.HIDDEN
    if resizable:
        flags |= pygame.RESIZABLE
    pygame.display.set_mode(size, flags)
    pygame.display.set_caption(title)
    ctx = moderngl.create_context()
    return GLWindow(ctx, tuple(size), tuple(ctx.screen.size), False, None)
