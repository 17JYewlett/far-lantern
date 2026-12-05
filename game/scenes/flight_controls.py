"""Keyboard and mouse for the flight scene.

    A / D  or  Left / Right     steer (A turns the nose to the left)
    W / S, Shift / Ctrl, Up / Down    throttle up / down (hold; gentler near zero, for hovering over a moon)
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
    K  (F1 still works)         hide / show the key hints (they fold away by themselves a little after liftoff)
    B                           back to the workshop with the same rocket

The App itself keeps Esc (the first press pauses, game/pause.py; with the pause off it offers the menu
and a second within ESC_AGAIN_S goes there), F3 (frame times) and F12 (screenshot).

A story flight may cap the throttle (`throttle_cap`: its Flight.max_throttle, Warm Ground's climb 25 %):
W stops there, and Z and Space give that much. An autopilot (the crew's) is not capped.

The controls only write what the player asked for (`scene.throttle`,
`scene.steer`, the camera's zoom, a warp request); the scene passes those on
to the sim. Each key is an action of the "flight" context (game/input/actions.py):
a press is looked up in the run's bindings (`app.session.bindings`, the
defaults in game/input/defaults.py) and carried out by `act`; the held actions
are read with `Bindings.held`. Rebinding a key means changing the bindings; the
key caps the player sees are separate strings in game/content/strings.py
(HINTS_*, OPENING_HINT), and game/input/defaults.CAP_ACTIONS says which action
each stands for. The tuples below are the default keys, kept for tests and the
smokes; nothing here reads them.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from game.content import strings
from game.input import actions
from game.input import bindings as input_bindings
from game.input.defaults import KEYBOARD as _DEFAULT_KEYS
from game.scenes import tuning
from game.scenes.flight_effects import say
from game.sim.events import WARP_REFUSALS

if TYPE_CHECKING:
    from game.scenes.flight import FlightScene

# The default keys of each action (game/input/defaults.py), by their old names: tests and both smokes read them.
STEER_LEFT = _DEFAULT_KEYS["steer_left"]
STEER_RIGHT = _DEFAULT_KEYS["steer_right"]
THROTTLE_UP = _DEFAULT_KEYS["throttle_up"]
THROTTLE_DOWN = _DEFAULT_KEYS["throttle_down"]
ZOOM_IN = _DEFAULT_KEYS["zoom_in"]
ZOOM_OUT = _DEFAULT_KEYS["zoom_out"]
# one-shot keys (key_down)
FULL_THROTTLE = _DEFAULT_KEYS["full_throttle"]
CUT_ENGINE = _DEFAULT_KEYS["cut_engine"]
LAUNCH_OR_STAGE = _DEFAULT_KEYS["stage"]
CYCLE_SAS = _DEFAULT_KEYS["sas"]
WARP_FASTER = _DEFAULT_KEYS["warp_faster"]
WARP_SLOWER = _DEFAULT_KEYS["warp_slower"]
TOGGLE_MAP = _DEFAULT_KEYS["map"]
RESTART = _DEFAULT_KEYS["restart"]
TOGGLE_HUD = _DEFAULT_KEYS["hide_hud"]
TOGGLE_HINTS = _DEFAULT_KEYS["hide_hints"]
TO_WORKSHOP = _DEFAULT_KEYS["to_workshop"]
DEPLOY_CHUTE = _DEFAULT_KEYS["parachute"]          # the parachute (World.deploy_parachutes)
FIRE_ESCAPE = _DEFAULT_KEYS["escape_tower"]        # the escape tower (World.fire_escape)
# keys that mean "I am flying now" (actions.PILOT): any of them takes over from the autopilot
PILOT_KEYS = (STEER_LEFT + STEER_RIGHT + THROTTLE_UP + THROTTLE_DOWN
              + FULL_THROTTLE + CUT_ENGINE + LAUNCH_OR_STAGE + CYCLE_SAS + DEPLOY_CHUTE + FIRE_ESCAPE)
# the sim returns a refusal sentence; map it back to its stable code so strings.py can word it
_WARP_CODES = {text: code for code, text in WARP_REFUSALS.items()}


class FlightControls:
    """Turns pygame input into requests on a FlightScene."""

    def __init__(self, scene: "FlightScene") -> None:
        self.scene = scene

    @property
    def bindings(self) -> input_bindings.Bindings:
        """The run's bindings (the defaults for a stand-in scene with no App)."""
        return input_bindings.of(getattr(self.scene, "app", None))

    # ------------------------------------------------------------------ events
    def handle_event(self, event: pygame.event.Event) -> None:
        """A pygame event from the App: key presses and the mouse wheel."""
        if event.type == pygame.MOUSEWHEEL:
            self.scene.cam.zoom_by(float(getattr(event, "precise_y", event.y)))
            return
        action = self.bindings.pressed(event, "flight")
        if action is not None:
            self.act(action)

    def key_down(self, key: int) -> None:
        """One key press. Public so tools and tests can press keys without a window."""
        action = self.bindings.key_action(key, "flight")
        if action is not None:
            self.act(action)

    def act(self, action: str) -> None:
        """Carry out one flight action (a "flight" action of game/input/actions.py)."""
        scene = self.scene
        v = scene.world.vessel
        if action in actions.PILOT:
            scene.take_over()
        if action == "full_throttle":
            scene.throttle = throttle_cap(scene)
        elif action == "cut_engine":
            scene.throttle = 0.0
        elif action == "stage":
            self.launch_or_stage()
        elif action == "sas":
            modes = tuning.SAS_CYCLE
            v.sas_mode = modes[(modes.index(v.sas_mode) + 1) % len(modes)] if v.sas_mode in modes else modes[0]
            say(scene, "steering", strings.SAS_MODE.get(v.sas_mode, v.sas_mode), "info", 2.0)
            scene.audio.play("click")
        elif action == "warp_faster":
            self.warp(+1)
        elif action == "warp_slower":
            self.warp(-1)
        elif action == "map":
            scene.cam.toggle_map()
            scene.audio.play("click")
        elif action == "restart":
            scene.restart()
        elif action == "hide_hud":
            scene.hud_visible = not scene.hud_visible
            if not scene.hud_visible:
                scene.hud.clear_toasts()
                scene.hud_note = tuning.HUD_HIDDEN_NOTE_SECONDS     # one line says how to get it back
            else:
                scene.hud_note = 0.0
        elif action == "hide_hints":
            scene.toggle_hints()
        elif action == "to_workshop":
            scene.to_workshop()
        elif action == "parachute":
            self.parachute()
        elif action == "escape_tower":
            self.escape()

    # ----------------------------------------------------------------- actions
    def launch_or_stage(self) -> None:
        """Space: on the ground with the engine idle it lights the engine; otherwise it fires a decoupler."""
        scene = self.scene
        world = scene.world
        if world.vessel.destroyed:
            return
        if world.situation() == "landed" and scene.throttle < 0.05:
            scene.throttle = throttle_cap(scene)      # the sim reports the liftoff when thrust beats weight
        elif world.stage():
            pass                                      # the "staged" event does the rest
        else:
            say(scene, "stage_none", strings.NOTHING_TO_STAGE, "info", 2.0)
            scene.audio.play("error")

    def parachute(self) -> None:
        """C: open the parachute now if falling through air, otherwise arm it (the sim decides which). An
        opening is heard from its "chute_open" event (flight_effects); arming clicks; a tear or no chute errs."""
        scene = self.scene
        world = scene.world
        safe = world.chute_safe_speed()
        result = world.deploy_parachutes()
        say(scene, f"chute_{result}", strings.CHUTE_RESULT.get(result, ""), "warn" if result in ("torn", "none") else "info",
            2.5)
        if result == "torn" and safe != float("inf"):
            say(scene, "chute_torn", strings.CHUTE_TORN_HINT.format(speed=safe), "info", 4.0)
        if result in ("torn", "none"):
            scene.audio.play("error")
        elif result == "armed":
            scene.audio.play("click")

    def escape(self) -> None:
        """E: fire the escape tower; the "escape_fired" event does the rest (particles, sound)."""
        scene = self.scene
        if scene.world.fire_escape():
            scene.throttle = 0.0                          # the pod has no engine; the stack it left is debris
            say(scene, "escape_fired", strings.ESCAPE_FIRED, "warn", 2.5)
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
        """Read what acts while held: steering, throttle and zoom. A key is all or nothing; a pad's stick or
        trigger counts by how far it is pushed (Bindings.amount), so a light touch steers and throttles
        gently. A pad pilot input past its dead zone takes over from the autopilot, as a key press does."""
        scene = self.scene
        b = self.bindings
        amount = b.amount
        if _story_locked(scene):
            # a story's cutscene (the crew flying, a countdown, a flight that is over, the hint card): the
            # pilot's hands are off, held keys and sticks too, so nothing new happens while the story talks
            scene.steer = 0.0
            scene.cam.zoom_input = amount("zoom_in") - amount("zoom_out")    # looking about is still fine
            return
        # positive = counter-clockwise = nose to the left (the stick leaning left steers left)
        scene.steer = max(-1.0, min(1.0, amount("steer_left") - amount("steer_right")))
        net = amount("throttle_up") - amount("throttle_down")
        if abs(net) > 1e-9:
            # slower near zero: a lander hovers over a moon at 5 to 15 % throttle, a few frames of W otherwise;
            # a trigger moves it at a rate set by how hard it is pulled
            rate = tuning.THROTTLE_RATE * max(tuning.THROTTLE_FINE_FLOOR, scene.throttle)
            scene.throttle = max(0.0, min(throttle_cap(scene), scene.throttle + rate * dt * net))
        scene.cam.zoom_input = amount("zoom_in") - amount("zoom_out")
        if getattr(scene, "autopilot", None) is not None and _pad_flying(b) and not _crew_flying(scene):
            scene.take_over()


