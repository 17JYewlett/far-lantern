# frost_morning.story: story 1, Frost Morning. Under five minutes, against DAWN IN 02:30.
#
# The beats (docs/STORY.md) and where the game starts each one:
#   1. shop                 the Long Lantern, her crew, the seal and the job; the clock is set (it runs
#                           only in flight); a word of luck for one of the crew (crew_friend: 1 Ember,
#                           2 Moss); then the fork: the test pad and the Sample Kettle (fly_test), or the
#                           records room (search: searched 1, the shop beat's branch)
#   2a. (the cold-soak flight: the Cold Booster Joint Test, stories/frost_morning.py)
#                           radio_light_stall, radio_liftoff, radio_above_air,
#                           radio_pressure_pulse, radio_chute_stall, radio_chute_open,
#                           radio_landed_ok, radio_landed_far, radio_too_fast, radio_crashed,
#                           radio_dawn_warning
#   2b. records             instead of the flight: Tallow's memo from last winter, initialled by Sconce;
#                           the search spends dawn clock (@spend), about what a new pilot's test costs
#   3. meeting              the case; leaves "held" at 1 (wait) or 0 (go at dawn)
#      too_late             instead of the meeting, when dawn comes first; launched follows it
#   4a. held                the afternoon pad; then radio_liftoff_held, radio_orbit_held
#   4b. launched            the dawn pad, the abort switch; then radio_liftoff_dawn, radio_seal_leak,
#                           radio_abort_fired, radio_abort_chute, radio_pod_down,
#                           radio_abort_missed (the first miss: back ten seconds, and the last chance;
#                           the second miss is the dawn launch's route, Beat.on_fail, to ending_lost)
#   5. ending_held, ending_pulled_away or ending_lost, then credits
#
# Who is who: the lantern-folk live on Earth. The Long Lantern flies at dawn to land on Europa,
# the sleeping ice moon, and wake it. Captain Votive, Ember and Moss are aboard. Ember is the
# navigator, on her first flight, with a paper first-flight tag; Moss is the flight engineer, on his
# last, with twelve flights behind him and a garden (beans) waiting. The player wishes one of them
# luck in the shop, and that one speaks again on the pad and in every ending. Director Sconce runs
# the launch and decides at the meeting. Tallow already knows you (Round Before Tea is your first
# flight with him), so he greets you as his apprentice.
#
# Evidence: the director sets stiff_seal when the test joint comes home safely (the
# script never adds it): the scorched seal out of the joint that flew. The records room adds
# memo (Tallow's warning from last winter, initialled D.S.). The meeting adds chart_damaged
# (Sconce opens with it) and chart_all (Gauge's).
#
# Numbers said aloud must agree with game/content/story/tuning.py, evidence.py and the sim:
#   DAWN IN 02:30 in the shop, held there (the clock runs only in flight), so Gauge says
#   "two and a half minutes"; radio_dawn_warning says "under a minute" (CLOCK_WARN_S is
#   60 s and it can play late); the records room's @spend 30 is not said aloud (the decal shows it);
#   the Sample Kettle's ten per cent fuel (game/sim/missions.py); the air ends at 140 metres
#   (Earth's atmosphere height); three seconds of cold soak above it (SOAK_S);
#   minus 4 at dawn, plus 13 in the afternoon (LAUNCH_AIR_C); under 6 m/s for the canister
#   (the 200 m from the pad is left to the objective panel); three seconds to fire the
#   tower (ABORT_WINDOW_S); a missed abort goes back 10 s; twelve flights on the chart (Moss
#   flew all twelve; the held ending is his thirteenth), every one under plus 19 damaged, the warm
#   damaged one (flight 4) at plus 24, and every flight warmer than dawn.
# Keys said aloud match game/scenes/flight_controls.py: Space lights the engine, C the
# chute, E the escape tower, R flies again. The afternoon launch is watched (autopilot).
# The cold soak's own call-outs show its keys (Space, C); its radio names them only in the
# helper lines (a key due and not pressed) and after a failure (C sooner, R).
# The format and the voice guide: game/content/story/README.md.
# Check it: .venv/bin/python tools/story_lint.py

# ---------------------------------------------------------------- 1. the shop
# The Long Lantern is on screen first (@backdrop shop: she stands on the pad, close); the seal
# diagram goes away once the seal is explained. One word of luck (crew_friend), then the fork:
# the test pad (the Sample Kettle) comes with the test; the records room is its own scene.

