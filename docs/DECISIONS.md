# Decision log

Short records of choices that shape the project: what was decided, why, and
how to reverse it. Add a new entry at the bottom when a choice changes; do not
rewrite history. Dates are when the decision was made.

| # | Date | Decision | Status |
|---|---|---|---|
| 1 | 2026-11-27 | pygame-ce + moderngl on Python 3.12 in a project venv | Active |
| 2 | 2026-11-27 | Tiny planets (home world about 1 km radius) | Active |
| 3 | 2026-11-27 | Patched conics with analytic rails for time warp | Active |
| 4 | 2026-11-27 | One rigid body per vessel, no physics-joint library | Active |
| 5 | 2026-11-27 | Terrain is a radial heightmap from day one | Active |
| 6 | 2026-11-27 | Bodies do not spin | Active |
| 7 | 2026-11-27 | The hook lives in `game/content` behind config switches | Active |
| 8 | 2026-11-27 | Desktop only, no browser build | Active |
| 9 | 2026-11-27 | No bundled assets; system fonts with a fallback chain | Amended by 34 (one bundled font) |
| 10 | 2026-11-27 | Colours and fonts are roles in `game/theme.py` | Active |
| 11 | 2026-11-27 | The sim is pure and speaks through events | Active |
| 12 | 2026-11-27 | One continuous camera; the map is just a zoom level | Active |
| 13 | 2026-11-27 | A theme-agnostic mockup is built before the jam | Active, check jam rules |
| 14 | 2026-11-27 | Working title "Far Lantern" | Placeholder |
| 15 | 2026-11-27 | The workshop is the launch pad; scenes share one session | Active |
| 16 | 2026-11-27 | The flight report is a table of rules, judged before the first knock | Active |
| 17 | 2026-11-27 | Sailing away with dry tanks ends the flight with a card ("adrift") | Active, playtest it; amended by 26 |
| 18 | 2026-11-27 | Cold open on the pad once; afterwards the workshop | Amended by 32 |
| 19 | 2026-11-27 | Scripted runs never read or write save files | Active |
| 20 | 2026-11-27 | Rocket names are generated, with a mark number, never typed | Active |
| 21 | 2026-11-27 | The camera follows altitude and the vessel becomes an icon | Active, playtest it; amended by 28 |
| 22 | 2026-11-27 | Any landing that comes to rest wakes a world | Active |
| 23 | 2026-11-27 | Sim tuning choices made while building (side speed, ascent time, engines) | Active; amended by 25 |
| 24 | 2026-11-27 | No high-DPI drawable; exhaust drawn tighter than physics | Active |
| 25 | 2026-11-27 | Sim changes from the review: slower manual turning, honest landings, safer rails warp | Active, playtest the turning |
| 26 | 2026-11-27 | "Adrift" also covers giving up with fuel left and a lob that will not come down for a minute | Active, playtest it |
| 27 | 2026-11-27 | Gentler throttle near zero, key hints for three flights, a repeating "Space" reminder | Active, playtest it; amended by 39 |
| 28 | 2026-11-27 | The camera carries its roll and eases across a sphere change; marker labels move aside | Active |
| 29 | 2026-11-27 | A rocket handed over by `--preset` or `--design` is borrowed; a flight saves its rocket | Active |
| 30 | 2026-11-27 | A scene change collects garbage | Active |
| 31 | 2026-11-27 | The jam theme is Be Fast: story plus timed flights; the lantern is a candle | Active |
| 32 | 2026-11-27 | A menu first: free flight or story; supersedes the boot rule of 18 | Active |
| 33 | 2026-11-27 | Every run-through fits in 4 to 5 minutes; story mode is two short stories | Active; amended by 46 (three stories) |
| 34 | 2026-11-27 | The interface is redrawn as Sprue and Decals, pixel art on one grid, with a bundled open-licence font; supersedes 9 for fonts | Active |
| 35 | 2026-11-27 | Story dialogue lives in `.story` scripts under `game/content/story/` | Active |
| 36 | 2026-11-28 | Story flights speak through the story: toasts by topic, filtered by `STORY_TOASTS` | Active |
| 37 | 2026-11-28 | One toast at a time, placed once, clear of the rocket and its markers | Active |
| 38 | 2026-11-28 | Call-outs over the world sit on paper plates | Active |
| 39 | 2026-11-28 | The key hints are a strip on the bottom edge that folds away; F1 pins them | Active, playtest it; amends 27 |
| 40 | 2026-11-28 | The title card is pressed onto an edge, never centred | Active |
| 41 | 2026-11-28 | The HUD slides off its edges for the flight card; no fade | Active |
| 42 | 2026-11-28 | Orbit rings far bigger than the screen are not drawn | Active |
| 43 | 2026-11-28 | Red Dust's climb starts as R would start it; a lost engine fails the flight | Active, playtest it |
| 44 | 2026-11-28 | Dawn can come mid-meeting: the kettle boils | Active |
| 45 | 2026-11-28 | The cold soak flies on a tenth of a tank | Active |
| 46 | 2026-11-28 | The tutorial is a third short story, Round Before Tea, offered as kit 0; its flights count the clock in real seconds; amends 33 | Active, playtest it |
| 47 | 2026-11-28 | In the tutorial a key on a call-out means "press it now"; it fails "adrift" rather than drifting until tea; a touch of W is its own step; amends 46 | Active, playtest it |

---

## 1. pygame-ce + moderngl on Python 3.12 in a project venv

**Decision.** Use pygame-ce (the community edition of Pygame) for the window,
input, fonts, sound and CPU drawing, and moderngl for a GPU post-processing and
planet-shader pipeline. Python 3.12 in `.venv/`.

**Why.** The user asked for Pygame and for "stellar graphics", and said GPU
shaders are fine. Verified on the development machine (Apple M3 Pro) on
2026-11-27: pygame-ce 2.5.8 and moderngl 5.13.0 give an OpenGL 4.1 context
with 16-bit float framebuffers, and it renders in a hidden window, which lets
the coding agent screenshot its own work. Python 3.12 was chosen over the
machine's 3.14 because teammates are more likely to have it; wheels exist for
both.

