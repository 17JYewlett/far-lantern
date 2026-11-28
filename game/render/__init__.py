"""The renderer: a moderngl HDR pipeline that draws everything from code.

    from game.render import Camera, Renderer, ParticleSystem, SpriteHandle

See docs/GRAPHICS.md for the pipeline, the shaders and the quality knobs, and
docs/ARCHITECTURE.md section 4.2 for the frozen interface.
"""
from game.render.camera import Camera
from game.render.particles import ParticleSystem
from game.render.renderer import Renderer, sun_shade
from game.render.sprite_pass import SpriteHandle
from game.render.window import GLWindow, create_window

__all__ = ["Camera", "Renderer", "ParticleSystem", "SpriteHandle", "GLWindow", "create_window", "sun_shade"]
