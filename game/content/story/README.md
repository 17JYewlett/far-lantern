# game/content/story

Story mode: three short stories, each against a clock, each played start to
finish in at most 4 to 5 minutes by someone new to it. **Frost Morning**
(DAWN IN 02:30): one flight before dawn, the meeting, the launch. **Red Dust**
(STORM IN 03:45): a rescue on Mars in an invented 2042. **Round Before Tea**
(TEA IN 03:30): the tutorial, your first flight taught over the radio, about
three minutes; the menu offers it as kit 0 (`config.TUTORIAL`). The plan, the beats
and the line we hold are in [docs/STORY.md](../../../docs/STORY.md). Read that
first. The clock lengths are `tuning.CLOCK_S`; if they change, search the
scripts for what is said aloud (below, "Numbers said aloud").

**The clock runs only in flight.** While people talk (a story scene, the
moment after a flight ends) it holds, and its decal shows the time left;
the scene's seconds still count into the run's time on the story card
(`StoryState.pass_time`). So a player can read at their own pace without
losing flying time, and a scene can say its clock exactly ("Dawn in two and
a half minutes"). The clocks were shortened when this changed (2026-11-28,
docs/DECISIONS.md entry 48) so as much is left at the end as before.

## Checking a script

```bash
.venv/bin/python tools/story_lint.py                                             # every script
.venv/bin/python tools/story_lint.py game/content/story/scripts/red_dust.story   # just one
```

The lint prints one `file:line: message` per problem, or a one-line
all-clear, and exits 1 on problems. It is quick: run it after every edit. It
checks the format, the cast and moods, the commands and their ids, that every
entry and radio knot exists and every other knot is reached, the radio rules,
line lengths, that every key is a key word (`{key:ACTION}`, `lint_keys.py`,
"Keys in dialogue"), the words we never use, the meeting's rule (it plays every path),
the dedication's place, and each scene's reading time against its budget
(`tuning.BEAT_BUDGET_S`; the full list is at the top of `lint.py`).

Then play it: `pytest tests -q` covers the scripts too, and the story smoke
(`.venv/bin/python tools/story_smoke.py`) plays every story to every ending,
hidden, prints each run's length and ends with `STORY SMOKE OK`. A timed run
over five minutes fails it, and the tutorial's `tea_home` run over four.

## Files

| File | What it is |
|---|---|
| `scripts/frost_morning.story` | Story 1: the shop, the cold-soak radio, the meeting, the two launches, both endings, the credits |
| `scripts/red_dust.story` | Story 2: the call, the landing's radio, boarding, the climb's radio, both endings |
| `scripts/round_before_tea.story` | The tutorial: the morning, the two flights' radio (a line a step, a helper a stalled step), both endings |
| `stories/` | One module per story: its cast, beats, flights, objectives, radio triggers, endings |
| `script.py`, `runner.py` | Read a `.story` file; step through it (lines, menus, variables, commands) |
| `lint.py` | Everything that parses but is still wrong (what `tools/story_lint.py` runs) |
| `lint_meeting.py`, `lint_keys.py`, `paths.py` | The lint's parts: every meeting path played; every key a key word; every way through a scene, what it shows and how long it reads (`line_cost` measures a line with the keyboard's words) |
| `model.py`, `flow.py`, `records.py` | A story's shape (`Story`, `Beat`, `MeetingRule`, `FaceRule`); how a run moves from beat to beat; endings reached and best times |
| `quests.py`, `clock.py` | The flights' objectives and triggers; the story clock |
| `steps.py` | The teaching steps' rules (lean, steering, engine off, cut, warp, map, deorbit, ease), when a step's key is due and what its call-out says until then, the `adrift` rule, and `check_quest` |
| `evidence.py`, `state.py` | Frost Morning's evidence and chart; story progress and saves |
| `cast.py`, `text.py`, `tuning.py` | Portraits and voices; every short label; every number |

Everything a player reads in story mode lives in this folder: dialogue in
`scripts/`, short labels in `text.py`. That is the one exception to "all text
goes in `game/content/strings.py`" ([DECISIONS.md](../../../docs/DECISIONS.md), entry 35).

Three pieces of story data a writer may meet outside the scripts:

