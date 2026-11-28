# Story mode

**Status: built.** Planned on 2026-11-27 and built by 2026-11-28. Both
stories play end to end, through every ending, in the real scenes:
`tools/story_smoke.py` plays five scripted runs and prints
`STORY SMOKE OK`. No person has played a story, read one aloud or timed one
by hand. Story mode is the second choice on the menu, switched on and off
with `config.STORY_MODE`; free flight is unchanged by it.

This document is the plan and the record of what was decided. The player's
view, beat by beat and ending by ending, is
[handbook/explanation.md](handbook/explanation.md) sections 11 to 14; how
the engine and the scenes work is
[handbook/architecture_advanced.md](handbook/architecture_advanced.md)
sections 14 and 15; why the stories are shaped as they are is
[handbook/design.md](handbook/design.md) sections 11 to 13. Writers start
with [game/content/story/README.md](../game/content/story/README.md) (the
script format, the voice guides and the line we hold).

## Contents

1. [Decisions so far](#decisions-so-far)
2. [The shape every story shares](#the-shape-every-story-shares)
3. [Story 1: Frost Morning](#story-1-frost-morning-about-5-minutes)
4. [Story 2: Red Dust](#story-2-red-dust-about-4-minutes)
5. [Measured run times](#measured-run-times)
6. [Getting in: the menu](#getting-in-the-menu)
7. [Systems, as built](#systems-as-built)
8. [The script format](#the-script-format)
9. [Writing for five minutes](#writing-for-five-minutes)
10. [Voices](#voices)
11. [Cut lines](#cut-lines)
12. [Risks](#risks)
13. [Open questions](#open-questions)

## Decisions so far

| Question | Answer |
|---|---|
| Jam theme | **Be Fast** ([THEME.md](THEME.md)). Every story runs against a clock |
| How long | **At most 4 to 5 minutes per story**, played start to finish by someone new to it ([DECISIONS.md](DECISIONS.md), entry 33; `RUN_TIME_MAX_S` = 300 s in `game/content/story/tuning.py`) |
| How many | **Two short stories**, room for a third: Frost Morning and Red Dust |
| Real or fictional | Fictional. Frost Morning carries the real lessons of a real disaster; Red Dust is an invented rescue in an invented 2042 |
| The clocks | **DAWN IN 03:45** (Frost Morning, 225 s) and **STORM IN 04:30** (Red Dust, 270 s): `CLOCK_S`. Both turn to their warning state at 60 s left and to danger (the hot red) at 30 s (`CLOCK_WARN_S`, `CLOCK_DANGER_S`) |
| Frost Morning's afternoon launch | **Watched**, not flown: a T-5 countdown, then the crew's autopilot flies it to orbit (`Quest.autopilot`) |
| Voices | Text plus a synthesised murmur per character (`game/audio/murmur.py`). Recorded voices can come later without changing the scripts |
| Look | Sprue and Decals, the pixel interface |
| Getting in | The menu: FREE FLIGHT, or STORY and then a story picker |

## The shape every story shares

A story is a list of **beats**, each a scene (a knot of the `.story`
script played over a backdrop), a flight (a quest with objectives, flown
with a ready-made rocket) or the story card:

```
scene (30-60 s) -> flight (60-120 s) -> scene (30-60 s) -> flight or ending (30-90 s) -> card
```

- **A clock from the first second.** A stencil decal top right counts down.
  Scenes spend it in real seconds while lines are read; flights spend it in
  simulated seconds, so time warp spends it faster. It stops at 00:00 and at
  the beat that stops it, and it is put away once an ending plays (it stays
  away through the credits).
- **The rocket is ready.** Story flights start on the pad, in a low orbit,
  or standing where the last flight landed, at the story's time of day. No
  workshop: building is free flight's. Story flights fly in a sandbox, so
  free flight's rocket, logbook, worlds and bests never see them.
- **Running out of time changes the ending, never ends the game.** There is
  always a second-best ending, and nobody dies on screen.
- **A failed flight is played again** after a kind hint card (`R`, Space or
  Enter); the clock keeps running. A skippable flight also offers `G`, "Go on
  without it".
- **Your lantern is a candle** that burns down with the story's clock.
- **A story card at the end**: the ending you reached, the time it took, and
  your best time to that ending. It stamps NEW BEST only for the story's
  best ending (its first in `Story.endings`: Held, Rescued), never for the
  second-best one.
- **Saved as you go.** The run is saved after every beat and on Esc; the
  picker resumes it at the start of its beat, or "Start over" (`R`) begins
  it again.

## Story 1: Frost Morning (about 5 minutes)

> The biggest rocket Tarn has ever built launches at dawn, on the coldest
> morning anyone can remember. You are the newest apprentice in the booster
> shop, and you have noticed what the cold does to a seal. Be fast, so they
> don't have to be.

### Drawn from, and the line we hold

Inspired by the loss of the Space Shuttle Challenger (STS-51-L) on 28 January
1986. What the story borrows, because it made the loss preventable:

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
  of the seal material, squeezed in a clamp, into iced water and showed it did
  not spring back.
- **No way out.** The shuttle had no system to pull the crew clear.

These were checked on 2026-11-28 against published sources: the Rogers
Commission report (volume 1, chapter 5 and appendix, on NASA's history site),
NASA's STS-51-L crew page, Physics Today and Nature (1986) on Feynman's
demonstration, and the University of Chicago Press page for Vaughan's book.
They are here so writers understand the event, not to be reproduced; anything
shown to a player still needs a person's review.

The line: no real names, likenesses, mission names, dates or vehicle shapes
in the game; the only mention of the real event is a short dedication in the
credits, reviewed by a person before it ships. Nobody dies on screen. No
villain: the antagonist is pressure. No imitated real voices. The script
lint (`game/content/story/lint.py`, `BANNED_TERMS`) enforces the names part:
real-world names and dates fail anywhere in a script, comments included,
except in the block under the `# DRAFT` comment in the `credits` knot, which
holds the dedication. **That dedication is still a draft** and needs a
person's approval.

### Cast: lantern-folk

Living flames in jars, like the pilot in free flight, with no faces and no
hands. Cold is what a flame fears. Feeling shows in the flame (it sinks,
leans, gutters, brightens), driven by each line's mood.

| Name | Who | Jar and flame |
|---|---|---|
| You | Apprentice in the booster shop | The free-flight jar |
| Tallow | Old seal engineer, your mentor | Dented copper jar, sooty glass, slow steady flame |
| Director Sconce | Runs the launch; carries the planet's hopes | Tall polished jar, tidy flame that gutters under stress |
| Captain Votive | Commands the Long Lantern (crew: Votive, Ember and Moss) | Squat travel jar, calm blue-white flame |
| Gauge | Keeps the weather, reads out the temperature | Thin jar with a thermometer on the side |

Ember and Moss are names on the crew list only; they do not speak.

### The beats, as built

From `BEATS` in `game/content/story/stories/frost_morning.py`; the reading
budgets are `BEAT_BUDGET_S` in `game/content/story/tuning.py`.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `shop` | scene | 40 | Night in the booster shop. Tallow squeezes a seal: it springs back. Gauge: dawn in under four minutes, minus four. The clock starts: DAWN IN 03:45 | `cold_soak`; `too_late` if the clock is out |
| `cold_soak` | flight | 90 | The Sample Kettle (legs, a Wick engine, a short tank 10 % full, a sample canister, a parachute; no pod), from the pad at night: carry the seal above the air (it peaks at about 190 m and is home in about 23 s), open the parachute (`C`), land within 200 m of the pad under 6 m/s. Earns the stiff seal | `meeting`; `too_late` if the clock runs out mid-flight; skippable (`G`) |
| `meeting` | scene | 60 | The case, scored. Show the stiff seal in meltwater, Gauge's chart of every flight, the usual chart of damaged flights (the trap), or ask Tallow. The seal and the full chart together hold the launch. If dawn comes mid-meeting, the kettle boils at the next choice (`Beat.out_knot` = `kettle_boils`) and Sconce decides with what has been shown. Stops the clock | `held` or `launched` |
| `too_late` | scene | 15 | Dawn came first. Tallow, quietly: there is still the tower. Stops the clock | `launched` |
| `held` | scene | 15 | The pad in the afternoon, two lines: Gauge's reading ("Two in the afternoon, plus thirteen at the pad") and Votive's "Watch us go, apprentice." | `afternoon_launch` |
| `afternoon_launch` | flight | 30 | **Watched**: T-5, then the crew's autopilot flies the Long Lantern to orbit | `ending_held` |
| `launched` | scene | 15 | The pad at dawn, minus four. What to watch for: a plume at a booster, three seconds to press `E`, then `C` | `dawn_launch` |
| `dawn_launch` | flight | 30 | Two seconds after liftoff a joint leaks at a booster (the sim's injected `joint_leak`). Fire the escape tower within 3 s, open the parachute, land the pod under 6 m/s. A miss restarts ten seconds before liftoff, with a plainer hint after two misses | `ending_pulled_away` |
| `ending_held` | scene | 20 | A few nights later Corra, the ice moon, lights up: the crew woke it. Records the ending **Held** | `credits` |
| `ending_pulled_away` | scene | 20 | The crew in blankets, being given a lot of tea. The Long Lantern is gone; none of them is. Records the ending **Pulled Away** | `credits` |
| `credits` | scene | 20 | Tallow thanks you; then the DRAFT dedication | `card` |
| `card` | card | 10 | Held or Pulled Away, the time, the best | the picker |

| The real lesson | What the player does |
|---|---|
| Cold makes the seal stiff | Fly the seal through the freezing night; it comes back stiff |
| Show all the data | The chart of every flight persuades; the damaged-only chart does not |
| The simple demonstration wins | The meltwater cup is the strongest move, earned by flying well |
| "It worked last time" | Tallow and Sconce say it; the chart answers it |
| Listen to the engineers | Sconce, going at dawn: "Tallow, thank you for telling me. Please keep telling me." In Pulled Away: "You told me for years, Tallow." |
| A way out saves lives | The escape tower and the parachute exist, so the dawn launch is survivable: "The Long Lantern is gone. None of us is." |
| Hurry is the danger | You hurry so the launch does not have to. Held: "Disappointed and safe." Pulled Away: "I heard the words, but I was in a hurry." |

The meeting's scoring, the chart's invented data and every path through it
are in [handbook/explanation.md](handbook/explanation.md) section 12.5. The
lint plays every meeting path (`game/content/story/lint_meeting.py`) and
checks that the launch is held only on a path that showed both the seal and
the full chart.

## Story 2: Red Dust (about 4 minutes)

> Mars, 2042. A dust storm is coming over the ridge and the crew's ride home
> is broken. Your rescue lander took six months to get here. You have four
> minutes.

(The pitch from the planning day. In the game the storm clock starts at
STORM IN 04:30; the narrator says "four and a half minutes", and by the end
of the call Rhee says "You've got four".)

The line we hold: Mars and its two moons are real, and the sim's map names
them. Everything else is invented: the base, the crew, the year, the
lander. No real missions, agencies, companies, people or named places on
Mars.

### Setting

The story runs in a second little solar system (`RED_DUST` in
`game/sim/system_gen.py`) with the same physics and scale: a toy Mars
1200 m in radius with 3 m/s^2 of gravity and thin air 90 m deep, its two
tiny moons Phobos and Deimos, and a distant Earth. The rescue lander starts
in a low orbit of Mars (144 m), 90 degrees before the base; the long
journey is already over. Mars's worlds never sleep. The full tables are in
[PHYSICS.md](PHYSICS.md) section 3.

### Cast

People, in pixel-art helmets whose tinted visors hide their faces; each
helmet has its own colour and stickers, like decals on a kit. A mood tilts
and bobs the helmet.

| Name | Who |
|---|---|
| You | Pilot of the rescue lander. Never speaks: your voice is the choice at boarding, and the flying |
| Commander Rhee | Leads the base crew; calm, counts everything |
| Juno | The base's engineer; jokes when scared |
| Pip | The youngest scientist; first time off Earth |
| Mission (radio) | Earth, twenty minutes behind; only ever arrives late. A running gag and the point: nobody can help you be fast |

### The beats, as built

From `BEATS` in `game/content/story/stories/red_dust.py`. The storm can end
the story at any beat: when the clock runs out, the run goes to
`ending_snug`.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `call` | scene | 30 | Mars from orbit. The narrator gives the four and a half minutes; Rhee: three of us and an ascent engine that won't light. STORM IN 04:30 starts | `down` |
| `down` | flight | 90 | The Second Wind (legs, Wick engine, tall tank, pod, parachute), steering help already on retrograde, so the call only says when to burn ("Burn when we're just ahead"): leave orbit and land within 100 m of the base under 5 m/s. Rhee's deorbit line says `X`, engine off, when the line ends at the base; the chute's line says `W` for some engine, because the thin air's parachute cannot land it alone. Off screen, the base is shown by an edge tag; low and falling fast, the call-out becomes `Z X`. A landing too far away or a little hard is a radio line offering a hop or `R`. A crash, or a bump that knocks the engine off (`part_lost`), fails it | `boarding` |
| `boarding` | scene | 15 | Three small figures run to the lander, one waves. Pip asks if their first Mars rock can come: the one choice. Rhee: "Three aboard, and your tanks topped up from ours. Go." | `up` |
| `up` | flight | 60 | Three crew aboard (240 kg): climb back to orbit, above the storm's dust. It starts as `R` would start it, however the landing went: engine off, steering help on hold, tanks at 70 % (`CLIMB_FUEL`). A crash or a lost engine fails it. Stops the clock | `ending_rescued` |
| `ending_rescued` | scene | 20 | From orbit, the storm tucks the base in below. Earth's message finally warns of a storm. Records **Rescued** | `card` |
| `ending_snug` | scene | 20 | A week of orange dark inside the lander; everyone is safe and flies when it clears. Records **Snug** | `card` |
| `card` | card | 10 | Rescued or Snug, the time, the best | the picker |

Be Fast here is literal: the storm. Its front is drawn on Mars and on the
map, sweeping toward the base as the clock runs down
(`game/scenes/story_overlay.py`, `Storm`). A third story could use the same
frame.

## Measured run times

`tools/story_smoke.py` at 1280x720, re-measured on 2026-11-28 after the
cold soak's 10 % tank, the meeting's out knot and the Red Dust climb refit
(`STORY SMOKE OK`; the times did not change with `--no-shots`). The
scripted player spends
the lint's reading estimate for every line on the clock, and uses the sim's
autopilots where hands would be. A run time includes 10 s for reading the
card.

| Run | Path | Ending | Run time | Clock left when it stopped |
|---|---|---|---|---|
| `frost_held` | the intended way: cold soak flown, seal then full chart, afternoon watched | Held | 3:03 | 02:02 |
| `frost_pulled` | meeting lost, first abort missed on purpose, second fired | Pulled Away | 3:44 | 01:54 |
| `frost_too_late` | dawn forced during the cold soak | Pulled Away | 2:21 | forced to 00:00 |
| `red_rescued` | the intended way, the rock taken | Rescued | 2:34 | 02:26 |
| `red_snug` | the storm forced during the descent | Snug | 1:06 | forced to 00:00 |

All five are inside the five-minute rule. A real first run is slower than a
script: the planned run times shown on the picker are 4:30 and 4:00
(`RUN_TIME_S`). Frost Morning has no hard cap. Its clock bounds the time to
the end of the meeting (dawn mid-meeting boils the kettle at the next
choice), but not the launch after it, so a player who misses many aborts
can run past five minutes. **Nobody has timed a human run.**

## Getting in: the menu

As built (`game/scenes/menu.py`, drawn by `game/ui/menu.py`):

- **Title screen**: the lid of a model-kit box. FAR LANTERN in stencil, the
  rocket on the pad as box art (drawn by the real renderer), "1:72" and
  other box-lid jokes (the "In the box" list counts the parts and worlds).
- **Two kits**: `1` FREE FLIGHT and `2` STORY. Keys and mouse.
- **Story picker**: one kit box per story, with its run time, the best
  ending you have reached and your best time to it, and "Paused" with the
  clock for a run that was put down. The box art follows the highlighted
  story. `R` Start over appears under a paused run and begins it again from
  the top.
- **Free flight** keeps the cold open for a first-timer (the pad, one key
  call-out) and the workshop for a returning player.
- `--story NAME`, `--scene` and `--preset` skip the menu.

## Systems, as built

| System | Where | What |
|---|---|---|
| Script parser, runner, state | `game/content/story/script.py`, `runner.py`, `state.py` | Parse `.story` files into knots; step them line by line; a run's variables, beat, clock and evidence |
| Per-story data | `game/content/story/stories/frost_morning.py`, `red_dust.py` | One module per story: cast, beats, quests, sites, endings, radio knots |
| Flow and quests | `game/content/story/flow.py`, `quests.py` | Beats in order with branches and the clock's way out; objectives, triggers for radio lines, failure reasons |
| Story clock | `game/content/story/clock.py` | A countdown per story that scenes and flights spend, saved with the run |
| Records | `game/content/story/records.py` | Endings reached, best times, the run in progress (`StoryProgress`, saved in `progress.json`) |
| Lint | `game/content/story/lint.py`, `lint_meeting.py`, `paths.py`; `tools/story_lint.py` | Format, references, reading budgets, banned real-world names, every meeting path |
| Words and numbers | `game/content/story/text.py`, `tuning.py` | Every story label; every story number |
| Second solar system | `game/sim/system_gen.py` (`RED_DUST`, `SYSTEMS`) | Mars, Phobos, Deimos, Earth and a sun |
| Parachute, canister, escape tower | `game/sim/parts.py`, `parachute.py`, `escape.py`; `game/art/safety_parts.py` | Generic parts; events `chute_armed`, `chute_open`, `chute_torn`, `chute_spent`, `escape_fired`, `escape_jettisoned` |
| Failure injection | `game/sim/failure.py` | `World.inject_failure(part, "joint_leak", at_time)`; events `failure` and `breakup` |
| World clock | `game/sim/clock.py` | Start a world at a named time of day (worlds do not spin, so the pad's local time is the home world's place in its year) |
| Mission rockets | `game/sim/missions.py` | The Sample Kettle, the Long Lantern, the Second Wind, and where each starts |
| Menu and story picker | `game/scenes/menu.py`, `game/ui/menu.py` | The kit-box lid and the picker |
| Story scenes | `game/scenes/story.py`, `story_stage.py`; `game/ui/dialogue.py`, `portraits.py`, `evidence.py` | Dialogue on the decal strip, jar and helmet portraits, choices, backdrops, the evidence board, the story card |
| A run across scenes | `game/scenes/story_flow.py` | `StoryFlow`: starts, saves and resumes a run, hands flights to the director |
| Story director | `game/scenes/story_director.py`, `story_overlay.py` | Runs a story's flights inside the flight scene: clock, objectives, radio, call-outs, edge tags, the leak and the abort, the hint card, the storm. Its hooks include `allows_toast(topic)` (only `STORY_TOASTS` get through `flight_effects.say`) and `wants_opening_hint()` (whether the SPACE call-out is the next step) |
| Murmur voices | `game/audio/murmur.py` | Syllable chirps per character, deterministic |
| Story smoke | `tools/story_smoke.py` | Plays every story to every ending, hidden, and prints `STORY SMOKE OK` |

The sim stays pure: temperature, storms and endings are story data; the sim
only knows parachutes, towers and leaking joints.

## The script format

Writers edit plain text files in `game/content/story/scripts/`. The full
rules are in [game/content/story/README.md](../game/content/story/README.md);
in short:

```
=== shop
@backdrop shop night
TALLOW: Squeeze it. Feel it spring back? That is its whole job.
* I'll fly it up. -> fly
* How long have we got? -> time

=== time
GAUGE: Dawn in under four minutes.
-> fly
```

| Line | Means |
|---|---|
| `=== name` | Starts a knot |
| `NAME: text` or `NAME (mood): text` | A spoken line |
| `* text -> knot`, optionally followed by `@if CONDITION` | A choice |
| `-> knot`, `-> END` | Jump |
| `@set`, `@add`, `@if CONDITION -> knot` | Variables and branching |
| `@backdrop`, `@title`, `@wait`, `@evidence`, `@show`, `@demo`, `@ending` | Commands for the game |

Every spoken line has a stable id (`frost_morning.shop.1`) so recorded voice
files can be matched later. After any edit run `tools/story_lint.py` and
`tools/story_smoke.py`. Numbers said aloud must agree with
`game/content/story/tuning.py`.

## Writing for five minutes

- A scene is at most about 8 spoken lines; a radio line is under about 60
  characters and helps you fly.
- Every scene has one choice that matters, or none.
- Say the time out loud at least once per scene.
- Warm, gentle, a little funny, British spelling. A human edits every line
  before the jam ends.

The lint holds each scene to its reading budget (`BEAT_BUDGET_S`, with 25 %
slack), estimated at one second per line plus 20 characters a second.

## Voices

Text plus a murmur: quick syllable chirps while the text types out, pitched
and paced per character, made by the game's own audio code
(`game/audio/murmur.py`; each speaker's `Voice` is a row in the story
module). No files, no accounts, no network. Nobody has heard it.

Recorded voices later, if wanted: a `tools/voice_render.py` (not written yet) that sends each
line once to a text-to-speech service (ElevenLabs, or Google Cloud
Text-to-Speech with Chirp 3 HD voices) and saves `assets/voice/<line id>.ogg`.
It needs your own account and key, adds AI-made audio to the project (check
the jam's rules first), and the murmur stays as the fallback. The plan is in
[handbook/tocome.md](handbook/tocome.md) section 11.5.

## Cut lines

None was needed: everything below was built. Kept in case time runs short
later. Cut in this order:

1. Red Dust's boarding animation (a card says "All aboard").
2. Frost Morning's afternoon launch (it becomes a short scene).
3. The story picker (stories play in order from the Story button).
4. Portrait animation (still portraits).

Never cut: the clocks, the meeting's choices, the abort, the dedication.

## Risks

| Risk | Mitigation | Status |
|---|---|---|
| A real tragedy in a cozy game reads as tasteless | Lantern-folk, nobody dies on screen, no villain, the dedication reviewed by a person | The dedication is still a draft |
| A run takes longer than 5 minutes | Every beat has a reading budget; the story smoke fails a timed run over 5 minutes; the clock caps the time to the end of the meeting (the kettle boils at dawn) | Scripted runs pass; no human timing yet; Frost Morning's dawn launch has no cap |
| Generated dialogue reads generic | A voice guide per character, a reviewer cutting AI habits, a human edit pass | A writing pass was under way on 2026-11-28; no human has edited a line |
| The abort or the Mars landing is too hard | Generous windows, restarts close to the hard moment, plainer hints after two misses | Nobody has flown either by hand |

## Open questions

1. The dedication's wording (a person must approve it).
2. ~~Does the player fly ending A's launch, or watch it?~~ Decided: watched.
3. A third story, if time allows ([handbook/tocome.md](handbook/tocome.md)
   section 11.6).
4. Recorded voices for the jam or not, after reading the jam's rules.
5. Frost Morning's hard cap. Cutting the meeting short at dawn is done
   (the kettle boils, [DECISIONS.md](DECISIONS.md) entry 44); a shorter
   clock or skipping beats after too-late are still open
   ([handbook/tocome.md](handbook/tocome.md) section 11.4).
6. An About page that tells the real story behind Frost Morning
   ([handbook/tocome.md](handbook/tocome.md) section 4.2); its wording, like
   the dedication's, needs a person's approval.
