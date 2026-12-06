# game/render

The moderngl renderer: an HDR scene target, procedural worlds, lit sprites,
glowing lines, particles, bloom and a filmic finish. Everything is drawn by
code; there are no image files. It draws the **world**; the pixel-art
interface is drawn by `game/ui` onto a Surface that `end_frame(ui)`
composites on top, untouched by bloom or filtering
([docs/GRAPHICS.md](../../docs/GRAPHICS.md) section 14).

**The full write-up is [docs/GRAPHICS.md](../../docs/GRAPHICS.md)**: pipeline
diagram, every pass and its uniforms, how to add a world kind or an effect, the
quality knobs, measured performance, the high-DPI findings and the known
limitations. The frozen interface is in
[docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md) section 4.2.

## Quick start

```python
from game import theme
from game.render import Camera, ParticleSystem, Renderer, create_window, sun_shade

win = create_window((1280, 720))                 # or make the GL 3.3 core context yourself
renderer = Renderer(win.ctx, win.size, win.drawable_size)
renderer.apply_theme(theme.ACTIVE)
for body in system.bodies:
    renderer.set_terrain(body.id, body.terrain)
rocket = renderer.create_sprite(sprites.albedo, sprites.normal, sprites.emissive)

# every frame
renderer.begin_frame(camera, real_seconds, sun=star_position)
renderer.draw_background()
renderer.draw_body(body.id, body.visual, body_position, body.radius, is_star=body.is_star)   # far to near
renderer.draw_polyline(points, (r, g, b, a), width_px=2.0, origin=body_position)   # space="screen" for UI pixels
renderer.draw_sprite(rocket, vessel_position, vessel.angle, size_m, pivot=(px, py))
renderer.draw_particles(particles, origin=body_position)
renderer.end_frame(ui_surface)
win.flip()
```

## Try it

```
.venv/bin/python tools/render_showcase.py --out /tmp/fl_render   # eight PNGs from fake data there, plus frame times
.venv/bin/python tools/render_showcase.py --check                # geometry self-check
```

Without `--out` the pictures go to `$FAR_LANTERN_RENDER_OUT`, else
`<system temp>/far_lantern/build/render`.

## Files

| File | What it is |
|---|---|
| `renderer.py` | `Renderer`, the public object; `sun_shade()` |
| `camera.py` | `Camera` (pure Python) |
| `particles.py` | `ParticleSystem` and the effect recipes (pure numpy, no GL): exhaust, smoke, the `BURSTS` table, Red Dust's `STORM_DUST`, Marmalade's `MARMALADE_*` tables (below) |
| `frame.py` | where world coordinates become pixels, in double precision |
| `background_pass.py`, `body_pass.py`, `sprite_pass.py`, `line_pass.py`, `particle_pass.py` | one small class per kind of thing drawn |
| `post.py` | render targets, bloom, final pass, UI composite |
| `gl_utils.py`, `window.py` | shader loading; optional window helper |
| `shaders/` | all the GLSL, one file per pass |

Tunable numbers live in `game/config.py` (the "Renderer details" section), in
`game/visuals.py` (world palettes) and in the tables at the top of
`particles.py`.

Users in the game: the flight scene (`game/scenes/flight.py`,
`flight_view.py`), the workshop and the menu's box art (the same world at the
pad), story backdrops (`game/scenes/story_stage.py`), Red Dust's storm
(`game/scenes/story_overlay.py`) and Marmalade, Warm Ground's volcano
(`game/scenes/eruption.py`). The open parachute is an ordinary lit
sprite (`game.art.render_canopy`) placed at each of `World.canopies()`.

## Marmalade's tables

Marmalade, the volcano next door to Warm Ground's camp
(`game/scenes/eruption.py`), has her own recipes at the top of
`particles.py`, one list of layers for each stage of the story clock:

- `MARMALADE_ASLEEP`: from the start, a lazy sulphur puff now and then.
- `MARMALADE_STIRRING`: the clock's last minute: harder puffs, embers and a
  glow. Their rates rise with her heat, from 35 % to all of it at 00:00.
- `MARMALADE_WAKES`: once, at 00:00: two shock rings, a flash, a spray of
  lava bombs and sulphur puffs thrown out low.
- `MARMALADE_ERUPTION`: then on and on: the first blast (a tall jet that
  dies away), the column, the gold umbrella, sulphur haze and bombs. Its
  rates swell and ebb together (`MARMALADE_PULSE`: period 3.1 s, share
  0.22).

Every particle is born at her caldera and thrown out along her "up" (her
ground's normal). `eruption.py` pulls it back toward Io's centre each frame
and stops it just under the ground at her foot, so a fan of equal speeds
draws the fountain dome. Units are metres (at the camp's framing), m/s,
seconds and linear RGBA (HDR above 1). A layer's fields:

| Field | Means |
|---|---|
| `rate` or `n` | Particles a second, for a layer that streams; `n` particles at once, for a burst (`MARMALADE_WAKES`) |
| `speed` | (min, max) m/s |
| `cone` | (min, max) degrees off her up |
| `life` | (min, max) seconds. With `land=True` it is a share of each particle's own flight, up and back to her foot: under 1 it fades before it lands (a glint), over 1 it splashes and rolls a little (a bomb) |
| `size` | (start min, start max, end multiplier), in metres at the camp's framing |
| `gravity` | A multiplier on Io's pull: 1 is a free arc, 0 floats, below 0 rises |
| `away` | The share thrown to her far side from the camp (0.5 when left out; her bombs 0.75) |
| `grow` | Which of her three particle systems it joins: `"soft"` (puffs, the column), `"fine"` (dots and glints) or `"fixed"` (the rings, already big) |
| `delay` | Seconds after she wakes: when a burst fires, or when an eruption layer starts |
| `ramp` | Seconds an eruption layer takes to reach its full rate |
| `until` | (fade from, stop at), seconds after she wakes: the layer dies away between them. Only the first blast has it, and a quiet waking (the climb) leaves the first blast out |

The other fields (`c0`, `c1`, `drag`, `additive`, `shape`, `fade_in`,
`streak`) are passed to `ParticleSystem.emit` and mean what they mean there.

**Sizes and the zoom.** `MARMALADE_SYSTEMS` gives each system a capacity
(soft 1200, fine 2800, fixed 16) and how its particles grow as the view
widens: every size is multiplied by `(MARMALADE_REF_ZOOM / zoom) ** grow`,
held between 1 and `most`. `MARMALADE_REF_ZOOM` is 28 px a metre, the camp
scene's framing, and `zoom` is the camera's px a metre. Closer in than the
camp's framing nothing shrinks. Zoomed out, the dots grow most (`fine`: grow
0.85, at most 14 times), the puffs less (`soft`: 0.60, at most 8) and the
rings not at all (`fixed`), so she still reads from orbit. Particles already
in the air are resized when the zoom changes. The systems are drawn soft,
then fine, then fixed.
