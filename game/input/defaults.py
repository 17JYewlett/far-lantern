"""The default controls: every action's keys and pad buttons, as they were in the code before Stage 7.5.

    KEYBOARD[action]     the keys, as pygame key codes. The first key is the one on the action's key cap.
    PAD[action]          the pad inputs, by SDL's position names (below). PlayStation and Xbox both start
                         from this table and are kept (and saved) separately after that.
    RESERVED_KEYS, RESERVED_PAD    the App's own inputs: never an action's, refused by a rebind
    CAP_ACTIONS[context][cap]      which action(s) each default key cap the player reads stands for
    APP_CAPS                       the caps that name the App's keys (Esc, F3, F12): no action

Pad input names. SDL names the face buttons by position: "south" is Cross on
PlayStation and A on Xbox, "east" Circle / B, "west" Square / X, "north"
Triangle / Y. "back" is Create / View and "start" is Options / Menu (the App's
Esc), "guide" the Home button (left alone: the system may own it). "l1" / "r1"
are the shoulder buttons (LB / RB), "l3" / "r3" the sticks pressed in (LS / RS).
"l2" / "r2" are the triggers (LT / RT), which are axes: held, they give how hard
they are pulled; as one press they count once pulled past tuning.LAUNCH_TRIGGER.
"lstick_left" and the like are a stick pushed one way; "lstick" / "rstick" are
the whole stick (the workshop's pointer). A button picture's id is the input
name after "pad:" ("pad:south", "pad:r2", "pad:lstick").

The keyboard rows were read from the code they replace: flight_controls.py's
tuples, flight_report.DISMISS_KEYS, story_director.RETRY_KEYS / SKIP_KEYS,
StoryScene._key, MenuScene._key (and DIGITS, RESTART_KEY), BuilderUI._key and
BuildScene's Tab. The pad rows are the layout table in docs/IMPLEMENTATION_PLAN.md
(Stage 7.5); nothing reads them before Stage 7.5b.
"""
from __future__ import annotations

import pygame

# --------------------------------------------------------------------------
# Keyboard
# --------------------------------------------------------------------------
_ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)


def _digit(n: int) -> tuple[int, int]:
    """The number-row key and the keypad key for a digit."""
    return (getattr(pygame, f"K_{n}"), getattr(pygame, f"K_KP{n}"))


KEYBOARD: dict[str, tuple[int, ...]] = {
    # flight (held keys first in flight_controls.py; here in the order of actions.ACTIONS)
    "stage": (pygame.K_SPACE,),
    "steer_left": (pygame.K_a, pygame.K_LEFT),
    "steer_right": (pygame.K_d, pygame.K_RIGHT),
    "throttle_up": (pygame.K_w, pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_UP),   # the arrows last: caps stay W, S
    "throttle_down": (pygame.K_s, pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_DOWN),
    "full_throttle": (pygame.K_z,),
    "cut_engine": (pygame.K_x,),
    "sas": (pygame.K_t,),
    "warp_slower": (pygame.K_COMMA,),
    "warp_faster": (pygame.K_PERIOD,),
    "zoom_in": (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS),
    "zoom_out": (pygame.K_MINUS, pygame.K_KP_MINUS),
    "map": (pygame.K_m,),
    "escape_tower": (pygame.K_e,),
    "parachute": (pygame.K_c,),
    "hide_hud": (pygame.K_h,),
    "hide_hints": (pygame.K_k, pygame.K_F1),     # K first: a Mac's F1 dims the screen unless Fn is held
    "restart": (pygame.K_r,),
    "to_workshop": (pygame.K_b,),
    # the flight card: R and B are the flight's own keys, so they also work in the slow motion before it
    "card_carry_on": (pygame.K_SPACE,) + _ENTER,
    "card_again": (pygame.K_r,),
    "card_workshop": (pygame.K_b,),
    # a story flight's hint card
    "story_retry": (pygame.K_r, pygame.K_SPACE) + _ENTER,
    "story_skip": (pygame.K_g,),
    # the story's end card
    "story_end_menu": _ENTER + (pygame.K_SPACE,),
    "story_end_again": (pygame.K_r,),
    # the workshop
    **{f"part_{n}": _digit(n) for n in range(1, 10)},
    "part_10": _digit(0),
    "prev_part": (),
    "next_part": (),
    "move_pointer": (),
    "pointer_click": (),
    "remove_part": (),
    "mirror": (pygame.K_m,),
    "rename": (pygame.K_TAB,),
    "next_goal": (pygame.K_g,),
    "launch": _ENTER,
    # the menu and the picker
    **{f"kit_{n}": _digit(n) for n in range(10)},
    "menu_up": (pygame.K_UP, pygame.K_w, pygame.K_LEFT),
    "menu_down": (pygame.K_DOWN, pygame.K_s, pygame.K_RIGHT, pygame.K_TAB),
    "menu_choose": _ENTER + (pygame.K_SPACE,),
    "menu_back": (pygame.K_BACKSPACE,),            # on the picker only (Esc does it too: the App's)
    "picker_restart": (pygame.K_r,),
    # a story's talking scene
    "story_next": (pygame.K_SPACE,) + _ENTER,
    **{f"choice_{n}": _digit(n) for n in range(1, 10)},
    "choice_up": (pygame.K_UP,),                  # then Space or Enter picks the highlighted choice
    "choice_down": (pygame.K_DOWN,),
    # the Controls page (Stage 7.5c): its rows move with the menu's keys
    "tab_prev": (pygame.K_LEFT,),
    "tab_next": (pygame.K_RIGHT,),
}

