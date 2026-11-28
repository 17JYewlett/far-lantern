"""Bindings: which keys and pad buttons do which action, for this run.

    b = bindings.of(app)                    the run's table (app.session.bindings), or the defaults
    b.pressed(event, "flight") -> "stage"   the action this event presses in a context, or None
    b.held("throttle_up") -> bool           held now, on the keyboard or (Stage 7.5b) any pad
    b.amount("throttle_up") -> 0..1         how hard: a key is 0 or 1, a stick or trigger how far
    b.cap("stage", "keyboard") -> "Space"   the key cap to draw ("pad:south" on a pad)
    b.swap_caps(strings.HINTS_FLIGHT, "flight", device)    a hint list with the caps to draw
    b.rebind(action, device, input)         change one control (a clash swaps); to_dict / from_dict

One table per device: "keyboard" (pygame key codes), "playstation" and "xbox"
(pad input names, defaults.py); any other pad reads the Xbox table. Every
call reads the table as it is now, so a rebind shows at once.

`held` calls pygame.key.get_pressed() on every call and indexes it by key, so
a script's stand-in for get_pressed (tools/smoke.py, AGENTS.md section 7) keeps
working. Posted KEYDOWN events reach `pressed` as they are.

Pads (Stage 7.5b) plug in through `pad`, an object with two methods (PadSource
below): `pads()` gives (family, state) for each connected pad, where
`state.value(input)` is 0..1 past the dead zone; `press_of(event)` turns a pad
event into the (family, input) it freshly presses, or None. With no `pad`
only the keyboard is read.
"""
from __future__ import annotations

from typing import Any, Iterable, Protocol, Sequence

import pygame

from game.input import actions, defaults

Input = Any                      # a pygame key code (keyboard) or a pad input name ("south")
Hint = tuple[str, str]           # (key cap, what it does): the shape of strings.HINTS_FLIGHT
SAVE_VERSION = 1
PICTURES = ("auto", "playstation", "xbox")     # the Controls page's "Button pictures" choice
CAP_JOIN = "  "                                # a two-key cap ("A  D")
# a pad action pair on one stick is drawn as the whole stick
_STICK_PAIRS = {("lstick_left", "lstick_right"): "lstick", ("lstick_up", "lstick_down"): "lstick",
                ("rstick_left", "rstick_right"): "rstick", ("rstick_up", "rstick_down"): "rstick"}


class PadSource(Protocol):
    """What the pads give the bindings (Stage 7.5b, game/input/pad.py)."""

    def pads(self) -> Iterable[tuple[str, Any]]: ...

    def press_of(self, event: Any) -> tuple[str, str] | None: ...


