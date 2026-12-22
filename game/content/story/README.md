# game/content/story

Story mode: four short stories, each against a clock, each played start to
finish in at most 4 to 5 minutes by someone new to it, by any route.
**Frost Morning** (DAWN IN 02:30): a test flight or the records before dawn,
the meeting, the launch. **Red Dust** (STORM IN 03:45): a rescue on Mars in
an invented 2042. **Warm Ground** (ERUPTION IN 03:00): a rescue from a camp
on Io, beside a waking volcano, in an invented 2071. **Round Before Tea**
(TEA IN 03:30): the tutorial, your first flight taught over the radio, about
three minutes; the menu offers it as kit 0 (`config.TUTORIAL`). Three
endings lose a crew (Frost Morning's, Red Dust's and Warm Ground's lost
endings): never shown, told afterwards, their words approved by the person on
2026-11-30 (docs/DECISIONS.md entry 63). The plan, the beats
and the line we hold are in [docs/STORY.md](../../../docs/STORY.md). Read that
first. The clock lengths are `tuning.CLOCK_S`; if they change, search the
scripts for what is said aloud (below, "Numbers said aloud").

**The clock runs only in flight.** While people talk (a story scene, the
moment after a flight ends) it holds, and its decal shows the time left;
the scene's seconds still count into the run's time on the story card
(`StoryState.pass_time`). So a player can read at their own pace without
losing flying time, and a scene can say its clock exactly ("Dawn in two and
a half minutes"). The clocks were shortened when this changed (2026-11-28,
docs/DECISIONS.md entry 48) so as much is left at the end as before. It
holds too while a flight's hint card is up (`StoryDirector.update`,
DECISIONS entry 82): the pilot's hands are off, and the card's seconds count
only into the run's time.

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
every flight's steps and triggers (`steps.check_quest`, run on every quest),
the dedication's place, and each scene's reading time against its budget
(`tuning.BEAT_BUDGET_S`; the full list is at the top of `lint.py`).

Then play it: `pytest tests -q` covers the scripts too, and the story smoke
(`.venv/bin/python tools/story_smoke.py`) plays every story to every ending,
hidden, prints each run's length and ends with `STORY SMOKE OK`. Its runs
are one module per story in `tools/story_runs/` (`RUNS`, `CHOICES`,
`FLYING`; `tools/story_runs/__init__.py` says how to write one): a new route
or ending wants a run there, and `--only NAME` plays one. A timed run
over five minutes fails it, and the tutorial's `tea_home` run over four.

## Files

