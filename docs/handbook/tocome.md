# Features to come

Every feature still to build, specified so that an engineer or a coding
agent who has never seen the project can pick one up and finish it without
asking. Written on 2026-11-28 against the code as it stood that day.

The code is the final word. Each item starts with an audit of what already
exists, because parts of several features are already built, and because
other agents were changing the interface, the toasts and the menu flow while
this was written. Read the item's "Status today" and then the code before you
start: if the code has moved on, the code wins and this document should be
corrected in the same change.

How to work on this project at all (commands, rules, sharing files with
other agents, and what "done" means) is in [AGENTS.md](../../AGENTS.md),
sections 5, 8 and 9. This document does not repeat it. It adds, for each
feature, the files, the design, the checks and the questions.

## Contents

1. [How to use this document](#1-how-to-use-this-document)
2. [What exists today](#2-what-exists-today)
3. [Foundations that several features share](#3-foundations-that-several-features-share)
   - [F1. The App overlay: one layer above every scene](#f1-the-app-overlay-one-layer-above-every-scene)
   - [F2. Settings: a saved document and an Options page](#f2-settings-a-saved-document-and-an-options-page)
   - [F3. Input actions: one table of bindings](#f3-input-actions-one-table-of-bindings)
4. [(a) Instructions (a tutorial) and an About page](#4-a-instructions-a-tutorial-and-an-about-page)
5. [(b) Game controllers, including the PS5 DualSense](#5-b-game-controllers-including-the-ps5-dualsense)
6. [(c) The controls pane](#6-c-the-controls-pane)
7. [(d) Music](#7-d-music)
8. [(e) Now-playing decals with album art](#8-e-now-playing-decals-with-album-art)
9. [(f) Sound effects](#9-f-sound-effects)
10. [(g) Saving properly, and a more fluid game](#10-g-saving-properly-and-a-more-fluid-game)
11. [What the project already knows it needs](#11-what-the-project-already-knows-it-needs)
12. [Order of work, and what can run in parallel](#12-order-of-work-and-what-can-run-in-parallel)

## 1. How to use this document

**Each feature has the same parts:** status today, why, what the player
experiences, design, technical plan, acceptance criteria, tests and
hidden-run checks, risks and open questions, estimate, dependencies.

**Names.** A path, class, function or constant written plainly exists today.
One marked **(new)** is proposed here and does not exist yet. Proposed names
are suggestions; keep them unless you have a reason, and if you change one,
change it here too.

**Estimates** are for one coding agent working steadily, including tests,
hidden screenshots at three sizes and the document updates that AGENTS.md
section 9 requires. "Person" time is what only a human can do: listen, play
with a real controller, review facts, approve wording.

**Open questions** are for the user. Do not guess an answer that changes
what the player sees or hears; build the part that does not depend on it and
ask.

**Where things go** (from [CLAUDE.md](../../CLAUDE.md) and AGENTS.md
section 5, summarised so the plans below make sense):

| Kind of thing | Where it goes |
|---|---|
| Words the player reads | `game/content/strings.py` (one new section per feature, appended at the end). Story dialogue stays in `.story` scripts; story labels in `game/content/story/text.py` |
| Colours and fonts | Roles in `game/theme.py`; never a literal |
| Cross-module numbers and feature switches | `game/config.py`, in a section named after the feature |
| A module's own numbers | Its tuning file: `game/scenes/tuning.py`, `game/content/tuning.py`, `game/audio/tuning.py`, `game/ui/style.py`, `game/art/style.py`, the tables at the top of `game/render/particles.py`. A new package gets its own `tuning.py`; add it to the list in CLAUDE.md and AGENTS.md |
| State that outlives a scene | `app.session` (`game/scenes/session.py`) |
| Anything theme or hook dependent | `game/content/`, behind a switch in `game/config.py` |
| Pure logic | Somewhere it can be tested headless: `game/sim`, `game/content`, or a pygame-free helper |

**Shared files are hot.** Nearly every feature below needs a small edit in
`game/content/strings.py`, `game/config.py`, `game/app.py`,
`game/scenes/tuning.py` or `game/ui/style.py`. Two agents
editing one file, in one checkout or on two branches, can still lose work or
conflict. Follow
AGENTS.md section 8 exactly (re-read, then one small unique edit), and see
section 12 for which items can run together.

**Status words** used in the audit: *exists* (built and wired),
*partly* (some of it is built), *missing* (nothing yet).

## 2. What exists today

Audited by reading the code and running the game hidden on 2026-11-28.

| User's item | Status | What exists, and where | What is missing |
|---|---|---|---|
| (a) Tutorial | Partly: the flying lessons exist, as a story | **Round Before Tea** (DECISIONS entry 46), the menu's kit 0 (`config.TUTORIAL`, `game/scenes/menu_kits.py`), highlighted for a first-time player: a third short story on the story engine whose two flights are the lessons, one key a step with its own call-out, ticked on the real state (`game/content/story/steps.py`), a radio helper line when a step stalls (`stalled:<id>`), the hint card and `R` after a crash, faster time that stops itself before the high point, and a clock that counts real seconds. Section 4.1 has the detail. Also: the cold open: a first-time player's FREE FLIGHT starts on the pad with one call-out, "Space: Light the engine" (`FlightScene._opening`, `flight_view.draw_opening_callout`, `strings.OPENING_HINT`), and since 2026-12-04 the same plate carries on through the climb, numbered steps 2 to 4 (lean, engine off, nose flat, coast, burn flat at the top, in orbit: `game/scenes/flight_callouts.py`, `strings.FLIGHT_STEPS`, DECISIONS entry 77), and step 5, `C` Parachute, on any free flight falling with a packed parachute toward a world with air. A long safe coast says once a flight that time can be hurried (`strings.COAST_HINT`, `game/scenes/flight_nudges.py`, DECISIONS entry 78). The key strip on the bottom edge for the first `HINT_FLIGHTS` = 3 flights of a run, K (or F1) to hide it or pin it back (`game/scenes/tuning.py`, `strings.HINTS_PAD`, `HINTS_FLIGHT`, `HINTS_CRASHED`); it folds away `HINT_FOLD_SECONDS` = 20 s after liftoff and stays off the map unless pinned (DECISIONS entry 39). The flight card's cause and real hint (`game/content/report.py`). The workshop's numbered notes with leaders to the parts they mean (`game/scenes/build_info.py`). Story flights' call-outs for throttle, steering, the tower (E), the parachute (C) and the landing site, and the hint card after a miss (`game/scenes/story_overlay.py`, `Overlay._callouts`, `Overlay._card`) | Nothing teaches the workshop, staging, the map, a trip to a moon or the escape tower. No blinking key on a stall, no "Watch it once", no skipping a step, no index page or sheet stamps (section 4.1). In free flight the E key is never shown, even on a rocket that carries an escape tower (`strings.HINT_ESCAPE` is used only by `story_overlay.py`); `C` shows only as step 5's plate |
| (a) About page | Missing | The only mention of the real event is the dedication at the end of Frost Morning, the `credits` knot of `game/content/story/scripts/frost_morning.story`, under its `# DEDICATION` comment (approved 2026-11-29) | An About page; credits for the font and the tools |
| (b) Controller | Built (Stage 7.5b), cut down | PlayStation and Xbox pads, plugged in at any time (`game/input/pad.py`, `app.pads`); the last device used decides every key hint's pictures and every key word (`game/input/device.py`, `game/ui/glyphs.py`, `game/content/key_words.py`); the workshop on a pad (`game/scenes/build_pad.py`); `config.CONTROLLER`; `tools/pad_smoke.py`. Section 5 | Rumble, the light bar, the touchpad, the Options page's controller settings, a grid-cell pointer (the pause exists: Options holds a flight, `game/pause.py`, DECISIONS entry 71). Nothing tried on a real pad |
| (c) Controls pane | Built (Stage 7.5c), cut down | The Controls page (`game/scenes/controls.py`, `game/ui/controls.py`): C on the lid; every control in Keyboard, PlayStation and Xbox tabs, changed in place (a clash swaps), Button pictures, Reset; saved in `saves/controls.json`. One table of controls behind it (F3, `game/input/`) | Opening it from the pause plate (it has no Controls or Options row); a generated page of the same tables for the README (`tools/controls_table.py --markdown` prints them) |
| (d) Music | Partly: bundled tracks, by the person's plan | Six bundled MP3 tracks (`assets/music`), streamed one at a time: which plays where is `pick_track` in `game/music.py` (the menu, workshop and free flight, each story, a failed flight, Frost Morning's ending and dedication, a lost ending); `game/music_player.py` plays them and carries a track on where it was left when the game comes straight back to it within two minutes (DECISIONS entry 76). Music on or off on the lid (M). The synthesised sounds are tuned to the tracks' key, E flat (DECISIONS entry 75). While a flight is paused (DECISIONS entry 71) the App sets the mixer's `paused`, which ducks the ambience and the orbit tones (`DUCK_PAUSED`); the streamed track plays on through an Esc pause and pauses only when the window is left (`App.step`). | Crossfades (a change is a cut and a 1.2 s fade in), ducking under dialogue, the engine and the orbit tones, volume sliders. Nobody has listened to the mix |
| (e) Now playing | Built, cut down | `game/ui/now_playing.py`: a pixel plate with the track's art, drawn over every scene in the top right and placed clear of each scene's own pieces (`now_playing_space` in `game/music.py`; the workshop's sheet, sprue and mat since 2026-12-03). Shown when a new track starts, not when a track resumes; a notice for a track that has stopped slides away | The two-note sound, the decal sliding off its backing, waiting for a quiet moment, the controller notice on the same plate. At 1280x720, 1024x576 and 1920x1080 the workshop has no room for it, so it is not shown there |
| (f) Sound effects | Partly | 21 synthesised one-shots (`game/audio/oneshots.py` `builders()`: `click`, `place`, `remove`, `error`, `launch`, `stage`, `booster_drop`, `touchdown_soft`, `touchdown_hard`, `crash`, `awaken`, `toast`, `relight`, `snuff`, `tick`, `rumble`, and from `oneshots_flight.py` `chute_open`, `escape_fire`, `escape_jettison`, `fuel_out`, `leak`) and the story murmur (`game/audio/murmur.py`), played from about 55 call sites. The parachute, the escape tower, a dry tank, Frost Morning's seal leak and an abandoned stack's break-up have sounds (`EventReactions` in `game/scenes/flight_effects.py`, DECISIONS entry 76) | Many moments are still silent or borrow a sound that does not fit; the table in section 9 lists them. A torn chute only errs from the key; falling debris is silent. Nobody has listened to any of it |
| (g) Saving | Partly | Three small JSON files, `saves/last_design.json`, `saves/progress.json` and `saves/controls.json`, written atomically and never raising (`game/saves.py` `SaveStore`); read leniently, so a bad part is left out (`Session.start`). Story progress has its own version number inside its slot (`game/content/story/records.py` `SAVE_VERSION = 1`, `game/content/story/state.py` `SAVE_VERSION = 2`). Scripted runs and `--fresh` keep saves in memory (DECISIONS entry 19). A packaged build keeps them, its F12 pictures and its crash notes in the player's application data folder (`game/paths.py`, DECISIONS entry 74) | A version on each file and migrations. A damaged file is skipped and then overwritten at the next save, so its contents are lost; there is no backup. No settings file. Only one paused story run across both stories: starting the other story replaces it (`story_flow.start_story` and `StoryProgress.current`) |
| (g) Fluid menus | Partly | The lid slides off and the camera eases into free flight; the workshop and the flight ease into each other; Esc twice reaches the menu from flight or the workshop (`App.escape`, `ESC_AGAIN_S` = 2.5 s); the story picker can resume a paused run or start it over (`MenuScene`, `RESTART_KEY`); a flight pauses on its first Esc or when the window is left, under a plate of choices (`game/pause.py`, DECISIONS entry 71); Esc on the lid asks once before quitting (entry 72) | No pause in the workshop or a story's talking scene (no clock runs there), and the pause plate has no Controls or Options row. Menu to story is a cut. Story scenes and story flights hand over with cuts. Esc leaves a story scene in one press but needs two elsewhere. No "Continue". No single place to see your progress |

## 3. Foundations that several features share

Three pieces of plumbing sit under most of the features. Build them first,
or build a feature's first version without them and fold it onto them later
(each feature says which).

```mermaid
flowchart LR
  F1[F1 App overlay] --> PAUSE[Pause sheet, g]
  F1 --> NOTICE[Now-playing decals, e]
  F1 --> PAGES[Controls, Options, About pages]
  F2[F2 Settings] --> OPT[Options page]
  F2 --> MUSIC[Music volumes, d]
  F2 --> ACC[Accessibility]
  F3[F3 Input actions] --> PAD[Controllers, b]
  F3 --> CTRL[Controls pane, c]
  F3 --> REMAP[Remapping]
  F3 --> TUT[Tutorial call-outs, a]
  F1 --> TUT
```

### F1. The App overlay: one layer above every scene

#### Status today

Missing. Each scene draws its own UI and ends its `draw` with
`renderer.end_frame(ui)` (ARCHITECTURE 4.6); the App draws only the F3
frame-time line, and draws it *before* the scene so the HUD covers it
(`App._draw_stats`). `App._draw_over` (the
renderer's `ui_hook`) draws the now-playing notice and the pause plate over
every scene; a shared layer for other pages is still missing.

#### Why

The pause sheet (g), the now-playing decals (e), controller notices (b) and
the Controls, Options and About pages (c, F2, a) must appear over whatever
scene is running, and must not be written five times.

#### What the player experiences

Nothing by itself. It is what lets a pause sheet rise over the flight, the
workshop or a story scene alike.

#### Design

The overlay owns three things, drawn in this order on top of the scene's UI:

```
scene UI (HUD, workshop panels, dialogue)          drawn by the scene
  notices: at most one decal, in the scene's slot  F1
  a page or the pause sheet                        F1
  (F3 frame times stay under the scene, as today)
```

#### Technical plan

| File | Change |
|---|---|
| `game/scenes/overlay.py` **(new)** | `Overlay`: pause state, the open page, the notice queue; `handle_event`, `update`, `draw` |
| `game/render/renderer.py` | One optional attribute, `ui_hook: Callable[[pygame.Surface], None] \| None = None`. `end_frame(ui)` calls `self.ui_hook(ui)` first when both are set. The renderer still imports no UI code |
| `game/app.py` | Create `self.overlay = Overlay(self)` after the session; set `self.renderer.ui_hook = self.overlay.draw`. In `step`, offer each event to `overlay.handle_event` before `_handle_event`; skip `scene.update(dt)` while `overlay.paused`; call `overlay.update(dt)` every frame |
| `game/audio/engine.py` | `AudioEngine.hold(dt)` **(new)**: replays the last `AudioState` given to `update` with `paused=True`, so the existing `DUCK_PAUSED` easing runs while the scene is frozen |
| `game/scenes/base.py` | Document the optional hooks below in the `Scene` protocol |
| `docs/ARCHITECTURE.md` | 4.2 (the renderer's new attribute), 4.6 (the overlay and the scene hooks) |

```python
# game/scenes/overlay.py (new)
@dataclass
class PauseItem:
    id: str              # "resume", "controls", "options", "restart", "workshop", "picker", "menu", "quit", or a scene's own
    key: str             # the key cap shown (from the bindings once F3 exists)
    label: str           # from strings.py
    leaves: bool = False # leaves the current flight or story beat: confirmed if settings ask for it

class Overlay:
    paused: bool
    page: str | None                       # "controls", "options", "about" while one is open
    def open_pause(self) -> None
    def open_page(self, name: str) -> None
    def close(self) -> None                # the page, else the pause sheet
    def notice(self, view: "NoticeView") -> None
    def handle_event(self, event: pygame.event.Event) -> bool   # True: used up
    def update(self, dt: float) -> None
    def draw(self, ui: pygame.Surface) -> None

# optional scene hooks (the App and the overlay look for them with getattr, as they do for notify and on_escape)
def pause_items(self) -> list[PauseItem]          # extra rows: the flight adds restart and workshop
def on_pause_item(self, item_id: str) -> bool     # act on one of its own rows
def notice_slot(self) -> pygame.Rect | None       # logical pixels where a notice may sit now; None = not now
def music_context(self) -> str                    # section 7
```

Rules:

- The scene keeps drawing while paused, so the frozen world stays visible
  behind the sheet. Everything that moves is advanced in `update`
  (particles, `session.clock`, the story clock), so skipping `update`
  freezes it. Check each scene for anything advanced in `draw`.
- `App.switch` closes the pause sheet and any page.
- Scripted runs (`--frames`, `--hidden`) behave the same; tools open the
  sheet with `app.overlay.open_pause()`.

#### Acceptance criteria

- With the overlay and nothing open, every existing hidden capture
  (`tools/shots.py`, `tools/smoke.py`, `tools/story_smoke.py`) is pixel
  identical to before, apart from film grain.
- A test page opened over each scene (menu, stories, build, flight, story,
  story_flight) draws on top of that scene's UI.
- While paused, `World.time`, `session.clock` and a story's clock do not
  advance.

#### Tests and hidden-run checks

- `tests/test_scenes_overlay.py` **(new)**: stand-in App and renderer (as
  `tests/test_menu.py` does); events are swallowed while a page is open;
  `scene.update` is not called while paused; `App.switch` closes the sheet.
- `tests/test_audio_engine.py`: `hold` on a disabled engine is a no-op and
  never raises.
- `main.py --preset orbit --frames 60 --hidden --screenshot <scratch>/o.png`
  before and after: compare.

#### Risks and open questions

- Some scene may animate in `draw`. Freeze a capture at frame N and N+60
  while paused and compare.
- The hook runs inside `end_frame`, after the scene's post-processing
  parameters are set; the overlay must not touch `renderer.flash` or
  `shake`.

#### Estimate and dependencies

Agent: 3 to 4 hours. Depends on nothing. Needed by (c), (e), (g) pause,
the About page, and F2's page.

### F2. Settings: a saved document and an Options page

#### Status today

Partly. The player can turn music on or off (`M` on the lid) and change every
control on the Controls page. The volume is set only in code (`AudioEngine.set_master`; default `config.AUDIO_MASTER_VOLUME` = 0.6).
Switches such as `HOOK_LANTERN` are for developers, not players.

#### Why

Music needs volumes (d), controllers need rumble and glyph choices (b),
accessibility needs reduced motion, palettes and text options (11.8), and
notices need an off switch (e). They all need one saved home and one page.

#### What the player experiences

An Options page, reached from the menu and from the pause sheet. Changes
apply at once (a volume slider plays a tick at the new level) and are kept
for the next launch.

#### Design

Sprue and Decals: a paper `kit.sheet` with registration marks, a stencil
heading, rows grouped under small roundels: Sound, Motion, Display, Help,
Controller. A volume is a hazard bar (`kit.hazard_bar`) of ten steps used as
a slider; an on/off is a tick box (`kit.tickbox`); a choice is a keycap row
with the chosen cap inked. The selected row has the decal fill and a notch
mark, as menu cards do (`game/ui/menu.py`). No hot red: nothing here is
burning.

#### Technical plan

| File | Change |
|---|---|
| `game/settings.py` **(new)** | `Settings` dataclass, defaults from `game/config.py`; `to_dict`, `from_dict` (never raises: unknown keys ignored, numbers clamped, wrong types replaced by defaults). Standard library and `config` only, like `game/saves.py` |
| `game/saves.py` | `SETTINGS = "settings"`, a third document name |
| `game/scenes/session.py` | `settings: Settings`, read in `Session.start`; `save_settings()` |
| `game/scenes/options.py` **(new)** | The page's logic (rows, keys, applying a change), opened by `Overlay.open_page("options")` |
| `game/ui/options.py` **(new)** | `OptionsUI(size).draw(surface, OptionsView)`; plain data in, like `game/ui/menu.py` |
| `game/app.py` | Apply settings at start (volumes to the audio engine) and whenever the page changes one |
| `game/content/strings.py` | Section "Options": row labels, choice names, the one-line explanations |
| `game/ui/style.py` | The page's layout numbers |
| `game/config.py` | Section "Settings": the defaults the dataclass reads (`AUDIO_SOUNDTRACK_VOLUME` from section 7, and so on) |

```json
{
  "format": "far-lantern/settings",
  "version": 1,
  "audio": {"master": 0.6, "soundtrack": 0.7, "sound": 1.0, "voices": 1.0, "notices": true},
  "motion": {"reduced": false, "shake": 1.0, "flash": 1.0},
  "display": {"palette": "standard", "text": "normal"},
  "help": {"key_hints": "auto", "confirm_leaving": true, "typing": "normal"},
  "controller": {"enabled": true, "rumble": 0.7, "glyphs": "auto", "lightbar": true},
  "bindings": {"keyboard": {}, "controller": {}}
}
```

`bindings` holds only the player's changes from the defaults (F3). The
envelope (`format`, `version`) is the one section 10 defines for every file.

Where each setting takes effect:

| Setting | Read by |
|---|---|
| `audio.master` | `AudioEngine.set_master` (exists) |
| `audio.soundtrack`, `sound`, `voices` | `AudioEngine.set_volume(group, v)` **(new)**, section 7 |
| `audio.notices` | `Overlay.notice` (section 8) |
| `motion.shake`, `flash`, `reduced` | `ScreenFeel` (`game/scenes/flight_effects.py`) scales `trauma` and `flash`; the lid, sheet and notice slides; see 11.8 |
| `display.palette` | Points `theme.ACTIVE` at another `Theme` and calls `game.ui.clear_caches()`; see 11.8 |
| `help.key_hints` | `FlightScene.enter` (`hints_on`): auto (today's rule), always, never |
| `help.confirm_leaving` | R, B and Menu mid-flight (section 10.3) |
| `help.typing` | Story typing speed (`TYPE_CPS` in `game/scenes/story.py`): normal, slow, instant |
| `controller.*` | Section 5 |
| `bindings` | F3 |

#### Acceptance criteria

- Every row changes something visible or audible at once, and the change is
  in `settings.json` after the page closes (on a run given `saves_dir=`).
- A `settings.json` with garbage in every field loads as the defaults and
  never stops the boot.
- Scripted runs keep settings in memory (DECISIONS entry 19 still holds).
- The page reads at 1024x576, 1280x720 and 1920x1080, every row reachable
  by keys alone and by mouse.

#### Tests and hidden-run checks

- `tests/test_settings.py` **(new)**: defaults; round trip; clamping;
  junk input; unknown keys kept out.
- `tests/test_content_session.py`: settings load with the session and save
  separately from progress.
- `main.py --scene options --frames 30 --hidden --screenshot ...` at three
  sizes, once `options` is a scene name (a `MenuScene` subclass that opens the
  page on enter, as `StoryPickerScene` opens the picker).

#### Risks and open questions

- Fullscreen and window size: the layout is fixed per window size
  (`game/scenes/README.md`, "Known limits"; the "Ground rules" in
  `game/ui/README.md`), so a size change means rebuilding every widget.
  Offer it only as "takes effect next launch", or leave it out. **Question:
  is a fullscreen option wanted for the jam?**

#### Estimate and dependencies

Agent: 5 to 7 hours. Depends on F1 for the page (the data part does not).

### F3. Input actions: one table of bindings

**Built in Stage 7.5 (2026-11-28 and 29), cut down for the jam:** F3, (b)
and (c), in three parts ([docs/IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md),
Stage 7.5). The code is `game/input/` (actions, defaults, `Bindings`, the
pads, the last device used), `game/ui/glyphs.py` (button pictures),
`game/content/key_words.py` (key words in sentences), `game/scenes/build_pad.py`
(the workshop on a pad) and the Controls page (`game/scenes/controls.py`,
`game/ui/controls.py`, `saves/controls.json`).
**Left out** (still to come, as specified below): rumble, the DualSense light
bar, the touchpad, a pause sheet (unplugging a pad mid-flight hands control
back to the keyboard with a note; it does not pause), the Options page and
the settings document (F2; the Controls page saves its own file instead),
and moving the workshop's pointer one grid cell per press (the stick moves it
freely). No real controller has been tried: a person still needs about 30
minutes with a PlayStation and an Xbox pad (the plan's Stage 7.5 says what
to check).

F3 itself is built as `game/input/` (Stage 7.5a): `actions.py`, `defaults.py`,
`bindings.py`. The plan below is how it was first specified, kept for its
reasoning; where it and the code differ, the code wins.

#### Status today (before Stage 7.5)

Missing as a table. Keys are scattered: tuples at the top of
`game/scenes/flight_controls.py` (`STEER_LEFT`, `THROTTLE_UP`,
`LAUNCH_OR_STAGE`, ...), `DISMISS_KEYS` in `game/scenes/flight_report.py`,
`BuilderUI.handle_event` and `_key` in `game/ui/builder.py` (G among them),
Tab in `BuildScene.handle_event`, `DIGITS` and the arrow keys in
`game/scenes/menu.py`, digits and Space in `StoryScene._key`, and Esc, F3 and
F12 in `App._handle_event`. The key caps the player reads are separate
literal strings (`strings.HINTS_*`, `OPENING_HINT`, `REPORT_HINTS_*`,
`style.LABELS`). Nothing checks that the two agree.

#### Why

A controller (b), a controls pane that can never drift from the real keys
(c), remapping (11.8) and tutorial call-outs that show the right key or
button (a) all need one source of truth.

#### What the player experiences

Nothing at first: every key does what it did. Then hints and call-outs show
a controller's buttons when one is in use, and the controls pane can rebind.

#### Design

An *action* is a named thing the player can do (`stage`, `steer_left`,
`map`). Each action has keyboard keys and controller inputs. Scenes ask
"was `stage` pressed?" or "how much is `throttle_up` held?" instead of
naming keys. Key caps and button glyphs come from the same table.

#### Technical plan

| File | Change |
|---|---|
| `game/input/__init__.py` **(new)** | The package: pygame, `config` and the standard library only. No ui, content or sim imports |
| `game/input/actions.py` **(new)** | Action ids by context, `DEFAULT_KEYS`, `DEFAULT_PAD`, which actions can be rebound, which count as "piloting" (today's `PILOT_KEYS`) |
| `game/input/bindings.py` **(new)** | `Bindings`: `keys(action)`, `pad(action)`, `pressed(event) -> list[str]`, `held(action, keys, pad) -> float` (0..1, analogue for sticks and triggers), `caps(action, device) -> list[str]` (cap text or glyph id), `rebind`, `conflicts`, `to_dict`, `from_dict` |
| `game/input/tuning.py` **(new)** | Dead zones, trigger thresholds, repeat rates, the rumble table (section 5) |
| `game/scenes/flight_controls.py` | Read actions instead of key tuples. Keep the module-level tuple names as aliases built from the bindings, so tests that read them (`tests/test_sim_keys.py` reads `DEPLOY_CHUTE`, `FIRE_ESCAPE` and `PILOT_KEYS`) keep working |
| `game/scenes/flight_report.py`, `game/scenes/menu.py`, `game/scenes/story.py`, `game/scenes/build.py` | The same, for their keys |
| `game/ui/builder.py` | Take a `keys: dict[str, tuple[int, ...]]` argument (plain data from the scene), since the UI may not import `game.input` |
| `game/content/strings.py` | `ACTION_LABELS: dict[str, str]` (what each action does, in words); the hint lists become lists of action ids (`HINT_ROWS_PAD`, `HINT_ROWS_FLIGHT`, ...). Keep `HINTS_*` until every user has moved over |
| `tools/controls_table.py` **(new)** | Prints the README controls tables from the bindings (`--markdown`), as `tools/sim_report.py --markdown` does for parts |
| `docs/ARCHITECTURE.md` | Section 2: the new package and its imports. CLAUDE.md and AGENTS.md: `game/input/tuning.py` joins the list of tuning files |

The actions, with today's keys (checked against the code):

| Context | Action id | Keys today |
|---|---|---|
| Flight | `steer_left`, `steer_right` | A, Left; D, Right (held) |
| Flight | `throttle_up`, `throttle_down` | W, Left/Right Shift; S, Left/Right Ctrl (held) |
| Flight | `throttle_full`, `engine_off` | Z; X |
| Flight | `stage` (lights the engine on the ground) | Space |
| Flight | `sas_cycle` | T |
| Flight | `warp_faster`, `warp_slower` | `.`; `,` |
| Flight | `map` | M |
| Flight | `zoom_in`, `zoom_out` | `=`, `+`, keypad `+`; `-`, keypad `-`; mouse wheel |
| Flight | `restart`, `workshop` | R; B |
| Flight | `hud`, `hints` | H; K, F1 (K since 2026-12-04, DECISIONS entry 79) |
| Flight | `parachute`, `escape_tower` | C; E |
| Card | `card_carry_on`, `card_again`, `card_workshop` | Space, Enter, keypad Enter; R; B |
| Workshop | `part_1` .. `part_10`, `part2_1` .. `part2_4` | 1-9, 0 (and keypad); Shift + 1-4 for the second sprue |
| Workshop | `mirror`, `goal_next`, `reroll_name`, `launch`, `put_away` | M; G; Tab; Enter; Esc |
| Menu | `menu_up`, `menu_down`, `menu_choose`, `menu_back`, `kit_1` .. `kit_9` | Up, W, Left; Down, S, Right, Tab; Enter, keypad Enter, Space; Esc (and Backspace on the picker); 1-9 and keypad 1-9 |
| Picker | `story_restart` | R |
| Story | `story_next`, `choice_1` .. `choice_9`, `story_again`, `story_menu` | Space, Enter; 1-9; R on the card; Enter or Space on the card |
| App | `pause` (today: Esc offers the menu), `frame_times`, `screenshot` | Esc; F3; F12 |

Rebinding covers the flight and workshop actions. Menu navigation, the
number keys on menus and the App keys stay fixed.

#### Acceptance criteria

- With the defaults, every key does exactly what it did (the existing tests
  and both smokes pass unchanged).
- A test fails if any key cap shown in a hint, call-out or card row is not
  bound to that action.
- `tools/controls_table.py --markdown` reproduces the controls tables; the
  README tables are pasted from it.

#### Tests and hidden-run checks

- `tests/test_input_bindings.py` **(new)**: defaults match the table above;
  `pressed` and `held`; a rebind round trip through `to_dict`/`from_dict`;
  conflicts found; caps follow a rebind.
- `tools/smoke.py` and `tools/story_smoke.py` unchanged and green.

#### Risks and open questions

- Many files change at once. Do it as one lane while nobody else is in
  `flight_controls.py`, `menu.py`, `story.py` or `builder.py`.
- `strings.HINTS_*` are read by tests and tools: grep before removing them.

#### Estimate and dependencies

Agent: 8 to 10 hours. Depends on nothing. Needed by (b), the generated
version of (c), remapping, and controller glyphs in (a).

## 4. (a) Instructions (a tutorial) and an About page

### 4.1 Instructions

#### Status today

**Partly built, as a story.** On 2026-11-28 the flying half of this plan was
built a different way: as a third short story, **Round Before Tea**, on the
story engine rather than a new `TutorialDirector` and sheets
([DECISIONS.md](../DECISIONS.md) entry 46). The engine already had the step
decal (the objectives decal with tick boxes), one call-out at a time on a
paper plate, radio lines, a kind hint card with `R`, a clock, endings, a
card, saved progress and a smoke run. The story, its numbers and every step
are in [STORY.md](../STORY.md#story-3-round-before-tea-the-tutorial-about-3-minutes);
the player's view is [explanation.md](explanation.md) section 11.6.

Free flight teaches a little too, since 2026-12-04. After the cold open's
Space, the same numbered plate carries on through the climb on the run's
first free flight from the pad: 2 lean over a little, 3 engine off,
4 turn the nose flat, coast to the top, burn flat at the top, in orbit,
engine off; and 5, the parachute (`C`), on any free flight falling with a
packed parachute toward a world with air
(`game/scenes/flight_callouts.py`, [DECISIONS.md](../DECISIONS.md) entry
77). A long safe coast at normal time says once a flight that time can be
hurried (`strings.COAST_HINT`, entry 78). Both keep to the key hints'
switch (`K`, or `F1`).

What of the plan below now exists, and where:

| Planned | As built |
|---|---|
| Kit 0 on the lid, selected on a first launch, not afterwards; key 0 | Yes: "LEARN TO FLY", small print "First flight, by radio", its run time as the note; highlighted while the player has never launched and never played or put down the tutorial (`menu_kits.first_launch`); `0` and keypad 0 in `DIGITS`. It is also kit 0 on the story picker. Enter or `0` starts the story at once |
| `config.TUTORIAL` (off: the game exactly as today) | Yes. Off: no kit 0, the picker without the tutorial, menu pixels identical to before (a test checks). The story, `--story round_before_tea` and the story smoke keep it |
| Sheet 1, Lift off, and sheet 2, Round Earth | As one flight, *Up and Round*: `Space`, `A` or `D` (25 degrees), `X` once HIGH passes 240 m, `T` to PROGRADE, `.` (it stops itself 2 s before the high point), `Z` to orbit. W and S, `,` and zooming out are not taught; the map is not either (below) |
| Sheet 4, Down on the Moon | Partly, as the second flight, *Down for Tea*: home to Earth rather than to the Moon, and with the parachute (`T` to RETRO, `Z` until the line dips, `X`, `C`, land under 6 m/s with a touch of `W`). The Moon does not wake |
| Steps ticked on the real event or state | Yes: new objective kinds in `game/content/story/steps.py` (`lean`, `steering`, `engine_off`, `warp`, `map`, `deorbit`) and `liftoff`. The tracker stays pygame-free; the map state is passed in by the director |
| One call-out at a time, the real key cap | Yes: `Objective.callout` names a `text.CALLOUTS` plate; the flight scene's SPACE plate stands aside while a step has its own. Tests check every key cap against `flight_controls.py` |
| A stall: one extra line that says how | Yes, at 13 s (8 s for `X`, 6 s for `C`): a `stalled:<id>` trigger plays a radio knot, counted in real seconds |
| A crash is part of the lesson | Yes: the hint card (with the tutorial's own lines) and `R` |
| Hot red never on tutorial furniture | Yes: the plates and the decal use the story overlay's inks |
| Tutorial flights in a sandbox, goal bests untouched | Yes: story flights already fly in `StoryFlow`'s sandbox session; firsts and woken worlds are not copied back (the open question below still stands) |
| `tools/tutorial_smoke.py` | Instead, two runs in `tools/story_smoke.py`: `tea_home` (the intended way, under 4 minutes) and `tea_out` |

**Still to do** from the plan below, if wanted:

- **Sheet 3, the workshop.** Nothing teaches building. It needs the
  `guide` hook in `BuildScene` from the technical plan; the story engine has
  no workshop beat, so this is new work either way.
- **The map step.** The engine has a `map` kind, but Earth's map is framed
  for the Moon's orbit, so Earth and the line are small. A map lesson wants
  a moon trip, or a map framing for the home world first.
- **Sheet 5, the safety kit** (the escape tower `E`). Frost Morning teaches
  it in its dawn launch.
- **The stall blink** (the call-out's key blinking after 8 s) and **"Watch
  it once"** (the autopilot flies the step after two failures).
- **"Skip this step" and "Leave the instructions"** rows: they need the
  pause sheet (F1, section 10.2). Today Esc saves the run and goes to the
  picker, as in any story.
- **The index page and the "SHEET DONE" stamps.**
- **Retiring the cold open** once the tutorial is done, and **counting the
  tutorial's firsts** in the real logbook: both questions below are still
  open. Finishing the tutorial does not set `seen_opening` today.
- **A person's playtest.** Every number (the 25 degree lean, the 240 m cut,
  the stop in faster time, the touch of `W`) was tuned on a scripted novice.

The rest of this section is the original sheet plan, kept for the parts
still to do. Where it says `game/content/tutorial.py`, `TutorialDirector`
and `tools/tutorial_smoke.py`, consider instead more teaching quests on the
story engine, which now has the kinds and the call-outs for them.

#### Why

Judges play with no instructions read (PRODUCT.md, "Operating Context"), and
the cold open only taught one key when this was written (it now carries on
through the climb: above). Reaching orbit needs a lean, a coast to
the high point and a prograde burn; landing needs retrograde and the landing
bar; the workshop's markers explain stability only if someone points at
them. The user asked for a tutorial that is helpful and comprehensive, but
not overbearing.

#### What the player experiences

On the very first launch the lid has a new first kit, **0: Instructions**,
already selected, with a line of small print ("Learn to fly, about four
minutes"). FREE FLIGHT and STORY sit under it, one key away; nothing forces
the tutorial on anyone. After it has been finished or left once, it stays on
the lid as kit 0, no longer selected.

Picking it opens an instruction sheet with numbered panels, as in a real
kit's booklet:

| Sheet | Teaches | Starts | About |
|---|---|---|---|
| 1. Lift off | Space, throttle W/S, lean A/D, steering help T, engine off X, a kind crash and its card, R to strike a match | The pad, the Starter | 60 s |
| 2. Round Earth | Lean over, the HIGH and LOW marks, coast with time warp `.`, prograde with T, full power Z for the burn that closes the orbit, the map M and zooming out (wheel, `-`), back to normal time `,` | The pad | 90 s |
| 3. The workshop | B to the workshop, pick a part (click or a number key), place, right click to remove, mirror M, the centre of mass and pressure markers, the notes, the next goal (G), a new name (Tab), LAUNCH | The workshop | 60 s |
| 4. Down on the Moon (optional) | Retrograde with T, the landing bar and its marker, legs, a soft landing; the Moon wakes | Low orbit round the Moon (as the `moon` preset) | 90 s |
| 5. Safety kit (optional) | The escape tower E and the parachute C | The pad, a rocket with both | 45 s |

Sheets 1 to 3 are the core, about three and a half minutes, inside the
project's 4 to 5 minute rule (DECISIONS entry 33). Sheets 4 and 5 are
offered at the end, not required.

How a step works, teaching by doing:

- A step decal at top left, under the world tag, lists the sheet's steps
  with tick boxes, like the story objectives decal.
- One call-out at a time points at the thing to use: the rocket, a readout,
  the HIGH mark, a sprue cell, a marker. Its key cap is the real binding
  (keyboard, or the controller's glyph once (b) lands).
- The step completes on the real event or state (the liftoff event,
  the throttle near half for a second, `sas_mode == "prograde"`, the
  `orbit_reached` event, a part placed). Its box is ticked in sprue ink, a
  soft sound plays, the next call-out appears.
- Stalled for 8 seconds: the call-out's key blinks. For 20 seconds: one
  extra line says how. After two failures of the same step (two crashes on
  sheet 2, say): the call-out offers "Watch it once" (the
  `GravityTurnAutopilot` flies that part, then hands back).
- Doing something else is fine. A crash is part of the lesson: the card
  shows, the call-out points at R.
- Never more than one call-out and one short line on screen; no text walls,
  no pauses to read, no dimming.
- Esc opens the pause sheet with two extra rows: "Skip this step" and
  "Leave the instructions". Progress is kept per sheet.

The cold open stays for players who go straight to FREE FLIGHT, and is the
same picture as sheet 1, step 1. A player who has finished sheet 1 could
skip the cold open; **question for the user** below.

#### Design

Sprue and Decals: the tutorial *is* the kit's instruction booklet.

- The index page is a `kit.sheet` with one panel per sheet: a circled sheet
  number, the sheet's name in stencil, a small drawn picture (the same
  pixel-art motifs as the album covers in section 8), and a tick when done.
- In play, the step decal uses the objectives look from
  `game/scenes/story_overlay.py` (`Overlay._objectives`): circled step
  numbers, tick boxes, one ink.
- Call-outs use `kit.Pen.callout` (circled number, leader, filled
  arrowhead), the same as the cold open and the story call-outs. The design
  review's fix 7 (one-ink lettering on a small pale strip) applies here too;
  check whether the fix workflow has landed it.
- A finished sheet gets a stamp ("SHEET DONE") in sprue ink, as the flight
  card stamps.
- Hot red only for what is acting now (the engine lit), never for the
  tutorial's furniture.

#### Technical plan

| File | Change |
|---|---|
| `game/content/tutorial.py` **(new)** | Pure data and rules: `Step` (id, sheet, action ids it teaches, a completion rule name, target name, stall and failure thresholds), `SHEETS`, `TutorialTracker` (fed sim events, `BuilderAction`s and a plain per-frame sample; returns step changes). No pygame, so it is tested headless like `game/content/goals.py` |
| `game/content/strings.py` | Section "Instructions": sheet names, step lines (each at most about 60 characters), stall lines, the lid card's words |
| `game/content/tuning.py` | `TUTORIAL_STALL_S = (8.0, 20.0)`, `TUTORIAL_WATCH_AFTER = 2`, per-step thresholds (half throttle band, lean angle) |
| `game/scenes/tutorial.py` **(new)** | `TutorialDirector`: implements the director hooks that `FlightScene` already calls on story mode's `StoryDirector` (`build_world`, `attach`, `handle_event`, `on_escape`, `update(dt, sim_dt, events) -> bool`, `draw_world`, `draw`, `fill_hud`, `exit`, `allows_toast(topic)` (called by `flight_effects.say` for every toast, without a fallback), `wants_opening_hint()` (called by `FlightScene._opening`), plus a `session`), so the flight scene needs no change for sheets 1, 2, 4 and 5. Owns the run across scenes, like `story_flow.StoryFlow` |
| `game/scenes/tutorial_overlay.py` **(new)** | The step decal, the call-out, the stamp. Reuse `story_overlay.py`'s pieces by copying their pattern first; folding both onto one `game/ui/steps.py` is a later tidy-up |
| `game/scenes/build.py` | One optional hook for sheet 3: `BuildScene.enter(..., guide=None)`; `_apply` tells `guide.on_action(action)`; `draw` calls `guide.draw(ui)`. Targets come from `BuilderUI.part_rect`, `button_rect` and `grid_to_screen`, which exist for this purpose (the UI README says "for tutorials") |
| `game/scenes/menu.py`, `game/ui/menu.py` | Kit 0 on the lid (`MenuItem("tutorial", "0", ...)`), selected on a first launch; key 0 (add `K_0` and `K_KP0` to `DIGITS`) |
| `game/scenes/session.py` | `tutorial: dict` saved in `progress.json` (section 10) |
| `game/app.py` | `"tutorial": "game.scenes.tutorial:TutorialIndexScene"` in `SCENES` (the index page), so `--scene tutorial` works for captures |
| `game/config.py` | `TUTORIAL = True` (False: no kit 0, the game exactly as today) |
| `tools/tutorial_smoke.py` **(new)** | Plays every sheet hidden with scripted input (the recipe in "Driving the game from a script", `game/scenes/README.md`), saves a PNG per step, prints `TUTORIAL SMOKE OK` and each sheet's time |

The progress document:

```json
"tutorial": {"offered": true, "left": false, "sheets": {"liftoff": "done", "orbit": "started", "workshop": "new"}}
```

Tutorial flights run in a memory-only sandbox session, as story flights do
(`StoryFlow._sandbox`), so the goal bests are never touched and no clock is
shown (start the `GoalTracker` with `armed=False`). Whether the firsts and the
woken worlds are copied back to the real session at the end of each flight is
a **question for the user** below; build the copy behind one flag in
`game/content/tuning.py` so the answer is a one-line change.

#### Acceptance criteria

- First launch (`--fresh`): kit 0 is on the lid and selected. Second launch
  after leaving the tutorial: kit 0 is there and not selected. With
  `TUTORIAL = False` the lid is exactly as today.
- Each core sheet completes in under 90 s when played as intended by
  `tools/tutorial_smoke.py`; the three core sheets in under 4 minutes.
- At most one call-out and one step decal are on screen in every captured
  frame; none covers a readout the step is about.
- Comprehensive: every flight action in F3's table except `hud` and
  `hints` is taught by some step of sheets 1, 2 or 5, and every workshop
  action except the second sprue's keys and `put_away` by sheet 3. A test
  compares each step's action ids with F3's table.
- Leaving at any step returns to the menu with that sheet marked
  "started"; picking it again starts that sheet from its first step.
- No hot red on tutorial furniture (a pixel test, as
  `tests/test_ui_hud_pixels.py` does for the HUD).

#### Tests and hidden-run checks

- `tests/test_content_tutorial.py` **(new)**: each step's completion rule
  against hand-made events and samples; stall timers; the "watch it once"
  offer after two failures; the coverage test above.
- `tests/test_menu.py`: kit 0 present, selected on a first launch, absent
  with the switch off.
- `.venv/bin/python tools/tutorial_smoke.py --out <scratch>` prints
  `TUTORIAL SMOKE OK`; look at its PNGs at three sizes (`--size`).
- `tools/smoke.py` and `tools/story_smoke.py` stay green with
  `TUTORIAL = False`.

#### Risks and open questions

- **Should tutorial flights count?** (Still open: today they do not.) A
  first orbit flown in the tutorial is still a first orbit. Counting it is warmer; keeping it apart keeps the
  logbook "real". Recommendation: count firsts and woken worlds, not goal
  bests.
- **Should finishing sheet 1 retire the cold open?** (Still open: finishing
  Round Before Tea does not.) Recommendation: yes; FREE FLIGHT then opens the
  workshop, as for any returning player.
- **Are sheets 4 and 5 worth their time in the jam?** They can ship later.
- The workshop is mouse-first; sheet 3 must also work with keys alone (the
  number keys exist) and later with a controller cursor (section 5).
- The fix workflow reworked toasts and the key hints after this was
  written (one toast at a time, placed clear of the rocket; the key strip on
  the bottom edge: DECISIONS entries 37 and 39); a tutorial adds call-outs,
  so re-read the one-call-out rule in the design review (fix 4) before
  laying them out.

#### Estimate and dependencies

Agent: 14 to 18 hours for sheets 1 to 3 and the index; 5 to 7 more for
sheets 4 and 5 (the original estimate; sheets 1 and 2 and part of 4 now exist
as Round Before Tea, so what is left is mostly sheet 3, the stall blink,
"Watch it once" and the Skip and Leave rows). Person: one playtest by someone new to the game (30
minutes). Depends on F1 (the Skip and Leave rows), and on F3 only for
controller glyphs (keyboard caps can come from `strings.HINTS_*` first).

### 4.2 The About page

#### Status today

Missing. See the audit.

#### Why

The user asked for a page that explains the game and the real, tragic story
behind the inspiration for Frost Morning. It also gives the font licence and
the tools a proper credit, and gives judges the context of the jam.

**This changes a line the project drew.** [docs/STORY.md](../STORY.md),
"Drawn from, and the line we hold", says the only mention of the real event
is a short dedication in the credits. The About page names the event, the
crew and the engineers, outside the game's fiction. The story itself keeps
the line (no real names, likenesses, mission names, dates or vehicle shapes
in play). Record this as a DECISIONS entry once the user has approved the
copy.

#### What the player experiences

A small row on the lid, "About" (key A), opens a page in two parts. The
first is light and short: what the game is and how it was made. The second
is sober and set apart: what really happened, and why the story exists. The
page scrolls with Up and Down, the mouse wheel or the stick, and closes
with Esc. The real-story part is also reachable from the end of Frost
Morning: the credits knot already dedicates the story; the story card can
offer "About the real story" as one extra row.

#### Design

- The page is the back of the instruction booklet: a `kit.sheet`, one ink on
  paper, a stencil heading per part.
- The first part may smile, like the lid ("Ages 8 to 108").
- The second part drops every joke and every decoration: no hazard tape, no
  stickers, no hot red, no pictures of a shuttle or of people. A plain rule
  above it; the crew's names as a simple list. The tone is respectful,
  factual and brief.
- Nothing in the page imitates NASA's insignia or any real logo.

#### Technical plan

| File | Change |
|---|---|
| `game/content/strings.py` | Section "About": `ABOUT_GAME` (paragraphs), `ABOUT_CREDITS` (rows), `ABOUT_REAL_STORY` (paragraphs), `ABOUT_CREW` (rows), headings |
| `game/config.py` | `ABOUT_PAGE = True`; `ABOUT_REAL_STORY = False` until a person has checked every fact and approved the wording. With it False, the page shows only the first part |
| `game/scenes/about.py` **(new)** | Page logic (scrolling, keys); opened with `Overlay.open_page("about")`; an `AboutScene` (a `MenuScene` subclass that opens the page) so `--scene about` works |
| `game/ui/about.py` **(new)** | Lays the paragraphs out on the sheet with the pixel face; wraps with the same face it measures with (the design review's fix 2 found toasts that did not) |
| `game/scenes/menu.py` | The "About" row (`small=True`, key A) |
| `docs/DECISIONS.md` | An entry: the About page names the real event; why; how to reverse (`ABOUT_REAL_STORY = False`) |
| `docs/ROADMAP.md` section 7 | Add "a person has approved the About page" to the submission checklist |

#### Draft copy

Draft only. A person must check every fact against the sources listed after
it, and approve the wording, before `ABOUT_REAL_STORY` is set to True. The
bracketed marks [S1] to [S8] say which source each fact must be checked
against; they are not part of the copy.

> **About Far Lantern**
>
> Far Lantern is a small rocket-building game, made in a few days for a game
> jam whose theme was Be Fast. Build a model rocket on the launch pad, fly
> it round pocket-sized worlds with real orbits, and race the clock.
>
> The rockets, the worlds and the interface are drawn by code, and every
> sound effect is made by code. The typeface is Jersey 10, by The Soft Type
> Project Authors, used under the SIL Open Font License 1.1. The game is
> written in Python with pygame-ce, moderngl and numpy.
>
> [The music and its covers: who or what made them, and their licence, to be
> written by the user.]
>
> [How it was made, and who made it: to be written by the user, including
> any statement the jam asks for about AI assistance.]
>
> **The real story behind Frost Morning**
>
> Frost Morning is made up. Tarn, the lantern-folk and the Long Lantern do
> not exist. The lesson it carries comes from a real loss.
>
> On 28 January 1986 [S1], the Space Shuttle Challenger broke apart 73
> seconds after lifting off from the Kennedy Space Center in Florida
> [S1, S2]. All seven of its crew died [S1]:
>
> - Francis R. (Dick) Scobee, commander
> - Michael J. Smith, pilot
> - Judith A. Resnik, mission specialist
> - Ellison S. Onizuka, mission specialist
> - Ronald E. McNair, mission specialist
> - Gregory B. Jarvis, payload specialist
> - Sharon Christa McAuliffe, payload specialist, a schoolteacher chosen to
>   teach lessons from space [S1, S3]
>
> It was the coldest morning on which a shuttle had ever been launched:
> about 2 °C (36 °F) [S2]. The shuttle's solid rocket boosters were built in
> segments, and rubber rings, called O-rings, sealed the joints between them.
> In the cold the rubber stiffened and could not spring back quickly enough
> to keep a joint sealed as it flexed at ignition [S2, S5]. Hot gas escaped
> through a joint on the right-hand booster, and that led to the break-up
> [S2].
>
> The danger was known. Seals on earlier flights had come back scorched and
> eroded, worst of all after the coldest launch before this one, a year
> earlier [S2, S6]. On the night before the launch, engineers at the company
> that built the boosters, Morton Thiokol, argued that it was too cold to
> fly and recommended waiting for warmer weather [S2]. Roger Boisjoly and
> Allan McDonald were among those who spoke up [S2, S4, S7]. Under pressure
> to keep to the schedule, the company's managers reversed the engineers'
> recommendation, and the launch went ahead [S2].
>
> A presidential commission, chaired by William P. Rogers, investigated
> [S2]. At one of its public hearings the physicist Richard Feynman, a
> member, squeezed a piece of the seal rubber in a small clamp, put it in a
> glass of iced water, and showed that it did not spring back [S2, S5]. The
> commission found that the failed seal caused the accident, and that the
> decision to launch was flawed: the people who made it had not been told of
> the engineers' objection or of the history of seal damage [S2]. The
> sociologist Diane Vaughan later described how small departures from the
> design, once survived, had come to be accepted as normal [S6].
>
> No shuttle flew again for more than two and a half years, until the
> boosters' joints had been redesigned [S1]. The crew's families founded the
> Challenger Center to carry on the crew's work in education [S3].
>
> Frost Morning asks you to do what those engineers tried to do: show all
> the evidence, clearly, and argue for patience. In the game you can win
> the argument. Be fast, so that the people in charge do not have to be.
>
> This page is dedicated to the seven crew of Challenger, to the engineers
> who warned about the cold, and to everyone who speaks up when it is hard
> to.

#### Facts to verify, and the sources to check them against

Checked on 2026-11-28 with a web search (summaries of these sources, not a
full reading): the date, 73 seconds, the seven crew and their roles [S1];
the 36 °F launch air temperature, the January 1985 launch's calculated seal
temperature of 53 °F (air about 62 °F), Thiokol's 53 °F recommendation and
its reversal [S2]; Feynman's clamp and iced-water demonstration [S5];
Vaughan's 1996 book and term. Everything else in the draft is still
unchecked, and the page still needs a person's review before it ships.

| Mark | Source (primary unless stated) | Facts it must confirm |
|---|---|---|
| S1 | NASA History Office, "Challenger STS-51L Accident" pages and the STS-51-L mission record | Date; time to break-up (73 s); launch site; the crew's names, spellings and roles; return to flight (STS-26, September 1988) |
| S2 | *Report of the Presidential Commission on the Space Shuttle Challenger Accident* (the Rogers Commission), volume 1, June 1986 | Launch temperature (36 °F); that it was the coldest launch; the right booster's aft field joint and its O-rings; the teleconference on the night of 27 January; the engineers' recommendation and its reversal by Thiokol's managers; the finding that the decision was flawed and that the decision-makers did not know of the objection or the seal history; the chairman's name |
| S3 | Challenger Center for Space Science Education, its own history page | That the families founded it, and when; Christa McAuliffe as the Teacher in Space |
| S4 | Allan J. McDonald with James R. Hansen, *Truth, Lies, and O-Rings* (University Press of Florida, 2009), a first-hand account | McDonald's part on the night before the launch |
| S5 | Richard P. Feynman, "Personal observations on the reliability of the Shuttle", Appendix F of the Rogers report; the transcript of the commission's public hearing of 11 February 1986 | The iced-water demonstration and what it showed |
| S6 | Diane Vaughan, *The Challenger Launch Decision* (University of Chicago Press, 1996), a scholarly secondary source | "Normalisation of deviance"; the history of seal erosion on earlier flights, including the cold launch of January 1985 |
| S7 | Roger Boisjoly's memo of 31 July 1985 and his testimony to the commission (in the report's hearing volumes) | His warnings and his part on the night before |
| S8 | U.S. House Committee on Science and Technology, *Investigation of the Challenger Accident* (1986) | A second official account to cross-check S2 |

Rules for whoever edits the copy: no quotation longer than a few words from
any source; no detail of how the crew died; no blame of named individuals
beyond what the commission found; British spelling; numbers in both units.

#### Acceptance criteria

- With `ABOUT_REAL_STORY = False` the real-story part is absent everywhere
  (page and story card row); a test enforces it.
- The page reads at three sizes; every line wraps inside the sheet; it
  scrolls to the end by keys, wheel and stick.
- A person has signed off the copy, and the DECISIONS entry exists, before
  the switch is turned on.

#### Tests and hidden-run checks

- `tests/test_about.py` **(new)**: the switch hides the second part; every
  paragraph wraps inside the sheet at 1024x576 (measured with the face that
  draws it).
- `main.py --scene about --frames 30 --hidden --screenshot ...` at three
  sizes, top and scrolled to the end.

#### Risks and open questions

- **Approval of the change to the line in STORY.md**, and of the copy.
- **How it was made**: the user writes the team and AI-assistance lines; the
  jam's rules may require specific wording (unread, ROADMAP section 1).
- **Should the crew be named?** Recommended: yes, as a memorial does; it is
  outside the fiction. The user decides.

#### Estimate and dependencies

Agent: 3 to 4 hours. Person: 1 to 2 hours checking facts against the
sources, plus the approval. Depends on F1 for opening the page over the menu
(a plain scene works without it).

## 5. (b) Game controllers, including the PS5 DualSense

**Built in Stage 7.5 (2026-11-28 and 29), cut down for the jam:** F3, (b)
and (c), in three parts ([docs/IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md),
Stage 7.5). The code is `game/input/` (actions, defaults, `Bindings`, the
pads, the last device used), `game/ui/glyphs.py` (button pictures),
`game/content/key_words.py` (key words in sentences), `game/scenes/build_pad.py`
(the workshop on a pad) and the Controls page (`game/scenes/controls.py`,
`game/ui/controls.py`, `saves/controls.json`).
**Left out** (still to come, as specified below): rumble, the DualSense light
bar, the touchpad, a pause sheet (unplugging a pad mid-flight hands control
back to the keyboard with a note; it does not pause), the Options page and
the settings document (F2; the Controls page saves its own file instead),
and moving the workshop's pointer one grid cell per press (the stick moves it
freely). No real controller has been tried: a person still needs about 30
minutes with a PlayStation and an Xbox pad (the plan's Stage 7.5 says what
to check).

#### Status today (before Stage 7.5)

Missing in the game. What the installed libraries offer was checked by
running Python in the project's venv on 2026-11-28 (no controller was
connected, so nothing was tried on hardware):

| Checked | Result |
|---|---|
| Versions | pygame-ce 2.5.8, SDL 2.32.10, Python 3.12.2 |
| `pygame._sdl2.controller` | Present: `Controller`, `get_count`, `init`, `get_init`, `is_controller`, `quit`. `pygame.init()` does not initialise it (`get_init()` is False after it); call `pygame._sdl2.controller.init()` |
| `Controller` methods | `get_axis`, `get_button`, `rumble(low_frequency, high_frequency, duration)`, `stop_rumble`, `set_led(color)`, `name`, `id`, `attached`, `as_joystick`, `from_joystick`, `get_mapping`, `set_mapping` |
| `pygame.joystick.Joystick` | Also has `rumble`, `stop_rumble`, `set_led`, `get_power_level`, `get_guid`, `get_instance_id` |
| Events | `CONTROLLERDEVICEADDED`, `CONTROLLERDEVICEREMOVED`, `CONTROLLERDEVICEREMAPPED`, `CONTROLLERBUTTONDOWN`, `CONTROLLERBUTTONUP`, `CONTROLLERAXISMOTION`, `CONTROLLERTOUCHPADDOWN`, `CONTROLLERTOUCHPADMOTION`, `CONTROLLERTOUCHPADUP`, `CONTROLLERSENSORUPDATE` |
| Constants | Buttons A 0, B 1, X 2, Y 3, BACK 4, GUIDE 5, START 6, LEFTSTICK 7, RIGHTSTICK 8, LEFTSHOULDER 9, RIGHTSHOULDER 10, DPAD_UP 11, DPAD_DOWN 12, DPAD_LEFT 13, DPAD_RIGHT 14; `CONTROLLER_BUTTON_MAX` is 21, so SDL's MISC1 (15, the DualSense microphone button) and TOUCHPAD (20, the touchpad click) are reachable as plain numbers although pygame names neither. Axes LEFTX 0, LEFTY 1, RIGHTX 2, RIGHTY 3, TRIGGERLEFT 4, TRIGGERRIGHT 5 |
| SDL's own mapping data | The bundled SDL has "PS5 Controller" mappings and knows "DualSense Wireless Controller" and "DualSense Edge Wireless Controller" by name |
| SDL hints present in the library | `SDL_JOYSTICK_HIDAPI_PS5`, `SDL_JOYSTICK_HIDAPI_PS5_RUMBLE`, `SDL_JOYSTICK_HIDAPI_PS5_PLAYER_LED`, `SDL_JOYSTICK_HIDAPI_PS4_RUMBLE`, `SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS`, `SDL_GAMECONTROLLERCONFIG` |
| Posting synthetic events | `pygame.event.post` of `CONTROLLERBUTTONDOWN` (`instance_id`, `button`), `CONTROLLERAXISMOTION` (`instance_id`, `axis`, `value`) and `CONTROLLERDEVICEADDED` (`device_index`) works and they read back intact, so tests and smokes can drive a "controller" with none connected |

Not available through pygame-ce: the DualSense's adaptive triggers, its
haptic patterns beyond two-motor rumble, and enabling the gyro. Leave them
out.

#### Why

Many players prefer a pad, and a rocket game suits one: analogue steering,
triggers for throttle, rumble at liftoff. The user named the PS5 controller.

#### What the player experiences

Plug in a controller (USB or Bluetooth) at any time. A small decal says it
is ready, with its name. Every hint, call-out and card row swaps its key
caps for that controller's button glyphs, drawn in the game's pixel style.
Touch the keyboard and they swap back. Unplug it mid-flight and the game
pauses. Rumble follows the engine and the knocks. The DualSense's light bar
glows the colour of the lantern flame and dims as the candle burns down.

Proposed mapping (SDL names the face buttons by position: A is the bottom
one, Cross on a DualSense):

| Context | Action | Controller | DualSense | Xbox |
|---|---|---|---|---|
| Flight | Steer | Left stick X (analogue); D-pad left and right | Left stick, D-pad | Left stick, D-pad |
| Flight | Throttle up, down (held, rate follows the pull) | Right trigger, left trigger | R2, L2 | RT, LT |
| Flight | Light the engine, or let go of a stage | A | Cross | A |
| Flight | Full power | Y | Triangle | Y |
| Flight | Engine off | B | Circle | B |
| Flight | Steering help | X | Square | X |
| Flight | Slower, faster time | Left, right shoulder | L1, R1 | LB, RB |
| Flight | Zoom | Right stick Y | Right stick | Right stick |
| Flight | Map | BACK; on a DualSense also the touchpad click | Create, touchpad | View |
| Flight | Escape tower | D-pad up | D-pad up | D-pad up |
| Flight | Parachute | D-pad down | D-pad down | D-pad down |
| Flight | Hide HUD, key hints | Right stick click, left stick click | R3, L3 | RS, LS |
| Flight | Back to the pad, workshop | From the pause sheet (no button, so they are never pressed by accident) | | |
| Any | Pause | START | Options | Menu |
| Card | Carry on, fly again, workshop | A, Y, B | Cross, Triangle, Circle | A, Y, B |
| Workshop | Move the grid cursor (one cell per press, repeats when held) | D-pad, left stick | | |
| Workshop | Previous, next part on the sprue | Left, right shoulder | L1, R1 | LB, RB |
| Workshop | Place; remove (or put the part away) | A; B | Cross; Circle | A; B |
| Workshop | Mirror; new name | X; Y | Square; Triangle | X; Y |
| Workshop | Point at anything else (buttons, the goal arrows) | Right stick moves a pointer; A clicks | | |
| Workshop | LAUNCH | Right trigger pulled fully | R2 | RT |
| Menu, pages | Move, choose, back | D-pad or left stick, A, B | | |
| Story | Next line; pick a choice | A; D-pad up and down, then A | | |

The GUIDE (PS) button is left alone: the system may own it.

Rumble, as `(low motor, high motor, milliseconds)` at full strength,
multiplied by the setting:

| Moment | Rumble | Where it is triggered |
|---|---|---|
| Liftoff | 0.6, 0.2, 400 | `EventReactions.on_liftoff` |
| Engine, continuous | low = 0.1 + 0.3 x rumble, high 0.05, 120 ms renewed every 100 ms | `ScreenFeel.rumble` (already computed each frame in `FlightScene.update`) |
| Stage, booster away | 0.3, 0.6, 120; 0.2, 0.4, 100 | `on_staged`, `on_booster_dropped` |
| Touchdown | low = min(1, 0.05 x speed), 0.1, 150 | `on_touchdown` |
| Part lost | 0.4, 0.5, 150 | `on_part_destroyed` |
| Crash | 0.9, 0.6, 500 | `on_crash` |
| Escape tower | 0.5, 1.0, 300 | `on_escape_fired` **(new handler)** |
| Parachute opens | 0.4, 0.1, 250 | `on_chute_open` **(new handler)** |
| A world wakes | three soft pulses: 0.2, 0, 120, 200 ms apart | `EventReactions.announce` |
| Abort window, each second | 0, 0.3, 40 | story director's abort pips |

#### Design

Glyphs are drawn in code, in the kit's pixel grid, the same height as a
keycap (`kit.KEY_H`) so a glyph can stand anywhere a keycap stands (hints,
call-outs, card rows, the controls pane):

- PlayStation style: the four face symbols as simple one-ink shapes (a
  cross, a circle, a square, a triangle) inside a round cap; "L1", "R2" and
  so on as text in a shoulder-shaped cap; Create and Options as small pill
  caps with their names.
- Xbox style: A, B, X, Y letters in round caps; "LB", "RT", "View", "Menu".
- Generic: a round cap with a dot at the button's position (bottom, right,
  left, top).
- Sticks: a ring with "L" or "R" and a direction notch. D-pad: a plus with
  the used arm filled.
- No console maker's logo, colours or fonts. One ink on the decal colour,
  like every keycap.

The connected decal is a notice (section 8): the art slot shows a drawn
controller outline instead of an album cover.

#### Technical plan

| File | Change |
|---|---|
| `game/input/pad.py` **(new)** | `Pads`: initialises `pygame._sdl2.controller` (not in scripted runs), opens controllers on `CONTROLLERDEVICEADDED`, drops them on `CONTROLLERDEVICEREMOVED`; turns controller events into a `PadState` (sticks with dead zone, triggers 0..1, buttons, edges) **built from events only**, so tests can feed posted events; `family(name) -> "playstation" \| "xbox" \| "generic"`; `rumble(low, high, ms)` through a `RumbleSink` (a fake in tests); `set_light(rgb)` |
| `game/input/bindings.py` | Controller inputs for each action (F3), analogue `held` for sticks and triggers |
| `game/input/tuning.py` | `STICK_DEADZONE = 0.18`, `TRIGGER_DEADZONE = 0.05`, `LAUNCH_TRIGGER = 0.9`, `CURSOR_REPEAT = (0.30, 0.08)` (first, then every), `POINTER_SPEED`, the rumble table above |
| `game/ui/glyphs.py` **(new)** | `glyph(glyph_id: str, k: int) -> pygame.Surface` (cached), for ids such as `"pad:south"`, `"pad:r2"`, `"pad:dpad_up"`, in three families |
| `game/ui/kit.py` | `keycap(label)` draws a glyph when `label` starts with `"pad:"`, so every caller of `kit.keycap` and `Pen.callout` gets glyphs for free |
| `game/app.py` | Own a `Pads`; feed it every event; remember the last device used (keyboard or pad) for caps; pause on removal (through F1) |
| `game/scenes/flight_controls.py` | `update` adds the pad's analogue steer and throttle to the keys' (the sim already takes `input_steer` in -1..1, so analogue steering needs no sim change) |
| `game/scenes/flight_effects.py` | Rumble calls beside the existing sounds |
| `game/scenes/build_pad.py` **(new)** | The workshop's grid cursor and pointer: it turns pad input into the same pygame mouse events `BuilderUI.handle_event` already understands, at `BuilderUI.grid_to_screen` cell centres, so `game/ui/builder.py` changes only to draw a cursor frame |
| `game/content/strings.py` | `PAD_READY = "{name} is ready."`, `PAD_GONE = "Controller unplugged. Paused."` |
| `game/config.py` | `CONTROLLER = True` (False: the controller module is never initialised) |
| `main.py` | Only after the check in the risks below: before `pygame.init()`, set `SDL_JOYSTICK_HIDAPI_PS5_RUMBLE=1` with `os.environ.setdefault` (SDL reads its hints from the environment) |
| `tools/pad_smoke.py` **(new)** | Hidden: posts synthetic controller events through `App.step` to open free flight from the menu, light the engine with A, steer with the stick, open the pause sheet with START, and build a part in the workshop with the cursor; saves PNGs; prints `PAD SMOKE OK` |

Settings (F2): `controller.enabled`, `rumble` (0 to 1, default 0.7),
`glyphs` (auto, playstation, xbox, generic), `lightbar`.

#### Acceptance criteria

- With no controller, and with `CONTROLLER = False`, the game is exactly as
  today; all tests and smokes pass.
- `tools/pad_smoke.py` reaches every milestone (liftoff, a steer that
  changes the heading, the pause sheet, a placed part) and prints
  `PAD SMOKE OK`.
- Every hint, call-out and card row shows glyphs after a pad input and caps
  after a key press.
- Glyphs sit on the pixel grid at K = 2 and 3, one ink plus the cap colour
  (a pixel test, as for the HUD).
- A person confirms on a real DualSense, over USB and Bluetooth: buttons
  match the table, rumble works, the light bar follows the candle,
  unplugging pauses, plugging back in resumes control.

#### Tests and hidden-run checks

- `tests/test_input_pad.py` **(new)**: events to `PadState`; dead zones;
  trigger ramps; edge detection; hot-plug with a fake controller factory;
  rumble table scaled by the setting; nothing initialised in scripted runs.
- `tests/test_ui_glyphs.py` **(new)**: every glyph id bakes at K 2 and 3, on
  the grid, with the allowed colours only.
- `.venv/bin/python tools/pad_smoke.py --out <scratch>`.

#### Risks and open questions

- **No hardware here.** Everything about real pads is unverified until a
  person plugs one in.
- **Rumble over Bluetooth on a DualSense.** SDL has the hint
  `SDL_JOYSTICK_HIDAPI_PS5_RUMBLE` (present in this library). What its
  default is in SDL 2.32, and whether setting it changes the controller's
  behaviour in other apps until it is power-cycled, must be checked in SDL's
  own documentation for that version and on hardware before shipping.
- **macOS** may give the PS button to the system, and may ask for input
  monitoring permission for some pads. Test on the jam machine.
- **Glyph shapes.** The PlayStation face symbols identify buttons; drawing
  them plainly is common practice in games, but whether the jam page should
  name the brands is the user's call.
- **Several pads.** Recommendation: single player, any pad's input counts,
  rumble goes to the last one used.

#### Estimate and dependencies

Agent: 10 to 14 hours after F3. Person: about an hour with a DualSense (and
an Xbox pad if one is at hand). Depends on F3, F1 (pause on unplug, the
notice) and F2 (settings).

## 6. (c) The controls pane

**Built in Stage 7.5 (2026-11-28 and 29), cut down for the jam:** F3, (b)
and (c), in three parts ([docs/IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md),
Stage 7.5). The code is `game/input/` (actions, defaults, `Bindings`, the
pads, the last device used), `game/ui/glyphs.py` (button pictures),
`game/content/key_words.py` (key words in sentences), `game/scenes/build_pad.py`
(the workshop on a pad) and the Controls page (`game/scenes/controls.py`,
`game/ui/controls.py`, `saves/controls.json`).
**Left out** (still to come, as specified below): rumble, the DualSense light
bar, the touchpad, a pause sheet (unplugging a pad mid-flight hands control
back to the keyboard with a note; it does not pause), the Options page and
the settings document (F2; the Controls page saves its own file instead),
and moving the workshop's pointer one grid cell per press (the stick moves it
freely). No real controller has been tried: a person still needs about 30
minutes with a PlayStation and an Xbox pad (the plan's Stage 7.5 says what
to check).

What the Controls page does today: C (a small row over Quit) on the lid
opens it, on the tab of the device used last. Rows are grouped Flight,
Cards, Workshop, Story and Menus, each a key cap or button picture and a line
from `strings.ACTION_LABELS`; the menus' rows, the number keys and the game's
own keys (Esc, F3, F12) are shown but fixed. Enter (or Cross / A) on a row
waits 5 s for a new key or button; Esc or Options cancels; the game's own
inputs are refused; a clash swaps with a note. The pad tabs need a pad
plugged in to change anything, and carry the *Button pictures* row. *Reset to
defaults* ends every tab. Not built from v2 below: the "conflicts" list, a
pause sheet to open it from, and the generated README tables. Where this
section's v2 differs from what was built: a clash swaps the two controls
(with a note) instead of being marked with hazard tape, the bindings are
saved in their own `saves/controls.json` (there is no settings document,
F2), the tabs are devices (Keyboard, PlayStation, Xbox) rather than groups,
and the tests are `tests/test_controls_page.py`.

#### Status today (before Stage 7.5)

Partly: see the audit. No page lists every binding, and there is no pause
menu to open one from.

#### Why

Players look for controls before and during play; judges skim for them.
Today the full list exists only in README.md.

#### What the player experiences

"Controls" on the lid (key C) and on the pause sheet opens a page: every
binding, grouped by where it applies (Flight, Workshop, Cards, Menus and
story). Keyboard caps in one column; the connected controller's glyphs in
the next (or "no controller" in small print). Left and Right (or L1 and R1)
switch groups. Opened from pause, it starts on the group for the scene
behind it. Later (with F3) a row can be selected and rebound: "Press a
key", a clash is marked with hazard tape and must be resolved, and "Reset to
defaults" is the last row.

#### Design

The decal sheet itself: a waterslide decal sheet (`kit.decal`-coloured
paper) printed with rows of numbered decals, each a keycap or glyph and a
line of ink. Group tabs are sprue number tabs along the top. Hazard tape
marks a clash. The same keys-in-boxes style as the in-flight key strip
(`hud_parts.key_strip`), so the player recognises it.

#### Technical plan

Version 1 (without F3, about 3 hours): the page reads a static table,
`strings.CONTROLS` **(new)**: groups of `(key cap, what it does)` rows, the
same shape as `strings.HINTS_FLIGHT`. A test compares it with the key tuples
in `game/scenes/flight_controls.py`, `DISMISS_KEYS` and the menu's keys so
it cannot drift silently.

Version 2 (with F3): rows are generated from `Bindings` and
`strings.ACTION_LABELS`; rebinding writes `settings.bindings` (F2);
`strings.CONTROLS` is deleted.

| File | Change |
|---|---|
| `game/scenes/controls.py` **(new)** | Page logic: groups, scrolling, (v2) capture a key and check clashes; `ControlsScene` for `--scene controls` |
| `game/ui/controls.py` **(new)** | Draws the sheet from a plain `ControlsView` |
| `game/scenes/menu.py` | "Controls" row (`small=True`, key C) |
| `game/content/strings.py` | Section "Controls": group names, column heads, the capture prompt, the clash line |
| `game/ui/style.py` | Layout numbers |

#### Acceptance criteria

- Every binding in the game appears exactly once in the right group.
- Opened from the pause sheet in flight, the Flight group is shown first.
- Reads at three sizes; with a controller connected, the glyph column fills.
- (v2) A rebind takes effect at once, survives a restart, shows in hints and
  call-outs, and a clash cannot be saved.

#### Tests and hidden-run checks

- `tests/test_controls_pane.py` **(new)**: v1, the table matches the code's
  keys; v2, the rows equal the bindings, a rebind round trip, a clash
  refused.
- `main.py --scene controls --frames 30 --hidden --screenshot ...` at three
  sizes, each group.

#### Risks and open questions

- **Which keys open it.** C on the lid (nothing uses C there today) and a row
  on the pause sheet. In flight C is the parachute, so the pane is never a
  flight key.
- The lid is already full at 1024x576 (the menu build report: kit names
  fall to stencil 10 and "In the box" is hidden). Controls, Options and
  About must be small rows, perhaps on one line.

#### Estimate and dependencies

Agent: 3 to 4 hours for v1; 5 to 7 more for v2 with remapping. Depends on F1
(the pause sheet); v2 on F3 and F2.

## 7. (d) Music

#### Status today

Partly: see the audit. The person chose bundled tracks (option B below)
over synthesised music: six MP3s in `assets/music`, played by
`game/music.py` and `game/music_player.py` by the person's plan, and the
synthesised sounds were retuned to their key (DECISIONS entries 75 and 76).
The plan below for synthesised music was not built; its ducking and
crossfades are still to come.

#### Why

The user asked for music. Menus, the workshop and story scenes are quiet
today apart from a faint pad, and music is the cheapest way to make the
game feel finished and warm.

#### What the player experiences

A gentle soundtrack that knows where you are: a music-box theme on the lid,
something light and plucky in the workshop, a sparse, bell-like piece while
you coast in orbit or study the map, a cold, slow piece for Frost Morning
and a pulsing one for Red Dust. Changes of place crossfade on a bar line.
The music steps back when someone speaks, when the engine roars and while
the orbit tones are telling you how close you are to orbit. Three volume
sliders: Soundtrack, Sound, Voices (and the master).

#### The options

| Option | For | Against |
|---|---|---|
| **A. Synthesised in code** (recommended) | Keeps the project's rule that every sound is made by code (DECISIONS entry 9). Every track can be tuned to the same root in just intonation (`config.AUDIO_ROOT_HZ`, D3 when this was written; E flat 3 since 2026-12-03, to match the bundled tracks) as everything else, so the music can never clash with the orbit chord or the one-shots. No licences, no files, no approval needed. Deterministic | Nobody on the team can hear what the agent composes; quality is the risk. Needs a person's listening pass. More work |
| B. Bundled open-licence tracks (CC0 or CC-BY) | Human-made music, likely better | Breaks DECISIONS entry 9 (only one exception was approved, for the font). Needs the user's approval per file with name, source, size and licence, and the jam's rules on pre-made assets, which are unread (ROADMAP section 1). Tracks will be in other keys and fight the orbit tones. Size. Attribution on the About page |
| C. Both | A loader that takes either kind (a track's `source` is `"synth"` or a file name) | The work of both |

Checked for option B: after `pygame.mixer.init()` the bundled SDL_mixer
(2.8.2) lists only the WAVE, AIFF and VOC chunk decoders; after `Mix_Init`
with each codec's flag (called through ctypes) it adds FLAC, WavPack, MOD,
MP3, OGG, Opus and MIDI (and XMP among the music decoders) on this macOS
wheel, whose libraries (`libvorbis`, `libopus`, `libmpg123`,
`libFLAC`, `libxmp`) are in `pygame/.dylibs`. Not yet checked: that loading a
real `.ogg` with `pygame.mixer.Sound` works without that explicit call, and
the same on a Windows build. Try one file before approving any.

**Recommendation: A, with the loader shaped for C**, so a bundled track can
be added later by data alone if the user approves one.

#### Design

Contexts and playlists (titles are placeholders for the user to rename; they
live in `strings.py`):

| Context (from the scene) | Track | Character | Album art motif (section 8) |
|---|---|---|---|
| `menu`, `stories` | Box Art | Music box over a warm pad, 84 bpm | The pad at dawn, a rocket on it |
| `workshop` | Sprue and Glue | Plucked, woody, a little swing, 96 bpm; the `place` sound's timbre | A sprue with parts |
| `flight` while coasting, in orbit or on the map | Pocket Orbits | Very sparse bells, 72 bpm; yields to the orbit tones | A world with a dashed orbit |
| `flight` during powered ascent | none | The engine owns the launch, as the orbit tones already let it | |
| `story:frost_morning` scenes | Frost Morning | Slow, cold, a felted pluck and a drone, 60 bpm | A jar with a small blue flame, frost |
| `story:red_dust` scenes | Red Dust | Kalimba-like plucks and a soft shaker pulse, 90 bpm | A dome and a wave of dust |
| `story_flight:*` | none, or a low pulse | Leave the radio and the clock clear; **question** | |
| `tutorial` | Instructions Included | Music box, brighter, 88 bpm | A sheet with a circled 1 |
| Credits, About | Far Lantern | The main theme, fuller | The lantern |

The album, for the notice: one album for the whole game, a placeholder name
such as "Music for Model Rockets".

How it sounds against the rest:

- Every note comes from the root in just intonation, as the pad and the
  orbit tones do (`AUDIO_ROOT_HZ`: D when this was written, E flat since
  2026-12-03, the key of the bundled tracks).
- Ducking: under dialogue (story scenes while a line types), to 0.5; under
  the engine, by `1 - 0.5 x throttle x air`; while the orbit's uneasy
  intervals sound (`orbit_upper_*` above zero), to 0.3; paused, to 0.35 (the
  existing music duck); high warp, to 0.6 (the existing one). The chord that
  resolves the orbit can ride on top: it is in the same key.
- Crossfades wait for the end of the current bar (at most one bar of four
  beats: 2.5 s at 96 bpm, 4 s at 60 bpm), then take `MUSIC_CROSSFADE_S`
  (2.5 s) on the same S-curve the layers use, so volume steps never click
  (the audio README explains the mixer's 129 volume steps).

#### Technical plan

```
scene.music_context()  ->  App, each frame  ->  AudioEngine.set_music_context(ctx)
                                                   |
                    MusicMixer (pure: context, ducks, volumes -> gains)
                                                   |
       MusicPlayer: two reserved channels A and B, bar chunks queued with Channel.queue
                                                   |
       a worker thread renders chunks ahead with music.render_bars(track, bar, n, sr)
                                                   |
       AudioEngine.music_change() -> track id once, when a new track starts -> the notice (section 8)
```

| File | Change |
|---|---|
| `game/audio/music.py` **(new)** | Pure numpy: the composition. `render_bars(track_id, first_bar, count, sr) -> np.ndarray` (float stereo), deterministic for a track and bar; built from `dsp.pluck`, `dsp.tone`, `dsp.env_ad`, `dsp.env_asr`, `dsp.sweep` and the chorus helpers in `loops.py`. Notes that ring past a chunk's end are rendered with their tail, and the tail is carried into the next chunk (overlap-add), so a chunk join has no seam |
| `game/audio/music_player.py` **(new)** | `MusicPlayer`: two channels reserved after the layers (`set_reserved(len(LAYERS) + 2)`); keeps one chunk queued on the playing channel (`Channel.get_queue()` empty, then `Channel.queue(sound)`); a worker thread renders a few chunks ahead; crossfades bar-aligned; `take_change() -> str \| None` |
| `game/audio/mixing.py` | `MusicState` and `MusicMixer` **(new)**, pure and unit-tested like `LayerMixer` |
| `game/audio/engine.py` | Own a `MusicPlayer` when `config.MUSIC` is on and the engine is enabled. New extras: `set_music_context(ctx)`, `set_volume(group, v)` for `"soundtrack"`, `"sound"`, `"voices"`, `music_change()`. `stop_all()` must leave the music channels alone (`FlightScene.exit` calls it every time a flight is left; no other scene calls it today); add `stop_music(fade_ms)` for quitting |
| `game/audio/tuning.py` | `MUSIC_TRACKS` (id, tempo, bars, key, instrument recipe, seed, cover motif, `source`), `MUSIC_PLAYLISTS` (context to track ids), `MUSIC_CROSSFADE_S`, the duck values above, `MUSIC_CHUNK_BARS`, `MUSIC_RMS`, `MUSIC_CHANNELS = 2` |
| `game/content/strings.py` | Section "Music": `MUSIC_TITLES: dict[str, str]`, `MUSIC_ALBUM` |
| `game/config.py` | `MUSIC = True`; `AUDIO_SOUNDTRACK_VOLUME = 0.7` |
| Scenes | `music_context()` on `MenuScene` ("menu"), `BuildScene` ("workshop"), `FlightScene` ("flight", or "flight_burn" while the engine is lit in air), `StoryScene` ("story:<id>"), `StoryFlightScene` ("story_flight:<id>"), the tutorial ("tutorial") |
| `game/app.py` | Each frame, `audio.set_music_context(...)` from the scene; `audio.music_change()` to the notice |
| `game/audio/offline.py` | Mix a scripted flight with the music, for listening |
| `tools/audio_check.py` | `--music`: render each track's first minute to WAV and a spectrogram; check peak, DC, and continuity across chunk joins; time each chunk |

CPU: a chunk must render well inside its own length (target: under 5 % of
it) so the worker never falls behind; the main thread only queues. If a
chunk is late, the player repeats the last bar rather than stopping.

#### Acceptance criteria

- `tools/audio_check.py --music` passes: no clip above 0.98, no DC, no
  sample step at a chunk join larger than the largest step inside a chunk,
  each chunk rendered in under 5 % of its length on the jam machine.
- Music continues across a scene change in the same context, crossfades on
  a bar line across a change of context, and is silent in scripted runs
  (the engine is disabled there, as now).
- Frame time in flight does not rise by more than 0.2 ms on average with
  music on (`main.py --preset orbit --frames 600` prints the timing).
- With `MUSIC = False` everything is as today.
- A person has listened to every track on headphones and laptop speakers
  and approved them (the audio README's listening pass, extended).

#### Tests and hidden-run checks

- `tests/test_audio_music.py` **(new)**: `render_bars` is deterministic;
  joins are continuous; every pitch is a just-intonation ratio of the root;
  render time per bar under a budget (marked slow if needed).
- `tests/test_audio_mixing.py`: `MusicMixer` ducks and crossfade gains.
- `tests/test_audio_engine.py`: the new methods are no-ops on a disabled
  engine; `stop_all` leaves music alone.
- `.venv/bin/python tools/audio_check.py --out <scratch> --music`.

#### Risks and open questions

- **Option A, B or C?** Recommendation A.
- **Music in story flights?** The radio, the clock and the abort are the
  drama. Recommendation: none, or a low pulse only.
- **The orbit tones are part of the score.** Does the Soundtrack slider
  also lower them? Recommendation: no; they follow Sound, because they are
  flight feedback.
- **Nobody can hear the result without a person.** Budget the listening.
- Threads and numpy: the heavy work releases the GIL, but Python loops over
  notes do not. Keep `render_bars` vectorised and profile with the game
  running.

#### Estimate and dependencies

Agent: 6 to 8 hours for the player, mixer and engine work; 10 to 14 for
composing the seven tracks and iterating on numbers and spectrograms. Person: 1 to
2 hours listening, more for each round of changes. Depends on F2 for the
volume settings (the engine can ship with the defaults first). Needed by (e).

## 8. (e) Now-playing decals with album art

#### Status today

Built, cut down: see the audit. `game/ui/now_playing.py` draws the plate and
`game/music.py` places it; what follows is the fuller design.

#### Why

The user asked for pixel-art notifications in the spirit of a console's
achievement pop-up whenever the track changes, showing the album art. It
also gives each track a name, which makes the soundtrack feel authored.

#### What the player experiences

When a new track begins (not when one loops), a small sprue frame snaps in
at the edge of the screen holding the track's cover art, drawn in pixel art.
A decal then slides out from behind it, the way a waterslide decal slides
off its backing paper, showing the track's title and, beneath it, the album.
A soft two-note sound marks it. After about four seconds the decal slides
back behind the frame and the frame drops away. It never covers a readout,
the dialogue, a card or a call-out: if the moment is busy it waits, and if
it has waited ten seconds it is dropped. The same decal says "DualSense
Wireless Controller is ready" when a pad connects, with a drawn controller
as its art.

#### Design

In the Sprue and Decals vocabulary, and nobody else's:

```
                                 +--------------------------+ +----+-----+
   slides out to the left  <---  | (note) Frost Morning     | | 04 |     |  <- number tab: the track number
                                 |  Music for Model Rockets | |  [cover]  |  <- sprue frame, gate stubs
                                 +--------------------------+ +----------+
```

- The cover is 32 by 32 logical pixels (64 at 720p, 96 at 1080p) in a
  `kit.sprue` frame with its number tab, like the lantern jar is part No. 1.
- The decal is a `kit.decal` (notched corners), title in the pixel face in
  ink, album in `ink_soft`. A small drawn note icon stands before the title
  instead of a "Now playing" label (the design review bans kicker lines that
  repeat what the heading says).
- Colours are theme roles only. No hot red (nothing is burning). No
  gradients, no alpha fades: every frame of the animation is whole logical
  pixels, on or off.
- Timeline: frame pops in, 0.10 s (one logical pixel of overshoot for two
  frames); decal slides out, 0.28 s; holds 4.0 s; slides back, 0.22 s; frame
  drops out, 0.10 s. With reduced motion: it appears whole, holds, vanishes.
- Where: the scene names a slot (`notice_slot()`, F1). Default: the right
  edge, just above the bottom strip in flight (clear of the clock, the warp
  chip and the HIGH/LOW decal); the lid's window, bottom right, above the
  caption strip when the picker shows one (the sticker is bottom left);
  story scenes, right of the portrait above the dialogue
  strip; the workshop, to be chosen from captures so it clears the right
  panel and the LAUNCH button. Check slots against `Hud.occupied()` where the
  HUD is up.
- The sound is new and the project's own: a soft "press" (a thumb pressing a
  decal down) and two plucks a fifth apart on the root. It must not resemble
  any console's notification sound; a reviewer compares.
- No console maker's shapes (no round pill expanding from a circle), colours,
  sounds, logos or wording.

Album art is drawn by code, one motif per track (the table in section 7),
from a palette of at most six theme roles each with an ink outline, in the
same spirit as the rocket parts: a few strong shapes, readable at 32 pixels.

#### Technical plan

| File | Change |
|---|---|
| `game/ui/notice.py` **(new)** | `NoticeView` (title, line, art motif or Surface, number), `NoticeUI(size)`: `draw(surface, view, t, slot)`, `duration`, the timeline |
| `game/ui/covers.py` **(new)** | `cover(motif: str, k: int) -> pygame.Surface`, cached; one small drawing function per motif with kit primitives; `MOTIFS` table |
| `game/scenes/overlay.py` | The notice queue (one at a time; a newer one replaces a waiting one), deferral while the scene's slot is `None`, the ten-second drop |
| `game/app.py` | `audio.music_change()` to `overlay.notice(NoticeView(...))` with the title and album from `strings.MUSIC_TITLES` and `MUSIC_ALBUM`, the motif from `audio` tuning |
| `game/audio/oneshots.py`, `tuning.py` | The `notice` one-shot and its peak (section 9) |
| `game/ui/style.py` | `NOTICE_*` timings and sizes; `NOTICE_MIN_GAP_S = 20.0` (no two music notices closer than this) |
| `game/content/strings.py` | Controller notice lines (section 5) |
| `tools/ui_sheet.py` | A sheet of every cover and the notice at each step of its timeline, at three sizes |

#### Acceptance criteria

- A music notice appears once per track start, never for a loop, never
  twice within `NOTICE_MIN_GAP_S`, and not at all with `audio.notices` off
  or `MUSIC` off.
- At three sizes, in each scene's slot, the notice overlaps no HUD rect
  (`Hud.occupied()`), no dialogue, card or call-out.
- Pixel test: every pixel of the notice and the covers is a theme role
  colour, edges on the K grid, no hot red.
- With reduced motion, no frame shows a partly slid decal.

#### Tests and hidden-run checks

- `tests/test_ui_notice.py` **(new)**: the timeline (what is visible at each
  t); pixel rules; each cover bakes at K 2 and 3.
- `tests/test_scenes_overlay.py`: queue, deferral and drop.
- Hidden: a tool opens a notice directly (`app.overlay.notice(...)`) over the
  menu, the workshop, a flight preset and a story scene, and saves PNGs part
  way through and at the hold. Music itself is silent in hidden runs, so the
  capture does not depend on it.

#### Risks and open questions

- **Where in the workshop?** Decide from captures.
- **Is the controller notice wanted** as the same decal? Recommendation:
  yes, one component.
- How "console-like" is too close? Keep to the design above and have a
  person look at it beside a real console notification.

#### Estimate and dependencies

Agent: 5 to 7 hours, including seven covers and the controller's art.
Depends on F1 and on (d) for real
track changes (it can be built and captured before music exists).

## 9. (f) Sound effects

#### Status today

Partly. The audit of every one-shot and where it plays (the parachute, the
escape tower, a dry tank, a leak and a break-up were given sounds on
2026-12-03: DECISIONS entry 76 and `game/audio/README.md`):

| One-shot | Played from |
|---|---|
| `click` | Menu moves (at 0.5) and page changes; workshop part pick, mirror, name roll, goal and other buttons (`BuildScene._apply`); SAS cycle, map toggle, warp step, parachute armed by key (`FlightControls`); dismissing a card; a story choice |
| `place` | Workshop part placed; the lid opening a kit (`MenuScene.activate`) |
| `remove` | Workshop part removed |
| `error` | Workshop refused placement or launch; nothing to stage; warp refused; parachute torn or none; no tower (`FlightControls`) |
| `launch` | `on_liftoff` |
| `stage` | `on_staged` |
| `booster_drop` | `on_booster_dropped` |
| `touchdown_soft` | `on_landed` |
| `touchdown_hard` | `on_touchdown` when not safe, `on_tipped_over`, `on_part_destroyed`; `on_breakup` of an abandoned stack (0.6) |
| `chute_open` | `on_chute_open`, by key or by itself (an opening by itself also toasts in free flight) |
| `escape_fire` | `on_escape_fired` |
| `escape_jettison` | `on_escape_jettisoned` |
| `fuel_out` | `on_fuel_out` |
| `leak` | `on_failure` (Frost Morning's seal leak), a 3.6 s one-shot that lasts to the break-up |
| `crash` | `on_crash` |
| `awaken` | `EventReactions.announce` (a world wakes) |
| `toast` | `on_orbit_reached`, `on_soi_change` (0.7), the "on course" line when the path first meets a moon (`FlightScene._meet_hint`), a goal met (`FlightReport`), the card appearing (0.6), a story objective done (0.5) |
| `relight` | `FlightScene.restart`; the workshop opening after a flight (0.7) |
| `snuff` | `on_crash`, with the lantern on |
| `tick` | The story clock's warning moments (`StoryScene.update`); the optional landing tick (off) |
| murmur | Story dialogue as it types (`AudioEngine.play_murmur`) |

#### Why

"Every action answers back" is a roadmap goal (ROADMAP section 3, hours
18 to 22). Several important moments are silent, and several borrow a sound
that says the wrong thing (the lid opening plays a part being placed; the
escape tower no longer borrows the decoupler's latch).

#### What is missing, and how to make each

Every new sound is a builder in `game/audio/oneshots.py`, added to
`builders()`, with a peak in `tuning.ONESHOT_PEAK`; pitched ones are tuned
from the root (`loops.root_hz`) in just intonation, as the house style says
at the top of `oneshots.py`. Failure sounds fall in pitch and stay dull.
Priorities: 1 is needed for the jam, 2 is a clear gain, 3 is polish.

| New sound | Moment and trigger | How to synthesise | Peak | Priority |
|---|---|---|---|---|
| `chute_open` (**built**, 2026-12-03) | Parachute opens, by key or by itself: `on_chute_open` in `flight_effects.py` | A cloth "fwump": a noise burst band-passed 200 to 1200 Hz, fast attack, 0.15 s decay, then a short flutter (the same noise with 12 Hz amplitude wobble) | 0.45 | 1 |
| `chute_torn` | `on_chute_torn` **(new)** | A rip: high-passed noise with a 40 Hz on-off pattern (a zip) over 0.25 s, falling in brightness | 0.40 | 1 |
| `chute_armed` | C pressed with the canopy armed (today `click`) | A soft latch: two small ticks 30 ms apart | 0.25 | 3 |
| `escape_fire` (**built**: 1.6 s, the rush lasts the burn) | `on_escape_fired`; `E` no longer borrows `stage` | A sharp crack (fast sweep 2000 to 600 Hz, 20 ms) into a bright hiss, 0.6 s | 0.70 | 1 |
| `escape_jettison` (**built**) | `on_escape_jettisoned` | A small pop (sweep down) and a whoosh that dulls | 0.40 | 2 |
| `leak` (**built as a one-shot**: 3.6 s, 700 to 2200 Hz, growing over the ramp to the break-up, peak 0.30; the loop below was not needed, as the leak always lasts `SIM_LEAK_BREAKUP_S`) | While a joint leaks (`failure` event until `breakup` or abort): a new layer in `tuning.LAYERS`, gain from a new `AudioState.leak` field | Hissing noise band-passed 1.5 to 6 kHz with a slow sputter | loop RMS 0.06 | 1 (Frost Morning's key moment) |
| `breakup` (**built** with the existing `touchdown_hard` at 0.6, not a new sound) | `on_breakup` with `on_vessel` False (pieces only); the vessel's own break-up already gets `crash` | A crunchier `crash`: more mid noise, shorter | 0.60 | 2 |
| `debris_thud` | `on_debris_impact` (silent today) | A distant low thump, quieter with distance from the vessel | 0.25 | 3 |
| `fuel_out` (**built**) | `on_fuel_out` | An engine sputter: three dull pops slowing down | 0.35 | 2 |
| `engine_cut` | X pressed in flight | A valve "thunk", very short | 0.20 | 3 |
| `warp_up`, `warp_down` | Warp steps (today `click`) | Two short plucks rising (or falling) a fifth; the second pitch rises with the warp level | 0.22 | 2 |
| `warp_drop` | `on_warp_dropped` (silent today) | A soft downward glide, 0.2 s | 0.20 | 2 |
| `goal_met` | A goal met (today `toast`) | Three rising plucks on the major chord | 0.35 | 1 |
| `new_best` | A new best | `goal_met` with an octave on top | 0.38 | 2 |
| `par_passed` | The free-flight clock passes par | One low, warm "dong", not alarming | 0.25 | 3 |
| `card_in` | A flight or story card slides up (today `toast` at 0.6) | A paper slide: band-passed noise sweeping up, 0.25 s | 0.25 | 2 |
| `stamp` | The card's stamp lands (the card build report asked for a sound at that moment) | A rubber stamp: a low thud and a paper slap | 0.40 | 2 |
| `lid_open` | The lid slides off (today `place`) | Cardboard: a low-passed noise slide with a soft thump at the end | 0.35 | 2 |
| `page` | The pause sheet, Controls, Options, About, the instructions index | A short paper swish | 0.20 | 2 |
| `back` | Back, Esc on a page | `click` played backwards in pitch (a down-chirp) | 0.20 | 3 |
| `toggle_on`, `toggle_off` | Options tick boxes | Two clicks a fourth apart, up or down | 0.20 | 3 |
| `slider_tick` | Options volume steps, played at the new volume | A tiny pluck whose pitch climbs with the value | 0.18 | 2 |
| `part_pick` | Lifting a part off the sprue (today `click`) | A plastic snap: a bright click with a short high resonance | 0.25 | 3 |
| `name_roll` | Tab or the die (today `click`) | Dice: three or four woody ticks at seeded uneven gaps | 0.25 | 3 |
| `clear` | CLEAR in the workshop | A quick fall of several `remove` pops | 0.30 | 3 |
| `step_done` | A tutorial step ticked | A short pluck on the fifth, quieter than `goal_met` | 0.25 | 1 with (a) |
| `notice` | The now-playing decal (section 8) | A thumb "press" (a low, soft thump) and two plucks a fifth apart | 0.20 | 1 with (e) |
| `radio_in`, `radio_out` | A story radio line starts and ends (`Radio` in `story_director.py`) | A squelch: band-passed noise 300 to 3000 Hz, 60 ms, and a click | 0.20 | 2 |
| `evidence` | A piece of evidence is shown in the meeting | A card laid on a table: a paper slap | 0.30 | 3 |
| `abort_pip` | Each second of the abort window | A tight high tick; the last one a fourth lower | 0.25 | 2 |
| `pad_connect`, `pad_disconnect` | Controller plugged, unplugged (section 5) | Two plucks rising or falling | 0.20 | 2 with (b) |

Also wire the existing names better: `tuning.EVENT_SOUNDS` gains entries for
the new event kinds, so `AudioEngine.play_event` covers them (done for
`chute_open`, `escape_fired`, `escape_jettisoned`, `fuel_out` and `failure`;
`chute_torn` still errs from the key and `breakup` is handled in
`EventReactions`).

#### Technical plan

| File | Change |
|---|---|
| `game/audio/oneshots.py` | One builder per sound above |
| `game/audio/loops.py`, `tuning.py`, `mixing.py` | The `leak` layer: a builder, a name in `LAYERS`, an `AudioState.leak` field, a gain rule in `LayerMixer.targets` |
| `game/audio/tuning.py` | Peaks; `EVENT_SOUNDS` entries |
| `game/scenes/flight_effects.py` | `on_chute_open`, `on_chute_torn`, `on_escape_fired`, `on_escape_jettisoned`, `on_failure`, `on_breakup`, and sounds in `on_fuel_out`, `on_warp_dropped`, `on_debris_impact`. Toasts for these are the fix workflow's and the content lane's business; sounds and particles here |
| `game/scenes/hud_feed.py` | `audio_state` fills `leak` |
| `game/scenes/flight_controls.py`, `flight_report.py`, `menu.py`, `build.py`, `story.py`, `story_director.py` | Swap the borrowed sounds for the new names |
| `tools/audio_check.py` | Nothing to change: it checks every clip in the bank |

Split the work: the audio lane writes the builders (only `game/audio/`); the
scenes lane wires them in (only `game/scenes/`). An unknown name is ignored
by `AudioEngine.play`, so wiring can land first.

#### Acceptance criteria

- Every priority 1 and 2 moment in the table makes its sound.
- `tools/audio_check.py --out <scratch>` passes for every clip (peak, DC,
  ends at zero, synthesis time; the README's thresholds).
- The bank still builds in under a second on the jam machine (run alone; it
  fails under load, AGENTS.md section 8).
- A person has listened to every new sound (the README's listening pass).

#### Tests and hidden-run checks

- `tests/test_audio_bank.py` covers every builder already; add the names to
  any list it pins.
- `tests/test_content_flight_rules.py` or a new `tests/test_scenes_effects.py`:
  each new handler plays its sound on a fake audio object.
- `.venv/bin/python tools/audio_check.py --out <scratch>` and `--listen`.

#### Risks and open questions

- The agent cannot hear. Every sound is a guess until listened to.
- Too many sounds make a busy mix: the priority 3 rows are optional.

#### Estimate and dependencies

Agent: 8 to 12 hours for priorities 1 and 2. Person: about an hour
listening. Depends on nothing; `notice`, `step_done`, `pad_*` and `page` go
with their features.

## 10. (g) Saving properly, and a more fluid game

### 10.1 Saves

#### Status today

Partly. What is saved, when, and what goes wrong:

| What | File | Written when (today) |
|---|---|---|
| The rocket on the workbench and its name | `saves/last_design.json` | Every workshop edit, LAUNCH, the first liftoff of a flight, leaving the workshop (`BuildScene.exit`) (`Session.save_design`; not while the rocket is borrowed) |
| Seen the opening, the logbook, woken worlds, goal bests, the chosen goal, story records and the run in progress | `saves/progress.json` | The first liftoff, a world waking, a goal met, the flight card, leaving a flight (`FlightScene.exit`), each story beat (`StoryFlow.save`) |

What is wrong with it:

1. **No version on either file.** A later build cannot tell an old file from
   a damaged one.
2. **A damaged file is lost.** `SaveStore.read` returns the default for a
   file it cannot parse, and the next `write` replaces it. Nothing tells the
   player, and no copy is kept.
3. **No backup** of the last good file.
4. **No settings** to save (F2).
5. **One paused story run in all.** `StoryProgress.current` holds one
   `StoryState`; `story_flow.start_story` replaces it when the other story
   is begun, so a paused Frost Morning is lost by starting Red Dust.
6. **Where saves live.** In a development run, the project folder
   (`saves.default_dir()`, unless `FAR_LANTERN_SAVES` is set); a packaged
   build uses the player's application data folder (`game/paths.py`).
7. Nothing is saved on quit; every save point is an event.

#### What the player experiences

Nothing, when all is well. When a file is damaged, the menu's caption says
so once, kindly, and the game carries on from the last good copy. A newer
game's save is never overwritten by an older game. Each story keeps its own
paused run. A "Start a new logbook" row in Options archives (never deletes)
the old progress after a confirmation.

#### Technical plan

Every file gets the same envelope:

```json
{
  "format": "far-lantern/progress",
  "version": 1,
  "written": "2026-11-28T14:03:11Z",
  "seen_opening": true,
  "logbook": {"flights": 12, "firsts": ["liftoff", "orbit", "space"], "best_height": 412.3},
  "awake": {"awake": ["moon"]},
  "records": {"goals": {"orbit": 41.2}},
  "goal": "land_moon",
  "stories": {"version": 2, "records": {}, "runs": {"frost_morning": {"version": 2}}},
  "tutorial": {"offered": true, "left": false, "sheets": {"liftoff": "done"}},
  "last": {"mode": "story", "story": "frost_morning"}
}
```

A file with no `version` is version 0 (today's files). Version 0 to 1 adds
the envelope and moves `stories.current` into `stories.runs` under its story
id. (The `"version": 2` inside `runs` above stands for a whole `StoryState`
document, which carries its own version today.)

| File | Change |
|---|---|
| `game/save_schema.py` **(new)** | Standard library only. `CURRENT = {"progress": 1, "last_design": 1, "settings": 1}`; `wrap(name, payload)`; `unwrap(name, raw) -> (payload, from_version)`, running `MIGRATIONS[(name, version)]` one step at a time; raises `NewerSave` for a version above `CURRENT` |
| `game/saves.py` | `write`: if the current file parses, copy it to `<name>.bak.json` first, then the atomic replace it already does. `read`: on a parse failure, rename the file to `<name>.damaged-<YYYYmmdd-HHMMSS>.json`, then try the `.bak`; record what happened in `store.recovered[name]` (`"backup"` or `"default"`). A `NewerSave` puts the name in `store.locked`: writes to it return False and keep the file. Never delete anything. Keep "never raises" |
| `game/scenes/session.py` | Wrap and unwrap through `save_schema`; `settings` (F2); `tutorial`; `last` (what to continue, 10.3); `save_all()`; `notices()` returns lines for anything recovered or locked |
| `game/content/story/records.py` | `StoryProgress.runs: dict[str, StoryState]` **(new)** with `current` kept as the most recently played run; `SAVE_VERSION = 2`; `from_dict` reads version 1 (one `current`) and 2 |
| `game/scenes/story_flow.py`, `game/scenes/menu.py` | Resume each story's own run; the picker shows "Paused" per story |
| `game/app.py` | `shutdown` calls `session.save_all()` (not in scripted runs, which are in memory anyway); the menu shows `session.notices()` once |
| `game/saves.py` `default_dir()` | When `getattr(sys, "frozen", False)`: a per-user folder (macOS `~/Library/Application Support/Far Lantern`, Windows `%APPDATA%\Far Lantern`, Linux `$XDG_DATA_HOME/far-lantern` or `~/.local/share/far-lantern`). From source: unchanged. `FAR_LANTERN_SAVES` still wins |
| `game/scenes/options.py` | "Start a new logbook": confirm, then rename the three files to `<name>.archived-<stamp>.json` and start fresh |
| `game/content/strings.py` | Section "Saves": `SAVE_RECOVERED`, `SAVE_RESET`, `SAVE_NEWER`, `SAVE_FAILED`, the new-logbook confirmation |
| `docs/DECISIONS.md` | An entry: versioned saves, backups, quarantine; how to reverse |

Save points after this change: today's list, plus settings on every change,
the tutorial on every step, `last` on every mode change, and everything on
quit.

#### Acceptance criteria

- Today's files (version 0) load with nothing lost and are written back as
  version 1.
- A truncated `progress.json` is renamed `.damaged-...`, the `.bak` is
  loaded, and the menu says so once.
- A file with `"version": 99` is never overwritten; the game runs and says
  so once.
- Two stories paused at once both resume where they were.
- A read-only save folder: the game runs, `write` returns False, one line
  says saving failed.
- Scripted runs, tests and `--fresh` still never touch `saves/` (DECISIONS
  entry 19).

#### Tests and hidden-run checks

- `tests/test_saves_schema.py` **(new)**: wrap and unwrap; each migration;
  newer versions locked; damaged files quarantined and backed-up files
  restored; nothing ever deleted; a leftover `.json.tmp` ignored.
- `tests/test_content_session.py`: version 0 fixtures (copy real files made
  today into `tests/fixtures/saves_v0/` **(new)**) load fully.
- Story records: a version 1 `current` becomes `runs[...]`.
- `tools/smoke.py` (it writes real files under `<out>/saves`) and
  `tools/story_smoke.py` green; look at the files they leave.

#### Risks and open questions

- The story engine's files (`records.py`, `state.py`) belong to the story
  engine's owner: agree the change first.
- **Should saves follow the player between machines?** Out of scope.

#### Estimate and dependencies

Agent: 8 to 10 hours. Depends on nothing; F2 adds the settings file to it.

### 10.2 The pause sheet

#### Status today

Partly built, in flights only (2026-12-03, [DECISIONS.md](../DECISIONS.md)
entry 71). In a flight or a story flight the first Esc (or Options / Menu),
or leaving the window, pauses: `scene.update` is skipped, so the world, the
stopwatch and a story's clock stop, and a small PAUSED plate
(`game/pause.py`, `game/ui/pause_plate.py`) offers carry on (any key), fly
again (`R`), the workshop (`B`, free flight only) and the menu (Esc). It has
no Controls, Options, Skip or Quit rows. In the workshop Esc still offers
the menu with a note ("Esc again for the menu. Your rocket will wait.",
`strings.MENU_ESC_AGAIN`) and a second Esc within 2.5 s goes there
(`App.escape`); in a story scene one Esc goes to the picker
(`StoryScene.on_escape`). The plan below is the fuller sheet.

#### What the player experiences

Esc (or Options/Menu on a pad) anywhere but the menu lays the instruction
sheet over the frozen game: everything stops, including the story clock and
the free-flight stopwatch, and the music dips. The rows, numbered like
steps:

| Row | Key | Where |
|---|---|---|
| Carry on | Esc | Everywhere |
| Controls | C | Everywhere |
| Options | O | Everywhere |
| Back to the pad | R | Free flight |
| Workshop | B | Free flight |
| Back to the story picker (your run is kept) | P | Story scenes and flights |
| Skip this step; Leave the instructions | S; L | Tutorial |
| Menu | M | Free flight, workshop |
| Quit | Q | Everywhere |

A card's own Esc still comes first (the flight card's `on_escape`).

#### Design

The design review's ceiling idea made real: an instruction-sheet page that
rises from the bottom strip (`kit.sheet`, registration marks), covering the
lower part of the screen, with the frozen world visible above it. No veil,
no blur. One stencil heading. Each row a circled number, a label and a
keycap; the selected row has the decal fill and a notch mark.

#### Technical plan

Built on F1: `game/scenes/overlay.py` (the logic), `game/ui/pause.py`
**(new)** (the drawing), `pause_items()` and `on_pause_item()` on
`FlightScene`, `BuildScene`, `StoryScene`, `StoryFlightScene` and the
tutorial director. `game/config.py`: `PAUSE_MENU = True`; with it False,
Esc behaves exactly as today (the two-press rule). Strings: section "Pause".
`App.escape` opens the sheet instead of the two-press offer when the switch
is on. `tests/test_menu.py` has tests of the two-press Esc: keep them under
`PAUSE_MENU = False` and add the pause behaviour.

#### Acceptance criteria

- Paused: `World.time`, the stopwatch and the story clock do not move, and
  resuming continues exactly: a hidden run that pauses for 300 frames in the
  middle reaches the same sim state after its unpaused frames as a run that
  never paused.
- Every row works by key, by mouse and by pad.
- Esc on the lid still quits; on the picker still goes back.

#### Estimate and dependencies

Agent: 4 to 5 hours on top of F1.

### 10.3 Flow between the menu, the workshop, flight and story

#### Status today

Partly: see the audit. The good parts to keep: the lid sliding off, the
camera easing from the box art onto the pad, the workshop and the flight
easing into each other on frames where both draw the same picture
(`game/scenes/README.md`, "The workshop").

#### What to build

| Item | What the player gets | Where | Estimate |
|---|---|---|---|
| Continue | The lid's first card, selected, when there is something to go back to: "Continue: Frost Morning, DAWN IN 02:10" or "Continue: Tidy Button Mk I in the workshop". Enter takes you there. The kit numbers 0, 1, 2 do not move | `session.last` (10.1); `MenuScene._make_items`; strings | 3 h |
| Ease into a story | The lid slides off the story's box art and the camera eases to the first scene's framing, as free flight already does, instead of a cut (the menu build report) | `MenuScene.update` and `_finish`, `story_stage.Backdrop` | 3 h |
| Sheet turn between story scenes and flights | Where a cut cannot become an ease, a paper sheet sweeps across in 0.3 s and the swap happens under it | `Overlay.transition("sheet")` (F1); `story_flow.StoryFlow.go` | 3 h |
| No hitch on a scene change | The 0.13 s of first-use baking (README, "What is rough") happens on idle frames before it is needed, as the menu already pre-bakes the stories' box art after `WARM_S` | Each scene's `enter`; a small "prime" list per scene | 2 h |
| Confirm leaving a flight | R, B or Menu while airborne asks once: the toast "R again to strike a match" and a second press within 1.5 s acts. On the pad, after a crash or on a card they act at once, as now. A setting turns it off | `FlightControls`; `help.confirm_leaving` (F2) | 2 h |
| One Esc rule | Esc opens the pause sheet everywhere outside the menu (10.2), so a story scene no longer leaves in one press | 10.2 | with 10.2 |
| What next | After a story card: "Try Red Dust next" as a row when the other story is unplayed. After the tutorial's core sheets: "Free flight is ready" and the lid selects kit 1 | `StoryScene` card rows; menu | 2 h |
| The logbook page | One page with the firsts as stamps, the goal bests with their speed tier, the worlds awake as roundels, and each story's endings and best time. The data exists (`session.logbook`, `records`, `awake`, `stories`) but is scattered | `game/scenes/logbook_page.py` **(new)**, `game/ui/logbook.py` **(new)**, a lid row | 5 h |

#### Acceptance criteria

- From a cold start, every route between menu, workshop, flight, story
  scene, story flight and back is either an ease or a sheet turn; no route is
  a bare cut. A hidden tool records the frames either side of each switch.
- No frame in those routes takes longer than 50 ms of CPU
  (`App.step` returns the times).
- Continue appears only when there is something to continue, and takes you
  exactly there.

#### Risks and open questions

- **Confirm leaving: on or off by default?** It slows a "Be Fast" player by
  one key press. Recommendation: on, because losing a long flight to a
  stray B is worse.
- **The lid is crowded at 1024x576.** Adding Continue, kit 0 and three small
  rows needs a layout pass in `game/ui/menu.py` (perhaps the small rows on
  one line).

#### Estimate and dependencies

Agent: about 20 hours for the whole table; Continue, the story ease and one
Esc rule first. Depends on F1 (sheet turn, pause) and 10.1 (`last`).

## 11. What the project already knows it needs

### 11.1 Open items in the roadmap

From [docs/ROADMAP.md](../ROADMAP.md), checked against the code:

| Item | Status on 2026-11-28 | Plan |
|---|---|---|
| One human playtest | An early build, on Windows, 2026-11-28 ([PLAYTEST_FEEDBACK.md](../PLAYTEST_FEEDBACK.md)); nothing recorded since the stages that answered it | A person plays the game start to finish with sound; write down the top three confusions |
| Read the jam rules | Not done | Blocks: music option B, recorded voices, the About page's credits, code written before the jam |
| Version control | Done 2026-11-28: a git repository on branch `main` (AGENTS.md section 8 has the rules) | Parallel lanes in section 12 can each work on their own branch if the user wants; ask before branching or committing |
| Packaged build on Windows | Built by the `build.yml` workflow; not recorded as run on a Windows machine | 11.7 |
| Listening pass | Not done | Every sound, the murmur, and the music when it exists |
| **Slow time** (a must-have in ROADMAP section 4) | Missing: `,` stops at normal time (`strings.WARP_SLOWEST`); the only slow motion is the 1.3 s after a crash (`REPORT_SLOWMO_SECONDS`) | Add slower levels below 1 (0.5 and 0.25) reached with `,`: either levels below 1 in `config.WARP_LEVELS` with an index for normal time, or `World.time_scale` (it exists for the crash slow motion). Goal clocks count sim seconds, so slow time gives no advantage on time. The warp chip shows "1/2X". Check `tests/test_sim_warp.py`. About 3 to 4 hours |
| Heading hold | Exists (SAS modes, `T`) | |
| Parachutes, or another gentle way home (PLAY-12) | Partly: the parachute part exists (`SIM_CHUTE_*` in `game/config.py`, `game/sim/parachute.py`) and story flights use it, but no starter design carries one (Starter: Bell engine, tall tank, pod and two fins) and free flight never shows the C key | Show C and E in the key strip when the rocket carries them (mind the two-row limit at 1024x576) (`world.chute_state()`, `world.escape_ready()`); teach the parachute in tutorial sheet 5; consider a parachute on the Starter (it changes a starter design: check the tests that pin them) |
| Structural failures with a warning glow; re-entry heating with a plasma effect | Not built | Nice to have. Re-entry: a glow on the windward side from dynamic pressure and speed (`hud_feed.audio_state` already works out `0.5 x density x speed^2` for the wind sound), particles from the particle tables. 6 to 10 hours |
| The second oddity; the dark moon oddity | Not built | Content; see [docs/IDEAS.md](../IDEAS.md) |
| Postcard on first landing; ghost trail of the previous attempt | Not built | Postcard: a card variant (`ReportCard`) with a framed capture of the landing. Ghost trail: keep the last flight's trajectory samples in the session and draw them dashed in `flight_view`. 4 to 6 hours each |
| A proper ending and credits (72-hour list) | Story mode has endings and credits; free flight has "Every world is awake" (`strings.AWAKEN_ALL`) and nothing more | A short free-flight ending when every world is awake: the title, a credits roll on the map, the About page's first part |
| Submission checklist (ROADMAP section 7) | All open | 11.7 and the user |

### 11.2 Review findings held for later, checked against today's code

ROADMAP section 8 was written before the Sprue and Decals redesign, so some
items no longer apply:

| Finding | Status on 2026-11-28 |
|---|---|
| VIS-2, key-hint panel hard to read | Obsolete: the HUD was rebuilt and `HINT_PANEL_ALPHA` no longer exists. Its successor, the design review's fix 3 (the keys panel as a floating box), is done: the keys are a paper strip on the bottom edge (DECISIONS entry 39) |
| VIS-3, orange smear under the jar when a card is up | Probably obsolete: `game/ui/lantern.py` no longer calls a glow (the word appears only in its docstring). Confirm with a crash-card capture |
| VIS-4, the vessel passes behind the attitude dial in orbit | Open: `CAM_WORLD_FRAME` is still 1.42 (`game/scenes/tuning.py`). The dial has moved into the bottom strip since; re-check with an orbit capture before changing anything |
| VIS-7, the flame appears before the jar after LAUNCH | Unverified after the redesign. Capture the first frames after LAUNCH |
| VIS-10, the woken moon's veins on the day side | Open: `AWAKEN_EMISSIVE["moon"]` is still 1.6 (`game/content/tuning.py`) |
| PLAY-7, the view turns and zooms just as the braking burn starts on the Moon (then Nib) | Open: no look-ahead in `FlightCamera.update`. Needs a person to play it first |
| SCN-X1, "This stage is dry" repeats every 8 s with no cap | Open (`STAGE_REMINDER_SECONDS = 8.0`). The fix workflow now routes flight toasts through `say` in `game/scenes/flight_effects.py`; checked on 2026-11-28, `say` has no repeat cap, so the reminder still repeats |
| Feel numbers set by script (40 degrees a second, 3.25 s throttle) | Open: needs a person |
| PLAY-5 (sideways speed and the landing bar), PLAY-11, SIM-9, CODE-8, CODE-12, DOC-2 | Left on purpose; unchanged |
| The crash preset's HUD shows TWR 4.02 and "Resting", and "5 of 5" parts | Partly open: on 2026-11-28 the crash preset's card (`main.py --preset crash --frames 480`) still reads "Parts still attached 5 of 5" after the crash; the HUD readings are hidden under the card and were not re-checked |

### 11.3 The design review

The review of the Sprue and Decals interface (2026-11-28) asked for eight
material fixes: the flight card colliding with the HUD and dropping rows at
1024x576; toasts overflowing their decals; the keys panel as a floating box;
stacked instructions breaking the one-call-out rule; world labels sliding
under the HUD; a kicker stack on the story card; the pad call-out's outlined
lettering; and colour rationing (the yellow "1:72" chip, the red empty fuel
box). **These were being fixed by the fix workflow when this document was
written.** Since then (2026-11-28): the key hints are a strip on the bottom
edge (entry 39), one toast shows at a time, placed clear of the rocket
(entry 37), call-outs over the world sit on paper plates (entry 38), the
title card keeps to an edge (entry 40), the HUD slides away for the flight
card (entry 41), the "1:72" is printed in navy on the lid, and empty fuel is
hazard-taped. Check the code before touching any of them.

Its "ceiling" ideas are not being worked on and are good next steps for the
interface lane:

| Idea | Where it would go | Estimate |
|---|---|---|
| Sprue frames on more things: the menu lid, the flight and story cards, the evidence panel | `game/ui/menu.py`, `report.py`, `story_card.py`, `evidence.py`, with `kit.sprue` | 4 to 6 h |
| Result pages as instruction-sheet pages rising from the bottom strip, so the centre stays the world's (the pause sheet in 10.2 is the first) | `game/ui/report.py`, `story_card.py` | 6 to 8 h |
| The map: a roundel decal per world, and a notched join where the orbit meets the target | `game/scenes/flight_view.py`, `flight_labels.py` | 4 to 6 h |
| A 1 px notch at decal corners that actually reads at every size | `kit.decal` (`_notch`) | 1 to 2 h |
| A capture of the escape tower firing, to judge the abort's payoff | `tools/story_smoke.py` frames | 1 h |
| The abort call-out as a red-boxed instruction with its stripe tally; story dialogue living inside the decal strip | `story_overlay.py`, `game/ui/dialogue.py` | 3 to 5 h |

Keep, undiluted (the review's list): the bottom decal strip with numbered
stencil readouts and hazard-striped fuel; the lantern jar as part No. 1; the
workshop's numbered sprue palette; the DAWN IN and STORM IN clock decals; the
lid's "In the box" voice.

### 11.4 Known issues from the build reports

The build of the menu, the pixel kit, the HUD, the workshop, the cards, the
clock and goals, the sim parts, the story engine, the story UI and the story
director each ended with a report listing known issues. Those still open and
not covered elsewhere in this document:

| Issue | Area | Where to work |
|---|---|---|
| Frost Morning has no hard 5:00 cap: a struggling player could take 6 to 7.5 minutes. Since 2026-11-28 dawn cuts the meeting short (the kettle boils at the next choice, DECISIONS entry 44), so the clock now bounds the time to the end of the meeting; the dawn launch after it is still uncapped. Red Dust has about 46 s to spare, so one failed landing almost always means the second-best ending | Story run time (DECISIONS entry 33) | **User decision:** a shorter clock or skipping beats after too-late; and STORM IN 04:30 or a retry low over the base. `game/content/story/tuning.py`, the director |
| No person has flown Red Dust's landing by hand; the smoke uses the sim's `LandingAutopilot` as the hands | Story difficulty | Playtest |
| The storm's dust is visible from the ground only in its last seconds | Red Dust | `story_overlay.Storm` |
| Red Dust's base backdrop always shows the lander on the base plate, even after landing up to 100 m away | Story scenes | `game/scenes/story_stage.py` |
| Free-flight toasts ("Liftoff.", crash wording, "Parachute ready") show in story flights; the hint card says the same thing | Story flights | Fixed by the fix workflow on 2026-11-28 (DECISIONS entry 36): `flight_effects.say` asks `StoryDirector.allows_toast`, which lets through only the topics in `STORY_TOASTS` while counting down or flying. Check a story capture before closing it |
| In free flight the C and E keys are never shown; the sim's events for the parachute, tower, leak and break-up have no reactions | Free flight | Section 9 and 11.1 |
| Long pars read long because warp counts (PAR 20:00 for the Moon, 12:00:00 for Mars); tier 3 needs a faster-than-Hohmann arc, shown by a script, not by a test | Goals | A person judges; `game/content/goals.py` |
| A tipped-over landing never meets a land or home goal | Goals | Decide whether that is right |
| Sim time, and so a goal clock, keeps running under a landing card that did not meet the goal | Goals | Pause the stopwatch while a card is up, or accept |
| Two clock classes (`goals.Stopwatch` and the story's countdown `Clock`) share a display contract (`ClockFace`) | Code tidiness | Leave until something needs both |
| The adrift card uses the crash labels (PROBABLE CAUSE, RECOMMENDATION) | Flight card | `strings.REPORT_LABELS_*`, `FlightReport` |
| One flight can bring two cards (a landing, then a crash), and the same NEW BEST shows on both | Flight card | `game/content/report.py` `goal_card` |
| No `breakup` rule in the flight report | Content | `game/content/report.py` |
| With `HOOK_LANTERN` off, the strip keeps an empty space for the jar; during the 0.6 s intro slide the jar does not slide with the strip; the world tag's roundel shows the situation's colour, not the world's | HUD | `game/ui/hud.py`, `hud_parts.py` |
| The open canopy is drawn at real size, about 15.7 m across a 2 m pod | Art | Decide; `game/art/safety_parts.py` |
| The free-flight clock stays hot red for the rest of a long flight once past par | HUD | Check against hot-red rationing |
| Arrowheads between the 45-degree directions are lumpy; stencil letters at 10 px are compromises; the pixel face has no bold | Kit | `game/ui/kit.py`, `stencil.py` |
| Some shapes may still be drawn with the old anti-aliased `Canvas` (the kit report named the jar, the attitude dial, the report card and the builder markers) | Kit | Check each against the pixel test |
| The workshop's messages cover the top of the mat for 3.2 s; at 1024x576 later notes collapse to "+ N"; note leaders depend on keywords in `design.py`'s sentences (`build_info.WARNING_TARGETS`); the starter tabs have no picture | Workshop | `game/ui/builder*.py`, `game/scenes/build_info.py` |
| The six clean warm flights merge into one short bar on the evidence chart | Story UI | `game/ui/evidence.py` |
| The murmur volume (0.20) and typing pace (45 characters a second) are first guesses; `@wait` has never been seen on screen; each hand-back re-enters the story scene (about 43 ms) | Story UI | Playtest and listening |
| `tools/story_smoke.py` reads the story scene's internals (`scene.player`, `scene.type`, `scene.card`) | Tools | Keep the names or update the tool |
| Frost Morning had 66 spoken lines against a 35 to 50 target when the story build reported (one run hears 37 to 41); after the writing pass it has 63 (19 of them in radio knots; Red Dust has 39), counted with the parser on 2026-11-28; nothing has been read aloud; the dedication was approved on 2026-11-29 | Writing | The writer |
| Files over the ~400-line guide (19 modules, re-counted after the late changes on 2026-11-28): `game/ui/kit.py` 691, `game/scenes/flight.py` 586, `game/content/strings.py` 539, `game/sim/world.py` 491, `game/scenes/story_overlay.py` 488, `story_director.py` 470, `game/scenes/menu.py` 467, `vessel.py` 461, `story.py` 457, `game/render/particles.py` 448, `game/scenes/build.py` 446, `game/ui/hud_parts.py` 444, `game/sim/design.py` 437, `game/scenes/flight_view.py` 421, `game/sim/autopilot.py` 420, `game/content/goals.py` 419, `game/app.py` 419, `game/ui/builder.py` 408, `game/ui/hud.py` 403 (`game/ui/report.py` is down to 365 since `card_parts.py` took its shared pieces). Re-count with `wc -l game/*.py game/*/*.py game/content/story/*.py \| sort -n \| tail -20` | Code size | Split only when you own the file; the reports proposed a split for `kit.py` (frames into `kit_frames.py`); `report.py`'s shared pieces went into `card_parts.py`, and the HUD's toast and title placement into `hud_place.py` |
| Nothing has been checked in a visible window, with a real mouse or with sound | Everything | The human playtest |

### 11.5 Recorded voices

**Status today:** text plus a synthesised murmur per character
(`game/audio/murmur.py`). Every spoken line already has a stable id such as
`frost_morning.shop.1`, so recordings can be matched later
([docs/STORY.md](../STORY.md), "Voices").

**Plan, if the user wants it:**

| Step | Detail |
|---|---|
| Decide | Recorded by people (friends, the team) or generated by a text-to-speech service. Either adds audio files, which needs the user's approval (DECISIONS entry 9). A service also needs the user's own account and key, sends the script to a third party, and adds AI-made audio, which the jam's rules may restrict |
| Files | `assets/voice/<line id>.ogg`, mono, 22.05 or 44.1 kHz. OGG decoding works in the bundled SDL_mixer once initialised (checked on macOS; check the Windows build) |
| Tool | `tools/voice_render.py` **(new)**: lists every line id and its text from the scripts (`game/content/story/script.py` parses them); for a service, renders each missing line once; for people, writes a recording script with the ids |
| Playback | `AudioEngine.play_voice(line_id) -> bool` **(new)**: plays the file on a voices channel if it exists, returns False otherwise, and the story scene falls back to the murmur. The Voices volume (F2) applies |
| Subtitles | Always on: the dialogue is the subtitle |
| Checks | A test that every file in `assets/voice/` matches a line id that still exists (lines get rewritten), and a report of lines with no file |

**Estimate:** 4 to 6 hours of code; the recording itself is the user's.
**Do not** edit the `.story` scripts or `game/content/story/README.md` for
this: they belong to the writer.

### 11.6 A third story

**Status today:** done, as the tutorial: *Round Before Tea* is the third
story (section 4.1, DECISIONS entry 46). The menu, the picker and the engine
handle any number of stories (`stories.STORY_ORDER`; the picker lists
`menu_kits.picker_stories()`, the tutorial as `0` and the others from `1`).
What follows is now the recipe and the seeds for a fourth.

**How to add one** (the steps are in the docstring of
`game/content/story/stories/__init__.py`):

1. A module in `game/content/story/stories/` that builds a `Story` (cast,
   beats, quests, sites, endings, radio knots), and its entry in `_MODULES`.
2. Its numbers in `game/content/story/tuning.py` (`RUN_TIME_S`, `CLOCK_S`,
   `CLOCK_WARN_S`, `CLOCK_DANGER_S`, `BEAT_BUDGET_S`, its sites) and its words
   in `game/content/story/text.py` (titles, blurbs, clock labels, cast names
   and roles, quest, objective and ending labels).
3. Its script, `game/content/story/scripts/<id>.story`, clean under
   `tools/story_lint.py`.
4. If it needs another little solar system, a table in
   `game/sim/system_gen.py` beside `RED_DUST` in `SYSTEMS`; a ready-made
   rocket in `game/sim/missions.py`.
5. `tools/story_smoke.py` runs for its intended path and its second-best
   ending; it must fit the 4 to 5 minute rule.
6. Album art and a track for it (sections 7 and 8), and a picker box-art
   frame (the menu uses the story's last flight).

Seed ideas for the user to choose from or reject (fictional, cozy, against a
clock, nobody dies on screen): a night delivery of medicine to a moon
outpost before the lantern's candle burns out; a race to relight a
lighthouse beacon on one of Jupiter's moons before a ship arrives in the dark. Whether
another story also draws on a real event is the user's decision, and would
need the same care as Frost Morning. Round Before Tea added to the recipe: a
story that teaches with flights may use the teaching objective kinds and
`Objective.callout` (`game/content/story/steps.py`, `text.CALLOUTS`), and a
flight that teaches time warp sets `warp_spends_clock=False`.

**Estimate:** 2 to 4 days of writing, building and playtesting.

### 11.7 Packaging

**Status today:** never built. ROADMAP section 1 has a PyInstaller starting
point (one-folder mode, `--hidden-import glcontext`). Facts it predates:

| Fact | Consequence |
|---|---|
| Data files read from disk at run time: shaders (`game/render/shaders/`, `SHADER_DIR` in `game/render/gl_utils.py`), the font (`assets/fonts/Jersey10-Regular.ttf` and its licence, found from `ROOT` in `game/ui/fonts.py`), the story scripts (`game/content/story/scripts/`, `SCRIPTS` in `game/content/story/model.py`) | All three must ship with `--add-data`. ROADMAP's "There are no other data files" is out of date |
| Saves beside the code; F12 captures into the project's `captures/` | The per-user folder in 10.1; the same for captures |
| Nothing checks `sys.frozen` | Add it in `saves.default_dir()` and `CAPTURE_DIR` |
| OpenGL 3.3 core is required | A judge's machine without it should get a friendly message, not a traceback: catch the context failure in `create_window` and show a plain pygame window with one line |
| macOS blocks unsigned apps; Windows SmartScreen warns | The steps go on the jam page (ROADMAP section 7) |
| The SDL_mixer codecs, the controller support and the GL context must be re-checked in the frozen build on each OS | Run the hidden smoke from the frozen build: add a `--self-test` flag **(new)** that runs `tools/smoke.py`'s loop and prints `SMOKE OK` |

**Plan:** `tools/build_app.py` **(new)** wraps PyInstaller with the right
data files per OS; build on each OS (Windows on Windows); run `--self-test`
from the built folder; play once from the downloaded zip on a machine that
is not the development machine. **Estimate:** 4 to 8 hours per OS, mostly
waiting and testing. **Needs the user:** a Windows machine, and the jam
page.

### 11.8 Accessibility

| Need | Status today | Plan | Estimate |
|---|---|---|---|
| **Colour-blind safety** | Several states are told apart by colour: the clock's normal, warning and danger states (`kit.CLOCK_STATES`), toast kinds (`style.TOAST_KINDS`), the landing aid's descent-speed colour, the stamps' inks, the trajectory's two colours (`orbit_line`, `orbit_next`), the high and low marks (`marker_ap`, `marker_pe`) | Give every colour-coded state a second cue: the danger clock gains hazard tape on its edge, the warning clock stripes; toasts get their kind's icon; the landing aid a shape at the danger end. Then add a second palette (`Theme` variant in `game/theme.py`, chosen in Options) that shifts hot red and the trajectory colours apart for red-green deficiency. A test simulates deuteranopia, protanopia and tritanopia (a 3x3 matrix per type on linear RGB) and checks that each pair of state colours stays apart, using `theme.luminance` and `theme.contrast` | 6 to 8 h |
| **Text size** | The interface is pixel art on one grid: K = round(window height / 360) (`kit.set_window`), so text grows only with the window | Two steps. First, "Larger text" for the places where reading matters most (dialogue, the flight card's cause and hint, toasts, the About page): draw the pixel face at 2K there, with layouts that already wrap by measured width. Second, a "UI scale" that uses K + 1 on large windows, which shrinks the logical canvas, so every layout must be checked at three sizes. Do the first; ask before the second | 6 to 10 h (first step) |
| **Reduced motion** | None | One setting (F2) that: sets screen shake and flash to zero (`ScreenFeel`); stops the chromatic fringe kick on flashes (`config.POST_CHROMA_KICK` needs a run-time multiplier on the renderer); shortens the crash slow motion; makes the lid, sheet and notice slides instant; stops call-out keys blinking; types story lines instantly (with `help.typing`). Separate sliders for shake and flash | 4 to 6 h |
| **Remapping** | Built: the Controls page (Stage 7.5c, section 6) | F3 and the controls pane v2 (section 6) | in F3 and (c) |
| **Hold versus toggle** | Throttle is held (W/S) or set (Z/X); steering is held | With F3, an option to make A/D steering a toggle is possible; low priority | 2 h |
| **Sound cues have visual twins** | Mostly: orbit reached has a toast; the orbit tones' meaning is also the LOW mark | Keep it so for every new sound in section 9 | in (f) |
| **Reading time** | Toasts last 2 to 6 s; the story clock spends reading time | A "longer messages" option multiplying toast times; typing speed (F2) | 1 to 2 h |

### 11.9 Documents that disagree with the code

Found while auditing; the code is right. Fix these in the documents when you
next touch them (the owners of the other handbook documents may already
have). Checked again on 2026-11-28 after the late changes: every row but the
last is fixed in its document (README.md, CLAUDE.md, the scene and UI
READMEs, ARCHITECTURE.md, STORY.md, the ROADMAP's packaging notes);
`PRODUCT.md` has since been patched too; the `build.py` docstring still
says Esc with nothing held quits. The lags found when the tutorial was added
are listed in [AGENTS.md](../../AGENTS.md) section 11. The table is kept as
the record:

| Document | Says | The code |
|---|---|---|
| [README.md](../../README.md) | "No menu"; the game boots onto the pad | Opens on the menu (`App.opening_scene`, DECISIONS entry 32) |
| README.md | "there are no image, font or audio files" | One bundled font, `assets/fonts/Jersey10-Regular.ttf` (DECISIONS entry 34) |
| README.md | "Eleven parts"; "There are no parachutes" | 14 parts in `PALETTE_ORDER`, including the parachute, the canister and the escape tower |
| README.md | Tests: "several hundred, about 15 s" | About 985 tests; a full run took 35 to 60 s on 2026-11-28 |
| README.md, `game/scenes/README.md`, the `build.py` docstring | Esc in the workshop with nothing held quits | `App.escape` offers the menu first; it quits only on the lid |
| [CLAUDE.md](../../CLAUDE.md) | "any of the four switches" | Six: `HOOK_AWAKEN`, `HOOK_LANTERN`, `FLIGHT_CLOCK`, `FLIGHT_REPORT`, `COLD_OPEN`, `STORY_MODE` |
| [game/scenes/README.md](../../game/scenes/README.md) | "There are two scenes" | Six registered in `game.app.SCENES`: flight, build, menu, stories, story, story_flight |
| [docs/ARCHITECTURE.md](../ARCHITECTURE.md) 2 and 4.6 | No menu or story scenes, no `--story` | Both exist |
| [game/ui/README.md](../../game/ui/README.md) | Lists no `kit.py`, `stencil.py`, `menu.py`, `dialogue.py`, `story_card.py` | They exist |
| [docs/STORY.md](../STORY.md) | "nothing is playable yet" | Both stories play end to end (`tools/story_smoke.py`) |
| [docs/ROADMAP.md](../ROADMAP.md) packaging notes | "There are no other data files" | The font and the story scripts (11.7) |
| [PRODUCT.md](../../PRODUCT.md) | "The game boots straight onto the pad" | The menu |

## 12. Order of work, and what can run in parallel

### Before anything

1. **Wait for the fix workflow** (interface drawing, toasts, flow, the story
   writing pass and the playtest) to finish, and read its report. It was
   editing `game/scenes/flight.py`, `flight_controls.py`, `menu.py`,
   `game/content/strings.py` and the HUD when this was written.
2. **Ask the user** the questions that change the plan: music option A, B
   or C; the About page's change to the line in STORY.md;
   whether tutorial flights count; confirm-leaving by default; the Frost
   Morning run-time cap; recorded voices at all.
3. **Read the jam rules** (the user or a person): pre-made assets, AI use,
   code written before the jam.

### Suggested order

| Wave | Items | Why this order |
|---|---|---|
| 1 | F1 overlay; F2 settings with 10.1 saves; F3 input actions; (f) sound builders (audio files only); the About page's fact check (a person, no code) | Foundations and independent work |
| 2 | 10.2 pause sheet; (c) controls pane v1; (d) music engine and mixer; (f) wiring into scenes; slow time (11.1) | Each needs one foundation |
| 3 | (a) the instructions still to do (section 4.1); (b) controllers; (e) now-playing decals; the About page screen; (d) composition | Need two foundations, or (d) |
| 4 | 10.3 flow items; (c) v2 remapping; accessibility (11.8); the design review's ceiling (11.3) | Polish on top |
| 5 | Packaging (11.7); recorded voices (11.5); a fourth story (11.6) | Need the user and other machines |

The jam cut, if time is short: the pause sheet, the controls pane v1, the
priority 1 sounds, the instructions' core sheets, the About page and slow
time are the most valuable per hour. Music and controllers are larger.

### Lanes that can run at the same time

Two lanes can run together when their "owns" columns do not overlap. The
shared files in the last column take small, exact edits, one agent at a
time (AGENTS.md section 8).

| Lane | Items | Owns | Small edits in shared files |
|---|---|---|---|
| Overlay | F1, 10.2, the notice component of (e) | `game/scenes/overlay.py`, `game/ui/pause.py`, `game/ui/notice.py`, `game/ui/covers.py` | `game/app.py`, `game/render/renderer.py` (one attribute), strings, `game/ui/style.py`; `AudioEngine.hold` as a request to the Audio lane |
| Saves and settings | F2, 10.1 | `game/settings.py`, `game/save_schema.py`, `game/saves.py`, `game/scenes/session.py`, `game/scenes/options.py`, `game/ui/options.py` | `game/content/story/records.py` (agree with the story engine's owner), `game/scenes/story_flow.py` and `menu.py` (a paused run per story), strings, `game/config.py` |
| Input | F3, (b) | `game/input/`, `game/ui/glyphs.py`, `game/scenes/build_pad.py`, `tools/pad_smoke.py`, `tools/controls_table.py` | `game/scenes/flight_controls.py`, `flight_report.py`, `menu.py`, `story.py`, `build.py`, `game/ui/builder.py`, `game/ui/kit.py` (`keycap`), `game/app.py`, strings |
| Audio | (d) engine and tracks, (f) builders | `game/audio/` | strings (track titles), `game/config.py` |
| Scene wiring | (f) wiring, slow time, 10.3 | `game/scenes/flight_effects.py`, `hud_feed.py` | `flight.py`, `flight_controls.py`, `story_flow.py`, `menu.py`, `build.py`, `story.py`, the sim's warp code for slow time (`game/sim/warp.py`, with the sim's owner) |
| Instructions | (a) tutorial | `game/content/tutorial.py`, `game/scenes/tutorial.py`, `tutorial_overlay.py`, `tools/tutorial_smoke.py` | `game/scenes/build.py` (the `guide` hook), `menu.py`, `game/ui/menu.py`, `session.py`, strings, `game/content/tuning.py` |
| Pages | (c), the About page, the logbook page | `game/scenes/controls.py`, `about.py`, `logbook_page.py`, `game/ui/controls.py`, `about.py`, `logbook.py` | `menu.py`, `game/ui/menu.py`, `game/app.py` (`SCENES`), strings |

Pairs that conflict and should not run at the same time: Input with Scene
wiring (both edit `flight_controls.py` and the scenes' key handling); Input
with Instructions (`build.py`, `menu.py`); Instructions with Pages (both add
rows to the lid in `menu.py` and `game/ui/menu.py`: let one agent own the
lid's layout and the other send a request). Overlay, Saves and settings,
and Audio own no file that another lane owns, so each can run beside any
other lane as long as their small edits to shared files are taken one at a
time.

```mermaid
flowchart TB
  subgraph W1[Wave 1, in parallel]
    F1o[Overlay lane: F1]
    F2s[Saves lane: F2 + 10.1]
    F3i[Input lane: F3]
    Fa[Audio lane: sound builders]
  end
  subgraph W2[Wave 2]
    P[10.2 pause sheet]
    C1[c: controls pane v1]
    Dm[d: music engine]
    Fw[f: wiring + slow time]
  end
  subgraph W3[Wave 3]
    A[a: instructions + About]
    B[b: controllers]
    E[e: now-playing]
  end
  F1o --> P --> A
  F1o --> C1
  F1o --> E
  F2s --> Dm --> E
  F3i --> B
  F3i --> A
  Fa --> Fw
```

When an item here is finished, update its section (status today, and
anything that changed in the plan) in the same change, and add the
DECISIONS entry it names.
