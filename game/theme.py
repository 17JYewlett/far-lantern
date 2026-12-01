"""Palette and font roles.

Drawing code asks for a ROLE (theme.ink, theme.decal), never a literal colour.
Re-skinning the whole game is a matter of adding one Theme below and pointing
ACTIVE at it.

Colours here are 8-bit sRGB (what pygame wants). Use `linear()` to get linear
floats for shaders, `contrast()` for the WCAG ratio of two of them.

The active theme is Sprue and Decals (docs/DECISIONS.md, entry 34): the
interface is a plastic model kit. Its roles:

    decal, decal_edge, decal_mark   pale decal-sheet blue, its 1 px edge, the small part numbers
    ink, ink_soft, ink_deep         navy print ink, secondary text, the deepest ink (outlines over the world)
    paper, paper_rule               cool white instruction-sheet paper and its faint rules
    sprue, sprue_light, sprue_dark  green-grey plastic frames: body, top-left light, bottom-right shade
    sprue_ink                       dark green for "done" marks on a decal
    hazard                          hazard yellow (fuel, warnings), striped with ink
    hot, hot_dark                   the one hot red, only for what is burning or acting now
    roundel                         the cobalt ring of a roundel decal
    sky_ink, sky_ink_soft           text and lines drawn straight onto the world (over space)

The earlier roles (ui_text, ui_panel, ui_accent, ...) are kept and mapped onto
these, so code not yet converted still runs and still reads.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

Color = tuple[int, int, int]
ColorA = tuple[int, int, int, int]

#: The bundled pixel face (SIL OFL, licence beside it), relative to the project root.
PIXEL_FONT = "assets/fonts/Jersey10-Regular.ttf"


@dataclass(frozen=True)
class Theme:
    name: str

    # --- space and light -------------------------------------------------
    space: Color = (9, 11, 28)            # deep indigo, never pure black
    nebula_a: Color = (38, 30, 84)        # violet
    nebula_b: Color = (16, 62, 84)        # teal
    nebula_c: Color = (96, 40, 80)        # rose
    sun: Color = (255, 236, 200)
    ambient: Color = (40, 46, 92)         # fill light on unlit sides

    # --- rocket materials --------------------------------------------------
    hull: Color = (240, 232, 218)         # warm cream
    hull_alt: Color = (212, 220, 232)     # cool white, used for tanks
    trim: Color = (232, 112, 84)          # coral stripes, fins, nose
    trim_alt: Color = (72, 168, 160)      # teal accents
    metal: Color = (92, 98, 118)
    metal_dark: Color = (44, 46, 60)
    window_glow: Color = (255, 190, 110)  # the lantern-light in the pod window

    # --- fire --------------------------------------------------------------
    flame_core: Color = (255, 244, 220)
    flame_mid: Color = (255, 190, 96)
    flame_edge: Color = (255, 110, 60)
    flame_calm: Color = (120, 190, 255)   # the blue of a flame in free fall
    smoke: Color = (70, 66, 80)

    # --- Marmalade, the toy volcano next door to Warm Ground's camp (game/scenes/io_volcano.py) ---------
    marmalade: Color = (224, 124, 54)     # her cone: marmalade orange
    marmalade_band: Color = (168, 76, 50)  # the rust strata striped round it
    sulphur: Color = (238, 208, 100)      # the sulphur crust on her rim (and Io's puffs)
    lava: Color = (255, 156, 60)          # the glow in her caldera (the hot red joins it only while she erupts)

    # --- lines and markers ---------------------------------------------------
    orbit_line: Color = (140, 220, 255)
    orbit_next: Color = (255, 190, 120)   # the patch after a sphere-of-influence change
    guide_line: Color = (188, 136, 246)   # reference approach / landing guide over the world
    marker_ap: Color = (255, 170, 120)
    marker_pe: Color = (130, 230, 200)
    body_orbit: Color = (110, 120, 170)

    # --- UI (the first mockup's roles; Sprue and Decals maps them below) ------
    ui_panel: ColorA = (18, 22, 44, 190)
    ui_panel_edge: ColorA = (150, 165, 220, 56)
    ui_text: Color = (240, 236, 226)
    ui_text_dim: Color = (160, 168, 196)
    ui_accent: Color = (255, 190, 110)    # amber
    ui_accent_alt: Color = (120, 220, 200)  # teal
    ui_good: Color = (140, 230, 170)
    ui_warn: Color = (255, 200, 100)
    ui_danger: Color = (255, 120, 110)

    # --- Sprue and Decals: the model-kit interface ----------------------------
    decal: Color = (188, 221, 232)        # waterslide decal sheet
    decal_edge: Color = (143, 188, 203)   # the 1 px edge of a decal, registration crosses
    decal_mark: Color = (84, 126, 152)    # the small part number printed on a decal
    ink: Color = (23, 38, 77)             # navy print ink
    ink_soft: Color = (60, 88, 124)       # secondary text on decal or paper
    ink_deep: Color = (15, 26, 56)        # deepest ink: outlines that sit on the world
    paper: Color = (236, 241, 243)        # cool white instruction-sheet paper (not cream)
    paper_rule: Color = (196, 210, 220)   # faint rules and fold lines on paper
    sprue: Color = (142, 154, 91)         # green-grey plastic
    sprue_light: Color = (171, 182, 120)  # its lit top and left edge
    sprue_dark: Color = (109, 120, 68)    # its shaded bottom and right edge, gate stubs
    sprue_ink: Color = (58, 72, 40)       # "done" marks printed on a decal
    hazard: Color = (244, 194, 13)        # hazard yellow, striped with ink
    hot: Color = (202, 44, 36)            # the one hot red: burning or acting now
    hot_dark: Color = (150, 30, 28)       # a pressed hot control
    roundel: Color = (43, 87, 179)        # the cobalt ring of a roundel decal
    sky_ink: Color = (236, 241, 243)      # text and call-outs drawn straight onto the world
    sky_ink_soft: Color = (172, 190, 214)

    # --- fonts ---------------------------------------------------------------
    # Each chain: a font file path (relative to the project root) or a
    # system font name for pygame; the first one that exists is used.
    fonts_ui: tuple[str, ...] = ("avenirnext", "avenir", "helveticaneue", "segoeui", "dejavusans", "arial")
    fonts_display: tuple[str, ...] = ("avenirnextcondensed", "futura", "gillsans", "trebuchetms", "dejavusans", "arial")
    fonts_mono: tuple[str, ...] = ("sfmono", "menlo", "consolas", "dejavusansmono", "couriernew")


COZY_COSMOS = Theme(name="cozy-cosmos")

_BASE = Theme(name="_defaults")      # field defaults, to map the old roles onto the new ones

SPRUE_AND_DECALS = replace(
    _BASE,
    name="sprue-and-decals",
    # earlier UI roles, mapped onto the kit (text sits on decals, so it is ink)
    ui_panel=(*_BASE.decal, 255),
    ui_panel_edge=(*_BASE.decal_edge, 255),
    ui_text=_BASE.ink,
    ui_text_dim=_BASE.ink_soft,
    ui_accent=_BASE.hot,
    ui_accent_alt=_BASE.roundel,
    ui_good=_BASE.sprue_ink,
    ui_warn=_BASE.hazard,
    ui_danger=_BASE.hot,
    # lines over the world: the predicted path is decal blue, what comes after it paper
    orbit_line=_BASE.decal,
    orbit_next=_BASE.paper,
    marker_ap=_BASE.paper,
    marker_pe=_BASE.decal,
    # type: the bundled pixel face first, then the system chains as a fallback
    fonts_ui=(PIXEL_FONT, *_BASE.fonts_ui),
    fonts_display=(PIXEL_FONT, *_BASE.fonts_display),
    fonts_mono=(PIXEL_FONT, *_BASE.fonts_mono),
)

ACTIVE: Theme = SPRUE_AND_DECALS


def linear(color: tuple[int, ...]) -> tuple[float, ...]:
    """8-bit sRGB (with optional alpha) -> linear floats in 0..1."""
    out = []
    for i, c in enumerate(color):
        v = c / 255.0
        if i < 3:
            v = v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        out.append(v)
    return tuple(out)


def luminance(color: tuple[int, ...]) -> float:
    """WCAG relative luminance of an 8-bit sRGB colour (alpha ignored)."""
    r, g, b = linear(tuple(color[:3]))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: tuple[int, ...], bg: tuple[int, ...]) -> float:
    """WCAG contrast ratio of two 8-bit sRGB colours, 1.0 to 21.0."""
    a, b = luminance(fg), luminance(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


#: The pairs the interface relies on: (foreground role, background role, minimum ratio).
CONTRAST_PAIRS: tuple[tuple[str, str, float], ...] = (
    ("ink", "decal", 4.5),
    ("ink", "paper", 4.5),
    ("paper", "ink", 4.5),
    ("ink", "hazard", 4.5),
    ("paper", "hot", 4.5),
    ("ink_soft", "decal", 4.5),
    ("ink_soft", "paper", 4.5),
    ("roundel", "decal", 4.5),
    ("sprue_ink", "decal", 4.5),
    ("ink", "sprue", 4.5),
    ("sky_ink", "space", 4.5),
    ("decal_mark", "decal", 3.0),     # the part number: a printed index, held to the large-text floor
)
