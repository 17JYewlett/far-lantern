"""Look-and-feel table for the UI.

Everything a designer might want to nudge lives here: spacing, type sizes,
motion rates, thresholds and the small set of built-in label strings. Colours
are NOT here: they come from ``game.theme.ACTIVE`` so a re-skin stays a
one-file change.

All pixel numbers are authored for a 1280x720 window and multiplied by the UI
scale (``Style.scale``) for other sizes, so the layout holds from 1024x576 up.
"""
from __future__ import annotations

from game import theme

# --------------------------------------------------------------------------
# Scale
# --------------------------------------------------------------------------
BASE_SIZE = (1280, 720)       # the size the numbers below were tuned at
MIN_SCALE = 0.75              # never shrink type below this (1024x576 gives 0.8)
MAX_SCALE = 2.5

# --------------------------------------------------------------------------
# Spacing (pixels at 720p)
# --------------------------------------------------------------------------
MARGIN = 20                   # gap between the window edge and any panel
GAP = 8                       # gap between neighbouring panels
PAD = 16                      # inner padding of a panel
RADIUS = 14                   # panel corner radius
RADIUS_SMALL = 9              # buttons, chips
SHADOW_PAD = 20               # transparent border baked around panels for the soft shadow

# --------------------------------------------------------------------------
# Type (pixels at 720p). Roles map to the chains in game/theme.py.
# --------------------------------------------------------------------------
SIZE_LABEL = 11               # small-caps labels
SIZE_SMALL = 12
SIZE_BODY = 14
SIZE_VALUE = 14               # monospaced secondary numbers
SIZE_BIG = 30                 # altitude / speed
SIZE_NAME = 18                # world name, panel titles
SIZE_TITLE = 26               # rocket name in the builder
SIZE_HERO = 66                # the big fading title
TRACK_LABEL = 1.4             # extra pixels between letters of small-caps labels
TRACK_NAME = 2.4
TRACK_HERO = 20.0

# --------------------------------------------------------------------------
# Motion
# --------------------------------------------------------------------------
NUMBER_EASE_RATE = 12.0       # 1/s; shown += (real - shown) * rate * dt
FADE_RATE = 6.0               # 1/s; hint and panel fades
TOAST_IN = 0.28               # seconds to slide in
TOAST_OUT = 0.35              # seconds to fade out
TOAST_MAX = 1                 # toasts up at once: a newer one waits for the one before to peel off
TOAST_JOIN_S = 0.25           # toasts arriving within this of the last one join it in one decal
TOAST_MIN_READ_S = 2.5        # a newer toast waits until the one up has been read this long (or its time is up)
TOAST_KEEP = ("good", "discovery", "danger")   # news: while one waits, no newer toast takes its place
TOAST_QUEUE = 3               # toasts that may wait behind the one up (a plain one gives way first)
ANGLE_STEPS = 240             # attitude sprites are cached at this many rotations

# --------------------------------------------------------------------------
# Thresholds
# --------------------------------------------------------------------------
FUEL_LOW = 0.20               # fuel bar turns to the warning colour
FUEL_CRITICAL = 0.08          # ... and to the danger colour, pulsing
TWR_BAD = 1.0                 # cannot lift off below this
TWR_OK = 1.2                  # comfortable above this
LANDING_AID_ALTITUDE = 300.0  # metres: the landing aid appears below this when descending
LANDING_AID_MIN_DESCENT = 0.5 # m/s downward before it appears
LANDING_AID_REACTION = 0.5    # seconds of falling added to the braking marker: time to notice it, press the key and
                              # for the throttle to open (the engines take 0.2 s), so a press ON the marker lands softly

