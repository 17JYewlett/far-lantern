"""What comes next in a story run: the beats in order, the branches, the clock running out, retries.

    state = flow.start("frost_morning")      # a fresh StoryState at the first beat, with a full clock
    beat = flow.current(state)               # the Beat being played (model.Beat)
    flow.interrupted(state)                  # True: the clock ran out and this beat stops now (end the flight)
    flow.next_beat(state, outcome)           # the Beat that would follow; changes nothing
    beat = flow.advance(state, outcome)      # finish the current beat and move on; returns the new Beat
    tracker = flow.tracker(state)            # a QuestTracker for the current flight, with the sites and the clock
    target = flow.fail(state, reason)        # a flight attempt failed: count it; the Beat its route goes to, or None
    flow.route(state, reason)                # that Beat for the failures counted so far; changes nothing

Outcomes:
    "done"         a scene reached END, or a flight succeeded
    "failed"       a flight failed: the same beat again (the director restarts it; the clock keeps running),
                   or with `reason=` the beat a route names (Beat.on_fail) once fail() has counted its n-th
    "skipped"      the player left a skippable flight unfinished: on without its rewards
    "interrupted"  the clock ran out and cut the beat short (only when flow.interrupted(state))
    "off_target"   a flight with Beat.on_off_target came to rest softly away from its site: on to that beat

The clock running out decides first: a beat with `on_out` goes there once the
clock is out, whatever the outcome (Frost Morning before the meeting goes to
too_late; Red Dust at any point goes to ending_snug). Then a failed flight
goes where its route says (Beat.on_fail: the n-th failure for that reason, as
`fail` counted them in StoryState.failures), or is retried; a soft landing
away from the site goes to Beat.on_off_target; then the beat's branch
conditions are checked in order on the run's variables (StoryState.values(),
so `clock_out` works there too); then `next`.

    fail(state, "missed")      the director, the moment a flight fails: one more "missed" on this beat
    advance(state, "failed", reason="missed")      the director leaving by that route (or retrying)

A routed flight is left like any other: no rewards, its quest stays active.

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
from game.content.story.quests import FAIL_REASONS, QuestTracker
from game.content.story.state import StoryState

OUTCOMES: tuple[str, ...] = ("done", "failed", "skipped", "interrupted", "off_target")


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


def route(state: StoryState, reason: str | None) -> Beat | None:
    """The beat the current flight's route sends the run to for the failures of this reason counted so far
    (Beat.on_fail; fail() counts them), or None: flown again. None too once the clock is out on a beat with
    on_out (the clock decides first). Changes nothing."""
    story = story_of(state)
    beat = story.beat(state.beat)
    if beat.kind != "flight" or not beat.on_fail or reason is None:
        return None
    if state.clock.out and beat.on_out is not None:
        return None
    target = beat.route(reason, state.failures_of(beat.id, reason))
    return story.beat(target) if target is not None else None


def fail(state: StoryState, reason: str) -> Beat | None:
    """A flight attempt failed for this reason (quests.FAIL_REASONS): count it in StoryState.failures and
    return the beat its route goes to (then leave with advance(state, "failed", reason=reason)), or None
    when it is flown again (or the clock's on_out decides)."""
    beat = current(state)
    if beat.kind != "flight":
        raise FlowError(f"the '{beat.id}' beat is a {beat.kind}: only a flight can fail")
    if reason not in FAIL_REASONS:
        raise FlowError(f"unknown fail reason {reason!r} (known: {', '.join(FAIL_REASONS)})")
    state.count_failure(beat.id, reason)
    return route(state, reason)


def next_beat(state: StoryState, outcome: str = "done", reason: str | None = None) -> Beat | None:
    """The beat that follows the current one for this outcome (None after the card). Changes nothing.
    `reason`: with "failed", the failure's reason, so a route counted by fail() is taken."""
    story = story_of(state)
    beat = story.beat(state.beat)
    if outcome not in OUTCOMES:
        raise FlowError(f"unknown outcome {outcome!r} (known: {', '.join(OUTCOMES)})")
    if reason is not None and (outcome != "failed" or reason not in FAIL_REASONS):
        raise FlowError(f"a reason ({reason!r}) goes only with the 'failed' outcome, and must be one of "
                        f"{', '.join(FAIL_REASONS)}")
    if beat.kind == "card":
        return None
    if outcome in ("failed", "skipped", "off_target") and beat.kind != "flight":
        raise FlowError(f"a {beat.kind} cannot be {outcome}: only a flight can")
    if outcome == "skipped" and not beat.skippable:
        raise FlowError(f"the '{beat.id}' flight cannot be skipped")
    if outcome == "off_target" and beat.on_off_target is None:
        raise FlowError(f"the '{beat.id}' flight has no on_off_target: a landing elsewhere does not end it")
    if state.clock.out and beat.on_out is not None:
        return story.beat(beat.on_out)
    if outcome == "interrupted":
        raise FlowError(f"the '{beat.id}' beat was interrupted, but the clock has not run out")
    if outcome == "failed":
        return route(state, reason) or beat
    if outcome == "off_target":
        return story.beat(beat.on_off_target)
    values = state.values()
    for condition, target in beat.conditions():
        if condition.holds(values):
            return story.beat(target)
    if beat.next is None:
        raise FlowError(f"the '{beat.id}' beat has nowhere to go")
    return story.beat(beat.next)


def advance(state: StoryState, outcome: str = "done", reason: str | None = None) -> Beat | None:
    """Finish the current beat with this outcome, move the run on, and return the beat now being played.
    `reason`: with "failed", the failure's (a route fail() counted is taken)."""
    story = story_of(state)
    beat = story.beat(state.beat)
    nxt = next_beat(state, outcome, reason)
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
    return QuestTracker(story.quests[beat.quest], sites=story.sites, clock=state.clock,
                        off_target_ends=beat.on_off_target is not None)
