# game/art: procedural rocket-part art

Every rocket part (all 14 in the catalogue), the composed rocket sprite, the
workshop's palette icons, the launch pad and the open parachute canopy are
drawn by code in this package. There are no image files and no artist.
Nothing here needs a pygame display or a GL context. These sprites are the
world's, drawn by the GPU renderer ([docs/GRAPHICS.md](../../docs/GRAPHICS.md)
section 14). With `config.PIXEL_ART_PARTS` on (the default) the parts, the pad
and the canopy are hand-shaded pixel art that matches the pixel-art interface;
see "Pixel art" below. Off, every part has its smooth drawing.

Related: [docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md) section 4.3 (the
frozen interface), `game/theme.py` (colours), `game/sim/parts.py` (part ids,
sizes and mount type).

## What you get

```python
from game import art

sprites = art.render_part("pod")                       # SpriteSet, 64 x 64 px at the default 32 ppm
sprites = art.render_part("fin", ppm=64, flip=True)    # left-hand fin at double resolution

sprites, bounds = art.render_design([("engine", 0, 0, False), ("tank_l", 0, 2, False), ("pod", 0, 6, False)])
# bounds == (min_gx, min_gy, max_gx, max_gy), maxima exclusive, same as RocketDesign.bounds()

icon = art.part_icon("tank_s", 64)                     # 64 x 64 lit preview, transparent background
pad = art.render_pad()                                 # 256 x 192 px at 32 ppm, origin bottom centre
canopy = art.render_canopy()                           # the open parachute and its lines (not a part)
picture = art.lit_preview(sprites)                     # numpy-lit Surface of any SpriteSet (no GL)
```

A `SpriteSet` is three same-sized per-pixel-alpha Surfaces:

| Surface | Contents |
|---|---|
| `albedo` | Material colour (sRGB) with baked ambient occlusion and **no directional light**. Straight alpha. Colour is bled 3 px into the transparent area so bilinear filtering gives no dark fringe. |
| `normal` | Tangent-space normal, `rgb = n * 0.5 + 0.5`; +x right, **+y up in the image**, +z toward the viewer. Round parts carry a true cylinder normal across their width. Alpha equals the albedo's; transparent texels are flat `(128, 128, 255)`. |
| `emissive` | Black except things that glow: the pod porthole (full strength), engine throats and mouths (a dim ember), the pad lantern. sRGB in 0..1, so multiply it up in the shader for HDR bloom. Alpha equals the albedo's. |

Returned SpriteSets belong to the caller (they are fresh copies). The float
bakes behind them are cached.

## Conventions

- One cell is `ppm` pixels (`config.SPRITE_PPM`, 32, by default). A part `w` by
  `h` cells is exactly `w*ppm` by `h*ppm` pixels, so parts tile in a stack.
- The nose points up. Grid +gy is up in the image.
- Side-mount parts (booster, fin, leg) are drawn for the **right-hand** side of
  the rocket. `flip=True` mirrors them, including the x component of the normal.
- Round hulls stop `style.HULL_INSET` (0.03 cell, about one pixel at 32 ppm)
  short of the cell edge. That transparent rim is what lets the GPU anti-alias
  the silhouette of a rotated rocket.
- Colours come from theme roles (`hull`, `hull_alt`, `trim`, `trim_alt`,
  `metal`, `metal_dark`, `window_glow`, plus `flame_*` for hot things). There is
  no colour literal in this package.

### Lighting a sprite in a shader

The normal map is in the sprite's own frame. For a sprite whose nose points
along world direction `fwd = (cos a, sin a)` (so `right = (fwd.y, -fwd.x)`):

```glsl
vec3 n  = texture(t_normal, uv).rgb * 2.0 - 1.0;
vec3 wn = normalize(vec3(right * n.x + fwd * n.y, n.z));     // tangent -> world
vec3 c  = albedo * (ambient + sun * max(dot(wn, sun_dir), 0.0)) + emissive * gain;
```

with the textures uploaded by `pygame.image.tobytes(surface, "RGBA", True)`
(flipped, so texture v runs up the image). This exact shader was run in a
hidden GL 4.1 window against these sprites at several headings and the lit side
stayed on the sun side, including nose-down. `art.lit_preview` does the same sum in numpy.

### Geometry the scenes may want

