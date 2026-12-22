# Design choices, and why

The story of every design choice in Far Lantern: what was chosen, the problem
it solved and the feeling it serves, what was given up, and how to change it.

**Status.** Written on 2026-11-28 against the code as it stood that day. A fix
pass was changing interface drawing and story wording while this was written,
so this document describes choices and rules, not pixel positions. Where a
document and the code disagree, the code wins.

Three documents have "design" in their name. They are different documents:

| Document | What it is |
|---|---|
| [docs/DESIGN.md](../DESIGN.md) | The original game brief: pitch, pillars, hook, tone. Written before the jam theme was known |
| [DESIGN.md](../../DESIGN.md) at the project root | The visual system's reference: the tokens and components of Sprue and Decals. Written from the code on 2026-11-28; the tokens are the roles in `game/theme.py` and the components are in `game/ui/kit.py` |
| This file, `docs/handbook/design.md` | Why each choice was made, what it cost, and how to undo it |

The rest of the handbook: [README.md](README.md) (the index),
[explanation.md](explanation.md) (the structure and story of the game),
[architecture_advanced.md](architecture_advanced.md) (how each system works)
and [tocome.md](tocome.md) (features to come). The decision log is
[docs/DECISIONS.md](../DECISIONS.md); this file links to its entries as
"DECISIONS 34" and so on.

## Contents

