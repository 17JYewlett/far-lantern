# Physics

How the simulation in `game/sim` works, what its numbers are, and how to change
them. The interface other modules code against is in
[ARCHITECTURE.md](ARCHITECTURE.md) section 4.1; this file is the model behind it.

Everything in the tables below is printed by `tools/sim_report.py` from the same
code the game runs. If you retune something, run it again and paste the tables.

```bash
.venv/bin/python tools/sim_report.py --fly          # tables, plus the test flights flown and timed
.venv/bin/python tools/sim_report.py --fly --markdown   # the same as Markdown, to paste here
.venv/bin/python -m pytest tests/test_sim_*.py -q   # 190 headless tests, about 5 s
```

Status: built, and used by free flight and all four stories. Numbers marked
"measured" were produced with seed 7. The tables in sections 3, 6 and 10
were re-pasted from `tools/sim_report.py --fly --markdown` on 2026-11-28,
after the parts and features story mode needed were added (the parachute,
the sample canister, the escape tower, injected failures, the world clock
and the Red Dust system); the home system (then Tarn's), the original
eleven parts, the starters and their flights did not change. The tables in
sections 3 and 10 were pasted again on 2026-11-29, after the worlds took
real names (the Solar System, [DECISIONS.md](DECISIONS.md) entry 50): Earth
and the Moon kept the old home world's and moon's numbers, so none of the
flights in section 10 moved. The earlier review's sim fixes
are in [DECISIONS.md](DECISIONS.md) entry 25. How the code is put together,
function by function, is
[handbook/architecture_advanced.md](handbook/architecture_advanced.md)
section 5.

## Contents

1. [The model in one page](#1-the-model-in-one-page)
2. [Where things are](#2-where-things-are)
3. [The solar system](#3-the-solar-system) (the Solar System, [Red Dust's](#the-second-system-red-dust), [time of day](#time-of-day-the-world-clock))
4. [Formulas](#4-formulas)
5. [Stepping time](#5-stepping-time)
6. [The rocket](#6-the-rocket) (parts, engines, staging, steering, air, [the parachute](#the-parachute), [the escape tower](#the-escape-tower), [injected failures](#injected-failures))
7. [The ground](#7-the-ground)
8. [Trajectory prediction](#8-trajectory-prediction)
9. [Events](#9-events)
10. [Tuning, as measured](#10-tuning-as-measured)
11. [How to retune](#11-how-to-retune)
12. [Performance](#12-performance)
13. [Autopilots](#13-autopilots)
14. [Known limitations](#14-known-limitations)
15. [Beyond the frozen interface](#15-beyond-the-frozen-interface)

## 1. The model in one page

- **Flat world.** Everything happens in a 2D plane. "2.5D" is a rendering matter.
- **Tiny storybook planets.** The home world is 1 km in radius with Earth-like
  surface gravity. Low orbit is 87 m/s and one lap takes 87 s. A rocket is
  6 to 12 m tall, so the whole world fits on screen with the rocket still visible.
- **One world pulls at a time (patched conics).** A vessel feels the gravity of
  the single body whose *sphere of influence* it is inside. Crossing the edge of
  a sphere switches which body that is. Bodies themselves ride fixed circular
  rails: their position is a formula of time and never drifts.
- **Two ways to move time.** At 1x, 2x and 4x the sim takes fixed 1/120 s
  steps. At 10x and above the vessel's orbit is evaluated by formula, which is
  exact at any speed, and time is clamped so warp cannot skip past the
  atmosphere, the ground or a sphere-of-influence change.
- **A rocket is one rigid body.** Its mass, centre of mass, moment of inertia,
  thrust and torque are computed from where its parts sit on the build grid.
  There are no joints and no wobble. An off-centre engine spins the craft, fins
  low down keep the nose forward, a nose cone cuts drag, all without special cases.
- **The ground is a ring of 1024 heights per world.** Collision and drawing read
  the same array, so what you see is what you hit.
- **Failure is gentle.** A hard landing breaks parts from the bottom up, and
  each broken part soaks up some of the blow. The pod is the toughest part.
- **The sim only reports.** It appends `SimEvent`s and knows nothing about
  discoveries, sound or particles.
- **Deterministic.** Same seed and same inputs give the same flight, bit for bit.
- **Two little solar systems.** A pocket-sized Solar System (free flight,
  Frost Morning and Round Before Tea) and Red Dust's toy Mars (Red Dust
  only), from the same code and the same
  scale. A world clock starts a flight at a chosen time of day.
- **Generic story parts.** A parachute, a sample canister and an escape
  tower are ordinary parts, and `World.inject_failure` plants a leaking
  joint. The sim knows nothing about seals, storms or endings.

## 2. Where things are

| File | What it holds |
|---|---|
| `game/sim/parts.py` | the part catalogue (data) |
| `game/sim/system_gen.py` | the system table (data), terrain generator, `generate_system` |
| `game/sim/bodies.py` | `Body`, `SolarSystem`: rails, terrain lookup, air density |
| `game/sim/orbit.py` | Kepler maths: elements, propagation, event times, sampling |
| `game/sim/partgraph.py` | `PlacedPart` and the part-graph helpers: what is attached, blocked engines, fuel groups, splitting, drag areas, mass properties |
| `game/sim/design.py` | `RocketDesign`, `DesignStats`, staged delta-v, `starter_designs` |
| `game/sim/vessel.py` | `Vessel`, `Plume`; re-exports the design names |
| `game/sim/flight.py` | one fixed step: engines, SAS, air, gravity |
| `game/sim/contact.py` | terrain contact and impact damage |
| `game/sim/prediction.py` | `TrajectoryPatch`, the predictor, the encounter search |
| `game/sim/events.py` | `SimEvent`, `EVENT_KINDS`, the warp reason lines |
| `game/sim/debris.py` | `Debris` and how it falls |
| `game/sim/world.py` | `World`: the step, ground logic, staging, spheres of influence, `predict`, `situation` |
| `game/sim/warp.py` | the warp half of `World` (mixin): `set_warp`, rails warp and its events, `state()` |
| `game/sim/placement.py` | the placement half of `World` (mixin): `place_on_pad`, `place_in_orbit`, `place_landed`, `load_design` |
| `game/sim/features.py` | `FeaturesMixin`: the part of `World` that composes the three below and runs their per-step hooks |
| `game/sim/parachute.py` | `ParachuteMixin`: packed, armed, open and spent canopies; `deploy_parachutes`, `canopies` |
| `game/sim/escape.py` | `EscapeMixin`: `fire_escape`, the tower's motor and jettison |
| `game/sim/failure.py` | `FailureMixin`: `inject_failure`, the leaking joint and the break-up |
| `game/sim/clock.py` | the world clock: time of day at the pad, `start_time` |
| `game/sim/missions.py` | the story rockets, where each starts, `mission_world`, `fly_site_landing` |
| `game/sim/autopilot.py` | gravity turn, moon transfer, landing; one-call scripted flights |
| `game/sim/interplanetary.py` | flights between planets: `plan_departure`, `PlanetTransferAutopilot`, `fly_interplanetary` |
| `game/config.py` (section "Simulation") | every tunable that is not a part or a world |
| `tools/sim_report.py` | prints every table in this file |
| `tests/test_sim_*.py` | orbit, system, design, vessel, contact, warp, predict, tuning, parachute, escape, missions, Red Dust, the world clock, the flight keys, flights between planets |

The frozen interface names keep their documented homes: `World`, `SimEvent`,
`TrajectoryPatch` and `Debris` import from `game.sim.world`; `PlacedPart`,
`RocketDesign`, `DesignStats`, `starter_designs`, `Vessel` and `Plume` from
`game.sim.vessel`. Everything public is also exported from `game.sim`.

`World` is `class World(WarpMixin, PlacementMixin, FeaturesMixin)`.
Conventions (units, axes, the grid-to-world mapping) are in ARCHITECTURE.md section 3.

## 3. The solar system

Two tables in `game/sim/system_gen.py`: `SYSTEM` (the Solar System, system
`"sol"`, used by free flight, Frost Morning and Round Before Tea) and
`RED_DUST` (Red Dust's), both registered in `SYSTEMS` with their pad, sites
and whether their worlds start dormant. `generate_system(seed, system="sol")`
builds one; free flight always builds the Solar System. Its worlds had
invented names until 2026-11-28 (Tarn was Earth and Nib the Moon;
[DECISIONS.md](DECISIONS.md) entry 50 has the whole list). The old ids
still work (`LEGACY_IDS`, through `SolarSystem.get`, and `LEGACY_SYSTEMS`:
`"tarn"` builds `"sol"`). Only radius, surface gravity, orbit radius,
starting phase, atmosphere and terrain style are typed in; everything else
is derived.

Transfers start from a 196 m orbit of Earth. Measured, seed 7:

| body | parent | kind | radius m | mu m3/s2 | g m/s2 | orbit radius | orbit period | SOI m | air top m | low orbit alt | low orbit m/s | low orbit period | escape m/s | from home: dv m/s | flight | arrive m/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| the Sun | - | star | 6000 | 1.44e+09 | 40.00 | - | - | - | 2500 | 3500 | 389.3 | 2.6 min | 692.8 | - | - | - |
| Mercury | the Sun | lava | 400 | 5.76e+05 | 3.60 | 180000 | 3.5 h | 7872 | - | 48 | 35.9 | 79 s | 53.7 | 36.6 | 3.6 h | 15.6 |
| Earth (home) | the Sun | terra | 1000 | 9e+06 | 9.00 | 400000 | 11.6 h | 52531 | 140 | 196 | 86.7 | 87 s | 134.2 | - | - | - |
| the Moon | Earth | moon | 260 | 1.217e+05 | 1.80 | 14000 | 57.8 min | 2503 | - | 33 | 20.4 | 90 s | 30.6 | 31.0 | 11.6 min | 15.3 |
| Mars | the Sun | mars | 540 | 9.914e+05 | 3.40 | 610000 | 21.9 h | 33151 | 60 | 84 | 39.9 | 98 s | 60.6 | 36.1 | 8.3 h | 5.3 |
| Jupiter | the Sun | jupiter | 4000 | 1.92e+08 | 12.00 | 1400000 | 76.2 h | 625322 | 600 | 840 | 199.2 | 2.5 min | 309.8 | 36.8 | 19.6 h | 10.7 |
| Io | Jupiter | desert | 150 | 2.25e+04 | 1.00 | 40000 | 60.5 min | 1071 | - | 35 | 11.0 | 106 s | 17.3 | - | - | - |
| Europa | Jupiter | ice | 170 | 3.468e+04 | 1.20 | 64000 | 2.0 h | 2037 | - | 34 | 13.0 | 98 s | 20.2 | - | - | - |

"from home: dv" is the burn from low Earth orbit. "arrive" is the speed
relative to the target when you get there. At 1000x warp the 11.6 minute trip
to the Moon takes 0.7 s of real time, the 8.3 hour trip to Mars about 30 s
and the 19.6 hour trip to Jupiter about 71 s. These columns are a
half-ellipse worked out from the table; the flights to Mars actually flown
are in section 10.

| body | landable | terrain min..max m | capture dv m/s | orbit to ground m/s | straight down from SOI m/s |
|---|---|---|---|---|---|
| Mercury | yes | -6.6 .. +2.8 | - | 35.9 | 52.3 |
| Earth | yes | -7.5 .. +10.0 | - | 86.7 | 132.9 |
| the Moon | yes | -6.1 .. +2.6 | 12.3 | 20.4 | 29.0 |
| Mars | yes | -6.9 .. +5.4 | - | 39.9 | 60.1 |
| Jupiter | no (crash) | +0.0 .. +0.0 | - | 199.2 | 308.8 |
| Io | yes | -6.0 .. +5.5 | - | 11.0 | 16.1 |
| Europa | yes | -3.1 .. +3.9 | - | 13.0 | 19.3 |

Notes on the worlds:

- **The Sun** (the star) has no drag. Its "atmosphere" of 2500 m is the corona:
  rails warp lets go there, and touching the surface destroys the vessel.
- **Earth** has rolling hills within about 10 m. The launch pad is at world
  angle pi/2 (the top), 3 m above the base radius, level for 28 m either side
  and blended into the hills over the next 70 m (`PAD_*` in `system_gen.py`).
  Earth starts at phase 245 degrees so the pad is in daylight with the sun
  about 25 degrees off overhead.
- **Mercury** and **the Moon** are airless with a few crater bowls and raised rims.
- **Mars** has thin air (60 m deep, a tenth of Earth's density) and craters.
  At 540 m it is much smaller than Red Dust's Mars (1200 m).
- **Jupiter** is a gas giant: thick air, no ground. Sinking below its radius is a crash.
- **Io** (low hills) and **Europa** (ridges) are Jupiter's airless moons.
- Every world except Earth and the Sun starts with `visual.awaken = 0.15` when
  `config.HOOK_AWAKEN` is on. The sim never reads `visual`.
- Bodies do not spin, so the ground does not move sideways under you.

### The second system: Red Dust

Red Dust's story flies round a toy Mars (`RED_DUST`, home world `mars`).
Transfers start from a 144 m orbit of Mars. Measured, seed 7:

| body | parent | kind | radius m | mu m3/s2 | g m/s2 | orbit radius | orbit period | SOI m | air top m | low orbit alt | low orbit m/s | low orbit period | escape m/s | from home: dv m/s | flight | arrive m/s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sun | - | star | 6000 | 1.44e+09 | 40.00 | - | - | - | 2500 | 3500 | 389.3 | 2.6 min | 692.8 | - | - | - |
| Earth | Sun | terra | 1000 | 9e+06 | 9.00 | 330000 | 8.7 h | 43338 | 140 | 196 | 86.7 | 87 s | 134.2 | 23.7 | 6.1 h | 6.5 |
| Mars (home) | Sun | mars | 1200 | 4.32e+06 | 3.00 | 500000 | 16.3 h | 48957 | 90 | 144 | 56.7 | 2.5 min | 84.9 | - | - | - |
| Phobos | Mars | moon | 40 | 480 | 0.30 | 3400 | 10.0 min | 89 | - | 31 | 2.6 | 2.9 min | 4.9 | 11.2 | 2.9 min | 8.8 |
| Deimos | Mars | moon | 25 | 125 | 0.20 | 8400 | 38.8 min | 128 | - | 31 | 1.5 | 3.9 min | 3.2 | 17.7 | 8.6 min | 10.8 |

| body | landable | terrain min..max m | capture dv m/s | orbit to ground m/s | straight down from SOI m/s |
|---|---|---|---|---|---|
| Earth | yes | -10.0 .. +9.7 | - | 86.7 | 132.6 |
| Mars | yes | -12.0 .. +2.9 | - | 56.7 | 83.8 |
| Phobos | yes | -1.4 .. +0.9 | 6.9 | 2.6 | 3.6 |
| Deimos | yes | -0.8 .. +0.9 | 9.5 | 1.5 | 2.8 |

- **Mars** is 1200 m in radius with 3 m/s^2 of gravity and thin air 90 m
  deep, so a parachute only takes the edge off a descent. Its pad and the
  `base` site are at `MARS_BASE_ANGLE` (pi/2), 2 m above the base radius.
- **Phobos** and **Deimos** are tiny and nearly gravity-free; **Earth** is a
  distant copy of free flight's Earth (the same size, gravity and air, on a
  different orbit). Nothing in the story flies to them.
- The system's worlds never start dormant (`SystemDef.dormant` is False).
- A site named `base` makes the flight and story scenes draw the Mars base
  there (`game/scenes/mars_base.py`).

### Time of day (the world clock)

Worlds do not spin, so the time of day at the pad is the home world's place
on its rail round the star: a "day" is the home world's year (`clock.py`,
`day_length`). Named times are `config.SIM_TIME_OF_DAY`, the sun's elevation
at the pad in degrees and whether it is rising:

| Name | Sun elevation | Earth, first such time | Mars, first such time |
|---|---|---|---|
| `night` | -45 degrees, rising | 29 089 s | 47 970 s |
| `dawn` | 3 degrees, rising | 34 674 s | 55 776 s |
| `day` | 62 degrees, rising | 41 539 s | 6 830 s |
| `afternoon` | 32 degrees, setting | 9 657 s | 20 814 s |

A day is 41 888 s on Earth (11.6 h) and 58 540 s on Red Dust's Mars (16.3 h).
`start_time(system, name, after=0.0)` returns the first such moment and
`World(system, design, start_time=t0)` starts the clock there; free flight
starts at 0, the stories at the time their quest names.

## 4. Formulas

| What | Formula |
|---|---|
| Gravity (the one body in charge) | `a = -mu * r / abs(r)^3` |
| Gravitational parameter | `mu = g_surface * R^2` |
| Circular orbit | `v = sqrt(mu / r)`, `T = 2 pi sqrt(r^3 / mu)` |
| Escape speed | `v = sqrt(2 mu / r)` |
| Sphere of influence | `r_soi = a_orbit * (mu / mu_parent)^(2/5)` |
| Body on rails | `theta = phase + 2 pi t / period`, `pos = a (cos theta, sin theta)`, `vel = a n (-sin theta, cos theta)` |
| Frame change | into a child: `r' = r - r_child(t)`, `v' = v - v_child(t)`; out to the parent: add instead |
| Elements | `h = x vy - y vx`, `energy = v^2/2 - mu/r`, `a = -mu / (2 energy)`, `p = h^2 / mu`, `e_vec = ((v^2 - mu/r) r - (r.v) v) / mu`, `w = atan2(e_y, e_x)` |
| Ellipse | `r = a (1 - e cos E)`, `M = E - e sin E`, `n = sqrt(mu / a^3)`, position `(a (cos E - e), b sin E)` with `b = sqrt(a p)` |
| Hyperbola | `r = abs(a) (e cosh H - 1)`, `M = e sinh H - H`, `n = sqrt(mu / abs(a)^3)` |
| Time to a radius | `cos E = (1 - r/a) / e`, then `M`, then `dt = (M - M_now) / n` |
| Hohmann transfer | `a_t = (r1 + r2) / 2`, `dv = sqrt(mu (2/r1 - 1/a_t)) - sqrt(mu / r1)`, `t = pi sqrt(a_t^3 / mu)` |
| Capture from a flyby | `dv = sqrt(v_inf^2 + 2 mu / r_p) - sqrt(mu / r_p)` |
| Rocket equation | `dv = v_e ln(m0 / m1)`; fuel flow `= throttle * thrust / v_e` |
| Rigid body from parts | `m = sum m_i`, `com = sum(m_i c_i) / m`, `I = sum m_i ((w_i^2 + h_i^2)/12 + abs(c_i - com)^2)` |
| Torque of a force at a part | `torque = right * F_forward - forward * F_right` (offsets from the centre of mass, counter-clockwise positive) |
| Air density | `rho(h) = rho0 (exp(-h/H) - exp(-top/H)) / (1 - exp(-top/H))`, zero above `top` |
| Drag on one part | `F_forward = -0.5 rho abs(u) CdA_axial u_forward`, `F_right = -0.5 rho abs(u) A_lateral u_right`, with `u` the part's own velocity including spin |
| Ground normal | `n = normalise(r_hat - (dh/dtheta / r) t_hat)` |
| Contact impulse | `j = -v_n / (1/m + (r x n)^2 / I)`, clamped so it only pushes; friction `abs(j_t) <= mu_f j` |
| SAS turn rate | `w = sign(err) * min(k abs(err), sqrt(2 alpha_brake abs(err)))`, then `torque = I (w - omega) k_d` |

Gotchas that are handled in `orbit.py` and covered by tests:

- **A vertical launch is a rectilinear orbit** (`e = 1` with `a > 0`). Ellipse
  or hyperbola is decided by the sign of the energy, never by `e`, and nothing
  takes the square root of `1 - e^2` (the semi-minor axis is `sqrt(a p)`).
- **Near-parabolic** energy is nudged away from zero (by one part in 1e9 of
  `mu / r`) so `a` stays finite. The position error this causes is well under a millimetre.
- **Near-circular** orbits use the true anomaly (well conditioned as `e -> 0`);
  eccentric ones use `(r, r.v)` (well conditioned as `e -> 1`). They switch at `e = 0.3`.
- Kepler's equation is solved by Newton from the far end of the convex side,
  which walks down monotonically and cannot diverge, even at `e = 1`.

## 5. Stepping time

**Fixed step.** `config.PHYSICS_DT` is 1/120 s and is never scaled. One step
(`flight.advance`):

1. ease the throttle, burn fuel, sum thrust, drag and control torque
2. `v += a dt`, `omega += alpha dt`
3. ground contact impulses
4. `x += v dt`, `angle += omega dt`

This is semi-implicit (symplectic) Euler. It does not gain or lose energy over
time: measured over 10 eccentric orbits the apoapsis and periapsis move by less
than 1e-10 m and the position is 9 mm from the exact answer.

One subtlety: this scheme is a leapfrog, so the stored velocity belongs half a
step *before* the stored position. Anything that does orbit maths
(`World.orbit()`, `predict()`, `situation()`, rails warp) therefore reads the
state through `World.state()`, which adds half a step of gravity. Without that
the predicted apoapsis of a lob is about 0.3 m too high. Use `World.state()`
or `World.orbit()`, not the raw vessel fields, if you compute orbits yourself.

**Physics warp** (`WARP_LEVELS` up to `PHYSICS_WARP_MAX`, so 1x, 2x, 4x): more
fixed steps per frame. Always allowed. A frame is clamped to
`MAX_FRAME_DT` and to `SIM_MAX_STEPS_PER_FRAME` steps so a hitch cannot spiral.

**Rails warp** (10x, 50x, 100x, 1000x): on entry the state is converted to
Kepler elements once; each frame the state is evaluated at the new time. No
error accumulates: after 100 orbits at 1000x the vessel is 3e-10 m from the
analytic position (the test allows 1e-6). Allowed only when

- the throttle is closed and no booster is burning (an open throttle
  counts as closed when the tanks it draws on are dry: nothing can burn,
  so "cut the engine first" would make no sense; `warp._rails_allowed`),
- the vessel is above the atmosphere (or, on an airless world, more than
  `SIM_RAILS_GROUND_CLEARANCE` above the highest terrain), by at least
  `SIM_RAILS_FLOOR_SLACK` (0.01 m): a drop parks the vessel exactly on that
  floor, and from there the next event would come out a whole lap away,
- it is not touching the ground. A *landed* vessel may warp: it is pinned to
  its world and simply rides along,
- the next event (below) is at least `SIM_RAILS_MIN_TIME` (1.5 s) away. A
  request refused for that reason while flying at 1x to 4x discards the
  orbit it looked at, so the next request is worked out afresh; a refusal
  while already on rails changes nothing.

`World.set_warp(index)` returns `(ok, reason)`; the reason is a short sentence
for the player and is also kept in `World.warp_message`.

**No overshoot.** When rails warp starts, the time of the next event is found
in closed form and every frame is clamped to it:

| Event | Found by | What happens |
|---|---|---|
| atmosphere entry | time to `r = R + air top + 1 m`, inbound | stop there, drop to 1x |
| terrain ceiling (airless) | time to `r = R + highest terrain + 13 m`, inbound, minus `SIM_RAILS_GROUND_LEAD` (20 s) | stop 20 s before the path gets there (at once if it is closer), drop to 1x |
| sphere-of-influence exit | time to `r = 1.005 r_soi`, outbound | switch to the parent, drop to 1x |
| entering a moon's sphere | sampled search with `SIM_RAILS_SEARCH_SAMPLES` (2048 per lap), refined by bisection | switch to the moon, drop to 1x |

The terrain lead leaves time to brake: falling toward the Moon at 50x, warp now
lets go about 350 m up with 23 s to spare, where it used to let go 11 m up
0.4 s from the ground. Asking for rails warp again inside those 20 s is
refused ("Too close to the ground to warp faster."); 2x and 4x still work.
Orbits whose low point clears the floor are not affected. The encounter
search for rails warp samples eight times as finely as the drawn prediction
(`SIM_PREDICT_SEARCH_SAMPLES`, 256), so warp may stop for a fast grazing
pass that the line does not show; in a sweep of 48 fast passes through
Mote's sphere it missed none (it missed 7 with 256). Mote is Io now, with
the same size and sphere.

Dropping to 1x emits `warp_dropped` with a reason code. Opening the throttle
during rails warp also drops to 1x. Moons move, so on a closed orbit with no
event the encounter search is repeated once per lap.

Leaving a sphere of influence happens 0.5 % outside the radius you enter it at
(`SIM_SOI_EXIT_FACTOR`) so a vessel on the boundary cannot flicker.

During rails warp the attitude follows the SAS mode (prograde, retrograde and
up track their target, hold keeps the heading, off keeps spinning). Picking
any mode other than hold during rails warp forgets the held heading, so
picking hold again holds the heading the vessel has at that moment. Debris is
moved by the same formulas; a piece that would reach the air or the ground
during the warp is removed without an event.

## 6. The rocket

### Parts and the grid

One cell is 1 m. A part fills `[gx, gx+width) x [gy, gy+height)`; `+gy` is
toward the nose. Stack parts attach to anything they share an edge with. Side
parts (fin, leg, booster) grip only sideways: whatever is above or below them
does not hold them. For a side part `flip=False` means it hangs on the right
of its neighbour and reaches toward `+gx`; `RocketDesign.place` sets this for you.

Measured part numbers (`tools/sim_report.py`):

| id | name | size | mount | dry kg | fuel kg | thrust N | exhaust m/s | burn kg/s | gimbal deg | gyro N m | Cd | fin m2 | breaks at m/s | canopy m2 | escape N x s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pod | Lantern Pod | 2x2 | stack | 300 | - | - | - | - | - | 9000 | 1 | - | 12 | - | - |
| nose | Nose Cone | 2x2 | stack | 40 | - | - | - | - | - | - | 0.35 | - | 6 | - | - |
| tank_s | Short Tank | 2x2 | stack | 80 | 720 | - | - | - | - | - | 1 | - | 8 | - | - |
| tank_l | Tall Tank | 2x4 | stack | 150 | 1450 | - | - | - | - | - | 1 | - | 8 | - | - |
| engine | Bell Engine | 2x2 | stack | 220 | - | 25000 | 228 | 109.6 | 5 | - | 1 | - | 2.5 | - | - |
| engine_s | Wick Engine | 2x1 | stack | 90 | - | 15000 | 300 | 50.0 | 4 | - | 1 | - | 2.5 | - | - |
| booster | Kindling Booster | 1x4 | side | 90 | 520 | 20000 | 220 | 90.9 | - | - | 0.5 | - | 5 | - | - |
| decoupler | Ring Decoupler | 2x1 | stack | 30 | - | - | - | - | - | - | 1 | - | 8 | - | - |
| girder | Girder | 2x1 | stack | 25 | - | - | - | - | - | - | 1 | - | 8 | - | - |
| fin | Fin | 1x2 | side | 15 | - | - | - | - | - | - | 0.15 | 1.6 | 4 | - | - |
| leg | Landing Leg | 1x2 | side | 25 | - | - | - | - | - | - | 0.4 | - | 6 | - | - |
| parachute | Parachute | 2x1 | stack | 25 | - | - | - | - | - | - | 0.6 | - | 8 | 270 | - |
| canister | Sample Canister | 2x1 | stack | 60 | - | - | - | - | - | - | 1 | - | 6.5 | - | - |
| escape_tower | Escape Tower | 2x2 | stack | 110 | - | - | - | - | - | - | 0.35 | - | 6 | - | 10000 x 1.5 |

The last three rows are the parts story mode needed; they are also on the
workshop's second sprue for free flight. "canopy m2" is the parachute's
drag area (Cd x A) fully open; "escape N x s" is the escape motor's thrust
and burn.

### Placement and validation

`can_place`: inside the grid, cells free, and it must attach. The first part
can go anywhere. A stack part needs a neighbour beside it, or a stack part
above or below it. A side part needs a neighbour beside it.

`validate`: exactly one pod, everything connected, at least one engine that
can fire.

### Engines and fuel

- An engine with any part in the cell directly below its nozzle is **blocked**:
  no thrust, and a warning in `DesignStats` (unless the part below is a
  decoupler, which is the normal two-stage layout: the upper engine wakes up
  when the stage below is dropped).
- Engines draw from the tanks they can reach through attached parts **without
  crossing a decoupler**, lowest row first. Tanks side by side on one row
  drain together, equal kilograms from each, and a tank that runs short
  passes the rest of the draw on, so a mirrored rocket stays balanced as it
  empties. A row with one tank works as before.
- The throttle the engines follow eases toward `input_throttle` at
  `SIM_THROTTLE_SLEW` (5 per second, so 0.2 s from off to full).
- `Vessel.throttle` is what the engines are doing: current thrust divided by
  the thrust of every engine that can fire. It is 0 when the tanks are dry.
- **Boosters** carry their own fuel, cannot be throttled, light the first time
  the throttle is opened, and drop off by themselves when empty
  (`booster_dropped`), with a sideways kick and a tumble. Anything hanging on a
  booster goes with it. A booster that runs dry on the same step a part
  breaks drops one physics step later; a spent booster that the contact
  solver names as broken is destroyed (`part_destroyed`), not dropped.
- **Builder delta-v** (`DesignStats.delta_v`, `stage_delta_v`) follows the
  flight: it drains fuel in the same order, treats everything hanging on a
  booster (tanks, engines, fins) as leaving with it, and recomputes the stage
  after the boosters go. It matches the flown delta-v within 0.3 % for the
  starters and their common variants. Designs with several fuel groups
  burning at once are still pooled, an approximation.

### Staging

`World.stage()` fires the lowest decoupler. The part graph is flood-filled
without it; the group with the pod stays the vessel and every other group
becomes `Debris` (the decoupler goes with the group below it). Each piece keeps
the velocity its own centre of mass had, plus a separation impulse of
`SIM_SEPARATION_IMPULSE` (500 N s) shared so momentum is conserved.

The vessel's `x, y` is always its centre of mass. When the centre of mass
moves through the hull (fuel draining, a stage dropping), `x, y` follow it, so
no part jumps on screen. Use `vessel.com_grid()` as the sprite pivot.

### Steering and SAS

Torque comes from the pod's gyro (9000 N m) and from engine gimbal, which
tilts the thrust of every running engine by up to its `gimbal_deg`.

SAS modes: `off`, `hold`, `prograde`, `retrograde`, `up`. The controller asks
for a turn rate that is never more than it can stop in the angle left
(`sqrt(2 alpha_brake err)`), and close to the target becomes a critically
damped spring. The result does not overshoot or oscillate on any design:
tested with a 120 degree turn on four craft, the error only ever shrinks.

- Every craft is given at least `SIM_SAS_MIN_ACCEL` (0.35 rad/s^2) of turning
  authority, even if its gyro is far too small for its size. This is the
  "kinematic ease" fallback, expressed as a floor on torque.
- Releasing the stick in `hold` captures the heading where the current spin
  can be stopped, so the nose never bounces back.
- Manual steering is limited to `SIM_STEER_MAX_ACCEL` (so a tiny lander is not
  twitchy) and stops adding spin at `SIM_STEER_MAX_RATE` (0.7 rad/s, 40
  degrees a second), so a held key settles into a steady turn. Measured on
  the Starter about 2 s after liftoff: a 1 s hold leans about 33 degrees and
  settles about 45 once released (it was 61 and 159 at the old 2.5 rad/s); a
  180 degree flip by hand takes at least 4.5 s. The SAS modes (T) are not
  limited by it. Keep it at 0.7 or above: `test_steering_with_gyro_and_gimbal`
  fails at 0.6.
- Moving targets (prograde turns once per orbit) are tracked with feed-forward.
- On the ground with thrust below weight, SAS lets go so the craft settles
  onto its feet instead of balancing on one leg against the slope.
- `vessel.hold_angle` is the heading `hold` steers to. Autopilots write it
  every step.

### Aerodynamics

Each part is a drag source at its own centre:

- **Nose-first area** is the width of the part's top edge with nothing above
  it in the same column, times the part's `drag_coefficient`. A nose cone
  (0.35) on top therefore shields the whole stack; a bare pod pays full price.
- **Tail-first area** is the exposed bottom edge times 1.15 (flying backwards
  is a good brake).
- **Side-on area** is the part's height (side parts count 35 %) plus
  `fin_area * 2.2`.

Because each force acts at its part, stability emerges. Measured: flying at
60 m/s with the nose 15 degrees off the airflow and SAS off, after 2 s the
Starter (fins at the bottom) is at 5 degrees, the same rocket without fins is
still at 14.5, and with the fins moved to the top it is at 24 and diverging.
`DesignStats.cop` is the centroid of side-on area; the builder warns when it is
ahead of the centre of mass. Spin is damped in air by the same per-part drag
plus a small linear term.

### The parachute

`game/sim/parachute.py`. Each part with `chute_area > 0` has a state,
keyed by its `(gx, gy)`: **packed** (a blunt cap; its drag is the row's
`drag_coefficient`), **armed**, **open** or **spent**.

- `World.deploy_parachutes()` (the `C` key) returns `"open"`, `"armed"`,
  `"torn"` or `"none"`. Falling through air with nothing on top of the
  parachute, it opens now; otherwise (climbing, above the air, on the
  ground, under the escape tower) it arms. Pressing early is always safe.
- **Tearing is by dynamic pressure**, `0.5 * rho * v^2`, not by speed:
  opening against more than `SIM_CHUTE_OPEN_MAX_Q` (1100 Pa) tears it
  (`chute_torn`, then the part is destroyed). That is about 45 m/s at Earth's
  pad and much faster in thin air; `World.chute_safe_speed()` gives the safe
  speed here and now.
- An armed canopy opens by itself on the way down, in air, below
  `SIM_CHUTE_AUTO_Q` (800 Pa). It inflates over `SIM_CHUTE_INFLATE_S`
  (1.2 s) from 6 % of its area.
- An open canopy pulls against the air speed of the parachute part, so the
  vessel hangs nose-up under it; the swing is damped implicitly. While it
  pulls, the `hold` steering help lets go. A touchdown under an open canopy
  is safe up to `config.SAFE_LANDING_SPEED_CHUTE` (6 m/s).
- Once the vessel comes to rest the canopy is **spent** for good
  (`SIM_CHUTE_LANDED_SPENT`), so a lander can take off again.
- `World.canopies()` gives each canopy's anchor, angle and diameter for
  drawing (`SIM_CHUTE_RISER_M`, 11 m of lines). Drag only exists in air: on
  an airless moon a parachute does nothing.

### The escape tower

`game/sim/escape.py`. `World.fire_escape()` (the `E` key) needs a tower above
a pod in the same stack, fires once, and works on the pad:

1. The **pod group** (the pod and every part attached to it at or above the
   pod's bottom row: its parachute and the tower) stays the vessel; the rest
   becomes debris pushed back and away (`SIM_ESCAPE_DROP_KICK`, 400 N s).
   The throttle is cut.
2. The tower's motor pushes `escape_thrust` (10 000 N) for `escape_burn`
   (1.5 s) along the nose with `SIM_ESCAPE_SIDE_FRACTION` (30 %) of the push
   to the right, so the pod climbs off the rocket's line.
3. When the burn ends the tower lets go (`escape_jettisoned`,
   `SIM_ESCAPE_JETTISON_KICK` 260 N s) and the parachute under it can open.

Rails warp is refused while the motor burns (reason `motor`).

### Injected failures

`game/sim/failure.py`. `World.inject_failure(part_key, kind="joint_leak",
at_time=None)` plans a failure; `part_key` is a part id (the first such
part, lowest row then leftmost) or a `(gx, gy)` cell, and `at_time` is
**absolute** sim time (`world.time + delay`). Every `place_*` call and
`load_design` clears planned failures, so inject after placing. From
`at_time` the joint leaks (`failure` event): a side plume grows over
`SIM_LEAK_RAMP_S` (1 s), the joint is shoved sideways with
`SIM_LEAK_SIDE_FORCE` (2000 N), and a leaking engine loses
`SIM_LEAK_THRUST_LOSS` (15 %) of its thrust out of the side. A booster with
a leak keeps its grip when dry. After `SIM_LEAK_BREAKUP_S` (3.5 s) the stack
it is on breaks up (`breakup`): every part is flung apart
(`SIM_BREAKUP_KICK`). If that stack is still the vessel, the vessel crashes
with cause `breakup`; if the escape tower pulled the pod clear first, only
the abandoned debris comes apart. Rails warp is refused while a leak
pushes or one is due within 2 s (`failure.PENDING_BUSY_S`).

## 7. The ground

### Contact

The outline corners of the parts are tested against the terrain. A corner
under the ground gets a normal impulse and a friction impulse
(`SIM_CONTACT_FRICTION` = 0.25); `SIM_CONTACT_ITERATIONS` passes over all
touching corners per step. Sinking is pushed out by position only, so it adds
no energy. Rocking from corner to corner is damped (`SIM_CONTACT_SPIN_DAMPING`).

A corner shared by several parts belongs to the toughest of them, so a leg
(or a fin) beside an engine takes the knock.

### Damage

Decided before the impulses. For each corner moving into the ground:
`impact = hypot(normal speed, 0.35 * sideways speed)`.

- `impact > part.impact_tolerance`: that part is destroyed (`part_destroyed`).
  It soaks up `SIM_CRUMPLE_ABSORB` (half) of its tolerance in speed. Whatever
  is no longer attached to the pod falls off as debris.
- `impact > CRASH_SPEED` (22 m/s): the whole vessel is destroyed at once (`crash`).
- Losing the pod is a `crash` with cause `"pod"`.

Legs break at `config.SAFE_LANDING_SPEED` (6 m/s) and engines at
`config.SAFE_LANDING_SPEED_NO_LEGS` (2.5 m/s): `parts.py` reads those two
numbers from config, so "safe landing speed" means one thing everywhere.

What that feels like (measured on Earth, dropping upright):

| Touchdown | Starter (no legs, fins at the bottom) | Hopper (legs) |
|---|---|---|
| 2 to 3 m/s | fine | fine |
| 4 m/s | fins break | fine |
| 5 m/s | fins and engine break | fine |
| 6.5 to 7.5 m/s | fins and engine break | legs and engine break |
| 10 to 14 m/s | fins, engine and tank break; the pod is left standing | legs, engine and tank break; the pod is left standing |
| 16 to 20 m/s | everything goes, pod last: crash (cause `pod`) | the same |
| 25 m/s | crash at once (cause `impact`) | crash at once |

Tipping over is survivable. The rolling resistance slows the fall, and when
the three starter designs are pushed over on Earth and on the Moon nothing breaks:
they end up lying on their side, landed, with `upright = False`.

### Landing

- **touchdown** is emitted on the first contact after at least 0.25 s in the
  air. Its `safe` flag is true when nothing broke and the speeds and tilt are
  within the `SAFE_LANDING_*` rules in config (`SAFE_LANDING_SPEED_CHUTE`,
  6 m/s, under an open canopy; `under_chute` says which).
- **landed**: after `SIM_SETTLE_TIME` (0.4 s) nearly motionless with the
  centre of mass over its support (strictly between the outermost touching
  corners; `STABLE_MARGIN_M` = 0 in `game/sim/contact.py`), the vessel is
  pinned. A pinned vessel does
  not move at all (no resting jitter) until thrust exceeds its weight
  (`liftoff`). It still burns fuel if the throttle is open.
- **tipped_over** when it leans more than `SIM_TIP_OVER_DEG` (55) from the
  ground normal while touching.
- A landed vessel that is lying down (more than 20 degrees over) is let loose
  while the player steers, so the gyro can try to roll it back onto its legs.
  This works on the moons and not on Earth. If it ends up standing, a second
  `landed` event says so.

`SAFE_LANDING_SIDE_SPEED` was lowered from 3.0 to 1.5 m/s. On the low-gravity
moons a faster skid can trip a lander however low the friction is: the energy
needed to tip the Hopper over is `g * 0.56 m`, which on the Moon is a sideways speed
of 1.4 m/s.

### Worlds you cannot land on

On a body with `landable = False` there is no ground contact. Sinking below
the base radius is a `crash` with cause `"gas"` or `"star"`.

### Debris

A dropped piece falls under gravity and simple drag and keeps tumbling. When
it reaches the ground it emits `debris_impact`; below `SIM_DEBRIS_REST_SPEED`
(8 m/s) it stays where it lands, lying down, otherwise it is removed. Debris
does not collide with the vessel or with other debris. At most
`SIM_MAX_DEBRIS` (24) pieces are kept.

## 8. Trajectory prediction

`World.predict(max_patches=3, samples=128)` returns `TrajectoryPatch`es. Inside
one sphere of influence the path is a conic, so each patch is sampled straight
from the elements: no stepping.

A patch ends in one of four ways:

| `end` | Meaning | Next patch |
|---|---|---|
| `closed` | a full lap that comes back to the start | none |
| `impact` | the path meets the terrain (checked against the real heightmap) | none |
| `escape` | it leaves the sphere of influence | around the parent |
| `encounter` | it enters a moon's sphere of influence | around that moon |

Points are relative to the patch's body. For an encounter patch, draw them
relative to where the moon is now, or where it will be at `start_time`.

The conic is sampled uniformly in eccentric (or hyperbolic) anomaly, and
Kepler's equation gives the time of every sample directly. That makes the
encounter search cheap: the moon's position at each sample is one cosine away,
the first sample inside its sphere is refined by bisection.

Extra fields beyond the frozen ones: `start_time`, `end_time`, `period`,
`eccentricity`, `time_to_pe`, `time_to_ap`, `next_body_id`, `end_point`.

`predict` returns `[]` while landed or destroyed, and never raises. It is
cached: the same list comes back until a non-gravitational force acts, the
body changes, or `SIM_PREDICT_REFRESH` (0.25 s of sim time) passes. A fresh
one-patch prediction costs about 46 microseconds, two patches about 120.

Inside an atmosphere the line ignores drag: it is the vacuum prediction. Draw
it dashed there if you want to be honest about it.

`World.situation()`:

| Value | When |
|---|---|
| `crashed` | the vessel is destroyed |
| `landed` | pinned, or touching the ground and slower than 1 m/s |
| `flying` | inside an atmosphere, or sliding along the ground |
| `escaping` | open path, or apoapsis beyond the sphere of influence |
| `orbiting` | closed path with periapsis above the air and the hills |
| `suborbital` | anything else |

## 9. Events

`World.drain_events()` returns `SimEvent(kind, time, data)` in order. `x, y`
are relative to the body named in `body`.

| Kind | When | Data keys |
|---|---|---|
| `engine_on` | thrust goes from zero to something | `thrust`, `throttle` |
| `engine_off` | thrust goes to zero (cut, dry, crash, or entering rails warp) | `thrust`, `throttle` |
| `fuel_out` | throttle is open and no engine got any fuel; once per stage | `stages_left` |
| `liftoff` | thrust frees a landed vessel | `body`, `from_pad`, `thrust`, `mass` |
| `booster_dropped` | an empty booster falls away; one event per booster | `x`, `y`, `body`, `parts` (list of part ids), `side` (-1 left, +1 right) |
| `staged` | `World.stage()` fired a decoupler | `decoupler` (gx, gy), `dropped_parts`, `dropped_mass`, `stages_left`, `x`, `y`, `body` |
| `atmo_exit` / `atmo_enter` | crossing the top of an atmosphere that has drag | `body`, `altitude`, `speed` |
| `orbit_reached` | the situation becomes `orbiting`; once per orbit achieved | `body`, `pe_alt`, `ap_alt`, `period` |
| `soi_change` | the body in charge changes | `from`, `to`, `speed` (relative to the new body) |
| `touchdown` | first ground contact after time in the air | `body`, `speed` (along the ground normal), `side_speed`, `tilt_deg`, `safe`, `on_legs`, `hard` (something broke), `angle`, `x`, `y` (the corner that touched), `under_chute` |
| `landed` | the vessel comes to rest and is pinned | `body`, `angle`, `tilt_deg`, `upright`, `on_legs`, `on_pad`, `parts` |
| `tipped_over` | leaning past 55 degrees while touching | `body`, `tilt_deg`, `angle` |
| `part_destroyed` | a part broke on impact | `part_id`, `gx`, `gy`, `x`, `y`, `body`, `speed` |
| `crash` | the vessel is lost | `body`, `cause` (`impact`, `pod`, `gas`, `star`, `breakup`), `speed`, `x`, `y`, `angle` |
| `debris_impact` | a dropped piece reached the ground | `body`, `x`, `y`, `speed`, `mass`, `parts`, `id`, `resting` |
| `warp_dropped` | rails warp let go by itself (not in the frozen list) | `reason` (`engine`, `atmosphere`, `ground`, `soi_exit`, `soi_enter`, `contact`, `destroyed`), `message` |
| `chute_armed` | `C` armed a parachute that could not open yet | `part` (gx, gy), `x`, `y`, `body` |
| `chute_open` | a canopy opened (by `C`, or by itself) | `part`, `speed`, `q` (Pa), `auto`, `x`, `y`, `body` |
| `chute_torn` | a canopy opened too fast and tore (a `part_destroyed` follows) | `part`, `speed`, `q`, `safe_speed`, `x`, `y`, `body` |
| `chute_spent` | the canopy collapsed for good at rest | `part`, `x`, `y`, `body` |
| `escape_fired` | `E` fired the escape tower | `part`, `thrust`, `burn`, `dropped_parts`, `dropped_mass`, `speed`, `altitude`, `x`, `y`, `body` |
| `escape_jettisoned` | the tower's motor is spent and it falls away | `part`, `speed`, `altitude`, `x`, `y`, `body` |
| `failure` | an injected failure starts | `failure` (`joint_leak`), `part_id`, `part`, `breakup_in`, `x`, `y`, `body` |
| `breakup` | a leaking stack comes apart | `failure`, `part_id`, `on_vessel` (True: a `crash` with cause `breakup` follows), `pieces`, `x`, `y`, `body` |

`angle` is the world angle of the vessel's position on the body
(`vessel.up_angle()`), which is what `place_landed` takes. `EVENT_KINDS` in
`game/sim/events.py` lists every kind, and `EVENT_DATA` documents the newer
kinds' keys.

The placement helpers (`place_on_pad`, `place_in_orbit`, `place_landed`) emit
nothing. Being placed in orbit does not count as reaching it.

## 10. Tuning, as measured

Targets and what the tests prove (`tests/test_sim_tuning.py`):

| Target | Result |
|---|---|
| Starter reaches a stable low orbit under `GravityTurnAutopilot` | 201 x 189 m, periapsis 49 m above the air |
| ... in roughly 35 to 60 s | 37.6 s |
| ... with 20 to 35 % of its fuel left | 31.2 % (114 m/s of delta-v) |
| Explorer can reach and land on the near moon | flown end to end: orbit at 18 s, inside the Moon's sphere at 11.3 min, standing on the Moon at 17.1 min, touchdown at 1.2 m/s on its legs |
| ... with a margin | lander has 76 % of its fuel (217 m/s) left, 5 parts, enough to get home |
| Under 1 ms of sim per frame at 4x physics warp | about 0.05 ms (tested below 1.0) |

| design | parts | wet kg | dry kg | fuel kg | thrust N | TWR home | delta-v m/s | per stage | burn s | CoM gy | CoP gy | size m | warnings |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Starter | 5 | 2150 | 700 | 1450 | 25000 | 1.29 | 256 | 256 | 13.2 | 4.07 | 2.46 | 4x8 | none |
| Explorer | 12 | 4340 | 1130 | 3210 | 65000 | 1.66 | 462 | 201 + 261 | 13.2 | 5.08 | 4.35 | 6x12 | none |
| Hopper | 5 | 1240 | 520 | 720 | 15000 | 1.34 | 261 | 261 | 14.4 | 3.29 | 2.95 | 4x6 | none |
| cold_soak | 6 | 1025 | 305 | 720 | 15000 | 1.63 | 364 | 364 | 14.4 | 2.92 | 2.95 | 4x6 | No pod: nobody can fly it. |
| long_lantern | 10 | 4305 | 1095 | 3210 | 65000 | 1.68 | 339 | 339 | 19.8 | 4.70 | 4.53 | 6x13 | none |
| red_dust_lander | 6 | 2065 | 615 | 1450 | 15000 | 2.42 | 363 | 363 | 29.0 | 4.31 | 4.40 | 4x9 | none |
| first_flight | 8 | 1295 | 575 | 720 | 15000 | 1.29 | 244 | 244 | 14.4 | 3.35 | 3.20 | 4x7 | none |
| io_lander | 6 | 1265 | 545 | 720 | 15000 | 1.32 | 253 | 253 | 14.4 | 4.15 | 3.43 | 4x7 | none |

The last five rows are the story rockets (`game/sim/missions.py`), never
built in the workshop: `cold_soak` (the Sample Kettle; no pod, so
`validate()` refuses it), `long_lantern` (the Long Lantern),
`red_dust_lander` (the Second Wind; its TWR is on Mars), `first_flight`
(Round Before Tea's rocket) and `io_lander` (the Tinderbox, Warm Ground's
crew lander: legs, Wick engine, a girder, short tank and pod, and no
parachute, since Io has no air). Its TWR in the table is at Earth, where it
never flies; on Io (radius 150 m, gravity 1.0 m/s^2) it is 11.9 with a full
tank and about 24 at its story fill. The table shows
full tanks; a story flight starts with the fill in `MISSION_STARTS` or the
quest's own `Flight.fuel` (or a `Loadout`'s fill): the cold soak flies on 10 % (72 kg, about 1.4 s
of burn; it was 15 % until the scripted playtest of 2026-11-28, when the
flight climbed to about 500 m and took 38 s). Red Dust's descent starts at
`DESCENT_FUEL`, 75 %, and its climb at `CLIMB_FUEL`, 50 % (70 %, then
40 %, until 2026-11-30; `TANK_FUEL`, 70 %, when the spare tank is the cargo); Juno's
engine adds 400 kg to the climb (`ENGINE_KG`) and Pip's samples 120 kg
(`SAMPLES_KG`) (`game/content/story/tuning.py`). The Io lander flies on 12 %
(`IO_FUEL`, 86 kg): the tank is far bigger than Io needs. With three crew it
weighs 871 kg, 991 kg with the 120 kg data case (`IO_CASE_KG`); its vacuum
delta-v with the crew is 31 m/s at the full fill and 24 m/s at the "through
the ash" fill (`IO_PLUME_FUEL`, 9 %), where the climb needs about 19.

| flight to 200 m orbit | result | time s | Ap x Pe m | tank fuel left | stage dv left m/s | max q Pa | max g | sim us/step |
|---|---|---|---|---|---|---|---|---|
| Starter | orbit | 37.6 | 201 x 189 | 31.2 % | 114 | 322 | 2.22 | 10.3 |
| Starter (steep, turn_end=105) | orbit | 17.8 | 202 x 189 | 29.5 % | 109 | 67 | 2.37 | 11.1 |
| Hopper | orbit | 39.0 | 201 x 189 | 33.5 % | 114 | 331 | 1.96 | 10.4 |
| Explorer | orbit | 17.9 | 201 x 189 | 57.6 % | 64 | 87 | 2.67 | 14.1 |

| Explorer mission leg | result | mission clock | tank fuel kg |
|---|---|---|---|
| low orbit | ok | 18 s | 1250 |
| inside the Moon's sphere of influence | ok | 11.3 min | 979 |
| standing on the Moon | ok | 17.1 min | 550 |

Lander after touchdown: 76 % fuel, 217 m/s of delta-v left, 5 parts.

The Explorer is also flown to Mars: from a 200 m orbit with
`fly_interplanetary` (`game/sim/interplanetary.py`), then down with
`fly_landing`. The times are the mission clock. These two flights set the
Land on Mars goal's times (`GOAL_TIMES["land_mars"]` in
`game/content/tuning.py`):

| Explorer to Mars | result | burn at | burn m/s | in Mars's sphere | standing on Mars | delta-v left m/s | wall s |
|---|---|---|---|---|---|---|---|
| half-ellipse | landed | 22.1 min | 34.7 | 8.0 h | 9.6 h | 185 | 0.12 |
| faster arc (far side +15 %) | landed | 24.7 min | 34.7 | 5.8 h | 7.2 h | 179 | 0.14 |

**The story rockets, flown** (`tools/sim_report.py --fly`, the way
`tests/test_sim_missions.py` flies them; "from pad/base" is the distance
along the ground):

| mission | flight | result | time s | note | touchdown | from pad/base |
|---|---|---|---|---|---|---|
| cold_soak | pad -> above the air -> pad | landed | 23.2 | apex 191 m | 4.6 m/s safe | 0 m |
| long_lantern | pad -> low orbit (autopilot) | orbit | 18.4 | 197 x 185 m | - | - |
| long_lantern | leak T+2, tower fired 0.5 s later | landed | 24.5 |  | 4.6 m/s safe | 101 m |
| long_lantern | leak T+2, tower fired 1.5 s later | landed | 31.9 |  | 4.5 m/s safe | 137 m |
| long_lantern | leak T+2, tower fired 3 s later | landed | 54.9 |  | 4.5 m/s safe | 204 m |
| long_lantern | leak T+2, tower fired never | crash | 5.5 |  | - | 0 m |
| red_dust_lander | orbit 90 deg before the base -> base | landed | 53.9 | fuel 62 % | 1.2 m/s safe | 9 m |
| red_dust_lander | base -> low orbit, three crew | orbit | 20.7 | dv left 139 m/s | - | - |

`tools/sim_report.py --fly` does not fly the Io lander yet;
`tests/test_sim_missions.py` does, and these are its numbers (seed 7; "fuel"
is the share of the flight's own fill left):

| mission | flight | result | time s | note | touchdown | from camp |
|---|---|---|---|---|---|---|
| io_lander | 40 m orbit, 90 deg before the camp: a 0.3 throttle burn 7 deg out, then `LandingAutopilot` | landed | 38.1 | fuel 62 % | 1.2 m/s safe | 0 m |
| io_lander | camp -> 40 m orbit, three crew, fill 12 % | orbit | 11.5 | fuel 41 % | - | - |
| io_lander | camp -> 40 m orbit, three crew, fill 9 % (through the ash) | orbit | 11.4 | fuel 23 % | - | - |
| io_lander | camp -> 40 m orbit, three crew and the 120 kg case, fill 12 % | orbit | 11.5 | fuel 33 % | - | - |
| io_lander | camp -> 40 m orbit, three crew and the case, fill 9 % | orbit | 11.5 | fuel 12 % (tight) | - | - |

A full-power stop instead of the gentle burn lands 18 to 39 m short of the
camp (still inside its 100 m); a hard landing straight down at 7.9 m/s or
more knocks the Wick engine off. Thrust to weight is so high on Io that a
second of full power from the camp throws the lander out of Io's pull, so the
story's radio asks for a gentle `W` and never `Z`. The 40 m orbit (a lap of
110 s at 10.9 m/s) stays put at every warp level: Jupiter's pull never
reaches inside Io's sphere of influence, 1071 m from its centre.

Frost Morning's dawn launch leaks at T+2 and gives the player 3 s to fire
the tower (`game/content/story/tuning.py`); every tower fired inside that
window brings the pod down safely. The Mars climb takes about 21 s on the
autopilot, shorter than the story's budget for it.

**About the time to orbit.** On a 1 km world with 9 m/s^2 of gravity the
engine can only be on for about 10 s: orbit costs roughly 150 m/s including
losses, and lifting off at all needs more than 9 m/s^2 of thrust. How long the
whole ascent takes is therefore decided by the *coast*, which depends on how
flat the climb is, and hardly at all on the engine:

- the autopilot's default tips over early (fully over at 40 % of the
  atmosphere), burns low and fast, and coasts two thirds of the way round the
  world up to apoapsis: **about 38 s**;
- a steep climb (`turn_end=105`) reaches apoapsis almost overhead: **about 18 s**.

Both use the same fuel to within 2 %. A player flying by hand will land
somewhere in between. If the ascent should feel longer for everyone, the
honest levers are a larger world or weaker gravity (section 11), not the engine.

**About leaving by accident.** On a world this small, escape speed (134 m/s
at the surface) is only 1.55 times orbital speed, so any rocket that reaches
orbit with fuel to spare can also leave. Measured: a first-time player who
holds full throttle on the Starter and touches nothing else goes straight up,
runs dry at 13 s, and coasts out of Earth's sphere of influence 6.6 minutes
later with no fuel to come back. `World.situation()` turns to `"escaping"` at
about 11 s, which is the moment for a kind hint.

## 11. How to retune

Run `tools/sim_report.py --fly` and the sim tests after any of these.

| I want... | Change | Then check |
|---|---|---|
| more or less fuel left in orbit | `exhaust_velocity` of `engine` in `parts.py` (228 gives 31 %; about 2 points per 10 m/s) | `test_starter_arrives_with_20_to_35_percent_fuel` |
| a livelier or lazier liftoff | `thrust` of `engine` (25 kN is TWR 1.29 for the Starter) | time to orbit barely moves; fuel left moves a little |
| a longer or shorter ascent for everyone | the home row of `SYSTEM`: a bigger `radius` or smaller `gravity` both lengthen it | every number in section 3 moves; re-derive with the report |
| the autopilot's ascent time only | `TURN_END_ATMOSPHERE_FRACTION` in `autopilot.py`, or pass `turn_end` | 0.4 gives 38 s, 0.75 gives 18 s |
| a moon nearer, farther, bigger | its row in `SYSTEM` | its sphere of influence must stay inside the parent's (tested) |
| a new world | add a row (parents before children) | `test_sim_system.py`; a new world also goes in `test_tree_shape_and_lookup`, which lists every world's name, the Sun's planets and each planet's moons |
| a new part | add a row to `CATALOG` and its id to `PALETTE_ORDER` (without it the part never shows in the workshop); the art module can add a drawing later (a placeholder is drawn) | `test_frozen_part_fields_are_untouched` pins the set of ids: add the new id to its `frozen` dict |
| gentler or harsher landings | `SAFE_LANDING_SPEED*` and `CRASH_SPEED` in config, `impact_tolerance` in `parts.py`, `SIM_CRUMPLE_ABSORB` | `test_sim_contact.py` |
| less skidding, or less tripping over | `SIM_CONTACT_FRICTION`; raise it and landers trip on the moons, lower it and they slide further | `test_low_gravity_landing_with_some_sideways_speed_stays_upright` |
| snappier or calmer SAS | `SIM_SAS_GAIN` and `SIM_SAS_DAMPING` (keep damping at 4x gain for critical damping), `SIM_SAS_MIN_ACCEL` | `test_sas_hold_never_overshoots_or_oscillates` |
| faster or slower turning by hand | `SIM_STEER_MAX_RATE` (0.7 rad/s), `SIM_STEER_MAX_ACCEL` | `test_steering_with_gyro_and_gimbal` (fails below about 0.65), `test_the_nose_stops_near_where_the_steer_key_is_released` |
| when rails warp lets go near an airless moon | `SIM_RAILS_GROUND_LEAD` (20 s), `SIM_RAILS_GROUND_CLEARANCE`, `SIM_RAILS_MARGIN` | `test_rails_warp_stops_above_the_hills_of_an_airless_moon` |
| how hard rails warp looks for a moon | `SIM_RAILS_SEARCH_SAMPLES` (2048 per lap; the drawn line uses `SIM_PREDICT_SEARCH_SAMPLES`, 256) | `test_top_warp_does_not_miss_a_fast_pass_through_a_small_moon` |
| rails warp near its floor | `SIM_RAILS_FLOOR_SLACK` (0.01 m), `SIM_RAILS_MIN_TIME` (1.5 s) | `test_rails_warp_is_not_given_back_on_the_frame_it_dropped_at_the_floor`, `test_a_refused_warp_request_leaves_nothing_stale` |
| different warp levels | `WARP_LEVELS`, `PHYSICS_WARP_MAX` in config | `test_sim_warp.py` reads them, nothing is hard-coded |
| bumpier terrain | `terrain_amp` in the row, or the generators in `system_gen.py` | slopes above about 0.25 make craft slide; the test allows 0.45 |
| a gentler or stricter parachute | `chute_area` of `parachute` in `parts.py`; `SIM_CHUTE_OPEN_MAX_Q`, `SIM_CHUTE_AUTO_Q`, `SIM_CHUTE_INFLATE_S` in config | `tests/test_sim_parachute.py`; the cold soak in `tests/test_sim_missions.py` |
| a harder or easier abort | the leak (`SIM_LEAK_*`, `SIM_BREAKUP_KICK`) and the tower (`escape_thrust`, `escape_burn` in `parts.py`, `SIM_ESCAPE_*`); the story's window is `ABORT_WINDOW_S` in `game/content/story/tuning.py` | `tests/test_sim_escape.py`, `tests/test_sim_missions.py`, then `tools/story_smoke.py` |
| Mars bigger, smaller, airier | its row in `RED_DUST` | `tests/test_sim_red_dust.py`, `tests/test_sim_missions.py`, then `tools/story_smoke.py` (the story's clock and radio lines assume these times) |

To go arcade (no real orbits): replace `flight.advance` and let `predict`
return a short ballistic arc. Nothing outside `game/sim` needs to know.

## 12. Performance

Measured on an Apple M3 Pro, Python 3.12:

| What | Cost |
|---|---|
| fixed step, coasting in vacuum | 2.7 microseconds |
| fixed step, Starter under power in the air | 8 microseconds |
| fixed step, Explorer (12 parts, boosters lit) in the air | 13 microseconds |
| fixed step, Explorer resting on the ground unpinned | 28 microseconds |
| one frame at 4x physics warp (8 steps), powered, plus `predict` | about 0.05 ms |
| one frame at 1000x rails warp | 3.4 microseconds |
| `predict`, cached | 0.3 microseconds |
| `predict`, fresh, one patch / two patches | 46 / 120 microseconds |
| the whole Explorer moon mission (17 minutes of sim time) | 0.09 s |

Hot loops use plain floats and `math`. numpy is used only for arrays: terrain
generation and trajectory sampling.

## 13. Autopilots

In `game/sim/autopilot.py`. They only write what a player could
(`input_throttle`, `sas_mode`, `hold_angle`) and call `World.stage()`.

- `GravityTurnAutopilot(world, target_altitude, ccw=True, *, turn_end=None, ...)`:
  ascent, coast, circularise. `update(dt)`, then check `done` and `failed`.
- `TransferAutopilot(world, target_id)`: waits for the Hohmann phase angle,
  burns prograde until the prediction shows an encounter.
- `LandingAutopilot(world)`: deorbit, fall, brake along the gentlest constant
  deceleration that still stops in time, settle at 1.2 m/s.
- One-call flights that step the world themselves: `fly_to_orbit(world, altitude)`,
  `fly_transfer(world, "moon")`, `fly_landing(world)`. Handy for screenshot
  presets, though `place_in_orbit` and `place_landed` are instant.
- In `game/sim/interplanetary.py`, from a low orbit to another planet:
  `plan_departure(world, target_id)` plans the burn on the map's
  prediction, `PlanetTransferAutopilot(world, plan)` flies it, and
  `fly_interplanetary(world, "mars")` flies the whole leg into the target's
  sphere of influence. The moon transfer's way (wait for the angle, burn
  until the path meets the target) easily misses a planet that far off.
- In `game/sim/missions.py`: `mission_world(id, seed, time_of_day=None,
  start_time=None)` builds the right system at the right time with a story
  rocket at its start; `start_mission(world, id)` puts it back there;
  `fly_site_landing(world, burn_lead_deg)` flies from orbit down onto the
  pad or the Mars base (tests and the sim report use it). The story
  director flies crewed launches with a `GravityTurnAutopilot`, and the
  story smoke uses `LandingAutopilot` as the hands for Red Dust's last
  metres.

## 14. Known limitations

- **No rotation of worlds.** Surface speed is inertial speed. A day and night
  cycle would be cosmetic, or a real rotating frame later.
- **One vessel.** `World.vessel` is a single object; debris is not controllable.
- **Debris is simple.** It does not collide with the vessel or other debris,
  uses a point-mass fall with one drag area, and is removed without an event
  if it would land during rails warp or leaves its sphere of influence.
- **No heating and no structural failure** beyond the injected joint leak.
  There is a parachute part now, but none of the starter rockets carries
  one, so in free flight coming back to Earth is survivable only under power
  unless the player adds one: a bare pod dropped from the top of the air
  arrives at 43 m/s (it would be 50 in a vacuum), and an empty Starter
  knocked out of a 200 m orbit arrives at 72 m/s. With a perfectly timed
  burn the Starter needs about 110 m/s of braking; a hand-flown orbit leaves
  about 85. The measured options are in [ROADMAP.md](ROADMAP.md) section 4.
- **A canopy is drawn at its real size**: the parachute's 270 m2 of drag area
  makes a canopy about 15.7 m across over a 2 m pod.
- **Thrust does not depend on air pressure.** One exhaust velocity per engine.
- **Fuel has no slosh and no level.** A tank's mass sits at its centre.
- **Prediction ignores drag** and only finds encounters it can sample (256
  samples per patch). A pass that grazes a sphere of influence between two
  samples can be missed by the drawn line until the vessel is closer. Rails
  warp searches with 2048 samples per lap and no longer misses them.
- **Rails warp around a moon stops 13 m above its highest hill**, so very low
  orbits of airless worlds cannot be warped. On a path that meets the ground
  it lets go 20 s before reaching that height, which leaves time to brake.
- **Contact uses part corners only.** A long flat side resting across a sharp
  ridge can sink into it between corners. Terrain is gentle enough that this
  has not been seen.
- **A spinning fall can beat the cascade.** Damage is per corner; an odd
  tumbling impact can break a part higher up before one lower down.
- **Toppling is slow and soft.** `SIM_CONTACT_SPIN_DAMPING` makes a falling
  rocket lean over at a stately pace and never break. Lower it for a harder fall.
- **The gravity-turn autopilot assumes it starts on the ground** and that the
  first stage can lift off. It does not plan around mountains (there are none).
- **Terrain that the renderer draws as sea is still solid ground** to the sim.

## 15. Beyond the frozen interface

Additions the integrator can rely on (all in the report this module shipped with):

- `Body`: `landable`, `terrain_max`, `terrain_min`, `refresh_terrain()`,
  `terrain_sample()`, `terrain_heights()`, `local_position_at()`,
  `local_velocity_at()`, `circular_speed()`, `circular_period()`,
  `escape_speed()`, `orbit_speed`, `low_orbit_altitude`, `mean_motion`.
  After editing `body.terrain` in place, call `body.refresh_terrain()`.
- `SolarSystem`: `pad_angle`, `extent`.
- `RocketDesign(name="Untitled", parts=None)`, plus `as_tuples()` (the shape
  `game.art.render_design` takes), `side_flip_for()`, `is_connected()`,
  `working_engines()`.
- `DesignStats`: `stage_delta_v`, `burn_time`, `part_count`.
- `Vessel`: `hold_angle`, `thrust_now`, `max_thrust`, `throttle_command`,
  `stage_fuel`, `stage_fuel_capacity`, `booster_fuel`, `fuel_fraction`,
  `inertia`, `in_contact`, `air_density`, `dynamic_pressure`, `stages_left`,
  `altitude_asl()`, `radius()`, `tangential_speed()`, `tilt()`,
  `grid_to_local()`, `delta_v_left()`, `has_legs()`, `set_fuel_fraction()`.
- `World`: `simulate()`, `orbit()`, `apsides()`, `state()`, `on_pad()`, `on_rails`,
  `warp_message`, `step_fraction`, `load_design()`, `invalidate_prediction()`,
  and keyword options `angle`, `drop_stages`, `fuel_fraction` on the placement helpers.
- Added for story mode: `World(system, design, *, start_time=0.0)`;
  `generate_system(seed, system="sol")` and `system_gen.SYSTEMS` (the
  system was called `"tarn"` then);
  `SolarSystem.name`, `sites` and `site(name)`; on `World`,
  `deploy_parachutes()`, `arm_parachutes()`, `canopies()`,
  `chute_safe_speed()`, `chute_state()`, `chute_states()`, `chute_open()`,
  `fire_escape()`, `escape_ready()`, `escape_burning()`,
  `inject_failure()`, `leaking()`, `clear_failures()`; on `Vessel`,
  `set_cargo(kg)` (crew and samples), `hanging` (under a canopy) and
  `extra_plumes`; on `PartDef`, `chute_area`, `escape_thrust`,
  `escape_burn`; the world clock in `game/sim/clock.py`; the story rockets
  in `game/sim/missions.py`.
- Added with the real Solar System: `system_gen.LEGACY_IDS` and
  `LEGACY_SYSTEMS` (an old id or system name finds what it became, through
  `SolarSystem.get` and `generate_system`), `SolarSystem.aliases`, and
  `game/sim/interplanetary.py`.
- `Vessel.fuel` and `fuel_capacity` count every tank still attached, all
  stages together, boosters excluded. For "this stage only" use `stage_fuel`.
- `Vessel.altitude()` is the height of the rocket's *base* above the terrain
  below, so it reads 0 when standing. `altitude_asl()` is the centre of mass
  above the base radius, which is what the atmosphere and the orbit numbers use.
