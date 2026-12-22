# io_eruption.story: Warm Ground. Under five minutes, against ERUPTION IN 03:00.
#
# Io, 2071, all invented: Saffron Camp, its crew of three, the ship Lark, the lander
# and the year. Nothing real but Io and Jupiter. The crew wear helmets with tinted
# visors, so nobody's face is ever described. The volcano beside the camp is the
# one Fenn calls Marmalade.
#
# Marmalade stands next door, 18 m past the camp (tuning.IO_VENT_FROM_CAMP_M), drawn
# in every camp backdrop and both flights, and she keeps to the clock: a lazy puff, a
# glow in the last minute, and at 00:00 her eruption. `erupts` ("The ground jumps")
# is that moment in the camp: the backdrop shakes. The escape endings and sheltered_air
# see her fountain from orbit (@backdrop marmalade); ending_ash keeps io_orbit at night.
#
# The beats (game/content/story/stories/io_eruption.py) and where the game starts each one:
#   1. call                 the rescue lander round Io; the clock is set (it runs only in flight)
#   2. (io_down)            radio_near_camp, radio_burn (the burn has begun: X when the touchdown
#                           mark reaches the camp, then a touch of W near the ground),
#                           radio_landed_ok; failures, each a retry: radio_landed_far,
#                           radio_too_fast, radio_crashed, radio_adrift; the camp passed in orbit
#                           is a retry too, by itself, with no radio line (the hint card);
#                           radio_erupts (the clock out in flight: ending_sheltered), or
#                           radio_erupts_landed to a lander already touching down (@set grounded)
#   3. camp                 two choices that carry: Fenn's data case ("Go, Fenn": @spend 40,
#                           case 1; "Leave it": case 0) and the way up ("Straight up through the
#                           ash": plume 1, three quarters of a tank; "Fill up. Round the plume":
#                           @spend 30, a full tank). A spend that runs the clock out goes to
#                           erupts, then ending_sheltered. The boarding demo; Hale's warning:
#                           no second go
#   4. (io_up)              the climb, taught one plate at a time, Hale talking it through:
#                           radio_up_start (the camp's last fuel; plume picks the line; W until
#                           it lifts), radio_liftoff (case picks the line; W on to 25%),
#                           radio_up_power (lean a little), radio_up_leaning (X at HIGH 40),
#                           radio_up_off_stall (X now), radio_up_coasting (the nose turns
#                           sideways by itself; W at the top), radio_up_top_stall, radio_orbit;
#                           retries: radio_landed_back, radio_adrift_up; radio_erupts_below (the
#                           clock out on the climb: it does not stop it). After two missed climbs
#                           the hint card offers "Let Hale fly it": radio_up_hale_flies, and the
#                           crew fly it up (the same radio_orbit, the same ending). A crash cuts
#                           away to ending_ash before the impact (no radio line plays); the engine
#                           knocked off (a tip, a hard set-down) is a retry, the hint card's
#      the descent only     radio_warning (on the climb it would cut Hale's teaching short)
#   5. ending_lifted_data (case 1) or ending_lifted (case 0), each with Wren's line by plume
#      (wren_round, wren_ash); ending_sheltered (at_camp picks the start and the backdrop: the
#      lander in orbit, or the camp at night; grounded, from radio_erupts_landed, the lander just
#      down at the camp: sheltered_down; case gives Fenn a line in the tube); ending_ash,
#      the lost ending (wording approved by a person, 2026-11-30)
#
# Lark is the ship in high orbit, and her keeper: she sees the volcano from above, says the
# time, and fetches a lander that drifts off. In the lost ending she is the one who waits.
#
# Numbers said aloud must agree with game/content/story/tuning.py and the sim:
#   ERUPTION IN 03:00 in the call (CLOCK_S), held there, so Lark says "three minutes";
#   radio_warning says "under a minute" (CLOCK_WARN_S is 60 s); W to 25% when the camp is 30
#   metres off (the camp's plate shows the distance; flown in the sim, a burn begun 15 to 50 m
#   out, W to between 15 and 40 per cent, X when the mark reaches the camp, lands 8 to 30 m
#   short of it, 60 m with the X a second late); land within 100 m (IO_CAMP_RADIUS_M) under
#   5 m/s (IO_MAX_TOUCHDOWN); Fenn's
#   case is forty seconds (@spend 40, IO_CASE_KG of cargo on the climb) and the full tank
#   thirty (@spend 30); through the ash the climb has three quarters of a tank
#   (IO_PLUME_FUEL / IO_CLIMB_FUEL). The climb: the throttle stops at 25%
#   (IO_CLIMB_MAX_THROTTLE), X when HIGH reads 40 (IO_OFF_HIGH_M). Fenn's three years of
#   readings, Hale's last week and the ride due on Thursday are story facts. The endings never
#   name the run's time.
# Keys said aloud are key words ({key:ACTION}, game/input/actions.py). On the keyboard: W more
# throttle, A and D lean, X cuts the engine, R strikes a match (story_retry, on the hint card).
# Never Z and never Space in the descent: thrust to weight is 24, and a second of full power
# throws the lander out of Io's pull (adrift). On the climb the throttle stops at 25% (Flight.
# max_throttle): W, Z and Space all give 25%, and W is the one the plates name. The descent
# starts with the steering help on retrograde and the climb on hold (Flight.steering); after the
# climb's X it turns to PROGRADE by itself (game/scenes/story_climb.py), so the burn at the top
# goes sideways. The descent is taught on the camp's plate key by key, as the radio says
# (game/content/story/descent.py, tuning.DESCENTS["io_down"]): "Burn at 30 m out", W to 25%
# once the camp is 30 metres ahead, X as the touchdown mark reaches the camp, then below 25 m
# W when it would come down too fast, S when it would stop above the ground or hover, X at the
# ground. The climb's first step is "W  Until it ticks" (the "ease" plate), so nobody reaches
# for Space.
# The fuel gauge shows its warning colour from the start (12% and 9% of a big tank): the
# call and radio_up_start say it is enough ("nearly empty is plenty", "the camp's last fuel").
# The format and the voice guide: game/content/story/README.md ("Io story").
# Check it: .venv/bin/python tools/story_lint.py game/content/story/scripts/io_eruption.story

