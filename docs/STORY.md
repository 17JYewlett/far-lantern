# Story mode

**Status: built.** Planned on 2026-11-27 and built by 2026-11-28. All three
stories play end to end, through every ending, in the real scenes:
`tools/story_smoke.py` plays seven scripted runs and prints
`STORY SMOKE OK`. One person played them on 2026-11-28
([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)), and what they found was
reworked in Stages 3 to 8 of
[IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md). Nobody has played the
reworked stories, read one aloud or timed one by hand. Story mode is kit 2 on the menu, switched on and off with
`config.STORY_MODE`; the third story, *Round Before Tea*, is the tutorial and
is also kit 0 on the lid, behind `config.TUTORIAL`. Free flight is unchanged
by either.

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
5. [Story 3: Round Before Tea, the tutorial](#story-3-round-before-tea-the-tutorial-about-3-minutes)
6. [Measured run times](#measured-run-times)
7. [Getting in: the menu](#getting-in-the-menu)
8. [Systems, as built](#systems-as-built)
9. [The script format](#the-script-format)
10. [Writing for five minutes](#writing-for-five-minutes)
11. [Voices](#voices)
12. [Cut lines](#cut-lines)
13. [Risks](#risks)
14. [Open questions](#open-questions)

## Decisions so far

| Question | Answer |
|---|---|
| Jam theme | **Be Fast** ([THEME.md](THEME.md)). Every story runs against a clock |
| How long | **At most 4 to 5 minutes per story**, played start to finish by someone new to it ([DECISIONS.md](DECISIONS.md), entry 33; `RUN_TIME_MAX_S` = 300 s in `game/content/story/tuning.py`) |
| How many | **Three short stories**: Frost Morning, Red Dust and Round Before Tea (the tutorial, added 2026-11-28) |
| Real or fictional | Fictional. Frost Morning carries the real lessons of a real disaster; Red Dust is an invented rescue in an invented 2042; Round Before Tea is a gentle prequel among Frost Morning's lantern-folk |
| The worlds | The real Solar System at toy scale: the lantern-folk live on Earth, and the Long Lantern flies to wake Europa ([DECISIONS.md](DECISIONS.md), entries 50 and 53). Red Dust has its own little system round Mars |
| The clocks | **DAWN IN 02:30** (Frost Morning, 150 s), **STORM IN 03:45** (Red Dust, 225 s) and **TEA IN 03:30** (Round Before Tea, 210 s): `CLOCK_S`. They run **only in flight**: a scene holds the clock while it is read ([DECISIONS.md](DECISIONS.md), entry 48). All three turn to their warning state at 60 s left and to danger (the hot red) at 30 s (`CLOCK_WARN_S`, `CLOCK_DANGER_S`) |
| Keys in lines | A line names a key as a key word, `{key:ACTION}`, so it says the player's own key or button ([DECISIONS.md](DECISIONS.md), entry 58) |
| The tutorial | **A third short story**, not the sheet-based tutorial first planned: the story engine already had objectives with tick boxes, key call-outs, radio lines, a hint card and `R`, a clock, endings, a card and saved progress ([DECISIONS.md](DECISIONS.md), entry 46) |
| Frost Morning's afternoon launch | **Watched**, not flown: a T-5 countdown, then the crew's autopilot flies it to orbit (`Quest.autopilot`) |
| Voices | Text plus a synthesised murmur per character (`game/audio/murmur.py`). Recorded voices can come later without changing the scripts |
| Look | Sprue and Decals, the pixel interface |
| Getting in | The menu: `0` LEARN TO FLY (the tutorial, highlighted for a first-time player), `1` FREE FLIGHT, or `2` STORY and then a story picker where the tutorial is `0` too |

## The shape every story shares

A story is a list of **beats**, each a scene (a knot of the `.story`
script played over a backdrop), a flight (a quest with objectives, flown
with a ready-made rocket) or the story card:

```
scene (30-60 s) -> flight (60-120 s) -> scene (30-60 s) -> flight or ending (30-90 s) -> card
```

- **A clock that runs only in flight.** A stencil decal top right counts
  down. A scene holds it, so lines can be read at any pace; the reading
  still counts in the run's time on the story card
  (`StoryState.pass_time`). Flights spend it in simulated seconds, so time
  warp spends it faster, unless the flight says otherwise
  (`Flight.warp_spends_clock` False: real seconds, as in the tutorial,
  whose lesson in faster time must not burn the tea). It stops at 00:00
  and at the beat that stops it, and it is put away once an ending plays
  (it stays away through the credits).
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
  best ending (its first in `Story.endings`: Held, Rescued, Home for Tea),
  never for the second-best one.
- **Saved as you go.** The run is saved after every beat and on Esc; the
  picker resumes it at the start of its beat, or "Start over" (`R`) begins
  it again.

## Story 1: Frost Morning (about 5 minutes)

> The biggest rocket the lantern-folk have ever built launches at dawn, on the coldest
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

The line: no real people, places, likenesses, mission names, dates, agencies
or vehicle shapes in the game; the only mention of the real event is a short
dedication in the credits, reviewed by a person before it ships and never
reworded without one. The worlds are the exception: the lantern-folk live on
Earth, and the Long Lantern flies to wake Europa (the person's decision,
2026-11-28). Nobody dies on screen. No villain: the antagonist is pressure. No
imitated real voices. The script lint (`game/content/story/lint.py`,
`BANNED_TERMS`) enforces the names part: real-world names and dates fail
anywhere in a script, comments included, except in the block under the
`# DEDICATION` (or `# DRAFT`) comment in the `credits` knot, which holds the dedication; the sim's
worlds (`ALLOWED_WORLDS`) are not on the list, and a test holds every banned
term clear of them. A person approved the dedication wording on 2026-11-29.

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
| `shop` | scene | 40 | Night. The Long Lantern stands on the pad, the rocket the picker showed; Captain Votive, Ember and Moss are aboard, to fly at dawn and wake Europa. Tallow knows you from Round Before Tea. He explains a booster joint's rubber seal with the diagram (`@demo seal_squeeze`, put away with `@demo off`): too slow in the cold, and booster fire gets out through the seam. Gauge: dawn in two and a half minutes, minus four. Then the test pad (`@backdrop test_pad night`): the Sample Kettle will carry a test joint up where it is colder than dawn (the air ends at 140 m, ten per cent fuel, three seconds above it). DAWN IN 02:30 is set; it runs from the cold soak | `cold_soak`; `too_late` if the clock is out |
| `cold_soak` | flight | 90 | The Cold Booster Joint Test, five boxes, each with its own call-out. The Sample Kettle (legs, a Wick engine, a short tank 10 % full, the canister that is the test joint, a parachute; no pod) from the pad at night: `Space` to lift off; up past the air, 140 m; three seconds above it (`SOAK_S`), when Gauge pressures the joint and hot gas gets past the seal; `C` for the chute; land within 200 m of the pad under 6 m/s. Flown straight up it tops out at about 197 m and is home in about 23 s. Earns the scorched test seal (`stiff_seal`) | `meeting`; `too_late` if the clock runs out mid-flight; skippable (`G`) |
| `meeting` | scene | 60 | The case, scored. Director Sconce opens it himself with his chart of the damaged flights only (flight 4, scorched at plus 24: "So it's not the cold"; `MeetingRule.opener`, no choice and no score). The player answers in any order: the scorched seal in meltwater (only if the test came home), Gauge's chart of all twelve flights, or asking Tallow. The seal and the full chart together hold the launch, and Tallow speaks up on his own first if nobody asked him (`must_hear`), so "It worked last time" is heard on every path that holds. Without the seal, once the chart and Tallow are heard, the kettle boils and Sconce says what he was missing. A clock already out jumps to `kettle_boils` at the next choice (`Beat.out_knot`). Stops the clock | `held` or `launched` |
| `too_late` | scene | 15 | Dawn came first. Tallow, quietly: there is still the tower. Stops the clock | `launched` |
| `held` | scene | 15 | The pad in the afternoon, two lines: Gauge's reading ("Two in the afternoon, plus thirteen at the pad") and Votive's "Watch us go, apprentice." | `afternoon_launch` |
| `afternoon_launch` | flight | 30 | **Watched**: T-5, then the crew's autopilot flies the Long Lantern to orbit | `ending_held` |
| `launched` | scene | 15 | The pad at dawn, minus four. You saw what a cold joint does, so Tallow puts you on the abort switch: if a booster leaks, `E` fires the escape tower. Votive: three seconds | `dawn_launch` |
| `dawn_launch` | flight | 30 | Two seconds after liftoff a joint leaks at a booster (the sim's injected `joint_leak`). Fire the escape tower within 3 s, open the parachute (`C`), land the pod under 6 m/s. The pod's canopy has its own urgent line (`radio_abort_chute`: nothing more to press). A miss restarts ten seconds before liftoff, with a plainer hint after two misses | `ending_pulled_away` |
| `ending_held` | scene | 20 | A few nights later Europa lights up: the crew landed, and the sleeping moon woke. Records the ending **Held** | `credits` |
| `ending_pulled_away` | scene | 20 | The crew in blankets, being given a lot of tea. The Long Lantern is gone; none of them is. Records the ending **Pulled Away** | `credits` |
| `credits` | scene | 20 | The dedication, alone, under `# DEDICATION` (Tallow's "Thank you for playing" before it is gone) | `card` |
| `card` | card | 10 | Held or Pulled Away, the time, the best | the picker |

| The real lesson | What the player does |
|---|---|
| Cold makes the seal stiff | Fly a pressurised test joint into the cold above the air: hot gas gets past its seal, and it comes home scorched |
| Show all the data | Sconce leans on the chart of damaged flights only; the chart of every flight answers it |
| The simple demonstration wins | The scorched seal in the meltwater cup, earned by flying the test well |
| "It worked last time" | Tallow says it on every path that holds the launch; the chart answers it |
| Listen to the engineers | Sconce, going at dawn: "Tallow, thank you for telling me. Please keep telling me." In Pulled Away: "You told me for years, Tallow." |
| A way out saves lives | The escape tower and the parachute exist, so the dawn launch is survivable: "The Long Lantern is gone. None of us is." |
| Hurry is the danger | You hurry so the launch does not have to. Held: "Disappointed and safe." Pulled Away: "I heard the words, but I was in a hurry." |

The meeting's scoring, the chart's invented data and every path through it
are in [handbook/explanation.md](handbook/explanation.md) section 12.5. The
lint plays every meeting path (`game/content/story/lint_meeting.py`) and
checks that the launch is held only on a path that showed both the seal and
the full chart and heard Tallow, and that Sconce's opener comes before the
first choice and never raises the score.

## Story 2: Red Dust (about 4 minutes)

> Mars, 2042. A dust storm is coming over the ridge and the crew's ride home
> is broken. Your rescue lander took six months to get here. You have four
> minutes.

(The pitch from the planning day. In the game the call sets STORM IN 03:45
and holds it while it is read; the narrator says "under four minutes", and
Rhee "You've got under four".)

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
| `call` | scene | 30 | Mars from orbit. The narrator: under four minutes; Rhee: three of us and an ascent engine that won't light. Then what to do: when the base is just ahead, `Z` for full power; Juno: the purple line shows the way down, `X` when the touchdown mark reaches the base. STORM IN 03:45 is set; it runs once the lander flies | `down` |
| `down` | flight | 90 | The Second Wind (legs, Wick engine, tall tank, pod, parachute), steering help already on retrograde, so the lines only say when to burn and when to stop: leave orbit and land within 100 m of the base under 5 m/s. The way is drawn ([DECISIONS.md](DECISIONS.md), entry 54): a purple beacon on the base with its distance, the ±100 m zone, the touchdown mark (a cross where the predicted path meets the ground, in a purple diamond once inside the zone) and a dashed purple guide down from orbit. As the low point dips into the air, Rhee: keep burning, `X` when the touchdown mark reaches the base; Juno: then `C`, the air is only 90 metres deep. The chute's line says `W` to brake on the engine, because the thin air's parachute cannot land it alone. Off screen, the base is shown by an edge tag; low and falling fast, the call-out becomes `Z X`. A landing too far away or a little hard is a radio line offering a hop or `R`. A crash, or a bump that knocks the engine off (`part_lost`), fails it | `boarding` |
| `boarding` | scene | 15 | Three small figures run to the lander, one waves. Pip asks if their first Mars rock can come: the one choice. Rhee: "Three aboard, and your tanks topped up from ours. Go." | `up` |
| `up` | flight | 60 | Three crew aboard (240 kg, plus 5 kg for Pip's rock when `took_rock` is 1): climb back to orbit, above the storm's dust. It starts as `R` would start it, however the landing went: engine off, steering help on hold, tanks at 70 % (`CLIMB_FUEL`). A crash or a lost engine fails it. Stops the clock | `ending_rescued` |
| `ending_rescued` | scene | 20 | From orbit, the storm tucks the base in below. Earth's message finally warns of a storm. Rhee: "Still four". If the rock came, Pip: "And Four Minutes" (`rescued_rock`). Records **Rescued** | `card` |
| `ending_snug` | scene | 20 | A week of orange dark inside the lander; everyone is safe and flies when it clears. If the rock came, Pip: "Four Minutes came in out of the dust too" (`snug_rock`). Records **Snug** | `card` |
| `card` | card | 10 | Rescued or Snug, the time, the best | the picker |

Be Fast here is literal: the storm. Its front is drawn on Mars and on the
map, sweeping toward the base as the clock runs down
(`game/scenes/story_overlay.py`, `Storm`). Another story could use the same
frame.

The call's advice was flown in the pure sim when it was written: full power
with the base 10 to 30 degrees ahead (200 to 600 m on the base's plate), `X`
the moment the touchdown mark reaches the base, then `C` and `W`, came down
8 to 56 m from the base. Burning much earlier lands 150 to 330 m short,
which a hop over fixes; burning with the base only 5 degrees ahead cannot
stop in time. Nobody has flown it by hand. Pip's rock changes one line in
each ending and adds 5 kg (`ROCK_MASS_KG`) to the climb's 240 kg crew cargo
when `took_rock` is 1 (`EXTRA_CARGO_KG` in `game/scenes/story_director.py`).

## Story 3: Round Before Tea, the tutorial (about 3 minutes)

> Your first flight. Tallow will be on the radio, one key at a time. Once
> round Earth and home again before the tea is poured.

The game's tutorial, told as a story on the same engine
([DECISIONS.md](DECISIONS.md), entry 46). It is kit 0 on the menu's lid and
on the story picker (`game/scenes/menu_kits.py`), highlighted for a player
who has never launched and never played it, behind `config.TUTORIAL`. Its
two flights are the lessons: each objective is one key, ticked on the real
event or state, with its own key call-out pointing at the rocket.

The line it holds: everything is invented but the world. It is a gentle
prequel in Frost Morning's world (Earth, the booster shop, the
lantern-folk), some while before the Long Lantern flies; it names no real
people, places or events and carries no dedication. The flames have no faces and no hands, in narration and speech
alike (its `FaceRule` has `narration_only=False`). A crash is a puff of
smoke and `R`; nobody is hurt.

### Cast

Frost Morning's jars and murmur voices (`CAST` in
`game/content/story/stories/round_before_tea.py`).

| Name | Who | Speaks |
|---|---|---|
| You | The apprentice, on a first flight | Never: your voice is the one choice in the morning, and the flying |
| Tallow | Old seal engineer, your teacher | Most radio lines: calm, short, one key a line |
| Gauge | Keeper of the weather | The exact numbers: the tea, HIGH 240, under six metres a second |
| Narrator | | The first and last lines |

### The rocket

The *Teaspoon* (`mission_designs()["first_flight"]` in
`game/sim/missions.py`): two legs, a Wick engine, a short tank, two fins, a
pod and a parachute. 1295 kg wet, 575 kg dry, thrust to weight 1.29 on the
pad and 244 m/s of delta-v (`tools/sim_report.py`). It is gentle on purpose,
so the high point grows slowly enough for a first pilot to cut the engine on
time, and it reaches orbit with about a fifth to a quarter of its tank left.
The Starter was the first choice and was dropped: under one parachute it
lands at 6.6 m/s and breaks its legs. Its mission start is a low orbit 100
degrees short of the pad (`MissionStart.orbit_lead_deg`); the climb puts it
on the pad instead (`StoryDirector.place`), and the home flight raises that
orbit so a first burn back comes down in daylight near home.

### The beats, as built

From `BEATS` in `game/content/story/stories/round_before_tea.py`; budgets
from `BEAT_BUDGET_S`. When the tea is poured (the clock runs out) at any
beat, the run goes to `ending_tea`; mid-flight the flight ends first
(`Beat.interrupt`) and `radio_tea_poured` plays.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `morning` | scene | 25 | One ordinary morning on Earth; the kettle goes on. Tallow sets the job, Gauge says the time ("Tea in three and a half minutes. I timed the kettle. Twice."), Tallow says what 140 is ("Earth's air ends at 140 metres. Above it, nothing slows you.") and that he will be on the radio. One choice: "I'm ready." or "What if I crash?" (a puff of smoke; `R` strikes a match). TEA IN 03:30 is set; it runs once the rocket flies | `up` |
| `up` | flight | 60 | Quest `first_up`, *Up and Round*: from Earth's pad by day, the six steps below. Fails on a crash, on coming back down (`off_target`: an early `X` lands it on the pad with the lean already ticked, so a fresh start is the clean way on) or on leaving Earth's pull (`adrift`: straight up with no lean, or `Z` long before the top) | `home` |
| `home` | flight | 60 | Quest `first_home`, *Down for Tea*: starts in a 280 m circular orbit (`TEA_HOME_ORBIT_M`) with the tank 30 % full (`TEA_HOME_FUEL`); its first radio line is the handover ("Round once. Now home."). The six steps below. Fails on a crash, a landing over 6 m/s (`too_fast`), a landing before its step (`landed_early`) or a dry tank still in orbit (`adrift`). Stops the clock | `ending_home` |
| `ending_home` | scene | 20 | Back in the booster shop, Tallow pours the tea: a proper first flight. Records **Home for Tea** | `card` |
| `ending_tea` | scene | 20 | The kettle clicks off and one cup waits on the side: "Come in and have a cup. We'll finish after." Records **Tea First** | `card` |
| `card` | card | 10 | Home for Tea or Tea First, the time, the best | the picker |

The steps, in order. Each shows its own call-out (`Objective.callout`) while
it is the step in hand, and one rule holds throughout: **a key on a plate
means press it now**. Until a step's key is due, its plate has no key and
says what it waits for (`text.CALLOUT_WAITS`: "Wait for HIGH 240", "Coast to
the top", "Nose coming round", "Opens in the air", "Wait for 40 m", "Gently
down"); a key at work (Z at full power, A or D held, W opening the
throttle) is drawn pressed. The landing step's own call-out shows `S` (less
throttle) if the rocket climbs on its engine, and `W` (a touch more) if it
falls faster than 6 m/s below 40 m without the touch on. A step whose key
has been due, and not pressed, for its delay brings one radio line that
says how (a `stalled:<id>` trigger); the time spent waiting on the world
does not count.

| Flight | Step | Label | Key | Its key shows | Ticks when | Helper after |
|---|---|---|---|---|---|---|
| up | `light` | Light the engine | `Space` | at once | the liftoff event | 13 s |
| up | `lean` | Lean over a little | `A` `D` | at once | after liftoff, the nose 25 degrees off straight up (`TEA_LEAN_DEG`) | 4 s |
| up | `off` | Engine off at HIGH 240 m | `X` | once HIGH passes 240 | flying, the engine cut, the high point 100 m above the air (`HIGH_POINT_CLEAR_M`) | 1.5 s |
| up | `prograde` | Steer help: PROGRADE | `T` | until the mode is set | the steering help on prograde (one press from HOLD) and the nose within 15 degrees of the path (`STEER_ALIGN_DEG`) | 3 s |
| up | `warp` | Faster time to the top | `.` | at once | time sped up, or the top 2 s away without it (the climb does not wait); faster time stops itself 2 s before the high point and whenever the engine is lit (`WARP_TO_HIGH_POINT`, `HIGH_POINT_SLOW_S`) | 3 s |
| up | `orbit` | Full power into orbit | `Z` | 2 s before the top (`TOP_KEY_S`), or past it | in orbit | 3 s |
| home | `retro` | Steer help: RETRO | `T` | until the mode is set | the steering help on retrograde (two presses from HOLD) and the nose round to it | 8 s |
| home | `burn` | Burn until the line dips | `Z` | at once | flying, the predicted low point below the air | 8 s |
| home | `off` | Engine off | `X` | at once | flying with the engine cut (`cut`: wherever the high point is) | 3 s |
| home | `chute` | Open the parachute | `C` | until it is armed | the chute_open event, or a canopy already open | 6 s |
| home | `ease` | Below 40 m: W to 20% | `W` | below 40 m (`EASE_ALT_M`) | under the open canopy, below 40 m, the throttle at 20 % (`EASE_THROTTLE`) | 2 s |
| home | `land` | Land slower than 6 m/s | `S` or `W` | only if it climbs, or falls too fast | at rest anywhere on Earth, touching down under 6 m/s | none |

The order of the climb came from flying it: steering help on PROGRADE right
after the lean, a few metres up, crashed the scripted pilot every time, so
the engine is cut first and the steering help set while coasting up. A
steering step ticks once the nose has come round, not when the mode is set:
a pilot who burned the moment `T` reached RETRO burned forwards (the high
point went to 1.2 km and the way home took twice as long). When the canopy
opens, the steering help goes to HOLD by itself (`CHUTE_STEERING` in
`game/scenes/story_director.py`): RETRO turns the rocket nose down the
moment a touch of throttle makes it climb. The hint card after a failure is
worded for the step in hand (`text.QUEST_FAIL_HINTS`, `"<reason>:<step>"`):
a crash on the lean says let go sooner, a landing back after an early `X`
says keep burning to 240.

### Numbers said aloud

| Said | Comes from |
|---|---|
| "Tea in three and a half minutes" | `CLOCK_S` 210 s (TEA IN 03:30), held while the morning is read |
| "Under a minute till the tea is poured" | `CLOCK_WARN_S` 60 s |
| "Earth's air ends at 140 metres" | Earth's `atmo_height` in `SYSTEM` (`game/sim/system_gen.py`) |
| "X when HIGH passes 240, well above the air" | `TEA_HIGH_POINT_M`: Earth's air top (140 m) plus `HIGH_POINT_CLEAR_M` (100 m) |
| "Until LOW passes 140"; "Low point above 140 metres" | Earth's air top, where an orbit begins |
| "Below 40 metres, W until the box ticks"; "W below 40 metres" | `EASE_ALT_M` 40 m (the box ticks at `EASE_THROTTLE`, 20 %) |
| "Under six metres a second, please" | `TEA_MAX_TOUCHDOWN` 6 m/s (the legs' safe landing) |

The tutorial's own numbers are the "Round Before Tea" and "Teaching steps"
sections of `game/content/story/tuning.py`. They were set by flying a
scripted novice in the pure sim, mixing early and late presses (the lean
held 0.5 to 4 s, letting go 0 to 1.2 s late, cutting 0 to 1.5 s late,
burning 0.7 s late to 0.7 s early): 169 of 180 mixes reached orbit. The touch
of W was set the same way: at 20 % the Teaspoon comes down at about 5.5
m/s, and letting go of W up to about 0.8 s after the tick still lands under
6; much later and it hovers until the tank is dry, and lands at about 6 on
the chute alone. Nobody has flown it by hand.

### The clock, and faster time

TEA IN 03:30 is set in the morning and runs only while the rocket flies,
until it is down; the morning's reading does not spend it. Both flights
spend it in **real** seconds (`Flight.warp_spends_clock`
False), so the step that teaches faster time does not burn the tea; Frost
Morning's and Red Dust's flights still spend it in sim seconds. In the
climb, faster time drops back to normal by itself 2 sim seconds before the
high point, which is the cue for `Z` (burning up to 1.5 s early always
closed the orbit; 1 s late closed it 25 times in 36).

### Different from the plan, and why

- **No "round" scene between the flights.** The story's backdrops are the
  pad and the shop, with the Teaspoon on the pad (`story_stage.PLACES`);
  none shows it in orbit. The home flight's first radio line is the
  handover, and the run is about 10 s shorter.
- **No map step (`M`) in the home flight.** Earth's map is framed to fit
  the Moon (14 km out; the map spans about 36 km round Earth,
  `flight_camera.MAP_MOON_RADII`), so Earth and the line shrink to a dot;
  at orbit height the flight view already shows the whole world, the line
  and HIGH and LOW. The engine still has a `map` step kind for later.
- **Not the Starter.** See the rocket above.
- **A sixth step on the way home, the touch of W.** The plan had "land,
  gently". The parachute alone lands a legged rocket at 6 to 7 m/s, over the
  legs' 6, so the soft landing is its own step with its own tick: "Below 40
  m: W to 20%", taught the way the lean is ("until the box ticks").

### What it does not teach yet

The workshop, staging, the map, the escape tower and flying to a moon. The
rest of the original sheet plan (a workshop sheet, a flight to the moon
(Nib then, the Moon now), the safety kit, a
blinking key on a stall, "Watch it once", skipping a step) is in
[handbook/tocome.md](handbook/tocome.md) section 4.1.

## Measured run times

`tools/story_smoke.py --no-shots` at 1280x720, re-measured on 2026-11-29
with the Stage 8 scripts (`STORY SMOKE OK`). The scripted player spends the
lint's reading estimate for every line, and uses the sim's autopilots where
hands would be, except in the tutorial and Frost Morning's joint test, which
it flies by their call-outs. A scene holds the clock, so the reading counts
in the run time but not on the clock. A run time includes 10 s for reading
the card.

| Run | Path | Ending | Run time | Clock left when it stopped |
|---|---|---|---|---|
| `frost_held` | the intended way: the joint test flown by its call-outs, seal then full chart, afternoon watched | Held | 3:34 | 02:06 |
| `frost_pulled` | meeting lost, first abort missed on purpose, second fired | Pulled Away | 3:48 | 02:12 |
| `frost_too_late` | dawn forced during the cold soak | Pulled Away | 2:28 | forced to 00:00 |
| `red_rescued` | the intended way, the rock taken | Rescued | 2:40 | 02:28 |
| `red_snug` | the storm forced during the descent | Snug | 1:12 | forced to 00:00 |
| `tea_home` | the tutorial by its call-outs alone: each plate's key 0.9 s after it shows, a held key let go 0.3 s after its plate changes (no autopilot) | Home for Tea | 1:41 | 02:44 |
| `tea_out` | the tea forced during the home flight | Tea First | 1:23 | forced to 00:00 |

All seven are inside the five-minute rule, and `tea_home` must also stay
under 4 minutes (`TEA_LIMIT_S` in the smoke). Stage 8's new lines added
about 6 s to `red_rescued` (2:34 before) and 4 s to `tea_home` (1:37
before). A real first run is slower than a script: the planned run times
shown on the picker are 4:30, 4:00 and 3:00 (`RUN_TIME_S`). Frost Morning
has no hard cap. Its clock bounds only the flying before the meeting (a
scene holds it, and the meeting stops it), not the reading or the launch
after it, so a player who misses many aborts can run past five minutes.
**Nobody has timed a human run.**

## Getting in: the menu

As built (`game/scenes/menu.py`, drawn by `game/ui/menu.py`):

- **Title screen**: the lid of a model-kit box. FAR LANTERN in stencil, the
  rocket on the pad as box art (drawn by the real renderer), "1:72" and
  other box-lid jokes (the "In the box" list counts the parts and worlds).
- **Three kits**: `0` LEARN TO FLY (the tutorial, Round Before Tea; small
  print "First flight, by radio" and its run time), `1` FREE FLIGHT and `2`
  STORY. Keys (number row or keypad) and mouse. `0`, or Enter while it is
  highlighted, starts the tutorial at once (`start_story`, resuming a run of
  it that was put down). It is highlighted for a first-time player, one who
  has not played it and has not flown: no launch yet (`seen_opening`), no
  story finished (the tutorial or another: story flights never set
  `seen_opening`) and no tutorial run put down (`menu_kits.first_launch`);
  everyone else finds FREE FLIGHT highlighted. With kit 0 on the lid, the
  STORY kit's small print reads "Short stories, against the clock" (the
  picker holds the tutorial too).
  While it is highlighted the box art is the tutorial's: the Teaspoon on
  Earth's pad, the TEA IN 03:30 decal and its blurb. With `config.TUTORIAL`
  off (or `STORY_MODE` off) there is no kit 0 and the lid is as before.
- **Story picker**: one kit box per story, with its run time, the best
  ending you have reached and your best time to it, and "Paused" with the
  clock for a run that was put down. The tutorial comes first as kit `0`
  ("Learn to fly" on its card); Frost Morning and Red Dust keep `1` and `2`,
  and kit 1 is highlighted when the picker opens. The box art follows the
  highlighted story. `R` Start over appears under a paused run and begins it
  again from the top.
- **When the kits do not fit** (three on the lid at 1024x576, or a picker
  full of records), the side panel packs itself tighter one step at a time
  (`game/ui/menu_layout.py`, `FITS`): the tagline goes, the title drops a
  size, then the cards go compact (the key cap beside the name), and last
  each card keeps one line of small print. A roomy window keeps the full
  design.
- **Free flight** keeps the cold open for a first-timer (the pad, one key
  call-out) and the workshop for a returning player.
- **Controls**: a small CONTROLS row on the lid (key `C`, above Quit) opens
  the Controls page, where every key and button is shown and most can be
  changed ([DECISIONS.md](DECISIONS.md), entry 59). A change shows at once
  in the call-outs and in every key word a story line says.
- `--story NAME`, `--scene` and `--preset` skip the menu.

## Systems, as built

| System | Where | What |
|---|---|---|
| Script parser, runner, state | `game/content/story/script.py`, `runner.py`, `state.py` | Parse `.story` files into knots; step them line by line; a run's variables, beat, clock and evidence |
| Per-story data | `game/content/story/stories/frost_morning.py`, `red_dust.py`, `round_before_tea.py` | One module per story: cast, beats, quests, sites, endings, radio knots |
| Flow and quests | `game/content/story/flow.py`, `quests.py`, `steps.py` | Beats in order with branches and the clock's way out; objectives, triggers for radio lines, failure reasons; the teaching steps that tick on the world's state (`lean`, `steering`, `engine_off`, `warp`, `map`, `deorbit`) and `liftoff`, a step's own call-out, the `stalled:<id>` moment |
| Story clock | `game/content/story/clock.py` | A countdown per story that only flights spend (a scene holds it), saved with the run |
| Records | `game/content/story/records.py` | Endings reached, best times, the run in progress (`StoryProgress`, saved in `progress.json`) |
| Lint | `game/content/story/lint.py`, `lint_meeting.py`, `lint_keys.py`, `paths.py`; `tools/story_lint.py` | Format, references, reading budgets, banned real-world names, every meeting path, every key a key word (`lint_keys.py`) |
| Words and numbers | `game/content/story/text.py`, `tuning.py` | Every story label; every story number |
| Key words | `game/content/key_words.py`; `game/scenes/key_text.py` | Fill `{key:ACTION}` in a line with the words of the device in use (`strings.KEY_WORDS`, `strings.PAD_WORDS`); the scenes build the word function from the run's bindings |
| Second solar system | `game/sim/system_gen.py` (`RED_DUST`, `SYSTEMS`) | Mars, Phobos, Deimos, Earth and a sun |
| Parachute, canister, escape tower | `game/sim/parts.py`, `parachute.py`, `escape.py`; `game/art/safety_parts.py` | Generic parts; events `chute_armed`, `chute_open`, `chute_torn`, `chute_spent`, `escape_fired`, `escape_jettisoned` |
| Failure injection | `game/sim/failure.py` | `World.inject_failure(part, "joint_leak", at_time)`; events `failure` and `breakup` |
| World clock | `game/sim/clock.py` | Start a world at a named time of day (worlds do not spin, so the pad's local time is the home world's place in its year) |
| Mission rockets | `game/sim/missions.py` | The Sample Kettle, the Long Lantern, the Second Wind, the Teaspoon, and where each starts |
| Menu and story picker | `game/scenes/menu.py`, `menu_kits.py`; `game/ui/menu.py`, `menu_layout.py` | The kit-box lid and the picker; kit 0, its keys and who is new (`menu_kits.py`, no pygame); the side panel's packing (`menu_layout.py`) |
| Story scenes | `game/scenes/story.py`, `story_stage.py`; `game/ui/dialogue.py`, `portraits.py`, `evidence.py` | Dialogue on the decal strip, jar and helmet portraits, choices, backdrops, the evidence board, the story card |
| A run across scenes | `game/scenes/story_flow.py` | `StoryFlow`: starts, saves and resumes a run, hands flights to the director |
| Story director | `game/scenes/story_director.py`, `story_overlay.py` | Runs a story's flights inside the flight scene: clock, objectives, radio, call-outs, edge tags, the landing guide for a `land_near` step (beacon, zone, touchdown mark, purple guide: `Overlay._landing_guide`), the leak and the abort, the hint card, the storm, the tutorial's stop in faster time before the high point. It tells the tracker each frame whether the map is open and how many real seconds passed. Its hooks include `allows_toast(topic)` (only `STORY_TOASTS` get through `flight_effects.say`), `wants_opening_hint()` (whether the SPACE call-out is the next step; never while the step in hand has its own) and `own_callout()` |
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
GAUGE: Dawn in two and a half minutes.
-> fly

=== radio_chute_stall
TALLOW (firm): {key:parachute} for the chute. It opens in the air.
-> END
```

| Line | Means |
|---|---|
| `=== name` | Starts a knot |
| `NAME: text` or `NAME (mood): text` | A spoken line |
| `* text -> knot`, optionally followed by `@if CONDITION` | A choice |
| `-> knot`, `-> END` | Jump |
| `@set`, `@add`, `@if CONDITION -> knot` | Variables and branching |
| `@backdrop`, `@title`, `@wait`, `@evidence`, `@show`, `@demo`, `@demo off`, `@ending` | Commands for the game (`@demo off` puts the evidence board away) |
| `{key:ACTION}`, inside a line or a choice | A key word: the key or button for that action on the device in use. `{key:parachute} for the chute` reads "C for the chute" on the keyboard and "D-pad down for the chute" on a pad. ACTION is an action id from `game/input/actions.py`, or `esc` |

Every spoken line has a stable id (`frost_morning.shop.1`) so recorded voice
files can be matched later. A key is never named bare ("C for the chute"):
the lint fails on it (`game/content/story/lint_keys.py`). After any edit run
`tools/story_lint.py` and `tools/story_smoke.py`. Numbers said aloud must
agree with `game/content/story/tuning.py`.

## Writing for five minutes

- A scene is at most about 8 spoken lines; a radio line is under about 60
  characters and helps you fly. The lint stops a radio line at 72
  (`RADIO_LINE_MAX_CHARS`), measured with the keyboard's words; a pad's
  words can be longer ("Triangle" for Z, "D-pad down" for C), so the
  tutorial's test measures each of its radio lines with all three devices'
  words.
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
| A real tragedy in a cozy game reads as tasteless | Lantern-folk, nobody dies on screen, no villain, the dedication reviewed by a person | Dedication wording approved 2026-11-29 |
| A run takes longer than 5 minutes | Every beat has a reading budget; the story smoke fails a timed run over 5 minutes; the clock bounds the flying before the meeting | Scripted runs pass; no human timing yet; a scene holds the clock, so a slow reader's time is not capped, and Frost Morning's dawn launch has no cap |
| Generated dialogue reads generic | A voice guide per character, a reviewer cutting AI habits, a human edit pass | A writing pass was under way on 2026-11-28; no human has edited a line |
| The abort or the Mars landing is too hard | Generous windows, restarts close to the hard moment, plainer hints after two misses; on Mars, a beacon, the landing zone, a touchdown mark and a purple guide, and a call that says which key and when | Nobody has flown either by hand |
| The tutorial is too fiddly for a first pilot (letting go of the lean, the cut at HIGH 240, the burn at the top, the landing under the chute) | A gentle rocket; numbers tuned on a scripted novice grid (169 of 180 reach orbit); faster time stops itself before the top; a helper line on every stalled step; `R` and a kind hint card | Nobody has flown it by hand |

## Open questions

1. ~~The dedication's wording (a person must approve it).~~ Approved on
   2026-11-29, unchanged word for word.
2. ~~Does the player fly ending A's launch, or watch it?~~ Decided: watched.
3. ~~A third story, if time allows.~~ Built as the tutorial, Round Before
   Tea. A fourth could use the seeds in
   [handbook/tocome.md](handbook/tocome.md) section 11.6.
4. Recorded voices for the jam or not, after reading the jam's rules.
5. Frost Morning's hard cap. Cutting the meeting short at dawn was built
   (the kettle boils, [DECISIONS.md](DECISIONS.md) entry 44), but since
   the clock holds in scenes (entry 48) it happens only for a clock that
   was already out; skipping beats after too-late is still open
   ([handbook/tocome.md](handbook/tocome.md) section 11.4).
6. An About page that tells the real story behind Frost Morning
   ([handbook/tocome.md](handbook/tocome.md) section 4.2); its wording, like
   the dedication's, needs a person's approval.
7. Should Pip's rock weigh something (about 5 kg in the climb), so the
   choice costs a little? It needs the story director to read `took_rock`
   (`CREW_BOARDING` sets the climb's cargo today).
