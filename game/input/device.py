"""The last device used, and the key caps to draw for it.

    tracker = Device()
    tracker.observe(event, pads)      every real event, before the App's own keys (App._handle_event)
    tracker.current                   "keyboard", or the family of the pad last used: "playstation",
                                      "xbox" or "generic"
    app.device                        what the scenes read (the App applies the Controls page's
                                      "Button pictures" choice, Bindings.pictures, to a pad)

The last device used wins. A pad's button, or a stick or trigger pushed past
tuning.SWITCH_AXIS (well above the dead zone), switches to that pad. Any
KEYDOWN, mouse button or mouse wheel switches straight back to the keyboard.
Mouse movement never switches, nor does a stick resting in its dead zone, so a
bumped mouse or a drifting stick cannot make the pictures flicker. The tracker
only ever sees real events: the workshop's pad pointer hands its own mouse
events to BuilderUI without posting them (game/scenes/build_pad.py).

The caps (what a scene draws in a key box). The hint lists keep their
keyboard caps (strings.HINTS_FLIGHT, text.CALLOUTS, ...); a scene swaps in the
cap to draw at draw time:

    cap(app, "stage")                          "Space", or "pad:playstation:south" on a PlayStation pad
    swap_caps(app, strings.HINTS_FLIGHT, "flight")    the list with today's caps (rows a pad lacks drop out)
    swap_cap(app, ("Space", "Light the engine"), "flight")

A pad cap is a button picture's id with its style: "pad:<style>:<input>",
style "playstation" or "xbox" (game/ui/glyphs.py draws it). The style is part
of the cap, so every baked piece that caches by its caps (the key strip, a
call-out plate, a card) is baked again when the pictures change.
"""
from __future__ import annotations

from typing import Any, Iterable, Sequence

import pygame

from game.input import actions
from game.input import bindings as input_bindings
from game.input import tuning
from game.input.pad import AXES, AXIS_FULL, TRIGGERS, Pads

KEYBOARD = "keyboard"
Hint = tuple[str, str]
_KEYBOARD_EVENTS = frozenset({pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.MOUSEWHEEL})


class Device:
    """Which device the player used last."""

    def __init__(self) -> None:
        self.current = KEYBOARD

    @property
    def on_pad(self) -> bool:
        return self.current != KEYBOARD

    def observe(self, event: Any, pads: Pads | None = None) -> bool:
        """Note one real event. Returns True when the device changed."""
        t = event.type
        before = self.current
        if t in _KEYBOARD_EVENTS:
            self.current = KEYBOARD
        elif pads is not None and pads.enabled:
            if t == pygame.CONTROLLERBUTTONDOWN:
                self.current = pads.family_of(event)
            elif t == pygame.CONTROLLERAXISMOTION and AXES.get(getattr(event, "axis", -1)) is not None:
                v = abs(float(getattr(event, "value", 0))) / AXIS_FULL
                if AXES[event.axis] in TRIGGERS:
                    v = max(0.0, float(getattr(event, "value", 0)) / AXIS_FULL)
                if v >= tuning.SWITCH_AXIS:
                    self.current = pads.family_of(event)
        return self.current != before

    def to_keyboard(self) -> bool:
        """The last pad is gone: back to the keyboard. True if that changed anything."""
        changed = self.current != KEYBOARD
        self.current = KEYBOARD
        return changed


def shown(device: str, pictures: str = "auto") -> str:
    """The device whose pictures are drawn: a pad follows the Controls page's choice when it is not "auto"."""
    if device != KEYBOARD and pictures in actions.PAD_FAMILIES:
        return pictures
    return device


def style_of(device: str) -> str:
    """The button pictures' style for a device: "playstation", or "xbox" for any other pad."""
    return "playstation" if device == "playstation" else "xbox"


def picture(cap: str, device: str) -> str:
    """A cap as Bindings.cap gives it, with each pad picture given its style ("pad:south" ->
    "pad:xbox:south"). A keyboard cap, or one already styled, is returned as it is."""
    if "pad:" not in cap:
        return cap
    style = style_of(device)
    parts = []
    for token in cap.split(input_bindings.CAP_JOIN):
        if token.startswith("pad:") and token.count(":") == 1:
            token = f"pad:{style}:{token[4:]}"
        parts.append(token)
    return input_bindings.CAP_JOIN.join(parts)


def of(app: Any) -> str:
    """The device a scene should draw for: app.device, or the keyboard for a stand-in App."""
    return str(getattr(app, "device", KEYBOARD) or KEYBOARD)


def cap(app: Any, action: str) -> str:
    """The cap to draw for one action now ("" when it is not set on this device)."""
    device = of(app)
    return picture(input_bindings.of(app).cap(action, device), device)


def caps(app: Any, acts: Sequence[str]) -> str:
    device = of(app)
    return picture(input_bindings.of(app).caps(acts, device), device)


def swap_cap(app: Any, hint: Hint, context: str) -> Hint | None:
    """One (default cap, words) with the cap to draw now; None when its action is not set on this device."""
    device = of(app)
    now = input_bindings.of(app).swap_cap(hint, context, device)
    return None if now is None else (picture(now[0], device), now[1])


def swap_caps(app: Any, hints: Iterable[Hint], context: str) -> list[Hint]:
    """A hint list (strings.HINTS_FLIGHT and the like) with the caps to draw now."""
    device = of(app)
    return [(picture(c, device), w) for c, w in input_bindings.of(app).swap_caps(hints, context, device)]


def swap_key(app: Any, key: str | None, context: str) -> str | None:
    """Just a cap (a call-out's key, or None): the one to draw now. A cap whose action is not set on this
    device is left as it is."""
    if not key:
        return key
    now = swap_cap(app, (key, ""), context)
    return key if now is None else now[0]
