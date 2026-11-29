"""Baking parts and whole designs into sprites (the frozen art interface lives here).

    render_part(part_id, ppm, flip)      one part
    render_design(parts, ppm)            a list of placed parts composed into one sprite

Parts are baked once per (part, ppm, flip, theme, hook switch) and cached as
float `Layers`; composing a design is then just a few array blends, cheap
enough to redo every time the player changes the rocket in the builder.
"""
from __future__ import annotations

import math
from typing import Callable, Iterable, Sequence

import numpy as np

from game import config, theme
from game.sim import parts as catalog

from . import pixel, style
from .canvas import Canvas
from .safety_parts import SAFETY_DRAWERS
from .side_parts import SIDE_DRAWERS, draw_side_placeholder
from .spriteset import Layers, SpriteSet
from .stack_parts import STACK_DRAWERS, draw_stack_placeholder

Drawer = Callable[[Canvas], None]

# part id -> drawing function. Adding a part = one row in game/sim/parts.py and one entry here.
DRAWERS: dict[str, Drawer] = {**STACK_DRAWERS, **SIDE_DRAWERS, **SAFETY_DRAWERS}

PlacedTuple = tuple[str, int, int, bool]

_layer_cache: dict[tuple, Layers] = {}


def register_drawer(part_id: str, drawer: Drawer) -> None:
    """Add or replace the drawing function for a part id (and forget cached bakes of it)."""
    DRAWERS[part_id] = drawer
    for key in [k for k in _layer_cache if k[0] == part_id]:
        del _layer_cache[key]


def clear_cache() -> None:
    """Forget every baked part. Call after changing theme.ACTIVE colours in place or editing style values."""
    _layer_cache.clear()
    pixel.clear_cache()


def pixel_art() -> bool:
    """Are parts drawn as pixel art (config.PIXEL_ART_PARTS)?"""
    return bool(getattr(config, "PIXEL_ART_PARTS", False))


def overdraw_px(ppm: int) -> int:
    """Margin, in final pixels, that baked part layers carry on every side."""
    return int(math.ceil(style.OVERDRAW_CELLS * ppm))


def part_layers(part_id: str, ppm: int = config.SPRITE_PPM, flip: bool = False) -> Layers:
    """Cached float layers of one part, INCLUDING the overdraw margin. Treat the result as read-only."""
    ppm = int(ppm)
    if ppm < 1:
        raise ValueError(f"ppm must be at least 1, got {ppm}")
    key = (part_id, ppm, bool(flip), theme.ACTIVE, config.HOOK_LANTERN, pixel_art())
    hit = _layer_cache.get(key)
    if hit is not None:
        return hit
    if flip:
        layers = part_layers(part_id, ppm, False).flipped()
    else:
        try:
            part = catalog.CATALOG[part_id]
        except KeyError:
            known = ", ".join(sorted(catalog.CATALOG))
            raise KeyError(f"unknown part id {part_id!r}; the catalogue has: {known}") from None
        if pixel_art() and pixel.has_drawer(part_id):
            layers = pixel.part_layers(part_id, part.width, part.height, part.mount != catalog.MOUNT_SIDE, ppm,
                                       overdraw_px(ppm))
            _layer_cache[key] = layers
            return layers
        drawer = DRAWERS.get(part_id)
        if drawer is None:      # a new catalogue row with no art yet still has to show up in the game
            drawer = draw_side_placeholder if part.mount == catalog.MOUNT_SIDE else draw_stack_placeholder
        canvas = Canvas(part.width, part.height, ppm, pad_px=overdraw_px(ppm))
        drawer(canvas)
        layers = canvas.finish()
    _layer_cache[key] = layers
    return layers


def render_part(part_id: str, ppm: int = config.SPRITE_PPM, flip: bool = False) -> SpriteSet:
    """Sprites for one part: exactly width*ppm by height*ppm pixels, nose up.

    Side-mount parts are drawn for the right-hand side of the rocket; pass
    flip=True for the left (the normal map is mirrored correctly). The result
    is a fresh SpriteSet the caller owns.
    """
    layers = part_layers(part_id, ppm, flip).cropped(overdraw_px(int(ppm)))
    if pixel_art():
        layers = _copy(layers)
        pixel.ink_outline(layers, ppm)
    return layers.to_sprites()


