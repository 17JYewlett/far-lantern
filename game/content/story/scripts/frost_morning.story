# frost_morning.story: story 1, Frost Morning. Under five minutes, against DAWN IN 02:30.
#
# The beats (docs/STORY.md) and where the game starts each one:
#   1. shop                 the seal and the job; the clock is set (it runs only in flight)
#   2. (the cold-soak flight)
#                           radio_liftoff, radio_above_air, radio_chute_open, radio_landed_ok,
#                           radio_landed_far, radio_too_fast, radio_crashed, radio_dawn_warning
#   3. meeting              the case; leaves "held" at 1 (wait) or 0 (go at dawn)
#      too_late             instead of the meeting, when dawn comes first; launched follows it
#   4a. held                the afternoon pad; then radio_liftoff_held, radio_orbit_held
#   4b. launched            the dawn pad; then radio_liftoff_dawn, radio_seal_leak,
#                           radio_abort_fired, radio_chute_open, radio_pod_down,
#                           radio_abort_missed (and radio_abort_hint after two misses)
#   5. ending_held or ending_pulled_away, then credits
#
# Evidence: the director sets stiff_seal when the canister comes home safely (the
# script never adds it). Gauge brings chart_damaged and chart_all to the meeting.
#
# Numbers said aloud must agree with game/content/story/tuning.py and evidence.py:
#   DAWN IN 02:30 in the shop, held there (the clock runs only in flight), so Gauge says
#   "two and a half minutes"; radio_dawn_warning says "under a minute" (CLOCK_WARN_S is
#   60 s and it can play late);
#   minus 4 at dawn, plus 13 in the afternoon; under 6 m/s for the canister and the pod
#   (the 200 m from the pad is left to the objective panel); three seconds to fire the
#   tower (ABORT_WINDOW_S); a missed abort goes back 10 s; twelve flights on the chart,
#   every one under plus 19 damaged, the warm damaged one at plus 24.
# Keys said aloud match game/scenes/flight_controls.py: Space lights the engine, C the
# chute, E the escape tower, R flies again. The afternoon launch is watched (autopilot).
# The format and the voice guide: game/content/story/README.md.
# Check it: .venv/bin/python tools/story_lint.py

# ---------------------------------------------------------------- 1. the shop

=== shop
@backdrop shop night
@title Frost Morning
@set held 0
@set abort_misses 0
NARRATOR: At dawn the Long Lantern flies, on the coldest morning anyone can remember.
TALLOW: Ah, new hands. That's what we call apprentices. None of us has hands.
@demo seal_squeeze
TALLOW: Squeeze a seal and let go. It springs back into the joint before the fire can.
YOU: And if it's too slow?
TALLOW (worried): Then the fire finds it. Cold slows it, I think. I need proof by dawn.
@demo off
GAUGE (bright): Dawn in two and a half minutes, at minus four point nought. The nought is important to me.
@backdrop test_pad night
TALLOW: Take this seal above the air, where it's colder than dawn. Space, then C for the chute.
-> END


# ---------------------------------------------------------------- 2. radio: the cold-soak flight
# The pilot is flying while these show. Short, and each one says what to do next.

=== radio_liftoff
TALLOW: Straight up is fine. Straight up comes straight down.
-> END

=== radio_above_air
GAUGE (bright): Above the air! Colder than my best thermometer.
TALLOW: C for the chute, if you haven't. It opens on the way down.
-> END

# Plays for the canister and for the crew pod alike.
=== radio_chute_open
GAUGE: Chute's open. Under six metres a second, please.
-> END

=== radio_landed_ok
TALLOW (glad): Down soft and close. Bring it in, quick.
-> END

=== radio_landed_far
TALLOW: Safe, but too far to walk before dawn. R to fly again.
-> END

=== radio_too_fast
TALLOW (worried): Bit of a thump. C sooner next time. R to fly again.
-> END

=== radio_crashed
TALLOW (calm): Puff of smoke. That's all right. R strikes a match.
-> END

=== radio_dawn_warning
GAUGE (worried): Under a minute to dawn! Bring it home, quick.
-> END


# ---------------------------------------------------------------- 3. the meeting

=== meeting
# THE SCORE. Each thing shown adds to "heard". Sconce decides as soon as the seal and
# the full chart have both been shown, or when the kettle boils after three things.
# heard >= 8 holds the launch. Gauge always brings both charts; the seal is the
# director's stiff_seal, earned by bringing the canister home safely.
#
#   move                                    needs            heard   knot
#   squeeze the seal in meltwater           ev_stiff_seal     +4     show_seal
#   the chart of every flight               nothing           +4     show_chart_all
#   the usual chart, damaged flights only   nothing           -1     show_chart_damaged (the trap)
#   ...both charts shown, either order      (the full chart   +1     chart_all_answer, trap_answered
#                                            answers the warm dot)
#   ask Tallow                              nothing           +1     ask_tallow
#
#   seal and full chart, in any order, with or without one other move first:
#                                           8 or 9            held
#   seal and two others, no full chart:     4                 not held (dawn_seal_only)
#   full chart and two others, no seal:     5                 not held (dawn_chart_only)
#   without the seal at all:                at most 5         not held
# Every variable the meeting uses is reset here, so a replay starts clean.
@backdrop meeting night
@set heard 0
@set held 0
@set shown 0
@set used_seal 0
@set used_chart_all 0
@set used_chart_damaged 0
@set used_tallow 0
@evidence add chart_damaged
@evidence add chart_all
SCONCE (tired): The whole planet will be watching. When the kettle boils, I decide. Give me a reason I can say out loud.
-> table

