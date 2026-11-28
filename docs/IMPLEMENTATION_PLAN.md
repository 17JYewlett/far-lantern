# Parallel Implementation Plan: Playtest & Dialogue Overhaul

Created on 2026-11-28 to address every issue in [PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md), structured into **10 stages across 4 sync waves** (plus Stage 7.5, controllers and a Controls page, added later the same day) for **two concurrent AI coding sessions** with strict file isolation (`0` shared-file edits within the same wave).

---

## 1. Locked Design Decisions (from Alignment Interview)

1. **Base Resolution & UI Grid:** Default window `1600×900` with `LOGICAL_HEIGHT = 450` (`2×` integer pixel scale → `800×450` logical UI grid, giving **+25% more width and height** while keeping `1280×720`, `1024×576`, and `1920×1080` crisp and supported).
2. **Real Solar System Worlds:** Rename the entire Free Flight / Story system (`SYSTEM` in `game/sim/system_gen.py`) from fictional names (`Auren`, `Kiln`, `Tarn`, `Nib`, `Corra`, `Gloam`, `Mote`) to real Solar System worlds (**Sun, Mercury, Earth, Moon, Mars, Jupiter, Europa, Io**), while keeping pocket-scale orbital physics and cozy lantern-in-a-jar pilots.
3. ***Frost Morning* Timer & Gameplay:**
   - **Story countdown clocks pause in ALL dialogue scenes** (`StoryScene`), ticking **only while the player has active flight control** (`StoryDirector`).
   - Replace the poorly explained "make a ring cold" hop with **1 richer multi-step Pressurised Cold-Booster Test flight** + an **active rebuttal meeting** where Sconce cites the flawed damaged-only chart first and the player counters it (~4–5 min total).
4. ***Red Dust* Mars Base Guidance:** Add a **tall Mars Base surface beacon** (visible from orbit) + **`±100 m` landing zone surface brackets** + **live trajectory touchdown marker** + **subtle dashed purple ideal-descent guide line**.

---

## 2. Asymmetric Two-Agent Split (~2.2× Weight Ratio)

Because one AI session has **2–3× the usage quota** of the other, tasks are split by both **token/context weight** and **test-run cost**:

| Lane | Share | Assigned Stages | Why These Belong Here |
|---|---|---|---|
| **Agent A (Heavy Lane — High-Quota AI)** | **~72% (15.5 pts, +9.5 for Stage 7.5)** | **Stages 2, 3, 4, 7, 7.5, 10** | Owns cross-cutting simulation/world migrations (20+ test files), story clock & quest-engine logic, the deep *Frost Morning* mechanics + full script rewrite, and CPU/token-heavy full `pytest` + `smoke.py` + `story_smoke.py` runs. |
| **Agent B (Light Lane — Standard-Quota AI)** | **~28% (7.0 pts)** | **Stages 1, 5, 6, 8, 9** | Owns self-contained UI/rendering features (3–5 files per stage), targeted `.story` script polish (*Red Dust* & *Round Before Tea*), diagram captions, and docs — verified with fast (`<5 s`) targeted tests so quota is never burned on wide repo scans. |

---

## 3. Dependency & Parallel Execution Roadmap

```mermaid
flowchart TD
  subgraph W1["Wave 1 — Systematic Foundations (Run in Parallel, Then Sync)"]
    S1["Stage 1 (Agent B, 1.5pt)<br/>1600x900 Window & 800x450 Grid"]
    S2["Stage 2 (Agent A, 3.5pt)<br/>Real Solar System World Rename"]
  end

  SYNC1(["Sync Point 1: merge the pull requests, pull main"])
  S1 --> SYNC1
  S2 --> SYNC1

  subgraph W2["Wave 2 — Engine, Quests & UI Guidance (Run in Parallel, Then Sync)"]
    S3["Stage 3 (Agent A, 2.5pt)<br/>Flight-Only Clock & Backdrop/Demo Fixes"]
    S4["Stage 4 (Agent A, 3.5pt)<br/>Frost Morning Test Quest & Meeting Logic"]
    S5["Stage 5 (Agent B, 2.0pt)<br/>Red Dust Base Beacon & Purple Guide UI"]
    S6["Stage 6 (Agent B, 1.0pt)<br/>Labeled Seal Diagrams"]
    S3 --> S4
    S5 --> S6
  end

  SYNC1 --> S3
  SYNC1 --> S5
  SYNC2(["Sync Point 2: merge the pull requests, pull main"])
  S4 --> SYNC2
  S6 --> SYNC2

  subgraph W3["Wave 3 — Story Scripts & Copy Overhaul (Run in Parallel, Then Sync)"]
    S7["Stage 7 (Agent A, 3.5pt)<br/>Frost Morning Rewrite + text.py + story_smoke"]
    S8["Stage 8 (Agent B, 1.5pt)<br/>Red Dust & Round Before Tea Script Polish"]
  end

  subgraph W35["Wave 3.5 — Controllers & Controls Page (Agent A, one pull request per part)"]
    S75A["Stage 7.5a (Agent A, 3pt)<br/>One Table of Controls"]
    S75B["Stage 7.5b (Agent A, 4pt)<br/>PS & Xbox Pads, Button Pictures, Key Words"]
    S75C["Stage 7.5c (Agent A, 2.5pt)<br/>Controls Page: View & Remap"]
    S75A --> S75B
  end

  SYNC2 --> S7
  S7 --> S75A
  SYNC35(["Sync Point 3.5: merge 7.5b, pull main"])
  S75B --> SYNC35
  SYNC35 --> S75C
  SYNC35 --> S8
  SYNC3(["Sync Point 3: merge the pull requests, pull main"])
  S75C --> SYNC3
  S8 --> SYNC3

  subgraph W4["Wave 4 — Docs & Full Multi-Size Sign-Off (Run in Parallel)"]
    S9["Stage 9 (Agent B, 1.0pt)<br/>Docs, README & DECISIONS.md Sync"]
    S10["Stage 10 (Agent A, 2.5pt)<br/>Full Pytest, Both Smokes & 4-Size Visual QA"]
  end

  SYNC3 --> S9
  SYNC3 --> S10
```

