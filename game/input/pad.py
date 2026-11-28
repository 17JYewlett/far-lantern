"""Pads: PlayStation and Xbox controllers, read from pygame's controller events and nothing else.

    pads = Pads(enabled=config.CONTROLLER, start=not scripted)
    note = pads.handle(event)          every event, once, before anything else reads it (the App does this)
    pads.press_of(event)               -> (family, input) this event freshly pressed, or None (Bindings.pressed)
    pads.pads()                        -> [(family, PadState)] for each connected pad (Bindings.held / amount)
    pads.latch()                       what is held now counts as not pressed until it is let go once
    pads.stick("lstick")               -> (x, y), the strongest left stick over all pads, past the dead zone
    family(name)                       -> "playstation", "xbox" or "generic"

`start` calls pygame._sdl2.controller.init(), so SDL sends the controller
events. The App passes it only for a run somebody is watching with
config.CONTROLLER on: a scripted run never opens a real controller. Every
state here is built from events alone, so a test or tools/pad_smoke.py can
post synthetic ones (pygame-ce 2.5.8 reads them back intact). A synthetic
CONTROLLERDEVICEADDED carries a `name` (and an `instance_id`) instead of a
device to open: that is the fake pad.

Inputs are SDL's position names (game/input/defaults.py): "south" is Cross on
PlayStation and A on Xbox. A stick is -1..1 a side ("lstick_left" is how far
it leans left, 0..1, past tuning.DEAD_ZONE, rescaled so the edge of the dead
zone is 0); a trigger ("l2", "r2") is 0..1 past the dead zone. A fresh press
is a button going down, a stick leaning past tuning.SWITCH_AXIS one way, or a
trigger pulled past tuning.LAUNCH_TRIGGER (each counted again once eased back).

With several pads, any pad's input counts: `pads()` lists them all and
Bindings.amount takes the strongest.

The latch (rule from docs/IMPLEMENTATION_PLAN.md, Stage 7.5): a button or
trigger held across a scene change, or as a card opens or closes, counts as
not pressed until it is let go once. The App latches on every scene change;
a scene latches when its card opens or closes (`latch(app)`). Sticks are not
latched: a steering thumb is meant to carry on.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import pygame

from game.input import tuning

# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------
# SDL's controller buttons, by position, to the input names of defaults.PAD_BUTTONS
BUTTONS: dict[int, str] = {
    pygame.CONTROLLER_BUTTON_A: "south", pygame.CONTROLLER_BUTTON_B: "east",
    pygame.CONTROLLER_BUTTON_X: "west", pygame.CONTROLLER_BUTTON_Y: "north",
    pygame.CONTROLLER_BUTTON_BACK: "back", pygame.CONTROLLER_BUTTON_GUIDE: "guide",
    pygame.CONTROLLER_BUTTON_START: "start",
    pygame.CONTROLLER_BUTTON_LEFTSTICK: "l3", pygame.CONTROLLER_BUTTON_RIGHTSTICK: "r3",
    pygame.CONTROLLER_BUTTON_LEFTSHOULDER: "l1", pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "r1",
    pygame.CONTROLLER_BUTTON_DPAD_UP: "dpad_up", pygame.CONTROLLER_BUTTON_DPAD_DOWN: "dpad_down",
    pygame.CONTROLLER_BUTTON_DPAD_LEFT: "dpad_left", pygame.CONTROLLER_BUTTON_DPAD_RIGHT: "dpad_right",
}
BUTTON_OF: dict[str, int] = {name: code for code, name in BUTTONS.items()}
# SDL's axes: the sticks as x, y (y is down, as SDL reports it) and the two triggers
AXES: dict[int, str] = {
    pygame.CONTROLLER_AXIS_LEFTX: "lx", pygame.CONTROLLER_AXIS_LEFTY: "ly",
    pygame.CONTROLLER_AXIS_RIGHTX: "rx", pygame.CONTROLLER_AXIS_RIGHTY: "ry",
    pygame.CONTROLLER_AXIS_TRIGGERLEFT: "l2", pygame.CONTROLLER_AXIS_TRIGGERRIGHT: "r2",
}
AXIS_OF: dict[str, int] = {name: code for code, name in AXES.items()}
AXIS_FULL = 32767.0           # SDL's axis range: -32768 .. 32767
TRIGGERS = ("l2", "r2")
# a stick direction: (axis, sign). Up is -y.
DIRECTIONS: dict[str, tuple[str, float]] = {
    "lstick_left": ("lx", -1.0), "lstick_right": ("lx", 1.0), "lstick_up": ("ly", -1.0), "lstick_down": ("ly", 1.0),
    "rstick_left": ("rx", -1.0), "rstick_right": ("rx", 1.0), "rstick_up": ("ry", -1.0), "rstick_down": ("ry", 1.0),
}
STICKS: dict[str, tuple[str, str]] = {"lstick": ("lx", "ly"), "rstick": ("rx", "ry")}
# What a pad's name says about its family (lower case, any word found). Anything else is "generic",
# which reads the Xbox table and pictures (actions.table_for).
FAMILY_WORDS: dict[str, tuple[str, ...]] = {
    "playstation": ("playstation", "dualsense", "dualshock", "ps3", "ps4", "ps5", "sony"),
    "xbox": ("xbox", "x-box", "xinput", "microsoft"),
}
RELEASE_SHARE = 0.6           # a stick press is counted again once it eases back under this share of SWITCH_AXIS


def family(name: str) -> str:
    """"playstation" (PS4, PS5, DualSense, DualShock), "xbox", or "generic" for anything else."""
    lower = str(name or "").lower()
    for fam, words in FAMILY_WORDS.items():
        if any(w in lower for w in words):
            return fam
    return "generic"


def past(v: float, zone: float = tuning.DEAD_ZONE) -> float:
    """0..1: how far past the dead zone a 0..1 reading is, the dead zone's edge counting as 0."""
    v = abs(float(v))
    if v <= zone:
        return 0.0
    return min(1.0, (v - zone) / (1.0 - zone))


