"""The story smoke's run spec (`Run`) and the few helpers every story's runs share: posting a key, held keys.

tools/story_runs/__init__.py says how a story's module uses them; tools/story_smoke.py plays the runs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

import pygame

HELD: set[int] = set()           # keys held now: the smoke's pygame.key.get_pressed stand-in reads it


class Held:
    """Stands in for pygame.key.get_pressed(): the controls read held keys (A, W) from it."""

    def __getitem__(self, k: int) -> bool:
        return k in HELD


def key(k: int) -> None:
    """One press of a key: posted, so the next frame delivers it."""
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=k, mod=0, unicode="", scancode=0))


@dataclass(frozen=True)
class Run:
    """One scripted run of a story, start to finish: what the player picks, what goes wrong on purpose, and
    the ending it must reach.

    choices      the choice targets (knot names) the reader picks in every menu, in order of preference
                 (the first shown one wins; none shown: the first choice); or the name of an entry in the
                 module's CHOICES
    ending       the ending the run must reach (Story.endings)
    timed        the run must fit tuning.RUN_TIME_MAX_S (5 minutes, the card's own seconds included)
    limit_s      ... and this tighter limit too (the tutorial's tea_home: 240 s)
    clock_out    a quest id or flight beat id: 4 s into it the clock is set to run out 2 s later
    crash        quest id -> how many attempts of that flight are crashed on purpose (the sim's own crash,
                 CRASH_AFTER_S after liftoff, or after the start for a flight that starts in orbit); after
                 each, R on the hint card, unless a route (Beat.on_fail) takes the run away first
    misses       abort windows let pass before the escape tower is fired (Frost Morning's dawn launch:
                 each miss rewinds ten seconds, or a route takes the run away)
    off_target   quest ids whose landing is made away from the site on purpose (the module's flying
                 function reads Player.off_target(quest))
    leave        quest ids whose hint card is answered with G, "Go on without it" (a skippable flight)
    hand_over    quest ids whose hint card, once it offers the crew flying it (Flight.hand_over: "Let Hale fly
                 it"), is answered with G; R before that. The quest's FLYING function then keeps its hands off
    """

    ending: str
    choices: tuple[str, ...] | str = ()
    timed: bool = False
    limit_s: float | None = None
    clock_out: str | None = None
    crash: Mapping[str, int] = field(default_factory=dict)
    misses: int = 0
    off_target: tuple[str, ...] = ()
    leave: tuple[str, ...] = ()
    hand_over: tuple[str, ...] = ()
