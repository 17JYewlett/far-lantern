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
| 33 | 2026-11-27 | Every run-through fits in 4 to 5 minutes; story mode is two short stories | Active; amended by 46 (three stories), 64 (routes, the cap kept) and 67 (four stories) |
| 34 | 2026-11-27 | The interface is redrawn as Sprue and Decals, pixel art on one grid, with a bundled open-licence font; supersedes 9 for fonts | Active |
| 35 | 2026-11-27 | Story dialogue lives in `.story` scripts under `game/content/story/` | Active |
| 36 | 2026-11-28 | Story flights speak through the story: toasts by topic, filtered by `STORY_TOASTS` | Active |
| 37 | 2026-11-28 | One toast at a time, placed once, clear of the rocket and its markers | Active; amended by 80 (read before the next) |
| 38 | 2026-11-28 | Call-outs over the world sit on paper plates | Active |
| 39 | 2026-11-28 | The key hints are a strip on the bottom edge that folds away; F1 pins them | Active, playtest it; amends 27; amended by 79 (K first, F1 kept) |
| 40 | 2026-11-28 | The title card is pressed onto an edge, never centred | Active |
| 41 | 2026-11-28 | The HUD slides off its edges for the flight card; no fade | Active |
| 42 | 2026-11-28 | Orbit rings far bigger than the screen are not drawn | Active |
| 43 | 2026-11-28 | Red Dust's climb starts as R would start it; a lost engine fails the flight | Active, playtest it |
| 44 | 2026-11-28 | Dawn can come mid-meeting: the kettle boils | Amended by 48 and 52 |
| 45 | 2026-11-28 | The cold soak flies on a tenth of a tank | Active |
| 46 | 2026-11-28 | The tutorial is a third short story, Round Before Tea, offered as kit 0; its flights count the clock in real seconds; amends 33 | Active, playtest it |
| 47 | 2026-11-28 | In the tutorial a key on a call-out means "press it now"; it fails "adrift" rather than drifting until tea; a touch of W is its own step; amends 46 | Active, playtest it |
| 48 | 2026-11-28 | The story clock runs only in flight, and the clocks are shorter | Active; extended by 82 (the hint card holds it) |
| 49 | 2026-11-28 | The default window is 1600x900, an 800x450 grid at K = 2; K is the height over 380 | Active; amended by 73 (smaller to fit the screen) |
| 50 | 2026-11-28 | The worlds are the real Solar System; the long goal is Land on Mars | Active |
| 51 | 2026-11-28 | Frost Morning's flight is a cold joint test in five steps; the abort has its own chute line | Active, playtest it |
| 52 | 2026-11-28 | Sconce opens the meeting with the damaged-only chart; Tallow is heard on every winning path; amends 44 | Active |
| 53 | 2026-11-28 | Frost Morning is told for a new player, and may name Earth and Europa | Active; dedication approved (entry 62) |
| 54 | 2026-11-28 | Landing guidance: a beacon, the zone, a touchdown mark and a purple descent guide | Active, playtest it |
| 55 | 2026-11-28 | The seal diagrams carry a heading and captions | Active |
| 56 | 2026-11-28 | One table of controls: every key the scenes read is an action (`game/input`) | Active |
| 57 | 2026-11-28 | PlayStation and Xbox pads; the last device used picks the pictures, held input is read from both | Active; no real pad tried yet |
| 58 | 2026-11-28 | A key in a sentence is a key word, `{key:ACTION}`, checked by the lint | Active |
| 59 | 2026-11-28 | The Controls page; changes saved at once to `saves/controls.json` | Active; no real pad tried yet |
| 60 | 2026-11-28 | Controllers sit behind a switch, `config.CONTROLLER` | Active |
| 61 | 2026-11-29 | Red Dust's call says which key and when, pointing at the landing marks; Pip's rock pays off in both endings; the tutorial's radio lines fit with every device's words | Active, playtest it |
| 62 | 2026-11-29 | Frost Morning's dedication is approved word for word; Pip's rock adds 5 kg to the climb home; amends 53 and 61 | Active |
| 63 | 2026-11-30 | Failure can be serious, handled gently: three endings lose a crew, reached only by a routed failure, never shown, told afterwards to the failure track | Active; the endings' words await a person's approval |
| 64 | 2026-11-30 | Routes instead of length: new choices and ways through, every route inside the five-minute cap; amends 33 | Active, playtest it |
| 65 | 2026-11-30 | The story smoke's runs live in `tools/story_runs/`, one module per story | Active |
| 66 | 2026-11-30 | Frost Morning's records room and Tallow's memo; Ember and Moss speak | Active, playtest it |
| 67 | 2026-11-30 | A fourth story, Warm Ground, on Io; the picker packs to names only at 1024x576 | Active, playtest it |
| 68 | 2026-11-30 | A mission at another world starts it awake (`MissionStart.awake`, io_lander only) | Active |
| 69 | 2026-11-30 | Warm Ground's climb is taught one plate at a time; after two misses, Hale can fly it | Active, playtest it |
| 70 | 2026-11-30 | Marmalade next door: Warm Ground's volcano is drawn, and erupts on the clock | Active |
| 71 | 2026-12-03 | Esc in a flight pauses, and so does leaving the window (`config.PAUSE`) | Active, playtest it |
| 72 | 2026-12-03 | Esc or Options / Menu on the lid asks once before quitting | Active |
| 73 | 2026-12-03 | The window opens at the largest tested size that fits the screen; amends 49 | Active |
| 74 | 2026-12-03 | A crash in a packaged build leaves a note and says so; a bad flag is still a usage error | Active |
| 75 | 2026-12-03 | The synthesised sounds are tuned to E flat, the music's key | Active, playtest it |
| 76 | 2026-12-03 | Music: Frost Morning's ending holds one track, a track comes back where it was left; new flight sounds | Active, playtest it |
| 77 | 2026-12-03 | Free flight's climb is taught on numbered call-outs after the opening's Space | Active, playtest it |
| 78 | 2026-12-03 | A long safe coast says, once a flight, that time can be hurried | Active, playtest it |
| 79 | 2026-12-04 | Keys that suit a Mac: K hides the key hints, the arrows throttle and light story choices; R3 is unset | Active |
| 80 | 2026-12-04 | A toast is read before the next takes its place; free flight says its goal at liftoff and the next one after | Active, playtest it |
| 81 | 2026-12-03 | The descents from orbit are taught on their plate, key by key, as the radio says | Active, playtest it |
| 82 | 2026-12-03 | The hint card holds the story clock | Active |
| 83 | 2026-12-03 | A landing site gone by in orbit flies the run-in again by itself; Stay put on the ground | Active, playtest it; amended by 85 (the card's reading time) |
| 84 | 2026-12-03 | Leaders pass under the radio line; the landing place's plate goes on the far side | Active |
| 85 | 2026-12-04 | A card that flies the flight again by itself stays up long enough to read; amends 83 | Active |
| 86 | 2026-12-05 | A grounded lander stays put when any story clock runs out | Active |
| 87 | 2026-12-22 | The consistency pass: what the game says matches what it does | Active |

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

## 49. The default window is 1600x900, on an 800x450 grid

**Decision.** The default window is 1600x900 (`config.WINDOW_SIZE`; it was
1280x720). The interface draws it at K = 2, so it has an 800x450 logical
grid: a quarter more room each way than 640x360. K is now the window height
over 380, rounded (`kit.LOGICAL_HEIGHT = 380`, was 360; `kit.k_for`), so
every height from 570 to 949 pixels is K = 2. The other sizes keep their K
and their grid: 1280x720 and 1024x576 are K = 2 (640x360 and 512x288),
1920x1080 is K = 3 (640x360) and 2560x1440 is K = 4. `tools/shots.py` takes
its default `--size` from `config.WINDOW_SIZE`. `tools/ui_sheet.py` draws
four sizes by default, 1600x900 first, and its 1600x900 files have no size
suffix.

**Why.** The first playtest found 1280x720 on a 640x360 grid too chunky and
cramped, and asked for at least 15 to 20 % more
([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md) section 3.1). 380 is the
divisor that keeps every check size crisp. With 450, 1024x576 would fall to
K = 1 and 1920x1080 to K = 2. With 360, 1600x900 would be K = 3, a 533x300
grid with less room than before.

**Consequence.** Visual checks cover four sizes: 1600x900 as well as
1280x720, 1024x576 and 1920x1080. The three older sizes look as they did;
the extra room is the new default window's.

**To reverse.** `WINDOW_SIZE = (1280, 720)` in `game/config.py`.
`LOGICAL_HEIGHT` can stay 380: it gives the same K as 360 at 720, 576 and
1080. Set it back to 360 only if 1600x900 should be K = 3
(`tests/test_ui_kit.py` pins K for each size).

## 50. The worlds are the real Solar System; the long goal is Land on Mars

**Decision.** Free flight, Frost Morning and Round Before Tea fly a
pocket-sized Solar System: system `"sol"` (it was `"tarn"`), the table
`SYSTEM` in `game/sim/system_gen.py`. The worlds keep their real order and
rough sizes, not their distances, and the scale stays toy: Earth's radius is
1 km. Earth and the Moon kept the old home world's and moon's numbers and
ground, so no flight, par or story timing moved. The old worlds became:

| Old | Now |
|---|---|
| Auren | the Sun |
| Kiln | Mercury (airless now, and smaller) |
| Tarn | Earth, the home world |
| Nib | the Moon |
| Gloam | Jupiter (farther out, with its own banded look, visual kind `jupiter`) |
| Mote | Io |
| Corra | gone: Earth has one moon |
| (none) | Mars and Europa, new |

Names carry their article ("the Sun", "the Moon"). Old ids still work:
`LEGACY_IDS` (old body ids, through `SolarSystem.get`) and `LEGACY_SYSTEMS`
(`"tarn"` builds `"sol"`). Old saves still load: `logbook.LEGACY_GOALS`
reads `land_nib` as `land_moon`, and what went with Corra (its goal, its
firsts: `LEGACY_GONE`) is dropped.

With Corra gone, the long goal is Land on Mars (`land_mars` in `GOALS`,
`game/content/goals.py`; "Wake a world" can now be the Moon or Mars). It was
timed with a new interplanetary autopilot (`game/sim/interplanetary.py`,
`fly_interplanetary`): par 12 h, tier marks 9 h and 8 h on the goal clock
(`GOAL_TIMES["land_mars"]` in `game/content/tuning.py`). The first transfer
window opens about 1300 s into a new flight (`MARS_PHASE_DEG`). Red Dust
keeps its own system (`RED_DUST`), whose Mars (1.2 km, the home world) is
bigger than free flight's (540 m).

**Why.** The playtest feedback sheet asked to rename Tarn to Earth and drop
the made-up worlds ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md) section 5),
and the person chose the whole real Solar System over renaming the home
world alone ([IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) section 1,
decision 2). Keeping Earth and the Moon on the old numbers meant nothing had
to be measured again. Mars needed a flight between planets, planned on the
map's prediction first, to time it: the moon autopilot's way (wait for the
angle, burn until the path meets the target) easily misses a small sphere of
influence that far off. At the warps a player would use, Mars is about a
minute and a half of real time (worked out from its legs, in the comment
above `GOAL_TIMES`; no person has flown it), so it still fits a run-through
(entry 33).

**Consequence.** Entries 1 to 48 still say Tarn, Nib and Corra where they
were written: read Earth, the Moon, and a moon that is gone.

**To reverse.** Not one line. The old table is
`git show ac8bcc3^:game/sim/system_gen.py`. Going back also means `GOALS`
(`land_mars` back to `land_corra`) with
`GOAL_TIMES["land_corra"] = (3300.0, 2400.0, 1800.0)`, the world lines in
`strings.AWAKEN` and `strings.GOAL_NAMES`, and the tests that name worlds
(`tests/test_sim_system.py` first).

## 51. Frost Morning's flight is a cold joint test in five steps

**Decision.** The cold soak (Frost Morning's first flight) is the Cold
Booster Joint Test. The Sample Kettle carries a pressurised test joint (the
canister), and the flight is taught a step at a time, as Round Before Tea's
are (entry 46): five objectives, each with its own call-out
(`Objective.callout`), in `game/content/story/stories/frost_morning.py`.

1. `light`: Space lifts off (`radio_light_stall` after `STALL_S`, 13 s, on
   the pad).
2. `above_air`: up past the top of Earth's air, 140 m, with the canister.
3. `soak`: `SOAK_S` (3 s) of sim time in all above the air, a new objective
   kind (`quests.py`). Its radio line, `radio_pressure_pulse`, is Gauge's
   pressure pulse: hot gas blows past the stiffened seal.
4. `chute`: C (`radio_chute_stall` after `SOAK_CHUTE_STALL_S`, 5 s).
5. `home`: down within `HOME_RADIUS_M` (200 m) of the pad, under
   `HOME_MAX_TOUCHDOWN` (6 m/s), with the canister.

`above_air` and `soak` wait on the world alone (`steps.NO_KEY_KINDS`): their
plates never show a key. With the tank dry, the landing plate asks for no
throttle (`steps.landing_key`). The seal is still earned only when the
canister comes home. The dawn launch has its own urgent chute line,
`radio_abort_chute`, instead of sharing the cold soak's polite
`radio_chute_open`. No new keys. All the numbers are in
`game/content/story/tuning.py`.

**Why.** The playtest ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)
sections 3.3 and 4.1): flying a seal up only to make it cold made no sense
when the meeting drops a seal in icy meltwater anyway, the prompt was one
line, and nothing said where the air ends or why the tank is a tenth full.
A pressurised joint in the cold above the air proves what the table cannot.
3 s: the Kettle flown straight up spends 8.5 s above the air (out at 4.2 s,
top at 197 m at 8.4 s, back in at 12.6 s), so the soak ticks just before
the top and its radio line ends before the canopy opens. Gauge's "please"
over a crew pod hanging under its canopy broke the tension of the abort.

**To reverse.** In `frost_morning.py`, the `cold_soak` quest back to its
three objectives without call-outs (`above_air`, `chute`, `home`) and
without the `radio_light_stall`, `radio_pressure_pulse` and
`radio_chute_stall` triggers; the dawn launch's `objective:chute` trigger
back to `radio_chute_open`. The `soak` kind can stay: it costs the other
stories nothing.

## 52. Sconce opens the meeting; Tallow is always heard

**Decision.** Frost Morning's meeting opens with Director Sconce putting
the chart of damaged flights on the table himself, before the first choice:
flight 4 was scorched on a warm morning, so it isn't the cold.
`MeetingRule.opener = "chart_damaged"` replaces `MeetingRule.trap`, which
was a choice that cost the player a point. The opener never raises the
score. The player answers in any order: Gauge's chart of all twelve flights
(4 to `heard`), the scorched seal in meltwater (4, offered only when the
test came home) and Tallow (1). The launch is held at 8, so only on a path
that showed the seal and the full chart. Every such path hears Tallow's "it
worked last time" (`MeetingRule.must_hear = ("ask_tallow",)`): asked, or
speaking up by himself (`tallow_speaks_up`) before Sconce decides. Without
the seal, once the chart and Tallow are heard, the kettle boils
(`kettle_boils`) and Sconce says what he was missing.
`game/content/story/lint_meeting.py` plays every path and proves both rules.

This amends entry 44. In play the kettle now boils for a meeting without the
seal. The out knot entry 44 added stays (`out_knot="kettle_boils"`), but it
runs only for a clock already out, and the cold soak's own clock-out goes to
`too_late` first (entry 48).

**Why.** The playtest ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md) section
4.1, Beat 3): the charts arrived unannounced and could not be looked at
first, so picking the damaged-only chart punished curiosity. In the story it
is the director who leans on that chart, and the player who answers it. And
the two winning items ended the scene at once, skipping Tallow's best line.

**To reverse.** `opener=None, must_hear=()` on the `MeetingRule` in
`frost_morning.py`, and the meeting knot back to offering `chart_damaged` as
a choice (`git show 8863b65^:game/content/story/scripts/frost_morning.story`).
The old `trap` field would need putting back in `MeetingRule`
(`game/content/story/model.py`) and `lint_meeting.py`.

## 53. Frost Morning is told for a new player, and may name Earth and Europa

