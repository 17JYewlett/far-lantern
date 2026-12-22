"""The Controls page: every control in three tabs, Keyboard, PlayStation and Xbox, and changing them.

    app.switch("controls")                   opens on the tab of the device used last
    app.switch("controls", tab="xbox")       ... or on a given tab ("keyboard", "playstation", "xbox")
    page_rows("keyboard")                    the rows a tab lists (game/scenes/controls_rows.py; tests read it)

The lid's small CONTROLS row (key C) opens it, and Esc, B or Backspace goes
back to the lid (`on_escape`: the App quits only from the lid and the picker).
The rows are grouped Flight, Cards, Workshop, Story and Menus; each is a key cap
or a button picture and a line from strings.ACTION_LABELS (the tab's own
pictures: the PlayStation tab shows PlayStation's buttons whatever is plugged
in). The menus' rows, the numbered rows (the sprue's parts, a story's choices,
the lid's kits: the numbers on screen are their keys) and the pad pointer's
stick are shown but fixed. A tab lists the controls it has: the number keys
are the keyboard's, and the pointer and the part steps are a pad's (every
action with a key has a row, so a swap never lands out of sight). The game's
own keys (Esc, F3, F12, and C on the lid) close the Menus group, fixed too.
Then, on the pad tabs, *Button pictures: Auto / PlayStation / Xbox*
(Bindings.pictures, for a pad recognised wrongly) and, last on every
tab, *Reset to defaults*.

Changing a row: pick it (Up / Down, the D-pad or stick, the mouse) and press
Enter or the south button (Cross / A). The row waits for a key, or for a
button on the pad tabs (any connected pad's), for CAPTURE_S seconds; Esc
cancels on the keyboard tab and Options / Menu on a pad tab (both reach
`on_escape`), as does a mouse click. Only the tab's kind of input is taken.
The game's own inputs are refused with a note: F3 and F12 come here instead of
the App while a row waits (`capturing`), and Esc and Options cancel. A key
that another action of the same context has makes the two swap, with a note
(Bindings.rebind); a row with nothing to give back just takes it, and the note
says what the other still has, or that it has none; one that a fixed row has is refused. With no pad plugged
in, the pad tabs can be read and say "Plug in a controller to change these."
Every change is saved at once (Session.save_controls, saves/controls.json) and
shows at once everywhere, since every scene reads the bindings as it draws.

Keys: the "controls" context first (Left / Right or L1 / R1: the tab), then
the "menu" context (Up / Down, Enter, Backspace); 1, 2 and 3 pick a tab by its
number. Words: strings.py ("Controls"); numbers: the table below and
game/ui/style.py (CTL_*). game/ui/controls.py draws the page from a ControlsView.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pygame

from game.audio import AudioState
from game.content import key_words, strings
from game.input import actions, defaults
from game.input import bindings as input_bindings
from game.input import device as input_device
from game.render import Camera, Renderer
from game.scenes import key_text
from game.scenes.base import BaseScene
from game.scenes.controls_rows import (APP_ROWS, GROUP_OF, GROUPS, KEYBOARD_ONLY, PAD_ONLY,  # noqa: F401
                                       SPAN_OF, SPANS, STUCK, TABS, PageRow, owner, page_rows)
from game.ui.controls import ControlsRow, ControlsUI, ControlsView

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
CAPTURE_S = 5.0               # a row waits this long for a key or a button, then gives up
NOTE_S = 4.0                  # a note (what a change did) shows this long
WHEEL_ROWS = 3                # rows the list scrolls per notch of the mouse wheel
# (the rows each tab lists, and which are fixed: game/scenes/controls_rows.py)
# The key strip: (actions whose caps it shows, strings.CONTROLS_HINTS id). "back" shows Esc on the keyboard.
HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("menu_up", "menu_down"), "move"), (("menu_choose",), "change"), (("tab_prev", "tab_next"), "tab"),
    (("menu_back",), "back"),
)


@dataclass
class Capture:
    """A row waiting for a key or a button."""

    row: int
    action: str
    left: float = CAPTURE_S


class ControlsScene(BaseScene):
    """The Controls page."""

    name = "controls"

    # ------------------------------------------------------------------ set-up
    def enter(self, app: Any, tab: str | None = None, seed: int | None = None, design: Any = None,
              **_unused: Any) -> None:
        """tab: the one to open on (default: the device used last); seed and design go back to the lid."""
        super().enter(app)
        self.renderer: Renderer = app.renderer
        self.audio = app.audio
        self.session = app.session
        self.size = (int(app.size[0]), int(app.size[1]))
        self.seed, self.design = seed, design
        self.ui = ControlsUI(self.size)
        self.cam = Camera(size=self.size)
        self.capture: Capture | None = None
        self._note, self._note_age = "", NOTE_S
        if tab not in TABS:
            used = getattr(getattr(app, "tracker", None), "current", None) or input_device.of(app)
            tab = actions.table_for(used)
        self.tab = tab
        self.rows = page_rows(tab)
        self.selected = self._first()
        self.scroll = 0
        self._follow = True                 # keep the chosen row in view (not after the wheel scrolled)

    def notify(self, text: str, kind: str = "info") -> None:
        """A message from the App (a pad plugged in or pulled out), shown in the note."""
        self._say(text)

    @property
    def bindings(self) -> input_bindings.Bindings:
        return input_bindings.of(self.app)

    @property
    def capturing(self) -> bool:
        """A row is waiting for a key: the App hands F3 and F12 here, to be refused, instead of using them."""
        return self.capture is not None

    @property
    def pads_connected(self) -> int:
        return int(getattr(getattr(self.app, "pads", None), "connected", 0) or 0)

    def _first(self) -> int:
        return next((i for i, r in enumerate(self.rows) if r.kind != "head"), 0)

    def _say(self, text: str) -> None:
        text = key_text.fill(self.app, str(text))
        self._note, self._note_age = (text[:1].upper() + text[1:]) if text else "", 0.0

    # ------------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        if self.capture is not None:
            self._capture_event(event)
            return
        t = event.type
        if t == pygame.MOUSEMOTION:
            hit = self.ui.row_at(event.pos)
            if hit is not None and hit != self.selected:
                self.selected, self._follow = hit, False
        elif t == pygame.MOUSEBUTTONDOWN and getattr(event, "button", 0) == 1:
            tab = self.ui.tab_at(event.pos)
            if tab is not None:
                self.set_tab(tab)
                return
            hit = self.ui.row_at(event.pos)
            if hit is not None:
                self.selected, self._follow = hit, False
                self.activate()
        elif t == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - int(getattr(event, "y", 0)) * WHEEL_ROWS)
            self._follow = False
        else:
            b = self.bindings
            action = b.pressed(event, "controls") or b.pressed(event, "menu")
            if action is not None:
                self.act(action)

    def act(self, action: str) -> None:
        """One "controls" or "menu" action (game/input/actions.py)."""
        if action in ("tab_prev", "tab_next"):
            self.set_tab(TABS.index(self.tab) + (1 if action == "tab_next" else -1))
        elif action in ("menu_up", "menu_down"):
            self.move(-1 if action == "menu_up" else 1)
        elif action == "menu_choose":
            self.activate()
        elif action == "menu_back":
            self.leave()
        elif action.startswith("kit_") and action[4:].isdigit() and 1 <= int(action[4:]) <= len(TABS):
            self.set_tab(int(action[4:]) - 1)            # a tab's number is its key

    def on_escape(self) -> bool:
        """Esc (or Options / Menu): cancel a row that is waiting; otherwise back to the lid."""
        if self.capture is not None:
            self.cancel(strings.CONTROLS_CANCELLED)
        else:
            self.leave()
        return True

    def leave(self) -> None:
        """Back to the lid, with its CONTROLS row chosen."""
        if self.app is not None:
            self.audio.play("click")
            self.app.switch("menu", select="controls", seed=self.seed, design=self.design)

    # ---------------------------------------------------------------- the page
    def set_tab(self, index: int) -> None:
        tab = TABS[index % len(TABS)]
        self.capture = None
        if tab != self.tab:
            self.tab = tab
            self.rows = page_rows(tab)
            self.selected, self.scroll, self._follow = self._first(), 0, True
            self.audio.play("click")

    def move(self, step: int) -> None:
        """The next row up or down that is not a heading (round at the ends)."""
        n = len(self.rows)
        i = self.selected
        for _ in range(n):
            i = (i + step) % n
            if self.rows[i].kind != "head":
                break
        self.selected, self._follow = i, True
        self.audio.play("click", 0.5)

    def activate(self) -> None:
        """Do what the chosen row says: change it (wait for a key), the pictures, or reset."""
        row = self.rows[self.selected]
        b = self.bindings
        if row.kind == "pictures":
            pictures = input_bindings.PICTURES
            b.pictures = pictures[(pictures.index(b.pictures) + 1) % len(pictures)]
            self._saved(strings.CONTROLS_PICTURES_SET.format(choice=strings.CONTROLS_PICTURE_CHOICES[b.pictures]))
        elif row.kind == "reset":
            b.reset(self.tab)
            self._saved(strings.CONTROLS_RESET_DONE.format(tab=strings.CONTROLS_TABS[self.tab]))
        elif row.action is None:
            if row.fixed:
                self._say(row.fixed)
        elif self.tab != "keyboard" and self.pads_connected == 0:
            self._say(strings.CONTROLS_NO_PAD)
        else:
            self.capture = Capture(self.selected, row.action)
            self._note_age = NOTE_S
            self.audio.play("click")

    def cancel(self, why: str) -> None:
        self.capture = None
        self._say(why)

    def _capture_event(self, event: pygame.event.Event) -> None:
        """While a row waits: only this tab's kind of input is taken; a mouse click cancels."""
        t = event.type
        if t == pygame.MOUSEBUTTONDOWN:
            self.cancel(strings.CONTROLS_CANCELLED)
            return
        if self.tab == "keyboard":
            if t == pygame.KEYDOWN:
                self.take(event.key)
            return
        pads = getattr(self.app, "pads", None)
        if pads is None or t not in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERAXISMOTION):
            return
        hit = pads.press_of(event)
        if hit is not None:
            self.take(hit[1])

    def take(self, inp: Any) -> bool:
        """The waiting row's new key (a key code) or button (a pad input name). True if it was bound."""
        cap = self.capture
        if cap is None:
            return False
        b = self.bindings
        reserved = defaults.RESERVED_KEYS if self.tab == "keyboard" else defaults.RESERVED_PAD
        if inp in reserved:
            self._say(strings.CONTROLS_RESERVED.format(key=self.word(inp)))
            return False
        context = actions.context_of(cap.action)
        other = owner(b, self.tab, context, inp)
        if other is None and context == "workshop" and str(inp).startswith("lstick"):
            other = "move_pointer"                  # one push of the stick that always moves the pointer
        if other is not None and other != cap.action and (other in SPAN_OF or other in STUCK
                                                          or other in actions.FIXED):
            self._say(strings.CONTROLS_RESERVED_FIXED.format(key=self.word(inp), other=self.label(other)))
            return False
        before = b.inputs(cap.action, self.tab)
        try:
            swapped = b.rebind(cap.action, self.tab, inp)
        except ValueError:
            self._say(strings.CONTROLS_RESERVED.format(key=self.word(inp)))
            return False
        self.capture = None
        # The other action's key may have been its first (its cap changes) or a spare one (its cap stays):
        # either way the old key takes the new one's place there, and the note says only that.
        if swapped is not None and before:
            note = strings.CONTROLS_SWAPPED.format(key=self.word(inp), other=self.label(swapped),
                                                   old=self.word(before[0]))
        elif swapped is not None:                   # this row had nothing to give back
            left = b.inputs(swapped, self.tab)
            note = (strings.CONTROLS_TAKEN_SPARE.format(key=self.word(inp), other=self.label(swapped),
                                                        first=self.word(left[0])) if left
                    else strings.CONTROLS_TAKEN.format(key=self.word(inp), other=self.label(swapped)))
        else:                                       # nothing swapped
            note = strings.CONTROLS_DONE.format(action=self.label(cap.action), key=self.word(inp))
        self._saved(note)
        self.audio.play("place")
        return True

    def _saved(self, note: str) -> None:
        """Write saves/controls.json (memory only in scripted runs and --fresh), then say what changed."""
        save = getattr(self.session, "save_controls", None)
        ok = save() if callable(save) else True
        self._say(note if ok else strings.CONTROLS_NOT_SAVED)

    # ------------------------------------------------------------------ words
    def word(self, inp: Any) -> str:
        """An input as a sentence names it: "Space", "the full stop key", "Triangle"."""
        if self.tab == "keyboard":
            return key_words.keyboard_word(input_bindings.key_cap(int(inp)))
        return key_words.pad_word(self.tab, str(inp))

    @staticmethod
    def label(action: str) -> str:
        return strings.ACTION_LABELS.get(action, action)

    def caps(self, row: PageRow) -> list[str]:
        """The caps to draw for a row on this tab, the one a change replaces first."""
        if row.cap:
            return [input_device.picture(row.cap, self.tab)]
        b = self.bindings
        if len(row.acts) > 1:                                   # a numbered span: "1-0"
            first, last = (b.cap(a, self.tab) for a in (row.acts[0], row.acts[-1]))
            return [strings.CONTROLS_SPAN.format(first=first, last=last)] if first and last else []
        out: list[str] = []
        for inp in b.inputs(row.acts[0], self.tab) if row.acts else ():
            cap = input_bindings.key_cap(inp) if self.tab == "keyboard" else \
                input_device.picture("pad:" + str(inp), self.tab)
            if cap not in out:
                out.append(cap)
        return out

    # ------------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        self.session.clock += dt
        self._note_age += dt
        if self.capture is not None:
            self.capture.left -= dt
            if self.capture.left <= 0.0:
                self.cancel(strings.CONTROLS_TIMED_OUT)
        self.audio.update(dt, AudioState())

    # -------------------------------------------------------------------- draw
    def view(self) -> ControlsView:
        """What the page shows this frame (plain data for game/ui/controls.py)."""
        b = self.bindings
        self.selected = max(0, min(self.selected, len(self.rows) - 1))
        rows = tuple(self._view_row(i, r, b) for i, r in enumerate(self.rows))
        if self._follow:
            self.scroll = self.ui.fit_scroll(rows, self.selected, self.scroll)
        else:
            self.scroll = max(0, min(self.scroll, self.ui.max_scroll(rows)))
        row = self.rows[self.selected]
        v = ControlsView(title=strings.CONTROLS_TITLE, rows=rows, selected=self.selected, scroll=self.scroll,
                         tabs=tuple((str(i + 1), strings.CONTROLS_TABS[t]) for i, t in enumerate(TABS)),
                         tab=TABS.index(self.tab), fixed_mark=strings.CONTROLS_FIXED,
                         not_set=strings.CONTROLS_NOT_SET)
        v.side_title = strings.CONTROLS_GROUPS.get(row.group, "")
        v.side_label = row.label
        lines: list[str] = []
        if row.kind == "action":
            kind = "keyboard" if self.tab == "keyboard" else "pad"
            v.caps = tuple(self.caps(row))
            v.caps_label = strings.CONTROLS_INPUTS[kind] if v.caps else strings.CONTROLS_INPUTS_NONE[kind]
        if self.capture is not None:
            ask = strings.CONTROLS_ASK_KEY if self.tab == "keyboard" else strings.CONTROLS_ASK_BUTTON
            lines = [ask.format(action=self.label(self.capture.action)), strings.CONTROLS_ASK_CANCEL[self.tab]]
            v.countdown = max(0.0, self.capture.left / CAPTURE_S)
        elif row.kind == "pictures":
            lines = [strings.CONTROLS_WHY_PICTURES]
        elif row.kind == "reset":
            lines = [strings.CONTROLS_WHY_RESET]
        elif row.fixed:
            lines = [row.fixed]
        elif self.tab != "keyboard" and self.pads_connected == 0:
            lines = [strings.CONTROLS_NO_PAD]
        else:
            lines = [strings.CONTROLS_CHANGE]
        v.side_lines = tuple(key_text.fill(self.app, line) for line in lines)
        if self._note and self._note_age < NOTE_S:
            v.note = self._note
        v.hints = self._hints()
        return v

    def _view_row(self, i: int, row: PageRow, b: input_bindings.Bindings) -> ControlsRow:
        if row.kind == "head":
            return ControlsRow("head", row.label)
        if row.kind == "pictures":
            pictures = input_bindings.PICTURES
            return ControlsRow("pictures", row.label,
                               choices=tuple(strings.CONTROLS_PICTURE_CHOICES[p] for p in pictures),
                               chosen=pictures.index(b.pictures) if b.pictures in pictures else 0)
        if row.kind == "reset":
            return ControlsRow("reset", row.label)
        caps = self.caps(row)
        waiting = self.capture is not None and self.capture.row == i
        return ControlsRow("action", row.label, caps[0] if caps else "", tuple(caps[1:]), bool(row.fixed),
                           waiting=waiting)

    def _hints(self) -> tuple[tuple[str, str], ...]:
        """The key strip, in the caps of the device in use."""
        words = strings.CONTROLS_HINTS
        on_pad = input_device.of(self.app) != input_device.KEYBOARD
        if self.capture is not None:
            cancel = input_device.picture("pad:start", self.tab) if self.tab != "keyboard" else "Esc"
            return ((cancel, words["cancel"]),)
        out = []
        for acts, word in HINTS:
            cap = "Esc" if word == "back" and not on_pad else input_device.caps(self.app, acts)
            if cap:
                out.append((cap, words[word]))
        return tuple(out)

    def draw(self, renderer: Renderer, ui: pygame.Surface) -> None:
        renderer.shake = (0.0, 0.0)
        renderer.flash = 0.0
        renderer.begin_frame(self.cam, self.session.clock, None)
        renderer.draw_background()
        self.ui.draw(ui, self.view())
        renderer.end_frame(ui)
