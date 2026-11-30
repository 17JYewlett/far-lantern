"""Check the story scripts, for writers: parse and lint every .story file, print what is wrong.

    .venv/bin/python tools/story_lint.py                      # every script in game/content/story/scripts/
    .venv/bin/python tools/story_lint.py path/to/red_dust.story    # just these (the file name is the story id)

Prints one "file:line: message" per problem and exits 1 if there are any,
otherwise prints a one-line all-clear and exits 0. What is checked is listed at
the top of game/content/story/lint.py. Line lengths are measured with the
keyboard's words and each pad's (PlayStation, Xbox) default buttons
(game/input/defaults.py), so a pad's longer words ("D-pad down", "R on the
keyboard") are counted too.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")    # the pad defaults import pygame
from game.content import key_words  # noqa: E402
from game.content.story import lint, stories  # noqa: E402
from game.input import defaults  # noqa: E402

PADS = ("playstation", "xbox")                 # the pad families whose words a line is measured with too


def _pad_cap(action: str, device: str) -> str:
    """An action's default cap on a device, as Bindings.cap names it: "pad:<input>" on a pad, the key's cap
    on the keyboard, "" when it has none there."""
    if device == "keyboard":
        return key_words.DEFAULT_CAPS.get(action, "")
    inputs = defaults.PAD.get(action, ())
    return "pad:" + inputs[0] if inputs else ""


def pad_words() -> list[key_words.Word]:
    """Each pad's word function, from the default bindings."""
    return [key_words.words(device, _pad_cap) for device in PADS]

SCRIPTS = ROOT / "game" / "content" / "story" / "scripts"


def _shown(path: Path) -> Path:
    """The path as the writer would type it: relative to the current folder when it can be."""
    try:
        return path.resolve().relative_to(Path.cwd())
    except ValueError:
        return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Check the story scripts.")
    ap.add_argument("paths", nargs="*", help=".story files (default: every script in game/content/story/scripts/)")
    args = ap.parse_args(argv)
    lint.say_with(*pad_words())
    problems: list[str] = []
    if args.paths:
        paths = [Path(p) for p in args.paths]
    else:
        paths = sorted(SCRIPTS.glob("*.story"))
        for story_id in stories.STORY_ORDER:
            if not (SCRIPTS / f"{story_id}.story").exists():
                problems.append(f"{_shown(SCRIPTS / (story_id + '.story'))}: missing: every story needs a script")
    for path in paths:
        shown = _shown(path)
        if not path.is_file():
            problems.append(f"{shown}: no such file")
            continue
        problems.extend(str(p) for p in lint.check_file(shown))
    for line in problems:
        print(line)
    if problems:
        print(f"story lint: {len(problems)} problem{'s' if len(problems) != 1 else ''} in {len(paths)} script(s)")
        return 1
    print(f"story lint: {len(paths)} script(s), no problems")
    return 0


if __name__ == "__main__":
    sys.exit(main())
