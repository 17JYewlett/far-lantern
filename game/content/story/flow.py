"""What comes next in a story run: the beats in order, the branches, the clock running out, retries.

    state = flow.start("frost_morning")      # a fresh StoryState at the first beat, with a full clock
    beat = flow.current(state)               # the Beat being played (model.Beat)
    flow.interrupted(state)                  # True: the clock ran out and this beat stops now (end the flight)
    flow.next_beat(state, outcome)           # the Beat that would follow; changes nothing
    beat = flow.advance(state, outcome)      # finish the current beat and move on; returns the new Beat
    tracker = flow.tracker(state)            # a QuestTracker for the current flight, with the sites and the clock

Outcomes:
    "done"         a scene reached END, or a flight succeeded
    "failed"       a flight failed: the same beat again (the director restarts it; the clock keeps running)
    "skipped"      the player left a skippable flight unfinished: on without its rewards
    "interrupted"  the clock ran out and cut the beat short (only when flow.interrupted(state))

The clock running out decides first: a beat with `on_out` goes there once the
clock is out, whatever the outcome (Frost Morning before the meeting goes to
too_late; Red Dust at any point goes to ending_snug). Then a failed flight is
retried; then the beat's branch conditions are checked in order on the run's
variables; then `next`.

Leaving a beat applies it: a flight that succeeded adds its rewards (the
stiff seal) and completes its quest; an ending scene records its ending; a
`stops_clock` beat stops the clock. Entering a flight starts its quest.
Entering the card stops the clock and finishes the run (`state.finished`;
`records.StoryProgress.finish(state)` keeps the time). Advancing from the
card returns None: the run is over.
"""
from __future__ import annotations

from game.content.story import stories
from game.content.story.model import Beat, Story
from game.content.story.quests import QuestTracker
from game.content.story.state import StoryState

OUTCOMES: tuple[str, ...] = ("done", "failed", "skipped", "interrupted")


class FlowError(ValueError):
    """An outcome that does not fit the beat (skipping a scene, interrupting with time left)."""


def start(story_id: str) -> StoryState:
    return StoryState.new(story_id)


def story_of(state: StoryState) -> Story:
    return stories.get(state.story)


def current(state: StoryState) -> Beat:
    return story_of(state).beat(state.beat)


def interrupted(state: StoryState) -> bool:
    """True when the clock has run out and the current beat is one the clock cuts short."""
    beat = current(state)
    return beat.interrupt and beat.on_out is not None and state.clock.out


def next_beat(state: StoryState, outcome: str = "done") -> Beat | None:
    """The beat that follows the current one for this outcome (None after the card). Changes nothing."""
    story = story_of(state)
    beat = story.beat(state.beat)
    if outcome not in OUTCOMES:
        raise FlowError(f"unknown outcome {outcome!r} (known: {', '.join(OUTCOMES)})")
    if beat.kind == "card":
        return None
    if outcome in ("failed", "skipped") and beat.kind != "flight":
        raise FlowError(f"a {beat.kind} cannot be {outcome}: only a flight can")
    if outcome == "skipped" and not beat.skippable:
        raise FlowError(f"the '{beat.id}' flight cannot be skipped")
    if state.clock.out and beat.on_out is not None:
        return story.beat(beat.on_out)
    if outcome == "interrupted":
        raise FlowError(f"the '{beat.id}' beat was interrupted, but the clock has not run out")
    if outcome == "failed":
        return beat
    for condition, target in beat.conditions():
        if condition.holds(state.vars):
            return story.beat(target)
    if beat.next is None:
        raise FlowError(f"the '{beat.id}' beat has nowhere to go")
    return story.beat(beat.next)


def advance(state: StoryState, outcome: str = "done") -> Beat | None:
    """Finish the current beat with this outcome, move the run on, and return the beat now being played."""
    story = story_of(state)
    beat = story.beat(state.beat)
    nxt = next_beat(state, outcome)
    if nxt is None:
        state.finished = True
        return None
    if beat.kind == "flight" and outcome == "done":
        for evidence_id in beat.rewards:
            state.add_evidence(evidence_id)
        state.complete_quest(beat.quest)
    if beat.ending is not None and outcome == "done":
        state.set_ending(beat.ending)
    if beat.stops_clock and nxt is not beat:
        state.clock.stop()
    state.beat = nxt.id
    if nxt.kind == "flight":
        state.start_quest(nxt.quest)
    elif nxt.kind == "card":
        state.clock.stop()
        state.finished = True
    return nxt


def tracker(state: StoryState) -> QuestTracker:
    """A fresh QuestTracker for the current flight beat (a new one for each attempt)."""
    story = story_of(state)
    beat = story.beat(state.beat)
    if beat.kind != "flight":
        raise FlowError(f"the '{beat.id}' beat is a {beat.kind}, not a flight")
    return QuestTracker(story.quests[beat.quest], sites=story.sites, clock=state.clock)
