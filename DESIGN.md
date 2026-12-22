---
name: Far Lantern
description: The interface is the model kit you are still building. Sprue and Decals, pixel art on one integer grid.
colors:
  decal: "#BCDDE8"
  decal-edge: "#8FBCCB"
  decal-mark: "#547E98"
  ink: "#17264D"
  ink-soft: "#3C587C"
  ink-deep: "#0F1A38"
  paper: "#ECF1F3"
  paper-rule: "#C4D2DC"
  sprue: "#8E9A5B"
  sprue-light: "#ABB678"
  sprue-dark: "#6D7844"
  sprue-ink: "#3A4828"
  hazard: "#F4C20D"
  hot: "#CA2C24"
  hot-dark: "#961E1C"
  roundel: "#2B57B3"
  sky-ink: "#ECF1F3"
  sky-ink-soft: "#ACBED6"
  space: "#090B1C"
  marmalade: "#E07C36"
  marmalade-band: "#A84C32"
  sulphur: "#EED064"
  lava: "#FF9C3C"
typography:
  body:
    fontFamily: "Jersey 10, Avenir Next, Helvetica Neue, DejaVu Sans, Arial, sans-serif"
    fontSize: "18.67px"
    fontWeight: 400
    lineHeight: "15px"
    letterSpacing: "0px"
  label:
    fontFamily: "Jersey 10, Avenir Next, Helvetica Neue, DejaVu Sans, Arial, sans-serif"
    fontSize: "18.67px"
    fontWeight: 400
    lineHeight: "15px"
    letterSpacing: "0px"
  stencil-small:
    fontFamily: "Kit Stencil (drawn in code, game/ui/stencil.py)"
    fontSize: "10px"
    lineHeight: 1
    letterSpacing: "1px"
  stencil-readout:
    fontFamily: "Kit Stencil (drawn in code, game/ui/stencil.py)"
    fontSize: "16px"
    lineHeight: 1
    letterSpacing: "2px"
  stencil-display:
    fontFamily: "Kit Stencil (drawn in code, game/ui/stencil.py)"
    fontSize: "24px"
    lineHeight: 1
    letterSpacing: "3px"
rounded:
  none: "0px"
spacing:
  hud-gap: "3px"
  hud-edge: "4px"
  hud-pad: "4px"
  ws-gap: "4px"
  ws-margin: "6px"
  card-gap: "7px"
  card-inset: "18px"
components:
  decal:
    backgroundColor: "{colors.decal}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "4px"
  strip:
    backgroundColor: "{colors.decal}"
    textColor: "{colors.ink}"
    height: "48px"
  keycap:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    height: "16px"
    padding: "2px 4px"
  button-launch:
    backgroundColor: "{colors.hot}"
    textColor: "{colors.paper}"
    typography: "{typography.stencil-readout}"
    height: "24px"
  button-launch-hover:
    backgroundColor: "{colors.hot-dark}"
    textColor: "{colors.paper}"
  button-launch-blocked:
    backgroundColor: "{colors.decal}"
    textColor: "{colors.ink-soft}"
  menu-card:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    padding: "4px"
  menu-card-selected:
    backgroundColor: "{colors.decal}"
    textColor: "{colors.ink}"
  clock:
    backgroundColor: "{colors.decal}"
    textColor: "{colors.ink}"
    typography: "{typography.stencil-display}"
    padding: "4px"
  clock-warning:
    backgroundColor: "{colors.hazard}"
    textColor: "{colors.ink}"
  clock-danger:
    backgroundColor: "{colors.hot}"
    textColor: "{colors.paper}"
  sheet:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    padding: "18px"
  sprue-frame:
    backgroundColor: "{colors.sprue}"
    textColor: "{colors.ink}"
  dialogue-caption:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sky-ink}"
    padding: "4px"
---

# Design System: Far Lantern

