---
version: 1
slug: "game-ui"
primary_target: "game/ui"
related_targets: ["game/scenes","game/content/strings.py","game/theme.py"]
---

# Surface brief: the game's interface (flight HUD, workshop, flight card, toasts, hints, title, story screens)

Scope: everything drawn on the UI layer of Far Lantern, a desktop pixel-art rocket sandbox (pygame-ce + moderngl, 1280x720 default; 1024x576 and 1920x1080 checked). Mode: Experience (the player is inside the work; the world leads, the interface recedes but has character).

Audience and task: jam judges and players with a few minutes, keyboard and mouse, no tutorial read. They must always know where they are, what the rocket reads, and the one thing to do next. Constraints: everything drawn by code (pixel art, integer scales), colours as roles in game/theme.py, labels in game/content/strings.py, open-licence font files allowed with per-file approval before download. The rockets, worlds and shaders stay; the user named the HUD and panels, the type and labels, and the colours as the generic parts.

Memorable moment: the pad at first boot, where the only instruction is a numbered call-out pointing at the rocket, and the lantern hangs on the sprue as part No. 1.

## Direction contract

THESIS: The interface is the model kit you are still building. The rocket comes off a numbered sprue, every readout is a numbered waterslide decal, every hint is an instruction-sheet call-out. It refuses the category default: frosted rounded panels floating over the scene, tracked capital labels, a cyan or orange accent on dark.

OWN-WORLD: Pale decal-sheet blue strips with navy ink; sprue-green plastic frames for containers; one hot red rationed to whatever is burning or acting now; hazard yellow and ink stripes for fuel and warnings; stencil numerals for readouts; one-ink line diagrams (1 px navy lines, circled step numbers, filled arrowheads); registration crosses; integer-scaled pixel art. No gradients, blur, glass or soft shadows; rectangles with a 1 px notch at decal corners.

STORY: At a glance the player reads where they are (a roundel decal), what the rocket reads (numbered decals), and what to do next (one call-out). Building is cutting parts off a sprue; flying is reading the decals; failing is a kind note on the instruction sheet.

FIRST VIEWPORT: The pad fills the frame. One decal strip along the bottom edge carries four numbered stencil readouts (altitude, speed, hazard-striped fuel, throttle). The lantern jar hangs in a sprue frame at bottom left as part No. 1. One call-out (circled 1, leader arrow to the rocket, the SPACE key in a box, "Light the engine") is the only instruction. A roundel decal with the world's name sits top left. Nothing floats in the centre.

FORM: Sprue and Decals (plastic model kits: sprue frames, one-ink instruction sheets, waterslide decal sheets), position 4 on the grounded list, assigned by the roll. seed:f7710502ed17900c

RAISES:
- From Pattern Envelope: one line grammar everywhere: solid is what exists now, dashed is what is predicted, a notch marks where two things must meet.
- From Agit Train: the hottest colour is rationed to what is burning or acting now; nothing decorative uses it.
- From Full-Bleed Feed: the centre of the frame belongs to the world; the interface lives on edge strips, never in floating boxes.
- From Event Display: one geometric law per view; on the map everything is drawn concentric to the world being orbited.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Unresolved

- Typeface: a bundled open-licence pixel or stencil face versus a font drawn in code. Each download needs the user's approval with file, source and size.
- Story-mode screens (instruction-sheet chapter page, dialogue on the decal strip, evidence parts list) follow docs/STORY.md once its engine lands.
