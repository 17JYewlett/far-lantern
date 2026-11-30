"""The story smoke's scripted runs: one module per story, found by tools/story_smoke.py on its own.

    tools/story_runs/frost_morning.py      Frost Morning's runs
    tools/story_runs/red_dust.py           Red Dust's
    tools/story_runs/round_before_tea.py   the tutorial's
    tools/story_runs/<story id>.py         a new story's: add the file, nothing else

A module is named after its story's id (stories.STORY_ORDER) and exports three
names. The smoke imports every module here but `spec` and those starting with
"_", in story order (stories.STORY_ORDER, then the rest by name), and keeps
each module's runs in the order it lists them. Run names are unique across the
modules (the smoke says if two clash); `--only NAME` plays one.

    RUNS     run name -> Run (spec.py): what the scripted player does and the ending it must reach
    CHOICES  name -> a tuple of choice targets (knot names) in order of preference, for Run(choices=name)
    FLYING   quest id -> how the scripted pilot flies that story flight, called once a frame while the
             flight is flown (not during the countdown, the hint card or the leaving hold):

                 def fly(p, scene, d, f, t) -> None
                     p      the smoke's Player: p.spec (this Run), p.shot(label), p.wait(f, name, seconds),
                            p.follow_plates(d, f, world) (press what the step's call-out says),
                            p.off_target(quest) (land away from the site on purpose), p.frames
                     scene  the flight scene (scene.world, scene.autopilot, scene.throttle)
                     d      its StoryDirector (d.quest, d.attempts, d.leak_time, d.liftoff_time, d.tracker)
                     f      a dict kept for this attempt of this flight (emptied when a retry begins)
                     t      seconds since the flight beat began

             Keys: spec.key(pygame.K_SPACE) presses one; spec.HELD.add(pygame.K_a) holds one until
             spec.HELD.discard(...) (the smoke stands in for pygame.key.get_pressed).

The generic Player (tools/story_smoke.py) does the rest for every story: reads
every line at a new player's pace, picks the run's choices, takes a picture per
beat, forces the clock out (Run.clock_out), crashes on purpose (Run.crash),
presses R on a hint card (or G for Run.leave; the abort's own auto-retry needs
no key), checks the ending and, for a timed run, the time.

Two examples. In frost_morning.py, a run that misses the abort twice (the
first miss rewinds ten seconds by itself; the story's route for the second,
Beat.on_fail ("missed", 2, ...), takes the run to its ending), next to the
existing ones:

    import pygame
    from .spec import HELD, Run, key

    RUNS = {
        "frost_pulled": Run(ending="pulled_away", choices="lost", misses=1, leave=("cold_soak",)),
        "frost_lost": Run(ending="crew_lost", choices="lost", misses=2, leave=("cold_soak",)),
    }
    CHOICES = {"held": ("show_seal", "show_chart_all"), "lost": ("ask_tallow", "show_chart_all")}
    FLYING = {"cold_soak": fly_cold_soak, "dawn_launch": fly_dawn_launch}   # dawn: lets p.spec.misses pass

In red_dust.py, a run that lands off target on purpose (Beat.on_off_target
takes it to the walk-or-hop scene; "walk" is picked there), one that crashes
the climb on purpose, and one forced out by the storm:

    RUNS = {
        "red_far": Run(ending="rescued", choices=("walk", "rock_yes"), off_target=("down",)),
        "red_crash": Run(ending="lost", choices="held", crash={"up": 1}),
        "red_snug": Run(ending="snug", choices="held", clock_out="down"),
    }
    CHOICES = {"held": ("rock_yes",)}

    def fly_down(p, scene, d, f, t):
        lead = BURN_LEAD_DEG + (OFF_TARGET_LEAD_DEG if p.off_target("down") else 0.0)
        ...                                     # burn early when asked to: down short of the base

    FLYING = {"down": fly_down, "up": fly_up}

"""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from types import ModuleType
from typing import Callable

from .spec import Run

SKIP = ("spec",)                  # modules here that hold no story's runs


@dataclass(frozen=True)
class StoryRuns:
    story: str                                    # the story id (the module's name)
    runs: dict[str, Run]
    choices: dict[str, tuple[str, ...]]
    flying: dict[str, Callable]


def _story_order() -> tuple[str, ...]:
    try:
        from game.content.story import stories
        return tuple(stories.STORY_ORDER)
    except Exception:                            # the smoke imports the game first; a bare import may not
        return ()


def modules() -> list[ModuleType]:
    """Every story's runs module, in story order (then the rest by name)."""
    names = sorted(m.name for m in pkgutil.iter_modules(__path__)
                   if not m.name.startswith("_") and m.name not in SKIP)
    order = _story_order()
    names.sort(key=lambda n: (order.index(n) if n in order else len(order), n))
    return [importlib.import_module(f"{__name__}.{n}") for n in names]


def load() -> dict[str, StoryRuns]:
    """story id -> its StoryRuns. Raises ValueError for a module without RUNS or a run name used twice."""
    out: dict[str, StoryRuns] = {}
    seen: dict[str, str] = {}
    for mod in modules():
        story = mod.__name__.rsplit(".", 1)[-1]
        runs = getattr(mod, "RUNS", None)
        if not isinstance(runs, dict):
            raise ValueError(f"tools/story_runs/{story}.py has no RUNS dict")
        for name in runs:
            if name in seen:
                raise ValueError(f"run '{name}' is in both {seen[name]} and {story}")
            seen[name] = story
        out[story] = StoryRuns(story, dict(runs), dict(getattr(mod, "CHOICES", {})),
                               dict(getattr(mod, "FLYING", {})))
    return out


def all_runs() -> dict[str, tuple[StoryRuns, Run]]:
    """run name -> (its story's StoryRuns, the Run), in play order."""
    return {name: (sr, run) for sr in load().values() for name, run in sr.runs.items()}


def preferences(sr: StoryRuns, run: Run) -> tuple[str, ...]:
    """The run's choice targets in order of preference (Run.choices, or the module's CHOICES entry)."""
    if isinstance(run.choices, str):
        if run.choices not in sr.choices:
            raise ValueError(f"{sr.story}: no CHOICES entry '{run.choices}'")
        return tuple(sr.choices[run.choices])
    return tuple(run.choices)
