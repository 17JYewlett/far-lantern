"""Print the controls tables from game/input: every action with its keys and its PlayStation and Xbox buttons.

    .venv/bin/python tools/controls_table.py              plain text, one table per context
    .venv/bin/python tools/controls_table.py --markdown   Markdown tables, to paste into README.md's "Controls"

The tables are read from the default `Bindings` (game/input/defaults.py), in
the order of game/input/actions.py, so they say what the code does. The words
in the "Does" column are this tool's own, written for the README (the game's
own words for the Controls page are in game/content/strings.py). The App's keys
(Esc, F3, F12) come first; they are not actions. Mouse input is not listed.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.input import actions  # noqa: E402
from game.input.bindings import Bindings, key_name  # noqa: E402

TITLES = {
    "flight": "Flying",
    "flight_card": "The flight card (asked first while it is up)",
    "story_hint": "A story flight's hint card (asked first while it is up)",
    "story_end": "The story card",
    "workshop": "The workshop",
    "menu": "The menu and the story picker",
    "picker": "The story picker",
    "story": "Story scenes",
    "controls": "The Controls page",
}
DOES = {
    "stage": "On the ground with the engine idle: light the engine. Otherwise: let go of a stage",
    "steer_left": "Steer left (the nose turns to the left)",
    "steer_right": "Steer right",
    "throttle_up": "Throttle up (hold; slow near zero)",
    "throttle_down": "Throttle down (hold)",
    "full_throttle": "Full throttle",
    "cut_engine": "Engine off",
    "sas": "Cycle the steering help: hold, prograde, retrograde, up, off",
    "warp_slower": "Slower time",
    "warp_faster": "Faster time (a refusal says why)",
    "zoom_in": "Zoom in (also the mouse wheel)",
    "zoom_out": "Zoom out",
    "map": "Map view on and off",
    "escape_tower": "Fire the escape tower",
    "parachute": "Parachute: opens now if falling through air, otherwise opens itself on the way down",
    "hide_hud": "Hide or show the HUD",
    "hide_hints": "Hide or show the key strip",
    "restart": "Strike a match: back to the pad with the same rocket (in a story: this flight again)",
    "to_workshop": "Back to the workshop with the rocket that was launched (nothing in a story)",
    "card_carry_on": "After a landing, or adrift: put the card away and carry on",
    "card_again": "Fly the same rocket again",
    "card_workshop": "Back to the workshop",
    "story_retry": "Try the flight again",
    "story_skip": "Go on without it (a skippable flight), or let the crew fly it (Warm Ground's climb, after two misses)",
    "story_end_menu": "Back to the story picker",
    "story_end_again": "Play the story again from the top",
    "part": "Pick a part on the first sprue (Shift with the number row: the second sprue)",
    "prev_part": "The previous part on the sprue",
    "next_part": "The next part on the sprue",
    "move_pointer": "Move the pointer",
    "pointer_click": "Click: pick a part, place it, press a button",
    "remove_part": "Remove the part under the pointer, or put the held part away",
    "mirror": "Mirror symmetry on and off",
    "rename": "Roll a new name",
    "next_goal": "The next free-flight goal to be timed against",
    "launch": "LAUNCH, if the design can fly; otherwise the reason shakes",
    "kit": "Pick the kit with that number (0: LEARN TO FLY, 1: FREE FLIGHT, 2: STORY; on the picker, a story)",
    "menu_up": "Move the selection up",
    "menu_down": "Move the selection down",
    "menu_choose": "Do the selected item",
    "menu_back": "On the picker: back to the lid",
    "picker_restart": "When a run is paused: start that story over",
    "story_next": "Show the whole line, then go on",
    "choice": "Pick a choice",
    "choice_up": "Highlight the choice above",
    "choice_down": "Highlight the choice below",
    "tab_prev": "The tab to the left",
    "tab_next": "The tab to the right",
}
# numbered actions shown as one row: prefix -> the row's id in DOES
GROUPS = {"part_": "part", "kit_": "kit", "choice_": "choice"}
PAD_NAMES = {
    "playstation": {"south": "Cross", "east": "Circle", "west": "Square", "north": "Triangle", "back": "Create",
                    "start": "Options", "guide": "PS", "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2",
                    "l3": "L3", "r3": "R3"},
    "xbox": {"south": "A", "east": "B", "west": "X", "north": "Y", "back": "View", "start": "Menu",
             "guide": "Xbox", "l1": "LB", "r1": "RB", "l2": "LT", "r2": "RT", "l3": "LS", "r3": "RS"},
}
STICK_NAMES = {"lstick": "left stick", "rstick": "right stick", "dpad": "D-pad"}
APP_ROWS = [  # (keys, PlayStation, Xbox, does): the App's own, not actions (game/app.py)
    ("`Esc`", "Options", "Menu", "A scene uses it first (a held part, a card, the picker, the Controls page). "
                                 "In a flight: pause, and Esc again for the menu (a story run is saved and the "
                                 "picker opens). In the workshop (and a flight with the pause off, or a scripted "
                                 "run's): twice within 2.5 s for the menu. In a story's talking scene: save and go "
                                 "to the picker. On the menu: twice within 2.5 s to quit (its Quit row quits at "
                                 "once)"),
    ("`F3`", "", "", "Frame times"),
    ("`F12`", "", "", "Save a PNG into the project's captures/"),
]
NOT_SET = "not set"


def pad_name(inp: str, family: str) -> str:
    """A pad input as the README names it: "Cross", "RT", "left stick up", "D-pad left"."""
    if inp in PAD_NAMES[family]:
        return PAD_NAMES[family][inp]
    where, _, way = inp.partition("_")
    base = STICK_NAMES.get(where, where)
    text = f"{base} {way}".strip() if way else base
    return text[0].upper() + text[1:]


def runs(caps: list[str]) -> str:
    """Caps with runs of digits shortened: "`1`-`9`, `0`"."""
    out, start = [], 0
    for i in range(1, len(caps) + 1):
        if i == len(caps) or not (caps[i].isdigit() and caps[i - 1].isdigit() and int(caps[i]) == int(caps[i - 1]) + 1):
            first, last = caps[start], caps[i - 1]
            out.append(f"`{first}`" if first == last else f"`{first}`-`{last}`")
            start = i
    return ", ".join(out)


def rows(b: Bindings, context: str) -> list[tuple[str, str, str, str]]:
    """(keyboard, PlayStation, Xbox, does) for each action of a context; numbered actions as one row."""
    out, done = [], set()
    for action in actions.ACTIONS[context]:
        prefix = next((p for p in GROUPS if action.startswith(p) and action[len(p):].isdigit()), None)
        if prefix is not None:
            if prefix in done:
                continue
            done.add(prefix)
            group = [a for a in actions.ACTIONS[context] if a.startswith(prefix) and a[len(prefix):].isdigit()]
            caps = [b.cap(a) for a in group]
            keyboard = runs(caps) if all(caps) else NOT_SET
            if all(len(b.keys(a)) > 1 for a in group):
                keyboard += " (number row or keypad)"
            out.append((keyboard, NOT_SET, NOT_SET, DOES[GROUPS[prefix]]))
            continue
        keyboard = ", ".join(f"`{key_name(k)}`" for k in b.keys(action)) or NOT_SET
        ps = ", ".join(pad_name(i, "playstation") for i in b.inputs(action, "playstation")) or NOT_SET
        xbox = ", ".join(pad_name(i, "xbox") for i in b.inputs(action, "xbox")) or NOT_SET
        out.append((keyboard, ps, xbox, DOES.get(action, action)))
    return out


def markdown(b: Bindings) -> str:
    parts = ["### Everywhere (the App)", "", "| Keyboard | PlayStation | Xbox | Does |", "|---|---|---|---|"]
    parts += [f"| {k} | {p or '-'} | {x or '-'} | {d} |" for k, p, x, d in APP_ROWS]
    for context in actions.CONTEXTS:
        parts += ["", f"### {TITLES.get(context, context)}", "",
                  "| Keyboard | PlayStation | Xbox | Does |", "|---|---|---|---|"]
        parts += [f"| {k} | {p} | {x} | {d} |" for k, p, x, d in rows(b, context)]
    return "\n".join(parts)


def plain(b: Bindings) -> str:
    parts = []
    for context in ("app",) + actions.CONTEXTS:
        table = ([(k.replace("`", ""), p or "-", x or "-", d) for k, p, x, d in APP_ROWS] if context == "app"
                 else [(k.replace("`", ""), p, x, d) for k, p, x, d in rows(b, context)])
        title = "Everywhere (the App)" if context == "app" else TITLES.get(context, context)
        head = ("Keyboard", "PlayStation", "Xbox", "Does")
        widths = [max(len(r[i]) for r in table + [head]) for i in range(3)]
        parts += ["", title, "-" * len(title)]
        for r in [head] + table:
            parts.append("  ".join(r[i].ljust(widths[i]) for i in range(3)) + "  " + r[3])
    return "\n".join(parts).lstrip("\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--markdown", action="store_true", help="Markdown tables for README.md")
    args = ap.parse_args(argv)
    b = Bindings()
    print(markdown(b) if args.markdown else plain(b))
    return 0


if __name__ == "__main__":
    sys.exit(main())