class Bindings:
    """The controls for one run: a table per device, read every time it is asked."""

    def __init__(self, keyboard: dict | None = None, playstation: dict | None = None, xbox: dict | None = None,
                 pictures: str = "auto") -> None:
        self.tables: dict[str, dict[str, tuple]] = {
            "keyboard": dict(defaults.KEYBOARD), "playstation": dict(defaults.PAD), "xbox": dict(defaults.PAD)}
        for table, rows in (("keyboard", keyboard), ("playstation", playstation), ("xbox", xbox)):
            for action, inputs in (rows or {}).items():
                self.tables[table][action] = tuple(inputs)
        self.pictures = pictures if pictures in PICTURES else "auto"
        self.pad: PadSource | None = None
        self._index: dict[tuple[str, str], dict] = {}
        self._reindex()

    def _reindex(self) -> None:
        """Input -> action, per (table, context). The first action in a context to claim an input has it."""
        self._index = {}
        for table, rows in self.tables.items():
            for context, acts in actions.ACTIONS.items():
                found: dict = {}
                for action in acts:
                    for inp in rows.get(action, ()):
                        found.setdefault(inp, action)
                self._index[(table, context)] = found

    # ------------------------------------------------------------------ reading
    def inputs(self, action: str, device: str = "keyboard") -> tuple:
        """The action's inputs on a device (key codes, or pad input names); () when not set."""
        return self.tables[actions.table_for(device)].get(action, ())

    def keys(self, action: str) -> tuple[int, ...]:
        """The action's keyboard keys, first the one on its cap."""
        return self.tables["keyboard"].get(action, ())

    def context_keys(self, context: str) -> dict[str, tuple[int, ...]]:
        """Every action of a context with its keys: what a UI that takes keys as data is given."""
        return {action: self.keys(action) for action in actions.ACTIONS[context]}

    def key_action(self, key: int, context: str) -> str | None:
        """The action a key presses in a context, or None."""
        return self._index[("keyboard", context)].get(key)

    def pressed(self, event: Any, context: str) -> str | None:
        """The action this event presses in a context, or None: a KEYDOWN, or a pad's fresh press."""
        if event.type == pygame.KEYDOWN:
            return self.key_action(event.key, context)
        if self.pad is not None:
            hit = self.pad.press_of(event)
            if hit is not None:
                family, inp = hit
                return self._index[(actions.table_for(family), context)].get(inp)
        return None

    def held(self, action: str) -> bool:
        """Is the action held now, on the keyboard or any pad?"""
        return self.amount(action) > 0.0

    def amount(self, action: str) -> float:
        """How hard the action is held now, 0..1: a key is all or nothing; a stick or trigger is how far."""
        pressed = pygame.key.get_pressed()
        if any(pressed[k] for k in self.tables["keyboard"].get(action, ())):
            return 1.0
        best = 0.0
        if self.pad is not None:
            for family, state in self.pad.pads():
                for inp in self.tables[actions.table_for(family)].get(action, ()):
                    best = max(best, float(state.value(inp)))
        return min(1.0, best)

    # --------------------------------------------------------------------- caps
    def cap(self, action: str, device: str = "keyboard") -> str:
        """The cap to draw for an action: a key's name ("Space", "A", "F1"), a button picture's id
        ("pad:south"), or "" when it is not set on that device."""
        inputs = self.inputs(action, device)
        if not inputs:
            return ""
        return key_cap(inputs[0]) if actions.table_for(device) == "keyboard" else "pad:" + str(inputs[0])

    def caps(self, acts: Sequence[str], device: str = "keyboard") -> str:
        """The cap for one or more actions ("A  D"); a pad pair on one stick is the whole stick."""
        parts = [self.cap(a, device) for a in acts]
        if len(parts) == 2 and all(p.startswith("pad:") for p in parts):
            stick = _STICK_PAIRS.get((parts[0][4:], parts[1][4:]))
            if stick is not None:
                return "pad:" + stick
        return CAP_JOIN.join(p for p in parts if p)

    def swap_cap(self, hint: Hint, context: str, device: str = "keyboard") -> Hint | None:
        """One (default cap, words) with the cap to draw now. A cap that names no action is kept as it is
        (an App key such as "Esc"); one whose actions are not set on this device gives None."""
        cap, words = hint
        acts = defaults.CAP_ACTIONS.get(context, {}).get(cap)
        if not acts:
            return hint
        now = self.caps(acts, device)
        return (now, words) if now else None

    def swap_caps(self, hints: Iterable[Hint], context: str, device: str = "keyboard") -> list[Hint]:
        """A hint list (strings.HINTS_FLIGHT and the like) with the caps to draw; unset rows are left out."""
        out = []
        for hint in hints:
            now = self.swap_cap(hint, context, device)
            if now is not None:
                out.append(now)
        return out

    # ----------------------------------------------------------------- changing
    def rebind(self, action: str, device: str, new: Input) -> str | None:
        """Make `new` the action's first input on this device (the one on its cap); its other inputs stay.
        If another action of the same context had `new`, it takes the old first input instead (the two
        swap; if this action had none, the other is left without `new`) and its id is returned; otherwise
        None. ValueError for an unknown or fixed action, an input
        that is not one, or an App input (Esc, F3, F12, the pad's Options / Menu and Home)."""
        table = actions.table_for(device)
        if action not in actions.CONTEXT_OF or action in actions.FIXED:
            raise ValueError(f"{action!r} cannot be changed")
        if not _valid(table, new) or _reserved(table, new):
            raise ValueError(f"{new!r} cannot be bound on {table}")
        rows = self.tables[table]
        old = rows.get(action, ())
        if old and old[0] == new:
            return None
        other = self._index[(table, actions.CONTEXT_OF[action])].get(new)
        first = old[0] if old else None
        rows[action] = (new,) + tuple(i for i in old[1:] if i != new)
        swapped = None
        if other is not None and other != action:
            moved = [first if i == new else i for i in rows[other]] if first is not None else \
                [i for i in rows[other] if i != new]
            rows[other] = tuple(dict.fromkeys(moved))
            swapped = other
        self._reindex()
        return swapped

    def reset(self, device: str | None = None) -> None:
        """Back to the default controls: one device's table, or all of them."""
        tables = [actions.table_for(device)] if device is not None else list(self.tables)
        for table in tables:
            self.tables[table] = dict(defaults.KEYBOARD if table == "keyboard" else defaults.PAD)
        self._reindex()

    # -------------------------------------------------------------------- saves
    def to_dict(self) -> dict:
        """What saves/controls.json holds (Stage 7.5c): only the rows that differ from the defaults, so a
        later build's new defaults still reach a player who never changed that control."""
        out: dict = {"version": SAVE_VERSION}
        for table, rows in self.tables.items():
            base = defaults.KEYBOARD if table == "keyboard" else defaults.PAD
            out[table] = {action: [key_token(i) if table == "keyboard" else i for i in inputs]
                          for action, inputs in rows.items() if inputs != base.get(action, ())}
        out["pictures"] = self.pictures
        return out

    @classmethod
    def from_dict(cls, data: Any) -> "Bindings":
        """Read a saved table leniently: an unknown action, a fixed one, an empty or bad row, or an App
        input is dropped and its default kept; a context whose rows clash keeps its defaults."""
        b = cls()
        if not isinstance(data, dict):
            return b
        for table in actions.DEVICES:
            rows = data.get(table)
            if not isinstance(rows, dict):
                continue
            for action, raw in rows.items():
                if action not in actions.CONTEXT_OF or action in actions.FIXED or not isinstance(raw, list):
                    continue
                inputs = [key_from_token(i) for i in raw] if table == "keyboard" else list(raw)
                if not inputs or any(not _valid(table, i) or _reserved(table, i) for i in inputs):
                    continue
                b.tables[table][action] = tuple(dict.fromkeys(inputs))
            b._drop_clashes(table)
        pictures = data.get("pictures")
        b.pictures = pictures if pictures in PICTURES else "auto"
        b._reindex()
        return b

    def _drop_clashes(self, table: str) -> None:
        base = defaults.KEYBOARD if table == "keyboard" else defaults.PAD
        rows = self.tables[table]
        for acts in actions.ACTIONS.values():
            seen = [i for a in acts for i in rows.get(a, ())]
            if len(seen) != len(set(seen)):
                for a in acts:
                    rows[a] = base.get(a, ())


