"""The Controls page's rows: which controls each tab lists, in which group, and which are fixed (no pygame use).

    page_rows("keyboard")          every row of a tab, headings included, in order (a PageRow each)
    owner(bindings, tab, context, input)    the action of a context that has an input on a tab

A tab ("keyboard", "playstation", "xbox"; actions.DEVICES) lists the actions of
its device in five groups, in the order of game/input/actions.py. The number
keys are the keyboard's (the sprue's parts, a story's choices, the lid's kits,
each shown as one fixed row: the numbers on screen are their keys); the
pointer and the part steps are a pad's. Every tab has the choice steps (Up /
Down, the D-pad). The menus' rows, the pointer's stick and the game's own keys
(Esc, F3, F12, C on the lid) are fixed. The pad tabs then have the Button
pictures row; every tab ends with Reset to defaults. Words:
strings.ACTION_LABELS and the CONTROLS_* strings.
The page itself is game/scenes/controls.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from game.content import strings
from game.input import actions

# --------------------------------------------------------------------------
# The table
# --------------------------------------------------------------------------
TABS: tuple[str, ...] = actions.DEVICES          # keyboard, playstation, xbox: a tab's number is its place + 1
# The groups, in order, and the contexts each lists (in the order of game/input/actions.py)
GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("flight", ("flight",)),
    ("cards", ("flight_card", "story_hint", "story_end")),
    ("workshop", ("workshop",)),
    ("story", ("story",)),
    ("menus", ("menu", "picker", "controls")),
)
GROUP_OF: dict[str, str] = {context: group for group, contexts in GROUPS for context in contexts}
# Numbered actions shown as one fixed row each: the numbers on screen are their keys
SPANS: dict[str, tuple[str, ...]] = {
    "part": tuple(f"part_{n}" for n in range(1, 11)),
    "choice": tuple(f"choice_{n}" for n in range(1, 10)),
    "kit": tuple(f"kit_{n}" for n in range(10)),
}
SPAN_OF: dict[str, str] = {action: span for span, acts in SPANS.items() for action in acts}
KEYBOARD_ONLY: frozenset[str] = frozenset(SPAN_OF)       # the number keys (decision 4: a pad points instead)
# What the scenes read from a pad only. Every action with a key is listed on the keyboard tab, so a swap
# (Bindings.rebind) never moves a key onto a row the player cannot see.
PAD_ONLY: frozenset[str] = frozenset({"prev_part", "next_part", "move_pointer", "pointer_click", "remove_part"})
STUCK: dict[str, str] = {"move_pointer": strings.CONTROLS_WHY_STICK}  # shown fixed: the pointer is the whole stick
# The game's own keys at the foot of the Menus group: (strings.CONTROLS_APP_LABELS id, cap). Never actions.
APP_ROWS: dict[str, tuple[tuple[str, str], ...]] = {
    "keyboard": (("esc", "Esc"), ("f3", "F3"), ("f12", "F12"), ("controls", strings.MENU_CONTROLS_KEY),
                 ("music", strings.MENU_MUSIC_KEY)),
    "pad": (("esc", "pad:start"),),
}


@dataclass(frozen=True)
class PageRow:
    """One row of a tab, as the page knows it."""

    kind: str                          # "head", "action", "pictures" or "reset"
    group: str = ""
    acts: tuple[str, ...] = ()         # the actions it shows: one, or a numbered span; () for the game's own key
    label: str = ""
    fixed: str = ""                    # why it cannot be changed; "" when it can
    cap: str = ""                      # the game's own key's cap (a row with no action behind it)

    @property
    def action(self) -> str | None:
        """The action this row changes, or None (a heading, a fixed row, the pictures or reset rows)."""
        return self.acts[0] if self.kind == "action" and len(self.acts) == 1 and not self.fixed else None


def page_rows(tab: str) -> list[PageRow]:
    """Every row of a tab, headings included, in order."""
    on_pad = tab != "keyboard"
    out: list[PageRow] = []
    for group, contexts in GROUPS:
        out.append(PageRow("head", group, label=strings.CONTROLS_GROUPS[group]))
        for context in contexts:
            for action in actions.ACTIONS[context]:
                if action in (PAD_ONLY if not on_pad else KEYBOARD_ONLY):
                    continue
                span = SPAN_OF.get(action)
                if span is not None:
                    if action == SPANS[span][0]:
                        why = strings.CONTROLS_WHY_FIXED if span == "kit" else strings.CONTROLS_WHY_NUMBERS
                        out.append(PageRow("action", group, SPANS[span], strings.ACTION_LABELS[span], why))
                    continue
                why = strings.CONTROLS_WHY_FIXED if action in actions.FIXED else STUCK.get(action, "")
                out.append(PageRow("action", group, (action,), strings.ACTION_LABELS.get(action, action), why))
        if group == "menus":
            for app_id, cap in APP_ROWS["pad" if on_pad else "keyboard"]:
                out.append(PageRow("action", group, (), strings.CONTROLS_APP_LABELS[app_id],
                                   strings.CONTROLS_WHY_APP, cap))
    if on_pad:
        out.append(PageRow("pictures", label=strings.CONTROLS_PICTURES))
    out.append(PageRow("reset", label=strings.CONTROLS_RESET))
    return out


def owner(b: Any, tab: str, context: str, inp: Any) -> str | None:
    """The action of a context that has this input on a tab, or None."""
    for action in actions.ACTIONS[context]:
        if inp in b.inputs(action, tab):
            return action
    return None


