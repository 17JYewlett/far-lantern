"""Story mode's engine: four short stories against a clock, told in plain-text scripts.

Story mode (docs/STORY.md) is the second choice on the menu: Round Before Tea
(the tutorial), Frost Morning (one flight before dawn, the meeting, the
launch), Red Dust (a rescue on Mars before a dust storm) and Warm Ground (a
rescue on Io beside a waking volcano), each at most 5 minutes. This package is the
pure half of it, tested headless; the scenes, the dialogue UI, the story
director and the murmur voices that use it live in game/scenes, game/ui and
game/audio.

    stories/      one module per story (its cast, beats, quests, sites, endings, rules) and the registry
    model.py      what a story is: Story, Beat, MeetingRule, FaceRule
    flow.py       what comes next: the beats, the branches, the clock running out, retries, routes on failure
    clock.py      the countdown (tuning.CLOCK_S: DAWN IN 02:30 and so on): spent by flights, and by a scene's @spend
    state.py      one run: the beat, the clock, variables, evidence, quests, the ending; saved as JSON
    records.py    across runs: endings reached, best times, the run in progress
    quests.py     a flight as data, and QuestTracker, which watches a flight's SimEvents
    script.py     reads .story files (scripts/) into knots, lines, menus, jumps and commands
    runner.py     steps through a script: the next line, a menu, a game command, the end
    evidence.py   Frost Morning's evidence and the chart of past flights
    cast.py       portraits, colours (theme roles), murmur voices, moods
    lint.py       the writer's checker (tools/story_lint.py runs it on every script); paths.py explores scenes;
                  lint_meeting.py, lint_keys.py and lint_beats.py (routes, far landings, loadouts) are its parts
    text.py       every short label story mode shows (the dialogue itself is in scripts/)
    tuning.py     the numbers: clocks, sites, objective limits, the abort's timing, run-time budgets

Nothing here imports pygame or moderngl (a test checks).
"""
from game.content.story import flow, stories
from game.content.story.clock import Clock
from game.content.story.model import Beat, Story
from game.content.story.quests import Quest, QuestTracker, StoryEvent
from game.content.story.records import StoryProgress, StoryRecord
from game.content.story.runner import End, MenuBeat, RunError, Runner, ShownChoice
from game.content.story.script import Script, ScriptError, load, parse_text
from game.content.story.state import StoryState

__all__ = [
    "stories", "flow", "Story", "Beat", "Clock", "StoryState", "StoryProgress", "StoryRecord",
    "Quest", "QuestTracker", "StoryEvent",
    "Script", "ScriptError", "load", "parse_text",
    "Runner", "RunError", "MenuBeat", "ShownChoice", "End",
]