=== shop
@backdrop shop night
@title Frost Morning
@set held 0
@set abort_misses 0
@set crew_friend 0
@set searched 0
NARRATOR: The coldest night anyone remembers. At dawn the Long Lantern flies to wake Europa.
TALLOW (warm): There you are. Captain Votive, Ember and Moss are aboard her, waiting for dawn.
@demo seal_squeeze
TALLOW: Her boosters come in pieces, with a rubber seal in each joint. Squeeze it, and it springs back.
YOU: And in the cold?
TALLOW (worried): Slower. Too slow, and booster fire gets out sideways through the seam. She'd come apart.
@demo off
GAUGE (bright): Dawn in two and a half minutes, at minus four point nought. The nought is important to me.
TALLOW: The crew can hear us. Wish one of them luck, quick.
* Wish Ember luck on her first flight -> luck_ember
* Wish Moss luck on his last flight -> luck_moss

=== luck_ember
@set crew_friend 1
EMBER (bright): Thank you! My first-flight tag is paper. I keep checking it's on.
EMBER (small): Scared and happy at once. Is that allowed?
-> fork

=== luck_moss
@set crew_friend 2
MOSS (calm): Twelve flights, and this is my last. Then it's the garden. Beans, mostly.
MOSS: Beans don't mind the cold. Rockets do.
-> fork

# Two ways to the proof Sconce needs, and dawn won't wait for both: fly the joint test (fast,
# and it can go wrong), or search the records for Tallow's memo (it spends the clock).
=== fork
TALLOW: Sconce will want proof. Fly a test joint into the cold, or find my memo from last winter.
GAUGE (worried): Dawn won't wait for both.
* Fly the cold test -> fly_test
* Search the records -> search

=== fly_test
@backdrop test_pad night
TALLOW: The Sample Kettle takes a test joint up where it's colder than dawn.
GAUGE (bright): The air ends at 140 metres. Ten per cent fuel. Three seconds above it, and I pressure the joint.
-> END

=== search
@set searched 1
-> END


# ---------------------------------------------------------------- 2a. radio: the cold-soak flight
# The Cold Booster Joint Test: a step a box, each with its own call-out. The pilot is flying
# while these show, so they are short, and each says what comes next. Timed against the
# straight-up flight (tuning.SOAK_S): out of the air 4.2 s after liftoff, the soak ticks at 7.2 s,
# back in the air at 12.6 s, when the canopy opens. The liftoff and above-the-air lines end before
# the next step ticks, and the pressure pulse ends before the canopy opens.

# Space not pressed after tuning.STALL_S on the pad.
=== radio_light_stall
TALLOW (calm): {key:stage} lights the engine. Whenever you're ready.
-> END

=== radio_liftoff
TALLOW: Straight up. Let her climb past 140 metres.
-> END

=== radio_above_air
GAUGE (bright): Above the air. Now wait.
-> END

# The soak is done: Gauge pressures the joint in the cold, and it lets the fire past.
=== radio_pressure_pulse
GAUGE (worried): Full pressure. Hot gas got past the seal! Now the chute.
-> END

# C not pressed tuning.SOAK_CHUTE_STALL_S after the soak (never once the chute is armed).
=== radio_chute_stall
TALLOW (firm): {key:parachute} for the chute. It opens in the air.
-> END

# The canister's chute (the crew pod's has its own line: radio_abort_chute).
=== radio_chute_open
GAUGE: Chute's open. Under six metres a second, please.
-> END

=== radio_landed_ok
TALLOW (glad): Down soft, joint and all. Now we show the director.
-> END

=== radio_landed_far
TALLOW: Safe, but too far to walk before dawn. {key:story_retry} to fly again.
-> END

=== radio_too_fast
TALLOW (worried): Bit of a thump. {key:parachute} sooner next time. {key:story_retry} to fly again.
-> END

=== radio_crashed
TALLOW (calm): Puff of smoke. That's all right. {key:story_retry} strikes a match.
-> END

=== radio_dawn_warning
GAUGE (worried): Under a minute to dawn! Bring it home, quick.
-> END


# ---------------------------------------------------------------- 2b. the records room
# Instead of the flight: Tallow wrote it all down last winter, and Sconce initialled it. Nothing
# is flown, so the search spends the dawn clock itself (@spend 30: about what the joint test
# costs a new pilot; the smoke's call-out pilot spends 24 s). If that runs the clock out, the
# knot stops there, with no memo, and the beat's on_out goes to too_late.

