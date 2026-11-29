# The Far Lantern handbook

This folder explains the whole project to someone who has never seen it: an
engineer, a coding agent (Claude or another platform), a writer or a
reviewer who must work on it unsupervised. It was written on 2026-11-28,
after the menu, story mode and the pixel interface were built, and
fact-checked against the code the same day. On 2026-11-29 (Stage 9) it was
brought up to date for the playtest's changes (Stages 1 to 7.5 of
[../IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md)): the 1600x900
window, the real Solar System, the flight-only story clock, controllers and
the Controls page. The code is the final word: where
a document disagrees with `game/`, `tests/` or `tools/`, the code wins, and
the document should be fixed. The one thing the code cannot check is the
summary of the real Challenger events behind Frost Morning
([explanation.md](explanation.md) section 14.1): a person must verify it
against primary sources before any of it reaches a player.

The working instructions for agents (commands, rules, how to work beside
other agents, what done means) are not here: they are
[AGENTS.md](../../AGENTS.md) at the project root. Read that first if you are
going to change anything.

## Contents

- [The documents in this folder](#the-documents-in-this-folder)
- [Who should read what, in what order](#who-should-read-what-in-what-order)
- [Three documents called "design"](#three-documents-called-design)
- [Every other document in the project](#every-other-document-in-the-project)
- [When documents disagree](#when-documents-disagree)
- [Keeping the handbook true](#keeping-the-handbook-true)

## The documents in this folder

| Document | What it is for |
|---|---|
| [explanation.md](explanation.md) | The game as a player meets it, in fine detail: the menu, free flight (the workshop on the pad, flying, the timed goals, the candle, waking worlds, the report card), and story mode, with the stories told beat by beat and every ending. Read it to know what the game *is* before reading how it is built |
| [architecture_advanced.md](architecture_advanced.md) | How every major system works, down to the functions: the app loop and scene switching, the session and saves, the simulation, the renderer, the pixel interface kit, the workshop, the flight scene, the report, the clock and goals, the story engine and director, audio. It goes deeper than [../ARCHITECTURE.md](../ARCHITECTURE.md), which stays the contract of frozen interfaces |
| [design.md](design.md) | Every design choice and why it was made: the brief and pillars, real orbits at toy scale, the lantern and the candle, waking worlds, Be Fast and the 4 to 5 minute rule, timed goals, kind failure, the menu, story mode and both stories, the Sprue and Decals interface, the pure simulation, the switches, synthesised sound, the one bundled font, and the choices still open. It tells the story behind the entries in [../DECISIONS.md](../DECISIONS.md), and ends with a "to change this, look here" index |
| [tocome.md](tocome.md) | Features still to come, written for an agent to pick up: more of the first-run tutorial and an About page, music, pixel-art notifications with album art when the track changes, general sound effects, proper saving, and smoother menus and progression. Controller support and the Controls page are marked built there (Stage 7.5), with what was left out |
| README.md | This index |

## Who should read what, in what order

Everyone starts with [AGENTS.md](../../AGENTS.md) (if you will change
anything) and [explanation.md](explanation.md).

| You are | Then read, in this order |
|---|---|
| A coding agent or engineer new to the project | [architecture_advanced.md](architecture_advanced.md), [../ARCHITECTURE.md](../ARCHITECTURE.md), [../DECISIONS.md](../DECISIONS.md), the README beside the code you will touch, then [tocome.md](tocome.md) if you are building something new |
| Picking up an item from tocome.md | The item in [tocome.md](tocome.md), [AGENTS.md section 9](../../AGENTS.md#9-picking-up-a-roadmap-item-and-what-done-means), the parts of [architecture_advanced.md](architecture_advanced.md) the item names, the module READMEs, and [design.md](design.md) for the choices you must keep |
| Working on flight or physics | [../PHYSICS.md](../PHYSICS.md), [architecture_advanced.md](architecture_advanced.md), [../../game/scenes/README.md](../../game/scenes/README.md) |
| Working on the picture (worlds, rockets, effects) | [../GRAPHICS.md](../GRAPHICS.md), [../../game/render/README.md](../../game/render/README.md), [../../game/art/README.md](../../game/art/README.md) |
| Working on controls or controllers | `game/input/__init__.py`, [../../game/scenes/README.md](../../game/scenes/README.md) ("Controls", "The Controls page"), [architecture_advanced.md](architecture_advanced.md) section 6.4, the root README's controls tables |
| Working on the interface | [design.md](design.md), the visual system reference [../../DESIGN.md](../../DESIGN.md) at the root, [../../.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md), [../../PRODUCT.md](../../PRODUCT.md), [../../game/ui/README.md](../../game/ui/README.md) |
| Writing or editing a story | [../STORY.md](../STORY.md), [../../game/content/story/README.md](../../game/content/story/README.md) (the script format, voice guides and the line we hold), then the scripts in `game/content/story/scripts/` |
| Working on sound or music | [../../game/audio/README.md](../../game/audio/README.md), then the music and sound items in [tocome.md](tocome.md) |
| Rewording anything else | [../../game/content/README.md](../../game/content/README.md) and `game/content/strings.py`; the exceptions are in [AGENTS.md section 5](../../AGENTS.md#5-rules-that-are-easy-to-break) |
| Reviewing or deciding direction | [design.md](design.md), [../DESIGN.md](../DESIGN.md), [../THEME.md](../THEME.md), [../DECISIONS.md](../DECISIONS.md), [../ROADMAP.md](../ROADMAP.md), [tocome.md](tocome.md) |
| A person about to playtest | [../../README.md](../../README.md) ("Run it" and "First things for a human to check"), then [explanation.md](explanation.md) |

## Three documents called "design"

Three files have "design" in their name. They do different jobs.

| File | What it is | Status |
|---|---|---|
| [../DESIGN.md](../DESIGN.md) (`docs/DESIGN.md`) | The **original game brief** from the planning day: the pitch, the pillars (build and tinker, pilot and land, explore and discover), the core loop, the hook (carry the light), the first ninety seconds, the tone | Written before the jam theme; still the source for the pillars and the tone. The theme's changes are in [../THEME.md](../THEME.md) |
| [../../DESIGN.md](../../DESIGN.md) (at the project root) | The **visual system's reference**: the Sprue and Decals tokens (colour roles, the pixel grid, type, stencil sizes) and its components (decals, strips, call-outs, sprue frames, clock decals, cards), for anyone drawing interface | Written 2026-11-28 at the end of the interface work, from the code; read it before drawing anything on the UI layer. The code it describes is `game/theme.py` and `game/ui/kit.py` |
| [design.md](design.md) (`docs/handbook/design.md`) | The **story of every design choice and why**: what was chosen, what it was chosen over, and what it would cost to change | Written 2026-11-28 with this handbook |

The handbook's file lives in `docs/handbook/` and not at the root for a
reason: macOS file names ignore case, so a root `design.md` would be the
same file as the root `DESIGN.md`.

Close relatives: [../DECISIONS.md](../DECISIONS.md) is the dated log of
decisions, each with how to reverse it; [../../PRODUCT.md](../../PRODUCT.md)
holds the product facts the interface redesign worked from; and
[../../.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md)
is the interface's direction contract (thesis, own world, the rules it
raises).

## Every other document in the project

### At the root

| Document | One line |
|---|---|
| [../../README.md](../../README.md) | How to install, run and check the game, the controls, what works, what is rough, and a "Changing direction" table of recipes |
| [../../AGENTS.md](../../AGENTS.md) | The canonical instructions for any coding agent: commands, rules, checking visual work, working beside other agents, what done means, gotchas |
| [../../CLAUDE.md](../../CLAUDE.md) | Imports AGENTS.md for Claude Code, plus a few notes that only apply to Claude Code |
| [../../PRODUCT.md](../../PRODUCT.md) | Product facts: platform, users, purpose, positioning, constraints, brand commitments |
| [../../DESIGN.md](../../DESIGN.md) | The visual system's reference (see above) |
| [../../requirements.txt](../../requirements.txt) | The pinned packages, with the date they were verified together |

### In `docs/`

| Document | One line |
|---|---|
| [../ARCHITECTURE.md](../ARCHITECTURE.md) | The contract between modules: principles, the module map and its allowed imports, conventions (units, axes, frames, the build grid), the frozen interfaces, one frame's data flow |
| [../DECISIONS.md](../DECISIONS.md) | The dated decision log, each entry with why and how to reverse it; add new ones at the bottom |
| [../DESIGN.md](../DESIGN.md) | The original brief (see above) |
| [../THEME.md](../THEME.md) | The jam theme, Be Fast: three readings, the decision to bend rather than swap, what changed and what did not |
| [../STORY.md](../STORY.md) | Story mode's plan: the shape every story shares, Frost Morning and what it draws from the 1986 Challenger loss, the line we hold, Red Dust |
| [../PHYSICS.md](../PHYSICS.md) | The simulation model: the solar systems, formulas, stepping and time warp, the rocket, the ground, prediction, events, measured tuning |
| [../GRAPHICS.md](../GRAPHICS.md) | The render pipeline: passes and uniforms, how a world is drawn, particles, quality knobs, measured cost, high-DPI |
| [../ROADMAP.md](../ROADMAP.md) | The plan made before the theme: the theme hour, the jam hour by hour, priorities and cut lines, risks, lanes for teammates, the submission checklist, review findings held for later |
| [../IDEAS.md](../IDEAS.md) | The idea bank from the planning day: hooks, personality, visual identities, rendering techniques, each with a skeptic's verdict |
| [../research/README.md](../research/README.md) | The raw planning-day research (`docs/research/ideation/*.json`) and the simulation pitfalls it warned about |
| [../PLAYTEST_FEEDBACK.md](../PLAYTEST_FEEDBACK.md) | The first human playtest (2026-11-28): what felt wrong, with the code behind each point and a checklist |
| [../IMPLEMENTATION_PLAN.md](../IMPLEMENTATION_PLAN.md) | The staged plan that answered the playtest (Stages 1 to 10, with 7.5 for controllers), its owners and its checks |

### Beside the code

| Document | One line |
|---|---|
| [../../game/scenes/README.md](../../game/scenes/README.md) | The scenes and the session, controls, the camera, the workshop, the flight report, presets, driving the game from a script, adding a scene |
| [../../game/content/README.md](../../game/content/README.md) | The hook (waking worlds, the lantern), the flight report's rules, rocket names, strings, and every place to touch to swap the hook |
| [../../game/content/story/README.md](../../game/content/story/README.md) | For writers: checking a script, the `.story` format and commands, writing for five minutes, knot conventions for both stories, the line we hold, voice guides |
| [../../game/ui/README.md](../../game/ui/README.md) | The interface module: the HUD, the workshop panels, the report card, the button pictures, ground rules, performance |
| `game/input/` (no README) | One table of controls for the keyboard and the PlayStation and Xbox pads: actions, default keys and buttons, `Bindings`, the pads and the last device used. Its notes are the package docstring (`game/input/__init__.py`), the "Controls" and "The Controls page" sections of the scenes README, and [architecture_advanced.md](architecture_advanced.md) section 6.4 |
| [../../game/render/README.md](../../game/render/README.md) | A quick start for the renderer; the full write-up is GRAPHICS.md |
| [../../game/art/README.md](../../game/art/README.md) | The procedural part sprites: what you get, conventions, how they are painted, checking and cost |
| [../../game/audio/README.md](../../game/audio/README.md) | The synthesised sound: using it, what you hear, how it is made, tuning, checking without ears, the listening pass |

### Design records and references

| File | One line |
|---|---|
| [../../.impeccable/surfaces/game-ui.md](../../.impeccable/surfaces/game-ui.md) | The interface's direction contract: Sprue and Decals, the memorable moment, the first viewport |
| `.impeccable/mocks/decision/*.html` | Pixel mock-ups of the first screen in five candidate directions (canon, kit, napkin, sodium, touchpaper); the kit direction is the one built, as Sprue and Decals |
| `captures/look_options.png` | Five pixel-art looks for the pad screen; the top-left one became Sprue and Decals, and the interface review used it as a reference |
| `captures/story_be_fast_mockups.png` | Mock-ups of three story-mode moments (a scene with choices, the cold-soak landing, the abort) drawn before story mode was built |
| `captures/current_game.png` | Six screens of the first mockup's interface, before the pixel redesign: the "before" picture |
| [../../assets/fonts/Jersey10-OFL.txt](../../assets/fonts/Jersey10-OFL.txt) | The licence of the one bundled file, the Jersey 10 font |
| `game/content/story/scripts/frost_morning.story`, `red_dust.story`, `round_before_tea.story` | The story scripts themselves: every line of dialogue in story mode |

## When documents disagree

The code wins. On 2026-11-28 several older documents still described the
game before the menu, story mode and the pixel interface; later that day
they were brought up to date, along with the late HUD and story changes
(the key strip, toasts kept clear of the rocket, the title card on an edge,
the HUD sliding away for the card, story toasts by topic, Red Dust's climb
refit, dawn mid-meeting). What still lags, with what the code does instead,
is in [AGENTS.md section 11](../../AGENTS.md#11-gotchas). Fix a lag when you
touch that area; do not copy it into a new document.

## Keeping the handbook true

- When you change behaviour, update the handbook document that describes it
  in the same change: [explanation.md](explanation.md) for what the player
  sees, [architecture_advanced.md](architecture_advanced.md) for how it
  works, [design.md](design.md) when a choice changes (with an entry in
  [../DECISIONS.md](../DECISIONS.md)), and [tocome.md](tocome.md) when an
  item is built or changes.
- Link to other documents rather than repeating them. Links are relative;
  check that every one resolves after you move or rename a file.
- Plain, short sentences in British spelling; tables where they help;
  diagrams as ASCII or mermaid code blocks; a contents list at the top of
  anything over about 300 lines.
