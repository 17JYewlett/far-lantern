# Parallel Implementation Plan: Playtest & Dialogue Overhaul

Created on 2026-11-28 to address every issue in [PLAYTEST_FEEDBACK.md](PLAYTEST_FEEDBACK.md), structured into **10 stages across 4 sync waves** for **two concurrent AI coding sessions** with strict file isolation (`0` shared-file edits within the same wave).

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
| **Agent A (Heavy Lane — High-Quota AI)** | **~72% (15.5 pts)** | **Stages 2, 3, 4, 7, 10** | Owns cross-cutting simulation/world migrations (20+ test files), story clock & quest-engine logic, the deep *Frost Morning* mechanics + full script rewrite, and CPU/token-heavy full `pytest` + `smoke.py` + `story_smoke.py` runs. |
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

  SYNC2 --> S7
  SYNC2 --> S8
  SYNC3(["Sync Point 3: merge the pull requests, pull main"])
  S7 --> SYNC3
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

#### Stage 8 — *Red Dust* & *Round Before Tea* Script Polish
- **Owner:** **Agent B (Light Lane)** — *Weight: 1.5 pts*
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
     - Clarify `"the full stop key"` → `"the period key, full stop"` (or clear wording matching `.` for both UK and US keyboards).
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
  2. Update `AGENTS.md` (default window size `1600×900`, world names, story clock notes), `README.md`, `docs/STORY.md`, `game/content/story/README.md`, and mark completed items in `docs/PLAYTEST_FEEDBACK.md`.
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
  6. Confirm `git status` shows zero stray files in `saves/` or `captures/`.

---

## 5. Copy-Paste Kickoff Prompts for the Two AI Sessions

> From Wave 2 on (2026-11-28), every stage is done on its own branch from the latest `main` and handed in as a pull request; a person merges at each sync point (AGENTS.md section 8, "Branches"). Agent A's Stage 2 and Agent B's Stages 1, 5 and 6 are already on `main`.

### Prompt for Agent A (High-Quota / Heavy Lane — 2–3× Usage)
> Read `AGENTS.md`, `docs/PLAYTEST_FEEDBACK.md`, and `docs/IMPLEMENTATION_PLAN.md`. You are **Agent A (Heavy Lane)**. Execute **Stage 2** first (staying strictly inside Stage 2's owned files; use a scratch folder outside the repo for all `--out` paths, work on your own branch and open a pull request as AGENTS.md section 8 says). Report every file changed and the output of Stage 2's verification commands, then wait for Sync Point 1 before starting Stages 3 & 4.

### Prompt for Agent B (Standard-Quota / Light Lane — 1× Usage)
> Read `AGENTS.md`, `docs/PLAYTEST_FEEDBACK.md`, and `docs/IMPLEMENTATION_PLAN.md`. You are **Agent B (Light Lane)**. Execute **Stage 1** first (staying strictly inside Stage 1's owned files; run only Stage 1's targeted checks to conserve quota, use a scratch folder outside the repo for all `--out` paths, and work on your own branch and open a pull request as AGENTS.md section 8 says). Report every file changed and your check results, then wait for Sync Point 1 before starting Stages 5 & 6.
