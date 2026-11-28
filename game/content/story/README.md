# game/content/story

Story mode: two short stories, each against a clock, each played start to
finish in at most 4 to 5 minutes by someone new to it. **Frost Morning**
(DAWN IN 03:45): one flight before dawn, the meeting, the launch. **Red Dust**
(STORM IN 04:30): a rescue on Mars in an invented 2042. The plan, the beats
and the line we hold are in [docs/STORY.md](../../../docs/STORY.md). Read that
first. The clock lengths are `tuning.CLOCK_S`; if they change, search the
scripts for what is said aloud (below, "Numbers said aloud").

## Checking a script

```bash
.venv/bin/python tools/story_lint.py                                             # every script
.venv/bin/python tools/story_lint.py game/content/story/scripts/red_dust.story   # just one
```

The lint prints one `file:line: message` per problem, or a one-line
all-clear, and exits 1 on problems. It is quick: run it after every edit. It
checks the format, the cast and moods, the commands and their ids, that every
entry and radio knot exists and every other knot is reached, the radio rules,
line lengths, the words we never use, the meeting's rule (it plays every path),
the dedication's place, and each scene's reading time against its budget
(`tuning.BEAT_BUDGET_S`; the full list is at the top of `lint.py`).

Then play it: `pytest tests -q` covers the scripts too, and the story smoke
(`.venv/bin/python tools/story_smoke.py`) plays both stories to every ending,
hidden, prints each run's length and ends with `STORY SMOKE OK`. A timed run
over five minutes fails it.

## Files

| File | What it is |
|---|---|
| `scripts/frost_morning.story` | Story 1: the shop, the cold-soak radio, the meeting, the two launches, both endings, the credits |
| `scripts/red_dust.story` | Story 2: the call, the landing's radio, boarding, the climb's radio, both endings |
| `stories/` | One module per story: its cast, beats, flights, objectives, radio triggers, endings |
| `script.py`, `runner.py` | Read a `.story` file; step through it (lines, menus, variables, commands) |
| `lint.py` | Everything that parses but is still wrong (what `tools/story_lint.py` runs) |
| `quests.py`, `clock.py` | The flights' objectives and triggers; the story clock |
| `evidence.py`, `state.py` | Frost Morning's evidence and chart; story progress and saves |
| `cast.py`, `text.py`, `tuning.py` | Portraits and voices; every short label; every number |

Everything a player reads in story mode lives in this folder: dialogue in
`scripts/`, short labels in `text.py`. That is the one exception to "all text
goes in `game/content/strings.py`" ([DECISIONS.md](../../../docs/DECISIONS.md), entry 35).

Three pieces of story data a writer may meet outside the scripts:

- **`Beat.out_knot`** (`model.py`): a scene the clock can run out in. Once
  the clock is out, the scene goes to this knot at its next menu. Frost
  Morning's meeting uses it (`kettle_boils`).