**To reverse.** The renderer sits behind the `Renderer` interface in
[ARCHITECTURE.md](ARCHITECTURE.md). A CPU-only renderer can replace
`game/render` without touching the sim.

## 2. Tiny planets

**Decision.** The home world has a radius of about 1 km and surface gravity of
about 9 m/s^2. Low orbit is under 100 m/s with a period of about 90 s.

**Why.** The user chose "real orbits, toy scale". A whole planet fits on
screen, which shows off the shader work and suits the cozy tone. Orbit is
reached in well under a minute, which matters when a jam judge plays for five.
A design study recommended a 40 km world; it measured 63-75 s to orbit and a
planet 2000 rocket-lengths wide, which reads as a flat horizon.

**To reverse.** The system is one data table at the top of
`game/sim/system_gen.py`. Scale the radii, `mu` values and orbit radii
together and retune thrust in `game/sim/parts.py`. Nothing else assumes a size.

## 3. Patched conics with analytic rails

**Decision.** A vessel feels gravity from one body at a time (the one whose
sphere of influence it is in). Bodies move on fixed circular rails. Powered and
atmospheric flight is integrated with semi-implicit Euler at a fixed step.
Above 4x, time warp evaluates the orbit analytically.

**Why.** It gives an exact trajectory line, apoapsis and periapsis in closed
form, and time warp with no drift at any speed. The design study measured that
no integrator survives scaling the time step (66 km of error after ten orbits
at a 16 s step), so warp must not scale it.

**To reverse.** For one special world, add extra attractors inside that
body's sphere of influence and use numeric prediction there. For a fully
arcade game, replace the integrator (`flight.advance` in `game/sim/flight.py`).

## 4. One rigid body per vessel

**Decision.** A rocket is a single rigid body whose mass, centre of mass,
inertia, thrust and torque are computed from its grid of parts. No pymunk.

**Why.** Jointed rockets wobble and explode for reasons players cannot read,
are a tuning sink, and cannot go on rails. A rigid body with explicit failure
rules gives failures that are funny and fair.

**To reverse.** Break-up already splits a vessel into separate rigid bodies.
pymunk could be added for debris resting on the ground only.

## 5. Terrain is a radial heightmap from day one

**Decision.** Every body carries a `float32[1024]` array of surface heights
that both collision and the planet shader read.

**Why.** It costs little now and keeps the crater-digging hook ("Scar Tissue"
in [IDEAS.md](IDEAS.md)) possible later without touching the orbit code.

**To reverse.** Set the arrays to zero for perfectly round worlds.

## 6. Bodies do not spin

**Decision.** Planets and moons do not rotate in the simulation. Clouds drift
in the shader for life.

**Why.** A rotating frame complicates landing, launch and the pinned landed
state for little gain at this scale.

**To reverse.** Add a rotating frame for landed vessels and rotate the terrain
lookup by `rotation_at(t)`.

## 7. The hook lives in `game/content`

**Decision.** The lantern flame and the waking worlds are implemented in
`game/content/` and guarded by `HOOK_LANTERN` and `HOOK_AWAKEN` in
`game/config.py`. The sim and the renderer know nothing about them beyond a
generic `BodyVisual.awaken` value.

**Why.** The jam theme is unknown. The hook must be replaceable in hours.

**To reverse.** Set the switches to False, or replace the files.

## 8. Desktop only

**Decision.** No browser build.

**Why.** The user chose desktop with GPU shaders. A WebAssembly build would
constrain the shader pipeline and performance.

**To reverse.** Would need a CPU or WebGL-compatible renderer behind the same
interface, and a check of what the browser toolchain supports at that time.

## 9. No bundled assets

**Decision.** Everything is drawn or synthesised by code. Fonts come from a
chain of common system fonts with pygame's built-in font as the last resort.

**Why.** There is no artist, and nothing is downloaded without the user's say.
The trade-off is that text looks slightly different on each operating system.

**To reverse.** Put openly licensed font files in `assets/fonts/` with their
licence text and list them first in the chains in `game/theme.py`.

## 10. Colours and fonts are roles

**Decision.** Drawing code asks `game/theme.py` for a role (`hull`,
`ui_accent`), never a literal colour.

**Why.** Re-skinning the rocket and the UI after the theme is announced
becomes one new `Theme`. Worlds and particles have their own tables
(`make_visual` in `game/visuals.py`, the top of `game/render/particles.py`;
GRAPHICS section 7).

**To reverse.** Nothing to undo; a module may ignore the roles and the
re-skin simply stops reaching it.

## 11. The sim is pure and speaks through events

**Decision.** `game/sim` imports no pygame, is deterministic, and reports
what happened as `SimEvent`s that scenes and content react to.

**Why.** It can be tested headless, tuned by script, and the theme layer can
change without touching physics. Determinism also makes replays possible later.

**To reverse.** Not recommended; the tests and every scripted check depend on it.

## 12. One continuous camera

**Decision.** The map view is the flight view zoomed out, not a separate scene.

**Why.** Half the code, and the unbroken zoom from rocket to solar system is
itself a striking moment.

**To reverse.** Add a map scene to `game.app.SCENES`; `FlightCamera`'s map
framing can be reused.

## 13. A mockup before the jam

**Decision.** Build a theme-agnostic playable mockup and documents now.

**Why.** The user asked for something working, well documented, that leaves
room to change direction.

**Caution.** Many jams forbid code written before the theme is announced.
Check the rules. If they forbid it, treat this repository as a reference and a
rehearsal, and rebuild during the jam.

## 14. Working title

**Decision.** "Far Lantern" is a placeholder in `game/config.py`.

**Why.** Something had to go in the window title. Rename it freely.

## 15. The workshop is the launch pad

**Decision.** There is no separate builder screen. `BuildScene` draws the same
home world with the same renderer, with the camera parked at the pad at one
grid cell per metre, and the rocket is a GPU sprite under the UI grid. LAUNCH
eases the camera to the flight scene's opening framing and swaps scenes on a
frame where both draw the same picture. What must survive the swap (the
design, its name, the logbook, the awake worlds, the cloud clock) lives in one
`Session` object on the App.

