# red_dust.story: story 2, Red Dust. Under five minutes, against STORM IN 03:45.
#
# Mars, 2042, all invented: the base, its crew and the year. Not based on any real
# mission, agency, company or person. The crew wear helmets with tinted visors, so
# nobody's face is ever described.
#
# The beats (docs/STORY.md; stories/red_dust.py BEATS) and where the game starts each one:
#   1. call                 the rescue lander in orbit; the clock is set (it runs only in flight)
#   2. (down)               radio_deorbit, radio_deorbit_chute, radio_chute_open, radio_near_base, radio_landed_ok,
#                           radio_landed_far, radio_too_fast (both just lines: hop closer, or
#                           set down again, or R), radio_crashed. A soft landing away from the base
#                           ends the flight (Beat.on_off_target) and goes to far
#   2a. far                 down safe, a long way out: hop over, or wait while they walk (walked)
#   2b. (hop)               the same lander, from where it stands: radio_hop_lift, radio_hop_lean,
#                           radio_hop_cut, radio_landed_ok, radio_hop_far, radio_too_fast, radio_crashed
#   2c. walk                the crew walk over: two @spend of the storm clock; the storm can catch them
#   3. boarding             the boarding demo; the one thing more (cargo), then Pip's rock (took_rock)
#   4. (up)                 radio_liftoff (radio_liftoff_heavy with the engine), radio_orbit
#      any flight           radio_storm_warning, radio_storm_hits; radio_earth_late (down and up)
#   5. ending_rescued       in orbit before the storm (what came and what stayed: rescued_*)
#      ending_apart         the storm came between you: the walkers caught (walk_caught), or the storm
#                           in the hop (far_storm, the far scene opened with the clock out, is only a
#                           guard: a far landing with the clock out goes to ending_snug, and scenes hold it)
#      ending_snug          the storm came first: before you landed, or on the climb
#      ending_silence       the climb crashed (Beat.on_fail): the crew are lost, told gently, never shown
#
# MISSION is Earth, always twenty minutes behind: everything it says answers something
# that is already over. That is the joke and the point: nobody can help you be fast.
#
# Variables: took_rock (Pip's rock came), earth_late (which late message plays), walked (1: they
# walked, 0: you hopped), cargo (the one thing more: 1 Juno's engine, 2 Pip's samples, 3 the spare
# tank; 0 not chosen). call resets them all. The climb reads cargo (Flight.loadouts in
# stories/red_dust.py: the engine and the samples add weight, the tank more fuel).
#
# Numbers said aloud must agree with game/content/story/tuning.py:
#   STORM IN 03:45 in the call, held there (the clock runs only in flight), so the narrator
#   says "under four minutes" and Rhee "You've got under four" (Pip's rock is named after
#   it, "Four Minutes"); land within 100 m of
#   the base, under 5 m/s; radio_storm_warning says "under a minute" (CLOCK_WARN_S is 60 s
#   and it can play late); Earth's delay is twenty minutes (story fact). The endings never
#   name the run's time: the card shows it.
#   Mars's air ends 90 metres up (atmo_height in RED_DUST, game/sim/system_gen.py).
#   The walk takes "a minute and a half" of storm clock (Rhee, in far): its two @spend 45
#   add up to tuning.WALK_S (90 s). "A few hundred metres" (ending_apart) is the far landings'
#   usual distance (on_off_target needs over 100 m; the smoke's comes down about 530 m out).
# Keys said aloud are key words ({key:ACTION}, game/input/actions.py): Z full power, X cuts
# the engine, C the chute, W more throttle, A and D lean, T the steering help, R tries again.
# The descent starts with the steering help already on retrograde (story_director.START_STEERING),
# so the call only says when to burn and when to stop. The hop starts on "hold" (Flight.steering),
# so it says lean, cut, then T to RETRO and W to brake. What the lines point at is drawn by
# _landing_guide in game/scenes/story_overlay.py, for every landing step with a site (the
# descent and the hop): a dashed purple line, the way down from orbit to the base; a purple
# beacon standing on the base; and the touchdown mark, a cross where the predicted path meets
# the ground (pale, in a purple diamond, once it is within 100 m of the base).
# Flown in the sim: full power with the base 10 to 30 degrees ahead (200 to 600 m on the
# base's plate), X the moment the mark reaches the base, C, then W in the air: down within
# about 60 m. Burning much earlier lands short (a hop or a walk), much later cannot stop in time.
# A hop of 100 to 950 m, cut when the path meets the base and braked on RETRO, takes 20 to 60 s
# and lands within 35 m. The climb starts on "hold", with the lander's tanks as it landed
# (tuning.CLIMB_FUEL, or TANK_FUEL with the spare tank), which the boarding lines say.
# The format and the voice guide: game/content/story/README.md.
# Check it: .venv/bin/python tools/story_lint.py