> [!IMPORTANT]
> **Why Wave 1 is Systematic (Must Land First):**
> Every UI layout measurement depends on `LOGICAL_HEIGHT = 450` / `WINDOW_SIZE = (1600, 900)` (Stage 1), and every story script, HUD tag, and goal string depends on the real Solar System names and planet tree (Stage 2). Even so, **Stages 1 and 2 touch completely disjoint files**, so Agent A and Agent B can execute Wave 1 simultaneously before syncing at Sync Point 1.

---

## 4. Stage-by-Stage Specification

### WAVE 1 — Systematic Foundations (Do First)

#### Stage 1 — Base Resolution & Logical UI Grid Upgrade (`1600×900` / `800×450`)
- **Owner:** **Agent B (Light Lane)** — *Weight: 1.5 pts*
- **Owned files:**
  - `game/config.py` (`WINDOW_SIZE`)
  - `game/ui/kit.py` (`LOGICAL_HEIGHT`)
  - `game/scenes/tuning.py` *(only if camera default zoom needs slight adjustment for `900p`)*
  - `tests/test_ui_hud.py`, `tests/test_ui_hud_pixels.py`
  - `tools/ui_sheet.py`, `tools/shots.py`
- **Tasks:**
  1. Set `config.WINDOW_SIZE = (1600, 900)` and `kit.LOGICAL_HEIGHT = 450`.
  2. Verify `kit.k_for(size)` yields integer `K = 2` at `1600×900` (`800×450` logical), `K = 2` at `1280×720` (`640×360` logical), and crisp integer scaling at `1024×576` and `1920×1080` (adjusting `k_for` rounding threshold if needed so `1024×576` stays at least `512×288` or `1024×576` without clipping).
  3. Add `1600×900` to `tools/ui_sheet.py` default test sizes and ensure HUD pixel-grid tests pass across all sizes.
- **Done checks:**
  - `.venv/Scripts/python.exe -m pytest tests/test_ui_hud.py tests/test_ui_hud_pixels.py -q`
  - `.venv/Scripts/python.exe tools/ui_sheet.py --out <scratch>/ui` (inspect PNGs at `1600×900`, `1280×720`, `1024×576`, `1920×1080`).

---

#### Stage 2 — Real Solar System World Migration (`Sun`, `Mercury`, `Earth`, `Moon`, `Mars`, `Jupiter`, `Europa`, `Io`)
- **Owner:** **Agent A (Heavy Lane)** — *Weight: 3.5 pts*
- **Owned files:**
  - `game/sim/system_gen.py`, `game/sim/missions.py`
  - `game/content/goals.py`, `game/content/tuning.py`, `game/content/strings.py`
  - `tests/test_sim_*.py`, `tests/test_content_*.py`
  - `tools/sim_report.py`, `tools/smoke.py`
- **Tasks:**
  1. Update `SYSTEM` in `game/sim/system_gen.py` to represent a pocket-scale real Solar System while keeping lantern-jar pilots and the "waking worlds" hook:
     - **Sun** (`star`), **Mercury** (`lava`, inner scorched planet), **Earth** (`terra`, `home=True`, `radius=1000.0`, `atmo_height=140.0`), **Moon** (`moon` orbiting Earth at `14,000 m`), **Mars** (`mars` visual orbiting Sun, landable rocky desert), **Jupiter** (`gas` giant orbiting Sun), **Europa** (`ice` moon orbiting Jupiter), **Io** (`moon`/`lava` moon orbiting Jupiter).
     - *Tip for minimal churn:* Keep internal system key `"tarn"` aliased (or `"sol"` + alias `"tarn"`) if helpful during transition, or update cleanly alongside tests; ensure `Earth` is `system.home` with `Moon` as its satellite and `Mars` / `Europa` wired into `GOALS` (`orbit` = Round Earth, `home` = Home Again, `land_moon` / `land_nib` = Land on the Moon, `wake` = Wake a World, `land_mars` / `land_corra` = Land on Mars / Europa) with measured par times in `game/content/tuning.py`.
  2. Rewrite `strings.AWAKEN` and `strings.GOAL_*` in `game/content/strings.py` with warm, fitting lines for **the Moon, Mars, Mercury, Jupiter, Europa, and Io**.
  3. Update `tests/test_sim_system.py` (`test_tree_shape_and_lookup` etc.), `tests/test_content_*.py`, `tools/sim_report.py`, and `tools/smoke.py`.
- **Done checks:**
  - `.venv/Scripts/python.exe -m pytest tests/test_sim_*.py tests/test_content_*.py -q`
  - `.venv/Scripts/python.exe tools/sim_report.py`
  - `.venv/Scripts/python.exe tools/smoke.py --out <scratch>/smoke` (`SMOKE OK`).

---

### WAVE 2 — Story Engine, Quests & Visual Guidance (Parallel After Sync 1)

#### Stage 3 — Flight-Only Story Timer & Backdrop / Diagram Plumbing
- **Owner:** **Agent A (Heavy Lane)** — *Weight: 2.5 pts*
- **Owned files:**
  - `game/scenes/story.py`, `game/scenes/story_stage.py`
  - `game/content/story/clock.py`, `game/content/story/runner.py`
  - `tests/test_story_flow.py` (+ new `tests/test_story_clock_pause.py`)
- **Tasks:**
  1. **Pause timer in dialogue scenes:** Remove `self.state.spend(dt)` from `StoryScene.update` (`game/scenes/story.py`) so narrative scenes and dialogue menus never drain the countdown clock (players can read at their own pace; the clock decal either waits unstarted on Beat 1 or shows its paused `PAUSED` / held value between flights, starting/resuming **only** when `StoryDirector` enters active flight control).
  2. **Fix *Frost Morning* rocket backdrop mismatch (`game/scenes/story_stage.py`):**
     - Change `("frost_morning", "shop")` to frame `long_lantern` (so when Beat 1 says *"At dawn the Long Lantern flies"*, the player actually sees the tall **Long Lantern** that matched the Story Picker!).
     - Add `("frost_morning", "test_pad"): Look("cold_soak", zoom=2.4, lift=0.20, exposure=0.9)` (registered in `stories/frost_morning.py` `places` in Stage 4) so the script explicitly cuts to the stubby **Sample Kettle** test rig only when Tallow introduces the test hop.
  3. **Unstick `@demo` board (`game/scenes/story.py`, `runner.py`):** Allow `@demo off` (or `@board hide`) in `.story` scripts so the 3-panel seal diagram closes cleanly once Tallow finishes explaining the seal, instead of lingering over Gauge's weather lines.
