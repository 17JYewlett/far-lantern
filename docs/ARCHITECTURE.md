# Architecture

This document is the contract between the modules: the principles, who owns
what and may import what, the conventions, and the interfaces other modules
code against. If you change an interface listed under "Frozen interfaces",
update this file in the same change and tell whoever owns the other side.

**For depth, read
[handbook/architecture_advanced.md](handbook/architecture_advanced.md)**: how
every major system works, down to the functions (the app loop, the session
and saves, the simulation, the renderer, the pixel interface kit, the
workshop, the flight scene, the report, the clock and goals, the story engine
and director, audio), with invariants, gotchas and recipes for common
changes. This file stays short so it can stay the contract.

Related docs: [DESIGN.md](DESIGN.md) (the original brief),
[handbook/design.md](handbook/design.md) (why each choice was made),
[PHYSICS.md](PHYSICS.md), [GRAPHICS.md](GRAPHICS.md),
[STORY.md](STORY.md), [DECISIONS.md](DECISIONS.md) (why things are the way
they are, and how to undo them). Each module also has a README beside its
code (`game/sim` has none; its notes are PHYSICS.md), and the root
[README](../README.md) says how to run it.

The interfaces below were frozen while the first modules were built in
parallel. Every module kept to them and added optional extras. Sections 4.6
to 4.9 were written after integration, and this file was brought up to date
with the code on 2026-11-28, after the menu, story mode, the Be Fast clock
and the pixel interface were built.

## Contents