=== records
@backdrop records night
NARRATOR: The records room. Drawers from floor to ceiling, and every one of them cold.
TALLOW: Seals, last winter. Or try the drawer marked Worries. It's mostly mine.
@spend 30
@if clock_out -> END
@evidence add memo
@show memo
NARRATOR: There it is. Tallow's memo, and at the bottom, in neat pen, Sconce's initials.
TALLOW (small): He read it. Or he signed it, anyway.
-> END


# ---------------------------------------------------------------- 3. the meeting

=== meeting
# THE SCORE. Sconce opens with his own chart of the damaged flights (the opener: no choice,
# no score). Each answer adds to "heard"; heard >= 8 holds the launch. The seal is the
# director's stiff_seal, earned by bringing the test joint home; the memo is found in the
# records room instead (one or the other: the shop's fork); Gauge brings the full chart.
#
#   move                                    needs            heard   knot
#   Sconce's damaged-only chart (opener)    nothing           0      meeting
#   squeeze the seal in meltwater           ev_stiff_seal     +4     show_seal
#   Tallow's memo from last winter          ev_memo           +4     show_memo
#   the chart of every flight               nothing           +4     show_chart_all
#   ask Tallow ("it worked last time")      nothing           +1     ask_tallow
#   ...or Tallow speaks up on his own       (seal or memo,    +1     tallow_speaks_up, then ask_tallow
#                                            and the chart shown, not yet heard)
#
#   seal (or memo) and full chart, any order, Tallow heard (asked, or on his own before Sconce decides):
#                                           9                 held
#   no seal and no memo (the test was left), chart and Tallow: the kettle boils
#                                           5                 not held (dawn_chart_only)
# Sconce decides as soon as the proof (seal or memo) and the full chart are both shown (Tallow
# first, if he has not spoken), or when the kettle boils with nothing left to show. If the clock
# is out at a choice (Beat.out_knot), the kettle boils there, and decide says what was missing.
# Sconce's own small arc: the seal convinces him on the test path; on the memo path he reads his
# own initials. Either way he takes the delay (or the go) as his to carry.
# Every variable the meeting uses is reset here, so a replay starts clean.
@backdrop meeting night
@set heard 0
@set held 0
@set used_seal 0
@set used_memo 0
@set used_chart_all 0
@set used_tallow 0
@evidence add chart_damaged
@evidence add chart_all
NARRATOR: Director Sconce runs the launch. Go or wait, it is his to say.
SCONCE (tired): All of Earth is watching. When the kettle boils, I decide.
@show chart_damaged
SCONCE (firm): Our damaged flights. Flight 4 was scorched at plus twenty-four. So it's not the cold.
SCONCE: Give me a reason to wait that I can say out loud.
-> table

=== table
* Squeeze the scorched seal, drop it in meltwater -> show_seal @if ev_stiff_seal and not used_seal and not used_memo
* Show Tallow's memo from last winter -> show_memo @if ev_memo and not used_memo and not used_seal
* Show Gauge's chart of all twelve flights -> show_chart_all @if not used_chart_all
* Ask Tallow what he thinks -> ask_tallow @if not used_tallow

# The demonstration nobody can argue with: the joint that flew.
=== show_seal
@set used_seal
@add heard 4
@demo seal_cup
NARRATOR: You squeeze the scorched test seal and drop it in meltwater. It stays squashed.
TALLOW: That one flew, and hot gas got past it. A slow seal is a late seal.
SCONCE (small): Oh.
-> decide_check

# The warning that was already given: in writing, last winter, and Sconce initialled it.
=== show_memo
@set used_memo
@add heard 4
@show memo
NARRATOR: Tallow's memo from last winter. At the bottom, in Sconce's own pen, his initials.
SCONCE (small): I initialled this. I don't remember reading it.
-> decide_check

# Every flight, warm and cold: it answers Sconce's warm dot.
=== show_chart_all
@set used_chart_all
@add heard 4
@show chart_all
GAUGE (bright): The clean flights too, all twelve. Every one under plus nineteen came back sooty or worse.
YOU: So Flight 4 is the odd one out. And dawn is colder than all twelve.
-> decide_check

# Experience. This is where "it worked last time" gets said, on every path that holds.
=== ask_tallow
@set used_tallow
@add heard 1
TALLOW: Twelve flights, and every one came home. It worked last time. That's what worries me.
-> decide_check

=== tallow_speaks_up
NARRATOR: Before Sconce can answer, Tallow's flame leans in.
-> ask_tallow