- **Done checks:**
  - `.venv/Scripts/python.exe -m pytest tests/test_story_flow.py tests/test_story_clock_pause.py -q`

---

#### Stage 4 — *Frost Morning* Cold-Booster Mini-Quest & Rebuttal Meeting Mechanics
- **Owner:** **Agent A (Heavy Lane)** — *Weight: 3.5 pts*
- **Owned files:**
  - `game/content/story/stories/frost_morning.py`
  - `game/content/story/quests.py`, `game/content/story/steps.py`
  - `game/content/story/evidence.py`, `game/content/story/lint.py`, `game/content/story/lint_meeting.py`
  - `tests/test_story_quests.py`, `tests/test_story_director.py`
- **Tasks:**
  1. **Richer pre-meeting mini-quest (`cold_soak` in `stories/frost_morning.py` & `quests.py`):**
     - Turn Beat 2 into a 4-step **Cold Booster Joint Test** with explicit teaching call-outs (`Objective.callout`):
       1. Lift off in the Sample Kettle (`10%` fuel).
       2. Carry the pressurised test joint above Earth's air (`>140 m`) into the deep upper-air freeze.
       3. Trigger/complete the cold-soak joint pressure pulse above the air (proving under real cold + pressure that the stiffened seal lets a puff of hot gas blow past!).
       4. Open the parachute (`C`) and land within `200 m` of the pad slower than `6 m/s` to bring the scorched test joint & recorder back.
  2. **Rework `meeting` rules (`stories/frost_morning.py`, `lint_meeting.py`):**
     - Sconce presents `chart_damaged` automatically at the start of the meeting (showing why management thinks cold isn't the culprit because Flight 4 had scorch at `+24 °C`).
     - Player builds the rebuttal from clear, non-trap actions: presenting **Gauge's full 12-flight chart** (`chart_all`), demonstrating **the cold-test joint / ice-water seal** (`stiff_seal`), and **calling on Tallow** (`ask_tallow`) so Tallow's *"It worked last time"* insight is heard naturally rather than skipped on the winning path.
     - Update `MeetingRule` and `lint_meeting.py` so every path is verified automatically.
  3. **Separate Dawn Launch chute radio:** Give `DAWN_LAUNCH` its own `radio_abort_chute` knot trigger instead of sharing Gauge's polite `radio_chute_open` line from `cold_soak`.
- **Done checks:**
  - `.venv/Scripts/python.exe -m pytest tests/test_story_quests.py tests/test_story_director.py -q`

---

#### Stage 5 — *Red Dust* Mars Base Beacon, `±100 m` Brackets & Purple Descent Guide UI
- **Owner:** **Agent B (Light Lane)** — *Weight: 2.0 pts*
- **Owned files:**
  - `game/theme.py` *(add semantic role e.g. `guide_line` / `landing_guide` in `SPRUE_AND_DECALS`)*
  - `game/scenes/story_overlay.py`, `game/scenes/flight_view.py`
  - `tests/test_scenes_view.py`, `tests/test_story_teaching_plates.py`
- **Tasks:**
  1. **Tall Mars Base surface beacon (`story_overlay.py`):** Whenever a quest has a `land_near` target site (`base`), draw a crisp vertical beacon pin rising from the exact surface angle on Mars (visible from orbital zoom, with ground distance in metres on its call-out plate, e.g. `MARS BASE · 1.4 km`).
  2. **`±100 m` Landing Zone Brackets:** Draw surface arc/bracket ticks at `site.angle ± (radius / body.radius)` on Mars's terrain so the exact `100 m` landing pad width is unmistakable as the camera zooms in.
  3. **Live Touchdown Marker + Subtle Purple Descent Guide Line:**
     - Mark the predicted surface impact point of the player's current trajectory (`World.predict` impact angle) with a crisp target cross/diamond that shifts to accent/good highlight when inside the `±100 m` zone.
     - Draw a subtle dashed **purple** reference descent arc (`theme.ACTIVE.guide_line`) sweeping from low orbit into Mars Base so players immediately see the approach corridor and when their own white trajectory line aligns with Base.
- **Done checks:**
  - `.venv/Scripts/python.exe -m pytest tests/test_scenes_view.py tests/test_story_teaching_plates.py -q`
  - Hidden screenshot check: `.venv/Scripts/python.exe main.py --story red_dust --frames 180 --hidden --screenshot <scratch>/red_orbit.png` (inspect beacon + purple guide at `1600×900` and `1024×576`).

---

#### Stage 6 — Self-Explanatory Seal Diagram Labels (`game/ui/evidence.py`)
- **Owner:** **Agent B (Light Lane)** — *Weight: 1.0 pt*
- **Owned files:**
  - `game/ui/evidence.py`
  - `tests/test_ui_evidence.py` *(new targeted headless pixel/layout test)*
- **Tasks:**
  1. Add a crisp diagram title (`BOOSTER JOINT SEAL`) and short 1–2 word captions beneath panels `①`, `②`, `③` in `draw_demo` (reading from `getattr(text, "DEMO_CAPTIONS", ...)` with clean fallbacks until Stage 7 lands `text.py`):
     - `seal_squeeze` (warm shop): `1 Joint ring` → `2 Squeezed` → `3 Springs back`
     - `seal_cup` / `seal_stiff` (cold): `1 Squeezed` → `2 In ice cold` → `3 Stays flat`
  2. Verify no text clips or overlaps registration marks at `1600×900`, `1280×720`, and `1024×576`.
- **Done checks:**
  - `.venv/Scripts/python.exe -m pytest tests/test_ui_evidence.py -q`

---

### WAVE 3 — Story Scripts & Copy Overhaul (Parallel After Sync 2)

#### Stage 7 — *Frost Morning* Complete Script Rewrite, `text.py` Copy & `story_smoke.py`
- **Owner:** **Agent A (Heavy Lane)** — *Weight: 3.5 pts*
- **Owned files:**
  - `game/content/story/scripts/frost_morning.story`
  - `game/content/story/text.py`, `game/content/story/tuning.py`
  - `tools/story_smoke.py`, `tests/test_story_stories.py`
- **Tasks:**
  1. **Rewrite `frost_morning.story` for a brand-new player:**
     - **Beat 1 (`shop`):** Show `long_lantern` first; establish that **Captain Votive, Ember, and Moss** are aboard the Long Lantern waiting to launch at dawn to wake **Europa**; explain clearly how segmented booster joints & rubber seals work and that if freezing air slows a seal, booster fire blasts sideways through the seam and breaks the rocket apart; unstick the diagram (`@demo off`) once explained; cut to `@backdrop test_pad night` when Tallow points to the **Sample Kettle** (`10%` fuel, Earth's air ends at `140 m`) to test a pressurised joint in the freezing upper air; smooth Tallow's greeting so it fits naturally after *Round Before Tea*.
     - **Beat 3 (`meeting`):** Introduce Director Sconce; Sconce opens with `chart_damaged`; Gauge explains the full 12-flight record; player rebuts with `chart_all` + the scorched cold-test seal/ice-cup proof while Tallow's *"It worked last time"* lands on the main path.
     - **Beat 4 (`launched`):** Tallow stations you at the pad abort switch (*"You saw what a cold joint plume looks like—if a booster leaks, fire the escape tower with E"*); urgent `radio_abort_chute` line.
     - **Beat 5 (`ending_held` & `credits`):** Europa lights up in `ending_held`; remove Tallow's fourth-wall *"Thank you for playing"* before the Challenger dedication; keep the Challenger dedication clean and ready for final human sign-off.
  2. **Update `game/content/story/text.py`:**
     - Fix *Red Dust*'s `ENDING_LINES["rescued"]` contradiction: `"Up and away before the storm. All four of you going home."` (matching Rhee's `"Still four"`).
     - Update `EVIDENCE_TITLES` / `EVIDENCE_LINES`, `DEMO_CAPTIONS`, `OBJECTIVES`, and `"Earth"` references (`round_before_tea` blurb/ending).
  3. **Update `tools/story_smoke.py`:** Update scripted players for the flight-only clock and reworked *Frost Morning* quest/meeting steps.
- **Done checks:**
  - `.venv/Scripts/python.exe tools/story_lint.py`
  - `.venv/Scripts/python.exe -m pytest tests/test_story_*.py -q`

---

#### Stage 7.5 — Controllers (PlayStation & Xbox), Button Pictures & a Controls Page
- **Owner:** **Agent A (Heavy Lane)** — *Weight: 9.5 pts, in three parts (7.5a 3, 7.5b 4, 7.5c 2.5)*
- **Added 2026-11-28 at the person's request**, between Stage 7 and Stage 8. It builds the roadmap's F3, (b) and (c) ([docs/handbook/tocome.md](handbook/tocome.md) sections 3, 5 and 6), cut down for the jam. The draft was checked against the code by three readers before it was written down here.
- **Why before Stage 8:** the `.story` scripts name keys in plain words today ("Space lights the engine", "Z now, flat out", "R to fly again"). 7.5b turns every key a line names into a key word that follows the device in use. Stage 8 rewrites two of those scripts, so it starts once 7.5b is merged (Sync Point 3.5) and writes its keys the new way.
- **What the player gets:**
  - Plug in a PlayStation (DualShock 4, DualSense) or Xbox controller, by USB or Bluetooth, at any time. A note says it is ready, with its name.
  - **The last device used wins.** Press a button, or push a stick or trigger well past its dead zone, and every key hint shows that controller's buttons: the flight key strip, the story call-outs, the cards, the workshop labels, and the key words in dialogue, hints and notes ("Cross lights the engine"). **Any keyboard key, or a mouse click or wheel, switches straight back** to keyboard keys. Mouse movement and a resting stick never switch, so a bumped mouse or a drifting stick cannot make the pictures flicker.
  - A **Controls** page on the menu lid (key `C`, a small row) shows every control in three tabs, **Keyboard**, **PlayStation** and **Xbox**, and lets the player change them.
- **Decided for this stage** (the person may overrule any of these):
  1. PlayStation and Xbox each have their **own** set of controls, saved separately. A controller whose name is neither uses the Xbox set and pictures. A *Button pictures: Auto / PlayStation / Xbox* row on the Controls page covers a pad that is recognised wrongly.
  2. The button pictures are drawn in code in the kit's pixel style, one ink on the keycap colour: a cross, circle, square and triangle for PlayStation, and the letters A, B, X and Y for Xbox. No console maker's logo, colours or fonts (rule 9: no downloaded assets).
  3. Sentences name buttons in words ("Triangle", "RT", "the full stop key"). Plates, strips and cards show pictures. A line picks its words when it starts typing, so a line already on screen does not change length.
  4. The workshop's number keys and the sprue's digit caps stay keyboard-only. On a pad the player points at a part instead.
  5. **Not in this stage** (they stay in `tocome.md`): rumble, the DualSense light bar, the touchpad, a pause sheet (unplugging a controller mid-flight hands control back to the keyboard with a note; it does not pause), an Options page, and moving the workshop cursor one grid cell per press.
  6. 7.5's pull requests do not edit `README.md`, `AGENTS.md` or `docs/DECISIONS.md`, as an agreed exception to AGENTS.md section 9. Stage 9 writes those from the three pull requests' text, so Agent B can work on DECISIONS meanwhile without a clash. 7.5 does update the module READMEs, `docs/ARCHITECTURE.md` and `tocome.md`.

**Default controller layout.** SDL names the face buttons by position: "south" is Cross on PlayStation and A on Xbox. Create and View are SDL's BACK; Options and Menu are its START. The triggers are axes, so "pulled fully" means past `LAUNCH_TRIGGER` (0.9). Each context is checked separately, and while a card is showing, its own context takes the press first, so the flight never sees it.

| Where | Action | PlayStation | Xbox |
|---|---|---|---|
| Flight | Steer | Left stick (analogue), D-pad left/right | Left stick, D-pad left/right |
| Flight | Throttle up / down (held; harder pull, faster) | R2 / L2 | RT / LT |
| Flight | Light the engine / let go of a stage | Cross | A |
| Flight | Full power / engine off | Triangle / Circle | Y / B |
| Flight | Steering help (T) | Square | X |
| Flight | Slower / faster time | L1 / R1 | LB / RB |
| Flight | Zoom | Right stick up/down | Right stick up/down |
| Flight | Map | Create | View |
| Flight | Escape tower / parachute | D-pad up / D-pad down | D-pad up / D-pad down |
| Flight | Hide HUD / key hints | R3 / L3 | RS / LS |
| Flight | Back to the pad / to the workshop | Not set (the cards have them; the Controls page can bind them) | Not set |
| Anywhere | Esc (twice for the menu, as on the keyboard) | Options | Menu |
| Flight card | Carry on / fly again / workshop | Cross / Triangle / Circle | A / Y / B |
| Story flight's hint card | Try again / skip | Cross / Square | A / X |
| Story end card | To the menu / play again | Cross / Triangle | A / Y |
| Workshop | Move the pointer; click, or hold to drag | Left stick; Cross | Left stick; A |
| Workshop | Remove a part / put it away | Circle | B |
| Workshop | Previous / next part on the sprue | L1 / R1 | LB / RB |
| Workshop | Mirror / new name / next goal / LAUNCH | Square / Triangle / Create / R2 pulled fully | X / Y / View / RT pulled fully |
| Menus, Controls page | Move / choose / back / switch tab | D-pad or left stick / Cross / Circle / L1, R1 | D-pad or left stick / A / B / LB, RB |
| Story picker | Start over | Triangle | Y |
| Story | Next line / pick a choice | Cross / D-pad up/down, then Cross | A / D-pad up/down, then A |

The PS and Xbox Home buttons are left alone, because the system may own them.

**Rules every part follows** (the readers found these traps in the code):
- **A pad press never becomes a posted keyboard or mouse event.** It is turned into an action, or a direct call, inside the App and the scene. The last-device tracker only ever sees real events, so a pad click in the workshop cannot flip the pictures back to the keyboard. The Esc key and the pad's Options button both call one App entry point for the two-press rule (today that rule lives only in the App's `KEYDOWN` branch, `game/app.py`).
- **Held input is read from both devices all the time.** `Bindings.held` calls `pygame.key.get_pressed()` on every call and indexes it by key, so the smokes' stand-in keeps working. The last device used only decides which pictures are shown.
- **A button or trigger held across a scene change, or as a card opens or closes, counts as not pressed until it is let go once.** Otherwise pulling RT to launch from the workshop would land in flight with the throttle already held.
- **The hint lists keep their shape.** `strings.HINTS_*`, `strings.REPORT_HINTS_*`, `strings.HINT_CHUTE`/`HINT_ESCAPE`, `text.CALLOUTS` and the director's `RETRY_KEY_CAP`/`SKIP_KEY_CAP` stay `(keyboard cap, words)` with today's caps, so the tests that read them stay valid. A map in `game/input/` says which action each default cap stands for (including two-key caps such as `"A  D"`). The scene swaps in the cap to draw at draw time: a rebound key, or a `pad:` picture. `game/content/report.py` is left alone; `flight_report.py` swaps the caps after it builds the card.
- **`game/content` may import only the pure list of action ids** (`game/input/actions.py`, no pygame), never the bindings. Content code that turns key words into text takes a `word(action) -> str` function from the scene.
- No frozen signature in `docs/ARCHITECTURE.md` section 4 changes. Keys and labels reach `BuilderUI` as an optional keyword or a setter, and pad events pass through `Scene.handle_event` as they are.