| Thing | Where |
|---|---|
| Bell engine mouth centre | 0.10 cell above the part's bottom edge, on the axis, 1.6 cells wide |
| Wick engine mouth centre | 0.07 cell above the bottom, 0.92 cell wide |
| Booster mouth centre | 0.08 cell above the bottom, 0.68 cell wide |
| Leg foot pad underside | 0.03 cell above the bottom of the leg's cells |
| Side parts grip the hull | at or above 1.02 cells from their bottom edge (`side_parts.FIN_ROOT_BOTTOM`), so they also work beside the bell engine, whose full-width housing starts at 1.24 |
| Pad origin | bottom centre of the pad image = ground point under the rocket |
| Pad platforms | `art.PAD_DECK_CELLS` (0.30) tall, either side of a trench `2 * style.PAD_TRENCH_HALF_CELLS` (2.7) wide |
| Pad blast plate | `style.PAD_PLATE_CELLS` (0.07) tall: a rocket with its tail at y = 0 stands on it |
| Pad gantry | left side, x 0.6 to 1.6 cells from the left edge; service arm at 3.72 cells up, reaching to 1.04 cells left of centre |

Draw the pad behind the rocket.

## How it works

```
draw function (cells, y up)
      |  paints with signed-distance shapes onto a
      v
Canvas  (3x supersampled float layers: colour, alpha, normal, glow, detail height, occlusion)
      |  finish(): fold the height field into the normals, apply occlusion, box-filter down
      v
Layers  (float arrays at final size; cached per part / ppm / flip / theme / hook switch)
      |  flipped(), cropped(), over()  ->  render_design composes these and adds seam shadows
      v
SpriteSet  (three RGBA pygame Surfaces)
```

| File | Role |
|---|---|
| `__init__.py` | The public interface |
| `style.py` | Every tunable number (supersampling, inset, occlusion strengths, glow levels, pad and icon sizes) |
| `palette.py` | Theme roles as float colours, mixing, sRGB/linear conversion |
| `canvas.py` | `Canvas` and the signed-distance shapes (circle, ellipse, box, segment, polygon) |
| `brush.py` | The drawing vocabulary: `lathe`, `tube`, `plate`, `ball`, `mouth`, and decorations that follow a hull (`band`, `ring`, `seam`, `vseam`, `rivets`, `dashes`) |
| `stack_parts.py` | Pod, nose, tanks, engines, decoupler, girder |
| `side_parts.py` | Booster, fin, leg |
| `safety_parts.py` | Parachute, sample canister, escape tower (all stack parts), and `render_canopy`, the open canopy |
| `bake.py` | `render_part`, `render_design`, the part cache, the `DRAWERS` registry (`STACK_DRAWERS`, `SIDE_DRAWERS` and `SAFETY_DRAWERS` merged) |
| `pad.py` | `render_pad` |
| `preview.py` | `lit_preview`, `part_icon` |
| `spriteset.py` | `SpriteSet`, `Layers`, Surface conversion, colour bleed |
| `pixel.py` | The pixel-art style guide, `Grid`, the shade ramps, `to_layers`, the two outline passes, `PIXEL_DRAWERS` |
| `pixel_stack.py`, `pixel_side.py`, `pixel_pad.py` | Pixel drawers: `PIXEL_STACK`, `PIXEL_SIDE`, `PIXEL_PAD` |

Two ideas carry most of the look:

1. **Lathe profiles.** A hull part is a radius-versus-height function turned
   about the vertical axis. `brush.lathe` paints its silhouette and gives every
   pixel the normal of the real 3D surface, so a tank lights like a cylinder and
   a nose cone catches light on its upper slope.
2. **A detail height field.** Seams, bevels, collars and rivets are not drawn
   into the normals by hand. They add to a small height map, and `Canvas.finish`
   turns its gradient into normal-map detail. A seam is one line of code.

`render_design` draws side parts first (outermost first), then the stack, so
fin roots and booster brackets tuck under their neighbour. Parts are baked with
a quarter-cell overdraw margin for this; `render_part` crops it off. Then it
darkens the albedo softly along every joint between stacked parts and where a
hull stands beside a side part.

## Pixel art

`pixel.py` holds the style guide (its docstring: read it before drawing), the
`Grid` every pixel drawer paints on, the palette of shade ramps and the two
outline passes. A part is a grid of `style.ART_PX` (16) art pixels per cell,
each pixel a ramp name and one of five shades (HI, LIGHT, MID, DARK, DEEP)
with the light from the upper left baked in. The normal map is flat, so the
renderer only dims it; `config.PIXEL_SPRITE_PPM` is `ART_PX / CELL_M`, so the
sprite shader's blocks land exactly on art pixels.

```
drawer(g: Grid)           paints ramps and shades (pixel_stack.py, pixel_side.py, pixel_pad.py)
      |  g.selout(): the part's own edge pixels take their ramp's DEEP shade (stack parts: not the top row)
      v
to_layers(g, ppm)         nearest-neighbour up to ppm (32 -> 2x, 64 -> 4x), area average below 16
      |  cached like any part; render_design composes it with the smooth parts
      v
ink_outline(layers, ppm)  the finished sprite's silhouette, one art pixel thick, becomes ink
```

