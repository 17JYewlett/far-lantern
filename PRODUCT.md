# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Python 3.12, pygame-ce 2.5, moderngl 5 (OpenGL 3.3 core), numpy. A desktop
game in its own window, not a browser product: "web" above is only the
nearest value this schema offers, and no mobile or browser guidance applies.
The interface is drawn by code onto a pygame Surface and composited over an
HDR scene rendered with shaders. Default window 1280x720; 1024x576 and
1920x1080 are also exercised.

## Users

- **Jam judges and jam players** (primary). They open the entry on their own
  laptop or desktop, give it a few minutes with keyboard and mouse, and decide
  from the first screens whether to keep playing. Many will only ever see a
  screenshot or a short clip on the jam page.
- **Teammates who join later**, human and coding agents. They need to change
  the look and the wording without reading the whole codebase.

## Product Purpose

Far Lantern (working title) is a cozy rocket-building and spaceflight sandbox
for a 48-72 hour game jam. The player snaps a small rocket together on the
launch pad, flies it with real orbital mechanics around pocket-sized planets,
and wakes the dormant worlds they land on. Success for the jam: a judge
reaches something memorable (an orbit, a landing, or a funny, kind crash
report) inside their first few minutes, and remembers which game it was.

## Positioning

- The pilot is a living flame in a jar that is also the flight instrument: it
  leans with acceleration, rounds into a blue sphere in free fall, and shrinks
  when things look bad.
- Worlds visibly change because the player visited: landing wakes them.
- Real orbits at toy scale: the whole planet fits on screen, orbit takes under
  a minute, and the curve of the horizon is visible from the pad.
- The workshop is the launch pad: no cut between building and flying.
- Failure is a puff of smoke and a short, kind report that teaches.

## Operating Context

Played in short sessions with keyboard and mouse, usually with no
instructions read first. The game opens on a menu (Learn to fly, Free flight
or Story). A first-time player finds Learn to fly highlighted: a story of
about three minutes that teaches a first flight over the radio, one key a
step, each step with its own key call-out. Free flight's first run starts on
the pad with one key hint, whose plate then carries on through the climb one
numbered step at a time. Five situations carry the interface: the menu and
story picker, the workshop (build on a grid, read live mass,
thrust and balance), flight (altitude, speed, fuel, heading, the predicted
path, time warp), the map (where the worlds are and where the path goes), and
the flight card shown after a crash or a landing.

## Capabilities and Constraints

- The game is drawn by code and its sound effects are synthesised. The bundled
  files are one font (below) and six music tracks with their covers
  (`assets/music/`).
- **Fonts:** open-licence typeface files may be bundled in the project (agreed
  2026-11-27). Each download is named, with source and size, and confirmed
  first. Jersey 10 (SIL OFL) is bundled in `assets/fonts/` with its licence
  (2026-11-27); stencil numerals are drawn in code.
- Player-facing text lives in `game/content/strings.py`. Colours and fonts are
  roles in `game/theme.py`. Interface sizes and styles are tables in
  `game/ui/style.py`.
- The jam theme is **Be Fast** (announced 2026-11-27; docs/THEME.md): timed
  flights, a candle that burns down, and story mode with three stories of
  at most 4 to 5 minutes each, the first of them the tutorial (2026-11-28). Theme-dependent pieces stay isolated in
  `game/content/` behind switches in `game/config.py`.
- An original game in the rocket-sandbox genre. No names, characters, art or
  interface borrowed from an existing game.
- Undecided: whether the jam's rules allow code written before the theme and
  AI-made assets; whether the working title stays.

## Brand Commitments

- Working title: **Far Lantern**.
- Tone: cozy and wondrous. Warm, gentle, a little funny. Encouraging, never
  sarcastic or grim.
- The flame stays abstract: no face, no mouth.
- Stated by the user on 2026-11-27:
  - The first mockup's look reads as generic AI output in three places: the
    HUD and panels, the type and labels, and the colours. The rockets and
    worlds were not named.
  - The whole look may be replaced. Game rules, the information shown and the
    wording stay.
  - "I quite like the pixel art style."

## Evidence on Hand

- A working mockup of the whole loop, checked by scripts and screenshots only.
  No human had played it when this was written.
- `tools/shots.py` and `tools/smoke.py` regenerate screenshots of every
  situation in a hidden window.
- The game design, alternatives and decisions: `docs/DESIGN.md`,
  `docs/IDEAS.md`, `docs/DECISIONS.md`.
- There are no player quotes, ratings, press or jam results. Do not invent any.

## Product Principles

1. The first ninety seconds carry the game: a judge sees its best without a
   tutorial.
2. The hook drives the interface. The lantern is an instrument, not a mascot
   in a corner.
3. Failure is kind and teaches something true.
4. Made by code: no asset pipeline, so anyone on the team can change anything.
5. Nothing is locked until the theme is known. Every choice has a documented
   way back.
