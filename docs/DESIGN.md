# Design

**This is the original game brief**, written on the planning day before the
jam theme was announced, and kept as it was written; its pillars and tone
still hold. Two other documents carry "design" in their name: the story of
every design choice made since, and why, is
[handbook/design.md](handbook/design.md); the visual system's reference
(tokens and components of the Sprue and Decals interface) is
[DESIGN.md](../DESIGN.md) at the project root.
[handbook/README.md](handbook/README.md) says which is which.

**Status today.** The theme is **Be Fast**; what it changed is in
[THEME.md](THEME.md). Since this brief the game gained a menu, timed goals
and the candle, story mode ([STORY.md](STORY.md)), parachutes and an escape
tower, and the pixel interface. Where the brief and the game differ, the
game (the code, and the [README](../README.md)) is right. See
[ROADMAP.md](ROADMAP.md) for the plan and [DECISIONS.md](DECISIONS.md) for
how to undo any choice.

The interface was redesigned separately as Sprue and Decals;
[PRODUCT.md](../PRODUCT.md) at the project root records the product facts
that work started from.

## The pitch

> **Far Lantern** (working title). Build a little rocket, carry a living flame
> across a pocket-sized solar system, and wake up the dark worlds you land on.

A cozy rocket-building and spaceflight sandbox with real orbital mechanics on
tiny storybook planets. It is an original game in the rocket-sandbox genre, not
a recreation of any existing one.

## The brief

These are the answers from the planning interview on 2026-11-27.

| Question | Answer |
|---|---|
| Build time | 48-72 hours |
| Jam theme | Not announced yet |
| Who builds | Claude writes nearly all the code now; human teammates join later |
| Heart of the fun | Build and tinker, pilot and land, explore and discover |
| Physics | Real orbits at toy scale |
| Look | "Shader-painted cosmos", all drawn by code |
| Platform | Desktop, GPU shaders allowed |
| Tone | Cozy and wondrous |
| Engine | Python and Pygame |

## Pillars

1. **Build and tinker.** Snap a rocket together from a handful of parts on a
   grid. The centre of mass, centre of pressure and thrust line are drawn live,
   so a design that will flip or spin is visible before launch, and a design
   that fails does so for a reason the player can see.
2. **Pilot and land.** Real gravity, real orbits, a predicted-trajectory line.
   Assists are on by default so anyone can reach orbit in their first few
   minutes: heading hold, and a landing aid on the way down. Slow time is
   planned, not built: the only slow motion today is the 1.3 s after a crash.
3. **Explore and discover.** A small system of strange little worlds. Reaching
   one changes it.

## The core loop

```
build on the pad -> launch -> reach orbit -> transfer -> land -> the world wakes -> build again
        ^                                                                              |
        +------------------ crash: a gentle report, a hint, back to the pad -----------+
```

## Why tiny planets

The home world is about one kilometre across its radius. Consequences:

- Orbit takes well under a minute, and one lap takes about a minute and a half.
- The whole planet, its atmosphere glow and its day-night line fit on screen at
  once, so the shader work is always in view.
- The curve of the horizon is visible from the launch pad.
- Trips to a moon are a few minutes with time warp.

The cost is that numbers are toy numbers (orbital speed is under 100 m/s). The
game never claims otherwise.

## The proposed hook: carry the light

Two small ideas that reinforce each other. Both are isolated in
`game/content/` and can be switched off in `game/config.py`.

**The lantern.** The pilot is a small living flame riding in a glass jar. It is
drawn large in the HUD and it is a working instrument:

- it leans away from acceleration, so it is pinned flat during a hard burn;
- in free fall it stands up and rounds into a calm blue sphere, which is what
  real flames do in microgravity;
- it shrinks and whitens as danger rises (closing speed, low fuel, spin);
- a crash only blows it out. A match relights it on the pad.

**Waking worlds.** Other worlds start dormant: dim, grey and unlit. Landing
gently on one wakes it. Colour floods in, the atmosphere glows, lights appear
on its night side, and a rising arpeggio plays (a one-shot today; no lasting
layer joins the music yet). Progress is visible on the map as the system
fills with light.

Why this one:

- It reads in one sentence and shows in the first screenshot.
- It suits the cozy tone. Failure is a puff of smoke and a relight, not a death.
- It needs no artist: it is particles, glow and a shader blend.
- It ties the three pillars together: you build to reach, fly to land, and
  landing is the discovery.
- It bends to many themes (light and dark, spread, connection, keep it alive,
  growth, home, fragile, delivery, warmth).