1. [Principles](#1-principles)
2. [Map and ownership](#2-map-and-ownership)
3. [Conventions](#3-conventions)
4. [Frozen interfaces](#4-frozen-interfaces)
5. [Data flow in one frame](#5-data-flow-in-one-frame)
6. [How to change direction](#6-how-to-change-direction)

## 1. Principles

1. **The simulation is pure.** `game/sim` imports only the standard library,
   numpy, `game.config` and `game.visuals`. No pygame, no moderngl. It can be
   run and tested headless, and it is deterministic for a given seed and input.
   The same holds for `game/content` and the story engine in
   `game/content/story`.
2. **Dependencies point one way.** `scenes -> (sim, render, art, ui, audio, content, input)`.
   Those seven do not import each other, with five named exceptions: `art`
   reads the part catalogue in `game/sim/parts.py`; `content` reads sim types
   and events; the story engine reads the part catalogue, the event list, one
   orbit helper and two site angles from the sim; two UI files
   (`game/ui/dialogue.py`, `game/ui/evidence.py`) read story words and data
   from `game.content.story`; and `content` may import the pure action list
   `game/input/actions.py` (never the rest of `game/input`):
   `game/content/key_words.py` does, to know every id a key word
   (`{key:stage}`) may name, and takes the words themselves as a function
   from the scene (`game/scenes/key_text.py` builds it from the bindings).
   `game/ui` never imports `game/input`: keys reach it as data
   (`BuilderUI.set_keys`, `BuilderUI.set_labels`, and caps such as
   `"pad:xbox:south"` that `kit.keycap` draws with `game/ui/glyphs.py`). Keep
   new UI code from importing content: pass words in.
3. **Data, not code, describes content.** Parts are rows in `game/sim/parts.py`.
   Worlds are rows in `game/sim/system_gen.py`. How a world looks is a
   `BodyVisual` in `game/visuals.py`. Free-flight goals are rows in
   `game/content/goals.py`. Stories are data modules in
   `game/content/story/stories/` with their dialogue in `.story` scripts.
   Player-facing text is in `game/content/strings.py` (story labels in
   `game/content/story/text.py`), except the names and sentences listed in
   [AGENTS.md](../AGENTS.md) section 5, rule 3. Cross-module numbers and
   the feature switches are in `game/config.py`; each module's own tunables
   are in its `tuning.py` (scenes, content, story, audio), its `style.py`
   (ui, art), or a commented table at the top of the module (for example
   `game/render/particles.py`, `game/ui/kit.py`, `game/scenes/menu.py`).
4. **The sim talks through events.** It appends `SimEvent`s; scenes and the
   content layer react (particles, sound, camera shake, discoveries, goals,
   story objectives). The sim never knows what a "discovery", a "seal" or a
   "storm" is.
5. **The theme lives in one place, as far as it can.** Anything that depends
   on the jam theme or on the hook goes in `game/content`, behind a switch in
   `game/config.py`. Swapping the hook means replacing files there and then
   visiting the scenes' call sites and a few small pieces elsewhere, all
   listed in `game/content/README.md`, "Swapping the hook". The renderer
   does not change.
6. **The interface is one pixel grid.** Everything in `game/ui` is drawn at a
   logical resolution of about 800x450 at the default 1600x900 window
   (640x360 at 1280x720) and scaled by a whole number K, with
   colours from theme roles ([GRAPHICS.md](GRAPHICS.md) section 14).
7. **Everything can be screenshotted without a human.** `main.py` can jump to a
   preset situation or a story, run N frames in a hidden window and save a
   PNG; the smoke tools drive the real scenes with posted input.

## 2. Map and ownership

| Path | What it is | Imports allowed |
|---|---|---|
| `main.py` | Entry point and command-line flags | `game.app` (and `game.config`, `game.content.story.stories` for the flag choices) |
| `game/config.py` | Central tunables and the feature switches | none |
| `game/visuals.py` | `BodyVisual` and `make_visual` | stdlib |
| `game/theme.py` | Colour and font roles (`theme.ACTIVE`, the Sprue and Decals theme) | stdlib |
| `game/paths.py`, `game/window_size.py` | Where files live, in a development run and in a packaged build; the window size that fits the screen | stdlib, pygame (`window_size.py`) |
| `game/saves.py` | `SaveStore`: the small JSON save files | stdlib, `config`, `paths` |
| `game/music.py`, `game/music_player.py` | Which bundled track plays where, and the player that streams it; the now-playing notice's place | pygame, `paths`, `content.story`, `ui` |
| `game/pause.py`, `game/pause_sound.py` | The pause: the plate, its keys, the sounds that wait with it | pygame, `config`, `content.strings`, `input`, `ui`, `audio.tuning`, `scenes.flight_view` |
| `game/sim/` | Bodies and the two solar systems, orbits, vessels, the world, parachute, escape tower, injected failures, the world clock, mission rockets, autopilots | stdlib, numpy, `config`, `visuals` |
| `game/render/` | moderngl pipeline, shaders, camera, particles | pygame, moderngl, numpy, `config`, `paths`, `visuals` |
| `game/art/` | Procedural rocket-part sprites, the pad, the open canopy | pygame, numpy, `config`, `theme`, `sim.parts` |
| `game/ui/` | The pixel kit and fonts, the HUD, the workshop, the flight and story cards, the menu lid, dialogue, portraits, the evidence board, call-outs, the pads' button pictures (`glyphs.py`), the Controls page (`controls.py`) | pygame, numpy, `config`, `paths`, `theme`; `content.story` in `dialogue.py` and `evidence.py` only |
| `game/audio/` | Synthesised sound and the story murmur | pygame (`engine.py` only), numpy, `config` |
| `game/content/` | The hook, the goals and the clock, the flight report rules, the logbook, names, strings, key words (`key_words.py`: `{key:ACTION}` in a sentence) | `config`, `theme`, sim types and events, `sim.system_gen`, `input.actions` |
| `game/input/` | The controls (Stage 7.5): the action ids and their contexts (`actions.py`), every action's default keys and pad buttons and the map from each default key cap to its action (`defaults.py`), `Bindings` (`bindings.py`), the pads read from controller events (`pad.py`), the last device used and the caps to draw for it (`device.py`), pad thresholds (`tuning.py`) | pygame, `config`, stdlib; `actions.py` imports nothing (game/content may import it) |
| `game/content/story/` | The story engine (script parser, runner, flow, quests, clock, records, lint) and the four stories | its own package, `config`, `paths`, `content.key_words`, and the pure sim (`events`, `flight`, `orbit`, `parts`, `prediction`, `system_gen`, `vessel`); never pygame |
| `game/scenes/` | The scenes (menu, workshop, flight, story, story flight, the Controls page), the session, the story director, the workshop on a pad (`build_pad.py`), key words for the device in use (`key_text.py`) | everything above |
| `game/app.py` | Window, GL context, loop, scene registry and switching, Esc, the pads and the last device used | everything above (scene modules are imported lazily) |
| `assets/fonts/`, `assets/music/` | The bundled files: Jersey 10 and its licence; six music tracks and their covers | - |
| `tests/` | pytest, headless | anything. No test opens a window or a sound device (dummy SDL drivers, stand-in objects) and none creates a GL context |
| `tools/` | Smoke tests, showcases, the story lint, the sim report | anything |

Each directory has one owner at a time. Two people (or agents) can work in
parallel as long as they stay in different rows; the `.story` scripts and
`game/content/story/README.md` belong to whoever is writing the story.
Shared files (`game/config.py`, `game/content/strings.py`, `game/app.py`,
`game/scenes/tuning.py`, `game/ui/style.py`, `docs/DECISIONS.md`,
`README.md`) take small exact edits only; the rules are in
[AGENTS.md](../AGENTS.md#8-working-alongside-other-agents) section 8.

The import rules as measured from the code, and a script that checks the
purity rule, are in
[handbook/architecture_advanced.md](handbook/architecture_advanced.md#21-who-may-import-whom)
section 2.1.

## 3. Conventions

- **Units:** metres, seconds, kilograms, radians.
- **Axes:** world +y is up. Angles are counter-clockwise from +x.
- **Vessel heading:** `angle = a` means the nose points along `(cos a, sin a)`.
  A rocket standing on the pad at the top of the home world has `angle = pi/2`.
- **Reference frames:** a vessel's `x, y, vx, vy` are relative to the centre of
  the body whose sphere of influence it is in (`vessel.body`), in a
  non-rotating frame. Bodies do not spin. Absolute ("world") positions are
  obtained with `body.position_at(t)` plus the relative position. For orbit
  maths use `world.state()`, not the raw fields (the stored velocity is half
  a step behind).
- **Two clocks:** `Scene.update(dt)` gets real seconds; the sim runs in sim
  seconds (`world.time`), which warp and slow motion scale. Goal clocks and
  story flights spend sim seconds; story scenes, the camera, the HUD and the
  clouds use real seconds.
- **Build grid:** one cell is `config.CELL_M` metres. A part occupies cells
  `[gx, gx+width) x [gy, gy+height)`. +gy is toward the nose. The vessel's
  position is its centre of mass. A point at grid coordinate `(gx, gy)` maps to
  the world like this:

  ```
  right   = (gx - com_gx) * CELL_M        # metres to the right of the nose axis
  forward = (gy - com_gy) * CELL_M        # metres toward the nose
  world   = (x, y) + forward * (cos a, sin a) + right * (sin a, -cos a)
  ```
- **Terrain:** each body has `terrain`, a `float32[config.TERRAIN_SAMPLES]`
  array of heights in metres above the base radius. Sample `i` is at world
  angle `2*pi*i/N`; values between samples are linearly interpolated and the
  array wraps. Drawing reads this array through `renderer.set_terrain`;
  collision reads a cache built from it. A crater-digging mechanic edits the
  array in place, then calls `body.refresh_terrain()` (collision and
  `terrain_max`) and `renderer.set_terrain(body.id, body.terrain)` (drawing).
- **Colours:** in the renderer, linear RGB floats; values above 1 are HDR and
  will bloom. In the UI, 8-bit theme roles from `game/theme.py`, never
  literals.
- **Screen space:** pixels, origin top-left, +y down (pygame convention). The
  UI lays out in logical pixels; one logical pixel is K screen pixels
  (`kit.k_for(size)`, K = round(height / `kit.LOGICAL_HEIGHT`), 380: 2 at
  1600x900, 1280x720 and 1024x576, 3 at 1920x1080).
- **Python:** 3.12, run with `.venv/bin/python`. Type hints on public functions.

## 4. Frozen interfaces

Signatures below are the code's, checked on 2026-11-28. "Extras" are
additions other modules may rely on; they are not frozen and can grow.

### 4.1 `game/sim`

```python
# bodies.py
class Body:
    id: str; name: str
    radius: float; mu: float
    parent: Body | None
    orbit_radius: float; orbit_period: float; orbit_phase: float   # circular rail; period > 0 is counter-clockwise
    soi_radius: float                      # math.inf for the root
    atmosphere_height: float; atmosphere_density0: float; atmosphere_scale_height: float
    terrain: np.ndarray                    # float32[TERRAIN_SAMPLES]
    visual: BodyVisual
    children: list[Body]
    is_star: bool
    def position_at(self, t: float) -> tuple[float, float]      # absolute
    def velocity_at(self, t: float) -> tuple[float, float]
    def terrain_height(self, angle: float) -> float
    def surface_radius(self, angle: float) -> float             # radius + terrain_height
    def surface_normal(self, angle: float) -> tuple[float, float]
    def air_density(self, altitude: float) -> float             # altitude above base radius
    @property
    def surface_gravity(self) -> float

class SolarSystem:
    seed: int
    bodies: list[Body]      # parents before children
    root: Body              # the star
    home: Body              # where the launch pad is
    def get(self, body_id: str) -> Body
    # extras: name ("sol" or "red_dust"), pad_angle, sites, site(name) -> (Body, angle), extent,
    #   aliases (an old id such as "nib" finds the body it became: system_gen.LEGACY_IDS)

# system_gen.py
def generate_system(seed: int = config.DEFAULT_SEED, system: str = "sol") -> SolarSystem
SYSTEMS: dict[str, SystemDef]     # "sol" (SYSTEM, the Solar System) and "red_dust" (RED_DUST)
LEGACY_SYSTEMS: dict[str, str]    # {"tarn": "sol"}: the old name still builds the Solar System
```

```python
# vessel.py (RocketDesign and DesignStats live in design.py and are re-exported here)
@dataclass
class PlacedPart:
    part_id: str; gx: int; gy: int; flip: bool = False

class RocketDesign:
    name: str
    parts: list[PlacedPart]
    def copy(self) -> RocketDesign
    def part_at(self, gx: int, gy: int) -> PlacedPart | None
    def can_place(self, part_id: str, gx: int, gy: int, flip: bool = False) -> tuple[bool, str]
    def place(self, part_id: str, gx: int, gy: int, flip: bool = False) -> bool
    def remove_at(self, gx: int, gy: int) -> bool
    def validate(self) -> tuple[bool, str]            # launchable? plus a message for the player
    def stats(self, body: Body | None = None) -> DesignStats
    def bounds(self) -> tuple[int, int, int, int]     # min_gx, min_gy, max_gx (exclusive), max_gy (exclusive)
    def signature(self) -> str                        # stable key for sprite caches
    def to_dict(self) -> dict
    @classmethod
    def from_dict(cls, d: dict) -> RocketDesign

@dataclass
class DesignStats:
    wet_mass: float; dry_mass: float; fuel_mass: float
    thrust: float; twr: float; delta_v: float
    com: tuple[float, float]          # grid coordinates
    cop: tuple[float, float]          # centre of pressure, grid coordinates
    thrust_offset: float              # metres between the thrust line and the centre of mass
    height_m: float; width_m: float
    stage_count: int
    warnings: list[str]

def starter_designs() -> dict[str, RocketDesign]      # "Starter", "Explorer", "Hopper"

class Vessel:
    design: RocketDesign              # parts still attached
    body: Body
    x: float; y: float; vx: float; vy: float
    angle: float; angular_velocity: float
    throttle: float                   # what the engines are doing, 0..1
    fuel: float; fuel_capacity: float; mass: float
    landed: bool; destroyed: bool
    input_throttle: float             # written by the scene, 0..1
    input_steer: float                # written by the scene, -1..1, positive = counter-clockwise
    sas_mode: str                     # "off" | "hold" | "prograde" | "retrograde" | "up"
    def altitude(self) -> float               # above the terrain below
    def speed(self) -> float
    def vertical_speed(self) -> float
    def horizontal_speed(self) -> float
    def up_angle(self) -> float               # direction away from the body centre
    def com_grid(self) -> tuple[float, float]
    def felt_acceleration(self) -> tuple[float, float]   # (forward, left) in m/s^2, excludes gravity
    def plumes(self) -> list[Plume]
    def world_position(self, t: float) -> tuple[float, float]
    def world_velocity(self, t: float) -> tuple[float, float]
    # extras for story mode: set_cargo(kg), hanging (under a canopy), extra_plumes (escape motor, leak)

@dataclass
class Plume:                          # one running engine, for particles and light
    x: float; y: float                # nozzle position, relative to vessel.body
    angle: float                      # direction the exhaust travels
    power: float                      # 0..1
    size: float                       # nozzle width in metres
```

```python
# world.py
@dataclass
class SimEvent:
    kind: str; time: float; data: dict

@dataclass
class TrajectoryPatch:
    body_id: str
    points: list[tuple[float, float]]        # relative to that body's centre
    periapsis: tuple[float, float] | None    # position, relative to the body
    apoapsis: tuple[float, float] | None
    pe_alt: float; ap_alt: float             # above base radius; ap_alt is math.inf when escaping
    end: str                                 # "closed" | "impact" | "escape" | "encounter"

class World:                                 # World(WarpMixin, PlacementMixin, FeaturesMixin)
    system: SolarSystem
    vessel: Vessel
    debris: list[Debris]                     # dropped stages: same position/angle fields as Vessel, plus .design
    time: float
    time_scale: float                        # 1.0 normally, config.SLOW_MO_SCALE for slow motion
    warp_index: int
    def __init__(self, system: SolarSystem, design: RocketDesign, *, start_time: float = 0.0) -> None   # starts on the pad
    def step(self, real_dt: float) -> None   # advances real_dt * warp * time_scale in fixed PHYSICS_DT steps
    def drain_events(self) -> list[SimEvent]
    @property
    def warp(self) -> float
    def set_warp(self, index: int) -> tuple[bool, str]
    def stage(self) -> bool
    def predict(self, max_patches: int = 3, samples: int = 128) -> list[TrajectoryPatch]   # cached, cheap per frame
    def situation(self) -> str               # "landed" | "flying" | "suborbital" | "orbiting" | "escaping" | "crashed"
    def place_on_pad(self) -> None
    def place_in_orbit(self, body_id: str, altitude: float, ccw: bool = True, *, angle=None, drop_stages=0, fuel_fraction=None) -> None
    def place_landed(self, body_id: str, angle: float, *, drop_stages=0, fuel_fraction=None) -> None
    # extras for story mode (game/sim/parachute.py, escape.py, failure.py):
    def deploy_parachutes(self) -> str       # "open" | "armed" | "torn" | "none"   (the C key)
    def canopies(self) -> list[Canopy]       # for drawing; also chute_safe_speed(), chute_state(), chute_open()
    def fire_escape(self) -> bool            # the E key; also escape_ready(), escape_burning()
    def inject_failure(self, part_key, kind: str = "joint_leak", at_time: float | None = None) -> bool
                                             # at_time is absolute sim time; place_* and load_design clear it
```

Event kinds (the `data` keys are listed in [PHYSICS.md](PHYSICS.md) section 9
and in `EVENT_DATA` in `game/sim/events.py`): `liftoff`, `engine_on`,
`engine_off`, `fuel_out`, `staged`, `booster_dropped`, `atmo_exit`,
`atmo_enter`, `orbit_reached`, `soi_change`, `touchdown`, `landed`, `crash`,
`part_destroyed`, `tipped_over`, `debris_impact`; added by the sim
`warp_dropped` (time warp let go by itself; `data` has a stable `reason`
code); and added for story mode `chute_armed`, `chute_open`, `chute_torn`,
`chute_spent`, `escape_fired`, `escape_jettisoned`, `failure` and
`breakup`. `EVENT_KINDS` lists them all. Consumers must ignore kinds they do
not know.

Other modules of the sim with public names: `game/sim/autopilot.py`
(`GravityTurnAutopilot(world, target_altitude)` with `update(dt)`,
`TransferAutopilot`, `LandingAutopilot`, and the one-call `fly_to_orbit`,
`fly_transfer`, `fly_landing`), used by tests, presets, the story director
and both smoke tools; `game/sim/interplanetary.py` (flights between
planets: `plan_departure(world, target_id)`, `PlanetTransferAutopilot`,
`fly_interplanetary(world, target_id)`), used by the tests and
`tools/sim_report.py` to time the Land on Mars goal; `game/sim/clock.py` (the world clock:
`start_time(system, time_of_day, after=0.0)`, `day_length`,
`sun_elevation`, ...); and `game/sim/missions.py` (`mission_designs()`,
`MISSION_STARTS`, `mission_world(mission_id, seed, time_of_day=None,
start_time=None)`, `start_mission`, `fly_site_landing(world, burn_lead_deg,
timeout=300.0, chute=True, site_angle=None, burn_throttle=1.0)`,
`site_start_time(system, body_id, angle, time_of_day, after=0.0)`,
`CREW_MASS_KG`; `MissionStart` gained the optional `body`, `altitude`,
`site_angle`, `burn_throttle` and `awake`, all defaulting to the old
behaviour).

### 4.2 `game/render`

```python
# camera.py
@dataclass
class Camera:
    x: float; y: float            # world point at the screen centre (Python floats, i.e. doubles)
    zoom: float                   # pixels per metre
    rotation: float = 0.0         # 0 = world +y is screen-up
    size: tuple[int, int] = config.WINDOW_SIZE
    def set_up_direction(self, world_angle: float) -> None    # make this world direction point up on screen
    def world_to_screen(self, wx: float, wy: float) -> tuple[float, float]
    def screen_to_world(self, sx: float, sy: float) -> tuple[float, float]

# renderer.py
class Renderer:
    exposure: float; bloom_strength: float
    flash: float                  # 0..1 additive white flash; the scene decays it
    shake: tuple[float, float]    # screen offset in pixels
    def __init__(self, ctx: moderngl.Context, size: tuple[int, int], drawable_size: tuple[int, int] | None = None,
                 quality: int | None = None) -> None
    def resize(self, size: tuple[int, int], drawable_size: tuple[int, int] | None = None) -> None
    def apply_theme(self, theme) -> None                       # once at start-up: space, nebula, sun, fill light
    def create_sprite(self, albedo: Surface, normal: Surface | None = None, emissive: Surface | None = None) -> SpriteHandle
    def release_sprite(self, sprite: SpriteHandle) -> None
    def set_terrain(self, body_id: str, heights: np.ndarray) -> None
    def begin_frame(self, camera: Camera, time: float, sun: tuple[float, float] | None) -> None
    def draw_background(self) -> None
    def draw_body(self, body_id: str, visual: BodyVisual, pos: tuple[float, float], radius: float, is_star: bool = False) -> None
    def draw_polyline(self, points, color: tuple[float, float, float, float], width_px: float = 2.0, closed: bool = False,
                      dashed: bool = False, *, fade: float = 0.0, origin=(0.0, 0.0), space: str = "world") -> None
    def draw_sprite(self, sprite: SpriteHandle, pos: tuple[float, float], angle: float, size_m: tuple[float, float],
                    pivot: tuple[float, float] = (0.5, 0.5), shade: float = 1.0, glow: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None
    def draw_particles(self, particles: ParticleSystem, origin: tuple[float, float] = (0.0, 0.0), space: str = "world") -> None
    def end_frame(self, ui: Surface | None = None) -> None       # post-process, composite UI, draw to the window. Caller flips.
    def read_pixels(self) -> Surface                             # the frame just presented

# particles.py
class ParticleSystem:
    count: int
    def __init__(self, capacity: int = config.PARTICLE_CAPACITY, seed: int = 1) -> None
    def emit(self, x, y, vx, vy, life, size, color, *, size_end=None, color_end=None, drag=0.0, additive=True, ...) -> None
    def emit_exhaust(self, x, y, angle, base_vx, base_vy, power, air: float, size: float = 1.0, dt: float = 1/60) -> None
    def emit_burst(self, x, y, base_vx, base_vy, kind: str, scale: float = 1.0, *, up=None, tint=None) -> None
                                                          # "explosion" | "dust" | "sparks" | "puff" | "awaken"
    def update(self, dt: float, gravity: tuple[float, float] = (0.0, 0.0), ground=None) -> None
    def shift(self, dx: float, dy: float) -> None        # re-base after the reference frame changes
    def clear(self) -> None
```

All `pos` and `points` arguments are absolute world coordinates as Python
floats. The renderer subtracts the camera position before anything becomes a
32-bit float, so there is no jitter far from the origin. `draw_sprite`'s
`angle` is the vessel heading (nose direction); sprites are authored nose-up.
`space="screen"` on `draw_particles` and `draw_polyline` means positions are
UI pixels, which lets a HUD element (the flame in the jar) glow through the
bloom pass.

Draw order within a frame: background, bodies (far to near), polylines,
sprites, particles, then `end_frame`.

### 4.3 `game/art`

```python
@dataclass
class SpriteSet:
    albedo: Surface; normal: Surface; emissive: Surface     # same size, per-pixel alpha

def render_part(part_id: str, ppm: int = config.SPRITE_PPM, flip: bool = False) -> SpriteSet
def render_design(parts: Sequence[tuple[str, int, int, bool]], ppm: int = config.SPRITE_PPM) -> tuple[SpriteSet, tuple[int, int, int, int]]
def part_icon(part_id: str, size: int) -> Surface
def render_pad(ppm: int = config.SPRITE_PPM) -> SpriteSet
# extras: render_canopy(ppm) and CANOPY_CELLS (the open parachute), lit_preview, register_drawer, clear_cache
```

`render_design` takes `(part_id, gx, gy, flip)` tuples and returns the sprites
plus the grid bounds they cover. One cell is `ppm * CELL_M` pixels; the nose
points up in the image. Normal maps are tangent-space, `rgb = n * 0.5 + 0.5`,
+x right, +y up in the image, +z toward the viewer.

### 4.4 `game/ui`

```python
class Hud:
    lantern_rect: pygame.Rect             # where the flame instrument sits; the scene draws the flame there
    reveal: float                         # 0..1: how far the strips have slid in (the intro after LAUNCH)
    aside: float                          # 0..1: how far every piece has slid off its edge (the flight card); 1 draws nothing
    def __init__(self, size: tuple[int, int], labels: dict[str, str] | None = None) -> None
    def update(self, dt: float) -> None
    def draw(self, surface: Surface, state: HudState) -> None
    def toast(self, text: str, kind: str = "info", seconds: float = 3.0, now: bool = False,
              urgent: bool = False) -> None
                                          # now: an answer to the player's own press, up at once (game/ui/hud_toasts.py)
                                          # urgent: a call to act (a line that names a key), up on this frame
    # extras: answering() (every toast until the next update is an answer: comes up at once),
    #         urge(text, kind, seconds) (toast(..., urgent=True)), settle(dt) (update while the game is held:
    #         toasts finish moving, no reading time passes),
    #         read_s (seconds the toast up is read before a newer one takes its place; style.TOAST_MIN_READ_S,
    #         0 in a story flight), clear_toasts(), snap(), prime_title(text, sub), reserve(rects) (logical rects another layer
    #         draws over), keep_clear(rects, labels=()) (SCREEN rects of the vessel and its marker rings,
    #         and the marker labels: toasts and the title card keep clear; call every frame before draw),
    #         keep_title_off(rects) (LOGICAL rects the title card never covers, as a reserved panel:
    #         Marmalade erupting; replaces the last set, call every frame before draw; game/ui/hud_place.py),
    #         occupied() -> list[Rect] (screen rects the HUD covered on its last draw, the title card and
    #         reserved rects included)

class BuilderUI:
    grid_rect: pygame.Rect; cell_px: int
    menu_enabled: bool; reveal: float
    def __init__(self, size: tuple[int, int], icon_provider: Callable[[str, int], Surface], labels: dict[str, str] | None = None) -> None
    def handle_event(self, event) -> BuilderAction | None
    def draw(self, surface: Surface, state: BuilderState) -> None
    def grid_to_screen(self, gx: float, gy: float) -> tuple[float, float]
    def screen_to_grid(self, sx: float, sy: float) -> tuple[int, int]
    # extras: set_parts(parts), set_goals(rows, chosen), set_note_targets(targets), notify(text, seconds),
    #         part_rect(part_id), button_rect(button_id, name=None), footprint_origin(...), update(dt),
    #         set_keys({action id: keys}) (the scene's "workshop" bindings; DEFAULT_KEYS until then),
    #         set_labels(labels) (the key caps of the device in use; lays the panels out again),
    #         act(action) ("launch", "mirror", "next_goal", "prev_part", "next_part": a pad's button),
    #         pointer (a pad's pointer, screen pixels, drawn while a pad is in use; None hides it)

class ReportCard:
    def __init__(self, size: tuple[int, int] | None = None, labels: dict[str, str] | None = None) -> None
    def draw(self, surface: Surface, report: dict, t: float) -> None
    # extras: prepare(report, size), duration(report, size), layout(report, size)
```

`HudState`, `BuilderState`, `BuilderAction`, `PartInfo` and the goal rows are
plain dataclasses defined in `game/ui` (`state.py`, `builder_sheet.py`); the
scenes fill them from sim values (`game/scenes/hud_feed.py`,
`game/scenes/build_info.py`). The UI never imports the sim, and it takes
its words in through `labels` dicts and the state objects.
`ReportCard.draw` takes a plain dict (keys are listed in `game/ui/report.py`;
`game.content.report.build_report` makes one).

Story mode's screens are built from the same kit: `MenuUI` and `MenuView`
(`game/ui/menu.py`, the lid and the picker), the dialogue strip, `Typewriter`
and the story `Card` (`game/ui/dialogue.py`), portraits
(`game/ui/portraits.py`), the evidence board (`game/ui/evidence.py`) and the
paper-plate call-outs (`game/ui/callouts.py`). `game/ui/story_card.py`
(`StoryCard`) is tested but not the card on screen: `StoryScene` draws
`dialogue.Card`. Dialogue's `draw_next_hint`, `draw_choices` and `draw_card`
take optional caps (`key`, `pick`, `keys`) so a pad's button pictures can
stand in for the keyboard's.

A key cap anywhere in the kit may be a pad's button picture: a label
`"pad:<style>:<input>"` (`"pad:playstation:south"`) makes `kit.keycap` and
`hud_parts.small_key` draw `glyphs.glyph` instead of a key's name. The
Controls page is `ControlsUI` drawing a `ControlsView` (`game/ui/controls.py`):
plain rows of caps and words that `game/scenes/controls.py` fills in.

### 4.5 `game/audio`

```python
class AudioEngine:
    def __init__(self, enabled: bool = True) -> None      # silently becomes a no-op if the mixer cannot start
    def update(self, dt: float, state: AudioState) -> None
    def play(self, name: str, volume: float = 1.0) -> None
    def set_master(self, volume: float) -> None
    def stop_all(self) -> None
    # extras: play_event(kind, volume), play_murmur(samples, volume, sample_rate) (story voices), shutdown()
```

`SOUND_NAMES` (`game.audio`) lists the one-shots. Story mode's murmur is
built by `game/audio/murmur.py` (pure numpy) and played with `play_murmur`.

The bundled music is not `game/audio`'s: `game/music.py` `pick_track(app) ->
str` says which track plays now, and `game/music_player.py` `MusicPlayer`
plays it (`want(track) -> bool`, True when a new track starts and is
announced; `forget()`, `set_on(on)`, `stop()`; DECISIONS entry 76).

### 4.6 `game/app` and scenes

```python
class Scene(Protocol):                                   # game/scenes/base.py; BaseScene does nothing by default
    def enter(self, app: App, **kwargs) -> None
    def exit(self) -> None
    def handle_event(self, event: pygame.event.Event) -> None
    def update(self, dt: float) -> None                  # real seconds
    def draw(self, renderer: Renderer, ui: Surface) -> None
```

A scene may also have `notify(text, kind)` (the App uses it for messages such
as "screenshot saved", the Esc note and a pad plugged in or pulled out),
`on_escape() -> bool` (return True to use Esc up: a held part, a card, the
story picker, the Controls page; otherwise the App's own Esc rule applies,
below) and `capturing` (True while the Controls page waits for a key: the App
hands it F3 and F12, to be refused, instead of using them).

```python
class App:
    renderer: Renderer; ui: Surface; audio: AudioEngine     # what a scene draws and plays with
    session: Session                                         # what outlives a scene (4.7)
    scene: Scene | None; scene_name: str; size: tuple[int, int]
    def switch(self, name: str, **kwargs) -> None            # kwargs go to the new scene's enter()
    def has_scene(self, name: str) -> bool
    def opening_scene(self) -> str                           # --scene; "flight" for --preset; else "menu"
    def free_flight_scene(self) -> str                       # what FREE FLIGHT opens: "flight" (the cold open) or "build"
    pads: Pads                                               # the controllers (game/input/pad.py)
    tracker: Device                                          # the device used last (game/input/device.py)
    device: str                                              # what the scenes draw for: "keyboard", or a pad
                                                             # family ("playstation", "xbox", "generic"),
                                                             # after the Controls page's Button pictures
    pause: Pause                                             # the flight pause (game/pause.py)
    paused: bool                                             # True while a flight is held: no scene update
    def press_escape(self) -> None                           # the Esc key and the pad's Options / Menu:
                                                             # the scene's on_escape first, else escape()
    def escape(self) -> None                                 # Esc that the scene did not use
    def step(self, dt: float, finish: bool = False) -> tuple[float, float, float]
                                                             # one whole frame; returns update, draw, present ms
    def run(self) -> int
    def save_frame(self, path) -> Path                       # the frame just drawn, as a PNG

class AppOptions:                                            # extras added 2026-12-03 (all optional):
    pause: bool | None; pause_away: bool | None              # Esc / leaving the window pauses a flight;
                                                             # None: on unless scripted (DECISIONS entry 71)
    fit_window: bool                                         # open at the largest of config.WINDOW_SIZES
                                                             # that fits the screen (entry 73; main.py sets it)
class NoOpenGL(RuntimeError)                                 # no window or no 3.3 context: main.py says so (entry 74)
```

**Scenes.** `SCENES` in `game/app.py` maps a name to `"module:Class"`; scenes
are imported on first use:

| Name | Class | Is |
|---|---|---|
| `flight` | `game.scenes.flight:FlightScene` | free flight |
| `build` | `game.scenes.build:BuildScene` | the workshop, which is the launch pad |
| `menu` | `game.scenes.menu:MenuScene` | the title: the lid of a model-kit box |
| `stories` | `game.scenes.menu:StoryPickerScene` | the menu, opened on its story picker |
| `story` | `game.scenes.story:StoryScene` | story mode's dialogue scenes and the story card |
| `story_flight` | `game.scenes.story_flow:StoryFlightScene` | a story's flight: `FlightScene` run by a `StoryDirector` |
| `controls` | `game.scenes.controls:ControlsScene` | the Controls page: every control in three tabs, and changing them |

Scene kwargs in use: `flight` takes `preset`, `design` (a `RocketDesign` or a
starter name), `seed`, `intro`, `director`; `build` takes `design`, `seed`,
`from_flight`; `menu` takes `page` (`"main"` or `"stories"`), `design`,
`seed`, `select` (the id of the item to choose first); `controls` takes `tab`
(`"keyboard"`, `"playstation"` or `"xbox"`; default: the device used last),
`design`, `seed` (handed back to the lid); `story` takes `story`, `state`, `progress`, `resume`, `beat`;
`story_flight` takes `state`, `progress`, `seed`, `director`. Every switch
from a flight or the workshop passes `seed=self.system.seed`, so `--seed`
lasts the run. A story run is started with `start_story(app, story_id)`
(`game/scenes/menu.py`, which calls `game/scenes/story_flow.py`).

The App clears the UI surface before `Scene.draw`; a scene must not clear it
and must finish `draw` with `renderer.end_frame(ui)`. A scene that switches
scene from its own `update` must return at once. `App.switch` runs
`gc.collect()` once the new scene has entered, because a flight scene and
its helpers reference each other (DECISIONS entry 30). Scripts drive the App
with `App.step`; see "Driving the game from a script" in
`game/scenes/README.md`.

**Esc.** The App keeps Esc, F3 and F12. The pad's Options / Menu button is
Esc too: both call `App.press_escape`. Esc goes first to the scene's
`on_escape()` (the story picker and the Controls page use it to go back to
the lid; a story scene uses it to save the run and open the picker). If the scene does not
use it, `App.escape()` decides. On the lid it shows "Esc again to quit.
Your progress is saved." (`strings.MENU_QUIT_AGAIN`; a run that keeps its
saves in memory, `--fresh` or scripted, shows only "Esc again to quit.",
`strings.MENU_QUIT_AGAIN_UNSAVED`) and quits on a second
Esc within `ESC_AGAIN_S` (2.5 s); the lid's Quit row quits at once. In a
flight or a story flight (`config.PAUSE` on) it pauses: `App.step` then
skips the scene's update, so the world and a story's clock hold, and events
go to `App.pause` instead of the scene; a second Esc goes to the menu
(DECISIONS entry 71). Elsewhere, and in a flight with `config.PAUSE` off, it
shows "Esc again for the menu. Your rocket will wait." (in a story flight
"Esc again for the menu. The story waits here."; `strings.MENU_ESC_AGAIN`,
`MENU_ESC_AGAIN_STORY`) and goes to the menu on a second Esc within
`ESC_AGAIN_S`. Going to the menu keeps the session (a story run being flown
is saved and the picker opens). Scripted runs never pause unless asked
(`AppOptions(pause=True)`; `pause_away` for leaving the window).

Command line (all optional; `main.py`):

```
.venv/bin/python main.py
    --scene {flight,build,menu,stories,story,story_flight,controls}   default: the menu (story_flight is refused:
                                                        it needs a run, so use --story)
    --story NAME                                        start a story (stories.STORY_ORDER: frost_morning, red_dust,
                                                        io_eruption, round_before_tea); not with --scene or --preset
    --preset {pad,ascent,orbit,moon,landed,map,crash}   jump straight to a flight situation
    --design NAME                                       starter design to load: Starter, Explorer, Hopper (another
                                                        name is refused before the game starts)
    --seed N
    --size WxH                                          at least 320x200; default 1600x900, or the largest of
                                                        config.WINDOW_SIZES that fits the screen (game/window_size.py)
    --frames N --screenshot PATH                        run N frames, save a PNG, exit
    --hidden                                            do not show the window (needs --frames)
    --no-audio
    --fresh                                             ignore the save files and write none
```

A run with `--frames` or `--hidden` is silent, uses fixed 1/60 s steps and
keeps its saves in memory. Once the flags are checked, an error in a played
run is a crash: a box, and in a packaged build a crash note
(`main.report_crash`, DECISIONS entry 74); a scripted run lets the error
through. To add a preset, follow "Presets" in
`game/scenes/README.md`; the list above is one of the places that repeat it.

### 4.7 The session and the save files

```python
# game/saves.py
class SaveStore:
    def __init__(self, directory: str | Path | None) -> None   # None = memory only
    def read(self, name: str, default: dict | None = None) -> dict | None
    def write(self, name: str, data: dict) -> bool             # never raises; last_error says why not
    def delete(self, name: str) -> None

# game/scenes/session.py
@dataclass
class Session:
    store: SaveStore; rng: random.Random
    design: RocketDesign | None       # the rocket on the workbench
    name: NameTag                     # its generated name and mark number
    logbook: Logbook                  # flights, firsts, the height record
    awake: dict                       # Discoveries.to_dict()
    records: Records                  # Be Fast: the best time for each free-flight goal
    goal_id: str                      # the goal the player chose ("" = goals.default_goal picks)
    stories: dict                     # StoryProgress.to_dict(): endings, bests, the run in progress
    story: object | None              # the StoryFlow being played; not saved (it saves `stories`)
    clock: float; flights: int; title_shown: bool; seen_opening: bool
    borrowed: bool                    # handed over by --preset / --design: not saved until it is the player's
    bindings: Bindings                # the controls (game/input; section 4.10), from saves/controls.json
    @classmethod
    def start(cls, store: SaveStore | None = None, seed: int | None = None) -> Session
    def current_design(self) -> RocketDesign
    def adopt(self, design: RocketDesign, save: bool = True) -> RocketDesign   # save=True also clears borrowed
    def save_design(self) -> bool     # saves/last_design.json; writes nothing while borrowed
    def save_progress(self) -> bool   # saves/progress.json
    def save_controls(self) -> bool   # saves/controls.json: Bindings.to_dict() (the Controls page, after a change)
    def story_progress(self) -> StoryProgress
    def save_story(self, progress) -> bool
    def mark_opening_seen(self) -> None   # the first liftoff: later FREE FLIGHTs open the workshop
    @property
    def cold_open(self) -> bool       # should FREE FLIGHT open on the pad? (App.free_flight_scene)
```

`Session.start` leaves out whatever part of a save file is unreadable or
valid JSON of the wrong shape, as if it were missing; it never stops the
boot. `controls.json` is read with `Bindings.from_dict`, which drops an
unknown action or a bad input and keeps its default; it imports `game.input`
only when there is such a file, so `game.scenes.session` imports without
pygame. Which store a run uses is set by `App._start_session`
(`game/scenes/README.md`, "The session"): a script's `saves_dir`, else memory
for `--fresh` and for scripted runs without `FAR_LANTERN_SAVES`, else
`$FAR_LANTERN_SAVES` or `saves/`. Story flights fly in a separate in-memory
sandbox session, so free flight's state never sees them.

### 4.8 `game/content`: the report, goals and names

```python
# telemetry.py
@dataclass
class Sample: ...                     # one moment of a flight, plain numbers (the scene fills it)
class FlightRecorder:
    def __init__(self, home_id: str = "") -> None
    def reset(self, parts: int = 0, has_legs: bool = False) -> None
    def record(self, sample: Sample) -> None            # once per frame
    def note(self, event: SimEvent) -> None             # every sim event
    def note_woke(self, body_id: str) -> None
    def mark_adrift(self, time: float | None = None) -> None
    def summary(self) -> FlightSummary

# FlightSummary: plain fields, listed in telemetry.py; the ones worth knowing
# (stage_waiting, parts_dropped, parts_left, parts_lost) are in game/content/README.md

# report.py
def classify(summary: FlightSummary) -> str             # a rule id
def build_report(summary, *, name, flight_no, firsts=(), body_name="", variant=None, goal=None, splits=()) -> dict
                                                        # for ui.ReportCard; goal: the GoalResult, splits: goals met on the way

# logbook.py
class Logbook:
    def begin_flight(self) -> int
    def claim(self, summary: FlightSummary, names: Mapping[str, str] | None = None) -> list[str]
    def to_dict(self) -> dict
class Records: ...                    # best time per goal; to_dict / from_dict

# goals.py (Be Fast; switch config.FLIGHT_CLOCK)
GOALS: tuple[Goal, ...]               # Goal(id, kind, body, via): orbit, home, land_moon, wake, land_mars
class GoalTracker: ...                # watches one flight's SimEvents and runs the clock for the active goal
class Stopwatch: ...                  # free flight's clock: counts up from liftoff off the home pad
class ClockFace: ...                  # what the clock decal shows for one frame (free flight or a story)
def default_goal(records, asleep=(), chosen="") -> str
def next_goal(records, asleep=(), met=()) -> str | None   # the goal the next flight will time (GOAL_NEXT)

# names.py
class NameTag:                        # base, mark, flown
    full: str                         # "Patient Kettle Mk II"
    def reroll(self, rng=None) -> str; def rename(self, rng=None) -> str
    def note_flight(self, signature: str) -> None; def note_edit(self, signature: str) -> bool
```

The hook's interfaces (`Discoveries`, `LanternFlame`, the candle functions)
are in `game/content/README.md`.

### 4.9 `game/content/story` and the story scenes

Written after integration; not frozen, but other modules code against these:

```python
# game/content/story (pure: no pygame)
stories.STORY_ORDER                   # ("frost_morning", "red_dust", "io_eruption", "round_before_tea")
stories.get(story_id) -> Story        # cast, beats, quests, sites, endings, radio knots (model.py)
stories.listing() -> list[StoryInfo]  # what the picker shows (the tutorial only with config.TUTORIAL on)
flow.start(story_id) -> StoryState    # a new run
flow.current(state) -> Beat
flow.advance(state, outcome="done", reason=None) -> Beat | None
                                      # flow.OUTCOMES: "done" | "failed" | "skipped" | "interrupted" |
                                      # "off_target" (a soft landing away from the site: Beat.on_off_target);
                                      # reason: with "failed", the fail reason, so a route fail() counted is taken
flow.next_beat(state, outcome="done", reason=None) -> Beat | None   # the same answer, changing nothing
flow.fail(state, reason) -> Beat | None   # count a failed attempt (StoryState.failures); the beat its
                                      # route goes to (Beat.on_fail), or None: flown again
flow.route(state, reason) -> Beat | None  # that answer without counting (None once the clock's on_out decides)
StoryState.failures_on(beat_id) -> int    # a flight beat's failed attempts, whatever the reason (a hand-over offer)
Beat.targets() -> tuple[str, ...]     # every beat a beat can go to: next, branches, on_out, on_off_target, on_fail
flow.tracker(state) -> QuestTracker   # watches one flight attempt
QuestTracker.observe(events, world, *, map_view=None, real_dt=None) -> list[StoryEvent]
                                      # map_view: the map is open; real_dt: real seconds (the stalled moments)
QuestTracker.fail(reason, t) -> list[StoryEvent]   # end the flight now for a fail_on reason, from outside (story_climb: a dry tank short of orbit)
steps.done(objective, world, *, lifted, map_view) -> bool   # the teaching steps' rules (steps.py)
steps.check_quest(quest, sites=None) -> list[str]           # what is wrong with a quest, one sentence each
steps.callout_now(obj, world, sites=None), key_due(...), key_pressed(...), wait_label(...)
                                      # the step's plate; given the story's sites, a descent in tuning.DESCENTS
                                      # is handed to descent.py (DECISIONS entry 81)
descent.landing_key(world, max_speed) -> str | None   # near the ground: "softer" (W), "slower" (S),
                                      # "engine_off" (X) or None ("Gently down")
passing.SitePass().update(v, site_angle, radius, dips) -> bool   # the "passed" rule (DECISIONS entry 83)
Trigger.airborne                      # optional (quests.py): True only in the air, False only on the ground
Trigger.after_moment                  # optional (quests.py): plays only once that moment has come earlier in
                                      # the flight (quests.AFTER_MOMENTS, or an "event:", "objective:" or
                                      # "missed:" one); skipped, not used up, before it (radio_deorbit_chute)
Trigger.chute                         # optional (quests.py): plays only while World.chute_state() is this
                                      # (quests.CHUTE_STATES); skipped, not used up, otherwise. Its event carries
                                      # it (StoryEvent.chute), and the radio leaves the line out if the chute has
                                      # changed by the time it comes up (story_director.RadioLine.still; the
                                      # line it cut short then keeps its time)
Objective.throttle                    # optional (quests.py): a "throttle" step's mark, 0..1
Flight.max_throttle, .hand_over, .hand_over_after   # optional: the pilot's throttle cap; the flight the crew
                                      # fly instead, offered on the hint card once that many attempts have failed
StoryProgress.from_dict(d), .to_dict(), .finish(state)  # records.py: kept in session.stories
script.load(path) -> Script           # the .story parser; runner.Runner steps a knot

# game/scenes
menu.start_story(app, story_id, seed=None, resume=True) -> bool    # what the picker, kit 0 and --story call
menu_kits.tutorial_on() -> bool       # kit 0 (the tutorial) is offered: config.TUTORIAL, story mode, the story
menu_kits.picker_stories() -> list[tuple[str, StoryInfo]]          # the picker's kits: ("0", tutorial), ("1", ...)
menu_kits.first_launch(session) -> bool                            # a first-time player (the lid's highlight)
story_flow.StoryFlow                  # one run across scenes: save(), go(), to_menu(), put_down()
story_director.StoryDirector          # FlightScene's hooks for a story flight (listed in its docstring),
                                      # among them allows_toast(topic), wants_opening_hint() and
                                      # own_callout() (the step in hand's Objective.callout, or None);
                                      # story_director.AUTO_RETRY_REASONS: the fail reasons whose card flies
                                      # again by itself ("missed", "passed"); the clock holds while it is up;
                                      # .climb: story_climb.Climb (a taught climb's helps, the hand-over);
                                      # .eruption: eruption_flight.EruptionFlight, or None (Warm Ground's volcano)
EruptionFlight.clock_out(hold, short) -> float   # the clock out mid-flight: a low lander in a loud flight
                                      # pulls up through the hold (eruption_flight.PullUp); `short` if too dry;
                                      # one on the ground stays put (PullUp in eruption_hold.py; stay_put
                                      # in story_hold.py, kept by name in both: DECISIONS entry 86)
story_hold.clock_out(scene) -> bool; story_hold.keep(scene)   # any story clock out mid-flight: a rocket on
                                      # the ground stays put through the hold (engine cut, steering UP);
                                      # keep() leaves one an autopilot flies (flying_itself) alone
eruption.Marmalade.for_story(story_id, sites, system) -> Marmalade | None   # a story's volcano
                                      # (eruption.VOLCANO_SITES); her cone is io_volcano.py
eruption.on_her(story_id, sites, body_id, angle, radius) -> bool   # on her cone (half io_volcano.CONE_M
                                      # and CONE_CLEAR_M): StoryDirector.landing_place never starts a climb there
story_stage.Backdrop.follow(clock, audio=None)   # clock(): the story clock a volcano on the stage follows
                                      # (story_stage.PLACES; the Io story's places: camp, io_orbit, marmalade)
flight_effects.say(scene, topic, text, kind="info", seconds=3.0)  # every flight toast, by topic
flight_effects.ScreenFeel.quake(amount)   # the ground shaking, 0..1: as strong zoomed out as close up
flight_labels.draw_markers(ui, cam, markers, avoid=()) -> list[Rect]   # re-exported by flight_view; the
                                      # rects (drawn and wanted spots) go to Hud.keep_clear
flight_view.vessel_screen_rect(cam, world, anchor_grid, scale=1.0) -> (x, y, w, h) | None
flight_view.SpriteCache.fixed(key, bake) -> SpriteHandle   # a sprite that never changes, baked once by bake()
flight_view.SpriteCache.beside        # (body id, angle) -> drawers stood beside a site's base, behind the rocket
```

How they fit together, and the director's hooks, are in
[handbook/architecture_advanced.md](handbook/architecture_advanced.md)
sections 14 and 15; the script format is in
[game/content/story/README.md](../game/content/story/README.md).

### 4.10 `game/input`: actions and bindings

Added in Stage 7.5a; the scenes, Stage 7.5b (pads) and 7.5c (the Controls
page) code against these:

```python
# game/input/actions.py (pure: no pygame)
ACTIONS: dict[str, tuple[str, ...]]   # context -> its action ids, in table order; an id is in one context only
CONTEXTS; CONTEXT_OF; ALL             # "flight", "flight_card", "story_hint", "story_end", "workshop",
                                      # "menu", "picker", "story", "controls"
HELD, PILOT, FIXED                    # read while held; takes over from the autopilot; never rebound
DEVICES = ("keyboard", "playstation", "xbox"); table_for(device) -> str    # any other pad: "xbox"

# game/input/defaults.py
KEYBOARD: dict[str, tuple[int, ...]]  # action -> pygame keys, the cap's key first
PAD: dict[str, tuple[str, ...]]       # action -> pad inputs ("south", "r2", "dpad_up", "lstick_left", "lstick")
RESERVED_KEYS, RESERVED_PAD, APP_CAPS # the App's: Esc, F3, F12; Options / Menu and Home
CAP_ACTIONS: dict[str, dict[str, tuple[str, ...]]]   # context -> default key cap ("A  D") -> its action(s)

# game/input/bindings.py
class Bindings:
    tables: dict[str, dict[str, tuple]]   # "keyboard", "playstation", "xbox"
    pictures: str                         # "auto" | "playstation" | "xbox" (Stage 7.5c)
    pad: PadSource | None                 # Stage 7.5b: pads() -> [(family, state)], press_of(event) -> (family, input)
    def __init__(self, keyboard=None, playstation=None, xbox=None, pictures="auto") -> None
    def pressed(self, event, context: str) -> str | None   # a KEYDOWN, or a pad's fresh press
    def key_action(self, key: int, context: str) -> str | None
    def held(self, action: str) -> bool                    # calls pygame.key.get_pressed() every time
    def amount(self, action: str) -> float                  # 0..1 (a stick or trigger: how far)
    def keys(self, action) -> tuple[int, ...]; def inputs(self, action, device="keyboard") -> tuple
    def context_keys(self, context) -> dict[str, tuple[int, ...]]
    def cap(self, action, device="keyboard") -> str         # "Space", "pad:south", "" (not set)
    def caps(self, actions, device="keyboard") -> str       # "A  D"; a stick pair: "pad:lstick"
    def swap_cap(self, hint, context, device="keyboard") -> tuple[str, str] | None
    def swap_caps(self, hints, context, device="keyboard") -> list[tuple[str, str]]
    def rebind(self, action, device, new) -> str | None     # a clash swaps (returns the other action);
                                                            # ValueError: fixed action, App input, bad input
    def reset(self, device=None) -> None
    def to_dict(self) -> dict; @classmethod from_dict(data) -> Bindings     # saves/controls.json, lenient
of(app) -> Bindings                   # app.session.bindings, or the shared defaults (never rebind those)
key_cap(key), key_name(key), key_for_cap(cap), key_token(key), key_from_token(token)

# game/input/pad.py (Stage 7.5b): built from controller events only, so tests post synthetic ones
class Pads:                           # app.pads; Bindings.pad reads it
    def __init__(self, enabled=True, start=False)   # start: SDL's controller support (never in a scripted run)
    def handle(self, event) -> tuple[str, str] | None    # ("ready", name) / ("gone", name) for the App's note
    def press_of(self, event) -> tuple[str, str] | None  # (family, input) freshly pressed
    def pads(self) -> list[tuple[str, PadState]]; def stick(self, which="lstick") -> (x, y)
    def latch(self) -> None            # what is held now is not pressed until let go once (scene change, card)
    connected: int
family(name) -> str                   # "playstation", "xbox" or "generic"

# game/input/device.py (Stage 7.5b)
class Device: current: str; observe(event, pads) -> bool; to_keyboard() -> bool    # app.tracker
of(app) -> str                        # app.device, or "keyboard" for a stand-in App
cap(app, action), caps(app, actions), swap_cap(app, hint, context), swap_caps(app, hints, context),
swap_key(app, cap, context)           # the caps to draw now: "Space", or "pad:<style>:<input>"
picture(cap, device), shown(device, pictures), style_of(device)

# game/content/key_words.py (pure; imports game/input/actions.py only)
fill(text, word) -> str               # "{key:stage} lights the engine." -> "Space lights ..." / "Cross lights ..."
words(device, cap) -> word; keyboard(text) -> str; actions_in(text); KNOWN; DEFAULT_CAPS
# game/scenes/key_text.py
word(app) -> word; fill(app, text) -> str     # in the words of the device in use, after the bindings

# game/content/story/lint_keys.py: check_key_words(report)   the story lint's key-word rules (unknown ids, bare keys)
# game/scenes/build_pad.py: BuildPad(scene)   the workshop on a pad: the stick's pointer, buttons as mouse events
#                                             handed to BuilderUI without posting them

# game/scenes/controls.py and controls_rows.py (Stage 7.5c)
ControlsScene                          # the "controls" scene; on_escape: cancel a wait, else back to the lid
controls_rows.page_rows(tab) -> list[PageRow]   # a tab's rows (headings, actions, Button pictures, Reset)
CAPTURE_S                              # a row waits this long for a key or a button
```

Esc, F3 and F12 are the App's and never actions (nor is C, the lid's
Controls row, read by `MenuScene` itself). The hint lists keep their
shape, `(keyboard cap, words)` with the default caps (`strings.HINTS_*`,
`text.CALLOUTS`, ...); a scene that draws one swaps in the cap to draw with
`swap_caps`. `tests/test_input_bindings.py` checks that every default cap
names an action bound to that key.

## 5. Data flow in one frame

```
events (pygame) -> App (pads, last device; Esc or Options / Menu, F3, F12) -> Scene.handle_event
                -> flight: vessel.input_* / world.stage() / world.set_warp() / deploy_parachutes() / fire_escape()
Scene.update(dt):
    world.step(dt)                      fixed 1/120 s sub-steps, pure sim
    for e in world.drain_events():      content layer reacts: discoveries, report telemetry, the goal tracker
        particles / audio / camera shake / toasts
        (a story flight: the director ticks objectives, plays radio lines, spends the story clock)
    report: record a telemetry sample; after a crash, slow motion and then the card
    particles.update, camera easing, hud.update, audio.update
Scene.draw(renderer, ui):
    renderer.begin_frame(camera, time, sun)
    background -> bodies -> trajectory polylines -> vessel sprites -> particles
    labels and hud.draw(ui, HudState(...)); report card on top (a story flight: its overlay)
    renderer.end_frame(ui)              bloom, tonemap, grain, UI composite
```

The workshop's frame is simpler: `BuilderUI.handle_event` turns input into
`BuilderAction`s, the scene applies them to the `RocketDesign`, and `draw` is
background, home world, pad, the rocket sprite, then `BuilderUI.draw`. The
menu draws the box art with the real renderer and the lid on the UI
surface. A story scene draws its backdrop through the renderer and the
dialogue strip, portraits and evidence board on the UI surface.

## 6. How to change direction

Run `pytest`, `tools/smoke.py` and (if story mode could be affected)
`tools/story_smoke.py` after any of these. The handbook's
[recipes](handbook/architecture_advanced.md#20-recipes-for-common-changes)
list every file for the common ones.

| If we decide to... | Touch | Leave alone |
|---|---|---|
| Swap the hook | `game/content/`, then every call site and small piece listed by file and function in `game/content/README.md`, "Swapping the hook" (files in `game/scenes/`, plus a line or two in sim, art, ui, audio and render); maybe one new part row | renderer, orbit code |
| Turn a feature off | its switch in `game/config.py`: `HOOK_AWAKEN`, `HOOK_LANTERN`, `FLIGHT_CLOCK`, `FLIGHT_REPORT`, `COLD_OPEN`, `STORY_MODE`, `TUTORIAL`, `CONTROLLER`, `PAUSE` | everything else |
| Add a part | in `game/sim/parts.py` one row in `CATALOG` and its id in `PALETTE_ORDER` (without it the part never shows in the workshop); the same id in the `frozen` dict of `test_frozen_part_fields_are_untouched` (`tests/test_sim_design.py`); a `draw_<id>` in `game/art/` and its entry in `STACK_DRAWERS`, `SIDE_DRAWERS` or `SAFETY_DRAWERS` (optional at first: a placeholder is drawn) | everything else |
| Add or retune a world | one row in `SYSTEM` or `RED_DUST` in `game/sim/system_gen.py`, parents before children, optionally a kind in `game/visuals.py`; a new world also goes in `test_tree_shape_and_lookup` (`tests/test_sim_system.py`), which lists every name, the Sun's planets and each planet's moons | everything else |
| Add a solar system | a table and a `SystemDef` in `SYSTEMS` (`game/sim/system_gen.py`); a story `Flight` can name it. Free flight always builds the Solar System, `"sol"` (`FlightScene.enter` and `BuildScene.enter` call `generate_system(seed)`) | the renderer |
| Add a story | a module in `game/content/story/stories/`, its numbers and words, its `.story` script, runs in `tools/story_smoke.py` (handbook recipe 20.6) | the engine, the scenes |
| Change the look (palette, bloom, grain) | `game/theme.py`, `game/visuals.py`, `game/config.py`, the tables at the top of `game/render/particles.py`, `ENGINE_GLOW` in `game/scenes/tuning.py`, shaders in `game/render/shaders/` | sim |
| Add crater digging | edit `Body.terrain` in place, then `body.refresh_terrain()` and `renderer.set_terrain`; react to `debris_impact` / `crash` events; keep the list of craters in `Session` and re-apply it after `generate_system`, because each scene builds its own `SolarSystem` in `enter()` (as `Discoveries.load` does for awake worlds) | orbit code |
| Drop the GPU pipeline | replace `game/render` behind the same `Renderer` interface | sim, ui, scenes mostly |
| Go arcade (no real orbits) | replace `flight.advance` in `game/sim/flight.py` (the fixed step `World.step` calls); `predict` can return a short ballistic arc | render, ui |
| Add a second vessel or co-op | `World.vessel` becomes a list; scenes pick a focus | bodies, orbit maths |
| Change what a flight is judged on | `FlightSummary` fields and the rule tuples in `game/content/report.py` (and the order list in `test_priority_order_of_the_crash_rules`) | scenes, UI |
| Drop the report card, the cold open, or story mode | `FLIGHT_REPORT`, `COLD_OPEN`, `STORY_MODE` in `game/config.py` | everything else |
| Build somewhere other than the pad | `BuildScene._workshop_frame` and `_flight_frame`, the pad position and angle set in `BuildScene.enter`, the fixed `t = 0.0` in `BuildScene.draw`; on the flight side a start other than `place_on_pad` (`World.load_design` calls it, and `FlightScene.restart` uses `load_design`, so `R` returns to the pad), and the pad drawing in `FlightScene.draw`. Not traced end to end | the builder UI, `build_edit.py` |
| Save more (a whole flight in progress) | add a document to `Session` and `game/saves.py` ([handbook/tocome.md](handbook/tocome.md) section 10.1 has a plan) | sim (it is deterministic: state plus inputs is enough) |
