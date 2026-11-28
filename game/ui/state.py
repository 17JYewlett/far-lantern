"""Plain data passed between the scenes and the UI.

The UI never imports the simulation. A scene reads the sim, fills one of these
dataclasses and hands it to ``Hud.draw`` or ``BuilderUI.draw``; the builder
hands back ``BuilderAction`` objects describing what the player asked for.
Every field has a default, so a scene can start with ``HudState()`` and fill in
what it has.

Angle convention for the attitude ring (``heading``, ``prograde``): radians
measured from the local "up" direction (away from the body centre),
counter-clockwise positive, exactly ``vessel.angle - vessel.up_angle()``.
0 = straight up, +pi/2 = lying over to the left as drawn on the ring.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from game import config


@dataclass
class HudState:
    """Everything the flight HUD shows for one frame. Any number may be None
    (the readout then shows a quiet placeholder)."""

    # --- where we are ---------------------------------------------------------
    body_name: str = ""
    situation: str = "landed"            # sim id ("landed", "flying", "suborbital", "orbiting",
                                         # "escaping", "crashed") or any ready-made text
    in_atmosphere: bool = False
    mission_time: float | None = None    # seconds since liftoff

    # --- left readouts ----------------------------------------------------------
    altitude: float | None = 0.0         # metres above the terrain
    speed: float | None = 0.0            # m/s
    vertical_speed: float | None = 0.0   # m/s, positive = climbing
    horizontal_speed: float | None = 0.0 # m/s along the surface

    # --- orbit (top right) --------------------------------------------------------
    apoapsis_alt: float | None = None    # metres; math.inf when escaping; None hides the row
    periapsis_alt: float | None = None
    time_to_ap: float | None = None      # seconds
    time_to_pe: float | None = None
    warp_label: str = "1x"               # shown as given in the warp chip
    warp_active: bool | None = None      # None = guess from the label (anything but 1x is active)

    # --- engine and attitude (bottom centre) ----------------------------------------
    fuel_frac: float | None = 1.0        # 0..1
    throttle: float | None = 0.0         # 0..1
    twr: float | None = None             # thrust-to-weight at full throttle, here and now
    delta_v: float | None = None         # m/s remaining
    sas_mode: str = "off"                # "off" | "hold" | "prograde" | "retrograde" | "up"
    heading: float = 0.0                 # nose direction relative to local up (see module docstring)
    prograde: float | None = None        # velocity direction relative to local up, None when at rest

    # --- landing aid ------------------------------------------------------------------
    landing_aid: bool | None = None      # None = automatic (descending and near the ground)
    safe_landing_speed: float = config.SAFE_LANDING_SPEED   # m/s the legs can take
    brake_decel: float | None = None     # m/s^2 the engines can slow the fall by at full
                                         # throttle (thrust / mass - local gravity); None hides
                                         # the "start braking here" marker

    # --- hints, title, hook --------------------------------------------------------------
    hints: list[tuple[str, str]] = field(default_factory=list)   # (key, what it does)
    show_hints: bool = True              # False slides the hint sheet out
    title_text: str = ""                 # big letter-spaced title over the scene
    title_sub: str = ""                  # optional small line under it
    title_alpha: float = 0.0             # 0..1
    show_lantern: bool = config.HOOK_LANTERN   # draw the jar frame (hook switch)

    # --- Be Fast: the clock decal, the goal and the candle (game/content/goals.py ClockFace) ----
    # Free flight counts up from liftoff against the active goal's par; a story counts down
    # (DAWN IN, STORM IN) and has no goal. hud_feed.fill_clock writes every field below.
    clock_label: str = ""                # "T+", or a story's "DAWN IN"; "" hides the clock
    clock_seconds: float | None = None   # elapsed (counting up) or left (counting down)
    clock_text: str = ""                 # clock_seconds ready to print ("01:23")
    clock_countdown: bool = False
    clock_running: bool = False          # False while frozen: on the pad, goal met, flight over
    clock_state: str = "calm"            # "calm" | "warning" (past par, or time short) | "danger" (nearly out)
                                         # | "met" (the goal is done; frozen) | "out" (a countdown at zero)
    goal_id: str = ""
    goal_name: str = ""                  # the active goal, ready to print; "" = no goal
    goal_par: float | None = None        # seconds
    goal_best: float | None = None       # personal best, seconds; None = never done
    goal_tier: int = 0                   # 1..3 once met in time (0 = slower than par, or not met yet)
    goal_tier_name: str = ""             # the reached tier's name (strings.GOAL_TIER_NAMES), once met
    goal_tier_open: int = 0              # while running: the best tier still in reach (0 = past par)
    goal_next_mark: float | None = None  # while running: clock seconds at which goal_tier_open is lost
    goal_met: bool = False
    candle: float | None = None          # 0..1 of the candle left (1 = full); None = no candle, the plain flame
    wick_height: float | None = None     # where the wick (the top of the wax) sits, as a fraction of
                                         # Hud.lantern_rect's height from its top; None = no candle


@dataclass
class PartInfo:
    """One entry of the builder palette (a UI-side copy of a sim PartDef)."""

    id: str
    name: str
    category: str                        # "command" | "tank" | "engine" | "structure" | "aero" | "utility"
    description: str = ""
    width: int = 1                       # footprint in grid cells
    height: int = 1
    stat_lines: list[str] = field(default_factory=list)   # ready-made lines for the tooltip


@dataclass
class BuilderState:
    """Everything the workshop UI shows for one frame."""

    design_name: str = "Unnamed"
    selected_part: str | None = None     # part id being placed

    # --- cursor on the grid ------------------------------------------------------
    hover: tuple[int, int] | None = None         # footprint origin (bottom-left cell), as given
                                                 # by the last "hover" action
    hover_ok: bool = True                        # can the selected part go there?
    hover_note: str = ""                         # short reason shown by the footprint when blocked
    hover_mirror: tuple[int, int] | None = None  # second footprint origin when symmetry is on
    hover_size: tuple[int, int] | None = None    # footprint in cells; None = the selected part's size

    # --- design numbers (right panel) ---------------------------------------------
    wet_mass: float | None = None        # kg
    twr: float | None = None
    delta_v: float | None = None         # m/s
    height_m: float | None = None
    stage_count: int | None = None
    warnings: list[str] = field(default_factory=list)

    # --- overlay markers, in grid coordinates (see BuilderUI.grid_to_screen) ---------
    com: tuple[float, float] | None = None       # centre of mass
    cop: tuple[float, float] | None = None       # centre of pressure
    thrust: tuple[float, float] | None = None    # a point on the thrust line where it leaves the
                                                 # rocket (bottom of the engines)
    show_markers: bool = True

    # --- bottom bar --------------------------------------------------------------------
    launch_ok: bool = False
    launch_reason: str = ""              # shown when launch_ok is False
    symmetry: bool = True
    designs: list[str] = field(default_factory=list)   # starter design names, one button each


@dataclass
class BuilderAction:
    """What the player asked the builder to do. ``kind`` is one of:

    =================  ==========================================================
    kind               fields used
    =================  ==========================================================
    "select_part"      part_id (None = put the part away)
    "place"            part_id, gx, gy  (footprint origin = bottom-left cell)
    "remove"           gx, gy           (the cell under the cursor)
    "hover"            gx, gy           (footprint origin; both None = left the grid)
    "launch"           -
    "clear"            -
    "toggle_symmetry"  -
    "load_design"      name
    "reroll_name"      -
    =================  ==========================================================
    """

    kind: str
    part_id: str | None = None
    gx: int | None = None
    gy: int | None = None
    name: str | None = None
