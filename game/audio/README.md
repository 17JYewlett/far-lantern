# Audio

Every sound effect in the game is synthesised with numpy when the game starts.
There are no sound-effect files. Building the whole bank takes about 0.3 to 0.5
seconds. Story mode adds a murmur: quick syllable chirps per character while a
line of dialogue types out ([The murmur](#the-murmur)). The music is separate:
six streamed tracks in `assets/music`, chosen and played by `game/music.py` and
`game/music_player.py`, not by this module. Everything pitched here is tuned to
the key those tracks share, E flat ([Tuning](#tuning)).

**Nobody has heard these sounds yet.** They were designed and checked by
numbers and spectrograms, because the agent that wrote them cannot listen. They
are free of clipping, clicks and DC offset, and their spectral balance is what
it should be, but whether they are *pleasant* needs one person with ears. See
[The listening pass](#the-listening-pass).

Related: the contract is in [docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md)
section 4.5, the idea behind the orbit sound is in
[docs/DESIGN.md](../../docs/DESIGN.md).

## Contents

- [Using it](#using-it)
- [What you hear](#what-you-hear) (layers, the orbit, one-shots, [the murmur](#the-murmur))
- [How it is made](#how-it-is-made)
- [Tuning](#tuning)
- [Checking it without ears](#checking-it-without-ears)
- [The listening pass](#the-listening-pass)
- [Changing direction](#changing-direction)
- [Known limits](#known-limits)

## Using it

```python
from game.audio import AudioEngine, AudioState

audio = AudioEngine(enabled=not args.no_audio)   # never raises; silent if there is no audio device

# every frame, including while paused:
audio.update(dt, AudioState.from_flight(
    throttle=vessel.throttle, air_density=rho, dynamic_pressure=q_pascals,
    altitude=vessel.altitude(), vertical_speed=vessel.vertical_speed(),
    landed=vessel.landed, periapsis_clearance=clearance, warp=world.warp, paused=paused,
    clearance_scale=body.radius + ceiling))

# on events:
audio.play("stage")
audio.play_event(event.kind)        # uses the default table in tuning.EVENT_SOUNDS

# in the build scene there is no flight: the defaults mean "quiet, on the ground"
audio.update(dt, AudioState())
```

The flight scene fills the state in `audio_state(world)` in
[game/scenes/hud_feed.py](../scenes/hud_feed.py).
`state_from_world(world)` in [tools/audio_check.py](../../tools/audio_check.py)
is the same recipe, kept for the tool.

### AudioEngine

| Call | What it does |
|---|---|
| `AudioEngine(enabled=True)` | Starts the mixer (44.1 kHz, 16-bit, stereo, 512-sample buffer) and builds the bank. If the mixer cannot start, or `enabled` is False, every method below does nothing. |
| `update(dt, state)` | Moves the volume of the continuous layers toward what `state` asks for. Call it every frame, also while paused, or the volumes cannot ease. |
| `play(name, volume=1.0)` | Plays a one-shot. Unknown names are ignored. `volume` is 0..1. The same name will not retrigger within 40 ms. |
| `set_master(volume)` | Master volume, 0..1 (default 0.6). The layers glide to it over about a tenth of a second. |
| `stop_all()` | Fades everything out over 250 ms. The layers come back on the next `update()`. Use it when leaving a scene. |
| `play_event(kind, volume=1.0)` | Extra. Looks the sim event kind up in `tuning.EVENT_SOUNDS` and plays it. |
| `play_murmur(samples, volume=1.0, sample_rate=None)` | Extra. Plays one short synthesised clip, float `(n, 2)` or `(n,)`: story mode's murmur. Resamples if the rate differs from the mixer's. |
| `shutdown()` | Extra. Stops everything and closes the mixer. |
| `enabled`, `master`, `names`, `build_seconds`, `last_error`, `bank` | Extra, read-only. `last_error` holds the text of the last error that was swallowed. |

No method ever raises. A wrong argument is swallowed and remembered in
`last_error`; if the mixer disappears (for example after `pygame.quit()`), the
engine goes quiet for good.

Only one `AudioEngine` can exist at a time: it owns the mixer and its channels.
If the mixer was already open (after `pygame.init()`), the engine closes it and
reopens it with its own settings.

### AudioState

| Field | Range | Meaning |
|---|---|---|
| `throttle` | 0..1 | What the engines are really doing (0 when out of fuel). |
| `air` | 0..1 | Air density as a fraction of the home world at ground level. |
| `dynamic_pressure` | 0..1 | Aerodynamic pressure, where 1.0 is a hard push. |
| `speed` | m/s | Reserved. Not used yet. |
| `altitude` | m | Above the terrain. Fades the uneasy intervals out near the ground. |
| `vertical_speed` | m/s | Positive is up. Used only by the optional landing tick. |
| `landed` | bool | The orbit tones are silent while landed. |
| `periapsis_clearance` | m or None | How far the periapsis sits above the atmosphere top (or the highest terrain on an airless world). Negative while sub-orbital. `None` when it does not apply. |
| `warp` | multiplier | High warp ducks the layers. |
| `paused` | bool | Pause ducks the layers. |
| `clearance_scale` | m or None | Extra. The clearance that counts as "far below". Pass `body.radius + ceiling` so the mapping fits worlds of any size. Without it, 1000 m is used. |

`AudioState.from_flight(...)` takes the same fields but with `air_density` in
kg/m^3 and `dynamic_pressure` in pascals, and normalises them with
`tuning.AIR_REFERENCE_DENSITY` (1.2) and `tuning.Q_REFERENCE_PA` (150).

## What you hear

### Continuous layers

Each layer is one seamless loop on its own mixer channel. Only its volume
changes.

| Layer | Sound | Follows |
|---|---|---|
| `engine` | Open-air rumble. Brown-ish noise, 88% of its energy below 400 Hz, with a slow crackle. | `throttle`, fading out as `air` thins |
| `engine_hull` | The same engine heard through the structure: muffled, nearly mono. | `throttle`, fading in as `air` thins |
| `wind` | Three bands of noise that gust independently. A whoosh, not a hiss. | `dynamic_pressure` |
| `pad` | Quiet warm ambience: stacked fifths (E flat, B flat, E flat, B flat, E flat, F, B flat) with slow chorus. | Full in space, faint (30%) in thick air |
| `orbit_root` + `orbit_upper_0..4` | A drone and the upper note of five intervals. | `periapsis_clearance` (see below) |
| `orbit_chord` | A soft E flat major chord. | Fades in when the orbit clears |

The two engine layers are cross-faded at equal power, so the loudness stays
even as the character changes. Pause silences engine and wind and drops the
music to 35%. Warp ducks progressively and is complete (engine and wind at 10%,
music at 60%) at the first on-rails warp level. One-shots are never ducked.

### The orbit is the instrument

While the ship is sub-orbital you hear a drone with a second note above it.
How far the periapsis is below the atmosphere top picks the interval:

```
periapsis clearance   -far ......................................... 0   > 0
interval              minor 2nd   major 2nd   minor 3rd   4th    5th  |  major chord
character             uneasy, wobbling ............. open, still      |  resolved
```

As a burn raises the periapsis, the upper note climbs step by step (E, F,
G flat, A flat, B flat over an E flat drone). The moment the periapsis clears the atmosphere the
drone and the fifth melt into a full major chord, which swells, holds for a
couple of seconds and then settles to a quiet sustain for as long as the orbit
stays clear. A flight coasts on whichever interval its periapsis has reached
and then turns major: you can hear that you made orbit.

Details that matter:

- The tones stay out of the way at launch. They only appear once the air has
  thinned (`ORBIT_AIR_HI` to `ORBIT_AIR_LO`), which is also when the engine
  goes muffled.
- The uneasy intervals fade out below about 100 m altitude, so a landing
  approach is not scored with dissonance. The chord is not affected.
- Once resolved, the periapsis has to drop 15 m back below the line before the
  chord lets go, so a wobble around zero does not flicker.
- Each interval has a plateau where it plays alone. Neighbours only overlap in
  a narrow band between them (`ORBIT_BLEND`), because two upper notes together
  make a rougher cluster than either interval does.
- The fifth is tuned exactly 3:2 and the notes are pure and still, so it does
  not beat. The minor second beats about ten times a second. That contrast is
  the whole effect.

`tools/audio_check.py --sim` flies the real sim to orbit on autopilot and
draws what the tones do (`sim_ascent.png`). On the day this was written the
tones entered about six seconds after liftoff, the low intervals went by under
the engine, the coast sat on one clean interval, and the circularisation burn
turned it into the chord in about a second. The sim was still being tuned, so
run it again for today's shape.

### One-shots

| Name | Sound | Suggested trigger |
|---|---|---|
| `click` | Tiny soft tick | Any button |
| `place` | Woody "tok" | Part placed |
| `remove` | Small downward "pop" | Part removed |
| `error` | "Uh-oh": two soft notes falling a minor third | Action refused |
| `launch` | Ignition "whoomp" | `liftoff` |
| `stage` | Latch "ka-chunk" and a puff of gas | `staged` |
| `booster_drop` | Two light clunks, then a whoosh that dulls | `booster_dropped` |
| `touchdown_soft` | Small thump, dust, and a soft strummed major chord | `landed` |
| `touchdown_hard` | Heavier thud, dull crunch, a short rattle | Hard `touchdown`, `part_destroyed`, `tipped_over` |
| `crash` | Pitch-dropped "bwoom", a dull noise tail, a few pebbles | `crash` |
| `awaken` | Warm rising arpeggio over a chord that swells | A world waking |
| `toast` | One soft ping | A notification, `orbit_reached` |
| `relight` | Match strike "fwip", then a small flame catching | The flame relit on the pad |
| `snuff` | Extra. A small "pfft" | The flame going out |
| `tick` | Extra. A very small "tok" | Used by the optional landing tick |
| `rumble` | Extra. A volcano waking: a deep thump, then a long low rumble that trembles and rolls away, with a little soft gravel in it. Big but round, with no crack or hiss. 3.6 s, almost all of it below 400 Hz | Warm Ground's volcano, Marmalade, erupting: at full volume in the descent and 0.55 on the climb (`game/scenes/eruption_flight.py`), 0.9 when she wakes in a story scene (`game/scenes/story_stage.py`) |
| `chute_open` | Extra. A canopy catching the air: a cloth "fwump" (200 to 1200 Hz), a soft 140 to 70 Hz thump as the lines take the weight, and a flutter that slows from 12 to 5 Hz and settles. 0.9 s | `chute_open`, whether `C` opened it or it opened by itself (an armed chute on the way down). A knock of 0.12; an opening by itself also toasts "The parachute caught the air." in free flight |
| `escape_fire` | Extra. The escape motor: a quick 1400 to 500 Hz crack, a low kick, and a bright 400 to 2000 Hz rush that holds through the burn (`tuning.ESCAPE_RUSH_S`, 1.5 s) and dulls. 1.6 s | `escape_fired`, with a knock of 0.3 and a puff where the tower is |
| `escape_jettison` | Extra. The spent tower letting go: a light latch tick, a small downward pop and a whoosh falling away. 0.6 s | `escape_jettisoned`; in free flight, when the pod still carries a parachute, it toasts "Tower away. The parachute is free." |
| `fuel_out` | Extra. An engine running dry: three dull pops, each softer, lower and later than the last ("putt, putt... putt"), on the root, a minor third and a fourth below. 1.0 s, 95% below 400 Hz | `fuel_out`, with its toast |
| `leak` | Extra. Hot gas past a seal: a 700 to 2200 Hz hiss with a low body, growing over the leak's ramp (`config.SIM_LEAK_RAMP_S`) and sputtering at 6 to 14 Hz until the stack comes apart (`SIM_LEAK_BREAKUP_S`). 3.6 s. Urgent but soft-edged: no whistle, no alarm | `failure` (Frost Morning's seal leak, the moment its abort window opens). It plays to the end even when the pod escapes: the abandoned stack is still leaking |

A leaking stack's `breakup` is the crash's sound when it is the rocket itself
(`on_vessel`); an abandoned stack's is `touchdown_hard` at 0.6, a thud in the
distance. The five flight extras live in `oneshots_flight.py`, merged into
`oneshots.builders()`.

Everything pitched (pad, drone, chord, `place`, `toast`, `error`, `awaken`,
`touchdown_soft`, `fuel_out`, the low hum under `rumble`) is tuned from one root
note, E flat 3 (`config.AUDIO_ROOT_HZ` = 155.56 Hz, snapped to 155.44 Hz on the
loops' FFT bins), in just intonation. No sound can clash with another, and the
pad's notes (E flat, B flat, F) belong to the keys of all six music tracks.
Until 2026-12-03 the root was D3 (146.83 Hz), a semitone under most of the
music; [docs/DECISIONS.md](../../docs/DECISIONS.md) entry 75 has the measured
clash table and the one line that reverses it.

The keys answer as the events do: `C` clicks when it arms the parachute and
errs when the chute tore or there is none; when it opens the chute, the
`chute_open` event plays the canopy. `E` errs when there is no tower; when it
fires, the `escape_fired` event plays the motor (it no longer borrows the
decoupler's `stage`). Both are in `FlightControls.parachute` and `.escape`
(`game/scenes/flight_controls.py`); the reactions are `EventReactions` in
`game/scenes/flight_effects.py`. A story flight plays every sound but lets
through only its own toasts (`STORY_TOASTS`), so the new "chute_auto" and
"escape_jettisoned" toasts are free flight's.

### The murmur

`game/audio/murmur.py` makes story mode's voices: while a line types out, a
chirp every few characters, pitched and paced by the speaker's `Voice`
(base pitch, syllables a second, pitch spread, volume, radio; a row in the
story's cast in `game/content/story/stories/`) and nudged by the line's mood
(`cast.MOOD_FLAME`). A question rises at the end and a statement falls; a
radio voice is band-limited and a little overdriven; the narrator (volume 0)
is silent.

```python
m = Murmur(voice, "Squeeze it. Feel it spring back?", chars_per_s=45, key="frost_morning.shop.2")
for chirp in m.due(characters_shown):        # once a frame
    audio.play_murmur(m.samples(chirp), sample_rate=murmur.SAMPLE_RATE)
```

It is pure numpy and deterministic: the same line id always makes the same
chirps. Its numbers are the table at the top of `murmur.py` (overall level
`VOLUME` = 0.20, under the engine). Hidden and `--frames` runs skip the
synthesis (`Murmur.enabled`). `tests/test_audio_murmur.py` covers it;
`tools/audio_check.py` does not render it. Nobody has heard it.

## How it is made

| File | What is in it |
|---|---|
| `tuning.py` | Every number: levels, pitches, easing times, the orbit mapping, the switches. Start here. |
| `dsp.py` | The numpy toolbox: spectral loop synthesis, envelopes, sweeps, plucks, noise bursts, limiter. |
| `loops.py` | One builder per continuous layer. |
| `oneshots.py` | One builder per one-shot. |
| `oneshots_flight.py` | The parachute, the escape tower, a dry tank and a leak, merged into `oneshots.builders()`. |
| `bank.py` | `build_bank()` runs all builders and returns plain arrays. No pygame. |
| `mixing.py` | `AudioState` and `LayerMixer`: state in, a gain per layer out. Pure Python, unit-tested. |
| `engine.py` | `AudioEngine`: the only file that touches `pygame.mixer`. |
| `analysis.py` | Measurements: peak, RMS, DC, loop seam, spectrum. |
| `offline.py` | Mixes a scripted flight to an array exactly as the game would, for WAVs and tests. |

**Loops are built in the frequency domain.** A loop is described as a spectrum
(shaped noise plus sines that sit exactly on FFT bins) and turned into audio
with one inverse FFT. Such a signal is periodic by construction: the last
sample flows into the first with no seam, so there is nothing to cross-fade and
nothing to click. Slow movement inside a loop (crackle, gusts, chorus) is made
of whole cycles too. (`dsp.crossfade_loop` is there for any future sound built
in the time domain.)

**One-shots are built in the time domain** from pitch sweeps, plucked notes and
noise bursts under envelopes, then cleaned: sub-bass removed, both ends faded
to exactly zero, peak set from the table.

### Three facts about the mixer that shaped the design

1. A channel's volume has only 129 steps. Clips are therefore stored at their
   final mix level, so a layer uses the whole range and fades are fine-grained.
2. A volume change takes effect between audio buffers, as a small step. A big
   step is a click. So layer volumes move along an S-shaped curve (two
   smoothing stages), the master volume glides, and `stop_all()` fades.
3. Two channels cannot be started in exact sync. The intervals are therefore
   not stored as five two-note loops (their shared drone would partly cancel
   during a cross-fade). The drone is one loop and each upper note is another.
   What you hear is the same: two notes.

## Tuning

The five headline knobs are in the Audio section at the end of
`game/config.py`. Everything else is in `tuning.py`.

| To change | Edit |
|---|---|
| Overall loudness | `AUDIO_MASTER_VOLUME` in config |
| One layer too loud or too quiet | `LOOP_RMS` (level baked into the loop) or `LAYER_TRIM` (run-time multiplier; 0 mutes) |
| One one-shot too loud or too quiet | `ONESHOT_PEAK` |
| Turn the orbit tones off | `AUDIO_ORBIT_RESOLVE = False` in config |
| The uneasy end is too grating | Lower `LOOP_RMS["orbit_upper"]`, or drop the first entry of `ORBIT_INTERVALS` |
| The key | `AUDIO_ROOT_HZ` in config (E flat 3, the music's key; 146.83 for the old D3). Everything pitched follows. |
| The intervals | `ORBIT_INTERVALS` (any number of entries; layers and channels follow) |
| How fast the engine responds | `LAYER_EASE["engine"]` |
| How much wind an ascent has | `Q_REFERENCE_PA` |
| The timbre of a sound | Its builder in `loops.py` or `oneshots.py` |
| A new one-shot | Write a builder, add it to `oneshots.builders()`, give it a peak in `ONESHOT_PEAK` |

The landing tick (`AUDIO_LANDING_TICK`) is implemented but off: a soft tick
that quickens as time-to-impact shrinks. It is beyond the brief and unheard, so
it is opt-in.

## Checking it without ears

```bash
.venv/bin/python tools/audio_check.py --out SOME_FOLDER            # about 3 s, silent
.venv/bin/python tools/audio_check.py --out SOME_FOLDER --capture  # + records the real mixer, about 10 s
.venv/bin/python tools/audio_check.py --out SOME_FOLDER --sim      # + flies the real sim to orbit
.venv/bin/python -m pytest tests/test_audio_bank.py tests/test_audio_mixing.py tests/test_audio_engine.py -q
```

The tool prints a table (duration, peak, RMS, DC, largest sample step, loop
seam, spectral balance) and fails if a clip peaks above 0.98, has DC, has a
seam, a one-shot does not start and end at zero, synthesis takes over a second,
or the mixed flight clips. It writes:

- one WAV per clip, plus `orbit_interval_N_*.wav` (drone and upper note together)
- `demo_flight.wav`: a 76 second scripted flight that visits every layer
- `loops.png`, `oneshots.png`: spectrograms with waveforms
- `demo_flight.png`: the flight's spectrogram with every layer's gain under it
- with `--capture`: `real_mixer_capture.wav`, what SDL's mixer really output,
  recorded through SDL's "disk" audio driver and scanned for clicks
- with `--sim`: `sim_ascent.wav` and `.png`, the real sim's ascent as sound

Numbers on 2026-11-28 (Apple M3 Pro): synthesis 321 to 327 ms; scripted
flight peak 0.590 at master 0.6; `update()` 13 microseconds a frame; "All
hard checks passed." Earlier runs measured no clip above 0.85, DC below
0.0003 and a recorded mixer output peak of about 0.6 with no click. The
"every build under 1 s" check can fail on a machine busy with other work;
run it again alone before believing it.

On 2026-12-03, with the root at E flat and the five flight extras added:
synthesis 453 to 465 ms (other agents were running), scripted flight peak 0.614
at master 0.6, `update()` 13 microseconds a frame, "All hard checks passed."
The extras measured: `chute_open` 0.90 s, 0.26% of its energy above 4 kHz;
`escape_fire` 1.60 s, 1.07%; `escape_jettison` 0.60 s, 0.72%; `fuel_out`
1.00 s, 95% below 400 Hz; `leak` 3.60 s, centroid 1520 Hz, 1.32% above 4 kHz.
Every one peaks at its table level, has no DC and starts and ends at zero.

## The listening pass

Run the tool, open the output folder, and listen on headphones and on laptop
speakers. Or run `tools/audio_check.py --listen [names]` to play sounds through
the speakers. Things only ears can judge:

1. `demo_flight.wav` and `sim_ascent.wav`: is the balance between engine, wind
   and the tones right? Can you hear the resolve?
2. `orbit_interval_0_minor_second.wav`: uneasy, or irritating? It may play for
   a long time on a failed ascent.
3. `engine.wav` against `engine_hull.wav`: does the second sound like the first
   through a wall? On laptop speakers, is the hull version still audible?
4. `crash.wav`, `touchdown_hard.wav`: gentle and a little funny, never harsh?
5. `awaken.wav`, `touchdown_soft.wav`, `toast.wav`: warm? Any ringing that
   outstays its welcome?
6. `relight.wav`, `snuff.wav`: do they read as a match and a puff?
7. The murmur, in a story scene: pleasant, or a buzz? Is 0.20 the right
   level under the engine?
8. `rumble.wav`: big but warm, never harsh? It is very low (most of it under
   150 Hz): is it still felt on laptop speakers?
9. `chute_open.wav`, `escape_fire.wav`, `escape_jettison.wav`, `fuel_out.wav`,
   `leak.wav`: does each read as what it is (a canopy, a motor, a tower letting
   go, an engine running dry, a hiss past a seal)? Is the leak urgent without
   being an alarm?
10. The retune: does the pad (in the workshop or the menu, under Lanterns in
   the Drift) sit with the music now? The measurement says E flat fits all six
   tracks better than D; only ears can say whether it is pleasant.

Then adjust `tuning.py` and run the tool again.

## Changing direction

| If we decide to... | Touch | Leave alone |
|---|---|---|
| Swap the hook | Replace `awaken`, `relight`, `snuff` in `oneshots.py` (with their levels in `tuning.ONESHOT_PEAK` and the `awaken` cue in `offline.py`); the scenes that play them are listed in `game/content/README.md`, "Swapping the hook" | Everything else |
| Drop the orbit sound | `AUDIO_ORBIT_RESOLVE = False` | Everything else |
| Go arcade, with no real orbits | Pass `periapsis_clearance=None`, or feed it any "progress" number with a matching `clearance_scale` | The engine |
| Use recorded audio after all | Replace `build_bank()` with a loader that returns the same `SoundBank` | `mixing.py`, `engine.py` |
| Add or change a music track | Music is streamed, not synthesised: `game/music.py` (which track plays where) and `game/music_player.py` (`LENGTH_S`, resuming). Check the new track's key against `AUDIO_ROOT_HZ` (DECISIONS entry 75 says how it was measured) | Everything here |

## Known limits

- pygame's mixer cannot bend pitch or filter in real time. The engine does not
  rise in pitch with throttle; it only gets louder. The hull cross-fade stands
  in for a filter.
- One-shots have no stereo position and no pitch variation, so a sound repeated
  quickly is identical each time.
- All layer channels are always mixing, even at zero volume (11 channels). The
  cost is not measurable; `update()` takes about 12 microseconds.