This file records the visual system the interface ships with, read from the
code and from hidden screenshots of the build. It is not the game's brief:
that is [docs/DESIGN.md](docs/DESIGN.md) (pillars, hook, tone). The story of
each design choice and why is [docs/handbook/design.md](docs/handbook/design.md).
The intent this system came from is the direction contract in
[.impeccable/surfaces/game-ui.md](.impeccable/surfaces/game-ui.md); where the
two differ, this file follows the code. The machine-readable extras (tonal
ramps, motion, component snippets) are in `.impeccable/design.json`.

Units. Every size here is a LOGICAL pixel on the kit's grid. The window is
drawn at 800 x 450 logical pixels at the default 1600x900 and scaled up by a
whole number K with nearest-neighbour:
`K = max(1, int(window_height / 380 + 0.5))` (`game/ui/kit.py`,
`LOGICAL_HEIGHT`), so K is 2 at 1600x900, 1280x720 and 1024x576 and 3 at
1920x1080. Multiply by K for screen pixels. Colours are the roles in
`game/theme.py` (`SPRUE_AND_DECALS`, the `ACTIVE` theme); code asks for a role
by name, never a literal.

## Overview

**Creative North Star: "The Kit You Are Still Building"**

The interface is a plastic model kit. The rocket's parts hang on numbered
sprue frames, every readout is a numbered waterslide decal, every hint is a
call-out from a one-ink instruction sheet, and the end of a flight is a page
of that sheet with a decal seal pressed on. The world (sky, worlds, rocket,
flame) is drawn by the renderer underneath and owns the centre of the frame;
the interface lives on the edges as flat pieces of printed plastic and paper.

It is pixel art on one grid. Every interface pixel is on or off, drawn at
logical size and scaled by a whole K, so one screen has one pixel size.
Density is low on the flight screen (a bottom strip, a world tag, a clock,
one call-out) and higher on the workshop and the cards, where it reads like
the parts list of a kit. Type is a bundled pixel face (Jersey 10) for words
and a stencil face drawn in code for numbers and titles.

It rejects the usual space-game interface: frosted rounded panels floating
over the scene, a cyan or orange accent on dark glass, tracked capital
labels. That look was the first mockup and was replaced (docs/DECISIONS.md,
entry 34).

**Key Characteristics:**
- Flat fills, 1 px edges, corners notched by one pixel; no radius anywhere.
- Navy ink on pale decal blue or cool paper; one hot red, rationed.
- Part numbers in decal-mark blue before every readout label ("12 ALTITUDE").
- Stencil numerals with bridges, tabular digits, so a running clock never shifts.
- Solid lines for what exists now, dashed for what is predicted.
- Edge strips and corner pieces; nothing floats in the middle of the flight screen.

## Colors

A cool printed-plastic palette: navy ink on pale blue and white, a
green-grey sprue, and two signal colours (hazard yellow, hot red) held back
for state.

### Primary
- **Navy Print Ink** (ink): all text and line work on decals and paper; the keycap and circle outlines; the arrowheads. On the deepest edges over the world it is **Deepest Ink** (ink-deep), the outer ring of a roundel and the kit-box lid's band.
- **Waterslide Decal Blue** (decal): the readout strip, the world tag, the clock, toasts, the workshop's sheet, the chosen menu card. Its **Decal Edge** (decal-edge) is the 1 px border and the registration crosses on the strip's top edge.

### Secondary
- **Kit Sprue Green-Grey** (sprue): the frames parts hang on: the workshop's parts sprues and the lantern's frame (part No. 1). Lit on top and left by **Sprue Light** (sprue-light), shaded bottom and right by **Sprue Shade** (sprue-dark). **Done-Mark Green** (sprue-ink) prints ticks on a decal.

