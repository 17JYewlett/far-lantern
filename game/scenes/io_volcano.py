"""Marmalade's cone: the toy volcano next door to Warm Ground's camp, drawn as pixel art like the rockets.

    sprite = cone_sprites("asleep", ground_radius_m=150.0)     # a SpriteSet, cached (stage, radius)
    draw_cone(renderer, cache, system, t, body_id, angle, stage, shade)   # stands it on the ground at `angle`

She is drawn only: no ground, no collision (the sim never hears of her), so a
climb can never crash into her. She is CONE_M wide and about 6 m tall, a
marmalade-orange cone with rust stripes painted round her like a toy's, a
sulphur crust on the rim dripping down her flanks, and a caldera that glows.
Three pictures, one per stage of the clock (game/scenes/eruption.py says
which): "asleep" (an ember glow in the caldera), "stirring" (the last minute:
the caldera bright and its walls lit) and "awake" (erupting: the pool and two
lava rills down her flanks glow, with the one hot red, because she is burning
now). The same grid rules as the rockets (game/art/pixel.py's style guide):
ART_PX art pixels a metre, five-shade ramps built from theme roles (theme.py:
marmalade, marmalade_band, sulphur, lava; the rocket ramps for the rest), light
from the upper left baked in, an inner line and an ink outline, no
anti-aliasing. The skirt's foot follows the curve of the world (a 150 m moon
drops 16 cm in 7 m), so she meets the ground along her whole width.

Numbers: the table below (art pixels unless named otherwise).
"""
from __future__ import annotations

import math

import numpy as np

from game import config, theme
from game.art import pixel
from game.art import style as art_style
from game.art.palette import mix, role
from game.art.pixel import DARK, DEEP, HI, LIGHT, MID, Grid, Ramp
from game.art.spriteset import SpriteSet, array_to_surface

# --------------------------------------------------------------------------
# The cone, in art pixels (ART_PX a metre), x right from her left edge, y up from the sprite's bottom
# --------------------------------------------------------------------------
ART_PX = art_style.ART_PX           # 16, as the rockets: the sprite shader's blocks land on these pixels
CONE_M = (14.0, 7.0)                # the sprite, width x height in metres (she is about 6 m tall in it)
SINK = 3                            # the ground line at her middle is this many rows up (the skirt's foot curves
                                    # down below it toward her edges, with the world's curve)
BASE_HALF = 110.0                   # half her width at the ground
RIM_HALF = 34.0                     # half the rim's width at the top
TOP = 101                           # the rim's top row
PROFILE = 1.8                       # > 1: a concave toy-volcano flank (wide skirt, steep top)
LIP_ROWS = (92, TOP)                # the sulphur crust round the rim
LIP_BULGE = 2.0                     # the crust stands this far proud of the flank
LIP_ROUND = {TOP: 2, TOP - 1: 1}    # ... less at its top rows: a rounded lip, not two square horns
BOWL = (94, 19.0, 12.0)             # the crater: its floor row, half-width at the top, half-width at the floor
POOL_ROWS = 3                       # the glowing pool on the crater floor, rows deep
WALL_ROWS = 2                       # the crater's far wall above it, rows
STRIPES = ((15, 21), (41, 46), (65, 69))     # rust stripes painted round her (rows, above the ground line)
DRIPS = ((-24, 9, 3), (-9, 13, 2), (6, 7, 3), (19, 11, 2))   # crust drips from the rim: (x from the axis, length, width)
ROCKS = ((-98, 5, 4), (-86, 3, 3), (90, 4, 5), (101, 3, 3))  # lumps at her foot: (x from the axis, radius, height)
RILLS = (((-6, 93), (-14, 78), (-10, 62), (-22, 44), (-18, 30)),     # the awake picture's lava rills: points down
         ((8, 93), (17, 80), (13, 66), (27, 50)))                    # her flanks (x from the axis, y)
GLOW = {                            # emissive level of each stage: (pool, crater walls, rills)
    "asleep": (0.30, 0.0, 0.0),
    "stirring": (0.85, 0.45, 0.0),
    "awake": (1.0, 0.7, 0.9),
}
STAGES = tuple(GLOW)
RAMP_AMOUNTS = (0.55, 0.22, 0.0, -0.30, -0.55)   # HI .. DEEP, as the rockets' trim ramp (art/style.PIXEL_RAMPS)
RAMPS = {                           # her ramps: a theme role (or a mix of two) each
    "cone": "marmalade",
    "strata": "marmalade_band",
    "crust": "sulphur",
    "lava": ("lava", "flame_core", 0.25),
}

_grids: dict[tuple, Grid] = {}
_sprites: dict[tuple, SpriteSet] = {}


