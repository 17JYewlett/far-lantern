"""The stories as data: registry, cast, knots, clocks, beats, quests, sites, evidence, run-time budgets.

Round Before Tea, the tutorial, has its own file too (test_story_round_before_tea.py)."""
from __future__ import annotations

import pytest

from game import theme
from game.content.key_words import keyboard as said_on_keys      # key words, as the keyboard says them
from game.content.story import cast, evidence, quests, stories, text, tuning
from game.content.story.model import BEAT_KINDS
from game.content.story.quests import OBJECTIVE_KINDS, START_KINDS, STORY_EVENTS, STORY_PARTS
from game.content.story.runner import BACKDROP_TIMES
from game.sim import MISSION_STARTS, SYSTEMS, generate_system, mission_designs
from game.sim import clock as sim_clock
from game.sim.events import EVENT_KINDS
from game.sim.parts import CATALOG

SPEC_CAST = {
    "frost_morning": ("YOU", "TALLOW", "SCONCE", "VOTIVE", "GAUGE", "EMBER", "MOSS", "NARRATOR"),
    "red_dust": ("YOU", "RHEE", "JUNO", "PIP", "MISSION", "NARRATOR"),
    "io_eruption": ("YOU", "HALE", "FENN", "WREN", "LARK", "NARRATOR"),
    "round_before_tea": ("YOU", "TALLOW", "GAUGE", "NARRATOR"),
}
SPEC_ENTRIES = {
    "frost_morning": ("shop", "records", "meeting", "too_late", "held", "launched", "ending_held",
                      "ending_pulled_away", "ending_lost", "credits"),
    "red_dust": ("call", "far", "walk", "boarding", "ending_rescued", "ending_apart", "ending_snug",
                 "ending_silence"),
    "io_eruption": ("call", "camp", "ending_lifted_data", "ending_lifted", "ending_sheltered", "ending_ash"),
    "round_before_tea": ("morning", "ending_twice", "ending_home", "ending_tea"),
}
SPEC_ENDINGS = {                       # best first (the picker shows the best reached); the lost ones last
    "frost_morning": (("held", "pulled_away", "lost"), ("lost",)),
    "red_dust": (("rescued", "apart", "snug", "silence"), ("silence",)),
    "io_eruption": (("lifted_data", "lifted", "sheltered", "ash"), ("ash",)),
    "round_before_tea": (("twice", "home", "tea"), ()),
}
SPEC_RADIO = {
    "frost_morning": {"radio_light_stall", "radio_liftoff", "radio_above_air", "radio_pressure_pulse",
                      "radio_chute_stall", "radio_chute_open", "radio_landed_ok", "radio_landed_far",
                      "radio_too_fast", "radio_crashed", "radio_dawn_warning", "radio_liftoff_held",
                      "radio_orbit_held", "radio_liftoff_dawn", "radio_seal_leak", "radio_abort_fired",
                      "radio_abort_chute", "radio_pod_down", "radio_abort_missed"},
    "red_dust": {"radio_deorbit", "radio_deorbit_chute", "radio_chute_open", "radio_near_base", "radio_landed_ok",
                 "radio_landed_far", "radio_too_fast", "radio_crashed", "radio_hop_lift", "radio_hop_lean",
                 "radio_hop_cut", "radio_hop_far", "radio_liftoff", "radio_orbit", "radio_storm_warning",
                 "radio_storm_hits", "radio_earth_late"},
    "io_eruption": {"radio_near_camp", "radio_burn", "radio_landed_ok", "radio_landed_far", "radio_too_fast",
                    "radio_crashed", "radio_adrift", "radio_erupts", "radio_erupts_landed", "radio_up_start",
                    "radio_liftoff",
                    "radio_up_power", "radio_up_leaning", "radio_up_off_stall", "radio_up_coasting",
                    "radio_up_top_stall", "radio_orbit", "radio_landed_back", "radio_adrift_up",
                    "radio_erupts_below", "radio_up_hale_flies", "radio_erupts_below_crew",
                    "radio_warning"},   # radio_up_hale_flies and radio_erupts_below_crew: the crew's flight's
                    # (Flight.hand_over: "Let Hale fly it"), whose knots are the quest's too
    "round_before_tea": {"radio_light_stall", "radio_liftoff", "radio_lean_stall", "radio_leaning", "radio_off_stall",
                         "radio_coasting_up", "radio_prograde_stall", "radio_prograde", "radio_warp_stall",
                         "radio_warp", "radio_orbit_stall", "radio_orbit", "radio_landed_back", "radio_home",
                         "radio_retro_stall", "radio_retro", "radio_burn_stall", "radio_burn", "radio_cut_stall",
                         "radio_coasting_down", "radio_chute_stall", "radio_chute_open", "radio_ease_stall",
                         "radio_eased", "radio_down", "radio_too_fast", "radio_tea_warning", "radio_tea_poured", "radio_crashed",
                         "radio_again", "radio_halfway", "radio_twice_round"},   # radio_home jumps on to
                         # radio_home_twice, as Red Dust's radio_liftoff does to radio_liftoff_heavy: not a trigger's
}
ALL = [stories.get(s) for s in stories.STORY_ORDER]


