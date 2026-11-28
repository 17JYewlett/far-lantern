"""Keyboard and mouse for the flight scene.

    A / D  or  Left / Right     steer (A turns the nose to the left)
    W / S  or  Shift / Ctrl     throttle up / down (hold; gentler near zero, for hovering over a moon)
    Z, X                        full throttle, engine off
    Space                       light the engine when standing on the ground, otherwise let go of a stage
    T                           cycle the steering help (SAS) mode
    C                           parachute: opens now when falling through air, otherwise opens itself on the way down
    E                           fire the escape tower (pulls the pod clear of the rocket)
    ,  and  .                   slower / faster time (a refusal is explained in a toast)
    M                           map view on / off
    mouse wheel,  -  and  =     zoom
    R                           strike a match: back to the pad with the same rocket
    H                           hide / show the HUD (a short line says how to get it back)
    F1                          hide / show the key hints (they fold away by themselves a little after liftoff)
    B                           back to the workshop with the same rocket

The App itself keeps Esc (the first press offers the menu, a second within ESC_AGAIN_S goes there),
F3 (frame times) and F12 (screenshot).

The controls only write what the player asked for (`scene.throttle`,
`scene.steer`, the camera's zoom, a warp request); the scene passes those on
to the sim. Rebinding a flight key means editing the tuples below (held keys
first, then one-shot keys); the key caps the player sees are separate strings
in game/content/strings.py (HINTS_*, OPENING_HINT).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from game.content import strings
from game.scenes import tuning
from game.scenes.flight_effects import say
from game.sim.events import WARP_REFUSALS

if TYPE_CHECKING:
    from game.scenes.flight import FlightScene

STEER_LEFT = (pygame.K_a, pygame.K_LEFT)
STEER_RIGHT = (pygame.K_d, pygame.K_RIGHT)
THROTTLE_UP = (pygame.K_w, pygame.K_LSHIFT, pygame.K_RSHIFT)
THROTTLE_DOWN = (pygame.K_s, pygame.K_LCTRL, pygame.K_RCTRL)
ZOOM_IN = (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
ZOOM_OUT = (pygame.K_MINUS, pygame.K_KP_MINUS)
# one-shot keys (key_down)
FULL_THROTTLE = (pygame.K_z,)
CUT_ENGINE = (pygame.K_x,)
LAUNCH_OR_STAGE = (pygame.K_SPACE,)
CYCLE_SAS = (pygame.K_t,)
WARP_FASTER = (pygame.K_PERIOD,)
WARP_SLOWER = (pygame.K_COMMA,)
TOGGLE_MAP = (pygame.K_m,)
RESTART = (pygame.K_r,)
TOGGLE_HUD = (pygame.K_h,)
TOGGLE_HINTS = (pygame.K_F1,)
TO_WORKSHOP = (pygame.K_b,)
DEPLOY_CHUTE = (pygame.K_c,)          # the parachute (World.deploy_parachutes)
FIRE_ESCAPE = (pygame.K_e,)           # the escape tower (World.fire_escape)
# keys that mean "I am flying now": any of them takes over from the autopilot
PILOT_KEYS = (STEER_LEFT + STEER_RIGHT + THROTTLE_UP + THROTTLE_DOWN
              + FULL_THROTTLE + CUT_ENGINE + LAUNCH_OR_STAGE + CYCLE_SAS + DEPLOY_CHUTE + FIRE_ESCAPE)
# the sim returns a refusal sentence; map it back to its stable code so strings.py can word it
_WARP_CODES = {text: code for code, text in WARP_REFUSALS.items()}


class FlightControls:
    """Turns pygame input into requests on a FlightScene."""

    def __init__(self, scene: "FlightScene") -> None:
        self.scene = scene

    # ------------------------------------------------------------------ events
    def handle_event(self, event: pygame.event.Event) -> None:
        """A pygame event from the App: key presses and the mouse wheel."""
        if event.type == pygame.KEYDOWN:
            self.key_down(event.key)
        elif event.type == pygame.MOUSEWHEEL:
            self.scene.cam.zoom_by(float(getattr(event, "precise_y", event.y)))

    def key_down(self, key: int) -> None:
        """One key press. Public so tools and tests can press keys without a window."""
        scene = self.scene
        v = scene.world.vessel
        if key in PILOT_KEYS:
            scene.take_over()
        if key in FULL_THROTTLE:
            scene.throttle = 1.0
        elif key in CUT_ENGINE:
            scene.throttle = 0.0
        elif key in LAUNCH_OR_STAGE:
            self.launch_or_stage()
        elif key in CYCLE_SAS:
            modes = tuning.SAS_CYCLE
            v.sas_mode = modes[(modes.index(v.sas_mode) + 1) % len(modes)] if v.sas_mode in modes else modes[0]
            say(scene, "steering", strings.SAS_MODE.get(v.sas_mode, v.sas_mode), "info", 2.0)
            scene.audio.play("click")
        elif key in WARP_FASTER:
            self.warp(+1)
        elif key in WARP_SLOWER:
            self.warp(-1)
        elif key in TOGGLE_MAP:
            scene.cam.toggle_map()
            scene.audio.play("click")
        elif key in RESTART:
            scene.restart()
        elif key in TOGGLE_HUD:
            scene.hud_visible = not scene.hud_visible
            if not scene.hud_visible:
                scene.hud.clear_toasts()
                scene.hud_note = tuning.HUD_HIDDEN_NOTE_SECONDS     # one line says how to get it back
            else:
                scene.hud_note = 0.0
        elif key in TOGGLE_HINTS:
            scene.toggle_hints()
        elif key in TO_WORKSHOP:
            scene.to_workshop()
        elif key in DEPLOY_CHUTE:
            self.parachute()
        elif key in FIRE_ESCAPE:
            self.escape()

    # ----------------------------------------------------------------- actions
    def launch_or_stage(self) -> None:
        """Space: on the ground with the engine idle it lights the engine; otherwise it fires a decoupler."""
        scene = self.scene
        world = scene.world
        if world.vessel.destroyed:
            return
        if world.situation() == "landed" and scene.throttle < 0.05:
            scene.throttle = 1.0                      # the sim reports the liftoff when thrust beats weight
        elif world.stage():
            pass                                      # the "staged" event does the rest
        else:
            say(scene, "stage_none", strings.NOTHING_TO_STAGE, "info", 2.0)
            scene.audio.play("error")

    def parachute(self) -> None:
        """C: open the parachute now if falling through air, otherwise arm it (the sim decides which)."""
        scene = self.scene
        world = scene.world
        safe = world.chute_safe_speed()
        result = world.deploy_parachutes()
        say(scene, f"chute_{result}", strings.CHUTE_RESULT.get(result, ""), "warn" if result in ("torn", "none") else "info",
            2.5)
        if result == "torn" and safe != float("inf"):
            say(scene, "chute_torn", strings.CHUTE_TORN_HINT.format(speed=safe), "info", 4.0)
        scene.audio.play("error" if result in ("torn", "none") else "click")

    def escape(self) -> None:
        """E: fire the escape tower; the "escape_fired" event does the rest (particles, sound)."""
        scene = self.scene
        if scene.world.fire_escape():
            scene.throttle = 0.0                          # the pod has no engine; the stack it left is debris
            say(scene, "escape_fired", strings.ESCAPE_FIRED, "warn", 2.5)
            scene.audio.play("stage")
        else:
            say(scene, "escape_none", strings.ESCAPE_NONE, "info", 2.0)
            scene.audio.play("error")

    def warp(self, step: int) -> None:
        """Ask for the next slower (-1) or faster (+1) warp level; explain a refusal."""
        scene = self.scene
        world = scene.world
        index = world.warp_index + step
        if index < 0:
            say(scene, "warp", strings.WARP_SLOWEST, "info", 1.5)
            return
        ok, reason = world.set_warp(index)
        if ok:
            scene.audio.play("click")
        else:
            say(scene, "warp", strings.warp_refused(_WARP_CODES.get(reason, ""), reason), "warn", 3.0)
            scene.audio.play("error")

    # -------------------------------------------------------------- held keys
    def update(self, dt: float) -> None:
        """Read the keys that act while held: steering, throttle and keyboard zoom."""
        scene = self.scene
        keys = pygame.key.get_pressed()
        left = any(keys[k] for k in STEER_LEFT)
        right = any(keys[k] for k in STEER_RIGHT)
        scene.steer = float(left) - float(right)      # positive = counter-clockwise = nose to the left
        up = any(keys[k] for k in THROTTLE_UP)
        down = any(keys[k] for k in THROTTLE_DOWN)
        if up != down:
            # slower near zero: a lander hovers over a moon at 5 to 15 % throttle, a few frames of W otherwise
            rate = tuning.THROTTLE_RATE * max(tuning.THROTTLE_FINE_FLOOR, scene.throttle)
            scene.throttle = max(0.0, min(1.0, scene.throttle + rate * dt * (1.0 if up else -1.0)))
        scene.cam.zoom_input = float(any(keys[k] for k in ZOOM_IN)) - float(any(keys[k] for k in ZOOM_OUT))
