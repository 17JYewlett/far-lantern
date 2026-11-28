# Research

Raw output of the planning-day ideation run (2026-11-27). Nine agents: five
brainstormed from different angles, four reviewed the results independently.
The summaries the team should read are [../IDEAS.md](../IDEAS.md) and
[../DESIGN.md](../DESIGN.md); these files are the unabridged source.

| File | What it is |
|---|---|
| `ideation/hooks_ideas.json` | Eight core-mechanic hooks, each with how it plays, risk and theme notes |
| `ideation/hooks_review.json` | A skeptic's score, realistic hours and cheapest version for each hook |
| `ideation/soul_ideas.json` | Eight ideas for personality, feel and discovery |
| `ideation/soul_review.json` | The skeptic's review of those |
| `ideation/art_direction.json` | Four code-only visual identities and procedural recipes |
| `ideation/render_tech.json` | Rendering stack study with sources, fourteen techniques, packaging and web notes |
| `ideation/render_tech_review.json` | Independent verification of every version and API claim |
| `ideation/sim_design.json` | Simulation design study with measured numbers |
| `ideation/sim_design_review.json` | Independent re-computation, plus a list of pitfalls |

## Things to know before trusting a number

- The simulation study and its review were written for a **40 km home world**.
  The project then chose tiny planets (about 1 km). The formulas and the
  architecture carry over; the specific speeds, times and masses do not. The
  numbers in use are in [../PHYSICS.md](../PHYSICS.md).
- The art study ranks identities for a CPU-only renderer. The project uses GPU
  shaders, which makes the lit, atmospheric look far cheaper than it says.
- Claims marked `"verified": false` or `"status": "unverified"` were not
  confirmed by the reviewer. Web builds, Windows and frozen apps were not
  tested by anyone.

## Pitfalls the simulation review found

These are independent of scale and worth re-reading before touching
`game/sim`. Under each, in italics, what the review of the mockup
(2026-11-27) found. The ids are the review's; the fixes are recorded in
[../DECISIONS.md](../DECISIONS.md) entries 25 to 28, and what is still open in
[../ROADMAP.md](../ROADMAP.md) section 8.

1. **Straight-up launches.** A perfectly vertical trajectory has zero angular
   momentum and breaks naive orbital-element code. It is the first thing a new
   player does.
   *Held up: the three starters flown hands-off, and straight drops on all
   seven bodies at every warp level, gave no exception and no NaN.*
2. **Explicit quadratic drag can blow up** for light objects at speed. Use an
   implicit form and assert that state stays finite.
   *Held up: 20 to 3000 m/s through every atmosphere with mixed frame times
   stayed finite; the step is always 1/120 s, however long the frame.*
3. **Stability does not emerge from a single drag formula.** Split drag into
   body-frame axial and lateral parts or fins will appear to do nothing.
   *Held up: fins low recover, no fins is neutral, fins on top diverge, and
   the "Top-heavy" warning agrees.*
4. **Resting contact may never settle** with a hand-rolled impulse solver.
   Resolve touchdown, then snap to a pinned landed state.
   *Fixed (SIM-3): 719 of 720 test drops landed; a lopsided craft resting
   within 5 cm of the edge of its feet was never pinned. The margin is now 0
   and 1200 drops all land. Also fixed (SIM-2): a booster running dry on the
   step a part broke confused which part broke.*
5. **Sphere-of-influence switches glitch** unless the marker, the warp clamp
   and the switch use the same radius, the frame change uses the body's state
   at the same instant, and cached orbits are invalidated.
   *Held up for the switch itself (165 switches, position jumps under 1e-9 m).
   Fixed around it: rails warp could miss a fast pass through a small moon's
   sphere (SIM-7), and the camera and the HUD readouts jumped on capture
   (VIS-6, VIS-5).*
6. **Jitter is frame timing, not floating point.** Interpolate what is drawn
   between simulation ticks, and move exhaust particles with the vessel.
   *Not checked: drawing is not interpolated between ticks (`World.step_fraction`
   exists, but no scene reads it), and frame pacing in a visible window could
   not be measured in a hidden one. The sim state is bit-identical for any
   frame time, settled views show no flicker, and exhaust lives in the body's
   frame and moves with sim time.*
7. **The camera's "up" blend must finish inside the atmosphere.** If the
   parking orbit sits inside the blend band the view rocks once per lap.
   *Fixed (CODE-3): laps of a low orbit banked whole turns into the camera's
   roll, which spun the view on the way down and after R. The ascent blend
   itself held up. Still open (PLAY-7): on Nib the view turns about 120
   degrees in one second just as the braking burn starts.*
8. **Warp edge cases.** Leave a margin above the atmosphere before going on
   rails; near-circular orbits divide by the eccentricity.
   *The orbit maths held up (no drift at 1000x, near-parabolic and
   near-circular cases). Four warp bugs were found and fixed: a request on the
   frame warp dropped rode through the body (SIM-4), a refused request left a
   stale orbit (SIM-5), hold kept an old heading (SIM-6), and rails warp let go
   11 m above an airless moon (PLAY-6).*
9. **Control feel.** Turning authority varies enormously between a full stack
   and a bare pod; steer by commanded rate with a cap, and give landers a
   small engine so they are not flown at 6 % throttle.
   *Fixed, both halves, and both still need a person: the nose coasted on
   about 1.7 times as far as it had turned after the key was released
   (PLAY-1; manual turning is now capped at 40 degrees a second, which
   replaces SIM-9), and landers hovered on a few frames of W (SIM-10; W/S are
   now slow near zero).*
10. **Angle seams.** The terrain array wraps at angle zero; test a landing on
    the seam.
    *Held up: lookups agree to 4e-6 m at 0, 2 pi and the sample edges, and
    landings across the seam land normally.*
