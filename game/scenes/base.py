"""The Scene contract (docs/ARCHITECTURE.md section 4.6).

A scene is one screen of the game: the flight view, the workshop. The App owns
the window, the renderer, the UI surface and the audio; it calls a scene like
this every frame:

    for each pygame event:  scene.handle_event(event)
    scene.update(dt)                       dt is real seconds, already clamped
    ui.fill((0, 0, 0, 0))                  the App clears the UI surface
    scene.draw(renderer, ui)               the scene ends with renderer.end_frame(ui)
    flip

`Scene` is a Protocol, so any object with these methods works. `BaseScene`
is a convenience base with do-nothing defaults.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

import pygame

if TYPE_CHECKING:       # only for type hints: scenes must not import game.app at run time
    from game.app import App
    from game.render import Renderer


@runtime_checkable
class Scene(Protocol):
    """What the App needs from a scene."""

    def enter(self, app: "App", **kwargs: Any) -> None: ...
    def exit(self) -> None: ...
    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, renderer: "Renderer", ui: pygame.Surface) -> None: ...


class BaseScene:
    """Do-nothing scene. Subclass it and override what you need."""

    name = "scene"

    def __init__(self) -> None:
        self.app: "App | None" = None

    def enter(self, app: "App", **kwargs: Any) -> None:
        """Called once when the scene becomes active. `kwargs` come from `App.switch(name, **kwargs)`."""
        self.app = app

    def exit(self) -> None:
        """Called once when the scene is replaced or the game quits. Release what `enter` created."""

    def handle_event(self, event: pygame.event.Event) -> None:
        """One pygame event (the App has already handled Esc, F3 and F12)."""

    def update(self, dt: float) -> None:
        """Advance by dt real seconds."""

    def draw(self, renderer: "Renderer", ui: pygame.Surface) -> None:
        """Draw one frame. The UI surface is already cleared; finish with `renderer.end_frame(ui)`."""

    def notify(self, text: str, kind: str = "info") -> None:
        """Optional: show a short message from the App (for example "screenshot saved")."""
