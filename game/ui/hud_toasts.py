"""The HUD's toasts: who is up, who waits, and when the one up makes way (a mixin of Hud).

One toast is up at a time (style.TOAST_MAX), top centre; the newer ones wait
their turn. The rules, in the order they were needed:

- **Read first.** The toast up stays until it has been read,
  ``Hud.read_s`` (style.TOAST_MIN_READ_S, 2.5 s), or its own time is up,
  before the next takes its place; then it peels off (style.TOAST_OUT). A
  world waking is not wiped by the split timed on that landing.
- **An answer comes at once.** A toast that answers the player's own press
  (``toast(now=True)``, or any toast said while ``answering()`` holds: from
  the press until the next ``update``) goes ahead of every waiting toast that
  is not an answer, and the toast up peels off now, as every toast did before
  2026-12: "Esc again for the menu" is read inside the App's window for the
  second Esc, and pressing the steering help again names the mode the rocket
  is in. Up, an answer is read first like any other toast, and waiting it
  keeps its turn, so a later note does not wipe it; but a newer answer takes
  the place of an answer still waiting, and answers to one press are read in
  turn. It joins only the toast up, never one waiting.
- **News keeps its turn.** While it waits, a toast with news
  (style.TOAST_KEEP: good, discovery, danger) is never pushed out; a plain
  note (info, warn) waiting gives its place to any newer toast. At most
  style.TOAST_QUEUE wait, and a plain one goes first when there are more.
- **One moment, one decal.** Toasts that arrive within style.TOAST_JOIN_S of
  the first one's arrival (``_Toast.born``, up or waiting) join one decal, so
  a world waking and the count of worlds awake read as one note. Those that do
  not fit (style.HUD_TOAST_MAX_LINES) wait in turn and never push each other
  out (but an answer does not wait for a toast that is not one).
- **No echoes.** The same text and kind as a toast that is still up (and not
  yet peeling off) restarts its clock instead of adding a second copy; while
  others wait behind it, a repeat of the one up changes nothing.

A story flight sets ``read_s`` to 0 (game/scenes/flight_report.py
``use_clock``): the toasts a story lets through answer the player's keys, so
each newer one takes the place of the one up at once, as before.

The mixin keeps ``_toasts`` (up first, then the waiting ones), ``read_s`` and
the press mark; the Hud lays the toasts out and draws them
(game/ui/hud_draw.py) and calls ``_advance_toasts(dt)`` from ``update``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from game.ui import hud_parts as parts
from game.ui import kit, style


@dataclass
class _Toast:
    surf: pygame.Surface
    seconds: float
    age: float = 0.0
    y: float | None = None        # eased slot position (logical pixels from the stack top)
    key: tuple[str, str] = ("", "")     # (text, kind): a repeat of a live toast refreshes it instead of stacking
    lines: tuple[str, ...] = ()   # what it says, wrapped (a toast in the same moment joins these)
    kind: str = "info"
    keys: tuple[tuple[str, str], ...] = ()   # every (text, kind) it carries
    born: float = 0.0             # Hud._time when it arrived (waiting or not): toasts in one moment join
    now: bool = False             # it answers the player's own press: it comes up at once

    @property
    def news(self) -> bool:
        """It carries news (style.TOAST_KEEP)."""
        return any(kind in style.TOAST_KEEP for _, kind in self.keys)

    @property
    def keeps(self) -> bool:
        """While it waits, no newer toast takes its place: it has news, or it answers the player."""
        return self.now or self.news


class HudToastsMixin:
    """Hud's toast queue. See the module docstring for the rules."""

    k: int
    _time: float
    _toast_lane: tuple[int, int]

    def _init_toasts(self) -> None:
        self._toasts: list[_Toast] = []
        self.read_s = style.TOAST_MIN_READ_S      # how long the toast up is read before a newer one takes its place
        self._answering = False                   # the player just pressed something (until the next update)

    # ------------------------------------------------------------------ public
    def toast(self, text: str, kind: str = "info", seconds: float = 3.0, now: bool = False) -> None:
        """Show a short message at top centre, pressed on like a decal. kind is one of "info", "good",
        "warn", "danger", "discovery" (see style.TOAST_KINDS). ``now``: it answers the player's own press,
        so it comes up at once (see the module docstring for when a toast waits, and for how long)."""
        now = bool(now) or self._answering
        key = (str(text), kind)
        seconds = max(0.5, float(seconds))
        for i, old in enumerate(self._toasts):
            if key not in old.keys:
                continue
            if i < style.TOAST_MAX < len(self._toasts):
                return                                      # up already, and others wait: it does not hold them
            if old.age < old.seconds - style.TOAST_OUT:
                old.age = min(old.age, style.TOAST_IN)      # it stays where it is: only its clock restarts
                old.seconds = seconds
                if now and not old.now:                     # a waiting note the player asked for again
                    old.now = True
                    self._line_up()
                return
        kind = kind if kind in style.TOAST_KINDS else "info"
        waiting = len(self._toasts) > style.TOAST_MAX
        last = self._toasts[-1] if self._toasts and not (now and waiting) else None     # an answer joins the one up
        joining = last is not None and self._time - last.born <= style.TOAST_JOIN_S
        lines = parts.toast_lines(str(text), self._toast_text_w(last.kind if joining else kind))
        if joining and len(last.lines) + len(lines) <= style.HUD_TOAST_MAX_LINES:
            last.lines = last.lines + lines             # the same moment: one decal says both
            last.keys = last.keys + (key,)
            last.surf = parts.toast_decal(last.lines, last.kind, self.k)
            last.seconds = max(last.seconds, seconds)
            last.now = last.now or now
            return
        new = _Toast(surf=parts.toast_decal(lines, kind, self.k), seconds=seconds, key=key, lines=lines,
                     kind=kind, keys=(key,), born=self._time, now=now)
        up, waiting = self._toasts[:style.TOAST_MAX], self._toasts[style.TOAST_MAX:]
        waiting = [t for t in waiting if self._stays(t, new)] + [new]
        while len(waiting) > style.TOAST_QUEUE:                 # too many waiting: a plain one goes first
            del waiting[next((i for i, t in enumerate(waiting) if not t.keeps), 0)]
        self._toasts = up + waiting
        self._line_up()

    def answering(self) -> None:
        """The player has just pressed something: every toast said before the next ``update`` answers it,
        as if said with ``now=True`` (the flight marks a press as it hands it on: FlightReport)."""
        self._answering = True

    def clear_toasts(self) -> None:
        """Drop every toast immediately (for scene changes)."""
        self._toasts.clear()

    # ---------------------------------------------------------------- the queue
    def _advance_toasts(self, dt: float) -> None:
        """One frame (Hud.update, after Hud._time has moved on): the toast up ages, eases into its slot and
        leaves when its time is up; the next comes up."""
        self._answering = False
        if not self._toasts:
            return
        slot = 0.0
        kt = 1.0 - math.exp(-14.0 * dt)
        for t in self._toasts[:style.TOAST_MAX]:      # the rest wait their turn (age 0)
            t.age += dt
            if t.y is None:
                t.y = slot
            t.y += (slot - t.y) * kt
            slot += t.surf.get_height() // self.k + style.HUD_GAP
        self._toasts = [t for t in self._toasts if t.age < t.seconds]
        self._hurry()                                 # the next one up leaves once read, if others wait

    @staticmethod
    def _same_moment(a: _Toast, b: _Toast) -> bool:
        return abs(a.born - b.born) <= style.TOAST_JOIN_S

    def _stays(self, t: _Toast, new: _Toast) -> bool:
        """Does toast ``t``, waiting, keep its turn now that ``new`` has come?"""
        if self._same_moment(t, new) or t.news:
            return True                     # this same moment, or news: never pushed out
        if t.now:
            return not new.now              # an answer waits, unless a newer answer comes
        return False                        # a plain note gives way to any newer toast

    def _line_up(self) -> None:
        """Answers wait first (in the order they came), then the rest; the one up makes way if it must."""
        up, waiting = self._toasts[:style.TOAST_MAX], self._toasts[style.TOAST_MAX:]
        self._toasts = up + [t for t in waiting if t.now] + [t for t in waiting if not t.now]
        self._hurry()

    def _hurry(self) -> None:
        """While a toast waits, the one up leaves early, peeling off before the next presses on: at once
        for an answer (unless the one up answers the same press), otherwise once it has been read
        (``read_s``). A toast never gains time from this."""
        if len(self._toasts) <= style.TOAST_MAX:
            return
        nxt = self._toasts[style.TOAST_MAX]
        for old in self._toasts[:style.TOAST_MAX]:
            if nxt.now and not (old.now and self._same_moment(old, nxt)):
                leave = old.age + style.TOAST_OUT                       # an answer to a press: make way now
            else:
                leave = max(old.age, self.read_s) + style.TOAST_OUT    # read first
            old.seconds = min(old.seconds, leave)

    def _toast_text_w(self, kind: str) -> int:
        """Logical width a toast's text may wrap to, between the corners (and anything reserved)."""
        lo, hi = self._toast_lane
        width = max(120, min(style.HUD_TOAST_MAX_W, hi - lo - 2 * style.HUD_GAP))
        return width - 2 * style.HUD_PAD - 2 - (kit.TICK + 4 if kind != "info" else 0)