**Why.** "The workshop is the launch pad: no scene cut between building and
flying" is one of the things DESIGN.md says makes the game stand out, and it
is cheap: the scenes already share the renderer, the art and the system
generator. A session object was needed anyway, or returning to the workshop
would forget the rocket and put every world back to sleep.

**To reverse.** For a plain cut set `BUILD_EASE_OUT = 0` in
`game/scenes/tuning.py`. For a studio-style builder on a flat backdrop, skip
`draw_bodies` and `draw_pad` in `BuildScene.draw`; nothing else depends on
the pad being there.

## 16. The flight report is a table of rules

**Decision.** `game/content/report.py` holds two ordered tuples of
`Rule(id, test)`; the first test that passes names the cause. The wording
for each id (two phrasings, a real hint, an epithet) is in `strings.py`, the
thresholds in `game/content/tuning.py`. A crash is judged on the telemetry
from the moment before the first contact, not the moment of the crash event.

**Why.** Rules as data can be re-skinned to an unknown theme in an hour and
tested with made-up flights. The "moment before" rule came from a bug found
by flying it: the sim breaks a rocket from the bottom up over about a second,
so by the time the pod goes the engine and tank are gone, and every crash
read as "ran out of fuel".

**To reverse.** `FLIGHT_REPORT = False` in `game/config.py` turns the card
and the slow motion off and leaves toasts; the logbook is still kept.

## 17. "Adrift" is an ending

**Decision.** A vessel on an escape path from the home world, with no fuel,
no stages left and no moon ahead, is shown the report card after five
seconds (`REPORT_ADRIFT_SECONDS`). The card can be put away to keep watching.

**Why.** The sim's author measured that a first-time player who holds the
throttle and touches nothing leaves the home world for good, dry, in 13
seconds, and then drifts for over six minutes with nothing to do. That is the
most likely first flight a jam judge will have. The card turns it into the
designed first failure: a joke, a real hint, R to try again.