# --------------------------------------------------------------------------
# Flight HUD on the kit's pixel grid (hud.py, hud_parts.py, attitude.py, lantern.py).
# LOGICAL pixels: the window is K screen pixels per logical pixel (game/ui/kit.py),
# so these never scale; the canvas does (640 x 360 at 720p and 1080p, 512 x 288 at 576p).
# --------------------------------------------------------------------------
HUD_EDGE = 4                  # every piece keeps this far from the window edge
HUD_GAP = 3                   # between neighbouring pieces
HUD_PAD = 4                   # inside a decal: the world tag, the high/low decal, toasts, the hint sheet
HUD_STRIP_H = 48              # the bottom decal strip: label, stencil value, a small line
HUD_STRIP_ROWS = (4, 17, 36)  # inside it: label capitals, value top, small line capitals
HUD_CELL_GAP_MIN = 10         # least space between two strip readouts
HUD_BAR_W = (40, 64)          # fuel and throttle bars: narrowest, widest (they grow into spare room)
HUD_BAR_H = 9
HUD_NUMBERS_MIN_W = 600       # narrower canvases drop the part numbers from the strip labels
HUD_PARTS = {"lantern": "1", "altitude": "12", "speed": "13", "fuel": "14", "throttle": "15", "attitude": "16"}
HUD_DIAL_D = 37               # the attitude roundel in the strip
HUD_DIAL_STEPS = 72           # it is baked at this many rotations
HUD_JAR = (46, 68)            # the lantern's sprue frame (w, h); it stands in the strip at the left
HUD_KEY_H = 14                # a key cap on the key strip (smaller than kit.KEY_H)
HUD_KEYS_ROW_GAP = 2          # the key strip: between its rows of keys ...
HUD_KEYS_GAP = 8              # ... between one key's label and the next key ...
HUD_KEYS_LABEL_GAP = 3        # ... between a key and its label ...
HUD_KEYS_PAD = (4, 3)         # ... inside it (sides, above and below the rows) ...
HUD_KEYS_MAX_ROWS = 3         # ... and the most rows it wraps to (the fewest that fit are used)
HUD_TOAST_H = 18              # one toast decal (one line); a second line adds HUD_TOAST_LINE
HUD_TOAST_LINE = 12
HUD_TOAST_MAX_W = 280         # toasts wrap at this width (or narrower, to keep clear of the corners)
HUD_TOAST_MIN_W = 120         # the toasts' lane is never narrowed below this by reserved rects
HUD_TOAST_MAX_LINES = 4       # lines one toast decal may carry (toasts in the same moment join)
HUD_TOAST_DROP = 2            # pixels a toast drops as it is pressed on (style.TOAST_IN)
HUD_TITLE_PAD = (12, 7)       # inside the title card: sides, top and bottom (it sits on an edge: see hud_draw._draw_title)
HUD_CLEAR_PAD = 4             # toasts and the title keep this far from the vessel and its markers (hud.keep_clear)
HUD_RULER_W = 34              # the landing ruler on the right edge (LAND and a pixel of decal each side)
HUD_RULER_H = (70, 150)       # its height: least, most
HUD_RULER_MARKS = (10, 25, 50, 100, 200)    # metres ticked on it (the scale is a square root)
HUD_CLOCK_NEAR = 0.8          # a free-flight clock turns hazard yellow at this fraction of par, hot red past par
HUD_SLIDE_RATE = 9.0          # 1/s: the key strip and the ruler slide in and out from their edges
HUD_INTRO_PX = 64             # arriving from the workshop, the pieces slide this far in from their edges
HUD_BLINK = 0.5               # seconds per blink (critical fuel, the opening call-out's key)
# Raw sim situation id -> theme role at the centre of the world tag's roundel.
HUD_SITUATION_ROLES: dict[str, str] = {
    "landed": "sprue",
    "flying": "decal_mark",
    "suborbital": "decal_mark",
    "orbiting": "hazard",
    "escaping": "roundel",
    "crashed": "ink_soft",
}