Each part below is its own branch and pull request, merged before the next starts (AGENTS.md section 8). Every check is hidden and writes only to scratch. No real controller is connected here: tests and the pad smoke post synthetic controller events, which pygame-ce 2.5.8 reads back intact (checked again for this plan).

##### 7.5a — One table of controls (no visible change)
- **Owned files:**
  - New: `game/input/__init__.py`, `game/input/actions.py` (action ids and contexts only, no pygame), `game/input/defaults.py` (default keys, and the default-cap-to-action map), `game/input/bindings.py`, `game/input/tuning.py`, `tools/controls_table.py`, `tests/test_input_bindings.py`
  - Changed: `game/scenes/flight_controls.py`, `game/scenes/flight.py`, `game/scenes/flight_report.py`, `game/scenes/story_director.py`, `game/scenes/menu.py`, `game/scenes/story.py`, `game/scenes/build.py`, `game/scenes/story_overlay.py`, `game/scenes/session.py` (`app.session.bindings`, the default table), `game/ui/builder.py` (keys as data from the scene), `docs/ARCHITECTURE.md` (the new package and what may import it), `game/scenes/README.md`
- **Tasks:**
  1. **`game/input/`** imports pygame, `game.config` and the standard library only. `game/ui` never imports it, and `game/content` imports only `actions.py`. An **action** is a named thing the player does (`stage`, `steer_left`, `map`, `card_again`, `story_retry`, `story_skip`). Actions are grouped by context: flight, flight card, story hint card, story end card, workshop, menu, picker, story, controls. `defaults.py` gives every action its keys today. Check it against the code, not only `tocome.md` F3; for example the lid's kits are `kit_0` to `kit_9`, and `0` is LEARN TO FLY. `Bindings` has `pressed(event, context)`, `held(action)`, `cap(action, device)`, `rebind`, `to_dict` and `from_dict`. Esc, F3 and F12 stay App keys, not actions.
  2. Scenes ask "was `stage` pressed?" instead of naming keys. This covers the flight, the flight card, the story director's retry and skip, the menu and picker, the story scene and the workshop. The old key tuples in `flight_controls.py` (`PILOT_KEYS`, `DEPLOY_CHUTE`, ...) and the director's tuples stay as aliases built from the bindings, because tests and both smokes read them.
  3. A test checks that every default cap in the hint lists, call-outs and cards (the shape rule above) maps to an action bound to that key.
  4. `tools/controls_table.py --markdown` prints the controls tables, for Stage 9 to paste into the README.