**Guardrails from the originality review.** Keep the flame abstract: no face,
no mouth. Do not put crew portraits in a corner strip. Do not frame the system
as a repeating time loop. Do not build the game around signal delay.

## Alternatives we may switch to

The ideation pass produced sixteen ideas and stress-tested each. The full bank
with scores and realistic hours is in [IDEAS.md](IDEAS.md). The three
strongest alternatives:

| Hook | One line | Best if the theme is about... |
|---|---|---|
| **Furnace Core** | No fuel tanks: the engine burns the rocket itself, part by part | sacrifice, less is more, running out, consume |
| **Scar Tissue** | Worlds keep every crater; dropped stages are shovels that dig up buried secrets | beneath the surface, consequences, leave a mark |
| **Leapfrog** | Wherever you land becomes your next workshop, with only the parts that survived | journey, no way back, make do, adapt |

Furnace Core pairs naturally with the lantern (the flame is hungry and you feed
it parts). Scar Tissue is mostly possible in the architecture: terrain is a
heightmap ring that the renderer and the collision code both read. What is
missing is keeping edited terrain across scene changes
([ARCHITECTURE.md](ARCHITECTURE.md) section 6).

## The first ninety seconds

A jam judge gives each entry a few minutes. The opening is designed so every
judge sees the best of the game without a tutorial:

1. No menu. The game boots on the launch pad at dawn with a rocket ready and
   one pulsing key hint.
2. Ignition. The flame in the jar is pressed flat. The sky fades from blue to
   indigo to stars as the rocket climbs.
3. At the edge of the atmosphere the title fades in across the curve of the
   planet.
4. The first rocket is honestly under-fuelled. It falls. Slow motion, a puff of
   smoke, and a warm flight report with a real hint.
5. A match strikes. The workshop opens on the pad with the same rocket loaded.

**In the game today.** Step 1 changed: the game opens on a menu, the lid of
a model-kit box, and its FREE FLIGHT takes a first-time player straight onto
the pad with one key call-out (two key presses from boot to the pad;
[DECISIONS.md](DECISIONS.md) entry 32). Steps 2, 3 and 5 are built as
written (the pad sits in mid-morning light rather than at dawn). Step 4
differs: the first rocket is the ordinary Starter, which can reach orbit if
flown well. A player who only holds the throttle sails away from the home
world instead of falling back, so that ending gets the report card too
("Too much rocket, all of it pointing up"). Whether the first rocket should
be made honestly under-fuelled is a playtest question
([DECISIONS.md](DECISIONS.md), entry 17).

## What makes it stand out

- A mascot that is also an instrument, made of light.
- Worlds that visibly change because you visited.
- The workshop is the launch pad: no scene cut between building and flying.
- One continuous zoom from a rivet to the whole solar system.
- Crashes are rewarded with a short, kind, funny report that teaches.
- Sound is synthesised from the flight itself: an uneasy interval while you are
  sub-orbital resolves into a chord the moment your path closes into an orbit.
- A look built from shaders: lit spheres, atmospheres, bloom, particle plumes.

## Tone and writing

Warm, gentle, a little funny. Encouraging rather than sarcastic. Short
sentences. A failed flight is "briefly airborne", not a disaster. Nearly all
player-facing text lives in `game/content/strings.py` so a writer can edit it
in one place; the exceptions (part and world names, the workshop's warnings)
are listed in [AGENTS.md](../AGENTS.md) section 5, rule 3.

## Scope of the mockup

The mockup is theme-agnostic on purpose. It exists to prove the core loop, the
look and the architecture.

| In the mockup | Planned for the jam | Deliberately out |
|---|---|---|
| Grid builder with live stats | Structural failures with warning glow | Docking and rendezvous |
| Real orbits, trajectory line, time warp | Re-entry heating | Multiple controllable vessels |
| A star, the home world and two moons, a lava world, a gas giant and its moon | Per-world strange parts | Multiplayer |
| Landing, crashing, staging, boosters | Parachutes | A tech tree or economy |
| Shader planets, bloom, particles | Crater digging (if the theme suits) | Browser build |
| Lantern flame and waking worlds | The dark moon oddity | Bundled art or audio files |
| Synthesised audio | Save and resume a whole session | |
| Flight report card | A proper title and ending | |

See [handbook/explanation.md](handbook/explanation.md) for what actually works today.

## Open questions

1. When does the jam start, and do its rules allow code written beforehand? If
   not, the mockup is a reference to rebuild from, not something to submit.
2. Is the working title acceptable until the theme is known?
3. Which of the alternative hooks should we prototype next if the theme does
   not suit "carry the light"?
4. Will a human do a listening pass on the audio? The coding agent cannot hear.