# ================================================================== registry
def test_four_stories_for_the_picker(monkeypatch):
    from game import config
    monkeypatch.setattr(config, "TUTORIAL", True)
    assert stories.STORY_ORDER == ("frost_morning", "red_dust", "io_eruption", "round_before_tea")
    listing = stories.listing()
    assert [i.id for i in listing] == list(stories.STORY_ORDER)
    assert [i.title for i in listing] == ["Frost Morning", "Red Dust", "Warm Ground", "Round Before Tea"]
    assert [i.run_time_label for i in listing] == ["About 5 min", "About 4 min", "About 4 min", "About 3 min"]
    assert [i.clock_label for i in listing] == ["DAWN IN", "STORM IN", "ERUPTION IN", "TEA IN"]
    assert all(i.blurb and i.run_time <= tuning.RUN_TIME_MAX_S for i in listing)
    assert stories.find("nope") is None and stories.find(None) is None
    with pytest.raises(KeyError):
        stories.get("nope")


@pytest.mark.parametrize("story", ALL, ids=lambda s: s.id)
def test_the_spec_cast_entries_and_radio_knots(story):
    assert tuple(story.cast) == SPEC_CAST[story.id]
    assert set(story.scene_knots) == set(SPEC_ENTRIES[story.id])
    assert set(story.radio_knots) == SPEC_RADIO[story.id]
    played = {k for q in story.quests.values() for k in q.radio_knots}
    assert played == set(story.radio_knots), played ^ set(story.radio_knots)


def test_the_clocks_fit_the_run_time_rule():
    # docs/DECISIONS.md entry 33: a whole run stays near 5 minutes, so each clock is shorter than that
    for story in stories.STORY_ORDER:
        assert 0.0 < tuning.CLOCK_S[story] <= tuning.RUN_TIME_MAX_S


# ================================================================== the cast
@pytest.mark.parametrize("story", ALL, ids=lambda s: s.id)
def test_the_cast_has_names_voices_and_existing_theme_roles(story):
    for role in cast.theme_roles(story.cast.values()):
        assert hasattr(theme.ACTIVE, role), role
        assert len(getattr(theme.ACTIVE, role)) in (3, 4)
    for m in story.cast.values():
        assert m.story == story.id and m.name == text.CAST_NAMES[story.id][m.key] and isinstance(m.role, str)
        assert m.voice.base_hz > 0 and m.voice.syllables_per_s > 0 and 0 <= m.voice.spread < 1
        if m.key != cast.NARRATOR:
            assert m.name and m.portrait
    narrator = story.cast[cast.NARRATOR]
    assert narrator.portrait is None and narrator.voice.volume == 0.0