# ---------------------------------------------------------------- 1. the call

=== call
@backdrop io_orbit day
@title Warm Ground
@set case 0
@set plume 0
@set at_camp 0
@set grounded 0
NARRATOR: Io, 2071. Below you, a survey camp. Beside it, a volcano that has slept for years.
LARK (calm): Pilot, Lark here. The volcano is waking. Eruption in three minutes.
HALE (calm): Hale, at the camp. Three of us, and our ride isn't due till Thursday.
FENN (bright): She's called Marmalade. Three years I've listened to her. Isn't she wonderful?
LARK: Your gauge reads nearly empty. On Io, nearly empty is plenty.
WREN (small): Wren here, first posting. Please, never full power. It's a very small moon.
HALE: At 30 metres out, {key:throttle_up} to 25%. {key:cut_engine} when the touchdown mark reaches us.
-> END


# ---------------------------------------------------------------- 2. radio: down
# The pilot is flying while these show. Short, and each one says what to do next.

=== radio_near_camp
HALE: I see you. At 30 metres out, {key:throttle_up} to 25%.
-> END

# Plays as the low point first dips into the ground: the burn has begun.
=== radio_burn
HALE: Good. {key:cut_engine} when the touchdown mark reaches us.
WREN: Then a touch of {key:throttle_up} near the ground. Softly.
-> END

=== radio_landed_ok
HALE (glad): Down, and close. Doors open.
-> END

=== radio_landed_far
HALE: Too far to walk, with the ground like this. {key:story_retry} to try again.
-> END

=== radio_too_fast
WREN (worried): Hard bump! A touch of {key:throttle_up} near the ground, next time.
-> END

=== radio_crashed
HALE (calm): Puff of smoke. No harm done. {key:story_retry} to try again.
-> END

=== radio_adrift
LARK (calm): Off past Io's pull. I'll fetch you. {key:story_retry} to try again.
-> END