- **Done checks:** every key does exactly what it did, so the full suite, `tools/smoke.py` (`SMOKE OK`) and `tools/story_smoke.py` (`STORY SMOKE OK`) pass unchanged; plus `tests/test_input_bindings.py`.

##### 7.5b — Controllers, button pictures and key words
- **Owned files:**
  - New: `game/input/pad.py`, `game/input/device.py`, `game/ui/glyphs.py`, `game/scenes/build_pad.py`, `game/content/key_words.py` (pure: fills `{key:ACTION}` in a sentence from a `word` function), `tools/pad_smoke.py`, `tests/test_input_pad.py`, `tests/test_ui_glyphs.py`
  - Changed: `game/config.py` (switch `CONTROLLER = True`), `game/app.py`, `game/ui/kit.py` (`keycap`), `game/ui/hud_parts.py` (`small_key`), `game/ui/dialogue.py`, `game/ui/story_card.py`, `game/ui/builder.py`, `game/ui/builder_draw.py`, `game/ui/builder_sheet.py`, `game/scenes/flight_controls.py`, `game/scenes/flight.py`, `game/scenes/flight_effects.py` (`say` fills key words), `game/scenes/flight_report.py`, `game/scenes/story_director.py`, `game/scenes/story_overlay.py`, `game/scenes/story.py`, `game/scenes/menu.py`, `game/scenes/build.py`, `game/content/strings.py`, `game/content/story/text.py`, `game/content/story/lint.py`, `game/content/story/paths.py`, all three `.story` scripts (key words only), `tests/test_story_round_before_tea.py`, `game/content/story/README.md` (the key word in the script format), `game/ui/README.md`
