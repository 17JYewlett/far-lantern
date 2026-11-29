# Roadmap

What to do, in what order, from now until submission. The plan assumes a
48-hour jam with a 72-hour extension, a coding agent doing most of the typing,
and human teammates joining for playtesting, writing, listening and builds.

**Where this stands (2026-11-28).** The theme is known (**Be Fast**,
[THEME.md](THEME.md)) and much more than the mockup is built: the menu,
timed free-flight goals with the candle, story mode with two stories
([STORY.md](STORY.md)), the parachute, sample canister and escape tower, a
second solar system for Mars, and the Sprue and Decals pixel interface. What
works is in the [README](../README.md). Sections 2 and 3 were the plan for
the jam itself and are kept as written; the section 1 checklist and the
section 4 priorities carry today's status. **The backlog of features still
to build is [handbook/tocome.md](handbook/tocome.md)**: a tutorial and an
About page, controller support, a controls pane, music, track-change
notices, sound effects, proper saving and smoother flow between screens,
each written up for an agent to pick up, with an order of work. Section 8
below is the review backlog; tocome.md section 11.2 re-checks each item
against today's code.

Related: [DESIGN.md](DESIGN.md) for the original direction,
[handbook/design.md](handbook/design.md) for why each choice was made,
[IDEAS.md](IDEAS.md) for the alternatives, [DECISIONS.md](DECISIONS.md) for
how to back out of a choice.

## Contents