# --------------------------------------------------------------------------
# Built-in strings. Scenes may override any of them through the ``labels``
# argument of Hud / BuilderUI / ReportCard (player-facing text belongs to
# game/content/strings.py; the UI cannot import it, so it takes a dict).
# --------------------------------------------------------------------------
LABELS: dict[str, str] = {
    # HUD
    "altitude": "ALTITUDE",
    "speed": "SPEED",
    "throttle": "THROTTLE",
    "fuel": "FUEL",
    "twr": "TWR",
    "delta_v": "DELTA-V",
    "sas": "SAS",
    "apoapsis": "HIGH",
    "periapsis": "LOW",
    "time_to": "in",
    "warp": "TIME",
    "atmosphere": "IN AIR",          # the world tag's chip while flying in an atmosphere
    "landing": "LAND",
    "escape": "away",
    "mission_time": "T+",
    "steer": "STEER",
    "par": "PAR",
    "best": "BEST",
    # builder
    "parts": "PARTS",
    "rocket": "ROCKET",
    "wet_mass": "WET MASS",
    "thrust_to_weight": "THRUST / WEIGHT",
    "height": "HEIGHT",
    "stages": "STAGES",
    "notes": "NOTES",
    "notes_none": "Nothing to worry about.",
    "markers": "MARKERS",
    "com": "Centre of mass",
    "cop": "Centre of pressure",
    "thrust": "Thrust line",
    "marker_tip": "Keep the mass above the pressure and it flies straight.",
    "launch": "LAUNCH",
    "clear": "Clear",
    "symmetry": "Symmetry",
    "starters": "STARTERS",
    "ready": "Ready when you are. Press Enter.",
    "build_hint": "Left click to place, right click to remove, 1-9 to pick a part.",
    "reroll": "New name",
    "reroll_key": "Tab",
    "launch_key": "Enter",
    "mirror": "MIRROR",
    "mirror_key": "M",
    "menu": "MENU",
    "goal": "NEXT GOAL",
    "goal_key": "G",
    "par": "PAR",
    "best": "BEST",
    "shift": "Shift",
    "key": "KEY",
    "com_short": "MASS",
    "cop_short": "AIR",
    "thrust_short": "PUSH",
    "first_pick": "Pick the pod",
    "first_place": "Put it on the pad",
    "remove": "Right click removes",
    # report card
    "card_title": "FLIGHT CARD",
    "flight_no": "No.",
    "cause": "PROBABLE CAUSE",
    "recommendation": "RECOMMENDATION",
    "firsts": "FIRSTS",
    "quicker": "QUICKER",
    "new_best": "NEW BEST",
    # story card
    "story_time": "TIME",
    "story_best": "BEST",
    "story_endings": "ENDINGS",
    "story_again": "Play again",
    "story_menu": "Back to the menu",
}

# Category headings in the builder palette, in display order. Unknown
# categories are appended after these with an upper-cased name.
CATEGORIES: tuple[tuple[str, str], ...] = (
    ("command", "COMMAND"),
    ("tank", "TANKS"),
    ("engine", "ENGINES"),
    ("structure", "STRUCTURE"),
    ("aero", "AERO"),
    ("utility", "UTILITY"),
)

# --------------------------------------------------------------------------
# The workshop in Sprue and Decals (game/ui/builder*.py). Logical pixels on
# the kit's grid (game/ui/kit.py: about 640 x 360, scaled by a whole K).
# --------------------------------------------------------------------------
WS_MARGIN = 6                 # window edge to the sprue, the sheet and the name label
WS_GAP = 4                    # between neighbouring pieces
WS_STRIP_H = 32               # the bottom strip: starters, mirror, clear, LAUNCH
WS_LABEL_H = 26               # the name's box-art label at the top
WS_SHEET_W = 190              # the decal sheet: stats, next goal, notes, marker key
WS_SHEET_PAD = 6              # inside the sheet
WS_SPRUE_COLS = 2             # parts across a sprue
WS_SPRUE_MAIN = 10            # parts on the first sprue (keys 1-9, 0); the rest go on a second (Shift + 1-9)
WS_SPRUE_RUNNER = 2           # plastic between two parts
WS_SPRUE_CELL = (16, 34)      # smallest and largest part opening
WS_SPRUE_TAB = (9, 12)        # the number tab on each opening (w, h)
WS_MAT_RULER = 18             # the cutting mat's ruler band (left edge)
WS_MAT_BAND = 3               # ... and its other three edges
WS_MAT_MAJOR = 5              # a ruler number and a cross every this many cells
WS_CELL = (6, 16)             # smallest and largest build-grid cell
WS_GUTTER = 22                # least room beside the mat for the notes' circled numbers
WS_TIP_W = 164                # a part's tooltip card
WS_LINE = 12                  # pitch of wrapped lines of text
WS_BOX_H = 22                 # a starter's box-art tab
WS_BUTTON_H = 16              # mirror, clear, menu, reroll, goal arrows
WS_LAUNCH_H = 24
WS_SHAKE = 3                  # logical pixels the launch reason shakes when LAUNCH is refused
WS_ICON_ALPHA = 128           # a part icon pixel is solid at or above this alpha, else clear
WS_COMPACT_H = 320            # below this logical height the sheet uses its compact form
WS_NOTE_SECONDS = 3.2         # how long a one-line message stays under the name