def test_lantern_folk_have_flames_and_the_crew_have_helmets():
    frost, red, io, tea = ALL
    for lantern_folk in (frost, tea):
        assert all(m.flame is not None and m.helmet is None for k, m in lantern_folk.cast.items() if k != cast.NARRATOR)
    for crew, radio in ((red, "MISSION"), (io, "LARK")):           # people in helmets, and a voice on the radio
        assert all(m.helmet is not None for k, m in crew.cast.items() if k not in (cast.NARRATOR, radio))
        assert crew.cast[radio].voice.radio and crew.cast[radio].helmet is None
    assert frost.cast["TALLOW"].voice.base_hz < frost.cast["GAUGE"].voice.base_hz       # low and slow
    assert red.cast["RHEE"].voice.syllables_per_s < red.cast["PIP"].voice.syllables_per_s


def test_the_moods_are_the_spec_moods():
    assert cast.MOODS == ("calm", "warm", "worried", "firm", "bright", "small", "shaken", "glad", "tired", "proud")


# ================================================================== the beats
@pytest.mark.parametrize("story", ALL, ids=lambda s: s.id)
def test_beats_are_well_formed(story):
    ids = [b.id for b in story.beats]
    assert len(ids) == len(set(ids)) and story.beats[-1].kind == "card"
    for b in story.beats:
        assert b.kind in BEAT_KINDS
        assert (b.kind == "scene") == (b.knot is not None)
        assert (b.kind == "flight") == (b.quest is not None) and (b.quest is None or b.quest in story.quests)
        for target in b.targets():                         # next, branches, on_out, on_fail, on_off_target
            assert target in ids, (b.id, target)
        assert b.kind == "card" or b.next is not None
        assert b.kind == "flight" or not (b.on_fail or b.on_off_target), b.id
        if b.on_fail:
            fail_on = story.quests[b.quest].flight.fail_on
            assert all(reason in fail_on and n >= 1 for reason, n, _ in b.on_fail), b.on_fail
        b.conditions()                                         # the branch conditions parse
        assert set(b.rewards) <= set(story.evidence) and (not b.rewards or b.kind == "flight")
        assert not b.interrupt or b.on_out is not None
        assert story.budget(b.id) > 0
    assert set(story.endings) == set(story.ending_knots())
    assert all(ending in text.ENDING_TITLES and ending in text.ENDING_LINES for ending in story.endings)
    assert (story.endings, story.lost_endings) == SPEC_ENDINGS[story.id]


def _routes(story):
    """Every route through the beats (branches, clock-outs, far landings, routed failures), as lists of beat
    ids, retries left out."""
    out, todo = [], [[story.first_beat.id]]
    while todo:
        route = todo.pop()
        b = story.beat(route[-1])
        if b.kind == "card":
            out.append(route)
            continue
        todo.extend(route + [n] for n in b.targets() if n not in route)
    return out


@pytest.mark.parametrize("story", ALL, ids=lambda s: s.id)
def test_every_route_fits_the_run_time_rule(story):
    routes = _routes(story)
    assert routes
    for route in routes:
        # Played the intended way the clock never runs out, so a route's time is its budgets ...
        if not any(story.beat(a).on_out == b for a, b in zip(route, route[1:])):
            assert sum(story.budget(b) for b in route) <= tuning.RUN_TIME_MAX_S, route
    reached = {b for r in routes for b in r}
    assert reached == {b.id for b in story.beats}             # every beat is on some route
    endings = {story.beat(b).ending for r in routes for b in r} - {None}
    assert endings == set(story.endings)


@pytest.mark.parametrize("story", ALL, ids=lambda s: s.id)
def test_a_lost_ending_is_only_ever_a_routed_failure(story):
    """docs/DECISIONS.md: three endings lose a crew. They are never shown: only a flight's routed failure
    (Beat.on_fail) reaches one, the director cuts away before the loss, and the scene tells it afterwards."""
    lost = {b.id for b in story.beats if b.ending in story.lost_endings}
    assert len(lost) == len(story.lost_endings)
    for b in story.beats:
        routed = {t for _, _, t in b.on_fail}
        others = set(b.targets()) - routed
        assert not (others & lost), (b.id, others & lost)             # no plain next, branch or clock-out
    reached = {t for b in story.beats for _, _, t in b.on_fail}
    assert lost <= reached
    assert all(story.beat(b).kind == "scene" for b in lost)            # told in a scene, never flown