def render_design(parts: Sequence[PlacedTuple], ppm: int = config.SPRITE_PPM) -> tuple[SpriteSet, tuple[int, int, int, int]]:
    """Compose placed parts into one SpriteSet.

    `parts` holds (part_id, gx, gy, flip) tuples (objects with those attribute
    names, such as sim PlacedPart, are accepted too). Returns the sprites and
    the grid bounds they cover as (min_gx, min_gy, max_gx, max_gy), maxima
    exclusive, matching RocketDesign.bounds(). The image is
    (max_gx - min_gx) * ppm wide and (max_gy - min_gy) * ppm tall; grid +gy is
    up in the image.

    An empty list gives a 1x1 transparent SpriteSet and bounds (0, 0, 0, 0).
    """
    ppm = int(ppm)
    placed = [_as_tuple(p) for p in parts]
    if not placed:
        return Layers.blank(1, 1).to_sprites(), (0, 0, 0, 0)

    defs = [catalog.CATALOG[pid] if pid in catalog.CATALOG else _unknown(pid) for pid, *_ in placed]
    min_gx = min(gx for _, gx, _, _ in placed)
    min_gy = min(gy for _, _, gy, _ in placed)
    max_gx = max(gx + d.width for (_, gx, _, _), d in zip(placed, defs))
    max_gy = max(gy + d.height for (_, _, gy, _), d in zip(placed, defs))
    bounds = (min_gx, min_gy, max_gx, max_gy)

    out = Layers.blank((max_gx - min_gx) * ppm, (max_gy - min_gy) * ppm)
    margin = overdraw_px(ppm)
    for index in _draw_order(placed, defs):
        pid, gx, gy, flip = placed[index]
        layers = part_layers(pid, ppm, flip)
        out.over(layers, (gx - min_gx) * ppm - margin, (max_gy - gy - defs[index].height) * ppm - margin)
    out.renormalise()
    if pixel_art():
        pixel.ink_outline(out, ppm)          # the joints are the parts' own inner lines; ink round the outside
    else:
        _seam_occlusion(out, placed, defs, bounds, ppm)
    return out.to_sprites(), bounds


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _as_tuple(p) -> PlacedTuple:
    if hasattr(p, "part_id"):
        return (p.part_id, int(p.gx), int(p.gy), bool(getattr(p, "flip", False)))
    pid, gx, gy, *rest = p
    return (pid, int(gx), int(gy), bool(rest[0]) if rest else False)


def _copy(layers: Layers) -> Layers:
    return Layers(layers.rgb.copy(), layers.alpha.copy(), layers.normal.copy(), layers.emissive.copy())


def _unknown(part_id: str):
    known = ", ".join(sorted(catalog.CATALOG))
    raise KeyError(f"unknown part id {part_id!r}; the catalogue has: {known}")


def _draw_order(placed: list[PlacedTuple], defs: list) -> Iterable[int]:
    """Side parts first, outermost first, then the stack: every root ends up tucked under its neighbour."""
    stack = [i for i, d in enumerate(defs) if d.mount != catalog.MOUNT_SIDE]
    side = [i for i, d in enumerate(defs) if d.mount == catalog.MOUNT_SIDE]
    ref = stack if stack else range(len(placed))
    axis = float(np.mean([placed[i][1] + defs[i].width * 0.5 for i in ref]))
    side.sort(key=lambda i: -abs(placed[i][1] + defs[i].width * 0.5 - axis))
    stack.sort(key=lambda i: placed[i][2])
    return side + stack


def _seam_occlusion(out: Layers, placed: list[PlacedTuple], defs: list, bounds: tuple[int, int, int, int], ppm: int) -> None:
    """Darken the albedo softly along every joint where one stack part sits on another,
    and where a stack part stands beside a side part (contact shadow on the side part)."""
    min_gx, _, _, max_gy = bounds
    h, w = out.alpha.shape
    rows = (np.arange(h, dtype=np.float32) + 0.5) / ppm           # cells below the top edge
    cols = (np.arange(w, dtype=np.float32) + 0.5) / ppm           # cells right of the left edge
    shade = np.ones((h, w), np.float32)
    stack = [(p, d) for p, d in zip(placed, defs) if d.mount != catalog.MOUNT_SIDE]
    side = [(p, d) for p, d in zip(placed, defs) if d.mount == catalog.MOUNT_SIDE]

    for (_, ax, ay, _), ad in stack:
        top = ay + ad.height
        for (_, bx, by, _), bd in stack:
            if by != top:
                continue
            x0, x1 = max(ax, bx), min(ax + ad.width, bx + bd.width)
            if x1 <= x0:
                continue
            fall = np.exp(-((rows - (max_gy - top)) / style.SEAM_AO_WIDTH) ** 2)
            c0, c1 = (x0 - min_gx) * ppm, (x1 - min_gx) * ppm
            shade[:, c0:c1] *= 1.0 - style.SEAM_AO * fall[:, None]

    for (_, sx, sy, _), sd in side:
        for (_, bx, by, _), bd in stack:
            y0, y1 = max(sy, by), min(sy + sd.height, by + bd.height)
            if y1 <= y0:
                continue
            if bx + bd.width == sx:          # hull on the left of the side part
                dist = cols - (sx - min_gx)
            elif sx + sd.width == bx:        # hull on the right
                dist = (bx - min_gx) - cols
            else:
                continue
            fall = np.exp(-(np.maximum(dist, 0.0) / style.CONTACT_AO_WIDTH) ** 2) * (dist > -0.01) * (dist < sd.width)
            r0, r1 = (max_gy - y1) * ppm, (max_gy - y0) * ppm
            shade[r0:r1, :] = np.minimum(shade[r0:r1, :], 1.0 - style.CONTACT_AO * fall[None, :])
    out.rgb *= shade[..., None]
