"""The lint's check of a story's beats and flights: what the story module says, against its script.

`check_beats(rep, story)` adds a problem for each of these (on the beat's scene
knot when it has one, else on line 1: a story module's beats have no script
line):

- routes (Beat.on_fail): only on a flight; each is (reason, n, beat id) with a reason from
  quests.FAIL_REASONS that the flight can fail for (its fail_on), n a whole number of at least 1, a beat
  that exists, and no (reason, n) twice
- far landings (Beat.on_off_target): only on a flight whose landing step (land_near) has a site and
  whose fail_on does not name "off_target"; the beat exists
- where a flight starts: Start.where is None or one of quests.START_WHERE, and only on a "landed" start;
  a "landed" start names a site of the story (with where="last", where it stands until a flight has
  come to rest)
- loadouts (Flight.loadouts): each variable is a variable name that the script sets (@set or @add)
  somewhere, its value a whole number, its fuel 0..1 (or None), its cargo_kg not below 0
- Flight.crew is a whole number, not below 0; Flight.steering a steering help mode (SAS_MODES)
- each flight's steps and triggers as steps.check_quest says: known kinds and moments, call-outs
  text.py has, a throttle cap (Flight.max_throttle) and a throttle step's mark within 0..1, and a
  crew's flight (Flight.hand_over) that flies the same rocket from the same start, with its card words
- a "lap" step's world is a world of the flight's system
- Story.lost_endings are the story's endings; the meeting rule names only the story's evidence
"""
from __future__ import annotations

import math

from game.content.story import steps
from game.content.story.lint import Report, commands_in
from game.content.story.model import Beat, Story
from game.content.story.quests import FAIL_REASONS, START_WHERE, Flight
from game.content.story.script import VAR_NAME
from game.sim.system_gen import SYSTEMS
from game.sim.vessel import SAS_MODES


def _whole(n) -> bool:
    return isinstance(n, int) and not isinstance(n, bool)


def check_beats(rep: Report, story: Story) -> None:
    script = rep.script
    ids = {b.id for b in story.beats}
    set_vars = {c.args[0] for verb in ("set", "add") for c in commands_in(script, script.knots, verb) if c.args}
    checked: set[str] = set()
    for beat in story.beats:
        knot = script.knots.get(beat.knot) if beat.knot else None
        line = knot.source_line if knot is not None else 1
        say = lambda message, line=line, beat=beat: rep.add(line, f"beat '{beat.id}': {message}")   # noqa: E731
        quest = story.quests.get(beat.quest) if beat.quest else None
        flight = quest.flight if quest is not None else None
        _check_routes(say, beat, flight, ids)
        _check_far_landing(say, beat, flight, ids)
        if quest is not None and quest.id not in checked:
            checked.add(quest.id)
            _check_flight(lambda m, q=quest.id: rep.add(1, f"flight '{q}': {m}"), flight, story, set_vars)
            for problem in steps.check_quest(quest, story.sites):
                rep.add(1, f"flight '{quest.id}': {problem}")
    for ending in story.lost_endings:
        if ending not in story.endings:
            rep.add(1, f"lost ending '{ending}' is not one of the story's endings ({', '.join(story.endings)})")
    rule = story.meeting
    if rule is not None:
        for entry in rule.must_show:
            if not isinstance(entry, str) and (not isinstance(entry, tuple) or not entry
                                               or not all(isinstance(x, str) for x in entry)):
                rep.add(1, f"the meeting's must_show entry {entry!r} must be an evidence id or a tuple of them")
        for item in rule.must_items() + ((rule.opener,) if rule.opener else ()):
            if isinstance(item, str) and item not in story.evidence:
                rep.add(1, f"the meeting names '{item}', which is not evidence of this story "
                           f"({', '.join(story.evidence) or 'none'})")