_shared: Bindings | None = None


def of(app: Any) -> Bindings:
    """The run's bindings (app.session.bindings); the default table when there is no session (a test's
    stand-in scene). The shared default is read-only by agreement: never rebind it."""
    found = getattr(getattr(app, "session", None), "bindings", None)
    if isinstance(found, Bindings):
        return found
    global _shared
    if _shared is None:
        _shared = Bindings()
    return _shared


def _valid(table: str, inp: Input) -> bool:
    if table == "keyboard":
        return isinstance(inp, int) and not isinstance(inp, bool) and inp > 0
    return isinstance(inp, str) and inp in defaults.PAD_INPUTS


def _reserved(table: str, inp: Input) -> bool:
    return inp in (defaults.RESERVED_KEYS if table == "keyboard" else defaults.RESERVED_PAD)


# --------------------------------------------------------------------------
# Key names: the cap the player reads, a longer name for tables, a token for save files
# --------------------------------------------------------------------------
_CAPS: dict[int, str] = {
    pygame.K_SPACE: "Space", pygame.K_RETURN: "Enter", pygame.K_KP_ENTER: "Enter", pygame.K_TAB: "Tab",
    pygame.K_BACKSPACE: "Backspace", pygame.K_ESCAPE: "Esc", pygame.K_DELETE: "Del", pygame.K_INSERT: "Ins",
    pygame.K_HOME: "Home", pygame.K_END: "End", pygame.K_PAGEUP: "PgUp", pygame.K_PAGEDOWN: "PgDn",
    pygame.K_LEFT: "Left", pygame.K_RIGHT: "Right", pygame.K_UP: "Up", pygame.K_DOWN: "Down",
    pygame.K_LSHIFT: "Shift", pygame.K_RSHIFT: "Shift", pygame.K_LCTRL: "Ctrl", pygame.K_RCTRL: "Ctrl",
    pygame.K_LALT: "Alt", pygame.K_RALT: "Alt",
    **{getattr(pygame, f"K_F{n}"): f"F{n}" for n in range(1, 13)},
    **{getattr(pygame, f"K_KP{n}"): str(n) for n in range(10)},
    pygame.K_KP_PLUS: "+", pygame.K_KP_MINUS: "-", pygame.K_KP_MULTIPLY: "*", pygame.K_KP_DIVIDE: "/",
    pygame.K_KP_PERIOD: ".",
}
_NAMES: dict[int, str] = {
    pygame.K_KP_ENTER: "keypad Enter", pygame.K_KP_PLUS: "keypad +", pygame.K_KP_MINUS: "keypad -",
    pygame.K_KP_MULTIPLY: "keypad *", pygame.K_KP_DIVIDE: "keypad /", pygame.K_KP_PERIOD: "keypad .",
    **{getattr(pygame, f"K_KP{n}"): f"keypad {n}" for n in range(10)},
    pygame.K_LSHIFT: "Left Shift", pygame.K_RSHIFT: "Right Shift",
    pygame.K_LCTRL: "Left Ctrl", pygame.K_RCTRL: "Right Ctrl", pygame.K_LALT: "Left Alt", pygame.K_RALT: "Right Alt",
}
_FROM_CAP: dict[str, int] = {}
for _code, _cap in _CAPS.items():
    _FROM_CAP.setdefault(_cap, _code)          # "Enter" is the main Enter, "Shift" the left Shift