### Tertiary
- **Hazard Yellow** (hazard): fuel, warnings and hurry. The fuel gauge is hazard yellow striped with ink every 4 px; low fuel gets a hazard chip; the clock turns hazard yellow near par; an active time-warp tag is hazard; NEW BEST is a hazard clock decal.
- **Hot Red** (hot): only what is burning or acting now. The throttle bar while the engine burns, the LAUNCH button, the clock past par, and Marmalade once she erupts: the letters of her MARMALADE plate and the fill of her edge tag. **Pressed Hot** (hot-dark) is the hovered or pressed LAUNCH.
- **Roundel Cobalt** (roundel): the ring of the world tag's roundel and of the attitude dial, the IN AIR chip, the steering mode word, the best seal on a card.

### Neutral
- **Instruction Paper** (paper): the flight card and story card pages, the menu's side panel, unchosen menu cards, tooltips, ink-on-paper keycaps. **Paper Rule** (paper-rule) draws its faint inner rule and dividers.
- **Part-Number Blue** (decal-mark): the small part numbers printed before labels and on menu cards ("Kit No. 1"). Held to the large-text contrast floor (3.0), not body text.
- **Secondary Ink** (ink-soft): second lines, units of state ("Landed", "In orbit"), unchosen items.
- **Sky Ink** (sky-ink, the same value as paper) and **Sky Ink Soft** (sky-ink-soft): text and call-outs drawn straight onto a dark sky, such as map labels and a call-out over night.
- **Deep Indigo Space** (space): the background of space. Never pure black.

### World: Marmalade
Four roles for Warm Ground's toy volcano, Marmalade, next door to Io's camp. They are the world's colours, not the interface's: `game/scenes/io_volcano.py` builds her pixel-art shade ramps from them, as the rockets' ramps come from their roles. Her particles keep their own colours in the `MARMALADE_*` tables of `game/render/particles.py`.
- **Marmalade Orange** (marmalade): her cone.
- **Rust Band** (marmalade-band): the rust stripes painted round her, like a toy's.
- **Sulphur Crust** (sulphur): the crust on her rim, dripping down her flanks.
- **Lava Glow** (lava): the glow in her caldera. Asleep it is an ember, in the last minute the caldera is bright and its walls lit, and awake the pool and two rills down her flanks glow.

### Named Rules
**The One Hot Red Rule.** Hot red marks only what is burning or acting now. A failed flight's seal is ink on paper ("GOOD TRY"), and nearly-empty fuel is hazard tape, never red: nothing on a card is burning. Marmalade has none while she sleeps or stirs: the hot red appears only in her awake picture (it joins the lava glow at the ends of her pool and in her rills), and in her plate and tag once she erupts.

**The Ink-On-Decal Rule.** Text sits on a decal or paper in navy ink, or on the sky in sky ink. Every pair the interface relies on is listed in `theme.CONTRAST_PAIRS` and held to 4.5:1 (3.0 for the part number); add a pair there before using a new one.

## Typography

**Body Font:** Jersey 10, bundled at `assets/fonts/Jersey10-Regular.ttf` (SIL OFL), with the system chains in `game/theme.py` as a fallback.
**Display / Numeral Font:** the Kit Stencil, drawn in code in `game/ui/stencil.py`; no file.

**Character:** a friendly pixel face for words, and a chamfered stencil with bridges for numbers and titles, like the numbers sprayed on a kit box.

Jersey 10 has one native size: capitals 10 font pixels tall, lower case 8,
descenders 2. It is rendered at that size with antialiasing off (`fonts.NATIVE_SIZE`, 1400/75)
and scaled by K, so every text Surface is 15 logical pixels tall with the
capitals' tops 2 rows down (`kit.TEXT_H`, `kit.CAP_TOP`). There is one text
size; hierarchy comes from the stencil, from ink versus ink-soft, and from
part numbers.

