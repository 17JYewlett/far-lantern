# game/content

The theme-dependent layer: the hook (the lantern and its candle, waking
worlds), Be Fast's timed goals and clock, the flight report, rocket names and
nearly every sentence the player reads. Story mode's engine and its four
stories live in the subpackage `story/`, which has its own README for
writers ([story/README.md](story/README.md)); how the engine works is in
[docs/handbook/architecture_advanced.md](../../docs/handbook/architecture_advanced.md)
section 14, and this layer's own sections there are 13.1 to 13.8.

The rules, the wording and the state of the hook live in this folder. The
simulation, the renderer, the UI and the audio mostly see one generic number
(`BodyVisual.awaken`), a rectangle to draw particles in, and strings. A few
small hook-flavoured pieces do live in those modules (a flame drawn in the
pod's porthole, the jar, three sounds, a particle burst, part names); they
are all listed under "Swapping the hook" below.

```python
from game.content import strings, Discoveries, Discovery, LanternFlame, LanternInput, danger_score
from game.content import NameTag, FlightRecorder, FlightSummary, Sample, Logbook, build_report
from game.content import goals                    # GOALS, GoalTracker, Stopwatch, ClockFace
from game.content.logbook import Records
```

Nothing here imports pygame, moderngl, the renderer, the UI or the audio, so
the whole package (and `story/`) runs headless.

## Contents

- [Files](#files)
- [The hook, in two halves](#the-hook-in-two-halves)
- [Be Fast: goals and the clock](#be-fast-goals-and-the-clock-goalspy)
- [The flight report](#the-flight-report)
- [Rocket names](#rocket-names)
- [Strings](#strings)
- [Swapping the hook](#swapping-the-hook)
- [How the scene uses this layer](#how-the-scene-uses-this-layer)
- [Changing direction](#changing-direction)
- [Checked so far](#checked-so-far)
- [Known limits](#known-limits)

## Files

| File | What it is | Switch |
|---|---|---|
| `strings.py` | Nearly every player-facing string (the exceptions are under "Strings"), plus tiny formatting helpers | none |
| `discoveries.py` | Dormant worlds wake when you land on them | `config.HOOK_AWAKEN` |
| `lantern.py` | The pilot is a living flame in a jar, and a working instrument; the candle it stands on (`candle_for_par`, `candle_for_countdown`, `wick_fraction`, `flame_scale`) | `config.HOOK_LANTERN` |
| `goals.py` | Be Fast in free flight: `GOALS`, `GoalTracker`, `Stopwatch`, `ClockFace`, `countdown_face` | `config.FLIGHT_CLOCK` |
| `report.py` | The flight report: prioritised cause rules, stamps, the card's contents, the goal block (`goal_card`) | `config.FLIGHT_REPORT` |
| `telemetry.py` | What the report knows about a flight: `Sample`, `FlightRecorder`, `FlightSummary`; clock formatting (`fmt_clock`) | none |
| `logbook.py` | `Logbook`: firsts and the height record across flights; `Records`: the best time per goal | none |
| `names.py` | `NameTag`: generated rocket names with a mark number | none |
| `key_words.py` | Key words: `fill(text, word)` turns `{key:ACTION}` in a sentence into the key or button the player presses ("Space", "Cross", "RT"); the scene gives the `word` function (`game/scenes/key_text.py`). Pure: it imports only `game/input/actions.py` for the ids | none |
| `tuning.py` | The hook's, the candle's, the goals' (`GOAL_TIMES`) and the report's numbers | none |
| `story/` | Story mode: the script parser and runner, flow, quests, clock, records, lint, the four stories (Round Before Tea is the tutorial, also behind `config.TUTORIAL`), their `.story` scripts, `text.py` (story words) and `tuning.py` (story numbers) | `config.STORY_MODE` |

## The hook, in two halves

### Waking worlds (`discoveries.py`)

Worlds other than the home world start dormant (`visual.awaken = 0.15`, set by
the system generator). `Discoveries.on_event` is fed every sim event. On a
`landed` event on a dormant world it:

1. marks the world awake,
2. starts easing `visual.awaken` to 1 over `tuning.AWAKEN_SECONDS` (the
   renderer turns that number into colour, atmosphere glow and night lights),
3. returns a `Discovery` (name, toast line, landing angle, progress count).

The scene does the rest in `EventReactions.announce`: the awaken particle
burst, the sound, the toasts and the big "THE MOON is awake" title. Any landing
that leaves the craft at rest counts, even a sideways one. A giant that cannot
be landed on wakes a moment after one of its moons does (an "echo").

`wake(body_id)` does the same thing directly, for presets, cheats and tests.
`to_dict()` and `load()` are what `Session` keeps in `saves/progress.json`.

### The lantern (`lantern.py`)

`LanternFlame` is a small cloud of screen-space particles drawn inside
`Hud.lantern_rect` (part No. 1 of the HUD's bottom strip). The glass jar is the UI's; the flame is drawn under it so
the bloom pass makes it glow. It reads three things at a glance:

| You see | It means | Driven by |
|---|---|---|
| Flame pressed flat and wide | A hard burn | felt acceleration along the nose above one gravity |
| Flame leaning | Sideways push; it leans away from it | felt acceleration to the left or right |
| A calm blue sphere | Free fall (coasting, in orbit) | about a second with no push at all |
| Small, white, flickering | Danger | one smoothed score, below |
| A puff of smoke, then nothing | A crash blew it out | `snuff()`; `relight()` strikes a match |

The danger score (`danger_score`, a pure function) is the worst of three
worries: the braking needed to stop at the ground against the braking
available (or seconds to the ground with no engine), a nearly dry stage, and
tumbling.

The flame has no face, on purpose (see the guardrails in `docs/DESIGN.md`).

**The candle.** The flame stands on a candle whose wax burns down with the
clock (Be Fast). In free flight, `candle_for_par(elapsed, par)` is full at
liftoff and burns down evenly to an ember (`CANDLE_EMBER`, 0.08) after
`CANDLE_BURN_PARS` (2) pars, never out; in a story,
`candle_for_countdown(left, limit)` is the share of the story clock left.
`wick_fraction` and `flame_scale` set where the flame sits and how big it is.
With no clock (a preset that starts away from the pad, or `FLIGHT_CLOCK`
off) there is no candle and the plain flame shows. The numbers are
`CANDLE_*` in `tuning.py`.

The module does not import the renderer. It writes into any object with the
`emit / update / clear` methods of `game.render.ParticleSystem`; the scene
creates two (the flame, and a one-particle dark backdrop that keeps it
readable against a bright sky) and draws them with `space="screen"`.

## Be Fast: goals and the clock (`goals.py`)

Every free flight is timed against a goal. `GOALS` is the table, in the
order the workshop's picker lists them:

| Id | Kind | What counts | Times (`tuning.GOAL_TIMES`: par, tier 2, tier 3, seconds) |
|---|---|---|---|
| `orbit` | orbit | the first `orbit_reached` round the home world | 60, 40, 25 |
| `home` | home | above the air, then at rest upright within `GOAL_HOME_RADIUS_M` (100 m) of the pad | 60, 40, 30 |
| `land_moon` | land | at rest upright on the Moon | 1200, 900, 720 |
| `wake` | wake | a world wakes; timed as the nearest sleeping world it lists (the Moon, Mars) | as that landing |
| `land_mars` | land | at rest upright on Mars | 43200, 32400, 28800 (12, 9 and 8 hours) |

- A goal's time is **sim seconds from the liftoff off the home pad**, so
  time warp counts. A liftoff from anywhere else never starts the clock.
- `GoalTracker` watches one flight's `SimEvent`s. Every goal met on a flight
  is timed (a split) and can set a personal best in `Records`; the **active
  goal** (the player's pick, `session.goal_id`, else `default_goal`: the
  first not yet met) is the one the clock, the par and the candle are about.
  The clock stops when it is met or the flight ends.
- Tiers: 1 is at or under par, 2 and 3 are quicker marks, 0 is met but
  slow. Names, tier titles and speed epithets are in `strings.py` ("Be
  Fast": `GOAL_NAMES`, `GOAL_BLURBS`, `GOAL_TIER_NAMES`, `GOAL_EPITHETS`,
  `GOAL_HINTS`).
- `ClockFace` is what the clock decal shows for one frame. `Stopwatch` is
  free flight's; `countdown_face` shows a story's countdown
  (`game/content/story/clock.py`) on the same decal with the same candle.
- With `config.FLIGHT_CLOCK` off the tracker never arms: no clock, no
  candle, no goal picker.

The pars were measured with the sim's autopilots and given a margin (the
comment above `GOAL_TIMES` gives the runs; Mars was timed with
`game/sim/interplanetary.py`). To add a goal: a `Goal` row, its
times, its words; `tests/test_content_goals.py` checks every goal has both.

Until the worlds took real names (2026-11-28) the goals were `land_nib` and
`land_corra`. An old save still loads: `logbook.LEGACY_GOALS` reads
`land_nib` as `land_moon`, and Corra's goal and firsts are dropped
(`LEGACY_GONE`).

## The flight report

A crash is the commonest thing that happens in a rocket sandbox, so it is
where the game is kindest: a short card with a probable cause, a real hint
and a title the rocket has earned. The same card celebrates a landing.

```
Sample (one per frame) --+
                         +--> FlightRecorder --> FlightSummary --> classify() --> rule id
SimEvent (as they come) -+        (telemetry.py)                    (report.py)      |
                                                                                     v
Logbook.claim(summary) --> "First orbit", ...                  strings.REPORT_CRASH / REPORT_LANDED
        (logbook.py)                 \                                               |
                                      +--> build_report() --> dict --> game.ui.ReportCard
```

- **The recorder** keeps one sample every `REPORT_SAMPLE_INTERVAL` seconds
  for the last `REPORT_BUFFER_SECONDS` (a ring buffer of about a hundred),
  plus whole-flight totals fed by events (liftoff, fuel out, staging, leaving
  the air, orbit, other worlds entered, parts lost, touchdown, landed, crash).
- **A crash is judged by the moment before the first knock.** The sim breaks
  a rocket from the bottom up over about a second; by the time the pod goes,
  the engine and tank are gone and every rocket would read as "ran dry". The
  recorder keeps the last sample before the first `touchdown` or
  `part_destroyed` aside and the summary uses that.
- **Rules are data.** `CRASH_RULES` and `LANDED_RULES` are tuples of
  `Rule(id, test)`; the first whose test passes wins, so the order is the
  priority. The wording for an id is in `strings.py`: two phrasings of the
  cause (the card alternates by flight number, so the first flight gets the
  first), a hint that must be real advice, and an epithet.

| Crash rule | Fires when | Epithet |
|---|---|---|
| `star`, `gas` | the sim's crash cause says so | the Sun-Kissed, the Cloud Diver |
| `staged_away` | a stage that still had fuel was dropped and no engine is left | the Generous |
| `tumble` | spinning faster than `REPORT_SPIN` in the buffer | the Dizzy |
| `powered_dive` | engine lit with the nose at the ground for half of the last seconds | the Determined |
| `pad_return` | shorter than `REPORT_PAD_SECONDS` or lower than `REPORT_PAD_HEIGHT`, and not dry | the Homesick |
| `sideways` | slow but leaning more than `REPORT_SIDEWAYS_TILT_DEG` | the Reclining |
| `unstaged` | the fuel ran out while another stage was still attached and never let go | the Overpacked |
| `dry` | the last stage ran out ("Not enough rocket.") | the Briefly Airborne |
| `skid` | far more sideways speed than downward speed | the Skipping Stone |
| `late_burn` | any braking at the end: the throttle in the last moments was above `REPORT_COASTING` | the Nearly Gentle |
| `fell_back` | above the air, never in orbit, fell home with fuel and an engine | the Boomerang |
| `no_brakes` | fuel and an engine, never used at the end | the Punctual |
| `unknown` | nothing above (the fallback) | the Undaunted |

| Landing rule | Fires when | Epithet |
|---|---|---|
| `landed_tipped` | at rest, lying down | the Sideways |
| `landed_rough` | at rest, minus some parts | the Slightly Shorter |
| `woke_world` | the landing woke a world (the hook; `recorder.note_woke`) | the Lamplighter |
| `landed_far` | safe on another world | the Far-Travelled |
| `home_from_orbit` | in orbit, and safely home | the Merry-Go-Round |
| `home_from_space` | above the air, never in orbit, and safely home | the Homecoming |
| `hop` | a short safe flight at home (the fallback) | the Careful |

There is one more ending, `adrift` ("Too much rocket, all of it pointing
up", the Far-Flung): nothing left to do but drift round or away from the home
world. The scene decides when (`FlightReport._is_lost`, described in
`game/scenes/README.md`, "The flight report") and calls
`recorder.mark_adrift()`. Its second cause line, "Left {body} behind, without
enough in the tanks to come back", is worded to stay true when the engine was
cut with fuel left.

`FlightSummary` fields worth knowing: `stage_waiting` (the fuel ran out with
another stage still attached), `parts_dropped` (parts let go on purpose:
stages and spent boosters), `parts_left` (still attached at the end) and
`parts_lost` (broken: `parts_start - parts_dropped - parts_left`). The card's
"Parts still attached" reads, for example, "5 of 12" after staging.

- **Stamps.** `stamp_for()` picks one of four: TEXTBOOK (landed upright and
  whole), CLOSE ENOUGH (landed otherwise), PROGRESS (did not land, but
  something was done for the first time), GOOD TRY.
- **Firsts.** `Logbook.claim(summary)` returns each line once, ever: first
  liftoff, first time above the air, first orbit, first visit to each world,
  first landing in one piece, first landing on each world, and a new height
  record (once there is an earlier flight to beat).

To add a rule: one `Rule` in the right place in `report.py`, one entry with
the same id in `strings.REPORT_CRASH` or `REPORT_LANDED` (two different
causes, a hint of more than 20 characters, an epithet starting "the "; only
the `{body}`, `{legs}` and `{bare}` fields), and a test in
`tests/test_content_report.py`. A test there checks every id has its wording
and no wording is orphaned, and `test_priority_order_of_the_crash_rules`
lists the crash rules in order, so a new crash rule goes in that list too.

## Rocket names

`NameTag` holds a base ("Patient Kettle", one word from each of
`strings.NAME_ADJECTIVES` and `NAME_NOUNS`), a mark number shown in Roman
numerals, and the signature of the design that last flew.

| Call | When | Effect |
|---|---|---|
| `note_flight(signature)` | first liftoff of a flight | remembers what flew |
| `note_edit(signature)` | every edit in the workshop | the first change to a flown design bumps the mark, once |
| `reroll(rng)` | Tab or the die button | new words, same mark |
| `rename(rng)` | a starter is loaded, the grid is cleared | new words, back to Mk I |

## Strings

`strings.py` is the place to edit wording. Rules it follows:

- Warm, gentle, a little funny. Short sentences. No blame.
- Constants for single lines, dicts keyed by the sim's stable codes (crash
  cause, warp reason, steering-help mode, world id) where there are several.
- `{body}`-style fields are filled by the helpers at the bottom of the file.
- A sentence never names a key bare: it writes a key word, `{key:ACTION}`
  (`{key:cut_engine} cuts the engine.`), which `key_words.fill` says in the
  words of the device in use and of the player's own bindings ("X", "Circle",
  "B"). The words are `KEY_WORDS` (a keyboard key by its cap: "the full stop
  key") and `PAD_WORDS` (each pad family's buttons). In a template that
  `str.format` fills before it is shown (a string with `{fields}`, the report
  card's rule hints, `text.OBJECTIVES`), double the braces,
  `{{key:cut_engine}}`, so the key word survives the format.
- The Controls page's words are the "Controls" section: `ACTION_LABELS` (a
  line for every action, plus `part`, `choice` and `kit` for the numbered
  rows) and the `CONTROLS_*` notes. Keep the labels short: the list is about
  290 logical pixels wide at 1024x576.

World names and part names (and part descriptions) are not here: they are
data rows in `game/sim/system_gen.py` and `game/sim/parts.py`. The workshop's
refusal, launch and warning sentences ("Only one pod, please.", "Top-heavy in
the air: add fins low down.") are written in `can_place`, `validate` and
`stats` in `game/sim/design.py`. The UI's own default labels are in
`game/ui/style.py`; override any of them through `strings.HUD_LABELS` and
`strings.BUILDER_LABELS`.

## Swapping the hook

The hook is more than this folder. Replacing it means touching every place
below. `grep -rni "lantern\|discover\|awake\|woke\|wake\|relight\|snuff\|hook\|kindling\|wick" game`
finds every row, plus a few mentions that are only names or flavour (the
title, the `far_lantern_` capture prefix, the lamp hanging on the pad's
gantry in `game/art/pad.py`). Checked by tracing every call into
`Discoveries`, `LanternFlame`, `session.awake`, the hook's sounds and its
burst during a full `tools/smoke.py` run and the `landed` preset (then R and
B): every caller found is in these tables.

In `game/scenes/` (the call sites):

| File | Function | What it does with the hook |
|---|---|---|
| `flight.py` | `FlightScene.enter` | builds `Discoveries` and loads `session.awake`; builds `LanternFlame` when `HOOK_LANTERN` is on |
| `flight.py` | `FlightScene.settle` | settles the flame (`lantern.settle`) and pre-bakes the waking title (`prime_title(..., strings.AWAKEN_TITLE_SUB)`) |
| `flight.py` | `FlightScene.update` | `discoveries.update(dt)` (a giant's delayed echo) and `reactions.announce`; `lantern.update` |
| `flight.py` | `FlightScene.draw` | draws `lantern.backdrop` and `lantern.particles` with `space="screen"` |
| `flight.py` | `FlightScene._hud_state` | `state.show_lantern` |
| `flight.py` | `FlightScene.restart` | `lantern.relight()` and the `relight` sound |
| `flight.py` | `FlightScene.exit` | writes `session.awake` |
| `flight_effects.py` | `EventReactions.handle` | feeds every event to `Discoveries.on_event`, then `announce` |
| `flight_effects.py` | `EventReactions.announce` | the `awaken` burst and sound, toasts, the title, `report.note_woke`, saves `session.awake` |
| `flight_effects.py` | `EventReactions.on_soi_change` | pre-bakes the waking title for the new world |
| `flight_effects.py` | `EventReactions.on_landed` | stays quiet when the landing woke a world |
| `flight_effects.py` | `EventReactions.on_crash` | `lantern.snuff()` and the `snuff` sound |
| `flight_report.py` | `FlightReport.note_woke`, `_on_landed` | tells the recorder and the goal tracker (the `wake` goal); waits `REPORT_AWAKEN_DELAY` (`tuning.py`) instead of `REPORT_LANDING_DELAY` |
| `hud_feed.py` | `lantern_input` | `World` to `LanternInput`, each frame |
| `build.py` | `BuildScene.enter` | loads the awake list into the workshop's sky; plays `relight` when arriving from a flight |
| `build_info.py` | `asleep` | which worlds still sleep, for the goals the picker offers |
| `menu.py` | `MenuScene` (box art) | loads the awake list into the box art's sky |
| `story_flow.py` | `StoryFlow` (the sandbox session) | story flights start with a copy of the awake list, never saved |
| `presets.py` | `_landed` | posts a `landed` event by hand so the moon wakes |
| `session.py` | `Session.awake`, `start`, `save_progress` | keeps and saves the awake list |

Outside the scenes:

| Where | What |
|---|---|
| `game/sim/system_gen.py`, `generate_system` | worlds start at `DORMANT_AWAKEN` (0.15) when `HOOK_AWAKEN` is on (the sim's only look at the hook) |
| `game/sim/parts.py` | the part names "Lantern Pod", "Wick Engine", "Kindling Booster" |
| `game/visuals.py` | `BodyVisual.awaken`, and the emissive colour and style each kind lights up with (`make_visual`) |
| `game/art/stack_parts.py`, `game/art/bake.py` | the flame in the pod's porthole and the carrying loop (`HOOK_LANTERN`); the sprite cache key includes the switch |
| `game/ui/lantern.py`, `game/ui/state.py`, `game/ui/hud.py` | the jar (`bake_jar`), `HudState.show_lantern`, `Hud.lantern_rect` |
| `game/audio/oneshots.py`, `game/audio/tuning.py`, `game/audio/offline.py` | the `awaken`, `relight` and `snuff` sounds, their levels, and the demo flight's `awaken` cue |
| `game/render/particles.py` | the `"awaken"` entry in `BURSTS` |
| `game/scenes/flight_view.py` | world labels brighten with `visual.awaken` (generic; can stay) |
| `game/art/pad.py` | a small lantern hangs on the pad's gantry (flavour only, not behind a switch) |
| `tools/smoke.py`, `tests/test_content_hook.py` | check the moon wakes (smoke only while `HOOK_AWAKEN` is on) |

Nothing in the renderer has to change: with the hook off, worlds simply stay
at `awaken = 1`. The sim changes only if the new hook needs a new rule (see
`docs/ROADMAP.md` section 2).

## How the scene uses this layer

The hook's call sites are in the table above. The report and the names have
these:

```
hud_feed.telemetry_sample                World -> Sample, each frame
hud_feed.fill_clock                      ClockFace -> HudState, each frame
flight_report.FlightReport               recorder.record / note, the GoalTracker, logbook.claim, build_report, the card
session.Session                          holds the NameTag, the Logbook, Records, the goal pick and the awake list; saves them
build.BuildScene, build_info.goal_rows   name.note_edit / reroll / rename as the design changes; the goal picker
```

## Changing direction

| If we decide to... | Do this |
|---|---|
| Turn the hook off for a clean sandbox | `HOOK_AWAKEN = False`, `HOOK_LANTERN = False` in `game/config.py`; pytest (the hook tests skip) and `tools/smoke.py` stay green |
| Turn the timed goals off | `FLIGHT_CLOCK = False` in `game/config.py`: no clock, no candle, no goal picker |
| Retune a par | `GOAL_TIMES` in `tuning.py`; re-measure with the autopilots (`fly_to_orbit`, `fly_transfer`, `fly_landing`) and write the runs in the comment |
| Swap the hook for another | Replace the files here, then every row of "Swapping the hook" above |
| Change what a landing means (a beacon, a seed, a delivery) | Rewrite `Discoveries.on_event` and `_begin`; keep returning a `Discovery`. Reword `strings.AWAKEN*` |
| Wake worlds by something other than landing (a flyby, an orbit) | React to `orbit_reached` or `soi_change` in `on_event` instead of `landed` |
| Replace the flame with another instrument (a compass, a seedling, a heartbeat) | Keep `LanternInput` and the `update(dt, rect, inp)` call; redraw inside. Swap the jar in `game/ui/lantern.py` |
| Make the flame calmer or more nervous | `LANTERN_*` in `tuning.py` |
| Give the dark world its moment | Add a body of kind `"dark"` to the system table; `tuning.AWAKEN_EMISSIVE` already lights its veins on waking (moons get theirs the same way, at 1.6) |
| Rename the game | `TITLE` in `game/config.py` (`strings.TITLE` follows it, minus anything in brackets) |
| Make the report sharper or softer | reword `strings.REPORT_CRASH` / `REPORT_LANDED`; the rules do not change |
| Retune when a rule fires | `REPORT_*` in `tuning.py` |
| Judge flights by something else (a delivery, a time, a score) | add fields to `FlightSummary`, fill them in `FlightRecorder.note`, write rules against them |
| Drop the report but keep flight numbers and firsts | `FLIGHT_REPORT = False` in `game/config.py` |
| Give names a different flavour | the two word lists and `NAME_WITH_MARK` in `strings.py` |

## Checked so far

- The package imports with neither pygame nor moderngl loaded.
- Landing on a dormant world returns one `Discovery`; a second landing returns
  none; the home world never does; `awaken` only ever rises and reaches 1.
- Landing on Io wakes Jupiter about a second and a half later
  (`AWAKEN_ECHO_DELAY`, 1.6 s); Europa sleeps on until it is landed on.
- `danger_score` is 0 on the ground and in a calm orbit, 1 when braking is
  already too late, and 0.45 for a nearly dry stage on the way up.
- The flame emits about 240 particles a second in one batch per frame, rounds
  to a sphere about a second after thrust stops, and emits nothing once
  snuffed.

These are now kept true by `tests/test_content_hook.py`. The report, the
logbook and the names are covered by `tests/test_content_report.py` (made-up
telemetry for every rule, plus three flights of the real sim) and
`tests/test_content_names.py`; the save files by `tests/test_content_session.py`.

## Known limits

- The awake list, the logbook, the goal bests, the goal pick and the
  rocket's name are saved (see `game/scenes/session.py`); nothing about a
  flight in progress is.
- Pars away from home read long (20:00 for the Moon, 12:00:00 for Mars) because warp counts;
  a tipped-over landing never meets a land or home goal (it can still wake
  a world); sim time, and so a goal clock, keeps running under a landing card
  that did not meet the goal. Each is a choice to confirm in a playtest.
- There is no `breakup` rule: a crash with that cause (only story flights
  inject leaks) falls back to `unknown`.
- The report's rules were tuned against scripted flights, not against what
  real first-time players do. Expect to move thresholds after a playtest.
- Reaching orbit has no card of its own; its "first" shows on the next card.
- Two phrasings per rule is thin: a player who crashes the same way three
  times reads the first line twice.
- A world wakes on any landing at rest, including a tipped-over one. If the
  jam wants "gently", test `event.data["upright"]` in `on_event`.
- A woken moon's warm veins also show faintly on its day side. That is the
  tested setting; it may want lowering in the visual redesign.
- The flame has not been seen in motion by a human, only in stills.