- **Tasks:**
  1. **`pad.py`.** `Pads` calls `pygame._sdl2.controller.init()` (only when `CONTROLLER` is on, and never in scripted runs). It opens pads on `CONTROLLERDEVICEADDED` and drops them on `CONTROLLERDEVICEREMOVED`. It builds a `PadState` **from events only**, so tests can post them: sticks with a dead zone, triggers 0..1 from their axes, buttons and fresh presses. `family(name)` returns `"playstation"` (PS4, PS5, DualSense, DualShock), `"xbox"` or `"generic"`. With several pads, any pad's input counts.
  2. **`device.py`, the last device used.** It switches to the pad on a button, or on a stick or trigger past `SWITCH_AXIS` (about 0.5, well above the 0.18 dead zone). It switches to the keyboard on any real `KEYDOWN`, `MOUSEBUTTONDOWN` or `MOUSEWHEEL`, never on mouse movement. The App owns both objects and updates them before its Esc, F3 and F12 handling. Scenes read `app.device` ("keyboard", or a pad family). Unplugging the last pad switches to the keyboard and shows `strings.PAD_GONE`; plugging one in shows `strings.PAD_READY` ("{name} is ready."). Both go through `scene.notify` (as `App._notify` already does); `StoryScene` gains a `notify`.
  3. **Flight.** The stick is turned into steer (stick left means steer left, which is positive in the sim), added to the keys' and clamped to -1..1. The sim already takes `input_steer` in -1..1, so the sim does not change. The triggers move the throttle at a rate set by how hard they are pulled. Any pad pilot action takes over from the autopilot, as `PILOT_KEYS` do today. The cards and the story director take their pad actions from the table above.
  4. **Pictures.** `glyphs.py` has `glyph(glyph_id, k, height, color, fill)`, cached, for ids such as `pad:south`, `pad:r2`, `pad:dpad_up` and `pad:lstick`, in the PlayStation and Xbox styles. It draws at both cap heights, `kit.KEY_H` and the HUD's `HUD_KEY_H`, plain and filled: filled is used by the pressed call-out plate and the chosen menu card. A glyph is one ink on the cap colour, on the K grid. `kit.keycap` and `hud_parts.small_key` draw a glyph when the label starts with `pad:`. The scenes pass `Bindings.cap(action, app.device)` wherever a cap is drawn: the flight strip and opening call-out (`flight.py`), the call-outs (`story_overlay.py`), both cards, `dialogue.py`'s next-line cap and `story_card.py`. On a pad, dialogue choices drop their digit caps and the highlighted one shows the south button. The D-pad moves the `StoryScene.hover` that already exists.
  5. **Workshop.** `build_pad.py` moves a pointer with the left stick. It hands `BuilderUI.handle_event` pygame event objects it builds itself, without posting them (press, drag and release; B as the right button). `BuilderUI` learns to draw the pointer, to step to the previous or next part, and `set_labels(labels)`, which re-runs its layout, because a glyph is not as wide as "Enter". `BuildScene` calls it when `app.device` changes.
  6. **Key words in sentences.** A sentence writes a key as `{key:ACTION}`, for example `TALLOW: {key:stage} lights the engine.` (no script uses braces today) or `"R to try again"` becoming `{key:story_retry} to try again`. This covers:
     - every key mention in the three `.story` scripts, and nothing else in them;
     - the failure hints and objective labels in `text.py`;
     - the notes, toasts and rule hints in `strings.py` that name keys (`FUEL_OUT_STAGE`, the X toasts, `MENU_ESC_AGAIN(_STORY)`, and others).

     `key_words.fill(text, word)` resolves them where text is shown: `story.py` before it wraps a line, starts the typewriter or lays out the choices, and `flight_effects.say`, `FlightScene.notify`, the director's hint card, the call-outs and the flight card. The words are `strings.KEY_WORDS` for keys ("Space", "Z", "the full stop key") and `strings.PAD_WORDS` for each family ("Cross", "Triangle", "R2"; "A", "Y", "RT"). The story lint fails on an unknown action, and on a bare key name where a key word belongs (Space, the full stop or comma key, or a lone capital letter followed by "to" or "is"). `paths.line_cost` measures a line after filling it with the keyboard words, so the five-minute check does not drift. `tests/test_story_round_before_tea.py` fills the tokens before it checks the keys a line names.