1. [How to read this document](#1-how-to-read-this-document)
2. [The brief and the pillars](#2-the-brief-and-the-pillars)
3. [Real orbits at toy scale](#3-real-orbits-at-toy-scale)
4. [The lantern: pilot, instrument, candle](#4-the-lantern-pilot-instrument-candle)
5. [Waking worlds](#5-waking-worlds)
6. [Be Fast: the theme hour and its three readings](#6-be-fast-the-theme-hour-and-its-three-readings)
7. [The 4 to 5 minute rule](#7-the-4-to-5-minute-rule)
8. [Free flight: goals, pars and tiers](#8-free-flight-goals-pars-and-tiers)
9. [Failure that is kind](#9-failure-that-is-kind)
10. [The menu is the lid of a kit box](#10-the-menu-is-the-lid-of-a-kit-box)
11. [Story mode's shape](#11-story-modes-shape)
12. [Frost Morning](#12-frost-morning)
13. [Red Dust](#13-red-dust)
14. [The interface: from "AI sloppy" to Sprue and Decals](#14-the-interface-from-ai-sloppy-to-sprue-and-decals)
15. [The pure sim and determinism](#15-the-pure-sim-and-determinism)
16. [Content isolation and the switches](#16-content-isolation-and-the-switches)
17. [Synthesised sound and the murmur](#17-synthesised-sound-and-the-murmur)
18. [No bundled assets, except one font](#18-no-bundled-assets-except-one-font)
19. [Choices still open](#19-choices-still-open)
20. [Quick index: to change this, look here](#20-quick-index-to-change-this-look-here)

---

## 1. How to read this document

Every section uses the same four headings:

- **Chosen**: what the game does today.
- **Why**: the problem it solved and the feeling it serves.
- **Given up**: what was rejected, cut or lost.
- **To change it**: the switch, table or file, and the DECISIONS entry that
  records the choice.

If you change a choice, add a new entry at the bottom of
[DECISIONS.md](../DECISIONS.md) and leave the old one alone. Then run the
checks in [AGENTS.md](../../AGENTS.md) section 4 and, for visual work, look at
a hidden screenshot before you report
([AGENTS.md section 6](../../AGENTS.md#6-checking-visual-work), "Checking
visual work").

One idea runs under almost every choice below. It is the first product
principle in [PRODUCT.md](../../PRODUCT.md): **the first ninety seconds carry
the game.** A jam judge gives an entry a few minutes, with keyboard and mouse,
with no tutorial read. Tiny planets, the cold open, the kind crash card, the
kit-box menu and the 4 to 5 minute rule all come from that one sentence.

---

## 2. The brief and the pillars

**Chosen.** The planning interview on 2026-11-27 fixed the brief (the full
table is in [docs/DESIGN.md](../DESIGN.md#the-brief)):

| Question | Answer |
|---|---|
| Build time | 48 to 72 hours |
| Heart of the fun | Build and tinker, pilot and land, explore and discover |
| Physics | Real orbits at toy scale |
| Look | "Shader-painted cosmos", all drawn by code |
| Platform | Desktop, GPU shaders allowed |
| Tone | Cozy and wondrous |
| Engine | Python and Pygame |

Those answers became three pillars, and each pillar has a device on screen
that makes it visible:

| Pillar | What makes it visible |
|---|---|
| Build and tinker | The workshop draws the centre of mass, centre of pressure and thrust line live, so a rocket that will flip is visibly wrong before launch |
| Pilot and land | A predicted trajectory line, steering help on by default, a landing ruler |
| Explore and discover | Sleeping worlds that wake when you land on them |

The core loop is one circle with a soft way back in:

```
build on the pad -> launch -> reach orbit -> transfer -> land -> the world wakes -> build again
        ^                                                                              |
        +------------------ crash: a gentle report, a hint, back to the pad -----------+
```

**Why.** The user asked for a 2D rocket sandbox with touches that would make
it stand out (the request itself is not kept in the repo). The pillars name what the
player does; the devices make sure each verb shows in a screenshot, because
many judges will only see a screenshot or a short clip on the jam page
(PRODUCT.md, "Users").

The game is an original entry in the rocket-sandbox genre. The ideation pass
marked ideas down hard for being another game's signature feature
([IDEAS.md](../IDEAS.md)), and an originality review set four guardrails that
still hold: keep the flame abstract (no face, no mouth), no crew portraits in
a corner strip, no repeating time loop, and do not build the game around
signal delay ([docs/DESIGN.md](../DESIGN.md#the-proposed-hook-carry-the-light)).
(Story scenes do show the speaker's portrait, in a sprue frame on the
dialogue strip while they talk; the flight HUD has no crew portraits.)

**Given up.** Docking, several controllable vessels, multiplayer, a tech tree
or economy, and a browser build are all out of scope
([docs/DESIGN.md](../DESIGN.md#scope-of-the-mockup), DECISIONS
[8](../DECISIONS.md#8-desktop-only)). The original "no menu at all" opening
was later given up for a menu (section 10).

**To change it.** [docs/DESIGN.md](../DESIGN.md) is the brief; the procedure
for bending it to a theme is [ROADMAP.md](../ROADMAP.md) section 2.

---

## 3. Real orbits at toy scale

**Chosen.** Gravity, orbits and drag are real; the worlds are tiny. The home
world, Earth, has a radius of 1000 m and surface gravity of 9.0 m/s^2
(`SYSTEM` in `game/sim/system_gen.py`). Its low orbit, 196 m up, moves at
86.7 m/s and a lap takes 87 seconds (`tools/sim_report.py`). The moons are smaller still: the Moon
has a radius of 260 m, Europa 170 m, Io 150 m.

The worlds are a pocket-sized real Solar System: the Sun, Mercury, Earth and
the Moon, Mars, and Jupiter with Io and Europa. They keep their real order and
rough sizes, not their real distances. Until 2026-11-28 they had invented
names (Auren, Kiln, Tarn, Nib, Corra, Gloam, Mote); after the first playtest
the person chose the real ones
([IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md), Stage 2). Earth and the Moon
kept the old home world's and moon's rows, so every timing held, and old ids
still resolve (`system_gen.LEGACY_IDS`).

Three engineering choices hold this up:

- **Patched conics with analytic rails.** A vessel feels one body at a time.
  Powered flight is integrated at a fixed step (`PHYSICS_DT`, 1/120 s);
  above 4x time warp the orbit is evaluated in closed form.
- **One rigid body per vessel**, with mass, inertia and thrust computed from
  the grid of parts, and explicit failure rules instead of physics joints.
- **Bodies do not spin**, and **terrain is a radial heightmap** of 1024
  samples that collision and the planet shader both read.

**Why.** A whole planet fits on screen with its atmosphere and its day-night
line, so the shader work is always in view. The curve of the horizon shows
from the launch pad. Orbit takes well under a minute: the sim's gentle
autopilot reaches it in about 37 s, a steep climb in about 17 s
(`GOAL_TIMES` comments in `game/content/tuning.py`). A design study had
recommended a 40 km world; it measured 63 to 75 s to orbit and a planet 2000
rocket-lengths wide, which reads as a flat horizon.

Patched conics give an exact trajectory line and exact high and low points,
and time warp with no drift at any speed. The study measured that no
integrator survives a scaled time step (66 km of error after ten orbits at a
16 s step), so warp must not scale it. A rigid body fails in ways a player can
read; jointed rockets wobble and explode for reasons nobody can see.

Tiny planets turned out to suit the jam theme too. When "Be Fast" was
announced, the sandbox was already a speedrun (section 6).

**Given up.** Realistic numbers. Orbital speed is under 100 m/s and the game
never claims otherwise. Also given up: spinning worlds, many-body gravity and
wobbly joints.

**To change it.** The system is one data table (`SYSTEM`, and `RED_DUST` for
the second story) in `game/sim/system_gen.py`. Scale radii, gravity and orbit
radii together and retune thrust in `game/sim/parts.py`; nothing else assumes
a size. DECISIONS [2](../DECISIONS.md#2-tiny-planets),
[3](../DECISIONS.md#3-patched-conics-with-analytic-rails),
[4](../DECISIONS.md#4-one-rigid-body-per-vessel),
[5](../DECISIONS.md#5-terrain-is-a-radial-heightmap-from-day-one),
[6](../DECISIONS.md#6-bodies-do-not-spin). The numbers are in
[PHYSICS.md](../PHYSICS.md).

---

## 4. The lantern: pilot, instrument, candle

**Chosen.** The pilot is a small living flame in a glass jar. The jar hangs at
the left end of the flight HUD's bottom strip, in a sprue frame, as part
No. 1. The flame is a working instrument (`game/content/lantern.py`):

| You see | It means |
|---|---|
| The flame pressed flat and wide | A hard burn |
| The flame leaning | A sideways push; it leans away from it |
| A calm blue sphere | Free fall: after about a second with no push, the flame rounds up, as real flames do in microgravity |
| Small, white, flickering | Danger: one smoothed score from the braking needed against the braking available, a nearly dry stage, and spin |
| A puff of smoke, then nothing | A crash blew it out (`snuff`). `R` strikes a match (`relight`) |

With the Be Fast theme the flame gained a **candle**. It stands on wax that
burns down with the clock. In free flight the candle is full at liftoff and
burns evenly to an ember after twice the goal's par (`CANDLE_BURN_PARS` = 2.0,
`CANDLE_EMBER` = 0.08), and never goes out. In a story it burns with the
story's countdown and is out when the countdown is (`candle_for_par` and
`candle_for_countdown`). The flame shrinks with the wax.

**Why.** The idea began as "The Pilot Lights" in the idea bank, scored 4 for
fun and 4 for uniqueness ([IDEAS.md](../IDEAS.md#2-personality-feel-and-discovery)).
It gives the game a mascot that is also an instrument, made of light, which no
artist is needed for: it is particles, glow and the bloom pass. It sets the
tone in one picture. Failure is a puff of smoke and a relit match, not a
death. PRODUCT.md puts it as a rule: "The hook drives the interface. The
lantern is an instrument, not a mascot in a corner."

The candle shows the theme without a number. The light left when you finish
is how fast you were. It never goes out in free flight because the sandbox
must never punish a slow player; it can go out in a story because there,
running out of time changes the ending and never ends the game (section 11).

**Given up.** A face. The flame stays abstract on purpose (the originality
guardrail), and story mode extends the rule to every lantern-folk character
(section 12). Also given up: the plain flame without a candle, which is one
switch away.

**To change it.** `HOOK_LANTERN` (no flame, no jar) and `FLIGHT_CLOCK` (no
clock, no candle, the plain flame) in `game/config.py`. The flame's feel is
`LANTERN_*` and the candle's curve is `CANDLE_*` in `game/content/tuning.py`;
the jar and the wax are drawn in `game/ui/lantern.py`. DECISIONS
[7](../DECISIONS.md#7-the-hook-lives-in-gamecontent) and
[31](../DECISIONS.md#31-the-theme-is-be-fast-story-plus-timed-flights).

---

## 5. Waking worlds

**Chosen.** Every world except the home world starts dormant: dim, grey and
unlit (`BodyVisual.awaken` at 0.15). Land on one and come to rest, and it
wakes. Over 4.5 seconds (`AWAKEN_SECONDS`) colour floods in, the atmosphere
glows, lights come on along its night side, a warm rising arpeggio plays, the
title card reads "THE MOON is awake" and a toast counts the progress ("1 of 6
worlds awake."). The gas giant Jupiter cannot be landed on, so it wakes 1.6
seconds after one of its moons, Io or Europa, does (`AWAKEN_ECHO_DELAY`). Woken worlds stay
awake across flights and across runs of the game (`session.awake`, saved in
`saves/progress.json`).

**Why.** The explore pillar needed a payoff that shows in a screenshot. Waking
ties the pillars together: you build to reach a world, fly to land on it, and
the landing is the discovery. Progress is visible on the map as the system
fills with light. It also bends to many themes (light and dark, spread,
warmth, home), which mattered while the jam theme was unknown.

Any landing that comes to rest counts, tipped over or not. The reward is for
getting there, not for style: discovery over danger (DECISIONS 22).

**Given up.** Requiring an upright landing. A lasting music layer for each
woken world (today the arpeggio is a one-shot). [THEME.md](../THEME.md) says
"a world woken with light to spare glows brighter": that is not built. Nothing
in `game/content/discoveries.py` reads the candle.

**To change it.** `HOOK_AWAKEN = False` starts every world awake. The timings
are `AWAKEN_*` in `game/content/tuning.py`; the rule is
`Discoveries.on_event` (test `event.data["upright"]` there to require an
upright landing). DECISIONS [7](../DECISIONS.md#7-the-hook-lives-in-gamecontent)
and [22](../DECISIONS.md#22-any-landing-that-comes-to-rest-wakes-a-world).

---

## 6. Be Fast: the theme hour and its three readings

**Chosen.** The jam theme, announced on 2026-11-27, is **Be Fast**. The team
followed the theme-hour drill in [ROADMAP.md](../ROADMAP.md) section 2: read
it twice, write down three readings including one that is not the obvious
one, then keep, bend or swap the hook. The three readings
([THEME.md](../THEME.md#three-readings)):

1. **Literal speed.** Race the clock: timed goals, par times, personal bests.
2. **Be fast, so they don't have to.** The story is about a launch ruined by
   hurrying. The player is quick so that the people in charge can afford to
   be patient.
3. **Hold fast.** A seal has one job, which is to hold fast, and in the cold
   it cannot. Wordplay for the writing, not a mechanic.

The decision was **bend**, the user's choice of "story plus timed flights":

| What | Before | After |
|---|---|---|
| The lantern | A flame that is also an instrument | Also a candle that burns down while you fly |
| Free flight | Fly wherever you like | Every goal is timed, with a par, speed titles and a personal best |
| The flight card | Cause, hint, title, stamp | Adds the time, the par and the best |
| Story mode | Three quests, then the meeting | Two short stories, each against a clock |
| Starting the game | Straight onto the pad | A menu: free flight or story |
| The abort | Fire the escape tower | Fire it within about three seconds of the seal going |

**Why.** The first reading came free: on planets this small, orbit takes
about 40 seconds. The second reading came from a clash. Story mode had been
planned before the theme was applied: the user had asked for a story about
stopping a launch tragedy like STS-51-L. That real disaster happened because
people rushed a launch,
so a theme that says "be fast" pointed the wrong way. Rather than hide the
clash, the design made it the hook. The player hurries so the institution
does not have to; the theme is the player's job and the antagonist's mistake
at once. Speed is good when it buys someone else time to be careful.

**Given up.** Two other paths were on the table that hour. A safer one, timed
free flight with no story for the jam, was offered with its risk named: judges
might find a speed theme beside a disaster story uncomfortable unless the
twist reads at once. (That option and its risk are recorded only in the
session's history, not in THEME.md.) A full swap to another hook from the
idea bank (Furnace Core, Scar Tissue, Leapfrog, the swap candidates in
[ROADMAP.md](../ROADMAP.md) section 2) was not needed, because the lantern
bent. The
long three-quest story was cut by the next rule (section 7).

**To change it.** Every timed piece sits behind `FLIGHT_CLOCK`, and story mode
behind `STORY_MODE`, both in `game/config.py`. The theme hour is written down
in [THEME.md](../THEME.md). DECISIONS
[31](../DECISIONS.md#31-the-theme-is-be-fast-story-plus-timed-flights).

---

## 7. The 4 to 5 minute rule

**Chosen.** Every run-through, played start to finish by someone new to it,
takes at most 4 to 5 minutes. In code that is `RUN_TIME_MAX_S = 300.0` in
`game/content/story/tuning.py`. `tools/story_smoke.py` plays every story both
ways through the real scenes, spends on the story clock the time a new player
would take to read each line, and fails a timed run that goes over. Each
scene also has a reading budget (`BEAT_BUDGET_S`: the shop 40 s, the meeting
60 s, the call 30 s, boarding 15 s), and `tools/story_lint.py` checks each
scene's longest path against it, with 25 % slack (`BUDGET_SLACK`).

**Why.** The user's rule for the jam: "each runthrough on the jam must be at
most like 4-5 minutes". Judges play many entries. A story that needs twenty
minutes is a story most judges never finish.

The rule reshaped the stories:

| Before | After | Why |
|---|---|---|
| One story with three quests, then the meeting | Two short stories | Each fits five minutes, and there is room for a lighter one |
| Frost Morning had a quest hunting old booster wrecks | Cut; its chart of past flights moved into the meeting | The lesson survived; the flight did not |
| DAWN IN 05:00 | DAWN IN 03:45, then 02:30 (`CLOCK_S["frost_morning"]` = 150 s) once the clock ran only in flight (DECISIONS entry 48) | The dawn clock bounds the flying before the meeting; the launch, ending and card follow it, and the whole run, failures included, must stay near five minutes |
| The cold soak on 15 % of a tank, up to about 500 m | 10 % (`MISSION_STARTS["cold_soak"]`), up to about 190 m, home in about 23 s | The flight's job is above the air and back; the rest was waiting under the chute (DECISIONS entry 45) |
| STORM IN 04:00 | STORM IN 04:30, then 03:45 (`CLOCK_S["red_dust"]` = 225 s) once the clock ran only in flight | It leaves room for one missed landing before the second-best ending |
| The clock ran while you read | It runs only in flight; talking scenes hold it (DECISIONS entry 48, Stage 3) | The playtest: reading the opening lines at a normal pace spent 85 s of the dawn clock before the player touched a key |
| The held launch was flown | Watched, under the autopilot | To keep the run short |

**Measured.** On 2026-11-28, after the late changes (the cold soak on a
tenth of a tank, dawn mid-meeting, the Red Dust climb refit),
`tools/story_smoke.py` (hidden, 1280x720) timed Frost Morning played the
intended way (Held) at 3:03, Frost Morning with the meeting lost and one
missed abort (Pulled Away) at 3:44, and Red Dust (Rescued) at 2:34, each
including the card's 10 s, and printed STORY SMOKE OK. Re-measured on
2026-11-29 with the Stage 8 scripts ([STORY.md](../STORY.md#measured-run-times)):
Held 3:34, Pulled Away 3:48, Rescued 2:40 and Round Before Tea's Home for Tea
1:41.
The smoke reads at the lint's estimated pace and lets the sim's autopilots
stand in for a pilot's hands on some flights, so a real first run will be
slower; the 300 s ceiling is what it guards.

Free flight obeys the same rule: the pars were chosen so every goal fits
(section 8).

**Given up.** Long scenes and many choices per scene. The reading budgets
(`BEAT_BUDGET_S`, checked by the lint) keep the talk short now that the clock
holds while you read (section 11).

**To change it.** `RUN_TIME_MAX_S`, `RUN_TIME_S`, `CLOCK_S` and
`BEAT_BUDGET_S` in `game/content/story/tuning.py`. DECISIONS
[33](../DECISIONS.md#33-a-run-through-fits-in-4-to-5-minutes).

---

## 8. Free flight: goals, pars and tiers

**Chosen.** Free flight has five timed goals (`GOALS` in
`game/content/goals.py`; times in `GOAL_TIMES`, `game/content/tuning.py`):

| Goal id | Shown as | Par | Tier 2 | Tier 3 |
|---|---|---|---|---|
| `orbit` | Round Earth | 60 s | 40 s | 25 s |
| `home` | Home again | 60 s | 40 s | 30 s |
| `land_moon` | Land on the Moon | 1200 s | 900 s | 720 s |
| `wake` | Wake a world | the times of the nearest sleeping world it can be (the Moon, else Mars) | | |
| `land_mars` | Land on Mars | 43 200 s (12 h) | 32 400 s (9 h) | 28 800 s (8 h) |

Until the worlds took real names (2026-11-28) the long goal was Land on
Corra, a second moon of the home world. Earth has one moon, so the long goal
became Land on Mars, measured with a new interplanetary autopilot
(`game/sim/interplanetary.py`).

- **The clock** starts at the liftoff off the home pad and counts sim
  seconds, so time warp counts. A liftoff from anywhere else (a preset that
  starts in orbit) never starts it, so a shortcut cannot set a best.
- **Splits.** Every goal met on a flight is timed. The active goal (chosen
  on the workshop's NEXT GOAL decal, or the first one never done) drives the
  clock, the par, the candle and the toast.
- **Tiers.** 1 is at or under par ("In time"), 2 is "Nippy", 3 is "Like a
  shot"; 0 is met, but over par ("Over par"). Each goal has its own speed
  epithets for tiers 1 to 3 (orbit: the Punctual, the Whistle-Stop, the
  Greased Lightning) and a slow one for all ("the Scenic Route").
- **A tip for next time.** Each goal has one real hint for getting there
  sooner (`GOAL_HINTS` in `strings.py`), shown when the run was over par or
  did not meet the goal.
- **The clock decal** is calm, turns hazard yellow at 80 % of par
  (`HUD_CLOCK_NEAR` in `game/ui/style.py`) and hot red past par.
- **Personal bests** are kept in `saves/progress.json`.

**Why.** This is the literal reading of the theme, made fair. Pars were set a
fair margin above what the sim's own autopilots achieve: orbit at 1.6 times
the gentle autopilot, the hop home at 2.6 times (a hand-flown landing is
careful), the moons 13 to 17 % over a Hohmann transfer. Tier 3 needs
something close to the fastest flights that were measured: a steep climb to
orbit, or a faster-than-Hohmann arc to a moon found by a scripted search. So
par is reachable for a careful newcomer and tier 3 is a real challenge.

Warp counts because warp is a way of being quick, and the story clocks are
spent the same way in flight. With warp, the autopilot's real-time runs were
15 to 39 s for orbit, 23 to 42 s for home, 79 to 90 s for the Moon (then Nib)
and 134 to 147 s for the old long goal, Corra (measured 2026-11-27);
a first-time player takes two or three times as long, which still fits the
4 to 5 minute rule.

**Given up.** A real-time clock. Because warp counts, the long pars read long
on the decal (PAR 20:00 for the Moon, 12:00:00 for Mars) though a Moon run
takes about a minute and a half of real time. If a playtest finds that odd, the
alternative is to sync the stopwatch with real seconds and re-measure the
pars. There is no DECISIONS entry for "sim seconds, warp counts" yet; the
reasoning lives in the docstring of `game/content/goals.py`. Add an entry if
you change it.

**To change it.** `GOAL_TIMES`, `GOAL_HOME_RADIUS_M`, `GOAL_BEST_MARGIN` and
`CANDLE_*` in `game/content/tuning.py`; the names, tiers, epithets and hints
under "Be Fast" in `game/content/strings.py`; `FLIGHT_CLOCK` in
`game/config.py`. DECISIONS
[31](../DECISIONS.md#31-the-theme-is-be-fast-story-plus-timed-flights).

---

## 9. Failure that is kind

**Chosen.** After a crash the world slows for 1.3 seconds
(`REPORT_SLOWMO_SECONDS`), a puff of smoke rises, the flame blows out, and a
flight card rises into view. It reads like a page of an instruction sheet:

1. a **probable cause**, kindly put ("Not enough rocket.");
2. a **recommendation** that is real advice ("Add a tank, or lean over
   sooner. Going sideways fast is what keeps you up.");
3. the **title the rocket has earned** ("the Briefly Airborne");
4. the numbers, any **firsts** ("First orbit"), and one of four **stamps**:
   TEXTBOOK, CLOSE ENOUGH, PROGRESS or GOOD TRY.

`R` flies the same rocket again at once. `B` goes back to the workshop. A
landing gets the same card as a celebration.

The rules are data (`game/content/report.py`): 13 crash rules in priority
order plus a fallback, 6 landing rules, and an "adrift" ending. The first rule
whose test passes names the cause; its wording (two phrasings of the cause, a
real hint and an epithet) is in `game/content/strings.py` under the same id.

Two rules make the card honest:

- **A crash is judged on the moment before the first knock.** The sim breaks
  a rocket from the bottom up over about a second, so by the time the pod goes
  the engine and tank are already gone. Judged at the crash itself, every
  crash read as "ran out of fuel". This bug was found by flying it.
- **A flight that can only drift ends with a card.** The sim's author measured
  that a first-time player who holds the throttle and touches nothing leaves
  the home world (Tarn then, Earth now, with the same numbers) for good, dry,
  in 13 seconds, then drifts for over six minutes with
  nothing to do. That is the most likely first flight a judge will have. Now
  the adrift card comes after 5 seconds (`REPORT_ADRIFT_SECONDS`) with a joke,
  a real hint and `R` to try again.

Story mode is kinder still. A failed story flight shows a hint card with what
to try and `R` to fly again. A flight the story can do without offers `G`,
"Go on without it". A missed abort rewinds to ten seconds before liftoff and
is never a loss; after two misses the hint gets plainer. The story clock never
rewinds, so failing costs time and nothing else.

**Why.** A crash is the commonest thing that happens in a rocket sandbox, so
that is where the game is kindest. The idea is "The Black Box" in the idea
bank, which the skeptic called the "best fun per hour". The tone rule is in
[AGENTS.md](../../AGENTS.md) section 5 (rule 14): failure is a puff of smoke
and a kind hint, never grim. PROGRESS
exists so a crash that did something for the first time still feels like a
step forward. Hot red never appears on the flight card (GOOD TRY is ink on
paper, `SEAL_KINDS` in `game/ui/style.py`): a crash is not an alarm.

Rules as data can be re-skinned to an unknown theme in an hour and tested with
made-up flights, which is how they survived the Be Fast bend unchanged.

**Given up.** Replay cameras and GIF export (cut in the idea bank). A card for
reaching orbit (only a toast and a chord; the "first" shows on the next card).
More than two phrasings per rule, so a player who crashes the same way three
times reads the first line twice.

**To change it.** `CRASH_RULES` and `LANDED_RULES` in
`game/content/report.py` (a rule's place is its priority), the wording in
`REPORT_CRASH`, `REPORT_LANDED` and `REPORT_STAMPS` in `strings.py`, the
thresholds `REPORT_*` in `game/content/tuning.py`, the pacing `REPORT_*` in
`game/scenes/tuning.py`. `FLIGHT_REPORT = False` leaves toasts only. DECISIONS
[16](../DECISIONS.md#16-the-flight-report-is-a-table-of-rules),
[17](../DECISIONS.md#17-adrift-is-an-ending),
[26](../DECISIONS.md#26-adrift-covers-more-endings).

---

## 10. The menu is the lid of a kit box

**Chosen.** The game opens on a menu drawn as the lid of a model-kit box
(`game/scenes/menu.py`, `game/ui/menu.py`). The side panel carries FAR
LANTERN in stencil, the line "a model rocket kit" and three kits: LEARN TO
FLY (key 0, the tutorial story), FREE FLIGHT (key 1) and STORY (key 2), then
two small rows, Controls (key `C`) and Quit (Esc). Through a window in the lid you
see the box art: the real rocket on its real pad, drawn by the real renderer.
The lid is printed with what a real box carries: a 1:72 scale badge, a
sticker ("Ages 8 to 108", "Batteries not included") and an "In the box" list
("14 parts, 7 worlds", "1 small flame (keep lit)"). The story picker is the
same lid with one kit per story, its run time, the best ending you have
reached and your best time to it, its own box art and clock, and a "Start
over" row (`R`) under a story that was put down.

Picking a kit opens the box. The lid slides off in 0.45 s (`SLIDE_S`) while
the camera eases onto the flight's opening framing in 0.6 s (`EASE_S`). A
first-time player lands on the pad with a rocket ready and one call-out (the
cold open), which carries on through the climb as numbered steps (DECISIONS
entry 77); a returning player lands in the workshop. In the workshop, the
first Esc offers the menu and a second within 2.5 s (`ESC_AGAIN_S` in
`game/app.py`) goes there; in a flight the first Esc pauses, and a second
goes to the menu (DECISIONS entry 71). `--scene`, `--preset` and
`--story` skip it.

**Why.** The first design had no menu at all: the game booted onto the pad
with a rocket ready and one pulsing key, so that the first thirty seconds were
already the game (DECISIONS 18). Then the user asked for a menu with a choice
of free play or story mode, and there were now two ways to play. The kit-box lid keeps
both wishes. The box art is the pad, so opening the box is the cold open; one
key press reaches it. A model kit's front door is its box lid, so the menu
belongs to the same world as the rest of the interface (section 14), and the
box-lid jokes carry the tone before a single rocket has flown. Hot red is not
used on the menu at all: nothing is burning yet.

**Given up.** Booting straight onto the pad. A settings screen (there is none
yet; see [tocome.md](tocome.md)). The one page of options is the **Controls**
page (Stage 7.5c): every control in three tabs, Keyboard, PlayStation and
Xbox, each one changeable, saved to `saves/controls.json`. It is a small row
like Quit because the lid was already full at 1024x576.

**Controllers.** Since Stage 7.5 a PlayStation or Xbox pad can play the
game, and the last device used decides which keys or button pictures every
hint shows. The button pictures are drawn in code in the kit's own style,
one ink on the key cap (`game/ui/glyphs.py`): no console maker's logo,
colours or font, because the game bundles no asset but its font (section
18). Sentences name a key as a key word, `{key:ACTION}`, which reads "Space"
or "Cross" for the device in use. Each pad family has its own saved set of
controls, and a pad that is neither uses the Xbox set.

**To change it.** The tuning tables at the top of `game/scenes/menu.py` and
`game/ui/menu.py`, the words under "Menu" in `game/content/strings.py`,
`COLD_OPEN`, `STORY_MODE`, `TUTORIAL` and `CONTROLLER` in `game/config.py`;
the controls in `game/input/` (`defaults.py` for the default keys and
buttons, `tuning.py` for the dead zones). DECISIONS
[18](../DECISIONS.md#18-cold-open-once-then-the-workshop) and
[32](../DECISIONS.md#32-a-menu-first).

---

## 11. Story mode's shape

**Chosen.** Every story has the same shape, three to five beats of about a
minute each:

```mermaid
flowchart LR
    A[scene<br/>30-60 s] --> B[flight<br/>60-120 s] --> C[scene<br/>30-60 s] --> D[flight or ending<br/>30-90 s] --> E[story card]
```

- **A clock on every frame.** A stencil decal top right counts down
  (DAWN IN, STORM IN, TEA IN). Only flights spend it, in sim seconds, so time
  warp spends it too; talking scenes hold it (DECISIONS entry 48). The
  tutorial's flights spend real seconds instead, so its lesson in faster time
  does not burn the tea. It belongs
  to the race, so it is put away once an ending plays.
- **Story flights speak through the story.** Free flight's narrating toasts
  stay quiet; only the answers to the player's own keys and a few flying
  warnings come up (DECISIONS entry 36).
- **The rocket is ready.** Story flights use a prepared design
  (`game/sim/missions.py`); building is free flight's.
- **Running out of time changes the ending; it never ends the game.** There
  is always a second-best ending, and nobody dies on screen.
- **The candle burns with the story's clock.**
- **No auto-advance.** The clock holds while you read. Space, Enter or a
  click (Cross or A on a pad) finishes the typing, then moves on.
- **Dialogue lives on the bottom decal strip**, with the speaker's portrait in
  a sprue frame, a murmur voice (section 17), and choices as numbered
  call-outs.
- **A story card at the end**: the ending's name, the time and your best
  time to that ending. NEW BEST is a celebration, so it is stamped only on a
  story's best ending, never on the second-best one.
- **Story flights fly in a sandbox session.** They never touch free flight's
  logbook, rocket, woken worlds or best times.

The words live in plain-text `.story` scripts in
`game/content/story/scripts/`, one per story, with labels in
`game/content/story/text.py`. The beats, quests and evidence are data in
`game/content/story/stories/`.

**Why.** The 4 to 5 minute rule sets the beat length. The theme puts a clock
in every frame. A ready-made rocket removes the workshop's minutes from a
story that cannot afford them. Second-best endings keep the game cozy and keep
the player moving instead of retrying the same minute.

Reading used to spend the clock on purpose, so that every word cost the
player flying time. The 2026-11-28 playtest found that reading Frost
Morning's opening lines spent 85 s of the dawn clock before the player
touched a key, so since Stage 3 the clock holds while people
talk and runs only while the player flies. The writing still has to be short:
the lint holds each scene to its reading budget, which keeps the whole run
inside five minutes.

Scripts are plain text because a writer should be able to read a story top to
bottom and check it with one command (`tools/story_lint.py`), without reading
Python. The lint checks speakers, line lengths, reading budgets, evidence,
endings, the face rule and the banned real-world words (section 12).

**Given up.** Player-built rockets in stories. Long scenes. Branching beyond a
second ending. Recorded voices for the jam. Dialogue as Python data, which is
why story text is an exception to "player-facing text goes in `strings.py`".

**To change it.** The beats and quests in `game/content/story/stories/`, the
numbers in `game/content/story/tuning.py`, the scripts (the writer's; see
`game/content/story/README.md`), and `STORY_MODE` in `game/config.py`.
DECISIONS [33](../DECISIONS.md#33-a-run-through-fits-in-4-to-5-minutes) and
[35](../DECISIONS.md#35-story-dialogue-lives-in-story-scripts). The full plan
is [STORY.md](../STORY.md).

---

## 12. Frost Morning

> The biggest rocket the lantern-folk have ever built launches at dawn, on
> the coldest morning anyone can remember. You are the newest apprentice in
> the booster shop, and you have noticed what the cold does to a seal. Be
> fast, so they don't have to be. ([STORY.md](../STORY.md))

### 12.1 Why it is fictional

**Chosen.** Frost Morning is invented. It carries the real lessons of the
loss of the Space Shuttle Challenger (STS-51-L) on 28 January 1986. The only
place the game names that event is a short dedication in the credits; the
story itself never names or shows it.

**Why.** The user asked for a story about stopping a tragedy like STS-51-L.
Asked whether to use the real event and real people or a fictional disaster
carrying the same lessons, the user chose fiction with real lessons
(2026-11-27, [STORY.md](../STORY.md#decisions-so-far)). The risk table in
STORY.md names the danger: a real tragedy in a cozy game can read as
tasteless. Fiction answers it in two ways. The player can change the outcome
here, which a game could not honestly do with a real event. And no real
person's name, face or voice is put in a toy.

What the story borrows is what made the real loss preventable, and each lesson
is something the player does (the real-world facts are summarised in
[STORY.md](../STORY.md#drawn-from-and-the-line-we-hold) and
[explanation.md](explanation.md) section 14.1; a person must verify them
against primary sources before any are shown to a player):

| The real lesson | What the player does |
|---|---|
| Cold makes the seal stiff | Fly a pressurised test joint into the cold above the air: hot gas gets past its seal, and it comes home scorched |
| Show all the data | Sconce leans on the chart of damaged flights only; the chart of every flight answers it |
| The simple demonstration wins | The scorched seal squeezed and dropped in meltwater is the strongest answer, and it is earned by flying the test well |
| "It worked last time" | Tallow says it on every path that holds the launch, and the full chart answers it |
| Listen to the engineers | Sconce, going at dawn: "Tallow, thank you for telling me. Please keep telling me." In Pulled Away: "You told me for years, Tallow." |
| A way out saves lives | The escape tower and the parachute exist, so the dawn launch is survivable: "The Long Lantern is gone. None of us is." |
| Hurry is the danger | You hurry so the launch does not have to. Held: "Disappointed and safe." Pulled Away: "I heard the words, but I was in a hurry." |

### 12.2 Why lantern-folk

**Chosen.** The cast are lantern-folk: living flames in jars, like the
free-flight pilot, with no faces and no hands. Each jar tells you who they are
(`game/content/story/stories/frost_morning.py`):

| Name | Who | Jar and flame | Murmur voice |
|---|---|---|---|
| You | The apprentice in the booster shop | The free-flight jar | 330 Hz, quick |
| Tallow | Old seal engineer, your mentor | Dented copper, sooty glass, a slow steady flame | 150 Hz, the slowest |
| Director Sconce | Runs the launch; carries the planet's hopes | Tall polished jar, a tidy flame that gutters under stress | 210 Hz |
| Captain Votive | Commands the Long Lantern (crew: Votive, Ember and Moss) | Squat travel jar, calm blue-white flame | 185 Hz |
| Gauge | Keeps the weather | Thin jar with a thermometer on the side | 290 Hz, the fastest |

**Why.** Lantern-folk came out of the story planning
([STORY.md](../STORY.md#cast-lantern-folk); the session's history records
them as the planning agent's proposal rather than the user's pick) and were
kept. They do three jobs. Cold is what a flame fears, so the stakes
are built into the characters without anyone being hurt on screen. A flame in
a jar cannot be a likeness of anyone. And they tie story mode to the free-flight
pilot, so the two modes feel like one game.

Because they have no faces, feeling has to show in the flame: it sinks,
leans, gutters, brightens. The lint enforces that. Frost Morning's `FaceRule`
rejects face, hand and nod words in anything the player reads
(`FACE_WORDS + HAND_WORDS + NOD_WORDS` in `game/content/story/model.py`).

**Given up.** Two speaking parts from the long draft, Ember the pilot and Moss
the gardener, were cut for time. Their names stayed on the crew list, and
since Stage 7 Tallow names them in the shop ("Captain Votive, Ember and Moss
are aboard her, waiting for dawn."), so a new player knows who is at risk;
they do not speak (DECISIONS 53).

### 12.3 The line it holds

**Chosen.** From [STORY.md](../STORY.md#drawn-from-and-the-line-we-hold) and
the story README:

- No real names, likenesses, places, mission names, agencies, dates or
  vehicle shapes anywhere but the dedication. The worlds are the exception:
  Frost Morning may name the worlds it flies, Earth and Europa (the person's
  decision, 2026-11-28; DECISIONS 53 and the lint's `ALLOWED_WORLDS`).
- The only mention of the real event is a short dedication in the credits,
  which a person must review before it ships.
- Nobody dies on screen. A missed abort is a retry, never a loss.
- No villain. The antagonist is pressure: the schedule, a whole planet
  watching, "it worked last time". Sconce is a good person carrying a heavy
  load.
- No imitated real voices.

**Why it is in code, not only in a document.** `BANNED_TERMS` and
`BANNED_DATES` in `game/content/story/lint.py` list the real names, terms and
dates. The lint rejects them anywhere in a script, comments included, in any
case and in plural. The single exemption is the block of lines directly under
the `# DEDICATION` (or `# DRAFT`) comment in the story's dedication knot. A writer, human or agent,
cannot slip by accident.

### 12.4 The meeting

**Chosen.** The meeting is Frost Morning's one scene with a choice that
matters. Sconce must decide, "when the kettle boils", whether the launch
waits. He opens the case himself, before the first choice, with his chart of
the damaged flights only: "Our damaged flights. Flight 4 was scorched at plus
twenty-four. So it's not the cold." The player answers it, in any order:

- two **strong** answers: the scorched test seal in meltwater, and Gauge's
  chart of all twelve flights;
- one **weak** one: asking Tallow, who says "It worked last time. That's
  what worries me."

The launch is held only if both strong answers were shown, and Tallow is
heard on every such path: if nobody asked him, he speaks up on his own before
Sconce decides. The scorched seal exists only if the test joint came home
safely; skip that flight with `G` and the strongest answer is gone, so once
the chart and Tallow are heard the kettle boils and Sconce says what he was
missing. The kettle is also the clock's way out: a clock already out at a
choice boils it there, and Sconce decides with what is on the table
(DECISIONS entries 44 and 52). Each way of falling short ends with Sconce's
honest reason, which is also the hint for next time.

**Why.** The director's chart is fair, and that is the point. On it the worst
seal came back on a warm morning, so Sconce is right to say it does not look
like the cold. Only the chart of every flight shows that nearly every warm
flight came back clean and every cold one came back damaged. A game that made
the wrong argument look stupid would teach nothing. The chart's invented data
is shaped to teach that one thing, and a test holds it to that shape
(`trend()` in `game/content/story/evidence.py`).

Until Stage 4 the damaged-only chart was the player's **trap**: a choice that
cost a point. The playtest found that it punished curiosity, because the
charts arrived unannounced and could not be looked at first. In the story it
is the director who leans on that chart, and the player who answers it. The
playtest also found that the two winning items ended the scene at once,
skipping Tallow's best line, so now it is heard on every path that holds
(DECISIONS 52).

The rule is enforced, not hoped for. `MeetingRule("meeting", score="heard",
decision="held", must_show=("stiff_seal", "chart_all"),
opener="chart_damaged", must_hear=("ask_tallow",))` in
`stories/frost_morning.py` declares it, and
`game/content/story/lint_meeting.py` plays every path through the meeting,
with and without the seal: the launch is held only when every must-show item
was shown and Tallow spoke, and the opener is shown before the first choice
and never raises the score.

### 12.5 The twist and the endings

**Chosen.** Two endings, and everyone lives in both:

| Ending | How you get it | What happens |
|---|---|---|
| **Held** | You made the case in the meeting | The launch waits for the afternoon (+13 °C at the pad); you watch it climb to orbit under the autopilot |
| **Pulled Away** | Dawn came first, or the case was not made | The Long Lantern flies at dawn (-4 °C), with you on the abort switch: "You saw what a cold joint does, so you're on the abort switch." Two seconds after liftoff a plume shows at the side of a booster. You have three seconds to fire the escape tower (`E`), then open the parachute (`C`). A miss goes back to ten seconds before liftoff |

The timings are `SEAL_LEAK_AFTER_LIFTOFF_S` (2.0), `ABORT_WINDOW_S` (3.0) and
`RETRY_REWIND_S` (10.0) in `game/content/story/tuning.py`. The leak was moved
from six seconds to two because at six the rocket was already too high for a
clean abort (the pod was thrown to 800 m); at two it lands in 25 to 32 s
(the tuning comment's figures; a re-run on 2026-11-28 is in
[explanation.md](explanation.md) section 12.6).

Since Stage 7 the abort is set up before it is asked for
(DECISIONS 53). The playtest found the escape tower handed to an apprentice
with no setup. Now Tallow gives the reason: the player is the one who has
seen what a cold joint does, because they flew the test.

**Why.** "Be fast, so they don't have to" is the twist. In the held ending the
player's speed bought Sconce the patience to wait. In the other, the player's
speed is a reflex: three seconds to pull the crew clear. The second-best
ending is still a rescue because the Long Lantern has the way out the real
vehicle did not have, which is the last lesson of the table above.

**Given up.** The three-quest version, the old-booster hunt, and flying the
held launch yourself.

**To change it.** [STORY.md](../STORY.md) is the plan; the beats and the
meeting rule are in `game/content/story/stories/frost_morning.py`; the numbers
in `game/content/story/tuning.py`; the chart in
`game/content/story/evidence.py`. The script and
`game/content/story/README.md` (the voice guide and the line) belong to the
writer: edit them through that role.

### 12.6 The cold joint test

**Chosen.** Frost Morning's first flight is the Cold Booster Joint Test
(Stage 4, DECISIONS 51). The Sample Kettle carries a pressurised test joint
(the canister) on a tenth of a tank, and the flight is taught a step at a
time, as the tutorial's are. Five steps, each with its own call-out: `Space`
to lift off; up past the air, 140 m; three seconds above it (`SOAK_S`), when
Gauge pressures the joint ("Full pressure. Hot gas got past the seal! Now the
chute."); `C` for the chute; and down within 200 m of the pad, under 6 m/s,
with the joint aboard. The climb and the soak wait on the world, so their
plates never show a key. The shop says why before the flight: "The air ends
at 140 metres. Ten per cent fuel is plenty. Three seconds above it, then I
pressure the joint."

**Why.** The playtest found that flying a seal up only to make it cold made no
sense when the meeting drops a seal in icy meltwater anyway. The prompt was
one line, and nothing said where the air ends or why the tank is a tenth
full. A pressurised joint in the cold above the air proves what the table
cannot: hot gas gets past a cold seal. The seal it brings home is the
scorched one the player drops in the meltwater, so the strongest answer in
the meeting is earned by flying. Three seconds fits the flight: flown
straight up, the Kettle spends 8.5 s above the air, so the soak ticks just
before the top, and its radio line ends before the canopy opens.

**Given up.** The old three-box flight ("carry the seal above the air", the
chute, home) with no call-outs, and Gauge's polite chute line over the crew
pod in the dawn abort, which now has its own urgent line.

**To change it.** The `cold_soak` quest in
`game/content/story/stories/frost_morning.py`; `SOAK_S`,
`SOAK_CHUTE_STALL_S`, `HOME_RADIUS_M` and `HOME_MAX_TOUCHDOWN` in
`game/content/story/tuning.py`; the call-outs in `text.CALLOUTS` and
`text.CALLOUT_WAITS` (`game/content/story/text.py`).
DECISIONS [51](../DECISIONS.md#51-frost-mornings-flight-is-a-cold-joint-test-in-five-steps).

---

## 13. Red Dust

> Mars, 2042. A dust storm is coming over the ridge and the crew's ride home
> is broken. Your rescue lander took six months to get here. You have four
> minutes. ([STORY.md](../STORY.md#story-2-red-dust-about-4-minutes))

**Chosen.** A rescue on Mars in an invented 2042. Mars and its two moons are
real; the base, the crew, the lander and the year are invented. It runs in a
second solar system with the same physics and scale (`RED_DUST` in
`game/sim/system_gen.py`): a toy Mars with a radius of 1200 m, gravity of
3.0 m/s^2 and air a tenth as dense as Earth's at the ground, so a parachute
only takes the edge off and the engine does the rest.

| Beat | What happens |
|---|---|
| The call | The narrator gives the storm on the ridge ("under four minutes"); Rhee, on the radio: three people and an ascent engine that won't light. It ends on the plan, with its keys: "When the base is just ahead, Z for full power." and "The purple line shows the way down. X when the touchdown mark reaches the base." STORM IN 03:45 waits for the flight |
| Down (flight) | Leave orbit and land within 100 m of the base, under 5 m/s. The steering help is already on retrograde, so the radio says only when to burn and when to stop: keep burning, `X` when the touchdown mark reaches the base, then `C`, and `W` to brake on the engine. Landing far away or a little too hard is a radio line, not a failure: hop over, or `R`. A bump that knocks the engine off is a failure, because a lander without its engine cannot climb home |
| Boarding | Three small figures in helmets run to the lander. Pip asks whether their first rock can come, the one choice. Brought, it is named Four Minutes |
| Up (flight) | Climb back to orbit. Orbit is above the storm: safe. The climb starts as `R` would start it, whatever the landing left: engine off, steering help on hold (never the descent's retrograde, which points down on a climb), tanks 70 % full (DECISIONS entry 43) |
| Ending | **Rescued**, or **Snug** if the storm got there first: the lander rides it out on the ground and the rescue flies when it clears. If the rock came, Pip has a line about it in either ending |

**The storm.** Be Fast here is literal. The storm front starts 150 degrees
round from the base at a full clock and reaches it at 00:00, from the side the
lander arrives from. It is 100 m tall (`STORM_HEIGHT_M`), under the lander's
low orbit of about 144 m, so reaching orbit gets you above it. It is drawn
three ways so it is never out of mind: dust in the world (visible from
orbit), hazard lines on the map, and a STORM tag at the edge of the view when
its foot is off screen. The sim knows nothing
about storms; the storm is the story's overlay (`STORM_*` in
`game/scenes/story_overlay.py`).

**Mission, twenty minutes behind.** Earth's voice on the radio only ever
arrives late. Every message answers something that is already over: a quiet
week on the forecast, advice about an engine the crew already took apart, a
warning to leave after you have gone. In the Snug ending, Earth's late advice
to stay indoors finally fits. It is a running joke and it is the point: nobody can
help you be fast.

The originality guardrail says "do not build the game around signal delay".
Red Dust keeps the delay in words. No control is ever delayed.

**The crew.** People in helmets whose tinted visors hide their faces, each
helmet with its own colours and stickers, like decals on a kit. Red Dust's
`FaceRule` keeps face words out of narration; feeling shows in the body and
the helmet (a hop, a tilt, a wave).

**Why.** The user asked for a second story: a mission to save people stuck
on Mars in a fictional 2042, kept to the Be Fast theme (STORY.md, "Decisions
so far"). Red Dust balances Frost Morning. It is lighter, its speed is literal, and no real
tragedy sits behind it. It reuses the sim, the renderer and the director with
one new system table. STORM IN 03:45 leaves room for one missed landing before
the second-best ending.

**Finding the base** (Stage 5, from the playtest). Landing near a base you
cannot see was too hard, so the descent draws a guide over the world
(`Overlay._landing_guide` in `game/scenes/story_overlay.py`): a tall beacon
mast at the base, visible from orbit, with the distance on its plate; the
100 m zone in purple along the ground, with paper posts at its ends; the
touchdown mark, an X where the current path meets the ground, in a purple
diamond once it is inside the zone; and a faint dashed purple approach curve
from low orbit (the theme's `guide_line` role). The marks show where to come
down; they do not fly the rocket (DECISIONS 54).

**Saying which key and when** (Stage 8, DECISIONS 61). The playtest found
"Burn when we're just ahead" too vague: it named no key and no place. Now
the lines point at the marks. The call ends: "When the base is just ahead, Z
for full power." and "The purple line shows the way down. X when the
touchdown mark reaches the base." As the low point first dips into the air,
`radio_deorbit` says "Keep burning. X when the touchdown mark reaches the
base." When the engine is first cut after that, Juno says "Then C for the
chute. Thin air, and only 90 metres of it." (`radio_deorbit_chute`, a
trigger with `after_moment="deorbit"`, so a cut in orbit before the burn
plays nothing, and only while the chute is still packed, `chute="packed"`,
so a pilot who has already pressed C, whose plate shows no C, does not hear
it; DECISIONS 81). When the chute opens: "Chute's out! It can't do it alone. W to brake on the
engine." The advice was flown in the pure sim before it was written: full
power with the base 10 to 30 degrees ahead, then the cut as the mark reaches
the base, came down 8 to 56 m from the base; burning much earlier lands 150
to 330 m short, which a hop over fixes; with the base only 5 degrees ahead it
cannot stop in time. Nobody has flown it by hand.

**Pip's rock** pays off in both endings (Stage 8). Before, taking it went
unremarked if the storm came first. Rescued: "And Four Minutes. The first
rock ever rescued from Mars." Snug: "Four Minutes came in out of the dust
too. Snug as a rock." The rock is a small kindness with no cost: it changes
one line in each ending and nothing else.

**Given up.** A real mission or agency (the lint bans the obvious names), Mars
at real scale, and any mechanic built on the radio delay. A weight for the
rock (about 5 kg in the climb, so the choice costs a little), offered by the
plan and left out: the climb's cargo is set by the story director
(`CREW_BOARDING` in `game/scenes/story_director.py`), which does not read
`took_rock`.

**To change it.** `RED_DUST` in `game/sim/system_gen.py`;
`game/content/story/stories/red_dust.py`; `CLOCK_S`, `BASE_RADIUS_M`,
`BASE_MAX_TOUCHDOWN` and the `EARTH_LATE_*` timings in
`game/content/story/tuning.py`; the `STORM_*` table in
`game/scenes/story_overlay.py`.

---

## 14. The interface: from "AI sloppy" to Sprue and Decals

### 14.1 What the first version got wrong

The first mockup's interface is still in the code as the theme `COZY_COSMOS`
in `game/theme.py`, and a picture of it is
[captures/current_game.png](../../captures/current_game.png). It had:

- **frosted panels**: translucent navy boxes (`ui_panel = (18, 22, 44, 190)`)
  with 14 px rounded corners (`RADIUS` in `game/ui/style.py`), floating over
  the scene on every side;
- **tracked capitals**: small labels with letter-spacing (`TRACK_LABEL`,
  `TRACK_HERO` = 20 px, as in "N I B" over a woken world);
- **teal and orange**: an amber accent and LAUNCH button
  (`ui_accent = (255, 190, 110)`) with a teal second accent
  (`ui_accent_alt = (120, 220, 200)`) on dark;
- system fonts (Avenir Next first), and a cream paper card with a rotated
  rubber stamp.

On 2026-11-27 the user found the first interface generic, "AI sloppy" in the
words DECISIONS [34](../DECISIONS.md#34-sprue-and-decals-on-one-pixel-grid-with-a-bundled-font)
records. They named three places: the HUD and panels, the type and labels,
and the colours. They did not name the rockets or the worlds, so those stayed.
And they added: "I quite like the pixel art style." (PRODUCT.md, "Brand
Commitments".)

Why it read as AI-made: every piece was competent, and every piece was the
category default for a space game, the look anything reaches for first. None
of it belonged to this game in particular. The new direction states it as the
thing to refuse: "frosted rounded panels floating over the scene, tracked
capital labels, a cyan or orange accent on dark"
([.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md)).

### 14.2 How the new world was chosen

**A roll, not a taste.** Taste had produced the default, so the direction was
assigned by a random roll in the Impeccable design pass. The roll (seed
`seed:f7710502ed17900c`, corroborated by
`.impeccable/questions/seeds/f7710502ed17900c.json`) assigned **Sprue and
Decals**, "position 4 on the grounded list".

**The decision page.** On 2026-11-27 the roll was set against alternatives on
one page, each drawn as a rough pixel mock-up of the first screen (the pad
before liftoff). The pictures are kept: all five on one sheet in
[captures/look_options.png](../../captures/look_options.png) (top row: Sprue
and Decals, Light Blue Touch Paper; middle: Sodium Sun, Napkin Orbit; bottom:
the category standard), and one each in `.impeccable/mocks/decision/`
(`kit.html`, `touchpaper.html`, `sodium.html`, `napkin.html`, `canon.html`).
The page itself is not kept, so its words are recorded here from the
session's history. **Nothing in the repo holds them:** the option names
other than Sprue and Decals, the lineage, idea and risk columns, and which
option the design agent preferred cannot be checked against any file. The
mock-up file names (kit, touchpaper, sodium, napkin, canon) and the sheet are
the only evidence in the repo.

| Option | Lineage | The idea | The risk named on the page |
|---|---|---|---|
| **Sprue and Decals** (the roll) | Plastic model kits: sprue frames, one-ink instruction sheets, waterslide decal sheets | The game is a model kit you are still building, and you fly it by reading the decals | An instruction sheet can read dry. The warmth has to come from the wording and the flame |
| **Light Blue Touch Paper** (the design agent's own first pick) | Firework wrappers and matchbox labels | Every surface is a firework label: banded, starred, loudly lettered, in the voice of the box | Loud over a long session, and it is the reading of rockets plus flame most people would reach first |
| **Sodium Sun** | A single-colour lamp filling a hazed hall | One amber lamp flattens every colour, and waking a world is the moment colour arrives. The flame is the only blue thing on screen | An hour of amber may tire unless woken worlds pay it back in full colour |
| **Napkin Orbit** | Hand-drawn technical zines | A friend who understands orbits draws on your screen in marker | Handwriting in pixels gets hard to read fast, and its mascot habit fights the faceless flame |
| **The category standard** (for comparison) | The space-game interface players expect | Dark panels, one bright accent, a round attitude gauge | Indistinguishable from the competition by design |

Four more worlds were dealt and declined. Each gave the winner one rule, which
the direction contract calls a "raise". The names and the rules are in
[.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md)
(RAISES); the risk column is from the session's history only:

| Declined world | Its risk | The rule it gave Sprue and Decals |
|---|---|---|
| Pattern Envelope (home sewing patterns) | Tissue-brown is the cosy default, and few players have opened a sewing pattern | One line grammar everywhere: solid is what exists now, dashed is what is predicted, a notch marks where two things meet |
| Agit Train (Constructivist broadsides) | A propaganda voice is the opposite of gentle | The hottest colour is rationed to what is burning or acting now |
| Full-Bleed Feed (vertical video feeds) | White glyphs over media is the overlay every app already has | The centre of the frame belongs to the world; the interface lives on edge strips, never in floating boxes |
| Event Display (collider event displays) | Near-black with neon tracks is the science-fiction look this redesign is leaving | One geometric law per view: on the map, everything concentric to the world being orbited |

The user chose Sprue and Decals the same evening. Then, by the session's
history (not recorded in the repo), three open-licence pixel faces (Departure
Mono, Pixelify Sans and Jersey 10) were downloaded to a scratch folder, with
the user's yes, to be compared side by side; Jersey 10 was bundled (section
18, DECISIONS 34).

**Why Sprue and Decals fits.** Half of this game is building a rocket out of
parts on a grid. A model kit is exactly that, and every kit object has a job
waiting for it:

| In the game | In the kit |
|---|---|
| The workshop's parts palette | Numbered parts on a sprue, cut off one at a time |
| Flight readouts | Numbered waterslide decals on one pale-blue strip |
| Hints and teaching | Instruction-sheet call-outs: a circled step number, a leader, an arrowhead |
| The flight card and the story card | A page of the instruction sheet |
| The menu | The lid of the box |
| The lantern | Part No. 1, still on its sprue |

The memorable moment the direction was built around is the pad at first
boot: the only instruction is a numbered call-out pointing at the rocket, and
the lantern hangs on the sprue as part No. 1.

The risk was named up front: an instruction sheet can read dry. The answer is
that the warmth comes from the wording ("Ages 8 to 108", "1 small flame (keep
lit)") and from the flame.

Story mode was sketched in the new world before it was built:
[captures/story_be_fast_mockups.png](../../captures/story_be_fast_mockups.png)
shows Tallow's line on the decal strip with the choices as numbered
call-outs, the cold-soak flight with an objectives decal and the DAWN IN
clock, and the abort with the clock in hazard yellow and a hot-red call-out.
The build kept the strip, the call-outs, the objectives decal and the clock.
At the time of writing two of the mock-up's ideas were drawn differently: the
abort call-out is hot-red ink with one pip per second left rather than a red
box, and when a choice is up, the line it answers sits in a caption bar above
the strip. The mock-ups are provocations, not a spec.

### 14.3 The rules of Sprue and Decals

These are the rules a new screen or widget must follow. The tokens and
component specs are in the root [DESIGN.md](../../DESIGN.md); the code is
`game/ui/kit.py` (every piece, and a `Pen` that draws them in logical
coordinates), `game/ui/stencil.py`, `game/ui/fonts.py` and the roles in
`game/theme.py`.

**1. One pixel grid.** The interface is drawn at a logical resolution of 800
by 450 at the default 1600x900 window and scaled up by a whole number,
`K = max(1, round(window height / 380))`: 2 at 1600x900, 1280x720 (640 by 360)
and 1024x576 (512 by 288), 3 at 1920x1080 (`kit.k_for`). The default was
1280x720 on a 640 by 360 grid (dividing by 360) until 2026-11-28, when the
playtest found it cramped: 1600x900 gives a quarter more width and height at
the same K. Every piece is drawn with each pixel fully on or off,
scaled with nearest-neighbour and placed at a multiple of K. One screen, one
pixel size. *Why:* mixed pixel sizes and antialiased edges are what make pixel
art look like a filter over something else. *Enforced:* `tests/test_ui_kit.py`
checks that every piece is a whole multiple of K, that every K-by-K block is
one colour and that no pixel has partial alpha;
`tests/test_ui_hud_pixels.py` checks the whole HUD the same way.

**2. Jersey 10, at one size, and stencil numerals.** Running text is Jersey
10, a pixel face with one native size (capitals 10 px, lower case 8,
descenders 2). It is never drawn at any other size, only scaled by K. It has
no bold, so emphasis comes from stencil glyphs or colour. Big numbers and
titles are **stencil glyphs drawn in code** (`game/ui/stencil.py`) at three
heights: 10 (beside the capitals), 16 (a readout) and 24 (the clock). Digits
are tabular, so a running clock never shifts. Every counter is bridged like a
real stencil, and `test_stencil_counters_are_bridged` checks that no glyph
keeps an enclosed counter. *Why:* stencil lettering is how kits, crates and
hazard signs are marked, and it makes the numbers this game is about (the
clock above all) unmistakable.

**3. The palette, and what each colour is for.** Colours are roles in
`game/theme.py` (`SPRUE_AND_DECALS`); drawing code never uses a literal.

| Role | RGB | Used for |
|---|---|---|
| `decal` | (188, 221, 232) | Pale decal-sheet blue: the strips and decals |
| `decal_edge` | (143, 188, 203) | A decal's 1 px edge, registration crosses |
| `decal_mark` | (84, 126, 152) | The small part numbers printed on decals |
| `ink`, `ink_soft`, `ink_deep` | (23, 38, 77), (60, 88, 124), (15, 26, 56) | Navy print ink, secondary text, outlines over the world |
| `paper`, `paper_rule` | (236, 241, 243), (196, 210, 220) | Cool white instruction-sheet paper (not cream) and its faint rules |
| `sprue`, `sprue_light`, `sprue_dark`, `sprue_ink` | (142, 154, 91) and shades, (58, 72, 40) | Green-grey plastic frames; "done" marks |
| `hazard` | (244, 194, 13) | Hazard yellow, striped with ink: fuel, warnings |
| `hot`, `hot_dark` | (202, 44, 36), (150, 30, 28) | The one hot red |
| `roundel` | (43, 87, 179) | The cobalt ring of a roundel decal (the world tag, the flight card's world) |
| `sky_ink`, `sky_ink_soft` | (236, 241, 243), (172, 190, 214) | Text and lines drawn straight onto the world |

Space stays deep indigo, never pure black (`space = (9, 11, 28)`). The pairs
the interface relies on are listed with a minimum ratio in `CONTRAST_PAIRS`
and checked by `test_the_palette_keeps_its_contrast`: ink on decal is 10.3:1,
ink on hazard 8.9:1, paper on hot 4.7:1, sky ink on space 17.1:1. The hot red
was darkened from the mock-up's (216, 50, 42), which gave only 4.2:1 under
paper text. The first mockup's roles (`ui_text`, `ui_accent` and so on) are
kept and mapped onto the kit, so older code still reads.

**4. The hot red is rationed.** Hot red means "burning or acting now", and
nothing decorative may use it. Today it marks the throttle bar while the
engine burns, the clock once it is past par or in a story's danger, the open
abort window's call-out, the landing ruler once the craft is below the height
where full braking had to begin, a danger toast's mark, and LAUNCH, but only
while the rocket can fly. Low fuel is a hazard-yellow chip and nearly dry
fuel is hazard tape, never hot red (`HudDrawMixin` in `game/ui/hud_draw.py`;
`test_empty_fuel_is_hazard_taped_never_hot_red`); the warp tag turns hazard
yellow while time runs fast. The menu uses no hot red because nothing is
burning; the flight card uses none because a crash is not an alarm.
*Why:* if red is everywhere it means nothing. Rationed, a glance at the screen
tells you what is live.

**5. Decals, not panels.** A decal is a flat fill with a 1 px edge and its four
corner pixels cut, the notch of a cut-out decal (`kit.decal`). No gradients,
no blur, no glass, no soft shadows, no rounded corners. The flight HUD's
readouts sit on one decal strip along the bottom edge, with registration
crosses on its top edge. In the first flights the key hints ride on top of
that strip as a strip of instruction-sheet paper, the keys in boxes, and
fold down behind it about 20 s after liftoff (DECISIONS entry 39): the
hints are part of the edge, not a box over the world.

**6. Call-outs teach.** A call-out is a circled step number, a key in a box,
a short label, and a leader with a filled arrowhead pointing at the thing it
means (`kit.draw_callout`; over the world it is printed on a small paper
plate, `callouts.draw_plate_callout`). It is the instruction sheet's way of
saying "do this, here". One call-out is one instruction: the first-boot pad
shows exactly one, and while it is up the key strip stays folded and no
toast greets the rocket.

**7. Sprue frames and part numbers.** Containers that hold a part are sprue
frames: green-grey plastic with a lit and a shaded edge, a number tab and gate
stubs (`kit.sprue`). The lantern jar hangs in one as part No. 1; the workshop's
palette is two numbered sprues; story portraits hang in them. Readouts are
numbered like decals on a sheet: 12 to 16 on the flight strip (`HUD_PARTS` in
`game/ui/style.py`), 21 upwards on the workshop's stats sheet and the evidence
list. *Why:* the numbers make the interface feel like one kit, and they give a
tutorial or a call-out something to point at by name.

**8. One line grammar.** Solid is what exists now; dashed is what is
predicted; a notch marks where two things must meet. In practice:

| Where | Solid | Dashed | Notch |
|---|---|---|---|
| Flight and map | The path you are on (in vacuum) | The path while in air (drag makes it a guess), and every later patch | |
| Workshop | A placed part's outline, the thrust arrow | The held part's footprint, the mirror axis, the thrust line's continuation to the centre of mass | The centreline, top and bottom, where the two halves meet |
| Evidence chart | The flights on record | Tomorrow's dawn (a forecast) | |
| Landing ruler | The ship's height | The braking mark | |

**9. The centre belongs to the world.** The interface hugs the edges of the
screen; only call-outs, with their leaders, point into the middle. The world
is shader-painted and is the best thing on screen; the interface should not
sit on it.

**10. The clock is the loudest readout.** In a game called Be Fast, the stencil
clock decal top right is the largest readout on screen: stencil 24 against the
strip's 16. It has three states, `normal` (decal and ink), `warning` (hazard
yellow) and `danger` (hot red with paper ink), in `kit.CLOCK_STATES`. Its size
never changes as it counts.

**11. One geometric law per view.** On the map, everything should be drawn
concentric to the world you are orbiting. The moons' rails already are
(circles round the world in view), and the home world's own huge path round
the star, which crossed the map as a faint straight line, is no longer drawn:
a ring whose radius passes one screen diagonal fades out, and past two it is
left out (`RING_HUGE_DIAG` in `game/scenes/tuning.py`, DECISIONS entry 42);
what the map still lacks is in section 14.4.

**12. Marks on the world.** Labels drawn straight onto the world (world
names, HIGH, LOW, MEET) are sky ink with a 1 px deep-ink outline in flight
(`hud_parts.outlined`), so they read on the bright day sky, the night side
and Mars alike. Call-outs and notes over the world or the workshop mat sit
on small paper plates in one navy ink, with leaders cased in paper
(`game/ui/callouts.py`, DECISIONS entry 38): outlined lettering read
smudgy on the pale sky and the sand.

**13. Motion is physical.** Toasts press on (a 2 px drop) and peel off; the
lid slides; the workshop's panels slide in from their edges in whole logical
pixels; the flight card rises. These pieces do not fade through
half-transparency. *Why:* a decal is either on the sheet or not, and alpha
fades were one of the things that made the first version look generic. A few
see-through layers remain: where one picture is laid over another, such as the
held part's preview on the build grid (`BuildScene._draw_ghost`), which is
world art rather than interface. The flight HUD used to step aside for the
flight card with a 0.2 s alpha fade; it now slides every piece off its own
edge in whole pixels (`HUD_CARD_SLIDE`, `Hud.aside`; DECISIONS entry 41).
The "HUD hidden" note simply shows for 3 s and goes.

### 14.4 Where the build still bends the rules

The design review of 2026-11-28 found these gaps. A fix pass was working on
some of them when this was written, so check a fresh hidden screenshot before
relying on any line here.

- **Floating boxes.** The flight and story cards are centred over the world;
  rule 9 wants pages that rise from the bottom. (The key-hint sheet that
  floated over the world at the left is now a strip on the bottom edge that
  folds away, and the title card keeps to an edge: DECISIONS entries 39 and
  40.)
- **The map** has no roundel decal per world (names are outlined text) and no
  notched join where a path meets its target (rules 8 and 11).
- **Sprue frames** are used on the jar, the workshop palette and the
  portraits only; the menu, the cards and the evidence board do not use them.
- **The 1 px corner notch** is too small to read at the captured sizes.
- **Stacked instructions.** In some story moments several toasts, a radio
  line and a call-out were on screen at once, against "one call-out". On
  2026-11-28 the fix pass muted free flight's narrating toasts in story
  flights (`StoryDirector.STORY_TOASTS`, `allows_toast`) and limited the
  HUD to one toast at a time, placed clear of the rocket (DECISIONS entries
  36 and 37); check a fresh capture before treating this as open. At
  1024x576 the top left is still crowded at the first title (the world tag,
  a three-line toast and the title card about 2 logical pixels apart).

**Given up.** The four losing worlds and the category standard. Rounded
panels, tracked capitals, translucency, antialiased shapes, bold type, and
any colour without a role.

**To change it.** Point `theme.ACTIVE` back at `COZY_COSMOS` and drop
`PIXEL_FONT` from the font chains to undo the look. A new widget should be
built from `kit` pieces with a `Pen`. DECISIONS
[10](../DECISIONS.md#10-colours-and-fonts-are-roles) and
[34](../DECISIONS.md#34-sprue-and-decals-on-one-pixel-grid-with-a-bundled-font);
the direction contract is
[.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md);
the tokens are in the root [DESIGN.md](../../DESIGN.md).

---

## 15. The pure sim and determinism

**Chosen.** `game/sim` imports only the standard library, numpy,
`game.config` and `game.visuals`; never pygame or moderngl. It is
deterministic for a given seed and input, and it reports what happened as
`SimEvent`s that scenes and the content layer react to. It runs at a fixed
step (`PHYSICS_DT`, 1/120 s). Runs with `--frames` advance exactly 1/60 s a
frame, seed the rocket-name generator and keep their saves in memory.

Story mode needed new physics, and it was added as generic parts, not story
code: a parachute, a sample canister, an escape tower
(`World.deploy_parachutes`, `World.fire_escape`), a failure that can be
planted (`World.inject_failure(part, "joint_leak", at_time)`), a time of day
at the pad (`game/sim/clock.py`) and a second system table. Temperature, the
storm and the endings are story data; the sim knows nothing of them.

**Why.** A pure sim can be tested headless and tuned by script, the theme
layer can change without touching physics, and a coding agent can screenshot
its own work and get the same picture every time. That last point is how this
project is checked: nobody had played it when most of it was built.
Determinism also makes replays possible later.

**Given up.** The convenience of calling audio or rendering from inside the
sim, and a variable time step.

**To change it.** Not recommended; every test and scripted check depends on
it. DECISIONS [11](../DECISIONS.md#11-the-sim-is-pure-and-speaks-through-events)
and [19](../DECISIONS.md#19-scripted-runs-never-touch-the-save-files).

---

## 16. Content isolation and the switches

**Chosen.** Anything that depends on the jam theme or the hook lives in
`game/content/` and sits behind a switch in `game/config.py`:

| Switch | Off means |
|---|---|
| `HOOK_AWAKEN` | Every world starts awake |
| `HOOK_LANTERN` | No flame, no jar |
| `FLIGHT_CLOCK` | No timed goals, no clock decal, no candle: the plain flame |
| `FLIGHT_REPORT` | No slow motion and no card; toasts only (the logbook is still kept) |
| `COLD_OPEN` | Free flight always opens the workshop |
| `STORY_MODE` | The menu does not offer STORY |
| `TUTORIAL` | No kit 0 (LEARN TO FLY) on the lid or the story picker |
| `CONTROLLER` | The keyboard and mouse only; no controller code starts |

Player-facing text lives in `game/content/strings.py`, story text in the
`.story` scripts and `game/content/story/text.py`, colours and fonts as roles
in `game/theme.py`, and numbers in each module's tuning file.

**Why.** The mockup was built before the jam theme was known, so the hook had
to be replaceable in hours. It paid off: the free-flight half of Be Fast (the
timed goals, the candle, the times on the card) was built in `game/content`,
the scenes and the HUD without touching the sim. Story mode did need new
physics, and it came in as generic parts (section 15).

**Given up.** Some convenience. The hook still reaches about twenty-five call
sites outside the folder (listed in `game/content/README.md`, "Swapping the
hook"). Two UI modules also read story text and data directly:
`game/ui/dialogue.py` and `game/ui/evidence.py` import from
`game.content.story`, an exception to "none of the six modules import each
other" in [ARCHITECTURE.md](../ARCHITECTURE.md).

**To change it.** Flip the switches; swap the hook by the table in
`game/content/README.md`. DECISIONS
[7](../DECISIONS.md#7-the-hook-lives-in-gamecontent) and
[10](../DECISIONS.md#10-colours-and-fonts-are-roles).

---

## 17. Synthesised sound and the murmur

**Chosen.** Every sound is synthesised with numpy when the game starts (the
whole bank takes about 0.3 s), and the bank's pitched sounds are tuned from
one note, E flat 3 (`AUDIO_ROOT_HZ` = 155.56), the key the six music tracks share
(it was D3 until 2026-12-03; DECISIONS entry 75). The headline idea is that **the orbit is the
instrument**: while the ship is sub-orbital a drone plays with an uneasy note
above it, and as a burn raises the low point the upper note climbs (a minor
second up to a fifth). The moment the orbit clears the air, drone and fifth
melt into an E flat major chord. You can hear that you made orbit.

Story characters speak in a **murmur**: quick syllable chirps while a line
types out, pitched and paced per character (`Voice` in
`game/content/story/cast.py`) and nudged by mood (`game/audio/murmur.py`).
The same line always makes the same chirps (seeded from the line's id). Radio
voices are band-limited to 450 to 2400 Hz and lightly driven; the narrator is
silent. The music is six bundled tracks, picked by `game/music.py` and played by
`game/music_player.py` (DECISIONS entries 75 and 76).

**Why.** There is no sound designer and nothing is downloaded, so synthesis is
the only sound the game can have. Making it from the flight itself turns sound
into information, as the lantern does for sight. For voices, the user chose
"text plus a synthesised murmur" for the jam: no files, no accounts, no
network, and no AI-made audio while the jam's rules are unread. Every spoken
line has a stable id (`frost_morning.shop.1`), so recorded voices can be
matched later without touching the scripts, and the murmur stays as the
fallback ([STORY.md](../STORY.md#voices)).

**Given up.** Recorded voices and music for now. Nobody has heard these
sounds: they were checked by numbers and spectrograms, because the agent that
wrote them cannot listen. A human listening pass is still owed
([game/audio/README.md](../../game/audio/README.md#the-listening-pass)).

**To change it.** `AUDIO_*` in `game/config.py`, the tables in
`game/audio/tuning.py`, the murmur's table at the top of
`game/audio/murmur.py`, each character's `Voice` in the story modules.

---

## 18. No bundled assets, except one font and the music

**Chosen.** The game is drawn by code and every sound effect is
synthesised. The music came later: six bundled tracks with their covers
(`assets/music/`, `game/music.py`). The one other bundled file is the Jersey 10 font,
`assets/fonts/Jersey10-Regular.ttf` (77,732 bytes), with its SIL Open Font
License beside it in `assets/fonts/Jersey10-OFL.txt`. `PIXEL_FONT` in
`game/theme.py` puts it first in every font chain; if it is missing, the
system fonts take over with one warning (`game/ui/fonts.py`).

**Why.** No artist, and nothing downloaded without the user's say. With no
asset pipeline, anyone on the team (human or agent) can change anything in a
text editor. The font is the one exception because a pixel interface needs a
face with exact pixel metrics: system fonts differ on every operating system
and are antialiased. The user agreed to open-licence font files on
2026-11-27, approved downloading three candidates to compare, and one was
bundled.

**Given up.** Hand-drawn art, recorded sound and typographic variety (one
face, one size, no bold).

**To change it.** Delete `assets/fonts/` to fall back to system fonts. Any new
asset needs the user's approval with file, source and size first. DECISIONS
[9](../DECISIONS.md#9-no-bundled-assets) and
[34](../DECISIONS.md#34-sprue-and-decals-on-one-pixel-grid-with-a-bundled-font).

---

## 19. Choices still open

| Question | Where it is tracked |
|---|---|
| ~~The dedication's wording; a person must review it before it ships~~ | Approved 2026-11-29 ([STORY.md](../STORY.md#open-questions), `# DEDICATION` in `frost_morning.story`) |
| The jam's rules on code written before the theme and on AI-made assets | [THEME.md](../THEME.md#open), [ROADMAP.md](../ROADMAP.md) section 1 |
| Whether "Far Lantern" stays as the title | DECISIONS [14](../DECISIONS.md#14-working-title) |
| A third story | [STORY.md](../STORY.md#open-questions) |
| Recorded voices for the jam | [STORY.md](../STORY.md#voices) |
| A real-time clock for free flight instead of sim time | Section 8 above |
| Whether the first rocket should be honestly under-fuelled | DECISIONS [17](../DECISIONS.md#17-adrift-is-an-ending) |
| A human playtest and listening pass | [tocome.md](tocome.md), "One human playtest" and "Listening pass" |

Features that are planned but not built (an About page, music, saving and
progression, more of the tutorial) are in [tocome.md](tocome.md). Controller
support and the Controls page are built (Stage 7.5), but no real controller
has been tried: a person should plug in a PlayStation and an Xbox pad and
check the buttons and pictures.

---

## 20. Quick index: to change this, look here

| To change | Look here | Record |
|---|---|---|
| World sizes and gravity | `SYSTEM`, `RED_DUST` in `game/sim/system_gen.py` | DECISIONS 2 |
| The flame's feel, the candle's burn | `LANTERN_*`, `CANDLE_*` in `game/content/tuning.py` | DECISIONS 7, 31 |
| Waking | `AWAKEN_*` in `game/content/tuning.py`, `Discoveries.on_event` | DECISIONS 22 |
| Goal pars and tiers | `GOAL_TIMES` in `game/content/tuning.py`; wording under "Be Fast" in `strings.py` | DECISIONS 31 |
| Crash card rules and wording | `report.py`, `strings.REPORT_*`, `REPORT_*` in both tuning files | DECISIONS 16, 17, 26 |
| The menu | `game/scenes/menu.py`, `game/ui/menu.py`, "Menu" in `strings.py` | DECISIONS 32 |
| Story clocks and budgets | `game/content/story/tuning.py` | DECISIONS 33 |
| Story beats, quests, the meeting rule | `game/content/story/stories/` | STORY.md |
| Story words | `game/content/story/scripts/*.story` (the writer's), `story/text.py` | DECISIONS 35 |
| Real-world words the stories may not use | `BANNED_TERMS`, `BANNED_DATES` in `game/content/story/lint.py` | STORY.md |
| The storm | `STORM_*` in `game/scenes/story_overlay.py` | |
| Colours and fonts | Roles in `game/theme.py` | DECISIONS 10, 34 |
| Interface pieces | `game/ui/kit.py`, `game/ui/stencil.py` | DECISIONS 34 |
| Sounds | `game/audio/tuning.py`, `AUDIO_*` in `game/config.py` | |
| Murmur voices | `Voice` rows in the story modules, the table in `game/audio/murmur.py` | |
| Feature switches | `game/config.py` | DECISIONS 7 |
| Default keys and pad buttons, dead zones | `game/input/defaults.py`, `game/input/tuning.py`; a player's own on the Controls page (`saves/controls.json`) | |
