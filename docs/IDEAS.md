# Idea bank

Everything the ideation pass produced on 2026-11-27, with the verdict each idea
got from an independent skeptic. Nothing here is thrown away: an idea that was
cut for a 48-72 hour jam may be exactly right once the theme is known.

How to read the tables:

- **Fun** and **Unique** are the skeptic's scores out of 5. Uniqueness was
  marked down hard for anything that is another game's signature feature.
- **Hours** is the skeptic's realistic estimate for an AI-assisted solo coder,
  including tuning and bug-fixing. The brainstormers' own estimates were
  roughly half of these.
- **Lite** is the cheapest version that keeps the magic.

The chosen direction and the reasons are in [DESIGN.md](DESIGN.md).

## 1. Mechanic hooks

| Idea | One line | Verdict | Fun | Unique | Hours | Lite |
|---|---|---|---|---|---|---|
| **Furnace Core** | No fuel tanks. One furnace burns the rocket itself, part by part | Keep | 5 | 4 | 10 | 7 h |
| **Scar Tissue** | Worlds keep every crater; dropped stages are shovels that uncover buried vaults | Simplify | 4 | 4 | 19 | 8 h |
| **Leapfrog** | Every landing site becomes your next workshop, with only what survived | Simplify | 4 | 4 | 22 | 8 h |
| **Beat Engine** | Engines fire on a 16-step loop; a well-built rocket grooves | Simplify | 3 | 5 | 20 | 3 h (audio only) |
| Brushfire Hulls | Paint the rocket cell by cell; physics per cell | Cut | 4 | 3 | 28 | - |
| Orbit Weave | Completed orbits become permanent rails you can ride | Cut | 3 | 4 | 17 | 1.5 h (trophy thread) |
| Echo Window | Fly a mission alongside recordings of your past flights | Cut | 3 | 2 | 22 | 1.5 h (ghost trail) |
| Lightlag | Commands travel at a finite speed; build reflexes into the rocket | Cut | 2 | 2 | 17 | 1 h (contact switch part) |

### Notes on the survivors

**Furnace Core.** The skeptic's pick for best single hook: it reads in five
seconds and shows in the first thirty seconds of the first flight. Jam cut: one
exhaust velocity for everything, burn value proportional to mass, a fed part
turns into a capped hopper over about 1.5 s (the cap doubles as the overheat
rule), a HUD silhouette with number keys, a two-press confirm on the payload,
and a launched-versus-arrived debrief. Tune it with a headless delta-v script.

**Scar Tissue.** Makes the judge's inevitable first crash spectacular,
permanent and useful. Jam cut: crater depth scales with the square root of
impact energy; a flash, a shock ring and 150-300 ejecta particles; two or three
buried vaults per world found by a ping; landing intact beside an exposed vault
claims it. Cut the orbiting debris ring (it can make the game unwinnable). The
architecture mostly supports this: terrain is a heightmap that collision and
the shader share. Keeping craters across scene changes still needs the
session (ARCHITECTURE.md section 6, "Add crater digging").

**Leapfrog.** Structurally the smartest: landing quality becomes inventory, so
the three pillars are one loop. It is content-hungry and its payoff sits behind
an off-world landing most judges will not make. Treat it as the 72-hour stretch
or the post-jam direction.

**Beat Engine.** The most original and the riskiest; pulsed thrust undermines
fine landing control. What survives is the audio identity: everything
synthesised, nothing silent.

### Combinations the skeptic recommended

1. **Furnace Core + Scar Tissue lite** (about 15 h): "burn it, drop it, or land
   on it". Every part has three fates. Both hooks fire in the first flight
   whether it succeeds or fails, and each fixes the other's weakness.
2. **Furnace Core + Leapfrog lite**: "what you do not burn is your next
   rocket". Tighter concept, about 3 h over budget, needs three worlds.

Neither is the current direction because both were proposed before the tone
was set to cozy. Furnace Core fits "carry the light" well if the theme leans
that way: the flame is hungry.

## 2. Personality, feel and discovery

| Idea | One line | Verdict | Fun | Unique | Hours | Lite |
|---|---|---|---|---|---|---|
| **The Pilot Lights** | The crew is a living flame that is also an instrument | Simplify | 4 | 4 | 9 | 4 h |
| **The Black Box** | Every ending becomes a short typed flight report with a cause and a hint | Simplify | 5 | 3 | 22 | 7 h |
| **Cold Open** | No menu: boot on the pad, title at the edge of the atmosphere | Simplify | 4 | 3 | 11 | 3 h |
| **The Orbit Is the Instrument** | The score is your trajectory; it resolves when the orbit closes | Simplify | 4 | 4 | 14 | 6 h |
| The Steady Hand | Heading hold, slow time, a landing aid | Simplify | 3 | 1 | 12 | 4 h (core cost) |
| Christening and Epithets | Generated rocket names and an earned epithet per flight | Simplify | 3 | 2 | 9 | 1.5 h |
| The Cabinet of Oddities | Each world breaks one rule and hides one curio | Simplify | 4 | 2 | 24 | 3 h (one oddity) |
| Postcards from Elsewhere | Photo mode that prints a stamped postcard | Cut | 2 | 2 | 10 | 0.5 h (screenshot key) |