def throttle_cap(scene) -> float:
    """The most the pilot's keys open the throttle, 0..1: a story flight's Flight.max_throttle (Warm Ground's
    climb, 25 %), else all of it."""
    flight = getattr(getattr(scene, "director", None), "flight", None)
    cap = getattr(flight, "max_throttle", None)
    return 1.0 if not isinstance(cap, (int, float)) else max(0.0, min(1.0, float(cap)))


def _crew_flying(scene) -> bool:
    """Is a story's crew flying (or counting down)? Their autopilot is not the player's to take over: the
    director keeps the pilot keys from them then (StoryDirector.handle_event), and so the stick too."""
    d = getattr(scene, "director", None)
    return d is not None and (bool(getattr(d, "watched", False)) or getattr(d, "phase", "") == "countdown")


def _story_locked(scene) -> bool:
    """Is a story flight in a cutscene, where the pilot must not fly? The crew flying (watched), the
    countdown, the flight over and the next scene coming (leaving), and the hint card (failed). The
    director already eats the pilot keys' presses then (StoryDirector.handle_event); this stops held
    keys and sticks."""
    d = getattr(scene, "director", None)
    if d is None:
        return False
    return bool(getattr(d, "watched", False)) or getattr(d, "phase", "") in ("countdown", "leaving", "failed")


def _pad_flying(b: input_bindings.Bindings) -> bool:
    """Is a pad's held pilot input (a stick steering, a trigger on the throttle) past its dead zone now?"""
    pad = b.pad
    if pad is None:
        return False
    held = [a for a in actions.PILOT if a in actions.HELD]
    for family, state in pad.pads():
        table = actions.table_for(family)
        for action in held:
            if any(state.value(inp) > 0.0 for inp in b.tables[table].get(action, ())):
                return True
    return False