1. [Before the jam (now)](#1-before-the-jam-now)
2. [The hour the theme drops](#2-the-hour-the-theme-drops)
3. [The jam, hour by hour](#3-the-jam-hour-by-hour)
4. [Priorities and cut lines](#4-priorities-and-cut-lines)
5. [Risks](#5-risks)
6. [Lanes for teammates](#6-lanes-for-teammates)
7. [Submission checklist](#7-submission-checklist)
8. [Found by review, not yet done](#8-found-by-review-not-yet-done)
9. The backlog of new features: [handbook/tocome.md](handbook/tocome.md)

## 1. Before the jam (now)

- [x] Interview and brief
- [x] Ideation with independent stress-tests
- [x] Verify the graphics stack on the development machine
- [x] Module contracts ([ARCHITECTURE.md](ARCHITECTURE.md))
- [x] Playable theme-agnostic mockup (see the [README](../README.md) for its current state).
      Checked by scripts and screenshots only: `tools/smoke.py` runs the whole loop
- [x] An independent review of the mockup (sim, visuals, a scripted playtest,
      code, documents) and a fix pass. What it found and left for later is
      section 8
- [x] The theme hour: Be Fast, bent rather than swapped ([THEME.md](THEME.md),
      DECISIONS entry 31)
- [x] Timed free-flight goals, the clock decal and the candle (DECISIONS
      entry 31)
- [x] A menu first: the kit-box lid and the story picker (entry 32)
- [x] Story mode: the engine, Frost Morning and Red Dust, both playable to
      every ending and checked by `tools/story_smoke.py` (entries 33 and 35)
- [x] New parts and sim features for the stories: parachute, sample
      canister, escape tower, injected failures, the world clock, a second
      solar system
- [x] The interface redesign, Sprue and Decals, on one pixel grid with a
      bundled font (entry 34), and a design review
- [x] The handbook ([handbook/](handbook/README.md)) and
      [AGENTS.md](../AGENTS.md), so another agent can carry on
- [ ] **One human playtest** (the README ends with what to look for),
      including timing both stories by hand
- [x] **A person approves the Frost Morning dedication** (the `credits` knot,
      under `# DEDICATION`, approved 2026-11-29)
- [ ] **Read the jam rules.** Is code written before the theme allowed? Are
      there engine, asset or AI-use restrictions? Is a browser build required?
- [x] Put the project under version control before a second person touches it (git, 2026-11-28)
- [ ] Try a packaged build on Windows once, before the jam, not during it
- [ ] One human listening pass on the synthesised audio
- [ ] Decide who owns which lane (section 6)

### Packaging notes (untested: nobody has built a frozen app yet)

The research notes (`docs/research/ideation/render_tech.json`) recommend
PyInstaller in one-folder mode with `--hidden-import glcontext`. A starting
point, never run:

```bash
.venv/bin/pip install pyinstaller
.venv/bin/pyinstaller main.py --name FarLantern --windowed --onedir \
    --hidden-import glcontext --add-data "game/render/shaders:game/render/shaders" \
    --add-data "assets/fonts:assets/fonts" \
    --add-data "game/content/story/scripts:game/content/story/scripts"
```

(On Windows the `--add-data` separator is `;` instead of `:`.) Four facts
about this code base matter to any packager:

1. Shaders are read from disk at start-up (`SHADER_DIR` in
   `game/render/gl_utils.py`, next to the module), so `game/render/shaders/`
   must ship as data at that path.
2. `saves/` and `captures/` are written beside the code (`game/saves.py`,
   `CAPTURE_DIR` in `game/app.py`), which in a frozen app is inside the
   bundle. Set `FAR_LANTERN_SAVES` to a per-user folder, or change
   `saves.default_dir()`; `captures/` has no override yet. Nothing in the
   code checks `sys.frozen`.
3. Two more kinds of data file are read from disk and must ship at their
   paths: the font `assets/fonts/Jersey10-Regular.ttf` with its licence
   (`PIXEL_FONT` in `game/theme.py`, a path relative to `ROOT` in
   `game/ui/fonts.py`) and the story scripts
   `game/content/story/scripts/*.story` (`SCRIPTS` in
   `game/content/story/model.py`). Add both with `--add-data`. There are no
   images or audio files.
4. The research JSON files contain absolute paths from the development
   machine (`docs/research/ideation/render_tech_review.json` and others).
   Scrub them, or leave `docs/research/` out, before a public source zip.

## 2. The hour the theme drops

**Done** on 2026-11-27: the theme is Be Fast, and the game bent rather than
swapped (the hook stays; a clock, timed goals and story mode were added).
The three readings and the decision are in [THEME.md](THEME.md) and
DECISIONS entry 31. The steps are kept for a future jam.

Do these in order. Budget one hour in total.

1. **Read the theme twice. Write down three interpretations**, including one
   that is not the obvious one.
2. **Check the current hook against it.** "Carry the light" covers light and
   dark, spread, connection, keep it alive, growth, home, fragile, delivery and
   warmth. If the theme is nowhere near those, open the hook tables in
   [IDEAS.md](IDEAS.md): each idea lists the themes it bends to.
3. **Decide: keep, bend or swap.**
   - *Keep:* the theme fits. Go to section 3.
   - *Bend:* keep the core loop and change what a landing means. Edit
     `game/content/` and `game/content/strings.py`.
   - *Swap:* turn the hook switches off in `game/config.py` (pytest and
     `tools/smoke.py` stay green), pick a new hook, and give it the first
     block of section 3. The old hook's call sites are listed by file and
     function in `game/content/README.md`, "Swapping the hook". The renderer
     does not change. The sim and the builder change if the new hook needs a
     new rule: Furnace Core changes how engines are fed, Scar Tissue needs
     edited terrain kept across scenes (ARCHITECTURE section 6), Leapfrog
     moves the workshop off the pad.
4. **Rename.** Title in `game/config.py` (the window title and the title card
   follow it), body names in `game/sim/system_gen.py`, the hook-flavoured
   part names in `game/sim/parts.py` (Lantern Pod, Wick Engine, Kindling
   Booster), the argparse description in `main.py`, the `far_lantern_`
   prefix of F12 captures in `game/app.py`, the palette in `game/theme.py`,
   and the documents.
5. **Write the one-sentence pitch** and put it at the top of the jam page
   draft. If it takes two sentences, the hook is not clear enough yet.
6. **Fill the empty oddity slot** with something that states the theme without
   words.

## 3. The jam, hour by hour

The plan made before the theme, kept as written. Of its blocks, the hook,
the opening, assists and landing (except slow time), destinations, the feel
pass, content and an ending (the stories) are built; the packaged build, the
human playtest, the screenshots for the page and the submission are not.

Times are hours since the theme was announced. Each block ends with something
playable; never leave the game broken across a sleep.

| Hours | Block | Done when |
|---|---|---|
| 0-1 | Theme hour (section 2) | The pitch is one sentence |
| 1-6 | **The hook, end to end.** One world where the hook's whole loop works, however rough | A new player meets the hook in their first flight |
| 6-10 | **The first ninety seconds.** Boot on the pad, ignition, title at the atmosphere edge, the first failure, the report, the workshop | A stranger can play it with no instructions |
| 10-14 | **Assists and landing.** Heading hold that never oscillates, slow time, a landing aid, forgiving legs | A first-timer lands on the near moon within ten minutes |
| 14-18 | **Second and third destinations**, each with one reason to go | There is something to do after the first landing |
| 18-22 | **Feel pass.** Particles, shake, flash, sound on every event; the flight report's cause lines | Every action answers back |
| 22-24 | **First packaged build** on every target system; fix what breaks | A zip that runs on a clean machine |
| 24-32 | Sleep, then **playtest with someone who has not seen it**. Watch, do not explain. Fix the top three confusions | The top three are fixed |
| 32-40 | **Content and writing.** Strings, names, the oddity, an ending | The game has a beginning, a middle and an end |
| 40-44 | **Polish the screenshots.** The jam page sells the game: three stills and one short clip | The page draft is complete |
| 44-47 | **Bug bash and final builds.** No new features | Builds uploaded |
| 47-48 | **Submit with an hour to spare** | Submitted |

If the jam is 72 hours, spend hours 48-66 on one of these, in this order, and
keep the last six for builds and submission:

1. The stretch hook (Leapfrog lite, or crater digging if the theme suits).
2. Re-entry heating with a plasma effect.
3. The dark moon oddity, if not already in.
4. A proper ending and credits.

## 4. Priorities and cut lines

When time runs short, cut from the bottom.

Status on 2026-11-28 in brackets. The new features planned since (a
tutorial, controller support, music and the rest) are prioritised in
[handbook/tocome.md](handbook/tocome.md) section 12.

**Must have (the game does not ship without these)**

- Build a rocket, launch it, reach orbit, land somewhere, crash gracefully
  [done]
- The hook, visible in the first flight [done]
- The opening sequence [done; it now starts from the menu, DECISIONS entry
  32]
- Heading hold and slow time [heading hold done; **slow time missing**: `,`
  stops at normal time. tocome.md section 11.1 has a plan]
- A packaged build that starts on a clean machine [not started;
  tocome.md section 11.7]

**Should have**

- Flight report with cause and hint [done]
- Synthesised audio including the orbit resolve [done, unheard]
- Two destinations beyond the home world [done: five other worlds, and the
  timed goals give reasons to go]
- Staging and boosters [done]
- Saved last design [done, plus progress, bests and story runs]

**Nice to have**

- Structural failures with a warning glow [not built; story flights have an
  injected joint leak and break-up, `game/sim/failure.py`]
- Re-entry heating [not built]
- Parachutes, or another gentle way home [half done: the parachute part
  exists and story flights use it, but no starter rocket carries one and
  free flight's key strip does not show `C`]. Measured for the Starter (sim
  numbers patched in-process only; review finding PLAY-12): knocked out of
  orbit it arrives unpowered at about 78 m/s (the pod breaks at 12, the
  whole rocket at 22). A perfectly timed burn needs about 110 m/s (140 to be
  comfortable); a hand-flown orbit leaves about 85 (82 after the deorbit
  burn), which at best lands at 9 m/s losing 3 parts, while the autopilot's
  31 % (109 m/s after the deorbit) lands clean at 2.5 m/s with nothing to
  spare. The options:
  - *Tail-first drag* (cheapest; costs the climb nothing): an optional
    `tail_drag_area` part field added to the tail-first term in
    `game/sim/partgraph.py`, set on the pod (a built-in drogue, no art) or
    on a new part. +30 m2 gives a 27 m/s arrival and a landing with 17 m/s to
    spare from a hand-flown orbit; +50 m2 gives 20 m/s and 50 spare; +150 m2
    gives 12 m/s and the pod survives with no engine at all.
  - *More fuel*: any extra tank drops the Starter's thrust-to-weight to 0.94
    or 0.75. A Bell exhaust speed of 260 (from 228) leaves 37 % in orbit and
    a perfect return with 30 m/s spare, but breaks the 20 to 35 % target and
    its test, changes the Explorer's first stage and makes leaving by
    accident easier.
  - *Softer parts*: nothing sensible covers 78 m/s; raising the bare engine
    limit from 2.5 to 9 m/s would make legs pointless.
  - *Thicker air*: x4 gives a 50 m/s arrival, costs the climb 4 points of
    fuel (31.2 -> 26.9 %) and still needs a perfect burn; x8 gives 34 m/s
    and leaves the climb 21 %.
- The second oddity [not built]
- Postcard on first landing [not built]
- Ghost trail of the previous attempt [not built]

**Not this jam**

- Docking, multiple vessels, multiplayer, a tech tree, a browser build

## 5. Risks

| Risk | Likelihood | What we do about it |
|---|---|---|
| The jam forbids code written beforehand | Unknown | Read the rules now. If forbidden, the mockup is a rehearsal: the contracts and docs make a rebuild fast |
| OpenGL fails on a judge's machine (virtual machine, old driver) | Medium | State the requirement on the page. Stretch: a CPU-only renderer behind the same interface |
| The Windows build fails at the last minute | Medium | Build on Windows before the jam and at hour 22, not hour 47 |
| macOS blocks the unsigned app | High | Put the "Open Anyway" steps on the jam page; also offer a source zip with a one-line run command |
| OpenGL is deprecated on macOS | Low for the jam | It works today (4.1). Nothing to do now |
| Audio sounds wrong because the coding agent cannot hear | High | One human listening pass; all sounds can be dumped to WAV with `tools/audio_check.py` |
| Judges cannot reach orbit | High | Assists on by default; the hook must fire before orbit; the first failure is designed in |
| Scope creep from a good idea at hour 30 | High | The cut lines in section 4. New ideas go in IDEAS.md, not in the build |
| Two people edit the same file | Medium once a team joins | One owner per directory ([ARCHITECTURE.md](ARCHITECTURE.md) section 2) and version control |

## 6. Lanes for teammates

Each lane maps to directories that do not overlap.

| Lane | Directories | Good first tasks |
|---|---|---|
| Flight and physics | `game/sim/`, `tests/` | Tune part numbers, add a part, add a world |
| Rendering and effects | `game/render/`, `game/visuals.py` | A new body kind, re-entry glow, sun rays |
| Rocket art | `game/art/` | A new part drawing, liveries, damage states |
| Interface | `game/ui/` | Readability pass, a settings panel, the controls pane |
| Sound | `game/audio/` | Listen and retune; music; this lane needs ears |
| Content and writing | `game/content/` | Flight-report lines, world names, the oddity |
| Story writing | `game/content/story/scripts/*.story`, `game/content/story/README.md` | Read the scripts aloud, edit the lines, the dedication with a person |
| Scenes and glue | `game/scenes/`, `game/app.py` | Controls, camera feel, the opening, the pause sheet |
| Builds and page | repository root | Packaging, the jam page, screenshots |
| Documents | `docs/`, `AGENTS.md` | Keep the handbook and the READMEs true |

[AGENTS.md](../AGENTS.md) section 8 has the rules for working beside other
agents, and [handbook/tocome.md](handbook/tocome.md) section 12 says which
new features can be built in parallel.

## 7. Submission checklist

- [ ] Title, one-sentence pitch, three screenshots, one short clip
- [ ] Controls listed on the page
- [ ] Windows zip (built on Windows), macOS zip (made with `ditto -c -k --keepParent`)
- [ ] Source zip with `requirements.txt` and a one-line run command
- [ ] macOS note: System Settings, Privacy & Security, Open Anyway
- [ ] Windows note: More info, Run anyway
- [ ] Requirements stated: a GPU with OpenGL 3.3
- [ ] Credits, including that all art and sound are generated by code
- [ ] Any disclosure the jam requires about AI assistance
- [ ] Played once from the downloaded zip on a machine that is not the dev machine

## 8. Found by review, not yet done

The review's findings that were confirmed but deliberately held. Each has a
tested or measured fix in the review notes; the one line here is enough to
redo it. This review predates the Sprue and Decals redesign; the status of
each item against today's code is in brackets (checked 2026-11-28, and in
more detail in [handbook/tocome.md](handbook/tocome.md) section 11.2). The
later review of the pixel interface, and the known issues from the build
reports, are listed in tocome.md sections 11.3 and 11.4.

**Held for the interface redesign** (see `PRODUCT.md`):

- **VIS-2** [obsolete: the HUD was rebuilt, `HINT_PANEL_ALPHA` no longer
  exists, and the key hints are now a paper strip on the bottom edge,
  DECISIONS entry 39]. The key-hint panel is hard to read over the daytime sky and the
  ground. Fix as tested: `HINT_PANEL_ALPHA = 1.0` and `HINT_TEXT_LIFT = 0.6`
  in `game/ui/style.py`, used for the panel fill and the hint text tone in
  `Hud.draw` (`game/ui/hud.py`).
- **VIS-3** [probably obsolete: `game/ui/lantern.py` no longer calls a
  glow; confirm with a crash-card capture]. An orange smear under the lantern jar whenever a flight card is
  up: the jar's glow leaks under the card's veil. Fix: in
  `game/ui/lantern.py` replace the `c.glow` call with a small fill clipped to
  the inside of the jar.
- **VIS-4** [open: `CAM_WORLD_FRAME` is still 1.42, but the dial has moved
  into the bottom strip; re-check before changing]. On a circular orbit the
  vessel passes behind the attitude dial
  once a lap. Fix: `CAM_WORLD_FRAME` 1.42 -> 1.70 in
  `game/scenes/tuning.py`; every whole-world view shrinks (Tarn 211 -> 176 px
  radius at 720p), so the README pictures change.
- **VIS-7** [unverified since the redesign]. After LAUNCH the lantern flame and its dark backdrop appear
  before the jar does. Fix: update and draw the lantern only once
  `_hud_alpha >= 1.0` in `FlightScene.update` and `FlightScene.draw`.
- [open] The woken moon's warm veins (VIS-10) show faintly on the day side too; the
  strength (`AWAKEN_EMISSIVE["moon"]`, 1.6) may want lowering.

**Needs a person to look first:**

- **PLAY-7** [open]. Landing on Nib, the view turns about 120 degrees and zooms
  4x in one second, just as the braking burn has to start. If it is changed,
  use a look-ahead, not a turn-rate cap: a `CAM_DESCENT_LOOKAHEAD` of 2 s in
  `FlightCamera.update` (feed the altitude blend `altitude - sink * 2`)
  moves the same turn to before the burn (1.3 degrees during the burn
  instead of 23.5). DECISIONS entry 21 already says "playtest it".
- **SCN-X1** [open: `STAGE_REMINDER_SECONDS` is 8.0 and there is no cap].
  "This stage is dry. Space lets it go." repeats every 8 s with
  no cap (14 times in two minutes if the throttle stays open). Cap it if it
  nags.
- **Feel numbers set by script**: manual turning at 40 degrees a second,
  W/S at 3.25 s from off to full (DECISIONS entries 25 and 27).

**Left on purpose:**

- **PLAY-5, the sideways half.** The landing bar's marker now has a 0.5 s
  reaction margin, but it still ignores sideways speed: arriving with about
  20 m/s sideways still touches down at about 10.7 m/s. The place is
  `hud_feed.brake_decel`.
- **PLAY-12.** A gentle way home: options measured under "Nice to have"
  above.
- **SIM-9.** Replaced by the PLAY-1 fix (`SIM_STEER_MAX_RATE = 0.7`, not the
  1.0 it proposed). Its second half (stopping with full torque rather than
  the braking torque) was rejected: it would let the nose bounce back.
- **CODE-12, parts 1 and 2.** The workshop's sentences in
  `game/sim/design.py` and the UI's default labels stay where they are; they
  are listed as exceptions to "all text in `strings.py`".
- **PLAY-11.** A direct shot from the pad to a moon, on a path that is never
  an orbit, gets no "On course to meet" toast: the toast only fires from an
  orbit, so it never contradicts "leaving for good" on the climb.
- **CODE-8** [superseded: Esc no longer quits from a flight; the first
  press shows "Esc again for the menu" and a second goes to the menu]
  (judged a matter of taste). Esc quits during the crash slow
  motion, the wait after a landing and the launch ease, but backs out of a
  card a second later. Swallowing it there is two lines, at the cost of Esc
  doing nothing for up to 6.2 s.
- **DOC-2, the tests.** `test_frozen_part_fields_are_untouched` and
  `test_tree_shape_and_lookup` pin the exact lists of parts and of the home
  world's moons, so adding either means editing a test (the README says
  which). Comparing with `<=` / `>=` instead would make the data rows enough.

**Noticed, not investigated:**

- In the crash preset the HUD behind the card reads TWR 4.02 and "Resting"
  for a rocket that was destroyed at once, and the card says "Parts still
  attached 5 of 5" [the card still says 5 of 5: checked with
  `main.py --preset crash --frames 480` on 2026-11-28].
