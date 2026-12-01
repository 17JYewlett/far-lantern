"""A taught climb's helps, for the story director: PROGRADE after the cut, the engine off in orbit, the hand-over.

Warm Ground's climb from Io (quest io_up) is taught the tutorial's way, in two
burns: W to 25 %, lean a little, X at HIGH 40, coast to the top, W sideways
there. Three things a first pilot cannot be asked to do as well happen by
themselves here, and a way out after two missed climbs:

    climb = Climb(director)          StoryDirector.__init__ makes one; the director calls ...
    climb.begin()                    ... as each attempt begins (end of _begin_attempt)
    climb.after_step(world)          ... each frame, once the tracker has seen it
    climb.offered() -> bool          does the hint card offer the crew flying it (Flight.hand_over)?
    climb.offer_label() -> str       ... in these words (text.HAND_OVER_LABELS: "Let Hale fly it")
    climb.hand_over()                taken (StoryDirector.skip, on the card's story_skip key): the climb from
                                     its start again, the crew's autopilot flying it

PROGRADE_AFTER_CUT: on these quests the steering help turns to PROGRADE by
itself the moment the "engine_off" step ticks (the X at the HIGH it asks for),
so the nose comes round to the path while it coasts and the burn at the top is
sideways (on HOLD, a burn there points as steeply as the climb did and throws
the lander out of Io's pull). Never while an autopilot flies: the smoke's and
the crew's set their own heading every frame. If it then falls back, short of
orbit, with no thrust for FALL_GUARD_S past its top (the burn missed, or the
tank ran dry), the steering help turns to UP by itself: on PROGRADE a fall
points the nose at the ground, and a crash on this climb is the lost ending.

ENGINE_STOPS_IN_ORBIT: on these quests the engine stops the moment the orbit
ticks (the flight is done and holds DONE_HOLD_S: burning on through it, HIGH
raced away while Lark said "Orbit"), the crew's autopilot with it.

The hand-over: once Flight.hand_over_after attempts at the flight have failed
(StoryState.failures_on: landed back, adrift, the engine knocked off; a crash
is the lost ending, never a card), the hint card shows a third key, the
story_skip action's (G, Square / X on a pad), beside "Fly it again". Taken, the
director flies Flight.hand_over instead, from the same place: a watched flight
(director.watched: the pilot's keys and sticks quiet, R too), the crew's
GravityTurnAutopilot lifting off HAND_OVER_COUNTDOWN_S later (the director's
countdown, `_light`). It is not a "crewed" launch: the clock decal keeps
ERUPTION IN, not a T- or T+. The story goes on exactly as if the pilot had
flown it (the same objective_done and quest_done, the same branch).

The throttle cap (Flight.max_throttle) is the flight controls' own
(game/scenes/flight_controls.py: throttle_cap).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from game.content import strings
from game.content.story import text
from game.content.story.quests import Quest, QuestTracker
from game.scenes.flight_effects import say

if TYPE_CHECKING:
    from game.scenes.story_director import StoryDirector
    from game.sim import World

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
PROGRADE_AFTER_CUT = frozenset({"io_up"})      # quests (id) whose steering help turns to PROGRADE by itself as the
                                               # "engine_off" step ticks. Measured on Io: with it, a scripted pilot
                                               # following the plates reached orbit every time; on HOLD the burn at
                                               # the top went up as much as sideways, and out of Io's pull
ENGINE_STOPS_IN_ORBIT = frozenset({"io_up"})   # quests (id) whose engine stops by itself the moment the orbit ticks
HAND_OVER_COUNTDOWN_S = 3.0                    # the crew's flight lifts off this many sim seconds after the card
STEERING_TOAST_S = 2.5                         # the "Steering help: ..." toast when PROGRADE comes on by itself
FALL_GUARD_S = 1.5                             # PROGRADE came on by itself, and the lander has fallen this many sim
                                               # seconds past its top with no thrust, short of orbit: the steering
                                               # help turns to UP by itself, so it comes down on its legs (a retry).
                                               # On PROGRADE a fall points the nose at the ground: a scripted pilot
                                               # who never burned at the top came down nose first, a crash, and on
                                               # this climb that is the lost ending. The burn's plate shows before
                                               # the top, so a burn has begun well inside these seconds


class Climb:
    """One story flight's climb helps (StoryDirector.climb). Does nothing on a quest that asks for none."""

    def __init__(self, director: "StoryDirector") -> None:
        self.d = director
        self.handed_over = False      # the crew fly it (hand_over taken): this attempt and any after it
        self.turned = False           # PROGRADE came on by itself this attempt
        self.guarded = False          # ... and then UP, falling back with no thrust (FALL_GUARD_S)
        self.falling = 0.0            # sim seconds fallen past the top with no thrust, since PROGRADE came on

    # ------------------------------------------------------------------ attempts
    def begin(self) -> None:
        """An attempt begins (the director has its tracker and the rocket placed). Handed over: the crew's
        flight is the one watched, after a short countdown, with the pilot's hands off."""
        self.turned = self.guarded = False
        self.falling = 0.0
        d = self.d
        if not self.handed_over:
            return
        d.watched = True
        d.tracker = QuestTracker(Quest(d.quest.id, d.flight), sites=d.story.sites, clock=d.state.clock)
        d.phase = "countdown"
        d.countdown = HAND_OVER_COUNTDOWN_S
        if d.scene is not None:
            d.scene.hints_on = False

    def after_step(self, world: "World", dt: float = 0.0) -> None:
        """One frame, after the tracker has seen it: PROGRADE once the X has ticked (PROGRADE_AFTER_CUT) and UP
        if it then falls back with no thrust (FALL_GUARD_S), the engine off the moment the flight is done in
        orbit (ENGINE_STOPS_IN_ORBIT). `dt`: sim seconds this frame."""
        d = self.d
        scene = d.scene
        if scene is None:
            return
        quest = d.quest.id
        if d.phase == "leaving":
            if quest in ENGINE_STOPS_IN_ORBIT and d.outcome == "done":
                scene.autopilot = None
                scene.throttle = 0.0
                world.vessel.input_throttle = 0.0
            return
        if (quest not in PROGRADE_AFTER_CUT or d.phase != "flying" or d.watched
                or getattr(scene, "autopilot", None) is not None or d.tracker is None):
            return
        v = world.vessel
        if self.turned:
            self._guard(world, dt)
            return
        step = next((o for o in d.flight.objectives if o.kind == "engine_off"), None)
        if step is None or step.id not in d.tracker.done:
            return
        self.turned = True
        if v.sas_mode != "prograde":
            self._steer("prograde")

    def _guard(self, world: "World", dt: float) -> None:
        """PROGRADE came on by itself: once the lander has fallen FALL_GUARD_S past its top with no thrust,
        short of orbit, the steering help turns to UP (once an attempt), so it lands on its legs."""
        v = world.vessel
        if self.guarded or v.landed or v.destroyed or v.in_contact:
            return
        if v.vertical_speed() >= 0.0 or v.thrust_now > 0.0 or world.situation() != "suborbital":
            self.falling = 0.0
            return
        self.falling += max(0.0, dt)
        if self.falling >= FALL_GUARD_S:
            self.guarded = True
            if v.sas_mode == "prograde":
                self._steer("up")

    def _steer(self, mode: str) -> None:
        self.d.scene.world.vessel.sas_mode = mode
        say(self.d.scene, "steering", strings.SAS_MODE.get(mode, ""), "info", STEERING_TOAST_S)

    # ------------------------------------------------------------------ the hand-over
    def offered(self) -> bool:
        """Is the hint card up for a flight the crew can fly instead, and have enough attempts failed?"""
        d = self.d
        f = d.quest.flight
        if f.hand_over is None or f.hand_over_after <= 0 or self.handed_over or d.phase != "failed":
            return False
        return d.state.failures_on(d.beat.id) >= f.hand_over_after

    def offer_label(self) -> str:
        """The card's words for the hand-over (text.HAND_OVER_LABELS)."""
        return getattr(text, "HAND_OVER_LABELS", {}).get(self.d.quest.id, "")

    def hand_over(self) -> None:
        """The card's hand-over taken: the same flight from its start, the crew flying (begin)."""
        d = self.d
        if not self.offered():
            return
        self.handed_over = True
        d.flight = d.quest.flight.hand_over
        d.retry()
