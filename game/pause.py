"""Pause: the first Esc (or a pad's Options / Menu) in a flight holds the game, and so does leaving the window.

    app.pause = Pause(*wanted(app.options))       the App makes one (game/app.py)
    app.paused                                    is the game held now?
    app.pause.hold(app) / release(app)            hold the flight / let it go on
    app.pause.handle_event(app, event)            an event while held (the App sends nothing to the scene)
    app.pause.window_event(app, event)            the window was left or came back
    app.pause.update(app, dt)                     a held frame (App.step, in place of scene.update)
    app.pause.draw(app, ui)                       the plate (the renderer's ui_hook, after the now-playing notice)

What holds. Only a flight can be held (`PAUSABLE`: free flight and a story's
flight): the workshop and the talking scenes keep the old Esc rule, since no
clock runs there. A free flight whose report card is up is not held either: the
card is already a stop, with its own keys. While held the App skips
`scene.update`, so the world, the session's clock and a story's clock all wait;
the scene still draws, so the frozen world stays on screen, and the sound
engine is told `AudioState(paused=True)` (the engine's roar fades, DUCK_PAUSED).
The engine's one-shots wait with the world (a leak's hiss, the escape tower's
rush: game/pause_sound.py) and go on when it does; fly again, the workshop or
the menu lets them fade instead. The music plays on. `update` lets the HUD's
toasts finish sliding in or peeling off (`Hud.settle`) without spending their
reading time, so none stays cut in half and a note that comes while held (a
pad plugged in) shows; the now-playing notice is held the same way (App).

What a press does while held (looked up as the "flight_card" actions, so the
plate's caps, the keys and the pad's buttons agree):

    card_again (R, Triangle / Y)        fly again: free flight's restart(), or the story director's retry()
                                        (not while the crew fly, nor once the flight is leaving)
    card_workshop (B, Circle / B)       the workshop (free flight only)
    any other key or button             carry on
    Esc, Options / Menu                 the menu (the App: a story run is saved and the picker opens)
    a click on one of the plate's rows  what the row says; a click anywhere else, a stick, a trigger, the wheel,
                                        a modifier key on its own: nothing

Each of these lets go of the pause and is used up, so the Space that carries on
does not also stage. F3 and F12 keep their meaning; the pads and the last
device still see every event, so the plate's pictures follow the device.

Leaving the window (focus lost, minimised) holds a flight and pauses every
sound and the music (`pygame.mixer.pause`, `pygame.mixer.music.pause`), and no
new sound starts while it is away (the engine's master volume is 0: a talking
scene's murmur types on in silence); coming back lets the sound go on (a
flight still held keeps its one-shots waiting), and the game waits for a key.

The plate is placed when the pause starts, clear of `avoid` (the HUD's pieces
and toasts, the reserved panels, the now-playing notice, the rocket), and
placed again whenever one of those comes into its place (a toast that comes
up while held); never because one went away. With no spot clear of them all
(1024x576, the title card up) it covers what it must, but never a toast
(`toasts`: "High enough! X now" is read through the pause) while a spot
clear of the toasts is left. Free flight's step call-out is
not drawn while held (FlightScene._draw_opening_hint): the plate's rows say
what to do, and at 1024x576 there is no spot clear of it and the HUD both.

Who it is on for (`wanted`): config.PAUSE off, nobody (Esc offers the menu
with a note, as before). Otherwise a person playing; a scripted run (hidden, or
a fixed number of frames) only when it asks, `AppOptions(pause=True)` for Esc
and `AppOptions(pause_away=True)` for the window, so every smoke stays
repeatable. Numbers: none (the plate's are in game/ui/pause_plate.py); words:
strings.PAUSE_TITLE, PAUSE_ROWS.
"""
from __future__ import annotations

from typing import Any

import pygame

from game import config
from game.content import strings
from game.input import bindings as input_bindings
from game.input import device as input_device
from game.input.pad import BUTTONS as PAD_BUTTONS
from game.pause_sound import HeldSound
from game.ui import kit, pause_plate, style

PAUSABLE = ("flight", "story_flight")        # the scenes a pause can hold
CARD_CONTEXT = "flight_card"                 # the actions a press is looked up in while held
CHOICE_OF = {"card_again": "again", "card_workshop": "workshop"}     # any other press carries on
ESC_CAP = "Esc"                              # the menu row's cap; a pad shows its Options / Menu button
PAD_ESC = "pad:start"
VESSEL_CLEAR = 6                             # logical pixels the plate keeps from the rocket
DRAWN_ALPHA = 127                            # a UI pixel more opaque than this counts as drawn (drawn())