# The proof is the seal or the memo (conditions only join with "and", so each has its line).
=== decide_check
@if used_seal and used_chart_all and not used_tallow -> tallow_speaks_up
@if used_memo and used_chart_all and not used_tallow -> tallow_speaks_up
@if used_seal and used_chart_all -> decide
@if used_memo and used_chart_all -> decide
@if used_chart_all and used_tallow and not ev_stiff_seal and not ev_memo -> kettle_boils
-> table

=== kettle_boils
NARRATOR: The kettle clicks off.
-> decide

=== decide
@if heard >= 8 -> decide_held
@if used_seal -> dawn_seal_only
@if used_memo -> dawn_memo_only
@if used_chart_all -> dawn_chart_only
-> dawn_no_case

=== decide_held
@set held 1
@if used_memo -> decide_held_memo
SCONCE (firm): Never mind the kettle. We hold, and fly this afternoon in the warm.
-> decide_held_mine

=== decide_held_memo
SCONCE (firm): I was told, in writing, and I signed it. We hold, and fly this afternoon in the warm.
-> decide_held_mine

=== decide_held_mine
SCONCE (small): They'll be disappointed in me. Disappointed and safe. I can live with that.
-> END

# Each way of falling short gets its honest reason, which is also the hint for next time.
# In play only dawn_chart_only is reached (the test left unfinished); the other three follow a
# clock that was already out at a choice.
=== dawn_chart_only
SCONCE (worried): Your chart worries me. But charts get argued both ways.
SCONCE: I needed to see the cold do it, with that test joint, here on the table.
-> dawn

=== dawn_seal_only
SCONCE (worried): That seal will keep me up. But one cup is one seal. I needed every flight.
-> dawn

=== dawn_memo_only
SCONCE (worried): My own initials will keep me up. But one memo is one worry. I needed every flight.
-> dawn

=== dawn_no_case
SCONCE (tired): The kettle's boiled, and nobody has shown me otherwise.
-> dawn

=== dawn
@set held 0
SCONCE (firm): We go at dawn. Tallow, thank you for telling me. Please keep telling me.
-> END

# Instead of the meeting: dawn came first. The game plays launched next.
=== too_late
@set held 0
TALLOW (small): Dawn got here before the meeting did. Never mind. There's still the tower.
-> END


# ---------------------------------------------------------------- 4a. held: the afternoon

=== held
@backdrop pad afternoon
@title The afternoon
GAUGE (glad): Two in the afternoon, plus thirteen at the pad. A lovely ordinary day.
VOTIVE (calm): Long Lantern, all three aboard. Watch us go, apprentice.
@if crew_friend == 1 -> held_ember
@if crew_friend == 2 -> held_moss
-> END

=== held_ember
EMBER (glad): My tag's gone soft in the warm. I don't mind a bit!
-> END

=== held_moss
MOSS (calm): Warm seals for my last one. That's a kindness, apprentice.
-> END

=== radio_liftoff_held
TALLOW (glad): Seals warm and happy. Look at her climb.
VOTIVE: Leaning over now. All steady.
-> END

=== radio_orbit_held
VOTIVE (glad): Orbit. The Long Lantern is in orbit.
TALLOW (proud): Worth the wait.
-> END


# ---------------------------------------------------------------- 4b. launched: the dawn
# Tallow puts you on the pad's abort switch: you know what a cold joint does (you flew it, or
# read it in the memo).

=== launched
@backdrop pad dawn
@title Dawn
@set abort_misses 0
GAUGE (small): Dawn. Minus four point nought.
TALLOW (firm): You know what a cold joint does, so you're on the abort switch. If a booster leaks, {key:escape_tower} fires the escape tower.
VOTIVE (calm): All three aboard. You'll have three seconds, apprentice.
@if crew_friend == 1 -> launched_ember
@if crew_friend == 2 -> launched_moss
-> END

=== launched_ember
EMBER (bright): Tag's still on! See you from Europa, apprentice.
-> END

=== launched_moss
MOSS (calm): Last one. You mind the switch. I'll mind the rest.
-> END

# The leak comes a few seconds after liftoff and the window is short: one line each.
=== radio_liftoff_dawn
VOTIVE (calm): Off the pad. Watch the boosters.
-> END

=== radio_seal_leak
TALLOW (firm): That's the seal. {key:escape_tower}, now.
-> END

=== radio_abort_fired
VOTIVE (shaken): Tower's fired, we're clear! {key:parachute} for the chute.
-> END