# The clock out in the descent: the director ends the flight, and ending_sheltered follows.
# radio_erupts to a lander in the air (it pulls up through the hold); radio_erupts_landed to one
# already touching down (the Trigger's airborne): it stays put, and the ending says so (grounded).
=== radio_erupts
LARK (firm): She's going. Pull up, pilot.
HALE (calm): Lava tube, everyone. Now.
-> END

=== radio_erupts_landed
@set grounded 1
LARK (firm): She's going. Stay put, pilot. Engine off.
HALE (calm): Lava tube, everyone. Now.
-> END


# ---------------------------------------------------------------- 3. the camp

=== camp
@backdrop camp day
@set at_camp 1
HALE (calm): Welcome to Saffron Camp. Lovely landing. We're coming aboard.
FENN (worried): Wait! My seismometer case. Three years of Marmalade, every tremble. It's in the far dome.
HALE: Forty seconds there and back, and heavy. Your call, pilot.
* Go, Fenn. Quickly. -> case_yes
* Leave it. We go now. -> case_no

=== case_yes
@spend 40
@set case 1
@if clock_out -> erupts
NARRATOR: Fenn bounds off to the far dome, and back, hugging a case.
-> way

=== case_no
@set case 0
FENN (small): Right. Goodbye, readings. She'll have to tell someone else.
-> way

=== way
HALE: Two ways up. Straight through the ash, now. Or thirty seconds to fill your tank, and round the plume.
* Straight up through the ash. -> way_ash
* Fill up. Round the plume. -> way_round

=== way_ash
@set plume 1
WREN (shaken): Through the ash. Right. I'm holding the handle.
@if case -> tight
-> aboard

=== tight
HALE (worried): With the case too, it's tight. Three quarters of a tank. Soft and steady.
-> aboard

=== way_round
@spend 30
@set plume 0
@if clock_out -> erupts
WREN (glad): The long way round. I did promise Mum I'd be careful.
-> aboard

=== aboard
@demo boarding
HALE (calm): All aboard. I'll talk you up, one step at a time.
HALE: Just never bring her down hard. With us aboard, there's no second go at that.
-> END

# A spend ran the clock out: the eruption comes first. The beat's on_out goes to ending_sheltered.
=== erupts
NARRATOR: The ground jumps. Marmalade is awake.
HALE (firm): Too late to lift. Everyone to the old lava tube. Now.
-> END


# ---------------------------------------------------------------- 4. radio: up
# The climb is taught the tutorial's way, in two burns, one plate at a time (stories/io_eruption.py):
# W until it lifts, W on to 25% (the cap stops it), lean a little, X at HIGH 40, coast to the top
# while the nose turns sideways by itself, then W just before the top (its plate shows then) until
# the orbit ticks. Hale talks it through, one step a line; the pilot is flying, so each line is
# short and says what to do next.

=== radio_up_start
@if plume -> radio_up_start_ash
HALE: A full tank, the camp's last fuel. Hold {key:throttle_up} until we lift.
-> END

=== radio_up_start_ash
HALE: Three quarters of the camp's last fuel. Hold {key:throttle_up} until we lift.
-> END

=== radio_liftoff
@if case -> radio_liftoff_case
HALE: We're up. Keep {key:throttle_up} on. She stops at 25% by herself.
-> END

=== radio_liftoff_case
HALE: Heavy with the case. Keep {key:throttle_up} on. She stops at 25%.
-> END

=== radio_up_power
HALE: That's 25%. Now lean a little, {key:steer_left} or {key:steer_right}.
-> END

=== radio_up_leaning
HALE: Good. Watch HIGH. When it reads 40, {key:cut_engine}.
-> END

=== radio_up_off_stall
HALE (firm): {key:cut_engine} now, pilot. HIGH is past 40.
-> END

=== radio_up_coasting
HALE: Engine off. The nose turns sideways by itself. Coast up.
HALE: Just before the top, {key:throttle_up}, and burn sideways.
-> END

# The nudge, if the top's W has not come IO_TOP_STALL_S after its plate: still before the top.
=== radio_up_top_stall
HALE (firm): Nearly at the top. {key:throttle_up} now, sideways.
-> END