def _check_routes(say, beat: Beat, flight: Flight | None, ids: set[str]) -> None:
    if not beat.on_fail:
        return
    if flight is None:
        say("on_fail is a flight's: only a flight fails")
        return
    seen: set[tuple] = set()
    for entry in beat.on_fail:
        if not (isinstance(entry, tuple) and len(entry) == 3):
            say(f"an on_fail entry is (reason, n, beat id), not {entry!r}")
            continue
        reason, n, target = entry
        if reason not in FAIL_REASONS:
            say(f"on_fail reason '{reason}' is not a fail reason ({', '.join(FAIL_REASONS)})")
        elif reason not in flight.fail_on:
            say(f"on_fail reason '{reason}' can never happen: the flight's fail_on is {', '.join(flight.fail_on)}")
        if not _whole(n) or n < 1:
            say(f"on_fail ({reason!r}, {n!r}, ...): n counts failures, a whole number from 1")
        if target not in ids:
            say(f"on_fail goes to '{target}', which is not a beat of this story")
        if (reason, n) in seen:
            say(f"on_fail names the failure ({reason!r}, {n!r}) twice")
        seen.add((reason, n))


def _check_far_landing(say, beat: Beat, flight: Flight | None, ids: set[str]) -> None:
    if beat.on_off_target is None:
        return
    if flight is None:
        say("on_off_target is a flight's")
        return
    if beat.on_off_target not in ids:
        say(f"on_off_target goes to '{beat.on_off_target}', which is not a beat of this story")
    if not any(o.kind == "land_near" and o.site for o in flight.objectives):
        say("on_off_target needs a landing step with a site (land_near, site=...): there is nowhere to miss")
    if "off_target" in flight.fail_on:
        say("on_off_target and fail_on 'off_target' disagree: a landing elsewhere either goes on or fails")


def _check_flight(say, flight: Flight, story: Story, set_vars: set[str]) -> None:
    start = flight.start
    if start.where is not None and start.where not in START_WHERE:
        say(f"Start where='{start.where}' is not one of {', '.join(START_WHERE)}")
    if start.where is not None and start.kind != "landed":
        say(f"Start where='{start.where}' is a landed start's (this one starts {start.kind})")
    if start.kind == "landed":
        if start.site is None:
            say("a landed start names a site: where it stands (with where='last', until a flight has come to rest)")
        elif start.site not in story.sites:
            say(f"the start's site '{start.site}' is not a site of this story ({', '.join(story.sites) or 'none'})")
    for lo in flight.loadouts:
        what = f"loadout {lo.var} == {lo.value!r}"
        if not isinstance(lo.var, str) or not VAR_NAME.match(lo.var):
            say(f"{what}: '{lo.var}' is not a variable name")
        elif lo.var not in set_vars:
            say(f"{what}: the script never sets '{lo.var}' (@set or @add), so it never applies")
        if not _whole(lo.value):
            say(f"{what}: the value is a whole number")
        if lo.fuel is not None and not (isinstance(lo.fuel, (int, float)) and 0.0 <= lo.fuel <= 1.0):
            say(f"{what}: fuel is a tank's fill, 0 to 1")
        if not (isinstance(lo.cargo_kg, (int, float)) and math.isfinite(lo.cargo_kg) and lo.cargo_kg >= 0.0):
            say(f"{what}: cargo_kg is kilograms, 0 or more")
    if not _whole(flight.crew) or flight.crew < 0:
        say(f"crew is a number of people, 0 or more (not {flight.crew!r})")
    if flight.steering is not None and flight.steering not in SAS_MODES:
        say(f"steering '{flight.steering}' is not a steering help mode ({', '.join(SAS_MODES)})")
    system = SYSTEMS.get(flight.system)
    bodies = set() if system is None else {b.id for b in system.bodies} | {old for old, _ in system.aliases}
    for o in flight.objectives:
        if o.kind == "lap" and o.body not in bodies:
            say(f"the lap step '{o.id}' goes round '{o.body}', which is not a world of the "
                f"'{flight.system}' system")