# The crew pod's canopy, after the abort: nothing left to press, only to wait.
=== radio_abort_chute
VOTIVE (shaken): Chute's out! We're coming down under it.
TALLOW (firm): Nothing more to press. Let it bring you home.
-> END

=== radio_pod_down
VOTIVE (glad): Pod's down. Three flames, all lit.
TALLOW (small): All lit.
-> END

# The first miss goes back ten seconds, and Tallow says plainly it is the last chance. The second
# miss is the dawn launch's route (Beat.on_fail) to ending_lost: this knot still runs then (its
# @add counts), but the game clears its lines and cuts away before anything is seen.
=== radio_abort_missed
@add abort_misses 1
TALLOW (firm): Back ten seconds. There won't be another chance after this one.
TALLOW: Watch the booster. Plume, then {key:escape_tower}.
-> END


# ---------------------------------------------------------------- 5. endings
# Each ending has a line about the crew member the player wished luck (crew_friend), and the
# records route (searched) changes what Sconce and Tallow say in the held one.

=== ending_held
@backdrop pad night
NARRATOR: A few nights later, Europa lights up. The crew landed, and the sleeping moon woke.
@if crew_friend == 1 -> held_end_ember
@if crew_friend == 2 -> held_end_moss
-> held_end

=== held_end_ember
EMBER (glad): First flight, done! The tag is staying on my jar for good.
-> held_end

=== held_end_moss
MOSS (warm): Thirteen flights. That'll do. Somebody water my beans.
-> held_end

=== held_end
@if searched -> held_end_records
-> held_end_test

=== held_end_test
SCONCE (warm): Next time that shop is worried, I'll put the kettle on sooner.
TALLOW (proud): Good flying, apprentice. You hurried, so they didn't have to.
@ending held
-> END

=== held_end_records
SCONCE (warm): Next time that shop sends me a memo, I'll read it before I initial it.
TALLOW (proud): You found it in time, apprentice. You hurried, so they didn't have to.
@ending held
-> END

=== ending_pulled_away
@backdrop shop afternoon
NARRATOR: By the afternoon the crew are back in the shop, in blankets, being given a lot of tea.
VOTIVE (tired): The Long Lantern is gone. None of us is. That's the right way round.
@if crew_friend == 1 -> pulled_ember
@if crew_friend == 2 -> pulled_moss
-> pulled_end

=== pulled_ember
EMBER (small): My first flight was very short. I'm keeping the tag anyway.
-> pulled_end

=== pulled_moss
MOSS (tired): Not the last flight I had in mind. The beans won't mind.
-> pulled_end

=== pulled_end
SCONCE (small): You told me for years, Tallow. I heard the words, but I was in a hurry.
SCONCE: From now on, every chart shows every flight.
TALLOW (warm): The next one flies warm.
@ending pulled_away
-> END

# The crew is lost: the dawn launch's second missed abort (Beat.on_fail) cut away before anything
# was seen. Told afterwards, quietly: no detail of what happened, no blame on the apprentice, and
# the friend remembered by a small thing left behind. Sconce carries it.
# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== ending_lost
@backdrop shop afternoon
NARRATOR: Later the shop is quiet. The Long Lantern and her crew are not coming home.
@if crew_friend == 1 -> lost_ember
@if crew_friend == 2 -> lost_moss
-> lost_end

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== lost_ember
NARRATOR: Ember's spare first-flight tag is still on the bench. She brought two, in case.
-> lost_end

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== lost_moss
NARRATOR: Moss's tin of bean seeds is still on the windowsill, waiting for the garden.
-> lost_end

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== lost_end
GAUGE (small): Plus thirteen now. I keep writing it down.
TALLOW (small): This was never yours to carry, apprentice. It was decided before dawn.
SCONCE (small): By me. I said go, and I will carry it.
SCONCE: From now on, every chart shows every flight. And the next one flies warm.
@ending lost
-> END


# ---------------------------------------------------------------- credits
# The dedication is the only place in the story that names the real event. It stays one
# block of lines directly under the DEDICATION comment (no blank line inside it): the lint
# exempts exactly that block. Its words were approved by a person and are never changed without one.

=== credits
@backdrop pad night
# DEDICATION: wording approved by a person (2026-11-29); never change without a person
NARRATOR: This story is made up. Its lesson is not.
NARRATOR: It is dedicated to the seven crew of the Space Shuttle Challenger, lost on 28 January 1986.
NARRATOR: And to the engineers who warned about the cold the night before, and to everyone who speaks up when it is hard to.
-> END