# ---------------------------------------------------------------- 1. the call

=== call
@backdrop orbit day
@title Red Dust
@set took_rock 0
@set earth_late 0
@set walked 0
@set cargo 0
NARRATOR: Mars, 2042. Your lander took six months to get here. The storm on the ridge will take under four minutes.
RHEE (calm): Lander, this is Base. Three of us, and one ascent engine that won't light.
JUNO (bright): I took it apart. It's lovely inside. It still won't light.
MISSION: Base, this is Earth. A quiet week on the forecast. Enjoy it!
PIP (small): That's Earth. Twenty minutes behind. They don't know yet, do they?
RHEE: They'll know in twenty. You've got under four. When the base is just ahead, {key:full_throttle} for full power.
JUNO: The purple line shows the way down. {key:cut_engine} when the touchdown mark reaches the base.
-> END


# ---------------------------------------------------------------- 2. radio: down
# The pilot is flying while these show. Short, and each one says what to do next.

# Plays as the low point first dips into the air: the burn has begun, and the mark is far ahead.
=== radio_deorbit
RHEE: Keep burning. {key:cut_engine} when the touchdown mark reaches the base.
-> END

# Plays as the engine is first cut after radio_deorbit (the X after the burn), as the plate turns to the
# chute's key; never on a cut in orbit before it (a burn begun far too early, stopped on its own X plate).
# Played on the end of radio_deorbit, it came after the chute and with the W plate.
=== radio_deorbit_chute
JUNO: Then {key:parachute} for the chute. Thin air, and only 90 metres of it.
-> END

# The air is thin: the chute helps, the engine does the rest.
=== radio_chute_open
JUNO (bright): Chute's out! It can't do it alone. {key:throttle_up} to brake on the engine.
-> END

=== radio_near_base
RHEE: I see you. Within a hundred metres, under five a second.
-> END

# The descent's and the hop's: down by the base.
=== radio_landed_ok
RHEE (glad): Down, and close. Hold the door. We're coming.
-> END

# Down away from the base. Soft: the flight ends here and the far scene asks (hop or walk);
# a little hard: the flight goes on, so the line still offers a hop (no key: R does nothing in the
# soft landing's hold).
=== radio_landed_far
RHEE: Down, but a long way from us. A hop would bring you closer.
-> END

=== radio_too_fast
JUNO (worried): Hard bump! Hop up and land softer, or {key:restart} to try again.
-> END

=== radio_crashed
RHEE (calm): Big puff of dust. No harm done. {key:story_retry} to try again.
-> END


# ---------------------------------------------------------------- 2a. down, a long way out

=== far
@backdrop far day
@if clock_out -> far_storm
RHEE (calm): Down safe, but past the ridge. The beacon says how far.
JUNO (bright): Hop over to us, or we walk to you. Walking's good for the legs.
RHEE: On foot, a minute and a half. A hop is quicker, if you land it.
* Hop over to them. -> hop_go
* Wait. They'll walk to you. -> walk_go

=== hop_go
@set walked 0
RHEE: Gently does it. We'll watch from the window.
-> END

=== walk_go
@set walked 1
RHEE (warm): Suits on, everyone. Pilot, keep the door warm.
-> END

# A guard, never reached in play: the far scene opened with the clock already out (then ending_apart).
# A far landing as the clock runs out goes to down's on_out (ending_snug) first, and scenes hold the clock.
=== far_storm
RHEE (calm): That's the storm. Stay in the lander, pilot. We'll call.
-> END


# ---------------------------------------------------------------- 2b. radio: the hop
# The same lander, standing where it came down; the steering help on hold.