=== table
* Squeeze the seal and drop it in meltwater -> show_seal @if ev_stiff_seal and not used_seal
* Show Gauge's chart of every flight -> show_chart_all @if not used_chart_all
* Show the usual chart of damaged flights -> show_chart_damaged @if not used_chart_damaged
* Ask Tallow to speak -> ask_tallow @if not used_tallow

# Strong: the demonstration nobody can argue with.
=== show_seal
@set used_seal
@add heard 4
@add shown 1
@demo seal_cup
NARRATOR: You squeeze the seal and drop it in meltwater. It stays squashed.
SCONCE (small): Oh.
TALLOW: A slow seal is a late seal. The fire won't wait for it.
-> decide_check

# Strong: every flight, warm and cold.
=== show_chart_all
@set used_chart_all
@add heard 4
@add shown 1
@show chart_all
GAUGE (bright): Twelve flights. Every one under plus nineteen came back sooty or worse.
@if used_chart_damaged -> chart_all_answer
YOU: And launch morning is minus four. Right off the cold end.
-> decide_check

# After the trap, Sconce answers the warm dot out loud, so the point comes back.
=== chart_all_answer
@add heard 1
SCONCE (worried): There's my warm morning. The only one. And dawn is off the cold end.
-> decide_check

# The trap: only the damaged flights. Sconce is right about the warm dot.
=== show_chart_damaged
@set used_chart_damaged
@add heard -1
@add shown 1
@show chart_damaged
SCONCE (firm): Plus twenty-four, scorched. A warm morning. So it's not the cold.
@if used_chart_all -> trap_answered
TALLOW (small): That chart only shows the bad days.
-> decide_check

=== trap_answered
@add heard 1
SCONCE: Though your other chart says it's the only warm one. Fair.
-> decide_check

# Weak: experience. This is where "it worked last time" gets said.
=== ask_tallow
@set used_tallow
@add heard 1
@add shown 1
TALLOW: Twelve flights, and every one came home. It worked last time. That's what worries me.
-> decide_check

=== decide_check
@if used_seal and used_chart_all -> decide
@if shown >= 3 -> kettle_boils
-> table

=== kettle_boils
NARRATOR: The kettle clicks off.
-> decide

=== decide
@if heard >= 8 -> decide_held
@if used_seal -> dawn_seal_only
-> dawn_chart_only

=== decide_held
@set held 1
SCONCE (firm): Never mind the kettle. We hold, and fly this afternoon.
SCONCE (small): They'll be disappointed. Disappointed and safe. I can live with that.
-> END

# Each way of falling short gets its honest reason, which is also the hint for next time.
=== dawn_seal_only
SCONCE (worried): That seal will keep me up. But one cup is one seal. I needed every flight.
-> dawn

=== dawn_chart_only
SCONCE (worried): Charts get argued both ways. I needed to see it happen, here on the table.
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

=== launched
@backdrop pad dawn
@title Dawn
@set abort_misses 0
GAUGE (small): Dawn. Minus four point nought.
VOTIVE (calm): Apprentice, the escape tower is yours.
TALLOW (firm): If the seal goes, a plume shows at a booster. Three seconds to press E. Then C for the chute.
-> END

# The leak comes a few seconds after liftoff and the window is short: one line each.
=== radio_liftoff_dawn
VOTIVE (calm): Off the pad. Watch the boosters.
-> END

=== radio_seal_leak
TALLOW (firm): That's the seal. E, now.
-> END

=== radio_abort_fired
VOTIVE (shaken): Tower's fired, we're clear! C for the chute.
-> END

=== radio_pod_down
VOTIVE (glad): Pod's down. Three flames, all lit.
TALLOW (small): All lit.
-> END

# A miss goes back ten seconds, never a loss. After two, a plainer hint.
=== radio_abort_missed
@add abort_misses 1
@if abort_misses >= 2 -> radio_abort_hint
TALLOW (calm): Not that time. Back ten seconds. Plume, then E.
-> END

=== radio_abort_hint
TALLOW (warm): E is the tower. See the plume, press E straight away.
-> END


# ---------------------------------------------------------------- 5. endings

=== ending_held
@backdrop pad night
NARRATOR: A few nights later, Corra the ice moon lights up. The crew have woken it.
VOTIVE (calm): Long Lantern, all well. Thank you for the afternoon.
SCONCE (warm): Next time that shop is worried, I'll put the kettle on sooner.
TALLOW (proud): Good flying, apprentice. You hurried, so they didn't have to.
@ending held
-> END

=== ending_pulled_away
@backdrop shop afternoon
NARRATOR: By the afternoon the crew are back in the shop, in blankets, being given a lot of tea.
VOTIVE (tired): The Long Lantern is gone. None of us is. That's the right way round.
SCONCE (small): You told me for years, Tallow. I heard the words, but I was in a hurry.
SCONCE: From now on, every chart shows every flight.
TALLOW (warm): The next one flies warm.
@ending pulled_away
-> END


# ---------------------------------------------------------------- credits
# The dedication is the only place in the story that names the real event. It stays one
# block of lines directly under the DRAFT comment (no blank line inside it): the lint
# exempts exactly that block.

=== credits
@backdrop pad night
TALLOW (warm): Thank you for playing, apprentice. And for flying the cold one.
# DRAFT: a person must review this wording before it ships
NARRATOR: This story is made up. Its lesson is not.
NARRATOR: It is dedicated to the seven crew of the Space Shuttle Challenger, lost on 28 January 1986.
NARRATOR: And to the engineers who warned about the cold the night before, and to everyone who speaks up when it is hard to.
-> END
