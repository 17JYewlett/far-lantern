"""Which kits the menu offers: kit 0 (the tutorial), the story picker's order and keys, and who is new.

    story_mode_on()              config.STORY_MODE and at least one story
    tutorial_on()                kit 0 is offered: config.TUTORIAL, story mode, and the tutorial story exists
    picker_stories()             [(key, StoryInfo)]: the tutorial as "0" (if offered), then the others from "1"
    first_launch(session)        a first-time player (never flown, tutorial not played), for the lid's highlight

The tutorial is a short story that teaches a first flight (TUTORIAL_STORY).
It is kit 0 everywhere, so one number means "learn to fly": first on the lid
and first on the story picker, where the other stories keep keys 1, 2, ... in
the listing's order whatever place the tutorial has in that listing. The menu
codes against it by id only, so it works before and after the story exists.

A new story takes the next number by being listed: its module in
game/content/story/stories/__init__.py `_MODULES` after the others (so after
Red Dust it is kit 3). The picker shows its title, blurb and clock label
(text.STORY_TITLES, STORY_BLURBS, CLOCK_LABELS), its run time (tuning.RUN_TIME_S),
a full clock (tuning.CLOCK_S), and as box art its last flight's rocket on the
home pad of that flight's system at that flight's time of day; the call-out
names it with text.DESIGN_NAMES. game/ui/menu_layout.py packs the cards tighter
as they grow: the tutorial and three other stories fit at every window size,
with full records and a Start over row; a fifth kit would not fit at 1024x576.

No pygame here (game/scenes/menu.py lays the kits out); tested headless in
tests/test_menu_tutorial.py.
"""
from __future__ import annotations

from typing import Any

from game import config
from game.content.story import stories as story_list
from game.content.story.records import StoryProgress

TUTORIAL_STORY = "round_before_tea"     # kit 0: the story that teaches a first flight (game/content/story/stories)
TUTORIAL_KEY = "0"                      # its number on the lid and on the picker


def story_mode_on() -> bool:
    """Is story mode offered (config.STORY_MODE and at least one story)?"""
    return bool(getattr(config, "STORY_MODE", True)) and bool(story_list.STORY_ORDER)


def tutorial_on() -> bool:
    """Is kit 0, the tutorial, offered? config.TUTORIAL, story mode (it is a story) and the story itself."""
    return (bool(getattr(config, "TUTORIAL", True)) and story_mode_on()
            and story_list.find(TUTORIAL_STORY) is not None)


def picker_stories() -> list[tuple[str, Any]]:
    """The story picker's kits in order, as (key, StoryInfo): the tutorial first as kit 0 (when it is
    offered), then the other stories numbered from 1 in the listing's order (never the tutorial)."""
    listing = story_list.listing()
    tutorial = [info for info in listing if info.id == TUTORIAL_STORY]
    others = [info for info in listing if info.id != TUTORIAL_STORY]
    out = [(TUTORIAL_KEY, info) for info in tutorial] if tutorial_on() else []
    return out + [(str(i + 1), info) for i, info in enumerate(others)]


def first_launch(session: Any) -> bool:
    """A first-time player, for the lid's highlight: has not played the tutorial and has not flown before.
    So no free-flight launch yet (``seen_opening``), no story finished (story flights fly in a sandbox and
    never set ``seen_opening``: Frost Morning or Red Dust played to an ending is flying), and no run of
    the tutorial put down."""
    if getattr(session, "seen_opening", False):
        return False
    progress = StoryProgress.from_dict(getattr(session, "stories", None))
    if any(rec.runs > 0 or rec.endings for rec in progress.records.values()):
        return False
    current = progress.current
    return current is None or current.story != TUTORIAL_STORY