=== radio_hop_lift
RHEE: Hold {key:throttle_up} to lift, gently. Then lean towards the beacon.
-> END

=== radio_hop_lean
JUNO: {key:cut_engine} when the touchdown mark reaches the base.
-> END

=== radio_hop_cut
RHEE: Now {key:sas} until RETRO, and {key:throttle_up} to set down soft.
-> END

=== radio_hop_far
RHEE: Closer, not close. Hop again, or {key:restart} to start over.
-> END


# ---------------------------------------------------------------- 2c. the walk
# Story time passing while they walk: each @spend takes storm clock (the decal shows the drop).
# Landed far early, they make it; slow (a crash or two first), the storm catches them.

=== walk
@backdrop far day
NARRATOR: Three helmets leave the airlock and set off, pulling a loaded sledge.
@spend 45
PIP (small): Two hundred steps. Two hundred and one. Two hundred and two.
JUNO (bright): Pip, if you count all the way there, I'm carrying you.
@if clock_out -> walk_caught
@spend 45
@if clock_out -> walk_caught
-> walk_there

=== walk_there
RHEE (calm): I can see the lander. Three of us, all counted.
NARRATOR: Three dusty helmets wave at your window.
-> END

=== walk_caught
NARRATOR: The ridge goes dark. The dust comes down like a curtain.
RHEE (calm): Back to the base, all of us. Pilot, stay in the lander. We'll call.
-> END


# ---------------------------------------------------------------- 3. boarding

# After the walk the lander still stands where it came down, a long way out; else it is at the base.
=== boarding
@if walked -> boarding_far
@backdrop base day
-> boarding_ask

=== boarding_far
@backdrop far day
-> boarding_ask

=== boarding_ask
@demo boarding
RHEE (calm): We can lift three of us and one thing more. Engine, samples, or our spare tank.
JUNO: My engine. Fix it at home, and the base flies again next season.
PIP (small): Or my samples. My whole first year.
* Juno's engine. It's heavy. -> cargo_engine
* Pip's year of samples. -> cargo_samples
* The spare tank. More fuel. -> cargo_tank

=== cargo_engine
@set cargo 1
JUNO (glad): Thank you. She's heavy, so climb tidy.
-> rock

=== cargo_samples
@set cargo 2
PIP (glad): A whole year, coming home! Thank you.
-> rock

=== cargo_tank
@set cargo 3
RHEE (warm): The careful choice. The rest can wait for next season.
-> rock

=== rock
PIP (small): And my first rock! Can it come?
* Bring the rock. -> rock_yes
* No time, Pip! -> rock_no

=== rock_yes
@set took_rock 1
PIP (glad): Thank you! I've named it Four Minutes.
-> aboard

=== rock_no
@set took_rock 0
PIP: Fair. Bye, rock. You were a good rock.
-> aboard

=== aboard
RHEE (calm): Three aboard, all counted. Go.
-> END


# ---------------------------------------------------------------- 4. radio: up

=== radio_liftoff
RHEE: Lean over early, burn sideways. Orbit's above the storm.
@if cargo == 1 -> radio_liftoff_heavy
-> END

=== radio_liftoff_heavy
JUNO (worried): She's heavy with my engine. Don't waste a drop.
-> END

=== radio_orbit
RHEE (glad): Orbit. Four aboard, all counted.
JUNO (bright): Someone tell Earth. In twenty minutes, they'll know.
-> END


# ---------------------------------------------------------------- radio: any flight

=== radio_storm_warning
RHEE (calm): Under a minute to the storm. Keep going.
-> END

=== radio_storm_hits
JUNO (shaken): That's the storm. I'd hold on to something.
RHEE (calm): We sit it out. Storms pass.
-> END

# Earth's messages arrive twenty minutes late. Each one plays once; then the joke rests.
=== radio_earth_late
@add earth_late 1
@if earth_late >= 3 -> radio_earth_static
@if earth_late == 2 -> radio_earth_later
MISSION: Base, this is Earth. Please check your ascent engine.
JUNO: Thanks, Earth. We did. It's lovely inside.
-> END

=== radio_earth_later
MISSION: Lander, this is Earth. Welcome to Mars. Take your time!
RHEE: Please don't.
-> END

=== radio_earth_static
PIP: Earth again. They're still catching up.
-> END


