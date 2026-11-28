# red_dust.story: story 2, Red Dust. Under five minutes, against STORM IN 03:45.
#
# Mars, 2042, all invented: the base, its crew and the year. Not based on any real
# mission, agency, company or person. The crew wear helmets with tinted visors, so
# nobody's face is ever described.
#
# The beats (docs/STORY.md) and where the game starts each one:
#   1. call                 the rescue lander in orbit; the clock is set (it runs only in flight)
#   2. (down)               radio_deorbit, radio_chute_open, radio_near_base, radio_landed_ok,
#                           radio_landed_far, radio_too_fast (both just lines: hop over, or
#                           set down again, or R), radio_crashed
#   3. boarding             the boarding demo (three crew run over); one small choice (Pip's rock)
#   4. (up)                 radio_liftoff, radio_orbit
#      either flight        radio_storm_warning, radio_storm_hits, radio_earth_late
#   5. ending_rescued (in orbit before the storm) or ending_snug (the storm came first)
#
# MISSION is Earth, always twenty minutes behind: everything it says answers something
# that is already over. That is the joke and the point: nobody can help you be fast.
#
# Numbers said aloud must agree with game/content/story/tuning.py:
#   STORM IN 03:45 in the call, held there (the clock runs only in flight), so the narrator
#   says "under four minutes" and Rhee "You've got under four" (Pip's rock is named after
#   it, "Four Minutes"); land within 100 m of
#   the base, under 5 m/s; radio_storm_warning says "under a minute" (CLOCK_WARN_S is 60 s
#   and it can play late); Earth's delay is twenty minutes (story fact). The endings never
#   name the run's time: the card shows it.
# Keys said aloud match game/scenes/flight_controls.py: X cuts the engine, W is more
# throttle, C the chute, R tries again. The descent starts with the steering help already
# on retrograde, so the call only says when to burn. The climb starts on "hold" with the
# tanks topped up (game/scenes/story_director.py), which the boarding line says.
# The format and the voice guide: game/content/story/README.md.
# Check it: .venv/bin/python tools/story_lint.py

# ---------------------------------------------------------------- 1. the call

=== call
@backdrop orbit day
@title Red Dust
@set took_rock 0
@set earth_late 0
NARRATOR: Mars, 2042. Your lander took six months to get here. The storm on the ridge will take under four minutes.
RHEE (calm): Lander, this is Base. Three of us, and one ascent engine that won't light.
JUNO (bright): I took it apart. It's lovely inside. It still won't light.
MISSION: Base, this is Earth. A quiet week on the forecast. Enjoy it!
PIP (small): That's Earth. Twenty minutes behind. They don't know yet, do they?
RHEE: They'll know in twenty. You've got under four. Burn when we're just ahead.
-> END


# ---------------------------------------------------------------- 2. radio: down
# The pilot is flying while these show. Short, and each one says what to do next.

=== radio_deorbit
RHEE: Coming down. {key:cut_engine}, engine off, when the line ends at the base.
JUNO: {key:parachute} for the chute. The air's thin, but it tries.
-> END

# The air is thin: the chute helps, the engine does the rest.
=== radio_chute_open
JUNO (bright): Chute's out! It can't do it alone. {key:throttle_up} for some engine.
-> END

=== radio_near_base
RHEE: I see you. Within a hundred metres, under five a second.
-> END

=== radio_landed_ok
RHEE (glad): Down, and close. Hold the door. We're coming.
-> END

=== radio_landed_far
RHEE: Too far to walk in a storm. Hop over, or {key:restart} to try again.
-> END

=== radio_too_fast
JUNO (worried): Hard bump! Hop up and land softer, or {key:restart} to try again.
-> END

=== radio_crashed
RHEE (calm): Big puff of dust. No harm done. {key:story_retry} to try again.
-> END


# ---------------------------------------------------------------- 3. boarding

=== boarding
@backdrop base day
@demo boarding
PIP (small): My first rock! Can it come?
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
RHEE (calm): Three aboard, and your tanks topped up from ours. Go.
-> END


# ---------------------------------------------------------------- 4. radio: up

=== radio_liftoff
RHEE: Lean over early, burn sideways. Orbit's above the storm.
-> END

=== radio_orbit
RHEE (glad): Orbit. Four aboard, all counted.
JUNO (bright): Someone tell Earth. In twenty minutes, they'll know.
-> END


# ---------------------------------------------------------------- radio: either flight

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

=== ending_rescued
@backdrop orbit day
@ending rescued
NARRATOR: Below you, the storm tucks the base in like a red blanket. Up here, the sun is out.
MISSION: Base, this is Earth. A storm is coming! Please leave as soon as you can.
JUNO (glad): Will do, Earth.
RHEE (warm): Counted again, to be sure. Still four. Thank you, pilot.
@if took_rock -> rescued_rock
-> END

=== rescued_rock
PIP (glad): And Four Minutes. The first rock ever rescued from Mars.
-> END

=== ending_snug
@backdrop base night
@ending snug
NARRATOR: The storm gets there first. For a week the world outside is orange and dark.
MISSION: Base, this is Earth. A storm is coming. Please stay indoors.
JUNO (warm): Now that, Earth, we can do.
PIP (small): I've never been snowed in by dust before. It's quite snug.
RHEE (calm): Everyone's safe. When it clears, we fly home. Thank you for coming, pilot.
-> END
