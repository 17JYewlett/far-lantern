"""Be Fast in free flight: what the goals say in toasts (FlightReport keeps one `GoalToasts`).

    GoalToasts(report)      one flight scene's goal toasts; `report` is its FlightReport
      .begin()              a new flight: forget what was said and what is still to say
      .timed(results)       goals were met (GoalTracker.note / update / note_woke): say so
      .liftoff()            the first liftoff of the flight: say what the goal is, if it was never done
      .update(dt)           once a frame: the next goal's line, when it is due
    split_lines(splits)     the "on the way" lines for goals met in one moment (pure)

The order matters, because the HUD shows one toast at a time and a newer one
waits until the one up has been read (game/ui/style.TOAST_MIN_READ_S). A
waiting toast with news ("good", "discovery") keeps its turn; a plain "info"
note waiting gives way to a newer toast (game/ui/hud.Hud.toast):

- The goals met on the way in one moment (a landing that wakes the Moon meets
  "Land on the Moon" and "Wake a world" at once) are one line, "On the way:
  Land on the Moon and wake a world in 01:42.", one note after the waking
  line rather than two.
- The active goal's "made it" (and its new best) is said last, so it is the
  toast left up.
- At the first liftoff of a timed free flight whose goal has no best yet,
  "The goal: Get into orbit round Earth." and then "Par 01:00." join the
  "Liftoff." toast (the workshop's sheet says it too, but a first-time player
  starts on the pad and has not seen it). The par is said on its own, so it
  is a line of its own; where the decal has no room for it (a narrow window
  wraps the goal to three lines) it comes up next, as a toast of its own.
- Once the active goal is met, the goal the next flight will time is said
  GOAL_NEXT_AFTER_S later ("Next: Home again. Up above the air, then back down
  by the pad."), after the "made it" toast has had its read. Only when that is
  a new goal: a goal picked in the workshop stays picked (goals.default_goal),
  so then there is nothing to say. It waits while a card is up or on its way
  (the card clears the toasts) and is forgotten when a new flight begins.

Story flights say none of this: the goals stand down there (FlightReport.use_clock),
and the story director lets no "goal" toast through anyway.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from game.content import goals, strings
from game.content import tuning as content_tuning
from game.content.goals import GoalResult, fmt_clock
from game.scenes.flight_effects import say

if TYPE_CHECKING:
    from game.scenes.flight_report import FlightReport

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
GOAL_NEXT_AFTER_S = 3.0       # real seconds after a goal is met before the next goal is said: the "made it"
                              # toast has had its read by then (game/ui/style.TOAST_MIN_READ_S, 2.5 s)


def _join(names: list[str]) -> str:
    """Goal names in one sentence: "Land on the Moon and wake a world" (a name after the first starts small;
    what keeps its capital in a name is a world's name)."""
    words = [n if i == 0 else n[:1].lower() + n[1:] for i, n in enumerate(names)]
    return strings.GOAL_SPLITS_JOIN.join(words)


def _in_order(results: list[GoalResult]) -> list[GoalResult]:
    """In the goals' table order (land, then wake), whatever order they were met in."""
    order = {goal_id: i for i, goal_id in enumerate(goals.GOAL_IDS)}
    return sorted(results, key=lambda r: order.get(r.goal_id, len(order)))


def split_lines(splits: list[GoalResult]) -> list[str]:
    """The toasts for goals met on the way in one moment: one line per time on the clock ("On the way: Land on
    the Moon and wake a world in 01:42."); a goal alone keeps GOAL_SPLIT's words."""
    by_time: dict[str, list[str]] = {}
    for r in _in_order(splits):
        by_time.setdefault(fmt_clock(r.time), []).append(r.name)
    lines = []
    for time, names in by_time.items():
        if len(names) == 1:
            lines.append(strings.GOAL_SPLIT.format(goal=names[0], time=time))
        else:
            lines.append(strings.GOAL_SPLITS.format(goals=_join(names), time=time))
    return lines


class GoalToasts:
    """The goal toasts of one flight scene. See the module docstring for what is said, and when."""

    def __init__(self, report: "FlightReport") -> None:
        self.report = report
        self.said_goal = False                          # the liftoff has said what the goal is (once a flight)
        self.next: tuple[str, float] | None = None      # the next goal's line, and seconds before it is said

    @property
    def free_flight(self) -> bool:
        return self.report.story_clock is None and getattr(self.report.scene, "director", None) is None

    def begin(self) -> None:
        self.said_goal = False
        self.next = None

    def timed(self, results: list[GoalResult]) -> None:
        """Goals were met: the splits in one line, then the active goal's "made it" (and its new best) last."""
        report = self.report
        scene = report.scene
        seconds = content_tuning.GOAL_TOAST_SECONDS
        active = [r for r in results if r.goal_id == report.goals.goal_id]
        splits = [r for r in results if r.goal_id != report.goals.goal_id]
        for line in split_lines(splits):
            say(scene, "goal", line, "info", seconds)
        bettered = [r.name for r in _in_order(splits) if r.new_best and r.best_before is not None]
        if bettered:
            say(scene, "goal", strings.GOAL_NEW_BEST_TOAST.format(goal=_join(bettered)), "good", seconds)
        for r in active:
            fill = {"goal": r.name, "time": fmt_clock(r.time), "par": fmt_clock(r.par),
                    "tier": strings.GOAL_TIER_NAMES[r.tier]}
            say(scene, "goal", (strings.GOAL_MET if r.tier > 0 else strings.GOAL_MET_SLOW).format(**fill), "good",
                seconds)
            scene.audio.play("toast")
            if r.new_best and r.best_before is not None:
                say(scene, "goal", strings.GOAL_NEW_BEST_TOAST.format(**fill), "good", seconds)
            self._plan_next()

    def liftoff(self) -> None:
        """The flight's first liftoff off the home pad, timed, against a goal never done: say what it is."""
        report, tracker = self.report, self.report.goals
        if self.said_goal or not self.free_flight or not tracker.armed or tracker.liftoff_time is None \
                or tracker.par is None or tracker.records.best(tracker.goal_id) is not None:
            return
        self.said_goal = True
        home = report.scene.system.home.id
        seconds = content_tuning.GOAL_TOAST_SECONDS
        say(report.scene, "goal", strings.GOAL_LIFTOFF.format(blurb=goals.goal_blurb(tracker.goal_id, report.names,
                                                                                   home)), "info", seconds)
        say(report.scene, "goal", strings.GOAL_LIFTOFF_PAR.format(par=fmt_clock(tracker.par)), "info", seconds)

    def _plan_next(self) -> None:
        """The active goal is met: plan the line about the goal the next flight will time, if that is new."""
        if not self.free_flight:
            return
        report = self.report
        session = report.scene.session
        asleep = report._asleep()           # noqa: SLF001 (the worlds asleep now, as FlightReport sees them)
        goal_id = goals.next_goal(session.records, asleep, report.goals.results)
        if goal_id is None or goals.default_goal(session.records, asleep, session.goal_id) != goal_id:
            return
        home = report.scene.system.home.id
        line = strings.GOAL_NEXT.format(goal=goals.goal_name(goal_id, report.names, home),
                                        blurb=goals.goal_blurb(goal_id, report.names, home))
        self.next = (line, GOAL_NEXT_AFTER_S)

    def update(self, dt: float) -> None:
        """Count down to the next goal's line, and say it when due; it waits while a card is up or on its way."""
        if self.next is None or self.report.phase != "idle":
            return
        line, left = self.next
        left -= dt
        if left > 0.0:
            self.next = (line, left)
            return
        self.next = None
        say(self.report.scene, "goal", line, "info", content_tuning.GOAL_TOAST_SECONDS)
