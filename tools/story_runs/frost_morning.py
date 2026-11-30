"""Frost Morning's scripted runs for the story smoke (tools/story_runs/__init__.py says how a module works).

    frost_held       Frost Morning the intended way: the Cold Booster Joint Test flown by its call-outs, as
                     the tutorial is (follow_plates: Space, then nothing through the climb and the cold soak,
                     C when its plate shows it), the meeting won (Sconce opens with his damaged-only chart;
                     the seal in meltwater, then the chart of every flight, and Tallow speaks up on his own
                     before Sconce decides), the afternoon launch watched, the ending, the credits, the
                     card. Timed.
    frost_pulled     the joint test left unfinished (Space, no C: a puff of smoke, then G on the hint card,
                     "Go on without it"), so the meeting has no seal: Tallow, the full chart, the kettle
                     boils, and Sconce says what was missing. The dawn launch: the first abort is missed on
                     purpose (back to ten seconds before liftoff), the second fires E at the plume, then C:
                     Pulled Away.
    frost_too_late   dawn forced during the cold soak: too_late, then the dawn launch: Pulled Away.
"""
from __future__ import annotations

import pygame

from .spec import Run, key

REACT_S = 0.8                    # the scripted player's reaction to the plume (inside the 3 s window)

RUNS = {
    "frost_held": Run(ending="held", choices="held", timed=True),
    "frost_pulled": Run(ending="pulled_away", choices="lost", misses=1, leave=("cold_soak",)),
    "frost_too_late": Run(ending="pulled_away", choices="held", clock_out="cold_soak"),
}
CHOICES = {                      # the targets the scripted reader picks in each menu, in order of preference
    "held": ("show_seal", "show_chart_all"),
    "lost": ("ask_tallow", "show_chart_all"),
}


def fly_cold_soak(p, scene, d, f, t) -> None:
    """The joint test is taught by its call-outs, like the tutorial; left on purpose (Run.leave), Space and
    never C: it comes down in a puff of smoke."""
    world = scene.world
    v = world.vessel
    if "cold_soak" not in p.spec.leave:
        p.follow_plates(d, f, world)
    elif v.landed and d.liftoff_time is None and t > 1.0 and not f.get("lit"):
        f["lit"] = True
        key(pygame.K_SPACE)


def fly_dawn_launch(p, scene, d, f, t) -> None:
    """Watch the booster: E REACT_S after the plume, then C. The first Run.misses windows are let pass."""
    world = scene.world
    if d.attempts != f.get("attempt"):
        f.clear()
        f["attempt"] = d.attempts
    if d.leak_time is not None and not f.get("seen_leak"):
        f["seen_leak"] = True
        p.shot("dawn_launch_leak")
    missed = d.attempts <= p.spec.misses
    if d.leak_time is not None and not missed and not f.get("tower") \
            and world.time - d.leak_time >= REACT_S:
        f["tower"] = True
        key(pygame.K_e)
    if f.get("tower") and not f.get("chute") and world.time - d.leak_time >= REACT_S + 1.0:
        f["chute"] = True
        key(pygame.K_c)


FLYING = {"cold_soak": fly_cold_soak, "dawn_launch": fly_dawn_launch}
