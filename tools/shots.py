"""Screenshot every preset (and the workshop, the menu and the story picker) in a hidden window and build a contact sheet.

This is how the game checks its own looks: no human, no visible window.

    .venv/bin/python tools/shots.py                    all presets + the workshop + the menu -> <out>/<name>.png + sheet.png
    .venv/bin/python tools/shots.py --only pad,orbit   just these ("build" is the workshop, "menu" the title,
                                                       "stories" the story picker)
    .venv/bin/python tools/shots.py --frames 600       override the frame count for every preset
    .venv/bin/python tools/shots.py --out DIR --size 1280x720 --design Explorer --prefix r2_

Each preset is run through the real command line (`main.py --preset NAME
--hidden --frames N --screenshot PATH --no-audio`) in its own process, so this
also proves the entry point works. The timing line main.py prints (average CPU
milliseconds for update and draw) is collected into a table at the end.

Output folder: --out, else $FAR_LANTERN_SHOTS_OUT, else
<system temp>/far_lantern/build/shots.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Frames to run before the picture is taken: enough for each scene to settle.
# The ascent needs several hundred so the rocket is well into its climb.
FRAMES = {
    "pad": 150,
    "ascent": 420,
    "orbit": 240,
    "moon": 240,
    "landed": 100,
    "map": 240,
    "crash": 480,             # the card's key hints finish fading in at about 450
}
WORKSHOP = "build"            # not a preset: the workshop scene, shot with `--scene build`
WORKSHOP_FRAMES = 90          # long enough for its camera to settle onto the grid
SCENE_SHOTS = {               # other scenes shot with `--scene NAME`: name -> frames
    WORKSHOP: WORKSHOP_FRAMES,
    "menu": 20,               # the title: the lid of a model-kit box
    "stories": 20,            # the menu opened on the story picker
}
TIMING = re.compile(r"update\s+([\d.]+) ms\s+draw\s+([\d.]+) ms\s+cpu total\s+([\d.]+) ms\s+worst\s+([\d.]+) ms"
                    r"\s+gpu finish \+ flip\s+([\d.]+) ms")


def default_out() -> Path:
    """Where the pictures go when --out is not given."""
    env = os.environ.get("FAR_LANTERN_SHOTS_OUT")
    return Path(env) if env else Path(tempfile.gettempdir()) / "far_lantern" / "build" / "shots"


def run_preset(name: str, out: Path, frames: int, size: str, design: str | None, prefix: str) -> dict:
    """Run one preset. Returns {name, path, ok, timing (update, draw, total, worst, present) or None, log}."""
    path = out / f"{prefix}{name}.png"
    which = ["--scene", name] if name in SCENE_SHOTS else ["--preset", name]
    cmd = [sys.executable, str(ROOT / "main.py"), *which, "--hidden", "--no-audio",
           "--frames", str(frames), "--screenshot", str(path), "--size", size]
    if design:
        cmd += ["--design", design]
    env = dict(os.environ, SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1")
    proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=600)
    log = (proc.stdout + proc.stderr).strip()
    match = TIMING.search(log)
    timing = tuple(float(g) for g in match.groups()) if match else None
    return {"name": name, "path": path, "ok": proc.returncode == 0 and path.exists(), "timing": timing,
            "log": log, "frames": frames}


def contact_sheet(results: list[dict], path: Path, columns: int = 3, cell_width: int = 640) -> Path | None:
    """Tile the screenshots into one picture with a caption under each."""
    import pygame

    from game import theme
    from game.ui import fonts

    shots = [r for r in results if r["ok"]]
    if not shots:
        return None
    face = fonts.face("ui", 17, "medium")
    images = [pygame.image.load(str(r["path"])) for r in shots]
    w0, h0 = images[0].get_size()
    cell_h = int(round(cell_width * h0 / w0))
    caption_h = 30
    rows = (len(images) + columns - 1) // columns
    sheet = pygame.Surface((columns * cell_width, rows * (cell_h + caption_h)))
    sheet.fill(theme.ACTIVE.space)
    for i, (r, img) in enumerate(zip(shots, images)):
        x = (i % columns) * cell_width
        y = (i // columns) * (cell_h + caption_h)
        sheet.blit(pygame.transform.smoothscale(img, (cell_width, cell_h)), (x, y))
        text = f"{r['name']}   {r['frames']} frames"
        if r["timing"]:
            text += f"   cpu {r['timing'][2]:.2f} ms"
        sheet.blit(face.text(text, theme.ACTIVE.ui_text), (x + 10, y + cell_h + 5))
    pygame.image.save(sheet, str(path))
    return path


def main() -> int:
    """Run the presets, print the timing table, build the contact sheet. Exit code 1 if any preset failed."""
    from game import config
    from game.scenes.presets import PRESET_NAMES

    default_size = f"{config.WINDOW_SIZE[0]}x{config.WINDOW_SIZE[1]}"
    p = argparse.ArgumentParser(description="Screenshot every preset and the workshop in a hidden window.")
    p.add_argument("--out", default=None, help="output folder")
    p.add_argument("--only", default=None, help="comma-separated preset names")
    p.add_argument("--frames", type=int, default=None, help="frames to run for every preset")
    p.add_argument("--size", default=default_size)
    p.add_argument("--design", default=None, help="starter design for every preset")
    p.add_argument("--prefix", default="", help="file-name prefix, for keeping several rounds side by side")
    p.add_argument("--no-sheet", action="store_true", help="skip the contact sheet")
    args = p.parse_args()

    out = Path(args.out) if args.out else default_out()
    out.mkdir(parents=True, exist_ok=True)
    everything = [*SCENE_SHOTS, *PRESET_NAMES]
    names = [n.strip() for n in args.only.split(",")] if args.only else everything
    unknown = [n for n in names if n not in everything]
    if unknown:
        p.error(f"unknown name(s) {unknown}; choose from {', '.join(everything)}")

    results = []
    for name in names:
        frames = args.frames or SCENE_SHOTS.get(name) or FRAMES.get(name, 240)
        r = run_preset(name, out, frames, args.size, args.design, args.prefix)
        results.append(r)
        status = "ok  " if r["ok"] else "FAIL"
        if r["timing"]:
            u, d, total, worst, present = r["timing"]
            print(f"{status} {name:<7} {frames:>4} frames  update {u:5.2f}  draw {d:5.2f}  cpu {total:5.2f} ms"
                  f"  worst {worst:6.2f}  gpu+flip {present:5.2f}  {r['path']}")
        else:
            print(f"{status} {name:<7} {frames:>4} frames  {r['path']}")
        if not r["ok"]:
            print(r["log"])

    if not args.no_sheet:
        sheet = contact_sheet(results, out / f"{args.prefix}sheet.png")
        if sheet:
            print(f"contact sheet: {sheet}")
    timed = [r["timing"][2] for r in results if r["timing"]]
    if timed:
        print(f"average CPU per frame across presets: {sum(timed) / len(timed):.2f} ms (target: under 8 ms)")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
