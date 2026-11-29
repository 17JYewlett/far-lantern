"""Tunable numbers for the procedural part art (the art module's data table).

Everything a designer might want to nudge lives here rather than inside the
drawing code. Lengths are in build-grid CELLS unless a name says otherwise
(one cell is config.CELL_M metres and `ppm` pixels in a sprite).
"""
from __future__ import annotations

# --- baking -----------------------------------------------------------------
SUPERSAMPLE = 3            # parts are drawn at this multiple of the final size, then box-filtered down
OVERDRAW_CELLS = 0.25      # margin a part may draw into when it is composed into a design
                           # (side parts tuck their roots under the hull with it)
ALBEDO_BLEED_PASSES = 3    # colour is dilated this many pixels into transparent texels (no dark fringes when filtered)

# --- silhouette ---------------------------------------------------------------
HULL_INSET = 0.03          # round hulls stop this far short of the cell edge so the edge can anti-alias
MIN_HAIRLINE_PX = 0.62     # seams never get thinner than this many final pixels

# --- normals ------------------------------------------------------------------
EDGE_NORMAL = 0.94         # how close to grazing a cylinder normal gets at the silhouette (1 = fully sideways)
MIN_NORMAL_Z = 0.22        # every normal keeps at least this much "toward the viewer"
BUMP_STRENGTH = 1.0        # scales the detail height field (seams, bevels, rivets) into the normal map
BUMP_SLOPE_MAX = 1.5       # clamp so a hard step cannot produce a wild normal

# --- baked ambient occlusion (the only shading allowed in the albedo) ---------------
RIM_AO = 0.20              # darkening at the silhouette of round parts
RIM_AO_POWER = 3.0
SEAM_AO = 0.34             # darkening where two stacked parts meet (render_design)
SEAM_AO_WIDTH = 0.065      # gaussian sigma of that seam shadow
CONTACT_AO = 0.30          # shadow a stack part drops onto a side part tucked beside it
CONTACT_AO_WIDTH = 0.22

# --- detail -------------------------------------------------------------------
DETAIL_PPM = 48            # below this resolution rivets and bolts are skipped (they would only be noise)

# --- glow ---------------------------------------------------------------------
WINDOW_GLOW = 1.0          # emissive strength of the pod porthole (the renderer may scale emissive into HDR)
EMBER_GLOW = 0.52          # idle glow of an engine throat: a pilot light, not a plume
LAMP_GLOW = 1.0            # launch-pad lamp

# --- launch pad -----------------------------------------------------------------
PAD_SIZE_CELLS = (8, 6)    # width, height of the pad sprite
PAD_DECK_CELLS = 0.30      # height of the two side platforms above the sprite's bottom edge (the ground)
PAD_PLATE_CELLS = 0.07     # height of the blast plate in the trench, where the rocket stands
PAD_TRENCH_HALF_CELLS = 1.35   # half-width of the flame trench under the rocket

# --- lit previews (part_icon, tools/parts_sheet.py). The game renderer has its own lights. ---
PREVIEW_LIGHT = (-0.55, 0.52, 0.65)   # direction TO the light: upper left, a little toward the viewer
PREVIEW_SUN_GAIN = 1.15
PREVIEW_AMBIENT_GAIN = 3.2            # theme.ambient is very dark; previews lift it so shadow sides stay readable
PREVIEW_EMISSIVE_GAIN = 1.25

# --- palette icons --------------------------------------------------------------
ICON_FILL = 0.88           # fraction of the icon square a part may occupy
ICON_REF_CELLS = 2.3       # parts no bigger than this share one scale; bigger ones shrink to fit
ICON_HALO = 0.55           # strength of the soft glow around emissive pixels in an icon

# --- pixel art (game/art/pixel.py; on while config.PIXEL_ART_PARTS) ---------------
ART_PX = 16                # art pixels per build-grid cell: a two-wide hull is 32 art pixels across.
                           # config.PIXEL_SPRITE_PPM is ART_PX / CELL_M, so the sprite shader's blocks
                           # land exactly on art pixels (2 x 2 texels each at SPRITE_PPM 32)
PIXEL_MARGIN = 4           # art pixels of overdraw margin round a part (= OVERDRAW_CELLS * ART_PX)
CANOPY_ART_PX = 12         # art pixels per cell of the open canopy: render_canopy() bakes at 24 ppm in
                           # flight, so each art pixel is 2 x 2 texels there too (a 48 x 55 grid)
# Shade ramps. Each ramp is a theme role (or a mix of two: (role_a, role_b, t)) and five amounts,
# one per shade HI, LIGHT, MID, DARK, DEEP: a positive amount leans the role toward the warm white of
# the sun, a negative one toward the navy ink. So lighter shades warm up and darker ones cool down
# (hue shifting). Light roles (cream, cool white) put MID a little below the role, so the lit side
# can still step up.
PIXEL_WARM_WHITE = 0.55    # the light target: the sun role lifted this far toward white
PIXEL_RAMPS = {
    #  name          base                                   HI     LIGHT  MID    DARK   DEEP
    "hull":       ("hull",                              (0.70, 0.30, -0.06, -0.26, -0.50)),
    "hull_alt":   ("hull_alt",                          (0.70, 0.30, -0.06, -0.26, -0.50)),
    "trim":       ("trim",                              (0.55, 0.22, 0.00, -0.30, -0.55)),
    "trim_alt":   ("trim_alt",                          (0.55, 0.22, 0.00, -0.30, -0.55)),
    "steel":      (("metal", "hull_alt", 0.45),         (0.55, 0.22, 0.00, -0.28, -0.52)),
    "metal":      ("metal",                             (0.45, 0.18, 0.00, -0.32, -0.58)),
    "metal_dark": ("metal_dark",                        (0.32, 0.12, 0.00, -0.30, -0.55)),
    "glass":      (("metal_dark", "window_glow", 0.45), (0.60, 0.30, 0.00, -0.30, -0.55)),
    "ember":      (("metal_dark", "flame_edge", 0.60),  (0.50, 0.25, 0.00, -0.30, -0.55)),
}
# cylinder banding across a round body, as fractions of its width from the LEFT (lit) edge:
# MID rim | LIGHT | one HI column | LIGHT | MID | DARK
CYL_BANDS = (0.09, 0.42, 0.68)   # LIGHT starts, MID starts, DARK starts
CYL_HI_AT = 0.24                 # where the one-pixel highlight line sits