# ================================================================== quests
@pytest.mark.parametrize("story", ALL, ids=lambda s: s.id)
def test_quest_flights_are_well_formed(story):
    designs = mission_designs()
    for q in story.quests.values():
        f = q.flight
        assert q.title and q.teaches and f.design_name
        assert f.time in BACKDROP_TIMES and f.time in sim_clock.TIMES_OF_DAY and f.start.kind in START_KINDS
        assert f.design in designs and MISSION_STARTS[f.design].system == f.system and f.system in SYSTEMS
        bodies = {b.id for b in generate_system(system=f.system).bodies}
        assert f.start.body in bodies and all(o.body in bodies for o in f.objectives)
        assert f.start.site is None or f.start.site in story.sites
        assert set(f.fail_on) <= set(quests.FAIL_REASONS)
        ids = [o.id for o in f.objectives]
        assert len(ids) == len(set(ids))
        for o in f.objectives:
            assert o.quest == q.id and o.kind in OBJECTIVE_KINDS
            assert o.label and "{" not in said_on_keys(o.label)
            assert set(f.prerequisites(o)) <= set(ids)
            if o.kind == "land_near":
                assert story.sites[o.site].body == o.body and o.radius > 0 and o.site in text.SITE_NAMES
        for trig in f.triggers:
            assert trig.unless is None or trig.unless in ids
            assert trig.after is None or trig.after in ids
            if trig.on.startswith(("objective:", "missed:")):
                assert trig.on.split(":", 1)[1] in ids, trig
            if trig.on.startswith("near:"):
                assert trig.on[5:] in story.sites
            if trig.on.startswith("clock:"):
                assert trig.on[6:] in ("warning", "danger", "out")
            if trig.on.startswith("event:"):
                assert trig.on[6:] in set(EVENT_KINDS) | STORY_EVENTS, trig


def test_quest_ids_are_unique_across_stories():
    ids = [q for s in ALL for q in s.quests]
    assert len(ids) == len(set(ids)) and set(stories.all_quests()) == set(ids)


def test_every_part_the_stories_name_exists_or_is_one_the_sim_owes():
    assert quests.PENDING_PARTS == STORY_PARTS - set(CATALOG)
    assert quests.PENDING_EVENTS == STORY_EVENTS - set(EVENT_KINDS)
    for s in ALL:
        for q in s.quests.values():
            unknown = q.flight.referenced_parts() - set(CATALOG) - STORY_PARTS
            assert not unknown, (q.id, unknown)


def test_the_abort_timing_comes_from_one_place():
    f = stories.get("frost_morning").quests["dawn_launch"].flight
    leak = [t for t in f.triggers if t.radio == "radio_seal_leak"][0]
    assert leak.on == "event:failure" and f.failure.after_liftoff == tuning.SEAL_LEAK_AFTER_LIFTOFF_S
    abort = [o for o in f.objectives if o.kind == "escape_fired"][0]
    assert (abort.deadline, abort.deadline_from) == (tuning.ABORT_WINDOW_S, "failure") and tuning.ABORT_WINDOW_S == 3.0
    assert f.retry_rewind == tuning.RETRY_REWIND_S and f.failure.kind == "joint_leak"


def test_the_story_sites_are_the_sims_sites():
    from game.sim.missions import IO_CAMP_ANGLE
    for s in ALL:
        system = generate_system(system=s.quests[next(iter(s.quests))].flight.system)
        bodies = {b.id for b in system.bodies}
        for name, site in s.sites.items():
            if name in system.sites:                          # a place the sim names: the same place
                assert system.sites[name] == (site.body, site.angle), (s.id, name)
            else:                                             # the story's own place, on one of the system's worlds
                assert site.body in bodies and site.body != system.home.id, (s.id, name)
    io = stories.get("io_eruption").sites
    assert io["camp"].angle == IO_CAMP_ANGLE                  # where the Io lander's start orbit counts from