**To reverse.** Set `REPORT_ADRIFT_SECONDS` very large. Better long-term fixes
are in the sim (a less generous Starter, or an under-fuelled first rocket as
DESIGN.md's "first ninety seconds" suggests) and should be tried in a
playtest; this decision only makes sure the judge is never stranded.

## 18. Cold open once, then the workshop

**Decision.** A plain `python main.py` opens on the pad, rocket ready, one
pulsing key, no menu, until the player has lifted off once. That sets
`seen_opening` in `saves/progress.json`; later boots open the workshop with
the last design. The title fades in the first time a vessel leaves the
atmosphere in each run of the game.

**Why.** The first thirty seconds decide what a judge thinks. A returning
player wants their rocket, not the tutorial.

**To reverse.** `COLD_OPEN = False` always opens the workshop. `--fresh` shows
the first-time opening without touching the saves. `--scene` and `--preset`
always win.

## 19. Scripted runs never touch the save files

**Decision.** Any run with `--frames`, `--hidden` or `--fresh` keeps its
session in memory (`SaveStore(None)`); `--frames` and `--hidden` runs also
seed the name generator. `FAR_LANTERN_SAVES` makes a `--frames` or
`--hidden` run use files on purpose; `--fresh` always stays in memory.

**Why.** The game checks itself by screenshot. Those runs must be repeatable
(the same picture every time, down to the rocket's name) and must not open
the workshop one day and the pad the next because someone played in between,
or overwrite a player's rocket.

**To reverse.** Not recommended. `tools/smoke.py` shows the supported way to
test with real files: pass `AppOptions(saves_dir=...)` a scratch folder.

## 20. Names are generated

**Decision.** A rocket is named by the game: a gentle adjective, a humble
noun, and a mark number that goes up the first time a flown design is
changed. Tab or the die button rolls new words. There is no text entry.

**Why.** It costs an hour and produces "Patient Kettle Mk IV, the Sideways",
which does a lot of the tone's work. Text entry needs focus handling, an
input cursor and bad-word decisions.

**To reverse.** The lists are in `strings.py`. For typed names, give the
workshop a text field and write `session.name.base`.

## 21. The camera follows altitude; the vessel becomes an icon

**Decision** (from the first integration pass). The flight camera's zoom is
a function of altitude: close on the pad, the whole world in view from orbit,
with the mouse wheel multiplying that framing. When the vessel would be
smaller than about 16 to 30 pixels it is drawn enlarged, with its plume.

**Why.** One continuous view with no mode switch, and the rocket is never
lost. It is beyond the original brief and has not been felt by a human.

**To reverse.** `CAM_FOLLOW_ALTITUDE = False` and `VESSEL_MIN_PX = (0, 0)` in
`game/scenes/tuning.py`.

## 22. Any landing that comes to rest wakes a world

**Decision** (first integration pass). A tipped-over landing counts, and a
giant that cannot be landed on wakes a moment after one of its moons.

**Why.** Discovery over danger: the reward should not be withheld for style.

**To reverse.** Test `event.data["upright"]` in `Discoveries.on_event`.

## 23. Sim tuning choices made while building

**Decisions** (from the sim's author; details and measurements in
[PHYSICS.md](PHYSICS.md)).

- `SAFE_LANDING_SIDE_SPEED` is 1.5 m/s, not 3: a faster skid tips a lander on
  the low-gravity moons.
- The 35-60 s time to orbit is met by the autopilot's shallow gravity turn
  (37.6 s). A steep climb takes 18 s for the same fuel; on a 1 km world the
  engine only burns for about 10 s, so the coast sets the time.
- Engines were retuned (Bell 25 kN at 228 m/s, Wick 15 kN at 300 m/s) so the
  Starter reaches orbit with about 31 % of its fuel.
- The sim emits one extra event kind, `warp_dropped`.

**To reverse.** One constant in `game/config.py` or one row in
`game/sim/parts.py` each; `tools/sim_report.py --fly` re-measures.

## 24. No high-DPI drawable; exhaust drawn tighter than physics

**Decisions** (from the renderer's author and the first integration pass).

- `HIGH_DPI = False`. A Retina drawable is possible through `pygame.Window`
  but breaks `Surface.convert()` and `display.flip()` everywhere
  ([GRAPHICS.md](GRAPHICS.md) section 10).
- Exhaust is drawn with a "visual" air density that never falls below 0.3,
  because the physically wide vacuum plume read as brown smoke when the
  vessel is an icon (`EXHAUST_AIR_FLOOR` in `game/scenes/tuning.py`).

**To reverse.** Both are single constants. (`HIGH_DPI` became one only after
the review: until then `App` passed `high_dpi=False` and ignored it. It now
passes `None`, so the constant decides; see GRAPHICS section 10 before
turning it on.)

## 25. Sim changes from the review

**Decisions** (from the review's sim and playtest passes; numbers and tests
in [PHYSICS.md](PHYSICS.md)). They amend entry 23.

- **Manual turning is capped at 40 degrees a second**
  (`SIM_STEER_MAX_RATE` 2.5 -> 0.7 rad/s). At 2.5 the nose coasted on about
  1.7 times as far as it had turned when the key was released, and a 1 s
  lean on the Starter turned it into the ground. Now a 1 s hold leans about
  33 degrees and settles about 45. Do not go below 0.7:
  `test_steering_with_gyro_and_gimbal` fails at 0.6.
- **A craft at rest is pinned whenever its centre of mass is over its
  support** (`STABLE_MARGIN_M` in `game/sim/contact.py`, 0.05 -> 0.0 m). With
  the 5 cm margin a lopsided craft resting near the edge of its feet never
  fired `landed`.
- **Rails warp lets go 20 s before an airless moon's ground**
  (`SIM_RAILS_GROUND_LEAD = 20.0`). It used to let go 11 to 13 m up at 28
  to 43 m/s, a certain crash.
- **Rails warp searches harder for a moon's sphere**
  (`SIM_RAILS_SEARCH_SAMPLES = 2048` per lap; the drawn line keeps 256), and
  is refused within `SIM_RAILS_FLOOR_SLACK` (0.01 m) of the floor it just
  dropped at. Both stop the vessel riding through something on rails.
- **Tanks side by side drain together**, equal shares, so a mirrored rocket
  stays balanced. Before, the leftmost tank emptied first and the rocket
  flipped.

**To reverse.** Each is one constant in `game/config.py` (or
`STABLE_MARGIN_M` in `contact.py`); the tank order is the row loop in
`run_engines` in `game/sim/flight.py`. Every one has a regression test in
`tests/test_sim_*.py` that will fail, on purpose.

## 26. "Adrift" covers more endings

**Decision.** The adrift card (entry 17) also comes in two more cases: the
player cut the engine with fuel left on a flight that never reached orbit
and the path escapes; or the tanks are dry, the vessel is still climbing,
and its high point is more than `REPORT_ADRIFT_LOB_SECONDS` (60) away. A
dry escape whose path meets a moon only counts as "on the way somewhere" if
it then hits it or stays (a fly-past still drifts). The "leaving for good"
toast looks only at the path round the home world. The rules are
`FlightReport._is_lost` (`game/scenes/flight_report.py`).

**Why.** The review found players stranded for minutes with no card: a
prediction patch round the Sun that happened to meet a world, an Explorer
whose first stage ran dry on an escape, a high lob, and a player who obeyed
"X cuts the engine" and then got nothing.

**To reverse.** Set `REPORT_ADRIFT_SECONDS` very large to drop the card
altogether, or `REPORT_ADRIFT_LOB_SECONDS` very large to drop only the lob
case.

## 27. Feel set by script: throttle, hints, the "Space" reminder

**Decisions** (from the review; none has been felt by a person).

- W/S move the throttle at `THROTTLE_RATE` times
  `max(THROTTLE_FINE_FLOOR, throttle)` (0.15), so a moon hover at 5 to 15 %
  is about 20 frames of W instead of 3. Off to full now takes 3.25 s, not 1.1.
- Key hints stay up for the first `HINT_FLIGHTS` (3) flights of a run, and
  end with an F1 row, so the player can find them again.
- "This stage is dry. Space lets it go." repeats every
  `STAGE_REMINDER_SECONDS` (8) while a dry stage is carried with the
  throttle open and another waits.
- "On course to meet {body}" shows once per moon when a burn from an orbit
  finds one; it is not shown on the climb, where it would contradict "leaving
  for good".

**To reverse.** All in `game/scenes/tuning.py`: `THROTTLE_FINE_FLOOR = 1.0`,
`HINT_FLIGHTS = 1`, `STAGE_REMINDER_SECONDS` very large. The meet toast is
`FlightScene._meet_hint`.

## 28. The camera carries its roll; marker labels move aside

**Decisions** (amend entry 21).

- The camera's roll is kept within half a turn and moved the short way each
  frame. As a pure function of position it banked whole turns over laps of a
  low orbit and unwound them on the way down, spinning the view.
- On the frame a sphere of influence is crossed, the jump in focus is kept
  and eased away at `CAM_SOI_EASE_RATE` (2 per second). Side effect: `R`
  near another world eases back to the pad over about a second.
- Trajectory marker labels are no longer always to the right of their ring:
  each tries a short list of sides starting away from its world, keeps
  inside the window and steps round labels already placed; MEET goes first
  (`MARKER_LABEL_GAP_PX`, `MARKER_LABEL_EDGE_PX`).
- On the map, worlds never draw smaller than `BODY_MIN_RADIUS_PX` = 5.5 px
  (was 3.0), so dormant moons outshine the background stars.

**To reverse.** `CAM_SOI_EASE_RATE` very large removes the carry; the roll
and the labels are `FlightCamera.update` and `flight_view.draw_markers`;
`BODY_MIN_RADIUS_PX` is in `game/config.py`.

## 29. A borrowed rocket is not saved; a flight saves its rocket

**Decision.** A rocket handed over by `--preset` or `--design` is
`Session.borrowed`: `save_design()` writes nothing until an edit, a new name
or LAUNCH makes it the player's. The first liftoff of a flight writes
`last_design.json` (the name tag and "it has flown"), not only
`progress.json`. Whatever part of a save file has the wrong shape is left
out, like an unreadable file.

**Why.** Starting with `--preset orbit` and pressing B used to replace the
player's own rocket, and a session that never visited the workshop forgot the
rocket's name and that it had flown. A hand-edited save crashed every boot.

**To reverse.** Drop the `borrowed` checks in `Session.save_design` and the
`save_design()` call in `FlightReport._on_liftoff`.

## 30. A scene change collects garbage

**Decision.** `App.switch` runs `gc.collect()` after the new scene has
entered.

**Why.** A flight scene and its reactions, controls and report reference
each other, so a scene that was left waited for the cycle collector and
memory climbed with every trip to the workshop. Measured: one live
`FlightScene` at every trip over 40 round trips. It costs about 4 to 6 ms on
a frame where nothing is moving. A scene that asked for the change itself is
still running, so it is freed at the next change: at most one dead scene
lingers.

**To reverse.** Delete the `gc.collect()` line in `App.switch`.

## 31. The theme is Be Fast: story plus timed flights

**Decision.** The jam theme is Be Fast. We bend rather than swap: every
free-flight goal is timed against a par, the flight card shows time, par and
best, the lantern is a candle that burns down as you fly, and story mode runs
against a clock. The full theme hour is in [THEME.md](THEME.md).

**Why.** The user chose "story plus timed flights". On planets this small,
orbit takes about 40 seconds, so speed suits the sandbox, and the story's
lesson (rushing a launch costs lives) becomes a twist: the player is fast so
the people in charge can be patient.

**To reverse.** The timing lives in `game/content` (goals, report, lantern)
and story mode behind `STORY_MODE`; switching the clock display off and the
candle back to a plain flame restores the earlier game.

## 32. A menu first

**Decision.** The game opens on a menu: Free flight or Story, then a story
picker. Free flight keeps the cold open: a first-time player who picks it
starts on the pad with one key hint; a returning player gets the workshop.
`--scene`, `--preset` and `--story` skip the menu.

**Why.** The user asked for a menu with a choice of free play or story mode.
Entry 18 booted straight onto the pad because there was only one way to play;
there are now two.

**To reverse.** Make the opening scene the one entry 18 describes and reach
story mode from the workshop.

## 33. A run-through fits in 4 to 5 minutes

**Decision.** Every story, played start to finish by someone new to it, takes
at most 4 to 5 minutes. Story mode is two short stories (a third is optional):
Frost Morning, cut down to one flight, the meeting and the launch, and Red
Dust, a rescue on Mars in 2042. Story flights use a ready-made rocket; the
workshop is free flight's.

**Why.** The user's rule for the jam: "each runthrough on the jam must be at
most like 4-5 minutes". Judges play many entries.

**To reverse.** The per-story clock and the quest list are data in
`game/content/story/`; longer stories are more quests and a longer clock.

## 34. Sprue and Decals, on one pixel grid, with a bundled font

**Decision.** The interface is redrawn in one visual world, Sprue and Decals
(plastic model kits: sprue frames, one-ink instruction sheets, waterslide
decals), as pixel art on a single integer grid: everything is drawn at a
logical resolution and scaled by a whole number. Type is Jersey 10, bundled in
`assets/fonts/` with its SIL Open Font License; big numbers are stencil
glyphs drawn in code. The direction is recorded in
`.impeccable/surfaces/game-ui.md`.

**Why.** The user found the first interface generic ("AI sloppy") in its
panels, type and colours, and said they like pixel art. The world was chosen
by a random roll over the usual space-game look; one font file is the only
exception to "no bundled assets", agreed by the user.

**To reverse.** Point `game/theme.py` back at the old Theme and the old font
chains. Delete `assets/fonts/` to return to system fonts.

## 35. Story dialogue lives in `.story` scripts

**Decision.** Everything a player reads in story mode lives in
`game/content/story/`: the dialogue in plain-text `.story` scripts (format in
[STORY.md](STORY.md)) and short labels in `text.py`. This is a deliberate
exception to "player-facing text goes in `strings.py`".

**Why.** Dialogue needs a screenplay format a writer can read top to bottom
and check with `tools/story_lint.py`.

**To reverse.** Not sensibly; the alternative is dialogue as Python data.

## 36. Story flights speak through the story

**Decision.** Every toast the flight scene says goes through
`flight_effects.say(scene, topic, text, kind, seconds)` with a topic. Free
flight says every topic. In a story flight the director decides
(`StoryDirector.allows_toast`): only the topics in `STORY_TOASTS`
(`game/scenes/story_director.py`), which are the answers to the player's own
keys and the warnings that help them fly (`steering`, `stage_none`,
`chute_armed`, `chute_torn`, `chute_none`, `escape_none`, `warp`, `fuel`,
`escaping`), and only while counting down or flying. The toasts are cleared
when the hint card comes up. The SPACE call-out shows in a story only where
`StoryDirector.wants_opening_hint()` says lighting the engine is the next
step: not from orbit, not in the climb after a landing, never while the crew
fly.

**Why.** Free flight's narration ("Liftoff.", "A match strikes. Back on the
pad.", the crash lines, "The autopilot has done its bit. Over to you." when
the crew's autopilot finished) talked over the radio, the objectives and the
hint card, which tell the story.

**To reverse.** Return `True` from `StoryDirector.allows_toast`, and from
`wants_opening_hint` for the call-out.

## 37. One toast at a time, clear of the rocket

**Decision.** The top edge carries one toast (`style.TOAST_MAX` = 1). Toasts
that arrive within `TOAST_JOIN_S` (0.25 s) join one decal of up to
`HUD_TOAST_MAX_LINES` (4) lines; a newer toast waits for the one up to peel
off. A toast is placed once, when it comes up: in the stretch of the top
lane nearest the middle that is clear of the vessel (a box at least
`VESSEL_CLEAR_MIN_PX` across, stretched `VESSEL_CLEAR_AHEAD_PX` past its
nose), its marker rings and the marker labels' preferred spots
(`Hud.keep_clear`, fed by `FlightScene.draw`), wrapping narrower down to
`HUD_TOAST_MIN_W` if it must. With no room up there it rests just above the
bottom strip. After that it moves only if the vessel or a ring runs into it,
so it does not hop about.

**Why.** Stacked toasts collided with the story overlay and with each
other, and the design review asked for one call-out at a time. A toast in
the top centre sat on a climbing rocket and took the HIGH label's place:
"High enough!" comes up exactly when the rocket and its high point are near
the top of the screen.

**To reverse.** Raise `style.TOAST_MAX` for a stack. Drop the
`hud.keep_clear(...)` call in `FlightScene.draw` and the toasts sit in the
top centre again.

## 38. Call-outs over the world sit on paper plates

**Decision.** A call-out or a note drawn over the flight's world or the
workshop's mat is one navy ink on a small paper plate
(`game/ui/callouts.py`), with its leader in ink cased in paper. This
replaces lettering outlined in sky ink. The menu's box art keeps the plain
one-ink call-out (`kit.draw_callout`), because its sky is known.

**Why.** Outlined letters read smudgy on the pale day sky and on Mars sand,
and broke the instruction sheet's one-ink rule.

**To reverse.** Have `flight_labels.draw_opening_callout`,
`story_overlay.py` and `builder_overlay.py` call `kit.draw_callout`
(`Pen.callout`) again instead of the `callouts.draw_plate_*` functions.

## 39. The key hints are a strip on the bottom edge that folds away

**Decision** (amends entry 27). The key hints are a strip of
instruction-sheet paper riding on top of the bottom decal strip, from right
of the lantern jar to the window's right edge, in the fewest rows that fit
(at most `HUD_KEYS_MAX_ROWS`, 3). Their labels are shorter
(`strings.HINTS_PAD`, `HINTS_FLIGHT`, `HINTS_CRASHED`), so the ten flight
keys stay two rows deep at 1024x576. They still show for the first
`HINT_FLIGHTS` (3) flights of a run, and in each of those they fold away
`HINT_FOLD_SECONDS` (20 s, counted off the ground) after liftoff by sinking
down behind the strip. They never cover the map or show under the flight
card. F1 hides them, or brings them back pinned, the map view included.
While the SPACE call-out greets a flight the strip stays folded and the
`ON_PAD` toast is not said.

**Why.** The ten-row sheet under the world tag was a box floating over the
world for the whole of the first three flights, against the rule that the
middle of the frame belongs to the world (the design review's "floating
boxes").

**To reverse.** `HINT_FOLD_SECONDS` very large (`game/scenes/tuning.py`)
keeps the hints up all flight. To bring the sheet back under the world tag,
draw it there in `HudDrawMixin._draw_hints` (`game/ui/hud_draw.py`); the old
`hud_parts.hint_sheet` was removed, so it has to be written again.

## 40. The title card is pressed onto an edge

**Decision.** The title card (the game's title at the edge of the air,
"NIB is awake") no longer sits centred in the upper middle (`HUD_TITLE_Y` is
gone). It is pressed onto an edge, chosen once when it starts: the left edge
under the world tag, else the right edge under the clock column, else the
left edge above the bottom strip, the first that is clear of the vessel and
its marker rings, the HUD's pieces, reserved story panels and the toasts
(`HudPlaceMixin._place_title`, `game/ui/hud_place.py`). It never contains
the frame's centre. Its letters still arrive one by one.

**Why.** In the upper middle it covered the world the rocket was climbing
through, against the same rule as entry 39.

**To reverse.** In `HudPlaceMixin._place_title`, put a centred spot first
in `spots` and drop the `not r.collidepoint(centre)` test.

## 41. The HUD slides off its edges for the flight card

**Decision.** While the flight card is up the HUD steps aside:
`FlightScene._card_cover` rises to 1 over `HUD_CARD_SLIDE` (0.2 s,
`game/scenes/tuning.py`) and drives `Hud.aside`, which slides every piece
off its own edge in whole logical pixels, each only as far as it needs to
leave (the strip, the key strip, the jar and the ruler down or right; the
world tag, the clock column and the toasts up; the title card sideways). At
1 nothing is drawn. World labels and the flame are hidden while it slides.
This replaces a 0.2 s partial-alpha fade of the whole HUD layer
(`HUD_CARD_FADE` and `draw.blit_alpha` in `flight.py`).

**Why.** The fade broke the kit's rule that every pixel is on or off, for a
fifth of a second every time a card came up. A slide is the motion the HUD
already uses when it arrives from the workshop (`Hud.reveal`).

**To reverse.** `HUD_CARD_SLIDE = 0` makes it an instant cut. To leave the
HUD under the card, stop raising `_card_cover` in `FlightScene.update`.

## 42. Orbit rings far bigger than the screen are not drawn

**Decision.** An orbit ring whose radius is past `RING_HUGE_DIAG[0]` (1)
screen diagonals fades out, and past `RING_HUGE_DIAG[1]` (2) it is not
drawn (`flight_view.draw_orbit_rings`; this replaces `RING_HUGE_DIM`). The
moons' rings, and the rings round the star at system scale, stay.

**Why.** On the map, Tarn's own path round the star has a radius of about
2.6 screen diagonals, and the arc of it on screen crossed the map as a
faint straight line that read as a stray mark, not an orbit.

**To reverse.** Make `RING_HUGE_DIAG` very large in `game/scenes/tuning.py`
(for example `(1e9, 2e9)`).

## 43. The climb home starts as R would start it

**Decision.** Red Dust's climb from the base starts the way `R` restarts
it, however the landing went: the engine off, the tanks at `CLIMB_FUEL`
(0.7, `game/content/story/tuning.py`, through the `UP` quest's
`Flight.fuel`) and the steering help on hold (`START_STEERING["up"]` in
`game/scenes/story_director.py`), never the descent's retrograde. Coming to
rest, a steering help that follows the path (prograde or retrograde) becomes
hold (`GROUND_STEERING`), so a hop never flips the rocket. A bump that
knocks the lander's engine off fails the flight (`part_lost`, with the hint
card and `R`) instead of carrying on with only a radio line.

**Why.** In the scripted playtest of 2026-11-28 the climb kept the
descent's retrograde, which on a climb points straight down: every player
who did not press `T` flipped over at liftoff. That was its blocker.

**To reverse.** `START_STEERING` and `GROUND_STEERING` in
`story_director.py`; the `fuel`, `keep_parts` and `fail_on` of the `DOWN`
and `UP` quests in `game/content/story/stories/red_dust.py`.

## 44. Dawn can come mid-meeting

**Decision.** Frost Morning's meeting beat has an out knot (`Beat.out_knot`
in `game/content/story/model.py`): once the clock is out, the scene goes to
`kettle_boils` at its next choice, and Sconce decides with what has been
shown so far. Before, a meeting that had started ran on past dawn, and the
clock changed nothing until it ended. The lint checks that an out knot is
part of its scene.

**Why.** A slow reader in the scripted playtest of 2026-11-28 ran 6:57,
over the five-minute rule (entry 33), and the clock had no effect on the
meeting.

**To reverse.** Remove `out_knot="kettle_boils"` from the `meeting` beat in
`game/content/story/stories/frost_morning.py`.

## 45. The cold soak flies on a tenth of a tank

**Decision.** The Sample Kettle starts with its tank 10 % full
(`MISSION_STARTS["cold_soak"]` in `game/sim/missions.py`; it was 15 %). It
now peaks at about 190 m (Tarn's air ends at 140 m) and is home in about
23 s instead of about 500 m and 38 s (`tools/sim_report.py --fly
--missions`).

**Why.** The flight's job is to carry the seal above the freezing air and
back; the rest was waiting under a parachute, about 15 s of a five-minute
story. The story smoke's Held run went from 3:18 to 3:03.

**To reverse.** `fuel=0.15` in `MISSION_STARTS["cold_soak"]`, then re-run
`tools/story_smoke.py` and update the run times in
[STORY.md](STORY.md#measured-run-times).

## 46. The tutorial is a third short story, offered as kit 0

**Decision.** The game teaches a first flight with a third short story,
*Round Before Tea* (`game/content/story/stories/round_before_tea.py`, its
script `game/content/story/scripts/round_before_tea.story`), built on the
story engine, instead of the sheet-based tutorial planned in
[handbook/tocome.md](handbook/tocome.md) section 4.1. It is kit 0 on the
menu's lid and on the story picker (`game/scenes/menu_kits.py`), highlighted
for a first-time player, behind `config.TUTORIAL`. Two flights teach one key
a step: Space, A or D, X, T to PROGRADE, the full stop, Z to orbit; then T to
RETRO, Z until the line dips, X, C and a soft landing. What came with it:

- Objective kinds that tick on the world's state (`game/content/story/steps.py`:
  `lean`, `steering`, `engine_off`, `warp`, `map`, `deorbit`, plus the
  `liftoff` event), a step's own key call-out (`Objective.callout`, a key of
  `text.CALLOUTS`), a `stalled:<id>` trigger moment for a helper line, and the
  map flag passed in by the director (`QuestTracker.observe(...,
  map_view=..., real_dt=...)`). `QuestTracker` stays pygame-free.
- `Flight.warp_spends_clock`: False on both tutorial flights, so they spend
  the story clock in real seconds. The other stories keep sim seconds.
- In the tutorial's climb, faster time stops itself 2 sim seconds before the
  high point (`WARP_TO_HIGH_POINT`, `HIGH_POINT_SLOW_S` in
  `game/scenes/story_director.py`).
- `HIGH_POINT_CLEAR_M` (`game/content/story/tuning.py`), the margin above
  the air the high point needs before the engine-off step ticks, is 100 m
  (first set at 30), so HIGH must pass 240 m on Tarn.
- A gentle rocket, the Teaspoon (`first_flight` in `game/sim/missions.py`,
  thrust to weight 1.29), exempt from the TWR above 1.5 rule in
  `tests/test_sim_missions.py`.
- No map step and no scene between the two flights (the plan had both).
- The menu's side panel packs itself tighter when its kits do not fit
  (`FITS` in `game/ui/menu_layout.py`: no tagline, a smaller title, compact
  cards), so three kits fit on the lid at 1024x576. A window with room keeps
  the full design.

**Why.** Judges play with no instructions read, and nothing taught orbit,
faster time, the steering help, landing or the parachute step by step. The
story engine already had what a tutorial needs (objectives with tick boxes,
key call-outs on paper plates, radio lines, a kind hint card and `R`, a
clock, endings, a card, saved progress and a smoke run), so a story cost a
fraction of the sheet plan's 14 to 18 hours and fits Be Fast with a gentle
clock (TEA IN 04:00). Real seconds: counted in sim seconds, the step that
teaches faster time would spend the tea faster. The stop before the high
point: a scripted novice burning up to 1.5 s early always closed the orbit,
1 s late only 25 times in 36. The 100 m margin: 151 of 180 scripted mixes of
early and late presses reached orbit at 30 m with a 15 degree lean, 169 at
100 m with 25 degrees. The Starter lands at 6.6 m/s under one parachute and
breaks its legs. Tarn's map is framed for its moons, so Tarn is a dot there.
No "round" scene: the story has no backdrop of its own, and a radio line
does the handover in less time.

**To reverse.** `config.TUTORIAL = False` takes kit 0 off the lid and the
tutorial off the picker; the menu is then as before (the story,
`--story round_before_tea`, its smoke runs and its tests stay). To remove the
story itself: take `round_before_tea` out of `_MODULES` in
`game/content/story/stories/__init__.py`, with its rows in
`game/content/story/text.py` and `tuning.py`, its runs in
`tools/story_smoke.py`, `tests/test_story_round_before_tea.py` and the
tutorial rows in `tests/test_story_stories.py`; the menu turns kit 0 off by
itself when the story is gone. The pieces one by one: `warp_spends_clock=True`
on its flights; an empty `WARP_TO_HIGH_POINT`; `HIGH_POINT_CLEAR_M = 30.0`.
The engine's new kinds and fields are optional and cost the other stories
nothing.

## 47. A key on a call-out means "press it now"

**Decision.** Review of entry 46 by flying it with scripted novices who do
exactly what each call-out says. Changes, all in the story engine and
Round Before Tea:

- A step's own call-out shows its key only once pressing it is right
  (`steps.key_due`, `steps.callout_now`): the climb's X once HIGH passes
  240, its Z 2 s before the top (`TOP_KEY_S`), the T until the mode is set,
  the C until the chute is armed, the W below 40 m. Until then the plate has
  no key and says what it waits for (`text.CALLOUT_WAITS`: "Wait for HIGH
  240", "Coast to the top", "Nose coming round", "Opens in the air", "Wait
  for 40 m", "Gently down"). A key at work (Z at full power for a burn, A or
  D held, W opening the throttle) is drawn pressed.
- A `steering` step on PROGRADE or RETRO ticks once the nose is within
  `STEER_ALIGN_DEG` (15) of the path, not when the mode is set. A ticked
  steering step whose mode is changed again before its burn shows its T
  plate again (`steps.steering_lost`).
- A new failure reason, `adrift` (leaving the world, or in orbit with a dry
  tank), used only where a flight's `fail_on` names it: both tutorial
  flights.
- The flight home's last steps: `X` is a `cut` step (the engine off,
  wherever the high point is), then a new step, `ease` ("Below 40 m: W to
  20%": `EASE_ALT_M`, `EASE_THROTTLE`), then the landing, whose own
  call-out asks for `S` only if it climbs and `W` only if it falls too fast
  without the touch on. As the canopy opens, the steering help goes to HOLD
  by itself (`CHUTE_STEERING` in `game/scenes/story_director.py`).
- In the tutorial's climb faster time also stops whenever the engine is lit,
  and the `warp` step ticks when the top is 2 s away even if time was never
  sped up.
- Helper lines (`stalled:<id>`) count only the seconds a step's key was due
  and not pressed, with shorter delays in the climb (`TEA_*_STALL_S`).
- The hint card is worded for the step in hand
  (`text.QUEST_FAIL_HINTS["<quest>"]["<reason>:<step>"]`); a step with its own
  call-out that ticks has its next radio line replace the strip at once; a
  hard landing before its turn is `too_fast` rather than `landed_early` when
  the flight fails on both; a parachute step ticks by state if the canopy
  opened while the step before was in hand; the climb's last line is one
  line, so it is heard before the flight moves on.
- Call-out plates keep clear of the HUD's pieces on the window's edges and
  prefer a spot whose leader crosses no decal.
- The tutorial's scenes show the Teaspoon (`story_stage.PLACES`), not the
  Long Lantern. The lid highlights LEARN TO FLY only for a player who has
  not flown: a finished story counts (`menu_kits.first_launch`). With kit 0
  on the lid the STORY kit reads "Short stories, against the clock".

**Why.** The first two steps teach that a plate means press its key now,
and the old plates broke that twice: the X showed at the lean's tick, 5 s
before it was right (following it landed the rocket back on the pad), and
the Z showed 5 to 8 s before the top, at 2x (following it sent the Teaspoon
out of Tarn's pull, where nothing failed and the player drifted until the
tea was poured, about 3.5 minutes). The Z plate for the burn home showed
while the nose still pointed forwards (the high point went to 1.2 km). Under
the canopy the landing plate said `Z X`, and RETRO flipped the rocket the
moment a touch of throttle made it climb (a scripted pilot hit at 16 m/s).
The parachute alone lands a legged rocket at 6 to 7 m/s, over the legs' 6,
so the soft landing needs throttle; as its own step it is taught the way the
lean is, "until the box ticks", and at 20 % the Teaspoon comes down at about
5.5 m/s, letting go of W up to about 0.8 s late still under 6. Flown by a
scripted pilot who presses each plate's key 0.5 to 2 s after it shows, the
tutorial now reaches Home for Tea first time; one who taps A, presses no W,
or presses T three times fails once at most, with the right hint, and gets
home on the next go.

**To reverse.** Each piece on its own: `callout_now` returning
`obj.callout` always (plates show their keys at once); `STEER_ALIGN_DEG =
180.0`; `"adrift"` out of the flights' `fail_on`; the home flight's `off`
back to `engine_off` and its `ease` step removed (with `TEA_HOME_ORBIT_M`
above 240 m, as it is); `CHUTE_STEERING = frozenset()`; `TOP_KEY_S` on the
`warp` rule removed in `steps.done`; the `TEA_*_STALL_S` delays back to 13
s; the `"<reason>:<step>"` hints deleted. The menu: `first_launch` without
the story-records test.

## 48. The story clock runs only in flight, and is shorter

**Decision.** A story's countdown clock holds while people talk: story
scenes, and the hold after a flight ends, count their seconds into the run's
time on the story card (`StoryState.pass_time`) but no longer spend the
clock. Only the story director spends it, while the player has a flight. The
decal in a scene shows the held value. The clocks were shortened to keep the
pressure, each by the reading the story smoke's scripted winning run spent on
it, to a multiple of 15 s: DAWN IN 03:45 to 02:30 (225 s less 79 s of talk;
provisional, as the cold soak and the script change in the next stages),
STORM IN 04:30 to 03:45 (270 s less 47 s), TEA IN 04:00 to 03:30 (240 s less
25 s). The scripted runs end with about as much clock left as before (02:06
against 02:02, 02:28 against 02:25, 02:44 against 02:49). The opening lines now
say the exact length ("Dawn in two and a half minutes", "The storm on the
ridge will take under four minutes", "Tea in three and a half minutes").

**Why.** The 2026-11-28 playtest: reading Frost Morning's seven opening lines
at a normal pace took 85 s of the dawn clock before the player touched a key,
and Gauge's "Dawn in under four minutes" sat under a decal reading 02:52. The
person's rule: the timer only runs when the player has control.

**Consequence.** Dawn can no longer come mid-meeting (entry 44): the meeting
follows the cold soak, whose own clock-out goes to `too_late`, so its
`out_knot` jump only happens for a clock already out. A slow reader is no
longer hurried by the clock; the five-minute rule (entry 33) is kept by the
scripts' reading budgets (`tuning.BEAT_BUDGET_S`, checked by the lint).

**To reverse.** `StoryScene.update` spends `self.state.spend(dt)` again (and
plays the `tick` on each moment), the director's `_leaving` spends too, the
story smoke's `_spend` and `StoryFlow.play_scene` call `state.spend`; put
`tuning.CLOCK_S` back to 225, 270 and 240 and the opening lines back to
"under four minutes", "four and a half minutes" and "You've got four".