- **`Flight.fuel`** (`quests.py`): every tank's fill at the start of a
  flight and on each retry (`None`: the mission rocket's own fill). Red
  Dust's climb uses `tuning.CLIMB_FUEL` (0.7); the cold soak's 10 % is the
  mission rocket's own (`game/sim/missions.py`).
- **`text.QUEST_FAIL_HINTS`**: a quest's own hint-card line for a failure
  reason, where the general one in `text.FAIL_HINTS` would be wrong (Red
  Dust has no canister, so its `part_lost` lines talk about the engine).

## Editing a script

A script is a list of **knots**: named blocks of lines. The game starts a
scene at a knot and plays it to `-> END`.

```
=== shop
@backdrop shop night
TALLOW: Squeeze a seal and let go.
* I'll fly it up. -> fly
* How long have we got? -> time

=== time
GAUGE: Dawn in under four minutes. The nought is important to me.
-> fly

=== fly
@set volunteered
TALLOW (warm): Off you go, then.
-> END
```

| Line | Means |
|---|---|
| `=== name` | Starts a knot. Lower case letters, digits and `_`. Each name once per file |
| `SPEAKER: text` | A spoken line, at most 140 characters |
| `SPEAKER (mood): text` | The same, with a mood for that line |
| `* text -> knot` | A choice, at most 60 characters. Choices in a row make one menu |
| `* text -> knot @if condition` | A choice that only shows when the condition is true |
| `-> knot`, `-> END` | Jump to a knot, or end the scene |
| `@set var`, `@set var 3`, `@add var -1` | Variables. Whole numbers; unset is 0 |
| `@if condition -> knot` | Jump only if the condition is true; otherwise carry on |
| `# text` | A comment |

Every knot ends with a jump or a menu, and a menu ends its knot. A condition
is terms joined by `and`: `var`, `not var`, or `var >= 2` (also `<=`, `>`,
`<`, `==`, `!=`).

**Game commands:**

| Command | Does |
|---|---|
| `@backdrop PLACE TIME` | Frost Morning: `pad`, `shop`, `records`, `meeting`. Red Dust: `base`, `orbit`. TIME is `night`, `dawn`, `day` or `afternoon` |
| `@title Some words` | A big title card (about 2 s) |
| `@wait 2` | A pause, more than 0 and at most 10 seconds. It spends the clock |
| `@evidence add ID` | Frost Morning only: records the item and sets `ev_ID` to 1 |
| `@show ID` | Puts an evidence item on screen |
| `@demo NAME` | A small animation. Frost Morning: `seal_squeeze`, `seal_cup` (shows the stiff seal), `seal_stiff`. Red Dust: `boarding` |
| `@ending NAME` | Records the ending: `held`, `pulled_away`; `rescued`, `snug` |
| `@quest start ID`, `@quest done ID` | Not needed: the story's beats (`stories/`) start and finish the flights |

**Moods:** `calm`, `warm`, `worried`, `firm`, `bright`, `small`, `shaken`,
`glad`, `tired`, `proud`. A mood changes the flame (or the helmet's tilt) and
the pitch of the murmur. Leave it off and the speaker rests. NARRATOR takes no
mood.

**Line ids.** Every spoken line has an id, `<file>.<knot>.<n>`, n counting the
spoken lines in that knot from 1 (`red_dust.call.3`). Recorded voices, if they
ever come, are matched by id. Rewording is fine; adding or removing a line
shifts the ids after it in that knot.

## Writing for five minutes

The clock runs while a scene is read, so every word costs the player flying
time. The lint estimates a scene's reading time (1 s a line, plus the text at
20 characters a second, plus 3 s a menu, 2 s a title, 3 s a demo, 2 s a shown
item) and compares the longest path with the beat's budget in
`tuning.BEAT_BUDGET_S`: shop 40 s, meeting 60, call 30, boarding 15, the
short scenes 15, endings and credits 20.

- A scene is at most about 8 spoken lines. A radio line is under about 60
  characters and helps you fly: when to cut the engine, when to open the
  chute, how far to the base, how long until the storm.
- One choice that matters per scene, or none.
- Say the time out loud once a scene ("Dawn in under four minutes", "You've
  got four", "When the kettle boils, I decide"). The clock keeps
  running while lines are read, so a line that names its live value says
  "under" ("Under a minute to dawn"): the warning radio can play a few seconds
  late, and the decal shows the exact number.
- The endings never name the run's time; the story card shows it.
- Cut filler and habits: no scene line that only reads out the objective
  panel (a radio line at the moment the number matters is different), no
  scene where every line ends on a joke, no exclamation marks from Rhee or
  Tallow (calm is their warmth).
- Short sentences. British spelling (metres, colour, cosy). When in doubt,
  cut a word.

## Knot conventions: Frost Morning

**Entry knots**, where the game starts a scene, in the order of the beats:

| Knot | Beat |
|---|---|
| `shop` | 1. The seal and the job; DAWN IN 03:45 starts |
| `meeting` | 3. The case. Leaves `held` at 1 (the launch waits) or 0 (it goes at dawn) |
| `too_late` | Instead of the meeting, when dawn comes first. `launched` follows it |
| `held` | 4a. The afternoon pad, before the afternoon launch |
| `launched` | 4b. The dawn pad, before the dawn launch (after the meeting or `too_late`) |
| `ending_held`, `ending_pulled_away` | 5. The endings; each records its own `@ending` |
| `credits` | Thanks, and the dedication |

**Radio knots** start with `radio_` and play in the flight strip while the
pilot flies: the cold soak plays `radio_liftoff`, `radio_above_air`,
`radio_chute_open`, `radio_landed_ok`, `radio_landed_far`, `radio_too_fast`,
`radio_crashed`, `radio_dawn_warning`; the afternoon launch, which the player
watches (the crew's autopilot flies it, so its lines describe and never
instruct), `radio_liftoff_held`, `radio_orbit_held`; the dawn launch `radio_liftoff_dawn`,
`radio_seal_leak`, `radio_abort_fired`, `radio_chute_open` (shared, so it suits
the canister and the pod), `radio_pod_down`, `radio_abort_missed` (which jumps
to `radio_abort_hint` after two misses). Radio knots only speak, `@set`,
`@add`, `@if`, and jump to radio knots or `END`. The abort window is about
three seconds, so `radio_seal_leak` is one short line.

**Evidence.** `stiff_seal` is earned in flight: the game adds it when the
canister comes home safely; the script never does. Gauge brings
`chart_damaged` and `chart_all` to the meeting, which adds them.

**The meeting** keeps its score in `heard`; its table is the comment at the top
of the knot. Sconce decides as soon as the seal (the meltwater cup) and the
chart of every flight have both been shown, or when the kettle boils after
three things. Dawn can also come mid-meeting: the meeting beat's `out_knot`
is `kettle_boils` (`Beat.out_knot`, `stories/frost_morning.py`), so once the
clock is out the scene goes there at its next choice and Sconce decides with
what has been shown. The game makes that jump itself (`Runner.goto(knot)`);
the script needs no line for it, and the lint checks that an `out_knot` is
part of its scene. The lint plays every path and checks that `held` ends 1 only on
a path that showed both, and can end 1 whenever the seal was earned. The chart
of only the damaged flights is the trap: Sconce answers it fairly (the warm
plus 24 flight, scorched), it costs a point, and the full chart wins it back
because Sconce says out loud that it answers the warm dot. What Sconce says
must match what the score does. The meeting resets every variable it uses
when it starts; `shop` resets `held`, `launched` resets `abort_misses`.

**The dedication** in `credits` is the only place the real event is named. It
sits directly under `# DRAFT: a person must review this wording before it
ships`, as one block with no blank line inside it, which is exactly what the
lint exempts. A person approves the wording before it ships.

**Numbers said aloud** must agree with `tuning.py` and `evidence.py`: DAWN IN
03:45 (`CLOCK_S`), so Gauge's "Dawn in under four minutes" in `shop`; "Under a
minute to dawn" (`CLOCK_WARN_S`, 60 s); home under 6 m/s; minus 4 at dawn,
plus 13 in the afternoon; three seconds to fire the tower (`ABORT_WINDOW_S`), a
10 second rewind; twelve flights, every one under plus 19 damaged, the warm
damaged one at plus 24. If one changes there, search the script.

## Knot conventions: Red Dust

**Entry knots:** `call` (STORM IN 04:30 starts), `boarding` (after the
landing), `ending_rescued` (back in orbit before the storm), `ending_snug` (the
storm came first, at any point). Each ending records its own `@ending`.

**Radio knots.** The landing: `radio_deorbit` (the line first dips into the
air: X when the line ends at the base), `radio_chute_open` (the thin air's
chute needs the engine: W), `radio_near_base`,
`radio_landed_ok`, `radio_landed_far`, `radio_too_fast`, `radio_crashed`.
Landing far or a little hard is not a failure in Red Dust, so those two lines
offer a hop as well as R ("Hop over, or R to try again", "Hop up and land
softer, or R to try again"). A bump that knocks the engine off is a failure
(`fail_on` and `keep_parts` in `stories/red_dust.py`): the hint card speaks
for it, from `text.QUEST_FAIL_HINTS`, and no radio knot is needed. The climb: `radio_liftoff`,
`radio_orbit`. Either flight: `radio_storm_warning`, `radio_storm_hits` (then
the story goes to `ending_snug`), `radio_earth_late` (once in each flight; a
counter, `earth_late`, picks the message, and `call` resets it).

**The rock.** `boarding` asks one small question: does Pip's rock come? It
sets `took_rock`, which `ending_rescued` reads. `call` resets it. The
boarding scene ends on Rhee's "Three aboard, and your tanks topped up from
ours. Go.", which matches the climb's start: the director refits the landed
lander with the tanks at `tuning.CLIMB_FUEL` (0.7), the engine off and the
steering help on hold, however the landing went.

**Numbers said aloud** must agree with `tuning.py`: STORM IN 04:30
(`CLOCK_S`), so the narrator's "four and a half minutes" in `call`, and Rhee's
"You've got four" about 25 s later; "Under a minute to the storm"
(`CLOCK_WARN_S`, 60 s); land within 100 m of the base under 5 m/s. Pip's rock,
Four Minutes, is named after Rhee's line. Earth's twenty-minute delay and the
six-month journey are story facts.

## Keys in dialogue

The bindings are in `game/scenes/flight_controls.py`; a line names a key only
as it is bound there. Space lights the engine or lets a stage go, Z is full
power and X cuts the engine, W and S the throttle, T cycles the steering help,
C opens the parachute (or readies it to open itself on the way down), E fires
the escape tower, R strikes a match (flies again). The story flights show the
key for the step in hand as a call-out, so a line names a key only when it
says when to press it ("Three seconds to press E", "C sooner next time", "X,
engine off, when the line ends at the base").
Red Dust's descent starts with the steering help already on retrograde, so
`call` only says when to burn ("Burn when we're just ahead"); the climb
starts on hold. If a binding changes, search the scripts and `text.py` for
the key's letter (the lines that name keys today: Space and C in `shop`; C
and R in the cold-soak radio; E and C in `launched` and the dawn radio; X,
C and W in Red Dust's descent radio, and R in its landing and crash lines).
Use
the game's own words for what is on screen: "the line" (the trajectory), "the
high point", "the low point", "prograde", "retrograde".

## The line we hold

**Frost Morning** (from [docs/STORY.md](../../../docs/STORY.md)):

- No real names, places, mission names, dates, agencies or vehicles anywhere
  but the DRAFT dedication. The lint knows a list of them.
- Nobody dies. The worst thing is a lost rocket and a puff of smoke. A missed
  abort is a retry, never a loss.
- No villain. The antagonist is pressure: the schedule, a whole planet
  watching, "it worked last time". Sconce is a good person carrying a heavy
  load, and the script never mocks anyone.
- Flames have no faces and no hands: no eyes, smiles, nods, frowns, fingers or
  shrugs, in any line. Feeling shows in the flame: it sinks, leans, gutters,
  brightens. Tallow's "None of us has hands" is the one place hands come up.

**Red Dust:**

- Mars is real, and so are its two moons (the map names them); everything
  else is invented: the base, the crew, the year, the lander. No real
  missions, agencies, companies, people or named places on Mars. The script
  has no reason to name the moons.
- The crew wear helmets with tinted visors, so narration never describes a
  face. Show feeling in the body and the helmet: a hop, a tilt, a wave.
- Nobody gets hurt. A crash is a puff of dust; the storm means a week
  indoors, not a disaster.

**Both:** no AI-sounding filler ("tapestry", "testament", "delve", "journey",
"not just X but Y"), no rhetorical lists of three, no dashes as pauses.

## Voice guide: Frost Morning

Warm, gentle, a little funny. Worry is allowed, grimness is not. Nobody is
sarcastic at anyone's expense.

**YOU, the apprentice.** The newest hand in the booster shop, and the player.
Earnest and a bit brave. Speaks rarely and briefly: the choices do most of the
talking. Asks what the player would ask.

> And if it's too slow?
>
> And launch morning is minus four. Right off the cold end.

**TALLOW, the seal engineer.** Old, slow and steady; your mentor. He has
warned before and been told he worries too much, and half agrees. The bigger
the trouble, the smaller the sentence. Practical words: seal, joint, press,
spring back, kettle. Never says "disaster", never "I told you so".

> A slow seal is a late seal. The fire won't wait for it.
>
> It worked last time. That's what worries me.

**SCONCE, the launch director.** Tall, polished, kind, formal, tired; carries
a planet's hopes. Wants to say yes and needs a reason that holds up in front of
everyone. Under stress the sentences get shorter. When the case is weak, says
exactly what is missing; when wrong, says so.

> Give me a reason I can say out loud.
>
> They'll be disappointed. Disappointed and safe. I can live with that.

**VOTIVE, the captain.** Commands the Long Lantern (crew: Votive, Ember and
Moss). Calm blue-white flame. Radio-plain: what is happening, then what is
needed. Warmth shows in one dry line.

> Apprentice, the escape tower is yours.
>
> The Long Lantern is gone. None of us is. That's the right way round.

**GAUGE, the weather keeper.** Thin jar with a thermometer down the side.
Loves exact numbers and says them precisely. Cheerful and fussy, never smug.
The precision is the joke and also the help: the number Gauge reads is the one
the player needs.

> Dawn in under four minutes, at minus four point nought. The nought is important to me.
>
> Under six metres a second, please.

**NARRATOR.** Present tense, plain and short. Where we are and what the flames
do. No opinions, no jokes, no faces.

> You squeeze the seal and drop it in meltwater. It stays squashed.
>
> The kettle clicks off.

## Voice guide: Red Dust

Brisk, warm and funny under pressure. People who like each other, in a hurry.
Everyone is competent; the storm is the only problem.

**YOU, the pilot.** Six months alone in a lander to get here. Never speaks a
line: the player's voice is the choice in `boarding`, and the flying.

> Bring the rock.
>
> No time, Pip!

**RHEE, the base commander.** Calm, and counts everything: crew, seconds,
helmets. Short, level radio sentences, the useful number first. Never raises
their voice; the warmth is in the counting.

> Three aboard, and your tanks topped up from ours. Go.
>
> Counted again, to be sure. Still four. Thank you, pilot.

**JUNO, the base engineer.** Took the broken engine apart and is fond of it.
Jokes when scared, and the more scared, the drier. Gives flying tips like a
mechanic: plain, practical, a little rude to the air.

> I took it apart. It's lovely inside. It still won't light.
>
> Now that, Earth, we can do.

**PIP, the youngest scientist.** First time off Earth. Earnest, excited,
polite, and slightly overwhelmed in the best way. Names things. Asks the
question everyone else was thinking.

> That's Earth. Twenty minutes behind. They don't know yet, do they?
>
> Thank you! I've named it Four Minutes.

**MISSION, Earth.** Always twenty minutes behind, and never knows it. Formal,
cheerful, kind, and answering something that is already over. Every line
starts with a call sign ("Base, this is Earth"). The running joke and the
point: nobody can help you be fast.

> Base, this is Earth. A quiet week on the forecast. Enjoy it!
>
> Lander, this is Earth. Welcome to Mars. Take your time!

**NARRATOR.** As in Frost Morning: present tense, short, what we can see.
Helmets, dust and light; never a face.

> Mars, 2042. Your lander took six months to get here. The storm on the ridge will take four and a half minutes.
>
> The storm gets there first. For a week the world outside is orange and dark.
