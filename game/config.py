"""Central tunables.

Rule: numbers that a designer might want to change live here (or in the data
tables in game/sim/parts.py and game/sim/system_gen.py), never buried in logic.
Each module may ADD constants in its own section; do not rename or remove
another module's constants.

Units everywhere: metres, seconds, kilograms, radians. World +y is UP.
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# App / loop
# --------------------------------------------------------------------------
TITLE = "Far Lantern"
WINDOW_SIZE = (1600, 900)
TARGET_FPS = 60
PHYSICS_DT = 1.0 / 120.0      # fixed simulation step (seconds of sim time)
MAX_FRAME_DT = 0.1            # clamp for hitches so the sim never spirals
DEFAULT_SEED = 7
# The App shell (game/app.py, game/pause.py, game/window_size.py; DECISIONS entries 71 and 73)
PAUSE = True                  # the first Esc / Options in a flight, or leaving the window, holds the game
                              # (False: Esc offers the menu with a note, as before, and nothing pauses)
WINDOW_SIZES = ((1600, 900), (1280, 720), (1024, 576))   # a plain start opens at the largest that fits the screen
WINDOW_FIT_MARGIN = (40, 110)  # points kept free round the window for the menu bar, title bar and Dock

# --------------------------------------------------------------------------
# Build grid (frozen: several modules depend on these)
# --------------------------------------------------------------------------
CELL_M = 1.0                  # one build-grid cell is one metre
GRID_W = 10                   # cells across; the centreline sits between gx=4 and gx=5
GRID_H = 18                   # cells tall; gy=0 is the bottom (engine end)

# --------------------------------------------------------------------------
# Terrain (frozen)
# --------------------------------------------------------------------------
TERRAIN_SAMPLES = 1024        # radial heightmap samples per body, sample i is at angle 2*pi*i/N

# --------------------------------------------------------------------------
# Time warp
# --------------------------------------------------------------------------
# Two tiers. Up to PHYSICS_WARP_MAX the sim just runs more fixed steps per
# frame (allowed any time). Above it the vessel goes "on rails": its orbit is
# evaluated analytically, which is exact at any speed but only allowed with the
# engine off, above the atmosphere and not touching the ground.
WARP_LEVELS = (1, 2, 4, 10, 50, 100, 1000)
PHYSICS_WARP_MAX = 4
SLOW_MO_SCALE = 0.25

# --------------------------------------------------------------------------
# Hook switches (theme-dependent features live in game/content and can be
# turned off here without touching anything else)
# --------------------------------------------------------------------------
HOOK_AWAKEN = True            # dormant worlds come alive when you land on them
HOOK_LANTERN = True           # the living-flame instrument in the HUD
FLIGHT_CLOCK = True           # Be Fast: timed goals, the clock decal and the candle (False: no clock, the plain flame)

# --------------------------------------------------------------------------
# Landing rules (sim may tune)
# --------------------------------------------------------------------------
SAFE_LANDING_SPEED = 6.0      # m/s along the surface normal, with legs
SAFE_LANDING_SPEED_NO_LEGS = 2.5
SAFE_LANDING_SIDE_SPEED = 1.5 # m/s along the surface (tuned by sim: a faster skid can trip a lander on the low-gravity moons)
SAFE_LANDING_TILT_DEG = 20.0  # from the local surface normal
SAFE_LANDING_SPEED_CHUTE = 6.0  # m/s: a touchdown under an open parachute counts as safe below this
                              # (the sample canister survives it; the pod takes 12)

# --------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------
RENDER_SCALE = 1.0            # internal HDR resolution as a multiple of the window size
SPRITE_PPM = 32               # pixels per metre for procedurally drawn part sprites
BLOOM_ENABLED = True
POST_GRAIN = 0.035
POST_VIGNETTE = 0.35

# --------------------------------------------------------------------------
# Renderer details (owned by game/render; every knob is explained in
# docs/GRAPHICS.md). RENDER_SCALE, BLOOM_ENABLED, POST_GRAIN and POST_VIGNETTE
# above are read by the renderer too.
# --------------------------------------------------------------------------
RENDER_QUALITY = 2            # 0 low, 1 medium, 2 high: noise octaves in the planet, cloud and nebula shaders
HIGH_DPI = False              # ask for a Retina drawable through pygame.Window (read GRAPHICS.md first)

# Post-processing
POST_EXPOSURE = 1.0           # default Renderer.exposure
BLOOM_STRENGTH = 0.55         # default Renderer.bloom_strength
BLOOM_THRESHOLD = 0.9         # linear brightness where bloom starts
BLOOM_KNEE = 0.7              # softness of that start (bigger = gentler)
BLOOM_LEVELS = 6              # downsample steps; more = wider glow
BLOOM_SCATTER = 0.68          # 0..1: how much each level takes from the blurrier one below it
POST_CHROMA = 0.5             # pixels of colour fringing at the screen corners when at rest
POST_CHROMA_KICK = 5.0        # extra fringing pixels at flash = 1 (shake adds its own length)
POST_DITHER = 1.0             # 1 = +-1/255 triangular dither, 0 = off (gradients will band)
POST_LENS_GLOW = 0.16         # soft veil of light when the star is on screen (0 = off)

# Light
SUN_COLOR = (1.0, 0.84, 0.58)        # linear RGB of the star's light (theme.sun)
SUN_INTENSITY = 1.25                 # multiplier on SUN_COLOR for planets and sprites
SUN_WARMTH = 0.45                    # 0 = white light, 1 = the full SUN_COLOR tint on lit surfaces
AMBIENT_COLOR = (0.021, 0.027, 0.107)  # linear RGB fill light (theme.ambient)
AMBIENT_GAIN_BODY = 2.2              # fill light on the night side of worlds
AMBIENT_GAIN_SPRITE = 3.2            # fill light on the unlit side of the rocket
SUN_TILT = 0.38                      # how far the light leans toward the viewer (curves the terminator)
SPRITE_EMISSIVE_GAIN = 3.5           # HDR multiplier on sprite emissive maps
SPRITE_SPECULAR = 0.22               # strength of the soft highlight on sprites
PIXEL_SPRITES = True                 # rockets and the pad as pixel art: chunky pixels and banded light (False: smooth)
PIXEL_SPRITE_PPM = 16.0              # art pixels per metre when PIXEL_SPRITES (the sprites are drawn at SPRITE_PPM);
                                     # = game.art.style.ART_PX / CELL_M, so the blocks land on the art's pixels
PIXEL_LIGHT_BANDS = 3.0              # light levels on a pixel sprite (0: smooth light); low-key, the shading is baked
PIXEL_ART_PARTS = True               # rocket parts, the pad and the canopy drawn as hand-shaded pixel art
                                     # (game/art/pixel.py); False: the smooth airbrushed drawings

# Background
SPACE_COLOR = (0.0027, 0.0033, 0.0116)   # linear RGB of empty space (theme.space)
NEBULA_COLORS = ((0.019, 0.013, 0.089), (0.005, 0.048, 0.089), (0.117, 0.021, 0.080))  # theme.nebula_a/b/c
NEBULA_STRENGTH = 0.75        # 0 = no nebula
STAR_DENSITY = 1.0            # multiplier on how many background stars there are
STAR_BRIGHTNESS = 1.0
STAR_PARALLAX = 2.0e-6        # screen heights of star drift per metre of camera travel

# Bodies
BODY_MIN_RADIUS_PX = 5.5      # worlds never draw smaller than this (map view); they also gain a soft glow, which
                              # is only at full strength once the true radius is under half of this (so the moons
                              # outshine the background stars on the default map)
STAR_MIN_RADIUS_PX = 6.5      # the star never draws smaller than this
STAR_CORONA_RADII = 7.0       # how far the star's corona reaches, in star radii
GROUND_BAND_DEPTH = 0.10      # close-up soil cross-section depth, as a fraction of the body radius (55 to 220 m)
GROUND_BAND_PX = (90.0, 220.0)  # the band fades in between these on-screen thicknesses (pixels)
HILLS_ENABLED = True          # soft backdrop ridges behind the horizon in close-ups
SKY_CLOUDS_ENABLED = True     # puffs of cloud inside the atmosphere band

# Lines
LINE_HDR_GAIN = 1.5           # brightness multiplier so trajectory lines catch the bloom
LINE_GLOW = 0.30              # strength of the soft skirt around a line
LINE_DASH_PX = (9.0, 7.0)     # dash length, gap length (pixels)

# Particles
PARTICLE_CAPACITY = 4096
EXHAUST_RATE = 420.0          # flame particles per second per engine at full power
EXHAUST_SPEED = 26.0          # metres per second per metre of nozzle width
EXHAUST_HALF_ANGLE_DEG = (3.5, 34.0)   # plume half-angle: (dense air, vacuum)

# --------------------------------------------------------------------------
# Simulation (owned by game/sim; the model is explained in docs/PHYSICS.md)
# --------------------------------------------------------------------------
# Engines and steering
SIM_THROTTLE_SLEW = 5.0           # throttle units per second the engines can change by
SIM_SAS_GAIN = 3.0                # 1/s: how eagerly SAS closes a small heading error
SIM_SAS_DAMPING = 12.0            # 1/s: four times the gain gives critical damping
SIM_SAS_BRAKE = 0.5               # SAS plans its braking with this fraction of the torque it has
SIM_SAS_MIN_ACCEL = 0.35          # rad/s^2: turning authority every craft gets at least (the "ease" fallback)
SIM_STEER_MAX_ACCEL = 2.2         # rad/s^2: manual steering never turns a light craft harder than this
SIM_STEER_MAX_RATE = 0.7          # rad/s: manual steering stops adding spin beyond this rate (40 deg/s; a held key turns steadily)
SIM_AERO_SPIN_DAMPING = 0.6       # extra linear spin damping in air (the per-part drag adds a quadratic part)

# Ground contact
SIM_CONTACT_FRICTION = 0.25       # low enough that a skidding lander slides to a stop instead of tripping over
SIM_CONTACT_SPIN_DAMPING = 1.5    # 1/s: rolling resistance while touching the ground (settles rocking)
SIM_CONTACT_ITERATIONS = 6        # sequential-impulse passes per step
SIM_CONTACT_SLOP = 0.01           # metres of sinking that is left alone
SIM_CONTACT_CORRECTION = 0.4      # fraction of the remaining sinking pushed out per step
SIM_IMPACT_SIDE_WEIGHT = 0.35     # how much sideways scraping counts toward breaking a part
SIM_CRUMPLE_ABSORB = 0.5          # a breaking part soaks up this fraction of its tolerance, in m/s
CRASH_SPEED = 22.0                # m/s: an impact this hard destroys the whole vessel at once
SIM_SETTLE_SPEED = 0.35           # m/s: slower than this (and SIM_SETTLE_SPIN) counts as "at rest"
SIM_SETTLE_SPIN = 0.08            # rad/s
SIM_SETTLE_TIME = 0.4             # seconds at rest on the ground before the vessel is pinned ("landed")
SIM_AIRBORNE_TIME = 0.25          # seconds off the ground before the next contact counts as a new touchdown
SIM_RIGHTING_TILT_DEG = 20.0      # a landed craft leaning more than this is let loose when the player steers (to wiggle upright)
SIM_TIP_OVER_DEG = 55.0           # leaning further than this from the ground normal counts as tipped over

# Staging and debris
SIM_SEPARATION_IMPULSE = 500.0    # N s: the kick a decoupler gives each half
SIM_BOOSTER_KICK = 140.0          # N s: sideways push on a spent booster
SIM_MAX_DEBRIS = 24               # oldest pieces are forgotten beyond this
SIM_DEBRIS_REST_SPEED = 8.0       # m/s: debris hitting slower than this stays where it lands

# Spheres of influence and warp
SIM_SOI_EXIT_FACTOR = 1.005       # leave a sphere of influence a little outside the radius you enter it at
SIM_RAILS_MARGIN = 1.0            # metres above the atmosphere (or terrain ceiling) where rails warp lets go
SIM_RAILS_FLOOR_SLACK = 0.01      # metres: rails warp is refused this close above its floor (the event parks the vessel exactly there)
SIM_RAILS_GROUND_CLEARANCE = 12.0 # metres above the highest terrain an airless body's rails warp keeps clear
SIM_RAILS_GROUND_LEAD = 20.0      # seconds before a path reaches that floor on an airless body that rails warp lets go (time to brake)
SIM_RAILS_MIN_TIME = 1.5          # seconds: warp is refused when the next event is closer than this
SIM_RAILS_SEARCH_SAMPLES = 2048   # samples per lap for the encounter search rails warp stops for (the drawn path keeps 256)
SIM_MAX_STEPS_PER_FRAME = 64     # physics steps one World.step call may run

# Trajectory prediction
SIM_PREDICT_SEARCH_SAMPLES = 256  # samples per patch for the impact and encounter search
SIM_PREDICT_REFRESH = 0.25        # seconds of sim time a coasting prediction is reused for

# Parachutes (game/sim/parachute.py; the canopy's size is the part row's chute_area)
SIM_CHUTE_OPEN_MAX_Q = 1100.0     # Pa: a canopy opened against more dynamic pressure than this tears
                                  # (about 45 m/s at Earth's pad, much faster where the air is thin)
SIM_CHUTE_AUTO_Q = 800.0          # Pa: an armed canopy opens by itself below this, on the way down, in air
SIM_CHUTE_INFLATE_S = 1.2         # seconds from opening to a full canopy
SIM_CHUTE_RISER_M = 11.0          # metres from the parachute part to the canopy's hem (cosmetic: World.canopies();
                                  # matches game.art.render_canopy drawn at full size)
SIM_CHUTE_LANDED_SPENT = True     # an open canopy collapses for good once the vessel comes to rest

# Escape tower (game/sim/escape.py; its motor is the part row's escape_thrust and escape_burn)
SIM_ESCAPE_SIDE_FRACTION = 0.30   # sideways share of the escape motor's push (toward the right of the nose)
SIM_ESCAPE_JETTISON_KICK = 260.0  # N s: the spent tower is pushed off ahead of the pod
SIM_ESCAPE_DROP_KICK = 400.0      # N s: the stack left behind is pushed back and away

# Injected failures (game/sim/failure.py, World.inject_failure)
SIM_LEAK_SIDE_FORCE = 2000.0      # N: the sideways shove of a leaking joint's plume at full strength
SIM_LEAK_THRUST_LOSS = 0.15       # fraction of the leaking engine's thrust that goes out of the side instead
SIM_LEAK_RAMP_S = 1.0             # seconds for the leak to grow to full strength
SIM_LEAK_BREAKUP_S = 3.5          # seconds from the start of a leak to the break-up of the stack it is on
SIM_LEAK_PLUME_SIZE = 0.7         # metres: width of the side plume handed to the renderer
SIM_BREAKUP_KICK = 180.0          # N s: how hard each piece is flung from the centre in a break-up

# The world clock (game/sim/clock.py). Worlds do not spin: the time of day at the pad is the home
# world's place in its year. Named times: (sun elevation at the pad in degrees, sun rising?).
SIM_TIME_OF_DAY = {
    "night": (-45.0, True),
    "dawn": (3.0, True),
    "day": (62.0, True),
    "afternoon": (32.0, False),
}

# --------------------------------------------------------------------------
# Audio (owned by game/audio). These are the headline knobs. The detailed
# levels, pitches and easing times are data tables in game/audio/tuning.py, and
# the design is explained in game/audio/README.md.
# --------------------------------------------------------------------------
AUDIO_MASTER_VOLUME = 0.6         # default master volume, 0..1
AUDIO_ORBIT_RESOLVE = True        # the uneasy interval that resolves into a chord once the orbit clears
AUDIO_LANDING_TICK = False        # optional soft proximity tick while descending (untested by ear; off)
AUDIO_ROOT_HZ = 155.56            # E flat 3, the key the six music tracks share (146.83 is D3, the old root)
AUDIO_ORBIT_FAR_M = 1000.0        # a periapsis this far below the atmosphere top plays the most uneasy interval

# --------------------------------------------------------------------------
# Workshop, flight report, opening and saves (added by integration pass 2).
# The pacing of the report sequence is in game/scenes/tuning.py, the cause
# rules' thresholds in game/content/tuning.py, the wording in
# game/content/strings.py.
# --------------------------------------------------------------------------
FLIGHT_REPORT = True              # slow motion and the report card after a crash or a landing (False: toasts only)
COLD_OPEN = True                  # a first-time player's FREE FLIGHT goes straight onto the pad; False always opens the workshop
SAVES_DIR = "saves"               # folder for the small JSON save files, relative to the project folder
                                  # (the FAR_LANTERN_SAVES environment variable overrides it)

# --------------------------------------------------------------------------
# Story mode and the menu (docs/STORY.md; DECISIONS entries 32 and 33). The game opens on the menu
# (game/scenes/menu.py): FREE FLIGHT (the cold open above, or the workshop) or STORY and its picker.
# The stories' own numbers (clocks, run times) are in game/content/story/tuning.py.
# --------------------------------------------------------------------------
STORY_MODE = True                 # the menu offers STORY (short stories against a clock); False hides it
TUTORIAL = True                   # kit 0, LEARN TO FLY, on the lid and the story picker: the tutorial story
                                  # (round_before_tea); it needs STORY_MODE. False: no kit 0, the menu as before
                                  # (the story itself, `--story` and its tests are untouched)

# --------------------------------------------------------------------------
# Controllers (game/input; docs/IMPLEMENTATION_PLAN.md Stage 7.5). The pads' dead zones and
# thresholds are in game/input/tuning.py.
# --------------------------------------------------------------------------
CONTROLLER = True                 # PlayStation and Xbox pads, their button pictures and the last-device rule;
                                  # False: the keyboard and mouse only, and no controller code starts
