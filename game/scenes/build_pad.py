"""The workshop on a pad: a pointer moved by the left stick, and the buttons that stand in for the mouse.

    pad = BuildPad(scene)
    pad.handle_event(event) -> bool      a pad event the workshop used (BuildScene.handle_event asks first)
    pad.update(dt)                       move the pointer with the stick; keep the labels on the device's caps

The pointer is a mouse that only the workshop sees. It builds pygame event
objects itself (MOUSEMOTION, MOUSEBUTTONDOWN, MOUSEBUTTONUP) and hands them
straight to ``BuilderUI.handle_event``, never posting them: the App's last-device
tracker only ever sees real events, so a pad's click cannot switch the pictures
back to the keyboard. The south button (Cross / A) is the left button: a press
picks a part or places the held one, holding it while the pointer moves drags,
and letting go is the release. The east button (Circle / B) is a right click:
it removes the part under the pointer, or puts the held one away. L1 / R1 step
through the sprue's parts (BuilderUI.act), as do the mirror, next goal and
LAUNCH buttons ("workshop" actions in game/input). The number keys and the
sprue's digit caps stay keyboard-only: on a pad the player points at a part.

The pointer shows while a pad is the device in use (BuilderUI.pointer); it
starts over the middle of the build grid. When the device changes, the
workshop's key caps (LAUNCH, mirror, the name's die, the goal) are swapped for
the device's (BuilderUI.set_labels).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pygame

from game.content import strings
from game.input import bindings as input_bindings
from game.input import device as input_device
from game.input.pad import BUTTONS, is_pad_event
from game.ui import style as ui_style

if TYPE_CHECKING:
    from game.scenes.build import BuildScene

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
POINTER_SPEED = 1.1           # the pointer at full stick: window heights a second
POINTER_CURVE = 2.0           # speed grows with the stick's lean to this power (a light touch is fine control)
# The workshop's key labels (game/ui/style.LABELS) and the action each names
LABEL_ACTIONS = {"launch_key": "launch", "mirror_key": "mirror", "reroll_key": "rename", "goal_key": "next_goal"}
BUTTON_ACTIONS = ("launch", "mirror", "next_goal", "prev_part", "next_part")    # what BuilderUI.act does


class BuildPad:
    """A pad's pointer and buttons for one BuildScene."""

    def __init__(self, scene: "BuildScene") -> None:
        self.scene = scene
        grid = scene.builder.grid_rect
        self.pos = [float(grid.centerx), float(grid.centery)]     # screen pixels
        self.dragging = False
        self._labels_for: str | None = None

    @property
    def app(self) -> Any:
        return self.scene.app

    @property
    def point(self) -> tuple[int, int]:
        return (int(self.pos[0]), int(self.pos[1]))

    # ------------------------------------------------------------------ events
    def handle_event(self, event: Any) -> bool:
        """A pad event: True when the workshop used it. Its mouse events go to the builder, not the queue."""
        if not is_pad_event(event):
            return False
        b = input_bindings.of(self.app)
        if event.type == pygame.CONTROLLERBUTTONUP:
            inp = BUTTONS.get(getattr(event, "button", -1))
            pads = b.pad
            fam = pads.family_of(event) if pads is not None else "generic"
            if self.dragging and inp in b.inputs("pointer_click", fam):
                self.dragging = False
                self._mouse(pygame.MOUSEBUTTONUP, 1)
                return True
            return False
        action = b.pressed(event, "workshop")
        if action is None or action == "rename":
            return False                     # rename: BuildScene's own (as the Tab key)
        if action == "pointer_click":
            self.dragging = True
            self._mouse(pygame.MOUSEBUTTONDOWN, 1)
        elif action == "remove_part":
            self._mouse(pygame.MOUSEBUTTONDOWN, 3)
            self._mouse(pygame.MOUSEBUTTONUP, 3)
        elif action in BUTTON_ACTIONS:
            hit = self.scene.builder.act(action)
            if hit is not None:
                self.scene._apply(hit)
        else:
            return False
        return True

    def _mouse(self, kind: int, button: int = 0, rel: tuple[int, int] = (0, 0)) -> None:
        """Build one mouse event at the pointer and hand it to the builder (never posted)."""
        if kind == pygame.MOUSEMOTION:
            event = pygame.event.Event(kind, pos=self.point, rel=rel, buttons=(int(self.dragging), 0, 0),
                                       touch=False)
        else:
            event = pygame.event.Event(kind, pos=self.point, button=button, touch=False)
        hit = self.scene.builder.handle_event(event)
        if hit is not None:
            self.scene._apply(hit)

    # ------------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        """Move the pointer with the stick, show it while a pad is in use, and keep the labels' caps."""
        on_pad = input_device.of(self.app) != input_device.KEYBOARD
        self._sync_labels()
        pads = getattr(input_bindings.of(self.app), "pad", None)
        x, y = pads.stick("lstick") if pads is not None else (0.0, 0.0)
        mag = (x * x + y * y) ** 0.5
        if mag > 0.0 and dt > 0.0:
            w, h = self.scene.size
            speed = POINTER_SPEED * h * mag ** POINTER_CURVE / mag
            old = self.point
            self.pos[0] = max(0.0, min(w - 1.0, self.pos[0] + x * speed * dt))
            self.pos[1] = max(0.0, min(h - 1.0, self.pos[1] + y * speed * dt))
            if self.point != old:
                self._mouse(pygame.MOUSEMOTION, rel=(self.point[0] - old[0], self.point[1] - old[1]))
        self.scene.builder.pointer = self.point if on_pad else None

    def _sync_labels(self) -> None:
        """The workshop's key caps for the device in use (laid out again only when it changes)."""
        device = input_device.of(self.app)
        if device == self._labels_for:
            return
        first = self._labels_for is None
        self._labels_for = device
        if first and device == input_device.KEYBOARD:
            return                           # the keyboard's labels are the ones the builder was made with
        labels = dict(strings.BUILDER_LABELS or {})
        for name in LABEL_ACTIONS:
            default = labels.get(name, ui_style.LABELS.get(name, ""))
            labels[name] = input_device.swap_key(self.app, default, "workshop") or default
        self.scene.builder.set_labels(labels)
        self.scene.set_parts()               # a part's description may name a key