| File | What it is |
|---|---|
| `scripts/frost_morning.story` | Story 1: the shop (a word of luck to Ember or Moss, then the test or the records), the cold-soak radio, the records room, the meeting, the two launches, the three endings (one lost), the credits |
| `scripts/red_dust.story` | Story 2: the call, the landing's radio, the far scene (hop or walk), the hop's radio, the walk, boarding (the cargo, the rock), the climb's radio, four endings |
| `scripts/io_eruption.story` | Story 3, Warm Ground (Io): the call, the descent's radio, the camp (the data case, the way up), the climb's radio, four endings (one lost) |
| `scripts/round_before_tea.story` | The tutorial: the morning (Gauge's dare), the flights' radio (a line a step, a helper a stalled step; the dare's lap), the three endings |
| `stories/` | One module per story: its cast, beats, flights, objectives, radio triggers, endings |
| `script.py`, `runner.py` | Read a `.story` file; step through it (lines, menus, variables, commands) |
| `lint.py` | Everything that parses but is still wrong (what `tools/story_lint.py` runs) |
| `lint_meeting.py`, `lint_keys.py`, `lint_beats.py`, `paths.py` | The lint's parts: every meeting path played (alternatives included); every key a key word; the beats' new data (`on_fail` routes, `on_off_target`, `Start.where`, loadouts, crew and steering, laps, `lost_endings`, meeting items); every way through a scene, what it shows and how long it reads (`line_cost` measures a line with the keyboard's words) |
| `model.py`, `flow.py`, `records.py` | A story's shape (`Story`, `Beat`, `MeetingRule`, `FaceRule`); how a run moves from beat to beat (routes on failure: `flow.fail`, `flow.route`); endings reached and best times |
| `quests.py`, `clock.py` | The flights' objectives, triggers, starts (`Start(where="last")`) and loadouts (`Loadout`); the story clock (`@spend` spends it) |
| `passing.py` | The `passed` rule: a landing site gone by in orbit with the engine off (`SitePass`), and `ahead_m`, the metres along the ground to a site |
| `steps.py` | The teaching steps' rules (lean, steering, engine off, cut, warp, map, deorbit, ease, throttle, lap), when a step's key is due and what its call-out says until then, the `adrift` rule, and `check_quest` |
| `descent.py` | A descent from orbit taught on its landing plate (`tuning.DESCENTS`: Warm Ground's and Red Dust's): the burn's key at the burn point, X as the touchdown mark nears the place, the chute, then W, S and X near the ground, judged from where the fall is going |
| `evidence.py`, `state.py` | Frost Morning's evidence and chart; story progress and saves |
| `cast.py`, `text.py`, `tuning.py` | Portraits and voices; every short label; every number |

Everything a player reads in story mode lives in this folder: dialogue in
`scripts/`, short labels in `text.py`. That is the one exception to "all text
goes in `game/content/strings.py`" ([DECISIONS.md](../../../docs/DECISIONS.md), entry 35).

The pieces of story data a writer may meet outside the scripts:

- **`Beat.out_knot`** (`model.py`): where a scene goes at its next menu
  when the clock is out. Frost Morning's meeting uses it (`kettle_boils`).
  A scene spends the clock only with `@spend`, so only a clock that ran out
  before the scene began (or a spend in it) makes the jump; the meeting
  follows the cold soak or the records room, whose own clock-outs go to
  `too_late`, so in play the meeting never takes it.
- **`Flight.fuel`** (`quests.py`): every tank's fill at the start of a
  flight and on each retry (`None`: the mission rocket's own fill). Red
  Dust's climb uses `tuning.CLIMB_FUEL` (0.5; its spare tank, a `Flight.loadouts`
  choice, makes it 0.7); the cold soak's 10 % is the
  mission rocket's own (`game/sim/missions.py`).
- **`text.QUEST_FAIL_HINTS`**: a quest's own hint-card line for a failure
  reason, where the general one in `text.FAIL_HINTS` would be wrong (Red
  Dust has no canister, so its `part_lost` lines talk about the engine). A
  key `"<reason>:<objective>"` is the line when that objective was the step
  in hand (the director looks it up first): Round Before Tea's climb words a
  crash differently on the lean and on the X, and Warm Ground's climb words a
  landing back for each of its steps (`off_target:power` to `off_target:orbit`)
  and a tip at the top (`part_lost:orbit`). One key is not a reason:
  `"dry:<objective>"` is the card `game/scenes/story_climb.py` (`DRY_HINT`)
  shows in place of the reason's when a dry tank short of orbit ends the
  climb (Warm Ground's `dry:orbit`); the director never picks it by itself.
- **`Flight.warp_spends_clock`** (`quests.py`): `False` counts the story
  clock in real seconds during that flight, so faster time does not spend
  it. Round Before Tea's flights use it: its lesson in faster time must not
  burn the tea.
- **`Flight.max_throttle`** (`quests.py`): the most the pilot's keys open
  the throttle, 0 to 1 (`None`: all of it). W stops there, and Z and Space
  give that much; an autopilot, the crew's, is not capped
  (`game/scenes/flight_controls.py`, `throttle_cap`). Warm Ground's climb
  uses `tuning.IO_CLIMB_MAX_THROTTLE` (25 %).
- **`Flight.hand_over`** and **`Flight.hand_over_after`** (`quests.py`): the
  flight the crew fly instead, and after how many failed attempts at the
  beat (any reason) the hint card offers it, beside "Fly it again", on the
  card's `story_skip` key (G, or Square / X on a pad). The card's words are
  `text.HAND_OVER_LABELS[quest]`. The crew's flight flies the same rocket
  from the same start with `autopilot=True`, and its radio knots count as
  the quest's (`Quest.radio_knots`). `0` (the default) never offers it.
  Warm Ground's climb offers `CREW_CLIMB` after two ("Let Hale fly it");
  `game/scenes/story_climb.py` does the rest.

The teaching steps (Round Before Tea's objectives, and Warm Ground's climb)
take four more `Objective` fields: `angle` (a `lean` step's degrees off
straight up), `sas` (the steering help mode a `steering` step wants; with
PROGRADE or RETRO it ticks once the nose has come round, within
`STEER_ALIGN_DEG`), `throttle` (a `throttle` step's mark, 0 to 1: it ticks
once the throttle is at least that, as in Warm Ground's "W to 25%") and
`callout` (a `text.CALLOUTS` key, or `steps.LANDING_CALLOUT` for a landing
step: the step's own key plate, shown while it is in hand, instead of the
one picked by kind). One rule for those plates: **a key on a plate means
press it now.** Until the key is due (`steps.key_due`: the X waits for HIGH
240, the Z for the top, the W for 40 m; the T is done once the mode is set
and the nose is turning; the C once the chute is armed) the plate has no
key and says what it waits for (`text.CALLOUT_WAITS`, for example "Wait for
HIGH 240", "Coast to the top", "Nose coming round"). A small world can
have its own numbers for two of those waits: the HIGH the X waits for
(`tuning.ENGINE_OFF_HIGH_BY_WORLD`: Io's 40; a world not listed, Earth
among them, waits for the top of its air, or its hills, plus
`HIGH_POINT_CLEAR_M`) and how long before the top the burn there is due
(`tuning.TOP_KEY_BY_WORLD`; else `TOP_KEY_S`). A key at work (Z at full
power for a burn, A or D held, W opening the throttle) is drawn pressed;
a burn whose plate's key is W (`steps.THROTTLE_BURNS`: Warm Ground's "Burn
sideways") counts as pressed at any throttle while there is fuel left. A
call-out only in `text.CALLOUT_WAITS`, with no entry in `text.CALLOUTS`, is
a plate with no key at all ("Hale is flying", while the crew fly Warm
Ground's climb). A trigger on `"stalled:<id>"` plays its radio knot once that step
has had its key due, and not pressed, for `delay` real seconds (the helper
line): so it never nags while the nose comes round or the chute waits for
the air. A flight whose `fail_on` names `"adrift"` fails when the rocket
leaves the world or is in orbit with a dry tank, so nobody drifts until the
clock runs out. One whose `fail_on` names `"passed"` fails when the lander,
still in orbit (its low point clear of the ground and the air) with the
engine off, goes a `land_near` step's radius past the site it was coming up
to (`passing.py`); the hint card then flies the run-in again by itself once
it has been read (`story_director.AUTO_RETRY_READ_S`, as for Frost Morning's
missed abort),
so a burn missed altogether costs a run-in, about 40 s of clock, never a
lap in silence (DECISIONS entry 83). A trigger with `airborne=True` plays
only in the air, `airborne=False` only on the ground (touching it or at
rest). A trigger with `after_moment` plays only once that moment has come
earlier in the flight (`quests.AFTER_MOMENTS`, or `event:`, `objective:` or
`missed:` with its argument); until then it is skipped and not used up. The
tracker watches for that moment even when nothing else does (`adrift` and
`passed` are looked for only when something listens). A trigger with
`chute` plays only while `World.chute_state()` is that word
(`quests.CHUTE_STATES`; `"packed"`: a chute still to arm, as the descent's
C plate reads it), and is likewise skipped and not used up: Red Dust's
"Then C for the chute" is not said to a pilot who armed the chute before
the engine went off, whose plate shows no C (DECISIONS entry 81). The word
goes with the line (`StoryEvent.chute`) and is checked again as each line
comes up: a line kept waiting behind another is left out if the chute has
changed meanwhile, and the line it cut short keeps its time (`RadioLine.still`
in `game/scenes/story_director.py`).
A trigger on a clock moment is dropped once a later moment has been
announced, so a clock that jumps to 00:00 says only `out`. The kinds and
moments are listed at the top of `quests.py`;
`steps.check_quest` says what is wrong with a quest, and the lint runs it on
every quest (`lint_beats.py`).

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
| `@backdrop PLACE TIME` | Frost Morning: `pad`, `shop` (the Long Lantern on the pad, close), `records`, `meeting`, `test_pad` (the Sample Kettle, the cold-soak rig). Red Dust: `base` (at `dawn`, the lost ending's, empty), `far` (the lander alone past the ridge), `orbit`. Round Before Tea: `pad`, `shop`. Warm Ground: `camp` (the lander at Saffron Camp, the domes beside it, and Marmalade next door, who follows the story clock), `io_orbit` (round Io; at `night` the orbit is empty), `marmalade` (Marmalade erupting, seen from orbit: her gold fountain dome, the lander hanging beside it). TIME is `night`, `dawn`, `day` or `afternoon` |
| `@title Some words` | A big title card (about 2 s) |
| `@wait 2` | A pause, more than 0 and at most 10 seconds. It counts as reading time (the clock holds) |
| `@spend 30` | Story time passing while people talk: takes that many seconds off the story clock at once, more than 0 and at most 120 (`tuning.SPEND_MAX_S`). It is not reading time (the run's time on the card does not count it). The clock decal shows the drop. If it runs the clock out, the scene still plays its knot (turn it with `@if clock_out -> knot`), then the beat's `on_out` follows. Nothing once the clock has stopped. Not in radio knots |
| `@evidence add ID` | Frost Morning only: records the item and sets `ev_ID` to 1 |
| `@show ID` | Puts an evidence item on screen |
| `@demo NAME` | A small animation. Frost Morning: `seal_squeeze`, `seal_cup` (shows the stiff seal), `seal_stiff`. Red Dust and Warm Ground: `boarding` |
| `@demo off` | Any story: puts the evidence board away, the diagram and whatever was on the table, until the next `@show`, `@demo` or `@evidence`. Frost Morning closes the seal diagram with it before Gauge's weather |
| `@ending NAME` | Records the ending: `held`, `pulled_away`, `lost`; `rescued`, `apart`, `snug`, `silence`; `twice`, `home`, `tea`; `lifted_data`, `lifted`, `sheltered`, `ash` |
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
30 (two menus: Red Dust's cargo and rock), the short scenes 15 to 20, endings and credits 20.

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
| `shop` | 1. The Long Lantern (on screen first), her crew (Votive, Ember and Moss) and her job (to wake Europa); how a booster's joints and rubber seals work, and what a slow seal does; DAWN IN 02:30 is set (it runs in the cold soak). `@demo off` puts the seal diagram away before Gauge's weather. Then one word of luck, to Ember or to Moss (`luck_ember`, `luck_moss`: `crew_friend` 1 or 2), and the fork (`fork`, "Dawn won't wait for both"): `fly_test` cuts to the Sample Kettle (`@backdrop test_pad night`: ten per cent fuel, the air ends at 140 metres, three seconds of cold soak), `search` sets `searched` and the shop beat's `branch` goes to `records` |
| `records` | 2b. Instead of the joint test: the records room, where Tallow's memo from last winter is found (`@evidence add memo`, `@show memo`), initialled by Sconce. Nothing is flown, so the search spends the dawn clock itself (`@spend 30`, about what the test costs a new pilot); `@if clock_out -> END` stops the knot with no memo if that runs it out, and the beat's `on_out` goes to `too_late` |
| `meeting` | 3. The case. Leaves `held` at 1 (the launch waits) or 0 (it goes at dawn) |
| `too_late` | Instead of the meeting, when dawn comes first. `launched` follows it |
| `held` | 4a. The afternoon pad, before the afternoon launch |
| `launched` | 4b. The dawn pad, before the dawn launch (after the meeting or `too_late`) |
| `ending_held`, `ending_pulled_away`, `ending_lost` | 5. The endings; each records its own `@ending` (`held`, `pulled_away`, `lost`), and each has a line about the crew member the player wished luck. `ending_lost` follows the dawn launch's second missed abort (`Beat.on_fail`): the crew is lost, told afterwards (below, "The lost ending") |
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
press), `radio_pod_down`, `radio_abort_missed` (the first miss: back ten
seconds, and Tallow says plainly there won't be another chance; the second
miss is the dawn launch's route to `ending_lost`, so the game clears its lines
and cuts away, though its `@add abort_misses 1` still counts). Radio knots only speak, `@set`, `@add`,
`@if`, and jump to radio knots or `END`. The abort window is about three
seconds, so `radio_seal_leak` is one short line.

**Evidence.** `stiff_seal` ("the scorched test seal", out of the joint that
flew) is earned in flight: the game adds it when the test joint comes home
safely; the script never does. `memo` (Tallow's warning from last winter,
initialled D.S. by Sconce) is found in `records`, the other side of the
shop's fork (`Story.evidence["memo"] = "scene:records"`). The meeting adds
`chart_damaged` (Sconce's) and `chart_all` (Gauge's).

**The meeting** keeps its score in `heard`; its table is the comment at the top
of the knot. Sconce opens it himself with the chart of only the damaged flights
(`MeetingRule.opener`: flight 4, scorched at plus 24, "so it's not the cold"),
before any choice and for no score. The player answers, in any order, with the
seal in meltwater (only when the joint test came home) or Tallow's memo (only
when the records were searched; each is gated on its `ev_` variable and hides
the other once shown, though in play only one is ever in hand), Gauge's chart
of every flight (it answers the warm dot) and Tallow. The proof is either one
(`MeetingRule.must_show = (("stiff_seal", "memo"), "chart_all")`), and
`decide_check` has a line for each, since conditions only join with `and`.
Sconce's small arc: the seal convinces him ("Oh."), or he reads his own
initials on the memo ("I initialled this. I don't remember reading it."); either
way he takes the decision as his to carry. Sconce decides as soon as the proof
and the full chart are both shown; if Tallow has not spoken yet, he speaks up on
his own first, so "it worked last time" is heard on every path that holds the
launch (`MeetingRule.must_hear`). Without the seal or the memo there is nothing more to show
once the chart and Tallow are heard: the kettle boils, and Sconce says what he
was missing (the joint test, which is the hint for next time). The meeting
beat's `out_knot` is `kettle_boils` (`Beat.out_knot`,
`stories/frost_morning.py`): with the clock out the scene goes there at its
next choice and Sconce decides with what has been shown. Since the clock holds
in scenes (2026-11-28) dawn cannot come mid-meeting in play, so the jump only
happens for a clock already out. The game makes that jump itself (`Runner.goto(knot)`);
the script needs no line for it, and the lint checks that an `out_knot` is
part of its scene. The lint plays every path and checks that `held` ends 1 only on
a path that showed the proof and the chart and heard Tallow, that it can end 1
with the seal alone and with the memo alone, that the opener is on the table before the first choice and that it never
raises the score. What Sconce says must match what the score does. The meeting
resets every variable it uses when it starts; `shop` resets `held`,
`crew_friend` and `searched`, `launched` resets `abort_misses`.

**Choices that carry.** `crew_friend` (1 Ember, 2 Moss) brings the one the
player wished luck back on the afternoon pad (`held_ember`, `held_moss`), on
the dawn pad (`launched_ember`, `launched_moss`) and in every ending.
`searched` changes what Sconce and Tallow say in `ending_held`
(`held_end_records`: "I'll read it before I initial it"). A branch on a
variable jumps to its own knot for each case, so the lint's longest-path
estimate never counts lines a jump skips.

**The lost ending.** `ending_lost` is the dawn launch's route on the second
missed abort (`Beat("dawn_launch", ..., on_fail=(("missed", 2,
"ending_lost"),))`; `Story.lost_endings = ("lost",)` plays the failure track
from there). The game cuts away 0.3 s after the miss, before the break-up, so
nothing is seen. Later the same day in the quiet shop (the empty pad behind):
Gauge, Tallow and Sconce, the friend remembered by a small thing left behind
(Ember's spare first-flight tag, Moss's tin of bean seeds), no detail of what
happened and no blame on the apprentice ("This was never yours to carry");
Sconce carries it and resolves that every chart shows every flight and the
next one flies warm. Every knot that tells the loss has the comment
`# LOST ENDING: wording approved by a person (2026-11-30); never change
without one` directly above it, and so do `text.ENDING_TITLES["lost"]` and
`ENDING_LINES["lost"]`: the person approved those words on 2026-11-30. It never names or describes the real event.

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
damaged one at plus 24 (Moss flew all twelve, so the held ending is his
thirteenth); plus 13 again in the lost ending, the same afternoon. The records
room's `@spend 30` is not said aloud. If one changes there, search the script.

## Knot conventions: Red Dust

**Entry knots:** `call` (STORM IN 03:45 is set; it runs while the lander flies), `far` (down
safely, but more than 100 m from the base: hop or walk), `walk` (the crew walk over,
spending storm clock), `boarding` (the one thing more, then Pip's rock), and the
endings, best first (`Story.endings`): `ending_rescued` (back in orbit before the storm),
`ending_apart` (down far away, and the storm came between you), `ending_snug` (the storm
came first: before you landed, or on the climb), `ending_silence` (the climb crashed:
the lost ending). Each ending records its own `@ending`.

**The routes** (`BEATS` in `stories/red_dust.py`):

    call -> down -> boarding -> up -> ending_rescued
    down, soft but far (Beat.on_off_target) -> far -> hop (a flight) or walk -> boarding
    the storm: in the call or the descent, ending_snug; in far, the hop or the walk,
        ending_apart; on the climb, ending_snug
    a crash on the climb (Beat.on_fail, the first one) -> ending_silence

Two choices carry. `far` sets `walked` (the beat's branch reads it; `ending_apart`
too). `boarding` sets `cargo`: the climb carries it and every ending reads it. Pip's
rock (`took_rock`) stays a small, free, kind choice. `call` resets all four.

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
Much earlier lands short (the far scene: a hop or a walk); much later cannot
stop in time. No burn at all, the base gone by in orbit, is `passed`
(the descent's `fail_on`): the card says "Past the base. Back to the
run-in, not round again" and flies the run-in again by itself, about 40 s of
storm clock instead of a 149 s lap. The hop does not watch for it. If a line about the landing changes, keep it pointing at what
is drawn. The descent's tanks start at `tuning.DESCENT_FUEL` (0.75, six months
from home); the scripted landing comes down with about 0.44.
The landing step's plate follows the same plan, one key at a time
(`game/content/story/descent.py`, `tuning.DESCENTS["down"]`): "Burn at 400 m
out" with no key while the base is further round, "Z  Full power" once it is
400 m ahead (drawn pressed at full power), "X  Engine off" 0.7 s before the
touchdown mark reaches 40 m past the base (`tuning.DESCENT_X_LEAD_S`, a
person's reaction; `Descent.aim_past_m`, as the canopy and the brake shorten
the slide after it), "C  Parachute" while the chute is packed, then below
120 m, judged from where the fall is going 2 s on (`descent.landing_key`):
"W  A touch more" when it would come down faster than 3.5 m/s (it first
shows at about 105 to 115 m, above the 90 m of air, a moment before Juno's
"W to brake" at the chute), "S  Less throttle" when it is coming to a stop
above the ground or hovering, and "X  Engine off" within a metre of the
ground with the engine on; the old "Z X  Full / off" plate is not used here.
A burn begun more than twice 400 m out, or past the base, gets X at once. A
scripted pilot who only does what the plates say, measured on 2026-12-04
through the real App, lands within 68 m of the base, under 5 m/s, in 8
starts of 9 (the slowest, a key 1.0 s late and let go 0.6 s late, loses a
part); it never climbs more than 3 m after a W. The smoke lands with the
autopilot. If the landing is retuned, keep the plate and Juno's lines saying
the same thing.

**Down far: hop or walk.** A soft landing more than 100 m from the base ends
the descent (`Beat.on_off_target="far"`), with `radio_landed_far` in the
hold ("Down, but a long way from us. A hop would bring you closer"). A hard
landing away from the base is only that line and the flight goes on, which
is why the line still offers a hop; it names no R, which does nothing in the
soft landing's hold. `far` says the trade aloud, Rhee:
"On foot, a minute and a half. A hop is quicker, if you land it."

- **Hop** (`hop_go`, `walked` 0): the `hop` flight, from where the lander
  stands (`Start(where="last")`; R starts the hop there again), the tanks at
  `tuning.HOP_FUEL` (0.4), the steering help on hold, and the descent's
  landing step. Its radio: `radio_hop_lift` (at the start: W to lift gently,
  lean towards the beacon), `radio_hop_lean` (at liftoff: X when the
  touchdown mark reaches the base, the call's own lesson), `radio_hop_cut`
  (when the engine stops: T until RETRO, then W to set down soft),
  `radio_landed_ok`, `radio_hop_far` (down, still far: hop again or R),
  `radio_too_fast`, `radio_crashed`. A crash or a lost engine retries. The
  storm in the hop goes to `ending_apart`. Flown in the sim, a hop of 100 to
  950 m cut when the path meets the base and braked on RETRO lands within
  35 m in 20 to 60 s and uses 0.14 to 0.28 of the tanks; the smoke's, from
  about 530 m, costs 40 s of storm clock.
- **Walk** (`walk_go`, `walked` 1): `walk` spends the storm clock in two
  `@spend 45` (`tuning.WALK_S`), each followed by `@if clock_out ->
  walk_caught`: the storm catches them, they turn back to the base, and the
  beat's `on_out` goes to `ending_apart`. Otherwise `walk_there`. In the
  smoke, down far with 03:03 left, they arrive with 01:33 and the climb
  reaches orbit with 01:14; down far with under 90 s left (a crash or two
  first), the storm catches them.
- `far_storm`: a guard, never reached in play: the far scene opened with
  the clock already out. A far landing as the clock runs out takes the
  descent's `on_out` (`ending_snug`) first, and scenes hold the clock.

`far`, `walk` and `ending_apart` play at `@backdrop far` (`day`; `night` for
the ending): the lander alone on bare ground, 530 m short of the base
(`story_stage.RED_FAR_ANGLE`), where far landings come down.

**The one thing more.** `boarding` plays where the lander stands: at the
base, or, after the walk (`walked` 1), at `@backdrop far` (`boarding_far`);
the crew bring the loads with them on a sledge. `boarding` opens on the boarding demo, then Rhee: the
lander lifts the three of them and one thing more. `cargo` is what the climb
carries (`Flight.loadouts` on `up`) and what every ending reads:

| `cargo` | Choice | The climb | The smoke's climb (autopilot, crew and rock aboard) |
|---|---|---|---|
| 1 `cargo_engine` | Juno's broken ascent engine | +400 kg (`ENGINE_KG`) | orbit with 0.19 of the tanks left, 26 s: tight |
| 2 `cargo_samples` | Pip's year of samples | +120 kg (`SAMPLES_KG`) | 0.23 left, 20 s: a little tight |
| 3 `cargo_tank` | the base's spare tank | tanks at 0.7 (`TANK_FUEL`) | about 0.41 left: comfortable |

The climb otherwise starts with the tanks at `tuning.CLIMB_FUEL` (0.5: the
base tops them up), the engine off and the steering help on hold, however the
landing went. Its first step is a key on the ground: "Lift off on full
power", whose plate shows "Z  Full power" (`Objective("up", "lift",
"liftoff", callout="full")`), so a pilot standing at the base sees which key
to press; then "Climb back to orbit", whose plate shows the steering. At 0.4 sloppier climbs in the sim (steep, or up to 250 to 400 m)
left only 0.03 to 0.08 with the engine, too little for a first pilot on a
climb that cannot be flown again; 0.5 gives them about 0.1 more. With the engine aboard,
`radio_liftoff` goes on to `radio_liftoff_heavy` ("Don't waste a drop").

**What came and what stayed.** Every ending turns on `cargo`:
`rescued_engine`, `rescued_samples`, `rescued_tank`; `snug_engine` (also
`cargo` 0, the storm before boarding), `snug_samples`, `snug_tank`;
`ending_apart` comes before any choice, so Juno keeps the engine company;
`ending_silence` names one small thing left behind (below).

**The climb is final.** `up` has `on_fail=(("crashed", 1, "ending_silence"),)`
and the story `lost_endings=("silence",)`. The first crash on the climb is
cut away before the impact (no hint card, no retry, the radio cleared: the
director's routed failure, taken as soon as nothing can stop the fall,
`story_director.impact_certain`; a crash it could not see coming leaves the
scene in the impact frame) and the loss is told afterwards in
`ending_silence`, never shown. A tip on the ground that only knocks the engine off (`part_lost`)
still gets the hint card and R: the pod is whole. `ending_silence` uses the
story's own device: Earth, twenty minutes behind, keeps sending cheerful
messages to a radio nobody answers; the base's light is still on; and one
small thing waits (Pip's rock by the airlock if it stayed, `silence_rock`;
else Pip's samples if the engine came, `silence_samples`; else Juno's engine
in tidy pieces, `silence_engine`). Every knot of it carries the `# LOST ENDING` mark (wording approved by
a person, 2026-11-30), as do its card title and line in `text.py`
("Still Calling").
It plays at `@backdrop base dawn`, which no other scene uses, so the base is
shown empty (`game/scenes/story_stage.py`'s `EMPTY_AT` lists
`("red_dust", "base", "dawn")`).

**Radio knots.** The landing: `radio_deorbit` (the low point first dips into
the air, so the burn is under way: keep burning, X when the touchdown mark
reaches the base), `radio_deorbit_chute` (the engine first cut on the way
down, `event:engine_off` in the air after the deorbit, as the plate turns
to C: then C; the air is only 90 metres deep; a cut in orbit before the
deorbit, a burn begun far too early and stopped on its own X plate, says
nothing and leaves the line for the real cut, `after_moment="deorbit"`;
and only while the chute is still packed, `chute="packed"`: a pilot who
armed it in orbit, or pressed C while the line waited behind another, has
no C on the plate and does not hear it; it
was radio_deorbit's second line, which came after the chute and on into the
W plate), `radio_chute_open` (the thin
air's chute needs the engine: W to brake on it), `radio_near_base`,
`radio_landed_ok`, `radio_landed_far`, `radio_too_fast`, `radio_crashed`.
Landing far or a little hard is not a failure in Red Dust, so those two lines
offer a hop ("A hop would bring you closer", "Hop up and land
softer, or R to try again"); a soft far landing goes on to `far`. A bump that
knocks the engine off is a failure (`fail_on` and `keep_parts` in
`stories/red_dust.py`): the hint card speaks for it, from
`text.QUEST_FAIL_HINTS` (the hop has its own), and no radio knot is needed;
it names the key the plate and Juno ask for near the ground, W.
The hop's radio is above. The climb: `radio_liftoff` (and
`radio_liftoff_heavy`), `radio_orbit`. Every flight: `radio_storm_warning`,
`radio_storm_hits` (then the story goes to the beat's `on_out`; listed
before the warning in `STORM`, so a clock that reaches 00:00 in one frame
says only that the storm has come),
`radio_earth_late` (in the descent and the climb; a counter, `earth_late`,
picks the message, and `call` resets it).

**The rock.** After the cargo, `boarding` asks one small question: does
Pip's rock come? It sets `took_rock`: when it is 1, `ending_rescued` goes on
to `rescued_rock` ("And Four Minutes. The first rock ever rescued from
Mars.") and `ending_snug` to `snug_rock` ("Four Minutes came in out of the
dust too. Snug as a rock."); when it is 0, `ending_silence` finds it by the
airlock (`silence_rock`). `call` resets it. Bringing the rock adds 5 kg
(`tuning.ROCK_MASS_KG`) to the three crew's 240 kg on the climb, set by the
director (`CREW_BOARDING` and `EXTRA_CARGO_KG` in
`game/scenes/story_director.py`). The boarding scene ends on Rhee's "Three
aboard, all counted. Go."

**Numbers said aloud** must agree with `tuning.py`: STORM IN 03:45
(`CLOCK_S`, held in the call), so the narrator's "under four minutes" in `call`, and Rhee's
"You've got under four"; "Under a minute to the storm"
(`CLOCK_WARN_S`, 60 s); land within 100 m of the base under 5 m/s; Mars's
air "only 90 metres" deep (`atmo_height` in `RED_DUST`,
`game/sim/system_gen.py`); the walk's "a minute and a half" (`WALK_S`, the
two `@spend 45` in `walk`). Pip's rock,
Four Minutes, is named after Rhee's line. Earth's twenty-minute delay and the
six-month journey are story facts, and so is `ending_apart`'s "a few hundred
metres" (the far landings' usual distance: the smoke's is about 530 m; the
lines never read the real one out, the base's tag in flight shows it). The
cargo's weights are never said aloud ("It's heavy").

## Knot conventions: Round Before Tea

The tutorial, and a gentle prequel to Frost Morning: Earth, the booster shop,
Tallow and Gauge (the same jars and voices), some while before the Long
Lantern flies. Every ending is kind; nobody is told off. There is no
serious failure and no lost ending here: a crash is a puff of smoke and R.

**Entry knots:** `morning` (TEA IN 03:30 is set; it runs while the rocket flies; Tallow says what 140
is, "Earth's air ends at 140 metres. Above it, nothing slows you."; two choices, below),
`ending_twice` (Gauge's dare done, and down before the tea is poured),
`ending_home` (once round, down before the tea is poured),
`ending_tea` (the tea came first, at any point: Tallow calls you in). Each
ending records its own `@ending` (`twice`, `home`, `tea`; `Story.endings`
lists them best first, so the picker shows Twice Round over Home for Tea).
There is no scene between the flights: the radio is the handover.

**The morning's two choices.** "I'm ready." or "What if I crash?" only
changes a line: `crash` adds Tallow's own first flight ("Mine came down in
the duck pond. The ducks were very understanding."). Both go to `ready`,
Gauge's dare, the choice that carries: "Just once round." (`once`) or
"Twice round. Why not?" (`twice`, which does `@set twice`). The variable
`twice` then decides, in `stories/round_before_tea.py`, the climb's next
beat (`Beat.branch`: the dare's own flight, `second_round`, before the way
home) and the home flight's ending (`ending_twice` instead of
`ending_home`); in the script, `radio_home` says "Twice round" instead of
"Round once" (`@if twice -> radio_home_twice`), and Tea First after the dare
plays `tea_dare` (Gauge: "My chart was a little hopeful."). Declined, the
lesson is the one it always was: only Gauge's dare line, the menu and
Tallow's "Once is plenty." are new on that path. The duck pond comes back in
`ending_home` ("Drier than my first, too."), so it lands whether or not
`crash` was heard.

**The dare's flight** (`second_round`, *Round Again*): once more round Earth,
one `lap` step with no key (its plate reads "Once more round"), starting
fresh in the home flight's own orbit (`TEA_HOME_ORBIT_M`, the tank at
`TEA_HOME_FUEL`), so the lap ends where `first_home` starts. The clock
counts real seconds, as in the other two flights, so faster time is how the
dare beats the tea: a lap is 96 s at 1x and about 10 s at 10x. Gauge says
"Halfway round" `TEA_LAP_HALF_S` (48) sim seconds in, half the orbit's
period, so it is halfway at any speed of time. A burn that lands it
(`off_target`), leaves Earth or runs the tank dry (`adrift`), or a crash,
is flown again with R; the hint card says the lap needs no engine.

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
| dare | `radio_again` | the dare's first frame: she goes round by herself (Tallow); the full stop for faster time (Gauge) |
| dare | `radio_halfway` | `TEA_LAP_HALF_S` (48) sim seconds in, halfway round at any speed: Gauge counting |
| dare | `radio_twice_round` | the lap ticks: "And that's two" (one line: the flight moves on 2.5 s later) |
| dare | `radio_landed_back` | came back down (`off_target`, a failure): R |
| home | `radio_home` | the flight's first frame: the handover, T until RETRO ("Round once"; with the dare, `radio_home_twice`: "Twice round") |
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
| any | `radio_crashed` | a crash: R strikes a match |
| any | `radio_tea_warning` | `CLOCK_WARN_S` (60 s) left |
| any | `radio_tea_poured` | the clock is out; the flight ends and `ending_tea` follows |

A stall knot plays once per attempt, once its step has had its key due and
not pressed for `delay` real seconds (`Trigger("stalled:<id>", ..., delay=...)`,
`steps.key_due`). The dare's lap has no key, so no stall knot. The other
knots in the script are the scenes' own: `crash`, `ready`, `once` and
`twice` in the morning (the choice "What if I crash?" goes through `crash`
to `ready`, Gauge's dare), and `tea_dare`, Tea First's lines after the dare.

**Numbers said aloud** must agree with `tuning.py` and the sim: TEA IN 03:30
(`CLOCK_S`, held in the morning), so Gauge's "Tea in three and a half minutes" in `morning`; "Under a
minute till the tea is poured" (`CLOCK_WARN_S`, 60 s); "Earth's air ends at
140 metres" in `morning` (`atmo_height` in `SYSTEM`, `game/sim/system_gen.py`);
X when HIGH passes 240, "well above the air" (`TEA_HIGH_POINT_M`: Earth's air
top, 140 m, plus `HIGH_POINT_CLEAR_M`); the low point above 140 metres is an
orbit; W below 40 metres (`EASE_ALT_M`) until the box ticks at 20 %
(`EASE_THROTTLE`); land under six metres a second (`TEA_MAX_TOUCHDOWN`);
"Halfway round" at `TEA_LAP_HALF_S`, half the 280 m orbit's 96 s. Gauge's
dare, "you could go round twice and still be home for tea", must stay true:
the smoke's `tea_twice` flies the lap at 10x with 02:30 left at home, and
even at 1x a pilot as quick as the smoke's (47 s of flying once round, 96 s
more for the lap) is inside 210 s.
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
`parachute` and `throttle_up` in its descent radio, `throttle_up`,
`cut_engine` and `sas` in its hop radio,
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
- Nobody dies on screen. Every crash is a puff of smoke and a retry, and the
  first missed abort is a retry too. The second missed abort loses the crew
  (the person's direction, 2026-11-30): the game cuts away before anything is
  seen, and `ending_lost` tells it afterwards, quietly, kindly and honestly.
  No detail of what happened, no blame on the apprentice, grief in small
  things (a spare tag on the bench, a tin of seeds on the windowsill). Every
  knot that tells it carries the `# LOST ENDING` mark: the person approved
  those words on 2026-11-30, and they never change without a person.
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
- A crash on the descent or the hop is a puff of dust and R; the storm means
  a week indoors (snug, or apart across the dust), not a disaster. The one
  serious failure is a crash on the climb (`ending_silence`): the crew are
  lost, cut away before the impact and never shown, and told afterwards, quietly, by
  Earth's unanswered late messages, the base's light and one small thing
  left behind. No grim detail, no blame on the pilot. Its words were approved by the person on 2026-11-30
  (`# LOST ENDING` above each of its knots).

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

**EMBER, the navigator.** Aboard the Long Lantern, on her first flight: a
small new jar with a paper first-flight tag, a quick bright flame that
flickers. Bright, eager and a little scared, and honest about both. The only
one of the crew allowed an exclamation mark or two. Her tag is her small
thing: she checks it, keeps it, brought a spare.

> Thank you! My first-flight tag is paper. I keep checking it's on.
>
> Scared and happy at once. Is that allowed?

**MOSS, the flight engineer.** Aboard, on his last flight: twelve flights
behind him (every one on Gauge's chart), a garden waiting. A wide old mended
jar, a low amber flame that hardly moves. Dry, steady and slow; the fewest
words in the crew. Humour as an understatement, usually about beans.

> Beans don't mind the cold. Rockets do.
>
> Last one. You mind the switch. I'll mind the rest.

Only the one the player wished luck speaks after the shop (`crew_friend`),
in one short line each time: the dawn pad, the afternoon pad, the ending.

**NARRATOR.** Present tense, plain and short. Where we are and what the flames
do. No opinions, no jokes, no faces. In the lost ending it says only what is
there: the quiet shop, the thing left on the bench.

> You squeeze the scorched test seal and drop it in meltwater. It stays squashed.
>
> The kettle clicks off.

## Voice guide: Red Dust

Brisk, warm and funny under pressure. People who like each other, in a hurry.
Everyone is competent; the storm is the only problem.

**YOU, the pilot.** Six months alone in a lander to get here. Never speaks a
line: the player's voice is the choices in `far` and `boarding`, and the flying.

> Bring the rock.
>
> No time, Pip!

**RHEE, the base commander.** Calm, and counts everything: crew, seconds,
helmets. Short, level radio sentences, the useful number first. Never raises
their voice; the warmth is in the counting.

> On foot, a minute and a half. A hop is quicker, if you land it.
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
> The storm gets there first. A week of orange dark outside.

In `ending_silence` only the narrator and Mission speak. The narrator says
plainly what happened, once ("The lander never reaches orbit, and nobody
comes home from the climb."), then only what is left to see; Mission stays
cheerful and twenty minutes late, which is the grief.

## Voice guide: Round Before Tea

Frost Morning's people on an easy day, so the same voices with the worry
taken out, and Frost Morning's line held (no faces, no hands, no real
names). Patient and warm. The radio is a teacher at your shoulder: one short
line at the moment it matters, naming the key and when. (The lines below
show keys in the keyboard's words; in the script each is a key word, as
"Keys in dialogue" says.)

**TALLOW** teaches the way he talks: small sentences, practical words, never
an exclamation mark. A crash is "Puff of smoke. That's all right." His own
first flight came down in the duck pond, and he tells it against himself,
to make a nervous pilot feel better. He would rather you were careful than
quick, and is quietly pleased when you are both; showing off is teased,
kindly, never told off.

> Up she goes. Hold A or D until the box ticks.
>
> Earth's air ends at 140 metres. Above it, nothing slows you.
>
> Mine came down in the duck pond. The ducks were very understanding.
>
> Showing off, on a first flight. Very good showing off, mind.

**GAUGE** gives the numbers the pilot needs, exactly, and is fussy about the
kettle. He keeps charts of everything (the kettle, the tea's colour, how
many times you go round) and times things twice. His dare is his chart's
idea, so if the tea wins he owns it: the chart "was a little hopeful", never
the pilot's fault.

> Keep it burning. X when HIGH passes 240, well above the air.
>
> By my chart, you could go round twice and still be home for tea.
>
> Halfway round. I'm counting. So is the kettle.

**YOU** speak only in the morning's choices: short, the question or the
answer a first pilot would give.

> I'm ready.
>
> What if I crash?
>
> Twice round. Why not?

**NARRATOR** as in Frost Morning: present tense, short, what we can see. It
opens the morning and each ending, and never names a time.

> One ordinary morning on Earth. In the booster shop, the kettle goes on.
>
> The kettle clicks off. Tallow pours, and leaves one cup on the side.

## The Io story: Warm Ground

Io, an invented 2071: Saffron Camp, a survey camp of three beside a volcano
that is waking up (Fenn calls it Marmalade), and the rescue lander, the
Tinderbox, flown down from the ship Lark. The most "Be Fast" story, and the
most dangerous: the only one whose failure can lose the crew. Kit 3 on the
picker. ERUPTION IN 03:00 (`tuning.CLOCK_S`).

**Entry knots:** `call` (the clock is set; Lark, Hale, Fenn and Wren on the
radio; it ends on the plan), `camp` (after the landing: the two choices and
the boarding demo; `erupts` when a choice's spend runs the clock out), and the
endings `ending_lifted_data`, `ending_lifted`, `ending_sheltered`,
`ending_ash`. Each records its own `@ending`.

**Choices that carry.** `camp` asks twice. Fenn's seismometer case: "Go,
Fenn. Quickly." (`case_yes`: `@spend 40`, `@set case 1`) or "Leave it. We go
now." (`case_no`). Then the way up: "Straight up through the ash."
(`way_ash`: `@set plume 1`, no spend, the climb on three quarters of a tank,
`tuning.IO_PLUME_FUEL`; with the case too, Hale's `tight` warns) or "Fill up.
Round the plume." (`way_round`: `@spend 30`, a full tank, `IO_CLIMB_FUEL`).
`call` resets `case`, `plume`, `at_camp` and `grounded`; `camp` sets `at_camp`. They
carry: the climb's loadouts (`Loadout("case", 1, cargo_kg=IO_CASE_KG)`,
`Loadout("plume", 1, fuel=IO_PLUME_FUEL)`), the climb's radio
(`radio_up_start` by plume, `radio_liftoff` by case), which ending follows
the climb (the up beat's branch on `case`), Wren's last line in either lifted
ending (`wren_round`, `wren_ash` by plume), and the sheltered ending
(`at_camp` picks `sheltered_air`, over Marmalade erupting with the lander in
orbit beside her, or `sheltered_camp`, over the camp at night; with the case, Fenn has her
readings in the tube; `sheltered_air` turns to `sheltered_down`, at the camp
at dawn, when she woke over a lander already on the ground: `grounded`, set
by `radio_erupts_landed`). After each spend, `@if clock_out -> erupts`: the
eruption comes first, and the camp beat's `on_out` goes to
`ending_sheltered`. The case through the ash is the tight climb: flown well
it makes orbit (the smoke's `io_tight`), flown loosely it may not.

**Marmalade, next door.** The volcano stands `tuning.IO_VENT_FROM_CAMP_M`
(18 m) past the camp along the ground (the `vent` site), counter-clockwise:
the far side of the camp from where a descent flown to the plan comes to
rest. She is drawn only (`game/scenes/io_volcano.py`: no ground, no
collision), in every camp backdrop, in both flights, and on the story
picker's box art (her cone and her MARMALADE plate). The story clock drives
her (`game/scenes/eruption.py`): a lazy sulphur puff now and then, her
caldera glowing in the last minute (`CLOCK_WARN_S`), and at 00:00 her
eruption: a shock ring, lava bombs on slow arcs, a gold fountain dome. The
camp backdrop follows the clock (`Backdrop.follow`, handed the run's clock
by the story scene), so when a choice's `@spend` runs it out she wakes in
`erupts` ("The ground jumps") and the backdrop shakes; a scene that opens
after 00:00 finds her erupting already. In the descent the moment is felt: a
knock, a quake, a warm flash, the title MARMALADE / is awake and her rumble,
and the flight holds `tuning.OUT_HOLD_BY_STORY_S` (7 s for this story; the
director's `OUT_HOLD_S` for the others) before the cut, so `radio_erupts` is
heard and she is seen. If the lander is low and falling when she wakes, it
pulls up by itself through the hold (`eruption_flight.PullUp`; the hold's
pieces live in `game/scenes/eruption_hold.py`), as Lark asks
("Pull up, pilot"), and climbs away, so it never crashes on screen. One too
dry to climb clear gets the director's short hold instead (`OUT_HOLD_S`,
3.5 s); one standing on the ground, or touching it, stays put, and the
radio says so: `radio_erupts_landed` (Lark, "Stay put, pilot. Engine off.")
plays instead of `radio_erupts` (`Trigger(..., airborne=False)` and
`airborne=True`), and the ending is told from the ground (`sheltered_down`).
The game does what Lark says (`stay_put`, `game/scenes/story_hold.py`): the
engine is cut and the steering help turns to UP, so a lander that touched
down with a touch of W still on stands through the hold and never lifts or
tips. Every story's clock does the same for a rocket on the ground (Red
Dust's storm, Frost Morning's dawn, the tutorial's tea; DECISIONS entry
86), while Warm Ground's pull-up still flies a lander that is in the air. The
title card keeps off her while she erupts (`Hud.keep_title_off`, her cone
and the column over it: `eruption_flight.her_box`, told as the world is
drawn, before the HUD places the card: `EruptionFlight.keep_title_off`), and
her plate takes a spot whose leader crosses nothing drawn, the title card
included. With her caldera behind the bottom strip or the jar, her edge tag
shows instead of the plate (a leader there pointed into the ALTITUDE
readout).
On the climb she erupts quietly behind the pilot: no
knock, no shake, no flash, no title. The escape endings and `sheltered_air`
see her from orbit (`@backdrop marmalade`); `ending_ash` keeps `io_orbit` at
`night`.

**The descent, as the lines teach it.** Io has no air, so no chute: a powered
landing on the engine alone, and thrust to weight is 24, so never full power
(a second of Z throws the lander out of Io's pull: `adrift`, a retry; Lark
"fetches" it). The steering help starts on retrograde (`Flight.steering`).
The plan, said in `call` and again in `radio_near_camp`: W to 25% when the
camp is 30 metres off (its plate shows the distance), X when the touchdown
mark reaches the camp (`radio_burn`, as the burn begins), then a touch of W
near the ground. The landing step's plate says the same, one key at a time
(`game/content/story/descent.py`, `tuning.DESCENTS["io_down"]`): "Burn at 30
m out" with no key while the camp is further round, "W  To 25%" once it is
30 m ahead (drawn pressed at 25%), "X  Engine off" 0.7 s before the touchdown
mark reaches the camp (`tuning.DESCENT_X_LEAD_S`, a person's reaction; X at
once for a burn begun over 60 m out or past the camp), "Gently down" on the
way, and below 25 m, judged from where the fall is going 2 s on
(`descent.landing_key`), "W  A touch more" when it would come down faster
than 3.5 m/s, "S  Less throttle" when it is coming to a stop above the ground
or hovering, and "X  Engine off" within a metre of the ground with the engine
on. A scripted pilot who only does what the plates say lands within 69 m of
the camp, under 5 m/s, in 9 starts of 9 through the real App (2026-12-04),
never climbing more than 3 m after a W. Flown in
the sim: a burn begun 15 to 50 m out, W to between 15 and 40 per cent, X
when the mark reaches the camp, lands 8 to 30 m short of it, softly (60 m
with the X a second late; the zone is 100 m).
Every descent failure is a retry with a hint (`text.QUEST_FAIL_HINTS["io_down"]`):
a crash, the engine knocked off, too far (over 100 m), too hard (over 5 m/s),
adrift, and `passed`: the camp gone by in orbit with no burn, 100 m
behind it. That card ("Past the camp. Back to the run-in, not round again")
stays up long enough to read (`story_director.AUTO_RETRY_READ_S`: 7 s, its
longest wording at the radio's pace; the clock holds meanwhile), then flies
the run-in again by itself, so a pilot who froze loses about 40 s of
ERUPTION IN, not a 110 s lap.

**The climb.** Starts where the descent came to rest (`Start(where="last")`;
never on Marmalade: a descent that came to rest within 9 m of her vent, half
her width and `CONE_CLEAR_M` more (`eruption.on_her`), starts the climb at
the camp), three aboard (`Flight.crew`), the steering help on hold.
One steady burn cannot work on Io (a full tank is more than its escape
speed), so the climb is taught the tutorial's way, in two burns, one plate
at a time (`stories/io_eruption.py`), with Hale's radio a line a step:

1. "Lift off gently": "W  Until it ticks" (the `ease` plate), so nobody
   reaches for Space.
2. "W to 25%": a `throttle` step. `Flight.max_throttle` stops W there, and
   Z and Space give 25 % too.
3. "Lean over a little": A or D (`tuning.IO_LEAN_DEG`); either side reaches
   orbit.
4. "Engine off at HIGH 40 m": "Wait for HIGH 40", then "X  Engine off"
   (`tuning.ENGINE_OFF_HIGH_BY_WORLD`). As it ticks, the steering help turns
   to PROGRADE by itself, so the burn at the top goes sideways.
5. "Burn sideways up top": "Coasting to the top" (faster time stops itself
   near the top), then "W  Burn sideways" just before the top
   (`tuning.TOP_KEY_BY_WORLD`), held until the orbit ticks; the engine stops
   by itself then.

If the X or the top's W is due and not pressed, Hale nudges once
(`radio_up_off_stall`, `radio_up_top_stall`), in time to act on. While the
burn at the top is in hand, the nose is never let below level
(`LEVEL_AT_TOP`), so a burn begun a little past the top still goes
sideways, never at the ground. If the lander falls back with no thrust after
the X, or a dry tank's card comes up in the air, the steering help turns to
UP by itself, so it comes down on its legs, never nose first. These helps are
`game/scenes/story_climb.py`'s. `aboard` ends on Hale's warning, "With us
aboard, there's no second go at that": a crash takes the beat's route
(`Beat.on_fail`) to `ending_ash`, cut away before the impact, no card.
Everything else is a retry, with a hint card worded for the step in hand
(`text.QUEST_FAIL_HINTS["io_up"]`): a soft landing back, drifting off past
Io's pull (Lark fetches them), the engine knocked off with the crew safe (a
tip at liftoff or a hard set-down, "She tipped and lost her engine", as on
Red Dust's climb; a missed burn at the top that tips the lander has its own
card), and a tank run dry short of orbit after the X, which ends the
attempt at once instead of skimming along Io. That card has its own words
(`dry:orbit`): X right at HIGH 40, then W as its plate shows.

**Let Hale fly it.** After two failed climbs (`tuning.IO_HAND_OVER_AFTER`)
the hint card shows a third key beside "Fly it again": "Let Hale fly it"
(`text.HAND_OVER_LABELS`, the card's `story_skip` key: G, or Square / X on a
pad). Taken, the crew fly the same lander up from the same place
(`Flight.hand_over`, `CREW_CLIMB`): `radio_up_hale_flies`, a short
countdown, then the gravity-turn autopilot, with the pilot's keys quiet, one
plate with no key ("Hale is flying") and ERUPTION IN still on the clock. The
story goes on as if the pilot had flown it: the same `radio_orbit`, and the
case still picks `ending_lifted_data`.

Once the crew are aboard the clock no longer ends anything (the up beat has
no `on_out`): if it runs out, `radio_erupts_below` plays and the climb goes
on. While Hale is flying it, `radio_erupts_below_crew` plays instead: Fenn
and Hale's own lines, which ask nothing of the pilot.

**The fuel gauge** shows its warning colour from the start (12 % and 9 % of a
big tank). The lines say so instead of the HUD changing: Lark's "Your gauge
reads nearly empty. On Io, nearly empty is plenty." in `call`, and Hale's
"the camp's last fuel" in `radio_up_start`.

**Radio knots.** Down: `radio_near_camp` (`near:camp`, within
`tuning.NEAR_BY_WORLD["io"]`: 80 m and below 60 m), `radio_burn`,
`radio_landed_ok`, `radio_landed_far`, `radio_too_fast`, `radio_crashed`,
`radio_adrift`, `radio_erupts` (the clock out in the air: the flight ends,
`ending_sheltered`), `radio_erupts_landed` (the clock out on the ground:
"Stay put"; it sets `grounded`). Up, in the order a pilot meets them: `radio_up_start`
(hold W until it lifts), `radio_liftoff` (keep W on, she stops at 25%),
`radio_up_power` (lean a little), `radio_up_leaning` (X when HIGH reads 40),
`radio_up_off_stall`, `radio_up_coasting` (the nose turns sideways by
itself; W just before the top), `radio_up_top_stall`, `radio_orbit`, and on
a failure `radio_landed_back` or `radio_adrift_up`; `radio_erupts_below`.
The crew's climb: `radio_up_hale_flies`, then `radio_orbit`,
`radio_landed_back`, `radio_adrift_up` and `radio_erupts_below_crew`.
The descent only: `radio_warning` (the clock does not stop the climb, and
there the warning cut Hale's teaching lines to 0.8 s).

**The lost ending.** `ending_ash` sits under the `# LOST ENDING` mark
(so do its `text.ENDING_TITLES` and `ENDING_LINES` entries): the person
approved the words on 2026-11-30. It is told
from orbit, afterwards: the mast light blinking on its battery, four bunks
made up, and the Lark blinking her own light back each time she passes over.
Nothing is shown and nothing is explained; nobody is blamed. Its backdrop is `io_orbit` at `night`, the one
orbit with no lander in it (`story_stage.EMPTY_AT`). The music turns to the
failure track (`Story.lost_endings`).

**Numbers said aloud** must agree with `tuning.py`: ERUPTION IN 03:00, held
in the call, so Lark's "three minutes"; "Under a minute" (`CLOCK_WARN_S`);
within 100 m of the camp (`IO_CAMP_RADIUS_M`) under 5 m/s
(`IO_MAX_TOUCHDOWN`, in the hint cards and the objective); the case's
"forty seconds" and the tank's "thirty seconds" (the `@spend`s); "three
quarters of a tank" (`IO_PLUME_FUEL / IO_CLIMB_FUEL`); 30 metres out and
25 % (flown in the sim, above); on the climb, 25% (`IO_CLIMB_MAX_THROTTLE`,
the cap) and HIGH 40 (`IO_OFF_HIGH_M`, Io's `ENGINE_OFF_HIGH_BY_WORLD`), in
Hale's lines, the plates and the hint cards. Fenn's three years, Hale's
last week and the ride due on Thursday are story facts.

**The line we hold.** Io and Jupiter are real; everything else is invented:
the camp, the crew, the ship, the lander, the year, the volcano's name. No
real missions, agencies, companies, people or named places on Io (its real
volcanoes have names: never use them). The crew wear helmets with tinted
visors, so narration never describes a face (`FaceRule`, as Red Dust's).
A crash in the descent is a puff of smoke. The one loss is never shown: the
route cuts away, and the ending tells it quietly, kindly and honestly.

### Voice guide: Warm Ground

Warm, quick and a little funny, with real danger underneath. People who
like each other and like the place, even now.

**YOU, the pilot.** Never speaks: the choices at the camp are the voice.

> Go, Fenn. Quickly.
>
> Fill up. Round the plume.

**HALE, the camp chief.** Calm, plain and kind; the last week of a long
posting. The useful thing first, then the kind thing. Never an exclamation
mark. Worry shows as fewer words.

> Forty seconds there and back, and heavy. Your call, pilot.
>
> Camps can be built again. Thank you, pilot.

On the climb Hale talks the pilot up, as Tallow and Gauge do in the
tutorial: one short line a step, at the moment it is needed, the number
then the key. The numbers are the plates' own, 25% and HIGH 40, said
aloud; every key is a key word (shown here in the keyboard's words). A
nudge is one firm line, never two.

> That's 25%. Now lean a little, A or D.
>
> Good. Watch HIGH. When it reads 40, X.

When the crew fly it ("Let Hale fly it"), Hale stops teaching: the pilot is
told to watch (`radio_up_hale_flies`), and if the clock runs out then, the
lines Fenn and Hale have for it (`radio_erupts_below_crew`) ask nothing of
the pilot.

**FENN, the volcanologist.** Loves Marmalade far too much: three years of
listening to her. Talks fast, says "she", forgets to be frightened. Never
the butt of a joke; Fenn is right that she is wonderful.

> She's called Marmalade. Three years I've listened to her. Isn't she wonderful?
>
> Look at her go. And every tremble that led up to it is here in my lap.

**WREN, the rookie surveyor.** First posting off Earth. Honest about being
scared and brave anyway; small physical details (holding the handle, the
biscuits); writes to Mum.

> Through the ash. Right. I'm holding the handle.
>
> I brought the biscuits. I always bring the biscuits.

**LARK, the ship.** High above Io, and the one who keeps her: unhurried,
kind, sees the volcano from above, says the time, fetches a lander that
drifts off. In the lost ending she is the one who waits.

> Your gauge reads nearly empty. On Io, nearly empty is plenty.
>
> Four bunks made up, and the kettle on. I'll leave a light on for them.

**NARRATOR.** As the others: present tense, short, what we can see. Never a
face.

> Io, 2071. Below you, a survey camp. Beside it, a volcano that has slept for years.
>
> Below you, Marmalade is awake at last. Fire and gold, where the camp was.