- **`Beat.out_knot`** (`model.py`): where a scene goes at its next menu
  when the clock is out. Frost Morning's meeting uses it (`kettle_boils`).
  A scene no longer spends the clock, so only a clock that ran out before
  the scene began makes the jump; the meeting follows the cold soak, whose
  own clock-out goes to `too_late`, so in play the meeting never takes it.
- **`Flight.fuel`** (`quests.py`): every tank's fill at the start of a
  flight and on each retry (`None`: the mission rocket's own fill). Red
  Dust's climb uses `tuning.CLIMB_FUEL` (0.7); the cold soak's 10 % is the
  mission rocket's own (`game/sim/missions.py`).
- **`text.QUEST_FAIL_HINTS`**: a quest's own hint-card line for a failure
  reason, where the general one in `text.FAIL_HINTS` would be wrong (Red
  Dust has no canister, so its `part_lost` lines talk about the engine). A
  key `"<reason>:<objective>"` is the line when that objective was the step
  in hand (the director looks it up first): Round Before Tea's climb words a
  crash differently on the lean and on the X.
- **`Flight.warp_spends_clock`** (`quests.py`): `False` counts the story
  clock in real seconds during that flight, so faster time does not spend
  it. Round Before Tea's flights use it: its lesson in faster time must not
  burn the tea.

The teaching steps (Round Before Tea's objectives) take three more
`Objective` fields: `angle` (a `lean` step's degrees off straight up),
`sas` (the steering help mode a `steering` step wants; with PROGRADE or
RETRO it ticks once the nose has come round, within `STEER_ALIGN_DEG`) and
`callout` (a `text.CALLOUTS` key, or `steps.LANDING_CALLOUT` for a landing
step: the step's own key plate, shown while it is in hand, instead of the
one picked by kind). One rule for those plates: **a key on a plate means
press it now.** Until the key is due (`steps.key_due`: the X waits for HIGH
240, the Z for the top, the W for 40 m; the T is done once the mode is set
and the nose is turning; the C once the chute is armed) the plate has no
key and says what it waits for (`text.CALLOUT_WAITS`, for example "Wait for
HIGH 240", "Coast to the top", "Nose coming round"). A key at work (Z at
full power for a burn, A or D held, W opening the throttle) is drawn
pressed. A trigger on `"stalled:<id>"` plays its radio knot once that step
has had its key due, and not pressed, for `delay` real seconds (the helper
line): so it never nags while the nose comes round or the chute waits for
the air. A flight whose `fail_on` names `"adrift"` fails when the rocket
leaves the world or is in orbit with a dry tank, so nobody drifts until the
clock runs out. The kinds and moments are listed at the top of `quests.py`;
`steps.check_quest` says what is wrong with a quest.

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
GAUGE: Dawn in two and a half minutes. The nought is important to me.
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
| `@if clock_out -> knot` | `clock_out` is the game's own name: 1 once the story clock has run out (after an `@spend`, say). It works in any condition, a beat's `branch` too; a script never sets it |
| `# text` | A comment |
| `{key:ACTION}` | Inside a line or a choice: a **key word**, the key or button for that action on the device in use (below, "Keys in dialogue") |

Every knot ends with a jump or a menu, and a menu ends its knot. A condition
is terms joined by `and`: `var`, `not var`, or `var >= 2` (also `<=`, `>`,
`<`, `==`, `!=`).

**Game commands:**

| Command | Does |
|---|---|
| `@backdrop PLACE TIME` | Frost Morning: `pad`, `shop` (the Long Lantern on the pad, close), `records`, `meeting`, `test_pad` (the Sample Kettle, the cold-soak rig). Red Dust: `base`, `orbit`. Round Before Tea: `pad`, `shop`. TIME is `night`, `dawn`, `day` or `afternoon` |
| `@title Some words` | A big title card (about 2 s) |
| `@wait 2` | A pause, more than 0 and at most 10 seconds. It counts as reading time (the clock holds) |
| `@spend 30` | Story time passing while people talk: takes that many seconds off the story clock at once, more than 0 and at most 120 (`tuning.SPEND_MAX_S`). It is not reading time (the run's time on the card does not count it). The clock decal shows the drop. If it runs the clock out, the scene still plays its knot (turn it with `@if clock_out -> knot`), then the beat's `on_out` follows. Nothing once the clock has stopped. Not in radio knots |
| `@evidence add ID` | Frost Morning only: records the item and sets `ev_ID` to 1 |
| `@show ID` | Puts an evidence item on screen |
| `@demo NAME` | A small animation. Frost Morning: `seal_squeeze`, `seal_cup` (shows the stiff seal), `seal_stiff`. Red Dust: `boarding` |
| `@demo off` | Any story: puts the evidence board away, the diagram and whatever was on the table, until the next `@show`, `@demo` or `@evidence`. Frost Morning closes the seal diagram with it before Gauge's weather |
| `@ending NAME` | Records the ending: `held`, `pulled_away`; `rescued`, `snug`; `home`, `tea` |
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

The clock holds while a scene is read, but the five minutes count every
word: the story card's run time counts the reading too. The lint estimates a scene's reading time (1 s a line, plus the text at
20 characters a second, plus 3 s a menu, 2 s a title, 3 s a demo, 2 s a shown
item) and compares the longest path with the beat's budget in
`tuning.BEAT_BUDGET_S`: shop 40 s, meeting 60, call 30, morning 25, boarding
15, the short scenes 15, endings and credits 20.

- A scene is at most about 8 spoken lines. A radio line is under about 60
  characters and helps you fly: when to cut the engine, when to open the
  chute, how far to the base, how long until the storm. The lint stops a
  radio line at 72 (`tuning.RADIO_LINE_MAX_CHARS`), measured with the
  keyboard's words. A pad's words can be longer ("Triangle" for Z, "D-pad
  down" for C), so `tests/test_story_round_before_tea.py` measures each
  tutorial radio line with all three devices' words: keep a line that names
  keys well inside the limit.
- One choice that matters per scene, or none.
- Say the time out loud once a scene ("Dawn in two and a half minutes",
  "You've got under four", "When the kettle boils, I decide"). A scene holds
  the clock, so it may say the decal's exact value; a radio line in flight
  says "under" ("Under a minute to dawn"): the clock runs while it plays, the
  warning radio can play a few seconds late, and the decal shows the exact
  number.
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
| `shop` | 1. The Long Lantern (on screen first), her crew (Votive, Ember and Moss) and her job (to wake Europa); how a booster's joints and rubber seals work, and what a slow seal does; DAWN IN 02:30 is set (it runs in the cold soak). `@demo off` puts the seal diagram away before Gauge's weather; `@backdrop test_pad night` cuts to the Sample Kettle when Tallow brings out the joint test (ten per cent fuel, the air ends at 140 metres, three seconds of cold soak) |
| `meeting` | 3. The case. Leaves `held` at 1 (the launch waits) or 0 (it goes at dawn) |
| `too_late` | Instead of the meeting, when dawn comes first. `launched` follows it |
| `held` | 4a. The afternoon pad, before the afternoon launch |
| `launched` | 4b. The dawn pad, before the dawn launch (after the meeting or `too_late`) |
| `ending_held`, `ending_pulled_away` | 5. The endings; each records its own `@ending` |
| `credits` | The dedication alone (no thanks for playing before it) |

**The cold soak** is the Cold Booster Joint Test, taught like Round Before
Tea's flights (`stories/frost_morning.py`): five boxes, each with its own
call-out. Space lifts the Sample Kettle off; up past the air (140 m) and the
cold soak (`tuning.SOAK_S`, 3 s in all above the air: the `soak` kind) have
no key, so their plates only say what they wait for ("Up past 140 m",
"Soaking in the cold"); then C, and land within 200 m of the pad under
6 m/s. The radio lines are timed to the straight-up flight: each has said
its piece before the next box ticks (a ticked box cuts the radio), and the
pressure pulse ends before the canopy opens (`tests/test_story_director.py`
checks).

**Radio knots** start with `radio_` and play in the flight strip while the
pilot flies: the cold soak plays `radio_light_stall` (Space not pressed after
`STALL_S`), `radio_liftoff`, `radio_above_air`, `radio_pressure_pulse` (the
soak is done: Gauge pulses the joint and hot gas gets past the seal),
`radio_chute_stall` (C not pressed `SOAK_CHUTE_STALL_S` after the soak),
`radio_chute_open` (the canister's), `radio_landed_ok`, `radio_landed_far`,
`radio_too_fast`, `radio_crashed`, `radio_dawn_warning`; the afternoon launch,
which the player watches (the crew's autopilot flies it, so its lines describe
and never instruct), `radio_liftoff_held`, `radio_orbit_held`; the dawn launch
`radio_liftoff_dawn`, `radio_seal_leak`, `radio_abort_fired`,
`radio_abort_chute` (the crew pod under its canopy: urgent, nothing left to
press), `radio_pod_down`, `radio_abort_missed` (which jumps to
`radio_abort_hint` after two misses). Radio knots only speak, `@set`, `@add`,
`@if`, and jump to radio knots or `END`. The abort window is about three
seconds, so `radio_seal_leak` is one short line.

**Evidence.** `stiff_seal` ("the scorched test seal", out of the joint that
flew) is earned in flight: the game adds it when the test joint comes home
safely; the script never does. The meeting adds
`chart_damaged` (Sconce's) and `chart_all` (Gauge's).

**The meeting** keeps its score in `heard`; its table is the comment at the top
of the knot. Sconce opens it himself with the chart of only the damaged flights
(`MeetingRule.opener`: flight 4, scorched at plus 24, "so it's not the cold"),
before any choice and for no score. The player answers, in any order, with the
seal in meltwater (only when the joint test came home), Gauge's chart of every
flight (it answers the warm dot) and Tallow. Sconce decides as soon as the seal
and the full chart are both shown; if Tallow has not spoken yet, he speaks up on
his own first, so "it worked last time" is heard on every path that holds the
launch (`MeetingRule.must_hear`). Without the seal there is nothing more to show
once the chart and Tallow are heard: the kettle boils, and Sconce says what he
was missing (the joint test, which is the hint for next time). The meeting
beat's `out_knot` is `kettle_boils` (`Beat.out_knot`,
`stories/frost_morning.py`): with the clock out the scene goes there at its
next choice and Sconce decides with what has been shown. Since the clock holds
in scenes (2026-11-28) dawn cannot come mid-meeting in play, so the jump only
happens for a clock already out. The game makes that jump itself (`Runner.goto(knot)`);
the script needs no line for it, and the lint checks that an `out_knot` is
part of its scene. The lint plays every path and checks that `held` ends 1 only on
a path that showed both and heard Tallow, that it can end 1 whenever the seal was
earned, that the opener is on the table before the first choice and that it never
raises the score. What Sconce says must match what the score does. The meeting
resets every variable it uses when it starts; `shop` resets `held`, `launched`
resets `abort_misses`.

**The dedication** in `credits` is the only place the real event is named. It
sits directly under `# DEDICATION: wording approved by a person (2026-11-29);
never change without a person`, as one block with no blank line inside it,
which is exactly what the lint exempts. A person approved its wording on
2026-11-29; never alter it without a person.

**Numbers said aloud** must agree with `tuning.py` and `evidence.py`: DAWN IN
02:30 (`CLOCK_S`, held in the shop), so Gauge's "Dawn in two and a half minutes" in `shop`; "Under a
minute to dawn" (`CLOCK_WARN_S`, 60 s); the Sample Kettle's ten per cent fuel,
the air's top at 140 metres and three seconds of cold soak (`SOAK_S`) in
`shop` (`tests/test_story_stories.py` checks); home under 6 m/s; minus 4 at dawn,
plus 13 in the afternoon; three seconds to fire the tower (`ABORT_WINDOW_S`), a
10 second rewind; twelve flights, every one under plus 19 damaged, the warm
damaged one at plus 24. If one changes there, search the script.

## Knot conventions: Red Dust

**Entry knots:** `call` (STORM IN 03:45 is set; it runs while the lander flies), `boarding` (after the
landing), `ending_rescued` (back in orbit before the storm), `ending_snug` (the
storm came first, at any point). Each ending records its own `@ending`.

**The landing, as the lines teach it.** The descent starts with the steering
help already on retrograde (`story_director.START_STEERING`), so the lines
say only when to burn and when to stop, and point at what the overlay draws
(`Overlay._landing_guide` in `game/scenes/story_overlay.py`): a purple
beacon on the base, the landing zone, the touchdown mark (a cross where the
predicted path meets the ground, in a purple diamond once within 100 m of
the base) and a dashed purple line, the way down from orbit. The `call`
ends on the plan: "When the base is just ahead, Z for full power", "The
purple line shows the way down. X when the touchdown mark reaches the base"
(with the keyboard's words). Flown in the pure sim: full power with the base
10 to 30 degrees ahead (200 to 600 m on the base's plate), X the moment the
mark reaches the base, then C and W, comes down within about 60 m of it.
Much earlier lands short (a hop over); much later cannot stop in time. If a
line about the landing changes, keep it pointing at what is drawn.

**Radio knots.** The landing: `radio_deorbit` (the low point first dips into
the air, so the burn is under way: keep burning, X when the touchdown mark
reaches the base, then C; the air is only 90 metres deep), `radio_chute_open`
(the thin air's chute needs the engine: W to brake on it), `radio_near_base`,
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
sets `took_rock`, which both endings read: when it is 1, `ending_rescued`
jumps to `rescued_rock` ("And Four Minutes. The first rock ever rescued from
Mars.") and `ending_snug` to `snug_rock` ("Four Minutes came in out of the
dust too. Snug as a rock."). `call` resets it. Bringing the rock adds 5 kg
(`tuning.ROCK_MASS_KG`) to the three crew's 240 kg on the climb, set by the
director (`CREW_BOARDING` and `EXTRA_CARGO_KG` in
`game/scenes/story_director.py`). The
boarding scene ends on Rhee's "Three aboard, and your tanks topped up from
ours. Go.", which matches the climb's start: the director refits the landed
lander with the tanks at `tuning.CLIMB_FUEL` (0.7), the engine off and the
steering help on hold, however the landing went.

**Numbers said aloud** must agree with `tuning.py`: STORM IN 03:45
(`CLOCK_S`, held in the call), so the narrator's "under four minutes" in `call`, and Rhee's
"You've got under four"; "Under a minute to the storm"
(`CLOCK_WARN_S`, 60 s); land within 100 m of the base under 5 m/s; Mars's
air "only 90 metres" deep (`atmo_height` in `RED_DUST`,
`game/sim/system_gen.py`). Pip's rock,
Four Minutes, is named after Rhee's line. Earth's twenty-minute delay and the
six-month journey are story facts.

## Knot conventions: Round Before Tea

The tutorial, and a gentle prequel to Frost Morning: Earth, the booster shop,
Tallow and Gauge (the same jars and voices), some while before the Long
Lantern flies. Both endings are kind; nobody is told off.

**Entry knots:** `morning` (TEA IN 03:30 is set; it runs while the rocket flies; Tallow says what 140
is, "Earth's air ends at 140 metres. Above it, nothing slows you."; one small choice that only
changes a line), `ending_home` (down before the tea is poured),
`ending_tea` (the tea came first, at any point: Tallow calls you in). Each
ending records its own `@ending` (`home`, `tea`). There is no scene between
the flights: the home flight's `radio_home` is the handover.

**The flights are the lesson**, one key a step, each step with its own
call-out (`stories/round_before_tea.py`): up (`first_up`): Space, A or D
until the lean ticks, X once HIGH passes 240 m, T to PROGRADE, the full stop
(faster time, which stops itself near the top), Z into orbit. Home
(`first_home`): T to RETRO (the box ticks once the nose has come round), Z
until the line dips, X, C (the steering help goes to HOLD by itself when the
canopy opens, so a touch of throttle cannot flip her), W below 40 m until
the box ticks at 20 % throttle (the chute alone comes down a little too hard
for the legs), and land. Every radio line plays at the moment its step needs
it and names that key; a `radio_*_stall` knot is the one helper line for a
step whose key was due and not pressed. A radio line never only reads out
the call-out: it says when, or why ("Keep it burning. X when HIGH passes 240,
well above the air", "Below 40 metres, W until the box ticks. Then let go").
`radio_crashed`, `radio_landed_back` and `radio_too_fast` offer R; the hint
card is worded for the step in hand.

**Radio knots**, in the order a pilot meets them (`radio_knots` and the
triggers in `stories/round_before_tea.py`):

| Flight | Knot | Plays |
|---|---|---|
| up | `radio_light_stall` | Space not pressed after `STALL_S` (13 s) |
| up | `radio_liftoff` | the liftoff: hold A or D until the box ticks |
| up | `radio_lean_stall` | the lean not begun after `TEA_LEAN_STALL_S` (4 s: straight up for long leaves Earth) |
| up | `radio_leaning` | the lean ticks: keep burning, X when HIGH passes 240, well above the air |
| up | `radio_off_stall` | HIGH past 240 and still burning after `TEA_OFF_STALL_S` (1.5 s: the high point runs away fast) |
| up | `radio_coasting_up` | the engine is off: T until PROGRADE |
| up | `radio_prograde_stall` | T not pressed to PROGRADE after `TEA_QUICK_STALL_S` (3 s) |
| up | `radio_prograde` | the nose is round to PROGRADE: the full stop speeds up time |
| up | `radio_warp_stall` | time not sped up after 3 s |
| up | `radio_warp` | time sped up: it slows itself near the top, then Z until LOW passes 140 |
| up | `radio_orbit_stall` | at the top and no Z after 3 s |
| up | `radio_orbit` | in orbit (one line: the flight moves on 2.5 s later) |
| up | `radio_landed_back` | came back down (`off_target`, a failure): R |
| home | `radio_home` | the flight's first frame: the handover, T until RETRO |
| home | `radio_retro_stall` | T not pressed to RETRO after `TEA_HOME_STALL_S` (8 s) |
| home | `radio_retro` | the nose is round to RETRO: Z, until the line dips |
| home | `radio_burn_stall` | no Z after 8 s |
| home | `radio_burn` | the line dips: X |
| home | `radio_cut_stall` | still burning 3 s after the dip |
| home | `radio_coasting_down` | the engine is off: C |
| home | `radio_chute_stall` | C not pressed after `TEA_CHUTE_STALL_S` (6 s; never once it is armed) |
| home | `radio_chute_open` | the canopy opens (Tallow), then below 40 m, W until the box ticks (Gauge) |
| home | `radio_ease_stall` | below 40 m and no W after `TEA_EASE_STALL_S` (2 s) |
| home | `radio_eased` | the throttle at 20 %: let go of W, under six metres a second |
| home | `radio_down` | landed gently |
| home | `radio_too_fast` | landed too hard (a failure): W below 40 metres next time, R |
| either | `radio_crashed` | a crash: R strikes a match |
| either | `radio_tea_warning` | `CLOCK_WARN_S` (60 s) left |
| either | `radio_tea_poured` | the clock is out; the flight ends and `ending_tea` follows |

A stall knot plays once per attempt, once its step has had its key due and
not pressed for `delay` real seconds (`Trigger("stalled:<id>", ..., delay=...)`,
`steps.key_due`). The other knots in
the script, `crash` and `ready`, are the morning's own: the choice "What if I
crash?" goes through `crash` to `ready`.

**Numbers said aloud** must agree with `tuning.py` and the sim: TEA IN 03:30
(`CLOCK_S`, held in the morning), so Gauge's "Tea in three and a half minutes" in `morning`; "Under a
minute till the tea is poured" (`CLOCK_WARN_S`, 60 s); "Earth's air ends at
140 metres" in `morning` (`atmo_height` in `SYSTEM`, `game/sim/system_gen.py`);
X when HIGH passes 240, "well above the air" (`TEA_HIGH_POINT_M`: Earth's air
top, 140 m, plus `HIGH_POINT_CLEAR_M`); the low point above 140 metres is an
orbit; W below 40 metres (`EASE_ALT_M`) until the box ticks at 20 %
(`EASE_THROTTLE`); land under six metres a second (`TEA_MAX_TOUCHDOWN`).
`tests/test_story_round_before_tea.py` checks them, every key a line names,
that no line says Tarn (the old name of the home world), and that every
radio line fits with every device's words.

## Keys in dialogue

**A key is always a key word**, `{key:ACTION}`, never a bare letter: the game
says the player's own key or button, so one line reads "C for the chute" on
the keyboard, "D-pad down for the chute" on a PlayStation or Xbox pad, and
follows a key the player has changed. ACTION is an action id from
`game/input/actions.py` (the keys of each are in `game/input/defaults.py`),
or `esc` for the Esc key (Options or Menu on a pad):

```
TALLOW: {key:stage} lights the engine. Whenever you're ready.
GAUGE: {key:warp_faster}, for faster time. {key:warp_slower} slows it.
RHEE: Too far to walk in a storm. Hop over, or {key:restart} to try again.
```

They say "Space lights the engine", "The full stop key, for faster time. The
comma key slows it." (a key word that opens a sentence gets a capital) and
"Hop over, or R to try again." On a pad: "Cross lights the engine", "R1, for
faster time. L1 slows it.", and, because a pad has no button for `restart`,
"R on the keyboard". How each key is said is a word in `strings.KEY_WORDS`
(keys) and `strings.PAD_WORDS` (each pad's buttons), never in the script.
A line picks its words when it starts typing, so it never changes length on
screen. The lint fails on an unknown action, on a brace that is not a key
word, and on a key named bare: "Space", the full stop or comma key, or a lone
capital letter ("C for the chute", "R to fly again"; "A" and "I" are words,
so a lone A counts only before "to" or "is"). Line lengths and reading times
are measured with the keyboard's words (`paths.line_cost`).

Which action: in flight, `stage` lights the engine or lets a stage go,
`full_throttle` is full power and `cut_engine` cuts the engine,
`throttle_up` and `throttle_down` the throttle, `sas` cycles the steering
help, `parachute` opens the parachute (or readies it to open itself on the
way down), `escape_tower` fires the escape tower, `warp_faster` and
`warp_slower` the time, `steer_left` and `steer_right` lean. Flying again
after a failure is the hint card's `story_retry` (R, or Cross / A), which is
what a radio line says once the flight has failed (a crash, and in Frost
Morning and the tutorial a landing that missed or came down too hard); while
the flight goes on (Red Dust's landing too far away, or too hard) it is the
flight's own `restart` (R). The story flights show the key for the step in
hand as a call-out, so a line names a key only when it says when to press it
("{key:escape_tower}, now", "{key:parachute} sooner next time",
"{key:cut_engine} when the touchdown mark reaches the base").
Red Dust's descent starts with the steering help already on retrograde, so
`call` says only when to burn and when to stop ("When the base is just
ahead, {key:full_throttle} for full power", "{key:cut_engine} when the
touchdown mark reaches the base"); the climb starts on hold. A binding that changes needs no edit here: the key words follow
it. (The lines that name keys today: `stage` and `parachute` in the
cold-soak radio's helpers, `story_retry` in its landing and crash lines;
`escape_tower` in `launched`, it and `parachute` in the dawn radio;
`full_throttle` and `cut_engine` in Red Dust's `call`, `cut_engine`,
`parachute` and `throttle_up` in its descent radio,
`restart` in its landing lines and `story_retry` in its crash line; in Round
Before Tea nearly every radio line, and `story_retry` in `crash`. The hint
cards' words in `text.py` and the objective "Below 40 m: {{key:throttle_up}}
to 20%", doubled there because `text.OBJECTIVES` are str.format templates,
use key words too.) The tutorial also names the steering modes as the HUD
shows them, PROGRADE and RETRO: `sas` steps HOLD, PROGRADE, RETRO, UP, OFF,
so from HOLD it is one press to PROGRADE and two to RETRO.
Use
the game's own words for what is on screen: "the line" (the trajectory), "the
high point", "the low point", "prograde", "retrograde".

## The line we hold

**Frost Morning** (from [docs/STORY.md](../../../docs/STORY.md)):

- No real people, places, mission names, dates, agencies or vehicles anywhere
  but the dedication in `credits` (under `# DEDICATION`). The lint knows a list of them (`BANNED_TERMS`).
- The worlds may be named: the lantern-folk live on Earth, and the Long
  Lantern flies to wake Europa (the person's decision, 2026-11-28; the lint's
  `ALLOWED_WORLDS`, which no banned term may match).
- The dedication in `credits` is never reworded without a person, and stays
  the only mention of the real event.
- Nobody dies. The worst thing is a lost rocket and a puff of smoke. A missed
  abort is a retry, never a loss.
- No villain. The antagonist is pressure: the schedule, a whole planet
  watching, "it worked last time". Sconce is a good person carrying a heavy
  load, and the script never mocks anyone.
- Flames have no faces and no hands: no eyes, smiles, nods, frowns, fingers or
  shrugs, in any line. Feeling shows in the flame: it sinks, leans, gutters,
  brightens.

**Red Dust:**

- Mars is real, and so are its two moons (the map names them); everything
  else is invented: the base, the crew, the year, the lander. No real
  missions, agencies, companies, people or named places on Mars. The script
  has no reason to name the moons.
- The crew wear helmets with tinted visors, so narration never describes a
  face. Show feeling in the body and the helmet: a hop, a tilt, a wave.
- Nobody gets hurt. A crash is a puff of dust; the storm means a week
  indoors, not a disaster.

**Round Before Tea:**

- Everything is invented: Frost Morning's world on an ordinary day, some
  while before the Long Lantern flies. It names nothing real and carries no
  dedication; the lint's list of real names applies to it as to the others.
- Frost Morning's faces rule holds in every line, spoken or narrated (its
  `FaceRule` has `narration_only=False`): show feeling in the flame.
- Nobody is hurt and nobody is told off. A crash is a puff of smoke and R;
  running out of time means a cup of tea and "we'll finish after".

**All three:** no AI-sounding filler ("tapestry", "testament", "delve", "journey",
"not just X but Y"), no rhetorical lists of three, no dashes as pauses.

## Voice guide: Frost Morning

Warm, gentle, a little funny. Worry is allowed, grimness is not. Nobody is
sarcastic at anyone's expense.

**YOU, the apprentice.** The newest hand in the booster shop, and the player.
Earnest and a bit brave. Speaks rarely and briefly: the choices do most of the
talking. Asks what the player would ask.

> And in the cold?
>
> So Flight 4 is the odd one out. And dawn is colder than all twelve.

**TALLOW, the seal engineer.** Old, slow and steady; your mentor. He has
warned before and been told he worries too much, and half agrees. The bigger
the trouble, the smaller the sentence. Practical words: seal, joint, press,
spring back, kettle. Never says "disaster", never "I told you so".

> That one flew, and hot gas got past it. A slow seal is a late seal.
>
> It worked last time. That's what worries me.

**SCONCE, the launch director.** Tall, polished, kind, formal, tired; carries
a planet's hopes. Wants to say yes and needs a reason that holds up in front of
everyone. Under stress the sentences get shorter. When the case is weak, says
exactly what is missing; when wrong, says so.

> Give me a reason to wait that I can say out loud.
>
> They'll be disappointed. Disappointed and safe. I can live with that.

**VOTIVE, the captain.** Commands the Long Lantern (crew: Votive, Ember and
Moss). Calm blue-white flame. Radio-plain: what is happening, then what is
needed. Warmth shows in one dry line.

> All three aboard. You'll have three seconds, apprentice.
>
> The Long Lantern is gone. None of us is. That's the right way round.

**GAUGE, the weather keeper.** Thin jar with a thermometer down the side.
Loves exact numbers and says them precisely. Cheerful and fussy, never smug.
The precision is the joke and also the help: the number Gauge reads is the one
the player needs.

> Dawn in two and a half minutes, at minus four point nought. The nought is important to me.
>
> Under six metres a second, please.

**NARRATOR.** Present tense, plain and short. Where we are and what the flames
do. No opinions, no jokes, no faces.

> You squeeze the scorched test seal and drop it in meltwater. It stays squashed.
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

> Mars, 2042. Your lander took six months to get here. The storm on the ridge will take under four minutes.
>
> The storm gets there first. For a week the world outside is orange and dark.

## Voice guide: Round Before Tea

Frost Morning's people on an easy day, so the same voices with the worry
taken out, and Frost Morning's line held (no faces, no hands, no real
names). Patient and warm. The radio is a teacher at your shoulder: one short
line at the moment it matters, naming the key and when. (The lines below
show keys in the keyboard's words; in the script each is a key word, as
"Keys in dialogue" says.)

**TALLOW** teaches the way he talks: small sentences, practical words, never
an exclamation mark. A crash is "Puff of smoke. That's all right."

> Up she goes. Hold A or D until the box ticks.
>
> Earth's air ends at 140 metres. Above it, nothing slows you.

**GAUGE** gives the numbers the pilot needs, exactly, and is fussy about the
kettle.

> Keep it burning. X when HIGH passes 240, well above the air.
>
> Low point above 140 metres. Officially round.

**YOU** speak only in the morning's choice: short, the question a first
pilot would ask.

> I'm ready.
>
> What if I crash?

**NARRATOR** as in Frost Morning: present tense, short, what we can see. It
opens the morning and each ending, and never names a time.

> One ordinary morning on Earth. In the booster shop, the kettle goes on.
>
> The kettle clicks off. Tallow pours, and leaves one cup on the side.
