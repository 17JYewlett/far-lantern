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
    --story NAME                                    start a story: round_before_tea, frost_morning, red_dust or
                                                    io_eruption (skips the menu)
    --preset {pad,ascent,orbit,moon,landed,map,crash}   jump straight to a flight situation
    --design NAME                                   starter design: Starter, Explorer or Hopper
    --seed N                                        solar-system seed
    --size WxH                                      window size; default 1600x900, or smaller to fit the screen
                                                    (game/window_size.py). A scripted run is never fitted:
                                                    1600x900 unless --size says otherwise
    --frames N                                      run N fixed 1/60 s frames, then exit
    --screenshot PATH                               save a PNG of the last frame (use with --frames)
    --hidden                                        do not show the window (also silences audio)
    --no-audio                                      no sound
    --fresh                                         ignore the save files and write none

Save files are in saves/ in the project folder (last_design.json, progress.json, controls.json); delete the
folder to start over. A packaged build keeps them, its F12 pictures and its crash notes in the player's
application data folder instead (game/paths.py). A run with --frames or --hidden never reads or writes them.

If the game stops on an error in a run someone is watching, a box says so. A packaged build first writes a
note (the error, the computer, the flags, the scene) to crash_<time>.txt beside the saves; a run from source
prints it in the terminal instead and writes nothing. A scripted run lets the error through, so a tool
fails with its traceback.

Controls are listed in game/scenes/README.md and shown in the game.
"""
from __future__ import annotations

import argparse
import os
import platform
import sys
import time
import traceback
from typing import Any

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")     # keep the command line output to our own lines

_FAULT_LOG: Any = None      # the open faulthandler file of a packaged build (kept open for the whole run)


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

    w, h = config.WINDOW_SIZE
    p = argparse.ArgumentParser(description="Far Lantern: a cozy rocket sandbox.")
    p.add_argument("--scene", choices=app.SCENE_NAMES, default=None,
                   help="which screen to open (default: the menu; --preset and --story skip it)")
    p.add_argument("--story", choices=story_ids(), default=None, metavar="NAME",
                   help=f"start a story at once: {', '.join(story_ids())}")
    p.add_argument("--preset", choices=app.PRESET_NAMES, default=None, help="jump straight to a flight situation")
    p.add_argument("--design", metavar="NAME", default=None, help="starter design to load (Starter, Explorer, Hopper)")
    p.add_argument("--seed", type=int, default=None, metavar="N", help=f"solar-system seed (default {config.DEFAULT_SEED})")
    p.add_argument("--size", type=parse_size, default=None, metavar="WxH",
                   help=f"window size (default {w}x{h}, or smaller to fit the screen)")
    p.add_argument("--frames", type=int, default=0, metavar="N", help="run N fixed-step frames, then exit")
    p.add_argument("--screenshot", metavar="PATH", default=None, help="save a PNG of the last frame (needs --frames)")
    p.add_argument("--hidden", action="store_true", help="do not show the window")
    p.add_argument("--no-audio", action="store_true", help="no sound")
    p.add_argument("--fresh", action="store_true", help="ignore the save files and write none (play as a first-timer)")
    return p


def _start_fault_log() -> None:
    """A packaged build: if the interpreter itself falls over (a crash below Python), faulthandler writes where
    it was to faulthandler.log beside the saves. Never raises."""
    global _FAULT_LOG
    from game import paths

    if not paths.is_frozen() or _FAULT_LOG is not None:
        return
    try:
        import faulthandler

        path = paths.fault_log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        _FAULT_LOG = open(path, "a", encoding="utf-8")       # kept open: faulthandler writes to its descriptor
        faulthandler.enable(_FAULT_LOG)
    except Exception:  # noqa: BLE001 - a missing log must never stop the game
        _FAULT_LOG = None


def crash_note(err: BaseException, args: argparse.Namespace) -> str:
    """The text of a crash note: when, the error with its traceback (and the scene, App.run's note), the
    computer and the flags."""
    lines = [
        f"Far Lantern stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}.",
        "",
        "".join(traceback.format_exception(err)).rstrip(),
        "",
        f"Computer: {platform.platform()}",
        f"Python: {sys.version.split()[0]} ({sys.executable})",
        f"Flags: {' '.join(sys.argv[1:]) or '(none)'}",
        f"Options: {vars(args)}",
    ]
    return "\n".join(lines) + "\n"


def report_crash(err: BaseException, args: argparse.Namespace, no_gl: bool = False) -> int:
    """A run someone was watching stopped on an error: write the note (a packaged build) or print it (from
    source), then say so in a box. Returns the exit code, 1."""
    from game import paths
    from game.content import strings

    note = crash_note(err, args)
    saved = None
    if paths.is_frozen():
        try:
            path = paths.crash_note_path(time.strftime("%Y%m%d_%H%M%S"))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(note, encoding="utf-8")
            saved = path
        except Exception:  # noqa: BLE001 - the box still shows
            saved = None
    else:
        print(note, file=sys.stderr)
    body = strings.CRASH_NO_GL if no_gl else strings.CRASH_BODY
    if saved is not None:
        body += "\n\n" + strings.CRASH_NOTE_SAVED.format(path=saved)
    elif not paths.is_frozen():
        body += "\n\n" + strings.CRASH_NOTE_TERMINAL
    try:
        import pygame

        pygame.display.message_box(strings.CRASH_TITLE, body, message_type="error")
    except Exception:  # noqa: BLE001 - no box: the note (or the terminal) still has it
        pass
    return 1


def main(argv: list[str] | None = None) -> int:
    """Parse the flags, run the game, return the process exit code."""
    from game import app, config

    parser = build_parser()
    args = parser.parse_args(argv)
    if args.screenshot and args.frames <= 0:
        parser.error("--screenshot needs --frames N (how many frames to run before the picture is taken)")
    if args.hidden and args.frames <= 0:
        parser.error("--hidden needs --frames N (a hidden window could never be closed)")
    if args.story and (args.scene or args.preset):
        parser.error("--story starts a story; it cannot be combined with --scene or --preset")
    if args.scene == "story_flight":
        parser.error("a story flight needs the run's StoryState: start a story with --story NAME")
    if args.design is not None:
        from game.scenes.flight import pick_design      # the one place that knows the starter names
        try:
            pick_design(args.design)
        except ValueError as err:
            parser.error(str(err))
    scripted = args.hidden or args.frames > 0
    options = app.AppOptions(
        size=args.size or config.WINDOW_SIZE, scene=args.scene, preset=args.preset, design=args.design,
        seed=args.seed, frames=max(0, args.frames), screenshot=args.screenshot, hidden=args.hidden,
        audio=not args.no_audio, fresh=args.fresh, story=args.story,
        fit_window=args.size is None and not scripted,
    )
    _start_fault_log()
    try:
        return app.run(options)
    except Exception as err:            # noqa: BLE001 - every bad flag was turned away above, so this is a crash
        if scripted:
            raise                       # a tool or a test: fail with the traceback
        return report_crash(err, args, no_gl=isinstance(err, app.NoOpenGL))


if __name__ == "__main__":
    sys.exit(main())