So an edge that shows against the sky is ink, and an edge another part covers
(a joint, a fin root against the hull) stays the darker shade of the local
colour. The registries are `PIXEL_STACK`, `PIXEL_SIDE` (merged into
`pixel.PIXEL_DRAWERS`) and `PIXEL_PAD` (`"pad"`, `"canopy"`); a part, the pad
or the canopy with no pixel drawer falls back to its smooth drawing. Pixel
icons (`part_icon`) show the art unlit, at a whole number of pixels per art
pixel when they are big enough. The exemplars are `draw_nose` and
`draw_tank_s` in `pixel_stack.py`; the shade ramps and the cylinder banding
are `PIXEL_RAMPS` and `CYL_BANDS` in `style.py`.

## Changing things

**Add a part.** Add its row to `CATALOG` and its id to `PALETTE_ORDER` in
`game/sim/parts.py` (and to the `frozen` dict of
`test_frozen_part_fields_are_untouched`; section 20 of
`docs/handbook/architecture_advanced.md` has the whole list), write `draw_<id>(c: Canvas)` in
`stack_parts.py`, `side_parts.py` or `safety_parts.py`, and add it to that
file's `*_DRAWERS` table (or call `art.register_drawer(id, fn)` from
elsewhere). Until the drawing
exists the part still renders, as a plain placeholder segment, so a new row
never crashes the game. Run `tools/parts_sheet.py` afterwards: its contract
checks cover every part in the catalogue.

**Re-skin the rockets.** Point `theme.ACTIVE` at another `Theme`. The cache is
keyed on the theme, so the next `render_*` call re-bakes. If you mutate colours
or `style` values in place instead, call `art.clear_cache()`.

**Switch the hook off.** `config.HOOK_LANTERN = False` removes the flame shape
inside the porthole and the carrying loop on the pod. The porthole still glows
warm; nothing else in this package knows about the hook.

**Change the feel.** Start in `style.py`: `RIM_AO` and `SEAM_AO` for how soft or
graphic the parts look, `BUMP_STRENGTH` for how deep the panel lines read under
light, `EMBER_GLOW` for the idle engine glow, `HULL_INSET` for the edge.

**Drop the lit pipeline.** If the GPU renderer is ever replaced by plain blits,
`art.lit_preview(sprites, light)` gives a baked-lit Surface; bake it from the
left and from the right and cross-fade for cheap relighting.

## Checking the art

```
.venv/bin/python tools/parts_sheet.py --out SOME_DIR
```

writes contact sheets (every part's albedo on dark and on mid-grey, normal map,
emissive map and a lit preview at 32 and 64 ppm; three composed rockets lit from
the left and from the right; the pad; the palette icons) and runs contract
checks: sizes, per-pixel alpha, unit normals facing the viewer, correct mirrors,
glow only where it should be. It exits non-zero if a check fails. Look at the
PNGs after any change to a drawing function.

## Cost

Measured on the jam machine (Apple M3 Pro), first call, then cached. The
part rows were re-measured with all 14 parts on 2026-11-28; the rest are
from when there were 11.

| Call | Cold | Warm |
|---|---|---|
| all 14 parts at 32 ppm | 0.27 s | 7 ms |
| all 14 parts at 64 ppm | 1.2 s | 23 ms |
| `render_canopy` at 32 ppm | 61 ms | |
| `render_design`, 12 parts at 32 ppm | 16 ms | 15 ms |
| `render_design`, 12 parts at 64 ppm | 66 ms | |
| `render_pad` at 32 ppm | 0.23 s | 6 ms |
| `render_pad` at 64 ppm | 1.0 s | |
| 11 icons at 64 px | 0.12 s | 4 ms |

`render_design` is not cached: cache its result by `RocketDesign.signature()`.

## Known limits and ideas not done

- The emissive map is static. The engine ember is always on; the real plume is
  the particle system's job. The pod glow cannot flicker from here (the renderer
  can modulate emissive gain per sprite).
- A design is one sprite, so individual parts cannot be tinted (stress, heat)
  without re-baking.
- No roll: the rocket always shows the same face.
- The dome of the pod leaves transparent corners. A part stacked on top of a
  pod will show a gap at its shoulders. The parachute and the escape tower
  reach down into the overdraw margin to tuck over the pod's cap, so on a
  lone part icon their mount ring is cropped.
- The open canopy is drawn at the sim's real size, about 15.7 m across over
  a 2 m pod.
- Not done, would be cheap: soot creeping up from the engine after re-entry,
  frost on tanks, a per-part "selected" outline for the builder.
