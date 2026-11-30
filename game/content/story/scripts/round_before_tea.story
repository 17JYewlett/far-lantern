# round_before_tea.story: the tutorial, Round Before Tea. About three minutes, against TEA IN 03:30.
#
# Your first flight, taught over the radio, in Frost Morning's world: Earth, the booster
# shop, Tallow and Gauge, some while before the Long Lantern flies. Every ending is kind.
#
# The beats (game/content/story/stories/round_before_tea.py) and where the game starts each one:
#   1. morning              the job; the clock is set (it runs only in flight). "What if I crash?"
#                           (crash) tells of Tallow's first flight, the duck pond. Then Gauge's
#                           dare (ready): "Just once round." (once) or "Twice round. Why not?"
#                           (twice: @set twice; morning sets it to 0 first). The dare carries: the
#                           radio_home line, the ending, and Tea First's lines (tea_dare) all follow it
#   2. (first_up)           one step a key: Space, A or D, X, T to PROGRADE, the full stop, Z.
#                           radio_liftoff, radio_leaning, radio_coasting_up, radio_prograde,
#                           radio_warp, radio_orbit; a stall helper for each step (radio_*_stall);
#                           radio_landed_back (an early X lands it back: R)
#  2b. (second_round)       only with the dare: once more round Earth, in the home flight's own
#                           orbit (the lap ends where first_home starts). Nothing to press; faster
#                           time gets it done sooner, and the clock counts real seconds.
#                           radio_again, radio_halfway (Gauge counting), radio_twice_round;
#                           radio_landed_back (came down: R)
#   3. (first_home)         T to RETRO, Z until the line dips, X, C, W to 20% below 40 m, land.
#                           radio_home (radio_home_twice after the dare), radio_retro, radio_burn,
#                           radio_coasting_down, radio_chute_open, radio_eased, radio_down,
#                           radio_too_fast; the stall helpers
#      any flight           radio_crashed, radio_tea_warning, radio_tea_poured (then ending_tea)
#   4. ending_twice (the dare done, down before the tea is poured), ending_home (once round,
#      down before the tea) or ending_tea (the tea came first; with the dare, tea_dare's lines)
#
# Every radio line helps you fly: it names the key for the next step, when it matters.
# The call-out for the step in hand shows the same key once it is due (before that, a plate
# with no key says what it waits for), so a line never only reads it out.
# A helper line (radio_*_stall) plays once a step's key has been due a few seconds and
# nobody pressed it; never while the nose comes round or the chute waits for the air.
#
# Numbers said aloud must agree with game/content/story/tuning.py and the sim:
#   TEA IN 03:30 in the morning (CLOCK_S), held there (the clock runs only in flight), so
#   Gauge says "three and a half minutes";
#   radio_tea_warning says "under a minute" (CLOCK_WARN_S is 60 s); Earth's air ends at 140
#   metres (atmo_height in SYSTEM, game/sim/system_gen.py), and above it nothing slows you
#   (Tallow says so in the morning); X when HIGH passes 240 (TEA_HIGH_POINT_M: the air's top
#   plus HIGH_POINT_CLEAR_M, so "well above the air"); the low point above 140 is an orbit;
#   "Halfway round" plays TEA_LAP_HALF_S sim seconds into the dare's lap (half the 280 m
#   orbit's 96 s, so halfway at any speed of time); Gauge's "you could go round twice and
#   still be home for tea" holds at 1x for a pilot as quick as the smoke's (47 s of flying
#   once round, 96 s more for the lap, inside 210 s), and easily with faster time;
#   W below 40 metres (EASE_ALT_M) until the box ticks at a throttle of 20 per cent
#   (EASE_THROTTLE); land under six metres a second (TEA_MAX_TOUCHDOWN).
#   The endings never name the run's time: the card shows it.
# Keys said aloud are key words ({key:ACTION}, game/input/actions.py), so a line says the
# player's own key or button. On the keyboard: Space lights the engine, A or D lean, X cuts
# the engine, T steps the steering help (HOLD, PROGRADE, RETRO, UP, OFF), the full stop key
# is faster time and the comma key slower, Z is full power, C the chute, W more throttle and
# S less, R strikes a match. A radio line stays within 72 characters with the longest pad
# words too ("Triangle" for Z, "D-pad down" for C). The faster time stops itself just before
# the high point (story_director.WARP_TO_HIGH_POINT), which radio_warp says. When the
# chute opens, the steering help goes to HOLD by itself (story_director.CHUTE_STEERING).
# The format and the voice guide: game/content/story/README.md.
# Check it: .venv/bin/python tools/story_lint.py