### Notes

**The Pilot Lights** became the lantern in [DESIGN.md](DESIGN.md). Lite
version: one flame in one jar, drawn large as the central instrument, leaning
with acceleration, rounding to a blue sphere in free fall, with one smoothed
danger score for colour and size. Cautions from the originality review: no
face, and not in a corner portrait strip.

**The Black Box.** Best fun per hour. Lite version: a ten-second telemetry
buffer feeds ten to twelve prioritised cause rules, each with two phrasings and
a real hint, a generic fallback, four stamps, and instant relaunch. Cut the
replay cameras and GIF export. A human hour spent editing the cause lines is
the best use of a teammate.

**Cold Open.** Most of the value is two things: booting on the pad instead of
a menu, and the title card at the edge of the atmosphere. Let real physics
produce the first failure.

**The Orbit Is the Instrument.** With no sound designer, synthesised audio is
the only audio the game can have, so half the cost is unavoidable. The coding
agent cannot hear: budget one human listening pass.

**The Steady Hand** is the genre standard and earns no originality points, but
a judge who cannot land in three minutes never sees the rest. Its essentials
are counted as core-loop cost. Implement heading hold so it cannot oscillate
on any design.

**The Cabinet of Oddities.** A small system where each world has one strange
rule is close to a famous exploration game's signature, so keep it to one
oddity: an unlit moon that shows only by hiding stars and by bending your
predicted path toward apparently empty space. Leave one oddity slot empty to
fill after the theme is announced.

### Combination the skeptic recommended

**Black Box lite with names and epithets + one Pilot Light + Cold Open lite**
(about 15 h). They form one ninety-second sequence every judge sees, share one
telemetry buffer, and are all data tables that can be re-skinned to a theme in
about an hour each. This is the basis of the current direction.

## 3. Visual identities

All four can be produced entirely by code. Ranked by impact per hour for a
CPU-only renderer; the GPU pipeline makes the fourth much cheaper than listed.

| Rank | Identity | Mood | Hours (CPU) |
|---|---|---|---|
| 1 | **Phosphor Draft** | A living engineering drawing on a vector display: glowing strokes on ink-dark glass | 9 |
| 2 | **Riso Postcard** | Two-ink travel brochure: flat shapes, halftone dots, visible paper | 16 |
| 3 | **Paper Orrery** | A handmade tabletop diorama: cut card, split pins, string | 20 |
| 4 | **Terminator Line** | Awe and scale: one hard sun, thin glowing atmospheres | 27 |

The user chose "shader-painted cosmos", which is the fourth identity warmed up:
softer light, warmer palette, deep indigo instead of black. Ideas worth
stealing from the others whatever we do:

- **Phosphor Draft:** phosphor persistence trails on orbit lines; a blueprint
  look for the map view and the workshop.
- **Riso Postcard:** the first touchdown on a new world snaps into a postcard
  with a stamp of the rocket you built, saved to disk.
- **Paper Orrery:** the map view as a mobile hanging from strings. Worth a
  serious look if the theme points at handmade, toys or small things.
- **Terminator Line:** one consistent sun for everything; eclipse lighting; a
  rocket shadow that slides in to meet the landing legs (a free altimeter);
  the orbital sunrise.

## 4. Rendering techniques

From the render-technology study, ordered roughly by impact per hour. The
"Hours" and "Wow" columns are that study's estimates.

| Technique | Hours | Wow | Notes |
|---|---|---|---|
| HDR bloom | 3 | 5 | Soft, wide; the base of the whole look |
| Additive particle exhaust and smoke | 3 | 5 | Thin in air, wide in vacuum |
| Procedural planet shader with atmosphere and terminator | 4.5 | 5 | The face of the game |
| Continuous ground-to-orbit zoom with 2.5D layering | 4 | 5 | One camera, no cut |
| Re-entry plasma | 3.5 | 5 | Driven by a heat-flux value the sim can supply |
| Gravitational lensing for an anomaly world | 2.5 | 5 | One texture lookup; a strong oddity |
| Starfield with twinkle and nebula | 2.5 | 4 | Twinkle only inside an atmosphere |
| Heat shimmer and shockwaves | 2 | 4 | Shimmer vanishes in vacuum |
| Screen shake, chromatic aberration, hit-stop | 1.5 | 4 | Driven by one "trauma" value |
| Engine light on hull and ground | 3 | 4 | The pad lights up at ignition |
| Sun rays, lens flare, eclipse ring | 2 | 4 | Gives an orbital sunrise every lap |
| Glowing orbit trails and trajectory | 2 | 3 | Bloom makes them neon for free |
| Filmic finish: tonemap, vignette, grain, dither | 1 | 3 | Dithering removes sky banding |
| Procedural parts with normal maps | 4.5 | 3 | Rockets relight as they turn |

Which of these are in the build today is listed in [GRAPHICS.md](GRAPHICS.md).

## 5. Where the raw material is

The full ideation output (longer descriptions, risks, theme notes for every
idea, sources for every technical claim) is in
[research/ideation/](research/README.md).
