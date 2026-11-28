"""Procedural rocket-part art. Everything is drawn by code; there are no image files.

Frozen interface (docs/ARCHITECTURE.md 4.3):

    SpriteSet                              albedo / normal / emissive Surfaces
    render_part(part_id, ppm, flip)        one part, exactly width*ppm x height*ppm pixels
    render_design(parts, ppm)              placed parts composed into one sprite, plus grid bounds
    part_icon(part_id, size)               square lit preview for the builder palette
    render_pad(ppm)                        the launch pad

Extras:

    lit_preview(sprites, light)            numpy-lit picture of any SpriteSet (no GL needed)
    register_drawer(part_id, fn)           plug in art for a new part
    render_canopy(ppm)                     an open parachute canopy and its lines (not a part; World.canopies())
    clear_cache()                          re-bake after a theme or style change
    PAD_DECK_CELLS, PAD_SIZE_CELLS         pad geometry the scene may want

None of this needs a pygame display. See game/art/README.md for how it works
and how to add a part or re-skin the rockets.
"""
from __future__ import annotations

from . import bake as _bake
from . import pad as _pad
from . import safety_parts as _safety
from .bake import DRAWERS, part_layers, register_drawer, render_design, render_part
from .pad import render_pad
from .safety_parts import CANOPY_CELLS, render_canopy
from .preview import lit_preview, part_icon
from .spriteset import Layers, SpriteSet
from .style import PAD_DECK_CELLS, PAD_SIZE_CELLS


def clear_cache() -> None:
    """Forget every baked part and the pad (call after changing the theme or game.art.style values)."""
    _bake.clear_cache()
    _pad.clear_cache()
    _safety.clear_cache()


__all__ = [
    "SpriteSet",
    "render_part",
    "render_design",
    "part_icon",
    "render_pad",
    "render_canopy",
    "CANOPY_CELLS",
    "lit_preview",
    "register_drawer",
    "clear_cache",
    "part_layers",
    "Layers",
    "DRAWERS",
    "PAD_DECK_CELLS",
    "PAD_SIZE_CELLS",
]