# ---------------------------------------------------------------- 1. the morning

=== morning
@backdrop pad day
@title Round Before Tea
@set twice 0
NARRATOR: One ordinary morning on Earth. In the booster shop, the kettle goes on.
TALLOW (warm): Your first flight. Once round Earth and home before the tea is poured.
GAUGE (bright): Tea in three and a half minutes. I timed the kettle. Twice.
TALLOW: Earth's air ends at 140 metres. Above it, nothing slows you.
TALLOW: I'll be on the radio, one key at a time.
* I'm ready. -> ready
* What if I crash? -> crash

=== crash
TALLOW (calm): Then it's a puff of smoke. {key:story_retry} strikes a match, and up you go.
TALLOW (warm): Mine came down in the duck pond. The ducks were very understanding.
-> ready

# Gauge's dare: the one choice that carries. Once round is the lesson as it always was.
=== ready
GAUGE (bright): By my chart, you could go round twice and still be home for tea.
* Just once round. -> once
* Twice round. Why not? -> twice

=== once
TALLOW: Once is plenty. Off you go, then.
-> END

=== twice
@set twice
GAUGE (glad): Splendid. I'll count you round.
-> END


# ---------------------------------------------------------------- 2. radio: up and round
# The pilot is flying while these show. Short, and each one says what to do next.

=== radio_light_stall
TALLOW: {key:stage} lights the engine. Whenever you're ready.
-> END

=== radio_liftoff
TALLOW: Up she goes. Hold {key:steer_left} or {key:steer_right} until the box ticks.
-> END

=== radio_lean_stall
TALLOW: Hold {key:steer_left} or {key:steer_right}. Let go when the box ticks.
-> END

# Said at the lean's tick, so the X call-out never stands alone: keep burning first.
=== radio_leaning
GAUGE (bright): Keep it burning. {key:cut_engine} when HIGH passes 240, well above the air.
-> END

# Plays only once HIGH is past 240 and the engine is still burning.
=== radio_off_stall
GAUGE: {key:cut_engine}, now. HIGH is past 240.
-> END

=== radio_coasting_up
TALLOW: Coasting up. Now {key:sas}, until it says PROGRADE.
-> END

=== radio_prograde_stall
TALLOW: {key:sas} steps round the steering help. Stop at PROGRADE.
-> END

=== radio_prograde
TALLOW: Nose on the path. {key:warp_faster} speeds up time.
-> END

=== radio_warp_stall
GAUGE: {key:warp_faster}, for faster time. {key:warp_slower} slows it.
-> END

=== radio_warp
GAUGE: Time slows itself near the top. Then {key:full_throttle}, until LOW passes 140.
-> END

# Plays only at the top, with no Z yet.
=== radio_orbit_stall
TALLOW: {key:full_throttle} now, flat out, until LOW passes 140.
-> END

# One line: the flight moves on 2.5 s after the tick, so a second line would never show.
=== radio_orbit
TALLOW (glad): Round you go. Low point above 140 metres: that's an orbit.
-> END

=== radio_landed_back
TALLOW (calm): Back on the ground. That's all right. {key:story_retry} strikes a match.
-> END


# ---------------------------------------------------------------- 2b. radio: the dare, once more round
# Only with the dare (twice). It starts in the home flight's orbit, engine off: nothing to press.
# The clock counts real seconds here too, so faster time is how the dare beats the tea.

=== radio_again
TALLOW: Round again, then. She goes round by herself.
GAUGE (bright): {key:warp_faster} for faster time. The tea won't wait.
-> END

# TEA_LAP_HALF_S sim seconds in: half the orbit's period, so halfway round at any speed of time.
=== radio_halfway
GAUGE: Halfway round. I'm counting. So is the kettle.
-> END

