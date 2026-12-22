# Story mode

**Status: built.** Planned on 2026-11-27 and built by 2026-11-28; on
2026-11-30 the stories grew routes (choices that carry, a records room, a far
landing, a dare), three endings that lose a crew, and a fourth story, *Warm
Ground*, on Io. All four stories play end to end, through every ending, in
the real scenes: `tools/story_smoke.py` plays 25 scripted runs (one module
of runs per story in `tools/story_runs/`) and prints `STORY SMOKE OK`. One
person played the first three on 2026-11-28
([PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md)), and what they found was
reworked in Stages 3 to 8 of
[IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md). The person then failed
Warm Ground's climb five times; on 2026-12-01 the climb was taught one plate
at a time, with a way out after two misses, and its volcano, Marmalade, was
drawn next door to the camp. Nobody has played the reworked stories or the
new climb, read one aloud or timed one by hand. Story
mode is kit 2 on the menu, switched on and off with `config.STORY_MODE`;
*Round Before Tea* is the tutorial and is also kit 0 on the lid, behind
`config.TUTORIAL`. Free flight is unchanged by either.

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
6. [Story 4: Warm Ground](#story-4-warm-ground-about-4-minutes)
7. [Measured run times](#measured-run-times)
8. [Getting in: the menu](#getting-in-the-menu)
9. [Systems, as built](#systems-as-built)
10. [The script format](#the-script-format)
11. [Writing for five minutes](#writing-for-five-minutes)
12. [Voices](#voices)
13. [Cut lines](#cut-lines)
14. [Risks](#risks)
15. [Open questions](#open-questions)

## Decisions so far

| Question | Answer |
|---|---|
| Jam theme | **Be Fast** ([THEME.md](THEME.md)). Every story runs against a clock |
| How long | **At most 4 to 5 minutes per story**, played start to finish by someone new to it ([DECISIONS.md](DECISIONS.md), entry 33; `RUN_TIME_MAX_S` = 300 s in `game/content/story/tuning.py`) |
| How many | **Four short stories**: Frost Morning, Red Dust, Round Before Tea (the tutorial, added 2026-11-28) and Warm Ground (on Io, added 2026-11-30; kit 3 on the picker) |
| Real or fictional | Fictional. Frost Morning carries the real lessons of a real disaster; Red Dust is an invented rescue in an invented 2042; Warm Ground an invented rescue on Io in an invented 2071; Round Before Tea is a gentle prequel among Frost Morning's lantern-folk |
| The worlds | The real Solar System at toy scale: the lantern-folk live on Earth, the Long Lantern flies to wake Europa ([DECISIONS.md](DECISIONS.md), entries 50 and 53), and Warm Ground's camp is on Io. Red Dust has its own little system round Mars |
| The clocks | **DAWN IN 02:30** (Frost Morning, 150 s), **STORM IN 03:45** (Red Dust, 225 s), **ERUPTION IN 03:00** (Warm Ground, 180 s) and **TEA IN 03:30** (Round Before Tea, 210 s): `CLOCK_S`. They run **only in flight**: a scene holds the clock while it is read ([DECISIONS.md](DECISIONS.md), entry 48), except where a scene spends it on purpose with `@spend` (a search, a walk, a detour). All four turn to their warning state at 60 s left and to danger (the hot red) at 30 s (`CLOCK_WARN_S`, `CLOCK_DANGER_S`) |
| Routes | **More routes, not more length** ([DECISIONS.md](DECISIONS.md), entry 64): choices that carry into later scenes, other ways to the same goal (Frost Morning's records room, Red Dust's hop or walk, the tutorial's dare), and every route still inside the five minutes |
| Serious failure | **Three endings lose a crew** ([DECISIONS.md](DECISIONS.md), entry 63, the person's choice on 2026-11-30): Frost Morning's *Remembered*, Red Dust's *Still Calling* and Warm Ground's *A Light Left On*. Each is reached only by a routed failure (`Beat.on_fail`), cut away from before anything is seen and told afterwards, gently, to the failure track. Their words are approved by the person on 2026-11-30. The tutorial has none |
| Keys in lines | A line names a key as a key word, `{key:ACTION}`, so it says the player's own key or button ([DECISIONS.md](DECISIONS.md), entry 58) |
| The tutorial | **A third short story**, not the sheet-based tutorial first planned: the story engine already had objectives with tick boxes, key call-outs, radio lines, a hint card and `R`, a clock, endings, a card and saved progress ([DECISIONS.md](DECISIONS.md), entry 46) |
| Frost Morning's afternoon launch | **Watched**, not flown: a T-5 countdown, then the crew's autopilot flies it to orbit (`Quest.autopilot`) |
| Voices | Text plus a synthesised murmur per character (`game/audio/murmur.py`). Recorded voices can come later without changing the scripts |
| Look | Sprue and Decals, the pixel interface |
| Getting in | The menu: `0` LEARN TO FLY (the tutorial, highlighted for a first-time player), `1` FREE FLIGHT, or `2` STORY and then a story picker: the tutorial is `0` there too, then Frost Morning `1`, Red Dust `2` and Warm Ground `3` |

## The shape every story shares

A story is a list of **beats**, each a scene (a knot of the `.story`
script played over a backdrop), a flight (a quest with objectives, flown
with a ready-made rocket) or the story card:

```
scene (30-60 s) -> flight (60-120 s) -> scene (30-60 s) -> flight or ending (30-90 s) -> card
```

- **A clock that runs only in flight.** A stencil decal top right counts
  down. A scene holds it, so lines can be read at any pace, and so does a
  flight's hint card (entry 82); the reading still counts in the run's time
  on the story card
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
  Enter). The clock holds while the card is up, as it does while people
  talk ([DECISIONS.md](DECISIONS.md), entry 82): a failure costs only the
  flying that led to it. A missed abort, or a landing site gone by in orbit
  (`passed`, entry 83), flies again by itself after 3.5 s
  (`AUTO_RETRY_REASONS` in `game/scenes/story_director.py`). A skippable
  flight also offers `G`, "Go on without it", and Warm Ground's climb, after
  two misses, offers `G`, "Let Hale fly it" (`Flight.hand_over`).
- **Except where a story routes it.** A flight's `Beat.on_fail` can send
  the n-th failure of one kind somewhere else instead (Frost Morning's second
  missed abort, a crash on Red Dust's or Warm Ground's climb). Then there is
  no hint card and no retry: the radio's lines are cleared, time warp drops
  to 1x and the flight is left 0.3 s later (`ROUTED_HOLD_S` in
  `game/scenes/story_director.py`), before the loss can be seen. The ending
  that follows tells it afterwards, and from there to the end of the run
  the music is the failure track, *Drift Toward Stillness*
  (`Story.lost_endings`, `game/music.py`).
- **Choices carry.** A choice sets a run variable that later beats read: a
  branch (`Beat.branch`), a line in a later scene or radio knot (`@if`), a
  rocket's fill or cargo (`Flight.loadouts`), or the clock itself (`@spend`).
- **Your lantern is a candle** that burns down with the story's clock.
- **A story card at the end**: the ending you reached, the time it took, and
  your best time to that ending. It stamps NEW BEST only for the story's
  best ending (its first in `Story.endings`: Held, Rescued, Every Tremble,
  Twice Round), never for another one.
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
2026-11-28). Nobody dies on screen. The lost ending, *Remembered* (the crew
does not come home), is reached only when the second abort is missed too; the
game cuts away before anything is seen, and the ending is told afterwards in
the quiet shop, with no detail of what happened and no blame on the
apprentice: Sconce carries it. Like the dedication, its words were approved by a person (2026-11-30;
each of its knots is marked `# LOST ENDING`). No villain: the antagonist is pressure. No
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
| Ember | Navigator aboard the Long Lantern, on her first flight | Small new jar with a teal lid and a paper first-flight tag; a quick bright yellow flame |
| Moss | Flight engineer aboard, on his last flight (then the garden: beans) | Wide old preserving jar with a wire bail, moss up its foot and a taped crack; a low amber flame that hardly moves |

Ember and Moss speak once the player wishes one of them luck in the shop
(the run's `crew_friend`: 1 Ember, 2 Moss); that one speaks again on the
pad and in every ending. They are listed after the first five in `CAST`, so
the part numbers are Ember 06 and Moss 07.

### The beats, as built

From `BEATS` in `game/content/story/stories/frost_morning.py`; the reading
budgets are `BEAT_BUDGET_S` in `game/content/story/tuning.py`.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `shop` | scene | 56 | Night. The Long Lantern stands on the pad, the rocket the picker showed; Captain Votive, Ember and Moss are aboard, to fly at dawn and wake Europa. Tallow knows you from Round Before Tea. He explains a booster joint's rubber seal with the diagram (`@demo seal_squeeze`, put away with `@demo off`): too slow in the cold, and booster fire gets out through the seam. Gauge: dawn in two and a half minutes, minus four. **Choice 1**: wish Ember luck on her first flight, or Moss on his last (`crew_friend`). Then **the fork**: Tallow says Sconce will want proof, a test joint flown into the cold or his memo from last winter; Gauge: dawn won't wait for both. "Fly the cold test" goes to the test pad (`@backdrop test_pad night`: the Sample Kettle, the air ends at 140 m, ten per cent fuel, three seconds above it); "Search the records" sets `searched`. DAWN IN 02:30 is set | `cold_soak`, or `records` when `searched` (`Beat.branch`); `too_late` if the clock is out |
| `cold_soak` | flight | 85 | The Cold Booster Joint Test, five boxes, each with its own call-out. The Sample Kettle (legs, a Wick engine, a short tank 10 % full, the canister that is the test joint, a parachute; no pod) from the pad at night: `Space` to lift off; up past the air, 140 m; three seconds above it (`SOAK_S`), when Gauge pressures the joint and hot gas gets past the seal; `C` for the chute; land within 200 m of the pad under 6 m/s. Flown straight up it tops out at about 197 m and is home in about 23 s. Earns the scorched test seal (`stiff_seal`) | `meeting`; `too_late` if the clock runs out mid-flight; skippable (`G`) |
| `records` | scene | 25 | Instead of the flight: the records room at night, drawers floor to ceiling (one marked Worries: "It's mostly mine"). The search spends the dawn clock itself, `@spend 30`, about what the joint test costs a new pilot. It finds Tallow's memo from last winter (`@evidence add memo`, `@show memo`): "The seals don't like the cold", and at the bottom, in neat pen, Sconce's initials | `meeting`; `too_late` if the clock is out |
| `meeting` | scene | 60 | The case, scored. Director Sconce opens it himself with his chart of the damaged flights only (flight 4, scorched at plus 24: "So it's not the cold"; `MeetingRule.opener`, no choice and no score). The player answers in any order: the scorched seal in meltwater (only if the test came home) or Tallow's memo (only if it was found; Sconce: "I initialled this. I don't remember reading it."), Gauge's chart of all twelve flights, or asking Tallow. The seal or the memo, with the full chart, holds the launch (`must_show=(("stiff_seal", "memo"), "chart_all")`), and Tallow speaks up on his own first if nobody asked him (`must_hear`), so "It worked last time" is heard on every path that holds. Without either proof, once the chart and Tallow are heard, the kettle boils and Sconce says what he was missing. A clock already out jumps to `kettle_boils` at the next choice (`Beat.out_knot`). Stops the clock | `held` or `launched` |
| `too_late` | scene | 15 | Dawn came first. Tallow, quietly: there is still the tower. Stops the clock | `launched` |
| `held` | scene | 15 | The pad in the afternoon: Gauge's reading ("Two in the afternoon, plus thirteen at the pad"), Votive's "Watch us go, apprentice.", and a line from the crew member you wished luck | `afternoon_launch` |
| `afternoon_launch` | flight | 30 | **Watched**: T-5, then the crew's autopilot flies the Long Lantern to orbit | `ending_held` |
| `launched` | scene | 15 | The pad at dawn, minus four. You know what a cold joint does, so Tallow puts you on the abort switch: if a booster leaks, `E` fires the escape tower. Votive: three seconds. The crew member you wished luck says a word | `dawn_launch` |
| `dawn_launch` | flight | 30 | Two seconds after liftoff a joint leaks at a booster (the sim's injected `joint_leak`). Fire the escape tower within 3 s, open the parachute (`C`), land the pod under 6 m/s. The pod's canopy has its own urgent line (`radio_abort_chute`: nothing more to press). The first miss restarts ten seconds before liftoff, and Tallow says plainly it is the last chance (its hint card too). **The second miss is the beat's route** (`on_fail=(("missed", 2, "ending_lost"),)`): no card, the game cuts away | `ending_pulled_away`; `ending_lost` on the second miss |
| `ending_held` | scene | 20 | A few nights later Europa lights up: the crew landed, and the sleeping moon woke. The friend's line; on the records route Sconce will read the next memo before he initials it, and Tallow says you found it in time. Records the ending **Held** | `credits` |
| `ending_pulled_away` | scene | 20 | The crew in blankets, being given a lot of tea. The Long Lantern is gone; none of them is. The friend's line. Records the ending **Pulled Away** | `credits` |
| `ending_lost` | scene | 22 | Later, the quiet shop: the Long Lantern and her crew are not coming home. One small thing left behind (Ember's spare first-flight tag on the bench, or Moss's tin of bean seeds on the windowsill). Gauge: "Plus thirteen now. I keep writing it down." (the afternoon's warmth); Tallow: this was never yours to carry; Sconce: "I said go, and I will carry it", and from now on every chart shows every flight. Records the ending **Remembered**. A approved by the person on 2026-11-30 | `credits` |
| `credits` | scene | 20 | The dedication, alone, under `# DEDICATION` (Tallow's "Thank you for playing" before it is gone) | `card` |
| `card` | card | 10 | Held, Pulled Away or Remembered, the time, the best | the picker |

| The real lesson | What the player does |
|---|---|
| Cold makes the seal stiff | Fly a pressurised test joint into the cold above the air: hot gas gets past its seal, and it comes home scorched |
| Show all the data | Sconce leans on the chart of damaged flights only; the chart of every flight answers it |
| The simple demonstration wins | The scorched seal in the meltwater cup, earned by flying the test well |
| The warning was already given | Tallow's memo from last winter, found in the records room instead of the test: Sconce initialled it and does not remember reading it |
| "It worked last time" | Tallow says it on every path that holds the launch; the chart answers it |
| Listen to the engineers | Sconce, going at dawn: "Tallow, thank you for telling me. Please keep telling me." In Pulled Away: "You told me for years, Tallow." |
| A way out saves lives | The escape tower and the parachute exist, so the dawn launch is survivable: "The Long Lantern is gone. None of us is." |
| Hurry is the danger | You hurry so the launch does not have to. Held: "Disappointed and safe." Pulled Away: "I heard the words, but I was in a hurry." Remembered: "I said go, and I will carry it." |

The meeting's scoring, the chart's invented data and every path through it
are in [handbook/explanation.md](handbook/explanation.md) section 12.5. The
lint plays every meeting path (`game/content/story/lint_meeting.py`) and
checks that the launch is held only on a path that showed the seal or the
memo, and the full chart, and heard Tallow; that it can be held with either
proof alone in hand; and that Sconce's opener comes before the first choice
and never raises the score. In play only one proof is ever in hand: the fork
picks the test or the records.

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
Mars. Nobody dies on screen: the lost ending, *Still Calling*, follows a
crash on the climb home, which the game cuts away from at once; it is told
afterwards by the narrator and Earth's late, cheerful messages, and one
small thing left behind in the empty base. Its words were approved by the person on 2026-11-30 (`# LOST ENDING` above
each of its knots).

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
| You | Pilot of the rescue lander. Never speaks: your voice is the choices (hop or wait, the cargo, the rock), and the flying |
| Commander Rhee | Leads the base crew; calm, counts everything |
| Juno | The base's engineer; jokes when scared |
| Pip | The youngest scientist; first time off Earth |
| Mission (radio) | Earth, twenty minutes behind; only ever arrives late. A running gag and the point: nobody can help you be fast |

### The beats, as built

From `BEATS` in `game/content/story/stories/red_dust.py`. The storm can end
the story at any beat: when the clock runs out before the lander is down, or
at boarding or on the climb, the run goes to `ending_snug`; once the lander
is down far from the base (the far scene, the hop or the walk), to
`ending_apart`.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `call` | scene | 30 | Mars from orbit. The narrator: under four minutes; Rhee: three of us and an ascent engine that won't light. Then what to do: when the base is just ahead, `Z` for full power; Juno: the purple line shows the way down, `X` when the touchdown mark reaches the base. STORM IN 03:45 is set; it runs once the lander flies | `down` |
| `down` | flight | 90 | The Second Wind (legs, Wick engine, tall tank, pod, parachute), tanks at 75 % (`DESCENT_FUEL`), steering help already on retrograde, so the lines only say when to burn and when to stop: leave orbit and land within 100 m of the base under 5 m/s. The way is drawn ([DECISIONS.md](DECISIONS.md), entry 54): a purple beacon on the base with its distance, the ±100 m zone, the touchdown mark and a dashed purple guide down from orbit. As the low point dips into the air, Rhee: keep burning, `X` when the touchdown mark reaches the base; Juno: then `C`, the air is only 90 metres deep. The chute's line says `W` to brake on the engine. The landing step's plate follows the same plan, one key at a time ([DECISIONS.md](DECISIONS.md), entry 81; `game/content/story/descent.py`): "Burn at 400 m out", `Z` Full power, `X` Engine off just before the mark reaches the base, `C` Parachute, then `W`, `S` or `X` near the ground. **A soft landing more than 100 m from the base ends the flight** (`Beat.on_off_target`, the flow outcome `"off_target"`); a hard landing far away is still a radio line offering a hop or `R`. A crash, or a bump that knocks the engine off (`part_lost`), fails it. So does the base gone by in orbit with no burn (`passed`, entry 83): the card says "Past the base" and flies the run-in again by itself | `boarding`; `far` when down softly but far |
| `far` | scene | 20 | Rhee: down safe, but past the ridge; the beacon says how far. Juno: hop over to us, or we walk to you. Rhee states the trade: on foot a minute and a half, a hop quicker, if you land it. **Choice**: hop over (`walked` 0) or wait while they walk (`walked` 1). If the storm came the moment you landed, everyone stays put (`far_storm`) | `hop`, or `walk` when `walked`; `ending_apart` if the clock is out |
| `hop` | flight | 40 | *Hop Over*: from where the lander stands (`Start("landed", ..., where="last")`; `R` starts the hop there again), tanks at 40 % (`HOP_FUEL`), steering on hold: `W` to lift gently, lean towards the beacon, `X` when the touchdown mark reaches the base, `T` to RETRO and `W` to set down soft. The same landing step as the descent; a crash retries | `boarding`; `ending_apart` if the storm comes (it ends the flight) |
| `walk` | scene | 20 | Three helmets leave the airlock, pulling a loaded sledge; Pip counts steps, Juno teases. Two `@spend 45` (90 s of storm clock in all, `WALK_S`): a pilot down early sees three dusty helmets wave at the window; a slow one sees the dust come down like a curtain, and Rhee turns them back (`walk_caught`) | `boarding`; `ending_apart` if the clock runs out |
| `boarding` | scene | 30 | Three small figures run to the lander (at the base, or out where it came down if they walked). Rhee: the lander lifts three of us and one thing more. **Choice** (`cargo`): Juno's engine (so the base flies again next season), Pip's year of samples, or the spare tank. Then Pip asks if their first Mars rock can come (`took_rock`, the free, kind choice). "Three aboard, all counted. Go." | `up`; `ending_snug` if the clock is out |
| `up` | flight | 60 | Three crew aboard (240 kg, plus 5 kg for Pip's rock): climb back to orbit, above the storm's dust. It starts as `R` would start it, however the landing went: engine off, steering help on hold, tanks at 50 % (`CLIMB_FUEL`). Its first step, "Lift off on full power", shows `Z` Full power on the ground (entry 83); then "Climb back to orbit". The cargo rides as a loadout (`Flight.loadouts`): Juno's engine adds 400 kg (`ENGINE_KG`; Juno: "Don't waste a drop"), the samples 120 kg (`SAMPLES_KG`), the spare tank fills to 70 % (`TANK_FUEL`). A tip on the ground that knocks the engine off still retries; **a crash is final**: `on_fail=(("crashed", 1, "ending_silence"),)`. Stops the clock | `ending_rescued`; `ending_snug` if the storm comes first; `ending_silence` on a crash |
| `ending_rescued` | scene | 20 | From orbit, the storm tucks the base in below. Earth's message finally warns of a storm. Rhee: "Still four". A line for what came (`rescued_engine`, `rescued_samples` or `rescued_tank`) and, if the rock came, Pip's "And Four Minutes". Records **Rescued** | `card` |
| `ending_apart` | scene | 20 | The storm came between you. A week of orange dark with the lander alone in it; if they walked, Pip counted every step, both ways. Juno's radio check on day four; Earth, late: "A storm is coming!"; Rhee: "A few hundred metres, and a week. Then we fly together." Nobody is lost. Records **A Week Apart** | `card` |
| `ending_snug` | scene | 20 | A week of orange dark inside the lander; everyone is safe and flies when it clears. A line for what was aboard, and the rock's if it came. Records **Snug** | `card` |
| `ending_silence` | scene | 20 | The lander never reaches orbit, and nobody comes home from the climb, said once, plainly, by the narrator. Earth, twenty minutes late: "We saw you lift off. Lovely flying!" In the empty base the light is still on, and one small thing waits: the rock by the airlock if it stayed, else Pip's samples on the shelf if the engine went, else Juno's engine in tidy pieces. Last, Earth: "Tell us when you're all aboard. We're listening." Only the narrator and Earth speak. Records **Still Calling**. A approved by the person on 2026-11-30 | `card` |
| `card` | card | 10 | Rescued, A Week Apart, Snug or Still Calling, the time, the best | the picker |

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

The climb's fills were set in the pure sim so the cargo matters. On the
smoke's gravity-turn autopilot the climb reaches orbit with 0.19 of the
tank left with Juno's engine (26 s) and 0.23 with the samples (20 s);
with the spare tank about 0.41 is left. The descent starts at 75 % and the
scripted landing leaves about 45 %, near the hop's 40 % (`HOP_FUEL`); the
base tops the climb up to 50 %. Nobody has flown the hop or the heavy climb by hand; `R` during
the climb still restarts it, which is an escape before running dry.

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
smoke and `R`; nobody is hurt, and it has no lost ending.

### Cast

Frost Morning's jars and murmur voices (`CAST` in
`game/content/story/stories/round_before_tea.py`).

| Name | Who | Speaks |
|---|---|---|
| You | The apprentice, on a first flight | Never: your voice is the two choices in the morning, and the flying |
| Tallow | Old seal engineer, your teacher | Most radio lines: calm, short, one key a line. His own first flight came down in the duck pond ("The ducks were very understanding"); careful first, then quick |
| Gauge | Keeper of the weather | The exact numbers: the tea, HIGH 240, under six metres a second. Loves a chart, and dares you to go round twice |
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
(`Beat.interrupt`) and `radio_tea_poured` plays. Two routes: the dare
declined is the lesson as it always was (`morning`, `up`, `home`,
`ending_home`); the dare taken (`twice`) adds one lap between the flights
(`morning`, `up`, `second_round`, `home`, `ending_twice`), by `Beat.branch`
on `twice` at `up` and again at `home`.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `morning` | scene | 35 | One ordinary morning on Earth; the kettle goes on. Tallow sets the job, Gauge says the time ("Tea in three and a half minutes. I timed the kettle. Twice."), Tallow says what 140 is ("Earth's air ends at 140 metres. Above it, nothing slows you.") and that he will be on the radio. First choice: "I'm ready." or "What if I crash?" (a puff of smoke; `R` strikes a match; Tallow's own first flight came down in the duck pond). Then **Gauge's dare**: "By my chart, you could go round twice and still be home for tea." "Just once round." or "Twice round. Why not?" (`@set twice`). TEA IN 03:30 is set; it runs once the rocket flies | `up` |
| `up` | flight | 60 | Quest `first_up`, *Up and Round*: from Earth's pad by day, the six steps below. Fails on a crash, on coming back down (`off_target`: an early `X` lands it on the pad with the lean already ticked, so a fresh start is the clean way on) or on leaving Earth's pull (`adrift`: straight up with no lean, or `Z` long before the top) | `home`, or `second_round` with the dare |
| `second_round` | flight | 30 | Quest `second_round`, *Round Again* (the dare only): starts in the home flight's 280 m orbit with its fill, engine off. One step, a lap (`Objective(..., "lap", "earth")`, plate "Once more round", no key): done once the rocket has swept a full turn round Earth. Tallow: she goes round by herself; Gauge: the full stop key for faster time, the tea won't wait; halfway round at 48 sim s (`TEA_LAP_HALF_S`, half the orbit) Gauge is counting, and so is the kettle. Real seconds on the clock, as in every tutorial flight. Fails on a crash, a landing (`off_target`) or drifting off (`adrift`), with its own hint card | `home` |
| `home` | flight | 60 | Quest `first_home`, *Down for Tea*: starts in a 280 m circular orbit (`TEA_HOME_ORBIT_M`) with the tank 30 % full (`TEA_HOME_FUEL`); its first radio line is the handover ("Round once. Now home.", or "Twice round. Now home." after the dare). The six steps below. Fails on a crash, a landing over 6 m/s (`too_fast`), a landing before its step (`landed_early`) or a dry tank still in orbit (`adrift`). Stops the clock | `ending_home`, or `ending_twice` with the dare |
| `ending_twice` | scene | 20 | Back in the shop, Gauge pins up a new chart: "Exactly as my chart said." Tallow, kindly: "Showing off, on a first flight. Very good showing off, mind." and "Quick is good. Quick and careful is better. That was both." Records **Twice Round** | `card` |
| `ending_home` | scene | 20 | Back in the booster shop, Tallow pours the tea: a proper first flight, drier than his own (the ducks still talk about it). Records **Home for Tea** | `card` |
| `ending_tea` | scene | 20 | The kettle clicks off and one cup waits on the side: "Come in and have a cup. We'll finish after." After the dare, Gauge owns the hopeful chart and Tallow says charts can wait (`tea_dare`). Records **Tea First** | `card` |
| `card` | card | 10 | Twice Round, Home for Tea or Tea First, the time, the best | the picker |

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

The dare is the theme in small: be fast, or be careful. A slow first pilot
who takes it and never speeds time up can get Tea First with the dare's
lines; the radio names the full stop key. Twice Round is the story's best
ending (first in `Story.endings`), so only it stamps NEW BEST on the card.

### What it does not teach yet

The workshop, staging, the map, the escape tower and flying to a moon. The
rest of the original sheet plan (a workshop sheet, a flight to the moon
(Nib then, the Moon now), the safety kit, a
blinking key on a stall, "Watch it once", skipping a step) is in
[handbook/tocome.md](handbook/tocome.md) section 4.1.

## Story 4: Warm Ground (about 4 minutes)

> Io, 2071. A volcano is waking. Lift three people out before it does.

Kit 3 on the story picker (`game/content/story/stories/io_eruption.py`,
story id `io_eruption`, script `io_eruption.story`). A rescue from a survey
camp on Io, the moon of Jupiter, beside a volcano that has slept for years.
ERUPTION IN 03:00 (`CLOCK_S` 180 s) is set in the call and runs while the
lander flies; two choices at the camp spend it at once (`@spend`).

The line we hold: Io and Jupiter are real; everything else is invented (the
camp, the crew, the year, the ship). The crew are people in helmets whose
tinted visors hide their faces, as in Red Dust (the same `FaceRule`).
Nobody dies on screen: the lost ending, *A Light Left On*, follows a crash
on the climb, which the game cuts away from at
once; it is told afterwards from orbit (`# LOST ENDING` marks it: approved by the person on 2026-11-30).

### Setting

The Solar System's Io: radius 150 m, gravity 1.0 m/s^2, no air. The camp,
Saffron Camp, is a story site (`tuning.IO_SITES["camp"]`, 186 degrees round
Io, on the broadest level ground of seed 7's terrain; Io has no flattened
pad). The volcano is Marmalade, Fenn's name for her. She stands next door,
18 m past the camp (`tuning.IO_VENT_FROM_CAMP_M`, the `vent` site), as a
pixel-art toy volcano (below). The lander is the
*Tinderbox* (`mission_designs()["io_lander"]`: legs, Wick engine, a girder,
short tank, pod, no parachute), starting in a 40 m orbit of Io a quarter of
a lap short of the camp, with Io already awake (`MissionStart.awake`). Its
tank is filled only a little (12 %, `IO_FUEL`), and on Io its thrust to
weight is about 24: a second of full power throws it out of Io's pull, so
every line asks for a gentle `W`, never `Z`. On the climb the throttle
stops at 25 % (`Flight.max_throttle`, `tuning.IO_CLIMB_MAX_THROTTLE`), so
`W`, `Z` and Space all give 25 % there. In story flights the camp's
domes are drawn at the site (`story_director.BASE_SITES`), and the "near"
radio moment is measured for a small world (`tuning.NEAR_BY_WORLD["io"]`:
80 m along the ground and under 60 m up). Jupiter, 40 km off, is never in
frame. The full numbers are in [PHYSICS.md](PHYSICS.md) section 10.

### Cast

| Name | Who |
|---|---|
| You | Pilot of the rescue lander. Never speaks: your voice is the two choices at the camp, and the flying |
| Hale | The camp chief, in the last week of a long posting. Calm, plain, kind; no exclamation marks |
| Fenn | The volcanologist. Three years listening to Marmalade, and loves her far too much; talks fast when she rumbles |
| Wren | A rookie on a first posting: honest about being scared, brave anyway. Notices small things (the handle, the biscuits) and writes to Mum |
| Lark (radio) | The ship in high orbit, and her keeper: unhurried and kind, sees the volcano from above |

### The beats, as built

From `BEATS` in `game/content/story/stories/io_eruption.py`; budgets from
`BEAT_BUDGET_S`. When the eruption comes (the clock runs out) before the
crew are aboard, the run goes to `ending_sheltered`; once they are aboard,
the clock ends nothing.

| Beat | Kind | Budget s | What happens | Goes to |
|---|---|---|---|---|
| `call` | scene | 35 | Io from orbit. Lark: the volcano is waking, eruption in three minutes; Hale: three of us, and our ride isn't due till Thursday; Fenn introduces Marmalade; Lark: your gauge reads nearly empty, and on Io nearly empty is plenty; Wren: please, never full power. Hale's plan: at 30 metres out, `W` to 25 %, `X` when the touchdown mark reaches us | `down` |
| `down` | flight | 90 | *Down to the Camp* (quest `io_down`): a powered landing on the engine alone, steering help already on retrograde. Land within 100 m of the camp under 5 m/s (`IO_CAMP_RADIUS_M`, `IO_MAX_TOUCHDOWN`). The landing step's plate follows Hale's plan, one key at a time ([DECISIONS.md](DECISIONS.md), entry 81; `game/content/story/descent.py`): "Burn at 30 m out", `W` To 25%, `X` Engine off just before the mark reaches the camp, "Gently down", then `W`, `S` or `X` near the ground. Every failure here (crash, engine lost, too far, too fast, drifting off) is a puff of smoke and `R`. The camp gone by in orbit with no burn (`passed`, entry 83) has its own card, "Past the camp", and flies the run-in again by itself, about 40 s of clock instead of a 110 s lap | `camp`; `ending_sheltered` if the eruption comes (it ends the flight: `radio_erupts` in the air, after Marmalade's waking and a 7 s hold, below; on the ground Lark's "Stay put" instead, `radio_erupts_landed`, and the ending is told from the ground) |
| `camp` | scene | 45 | Saffron Camp. **Choice 1**, Fenn's data case: "Go, Fenn. Quickly." (`@spend 40`, `case` 1) or "Leave it. We go now." **Choice 2**, the way up: "Straight up through the ash." (`plume` 1: three quarters of a tank, no time spent; with the case too Hale warns it is tight) or "Fill up. Round the plume." (`@spend 30`, a full tank). After each spend, a clock run out goes to `erupts` ("Too late to lift"): Marmalade wakes beside the camp and the backdrop shakes. The boarding demo; Hale: "All aboard. I'll talk you up, one step at a time." and "Just never bring her down hard. With us aboard, there's no second go at that." | `up`; `ending_sheltered` if the clock is out |
| `up` | flight | 60 | *Up Before She Wakes* (quest `io_up`): from where the descent came to rest (`where="last"`; at the camp instead if that was on Marmalade's cone: `eruption.on_her`, below), three crew aboard (`Flight.crew`), steering on hold, the throttle capped at 25 %. Taught in two burns, five steps, one plate at a time (below): lift off, `W` to 25 %, lean a little, `X` at HIGH 40, then coast and burn sideways at the top. Loadouts: the case adds 120 kg (`IO_CASE_KG`), the ash route fills the tank to 9 % instead of 12 % (`IO_PLUME_FUEL`). A soft landing back, drifting off (Lark fetches them), the engine knocked off or a dry tank short of orbit is a retry with a hint card; after two, the card offers "Let Hale fly it". **A crash is final**: `on_fail=(("crashed", 1, "ending_ash"),)`. If the clock runs out now, Marmalade erupts below (`radio_erupts_below`, or `radio_erupts_below_crew` while Hale flies) and the climb goes on. Stops the clock | `ending_lifted_data` with the case, else `ending_lifted`; `ending_ash` on a crash |
| `ending_lifted_data` | scene | 20 | Up and clear of her, all three aboard, with every tremble she made on the way. From orbit, her gold fountain dome below and the lander beside it (`@backdrop marmalade afternoon`). Wren's last line follows the way up (`wren_round` or `wren_ash`). Records **Every Tremble** | `card` |
| `ending_lifted` | scene | 20 | All three aboard, over the same fountain; Fenn's readings stayed behind in the ash, gently ("Then we come back and listen again"). Records **Lifted Clear** | `card` |
| `ending_sheltered` | scene | 22 | She woke first. From the air (still flying down: her fountain from orbit, `@backdrop marmalade dawn`) or from inside the old lava tube (at the camp, `at_camp`: the camp at night, with her erupting beside it): dark, loud and somehow cosy, all four; Wren brought the biscuits; with the case, Fenn has her readings. By morning the camp is under the ash, and everyone is safe. Records **Sheltered** | `card` |
| `ending_ash` | scene | 20 | Told afterwards, from orbit at night (an empty orbit: `story_stage.EMPTY_AT`): the Lark goes round; on the camp's mast a little light blinks on its battery; Lark keeps four bunks made up and the kettle on; each time she passes over, she blinks her own light back. Records **A Light Left On**. A approved by the person on 2026-11-30 | `card` |
| `card` | card | 10 | Every Tremble, Lifted Clear, Sheltered or A Light Left On, the time, the best | the picker |

The call's teaching was flown in the pure sim before it was written: a burn
begun 15 to 50 m out at 15 to 40 % throttle, with `X` when the mark reaches
the camp, lands 8 to 30 m short of it at about 2 m/s; with the `X` a second
late it lands 60 m short, still inside the zone. The person has flown it
by hand on the way to the climb; nobody has measured a hand-flown descent
against these numbers.
Warm Ground's music is *Seven Stars and You* (`game/music.py` `STORY_TRACKS`,
added 2026-11-30); its lost ending plays the failure track.

### The climb, taught one plate at a time

One steady burn cannot work on Io: a full tank is more than Io's escape
speed, so a burn either falls back or leaves Io's pull. Since 2026-12-01 the
climb is taught the tutorial's way, in two burns, one plate at a time, with
Hale talking it through (`CLIMB` in `io_eruption.py`; the helps that happen
by themselves are `game/scenes/story_climb.py`). Five boxes, ticked in
order; each plate shows its key only once the key is due:

| Step | Box | Plate | Hale's line as it comes into hand (the keyboard's words) |
|---|---|---|---|
| `lift` | Lift off gently | `W` Until it ticks | "A full tank, the camp's last fuel. Hold W until we lift." (through the ash: "Three quarters of ...") |
| `power` | W to 25% | `W` To 25% | "We're up. Keep W on. She stops at 25% by herself." |
| `lean` | Lean over a little | `A D` Lean a little | "That's 25%. Now lean a little, A or D." |
| `off` | Engine off at HIGH 40 m | "Wait for HIGH 40", then `X` Engine off | "Good. Watch HIGH. When it reads 40, X." A late `X` brings "X now, pilot. HIGH is past 40." |
| `orbit` | Burn sideways up top | "Coasting to the top", then `W` Burn sideways just before the top | "Engine off. The nose turns sideways by itself. Coast up." and "Just before the top, W, and burn sideways." A late `W` brings "Nearly at the top. W now, sideways.", in time to act on |

In orbit Lark says "I have you all. Orbit. The kettle's on." What happens by
itself:

- **The 25 % cap.** `W` stops at 25 %, and `Z` and Space give 25 % too
  (`Flight.max_throttle`, the flight controls' `throttle_cap`). The `power`
  step is a new objective kind, `throttle`.
- **Io's own numbers.** The `X` waits for HIGH 40 (`IO_OFF_HIGH_M`, in
  `ENGINE_OFF_HIGH_BY_WORLD`; Earth's is 240), and the top burn's plate
  shows its key just before Io's slow, gentle top, 1.2 s before it
  (`TOP_KEY_BY_WORLD`; Earth's is 2 s). Hale's "X now" comes 0.8 s after
  the `X` is due (`IO_OFF_STALL_S`), and "Nearly at the top" 0.6 s after
  the `W` is due (`IO_TOP_STALL_S`), still before the top. The lean ticks at 10 degrees
  (`IO_LEAN_DEG`); either side reaches orbit.
- **The steering help.** As the `X` ticks it turns to PROGRADE by itself (a
  toast says so), so the nose comes round to the path while the lander
  coasts and the burn at the top goes sideways. If the lander then falls
  back past its top with no thrust, short of orbit, it turns to UP, so the
  lander comes down on its legs (a retry), never nose first (a crash here
  is the lost ending).
- **Level at the top.** While the burn at the top is in hand, the nose
  never goes below level, though the steering help still reads PROGRADE
  (`story_climb.LEVEL_AT_TOP`). Past Io's slow top the path bends down
  fast; held level, a late burn still goes sideways and closes the orbit.
- **Time slows near the top**, as in the tutorial (`WARP_TO_HIGH_POINT`
  lists `io_up`), and whenever the engine is lit.
- **The engine stops by itself** the moment the orbit ticks
  (`ENGINE_STOPS_IN_ORBIT`).

The hint card names the mistake for the step in hand
(`QUEST_FAIL_HINTS["io_up"]`, with `"<reason>:<step>"` lines for the
steps). Back on the ground, it says to keep `W` on to 25 %, to keep the
engine on until HIGH reads 40, or to hold `W` as soon as its plate shows,
just before the top; off past Io's pull, to lean a little first, to cut the
engine sooner, or to press `W` as its plate shows, just before the top. A
missed burn at the top that tips the lander has a card of its own. A tank
that runs dry short of orbit after the `X`, while the lander is still in the
air, ends the attempt at once, a retry, rather than skimming along Io (a
lander already down has landed back, and gets that step's own card). Its card has its own key in
`QUEST_FAIL_HINTS["io_up"]`, `"dry:<step>"` (`story_climb.DRY_HINT`;
`"dry:orbit"`), because a late `X` or a burn at the top out of time spent
the tank: "Out of fuel, short of orbit. Save fuel: X right at HIGH 40, then
W as its plate shows." As the card comes, the steering help turns to UP, so
the lander comes down on its legs behind it.

**Let Hale fly it.** After two missed climbs (`IO_HAND_OVER_AFTER`:
landing back, drifting off, the engine knocked off or a dry tank; a crash
is the lost ending and never brings a card), the hint card shows a third key
beside "Fly it again": `G` "Let Hale fly it" (Square on a PlayStation pad, X
on an Xbox pad: the `story_skip` action, `text.HAND_OVER_LABELS`). Taken,
the climb starts again from the same place with the crew flying
(`CREW_CLIMB`, `Flight.hand_over`): Hale says "I have her, pilot. Hands off,
and watch. Up in three."; one box, "Hale flies you up", and a plate with no
key, "Hale is flying"; three seconds later the crew's gravity-turn autopilot
lifts off. The pilot's keys and `R` are quiet, and the clock decal keeps
ERUPTION IN. If the clock runs out while Hale flies, Fenn and Hale have
their own lines (`radio_erupts_below_crew`), which ask nothing of the pilot.
The orbit, Lark's line and the ending are the same as if the pilot had flown
it: the case still picks Every Tremble.

Scripted pilots flew the taught climb through the real scene on 2026-12-01,
on all four loadouts: those who did what the plates said reached orbit every
time, and so did Hale. The ash route with the case is the tight one: a
pilot can reach orbit with only a few per cent of its fill left. The numbers
are in `tuning.py` beside `IO_CLIMB_MAX_THROTTLE`. Nobody has flown the new
climb by hand.

### Marmalade, next door

She stands 18 m past the camp, counter-clockwise (`IO_VENT_FROM_CAMP_M`), on
the far side from where descents come to rest (the smoke's `X` on the mark
rests about 2 m short of the camp): a pixel-art toy volcano
about 14 m wide and 6 m tall, marmalade orange with rust stripes and a
sulphur crust on her rim (`game/scenes/io_volcano.py`). She is drawn only,
with no ground and no collision, so nothing can crash into her. A descent
that comes to rest on her cone (an `X` a little early) still lands, but the
climb then starts at the camp: a landed start is never made within 9 m of
her vent (`eruption.on_her`: half her width, `io_volcano.CONE_M`, and
`CONE_CLEAR_M`, 2 m, more). The player
sees her coming in to land, beside the domes in the camp scenes, at the
start of the climb, in the endings and on the story picker's box art, which
shows her cone and her MARMALADE plate beside the Tinderbox. In flight her
MARMALADE plate points at her caldera once she reads apart from the camp on
screen, or once she erupts (hidden once the climb has lifted
off), and while she is off screen an edge tag points the way.

She follows the story clock (`game/scenes/eruption.py`): a lazy sulphur
puff now and then; in the last minute her caldera glows, with harder puffs
and embers; at 00:00 she erupts, with a shock ring, lava bombs on slow arcs
thrown away from the camp, a column and a gold fountain dome that keeps
going. Her particles are the `MARMALADE_*` tables in
`game/render/particles.py`. Her waking is felt by where the player is:

- **In the descent** (`eruption_flight.LOUD_QUESTS`): a knock, a warm flash,
  the title MARMALADE / is awake on an edge, clear of the objectives and the
  radio strip (the HUD's title card), a synthesised rumble, a
  quake that keeps its size zoomed out, and a tall first blast. The flight
  holds 7 s before the cut (`OUT_HOLD_BY_STORY_S`; other stories hold
  3.5 s) while Lark says "She's going. Pull up, pilot." If the lander is in
  the air on a path that comes down, it pulls up by itself during the hold
  (`eruption_flight.PullUp`: the pilot's hands are off), at 1x, and climbs
  away, so it never touches down or crashes on screen. One whose tank cannot
  lift it clear gets the short hold, 3.5 s (`OUT_HOLD_S`), instead. One
  standing on the ground, or touching it, stays where it is, and the radio
  says so: Lark's "She's going. Stay put, pilot. Engine off."
  (`radio_erupts_landed`, DECISIONS entry 83), and the ending is told at the
  camp at dawn ("Marmalade wakes as you touch down.", `sheltered_down`).
  Then `ending_sheltered`. The whole dome takes
  longer than the hold to form; it is seen whole in the endings and the
  camp scenes.
- **On the climb** she is quiet: no knock, no shake, no flash, no title and
  no first blast, only a softer rumble, and her edge tag turns hot. The
  climb goes on.
- **At the camp**, a `@spend` that runs the clock out wakes her in the scene
  (`erupts`, "The ground jumps."): the backdrop shakes (the world only,
  never the dialogue strip) and she rumbles.
- **In the endings**, Every Tremble, Lifted Clear and Sheltered from the air
  show her gold fountain dome from orbit, the lander hanging beside it (the
  `marmalade` place, `@backdrop marmalade`); Sheltered at the camp shows her
  erupting beside the domes at night. `ending_ash` keeps its empty orbit at
  night, as before.

## Measured run times

`tools/story_smoke.py` at its default 1280x720, measured on 2026-11-30 by
each story's writer with that story's runs (`--only`), each printing
`STORY SMOKE OK`; the four modules were not timed together in one run.
Warm Ground's seven runs were measured again on 2026-12-01, after its climb
was taught and Marmalade was drawn. Red Dust's eight runs and Warm Ground's
eight were measured again on 2026-12-04 (`--no-shots`), after the descents'
plates, the `passed` card and the held clock ([DECISIONS.md](DECISIONS.md),
entries 81 to 83). All 26 were measured together on 2026-12-05
(`--no-shots`, one run, `STORY SMOKE OK`); only the runs with a card that
flies the flight again by itself had changed (`frost_pulled`, `frost_lost`,
`frost_lost_moss`, `io_late`: its card now stays up to be read, entry 85). The
runs are `RUNS` in `tools/story_runs/<story id>.py`. The scripted player
spends the lint's reading estimate for every line, and uses the sim's
autopilots where hands would be, except in the tutorial, Frost Morning's
joint test and Warm Ground's climb, which it flies by their call-outs. A scene holds the clock, so
the reading counts in the run time but not on the clock (a `@spend` does
spend it). A run time includes 10 s for reading the card. "Timed" runs fail
over five minutes (`tea_home` and `tea_twice` too).

| Run | Path | Ending | Run time | Clock left when it stopped |
|---|---|---|---|---|
| `frost_held` (timed) | luck to Ember, the joint test flown by its call-outs, seal then full chart, afternoon watched | Held | 4:00 | 02:06 |
| `frost_records` (timed) | luck to Moss, the records room (`@spend 30`), memo then full chart | Held | 3:42 | 02:00 |
| `frost_pulled` | test left (`G`), meeting lost, first abort missed on purpose, second fired | Pulled Away | 4:22 | 02:13 |
| `frost_too_late` | luck to Moss, dawn forced during the cold soak | Pulled Away | 2:58 | forced to 00:00 |
| `frost_lost` (timed) | test left, meeting lost, both aborts missed (the route) | Remembered | 4:01 | 02:13 |
| `frost_lost_moss` | the same with Moss | Remembered | 4:01 | 02:13 |
| `red_rescued` (timed) | the intended way, the samples and the rock | Rescued | 2:56 | 02:32 |
| `red_heavy` (timed) | Juno's engine and the rock: the heavy climb | Rescued | 3:03 | 02:26 |
| `red_hop` (timed) | down far on purpose, the hop, the spare tank, no rock | Rescued | 3:48 | 01:59 |
| `red_walk` (timed) | down far, the walk (`@spend 45` twice), the samples and the rock | Rescued | 3:23 | 01:12 |
| `red_apart` | down far with the clock low (a slow pilot), the walk: the storm catches them | A Week Apart | 2:28 | 00:00 |
| `red_hop_storm` | down far, the storm forced during the hop | A Week Apart | 2:14 | forced to 00:00 |
| `red_snug` | the storm forced during the descent | Snug | 1:13 | forced to 00:00 |
| `red_grounded` | the descent with the pilot's own W held from 0.6 m, the storm forced as the legs touch: every frame of the hold checks the lander stays put (DECISIONS entry 86) | Snug | 1:59 | forced to 00:00 |
| `red_silence` | Juno's engine, no rock, the climb crashed on purpose (the route) | Still Calling | 2:32 | 02:50 |
| `io_data` (timed) | the case, round the plume | Every Tremble | 2:51 | 00:47 |
| `io_lifted` (timed) | no case, through the ash | Lifted Clear | 3:04 | 01:45 |
| `io_tight` (timed) | the case and through the ash: the tight climb | Every Tremble | 2:56 | 01:16 |
| `io_hale` (timed) | the case, round the plume; the climb missed twice (off past Io's pull, then back down), then "Let Hale fly it" | Every Tremble | 2:56 | 00:44 |
| `io_sheltered` | the eruption forced during the descent (its 7 s hold) | Sheltered | 1:12 | forced to 00:00 |
| `io_grounded` | the descent flown as the radio says, the eruption forced as the legs first touch, with the pilot's touch of W still on: Lark's "Stay put", and every frame of the hold checks the lander stays put (engine off, on its legs, upright), told from the ground (`sheltered_down`) | Sheltered | 1:41 | forced to 00:00 |
| `io_late` (timed) | a slow pilot lets the camp go by three times (three `passed` cards, each flying the run-in again by itself), then lands with the case: Fenn's forty seconds run the clock out at the camp | Sheltered | 4:26 | 00:00 (00:26 at the camp) |
| `io_ash` | the case and through the ash, the climb crashed on purpose (the route) | A Light Left On | 2:31 | 01:40 |
| `tea_home` (timed) | the tutorial by its call-outs alone, the dare declined: each plate's key 0.9 s after it shows, a held key let go 0.3 s after its plate changes (no autopilot) | Home for Tea | 1:53 | 02:44 |
| `tea_twice` (timed) | the dare taken: the lap at 10x | Twice Round | 2:07 | 02:30 |
| `tea_out` | the tea forced during the home flight | Tea First | 1:36 | forced to 00:00 |
| `tea_twice_out` | the dare taken, the tea forced during the lap | Tea First | 1:28 | forced to 00:00 |

Every timed run is inside the five-minute rule, and `tea_home` must also
stay under 4 minutes (its `limit_s`). The new choices and routes added time:
`frost_held` was 3:34 on 2026-11-29 (the shop grew from about 46 s to 68 s
of reading), `red_rescued` 2:40 and `tea_home` 1:41. Every route through
the beats, played the intended way, also fits by its reading budgets
(`tests/test_story_stories.py`, `test_every_route_fits_the_run_time_rule`):
the longest are Red Dust's far landing and hop, and its lost ending, at
exactly 300 s, Frost Morning's lost ending at 298 s, Warm Ground's at 260 s
and the tutorial's dare at 215 s. A real first run is slower than a script:
the planned run times shown on the picker are 4:30, 4:00, 4:00 and 3:00
(`RUN_TIME_S`; Frost Morning's 4:30 may now be low, as its scripted run is
4:00). Frost Morning has no hard cap. Its clock bounds only the flying
before the meeting (a scene holds it, and the meeting stops it), not the
reading or the launch after it.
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
  ("Learn to fly" on its card); Frost Morning, Red Dust and Warm Ground are
  `1`, `2` and `3` (`menu_kits.picker_stories()` numbers them in
  `stories.STORY_ORDER`), and kit 1 is highlighted when the picker opens.
  The box art follows the highlighted story: its last flight's rocket, and
  for a story whose last flight stands on another world, that world (Warm
  Ground's Tinderbox at Saffron Camp, with the domes, Io awake, and
  Marmalade next door, puffing, with her MARMALADE plate; the frame is wider
  for her, `ART_WIDE` in `menu.py`). `R` Start
  over appears under a paused run and begins it again from the top.
- **When the kits do not fit** (the lid at 1024x576, with its Controls and
  Music rows, or a picker of four full of records), the side panel packs itself tighter one step at a time
  (`game/ui/menu_layout.py`, `FITS`): the tagline goes, the title drops a
  size, then the cards go compact (the key cap beside the name), then two
  lines of small print a card, then one; last, the cards show only key,
  note and name (`NAMES_ONLY`), and the chosen kit's small print goes on a
  sticker under the box's clock decal (`MenuUI.sticker`). The tutorial and
  three stories, with full records and a Start over row, fit at all four
  sizes; a fifth kit would not fit at 1024x576. A roomy window keeps the
  full design.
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
| Per-story data | `game/content/story/stories/frost_morning.py`, `red_dust.py`, `io_eruption.py`, `round_before_tea.py` | One module per story: cast, beats, quests, sites, endings, lost endings, radio knots |
| Flow and quests | `game/content/story/flow.py`, `quests.py`, `steps.py` | Beats in order with branches, the clock's way out (`on_out`), a far landing's (`on_off_target`) and a routed failure's (`on_fail`; `flow.fail`, `flow.route`); objectives, triggers for radio lines, failure reasons, loadouts (`Loadout`: a fill or cargo by a run variable), where a flight starts (`Start(where="last")`); the teaching steps that tick on the world's state (`lean`, `steering`, `engine_off`, `warp`, `map`, `deorbit`, `lap`, `throttle`) and `liftoff`, a step's own call-out, the `stalled:<id>` moment |
| Story clock | `game/content/story/clock.py` | A countdown per story that only flights spend (a scene holds it, unless it says `@spend`), saved with the run |
| Records | `game/content/story/records.py` | Endings reached, best times, the run in progress (`StoryProgress`, saved in `progress.json`) |
| Lint | `game/content/story/lint.py`, `lint_meeting.py`, `lint_keys.py`, `lint_beats.py`, `paths.py`; `tools/story_lint.py` | Format, references, reading budgets, banned real-world names, every meeting path (alternatives included), every key a key word (`lint_keys.py`), the beats' routes, starts, loadouts, laps and lost endings (`lint_beats.py`) |
| Words and numbers | `game/content/story/text.py`, `tuning.py` | Every story label; every story number |
| Key words | `game/content/key_words.py`; `game/scenes/key_text.py` | Fill `{key:ACTION}` in a line with the words of the device in use (`strings.KEY_WORDS`, `strings.PAD_WORDS`); the scenes build the word function from the run's bindings |
| Second solar system | `game/sim/system_gen.py` (`RED_DUST`, `SYSTEMS`) | Mars, Phobos, Deimos, Earth and a sun |
| Parachute, canister, escape tower | `game/sim/parts.py`, `parachute.py`, `escape.py`; `game/art/safety_parts.py` | Generic parts; events `chute_armed`, `chute_open`, `chute_torn`, `chute_spent`, `escape_fired`, `escape_jettisoned` |
| Failure injection | `game/sim/failure.py` | `World.inject_failure(part, "joint_leak", at_time)`; events `failure` and `breakup` |
| World clock | `game/sim/clock.py` | Start a world at a named time of day (worlds do not spin, so the pad's local time is the home world's place in its year) |
| Mission rockets | `game/sim/missions.py` | The Sample Kettle, the Long Lantern, the Second Wind, the Teaspoon, the Tinderbox (Io), and where each starts |
| Menu and story picker | `game/scenes/menu.py`, `menu_kits.py`; `game/ui/menu.py`, `menu_layout.py` | The kit-box lid and the picker; kit 0, its keys and who is new (`menu_kits.py`, no pygame); the side panel's packing (`menu_layout.py`) |
| Story scenes | `game/scenes/story.py`, `story_stage.py`; `game/ui/dialogue.py`, `portraits.py`, `evidence.py` | Dialogue on the decal strip, jar and helmet portraits, choices, backdrops, the evidence board, the story card |
| A run across scenes | `game/scenes/story_flow.py` | `StoryFlow`: starts, saves and resumes a run, hands flights to the director |
| Story director | `game/scenes/story_director.py`, `story_overlay.py` | Runs a story's flights inside the flight scene: clock, objectives, radio, call-outs, edge tags, the landing guide for a `land_near` step (beacon, zone, touchdown mark, purple guide: `Overlay._landing_guide`), the leak and the abort, the hint card, the storm, the stop in faster time before the high point (the tutorial's climb and Warm Ground's), Warm Ground's climb helps and "Let Hale fly it" (`story_climb.py`, the director's `climb`). It tells the tracker each frame whether the map is open and how many real seconds passed. Its hooks include `allows_toast(topic)` (only `STORY_TOASTS` get through `flight_effects.say`), `wants_opening_hint()` (whether the SPACE call-out is the next step; never while the step in hand has its own) and `own_callout()` |
| Marmalade (Warm Ground) | `game/scenes/eruption.py`, `eruption_flight.py`, `io_volcano.py`; the `MARMALADE_*` tables in `game/render/particles.py` | The volcano next door to the camp: her cone in pixel art, her stage on the story clock and her eruption; in flight, her waking, the pull-up in the hold (`PullUp`), her plate and edge tag; on the stage (`story_stage.py`), the camp backdrop that follows the clock and the `marmalade` place, her fountain from orbit |
| Murmur voices | `game/audio/murmur.py` | Syllable chirps per character, deterministic |
| Story smoke | `tools/story_smoke.py`; `tools/story_runs/` | Plays every story to every ending, hidden, and prints `STORY SMOKE OK`; the runs are one module per story (`RUNS`, `CHOICES`, `FLYING`; `spec.Run`), and a new story adds its own module and nothing else |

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
| `@set`, `@add`, `@if CONDITION -> knot` | Variables and branching; the built-in condition `clock_out` is 1 once the clock is out |
| `@backdrop`, `@title`, `@wait`, `@evidence`, `@show`, `@demo`, `@demo off`, `@ending` | Commands for the game (`@demo off` puts the evidence board away) |
| `@spend SECONDS` | Spends the story clock at once (not in a radio knot; at most `SPEND_MAX_S`, 120): a search, a walk, a detour. The decal says what went |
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
- Every scene has one choice that matters, or none. (Red Dust's boarding
  has two menus: the cargo that matters, then Pip's rock, the free, kind
  one.)
- More routes, not more length: a new choice is a new way through, and
  every route stays inside five minutes by its budgets.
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
| A lost ending (a crew that does not come home) reads as grim, or, in Frost Morning, too close to the real event | Reached only by a routed failure, cut away from before anything is seen; told afterwards, quietly, with one small thing left behind; no blame on the player; the failure track | All three were approved by the person on 2026-11-30 (`# LOST ENDING` in the scripts, and their `ENDING_TITLES` and `ENDING_LINES`): no word changes without a person |
| A run takes longer than 5 minutes | Every beat has a reading budget; the story smoke fails a timed run over 5 minutes; the clock bounds the flying before the meeting | Scripted runs pass; no human timing yet; a scene holds the clock, so a slow reader's time is not capped, and Frost Morning's dawn launch has no cap |
| Generated dialogue reads generic | A voice guide per character, a reviewer cutting AI habits, a human edit pass | A writing pass was under way on 2026-11-28; no human has edited a line |
| The abort or the Mars landing is too hard | Generous windows, restarts close to the hard moment; on Mars, a beacon, the landing zone, a touchdown mark and a purple guide, and a call that says which key and when; a soft landing far from the base is a hop or a walk, not a failure | Nobody has flown either by hand. Frost Morning's second miss is now the lost ending, so its first miss's line and card say plainly it is the last chance |
| The Io landing or climb is too hard (thrust to weight 24; a crash on the climb is final) | A gentle-burn recipe flown in the pure sim, every descent failure a retry, steering help on, "never full power" said three times, Hale's warning before the tight choice; since 2026-12-01 the climb is taught one plate at a time with the throttle capped at 25 %, the steering help turns by itself, a hint card for each step, and "Let Hale fly it" after two misses | The person failed the old climb five times. Scripted pilots who follow the plates reach orbit on every loadout; nobody has flown the new climb by hand |
| The tutorial is too fiddly for a first pilot (letting go of the lean, the cut at HIGH 240, the burn at the top, the landing under the chute) | A gentle rocket; numbers tuned on a scripted novice grid (169 of 180 reach orbit); faster time stops itself before the top; a helper line on every stalled step; `R` and a kind hint card | Nobody has flown it by hand |

## Open questions

1. ~~The dedication's wording (a person must approve it).~~ Approved on
   2026-11-29, unchanged word for word.
2. ~~Does the player fly ending A's launch, or watch it?~~ Decided: watched.
3. ~~A third story, if time allows.~~ Built as the tutorial, Round Before
   Tea; a fourth, Warm Ground, on 2026-11-30. A fifth would not fit the
   picker at 1024x576; more seeds are in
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
7. ~~Should Pip's rock weigh something?~~ 5 kg since 2026-11-29
   ([DECISIONS.md](DECISIONS.md) entry 62); the real cargo choice is now
   the boarding's engine, samples or tank (`Flight.loadouts`).
8. The words of the three lost endings (a person must approve them).
