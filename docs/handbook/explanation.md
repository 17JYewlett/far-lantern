# Far Lantern, explained

The whole game, its structure and its four stories, written for an engineer or
a coding agent who has never played it and must work on it unsupervised. It
says what the player sees and does, which rule decides each outcome, and
where that rule lives in the code.

- **What this is not.** How the modules work inside (the render pipeline, the
  integrator, the script runner) is in
  [architecture_advanced.md](architecture_advanced.md). Why things are the way
  they are is in [design.md](design.md). What is planned next is in
  [tocome.md](tocome.md). The index of this set is [README.md](README.md).
- **Source of truth.** The code. Every number here was read from the file it
  names or printed by the command it names. Where an older document says
  otherwise, the code wins; section 19 lists the documents that lag.
- **Written 2026-11-28** while a fix workflow was changing interface drawing,
  toasts and the story scripts. Behaviour and rules are described; pixel
  positions are not. Dialogue is quoted sparingly because the scripts are
  being edited: read the `.story` files for the current wording.
- **Fact-checked 2026-11-28** against the code, `tools/sim_report.py`, a
  hidden `tools/story_smoke.py` run (STORY SMOKE OK) and hidden screenshots.
  Section 14.1 (the real events) is the one part the code cannot check; its
  core facts were checked against published sources the same day, and a
  person must still review it before any of it reaches a player.
- **Updated 2026-11-28 for the tutorial**, Round Before Tea (kit 0, sections
  1, 2.3, 3.1, 11 and 11.6), against its code, a hidden story smoke of its
  two runs and hidden menu shots at three window sizes.
