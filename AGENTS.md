# Far Lantern: instructions for coding agents

This file is for any coding agent (Claude, or an agent on another platform)
and for any engineer who works on this project without supervision. It is
the canonical set of working instructions. `CLAUDE.md` imports it, so the
two cannot drift; change the rules here, not there.

Everything below was checked against the code on 2026-11-29: every command
was run (hidden) and every path exists. Where a document and the code
disagree, the code wins.

## Contents

1. [The project in one minute](#1-the-project-in-one-minute)
2. [Read first](#2-read-first)
3. [Set up](#3-set-up)
4. [Commands](#4-commands)
5. [Rules that are easy to break](#5-rules-that-are-easy-to-break)
6. [Checking visual work](#6-checking-visual-work)
7. [Driving the game from a script](#7-driving-the-game-from-a-script)
8. [Working alongside other agents](#8-working-alongside-other-agents)
9. [Picking up a roadmap item, and what done means](#9-picking-up-a-roadmap-item-and-what-done-means)
10. [Documentation map](#10-documentation-map)
11. [Gotchas](#11-gotchas)
12. [Changing this file](#12-changing-this-file)

## 1. The project in one minute

**Far Lantern** (working title) is a cozy 2D rocket-building and spaceflight
game for a 48-72 hour game jam. The jam theme is **Be Fast**
([docs/THEME.md](docs/THEME.md)).

- The game opens on a **menu** drawn as the lid of a model-kit box:
  `0` LEARN TO FLY (the tutorial, highlighted for a first-time player),
  `1` FREE FLIGHT, `2` STORY, a small `C` CONTROLS row, `Esc` twice quits.
- **Free flight.** Build a rocket in the workshop, which is the launch pad
  itself, then fly real orbits at toy scale round a pocket-sized Solar
  System: the Sun, Mercury, Earth and the Moon, Mars, and Jupiter with Io
  and Europa (the home world, Earth, has a radius of 1 km). Every goal is
  timed against a par.
  The pilot is a lantern flame in a jar that doubles as an instrument and is
  now a candle burning down. Landing on a sleeping world wakes it. A crash
  or a landing brings a kind report card.
- **Story mode.** Four stories of at most about 5 minutes each, against a
  clock, by any route. *Round Before Tea* is the tutorial: a first flight
  taught over the radio, once round Earth (or twice, on Gauge's dare) and
  home before the tea is poured (kit 0). *Frost Morning* is a fictional
  story that carries the real lessons of the 1986 Challenger loss. *Red
  Dust* is a rescue on Mars in an invented 2042. *Warm Ground* is a rescue
  from a camp on Io, beside a waking volcano, in an invented 2071. Each has
  a best ending and kinder ones; Frost Morning, Red Dust and Warm Ground
  also have a lost ending (*Remembered*, *Still Calling*, *A Light Left
  On*), never shown and told afterwards (rule 14). Choices carry into later
  scenes. Dialogue lives in `.story` scripts.
- **Controls.** The keyboard and mouse, or a PlayStation or Xbox
  controller. The last device used decides which key or button every hint
  shows. Every key goes through one table of controls (`game/input/`), which
  the player can change on the Controls page.
- **Look.** The interface is pixel art in one visual world, *Sprue and
  Decals* (plastic model kits), drawn on one integer pixel grid. The worlds
  and rockets are drawn by a moderngl HDR renderer. Everything is drawn by
  code and every sound is synthesised; the one bundled file is the font
  Jersey 10 (SIL Open Font License).
- **Stack.** Python 3.12, pygame-ce 2.5.8, moderngl 5.x, numpy 2.x,
  pytest. Desktop only, OpenGL 3.3 core. Developed on macOS (Apple silicon);
  no other machine has been tried.
- **Status.** The whole game runs and is checked by scripts and hidden
  screenshots: about 1800 tests (the count grows), an end-to-end smoke, a
  story smoke that plays all four stories to every ending, and a pad smoke
  that plays with a synthetic controller. No person has played it, listened
  to it or tried a real controller.
- **Version control.** The project is a git repository (branch `main`, first
  commit 2026-11-28, on GitHub). Work on a branch of your own and open a pull
  request; a person merges into `main` (section 8).

It is an original game. Take inspiration from the rocket-sandbox genre only,
never the names, characters, art or interface of an existing game.

## 2. Read first

In this order, before changing anything:

1. This file.
2. [docs/handbook/README.md](docs/handbook/README.md): the map of every
   document, and which to read for which job.
3. [docs/handbook/explanation.md](docs/handbook/explanation.md): what the
   player sees and does, screen by screen, and every story.
4. [docs/handbook/architecture_advanced.md](docs/handbook/architecture_advanced.md)
   and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the code fits
   together; ARCHITECTURE section 4 holds the frozen interfaces.
5. [docs/DECISIONS.md](docs/DECISIONS.md): why things are the way they are.
   Add an entry when you change a choice.
6. The README beside the code you will touch: `game/<module>/README.md`
   (`game/sim` has none; its notes are [docs/PHYSICS.md](docs/PHYSICS.md).
   `game/input` has none; its notes are the docstring of
   `game/input/__init__.py`).
7. For story work: [docs/STORY.md](docs/STORY.md) and
   [game/content/story/README.md](game/content/story/README.md) (the script
   format, the voice guides and the line we hold).
8. For interface work: [.impeccable/surfaces/game-ui.md](.impeccable/surfaces/game-ui.md)
   (the direction contract), [PRODUCT.md](PRODUCT.md), and the visual system
   reference [DESIGN.md](DESIGN.md) at the root (tokens and components;
   `game/theme.py` and `game/ui/kit.py` are the code it describes).
9. For new features: [docs/handbook/tocome.md](docs/handbook/tocome.md)
   (section 9 below says how to pick an item up).

[README.md](README.md) says only how to run the game. Section 11 lists the
documents known to lag the code.

## 3. Set up

The project venv already exists at `.venv/`. Always use it, never a global
Python. To make it from scratch:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`requirements.txt` pins pygame-ce 2.5.8, moderngl `>=5.13,<6` (moderngl 6 is
an incompatible rewrite), numpy `>=2.0` and pytest `>=8`. Do not upgrade or
add a package without asking the user. The game needs a GPU with OpenGL 3.3.

## 4. Commands

Run every command from the project root. `$OUT` below is a scratch folder
outside the project (for example `/tmp/fl`); never point it into the
project. Times were measured on an Apple M3 Pro while other agents were
also running, so treat them as rough.

### Play (for a person)

```bash
.venv/bin/python main.py                      # the menu: 0 LEARN TO FLY, 1 FREE FLIGHT, 2 STORY, C CONTROLS, Esc twice quits
.venv/bin/python main.py --fresh              # play as a first-time player; saves are neither read nor written
.venv/bin/python main.py --story red_dust     # start a story at once: frost_morning, red_dust, io_eruption or round_before_tea
.venv/bin/python main.py --scene build        # open the workshop
.venv/bin/python main.py --preset orbit       # jump to a flight situation
```

These open a visible window and a normal run writes `saves/`. An agent never
runs them like this; add `--hidden --frames N` (below).

| Flag | Does |
|---|---|
| `--scene NAME` | Open a scene: `flight`, `build` (the workshop), `menu`, `stories` (the menu on its story picker), `story`, `controls` (the Controls page). Default: the menu |
| `--story NAME` | Start a story: `frost_morning`, `red_dust`, `io_eruption` (Warm Ground) or `round_before_tea` (the tutorial; it starts with `TUTORIAL` off too). Cannot be combined with `--scene` or `--preset` |
| `--preset NAME` | A flight situation: `pad`, `ascent`, `orbit`, `moon`, `landed`, `map`, `crash` |
| `--design NAME` | A starter rocket: `Starter`, `Explorer`, `Hopper`. Another name is refused before the game starts; an error after the flags are checked is a crash (a box, and a crash note in a packaged build; DECISIONS entry 74) |
| `--seed N` | Solar-system seed (default `config.DEFAULT_SEED`, 7) |
| `--size WxH` | Window size, at least 320x200. Default 1600x900 (`config.WINDOW_SIZE`), or for a person playing on a smaller screen the largest of `config.WINDOW_SIZES` that fits (`game/window_size.py`, DECISIONS entry 73); a scripted run is never fitted to the screen: 1600x900 unless `--size` says otherwise |
| `--frames N` | Run N frames at a fixed 1/60 s each, then exit and print timings |
| `--screenshot PATH` | Save a PNG of the last frame (needs `--frames`) |
| `--hidden` | No visible window, no sound (needs `--frames`) |
| `--no-audio` | No sound |
| `--fresh` | Ignore the save files and write none |

### Check (for agents)

| Command | What it does | Success prints | Time |
|---|---|---|---|
| `.venv/bin/python -m pytest tests -q` | Every headless test (80 test files) | `134 failed, 1674 passed` on 2026-12-05 (the count grows). The 134 are stale tests that fail on `main` too: in `test_story_lint.py`, `test_story_lint_words.py`, `test_story_lint_meeting.py`, `test_story_round_before_tea.py`, `test_story_director.py` (2), `test_story_ui.py` (2), `test_story_runner.py`, `test_ui_report.py` and `test_menu_tutorial.py`. Any other failure is yours | 30 to 90 s (93 s on 2026-12-04 beside a story smoke) |
| `.venv/bin/python tools/smoke.py --out $OUT/smoke` | The whole free-flight loop in one hidden window: menu, story picker, workshop clicks, launch, autopilot to orbit, warp, a landing that wakes a moon, a crash, R, B, the saved design reloads. 18 PNGs, save files in `$OUT/smoke/saves` | `SMOKE OK`, then a frame-time table per stage. On failure: `SMOKE FAILED in stage '...'` and exit 1 | 25 to 50 s |
| `.venv/bin/python tools/story_smoke.py --out $OUT/story` | All four stories to every ending with scripted players: 27 runs, one module per story in `tools/story_runs/` (`RUNS`; a new story adds its own `<story id>.py` and nothing else). Frost Morning: `frost_held`, `frost_records`, `frost_pulled`, `frost_too_late`, `frost_lost`, `frost_lost_moss`. Red Dust: `red_rescued`, `red_heavy`, `red_hop`, `red_walk`, `red_apart`, `red_hop_storm`, `red_snug`, `red_grounded` (W held to the ground as the storm comes: it stays put), `red_silence`. Warm Ground: `io_data`, `io_lifted`, `io_tight`, `io_sheltered`, `io_grounded` (she wakes as the legs touch, the pilot's W still on: "Stay put", and every frame of the hold checks the lander stays put), `io_late` (the camp let go by three times, each card flying the run-in again by itself), `io_ash`, `io_hale`. The tutorial: `tea_home`, `tea_twice`, `tea_out`, `tea_twice_out`. A timed run over 5 minutes fails, and `tea_home` over 4 | A line per beat as it plays, then one line per run (ending, run time, clock left, beats, frames, PNGs), `pictures in ...` and `STORY SMOKE OK`. On failure: `STORY SMOKE FAILED: ...` and exit 1 | about 8 to 15 min (estimated from each story's runs on 2026-11-30); all 26 then in one go took 30 min on 2026-12-05 with `--no-shots`, beside pytest and other agents; `--only NAME` for one run |
| `.venv/bin/python tools/pad_smoke.py --out $OUT/pad` | The game played with a synthetic PlayStation pad from posted controller events only, in one hidden window at 1280x720: the menu, lighting the engine and steering, pausing with Options and carrying on with Cross, the crash card, placing a part in the workshop, a story line and a choice, a story call-out, the story card, unplugging. 12 PNGs with the pad's pictures. `--style xbox` plugs in an Xbox pad, `--size WxH` changes the window | A line per stage, `N frames` (1029 by default), `PAD SMOKE OK`. On failure: `PAD SMOKE FAILED in stage '...'` and exit 1 | 7 s |
| `.venv/bin/python tools/controls_table.py --markdown` | The controls tables, read from the default bindings (`game/input/defaults.py`): every action's keys and its PlayStation and Xbox buttons. Without `--markdown`, plain text | The tables, ready to paste into `game/scenes/README.md`'s "Controls" | instant |
| `.venv/bin/python tools/story_lint.py` | Parse and lint every `.story` script (or the files given) | `story lint: 4 script(s), no problems`. Problems print as `file:line: message`, exit 1 | instant |
| `.venv/bin/python tools/shots.py --out $OUT/shots` | One PNG per preset plus the workshop, the menu and the story picker, each through the real `main.py` in its own hidden process, and `sheet.png` | One `ok NAME ...` line per shot, `contact sheet: ...`, `average CPU per frame across presets: N ms (target: under 8 ms)` | 35 s |
| `.venv/bin/python main.py --preset orbit --frames 120 --hidden --screenshot $OUT/shot.png` | One situation, one frame saved | `saved PATH`, then `frames 110 (after 10 warm-up)  update ... ms  draw ... ms ...` | 3 s |
| `.venv/bin/python tools/ui_sheet.py --out $OUT/ui` | The kit pages, HUD, workshop and card sheets at 1600x900, 1280x720, 1024x576 and 1920x1080 (files for sizes other than 1600x900 get the size as a suffix) | `saved PATH` lines; `--bench` adds `HUD update+draw at WxH: N ms per frame (budget 1.5 ms)` | 5 s |
| `.venv/bin/python tools/parts_sheet.py --out $OUT/parts` | Contact sheets of every part's albedo, normal and emissive maps, rockets, the pad, icons | `wrote PATH` lines, `contract checks: all passed` | 13 s |
| `.venv/bin/python tools/render_showcase.py --out $OUT/render` | Eight renderer compositions with fake data, and a benchmark. `--check` runs a geometry self-check instead | `saved PATH`, `bench pad ... ms per frame`. With `--check`: `self-check passed` | 5 s |
| `.venv/bin/python tools/audio_check.py --out $OUT/audio` | Builds the synthesised sound bank, checks every clip by numbers, writes WAVs and spectrograms. Never makes a sound (`--listen` is for a person) | `All hard checks passed.` Exit 1 on a hard failure | 10 s |
| `.venv/bin/python tools/sim_report.py` | The system, part and design tables from the data. `--fly` flies the test missions, `--fly --missions` only the story ones, `--markdown` prints tables to paste into [docs/PHYSICS.md](docs/PHYSICS.md) | The tables, then `Physics step 8.33 ms. Warp levels ...` | instant |

Useful options: `tools/shots.py --only menu,build,pad --size 1920x1080
--prefix fhd_` (names: `build`, `menu`, `stories`, and every preset),
`tools/story_smoke.py --only red_rescued --size 1024x576 --no-shots`,
`tools/smoke.py --no-shots`. Each tool's docstring has the full list
(`tools/story_runs/__init__.py` says how to write a story's runs).

When `--out` is left off, the tools write under the system temp folder
(`<tmp>/far_lantern/build/...`, `tools/pad_smoke.py` in
`<tmp>/far_lantern/build/pad_smoke`; `tools/audio_check.py` uses
`<tmp>/far_lantern_audio_check`) or the folder named by an environment
variable: `FAR_LANTERN_SMOKE_OUT` (both smokes, the same folder),
`FAR_LANTERN_SHOTS_OUT`, `FAR_LANTERN_UI_OUT`, `FAR_LANTERN_ART_OUT`,
`FAR_LANTERN_RENDER_OUT`.

### The feature switches

Nine switches in [game/config.py](game/config.py) turn the theme- and
hook-dependent features off:

| Switch | Off means |
|---|---|
| `HOOK_AWAKEN` | Every world starts awake |
| `HOOK_LANTERN` | No flame and no jar |
| `FLIGHT_CLOCK` | No timed goals, no clock decal, the plain flame instead of the candle |
| `FLIGHT_REPORT` | No slow motion and no report card after a crash or landing (toasts only) |
| `COLD_OPEN` | FREE FLIGHT always opens the workshop, never the pad |
| `STORY_MODE` | The menu offers no STORY (and so no LEARN TO FLY) |
| `TUTORIAL` | No kit 0 (LEARN TO FLY) on the lid and no tutorial on the story picker: the menu as it was. The story itself, `--story round_before_tea`, the story smoke and the tests still have it. It needs `STORY_MODE` |
| `CONTROLLER` | The keyboard and mouse only: no controller code starts and no pad is read, so the hints keep to the keyboard's keys |
| `PAUSE` | Nothing pauses: the first Esc in a flight shows the note again, and leaving the window keeps the flight and the sound running |

The aim is that pytest and the smoke stay green with any switch off, alone or
together. Measured again on 2026-11-28, after the tutorial was added (1133
tests), by turning switches off in a scratch copy of the project and running
the full suite: with `TUTORIAL` off, 1133 passed and `SMOKE OK` (and again
after the tutorial's review fixes, at 1162 tests: 1162 passed, `SMOKE OK`); with
`STORY_MODE` off, 1117 passed and 16 skipped, `SMOKE OK`; with
`FLIGHT_CLOCK` off, 1132 passed and 1 skipped; with all seven off, 1109
passed and 24 skipped, `SMOKE OK`. No test failed. (The earlier
measurement, at 1025 tests, found `HOOK_AWAKEN`, `HOOK_LANTERN`,
`FLIGHT_REPORT` and `COLD_OPEN` green alone; they were not re-run alone.)
Those measurements were taken before `CONTROLLER` existed, so "all seven
off" means every switch but `CONTROLLER`. Stage 7.5b (2026-11-28) measured
`CONTROLLER` off alone: 1270 passed and `SMOKE OK`. A
test you add should skip or adapt when its switch is off, as
`tests/test_content_hook.py` does.

## 5. Rules that are easy to break

Each rule says where it lives in the code. The one-way dependency picture is
in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) section 1.

1. **The simulation is pure.** `game/sim` imports only the standard library,
   numpy, `game.config` and `game.visuals`: never pygame, moderngl, or
   another `game` package. It is deterministic for a seed and an input and
   tested headless. It reports what happened with `SimEvent`s
   (`game/sim/events.py`); it never calls rendering, audio or content.
   Consumers ignore event kinds they do not know.
2. **The theme and the hook live in `game/content/`**, behind a switch in
   `game/config.py` (section 4). Story mode's engine, data and words live in
   `game/content/story/`; its screens are `game/scenes/story*.py`,
   `game/scenes/menu.py` and `game/ui/dialogue.py`, `portraits.py`,
   `evidence.py`, `story_card.py`. The hook's pieces that live elsewhere are
   listed in [game/content/README.md](game/content/README.md#swapping-the-hook).
3. **Player-facing text goes in `game/content/strings.py`.** The exceptions,
   and do not add more:
   - part names and descriptions are rows in `game/sim/parts.py`; world names
     are rows in `game/sim/system_gen.py`;
   - `RocketDesign.can_place`, `validate` and `stats` (`game/sim/design.py`)
     return ready-made sentences;
   - the UI's default labels are `LABELS` in `game/ui/style.py`, overridden
     through `strings.HUD_LABELS`, `strings.BUILDER_LABELS` and the report
     label dicts;
   - story dialogue is in `game/content/story/scripts/*.story` and story
     labels in `game/content/story/text.py` (DECISIONS entry 35).

   A sentence that names a key writes it as a key word, `{key:ACTION}` (for
   example `{key:stage} lights the engine`), never a bare key name.
   `game/content/key_words.py` fills it with the key or button of the device
   in use: `strings.KEY_WORDS` for keys ("Space", "the full stop key") and
   `strings.PAD_WORDS` for each pad's buttons ("Cross", "RT"). The Controls
   page's line for each action is `strings.ACTION_LABELS`.
4. **State that must survive a scene change goes in `app.session`**
   (`game/scenes/session.py`), never in a scene. That includes the story run
   being played (`session.story`), its saved progress (`session.stories`) and
   the controls (`session.bindings`).
5. **Colours and fonts come from roles in `game/theme.py`**, never literals.
   The active theme is `SPRUE_AND_DECALS`; the earlier roles (`ui_text`,
   `ui_accent`, ...) are mapped onto it. Text drawn straight onto the world
   uses `sky_ink` or `sky_ink_soft`. The one hot red (`hot`) is rationed to
   what is burning or acting now. World palettes are in `make_visual`
   (`game/visuals.py`); particle colours are the tables at the top of
   `game/render/particles.py`.
6. **The interface is drawn on the kit's pixel grid.** `game/ui/kit.py`
   draws in logical pixels and scales by a whole number
   `K = max(1, int(window_height / LOGICAL_HEIGHT + 0.5))` (`kit.k_for`,
   `LOGICAL_HEIGHT = 380`): 2 at 1600x900 (the default, 800x450 logical),
   1280x720 (640x360) and 1024x576 (512x288); 3 at 1920x1080 (640x360).
   Lay out in logical pixels with the kit's
   pieces (`kit.Pen` and its `decal`, `readout`, `keycap`, `callout`,
   `sprue`, `roundel`; `kit.clock`, `kit.sheet`, `kit.lid`). A controller's
   button pictures are code-drawn glyphs (`game/ui/glyphs.py`):
   `kit.keycap` and `hud_parts.small_key` draw one for a label that starts
   with `pad:`. No
   antialiasing, gradients, blur, glass or soft shadows; every K x K block is
   one colour (`tests/test_ui_hud_pixels.py` checks the HUD). Text is the
   pixel face (`fonts.pixel_face(k)`); big numbers and titles are code-drawn
   stencil glyphs (`game/ui/stencil.py`). Call-outs and notes over the
   world or the workshop mat go on small paper plates
   (`game/ui/callouts.py`). The centre of the frame belongs to the world;
   the interface lives on edge strips. The full contract is
   [.impeccable/surfaces/game-ui.md](.impeccable/surfaces/game-ui.md). The
   rockets and worlds are drawn by the GPU renderer and are not pixel art.
7. **Tunable numbers never go inside logic.**
   - Cross-module numbers and the switches: `game/config.py`. Each module may
     add constants in its own section; do not rename or remove another
     module's constants.
   - Data rows: parts in `game/sim/parts.py` (`CATALOG`, `PALETTE_ORDER`),
     worlds in `game/sim/system_gen.py` (`SYSTEM` for the Solar System,
     `RED_DUST`, both listed in `SYSTEMS`), story rockets and starts in
     `game/sim/missions.py` (`MISSION_STARTS`), every action's default keys
     and pad buttons in `game/input/defaults.py`.
   - A module's own numbers: its tuning file (`game/scenes/tuning.py`,
     `game/content/tuning.py`, `game/content/story/tuning.py`,
     `game/audio/tuning.py`, `game/input/tuning.py`, `game/ui/style.py`,
     `game/art/style.py`), or a
     commented table at the top of the module, as `game/render/particles.py`,
     `game/ui/kit.py`, `game/scenes/menu.py`, `game/ui/menu.py`,
     `game/scenes/story.py`, `game/scenes/story_director.py`,
     `game/scenes/story_overlay.py` and `game/audio/murmur.py` do.
8. **Units are metres, seconds, kilograms, radians.** World +y is up. A
   vessel with `angle = a` points its nose along `(cos a, sin a)`. Screen
   space is pixels, origin top left, +y down.
9. **No downloaded assets.** Art is procedural and sound is synthesised. The
   only bundled file is `assets/fonts/Jersey10-Regular.ttf` with its licence
   `Jersey10-OFL.txt`; it is first in the font chains in `game/theme.py`
   (`PIXEL_FONT`), and system fonts are only a fallback. Adding any other
   file (a font, a sound, an image) needs the user's approval first, naming
   the file, its source, its licence and its size.
10. **Shaders are `#version 330`.** macOS gives OpenGL 4.1 core and rejects
    ES and legacy versions. Stay on moderngl 5.x.
11. **Frozen interfaces.** The signatures in
    [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) section 4 are what other
    modules code against. Add optional extras freely; change a listed
    signature only together with that section, and say so in your report.
12. **Story scripts.** After any edit to a `.story` file or to
    `game/content/story/`, run `tools/story_lint.py` and
    `tools/story_smoke.py`. Numbers said aloud must agree with
    `game/content/story/tuning.py` (the clocks are `CLOCK_S`: DAWN IN 02:30,
    STORM IN 03:45, ERUPTION IN 03:00, TEA IN 03:30; they run only in flight
    and hold while people talk, DECISIONS entry 48, except where a scene
    says `@spend SECONDS`). Time warp spends a clock, except in
    Round Before Tea's flights (`Flight.warp_spends_clock` False: real
    seconds). Frost Morning's dawn clock bounds only the flying before the
    meeting; the meeting stops it. Every story, played start to finish by
    someone new to it, takes at most 5 minutes (`RUN_TIME_MAX_S`, DECISIONS
    entry 33), by every route: a story grows by routes, not by length, and
    every route's reading budgets fit in 300 s (DECISIONS entry 64,
    `tests/test_story_stories.py`). A new route or ending wants a run in
    `tools/story_runs/<story id>.py`. Every key a line names is a key word, `{key:ACTION}` (rule
    3); the lint fails on an unknown action and on a bare key name.
13. **The line we hold** ([game/content/story/README.md](game/content/story/README.md#the-line-we-hold)).
    Frost Morning names no real people, places, missions, dates, agencies or
    vehicles, but it may name the worlds it flies, Earth and Europa (the
    person's decision, 2026-11-28; the lint's `ALLOWED_WORLDS`). The only
    mention of the real event is the dedication in the `credits` knot, under
    its `# DEDICATION` comment (approved 2026-11-29); it is never reworded
    without a person. Anything
    that names or explains the real event (that dedication, or an About page) needs a
    person to approve the wording before it ships. Nobody dies on screen;
    there is no villain; the lantern-folk have no faces or hands. Red Dust
    invents everything but Mars; Warm Ground everything but Io and Jupiter.
    The three lost endings (rule 14) were approved by the person on
    2026-11-30: every knot of one is marked `# LOST ENDING: wording approved
    by a person (2026-11-30); never change without one`, and so are their
    `ENDING_TITLES` and `ENDING_LINES` in `text.py`; never reword one, or
    remove the mark, without a person. Frost Morning's, the crew not coming
    home, is the nearest the game comes to the real event.
14. **Tone.** Cozy and wondrous. Warm, gentle, a little funny. Failure is a
    puff of smoke and a kind hint, never grim. The one exception is the
    three lost endings, where a crew does not come home (the person's
    choice, 2026-11-30, DECISIONS entry 63): each is reached only by a
    routed failure (`Beat.on_fail`), so the game cuts away before anything
    is seen; it is told afterwards, quietly, with no detail of what
    happened, no blame on the player and one small thing left behind, to
    the failure track. Nobody dies on screen still holds. Every other
    failure keeps its puff of smoke and `R`. Short sentences, British
    spelling. Deep indigo space, never pure black.
15. **Size of files.** The build aimed to keep modules under about 400
    lines; twenty-three modules in `game/` were over it on 2026-11-29 (for
    example `game/scenes/story_overlay.py` at about 770, `game/ui/kit.py` at
    about 700, `game/content/strings.py` at about 720; list them with
    `wc -l game/*.py game/*/*.py game/content/story/*.py | sort -n | tail -25`).
    Put new behaviour in a new module rather than growing those.
16. **Input goes through actions.** A scene asks the run's `Bindings`
    (`game/input/bindings.py`; `bindings.of(app)`) whether an action was
    pressed (`pressed(event, context)`, `held(action)`), never for a key. A
    new control is an action in `game/input/actions.py` with its keys and
    buttons in `game/input/defaults.py`. `game/input` imports only pygame,
    `game.config` and the standard library; `game/ui` never imports it, and
    `game/content` imports only `game/input/actions.py`. A pad press is never
    posted as a keyboard or mouse event: it becomes an action inside the App
    and the scene. Esc, F3, F12 and the lid's `C` are the App's or the
    menu's own keys, not actions; the pad's Options / Menu button reaches
    the same Esc entry point (`App.press_escape`): in a flight it pauses
    (DECISIONS entry 71), and on the lid it asks once before quitting
    (entry 72). While paused, `game/pause.py` takes every key and button
    through the `flight_card` actions, and the scene gets none.

## 6. Checking visual work

Do not ask a person to look first. Render it, open the PNG yourself (an image
viewer, or your platform's file-reading tool if it shows images), and fix what
is wrong before you report.

- Never open a visible window from a script or a test. `main.py` needs
  `--hidden --frames N`; an `App` made in a script needs
  `AppOptions(hidden=True)`; `create_window` passes `pygame.HIDDEN`. Tests
  that draw set `SDL_VIDEODRIVER=dummy` before importing pygame, and no
  test creates a GL context.
- Check **four window sizes**: 1600x900 (the default), 1280x720, 1024x576
  and 1920x1080. The pixel grid changes K between them (2, 2, 2, 3), and
  1024x576 is where layouts run out of room.

```bash
.venv/bin/python tools/shots.py --out $OUT/s900                  # the default size, 1600x900
.venv/bin/python tools/shots.py --out $OUT/s720 --size 1280x720
.venv/bin/python tools/shots.py --out $OUT/s576 --size 1024x576
.venv/bin/python tools/shots.py --out $OUT/s1080 --size 1920x1080
.venv/bin/python tools/ui_sheet.py --out $OUT/ui                 # all four sizes by default
.venv/bin/python tools/story_smoke.py --out $OUT/story --size 1024x576
.venv/bin/python tools/pad_smoke.py --out $OUT/pad --style xbox --size 1024x576   # the pad's button pictures
.venv/bin/python main.py --scene controls --frames 60 --hidden --screenshot $OUT/controls.png   # the Controls page
.venv/bin/python main.py --scene build --frames 90 --hidden --size 1920x1080 --screenshot $OUT/workshop.png
.venv/bin/python main.py --preset crash --frames 480 --hidden --screenshot $OUT/card.png   # the card has settled by 480
```

- Look at the contact sheet first (`sheet.png`), then the single frames.
  Check that text sits inside its decal, nothing overlaps the HUD strips,
  the hot red appears only on what is acting now, and the centre of the
  frame is clear.
- Story frames from `tools/story_smoke.py` are taken 45 frames into each
  beat, so lines are half typed. To see a settled line, drive the scene
  longer (section 7).
- A run with `--frames` prints CPU milliseconds per frame. The budget is
  8 ms (it was set at 1280x720); `tools/shots.py` averages it, at 1600x900
  unless given `--size`. Frame times measured while
  other agents are running are noisy.

## 7. Driving the game from a script

`tools/smoke.py` and `tools/story_smoke.py` are the worked examples
(`tools/pad_smoke.py` for a controller). The
short version, checked on 2026-11-29 (it lights the engine, holds A, goes to
the menu with two Esc presses, starts a story and saves a picture):

```python
import os
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
from game.app import App, AppOptions

app = App(AppOptions(hidden=True))           # hidden = scripted: silent, saves in memory, seeded names
app.switch("flight", preset="pad")           # app.opening_scene() is "menu"; app.free_flight_scene() is
for _ in range(30):                          # what FREE FLIGHT opens ("flight" the first time, then "build")
    app.step(1 / 60)                         # one whole frame: events, update, draw, flip

# a one-shot key: post it, and the next step delivers it
pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=""))
for _ in range(120):
    app.step(1 / 60)

# a held key: the controls read pygame.key.get_pressed(), which posted events do not change
held = set()
class Held:
    def __getitem__(self, key): return key in held
real_get_pressed = pygame.key.get_pressed
pygame.key.get_pressed = lambda: Held()
held.add(pygame.K_a)
for _ in range(30):
    app.step(1 / 60)
held.clear()
pygame.key.get_pressed = real_get_pressed

# Esc twice (within 2.5 s) goes to the menu; once only shows a note (a scripted run pauses on Esc only when
# it asks: AppOptions(pause=True); then one Esc pauses a flight and a second goes to the menu)
for _ in range(2):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0, unicode=""))
    app.step(1 / 60)

from game.scenes.menu import start_story     # what the picker and --story call
start_story(app, "frost_morning")
for _ in range(60):
    app.step(1 / 60)

app.save_frame("/tmp/fl/shot.png")           # never F12: it writes into the project's captures/
app.shutdown()
```

A controller is posted the same way. No real pad is needed: a scripted run
never starts SDL's controller support, but the App reads posted controller
events as it would a real pad's (checked on 2026-11-29, in a flight on the
pad, as above):

```python
PAD = 4                                      # an instance id of your choosing; every event of this pad carries it
def pad(kind, **attrs):
    pygame.event.post(pygame.event.Event(kind, instance_id=PAD, **attrs))

pad(pygame.CONTROLLERDEVICEADDED, device_index=0, name="DualSense Wireless Controller")  # the name sets the pictures
app.step(1 / 60)                             # "... is ready." shows; the pictures do not switch yet

pad(pygame.CONTROLLERBUTTONDOWN, button=pygame.CONTROLLER_BUTTON_A)   # "south": Cross, or A on an Xbox pad
app.step(1 / 60)                             # it lights the engine, and app.device is now "playstation"
pad(pygame.CONTROLLERBUTTONUP, button=pygame.CONTROLLER_BUTTON_A)
app.step(1 / 60)

# a stick or a trigger stays where it was put until it is moved back; sticks run -32767..32767
pad(pygame.CONTROLLERAXISMOTION, axis=pygame.CONTROLLER_AXIS_LEFTX, value=-26000)   # lean left: steer left
for _ in range(10):
    app.step(1 / 60)
pad(pygame.CONTROLLERAXISMOTION, axis=pygame.CONTROLLER_AXIS_LEFTX, value=0)

pad(pygame.CONTROLLERDEVICEREMOVED)          # pulled out: the keyboard has it again, with a note
app.step(1 / 60)
```

- Pass `saves_dir=<scratch folder>` to `AppOptions` to test real save files.
  Never let a script reach the project's `saves/`.
- Posted events work for one-shot keys and mouse clicks. Held keys (A/D,
  W/S, the zoom keys) need the `get_pressed` stand-in. Writing `scene.steer`
  does not work (the controls overwrite it every frame); writing
  `scene.throttle` does. To fly a course, set `vessel.sas_mode = "hold"` and
  `vessel.hold_angle`, or give the scene an autopilot
  (`scene.autopilot = GravityTurnAutopilot(scene.world, 200.0)` from
  `game/sim/autopilot.py`).
- Workshop click targets: `app.scene.builder.part_rect(part_id)` and
  `app.scene.builder.button_rect(button_id, name)`. Post `MOUSEMOTION`,
  `MOUSEBUTTONDOWN` and `MOUSEBUTTONUP` at their centre (`click` in
  `tools/smoke.py`).
- The menu: `0` LEARN TO FLY (the tutorial story, started at once), `1`
  FREE FLIGHT, `2` STORY, `C` CONTROLS (the Controls page, at once),
  Up/Down and Enter, the mouse. On the story picker
  the tutorial is `0` too, and the other stories are `1`, `2` and `3`
  (Frost Morning, Red Dust, Warm Ground, in `stories.STORY_ORDER`). The
  Controls page opens directly with `app.switch("controls")`, or
  `app.switch("controls", tab="xbox")`.
- A controller's names for its buttons are `game/input/pad.py` `BUTTONS`
  (SDL's buttons by position: `south`, `east`, `l1`, `dpad_up`, ...); the
  pad's button for each action is in `game/input/defaults.py`. The pad
  smoke's `Driver.press` and `point_at` show a press and steering the
  workshop's pointer onto a part.
- More detail, including presets and adding a scene:
  [game/scenes/README.md](game/scenes/README.md#driving-the-game-from-a-script).

## 8. Working alongside other agents

Several agents may be editing this project at the same time, and a person
may be playing it. Work so that nobody's change is lost.

**Ownership.** One owner per file at a time. When you are given a task, you
are given (or must agree) a set of files; stay inside it. The natural lanes
follow the directories ([docs/ROADMAP.md](docs/ROADMAP.md) section 6):
`game/sim/`, `game/render/`, `game/art/`, `game/ui/`, `game/audio/`,
`game/content/` (with `game/content/story/` for writers), `game/scenes/` with
`game/app.py`, `tests/`, `tools/`, `docs/`. The `.story` scripts and
`game/content/story/README.md` belong to whoever is writing the story.

**Shared files.** Some files everyone needs: `game/config.py`,
`game/content/strings.py`, `game/app.py` (`SCENES`), `game/scenes/tuning.py`,
`game/ui/style.py`, `docs/DECISIONS.md`, `README.md`. In them:

- Re-read the file immediately before you edit it.
- Make small, exact edits: replace one unique snippet. Never rewrite,
  reorder or reformat a shared file, and never paste back a whole copy you
  read earlier (it would undo someone else's edit).
- Add your constants in your module's section of `game/config.py`.
- Add a DECISIONS entry at the bottom; never renumber or rewrite earlier
  entries.

**When you need a change in a file you do not own,** do not make it.
Write it as a request in your report (the file, the change, why), and make
your own code work until it lands: read the new name with a fallback, as the
code already does with `getattr(config, "FLIGHT_CLOCK", True)` and
`getattr(text, "COUNTDOWN_LABEL", ...)`.

**Version control.** The project is a git repository; its remote is
`origin` on GitHub (public). Check `git status` before you start and leave
unrelated changes alone. Never commit `saves/`, `.venv/` or anything secret
(`.gitignore` covers the first two; `captures/` is ignored except the four
images the documents show). `git diff` is the way to review your own work,
and `git restore` the way to undo it: never discard someone else's changes.
Commit messages and pull request text carry no AI co-author or "generated
with" lines: the owner asked for none. Keep a list of every file you created
or changed, and give it in your report.

**Branches, from 2026-11-28.** `main` is the last version that works: two
agents on two machines share it, so nobody commits to it directly.

1. Start each task (a stage of the plan, a fix) on its own branch from the
   latest `main`, named for the task:
   `git fetch origin && git switch -c stage-3-story-clock origin/main`.
2. Commit to your own branch and push it (`git push -u origin <branch>`)
   whenever you like: that is your backup, and how the others see your
   progress. You need no one's go-ahead for this.
3. When the task is done, bring in the latest `main`
   (`git fetch origin && git merge origin/main`), fix any conflict, run the
   task's checks, then push and open a pull request into `main`
   (`gh pr create --base main`, or on GitHub) whose text lists every file you
   changed and the checks you ran.
4. A person merges pull requests into `main` (squash and merge). An agent
   merges only when the person it works for tells it to; the plan's sync
   points are the moments to merge.
5. After the merge, delete the branch (`git push origin --delete <branch>`)
   and start the next task from the new `main` (step 1).

Never force-push `main`, and never push to another agent's branch.

**Never write `saves/`.** A normal run of `main.py` writes
`saves/last_design.json`, `saves/progress.json` and, once a control is
changed on the Controls page, `saves/controls.json`: those are the player's.
Runs with `--frames` or `--hidden` keep their saves in memory; `--fresh`
too. `tools/smoke.py` and `tools/story_smoke.py` write to `<out>/saves`.
Two exceptions catch people out: an `App` given `saves_dir=` writes there,
and if `FAR_LANTERN_SAVES` is set in the environment, scripted runs write to
that folder.

**Scratch outside the project.** Pass `--out` to every tool, pointing at your
own scratch folder; never leave files in the project. F12 always writes into
the project's `captures/`, so scripts use `app.save_frame(path)`. The three
PNGs already in `captures/` (`current_game.png`, the first mockup's
interface; `look_options.png`, the pixel looks the interface was chosen
from; `story_be_fast_mockups.png`, early story-mode mock-ups) are design
references: leave them. Do not touch another agent's scratch folder.

**Shared machine.** Tests and smokes take seconds to minutes of CPU. While
other agents run, timing checks get noisy: `tools/audio_check.py` fails its
"every build under 1 s" check under load (it passed at 477 ms when run alone),
and frame-time tables jump. Re-run alone before you believe a timing
failure. If a test fails in a file you did not touch, re-run it once; then
find out whether another agent is mid-edit before you "fix" it.

**Reports.** When you finish, say what you changed (every file), what you
checked and how (the commands and their last lines), what you could not
check, and every request for another owner.

## 9. Picking up a roadmap item, and what done means

The features still to come are in
[docs/handbook/tocome.md](docs/handbook/tocome.md): an About page and more
teaching (the flying tutorial exists), music,
track-change notifications with album art, general sound effects, proper
saving, and smoother menus and progression. Controllers and the Controls
page were built in Stage 7.5, cut down for the jam; what was left out is
still there (rumble, the light bar; the pause plate has no Controls or Options row). The plan the late
stages followed is [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md);
the older plan and the review
backlog are in [docs/ROADMAP.md](docs/ROADMAP.md).

To pick an item up:

1. Read the item, then the code it touches. Part of it may already exist
   (the code wins over the document). Read the module READMEs and the
   DECISIONS entries it names.
2. Agree the files you will own (section 8). List the shared files you will
   need small edits in.
3. If the feature is optional or theme-dependent, give it a switch in
   `game/config.py` and keep the game working with it off.
4. Put pure logic where it can be tested headless (`game/sim`,
   `game/content`, or a pygame-free helper in `game/scenes` or `game/ui`)
   and write its tests in `tests/` (`test_<module>_<topic>.py`).
5. Build it, keeping every rule in section 5.

**Done means all of these:**

- `.venv/bin/python -m pytest tests -q` passes, with your new tests (no
  failure beyond the stale ones named in section 4's pytest row).
- `tools/smoke.py` prints `SMOKE OK` and `tools/story_smoke.py` prints
  `STORY SMOKE OK`. If you touched a script or `game/content/story/`,
  `tools/story_lint.py` is clean.
- With your new switch off (if you added one), both stay green.
- You have looked at screenshots of every screen you changed at 1600x900,
  1280x720, 1024x576 and 1920x1080 (section 6), and fixed what was wrong.
- The documents say what the code now does: the module README, the
  controls tables if keys changed (paste `tools/controls_table.py
  --markdown` into `game/scenes/README.md`), ARCHITECTURE section 4 if an
  interface changed, the handbook document that describes the feature, and
  the item's entry in `tocome.md`.
- A [docs/DECISIONS.md](docs/DECISIONS.md) entry if you changed a choice
  (decision, why, how to reverse it).
- Nothing written to `saves/` or `captures/`, no stray files in the project,
  and your report lists every file you changed.

## 10. Documentation map

The full map, with a line for every document and a reading order per role,
is [docs/handbook/README.md](docs/handbook/README.md). The ones you will use
most:

| Document | For |
|---|---|
| [README.md](README.md) | How to run the game |
| [docs/handbook/explanation.md](docs/handbook/explanation.md) | The game's structure and every story, in detail |
| [docs/handbook/architecture_advanced.md](docs/handbook/architecture_advanced.md) | How every major system works |
| [docs/handbook/design.md](docs/handbook/design.md) | Every design choice and why |
| [docs/handbook/tocome.md](docs/handbook/tocome.md) | Features to come |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Module ownership, conventions, frozen interfaces |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Why things are as they are; how to undo each choice |
| [docs/DESIGN.md](docs/DESIGN.md) | The original brief: pillars, hook, tone |
| [DESIGN.md](DESIGN.md) (root) | The visual system: tokens and components |
| [docs/STORY.md](docs/STORY.md), [game/content/story/README.md](game/content/story/README.md) | Story mode: plan, script format, voices |
| [docs/PHYSICS.md](docs/PHYSICS.md), [docs/GRAPHICS.md](docs/GRAPHICS.md) | The simulation and the renderer, with their numbers |
| `game/<module>/README.md` | Each module's own notes |

## 11. Gotchas

- **Documents that lag the code** (as of 2026-11-28, after the documents
  were brought up to date with the late HUD and story changes; fix them
  when you touch the area):
  - `PRODUCT.md` is the record the interface redesign worked from. It has
    been patched for the menu, the stories and the tutorial, but its
    principles were written before the jam theme.
  - The handbook (`docs/handbook/`) was written before the late changes
    and has been patched where they show; its prose about how a screen
    looks may still be a step behind the code.
- **Flags.** `--hidden` and `--screenshot` both need `--frames`. `--story`
  cannot be combined with `--scene` or `--preset`. `--scene story_flight`
  exits with "a story flight needs the run's StoryState": start a story with
  `--story NAME`.
- **Esc.** In a flight (free or a story's) the first Esc pauses
  (`game/pause.py`, `app.paused`; DECISIONS entry 71): `scene.update` is
  skipped, so the world and a story's clock wait under the pause plate, and
  nothing reaches the scene; any key carries on (and is used up), R flies
  again, B goes to the workshop (free flight only), and a second Esc, however late, goes to the
  menu (a story run is saved and the picker opens). While paused, the
  engine's one-shots (a leak's hiss, the tower's rush) wait with the world
  (`game/pause_sound.py`) and the music plays on; the toasts finish sliding
  in or peeling off (`Hud.settle`) but spend no reading time. Leaving the
  window pauses a flight too, and the sound. A scripted run pauses only when it
  asks (`AppOptions(pause=True)`, `pause_away=True`), so the smokes keep the
  old rule: with no pause, and in the workshop, the first Esc shows a note
  (`strings.MENU_ESC_AGAIN`, "Esc again for the menu. Your rocket will
  wait."; in a story flight `MENU_ESC_AGAIN_STORY`, "... The story waits
  here.") and a second within 2.5 s (`ESC_AGAIN_S` in `game/app.py`) goes
  to the menu, keeping the session. On the lid the first Esc says "Esc
  again to quit" (`strings.MENU_QUIT_AGAIN`) and a second within 2.5 s
  quits (on the story picker Esc goes back to the lid first; the lid's
  Quit row quits at once). In a story's talking scene one Esc saves the run
  and goes to the story picker. A scene can use Esc first through
  `on_escape()` (a held part, a card), except while paused. The Controls
  page goes back to the lid on Esc, Backspace or Circle / B (its
  `on_escape`). A pad's Options / Menu button is Esc everywhere
  (`App.press_escape`).
- **Story flights filter toasts.** Every flight toast goes through
  `flight_effects.say(scene, topic, ...)`; a story director lets through
  only the topics in `STORY_TOASTS` (`game/scenes/story_director.py`). A
  new toast needs a topic, and calling `scene.hud.toast` directly skips
  the filter. A line that names a key (`{key:ACTION}`) is a call to act:
  `say` puts it up on the frame it is said (`Hud.urge`), in place of the
  toast up, unless that one is a call to act too or came in the same
  moment (`game/ui/hud_toasts.py`).
- **Key hints are strings, and short.** `strings.HINTS_FLIGHT` must stay
  two rows deep on the key strip at 1024x576
  (`tests/test_ui_hud_pixels.py` checks the real lists fit), and the story
  call-outs borrow its `W`, `A` and `Z` entries. The hint lists keep the
  keyboard's default caps, `(cap, words)`; `game/input/defaults.py`
  `CAP_ACTIONS` says which action each cap stands for, and the scene draws
  the device's own cap or button picture in its place
  (`tests/test_input_bindings.py` checks every cap maps to an action).
- **The opening.** `App.opening_scene()` is the menu.
  `App.free_flight_scene()` is the pad for a first-time player and the
  workshop afterwards; "first time" is the `seen_opening` flag in
  `progress.json`, so scripted runs always see the first-time opening.
- **Scripted runs are repeatable.** Fixed 1/60 s frames and seeded rocket
  names. A visible `--fresh` run is not seeded.
- **Window size is fixed per run.** Widgets are laid out once; there is no
  live resize. `kit.set_window(size)` is called once in `App.__init__`.
- **Output buffering.** Redirect a tool's output to a file and Python
  buffers it, so a long run (the story smoke) shows nothing until it ends.
  Run with `.venv/bin/python -u` to watch progress.
- **Scene changes** run `gc.collect()` and bake the new scene's interface
  (about 0.13 s); the first 10 frames of a `--frames` run are left out of
  its timing (`WARMUP_FRAMES`).
- **The story smoke reads scene internals** (`scene.player`, `scene.type`
  in `game/scenes/story.py`). Renaming them breaks it.
- **Tests pin some lists.** Adding a part means editing the `frozen` dict
  in `test_frozen_part_fields_are_untouched` (`tests/test_sim_design.py`);
  adding any world (a planet or a moon) means editing
  `test_tree_shape_and_lookup` (`tests/test_sim_system.py`); adding a
  mission rocket means editing the id set in
  `test_the_mission_designs_and_their_parts` (`tests/test_sim_missions.py`).
  A story's cast, scene knots, radio knots and endings are pinned in
  `tests/test_story_stories.py` (`SPEC_CAST`, `SPEC_ENTRIES`, `SPEC_RADIO`,
  `SPEC_ENDINGS`), and so is the picker's list of stories. `Story.radio_knots`
  lists only the knots a flight's triggers play; a radio knot reached by an
  `@if` jump from one (Red Dust's `radio_liftoff_heavy`) is not listed. The full
  recipes are in the README's "Changing direction" table.
- **A routed failure leaves at once.** A flight beat with `Beat.on_fail`
  sends that failure to its target with no hint card: in a script, crashing
  Red Dust's or Warm Ground's climb on purpose (the smoke's `Run(crash=...)`)
  ends the story at its lost ending, and Frost Morning's second missed abort
  does too. The count is `StoryState.failures`, saved with the run.
- **Warm Ground's climb can be handed over.** After
  `Flight.hand_over_after` missed climbs (two), the hint card's `G`
  (`story_skip`) lets Hale fly it: the crew's autopilot flies the same
  lander while the player watches (`game/scenes/story_climb.py`). The story
  smoke presses `G` when the card offers it (`Run.hand_over`, the run
  `io_hale`). Marmalade follows the story clock: a script wakes her by
  setting `app.scene.director.state.clock.left` to about 0.
- **Number keys follow the screen.** The workshop's `1`-`9`, `0` pick parts
  on the first sprue and `Shift` with a digit the second, in the order the
  categories and `PALETTE_ORDER` give; a new part moves later keys. They
  are keyboard-only: on a pad the player points at a part, or steps along
  the sprue with L1 / R1.
- **Keys follow the bindings.** A default key is changed in one place,
  `game/input/defaults.py`. Sentences and story lines name keys as key
  words (rule 3), so they follow the bindings, a change on the Controls
  page and the device in use by themselves; there is no key letter to
  search the `.story` scripts for. A player's changes are in
  `saves/controls.json` and win over the defaults.
- **Nobody can hear the sound.** Audio is checked by numbers and
  spectrograms only ([game/audio/README.md](game/audio/README.md)).
- **Nobody has tried a real controller.** The pads are checked with posted
  events only (`tests/test_input_pad.py`, `tools/pad_smoke.py`). A
  scripted run never starts SDL's controller support.

## 12. Changing this file

Keep it platform-neutral: nothing here may depend on one agent's tools.
Notes that only apply to Claude Code go in `CLAUDE.md`, which imports this
file with a line `@AGENTS.md`. When a command, a flag, a switch or a rule
changes, update this file in the same change and re-run the command you
documented.