# Raw sim situation id -> (friendly text, theme colour role for the status dot).
# Strings that are not keys here are shown as given.
SITUATIONS: dict[str, tuple[str, str]] = {
    "landed": ("Landed", "ui_accent"),
    "flying": ("In flight", "ui_accent_alt"),
    "suborbital": ("Coasting", "ui_accent_alt"),
    "orbiting": ("In orbit", "ui_good"),
    "escaping": ("Leaving", "orbit_next"),
    "crashed": ("Resting", "ui_danger"),
}

# SAS mode id -> short label.
SAS_LABELS: dict[str, str] = {
    "off": "OFF",
    "hold": "HOLD",
    "prograde": "PROGRADE",
    "retrograde": "RETRO",
    "up": "UP",
}

# Toast kind -> theme colour role for its dot and edge.
TOAST_KINDS: dict[str, str] = {
    "info": "ui_accent_alt",
    "good": "ui_good",
    "warn": "ui_warn",
    "danger": "ui_danger",
    "discovery": "ui_accent",
}

# --------------------------------------------------------------------------
# The flight card and the story card (game/ui/report.py, game/ui/story_card.py):
# a page of the kit's instruction sheet. Logical pixels (kit grid), seconds.
# --------------------------------------------------------------------------
# Seal kind -> (fill role, ink role). The decal seals: the flight's stamp and a story's ending. (The NEW BEST
# decal is kit.clock in its yellow "warning" state, the "new!" sticker of a kit box, laid over the BEST readout.)
SEAL_KINDS: dict[str, tuple[str, str]] = {
    "good": ("roundel", "paper"),      # TEXTBOOK: a cobalt medal
    "warn": ("decal", "ink"),          # CLOSE ENOUGH
    "bad": ("paper", "ink"),           # GOOD TRY: ink only, never red (nothing is burning on a card)
    "info": ("sprue", "ink"),          # PROGRESS: kit plastic
    "ending": ("roundel", "paper"),    # a story's best ending
    "ending_alt": ("decal", "ink"),    # its second-best ending
}
SEAL_PAD = 4                  # seal: inner padding round the stencil, inside its double edge
CARD_W = 560                  # page width, cut to the canvas less CARD_MARGIN at each side
CARD_MARGIN = 8               # page to window edge, at least
CARD_INSET = 18               # page edge to its content (clear of the registration marks)
CARD_TOP = 13                 # page top to the box-art label
CARD_GUTTER = 16              # between the two columns
CARD_SPLIT = 0.48             # share of the content width for the left column (the instructions)
CARD_LINE = 13                # pitch of body text lines (capitals 10, descenders 3)
CARD_ROW = 13                 # pitch of a parts-list row
CARD_GAP = 7                  # between blocks in a column
CARD_LABEL_PAD = 5            # box-art label: stencil inset
CARD_STEP_INDENT = 19         # a numbered step's text, right of its circled number
CARD_READOUT_STEP = 66        # TIME, PAR and BEST readouts, left edge to left edge
CARD_MAX_STATS = 7            # longer parts lists are cut so the card stays a card
CARD_MAX_FIRSTS = 4
CARD_MAX_TEXT_LINES = 4       # per instruction; the last line ends in "..."
CARD_MAX_SPLITS = 2
CARD_RISE = 0.30              # seconds for the page to rise into place (exponential ease-out)
CARD_SEAL_AT = 0.42           # seconds after appearing when the seal starts to slide on
CARD_SEAL_TIME = 0.26         # seconds the seal takes to slide into place; the card has settled after
CARD_SEAL_TRAVEL = (18, -6)   # logical pixels the seal starts away from its place (a waterslide decal)
STORY_CARD_W = 440            # the story card's page width (cut to the canvas like CARD_W)

