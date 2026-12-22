# game/scenes

Scenes are where the modules meet. The simulation, the renderer, the art, the
UI, the audio and the content layer never import each other; a scene reads
one and feeds the next. `game/app.py` owns the window, keeps a registry of
scenes (`SCENES`) and calls the active one every frame. What must outlive a
scene change lives in the session (`session.py`).

The full account, function by function, is
[docs/handbook/architecture_advanced.md](../../docs/handbook/architecture_advanced.md)
sections 3 and 6 to 8 (the app and the free-flight scenes) and 15 (the story
scenes). This file is the module's working notes.

```bash
.venv/bin/python main.py                          # the menu: 0 LEARN TO FLY, 1 FREE FLIGHT, 2 STORY
.venv/bin/python main.py --scene build            # the workshop
.venv/bin/python main.py --scene stories          # the menu on its story picker
.venv/bin/python main.py --scene controls         # the Controls page (C on the lid)
.venv/bin/python main.py --story red_dust         # a story at once
.venv/bin/python main.py --preset orbit           # jump straight to a flight situation
.venv/bin/python main.py --preset landed --design Hopper
.venv/bin/python tools/shots.py --out /tmp/shots  # every preset, the workshop, the menu and the picker, hidden, plus a contact sheet
.venv/bin/python tools/smoke.py --out /tmp/smoke  # the free-flight loop, hidden: menu, workshop, flight, the card, saves
.venv/bin/python tools/story_smoke.py --out /tmp/story   # every story to every ending, hidden
```

Add `--hidden --frames N` to any `main.py` line when a script runs it.

## Contents

