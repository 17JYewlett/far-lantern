# First-Playtest Observations & Outsider Dialogue/UX Assessment

Compiled on 2026-11-28 from the first live human playtest on Windows, the first-observations feedback sheet, and a full outsider walkthrough of the dialogue scripts and UI without relying on internal design-doc knowledge.

---

## 1. Summary of Core Findings

1. **Resolution & UI density (Free Flight & Global):** The current base window/logical resolution (`1280×720` window on a `640×360` integer-scaled pixel grid) feels too chunky and cramped; increasing base resolution by **15–20%+ (around `900p–1000p`, e.g. `1600×900` or higher logical grid)** would give worlds, trajectories, and HUD strips needed breathing room.
2. **Countdown timers run while reading dialogue:** In *Frost Morning*, simply reading the 7 intro lines at a normal human pace burned the timer from `03:45` down to `02:20` (over a third of the clock gone before touching the controls), causing dialogue (*"Dawn in under four minutes"*) to contradict the live HUD (`02:52`). **Timers should only start once the player actually has flight control.**
3. **Insider shorthand instead of clear context & stakes:** Because scenes were compressed to ~6–8 short lines to beat reading-time budgets, scripts skip essential context (who is aboard, what a booster joint/seal actually does, what happens if fire gets through, what altitude "above the air" means, and why `FUEL` is `10%`).
4. **Weak cause-and-effect & objectives in *Frost Morning*:** Flying a seal on a rocket to "get it cold" feels poorly explained and redundant when you immediately test a seal in a cup of icy meltwater on the meeting table anyway, and the meeting reduces to clicking unpreviewed diagrams. Stronger logic and more meaningful mini-quest objectives are needed.
5. **Visual/rocket misdirection in *Frost Morning*:** The Story Picker previews the tall **Long Lantern** rocket, then Beat 1 (`@backdrop shop night`) loads a small, stubby rocket (**Sample Kettle**) on the outdoor pad while the opening line says *"At dawn the Long Lantern flies..."*, making players think the stubby rocket *is* the Long Lantern.
6. **World naming ("Tarn" → "Earth"):** Replace the fictional homeworld name **Tarn** with **Earth** and drop the fake-planet indirection. *(See [Section 5](#5-world-naming-renaming-tarn-to-earth) for codebase impact and story considerations.)*
7. ***Red Dust* base visibility & landing guidance:** Locating the Mars base from orbit is very difficult, and *"Burn when we're just ahead"* is too vague. Precise surface location markers and clearer trajectory/landing guidance UI (e.g. a target pin + landing-zone indicator or trajectory guide line) are needed, alongside fixing the ending crew-count contradiction.

---

## 2. Where Dialogue & Player-Facing Text Live

All player-facing copy is split across these files (checked by `tools/story_lint.py`):

| File | Purpose |
|---|---|
| `game/content/story/scripts/frost_morning.story` | **Story 1 script** (316 lines): shop intro, Cold Soak radio, launch meeting, afternoon/dawn launch radio, endings, and `# DRAFT` Challenger dedication. |
| `game/content/story/scripts/red_dust.story` | **Story 2 script** (173 lines): Mars orbit call, descent radio, boarding choice, ascent radio, delayed Earth messages, and both endings. |
| `game/content/story/scripts/round_before_tea.story` | **Tutorial / Story 0 script** (214 lines): step-by-step orbit & landing lesson over the radio (`0 LEARN TO FLY`). |
| `game/content/story/text.py` | Story-mode UI copy: picker blurbs, cast names/roles, quest/objective labels, failure hints, evidence titles/descriptions, teaching call-outs, and ending summary cards. |
| `game/content/strings.py` | Free Flight & global copy (539 lines): HUD key hints, flight toasts, world-awakening lines, rocket name generator words, and crash/landing Flight Report Cards. |
| `game/scenes/story_stage.py` | Maps `@backdrop PLACE TIME` to live rendered scenes (`PLACES` table — controls which rocket and zoom appear behind dialogue). |
| `game/ui/evidence.py` | Draws the seal-squeeze / meltwater 3-panel diagrams and flight-temperature scatter charts in *Frost Morning*. |
| `game/content/story/lint.py` | Enforces line-length caps, reading budgets, banned real-world terms, and meeting-path solvability. |

---

## 3. First-Playtest Observations (from Feedback Sheet)

### 3.1 Free Flight & Display Resolution
- **Observation:** Base resolution should be **15–20% higher at minimum — around `900p–1000p`** (e.g. `1600×900` or `1728×972` vs. current `1280×720`).
- **Codebase context (`game/config.py`, `game/ui/kit.py`):**
  - Default `WINDOW_SIZE` is `(1280, 720)`.
  - `game/ui/kit.py` computes an integer pixel-art scale `K = max(1, round(window_height / 360))`, giving a `640×360` logical canvas at `720p` (`K = 2`).
  - At `1600×900` or `1920×1080`, adjusting either `WINDOW_SIZE` or the logical base height (`360` → ~`430–480`, or running `K = 2` at `1600×900` = `800×450` logical grid — **+25% more logical space in both axes!**) immediately gives 25% more screen real estate while keeping crisp integer pixel blocks.

### 3.2 Story Timer Behaviour
- **Observation:** **The timer should only start when the user has control!**
- **What happened in playtest:**
  - Opening *Frost Morning* starts `DAWN IN 03:45` immediately during the narrative intro (`StoryScene.update` ticks `state.clock`).
  - Reading the 7 intro lines normally spent **85 seconds** (`03:45` → `02:20` by the time flight control began).
  - By line 6 (`02:52` on the HUD), Gauge still says *"Dawn in under four minutes"*, visibly contradicting the clock right above the dialogue box.
- **Fix direction (`game/scenes/story.py`, `game/content/story/clock.py`):**
  - Do not start/spend the countdown clock during introductory narrative scenes (or pause clock drain whenever dialogue/menus have control, starting the countdown on first flight control / liftoff).

### 3.3 *Frost Morning* Rocket Mismatch, Context & Objectives
- **Observations:**
  1. **Loading / picker rocket mismatch:** The Story Picker displays the **Long Lantern** rocket, then starting *Frost Morning* spawns a **small, stubby rocket** (*Sample Kettle*) on the pad while the narrator says *"At dawn the Long Lantern flies..."* — leading the player to think the stubby rocket *is* the Long Lantern.
  2. **Horribly explained flight prompt:** *"Take this seal above the air, where it's colder than dawn. Space, then C for the chute."* lacks context, clear physical reasoning, and gameplay insight.
  3. **Missing upfront context:** Players need clear prior context on what the challenge is, who is at risk, and why they are doing this before being thrown onto the pad.
  4. **More meaningful objectives / mini-quests:** Instead of one poorly explained hop followed by passively clicking through diagrams in a meeting, *Frost Morning* needs stronger cause-and-effect logic and one or two meaningful, well-explained mini-quests where what you do in flight directly earns and proves your case.

### 3.4 *Red Dust* Base Location & Landing Trajectory UI
- **Observations:**
  - It is very hard to tell **where the Mars base actually is** during descent.
  - Needs **much more precise visual attribution of the base's exact location** on Mars.
  - **UI question raised:** Would adding a **purple line (or guidance visual) tracking where to land** help, or is that too much?
- **Design options (`game/scenes/story_overlay.py`, `game/scenes/flight_view.py`):**
  1. **Surface Beacon + Landing Zone Bracket (Essential, never too much):** Draw a clear vertical beacon pin / site-marker anchored to the base's exact surface coordinates visible even at orbital zoom, plus subtle ground brackets marking the `±100 m` safe landing zone once closer.
  2. **Impact Point Marker + Target Line/Arc (Balanced sweet spot):** Keep the player's existing predicted flight path line, add a crisp **touchdown X / marker** where the current trajectory intersects Mars's surface, and optionally draw a **subtle purple/accent target guide or highlight the touchdown marker** when it lines up inside the base's `100 m` zone. That tells the player *exactly* when to press `X` (cut engine) without flying the ship for them.

---

## 4. Detailed Outsider Walkthrough & Dialogue Critique

### 4.1 *Frost Morning* — Screen-by-Screen Through Fresh Eyes

#### Beat 1 (`shop`, `frost_morning.story` L33–46)
- **Shot 1 (`DAWN IN 03:37`) — Visual misdirection:**
  - *Line:* `NARRATOR: At dawn the Long Lantern flies, on the coldest morning anyone can remember.`
  - *Problem:* `story_stage.py` maps `("frost_morning", "shop")` to `Look("cold_soak", zoom=2.6, ...)` — an outdoor launchpad with the stubby *Sample Kettle* rocket. There is no indoor booster shop, and the rocket on screen is *not* the Long Lantern mentioned in the text and shown on the Story Picker moments earlier.
- **Shot 2 — Joke without stakes:**
  - *Line:* `TALLOW: Ah, new hands. That's what we call apprentices. None of us has hands.`
  - *Problem:* Charming line establishing lantern-folk, but neither `shop` nor `meeting` ever mentions that **three crew members (Captain Votive, Ember, Moss) are aboard the Long Lantern**! A new player plays two-thirds of the story without knowing anyone's safety is at stake. Also clashes slightly if played right after *Round Before Tea*, where Tallow has already been teaching you.
- **Shots 3–5 (`03:18` → `03:00`) — Cryptic engineering shorthand & unlabelled diagram:**
  - *Lines:*
    - `TALLOW: Squeeze a seal and let go. It springs back into the joint before the fire can.`
    - `YOU: And if it's too slow?`
    - `TALLOW (worried): Then the fire finds it. Cold slows it, I think. I need proof by dawn.`
  - *Problems:*
    - If a player doesn't already know Challenger's segmented solid-booster O-ring failure, *"springs back into the joint before the fire can"* is grammatically elliptical and mechanically opaque, and *"Then the fire finds it"* never states the consequence (hot exhaust burning sideways through the booster seam and destroying the rocket).
    - The 3-panel diagram (`@demo seal_squeeze` in `game/ui/evidence.py`) has **no title or labels** (`① ② ③` of a circle between two bars), looking abstract until explained, and stays stuck over the sky for the rest of the scene.
    - *"I need proof by dawn"* — proof for *whom*? No Launch Director or pre-launch review has been mentioned yet.
- **Shot 6 (`02:52`) — Live clock mismatch:**
  - *Line:* `GAUGE (bright): Dawn in under four minutes, at minus four point nought. The nought is important to me.`
  - *Problem:* Good character voice, but because the timer ran during lines 1–5, the HUD reads `02:52` ("under *three* minutes"). Also gives no baseline for what temperatures the boosters normally fly in.
- **Shots 7–8 (`02:38` → `02:20`) — Broken physical logic & unexplained HUD numbers:**
  - *Line:* `TALLOW: Take this seal above the air, where it's colder than dawn. Space, then C for the chute.`
  - *Problems:*
    1. **Why fly a rocket to get a rubber ring cold?** In `tuning.py`, ground night air is already `-6 °C` (colder than dawn's `-4 °C`), and in Beat 3 you literally drop a seal into a **cup of icy meltwater on the table** — making the rocket flight feel logically pointless! *(Fix idea: make the mini-quest test an actual **pressurised test booster joint** in the upper-air cold — or gather live telemetry + upper-air frost/scorch evidence — so the flight proves under real rocket pressure/cold what a tabletop argument alone cannot.)*
    2. **Unexplained `10%` fuel & `140 m` air limit:** The HUD opens showing `14 FUEL 10%` (looks broken/empty if unmentioned) and `1 Carry the seal above the air` alongside `ALTITUDE 0000m` without ever telling the player where "the air" ends (`140 m`).

#### Beat 2 (`cold_soak` radio, `frost_morning.story` L52–85)
- **Shared `radio_chute_open` (`L62–64`) feels out of place during the Dawn Launch abort:**
  - `GAUGE: Chute's open. Under six metres a second, please.` is shared between `cold_soak` and `dawn_launch`. Right after an emergency booster failure and escape-tower abort (`VOTIVE (shaken): Tower's fired, we're clear!`), Gauge politely saying *"please"* as if coaching the pilot's speed — when the unpowered pod is simply hanging on a parachute with nothing the player can press — breaks tension and confuses mechanics.

#### Beat 3 (`meeting`, `frost_morning.story` L89–212)
- **Unannounced evidence:** Gauge's two charts (`chart_damaged` and `chart_all`) appear in your choices without Gauge or Tallow ever mentioning flight records beforehand.
- **Outdoor backdrop vs. indoor dialogue:** `@backdrop meeting night` renders `long_lantern` outdoors on the pad while dialogue talks about a **table** and a **kettle clicking off**.
- **Blind `-1` trap punishes curiosity:** Because players cannot preview `chart_damaged` vs. `chart_all` before clicking, *"Show the usual chart of damaged flights"* penalises the player (`-1` to `heard`) for clicking an item in their own list. Narratively, **Sconce** should put the flawed damaged-only chart on the table first (*"Flight 4 was scorched on a warm morning, so it isn't the cold"*), letting the player **rebut** it with Gauge's full 12-flight chart.
- **Best line hidden behind a suboptimal choice:** Picking the two winning items (`show_seal` + `show_chart_all`) immediately ends the scene via `decide_check`, skipping Tallow's best thematic line in `ask_tallow` (*"Twelve flights, and every one came home. It worked last time. That's what worries me."*).
- **Inconsistent seal description (`text.py` L238 vs. `frost_morning.story` L134):** `EVIDENCE_LINES["stiff_seal"]` says *"One trip above the air, and it no longer springs back"* (permanent damage), whereas `show_seal` squeezes a normal seal and drops it in meltwater to freeze it temporarily.

#### Beats 4–5 (`launched`, `ending_held`, `credits`, `frost_morning.story` L223–316)
- **Sudden authority jump (`L248`):** `VOTIVE: Apprentice, the escape tower is yours.` Hands crew-abort responsibility to a brand-new shop apprentice with no setup (e.g. Tallow putting you on the pad watch switch because you saw the seal test).
- **Unexplained "waking a moon" (`L286`):** `ending_held` says *"Corra the ice moon lights up. The crew have woken it."* Players who try Story Mode before Free Flight have no idea moons "sleep" or "wake".
- **Fourth-wall break before solemn dedication (`L311–315`):** `TALLOW (warm): Thank you for playing, apprentice.` breaks the fourth wall one second before `NARRATOR` delivers the 28 January 1986 Challenger memorial dedication (which is also still marked `# DRAFT: a person must review this wording before it ships`).

---

### 4.2 *Red Dust* — Dialogue & UX Critique

- **What works well:** Clear immediate premise (*"Mars, 2042... Three of us, and one ascent engine that won't light"*), crisp character voices (Rhee, Juno, Pip), and the 20-minute Earth radio-delay running gag (`MISSION`) that pays off in both endings.
- **Issues to fix:**
  1. **Ending crew-count contradiction (`red_dust.story` L157 vs. `text.py` L202):**
     - In orbit (`L114`) and `ending_rescued` (`L157`), Rhee's emotional payoff is counting you in: *"Counted again, to be sure. Still four. Thank you, pilot."*
     - Immediately afterward, the Story Card (`text.py` `ENDING_LINES["rescued"]`) reads: **`"Up and away before the storm. Three people going home."`** — contradicting Rhee's count of four.
  2. **Vague deorbit instruction (`red_dust.story` L45 & L53):**
     - `RHEE: ... Burn when we're just ahead.` doesn't tell a newer player *which key* burns (`Z` / `W` / `Space`), *where* the base is on screen, or that burning retrograde pulls the white landing arc inward toward the base.
  3. **Minimal player choice (`boarding`, L85–104):**
     - Only one choice in the entire story (*"Bring the rock."* vs. *"No time, Pip!"*): both options take the same clock time, add zero cargo mass, and if you reach `ending_snug` after taking the rock, `took_rock` isn't acknowledged at all.

---

### 4.3 *Round Before Tea* (Tutorial) — Dialogue & UX Critique

- **What works well:** Calm pacing, low-stakes tea timer (`warp_spends_clock=False`), one key per objective step, and `radio_*_stall` nudges that only fire if the player hesitates.
- **Issues to fix:**
  1. **Unexplained altitude numbers (`round_before_tea.story` L78, L113):** Tells the player *"X when HIGH passes 240 metres"* and *"Low point above 140 metres: that's an orbit"* without mentioning *why* `140 m` is special (the top of the atmosphere — staying above `140 m` means no air drag).
  2. **UK-only key name (`L95`, `L99`):** Calls `.` *"the full stop key"*, which momentarily puzzles non-UK players ("period key") unless they spot `.` on the UI call-out.
  3. **Continuity into *Frost Morning*:** Because `0 LEARN TO FLY` is highlighted first as a prequel with Tallow and Gauge, launching *Frost Morning* afterward makes Tallow's `"Ah, new hands. That's what we call apprentices"` sound like you have never met.

---

## 5. World Naming: Renaming "Tarn" to "Earth"

The feedback sheet calls out: **"Rename TARN to EARTH, get rid of this fake reference."**

### Where "Tarn" is defined and referenced
- **Solar system data:** `game/sim/system_gen.py` (`SYSTEM` / `"tarn"` body id and display name `"Tarn"`, plus `SYSTEMS` registry; note `RED_DUST` already has a distant body named `"earth"` / `"Earth"`).
- **Story scripts & config:** `round_before_tea.story`, `round_before_tea.py`, `frost_morning.py`, `game/content/story/text.py`, `game/content/strings.py`.
- **Tests:** `tests/test_sim_system.py`, `tests/test_story_round_before_tea.py`, `tests/test_story_stories.py`.

### Design question to confirm before bulk-renaming
- Currently, `docs/STORY.md` ("The line we hold") and `game/content/story/lint.py` intentionally set *Frost Morning* among lantern-folk on a fictional planet ("Tarn") with fictional moons ("Nib", "Corra", "Kiln", "Gloam") so that a Challenger-inspired story doesn't depict real humans/Earth agencies in a cozy game.
- **Two clean ways to apply "Rename Tarn to Earth":**
  1. **Display-name swap only:** Rename the home planet's player-facing name from `"Tarn"` → `"Earth"` across Free Flight, *Round Before Tea*, and *Frost Morning* (keeping internal id `"tarn"` or updating it cleanly, and keeping or renaming the moons as desired), while keeping the lantern-in-a-jar pilot aesthetic.
  2. **Full grounding pass:** Also decide whether *Frost Morning*'s sleeping ice moon (`Corra`) and lantern-folk framing stay as stylised fable elements on toy-scale Earth, or shift closer to *Red Dust*'s grounded tone.

---

## 6. Actionable Backlog Checklist

- [ ] **Resolution:** Increase default window/logical resolution by ~15–25% (e.g. `1600×900` default window / ~`800×450` or `900p–1000p` base layout) and verify all three test aspect sizes.
- [ ] **Story clock:** Hold/pause story countdown clocks during narrative dialogue scenes; start ticking only when the player has active flight control.
- [ ] ***Frost Morning* rocket & backdrop clarity:** Stop showing the stubby *Sample Kettle* while introducing the *Long Lantern* (show the *Long Lantern* first when talking about it, then explicitly cut/pan to the *Sample Kettle* test rig when introducing the mini-quest).
- [ ] ***Frost Morning* narrative & objective rework:**
  - Establish upfront *what* the Long Lantern is doing, that **three crew** are aboard, what a booster joint seal does, and why cold blow-by is dangerous.
  - Redesign the pre-meeting flight into a logical, rewarding mini-quest (e.g. firing/recovering a pressurised cold-test booster rig or multi-step test objective rather than just "make a ring cold" before using table meltwater anyway).
  - Explain `140 m` atmosphere height and `10%` test-hopper fuel clearly.
  - Label the seal diagram panels and unstick the diagram once the conversation moves on.
  - In the meeting, have Sconce cite the flawed damaged-only chart first so the player counters it with the full chart + test proof, and ensure Tallow's *"It worked last time"* line isn't skipped on the winning path.
  - Separate `radio_chute_open` between Cold Soak and the Dawn Launch emergency abort.
  - Remove Tallow's fourth-wall *"Thank you for playing"* right before the Challenger dedication, and review/finalise the `# DRAFT` dedication copy.
- [ ] **Rename Tarn → Earth:** Update player-facing planet name (and confirm moon names / fable framing).
- [ ] ***Red Dust* landing UI & script fixes:**
  - Add a precise surface beacon / pin + `±100 m` landing zone indicator for Mars Base, plus a trajectory touchdown marker / subtle purple landing-track visual.
  - Clarify the deorbit radio instruction (*which key*, *when*, and *watching the path touch the base*).
  - Fix `text.py` `ENDING_LINES["rescued"]` (`"Three people going home"` → `"All four of you going home"` / `"Three crew rescued"` to match Rhee's `"Still four"`).
  - Add a `took_rock` callback in `ending_snug` (and optional tiny mass/time trade-off in `boarding`).
- [ ] ***Round Before Tea* polish:** Mention *why* `140 m` matters (top of the air), clarify *"full stop (`.`)"* for non-UK keyboards, and smooth Tallow's greeting between *Round Before Tea* and *Frost Morning*.