# One line: the flight moves on 2.5 s after the tick, and radio_home_twice follows.
=== radio_twice_round
GAUGE (glad): And that's two. I've written it down.
-> END


# ---------------------------------------------------------------- 3. radio: home for tea

=== radio_home
@if twice -> radio_home_twice
TALLOW: Round once. Now home. {key:sas} until it says RETRO, for braking.
-> END

=== radio_home_twice
TALLOW: Twice round. Now home. {key:sas} until it says RETRO, for braking.
-> END

=== radio_retro_stall
TALLOW: {key:sas} steps round the steering help. Stop at RETRO.
-> END

# The step ticks once the nose has come round to RETRO (steps.STEER_ALIGN_DEG): burning before
# then throws the rocket up instead of down.
=== radio_retro
TALLOW: Nose round. Now {key:full_throttle}, until the line dips.
-> END

=== radio_burn_stall
TALLOW: {key:full_throttle} for full power. Watch the line dip.
-> END

=== radio_burn
TALLOW: That's it. {key:cut_engine}, engine off.
-> END

=== radio_cut_stall
TALLOW: {key:cut_engine}, engine off. Then {key:parachute} for the chute.
-> END

=== radio_coasting_down
GAUGE: {key:parachute} for the chute. It opens itself once you're in the air.
-> END

# Plays only if C has not been pressed: once armed, the chute waits for the air by itself.
=== radio_chute_stall
GAUGE: {key:parachute} for the chute, please. It opens itself in the air.
-> END

# The chute alone comes down a little too hard for the legs: a touch of throttle low down lands it.
=== radio_chute_open
TALLOW: Chute's out, and she hangs straight.
GAUGE: Below 40 metres, {key:throttle_up} until the box ticks. Then let go.
-> END

=== radio_ease_stall
TALLOW: {key:throttle_up} now, gently. Until the box ticks.
-> END

=== radio_eased
GAUGE (bright): Let go of {key:throttle_up}. Under six metres a second, please.
-> END

=== radio_down
TALLOW (glad): Down, and gently. Just in time for the pot.
-> END

=== radio_too_fast
TALLOW (worried): Bit of a thump. {key:throttle_up} below 40 metres next time. {key:story_retry} to fly again.
-> END


# ---------------------------------------------------------------- radio: any flight

=== radio_crashed
TALLOW (calm): Puff of smoke. That's all right. {key:story_retry} strikes a match.
-> END

=== radio_tea_warning
GAUGE (worried): Under a minute till the tea is poured.
-> END

=== radio_tea_poured
TALLOW (warm): That's the tea poured. Leave her there and come in.
-> END


# ---------------------------------------------------------------- 4. endings, best first

# The dare done, and down before the tea is poured.
=== ending_twice
@backdrop shop day
@ending twice
NARRATOR: Back in the booster shop, Tallow pours the tea. Gauge pins up a new chart.
GAUGE (glad): Twice round, and home before the pot. Exactly as my chart said.
TALLOW (warm): Showing off, on a first flight. Very good showing off, mind.
TALLOW: Quick is good. Quick and careful is better. That was both.
-> END

=== ending_home
@backdrop shop day
@ending home
NARRATOR: Back in the booster shop, Tallow pours the tea.
TALLOW (warm): Once round and home again. That's a proper first flight.
GAUGE (glad): And the tea is exactly the right colour. I have a chart.
TALLOW: Drier than my first, too. The ducks still talk about it.
TALLOW: There's a big launch coming. We'll want steady flyers.
-> END

=== ending_tea
@backdrop shop day
@ending tea
NARRATOR: The kettle clicks off. Tallow pours, and leaves one cup on the side.
TALLOW (warm): Come in and have a cup. We'll finish after.
@if twice -> tea_dare
GAUGE: I'm keeping yours warm. I'll check it every minute.
TALLOW: Nobody flies well on an empty cup.
-> END

# Tea First after the dare: Gauge owns the hopeful chart, and nobody minds.
=== tea_dare
GAUGE (small): My chart was a little hopeful. I'm keeping yours warm.
TALLOW: Twice round can wait. Nobody flies well on an empty cup.
-> END