### Hierarchy
- **Display** (stencil, 24 px, track 3): the be-fast clock, the menu's title, the story card's title and ending seals.
- **Headline** (stencil, 16 px, track 2): strip readouts (altitude, speed), the world's name on the world tag, the workshop's stats and name label, LAUNCH, the flight card's title.
- **Title** (stencil, 10 px, track 1): percentages beside bars, starter box names, a card's tier tag, the lid's scale ("1:72").
- **Body** (Jersey 10, cap 10, line box 15): sentences on cards, toasts, notes, dialogue. Wrapped line pitch 12 (workshop, toasts) or 13 (cards).
- **Label** (Jersey 10, cap 10, capitals): readout labels after their part number ("14 FUEL"), keycap names, card headings ("PROBABLE CAUSE").

### Named Rules
**The Stencil-For-Numbers Rule.** A number the player reads at a glance (a readout, a clock, a percentage) is stencil with tabular digits. Numbers inside sentences stay in the body face.

**The One-Size Rule.** Jersey 10 is used at one size only, 1 x K. Never scale it by a fraction or a second whole number to make a heading; reach for the stencil instead.

## Layout

The flight screen keeps its centre for the world. Pieces sit on the edges,
`HUD_EDGE` (4) from the window and `HUD_GAP` (3) apart: the world tag top
left, the clock and the time-warp tag top right, toasts on the top edge
between them, the lantern's sprue frame and the readout strip along the
bottom, the key strip riding on top of the readout strip in the first
flights, the landing ruler on the right edge, and the title card pressed
onto an edge. The strip is 48 tall and carries five readouts (numbered 12
to 16) spaced at least 10 apart; on canvases under 600 logical pixels wide
the part numbers drop from its labels. When the flight card comes up every
piece slides off its own edge in whole pixels over 0.2 s; nothing fades.

The workshop has the parts sprues on the left, the cutting mat and the
rocket in the middle, the decal sheet of stats (190 wide) on the right, the
name's box-art label on top and a 32-tall strip along the bottom for
starters, mirror, clear and LAUNCH. Margins 6, gaps 4.

The menu is a kit-box lid: an ink band round the edge, a paper side panel
(30% of the width, hazard tape top and bottom) holding the menu, and a
window onto the world as the box art. Cards are centred pages of instruction
sheet (560 wide for the flight card, 440 for the story card, cut to the
canvas less 8 a side), inset 18, two columns split 48/52 with a 16 gutter.

Responsive behaviour is the grid itself: K grows by whole steps and the
logical canvas changes shape (800 x 450 at 1600x900, 640 x 360 at 720p and
1080p, 512 x 288 at 576p). Layouts read the logical size and drop optional pieces rather than
shrink them.

**The Centre-Belongs-To-The-World Rule.** No interface box floats in the middle of the flight screen. The opening call-out points at the rocket from beside it; cards are the one full-page exception, shown when flight has stopped.

## Elevation & Depth

The interface is flat. It has no shadows, no blur and no gradients; depth is
material, not light. Plastic is bevelled with one lit row and one shaded row
(sprue-light top and left, sprue-dark bottom and right; an opening is shaded
on the inside). Paper and decals are flat fills with a 1 px edge. Pieces
overlap the world as printed things laid on it.

Soft light does exist, but it belongs to the world layer: the candle flame
is GPU particles drawn through the bloom pass behind the jar's glass
(`game/ui/lantern.py`), and the sky, atmospheres and body halos are shaders.
The interface is composited on top of all of it.

**The Flat Plastic Rule.** Interface pieces draw no gradient, blur, glass or soft shadow. A raised piece is sprue plastic with a 1 px bevel; anything that glows is the world's, drawn by the renderer.

## Shapes