- [The scenes](#the-scenes)
- [Files](#files)
- [Controls](#controls)
- [One frame](#one-frame)
- [The camera](#the-camera)
- [The session](#the-session)
- [The menu](#the-menu)
- [The Controls page](#the-controls-page)
- [The workshop](#the-workshop)
- [The flight report and the goal clock](#the-flight-report-and-the-goal-clock)
- [The opening](#the-opening)
- [Flight toasts worth knowing](#flight-toasts-worth-knowing)
- [Story mode](#story-mode)
- [Presets](#presets)
- [Driving the game from a script](#driving-the-game-from-a-script)
- [Adding a scene](#adding-a-scene)
- [Changing direction](#changing-direction)
- [Measured cost](#measured-cost)
- [Known limits](#known-limits)

## The scenes

Seven names in `game.app.SCENES`; each module is imported on first use.

| Name | Class | What it is | Entered by |
|---|---|---|---|
| `menu` | `menu.MenuScene` | The title: the lid of a model-kit box | a plain start; Esc twice; the workshop's MENU button; a story run put down or finished (`page="stories"`, the picker) |
| `stories` | `menu.StoryPickerScene` | The same scene, opened on its story picker | `--scene stories`; `tools/shots.py` |
| `build` | `build.BuildScene` | The workshop, which is the launch pad | FREE FLIGHT after the first launch; `B` in flight |
| `flight` | `flight.FlightScene` | Free flight | FREE FLIGHT the first time (the cold open); LAUNCH; `--preset` |
| `story` | `story.StoryScene` | Story mode's dialogue scenes and the story card | `start_story`; the director handing back |
| `story_flight` | `story_flow.StoryFlightScene` | A story's flight: `FlightScene` with a `StoryDirector` | a flight beat (`StoryFlow.go`) |
| `controls` | `controls.ControlsScene` | The Controls page: every control in three tabs, and changing them | the lid's Controls row (`C`); `--scene controls` |

`App.opening_scene()` is `--scene` if given, `flight` for `--preset`, else
the menu. `App.free_flight_scene()` is what FREE FLIGHT opens: the pad for a
first-time player (`session.cold_open`), the workshop afterwards.
`--story NAME` calls `start_story`. `--scene story_flight` cannot start on
its own (it needs a run): use `--story`.

## Files

| File | What it is |
|---|---|
| `base.py` | The `Scene` contract and a do-nothing `BaseScene` |
| `session.py` | `Session`: the rocket on the workbench, its name, the logbook, awake worlds, goal bests, story progress, the controls; reads and writes `saves/` |
| `menu.py` | `MenuScene` and `StoryPickerScene`: the lid, the picker, the box art; `start_story` |
| `menu_kits.py` | Which kits the menu offers, with no pygame: kit 0 (the tutorial, `TUTORIAL_STORY`, `tutorial_on()`), the picker's order and keys (`picker_stories()`), and who counts as new (`first_launch(session)`) |
| `build.py` | `BuildScene`: the workshop, which is the launch pad |
| `build_edit.py` | Placing and removing parts with mirror symmetry (pure functions, tested headless) |
| `build_info.py` | What the workshop tells the builder UI besides the numbers: the parts list, where each note points, the goal rows |
| `build_pad.py` | `BuildPad`: the workshop on a pad. The left stick moves a pointer; its buttons become mouse events handed straight to `BuilderUI.handle_event` (never posted), and L1 / R1, mirror, next goal and LAUNCH go through `BuilderUI.act`; it keeps the workshop's caps on the device in use (`BuilderUI.set_labels`) |
| `controls.py` | `ControlsScene`: the Controls page (below) |
| `controls_rows.py` | Which rows each Controls tab lists, in which group, and which are fixed: `page_rows(tab)`, `owner(...)` (no pygame use) |
| `key_text.py` | Key words for the device in use: `word(app)` and `fill(app, text)` turn a sentence's `{key:ACTION}` into "Space", "Cross" or "RT" after the run's bindings (`game/content/key_words.py`) |
| `flight.py` | `FlightScene`: owns the `World` and wires everything together |
| `flight_controls.py` | Keyboard and mouse for flight: looks each press up as a "flight" action in the run's bindings (`game/input`) and carries it out (`act`); the old key tuples are the defaults, kept for tests and the smokes. `throttle_cap(scene)` is the most the pilot's keys open the throttle: a story flight's `Flight.max_throttle`, else all of it |
| `flight_camera.py` | `FlightCamera`: one continuous zoom from the rocket to the solar system |
| `flight_view.py` | Sprite cache, worlds, orbit circles, trajectory, pad, canopies, the craft. `SpriteCache.fixed(key, bake)` keeps any sprite that never changes, baked on first use; `SpriteCache.beside` lists what stands beside a site's base, drawn with it behind the rocket (Marmalade beside Io's camp) |
| `flight_labels.py` | What is written on the world on the UI layer: world names, HIGH and LOW labels, the opening call-out (and free flight's later steps on the same plate, stepping round the HUD) |
| `flight_callouts.py` | Free flight's numbered call-outs after the opening's Space: the climb's steps 2 to 4 and the parachute's 5 (`next_step`, `FlightSteps`; below). Pure |
| `flight_nudges.py` | `CoastNudge`: once a flight, a long safe coast at normal time says how to hurry time (below). Pure |
| `flight_effects.py` | `ScreenFeel` (shake, a quake, flash, the big title), `EventReactions` (one `on_<kind>` per sim event) and `say` (every flight toast). `ScreenFeel.quake(amount)` shakes as the ground itself shakes: slow to die away, and as strong zoomed out as close up (`QUAKE_MAX_PX`, `QUAKE_DECAY`), where a knock's shake fades with the zoom |
| `flight_report.py` | `FlightReport`: telemetry, slow motion, the report card, the goal clock |
| `flight_goals.py` | `GoalToasts`: what free flight's goals say in toasts, and in what order (the goal at liftoff, the splits as one line, the active goal last, the next goal after it) |
| `hud_feed.py` | `World` to `HudState`, `AudioState`, `LanternInput` and the report's telemetry `Sample`; a `ClockFace` to `HudState` |
| `presets.py` | The `--preset` situations |
| `mars_base.py` | The Mars base sprite, drawn where a system has a `base` site (and Io's camp). Each feature is painted through its own `Canvas.window`, so the first bake takes about 0.14 s, not most of a second |
| `story.py` | `StoryScene`: a script knot over a backdrop, against the story's clock; the story card |
| `story_stage.py` | The backdrops story scenes play on (with Marmalade beside the Io camp, `Look.volcano`), and the boarding animation |
| `story_flow.py` | `StoryFlow` (one run across scenes), `start_story`, `StoryFlightScene` |
| `story_director.py` | `StoryDirector`: runs a story flight inside the flight scene |
| `story_climb.py` | `Climb`, the director's helps for a taught climb (`StoryDirector.climb`): PROGRADE after the cut, the nose held level at the top, UP if it falls back, a dry tank's own card, the engine off in orbit, and the hand-over ("Let Hale fly it") |
| `story_overlay.py` | What a story flight draws over the flight scene (radio strip, objectives, call-outs, hint card) and Red Dust's `Storm` |
| `story_plates.py` | Where the story flight's plates and leaders go: leaders that cross, the landing place's side, the decals kept whole |
| `eruption.py` | `Marmalade`, Warm Ground's volcano: her stage and heat on the story clock (`stage_for`, `heat_for`, `follow`), her eruption (`wake`, `update`) and her particles (`draw`), and whether a place is on her cone (`on_her`). Pure but for drawing |
| `eruption_flight.py` | Marmalade in a story flight: the director's hooks (`attach`, `update`, `draw`), what her waking does, the descent lander in the hold (`clock_out`), and her plate and edge tag on the overlay (`draw_marks`) and on the box art (`draw_box_plate`). It keeps the names of the two below (`eruption_flight.PullUp`, `stay_put`, `TAG_PAD`, ...) |
| `eruption_hold.py` | The descent lander in the hold as she wakes, flown by the game since the pilot's hands are off: `needs_pull_up` (in the air on a path that dips under the low orbit), `PullUp` (the scene's autopilot: nose up, a steady climb, then a lean along its orbit; `can_climb` picks the long or short hold), and, by name, `on_the_ground` and `stay_put` from `story_hold.py` |
| `story_hold.py` | Any story clock run out mid-flight (DECISIONS entry 86): a rocket touching the ground or standing on it stays put through the hold, as on Warm Ground (`on_the_ground`, `stay_put`: the engine cut, any autopilot let go, the steering help on `STAY_PUT_STEERING`, UP). `clock_out` at the clock-out, `keep` every frame of the hold (one that comes down in the hold stays put too, unless an autopilot is flying it: `flying_itself`, so Warm Ground's pull-up climbs on). The director calls both |
| `eruption_tag.py` | Where her edge tag goes: at the view's edge when she is off screen, or just past the HUD pieces she is behind, its arrow pointing at her (`spot`), clear of the HUD and of what the overlay has drawn. `behind` has a margin each way (`BEHIND_IN`, `BEHIND_OUT`), so she does not flicker between plate and tag; `stop_short` ends her plate's leader before a piece she is just under |
| `io_volcano.py` | Marmalade's cone as pixel art, like the rockets: three pictures (asleep, stirring, awake), baked once, stood on the ground (`draw_cone`) |
| `tuning.py` | The free-flight scenes' numbers: camera, drawing, controls, effects, presets, the report sequence, the opening, the workshop. The menu and story scenes keep theirs in a table at the top of their own file |

## Controls

Every table here is read from the code. The root
[README](../../README.md#controls) has the same tables for players.

Since Stage 7.5a every key is an **action** (`game/input/actions.py`): a
named thing the player does (`stage`, `steer_left`, `card_again`,
`story_retry`), in one context (flight, the flight card, a story flight's
hint card, the story card, the workshop, the menu, the picker, a story
scene). Scenes ask the run's bindings, `bindings.of(app)` (that is
`app.session.bindings`, or the defaults when a stand-in scene has no App),
"which action did this event press here?" (`pressed(event, context)`) and
"is this held?" (`held(action)`), never a key. A card on screen is asked
first: the flight card (`FlightReport.handle_event`) before the flight, a
story flight's hint card in `StoryDirector.handle_event`. The default keys
are `game/input/defaults.py`; `tools/controls_table.py --markdown` prints
every default, keyboard and pads, from it (pasted at the end of this
section, [All the defaults](#all-the-defaults)). Esc, F3 and F12 stay the App's (`App._handle_event`).

Since Stage 7.5b a PlayStation or Xbox pad works too (`app.pads`,
`game/input/pad.py`), and the last device used decides which pictures every
key hint shows (`app.device`, `game/input/device.py`): a scene draws
`device.cap(app, action)` or swaps a hint list's caps with
`device.swap_caps(app, hints, context)`, and fills a sentence's key words
with `key_text.fill(app, text)`. Since Stage 7.5c the player can change any
control that is not fixed on the Controls page; the tables below are the
defaults.

### Everywhere

The App keeps three keys (`App._handle_event`): `Esc` (below), `F3` (frame
times) and `F12` (a PNG into the project's `captures/`). A pad's Options /
Menu button is Esc: the key and the button both call `App.press_escape`.
While the Controls page waits for a key (`scene.capturing`), F3 and F12 go
to the page instead, which refuses them with a note.

**Esc** goes to the scene's `on_escape()` first (not while paused). If the
scene does not use it, `App.escape()` decides:

- On the lid (and with no menu scene at all) the first Esc says
  `strings.MENU_QUIT_AGAIN` ("Esc again to quit. Your progress is saved.";
  `MENU_QUIT_AGAIN_UNSAVED`, "Esc again to quit.", in a `--fresh` or
  scripted run, whose saves are kept in memory)
  and a second within `ESC_AGAIN_S` (2.5 s) quits. The lid's Quit row quits
  at once.
- In a flight (free or a story's) it pauses (`game/pause.py`, `app.paused`,
  DECISIONS entry 71): the App skips `scene.update` and sends the scene no
  events, so the world and a story's clock wait under the pause plate
  (`game/ui/pause_plate.py`). The plate's rows are the "flight_card"
  actions in the device's own caps: any key or pad button carries on (and
  is used up, so Space does not stage), R / Triangle / Y flies again
  (`restart()`, or the director's `retry()`; not while the crew fly), B /
  Circle / B goes to the workshop (free flight only), and Esc or Options /
  Menu, however late, goes to the menu (a story run is saved and the picker
  opens). A click on a row does what it says. While held, the sound
  engine's one-shots wait with the world (`game/pause_sound.py`) and the
  music plays on; the HUD's toasts finish moving but are not read on
  (`Hud.settle`), and free flight's step call-out is not drawn. Leaving the
  window (WINDOWFOCUSLOST, WINDOWMINIMIZED) pauses a flight and pauses the
  mixer and the music until the window comes back, with no new sound
  started meanwhile. A free flight with its report
  card up is not paused (Esc is the card's). A scripted run pauses only when
  it asks: `AppOptions(pause=True)` for Esc, `pause_away=True` for the
  window.
- Anywhere else (the workshop, or a flight with `config.PAUSE` off) the
  first Esc shows `strings.MENU_ESC_AGAIN` ("Esc again for the menu. Your
  rocket will wait."), or in a story's flight
  `strings.MENU_ESC_AGAIN_STORY` ("Esc again for the menu. The story waits
  here."), and a second within `ESC_AGAIN_S` goes to the menu, keeping the
  session.

What `on_escape()` does in each scene:

| Scene | Esc |
|---|---|
| Menu | the picker goes back to the lid; on the lid, the App's rule (asked once, then quit) |
| Workshop | puts the held part away; with nothing held, the App's rule |
| Flight | puts a landing or adrift card away; from a crash card goes to the workshop; otherwise the App's rule (pause) |
| Story scene | saves the run and goes to the story picker (one press) |
| Story flight | the App's rule (pause); the second Esc saves the run and opens the picker (`StoryFlow.to_menu`) |
| Controls page | cancels a row waiting for a key; otherwise back to the lid, its Controls row chosen |

### Menu

| Input | Does |
|---|---|
| `0`, `1`, `2` (and the keypad), or a click | Pick a kit: LEARN TO FLY (the tutorial story, started at once), FREE FLIGHT, STORY; on the picker, a story: `0` the tutorial, then `1`, `2`, `3` (`DIGITS`) |
| Up / `W` / Left, Down / `S` / Right / `Tab` | Move the selection |
| `Enter`, keypad Enter, `Space` | Do the selected item |
| `R` | On the picker, with a run paused: start that story over (`RESTART_KEY`) |
| `Backspace` | On the picker: back to the lid |
| `C` | On the lid: the Controls page (`CONTROLS_KEY`; not an action, as Esc is not) |
| `M` | On the lid: music on or off, kept in `progress.json` (`MUSIC_KEY`; not an action either) |

### Workshop

| Input | Does |
|---|---|
| Left click | Pick a part on a sprue, place it on the mat, press a button |
| Right click | Remove the part under the cursor; off the mat (or on an empty cell) it puts the held part away |
| `1`-`9`, `0` (and the keypad) | Pick a part on the first sprue: pod, short tank, tall tank, Bell engine, Wick engine, booster, decoupler, girder, nose cone, fin |
| `Shift` + `1`-`4` | Pick a part on the second sprue: landing leg, parachute, sample canister, escape tower |
| `M`, or MIRROR | Mirror symmetry on and off |
| `G`, or the goal arrows | The next free-flight goal to be timed against (saved) |
| `Tab`, or the die button | Roll a new name (the mark number is kept) |
| STARTER, EXPLORER, HOPPER | Load a starter (a new name, back to Mk I) |
| CLEAR | Clear the mat |
| `Enter` (or keypad Enter), or LAUNCH | Launch if `RocketDesign.validate()` agrees; otherwise the reason shakes |
| MENU | Back to the menu |

The number keys follow the order on screen: the categories in
`game/ui/style.py` `CATEGORIES`, then `PALETTE_ORDER` (`game/sim/parts.py`)
inside a category. The first `style.WS_SPRUE_MAIN` (10) parts get `1`-`9`,
`0`; the rest `Shift` with `1`-`9`. A new tank or engine therefore moves
every later key. The keys reach `BuilderUI._key` (`game/ui/builder.py`) as
data: `BuildScene` hands it the bindings' "workshop" keys with
`BuilderUI.set_keys` (the UI never imports `game/input`; it starts with the
same defaults, `builder.DEFAULT_KEYS`). Shift with a slot's first key (the
number row) picks from the second sprue. Tab (`rename`) is caught by
`BuildScene.handle_event`. The tooltip lines are built in
`build_info.part_infos()` from `strings.PART_STAT_*`.

### Flight

| Key | Does |
|---|---|
| `A` `D` or `Left` `Right` | Steer (A turns the nose to the left) |
| `W` `S`, `Shift` `Ctrl` or `Up` `Down` | Throttle up, throttle down (hold). Slow near zero for hovering: the rate is `THROTTLE_RATE` times `max(THROTTLE_FINE_FLOOR, throttle)`, about 3.25 s from off to full |
| `Z`, `X` | Full throttle, engine off |
| `Space` | Light the engine when standing on the ground; otherwise let go of a stage |
| `T` | Cycle the steering help: hold, prograde, retrograde, up, off (`tuning.SAS_CYCLE`) |
| `C` | Parachute: open now if falling through air, otherwise arm it (`World.deploy_parachutes`) |
| `E` | Fire the escape tower (`World.fire_escape`) |
| `,` `.` | Slower, faster time. A refusal says why in a toast |
| `M` | Map view on and off |
| mouse wheel, `-` `=` (also `+`, keypad `+` `-`) | Zoom |
| `R` | Strike a match: back to the pad with the same rocket |
| `H` | Hide or show the HUD (a note says "H brings it back" for `HUD_HIDDEN_NOTE_SECONDS`, 3 s) |
| `K` (or `F1`) | Hide or show the key strip. It shows by itself in the first `tuning.HINT_FLIGHTS` (3) flights of a run and folds away `HINT_FOLD_SECONDS` (20 s, counted while off the ground) after liftoff, never over the map or a card; K brings it back and pins it, map view included (`FlightScene.toggle_hints`, `_hints_showing`). The strip names K, because on a Mac F1 dims the screen unless Fn is held |
| `B` | Back to the workshop with the rocket that was launched |

The keys are the "flight" actions' (`game/input/defaults.py`); the tuples at
the top of `flight_controls.py` are their defaults under the old names. Any
action in `actions.PILOT` (steering, throttle, Space, T, C, E; the keys are
`PILOT_KEYS`) takes over from an autopilot. The key strip (`strings.HINTS_PAD`, `HINTS_FLIGHT`,
`HINTS_LANDED`, `HINTS_CRASHED`, short labels so the ten flight keys stay two rows deep at
1024x576) does not list `C`, and lists `E` only on the pad, in free flight,
with an escape tower aboard; story flights show
`strings.HINT_CHUTE` and `HINT_ESCAPE` as call-outs when the step needs
them, and their throttle, steering and braking call-outs borrow the `W`,
`A` and `Z` entries of `HINTS_FLIGHT` (so braking reads "Z X Full /
off"). Which list shows is the scene's choice (`FlightScene._hud_state`):
the pad keys until this flight lifts off (after `R` too), the flight keys in
the air, the same keys on the ground after a landing but with `Space` as
"Engine on" (`HINTS_LANDED`: that is what it does there), and after
a crash the crash keys, which show in every free flight (not only the
first three) until the card comes up, and all the time with
`FLIGHT_REPORT` off. `K` (or `F1`) after a crash puts the crash keys away and
brings them back (`FlightScene.crash_keys_hidden`). A story flight shows
none (`StoryDirector.fill_hud`).

With a report card up: after a crash `R` flies again and `B` or `Esc` goes to
the workshop; after a landing (or the "adrift" card) `Space`, `Enter` or `Esc`
puts the card away (`card_carry_on`; its default keys are `DISMISS_KEYS` in
`flight_report.py`), and lifting off does the same. The card's `card_again`
and `card_workshop` are `R` and `B`, the flight's own keys, so on the
keyboard they also work in the slow motion before the card. The card ignores keys for `REPORT_KEY_GRACE` (0.35 s).

### Story scenes and story flights

| Where | Key | Does |
|---|---|---|
| Story scene | `Space`, `Enter`, keypad Enter, a click | Finish typing the line, then go on (and skip a `@wait`) |
| Story scene | `1`-`9` (and the keypad), a click | Pick a choice |
| Story scene | `Up` `Down`, then `Space` or `Enter` | Light a choice, then pick it. With nothing lit, `Down` lights the first and `Up` the last. Space or Enter picks only a choice the arrows lit (`StoryScene._key_hover`), never one the mouse is resting on; moving the mouse takes the highlight back |
| Story card | `Enter`, `Space` | Back to the story picker |
| Story card | `R` | The same story again from its first beat |
| Story flight | the flight keys | As in free flight, except `B` (swallowed: no workshop) |
| Story flight | `R` | This flight again from its start; not in a watched flight |
| Story flight, hint card up | `R`, `Space`, `Enter` (`RETRY_KEYS`) | Try again. A missed abort, or a landing site gone by in orbit (`passed`, DECISIONS entry 83), also restarts by itself once the card has been read (`AUTO_RETRY_READ_S`, 7 s of card, DECISIONS entry 85; the reasons are `story_director.AUTO_RETRY_REASONS`). The story clock holds while the card is up; its seconds count only into the run's time (DECISIONS entry 82) |
| Story flight, hint card up | `G` (`SKIP_KEYS`) | Go on without it, on a skippable flight. Where the crew can fly the flight instead (`Flight.hand_over`: Warm Ground's climb, after two failed climbs), the card shows `G` with "Let Hale fly it" beside `R` "Fly it again", and `G` hands it over (`story_climb.py`) |
| Story flight, countdown or watched | the pilot keys | Swallowed (the crew fly) |

### All the defaults

Every action's default keys and its PlayStation and Xbox buttons, pasted
from `tools/controls_table.py --markdown` (2026-12-04; paste it again when
a default changes). A player's own changes on the Controls page win over
these.

#### Everywhere (the App)

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Esc` | Options | Menu | A scene uses it first (a held part, a card, the picker, the Controls page). In a flight: pause, and Esc again for the menu (a story run is saved and the picker opens). In the workshop (and a flight with the pause off, or a scripted run's): twice within 2.5 s for the menu. In a story's talking scene: save and go to the picker. On the menu: twice within 2.5 s to quit (its Quit row quits at once) |
| `F3` | - | - | Frame times |
| `F12` | - | - | Save a PNG into the project's captures/ |

#### Flying

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Space` | Cross | A | On the ground with the engine idle: light the engine. Otherwise: let go of a stage |
| `A`, `Left` | Left stick left, D-pad left | Left stick left, D-pad left | Steer left (the nose turns to the left) |
| `D`, `Right` | Left stick right, D-pad right | Left stick right, D-pad right | Steer right |
| `W`, `Left Shift`, `Right Shift`, `Up` | R2 | RT | Throttle up (hold; slow near zero) |
| `S`, `Left Ctrl`, `Right Ctrl`, `Down` | L2 | LT | Throttle down (hold) |
| `Z` | Triangle | Y | Full throttle |
| `X` | Circle | B | Engine off |
| `T` | Square | X | Cycle the steering help: hold, prograde, retrograde, up, off |
| `,` | L1 | LB | Slower time |
| `.` | R1 | RB | Faster time (a refusal says why) |
| `=`, `+`, `keypad +` | Right stick up | Right stick up | Zoom in (also the mouse wheel) |
| `-`, `keypad -` | Right stick down | Right stick down | Zoom out |
| `M` | Create | View | Map view on and off |
| `E` | D-pad up | D-pad up | Fire the escape tower |
| `C` | D-pad down | D-pad down | Parachute: opens now if falling through air, otherwise opens itself on the way down |
| `H` | not set | not set | Hide or show the HUD |
| `K`, `F1` | L3 | LS | Hide or show the key strip |
| `R` | not set | not set | Strike a match: back to the pad with the same rocket (in a story: this flight again) |
| `B` | not set | not set | Back to the workshop with the rocket that was launched (nothing in a story) |

#### The flight card (asked first while it is up)

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Space`, `Enter`, `keypad Enter` | Cross | A | After a landing, or adrift: put the card away and carry on |
| `R` | Triangle | Y | Fly the same rocket again |
| `B` | Circle | B | Back to the workshop |

#### A story flight's hint card (asked first while it is up)

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `R`, `Space`, `Enter`, `keypad Enter` | Cross | A | Try the flight again |
| `G` | Square | X | Go on without it (a skippable flight), or let the crew fly it (Warm Ground's climb, after two misses) |

#### The story card

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Enter`, `keypad Enter`, `Space` | Cross | A | Back to the story picker |
| `R` | Triangle | Y | Play the story again from the top |

#### The workshop

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `1`-`9`, `0` (number row or keypad) | not set | not set | Pick a part on the first sprue (Shift with the number row: the second sprue) |
| not set | L1 | LB | The previous part on the sprue |
| not set | R1 | RB | The next part on the sprue |
| not set | Left stick | Left stick | Move the pointer |
| not set | Cross | A | Click: pick a part, place it, press a button |
| not set | Circle | B | Remove the part under the pointer, or put the held part away |
| `M` | Square | X | Mirror symmetry on and off |
| `Tab` | Triangle | Y | Roll a new name |
| `G` | Create | View | The next free-flight goal to be timed against |
| `Enter`, `keypad Enter` | R2 | RT | LAUNCH, if the design can fly; otherwise the reason shakes |

#### The menu and the story picker

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `0`-`9` (number row or keypad) | not set | not set | Pick the kit with that number (0: LEARN TO FLY, 1: FREE FLIGHT, 2: STORY; on the picker, a story) |
| `Up`, `W`, `Left` | D-pad up, Left stick up | D-pad up, Left stick up | Move the selection up |
| `Down`, `S`, `Right`, `Tab` | D-pad down, Left stick down | D-pad down, Left stick down | Move the selection down |
| `Enter`, `keypad Enter`, `Space` | Cross | A | Do the selected item |
| `Backspace` | Circle | B | On the picker: back to the lid |

#### The story picker

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `R` | Triangle | Y | When a run is paused: start that story over |

#### Story scenes

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Space`, `Enter`, `keypad Enter` | Cross | A | Show the whole line, then go on |
| `1`-`9` (number row or keypad) | not set | not set | Pick a choice |
| `Up` | D-pad up | D-pad up | Highlight the choice above |
| `Down` | D-pad down | D-pad down | Highlight the choice below |

#### The Controls page

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Left` | L1 | LB | The tab to the left |
| `Right` | R1 | RB | The tab to the right |

## One frame

```
App                       FlightScene
---                       -----------
events ----------------->  App keeps Esc, F3, F12; a story director may swallow a key;
                           the report card may use it; then FlightControls:
                           scene.throttle, scene.steer, world.stage(), world.set_warp(), C, E, camera zoom
scene.update(dt) ------->  autopilot (if any) or the player's throttle -> vessel.input_*
                           world.step(dt)
                           world.drain_events() -> EventReactions: particles, sound, toasts, shake
                                                -> Discoveries (the hook): a world wakes
                                                -> FlightReport: telemetry, the goal tracker, the card
                                                -> the story director (in a story): objectives, radio, the clock
                           camera, exhaust particles, HUD easing, lantern flame and candle, audio layers
ui.fill(clear)
scene.draw(renderer, ui)   begin_frame -> background -> orbit circles -> star and worlds (far to near)
                           -> trajectory -> pad, debris, canopies, vessel -> particles -> flame (screen space)
                           -> labels and HUD onto the UI surface -> card or story overlay -> end_frame(ui)
flip
```

Particles live in the frame of the body the vessel is around, and are advanced
by simulated time (so they stay with the rocket under time warp). Clouds and
star twinkle use real time (`session.clock`).

## The camera

There is no separate map scene. The camera is a function of where the vessel
is plus one eased number, the half-height (metres from the screen centre to
its top edge), and two small pieces of state carried from frame to frame
(below):

- **Zoom follows altitude.** Close on the pad; as the rocket climbs the view
  pulls back until the whole world is on screen from orbit. The wheel
  multiplies that framing. `M` swaps to the map framing, which fits the moons'
  orbits; wheel out further and the whole system comes into view.
- **Focus frames whatever fits.** It slides from the vessel to the centre of
  the world it is around, then to that world's parent, as the view widens.
- **Up is local near the ground.** The ground is always down for launches and
  landings. Higher up, or zoomed out, up is fixed to world +y so orbits read
  as circles.
- **The vessel becomes an icon.** It never draws smaller than
  `tuning.VESSEL_MIN_PX`; its exhaust plume and the big bursts grow with it,
  so a burn is visible from the orbit view.
- **The roll is carried.** The rotation is kept within half a turn and moved
  the short way each frame, so laps of a low orbit cannot bank whole turns
  that would spin the view on the way down or after `R`. With no lap in
  between it equals the formula exactly.
- **A sphere-of-influence change is eased.** On the frame another world
  captures the vessel the focus would jump to the new world's centre; the
  difference is kept and eased away at `tuning.CAM_SOI_EASE_RATE` (2 per
  second). It is zero at all other times. Side effect: `R` pressed around
  another world eases back to the pad over about a second instead of cutting.

## The session

`app.session` (a `Session`, created by the App) is what the scenes share:

| Field | What | Saved in |
|---|---|---|
| `design`, `name` | The rocket on the workbench and its `NameTag` | `saves/last_design.json`, on every edit, on LAUNCH, on the first liftoff of a flight, and when leaving the workshop |
| `borrowed` | The rocket was handed over by `--preset` or `--design`: `save_design()` writes nothing until an edit, a new name or LAUNCH makes it the player's, so their saved rocket is kept | not saved |
| `logbook` | Flights flown, firsts achieved, the height record | `saves/progress.json` |
| `awake` | Which worlds have been woken | `saves/progress.json` |
| `records` | The best time for each free-flight goal | `saves/progress.json` |
| `goal_id` | The goal the player picked in the workshop (`""`: the first not yet met) | `saves/progress.json` (`"goal"`) |
| `stories` | Story progress: endings reached, best times, the run in progress (`StoryProgress.to_dict()`) | `saves/progress.json` |
| `seen_opening` | The player has launched at least once: later FREE FLIGHTs open the workshop | `saves/progress.json` |
| `story` | The `StoryFlow` being played, if any | not saved (it saves `stories`) |
| `bindings` | Which keys and pad buttons do which action, and the Button pictures choice (`game/input/bindings.Bindings`); scenes find it with `bindings.of(app)`. A story flight's sandbox session has its own, unused: the scenes read the App's | `saves/controls.json` (`save_controls()`), after every change on the Controls page; only the rows changed from the defaults |
| `clock`, `flights`, `title_shown` | Cloud drift time, flights this run (the key strip shows for the first `HINT_FLIGHTS`), the title has had its moment | not saved |

`Session.start(SaveStore(dir))` reads the files; `SaveStore(None)` keeps
everything in memory. Whatever part of a save cannot be read, or is valid
JSON of the wrong shape, is left out as if it were missing (the design and
its name load together or not at all) and is overwritten by the next save;
nothing tells the player. `Session.cold_open` says whether FREE FLIGHT
should open on the pad, and `mark_opening_seen()` is called on the first
liftoff. `story_progress()` and `save_story(progress)` read and write the
story slot.

How a run picks its saves (`App._start_session`), first match wins:

1. `AppOptions(saves_dir=DIR)` (scripts only, no command-line flag): files in `DIR`.
2. `--fresh`: memory only, even if `FAR_LANTERN_SAVES` is set.
3. `--frames` or `--hidden` without `FAR_LANTERN_SAVES`: memory only.
4. Otherwise `$FAR_LANTERN_SAVES`, else `saves/` in the project folder.

So screenshots and tests always see a first-time player and never touch a
real save. `tools/smoke.py` and `tools/story_smoke.py` use the first: their
files go to `<out>/saves`. Scripted runs also seed the name generator, so
the rocket's name repeats; a visible `--fresh` run does not. F12 is not
covered by any of this: it always writes into the project's `captures/`.
Story flights fly in a separate in-memory sandbox session
(`StoryFlow.session`), so nothing a story flight does reaches free flight's
rocket, logbook, worlds or bests.

The `--seed` given at start is carried across `B`, LAUNCH and the menu
(every switch passes `seed=self.system.seed`).

## The menu

`MenuScene` draws the lid of a model-kit box (`game/ui/menu.py`) over live
box art from the real renderer: the rocket FREE FLIGHT will fly, on its pad
at `t = 0`; on the picker, the highlighted story's last flight with its
clock decal. Warm Ground's box art is framed wider (`ART_WIDE`), so
Marmalade stands asleep beside the lander and the camp's domes, her puffs
already rising (`ART_VOLCANO_SETTLE_S`), with her MARMALADE plate
(`eruption_flight.draw_box_plate`: clear of the lid's print and the NOW
PLAYING card's corner, and sliding off with the lid).
Items: LEARN TO FLY (kit 0, the tutorial story *Round Before
Tea*, only when `menu_kits.tutorial_on()`: `config.TUTORIAL`, story mode and
the story itself), FREE FLIGHT, STORY (only when `config.STORY_MODE` is on
and there is a story), Music (a small row, key `M`), Controls (a small row
like Quit, key `C`, only when the App has the `controls` scene), Quit. Which kit is highlighted when the lid opens
(`MenuScene._default_selection`): LEARN TO FLY for a first-time player, one
who has not played it and has not flown (no `seen_opening`, no story
finished, the tutorial or another, and no tutorial run put down:
`menu_kits.first_launch`), FREE FLIGHT for everyone else; on the picker,
kit 1. While LEARN TO FLY is highlighted the lid shows the tutorial's own box
print (its rocket, clock decal and blurb, `_story_print`). Story flights fly
in a sandbox session, so finishing a story does not set `seen_opening`; the
story records are what stop it being highlighted. The STORY kit's small
print is `strings.MENU_STORY_LINE`. The
picker lists `menu_kits.picker_stories()` (the tutorial first as `0`, then
`stories.listing()` from `1`) with run times, the best ending reached and the best time to it (`best_ending`), a
paused run's clock, a "Start over" row under a paused run (item id
`restart:<id>`, `strings.PICKER_RESTART` with the key cap
`PICKER_RESTART_KEY`; the key itself is `RESTART_KEY`, `R`), and Back.

Opening a kit slides the lid off (`SLIDE_S`, 0.45 s). For free flight the
camera eases (`EASE_S`, 0.6 s) onto the flight scene's first framing, then
switches to `app.free_flight_scene()` (the pad with `intro=True`, or the
workshop, which eases in from there): no cut. A story calls
`start_story(app, id, seed, resume=True)`, which resumes a saved run of
that story or starts a new one; Start over passes `resume=False`, which
begins the story again from the top with a full clock. Kit 0 on the lid
starts its story the same way, with no stop at the picker. The menu's numbers
are the table at the top of `menu.py`; the side panel's, and the steps it
takes to pack itself tighter when the kits do not fit, are in
`game/ui/menu_layout.py`. With the Controls row the lid at 1024x576 takes
one more of those steps: the title drops to the medium stencil.

## The Controls page

`ControlsScene` (`controls.py`) draws a decal sheet over the sky
(`game/ui/controls.py`, numbers `style.CTL_*`). Three tabs along the top,
Keyboard, PlayStation and Xbox (their numbers `1` to `3` are their keys;
Left / Right or L1 / R1 step through them), open on the device used last
(`app.tracker.current`; a pad of neither family is the Xbox tab), or on
`app.switch("controls", tab=...)`. The rows (`page_rows(tab)`) are grouped
Flight, Cards, Workshop, Story and Menus, a key cap or button picture and a
line from `strings.ACTION_LABELS` each. A tab lists what its device has: the
keyboard tab the number keys, the pad tabs the pointer and the part steps
(`KEYBOARD_ONLY`, `PAD_ONLY`); every tab has the choice steps (Up / Down, the
D-pad), since every action with a key or button has a row there and a swap
never lands out of sight. Shown but fixed: the menus'
rows, the numbered rows (one row each for the parts, the choices and the
kits: the numbers on screen are their keys), the pointer's stick, and the
game's own keys at the foot of Menus (Esc, F3, F12, C, M; Options / Menu on a
pad). The pad tabs then have *Button pictures: Auto / PlayStation / Xbox*
(`Bindings.pictures`, which `App.device` applies), and every tab ends with
*Reset to defaults* (`Bindings.reset(tab)`).

Changing a row: Enter or the south button makes it wait (`Capture`) for a
key, or on a pad tab a button from any connected pad (`Pads.press_of`), for
`CAPTURE_S` (5 s), a hazard bar running down. Esc, Options / Menu or a click
cancels. The game's own inputs are refused with a note, and so is an input
that a fixed row has (the number keys); an input another action of the same
context has makes the two swap (`Bindings.rebind`), with a note
(`CONTROLS_SWAPPED`: the other action has this row's old first key in that
input's place, which is its cap only if the input was its first). A row with
nothing to give back (a pad tab's "not set") just takes the input, and the
note says what the other still has (`CONTROLS_TAKEN_SPARE`) or that it has
none (`CONTROLS_TAKEN`). With no pad
plugged in, a pad tab can be read but says "Plug in a controller to change
these." Every change calls `Session.save_controls()` at once and shows at
once in the hints, call-outs and key words, which all read the bindings as
they draw (the workshop reads its keys as it opens). Esc, Backspace or the
east button (Circle / B) goes back to the lid (`on_escape`, since the App quits only from the lid and the
picker), with its Controls row chosen (`menu` takes `select`).

## The workshop

`BuildScene` draws the same world with the same renderer as the flight scene.
Its camera sits at the pad at exactly `BuilderUI.cell_px` pixels per grid
cell, placed so that the grid's bottom-centre point is the pad's ground point;
the rocket is one GPU sprite (cached by `RocketDesign.signature()`) drawn
under the UI's mostly transparent cutting mat.

```
pygame event -> BuilderUI.handle_event -> BuilderAction -> BuildScene._apply
                                                         -> build_edit.place / remove (mirror symmetry)
                                                         -> name.note_edit (a new mark?) -> stats -> save
BuildScene.draw: background -> home world -> pad -> rocket sprite -> held part's preview -> BuilderUI.draw -> end_frame
```

`_apply` handles the action kinds `hover`, `select_part`, `place`, `remove`,
`toggle_symmetry`, `reroll_name`, `clear`, `load_design`, `launch`,
`pick_goal` and `menu`. The decal sheet shows the numbers, the goal picker
(`build_info.goal_rows`, empty when `config.FLIGHT_CLOCK` is off) and the
notes, each numbered with a leader to the part it means
(`build_info.warning_targets`, which finds parts by keywords in the
sentences of `game/sim/design.py`).

LAUNCH does not cut. `_flight_frame()` stands the design on the pad in a
throwaway `World` and asks a `FlightCamera` where it would look; the workshop
camera eases to exactly that framing over `BUILD_EASE_OUT` (0.9 s) while the
panels slide off the edges (`BuilderUI.reveal`), then
`app.switch("flight", design=..., intro=True)` swaps the scenes on a frame
where both draw the same picture. Arriving in the workshop runs the same
ease the other way, with the HUD's pieces sliding in.

## The flight report and the goal clock

`FlightReport` (in `flight_report.py`) is the scene side; the rules, the
wording, the goals and the logbook are in `game/content/` (see its README).

```
every frame      hud_feed.telemetry_sample(world) -> FlightRecorder.record
every SimEvent   FlightRecorder.note; GoalTracker.note

crash            world.time_scale = config.SLOW_MO_SCALE for REPORT_SLOWMO_SECONDS, then the card
landed           (after a real flight) wait REPORT_LANDING_DELAY, or REPORT_AWAKEN_DELAY if a world
                 just woke, then the card as a celebration
adrift           nothing left to do for REPORT_ADRIFT_SECONDS (FlightReport._is_lost): the card
```

"Nothing left to do" is checked only round the home world, with the engine
silent, in three cases:

- **Escaping on dry tanks, no stage left**, unless the path is about to
  arrive at a moon (the first patch enters a moon's pull and the next ends
  in an impact or a closed orbit). A fly-past, or a meeting after the home
  world has been left, still counts as drifting.
- **Escaping after the player cut the engine** with fuel left on a flight
  that never reached orbit, unless the first patch meets a moon (there is
  fuel to brake with, so that is a plan).
- **A dry lob still climbing** whose high point is more than
  `REPORT_ADRIFT_LOB_SECONDS` (60) away.

While the card is up the HUD steps aside: `FlightScene._card_cover` rises
to 1 over `tuning.HUD_CARD_SLIDE` (0.2 s) and drives `Hud.aside`, so every
piece slides off its own edge in whole pixels (no fade), and back when the
card goes. World labels and the flame are hidden while it slides; the key
strip never shows under the card. The card can be put away to keep
watching. A crash is judged by the
telemetry from the moment before the first knock, because a crash is often
a second-long sequence (fins, engine, tank, pod) and by the end of it every
rocket looks as if it "ran out of fuel".

**The goal clock.** `FlightReport.goals` is a `GoalTracker`
(`game/content/goals.py`). It is armed only when the rocket stands on the
home pad and no story clock is in use, so a preset that starts in orbit is
never timed. `clock_face()` gives the decal its face (the story's countdown
if one was set with `use_clock`, else the goal's stopwatch);
`hud_feed.fill_clock` copies it into `HudState`; `candle` feeds the
lantern. Meeting a goal toasts its time and tier and saves a new best in
`session.records`.

**What the goals say** (`flight_goals.GoalToasts`, one per `FlightReport`).
The HUD shows one toast at a time, and a newer one waits until the one up
has been read for `style.TOAST_MIN_READ_S` (2.5 s). A waiting toast with
news (`style.TOAST_KEEP`: the waking line, "made it") keeps its turn; a
plain note waiting gives way to a newer toast (`Hud.toast`). So the order
matters:

- At the first liftoff of a timed free flight whose goal has no best yet,
  `strings.GOAL_LIFTOFF` ("The goal: Get into orbit round Earth.") and then
  `GOAL_LIFTOFF_PAR` ("Par 01:00.", a line of its own) join the "Liftoff."
  toast: a first-time player starts on the pad and has not seen the
  workshop's goal sheet. Where the goal wraps to three lines the par does
  not fit, and comes up next by itself.
- Goals met on the way in the same moment are one line,
  `strings.GOAL_SPLITS` ("On the way: Land on the Moon and wake a world in
  01:42."), in the goals' table order; a goal alone keeps `GOAL_SPLIT`.
- The active goal's "made it" (and its new best) is said last, so it is the
  toast left up.
- `GOAL_NEXT_AFTER_S` (3 s) after the active goal is met,
  `strings.GOAL_NEXT` names the goal the next flight will time ("Next: Home
  again. Up above the air, then back down by the pad."; `goals.next_goal`).
  Only when that is a new goal: a goal picked in the workshop with `G` stays
  picked, so then nothing is said. It waits while a card is up and is
  forgotten when a new flight begins.

Story flights say none of this. On the card, the goal's `QUICKER` hint
(`strings.GOAL_HINTS`) shows only when the goal was met over par
(`report.goal_card`); an unmet goal's card says nothing about speed.

## The opening

- A plain `python main.py` opens the menu. FREE FLIGHT asks
  `App.free_flight_scene()`: the pad for a first-time player
  (`config.COLD_OPEN` and no `seen_opening` flag), the workshop afterwards.
- On the pad before the first liftoff of a flight, with the key hints on
  and the throttle idle, one call-out points at the rocket with
  `strings.OPENING_HINT` (`FlightScene._opening`, `_draw_opening_hint`),
  and the key strip stays folded while it is up. In a story flight it shows
  only where the director's `wants_opening_hint()` says lighting the engine
  is the next step: not from orbit, not in the climb after a landing, never
  while the crew fly. While the call-out greets the flight the `ON_PAD`
  toast ("{name} is ready on the pad.") is not said.
- The key hints stay up for the first `HINT_FLIGHTS` (3) flights of a run,
  and in each of those they fold away `HINT_FOLD_SECONDS` (20 s) after
  liftoff (`hint_clock` counts real seconds off the ground).
- The first time a vessel leaves the atmosphere in a run, the game's title
  card is pressed onto an edge of the screen and its letters arrive one by
  one (`EventReactions.on_atmo_exit`, `strings.TITLE` from `config.TITLE`;
  where it goes is in [game/ui/README.md](../ui/README.md#flight-hud)).
- The first liftoff sets `seen_opening`.
- After liftoff the same plate carries on, one step at a time, numbered on
  from the Space call-out (`flight_callouts.py`, words in
  `strings.FLIGHT_STEPS`, numbers `tuning.STEP_*`): **2** `A D` "Lean over a
  little" (1.5 s after liftoff, until the pilot has steered 0.5 s or 8 s
  pass), **3** `X` "Engine off" (from the "High enough!" toast until the
  engine is cut), **4** for the whole coast up to a high point above the
  air, the low point still in it: `A D` "Turn the nose flat", then "Coast
  to the top" with no key, then `Z` "Burn flat at the top" (3 s before the
  high point; pressed while it burns flat above the air, the nose's plate
  again if the nose wanders off flat, none if it burns back in the air),
  then `X` "In orbit. Engine off" (or `X` "Engine off" if the burn goes on
  past orbit onto a path that leaves). Steps 2 to 4 come only on the run's
  first free flight from the pad (`session.flights` still 0); **5** `C`
  "Parachute" on any free flight, falling with a packed parachute where it
  can open (or above the air of a world that has air, on the way down,
  where C arms it; never toward the Moon, Mercury, Io or Europa, where it
  would never open). Never in a story (the director has its own
  call-outs), with an autopilot, a flight card or the key hints hidden
  (K, or F1). A key on a plate means press it now. The plate points at the rocket
  up and to its right, or steps round the HUD, the HIGH and LOW labels and
  the rocket's path (down and right, then the left, then a plate further
  out: `STEP_CALLOUT_STEPS`), taking first a spot whose leader crosses no
  decal, else the one whose leader crosses least
  (`flight_labels._callout_spot`). It keeps its spot while that is as
  clear as the best (`FlightSteps.spot`, a `PlateSpot`; a new step number
  forgets it): it moves at once when its plate is covered, and after
  `STEP_CALLOUT_PATIENCE_S` (0.5 s) when only its leader is crossed. When
  it moves, it goes where it stays clear longest as the rocket goes on
  moving across the screen (`STEP_CALLOUT_AHEAD_S`), then where it has
  `STEP_CALLOUT_ROOM` round it. Where it goes it settles for
  `STEP_CALLOUT_SETTLE_S` (0.3 s) whatever runs into it (never a move on two
  frames in a row, never chasing a toast still finding its place), and a
  plate that has changed side keeps to that side for `STEP_CALLOUT_SIDE_S`
  (1 s). It gives way to the toasts, which keep
  their place; the toasts are unchanged. A call to act (a toast that names
  a key, DECISIONS entry 80) and the title card are hard: a plate never
  sits over one past its settle. With every spot open to it over one, it
  stands aside, not drawn, for at least `STEP_CALLOUT_ASIDE_S` (0.3 s) and
  until its spot is clear, then comes back there (`flight_labels._aside`;
  DECISIONS entry 77). A pilot who does only what the
  plates say reaches orbit in the Starter
  (`tests/test_scenes_flight_callouts.py`).

## Flight toasts worth knowing

Every flight toast goes through `flight_effects.say(scene, topic, text,
kind, seconds)` with a topic (`"liftoff"`, `"crash"`, `"warp"`,
`"high_enough"`, ...), which asks a story director (if any) whether that
topic may show (`StoryDirector.allows_toast`). A story lets through only
the topics in `story_director.STORY_TOASTS` (the answers to the player's
own keys and the warnings that help them fly: `steering`, `stage_none`,
`chute_armed`, `chute_torn`, `chute_none`, `escape_none`, `warp`, `fuel`,
`escaping`), only
while counting down or flying, and clears the toasts when its hint card
comes up. Free flight says every topic. Three kinds of toast skip `say`:
the `ON_PAD` greeting (free flight only), the App's messages through
`FlightScene.notify` (the Esc note, "screenshot saved") and the `ascent`
preset's autopilot note. Most come
from `EventReactions` (one `on_<kind>` per sim event); a few come from
rules in `FlightScene.update`:

| Toast | When | Where |
|---|---|---|
| "High enough! X now, then burn flat at the top." (`strings.HIGH_ENOUGH`, topic `high_enough`) | once per flight, round the home world, engine burning, still `flying` or `suborbital` (no orbit yet), when the high point passes `tuning.HIGH_ENOUGH_ORBITS` (2) times the low-orbit height | `FlightScene._high_enough_hint` |
| "In orbit around Earth! X, engine off, before it runs away." (`strings.ORBIT_REACHED_BURNING`, topic `orbit`) | the orbit closes while the engine is still lit (otherwise `ORBIT_REACHED`) | `EventReactions.on_orbit_reached` |
| "You are leaving Earth for good. X cuts the engine." (`strings.ESCAPING`) | once per flight, engine burning, the path round the home world escapes and does not meet a moon | `FlightScene._escape_hint` |
| "On course to meet the Moon. X keeps it." (`strings.MEET_AHEAD`) | once per moon per flight, burning from an orbit, when the path first enters a moon's pull | `FlightScene._meet_hint` |
| "This stage is dry. Space lets it go." (`strings.FUEL_OUT_STAGE`) | again every `STAGE_REMINDER_SECONDS` (8) while a dry stage is carried with the throttle open and another stage waits, never while a card is busy | `FlightScene._stage_reminder` |
| "HUD hidden. H brings it back." (`strings.HUD_HIDDEN`; the key is a key word, so it follows the bindings and the device) | a note for `HUD_HIDDEN_NOTE_SECONDS` (3), then gone (nothing fades) | `FlightControls.key_down`, drawn in `FlightScene.draw` |
| "The full stop key hurries time, the comma key slows it." (`strings.COAST_HINT`, topic `coast`; key words) | once per flight, free flight with the key hints on, after `COAST_HINT_SECONDS` (8) coasting at normal time with the engine off, in orbit or on a path that meets a moon; never on a coast up to a high point, nor once warp has been used that flight | `flight_nudges.CoastNudge` |
| The parachute and escape answers (`strings.CHUTE_RESULT`, ...) | after `C` or `E` | `FlightControls.parachute`, `FlightControls.escape` |

A toast with the same text and kind as one still showing restarts that
toast's clock instead of stacking a copy (`Hud.toast`). A line that names
a key ("High enough! X now", "You are leaving Earth for good. X cuts the
engine.") is a call to act: `flight_effects.say` sends it to `Hud.urge`,
and it is up on the frame it is said. A toast that answers the player's
own press comes up at once, ahead of any toast waiting: `FlightReport` sees every flight press first and marks the HUD
(`Hud.answering`) when the flight will answer it, and when Esc is not used
by a card, so "Esc again for the menu" and the steering help's mode are
read at once (the queue's rules: `game/ui/hud_toasts.py`). In a story
flight each newer toast replaces the one up at once, as before
(`FlightReport.use_clock` sets `Hud.read_s` to 0). `EventReactions` has
no handlers for the parachute, escape, failure and break-up events; their
feedback comes from the keys' own toasts and, in stories, the director.

The landing ruler shows while descending low in the situations `flying`,
`suborbital` and `escaping` (`hud_feed.fill_hud`); the last one is there
because every direct arrival at a moon is on an open path.

## Story mode

The engine is pure and lives in `game/content/story/`; these scenes play it.

- **`StoryFlow`** (`story_flow.py`) is one run across scenes, kept in
  `app.session.story`. `start_story(app, id, seed, resume=True)` resumes a
  saved run of that story at the start of its beat, or starts a new one.
  `save()` writes `session.stories` after every beat; `go()` enters the
  scene for the current beat (`story` for a scene or the card,
  `story_flight` for a flight); `to_menu()` saves and opens the picker. Its
  `session` is an in-memory sandbox for story flights.
- **`StoryScene`** (`story.py`) plays a scene knot line by line over a
  backdrop (`story_stage.py`, drawn by the real renderer), with the chapter
  decal, the clock decal (held: the story clock runs only in flight, and a
  scene counts its real seconds into the run's time alone,
  `StoryState.pass_time`), portraits, the evidence
  board and the dialogue strip (`game/ui/dialogue.py`), and the murmur. It
  also draws the story card (`dialogue.Card`). `ScenePlayer` is its logic
  without drawing, tested headless. `tools/story_smoke.py` reads
  `scene.player`, `scene.type` and `scene.card`: keep those names.
- **`StoryDirector`** (`story_director.py`) runs a story flight inside
  `FlightScene` through hooks the scene calls (`build_world`, `attach`,
  `handle_event`, `update`, `fill_hud`, `draw_world`, `draw`,
  `allows_toast`, `wants_opening_hint`, `on_escape`, `exit`; listed in its
  docstring, with `own_callout()`). It spends the story clock in sim seconds
  (real seconds in a flight with `Flight.warp_spends_clock` False, as the
  tutorial's are; the hold after a flight ends spends none, and so does a
  failure's hint card, DECISIONS entry 82), tells the tracker each frame whether the map is open
  (`map_view`, read off the camera) and how many real seconds passed (for
  the `stalled:<id>` helper lines), stops faster time just before the high
  point in the tutorial's climb and Warm Ground's, and whenever the engine
  is lit there (`WARP_TO_HIGH_POINT`), puts the steering help on HOLD as the canopy
  opens on the tutorial's way home (`CHUTE_STEERING`), plants the seal leak
  at liftoff, ticks objectives, plays radio lines without pausing (a step
  with its own call-out that ticks has its next line replace the strip at
  once), shows a kind hint card on a failure (worded for the step in hand
  when `QUEST_FAIL_HINTS` has a `"<reason>:<step>"` line; a dry tank on a
  taught climb shows the quest's `"dry:<step>"` line instead, which only
  `story_climb.DRY_HINT` picks) and restarts the
  attempt, counts down and
  flies crewed launches with the autopilot, and keeps the landed lander for
  the climb home, refitted as `R` would start it: the engine off, the tanks
  at the flight's fill (`Flight.fuel`; Red Dust's climb uses
  `story_tuning.CLIMB_FUEL`, 0.7) and the steering help set from
  `START_STEERING` (`"hold"` for the climb, never the descent's
  retrograde, which points straight down on a climb). Coming to rest, a
  steering help that follows the path becomes `GROUND_STEERING` (`"hold"`),
  so a hop never flips the rocket. Its numbers are the table at the top of
  the file.
- **`story_overlay.py`** draws the radio strip, the objectives, call-outs
  and the hint card with the kit, and `Storm`, Red Dust's dust front. It
  reserves its decals on the HUD every frame (`Hud.reserve`), so toasts and
  world labels keep clear of them. Story call-outs are paper plates placed
  by their real size (`callouts.plate_size`). Off screen, the landing place
  and the storm's front are shown by an edge tag (`_edge_tag`: paper for
  the place, hazard for the storm) that steps aside from tags already
  drawn. Low and falling faster than `BRAKE_HINT_FALL` (8 m/s), the descent
  call-out says `Z X` (full power) instead of `W S`. A step that names its
  own call-out (`Objective.callout`, a key of `CALLOUTS` in `game/content/story/text.py`) shows
  that instead (`callout_for`, `step_callout`), with its key only once the
  key is due (before that, a plate with no key that says what it waits for:
  `CALLOUT_WAITS`; a key at work is drawn pressed), and while it does the
  flight scene's SPACE call-out stands aside (`wants_opening_hint()` is
  False), so there is never more than one. Call-out plates keep clear of
  the HUD's pieces on the window's edges (the clock, HIGH/LOW and warp
  decals, the strip, the jar, the key strip) as well as the overlay's own
  decals, and prefer a spot whose leader crosses neither decal; a leader
  that has to cross one passes under it (`story_plates.Keep` puts the
  objectives and the radio line back over it). The landing place's plate
  goes on the far side of the place from the lander, its leader clear of
  the lander and of the lander's own (`story_plates.py`). A descent from
  orbit (Warm Ground's, Red Dust's: `tuning.DESCENTS`) is taught on its
  landing plate key by key, as the radio says
  (`game/content/story/descent.py`; `step_callout` passes the story's
  sites).
- **`story_climb.py`** holds `Climb`, the director's helps for a taught
  climb (`StoryDirector.climb`). Today only Warm Ground's climb from Io
  (quest `io_up`) asks for them; it is taught in two burns, one plate at a
  time, and the top's "W Burn sideways" plate shows just before the top,
  with Hale's nudge in time to act on. The director calls `begin()` as each
  attempt begins and `after_step(world, sim_dt)` each frame once the
  tracker has seen it. When the X at HIGH 40 ticks, the steering help turns
  to PROGRADE by itself (`PROGRADE_AFTER_CUT`), so the burn at the top is
  sideways; if the lander then falls back past its top with no thrust,
  short of orbit, it turns to UP (`FALL_GUARD_S`), so it comes down on its
  legs (a retry), never nose first (on this climb a crash is the lost
  ending). Neither turn happens while an autopilot flies. While the burn
  at the top is the step in hand, the nose is held level once the path
  bends below it (`LEVEL_AT_TOP`; the steering help still reads PROGRADE),
  so a burn just past the top still goes sideways, never at the ground.
  The engine stops
  by itself the moment the orbit ticks (`ENGINE_STOPS_IN_ORBIT`), the
  crew's autopilot with it. A missed burn at the top that tips the lander over has its own hint card,
  and a dry tank short of orbit after the X, off the ground, ends the
  attempt at once, as a retry (`DRY_REASON`) with its own card
  (`DRY_HINT`: the quest's `"dry:<step>"` line in `text.QUEST_FAIL_HINTS`;
  "dry:orbit" asks for the X right at HIGH 40 and `W` as its plate shows).
  As that card comes, the steering help turns to UP, so the lander comes
  down legs first behind it, never nose first. The throttle cap is the flight controls' own: `throttle_cap(scene)`
  reads the director's `Flight.max_throttle` (25 % on this climb), so `W`
  stops there and `Z` and `Space` give that much; an autopilot is not
  capped. After `Flight.hand_over_after` (2) failed climbs
  (`StoryState.failures_on`), the hint card offers the crew flying it
  (`offered()`, `offer_label()`: `text.HAND_OVER_LABELS`), on the
  `story_skip` action (`G`, Square / X on a pad). Taken (`StoryDirector.skip`
  calls `hand_over()`), the director flies `Flight.hand_over` from the same
  place: a watched flight, the pilot's keys quiet (`R` too), the crew's
  `GravityTurnAutopilot` lifting off `HAND_OVER_COUNTDOWN_S` later, ERUPTION
  IN still on the clock decal. The story goes on as if the pilot had flown
  it.
- **Marmalade**, Warm Ground's volcano, stands
  `story_tuning.IO_VENT_FROM_CAMP_M` (18 m) past Io's camp. She is drawn
  only, with no ground and no collision, and a climb never starts inside
  her cone: if the descent came to rest there, the climb starts at the
  camp (`eruption.on_her`: within half her width, `io_volcano.CONE_M`, and
  `CONE_CLEAR_M` (2 m) more of her vent, 9 m either side; both
  `StoryDirector._kept_world` and `landing_place` ask it, so a resumed run
  starts at the camp too). `io_volcano.py` draws her cone (three pictures, baked once and kept
  with `SpriteCache.fixed`). `eruption.py` is her logic:
  `Marmalade.for_story(story_id, sites, system)` (None for a story without
  her, `VOLCANO_SITES`), `stage_for` and `heat_for` ("asleep" with a lazy
  puff, "stirring" in the clock's last minute, "awake" at 00:00),
  `follow(clock)` (True on the call she wakes), `wake(forward_s, blast)`,
  `update(dt, zoom)` and `draw` (her particles: the `MARMALADE_*` tables in
  [game/render/README.md](../render/README.md#marmalades-tables)).
  `eruption_flight.attach(director, scene)`, from `StoryDirector.attach`,
  makes `director.eruption` and adds her cone to `scene.sprites.beside` at
  the camp, so it is drawn with the base, behind the rocket. The director
  calls its `update(dt)` every frame in every phase (she erupts on through
  the hold) and its `draw` from `draw_world`; `Overlay.draw` calls
  `draw_marks(overlay, pen)` after the hint card: her MARMALADE plate, its
  letters in the hot red once she erupts, or, off screen or behind a HUD
  piece, an edge tag clear of the HUD, its arrow pointing at her (paper, hot
  once she erupts; `eruption_tag.py`).
- **Her waking** is felt only in the descent (`eruption_flight.LOUD_QUESTS`):
  a knock, `ScreenFeel.quake`, a warm flash, the big title MARMALADE / is
  awake (it finds a clear spot at every window size, clear of the story's
  objectives and radio strip: the title card's order is in
  [game/ui/README.md](../ui/README.md)) and her rumble, and the
  flight holds `story_tuning.OUT_HOLD_BY_STORY_S` (7 s) before the cut
  instead of `OUT_HOLD_S`. If the lander is in the air then, on a path that
  dips under the low orbit (`eruption_flight.needs_pull_up`),
  `EruptionFlight.clock_out` sets time back to 1x and makes
  `eruption_flight.PullUp` the scene's autopilot: it pulls up by itself
  during the hold, as Lark asks, nose up at a steady 5 m/s climb
  (`PULL_UP_CLIMB_MS`), then leaning the way it was going round, so it
  never comes down in the hold. A lander too dry to climb clear
  (`PullUp.can_climb`) gets the short hold, `OUT_HOLD_S` (3.5 s), instead;
  it climbs while the tank lasts, and a nearly empty one may set down
  inside it, softly and upright. One touching the ground or standing on it
  stays put, with the 7 s hold: the engine cut and the steering help on UP
  (`stay_put`, as Lark says). The hold's pieces are in `eruption_hold.py`;
  `stay_put` is `story_hold.py`'s, which every story's clock-out uses
  (DECISIONS entry 86).
  On the climb she erupts with no knock, shake, flash,
  title or first blast (the pilot is flying), a quieter rumble, and her
  plate hidden once the lander has lifted off; if the clock runs out while
  Hale flies it, Fenn and Hale have their own lines
  (`radio_erupts_below_crew`), which ask nothing of the pilot. On the stage,
  `StoryScene.enter` calls `Backdrop.follow(clock_fn, audio)`, so in a place
  whose `Look.volcano` is "follow" (the camp) she follows the story clock;
  if it runs out in the scene (the camp's `erupts`) the world behind the
  dialogue shakes (`SHAKE_PX`, never the dialogue strip) and she rumbles.
  The Io story's `marmalade` place (`Look.volcano` "erupting", `Look.aim`,
  `Look.sail` False) is her golden dome from orbit with the lander held
  beside it: the escape endings and `sheltered_air`.

## Presets

`--preset NAME` calls one small function in `presets.py`:

| Name | Situation |
|---|---|
| `pad` | On the launch pad (the default) |
| `ascent` | The autopilot flies a gravity turn from the pad; touch a control to take over |
| `orbit` | Circular orbit of the home world at 200 m |
| `moon` | Low orbit of the near moon, lower stage dropped (Explorer by default) |
| `landed` | Standing on the near moon; the landing wakes it, so this shows the hook |
| `map` | In orbit, map view |
| `crash` | Falling toward the pad with dry tanks: slow motion, then the report card (run 480 frames to see it settled) |

A preset that does not start on the home pad is never timed.

To add one:

1. Write `_<name>(scene)` in `presets.py`. It calls the sim's `place_*`
   helpers (or sets `scene.autopilot`, `scene.cam.map_mode`). The helpers emit
   no events, so a preset that should wake a world or bring up a card must
   queue a `SimEvent` in `scene.pending_events`, as `_landed` does.
2. Add it to `PRESETS` and its name to `PRESET_NAMES` (both; an unknown name
   in `PRESETS` falls back to the pad). `main.py --preset` takes its choices
   from `PRESET_NAMES`, and `tools/shots.py` shoots every name in it.
3. Optionally give it a frame count in `FRAMES` in `tools/shots.py` (the
   default is 240), and a default design in `presets.default_design`.
4. The list of presets is repeated in prose in `README.md`, `AGENTS.md`,
   `main.py`'s docstring, `presets.py`'s docstring, ARCHITECTURE section 4.6
   and the table above. Add the new name there.

## Driving the game from a script

`tools/smoke.py` and `tools/story_smoke.py` are the worked examples. The
short version (checked: it lights the engine, holds A for half a second and
saves a picture):

```python
import os; os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from game.app import App, AppOptions

app = App(AppOptions(hidden=True))            # hidden = scripted: silent, saves in memory, seeded names
app.switch("flight", preset="pad")            # app.opening_scene() is the menu; app.free_flight_scene() is
for _ in range(30):                           # what FREE FLIGHT opens
    app.step(1 / 60)                          # one whole frame: events, update, draw, flip

# a one-shot key: post it; the next step delivers it to the scene
pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=""))
for _ in range(120):
    app.step(1 / 60)

# a held key: the controls read pygame.key.get_pressed(), which posted events do not change
held = set()
class Held:
    def __getitem__(self, key): return key in held
real_get_pressed = pygame.key.get_pressed
pygame.key.get_pressed = lambda: Held()
held.add(pygame.K_a)                          # hold A ...
for _ in range(30):
    app.step(1 / 60)
held.clear()                                  # ... and let go
pygame.key.get_pressed = real_get_pressed

app.save_frame("/tmp/shot.png")
app.shutdown()
```

- Always pass `hidden=True` (or a `frames` count). Pass `saves_dir=<scratch
  folder>` to test real save files. Never let a script reach the project's
  `saves/`.
- Posted events work for the one-shot keys (Space, Z, X, T, C, E, `,` `.`,
  M, R, B, H, K, F1, Enter, Tab, Esc, the digits) and for mouse clicks. Held
  keys (A/D, W/S or Up/Down, the zoom keys) need the `get_pressed` stand-in above;
  writing `scene.steer` does not work, because the controls overwrite it
  every frame. Writing `scene.throttle` does work. To fly a course instead,
  set `vessel.sas_mode = "hold"` and `vessel.hold_angle`, or give the scene
  an autopilot (`scene.autopilot = GravityTurnAutopilot(scene.world, 200.0)`).
- Use `app.save_frame(path)`, not F12: F12 writes into the project's
  `captures/` even in a scripted run.
- Esc takes two presses (within 2.5 s) to reach the menu from a flight or
  the workshop; one press shows a note. On the menu, `0` starts the
  tutorial (when `config.TUTORIAL` is on), `1` opens free flight and `2` the
  story picker.
- To start a story: `from game.scenes.menu import start_story;
  start_story(app, "frost_morning")`.
- In a story flight the director is `app.scene.director`. To see Marmalade
  wake without waiting for Warm Ground's clock, set
  `app.scene.director.state.clock.left = 0.1` and step on: the clock runs
  out in flight and she erupts (`tests/test_scenes_eruption.py` does this).
- In the workshop, `app.scene.builder.part_rect(part_id)` and
  `button_rect(button_id, name)` give click targets; post `MOUSEMOTION`,
  `MOUSEBUTTONDOWN` and `MOUSEBUTTONUP` with `pos=` their centre (`click` in
  `tools/smoke.py` does exactly that).
- `FlightControls.key_down(key)` (a key) or `FlightControls.act(action)`
  (an action of `game/input/actions.py`) and the scene's methods can also be
  called directly, without events. `MenuScene.act`, `StoryScene.act` and
  `FlightReport.act` take an action the same way.

[AGENTS.md](../../AGENTS.md#7-driving-the-game-from-a-script) section 7 has
a longer example that also goes to the menu and starts a story.

## Adding a scene

1. Create `game/scenes/<name>.py` with a class that has the five methods in
   `base.py` (subclass `BaseScene`), and add it to `game.app.SCENES` (it
   then also appears in `--scene`).
2. Switch to it with `app.switch("<name>", **kwargs)`; the kwargs arrive in
   `enter`. Read and write shared state through `app.session`.
3. In `draw`, do not clear the UI surface (the App does) and finish with
   `renderer.end_frame(ui)`. A scene that switches scene from its own
   `update` must return at once. Release GPU sprites in `exit`.
4. Optional hooks the App looks for: `notify(text, kind)` for messages such
   as "screenshot saved", the Esc note and a pad plugged in or pulled out,
   `on_escape() -> bool` to let Esc (or a pad's Options / Menu) close
   something smaller than the scene, and `capturing` (True while the scene
   waits for any key: the App hands it F3 and F12 too).
5. Add it to `tools/shots.py` if it should be screenshotted, and to the
   tables in this file.

## Changing direction

| If we decide to... | Touch | Leave alone |
|---|---|---|
| Change a default key | the action's row in `game/input/defaults.py` (`KEYBOARD`, and `PAD` for both pad families); `tests/test_input_bindings.py` rejects a key bound twice in one context and checks every default cap. A new action: its id in `game/input/actions.py` (one context), a row in `KEYBOARD` and `PAD`, its branch in the scene's `act`, its line in `strings.ACTION_LABELS` (the Controls page), and, if a cap names it, a `CAP_ACTIONS` entry. Esc, F3, F12: `App._handle_event`. Then the default caps in the hint lists: `strings.HINTS_*`, `OPENING_HINT`, `HINT_CHUTE`, `HINT_ESCAPE`, `REPORT_HINTS_*`, the labels in `game/ui/style.py` and `game/ui/dialogue.py`, `text.CALLOUTS`, the director's `RETRY_KEY_CAP` / `SKIP_KEY_CAP` (sentences and the `.story` scripts name keys as key words, `{key:ACTION}`, and follow by themselves), and the controls tables (here and in the root README; `tools/controls_table.py --markdown` prints them). A player changes their own keys on the Controls page | everything else |
| Always open the workshop (no cold open) | `COLD_OPEN = False` in `game/config.py` | scenes |
| Drop the report card and the slow motion | `FLIGHT_REPORT = False` in `game/config.py` (the logbook is still kept) | scenes |
| Drop the timed goals | `FLIGHT_CLOCK = False` in `game/config.py` (no clock, no candle, no goal picker) | scenes |
| Drop story mode | `STORY_MODE = False` in `game/config.py` (the menu offers no STORY, and so no LEARN TO FLY) | scenes |
| Drop the tutorial's kit | `TUTORIAL = False` in `game/config.py` (no kit 0 on the lid or the picker; the story and `--story round_before_tea` remain) | scenes |
| Change the report's pacing | `REPORT_*` in `tuning.py` | `flight_report.py` logic |
| Make LAUNCH a plain cut | `BUILD_EASE_OUT = 0` in `tuning.py` | `build.py` |
| Stop saving anything | run with `--fresh`, or pass a `SaveStore(None)` in `App._start_session` | scenes |
| Build somewhere other than the pad (Leapfrog) | `BuildScene._workshop_frame` and `_flight_frame`, the pad position and angle set in `BuildScene.enter`, the fixed `t = 0.0` in `BuildScene.draw`; in the flight scene a `World.place_landed` start instead of `load_design` (which puts the rocket on the pad, also after `R`) and the pad drawing in `FlightScene.draw`. Not traced end to end | `build_edit.py`, the UI |
| Make the camera calmer, closer, wider | `CAM_*` in `tuning.py` | `flight_camera.py` logic |
| Stop the zoom following altitude | `CAM_FOLLOW_ALTITUDE = False` in `tuning.py` | the map |
| Change what an event looks or sounds like | the matching `on_<kind>` method in `flight_effects.py` | the sim |
| Reword anything | `game/content/strings.py`; story words in `game/content/story/text.py` and the `.story` scripts (the exceptions are in the root README) | scenes |
| Drop the lantern or the waking worlds | `HOOK_LANTERN`, `HOOK_AWAKEN` in `game/config.py` | scenes (they already cope with both off; pytest and `tools/smoke.py` stay green) |
| Swap the hook | `game/content/`, then every call site listed by file and function in `game/content/README.md`, "Swapping the hook" | camera, controls |
| Add a preset | see "Presets" above | the sim |
| Move Marmalade, or take her out | `IO_VENT_FROM_CAMP_M` in `game/content/story/tuning.py` (190 puts her off screen); remove `"io_eruption"` from `eruption.VOLCANO_SITES` for no volcano anywhere (the flight, the backdrops and the box art all ask `Marmalade.for_story`). A quiet descent: take `"io_down"` out of `eruption_flight.LOUD_QUESTS` | the sim (she is drawn only) |
| Stop a climb's helps | empty `story_climb.PROGRADE_AFTER_CUT` (`LEVEL_AT_TOP`, the fall guard and the dry tank's stop go with it: they wait for PROGRADE) and `ENGINE_STOPS_IN_ORBIT`; drop `max_throttle`, `hand_over` and `hand_over_after` from the climb's `Flight` (`game/content/story/stories/io_eruption.py`) | the director |
| Add a second vessel | `World.vessel` becomes a list; give `FlightScene` a focus index and loop `draw_craft` | camera maths (it only needs a position) |

## Measured cost

Hidden window, fixed 1/60 s steps, Apple M3 Pro, 2026-11-28. At 1024x576
(`tools/shots.py --size 1024x576`) the presets cost 1.5 to 2.4 ms of CPU per
frame (average 1.74 ms), the workshop 2.0, the menu 1.2, against a budget
of 8. In `tools/smoke.py` at 1280x720 (re-run on 2026-11-28 after the HUD
changes, before the default window became 1600x900) the flight stages run at
1.7 to 2.1 ms and the workshop at 3.3.
`main.py --frames N` prints these numbers
at the end of every run and `tools/smoke.py` prints them per stage.

One-off costs: entering a scene bakes its UI and runs a garbage collection
(about 0.13 s, on a frame where nothing is moving); a report card bakes
during the slow motion or the pause after a landing; a story scene
re-enters on every hand-back from a flight (a new backdrop, about 40 ms).
The smoke's menu stage, which holds the run's very first frames, shows a
worst frame of about 0.4 s.

Marmalade (2026-12-01, 1600x900, measured while a story smoke ran
alongside, so a little noisy): her eruption costs about 0.8 to 1.0 ms a
frame (her `update` and three particle draws). The descent's 7 s hold
after 00:00, with about 2400 particles, runs at a median 4.6 ms a frame.
Her three pictures bake once, about 50 ms, when a Warm Ground flight or
camp scene opens (and when the menu first shows Warm Ground's box art),
and each sprite cache uploads all three on its first draw of her, so the
moment she wakes never waits for one.

## Known limits

- One window size per run. Widgets are laid out once; there is no live resize.
- The trajectory is the sim's vacuum prediction; inside an atmosphere it is
  drawn dashed. Patches after a sphere-of-influence change are hung on the end
  of the patch before them so the line is unbroken; the moon you will meet is
  drawn as a dashed ring where it will be. The marker labels (HIGH, LOW,
  MEET) each try a short list of sides starting away from their world, stay
  inside the window and step round labels already placed
  (`MARKER_LABEL_GAP_PX`, `MARKER_LABEL_EDGE_PX`).
- Debris does not get an exhaust plume (the sim does not thrust debris), so
  dropped boosters go dark the moment they leave.
- The vacuum plume is kept tighter than physics says
  (`tuning.EXHAUST_AIR_FLOOR`) because the full vacuum fan reads as brown
  smoke at icon scale.
- Esc (or leaving the window) pauses only a flight (DECISIONS entry 71);
  there is no live window resize.
- `B` and `R` act at once, with no confirmation, even mid-flight.
- Reaching orbit shows a toast, not a card; its "first" appears on the next
  card.
- The "adrift" ending only watches the home world. Drifting away from a moon
  with dry tanks still just drifts.
- The "Space lets it go" reminder repeats every 8 s for as long as the
  throttle stays open, with no cap. Whether that nags is for a playtest.
- The workshop always shows the pad as a new flight finds it (time zero), so
  after a long flight the light is back to morning when you return.
- A rocket built above the grid's bottom row is set down on the pad at
  launch, and a lopsided one is centred on its centre of mass, so it can
  shift a little during the launch ease.
- Free flight always flies the Solar System (`sol`: Earth, the Moon and the
  rest); Red Dust's system only exists in story mode.
- Nothing here has been played by a human. Every picture was checked by
  script; the feel of the controls has not been.