def test_red_dust_lands_near_the_base_and_climbs_to_orbit_on_mars():
    red = stories.get("red_dust")
    land = red.quests["down"].flight.objectives[0]
    assert (land.kind, land.site, land.radius, land.max_speed) == ("land_near", "base", 100.0, 5.0)
    assert red.quests["down"].flight.start.kind == "orbit" and red.quests["up"].flight.start.kind == "landed"
    up = red.quests["up"].flight.objectives          # lift off on its own keyed plate, then climb to orbit
    assert [(o.id, o.kind, o.callout) for o in up] == [("lift", "liftoff", "full"), ("orbit", "reach_orbit", None)]
    assert [o.label for o in up] == ["Lift off on full power", "Climb back to orbit"]
    assert text.CALLOUTS["full"] == ("Z", "Full power")
    # landing far or a little hard is a radio line; losing the engine fails it, and so do leaving Mars for good
    # (never a drift until the storm) and the base gone by in orbit on the way down (back to the run-in)
    assert red.quests["down"].flight.fail_on == ("crashed", "part_lost", "adrift", "passed")
    assert red.quests["hop"].flight.fail_on == red.quests["up"].flight.fail_on == ("crashed", "part_lost", "adrift")
    assert "Mars" in text.QUEST_FAIL_HINTS["up"]["adrift"]
    for quest in ("down", "up"):
        assert red.quests[quest].flight.keep_parts == ("engine_s",)


# ================================================================== evidence
def test_frost_mornings_evidence_sources():
    frost = stories.get("frost_morning")
    assert set(frost.evidence) == set(evidence.EVIDENCE_IDS)
    assert frost.evidence_source("stiff_seal") == ("flight", "cold_soak")
    assert frost.evidence_source("chart_all") == frost.evidence_source("chart_damaged") == ("scene", "meeting")
    assert frost.evidence_source("memo") == ("scene", "records")       # the records room, instead of the test
    assert frost.beat("cold_soak").rewards == ("stiff_seal",)
    assert frost.beat("shop").branch == (("searched", "records"),) and frost.beat("records").next == "meeting"
    assert frost.meeting.must_show == (("stiff_seal", "memo"), "chart_all")     # the seal or the memo, and the chart
    assert frost.meeting.opener == "chart_damaged"
    assert frost.meeting.must_hear == ("ask_tallow",)                      # "It worked last time" 
    assert frost.demo_shows == {"seal_cup": "stiff_seal"}
    assert all(e.story == "frost_morning" and e.title and e.line for e in evidence.EVIDENCE.values())
    assert all(stories.get(s).evidence == {} and stories.get(s).meeting is None
               for s in ("red_dust", "io_eruption", "round_before_tea"))


def test_the_cold_joint_test_is_four_taught_steps_with_their_numbers_from_one_place():
    frost = stories.get("frost_morning")
    f = frost.quests["cold_soak"].flight
    assert [(o.id, o.kind, o.callout) for o in f.objectives] == [
        ("light", "liftoff", "light"), ("above_air", "above_air", "climb"), ("soak", "soak", "soak"),
        ("chute", "chute_open", "chute"), ("home", "land_near", "land")]
    assert all(o.parts == ("canister",) for o in f.objectives if o.id in ("above_air", "soak", "home"))
    assert f.fuel is None and MISSION_STARTS["cold_soak"].fuel == pytest.approx(0.10)     # the rocket's own
    home = generate_system(system=f.system).get("earth")
    assert home.atmosphere_height == 140.0
    labels = {o.id: o.label for o in f.objectives}
    assert "140 m" in labels["above_air"] and f"{tuning.SOAK_S:.0f} s" in labels["soak"]
    assert "200 m" in labels["home"] and "6 m/s" in labels["home"]
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    from game.scenes import story_overlay as so
    from game.ui import fonts, kit
    pygame.font.init()
    kit.set_window((1024, 576))
    room = so.OBJ_W_MAX - 2 * so.OBJ_PAD - kit.text_width("00 ") - kit.TICK - so.OBJ_PAD
    rows = {o.id: len(fonts.pixel_face(1).wrap(o.label, room)) for o in f.objectives}
    assert rows == {"light": 1, "above_air": 1, "soak": 1, "chute": 1, "home": 2}, rows
    triggers = {t.on: t for t in f.triggers}
    assert triggers["objective:soak"].radio == "radio_pressure_pulse"
    assert triggers["stalled:chute"].delay == tuning.SOAK_CHUTE_STALL_S
    assert frost.beat("cold_soak").rewards == ("stiff_seal",) and frost.beat("cold_soak").skippable
    shop = " ".join(line.text for line in _scene_lines(frost, "shop"))          # numbers said aloud (fly_test)
    assert "140 metres" in shop and "Ten per cent" in shop
    assert {3.0: "Three seconds"}[tuning.SOAK_S] in shop
    dawn = frost.quests["dawn_launch"].flight
    assert {t.on: t.radio for t in dawn.triggers}["objective:chute"] == "radio_abort_chute"   # not the canister's