# ---------------------------------------------------------------- 5. endings
# Every ending says what came and what stayed (cargo), and the rock's line if it came.

=== ending_rescued
@backdrop orbit day
@ending rescued
NARRATOR: Below you, the storm tucks the base in like a red blanket. Up here, the sun is out.
MISSION: Base, this is Earth. A storm is coming! Please leave as soon as you can.
JUNO (glad): Will do, Earth.
RHEE (warm): Counted again, to be sure. Still four. Thank you, pilot.
@if cargo == 1 -> rescued_engine
@if cargo == 2 -> rescued_samples
-> rescued_tank

=== rescued_engine
JUNO (glad): And my engine. I'll mend it at home. Sorry, Pip: your samples wait.
-> rescued_rock_q

=== rescued_samples
PIP (glad): And a whole year of samples! Juno's engine minds the base for now.
-> rescued_rock_q

=== rescued_tank
RHEE (calm): Fuel to spare, as planned. The engine and the samples wait for next season.
-> rescued_rock_q

=== rescued_rock_q
@if took_rock -> rescued_rock
-> END

=== rescued_rock
PIP (glad): And Four Minutes. The first rock ever rescued from Mars.
-> END

# The storm came between you: they are safe in the base, you are safe in the lander, a few
# hundred metres of dust apart. Bittersweet; nobody is lost.
=== ending_apart
@backdrop far night
@ending apart
NARRATOR: For a week the world outside is orange and dark. Your lander waits alone in it.
@if walked -> apart_walked
-> apart_week

=== apart_walked
PIP (small): We made it back inside. I counted every step. Both ways.
-> apart_week

=== apart_week
JUNO (bright): Radio check, day four. The engine and I are fine. How's your side?
MISSION: Lander, this is Earth. A storm is coming! Please stay indoors.
RHEE (warm): A few hundred metres, and a week. Then we fly together. Thank you, pilot.
-> END

=== ending_snug
@ending snug
@if walked -> snug_far
@backdrop base night
-> snug_storm

=== snug_far
@backdrop far night
-> snug_storm

=== snug_storm
NARRATOR: The storm gets there first. A week of orange dark outside.
MISSION: Base, this is Earth. A storm is coming. Please stay indoors.
JUNO (warm): Now that, Earth, we can do.
PIP (small): Snowed in by dust. It's quite snug.
@if cargo == 2 -> snug_samples
@if cargo == 3 -> snug_tank
-> snug_engine

=== snug_engine
JUNO (warm): A week indoors with my engine. I might even mend it.
-> snug_end

=== snug_samples
PIP (glad): A week to label my samples. Every single one.
-> snug_end

=== snug_tank
RHEE (calm): And the spare tank is aboard, for when it clears.
-> snug_end

=== snug_end
RHEE (calm): Everyone's safe. When it clears, we fly. Thank you, pilot.
@if took_rock -> snug_rock
-> END

=== snug_rock
PIP (glad): Four Minutes came in out of the dust too. Snug as a rock.
-> END

# The climb crashed (Beat.on_fail on up): the director cut away before the impact (or in its frame, for
# a crash it could not see coming), so nothing was seen. Told afterwards, quietly: Earth's late messages,
# the base's light, one small thing left. The base at dawn is drawn empty (story_stage.EMPTY_AT).
# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== ending_silence
@backdrop base dawn
@ending silence
NARRATOR: The lander never reaches orbit, and nobody comes home from the climb.
MISSION: Lander, this is Earth. We saw you lift off. Lovely flying!
NARRATOR: In the empty base, the light is still on.
@if not took_rock -> silence_rock
@if cargo == 1 -> silence_samples
-> silence_engine

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== silence_rock
NARRATOR: By the airlock, a small rock waits where Pip set it down.
-> silence_end

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== silence_samples
NARRATOR: On the shelf, a year of Pip's samples wait, every one labelled.
-> silence_end

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== silence_engine
NARRATOR: On the bench, Juno's engine waits in tidy pieces. Lovely inside.
-> silence_end

# LOST ENDING: wording approved by a person (2026-11-30); never change without one
=== silence_end
MISSION: Lander, this is Earth. Tell us when you're all aboard. We're listening.
-> END