**Decision.** `frost_morning.story` is rewritten for someone who has read no
design document. The shop opens on the Long Lantern, the rocket the story
picker shows (`story_stage.PLACES[("frost_morning", "shop")]`). It says who
is aboard (Captain Votive, Ember and Moss) and why (to wake Europa at dawn),
and says plainly how a booster joint and its rubber seal work. The seal
diagram is put away once explained (`@demo off`), and the scene cuts to the
Sample Kettle on the test pad (`@backdrop test_pad night`) for the joint
test. Both the backdrop and `@demo off` came with Stage 3. Tallow greets the
player as someone he knows from Round Before Tea. The meeting introduces
Director Sconce; the launch scene puts the player on the abort switch;
Europa lights up in the held ending (it was Corra); Tallow's "Thank you for
playing" before the dedication is gone. The credits dedication under its
`# DRAFT` comment is unchanged, word for word. In `text.py` there is no
"Tarn", Red Dust's rescue line counts four (Rhee's "Still four"), and the
evidence lines and `DEMO_CAPTIONS` fit their panels at every size. DAWN IN
02:30 is final (`tuning.CLOCK_S["frost_morning"]`).

The line we hold changes, by the person's decision: Frost Morning may name
the worlds it flies, Earth and Europa. It still names no real people,
places, missions, dates, agencies or vehicles (AGENTS.md rule 13). No term
in the lint's `BANNED_TERMS` may match a world in `ALLOWED_WORLDS` (Earth,
Europa, Mars, Moon, Jupiter; `game/content/story/lint.py`), and
`tests/test_story_lint_words.py` checks it.

**Why.** The playtest ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)
sections 3.3 and 4.1): the stubby Kettle stood on screen while the narrator
spoke of the Long Lantern, nobody said three crew were at risk, the seal was
explained in shorthand, the escape tower was handed to an apprentice with no
setup, "Corra lights up" meant nothing to a new player, and a fourth-wall
joke came one line before a memorial. Naming the worlds followed entry 50:
once the sky is the real Solar System, a made-up home world would stand out.

**Consequence.** Measured for Stage 7's pull request: the shop reads in
45.9 s and the meeting in 67.6 s, over their budgets of 40 s and 60 s
(`tuning.BEAT_BUDGET_S`) but inside the lint's slack (`BUDGET_SLACK`,
1.25). The story smoke's Held run took 3:34 and the Pulled run 3:48. The
dedication still needs a person to approve its wording before it ships.

**To reverse.** The script before the rewrite is
`git show 29c431c^:game/content/story/scripts/frost_morning.story` (it still
says Corra). Stage 3's part is the shop's look in `story_stage.PLACES`:
`Look("cold_soak", zoom=2.6, ...)` brings the Kettle back to the opening.
The naming rule cannot go back by itself: `BANNED_TERMS` applies to every
script, and Red Dust and the tutorial name Earth too, so keeping Earth out
of Frost Morning alone would need a ban list for one story.

## 54. Landing guidance: a beacon, the zone, a touchdown mark and a purple guide

**Decision.** While a story flight's step in hand is a `land_near` with a
site, the story overlay draws four marks over the world
(`Overlay._landing_guide`, `game/scenes/story_overlay.py`):

- a beacon: a tall dashed mast rising from the exact site, with a diamond
  head, at least `BEACON_MIN_PX` (24 logical pixels) tall so it shows from
  orbit, never more than `BEACON_MAX_BODY_SHARE` (0.28) of the world's
  radius;
- the landing zone: the ground arc of plus or minus the step's radius in
  purple, with paper [ ] posts at its ends, once it is at least
  `ZONE_MIN_HALF_PX` (3 logical pixels) each side;
- the touchdown mark: an X where the predicted path meets the ground
  (`World.predict`), purple outside the zone, paper with a purple diamond
  round it inside;
- a dashed purple descent guide from low orbit down into the site, peeling
  off `GUIDE_LEAD_DEG` (55 degrees) upstream, hidden once low over the strip
  (`GUIDE_MIN_ALT_M`, 20 m).

The site's plate and its edge tag add the ground distance ("The base ·
1.4 km", in metres under a kilometre). None of it goes below
`GUIDE_STRIP_CLEAR`, the bottom strip. The purple is a new theme role,
`guide_line` (188, 136, 246), in `game/theme.py`. Red Dust's descent gets it
for Mars Base (`BASE_RADIUS_M`, 100 m); so does Frost Morning's joint test
for its landing at the pad (200 m, entry 51).

**Why.** The playtest ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)
sections 1 and 3.4): the base was very hard to find from orbit, "burn when
we're just ahead" was too vague, and the playtester asked whether a purple
line would help. The marks show where to come down and where the path will
land; they do not fly the rocket. The player still chooses when to burn and
when to cut the engine.

**To reverse.** Take out the `self._landing_guide(pen)` call in
`Overlay.draw`. For the plate without the distance, `_site_callout` labels
the site with `text.SITE_NAMES` alone instead of `_site_distance_label`. The
`guide_line` role can stay.

## 55. The seal diagrams carry a heading and captions

**Decision.** Each seal diagram on the evidence board (`seal_squeeze`,
`seal_cup`, `seal_stiff`) has a stencilled heading, BOOSTER JOINT SEAL
(`text.DEMO_HEADING`), when no parts list sits above it, and a short caption
under each numbered panel (`text.DEMO_CAPTIONS`): "Joint ring", "Squeezed",
"Pops back" in the shop; "Squeezed", "Ice water", "Stays flat" in the
meeting. The captions are in `ink_soft`, on the grid. `game/ui/evidence.py`
keeps fallback words (`DEFAULT_DEMO_HEADING`, `DEFAULT_DEMO_CAPTIONS`) for
a `text.py` without them; its panels give up a caption row (`DEMO_CAP_H`).

**Why.** The playtest ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)
section 4.1): the three panels had no title or labels, a circle between two
bars that looked abstract until someone explained it.

**To reverse.** Give every demo `("", "", "")` in `text.DEMO_CAPTIONS` (the
panels take the full height again), and drop the heading branch
(`elif demo in DEMO_PANELS`) in `draw_board` with the `DEMO_HEAD_H` term in
`board_rect`, both in `game/ui/evidence.py`.

## 56. One table of controls: every key is an action

**Decision.** Every key the scenes read goes through one table of input
actions, the package `game/input/`. An action is a named thing the player
does (`stage`, `steer_left`, `map`, `card_again`, `story_retry`). Each
belongs to one context (`flight`, `flight_card`, `story_hint`, `story_end`,
`workshop`, `menu`, `picker`, `story`, `controls`; `game/input/actions.py`).
A card's context is asked before the flight's, so one key can mean one thing
on a card and another in flight. Scenes ask
`Bindings.pressed(event, context)` and `Bindings.held(action)` instead of
naming keys; the run's table is `app.session.bindings` (rule 4).
`game/input/defaults.py` holds every action's default keys (read from the
code they replaced) and default pad inputs, the App's reserved inputs, and
`CAP_ACTIONS`, which says which action each key cap the player reads stands
for. Esc, F3 and F12 stay the App's keys, never actions.

The hint lists keep their shape, `(keyboard cap, words)`, with today's caps
(`strings.HINTS_*`, `text.CALLOUTS`, ...); a scene swaps in the cap to draw
at draw time. Who may import what: `game/scenes`, tools and tests any of
`game/input`; `game/content` only `actions.py` (pure, no pygame); `game/ui`
never (keys reach `BuilderUI` as data, through `BuilderUI.set_keys`). The
old key tuples (`PILOT_KEYS`, `DEPLOY_CHUTE`, ... in `flight_controls.py`,
and the story director's) stay as aliases built from the table, because
tests and both smokes read them. `tools/controls_table.py --markdown` prints
the controls tables. No frozen signature changed, and nothing the player saw
changed.

**Why.** Controllers and a page that changes the controls (entries 57 and
59) both need one place that says what each key and button does. Asking
for actions keeps that place single: a rebind reaches every scene, hint and
sentence at once.

**To reverse.** Not sensibly: the scenes no longer name keys. One key
changes by its row in `game/input/defaults.py` (`KEYBOARD`).

## 57. PlayStation and Xbox pads; the last device used picks the pictures

**Decision.** PlayStation (DualShock 4, DualSense) and Xbox pads work by USB
or Bluetooth, plugged in at any time (`game/input/pad.py`: `Pads`, read
from SDL's controller events only). A note says one is ready
(`strings.PAD_READY`, "{name} is ready."). Pulling out the last one hands
back to the keyboard with a note (`strings.PAD_GONE`); it does not pause.
`pad.family(name)` sorts a pad by its name into `playstation`, `xbox` or
`generic`, and a generic pad reads the Xbox table and pictures. PlayStation
and Xbox each have their own table of controls, saved separately. The
default layout is the plan's table
([IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), Stage 7.5), in SDL's
position names (`south` is Cross on PlayStation and A on Xbox; `defaults.PAD`).
The Home button is left alone.

The last device used wins, for the pictures only (`game/input/device.py`,
`Device`; scenes read `app.device`). A pad button, or a stick or trigger
pushed past `SWITCH_AXIS` (0.5, well above `DEAD_ZONE`, 0.18;
`game/input/tuning.py`), switches every hint to that pad's button pictures:
the flight's key strip, the call-outs, the cards, the workshop's labels, the
menu, dialogue's next-line cap, and the key words (entry 58). Any real key
press, mouse click or wheel switches straight back. Mouse movement and a
stick at rest never switch. Held input is read from both devices all the
time: `Bindings.held` reads `pygame.key.get_pressed()` and every pad on each
call.

Rules that come with it:

- A pad press is never posted as a keyboard or mouse event. The workshop's
  pad pointer (`game/scenes/build_pad.py`) hands its own events to
  `BuilderUI` without posting them, so the tracker never sees them.
- Esc and the pad's Options / Menu button both call `App.press_escape`, the
  one entry point for the two-press rule.
- A button or trigger held across a scene change, or as a card opens or
  closes, counts as not pressed until it is let go once (`Pads.latch`).
- The left stick steers by how far it leans, added to the keys' steer and
  clamped to -1..1; the sim takes `input_steer` as before. R2 and L2 (RT and
  LT) move the throttle by how hard they are pulled. A trigger counts as one
  press past `LAUNCH_TRIGGER` (0.9).
- The workshop's number keys stay keyboard-only: on a pad, the player points
  at a part.
- The button pictures are drawn in code, one ink on the cap
  (`game/ui/glyphs.py`): a cross, circle, square and triangle for
  PlayStation, the letters A, B, X and Y for Xbox, pills for the shoulders,
  triggers and middle buttons. No console maker's logo, colours or fonts
  (rule 9).

Left for later, in [handbook/tocome.md](handbook/tocome.md): rumble, the
DualSense light bar, the touchpad, a pause sheet, an Options page, and a
workshop cursor that moves one grid cell a press.

**Why.** The person asked for controllers. Following the last device means
the pictures are right the moment a player picks up a pad, with nothing to
set. A bumped mouse or a drifting stick must not make them flicker. Reading
held input from both keeps the smokes' stand-in for `get_pressed` working
and lets a player mix the two. A pad click posted as a mouse click would
flip the pictures back to the keyboard. Without the latch, pulling RT to
launch from the workshop would land in flight with the throttle already
held.

**Consequence.** No real controller has been tried: the tests and
`tools/pad_smoke.py` post synthetic controller events. A person with a
PlayStation pad and an Xbox pad should check the buttons, the pictures both
ways, unplugging, and a rebind kept after a restart.

**To reverse.** `config.CONTROLLER = False` (entry 60). To keep the pads
but always draw keyboard keys, have `App.device` return `"keyboard"`.

## 58. A key in a sentence is a key word

**Decision.** A sentence that names a key writes it as a key word,
`{key:ACTION}` (an action id, or `esc`). It is filled where the text is
shown, in the words of the device in use (`game/content/key_words.py`,
`fill`; the scenes' word function is in `game/scenes/key_text.py`):
`{key:stage} lights the engine.` reads "Space lights the engine.", "Cross
lights the engine." or "A lights the engine.". The words are
`strings.KEY_WORDS` for keys ("Space", "the full stop key"; a key not listed
is said as its cap) and `strings.PAD_WORDS` for each pad family. An action a
pad has no button for is said as its key "on the keyboard"
(`strings.KEY_WORD_ON_KEYBOARD`). Key words cover every key named in the
three `.story` scripts (and nothing else in them), the story hints and
objective labels in `text.py`, and the notes, toasts and rule hints in
`strings.py`. In a `str.format` template a key word is doubled,
`{{key:cut_engine}}`. A story line picks its words when it starts typing,
so a line on screen never changes length. Key caps (the first half of a
hint pair) stay plain keys in the strings, and a scene swaps in a picture
as it draws (entry 56): plates show pictures, sentences say words.

The story lint checks it (`game/content/story/lint_keys.py`, called from
`lint.py`). It fails on a key word for an unknown action, on a stray brace,
and on a key named bare where a key word belongs: Space, the full stop or
comma key, a lone capital letter ("C for the chute"), or a lone A before
"to" or "is". `paths.line_cost` measures a line filled with the keyboard
words, so the reading budgets do not drift.

**Why.** Lines named keys in plain words ("Space lights the engine", "R to
fly again"), which would be wrong on a pad and after a rebind. A picture in
the middle of running text would not read as a sentence. Filling once per
line keeps the typewriter steady.

**Consequence.** Two keyboard words changed a little: "the comma key" and
"the full stop key". New lines must be written with key words; the lint
refuses the old way.

**To reverse.** Write each key word back as its keyboard word
(`key_words.keyboard(text)` gives exactly that), and take the
`check_key_words(rep)` call out of `game/content/story/lint.py`.

## 59. The Controls page; changes are saved to `saves/controls.json`

**Decision.** A Controls page (`game/scenes/controls.py`, drawn by
`game/ui/controls.py`; `main.py --scene controls`) opens from a small
CONTROLS row on the lid, key `C`, above Quit. The lid reads `C` directly,
as it reads Esc. The page has three tabs, Keyboard, PlayStation and Xbox,
and opens on the tab of the device used last. Its rows are grouped Flight,
Cards, Workshop, Story and Menus; each is a key cap or button picture and a
line from `strings.ACTION_LABELS`.

To change a row, pick it and press Enter (or Cross / A). The row then waits
`CAPTURE_S` (5 s) for a key, or, on a pad tab, for any connected pad's
button. Only the tab's kind of input is taken. If another action in the same
context has that input, the two swap, with a note (`Bindings.rebind`), so a
clash is never saved. Refused with a note: the App's own inputs (Esc, F3,
F12, the pad's Options / Menu and Home; while a row waits, F3 and F12 come to
the page instead of the App) and keys a fixed row uses. Shown but fixed: the
Menus rows, the numbered rows (the sprue's parts, a story's choices, the
lid's kits) and the pad pointer's stick. Each tab ends with Reset to
defaults; the pad tabs also have Button pictures: Auto / PlayStation / Xbox
(`Bindings.pictures`), for a pad recognised wrongly. With no pad plugged in,
the pad tabs can be read and say "Plug in a controller to change these."
Esc, Backspace, or Circle / B goes back to the lid (`on_escape`).

Every change is saved at once to `saves/controls.json`
(`Session.save_controls`, through `SaveStore`):
`{"version": 1, "keyboard": {...}, "playstation": {...}, "xbox": {...},
"pictures": "auto"}`. The file holds only the rows that differ from the
defaults (`Bindings.to_dict`). It is read leniently (`Bindings.from_dict`):
an unknown or fixed action, an empty or bad row, or an App input is dropped
and its default kept, and a context whose rows clash keeps its defaults.
Scripted runs and `--fresh` keep it in memory (entry 19). A change shows at
once in every hint, call-out and key word, because every scene reads the
bindings as it draws.

**Why.** The person asked to see every control and change them. Saving only
the changed rows means a later build's new default reaches a player who
never changed that control. Reading leniently means a hand-edited or older
file never stops the game. The lid was already full at 1024x576, so
CONTROLS is a small row, like Quit; at 1024x576 the lid's title drops one
stencil size to make room.

**To reverse.** Take `"controls"` out of `SCENES` in `game/app.py`: the lid
shows the row only when the App has the scene (`MenuScene._controls_on`). A
`controls.json` already saved is still read at start
(`game/scenes/session.py`).

## 60. Controllers sit behind a switch, `CONTROLLER`

**Decision.** `config.CONTROLLER` (True) is the eighth feature switch. Off,
the game is the keyboard and mouse only: `Pads(enabled=False)` never calls
SDL's controller start (`pygame._sdl2.controller.init()`), the bindings get
no pad to read (`App._wire_pads`), and the last device is always the
keyboard, so no pad pictures, pad words or pad notes appear. The Controls
page stays, for the keyboard; its pad tabs can be read but not changed. On
or off, a scripted run never starts SDL's controller support, but with the
switch on it reads posted controller events, which is how the tests and
`tools/pad_smoke.py` drive the pads.

**Why.** An optional feature gets a switch (AGENTS.md section 9), and a
controller fault found at the jam can be turned off with one line. Measured
for Stage 7.5b's pull request (1270 tests): with `CONTROLLER = False` in a
scratch copy, the full suite passed and the smoke printed `SMOKE OK`. Stage
7.5c's pull request records no run with it off, and it has not been run with
the other seven switches off together.

**To reverse.** To drop the switch, delete `CONTROLLER` from
`game/config.py`. `App.__init__` reads it as
`getattr(config, "CONTROLLER", True)`, so the pads then start in every run
that is not scripted.

## 61. Red Dust's call says which key and when; the rock pays off in both endings

**Decision.** Stage 8 polished the Red Dust and Round Before Tea scripts.

- **Red Dust's lines name the keys and point at the landing marks**
  (entry 54). The `call` ends on the plan: "When the base is just ahead,
  {key:full_throttle} for full power" and "The purple line shows the way
  down. {key:cut_engine} when the touchdown mark reaches the base".
  `radio_deorbit`, as the low point first dips into the air: "Keep burning.
  {key:cut_engine} when the touchdown mark reaches the base." and "Then
  {key:parachute} for the chute. Thin air, and only 90 metres of it."
  `radio_chute_open` says the throttle brakes on the engine. Before, the
  call said only "Burn when we're just ahead", and the deorbit line said to
  cut the engine "when the line ends at the base".
- **Pip's rock is answered in both endings.** `ending_snug` jumps to a new
  knot, `snug_rock`, when `took_rock` is 1 ("Four Minutes came in out of
  the dust too. Snug as a rock."), as `ending_rescued` already did with
  `rescued_rock`. The rock still weighs nothing.
- **The tutorial says Earth, and why 140 and 240 matter.** A new morning
  line from Tallow: "Earth's air ends at 140 metres. Above it, nothing slows
  you." `radio_leaning`: "{key:cut_engine} when HIGH passes 240, well above
  the air." `radio_warp`: "Then {key:full_throttle}, until LOW passes 140."
  The crash line lost "again" to keep the morning inside its reading budget.
- **A tutorial radio line fits with every device's words.** The lint
  measures a line with the keyboard's words; a pad's can be longer
  ("Triangle" for Z, "D-pad down" for C). A new test in
  `tests/test_story_round_before_tea.py` fills each radio line with the
  keyboard, PlayStation and Xbox default words and holds every one to
  `RADIO_LINE_MAX_CHARS` (72). The old `radio_warp` measured 73 with
  "Triangle".
- `strings.KEY_WORDS` is unchanged: the keyboard still says "the full stop
  key" and "the comma key".

**Why.** The playtest ([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)
sections 4.2 and 4.3): "Burn when we're just ahead" did not say which key,
or where the base was; taking the rock went unremarked in the snug ending;
the tutorial never said why 140 m is special. Stage 7.5b's pull request
noted that `radio_warp` ran one character over with a PlayStation pad.
The call's advice was flown in the pure sim before it was written: full
power with the base 10 to 30 degrees ahead, then the cut as the mark
reaches the base, lands 8 to 56 m from the base; much earlier lands 150 to
330 m short (a hop over fixes it); with the base 5 degrees ahead it cannot
stop in time. The 5 kg cargo for the rock, which the plan offered as
optional, was left out: the climb's cargo is set by the story director
(`CREW_BOARDING` in `game/scenes/story_director.py`), outside the story's
files, and `quests.Flight` has no cargo field.

**Consequence.** Measured with `tools/story_smoke.py --no-shots`
(`STORY SMOKE OK`): `red_rescued` 2:40 (2:34 before), `red_snug` 1:12,
`tea_home` 1:41 (1:37 before), `tea_out` 1:23. The story lint is clean.
Nobody has flown the new advice by hand.

**To reverse.** The scripts before Stage 8 are
`git show 6c09b52:game/content/story/scripts/red_dust.story` and
`git show 6c09b52:game/content/story/scripts/round_before_tea.story`.
Without `snug_rock`, delete that knot and the `@if took_rock -> snug_rock`
line in `ending_snug`. The new test is
`test_every_radio_line_fits_the_strip_with_every_devices_words`.

---

## 62. Frost Morning's dedication is approved word for word; Pip's rock adds 5 kg on the climb home

**Decision.** On 2026-11-29 the person reviewed and approved the three-line
Challenger dedication in the `credits` knot of
`game/content/story/scripts/frost_morning.story` unchanged, word for word, and
asked to add 5 kg of cargo for Pip's Mars rock in *Red Dust*:

- `frost_morning.story` (`credits`): the marker above the three `NARRATOR:`
  lines is now `# DEDICATION: wording approved by a person (2026-11-29); never
  change without a person`. The three lines themselves are untouched.
- `game/content/story/lint.py`: `DEDICATION_MARKS` accepts `# DEDICATION` as
  well as `# DRAFT` in `story.dedication` (`credits` for *Frost Morning*),
  exempting only the contiguous block beneath it and keeping `BANNED_TERMS` and
  `BANNED_DATES` enforced everywhere else.
- `game/content/story/tuning.py` and `game/scenes/story_director.py`:
  `ROCK_MASS_KG = 5.0` is added to the three crew's 240 kg on *Red Dust*'s
  `up` flight whenever `took_rock` is 1 (`EXTRA_CARGO_KG`, applied in
  `StoryDirector._begin_attempt` on both entry and `R`).
- *Frost Morning*'s `meeting` backdrop stays outdoors on the pad for now (the
  person chose to leave it as is).

**Why.** The dedication needed a human's explicit approval before shipping
([STORY.md](STORY.md), entry 53), and giving *Four Minutes* a real 5 kg mass
makes the boarding choice physical in the simulation without upsetting the
Second Wind's ascent margin (`CLIMB_FUEL = 0.7`).

**To reverse.** Change `# DEDICATION` back to `# DRAFT` in
`frost_morning.story`, or remove `EXTRA_CARGO_KG` in
`game/scenes/story_director.py` (and `ROCK_MASS_KG` in
`game/content/story/tuning.py`).

---

## 63. Failure can be serious, handled gently: three endings lose a crew

**Decision.** On 2026-11-30 the person chose to let a story's failure be
serious. Three endings now lose a crew:

| Story | Ending (id, title) | Reached by |
|---|---|---|
| Frost Morning | `lost`, *Remembered* | the dawn launch's second missed abort: `on_fail=(("missed", 2, "ending_lost"),)` (the first still rewinds ten seconds) |
| Red Dust | `silence`, *Still Calling* | a crash on the climb home: `on_fail=(("crashed", 1, "ending_silence"),)` (a tip that only knocks the engine off still retries) |
| Warm Ground | `ash`, *A Light Left On* | a crash, or the engine knocked off, on the climb: `on_fail=(("crashed", 1, "ending_ash"), ("part_lost", 1, "ending_ash"))` |

They are handled gently, and the rest of the game's tone is unchanged:

- **Never shown.** Only a routed failure reaches one (`Beat.on_fail`,
  `flow.fail` counting each beat's failures by reason in
  `StoryState.failures`, saved with the run). On a routed failure the story
  director shows no hint card and offers no retry, clears the radio's lines
  (the radio knot still runs, so its `@add` counts), drops time warp to 1x,
  latches input and leaves the flight after `ROUTED_HOLD_S`, 0.3 s
  (`game/scenes/story_director.py`): under the half second between a missed
  abort and the break-up, so the loss is never seen. A test pins that no
  plain `next`, branch or clock-out reaches a lost ending
  (`test_a_lost_ending_is_only_ever_a_routed_failure`).
- **Told afterwards**, in a scene: quietly, with no detail of what happened,
  no blame on the player, and one small thing left behind (Ember's spare tag
  or Moss's bean seeds; Pip's rock, samples or Juno's engine; the camp
  mast's light). Nobody dies on screen still holds.
- **Drift Toward Stillness.** `Story.lost_endings` names them; `game/music.py`
  plays the failure track from that ending to the end of the run (the
  credits and the card).
- **Approved by the person on 2026-11-30.** Every knot of a lost ending
  carries `# LOST ENDING: wording approved by a person (2026-11-30); never
  change without one`, and so do their
  `ENDING_TITLES` and `ENDING_LINES` entries in `game/content/story/text.py`.
  Frost Morning's is the nearest the game comes to the real event, so it
  falls under the line in [STORY.md](STORY.md) and entry 53 like the
  dedication.
- The tutorial has none. A lost ending is listed last in `Story.endings` and
  never stamps NEW BEST (only the first ending does).

**Why.** The person's choice: a story where nothing can go badly wrong
asks nothing of the player, and Frost Morning's lesson is the cost of
hurrying. Cutting away and telling it afterwards keeps the cozy promise
(failure on screen is a puff of smoke) while letting the stakes be real.
The engine supports it as an opt-in: with `on_fail` empty a story behaves as
before.

**Consequence.** Frost Morning's first missed abort now says plainly that
it is the last chance (`radio_abort_missed`, and its own hint card in
`text.QUEST_FAIL_HINTS["dawn_launch"]["missed"]`); `radio_abort_hint` was
removed, and `text.FAIL_HINT_AGAIN` and `tuning.HINT_AFTER_MISSES` can no
longer be reached there. Red Dust's climb is final, so its fills were made
to matter (entry 64). The story smoke runs `frost_lost`, `frost_lost_moss`,
`red_silence` and `io_ash`. Nobody has played one.

**To reverse.** Empty `Beat.on_fail` on `dawn_launch` (Frost Morning) and on
`up` (Red Dust and Warm Ground): the failures are retried as before. Then
remove `ending_lost`, `ending_silence` and `ending_ash` from `BEATS`,
`Story.endings` and `Story.lost_endings`, delete their knots and their
`text.py` entries, drop the four smoke runs, and restore Frost Morning's
plainer second-miss hint (`radio_abort_hint`; `git show f9b275f:game/content/story/scripts/frost_morning.story`).

## 64. Routes instead of length: the five-minute cap is kept

**Decision.** The stories grew on 2026-11-30 by more ways through, not by
longer runs. `RUN_TIME_MAX_S` stays 300 s, and every route through a
story's beats, played the intended way, must fit in it by its reading
budgets (`BEAT_BUDGET_S`). The new routes:

- **Frost Morning**: a word of luck to Ember or Moss (`crew_friend`, which
  every later scene reads), then a fork: the joint test, or the records room
  for Tallow's memo (entry 66).
- **Red Dust**: a soft landing more than 100 m from the base ends the
  descent (`Beat.on_off_target`, the new flow outcome `"off_target"`) and
  offers a hop (a short flight from where the lander stands,
  `Start(where="last")`) or a walk (`@spend 45` twice); the storm catching
  them is a new ending, *A Week Apart*. At boarding a cargo choice (Juno's
  engine, Pip's samples, the spare tank) rides on the climb as a
  `Flight.loadouts` entry; the climb's fill went from 0.7 to 0.4
  (`CLIMB_FUEL`) and the descent's from 1.0 to 0.75 (`DESCENT_FUEL`) so the
  cargo matters.
- **Round Before Tea**: Gauge's dare, once more round Earth (a `lap`
  objective) for a new best ending, *Twice Round*. Declined, the lesson is
  exactly as before.
- **Warm Ground**, the new story (entry 67): two choices at the camp that
  spend the clock and set the climb's fill and cargo.

The engine pieces, all opt-in (a story that uses none behaves as before):
`Beat.on_fail` and `Beat.on_off_target` (with `Beat.targets()`), `flow.fail`,
`flow.route` and `flow.advance(state, outcome, reason=None)`;
`Start(..., where="last")` and `StoryState.rest`; `@spend SECONDS` and the
built-in condition `clock_out`; `Loadout`, `Flight.crew` and
`Flight.steering`; the `lap` objective; `MeetingRule` alternatives
(`("stiff_seal", "memo")`); `Story.lost_endings`. The lint checks them in a
new module, `game/content/story/lint_beats.py`.

**Why.** Entry 33's rule is the jam's ("each runthrough ... at most like
4-5 minutes"), and judges play many entries. Replay value and choices that
matter can grow without breaking it.

**Consequence.** The longest routes by budget: Red Dust's far landing and
hop, and its lost ending, exactly 300 s; Frost Morning's lost ending 298 s;
Warm Ground 245 s; the dare 215 s. `tests/test_story_stories.py` walks
every route with `Beat.targets()`. The scripted intended runs grew:
`frost_held` 3:34 to 4:00, `red_rescued` 2:40 to 2:55, `tea_home` 1:41 to
1:53 (the full table is in [STORY.md](STORY.md#measured-run-times)).
Frost Morning's shop reads 68.5 s of its 70 s lint limit, so it has no room
for more lines. Nobody has flown the hop, the heavy climb or the dare by
hand.

**To reverse.** Per route: remove the branch or `on_off_target` from the
beat, the new beats and knots, their budgets and their smoke runs. For Red
Dust's fills, set `CLIMB_FUEL` back to 0.7, drop `loadouts` from `up` and
`fuel=T.DESCENT_FUEL` from `down`. The engine pieces can stay: unused, they
change nothing.

## 65. The story smoke's runs live in `tools/story_runs/`, one module per story

**Decision.** The scripted runs of `tools/story_smoke.py` moved out of the
tool into a package, `tools/story_runs/`: one module per story, named for
its id (`frost_morning.py`, `red_dust.py`, `io_eruption.py`,
`round_before_tea.py`), each exporting `RUNS` (run name to a `spec.Run`:
the choices, what goes wrong on purpose, the ending it must reach, whether
it is timed), `CHOICES` (choice preferences) and `FLYING` (quest id to the
scripted pilot). The smoke finds the modules by itself, in
`stories.STORY_ORDER`; the generic `Player` in the tool does the rest
(reading at a new player's pace, forcing the clock out, crashing on purpose,
answering a hint card, landing off target on purpose, checking the ending
and the time). `--only NAME` still plays one run.

**Why.** Four writers were adding routes to four stories at once; one file
of runs would have been a merge fight. A new story adds its own module and
nothing else.

**Consequence.** 26 runs (from 7), every ending of every story reached.
Each writer measured their own story's runs; the whole smoke was not timed
in one go (about 8 to 15 minutes is the estimate). The smoke's crash on
purpose calls the sim's private `World._crash` (in the tool only).

**To reverse.** Fold the modules' `RUNS`, `CHOICES` and `FLYING` back into
`tools/story_smoke.py` and delete `tools/story_runs/`.

## 66. Frost Morning's records room and memo; Ember and Moss speak

**Decision.** Frost Morning gained a second way to the proof, and its crew
gained voices.

- **The memo** (evidence id `memo`, `Story.evidence["memo"] =
  "scene:records"`): Tallow's memo from last winter ("The seals don't like
  the cold. Please, no frosty launches."), initialled "Read: D.S." by
  Sconce. Found in the new `records` scene instead of flying the joint test:
  the search spends 30 s of the dawn clock (`@spend 30`, about what the test
  costs a new pilot). At the meeting it counts as the seal does
  (`MeetingRule.must_show=(("stiff_seal", "memo"), "chart_all")`); Sconce:
  "I initialled this. I don't remember reading it." Drawn as a slip of paper
  on the evidence board (`game/ui/evidence.py` `PAPERS`, `draw_memo`); its
  words are `text.MEMO_*`.
- **Ember** (navigator, first flight; a small new jar with a paper
  first-flight tag, a quick bright yellow flame) and **Moss** (flight
  engineer, last flight; a wide old mended preserving jar, a low amber
  flame) are speaking cast, listed after the first five so the part numbers
  keep (06 and 07). The player wishes one luck in the shop, and that one
  speaks again on the pad and in every ending.

**Why.** "Show the warning that was already given" is one of the real
lessons (engineers had written it down), and it gives a player who cannot
fly the test well a way to win the meeting. A named friend aboard makes the
launch matter, and makes the lost ending (entry 63) land gently, through a
small thing left behind rather than any detail.

**Consequence.** The records route always holds the launch unless the clock
is already out: the memo is a sure find, so `@if clock_out -> END` is only a
guard. The records backdrop is the Long Lantern on the pad at night, not a
room (a records-room look would suit it better). Nobody has heard the two
new voices.

**To reverse.** Remove the shop's `branch` and the `records` beat, the
`fork`, `search` and `records` knots, `memo` from `Story.evidence` and the
meeting's alternatives (back to `("stiff_seal", "chart_all")`), and the
luck menu with its knots; Ember and Moss can stay in `CAST` silent.

## 67. A fourth story, Warm Ground; the picker packs to names only at 1024x576

**Decision.** A fourth story, *Warm Ground* (`io_eruption`), is kit 3 on the
story picker: a rescue from Saffron Camp on Io before a volcano wakes,
ERUPTION IN 03:00, two flights (down to the camp, up with three aboard), two
choices that spend the clock and set the climb, four endings (one lost).
To fit four kits and the lid's new Music row, the side panel's packing
(`game/ui/menu_layout.py` `FITS`) gained a step of two lines of small print
a card, and two last resorts that show only each card's key, note and name
(`NAMES_ONLY`); the chosen kit's small print then goes on a sticker under the
box's clock decal (`MenuUI.sticker`). At 1024x576 the lid itself uses it.

Pieces it needed elsewhere, each opt-in:

- the box art of a story whose last flight starts landed on another world
  stands the rocket there (`game/scenes/menu.py` `_away_site`; `BoxArt` gained
  `site` and `base`);
- the camp's domes are drawn in story flights at the story's sites
  (`story_director.BASE_SITES`, `flight_view.draw_site_base`); free flight
  is unchanged;
- "near:<site>" uses distances per world (`tuning.NEAR_BY_WORLD["io"]`: 80 m
  and 60 m), since Red Dust's 600 m would fire at once on a world 942 m
  round;
- the lost ending's orbit is empty (`story_stage.EMPTY_AT` gained
  `("io_eruption", "io_orbit", "night")`).

**Why.** A short, different rescue on a real moon, with the clock literal
(a volcano) and the choices about what to save. Names only is the last
resort, so a roomy window keeps the full design.

**Consequence.** The tutorial plus three stories, with full records and a
Start over row, fit at all four sizes; a fifth kit would not fit at
1024x576. At 1024x576 the free-flight card's line ("Straight onto the pad")
is shown nowhere. `strings.MENU_STORY_LINE` no longer counts the stories.
Warm Ground has no music of its own yet (it plays the background track).
Nobody has flown it by hand.

**To reverse.** Remove `io_eruption` from `_MODULES` in
`game/content/story/stories/__init__.py` (the picker numbers the rest
itself), with its module, script, `text.py` and `tuning.py` entries and
`tools/story_runs/io_eruption.py`. The packing steps can stay: a panel that
fits never reaches them; or delete the last three rows of `FITS`.

## 68. A mission at another world starts it awake

**Decision.** `MissionStart` gained optional fields (`body`, `altitude`,
`site_angle`, `burn_throttle`, `awake`), defaulting to the old behaviour. A
mission with `awake=True` and a `body` sets that world awake
(`visual.awaken = 1`) in the world `mission_world` builds. Only `io_lander`
(Warm Ground's Tinderbox, starting in a 40 m orbit of Io) sets it.

**Why.** With `config.HOOK_AWAKEN` on, the Solar System's other worlds start
asleep (grey). A story set on Io must show it as it is from the first
frame: the story's stage, its flights and the picker's box art. Story
flights fly in a sandbox with a copy of the awake list, so nothing leaks into
free flight's.

**To reverse.** Drop `awake=True` from `MISSION_STARTS["io_lander"]` (Io
then starts grey with the hook on), or remove the field and the two lines in
`mission_world` that read it.

## 69. Warm Ground's climb is taught one plate at a time; after two misses, Hale can fly it

**Decision.** The climb from Io (quest `io_up`) is taught the tutorial's
way (entry 46), in two burns, one plate at a time. Its five steps (`CLIMB`
in `game/content/story/stories/io_eruption.py`):

1. *Lift off gently*: W until it ticks.
2. *W to 25%*: the pilot's throttle stops there (`Flight.max_throttle`,
   `tuning.IO_CLIMB_MAX_THROTTLE`, kept by `flight_controls.throttle_cap`),
   and Z and Space give 25% too. The step is a new objective kind,
   `"throttle"` (`Objective.throttle`).
3. *Lean over a little*: A or D, 10 degrees (`tuning.IO_LEAN_DEG`). Either
   side reaches orbit.
4. *Engine off at HIGH 40 m*: "Wait for HIGH 40", then X. A small world has
   its own engine-off HIGH (`tuning.ENGINE_OFF_HIGH_BY_WORLD`); Earth keeps
   the air plus 100 m (240 m).
5. *Burn sideways up top*: "Coasting to the top", then "W  Burn sideways"
   just before the top (Io's own lead, `tuning.TOP_KEY_BY_WORLD`), until the
   orbit ticks. Hale's nudge to burn comes in time to act on.

What a first pilot cannot also be asked to do happens by itself
(`game/scenes/story_climb.py`, the director's `climb`), on the quests its
tables name:

- As the X ticks, the steering help turns to PROGRADE
  (`PROGRADE_AFTER_CUT`), so the burn at the top goes sideways. On HOLD it
  pointed as steeply as the climb had and threw the lander out of Io's pull.
- While that burn is in hand, the nose is never let below level
  (`LEVEL_AT_TOP`; the help still reads PROGRADE), so a burn begun a moment
  past the top still goes sideways instead of following the path down.
- Falling back past the top with no thrust, short of orbit, the help turns
  to UP (`FALL_GUARD_S`): the lander comes down on its legs, a retry, never
  nose first. A crash on this climb is the lost ending (entry 63). The
  engine knocked off on the climb is a retry with a hint card, not the lost
  ending that entry 63's table names: the `up` beat's `on_fail` names only
  `crashed`.
- A dry tank short of orbit after the cut ends the attempt at once, a retry
  (`DRY_REASON`), instead of minutes skimming along Io with nothing to
  press. Its card has its own words, the quest's `"dry:<step in hand>"` hint
  (`DRY_HINT`, `"dry:orbit"`): a late X spends the tank on the way up, so it
  asks for both, X right at HIGH 40 and W as its plate shows. As the card
  comes in the air, the help turns to UP at once (no fall guard runs behind
  a card), so the lander comes down on its legs behind it.
- The engine stops the moment the orbit ticks (`ENGINE_STOPS_IN_ORBIT`), and
  faster time stops itself near the top (`story_director.WARP_TO_HIGH_POINT`
  gained `io_up`).

Hale's radio walks the climb through, a line a step. The hint cards name
the real mistake for the step in hand (`text.QUEST_FAIL_HINTS["io_up"]`,
keyed `reason:step`), and a missed burn at the top that tips the lander has
its own (`part_lost:orbit`).

After two failed climbs (`tuning.IO_HAND_OVER_AFTER`, counted by
`StoryState.failures_on`) the hint card shows a third key beside "Fly it
again": "Let Hale fly it" (`text.HAND_OVER_LABELS`), on the existing
`story_skip` action (G, or Square / X on a pad; its Controls page line is
now "Hint card: skip, or crew flies"). Taken, the director flies
`Flight.hand_over` (`CREW_CLIMB`): the same lander from the same place, a
watched flight with the pilot's keys quiet, the crew's gravity-turn
autopilot lifting off after a 3 s countdown, ERUPTION IN still on the clock
decal. If the clock runs out meanwhile, Fenn and Hale have their own lines
(`radio_erupts_below_crew`), which ask nothing of the pilot. The story goes
on as if the pilot had flown it: with the case aboard, it is still Every
Tremble.

**Why.** The person failed this climb five times, falling back or drifting
off. In the interview of 2026-11-30 they chose to have it taught properly,
the tutorial's way (W capped at 25%, X at HIGH 40, the steering help turning
by itself, W at the top), with a way out after two misses. The radio's old
advice (lean over early, one soft, steady burn) cannot work on Io: with the
crew aboard the lander's thrust to weight is 18.9 at full power (17 with the
case), and a full tank is more than Io's escape speed, so one steady burn
either falls back or leaves Io's pull. The tutorial's two burns work; the
parts that need a practised hand (turning the nose at the top, stopping the
engine in orbit) happen by themselves.

**Consequence.** Measured on 2026-12-01 through the real story flight (the
scene, the director, the flight controls, the tracker and the plates; keys
posted, no drawing; seed 7), on the climb's four loadouts (a full tank; the
case; through the ash; through the ash with the case):

- 36 scripted pilots who follow the plates (acting 0.3 to 1.0 s after a
  plate shows, letting go of a key 0.1 to 0.6 s late, A or D, W or Z at the
  top) reached orbit 144 times in 144, with at least 33% of the fuel left on
  a full tank, 13% through the ash and 2.6% through the ash with the case:
  that climb is tight.
- 36 more who also let go of W at about 17% and press it again: 132 in 144.
  The other 12, the slowest, cut the engine late (HIGH 224 to 253) and ran
  the tightest tank dry short of orbit: a retry, with the dry card at once,
  in the air.
- Six who wait at the top for Hale's nudge and act on it, W or Z: 24 in 24.
- Nobody crashed. Before the UP guard, a pilot who never burned at the top
  came down nose first. A dry card high up (an X at HIGH about 300) now
  brings the lander down on its legs behind it: it lands hard and can tip
  as it settles, but it is never wrecked and no crash is counted. An X
  about 2 s after HIGH 40 still leaves Io's pull: at 25% that is how long
  HIGH takes from 40 m to the edge of it.
- "Let Hale fly it" reached orbit on all four loadouts, about 13 s after G,
  with 15 to 43% of the starting fuel left.

The `up` beat's budget went from 45 s to 60 s, so Warm Ground's routes sum
to at most 260 s (entry 64). The story smoke gained `io_hale` (two misses,
then Hale): 2:56, measured on 2026-12-01. The lint now runs `steps.check_quest` on
every quest (the cap, the throttle step and the crew's flight included). R
in flight starts the climb again without counting a miss, so it does not
bring the offer closer. The HUD's throttle gauge draws no mark at the cap,
and its TWR still reads full power. Nobody has flown the taught climb by
hand.

**To reverse.** Give `UP` in `stories/io_eruption.py` back its two
objectives and its triggers, without `max_throttle`, `hand_over` and
`hand_over_after`, and the story its old `radio_knots`; restore section 4
and the `aboard` knot of `io_eruption.story`, the `io_up` lines of
`OBJECTIVES`, `QUEST_TEACHES["io_up"]`, `QUEST_FAIL_HINTS["io_up"]` and
`SPEC_RADIO["io_eruption"]` (`tests/test_story_stories.py`) from git
(`git show 9b2100a:<path>`). Empty `story_climb.PROGRADE_AFTER_CUT` (the UP
guard and the dry tank's end go with it), `LEVEL_AT_TOP` and
`ENGINE_STOPS_IN_ORBIT`; drop `"io_up"` from
`story_director.WARP_TO_HIGH_POINT` and `"io"` from
`tuning.ENGINE_OFF_HIGH_BY_WORLD` and `TOP_KEY_BY_WORLD`; set the `up`
budget back to 45 s and remove the `io_hale` run. The engine pieces
(`Objective.throttle`, `Flight.max_throttle`, `Flight.hand_over`,
`StoryState.failures_on`) can stay: unused, they change nothing.

## 70. Marmalade next door: Warm Ground's volcano is drawn, and erupts on the clock

**Decision.** Marmalade, the volcano Fenn names, moves from 190 m away (a
point nothing drew) to 18 m past Saffron Camp (`tuning.IO_VENT_FROM_CAMP_M`),
counter-clockwise, the way the descent's orbit and the climb both go. Her
cone, 14 m wide and about 6 m tall, runs 11 to 25 m past the camp, 3 m
beyond its domes: in the camp scene's frame beside them.

- **Drawn only.** No ground and no collision: the sim never hears of her,
  so a climb cannot crash into her. She is pixel art like the rockets
  (`game/scenes/io_volcano.py`), three pictures, one per stage, from four
  new theme roles (`marmalade`, `marmalade_band`, `sulphur`, `lava`); the
  hot red joins them only while she erupts. A climb never starts on her: if
  the descent came to rest within 9 m of her vent along the ground
  (`eruption.on_her`: half her width, `io_volcano.CONE_M`, and
  `CONE_CLEAR_M`, 2 m), the climb starts at the camp. Both
  `story_director.landing_place` and `_kept_world` ask, so a resumed run
  does the same.
- **The clock drives her** (`game/scenes/eruption.py`, `stage_for`): asleep,
  with a lazy sulphur puff now and then; in the last minute her caldera
  glows, with harder puffs and embers; at 00:00 she erupts. A shock ring,
  lava bombs on slow arcs thrown away from the camp, a first blast (a tall
  jet that dies away by 9 s), then a column and a gold fountain dome, on and
  on. Never a mushroom cloud. The recipes are the `MARMALADE_*` tables in
  `game/render/particles.py`.
- **Felt in the descent** (`eruption_flight.LOUD_QUESTS`): a knock, a quake
  that keeps its size zoomed out (`ScreenFeel.quake`), a warm flash, the
  title MARMALADE / is awake and a synthesised rumble (a new one-shot,
  `"rumble"`). The flight holds 7 s before the cut, not 3.5 s
  (`tuning.OUT_HOLD_BY_STORY_S`). A lander in the air whose path dips under
  the low orbit then pulls up by itself through the hold, as Lark asks:
  `EruptionFlight.clock_out` gives the scene `eruption_flight.PullUp`, which
  holds the nose up and a steady 5 m/s climb, then, 10 m up, leans the way
  it was going round. So it does not come down in the hold. One too dry to
  climb clear gets the short 3.5 s hold (`OUT_HOLD_S`) instead; one standing
  on the ground stays put. The title is never under the story's panels:
  `HudPlaceMixin._place_title` (`game/ui/hud_place.py`, entry 40) takes the
  first of its three edge spots clear of everything; else the first clear
  of the HUD's own pieces and the panels the story overlay reserves (a
  marker may pass under it, and toasts step round it); else a spot slid
  along its edge past them; else the spot the panels cover least, then the
  HUD's pieces. If a panel runs into it later (a longer radio line), it is
  placed again, along its own edge first.
- **Quiet on the climb.** She erupts behind the pilot with no knock, shake,
  flash, title or first blast (its jet would hide the rocket), a quieter
  rumble, and her tag turns hot. Her plate hides once the climb lifts off.
- **On the stage.** The camp backdrop follows the story clock
  (`Backdrop.follow`). If it runs out in the camp's `erupts`, the backdrop
  shakes (only the world moves, never the dialogue strip) and she rumbles. A
  new place, `marmalade` (`@backdrop marmalade TIME`), is her gold dome from
  orbit with the lander held still beside it: `ending_lifted_data`,
  `ending_lifted` and `sheltered_air` use it. `ending_ash` keeps `io_orbit`
  at night, unchanged.
- **Her plate.** "MARMALADE" on a paper plate with a leader to her caldera
  in flight, or an edge tag pointing at her when she is off screen. The
  story picker's box art shows her cone, her puffs already rising, and her
  plate.

**Why.** Nothing drew the eruption, and the old vent was off screen in every
camp scene: the story's clock was a volcano nobody saw. In the interview of
2026-11-30, after failing the climb five times, the person asked for more
visuals of the eruption and chose big and dramatic: watch her wake, the
moment she goes (title, knock, flash, rumble, a longer hold in the descent),
fire-and-gold endings, and no shake during the climb itself. Not chosen: ash
on the plume route, and an inset of Lark's view from orbit.

**Consequence.** CPU per frame at 1600x900, measured on 2026-12-01
(`App.step`, after 10 warm-up frames, with a story smoke running alongside,
so a little noisy): the descent's 7 s hold after 00:00, median 4.60 ms (p95
5.25, max 6.01, about 2400 particles); the climb with her erupting, 3.98 ms;
the marmalade place, 2.81 ms; the camp at night, 2.95 ms; `ending_ash`, with
no volcano, 2.01 ms. Her eruption costs about 0.8 to 1.0 ms a frame (her
update, 0.45 ms median with 2579 particles, and three particle draw calls),
well inside the 8 ms budget. Her three pictures take about 50 ms to bake,
once, as a Warm Ground flight or camp scene opens (the menu bakes them when
it first shows Warm Ground's box art: one slow frame while idle on the lid).
The smoke's `io_sheltered` takes 1:12 (was 1:08), for the longer hold. In
the 7 s hold the gold dome is not yet whole (it needs about 8 s); it is seen
whole in the endings and at the camp. A low coasting lander can pass through
her haze, which is drawn over it. The rumble was checked by numbers only
(3.6 s, 96% of it below 400 Hz); nobody has seen her move or heard her.

The pull-up, measured on 2026-12-01 through the real App: 90 falling starts
in the descent (3 to 40 m up, sinking 1 to 6 m/s, sliding 0 or 4 m/s either
way), with 12% or 3% of a tank, never touched down, lost a part or crashed
in the hold; before it, 72 of them touched down, lost a part or tipped. Two
3% starts got the short hold and still stayed up. In a headless sweep, 2
starts in 45 with 2% of a tank, and 12 with 1%, cannot be saved: they set down inside the short hold,
softly and upright, with nothing lost. A descent's X on the mark rests
2.1 m short of the camp; an X 0.30 to 0.45 s early rests 14.5 to 23.8 m
past it, on her cone, and that climb starts at the camp. The title: before
the new order, the descent's MARMALADE card sat under the objectives or
the radio strip in 10 of 24 pictures; now in none, at all four sizes. At
1024x576 a radio line that grows can still cover it for one frame (the
overlay reserves its panels a frame late) before it steps along its edge.
In free flight the title is where it was.

**To reverse.** Set `IO_VENT_FROM_CAMP_M` back to 190 (she moves off
screen), or take `"io_eruption"` out of `eruption.VOLCANO_SITES` (no volcano
anywhere: the flights, the backdrops and the box art all ask
`eruption.Marmalade.for_story`). Remove the camp `Look`'s
`volcano="follow"` and point the three `@backdrop marmalade` lines back at
`io_orbit`. Delete `OUT_HOLD_BY_STORY_S["io_eruption"]` for the old 3.5 s
hold, and take `io_down` out of `eruption_flight.LOUD_QUESTS` to make the
descent's moment quiet too. Drop the `clock_out` call in
`story_director.update` for no pull-up (the hold then stays as set), and the
`_on_volcano` checks to let a climb start on her. The title's new order can
stay: a title clear at its first spot, with no panel running into it, never
reaches the rest.

## 71. Esc in a flight pauses, and so does leaving the window

**Decision.** In a flight (free flight or a story's flight) the first Esc,
or a pad's Options / Menu, pauses the game (`game/pause.py`, `app.paused`).
The App skips `scene.update`, so the world, the session's clock and a
story's clock all wait; the scene still draws, so the frozen frame stays
on screen, and the sound engine is told `AudioState(paused=True)` (the
engine's roar fades, `DUCK_PAUSED`). The one-shots timed to the world (a
leak's hiss, the escape tower's rush) wait with it and go on when it does
(`game/pause_sound.py`); flying again, the workshop or the menu lets them
fade. The music plays on. The HUD's toasts finish sliding in or peeling off
but spend none of their reading time (`Hud.settle`), so none stays cut in
half and a note that comes while held (a pad plugged in) is there to read;
the now-playing notice finishes a slide and then waits on show the same
way. Free flight's step call-out is not drawn while held: the plate's rows
say what to do. A paper plate
(`game/ui/pause_plate.py`) says PAUSED over a row per choice, with the
device's own keys or button pictures: Space / Cross / A carries on, R /
Triangle / Y flies again, B / Circle / B goes to the workshop (free flight
only), Esc / Options / Menu goes to the menu (a story run is saved and the
picker opens), with no time limit. Any other key or button carries on too.
Every press is used up, so the Space that carries on does not also stage.
A click on one of the plate's rows does what it says; a click elsewhere, the
wheel, a stick, a trigger or a modifier key on its own does nothing, so a
stray click (the one that brings the window back to the front, say) does
not start the flight.
The plate sits as high and as near the middle as it can, clear of the HUD,
the story's panels and call-outs, the now-playing notice and the rocket,
`style.HUD_GAP` from each, as the HUD's pieces sit; where it can, it also
keeps off whatever else is drawn on the UI layer that nobody reserved (a
call-out's leader, a label on the world), read from the frame itself
(`pause.drawn`). The search is exact, not on a grid, and looks lower down
before it gives up the gap or covers anything. With no spot clear of
everything (1024x576 with the title card up) it takes the one that covers
least, but never one over a toast while a spot clear of the toasts is
left (`pause.toasts`, `pause_plate.place`'s `keep`): "High enough! X now"
is read through the pause. It is placed when the pause
starts, and again only when something it keeps clear of comes into its
place (a toast that comes up while held), never because something left.

Leaving the window (focus lost, minimised) pauses a flight the same way,
and pauses every sound and the music (`pygame.mixer.pause`,
`pygame.mixer.music.pause`) in any scene, and no new sound starts while it
is away (the engine's master volume is 0, so a talking scene's murmur types
on in silence); coming back lets the sound go on, a held flight's one-shots
still waiting, and the game waits for a key. The workshop and the talking scenes keep the
old rule (a note, then a second Esc within 2.5 s goes to the menu): no clock
runs there. A free flight whose report card is up is not paused: the card
is already a stop, and Esc is the card's. Unplugging a pad mid-flight still
only hands back to the keyboard with a note (entry 57).

Pausing is for a person playing. A scripted run (hidden, or a fixed number
of frames) pauses only when it asks (`AppOptions(pause=True)` for Esc,
`pause_away=True` for the window), so the smokes stay repeatable and keep
the old Esc rule; `tools/pad_smoke.py` asks, and checks the pause with a
pad.

**Why.** Nothing paused. Switching to another window kept the flight and
the story clock running (a probe saw Red Dust's clock lose 10 s over 600
unfocused frames), the first Esc only showed a note while the rocket flew
on, and a pad player had no way to fly again mid-flight (restart and
to_workshop have no pad button). A person playtesting stops to take notes.
The 2026-12-04 cross-lane review found the pause leaky: a leak's hiss and
the tower's rush played on through it, a peeling toast froze cut in half, a
note said while held never showed, the now-playing notice ran out its time,
a murmur started new chirps while the window was away, and at 1024x576 the
plate sat on free flight's call-out (there is no spot clear of it and the
HUD both). The 2026-12-05 review found it, held on the first free flight
at 1024x576, over the left end of "High enough! X now": with the title
card, the HUD, the rocket and that toast up, the spot that covered least
was over the toast's first letters.

**To reverse.** `PAUSE = False` in `game/config.py`: Esc in a flight shows
the note again, and neither Esc nor the window pauses
(`tests/test_app_pause.py` and `tools/pad_smoke.py` follow the switch).
For a pause plate that may sit over a toast when nothing is clear, drop
`keep=toasts(app)` from `Pause.draw`'s `pause_plate.place` call.

## 72. Esc or Options / Menu on the lid asks once before quitting

**Decision.** On the lid (and with no menu at all) the first Esc, or a
pad's Options / Menu, only says `strings.MENU_QUIT_AGAIN` in the caption
strip ("Esc again to quit. Your progress is saved.", in the pad's words on
a pad); a second within `ESC_AGAIN_S` (2.5 s) quits. A late second press
asks again. The lid's Quit row (Enter, Cross / A, a click) still quits at
once. A scene change zeroes the offer, so the press that arrived at the lid
never counts.

**Why.** Three quick Esc presses from a flight or a story scene closed the
game, and one press of a pad's Options on the title quit at once: pressing
Start on a title screen is a reflex.

**To reverse.** In `App.escape`, quit at once again on the lid (the branch
for `MENU_SCENE`), and put back `tests/test_menu.py`'s one-press quit.

## 73. The window opens at the largest tested size that fits the screen

**Decision.** A plain start (`main.py` with no `--size`) opens at
`config.WINDOW_SIZE`, 1600x900, when it fits the main screen with
`config.WINDOW_FIT_MARGIN` (40 x 110 points) to spare for the menu bar,
the title bar and the Dock or taskbar; otherwise at the largest of
`config.WINDOW_SIZES` (1600x900, 1280x720, 1024x576) that fits, and at
1024x576 when none does (`game/window_size.py`, `AppOptions.fit_window`,
`App._fit_to_screen`, which reads `pygame.display.get_desktop_sizes()` and
keeps the size when it cannot). `--size` is always obeyed, and a scripted
run, a tool or a test never changes size. This amends entry 49: 1600x900
is still the default wherever it fits.

**Why.** 1600x900 is wider than a 14-inch MacBook Pro's default desktop
(1512 points), a MacBook Air's (1440 or 1470) and a 1366x768 laptop; there
the right-hand column and the bottom HUD strip ran off the screen. Every
listed size is one the interface is checked at, so the pixel grid stays
whole (K = 2 for all three).

**To reverse.** In `main.py`, pass `fit_window=False` (or remove
`App._fit_to_screen`'s call): the window opens at `WINDOW_SIZE` again.

## 74. A crash in a packaged build leaves a note and says so

**Decision.** When a run someone is watching stops on an error, `main.py`
says so in a box (`pygame.display.message_box`, `strings.CRASH_TITLE`,
`CRASH_BODY`, or `CRASH_NO_GL` when the OpenGL 3.3 window could not be
made: `app.NoOpenGL`) and exits 1. A packaged build first writes a note to
`crash_<time>.txt` in its user data folder (`paths.crash_note_path`): when,
the traceback with the scene it happened in (`App.run` adds it), the
computer, Python and the flags; the box says where it is. A run from source
prints the note in the terminal and writes nothing. A scripted run lets the
error through, so a tool still fails with its traceback. A packaged build
also turns on `faulthandler` into `faulthandler.log` beside the saves, for
a crash below Python. A bad flag is still a usage error: `main.main`
checks `--design` (with `flight.pick_design`) and refuses `--scene
story_flight` before the game starts, so every error after that, a
`ValueError` in the first frame included, is a crash with its note and box.

**Why.** The packaged app runs with no console (`far_lantern.spec`,
`console=False`), so an uncaught error closed the window and left nothing
behind for anyone to send.

**To reverse.** In `main.py`, drop the `except Exception` branch (errors
fall through as before) and `_start_fault_log`.

## 75. The synthesised sounds are tuned to E flat, the music's key

**Decision.** `config.AUDIO_ROOT_HZ` is 155.56 Hz, E flat 3 (it was 146.83,
D3). That one line moves every pitched synthesised sound up a semitone: the
pad, the orbit drone, its intervals and chord, and the pitched one-shots
(`place`, `toast`, `error`, `awaken`, `touchdown_soft`, `fuel_out`, the hum
under `rumble`). The bank snaps the root to 155.44 Hz, an even FFT bin of the
orbit loop (-1.3 cents). Nothing else in the code changed; comments and the
handbook now say E flat.

**Why.** The pad plays under the music in every scene (the menu, the
workshop, story scenes and the Controls page all ask for it at 30%; space
brings it to full), and D was written before the six MP3 tracks arrived.
Each track's key was estimated from its chroma (55 to 2000 Hz, 16384-point
frames): A Vessel Left Behind and Drift Toward Stillness E flat minor,
Lanterns in the Drift E flat major, Coming Home Through Sunlight B flat
major, Crossing the Far Frontier F minor, Seven Stars and You C minor. Then
the share of each track's pitch energy on the pad's notes (root, fifth,
ninth) and a semitone off them was measured, on 2026-12-03:

| Track | D root: on / a semitone off | E flat root: on / a semitone off |
|---|---|---|
| A Vessel Left Behind | 0.09 / 0.83 | 0.49 / 0.31 |
| Coming Home Through Sunlight | 0.19 / 0.64 | 0.42 / 0.29 |
| Crossing the Far Frontier | 0.18 / 0.58 | 0.32 / 0.31 |
| Drift Toward Stillness | 0.08 / 0.85 | 0.49 / 0.32 |
| Lanterns in the Drift | 0.17 / 0.63 | 0.42 / 0.22 |
| Seven Stars and You | 0.21 / 0.51 | 0.32 / 0.32 |

Of the twelve roots, E flat ranks first (mean on minus off +0.12, no track
worse than even) and D tenth (-0.52). The orbit chord (E flat, G, B flat)
still rubs a little against the two E flat minor tracks (0.41 to 0.45 off),
much less than D major did (0.68 to 0.69). `tools/audio_check.py` passes
with it ("All hard checks passed", scripted flight peak 0.614). **Nobody has
listened to either version**: this is a measurement, not a listening result,
and the README's listening pass has a line for it.

**To reverse.** One line: set `AUDIO_ROOT_HZ = 146.83` in `game/config.py`
(D3). Everything pitched follows; no test pins the key.

## 76. Music: Frost Morning's ending holds one track, a track comes back where it was left; the parachute, the tower, a dry tank and a leak have sounds

**Decision.** Four changes to what the player hears, keeping the person's
music plan (the menu, workshop and free flight play Lanterns in the Drift;
each story its own track; Drift Toward Stillness only for a failed mission,
and for Frost Morning's ending and its dedication):

- `pick_track` (`game/music.py`) decides Frost Morning's ending by the run's
  beat, not the dialogue's knot: from an ending beat to the end of the run
  (the ending, the `credits` dedication and the card, found by following the
  beats from every `Beat.ending`) Drift Toward Stillness plays and holds.
  The stories that do this are `AFTER_ENDING_FAILURE` (only Frost Morning).
  Without a run state the old knot test still decides.
- `MusicPlayer` moved to `game/music_player.py` (re-exported by
  `game/music.py`). When the game comes straight back to the track it just
  left, less than `RESUME_S` = 120 s later, the track carries on where it was
  (its start offset plus `get_pos`, wrapped at `LENGTH_S`, the files'
  measured lengths), from the top if it was left within `RESUME_END_S` = 5 s
  of its end, and `want` returns False: no fresh NOW PLAYING notice. Only the
  last track left is remembered, and `MusicPlayer.forget()` drops it:
  `pick_track` calls it when a story run enters its first beat (a talking
  scene in every story) with a new track, so every story replayed after its
  ending and the menu starts its track from the top, announced (a run
  picked up at its very start too, which replays that scene), while a
  paused run picked up again at a later beat carries on. A player
  nobody hears (`enabled` False: a scripted or `--no-audio` run) counts
  `SILENT_FRAME_S` (1/60 s) per `want` call instead of reading the wall
  clock, so a scripted run's notices depend on its frames only. A notice
  still showing for a track that has stopped slides away (`_retire_stale`).
- The workshop's notice is placed clear of the sheet, the sprue and the mat:
  `now_playing_space` read `scene.ui`, but the workshop keeps its BuilderUI
  as `scene.builder`, so the plate sat over WET MASS and DELTA-V. Now it
  rests between the name label and the sheet at 1600x900, and has no room
  (and is not shown) at the other three sizes.
- Five new one-shots in `game/audio/oneshots_flight.py`: `chute_open`,
  `escape_fire`, `escape_jettison`, `fuel_out` and `leak`, played by new
  `EventReactions` handlers (`on_chute_open`, `on_escape_fired`,
  `on_escape_jettisoned`, `on_failure`, and `on_fuel_out`); an abandoned
  stack's `breakup` plays `touchdown_hard` at 0.6. An auto-opening chute
  toasts `CHUTE_AUTO_OPEN` and a jettison with a parachute aboard toasts
  `ESCAPE_JETTISONED`, under topics a story does not let through. `E` no
  longer plays the decoupler's `stage`, and `C` clicks only when it arms the
  chute: the events voice the rest.

**Why.** Frost Morning's ending knots divert (`ending_held` to
`held_end_ember`), so the knot test cut between the two tracks four times,
each with a fresh notice; logged in scripted `frost_held` and
`frost_pulled` runs it now changes once at the ending beat and once at the
menu. In the crash, R loop the background restarted at its quiet intro and
was announced twice per crash. The parachute is a step in three of the four
stories, yet its opening was silent; the escape tower borrowed the
decoupler's latch; Frost Morning's seal leak, the moment its abort window
opens, made no sound. The leak is a 3.6 s one-shot rather than the loop
`tocome.md` planned, because a leak always lasts `SIM_LEAK_BREAKUP_S`.
**Nobody has heard any of it**: the sounds were checked by numbers only
(`tools/audio_check.py`: lengths, peaks, no DC, ends at zero, under 2% of
their energy above 4 kHz).

**To reverse.** Frost's ending: empty `AFTER_ENDING_FAILURE` and restore
the knot test in `pick_track`. Resuming: set `RESUME_S = 0.0` in
`game/music_player.py` (every change starts its track from the top and is
announced); replays carrying on too: drop the `_forget` call in
`pick_track`. The workshop plate: read `scene.ui` again (not recommended).
The sounds: drop the handlers in `flight_effects.py` (or the names from
`oneshots_flight.builders()`: `AudioEngine.play` ignores an unknown name),
and give `FlightControls.escape` back its `audio.play("stage")` and
`.parachute` its click on "open".

## 77. Free flight's climb is taught on numbered call-outs after the opening's Space

**Decision.** The cold open's call-out No. 1 (Space) carries on after
liftoff on the same paper plate pointed at the rocket, one step at a time
(`game/scenes/flight_callouts.py`, words `strings.FLIGHT_STEPS`, numbers
`tuning.STEP_*`):

2. `A D` *Lean over a little*: 1.5 s after liftoff, until the pilot has
   steered 0.5 s in all, or 8 s have passed.
3. `X` *Engine off*: from the moment the "High enough!" toast is said until
   the engine is cut (or the rocket is leaving for good).
4. For the whole coast up to a high point above the air, with the low
   point still in it (or past the top and still above the air): `A D`
   *Turn the nose flat* while the nose is more than 20 degrees off the
   horizon ahead (once flat it stays flat within 12 more: the horizon turns
   as the rocket goes round); *Coast to the top*, a plate with no key; `Z`
   *Burn flat at the top* from 3 s before the high point, drawn pressed
   while it burns flat above the air (burning with the nose off flat brings
   the nose's plate back; burning back in the air after a missed top shows
   none); `X` *In orbit. Engine off* once the low point clears the air with
   the engine still lit; `X` *Engine off* if the burn goes on past orbit
   onto a path that leaves.
5. `C` *Parachute*: falling faster than 3 m/s with a packed parachute,
   through air slow enough for it to open, or above the air of a world that
   has air, on the way down (where C arms it). Never toward a world with no
   air (the Moon, Mercury, Io, Europa): C would only arm it there, and it
   would never open.

Steps 2 to 4 are shown only on the run's first free flight, flown from the
pad; step 5 on any free flight. None shows in a story (the director has its
own), with an autopilot or a flight card, or with the key hints off (F1, or
after `HINT_FLIGHTS` flights). The toasts stay as they were. The plate
steps round the HUD, the HIGH and LOW labels and the rocket's path (up and
right, then down and right, then the left, then those a plate further out;
first a spot whose leader crosses no decal either, then the one whose
leader crosses least; with none clear, the spot that covers least). It
remembers where it sat (`FlightSteps.spot`, a `PlateSpot`) and stays there
while that spot is as clear as the best: it moves at once when its plate
is covered, after `STEP_CALLOUT_PATIENCE_S` (0.5 s) when only its leader
is crossed, and a new step number picks afresh. When it moves, it goes
where it will stay clear longest if the rocket keeps moving across the
screen as it did last frame (looked at 6 times over
`STEP_CALLOUT_AHEAD_S`, 0.3 s), then where it has `STEP_CALLOUT_ROOM`
(8 logical pixels) clear all round. Once it has taken a spot (a move or a
fresh pick) it settles there for `STEP_CALLOUT_SETTLE_S` (0.3 s) whatever
runs into it, so it never moves on two frames in a row and never chases a
toast still finding its place; once it has changed side of the rocket it
keeps to that side for `STEP_CALLOUT_SIDE_S` (1 s), on the best spot there
or the one there that covers least. It gives way to the toasts, not they
to it: a toast keeps its place on the top edge, so a plate never pushes
one down into the middle of the frame. A call to act (a toast that names
a key, entry 80) and the title card are hard: a plate never sits over one
past its settle. Covered, it takes a spot over anything else first (on
its side while it keeps to it); with every spot open to it over one, it
stands aside, not drawn, for at least `STEP_CALLOUT_ASIDE_S` (0.3 s) and
until its spot is clear, and comes back there, settling as after a move
(`flight_labels._aside`; `flight.py` hands it the HUD). The caps are ones
`CAP_ACTIONS["flight"]` already has, swapped for the device in use like the
opening's.

**Why.** The cold open taught only Space. A first-time player then missed
"High enough! X now, then burn flat at the top." at the top edge (three
narrow lines at 1024x576) and drifted off for good within 20 s, though
the Starter makes orbit for anyone who does what the toast says. The
survey's spec had step 4 as one `Z` plate shown under 6 s from the top; a
key on a plate means press it now (entry 47), and burning before the nose
is flat throws the high point away, so the nose comes first. The nose plate
shows from the cut, not 6 s before the top: turning while coasting costs
nothing, and it left 9 s with no plate. The `X` once in orbit is there
because the Starter is light by then: in the survey's runs 0.6 s of extra
burn took the high point from 660 m to 1476 m. The burn's `Z` is drawn
pressed only while the burn is one: flat and above the air (a relight
falling back through the air past a missed top is not told it is the burn
at the top). The parachute's plate keeps off airless worlds because there
C only arms a canopy that never opens. Picked afresh every frame, the
plate hopped from side to side as the labels and toasts round it slid; a
verifier's pilot counted three moves in three frames at 1600x900 with the
memory alone, because a covered plate took a spot that was clear only that
frame. The look ahead alone was not enough at 1024x576: with a slower
pilot (1.0 s to react) or a pad, the plate took 3 or 4 places in 6 frames,
swapping sides, while the rocket sent the "High enough!" toast from the
top edge down to the bottom centre (a covered plate moved at once, and the
look ahead foresees the rocket, not a toast). With the settle and the side
rule, a pilot that counts every move of more than 12 logical px of a plate
with the same words (2026-12-04: the keyboard reacting in 0.4 s and 1.0 s,
and a posted PlayStation and Xbox pad at 1024x576) saw the plate move 1
time in the climb at 1600x900, 3 at 1280x720 and 1920x1080 and 6 to 9 at
1024x576 (where the top of the frame is crowded), never on two frames in
a row and never back to a side it had left within 1 s. But held to its
side, the plate sat on what covered least there, and at 1024x576 that was
"High enough! X now", the one line that matters, hidden for most of a
second (51 frames running with a pilot reacting in 0.4 s, 27 with the
Explorer), or the FAR LANTERN title card. A side swap back to clear it
would break the rule above, so the plate keeps its side and steps off
the call to act, or out of the way. Measured again 2026-12-05 with the
same pilots (the keyboard in 0.4 s and 1.0 s, both pads, the Explorer,
0.7 s on an Xbox pad) at all four sizes: the longest time over a call to
act or the title card is 14 frames, inside the settle (it was 51); the
plate stood aside once, for 0.3 s; still never a move on two frames in a
row or a side swap back within 1 s. Measured
2026-12-04 with a scripted pilot that does only what each
plate says, after a reaction time: 0.4 s, orbit at T+27 s (`1496 x 499 m`,
20% of the tank left); 1.0 s, orbit at T+41 s (`8831 x 875 m`, 13%). The
test
`test_a_pilot_who_only_does_what_the_plates_say_reaches_orbit_in_the_starter`
flies it headless.

**To reverse.** Make `FlightSteps.begin` set `teach` False for no climb
plates (steps 2 to 4, the parachute's 5 stays); `return None` at the top of
`flight_callouts.next_step` for none at all. The opening's call-out is
untouched either way. For a plate that may sit over a call to act, drop
`hud=self.hud` from `FlightScene._draw_opening_hint`'s call.

## 78. A long safe coast says, once a flight, that time can be hurried

**Decision.** In free flight with the key hints on, after
`tuning.COAST_HINT_SECONDS` (8 s) of coasting at normal time with the
engine off, where hurrying is safe (in orbit, on a path whose first arc
meets a moon, or leaving a world with a meeting ahead), the flight says
"{key:warp_faster} hurries time, {key:warp_slower} slows it." once
(`strings.COAST_HINT`, topic `coast`; `game/scenes/flight_nudges.py`;
on the keyboard "The full stop key hurries time, the comma key slows it.").
Never on a suborbital coast, never in a story (`coast` is not in
`STORY_TOASTS` either), and not once the pilot has used warp that flight.
A restart says it again.

**Why.** The warp keys are only on the key strip, which folds away 20 s
after liftoff, before most first orbits (the smoke's autopilot made orbit
at T+40.7 s); a trip to the Moon is about 11 minutes at normal time.
Rails warp does not stop at a high point (`game/sim/warp.py`), so a
beginner told to hurry on the coast up to the burn at the top would sail
past it: hence the safe-coast rule. It keeps to the key hints' switch (the
lead's rule for this work: F1 hides it, as it hides the cold open's
call-out), so it is said in the first `HINT_FLIGHTS` flights of a run.
The line has no "A long coast." in front: at 1024x576 in free flight,
where the clock decal leaves a toast a narrow place, the longer line ran
out of its decal (it takes three lines now; two on the `orbit` preset),
and the keys are the news.

**To reverse.** Delete the `self.coast.update(...)` line in
`FlightScene.update` (and its `reset` in `restart`), or set
`COAST_HINT_SECONDS` very high.

## 79. Keys that suit a Mac: K hides the key hints, the arrows throttle and light story choices; R3 is unset

**Decision.** (2026-12-04, `game/input/defaults.py`, `game/scenes/story.py`)

- `hide_hints` is `K` first, with `F1` kept: `(K_k, K_F1)`. The key strip
  (`strings.HINTS_PAD`, `HINTS_FLIGHT`, `HINTS_CRASHED`) says `K Hide keys`,
  `key_words.DEFAULT_CAPS["hide_hints"]` is `K`, and `CAP_ACTIONS["flight"]`
  maps both `K` and `F1` to it.
- `Up` and `Down` are added last to `throttle_up` and `throttle_down`, after
  `W` / `Shift` and `S` / `Ctrl`, so the caps and the old key tuples still
  start with `W` and `S`.
- In a story scene `choice_up` and `choice_down` are `Up` and `Down` (they
  were the pad's D-pad only). With nothing lit, `Down` lights the first
  choice and `Up` the last; `Space` or `Enter` then picks the lit choice,
  but only when the arrows lit it (`StoryScene._key_hover`). A choice the
  mouse is resting on is never picked by `Space`, and moving the mouse
  takes the highlight back.
- A pad's `hide_hud` is not set (it was R3, the zoom stick's click). `H`
  still hides the HUD, and the Controls page can give it a button.

**Why.** On a Mac the top row is brightness and media keys unless Fn is held,
so the strip's `F1` dimmed the screen instead of hiding the keys. `K` (for
keys) is free in flight, on the flight card and on a story flight's hint
card. A player who steers with `Left` and `Right` had to reach across for
`W` and `S`. Story choices took only the digits or the mouse, unlike the lid
and the Controls page, where the arrows and `Enter` work. Lighting nothing
at first means a player tapping `Space` through the lines never answers by
accident. R3 is easy to press while zooming hard, and the whole HUD
vanishing mid-flight is a fright.

The survey asked for `Down` then `Enter` to answer choice 2, as if the first
choice were lit from the start. Lighting nothing until an arrow is pressed
was chosen instead, for the `Space`-tapping reason above, so `Down` then
`Enter` answers choice 1.

**To reverse.** In `game/input/defaults.py`: `hide_hints` back to
`(K_F1,)`, the arrows out of the two throttle rows, `choice_up` and
`choice_down` back to `()`, and `PAD["hide_hud"]` back to `("r3",)`. Put
`F1` back in the three hint lists, `DEFAULT_CAPS` and `CAP_ACTIONS`. Remove
the `_key_hover` branch in `StoryScene.act`. Note for both directions: a
player's `controls.json` that gave `K`, `Up` or `Down` to another flight
action now clashes, and that context falls back to its defaults when loaded
(`Bindings.from_dict`).

## 80. A toast is read before the next takes its place; free flight says its goal at liftoff and the next one after

**Decision.** (2026-12-04, `game/ui/hud.py`, `game/scenes/flight_goals.py`,
`game/content/goals.py`, `game/content/report.py`)

- A newer toast waits until the one up has been shown for
  `style.TOAST_MIN_READ_S` (2.5 s), or its own time is up, before it takes
  its place (`Hud.toast`). While it waits, a toast with news
  (`style.TOAST_KEEP`: good, discovery, danger) keeps its turn however many
  come after it; a plain note (info, warn) waiting gives its place to any
  newer toast, as before. At most `style.TOAST_QUEUE` (3) wait, and a plain
  one goes first when there are more. Toasts arriving within `TOAST_JOIN_S`
  of the first one's arrival (`_Toast.born`, whether it is up or waiting)
  join one decal; those that do not fit wait in turn and never push each
  other out. While others wait, a repeat of the toast up does not restart
  its clock.
- A toast that answers the player's own press comes up at once
  (`Hud.toast(now=True)`, or any toast said while `Hud.answering()` holds,
  until the HUD's next update): it goes ahead of every waiting toast that is
  not an answer, the toast up peels off now, a newer answer takes the place
  of one still waiting, and up, it is read like any toast. `FlightReport`
  marks the HUD for every press the flight answers and for an Esc no card
  used, so "Esc again for the menu" and the steering help's mode come up at
  once. A story flight sets `Hud.read_s` to 0 (`FlightReport.use_clock`):
  the toasts a story lets through answer keys, so there each newer one
  replaces the one up at once, as before. The queue lives in
  `game/ui/hud_toasts.py`.
- A line that asks for a key now is a call to act (`Hud.urge`; free
  flight's `flight_effects.say` sends every line with a `{key:...}` word
  there: "High enough! X now, then burn flat at the top.", "You are leaving
  Earth for good. X cuts the engine.", the X of an orbit reached still
  burning, the dry stage's Space, the crash and coast hints). It is up on the frame it is said: the toast up gives
  way at once, with no peel, unless it is a call to act too or of the same
  moment; news it cuts short before it was read waits again behind it.
  Waiting, a call to act keeps its turn, after the answers and ahead of
  every other toast; up, it is read like any toast. An answer or a call to
  act joins a waiting decal only when that one also comes at once, so after
  R the liftoff, the goal and the par that answer the next Space are one
  decal, up within a peel. (Added 2026-12-04, after the cross-lane review.)
- While a flight is held (entry 71) the toasts settle (`Hud.settle`): the
  one up finishes sliding in or peeling off and the next comes up, but none
  spends its reading time.
- Goals met on the way in the same moment are one line,
  `strings.GOAL_SPLITS` ("On the way: Land on the Moon and wake a world in
  01:42."), in the goals' table order. The active goal's "made it" is said
  last.
- At the first liftoff of a timed free flight whose goal has no best,
  `strings.GOAL_LIFTOFF` ("The goal: Get into orbit round Earth.") and then
  `GOAL_LIFTOFF_PAR` ("Par 01:00.") join the "Liftoff." toast. The par is
  said on its own so it is a line of its own; where the goal wraps to three
  lines (a narrow window) it does not fit and comes up next, by itself.
- `GOAL_NEXT_AFTER_S` (3 s) after the active goal is met,
  `strings.GOAL_NEXT` names the goal the next flight will time
  (`goals.next_goal`), but only when the player has not picked a goal in
  the workshop.
- The card's `QUICKER` hint shows only when the goal was met over par
  (`met and tier == 0`); an unmet goal's card says nothing about speed.
- The landing ruler is 34 logical pixels wide (`style.HUD_RULER_W`, was 30),
  so `LAND` sits inside its decal (`tests/test_ui_hud_pixels.py`).
- `tools/ui_sheet.py` draws on SDL's dummy driver and saves every sheet
  opaque.

**Why.** With one toast up at a time, a landing that woke the Moon said
"Land on the Moon", then "Wake a world", then the waking line, each pushing
the one before off early, so the waking line, the one that matters, could
not be read. Once toasts were read for 2.5 s they waited longer, and a
newer note replacing the one waiting lost the waking line after a firm
touchdown (parts and "Oof" first) and the goal's "made it" behind "In orbit"
(the autopilot's note took its place), so news now keeps its turn. A toast
that waited kept age 0, so joining by time on screen let later notes join
a waiting decal and take its kind; joining now counts from arrival. Then
the answers to the player's own keys waited too: "Esc again for the menu"
came up after the App's 2.5 s window for the second Esc had closed (or a
plain note took its place), and pressing the steering help again named a
mode the rocket had left, so an answer now comes up at once, as every toast
did before. A story flight shows only answers and two warnings, so it keeps
the old rule outright. Read first then held back the calls to act: on a
first free flight "High enough! X now" waited 2.5 s behind "Out of the air"
(or was dropped behind the liftoff lines after R) while the rocket climbed
on past the top, and an Explorer's three liftoff lines after R came as three
toasts over 8.5 s. A pause froze a peeling toast cut in half. A first-time
player starts on the pad and never sees the workshop's goal sheet, so Be
Fast had no goal to be fast at until one was met by luck. Once it was met, nothing said what to try next. A card telling
a player who had not managed the goal at all to be "QUICKER" read as a
scolding; its recommendation already says how to get there. The ruler's
`LAND` touched its decal's edge. Under the cocoa driver the tool's card
sheets saved their keyed pieces at alpha 0, so the cards were invisible in
the PNGs.

**To reverse.** Set `TOAST_MIN_READ_S` to 0 for the old superseding, and
`TOAST_KEEP` to `()` with `TOAST_QUEUE` 1 for the old queue of one. With
the minimum kept, take the `_answer()` calls out of `FlightReport` and no
press is an answer: every toast then waits its turn. Have
`flight_effects.say` call `hud.toast` for every line and no line is a call
to act. In
`FlightReport`, drop `words.liftoff()` in `_on_liftoff` and `words.update(dt)`
in `update`, and the liftoff and next lines go; `flight_goals.split_lines`
can return one line per goal. In `report.goal_card`, give the hint whenever
the goal is not met within par. Put `HUD_RULER_W` back to 30. Remove the
`SDL_VIDEODRIVER` line and `opaque()` from `tools/ui_sheet.py`.

## 81. The descents from orbit are taught on their plate, key by key, as the radio says

**Decision.** Warm Ground's descent (quest `io_down`) and Red Dust's (`down`)
no longer show the generic landing plate the whole way down (Warm Ground's
"W A touch more" from 40 m; Red Dust's throttle plate, "Z X Full / off" when
low and falling fast). Their landing step's plate follows the radio's plan,
one key at a time (`game/content/story/descent.py`, the table
`tuning.DESCENTS`, by quest id):

- In orbit, no key: "Burn at 30 m out" or "Burn at 400 m out"
  (`text.CALLOUT_WAITS["descend"]`), until the place is that far ahead
  along the ground; then the burn's key, "W To 25%" on Io (Hale's "At 30
  metres out, W to 25%"), "Z Full power" on Mars (Rhee's "When the base is
  just ahead"). It is drawn pressed once the throttle is up to 25% or full.
- Burning: "X Engine off" 0.7 s before the touchdown mark reaches the place
  (`DESCENT_X_LEAD_S`, the mark predicted from the state 0.7 s on at the
  thrust now: a person's reaction; Io's burn lasts about 1.5 s, so an X
  shown on the mark itself came too late). On Mars it aims 40 m past the
  base (`Descent.aim_past_m`): the canopy and the brake on RETRO shorten the
  slide after the X. X at once for a burn begun more than twice the burn
  distance out (`DESCENT_EARLY`) or past the place. The mark is measured
  from under the rocket, the way it is going: one more than a quarter of the
  way round behind it is far ahead (a gentle burn's first moment meets the
  ground about half-way round), never "short of the place".
- Coming down: "C Parachute" while a chute is packed on a world with air
  (Mars), else "Gently down".
- Below `Descent.land_below_m` (25 m on Io; 120 m on Mars, above its 90 m
  of air, so W can come before the canopy opens), `descent.landing_key`
  judges the fall 2 s on at the push the rocket feels now (engine, canopy
  and air: `descent.braking`, `DESCENT_LOOK_S`): "W A touch more" when it
  would meet the ground faster than 3.5 m/s (`DESCENT_FALL_HIGH` of the
  step's 5 m/s), or will be falling faster than a steady 1.2 m/s² brake
  could still land softly (`DESCENT_BRAKE`); "S Less throttle" while it
  climbs on the engine, or will fall slower than 2 m/s with the engine
  holding it up (`DESCENT_FALL_LOW`, `DESCENT_HOLD`: coming to a stop above
  the ground, or hovering); "X Engine off" with the engine on, touching or
  within 1 m of the ground, when a drop from there is soft
  (`DESCENT_GROUND_M`: it settles, never hovers there, and a bounce keeps
  one key).

The phases are read from the World each frame (height, throttle, whether
the low point dips), so nothing is remembered and a retry starts clean.
Entry 47 holds throughout: a key on a plate means press it now. Red Dust's
hop, the tutorial and Frost Morning keep their plates: `steps.callout_now`,
`key_due`, `key_pressed` and `wait_label` hand a step to `descent.py` only
when given the story's sites (`story_overlay.step_callout` passes them) and
the step's quest is in `DESCENTS`.

**Why.** The radio said "W to 25% at 30 metres out" and "X when the mark
reaches us" while the plate under the lander said something else (or a key
that was not due). A first pilot who reads only the plate now does what the
radio says. The survey's draft had the mark backwards: during a retrograde
burn the touchdown mark sweeps from far ahead back towards the lander, so the
burn goes on while the mark is still past the place and X comes as it
reaches it.

**Measured** on 2026-12-04 through `step_callout` and the director, by a
scripted pilot who does only what the plate says (a key 0.3 to 1.0 s after
it shows, a held key let go 0.1 to 0.6 s after its plate changes, W and S
at the flight scene's rate). The first version judged W and S on the fall
speed alone (W over 3.5 m/s, S under 1.5 m/s with the engine holding it),
from 90 m on Mars: the review found Red Dust landed that pilot cleanly once
in 9 (a part lost at 4.5 to 5.4 m/s, or 120 m off), the pilot climbing 5 to
16 m after a W and falling again, or hovering a metre up for a minute under
"Gently down"; and X flashed for a frame as a gentle burn began. With the
look-ahead: 25 mixes a world in the pure sim, Warm Ground 25 landings in 25
and Red Dust 24 (the slowest pilot, 1.0 s and 0.6 s, loses a part: a
moment's climb turns its nose down on RETRO), none climbing more than 3 m
after a W; through the real App (hidden, 1024x576, 9 mixes) Warm Ground 9 in
9 within 69 m of the camp, Red Dust 8 in 9 within 68 m of the base, at 1.9
to 4.2 m/s. `tests/test_story_descent.py` flies three of those pilots on
each world. The story smoke lands Red Dust with the autopilot, as before; a
person has not flown either.

**To reverse.** Empty `tuning.DESCENTS` (both descents fall back to their
old plates), or take one quest out of it. The `sites=` arguments are
optional and change nothing for a step not in the table.

**Since** (the review of 2026-12-04, the same aim). Juno's "Then C for the
chute" was the second line of `radio_deorbit`, so it waited out Rhee's line
and came about 2.5 s after the C plate, once C had been pressed, and stayed
up into the W plate. It is now its own knot, `radio_deorbit_chute`, played
as the engine is first cut in the air (`event:engine_off`, `airborne=True`):
with the C plate, within the radio's 0.8 s cut. The line still runs about
2 s into the W plate for a quick pilot (it is 5 s long; the C plate's turn
is about 4 s). It waits for the deorbit (`after_moment="deorbit"`, a new
optional `Trigger` field: the trigger plays only once that moment has come
earlier in the flight, and is not used up before it), so a pilot who
presses Z far too early and obeys the plate's own X ("not this way") cuts
the engine in orbit in silence; the first version played the line there,
about 27 s before the real burn and before Rhee's "Keep burning", and the
real X then had none (review, round 1; `tests/test_story_descent.py`). The
C plate itself needs the low point in the air (`descent.phase` "down"), so
the line and the plate now agree on when. And Red Dust's card for a bump
that knocks the engine off said Z ("Start braking sooner: Z is full
power") while the plate and Juno say W near the ground; it now says "Start
braking sooner: W as soon as the call-out asks." (`{key:throttle_up}`,
`tests/test_story_descent.py`).

**Since** (the review of 2026-12-05). Juno still said "Then C for the
chute" to a pilot whose chute was already armed (C pressed in orbit, as
Round Before Tea teaches on the way home), while the plate, which shows C
only while a chute is packed, showed none. The trigger now has
`chute="packed"` (a new optional `Trigger` field, `quests.CHUTE_STATES`:
it plays only while `World.chute_state()` is that word, and is skipped, not
used up, otherwise). The trigger is checked as the engine goes off, about
0.2 s after X (the engine spools down): a pilot who presses C within that,
the frame the C plate shows, has no line. But the line may then wait behind
the one on the strip (Rhee's "Keep burning", or his "I see you" on a hop) for
up to `RADIO_CUT_S` (0.8 s), and a first fix checked the chute only as the
trigger fired: a pilot who pressed C 0.3 to 0.8 s after the plate heard
"Then C for the chute" about 1 s after X, after pressing it, with no C on the
plate (review of 2026-12-05, round 2). So the radio event carries the word
(`StoryEvent.chute`), the director gives each of its lines a check
(`RadioLine.still`), and the radio leaves out a line whose check fails as it
would come up (`Radio._next`); the line it had cut short (Rhee's) then gets
back the time the cut took (`Radio.cut_back`), so the strip is not left
empty early. Now, when the line first shows, the chute is
packed and the plate shows C, or the line is not heard at all: a pilot who
reacts in 0.3 to 0.8 s with a line on the strip hears nothing from Juno
(they have already done it), one slower than the wait hears it about 1 s
after X with the C plate, and with the strip free it comes as the engine
goes off. `tests/test_story_descent.py` pins it for reactions of 0.3, 0.5,
0.8, 1.0 and 1.2 s with Rhee's line on the strip. Through the real hidden
App at 1024x576 with C left to the plate: on `red_hop`, Rhee's "I see you"
on the strip, C at 0.3, 0.5 or 0.8 s brought no line (at 0.5 s Rhee's line
kept its full 4.9 s), and at 1.2 s the line came with the C plate and the
chute packed; on `red_rescued`, the strip free, C at 0.3 or 0.5 s: the line
0.18 s after the plate, the chute packed. The story smoke's Red Dust
pilot presses C on the descent's first frame, in orbit, so its runs never
hear the line. To reverse: drop `chute="packed"` from the trigger in
`stories/red_dust.py` (the `still` check then never applies); to keep the
trigger's check but not the second one, drop the `chute` lines in
`StoryDirector._on_story_event`.

## 82. The hint card holds the story clock

**Decision.** While a story flight has failed and its hint card is up (the
director's `failed` phase: the puff of smoke, the card, until R, G or the
card's own retry), the story clock holds, as it does while people talk
(entry 48). The card's seconds still count into the run's time on the story
card (`StoryState.pass_time`). Red Dust's storm front follows the clock, so
it holds too. The retry starts the clock again where it stopped. One `if` in
`StoryDirector.update`.

**Why.** Entry 48's rule is the person's: the timer runs only when the
player has control. On a hint card nobody has: the rocket is gone, the card
is read at 1x, and a new pilot reading the hint was losing clock for it
(Frost Morning's missed abort card alone cost 3.5 s of DAWN IN, a crash card
read slowly far more). A storm or an eruption could arrive while the card
was still up, with the pilot's hands off.

**Consequence.** A failure costs the clock only the flying that led to it.
Nothing can run out while a card is up: a clock with a second left as the
rocket crashes runs out a second into the retry instead. Routed failures
(`Beat.on_fail`) leave in 0.3 s and are as before. The five minutes still
count every second the card is up (`RUN_TIME_MAX_S` is checked on the run's
time), so a slow reader still finishes later; the clock, not the run, is
what holds. Checked by `tests/test_story_clock_hold.py` (10 s of card: the
clock unchanged, the run's time 10 s more; the storm front still).

**To reverse.** In `StoryDirector.update`, replace the `if self.phase ==
"failed": self.state.pass_time(dt) else: ...` with its `else` line alone,
`self.state.spend(sim_dt if self.flight.warp_spends_clock else dt)`, and
drop the first two tests of `tests/test_story_clock_hold.py`.

## 83. A landing site gone by in orbit flies the run-in again by itself

**Decision.** Warm Ground's descent and Red Dust's descent fail with a new
reason, `passed`, when the lander goes by its landing site in orbit without
a burn: the site has been ahead, it is now the landing step's radius
(100 m) behind, the engine is off, the predicted low point stays clear of
the ground and the air (`steps.low_point_dips`), and the lander is not
touching anything. The rule is `game/content/story/passing.py`
(`SitePass`, one per `land_near` step); the tracker says it with a
`passed` moment and fails on it only in a flight whose `fail_on` names it
(the two descents: not the hop, the tutorial or Frost Morning). The hint
card says so in the quest's words, "Past the camp. Back to the run-in, not
round again: at 30 metres out, W to 25%." and "Past the base. ...: Z when
the base is just ahead.", and, like Frost Morning's missed abort, flies the
flight again by itself `AUTO_RETRY_AFTER_S` after the failure (3.5 s, shown by the card's
countdown bar; R sooner): `AUTO_RETRY_REASONS = ("missed", "passed")`, so a
pad's player is never stuck on it. (Amended by entry 85: the card now stays
up for its reading time, 7 s, and the flight restarts 8 s after the failure;
`AUTO_RETRY_AFTER_S` became `AUTO_RETRY_READ_S`.)

Alongside, in the same change:

- **Stay put.** A trigger can ask where the lander is
  (`Trigger.airborne`: `True` only in the air, `False` only on the ground,
  touching it or at rest). Marmalade waking over a lander already on the
  ground plays `radio_erupts_landed` (Lark: "She's going. Stay put, pilot.
  Engine off.") instead of `radio_erupts`'s "Pull up, pilot", and sets
  `grounded`, which turns `sheltered_air` to `sheltered_down`, told at the
  camp at dawn ("Marmalade wakes as you touch down."). The pull-up (entry
  70) already left a lander on the ground alone; now the words agree. Since
  the review of 2026-12-04 the game also does what she says: the engine is
  cut and the steering help turns to UP (`eruption_flight.stay_put`), for
  the pilot's hands are off through the hold. Before, a lander that touched
  down with 4 % of throttle still on, on RETRO, lifted 2.8 m and cartwheeled
  twice in the 7 s hold; even with the engine off it bobbed and leaned 16
  degrees. The smoke's `io_grounded` now touches down with the pilot's W
  still on and checks every frame of the hold.
- **No warning after the eruption.** The tracker drops a clock moment's
  trigger once a later moment has been announced, and it checks a flight's
  triggers in the order they are listed, so a clock that jumps to 00:00 in
  one frame (a test, a script) says only `out` in a flight that lists its
  `clock:out` before its `clock:warning`: Warm Ground's, and Red Dust's since
  2026-12-04 (`STORM` listed the warning first, so Rhee's "Under a minute"
  played and Juno's "That's the storm" cut it 0.8 s later). Before,
  `radio_warning` arrived in the same frame and cut the eruption's line to
  0.8 s. Round Before Tea still lists its warning first; its clock runs in
  real seconds (warp never spends it), so only a script can make it jump.
- **Red Dust's climb shows a key on the ground.** Its first step is
  "Lift off on full power" (`up.lift`, a `liftoff` objective) whose plate
  is "Z  Full power" (`callout="full"`, the descent's Z); then "Climb back
  to orbit" with its steering plate. Before, the lander stood at the base
  with no key on screen.

**Why.** A pilot who froze, or missed Io's 30 m mark, coasted a whole lap in
silence before the camp came round again: 110 s of ERUPTION IN 03:00, with
nothing to say what had gone wrong; at Mars, 149 s of STORM IN 03:45. One
miss nearly lost the story, and the card that explains it never came. The
run-in, from the flight's start to 100 m past the site, is about 40 s of
clock (measured: 39.1 s at Io, 39.2 s at Mars), so a missed burn now costs
a run-in and a hint, not a lap. Not chosen: a radio line only (the lap still
costs); rewinding the clock (a free retry, and the clock would mean
nothing); failing on the first metre past (a burn a moment late still lands
inside the 100 m zone).

**Consequence.** A burn still going past the site is not a pass (it may yet
come down), but one cut while still in orbit past it is. A lander whose
flight starts just past its site waits until the site has come round ahead.
The smoke's `io_late` changed: its slow pilot now lets the camp go by three
times (three `passed` cards, each flown again by itself) while more than
`LATE_LAND_AT_S` (75 s) is left as a run-in begins, then lands, and Fenn's
forty seconds run the clock out at the camp: Sheltered, run 4:12, 00:26 left
at the camp. A new run, `io_grounded`, runs the clock out as the legs first
touch: "Stay put", then `sheltered_down` (1:41). The passed cards fit three
lines of the card at 1024x576 (a test checks).

**To reverse.** Take `"passed"` out of the two `DOWN` quests' `fail_on`
(`stories/io_eruption.py`, `stories/red_dust.py`): nothing else fails on it.
Take it out of `AUTO_RETRY_REASONS` to keep its card up until R. For the
old eruption line, drop `airborne=` from the descent's two `clock:out`
triggers, delete the `radio_erupts_landed` trigger and knot and the `@if
grounded -> sheltered_down` line. For Red Dust's old climb, delete the
`lift` objective and `up.lift`.

## 84. Leaders pass under the radio line; the landing place's plate goes on the far side

**Decision.** A call-out's leader that cannot find a way clear of the
objectives or the radio line (`Overlay._near` still tries every spot first)
now passes under them: `story_plates.Keep` saves their pixels as drawn and
`Overlay.draw` puts them back once the call-outs and Marmalade's marks are
drawn, so a leader never strikes through a line of the radio. A plate drawn
since (one that found no clear spot) stays on top: only leaders pass under. The landing
place's label plate goes on the far side of the place from the lander
(`story_plates.site_left`), its leader starts at the plate's nearest point
(`edge_start`), and a spot is taken first only if that leader keeps out of a
box round the lander (`lander_box`, 8 logical pixels each way) and does not
cross the lander's own leader (`crosses`). With no lander on screen it goes
left, as before. A place behind the HUD's bottom strip (Red Dust's base at
1024x576, low down) has its leader stop at the strip's top (`stop_above`,
`GUIDE_STRIP_CLEAR`), as the guide's marks do; its beacon stands above.

**Why.** The survey of the story frames found, at 1024x576, a call-out's
leader striking through the radio line (the tutorial's `tea_home`), and on
the descents the landing place's plate on the lander's side, its leader
through the lander or across the lander's own.

**Since** (the review of 2026-12-04). At 1024x576 Marmalade's waking title,
"MARMALADE is awake", went low on the left (the objectives and the radio
line had the left spot, the landing ruler the right), over her erupting
cone, and her plate's leader ran through its letters. While she erupts the
title card now keeps off her (`Hud.keep_title_off`, which the title's
placement treats as a reserved panel but toasts and labels do not see: her
cone, the column over it to twice her height and 12 logical pixels round
her caldera, `eruption_flight.her_box`), and her plate takes the first spot
whose leader crosses nothing drawn, the title card included. Looked at in
every clock-out at 1024x576, 1280x720, 1600x900 and 1920x1080: the title
goes right, under the clock column. The HUD is told as the world is drawn
(`EruptionFlight.keep_title_off`, from the director's `draw_world`), before
it places the card: told from the overlay, which draws after the HUD, a box
she had moved into (the camera following a pull-up) left the card on her
for a frame before it jumped across (review, round 1). And with her caldera
behind the bottom strip or the jar her edge tag shows, not her plate, whose
leader there pointed into the ALTITUDE readout (as it did before this
entry). The tag then sits just past the pieces she is behind, the shortest
way out (above the strip or the jar), its arrow straight down at her, and
every tag of hers, off screen too, keeps clear of the HUD's edge pieces
(`game/scenes/eruption_tag.py`): placed as if she were off screen, it had sat
on the jar's lid and stage badge, pointing left (review, round 2). She goes
behind a piece 2 logical pixels inside it and comes out 3 outside it
(`BEHIND_IN`, `BEHIND_OUT`), so grazing the jar's corner no longer flicks
her plate to the tag for a frame; while her plate stays with her just
inside, its leader stops short of the piece (`stop_short`). To reverse:
drop the `keep_title_off` call in `EruptionFlight.draw`, and the `behind`
test in `eruption_flight.draw_marks` (with it the tag's way out,
`eruption_tag._beside`).

**Since** (the review of 2026-12-05). In Warm Ground's eruption hold at
1920x1080 and 1280x720 (the 40 m circular descent orbit) the lander's
"HIGH 40 m" label stood above its ring right on her caldera, and her plate's
leader ended inside it; at 1024x576 the leader ran through the label's end.
Her plate never saw the labels the flight writes on the world. Now, while
her plate shows, a box round her caldera (`eruption_flight.caldera_box`,
`CALDERA_KEEP`, 8 logical pixels each way: the arrowhead, its casing and two
of air) joins the overlay's rects reserved on the HUD, so those labels step
off her from the next frame as they do off any reserved panel (not where it
would lie over the radio line, which the leader passes under). And her plate
and its leader keep clear of the labels (`world_labels`: what the flight
told `Hud.keep_clear`, read back from the HUD; `LABEL_GAP`): on her far side
from the camp, a further step out, then, while no camp's plate is up (the
hold), her other side. Measured on `io_sheltered`'s hold (421 frames) at the
four sizes through the real App: frames with her plate or leader on a drawn
label went from 180, 402, 225 and 0 (1920x1080, 1024x576, 1280x720,
1600x900) to 0 at each. At 1024x576 her plate now goes on her other side,
below and right of her. At 1920x1080 and 1280x720 the title card blocks the
label's other three places, so "HIGH 40 m" is hidden while the card is up
(265 frames at each, before 55 and 10; the ring stays, and so does the HUD's
HIGH readout), and shown again once it goes, with no flicker between. `tests/test_scenes_eruption.py`
pins it at 1920x1080. To reverse: drop the `caldera_box` lines at the end of
`draw_marks` and pass no labels to `_spot`.

**To reverse.** Delete the two `decals` lines in `Overlay.draw` (leaders are
drawn over the decals again), and in `_site_callout` pass `left=True` and
drop `edge`, `cross` and the lander box (the old placement), and draw the
leader to the place itself instead of `stop_above`'s end.

## 85. A card that flies the flight again by itself stays up long enough to read

**Decision.** The hint cards that restart their flight by themselves (a
missed abort, a landing place gone by in orbit: `AUTO_RETRY_REASONS`) stay
up for their reading time, by reason (`AUTO_RETRY_READ_S` in
`game/scenes/story_director.py`): 7 s each, after the puff of smoke
(`FAIL_CARD_AFTER_S`, 1 s), so the flight restarts 8 s after the failure
(`auto_retry_after`). The time is the reason's longest hint read at the
radio's own pace (`line_seconds`: 1.4 s and 16 characters a second), with the
key words of the keyboard, a PlayStation pad and an Xbox pad: Red Dust's
"Past the base. ... Triangle when the base is just ahead." is 7.0 s, Frost
Morning's last-chance card ("... press D-pad up at once.") 6.9 s. The card's
countdown bar (`auto_retry_left`) is full as the card shows and empty as the
flight restarts; before, it began at 70 % and ran out in 2.5 s. `R`, Space or
Enter still retry sooner.

**Why.** Every card was up 2.5 s (`AUTO_RETRY_AFTER_S` 3.5 s less the 1 s
before it shows) for text that takes 6 to 7 s to read, so it was gone before
a first pilot had read it, and with it the one thing to do differently. For
Frost Morning that is the last chance before the lost ending. The story clock
holds while a card is up (entry 82), so the longer card costs no clock, only
run time, 4.5 s a card: `io_late`, which lets the camp go by three times,
now takes 4:26 (4:12 in entry 83), and Frost Morning's `frost_lost`, one
missed card, 4:01 (3:56 in `docs/STORY.md`'s table), `STORY SMOKE OK`. The
route budgets (`tests/test_story_stories.py`) count no cards and are
unchanged.

**Consequence.** `tests/test_story_auto_retry.py` checks every hint a
self-restarting card can show (the general one, each quest's own, by step,
and `FAIL_HINT_AGAIN`) on every device against its reason's time, so a
longer hint needs a longer time. A new self-restarting reason is a row in
`AUTO_RETRY_READ_S`.

**To reverse.** Set both rows of `AUTO_RETRY_READ_S` to 2.5 (the old 3.5 s
after the failure); the bar then starts full instead of at 70 %. Delete the
two reading tests of `tests/test_story_auto_retry.py`.

## 86. A grounded lander stays put when any story clock runs out

**Decision.** When a story clock runs out mid-flight (Red Dust's storm,
Frost Morning's dawn before the meeting, Round Before Tea's tea, Marmalade
waking on Warm Ground), a rocket touching the ground or standing on it stays
where it is through the hold before the next scene: its engine is cut, any
autopilot lets go, and its steering help turns to UP, at 1x
(`game/scenes/story_hold.py`, `clock_out`). Every frame of that hold is
watched (`keep`), so a lander still in the air as the clock runs out, and
settling onto its legs in the hold with its engine on, stays put from the
touch. A rocket in the air is left as it was (Warm Ground's pull-up, entry
70, still flies its descent). A flying autopilot is left to fly: `keep`
does nothing while one is set and not yet done (`flying_itself`), so
Warm Ground's pull-up, set going at the clock out for a lander low and
sinking fast, flies on though the legs touch for a frame before it stops
the fall (at 0.4 m and 3 m/s it climbs to 30 m, as Lark's "Pull up, pilot"
and the ending's "Circle up there" say; held at the touch, it sat on the
ground for the whole 7 s hold). A pull-up that runs dry is done and the
flight scene lets it go, so a lander too dry to climb clear stays put once
it comes down. `stay_put`, `on_the_ground` and
`STAY_PUT_STEERING` moved from `eruption_hold.py` to `story_hold.py`, and
`eruption_hold` and `eruption_flight` keep them by name. The director calls
it in two places (`StoryDirector.update` at the clock out, `_leaving` while
the outcome is `interrupted`).

**Why.** Entry 83 did this for Warm Ground's descent only, as Lark's "Stay
put, pilot. Engine off." The director's own hold did nothing for a rocket
on the ground, and the pilot's hands are off in it (the keys and the throttle
are locked where they were: `flight_controls._story_locked`), so a throttle
left on carried on for the whole 3.5 s. Measured through the real App
(hidden, 1024x576; scratch pilots with W held through a `get_pressed`
stand-in): Red Dust's lander touching down with W held, 46 % at the touch,
the storm out that frame, lifted 7.8 m on HOLD, or 1.8 m and cartwheeled on
RETRO; Z pressed on the climb, the lander still standing, as the storm came
climbed 40 m; Frost Morning's Sample Kettle lit on the pad as dawn ran out
climbed 113 m, and the tutorial's rocket 19 m. Then the next scene told it
as never having left the ground (Red Dust's "We sit it out", Frost
Morning's too late, the tutorial's tea). Now each stands
on its legs through the hold: no rise over 0.05 m, no tilt over 2 degrees
(a lander sliding sideways at the touch still tilts as the ground turns it,
14 degrees at 0.6 m/s, as before).

**Consequence.** `tests/test_story_hold.py` touches down with 1.5 times the
hover throttle as the clock runs out (Red Dust's descent on RETRO and HOLD,
Round Before Tea's home flight, Frost Morning's cold soak), lights the
engine to full on the frame it runs out (Red Dust's climb and hop, the
cold soak, the tutorial's climb), brakes late in the air so the touch comes
in the hold, and checks a rocket in the air is left alone; on Warm Ground,
a pull-up whose legs touch once still climbs over 10 m, and one that runs
dry and comes down in the hold stays put. The story
smoke's new run `red_grounded` flies Red Dust's descent with the pilot's
own W held from 0.6 m and runs the storm out as the legs first touch, and
checks every frame of the hold (never 0.3 m up, never 8 degrees over, the
engine off): Snug, 1:59. A late liftoff, the rocket already off the ground
when the clock runs out, still climbs through the hold as before.

**To reverse.** In `StoryDirector.update` delete the
`story_hold.clock_out(scene)` line, and in `_leaving` the
`story_hold.keep(self.scene)` lines; Warm Ground's descent keeps its own
`stay_put` through `eruption_flight.clock_out`. Delete
`tests/test_story_hold.py` and the `red_grounded` run (with
`GROUNDED_RUNS` and `_grounded` in `tools/story_runs/red_dust.py`).

## 87. The consistency pass: what the game says matches what it does

**Decision** (2026-12-22). A read-through of the code, the scripts and the
documents for things that did not make sense. The choices it changed:

- **Leaving Mars for good fails the flight.** Red Dust's descent, hop and
  climb have `"adrift"` in `fail_on`: the climb has its own hint
  (`QUEST_FAIL_HINTS["up"]["adrift"]`), the others the general one.
- **Boarding happens where the lander stands.** After the walk (`walked` 1)
  Red Dust's `boarding` plays at the `far` backdrop (`boarding_far`), and
  the crew bring their loads on a sledge. *Snug* follows them there too
  (`snug_far`).
- **Lark's one-minute warning is the descent's only.** Warm Ground's two
  climbs no longer list `clock:warning`.
- **Warm Ground's *Lifted* cards do not say when she woke**, and
  *Sheltered* does not put the pilot in the lava tube.
- **The landing card knows a pilot back from orbit** (rule
  `home_from_orbit`), and says so when no world is left asleep.
- **The landing aid follows the canopy.** Under an open parachute the ruler
  and the flame call 6 m/s safe (`SAFE_LANDING_SPEED_CHUTE`), as the sim does.
- **The key strip on the ground says what Space does there**: "Engine on"
  after a landing (`HINTS_LANDED`), the pad's keys after `R`; and `E` on the
  pad when an escape tower is aboard.
- **`R` closes the map**, and keeps key hints the player pinned with `K`.
- **MIRROR is kept between workshop visits** (`Session.mirror`, not saved).
- **The stick that moves the workshop's pointer cannot also be a workshop
  button** on the Controls page.

**Why.** Each was the game telling the player something untrue, or a choice
that undid itself. A lander off past Mars's pull drifted until the storm and
was then told it had sat the storm out, snug at the base. Marmalade can wake
during the climb, and the card still said "Up before she woke". The warning
cut Hale's teaching lines to 0.8 s on a climb the clock does not stop. The
landing ruler called 5 m/s too fast for a rocket with no legs under a
parachute, which the sim lands safely.

**Checked** (2026-12-22): 1814 tests, the smoke, the pad smoke and all 27
story runs; the changed screens looked at in all four window sizes.
`test_leaving_mars_for_good_fails_the_flight_at_once` holds the first choice.

**Left alone, for a person to decide.** Frost Morning's records say every
flight under plus nineteen came back sooty, and the shop then waits for plus
thirteen, a morning on which flight 3 was scorched; the approved lost ending
names plus thirteen too. And `R` during the abort's three seconds starts the
launch again without counting a miss.

**To reverse.** Each is one small edit: take `"adrift"` out of the three
`fail_on` lists in `stories/red_dust.py`; drop the first line of `boarding`;
add `+ WARNING` back to the two climbs in `stories/io_eruption.py`; delete the
`home_from_orbit` rule with its wording; drop the open-parachute line in
`hud_feed.safe_landing_speed`; drop the `map_mode` line in
`FlightScene.restart`; set `self.symmetry = True` in `BuildScene`; drop the
`lstick` check in `ControlsScene.take`.