# --------------------------------------------------------------------------
# Pads (both families start from this table)
# --------------------------------------------------------------------------
PAD_BUTTONS: tuple[str, ...] = ("south", "east", "west", "north", "back", "start", "guide", "l1", "r1",
                                "l3", "r3", "dpad_up", "dpad_down", "dpad_left", "dpad_right")
PAD_TRIGGERS: tuple[str, ...] = ("l2", "r2")
PAD_STICKS: tuple[str, ...] = ("lstick_left", "lstick_right", "lstick_up", "lstick_down",
                               "rstick_left", "rstick_right", "rstick_up", "rstick_down", "lstick", "rstick")
PAD_INPUTS: tuple[str, ...] = PAD_BUTTONS + PAD_TRIGGERS + PAD_STICKS

PAD: dict[str, tuple[str, ...]] = {
    "stage": ("south",),
    "steer_left": ("lstick_left", "dpad_left"),
    "steer_right": ("lstick_right", "dpad_right"),
    "throttle_up": ("r2",),
    "throttle_down": ("l2",),
    "full_throttle": ("north",),
    "cut_engine": ("east",),
    "sas": ("west",),
    "warp_slower": ("l1",),
    "warp_faster": ("r1",),
    "zoom_in": ("rstick_up",),
    "zoom_out": ("rstick_down",),
    "map": ("back",),
    "escape_tower": ("dpad_up",),
    "parachute": ("dpad_down",),
    "hide_hud": (),                                # not set: R3 is the zoom stick's click, too easy to press by
                                                   # accident mid-flight; the Controls page can bind it
    "hide_hints": ("l3",),
    "restart": (),                                 # not set: the cards have it; the Controls page can bind it
    "to_workshop": (),
    "card_carry_on": ("south",),
    "card_again": ("north",),
    "card_workshop": ("east",),
    "story_retry": ("south",),
    "story_skip": ("west",),
    "story_end_menu": ("south",),
    "story_end_again": ("north",),
    **{f"part_{n}": () for n in range(1, 11)},     # the number keys stay keyboard-only: a pad points at a part
    "prev_part": ("l1",),
    "next_part": ("r1",),
    "move_pointer": ("lstick",),
    "pointer_click": ("south",),                   # a click: pick a part, place it, press a button
    "remove_part": ("east",),                      # remove the part under the pointer, or put the held one away
    "mirror": ("west",),
    "rename": ("north",),
    "next_goal": ("back",),
    "launch": ("r2",),                             # pulled fully (tuning.LAUNCH_TRIGGER)
    **{f"kit_{n}": () for n in range(10)},
    "menu_up": ("dpad_up", "lstick_up"),
    "menu_down": ("dpad_down", "lstick_down"),
    "menu_choose": ("south",),
    "menu_back": ("east",),
    "picker_restart": ("north",),
    "story_next": ("south",),
    **{f"choice_{n}": () for n in range(1, 10)},
    "choice_up": ("dpad_up",),                     # then the south button picks the highlighted choice
    "choice_down": ("dpad_down",),
    "tab_prev": ("l1",),
    "tab_next": ("r1",),
}

# --------------------------------------------------------------------------
# The App's own inputs: Esc (and the pad's Options / Menu), F3, F12, the pad's Home button
# --------------------------------------------------------------------------
RESERVED_KEYS: tuple[int, ...] = (pygame.K_ESCAPE, pygame.K_F3, pygame.K_F12)
RESERVED_PAD: tuple[str, ...] = ("start", "guide")
APP_CAPS: tuple[str, ...] = ("Esc", "F3", "F12")

# --------------------------------------------------------------------------
# Which action each default key cap stands for, by context. The hint lists keep their shape,
# (keyboard cap, words) with these caps (strings.HINTS_*, REPORT_HINTS_*, HINT_CHUTE / HINT_ESCAPE,
# OPENING_HINT, text.CALLOUTS, the director's RETRY_KEY_CAP / SKIP_KEY_CAP, the workshop's and the
# dialogue's key labels); a scene swaps in the cap to draw (Bindings.swap_caps). A two-key cap
# ("A  D", two spaces) names two actions, in order.
# --------------------------------------------------------------------------
CAP_ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "flight": {
        "Space": ("stage",),
        "A  D": ("steer_left", "steer_right"),
        "W  S": ("throttle_up", "throttle_down"),
        "Z  X": ("full_throttle", "cut_engine"),
        ",  .": ("warp_slower", "warp_faster"),
        "A": ("steer_left",), "D": ("steer_right",),
        "W": ("throttle_up",), "S": ("throttle_down",),
        "Z": ("full_throttle",), "X": ("cut_engine",),
        ",": ("warp_slower",), ".": ("warp_faster",),
        "T": ("sas",),
        "M": ("map",),
        "E": ("escape_tower",),
        "C": ("parachute",),
        "H": ("hide_hud",),                # the note left after H hid the HUD (FlightScene._draw_hud_note)
        "K": ("hide_hints",),
        "F1": ("hide_hints",),             # the old cap, still a key of hide_hints
        "R": ("restart",),
        "B": ("to_workshop",),
    },
    "flight_card": {"Space": ("card_carry_on",), "R": ("card_again",), "B": ("card_workshop",)},
    "story_hint": {"R": ("story_retry",), "G": ("story_skip",)},
    "story_end": {"Enter": ("story_end_menu",), "R": ("story_end_again",)},
    "workshop": {
        **{str(n % 10): (f"part_{n}",) for n in range(1, 11)},
        "Enter": ("launch",), "M": ("mirror",), "G": ("next_goal",), "Tab": ("rename",),
    },
    "menu": {str(n): (f"kit_{n}",) for n in range(10)},
    "picker": {"R": ("picker_restart",)},
    "story": {"Space": ("story_next",), **{str(n): (f"choice_{n}",) for n in range(1, 10)}},
    "controls": {},
}