- **Updated 2026-11-29 (Stage 9)** for what Stages 1 to 7.5 changed: the
  default window of 1600x900 and its 800 x 450 grid, the worlds' real names
  (the Sun, Mercury, Earth, the Moon, Mars, Jupiter, Io and Europa), the story
  clocks that run only in flight, and controllers with the Controls page.
  Then the story chapters (11.6, 12 and 13, and the game's side of 14.2) were
  brought in line with the scripts of Stages 4, 7 and 8: Frost Morning's cold
  joint test and the meeting Sconce opens, Red Dust's landing coaching and
  Pip's rock in both endings, and the tutorial's lines. Lines are quoted as
  the keyboard reads them.
- **Updated 2026-12-01 for Warm Ground** (sections 2.3, 3.2, 3.4, 3.9, 11.3,
  11.7, 13.6 and 16): its climb, taught one plate at a time with "Let Hale fly it" after
  two misses, and Marmalade, the volcano next door to the camp, who erupts
  on the clock.

## Contents

1. [The game in one page](#1-the-game-in-one-page)
2. [A session, from boot to quit](#2-a-session-from-boot-to-quit)
3. [Every screen and what it shows](#3-every-screen-and-what-it-shows)
4. [Building a rocket](#4-building-a-rocket)
5. [Flying](#5-flying)
6. [The hook: the lantern, the candle and the waking worlds](#6-the-hook-the-lantern-the-candle-and-the-waking-worlds)
7. [Be Fast in free flight: goals, pars, tiers and bests](#7-be-fast-in-free-flight-goals-pars-tiers-and-bests)
8. [The flight report](#8-the-flight-report)
9. [Names and marks](#9-names-and-marks)
10. [The worlds](#10-the-worlds)
11. [Story mode, as the player meets it](#11-story-mode-as-the-player-meets-it)
12. [Frost Morning, beat by beat](#12-frost-morning-beat-by-beat)
13. [Red Dust, beat by beat](#13-red-dust-beat-by-beat)
14. [The real events behind Frost Morning, and the line the game holds](#14-the-real-events-behind-frost-morning-and-the-line-the-game-holds)
15. [Saves: what survives quitting](#15-saves-what-survives-quitting)
16. [Sound](#16-sound)
17. [How the code is organised](#17-how-the-code-is-organised)
18. [Switches, commands and checks](#18-switches-commands-and-checks)
19. [Documents that lag the code](#19-documents-that-lag-the-code)
20. [What the game does not have yet](#20-what-the-game-does-not-have-yet)
21. [Glossary](#21-glossary)

---

## 1. The game in one page

**Far Lantern** (working title, `config.TITLE`) is a cosy 2D rocket-building
and spaceflight game made for a 48 to 72 hour game jam whose theme is **Be
Fast** ([docs/THEME.md](../THEME.md)). Python 3.12, pygame-ce, moderngl,
numpy. It opens on a menu drawn as the lid of a plastic model-kit box, with
three kits:

| Kit | What it is |
|---|---|
| **Learn to fly** (key 0) | The tutorial: **Round Before Tea**, a story of about three minutes that teaches a first flight over the radio, one key a step: lift off, lean over, coast up, steering help on prograde, faster time, full power into orbit; then retrograde, the burn back, the parachute and a soft landing. Highlighted for a first-time player; behind `config.TUTORIAL` (section 11.6). |
| **Free flight** (key 1) | A sandbox. Build a rocket on a grid in a workshop that is the launch pad itself, then fly it with real orbital mechanics around pocket-sized worlds (the home world, Earth, is 1 km in radius). Every flight is timed against a goal with a par time. Landing on a sleeping world wakes it. |
| **Story** (key 2) | Four short stories, each played against a countdown and each meant to take at most 4 to 5 minutes: **Round Before Tea**, the tutorial (key 0 on the picker too); **Frost Morning**, a fictional story that carries the real lessons of the 1986 Challenger loss; **Red Dust**, a rescue on Mars in an invented 2042; and **Warm Ground**, a rescue from a camp on Io beside a waking volcano, in an invented 2071. |

Four ideas carry everything:

- **Real orbits at toy scale.** Gravity, orbits, staging, drag and landing are
  simulated (`game/sim`), but the worlds are tiny: low orbit of Earth is 87 m/s
  and one lap takes 87 s. The whole planet fits on screen.
- **The lantern.** The pilot is a small living flame in a glass jar, drawn in
  the HUD. It is an instrument: it leans with acceleration, rounds into a blue
  sphere in free fall and shrinks when things look bad. Under Be Fast it also
  stands on a **candle that burns down** with the clock.
- **Waking worlds.** The other worlds of the home system start dim and asleep.
  Coming to rest on one wakes it, and it stays awake across flights and boots.
- **Failure is kind.** A crash is "briefly airborne": a puff of smoke, a moment
  of slow motion and a **flight card** with a probable cause, a real hint and a
  title the rocket has earned. The one exception is three story endings that
  lose a crew (section 11.2): never shown, told afterwards, gently.

The look is one visual world, **Sprue and Decals**: pixel art on a single
integer grid, styled as a plastic model kit (sprue frames, numbered parts,
waterslide decals, one-ink instruction sheets, hazard tape). Worlds, rockets
and particles are drawn by shaders and code; every sound effect is synthesised.
The bundled files are one font, Jersey 10 (SIL Open Font License,
`assets/fonts/Jersey10-Regular.ttf` with `Jersey10-OFL.txt`), and six music
tracks with their covers (`assets/music/`).

It plays with the keyboard and mouse, or with a PlayStation or Xbox
controller. The device used last decides which keys or button pictures every
hint shows, and a **Controls** page on the lid lists every control and lets the
player change them (section 5.1).

---

## 2. A session, from boot to quit

### 2.1 The whole flow

```mermaid
flowchart TD
    boot[main.py: parse flags, App starts, session read from saves/] --> which{flags?}
    which -- "--preset NAME" --> flight
    which -- "--scene NAME" --> named[that scene]
    which -- "--story NAME" --> storyrun
    which -- none --> menu

    menu[Menu: the kit-box lid] -- "1 Free flight" --> ff{launched before?}
    menu -- "0 Learn to fly" --> storyrun
    menu -- "2 Story" --> picker[Story picker]
    menu -- "Esc twice, or Quit" --> quit([quit])
    menu -- "C Controls" --> controls[Controls page]
    controls -- "Esc or Backspace" --> menu
    picker -- "0 / 1 / 2 / 3" --> storyrun[Story run: beats in order]
    picker -- "Esc or Backspace" --> menu

    ff -- "no: the cold open" --> flight[Flight on the pad]
    ff -- yes --> workshop[Workshop on the pad]
    workshop -- "Enter / LAUNCH" --> flight
    flight -- "B" --> workshop
    flight -- "R" --> flight
    flight -- "crash, landing, adrift" --> card[Flight card]
    card -- "R" --> flight
    card -- "B, or Esc after a crash" --> workshop
    card -- "Space or Enter after a landing" --> flight

    storyrun --> scenes[Story scenes and story flights]
    scenes --> scard[Story card]
    scard -- "Enter" --> picker
    scard -- "R" --> storyrun

    flight -- "Esc (pause), then Esc" --> menu
    workshop -- "Esc twice, or MENU" --> menu
    scenes -- "Esc (once in a scene; in a flight it pauses, then Esc)" --> picker
```

### 2.2 Boot

`main.py` parses the flags (table in section 18.2) and calls
`game.app.run(AppOptions(...))`. `App.__init__` (in `game/app.py`) opens the
window and OpenGL context, builds the `Renderer`, sets the UI's pixel grid
(`kit.set_window`), starts the `AudioEngine` and reads the saves into a
`Session` (`game/scenes/session.py`). `App.begin` then picks the first scene:

| Asked for | Opens |
|---|---|
| `--story NAME` | that story, through `game.scenes.menu.start_story` (it resumes a run that was put down) |
| `--scene NAME` | that scene: `flight`, `build`, `menu`, `stories` (the picker), `story` (a new run of the first story, Frost Morning), `controls` (the Controls page). `story_flight` is listed, but `main.py` refuses it (it needs a run in progress): use `--story` |
| `--preset NAME` | the flight scene in that situation (section 18.2) |
| nothing | the menu |

`--story` cannot be combined with `--scene` or `--preset`; `--hidden` and
`--screenshot` need `--frames N`. A run with `--frames` or `--hidden` steps a
fixed 1/60 s per frame, is silent, seeds the rocket-name generator and keeps
its saves in memory, so it always behaves like a first-time player and never
writes `saves/` (section 15.3).

### 2.3 The menu and the story picker

The menu scene (`game/scenes/menu.py`, drawn by `game/ui/menu.py`) is the lid
of a model-kit box. Behind it the real renderer draws **box art**: the rocket
free flight will fly, standing on its pad (`MenuScene._make_art`).

| Input on the lid | Does |
|---|---|
| `0` (or keypad 0), or click LEARN TO FLY | start the tutorial story, Round Before Tea, at once (`start_story`; it resumes a run of it that was put down). Only with `config.TUTORIAL` and `config.STORY_MODE` on |
| `1`, or click FREE FLIGHT | open free flight |
| `2`, or click STORY | open the story picker (hidden when `config.STORY_MODE` is off) |
| Up / `W` / Left, Down / `S` / Right / Tab | move the selection |
| Enter, keypad Enter, Space | do the selected item |
| `C`, or click Controls | open the Controls page (a small row above Quit; section 5.1) |
| `M`, or click Music | music on or off (kept in `progress.json`) |
| Esc | "Esc again to quit. Your progress is saved." (`strings.MENU_QUIT_AGAIN`; a `--fresh` or scripted run, whose saves are in memory, shows only "Esc again to quit.", `strings.MENU_QUIT_AGAIN_UNSAVED`); a second Esc within 2.5 s quits. Enter on the Quit row quits at once |

On a controller the D-pad or the left stick moves the selection, Cross (A on
Xbox) does the item, Circle (B) goes back from the picker and Options (Menu)
is Esc. The number keys have no pad buttons: on a pad the player moves to a
kit instead.

Choosing free flight slides the lid off (`SLIDE_S` = 0.45 s) while the camera
eases (`EASE_S` = 0.6 s) onto the exact framing the next scene starts with,
so the switch is not a cut. Which scene that is comes from
`App.free_flight_scene()`: the **pad** for a first-time player (the cold open,
`Session.cold_open`: `config.COLD_OPEN` and no `seen_opening` flag in the
save), the **workshop** for anyone who has launched before. The kit's subtitle
says which ("Straight onto the pad" or "Back to your workshop").

Which kit is highlighted when the lid opens, so that Enter does it
(`MenuScene._default_selection`): LEARN TO FLY for a first-time player, one
who has not played it and has not flown (no `seen_opening` flag, no story
finished, the tutorial or another, and no tutorial run put down:
`menu_kits.first_launch`), FREE FLIGHT for everyone else. Story flights fly
in a sandbox, so finishing a story does not set `seen_opening`; the story
records are what stop it being highlighted. A first-timer who picks FREE
FLIGHT instead still gets the cold open. The STORY
kit's small print reads "Short stories, against the clock"
(`strings.MENU_STORY_LINE`).

The story picker (`--scene stories` opens it directly) lists one kit per story
(`menu_kits.picker_stories()`): the tutorial first as kit `0`, then the
others from `1` in `stories.listing()` order. Kit 1 is highlighted when it
opens.

| Row | Shows |
|---|---|
| `0` Round Before Tea | "Learn to fly", then as below; "About 3 min" (180 s). Only with `config.TUTORIAL` on |
| `1` Frost Morning, `2` Red Dust, `3` Warm Ground | the run time ("About 5 min", "About 4 min", "About 4 min" from `tuning.RUN_TIME_S`: 270 s, 240 s and 240 s, rounded up to whole minutes), the best ending reached (a story lists its endings best first) and the best time to it, or "Not flown yet", and "Paused: DAWN IN 02:10" for a run that was put down |
| `R` Start over | only under a paused run (`strings.PICKER_RESTART`, key `menu.RESTART_KEY`): begin that story again from its first beat, with a full clock (`start_story(app, id, resume=False)`) |
| `Esc` Back | back to the lid (Backspace also works) |

The box art follows the highlighted story: its last flight's rocket at its
time of day, with the story's clock decal and blurb; for a story whose last
flight starts landed on another world (Warm Ground), the rocket stands there
instead of on the home pad (the Tinderbox at Saffron Camp on Io, with the
camp's domes; `_away_site` in `game/scenes/menu.py`). Warm Ground's frame is
wider (`ART_WIDE`) to hold Marmalade, the volcano next door, puffing, with
her MARMALADE plate (section 11.7). With four stories and
full records the picker packs tighter (`game/ui/menu_layout.py` `FITS`); at
1024x576 the last resort shows each card's key, note and name only and puts
the chosen kit's small print on a sticker under the box's clock decal
([DECISIONS.md](../DECISIONS.md) entry 67). Picking a story calls
`start_story(app, id)`: a paused run of that story resumes at the start of the
beat it was on (with the clock as it stood); otherwise a new run starts. Only
one run can be paused at a time: starting a different story replaces it
(`StoryFlow.save` sets `progress.current`).

### 2.4 Free flight, round and round

A first-timer lands on the pad with one call-out pointing at the rocket:
**SPACE, Light the engine**. After liftoff the same plate teaches the climb,
one numbered step at a time (lean over, engine off, the nose flat, the burn
at the top; section 3.4). Everyone else lands in the workshop with their
last rocket. From there the loop is: build, press Enter (LAUNCH), fly, end in
a crash, a landing or drifting away, read the card, then `R` (the same rocket
on the pad again at once) or `B` (back to the workshop). Section 5 has every
flight rule, section 8 the card.

### 2.5 Esc, everywhere

Esc is handled first by the scene's `on_escape()`, then by `App.escape()`:

| Where | First Esc | Second Esc |
|---|---|---|
| Menu lid | the note "Esc again to quit. Your progress is saved." (`strings.MENU_QUIT_AGAIN`; "Esc again to quit." in a `--fresh` or scripted run, `MENU_QUIT_AGAIN_UNSAVED`) | within `ESC_AGAIN_S` (2.5 s): quit |
| Story picker | back to the lid | as for the lid |
| Workshop holding a part | put the part away | as below |
| Workshop | a line under the name: "Esc again for the menu. Your rocket will wait." (`strings.MENU_ESC_AGAIN`) | within `ESC_AGAIN_S` (2.5 s): the menu, session kept |
| Flight | the game pauses (below) | the menu, session kept, however long the pause was |
| Flight with a crash card up | to the workshop | - |
| Flight with a landing or adrift card up | put the card away | as for a flight |
| Story scene (dialogue) | save the run and go to the story picker | - |
| Story flight | the game pauses, the story clock with it | the run is saved (`StoryFlow.to_menu`) and the picker opens |
| Story card | to the story picker | - |
| Controls page | cancel a row that waits for a key; otherwise back to the lid, its Controls row chosen | - |

**The pause** (`game/pause.py`, `config.PAUSE`; DECISIONS entry 71). In a
flight or a story flight the first Esc holds the game: nothing reaches the
scene's update, so the rocket, the world, the candle and a story's clock all
stop, and the engine's sounds fade (`AudioState(paused=True)`, `DUCK_PAUSED`)
while the music track plays on; a hiss or a rush already playing waits, and
goes on with the flight. Free flight's numbered call-out steps aside while
the game is held. A small paper plate titled PAUSED
(`game/ui/pause_plate.py`) sits in a clear spot as near the top of the frame
as it can, away from the HUD strips, the story's call-outs and their leaders,
and the rocket, a gap from each, with one row per choice
(`strings.PAUSE_ROWS`):

| Key (pad) | Does |
|---|---|
| Space or Enter (Cross / A), or any other key | carry on |
| `R` (Triangle / Y) | fly again: `restart()`, or in a story `director.retry()`; not offered while a story flight is being watched or is leaving |
| `B` (Circle / B) | back to the workshop; free flight only |
| Esc (Options / Menu) | the menu, as in the table above |

A click on a row does the same. A modifier on its own, a system shortcut
(Cmd or Ctrl with a key), a click off the plate and the mouse wheel do not
carry on. Leaving the window (it loses focus or is minimised) pauses too,
and coming back keeps the plate up until a key is pressed. No pause is
offered while a free flight's report card is up (the card has its own
keys), in the workshop, or in a story's talking scene, where no clock runs.
Scripted runs (`--frames`, `--hidden`, the smokes) never pause unless a
test asks with `AppOptions(pause=True)`; with `config.PAUSE` off, Esc in a
flight shows the old note and a second Esc goes to the menu.

A controller's Options (PlayStation) or Menu (Xbox) button is Esc: the key
and the button both call `App.press_escape`.

A story run put down this way shows as "Paused" on the picker.

### 2.6 A story run

`start_story` (in `game/scenes/story_flow.py`) creates a `StoryFlow` and keeps
it in `app.session.story`. The run is a list of **beats** (section 11):
scene beats play in the `story` scene (dialogue over a backdrop), flight beats
in the `story_flight` scene (the ordinary flight scene with a `StoryDirector`
attached), and the last beat is the **story card**. After the card, Enter goes
back to the story picker and `R` plays the story again from its first beat.

---

## 3. Every screen and what it shows

**Pictures.** Capture names below refer to the hidden review captures taken on
2026-11-27 at 1280x720 (index at
`<scratch>/capture_index.txt`,
files under
`<scratch>/review/captures/1280x720/`;
a temporary folder that may be gone). Regenerate them: `free/*` with
`.venv/bin/python tools/shots.py --out DIR`, `story/*` with
`.venv/bin/python tools/story_smoke.py --out DIR`. The `extra/*` and
`story_settled/*` sets came from the review's own driver scripts, which are
not in the repo; drive the game by hand as in
[AGENTS.md section 7](../../AGENTS.md#7-driving-the-game-from-a-script) to
remake them. Small details in them (dialogue, toast boxes, which panel shows
when) are being changed.

**One pixel grid.** Every interface piece is drawn at a logical resolution of
800 x 450 at the default 1600x900 window (`config.WINDOW_SIZE`) and scaled up
by a whole number K, where `K = max(1, round(window_height / 380))`
(`kit.LOGICAL_HEIGHT` is 380): 2 at 1600x900, 1280x720 (640 x 360 logical)
and 1024x576 (512 x 288), 3 at 1920x1080 (640 x 360) (`game/ui/kit.py`). Text is Jersey 10 at its one native size; big
numbers and titles are stencil glyphs drawn in code (`game/ui/stencil.py`).
Labels carry small part numbers ("12 ALTITUDE", "21 WET MASS") because every
readout is styled as a numbered part on a kit sheet; the numbers are
decoration, not data. One line grammar runs through every screen: solid lines
show what exists now, dashed lines what is predicted, and hot red is kept for
whatever is burning or acting now (`.impeccable/surfaces/game-ui.md`).

### 3.1 The menu (capture `free/menu.png`)

| Element | Meaning |
|---|---|
| FAR LANTERN, "a model rocket kit" | the title (`strings.TITLE`, `MENU_TAGLINE`) |
| Kit cards, numbered 0, 1 and 2 | LEARN TO FLY ("First flight, by radio", "About 3 min"), FREE FLIGHT ("Kit No. 1") and STORY ("Kit No. 2"); the selected one is filled. Without the tutorial (`config.TUTORIAL` off) only 1 and 2 |
| `C` Controls | a small row above Quit: the Controls page (only when the App has the `controls` scene) |
| `ESC` Quit | quit (choosing the row quits at once; the Esc key asks once first, section 2.5) |
| "In the box:" | `14 parts, 7 worlds` (counted from `parts.PALETTE_ORDER` and the non-star bodies of the home system) and "1 small flame (keep lit)" when `HOOK_LANTERN` is on. Left out when the kits leave no room for it: with three kits it was absent at all three window sizes (a first-launch lid, 2026-11-28) |
| Box-art window | the free-flight rocket on its pad at sim time 0, with a call-out naming it ("Tidy Button Mk I"); while LEARN TO FLY is highlighted, the tutorial's box instead: the Teaspoon on Earth's pad by day, a call-out circled 0, the TEA IN 03:30 decal and the story's blurb as the caption |
| 1:72 badge, "Ages 8 to 108 / Batteries not included" | box-lid jokes (`MENU_SCALE`, `MENU_STICKER`; the sticker gives way to the blurb on the tutorial's box) |

When the kits do not fit the side panel (three kits at 1024x576), it packs
itself tighter one step at a time until they do (`FITS` in
`game/ui/menu_layout.py`): the tagline goes, the title drops a size, then the
cards go compact (the key cap beside the kit's name, the note only if it fits
on that row), and last each card keeps its first line of small print. At
1024x576 it drops the tagline and uses compact cards, and since the Controls
row came (Stage 7.5c) the title also drops to the medium stencil there.

### 3.2 The story picker (capture `free/stories.png`)

STORY, "Pick a kit. Mind the clock.", one card per story (section 2.3), and a
box-art window showing the highlighted story's last flight (the Long Lantern on
Earth's pad at dawn for Frost Morning; the lander at the Mars base for Red Dust;
the Tinderbox at Saffron Camp, with Marmalade and her plate beside it, for Warm
Ground) with its clock decal at full time (DAWN IN 02:30, STORM IN 03:45,
ERUPTION IN 03:00) or the paused
time, and the story's blurb from `story/text.py` `STORY_BLURBS`; for Round
Before Tea, the Teaspoon on Earth's pad by day with TEA IN 03:30. The contents
list reads "4 stories, 4 clocks" (three without the tutorial) and "Spare time
not included". With the tutorial listed, the story names on the picker's
cards are set in the smaller stencil, since "Round Before Tea" does not fit
the larger one.

### 3.3 The workshop (captures `free/build.png`, `extra/workshop_part_held.png`, `extra/workshop_invalid_no_engine.png`)

The workshop **is** the launch pad: the same renderer draws the same home
world, and the camera sits at the pad at exactly one grid cell per
`BuilderUI.cell_px` pixels, with the build grid's bottom centre on the pad's
ground point (`BuildScene._workshop_frame`). The rocket you build is the GPU
sprite that will fly.

| Where | Element | Meaning |
|---|---|---|
| top left | MENU button | back to the menu |
| left | two sprues (parts frames) | the 14 parts, grouped by category. The first sprue holds ten (keys `1`-`9`, `0`); the second, under a SHIFT label, holds the other four (Shift + `1`-`4`) |
| top centre | name label, die button / `TAB` | the rocket's generated name; Tab or the die rolls new words |
| centre | navy cutting mat with a grid | the 10 x 18 cell build grid (`config.GRID_W`, `GRID_H`), height ruler at 5, 10, 15 m, a dashed centreline; the rocket stands in its open middle |
| on the mat | ghost of the held part | where it would go: solid where it can, faint where it cannot, with the reason in a call-out ("Must touch another part") |
| on the mat | markers | centre of mass (circle), centre of pressure (diamond), thrust line (arrow), with a legend on the sheet |
| right | decal sheet | WET MASS (kg), DELTA-V (m/s, all stages, vacuum), THRUST / WEIGHT (with a notched bar), HEIGHT (m), STAGES, NEXT GOAL (goal name, PAR, BEST, blurb; `G` or the arrows change it), NOTES (the design's warnings, numbered; each number is also drawn on the mat at the part it means; "Nothing to worry about." when there are none) |
| bottom left | STARTER, EXPLORER, HOPPER | load a ready-made rocket (it replaces the design and gets a new name) |
| bottom right | MIRROR (`M`), CLEAR, LAUNCH (`ENTER`) | symmetry on or off (on by default, and kept between visits), empty the grid, launch. LAUNCH is greyed and refuses with the reason while the design cannot fly |

On an empty grid two call-outs say what to do: (1) "Pick the pod", pointing at
the pod on the sprue, then (2) "Put it on the pad" (`builder_draw._first_steps`).
With nothing held, hovering a part outlines it and says "Right click removes".
One-line messages (renamed, loaded, a new mark) appear under the name label for
`BUILD_NOTE_SECONDS` (3.2 s).

Arriving from a flight, a match-strike flash plays and the camera eases from
the flight framing down onto the grid (`BUILD_EASE_IN` = 0.8 s) while the
panels slide in. LAUNCH runs it backwards (`BUILD_EASE_OUT` = 0.9 s) and swaps
to the flight scene on a frame where both draw the same picture.

### 3.4 The flight HUD (captures `free/pad.png`, `free/ascent.png`, `free/orbit.png`)

| Where | Element | Meaning |
|---|---|---|
| top left | world tag | the world whose pull you are in (EARTH), the situation ("Landed", "In flight", "Coasting", "In orbit", "Leaving", "Resting" after a crash; `ui/style.py` `SITUATIONS`; "In flight" also while the engine burns on a path that comes back down) and an IN AIR chip only while flying inside the air, never standing on the ground (`style.LABELS["atmosphere"]`) |
| top edge | toasts | short messages pressed on as decals and peeled off from the bottom up after a few seconds; kinds info, good, warn, danger, discovery. One is up at a time (`style.TOAST_MAX` = 1): toasts that arrive in the same moment share one decal, and a newer one waits until the one up has been shown for 2.5 s (`style.TOAST_MIN_READ_S`). While it waits, news (good, discovery, danger) keeps its turn, and a plain note gives its place to a newer toast. A toast that answers the player's own key (the Esc note, the steering help's mode) comes up at once (`Hud.toast(now=True)`, `game/ui/hud_toasts.py`; DECISIONS entry 80). A toast with the same text as one still showing never stacks: it restarts that one's clock, unless others are waiting (`Hud.toast`). A toast takes the clear stretch of the top edge nearest the middle, keeping off the rocket, a stretch just past its nose, its marker rings and their labels, and wraps narrower if it must; with no room up there it rests just above the bottom strip. Once placed it moves only if the rocket or a ring runs into it |
| an edge | big title | a stencil title card: FAR LANTERN the first time a flight leaves the air in a run, and "THE MOON is awake" when a world wakes. It is pressed onto the left edge under the world tag, or, if the rocket, its markers, the HUD's pieces, a toast or a story's objectives or radio strip are there, the right edge under the clock, or the left edge above the bottom strip; never the middle. With none of those clear, it takes the first clear of the HUD's pieces and the story's panels (a marker may pass under it, and toasts step round it), then a spot slid along its edge past them, and last the spot the story's panels cover least, then the HUD's pieces (`game/ui/hud_place.py`). It moves only if a story panel grows into it (a longer radio line), along its own edge first. Its letters arrive one by one |
| top right | clock decal | free flight: `T+` time since liftoff with `PAR mm:ss` and the goal's name under it; it turns hazard yellow at 80 % of par (`ui/style.HUD_CLOCK_NEAR`) and hot red past par. Story mode: the countdown (DAWN IN, STORM IN) or a launch countdown `T-` |
| under it | warp tag, HIGH / LOW decal | the time-warp level ("1X"), and the predicted high and low points of the path in metres above the world's base radius (its sea level; LOW is negative when the path dips inside the world) with the time to each ("in 00:19"); "away" when the path escapes |
| right edge | landing aid | a ruler that appears while descending below 300 m (`LANDING_AID_ALTITUDE`) faster than 0.5 m/s: the ground at the bottom, the craft's line, and a dashed mark at the height where full-power braking has to begin |
| bottom left | the lantern jar | the flame instrument, standing on its candle (section 6), framed as part No. 1 of the kit |
| on the bottom strip | key hints | a strip of instruction sheet riding on top of the readout strip, from right of the jar to the window's right edge: the keys in boxes (or a controller's button pictures, when a pad was used last) and what they do (`strings.HINTS_PAD`, `HINTS_FLIGHT`, `HINTS_CRASHED`), in one to three rows (the ten flight keys take two). Shown for the first `HINT_FLIGHTS` (3) flights of a run. They fold away, sinking down behind the strip, `HINT_FOLD_SECONDS` (20 s, counted while off the ground) after liftoff, and never cover the map or show under the flight card; `K` (or `F1`) hides them, or brings them back to stay, map view included (`FlightScene.toggle_hints`). The strip names `K`: on a Mac `F1` dims the screen unless Fn is held (DECISIONS entry 79) |
| bottom strip | 12 ALTITUDE | metres above the ground directly below (0 when standing), with vertical speed under it |
| | 13 SPEED | m/s relative to the world you are around, with horizontal speed under it |
| | 14 FUEL | hazard-striped bar and percentage of what the running stage can reach, with the delta-v left (`Δv`) under it |
| | 15 THROTTLE | the throttle setting as a bar and a percentage (hot red while the engine runs), with thrust-to-weight (`TWR`, capped at 99.9) under it |
| | 16 STEER | the attitude roundel (the nose against local up) and the steering-help mode (HOLD, PROGRADE, RETRO, UP, OFF) |

Before the first liftoff of a flight scene, while hints are on, the key strip
is replaced by **call-out No. 1**: a leader pointing at the rocket with a
blinking SPACE key and "Light the engine" (capture `extra/pad_first_boot_fresh.png`).
While it is up the "ready on the pad" toast is not said. After `R` it does
not return. In a story flight it shows only where the director says lighting
the engine is the next step (`StoryDirector.wants_opening_hint`).

**The climb's call-outs** (`game/scenes/flight_callouts.py`,
`strings.FLIGHT_STEPS`; DECISIONS entry 77). On the run's first free flight,
flown from the pad, the same plate carries on after liftoff, one numbered
step at a time, each a key to press now:

| No. | Key | Words | When |
|---|---|---|---|
| 2 | `A D` | Lean over a little | 1.5 s after liftoff, until the pilot has steered 0.5 s, or 8 s have passed |
| 3 | `X` | Engine off | from the "High enough!" toast until the engine is cut |
| 4 | `A D` | Turn the nose flat | on the coast up, while the nose is more than 20 degrees off the horizon ahead |
| | none | Coast to the top | the nose flat, the top still a way off |
| | `Z` | Burn flat at the top | from 3 s before the high point; drawn pressed while it burns flat above the air |
| | `X` | In orbit. Engine off | the low point clear of the air with the engine still lit (or "Engine off" if the burn goes on past orbit onto a path that leaves) |
| 5 | `C` | Parachute | any free flight: falling faster than 3 m/s with a packed parachute, toward a world with air (never toward the Moon, Mercury, Io or Europa, where it would never open) |

None shows in a story, with an autopilot or a card up, or with the key
hints off. The plate steps round the HUD, the HIGH and LOW labels and the
rocket's path, and stays where it is while that spot stays clear. The
toasts say the same as before.

**A long coast** (`game/scenes/flight_nudges.py`; DECISIONS entry 78). In
free flight with the key hints on, after 8 s of coasting at normal time
where hurrying is safe (in orbit, or a moon met ahead), a toast says once a
flight "The full stop key hurries time, the comma key slows it."
(`strings.COAST_HINT`, in the device's own words). Never on a coast that
comes back down, never in a story, and not once warp has been used that
flight.

When the flight card comes up, the whole HUD slides off its edges in whole
pixels over 0.2 s (`HUD_CARD_SLIDE`), and slides back when the card goes;
nothing fades.

`H` hides the whole HUD; a single pill says "HUD hidden. H brings it back." for
3 s. `F3` draws a frame-time line; `F12` saves a PNG into the project's
`captures/` folder (in a packaged build, the `captures` folder beside the
saves, section 15.4).

### 3.5 In the world (captures `free/ascent.png`, `free/orbit.png`, `free/map.png`)

| Element | Meaning |
|---|---|
| the trajectory line | where the rocket will go if nothing changes, as orbit pieces (section 5.8); dashed inside an atmosphere and for patches after a change of world |
| HIGH, LOW markers | the high and low points on the line (hidden when the orbit is tiny on screen or the marker would sit on the rocket) |
| MEET {world} marker, dashed ring | where the path enters a moon's pull, and where that moon will be |
| world names | labels next to small worlds (hidden once a world is big on screen) |
| orbit circles | the rails the worlds ride, fading as a world grows on screen; a circle far bigger than the screen (radius past one screen diagonal) fades out and past two is not drawn, so the map never shows the home world's path round the star as a straight line (`RING_HUGE_DIAG`) |
| the rocket as an icon | the vessel never draws smaller than 16 to 30 px (`VESSEL_MIN_PX`); its plume and bursts grow with it so a burn is visible from far away |
| debris | dropped stages and spent boosters, tumbling |
| the pad | a gantry with a lamp and a windsock, and a small fuel sphere |

### 3.6 The map

There is no separate map screen: `M` swaps the camera to a framing that fits
the moons' orbits around the world you are near (`CAM_MAP_MARGIN` = 1.12 times
the outermost), and the mouse wheel or `-` `=` zoom out to the whole solar
system (`CAM_MAP_ZOOM_RANGE` 0.02 to 40). `M` again returns to flight framing.
Map view is the same camera as flight view (`game/scenes/flight_camera.py`).

### 3.7 The flight card (captures `free/crash.png`, `extra/landing_card_goal_met.png`)

A page of the kit's instruction sheet that rises over the flight (section 8
has the rules that fill it):

| Part | Shows |
|---|---|
| name label | the rocket's full name ("TIDY BUTTON MK I") and the epithet it earned ("the Briefly Airborne") |
| top right | the world's roundel and name, and the flight number ("No. 001") |
| step 1 | PROBABLE CAUSE (crash, adrift) or HOW IT WENT (landing) |
| step 2 | RECOMMENDATION or WHAT NEXT: a real hint |
| a third step | the goal's speed tip, only when the goal was met over par (an unmet goal's card says nothing about speed; DECISIONS entry 80) |
| goal block | the goal with a tick box, TIME, PAR and BEST in stencil, the speed tier with its speed epithet, a line about the best, and other goals met on the way |
| numbered stats | Time aloft, Highest point, Top speed, Arrival speed (not for adrift), Fuel left, Parts still attached |
| firsts | ticked lines such as "First liftoff", "First landing on the Moon" (at most four) |
| stamp | TEXTBOOK, CLOSE ENOUGH, GOOD TRY or PROGRESS |
| keys | `R` Fly again, `B` Back to the workshop (crash); `SPACE` Carry on, `R`, `B` (landing); `R`, `B`, `SPACE` Keep drifting (adrift) |

### 3.8 Story scenes (captures `story_settled/frost_held_00_shop_scene.png`, `..._02_meeting_choice.png`, `red_rescued_02_boarding_choice.png`)

| Where | Element |
|---|---|
| behind everything | the backdrop: the real world through the real renderer (the pad at night, dawn or afternoon; the shop and meeting are the pad at night framed closer and dimmer; Mars's base; the lander in orbit; Round Before Tea's Teaspoon on the pad, and closer and dimmer for its shop). `game/scenes/story_stage.py` `PLACES` |
| top left | chapter decal with the story's name; an `@title` stamps a title card ("Frost Morning", "The afternoon", "Dawn") |
| top right | the story clock, held while people talk (it runs only in a flight; section 11.1) |
| right | the evidence board (Frost Morning): "EVIDENCE" as a numbered parts list, the chart of seal damage against temperature, and the seal demonstration as three numbered panels |
| bottom strip | the speaker's portrait in a sprue frame (a jar and flame for the lantern-folk, a helmet with a tinted visor for Red Dust's crew, a radio for Mission), their name, and the line typing out with a murmur voice |
| bottom strip, at a choice | numbered choices (keys `1`-`9` or a click); the line they answer moves up into an ink caption |

Keys: Space, Enter or a click first finish the typing, then go on. `1`-`9` pick
a choice. Esc saves and goes to the story picker. On a controller Cross (A)
goes on, and the D-pad moves the highlighted choice, which Cross (A) picks;
the digit caps are dropped and only the highlighted choice shows the button.

### 3.9 Story flights (captures `story/frost_held_01_cold_soak.png`, `frost_pulled_05_dawn_launch_leak.png`, `frost_pulled_06_dawn_launch_hint.png`, `red_rescued_02_down_burn.png`)

The free-flight HUD, plus (`game/scenes/story_overlay.py`):

| Element | Meaning |
|---|---|
| objectives decal (under the world tag) | the quest's title and its objectives as numbered steps with tick boxes |
| radio strip | the current radio line, with the speaker's name plate; lines play without pausing the flight |
| call-outs | the one key the current step needs, pointing at the rocket: SPACE to light, `E` Escape tower (hot red, with one pip per second left of the abort window), `C` Parachute, `W S` Throttle when landing, `A D` Steer when climbing; a step that names its own call-out shows that one instead (the tutorial's: `Space` Light the engine, `A D` Lean over, `X` Engine off, `T` Until PROGRADE or Until RETRO, `.` Faster time, `Z` Full power or Burn, `C` Parachute, `W` Until it ticks, and on the landing `S` Less throttle or `W` A touch more; Warm Ground's climb adds `W` To 25%, `A D` Lean a little and `W` Burn sideways; `text.CALLOUTS`), with its key only once the key is due: before that the plate has no key and says what it waits for ("Wait for HIGH 240", or "Wait for HIGH 40" on Io, "Coast to the top", "Coasting to the top", "Nose coming round", "Opens in the air", "Wait for 40 m", "Gently down", and Frost Morning's joint test's "Up past 140 m" and "Soaking in the cold" and Warm Ground's "Hale is flying", which never show a key: `text.CALLOUT_WAITS`), and a key at work is drawn pressed; and "The pad" or "The base" pointing at the landing site. Never more than one key call-out at a time; they keep clear of the HUD's decals on the edges and of the radio strip |
| hint card | after a failure: a kind line, `R` Fly it again, and for a skippable flight `G` Go on without it; after two missed climbs on Warm Ground, `G` Let Hale fly it (section 11.7); for a missed abort a bar counts down to the automatic retry |
| clock decal | the story countdown; once it has stopped, the launch clock (`T-` counting down, `T+` after liftoff) |
| the storm (Red Dust) | dust in the world, lines on the map, and a STORM tag at the edge of the view while it is off screen |
| Marmalade (Warm Ground) | the volcano next door to the camp, her puffs, glow and eruption in the world; a MARMALADE paper plate with a leader to her caldera, once she reads apart from the camp on screen or once she erupts (its words hot red then; hidden once the climb has lifted off), and an edge tag while she is off screen (hot once she erupts; `game/scenes/eruption_flight.py`); when she wakes in the descent, the title MARMALADE / is awake (section 11.7) |
| the base (Red Dust's landing) | a paper plate naming the place, with a leader; while it is off screen, an edge tag with an arrow pointing the way (the same tag as the storm's, in paper), so a landing short of it can hop over |
| the landing guide (any "land near" step: Mars Base, the pad) | since Stage 5 (`Overlay._landing_guide`): a tall beacon mast with a diamond head rising from the exact spot, visible from orbit; `[ ]` brackets on the ground at the zone's edges (100 m either side of the base); a mark where the current path meets the ground, which lights up inside the zone; and a faint dashed purple approach curve from low orbit down to the site (`theme` role `guide_line`), hidden once low over the strip |

`B` does nothing in a story (there is no workshop there). `R` restarts the
current attempt in every story flight except the watched afternoon launch,
where it is swallowed (section 11.3).

### 3.10 The story card (captures `story/frost_held_07_card.png`, `red_rescued_07_card.png`)

The ending's title in stencil as the heading ("HELD", "RESCUED"), with the
story's name and roundel on the number line beside it, then its line
(`story/text.py` `ENDING_LINES`), TIME (this run's elapsed time) and BEST (the
best time to this ending), and the keys right under them. The yellow NEW
BEST decal shows only on the story's best ending (Held, Rescued, Home for Tea) when the
run beats the best before it; the second-best ending never gets one
(`StoryScene._begin`). The clock decal is put away once an ending plays,
and stays away through the credits and the card. `ENTER` goes back to the
menu's story picker, `R` plays it again.

---

## 4. Building a rocket

### 4.1 The grid

One cell is one metre (`config.CELL_M`). The grid is 10 cells wide and 18 tall;
`gy = 0` is the bottom (engine end) and `+gy` points to the nose. A part fills
`[gx, gx + width) x [gy, gy + height)`. The centreline runs between columns 4
and 5. Placement and removal are in `game/scenes/build_edit.py`; the rules are
`RocketDesign.can_place` and `validate` in `game/sim/design.py`.

### 4.2 The parts

Fourteen parts (`game/sim/parts.py` `CATALOG`, order `PALETTE_ORDER`). Printed
by `.venv/bin/python tools/sim_report.py`:

| Key | Part (id) | Size | Mount | Dry kg | Fuel kg | Thrust N | Exhaust m/s | Burn kg/s | Other | Breaks at m/s |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Lantern Pod (`pod`) | 2x2 | stack | 300 | - | - | - | - | gyro 9000 N m; the pilot rides here | 12 |
| 2 | Short Tank (`tank_s`) | 2x2 | stack | 80 | 720 | - | - | - | | 8 |
| 3 | Tall Tank (`tank_l`) | 2x4 | stack | 150 | 1450 | - | - | - | | 8 |
| 4 | Bell Engine (`engine`) | 2x2 | stack | 220 | - | 25000 | 228 | 109.6 | gimbal 5 deg | 2.5 |
| 5 | Wick Engine (`engine_s`) | 2x1 | stack | 90 | - | 15000 | 300 | 50.0 | gimbal 4 deg; small and efficient | 2.5 |
| 6 | Kindling Booster (`booster`) | 1x4 | side | 90 | 520 | 20000 | 220 | 90.9 | burns flat out once lit, drops when empty; drag 0.5 | 5 |
| 7 | Ring Decoupler (`decoupler`) | 2x1 | stack | 30 | - | - | - | - | Space lets go of everything below it | 8 |
| 8 | Girder (`girder`) | 2x1 | stack | 25 | - | - | - | - | structure | 8 |
| 9 | Nose Cone (`nose`) | 2x2 | stack | 40 | - | - | - | - | drag 0.35: shields the stack below | 6 |
| 0 | Fin (`fin`) | 1x2 | side | 15 | - | - | - | - | fin area 1.6 m2; drag 0.15 | 4 |
| Shift+1 | Landing Leg (`leg`) | 1x2 | side | 25 | - | - | - | - | drag 0.4 | 6 |
| Shift+2 | Parachute (`parachute`) | 2x1 | stack | 25 | - | - | - | - | canopy drag area 270 m2; packed drag 0.6 | 8 |
| Shift+3 | Sample Canister (`canister`) | 2x1 | stack | 60 | - | - | - | - | a cold box for samples | 6.5 |
| Shift+4 | Escape Tower (`escape_tower`) | 2x2 | stack | 110 | - | - | - | - | motor 10 kN for 1.5 s; drag 0.35 | 6 |

The key column is the order on the sprues: categories in `ui/style.py`
`CATEGORIES` order (command, tank, engine, structure, aero, utility), and
`PALETTE_ORDER` inside a category (`BuilderUI.set_parts`). A new part in an
early category moves every later key.

Engines burn `thrust / exhaust_velocity` kg/s at full throttle. A part with a
drag coefficient below 1 cuts drag only for its own exposed top edge, which is
why a nose cone shields everything under it. Legs break at
`config.SAFE_LANDING_SPEED` (6 m/s) and engines at
`SAFE_LANDING_SPEED_NO_LEGS` (2.5 m/s), so "safe landing speed" means one thing
everywhere.

### 4.3 Placement rules (`RocketDesign.can_place`)

Refusals, in the order they are checked, with the sentence the ghost shows:

| Rule | Sentence |
|---|---|
| the part fits inside the grid | "Outside the workshop" |
| its cells are free | "Something is already there" |
| (the first part may go anywhere) | |
| a side part (fin, leg, booster) needs a part beside it | "Needs something beside it to hang on" |
| a stack part needs a part beside it, or a stack part directly above or below | "Must touch another part" |

Side parts grip only sideways: whatever is above or below them does not hold
them. They turn to face their neighbour by themselves.

**Mirror symmetry** (on by default, `M` or the MIRROR box) places and removes
parts in pairs across the centreline (`build_edit.mirror_gx`). A part that
straddles the centreline is its own mirror and is placed once. If the twin does
not fit, the first part is still placed alone.

**Input.** Left click picks a part on a sprue, places the held part, or presses
a button. Right click removes the part under the cursor (and its twin); off
the grid, or on an empty cell, it puts the held part away. `1`-`9`, `0` and
Shift + `1`-`4` pick parts (the keypad digits pick the first ten). Esc puts the
held part away. `G` steps the free-flight goal. Tab rolls a new name. Enter
launches.

### 4.4 Launching and validation (`RocketDesign.validate`)

LAUNCH (or Enter) is refused, with the reason shaken on the button, until:

| Check | Sentence when it fails |
|---|---|
| there is a part | "Nothing here yet. Start with a pod." |
| there is a pod | "It needs a pod for the pilot." |
| there is only one pod | "Only one pod, please." |
| every part is attached to the rest | "Some parts are not attached to the rest." |
| at least one engine can fire | "The engine is blocked. It needs open space below it." or "It needs an engine." |

An engine with any part in the cell directly under its nozzle is **blocked**
and gives no thrust (`partgraph.blocked_engines`, `ENGINE_CLEARANCE_CELLS` =
1). When that part is a decoupler the engine is the upper stage's, waiting
its turn: it can fire once the stage below has gone, and no note warns about
it. A valid design is adopted as the player's
own and saved, the camera eases out to the flight framing and the flight
scene opens on the pad. A rocket built higher up the grid is set down on the
pad, and a lopsided one is centred on its centre of mass.

### 4.5 The notes (`DesignStats.warnings`)

The sheet's NOTES list the design's warnings; a valid design can still carry
them:

| Note | When |
|---|---|
| "No pod: nobody can fly it." / "More than one pod." / "Some parts are not attached." | as the validation rules |
| "{part} is blocked by the part below it." | an engine blocked by anything but a decoupler |
| "No engine that can fire." | no working engine |
| "Too heavy to lift off: thrust is less than weight." | thrust-to-weight below 1.0 on the home world |
| "Barely lifts off: thrust is only just above weight." | below 1.15 |
| "Thrust is off-centre: it will want to spin." | the thrust line misses the centre of mass by more than 0.12 m |
| "Top-heavy in the air: add fins low down." | the centre of pressure is more than 0.25 cells above the centre of mass |
| "No fuel." | engines but no fuel |

Each note's number is also drawn on the mat at the part it means
(`build_info.WARNING_TARGETS` matches words in these sentences; a reworded
sentence keeps its note but loses its pointer).

### 4.6 The numbers on the sheet (`RocketDesign.stats`)

- **Wet mass**: every part plus every tank full.
- **Delta-v**: the vacuum delta-v of all stages, computed the way the flight
  burns: tanks drain lowest row first, boosters burn alongside the liquid
  engines and drop when empty (taking whatever hangs on them), each decoupler
  ends a stage. It matches the flown figure within about 0.3 % for the starters.
- **Thrust / weight**: first-stage thrust over weight at the home world's
  surface gravity (9 m/s^2 on Earth).
- **Height**: the design's bounding height in metres. **Stages**: one plus the
  number of decouplers.
- **Markers**: the centre of mass, the centre of pressure (the centroid of
  side-on area: fins pull it toward them) and the thrust line. Keep the mass
  above the pressure and it flies nose first.

### 4.7 Ready-made rockets

From `starter_designs()` (`game/sim/design.py`) and `mission_designs()`
(`game/sim/missions.py`), printed by `tools/sim_report.py`:

| Design | Built from | Wet kg | Thrust N | TWR (own home) | Delta-v m/s | Where it is used |
|---|---|---|---|---|---|---|
| Starter | Bell Engine, Tall Tank, Lantern Pod, two fins | 2150 | 25000 | 1.29 | 256 | the default rocket; reaches a low orbit of Earth with fuel to spare |
| Explorer | first stage: Bell Engine, Tall Tank, two boosters, two fins; decoupler; lander: Wick Engine, Short Tank, pod, two legs | 4340 | 65000 | 1.66 | 462 (201 + 261) | the moon presets; can land on the Moon |
| Hopper | Wick Engine, Short Tank, pod, two legs | 1240 | 15000 | 1.34 | 261 | practising touchdowns |
| Sample Kettle (`cold_soak`) | legs, Wick Engine, Short Tank at 10 %, Sample Canister, Parachute; no pod | 1025 full | 15000 | 1.63 | 364 full | Frost Morning's cold soak |
| Long Lantern (`long_lantern`) | Bell Engine, Tall and Short Tank, pod, Parachute, Escape Tower, two boosters with fins | 4305 | 65000 | 1.68 | 339 | Frost Morning's launches |
| Second Wind (`red_dust_lander`) | legs, Wick Engine, Tall Tank, pod, Parachute | 2065 | 15000 | 2.42 on Mars | 363 | Red Dust's lander |
| Teaspoon (`first_flight`) | legs, Wick Engine, Short Tank, two fins, pod, Parachute | 1295 | 15000 | 1.29 | 244 | Round Before Tea, the tutorial: gentle on purpose, so the high point grows slowly enough to cut the engine on time |

The story rockets never go through the workshop (the cold-soak rocket has no
pod, so `validate` would refuse it). Their names on screen come from
`story/text.py` `DESIGN_NAMES`.

---

## 5. Flying

### 5.1 Controls

The default keys, from `game/input/defaults.py` (the Controls page can change
them; see the end of this section):

| Key | Does |
|---|---|
| `A` `D` or Left Right | steer; A turns the nose to the left |
| `W` `S`, Shift Ctrl, or Up Down | throttle up and down while held |
| `Z`, `X` | full throttle; engine off |
| Space | standing on the ground with the engine idle: light the engine (throttle to full). Otherwise: let go of a stage |
| `T` | cycle the steering help: hold, prograde, retrograde, up, off |
| `C` | parachute: open now if falling through air, otherwise arm it |
| `E` | fire the escape tower |
| `,` `.` | slower, faster time; a refusal says why |
| `M` | map view on and off |
| mouse wheel, `-` `=` (and `+`, keypad `+` `-`) | zoom |
| `R` | strike a match: the same rocket back on the pad |
| `B` | back to the workshop with the rocket that was launched |
| `H` | hide or show the HUD |
| `K` (or `F1`) | hide or show the key strip (it folds away by itself about 20 s after liftoff in the first three flights; K brings it back to stay, map view too) |
| `F3`, `F12`, Esc | frame times, save a PNG into `captures/`, the pause and then the menu (section 2.5); these three belong to the App |

Any steering, throttle, Space, `T`, `C` or `E` key also takes over from an
autopilot (`PILOT_KEYS`), which happens in the `ascent` preset and in Frost
Morning's dawn launch.

**Controllers** (Stage 7.5; `game/input/`, switch `config.CONTROLLER`). A
PlayStation (DualShock 4, DualSense) or Xbox pad can be plugged in at any
time; a note says it is ready, and pulling the last one out hands control
back to the keyboard with a note. In flight the left stick steers by how far
it leans, R2 and L2 (RT and LT on Xbox) move the throttle by how hard they
are pulled, Cross (A) lights the engine or stages, Triangle (Y) is full
power, Circle (B) cuts the engine, Square (X) the steering help, L1 and R1
(LB and RB) slower and faster time, Create (View) the map, the right stick
zooms, D-pad up the escape tower and D-pad down the parachute. `R` and `B`
have no pad button by default (the cards and the pause plate have them:
Triangle / Y flies again, Circle / B goes to the workshop). The scenes
README's [All the defaults](../../game/scenes/README.md#all-the-defaults)
has every table, printed by `tools/controls_table.py --markdown`.

**The last device used wins.** A button, or a stick or trigger pushed past
half (`SWITCH_AXIS`, 0.5), switches every hint to that pad's button pictures:
the key strip, the call-outs, the cards, the workshop labels and the key
words in sentences ("Cross lights the engine"). Any key, a mouse click or the
wheel switches back. Mouse movement and a resting stick never switch. Held
input is read from both devices all the time, so the switch only changes the
pictures.

**The Controls page** (`C` on the lid, `game/scenes/controls.py`) has three
tabs, Keyboard, PlayStation and Xbox, and opens on the one for the device
used last. Its rows are grouped Flight, Cards, Workshop, Story and Menus,
each a key cap or button picture and what it does. Enter (or Cross / A) on a
row waits 5 s for a new key, or a pad button on a pad tab; a key that another
action of the same context has makes the two swap, with a note. The menus'
rows, the number keys and the game's own keys (Esc, F3, F12, C, M) are shown but
fixed. Each tab ends with *Reset to defaults*, and the pad tabs have *Button
pictures: Auto / PlayStation / Xbox*. A change is saved at once to
`saves/controls.json` (section 15.1) and shows at once in every hint. No real
controller has been tried yet: the pads were checked with posted events
(`tools/pad_smoke.py`).

### 5.2 Liftoff and the throttle

A new flight stands on the pad with the engine off. Space (or `Z`, or holding
`W`) opens the throttle; the sim reports **liftoff** when thrust beats weight.
The first liftoff of a flight starts the goal clock (section 7), counts the
flight in the logbook and saves the design.

Holding `W` or `S` moves the throttle at `THROTTLE_RATE` (0.9 per second)
times `max(THROTTLE_FINE_FLOOR, throttle)` (floor 0.15): slow near zero for
hovering over a moon, about 3 s from off to full. The engines then follow the
setting at `SIM_THROTTLE_SLEW` (5 per second). Boosters cannot be throttled:
they light the first time the throttle opens and burn flat out until dry.

### 5.3 Steering and the steering help

Turning comes from the pod's gyro (9000 N m) and from engine gimbal (every
running engine tilts its thrust by up to its `gimbal_deg`). Manual steering
stops adding spin at `SIM_STEER_MAX_RATE` (0.7 rad/s, about 40 degrees a
second), so a held key gives a steady turn.

The **steering help** (the sim calls it SAS; `T` cycles it, the HUD's 16 STEER
shows it) starts on **HOLD**:

| Mode | Points the nose |
|---|---|
| HOLD | where it is now (letting go of a steering key holds the heading where the spin can stop) |
| PROGRADE | along the direction of travel |
| RETRO | backwards along it, for braking |
| UP | straight away from the world's centre |
| OFF | nowhere: the player has the stick |

It never overshoots: it asks for a turn rate it can still stop in the angle
left. Every craft gets at least `SIM_SAS_MIN_ACCEL` (0.35 rad/s^2) of turning
authority, however small its gyro.

### 5.4 Fuel, staging and boosters

- Engines draw from the tanks they can reach through attached parts without
  crossing a decoupler, **lowest row first**; tanks side by side drain
  together.
- Space fires the **lowest decoupler** (`World.stage`). The part with the pod
  stays the vessel; everything below becomes tumbling debris, pushed apart by a
  500 N s kick. "Stage away." If nothing is left to drop: "Nothing left to let
  go of."
- When the running stage is dry with another waiting: "This stage is dry. Space
  lets it go.", repeated every `STAGE_REMINDER_SECONDS` (8 s) while the
  throttle stays open.
- **Boosters** drop off by themselves when empty, with a sideways kick and a
  tumble ("Boosters spent. Off they tumble."); anything hanging on one leaves
  with it.

### 5.5 The parachute (`game/sim/parachute.py`)

Each parachute is **packed**, **armed**, **open** or **spent**. `C`
(`World.deploy_parachutes`) answers with one of four toasts:

| Result | When | Toast |
|---|---|---|
| open | falling through air with nothing on top of the parachute | "Parachute open." |
| armed | above the air, still climbing, on the ground, or under a part that has not gone | "Parachute ready. It opens itself on the way down." |
| torn | opened against more than `SIM_CHUTE_OPEN_MAX_Q` (1100 Pa) of dynamic pressure | "Too fast for the parachute. It tore away." plus the safe speed here |
| none | no parachute left | "No parachute left to open." |

An armed canopy opens by itself on the way down, in air, once the dynamic
pressure is below `SIM_CHUTE_AUTO_Q` (800 Pa), and inflates over 1.2 s. The
safe opening speed depends on the air: about 45 m/s at Earth's pad, much faster
where the air is thin (`World.chute_safe_speed`). A touchdown under an open
canopy counts as safe below `SAFE_LANDING_SPEED_CHUTE` (6 m/s), and the
landing ruler and the lantern judge the fall by the same number. The canopy only
works in air: on airless moons it does nothing, and on Red Dust's thin Mars it
only takes the edge off. Once the vessel comes to rest the canopy collapses for
good. A parachute with a part on top (an escape tower) cannot open until that
part has gone.

Free flight does not list `C` or `E` in its key hints; story flights show them
as call-outs when the step needs them.

### 5.6 The escape tower (`game/sim/escape.py`)

`E` (`World.fire_escape`) needs a tower above a pod in the same stack and
fires once, even on the pad. In one step it separates the **pod group** (the
pod and every part attached to it at or above the pod's bottom row: the
parachute, the tower) from the rest of the rocket, which becomes debris pushed
back and away, cuts the throttle, and lights the tower's motor: 10 kN for 1.5 s
along the nose with 30 % of the push to the side, so the pod climbs off the
rocket's line. When the motor is spent the tower falls away (the sim's
`escape_jettisoned` event) and the parachute can open. Toasts: "Escape tower!
Pulling clear." or "No escape tower to fire." (`FlightControls.escape`).
`strings.ESCAPE_JETTISONED` ("Tower away. The parachute is free.") shows as
the tower falls (`EventReactions.on_escape_jettisoned`).

### 5.7 Air and drag

Each part is a drag source at its own centre: nose-first area is the exposed
top edge times the part's drag coefficient; tail-first area is the exposed
bottom edge times 1.15 (flying backwards brakes well); side-on area is the
part's height (35 % for side parts) plus 2.2 times its fin area. Because each
force acts at its part, stability is not scripted: fins low down keep the nose
forward, fins high up flip the rocket. Air density falls off exponentially and
is zero above the atmosphere's top (140 m on Earth). Leaving it: "Out of the
air. Stars ahead."; coming back: "Back into the air." Thrust does not depend
on air pressure. There is no heating.

### 5.8 Orbits, situations and the trajectory line

One world pulls at a time (patched conics): the vessel feels only the world
whose **sphere of influence** it is inside. Crossing into a moon's sphere:
"Now in the Moon's keeping."; leaving: "Leaving the Moon. Now in Earth's
keeping." Worlds ride
fixed circular rails and do not spin.

The sim names the **situation** every frame (`World.situation`, shown in the
world tag):

| Situation | Tag | When |
|---|---|---|
| `crashed` | Resting | the vessel is destroyed |
| `landed` | Landed | pinned to the ground, or touching it slower than 1 m/s |
| `flying` | In flight | inside an atmosphere, or sliding along the ground |
| `escaping` | Leaving | the path is open, or its high point is outside the sphere of influence |
| `orbiting` | In orbit | a closed path whose low point clears the air and the highest hill |
| `suborbital` | Coasting | anything else |

The first time the situation becomes `orbiting`: "In orbit around Earth. You can
let go now." with a chime, and the orbit tones resolve into a chord (section 16).
If the engine is still burning then, the toast says "In orbit around Earth! X,
engine off, before it runs away." instead (`strings.ORBIT_REACHED_BURNING`).

The **trajectory line** (`World.predict`) is the vacuum prediction drawn as up
to three conic patches; each ends `closed` (a full lap), `impact` (meets the
real terrain), `escape` (leaves the sphere, the next patch goes round the
parent) or `encounter` (enters a moon's sphere, the next patch goes round the
moon). Inside an atmosphere the line ignores drag, so it is drawn dashed.
HIGH and LOW mark the high and low points; the HUD's HIGH / LOW decal gives
their heights above the world's base radius and the time to each. The
decal's numbers are not eased, so they always match the markers on the line.
Three toasts read the line for the player:

- "High enough! X now, then burn flat at the top." once per flight, round the
  home world, while the engine burns before an orbit, when the high point
  passes twice the low-orbit height (`tuning.HIGH_ENOUGH_ORBITS`;
  `FlightScene._high_enough_hint`). It is not said if the leaving-for-good
  toast came first.

- "You are leaving Earth for good. X cuts the engine." once per flight, when a
  burning rocket's path round the home world escapes without meeting a moon
  (`FlightScene._escape_hint`). On a world this small escape speed (134 m/s at
  Earth's surface) is only 1.55 times orbital speed, so holding full throttle
  straight up leaves for good.
- "On course to meet the Moon. X keeps it." once per moon per flight, when a burn
  from orbit first puts the path through a moon's sphere (`_meet_hint`).

### 5.9 Time warp

Levels are `config.WARP_LEVELS` = 1, 2, 4, 10, 50, 100, 1000. `.` goes up a
level, `,` down ("This is already normal time." at 1x).

- **1x, 2x, 4x** (up to `PHYSICS_WARP_MAX`): the sim runs more fixed 1/120 s
  steps per frame. Always allowed, engine on or off.
- **10x and above**: rails warp. The orbit is evaluated by formula, exact at any
  speed, and every frame is clamped to the next event so warp cannot skip past
  it. Refused, with these toasts (`strings.WARP_REFUSED`), when:

| Code | Toast |
|---|---|
| engine | "Cut the engine first, then time can hurry." |
| contact | "Not while we are touching the ground." |
| atmosphere | "Too deep in the air to hurry time." |
| ground | "Too close to the ground to hurry time." (airless worlds: within 12 m of the highest hill, or 20 s from reaching that height) |
| soi_exit / soi_enter | "About to leave this world's pull. Hold on." / "About to arrive somewhere new. Hold on." (the event is under 1.5 s away) |
| destroyed | "There is nothing left to hurry." |
| range | "Time will not go any faster than that." |
| motor | "Something else is still pushing. Let it finish first." (an escape motor or a leak) |

Rails warp drops back to 1x by itself, with a toast, on reaching the air,
coming near the ground of an airless world (20 s before the path gets there,
time to brake), changing sphere of influence, or opening the throttle. A
landed vessel may warp: it rides along with its world. Warp counts toward goal
times and spends story clocks, because warp is a way of being quick.

The warp keys are on the key strip, which folds away 20 s after liftoff. So
in free flight, with the key hints on, a long safe coast (8 s at 1x with the
engine off, in orbit or with a moon met ahead) says once a flight that time
can be hurried (`strings.COAST_HINT`; section 3.4, DECISIONS entry 78).

### 5.10 The camera

One continuous camera (`game/scenes/flight_camera.py`): close on the pad, it
pulls back with altitude until the whole world is on screen from orbit; the
wheel multiplies that framing; the focus slides from the vessel to the centre
of its world and then to the parent as the view widens. Near the ground "up" is
local, so the ground is always down for launches and landings; higher up it is
fixed so orbits read as circles. A change of sphere of influence is eased
(`CAM_SOI_EASE_RATE`, 2 per second) rather than cut.

### 5.11 Landing and tipping

- **touchdown**: the first contact after at least 0.25 s in the air. It is
  **safe** when nothing broke, the speed along the ground's normal is at most
  `SAFE_LANDING_SPEED` (6 m/s) with legs or `SAFE_LANDING_SPEED_NO_LEGS` (2.5
  m/s) without, the sideways speed at most 1.5 m/s and the tilt at most 20
  degrees. An unsafe touchdown where nothing broke: "Oof. That was a firm one."
- **landed**: after 0.4 s nearly motionless with the centre of mass over its
  support, the vessel is pinned: "Down safe on the Moon.", "Back on the pad, safe
  and sound." or "Down on the Moon, more or less sideways." A pinned vessel does not move
  until thrust beats its weight.
- **tipped over**: leaning more than 55 degrees from the ground normal while
  touching: "Over she goes. Steer to wiggle upright." Tipping is survivable. A
  landed craft lying down is let loose while the player steers, so the gyro can
  roll it back onto its legs (this works on the low-gravity moons, not on Earth).

### 5.12 Damage and crashing

Decided per part corner as it meets the ground, with
`impact = hypot(normal speed, 0.35 * sideways speed)` (`game/sim/contact.py`):

- above a part's `impact_tolerance` the part breaks ("The Fin has left us.", or
  "3 parts have left us. We press on."). It soaks up half its tolerance in speed
  (`SIM_CRUMPLE_ABSORB`), so damage climbs from the bottom up and the pod, at 12
  m/s, is the toughest part. Whatever is no longer attached to the pod falls off.
- above `CRASH_SPEED` (22 m/s) the whole vessel goes at once.
- losing the pod is a crash. So is sinking into a world with no ground (Jupiter,
  "No ground on Jupiter, only weather. The flame blew out.") or touching the
  star ("Too close to the Sun. Much too close."), and a stack breaking up after
  an injected leak (cause `breakup`, "It came apart in a puff of smoke. The
  flame blew out."; only story flights inject leaks, and they mute the crash
  toast, section 11.3).

Measured on Earth, dropping upright (from [docs/PHYSICS.md](../PHYSICS.md)
section 7): the Starter (no legs) loses its fins at 4 m/s and its engine at 5;
the Hopper (legs) is fine to 6 m/s; at 10 to 14 m/s both keep only the pod; at
16 to 20 m/s everything goes, pod last; 25 m/s is an instant crash.

A crash blows the flame out, slows the world to `SLOW_MO_SCALE` (0.25) for
`REPORT_SLOWMO_SECONDS` (1.3 s) and brings up the card. Debris that lands below
8 m/s stays where it fell; at most 24 pieces are kept.

### 5.13 Strike a match, or go back to the workshop

`R` puts the same design back on the pad at once (`FlightScene.restart`): full
tanks, the flame relit with a match-strike, the record restarted. The logbook
keeps what the abandoned flight achieved. `B` returns to the workshop with the
rocket as it was launched (not what is left of it).

---

## 6. The hook: the lantern, the candle and the waking worlds

Both halves live in `game/content/` and have switches in `game/config.py`
(`HOOK_LANTERN`, `HOOK_AWAKEN`).

### 6.1 The lantern flame (`game/content/lantern.py`)

A cloud of screen-space particles drawn inside the jar (part No. 1 of the HUD
strip). It has no face. It shows three things:

| It shows | How |
|---|---|
| the push on the rocket | pressed flat by a hard burn (`LANTERN_SQUASH`); leans away from sideways acceleration, up to 1.15 rad |
| free fall | about a second after the push stops (felt acceleration below 0.03 of home gravity) it stands up and rounds into a calm blue sphere, as real flames do in microgravity |
| danger | shrinks (to half at full danger), whitens and flickers, on the worst of three worries (`danger_score`): falling faster than the engines can still brake for, the running stage nearly dry (weighted lower, and lower again in a stable orbit), or spinning faster than 1.2 to 4 rad/s |

A crash blows it out with a puff of smoke (`snuff`); `R` relights it with a few
sparks (`relight`). Standing on the ground there is nothing to fear.

### 6.2 The candle (Be Fast)

The flame stands on a candle whose wax burns down with the clock; the flame
sits on the wick and shrinks with it (`wick_fraction`, `flame_scale`):

| Mode | Candle left |
|---|---|
| free flight, timed | `candle_for_par`: full at liftoff, burning down evenly to an ember (`CANDLE_EMBER` = 0.08) after two pars, and never out |
| story mode | `candle_for_countdown`: the share of the story clock left, out at 00:00 |
| untimed (a preset that starts away from the pad, `FLIGHT_CLOCK` off) | no candle: the plain flame |

### 6.3 Waking worlds (`game/content/discoveries.py`)

In the home system every world except Earth and the Sun starts dormant
(`visual.awaken` = 0.15: dim, grey, unlit). The rule: **any landing that comes
to rest wakes the world it is on** (the sim's `landed` event), upright or
lying down, whole or short of a few parts. A crash does not.

When a world wakes, over `AWAKEN_SECONDS` (4.5 s) its colour floods in, its
atmosphere glows and lights come on on its night side; a rising arpeggio plays;
a burst rises from the landing site; the big title reads "THE MOON is awake";
and two toasts say the world's own line and the count ("1 of 6 worlds awake."):

| World | Line (`strings.AWAKEN`) |
|---|---|
| Mercury | "Mercury wakes, warm right through. The embers remember." |
| the Moon | "The Moon stirs. Dust glitters where you landed." |
| Mars | "Mars wakes. The red dust remembers rain." |
| Jupiter | "Jupiter turns to look. Its bands begin to glow." |
| Io | "Io wakes with a sulphur sneeze." |
| Europa | "Europa wakes. Light runs through the ice." |

Jupiter cannot be landed on (it is a gas giant), so it wakes 1.6 s after one
of its moons, Io or Europa, does (`AWAKEN_ECHO_DELAY`). Six worlds can wake;
all six gives
"Every world is awake. The whole sky is lit." Woken worlds are saved at once
and stay awake across flights and boots. Red Dust's system never sleeps
(`SystemDef.dormant` is False). Story flights fly in a sandbox session that
starts with a copy of the awake list and is never saved, so nothing a story
flight does changes which worlds are awake in free flight.

---

## 7. Be Fast in free flight: goals, pars, tiers and bests

Free flight times every flight against a goal (`game/content/goals.py`;
switch `config.FLIGHT_CLOCK`).

### 7.1 The goals

| Id | Name on screen | What counts | Par | Tier 2 ("Nippy") | Tier 3 ("Like a shot") |
|---|---|---|---|---|---|
| `orbit` | Round Earth | the first `orbit_reached` around Earth | 1:00 | 0:40 | 0:25 |
| `home` | Home again | above the air, then come to rest upright on Earth within 100 m of the pad (`GOAL_HOME_RADIUS_M`) | 1:00 | 0:40 | 0:30 |
| `land_moon` | Land on the Moon | come to rest upright on the Moon | 20:00 | 15:00 | 12:00 |
| `wake` | Wake a world | a world wakes; timed against the nearest sleeping world it could be (the Moon's or Mars's times) | as that world | | |
| `land_mars` | Land on Mars | come to rest upright on Mars | 12:00:00 | 9:00:00 | 8:00:00 |

Times are `tuning.GOAL_TIMES` (seconds). A goal's time is **sim seconds from
the liftoff off the home pad**, so time warp counts: the long pars (the
Moon's, Mars's) read long on the decal but take far less real time at the
top warp. The pars were measured with
the sim's autopilots (the comment above `GOAL_TIMES` gives the runs; Land on
Mars with the interplanetary autopilot, `game/sim/interplanetary.py`, when
the worlds took real names on 2026-11-28). Mars's first transfer window opens
about 20 minutes on the clock into a new flight, and time warp works on the
pad, where the clock has not started. `wake` is offered only while the Moon
or Mars is still asleep. Old saves that name `land_nib` read it as
`land_moon`; a best for `land_corra` is dropped (`logbook.LEGACY_GOALS`).

### 7.2 Which goal is timed

The active goal is the one chosen on the workshop sheet (`G` or its arrows,
kept in `session.goal_id` and saved), if it is still possible; otherwise the
first goal in the table never done; otherwise the first. Every goal met on a
flight is timed as a **split** and can set its own best; the active goal is the
one the clock, the par and the candle are about. The clock starts at the
liftoff off the home pad only: a preset that starts in orbit or on a moon is
not timed.

### 7.3 Tiers, toasts and bests

| Tier | Name (`GOAL_TIER_NAMES`) | When |
|---|---|---|
| 0 | Over par | met, slower than par |
| 1 | In time | at or under par |
| 2 | Nippy | at or under the tier 2 mark |
| 3 | Like a shot | at or under the tier 3 mark |

Meeting the active goal: "Round Earth in 00:37. Nippy!" (or "... Par is 01:00,
but you got there."). Another goal met on the way: "On the way: Land on the
Moon in 11:40."; two in the same moment share one line ("On the way: Land on
the Moon and wake a world in 01:42.", `strings.GOAL_SPLITS`). A new best that
beats an earlier one: "A new best for Round Earth!"

At the first liftoff of a timed free flight whose goal has no best yet, the
"Liftoff." toast also says the goal and its par ("The goal: Get into orbit
round Earth." then "Par 01:00.", `strings.GOAL_LIFTOFF`, `GOAL_LIFTOFF_PAR`).
3 s after the active goal is met, `strings.GOAL_NEXT` names the goal the next
flight will time, unless the player picked one in the workshop
(`game/scenes/flight_goals.py`; DECISIONS entry 80).
Bests are kept per goal in `session.records` (`Records` in
`game/content/logbook.py`) and saved; a new best must beat the old one by more
than `GOAL_BEST_MARGIN` (0.05 s). The first time always counts as a best.

Meeting a goal earns a **speed epithet** on the card (`GOAL_EPITHETS`): for
orbit "the Punctual", "the Whistle-Stop", "the Greased Lightning" for tiers 1
to 3; over par, "the Scenic Route". The clock stops when the active goal is met
or the flight ends (a crash, or adrift).

---

## 8. The flight report

`game/content/report.py` decides; `game/scenes/flight_report.py` paces it;
`game/ui/report.py` draws it. Switch: `config.FLIGHT_REPORT` (off: toasts
only, the logbook is still kept).

### 8.1 When a card comes

| Ending | Pacing |
|---|---|
| crash | 1.3 s of slow motion, then the card |
| landed, after a real flight (at least 4 s aloft, and either 8 m high or away from home) | 2.2 s to enjoy it, 6.2 s if the landing woke a world; then the card as a celebration. Shorter hops get only a toast |
| adrift | 5 s (`REPORT_ADRIFT_SECONDS`) of "nothing left to do" round the home world, engine silent: escaping on dry tanks with no stage left (unless about to arrive at a moon), escaping after cutting the engine without ever reaching orbit (unless the path meets a moon), or a dry lob still climbing whose high point is more than 60 s away |

The card ignores keys for its first 0.35 s so a held key cannot dismiss it
unseen. Reaching orbit has no card of its own: a toast and a chime, and its
"first" shows on the next card.

### 8.2 The probable cause

A crash is judged on telemetry from the moment before the first knock (a
crash is often a second-long cascade, and by its end every rocket looks out of
fuel). The rules are checked in order; the first that fits wins
(`CRASH_RULES`). Each has two phrasings that alternate by flight number, a
real hint and an epithet (`strings.REPORT_CRASH`):

| # | Rule | Fits when | Epithet |
|---|---|---|---|
| 1 | `star` | flew into the star | the Sun-Kissed |
| 2 | `gas` | sank into a world with no ground | the Cloud Diver |
| 3 | `staged_away` | let go of a stage that still had fuel and was left with no engine | the Generous |
| 4 | `tumble` | spinning faster than 2.5 rad/s while airborne | the Dizzy |
| 5 | `powered_dive` | engine lit with the nose more than 100 degrees from up for half the last 2 s | the Determined |
| 6 | `pad_return` | lifted off from home, came down under 8 s or 40 m, fuel not out | the Homesick |
| 7 | `sideways` | touched down leaning more than 35 degrees at 15 m/s or less | the Reclining |
| 8 | `unstaged` | ran dry with a full stage still attached | the Overpacked |
| 9 | `dry` | ran out of fuel | the Briefly Airborne |
| 10 | `skid` | at least 6 m/s sideways and 1.5 times the downward speed | the Skipping Stone |
| 11 | `late_burn` | any braking in the last 2 s, not enough | the Nearly Gentle |
| 12 | `fell_back` | home, above the air, never in orbit, fuel left | the Boomerang |
| 13 | `no_brakes` | fuel and an engine, never braked | the Punctual |
| - | `unknown` | none of the above | the Undaunted |

An adrift card uses rule `adrift` ("the Far-Flung"). A landing uses
`LANDED_RULES`, in order: `landed_tipped` (on its side, "the Sideways"),
`landed_rough` (lost parts, "the Slightly Shorter"), `woke_world` (woke it, "the
Lamplighter"), `landed_far` (another world, "the Far-Travelled"),
`home_from_orbit` (in orbit and home, "the Merry-Go-Round"), `home_from_space`
(above the air and home, never in orbit, "the Homecoming"), `hop` (a short
safe flight, "the Careful"). Thresholds are in `game/content/tuning.py`; words
in `strings.py`.

### 8.3 The stamp

| Stamp | When |
|---|---|
| TEXTBOOK | landed upright with no part lost |
| CLOSE ENOUGH | landed, but lying down or short of parts |
| PROGRESS | not landed, but the flight earned at least one first |
| GOOD TRY | not landed, nothing new |

### 8.4 Firsts and the logbook

`Logbook.claim` (`game/content/logbook.py`) returns each first only once,
ever: First liftoff, First time above the air, First orbit, First visit to
{world}, First landing in one piece (at home), First landing on {world}, and a
new height record ("New height record: 412 m") when it beats the old by more
than 5 m and is at least 20 m, from the second flight on. The card shows the
last four. The logbook also counts flights (the card's "No. 007").

---

## 9. Names and marks

Rockets are named, never typed: a gentle adjective and a humble noun from
`strings.NAME_ADJECTIVES` and `NAME_NOUNS` (24 each), plus a mark in Roman
numerals ("Patient Kettle Mk II"; `game/content/names.py` `NameTag`).

| Event | Name |
|---|---|
| Tab, or the die button | new words, the mark kept |
| a starter loaded, or CLEAR | new words, back to Mk I |
| the first edit after the design has flown | the mark goes up by one ("Changed since it last flew. Now Patient Kettle Mk II.") |

Scripted runs seed the generator, so their name repeats (the review captures
show "Tidy Button Mk I").

---

## 10. The worlds

Two solar systems, each a data table in `game/sim/system_gen.py`; everything
else is derived from it. Printed by `.venv/bin/python tools/sim_report.py`
(seed 7).

### 10.1 The Solar System (free flight, Frost Morning and Round Before Tea)

A pocket-sized Solar System, system id `sol` (`SYSTEM`): the worlds keep their
real order and rough sizes, not their real distances.

| World | Kind | Around | Radius m | Gravity m/s^2 | Orbit radius m | Year / month | Air top m | Low orbit | Escape m/s | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| the Sun | star | - | 6000 | 40 | - | - | 2500 (corona) | - | 692.8 | touching it is a crash |
| Mercury | lava | the Sun | 400 | 3.6 | 180,000 | 3.5 h | none | 48 m, 35.9 m/s, 79 s | 53.7 | dormant; craters within 8 m |
| **Earth** (home) | terra | the Sun | 1000 | 9.0 | 400,000 | 11.6 h | 140 | 196 m, 86.7 m/s, 87 s | 134.2 | the pad; hills within 10 m |
| the Moon | moon | Earth | 260 | 1.8 | 14,000 | 57.8 min | none | 33 m, 20.4 m/s, 90 s | 30.6 | dormant; craters |
| Mars | mars | the Sun | 540 | 3.4 | 610,000 | 21.9 h | 60 (a tenth of Earth's air) | 84 m, 39.9 m/s, 98 s | 60.6 | dormant; craters within 10 m |
| Jupiter | jupiter | the Sun | 4000 | 12.0 | 1,400,000 | 76.2 h | 600 | 840 m, 199.2 m/s, 2.5 min | 309.8 | no ground: sinking in is a crash; wakes when Io or Europa does |
| Io | desert | Jupiter | 150 | 1.0 | 40,000 | 60.5 min | none | 35 m, 11.0 m/s, 106 s | 17.3 | dormant; sulphur plains, hills within 6 m |
| Europa | ice | Jupiter | 170 | 1.2 | 64,000 | 2.0 h | none | 34 m, 13.0 m/s, 98 s | 20.2 | dormant; cracked ice, ridges within 5 m |

From a 196 m orbit of Earth, a Hohmann transfer to the Moon costs 31.0 m/s
and takes 11.6 minutes (0.7 s of real time at 1000x); to Mercury 36.6 m/s and
3.6 hours; to Mars 36.1 m/s and 8.3 hours (about half a minute at 1000x); to
Jupiter 36.8 m/s and 19.6 hours. The launch pad sits at the top of Earth
(`PAD_ANGLE` = pi/2), 3 m above the base radius, level for 28 m either side
and blended into the hills over the next 70 m. Bodies do not spin, so the
time of day at the pad is Earth's place in its 11.6-hour year: a new free
flight always starts at sim time 0, in daylight.

The worlds had invented names until 2026-11-28: Auren (now the Sun), Kiln
(Mercury), Tarn (Earth), Nib (the Moon), Corra (gone: Tarn's second, icy
moon), Gloam (Jupiter) and Mote (Io); Mars and Europa are new. Earth and the
Moon kept Tarn's and Nib's rows, ground and numbers, so every story and goal
timing held. Old ids still resolve (`system_gen.LEGACY_IDS`; the old system
name `tarn` builds `sol`), and old saves migrate.

### 10.2 Red Dust's system (Red Dust only)

| World | Kind | Around | Radius m | Gravity m/s^2 | Orbit radius m | Air top m | Low orbit | Notes |
|---|---|---|---|---|---|---|---|---|
| the Sun | star | - | 6000 | 40 | - | 2500 | - | |
| Earth | terra | Sun | 1000 | 9.0 | 330,000 | 140 | 196 m | far away; a voice on the radio |
| **Mars** (home) | mars | Sun | 1200 | 3.0 | 500,000 | 90 (air a tenth of Earth's at the ground) | 144 m, 56.7 m/s, 2.5 min | the base at the top (`MARS_BASE_ANGLE` = pi/2, 2 m up); craters within 12 m |
| Phobos | moon | Mars | 40 | 0.3 | 3,400 | none | 31 m | |
| Deimos | moon | Mars | 25 | 0.2 | 8,400 | none | 31 m | |

Mars is sized so that, with the Second Wind lander, the landing from low orbit
and the climb back each take about a minute.

### 10.3 Times of day

Named times are `config.SIM_TIME_OF_DAY`, the sun's elevation at the pad:
night -45 degrees, dawn 3 degrees (rising), day 62, afternoon 32 (setting).
`game.sim.clock.start_time(system, name)` finds the sim time that gives it;
story flights and backdrops start their worlds there.

---

## 11. Story mode, as the player meets it

The engine lives in `game/content/story/` (pure: no pygame); the scenes that
play it are `game/scenes/story.py` (dialogue and the card),
`game/scenes/story_flow.py` (the run across scenes) and
`game/scenes/story_director.py` with `story_overlay.py` (flights). Switch:
`config.STORY_MODE`; the tutorial's kit 0 also needs `config.TUTORIAL`.

### 11.1 Beats, the clock and the run-time rule

A story is a list of **beats** (`Beat` in `story/model.py`), each a `scene`
(a knot of the `.story` script), a `flight` (a `Quest` with objectives) or the
`card`. Every story has a **clock** (`story/clock.py`):

| | Frost Morning | Red Dust | Warm Ground | Round Before Tea |
|---|---|---|---|---|
| Label | DAWN IN (DAWN once out) | STORM IN (STORM once out) | ERUPTION IN (ERUPTION once out) | TEA IN (TEA once out) |
| Length (`tuning.CLOCK_S`) | 150 s (02:30) | 225 s (03:45) | 180 s (03:00) | 210 s (03:30) |
| Warning (yellow) at | 60 s left | 60 s left | 60 s left | 60 s left |
| Danger (hot red) at | 30 s left | 30 s left | 30 s left | 30 s left |
| Spent by a scene (`@spend`) | the records room, 30 s | the walk, 45 s twice | Fenn's case 40 s, the long way round 30 s | never |
| Stops when | the meeting (or `too_late`) ends | the climb to orbit ends, or an ending plays | the climb to orbit ends, or an ending plays | the flight home ends, or an ending plays |
| Running out means | `too_late` instead of the meeting (from the cold soak or the records); a clock already out when the meeting begins (as from a save) makes the kettle boil at the next choice (`Beat.out_knot`), and Sconce decides with what has been shown | `ending_snug` (before landing, at boarding, on the climb); `ending_apart` once down far away (the far scene, the hop, the walk) | `ending_sheltered` before the crew are aboard; on the climb nothing (Marmalade erupts below, and the climb goes on) | `ending_tea` (from any beat; a flight is ended) |

**Only flights spend the clock** (since Stage 3, [DECISIONS.md](../DECISIONS.md)
entry 48). While people talk (a story scene, the hold after a flight) it
holds, and so it does while a failed flight's hint card is up (entry 82);
its decal shows the time left. The one exception is a scene's
`@spend SECONDS`, a game command for time that passes in the story (a
search, a walk, a detour): it takes that much off the clock at once and a
note says what went ("STORM IN -00:45", `text.CLOCK_SPENT`); a script can
then ask `@if clock_out -> knot`. A flight spends it in **sim
seconds**, so time warp spends it faster, except a flight with
`Flight.warp_spends_clock` False, which spends real seconds: both of Round
Before Tea's flights, so its lesson in faster time does not burn the tea. It
never runs backwards and stops at 00:00. The decal is put away once an ending plays and stays away
through the credits and the card (`StoryScene._shows_clock`). The run's **elapsed time** (shown on the card) counts every
second, scenes and flights, until the card, even after the clock stops
(`StoryState.pass_time` counts a scene's seconds without spending the clock).

The rule from [DECISIONS.md](../DECISIONS.md) entry 33: every story, played
start to finish by someone new to it, takes at most 4 to 5 minutes
(`tuning.RUN_TIME_MAX_S` = 300 s). The planned run times are 4:30 for Frost
Morning, 4:00 for Red Dust and Warm Ground and 3:00 for Round Before Tea (`RUN_TIME_S`), and each beat has a reading
budget (`BEAT_BUDGET_S`) the script lint enforces; every route through the
beats, played the intended way, fits in 300 s by its budgets
(`tests/test_story_stories.py`). The stories grow by routes, not by length
([DECISIONS.md](../DECISIONS.md) entry 64). "Running out of time
changes the ending, never ends the game": there is always a second-best ending
and nobody dies on screen. Since 2026-11-30 three endings lose a crew, each
reached only by a routed failure (below) and told afterwards
([DECISIONS.md](../DECISIONS.md) entry 63).

### 11.2 How a run moves (`story/flow.py`)

Each beat finishes with an outcome (`flow.OUTCOMES`): `done`, `failed` (a
flight: play it again, unless a route takes it; the clock holds while the
hint card is up),
`skipped` (a skippable flight left unfinished, with no rewards),
`interrupted` (the clock ran out during a flight that the clock cuts short)
or `off_target` (a flight with `Beat.on_off_target` came to rest softly away
from its landing site). Then, in this order:

1. If the clock is out and the beat has an `on_out`, go there.
2. A failed flight goes where its route says (`Beat.on_fail`: the n-th
   failure for that reason in this run, counted by `flow.fail` in
   `StoryState.failures`), or is played again.
3. A far landing goes to `on_off_target`.
4. The beat's branch conditions are checked on the run's variables.
5. Otherwise its `next`.

A **routed failure** is never shown: the director gives no hint card and no
retry, clears the radio's lines (the radio knot still runs, so its `@add`
counts), drops time warp to 1x and leaves the flight after `ROUTED_HOLD_S`
(0.3 s). The ending that follows tells it afterwards; if it is one of
`Story.lost_endings`, the music plays the failure track, *Drift Toward
Stillness*, from there to the end of the run (`game/music.py`).

Leaving a beat applies it: a flight that succeeded adds its rewards and
completes its quest; an ending scene records its ending; a `stops_clock` beat
stops the clock. The run is saved after every beat; Esc mid-beat saves it too,
and a resumed run starts its beat again from the top.

### 11.3 Story flights (`story_director.py`)

- **The rocket is ready-made** and starts where the quest says (on the pad, in
  a low orbit, or standing where the last flight landed), at the story's time
  of day. No workshop, and `B` does nothing.
- **Objectives** tick in order. Most tick on a sim event or a situation
  (above the air, in orbit, landed at a place, the parachute open, the tower
  fired, the liftoff). The tutorial's teaching steps tick on the world's
  state instead (`story/steps.py`): `lean` (after liftoff, the nose
  `Objective.angle` degrees off straight up), `steering` (the steering help
  on `Objective.sas`, and for PROGRADE or RETRO the nose come round to it),
  `engine_off` (flying with the engine cut and the high point
  `HIGH_POINT_CLEAR_M`, 100 m, above the air; on Io, HIGH 40,
  `ENGINE_OFF_HIGH_BY_WORLD`), `throttle` (the throttle at least
  `Objective.throttle`: Warm Ground's "W to 25%"), `cut` (the engine cut,
  wherever the high point is), `warp` (time sped up, or the top reached
  without it), `map` (the map open, a flag the director passes in),
  `deorbit` (the low point dipped into the air) and `ease` (under the open
  canopy below 40 m, the throttle at 20 %). A parachute step also ticks
  when a canopy is already open. A failure reason from the flight's
  `fail_on` list ends the attempt: `crashed`, `part_lost` (a kept part is
  gone), `off_target` (came to rest away from every landing place),
  `too_fast` (touched down faster than the objective allows, even before its
  turn), `landed_early` (came to rest at the landing place, gently, before
  the steps before it were done), `missed` (an objective's deadline passed),
  `adrift` (leaving the world, or in orbit with a dry tank; the tutorial's
  and Warm Ground's flights use it).
- **The hint card** comes 1 s after a failure with a kind line from
  `story/text.py` `FAIL_HINTS` (or the quest's own line in
  `QUEST_FAIL_HINTS`: Red Dust's lost engine; a `"<reason>:<step>"` line
  when that step was in hand, as the tutorial's are; on Warm Ground's climb a
  tank run dry short of orbit has its own, `"dry:<step>"`,
  `story_climb.DRY_HINT`). When it comes up the toasts are
  cleared. `R`, Space or Enter fly it again (a new
  attempt: the rocket back at its start, with the flight's own fuel
  (`Flight.fuel`); the clock held while the card was up, DECISIONS entry
  82). A skippable flight also offers
  `G`, "Go on without it". A flight the crew can fly instead
  (`Flight.hand_over`, Warm Ground's climb) offers `G` with its own words
  once `Flight.hand_over_after` attempts have failed ("Let Hale fly it",
  `text.HAND_OVER_LABELS`; section 11.7). A missed abort, or a landing
  site gone by in orbit with no burn (`passed`, Warm Ground's and Red
  Dust's descents; DECISIONS entry 83), retries by itself after 3.5 s
  (`story_director.AUTO_RETRY_REASONS`).
- **The steering help** can start already set (`START_STEERING`: Red Dust's
  descent on retrograde, its climb on hold). Coming to rest, a steering help
  that follows the path (prograde, retrograde) becomes hold
  (`GROUND_STEERING`), so a hop never flips the rocket nose-down; in the
  tutorial's flight home it becomes hold as the canopy opens
  (`CHUTE_STEERING`), so a touch of throttle cannot flip it either. On
  Warm Ground's climb it turns to PROGRADE by itself as the `X` ticks, and
  to UP if the lander then falls back with no thrust or a dry tank's card
  comes up (`story_climb.py`, section 11.7).
- **A kept landing.** The climb home starts where the descent came to rest
  (on Warm Ground, at the camp instead if it rested on Marmalade's cone:
  `eruption.on_her`, section 11.7), refitted as `R` would start it: the engine off, the tanks at the flight's
  fill (`Flight.fuel`) and the steering help from `START_STEERING`
  (`StoryDirector.refit`).
- **The SPACE call-out** of free flight's opening shows in a story only
  where lighting the engine is the next step
  (`StoryDirector.wants_opening_hint`): not from orbit, not in the climb after
  a landing, never while the crew fly, and not while the step in hand shows
  its own call-out (`Objective.callout`, `StoryDirector.own_callout`), so
  there is one call-out at a time.
- **A stalled step** brings a helper line: a trigger on `stalled:<id>` plays
  its radio knot once that step has had its key due, and not pressed, for
  `delay` real seconds (time warp does not set it off, and neither does
  waiting for a nose to come round or a chute to open: `steps.key_due`).
- **Faster time stops itself** just before the high point in the tutorial's
  climb and Warm Ground's (`WARP_TO_HIGH_POINT`, 2 sim seconds before it,
  `HIGH_POINT_SLOW_S`), and whenever the engine is lit, so every burn is
  made at normal speed.
- **Radio** knots play into the radio strip without pausing, triggered by
  moments (`Trigger` in `story/quests.py`): a sim event, an objective ticked or
  missed, landing off target or too fast, the predicted low point first dipping
  into the ground or air (`deorbit`), coming near a site, the clock's warning,
  danger or out (each once per run), a delay after the start or liftoff, or a
  step stalled (above). A
  newer line cuts the one on screen short; when a step with its own
  call-out ticks, its next line replaces the strip at once.
- **Crewed launches**: a flight the crew fly counts down from `T-5`
  (`COUNTDOWN_S`) and then the sim's gravity-turn autopilot flies it. When the
  flight is marked `autopilot` (Frost Morning's afternoon launch) the player
  only watches: pilot keys and `R` are swallowed. Frost Morning's dawn launch is
  crewed too: pilot keys are swallowed during the countdown, and after liftoff
  they get through (and take over from the autopilot).
- **The clock decal** shows the story countdown; once the story clock has
  stopped, a crewed launch shows `T-` before liftoff and `T+` after it (hot red
  while the abort window is open).
- Story flights fly in a **sandbox session** (`StoryFlow._sandbox`): free
  flight's logbook, rocket, name, worlds and bests never see them. Free
  flight's own key hints are off in story flights; call-outs teach the key the
  step needs. Free flight's narrating toasts ("Liftoff.", crash lines,
  "Parachute open.", "Escape tower! Pulling clear.") are silent in story
  flights: every flight toast goes through `flight_effects.say`, which asks
  `StoryDirector.allows_toast`. Only the topics in `STORY_TOASTS` get through:
  `steering` (the `T` mode), `stage_none`, `chute_armed`, `chute_torn`,
  `chute_none`, `escape_none`, `warp`, `fuel` and `escaping`, and only during
  the countdown or while flying, never while the hint card is up or the
  flight is over. Messages from the App (the Esc note, "screenshot saved")
  are not filtered. The radio, the objectives and the hint card tell the
  story.

### 11.4 Story scenes

A scene knot plays line by line: a speaker's line types out at about 45
characters a second (faster or slower with the voice and mood), with a murmur.
`@backdrop` sets the place and time of day, `@title` stamps a title card,
`@demo` plays a small animation (the seal squeezed, the seal in a cup of
meltwater, the crew running to the lander), `@show` puts an evidence item on
the board, `@evidence add` records one. Choices are numbered; `@if` conditions
hide choices that do not apply. The format is in
[game/content/story/README.md](../../game/content/story/README.md).

### 11.5 Records across runs (`story/records.py`)

For each story: finished runs, every ending reached (in the order first
reached), the last ending, the best time overall and the best time per ending.
The picker shows the best ending reached and the best time to it; the card
shows this time, the best time to the ending reached, and NEW BEST only on
the story's best ending (its first in `Story.endings`). The run in progress, if any, is kept as `current` so the
picker can resume it.

### 11.6 Round Before Tea, the tutorial, beat by beat

`game/content/story/stories/round_before_tea.py`, its script
`scripts/round_before_tea.story`; the plan and the numbers are in
[docs/STORY.md](../STORY.md#story-3-round-before-tea-the-tutorial-about-3-minutes).
It is kit 0 on the lid and on the picker (section 2.3), and the story
`listing()` leaves it out while `config.TUTORIAL` is off; `--story
round_before_tea` and `start_story` still start it.

**Synopsis.** One ordinary morning on Earth, some while before the Long
Lantern flies, the kettle goes on in the booster shop. Tallow, the old seal
engineer, sends the apprentice (you) on a first flight: once round Earth and
home before the tea is poured. He is on the radio, one key at a time; Gauge,
the weather keeper, reads out the numbers. The rocket is the Teaspoon
(`first_flight` in `game/sim/missions.py`): legs, a Wick engine, a short
tank, two fins, a pod and a parachute, thrust to weight 1.29.

| Beat | Kind | What happens |
|---|---|---|
| `morning` | scene | The pad by day (`@backdrop pad day`). The narrator: "One ordinary morning on Earth. In the booster shop, the kettle goes on." Tallow sets the job ("Your first flight. Once round Earth and home before the tea is poured."); Gauge: "Tea in three and a half minutes. I timed the kettle. Twice."; Tallow says why 140 matters ("Earth's air ends at 140 metres. Above it, nothing slows you.") and "I'll be on the radio, one key at a time." First choice: "I'm ready." or "What if I crash?" ("Then it's a puff of smoke. R strikes a match, and up you go." and "Mine came down in the duck pond. The ducks were very understanding."). Then **Gauge's dare**: "By my chart, you could go round twice and still be home for tea." **Just once round.** (Tallow: "Once is plenty.") or **Twice round. Why not?** (`@set twice`; Gauge: "Splendid. I'll count you round."). TEA IN 03:30 is set; it runs once the rocket flies |
| `up` | flight | Quest `first_up`, *Up and Round*, from Earth's pad by day. Then `home`, or `second_round` with the dare (`Beat.branch` on `twice`) |
| `second_round` | flight | The dare only. Quest `second_round`, *Round Again*: from the home flight's 280 m orbit with its fill, one step, a lap (`lap`: a full turn round Earth, counted the way the rocket goes, so it works at any warp; plate "Once more round", no key). Tallow: "Round again, then. She goes round by herself." Gauge: "The full stop key for faster time. The tea won't wait." Halfway (48 sim s, `TEA_LAP_HALF_S`): "Halfway round. I'm counting. So is the kettle." Done: "And that's two. I've written it down." Real seconds on the clock; a crash, a landing or drifting off retries with its own hint card |
| `home` | flight | Quest `first_home`, *Down for Tea*, from a 280 m orbit with the tank 30 % full; its first radio line hands over ("Round once. Now home. T until it says RETRO, for braking.", or "Twice round. Now home. ..." after the dare). Then `ending_home`, or `ending_twice` with the dare |
| `ending_twice` | scene | The dare done. Gauge pins up a new chart: "Twice round, and home before the pot. Exactly as my chart said." Tallow: "Showing off, on a first flight. Very good showing off, mind." and "Quick is good. Quick and careful is better. That was both." **Twice Round** |
| `ending_home` | scene | Back in the shop, Tallow pours the tea: "Once round and home again. That's a proper first flight." Gauge has a chart for the tea's colour; Tallow: "Drier than my first, too. The ducks still talk about it." and, looking ahead to Frost Morning, "There's a big launch coming. We'll want steady flyers." **Home for Tea** |
| `ending_tea` | scene | The tea came first; one cup waits on the side. Tallow: "Come in and have a cup. We'll finish after." and "Nobody flies well on an empty cup." After the dare Gauge owns it ("My chart was a little hopeful.") and Tallow says twice round can wait (`tea_dare`). **Tea First** |
| `card` | card | The ending, the time, the best (NEW BEST only for Twice Round, the story's best ending) |

**Up and Round** has six steps, each ticked on the real event or state and
each with its own call-out, which shows its key only when pressing it now is
right: `Space` (the liftoff); `A` or `D` until the nose is 25 degrees over;
`X` once HIGH passes 240 m (until then the plate says "Wait for HIGH 240");
`T` until PROGRADE (the box ticks once the nose has come round); `.` for
faster time, which drops back to normal 2 sim seconds before the high point
and whenever the engine is lit (reaching the top without it ticks the box
too); `Z` at the top (its key shows 2 s before it; until then "Coast to the
top") until the orbit closes. A crash fails it, and so do coming back down
(`off_target`: an early `X` lands the Teaspoon on the pad with the lean
already ticked) and leaving Earth's pull (`adrift`: no lean, or `Z` long
before the top). The hint card is worded for the step in hand.

**Down for Tea** has six: `T` until RETRO (two presses from HOLD; the box
ticks once the nose has come round); `Z` until the line dips into the air;
`X`; `C` (the canopy opens, and the steering help goes to HOLD by itself);
below 40 m, `W` until the box ticks at 20 % throttle (the chute alone comes
down at 6 to 7 m/s, over the legs' 6); land anywhere on Earth slower than 6
m/s (the plate asks for `S` if it climbs, `W` if it falls too fast without
the touch on). A crash, a landing over 6 m/s (`too_fast`, whose hint says W
below 40 metres), a gentle landing before the steps before it
(`landed_early`) or a dry tank still in orbit (`adrift`) fails it.

**The radio** names the next key as each step ticks, so a line never only
reads out a plate. As the keyboard reads them:

| Moment | Line |
|---|---|
| liftoff | Tallow: "Up she goes. Hold A or D until the box ticks." |
| the lean ticks | Gauge: "Keep it burning. X when HIGH passes 240, well above the air." |
| the engine is off | Tallow: "Coasting up. Now T, until it says PROGRADE." |
| PROGRADE ticks | Tallow: "Nose on the path. The full stop key speeds up time." |
| faster time ticks | Gauge: "Time slows itself near the top. Then Z, until LOW passes 140." |
| in orbit | Tallow: "Round you go. Low point above 140 metres: that's an orbit." |
| the home flight starts | Tallow: "Round once. Now home. T until it says RETRO, for braking." |
| RETRO ticks | Tallow: "Nose round. Now Z, until the line dips." |
| the line dips | Tallow: "That's it. X, engine off." |
| the engine is off | Gauge: "C for the chute. It opens itself once you're in the air." |
| the canopy opens | Tallow: "Chute's out, and she hangs straight." Gauge: "Below 40 metres, W until the box ticks. Then let go." |
| the touch of W ticks | Gauge: "Let go of W. Under six metres a second, please." |
| down | Tallow: "Down, and gently. Just in time for the pot." |

Stage 8 added Tallow's morning line about 140 m and the "well above the air"
and "until LOW passes 140" in the climb, and checked that every radio line
stays within 72 characters with each device's words
([DECISIONS.md](../DECISIONS.md) entry 61).

A step whose key has been due, and not pressed, brings one radio line that
says how: after 13 s for `Space`, 4 s for the lean, 1.5 s for the climb's `X`
(the high point runs away fast), 3 s for its other keys and the `X` home, 8 s for the `T` and `Z` home, 6 s for `C`, 2 s for
the `W` (the `TEA_*_STALL_S` numbers). Every failure shows the hint card,
and `R`, Space or Enter fly that flight again from its start; the clock
holds while the card is up. Both flights spend the clock in real seconds. If the
tea is poured mid-flight, `radio_tea_poured` plays, the flight ends
(`Beat.interrupt`) and the run goes to `ending_tea`.

**How long it takes.** The story smoke's scripted pilot, one key a step with
a first pilot's pauses, takes 1:53 to Home for Tea (1:41 before the dare's
line and menu; 02:44 left on the clock), and 2:07 to Twice Round with the
lap at 10x; the picker plans 3:00 (`RUN_TIME_S`). A 96 s lap at 1x would make
the dare about 3:35. Nobody has flown it by hand.

### 11.7 Warm Ground, beat by beat

`game/content/story/stories/io_eruption.py` (story id `io_eruption`), its
script `scripts/io_eruption.story`; the plan and the numbers are in
[docs/STORY.md](../STORY.md#story-4-warm-ground-about-4-minutes). Kit 3 on
the picker; its music is *Seven Stars and You*.

**Synopsis.** Io, 2071, all invented but Io and Jupiter. Below your lander, a
survey camp; next door to it, a volcano that has slept for years, which Fenn
the volcanologist calls Marmalade, is waking: ERUPTION IN 03:00. Lark, the ship
in high orbit, and Hale, the calm camp chief, talk you down: a gentle burn,
never full power (on Io the Tinderbox's thrust to weight is about 24), then a
touch of `W` near the ground. At the camp two choices spend the clock: let
Fenn fetch three years of readings (40 s), and go straight up through the
ash (less fuel) or fill up and go round the plume (30 s). Then the climb with
three aboard, which Hale talks you through one step at a time; after two
misses, Hale can fly it. Up in time, with the readings or without: **Every Tremble** or
**Lifted Clear**. If she wakes before the crew are aboard, everyone shelters
in the old lava tube: **Sheltered**, the camp lost. A crash on the climb is
final: the game cuts away, and **A Light Left On** tells it afterwards from
orbit (approved by the person on 2026-11-30).

| Speaker | Who | Voice (base pitch, syllables a second) |
|---|---|---|
| YOU | the pilot; never speaks a line | 300 Hz, 11 |
| HALE | camp chief, last week of a long posting; calm, plain, kind | 160 Hz, 7.5 |
| FENN | volcanologist; loves Marmalade far too much | 255 Hz, 13.5 |
| WREN | rookie, first posting; scared and brave, notices small things, writes to Mum | 345 Hz, 11 |
| LARK | the ship in high orbit, and her keeper; on the radio, no helmet | 190 Hz, 8.5, radio |
| NARRATOR | present tense; helmets and light, never a face | silent |

| Beat | Kind | What happens |
|---|---|---|
| `call` | scene | Io from orbit (`@backdrop io_orbit day`). Lark: the volcano is waking; Hale: three of us, our ride isn't due till Thursday; Fenn: "She's called Marmalade."; Lark: "Your gauge reads nearly empty. On Io, nearly empty is plenty."; Wren: "Please, never full power. It's a very small moon."; Hale: "At 30 metres out, W to 25%. X when the touchdown mark reaches us." Then `down`, or `ending_sheltered` if the clock is out |
| `down` | flight | Quest `io_down`, *Down to the Camp*: the Tinderbox from a 40 m orbit of Io, a quarter of a lap short of the camp, steering help on retrograde. Land within 100 m of Saffron Camp under 5 m/s. The landing step's plate follows Hale's plan key by key (`game/content/story/descent.py`; DECISIONS entry 81): "Burn at 30 m out", `W` To 25%, `X` Engine off just before the mark reaches the camp, "Gently down", then `W`, `S` or `X` near the ground. The camp's domes are drawn in flight (`story_director.BASE_SITES`), and "near:camp" fires at Io's own distance (`tuning.NEAR_BY_WORLD`). Every failure (a crash, the engine knocked off, too far, too fast, drifting off) is a hint card and `R`; the camp gone by in orbit with no burn (`passed`) is a card, "Past the camp", that flies the run-in again by itself (DECISIONS entry 83). The eruption mid-flight ends it: Marmalade wakes (below), the flight holds 7 s (`radio_erupts`, or on the ground Lark's "Stay put, pilot. Engine off.", `radio_erupts_landed`) and goes to `ending_sheltered` |
| `camp` | scene | Saffron Camp (`@backdrop camp day`), Marmalade beside the domes at her stage on the clock. Fenn's case ("Three years of Marmalade, every tremble. It's in the far dome."): **Go, Fenn. Quickly.** (`@spend 40`, `case` 1) or **Leave it. We go now.** The way up: **Straight up through the ash.** (`plume` 1; with the case Hale warns "it's tight") or **Fill up. Round the plume.** (`@spend 30`). A spend that runs the clock out goes to `erupts` ("The ground jumps. Marmalade is awake."; the backdrop shakes; "Too late to lift"). The boarding demo; Hale: "All aboard. I'll talk you up, one step at a time." and "Just never bring her down hard. With us aboard, there's no second go at that." Then `up`, or `ending_sheltered` |
| `up` | flight | Quest `io_up`, *Up Before She Wakes*: from where the descent stopped (`where="last"`; at the camp instead if that was on Marmalade's cone, `eruption.on_her`), three crew aboard (`Flight.crew`), steering on hold, the throttle capped at 25 % (`Flight.max_throttle`). Five boxes, one plate at a time (below). The tank at the camp's last fuel: 12 %, or 9 % through the ash (`Loadout("plume", 1, fuel=...)`); the case adds 120 kg (`Loadout("case", 1, cargo_kg=...)`). A soft landing back, drifting off, the engine knocked off or a dry tank short of orbit retries, with a hint card for the step in hand; after two, the card offers "Let Hale fly it". A crash goes to `ending_ash` (`Beat.on_fail`). The clock running out now only makes Marmalade erupt below, quietly. Then `ending_lifted_data` with the case (`Beat.branch`), else `ending_lifted`; stops the clock |
| `ending_lifted_data` | scene | From orbit (`@backdrop marmalade afternoon`: her gold fountain dome, the lander hanging beside it): Marmalade is awake at last, fire and gold where the camp was; Fenn has every tremble in her lap; Hale's last week, all three flying home; Wren's last line by the way up ("Mum will love this bit", or "Let's not tell Mum"). **Every Tremble** |
| `ending_lifted` | scene | The same, over the same fountain, but Fenn's readings stayed under the ash: "Nobody will know what she said first." Hale: "Then we come back and listen again." **Lifted Clear** |
| `ending_sheltered` | scene | From the air (`@backdrop marmalade dawn`: her fountain from orbit), or from inside the old lava tube with all four (`@backdrop camp night`, Marmalade erupting beside the domes; Wren brought the biscuits; with the case, Fenn has her readings). By morning the camp is under the ash and everyone is safe. **Sheltered** |
| `ending_ash` | scene | Later, from orbit at night, the orbit empty: the Lark goes round; on the camp's mast a little light blinks on its battery; Lark keeps four bunks made up and the kettle on; each pass, she blinks her own light back. **A Light Left On**, a lost ending (`Story.lost_endings`: the failure track plays); marked `# LOST ENDING` (approved by the person on 2026-11-30) |
| `card` | card | The ending, the time, the best (NEW BEST only for Every Tremble) |

**Up Before She Wakes** is taught the tutorial's way, in two burns, one
plate at a time, because one steady burn cannot work on Io: a full tank is
more than Io's escape speed, so a burn either falls back or leaves Io's
pull. Five boxes tick in order, each with its own call-out, which shows its
key only when pressing it now is right:

| Step | Box | Plate | Ticks when |
|---|---|---|---|
| `lift` | Lift off gently | `W` Until it ticks | the liftoff |
| `power` | W to 25% | `W` To 25% | the throttle reaches 25 %, where the cap stops it (`Z` and Space give 25 % too) |
| `lean` | Lean over a little | `A D` Lean a little | the nose 10 degrees over (`IO_LEAN_DEG`); either side reaches orbit |
| `off` | Engine off at HIGH 40 m | "Wait for HIGH 40", then `X` Engine off | the engine cut with the high point at HIGH 40 or more (`ENGINE_OFF_HIGH_BY_WORLD`) |
| `orbit` | Burn sideways up top | "Coasting to the top", then `W` Burn sideways, just before the top | the orbit closes round Io |

Some things happen by themselves (`game/scenes/story_climb.py`). As the `X`
ticks, the steering help turns to PROGRADE (a toast says so), so the nose
comes round to the path while the lander coasts and the burn at the top
goes sideways. If the lander then falls back past its top with no thrust,
short of orbit, the steering help turns to UP, so it comes down on its legs
(a retry), never nose first. While the burn at the top is in hand, the nose
never goes below level, though the steering help still reads PROGRADE
(`LEVEL_AT_TOP`): past Io's slow top the path bends down fast, and held
level, a late burn still goes sideways. Faster time stops itself near the top and
whenever the engine is lit. The engine stops itself the moment the orbit
ticks.

The radio walks it through, one line a step, as the keyboard reads them:

| Moment | Line |
|---|---|
| the start | Hale: "A full tank, the camp's last fuel. Hold W until we lift." (through the ash: "Three quarters of the camp's last fuel. ...") |
| liftoff | Hale: "We're up. Keep W on. She stops at 25% by herself." (with the case: "Heavy with the case. ...") |
| 25 % | Hale: "That's 25%. Now lean a little, A or D." |
| the lean ticks | Hale: "Good. Watch HIGH. When it reads 40, X." |
| `X` late | Hale: "X now, pilot. HIGH is past 40." |
| the engine is off | Hale: "Engine off. The nose turns sideways by itself. Coast up." and "Just before the top, W, and burn sideways." |
| `W` late, just before the top | Hale: "Nearly at the top. W now, sideways." |
| in orbit | Lark: "I have you all. Orbit. The kettle's on." |

Hale's nudges come in time to act on. Every miss shows the hint card with
the mistake for the step in hand (`QUEST_FAIL_HINTS["io_up"]`): back on the
ground, keep `W` on to 25 %, keep the engine on until HIGH reads 40, or hold
`W` as soon as its plate shows, just before the top; off past Io's pull,
lean a little first, cut the engine sooner, or press `W` as its plate shows,
just before the top. A missed burn at the top that tips the lander has its
own card. A tank that runs dry short of orbit after the `X`, while the
lander is still in the air, ends the attempt at once, a retry, rather than
skimming along Io (a lander already down has landed back, with that step's
card). Its card has its own
key, `"dry:orbit"` (`story_climb.DRY_HINT`), and asks for both fixes: "Out
of fuel, short of orbit. Save fuel: X right at HIGH 40, then W as its plate
shows." As it comes, the steering help turns to UP, so the lander comes
down on its legs behind the card.

**Let Hale fly it.** After two missed climbs (`IO_HAND_OVER_AFTER`; a crash
is the lost ending, never a card) the hint card shows a third key beside
`R` Fly it again: `G` Let Hale fly it (Square on a PlayStation pad, X on an
Xbox pad; the `story_skip` action). Taken, the climb starts again from the
same place with the crew flying (`Flight.hand_over`). Hale: "I have her,
pilot. Hands off, and watch. Up in three." One box, "Hale flies you up", has
a plate with no key, "Hale is flying"; three seconds later the crew's
gravity-turn autopilot lifts off. The pilot's keys and `R` do nothing, and
the clock decal keeps ERUPTION IN. If the clock runs out while Hale flies,
Fenn and Hale have their own lines (`radio_erupts_below_crew`), which ask
nothing of the pilot. In orbit Lark says the same line, and the story goes
on as if the pilot had flown it: the case still picks Every Tremble.

**Marmalade** stands next door, 18 m past the camp
(`IO_VENT_FROM_CAMP_M`), on the far side from where descents come to rest
(an `X` on the mark rests about 2 m short of the camp):
a pixel-art toy volcano about 14 m wide and 6 m tall, marmalade orange with
rust stripes and a sulphur crust on her rim (`game/scenes/io_volcano.py`).
She is drawn only, with no ground and no collision. A descent that rests on
her cone (an `X` a little early) still lands, but the climb then starts at
the camp: a landed start is never made within 9 m of her vent
(`eruption.on_her`: half her 14 m width and `CONE_CLEAR_M`, 2 m). She is in frame as the
lander comes in to land, beside the domes in the camp scenes, at the start
of the climb, in the endings and on the box art. She follows the story clock
(`game/scenes/eruption.py`): a lazy sulphur puff now and then; in the last
minute her caldera glows, with harder puffs and embers; at 00:00 she erupts,
with a shock ring, lava bombs on slow arcs thrown away from the camp, a
column and a gold fountain dome that keeps going.

| Where she wakes | What the player sees |
|---|---|
| the descent | a knock, a warm flash, the title MARMALADE / is awake on an edge, clear of the objectives and the radio strip (section 3.4), her rumble, a quake that keeps its size zoomed out, and a tall first blast. The flight holds 7 s before the cut (`OUT_HOLD_BY_STORY_S`; 3.5 s in other stories) while Lark and Hale say `radio_erupts`. If the lander is in the air on a path that comes down, it pulls up by itself during the hold (`eruption_flight.PullUp`), at 1x, as Lark asks, and climbs away, so it never touches down or crashes on screen. One whose tank cannot lift it clear gets the short hold, 3.5 s, instead; one standing on the ground stays where it is. The whole dome takes longer than the hold to form |
| the climb | nothing that shakes: no knock, quake, flash, title or first blast; a softer rumble, and her edge tag turns hot. The climb goes on |
| the camp (`erupts`) | the backdrop shakes (the world only, never the dialogue strip) and she rumbles |
| after 00:00 | a scene or flight that opens later finds her erupting already. Every Tremble, Lifted Clear and Sheltered from the air show her dome from orbit (the `marmalade` place); A Light Left On keeps its empty orbit at night, as before |

**How long it takes.** The story smoke's scripted pilot flies the climb by
its plates. Measured on 2026-12-01 and again on 2026-12-04: 2:51 to Every
Tremble round the plume, 3:04 to Lifted Clear through the ash, 2:56 to Every
Tremble through the ash (the tight climb), and 2:56 to Every Tremble with two
missed climbs and Hale flying the third. A slow pilot who lets the camp go
by three times (three "Past the camp" cards, each flying the run-in again by
itself) and lands with 00:26 left, so Fenn's case runs the clock out at the
camp, takes 4:26 to Sheltered (`io_late`, measured on 2026-12-05, after each
card was given time to be read); the eruption forced as the legs
first touch, 1:41 (`io_grounded`). The picker plans 4:00, and the climb's reading budget is 60 s
(`BEAT_BUDGET_S`). The person played the old climb and failed it five
times; nobody has flown the taught climb by hand.

---

## 12. Frost Morning, beat by beat

### 12.1 Synopsis

On Earth, the biggest rocket anyone has built, the **Long Lantern**,
is to launch at dawn on the coldest morning anyone can remember, carrying three
crew (Captain Votive, Ember and Moss) to wake Europa. You are the newest
apprentice in the booster shop. Your mentor Tallow, the old seal engineer,
knows you from your first flight (Round Before Tea). Each joint in the
boosters has a rubber seal that springs back when squeezed; in the cold it is
slower, and too slow lets booster fire out through the seam. The crew can
hear the shop, and you wish one of them luck: Ember on her first flight, or
Moss on his last; that one speaks again on the pad and in every ending.
Director Sconce will want proof, and dawn won't wait for two kinds. Fly a
test joint in the Sample Kettle up above the air, where it is colder than
dawn (after three seconds there Gauge pressures the joint, and hot gas gets
past the seal; bring it home and the scorched seal is your proof), or search
the records room for Tallow's memo from last winter, which Sconce initialled
(the search spends the dawn clock). At the meeting before the launch Sconce opens with his own chart
of the damaged flights, which seems to say it is not the cold, and you answer
it; he decides when the kettle boils. Answer it well and the launch waits for
a warm afternoon: you watch the Long Lantern climb to orbit in the sun (ending
**Held**). Fall short, or run out of time, and it flies at dawn with you on
the abort switch: two seconds after liftoff a plume shows at the side of a
booster, and you have three seconds to fire the escape tower and pull the
crew clear (ending **Pulled Away**: the rocket is lost, nobody is). Miss it
twice and the crew is lost: the game cuts away before anything is seen, and
the ending **Remembered** tells it afterwards, quietly, in the shop (approved by the person on 2026-11-30; [DECISIONS.md](../DECISIONS.md) entry 63). Every
way, the credits carry a short dedication to the real crew and engineers.

The theme is the twist: **you are fast so that the people in charge can afford
to be patient.** The antagonist is pressure, not a person.

### 12.2 Cast

The cast are **lantern-folk**: living flames in jars, like the free-flight
pilot, with no faces and no hands. Feeling shows in the flame (it sinks,
leans, gutters, brightens), driven by the line's mood (`cast.MOOD_FLAME`).

| Speaker | Who | Jar and flame | Voice (base pitch, syllables a second) |
|---|---|---|---|
| YOU | the apprentice, the player | the free-flight jar | 330 Hz, 11 |
| TALLOW | seal engineer, your mentor. Has warned before; the bigger the trouble, the smaller his sentences | dented copper jar, sooty glass, slow steady flame | 150 Hz, 7.5 |
| SCONCE (Director Sconce) | launch director: kind, formal, tired, carries a planet's hopes; wants a reason that can be said out loud in front of everyone | tall polished jar, tidy flame that gutters under stress | 210 Hz, 10 |
| VOTIVE (Captain Votive) | captain of the Long Lantern (crew: Votive, Ember and Moss) | squat travel jar, calm blue-white flame | 185 Hz, 8.5 |
| GAUGE | keeper of the weather: loves exact numbers, cheerful and fussy | thin jar with a thermometer down the side | 290 Hz, 12 |
| EMBER | navigator aboard the Long Lantern, on her first flight: scared and happy at once | small new jar, teal lid, a paper first-flight tag; quick bright yellow flame | 265 Hz, 12.5 |
| MOSS | flight engineer aboard, on his last flight (then the garden: beans) | wide old preserving jar, wire bail, moss up its foot, a taped crack; low amber flame | 140 Hz, 6.5 |
| NARRATOR | present tense, plain; no portrait, no murmur | - | silent |

Voices are `Voice` rows in `stories/frost_morning.py`; names and roles are
`story/text.py` `CAST_NAMES` and `CAST_ROLES`; the voice guide is in the story
README.

### 12.3 The beats

```mermaid
flowchart TD
    shop[1 shop: scene, luck to Ember or Moss, the fork] --> cold[2a cold_soak: flight, the joint test at night]
    shop -- "searched" --> records[2b records: scene, the memo, @spend 30]
    shop -. "clock out" .-> late
    records --> meeting
    records -. "clock out" .-> late
    cold -- "done: earns the scorched seal" --> meeting[3 meeting: scene, Sconce opens, stops the clock]
    cold -- "G: go on without it" --> meeting
    cold -. "clock out, mid-flight" .-> late[too_late: scene, stops the clock]
    meeting -- "held = 1" --> held[4a held: scene, afternoon pad]
    meeting -- "held = 0" --> launched[4b launched: scene, dawn pad]
    late --> launched
    held --> aft[afternoon_launch: flight, watched]
    aft --> eh[ending_held: scene]
    launched --> dawn[dawn_launch: flight, the leak and the abort]
    dawn --> ep[ending_pulled_away: scene]
    dawn -- "second missed abort (on_fail)" --> el[ending_lost: scene, told afterwards]
    eh --> credits[credits: scene, the dedication]
    ep --> credits
    el --> credits
    credits --> card[card]
```

From `BEATS` in `game/content/story/stories/frost_morning.py`:

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `shop` | scene | 56 | Night. The Long Lantern stands on the pad, the rocket the picker showed. The narrator: "The coldest night anyone remembers. At dawn the Long Lantern flies to wake Europa." Tallow says Captain Votive, Ember and Moss are aboard her, waiting for dawn, and explains a booster joint with the seal diagram (`@demo seal_squeeze`, then `@demo off`): in the cold, "Slower. Too slow, and booster fire gets out sideways through the seam." Gauge: "Dawn in two and a half minutes, at minus four point nought." Tallow: "The crew can hear us. Wish one of them luck, quick." The choice (`crew_friend`): Ember ("Scared and happy at once. Is that allowed?") or Moss ("Beans don't mind the cold. Rockets do."). Then the fork: "Sconce will want proof. Fly a test joint into the cold, or find my memo from last winter." Gauge: "Dawn won't wait for both." The test goes to the test pad (`@backdrop test_pad night`: the Sample Kettle, 140 metres, ten per cent fuel, three seconds); the records set `searched`. DAWN IN 02:30 is set | `cold_soak`, or `records` when `searched`; `too_late` if the clock is out |
| `cold_soak` | flight | 85 | The Cold Booster Joint Test, five steps (12.4) | `meeting`; `too_late` if the clock runs out mid-flight; skippable |
| `records` | scene | 25 | The records room, drawers floor to ceiling (one marked Worries: "It's mostly mine"). The search spends 30 s of the dawn clock (`@spend 30`), then finds Tallow's memo (`@evidence add memo`, `@show memo`: "The seals don't like the cold. Please, no frosty launches.", and at the bottom Sconce's initials, D.S.). Tallow: "He read it. Or he signed it, anyway." | `meeting`; `too_late` if the clock is out |
| `meeting` | scene | 60 | The case, scored (12.5). Sconce opens with his chart of the damaged flights; the player answers with the seal or the memo, Gauge's chart of every flight and Tallow. A clock already out at a choice makes the kettle boil there | `held` if `held` = 1, else `launched`; stops the clock |
| `too_late` | scene | 15 | Instead of the meeting, when dawn came first. Tallow, quietly: "Dawn got here before the meeting did. Never mind. There's still the tower." | `launched`; stops the clock |
| `held` | scene | 15 | The pad in the afternoon: Gauge, "Two in the afternoon, plus thirteen at the pad. A lovely ordinary day."; Votive, "Long Lantern, all three aboard. Watch us go, apprentice."; and the friend (Ember: "My tag's gone soft in the warm."; Moss: "Warm seals for my last one.") | `afternoon_launch` |
| `afternoon_launch` | flight | 30 | Watched: T-5, then the crew's autopilot flies the Long Lantern to orbit. Radio at liftoff: Tallow, "Seals warm and happy. Look at her climb."; Votive, "Leaning over now. All steady." In orbit: Votive, "Orbit. The Long Lantern is in orbit."; Tallow, "Worth the wait." | `ending_held` |
| `launched` | scene | 15 | The pad at dawn. Gauge: "Dawn. Minus four point nought." Tallow puts you on the abort switch: "You know what a cold joint does, so you're on the abort switch. If a booster leaks, E fires the escape tower." Votive: "All three aboard. You'll have three seconds, apprentice." Then the friend's word | `dawn_launch` |
| `dawn_launch` | flight | 30 | The leak and the abort (12.6) | `ending_pulled_away`; `ending_lost` on the second missed abort (`Beat.on_fail`) |
| `ending_held` | scene | 20 | Night, a few nights later: "Europa lights up. The crew landed, and the sleeping moon woke." Votive: "Long Lantern, all well. Thank you for the afternoon." Sconce: "Next time that shop is worried, I'll put the kettle on sooner." Tallow: "Good flying, apprentice. You hurried, so they didn't have to." The friend's line (Ember keeps her tag on for good; Moss: "Somebody water my beans."); after the records, Sconce will read the next memo before he initials it, and Tallow says you found it in time. Records ending `held` | `credits` |
| `ending_pulled_away` | scene | 20 | The shop that afternoon: the crew in blankets, being given a lot of tea. Votive: "The Long Lantern is gone. None of us is. That's the right way round." Sconce: "You told me for years, Tallow. I heard the words, but I was in a hurry." and "From now on, every chart shows every flight." Tallow: "The next one flies warm." The friend's line in between. Records ending `pulled_away` | `credits` |
| `ending_lost` | scene | 22 | Later, the quiet shop, on the afternoon backdrop: "The Long Lantern and her crew are not coming home." One small thing left behind (Ember's spare first-flight tag on the bench, "She brought two, in case", or Moss's tin of bean seeds on the windowsill). Gauge: "Plus thirteen now. I keep writing it down." Tallow: "This was never yours to carry, apprentice. It was decided before dawn." Sconce: "By me. I said go, and I will carry it." and every chart shows every flight, and the next one flies warm. Records ending `lost` (**Remembered**). Every knot of it is marked `# LOST ENDING` (approved by the person on 2026-11-30) | `credits` |
| `credits` | scene | 20 | The dedication alone, under its `# DEDICATION` comment (section 14.3, approved 2026-11-29). Stage 7 took out Tallow's "Thank you for playing" before it | `card` |
| `card` | card | 10 | The story card: Held, Pulled Away or Remembered, the time, the best to that ending (NEW BEST only for Held) | the picker |

### 12.4 The Cold Booster Joint Test (quest `cold_soak`)

Since Stage 4 the cold soak is a test of a pressurised booster joint, taught a
step at a time as the tutorial's flights are ([DECISIONS.md](../DECISIONS.md)
entry 51; its title on the objectives decal is "Cold Joint Test").

| | |
|---|---|
| Rocket | Sample Kettle (`cold_soak`): two legs, Wick Engine, Short Tank 10 % full (72 kg of fuel, about 1.4 s of burn; `MISSION_STARTS` in `game/sim/missions.py`, [DECISIONS.md](../DECISIONS.md) entry 45), the Sample Canister (the test joint), Parachute on top. No pod |
| Start | on Earth's pad at night (`Start("pad", HOME)`, time "night") |
| What the player does | `Space`, then nothing: straight up is right. The tank is dry about 1.4 s after liftoff and the Kettle coasts out of the air. Then `C` for the chute, which opens itself back in the air. Flown straight up it leaves the air 4.2 s after liftoff, tops out at about 197 m and is back in the air at 12.6 s (the `SOAK_S` comment in `tuning.py`); `tools/sim_report.py --fly --missions`, with the chute armed from the start, tops out at 191 m and lands back on the pad at 4.6 m/s, 23.2 s after liftoff |
| Fails on | `crashed`, `part_lost` (the canister), `off_target`, `too_fast`, `landed_early` (down before the steps before the landing are done). Two hints are worded for the step in hand (`text.QUEST_FAIL_HINTS`): a crash before the chute ("C for the chute before it falls back into the air.") and a landing before the soak ("Back down before the cold soak was done. Fly straight up: it needs time above the air.") |
| Reward | the **scorched test seal** (`stiff_seal`), added by the flow when the flight succeeds. The script never adds it |
| Skip | `G` on the hint card ("Go on without it") goes on to the meeting without the seal, which makes holding the launch impossible |

The five steps, each with its own call-out (`Objective.callout`). The climb
and the soak wait on the world alone (`steps.NO_KEY_KINDS`), so their plates
never show a key; with the tank dry, the landing plate asks for no throttle.

| Step | Label (the objectives decal) | Its call-out | Ticks when | Radio as it ticks |
|---|---|---|---|---|
| `light` | Lift off from the pad | `Space` Light the engine | the liftoff | Tallow: "Straight up. Let her climb past 140 metres." |
| `above_air` | Up past the air, 140 m | no key: "Up past 140 m" | the canister crosses Earth's 140 m air top | Gauge: "Above the air. Now wait." |
| `soak` | Soak the joint for 3 s | no key: "Soaking in the cold" | 3 sim seconds in all above the air (`SOAK_S`), just before the top | Gauge's pressure pulse: "Full pressure. Hot gas got past the seal! Now the chute." |
| `chute` | Open the parachute | `C` Parachute until it is armed, then "Opens in the air" | the sim's `chute_open` | Gauge: "Chute's open. Under six metres a second, please." |
| `home` | Land within 200 m of the pad, under 6 m/s | no key: "Gently down"; the landing guide marks the pad (section 13.4) | at rest within 200 m of the pad (`HOME_RADIUS_M`), under 6 m/s (`HOME_MAX_TOUCHDOWN`), the canister aboard | Tallow: "Down soft, joint and all. Now we show the director." |

The other radio lines: "Space lights the engine. Whenever you're ready." if
`Space` waits 13 s on the pad (`STALL_S`); "C for the chute. It opens in the
air." if `C` waits 5 s after the soak (`SOAK_CHUTE_STALL_S`); landed far
("Safe, but too far to walk before dawn. R to fly again."), too fast ("Bit
of a thump. C sooner next time. R to fly again."), crashed ("Puff of smoke.
That's all right. R strikes a match."), and Gauge at one minute left: "Under a
minute to dawn! Bring it home, quick."

### 12.5 The meeting and its scoring

The narrator: "Director Sconce runs the launch. Go or wait, it is his to
say." Sconce: "All of Earth is watching. When the kettle boils, I decide."
Since Stage 4 he then opens the case himself, before the first choice
(`MeetingRule.opener`, [DECISIONS.md](../DECISIONS.md) entry 52): his chart
of the damaged flights goes on the table (`@show chart_damaged`) with "Our
damaged flights. Flight 4 was scorched at plus twenty-four. So it's not the
cold." and "Give me a reason to wait that I can say out loud." The opener is
no choice of the player's and scores nothing. The player answers with up to
three moves, each once, in any order. The score is the script variable
`heard`; the decision is the variable `held`. From the knots `meeting` to
`decide` in `scripts/frost_morning.story`:

| Answer (the choice's words) | Needs | `heard` | What is shown and said |
|---|---|---|---|
| Squeeze the scorched seal, drop it in meltwater | the scorched test seal (`ev_stiff_seal`), earned by bringing the test joint home | +4 | `@demo seal_cup`. The narrator: "You squeeze the scorched test seal and drop it in meltwater. It stays squashed." Tallow: "That one flew, and hot gas got past it. A slow seal is a late seal." Sconce, small: "Oh." |
| Show Gauge's chart of all twelve flights | nothing | +4 | `@show chart_all`. Gauge: "The clean flights too, all twelve. Every one under plus nineteen came back sooty or worse." You: "So Flight 4 is the odd one out. And dawn is colder than all twelve." |
| Ask Tallow what he thinks | nothing | +1 | "Twelve flights, and every one came home. It worked last time. That's what worries me." |

A fourth answer, **Show Tallow's memo from last winter**, is offered only
when the records room found it (`ev_memo`) and scores +4 like the seal:
"I initialled this. I don't remember reading it." In play only one proof is
ever in hand (the fork), and the choices are gated so that only one can be
shown. The proof is either (`MeetingRule.must_show=(("stiff_seal", "memo"),
"chart_all")`); a hold on the memo has its own lines (`decide_held_memo`:
"I was told, in writing, and I signed it.").

Tallow is heard on every path that holds the launch
(`MeetingRule.must_hear`): once the seal (or the memo) and the full chart are both shown, if
nobody has asked him, he speaks up on his own ("Before Sconce can answer,
Tallow's flame leans in.", then the same line). Then Sconce decides at once.
Without the seal (the joint test left with `G`), once the chart and Tallow
are heard, the kettle boils ("The kettle clicks off.") and Sconce decides. A
clock already out at a choice (as from a save; in play the joint test's own
clock-out goes to `too_late` first) sends the scene to `kettle_boils` there
(the meeting beat's `Beat.out_knot`; [DECISIONS.md](../DECISIONS.md) entry
44, amended by entry 52), and Sconce decides with what has been shown so far.
`heard >= 8` holds the launch. Every way it can end:

| Shown | `heard` | Decision |
|---|---|---|
| the seal and the full chart, in either order, and Tallow (asked, or on his own) | 9 | **held**: "Never mind the kettle. We hold, and fly this afternoon in the warm." and "They'll be disappointed. Disappointed and safe. I can live with that." |
| the full chart, with or without Tallow, no seal | 4 or 5 | go at dawn (`dawn_chart_only`): "Your chart worries me. But charts get argued both ways." and "I needed to see the cold do it, with that test joint, here on the table." In play this is the only way to fall short: the joint test left unfinished |
| the seal, with or without Tallow, no full chart | 4 or 5 | go at dawn (`dawn_seal_only`): "That seal will keep me up. But one cup is one seal. I needed every flight." Only after a clock already out at a choice |
| nothing, or only Tallow | 0 or 1 | go at dawn (`dawn_no_case`): "The kettle's boiled, and nobody has shown me otherwise." Only after a clock already out at a choice |

Every way to dawn ends with "We go at dawn. Tallow, thank you for telling me.
Please keep telling me." Each way of falling short gets its honest reason,
which is also the hint for the next run. The meeting resets its own variables
when it starts, so a replay starts clean. The lint (`lint_meeting.py`) plays
every path, with the seal, the memo or neither, and checks that `held` ends 1 only on a
path that showed the seal or the memo, and the full chart, and heard Tallow, that some
path holds with either proof alone in hand, and that the opener is shown before the
first choice and never raises the score.

**The chart's data** (`story/evidence.py` `FLIGHTS`, all invented): twelve
earlier flights of the booster family, launch-morning temperature against seal
damage (0 clean, 1 sooty, 2 scorched, 3 badly scorched):

| Flight | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Air at the pad (°C) | 22 | 19 | 13 | **24** | 21 | 16 | 26 | 18 | **6** | 20 | 23 | **8** |
| Damage | 0 | 0 | 2 | **2** | 0 | 1 | 0 | 1 | **3** | 0 | 0 | **3** |

Sconce's **damaged-only chart** was drawn after flight 8 (`DAMAGED_CHART_UP_TO`)
and shows only flights 3, 4, 6 and 8: the dots wander, and the worst sits on a
warm morning (flight 4, plus 24), so it looks like noise. Gauge's **chart of every
flight** adds the clean warm flights and the two coldest (9 and 12, flown since
the old chart was drawn, both badly scorched): every flight below plus 19 came
back damaged. Both are drawn on one axis from -6 to 30 °C with a marker for
"Tomorrow at dawn" at -4 (`LAUNCH_AIR_C`).

### 12.6 The dawn launch (quest `dawn_launch`)

| | |
|---|---|
| Rocket | Long Lantern: Bell Engine, Tall and Short Tank, pod, Parachute, Escape Tower, two boosters with fins |
| Start | Earth's pad at dawn; T-5 countdown, then the crew's autopilot lifts off |
| The failure | at liftoff + 2 s (`SEAL_LEAK_AFTER_LIFTOFF_S`) the sim's injected `joint_leak` starts on a booster: a plume out of the side, a sideways shove, lost thrust. 3.5 s after it starts (`SIM_LEAK_BREAKUP_S`) the stack breaks up |
| Objectives, in order | 1 "Fire the escape tower" within 3 s of the leak (`ABORT_WINDOW_S`, counted from the sim's `failure` event); 2 "Open the parachute"; 3 "Land the crew pod slower than 6 m/s" (anywhere on Earth, the pod aboard) |
| What the player does | watch the boosters; at the plume, `E` (the call-out turns hot red with three pips); then `C`; then wait for the pod to come down. Measured with a hidden sim script on 2026-11-28 (the crew's gravity-turn autopilot, the leak at T+2, the chute armed a second after the tower): firing 0.3 to 2.5 s after the leak landed the pod 23 to 33 s after liftoff; firing at 2.95 s, the very end of the window, lifted it to about 255 m and landed it about 44 s after liftoff. `tools/sim_report.py --fly --missions`, re-run on 2026-11-29, lands the pod 24.5 s after liftoff with the tower fired 0.5 s after the leak, 31.9 s at 1.5 s and 54.9 s at 3 s. (The "pod thrown to 800 m" in the `SEAL_LEAK_AFTER_LIFTOFF_S` comment was a leak at T+6, before it moved to T+2) |
| Radio | liftoff (Votive: "Off the pad. Watch the boosters."), the leak (Tallow: "That's the seal. E, now."), the tower fired (Votive: "Tower's fired, we're clear! C for the chute."), the pod's canopy, which has its own urgent line since Stage 4 (`radio_abort_chute`: Votive, "Chute's out! We're coming down under it."; Tallow, "Nothing more to press. Let it bring you home."), and the pod down (Votive: "Pod's down. Three flames, all lit."; Tallow: "All lit.") |
| A miss | The first: 3 s after the leak the objective's deadline passes (`missed`), Tallow's radio says "Back ten seconds. There won't be another chance after this one." and "Watch the booster. Plume, then E.", and the hint card follows (`QUEST_FAIL_HINTS["dawn_launch"]["missed"]`: "Ten seconds back. This is the last chance: ..."); at 3.5 s after the leak the stack breaks up in a puff of smoke (the crash toast is muted in story flights). With the card up 7 s (`AUTO_RETRY_READ_S`: time to read it) the attempt restarts at T-10 (`RETRY_REWIND_S`) by itself; `R`, Space or Enter retry sooner. **The second miss is the beat's route** (`on_fail=(("missed", 2, "ending_lost"),)`, counted by the engine in `StoryState.failures`): no hint card, the radio's lines cleared, warp back to 1x, and the flight is left 0.3 s later (`ROUTED_HOLD_S`), before the break-up 0.5 s after the deadline, so the loss is never seen. The run goes to `ending_lost`. (`radio_abort_hint` was removed; `FAIL_HINT_AGAIN` and `HINT_AFTER_MISSES` can no longer be reached in Frost Morning) |
| Fails on | `crashed`, `missed`, `too_fast`, `landed_early` |

The tracker only asks that the tower fired, so pressing `E` after liftoff but
before the plume also ticks the first objective. Any pilot key takes over from
the crew's autopilot.

### 12.7 How long it takes

The story smoke (`tools/story_smoke.py`) plays every path at a fixed 1/60 s
per frame, counting each line's estimated reading time into the run's time
(a scene holds the clock), and fails a timed run over five minutes. Played the
intended way it took 4:00 (Held; 3:34 before the luck and the fork were
added), and by the records room 3:42; with the joint test left unfinished,
the meeting lost for want of the seal and one abort missed, 4:22 (Pulled
Away); with both aborts missed, 4:01 (Remembered; both measured again on
2026-12-05, after the missed abort's card was given time to be read). The full table, for every
story, is in [docs/STORY.md](../STORY.md#measured-run-times).

---

## 13. Red Dust, beat by beat

### 13.1 Synopsis

Mars, 2042, all invented. A dust storm is coming over the ridge and the base's
ascent engine will not light, so three people are stranded. Your rescue lander
took six months to get here; the storm on the ridge will take under four
minutes. You come down from orbit and land beside the base, and the crew say
which key and when: full power when the base is just ahead, the engine off
when the touchdown mark reaches the base, then the chute and the throttle.
Come down softly but far from the base and you choose: hop over in a short
flight, or wait while the crew walk to you, which costs the storm clock a
minute and a half. At boarding the lander lifts the three and one thing more:
Juno's engine (heavy), Pip's year of samples, or the spare tank (more fuel);
and Pip asks if their first Mars rock can come (bring it and Pip names it Four
Minutes). The crew board ("Three aboard, all counted. Go."), and you climb
back to orbit, above the storm, carrying what you chose. Make it before the
storm reaches the base and they are **Rescued**. If the storm gets there
first while you are down far away, it comes between you: **A Week Apart**,
then home together. If it comes before you land, or at boarding, the lander
rides it out with everyone inside for a week, **Snug**. A crash on the climb
is final: the game cuts away at once, and **Still Calling** tells it
afterwards, with Earth's late messages and the base's light still on (approved by the person on 2026-11-30). Meanwhile Earth keeps calling,
twenty minutes behind, answering things that are already over. That is the
joke and the point: nobody can help you be fast.

### 13.2 Cast

People in pixel-art helmets whose tinted visors hide their faces; a mood tilts
and bobs the helmet instead of changing a face.

| Speaker | Who | Voice (base pitch, syllables a second) |
|---|---|---|
| YOU | pilot of the rescue lander. Never speaks a line: the player's voice is the choices (hop or wait, the cargo, the rock), and the flying | 300 Hz, 11 |
| RHEE (Commander Rhee) | base commander; calm, counts everything (crew, seconds, helmets); the useful number first | 175 Hz, 8 |
| JUNO | base engineer; took the broken engine apart and is fond of it; jokes when scared | 240 Hz, 12 |
| PIP | youngest scientist, first time off Earth; earnest, names things | 380 Hz, 13 |
| MISSION | Earth, twenty minutes behind; formal, cheerful, every line starts with a call sign; heard over the radio | 200 Hz, 9, radio |
| NARRATOR | present tense; helmets, dust and light, never a face | silent |

### 13.3 The beats

```mermaid
flowchart TD
    call[1 call: scene, STORM IN 03:45 waits for the flight] --> down[2 down: flight, land by the base]
    down -- done --> board["3 boarding: scene, the cargo, Pip's rock"]
    down -- "down softly, far (on_off_target)" --> far[far: scene, hop or walk]
    far --> hop[hop: flight, from where it stands]
    far -- walked --> walk["walk: scene, @spend 45 twice"]
    hop --> board
    walk --> board
    board --> up[4 up: flight, back to orbit, stops the clock]
    up -- done --> rescued[ending_rescued: scene]
    up -- "a crash (on_fail)" --> silence[ending_silence: scene, told afterwards]
    rescued --> card[card]
    call -. "storm first" .-> snug[ending_snug: scene]
    down -. "storm first, mid-flight" .-> snug
    board -. "storm first" .-> snug
    up -. "storm first, mid-flight" .-> snug
    far -. "storm first" .-> apart[ending_apart: scene]
    hop -. "storm first" .-> apart
    walk -. "storm first" .-> apart
    snug --> card
    apart --> card
    silence --> card
```

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `call` | scene | 30 | Mars from orbit. The narrator: "Mars, 2042. Your lander took six months to get here. The storm on the ridge will take under four minutes." Rhee: "Lander, this is Base. Three of us, and one ascent engine that won't light." Juno: "I took it apart. It's lovely inside. It still won't light." Mission's first late message; Pip notices Earth is twenty minutes behind. Then the plan: Rhee, "When the base is just ahead, Z for full power."; Juno, "The purple line shows the way down. X when the touchdown mark reaches the base." STORM IN 03:45 is set; it runs once the lander flies | `down`; `ending_snug` if the storm is out |
| `down` | flight | 90 | Land beside the base (13.4) | `boarding`; `far` when it comes to rest softly more than 100 m away; `ending_snug` if the storm arrives mid-flight |
| `far` | scene | 20 | Rhee: "Down safe, but past the ridge. The beacon says how far." Juno: hop over, or we walk to you. Rhee: "On foot, a minute and a half. A hop is quicker, if you land it." **Hop over to them.** (`walked` 0) or **Wait. They'll walk to you.** (`walked` 1) | `hop`, or `walk` when `walked`; `ending_apart` if the storm is out |
| `hop` | flight | 40 | *Hop Over* (quest `hop`): from where the lander stands (`Start(where="last")`; `R` starts there again), tanks at 40 % (`HOP_FUEL`), steering on hold. The radio: `W` to lift gently, lean towards the beacon; `X` when the touchdown mark reaches the base; `T` until RETRO, then `W` to set down soft. The descent's landing step; a crash or a lost engine retries | `boarding`; `ending_apart` if the storm arrives (it ends the flight) |
| `walk` | scene | 20 | Three helmets leave the airlock, pulling a loaded sledge. `@spend 45`; Pip counts steps ("Two hundred and two"); Juno: "Pip, if you count all the way there, I'm carrying you." `@spend 45` again (`WALK_S`, 90 s in all). In time: three dusty helmets wave at your window. Too late: "The dust comes down like a curtain", and Rhee turns them back to the base (`walk_caught`) | `boarding`; `ending_apart` if the clock runs out |
| `boarding` | scene | 30 | `@demo boarding`: the three crew run to the lander, at the base, or out where it came down if they walked (`boarding_far`). Rhee: "We can lift three of us and one thing more. Engine, samples, or our spare tank." Juno: fix the engine at home and the base flies again next season; Pip: my whole first year. **The cargo** (`cargo`: 1 the engine, 2 the samples, 3 the tank), then Pip's rock (`took_rock`): **Bring the rock.** ("I've named it Four Minutes.") or **No time, Pip!** ("Bye, rock. You were a good rock."). "Three aboard, all counted. Go." | `up`; `ending_snug` if the storm is out |
| `up` | flight | 60 | Climb back to orbit with the cargo (13.5); a crash is the beat's route (`on_fail=(("crashed", 1, "ending_silence"),)`) | `ending_rescued`; `ending_snug` if the storm arrives mid-flight; `ending_silence` on a crash. Stops the clock |
| `ending_rescued` | scene | 20 | From orbit: "Below you, the storm tucks the base in like a red blanket. Up here, the sun is out." Mission finally warns of a storm; Rhee: "Counted again, to be sure. Still four. Thank you, pilot." What came and what stayed (`rescued_engine`, `rescued_samples`, `rescued_tank`), then Pip's rock if it came ("And Four Minutes. The first rock ever rescued from Mars."). Records ending `rescued` | `card` |
| `ending_apart` | scene | 20 | The base at night: "For a week the world outside is orange and dark. Your lander waits alone in it." If they walked, Pip: "I counted every step. Both ways." Juno's radio check on day four; Mission: "A storm is coming! Please stay indoors."; Rhee: "A few hundred metres, and a week. Then we fly together. Thank you, pilot." Nobody is lost. Records ending `apart` (**A Week Apart**) | `card` |
| `ending_snug` | scene | 20 | The base at night (or the lander out where it stands, if they walked: `snug_far`): "The storm gets there first. A week of orange dark outside." Mission says to stay indoors; Juno: "Now that, Earth, we can do."; Pip: "Snowed in by dust. It's quite snug." A line for what was aboard (`snug_engine`, `snug_samples`, `snug_tank`), Rhee's "Everyone's safe. When it clears, we fly.", and the rock's line if it came. Records ending `snug` | `card` |
| `ending_silence` | scene | 20 | Only the narrator and Mission speak. "The lander never reaches orbit, and nobody comes home from the climb." Mission, late: "We saw you lift off. Lovely flying!" "In the empty base, the light is still on." One small thing waits: the rock by the airlock (if it stayed), Pip's samples on the shelf (if the engine went), or Juno's engine in tidy pieces. Mission: "Tell us when you're all aboard. We're listening." Records ending `silence` (**Still Calling**). Every knot is marked `# LOST ENDING` (approved by the person on 2026-11-30) | `card` |
| `card` | card | 10 | Rescued, A Week Apart, Snug or Still Calling, the time, the best to that ending (NEW BEST only for Rescued) | the picker |

### 13.4 Down (quest `down`)

| | |
|---|---|
| Rocket | Second Wind (`red_dust_lander`): legs, Wick Engine, Tall Tank, pod, Parachute; tanks at 75 % (`DESCENT_FUEL`, `Flight.fuel`; 363 m/s of delta-v when full) |
| Start | a 144 m circular orbit of Mars (its low orbit), 90 degrees before the base going counter-clockwise (`MISSION_STARTS`, `orbit_lead_deg`), in daylight, with the steering help already on retrograde (`START_STEERING`) |
| Objective | "Land within 100 m of the base, slower than 5 m/s" (`BASE_RADIUS_M`, `BASE_MAX_TOUCHDOWN`) |
| What is drawn | the landing guide while this step is in hand ([DECISIONS.md](../DECISIONS.md) entry 54, `Overlay._landing_guide` in `story_overlay.py`): a purple beacon on the base, tall enough to see from orbit, with the distance on its plate; the ±100 m zone in purple with paper posts at its ends; the touchdown mark, an X where the predicted path meets the ground, purple outside the zone and paper in a purple diamond inside it; and a dashed purple guide from low orbit down to the base. While the base is off screen an edge tag points the way |
| What the player does | what the call said (Stage 8, [DECISIONS.md](../DECISIONS.md) entry 61). The steering help is already on retrograde, so the lines say only when to burn and when to stop: coast until the base is just ahead, then `Z`, full power; keep burning as the predicted low point dips into the air; `X` the moment the touchdown mark reaches the base; then `C`, and `W` to brake on the engine, because in Mars's thin air, 90 m deep, the chute only takes the edge off; touch down under 5 m/s. Below 120 m and falling faster than 8 m/s the call-out says `Z X`, full power, instead of `W S` (`BRAKE_HINT_ALT_M`, `BRAKE_HINT_FALL` in `story_overlay.py`). Flown in the pure sim before the lines were written: full power with the base 10 to 30 degrees ahead (200 to 600 m on the base's plate), `X` as the mark reaches the base, then `C` and `W`, came down 8 to 56 m from the base; burning much earlier lands 150 to 330 m short, which a hop over fixes; with the base only 5 degrees ahead it cannot stop in time. Nobody has flown it by hand |
| Not failures | coming to rest softly more than 100 m away ends the flight (`Beat.on_off_target`: the radio line plays during a 2.5 s hold, the engine is cut, and the run goes to the `far` scene with the rocket kept where it stands). A hard landing far away ("Down, but a long way from us. A hop would bring you closer.") or touching down too hard ("Hard bump! Hop up and land softer, or R to try again.") are radio lines only: lift off and land again, or press `R` |
| The plate | the landing step's plate follows the same plan, one key at a time ([DECISIONS.md](../DECISIONS.md) entry 81, `game/content/story/descent.py`): "Burn at 400 m out" with no key, then `Z` Full power once the base is 400 m ahead, `X` Engine off 0.7 s before the touchdown mark reaches 40 m past the base, `C` Parachute, and below 120 m `W` A touch more, `S` Less throttle or `X` Engine off, judged from where the fall is going 2 s on |
| Fails on | a crash, a bump that knocks the engine off, or leaving Mars for good (`fail_on = ("crashed", "part_lost", "adrift", "passed")`, `keep_parts` the Wick Engine). The hint card for a lost engine is the quest's own (`text.QUEST_FAIL_HINTS`: "That bump knocked the engine off. Start braking sooner: Z is full power."), and `R` starts the flight again from orbit. The base gone by in orbit with no burn (`passed`, DECISIONS entry 83) has its own card, "Past the base. Back to the run-in, not round again: Z when the base is just ahead.", and the flight starts again by itself after 3.5 s: about 40 s of storm clock instead of a 149 s lap |
| Radio | `radio_deorbit` when the predicted low point first dips into the ground or air (Rhee: "Keep burning. X when the touchdown mark reaches the base."); `radio_deorbit_chute` when the engine is first cut in the air after that (`after_moment="deorbit"`: a cut in orbit before the burn plays nothing), and only while the chute is still packed (`chute="packed"`, checked again as the line comes up: a pilot who has already pressed C, in orbit or while the line waited behind another, has no C on the plate and hears nothing; Juno: "Then C for the chute. Thin air, and only 90 metres of it."); chute open (Juno: "Chute's out! It can't do it alone. W to brake on the engine."); near the base, within 600 m along the ground and below 400 m (Rhee: "I see you. Within a hundred metres, under five a second."); landed OK ("Down, and close. Hold the door. We're coming."); landed far and too fast (above); crashed ("Big puff of dust. No harm done. R to try again."); Earth late (25 s after the start); and the storm warning ("Under a minute to the storm. Keep going.") |

### 13.5 Up (quest `up`)

| | |
|---|---|
| Rocket | the same lander, with three crew aboard (3 x `CREW_MASS_KG` = 240 kg of cargo, `CREW_BOARDING` in `story_director.py`) |
| Start | where the last flight came to rest (`Start("landed", "mars", site="base", where="last")`: the descent's or the hop's): the director keeps that `World` (`StoryFlow.kept_world`), so its spot and the sky carry on, and refits it as `R` would start it, however the landing went (`StoryDirector.refit`): the engine off, the tanks at `CLIMB_FUEL` (50 %, through `Flight.fuel`; 70 % with the spare tank, `TANK_FUEL`) and the steering help on hold (`START_STEERING`), never the descent's retrograde, which on a climb points straight down. After a resume, which has no kept world, it starts where the save noted the rocket stood (`StoryState.rest`), else at the base site in the afternoon (`Flight.time`). `R` starts it again at the same place |
| Cargo | the boarding's choice, as loadouts (`Flight.loadouts`, applied at the start and on each retry): Juno's engine adds 400 kg (`ENGINE_KG`), the samples 120 kg (`SAMPLES_KG`), the spare tank fills to 70 %. With the engine aboard, the liftoff line goes on: "She's heavy with my engine. Don't waste a drop." On the autopilot the heavy climb reaches orbit with 0.19 of the tank left, the samples' with 0.23 |
| Objectives | "Lift off on full power" (a `liftoff` step whose plate shows `Z` Full power on the ground; DECISIONS entry 83), then "Climb back to orbit" (the situation becomes `orbiting` round Mars: a low point above the 90 m air top and the hills) |
| What the player does | `Z` (or Space); lean over early (`A` `D`) and burn sideways; orbit is above the storm's dust (which reaches 100 m) |
| Fails on | tipping over and losing the engine (`part_lost`; hint: "She tipped and lost her engine. Lean over gently: tap A or D, a little at a time.") or leaving Mars for good (`adrift`; "Off she goes, out past Mars's pull. Lean over early and burn sideways, not straight up.") retries. **A crash is final**: the beat's route goes to `ending_silence` at once, with no hint card, and the game cuts away before anything is seen |
| Radio | liftoff (Rhee: "Lean over early, burn sideways. Orbit's above the storm."), orbit (Rhee: "Orbit. Four aboard, all counted."; Juno: "Someone tell Earth. In twenty minutes, they'll know."), Earth late (10 s after liftoff), the storm warning and the storm hitting (Juno: "That's the storm. I'd hold on to something."; Rhee: "We sit it out. Storms pass.") |

On the gravity-turn autopilot the climb takes about 21 s (20.7 s in
`tools/sim_report.py --fly --missions`, with the old 70 % fill and no cargo). Nobody has timed it flown by hand.
Pip's rock adds 5 kg (`ROCK_MASS_KG`) to the three crew's 240 kg when
`took_rock` is 1, set by the story director (`CREW_BOARDING` and
`EXTRA_CARGO_KG` in `game/scenes/story_director.py`); the boarding's cargo
comes on top, through the climb's loadouts.

### 13.6 The storm, Earth's messages, and how long it takes

**The storm** (`story_overlay.Storm`) is the clock made visible. Its front
starts 150 degrees round Mars from the base (`STORM_REACH_DEG`), on the side
the lander comes from, and sweeps to the base as the clock runs down, reaching
it at 00:00. Its dust rises 100 m, so the low orbit is safe above it. From the
ground the view is narrow, so the dust shows mostly from orbit and as hazard
lines on the map, with a STORM tag at the edge of the view while it is off
screen. At one minute left Rhee warns; at 00:00 Juno and Rhee say the storm
has arrived and the story goes to `ending_snug` (or `ending_apart`, when
the lander is down far away) after 3.5 s (`OUT_HOLD_S`).

**Mission's late messages** (`radio_earth_late`) play once per flight attempt,
with a counter (`earth_late`) choosing what arrives: first a request to check
the ascent engine (Juno: they did; it's lovely inside), then "Welcome to Mars.
Take your time!" (Rhee: "Please don't."), then Pip noting they are still
catching up.

**Measured run times.** The story smoke (`tools/story_smoke.py`) now plays
25 runs, one module per story in `tools/story_runs/`; the full table, with
every run's path, ending, run time and clock left, is in
[docs/STORY.md](../STORY.md#measured-run-times). The scripted reader spends
the lint's reading estimate for each line, counted into the run time but not
on the clock, which a scene holds. A run time is the run's elapsed time plus
10 s for reading the card (`CARD_S`); the TIME on the story card itself
leaves those 10 s out. Measured again on 2026-12-04, Red Dust's intended run
(`red_rescued`) took 2:56 (2:40 before the cargo and the longer boarding),
the heavy climb 3:03, the hop 3:48 and the walk 3:23; on 2026-11-30, Frost Morning's
intended run 4:00 and the tutorial's 1:53 (2:07 with the dare). Every timed
run passed inside the five-minute rule. A real first run is slower than a
script, which is why the planned run times are 4:30, 4:00, 4:00 and 3:00.
Nobody has timed a human run yet.

---

## 14. The real events behind Frost Morning, and the line the game holds

### 14.1 What happened (core facts checked; a person must review before players see it)

**Checked on 2026-11-28 against published sources** (a web search, not a
full reading of the report): the date and the break-up 73 seconds into the
flight; the seven crew and their roles (NASA's STS-51-L crew page); the
launch air temperature of 36 °F and the January 1985 launch's calculated seal
temperature of 53 °F with air at about 62 °F; Thiokol's recommendation not to
fly until the seals reached 53 °F, and its reversal (Rogers Commission report,
volume 1, chapter 5 and appendix, on NASA's history site); Feynman's clamp and
iced-water demonstration at a televised hearing (Physics Today and Nature,
1986); Diane Vaughan's *The Challenger Launch Decision: Risky Technology,
Culture, and Deviance at NASA* (University of Chicago Press, 1996) and her
term "normalization of deviance". The other details below are still
unchecked, and anything shown to a player still needs a person's review.

**Nothing in the code can check this section.** [docs/STORY.md](../STORY.md) ("Drawn from,
and the line we hold") holds the writers' summary and says to check it before
quoting it anywhere. Check every line below against primary sources (the
Report of the Presidential Commission on the Space Shuttle Challenger
Accident, June 1986, with Richard Feynman's Appendix F; Diane Vaughan's *The
Challenger Launch Decision*, 1996) before any of it is shown to a player.
Inside the game the real event is named only in the dedication
(section 14.3).

What docs/STORY.md records, and Frost Morning borrows because it made the
loss preventable:

- **The event.** The loss of the Space Shuttle Challenger (STS-51-L) on 28
  January 1986.
- **A seal that stops working in the cold.** Rubber O-rings sealed the joints
  between booster segments; cold made them stiff and slow to spring back.
  Launch-morning air was about 2 °C (36 °F). The coldest launch before it
  (January 1985) had a calculated seal temperature of about 12 °C (53 °F),
  with the air at about 17 °C (62 °F), and it came back with the worst seal
  damage yet.
- **Engineers who warned and were overruled.** The night before, engineers at
  the booster maker (Roger Boisjoly and Allan McDonald among them)
  recommended not launching until the seals were at least 12 °C (53 °F); under
  schedule pressure their managers reversed the recommendation.
- **"It worked last time."** Scorched seals on earlier flights that survived
  made the next one seem acceptable (Diane Vaughan's "normalisation of
  deviance").
- **Evidence badly shown.** The charts that night plotted only the damaged
  flights. With every flight on the chart, the link with temperature is plain.
- **The simple demonstration.** At the inquiry Richard Feynman dropped a piece
  of the seal material, squeezed in a clamp, into iced water and showed that
  it did not spring back.
- **No way out.** The shuttle had no system to pull the crew clear.

Further details that the handbook's writer added from general knowledge. They
are **not** in docs/STORY.md and are equally unverified: the vehicle broke
apart about 73 seconds after liftoff from Kennedy Space Center in Florida; the
seven crew were Francis R. (Dick) Scobee, Michael J. Smith, Judith Resnik,
Ellison Onizuka, Ronald McNair, Gregory Jarvis and Christa McAuliffe, a
teacher; the investigation was the Presidential (Rogers) Commission; the
failed seal was in the aft joint of the right solid rocket booster; the
booster maker was Morton Thiokol and the warning came in a teleconference
with NASA; the earlier coldest launch was in January 1985; on the
damaged-only chart one damaged flight had launched at about 75 °F (24 °C),
while with every flight on the chart every launch below about 65 °F (18 °C)
had seal damage, and the commission's report shows both versions; Feynman's
demonstration was at a televised hearing in February 1986.

### 14.2 How the story maps onto it

| The real lesson | In Frost Morning |
|---|---|
| a seal that cannot spring back in the cold | a pressurised test joint flown into the cold above the air: hot gas gets past its seal, and it comes home scorched (`stiff_seal`) |
| launch-morning air far below anything flown before | dawn at minus 4 °C; the coldest earlier flights were plus 6 and plus 8, both badly scorched |
| the warm damaged flight that clouded the picture (about 75 °F, 24 °C) | flight 4 at plus 24, which Sconce fairly opens the meeting with |
| every cold launch damaged (below about 65 °F, 18 °C) | "every one under plus nineteen came back sooty or worse" |
| the chart of damaged flights only, against the chart of every flight | the two charts at the meeting: Sconce leans on the first, and the second answers it |
| Feynman's iced water | the scorched test seal squeezed and dropped into meltwater: the strongest answer, earned by flying the test well |
| "it worked last time" | Tallow says it aloud at the meeting, on every path that holds the launch |
| engineers overruled under pressure; no villain | Tallow warns; Sconce is a good person under a heavy load, and decides honestly on what is shown |
| the plume at the side of the booster | the injected `joint_leak` on a booster, two seconds after liftoff |
| no escape system | the Long Lantern has an escape tower and a parachute, so the worst ending is survivable |
| the hurry was the danger | you hurry so the launch does not have to |

The game changes the timescale (the real plume came at about a minute; the
game's at two seconds, so a player can react inside a 5-minute story), the
crew (three lantern-folk, not seven people), and the numbers (minus 4 °C rather
than plus 2), while keeping the shape of each lesson. The real-world side of
this table, the 75 °F and 65 °F figures and the plume's timing included, rests
on section 14.1 and is unverified in the same way; the game's side was checked
against `evidence.py`, `tuning.py` and the scripts.

### 14.3 The line the game holds

From [docs/STORY.md](../STORY.md) and the story README, enforced where it can
be by the script lint (`game/content/story/lint.py`):

- **No real names, mission names, places, dates, agencies or vehicles in the
  game**, except in the dedication. The lint rejects `BANNED_TERMS`
  (Challenger, Columbia, NASA, Thiokol, Morton, Boisjoly, McDonald, Feynman,
  Rogers, six of the crew's surnames, Reagan, shuttle, STS, 51-L, SRB, 1986,
  Florida, Kennedy, Canaveral, astronaut, O-ring, and for Red Dust SpaceX,
  Starship, Musk, Apollo, Artemis, Ares, Watney) and the date in
  `BANNED_DATES`, anywhere in a script, comments included.
- **The dedication** is the last lines of the `credits` knot, the only place the
  real event is named: the story is made up and its lesson is not; it is
  dedicated to the seven crew of the Space Shuttle Challenger, lost on 28 January
  1986, and to the engineers who warned about the cold the night before, and to
  everyone who speaks up when it is hard to. It sits directly under a
  `# DEDICATION` comment (approved on 2026-11-29; `# DRAFT` is also accepted for
  drafts), as one block, which is exactly what the lint exempts. Never alter it
  without a person.
- **Nobody dies on screen.** A first missed abort is a retry; the rocket can
  be lost with the crew pulled clear. Since 2026-11-30 a second missed abort
  is the lost ending, *Remembered*: the game cuts away before anything is
  seen, and the ending tells it afterwards in the quiet shop, with no detail
  of what happened and no blame on the apprentice ("This was never yours to
  carry"; Sconce: "I said go, and I will carry it"). It comes nearer the
  real event than anything else in the game, so, like the dedication, its
  words were approved by a person (2026-11-30) and never change without one
  ([DECISIONS.md](../DECISIONS.md) entry 63).
- **No villain.** The antagonist is pressure: the schedule, a planet watching,
  "it worked last time". Nobody is mocked.
- **No likenesses and no imitated real voices.** The cast are flames in jars;
  the voices are synthesised murmurs. The Long Lantern (a core stage, two side
  boosters, a pod with an escape tower) is not shaped like the shuttle.
- **No faces, no hands** for the lantern-folk in anything the player reads.
  The lint's `FaceRule` for Frost Morning rejects `FACE_WORDS`, `HAND_WORDS`
  and `NOD_WORDS` (`story/model.py`): face words, nods, and finger, thumb,
  fist, shrug and shoulder. "Hand" itself is not on the list. The one line
  that used it, Tallow's "None of us has hands" joke in the shop, went in
  Stage 7's rewrite, and the voice guide now keeps hands out of every line.

Red Dust's line: Mars and its two moons are real (the map labels Phobos and
Deimos; the script never names them) and everything else is invented (the
base, the crew, the year, the lander); no real missions, agencies, companies,
people or named places on Mars; the crew's faces are never described (its
`FaceRule` covers narration only); nobody gets hurt (a crash is a puff of
dust, the storm a week indoors).

---

## 15. Saves: what survives quitting

### 15.1 The three files

`game/saves.py` keeps three JSON documents in `saves/` in the project folder
(`config.SAVES_DIR`; the `FAR_LANTERN_SAVES` environment variable overrides
it; a packaged build keeps them in the player's own folder, section 15.4). Writes are atomic (written to `.json.tmp`, then replaced); a missing,
unreadable or wrongly shaped file is treated as absent and never stops the
game.

| File | Holds | Written |
|---|---|---|
| `last_design.json` | `{"design": RocketDesign.to_dict(), "name": NameTag.to_dict()}`: the parts as `part_id`, `gx`, `gy`, `flip`, and the name's `base`, `mark` and `flown` signature | on every workshop edit and rename, on LAUNCH, on the first liftoff of a flight, on leaving the workshop |
| `progress.json` | below | after flights, wakes, goals met, goal changes and every story beat |
| `controls.json` | the Controls page's changes, `Bindings.to_dict()`: `{"version": 1, "keyboard": {...}, "playstation": {...}, "xbox": {...}, "pictures": "auto"}`, only the rows changed from the defaults; read leniently (an unknown action or a bad input is dropped and its default kept) | after every change on the Controls page (`Session.save_controls`) |

```json
{
  "seen_opening": true,
  "logbook": {"flights": 7, "firsts": ["landing:moon", "liftoff", "orbit"], "best_height": 412.0},
  "awake": {"awake": ["moon"]},
  "records": {"goals": {"orbit": 37.25}},
  "goal": "land_moon",
  "stories": {
    "version": 1,
    "records": {"red_dust": {"runs": 1, "endings": ["rescued"], "last_ending": "rescued",
                             "best": 142.0, "best_by_ending": {"rescued": 142.0}}},
    "current": null
  }
}
```

`stories.current`, when a run is paused, is a `StoryState.to_dict()`:
`version` (2), `story`, `beat`, `clock` (`left`, `running`, `announced`),
`elapsed`, `finished`, `vars`, `evidence`, `quests` and `ending`. Loading never trusts it blindly: the
clock's length comes from tuning, unknown stories and endings are dropped, and
evidence variables are rebuilt from the evidence list.

### 15.2 What is kept in memory only

`Session` fields that are not saved: `clock` (real seconds since start, for
cloud drift), `flights` (flights this run; the key hints go after three),
`title_shown` (the big title has had its moment), `borrowed` (the workshop
rocket came from `--preset` or `--design`, so it is not written until the
player edits it), and `story` (the run being played).

### 15.3 Which runs touch the files

`App._start_session`, first match wins:

1. `AppOptions(saves_dir=DIR)` (tools only): files in `DIR`.
2. `--fresh`: memory only.
3. `--frames` or `--hidden`, unless `FAR_LANTERN_SAVES` is set: memory only.
4. Otherwise `$FAR_LANTERN_SAVES`, else `saves/`.

To start over as a player, delete the `saves/` folder. There is no in-game
reset, and no save slot choice.

### 15.4 The packaged build's folder

A packaged build (PyInstaller, `paths.is_frozen()`) never writes inside the
app. Everything it writes goes to one per-user folder, `paths.user_data_dir()`:

| Computer | Folder |
|---|---|
| macOS | `~/Library/Application Support/Far Lantern/` |
| Windows | `%APPDATA%\Far Lantern\` |
| Linux | `$XDG_DATA_HOME/far-lantern/`, else `~/.local/share/far-lantern/` |

In it:

| What | Where | Written |
|---|---|---|
| The three save files | `saves/` | as in section 15.1 |
| `F12` pictures | `captures/` | on `F12` |
| A crash note | `crash_<date>_<time>.txt` (`paths.crash_note_path`) | when the game stops on an error: the traceback, the scene and frame it was in, the computer, Python and the flags. A box ("Far Lantern had to stop", `strings.CRASH_TITLE`) names the file. When no OpenGL 3.3 window could be opened, the box says so instead (`strings.CRASH_NO_GL`) |
| `faulthandler.log` | (`paths.fault_log_path`) | only if Python itself falls over (a hard crash with no Python error) |

A run from source writes no crash note: it prints the error in the terminal
and the box says so (`strings.CRASH_NOTE_TERMINAL`). A scripted run
(`--frames`, `--hidden`) lets the error through, as a tool expects
(`main.py`; DECISIONS entry 74). To start over in a packaged build, delete
that folder's `saves/`.

---

## 16. Sound

Every sound is synthesised with numpy when the game starts (about 0.3 s;
`game/audio/`). Nobody has heard it yet; it was checked by numbers and
spectrograms.

- **One-shots** (`oneshots.py`): click, place, remove, error, launch, stage,
  booster_drop, touchdown_soft, touchdown_hard, crash, awaken (a rising
  arpeggio), toast, relight (a match strike), snuff (the flame going out),
  rumble (Warm Ground's Marmalade waking: a deep thump and a long low roll),
  tick (a story clock threshold in a talking scene, and the optional landing
  tick, `config.AUDIO_LANDING_TICK`, off by default), and the flight's later
  moments (`oneshots_flight.py`): chute_open (a canopy catching the air),
  escape_fire and escape_jettison (the escape tower), fuel_out (an engine
  running dry) and leak (Frost Morning's seal, a hiss to the break-up).
- **Continuous layers** (`loops.py`), mixed every frame from `AudioState`:
  the engine and its hull rumble, the wind (dynamic pressure), a quiet warm
  ambience (`pad`), and the orbit sound: an uneasy interval while sub-orbital
  that resolves into a chord once the low point clears the air
  (`config.AUDIO_ORBIT_RESOLVE`). Every pitch is tuned from E flat 3
  (`AUDIO_ROOT_HZ` = 155.56 Hz), the key the six music tracks share.
- **Murmur voices** (`murmur.py`): story dialogue chirps a syllable every few
  characters as the line types, pitched and paced per speaker and mood,
  deterministic per line id.

The music is six bundled tracks, picked by `game/music.py` (the menu,
workshop and free flight play *Lanterns in the Drift*; each story its own; a
failed flight and Frost Morning's ending *Drift Toward Stillness*), with M on
the lid for music on or off. There is no volume setting in the game;
`--no-audio` silences a run, and hidden runs are always silent.

---

## 17. How the code is organised

The reader's map; the deep version, with every interface, is
[architecture_advanced.md](architecture_advanced.md), and module ownership is
in [docs/ARCHITECTURE.md](../ARCHITECTURE.md).

```
main.py                  flags -> game.app.run(AppOptions)
game/app.py              window, GL context, main loop, scene registry (SCENES), Esc rule, the Session
game/config.py           cross-module numbers and the feature switches
game/theme.py            colour and font roles (Sprue and Decals is ACTIVE)
game/visuals.py          how a world looks, shared by the sim and the renderer
game/saves.py            the three JSON save files
game/sim/                the simulation: pure Python, no pygame, deterministic, tested headless
game/render/             moderngl pipeline: HDR scene, worlds, atmospheres, bloom, particles, sprites
game/art/                procedural rocket-part sprites and the pad
game/ui/                 every interface surface: the kit, HUD, workshop, cards, menu, dialogue, portraits,
                         the Controls page, the controller button pictures (glyphs.py)
game/input/              one table of controls: actions, default keys and pad buttons, Bindings, the pads,
                         the last device used (no README; its notes are the package docstring)
game/audio/              synthesised sound and murmur voices
game/content/            the hook, goals, the report's rules, names, every player-facing string
game/content/story/      the story engine, the four stories as data, the .story scripts, their labels
game/scenes/             where the modules meet: menu, workshop, flight, story scenes and director
tests/                   pytest, headless
tools/                   smoke runs, screenshot tools, reports, the script lint
assets/fonts/            the bundled font and its licence
assets/music/            the six bundled music tracks and their covers
docs/                    the documents (this handbook is docs/handbook/)
```

The rule that holds it together: **the modules do not talk to each other.**
The sim reports what happened as `SimEvent`s and never calls rendering, audio
or content. The UI and audio layers never import the sim. The content layer
may use the sim's types and tables (`SimEvent`, `SolarSystem`, the part
catalogue, the pad angles), as [docs/ARCHITECTURE.md](../ARCHITECTURE.md)
section 2 allows, but never steps it. A scene reads the `World`, fills plain
dataclasses (`HudState` from `game/ui`, `AudioState` from `game/audio`,
`LanternInput` and the report's `Sample` from `game/content`; the filling is
all in `game/scenes/hud_feed.py`) and hands them over. One known exception:
`game/ui/dialogue.py` and `game/ui/evidence.py` import story text and data
from `game.content.story`.

**Where to look for a behaviour:**

| To change | Look in |
|---|---|
| what a key does in flight | `game/scenes/flight_controls.py` (`act`); the default keys and pad buttons are `game/input/defaults.py`, and a player changes them on the Controls page |
| what an event looks or sounds like, and its toast | `game/scenes/flight_effects.py` (`on_<event>`) |
| any player-facing sentence | `game/content/strings.py`; story labels in `game/content/story/text.py`; dialogue in `game/content/story/scripts/*.story`; part and world names in `game/sim/parts.py` and `system_gen.py`; the workshop's placement and warning sentences in `game/sim/design.py` |
| a part or a world | the data rows in `game/sim/parts.py`, `game/sim/system_gen.py` |
| physics numbers | the Simulation section of `game/config.py` |
| camera, controls, effects, report pacing | `game/scenes/tuning.py` |
| the hook, report thresholds, goals, the candle | `game/content/tuning.py` |
| story clocks, sites, limits, budgets | `game/content/story/tuning.py` |
| a story's beats, quests, objectives, radio triggers | `game/content/story/stories/<story>.py` |
| the card's rules | `CRASH_RULES`, `LANDED_RULES` in `game/content/report.py` |
| the flight report's pacing and the adrift rule | `game/scenes/flight_report.py` |
| what state survives a scene change | `game/scenes/session.py` |
| the menu | `game/scenes/menu.py`, `game/ui/menu.py` |
| interface sizes and labels | `game/ui/style.py`; pieces in `game/ui/kit.py` |
| colours | roles in `game/theme.py` (world palettes in `game/visuals.py`, particles in `game/render/particles.py`) |

---

## 18. Switches, commands and checks

### 18.1 Feature switches (`game/config.py`)

| Switch | On (default) | Off |
|---|---|---|
| `HOOK_AWAKEN` | worlds start dormant and wake when landed on | every world starts awake |
| `HOOK_LANTERN` | the flame in its jar | no flame, no jar |
| `FLIGHT_CLOCK` | free-flight goals, the clock decal and the candle | no clock, the plain flame |
| `FLIGHT_REPORT` | slow motion and the card | toasts only (the logbook is still kept) |
| `COLD_OPEN` | a first-timer's free flight goes straight to the pad | free flight always opens the workshop |
| `STORY_MODE` | the menu offers STORY | story mode hidden (and so the tutorial's kit 0); `--story` accepts nothing |
| `TUTORIAL` | kit 0, LEARN TO FLY, on the lid and first on the picker; highlighted for a first-time player | no kit 0, and the picker lists only Frost Morning, Red Dust and Warm Ground. `--story round_before_tea`, the story smoke and the tests still have the story |
| `CONTROLLER` | PlayStation and Xbox pads, their button pictures and the last-device rule | the keyboard and mouse only, and no controller code starts |
| `PAUSE` | the first Esc in a flight, or leaving the window, holds the game | nothing pauses: the first Esc shows the note again |

### 18.2 The command line (`main.py`)

| Flag | Does |
|---|---|
| `--scene NAME` | open `flight`, `build`, `menu`, `stories`, `story` or `controls` (`story_flight` needs a run in progress, so `main.py` refuses it; use `--story`) |
| `--story NAME` | start `frost_morning`, `red_dust`, `io_eruption` (Warm Ground) or `round_before_tea` at once (resumes a paused run) |
| `--preset NAME` | jump to a flight situation: `pad`, `ascent` (the autopilot flies a gravity turn; touch a key to take over), `orbit` (200 m round Earth), `moon` (60 m round the Moon, Explorer, lower stage dropped), `landed` (standing on the Moon, which wakes), `map` (in orbit, map view), `crash` (falling toward the pad with dry tanks; run 480 frames to see the card) |
| `--design NAME` | Starter, Explorer or Hopper (shown, not saved until edited); another name is a usage error before the game starts |
| `--seed N` | solar-system seed (default 7) |
| `--size WxH` | window size, at least 320x200. Without it a played run opens at 1600x900 (`config.WINDOW_SIZE`), or the largest of `config.WINDOW_SIZES` that fits the screen (`game/window_size.py`, DECISIONS entry 73); a scripted run is never fitted to the screen: 1600x900 unless `--size` says otherwise |
| `--frames N` | run N fixed 1/60 s frames, then exit and print timings |
| `--screenshot PATH` | save a PNG of the last frame (needs `--frames`) |
| `--hidden` | no visible window, silent (needs `--frames`) |
| `--no-audio` | no sound |
| `--fresh` | ignore the save files and write none |

### 18.3 Checks

Always the project venv, never a global Python:

```bash
.venv/bin/python -m pytest tests -q                       # every headless test
.venv/bin/python tools/smoke.py --out DIR                 # free flight end to end, hidden; prints SMOKE OK
.venv/bin/python tools/story_smoke.py --out DIR           # every story to every ending, hidden; prints STORY SMOKE OK
.venv/bin/python tools/story_lint.py                      # the script lint
.venv/bin/python tools/shots.py --out DIR                 # a PNG per preset, the workshop, the menu, the picker
.venv/bin/python tools/pad_smoke.py --out DIR             # the game played from posted controller events; prints PAD SMOKE OK
.venv/bin/python tools/controls_table.py --markdown       # every control's keys and pad buttons, as tables
.venv/bin/python tools/sim_report.py                      # the tables in sections 4 and 10
.venv/bin/python main.py --preset orbit --frames 120 --hidden --screenshot /tmp/shot.png
```

Never open a visible window from a script or a test; look at the PNGs.

---

## 19. Documents that lag the code

Read with care; the code is right where these disagree. Checked again on
2026-11-28 after the tutorial was added: the rows this table used to hold
(README.md, the scenes, UI and PHYSICS documents, STORY.md and PRODUCT.md
saying there was no menu, eleven parts, no parachute, no playable story, or
the old clock lengths) have been fixed in those documents. What still lags:

| Where | Says | The code |
|---|---|---|
| `PRODUCT.md` | principles written before the jam theme | the game as this handbook describes it |

The live list is in [AGENTS.md](../../AGENTS.md) section 11.

---

## 20. What the game does not have yet

So that nobody looks for them: the tutorial (Round Before Tea) teaches
flying only, so nothing teaches the workshop, staging, the map or a trip to a
moon; no about page; no rumble, light bar or touchpad on a controller (no
real controller has been tried yet); no settings, volume or
window resize; no pause outside a flight; no in-game way to reset saves or
pick a save slot; no confirmation before `R`, `B` or Esc-Esc; names cannot be typed. Plans for
these are in [tocome.md](tocome.md).

---

## 21. Glossary

| Word | Meaning |
|---|---|
| high point, low point | apoapsis and periapsis: the highest and lowest points of the predicted path, shown as HIGH and LOW |
| prograde, retrograde | along, and against, the direction of travel |
| pull, sphere of influence | the region where one world's gravity is the one that counts |
| stage | the part of the rocket below a decoupler; Space lets it go |
| delta-v | how much the rocket can change its speed with the fuel it has, in m/s |
| TWR | thrust divided by weight; above 1 it can lift off |
| rails warp | time warp at 10x and above, where the orbit is computed by formula |
| the line | the trajectory line |
| beat | one step of a story: a scene, a flight or the card |
| knot | a named block of a `.story` script |
| quest | a story flight as data: rocket, start, objectives, failures, radio |
| sandbox session | the throwaway session story flights fly in, so they never touch free-flight progress |
| K | the whole-number scale of the interface's pixel grid |
| kit, sprue, decal | the visual world: kit boxes, plastic part frames, waterslide stickers |
