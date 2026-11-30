"""Round Before Tea's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    tea_home         Round Before Tea (the tutorial) flown by its call-outs alone: the pilot presses the key
                     on the step's plate TEA_REACT_S after it shows (a plate with no key: it waits), holds A
                     and W while their plate shows and lets go TEA_LET_GO_S after it changes. So: Space,
                     A until the lean ticks, X once HIGH passes 240 m, T to PROGRADE, the full stop, Z at
                     the top; then T T to RETRO, Z until the line dips, X, C, W below 40 m until it ticks:
                     Home for Tea. Gauge's dare declined ("Just once round"). Timed, and under 4 minutes
                     (limit_s).
    tea_twice        the dare taken ("Twice round. Why not?"): the same pilot, and between the climb and the
                     way home the dare's lap (second_round), whose plate has no key: it does what the radio
                     says, the full stop for faster time, LAP_WARP_PRESSES times (2x, 4x, 10x), then waits.
                     Twice Round. Timed (5 minutes).
    tea_out          the tea forced during the home flight: Tea First.
    tea_twice_out    the dare taken and the tea forced during its lap: Tea First, with the dare's lines
                     (tea_dare: Gauge's chart was a little hopeful).
"""
from __future__ import annotations

import pygame

from .spec import Run, key

RUNS = {
    "tea_home": Run(ending="home", choices="held", timed=True, limit_s=240.0),
    "tea_twice": Run(ending="twice", choices="dare", timed=True),
    "tea_out": Run(ending="tea", choices="lost", clock_out="first_home"),
    "tea_twice_out": Run(ending="tea", choices="dare", clock_out="second_round"),
}
CHOICES = {
    "held": ("ready", "once"),
    "dare": ("ready", "twice"),
    "lost": ("crash", "once"),
}
LAP_WARP_PRESSES = 3             # the dare's lap: the full stop this many times (1x -> 2x -> 4x -> 10x) ...
LAP_WARP_FIRST_S = 3.0           # ... the first this long into the flight (radio_again's second line says it) ...
LAP_WARP_GAP_S = 0.9             # ... and each next one this long after the last (the plate pilot's reaction)


def fly_by_plates(p, scene, d, f, t) -> None:
    """Up and round, and home for tea, by the call-outs (Player.follow_plates)."""
    p.follow_plates(d, f, scene.world)


def fly_lap(p, scene, d, f, t) -> None:
    """Once more round (the dare): its plate has no key, so the call-out pilot alone would wait at 1x (96 s);
    this one also takes the radio's hint and speeds up time with the full stop, a press at a time."""
    p.follow_plates(d, f, scene.world)
    n = f.get("warp_presses", 0)
    if n < LAP_WARP_PRESSES and p.wait(f, f"warp_{n}", LAP_WARP_FIRST_S if n == 0 else LAP_WARP_GAP_S):
        key(pygame.K_PERIOD)
        f["warp_presses"] = n + 1


FLYING = {"first_up": fly_by_plates, "second_round": fly_lap, "first_home": fly_by_plates}