def ramps() -> dict[str, Ramp]:
    """Her ramps beside the rockets' (pixel.palette()), built the same way from the theme's roles."""
    warm = mix(role("sun"), np.ones(3, np.float32), art_style.PIXEL_WARM_WHITE)
    cool = role("ink")
    out = dict(pixel.palette())
    for name, spec in RAMPS.items():
        base = role(spec) if isinstance(spec, str) else mix(role(spec[0]), role(spec[1]), spec[2])
        out[name] = Ramp(*[mix(base, warm, t) if t >= 0.0 else mix(base, cool, -t) for t in RAMP_AMOUNTS])
    return out


def _half(y: float) -> float:
    """Half the cone's width at height y (art px), the flank's concave curve."""
    t = min(max((y - SINK) / float(TOP - SINK), 0.0), 1.0)
    return RIM_HALF + (BASE_HALF - RIM_HALF) * (1.0 - t) ** PROFILE


def draw(g: Grid, stage: str, ground_radius_m: float) -> None:
    """Paint Marmalade at a stage onto a grid CONE_M * ART_PX big (her axis is g.cx)."""
    pool, walls, rills = GLOW[stage]
    hot = stage == "awake"                        # the one hot red: only while she erupts
    lava_glow = pixel.glow("lava", pool)
    if hot:
        lava_glow = np.clip(mix(role("lava"), role("flame_core"), 0.3) * pool, 0.0, 1.0)
    cx = g.cx
    # the flank: a lathed cone, banded as a round body lit from the upper left (a cone's long highlight line
    # would run down her as a stray diagonal: her lit side stays LIGHT, and the rim keeps the highlights)
    g.lathe(0, TOP, _half, "cone")
    g.shade[g.shade == HI] = LIGHT
    # the foot follows the world's curve: cut away what would hang below the ground at her edges
    xs = np.arange(g.w)
    drop = ((xs + 0.5 - cx) / ART_PX) ** 2 / (2.0 * max(ground_radius_m, 1.0)) * ART_PX
    for x, d in zip(xs, drop):
        bottom = int(round(SINK - 1 - d))
        if bottom > 0:
            g.erase(int(x), 0, int(x), bottom - 1)
    # rust stripes painted round her, and their shadow seam
    for y0, y1 in STRIPES:
        g.band(SINK + y0, SINK + y1, "strata")
        g.seam(SINK + y0 - 1)
    # the rim: a sulphur crust standing a little proud, its top corners rounded, lit on top
    y0, y1 = LIP_ROWS
    g.lathe(y0, y1, lambda y: _half(y) + LIP_BULGE - LIP_ROUND.get(int(y), 0), "crust")
    g.shade[g.shade == HI] = LIGHT
    for y in range(y1 - 1, y1 + 1):
        g.shift(0, y, g.w - 1, y, -1)
    g.seam(y0 - 1, steps=2)
    for dx, length, width in DRIPS:                 # drips of crust down her flank, rounded at the end
        x0 = int(round(cx + dx))
        for x in range(x0, x0 + width):
            end = y0 - length + (1 if x in (x0, x0 + width - 1) else 0)
            for y in range(end, y0):
                if g.opaque(x, y):
                    g.px(x, y, "crust", LIGHT if x == x0 else MID)
            if g.opaque(x, end - 1):
                g.shift(x, end - 1, x, end - 1, 1)
    # the crater: a bowl cut into the top; inside it the glowing pool on its floor and the far wall above
    floor, top_half, floor_half = BOWL
    wall_glow = pixel.glow("lava", walls) if walls > 0.0 else None
    for y in range(floor, TOP + 1):
        f = (y - floor) / max(TOP - floor, 1)
        hw = floor_half + (top_half - floor_half) * f ** 0.8 + max(0, y - (TOP - 2))    # rounded inner corners
        x0, x1 = int(math.floor(cx - hw + 0.5)), int(math.ceil(cx + hw - 0.5)) - 1
        g.erase(x0, y, x1, y)
        if y < floor + POOL_ROWS:                   # the pool, its top row catching the light
            g.rect(x0 + 1, y, x1 - 1, y, "lava", HI if y == floor + POOL_ROWS - 1 else MID, glow=lava_glow)
            if hot:                                 # her heart burning: the pool's ends in the hot red
                hot_glow = np.clip(role("hot") * 1.2, 0.0, 1.0)
                g.px(x0 + 1, y, "lava", DARK, glow=hot_glow)
                g.px(x1 - 1, y, "lava", DARK, glow=hot_glow)
        elif y < floor + POOL_ROWS + WALL_ROWS:     # the far wall of the bowl, seen through its mouth
            g.rect(x0 + 1, y, x1 - 1, y, "strata", DEEP, glow=wall_glow)
    # lumps of old lava at her foot
    for dx, r, h in ROCKS:
        g.lathe(SINK - 1, SINK - 1 + h, lambda y, r=r, h=h: r * math.sqrt(max(0.0, 1.0 - ((y - SINK + 1) / (h + 1)) ** 2)),
                "strata", axis=cx + dx)
    # awake: lava rills running down her flanks
    if rills > 0.0:
        rill_glow = np.clip(mix(role("hot"), role("lava"), 0.45) * 1.25 * rills, 0.0, 1.0)
        for path in RILLS:
            for (xa, ya), (xb, yb) in zip(path, path[1:]):
                steps = max(abs(xb - xa), abs(yb - ya))
                for i in range(steps + 1):
                    x = int(round(cx + xa + (xb - xa) * i / steps))
                    y = int(round(ya + (yb - ya) * i / steps))
                    for xx in (x, x + 1):
                        if g.opaque(xx, y):
                            g.px(xx, y, "lava", LIGHT if xx == x else MID, glow=rill_glow)