Rectangles with square corners and a 1 px notch: the four corner pixels of a
decal, keycap, sheet or lid are cut out (`kit._notch`). Edges are 1 px. Round
forms are reserved for marks: the circled step number (15 across), the
roundel decal (17 across: ink-deep rim, cobalt ring, paper ring, centre in
the situation's role), the attitude dial (37 across), and registration marks
on a sheet's corners. Arrowheads are filled triangles 5 long, baked in 32
directions. A notch mark (a 5 x 3 wedge) points where two things meet.

**The Line Grammar Rule.** Solid is what exists now; dashed (3 on, 2 off) is predicted; a notch marks where two things must meet. Leaders and edges are solid; the workshop's guide line up the mat is dashed (`kit.DASH`).

## Components

### Buttons
- **Shape:** square, 1 px edge, notched corners.
- **LAUNCH:** hot red with paper stencil (16) and an ENTER keycap inside, 24 tall, on the workshop strip. Hover or press: hot-dark. Refused: decal fill with ink-soft text, and the reason shakes 3 px sideways.
- **Starters:** little kit boxes: an ink decal with a paper inner rule and the name in paper stencil (10). Hover turns the inner rule hazard yellow and lifts the box 1 px; never hot red.
- **Secondary (Mirror, Clear, Menu):** 16 tall, paper with an ink-soft edge (ink on hover), ink text, a tick box or keycap beside the word. Pressed pieces drop 1 px.

### Keycap (signature)
A key in a box: 1 px ink outline, notched corners, the key's name in
capitals, 16 tall (`kit.KEY_H`), at least as wide as it is tall. On the
flight's key strip a smaller 14-tall cap is used, so the ten flight keys fit
in two rows at 576p. A
keycap filled with ink and lettered in paper marks the chosen or primary key
(the menu, the Shift tab on the workshop sprue).

### Call-out (signature)
The instruction sheet's mark: a circled step number, a keycap beside it, the
label under the keycap (or beside the circle with no key), and a 1 px leader
with a filled arrowhead to its target. On the menu's box art, whose sky is
known, it is printed straight on in one ink (sky ink over a dark sky, ink
over a pale one). Over the flight's world and the workshop mat it sits on a
small paper plate instead (`game/ui/callouts.py`): one row of circled
number, the key in a single-ruled box and the label, in navy ink, with a
leader in ink cased in paper so it reads on a pale sky, the night or Mars
sand alike. The first boot's first instruction is one call-out: ① SPACE
"Light the engine", pointing at the rocket. After liftoff the same plate
carries on through the climb, one numbered step at a time, ② to ⑤
(`game/scenes/flight_callouts.py`, `strings.FLIGHT_STEPS`).

### Readout and strip (signature)
The strip is a decal along the bottom edge with a 1 px top edge and
registration crosses on it. Each readout is a label line (part number in
decal-mark, label in ink) over a stencil value (16) with its unit in the body
face, and a small line beneath. Fuel and throttle are hazard bars: an ink
frame, paper inside, filled in hazard yellow striped every 4 px, 40 to 64
wide and 9 tall; the throttle fills hot red while the engine burns. Values
ease toward the truth at 12/s.

### Clock decal
A decal with a label (and an optional right-aligned note such as the par
time) over a 24 stencil value, sized from a template so it never changes
width. Three states: normal (decal, ink), warning (hazard, ink, ink edge),
danger (hot, paper, hot-dark edge). The free-flight clock turns warning at
80% of par and danger past it. A story's clock belongs to the race: it is
put away once an ending plays and stays away through the credits.

### Cards / Containers
- **Sheet (flight card, story card):** paper, a faint paper-rule inside its edge, registration marks in the four corners, inset 18. Headings are circled steps ("① PROBABLE CAUSE"); stats are a numbered parts list with dotted leaders; a box-art label in ink with paper stencil carries the rocket's name.
- **Story card:** a page as tall as its content whose heading is the ending in stencil, with no label above it; the story's name and its roundel sit on the number line to the right, as the flight card names its world. Under a rule: the ending's line, TIME and BEST readouts (a hazard NEW BEST decal beside them, only for the story's best ending), then the keys directly under them.
- **Seal:** a decal pressed on after the page rises (0.30 s), sliding in from 18, -6 over 0.26 s. TEXTBOOK is a cobalt medal, CLOSE ENOUGH decal, GOOD TRY ink on paper, PROGRESS sprue.
- **Sprue frame:** 4 px plastic bars round an empty middle, a 13 px number tab in the top-right inside corner, gate stubs on the sides. The lantern hangs in one as part No. 1.
- **Menu card:** paper with a paper-rule edge; chosen, it turns decal with an ink edge and a notch mark at its left. A keycap number, the kit's name in stencil, a note in decal-mark, small print in ink-soft.

### Toasts and dialogue
- **Toast:** a decal on the top edge, up to 280 wide and 4 lines; toasts arriving within 0.25 s join one decal, and one is up at a time. It takes the clear stretch of the top lane nearest the middle, keeping off the rocket, its markers and their labels, and wraps narrower (down to 120) rather than cover them; with no room up there it rests just above the bottom strip. Once placed it moves only if the rocket or a marker runs into it. It is pressed on (drops 2 px over 0.28 s) and peels off from the bottom up over 0.35 s.
- **Dialogue caption (story mode):** an ink decal on the world with sky-ink text; the speaker's name sits above it on a small ink tab in decal blue capitals.
- **Key strip:** a strip of instruction-sheet paper riding on top of the readout strip, from right of the lantern jar to the window's right edge: an ink-soft rule on its top and left edges, a notched corner, and the keys in 14-tall boxes with what they do, in the fewest rows that fit (at most 3; the ten flight keys take 2 at every size). It folds by sinking down behind the readout strip (9/s).
- **Title card:** a decal with the title in stencil, an optional sub line in ink-soft, and registration crosses just off its corners. It is pressed onto an edge, chosen when it starts: the left edge under the world tag, else the right edge under the clock, else the left edge above the strip, whichever is clear of the rocket, the HUD, a story's panels (the objectives and the radio strip) and the toasts. With none clear, it takes the first clear of the HUD and the panels (a marker may pass under it, and the toasts step round it), then a spot slid along its edge past them, then the spot the panels cover least. If a panel grows into it (a longer radio line), it is placed again, along its own edge first. Never over the centre. Its letters are pressed on one by one.

### Navigation
The menu's kit cards are chosen with the arrow keys (or W/S, Tab) and
confirmed with Enter or Space; a card's number key chooses and opens it at
once. Esc is a plain keycap row. Scene changes slide pieces
in from their edges (64 px on arriving from the workshop); the lid slides off
to the left to reveal the world.

## Do's and Don'ts

### Do:
- **Do** ask `game/theme.py` for a role (`kit.role("ink")`) and add the pair to `theme.CONTRAST_PAIRS` when text meets a new fill.
- **Do** draw at logical size with every pixel on or off, and scale by the whole K with `kit.place` or a `kit.Pen`.
- **Do** put a part number before a readout's label and keep part numbers unique on a screen (the HUD uses 1 and 12 to 16; the workshop's sheet 21 to 27).
- **Do** use the stencil (10, 16, 24) for glanceable numbers, with a template so the decal keeps its width.
- **Do** keep hot red for what burns or acts now, and hazard yellow for fuel, warnings and hurry.
- **Do** put new interface on the edges of the flight screen and leave the centre to the world.

### Don't:
- **Don't** draw gradients, blur, glass or soft shadows on the interface, or round its corners; the legacy radius and shadow numbers in `game/ui/style.py` (`RADIUS`, `SHADOW_PAD`) and `draw.Canvas.glass` belong to the replaced first mockup.
- **Don't** use hot red to decorate, to mark a failure or for low fuel.
- **Don't** scale Jersey 10 by anything but K, or antialias it.
- **Don't** add a second font file or use a system display face where the stencil fits.
- **Don't** float a panel in the centre of the flight screen.
- **Don't** use pure black; space is deep indigo.