def _knot_lines(story, knot):
    from game.content.story.script import Line, load
    return [n for n in load(story.script_path).knots[knot].nodes if isinstance(n, Line)]


def _scene_knots(story, entry):
    """The knots a scene can play from its entry knot (jumps and choices, END left out), in the order reached."""
    from game.content.story.script import load
    knots = load(story.script_path).knots
    out, todo = [], [entry]
    while todo:
        name = todo.pop(0)
        if name in out or name not in knots:
            continue
        out.append(name)
        todo.extend(t for t, _ in knots[name].targets())
    return out


def _scene_lines(story, entry):
    return [line for knot in _scene_knots(story, entry) for line in _knot_lines(story, knot)]


def _scene_commands(story, entry):
    return [step for knot in _scene_knots(story, entry) for step in _knot_commands(story, knot)]


def _knot_commands(story, knot):
    from game.content.story.script import Command, Line, load
    return [(n.verb, n.args) if isinstance(n, Command) else ("line", n.speaker)
            for n in load(story.script_path).knots[knot].nodes if isinstance(n, (Command, Line))]


def test_frost_mornings_shop_says_who_is_aboard_what_a_seal_does_and_cuts_to_the_test_rig():
    """A new player (2026-11-28 playtest): the Long Lantern first, her crew and her job, the seal and what the
    cold does to it, a word of luck to one of the crew, then the fork: the Sample Kettle on its own pad for the
    test, or the records room for Tallow's memo. The shop's lines run on through the knots it reaches."""
    frost = stories.get("frost_morning")
    assert _scene_knots(frost, "shop") == ["shop", "luck_ember", "luck_moss", "fork", "fly_test", "search"]
    shop = " ".join(line.text for line in _scene_lines(frost, "shop"))
    for words in ("Long Lantern", "Votive", "Ember", "Moss", "Europa", "rubber seal", "joint", "sideways",
                  "Sconce", "Sample Kettle", "memo"):
        assert words in shop, words
    steps = _scene_commands(frost, "shop")
    assert steps[0] == ("backdrop", ("shop", "night"))                   # the Long Lantern (story_stage.PLACES)
    demo, off, test_pad = (steps.index(s) for s in (("demo", ("seal_squeeze",)), ("demo", ("off",)),
                                                     ("backdrop", ("test_pad", "night"))))
    assert demo < off < test_pad                                         # the diagram goes before the test rig
    assert ("backdrop", ("test_pad", "night")) in _knot_commands(frost, "fly_test")   # only on the test's way
    assert ("set", ("searched", "1")) in _knot_commands(frost, "search")
    records = _knot_commands(frost, "records")
    assert ("evidence", ("add", "memo")) in records and ("show", ("memo",)) in records
    assert any(verb == "spend" for verb, _ in records)                  # the search costs dawn, as a flight would
    assert "Sample Kettle" not in " ".join(line.text for line in _knot_lines(frost, "shop")[:4])
    assert "new hands" not in shop.lower()                               # Tallow has flown with you before
    meeting = " ".join(line.text for line in _knot_lines(frost, "meeting"))
    assert "Director Sconce" in meeting and "decide" in meeting           # who he is, and that it is his call
    launched = said_on_keys(" ".join(line.text for line in _knot_lines(frost, "launched")))
    assert "abort switch" in launched and "E fires the escape tower" in launched and "three seconds" in launched
    assert "Europa" in " ".join(line.text for line in _knot_lines(frost, "ending_held"))
    credits = _knot_lines(frost, "credits")
    assert all(line.speaker == "NARRATOR" for line in credits)            # no thanks for playing before it
    assert not any("playing" in line.text.lower() for line in credits)