def cone_grid(stage: str, ground_radius_m: float) -> Grid:
    """Her drawn, inner-outlined grid at a stage (cached; read-only)."""
    key = (stage, round(float(ground_radius_m), 2), theme.ACTIVE)
    hit = _grids.get(key)
    if hit is None:
        g = Grid(int(CONE_M[0] * ART_PX), int(CONE_M[1] * ART_PX), 0, ppc=ART_PX)
        g.pal = ramps()
        draw(g, stage, ground_radius_m)
        g.selout()
        hit = _grids[key] = g
    return hit


def cone_sprites(stage: str, ground_radius_m: float, ppm: int = config.SPRITE_PPM) -> SpriteSet:
    """Her sprite at a stage: CONE_M * ppm pixels, inked, pivot at the ground under her axis (pivot())."""
    key = (stage, round(float(ground_radius_m), 2), int(ppm), theme.ACTIVE)
    hit = _sprites.get(key)
    if hit is None:
        g = cone_grid(stage, ground_radius_m)
        layers = pixel.to_layers(g, ppm, size=(int(CONE_M[0] * ppm), int(CONE_M[1] * ppm)), margin_px=0)
        pixel.ink_outline(layers, ppm, ART_PX)
        hit = _sprites[key] = _sprite_set(layers)
    return hit


def _sprite_set(layers) -> SpriteSet:
    """The three surfaces of finished pixel layers, as Layers.to_sprites makes them but with no colour bleed
    (a hard-edged pixel sprite is uploaded premultiplied: nothing needs it, and it is most of the bake's cost)."""
    a = layers.alpha[..., None]
    normal = np.where(a > 0.0, layers.normal * 0.5 + 0.5, np.float32([0.5, 0.5, 1.0]))
    return SpriteSet(array_to_surface(np.dstack([layers.rgb * (a > 0.0), a])),
                     array_to_surface(np.dstack([normal, a])),
                     array_to_surface(np.dstack([layers.emissive * (a > 0.0), a])))


def warm(ground_radius_m: float, cache=None) -> None:
    """Bake her three pictures now (about 17 ms each, once), and with a flight_view.SpriteCache upload them
    too (a few ms each), so the moment she wakes never waits for one."""
    for stage in STAGES:
        if cache is not None:
            _handle(cache, stage, ground_radius_m)
        else:
            cone_sprites(stage, ground_radius_m)


def _handle(cache, stage: str, ground_radius_m: float):
    return cache.fixed(("marmalade", stage, ground_radius_m), lambda: cone_sprites(stage, ground_radius_m))


def pivot() -> tuple[float, float]:
    """Where the sprite sits on her ground point: under her axis, on the ground line."""
    return 0.5, SINK / (CONE_M[1] * ART_PX)


def caldera_height_m() -> float:
    """Height of her caldera's floor above the ground point (where the eruption comes from)."""
    return (BOWL[0] - SINK) / ART_PX


def draw_cone(renderer, cache, system, t: float, body_id: str, angle: float, stage: str, shade: float = 1.0) -> None:
    """Stand her on the ground at a world angle (as flight_view.draw_site_base stands the camp), behind
    the rocket. `cache` is a flight_view.SpriteCache: her three pictures are baked once into it."""
    body = system.get(body_id)
    handle = _handle(cache, stage, body.radius)
    bx, by = body.position_at(t)
    reach = body.surface_radius(angle)
    pos = (bx + reach * math.cos(angle), by + reach * math.sin(angle))
    renderer.draw_sprite(handle, pos, angle, CONE_M, pivot(), shade)


def clear_cache() -> None:
    _grids.clear()
    _sprites.clear()