- **Done checks:**
  - `tests/test_input_pad.py`: events to `PadState`, dead zones, and the last-device rule: a key press switches back; mouse movement, a drifting stick and the workshop's own pointer events do not. Also a hold across a scene change, and hot-plug with a fake pad.
  - `tests/test_ui_glyphs.py`: every glyph bakes at K 2 and 3, at both heights, plain and filled, on the grid, in the allowed colours.
  - `tools/story_lint.py`.
  - `tools/pad_smoke.py --out <scratch>`: it posts pad events to open free flight from the menu, light the engine, steer, open the card, place a part in the workshop, and advance a story line and pick a choice. It saves PNGs with pad pictures showing, and prints `PAD SMOKE OK`.
  - `tools/smoke.py` and `tools/story_smoke.py` still green. With `CONTROLLER = False` the suite and `SMOKE OK` stay green, and no controller code initialises.
  - Screenshots of the flight key strip, a story call-out and the card, in both styles, at 1600x900 and 1024x576.

##### 7.5c — The Controls page: view and change every control
- **Owned files:**
  - New: `game/scenes/controls.py`, `game/ui/controls.py`, `tests/test_controls_page.py`
  - Changed: `game/app.py` (`SCENES`; `main.py --scene controls` follows from it), `game/scenes/menu.py` (a `controls` item, key `C`, and its branch in `activate`), `game/scenes/session.py` (load and save the bindings), `game/content/strings.py` (a "Controls" section and `ACTION_LABELS`), `game/ui/style.py` (layout numbers), `docs/handbook/tocome.md` (mark F3, (b) and (c) as built, with what was left out). Also `game/ui/menu.py` and `game/ui/menu_layout.py`, only if the new row does not fit at 1024x576.
- **Tasks:**
  1. **The page** is a waterslide decal sheet in the kit's style. Three sprue-number tabs run along the top: **Keyboard**, **PlayStation** and **Xbox**. It opens on the tab for the device last used. Rows are grouped Flight, Cards, Workshop, Story, and Menus. Each row is a keycap or button picture and a line from `strings.ACTION_LABELS`. Menu rows are shown but marked fixed, and cannot be changed.
  2. **Changing a control.** Pick a row (Up/Down, the D-pad, or the mouse) and press Enter or A. The row asks for a key, or for a button on the controller. Only that tab's kind of input is taken: on a pad tab any connected pad's button counts. Esc cancels on the keyboard tab, and Options on a pad tab; after 5 seconds it cancels itself. With no pad connected, the pad tabs can be viewed and say "Plug in a controller to change these." The App's own inputs (Esc, F3, F12, Options/Menu) are reserved and refused with a note. If the new input already belongs to another action in the same context, the two **swap**, and a short note says so. A clash is never saved. *Reset to defaults* is the last row of each tab, and *Button pictures: Auto / PlayStation / Xbox* sits on the pad tabs.
  3. **Saved** at once to `saves/controls.json` through `SaveStore` (`{"version": 1, "keyboard": {...}, "playstation": {...}, "xbox": {...}, "pictures": "auto"}`). It is read leniently: an unknown action or a bad input is dropped and its default kept. Scripted runs and `--fresh` keep it in memory. A change shows at once in every hint, call-out and key word.
  4. Esc, B or Backspace goes back to the lid. The page's `on_escape` handles that, because the App treats only the lid and the picker as places Esc quits from. The lid is already full at 1024x576, so CONTROLS is a small row, like Quit.
- **Done checks:**
  - `tests/test_controls_page.py`: every action appears once, in the right group; a rebind takes effect and round-trips through the save; a swap happens instead of a clash; reserved inputs are refused; reset works; a pad tab with no pad cannot capture.
  - `main.py --scene controls --frames 60 --hidden --screenshot <scratch>/controls.png` for each tab at 1600x900, 1280x720, 1024x576 and 1920x1080, looked at and fixed.
  - `tools/smoke.py` still `SMOKE OK`.

**Needs a person, about 30 minutes, after 7.5c:** plug in a real PlayStation pad and a real Xbox pad, by USB and by Bluetooth if possible. Check that the buttons match the table, the pictures switch both ways, unplugging hands back to the keyboard, and a rebind sticks after a restart. Agents cannot test real hardware, and macOS may ask for input-monitoring permission for some pads.

---

#### Stage 8 — *Red Dust* & *Round Before Tea* Script Polish
- **Owner:** **Agent B (Light Lane)** — *Weight: 1.5 pts*
- **Starts after Stage 7.5b is merged (Sync Point 3.5).** Write every key a line names as a key word, `{key:ACTION}` (Stage 7.5b), never a bare letter; the lint fails otherwise. How a key is said ("the full stop key") is then a word in `strings.KEY_WORDS`, not in the script. `tests/test_story_round_before_tea.py` already fills the key words before it checks the keys a line names (7.5b).
- **Owned files:**
  - `game/content/story/scripts/red_dust.story`, `game/content/story/stories/red_dust.py`
  - `game/content/story/scripts/round_before_tea.story`, `tests/test_story_round_before_tea.py`