# --------------------------------------------------------------------------
# The Controls page (game/ui/controls.py): a decal sheet over the sky. Logical pixels (kit grid), seconds.
# --------------------------------------------------------------------------
CTL_MARGIN = 8                # the window's edge to the sheet
CTL_INSET = (15, 12)          # the sheet's edge to its content: sides (clear of the registration marks), top and bottom
CTL_TAB_GAP = 4               # between two tabs
CTL_TAB_PAD = 3               # inside a tab: round its number and its name
CTL_TAB_NUMBER = 12           # a tab's number: a square of sprue plastic
CTL_RULE_GAP = 5              # the header to the rule under it, and the rule to the list
CTL_SIDE_SHARE = 0.36         # the side panel's share of the content width ...
CTL_SIDE_W = (150, 236)       # ... kept between these
CTL_COLUMN_GAP = 10           # the list to the side panel
CTL_ROW_H = 18                # a row of the list: a key cap (kit.KEY_H) and a pixel either side
CTL_HEAD_H = 16               # a group's heading
CTL_ROW_INDENT = 6            # a row's cap, in from the list's left edge (room for the chosen row's notch)
CTL_CAP_COL = (28, 56)        # the cap column: at least, at most (a wider cap pushes its own row's words over)
CTL_LABEL_GAP = 6             # a cap to its words
CTL_ALSO_W = 360              # a list at least this wide also shows a row's other keys, faintly, at its right
CTL_SCROLL_W = 3              # the scroll bar at the list's right edge
CTL_SIDE_PAD = 6              # inside the side panel
CTL_LINE = 13                 # pitch of wrapped lines in the side panel
CTL_COUNTDOWN_H = 7           # the hazard bar that runs down while a row waits for a key
CTL_FOOT_GAP = 6              # the list to the key strip at the page's foot
CTL_HINT_GAP = (3, 10)        # the key strip: a cap to its words, and one hint to the next
CTL_TAIL_PAD = 4              # a row's right end to its last mark
CTL_NOTE_PAD = 3              # the note's paper plate: inset of its text


def scale_for(size: tuple[int, int]) -> float:
    """UI scale for a window size: 1.0 at 1280x720, 0.8 at 1024x576."""
    w, h = size
    k = min(w / BASE_SIZE[0], h / BASE_SIZE[1])
    return max(MIN_SCALE, min(MAX_SCALE, k))


class Style:
    """Scaled metrics for one window size. Cheap; make one per widget."""

    def __init__(self, size: tuple[int, int], shrink: float = 1.0) -> None:
        self.size = (int(size[0]), int(size[1]))
        self.scale = scale_for(self.size) * shrink      # shrink < 1 squeezes an oversized card
        self.margin = self.s(MARGIN)
        self.gap = self.s(GAP)
        self.pad = self.s(PAD)
        self.radius = self.s(RADIUS)
        self.radius_small = self.s(RADIUS_SMALL)
        self.shadow_pad = SHADOW_PAD

    def s(self, px: float) -> int:
        """Scale a 720p pixel measure to this window, rounded, never below 1."""
        return max(1, int(round(px * self.scale)))

    def f(self, px: float) -> float:
        """Scale without rounding (for sub-pixel shape maths)."""
        return px * self.scale


def groove() -> tuple[int, int, int]:
    """The dark of recessed things (bar tracks, dial faces): deeper than space."""
    return tuple(int(v * 0.6) for v in theme.ACTIVE.space)


def glint() -> tuple[int, int, int]:
    """The light of glass edges and highlights: the panel edge pushed toward the text colour."""
    return mix(theme.ACTIVE.ui_panel_edge[:3], theme.ACTIVE.ui_text, 0.55)


def ink_on_accent() -> tuple[int, int, int]:
    """Dark text for sitting on the amber accent (the LAUNCH button)."""
    return mix(theme.ACTIVE.metal_dark, theme.ACTIVE.trim, 0.12)


def color(role: str) -> tuple[int, int, int]:
    """RGB of a theme colour role by name (alpha, if any, is dropped)."""
    c = getattr(theme.ACTIVE, role)
    return (c[0], c[1], c[2])


def mix(a: tuple[int, ...], b: tuple[int, ...], t: float) -> tuple[int, int, int]:
    """Linear blend of two RGB colours, t=0 gives a, t=1 gives b."""
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )
