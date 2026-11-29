# Far Lantern (working title)

A cozy 2D rocket-building and spaceflight game for a 48-72 hour game jam
whose theme is **Be Fast** ([docs/THEME.md](docs/THEME.md)). Build a little
rocket on the launch pad, fly real orbits at toy scale round a pocket-sized
Solar System against a clock, and wake up the sleeping worlds you land
on. Or play one of three short stories against a clock; the first one
teaches you to fly. Play with the keyboard and mouse, or a PlayStation or
Xbox controller. Python 3.12,
pygame-ce, moderngl, numpy. Everything on screen is drawn by code and every
sound is synthesised; the one bundled file is the pixel font Jersey 10
(`assets/fonts/`, SIL Open Font License).

**Status: the whole game runs, and no person has played it.** The menu, free
flight (workshop, launch, orbit, landing, crash, the report card, timed
goals) and story mode (all three stories, the tutorial among them, every
ending) work end to end, with the keyboard or a controller. They are
checked by 1289 headless tests, an end-to-end smoke run, a story smoke run
that plays every story to every ending and a pad smoke run with a synthetic
controller, all in hidden windows. **No human
has played it or heard it yet, and no real controller has been tried**;
read "What is rough" before trusting how it feels.

Coding agents: read [AGENTS.md](AGENTS.md) first. Everyone: the handbook in
[docs/handbook/](docs/handbook/README.md) explains the game, its
architecture and its design in depth.

## Contents

1. [Run it](#run-it)
2. [How to play](#how-to-play)
3. [Controls](#controls)
4. [Check it without a human](#check-it-without-a-human)
5. [What works today](#what-works-today)
6. [What is rough](#what-is-rough)
7. [Where things are](#where-things-are)
8. [Documents](#documents)
9. [Changing direction](#changing-direction)
10. [First things for a human to check](#first-things-for-a-human-to-check)

## Run it

```bash
# once: make the environment
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python main.py                       # play: the menu
.venv/bin/python main.py --fresh               # play as a first-time player (saves are neither read nor written)
.venv/bin/python main.py --story frost_morning # start a story at once: frost_morning, red_dust or round_before_tea
.venv/bin/python main.py --scene build         # open the workshop
.venv/bin/python main.py --preset orbit        # jump to a flight situation: pad, ascent, orbit, moon, landed, map, crash
```

Other flags: `--scene` also takes `flight`, `menu`, `stories` (the story
picker), `story` and `controls` (the Controls page); `--design NAME`
(`Starter`, `Explorer`, `Hopper`), `--seed N`, `--size WxH` (the default is
1600x900; at least 320x200), `--no-audio`. `--story` cannot
be combined with `--scene` or `--preset`. The full table is in
[AGENTS.md](AGENTS.md#4-commands) section 4.

A normal run keeps small files in `saves/`: `last_design.json` (the
rocket on the workbench and its name), `progress.json` (whether you have
launched before, the logbook, which worlds are awake, your best times, the
goal you picked, and story progress) and, once you change a control,
`controls.json`. Delete the folder to start over. Runs
with `--frames`, `--hidden` or `--fresh` keep their saves in memory.

Needs a GPU with OpenGL 3.3. Developed on macOS (Apple silicon); no other
machine has been tried. A PlayStation (DualShock 4, DualSense) or Xbox
controller can be plugged in at any time; so far only synthetic ones have
been tried (see "What is rough").

## How to play

### The menu

The game opens on the lid of a model-kit box. Behind it the real renderer
draws the rocket free flight will fly, standing on its pad.

- **0 LEARN TO FLY.** The tutorial, *Round Before Tea*: a story of about
  three minutes that teaches a first flight over the radio, one key a step
  (below). It is highlighted for a first-time player (nobody has launched
  or finished a story, the tutorial included), so `Enter` starts it; anyone
  else finds FREE FLIGHT highlighted. `0` starts it from the lid or the story
  picker.
- **1 FREE FLIGHT.** A first-time player goes straight onto the pad with a
  rocket ready and one call-out: **SPACE, Light the engine**. Anyone who has
  launched before goes to the workshop with their last rocket. The lid
  slides off while the camera eases onto the next scene's framing, so there
  is no cut.
- **2 STORY.** The story picker: one kit per story, with its run time, the
  best ending you have reached and your best time to it, and a paused run's
  clock (with **R Start over** under it). The tutorial is kit 0 there too;
  Frost Morning and Red Dust are 1 and 2.
- **C CONTROLS.** A small row above Quit. The Controls page shows every
  control in three tabs, **Keyboard**, **PlayStation** and **Xbox**, and
  opens on the tab of the device you used last. Pick a row and press Enter
  (or Cross / A), then the new key or button: a clash with another control
  swaps the two, with a note. The menus' rows, the number keys and the
  pad's pointer stick are fixed. Each tab ends with **Reset to defaults**;
  the pad tabs also have **Button pictures: Auto / PlayStation / Xbox**,
  for a pad that shows the wrong ones. Changes are saved at once. Esc,
  Backspace or Circle / B goes back to the lid.
- **Esc** quits.

### Free flight

The workshop **is** the launch pad: you build the rocket where it will
stand, under the same sky. Pick parts from the two numbered sprues on the
left and place them on the cutting mat; the decal sheet on the right shows
the rocket's numbers, the next goal and notes about anything that will fly
badly. Markers on the rocket show the centre of mass, the centre of
pressure and the thrust line. Press Enter (LAUNCH) and the camera pulls back
to the flight's first framing.

In flight, real gravity and patched-conic orbits act on a world 1 km in
radius: low orbit is 196 m up at 87 m/s, and one lap takes 87 s. A
predicted trajectory line shows where you are going. Stage with Space, hurry
time with `.`, and open a parachute with `C` if the rocket carries one (the
parachute, the sample canister and the escape tower are on the workshop's
second sprue). Eight bodies make up the home
system, a pocket-sized Solar System: the Sun, Mercury, the home world Earth
and its Moon, Mars, and the gas giant Jupiter with its moons Io and Europa.
They keep their real order and rough sizes, not their real distances.

- **The lantern.** The pilot is a small flame in a jar (part No. 1 of the
  bottom strip). It leans with acceleration, rounds into a blue sphere in
  free fall and shrinks when things look bad. It stands on a **candle** that
  burns down with the goal clock.
- **Waking worlds.** Every world but Earth and the Sun starts dormant: grey,
  dim and unlit. Landing on one wakes it (Jupiter, which has no ground, wakes
  shortly after Io or Europa does). Woken worlds stay awake across flights
  and boots.
- **The flight card.** A crash slows the world for 1.3 s, then a card slides
  up with a probable cause, a real hint and the title your rocket has
  earned. A landing gets the same card as a celebration. A flight that can
  only drift away gets one too.

### Timed goals (Be Fast)

Every free flight is timed against a goal. The clock starts at liftoff from
the home pad and counts simulated seconds, so time warp counts: warping is a
way of being quick. The clock decal top right shows the time and the par;
the candle burns down to an ember after two pars.

| Goal | What counts | Par | Tier 2 ("Nippy") | Tier 3 ("Like a shot") |
|---|---|---|---|---|
| Round Earth | reach orbit round Earth | 1:00 | 0:40 | 0:25 |
| Home again | go above the air, then come to rest upright within 100 m of the pad | 1:00 | 0:40 | 0:30 |
| Land on the Moon | come to rest upright on the Moon | 20:00 | 15:00 | 12:00 |
| Wake a world | a world wakes (offered while the Moon or Mars sleeps; timed against the quicker landing) | as that landing | | |
| Land on Mars | come to rest upright on Mars | 12 h | 9 h | 8 h |

Mars is a long trip: leave when Mars is an eighth of the way round ahead of
Earth. The first window opens about 20 minutes (on the clock) into a new
flight; wait for it on the pad, since time warp works there and the goal's
clock starts at liftoff.

Pick the goal on the workshop's decal sheet with `G` or its arrows; with no
pick, the first goal not yet met is timed. Every goal met on a flight is
timed and can set a personal best, which is saved. The numbers are
`GOAL_TIMES` in `game/content/tuning.py`; the goals are `GOALS` in
`game/content/goals.py`.

### Story mode

Three stories, each at most about five minutes for someone new to it, each
against a clock that runs only while you fly: it holds while people talk, so
you can read at your own pace (warp spends it, except in the tutorial, whose
flights count real seconds so that its lesson in faster time does not spend
the clock).
Running out of time changes the ending; it never ends the game, and nobody
dies on screen. Scenes are dialogue over a backdrop; flights use a
ready-made rocket (there is no workshop in a story). A story put down with
Esc is saved and resumes at the start of its beat when you pick it again;
the picker's **R Start over** begins it again from the top. The clock decal
is put away once an ending plays, and stays away through the credits. The
story card shows the time of this run and the best time to the ending you
reached; it stamps **NEW BEST** only for the story's best ending (Held,
Rescued, Home for Tea), never for the second-best one. The keys named
below are the keyboard's defaults: every line, call-out and card names the
key or button of the device you are using, and follows any change made on
the Controls page.

- **Round Before Tea** (clock **TEA IN 03:30**), the tutorial, kit 0. Your
  first flight, taught over the radio, in Frost Morning's world some while
  before the big launch: Tallow, the old seal engineer, teaches; Gauge, the
  weather keeper, reads out the numbers. Fly once round Earth and home before
  the tea is poured, in a small gentle rocket on legs with a parachute (the
  *Teaspoon*). Each flight's steps are its objectives, one key a step, each
  ticked on the real event and each with its own call-out pointing at the
  rocket. A key on a call-out means press it now: until then the plate has
  no key and says what it waits for ("Wait for HIGH 240", "Coast to the
  top"). *Up and Round*: `Space` to light the engine, `A` or `D` to lean
  over 25 degrees, `X` once HIGH passes 240 m, `T` until the steering help
  says PROGRADE (the box ticks once the nose has come round), `.` for faster
  time (it slows itself again just before the high point), and `Z` at the
  top until the orbit closes. *Down for Tea* starts in a 280 m orbit with
  the tank 30 % full: `T` until RETRO, `Z` until the line dips into the air,
  `X`, `C` for the parachute (the steering help goes to HOLD as it opens),
  `W` below 40 m until the box ticks at 20 % throttle, and land slower than
  6 m/s. A key left unpressed brings one radio line that says how, sooner in
  the climb (1.5 s for the `X`) than in orbit. A crash, a hard landing,
  coming back down on the climb or leaving Earth's pull shows the hint card,
  worded for the step in hand, and `R`. Down in time: **Home for Tea**. If the tea comes first, the flight
  ends and Tallow calls you in (**Tea First**): "We'll finish after".
- **Frost Morning** (clock **DAWN IN 02:30**). On Earth the biggest rocket
  anyone has built, the Long Lantern, is to launch at dawn on the coldest
  morning anyone can remember, taking Captain Votive, Ember and Moss to wake
  Europa. You are the newest apprentice in the booster shop, a lantern-folk
  flame in a jar like everyone else; Tallow shows you how a booster's joints
  are sealed, on a captioned three-panel diagram. First the Cold Joint Test,
  one call-out a step: fly the Sample Kettle (a tenth of a tank) and its
  pressurised test joint above Earth's air (140 m), hold it there for the
  cold soak while Gauge pulses the pressure, then open the parachute (`C`)
  and land within 200 m of the pad, slower than 6 m/s. The seal comes back
  stiff. A failed test can be flown again (`R`) or left (`G`); then the
  meeting has no seal. At the meeting Director Sconce opens with the chart
  of the damaged flights only; answer with Gauge's chart of every flight,
  the stiff seal in meltwater, and Tallow. The dawn clock runs only while
  you fly the test, and the meeting stops it. Make the case well and the
  launch waits for the afternoon, which you watch (**Held**). Make it
  badly, or let dawn come during the test, and it flies at dawn: a plume
  shows at a booster and
  you have about three seconds to fire the escape tower (`E`), then the
  parachute (`C`) (**Pulled Away**: the rocket is lost, nobody is). The
  story is fictional and carries the real lessons of the 1986 Challenger
  loss; the only mention of the real event is a short dedication in the
  credits.
- **Red Dust** (clock **STORM IN 03:45**). Mars, an invented 2042. A dust
  storm is coming and the base's ascent engine will not light. Come down from
  orbit and land within 100 m of the base (an edge tag points to it when it
  is off screen). A tall beacon marks Mars Base, with its distance on the
  call-out; brackets on the ground mark the 100 m either side; a mark shows
  where your path meets the ground, and lights up inside the brackets; and
  a dashed purple line shows a good way down from orbit. Take the crew
  aboard (and, perhaps, Pip's first Mars rock, 5 kg more to lift), and climb back to orbit
  before the storm arrives (**Rescued**). A
  bump that knocks the lander's engine off fails the flight, and the hint
  card offers `R`; a landing too far away or a little hard is only a radio
  line (hop over, or `R`). The climb starts with the engine off, the
  steering help on hold and the tanks 70 % full. If the storm gets there
  first, everyone rides it out snug inside the lander (**Snug**). Earth
  keeps calling, twenty minutes behind.

The plan behind the stories is [docs/STORY.md](docs/STORY.md); every beat
and ending is told in
[docs/handbook/explanation.md](docs/handbook/explanation.md) sections 11 to
13.

## Controls

Every control is an action in one table of controls (`game/input/`). The
keys and the PlayStation and Xbox buttons below are the defaults; the
Controls page (`C` on the menu lid) changes them. The tables are printed
from `game/input/defaults.py` by `tools/controls_table.py --markdown`: paste
them in again after changing a default. Each place asks its own table, and
a card that is up is asked first.

The last device used decides what every hint shows. A pad's button, or a
stick or trigger pushed past half way, switches every key strip, call-out,
card, workshop label and key word in a sentence to that pad's buttons. Any
key, a mouse click or the mouse wheel switches back. Mouse movement and a
resting stick never switch. On a pad the left stick steers by how far it
leans, and the triggers move the throttle by how hard they are pulled; in
the workshop, R2 / RT launches when pulled fully. A pad whose name is
neither PlayStation nor Xbox uses the Xbox buttons and pictures.

### Everywhere (the App)

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Esc` | Options | Menu | A scene uses it first (a held part, a card, the picker). On the menu: quit. In flight or the workshop: twice within 2.5 s for the menu |
| `F3` | - | - | Frame times |
| `F12` | - | - | Save a PNG into the project's captures/ |

### Flying

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Space` | Cross | A | On the ground with the engine idle: light the engine. Otherwise: let go of a stage |
| `A`, `Left` | Left stick left, D-pad left | Left stick left, D-pad left | Steer left (the nose turns to the left) |
| `D`, `Right` | Left stick right, D-pad right | Left stick right, D-pad right | Steer right |
| `W`, `Left Shift`, `Right Shift` | R2 | RT | Throttle up (hold; slow near zero) |
| `S`, `Left Ctrl`, `Right Ctrl` | L2 | LT | Throttle down (hold) |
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
| `H` | R3 | RS | Hide or show the HUD |
| `F1` | L3 | LS | Hide or show the key strip |
| `R` | not set | not set | Strike a match: back to the pad with the same rocket (in a story: this flight again) |
| `B` | not set | not set | Back to the workshop with the rocket that was launched (nothing in a story) |

### The flight card (asked first while it is up)

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Space`, `Enter`, `keypad Enter` | Cross | A | After a landing, or adrift: put the card away and carry on |
| `R` | Triangle | Y | Fly the same rocket again |
| `B` | Circle | B | Back to the workshop |

### A story flight's hint card (asked first while it is up)

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `R`, `Space`, `Enter`, `keypad Enter` | Cross | A | Try the flight again |
| `G` | Square | X | Go on without it (only where a flight is skippable) |

### The story card

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Enter`, `keypad Enter`, `Space` | Cross | A | Back to the story picker |
| `R` | Triangle | Y | Play the story again from the top |

### The workshop

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `1`-`9`, `0` (number row or keypad) | not set | not set | Pick a part on the first sprue (Shift with the number row: the second sprue) |
| not set | L1 | LB | The previous part on the sprue |
| not set | R1 | RB | The next part on the sprue |
| not set | Left stick | Left stick | Move the pointer |
| not set | Cross | A | Click; hold to drag |
| not set | Circle | B | Remove the part under the pointer, or put the held part away |
| `M` | Square | X | Mirror symmetry on and off |
| `Tab` | Triangle | Y | Roll a new name |
| `G` | Create | View | The next free-flight goal to be timed against |
| `Enter`, `keypad Enter` | R2 | RT | LAUNCH, if the design can fly; otherwise the reason shakes |

### The menu and the story picker

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `0`-`9` (number row or keypad) | not set | not set | Pick the kit with that number (0: LEARN TO FLY, 1: FREE FLIGHT, 2: STORY; on the picker, a story) |
| `Up`, `W`, `Left` | D-pad up, Left stick up | D-pad up, Left stick up | Move the selection up |
| `Down`, `S`, `Right`, `Tab` | D-pad down, Left stick down | D-pad down, Left stick down | Move the selection down |
| `Enter`, `keypad Enter`, `Space` | Cross | A | Do the selected item |
| `Backspace` | Circle | B | On the picker: back to the lid |

### The story picker

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `R` | Triangle | Y | When a run is paused: start that story over |

### Story scenes

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Space`, `Enter`, `keypad Enter` | Cross | A | Show the whole line, then go on |
| `1`-`9` (number row or keypad) | not set | not set | Pick a choice |
| not set | D-pad up | D-pad up | Highlight the choice above |
| not set | D-pad down | D-pad down | Highlight the choice below |

### The Controls page

| Keyboard | PlayStation | Xbox | Does |
|---|---|---|---|
| `Left` | L1 | LB | The tab to the left |
| `Right` | R1 | RB | The tab to the right |

### The mouse, and what the tables leave out

- **The menu.** A click picks a kit. `C` on the lid opens the Controls
  page. On the lid, `Esc` quits; on the picker, it goes back to the lid.
- **The workshop.** Left click picks a part on a sprue, places it on the
  mat or presses a button; right click removes the part under the cursor
  (off the mat: puts the held part away). The buttons: STARTER, EXPLORER
  and HOPPER load a starter rocket, CLEAR clears the mat, MENU goes back to
  the menu, the die rolls a new name (the mark number is kept) and the goal
  arrows pick the goal. `Esc` puts the held part away. The number keys pick
  parts on the first sprue (pod, short tank, tall tank, Bell engine, Wick
  engine, booster, decoupler, girder, nose cone, fin), and `Shift` with
  `1`-`4` on the second (landing leg, parachute, sample canister, escape
  tower). They follow the order on screen (categories, then
  `PALETTE_ORDER` in `game/sim/parts.py`), so a new part can move them. On
  a pad, point at a part instead, or step along the sprue with L1 / R1.
- **Flying.** The mouse wheel zooms. The key strip on the bottom edge shows
  by itself in the first three flights of a run and folds away about 20 s
  after liftoff; `F1` brings it back and keeps it up, map view too. It does
  not list `C` or `E` in free flight, since no starter rocket carries a
  parachute or a tower; story flights show them as call-outs when the step
  needs them.
- **The flight card** ignores keys for its first 0.35 s. `Esc` also puts
  it away (after a crash: to the workshop).
- **Story scenes.** A click shows the whole line, then goes on, or picks a
  choice. On a pad, the highlighted choice shows the south button (Cross /
  A). `Esc` saves the run and goes to the story picker in one press.
- **Story flights.** The flying keys work as in free flight, but `B` does
  nothing. `R` flies this flight again from its start (not in a flight you
  only watch); it has no pad button, so on a pad a line says "R on the
  keyboard". `Esc` twice saves the run and goes to the story picker. A
  missed abort restarts by itself.
- **The Controls page.** Up and Down (or the D-pad) pick a row, `Enter`
  (Cross / A) changes it, and `1`, `2` and `3` pick a tab. A row waits 5 s
  for the new key or button; `Esc` cancels on the Keyboard tab, and
  Options / Menu on a pad tab. `Esc`, `Backspace` or Circle / B goes back to
  the lid.

## Check it without a human

Run these from the project root. Never point `--out` into the project.

| Command | What it does | Success | Time |
|---|---|---|---|
| `.venv/bin/python -m pytest tests -q` | Every headless test (59 files) | `1289 passed` (the count grows) | 30 to 60 s |
| `.venv/bin/python tools/smoke.py --out /tmp/fl_smoke` | The free-flight loop in one hidden window: menu and picker, workshop clicks, launch, autopilot to orbit, warp with the map, a landing that wakes a moon, a crash, `R`, `B`, the saved design reloads. 18 PNGs; save files in `<out>/saves` | `SMOKE OK`, then a frame-time table per stage | 25 to 50 s |
| `.venv/bin/python tools/story_smoke.py --out /tmp/fl_story` | All three stories through the real scenes with scripted players: `frost_held`, `frost_pulled`, `frost_too_late`, `red_rescued`, `red_snug`, `tea_home`, `tea_out`. A timed run over 5 minutes fails, and `tea_home` over 4 | one line per beat, one line per run, `STORY SMOKE OK` | 2 to 5 min |
| `.venv/bin/python tools/pad_smoke.py --out /tmp/fl_pad` | The game played with a synthetic PlayStation pad from posted controller events: the menu, lighting the engine and steering, the crash card, a part placed in the workshop, a story line and a choice, a story call-out, the story card, unplugging. 11 PNGs with the pad's pictures; `--style xbox` for an Xbox pad | one line per stage, `PAD SMOKE OK` | 7 s |
| `.venv/bin/python tools/controls_table.py --markdown` | The controls tables below, from the default bindings | the tables | instant |
| `.venv/bin/python tools/story_lint.py` | Parse and lint every `.story` script | `story lint: 3 script(s), no problems` | instant |
| `.venv/bin/python tools/shots.py --out /tmp/fl_shots` | One PNG per preset plus the workshop, the menu and the story picker, each through `main.py` in its own hidden process, and a contact sheet | `ok NAME` lines and an average CPU per frame | 25 to 35 s |
| `.venv/bin/python main.py --preset orbit --frames 120 --hidden --screenshot /tmp/orbit.png` | One situation, one frame | `saved PATH`, then a timing line | 3 s |
| `.venv/bin/python main.py --preset crash --frames 480 --hidden --screenshot /tmp/card.png` | The crash card, settled | as above | 5 s |
| `.venv/bin/python main.py --story red_dust --frames 300 --hidden --screenshot /tmp/story.png` | A story's first scene | as above | 4 s |

A run with `--frames` or `--hidden` is silent, repeatable (fixed 1/60 s
frames, fixed seeds, the same generated rocket name) and keeps its saves in
memory, unless `FAR_LANTERN_SAVES` is set in the environment. `--hidden`
and `--screenshot` need `--frames`. F12 is the exception to "never writes
the project": it always writes into `captures/`, so scripts use
`app.save_frame(path)`. Each module also has a showcase tool in `tools/`:
`render_showcase.py`, `parts_sheet.py`, `ui_sheet.py`, `audio_check.py` and
`sim_report.py`. Check pictures at 1600x900 (the default), 1280x720,
1024x576 and 1920x1080 (the interface's pixel grid changes between them).
To drive the game from your own script (post keys, hold keys, click the
workshop, plug in a controller), see
[AGENTS.md](AGENTS.md#7-driving-the-game-from-a-script) section 7 and
[game/scenes/README.md](game/scenes/README.md#driving-the-game-from-a-script).

## What works today

- **The menu.** A model-kit box lid, keys and mouse, box art drawn by the
  real renderer, an ease rather than a cut into free flight, kit 0 (LEARN TO
  FLY) highlighted for a first-time player, a side panel that packs itself
  tighter when the kits do not fit (1024x576), the story picker with run
  times, endings, bests, pausing and "Start over", and a small CONTROLS row
  (`C`).
- **Controllers.** PlayStation and Xbox pads, plugged in or pulled out at
  any time, with a note either way. The last device used decides every key
  hint: the flight's key strip, the call-outs, the cards, the workshop's
  labels, the menus and the key words in sentences ("Cross lights the
  engine"). Button pictures are drawn in code in the kit's style, with no
  maker's logo. The workshop has a stick-driven pointer. A button or
  trigger held across a scene change counts only once it is let go, so a
  trigger pulled to launch does not arrive held in flight.
- **The Controls page.** Every control in Keyboard, PlayStation and Xbox
  tabs, each changed in place (a clash swaps the two), with Reset and a
  Button pictures choice; saved at once.
- **The workshop.** Fourteen parts on two numbered sprues, mirror symmetry,
  a ghost of the held part, live mass, thrust-to-weight, delta-v, height and
  stages, markers for the centre of mass, the centre of pressure and the
  thrust line, numbered notes with leaders to the parts they mean, three
  starter rockets, generated names ("Patient Kettle Mk II"; the mark goes up
  when a flown design is changed) and the goal picker. The design is saved
  on every change; a rocket handed over by `--preset` or `--design` is not
  saved until you edit it, so your own rocket is never replaced.
- **Flight.** Real gravity and patched-conic orbits at toy scale, a
  predicted trajectory, staging, boosters, drag that makes fins work, the
  steering help, landing legs, part-by-part damage, a parachute, an escape
  tower, two-tier time warp, and one continuous zoom from the pad to the
  whole solar system: a pocket-sized Solar System with real names, from
  the Sun and Mercury out to Jupiter, Io and Europa.
- **Be Fast.** Five timed goals with measured pars and three tiers, up to
  Land on Mars (par 12 hours, measured with an interplanetary autopilot),
  the clock decal, splits, saved personal bests and the candle.
- **The hook.** The lantern flame as an instrument, and worlds that wake
  when you land on them and stay awake.
- **Failure that teaches.** Thirteen prioritised "probable cause" rules for
  a crash plus a fallback, six endings for a landing, an "adrift" ending for
  a flight that can only drift, each with two phrasings, a real hint and an
  epithet; firsts; one of four stamps.
- **Story mode.** Three stories in plain-text `.story` scripts, run by a pure
  story engine (parser, runner, flow, quests, records, a lint that also
  plays every meeting path) and a story director inside the flight scene:
  objectives, radio lines, a kind hint card and retries, crewed launches on
  autopilot, clocks that hold while people talk, Frost Morning's guided
  Cold Joint Test and a meeting where you answer Sconce's chart, an
  injected seal leak with a three-second abort window, Red
  Dust's storm drawn as the clock, edge tags for the storm and the base
  when they are off screen, Mars Base's landing guide (a beacon with its
  distance, landing-zone brackets, a touchdown mark and a dashed purple
  line down from orbit), a second solar system for Mars, lantern and
  helmet portraits, an evidence board, a captioned seal diagram, and a
  synthesised murmur voice per
  character. In a story flight only the answers to your own keys and a few
  flying warnings come up as toasts; the radio and the objectives tell the
  rest.
- **The tutorial.** *Round Before Tea* teaches a first flight as a story:
  twelve steps over two flights, each ticked on the real event or state (the
  lean, the steering help's mode with the nose come round, the engine cut
  with the high point clear of the air, faster time, the line dipping into
  the air, a touch of throttle under the canopy), each with its own call-out
  that shows its key only when pressing it is right, and a radio line from
  Tallow or Gauge when a key is due and not pressed. Its clock counts real
  seconds, and its faster time stops itself just before the high point, and
  whenever the engine is lit, so every burn is made at normal speed.
- **The interface.** Pixel art in one visual world, *Sprue and Decals*
  (plastic model kits), drawn on one integer pixel grid: 2 screen pixels per
  pixel at 1600x900 (the default window), 1280x720 and 1024x576, 3 at
  1920x1080. The flight HUD keeps to
  the edges: the key hints ride on the bottom strip and fold away, toasts
  and the title card step clear of the rocket and its markers, and the HUD
  slides off its edges when the flight card comes up.
- **Look and sound.** An HDR moderngl pipeline (shader-painted worlds,
  atmospheres, bloom, particles, lit sprites) at about 2 to 3 ms of CPU per
  frame at 1280x720, and a fully synthesised soundscape whose orbit tones
  resolve into a chord when your orbit closes.
- **Saves.** The rocket and its name, the logbook, awake worlds, goal
  bests, the chosen goal, story progress and changed controls. A bad save
  file never stops the boot.

## What is rough

Honest list. More detail is in the module READMEs,
[docs/ROADMAP.md](docs/ROADMAP.md) and
[docs/handbook/tocome.md](docs/handbook/tocome.md) section 11.

- **Nobody has played it or listened to it.** Control feel, camera pacing,
  difficulty, reading speed and every sound are unverified by a person. No
  script has opened a visible window, used a real mouse or played sound.
- **No real controller has been tried.** The pads are checked with
  synthetic controller events only. A person should plug in a PlayStation
  and an Xbox pad, check the buttons and pictures both ways, unplug one, and
  change a control and restart to see it kept. macOS may ask for
  input-monitoring permission for some pads. There is no rumble, light
  bar, touchpad or pause sheet.
- **Story run times are scripted, not human.** The story smoke spends an
  estimated reading time per line and flies with autopilots where hands
  would be. The clocks run only in flight, so reading costs nothing and
  no story has a hard five-minute cap: Frost Morning's clock bounds only the
  flying before the meeting, so a slow reader, or a player who misses many
  aborts, can run long.
  Nobody has flown Red Dust's landing or climb by hand.
- **The tutorial was tuned against a scripted novice, not a person.** Its
  lean (25 degrees), the 240 m high point before `X`, the stop in faster time
  and the touch of `W` under the chute were set by flying grids of early and
  late key presses in the sim (169 of 180 mixes reached orbit), and by
  scripted pilots who press each call-out's key 0.5 to 2 s after it shows.
  The smoke's scripted run takes about 1:37; a first-time player is expected
  to take about 3 minutes. Two timings are tight: `X` more than about 2.5 s
  after HIGH passes 240 sends the Teaspoon out of Earth's pull (the hint card
  says so), and letting go of `W` much more than a second after its box ticks
  makes it hover until the tank is dry.
- **The gentle way home is half there.** The parachute exists and story
  flights use it, but no starter rocket carries one and free flight's key
  strip does not show `C`. A Starter returning from orbit needs about 110 m/s
  of braking with perfect timing; a hand-flown orbit leaves about 85.
- **No slow-time assist** (`,` only steps back down to normal time); the
  only slow motion is after a crash.
- **Reaching orbit has no card of its own**, only a toast and a chord. Its
  "first" shows on the next card.
- **`B` and `R` act at once**, with no "are you sure?". Esc asks twice.
- **No pause, no settings, no window resize, no text entry** (names are
  rolled, not typed), no music, no About page. The tutorial
  teaches flying only: nothing yet teaches the workshop or the map. These
  are planned in [docs/handbook/tocome.md](docs/handbook/tocome.md).
- **The interface was being polished** when this was written. The key
  hints became a strip on the bottom edge, toasts and the title card keep
  clear of the rocket, and the HUD slides away for the flight card. Still
  open: at 1024x576 the top left is crowded at the first title (the world
  tag, a three-line toast and the title card nearly touch), and the
  liftoff exhaust touches the key strip. Check today's pictures rather than
  trusting a description.
- **Scene changes cost about 0.13 s** (first-use baking and a garbage
  collection), on frames where nothing moves.
- **Some modules are over the ~400-line guide** (for example
  `game/ui/kit.py`, `game/scenes/flight.py`, `game/content/strings.py`).
- **The jam rules have not been read.** If code written beforehand is not allowed, this repository is a
  rehearsal and a reference.

## Where things are

```
main.py                 entry point and command-line flags
AGENTS.md               instructions for coding agents (CLAUDE.md imports it)
game/app.py             window, GL context, main loop, scene registry and switching, Esc
game/config.py          cross-module numbers and the eight feature switches
game/theme.py           colour and font roles (Sprue and Decals)
game/visuals.py         how a world looks (shared by the sim and the renderer)
game/saves.py           the small JSON save files (the design, progress, the controls)
game/sim/               bodies, orbits, vessels, parachute, escape, failures, world clock, missions (pure: no pygame)
game/render/            moderngl pipeline, shaders, camera, particles
game/art/               procedural rocket-part sprites
game/ui/                the pixel kit, HUD, workshop, cards, menu lid, dialogue, portraits, evidence board,
                        button pictures, the Controls page
game/input/             the table of controls: actions, default keys and buttons, the pads, the last device used
game/audio/             synthesised sound and the story murmur
game/content/           the hook, goals and the clock, the flight report, names, nearly every string
game/content/story/     the story engine, the three stories and their .story scripts (pure: no pygame)
game/scenes/            menu, workshop, flight, story scenes, the story director, the Controls page: where the modules meet
assets/fonts/           Jersey 10 and its licence (the only bundled file)
tests/                  pytest, headless
tools/                  smoke tests (free flight, stories, a pad), showcases, the story lint, the sim report, the controls table
docs/                   the documents below; docs/handbook/ explains everything in depth
```

## Documents

| Read | For |
|---|---|
| [AGENTS.md](AGENTS.md) | The working instructions for any coding agent: commands, rules, checking pictures, working beside other agents, what done means |
| [docs/handbook/README.md](docs/handbook/README.md) | The handbook's index and a reading order for each role |
| [docs/handbook/explanation.md](docs/handbook/explanation.md) | The game screen by screen, and every story beat by beat |
| [docs/handbook/architecture_advanced.md](docs/handbook/architecture_advanced.md) | How every major system works, down to the functions |
| [docs/handbook/design.md](docs/handbook/design.md) | Every design choice and why |
| [docs/handbook/tocome.md](docs/handbook/tocome.md) | The features to come, written for an agent to pick up |
| [docs/DESIGN.md](docs/DESIGN.md) | The original brief: pillars, hook, tone |
| [DESIGN.md](DESIGN.md) (at the root) | The visual system's reference: the Sprue and Decals tokens and components. The handbook's README says which of the three "design" documents is which |
| [docs/THEME.md](docs/THEME.md) | The jam theme, Be Fast, and what it changed |
| [docs/STORY.md](docs/STORY.md) | Story mode: the plan, the three stories, the line we hold |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Module ownership, conventions, the frozen interfaces between modules |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Why things are the way they are, and how to undo each choice |
| [docs/ROADMAP.md](docs/ROADMAP.md) | The jam plan, what is done, the cut lines, and what the review left for later |
| [docs/PHYSICS.md](docs/PHYSICS.md) | The simulation model, its numbers, how to retune |
| [docs/GRAPHICS.md](docs/GRAPHICS.md) | The render pipeline and the interface's pixel grid, their knobs and their cost |
| [docs/IDEAS.md](docs/IDEAS.md) | The bank of alternative hooks, with realistic costs |
| [docs/research/README.md](docs/research/README.md) | The raw planning-day research |
| [PRODUCT.md](PRODUCT.md) | The product facts the interface redesign worked from |
| [game/scenes/README.md](game/scenes/README.md) | The scenes, the session, the camera, the report, presets, driving the game from a script |
| [game/content/README.md](game/content/README.md) | The hook, the goals and the clock, the report rules, names, strings |
| [game/content/story/README.md](game/content/story/README.md) | For writers: the `.story` format, voice guides, the line we hold |
| [game/ui/README.md](game/ui/README.md), [game/art/README.md](game/art/README.md), [game/audio/README.md](game/audio/README.md), [game/render/README.md](game/render/README.md) | Each module's own notes |

## Changing direction

The game was built to bend. After any of these, run `pytest`,
`tools/smoke.py` and, if story mode could be affected, `tools/story_smoke.py`
(see above). The handbook's recipes
([architecture_advanced.md](docs/handbook/architecture_advanced.md#20-recipes-for-common-changes)
section 20) list every file for each.

| To | Change |
|---|---|
| Switch a feature off | in `game/config.py`: `HOOK_AWAKEN` (every world starts awake), `HOOK_LANTERN` (no flame, no jar), `FLIGHT_CLOCK` (no timed goals, no clock, no candle), `FLIGHT_REPORT` (no slow motion or card; toasts only), `COLD_OPEN` (FREE FLIGHT always opens the workshop), `STORY_MODE` (no STORY and no LEARN TO FLY on the menu), `TUTORIAL` (no kit 0 on the lid or the picker; the menu as it was before the tutorial), `CONTROLLER` (the keyboard and mouse only; no controller code starts). `tools/smoke.py` prints `SMOKE OK` with any or all of them off, and pytest passes with no failures (tests for a switched-off feature skip; measured 2026-11-28 with `TUTORIAL`, `STORY_MODE`, `FLIGHT_CLOCK` and the first seven all off, before `CONTROLLER` existed; `CONTROLLER` off alone was measured later: 1270 passed, `SMOKE OK`) ([AGENTS.md](AGENTS.md#the-feature-switches) section 4) |
| Swap the hook | `game/content/`, plus the call sites and small pieces in the scenes, sim, art, ui, render and audio listed by file and function in [game/content/README.md](game/content/README.md#swapping-the-hook) |
| Reword anything | `game/content/strings.py`, except: part names and descriptions (`game/sim/parts.py`), world names (`game/sim/system_gen.py`), the workshop's placement, launch and warning sentences (`can_place`, `validate` and `stats` in `game/sim/design.py`), the UI's default labels (`LABELS` in `game/ui/style.py`, overridable through `strings.HUD_LABELS` and `strings.BUILDER_LABELS`), story dialogue (`game/content/story/scripts/*.story`) and story labels (`game/content/story/text.py`). A sentence names a key as a key word, `{key:ACTION}`, never a bare key: how each key and button is said is `strings.KEY_WORDS` and `strings.PAD_WORDS` |
| Change a default control | the action's keys or pad buttons in `game/input/defaults.py` (a new action also goes in `game/input/actions.py` and `strings.ACTION_LABELS`); then paste `tools/controls_table.py --markdown` into "Controls" here. The pads' dead zones and thresholds are `game/input/tuning.py` |
| Re-skin | the `Theme` in `game/theme.py` (the active one is `SPRUE_AND_DECALS`); world palettes in `make_visual` in `game/visuals.py`; exhaust, smoke and burst colours in the tables at the top of `game/render/particles.py`; `ENGINE_GLOW` in `game/scenes/tuning.py` |
| Add a part | in `game/sim/parts.py` one row in `CATALOG` and its id in `PALETTE_ORDER` (without the second it never shows in the workshop); the same id in the `frozen` dict of `test_frozen_part_fields_are_untouched` (`tests/test_sim_design.py`); in `game/art/` a `draw_<id>` function and its entry in `STACK_DRAWERS`, `SIDE_DRAWERS` or `SAFETY_DRAWERS` (optional at first: a placeholder is drawn). Then re-paste the part table in `docs/PHYSICS.md` (`tools/sim_report.py --markdown`), check which workshop keys moved, and fix the part counts ("Fourteen parts" here, the workshop's part list under "Controls" here, the workshop key table in `game/scenes/README.md`, "all 14 parts" in `game/art/README.md`) |
| Add or retune a world | one row in `SYSTEM` (the Solar System) or `RED_DUST` in `game/sim/system_gen.py`, parents before children; a new moon of the home world also goes in `test_tree_shape_and_lookup` (`tests/test_sim_system.py`). Retuning changes the measured pars in `GOAL_TIMES`. Then re-paste the PHYSICS tables |
| Add a free-flight goal | a `Goal` in `GOALS` (`game/content/goals.py`), its times in `GOAL_TIMES` (`game/content/tuning.py`), its words in `strings.py` ("Be Fast") |
| Add a report rule | one `Rule` in `CRASH_RULES` or `LANDED_RULES` in `game/content/report.py` (its place is its priority), an entry with the same id in `strings.REPORT_CRASH` or `REPORT_LANDED`; a new crash rule also goes in the list in `test_priority_order_of_the_crash_rules` (`tests/test_content_report.py`) |
| Add a story | the steps in the docstring of `game/content/story/stories/__init__.py`, in full in the handbook's recipe 20.6 ([architecture_advanced.md](docs/handbook/architecture_advanced.md#206-add-a-story)); the script format is in [game/content/story/README.md](game/content/story/README.md) |
| Rename the game | `TITLE` in `game/config.py` (the window title and the title card follow it); the rest of the name is listed in [docs/ROADMAP.md](docs/ROADMAP.md) section 2, step 4 |

## First things for a human to check

1. **Read the jam rules.** Are code written before the theme, AI help, a
   bundled font and a story drawn from a real disaster all allowed?
2. **Check the facts in `docs/STORY.md`.** The dedication in the `credits`
   knot of `game/content/story/scripts/frost_morning.story` (under its
   `# DEDICATION` comment, the only place the game names the real event) was
   approved on 2026-11-29 and is never reworded without a person. Before
   quoting or expanding the background notes in [docs/STORY.md](docs/STORY.md)
   (for example on an About page), check them against primary sources.
3. **Time every story by hand.** Someone new to each story plays it start
   to finish with a stopwatch. The rule is at most 5 minutes
   ([docs/DECISIONS.md](docs/DECISIONS.md) entry 33); the scripted runs took
   about 3:34 (Frost Morning, Held), 2:34 (Red Dust, Rescued) and 1:37
   (Round Before Tea, Home for Tea). Note where they waited, read slowly or
   failed.
4. **Learn to fly with the tutorial, as someone who never has.** Start the
   game fresh (`--fresh`) and press Enter on LEARN TO FLY. Does each call-out
   and radio line say enough? Is letting go of `A` at 25 degrees, and `X` once
   HIGH passes 240 m, fair on a first try? Do the plates with no key ("Wait
   for HIGH 240", "Coast to the top") read as "not yet"? Does the stop in
   faster time read as the cue for `Z`? Is the touch of `W` below 40 m
   possible without being told twice?
5. **Fly Red Dust's landing and climb by hand.** Is landing within 100 m of
   the base, under 5 m/s, possible on a first try with the call-outs and the
   radio? Does the climb, which starts on hold, lift off without tipping?
6. **Fire the escape tower in Frost Morning's dawn launch.** Are three
   seconds after the plume fair? Does the hint after a miss help?
7. **Play one free flight with the sound on.** Does steering feel right? Is
   the camera's pull-back comfortable while you steer? Manual turning is
   capped at 40 degrees a second and W/S take about 3 s from off to full;
   both were set by script.
8. **Listen**: the engine, the uneasy interval while sub-orbital, the chord
   when the orbit closes, the murmur voices (`tools/audio_check.py --listen`).
9. **Crash on purpose a few ways.** Do the cards read as kind and useful? Is
   1.3 s of slow motion the right length?
10. **Build something lopsided.** Do the markers and the notes explain why it
    flies badly?
11. **Go for a goal.** Do the pars feel fair? Pars read long (20:00 for
    the Moon, 12 hours for Mars) because warp counts: does that confuse?
12. **Look at it at 1600x900, 1024x576 and 1920x1080** on a real screen.
13. **Plug in a real PlayStation pad and a real Xbox pad**, by USB and by
    Bluetooth if you can (about 30 minutes). Do the buttons do what the
    controls tables say? Do the pictures switch to the pad and back to the
    keyboard? Does unplugging hand back to the keyboard? Change a control on
    the Controls page, restart, and check that it stuck.

## Licence

The code and documents are under the MIT licence ([LICENSE](LICENSE)). The
bundled font, Jersey 10 in `assets/fonts/`, keeps its own SIL Open Font
License 1.1 ([assets/fonts/Jersey10-OFL.txt](assets/fonts/Jersey10-OFL.txt)).
