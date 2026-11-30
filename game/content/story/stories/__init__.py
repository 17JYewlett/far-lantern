"""The stories, as data: one module each, listed here for the menu's story picker.

    from game.content.story import stories
    stories.STORY_ORDER                   ("frost_morning", "red_dust", "io_eruption", "round_before_tea")
    stories.get("red_dust")               the Story (model.py): cast, beats, quests, sites, endings, rules
    stories.listing()                     [StoryInfo(id, title, blurb, run_time, run_time_label, clock_label)]

Round Before Tea is the tutorial (the menu's kit 0, game/scenes/menu_kits.py
TUTORIAL_STORY). listing() leaves it out while config.TUTORIAL is False, so
the story picker is as it was; get() and find() still know it, and so does
everything that walks STORIES or STORY_ORDER (the lint, the tests, --story).

To add a story: a module here that builds a `Story`, its entry in `_MODULES`,
its numbers in tuning.py (RUN_TIME_S, CLOCK_S, CLOCK_WARN_S, CLOCK_DANGER_S,
BEAT_BUDGET_S, its sites) and its words in text.py (STORY_TITLES,
STORY_BLURBS, CLOCK_LABELS, CLOCK_OUT_LABELS, CAST_NAMES, CAST_ROLES, quest,
objective and ending labels), and its script scripts/<id>.story.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config
from game.content.story import text
from game.content.story.model import Story
from game.content.story.quests import Quest
from game.content.story.stories import frost_morning, io_eruption, red_dust, round_before_tea

_MODULES = (frost_morning, red_dust, io_eruption, round_before_tea)     # the picker's 1, 2, 3 (the tutorial is 0)
TUTORIAL = round_before_tea.ID          # behind config.TUTORIAL on the picker (listing())
STORIES: dict[str, Story] = {m.STORY.id: m.STORY for m in _MODULES}
STORY_ORDER: tuple[str, ...] = tuple(STORIES)


@dataclass(frozen=True)
class StoryInfo:
    """One kit box on the story picker."""

    id: str
    title: str
    blurb: str
    run_time: float                 # seconds, the planned run time
    run_time_label: str             # "About 5 min"
    clock_label: str                # "DAWN IN"


def get(story_id: str) -> Story:
    """The story with this id (KeyError if there is none)."""
    return STORIES[story_id]


def find(story_id: str | None) -> Story | None:
    """The story with this id, or None."""
    return STORIES.get(story_id) if isinstance(story_id, str) else None


def listing() -> list[StoryInfo]:
    """The stories in picker order. The tutorial only with config.TUTORIAL on."""
    out = []
    for sid in STORY_ORDER:
        if sid == TUTORIAL and not getattr(config, "TUTORIAL", True):
            continue
        s = STORIES[sid]
        minutes = int(math.ceil(s.run_time / 60.0 - 1e-9))
        out.append(StoryInfo(sid, s.title, s.blurb, s.run_time, text.RUN_TIME_LABEL.format(minutes=minutes),
                             s.clock_label))
    return out


def all_quests() -> dict[str, Quest]:
    """Every story's quests by id (ids are unique across stories; a test checks)."""
    return {q.id: q for s in STORIES.values() for q in s.quests.values()}


def vocabulary(attr: str) -> tuple[str, ...]:
    """The union over every story of a tuple attribute: "places", "demos", "endings"."""
    seen: dict[str, None] = {}
    for s in STORIES.values():
        for item in getattr(s, attr):
            seen.setdefault(item, None)
    return tuple(seen)
