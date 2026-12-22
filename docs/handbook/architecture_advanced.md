# Architecture, in depth

This is the engineer's map of Far Lantern: every module, what it owns, how
data moves between modules, and how each major feature works, down to the
function that does it. It is written for an engineer or a coding agent who
has never seen the project and has to change it unsupervised.

It sits beside the shorter documents and links to them rather than copying
them:

| Document | What it is for |
|---|---|
| [docs/ARCHITECTURE.md](../ARCHITECTURE.md) | The frozen interfaces between modules (the contract). Older than this file; [section 21](#21-where-the-older-documents-disagree-with-the-code) lists where it has fallen behind |
| [docs/PHYSICS.md](../PHYSICS.md) | The simulation's model, its formulas and its measured numbers |
| [docs/GRAPHICS.md](../GRAPHICS.md) | Every render pass, every uniform, every quality knob |
| [docs/DECISIONS.md](../DECISIONS.md) | Why things are the way they are, and how to undo each choice |
| [docs/STORY.md](../STORY.md) | Story mode's plan: the beats, the casts, the line the stories hold |
| Module READMEs | `game/<module>/README.md`: each module's own notes (every package but `game/sim`, whose notes are PHYSICS.md) |
| [README.md](README.md) (this folder) | The handbook's index; it also says which of the three "design" documents is which |
| [explanation.md](explanation.md), [design.md](design.md), [tocome.md](tocome.md) | The game's structure and story, the reasons behind design choices, and the features still to come |

Everything below was checked against the code on 2026-11-28: `pytest` gave
937 passed when the file was written, 985 passed at the fact-check later
that night, 1025 after the late HUD and story changes, 1133 after the
tutorial (Round Before Tea) was added and 1162 after its review fixes (the count grows),
`tools/smoke.py` printed `SMOKE OK`, and the
hidden runs quoted were run as written. Where this file and the code
disagree, the code is right: open the file named and trust it.

**Updated 2026-11-29 (Stage 9)** for Stages 1 to 7.5: the 1600x900 default
window and its 800 x 450 grid, the worlds' real names (system `sol`), the
story clock that runs only in flight, and `game/input` (controllers, the
last device used, the Controls page). The story sections (14, 15) keep
their shape; the beats' details are the stories' modules and scripts.

**What is moving.** While this was written, a fix pass was changing the
interface drawing, the toasts, some flow details and the wording of the story
scripts. This file describes structure and behaviour and leaves out pixel
positions. Where something was visibly changing it says so.

## Contents

1. [Orientation](#1-orientation)
2. [Module map and dependency rules](#2-module-map-and-dependency-rules)
3. [The app and the scene lifecycle](#3-the-app-and-the-scene-lifecycle)
4. [The session and the save files](#4-the-session-and-the-save-files)
5. [The simulation](#5-the-simulation)
6. [The flight scene](#6-the-flight-scene)
7. [The workshop scene](#7-the-workshop-scene)
8. [The menu scene](#8-the-menu-scene)
9. [The render pipeline](#9-the-render-pipeline)
10. [Art baking](#10-art-baking)
11. [The UI system](#11-the-ui-system)
12. [Audio](#12-audio)
13. [The content layer](#13-the-content-layer)
14. [The story engine](#14-the-story-engine)
15. [The story scenes](#15-the-story-scenes)
16. [Testing and tools](#16-testing-and-tools)
17. [Configuration and tuning files](#17-configuration-and-tuning-files)
18. [Invariants](#18-invariants)
19. [Gotchas](#19-gotchas)
20. [Recipes for common changes](#20-recipes-for-common-changes)
21. [Where the older documents disagree with the code](#21-where-the-older-documents-disagree-with-the-code)

## 1. Orientation

### 1.1 What the program is

One Python process opens one OpenGL 3.3 core window with pygame-ce, renders
the world with moderngl into a floating-point target, draws the interface as
pixel art onto a pygame Surface, and composites the two on the GPU. A small
set of **scenes** take turns being active: the menu, the workshop, the flight,
story mode's dialogue scene and story flight, and the Controls page. Input
comes from the keyboard and mouse or a PlayStation or Xbox controller, read
through one table of controls (`game/input`). A pure-Python
**simulation** (`game/sim`) does the physics in fixed steps and reports what
happened as events. Sound is synthesised with numpy at start-up and played
through `pygame.mixer`. The bundled assets are a font
(`assets/fonts/Jersey10-Regular.ttf`, SIL Open Font License, licence beside
it) and six music tracks with their covers (`assets/music/`, played by `game/music.py`). Besides Python, the repository holds GLSL shaders
(`game/render/shaders/`) and the four plain-text story scripts
(`game/content/story/scripts/*.story`).

Versions in the project venv (checked): Python 3.12.2, pygame-ce 2.5.8,
moderngl 5.13.0, numpy 2.5.5. `requirements.txt` pins pygame-ce 2.5.8 and
moderngl `>=5.13,<6` (moderngl 6 is an incompatible rewrite).

### 1.2 Commands

Always the project venv, never a global Python.

| Command | What it does |
|---|---|
| `.venv/bin/python main.py` | Play. Opens the menu |
| `.venv/bin/python main.py --fresh` | Play as a first-time player; save files are neither read nor written |
| `.venv/bin/python main.py --scene build` | Open the workshop (`--scene` takes any name in `game.app.SCENES` but `story_flight`, which needs a run) |
| `.venv/bin/python main.py --preset orbit` | Jump to a flight situation: `pad`, `ascent`, `orbit`, `moon`, `landed`, `map`, `crash` |
| `.venv/bin/python main.py --story red_dust` | Start a story at once (`frost_morning`, `red_dust`, `io_eruption`, `round_before_tea`) |
| `.venv/bin/python main.py --preset orbit --frames 120 --hidden --screenshot /tmp/shot.png` | Run 120 fixed frames unseen, save a PNG, print frame times |
| `.venv/bin/python -m pytest tests -q` | The headless tests (1808 on 2026-12-06, all passing, and growing; 30 to 90 s on the build machine, depending on what else is running) |
| `.venv/bin/python tools/smoke.py --out DIR` | The whole free-flight loop, hidden, end to end; must print `SMOKE OK` |
| `.venv/bin/python tools/story_smoke.py --out DIR` | Every story to every ending, hidden; must print `STORY SMOKE OK` |
| `.venv/bin/python tools/story_lint.py` | Lint every `.story` script; exits 1 on a problem |
| `.venv/bin/python tools/shots.py --out DIR` | One PNG per preset plus the workshop, menu and story picker, and a contact sheet |
| `.venv/bin/python tools/sim_report.py [--fly] [--markdown]` | Print the system and part tables the sim is tuned to (both systems) |
| `.venv/bin/python tools/pad_smoke.py --out DIR [--style xbox] [--size WxH] [--no-shots]` | The game played from posted controller events, hidden: menu, flight, card, workshop, dialogue, a story flight, the end card, unplugging; must print `PAD SMOKE OK` |
| `.venv/bin/python tools/controls_table.py [--markdown]` | Every control's keys and PlayStation and Xbox buttons, read from `game/input/defaults.py` |

Other flags: `--design NAME` (Starter, Explorer, Hopper), `--seed N`,
`--size WxH` (default 1600x900, `config.WINDOW_SIZE`, or smaller to fit the
screen, DECISIONS entry 73; at least 320x200),
`--no-audio`. `--scene controls` opens the Controls page. `--hidden` and `--screenshot`
both need `--frames`; `--story` cannot be combined with `--scene` or
`--preset` (`main.py` refuses these combinations). `main.main` also checks
`--design` (with `flight.pick_design`) and refuses `--scene story_flight`
(it needs a run) before the game starts. Any error after that, a
`ValueError` in the first frame included, is a crash: a box, and in a
packaged build a crash note (DECISIONS entry 74). A scripted run lets the
error through.

### 1.3 The tree

```
main.py                 entry point: flags -> AppOptions -> app.run
game/app.py             App: window, GL context, renderer, audio, session, the frame loop, scene switching
game/config.py          cross-module numbers and the feature switches
game/theme.py           colour and font roles (theme.ACTIVE)
game/visuals.py         BodyVisual: how a world looks (the only look the sim and renderer share)
game/saves.py           SaveStore: the small JSON save files (last_design, progress, controls)
game/sim/               physics, orbits, vessels, the world, autopilots, missions   (24 files, ~5.9k lines, no pygame)
game/render/            moderngl pipeline, shaders, camera, particles               (13 files + 17 shaders)
game/art/               procedural rocket-part sprites                               (12 files)
game/ui/                the pixel kit, fonts, HUD, workshop panels, cards, menu, dialogue,
                        the Controls page, the controller button pictures              (30 files)
game/input/             one table of controls: actions, default keys and pad buttons, Bindings,
                        the pads, the last device used                                  (7 files)
game/audio/             synthesised sound bank, mixer logic, the murmur              (11 files)
game/content/           the hook, the clock and goals, the report, names, strings    (11 files, no pygame)
game/content/story/     story engine: script parser, runner, flow, quests, lint      (18 files + 3 story modules + 3 scripts, no pygame)
game/scenes/            where the modules meet: menu, workshop, flight, story, controls   (28 files)
assets/fonts/           Jersey 10 and its licence
tests/                  pytest, headless (62 test files and conftest.py)
tools/                  smoke tests, showcases, lint, reports (11 files)
docs/                   design, architecture, physics, graphics, decisions, story, theme, roadmap
```

### 1.4 Where to start for a given change

| You want to change... | Read first |
|---|---|
| How the rocket flies | [5](#5-the-simulation), then docs/PHYSICS.md |
| A key, a toast, the camera, what an event looks like | [6](#6-the-flight-scene) |
| The workshop | [7](#7-the-workshop-scene) and [11.6](#116-the-workshop-panels) |
| Anything on screen that is interface | [11](#11-the-ui-system) |
| Anything on screen that is world (planets, flames, lines) | [9](#9-the-render-pipeline), then docs/GRAPHICS.md |
| Words | [13.8](#138-strings-and-where-words-live) |
| A story, a scene, a radio line | [14](#14-the-story-engine) and [15](#15-the-story-scenes) |
| Saving | [4](#4-the-session-and-the-save-files) |
| A key, a pad button, the Controls page | [6.4](#64-keys), `game/input/` (its package docstring) and `game/scenes/README.md`, "Controls" and "The Controls page" |
| A new feature end to end | [20](#20-recipes-for-common-changes) |

## 2. Module map and dependency rules

### 2.1 Who may import whom

The rule is that dependencies point one way: scenes (and the App) import
everything; the lower modules do not import each other, with a short list of
named exceptions. This table is what the code does today, measured by walking
every `import` in `game/` with `ast`:

| Package | Imports from `game` | Third-party | Never imports |
|---|---|---|---|
| `game/config.py` | nothing | nothing | everything |
| `game/visuals.py`, `game/theme.py` | nothing | nothing | everything |
| `game/paths.py`, `game/window_size.py` | nothing | pygame (`window_size.py`) | everything |
| `game/saves.py` | `config`, `paths` | nothing | everything else |
| `game/music.py`, `game/music_player.py` | `paths`, `content.story.stories`, `ui` | pygame | sim, render, art, audio |
| `game/pause.py`, `game/pause_sound.py` | `config`, `content.strings`, `input`, `ui`, `audio.tuning`, `scenes.flight_view` | pygame | sim, render, art |
| `game/sim` | `config`, `visuals` | numpy | pygame, moderngl, render, ui, audio, content, scenes |
| `game/render` | `config`, `paths`, `visuals` | pygame, moderngl, numpy | sim, ui, art, content, theme (the theme is passed in) |
| `game/art` | `config`, `theme`, `sim.parts` | pygame, numpy | render, ui, content, the rest of sim |
| `game/audio` | `config` | pygame (only `engine.py`), numpy | everything else |
| `game/ui` | `config`, `paths`, `theme`, and `content.story` in two files (below) | pygame, numpy | sim, render, art, audio |
| `game/input` | its own package | pygame (not `actions.py` or `tuning.py`) | everything else (the App passes `config.CONTROLLER` in) |
| `game/content` | `config`, `theme`, `sim.bodies`, `sim.events`, `sim.system_gen`, `input.actions` (only `key_words.py`) | nothing | pygame, moderngl, render, ui, audio, scenes, the rest of `input` |
| `game/content/story` | its own package, `config`, `paths`, `content.key_words`, and the pure sim: `events`, `flight`, `orbit`, `parts`, `prediction`, `system_gen`, `vessel` | nothing | pygame, moderngl, render, ui, audio, scenes |
| `game/scenes` | everything above | pygame, numpy | `game.app` at run time (only under `TYPE_CHECKING`) |
| `game/app.py` | `config`, `saves`, `theme`, `audio`, `content.strings`, `input.device`, `input.pad`, `render`, `scenes.base`, `scenes.key_text`, `scenes.presets`, `scenes.session`, `ui` | pygame | the scenes' own modules at import time: they load lazily ([3.2](#32-the-scene-registry)), and `App.begin` imports `scenes.menu.start_story` inside the function for `--story` |

The exceptions, and why each is allowed:

- **`game/art` reads `game/sim/parts.py`**, the part catalogue, to know each
  part's size and mount. It reads nothing else from the sim.
- **`game/content` reads sim types** (`Body`, `SolarSystem`, `SimEvent`) so
  the hook, the goals and the report can understand events. It never calls
  into the World.
- **`game/content/story` reads the sim's catalogue and event list**
  (`quests.py` checks that the parts and events a story needs exist) and two
  angles from `system_gen.py` (`tuning.py` imports `PAD_ANGLE` and
  `MARS_BASE_ANGLE`).
- **`game/ui/dialogue.py` and `game/ui/evidence.py` import
  `game.content.story`** (`text`, `evidence`, `tuning`). This breaks the older
  rule that the UI never imports content; it is safe in practice because
  `game.content.story` is pure, but keep new UI code from importing content.
  Pass words in, as `ReportCard` does with its `labels` argument and
  `story_card.card_dict` does with its `words` argument.
- **`game/content/key_words.py` reads `game/input/actions.py`**, the pure
  list of action ids, to fill `{key:ACTION}` in a sentence. It takes a
  `word(action) -> str` function from the scene and never imports the
  bindings. `game/ui` never imports `game/input`: keys and caps reach it as
  data (`BuilderUI.set_keys`, `set_labels`, a `pad:` cap).

```mermaid
flowchart TD
    main[main.py] --> app[game/app.py]
    app --> scenes[game/scenes]
    scenes --> sim[game/sim]
    scenes --> render[game/render]
    scenes --> art[game/art]
    scenes --> ui[game/ui]
    scenes --> audio[game/audio]
    scenes --> content[game/content]
    scenes --> story[game/content/story]
    art -. parts only .-> sim
    content -. events, bodies .-> sim
    story -. parts, events, angles .-> sim
    ui -. text, evidence .-> story
    sim --> config[config / visuals]
    render --> config
    ui --> theme[theme]
```

To check the purity rule after a change (it prints any file under
`game/sim` or `game/content` that imports pygame or moderngl, and nothing
when all is well):

```bash
.venv/bin/python - <<'EOF'
import ast, pathlib
for f in sorted(pathlib.Path("game").rglob("*.py")):
    mods = {n.module for n in ast.walk(ast.parse(f.read_text())) if isinstance(n, ast.ImportFrom) and n.module}
    mods |= {a.name for n in ast.walk(ast.parse(f.read_text())) if isinstance(n, ast.Import) for a in n.names}
    bad = {m for m in mods if m.split(".")[0] in ("pygame", "moderngl")}
    if f.parts[1] in ("sim", "content") and bad:
        print("IMPURE:", f, bad)
EOF
```

### 2.2 Why the simulation is pure

`game/sim` imports only the standard library, numpy, `game.config` and
`game.visuals`. That buys four things the project relies on:

1. **Headless tests.** Every physics test (orbits, contact, staging, warp,
   the missions) runs without a window or a GPU.
2. **Determinism.** The same seed and the same inputs give the same flight,
   bit for bit. Autopilot timings in `tests/test_sim_missions.py` and the pars
   in `game/content/tuning.py` depend on that.
3. **Story flights are checkable.** `tools/story_smoke.py` and the story tests
   fly the real sim with scripted inputs.
4. **The sim cannot reach the screen.** It reports what happened as
   `SimEvent`s ([5.17](#517-events)); the scene decides what that looks and
   sounds like. A new effect never needs a sim change.

The same purity holds for `game/content` and `game/content/story`
(checked: neither imports pygame or moderngl), which is why the report rules,
the goals, the story flow and the lint are all tested headless.

### 2.3 Data, not code

Content is rows in tables, not branches in logic:

| What | Where |
|---|---|
| Parts | `CATALOG` and `PALETTE_ORDER` in `game/sim/parts.py` |
| Worlds | `SYSTEM` (the Solar System, id `sol`) and `RED_DUST` in `game/sim/system_gen.py`, registered in `SYSTEMS` |
| Controls | the action ids in `game/input/actions.py`, the default keys and pad buttons in `game/input/defaults.py` |
| How a world looks | `make_visual(kind, seed, ...)` in `game/visuals.py` |
| Mission rockets and their starts | `mission_designs()` and `MISSION_STARTS` in `game/sim/missions.py` |
| Report rules | `CRASH_RULES`, `LANDED_RULES` in `game/content/report.py` |
| Free-flight goals | `GOALS` in `game/content/goals.py`, times in `GOAL_TIMES` in `game/content/tuning.py` |
| Stories | one module each in `game/content/story/stories/`, dialogue in `game/content/story/scripts/*.story` |
| Particle effects | the tables at the top of `game/render/particles.py` |
| Sounds | the builder tables in `game/audio/oneshots.py` and `loops.py`; levels in `game/audio/tuning.py` |

## 3. The app and the scene lifecycle

### 3.1 From the command line to the first frame

```
main.main(argv)
  build_parser()                      choices from game.app.SCENE_NAMES, PRESET_NAMES, stories.STORY_ORDER
  parse_args, check combinations      (--hidden/--screenshot need --frames; --story excludes --scene/--preset;
                                       --scene story_flight refused; --design checked with flight.pick_design)
  AppOptions(size, scene, preset, design, seed, frames, screenshot, hidden, audio, fresh, story, fit_window)
  app.run(options) -> App(options).run()
  an error from the run: report_crash  (a box, and a crash note in a packaged build; exit 1; scripted: raised)

App.__init__
  SDL_AUDIODRIVER=dummy if scripted or --no-audio      (never opens the real sound device)
  pygame.init(); ui.clear_caches()
  _fit_to_screen(size) if fit_window and not scripted  game/window_size.py: the largest of WINDOW_SIZES that fits
  create_window(size, config.TITLE, hidden=...)        game/render/window.py: GL 3.3 core, forward compatible
                                                       (no window or no 3.3 context: app.NoOpenGL)
  Renderer(ctx, size, drawable_size); renderer.apply_theme(theme.ACTIVE)
  kit.set_window(size)                                 the UI pixel grid: K = round(height / 380)
  self.ui = pygame.Surface(size, SRCALPHA)             the one UI surface, window size
  AudioEngine(enabled=audio and not scripted)          builds the sound bank (well under a second)
  self.session = self._start_session()                 game/scenes/session.py, from the right SaveStore
  Pads(enabled=config.CONTROLLER, start=not scripted)  game/input/pad.py: SDL's controller support only in a real run
  the last-device tracker (app.tracker; app.device)    game/input/device.py

App.run
  begin()                                              --story -> menu.start_story; else switch(opening_scene())
  loop: dt = FIXED_DT (1/60) with --frames, else min(clock.tick(TARGET_FPS)/1000, MAX_FRAME_DT)
        step(dt, finish=fixed)
  after the last fixed frame: save_frame(--screenshot), print the timing line
  finally: shutdown()                                  scene.exit(), audio.shutdown(), pygame.quit()
```

`AppOptions` (`game/app.py`) also has `saves_dir`, which only scripts set
(there is no flag for it), and the property `scripted`, true when `hidden` or
`frames > 0`.

### 3.2 The scene registry

`SCENES` in `game/app.py` maps a name to `"module:Class"`:

| Name | Class | What it is |
|---|---|---|
| `flight` | `game.scenes.flight:FlightScene` | Free flight |
| `build` | `game.scenes.build:BuildScene` | The workshop, which is the launch pad |
| `menu` | `game.scenes.menu:MenuScene` | The title: the lid of a model-kit box |
| `stories` | `game.scenes.menu:StoryPickerScene` | The menu, opened on its story picker |
| `story` | `game.scenes.story:StoryScene` | Story mode's dialogue scenes and the story card |
| `story_flight` | `game.scenes.story_flow:StoryFlightScene` | A story's flight: `FlightScene` with a `StoryDirector` |
| `controls` | `game.scenes.controls:ControlsScene` | The Controls page (`C` on the lid): every control in three tabs, and changing them |

Scenes are imported on first use (`App._scene_class`). A module that does not
exist makes the scene "unavailable" (`has_scene` returns False); a module
that exists but fails to import raises, so a broken scene is loud.
`SCENE_NAMES = tuple(SCENES)` feeds `--scene`.

### 3.3 Switching scenes

`App.switch(name, **kwargs)`:

1. Looks the class up. An unknown or missing scene falls back to `flight`,
   prints a line, and (for `build`) toasts `strings.NO_WORKSHOP`.
2. Calls `exit()` on the old scene and drops it.
3. Builds the new scene and calls `enter(app, **kwargs)`. If `enter` raises,
   no scene is active.
4. Runs `gc.collect()`. Scenes and their helpers hold references to each
   other (the flight scene's `EventReactions`, `FlightControls` and
   `FlightReport` all keep `scene`), so a left scene is only freed by the
   cycle collector; a scene change is a still frame, so this is where to pay
   for it (DECISIONS entry 30).
5. Resets `esc_offered` and shows the fallback note if there was one.

A scene that asks for a switch from inside its own `update` must return
straight afterwards: its object has already been exited. Every such call in
the code is followed by `return` (`BuildScene.update`, `MenuScene.update`,
`StoryDirector._leaving`, `StoryScene.update`).

Scene kwargs in use:

| Scene | `enter` kwargs |
|---|---|
| `flight` | `preset` (default `"pad"`), `design` (a `RocketDesign` or a starter name), `seed`, `intro` (True: the HUD slides in), `director` (story mode) |
| `build` | `design`, `seed`, `from_flight` (True: a match-strike flash and the `relight` sound) |
| `menu` | `page` (`"main"` or `"stories"`), `design`, `seed` (both passed on to free flight) |
| `story` | `story` (an id for a new run), `state` and `progress` (carry on a run), `resume`, `beat` (tools) |
| `story_flight` | `state`, `progress`, `seed`, `director` |

Every switch from a flight or the workshop passes `seed=self.system.seed`,
so `--seed` lasts the whole run.

### 3.4 Which scene opens

`App.opening_scene()`: `--scene` if given; `flight` for `--preset`; else
`menu` if it exists; else `free_flight_scene()`.

`App.free_flight_scene()` is what FREE FLIGHT on the menu opens: `flight`
(the cold open, on the pad with one key hint) when `session.cold_open` is
true, which is `config.COLD_OPEN and not session.seen_opening`; otherwise
`build`. `seen_opening` is set by the first liftoff ever
(`Session.mark_opening_seen`, called from `FlightReport._on_liftoff`).

`App.begin()` handles `--story NAME`: it calls
`game.scenes.menu.start_story(app, NAME, seed)` and falls back to the menu
if story mode is off or the id is unknown.

### 3.5 The frame

`App.step(dt, finish=False)` is one whole frame. `App.run` calls it in a
loop; tools call it directly.

```
esc_offered -= dt
for event in pygame.event.get(): _handle_event(event)
    QUIT                -> quit()
    focus lost, minimised, back -> pause.window_event (holds a flight and the sound; DECISIONS entry 71)
    every event         -> the pads and the last-device tracker first (pad notes through notify)
    Options / Menu      -> press_escape(), as Esc
    Esc                 -> press_escape(): scene.on_escape() if it has one; if that returns False -> App.escape()
    F3, F12 while the scene is `capturing` (the Controls page waits for a key) -> the scene, which refuses them
    F3                  -> toggle the frame-time overlay
    F12                 -> capture() into <project>/captures/, toast "Saved <name>"
    anything else       -> pause.handle_event while paused (the scene gets nothing), else scene.handle_event(event)
scene.update(dt)                       dt real seconds; skipped while paused: the audio is told paused instead,
                                       and pause.update lets the HUD's toasts finish moving (Hud.settle)
ui.fill((0, 0, 0, 0))                  the App clears the UI surface, once
F3 overlay drawn first (if on)
(self.scene or scene).draw(renderer, ui)   update may have switched scene; the new one draws
ctx.finish() if finish                 so "present" measures the GPU, not a queue
window.flip()
returns (update ms, draw ms, present ms)
```

A scene's `draw` must not clear `ui` and must end with
`renderer.end_frame(ui)`, which runs the post chain and composites `ui` on
top. The App flips.

**Esc** has a two-press rule (`App.escape`). On `menu` or `stories` (or when
there is no menu) the first Esc says `strings.MENU_QUIT_AGAIN` ("Esc again to
quit. Your progress is saved.") and a second within `ESC_AGAIN_S` (2.5 s)
quits (DECISIONS entry 72). In a flight or a story flight, with
`config.PAUSE` on, the first Esc pauses (`game/pause.py`, `app.paused`;
DECISIONS entry 71): `step` skips `scene.update`, the pause plate
(`game/ui/pause_plate.py`) is drawn over the frame by the renderer's
`ui_hook`, and a second Esc, however late, goes to the menu. While held, the
engine's one-shots (a leak's hiss, the tower's rush) wait with the world and
go on when it does, or fade if the player flies again or leaves
(`game/pause_sound.py`, `HeldSound`); the music plays on. The toasts finish
sliding in or peeling off (`Hud.settle`) but spend no reading time. Leaving
the window holds a flight too, pauses every sound and the music, and mutes
the engine so nothing new starts until the window comes back. A scripted run
pauses only when asked (`AppOptions(pause=True)`, `pause_away=True`).
Elsewhere (the workshop, or a flight with `PAUSE` off) the first Esc toasts
`strings.MENU_ESC_AGAIN` ("Esc again for the menu. Your rocket will wait.";
in a story run `MENU_ESC_AGAIN_STORY`, "Esc again for the menu. The story
waits here.") through the scene's `notify` and sets
`esc_offered = ESC_AGAIN_S` (2.5 s); a second Esc inside that window goes to
the menu. If a story run is being played (`session.story` has `to_menu`), it
leaves through `run.to_menu()` so the run is saved and the picker resumes it.
A scene can use Esc up first through `on_escape() -> bool`: the workshop puts
a held part away; a flight puts a landing or adrift card away, or from a
crash card goes to the workshop; the menu's picker goes back to the lid; the
story scene saves and goes to the picker in one press.

### 3.6 Fixed steps, real time and the two scripted modes

There are two clocks in a frame and they never mix:

- **Real time.** `dt` passed to `scene.update`. Without `--frames` it is the
  wall clock, `min(clock.tick(60) / 1000, config.MAX_FRAME_DT)` (0.1 s), so a
  hitch can never spiral. With `--frames` it is exactly `FIXED_DT = 1/60`.
- **Sim time.** `World.step(real_dt)` turns real time into fixed physics
  steps of `config.PHYSICS_DT = 1/120` s ([5.4](#54-stepping-time)). Warp and
  slow motion scale sim time, never `PHYSICS_DT`.

A run is **scripted** when `--hidden` or `--frames` is given
(`AppOptions.scripted`). A scripted run:

- is silent (`SDL_AUDIODRIVER=dummy`, `AudioEngine(enabled=False)`);
- keeps its saves in memory unless `FAR_LANTERN_SAVES` is set
  ([4.3](#43-which-store-a-run-uses));
- seeds the name generator with `--seed` or `config.DEFAULT_SEED` (7), so
  the rocket's generated name repeats;
- with `--frames N` steps exactly N frames of 1/60 s, waits for the GPU each
  frame, then saves `--screenshot` and prints one timing line. The first
  `WARMUP_FRAMES = 10` frames (first-use baking) are left out of the
  averages. Example, checked:

```
$ .venv/bin/python main.py --preset orbit --frames 120 --hidden --screenshot /tmp/orbit.png
saved /tmp/orbit.png
frames 110 (after 10 warm-up)  update 0.50 ms  draw 2.79 ms  cpu total 3.29 ms  worst 6.97 ms  gpu finish + flip 8.98 ms
```

`--hidden` creates the window with `pygame.HIDDEN` (in
`render/window.create_window`). It needs `--frames`, or the window could
never be closed. Never open a visible window from a script or a test.

### 3.7 The scene contract

`game/scenes/base.py` defines `Scene` (a `Protocol`) and `BaseScene` (do
nothing defaults). The five methods:

| Method | Called |
|---|---|
| `enter(app, **kwargs)` | once, when the scene becomes active |
| `exit()` | once, when it is replaced or the game quits; release what `enter` created (GPU sprites, sounds) |
| `handle_event(event)` | for every pygame event the App did not keep |
| `update(dt)` | once a frame, real seconds |
| `draw(renderer, ui)` | once a frame; end with `renderer.end_frame(ui)` |

Optional hooks the App looks for with `getattr`: `notify(text, kind)` (App
messages such as "screenshot saved") and `on_escape() -> bool`.

### 3.8 The scene graph

```mermaid
flowchart LR
    menu((menu)) -- "1 FREE FLIGHT, first time" --> flight
    menu -- "1 FREE FLIGHT, after" --> build
    menu -- "0 LEARN TO FLY (the tutorial story)" --> story
    menu -- "2 STORY, pick a kit" --> story
    build -- "LAUNCH (Enter)" --> flight
    flight -- "B" --> build
    build -- "MENU button" --> menu
    flight -- "Esc (pause), Esc" --> menu
    build -- "Esc, Esc" --> menu
    story -- "a flight beat" --> story_flight
    story_flight -- "flight over" --> story
    story -- "Esc, or the card" --> menu
    story_flight -- "Esc (pause), Esc (run saved)" --> menu
    menu -- "C Controls" --> controls
    controls -- "Esc, Backspace" --> menu
```

The workshop and the flight share one picture at the moment of the swap:
LAUNCH eases the workshop camera to the flight scene's first framing before
switching, and the flight scene's HUD then slides in (`intro=True`). The
menu does the same for FREE FLIGHT ([8](#8-the-menu-scene)).

## 4. The session and the save files

### 4.1 `Session`

`game/scenes/session.py`. One `Session` lives on `app.session` for the whole
process. Everything that must survive a scene change lives here, never in a
scene (CLAUDE.md rule).

| Field | What | Saved in |
|---|---|---|
| `store` | the `SaveStore` this run uses | - |
| `rng` | `random.Random`, seeded in scripted runs (names repeat) | - |
| `design` | the rocket on the workbench (`RocketDesign`) | `last_design.json` |
| `name` | its `NameTag` ("Patient Kettle", mark II) | `last_design.json` |
| `borrowed` | the rocket came from `--preset` or `--design` and is not the player's yet | not saved |
| `logbook` | `Logbook`: flights flown, firsts, the height record | `progress.json` |
| `awake` | `Discoveries.to_dict()`: which worlds are awake | `progress.json` |
| `records` | `Records`: best time per free-flight goal | `progress.json` |
| `goal_id` | the goal the player picked ("" lets `goals.default_goal` choose) | `progress.json` |
| `stories` | `StoryProgress.to_dict()`, kept as a plain dict | `progress.json` |
| `seen_opening` | the player has launched at least once, ever | `progress.json` |
| `clock` | real seconds since start; drives cloud drift so the sky does not jump between scenes | not saved |
| `flights` | flights begun this run (key hints stay for `tuning.HINT_FLIGHTS` = 3) | not saved |
| `title_shown` | the big title has had its moment this run | not saved |
| `story` | the `StoryFlow` being played, if any | not saved (it saves `stories`) |
| `bindings` | the run's controls (`game/input/bindings.Bindings`): keys, PlayStation and Xbox buttons, the Button pictures choice; scenes find it with `bindings.of(app)` | `controls.json` (only the rows changed from the defaults) |

Methods: `Session.start(store, seed)` reads both files; `current_design()`
returns the workbench rocket (the Starter if there is none, not a copy);
`adopt(design, save=True)` makes a rocket the workbench rocket and, with
`save`, the player's own (clears `borrowed`, writes the file);
`save_design()` writes nothing while `borrowed`; `save_progress()` writes the
whole progress document; `story_progress()` reads `stories` into a
`StoryProgress`; `save_story(progress)` stores it and writes;
`mark_opening_seen()`; `save_controls()` (the Controls page, after every
change); the property `cold_open`.

### 4.2 `SaveStore` and the file shapes

`game/saves.py`. `SaveStore(directory)` keeps named JSON documents in
`<directory>/<name>.json`; `SaveStore(None)` keeps them in memory only.

- `read(name, default)` returns a deep copy; a missing, unreadable or
  non-object file gives `default` (an unreadable or non-object file also
  sets `last_error`; a missing one does not). It never raises.
- `write(name, data)` writes `<name>.json.tmp` and `os.replace`s it over the
  real file (all or nothing). It returns False with `last_error` set rather
  than raise.
- `delete(name)`.

```
saves/last_design.json   {"design": RocketDesign.to_dict(), "name": NameTag.to_dict()}
saves/progress.json      {"seen_opening": bool, "logbook": {...}, "awake": {"awake": [ids]},
                          "records": {...}, "goal": "orbit", "stories": StoryProgress.to_dict()}
saves/controls.json      Bindings.to_dict(): {"version": 1, "keyboard": {...}, "playstation": {...},
                          "xbox": {...}, "pictures": "auto"}
```

`controls.json` is read leniently (`Bindings.from_dict`): an unknown action
or a bad input is dropped and its default kept. Saves made before the worlds
took real names still load: old world ids (`"nib"`) and goal ids
(`"land_nib"`) are read as the ones they became (`system_gen.LEGACY_IDS`,
`logbook.LEGACY_GOALS`); what went with Corra is dropped.

`Session.start` loads each part on its own, inside `try`, and leaves out
whatever is missing or of the wrong shape, as if it were not there: the
design and its name load together or not at all; `logbook`, `records` and
`stories` each fall back to empty. A bad save never stops the boot and is
overwritten by the next save. `StoryProgress.from_dict`,
`StoryState.from_dict` and `Clock.from_dict` are equally forgiving.

### 4.3 Which store a run uses

`App._start_session`, first match wins:

1. `AppOptions(saves_dir=DIR)` (scripts only): files in `DIR`.
   `tools/smoke.py` uses `<out>/saves`.
2. `--fresh`: memory only.
3. Scripted (`--hidden` or `--frames`) **and `FAR_LANTERN_SAVES` not set**:
   memory only.
4. Otherwise `saves.default_dir()`: `$FAR_LANTERN_SAVES` if set, else
   `<project>/saves` (`config.SAVES_DIR`).

So a scripted run with `FAR_LANTERN_SAVES` in its environment does write
files there. Story flights always fly in a separate in-memory sandbox
session ([15.1](#151-a-run-across-scenes-storyflow)), whatever the run.
F12 is outside all of this: it always writes into `<project>/captures/`.

### 4.4 When each file is written

| Call | When |
|---|---|
| `session.save_design()` | every workshop edit, rename and load (`BuildScene._save`); LAUNCH (`adopt`); the first liftoff of a flight (`FlightReport._on_liftoff`); leaving the workshop (`BuildScene.exit`) |
| `session.save_progress()` | the first liftoff (opening seen, flight counted); every report (`FlightReport._make`, `close`); every goal met; a world waking (`EventReactions.announce`); leaving a flight (`FlightScene.exit`); picking a goal in the workshop |
| `session.save_story(progress)` | after every story beat (`StoryFlow.save`, `story.save`), on Esc in a story, and at the story card |
| `session.save_controls()` | after every change on the Controls page (a rebind, a swap, a reset, the Button pictures choice) |

## 5. The simulation

`game/sim`. The model, the formulas and the measured tables are in
[docs/PHYSICS.md](../PHYSICS.md); this section is about how the code is put
together and where each behaviour lives, so a change lands in the right
place. Every number quoted is in the file named or in `game/config.py`,
section "Simulation".

### 5.1 Files

| File | Holds |
|---|---|
| `parts.py` | `PartDef`, `CATALOG` (14 parts), `PALETTE_ORDER`. Data only |
| `system_gen.py` | `BodySpec`, the `SYSTEM` (the Solar System, `sol`) and `RED_DUST` tables, `SystemDef`, `SYSTEMS`, `LEGACY_IDS` and `LEGACY_SYSTEMS` (the old invented ids), the terrain generators, `generate_system` |
| `bodies.py` | `Body` (rails, terrain lookup, air density), `SolarSystem` (tree, `get`, `site`, `extent`) |
| `orbit.py` | `Orbit` and closed-form Kepler maths: elements, propagation, event times, sampling, Hohmann |
| `partgraph.py` | `PlacedPart` and the part-graph helpers: occupancy, adjacency, components, blocked engines, fuel groups, splits, drag areas, mass properties |
| `design.py` | `RocketDesign` (placement, `validate`, `stats`), `DesignStats`, staged delta-v, `starter_designs` |
| `vessel.py` | `Vessel` (one rigid body built from the parts), `Plume`, `EngineState`, `Chunk` |
| `flight.py` | `advance(v, dt)`: one fixed step of engines, steering, air and gravity; `run_engines`; `control_command` |
| `contact.py` | `resolve(v)`: terrain contact, damage, impulses; `ContactResult`; `clearance` |
| `debris.py` | `Debris`, `step_all`, `coast_all` |
| `events.py` | `SimEvent`, `EVENT_KINDS`, `EVENT_DATA`, `WARP_REFUSALS`, `WARP_DROPS` |
| `prediction.py` | `TrajectoryPatch`, `predict`, `find_encounter` |
| `world.py` | `World`: the step, ground logic, staging, debris, spheres of influence, `predict`, `situation` |
| `warp.py` | `WarpMixin`: `set_warp`, rails warp, the half-step sync, `state()` |
| `placement.py` | `PlacementMixin`: `load_design`, `place_on_pad`, `place_in_orbit`, `place_landed` |
| `features.py` | `FeaturesMixin`: composes the three below and their per-step hooks |
| `parachute.py` | `ParachuteMixin`, `ChuteState`, `Canopy` |
| `escape.py` | `EscapeMixin`, `EscapeBurn`, `pod_group` |
| `failure.py` | `FailureMixin`, `Failure` |
| `clock.py` | the world clock: time of day at the pad, `start_time` |
| `missions.py` | `mission_designs`, `MISSION_STARTS`, `mission_world`, `start_mission`, `fly_site_landing`, `CREW_MASS_KG` |
| `autopilot.py` | `GravityTurnAutopilot`, `TransferAutopilot`, `LandingAutopilot`, `fly_to_orbit`, `fly_transfer`, `fly_landing` |
| `interplanetary.py` | flights between planets: `hohmann_lead`, `plan_departure`, `PlanetTransferAutopilot`, `fly_interplanetary` (Land on Mars's par was measured with it) |

`World` is `class World(WarpMixin, PlacementMixin, FeaturesMixin)`: the
mixins only make sense as part of `World` and use its fields freely. Public
names are re-exported from `game.sim` (`game/sim/__init__.py`).

### 5.2 Bodies and the two solar systems

**Data in, physics derived.** A system is a tuple of `BodySpec` rows, parents
before children. Only radius, surface gravity, orbit radius, starting phase,
atmosphere and terrain style are typed in. `generate_system(seed, system)`
derives the rest, so a table cannot drift from the physics:

- `mu = gravity * radius**2`
- orbit period `orbit.circular_period(parent.mu, orbit_radius)`, negated for
  `clockwise=True`
- sphere of influence `orbit.soi_radius(orbit_radius, mu, parent.mu)`, which
  is Laplace's `a * (mu / mu_parent) ** 0.4`; the root's is `math.inf`
- the look, `make_visual(kind, seed * 1000 + index, atmo_height)`
  (`game/visuals.py`); with `config.HOOK_AWAKEN` on, every world of a
  `dormant` system other than the home world and the star starts with
  `visual.awaken = DORMANT_AWAKEN` (0.15). The sim never reads `visual`.
- the terrain, `make_terrain(spec, body_seed, pad_angle, pad_height)` with
  `body_seed = seed * 1000 + index`: 1024 heights
  (`config.TERRAIN_SAMPLES`) from `random.Random(body_seed * 7919 + 13)`,
  styled `hills` (sine octaves with whole
  wave numbers, so the ring wraps), `craters` (bowls with raised rims),
  `ridges` (folded sines plus a couple of dimples) or `none`. The home world
  is flattened at the pad: level for `PAD_FLAT_M` (28 m) either side, blended
  into the hills over `PAD_BLEND_M` (70 m), at the system's pad height.

`SYSTEMS` registers the two systems:

| System | Bodies (parent) | Home | Pad / sites | Dormant worlds |
|---|---|---|---|---|
| `sol` (`SYSTEM`) | the Sun (star); Mercury, Earth, Mars, Jupiter (the Sun); the Moon (Earth); Io, Europa (Jupiter) | Earth | pad at `PAD_ANGLE` = pi/2, 3 m high | yes |
| `red_dust` (`RED_DUST`) | the Sun (star); Earth, Mars (the Sun); Phobos, Deimos (Mars) | Mars | pad and `base` at `MARS_BASE_ANGLE` = pi/2, 2 m high | no |

The `sol` system was `tarn` until 2026-11-28 (Auren, Kiln, Tarn, Nib, Corra,
Gloam and Mote). Earth and the Moon kept Tarn's and Nib's rows, so their
ground and every timing are unchanged. `SystemDef.aliases` lets
`SolarSystem.get` still answer to an old id (`LEGACY_IDS`: `"tarn"` finds
Earth, `"nib"` the Moon; Corra has no successor), and `generate_system`
builds `sol` when asked for `"tarn"` (`LEGACY_SYSTEMS`). A body's name may
carry its article ("the Moon", "the Sun"); lines that start with a name raise
its first letter (`strings.opening_capital`).

Headline numbers (seed 7, `tools/sim_report.py`): Earth is 1000 m in radius
with surface gravity 9 m/s^2 and air to 140 m; low orbit is 196 m at 86.7 m/s,
87 s a lap. Mars is 1200 m, 3 m/s^2, air a tenth as dense and 90 m deep; low
orbit is 144 m at 56.7 m/s, 2.5 minutes a lap. The full tables are in
PHYSICS.md section 3; re-paste them with `tools/sim_report.py --markdown`
after a change.

**`Body` at run time** (`bodies.py`):

- Rails. `local_position_at(t)` and `local_velocity_at(t)` are closed-form
  circles; `position_at(t)` and `velocity_at(t)` sum them up the tree (the
  root sits at the origin). Bodies never integrate and never spin
  (DECISIONS entry 6), so warp cannot make a moon drift and the ground never
  slides under a lander.
- Terrain. `terrain_height(angle)` interpolates linearly between the 1024
  samples (sample `i` is at angle `2*pi*i/N`, the ring wraps);
  `terrain_sample(angle)` also returns the slope, which `contact.py` uses for
  the ground normal; `surface_radius`, `surface_normal`, and the vectorised
  `terrain_heights`. The array is the single truth for collision and drawing.
  After editing it in place call `body.refresh_terrain()` and
  `renderer.set_terrain(body.id, body.terrain)`.
- Air. `air_density(altitude)` is an exponential shifted to reach exactly
  zero at `atmosphere_height`:
  `rho0 / (1 - e^(-top/H)) * (e^(-h/H) - e^(-top/H))`. No step at the edge.
- Derived: `surface_gravity`, `circular_speed(alt)`, `circular_period(alt)`,
  `escape_speed(alt)`, `low_orbit_altitude` (the larger of 1.4 times the air,
  the highest hill plus 30 m, and 0.12 radius).

**`SolarSystem`**: `bodies` (parents first), `root`, `home`, `pad_angle`,
`name` (which table built it), `sites` (`{"pad": (body_id, angle), ...}`),
`aliases` (old id to id), `get(id)`, `site(name) -> (Body, angle)`, `extent` (a radius that contains
every orbit, used to clip escape paths).

### 5.3 Kepler and patched conics

**One world pulls at a time.** A vessel feels only the body whose sphere of
influence it is in (`vessel.body`). Its `x, y, vx, vy` are relative to that
body's centre, in a non-rotating frame, world +y up.

`orbit.py` is closed-form, so a state can be moved any amount of time with
no accumulated error. That is what makes rails warp exact and the drawn
trajectory free of drift.

- `elements(mu, x, y, vx, vy) -> Orbit` (`a`, `e`, `w` periapsis angle, `sgn`
  direction, `m0`, `n`, `p`, `b`, `energy`).
- Ellipse or hyperbola is decided by the sign of the energy, never by `e`: a
  vertical launch is a rectilinear orbit with `e = 1` and `a > 0`.
  Near-parabolic energy is nudged off zero (`_ENERGY_FLOOR`).
- Near-circular orbits (`e < 0.3`) are oriented with the true anomaly,
  eccentric ones with `(r, r.v)`, each where it is well conditioned.
- `anomaly_at(orb, dt)` solves Kepler's equation (Newton; elliptic and
  hyperbolic forms); `state_at(orb, dt)`; `time_to_radius(orb, r, outbound)`;
  `time_to_periapsis`, `time_to_apoapsis`; `sample_anomalies` and
  `sample_conic` (uniform in anomaly, which is what makes the encounter
  search cheap); `hohmann`, `capture_delta_v`, `wrap_angle`.

### 5.4 Stepping time

`World.step(real_dt)` is the only call a scene makes each frame.

```
real_dt = min(real_dt, MAX_FRAME_DT)
level = WARP_LEVELS[warp_index]                 (1, 2, 4, 10, 50, 100, 1000)
if level > PHYSICS_WARP_MAX (4):
    if rails allowed: _rails_step(real_dt * level * time_scale); return
    else: _drop_warp(code); level = 1
accumulator += real_dt * level * time_scale
n = floor(accumulator / PHYSICS_DT)             PHYSICS_DT = 1/120 s
if n > SIM_MAX_STEPS_PER_FRAME (64): n = 64, accumulator = 0
run _physics_step(PHYSICS_DT) n times
```

`time_scale` is 1 normally and `config.SLOW_MO_SCALE` (0.25) during the
crash slow motion; the flight report sets it. Physics warp (2x, 4x) runs more
fixed steps; rails warp (10x and up) leaves the integrator entirely
([5.13](#513-time-warp-two-tiers)). `World.simulate(seconds, on_step)` runs
fixed steps ignoring warp, for tests, presets and autopilot helpers.

One physics step, `World._physics_step(dt)`, in order:

1. If the velocity is "synced" (rails warp left it so), put it back to the
   stored half-step form (`_to_stored`, [5.5](#55-the-integrator)).
2. A destroyed vessel only advances time and the debris.
3. `_features_before(dt)`: parachute pull, escape motor, leaks
   ([5.19](#519-the-parachute)-[5.21](#521-injected-failures)).
4. `flight.advance(vessel, dt)`: engines, steering, air, gravity, contact,
   integration. Returns a `ContactResult` or None.
5. `_keep_leaking_boosters()`: a booster with a pending or active failure is
   not dropped when dry.
6. `time += dt`.
7. Engine events (`engine_on`, `engine_off`, `fuel_out`), `liftoff` (a
   landed vessel freed by thrust), then dropping dry boosters (not on a step
   where parts broke, because the contact report indexes the current part
   list).
8. Ground: inside a non-landable body (star, gas giant) is a crash with cause
   `star` or `gas`; a contact goes to `_on_contact` ([5.11](#511-contact-landing-and-damage));
   otherwise the airborne timers run.
9. If still alive: `atmo_enter` / `atmo_exit`; sphere-of-influence check;
   every `ORBIT_CHECK_STEPS` (30) steps the `orbit_reached` check; the
   coasting flag that lets the prediction be reused.
10. Debris steps, then `_features_after(dt)` (chute timers, escape burn end,
    break-ups).

### 5.5 The integrator

`flight.advance(v, dt)` is semi-implicit (symplectic) Euler at
`PHYSICS_DT`: forces, then `v += a dt` and `omega += alpha dt`, then contact
impulses on the new velocity, then `x += v dt` and `angle += omega dt`. It is
the hot loop: plain floats and `math`, no numpy, no allocation beyond a few
tuples.

In order:

1. `run_engines(v, dt)` ([5.8](#58-engines-and-fuel)).
2. **Pinned.** A landed vessel stays put while its thrust is at most its
   weight (`LIFTOFF_THRUST_RATIO` = 1.0) and the player is not steering it
   upright; it only updates its felt acceleration and air density. Thrust
   above weight frees it (`lifted_off`, which becomes a `liftoff` event).
   Steering frees it only when it lies more than `SIM_RIGHTING_TILT_DEG` (20)
   from upright, so the player can rock it back onto its legs.
3. **Control authority** = the parts' reaction torque plus the gimbal torque
   of burning engines, never below `inertia * SIM_SAS_MIN_ACCEL`.
   `control_command` turns the player's steer or SAS into a command in -1..1
   ([5.10](#510-steering-and-sas)). Standing on the ground with thrust at most
   weight and hands off, or hanging under a canopy in `hold`, SAS lets go.
4. **Thrust.** Each burning engine pushes along the nose from its nozzle;
   gimballed engines deflect by `u * gimbal`. The lever arms come from the
   nozzle's grid position relative to the centre of mass, so an off-centre
   engine spins the craft with no special case. Then the outside forces the
   features set (`ext_fwd`, `ext_right`, `ext_torque`) are added.
5. **Air** ([5.7](#57-aerodynamics-and-the-centre-of-pressure)).
6. **Integrate velocities** with gravity `-mu r / |r|^3`.
7. **Ground.** When any part could be near the ground
   (`r - bound_radius < radius + terrain_max + 0.05` on a landable body),
   `contact.resolve(v)` edits the velocity and nudges the position.
8. **Integrate positions** and low-pass the felt acceleration over
   `FELT_SMOOTHING` (0.06 s) so impulses do not spike the lantern.

**The half step.** After a step the stored velocity belongs half a step
before the stored position (a leapfrog). Orbit maths wants both at one
instant, so `World.state()` adds half a step of gravity before returning
`(x, y, vx, vy)`. Use `world.state()`, never the raw vessel fields, for
orbit maths; the difference is a few centimetres a second. Rails warp keeps
the vessel "synced" while it is in charge (`_to_synced`, `_to_stored`).

### 5.6 A vessel built from the part grid

**The design is data.** `RocketDesign` (`design.py`) is a name and a list of
`PlacedPart(part_id, gx, gy, flip)` on a grid `config.GRID_W` (10) cells
wide and `config.GRID_H` (18) tall, one cell `config.CELL_M` (1 m). A part
fills cells `[gx, gx+width) x [gy, gy+height)`; +gy is toward the nose,
`gy = 0` the tail. The centreline sits between `gx = 4` and `gx = 5`.

- `can_place(part_id, gx, gy, flip) -> (ok, reason)`: inside the grid,
  nothing already there, and touching: a stack part must touch a part beside
  it or a non-side part above or below; a side part (fin, leg, booster) must
  have something beside it to hang on. The reason is a ready-made sentence.
- `place` turns a side part to face its neighbour (`side_flip_for`).
- `validate() -> (ok, message)`: something there, exactly one pod, all
  connected, at least one engine with open space under it.
- `stats(body) -> DesignStats`: wet, dry and fuel mass, thrust, TWR on the
  body (9 m/s^2 when none), delta-v over all stages, centre of mass and of
  pressure, thrust offset, size, stage count, per-stage delta-v, burn time,
  and warnings (no pod, loose parts, a blocked engine not waiting above a
  decoupler, TWR below 1 or 1.15, thrust more than `THRUST_OFFSET_WARN_M`
  (0.12 m) off the centre of mass, top-heavy, no fuel).
- `signature()` is a stable key for sprite caches; `to_dict` / `from_dict`
  (unknown part ids are dropped).
- `starter_designs()`: `Starter` (one stage), `Explorer` (boosters, a
  decoupler, a legged lander), `Hopper` (a tiny legged lander). Fresh copies
  every call.

**The part graph** (`partgraph.py`), used by design, vessel, staging and the
features:

| Function | Rule |
|---|---|
| `occupancy(placed)` | every occupied cell to its part index |
| `adjacency(placed)` | two parts are attached when they share a cell edge, except that a side part grips only sideways (it is not held by what sits above or below it) |
| `components(count, adj, skip)` | connected groups, deterministic order |
| `blocked_engines(placed)` | engines with any part within `ENGINE_CLEARANCE_CELLS` (1) below the nozzle |
| `fuel_groups(placed, adj)` | parts that share propellant: connected without crossing a decoupler |
| `lowest_decoupler(placed)` | the next decoupler to fire: lowest row, then leftmost |
| `keeper_index(placed)` | what "the vessel" is after a split: the pod, else the topmost part |
| `split_without(placed, removed, attach_removed)` | kept indices and dropped groups once some parts stop connecting things; a fired decoupler rides with the group below it |
| `aero_table(placed)` | per-part drag areas ([5.7](#57-aerodynamics-and-the-centre-of-pressure)) |
| `mass_properties(placed, fuel)` | mass, centre of mass, inertia; each part a uniform rectangle |

**`Vessel`** (`vessel.py`) is one rigid body. There is no joint solver
(DECISIONS entry 4). `Vessel(design, body)` copies the design and calls
`rebuild()`, which recomputes every cache after the part list changes
(start, staging, damage, the escape tower):

- `_engines`: one `EngineState` per engine that can fire (not blocked):
  nozzle position (bottom centre of the part), thrust, exhaust velocity,
  gimbal, whether it is throttleable, and for liquid engines the tanks it
  draws from (the tanks in its fuel group, sorted by row then column).
- `_aero` from `aero_table`; `_reaction_torque` summed over parts;
  `_tolerance` per part (its `impact_tolerance`).
- `_contact_points`: the outline corners of the parts, leaving out corners
  buried inside the rocket; a corner shared by several parts belongs to the
  toughest of them, so a leg beside an engine takes the knock.
- `_mass_items`: dry mass, centre and shape term per part, with
  `cargo_mass` (crew, samples; `set_cargo(kg)`) added to the keeper part.

`refresh_mass(shift=True)` recomputes mass, centre of mass and moment of
inertia (rectangles plus the parallel-axis term, times `CELL_M**2`). With
`shift` the vessel's position follows the centre of mass as fuel drains, so
no part jumps on screen, and its velocity is corrected for the spin. It runs
after every `MASS_REFRESH_FRACTION` (0.2 %) of the mass has been burned, and
after every rebuild. It also refreshes `_bound_radius`, `_bottom_offset`,
`fuel` (tanks), `booster_fuel` and `stage_fuel` (fuel the working engines can
reach).

Grid to world, where `a` is `vessel.angle` (the nose points along
`(cos a, sin a)`; a rocket on the pad at the top of the world has
`a = pi/2`):

```
right   = (gx - com_gx) * CELL_M
forward = (gy - com_gy) * CELL_M
local   = (x, y) + forward * (cos a, sin a) + right * (sin a, -cos a)    # relative to vessel.body
```

`vessel.grid_to_local(gx, gy)` does exactly this. Add
`body.position_at(t)` for an absolute position.

Read-only queries: `altitude()` (above the terrain below), `altitude_asl()`,
`speed()`, `vertical_speed()`, `horizontal_speed()`, `up_angle()`, `tilt()`,
`com_grid()`, `felt_acceleration()` (forward and left, without gravity),
`plumes()`, `world_position(t)`, `fuel_fraction()`, `max_thrust`,
`stages_left` (decouplers not yet fired), `has_legs()`, `delta_v_left()`
(current stage, vacuum).

### 5.7 Aerodynamics and the centre of pressure

`aero_table` gives each part `(centre gx, centre gy, CdA nose-first, CdA
tail-first, lateral CdA)`, treating the 2D rocket as `AERO_DEPTH_M` (1 m)
deep:

- **Nose-first area**: the width of the part's top edge that has nothing
  above it in its column, times the part's `drag_coefficient`. A nose cone
  (0.35) therefore shields the stack below it; a blunt pod on top pays full
  price.
- **Tail-first area**: the exposed bottom edge times `AERO_BASE_CD` (1.15;
  for a side part, also times its `drag_coefficient`).
- **Lateral area**: height times `AERO_LATERAL_CD` (1.0; side parts times
  `AERO_SIDE_PART_LATERAL`, 0.35) plus `fin_area * AERO_FIN_CD` (2.2).

In `flight.advance`, inside the air, each part feels drag on its own air
velocity (the vessel's plus the spin at that point), applied at its centre:
`k = 0.5 * rho * |u|`, axial `-k * CdA * u_fwd`, lateral `-k * a_lat * u_right`.
The torques fall out of the lever arms, so fins low down keep the nose
forward and a top-heavy rocket flips. A little extra linear spin damping
(`SIM_AERO_SPIN_DAMPING`, 0.6) settles rocking. `dynamic_pressure`
`= 0.5 * rho * v^2` is stored on the vessel for the parachute and the HUD.

The **centre of pressure** in `DesignStats.cop` is the lateral-area-weighted
centre of the parts; `stats` warns "Top-heavy in the air" when it sits more
than a quarter cell above the centre of mass.

### 5.8 Engines and fuel

`flight.run_engines(v, dt)`:

1. The throttle command eases toward `input_throttle` at
   `SIM_THROTTLE_SLEW` (5 per second). Any throttle above zero sets
   `boosters_lit`.
2. **Liquid engines** (throttleable) each need
   `thrust * cmd / exhaust_velocity * dt` kg and draw it from their tanks,
   **lowest row first**. Tanks on the same row drain in equal shares; one
   that runs short passes the rest on. That keeps a mirrored rocket balanced
   as it empties. `power = cmd * got / need`.
3. **Boosters** (not throttleable) burn flat out from their own fuel once
   `boosters_lit`. A dry booster is listed in `_empty_boosters` and dropped
   by the world at the end of the step.
4. `thrust_now`, `throttle` (thrust over available thrust) and the private
   flag `_fuel_out` (an engine wanted fuel and got none; the world turns it
   into one `fuel_out` event) are set; mass is reduced and the mass
   properties refreshed when due.

Burn rates are `thrust / exhaust_velocity`: Bell Engine 109.6 kg/s, Wick
Engine 50.0, Kindling Booster 90.9 (PHYSICS.md parts table). Delta-v in the
workshop is staged (`design._staged_delta_v`): each stage burns its
reachable fuel, then drops what is below the lowest decoupler.

### 5.9 Staging and boosters

`World.stage()` (Space in flight when not on the ground): fires
`lowest_decoupler`, splits with the decoupler riding the dropped half,
pushes each dropped chunk and the vessel apart along the line between their
centres with `SIM_SEPARATION_IMPULSE` (500 N s), adds the chunks as debris,
unpins a landed vessel, and emits `staged`. Returns False when there is no
decoupler.

Dry boosters drop by themselves (`World._drop_boosters`): split, a sideways
kick of `SIM_BOOSTER_KICK` (140 N s) toward the booster's side, a small
tumble, `booster_dropped`.

Debris keeps at most `SIM_MAX_DEBRIS` (24) pieces; the oldest are forgotten.

### 5.10 Steering and SAS

`vessel.input_steer` (-1..1, positive counter-clockwise, so A turns the nose
left) and `vessel.sas_mode` (`SAS_MODES`: `off`, `hold`, `prograde`,
`retrograde`, `up`) are written by the scene; T cycles
`game/scenes/tuning.SAS_CYCLE` (hold, prograde, retrograde, up, off).

`flight.control_command(v, torque_max)`:

- **Manual steering** wins whenever the stick is off centre, and forgets the
  held heading. Light craft are scaled down to `SIM_STEER_MAX_ACCEL`
  (2.2 rad/s^2; not on the ground, where it needs all it has), and the
  command fades as the spin nears `SIM_STEER_MAX_RATE` (0.7 rad/s, about
  40 degrees a second), so a held key turns steadily.
- **SAS** picks a target with `sas_target`: `up` is radial; `prograde` and
  `retrograde` follow the velocity and its turn rate under gravity (below
  `PROGRADE_MIN_SPEED`, 0.5 m/s, they fall back to hold); `hold` captures the
  heading where the current spin can be stopped, so letting go never bounces
  back. It then follows a braking curve: the turn rate it asks for is the
  smaller of `SIM_SAS_GAIN * error` and `sqrt(2 * alpha_brake * error)` with
  `alpha_brake = alpha * SIM_SAS_BRAKE`, and the command is
  `(w_wanted + target_rate - w) * SIM_SAS_DAMPING / alpha`, clipped. It never
  overshoots however little torque the craft has.

Autopilots fly through exactly these inputs plus `vessel.hold_angle` (a
property; writing it resets the capture).

### 5.11 Contact, landing and damage

`contact.resolve(v)` tests every contact point against `Body.terrain` (what
the player sees is what they hit):

1. **Penetration and normal** from the terrain height and slope at that
   corner's angle. Corners outside `radius + terrain_max` are skipped.
2. **Damage, before any impulse.** For each corner moving into the ground,
   `impact = hypot(normal speed, SIM_IMPACT_SIDE_WEIGHT * side speed)`
   (0.35). Above `CRASH_SPEED` (22 m/s) the whole vessel is lost (`fatal`).
   Above the owning part's `impact_tolerance` that part breaks. Breaking
   parts soak up `SIM_CRUMPLE_ABSORB` (0.5) of the largest broken tolerance
   of speed (a crumple zone), and their corners leave the solve. That is why
   a hard landing can cost an engine and still leave the pod standing.
3. **Sequential impulses**: `SIM_CONTACT_ITERATIONS` (6) passes of normal
   impulses (never pulling) and friction (`SIM_CONTACT_FRICTION`, 0.25, low so
   a skidding lander slides rather than trips).
4. **Push-out** of the deepest corner by `SIM_CONTACT_CORRECTION` (0.4) of
   the penetration beyond `SIM_CONTACT_SLOP` (0.01 m); rocking damped by
   `SIM_CONTACT_SPIN_DAMPING` (1.5/s); the support span either side of the
   centre of mass, which decides `stable`.

`World._on_contact(result, dt)` turns that into game rules:

- `fatal` -> `crash` (cause `impact`). Broken parts -> `part_destroyed` per
  part; if the pod broke, every other group becomes debris and the vessel
  crashes (cause `pod`), otherwise loose groups fall away
  (`split(..., attach_removed=False)`).
- **Touchdown**: the first contact after at least `SIM_AIRBORNE_TIME`
  (0.25 s) in the air emits `touchdown`. It is `safe` when nothing broke,
  the normal speed is at most the limit (`SAFE_LANDING_SPEED`, 6 m/s, when
  every touching corner is a leg; `SAFE_LANDING_SPEED_NO_LEGS`, 2.5, if not;
  at least `SAFE_LANDING_SPEED_CHUTE`, 6, under an open canopy), the side
  speed at most `SAFE_LANDING_SIDE_SPEED` (1.5) and the tilt at most
  `SAFE_LANDING_TILT_DEG` (20).
- `tipped_over` once the tilt passes `SIM_TIP_OVER_DEG` (55), re-armed
  below 60 % of that.
- **Pinning**: after `SIM_SETTLE_TIME` (0.4 s) slower than
  `SIM_SETTLE_SPEED` (0.35 m/s) and `SIM_SETTLE_SPIN` (0.08 rad/s), with
  thrust at most weight and a stable support, the vessel is `landed`: its
  velocity is zeroed and it stops integrating. `landed` is emitted only
  when "upright" changes (a wiggle that changes nothing is not news).

The pad: `World.on_pad()` is true within `PAD_HALF_WIDTH_M` (30 m) of the pad
along the ground and below 5 m. The `liftoff` event carries `from_pad`.

### 5.12 Debris

`Debris` (`debris.py`) has the same position and angle fields as a vessel
(relative to its `body`) plus the `design` to draw and a stable `id`. It is a
point mass with one drag area that tumbles at a steady rate; it does not
collide with the vessel or other pieces and never changes body. On hitting
the ground it emits `debris_impact`; it stays where it lands if slower than
`SIM_DEBRIS_REST_SPEED` (8 m/s) on a landable world, else it is removed.
Leaving its body's sphere of influence removes it. During rails warp
`coast_all` moves pieces analytically and drops any that would hit
something.

### 5.13 Time warp, two tiers

`config.WARP_LEVELS = (1, 2, 4, 10, 50, 100, 1000)`, index
`world.warp_index`. Up to `PHYSICS_WARP_MAX` (4) the sim just runs more fixed
steps. Above it the vessel goes **on rails**: its orbit is evaluated
analytically, exact at any speed.

`World.set_warp(index) -> (ok, reason)`. A rails level is refused, in this
order, when: the vessel is destroyed (`destroyed`); the throttle is open or a
booster burns (`engine`); the escape motor, a leak, or a failure due within
`PENDING_BUSY_S` (2 s) is pushing (`motor`); it touches the ground
(`contact`); it is below the rails floor, which is
`radius + max(atmosphere, terrain_max + SIM_RAILS_GROUND_CLEARANCE) +
SIM_RAILS_MARGIN` (`atmosphere` or `ground`); or the next rails event is less
than `SIM_RAILS_MIN_TIME` (1.5 s) away (that event's code). A landed vessel
may always warp. The codes are stable; `events.WARP_REFUSALS` and
`WARP_DROPS` hold default sentences, and the scene words them through
`strings.warp_refused`.

`_enter_rails` takes the elements and finds the first thing rails must stop
for (`_next_rails_event`): reaching the floor (`atmosphere`, or on an airless
world `ground`, let go `SIM_RAILS_GROUND_LEAD` = 20 s early so there is time
to brake), leaving the sphere of influence (`soi_exit`), or entering a
moon's (`soi_enter`, searched with `SIM_RAILS_SEARCH_SAMPLES` = 2048 samples a
lap so a short pass through a small moon's sphere is not missed). With none
of those on a closed orbit it re-checks after one period (`recheck`),
because the moons move.

`_rails_step(sim_dt)` cuts the engines, sets the state from the conic,
handles up to eight events a frame (switching body for `soi_*`), and at a
real event drops to 1x with `warp_dropped` (data `reason`, `message`). SAS
on rails: `hold` keeps the heading, `up`/`prograde`/`retrograde` set it from
the conic, `off` keeps spinning.

### 5.14 Sphere-of-influence switches

`World._check_soi` runs every unpinned step. It leaves for the parent past
`soi_radius * SIM_SOI_EXIT_FACTOR` (1.005, a little hysteresis) and enters a
child inside its sphere (a cheap ring test first). `_switch_body(new)` adds
or subtracts the body's rail position and velocity at the current time,
resets the orbit and atmosphere flags, drops any rails plan, bumps the
prediction version and emits `soi_change` (`from`, `to`, `speed`). The
flight camera eases the jump away (`CAM_SOI_EASE_RATE`); particles live in
the vessel's body frame, so the scene shifts them.

### 5.15 Trajectory prediction

`World.predict(max_patches=3, samples=128) -> list[TrajectoryPatch]`
returns `[]` while landed or destroyed. It is cached by
`(max_patches, samples, body, _predict_version)` and reused while coasting
for up to `SIM_PREDICT_REFRESH` (0.25 s of sim time), so calling it every
frame is cheap. Anything that changes the path bumps `_predict_version`: a
non-coasting step, staging, damage, a sphere change, a chute opening, the
escape motor, a leak, placement, `invalidate_prediction()`.

`prediction.predict(system, body, state, time, ...)` builds patches:

1. The conic from `elements`. It ends `closed` (a full lap inside the
   sphere), or at the sphere's edge (`escape`, next body the parent).
2. **Ground**: if the periapsis is below the highest hill, sample
   `SIM_PREDICT_SEARCH_SAMPLES` (256) points against the terrain and bisect
   18 times for the impact (`impact`).
3. **Moons**: sample the children's rail positions at each sample's time
   (one cosine each) and find the first entry into a child's sphere
   (`encounter`).
4. The drawn arc is `samples` points; apoapsis, periapsis, their times, the
   period, the end point.
5. For `escape` and `encounter` the state at the end is re-expressed in the
   next body's frame and the next patch begins.

It never raises; on degenerate maths it returns the patches it has. The
conic ignores air: inside an atmosphere it is a vacuum prediction, and the
scene draws that patch dashed.

`world.apsides()` gives `(apoapsis altitude, periapsis altitude)` for the
HUD (apoapsis is `math.inf` on an escape path); `world.orbit()` the elements.

### 5.16 Situation

`World.situation()` returns `crashed`, `landed` (pinned, or touching and
slower than 1 m/s), `flying` (in contact and moving, or inside the air),
`escaping` (open orbit, or apoapsis beyond the sphere of influence),
`orbiting` (periapsis above the air and the highest hill) or `suborbital`.
The HUD, the report, the hints and the goals all read this one function.

### 5.17 Events

The sim reports everything as `SimEvent(kind, time, data)` appended to a
list; scenes call `world.drain_events()` once a frame. Consumers must ignore
kinds they do not know. `x`, `y` are metres relative to the centre of
`body`.

| Kind | Data | Emitted by |
|---|---|---|
| `liftoff` | `body`, `from_pad`, `thrust`, `mass` | `_physics_step` |
| `engine_on`, `engine_off` | `thrust`, `throttle` | `_physics_step`, `_crash`, `_rails_step` |
| `fuel_out` | `stages_left` | `_physics_step` |
| `staged` | `decoupler` (gx, gy), `dropped_parts`, `dropped_mass`, `stages_left`, `x`, `y`, `body` | `stage` |
| `booster_dropped` | `x`, `y`, `body`, `parts` (ids), `side` | `_drop_boosters` |
| `atmo_enter`, `atmo_exit` | `body`, `altitude`, `speed` | `_physics_step` |
| `orbit_reached` | `body`, `pe_alt`, `ap_alt`, `period` | `_check_orbit` |
| `soi_change` | `from`, `to`, `speed` | `_switch_body` |
| `touchdown` | `body`, `speed`, `side_speed`, `tilt_deg`, `safe`, `on_legs`, `hard`, `angle`, `x`, `y`, `under_chute` | `_on_contact` |
| `landed` | `body`, `angle`, `tilt_deg`, `upright`, `on_legs`, `on_pad`, `parts` | `_on_contact` |
| `tipped_over` | `body`, `tilt_deg`, `angle` | `_on_contact` |
| `part_destroyed` | `part_id`, `gx`, `gy`, `x`, `y`, `body`, `speed` | `_break_parts` |
| `crash` | `body`, `cause` (`impact`, `pod`, `star`, `gas`, `breakup`), `speed`, `x`, `y`, `angle` | `_crash` |
| `debris_impact` | `body`, `x`, `y`, `speed`, `mass`, `parts`, `id`, `resting` | `debris.step_all` |
| `warp_dropped` | `reason` (a code), `message` | `_drop_warp` |
| `chute_armed` | `part` (gx, gy), `x`, `y`, `body` | `_arm_chute` |
| `chute_open` | `part`, `speed`, `q` (Pa), `auto`, `x`, `y`, `body` | `_open_chute` |
| `chute_torn` | `part`, `speed`, `q`, `safe_speed`, `x`, `y`, `body` (then `part_destroyed`) | `_open_chute` |
| `chute_spent` | `part`, `x`, `y`, `body` | `_chutes_after` |
| `escape_fired` | `part`, `thrust`, `burn`, `dropped_parts`, `dropped_mass`, `speed`, `altitude`, `x`, `y`, `body` | `fire_escape` |
| `escape_jettisoned` | `part`, `speed`, `altitude`, `x`, `y`, `body` | `_escape_after` |
| `failure` | `failure` (`joint_leak`), `part_id`, `part`, `breakup_in`, `x`, `y`, `body` | `_failures_before` |
| `breakup` | `failure`, `part_id`, `on_vessel`, `pieces`, `x`, `y`, `body` | `_break_up_vessel`, `_break_up_debris` |

`EVENT_KINDS` lists them; `EVENT_DATA` documents the newer kinds' keys. The
`place_*` helpers emit nothing: a preset that should look like a landing
queues its own `SimEvent` (`presets._landed` does).

### 5.18 Autopilots

`autopilot.py`. Autopilots only write what a player could:
`input_throttle`, `sas_mode`, `hold_angle` and `world.stage()`. Call
`update(dt)` every physics step or frame; stop when `done`; `failed` is set
when the vessel is lost or dry. They stage by themselves when a stage runs
dry (`auto_stage`).

| Class | Flies | Phases |
|---|---|---|
| `GravityTurnAutopilot(world, target_altitude, ccw=True, *, turn_start=6, turn_end=None, turn_shape=0.6, max_pitch_deg=86, min_climb=4, tolerance=12)` | pad to a circular orbit | ascent (tip over as the air thins until the apoapsis is high enough), coast, circularise. The default turn ends at 40 % of the air (about 38 s to orbit on Earth); a bigger `turn_end` climbs steeper (about 18 s at 105 m) |
| `TransferAutopilot(world, target_id)` | low orbit to a moon encounter | wait for the Hohmann phase angle, burn prograde until the prediction enters the target's sphere; `encounter` says if it did |
| `LandingAutopilot(world, touch_speed=1.2, brake_fraction=0.7)` | anywhere near a body to standing on it | deorbit, fall (`coasting()` says when warp is safe), brake at the gentlest constant deceleration that stops in time, settle |
| `PlanetTransferAutopilot(world, plan)` (`interplanetary.py`) | low orbit of one planet to another planet's sphere of influence | the burn is planned first with the same patched-conic prediction the map draws (`plan_departure`: when, and how much prograde), then flown; `fly_interplanetary(world, target_id)` plans, waits under warp, burns and coasts in |

`fly_to_orbit`, `fly_transfer` and `fly_landing` run a whole leg, stepping
the world themselves. Users: the `ascent` preset, the sim tests, the
missions' `fly_site_landing`, the story director (the crew fly crewed
launches with a `GravityTurnAutopilot`), and both smoke tools.

### 5.19 The parachute

`parachute.py`, `ParachuteMixin`. Each part with `chute_area > 0` has a
`ChuteState` keyed by its `(gx, gy)`: `packed`, `armed`, `open` or `spent`.

- `world.deploy_parachutes() -> "open" | "armed" | "torn" | "none"` is the C
  key. Falling (vertical speed below zero) through air with nothing on top of
  the parachute: it opens now. Otherwise (climbing, above the air, landed,
  or under the escape tower) it arms. Pressing early is always safe.
- **Tearing** uses dynamic pressure, not speed: opening against more than
  `SIM_CHUTE_OPEN_MAX_Q` (1100 Pa) tears it (`chute_torn`, then the part is
  destroyed). On Earth that is about 45 m/s at the pad and far faster in the
  thin top layer. `chute_safe_speed()` gives the safe speed for the air here.
- An **armed** chute opens by itself on the way down once the dynamic
  pressure is below `SIM_CHUTE_AUTO_Q` (800 Pa) (`auto=True`).
- An **open** canopy inflates over `SIM_CHUTE_INFLATE_S` (1.2 s, smoothstep
  from 6 %), pulls against the vessel's air velocity at the top of the
  parachute part (so the vessel hangs nose-up), never hard enough to reverse
  it in one step, and damps the swing implicitly. While it pulls,
  `vessel.hanging` is true and SAS `hold` lets go.
- Once the vessel comes to rest the canopy is `spent` for good
  (`SIM_CHUTE_LANDED_SPENT`), so the Mars lander can take off again.
- `canopies() -> list[Canopy]` gives positions, angle and diameter for
  drawing (`SIM_CHUTE_RISER_M` = 11 m of lines). Queries: `chute_state()`,
  `chute_states()`, `chute_open()`, `chute_blocked(key)`, `arm_parachutes()`.

### 5.20 The escape tower

`escape.py`, `EscapeMixin`. `world.fire_escape() -> bool` (the E key):

1. The **pod group** (`pod_group`: the pod and everything attached to it at
   or above the pod's bottom row: its parachute, the tower) stays the
   vessel; the rest becomes debris pushed back and away
   (`SIM_ESCAPE_DROP_KICK`, 400 N s).
2. The tower's motor pushes `escape_thrust` (10 000 N) for `escape_burn`
   (1.5 s) through the centre of mass along the nose with a sideways share
   `SIM_ESCAPE_SIDE_FRACTION` (0.3) to the right, so the pod climbs off the
   rocket's line. Two drawn plumes are added to `vessel.extra_plumes`.
3. When the burn ends the tower lets go (`escape_jettisoned`,
   `SIM_ESCAPE_JETTISON_KICK` 260 N s) and the parachute it sat on can open.

It needs a pod below it in the same stack, fires once, and works on the pad.
`escape_ready()`, `escape_burning()`. Rails warp is refused while it burns.

### 5.21 Injected failures

`failure.py`, `FailureMixin`. `world.inject_failure(part_key, kind="joint_leak",
at_time=None) -> bool` plans a failure. `part_key` is a part id (the first
such part, lowest row then leftmost: `"booster"` on the Long Lantern is the
left booster) or a `(gx, gy)` cell; `at_time` is **absolute** sim time
(`world.time + delay`). Every `place_*` call clears planned failures, so
inject after placing. An unknown kind raises `ValueError`.

From `at_time` the part leaks (`failure` event): a side plume grows over
`SIM_LEAK_RAMP_S` (1 s), the joint is shoved sideways with
`SIM_LEAK_SIDE_FORCE` (2000 N), and if the part is a burning engine
`SIM_LEAK_THRUST_LOSS` (15 %) of its thrust goes out of the side. A booster
with a failure pending or leaking keeps its grip when dry. After
`SIM_LEAK_BREAKUP_S` (3.5 s) the stack it is on breaks up (`breakup`): every
part becomes its own flung piece (`SIM_BREAKUP_KICK`). If that stack is still
the vessel, the vessel crashes (cause `breakup`) and the pod is not drawn; if
the tower pulled the pod off first, only the abandoned debris comes apart.
`failures`, `leaking()`, `clear_failures()`.

### 5.22 The world clock

`clock.py`. Worlds do not spin, so the time of day at the pad is the home
world's place on its rail: a "day" is the home world's year (Earth 41 888 s,
about 11.6 h; Red Dust's Mars 58 540 s). Named times are
`config.SIM_TIME_OF_DAY` (sun elevation at the pad in degrees, rising?):
`night` (-45, rising), `dawn` (3, rising), `day` (62, rising), `afternoon`
(32, setting). `start_time(system, name)` returns the first such moment in
`[0, day_length)`; `World(system, design, start_time=t0)` starts the clock
there. Also `sun_elevation`, `sun_rising`, `sun_offset`, `time_of_day`,
`day_length`, `start_time_for`.

### 5.23 Missions

`missions.py` holds the ready-made rockets story flights fly (never built in
the workshop), with neutral ids:

| Id | System, start | Parts (bottom up) |
|---|---|---|
| `cold_soak` | Earth, pad, 10 % fuel (it was 15 %: [DECISIONS.md](../DECISIONS.md) entry 45) | legs, Wick engine, short tank, sample canister, parachute (no pod) |
| `long_lantern` | Earth, pad | Bell engine, tall and short tanks, pod, parachute, escape tower, two boosters, two fins |
| `red_dust_lander` | Red Dust, low orbit 90 degrees before the base | legs, Wick engine, tall tank, pod, parachute |

`mission_world(id, seed, time_of_day=None, start_time=None) -> World`
builds the right system at the right time with the rocket at its start;
`start_mission(world, id)` puts an existing world's vessel back there;
`fly_site_landing(world, burn_lead_deg)` is a scripted pilot for tests;
`CREW_MASS_KG` = 80 (`vessel.set_cargo(3 * CREW_MASS_KG)` for the climb
home). Measured flight times are in the module docstring and held by
`tests/test_sim_missions.py`.

### 5.24 Determinism and cost

The sim has no randomness of its own after system generation; the debris
spin and break-up spreads are deterministic functions. Same seed, same
inputs, same flight. PHYSICS.md section 12 has measured costs; a physics
step is a few tens of microseconds, and a hidden 1280x720 frame spends about
0.5 to 1 ms in `update` in total (the smoke run's per-stage table).

## 6. The flight scene

`game/scenes/flight.py` is wiring. It owns a `World` and passes values
between modules that never talk to each other directly. One helper per job:

| File | Class or role |
|---|---|
| `flight.py` | `FlightScene`: set-up, the update and draw order, small rules (hints, toasts), `pick_design` |
| `flight_controls.py` | `FlightControls`: each press looked up as a "flight" action in the run's bindings and carried out (`act`), held actions read with `Bindings.held`, the wheel; the old key tuples, kept as the defaults for tests and the smokes |
| `flight_camera.py` | `FlightCamera`: one continuous zoom from the rocket to the system |
| `flight_view.py` | `SpriteCache`, drawing worlds, orbit rings, trajectory, pad, canopies, craft |
| `flight_labels.py` | world names, marker labels, the opening call-out, the key note (re-exported by `flight_view`) |
| `flight_effects.py` | `ScreenFeel` (shake, flash, big title), `EventReactions` (one `on_<kind>` per event), `say` |
| `flight_report.py` | `FlightReport`: telemetry, slow motion, the report card, the goal clock |
| `hud_feed.py` | `World` into `HudState`, `AudioState`, `LanternInput`, telemetry `Sample`; `ClockFace` into `HudState` |
| `presets.py` | the `--preset` situations |
| `mars_base.py` | the Mars base sprite, painted with `game.art`'s tools, drawn where a system has a `base` site |
| `tuning.py` | every number above |

### 6.1 Entering

`FlightScene.enter(app, preset="pad", design=None, seed=None, intro=False, director=None)`:

1. The session is `director.session` in story mode (a sandbox), else
   `app.session`.
2. `generate_system(seed)`: free flight is always the Solar System (`sol`).
3. The design: with no `design` on the pad, a copy of
   `session.current_design()`. Otherwise `pick_design(design,
   presets.default_design(preset))`; a rocket that differs from the
   workbench one is adopted unsaved and marked `borrowed`, so B carries it to
   the workshop without replacing the player's saved rocket.
4. `World(system, design)`. With a director, `director.build_world()`
   replaces it (the story's system, time of day and mission rocket).
5. Helpers: `FlightCamera`, `SpriteCache`, a `ParticleSystem(seed=2)` for
   exhaust and bursts, `Hud(size, labels=strings.HUD_LABELS)`, `HudState`,
   `ScreenFeel`, `Discoveries(system)` loaded from `session.awake`, a
   `LanternFlame` with two screen-space particle systems when
   `config.HOOK_LANTERN`, `EventReactions`, `FlightControls`, `FlightReport`.
6. Terrain handed to the renderer for every landable world; the pad (or
   Mars base) sprite baked now, because baking it mid-flight hitched.
7. `presets.apply(self, preset)` then `settle()`.
8. `director.attach(self)` in story mode, then `report.begin()`.

### 6.2 One frame

`update(dt)`:

```
session.clock += dt                      real seconds; clouds and twinkle use it in every scene
controls.update(dt)                      held keys -> scene.steer, scene.throttle, camera zoom input
autopilot.update(dt * warp), or vessel.input_throttle = scene.throttle
vessel.input_steer = scene.steer
before = world.time; world.step(dt); sim_dt = world.time - before
events = pending_events + world.drain_events()
reactions.handle_all(events)             the hook first, then on_<kind>: particles, sound, toasts, shake
report.handle(events)                    telemetry, goals, crash / landing sequences
director.update(dt, sim_dt, events)      story mode; returns True when the scene has been left -> return
discoveries.update(dt)                   a waking world's easing; echoes announced
_high_enough_hint, _escape_hint, _meet_hint, _stage_reminder
report.update(dt); hint_clock += dt while off the ground (the key hints fold at HINT_FOLD_SECONDS)
camera, icon scale, exhaust particles (fed with sim_dt), particles.update(sim_dt, gravity, ground)
feel (rumble from throttle and air), hud.update(dt), HUD slide-in (_hud_alpha over HUD_FADE_IN),
_card_cover (the HUD stepping aside while the card is up, over HUD_CARD_SLIDE), opening hint fade
lantern.update(dt, hud.lantern_rect, hud_feed.lantern_input(world, candle=report.candle))
audio.update(dt, hud_feed.audio_state(world))
```

`draw(renderer, ui)`, far to near:

```
feel.apply(renderer)                     shake and flash
renderer.begin_frame(camera, session.clock, sun=root.position_at(t))
draw_background
view.draw_orbit_rings, view.draw_bodies (far to near), view.draw_trajectory -> markers
view.draw_pad, debris sprites, canopies, the vessel sprite (with engine glow and sun shade)
renderer.draw_particles(exhaust, origin=vessel body position)
director.draw_world (story: the dust storm)
if HUD visible and not wholly aside (_card_cover < 1):
                when settled (_card_cover == 0): lantern particles (screen space), world labels and
                markers placed clear of hud.occupied(), hud.keep_clear(_watched(markers), labels);
                hud.reveal, hud.aside = _card_cover; hud.draw(ui, _hud_state());
                when settled: the opening call-out
director.draw(ui) (story overlay); report.draw(ui) (the card)
renderer.end_frame(ui)
```

Particles live in the frame of the vessel's body and advance with sim time,
so they stay with the rocket under warp. The vessel never draws shorter
than `VESSEL_MIN_PX` (16 to 30 px): it becomes an icon when zoomed out, and
`icon_scale` also enlarges its exhaust and the big bursts so a burn is visible
from the map. The icon grows around `icon_anchor`, which slides from the
rocket's foot (on the ground) to its centre of mass (in flight).

### 6.3 Leaving, restarting, the workshop

- `exit()`: closes the report (the logbook keeps what the flight did),
  resets `time_scale`, writes `session.awake` and saves progress, frees GPU
  sprites, fades the sound, and tells the director.
- `restart()` (R): `world.load_design(design)` puts the same rocket back on
  the pad (time and bodies keep going), restarts the record, relights the
  lantern, plays `relight`.
- `to_workshop()` (B): `app.switch("build", design=self.design,
  from_flight=True, seed=...)`: the rocket that was launched, not what is
  left of it.
- `take_over()`: any pilot key drops the autopilot.

### 6.4 Keys

Since Stage 7.5a every key is an **action** of a context
(`game/input/actions.py`): the flight's are `stage`, `steer_left`,
`cut_engine`, `map` and the rest. `FlightControls` asks the run's bindings
(`bindings.of(app)`, that is `app.session.bindings`) which action an event
pressed (`Bindings.pressed(event, "flight")`) and whether one is held
(`Bindings.held(action)`, which reads `pygame.key.get_pressed()` and the
pads on every call), then carries it out (`act`). The default keys are
`KEYBOARD` in `game/input/defaults.py` and the pad buttons `PAD`; a player
changes them on the Controls page. The tuples at the top of
`flight_controls.py` are those defaults, kept because tests and both smokes
read them; nothing in the scene reads them. `tests/test_input_bindings.py`
rejects a key bound twice in one context and checks every default cap the
player reads; `tests/test_sim_keys.py` still checks the tuples and that Esc,
F3 or F12 (the App's) is not used.

**A controller** (Stage 7.5b, `config.CONTROLLER`). `game/input/pad.py`
(`Pads`, on `app.pads`) opens pads on `CONTROLLERDEVICEADDED`, drops them on
`CONTROLLERDEVICEREMOVED` and builds a `PadState` from events only: sticks
with a dead zone (`DEAD_ZONE`, 0.18), triggers 0 to 1, buttons and fresh
presses. `family(name)` says `playstation`, `xbox` or `generic` (a generic
pad uses the Xbox set and pictures). The left stick adds to the keys' steer
(clamped to -1..1), the triggers move the throttle at a rate set by how hard
they are pulled, and R2 / RT pulled past `LAUNCH_TRIGGER` (0.9) counts as one
press. A button or trigger held across a scene change, or as a card opens or
closes, counts as not pressed until it is let go once (the latch). A pad
press is never posted as a keyboard or mouse event.

**The last device used** (`game/input/device.py`, `app.tracker`; scenes read
`app.device`: "keyboard" or a pad family). A button, or a stick or trigger
past `SWITCH_AXIS` (0.5), switches to the pad; any real `KEYDOWN`,
`MOUSEBUTTONDOWN` or `MOUSEWHEEL` switches back, never mouse movement. It
only decides the pictures: a scene draws `device.cap(app, action)` or swaps a
hint list's caps with `device.swap_caps(app, hints, context)`, and fills a
sentence's key words (`{key:ACTION}`) with `key_text.fill(app, text)`, which
uses `strings.KEY_WORDS` or the family's `strings.PAD_WORDS`. The hint lists
in `strings.py` keep their keyboard caps; `defaults.CAP_ACTIONS` says which
action each cap stands for.

| Tuple (the default) | Keys | Action |
|---|---|---|
| `STEER_LEFT`, `STEER_RIGHT` | A / Left, D / Right | held: steer (A turns the nose left) |
| `THROTTLE_UP`, `THROTTLE_DOWN` | W / Shift / Up, S / Ctrl / Down | held: throttle at `THROTTLE_RATE * max(THROTTLE_FINE_FLOOR, throttle)` (0.9, 0.15) per second |
| `ZOOM_IN`, `ZOOM_OUT` | `=` `+` keypad `+`, `-` keypad `-` | held: zoom |
| `FULL_THROTTLE`, `CUT_ENGINE` | Z, X | full, off |
| `LAUNCH_OR_STAGE` | Space | landed with the throttle idle: full throttle (the sim reports the liftoff); else `world.stage()` |
| `CYCLE_SAS` | T | next of `SAS_CYCLE` |
| `WARP_FASTER`, `WARP_SLOWER` | `.`, `,` | `world.set_warp(index +/- 1)`; a refusal toasts the reason |
| `TOGGLE_MAP` | M | the map framing |
| `RESTART` | R | `scene.restart()` |
| `TOGGLE_HUD` | H | hide the HUD; a note says H brings it back |
| `TOGGLE_HINTS` | K, F1 | the key hints (the strip names K: on a Mac F1 dims the screen unless Fn is held; DECISIONS entry 79) |
| `TO_WORKSHOP` | B | `scene.to_workshop()` |
| `DEPLOY_CHUTE` | C | `world.deploy_parachutes()` |
| `FIRE_ESCAPE` | E | `world.fire_escape()` |
| (wheel) | mouse wheel | `cam.zoom_by` |

`PILOT_KEYS` (steering, throttle, Z, X, Space, T, C and E) take over from an
autopilot. Held keys are read with `pygame.key.get_pressed()` every
frame, so a script must replace `get_pressed` to hold one (see "Driving the
game from a script" in `game/scenes/README.md`). With a report card up,
`FlightReport.key_down` gets first refusal: after a landing or adrift card
Space, Enter and keypad Enter (`DISMISS_KEYS`) put it away, after
`REPORT_KEY_GRACE` (0.35 s) so a held key cannot dismiss it unseen; after a
crash R and B are the ordinary keys. In story mode `StoryDirector.handle_event`
goes first ([15.3](#153-a-story-flight-storydirector)).

### 6.5 The camera

`FlightCamera.update(dt, world)` works in **half-height**: metres from the
screen centre to its top edge, eased in log space at `CAM_EASE_RATE`
(3.2/s). Three things follow from where the vessel is:

- **Zoom follows altitude.** Close on the ground (`CAM_GROUND_HALF_HEIGHT`
  22 m plus `CAM_GROUND_PER_ALTITUDE` per metre), blending to the
  whole-world view (`CAM_WORLD_FRAME` 1.42 times radius plus altitude)
  between `CAM_LOW_ALTITUDE` and `CAM_HIGH_ALTITUDE`. The wheel multiplies it
  (`flight_zoom`, `map_zoom`). M swaps to the map framing, which fits the
  moons' orbits. `CAM_FOLLOW_ALTITUDE = False` stops the pull-back.
- **Focus frames whatever fits**: it slides from the vessel to its world's
  centre, then to that world's parent, as the view widens
  (`CAM_FOCUS_RANGE`).
- **Up is local near the ground** (the ground is always down for launches
  and landings) and world +y high up or zoomed out.

Two pieces of state are carried: the roll (always within half a turn, moved
the short way so laps of a low orbit cannot bank whole turns) and a carry
that eases away the jump when another world captures the vessel
(`CAM_SOI_EASE_RATE`, 2/s). There is no separate map scene (DECISIONS
entry 12).

### 6.6 What each event looks and sounds like

`EventReactions.handle(event)` passes every event to the hook
(`discoveries.on_event`) first, then calls `on_<kind>` if it exists, then
announces any world that woke. Unknown kinds are ignored. Handlers exist for
`liftoff`, `fuel_out`, `staged`, `booster_dropped`, `atmo_exit`,
`atmo_enter`, `orbit_reached`, `soi_change`, `warp_dropped`, `touchdown`,
`landed`, `tipped_over`, `part_destroyed`, `crash` and `debris_impact`.
There are no handlers for the parachute, escape and failure events: the C
and E key handlers toast and play a sound themselves, the canopy is drawn
from `world.canopies()`, and the leak and escape plumes come through
`vessel.plumes()`.

| Event | Reaction |
|---|---|
| `liftoff` | `launch` sound, a kick, a toast, the mission clock starts, a dust burst at the foot |
| `staged`, `booster_dropped` | `stage` / `booster_drop`, a kick, a puff at the separation |
| `atmo_exit` | the first time in a run: the game's title card, pressed onto an edge, its letters arriving one by one |
| `orbit_reached` | a toast (`ORBIT_REACHED`, or `ORBIT_REACHED_BURNING`, "X, engine off, before it runs away", while the engine still burns) and the `toast` sound |
| `touchdown` | dust and a kick that grow with speed; if not safe, `touchdown_hard` (and a toast when nothing broke) |
| `landed` | `touchdown_soft` and a toast (on the pad, elsewhere, or lying down), unless a world woke |
| `tipped_over` | `touchdown_hard`, a kick, a toast that steering can wiggle it upright |
| `part_destroyed` | `touchdown_hard`, sparks and a puff; several in one frame make one toast |
| `crash` | `crash`, `snuff` (the lantern blows out), a big kick and flash, the warm "explosion" burst |
| a world wakes | `awaken`, two toasts, the world's name as the big title, a flash, the awaken burst |

Toasts go through `flight_effects.say(scene, topic, text, kind, seconds)`.
In free flight every topic is said; in a story flight `say` asks
`StoryDirector.allows_toast(topic)`, which lets a topic through only when it
is in `STORY_TOASTS` (`story_director.py`: `steering`, `stage_none`,
`chute_armed`, `chute_torn`, `chute_none`, `escape_none`, `warp`, `fuel`,
`escaping`: the answers to the player's own keys and a few flying warnings)
and the director's phase is `countdown` or `flying`. The fix pass landed this
gate on 2026-11-28 ([DECISIONS.md](../DECISIONS.md) entry 36); `say` has no
repeat cap. Three kinds of toast skip `say`: the `ON_PAD` greeting (free
flight only, and skipped while the SPACE call-out is up), the App's
messages through `FlightScene.notify`, and the `ascent` preset's
`AUTOPILOT_ON` note.
The HUD shows one toast at a time (`style.TOAST_MAX`); a newer one waits
until the one up has been read (`Hud.read_s`, 2.5 s in free flight, 0 in a
story flight; DECISIONS entry 80), and where it goes is the HUD's choice
([11.5](#115-the-flight-hud)). Two kinds come at once: an answer to the
player's own press (`Hud.answering`), and a call to act. `say` sends any
line that names a key (`{key:...}`, "High enough! X now") to `Hud.urge`,
so it is up on the frame it is said; a note or news up gives way with no
peel, and news cut short before it was read waits again behind it. The
rules are in the docstring of `game/ui/hud_toasts.py`.

`ScreenFeel` turns kicks into shake (trauma squared, `SHAKE_MAX_PX` 7,
decaying at `SHAKE_DECAY`), a flash (`FLASH_DECAY`), and the big title
(`TITLE_SECONDS`: its `title_alpha` rises, holds and falls; the HUD turns
that into how many letters are pressed on, never a partial alpha). It
writes `renderer.shake` and `renderer.flash`.

### 6.7 The flight report and the goal clock

`FlightReport` (`flight_report.py`) sits beside `EventReactions`. Phases:

| Phase | Meaning |
|---|---|
| `idle` | flying or on the pad; the recorder samples every frame |
| `slowmo` | a crash: `world.time_scale = SLOW_MO_SCALE` (0.25) for `REPORT_SLOWMO_SECONDS` (1.3 s real), the card is baked meanwhile, then shown |
| `wait` | a landing after a real flight (at least `REPORT_MIN_FLIGHT_SECONDS` 4 s, and `REPORT_MIN_HEIGHT` 8 m or away from home): wait `REPORT_LANDING_DELAY` (2.2 s), or `REPORT_AWAKEN_DELAY` (6.2 s) if a world woke |
| `card` | the card is up |

**Adrift.** With nothing left to do round the home world, engine silent, for
`REPORT_ADRIFT_SECONDS` (5 s), the card comes up by itself
(`_is_lost`): escaping on dry tanks with no stage left (unless the first
patch arrives at a moon and stays), escaping after cutting the engine with
fuel left without ever reaching orbit (unless the path meets a moon), or a
dry lob whose top is more than `REPORT_ADRIFT_LOB_SECONDS` (60 s) away.

Every frame `hud_feed.telemetry_sample(world)` goes to the content layer's
`FlightRecorder`; every event to `recorder.note`. At a crash, a landing or
adrift, `_make()` asks `Logbook.claim(summary)` for firsts and
`content.build_report(...)` for the card dict ([13.4](#134-telemetry-and-the-report-rules)),
and `ReportCard.draw(ui, report, t)` draws it. With `config.FLIGHT_REPORT`
off the logbook is still kept but there is no slow motion and no card.

The first liftoff of a flight numbers it (`Logbook.begin_flight`), counts it
in `session.flights`, notes the flight on the name tag, saves the design and
marks the opening seen.

**The goal clock.** `FlightReport.goals` is a `GoalTracker`
([13.3](#133-be-fast-goals-the-clock-and-the-candle)). `begin()` arms it only
when the rocket stands on the pad, is not destroyed, and no story clock is
in use. `clock_face()` returns the story countdown's face if one is set
(`use_clock(clock, label)`), else the goals'. `candle` feeds the lantern.
`hud_feed.fill_clock(state, face)` copies a `ClockFace` into `HudState`.

### 6.8 Small rules in the scene

| Rule | Where | What |
|---|---|---|
| Key hints | `hints_on`, `hints_pinned`, `hint_clock`, `HINT_FLIGHTS` (3), `HINT_FOLD_SECONDS` (20) | the key strip shows for the first three flights of a run, folds away 20 s (counted off the ground) after liftoff, and never covers the map or shows under the card; K (or F1) hides it, or brings it back pinned, map view included (`toggle_hints`, `_hints_showing`) |
| The opening | `_opening`, `_draw_opening_hint` | before the first liftoff, on the pad, throttle idle, hints on: one call-out pointing at the rocket with `strings.OPENING_HINT`, while the key strip stays folded and the `ON_PAD` toast is not said. In a story, only where `director.wants_opening_hint()` is true |
| High enough | `_high_enough_hint` | once a flight: burning round the home world before an orbit (`flying` or `suborbital`), when the high point passes `HIGH_ENOUGH_ORBITS` (2) low-orbit heights: "High enough! X now, then burn flat at the top." (topic `high_enough`) |
| Leaving for good | `_escape_hint` | once a flight: burning, round the home world, on an escape path that meets no moon |
| On course | `_meet_hint` | once per moon: burning from an orbit, the first patch now ends in that moon's sphere |
| Space again | `_stage_reminder` | every `STAGE_REMINDER_SECONDS` (8) while a dry stage is carried with the throttle open and another waits |
| HUD hidden | `hud_note` | after H, `strings.HUD_HIDDEN` for `HUD_HIDDEN_NOTE_SECONDS` (3) |

### 6.9 Presets

`presets.py`: `PRESET_NAMES = ("pad", "ascent", "orbit", "moon", "landed",
"map", "crash")` and `PRESETS`, a name to a small function that uses the
sim's `place_*` helpers (`pad` does nothing; `ascent` sets a
`GravityTurnAutopilot`; `orbit` 200 m; `moon` 60 m round the Moon with the
lower stage dropped, Explorer by default; `landed` stands on the Moon and queues a
`landed` event so the moon wakes; `map` is `orbit` plus the map framing;
`crash` starts 120 m above the pad falling at 24 m/s on dry tanks). Then
`scene.settle()` snaps the camera, HUD and flame. A liftoff that is not off
the home pad never arms the goal clock, so a preset cannot set a best.

## 7. The workshop scene

`game/scenes/build.py`, `BuildScene`. The workshop **is** the launch pad
(DECISIONS entry 15): the same renderer draws the same home world at time 0,
and the camera sits at the pad at exactly `BuilderUI.cell_px` pixels per
grid cell, with the grid's bottom centre (`GRID_FOOT`) on the pad's ground
point. The rocket is one GPU sprite under the mostly transparent UI.

```
pygame event -> BuilderUI.handle_event -> BuilderAction -> BuildScene._apply
     place / remove -> build_edit.place / remove (mirror symmetry) -> _changed:
         name.note_edit (a new mark number?) -> _refresh (stats, validate, warning targets) -> _save
BuildScene.draw: background, worlds, pad, rocket sprite, the held part's preview, BuilderUI.draw, end_frame
```

- `BuilderAction` kinds handled in `_apply`: `hover`, `select_part`,
  `place`, `remove`, `toggle_symmetry`, `reroll_name`, `clear`,
  `load_design`, `launch`, `pick_goal`, `menu`. Tab is caught by the scene
  and becomes `reroll_name`.
- `build_edit.py` is pure: `mirror_gx`, `default_flip`, `ghost_flip`,
  `place` and `remove` with symmetry (pairs across the centreline),
  `thrust_point`.
- `build_info.py`: `part_infos()` (the parts list in palette order, with
  stat lines from `strings.PART_STAT_*`), `warning_targets(design, stats,
  thrust_point)` (which part each warning sentence points at, found by
  keywords in `WARNING_TARGETS`), `asleep(system, discoveries)`,
  `goal_rows(records, chosen, sleeping, names, home_id)` (empty when
  `config.FLIGHT_CLOCK` is off).
- Every edit saves (`_save` clears `borrowed`). A refused save is said once.
- **LAUNCH does not cut.** `_begin_launch` validates, adopts the design,
  and asks `_flight_frame()` where a `FlightCamera` would look at this rocket
  standing on the pad in a throwaway `World`. The camera eases there over
  `BUILD_EASE_OUT` (0.9 s) while the panels slide off, then
  `app.switch("flight", design=..., intro=True, seed=...)` swaps scenes on a
  frame where both draw the same picture. Arriving runs the same ease the
  other way (`BUILD_EASE_IN`, 0.8 s). `BUILD_EASE_OUT = 0` makes LAUNCH a
  plain cut.
- `exit()` saves the design (unless borrowed) and frees sprites.

## 8. The menu scene

`game/scenes/menu.py`, `MenuScene` (and `StoryPickerScene`, the same scene
opened on its picker). The lid of a model-kit box, drawn by
`game/ui/menu.py`, over **live box art** from the real renderer.

- `enter(app, page=None, design=None, seed=None)`: `page` is `"main"` or
  `"stories"`; `design` and `seed` are passed on to free flight.
- Items: LEARN TO FLY (key 0, the tutorial story `round_before_tea`, only
  when `tutorial_on()`: `config.TUTORIAL`, story mode and the story itself),
  FREE FLIGHT (key 1), STORY (key 2, only when `story_mode_on()`:
  `config.STORY_MODE` and at least one story), Controls (a small row, key
  `C`, `CONTROLS_KEY`, only when the App has the `controls` scene; it opens
  the Controls page, which comes back to the lid with that row chosen),
  Quit (Esc). Kit 0 starts its
  story at once, as a picker kit does. Which kits there are, their keys and
  who counts as new live in `game/scenes/menu_kits.py` (no pygame;
  `TUTORIAL_STORY`, `TUTORIAL_KEY`, `story_mode_on`, `tutorial_on`,
  `picker_stories`, `first_launch`), re-exported by `menu.py`.
- The highlight when a page opens (`_default_selection`): on the lid, LEARN
  TO FLY for a first-time player (`first_launch(session)`: no
  `seen_opening`, no story finished, the tutorial or another, and no
  tutorial run put down), else FREE FLIGHT; on the picker, kit 1. The
  STORY kit's small print is `MENU_STORY_LINE`.
- The picker lists one kit per story from `picker_stories()` (the tutorial
  first as `0`, then `stories.listing()` from `1`) with its run time, a paused
  run's clock, the best ending reached (`best_ending`: a story lists its
  endings best first) and the best time to it; under a paused run's kit a
  small "Start over" row (`restart:<id>`, `strings.PICKER_RESTART`, key
  `RESTART_KEY` = R, added by the fix pass) begins that story again from the
  top (`start_story(app, id, seed, resume=False)`); then Back. Keys: the
  number on a kit, Up/Down (also W/S, Left/Right, Tab) and Enter (or Space),
  the mouse; Backspace and Esc go back from the picker. On a pad: the D-pad
  or left stick, the south button (Cross / A) to choose, the east (Circle /
  B) to go back; the kit numbers stay keyboard-only.
- **Box art** (`BoxArt`): a `World` standing on its pad at a chosen time,
  framed in the lid's window. FREE FLIGHT shows the rocket it will fly
  (`session.current_design()`, or the Starter when that cannot fly) at
  `t = 0`; a story shows its last flight's rocket (the Long Lantern on Earth
  at dawn, the lander at the Mars base, the Teaspoon on Earth's pad by day),
  with its clock decal and blurb (`_story_print`), on the lid too while kit
  0 is highlighted. The art of the stories the menu can show
  (`picker_stories()`) is baked one per frame after `WARM_S` (0.4 s) on the
  lid, so pressing 2 does not hitch.
- **The side panel** is laid out from a measured plan
  (`game/ui/menu_layout.py`, `plan(view, side)`): when the kits do not fit
  above the hazard tape, it tries the packings in `FITS` in order (no
  tagline, a smaller title, compact cards with the key cap beside the name,
  then one line of small print a card) and uses the first that fits. With
  the Controls row the lid at 1024x576 takes one step more: the title drops
  to the medium stencil.
- **Opening a kit**: the lid slides off over `SLIDE_S` (0.45 s). For free
  flight the camera meanwhile eases over `EASE_S` (0.6 s) onto the flight
  scene's first framing of the same world, then `_finish` switches to
  `app.free_flight_scene()`: the pad (with `intro=True`) or the workshop. A
  story calls `start_story(app, id, seed, resume=True)`, which hands over to
  `game.scenes.story_flow.start_story`; that resumes a saved run of that
  story if there is one, unless `resume=False` (Start over).
- The menu's own numbers are a table at the top of `menu.py` (and the side
  panel's at the top of `game/ui/menu_layout.py`), not in `scenes/tuning.py`.

## 9. The render pipeline

`game/render`. The full write-up, with every pass and uniform, is
[docs/GRAPHICS.md](../GRAPHICS.md); this is the shape of it and the rules
that matter when changing it.

### 9.1 The `Renderer` interface

`Renderer(ctx, size, drawable_size=None, quality=None)` is the one object
scenes talk to. A frame, in this order:

```python
renderer.begin_frame(camera, time, sun)           # time: REAL seconds (clouds); sun: star position or None
renderer.draw_background()                        # space, nebula, three star layers
renderer.draw_body(body.id, body.visual, pos, radius, is_star=...)   # far to near
renderer.draw_polyline(points, rgba, width_px=2.0, closed=False, dashed=False, fade=0.0, origin=(0, 0), space="world")
renderer.draw_sprite(handle, pos, angle, size_m, pivot=(0.5, 0.5), shade=1.0, glow=(0, 0, 0))
renderer.draw_particles(system, origin=(0, 0), space="world")       # or space="screen" (UI pixels)
renderer.end_frame(ui)                            # bloom, tonemap, grain, UI composite, present; the App flips
```

Also: `create_sprite(albedo, normal=None, emissive=None) -> SpriteHandle`,
`release_sprite`, `set_terrain(body_id, heights)` (once per body, and again
after an edit), `apply_theme(theme)` (the renderer never imports
`game.theme`; the App passes `theme.ACTIVE`), `resize`, `read_pixels()` (the
frame just presented, as a Surface), and the plain attributes `exposure`,
`bloom_strength`, `flash`, `shake`. `sun_shade(point, sun, occluders)` is a
helper for sprites in a world's shadow.

### 9.2 Rules

- **Linear light, HDR.** The scene target is `RGBA16F`; values above 1 glow.
  sRGB appears only in sprite textures (decoded in `sprite.frag`) and the
  final encode.
- **Premultiplied alpha** in every scene pass, one blend mode
  (`ONE, ONE_MINUS_SRC_ALPHA`), so fire and smoke share a particle buffer.
- **Double precision until the last moment.** Every position is an absolute
  world coordinate as a Python float; `FrameState.to_px` (`frame.py`)
  subtracts the camera in float64, so shaders only see small pixel offsets
  and there is no jitter far from the origin.
- **Draw order is the caller's.** Nothing is depth-sorted.
- **Time is real time**, or the clouds race under warp.
- **Shaders are `#version 330`** (macOS gives OpenGL 4.1 core). `gl_utils.py`
  loads them with `#include` and quality `#define`s.

### 9.3 Targets and passes

| Stage | File | What |
|---|---|---|
| Scene target | `post.py` | `RGBA16F` at window size times `config.RENDER_SCALE`, cleared to the space colour |
| Background | `background_pass.py`, `nebula.frag`, `background.frag` | nebula baked to a texture (`NEBULA_TEXTURE_SIZE` by quality, re-baked after `DRIFT_MARGIN` of drift), stars at infinity |
| Worlds | `body_pass.py`, `body.frag`, `star.frag` | one screen-clipped quad per body; the `BodyVisual` becomes uniforms; terrain as a texture; ground band, hills, clouds, atmosphere, night lights scaled by `awaken` |
| Lines | `line_pass.py`, `line.vert`, `line.frag` | constant-width strips built with numpy, HDR gain `LINE_HDR_GAIN`, dashes `LINE_DASH_PX`, fade |
| Sprites | `sprite_pass.py`, `sprite.vert`, `sprite.frag` | albedo, normal and emissive maps lit by the sun from the sprite's position, ambient, engine glow |
| Particles | `particle_pass.py`, `particle.vert`, `particle.frag` | one instanced draw per `ParticleSystem`; discs, rings, puffs |
| Bloom | `post.py`, `bloom_down.frag`, `bloom_up.frag` | threshold and 13-tap downsample over `BLOOM_LEVELS` (6), tent upsample back up |
| Final | `final.frag` | shake, colour fringe, bloom, lens glow, exposure, tonemap, vignette, flash, sRGB, grain, the UI surface on top, dither, into an `RGBA8` frame texture |
| Present | `present.frag` | the frame texture to the window; `read()` returns that texture, so screenshots are exactly what was shown |

The UI surface goes to the GPU through a pixel buffer that is orphaned
every frame (`PostChain._upload_ui`): writing straight into a texture the
previous frame still used made the driver wait about 1.3 ms. pygame's
`SRCALPHA` surfaces are BGRA in memory, so the texture is swizzled rather
than the bytes converted.

Three sizes are independent: the window size (UI pixels, the camera, the
mouse), the internal size (window times `RENDER_SCALE`) and the drawable
size (only different in high-DPI mode, which is off: `config.HIGH_DPI`).

### 9.4 Camera

`Camera(x, y, zoom, rotation=0, size)` (`camera.py`, pure Python): `zoom` is
window pixels per metre; `set_up_direction`, `world_to_screen`,
`screen_to_world`, `visible_radius`, `fit`. Scenes own their camera
(`FlightCamera` in flight, a plain `Camera` in the workshop and the menu).

### 9.5 Particles

`ParticleSystem(capacity=4096, seed=1)` (`particles.py`) is pure numpy; the
GL side is `particle_pass.py`. `emit(...)`, `emit_exhaust(x, y, angle,
base_vx, base_vy, power, air, size, dt)` (three nested flame layers that fan
out in vacuum), `emit_burst(x, y, vx, vy, kind, scale, *, up, tint)` with
kinds `explosion`, `dust`, `sparks`, `puff`, `awaken`, `update(dt, gravity,
ground)`, `shift(dx, dy)` (re-base after a frame change), `clear()`. The
recipes are the tables at the top of the file: `BURSTS`, `EXHAUST_LAYERS`,
`SMOKE_COLOR`, `STORM_DUST` (Red Dust's storm), `PASTEL`. Colours there are
linear HDR and live in that file, not in `theme.py` (CLAUDE.md rule).

### 9.6 Cost

Measured hidden at 1280x720 on the build machine (Apple M3 Pro): the orbit
preset above spends 0.5 ms in update and 2.8 ms in draw; `tools/smoke.py`'s
table shows 2 to 5 ms of CPU per frame in flight and 3 to 5 ms in the
workshop. GRAPHICS.md section 9 has the pass-by-pass numbers. The worst
single frame of the smoke run (0.37 s and 0.65 s in two runs on
2026-11-28) is in its first stage, the menu, where shaders compile and box
art and UI pieces are baked on first use.

## 10. Art baking

`game/art`. Rocket parts are drawn by code into three maps of the same size:
albedo, a tangent-space normal map and an emissive map (`SpriteSet`).
Nothing needs a display. The full notes are in
[game/art/README.md](../../game/art/README.md).

| Call | Returns |
|---|---|
| `render_part(part_id, ppm=config.SPRITE_PPM, flip=False)` | one part, exactly `width*ppm x height*ppm` |
| `render_design(parts, ppm)` | the placed parts (`(part_id, gx, gy, flip)` tuples) composed into one sprite, plus the grid bounds it covers |
| `part_icon(part_id, size)` | a square lit preview for the workshop's sprue |
| `render_pad(ppm)` | the launch pad |
| `render_canopy(ppm)` | an open parachute canopy and its lines (`CANOPY_CELLS`) |
| `lit_preview(sprites, light)`, `register_drawer(part_id, fn)`, `clear_cache()` | extras |

How a part is made (`bake.py`): `DRAWERS` maps a part id to a drawing
function (`STACK_DRAWERS` in `stack_parts.py`, `SIDE_DRAWERS` in
`side_parts.py`, `SAFETY_DRAWERS` in `safety_parts.py`); a part with no
drawer gets a placeholder. Drawers paint on a `Canvas` at `SUPERSAMPLE` (3)
times the final size, which is box-filtered down. Parts are cached as float
`Layers` per (part, ppm, flip, theme, hook switch); composing a design is a
few array blends plus seam and contact ambient occlusion
(`style.SEAM_AO`, `CONTACT_AO`), cheap enough to redo on every workshop edit.
Colours come from `theme.ACTIVE`'s rocket roles; the numbers are in
`game/art/style.py`.

Scenes do not call the art module per frame: `flight_view.SpriteCache`
bakes a design once, uploads it with `renderer.create_sprite`, and keeps up
to `SPRITE_CACHE_SIZE` (8) designs keyed by `RocketDesign.signature()`
(which changes on staging and damage), one sprite per debris piece by id,
and the pad, the Mars base and the canopy. Release them in `exit()`.

## 11. The UI system

`game/ui`. Every interface surface is pixel art in one visual world,
"Sprue and Decals" (plastic model kits: sprue frames, one-ink instruction
sheets, waterslide decals), drawn by code onto the App's one `SRCALPHA` UI
surface. DECISIONS entry 34 records the choice and the direction is in
`.impeccable/surfaces/game-ui.md`. [DESIGN.md](../../DESIGN.md) at the project root is
the token and component reference, written from this code; the `Theme`
class and the tables at the top of `kit.py` remain the source of truth.

### 11.1 Ground rules

- **The UI does not read the sim or the renderer.** A scene reads the world,
  fills a plain dataclass (`HudState`, `BuilderState`, a report dict), and
  hands it over; the UI hands back `BuilderAction`s. That is the whole
  coupling. (Two story files import `game.content.story`; see
  [2.1](#21-who-may-import-whom).)
- **One pixel grid.** Everything is laid out in logical pixels on a canvas
  of 800x450 at the default 1600x900 window (640x360 at 1280x720) and scaled
  by a whole number K with nearest-neighbour.
  No antialiasing, no gradients, no soft shadows, no alpha fades: things
  slide in whole logical pixels instead.
- **Colours are theme roles** (`game/theme.py`), never literals. Numbers are
  in `game/ui/style.py` or the tables at the top of `kit.py`, `stencil.py`,
  `menu.py`, `dialogue.py`.
- **Words come in from outside.** The UI cannot import `strings.py`. Its few
  built-in labels are `style.LABELS`, and every widget takes a `labels={...}`
  dict (`strings.HUD_LABELS`, `BUILDER_LABELS`, `REPORT_LABELS_*`) to
  override them.
- **Bake once, blit every frame.** Static pieces are cached Surfaces; changing
  numbers are drawn glyph by glyph from a cache.
- **The App clears the surface.** A scene never clears it and ends its draw
  with `renderer.end_frame(ui)`.

### 11.2 The grid: K and the logical canvas

`game/ui/kit.py`:

```
K = max(1, int(window_height / 380 + 0.5))      kit.k_for(size): 2 at 1600x900, 1280x720 and 1024x576, 3 at 1920x1080
logical canvas = window size // K                800x450, 640x360, 512x288, 640x360
```

The default window is `config.WINDOW_SIZE` = (1600, 900). Until 2026-11-28 it
was 1280x720 and `LOGICAL_HEIGHT` was 360 (Stage 1); dividing by 380 keeps K
at 2 for 1600x900 as well as 720p and 576p, and gives 4 at 2560x1440.

`kit.set_window(app.size)` is called once by the App (it also tells the
fonts). Helpers: `k_for`, `current_k`, `logical_size`, `to_screen`,
`to_logical` (mouse to logical), `snap`, `rect_to_screen`, `place(dest,
surf, x, y, k)`, `role(name)`.

Two ways to draw:

- **Functions** return K-scaled Surfaces, cached when static: `decal(w, h,
  k, fill, edge, notch)`, `cross`, `strip(w, h, k, crosses)`,
  `readout_head`, `draw_readout`, `hazard_bar`, `draw_hazard_bar`,
  `hazard_tape`, `keycap(label, k)`, `circled(n, k)`, `arrowhead(step, k)`
  (32 baked directions), `draw_line` (solid or dashed), `draw_arrow`,
  `draw_callout(dest, x, y, n, key, label, k, target)`, `tickbox`,
  `notch_mark`, `sprue(w, h, k, number, gates)`, `roundel`, `clock(label,
  value, state, k, note, template)` with `clock_size`, `sheet(w, h, k)`,
  `lid(w, h, k)` with `lid_layout`, `text(s, color, k)`, `text_width`,
  `stencil_glyph`, `draw_stencil`, `clear_caches()`. A `keycap` label that
  starts with `pad:` (`"pad:playstation:south"`) is a controller button
  picture, drawn in code by `game/ui/glyphs.py` (`glyph(cap, k, height,
  color, fill)`, cached; one ink on the cap colour, on the K grid);
  `hud_parts.small_key` and `pen.callout` take one too. The UI never picks
  a cap: the scene passes the cap of the device in use.
- **`Pen(dest, k=None)`** draws them straight onto a screen surface in
  logical coordinates and returns the logical rect each piece covered:
  `pen.text`, `stencil`, `decal`, `strip`, `readout`, `hazard_bar`, `tape`,
  `keycap`, `callout`, `arrow`, `line`, `tick`, `notch`, `sprue`, `roundel`,
  `clock`, `sheet`, `lid`, `blit`. `pen.w`, `pen.h` are the logical size.

Measures (logical pixels) live at the top of `kit.py`: `LOGICAL_HEIGHT`
(380), `CAP` (10), `TEXT_H` (15), `CAP_TOP` (2), `KEY_H`, `CIRCLE_D` (15),
`DASH` (3, 2), `SPRUE_BAR` (4), `TICK` (9), and the clock states
(`normal`: ink on decal; `warning`: ink on hazard yellow; `danger`: paper on
hot red).

### 11.3 Type: the pixel face and stencil glyphs

- **The pixel face** (`fonts.py`). Jersey 10 from `theme.PIXEL_FONT`
  (`assets/fonts/Jersey10-Regular.ttf`), first in every font chain. It has
  one native size (capitals 10 font pixels, lower case 8, descenders 2), is
  rendered there with antialiasing off and scaled by whole numbers.
  `fonts.pixel_face(scale=1, role="ui") -> Face` (`height` = 15 x scale,
  `ascent` 12, `cap_top` 2, `cap_height` 10, `width`, `wrap`, `text`). The
  older `fonts.face(role, px)` still works by snapping `px` to a whole
  multiple of K (every size below about 40 px becomes exactly K). There is
  no bold. If the file is missing, the system chains in `theme.py` are used
  (antialiased) with one warning.
- **Stencil glyphs** (`stencil.py`), drawn in code for big numbers and
  titles: heights `SMALL` 10, `MEDIUM` 16, `LARGE` 24 (`HEIGHTS`); charset
  digits, `: . - % + /`, A-Z and space (lower case renders as capitals);
  tabular digits so a running clock never shifts; real stencil bridges (a
  test checks no counter is enclosed). `stencil.render(text, height, color)`,
  `width`, `advance`, `mask`, `clear_caches`. Any other height raises
  `ValueError`.

### 11.4 Theme roles

`theme.ACTIVE` is `SPRUE_AND_DECALS` (`COZY_COSMOS`, the first look, is kept
for reversal). A `Theme` holds:

| Group | Roles |
|---|---|
| Space and light (sRGB, the renderer converts) | `space` (deep indigo, never black), `nebula_a/b/c`, `sun`, `ambient` |
| Rocket materials (art) | `hull`, `hull_alt`, `trim`, `trim_alt`, `metal`, `metal_dark`, `window_glow` |
| Fire | `flame_core`, `flame_mid`, `flame_edge`, `flame_calm`, `smoke` |
| Lines and markers | `orbit_line`, `orbit_next`, `marker_ap`, `marker_pe`, `body_orbit` |
| The kit | `decal`, `decal_edge`, `decal_mark`, `ink`, `ink_soft`, `ink_deep`, `paper`, `paper_rule`, `sprue`, `sprue_light`, `sprue_dark`, `sprue_ink`, `hazard`, `hot`, `hot_dark`, `roundel`, `sky_ink`, `sky_ink_soft` |
| The first mockup's UI roles | `ui_panel`, `ui_text`, `ui_accent`... mapped onto kit roles (`ui_text` is `ink`, `ui_accent` is `hot`) |
| Fonts | `fonts_ui`, `fonts_display`, `fonts_mono`: chains of a file path or system font names |

Rules the code keeps: short labels drawn straight on the world (world
names, the HIGH, LOW and MEET markers, the HUD's sky text) use `sky_ink`
with a 1 px `ink_deep` outline (`hud_parts.outlined`). Call-outs and notes
that must read over any ground (the flight's opening call-out, the story
call-outs, the workshop's notes and labels) are one ink on a small paper
plate instead (`game/ui/callouts.py`: `draw_plate_callout`,
`draw_plate_text`, `draw_cased_arrow`; the workshop reaches them through
`builder_overlay.plate_text` and `plate_lines`). The workshop's balance
markers carry a 1 px paper halo. Hot red is rationed to what burns or acts
now.
`theme.contrast(fg, bg)` and `CONTRAST_PAIRS` hold the WCAG ratios;
`theme.linear(color)` converts for the renderer. Story cast colours are role
**names** (`stories/*.py`), so renaming a role breaks
`test_the_cast_has_names_voices_and_existing_theme_roles`.

### 11.5 The flight HUD

`game/ui/hud.py` (`Hud`: layout, bakes, public methods), `hud_draw.py`
(`HudDrawMixin`: the per-frame drawing of the strip, the tag, the clock
column, the key strip and the ruler), `hud_place.py` (`HudPlaceMixin`, which
`HudDrawMixin` inherits: where the toasts and the title card go, and drawing
them), `hud_parts.py` (baked pieces, sky text, number formats, the key strip
and its rows), `attitude.py` (`AttitudeRing`), `lantern.py` (the jar in its
sprue frame and the candle's wax).

```python
hud = Hud(size, labels=strings.HUD_LABELS or None)
hud.update(dt)                       # easing, slides, toasts (real seconds)
hud.draw(ui, state)                  # state: HudState
hud.toast(text, kind="info", seconds=3.0)    # kinds: info, good, warn, danger, discovery
hud.urge(text, kind, seconds)        # a call to act (a line that names a key): up on this frame
hud.settle(dt)                       # while the game is held: toasts finish moving, no reading time passes
hud.clear_toasts(); hud.snap(); hud.prime_title(text, sub)
hud.lantern_rect                     # SCREEN rect where the scene draws the GPU flame
hud.reveal                           # 0..1: pieces slide in from their edges (the scene sets it)
hud.aside                            # 0..1: pieces slide off their own edges (the flight card); 1 draws nothing
hud.keep_clear(rects, labels=())     # SCREEN rects of the vessel and its marker rings, and the marker labels
hud.reserve(rects)                   # LOGICAL rects another layer draws over (the story overlay, every frame)
hud.occupied()                       # SCREEN rects drawn last frame (title card and reserved rects included)
```

Layout in one sentence: a bottom decal strip of numbered readouts
(altitude, speed, hazard-striped fuel, throttle, the attitude roundel with
the steering-help mode), the lantern jar as part No. 1 at its left end, a
world tag top left, the stencil clock decal top right with the goal tab, warp
tag and high/low decal under it, the key strip riding on top of the bottom
strip from the jar to the right edge in the first flights, a landing ruler at
the right edge (ending above the key strip), toasts in the lane along the top
edge, and the title card pressed onto an edge. The docstring of `hud.py` has
the diagram; the measures are the `HUD_*` block in `style.py`.

- **The key strip** (`hud_parts.key_strip`, `key_rows`, `key_strip_height`;
  `HudDrawMixin._draw_hints`) is drawn before the bottom strip, so it folds by
  sinking down behind it (`_hint_show`, eased at `HUD_SLIDE_RATE`). It uses
  the fewest rows that fit, at most `HUD_KEYS_MAX_ROWS` (3), with balanced
  rows; every key is drawn.
- **Toasts** (`HudPlaceMixin._toast_spot`): one at a time (`TOAST_MAX` = 1),
  joined within `TOAST_JOIN_S`. A toast's place is chosen when it comes up:
  the stretch of the lane between the world tag and the clock column nearest
  the middle that is clear of `keep_clear`'s rects and labels, wrapped
  narrower (`_rewrap`, down to `HUD_TOAST_MIN_W`) if no stretch is wide
  enough; with nothing up there it rests just above the bottom strip or the
  key strip. Afterwards it moves only if the vessel or a ring runs into it.
  It is pressed on (`HUD_TOAST_DROP`) and peels off from the bottom up over
  `TOAST_OUT`.
- **The title card** (`HudPlaceMixin._place_title`, chosen when it starts):
  the left edge under the world tag, else the right edge under the clock
  column, else the left edge above the bottom strip; the first spot inside
  the window that does not contain the centre and is clear of the HUD's
  pieces, reserved rects, `keep_clear`'s vessel and ring rects, and the
  toasts. With none clear (`_title_spot`): the first clear of the HUD's
  pieces and the reserved rects only (a ring may pass under it, and the
  toasts step round it), then a spot slid along its edge past them, then
  the spot the reserved rects cover least, then the HUD's pieces. It is
  placed again only when a reserved rect runs into it (a longer radio
  line), along its own edge first. Its rect joins `occupied()`. The letters
  are pressed on one by one as `title_alpha` rises.
- **Stepping aside** (`Hud.aside`, `_aside_reach`): the bottom pieces (the
  strip, the key strip, the jar) move down and the ruler right, the world
  tag, the clock column and the toasts up, the title card sideways off its
  own edge, each only as far as it needs to leave, in whole logical pixels.
- **HIGH and LOW are not eased** (`hud._EASED` leaves them out), so the
  decal always matches the numbers on the trajectory's markers.

`HudState` (`game/ui/state.py`) is plain data the scene fills each frame
(`hud_feed.fill_hud` and `fill_clock`, then the scene's hints and title):

| Group | Fields |
|---|---|
| Where | `body_name`, `situation`, `in_atmosphere`, `mission_time` |
| Motion | `altitude`, `speed`, `vertical_speed`, `horizontal_speed` |
| Orbit | `apoapsis_alt`, `periapsis_alt`, `time_to_ap`, `time_to_pe` |
| Time | `warp_label`, `warp_active` |
| Craft | `fuel_frac`, `throttle`, `twr`, `delta_v`, `sas_mode`, `heading`, `prograde` |
| Landing aid | `landing_aid`, `safe_landing_speed`, `brake_decel` |
| Overlay | `hints`, `show_hints`, `title_text`, `title_sub`, `title_alpha`, `show_lantern` |
| Be Fast | `clock_label` (`""` hides the clock), `clock_seconds`, `clock_text`, `clock_countdown`, `clock_running`, `clock_state`, `goal_id`, `goal_name`, `goal_par`, `goal_best`, `goal_tier`, `goal_tier_name`, `goal_tier_open`, `goal_next_mark`, `goal_met`, `candle`, `wick_height` |

The clock decal's state: a story countdown keeps its own state (calm,
warning, danger, out); a free-flight clock turns hazard yellow at
`HUD_CLOCK_NEAR` (0.8) of par and hot red past par. The landing ruler shows
while descending (`LANDING_AID_MIN_DESCENT`) below `LANDING_AID_ALTITUDE`
(300 m) in the situations `flying`, `suborbital` and `escaping`.

The lantern: the jar and the wax are UI; the flame is GPU particles the
scene draws with `space="screen"` inside `hud.lantern_rect`, so it blooms.
With `HOOK_LANTERN` off the jar is not drawn.

### 11.6 The workshop panels

`game/ui/builder.py` (`BuilderUI`: layout, events, buttons, the scene-facing
API), `builder_draw.py` (per-frame drawing and the slide-in),
`builder_sprue.py` (the numbered sprue palette and part cards),
`builder_sheet.py` (the decal sheet of stats, the goal picker, numbered notes;
`GoalRow`), `builder_overlay.py` (the cutting mat over the grid, markers,
footprints, call-outs and notes on paper plates through
`game/ui/callouts.py`, pixel icons).

```python
ui = BuilderUI(size, icon_provider=art.part_icon, labels=strings.BUILDER_LABELS or None)
ui.set_parts(build_info.part_infos())
ui.set_goals(rows, chosen); ui.set_note_targets(targets); ui.notify(text)
action = ui.handle_event(event)        # BuilderAction | None
ui.update(dt); ui.draw(surface, state) # state: BuilderState
ui.grid_rect, ui.cell_px, ui.grid_to_screen(gx, gy), ui.screen_to_grid(sx, sy)
ui.part_rect(part_id), ui.button_rect(button_id, name)    # click targets for scripts
ui.menu_enabled, ui.reveal
```

Keys handled by `BuilderUI._key`: 1-9 and 0 pick the first sprue's ten
parts; Shift with 1-9 the second sprue's (`style.WS_SPRUE_MAIN` = 10 parts
on the first); M mirror; G the next goal; Enter and keypad Enter LAUNCH; Esc
puts a held part away. Tab is the scene's. The order on the sprues is
`style.CATEGORIES`, then `PALETTE_ORDER` inside a category, so a new part
can move later keys.

Warnings are numbered notes on the sheet; a note that names a part also gets
the same circled number beside the mat with a leader to that part
(`build_info.warning_targets`, matched by keywords in the sim's sentences).

### 11.7 The cards

- **Flight card**: `ReportCard(size, labels)` in `game/ui/report.py`.
  `draw(surface, report, t)` with `t` real seconds since it appeared;
  `prepare(report, size)` bakes ahead (3 to 11 ms); `duration()` is when it
  has settled (`CARD_SEAL_AT + CARD_SEAL_TIME`, 0.68 s); `layout()`. The page
  is an instruction sheet: numbered steps (the cause, the hint, the speed
  tip) lead to the keys; the goal's TIME, PAR and BEST; the parts list; the
  firsts; one decal slides on (the stamp, or NEW BEST). It reads a plain dict
  built by `game.content.report.build_report` ([13.4](#134-telemetry-and-the-report-rules)).
- **Story card**: at the time of writing `StoryScene` draws its end card
  with `dialogue.Card` and `dialogue.draw_card`. `game/ui/story_card.py`
  (`StoryCard`, `card_dict(story, state, record, *, new_best, best_before,
  words, hints, fmt)`) is a fuller page that is built and tested
  (`tests/test_ui_report.py`) but not wired into the scene.

### 11.8 The menu lid, dialogue, portraits and the evidence board

- `game/ui/menu.py`: `MenuItem(id, key, title, lines, note, small)`,
  `MenuView` (everything one frame of the lid shows), `MenuUI(size)` with
  `draw(surface, view)` (bakes the lid when the view changes),
  `item_at(pos)`, `item_rects()`, `window`, `side`.
- `game/ui/dialogue.py`: `Layout.for_canvas(w, h)`, `Typewriter(length,
  cps)`, `Speaker`, and drawing functions for the strip, the speaker, the
  typing line, the next-line hint, numbered choice call-outs, the caption a
  menu answers, the chapter tag, the title stamp, the clock and the card.
  `LABELS` are overridden by `text.STORY_UI_LABELS` when it exists.
- `game/ui/portraits.py`: `draw_portrait(pen, x, y, member, mood, t, talk,
  number)` in a sprue frame: lantern-folk jars whose pixel flames follow the
  mood, helmets with tinted visors, a radio for Mission; `draw_runner` for the
  boarding demo. Animation steps at 10 fps.
- `game/ui/evidence.py`: `draw_board`, `draw_chart` (the temperature and
  damage chart from `content.story.evidence`), `draw_demo` (the seal demos).
- `game/ui/controls.py`: `ControlsUI(size)` draws the Controls page as a
  decal sheet from a `ControlsView` the scene fills (tabs, rows, the side
  panel, a note, the key strip); `tab_at(pos)`, `row_at(pos)`, `fit_scroll`,
  `list_rows`. Its measures are `style.CTL_*`.

### 11.9 Labels and call-outs on the world

`game/scenes/flight_labels.py`: `draw_body_labels(ui, cam, bodies, avoid)`
and `draw_markers(ui, cam, markers, avoid)` place world names and the HIGH,
LOW and MEET markers on the world in sky ink, trying a short list of sides
and skipping any label that can only sit under a HUD rect in `avoid` (the
scene passes `hud.occupied()`). `draw_markers` (re-exported by `flight_view`)
returns a list of screen rects, where each label was drawn and where it
wanted to go, which the scene hands to `hud.keep_clear` so a toast never
takes the HIGH label's place; `flight_view.vessel_screen_rect(cam, world,
anchor_grid, scale=1.0)` gives the vessel's box (at least `VESSEL_CLEAR_MIN_PX`
across, reaching `VESSEL_CLEAR_AHEAD_PX` past the nose) for the same call.
`draw_opening_callout` is call-out No. 1
pointing at the rocket with its key blinking, printed on a paper plate by
`callouts.draw_plate_callout`; `draw_key_note` is the one line left after H.
Story call-outs are in `story_overlay.py`
([15.4](#154-the-story-overlay-and-the-storm)) and use the same plates.

`game/ui/callouts.py` is the plate kit (added by the fix pass on
2026-11-28, tested by `tests/test_ui_callouts.py`): `callout_plate` (cached),
`draw_plate_callout(dest, x, y, n, key, label, k, target=...)` (circled
number, key cap and label on one paper plate, with a leader cased in paper
so it reads on dark and pale ground), `draw_plate_text`, `draw_plate_lines`,
`draw_cased_arrow`. The kit's own `kit.draw_callout` (one ink straight on
the page) remains for the menu's box art, whose sky is known.

## 12. Audio

`game/audio`. Every sound effect is synthesised with numpy at start-up; the
package has no audio files (the bundled music is `game/music.py`'s). Full notes: [game/audio/README.md](../../game/audio/README.md).

### 12.1 Shape

```
bank.build_bank(sample_rate, seed) -> SoundBank      loops.builders() + oneshots.builders(); pure numpy, deterministic
mixing.LayerMixer.step(dt, AudioState) -> {layer: gain}   pure Python: the "brain" of the continuous sound
engine.AudioEngine                                   the only file that touches pygame.mixer
murmur.plan / synth / Murmur                         story dialogue's syllable chirps
offline.py, analysis.py                              render a scripted flight to WAV, measure clips (tools/audio_check.py)
```

`AudioEngine(enabled=True)` pre-initialises the mixer (`SAMPLE_RATE`
44100, signed 16-bit, stereo, `BUFFER` 512), builds the bank, and gives the
first `len(tuning.LAYERS)` channels one looping layer each and
`ONESHOT_CHANNELS` (12) more to one-shots. **No public method ever raises**;
if the mixer cannot start, or `enabled=False` (every scripted run), every
call is a silent no-op.

| Method | Use |
|---|---|
| `update(dt, state)` | once a frame, also while paused: layer volumes ease toward `LayerMixer`'s targets |
| `play(name, volume=1.0)` | a one-shot; unknown names are ignored; the same name will not retrigger faster than `ONESHOT_MIN_GAP_S` (0.04 s) |
| `set_master(volume)` | glides over `MASTER_EASE_S` |
| `stop_all()` | fades everything over `STOP_FADE_MS` (250); the layers restart on the next `update` |
| `play_murmur(samples, volume, sample_rate)` | a murmur chirp, resampled to the mixer rate |
| `play_event(kind)`, `names`, `enabled`, `master`, `shutdown()` | extras |

### 12.2 The continuous layers

`tuning.LAYERS`: `engine` (open-air rumble), `engine_hull` (the same engine
heard through the hull, for thin air and vacuum), `wind` (by dynamic
pressure), `pad` (a quiet warm ambience), `orbit_root` (a drone),
`orbit_upper_0` to `orbit_upper_4` (the intervals), `orbit_chord` (the
resolved chord). **The orbit is the instrument**: while sub-orbital, the
periapsis clearance below the top of the air picks one of five uneasy
intervals over the drone (`ORBIT_INTERVALS`: minor second up to fifth);
once the orbit clears it resolves into a major chord, with
`ORBIT_HYSTERESIS_M` (15 m) of hysteresis. Every pitch comes from
`AUDIO_ROOT_HZ` (E flat 3, 155.56 Hz, the music's key; D3 until 2026-12-03). Warp ducks the world layers.

The scene fills `AudioState` from the world each frame
(`hud_feed.audio_state(world)`: throttle, air relative to Earth's ground
density, dynamic pressure, altitude, vertical speed, landed, periapsis
clearance, warp). The workshop, the menu and the story scene pass a default
`AudioState()`, which means "quiet, on the ground".

### 12.3 One-shots

`oneshots.builders()`: `click`, `place`, `remove`, `error`, `launch`,
`stage`, `booster_drop`, `touchdown_soft`, `touchdown_hard`, `crash`,
`awaken`, `toast`, `relight`, `snuff`, `tick`, `rumble`, and, merged in from
`oneshots_flight.py`, `chute_open`, `escape_fire`, `escape_jettison`,
`fuel_out` and `leak` (played by `EventReactions.on_chute_open`,
`on_escape_fired`, `on_escape_jettisoned`, `on_fuel_out` and `on_failure`
in `game/scenes/flight_effects.py`; DECISIONS entry 76).
`game.audio.SOUND_NAMES` lists the accepted names (from
`tuning.ONESHOT_PEAK`).

The music is not this module's: six bundled tracks are streamed by
`game/music_player.py` (`MusicPlayer`, one track at a time with
`pygame.mixer.music`, carrying a track on where it was left when the game
comes straight back to it within `RESUME_S`, and counting frames, not the
wall clock, when nobody hears it), and `game/music.py` picks the track each
frame (`pick_track`, which also tells the player to `forget` the track it
left when a story run enters its first beat, so a replay starts afresh) and
places the NOW PLAYING notice clear of each scene's pieces
(`now_playing_space`).

### 12.4 The murmur

`murmur.py` (pure numpy). Story lines are voiced as syllable chirps, not
speech: one chirp per syllable on letters only, pitched from the speaker's
`Voice` (`base_hz`, `syllables_per_s`, `spread`) and the mood, deterministic
from `crc32(line_id, syllable)`, rising before `?` and falling before `.` or
`!`. Radio voices are band-limited (450 to 2400 Hz). Volume is `VOLUME`
(0.20) times `Voice.volume`; the narrator is silent. `StoryScene` does not
even synthesise when audio is off.

### 12.5 Numbers

Headline knobs are in `game/config.py` ("Audio": `AUDIO_MASTER_VOLUME` 0.6,
`AUDIO_ORBIT_RESOLVE`, `AUDIO_LANDING_TICK` off, `AUDIO_ROOT_HZ`,
`AUDIO_ORBIT_FAR_M`) and mirrored by `game/audio/tuning.py`, which holds
every level, pitch and easing time (`LOOP_RMS`, `LAYER_TRIM`, `LAYER_EASE`,
gain laws).

## 13. The content layer

`game/content`. Everything that depends on the jam theme or the hook: the
hook itself, the Be Fast clock and goals, the flight report, names, the
logbook and nearly every player-facing string. Pure: no pygame, no
renderer, no UI, no audio. Full notes:
[game/content/README.md](../../game/content/README.md).

### 13.1 The switches

All in `game/config.py`. The aim is that pytest and `tools/smoke.py` stay
green with any of them off, alone or together. Measured again on
2026-11-28 after the tutorial was added (switches off in a scratch copy,
full pytest of 1133 tests): `TUTORIAL` off, 1133 passed (1162 of 1162 after
the tutorial's review fixes); `STORY_MODE` off,
1117 passed and 16 skipped; `FLIGHT_CLOCK` off, 1132 passed and 1 skipped;
all seven off, 1109 passed and 24 skipped. No test failed, and
`tools/smoke.py` printed `SMOKE OK` with `TUTORIAL`, `STORY_MODE` and all
seven off (AGENTS.md section 4).

| Switch | On | Off |
|---|---|---|
| `HOOK_AWAKEN` | non-home worlds start dormant and wake when landed on | every world starts awake |
| `HOOK_LANTERN` | the flame in a jar is the pilot and an instrument | no jar, no flame |
| `FLIGHT_CLOCK` | free-flight goals are timed; the clock decal and the candle | no clock, no candle, the plain flame |
| `FLIGHT_REPORT` | slow motion and the report card after a crash or landing | toasts only; the logbook is still kept |
| `COLD_OPEN` | a first-time FREE FLIGHT opens on the pad | always the workshop |
| `STORY_MODE` | the menu offers STORY and `--story` works | no story picker, no LEARN TO FLY; `--story` has no choices |
| `TUTORIAL` | kit 0, LEARN TO FLY, on the lid and first on the picker (needs `STORY_MODE`) | no kit 0; `stories.listing()` leaves the tutorial out, so the picker and the menu are as before. `--story round_before_tea`, the story smoke and the tests keep it |
| `CONTROLLER` | PlayStation and Xbox pads, their button pictures and the last-device rule (`game/input`) | the keyboard and mouse only; `Pads` is built disabled and no controller code starts. The Stage 7.5b pull request measured the full suite (1270 passed) and `SMOKE OK` with it off |
| `PAUSE` | the first Esc in a flight, or leaving the window, holds the game (`game/pause.py`) | nothing pauses: the first Esc shows the note again |

The all-switches-off measurement above was taken before `CONTROLLER`
and `PAUSE` existed; it has not been run again with all nine off.

### 13.2 The hook: waking worlds and the lantern

**Waking worlds** (`discoveries.py`, `Discoveries(system)`). Every world
but the home world and the star starts with `visual.awaken = 0.15`.
`on_event(event)` sees every sim event; a `landed` on a dormant world marks
it awake, starts easing `visual.awaken` to 1 over `AWAKEN_SECONDS` (4.5 s),
and returns a `Discovery` (name, toast line, angle, progress). A gas giant
that cannot be landed on wakes `AWAKEN_ECHO_DELAY` (1.6 s) after one of its
moons does. `wake(body_id)` does it directly (presets, tests). `to_dict()`
and `load()` are what the session saves. The renderer turns `awaken` into
colour, glow and night lights; the scene does the burst, sound, toasts and
title (`EventReactions.announce`).

**The lantern** (`lantern.py`, `LanternFlame(particles, backdrop,
reference_gravity)`). A cloud of screen-space particles inside
`hud.lantern_rect`. It reads at a glance: pressed flat in a hard burn, leaning
away from sideways push, a calm blue sphere in free fall, small and white
when `danger_score(LanternInput)` is high (the worst of: braking needed
against braking available or seconds to the ground, a nearly dry stage,
tumbling), a puff of smoke on a crash (`snuff()`), struck again on R
(`relight()`). It writes into any object with `emit`, `update` and `clear`,
so it never imports the renderer. The flame has no face, on purpose.

**The candle.** With a clock running the flame stands on a candle that burns
down: `candle_for_par(elapsed, par)` falls linearly from 1 at liftoff to
`CANDLE_EMBER` (0.08) at `CANDLE_BURN_PARS` (2) pars and stays there (never
out in free flight); a story countdown burns it to 0
(`candle_for_countdown`). `wick_fraction(candle)` is where the wax top sits;
`flame_scale(candle)` shrinks the flame (0.62 to 0.30 of the plain flame).
`LanternInput.candle = None` gives the plain flame exactly.

### 13.3 Be Fast: goals, the clock and the candle

`goals.py`. The jam theme is Be Fast (DECISIONS entry 31; docs/THEME.md).

- `GOALS`, in picker order: `orbit`, `home`, `land_moon`, `wake`,
  `land_mars`. `GOAL_TIMES` in `content/tuning.py` holds `(par, tier 2
  mark, tier 3 mark)` in sim seconds: orbit (60, 40, 25), home (60, 40, 30),
  land_moon (1200, 900, 720), land_mars (43200, 32400, 28800: 12, 9 and 8
  hours). `wake` borrows the times of landing on the nearest world still
  asleep that it lists (`via`: the Moon, else Mars) and is not offered when
  none sleeps. Names are filled from the world's name, with its article
  ("Land on the Moon", "Round Earth"). An old goal id in a save is read
  through `logbook.LEGACY_GOALS` (`land_nib` is `land_moon`; `land_corra`
  is dropped).
- **Time is sim seconds from the liftoff off the home pad**; time warp
  counts, because warp is a way of being quick. A liftoff from anywhere else
  never starts the clock.
- `GoalTracker(system, records, names)`: `begin(goal_id, armed, asleep)`;
  `note(event)` for every sim event (liftoff starts the clock; `orbit_reached`,
  upright `landed`, home-again within `GOAL_HOME_RADIUS_M` (100 m) of the pad
  after leaving the air, and the hook's wake meet goals; a crash ends it);
  `note_woke(body_id)`; `update(now)` once a frame; `end()` when adrift. Every
  goal met on a flight is timed as a split and can set a best; the active
  goal stops the clock. Tiers: 1 at or under par, 2 and 3 quicker, 0 met but
  slow.
- `default_goal(records, asleep, chosen)`: the chosen goal if it can be timed,
  else the first never done, else the first. The workshop's picker sets
  `session.goal_id`.
- `ClockFace` is what the clock decal shows in either mode;
  `countdown_face(clock, label)` makes one from a story's countdown, so both
  modes share `HudState`'s clock fields and the candle.
- `Records` (`logbook.py`): best per goal; a new best must beat the old by
  `GOAL_BEST_MARGIN` (0.05 s); saved the moment a goal is met.

### 13.4 Telemetry and the report rules

```
Sample (one per frame) --+
                         +--> FlightRecorder --> FlightSummary --> classify() --> rule id
SimEvent (as they come) -+        telemetry.py                      report.py         |
Logbook.claim(summary) -> firsts                                     strings.REPORT_CRASH / REPORT_LANDED
                         \--> build_report(summary, name, flight_no, firsts, body_name, goal, splits) -> dict -> ReportCard
```

- `FlightRecorder` keeps a sample every `REPORT_SAMPLE_INTERVAL` (0.1 s) for
  the last `REPORT_BUFFER_SECONDS` (10 s), plus whole-flight totals fed by
  events. **A crash is judged by the moment before the first knock**: the
  last sample before the first `touchdown` or `part_destroyed` is kept aside,
  because by the time the pod goes every rocket would read as "ran dry".
- **Rules are data.** `CRASH_RULES` and `LANDED_RULES` are tuples of
  `Rule(id, test, note)`; the first whose test passes wins, so order is
  priority. Crash order: `star`, `gas`, `staged_away`, `tumble`,
  `powered_dive`, `pad_return`, `sideways`, `unstaged`, `dry`, `skid`,
  `late_burn`, `fell_back`, `no_brakes`, then the fallback `unknown`. Landing
  order: `landed_tipped`, `landed_rough`, `woke_world`, `landed_far`,
  `home_from_orbit`, `home_from_space`, `hop`. `adrift` is a separate ending the scene decides.
  Thresholds are `REPORT_*` in `content/tuning.py`.
- Wording per rule id is in `strings.REPORT_CRASH` / `REPORT_LANDED`: two
  phrasings of the cause (alternating by flight number), a real hint, an
  epithet beginning "the ". `stamp_for` picks TEXTBOOK, CLOSE ENOUGH,
  PROGRESS or GOOD TRY. `goal_card(result, splits)` adds the goal's time,
  par, best, tier, speed epithet and a speed hint.
- The table of rules with their epithets is in
  game/content/README.md, "The flight report".

### 13.5 The logbook

`Logbook` (`logbook.py`): `begin_flight() -> int`; `claim(summary, names)`
returns each "first" once, ever (first liftoff, above the air, orbit, each
world visited, landing in one piece, landing on each world, a height
record once there is an earlier flight to beat); `to_dict`/`from_dict`.
Story flights use a sandbox session, so they never touch it.

### 13.6 Names

`NameTag` (`names.py`): a base of one adjective and one noun from
`strings.NAME_ADJECTIVES` and `NAME_NOUNS` ("Patient Kettle"), a mark
number in Roman numerals that goes up when a design that has flown is edited
(`note_flight(signature)`, `note_edit(signature) -> bool`), `reroll(rng)`
(Tab), `rename(rng)` (a new design). Names are rolled, never typed
(DECISIONS entry 20). Scripted runs seed the generator, so names repeat.

### 13.7 Content tuning

`game/content/tuning.py`: the hook (`AWAKEN_*`, `LANTERN_*`), the report
(`REPORT_*`), Be Fast (`GOAL_TIMES` with the measurements in comments,
`GOAL_*`, `CANDLE_*`).

### 13.8 Strings, and where words live

| Words | File |
|---|---|
| Nearly every sentence in free flight, the workshop, the report, the menu | `game/content/strings.py` (sections: title, HUD, toasts, crashes, SAS, warp, the hook, names, the workshop, the report card, helpers, Be Fast, parts, menu) |
| Part names and descriptions | `game/sim/parts.py` (data rows) |
| World names | `game/sim/system_gen.py` (data rows) |
| Placement, launch and warning sentences in the workshop | `RocketDesign.can_place`, `validate`, `stats` in `game/sim/design.py` (do not add more) |
| The UI's built-in labels | `style.LABELS`, overridden through `strings.HUD_LABELS`, `BUILDER_LABELS`, `REPORT_LABELS_*` |
| Story dialogue | `game/content/story/scripts/*.story` (DECISIONS entry 35) |
| Story labels (titles, clock labels, cast names, endings, hints) | `game/content/story/text.py` |
| Warp reasons | codes in `game/sim/events.py`; wording in `strings.warp_refused` / `warp_dropped` |
| How a key is said in a sentence (`{key:ACTION}`) | `strings.KEY_WORDS` (the keyboard: "Space", "the full stop key") and `strings.PAD_WORDS` (per pad family: "Cross", "RT"); filled by `game/content/key_words.py` |
| The Controls page | `strings.ACTION_LABELS` (one line per action) and the `CONTROLS_*` strings |

## 14. The story engine

`game/content/story`. Pure Python (no pygame): it parses the scripts, steps
through them, keeps a run's state and clock, decides what comes next, watches
story flights, keeps records and lints the scripts. The scenes that put it on
screen are [section 15](#15-the-story-scenes). The plan and the line the
stories hold are in [docs/STORY.md](../STORY.md); the writer's guide (format,
knot conventions, voice guides) is
[game/content/story/README.md](../../game/content/story/README.md).

### 14.1 Files

| File | Holds |
|---|---|
| `scripts/frost_morning.story`, `scripts/red_dust.story`, `scripts/round_before_tea.story` | the dialogue, one file per story, named after its id |
| `script.py` | the parser: `load(path)`, `parse_text`, `Script`, `Knot`, `Line`, `Menu`, `Choice`, `Jump`, `ConditionalJump`, `Command`, `Condition`, `parse_condition`, `ScriptError` |
| `runner.py` | `Runner`, `MenuBeat`, `ShownChoice`, `End`, `RunError`, `check_command`, the game command vocabulary |
| `state.py` | `StoryState`: one run (beat, clock, variables, evidence, quests, ending, elapsed) |
| `clock.py` | `Clock` (the countdown), `format_seconds` |
| `model.py` | `Story`, `Beat`, `MeetingRule`, `FaceRule`, `frozen` |
| `stories/__init__.py`, `frost_morning.py`, `red_dust.py`, `round_before_tea.py` | the registry and one data module per story; `stories.TUTORIAL` names the tutorial |
| `flow.py` | `start`, `current`, `advance`, `next_beat`, `interrupted`, `tracker`, `FlowError` |
| `quests.py` | `Quest`, `Flight`, `Start`, `Objective`, `Trigger`, `FailurePlan`, `QuestTracker`, `StoryEvent`; `OBJECTIVE_KINDS`, `MOMENT_NAMES`, `DELAY_MOMENTS` |
| `steps.py` | the teaching steps' rules, read from the world (`STATE_KINDS`, `done`, `low_point_dips`, `high_point_clear`, `lean_deg`, `steered`), when a step's key is due and what its call-out says until then (`key_due`, `key_pressed`, `callout_now`, `wait_label`, `landing_key`, `steering_lost`), the `adrift` rule, and `check_quest(quest, sites)`, which lists what is wrong with a quest |
| `records.py` | `StoryProgress`, `StoryRecord` |
| `lint.py`, `lint_meeting.py`, `paths.py` | the writer's checker, the meeting explorer, path exploration and reading-time estimates |
| `evidence.py` | Frost Morning's evidence items and the chart of past flights |
| `cast.py` | `CastMember`, `Voice`, `FlameStyle`, `HelmetStyle`, `MOOD_FLAME`, `MOODS`, `narrator` |
| `text.py` | every short story label (titles, clock labels, cast names, objectives, hints, endings) |
| `tuning.py` | every story number |

### 14.2 The script format and the parser

A script is a list of **knots** (named blocks). The game starts a scene at a
knot and plays it to `-> END`. The full table of line forms is in the
story README; in short:

```
=== shop                                   a knot (names [a-z][a-z0-9_]*, each once per file)
@backdrop shop night                       a game command
TALLOW (warm): Squeeze a seal and let go.  a spoken line, optional mood
* I'll fly it up. -> fly                   choices in a row make one menu; "@if CONDITION" may follow
@set volunteered / @add heard 2            whole-number variables; unset is 0
@if heard >= 8 -> held                     a conditional jump
-> END                                     a jump, or the end of the scene
```

Every knot ends with a jump or a menu, and a menu ends its knot. A
condition is terms joined by `and`: `var`, `not var`, `var OP N`.
`script.load(path)` parses a UTF-8 file into an immutable `Script` and raises
`ScriptError("file:line: message")` for anything not well formed (bad lines,
names, duplicate knots, missing jump targets, a knot running off its end,
malformed `@set`/`@add`/`@if`). Each spoken line gets a stable id
`<stem>.<knot>.<n>` (n counts spoken lines in the knot from 1), used to seed
the murmur and kept for recorded voices one day. What a well-formed script
*means* is the lint's job ([14.9](#149-the-lint)).

### 14.3 The runner

`Runner(script, state, knot)`; `step()` returns one of:

| Beat | What the caller does |
|---|---|
| `Line(speaker, mood, text, line_id)` | show it, then `step()` again |
| `MenuBeat(choices: [ShownChoice(index, text, target)])` | show the visible choices; `choose(choice.index)` |
| `Command(verb, args)` | a game command: `@backdrop PLACE TIME`, `@title`, `@wait N`, `@quest`, `@evidence add ID`, `@show ID`, `@demo NAME`, `@ending NAME`. Those that change progress (`@quest`, `@evidence`, `@ending`) have already been applied to `state` |
| `End` | the scene is over; `step()` keeps returning `End` |

Built-ins (`@set`, `@add`, `@if`, jumps) are applied silently. The runner
is deterministic (no randomness, no clock). A run of more than
`RUNNER_MAX_JUMPS` (1000) jumps with no line or menu raises `RunError`, so a
script loop fails loudly. `check_command(verb, args, story)` validates a
command against the story's places, quests, evidence, demos and endings.

### 14.4 A run: `StoryState` and the clock

`StoryState.new(story_id)` starts at the story's first beat with a full
clock and every quest `todo`. Fields: `story`, `vars`, `evidence` (in the
order found), `quests` (`todo`, `active`, `done`), `ending`, `beat`,
`clock`, `elapsed`, `finished`. `spend(seconds)` adds to `elapsed` and runs
the clock down, returning the moments crossed; `pass_time(seconds)` adds to
`elapsed` only (a talking scene). `get`/`set`,
`add_evidence(id)` (also sets `ev_<id>` to 1), `start_quest`,
`complete_quest`, `set_ending`. `to_dict()`/`from_dict()` never raise; the
evidence list is the truth and `ev_` variables are rebuilt from it.

**Only flights spend the clock** (Stage 3, DECISIONS entry 48). A talking
scene, the hold after a flight and a failure's hint card (entry 82) count
their real seconds into `elapsed` with `pass_time` while the clock holds. A flight spends sim seconds, so time
warp spends the story clock faster. That is deliberate: the clock is the
theme. The exception is a flight with `Flight.warp_spends_clock` False, whose
director spends real seconds (Round Before Tea's two flights: the lesson in
faster time must not burn the tea).

`Clock` (`clock.py`): `Clock.for_story(id)` uses `tuning.CLOCK_S`
(Frost Morning 150 s, shown "DAWN IN 02:30"; Red Dust 225 s, "STORM IN
03:45"; Round Before Tea 210 s, "TEA IN 03:30"), `CLOCK_WARN_S` (60 s for
all three) and `CLOCK_DANGER_S` (30 s for all three).
`spend(dt)` returns the thresholds crossed (`warning`, `danger`, `out`);
`state` is `calm`, `warning`, `danger` or `out`; `fraction` is the candle;
`readout()` rounds up (`00:01` until it is truly out); `stop()` freezes it;
`announced` remembers which moments the radio has played (saved), so a
warning is heard once a run, never again in a retry or a later flight. It never runs backwards.

### 14.5 Stories as data: `Story` and `Beat`

`stories.STORY_ORDER == ("frost_morning", "red_dust", "io_eruption",
"round_before_tea")`;
`stories.get(id)` (KeyError if unknown), `find(id)` (None), `listing()`
(`StoryInfo` for the picker; it leaves the tutorial out while
`config.TUTORIAL` is off). The menu puts the tutorial first on the picker as
kit 0 whatever its place in `STORY_ORDER` (`menu_kits.picker_stories`).

A `Story` has: `id`, `cast` (speaker key to `CastMember`), `beats` (in
order; the first starts a run), `quests`, `sites`, `endings`, `radio_knots`,
`places` (`@backdrop` places), `demos`, `demo_shows` (a demo that also shows
an evidence item), `evidence` (id to `flight:<quest>` or `scene:<knot>`),
`meeting` (`MeetingRule`), `faces` (`FaceRule`), `dedication`. Properties
read words and numbers from `text.py` and `tuning.py`: `title`, `blurb`,
`run_time`, `clock_seconds`, `clock_label`, `clock_out_label`,
`script_path`, `first_beat`, `scene_knots`, `budget(beat_id)`.

A `Beat` is one step: kind `scene` (a knot played to END), `flight` (one of
the story's quests) or `card` (the end card). Its fields drive the flow:

| Field | Meaning |
|---|---|
| `next` | the beat after this one, unless a `branch` holds first |
| `branch` | `(condition, beat id)` pairs checked on the run's variables (`held`) |
| `on_out` | where to go instead once the clock is out at the end of this beat |
| `interrupt` | the clock running out cuts this beat short (the director ends the flight) |
| `stops_clock` | leaving this beat stops the clock |
| `rewards` | evidence added when this flight succeeds (scripts never add it) |
| `skippable` | the player may leave this flight unfinished and go on without its rewards |
| `ending` | this scene is an ending; leaving it records that ending |
| `out_knot` | a scene the clock can run out in goes on from this knot at its next menu (Frost Morning's meeting) |
| `on_fail` | `(reason, n, beat id)`: the n-th such failure goes to that beat, with no hint card |
| `on_off_target` | where a soft landing away from the site goes, instead of the flight carrying on |

The four stories' beats are in `stories/*.py`, and told step by step, with every
route, in each story's chapter of [explanation.md](explanation.md).

### 14.6 The flow

`flow.py` decides what comes next. Outcomes: `done` (a scene reached END or
a flight succeeded), `failed` (the same flight again, unless `on_fail`
routes it; the clock keeps running), `off_target` (a soft landing away from
the site, on a beat with `on_off_target`), `skipped` (a skippable flight left unfinished), `interrupted`
(only when `flow.interrupted(state)`: the clock is out on an `interrupt`
beat).

`next_beat(state, outcome, reason=None)`, in priority order: after the card, None; the
clock out on a beat with `on_out` goes there whatever the outcome; `failed`
goes where `on_fail` sends this failure, else returns the same beat;
`off_target` goes to `on_off_target`; the beat's `branch` conditions in order; `next`.
Outcomes that do not fit (skipping a scene, interrupting with time left)
raise `FlowError`.

`advance(state, outcome)` applies the beat it leaves: a flight that
succeeded adds its rewards and completes its quest; an ending scene records
its ending; a `stops_clock` beat stops the clock. Entering a flight starts
its quest; entering the card stops the clock and sets `finished`.
`tracker(state)` builds a fresh `QuestTracker` for the current flight beat
(a new one each attempt), wired to the story's sites and the run's clock.

### 14.7 Quests and the tracker

A `Quest(id, flight)` is one flight beat. Its `Flight` is the set-up and the
rules:

| `Flight` field | Meaning |
|---|---|
| `system` | `sol` or `red_dust` (a `game.sim.SYSTEMS` name; the old `tarn` still builds `sol`) |
| `start` | `Start(kind, body, site, altitude)`: `pad`, `orbit` (altitude None means low orbit) or `landed` at a site |
| `time` | the time of day at the start (`night`, `dawn`, `day`, `afternoon`) |
| `design` | a `game.sim.mission_designs()` id; `design_name` from `text.DESIGN_NAMES` |
| `objectives` | `Objective(quest, id, kind, body, site, radius, max_speed, parts, after, deadline, deadline_from)` |
| `triggers` | `Trigger(on, radio, delay, unless, after, once)`: a moment and the radio knot it plays |
| `ordered` | objectives wait for the one before |
| `fail_on` | which `FAIL_REASONS` fail the flight: `crashed`, `part_lost`, `off_target`, `too_fast`, `landed_early`, `missed`, `adrift` (leaving the world, or in orbit with a dry tank: `steps.adrift`) |
| `keep_parts` | losing one fails the flight |
| `failure` | `FailurePlan(part, kind, after_liftoff)`: the director injects it at liftoff |
| `retry_rewind` | a retry restarts this long before liftoff (the dawn launch: 10 s) |
| `autopilot` | the crew fly it; the player watches |
| `fuel` | every tank's fill at the start and on each retry (None: the mission's own) |
| `warp_spends_clock` | True (the default): the story clock counts sim seconds in this flight; False: real seconds (a flight that teaches time warp) |

An `Objective` also has `angle` (a `lean` step's degrees off straight up;
None: `tuning.LEAN_DEG`), `sas` (the steering help mode a `steering` step
wants, one of `game.sim.vessel.SAS_MODES`) and `callout` (a key of
`text.CALLOUTS`, or `steps.LANDING_CALLOUT` on a landing step: the step's
own key call-out, shown while it is in hand instead of the one the overlay
picks by kind). Labels may use `{angle}`. A step's own call-out shows its key
only while the key is due or at work (`steps.callout_now`: `key_due` is
False while the X waits for HIGH 240, the Z for the top, the W for 40 m,
the nose comes round or the chute is armed; `key_pressed` is True for Z at
full power on a burn, A or D held, W opening the throttle); otherwise its
plate has no key and reads `text.CALLOUT_WAITS[callout]`. The landing
call-out is `S` (less throttle) while climbing on the engine and `W` (a
touch more) while falling faster than `max_speed` below `EASE_ALT_M` with
less than `EASE_THROTTLE` on (`steps.landing_key`).

Objective kinds (`OBJECTIVE_KINDS`): `above_air`, `reach_orbit`, `land_near`
(within `radius` of a site, slower than `max_speed`), `land_anywhere`, and
`chute_open`, `escape_fired`, `liftoff` (ticked by the sim event of the same
name). The **teaching steps** tick on the world's state, by the rules in
`steps.py` (`STATE_KINDS`), checked once a frame while the step is in hand:

| Kind | Done when |
|---|---|
| `lean` | after liftoff and flying, `Vessel.tilt()` is at least `angle` degrees |
| `steering` | `vessel.sas_mode == sas`, and for PROGRADE and RETRO the nose within `STEER_ALIGN_DEG` (15) of the path's direction (`steps.steered`) |
| `engine_off` | flying, no throttle asked for and no thrust, and the high point more than `HIGH_POINT_CLEAR_M` (100 m) above the air, or the ground on an airless world; a world in `ENGINE_OFF_HIGH_BY_WORLD` has its own HIGH instead (Io's 40 m: `steps.engine_off_high`) |
| `cut` | flying, no throttle asked for and no thrust, wherever the high point is |
| `warp` | `world.warp_index > 0`, or after liftoff the top `TOP_KEY_S` (2 sim seconds) away without it |
| `map` | the `map_view` the director passes is True (None, when not told, waits) |
| `deorbit` | flying, and the predicted low point below the air or the ground (the `deorbit` moment's rule, `steps.low_point_dips`) |
| `ease` | flying under an open canopy below `EASE_ALT_M` (40 m), the throttle at least `EASE_THROTTLE` (0.2) |
| `throttle` | the throttle at least `Objective.throttle` (Warm Ground's climb: 25 %, where `Flight.max_throttle` stops W) |

A destroyed vessel ticks none of them. A `chute_open` step in hand also
ticks by state while a canopy is open (it may have opened while the step
before was in hand). A landing at its place before its turn is
`landed_early`, unless it was also harder than the step allows and the
flight fails on `too_fast`: then `too_fast`. A `deadline`
counts from the first sim event named by `deadline_from`; the dawn launch's
abort objective has a 3 s deadline (`ABORT_WINDOW_S`) from the sim's
`failure` event.

`QuestTracker.observe(events, world, *, map_view=None, real_dt=None) ->
list[StoryEvent]` reads a frame's sim events and the world (never changing
it). `map_view` says whether the map is open (the one piece of interface
state a step needs, passed in as a plain value so the tracker stays
pygame-free); `real_dt` is the real seconds since the last call, for the
`stalled` moments (without it they count sim seconds). It returns:

- `objective_done` (`objective`), `quest_done`, `quest_failed` (`reason`,
  and `objective` for `missed`), and
- `radio` (`knot`) when a trigger moment happens: `event:<kind>`,
  `objective:<id>`, `missed:<id>`, `too_fast`, `off_target`,
  `landed_early`, `part_lost`, `start`, `after_start` and `after_liftoff`
  (with `delay`), `deorbit` (the predicted low point first dips into the
  ground or the air), `near:<site>` (within `NEAR_BASE_M`, 600 m, along the
  ground and below `NEAR_BASE_ALT_M`, 400 m), `clock:warning|danger|out`
  (once per run, through `Clock.announced`), `adrift`, and
  `stalled:<id>` (that objective has been the step in hand with its key due
  and not pressed, `steps.key_due`, for `delay` seconds and is not done;
  seconds waiting on the world do not count; once per attempt, or every
  `delay` seconds with `once=False`).

`steps.check_quest(quest, sites)` returns one sentence per problem: an
unknown kind or moment, a steering step with no `sas`, an `angle` on
anything but a lean, a call-out `text.CALLOUTS` lacks, a waiting step's
call-out with no `text.CALLOUT_WAITS` label, the landing call-out on a step
that is not a landing, a moment that names a step the flight does not have,
a `delay` on a moment that ignores it.
`tests/test_story_tutorial_engine.py` runs it on every story's quests, and
so does the lint (`lint_beats.check_beats`), the crew's flight
(`Flight.hand_over`) included.

`STORY_PARTS`/`STORY_EVENTS` are what the stories need from the sim;
`PENDING_PARTS`/`PENDING_EVENTS` are computed as what the sim lacks (both
empty now).

### 14.8 Records across runs

`StoryProgress` (`records.py`): `current` (the run to resume, a
`StoryState`, or None), `record(story_id) -> StoryRecord` (`runs`,
`endings` reached, `last_ending`, `best` time, `best_by_ending`),
`finish(state) -> bool` (counts the run at the card; True when it is a new
best), `to_dict`/`from_dict` (never raises). The session keeps the document
as `session.stories` inside `progress.json`. A resumed run restarts its
saved beat from the beginning.

### 14.9 The lint

`lint.lint(script, story_id) -> [Problem]` and `lint.check_file(path)`;
`tools/story_lint.py` runs it on every script and exits 1 on a problem. It
checks, beyond what the parser rejects: speakers are the cast and moods are
known (`NARRATOR` takes none); lengths (`LINE_MAX_CHARS` 140,
`RADIO_LINE_MAX_CHARS` 72, `CHOICE_MAX_CHARS` 60); commands and their
arguments; unreachable lines; every scene and radio knot exists, every other
knot is reached, no scene runs into another; radio knots only speak, set and
jump to radio knots; evidence comes only from its declared source and `ev_`
variables are never set by hand; each ending knot records its own ending;
**no real-world names, terms or dates** (`BANNED_TERMS`, `BANNED_DATES`;
whole words, any case, comments included; the only exemption is the block
under the `# DEDICATION` or `# DRAFT` comment in the dedication knot); the story's `FaceRule`
(no face words, and for the lantern-folk no hand words, in what the player
reads); each scene's longest path against its budget
(`tuning.BEAT_BUDGET_S` times `BUDGET_SLACK` 1.25, estimated at 1 s a line
plus 20 characters a second, 3 s a menu, 2 s a title, 3 s a demo, 2 s a
shown item); and the meeting (`lint_meeting.check_meeting`, using
`paths.explore`): every path is played, the decision ends 0 or 1, only ends
1 when every must-show item was shown, the trap never raises the score,
nothing is shown before it is found, no path gets stuck.

### 14.10 Cast, text, evidence, tuning

- `cast.py`: a `CastMember(story, key, portrait, voice, flame, helmet,
  steadiness)` names its colours as theme **role names**, never colours.
  `Voice(base_hz, syllables_per_s, spread, volume, radio)` drives the murmur.
  `MOOD_FLAME[mood]` gives a `FlameMood(height, flicker, brightness, lean,
  pitch, pace)`; helmets read `lean` as a tilt and `height` as a bob.
- `text.py`: every short label, keyed by story or id: `STORY_TITLES`,
  `STORY_BLURBS`, `CLOCK_LABELS`, `CLOCK_OUT_LABELS`, `CAST_NAMES`,
  `CAST_ROLES`, `QUEST_TITLES`, `QUEST_TEACHES`, `OBJECTIVES`, `FAIL_HINTS`,
  `QUEST_FAIL_HINTS`, `FAIL_HINT_AGAIN`, `COUNTDOWN_LABEL`,
  `HAND_OVER_LABELS` (the hint card's offer of the crew's flight), `ENDING_TITLES`,
  `ENDING_LINES`, `DESIGN_NAMES`, `SITE_NAMES`, the evidence and chart
  labels, `CALLOUTS` (a teaching step's key call-out as (key cap, what it
  does); each key cap is the binding in `game/scenes/flight_controls.py` and
  each steering word the HUD's, which a test checks) and `CALLOUT_WAITS`
  (what a call-out says while its key is not due yet). `QUEST_FAIL_HINTS`
  may key a line `"<reason>:<objective>"`, for that step in hand.
- `evidence.py`: `EVIDENCE` (the items) and `FLIGHTS` (twelve invented
  earlier flights: launch-morning temperature and seal damage), shaped so
  the damaged-only chart looks like noise and the chart of every flight makes
  the cold-weather pattern plain; `chart_points`, `trend`.
- `tuning.py`: the run-time rule (`RUN_TIME_MAX_S` 300), the clocks, the
  sites, the abort timing (`SEAL_LEAK_AFTER_LIFTOFF_S` 2, `ABORT_WINDOW_S` 3,
  `RETRY_REWIND_S` 10, `HINT_AFTER_MISSES` 2), Red Dust's distances, the
  beat budgets, the reading estimate, the script format limits, the teaching
  steps (`LEAN_DEG` 10, `STALL_S` 13, `HIGH_POINT_CLEAR_M` 100,
  `STEER_ALIGN_DEG` 15, `TOP_KEY_S` 2, `EASE_ALT_M` 40, `EASE_THROTTLE`
  0.2, `CLIMB_MS` 0.5) and Round Before Tea's own numbers (`TEA_LEAN_DEG`
  25, `TEA_HIGH_POINT_M` 240, `TEA_HOME_ORBIT_M` 280, `TEA_HOME_FUEL` 0.3,
  `TEA_MAX_TOUCHDOWN` 6, the helpers' delays `TEA_LEAN_STALL_S` 4,
  `TEA_OFF_STALL_S` 1.5, `TEA_QUICK_STALL_S` 3, `TEA_HOME_STALL_S` 8, `TEA_CHUTE_STALL_S` 6,
  `TEA_EASE_STALL_S` 2).

## 15. The story scenes

Story mode is played by two scenes that hand one run back and forth, plus a
director inside the flight scene. All of it lives in `game/scenes`.

```mermaid
sequenceDiagram
    participant Menu as menu
    participant Flow as story_flow.StoryFlow (session.story)
    participant Story as story (StoryScene)
    participant Flight as story_flight (FlightScene + StoryDirector)
    Menu->>Flow: start_story(app, id, seed): resume or flow.start(id)
    Flow->>Story: go(): app.switch("story", state, progress)
    Story->>Story: scene beats: Runner lines, choices, commands; flow.advance("done"); save
    Story->>Flow: a flight beat: run_for(app, state, progress).go()
    Flow->>Flight: app.switch("story_flight", state, progress, seed)
    Flight->>Flight: build_world, attach, countdown, tracker, radio, retries
    Flight->>Flow: advance(outcome) and save, then after a hold go()
    Flow->>Story: app.switch("story", state, progress)
    Story->>Menu: the card: Enter -> app.switch("menu", page="stories")
```

### 15.1 A run across scenes: `StoryFlow`

`game/scenes/story_flow.py`. `start_story(app, story_id, seed, resume=True)`
is the entry point (the menu and `--story` call it through
`menu.start_story`): it resumes `progress.current` if it is an unfinished
run of that story, else starts a fresh one, stores the `StoryFlow` on
`app.session.story`, and enters the beat with `go()`.

A `StoryFlow` keeps what flights need across scene changes:

- `state`, `story`, `script` (parsed once per story, `script_for`),
  `progress`, `seed`, `log`.
- `session`: a **sandbox `Session`** with an in-memory store, its own name
  generator, `seen_opening` and `title_shown` set, and a copy of the real
  `awake` list. Story flights fly in it, so free flight's logbook, firsts,
  rocket, name and goal bests never see them.
- `kept_world`: the `World` where `down` landed, so `up` starts where the
  lander stands, with its fuel.

Methods: `spend(seconds)`, `advance(outcome)` (engine `flow.advance`, then
`save()`), `save()` (sets `progress.current` unless finished, then
`app.session.save_story(progress)`), `go()` (enter the scene the current beat
needs: `story_flight` for a flight, `story` for a scene or the card),
`to_menu()` (save, put the run down, `app.switch("menu", page="stories")`),
`play_scene(choose, spend)` (play a scene with no screen at the lint's
reading estimate, for tools and tests and for a build with no story scene).

`StoryFlightScene(FlightScene)` is the `story_flight` scene: its `enter`
finds the run (`run_for`), builds a `StoryDirector(run)` and enters the
flight scene with it.

### 15.2 The talking scenes: `StoryScene`

`game/scenes/story.py`. Plays scene beats one after another and the card.

- `ScenePlayer(story, state, script, knot)` is the logic without drawing
  (tested headless): `next()`, `choose(i)`, `skip_wait()`, `update(dt)`;
  it holds `line`, `menu`, `done`, `wait`, `title`, `backdrop`, `shown`,
  `demo`, `board`, and a `serial` that changes whenever the screen should.
- `StoryScene.enter(app, story=None, state=None, progress=None,
  resume=False, beat=None)`. A flight beat sets `handoff`, and `update` (never
  `enter`) hands over to the flow on the next frame.
- Each frame: `state.pass_time(dt)` (real seconds into the run's time; the
  clock holds while people talk), the typewriter (`TYPE_CPS` 45 characters a second, scaled by the
  voice's pace and the mood), murmur chirps as letters appear, the backdrop.
- At END: `flow.advance(state, "done")`, save, begin the next beat.
- The clock out in a scene (`_clock_out_cut`): if the beat has an
  `out_knot` (Frost Morning's meeting: `kettle_boils`) and a menu is up, the
  player cuts to that knot (`ScenePlayer.cut_to`, `Runner.goto`), once per
  beat. A scene no longer spends the clock, so only a clock that ran out
  before the scene began (in a flight, or in a save) makes the jump.
- On a pad (`app.device` not "keyboard"), the next-line cap and the choice
  that would be picked show the south button, the digit caps are dropped,
  and the D-pad moves `hover`; key words in a line are filled for the device
  when the line starts typing, so a line on screen never changes length.
- The clock decal is drawn only while `_shows_clock()`: not in an ending,
  nor after one (the credits, the card).
- The card: `progress.finish(state)`, `progress.current = None`, save, and a
  `dialogue.Card` with the ending's title and line, the run time and the
  best time to that ending (`best_by_ending`). `new_best` is set only for
  the story's best ending (`story.endings[0]`) when the run beats the best
  before it.
- Keys: Space, Enter or a click finish the typing, then go on; 1-9 (or a
  click) choose; Esc saves and goes to the picker (one press). On the card
  Enter or Space go to the picker and R plays the story again from the
  start.
- The backdrop (`story_stage.Backdrop`) is the real world through the real
  renderer: `Backdrop.set(story_id, place, time)` builds
  `mission_world(look.design, time_of_day=time)` and frames it with a
  `FlightCamera` from the `PLACES` table (`Look(design, zoom, lift,
  exposure, rocket, landed)`); only an orbit backdrop is stepped. `exit()`
  restores `config.POST_EXPOSURE`. `draw_boarding` runs the crew aboard for
  `@demo boarding`.

### 15.3 A story flight: `StoryDirector`

`game/scenes/story_director.py`. `FlightScene` calls these hooks; in free
flight `director` is None:

| Hook | Called from | Does |
|---|---|---|
| `build_world()` | `FlightScene.enter` | `kept_world` for a `landed` start, else `mission_world(design, seed, time_of_day)` placed at the flight's start |
| `attach(scene)` | `enter`, before `report.begin()` | report card off; `report.use_clock(state.clock, story.clock_label)`; hints off on crewed flights; the overlay, the storm and Marmalade (`eruption_flight.attach`, [15.5](#155-warm-ground-the-taught-climb-and-marmalade)); the first attempt |
| `handle_event(event) -> bool` | `handle_event` first | B does nothing; on the hint card R/Space/Enter retry and G skips, or hands the flight to the crew where the card offers it (`climb.offered()`), after `FAIL_CARD_AFTER_S`; R retries a flight the player flies; pilot keys are swallowed while the crew fly or count down |
| `update(dt, sim_dt, events) -> bool` | `update`, after `report.handle` | keeps Marmalade going, every frame in every phase (`eruption.update(dt)`); spends the clock with **sim** seconds (real `dt` when `Flight.warp_spends_clock` is False); counts down and lights the crew's autopilot; plants the failure at liftoff (`inject_failure(part, kind, liftoff + after_liftoff)`); runs the tracker with `map_view=self.map_view` and `real_dt=dt`, then the climb's helps (`climb.after_step(world, sim_dt)`); in a quest listed in `WARP_TO_HIGH_POINT` (`{"first_up", "io_up"}`), drops faster time back to 1x `HIGH_POINT_SLOW_S` (2 sim seconds) before the high point, and at once whenever the engine is lit, after the tracker has seen the frame so a warp step still ticks (`_slow_at_high_point`); in a quest listed in `CHUTE_STEERING` (`{"first_home"}`), turns a path-following steering help to `GROUND_STEERING` (hold) on the `chute_open` event; plays radio (a step with its own call-out that ticks has its next line replace the strip at once: `Radio.play(lines, now=True)`); handles failure (the hint card's line is `QUEST_FAIL_HINTS[quest]["<reason>:<step in hand>"]`, else `[reason]`, else `FAIL_HINTS`; a dry tank on the climb has its own, 15.5) and interruption; True once the scene has been left |
| `fill_hud(state)` | `_hud_state`, last | hides the key hints; once the story clock has stopped, a launch clock (`T-` then `T+`, hot red while the abort window is open) |
| `draw_world(renderer)`, `draw(ui)` | `draw` | the storm and Marmalade; the overlay |
| `allows_toast(topic)`, `wants_opening_hint()` | `flight_effects.say`, `FlightScene._opening` | a toast topic is let through only if it is in `STORY_TOASTS` and the phase is `countdown` or `flying`; the SPACE call-out shows only in a flight the player flies from the ground (not crewed, not starting in orbit), while flying, and not while the step in hand has its own call-out |
| `step_in_hand()`, `own_callout()`, `map_view` | the overlay, `wants_opening_hint`, the hint card; `update` | the first objective in hand; its `Objective.callout` when `text.CALLOUTS` or `text.CALLOUT_WAITS` has it, else None; whether the scene's camera is in map mode (`getattr(scene.cam, "map_mode", False)`, so a scene with no camera says no) |
| `on_escape()`, `exit()` | | Esc follows the App's two-press rule (the run was saved at the start of the beat) |

An attempt (`_begin_attempt`): a new tracker, a countdown of `COUNTDOWN_S`
(5 s) on crewed flights (a retry counts down from `retry_rewind`), crew
cargo (`CREW_BOARDING = {"up": 3}` times `CREW_MASS_KG`), steering help
preset (`START_STEERING = {"down": "retrograde", "up": "hold"}`: the climb is
never retrograde, which points straight down on a climb). A `landed` event
with a path-following steering help (`PATH_STEERING`) sets it to
`GROUND_STEERING` (`"hold"`), so a hop never flips the rocket.

Building the world (`build_world`): a flight that starts `landed` takes the
kept world of the flight before (`run.kept_world`) and `refit`s it, as `R`
would start it: the throttle closed, warp back to 1x and every tank at
`start_fuel` (the flight's `Flight.fuel`, else the mission's fill: Red
Dust's climb uses `CLIMB_FUEL`, 0.5). Otherwise `place` puts a fresh
mission world's rocket at the start and applies `Flight.fuel`: the mission's
own start (`missions.start_mission`), then the flight's. A `pad` start for a
rocket whose mission starts in orbit puts it on the pad (`place_on_pad`:
the tutorial's climb); an `orbit` start with an altitude raises it to that
height where it is (`place_in_orbit`: the tutorial's 280 m orbit home).
`retry()` calls `place` too, so a retry starts the same way.

Outcomes: `quest_done` keeps the world (`run.kept_world`) and leaves with
`done` after `DONE_HOLD_S` (2.5 s); the clock out on an interrupting beat
leaves with `interrupted` after `OUT_HOLD_S` (3.5 s; a story's own in
`story_tuning.OUT_HOLD_BY_STORY_S`, Warm Ground's 7 s) so its radio line can be
read (on Warm Ground, `EruptionFlight.clock_out(hold, OUT_HOLD_S)` first: in
the descent a lander low and falling gets `eruption_flight.PullUp` as
`scene.autopilot`, and one too dry to climb clear the short `OUT_HOLD_S`;
15.5); `quest_failed` clears the toasts and shows the hint card (the quest's
own `text.QUEST_FAIL_HINTS[quest][reason]` if there is one, else
`text.FAIL_HINTS[reason]`, or `FAIL_HINT_AGAIN` after `HINT_AFTER_MISSES`
missed aborts) and a missed
abort, or a landing site gone by in orbit (`passed`, DECISIONS entry 83),
retries by itself 8 s after the failure (`auto_retry_after`: `FAIL_CARD_AFTER_S`,
then the card's reading time, `AUTO_RETRY_READ_S`, 7 s, while its bar runs
down; DECISIONS entry 85; the reasons are `AUTO_RETRY_REASONS`). While the card
is up the story clock holds and the seconds go to `pass_time` (the `failed`
phase; DECISIONS entry 82). `retry()`
advances with `failed` (the same beat unless the clock ran out), calls
`scene.restart()`, re-places the rocket and begins a new attempt. Leaving
moves the story on and saves at once; the switch happens after the hold,
and those seconds are spent as real time.

### 15.4 The story overlay and the storm

`game/scenes/story_overlay.py`. `Overlay(director).draw(ui)` draws, on the
kit grid: the objectives decal (numbered, with tick boxes) under the HUD's
world tag, the radio strip (speaker plate and line, one at a time, newest
cuts the old to `RADIO_CUT_S`, 0.8 s, in `story_director.py`'s `Radio`),
numbered call-outs on paper plates that teach the one key
needed now (E in hot red with one pip per second of the abort window, then
C, the throttle, steering, the landing site), and the hint card. The key
for the step in hand comes from `step_callout(director)` and
`callout_for(objective, vessel, crewed=..., lifted=..., world=...)`: a step
that names its own call-out (`Objective.callout`) shows its key only once
the key is due, drawn pressed while it is at work, and before that a plate
with no key that says what it waits for (`steps.callout_now`,
`text.CALLOUT_WAITS`); a ticked steering step whose mode was changed before
its burn shows again (`steps.steering_lost`); otherwise it is picked by
kind as before. One key call-out at a time. A plate keeps clear of the
objectives decal, the radio strip and the HUD's pieces on the window's
edges (`Hud.occupied()` less what the overlay reserved; toasts, in the
middle, keep clear of the plates instead), tries further spots before it
overlaps, and prefers a spot whose leader crosses no decal. Layout
numbers are the table at the top of the file. The overlay reserves its
decals on the HUD every frame (`Hud.reserve`), so toasts and world labels
keep clear. Call-out plates are placed by their real size
(`callouts.plate_size`). The throttle call-out borrows the `W` entry of
`strings.HINTS_FLIGHT`; landing low (under `BRAKE_HINT_ALT_M`, 120 m) and
falling faster than `BRAKE_HINT_FALL` (8 m/s) it borrows the `Z` entry
instead ("Z X Full / off"). Off screen, the landing place is shown by
an edge tag (`_edge_tag`, paper fill; the storm's tag is the same piece in
hazard), which steps aside from tags already drawn.

`Storm.for_story(story, system)` exists only for Red Dust
(`STORM_SITES = {"red_dust": "base"}`). Its front starts `STORM_REACH_DEG`
(150 degrees) round from the base on the side the lander arrives from and
reaches the base when the clock reaches 00:00; it is `STORM_DEPTH_DEG` (70)
deep and `STORM_HEIGHT_M` (100 m) tall, under the 144 m low orbit, so
reaching orbit gets above it. It is drawn three ways: dust particles in the
world (`particles.STORM_DUST`), hazard lines on the map, and a STORM tag at
the view's edge while its foot is off screen.

### 15.5 Warm Ground: the taught climb and Marmalade

**The climb's helps** (`game/scenes/story_climb.py`). The director owns one
`Climb` (`director.climb`, made in `__init__`): `_begin_attempt` ends with
`climb.begin()`, and `update` calls `climb.after_step(world, sim_dt)` right
after the tracker has seen the frame. It does nothing on a quest that asks
for none; Warm Ground's climb (`io_up`) asks for all of it:

- **PROGRADE after the cut** (`PROGRADE_AFTER_CUT`): the moment the
  `engine_off` step ticks (the X at HIGH 40), the steering help turns to
  PROGRADE by itself, with a toast, so the burn at the top goes sideways.
  Never while an autopilot flies.
- **Level at the top** (`LEVEL_AT_TOP`): once PROGRADE came on by itself,
  and while the burn at the top is the step in hand, the nose is never let
  below level (the local horizontal, the way it is going round); the
  steering help still reads PROGRADE. Io's top is slow, so past it the path
  bends down fast, and a burn that followed it pointed at the ground. Held
  level, a burn begun from 1.4 s before the top to 1.4 s after still closes
  the orbit. Turned again (UP, or the pilot's T), the nose is left alone.
- **UP if it falls back**: once the lander has fallen `FALL_GUARD_S` past
  its top with no thrust, short of orbit, the steering help turns to UP
  (once an attempt), so it comes down on its legs, a retry, never nose
  first. A crash on this climb is the lost ending.
- **The dry-tank retry** (`DRY_REASON`, `off_target`): after the X, a tank
  run dry (`steps.dry`) short of orbit, in the air, ends the attempt at once
  as a retry (`QuestTracker.fail`; it counts toward the hand-over), instead
  of skimming along Io for minutes with nothing left to press. When it
  becomes a card, the card has its own words:
  `text.QUEST_FAIL_HINTS[quest]["dry:<step in hand>"]` (`DRY_HINT`; Warm
  Ground's `dry:orbit` asks for the X right at HIGH 40 and W as its plate
  shows), not the reason's. As the card comes, the steering help turns to
  UP at once (no `after_step` runs behind the card, so the fall guard never
  would), so the lander comes down on its legs.
- **The engine off in orbit** (`ENGINE_STOPS_IN_ORBIT`): once the flight is
  done, the throttle is closed and any autopilot cleared through the done
  hold.
- **The hand-over**: `offered()` is True while the hint card is up, the
  flight has a `Flight.hand_over` not yet taken, and
  `StoryState.failures_on(beat)` has reached `Flight.hand_over_after`. The
  overlay's card then shows a third key (`SKIP_KEY_CAP`, the `story_skip`
  action, labelled `offer_label()` from `text.HAND_OVER_LABELS`), and
  `skip()` calls `hand_over()`: `director.flight` becomes the crew's flight
  and `retry()` starts it from the same place. `begin()` makes that attempt
  a watched flight (`director.watched`, a tracker for the crew's objectives,
  phase `countdown` for `HAND_OVER_COUNTDOWN_S`, hints off), and `_light`
  gives it the crew's `GravityTurnAutopilot`. The clock decal keeps
  ERUPTION IN, not a T- or T+, and the outcome is the quest's, as if the
  pilot had flown it.

The throttle cap belongs to the flight controls
(`flight_controls.throttle_cap`, reading `director.flight.max_throttle`): W
stops there, Z and Space give that much, and an autopilot is not capped. A
world's own engine-off HIGH and top lead are `steps.engine_off_high` and
`steps.top_key_s` (`tuning.ENGINE_OFF_HIGH_BY_WORLD`, `TOP_KEY_BY_WORLD`).

**Marmalade** (`game/scenes/eruption.py`, `eruption_flight.py`,
`io_volcano.py`). `eruption.Marmalade.for_story(story_id, sites, system)`
gives the volcano of a story in `VOLCANO_SITES` (`{"io_eruption": "vent"}`:
the `vent` site, `IO_VENT_FROM_CAMP_M`, 18 m, past the camp), else None.
She is drawn only: no terrain, no collision, and the sim never hears of
her. Her stage and heat come from the story clock (`follow(clock)`, through
the pure `stage_for` and `heat_for`): `asleep` with more than
`CLOCK_WARN_S` left, `stirring` in the last minute (heat rising from 0 to
1), `awake` at 00:00, when `wake()` starts the eruption. Her particles are
four layer tables in `game/render/particles.py`: `MARMALADE_ASLEEP` (a lazy
puff), `MARMALADE_STIRRING` (harder puffs, embers), `MARMALADE_WAKES` (the
waking, once: the shock rings, the first bombs, a burst of sulphur) and
`MARMALADE_ERUPTION` (the column, the gold umbrella of the fountain dome,
sulphur haze and bombs, on and on; its layers with `until` are the first
blast, a tall jet that dies away). They run in three systems
(`MARMALADE_SYSTEMS`: `soft`, `fine`, `fixed`) in Io's frame, falling toward
its centre, and their sizes grow as the view widens, so she reads from
orbit. `io_volcano.py` draws her cone as
pixel art, one picture a stage, all three baked by `warm()` when a flight or
a camp scene opens.

In a flight, `attach` calls `eruption_flight.attach(director, scene)`,
which puts her cone with the camp's base in `scene.sprites.beside` (drawn
behind the rocket) and returns an `EruptionFlight`. The director calls its
`update(dt)` every frame in every phase, so she erupts on through the hold,
and its `draw` from `draw_world`; the overlay calls
`eruption_flight.draw_marks` last, for her plate or her edge tag (both hot
once she erupts). Her waking is loud only in `LOUD_QUESTS` (`{"io_down"}`,
the descent): a camera knock, a quake (`ScreenFeel.quake`), a warm flash,
the title MARMALADE / is awake and her rumble, and the flight holds
`OUT_HOLD_BY_STORY_S` before the cut. The title keeps out from under the
story's panels at every window size (the HUD's title placement,
`game/ui/hud_place.py`): the first of its three edge spots clear of
everything; else the first clear of the HUD's pieces and the reserved
panels only; else one slid along its edge past them; else the spot the
panels cover least, then the HUD's pieces. A longer radio line that runs
into it moves it, along its own edge first. If the lander is in the air on
a path that dips under the low orbit when she wakes (`needs_pull_up`), the
director's `update` calls `EruptionFlight.clock_out(hold, OUT_HOLD_S)`,
which sets `scene.autopilot` to `eruption_flight.PullUp` (warp back to 1x):
the nose up and the throttle holding a 5 m/s climb (`PULL_UP_CLIMB_MS`),
then, once 10 m up, a lean the way it was going round, so it climbs away
through the hold, as Lark asks. A lander whose tank cannot lift it clear
(`PullUp.can_climb`) gets the short hold, `OUT_HOLD_S` (3.5 s), instead;
one standing on the ground, or in its orbit, is left as it is. Every
other quest is quiet (no knock, quake, flash, title or first blast: the
pilot is flying), with a quieter rumble. A landed start is never made on
her (`eruption.on_her`: within half her width, `io_volcano.CONE_M`, and
`CONE_CLEAR_M`, 2 m, more of her vent, 9 m either side): if the descent
came to rest there, the director's `_kept_world` does not keep it and
`landing_place` passes over `StoryState.rest`, so the climb starts at the
camp, after a resume too.

In the talking scenes `story_stage.Backdrop` draws her where the place's
`Look.volcano` asks: the camp follows the run's clock (`Backdrop.follow`,
called by `StoryScene.enter`; waking there, the world behind the dialogue
shakes and she rumbles), and the `marmalade` place shows her erupting, seen
from orbit with the lander beside her. The story picker's box art shows her
cone and her MARMALADE plate.

### 15.6 Saving and resuming a story

The run saves after every beat (`StoryFlow.save`, `story.save`) and on Esc.
`session.save_story(progress)` writes `progress.json`'s `stories` slot, or
keeps it in memory in scripted and `--fresh` runs. Picking the story again
resumes `progress.current` at the start of its beat. The story card clears
`current`. The picker shows a paused run's clock.

## 16. Testing and tools

### 16.1 pytest

`tests/`, 51 test files; 937 tests when this was written, 985 at the
fact-check the same night, 1025 after the late changes, 1133 after the
tutorial and 1162 after its review fixes. Run `.venv/bin/python -m pytest tests -q`.
Nothing opens a window or a sound device: UI tests set
`SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`, scene and App tests use
stand-in objects (`FakeApp`, `FakeScene`, `_Renderer`), and no test creates
a GL context. `tests/conftest.py` puts the project root on `sys.path` and
provides `system` (one generated system), `designs` (fresh starters) and
`make_world(name, design, seed)`.

| Files | Cover |
|---|---|
| `test_sim_*.py` | orbits, the system tables, designs and placement, the vessel, contact, warp, prediction, tuning targets (Starter reaches orbit with fuel left; Explorer lands on the Moon), parachute, escape, missions, Red Dust, the world clock, the flight keys, the interplanetary autopilot |
| `test_input_*.py`, `test_controls_page.py`, `test_ui_glyphs.py`, `test_content_key_words.py` | the bindings and their defaults (no key twice in a context, every default cap maps to its action), pad events to `PadState`, dead zones, the last-device rule, the latch, hot-plug with a fake pad; the Controls page (every action once, rebind and save, swap, reserved inputs, reset, no capture without a pad); the button pictures at K 2 and 3; key words in sentences |
| `test_content_*.py` (7) | the hook, the report rules and their order, goals, names, the session and saves, the workshop helpers, flight rules |
| `test_story_*.py` (11) | the parser, the runner, quests, the flow, every story and script (parse, lint, every meeting path, every ending), the lint and its word rules, the director, the story UI |
| `test_ui_*.py` (6) | the kit (including "no enclosed stencil counter"), the HUD, the HUD on the pixel grid at three sizes, the workshop UI, the cards, the paper-plate call-outs |
| `test_audio_*.py` (4) | the bank, the engine, the mixer, the murmur |
| `test_scenes_*.py`, `test_menu.py`, `test_app_switch.py` | the camera, the view, workshop info, the menu, scene switching and garbage collection |

Tests that pin data you might change: `test_frozen_part_fields_are_untouched`
(`test_sim_design.py`: every part's category, size and mount, and `CATALOG ==
PALETTE_ORDER`), `test_tree_shape_and_lookup` (`test_sim_system.py`: the
Sun's planets are Mercury, Earth, Mars and Jupiter in that order, Earth has
the Moon, Jupiter has Io and Europa), `test_priority_order_of_the_crash_rules`
(`test_content_report.py`), `test_only_the_two_story_scripts_remain`
(`test_story_scripts.py`: the script files match the story ids),
`test_no_flight_key_is_bound_twice_and_the_app_keys_are_left_alone`
(`test_sim_keys.py`).

### 16.2 Tools

All in `tools/`, all hidden, none writes into `saves/`.

| Tool | Does | Done when |
|---|---|---|
| `smoke.py --out DIR [--no-shots]` | the whole free-flight loop in one hidden window at fixed 1/60 s: menu (2, Esc, 1, Esc Esc), workshop clicks, launch ease, autopilot ascent, rails warp with the map, a moon landing (the hook and the card), a crash (slow motion, card, R, B), a workshop edit and save reload; per-stage frame times. Saves go to `DIR/saves` | prints `SMOKE OK` (checked: it did, 4602 frames) |
| `story_smoke.py --out DIR [--only RUN] [--size WxH] [--no-shots]` | 27 runs, one module per story in `tools/story_runs/` (AGENTS.md section 4 names them), through the real scenes with posted keys; reading time spent at the lint's estimate; autopilots stand in for hands where needed | prints `STORY SMOKE OK`; fails a timed run over `RUN_TIME_MAX_S`, and `tea_home` over 4 minutes (`TEA_LIMIT_S`). The latest run times are in [STORY.md](../STORY.md#measured-run-times) |
| `story_lint.py [FILES]` | the lint on every script | exit 0 |
| `shots.py --out DIR [--only ...] [--frames N] [--size WxH]` | every preset, the workshop, menu and picker through `main.py` in its own process, plus a contact sheet and a timing table | look at the PNGs |
| `sim_report.py [--fly] [--missions] [--markdown] [--seed N]` | the system and part tables for both systems, the designs, flown mission times | paste into PHYSICS.md |
| `render_showcase.py --out DIR` / `--check` | the renderer alone with fake data; a geometry self-check | look; `--check` passes |
| `parts_sheet.py --out DIR` | every part's maps and lit previews, reference rockets, the pad, icons; checks the art contract | exit 0 and look |
| `ui_sheet.py --out DIR [--only kit\|hud\|builder\|report] [--bench]` | kit pages and UI sheets at three sizes; HUD cost | look |
| `audio_check.py [--out DIR] [--listen]` | measures every clip against limits, writes WAVs and a 76 s scripted flight mix; `--listen` plays them (needs a human) | exit 0 |
| `pad_smoke.py --out DIR [--style xbox] [--size WxH] [--no-shots]` | the game played with a synthetic controller (a `CONTROLLERDEVICEADDED` event with a name, then button and axis events, which take a real pad's path); never starts SDL's controller support | prints `PAD SMOKE OK` (checked 2026-11-29, `--no-shots`: 994 frames) |
| `controls_table.py [--markdown]` | every action's keys and PlayStation and Xbox buttons from the default `Bindings`, one table per context | the tables; `--markdown` is what `game/scenes/README.md`'s "Controls" holds |

**Driving the game from a script** (posting keys, holding keys, clicking the
workshop) is documented with a worked example in `game/scenes/README.md`,
"Driving the game from a script". In short: `App(AppOptions(hidden=True))`,
`app.switch(...)`, `app.step(1/60)`, `pygame.event.post(...)` for one-shot
keys and clicks, a stand-in for `pygame.key.get_pressed` for held keys,
`app.save_frame(path)` (not F12), `app.shutdown()`. A controller is posted
the same way: a `CONTROLLERDEVICEADDED` event with a `name`, then
`CONTROLLERBUTTONDOWN` / `UP` and `CONTROLLERAXISMOTION` (`tools/pad_smoke.py`
is the worked example). Since the menu came,
`app.switch(app.opening_scene())` opens the menu; use
`app.switch(app.free_flight_scene())` or press 1.

### 16.3 Checking visual work

Never ask a human to look first. Run hidden with `--frames N --screenshot
PATH` (or `tools/shots.py`, `story_smoke.py --out`), open the PNG and fix what
is wrong before reporting (CLAUDE.md). Check at 1600x900 (the default),
1280x720, 1024x576 and 1920x1080: K is 2, 2, 2 and 3, and the 1024x576
canvas (512x288 logical) is the tightest.

## 17. Configuration and tuning files

A tunable number never goes inside logic. Where each kind lives:

| File | Owns |
|---|---|
| `game/config.py` | the loop (`TITLE`, `WINDOW_SIZE`, `TARGET_FPS`, `PHYSICS_DT`, `MAX_FRAME_DT`, `DEFAULT_SEED`), the grid and terrain (frozen), warp levels, the nine switches, landing rules, render and renderer knobs, every sim constant (`SIM_*`, `CRASH_SPEED`), parachute, escape and failure numbers, `SIM_TIME_OF_DAY`, audio headline knobs, saves folder |
| `game/sim/parts.py`, `game/sim/system_gen.py` | parts and worlds as data rows |
| `game/sim/*.py` module constants | model constants owned by the sim, e.g. `partgraph.AERO_*`, `ENGINE_CLEARANCE_CELLS`, `flight.FELT_SMOOTHING`, `world.ORBIT_CHECK_STEPS`, `PAD_HALF_WIDTH_M`, `design.THRUST_OFFSET_WARN_M`, `failure.PENDING_BUSY_S` |
| `game/scenes/tuning.py` | camera, drawing, controls, effects, presets, the report sequence, the opening, the workshop |
| `game/scenes/menu.py`, `story.py`, `story_director.py`, `story_overlay.py`, `story_stage.py` (tables at the top) | each story or menu scene's own numbers |
| `game/content/tuning.py` | the hook, the lantern, the report thresholds, goal times, the candle |
| `game/content/story/tuning.py` | story clocks, sites, the abort, the chart, beat budgets, reading estimate, script limits |
| `game/input/tuning.py` | the pads' `DEAD_ZONE` (0.18), `SWITCH_AXIS` (0.5) and `LAUNCH_TRIGGER` (0.9) |
| `game/input/defaults.py` | every action's default keys (`KEYBOARD`) and pad buttons (`PAD`), the App's reserved inputs, `CAP_ACTIONS` (data, not tuning, but where a default key changes) |
| `game/audio/tuning.py` | mixer, layers, levels, easing, gain laws, the orbit resolve, one-shot peaks |
| `game/ui/style.py` | the UI's measures (`HUD_*`, `WS_*`, `CARD_*` in logical pixels), `LABELS`, `CATEGORIES`, `SITUATIONS`, `TOAST_KINDS`, `SEAL_KINDS` |
| `game/ui/kit.py`, `stencil.py`, `menu.py`, `dialogue.py` (tables at the top) | kit measures, glyph metrics, those surfaces' layouts |
| `game/art/style.py` | supersampling, ambient occlusion, normals, detail, glow, pad geometry |
| `game/render/particles.py` (tables at the top) | bursts, exhaust layers, smoke, storm dust, pastel accents |
| `game/theme.py` | every UI, rocket-art, line and font role |
| `game/visuals.py` | world palettes (`make_visual`) |

Each module may add constants to its own section of `config.py`; do not
rename or remove another module's.

## 18. Invariants

Things that must stay true. Most are checked by a test or a tool named in
brackets.

1. `game/sim`, `game/content` and `game/content/story` never import pygame
   or moderngl (checked in a fresh interpreter by
   `test_content_imports_without_pygame_or_moderngl`,
   `test_importing_the_story_package_loads_neither_pygame_nor_moderngl`,
   `test_nothing_in_the_story_engine_imports_pygame_or_moderngl`,
   `test_session_and_saves_import_without_pygame`,
   `test_editing_rules_import_without_pygame`; importing `game.content`
   imports `game.sim` too, so the sim is covered).
2. The sim reports only through `SimEvent`s and never calls rendering,
   audio or content. Consumers ignore unknown event kinds.
3. The sim is deterministic for a seed and inputs (the mission and tuning
   tests depend on it).
4. Units are metres, seconds, kilograms, radians; world +y is up; a vessel
   with `angle = a` points its nose along `(cos a, sin a)`; screen space is
   pixels with +y down.
5. A part's `id`, `category`, `width`, `height` and `mount` are frozen;
   `CATALOG`, `PALETTE_ORDER` and the test's `frozen` dict hold the same ids
   (`test_frozen_part_fields_are_untouched`).
6. System tables list parents before children (`test_tree_shape_and_lookup`).
7. `Body.terrain` is the single truth for collision and drawing.
8. Saves never stop the game: `SaveStore` never raises and every loader is
   tolerant.
9. Scripted runs, tests and `--fresh` never touch `saves/` (unless
   `FAR_LANTERN_SAVES` is set); story flights never touch free flight's
   records.
10. No script or test opens a visible window.
11. The UI is drawn on one integer grid with theme roles; no literal colours,
    no antialiasing, no alpha fades in UI code.
12. Player-facing text lives in `strings.py`, the story scripts and
    `story/text.py`, with the listed data-row exceptions.
13. `tools/smoke.py` stays green with any switch off. pytest is meant to as
    well, but today 16 menu tests assume `STORY_MODE` and one workshop test
    assumes `FLIGHT_CLOCK` ([13.1](#131-the-switches)); a new test should
    skip or adapt when its switch is off.
14. A story, played by someone new, fits in five minutes
    (`RUN_TIME_MAX_S`; `story_smoke.py` fails a timed run over it).
15. The scripts name no real person, place, programme or date
    (`story_lint.py`).

## 19. Gotchas

Things that look simple and are not. Each one has cost someone time.

**Time**

- **Two clocks.** `scene.update(dt)` gets real seconds; the sim runs in sim
  seconds (`world.time`, which warp and slow motion scale). Particles,
  exhaust and the goal clock follow sim time (`sim_dt = world.time - before`);
  the camera, the HUD, toasts and clouds follow real time. A story's clock
  is spent only in flights, with sim seconds; scenes hold it.
- **`renderer.begin_frame(camera, time, sun)` wants real seconds**
  (`session.clock`), or clouds race under warp.
- **Goal times count warp.** The Moon's par is 20:00 and Mars's 12:00:00 of
  sim time, far less of real time to fly. That is the design (DECISIONS entry 31).

**Simulation**

- **Use `world.state()` for orbit maths**, not `vessel.x, vessel.vx`: the
  stored velocity is half a step behind the position (leapfrog).
- **`place_*` and `load_design` emit no events, repack the parachutes and
  clear planned failures.** Inject a failure after placing, and with an
  absolute time (`world.time + delay`). A preset that should wake a world or
  raise a card must queue its own `SimEvent` in `scene.pending_events`.
- **Edit the vessel by hand, then call `world.invalidate_prediction()`**, or
  the cached prediction (and a rails plan) is stale.
- **Edit `Body.terrain` in place, then `body.refresh_terrain()` and
  `renderer.set_terrain(body.id, body.terrain)`.** Each scene builds its own
  `SolarSystem` in `enter()`, so anything that changes a world (craters, say)
  must be kept in the session and re-applied, as `Discoveries.load` does for
  awake worlds.
- **`vessel.design` is a copy and changes** with staging, damage and the
  escape tower. `scene.design` is the rocket that was launched; B and R use
  that one.
- **Free flight is always the Solar System (`sol`).** `FlightScene.enter` calls
  `generate_system(seed)` with the default system. Red Dust's system only
  exists inside story mode (through `StoryDirector.build_world`) and the
  story backdrops.
- **Debris never changes body** and at most 24 pieces exist; the oldest go.
- **An engine with any part within one cell below its nozzle is blocked.**
  The workshop does not warn when that part is a decoupler (the engine is
  meant to light after staging).
- **Side parts only grip sideways.** A fin is not held by a part above or
  below it.

**Scenes and the App**

- **A scene that switches scene from its own `update` must return at once**;
  it has already been exited.
- **Do not clear the UI surface in a scene**, and always end `draw` with
  `renderer.end_frame(ui)`.
- **Held keys in scripts** need a stand-in for `pygame.key.get_pressed`;
  posting KEYDOWN does not hold a key. Writing `scene.steer` does not work
  (the controls overwrite it every frame); writing `scene.throttle` does.
- **F12 always writes into `<project>/captures/`**, even in a scripted run.
  Use `app.save_frame(path)` in scripts.
- **`FAR_LANTERN_SAVES` in the environment makes scripted runs write saves**
  there. Unset it (`env -u FAR_LANTERN_SAVES ...`) for checks.
- **Esc takes two presses** in free flight and the workshop, one in a story
  scene, and two to quit from the menu (DECISIONS entry 72). In a played
  flight the first Esc pauses (entry 71); a scripted run pauses only when
  it asks (`AppOptions(pause=True)`), so a script's first Esc in a flight
  shows the note as before. Scripts that expect the old one-press quit
  will land on the menu.
- **`app.switch(app.opening_scene())` opens the menu now**, not the pad.
- **`--scene story_flight` cannot start on its own**: it needs a run.
  Start story flights with `--story NAME` or `story_flow.start_story`.
- **One window size per run.** K and every layout are computed once; there
  is no live resize.
- **`gc.collect()` runs on every scene change.** Switching scenes every
  frame would be slow.

**Story mode**

- **Story flights fly in a sandbox session.** Anything a story flight writes
  to `scene.session` is lost on purpose. To keep something across a run, put
  it in `StoryState` (it is saved with the run) or `StoryProgress`.
- **Radio knots run on the run's real state**: a `@set` in a radio knot
  changes the story's variables (`abort_misses` relies on this).
- **The story scene re-enters on every hand-back** from a flight (a new
  `Backdrop`, about 40 ms), on a still frame.
- **`tools/story_smoke.py` reads `StoryScene` internals** (`scene.player`,
  `scene.type`, `scene.card`). Renaming them breaks the smoke.
- **The lint bans real-world names and dates anywhere in a script**,
  comments included, with one exemption under `# DEDICATION` (or `# DRAFT`) in
  the dedication knot. A banned word in a new line fails `pytest` too
  (`test_the_script_parses_and_lints_clean`).
- **Rewording a design sentence in `design.py` can silently drop a
  workshop leader**: `build_info.WARNING_TARGETS` finds parts by keywords in
  those sentences. The note is still listed; only its arrow goes.
- **Theme role names are strings in the story casts.** Renaming a role in
  `theme.py` breaks `stories/*.py` (a test names the missing roles).
- **`game/ui/story_card.py` is not the card on screen.** `StoryScene` draws
  `dialogue.Card`. Change that one, or wire `StoryCard` in.

**Workshop and UI**

- **A new part can move the workshop's keys.** Keys follow
  `style.CATEGORIES`, then `PALETTE_ORDER` within a category, and the first
  `WS_SPRUE_MAIN` (10) parts get 1-9 and 0; the rest Shift with 1-9 (nine
  slots).
- **The UI's words come in through `labels`**; the UI cannot import
  `strings.py`. A new label goes in `style.LABELS` with a default and, if it
  is worded for the game, an override in `strings.HUD_LABELS` or
  `BUILDER_LABELS`.
- **The workshop backdrop is always the daytime pad at `t = 0`**, a pale
  sky, so the workshop puts its words on paper plates
  (`builder_overlay.plate_text`), never straight on the sky.
- **Files are kept near 400 lines.** When one grows past that, the pattern
  is a new helper module beside it (`hud_draw.py`, `builder_sheet.py`,
  `story_stage.py`, the world mixins), not a longer file.

## 20. Recipes for common changes

Each recipe lists every file to touch. Finish every recipe with
`.venv/bin/python -m pytest tests -q` and
`.venv/bin/python tools/smoke.py --out DIR` (and `tools/story_smoke.py` if
story mode could be affected), then look at a hidden screenshot of what
changed. Record a changed decision in `docs/DECISIONS.md`.

### 20.1 Add a part

1. `game/sim/parts.py`: a `PartDef` row in `CATALOG` (choose an existing
   `category` so `style.CATEGORIES` places it) and its id in `PALETTE_ORDER`.
2. `tests/test_sim_design.py`: add the id with `(category, width, height,
   mount)` to the `frozen` dict in `test_frozen_part_fields_are_untouched`.
3. `game/art/`: a `draw_<id>(canvas)` in `stack_parts.py`, `side_parts.py`
   or `safety_parts.py` and its entry in `STACK_DRAWERS`, `SIDE_DRAWERS` or
   `SAFETY_DRAWERS` (optional at first: a placeholder is drawn). Check with
   `tools/parts_sheet.py`.
4. If it needs new behaviour: a new `PartDef` field (default off), the
   physics in `vessel.rebuild` / `flight.py` or a new feature mixin wired
   through `features.py`, new event kinds in `events.EVENT_KINDS` and
   `EVENT_DATA`, a key (recipe 20.10) and strings (`strings.py`, "Parts").
5. The workshop picks it up by itself (`build_info.part_infos`); check the
   keys did not move in a way that matters, and that the menu's "In the box"
   count (computed from the catalogue) still fits.
6. Docs: re-paste PHYSICS.md's tables (`tools/sim_report.py --markdown`),
   and fix part counts in README.md, `game/scenes/README.md`,
   `game/art/README.md`.

### 20.2 Add or retune a world

1. `game/sim/system_gen.py`: one `BodySpec` row in `SYSTEM` (or
   `RED_DUST`), parents before children. `kind` must be in
   `game.visuals.VISUAL_KINDS`; a new kind needs a branch in `make_visual`
   and possibly in `body.frag` (GRAPHICS.md, "A new world kind").
2. A new planet or moon: update `test_tree_shape_and_lookup`
   (`tests/test_sim_system.py`).
3. `game/content/strings.py`, "The hook": an awaken line for its id
   (`awaken_line` falls back to its kind).
4. If it should be a goal, recipe 20.4. If it is landable and dormant, the
   wake progress count ("1 of N worlds") grows by itself.
5. Re-paste PHYSICS.md's system tables. Retuning radius, gravity or air
   changes the measured pars in `content/tuning.GOAL_TIMES` and the mission
   times in `tests/test_sim_missions.py`; re-measure.

### 20.3 Add a solar system

1. `game/sim/system_gen.py`: a new tuple of `BodySpec` rows with exactly one
   root (`parent=None`) and one `home=True` that orbits the root directly
   (the world clock needs that), then a `SystemDef(name, bodies, pad_angle,
   pad_height, sites, dormant)` entry in `SYSTEMS`. A site named `base`
   makes the flight and story scenes draw the Mars base there
   (`flight_view.has_base`).
2. `game/sim/missions.py`: a `MissionStart` for any mission that flies there.
3. A story `Flight.system` can then name it. Free flight will not use it
   unless `FlightScene.enter` is changed to choose a system (it calls
   `generate_system(seed)`), and the workshop (`BuildScene.enter`) likewise.
4. `tools/sim_report.py` reports every system in `SYSTEMS`.

### 20.4 Add a free-flight goal

1. `game/content/goals.py`: a `Goal(id, kind, body, via)` row in `GOALS`
   (picker order). Kinds `orbit`, `home`, `land`, `wake` are understood by
   `GoalTracker.note`; a new kind needs code there.
2. `game/content/tuning.py`: `GOAL_TIMES[id] = (par, tier2, tier3)` in sim
   seconds, measured with the autopilots (`fly_to_orbit`, `fly_transfer`,
   `fly_landing`) and given a fair margin; write the measurements in the
   comment like the others.
3. `game/content/strings.py`, "Be Fast": `GOAL_NAMES`, `GOAL_BLURBS`,
   `GOAL_EPITHETS` (three, each starting "the "), `GOAL_HINTS`.
4. `tests/test_content_goals.py` checks every goal has times and wording.

### 20.5 Add a report rule

1. `game/content/report.py`: a `Rule(id, test, note)` in `CRASH_RULES` or
   `LANDED_RULES`; its position is its priority.
2. If the test needs a new fact: a field on `FlightSummary` and how
   `FlightRecorder` fills it (`telemetry.py`), and any threshold as a
   `REPORT_*` in `content/tuning.py`.
3. `game/content/strings.py`: an entry with the same id in `REPORT_CRASH` or
   `REPORT_LANDED`: two different causes, a real hint of more than 20
   characters, an epithet starting "the ", only the `{body}`, `{legs}` and
   `{bare}` fields.
4. A crash rule also goes in the order list of
   `test_priority_order_of_the_crash_rules` (`tests/test_content_report.py`).
5. Update the table in `game/content/README.md`.

### 20.6 Add a story

1. `game/content/story/stories/<id>.py`: a module that builds `STORY =
   Story(...)` (cast, beats, quests, sites, endings, radio knots, places,
   demos, rules), like `red_dust.py`; add it to `_MODULES` in
   `stories/__init__.py`.
2. `game/content/story/tuning.py`: `RUN_TIME_S`, `CLOCK_S`, `CLOCK_WARN_S`,
   `CLOCK_DANGER_S`, `BEAT_BUDGET_S`, its sites.
3. `game/content/story/text.py`: `STORY_TITLES`, `STORY_BLURBS`,
   `CLOCK_LABELS`, `CLOCK_OUT_LABELS`, `CAST_NAMES`, `CAST_ROLES`,
   `QUEST_TITLES`, `QUEST_TEACHES`, `OBJECTIVES`, `ENDING_TITLES`,
   `ENDING_LINES`, `DESIGN_NAMES`, `SITE_NAMES`, and `FAIL_HINTS` for any new
   reason.
4. `game/content/story/scripts/<id>.story`: the dialogue (format in the
   story README); `tools/story_lint.py` until it is clean.
5. `game/sim/missions.py`: a mission design and `MISSION_STARTS` entry if
   it flies a rocket that does not exist yet (and its name in
   `text.DESIGN_NAMES`).
   A story that teaches with flights (as Round Before Tea does) can use the
   teaching objective kinds (`lean`, `steering`, `engine_off`, `cut`,
   `warp`, `map`, `deorbit`, `ease`), give each step a call-out
   (`Objective.callout`, a new `text.CALLOUTS` entry needs a row in
   `CALLOUT_BINDINGS` in `tests/test_story_tutorial_engine.py`, and a step
   that can wait needs a `text.CALLOUT_WAITS` label), add `stalled:<id>`
   helper lines, put `adrift` in `fail_on`, and set
   `warp_spends_clock=False` on a flight that teaches time warp. Quest ids
   must be unique across stories: the director keys some behaviour by quest
   id (`CREW_BOARDING`, `START_STEERING`, `WARP_TO_HIGH_POINT`,
   `CHUTE_STEERING`).
6. `game/scenes/story_stage.py`: a `Look` in `PLACES` for every
   `(story, place)` its `@backdrop` uses, and a `DEFAULT_BACKDROP`. New
   `@demo` names need drawing in `story.py` / `story_stage.py`; a new
   portrait style needs `game/ui/portraits.py`.
7. `game/scenes/story_overlay.py`: only if it has a storm-like clock
   (`STORM_SITES`).
8. `tools/story_smoke.py`: add its runs to `RUNS` (choices, ending, timed).
9. `game/content/story/lint.py`: add any real-world names the story must
   never use to `BANNED_TERMS`.
10. Check: pytest (the scripts tests parse, lint, walk every path and play
    every ending), `tools/story_smoke.py`, and a hidden `--story <id>`
    screenshot.

### 20.7 Add a scene

1. `game/scenes/<name>.py`: a class with the five `Scene` methods
   (subclass `BaseScene`), optionally `notify` and `on_escape`.
2. `game/app.py`: add `"<name>": "game.scenes.<name>:<Class>"` to `SCENES`
   (it then also appears in `--scene`).
3. Enter it with `app.switch("<name>", **kwargs)`; read and write shared
   state through `app.session`, never module globals.
4. In `draw`, do not clear `ui`; finish with `renderer.end_frame(ui)`.
   Release GPU sprites in `exit`.
5. Add it to `tools/shots.py` if it should be screenshotted, and to the
   scenes table in `game/scenes/__init__.py`'s docstring and README.

### 20.8 Add a config switch

1. `game/config.py`: the switch in the right section, with a comment saying
   what on and off mean.
2. Guard the feature at its few call sites; code that may run before the
   switch exists reads it with `getattr(config, "NAME", default)` (as
   `story_mode_on` and `GoalTracker` do).
3. Make pytest and `tools/smoke.py` pass with it off, alone and with the
   others off; teach `smoke.py` what the switch promises when off (its
   docstring lists the existing ones).
4. Document it: the switch table in AGENTS.md section 4 (CLAUDE.md imports
   AGENTS.md), README.md's "Changing direction", the switch tables in
   [explanation.md](explanation.md) 18.1, [design.md](design.md) 16 and
   section 13.1 here, and a DECISIONS entry.

### 20.9 Add a sound

1. `game/audio/oneshots.py`: a builder `name(sr, rng) -> np.ndarray` (see
   `snuff` for the pattern: `dsp.Shot`, bursts, sweeps, envelopes,
   `_done`), and its entry in `builders()`.
2. `game/audio/tuning.py`: its peak level in `ONESHOT_PEAK` (this table is
   also `game.audio.SOUND_NAMES`).
3. Play it from a scene: `self.audio.play("name", volume)`; a reaction to a
   sim event goes in that event's `on_<kind>` in `flight_effects.py`.
4. Check: `tools/audio_check.py --out DIR` (limits on peak, DC, seams;
   writes a WAV) and `tests/test_audio_bank.py`. A continuous layer is a
   builder in `loops.py`, a name in `tuning.LAYERS`, and a gain law in
   `mixing.LayerMixer`.

### 20.10 Add or change a key binding

Since Stage 7.5 a key is an action's default. To change a default key or pad
button, edit the action's row in `game/input/defaults.py` (`KEYBOARD`, and
`PAD` for both pad families); `tests/test_input_bindings.py` rejects a key
bound twice in one context and checks every default cap. A new action needs
its id in `game/input/actions.py` (in one context), rows in `KEYBOARD` and
`PAD`, its branch in the scene's `act`, a line in `strings.ACTION_LABELS`
(the Controls page) and, if a hint cap names it, a `CAP_ACTIONS` entry. A
player changes their own keys on the Controls page. The table below is where
each context's actions are carried out:

| Where | What to edit |
|---|---|
| Flight | the action's branch in `FlightControls.act` (or `update` for a held one); add it to `PILOT_KEYS` if it means "I am flying"; the old tuple at the top of `game/scenes/flight_controls.py` mirrors the default. `tests/test_sim_keys.py` checks the tuples and the App's keys |
| A story flight | `StoryDirector.handle_event` may swallow it (crewed flights, the hint card); `RETRY_KEYS`, `SKIP_KEYS` |
| Report card | `DISMISS_KEYS` in `flight_report.py` |
| Workshop | `BuilderUI._key` in `game/ui/builder.py`; Tab in `BuildScene.handle_event` |
| Menu | `MenuScene._key` (`DIGITS`, arrows, Enter, Backspace) |
| Story scene | `StoryScene._key` |
| App | Esc, F3, F12 in `App._handle_event` |

Then the key caps the player reads: `strings.HINTS_PAD`, `HINTS_FLIGHT`,
`HINTS_CRASHED`, `OPENING_HINT`, `HINT_CHUTE`, `HINT_ESCAPE`,
`REPORT_HINTS_*`, the UI's `style.LABELS`, the story's call-outs
(`text.CALLOUTS`), and the controls tables in README.md and
`game/scenes/README.md` (`tools/controls_table.py --markdown` prints them).
Sentences and the `.story` scripts name a key as a key word,
`{key:ACTION}`, and follow by themselves; the story lint refuses a bare key
name.

### 20.11 Add a sim event

1. Emit it from the sim with `self._emit("kind", **data)`; give it `x`, `y`,
   `body` if it happens at a place.
2. `game/sim/events.py`: add it to `EVENT_KINDS` and document its data keys
   in `EVENT_DATA`; list it in PHYSICS.md section 9.
3. React to it: an `on_<kind>` in `EventReactions` (`flight_effects.py`), a
   note in `FlightRecorder.note` if the report should know, a trigger
   moment or objective in `quests.py` if a story should.

### 20.12 Add a particle effect

1. `game/render/particles.py`: a new list of layer dicts in `BURSTS` (the
   keys the existing ones use: `n`, `speed`, `life`, `size`, `c0`, `c1`,
   `drag`, `shape`, `pattern`, `palette`...). Colours are linear and may be
   above 1 to bloom.
2. Emit it with `particles.emit_burst(x, y, vx, vy, "kind", scale)` from
   the scene (usually `EventReactions._burst`).
3. Check with `tools/render_showcase.py` or a hidden preset screenshot.

### 20.13 Add a HUD readout

1. `game/ui/state.py`: a `HudState` field with a default that means "hide
   it".
2. `game/scenes/hud_feed.py`: fill it in `fill_hud` (or `fill_clock`).
3. `game/ui/hud_draw.py` (and `hud.py`'s `_layout` / `_bake` if it needs
   room): draw it with kit pieces; its measures in the `HUD_*` block of
   `style.py`; a label in `style.LABELS`.
4. Check at the three sizes (`tests/test_ui_hud_pixels.py` holds the pixel
   grid; `tools/ui_sheet.py --only hud`).

## 21. Where the older documents disagree with the code

Found while writing this file. The code is right in every case. Most of
these are documents written before the menu, story mode, the Be Fast clock
and the Sprue and Decals interface landed.

Checked again on 2026-11-28, when the documents were brought up to date
with the late HUD and story changes: every **document** row below has since
been fixed (README.md, ARCHITECTURE.md sections 2 and 4, the scene and UI
READMEs, STORY.md, the docstrings of `stories/frost_morning.py` and
`stories/red_dust.py`). The code docstrings still say what the table says:
`game/content/story/clock.py`, `tools/smoke.py` and
`game/scenes/flight_controls.py`. The table is kept as the record. (A later
check, when the tutorial was added, found the `clock.py`, `tools/smoke.py`
and `flight_controls.py` rows fixed too; what lags now is listed in
[AGENTS.md](../../AGENTS.md) section 11.) The "code" column is the code as it
was then: since then the clocks were shortened (02:30, 03:45, 03:30, Stage 3),
`generate_system`'s default became `system="sol"` (Stage 2) and there are
seven scenes (`controls`, Stage 7.5c).

| Document | Says | The code |
|---|---|---|
| README.md | "there are no image, font or audio files"; "The opening. No menu. Pad, one key, liftoff"; "Eleven parts"; "There is no gentle way home. There are no parachutes"; Esc quits; pytest "about 15 s" | One font file is bundled (`assets/fonts/`). The game opens on the menu. 14 parts, including a parachute and an escape tower. Esc offers the menu, a second Esc goes there. 985 tests took 35 s to a minute here |
| CLAUDE.md, as it was before 2026-11-28 (it now imports AGENTS.md, which is current) | four switches (`HOOK_AWAKEN`, `HOOK_LANTERN`, `FLIGHT_REPORT`, `COLD_OPEN`); fonts "from the system-font chains"; the tuning-file list | Six switches (also `FLIGHT_CLOCK`, `STORY_MODE`). The bundled Jersey 10 is first in every chain; system fonts are the fallback. Story numbers are in `game/content/story/tuning.py`, and several scenes and UI files keep their numbers in a table at the top of the file |
| docs/ARCHITECTURE.md section 2 | "The UI never imports the sim" and `game/ui` imports only `config`, `theme` | True for the sim, but `game/ui/dialogue.py` and `evidence.py` import `game.content.story` |
| docs/ARCHITECTURE.md 4.1 | `World(system, design)`, `generate_system(seed)`, the old event list | `World(system, design, *, start_time=0.0)`, `generate_system(seed, system="tarn")`, eight more event kinds (parachute, escape, failure, breakup) |
| docs/ARCHITECTURE.md 4.4, 4.6, 4.7 | the old `Hud` and `BuilderUI` APIs; `--scene {build,flight}`; Esc quits; `Session` without `records`, `goal_id`, `stories`, `story` | `Hud.occupied()`, `reveal`; `BuilderUI.set_goals`, `set_note_targets`, `notify`, `menu_enabled`; six scenes, `--story`; the Esc rule; the new session fields |
| game/scenes/README.md | "There are two scenes"; the leg is "click-only"; a plain start opens the pad; Esc quits | Six scenes; the second sprue's parts are Shift + 1-9; a plain start opens the menu; Esc offers the menu |
| game/ui/README.md | "no image or font files"; a files table without `kit.py`, `stencil.py`, `hud_draw.py`, `hud_parts.py`, the builder helpers, `menu.py`, `dialogue.py`, `portraits.py`, `evidence.py`, `story_card.py`; layout by `style.scale_for` | One bundled font; those files exist; layout is in logical pixels on the K grid |
| The docstrings of `game/content/story/clock.py`, `stories/frost_morning.py` and `stories/red_dust.py`; docs/STORY.md | "DAWN IN 05:00" (STORY.md also "DAWN IN 04:30"), "STORM IN 04:00"; STORY.md: "nothing is playable yet" | `tuning.CLOCK_S`: 225 s (03:45) and 270 s (04:30); both stories play end to end |
| README.md "Changing direction", Add a part | a drawer goes in `STACK_DRAWERS` or `SIDE_DRAWERS` | also `SAFETY_DRAWERS` (`game/art/safety_parts.py`), which `bake.DRAWERS` merges |
| `tools/smoke.py` docstring | "The four switches in game/config.py may be off" (it then names five, not `FLIGHT_CLOCK`) | Six switches; the smoke prints `SMOKE OK` with all six off (checked 2026-11-28) |
| Build reports (story engine) | clock warnings at 90 s (Frost) and 75 s (Red) | `tuning.CLOCK_WARN_S`: 60 s for both |
| `game/scenes/flight_controls.py` docstrings | "The App itself keeps Esc (quit)"; E: "the escape_fired event does the rest (particles, sound)" | Esc offers the menu. `EventReactions` has no `on_escape_fired`; the E handler toasts and plays `stage` itself |
| Build reports (card) | the story card is `game/ui/story_card.py` | `StoryScene` draws `dialogue.Card`; `story_card.py` is tested but not used |
| Build reports (director) | "Until game/app.py lists story_flight, the real game skips story flights" | `story_flight` is in `SCENES` |

