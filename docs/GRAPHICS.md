# Graphics

How the picture is made, how to change it, and what it costs.

The picture has two layers. The **world** (planets, atmospheres, rockets,
exhaust, lines) is drawn by the moderngl renderer in HDR; sections 1 to 13
are about it. The **interface** (the HUD, the workshop, the cards, the menu,
story dialogue) is pixel art in one visual world, *Sprue and Decals*,
drawn on one integer pixel grid onto a pygame Surface that the renderer
composites on top; [section 14](#14-the-interface-the-pixel-grid-and-the-kit)
is about the grid and the kit. The visual system's tokens and components are
written up in [DESIGN.md](../DESIGN.md) at the project root, the direction
contract is
[.impeccable/surfaces/game-ui.md](../.impeccable/surfaces/game-ui.md), and
why it looks this way is [handbook/design.md](handbook/design.md) section 14.

Everything on screen is drawn by code, except the six album covers the
now-playing notice shows (`assets/music/art/`). The pixel font is bundled too
(`assets/fonts/Jersey10-Regular.ttf`). The
renderer lives in `game/render/` and is the only part of the game that talks
to OpenGL.
Scenes use it through the frozen interface in
[ARCHITECTURE.md](ARCHITECTURE.md) section 4.2 (`Camera`, `Renderer`,
`ParticleSystem`). Why a GPU pipeline at all, and how to back out of that
choice, is in [DECISIONS.md](DECISIONS.md).

To see it without the rest of the game:

```
.venv/bin/python tools/render_showcase.py --out /tmp/fl_render   # saves eight PNGs there and prints frame times
.venv/bin/python tools/render_showcase.py --check                # geometry self-check, no images
```

Without `--out` the pictures go to `$FAR_LANTERN_RENDER_OUT`, else
`<system temp>/far_lantern/build/render`, the same convention as the other
tools.

The showcase uses fake data only (hand-placed circles and a placeholder rocket
drawn in the tool), always in a hidden window. It is also the shortest complete
example of driving `game.render`.

## Contents

1. [The pipeline](#1-the-pipeline)
2. [Ground rules](#2-ground-rules)
3. [The passes and their uniforms](#3-the-passes-and-their-uniforms)
4. [How a world is drawn](#4-how-a-world-is-drawn)
5. [BodyVisual: what each field does](#5-bodyvisual-what-each-field-does)
6. [Particles](#6-particles)
7. [How to add things](#7-how-to-add-things)
8. [Quality knobs](#8-quality-knobs)
9. [Measured performance](#9-measured-performance)
10. [High-DPI](#10-high-dpi)
11. [What is in the build](#11-what-is-in-the-build)
12. [Known limitations](#12-known-limitations)
13. [Changing direction](#13-changing-direction)
14. [The interface: the pixel grid and the kit](#14-the-interface-the-pixel-grid-and-the-kit)

## 1. The pipeline

```
                    Scene calls, in order                         Where it happens
                    ---------------------                         ----------------
 begin_frame(camera, time, sun) ................................. renderer.py, frame.py
      |   clear the HDR scene target to the colour of space
      v
 +--------------------------------------------------------------------------------+
 |  SCENE TARGET   RGBA16F, linear light, window size x config.RENDER_SCALE         |
 |                                                                                  |
 |  draw_background()   space + nebula (baked once) + 3 star layers   background.frag
 |  draw_body() x N     one screen-clipped quad per world or star     body.frag / star.frag
 |  draw_polyline() x N glowing constant-width lines                  line.vert/.frag
 |  draw_sprite() x N   lit quads: albedo + normal + emissive         sprite.vert/.frag
 |  draw_particles()    instanced soft discs, world or screen space   particle.vert/.frag
 +--------------------------------------------------------------------------------+
      |
      v  end_frame(ui)                                             post.py
 +----------------------------+
 |  BLOOM                     |   threshold + 13-tap downsample, 6 levels
 |  1/2 -> 1/4 -> ... -> 1/64 |   (bloom_down.frag), then tent upsample back up,
 |  and back up to 1/2        |   each level mixing in the blurrier one (bloom_up.frag)
 +----------------------------+
      |
      v
 +--------------------------------------------------------------------------------+
 |  FINAL PASS (final.frag), drawn at the output size                               |
 |  shake offset -> colour fringe -> + bloom -> lens glow -> exposure -> tonemap    |
 |  -> vignette -> flash -> sRGB -> grain -> UI Surface on top -> dither            |
 +--------------------------------------------------------------------------------+
      |
      v
  FRAME TEXTURE  RGBA8, drawable size  ---- read_pixels() returns this as a Surface
      |
      v  present.frag
  WINDOW FRAMEBUFFER   (the caller flips)
```

Three sizes are involved and they are independent:

| Size | What | Set by |
|---|---|---|
| window size | UI pixels: the UI Surface, the Camera, mouse coordinates | `Renderer(ctx, size)` |
| internal size | the HDR scene target | window size x `config.RENDER_SCALE` |
| drawable size | the window's real framebuffer and the frame texture | read from `ctx.screen`; differs from the window size only in high-DPI mode |

Line widths, star sizes and minimum body sizes are defined in window pixels and
scaled, so the composition is identical at any `RENDER_SCALE`; only sharpness
changes.

### Files

| File | Role |
|---|---|
| `renderer.py` | `Renderer`: the public object. Owns the passes, holds the public knobs. Also `sun_shade()`. |
| `camera.py` | `Camera`: world <-> screen maths in doubles. |
| `frame.py` | `FrameState`: where world coordinates become pixels (the camera is subtracted here). |
| `background_pass.py` | Bakes the nebula texture, draws space and stars. |
| `body_pass.py` | Turns a `BodyVisual` into uniforms; terrain textures; scissoring. |
| `sprite_pass.py` | `SpriteHandle`, texture upload, lit sprite drawing. |
| `line_pass.py` | Builds polyline triangle strips with numpy and draws them. |
| `particles.py` | `ParticleSystem`: pure numpy, no GL. The effect recipes are data tables here. |
| `particle_pass.py` | The one instanced draw call per particle system. |
| `post.py` | Render targets, bloom chain, final pass, UI upload, `read()`. |
| `gl_utils.py` | Shader loading (`#include`, quality `#define`s), uniform cache. |
| `window.py` | Optional `create_window()` helper with the verified GL attributes. |
| `shaders/` | All GLSL. `lib_noise.glsl` and `lib_common.glsl` are shared via `#include`. |

## 2. Ground rules

- **Linear light, HDR.** Colours are linear RGB floats. Values above 1 are
  meaningful: they are what the bloom pass picks up. sRGB appears in exactly
  two places: sprite textures (decoded in `sprite.frag`) and the final encode.
- **Premultiplied alpha everywhere in the scene.** Every scene shader outputs
  `(light added, how much it hides)`. One blend mode (`ONE, ONE_MINUS_SRC_ALPHA`)
  then covers opaque ground (alpha 1), pure glow (alpha 0) and everything in
  between, so a single particle buffer can mix fire and smoke, and an
  atmosphere can add its own light while dimming the stars behind it.
- **Precision.** `pos` and `points` arguments are absolute world coordinates as
  Python floats. `FrameState.to_px` subtracts the camera in double precision;
  shaders only ever see small pixel offsets. The self-check places a point
  20,000 km from the origin, with the view rotated, and requires it to land on
  the pixel `Camera.world_to_screen` predicts.
- **One sun.** `begin_frame(camera, time, sun)` gets the star's world position.
  Each world and each sprite is lit from its own position toward that point.
  `sun=None` gives a fixed light from the upper left (for a menu; both scenes
  pass the real sun).
- **Draw order is the caller's.** Nothing is depth-sorted. Draw far to near:
  background, the star, worlds (the one the camera is near last), lines,
  sprites, particles.
- **`time` should be real seconds**, not warped simulation time, or the clouds
  race under time warp. It wraps every hour inside the shaders.

### A frame, in code

```python
renderer.begin_frame(camera, real_time, sun=star.position_at(t))
renderer.draw_background()
for body in bodies_far_to_near:
    renderer.draw_body(body.id, body.visual, body.position_at(t), body.radius, is_star=body.is_star)
renderer.draw_polyline(patch.points, theme.linear(theme.ACTIVE.orbit_line) + (0.9,),
                       width_px=2.0, origin=body_pos)          # points relative to the body
shade = sun_shade(vessel_pos, sun, [(b_pos, b.radius) for ...])   # 0 in a world's shadow
renderer.draw_sprite(sprite, vessel_pos, vessel.angle, size_m, pivot=(px, py), shade=shade,
                     glow=(1.6 * throttle, 0.9 * throttle, 0.35 * throttle))
renderer.draw_particles(particles, origin=body_pos)            # particles live in body-relative metres
renderer.draw_particles(hud_flame, space="screen")             # UI pixels; still blooms
renderer.end_frame(ui_surface)
pygame.display.flip()
```

Once at start-up: `renderer.apply_theme(theme.ACTIVE)` (the renderer does not
import `game.theme` itself) and `renderer.set_terrain(body.id, body.terrain)`
for every body. Call `set_terrain` again whenever a terrain array is edited.

Sprite `pivot` is the point of the sprite that sits at `pos`, as fractions of
its size: x from the left edge, **y from the tail** (the grid convention, +y
toward the nose). For a vessel: `((com_gx - min_gx) / cells_wide,
(com_gy - min_gy) / cells_tall)`.

## 3. The passes and their uniforms

Uniform names are exactly what the shader files use. All are set from Python
every draw; there is no hidden state.

### 3.1 Background (`nebula.frag`, `background.frag`)

The sky sits at infinity. A pixel's sky coordinate is its offset from the
screen centre in screen heights, rotated by the camera rotation and nudged by a
tiny parallax offset (`config.STAR_PARALLAX` screen heights per metre). Zoom
never enters, so stars do not scale. Each star is a gaussian at least about 1.3
pixels wide, which keeps them from flickering as the view turns (measured: the
total star light in view changes by 0.06 % across a slow rotation).

The nebula is the expensive part (domain-warped noise, five lookups deep) and
it never changes, so `nebula.frag` bakes space plus nebula into a square
RGBA16F texture once. It is re-baked only if the parallax drift carries the
view within reach of its edge, or the colours change.

| Uniform | Meaning |
|---|---|
| `u_res` | target size in pixels |
| `u_rot` | camera rotation as (cos, sin) |
| `u_offset` | parallax offset in screen heights |
| `u_time` | seconds, for a gentle twinkle on the brightest stars |
| `u_nebula`, `u_neb_centre`, `u_neb_extent` | the baked texture and the patch of sky it covers |
| `u_star_density`, `u_star_brightness` | `config.STAR_DENSITY`, `config.STAR_BRIGHTNESS` |
| bake only: `u_space`, `u_neb_a/b/c`, `u_neb_strength`, `u_texel` | colours from the theme, `config.NEBULA_STRENGTH` |

Three star layers: many faint (64 cells per screen height), fewer brighter
(27), and a handful of bright ones (7) that are HDR and pick up a soft glow
from bloom. Brightness is `hash ^ power` (a power law), colour comes from a
five-stop stellar ramp leaning slightly warm.

### 3.2 Worlds (`body.frag`) and stars (`star.frag`)

One fullscreen triangle per body, scissored to the body's bounding box clipped
to the screen. See section 4 for what the shader does.

| Group | Uniforms |
|---|---|
| Placement | `u_center` (px), `u_radius` (px), `u_ppm` (px per metre), `u_radius_m`, `u_rot`, `u_time` |
| Zoom-dependent | `u_detail` and `u_closeup` (0..1 close-up fades), `u_band_depth` (m), `u_hill_shift`, `u_hills`, `u_sky_clouds`, `u_marker` |
| Light | `u_sun2` (unit direction to the sun), `u_sun_tilt`, `u_sun_color`, `u_ambient` |
| From `BodyVisual` | `u_seed`, `u_c_deep/low/high/peak/soil`, `u_sea`, `u_rough`, `u_fscale`, `u_banding`, `u_craters`, `u_cloud_cover`, `u_cloud_color`, `u_atm_color`, `u_atm_density`, `u_atm_height`, `u_emissive`, `u_emissive_strength`, `u_emissive_style`, `u_ring_in/out`, `u_ring_color`, `u_ring_tilt`, `u_ring_squash`, `u_awaken` |
| Terrain | `u_terrain` (N x 1 R32F texture, metres), `u_terrain_on`, `u_terrain_range` |

`star.frag` uses the placement uniforms, the four surface colours,
`u_emissive`, `u_emissive_strength`, `u_atm_color` and `u_atm_density` (corona
tint and strength), and `u_extent` (corona reach, `config.STAR_CORONA_RADII`).

### 3.3 Sprites (`sprite.vert`, `sprite.frag`)

A quad built in the vertex shader from `u_origin` (where the pivot lands, px),
`u_ax` and `u_ay` (the sprite's width and height as pixel vectors) and
`u_pivot`. Textures are mipmapped with trilinear and 8x anisotropic filtering
and a small negative LOD bias, so sprites stay crisp from map zoom to close-up.
Colour textures are premultiplied on upload, which is what keeps their mipmaps
free of fringes.

| Uniform | Meaning |
|---|---|
| `u_albedo`, `u_normal`, `u_emissive` | textures; `u_has_normal`, `u_has_emissive` switch the optional two |
| `u_light` | unit light direction in the sprite's own frame (x right, y toward the nose, z toward the viewer) |
| `u_sun_color`, `u_ambient` | direct and fill light |
| `u_shade` | multiplies direct light and specular (0 in eclipse) |
| `u_glow` | extra coloured light from the tail, fading up the hull (engine light) |
| `u_emissive_gain`, `u_specular`, `u_lod_bias` | `config.SPRITE_EMISSIVE_GAIN`, `config.SPRITE_SPECULAR`, -0.5 |

Shading is wrapped diffuse + soft specular + indigo ambient + a rim term on
edge-facing normals + the tail glow, then emissive added as HDR.

### 3.4 Polylines (`line.vert`, `line.frag`)

Points become pixels on the CPU (doubles), are extruded into a mitred triangle
strip with numpy, and uploaded to one reusable buffer.

| Uniform | Meaning |
|---|---|
| `u_color` | linear RGBA; rgb already multiplied by `config.LINE_HDR_GAIN` |
| `u_half_width` | core half-width in pixels |
| `u_glow_sigma`, `u_glow` | width and strength of the soft skirt (`config.LINE_GLOW`) |
| `u_dash` | (dash, gap) pixels, 0 = solid (`config.LINE_DASH_PX`) |
| `u_total`, `u_fade` | total length, and how transparent the far end gets (the optional `fade` argument) |

### 3.5 Particles (`particle.vert`, `particle.frag`)

One instanced draw call per `ParticleSystem`. Per instance: position (px),
radius (px), RGBA, blend (0 additive .. 1 covering), shape (disc, ring, puff)
and a streak vector that stretches the disc into an ellipse. Only uniform:
`u_res`.

### 3.6 Bloom (`bloom_down.frag`, `bloom_up.frag`)

| Uniform | Meaning |
|---|---|
| `u_src`, `u_texel` | source level and its texel size |
| `u_prefilter`, `u_threshold`, `u_knee` | first pass only: soft threshold (`config.BLOOM_THRESHOLD`, `config.BLOOM_KNEE`) |
| `u_scatter` | upsample: how much of the blurrier level each level takes (`config.BLOOM_SCATTER`) |

The 13-tap downsample is stable under motion; the first pass also weights
samples so one very bright pixel cannot dominate (no pulsing glow from a small
spark). The upsample writes its mix amount as alpha and is drawn with normal
blending, so each level becomes `mix(level, blurrier level, scatter)`. Total
energy stays constant however many levels there are, which is why the glow is
wide without being harsh.

### 3.7 Final (`final.frag`)

| Uniform | Meaning |
|---|---|
| `u_scene`, `u_bloom`, `u_ui`, `u_has_ui` | inputs |
| `u_shake` | `Renderer.shake` converted to uv units |
| `u_chroma` | colour fringe at the corners: `POST_CHROMA` + `POST_CHROMA_KICK` x flash + 0.6 x shake length, in pixels |
| `u_exposure`, `u_bloom_strength` | `Renderer.exposure`, `Renderer.bloom_strength` |
| `u_flash`, `u_flash_color` | `Renderer.flash`, a warm white |
| `u_vignette`, `u_vignette_tint` | `config.POST_VIGNETTE`; corners darken toward a cool tint, never to black |
| `u_grain`, `u_dither`, `u_frame` | `config.POST_GRAIN`, `config.POST_DITHER`, a frame counter that animates both |
| `u_lens_pos`, `u_lens_color` | the star's screen position and colour for the lens glow (`config.POST_LENS_GLOW`) |

The tone curve is a straight line up to 0.40 and an exponential shoulder above
it. The straight part means dark and mid tones, including the indigo of space,
come out exactly as authored (the self-check measures empty space against
`theme.space`). Per-channel curves bleach bright orange toward yellow-white;
scaling by the peak channel keeps the hue but never reaches white. The shader
blends the two (55 % per-channel), so a flame core goes white-hot while its
body stays amber.

The UI Surface is composited after the sRGB encode, in display space, exactly
as pygame would blit it, so UI colours match what the UI module drew, pixel
for pixel: the pixel-art interface (section 14) arrives at window size and
is not filtered. It is
uploaded through a pixel buffer that is orphaned each frame: writing straight
into a texture the previous frame is still using made the driver wait about
1.3 ms.

Triangular dither one 8-bit step wide is added last. Without it the sky
gradients band visibly.

## 4. How a world is drawn

`body.frag` classifies each pixel by its distance from the body centre:

```
        outside the atmosphere ........ nothing (discard)
   ,-----------------------.
  /   atmosphere / sky      \   ....... halo from afar, sky up close, clouds, backdrop ridges
 |   ,-------------------.   |
 |  /  ground             \  |  ....... below radius + terrain(angle):
 | |   globe from afar,    | |          the lit sphere, or a soil cross-section in close-ups
 | |   soil band up close  | |
```

**Terrain silhouette.** `set_terrain` uploads the body's height array as an
N x 1 float texture. The shader reads the two neighbouring samples with
`texelFetch` and interpolates by hand, exactly as the sim does, so the drawn
ground and the collision ground agree (the self-check measures 0 px of error).
The limb is anti-aliased by pixel footprint, corrected for slope.

**The globe** (seen from afar). The disc is treated as a sphere: a pixel at
offset `(x, y)` in radii has the normal `(x, y, sqrt(1 - x^2 - y^2))`.
- Height: four octaves of domain-warped 3D gradient noise plus finer detail.
  Octaves fade out as their wavelength shrinks from about 6 pixels to about
  2.5, using the analytic pixel footprint on the sphere
  (`1 / (radius_px * n.z)`), so nothing shimmers when a world is small. The footprint is computed analytically
  rather than with `dFdx`, because derivatives are unreliable inside branches.
- Colour: below `sea_level` a deep-to-shallow water ramp, above it
  low -> high -> peak, with a pale beach line. Without a sea the ramp runs
  deep -> low -> high -> peak.
- Relief: the height is sampled a second time a short step toward the light;
  the difference brightens slopes that face the sun and darkens the others.
- Craters: three layers of a 3D cell grid, one crater per cell at most, each
  with a dark bowl and a lit rim. Layers fade out when their craters would be
  under a pixel or two.
- Gas bands: latitude (about a tilted pole) through two noise frequencies,
  with turbulence and one storm oval, blended in by `banding`.
- Clouds: a drifting noise layer rotating about the pole; a second lookup
  offset toward the sun gives their shadows on the ground.
- Light: a soft terminator (`smoothstep(-0.12, 0.30, n.L)`), with the light
  leaning toward the viewer (`config.SUN_TILT`) so the terminator curves. Where
  there is air the terminator band is reddened. The night side gets indigo
  ambient, never black.
- Glow: `emissive_style` 0 = clustered night lights on land, 1 = molten seas
  and cracks, 2 = thin breathing veins. All scale with `awaken`.
- Finish: limb darkening, a thin haze, and a fresnel rim of air.

**The ground band** (close-ups). Sphere shading would be a blur when the camera
is ten metres up, so near the surface the ground becomes a storybook
cross-section: a bright lip that catches the sun according to the slope,
topsoil in the surface colour, then strata in `color_soil` that follow the
terrain and thicken with depth, with pebbles. It is defined in metres (so it is
attached to the world) and fades in as it grows on screen
(`config.GROUND_BAND_PX`). Molten worlds get glowing seams in the band.

**The atmosphere**, one layer with two looks. Density falls off exponentially
from the base radius and reaches exactly zero at `atmosphere_height`.
- From afar (`u_closeup = 0`) it is a crisp bright line on the limb with a
  faint wide glow, brighter on the sun side, sunset-orange near the terminator.
- From inside (`u_closeup = 1`) the same air is sky: a tall, nearly opaque
  gradient from a pale horizon to deep colour to space. By day it hides the
  stars; as the camera climbs the pixels on screen are higher up, the air
  thins and the stars come out. At dusk it turns gold near the ground and rose
  above. At night it barely dims the stars.

`u_closeup` is the same zoom fade as the ground band, so the two change
together.

**Sky clouds** (close-ups, `config.SKY_CLOUDS_ENABLED`). Cumulus in
cross-section: the cloud deck at 19 % of the atmosphere height is divided into
cells along the ground; a slow noise picks runs of cells; each holds one round
puff; the puffs are smooth-unioned, cut flat underneath and given lumpy crowns.

**Backdrop ridges** (close-ups, `config.HILLS_ENABLED`). Two hazy silhouettes
behind the real ground, scrolling slower than it (parallax from the camera's
angle round the body). Purely cosmetic: nothing collides with them. They fade
out on bodies small enough that the horizon visibly curves.

**Rings.** A circle in a tilted plane, seen as an ellipse. The far half is
composited before the globe and the near half after it; the planet's shadow is
computed in 3D and falls across the ring.

**Awaken.** `awaken` 0 is dormant: colours pulled 82 % toward grey and tinted
cool and dim, thinner air, fewer clouds, no glow, no sea glint. 1 is fully
alive. Everything passes through one `wake()` function in the shader.

**Map view.** A world never draws smaller than `config.BODY_MIN_RADIUS_PX`
(5.5 px). Once clamped it also gets a soft glow of its own colour
(`u_marker`), at full strength once its true radius is under half of that,
so a tiny world can be found among the stars.

**Stars** (`star.frag`). An emissive disc with slow granulation (two noise
fields sliding past each other), a corona with an exponential inner part and a
wide faint outer part modulated by slow angular noise (the rays). Values are
far above 1; bloom does most of the glowing.

## 5. BodyVisual: what each field does

`game/visuals.py` is the only thing the sim and the renderer share about looks.
The renderer added four fields (all optional, appended at the end).

| Field | Effect |
|---|---|
| `kind` | Chooses the recipe in `make_visual`. The shader never reads it. |
| `seed` | Offsets every noise lookup: a different world. |
| `color_deep / low / high / peak` | The surface ramp, lowest to highest ground. |
| `sea_level` | Fraction of the height range drawn as sea (0 = none). On molten worlds the sea is lava. |
| `roughness` | Contrast of the height field and strength of the relief shading. |
| `feature_scale` | Bigger = larger continents, broader bands. |
| `banding` | 0..1 blend toward latitude bands. Above 0.5 the world counts as gas: no ground band, no ridges. |
| `craters` | Crater density and depth. |
| `cloud_cover`, `cloud_color` | The globe's cloud layer and the close-up cumulus. |
| `atmosphere_color / density / height` | Halo, sky, fresnel rim, twilight. Height in metres; should match the sim's. |
| `emissive_color`, `emissive_strength` | Night lights, lava, veins; the star's surface. |
| `ring_inner`, `ring_outer`, `ring_color` | Rings, in body radii (0 = none). |
| `awaken` | 0 dormant .. 1 alive. Driven at run time by the content layer. |
| `color_soil` (added) | The cut earth in the close-up ground band. |
| `emissive_style` (added) | 0 night lights, 1 molten seas and cracks, 2 glowing veins. |
| `ring_tilt`, `ring_squash` (added) | Direction of the ring's long axis; how edge-on it is. |

## 6. Particles

`ParticleSystem` is plain numpy (structure of arrays) and knows nothing about
OpenGL, so it can be stepped in a headless test. A system lives in whatever
frame the caller picks (the flight scene would use metres relative to the body
being orbited) and is drawn with `draw_particles(system, origin=frame_origin)`.

- `emit(...)` is fully vectorised: every argument may be a number or an array.
  `additive` may be `True` (adds light), `False` (covers what is behind) or a
  number in between.
- `emit_exhaust(x, y, angle, base_vx, base_vy, power, air, size, dt)` feeds one
  engine for one frame. Three nested flames share the particles (a short
  white-hot core, a yellow body, a long orange envelope; `EXHAUST_LAYERS`). In
  dense air the plume is a pencil and leaves pale steam; as `air` falls the
  outer layers fan out and balloon, and at `air = 0` there is no smoke.
- `emit_burst(x, y, base_vx, base_vy, kind, scale, up=None, tint=None)`:
  `"explosion"` (a warm round poof with a shockwave ring, sparks and a scatter
  of pastel motes), `"dust"`, `"sparks"`, `"puff"`, `"awaken"` (two soft
  ripples, a bloom of light and a ring of rising motes). The recipes are the
  `BURSTS` table.
- `update(dt, gravity, ground=None)`: `ground=(cx, cy, radius)` gives a round
  floor; particles that reach it spill sideways, so exhaust splashes across the
  pad instead of sinking into it.
- `space="screen"` on `draw_particles` means positions and sizes are UI pixels.
  They are still drawn before post-processing, so a HUD flame blooms.
  `draw_polyline` takes the same `space` argument.
- **Red Dust's storm** is its own `ParticleSystem` of soft dust puffs, run by
  `Storm` in `game/scenes/story_overlay.py`; its look (capacity, rate, life,
  sizes, colours, drift) is the `STORM_DUST` table in `particles.py`.

## 7. How to add things

### A new world kind

1. Add the name to `VISUAL_KINDS` in `game/visuals.py` and a branch in
   `make_visual` that returns a `BodyVisual` with your colours. That is usually
   all: the shader is driven by the fields, not by the kind.
2. Add it to the grid in `tools/render_showcase.py` (`compose_kinds`) and look
   at it.
3. Only if the existing fields cannot express the look: add a field with a
   default to `BodyVisual`, pass it as a uniform in `body_pass.py`
   (`_draw_world`), declare the uniform in `body.frag` and use it. Unknown
   uniforms are skipped silently, so the order of those edits does not matter.

### A new post effect

Everything screen-wide lives in `shaders/final.frag`. Add a uniform, set it in
`PostChain.run` (`post.py`), and if scenes should drive it add a plain
attribute on `Renderer` and a field on `PostParams`. Effects that distort the
picture go before the scene is sampled (next to the shake and fringe lines);
effects that tint it go after the tonemap. Heat shimmer would be the former: a
few `(position, radius, strength)` sources offsetting `suv` with animated noise.

### A new particle effect

Add an entry to `BURSTS` in `particles.py` (the table header explains every
key), then call `emit_burst(..., "your_kind")`. For something continuous, copy
the shape of `emit_exhaust`. A new particle shape is one branch in
`particle.frag` plus a `SHAPE_*` constant.

### A new scene primitive

Copy the smallest pass (`line_pass.py`): a class that owns a program, sets
uniforms through `Uniforms.set`, and draws. Give it a method on `Renderer`.
Output premultiplied colour and it composes with everything else.

### Re-skinning

Colours of space, nebula, sun and fill light come from the theme through
`renderer.apply_theme(theme.ACTIVE)`. World palettes are in `make_visual`.
Bloom, grain, vignette and the rest are constants in `game/config.py`.
Exhaust, smoke, storm and burst colours are literals in `EXHAUST_LAYERS`,
`SMOKE_COLOR`, `STORM_DUST`, `PASTEL` and `BURSTS` in `particles.py`; the theme's
`flame_*` and `smoke` roles do not reach them. The flash colour and the
vignette tint are literals in `PostChain.run` (`post.py`), and the engine
light on the hull is `ENGINE_GLOW` in `game/scenes/tuning.py`.

## 8. Quality knobs

All in `game/config.py`. The first three are the ones to reach for on a slow
machine.

| Constant | Default | Effect |
|---|---|---|
| `RENDER_SCALE` | 1.0 | Internal resolution as a multiple of the window. 0.5 quarters the shading cost; the UI stays crisp. Call `renderer.resize(size)` after changing it at run time. |
| `RENDER_QUALITY` | 2 | 0 / 1 / 2: noise octaves for surfaces (3 / 5 / 6), clouds (2 / 3 / 4) and nebula (3 / 4 / 5), and the nebula texture size. Coastlines stay put across levels; only fine detail changes. |
| `BLOOM_ENABLED` | True | Off skips the whole bloom chain (and the lens glow). |
| `BLOOM_STRENGTH`, `BLOOM_THRESHOLD`, `BLOOM_KNEE`, `BLOOM_LEVELS`, `BLOOM_SCATTER` | 0.55, 0.9, 0.7, 6, 0.68 | How much glows, from what brightness, how softly, how wide. |
| `POST_EXPOSURE` | 1.0 | Starting value of `Renderer.exposure`. |
| `POST_GRAIN`, `POST_VIGNETTE`, `POST_DITHER` | 0.035, 0.35, 1.0 | Film finish. Keep the dither on. |
| `POST_CHROMA`, `POST_CHROMA_KICK` | 0.5, 5.0 | Colour fringing at rest, and extra at flash = 1 (pixels at the corners). |
| `POST_LENS_GLOW` | 0.16 | Veil of light round the star. |
| `SUN_INTENSITY`, `SUN_WARMTH`, `SUN_TILT` | 1.25, 0.45, 0.38 | Brightness and warmth of sunlight on surfaces; how far the light leans toward the viewer. |
| `AMBIENT_GAIN_BODY`, `AMBIENT_GAIN_SPRITE` | 2.2, 3.2 | How readable night sides and shadowed hulls are. |
| `NEBULA_STRENGTH`, `STAR_DENSITY`, `STAR_BRIGHTNESS`, `STAR_PARALLAX` | 0.75, 1.0, 1.0, 2e-6 | The backdrop. |
| `BODY_MIN_RADIUS_PX`, `STAR_MIN_RADIUS_PX`, `STAR_CORONA_RADII` | 5.5, 6.5, 7.0 | Map-view visibility. |
| `GROUND_BAND_DEPTH`, `GROUND_BAND_PX` | 0.10, (90, 220) | Depth of the soil band and when it fades in. |
| `HILLS_ENABLED`, `SKY_CLOUDS_ENABLED` | True, True | Close-up decoration. |
| `LINE_HDR_GAIN`, `LINE_GLOW`, `LINE_DASH_PX` | 1.5, 0.30, (9, 7) | Trajectory lines. |
| `SPRITE_EMISSIVE_GAIN`, `SPRITE_SPECULAR` | 3.5, 0.22 | Window glow and hull highlight. |
| `PARTICLE_CAPACITY`, `EXHAUST_RATE`, `EXHAUST_SPEED`, `EXHAUST_HALF_ANGLE_DEG` | 4096, 420, 26, (3.5, 34) | Particle budget and plume shape. |
| `HIGH_DPI` | False | See section 10. |

Run-time knobs on the `Renderer` object: `exposure`, `bloom_strength`, `flash`,
`shake`, `sun_color`, `ambient_color`, `space_color`, `nebula_colors`.

## 9. Measured performance

Apple M3 Pro, macOS, OpenGL 4.1 (Metal), 1280x720, `tools/render_showcase.py`.
Times are wall-clock milliseconds per frame over 120 frames with `ctx.finish()`
after every frame (so they include GPU time), UI Surface upload included.
Other work was running on the machine, so read them as plus or minus 0.5 ms.

| Configuration | Pad | Orbit |
|---|---|---|
| Default (scale 1.0, quality 2) | 2.0 | 2.4 |
| `RENDER_SCALE` 0.5 | 1.5 | 1.8 to 2.9 |
| `RENDER_SCALE` 2.0 (2560x1440 internal) | 4.1 | 5.3 |
| `RENDER_QUALITY` 0 | 1.9 | 2.3 |
| `RENDER_QUALITY` 1 | 1.9 | 2.3 |
| High-DPI window, scale 2.0 (2560x1440 out) | 4.6 | 5.5 |

The review could not reproduce the two `RENDER_QUALITY` rows on a machine
shared with other work (three repeats gave 2.1 to 4.7 ms, quality 2 no slower
than 0); the default and `RENDER_SCALE` rows did reproduce.

The target was "comfortably under 8 ms"; the default is about a quarter of
that. A deliberately heavy frame (2,400 particles from four engines and
repeated bursts, twelve 600-point dashed lines, six sprites, eight bodies, UI)
took 4.8 ms including the particle simulation.

Where the time goes in the default orbit frame, from GPU timer queries:
background 0.2 ms, bodies 1.1 ms, bloom plus final 0.8 ms. Python and driver
overhead (setting about 50 uniforms per body, building line strips, handing
over the UI) is 1 to 1.5 ms and is now the larger share. Two things made the biggest difference:
baking the nebula (the backdrop fell from 1.3 ms to 0.2 ms) and uploading the
UI through an orphaned pixel buffer (1.3 ms saved).

On a much weaker GPU the cost is fill rate in `body.frag`; `RENDER_SCALE` is
the lever. None of this has been measured on anything but the M3 Pro.

## 10. High-DPI

Question: can a Retina-resolution GL drawable be requested robustly from
pygame-ce on macOS? Tested with pygame-ce 2.5.8 (SDL 2.32.10) on a Retina
MacBook, hidden windows.

| Method | Window | Drawable | Verdict |
|---|---|---|---|
| `pygame.display.set_mode(size, OPENGL \| DOUBLEBUF)` | 640x360 | 640x360 | Always 1x. There is no high-DPI flag for `set_mode`, and the library exposes no environment variable for it. |
| `pygame.Window(title, size, opengl=True, allow_high_dpi=True)` | 640x360 | 1280x720 | Works, and `moderngl.create_context()` attaches to it. |

The second path works but is not a drop-in replacement, because no display
surface exists:

- `Surface.convert()` and `Surface.convert_alpha()` raise ("No convert format
  has been set"). Any module that calls them breaks.
- `pygame.display.flip()` raises; you must call `window.flip()`.
- `pygame.display.get_window_size()` and `get_surface()` do not work.
- Events, mouse position (in window points, not pixels), keyboard, fonts and
  the clock are unaffected.

So it is off by default behind `config.HIGH_DPI`. `game.render.create_window`
implements both paths and returns a `GLWindow` with `ctx`, `size`,
`drawable_size` and a `flip()` that does the right thing; the renderer already
handles a drawable that differs from the window (`Renderer(ctx, size,
drawable_size)`), and the showcase and self-check pass in that mode
(`--high-dpi`). The App passes `high_dpi=None` to `create_window`, so the
constant decides (until the review it passed `False` and ignored it), and the
App already flips through the `GLWindow`; nothing in the game calls
`convert()`. To use it for real: set `HIGH_DPI = True` (measured: a
1280x720 window gets a 2560x1440 drawable and the frame reads back at that
size), and set `RENDER_SCALE = 2.0` if the GPU can afford native resolution.
No one has played in that mode. The UI Surface stays at window size and
is scaled up by the final pass, so UI text is no sharper than at 1x unless the
UI module draws at twice the size.

## 11. What is in the build

Against the technique list in [IDEAS.md](IDEAS.md) section 4:

| Technique | State |
|---|---|
| HDR bloom | In. |
| Particle exhaust and smoke, thin in air and wide in vacuum | In. |
| Procedural planet shader with atmosphere and terminator | In, for every visual kind, with rings and the awaken blend. |
| Continuous ground-to-orbit zoom | In on the render side: one shader covers a dot of a few pixels to a horizon 10 m away. The camera easing belongs to the scenes. |
| Starfield and nebula | In. Twinkle is a gentle constant on bright stars rather than tied to air density. |
| Shockwaves | In, as expanding ring particles in the explosion and awaken bursts. Not a screen distortion. |
| Screen shake, chromatic aberration | In (`Renderer.shake`, `Renderer.flash`). Hit-stop is a scene concern. |
| Engine light on hull | In (`glow` on `draw_sprite`). Light on the ground is not. |
| Lens glow on the star | In, simple: a veil whose strength follows the bloom at the star, so it fades when a world covers it. |
| Eclipse lighting | In as a helper: `sun_shade()` gives the `shade` for `draw_sprite`. |
| Glowing orbit lines | In, with dashes and a fading tail. |
| Filmic finish: tonemap, vignette, grain, dither | In. |
| Lit sprites with normal maps | In. |
| Heat shimmer | Not built. Section 7 says where it would go. |
| Re-entry plasma, gravitational lensing, sun rays, eclipse ring, rocket shadow on terrain | Not built. |

Beyond that list: the close-up ground band, cumulus clouds in the sky,
backdrop ridges, exhaust splashing on the ground, map-view glow for tiny
worlds.

## 12. Known limitations

- **Tested on one machine.** Apple M3 Pro, OpenGL 4.1 through Metal. The
  shaders are plain `#version 330` with no extensions, but other drivers have
  not been tried.
- **The 2D world and the 3D-looking globe do not quite agree.** From orbit a
  world is shaded as a sphere; the ground you land on is its limb. The surface
  noise and the terrain heightmap are independent, so the globe may show sea
  where the close-up shows soil. The cross-fade between the two (between about
  0.9 and 2.2 px/m for the home world) shows the band as a soft ring.
- **Bodies do not shadow each other.** A moon behind a planet is still lit;
  the ring does not shadow the planet. Sprites are shadowed only if the scene
  passes `shade` (use `sun_shade`).
- **No depth.** Draw order is everything. Lines drawn after bodies cross in
  front of them; sprites are always in front of sky clouds and ridges.
- **Particles know about one round floor at most.** `ground=` is a circle, not
  the terrain; on bumpy ground exhaust can dip slightly into a hill.
- **Sky clouds, ridges and the ground band are cosmetic.** Nothing collides
  with them and the sim does not know they exist.
- **Thin atmospheres show stars by day** and look grey rather than blue. That
  follows from the density model and reads as "thin air", but it may surprise.
- **`time` wraps every 3600 s** inside the shaders; clouds jump once an hour.
- **High-DPI is opt-in** and upscales the UI (section 10).
- **Close-up clouds are sized from the atmosphere height.** A very low
  atmosphere gives very small clouds.
- **Uniform upload is per draw.** About 50 Python-level uniform sets per body.
  Fine for a dozen bodies; a uniform block would be the fix for a hundred.

## 13. Changing direction

| If we decide to... | Do this | Leave alone |
|---|---|---|
| Re-skin after the theme is announced | New `Theme`, `apply_theme`; adjust `make_visual` palettes; the particle colour tables in `particles.py`; `ENGINE_GLOW` in `game/scenes/tuning.py` | shaders |
| Drop or change the "worlds wake up" hook | Leave `awaken` at 1.0; the shader path costs nothing | everything |
| Make it flatter or more graphic | Quantise in `land_ramp` / `ground_band` in `body.frag`; turn bloom and grain down in config | the pipeline |
| Remove the decoration | `HILLS_ENABLED`, `SKY_CLOUDS_ENABLED`, `NEBULA_STRENGTH` in config | shaders |
| Run on a weak GPU | `RENDER_SCALE` 0.5 to 0.75, `RENDER_QUALITY` 0, `BLOOM_LEVELS` 4 | code |
| Drop the GPU pipeline entirely | Replace `game/render` behind the same three classes; `particles.py` and `camera.py` are GL-free and can stay | sim, ui, scenes |
| Add a second vessel, debris, a pad | More `draw_sprite` calls; nothing is per-vessel in the renderer | renderer |
| Dig craters | Edit the terrain array, call `body.refresh_terrain()` (the sim collides with a cached copy), then `set_terrain` again (it rewrites the texture in place). Keep the craters in the session: every scene regenerates the worlds (ARCHITECTURE section 6) | shaders |

## 14. The interface: the pixel grid and the kit

The interface is drawn by `game/ui/` onto the one UI Surface the App clears
each frame; the renderer only composites it (section 3.7). It is pixel art
on **one integer grid**, so every screen has one pixel size. The rules are
the direction contract
([.impeccable/surfaces/game-ui.md](../.impeccable/surfaces/game-ui.md)),
the tokens and components are [DESIGN.md](../DESIGN.md) at the project root, and the
module's own notes are [game/ui/README.md](../game/ui/README.md).

### The grid: K and the logical canvas

Everything is laid out on a **logical canvas** of about 640x360 and scaled
up by a whole number K with nearest-neighbour (`game/ui/kit.py`):

```
K = max(1, round(window_height / 360))          kit.k_for(size); LOGICAL_HEIGHT = 360
```

| Window | K | Logical canvas |
|---|---|---|
| 1280x720 (the default) | 2 | 640x360 |
| 1024x576 | 2 | 512x288 (the tightest: layouts run out of room here) |
| 1920x1080 | 3 | 640x360 |

`kit.set_window(size)` is called once in `App.__init__` (it also tells the
fonts); there is no live resize. A piece is drawn at logical size with every
pixel on or off, scaled by K, and placed at a logical position times K
(`kit.place`, or a `kit.Pen` that draws straight onto the screen Surface in
logical coordinates). No antialiasing, gradients, blur, glass or soft
shadows: every K x K block is one colour. `tests/test_ui_hud_pixels.py`
checks the HUD on the grid at all three sizes, and `tests/test_ui_kit.py`
checks the kit (whole multiples of K, no antialiasing, notched decal
corners, stencil counters bridged, the palette's contrast).

### Type

- **Text** is Jersey 10, a pixel face with one native size (capitals 10 font
  pixels tall), rendered with antialiasing off and scaled by K
  (`fonts.pixel_face(k)`). It is first in every font chain of the active
  theme (`PIXEL_FONT` in `game/theme.py`); system fonts are only a fallback,
  with one warning, if the file is missing.
- **Big numbers and titles** are stencil glyphs drawn in code
  (`game/ui/stencil.py`): heights 10, 16 (readouts) and 24 (the clock),
  tabular digits so a running clock never shifts, and stencil bridges so no
  counter falls out of the plate.

### Colour

Colours are roles in `game/theme.py`, never literals; the active theme is
`SPRUE_AND_DECALS`. Decal blue (`decal`) with navy ink (`ink`), cool white
paper (`paper`), green-grey sprue plastic (`sprue`), hazard yellow striped
with ink (`hazard`), and **one hot red** (`hot`) rationed to what is burning
or acting now. Text drawn straight onto the world uses `sky_ink`.
`theme.CONTRAST_PAIRS` lists the pairs the interface relies on with their
minimum WCAG ratios, and a test holds them. The world's colours (space,
planets, exhaust) are the renderer's and are not pixel art.

### The kit's pieces

`game/ui/kit.py` draws the pieces every screen is made from: the **decal**
(notched corners), the **bottom strip** (registration crosses on its top
edge), the numbered **readout**, hazard bar and tape, the **keycap**, the
circled step number, the **call-out** (a leader with a filled arrowhead),
the **sprue frame** (number tab, gate stubs), the **roundel**, tick boxes,
lines, the stencil **clock decal** in its three states (normal, warning,
danger), the paper **sheet** with registration marks, and the kit-box
**lid** the menu is drawn on. Call-outs over the world or the workshop mat
go on small paper plates (`game/ui/callouts.py`) so one ink reads on any
ground. The centre of the frame belongs to the world; the interface lives
on edge strips.

### How it composes with the world

The renderer draws the world in HDR, tonemaps it, and then lays the UI
Surface on top in display space (section 3.7), so pixel art is never
bloomed, blurred or rescaled (except in the opt-in high-DPI mode, section
10, where it is upscaled). Two things cross the boundary on purpose: the
lantern flame is GPU particles in screen space (`space="screen"`) drawn
inside the jar's rectangle so it blooms behind the jar's glass, and the
workshop's held-part ghost is the world sprite at partial alpha. Labels on
the world (world names, HIGH and LOW) are drawn by the scenes onto the UI
Surface (`game/scenes/flight_labels.py`).

### Checking it

```bash
.venv/bin/python tools/ui_sheet.py --out /tmp/fl_ui              # kit pages and UI sheets at 1280x720, 1024x576, 1920x1080
.venv/bin/python tools/ui_sheet.py --out /tmp/fl_ui --bench      # also the HUD's cost per frame
.venv/bin/python tools/shots.py --out /tmp/fl_shots --size 1024x576   # the real screens at the tightest size
```

Look at all three sizes before reporting a change to the interface
([AGENTS.md](../AGENTS.md#6-checking-visual-work) section 6).
