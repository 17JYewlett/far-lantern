# game/ui

The user interface: the flight HUD, the workshop, the flight card, the menu
lid and the story picker, story dialogue, portraits, the evidence board, the
story card, the Controls page and the controller button pictures. Pure pygame Surfaces, drawn entirely by code, in one visual
world, **Sprue and Decals** (plastic model kits), on **one integer pixel
grid**. The one bundled file it uses is the pixel font Jersey 10
(`assets/fonts/Jersey10-Regular.ttf`).

It never imports `game.sim`, `game.render` or `game.input` (keys and button
pictures arrive as data). A scene reads the simulation,
fills a plain dataclass, and hands it over; words arrive through `labels`
dicts and the state objects. Two files are the exception to "no content":
`dialogue.py` and `evidence.py` read story words and the chart's data from
`game.content.story` (pure, no pygame). Keep new UI code from importing
content.

Related: the grid and the kit in [docs/GRAPHICS.md](../../docs/GRAPHICS.md)
section 14; the visual system's tokens and components in
[DESIGN.md](../../DESIGN.md) at the project root;
the direction contract in
[.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md);
why it looks this way in
[docs/handbook/design.md](../../docs/handbook/design.md) section 14; the
whole system, piece by piece, in
[docs/handbook/architecture_advanced.md](../../docs/handbook/architecture_advanced.md)
section 11.

```python
from game.ui import Hud, HudState, BuilderUI, BuilderState, BuilderAction, PartInfo, ReportCard
from game.ui import kit, fonts, stencil, callouts
```

See it without running the game:

```bash
.venv/bin/python tools/ui_sheet.py --out /tmp/ui              # kit pages, HUD, workshop and card sheets at 1600x900, 1280x720, 1024x576, 1920x1080
.venv/bin/python tools/ui_sheet.py --out /tmp/ui --bench      # also prints the HUD cost per frame
.venv/bin/python tools/ui_sheet.py --out /tmp/ui --only kit   # kit | hud | builder | report
.venv/bin/python tools/shots.py --out /tmp/shots --size 1024x576   # the real screens, through main.py
```

## Contents

