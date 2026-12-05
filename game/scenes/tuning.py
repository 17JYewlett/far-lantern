"""Tunable numbers for the scenes (camera, controls, effects): the scenes' data table.

The simulation's numbers are in game/config.py and game/sim/parts.py; the
renderer's are in game/config.py; the hook's are in game/content/tuning.py.
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# Camera (flight_camera.py). The camera works in "half-height": the number of
# metres from the centre of the screen to its top edge. Smaller = closer.
# --------------------------------------------------------------------------
CAM_FOLLOW_ALTITUDE = True        # False: the zoom stays where the player put it instead of pulling back with altitude
CAM_GROUND_HALF_HEIGHT = 22.0     # metres seen above the screen centre while standing on the ground
CAM_GROUND_PER_ALTITUDE = 1.25    # extra half-height per metre of altitude, so the ground stays in view while low
CAM_WORLD_FRAME = 1.42            # high up, the view is this many (radius + altitude): the whole world on screen
CAM_LOW_ALTITUDE = (0.03, 10.0)   # the pull-back to the whole-world view starts at radius * a + b metres ...
CAM_HIGH_ALTITUDE = (0.16, 1.15, 20.0)   # ... and ends at max(radius * a, atmosphere * b) + c metres
CAM_GROUND_OFFSET = 0.22          # near the ground the vessel sits this fraction of the half-height below centre
CAM_FOCUS_RANGE = (0.75, 1.30)    # half-height / distance to a body: the view starts and finishes centring on it
CAM_EASE_RATE = 3.2               # 1/s: how fast the zoom catches up with its target
CAM_SOI_EASE_RATE = 2.0           # 1/s: when another world captures the vessel, how fast the view lets go of the old framing
CAM_ZOOM_STEP = 1.2               # zoom factor per mouse-wheel notch
CAM_ZOOM_KEY_RATE = 2.6           # zoom factor per second while - or = is held
CAM_FLIGHT_ZOOM_RANGE = (0.12, 5.0)    # limits of the player's zoom multiplier in the flight view
CAM_MAP_ZOOM_RANGE = (0.02, 40.0)      # ... and in the map view (0.02 shows the whole solar system)
CAM_MAP_MARGIN = 1.12             # the map fits the outermost moon's orbit times this

# --------------------------------------------------------------------------
# Drawing (flight_view.py)
# --------------------------------------------------------------------------
VESSEL_MIN_PX = (16.0, 30.0)      # the vessel never draws shorter than this (it becomes an icon when zoomed out):
                                  # the small size on the map, the large one when its world fills the view
VESSEL_ICON_BODY_FRACTION = 0.9   # ... in between, the icon is this fraction of its world's on-screen radius
DEBRIS_MIN_PX = 5.0               # dropped stages never draw smaller than this
PAD_MIN_PX = 6.0                  # the launch pad is not drawn when it would be smaller than this
SPRITE_CACHE_SIZE = 8             # vessel sprites kept (one per design signature)
BODY_LABEL_MAX_PX = 70.0          # worlds bigger than this on screen get no name label (you are close enough to know)
BODY_LABEL_FADE_PX = 40.0         # labels appear below this on-screen radius (halfway to BODY_LABEL_MAX_PX)
BODY_LABEL_GAP_PX = 8.0           # screen pixels between a world's edge and its name
RING_BODY_PX = (26.0, 60.0)       # a world's orbit circle fades out as the world itself grows between these radii
RING_MIN_PX = 26.0                # orbit circles smaller than this on screen are not drawn
RING_ALPHA = 0.50
RING_HUGE_DIAG = (1.0, 2.0)       # an orbit circle whose radius is past the first of these many screen diagonals fades
                                  # out, and past the second it is not drawn: across the screen it would bend by less
                                  # than an eighth of the height and read as a straight line (on the map, the home
                                  # world's own path round the star), and the map is drawn round the world orbited
RING_SEGMENTS = 160
TRAJECTORY_WIDTH_PX = 2.0
TRAJECTORY_ALPHA = (0.55, 0.95)   # line strength: close-up view, wide view
TRAJECTORY_FADE = 0.65            # how far the tail of an open path fades
MARKER_RADIUS_PX = 6.5
MARKER_MIN_SPAN_PX = 70.0         # high and low point markers are hidden while the orbit is smaller than this on screen
MARKER_CLEAR_PX = 46.0            # ... and when they would sit this close to the vessel itself
MARKER_LABEL_GAP_PX = 7.0         # space between a marker's ring and its label
MARKER_LABEL_EDGE_PX = 6          # a marker label keeps this far from the window edge (it tries another side of its ring)
EXHAUST_AIR_POWER = 0.35          # plume shape follows (air density) ** this: below 1 keeps it a tight flame for longer
EXHAUST_AIR_FLOOR = 0.30          # ... and never below this, so the vacuum plume stays a warm flame instead of a wide
                                  # brown veil (0 gives the renderer's full vacuum fan)
ENGINE_GLOW = (1.6, 0.9, 0.35)    # linear RGB light the plume throws on the hull at full throttle
SHADE_MIN = 0.22                  # sprites keep at least this much sunlight in a world's shadow (so the rocket is never lost)
EXHAUST_MIN_PX = 0.6              # plumes narrower than this on screen are not fed (invisible, and they cost CPU)

# --------------------------------------------------------------------------
# Controls (flight.py)
# --------------------------------------------------------------------------
THROTTLE_RATE = 0.9               # throttle per second while W / S is held, at full throttle ...
THROTTLE_FINE_FLOOR = 0.15        # ... W / S move the throttle at THROTTLE_RATE times max(this, the current setting):
                                  # fine control near a moon hover (about 5 to 15 % throttle)
SAS_CYCLE = ("hold", "prograde", "retrograde", "up", "off")
HINT_FLIGHTS = 3                  # key hints stay up for this many flights of a run; K (listed in the hints; F1 too)
                                  # hides them sooner or brings them back later
HINT_FOLD_SECONDS = 20.0          # ... and in each of those flights they fold away this long after liftoff (and never
                                  # cover the map); K (or F1) brings them back to stay
HIGH_ENOUGH_ORBITS = 2.0          # free flight: still burning with the high point past this many low-orbit heights
                                  # (the low point still in the air): "X now, then burn flat at the top", once
STAGE_REMINDER_SECONDS = 8.0      # a dry stage with another waiting and the throttle open: say "Space" again this often
HUD_HIDDEN_NOTE_SECONDS = 3.0     # after H hides the HUD, one line says how to get it back for this long ...

# --------------------------------------------------------------------------
# Effects (flight_effects.py). Gentle: shake is a nudge, never a rattle.
# --------------------------------------------------------------------------
SHAKE_MAX_PX = 7.0                # screen shake at trauma = 1
SHAKE_DECAY = 1.7                 # trauma lost per second
SHAKE_ENGINE_PX = 1.1             # steady rumble at full throttle in thick air, close up
SHAKE_FULL_ZOOM = 6.0             # px per metre at which shake is at full strength (it fades when zoomed out)
FLASH_DECAY = 2.4                 # flash lost per second
QUAKE_MAX_PX = 10.0               # a quake (ScreenFeel.quake: the ground itself shaking, Warm Ground's volcano) at 1:
QUAKE_DECAY = 0.45                # its own amount lost per second; it does not fade as the view zooms out, so it is
                                  # felt from orbit (shake from knocks, at the whole-moon zoom, is a third as strong)
TITLE_SECONDS = (0.9, 3.2, 1.6)   # big title: fade in, hold, fade out
BURST_ICON_GAIN = 0.55            # bursts grow by this fraction of the vessel's icon scale when zoomed out
BURST_MAX_SCALE = 14.0

# --------------------------------------------------------------------------
# Presets (presets.py)
# --------------------------------------------------------------------------
PRESET_ORBIT_ALTITUDE = 200.0     # metres above the home world
PRESET_MOON_ALTITUDE = 60.0       # metres above the near moon
PRESET_MOON_ID = "nib"
PRESET_LANDED_ANGLE = 1.0         # world angle of the landing site on the moon (radians)
PRESET_MOON_DESIGN = "Explorer"   # design used by the moon presets unless --design is given
PRESET_CRASH_ALTITUDE = 120.0     # the crash preset starts this high above the pad ...
PRESET_CRASH_SPEED = 24.0         # ... already falling this fast, with empty tanks

# --------------------------------------------------------------------------
# The flight report sequence (flight_report.py). Real seconds, not sim seconds.
# --------------------------------------------------------------------------
REPORT_SLOWMO_SECONDS = 1.3       # slow motion after a crash before the card slides up
REPORT_LANDING_DELAY = 2.2        # between coming to rest and the card: time to enjoy having landed
REPORT_AWAKEN_DELAY = 6.2         # ... when the landing woke a world: wait for its title to fade first
REPORT_MIN_FLIGHT_SECONDS = 4.0   # a landing after a flight shorter than this gets a toast, not a card
REPORT_MIN_HEIGHT = 8.0           # ... as does one that never got this high (metres above the home world)
REPORT_KEY_GRACE = 0.35           # the card ignores keys for this long, so a held key cannot dismiss it unseen
REPORT_ADRIFT_SECONDS = 5.0       # drifting with nothing to do for this long ends the flight with the "adrift" card:
                                  # leaving the home world with dry tanks (or with the engine cut, never having
                                  # reached orbit), or ...
REPORT_ADRIFT_LOB_SECONDS = 60.0  # ... still climbing on dry tanks with the high point more than this far away

# --------------------------------------------------------------------------
# The opening (flight.py)
# --------------------------------------------------------------------------
OPENING_HINT_PERIOD = 1.7         # seconds per pulse of the single SPACE hint
OPENING_HINT_Y = 0.74             # where the hint sits, as a fraction of the window height
OPENING_HINT_ALPHA = (0.45, 1.0)  # (unused since the call-out: it is shown or not, and its key blinks)
OPENING_CALLOUT_OFFSET = (34, -46)    # logical pixels from the rocket to the opening call-out's circle (up and right)
HUD_FADE_IN = 0.6                 # seconds for the HUD to slide in from its edges when arriving from the workshop
HUD_CARD_SLIDE = 0.2              # seconds for the HUD to slide off its edges when the flight card comes up (and back
                                  # after): whole pixels, no fade
VESSEL_CLEAR_MIN_PX = 24.0        # the box the HUD's toasts and title keep clear of round the vessel is at least this
                                  # many screen pixels across (a zoomed-out icon is tiny) ...
VESSEL_CLEAR_AHEAD_PX = 48.0      # ... and reaches this far past its nose: where it is about to be

# --------------------------------------------------------------------------
# The workshop (build.py)
# --------------------------------------------------------------------------
BUILD_EASE_IN = 0.8               # seconds for the camera to settle onto the grid when the workshop opens
BUILD_EASE_OUT = 0.9              # seconds for the camera to pull back to the flight framing on LAUNCH
BUILD_GHOST_ALPHA = (0.80, 0.36)  # the part that follows the mouse: where it can go, where it cannot
BUILD_GHOST_FREE_ALPHA = 0.62     # ... and while it is off the grid
BUILD_NOTE_SECONDS = 3.2          # how long a one-line message stays up
BUILD_FLASH = 0.20                # the match-strike flash when the workshop opens after a flight

# --------------------------------------------------------------------------
# Free flight's climb call-outs (flight_callouts.py) and the coast nudge (flight_nudges.py)
# --------------------------------------------------------------------------
STEP_LEAN_FROM_S = 1.5            # 2 "Lean over a little" shows this many real seconds after liftoff ...
STEP_LEAN_UNTIL_S = 8.0           # ... until this many have passed ...
STEP_LEAN_STEER_S = 0.5           # ... or the pilot has steered this long in all
STEP_TOP_BURN_S = 3.0             # 4: the whole coast up says "Turn the nose flat" (turning while coasting is free), then
                                  # the burn's Z from this many sim seconds before the high point (a short burn, centred on it)
STEP_FLAT_DEG = 20.0              # the nose within this many degrees of the horizon ahead is flat ...
STEP_FLAT_SLACK_DEG = 12.0        # ... and stays flat until this many more (the horizon turns as the rocket goes round)
STEP_CHUTE_FALL_MS = 3.0          # 5 "Parachute": falling faster than this (m/s) with a packed parachute
STEP_CALLOUT_STEPS = 2            # the plate tries its four spots round the rocket, then each this many plates further
                                  # out, before it settles for the spot that covers the HUD least (flight_labels.py)
STEP_CALLOUT_PATIENCE_S = 0.5     # the plate keeps its spot while it is clear; when only its leader is crossed, it moves
                                  # once a clearer spot has been on offer this many real seconds (a covered plate moves at once)
STEP_CALLOUT_ROOM = 8             # logical pixels: when the plate moves, a spot with this much clear room round it ...
STEP_CALLOUT_AHEAD_S = 0.3        # ... now and over this many real seconds more of the rocket's motion on screen ...
STEP_CALLOUT_LOOKS = 6            # ... (looked at this many times) beats one that is only just clear: it stays there
STEP_CALLOUT_SETTLE_S = 0.3       # a plate that has just taken a spot stays there this many real seconds whatever runs
                                  # into it (a toast pressed on, or sent to the bottom by the rocket): it never moves
                                  # on two frames in a row, and never chases a toast still finding its place
STEP_CALLOUT_SIDE_S = 1.0         # a plate that has changed side of the rocket keeps to that side this long: moving
                                  # again, it takes the best spot there, or the one that covers least (no hop and back)
STEP_CALLOUT_ASIDE_S = 0.3        # a plate never sits over a call to act or the title card past its settle: with no spot
                                  # open to it clear of them it stands aside (not drawn) at least this long, so it does
                                  # not blink, and until its spot is clear again
COAST_HINT_SECONDS = 8.0          # a safe coast at normal time this long (an orbit, a moon met ahead): ". hurries
                                  # time, , slows it", once a flight, while the key hints are on ...
COAST_HINT_TOAST_S = 6.0          # ... on a toast up this many seconds
