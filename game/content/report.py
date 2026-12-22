"""The flight report: what happened on a flight, said kindly.

Everything here is plain Python (no pygame), so the rules can be tested with
made-up telemetry. The pieces, in the order the data flows:

    telemetry.py      Sample, FlightRecorder (a ~10 s ring buffer plus whole-flight totals)
                      and FlightSummary, the handful of facts the rules look at
    CRASH_RULES       prioritised "probable cause" rules: the first whose test passes wins
    LANDED_RULES      the same idea for a flight that ended standing (or lying) on the ground
    "adrift"          the one other ending: coasting away from the home world with nothing
                      left to burn (the scene notices and calls `recorder.mark_adrift`)
    logbook.py        Logbook: firsts and records across flights (JSON-safe, kept in saves/)
    build_report()    the dict `game.ui.ReportCard` draws
    goal_card()       Be Fast: the goal part of that dict (time, par, best, tier, a new best,
                      the speed epithet), from a goals.GoalResult

The telemetry and logbook names are re-exported here, so
`from game.content.report import FlightRecorder, Logbook, build_report` works.

A rule is an id and a test. Its wording (two phrasings of the cause, a real
hint, the epithet the rocket earns) is in game/content/strings.py under the
same id, and its thresholds are in game/content/tuning.py. To add a rule, add
a `Rule` to one of the two tuples below and an entry with the same id to
`strings.REPORT_CRASH` or `strings.REPORT_LANDED`.

Tone: the report teaches and teases, it never scolds. A crash is "briefly
airborne".
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

from game import config
from game.content import strings, tuning
from game.content.goals import GoalResult
from game.content.logbook import Logbook  # noqa: F401  (re-exported)
from game.content.telemetry import (ADRIFT, FlightRecorder, FlightSummary, Sample,  # noqa: F401  (re-exported)
                                    fmt_clock, fmt_distance, fmt_duration, fmt_gap, fmt_speed)

FALLBACK_CRASH = "unknown"
FALLBACK_LANDED = "hop"


# ============================================================================
# Rules
# ============================================================================
@dataclass(frozen=True)
class Rule:
    """One "probable cause": an id (the key of its wording in strings.py) and a test."""

    id: str
    test: Callable[[FlightSummary], bool]
    note: str = ""            # for people reading the table; never shown


def _pad_return(s: FlightSummary) -> bool:
    short = s.flight_time < tuning.REPORT_PAD_SECONDS or s.max_height < tuning.REPORT_PAD_HEIGHT
    return s.lifted_off and s.at_home and short and not s.fuel_ran_out


def _skid(s: FlightSummary) -> bool:
    return (s.arrival_horizontal >= tuning.REPORT_SKID_SPEED
            and s.arrival_horizontal >= tuning.REPORT_SKID_RATIO * s.arrival_vertical)


# First match wins, so the order is the priority: the specific and the funny before the general.
CRASH_RULES: tuple[Rule, ...] = (
    Rule("star", lambda s: s.cause == "star", "flew into the star"),
    Rule("gas", lambda s: s.cause == "gas", "sank into a world with no ground"),
    Rule("staged_away", lambda s: s.staged_away, "dropped a stage that still had fuel and was left with no engine"),
    Rule("tumble", lambda s: s.max_spin >= tuning.REPORT_SPIN, "spinning out of control"),
    Rule("powered_dive", lambda s: s.dive_fraction >= tuning.REPORT_DIVE_FRACTION, "engine lit, nose at the ground"),
    Rule("pad_return", _pad_return, "never really left the pad"),
    Rule("sideways", lambda s: (s.arrival_tilt_deg >= tuning.REPORT_SIDEWAYS_TILT_DEG
                                and s.arrival_speed <= tuning.REPORT_SIDEWAYS_SPEED), "slow, but lying down"),
    Rule("unstaged", lambda s: s.fuel_ran_out and s.stage_waiting, "a dry stage was never let go"),
    Rule("dry", lambda s: s.fuel_ran_out, "ran out of fuel"),
    Rule("skid", _skid, "far more sideways speed than downward speed"),
    # any braking at all in the last moments: a burn that began half a second before the ground is
    # still "too late", not "unknown" (the mean throttle is then between COASTING and BURNING)
    Rule("late_burn", lambda s: s.throttle_late > tuning.REPORT_COASTING, "braking, but too late"),
    Rule("fell_back", lambda s: s.at_home and s.left_atmosphere and not s.reached_orbit and s.engine_ok,
         "above the air, never in orbit, fell home with fuel left"),
    Rule("no_brakes", lambda s: s.engine_ok and s.throttle_late <= tuning.REPORT_COASTING,
         "fuel and an engine, but it never braked"),
)
LANDED_RULES: tuple[Rule, ...] = (
    Rule("landed_tipped", lambda s: not s.upright, "at rest, on its side"),
    Rule("landed_rough", lambda s: s.parts_lost > 0, "at rest, minus a few parts"),
    Rule("woke_world", lambda s: s.woke, "the landing woke a world (the hook)"),
    Rule("landed_far", lambda s: not s.at_home, "a safe landing on another world"),
    Rule("home_from_orbit", lambda s: s.left_atmosphere and s.reached_orbit, "in orbit, and safely home"),
    Rule("home_from_space", lambda s: s.left_atmosphere, "above the air and safely home"),
    Rule("hop", lambda s: True, "a short safe flight on the home world"),
)


def classify(summary: FlightSummary) -> str:
    """The id of the first rule that fits this flight (a fallback id if none does)."""
    if summary.outcome == ADRIFT:
        return ADRIFT
    landed = summary.outcome == "landed"
    for rule in (LANDED_RULES if landed else CRASH_RULES):
        if rule.test(summary):
            return rule.id
    return FALLBACK_LANDED if landed else FALLBACK_CRASH


def rule_text(rule_id: str, landed: bool) -> dict:
    """The wording for a rule id, falling back to the generic entry if a writer removed one."""
    table = strings.REPORT_LANDED if landed else strings.REPORT_CRASH
    return table.get(rule_id) or table[FALLBACK_LANDED if landed else FALLBACK_CRASH]


def stamp_for(summary: FlightSummary, new_firsts: int = 0) -> str:
    """Which of the four stamps the card gets (an id in strings.REPORT_STAMPS)."""
    if summary.outcome == "landed":
        return "textbook" if summary.upright and summary.parts_lost == 0 else "close"
    return "progress" if new_firsts > 0 else "try"


# ============================================================================
# The card
# ============================================================================
def stat_rows(summary: FlightSummary) -> list[tuple[str, str]]:
    """The (label, value) rows of numbers for the card."""
    label = strings.REPORT_STATS
    rows = [
        (label["time"], fmt_duration(summary.flight_time)),
        (label["height"], fmt_distance(summary.max_height)),
        (label["speed"], fmt_speed(summary.max_speed)),
    ]
    if summary.outcome != ADRIFT:           # it has not arrived anywhere
        rows.append((label["arrival"], fmt_speed(summary.arrival_speed)))
    rows.append((label["fuel"], strings.REPORT_FUEL_VALUE.format(percent=summary.fuel_left * 100.0)))
    if summary.parts_start > 0:
        rows.append((label["parts"], strings.REPORT_PARTS_VALUE.format(left=summary.parts_left,
                                                                       total=summary.parts_start)))
    return rows


def speed_epithet(result: GoalResult | None) -> str:
    """The title a met goal earns ("the Whistle-Stop"); "" if the goal was not met."""
    if result is None or not result.met:
        return ""
    if result.tier <= 0:
        return strings.GOAL_EPITHET_SLOW
    titles = strings.GOAL_EPITHETS.get(result.goal_id) or ()
    return titles[min(result.tier, len(titles)) - 1] if titles else strings.GOAL_EPITHET_SLOW


def goal_card(result: GoalResult | None, splits: Iterable[GoalResult] = ()) -> dict | None:
    """The goal part of the card: what the clock said and what it means. None when the flight was not timed.

    Keys: id, name, met, time, par, best, best_before (seconds, best ones may be None), time_text,
    par_text, best_text, new_best, tier (0..3), tier_name, epithet (the speed epithet, "" unless met),
    line (one sentence), best_line (the new-best moment, or how close it came), hint (a real tip for
    a quicker flight, only when the goal was met over par: "" when it was met in time, and "" when it was
    not met, where the card's recommendation already says how to get there), rows ((label, value) pairs),
    and splits (the other goals met on the way, as (name, time_text, tier_name)).
    """
    if result is None:
        return None
    label = strings.GOAL_CARD_ROWS
    time_text = fmt_clock(result.time)
    if result.met:
        line = strings.GOAL_CARD_MET.format(goal=result.name, time=time_text)
        if result.new_best:
            best_line = (strings.GOAL_CARD_FIRST if result.best_before is None
                         else strings.GOAL_CARD_FASTER.format(gap=fmt_gap(result.best_before - result.time)))
        elif result.best_before is not None:
            best_line = strings.GOAL_CARD_SLOWER.format(gap=fmt_gap(result.time - result.best_before))
        else:
            best_line = ""
        tier_name = strings.GOAL_TIER_NAMES[max(0, min(result.tier, len(strings.GOAL_TIER_NAMES) - 1))]
    else:
        line = strings.GOAL_CARD_NOT_YET.format(goal=result.name, time=time_text)
        best_line, tier_name = "", ""
    rows = [(label["time"], time_text), (label["par"], fmt_clock(result.par)), (label["best"], fmt_clock(result.best))]
    if result.met:
        rows.append((label["tier"], tier_name))
    over_par = result.met and result.tier == 0          # QUICKER: only for a goal met, but slowly
    return {
        "id": result.goal_id, "name": result.name, "met": result.met,
        "time": result.time, "par": result.par, "best": result.best, "best_before": result.best_before,
        "time_text": time_text, "par_text": fmt_clock(result.par), "best_text": fmt_clock(result.best),
        "new_best": bool(result.met and result.new_best), "tier": result.tier if result.met else 0,
        "tier_name": tier_name, "epithet": speed_epithet(result), "line": line, "best_line": best_line,
        "hint": strings.GOAL_HINTS.get(result.goal_id, "") if over_par else "",
        "rows": rows,
        "splits": [(s.name, fmt_clock(s.time), strings.GOAL_TIER_NAMES[max(0, min(s.tier, 3))])
                   for s in splits if s.met and s.goal_id != result.goal_id],
    }


def build_report(summary: FlightSummary, *, name: str, flight_no: int, firsts: Iterable[str] = (),
                 body_name: str = "", variant: int | None = None, goal: GoalResult | None = None,
                 splits: Iterable[GoalResult] = (), all_awake: bool = False) -> dict:
    """The dict `game.ui.ReportCard.draw` takes, for a flight that crashed or landed.

    name        the rocket's full name ("Patient Kettle Mk II")
    flight_no   printed on the card; also picks which of a rule's two phrasings is used
    firsts      lines from `Logbook.claim` (the last tuning.REPORT_MAX_FIRSTS are shown)
    body_name   display name of the world it ended on
    variant     0 or 1 to force a phrasing (default: alternate by flight number)
    goal        Be Fast: the timed goal the card is about (GoalTracker.card_result()), or None
    splits      every goal met on the flight (GoalTracker.splits())
    all_awake   no world is left asleep: a rule's "hint_all_awake" is said instead of its "hint"

    Besides the keys the card reads, the dict carries "kind" ("crash",
    "landed" or "adrift") and "rule" (the rule id) for the scene and for tests,
    "goal" (goal_card(), or None for an untimed flight) and "speed_epithet"
    (the title the goal earned, "" if none: shown beside or instead of "epithet").
    """
    landed = summary.outcome == "landed"
    adrift = summary.outcome == ADRIFT
    rule_id = classify(summary)
    text = rule_text(rule_id, landed)
    causes: Sequence[str] = text.get("cause") or ("",)
    pick = (flight_no - 1) if variant is None else variant
    fill = {
        "body": body_name or summary.body_id,
        "legs": f"{config.SAFE_LANDING_SPEED:g}",
        "bare": f"{config.SAFE_LANDING_SPEED_NO_LEGS:g}",
    }
    advice = (text.get("hint_all_awake") if all_awake else None) or text.get("hint", "")
    lines = list(firsts)
    stamp, ink = strings.REPORT_STAMPS[stamp_for(summary, len(lines))]
    if landed:
        hints = strings.REPORT_HINTS_LANDED
    else:
        hints = strings.REPORT_HINTS_ADRIFT if adrift else strings.REPORT_HINTS_CRASH
    return {
        "kind": "landed" if landed else (ADRIFT if adrift else "crash"),
        "rule": rule_id,
        "name": name,
        "epithet": str(text.get("epithet", "")),
        "flight_no": int(flight_no),
        "world": body_name or summary.body_id,
        "title": strings.REPORT_TITLE,
        "stats": stat_rows(summary),
        "cause": str(causes[pick % len(causes)]).format(**fill),
        "recommendation": str(advice).format(**fill),
        "firsts": lines[-tuning.REPORT_MAX_FIRSTS:],
        "stamp": stamp,
        "stamp_kind": ink,
        "hints": list(hints),
        "goal": goal_card(goal, splits),
        "speed_epithet": speed_epithet(goal),
    }