AWAY = frozenset({pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED})
BACK = frozenset({pygame.WINDOWFOCUSGAINED, pygame.WINDOWRESTORED})
WINDOW_EVENTS = AWAY | BACK
MODIFIER_KEYS = frozenset({pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LALT,
                           pygame.K_RALT, pygame.K_LMETA, pygame.K_RMETA, pygame.K_LGUI, pygame.K_RGUI,
                           pygame.K_CAPSLOCK, pygame.K_NUMLOCK, pygame.K_MODE})
SYSTEM_MODS = pygame.KMOD_CTRL | pygame.KMOD_META | pygame.KMOD_GUI      # a shortcut for the system, not the game


def wanted(options: Any) -> tuple[bool, bool]:
    """(Esc pauses, leaving the window pauses) for a run's AppOptions."""
    if not getattr(config, "PAUSE", True):
        return False, False
    scripted = bool(getattr(options, "scripted", False))
    esc = getattr(options, "pause", None)
    away = getattr(options, "pause_away", None)
    return (not scripted if esc is None else bool(esc)), (not scripted if away is None else bool(away))


class Pause:
    """Whether the game is held, and the plate it shows."""

    def __init__(self, on: bool = True, away: bool = True) -> None:
        self.on = bool(on)              # Esc / Options pauses a flight
        self.away = bool(away)          # leaving the window pauses a flight and the sound
        self.held = False               # the game is held now
        self.sound_held = False         # the mixer was paused because the window was left
        self.sound = HeldSound()        # a held flight's one-shots, and the master volume while away
        self.plate: pause_plate.Plate | None = None      # the plate last drawn (for clicks)
        self._k = 1
        self._spot: tuple | None = None     # (layout key, top-left, the rects it was placed clear of) for this pause

    # ------------------------------------------------------------------ rules
    @staticmethod
    def can_hold(app: Any) -> bool:
        """Is there a flight to hold? (Not with free flight's report card up: the card is already a stop.)"""
        scene = getattr(app, "scene", None)
        if scene is None or getattr(app, "scene_name", "") not in PAUSABLE:
            return False
        report = getattr(scene, "report", None)
        return not (getattr(scene, "director", None) is None and getattr(report, "showing", False))

    @staticmethod
    def choices(app: Any) -> list[str]:
        """The rows the plate offers now, in order (strings.PAUSE_ROWS' ids)."""
        scene = getattr(app, "scene", None)
        director = getattr(scene, "director", None)
        out = ["carry_on"]
        if director is not None:
            if not getattr(director, "watched", False) and getattr(director, "phase", "") != "leaving" \
                    and callable(getattr(director, "retry", None)):
                out.append("again")
        else:
            if callable(getattr(scene, "restart", None)):
                out.append("again")
            has_scene = getattr(app, "has_scene", None)
            if callable(getattr(scene, "to_workshop", None)) and (has_scene is None or has_scene("build")):
                out.append("workshop")
        out.append("menu")
        return out

    def rows(self, app: Any) -> list[pause_plate.Row]:
        """The plate's rows with the caps of the device in use."""
        device = input_device.of(app)
        out = []
        for rid in self.choices(app):
            cap, words = strings.PAUSE_ROWS[rid]
            if cap == ESC_CAP:
                now = (input_device.picture(PAD_ESC, device) if device != input_device.KEYBOARD else cap, words)
            else:
                now = input_device.swap_cap(app, (cap, words), CARD_CONTEXT) or (cap, words)
            out.append((rid, now[0], now[1]))
        return out

    # ---------------------------------------------------------------- holding
    def hold(self, app: Any, sound: bool = True) -> bool:
        """Hold the flight. False when there is nothing to hold."""
        if self.held:
            return True
        if not self.can_hold(app):
            return False
        self.held = True
        self.plate, self._spot = None, None
        self.sound.hold_shots()                 # a hiss or a rush waits with the world (the click still plays)
        if sound:
            _play(app, "click", 0.5)
        return True

    def release(self, app: Any = None, sound: bool = False, resume: bool = True) -> None:
        """Let the game go on (App.switch calls this too). `resume` False: the held one-shots fade out
        instead of going on (fly again, the workshop: their flight is left)."""
        if not self.held:
            return
        self.held = False
        self.plate, self._spot = None, None
        self.sound.release_shots(resume)
        if sound and app is not None:
            _play(app, "click", 0.4)

    def update(self, app: Any, dt: float) -> None:
        """A held frame (App.step calls it in place of scene.update): the HUD's toasts finish sliding in or
        peeling off, but spend no reading time (Hud.settle)."""
        settle = getattr(getattr(getattr(app, "scene", None), "hud", None), "settle", None)
        if callable(settle):
            settle(dt)

    def choose(self, app: Any, choice: str) -> None:
        """Do one of the plate's rows."""
        if choice not in self.choices(app):
            choice = "carry_on"
        if choice == "menu":
            app.escape()                      # held: the App goes to the menu (and the switch lets go)
            return
        self.release(app, sound=choice == "carry_on", resume=choice == "carry_on")
        scene = app.scene
        if choice == "again":
            director = getattr(scene, "director", None)
            if director is not None:
                director.retry()
            else:
                scene.restart()
        elif choice == "workshop":
            scene.to_workshop()

    # ----------------------------------------------------------------- events
    def handle_event(self, app: Any, event: pygame.event.Event) -> None:
        """An event while held (the App keeps Esc, F3, F12 and QUIT, and sends nothing to the scene)."""
        kind = event.type
        if kind == pygame.MOUSEBUTTONDOWN:
            if getattr(event, "button", 0) == 1 and self.plate is not None:
                x, y = event.pos
                row = self.plate.row_at(int(x) // self._k, int(y) // self._k)
                if row is not None:
                    self.choose(app, row)
            return
        if kind == pygame.KEYDOWN:
            if event.key in MODIFIER_KEYS or getattr(event, "mod", 0) & SYSTEM_MODS:
                return
        elif kind == pygame.CONTROLLERBUTTONDOWN:
            pads = getattr(app, "pads", None)
            if pads is None or not pads.enabled or pads.press_of(event) is None:
                return                        # no pads read, or a button held through the pause
            if PAD_BUTTONS.get(event.button) == "guide":
                return
        else:
            return
        action = input_bindings.of(app).pressed(event, CARD_CONTEXT)
        self.choose(app, CHOICE_OF.get(action or "", "carry_on"))

    def window_event(self, app: Any, event: pygame.event.Event) -> None:
        """The window was left (hold the flight and the sound) or came back (the sound goes on)."""
        if not self.away:
            return
        if event.type in AWAY:
            self.hold(app, sound=False)
            self._hold_sound(app)
        elif event.type in BACK:
            self._release_sound(app)

    def _hold_sound(self, app: Any = None) -> None:
        if self.sound_held:
            return
        try:
            if pygame.mixer.get_init() is not None:
                pygame.mixer.pause()
                pygame.mixer.music.pause()
                self.sound_held = True
        except Exception:  # noqa: BLE001 - sound must never stop the game
            pass
        if self.sound_held:
            self.sound.mute(getattr(app, "audio", None))     # nothing new starts while away (a murmur's chirps)

    def _release_sound(self, app: Any = None) -> None:
        if not self.sound_held:
            return
        self.sound_held = False
        try:
            if pygame.mixer.get_init() is not None:
                pygame.mixer.unpause()
                pygame.mixer.music.unpause()
        except Exception:  # noqa: BLE001
            pass
        self.sound.unmute(getattr(app, "audio", None))
        self.sound.after_unpause()                           # a flight still held: its one-shots wait on

    # ------------------------------------------------------------------- draw
    def draw(self, app: Any, ui: pygame.Surface) -> None:
        """The plate, over everything the scene drew (and the now-playing notice)."""
        if not self.held:
            return
        k = kit.k_for(ui.get_size())
        lw, lh = ui.get_width() // k, ui.get_height() // k
        title = strings.PAUSE_TITLE
        rows = self.rows(app)
        w, h = pause_plate.plate_size(title, rows)
        key = (w, h, lw, lh)
        known = avoid(app, k)
        if self._moves(key, w, h, known):
            e = style.HUD_EDGE
            bounds = pygame.Rect(e, e, lw - 2 * e, lh - 2 * e)
            self._spot = (key, pause_plate.place((w, h), bounds, known, gap=style.HUD_GAP,
                                                 prefer=drawn(ui, k, known), keep=toasts(app)), known)
        x, y = self._spot[1]
        self._k = k
        self.plate = pause_plate.draw(ui, x, y, title, rows, k)

    def _moves(self, key: tuple, w: int, h: int, known: list[pygame.Rect]) -> bool:
        """Is the plate placed (again) this frame? When the pause starts or its size changes, and when something
        it keeps clear of has come into its place (a toast up while held); not for the same rects twice (with
        nowhere clear it stays where it covers least), and never because something went away."""
        if self._spot is None or self._spot[0] != key:
            return True
        _, (x, y), placed_by = self._spot
        return known != placed_by and pygame.Rect(x, y, w, h).collidelist(known) >= 0


def avoid(app: Any, k: int) -> list[pygame.Rect]:
    """Logical rects the plate keeps clear of: the HUD's pieces and what other layers reserved on it (the
    story's panels and call-outs, the now-playing notice), the notice itself, and the rocket (with VESSEL_CLEAR
    round it). The plate keeps style.HUD_GAP from each when there is room (pause_plate.place's gap)."""
    scene = getattr(app, "scene", None)
    out: list[pygame.Rect] = []
    hud = getattr(scene, "hud", None)
    occupied = getattr(hud, "occupied", None)
    if callable(occupied):
        for r in occupied():
            out.append(_logical(pygame.Rect(r), k))
    shown = getattr(getattr(app, "now_playing", None), "last_rect", None)
    if shown is not None:
        out.append(pygame.Rect(shown))
    try:
        from game.scenes import flight_view
        box = flight_view.vessel_screen_rect(scene.cam.camera, scene.world, scene.icon_anchor, scene.icon_scale)
    except Exception:  # noqa: BLE001 - a scene with no camera or no rocket: nothing to keep clear of
        box = None
    if box is not None:
        out.append(_logical(pygame.Rect(box), k).inflate(2 * VESSEL_CLEAR, 2 * VESSEL_CLEAR))
    return [r for r in out if r.w > 0 and r.h > 0]


def toasts(app: Any) -> list[pygame.Rect]:
    """Logical rects of the HUD's toasts as it last drew them (they are in avoid() too): the plate never covers
    one while a spot clear of them is left (pause_plate.place's keep), not even when nothing is clear of
    everything, as at 1024x576 with the title card up; "High enough! X now" is read through the pause."""
    hud = getattr(getattr(app, "scene", None), "hud", None)
    own = getattr(hud, "toast_rects", None)
    rects = own() if callable(own) else getattr(hud, "_toast_rects", ())
    return [pygame.Rect(r) for r in rects if pygame.Rect(r).w > 0 and pygame.Rect(r).h > 0]


def drawn(ui: pygame.Surface, k: int, known: list[pygame.Rect] = ()) -> list[pygame.Rect]:
    """Logical rects round what is drawn on the UI layer this frame outside the `known` rects (avoid()'s):
    a call-out's leader, a label on the world, which nobody reserves. The plate keeps clear of these where it
    can. Read once a pause, before the plate is drawn."""
    try:
        lw, lh = max(1, ui.get_width() // k), max(1, ui.get_height() // k)
        small = ui if k == 1 else pygame.transform.scale(ui, (lw, lh))   # one sample per K x K block
        mask = pygame.mask.from_surface(small, DRAWN_ALPHA)
        for r in known:
            if r.w > 0 and r.h > 0:
                mask.erase(pygame.mask.Mask(r.size, fill=True), r.topleft)
        return [pygame.Rect(r) for r in mask.get_bounding_rects()]
    except Exception:  # noqa: BLE001 - no surface to read: keep to avoid() alone
        return []


def _logical(r: pygame.Rect, k: int) -> pygame.Rect:
    x0, y0 = r.x // k, r.y // k
    x1, y1 = -(-r.right // k), -(-r.bottom // k)
    return pygame.Rect(x0, y0, max(0, x1 - x0), max(0, y1 - y0))


def _play(app: Any, name: str, volume: float) -> None:
    play = getattr(getattr(app, "audio", None), "play", None)
    if callable(play):
        try:
            play(name, volume)
        except Exception:  # noqa: BLE001
            pass