- **Tasks:**
  1. **`red_dust.story` & `stories/red_dust.py`:**
     - Clarify orbital deorbit coaching in `call` and `radio_deorbit`: tell the player *which key* burns (`Z` full power) along the purple descent guide until the touchdown mark reaches Mars Base, then `X` to cut the engine, `C` for the chute, and `W` for engine braking in Mars's thin `90 m` air.
     - Add a `took_rock` callback in `ending_snug` (e.g. Pip glad `Four Minutes` made it inside out of the dust too) so the boarding choice pays off in **both** endings, plus a tiny cargo weight (`5 kg`) when `took_rock == 1` if clean in `stories/red_dust.py`.
  2. **`round_before_tea.story` & `tests/test_story_round_before_tea.py`:**
     - Update `"Tarn"` → `"Earth"` throughout.
     - Add clear physical context for `140 m` and `240 m` (*"Earth's air ends at 140 metres—stay above that and nothing slows you down"*).
     - Write the full stop and comma keys as `{key:warp_faster}` and `{key:warp_slower}`. If the spoken word needs to be clearer for UK and US keyboards (for example "the full stop key (.)"), change only that entry of `strings.KEY_WORDS` (Agent B may make that one edit in `strings.py`).
     - Update `tests/test_story_round_before_tea.py` assertions to match.
- **Done checks:**
  - `.venv/Scripts/python.exe tools/story_lint.py`
  - `.venv/Scripts/python.exe -m pytest tests/test_story_round_before_tea.py -q`

---

### WAVE 4 — Documentation & Full Multi-Size Verification (Parallel After Sync 3)

#### Stage 9 — Documentation, Handbook & `DECISIONS.md` Sync
- **Owner:** **Agent B (Light Lane)** — *Weight: 1.0 pt*
- **Owned files:**
  - `docs/DECISIONS.md`, `docs/STORY.md`, `docs/PLAYTEST_FEEDBACK.md`
  - `game/content/story/README.md`, `README.md`, `AGENTS.md`
- **Tasks:**
  1. Append new entries at the bottom of `docs/DECISIONS.md` (never renumbering old ones) covering: `1600×900` / `800×450` grid, Real Solar System world names, Flight-control-only story clock, *Frost Morning* cold-booster test & rebuttal meeting, and *Red Dust* Mars Base beacon + purple descent guide.
  2. Write the Stage 7.5 entries too (from its three pull requests): the input actions table, controllers and the last-device rule, key words in scripts, the Controls page and `saves/controls.json`. Update AGENTS.md for it: the `CONTROLLER` switch in section 4's switch table, `--scene controls` in the flag table, `game/input/tuning.py` in rule 7's tuning files, `tools/pad_smoke.py` in the check table, and posting controller events in section 7. Section 4 then has eight switches, not seven; say that the all-switches-off measurement there was taken before `CONTROLLER` existed, or run it again. Replace the README controls tables with the output of `tools/controls_table.py --markdown`.
  3. Update `AGENTS.md` (default window size `1600×900`, world names, story clock notes), `README.md`, `docs/STORY.md`, `game/content/story/README.md`, and mark completed items in `docs/PLAYTEST_FEEDBACK.md`.
- **Done checks:**
  - Check all markdown links and command flags match the code.

---

#### Stage 10 — Full Suite, Both Smokes & 4-Resolution Visual QA
- **Owner:** **Agent A (Heavy Lane)** — *Weight: 2.5 pts*
- **Owned files:** Scratch outputs only (plus any surgical fix found during final sign-off).
- **Tasks:**
  1. Run full headless test suite: `.venv/Scripts/python.exe -m pytest tests -q`
  2. Run story linter: `.venv/Scripts/python.exe tools/story_lint.py`
  3. Run free-flight end-to-end smoke: `.venv/Scripts/python.exe tools/smoke.py --out <scratch>/smoke` (`SMOKE OK`)
  4. Run full 3-story smoke across every ending: `.venv/Scripts/python.exe tools/story_smoke.py --out <scratch>/story` (`STORY SMOKE OK`, every timed run under 5 min)
  5. Render and visually inspect `tools/shots.py` and key story frames at **`1600×900`**, **`1280×720`**, **`1024×576`**, and **`1920×1080`**, verifying zero overlapping decals, crisp pixel grid alignment, clear Mars Base beacon + purple guide line, and accurate *Frost Morning* rockets/diagrams.
  6. Run `tools/pad_smoke.py --out <scratch>/pad` (`PAD SMOKE OK`), and look at the Controls page (each tab) and the pad pictures on the flight strip, a story call-out and the card at the same four sizes.
  7. Confirm `git status` shows zero stray files in `saves/` or `captures/`.

---

## 5. Copy-Paste Kickoff Prompts for the Two AI Sessions

> From Wave 2 on (2026-11-28), every stage is done on its own branch from the latest `main` and handed in as a pull request; a person merges at each sync point (AGENTS.md section 8, "Branches"). Agent A's Stages 2, 3, 4 and 7 and Agent B's Stages 1, 5 and 6 are already on `main`. Next: Agent A does Stage 7.5 (a, b, c). Agent B's Stage 8 starts once 7.5b is merged. Until then Agent B can begin Stage 9's DECISIONS entries for Stages 1 to 7 and the PLAYTEST_FEEDBACK ticks, which 7.5 does not touch.

### Prompt for Agent A (High-Quota / Heavy Lane — 2–3× Usage)
> Read `AGENTS.md`, `docs/PLAYTEST_FEEDBACK.md`, and `docs/IMPLEMENTATION_PLAN.md`. You are **Agent A (Heavy Lane)**. Execute **Stage 2** first (staying strictly inside Stage 2's owned files; use a scratch folder outside the repo for all `--out` paths, work on your own branch and open a pull request as AGENTS.md section 8 says). Report every file changed and the output of Stage 2's verification commands, then wait for Sync Point 1 before starting Stages 3 & 4.

### Prompt for Agent B (Standard-Quota / Light Lane — 1× Usage)
> Read `AGENTS.md`, `docs/PLAYTEST_FEEDBACK.md`, and `docs/IMPLEMENTATION_PLAN.md`. You are **Agent B (Light Lane)**. Execute **Stage 1** first (staying strictly inside Stage 1's owned files; run only Stage 1's targeted checks to conserve quota, use a scratch folder outside the repo for all `--out` paths, and work on your own branch and open a pull request as AGENTS.md section 8 says). Report every file changed and your check results, then wait for Sync Point 1 before starting Stages 5 & 6.