_TOKENS: dict[int, str] | None = None


def key_cap(key: int) -> str:
    """The short name printed on a key cap: "Space", "A", ",", "F1", "Enter"."""
    if key in _CAPS:
        return _CAPS[key]
    if 32 < key < 127:
        return chr(key).upper()
    try:
        name = pygame.key.name(key)
    except pygame.error:                       # pygame.key.name needs the video system
        name = ""
    return name.title() if name else key_token(key).upper()


def key_name(key: int) -> str:
    """A key's name for a table of controls, telling the keypad and the left and right keys apart."""
    return _NAMES.get(key) or key_cap(key)


def key_for_cap(cap: str) -> int | None:
    """The key a one-key cap names ("Space" -> K_SPACE, "A" -> K_a, "1" -> the number row's 1), or None."""
    if len(cap) == 1 and 32 < ord(cap) < 127:
        return ord(cap.lower())                # a printable key's code is its character (never the keypad's)
    return _FROM_CAP.get(cap)


def key_token(key: int) -> str:
    """A key's stable name in a save file: the pygame constant without its K_ ("space", "a", "kp_enter")."""
    global _TOKENS
    if _TOKENS is None:
        _TOKENS = {}
        for name in sorted(dir(pygame)):
            value = getattr(pygame, name)
            if name.startswith("K_") and isinstance(value, int):
                _TOKENS.setdefault(value, name[2:].lower())
    return _TOKENS.get(key, str(key))


def key_from_token(token: Any) -> int | None:
    """The key a save file names (key_token's name, or a bare key code), or None."""
    if isinstance(token, int) and not isinstance(token, bool):
        return token
    if not isinstance(token, str) or not token:
        return None
    if token.isdigit() and len(token) > 1:
        return int(token)
    for name in (f"K_{token}", f"K_{token.upper()}", f"K_{token.lower()}"):
        value = getattr(pygame, name, None)
        if isinstance(value, int):
            return value
    return None