@dataclass
class PadState:
    """One pad's buttons, sticks and triggers as its events left them."""

    name: str = ""
    family: str = "generic"
    axes: dict[str, float] = field(default_factory=lambda: {a: 0.0 for a in AXES.values()})
    buttons: set[str] = field(default_factory=set)
    latched: set[str] = field(default_factory=set)     # held through a scene change or a card: not pressed yet
    pushed: set[str] = field(default_factory=set)      # stick directions and triggers counted as pressed now

    def raw(self, inp: str) -> float:
        """The input as it is, 0..1 (a stick direction or a trigger past nothing; a button 0 or 1)."""
        if inp in DIRECTIONS:
            axis, sign = DIRECTIONS[inp]
            return max(0.0, self.axes[axis] * sign)
        if inp in TRIGGERS:
            return max(0.0, self.axes[inp])
        if inp in STICKS:
            x, y = (self.axes[a] for a in STICKS[inp])
            return min(1.0, math.hypot(x, y))
        return 1.0 if inp in self.buttons else 0.0

    def value(self, inp: str) -> float:
        """How hard the input is held, 0..1 past the dead zone; 0 while it is latched."""
        if inp in self.latched:
            return 0.0
        v = self.raw(inp)
        return past(v) if inp in DIRECTIONS or inp in TRIGGERS or inp in STICKS else v

    def stick(self, which: str) -> tuple[float, float]:
        """A whole stick as (x, y), y down, with a round dead zone: (0, 0) at rest."""
        ax, ay = STICKS[which]
        x, y = self.axes[ax], self.axes[ay]
        mag = math.hypot(x, y)
        if mag <= tuning.DEAD_ZONE:
            return (0.0, 0.0)
        scale = past(min(1.0, mag)) / mag
        return (x * scale, y * scale)

    def held_now(self) -> set[str]:
        """The buttons held and the triggers pulled past the dead zone: what a latch takes."""
        return set(self.buttons) | {t for t in TRIGGERS if self.raw(t) > tuning.DEAD_ZONE}


