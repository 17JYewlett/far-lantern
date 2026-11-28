# Far Lantern (working title)

The project's instructions for every coding agent are in `AGENTS.md`. Claude
Code loads them through the import below; edit the rules there, never here,
so the two cannot drift.

@AGENTS.md

## Notes for Claude Code only

- **Scratch.** Use the session's scratchpad directory (named in the system
  prompt) as the scratch folder `AGENTS.md` asks for: every `--out`, every
  scripted save folder, every screenshot.
- **Looking at screenshots.** The Read tool shows a PNG as an image. Render
  hidden (AGENTS.md section 6), then Read the file; for many frames, Read
  the contact sheet (`sheet.png`) first.
- **Subagents.** Give each subagent its own files and its own scratch
  subfolder (AGENTS.md section 8), and ask it to report every file it
  changed and every request for another owner.
- **Interface design.** The interface work was run with the `impeccable`
  skill. Its records are in `.impeccable/`: the direction contract is
  `.impeccable/surfaces/game-ui.md`, and `PRODUCT.md` holds the product
  facts it reads. Use that skill for interface critique and polish when it
  is available.
