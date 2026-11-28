"""The action ids and their contexts. Pure data: no pygame, so game/content may import it.

An action is a named thing the player does. Every action belongs to exactly one
context, the place where it is checked; ids are unique across contexts, so a
sentence can name one on its own (`{key:stage}`, Stage 7.5b). A press is looked
up in one context at a time, and a context that is showing on top (a card) is
asked first, so the same key or button can mean one thing on a card and
another in flight.

    flight        the flight scene's controls (game/scenes/flight_controls.py)
    flight_card   the report card after a crash or a landing (flight_report.py)
    story_hint    a story flight's hint card after a failure (story_director.py)
    story_end     the card at the end of a story (story.py)
    workshop      the workshop (build.py, and BuilderUI through set_keys)
    menu          the lid and the story picker (menu.py)
    picker        the story picker only (menu.py)
    story         a story's talking scene (story.py)
    controls      the Controls page (Stage 7.5c)

Esc, F3 and F12 (and the pad's Options / Menu button) belong to the App and
are never actions. The keys and buttons are in defaults.py.
"""
from __future__ import annotations

# --------------------------------------------------------------------------
# The actions, by context, in the order a controls table lists them
# --------------------------------------------------------------------------
ACTIONS: dict[str, tuple[str, ...]] = {
    "flight": (
        "stage",            # light the engine on the ground, otherwise let go of a stage
        "steer_left", "steer_right",
        "throttle_up", "throttle_down",
        "full_throttle", "cut_engine",
        "sas",              # cycle the steering help
        "warp_slower", "warp_faster",
        "zoom_in", "zoom_out",
        "map",
        "escape_tower", "parachute",
        "hide_hud", "hide_hints",
        "restart",          # strike a match: back to the pad with the same rocket
        "to_workshop",
    ),
    "flight_card": ("card_carry_on", "card_again", "card_workshop"),
    "story_hint": ("story_retry", "story_skip"),
    "story_end": ("story_end_menu", "story_end_again"),
    "workshop": (
        "part_1", "part_2", "part_3", "part_4", "part_5",
        "part_6", "part_7", "part_8", "part_9", "part_10",     # the sprue's slots: keys 1-9, 0 (Shift: the second)
        "prev_part", "next_part",
        "move_pointer", "pointer_click", "remove_part",        # a pad's pointer (Stage 7.5b)
        "mirror", "rename", "next_goal", "launch",
    ),
    "menu": (
        "kit_0", "kit_1", "kit_2", "kit_3", "kit_4",
        "kit_5", "kit_6", "kit_7", "kit_8", "kit_9",           # the kit with that number (0 is LEARN TO FLY)
        "menu_up", "menu_down", "menu_choose", "menu_back",
    ),
    "picker": ("picker_restart",),
    "story": (
        "story_next",
        "choice_1", "choice_2", "choice_3", "choice_4", "choice_5",
        "choice_6", "choice_7", "choice_8", "choice_9",
        "choice_up", "choice_down",
    ),
    "controls": ("tab_prev", "tab_next"),
}

CONTEXTS: tuple[str, ...] = tuple(ACTIONS)
CONTEXT_OF: dict[str, str] = {action: context for context, acts in ACTIONS.items() for action in acts}
ALL: tuple[str, ...] = tuple(CONTEXT_OF)

# Actions read while held (Bindings.held), not as one press.
HELD: frozenset[str] = frozenset({"steer_left", "steer_right", "throttle_up", "throttle_down",
                                  "zoom_in", "zoom_out", "move_pointer"})
# "I am flying now": any of these takes over from the autopilot (flight_controls.PILOT_KEYS).
PILOT: frozenset[str] = frozenset({"steer_left", "steer_right", "throttle_up", "throttle_down",
                                   "full_throttle", "cut_engine", "stage", "sas", "parachute", "escape_tower"})
# Shown on the Controls page but never changed there: the menus, the lid's kits and the page's own tabs.
FIXED: frozenset[str] = frozenset(ACTIONS["menu"] + ACTIONS["picker"] + ACTIONS["controls"])

# The devices a table of controls is kept for. A pad that is neither family uses the Xbox table.
DEVICES: tuple[str, ...] = ("keyboard", "playstation", "xbox")
PAD_FAMILIES: tuple[str, ...] = ("playstation", "xbox")


def context_of(action: str) -> str:
    """The context an action belongs to. KeyError for an unknown action."""
    return CONTEXT_OF[action]


def table_for(device: str) -> str:
    """Which table a device reads: "keyboard", "playstation", or "xbox" (any other pad: Xbox)."""
    if device == "keyboard":
        return "keyboard"
    return "playstation" if device == "playstation" else "xbox"