def test_the_seal_diagrams_captions_fit_their_panels_at_every_size():
    import os
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    from game.ui import evidence as board
    from game.ui import kit
    pygame.font.init()
    frost = stories.get("frost_morning")
    assert set(frost.demos) <= set(text.DEMO_CAPTIONS) <= set(board.DEMO_PANELS)
    assert text.DEMO_HEADING
    for size in ((1600, 900), (1280, 720), (1024, 576), (1920, 1080)):
        kit.set_window(size)
        w, h = kit.logical_size(size)
        r = board.board_rect(w, h, 40, h - 80, 0, "demo")
        panel = (r.w - 2 * board.INSET - 2 * board.PANEL_GAP) // 3
        for demo, captions in text.DEMO_CAPTIONS.items():
            assert len(captions) == 3 and all(captions), demo
            assert all(kit.text_width(c) <= panel for c in captions), (size, demo, panel)


def test_the_story_labels_name_earth_and_the_rescue_counts_four():
    labels = " ".join(str(v) for table in (text.STORY_BLURBS, text.QUEST_TEACHES, text.OBJECTIVES, text.ENDING_LINES)
                      for v in table.values())
    labels += " ".join(h for hints in text.QUEST_FAIL_HINTS.values() for h in hints.values())
    assert "Tarn" not in labels and "Earth" in text.STORY_BLURBS["round_before_tea"]
    assert "four" in text.ENDING_LINES["rescued"] and "Three" not in text.ENDING_LINES["rescued"]
    red = " ".join(line.text for line in _knot_lines(stories.get("red_dust"), "ending_rescued"))
    assert "Still four" in red                                            # Rhee counts the pilot in


def test_the_chart_teaches_cold_means_damage_only_with_every_flight():
    damaged = evidence.chart_points("chart_damaged")
    every = evidence.chart_points("chart_all")
    assert len(every) == 12 and [f.number for f in every] == list(range(1, 13))
    assert sorted(f.temp_c for f in damaged) == [13.0, 16.0, 18.0, 24.0]
    assert abs(evidence.trend(damaged)) < 0.4                     # the damaged flights alone look like noise
    assert any(f.temp_c >= 20.0 for f in damaged)                 # with a warm damaged flight (Sconce's case)
    assert evidence.trend(every) < -0.7                           # every flight: cold means damage
    lo, hi = tuning.CHART_TEMP_RANGE_C
    assert all(lo <= f.temp_c <= hi and 0 <= f.damage <= tuning.DAMAGE_MAX for f in every)
    assert all(f.temp_c > tuning.LAUNCH_AIR_C["dawn"] for f in every)  # tomorrow is colder than any flight
    assert all(f.damage > 0 for f in every if f.temp_c < 19.0) and all(f.temp_c >= 19.0 for f in every if not f.damage)
    with pytest.raises(KeyError):
        evidence.chart_points("chart_of_feelings")
    assert len(text.DAMAGE_LABELS) == tuning.DAMAGE_MAX + 1


def test_the_two_coldest_flights_are_newer_than_the_damaged_chart_and_badly_scorched():
    coldest = sorted(evidence.FLIGHTS, key=lambda f: f.temp_c)[:2]
    assert all(f.damage == tuning.DAMAGE_MAX and f.number > tuning.DAMAGED_CHART_UP_TO for f in coldest)
    assert all(f not in evidence.chart_points("chart_damaged") for f in coldest)


def test_nothing_in_the_story_engine_imports_pygame_or_moderngl():
    import subprocess
    import sys
    code = ("import sys; import game.content.story, game.content.story.lint, game.content.story.lint_meeting, "
            "game.content.story.flow, game.content.story.records; "
            "print(sorted(m for m in ('pygame', 'moderngl') if m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                         cwd=str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    assert out.stdout.strip() == "[]", out.stdout + out.stderr
