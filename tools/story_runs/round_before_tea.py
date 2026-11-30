"""Round Before Tea's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    tea_home         Round Before Tea (the tutorial) flown by its call-outs alone: the pilot presses the key
                     on the step's plate TEA_REACT_S after it shows (a plate with no key: it waits), holds A
                     and W while their plate shows and lets go TEA_LET_GO_S after it changes. So: Space,
                     A until the lean ticks, X once HIGH passes 240 m, T to PROGRADE, the full stop, Z at
                     the top; then T T to RETRO, Z until the line dips, X, C, W below 40 m until it ticks:
                     Home for Tea. Timed, and under 4 minutes (limit_s).
    tea_out          the tea forced during the home flight: Tea First.
"""
from __future__ import annotations

from .spec import Run

RUNS = {
    "tea_home": Run(ending="home", choices="held", timed=True, limit_s=240.0),
    "tea_out": Run(ending="tea", choices="lost", clock_out="first_home"),
}
CHOICES = {
    "held": ("ready",),
    "lost": ("crash",),
}


def fly_by_plates(p, scene, d, f, t) -> None:
    """Up and round, and home for tea, by the call-outs (Player.follow_plates)."""
    p.follow_plates(d, f, scene.world)


FLYING = {"first_up": fly_by_plates, "first_home": fly_by_plates}
