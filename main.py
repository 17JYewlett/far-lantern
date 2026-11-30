"""Far Lantern: entry point.

    .venv/bin/python main.py                                   play: the menu (FREE FLIGHT: the first time onto the
                                                               pad, ready to go; after that the workshop with your
                                                               last rocket. STORY: four short stories, the
                                                               tutorial among them)
    .venv/bin/python main.py --fresh                           play as if for the first time; saves are left alone
    .venv/bin/python main.py --story red_dust                  start a story at once (frost_morning, red_dust,
                                                               io_eruption or round_before_tea)
    .venv/bin/python main.py --scene build                     open the workshop
    .venv/bin/python main.py --preset orbit                    jump straight to a flight situation
    .venv/bin/python main.py --preset ascent --hidden --frames 300 --screenshot /tmp/shot.png
                                                               run 300 frames unseen, save a PNG, exit

Flags (all optional):

    --scene {flight,build,menu,stories,...}         which screen to open (default: the menu)
    --story NAME                                    start a story: round_before_tea, frost_morning or red_dust (skips the menu)
    --preset {pad,ascent,orbit,moon,landed,map,crash}   jump straight to a flight situation
    --design NAME                                   starter design: Starter, Explorer or Hopper
    --seed N                                        solar-system seed
    --size WxH                                      window size, default 1280x720
    --frames N                                      run N fixed 1/60 s frames, then exit
    --screenshot PATH                               save a PNG of the last frame (use with --frames)
    --hidden                                        do not show the window (also silences audio)
    --no-audio                                      no sound
    --fresh                                         ignore the save files and write none

Save files are in saves/ (last_design.json, progress.json); delete the folder to start over.
A run with --frames or --hidden never reads or writes them.

Controls are listed in game/scenes/README.md and shown in the game.
"""
from __future__ import annotations

import argparse
import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")     # keep the command line output to our own lines


def parse_size(text: str) -> tuple[int, int]:
    """'1280x720' -> (1280, 720)."""
    try:
        w, h = text.lower().replace(",", "x").split("x")
        size = (int(w), int(h))
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected WIDTHxHEIGHT, for example 1280x720, got {text!r}") from None
    if size[0] < 320 or size[1] < 200:
        raise argparse.ArgumentTypeError("the window must be at least 320x200")
    return size


def story_ids() -> tuple[str, ...]:
    """The stories `--story` accepts (none when config.STORY_MODE is off)."""
    from game import config
    from game.content.story import stories

    return stories.STORY_ORDER if getattr(config, "STORY_MODE", True) else ()


def build_parser() -> argparse.ArgumentParser:
    """The command-line flags (docs/ARCHITECTURE.md section 4.6, plus --size and --seed)."""
    from game import app, config

    p = argparse.ArgumentParser(description="Far Lantern: a cozy rocket sandbox.")
    p.add_argument("--scene", choices=app.SCENE_NAMES, default=None,
                   help="which screen to open (default: the menu; --preset and --story skip it)")
    p.add_argument("--story", choices=story_ids(), default=None, metavar="NAME",
                   help=f"start a story at once: {', '.join(story_ids())}")
    p.add_argument("--preset", choices=app.PRESET_NAMES, default=None, help="jump straight to a flight situation")
    p.add_argument("--design", metavar="NAME", default=None, help="starter design to load (Starter, Explorer, Hopper)")
    p.add_argument("--seed", type=int, default=None, metavar="N", help=f"solar-system seed (default {config.DEFAULT_SEED})")
    p.add_argument("--size", type=parse_size, default=config.WINDOW_SIZE, metavar="WxH", help="window size")
    p.add_argument("--frames", type=int, default=0, metavar="N", help="run N fixed-step frames, then exit")
    p.add_argument("--screenshot", metavar="PATH", default=None, help="save a PNG of the last frame (needs --frames)")
    p.add_argument("--hidden", action="store_true", help="do not show the window")
    p.add_argument("--no-audio", action="store_true", help="no sound")
    p.add_argument("--fresh", action="store_true", help="ignore the save files and write none (play as a first-timer)")
    return p


def main(argv: list[str] | None = None) -> int:
    """Parse the flags, run the game, return the process exit code."""
    from game import app

    parser = build_parser()
    args = parser.parse_args(argv)
    if args.screenshot and args.frames <= 0:
        parser.error("--screenshot needs --frames N (how many frames to run before the picture is taken)")
    if args.hidden and args.frames <= 0:
        parser.error("--hidden needs --frames N (a hidden window could never be closed)")
    if args.story and (args.scene or args.preset):
        parser.error("--story starts a story; it cannot be combined with --scene or --preset")
    options = app.AppOptions(
        size=args.size, scene=args.scene, preset=args.preset, design=args.design, seed=args.seed,
        frames=max(0, args.frames), screenshot=args.screenshot, hidden=args.hidden, audio=not args.no_audio,
        fresh=args.fresh, story=args.story,
    )
    try:
        return app.run(options)
    except ValueError as err:           # for example an unknown --design name
        parser.error(str(err))
        return 2


if __name__ == "__main__":
    sys.exit(main())
