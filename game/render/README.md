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
| `particles.py` | `ParticleSystem` and the effect recipes (pure numpy, no GL): exhaust, smoke, the `BURSTS` table, Red Dust's `STORM_DUST` |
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
pad), story backdrops (`game/scenes/story_stage.py`) and Red Dust's storm
(`game/scenes/story_overlay.py`). The open parachute is an ordinary lit
sprite (`game.art.render_canopy`) placed at each of `World.canopies()`.