- [Files](#files)
- [Ground rules](#ground-rules)
- [The kit](#the-kit)
- [Flight HUD](#flight-hud)
- [Workshop](#workshop)
- [Flight card](#flight-card)
- [Menu and story screens](#menu-and-story-screens)
- [Performance](#performance)
- [Changing direction](#changing-direction)
- [Things to know](#things-to-know)

## Files

| File | What it is |
|---|---|
| `kit.py` | The kit: K and the logical grid (`k_for`, `set_window`, `Pen`, `place`), and every piece: decal, strip, readout, hazard bar and tape, keycap, circled number, call-out, sprue frame, roundel, tick box, lines, the clock decal, the paper sheet, the kit-box lid |
| `stencil.py` | Stencil glyphs drawn in code: the face of big numbers and titles (heights 10, 16, 24) |
| `glyphs.py` | Controller button pictures drawn in code (Stage 7.5b): `glyph("pad:<style>:<input>", k, height, color, fill)` in the PlayStation and Xbox styles, at both cap heights, plain and filled. `kit.keycap` and `hud_parts.small_key` draw one when their label starts with `pad:` |
| `fonts.py` | The bundled pixel face (`pixel_face(k)`), font fallback chains, the text cache, the digit atlas |
| `draw.py` | Bake-time pixel rasterisers for the kit, and the older distance-field `Canvas` |
| `callouts.py` | Call-outs over the world and the workshop mat, printed on small paper plates |
| `style.py` | The UI's measures in logical pixels (`HUD_*`, `WS_*`, `CARD_*`), `LABELS`, `CATEGORIES`, `SITUATIONS`, `TOAST_KINDS`, motion and thresholds |
| `state.py` | The dataclasses scenes fill: `HudState`, `BuilderState`, `PartInfo`, and `BuilderAction` coming back |
| `hud.py` | `Hud`: layout, baking, easing, toasts, `keep_clear`, `reserve`, sliding in (`reveal`) and aside (`aside`) |
| `hud_parts.py` | The HUD's baked pieces: the strip, the world tag, the clock decal, the key strip (`key_strip`, `key_rows`), toasts, the title card |
| `hud_toasts.py` | The toast queue (`HudToastsMixin`, which `Hud` inherits): `toast(text, kind, seconds, now=False, urgent=False)`, `urge(...)`, `answering()`, `settle(dt)`, `clear_toasts()`, `read_s`; who is up, who waits, and for how long |
| `hud_draw.py` | The HUD's per-frame drawing (`HudDrawMixin`): the strip, the tag, the clock column, the key strip, the ruler; and `brake_height` |
| `hud_place.py` | Where the toasts and the title card go, and drawing them (`HudPlaceMixin`, which `HudDrawMixin` inherits) |
| `attitude.py` | `AttitudeRing`: the attitude roundel in the bottom strip |
| `lantern.py` | The lantern: a jar in a sprue frame as part No. 1, with the Be Fast candle in it (the only hook-specific drawing) |
| `builder.py` | `BuilderUI`: layout, events to actions, click targets; for a pad, `pointer`, `act(action)` and `set_labels(labels)` (the scene's caps; lays the panels out again). Keys arrive as data with `set_keys` (`DEFAULT_KEYS` until then) |
| `builder_draw.py` | The workshop's drawing (`Faces`), and a pad's pointer on top |
| `builder_sprue.py` | The parts palette: numbered parts on two plastic sprues |
| `builder_sheet.py` | The decal sheet: the rocket's numbers, the next goal (`GoalRow`), the notes |
| `builder_overlay.py` | The cutting mat and what is drawn on the build grid: footprint, markers, note numbers, plate text |
| `report.py` | `ReportCard`: the flight card, a page of the kit's instruction sheet |
| `card_parts.py` | Pieces both cards draw with (label, seal, keys in boxes, wrap, the bake) |
| `story_card.py` | `StoryCard`: a story card on the same page (tested; the scene draws `dialogue.Card` instead) |
| `menu.py` | `MenuUI`, `MenuView`, `MenuItem`: the title screen and the story picker as a kit-box lid |
| `menu_layout.py` | The lid's side panel, measured (`plan`): where the title, the tagline and each kit go, and the steps (`FITS`) it takes to pack itself tighter when the kits do not fit |
| `controls.py` | `ControlsUI`: the Controls page as a decal sheet (tabs, rows, the side panel, a note, the key strip) from a `ControlsView` the scene fills; `tab_at`, `row_at`, `fit_scroll`, `list_rows`; measures `style.CTL_*` |
| `dialogue.py` | Story dialogue on the bottom strip, choices as call-outs, the chapter and clock decals, `Typewriter`, the story `Card` |
| `portraits.py` | Story portraits in sprue frames: lantern-folk flames in jars, Red Dust's helmets |
| `evidence.py` | The evidence board: the seal, the charts and the memo, as an instruction sheet's parts list |
| `widgets.py` | Shared pieces restyled onto the kit: number formatting, panels, key caps, bars, buttons; `clear_caches` |

## Ground rules

- **One grid.** Everything is drawn at a logical resolution of 800x450 at
  the default 1600x900 window (`config.WINDOW_SIZE`) with every pixel on or
  off, then scaled by a whole number
  `K = max(1, round(window_height / 380))` (`kit.LOGICAL_HEIGHT` = 380) with
  nearest-neighbour: 2 at 1600x900, 1280x720 (640x360 logical) and 1024x576
  (512x288), 3 at 1920x1080 (640x360). Lay out in logical pixels.
  `kit.set_window(size)` is called once by the App; a widget is laid out
  once for the size given to its constructor (there is no live resize).
- **No antialiasing, gradients, blur, glass or soft shadows.** Every K x K
  block is one colour. `tests/test_ui_hud_pixels.py` holds the HUD to that
  at four sizes, and `tests/test_ui_kit.py` holds the kit.
- **One surface, straight alpha.** Everything draws onto an `SRCALPHA`
  Surface the size of the window. The App clears it once per frame before
  `Scene.draw`; a scene must not clear it again (the F3 overlay is already
  on it) and ends its `draw` with `renderer.end_frame(ui)`.
- **Colours and fonts come from `game/theme.py`.** No literal colours here.
  The active theme is `SPRUE_AND_DECALS`: decal blue with navy ink, paper,
  sprue green, hazard yellow, and one hot red rationed to what is burning or
  acting now. Text drawn straight onto the world uses `sky_ink`. The older
  role names (`ui_text`, `ui_accent`, ...) are mapped onto these.
  `theme.CONTRAST_PAIRS` lists the pairs the interface relies on.
- **Type.** Text is the pixel face at K (`fonts.pixel_face(k)`); big numbers
  and titles are stencil glyphs (`stencil.render`). There is no bold: emphasis
  comes from stencil, decals or colour.
- **The centre belongs to the world.** The interface lives on edge strips and
  decals; call-outs and notes over the world or the mat go on paper plates
  (`callouts.py`).
- **Bake once, blit every frame.** Pieces are rasterised when a widget is
  built or when what they show changes; text is cached; changing numbers are
  drawn glyph by glyph from the stencil cache.
- **Strings.** The UI cannot import `game/content/strings.py`, so its own
  default labels live in `style.LABELS` and every widget takes an optional
  `labels={...}` dict to override them (`strings.HUD_LABELS`,
  `strings.BUILDER_LABELS`). Everything else on screen arrives through the
  state objects.

## The kit

```python
k = kit.set_window(app.size)                  # once, when the window is known
surf = kit.decal(120, 40, k)                  # logical w, h -> Surface of (120k, 40k)
kit.place(ui, surf, 8, 300, k)                # blit at logical (8, 300)

pen = kit.Pen(ui)                             # K from the Surface's size; draws in logical coordinates
pen.strip(300, 60, crosses=(150, 300, 450))
pen.readout(40, 308, "12", "ALTITUDE", "0084", "m")
pen.clock(pen.w - 8, 8, "DAWN IN", "03:18", state="warning", align="right")
pen.callout(400, 140, 1, "Space", "Light the engine", target=(330, 190))
```

The clock decal has three states, `normal`, `warning` and `danger`
(`kit.CLOCK_STATES`: decal, hazard, hot). The measures of every piece are the
table at the top of `kit.py`.

**Button pictures** (`glyphs.py`, Stage 7.5b). A key cap whose label starts
with `pad:` is a controller button drawn in code instead of a key name:
`pad:<style>:<input>`, style `playstation` or `xbox`, input SDL's position
name (`south`, `east`, `r2`, `dpad_up`, `lstick`), and two inputs side by
side joined by two spaces (`"pad:xbox:r2  pad:xbox:l2"`). `kit.keycap`,
`pen.keycap`, `pen.callout` and `hud_parts.small_key` take one wherever they
take a key cap; `glyphs.glyph(cap, k, height, color, fill)` bakes one picture
(cached) at `kit.KEY_H` or the HUD's `HUD_KEY_H`, plain or `fill`ed (the
pressed call-out plate, the chosen menu card), in one ink on the cap colour,
on the K grid. A PlayStation picture is a round cap with a cross, circle,
square or triangle; an Xbox one a round cap with a hand-drawn A, B, X or Y;
shoulders, triggers, stick clicks and the small middle buttons are pills with
their names; the D-pad is a cross with the pressed arm filled. The UI never
picks a cap: the scenes pass the cap of the device in use
(`game/input/device.py`), and a sentence that names a key reaches the UI
already worded for it ("Cross lights the engine": `game/scenes/key_text.py`). `tools/ui_sheet.py --only kit` draws every
piece on one sheet with the palette's contrast ratios.

## Flight HUD

```python
hud = Hud(size)                        # once per window size
# Scene.update
hud.update(dt)                         # eases numbers, moves toasts, runs slides
# Scene.draw (the App has already cleared ui)
hud.draw(ui, state)                    # a HudState the scene filled (game/scenes/hud_feed.py fill_hud, fill_clock)
# events
hud.toast("In orbit around Earth.", kind="good", seconds=4.0)
```

Layout (everything hugs an edge):

| Place | Element |
|---|---|
| top left | the world tag (roundel, world name, situation, and an IN AIR chip only while flying through air) |
| top edge | toasts, one decal at a time, in the clear stretch of the lane nearest the middle |
| top right | the stencil clock decal (T+ and the par, the goal's name; or a story's countdown), the warp chip, the HIGH / LOW decal |
| right edge | the landing ruler, while descending low (it ends above the key strip) |
| bottom strip | part No. 1 the lantern jar, then numbered readouts: 12 ALTITUDE, 13 SPEED, 14 FUEL, 15 THROTTLE, 16 STEER (the attitude roundel and the steering help) |
| on the bottom strip | the key strip in the first flights: instruction-sheet paper from right of the jar to the window's right edge, one to three rows |
| an edge | the title card (the game's title at the edge of the air, "THE MOON is awake"): left under the world tag, else right under the clock column, else left above the bottom strip |

Every number in `HudState` may be `None`; the readout shows `--`.
`apoapsis_alt = math.inf` shows "away". `heading` and `prograde` are radians
from local up, counter-clockwise positive: exactly
`vessel.angle - vessel.up_angle()`.

- **The lantern.** The jar glass sits in front of the GPU flame. The scene
  draws the flame with `space="screen"` particles inside `hud.lantern_rect`
  (screen pixels); this module draws the frame, the glass and the candle's
  wax (`HudState` carries the candle). `HudState.show_lantern` defaults to
  `config.HOOK_LANTERN`.
- **The landing ruler.** The short bar is the height at which braking has to
  begin, `(v^2 - safe^2) / (2 * brake_decel) + v * style.LANDING_AID_REACTION`
  when positive (the pure function `brake_height`). Sideways speed is not
  counted.
- **Toasts.** `kind` is `"info"`, `"good"`, `"warn"`, `"danger"` or
  `"discovery"` (`style.TOAST_KINDS`). One decal shows at a time
  (`style.TOAST_MAX` = 1): a newer toast waits for the one up to peel off,
  once it has been read (`Hud.read_s`, `style.TOAST_MIN_READ_S`, 2.5 s).
  A toast that answers the player's own press (`now=True`, or said while
  `hud.answering()` holds, until the next `update`) comes up at once: the
  one up peels off now. A call to act (`hud.urge`, or `urgent=True`: free
  flight's lines that name a key, "High enough! X now") is up on the frame
  it is said, the toast up giving way with no peel. News
  (`style.TOAST_KEEP`), answers and calls to act keep their turn while they
  wait; a plain note waiting gives way to a newer toast. While the game is
  held, `settle(dt)` stands in for `update`: toasts finish moving but spend
  no reading time.
  Toasts that arrive within `TOAST_JOIN_S` (0.25 s) join one decal of up to
  `HUD_TOAST_MAX_LINES` (4) lines; a repeat of a live toast refreshes it
  instead of stacking. The rules in full are in `hud_toasts.py`. A toast is pressed on (it drops `HUD_TOAST_DROP`
  pixels) and peels off from the bottom up over `TOAST_OUT` (0.35 s); there
  is no alpha fade.
- **Where a toast goes** (`hud_place.py`). It is placed once, when it comes
  up, on the top edge between the world tag and the clock column: in the
  stretch of that lane nearest the middle that is clear of what
  `keep_clear` named (the vessel, the marker rings and the labels' preferred
  spots), wrapping its words narrower if it must (down to `HUD_TOAST_MIN_W`).
  With no stretch wide enough it rests just above the bottom strip (or the
  key strip). After that it moves only if the vessel or a ring runs into it.
- **The title card** is pressed onto an edge, chosen when it starts
  (`_title_spot`): the left edge under the world tag, else the right edge
  under the clock column, else the left edge above the bottom strip, the
  first that is clear of the vessel and its rings, the HUD's pieces,
  reserved rects (`hud.reserve`: a story's objectives and radio strip) and
  the toasts. With none clear, it takes the first of those spots clear of
  the HUD's pieces and the reserved rects only (a ring may pass under it,
  and the toasts step round it); then a spot slid along its edge past them;
  last, the spot the reserved rects cover least, then the HUD's pieces (it
  may sit over the landing ruler, which leaves once the fall stops). It
  stays put unless a reserved rect runs into it (a longer radio line): then
  it is placed again, slid along its own edge first. It never covers the
  frame's centre. Its letters arrive one by one; `occupied()` includes it.
- **The key strip** (`hud_parts.key_strip`) rides on top of the bottom strip,
  from right of the jar to the window's right edge: paper with an ink-soft
  rule on its top and left edges and a notched corner, the keys in boxes
  (`HUD_KEY_H` = 14 tall) with what they do. It uses the fewest rows that
  fit, at most `HUD_KEYS_MAX_ROWS` (3): the pad and crash keys take one row
  at 1280x720, the ten flight keys two at every size. It shows while
  `HudState.show_hints` is true and folds by sinking down behind the strip
  (`HUD_SLIDE_RATE`); the scene decides when (`FlightScene._hints_showing`).
- **HIGH and LOW are not eased** (`hud._EASED` leaves them out), so the
  decal always agrees with the numbers on the trajectory's markers. The
  other numbers ease at `NUMBER_EASE_RATE`.
- **The world tag** reads "In flight" while the engine burns on a
  suborbital path (`hud_feed.fill_hud`), and "Coasting" once it stops. The
  IN AIR chip (`style.LABELS["atmosphere"]`) shows only while flying
  through air, never standing or resting on a world. Empty fuel is
  hazard-taped, never hot red.
- **Other calls:** `hud.snap()` (jump the eased numbers after a teleport),
  `hud.clear_toasts()`, `hud.prime_title(text, sub)` (bake a title ahead so
  showing it later does not hitch), `hud.reserve(rects)` (logical rects
  another layer draws over, such as a story's objectives and radio strip;
  toasts keep clear of them and `occupied()` includes them; the story
  overlay calls it every frame), `hud.keep_title_off(rects)` (logical rects
  the title card must never cover, such as Marmalade erupting; for the
  title card only they count as reserved rects; called every frame by
  `game/scenes/eruption_flight.py`), `hud.keep_clear(rects, labels=())` (SCREEN
  rects of the vessel and its marker rings, and the marker labels, every
  frame before `draw`), `hud.occupied()` (screen rects the HUD covered last
  frame, the title card included), `hud.reveal` (0 to 1: the pieces sliding
  in after LAUNCH) and `hud.aside` (0 to 1: every piece slides off its own
  edge, in whole pixels, as far as it needs to leave; at 1 nothing is
  drawn. The flight scene raises it over `HUD_CARD_SLIDE` while the flight
  card comes up).

## Workshop

```python
builder = BuilderUI(size, icon_provider=game.art.part_icon)
builder.set_parts([PartInfo(...) for p in ordered_parts])    # game/scenes/build_info.part_infos()
builder.set_goals(rows, chosen)                              # the goal picker (build_info.goal_rows)
builder.menu_enabled = True                                  # show the MENU button

action = builder.handle_event(event)      # -> BuilderAction or None
builder.draw(ui, BuilderState(...))       # the GPU rocket is drawn first, under the cutting mat
```

Layout: the MENU button and two numbered sprues on the left, the rocket's
name as a box-art label at the top (with the die / Tab), the cutting mat over
the pad in the middle, the decal sheet on the right (21 to 25 the numbers,
26 NEXT GOAL, 27 NOTES, the marker key), and the bottom strip (STARTER,
EXPLORER, HOPPER, MIRROR M, CLEAR, LAUNCH Enter).

- `grid_rect` and `cell_px` are fixed by the layout (`config.GRID_W` x
  `config.GRID_H` whole cells). `grid_to_screen(gx, gy)` is the screen
  position of the grid POINT `(gx, gy)`, `(0, 0)` the bottom-left corner,
  +gy up. `screen_to_grid(sx, sy)` gives the cell under a pixel (not
  clamped; test with `in_grid`).
- **`place` and `hover` carry the footprint origin**, the bottom-left cell
  of the held part's footprint centred under the cursor (`footprint_origin`).
  `remove` carries the cell under the cursor. A `hover` with `gx is None`
  means the cursor left the grid.
- **Actions:** `hover`, `select_part` (`part_id` None puts it away),
  `place`, `remove`, `toggle_symmetry`, `reroll_name`, `clear`,
  `load_design` (`name`), `launch`, `menu`, `pick_goal` (`name` = a goal
  id).
- **Keys** (`BuilderUI._key`): `1`-`9`, `0` and the keypad digits pick the
  first sprue's parts, `Shift` with `1`-`9` the second's
  (`style.WS_SPRUE_MAIN` = 10 on the first); Enter or keypad Enter
  launches; Esc puts the held part away; `M` toggles mirroring; `G` steps
  to the next goal. Tab belongs to the scene.
- **Keys as data** (`set_keys(keys)`): the scene passes its bindings for
  the "workshop" actions, `{action id: key codes}` (`part_1` .. `part_10`,
  `launch`, `mirror`, `next_goal`), so a key changed on the Controls page
  works here at once; until then `builder.DEFAULT_KEYS` (the keys above).
  The UI never imports `game/input`: keys and labels reach it as data.
- **A pad** (`game/scenes/build_pad.py`): the scene hands `handle_event`
  the mouse events it builds for its pointer (never posted), sets
  `pointer` (screen pixels, or None) for `builder_draw` to draw on top, and
  calls `act(action)` for what has no mouse event behind it (`launch`,
  `mirror`, `next_goal`, `prev_part`, `next_part`). When the device in use
  changes it calls `set_labels(labels)` with the key caps to draw (a pad's
  `pad:` picture instead of "Enter", "M", "G", "Tab"); `set_labels` keeps
  the built-in labels under the ones given and lays the panels out again,
  because a picture is not as wide as "Enter".
- LAUNCH is refused inside the UI while `state.launch_ok` is false: Enter or
  a click shakes the reason and returns `None`. The scene still validates.
- **Click targets for scripts:** `part_rect(part_id)` and
  `button_rect(button_id, name=None)` (ids: `launch`, `clear`,
  `toggle_symmetry`, `reroll_name`, `menu`, `goal_prev`, `goal_next`,
  `load_design` with the starter's name), in screen pixels
  (`tools/smoke.py` clicks them).
- `notify(text, seconds)` shows a message under the name (the scene has
  already said its key words: the UI draws text as given);
  `set_note_targets(targets)` gives each note's leader its part;
  `reveal` slides the pieces off and on around LAUNCH.

## Flight card

```python
card = ReportCard(size)
card.prepare(report, size)          # optional: bake early to avoid a hitch
card.draw(ui, report, t)            # t = seconds since the card appeared
card.duration(report, size)         # when everything has landed
```

`report` is a plain dict made by `game.content.report.build_report`; only
`name` is required. Its keys (the rocket's label and epithet, the flight
number and world, the instructions `cause` and `recommendation`, the
`stats` parts list, `firsts`, the `stamp`, the key `hints`, and the Be Fast
`goal` block with time, par, best, tier and splits) are listed in the
docstring at the top of `report.py`. The card is a page of the kit's
instruction sheet that rises into place, then one decal slides on: NEW BEST
when the goal set one, else the stamp. The checklist and the stamp go to
whichever column leaves the shorter page (the left one on a tie); the
epithet sits beside the label when it fits; anything cut goes in this
order: long instructions, then the firsts and splits, then the parts list
past three rows. The card does not read keys: the scene handles `R`, `B`
and the dismiss keys. While the card is up the scene slides the HUD off its
edges (`Hud.aside`), so the page has the whole window.

## Menu and story screens

- **The lid** (`menu.py`): `MenuUI(size).draw(surface, view)` with a
  `MenuView` the menu scene fills (title, items, the selection, the scale,
  contents, sticker, clock, caption, call-out, slide). The lid covers the screen except its window, where the renderer
  shows the box art. `item_at(pos)` and `window_screen` serve the scene.
  The scale ("1:72") is printed in navy stencil on the lid's side panel,
  level with the title (`kit.LID_SCALE_TOP`); `kit.lid_layout(...)["badge"]`
  is that spot, not a chip in the window. The box-art call-out carries one
  circled number, the chosen kit's (`MenuUI._kit_number`: a row under a kit
  card, such as Start over, belongs to that kit), and no key box.
- **Dialogue** (`dialogue.py`): the strip, the speaker's portrait and name
  decal, the typing line, choices as numbered call-outs, the chapter decal,
  the `@title` stamp, the clock decal and the story `Card`. `Typewriter` is
  the typing, with no drawing. `Layout.for_canvas(w, h)` lays it out on the
  logical canvas.
- **Portraits** (`portraits.py`): flames in jars (no faces, no hands) whose
  mood leans, sinks or gutters the flame; helmets with tinted visors whose
  mood tilts and bobs the helmet. Colours are the theme role names in the
  story's cast rows.
- **The evidence board** (`evidence.py`): the stiff seal, the two charts
  (`chart_damaged`, `chart_all`, drawn from `game.content.story.evidence`:
  `EVIDENCE`, `chart_points`) and Tallow's memo (`memo`, `draw_memo`: a
  clipped, dog-eared slip in `text.MEMO_*` words with the director's initials).
  `CHARTS` is every item shown full height under the parts list.
- **Story picker room** (`menu_layout.py`): when the kits do not fit, the
  last packings show names only; the chosen kit's small print then goes on a
  sticker under the window's clock (`MenuUI.sticker`).

## Performance

Measured on the jam machine (Apple M3 Pro) with `tools/ui_sheet.py --bench`
on 2026-11-28, every HUD element live, numbers changing every frame:

| What | Cost |
|---|---|
| `Hud.update` + `Hud.draw`, 1280x720 | about 0.7 ms per frame (budget 1.5 ms) |
| same, 1024x576 / 1920x1080 | about 0.6 ms / 1.0 ms |

The workshop scene draws in about 2 to 3.4 ms in all (the GPU world included;
`tools/shots.py`, `tools/smoke.py`). A card bakes two pages when it appears.

## Changing direction

| If we decide to... | Do this |
|---|---|
| Re-skin | Add a `Theme` in `game/theme.py`, point `ACTIVE` at it, call `game.ui.clear_caches()`, rebuild the widgets. Keep `CONTRAST_PAIRS` passing |
| Reword a label | Pass `labels={"apoapsis": "APOAPSIS"}` to the widget, or edit `style.LABELS`; game wording goes in `strings.HUD_LABELS` / `BUILDER_LABELS` |
| Drop or swap the lantern | `config.HOOK_LANTERN = False`, or replace the jar in `lantern.py` and keep `Hud.lantern_rect` |
| Retune sizes, motion, thresholds | `style.py` (`HUD_*`, `WS_*`, `CARD_*`), the table at the top of `kit.py`, `menu.py` or `dialogue.py` |
| Add a HUD readout | a field in `HudState` with a default that hides it, filled in `game/scenes/hud_feed.py`; draw it in `hud_draw.py` with kit pieces (room in `hud.py`'s layout); a label in `style.LABELS`; check the three sizes |
| Add a workshop button | a `Button` in `BuilderUI._layout`, drawn in `builder_draw.py`, a `kind` handled in `BuildScene._apply` |
| Turn the card into something else (a postcard) | new keys in the dict and rows in `report.py`; the page, seal and keys stay |
| Drop the GPU renderer | nothing: the UI only needs a Surface |

## Things to know

- **Check four sizes.** 1600x900 (the default), 1280x720, 1024x576 and
  1920x1080 (K = 2, 2, 2, 3). 1024x576 is the tightest canvas (512x288
  logical); layouts run out of room there first.
- **The font.** `fonts.py` finds the face from the theme's chains
  (`PIXEL_FONT` first). If the bundled file is missing it falls back to the
  system chains (antialiased, not pixel) with one warning.
- **`style.py` still holds the first mockup's 720p measures** (`BASE_SIZE`,
  `MARGIN`, `scale_for`, `Style`) at its top. The rebuilt surfaces lay out
  in logical pixels with the `HUD_*`, `WS_*` and `CARD_*` measures instead.
- **`Surface.set_alpha(None)` turns per-pixel blending off for good.** A
  partial-alpha blit goes through `draw.blit_alpha`, which restores 255, not
  `None`. Only the workshop's ghost part uses it (`game/scenes/build.py`);
  the flight HUD never fades: it slides in and out in whole pixels.
- **Never draw on a cached Surface.** The kit, `widgets.panel`, `Face.text`
  and friends return shared objects; copy one before drawing on it.
- **The workshop backdrop is always the daytime pad**, so the workshop puts
  its words on paper plates, never straight on the sky.
- **Key caps are strings, separate from the bindings.** The hint lists keep
  their keyboard caps; the scene swaps in the cap to draw (a rebound key, or
  a `pad:` picture) as it draws (`game/input/device.py`). A new default key
  means its row in `game/input/defaults.py` and the cap the player reads.
- The HUD redraws everything each frame because the App clears the surface.
  If that ever shows up in a profile, the next step is to keep the UI
  surface between frames and clear only the rectangles that changed.