=== radio_orbit
LARK (glad): I have you all. Orbit. The kettle's on.
-> END

=== radio_landed_back
HALE (calm): Back down, and safe. Deep breath. {key:story_retry} to go again.
-> END

=== radio_adrift_up
LARK (calm): Off past Io's pull. I'll fetch you all. {key:story_retry} to try again.
-> END

# "Let Hale fly it" (the hint card, after two missed climbs): the crew fly it up, and the pilot watches.
=== radio_up_hale_flies
HALE (calm): I have her, pilot. Hands off, and watch. Up in three.
-> END

# The clock out once the crew are aboard (on the ground or climbing): she erupts, and the climb goes on.
=== radio_erupts_below
FENN (bright): There she goes! Oh, look at her.
HALE (calm): Up and away, pilot. Gently.
-> END

# ... and while Hale flies it ("Let Hale fly it"): the pilot's hands are off, so Hale asks nothing of them.
=== radio_erupts_below_crew
FENN (bright): There she goes! Oh, look at her.
HALE (calm): Hold on, everyone. Up we go.
-> END


# ---------------------------------------------------------------- radio: either flight

=== radio_warning
LARK (calm): Under a minute till she goes. Keep going.
-> END


# ---------------------------------------------------------------- 5. endings

=== ending_lifted_data
@backdrop marmalade afternoon
@ending lifted_data
NARRATOR: Below you, Marmalade is awake at last. Fire and gold, where the camp was.
FENN (glad): Look at her go. And every tremble that led up to it is here in my lap.
HALE (warm): My last week on Io, and all three of us flying home. Thank you, pilot.
@if plume -> wren_ash
-> wren_round

=== ending_lifted
@backdrop marmalade afternoon
@ending lifted
NARRATOR: Below you, Marmalade is awake at last. Fire and gold, where the camp was.
FENN (small): Three years of her readings, under all that. Nobody will know what she said first.
HALE (warm): Then we come back and listen again, all three of us. Thank you, pilot.
@if plume -> wren_ash
-> wren_round

=== wren_round
WREN (glad): We went round her. Mum will love this bit.
-> END

=== wren_ash
WREN (shaken): We flew through a volcano. Let's not tell Mum.
-> END

=== ending_sheltered
@ending sheltered
@if at_camp -> sheltered_camp
-> sheltered_air

=== sheltered_air
@if grounded -> sheltered_down
@backdrop marmalade dawn
NARRATOR: Marmalade wakes before you are down. Fire and ash, all over the camp.
HALE (calm): Into the old lava tube, everyone. Circle up there, pilot. We'll wait.
-> sheltered_after

# She woke as the lander touched down (radio_erupts_landed: grounded): the pilot sits it out on the
# ground, so the backdrop is the camp (the lander standing there, Marmalade erupting next door), not
# the marmalade place (her from orbit, the lander beside her in the sky).
=== sheltered_down
@backdrop camp dawn
NARRATOR: Marmalade wakes as you touch down. Fire and ash, all over the camp.
HALE (calm): Into the old lava tube, everyone. Sit tight in the lander, pilot. We'll wait.
-> sheltered_after

=== sheltered_camp
@backdrop camp night
NARRATOR: In the old lava tube it is dark, and loud, and somehow cosy. All four of you.
WREN (small): I brought the biscuits. I always bring the biscuits.
@if case -> sheltered_case
-> sheltered_after

=== sheltered_case
FENN (glad): And her readings, right to the moment she woke.
-> sheltered_after

=== sheltered_after
NARRATOR: By morning she is quiet, and the camp is under the ash. Everyone is safe.
HALE (warm): Camps can be built again. Thank you, pilot.
-> END

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== ending_ash
@backdrop io_orbit night
@ending ash
NARRATOR: Later. High over Io, the Lark goes round, and round again.
NARRATOR: Below, the ash lies still over Saffron Camp. On the mast, a little light blinks on its battery.
LARK (small): Four bunks made up, and the kettle on. I'll leave a light on for them.
NARRATOR: Each time she passes over the camp, the Lark blinks her own light back.
-> END