class Pads:
    """Every connected pad, kept from the controller events. Bindings.pad reads it (bindings.PadSource)."""

    def __init__(self, enabled: bool = True, start: bool = False) -> None:
        self.enabled = bool(enabled)
        self.started = False
        self.states: dict[int, PadState] = {}       # instance id -> state
        self._handles: dict[int, Any] = {}          # instance id -> the opened pygame controller (a real pad)
        self._last: tuple[Any, tuple[str, str] | None] | None = None
        if self.enabled and start:
            try:
                from pygame._sdl2 import controller
                controller.init()
                self.started = True
            except (ImportError, pygame.error):     # no controller support here: the keyboard still works
                self.started = False

    # ------------------------------------------------------------------ events
    def handle(self, event: Any) -> tuple[str, str] | None:
        """Read one event (call it once per event, before anything asks press_of). Returns a note for the
        App: ("ready", name) when a pad was plugged in, ("gone", name) when one was pulled out, else None."""
        if not self.enabled:
            return None
        t = event.type
        if t == pygame.CONTROLLERDEVICEADDED:
            self._last = (event, None)
            return self._added(event)
        if t == pygame.CONTROLLERDEVICEREMOVED:
            self._last = (event, None)
            iid = int(getattr(event, "instance_id", -1))
            state = self.states.pop(iid, None)
            handle = self._handles.pop(iid, None)
            if handle is not None:
                try:
                    handle.quit()
                except pygame.error:
                    pass
            return ("gone", state.name) if state is not None else None
        press = None
        if t == pygame.CONTROLLERBUTTONDOWN:
            state = self._state(event)
            inp = BUTTONS.get(getattr(event, "button", -1))
            if inp is not None:
                state.buttons.add(inp)
                if inp not in state.latched:
                    press = (state.family, inp)
        elif t == pygame.CONTROLLERBUTTONUP:
            state = self._state(event)
            inp = BUTTONS.get(getattr(event, "button", -1))
            if inp is not None:
                state.buttons.discard(inp)
                state.latched.discard(inp)
        elif t == pygame.CONTROLLERAXISMOTION:
            press = self._axis(self._state(event), event)
        else:
            return None
        self._last = (event, press)
        return None

    def _added(self, event: Any) -> tuple[str, str] | None:
        if hasattr(event, "name"):                  # a synthetic pad (tests, tools/pad_smoke.py)
            iid = int(getattr(event, "instance_id", getattr(event, "device_index", 0)))
            name, handle = str(event.name), None
        else:
            try:
                from pygame._sdl2 import controller
                handle = controller.Controller(int(event.device_index))
                iid = int(handle.as_joystick().get_instance_id())
                name = str(handle.name)
            except (ImportError, pygame.error, AttributeError, ValueError):
                return None                         # not a pad SDL can open as a game controller
        if iid in self.states:
            return None                             # already open (SDL repeats a pad it found at start-up)
        self.states[iid] = PadState(name=name, family=family(name))
        if handle is not None:
            self._handles[iid] = handle
        return ("ready", name)

    def _state(self, event: Any) -> PadState:
        """The pad an event came from (a pad never announced is taken as a generic one)."""
        iid = int(getattr(event, "instance_id", 0))
        state = self.states.get(iid)
        if state is None:
            state = self.states[iid] = PadState()
        return state

    @staticmethod
    def _axis(state: PadState, event: Any) -> tuple[str, str] | None:
        """Move one axis. A fresh press: a stick leaning past SWITCH_AXIS, or a trigger past LAUNCH_TRIGGER."""
        axis = AXES.get(getattr(event, "axis", -1))
        if axis is None:
            return None
        v = max(-1.0, min(1.0, float(getattr(event, "value", 0)) / AXIS_FULL))
        if axis in TRIGGERS:
            v = max(0.0, v)
        state.axes[axis] = v
        press = None
        if axis in TRIGGERS:
            if v <= tuning.DEAD_ZONE:
                state.latched.discard(axis)
            if v >= tuning.LAUNCH_TRIGGER and axis not in state.pushed:
                state.pushed.add(axis)
                if axis not in state.latched:
                    press = (state.family, axis)
            elif v < tuning.SWITCH_AXIS:
                state.pushed.discard(axis)
            return press
        for inp, (a, _sign) in DIRECTIONS.items():
            if a != axis:
                continue
            lean = state.raw(inp)
            if lean >= tuning.SWITCH_AXIS and inp not in state.pushed:
                state.pushed.add(inp)
                press = (state.family, inp)
            elif lean < tuning.SWITCH_AXIS * RELEASE_SHARE:
                state.pushed.discard(inp)
        return press

    def press_of(self, event: Any) -> tuple[str, str] | None:
        """The (family, input) this event freshly pressed, or None. The same answer however often it is
        asked (several contexts ask about one event); an event the App has not handled is handled now."""
        if not self.enabled or event.type not in PAD_EVENTS:
            return None
        if self._last is None or self._last[0] is not event:
            self.handle(event)
        return self._last[1] if self._last is not None and self._last[0] is event else None

    # ----------------------------------------------------------------- reading
    def pads(self) -> list[tuple[str, PadState]]:
        """(family, state) for each connected pad."""
        return [(s.family, s) for s in self.states.values()] if self.enabled else []

    def family_of(self, event: Any) -> str:
        """The family of the pad an event came from ("generic" when unknown)."""
        state = self.states.get(int(getattr(event, "instance_id", -1)))
        return state.family if state is not None else "generic"

    def stick(self, which: str = "lstick") -> tuple[float, float]:
        """The strongest stick of that side over every pad, (x, y) with y down, (0, 0) at rest."""
        best = (0.0, 0.0)
        for _fam, state in self.pads():
            x, y = state.stick(which)
            if x * x + y * y > best[0] * best[0] + best[1] * best[1]:
                best = (x, y)
        return best

    def latch(self) -> None:
        """Whatever is held now counts as not pressed until it is let go once (a scene change, a card)."""
        for state in self.states.values():
            state.latched |= state.held_now()

    @property
    def connected(self) -> int:
        return len(self.states) if self.enabled else 0

    def close(self) -> None:
        """Let go of every real pad (the App's shutdown)."""
        for handle in self._handles.values():
            try:
                handle.quit()
            except pygame.error:
                pass
        self._handles.clear()
        self.states.clear()


PAD_EVENTS = frozenset({pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP, pygame.CONTROLLERAXISMOTION,
                        pygame.CONTROLLERDEVICEADDED, pygame.CONTROLLERDEVICEREMOVED})


def latch(app: Any) -> None:
    """Latch the App's pads, if it has any (a card opened or closed; a stand-in App in a test has none)."""
    pads = getattr(app, "pads", None)
    if pads is not None:
        pads.latch()


def is_pad_event(event: Any) -> bool:
    return getattr(event, "type", None) in PAD_EVENTS
