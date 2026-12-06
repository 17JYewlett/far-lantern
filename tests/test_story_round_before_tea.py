"""Round Before Tea, the tutorial (game/content/story/stories/round_before_tea.py), headless.

The story as data (its steps, keys, numbers and words), the picker switch
(config.TUTORIAL), the rocket, and both flights flown through the real
director by a first pilot who does what each call-out says: up and round,
then home under the chute with a touch of throttle. Also: an early X lands it
back for a fresh start, faster time stops itself before the top, the tea
clock counts real seconds however fast time runs, a Z too early or a lean too
small ends in the "adrift" hint card (never a drift until the tea), and every
plate shows its key only when pressing it now is right.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import math  # noqa: E402
import re  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from game import config  # noqa: E402
from game.content.key_words import keyboard as said_on_keys  # noqa: E402  (a line's key words, as the keyboard says them)
from game.content.story import steps, stories, text  # noqa: E402
from game.content.story import tuning as T  # noqa: E402
from game.content.story.script import Line, load  # noqa: E402
from game.scenes import flight_controls as keys  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from game.scenes import tuning as scene_tuning  # noqa: E402
from game.sim import World, generate_system, mission_designs  # noqa: E402
from game.sim.missions import MISSION_STARTS  # noqa: E402
from game.ui import style  # noqa: E402
from test_story_director import FakeScene, fly, run_at  # noqa: E402
from test_story_scripts import _play  # noqa: E402

ID = "round_before_tea"
STORY = stories.get(ID)
UP = STORY.quests["first_up"].flight
HOME = STORY.quests["first_home"].flight


def in_hand(d: sd.StoryDirector) -> str | None:
    tr = d.tracker
    o = next((o for o in tr.flight.objectives if tr.is_active(o)), None) if tr is not None else None
    return None if o is None else o.id


# ============================================================================ the story as data
def test_it_is_the_last_story_and_the_picker_shows_it_only_with_the_switch(monkeypatch):
    assert stories.STORY_ORDER[-1] == ID and stories.TUTORIAL == ID and stories.find(ID) is STORY
    monkeypatch.setattr(config, "TUTORIAL", True)
    info = next(i for i in stories.listing() if i.id == ID)
    assert (info.title, info.clock_label, info.run_time_label) == ("Round Before Tea", "TEA IN", "About 3 min")
    monkeypatch.setattr(config, "TUTORIAL", False)
    assert [i.id for i in stories.listing()] == ["frost_morning", "red_dust", "io_eruption"]
    assert stories.get(ID) is STORY and stories.find(ID) is STORY      # still there for --story and the tests


def test_the_beats_the_clock_and_the_endings():
    assert [b.id for b in STORY.beats] == ["morning", "up", "second_round", "home", "ending_twice", "ending_home",
                                           "ending_tea", "card"]
    assert STORY.clock_seconds == 210.0 and T.CLOCK_WARN_S[ID] == 60.0 and STORY.run_time == 180.0
    assert all(STORY.beat(b).on_out == "ending_tea" for b in ("morning", "up", "second_round", "home"))
    assert all(STORY.beat(b).interrupt for b in ("up", "second_round", "home")) and STORY.beat("home").stops_clock
    assert STORY.endings == ("twice", "home", "tea") and STORY.lost_endings == ()     # the tutorial loses nobody
    assert STORY.ending_knots() == {"twice": "ending_twice", "home": "ending_home", "tea": "ending_tea"}
    # Gauge's dare (the script's `twice`): once more round between the climb and the way home, then Twice Round
    assert STORY.beat("up").branch == (("twice", "second_round"),) and STORY.beat("second_round").next == "home"
    assert STORY.beat("home").branch == (("twice", "ending_twice"),)
    assert sum(STORY.budget(b) for b in ("morning", "up", "home", "ending_home", "card")) <= 240.0
    assert sum(STORY.budget(b) for b in ("morning", "up", "second_round", "home", "ending_twice", "card")) <= 240.0
    assert UP.warp_spends_clock is False and HOME.warp_spends_clock is False      # the warp lesson keeps the tea


def test_one_key_a_step_each_with_its_own_call_out():
    assert [(o.id, o.kind) for o in UP.objectives] == [
        ("light", "liftoff"), ("lean", "lean"), ("off", "engine_off"), ("prograde", "steering"),
        ("warp", "warp"), ("orbit", "reach_orbit")]
    assert [(o.id, o.kind) for o in HOME.objectives] == [
        ("retro", "steering"), ("burn", "deorbit"), ("off", "cut"), ("chute", "chute_open"),
        ("ease", "ease"), ("land", "land_anywhere")]
    assert [o.callout for o in UP.objectives] == ["light", "lean", "engine_off", "prograde", "warp", "full"]
    assert [o.callout for o in HOME.objectives] == ["retrograde", "burn", "engine_off", "chute", "ease",
                                                    steps.LANDING_CALLOUT]
    assert UP.objectives[1].angle == T.TEA_LEAN_DEG and UP.objectives[3].sas == "prograde"
    assert HOME.objectives[0].sas == "retrograde" and HOME.objectives[-1].max_speed == T.TEA_MAX_TOUCHDOWN
    for quest in STORY.quests.values():
        assert steps.check_quest(quest, STORY.sites) == []
        assert len(quest.flight.objectives) <= 6                     # the decal stays small at 1024x576
        stalled = {t.on[8:] for t in quest.flight.triggers if t.on.startswith("stalled:")}
        assert stalled == {o.id for o in quest.flight.objectives} - {"land", "lap"}    # a helper for every key step
    lap = STORY.quests["second_round"].flight                        # the dare's lap has no key, so no helper
    assert [(o.id, o.kind, o.callout) for o in lap.objectives] == [("lap", "lap", "lap")]
    assert lap.start == HOME.start and lap.fuel == HOME.fuel and lap.warp_spends_clock is False
    assert UP.fail_on == ("crashed", "off_target", "adrift")
    assert HOME.fail_on == ("crashed", "too_fast", "landed_early", "adrift")
    assert HOME.start.kind == "orbit" and HOME.start.altitude == T.TEA_HOME_ORBIT_M and HOME.fuel == T.TEA_HOME_FUEL


def test_every_step_label_fits_one_row_of_the_objectives_decal():
    pygame.init()
    from game.scenes import story_overlay as so
    from game.ui import fonts, kit
    kit.set_window((1024, 576))
    room = so.OBJ_W_MAX - 2 * so.OBJ_PAD - kit.text_width("00 ") - kit.TICK - so.OBJ_PAD
    for quest in STORY.quests.values():
        for o in quest.flight.objectives:
            assert len(fonts.pixel_face(1).wrap(said_on_keys(o.label), room)) == 1, o.label


def test_the_numbers_said_aloud_are_the_rules():
    earth = generate_system(system="sol").home
    assert T.TEA_HIGH_POINT_M == earth.atmosphere_height + T.HIGH_POINT_CLEAR_M == 240.0
    assert T.TEA_HOME_ORBIT_M > T.TEA_HIGH_POINT_M                  # so the home flight's X step can tick
    assert T.TEA_MAX_TOUCHDOWN == config.SAFE_LANDING_SPEED == 6.0
    said = said_on_keys(" ".join(ln.text for ln in load(STORY.script_path).lines()))
    assert f"HIGH passes {T.TEA_HIGH_POINT_M:.0f}" in said and f"{T.TEA_HIGH_POINT_M:.0f} m" in UP.objectives[2].label
    assert f"above {earth.atmosphere_height:.0f} metres" in said and f"LOW passes {earth.atmosphere_height:.0f}" in said
    assert f"Earth's air ends at {earth.atmosphere_height:.0f} metres" in said      # what 140 is, said in the morning
    assert f"HIGH passes {T.TEA_HIGH_POINT_M:.0f}, well above the air" in said        # ... and why 240 is past it
    assert "round Earth" in said and "Tarn" not in said
    assert "Under six metres a second" in said and HOME.objectives[-1].label == "Land slower than 6 m/s"
    assert f"Below {T.EASE_ALT_M:.0f} metres" in said and f"W below {T.EASE_ALT_M:.0f} metres" in said
    assert said_on_keys(HOME.objectives[4].label) == f"Below {T.EASE_ALT_M:.0f} m: W to {T.EASE_THROTTLE * 100:.0f}%"
    for quest, hints in text.QUEST_FAIL_HINTS.items():
        if quest in STORY.quests:
            for key, hint in hints.items():
                reason, _, step = key.partition(":")
                assert reason in STORY.quests[quest].flight.fail_on, key
                assert not step or step in {o.id for o in STORY.quests[quest].flight.objectives}, key
                for n in re.findall(r"(?<!box )\b(\d+)\b", hint):
                    assert int(n) in (T.TEA_HIGH_POINT_M, T.EASE_ALT_M), (key, n)
    boxes = {"first_up": UP.objectives.index(next(o for o in UP.objectives if o.id == "lean")) + 1,
             "first_home": HOME.objectives.index(next(o for o in HOME.objectives if o.id == "ease")) + 1}
    for quest, box in boxes.items():                                 # "box 2" is the lean, "box 5" the touch of W
        for hint in text.QUEST_FAIL_HINTS[quest].values():
            assert all(int(n) == box for n in re.findall(r"box (\d+)", hint)), hint
    assert "Tea in three and a half minutes" in said and T.CLOCK_S[ID] == 3.5 * 60.0   # held while they talk
    assert "Under a minute" in said and T.CLOCK_WARN_S[ID] == 60.0


KEY_WORDS = {                    # a key a line names -> the binding it must be (flight_controls.py)
    "Space": keys.LAUNCH_OR_STAGE, "A": keys.STEER_LEFT, "D": keys.STEER_RIGHT, "X": keys.CUT_ENGINE,
    "T": keys.CYCLE_SAS, "Z": keys.FULL_THROTTLE, "C": keys.DEPLOY_CHUTE, "W": keys.THROTTLE_UP,
    "R": keys.RESTART, "full stop": keys.WARP_FASTER, "comma": keys.WARP_SLOWER,
}
KEY_CODES = {"Space": pygame.K_SPACE, "A": pygame.K_a, "D": pygame.K_d, "X": pygame.K_x, "T": pygame.K_t,
             "Z": pygame.K_z, "C": pygame.K_c, "W": pygame.K_w, "R": pygame.K_r, "full stop": pygame.K_PERIOD,
             "comma": pygame.K_COMMA}


def test_every_key_a_line_names_is_bound_so_and_the_modes_are_the_huds():
    for word, binding in KEY_WORDS.items():
        assert KEY_CODES[word] in binding, word
    named: set[str] = set()
    for ln in load(STORY.script_path).lines():
        if ln.speaker == "NARRATOR":
            continue
        said = said_on_keys(ln.text)                                 # its key words ({key:stage}) as the keyboard says them
        caps = set(re.findall(r"(?<![A-Za-z'])([A-Z])(?![A-Za-z'])", said)) - {"I"}
        assert caps <= set(KEY_WORDS), (ln.line_id, caps)
        named |= caps | {w for w in ("Space", "full stop", "comma") if w in said}
        for mode in re.findall(r"\b(PROGRADE|RETRO)\b", said):
            assert mode in style.SAS_LABELS.values(), mode
    assert named == set(KEY_WORDS)                                # and every key of the lesson is named
    cycle = scene_tuning.SAS_CYCLE                                # T from HOLD: PROGRADE once, RETRO twice
    assert cycle[(cycle.index("hold") + 1) % len(cycle)] == "prograde"
    assert cycle[(cycle.index("hold") + 2) % len(cycle)] == "retrograde"


def test_every_radio_line_fits_the_strip_with_every_devices_words():
    """The lint measures a line with the keyboard's words; a pad's can be longer ("Triangle" for Z, "D-pad down"
    for C), so each radio line is measured with all three devices' default words too."""
    from game.content import key_words
    from game.input.bindings import Bindings
    b = Bindings()
    words = {device: key_words.words(device, b.cap) for device in ("keyboard", "playstation", "xbox")}
    script = load(STORY.script_path)
    for knot in script.knots.values():
        if not knot.name.startswith("radio_"):
            continue
        for node in knot.nodes:
            if isinstance(node, Line):
                for device, word in words.items():
                    said = key_words.fill(node.text, word)
                    assert len(said) <= T.RADIO_LINE_MAX_CHARS, (node.line_id, device, said)


@pytest.mark.parametrize("prefer, clock_out_at, ending", [
    ((), None, "home"), (("crash",), "up", "tea"), ((), "home", "tea")])
def test_the_script_plays_through_to_both_endings(prefer, clock_out_at, ending):
    state = _play(ID, prefer, clock_out_at)
    assert state.finished and state.ending == ending


def test_the_cast_are_frost_mornings_tallow_and_gauge():
    frost = stories.get("frost_morning")
    for key in ("TALLOW", "GAUGE", "YOU"):
        a, b = STORY.cast[key], frost.cast[key]
        assert (a.portrait, a.voice, a.flame) == (b.portrait, b.voice, b.flame)
    assert set(STORY.cast) == {"YOU", "TALLOW", "GAUGE", "NARRATOR"}


# ============================================================================ the rocket
def test_the_teaspoon_is_gentle_lands_on_legs_and_starts_short_of_the_pad():
    design = mission_designs()["first_flight"]
    ids = sorted(p.part_id for p in design.parts)
    assert ids == sorted(["leg", "leg", "engine_s", "tank_s", "fin", "fin", "pod", "parachute"])
    assert design.validate()[0] and text.DESIGN_NAMES["first_flight"] == "Teaspoon"
    stats = design.stats(generate_system().home)
    assert 1.2 < stats.twr < 1.4                       # slow enough to cut on time, never sinking
    spec = MISSION_STARTS["first_flight"]
    assert (spec.system, spec.start) == ("sol", "orbit") and spec.orbit_lead_deg > 0.0


def test_the_climb_starts_on_the_pad_and_the_way_home_in_orbit():
    d = sd.StoryDirector(run_at(ID, "up"))
    world = d.build_world()
    assert world.on_pad() and world.vessel.landed and world.vessel.fuel_fraction == pytest.approx(1.0)
    d = sd.StoryDirector(run_at(ID, "home"))
    world = d.build_world()
    ap, pe = world.apsides()
    assert world.situation() == "orbiting" and ap == pytest.approx(T.TEA_HOME_ORBIT_M, abs=1.0)
    assert pe == pytest.approx(T.TEA_HOME_ORBIT_M, abs=1.0)
    assert world.vessel.fuel_fraction == pytest.approx(T.TEA_HOME_FUEL)
    behind = math.degrees(world.system.pad_angle - world.vessel.up_angle())
    assert behind == pytest.approx(MISSION_STARTS["first_flight"].orbit_lead_deg, abs=0.1)


# ============================================================================ flown, as the call-outs say
def up_pilot(cut_at: float = T.TEA_HIGH_POINT_M):
    def pilot(scene, d):
        w, v = scene.world, scene.world.vessel
        step = in_hand(d)
        if step == "light":
            scene.throttle = 1.0                                # Space
        elif step == "lean":
            v.input_steer = 1.0                                 # hold A until the box ticks
        elif step == "off":
            v.input_steer = 0.0
            if w.apsides()[0] >= cut_at:
                scene.throttle = 0.0                            # X, the moment HIGH passes it
        elif step == "prograde":
            v.sas_mode = "prograde"                             # T
        elif step == "warp":
            w.set_warp(1)                                       # the full stop
        elif step == "orbit" and w.warp_index == 0 and v.vertical_speed() < 4.0:
            scene.throttle = 1.0                                # Z at the top
        elif step is None:
            scene.throttle = 0.0                                # round: X (the orbit ticked)
    return pilot


def test_up_and_round_flown_as_the_call_outs_say_with_faster_time_and_the_tea_kept():
    run = run_at(ID, "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    left_before = run.state.clock.left
    warped: list[float] = []

    frames = [0]
    start = scene.world.time
    fly_up = up_pilot()

    def pilot(scene, d):
        if d.phase != "leaving":
            frames[0] += 1                                      # one call a frame while flying (the hold after
        if scene.world.warp_index > 0:                          # the flight is talk: the clock holds)
            warped.append(scene.world.vessel.vertical_speed())
        fly_up(scene, d)
    for _ in range(int(60.0 / 0.5)):
        if fly(d, scene, 0.5, pilot):
            break
    assert d.outcome == "done" and d.next_beat.id == "home", (d.phase, d.tracker.done)
    assert d.tracker.done == ["light", "lean", "off", "prograde", "warp", "orbit"]
    assert scene.world.vessel.fuel_fraction > 0.15             # a pilot who lets go and cuts exactly on the tick
    assert warped and run.state.clock.left == pytest.approx(left_before - frames[0] / 60.0, abs=0.05)
    assert scene.world.time - start > frames[0] / 60.0 + 1.0  # faster time ran the world ahead of the tea
    heard = " ".join(line.text for line in d.radio.heard)
    assert "Hold A or D" in heard and "X when HIGH passes 240" in heard and "that's an orbit" in heard
    assert "Z now" not in heard                                 # Z on time at the top: no helper line


def test_faster_time_stops_itself_just_before_the_high_point():
    from game.sim import orbit
    world = World(generate_system(), mission_designs()["first_flight"])
    world.place_in_orbit("earth", 200.0)
    v = world.vessel
    up = v.up_angle()
    v.vx, v.vy = math.cos(up) * 25.0 - math.sin(up) * 30.0, math.sin(up) * 25.0 + math.cos(up) * 30.0
    world.drain_events()
    slow = sd.StoryDirector._slow_at_high_point             # it only reads the world it is given

    def to_top() -> float:
        return orbit.time_to_apoapsis(world.orbit())
    world.set_warp(1)
    while to_top() > sd.HIGH_POINT_SLOW_S + 0.5:
        world.simulate(0.05)
        slow(None, world, 1 / 60.0)
        assert world.warp_index == 1                        # climbing, still far from the top: keeps going
    while world.warp_index == 1:
        world.simulate(0.05)
        slow(None, world, 1 / 60.0)
    assert v.vertical_speed() > 0.0 and sd.HIGH_POINT_SLOW_S - 0.1 < to_top() <= sd.HIGH_POINT_SLOW_S + 0.05
    world.simulate(sd.HIGH_POINT_SLOW_S + 0.5)                # past the top: faster time is the pilot's again
    world.set_warp(1)
    slow(None, world, 1 / 60.0)
    assert world.warp_index == 1 and v.vertical_speed() < 0.0


def test_an_early_x_lands_it_back_and_r_starts_the_climb_afresh():
    run = run_at(ID, "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    for _ in range(int(40.0 / 0.5)):
        fly(d, scene, 0.5, up_pilot(cut_at=30.0))
        if d.phase == "failed":
            break
    assert d.phase == "failed" and d.fail_reason in ("crashed", "off_target")
    assert d.fail_hint == text.QUEST_FAIL_HINTS["first_up"][f"{d.fail_reason}:off"] and "240" in d.fail_hint
    d.timer = sd.FAIL_CARD_AFTER_S
    assert d.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r, mod=0, unicode="", scancode=0))
    assert d.phase == "flying" and d.attempts == 2 and d.tracker.done == []
    assert scene.world.on_pad() and scene.world.vessel.fuel_fraction == pytest.approx(1.0)


def nose_off_retrograde(v) -> float:
    return abs(math.degrees(math.remainder(v.angle - math.atan2(-v.vy, -v.vx), math.tau)))


def home_pilot(soft_throttle: float = 0.25, soft_alt: float = 35.0):
    def pilot(scene, d):
        w, v = scene.world, scene.world.vessel
        step = in_hand(d)
        if step == "retro":
            v.sas_mode = "retrograde"                           # T, T
        elif step == "burn":
            scene.throttle = 1.0                                # Z (the step comes once the nose is round)
        elif step == "off":
            scene.throttle = 0.0                                # X
        elif step == "chute" and w.chute_state() == "packed":
            w.deploy_parachutes()                               # C
        elif step == "ease" and w.chute_open() and v.altitude() < soft_alt:
            scene.throttle = soft_throttle                      # W below 40 m, until it ticks
    return pilot


def test_home_for_tea_flown_as_the_call_outs_say_lands_gently():
    run = run_at(ID, "home")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    for _ in range(int(80.0 / 0.5)):
        if fly(d, scene, 0.5, home_pilot()):
            break
    assert d.outcome == "done" and d.next_beat.id == "ending_home", (d.phase, d.tracker.done, d.fail_reason)
    assert d.tracker.done == ["retro", "burn", "off", "chute", "ease", "land"]
    assert d.tracker._touchdown < T.TEA_MAX_TOUCHDOWN
    assert run.state.clock.out is False and run.state.clock.running is False      # down before tea: stopped
    heard = " ".join(line.text for line in d.radio.heard)
    assert "T until it says RETRO" in heard and "W until the box ticks" in heard and "Let go of W" in heard
    assert scene.world.vessel.sas_mode == sd.GROUND_STEERING                     # HOLD under the canopy


def test_the_chute_alone_lands_too_hard_and_the_hint_says_w():
    run = run_at(ID, "home")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    for _ in range(int(80.0 / 0.5)):
        fly(d, scene, 0.5, home_pilot(soft_throttle=0.0))
        if d.phase == "failed":
            break
    assert d.phase == "failed" and d.fail_reason == "too_fast"
    assert d.fail_hint == text.QUEST_FAIL_HINTS["first_home"]["too_fast"] and "W until box 5" in said_on_keys(d.fail_hint)


@pytest.mark.parametrize("throttle", [0.2, 0.3, 0.4])
def test_any_touch_of_w_from_the_tick_to_well_past_it_lands_gently(throttle):
    """Letting go of W on the tick (20%) or up to about 0.8 s late (40%): all soft."""
    run = run_at(ID, "home")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    for _ in range(int(80.0 / 0.5)):
        if fly(d, scene, 0.5, home_pilot(soft_throttle=throttle)) or d.phase == "failed":
            break
    assert d.outcome == "done", (throttle, d.fail_reason, d.tracker._touchdown)


def test_the_tea_poured_mid_flight_ends_it_kindly():
    run = run_at(ID, "home")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    run.state.clock.left = 1.0
    assert fly(d, scene, 10.0)
    assert d.outcome == "interrupted" and d.next_beat.id == "ending_tea"
    assert any("tea poured" in line.text for line in d.radio.heard)


def test_a_z_long_before_the_top_ends_in_the_adrift_card_not_a_drift_until_tea():
    run = run_at(ID, "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    fly_up = up_pilot()

    def eager(scene, d):
        if in_hand(d) == "orbit":
            scene.throttle = 1.0                                # Z the moment the step comes, plate or not
        else:
            fly_up(scene, d)
    for _ in range(int(60.0 / 0.5)):
        fly(d, scene, 0.5, eager)
        if d.phase == "failed":
            break
    assert d.phase == "failed" and d.fail_reason == "adrift", (d.phase, d.tracker.done)
    assert d.fail_hint == text.QUEST_FAIL_HINTS["first_up"]["adrift"] and "very top" in d.fail_hint
    assert run.state.clock.left > 3 * 60.0                      # found out at once, with the tea still far off
    d.timer = sd.FAIL_CARD_AFTER_S
    assert d.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r, mod=0, unicode="", scancode=0))
    assert d.phase == "flying" and scene.world.on_pad()


def test_a_lean_too_small_ends_in_the_adrift_card_that_says_hold_a():
    run = run_at(ID, "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)

    def straight_up(scene, d):
        scene.throttle = 1.0                                    # Space, and never a lean
    heard = []
    for _ in range(int(40.0 / 0.5)):
        fly(d, scene, 0.5, straight_up)
        if d.phase == "failed":
            break
    heard = [line.text for line in d.radio.heard]
    assert "Hold A or D. Let go when the box ticks." in heard   # the helper came early, at TEA_LEAN_STALL_S
    assert d.phase == "failed" and d.fail_reason == "adrift" and in_hand(d) == "lean"
    assert d.fail_hint == text.QUEST_FAIL_HINTS["first_up"]["adrift:lean"]


def test_an_early_x_is_held_back_until_high_240_and_an_early_z_until_the_top():
    """The plates: no X on the plate until HIGH passes 240, no Z until the top is TOP_KEY_S away."""
    from game.scenes import story_overlay as so
    run = run_at(ID, "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    plates: list[tuple[str, str | None, float, float]] = []
    fly_up = up_pilot()

    def pilot(scene, d):
        shown = so.step_callout(d)
        w = scene.world
        if shown is not None and in_hand(d) in ("off", "orbit"):
            to_top = steps.to_top(w)
            plates.append((in_hand(d), shown[1][0], w.apsides()[0], -1.0 if to_top is None else to_top))
        fly_up(scene, d)
    for _ in range(int(60.0 / 0.5)):
        if fly(d, scene, 0.5, pilot):
            break
    assert d.outcome == "done"
    x = [(high, key) for step, key, high, _ in plates if step == "off"]
    assert all((key == "X") == (high > T.TEA_HIGH_POINT_M) for high, key in x), x
    assert any(key is None for _, key in x) and any(key == "X" for _, key in x)
    z = [(top, key) for step, key, _, top in plates if step == "orbit"]
    first_z = next(i for i, (_, key) in enumerate(z) if key == "Z")
    assert all(key is None for _, key in z[:first_z]) and 0.0 < z[first_z][0] <= T.TOP_KEY_S, z[first_z - 1:first_z + 1]


def test_a_step_left_too_long_gets_one_helping_line():
    run = run_at(ID, "up")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    fly(d, scene, T.STALL_S + 0.5)                             # nobody presses Space
    heard = [line.text for line in d.radio.heard]
    assert heard == ["Space lights the engine. Whenever you're ready."]
    fly(d, scene, T.STALL_S + 0.5)
    assert len(d.radio.heard) == 1                             # once


# ============================================================================ forgiving
@pytest.mark.parametrize("lean_after, let_go, cut_late, burn_early", [
    (0.5, 0.0, 0.0, 0.0),        # quick and exact: lets go on the tick, cuts at 240, burns at the very top
    (0.5, 1.0, 0.0, 1.0),        # slow to let go of A: leans well past the tick
    (2.0, 0.3, 1.5, 0.5),        # leans late, cuts a second and a half late (HIGH far past 240)
    (1.0, 0.5, 0.5, 1.5),        # burns a second and a half before the top (just after faster time stops)
    (1.0, 0.5, 0.5, -0.3),       # a little after the top
    (3.0, 0.5, 1.0, 1.0),        # leans late and slowly
])
def test_a_first_pilot_early_or_late_still_gets_round(lean_after, let_go, cut_late, burn_early):
    """The climb in the pure sim, step by step as the tracker hands them out, with a pilot's slips."""
    from game.content.story.quests import QuestTracker
    from game.sim import orbit
    world = World(generate_system(), mission_designs()["first_flight"])
    world.place_on_pad()
    v, tr = world.vessel, QuestTracker(STORY.quests["first_up"])
    marks: dict[str, float] = {}
    dt = config.PHYSICS_DT
    for _ in range(int(120.0 / dt)):
        o = next((o for o in tr.flight.objectives if tr.is_active(o)), None)
        if o is None or tr.finished:
            break
        t = world.time
        mark = marks.setdefault(o.id, t)
        if o.id == "light":
            v.input_throttle = 1.0
        elif o.id == "lean" and t - mark >= lean_after:
            v.input_steer = 1.0
        elif o.id == "off":
            if t - mark >= let_go:
                v.input_steer = 0.0
            if world.apsides()[0] >= T.TEA_HIGH_POINT_M:
                cut = marks.setdefault("cut", t)
                if t - cut >= cut_late:
                    v.input_steer, v.input_throttle = 0.0, 0.0
        elif o.id == "prograde":
            v.sas_mode = "prograde"
        elif o.id == "warp":
            world.warp_index = 1                                # pressed; the pure sim runs at 1x regardless
        elif o.id == "orbit":
            if v.vertical_speed() > 0.0:
                top = orbit.time_to_apoapsis(world.orbit())
                if top is not None and top <= burn_early:
                    v.input_throttle = 1.0                      # Z, this long before the top
            elif t - marks.setdefault("top", t) >= -burn_early:
                v.input_throttle = 1.0                          # Z at the top, or this long after it
        world.simulate(dt)
        tr.observe(world.drain_events(), world)
    assert tr.succeeded and tr.done == ["light", "lean", "off", "prograde", "warp", "orbit"], (tr.done, tr.failed_reason)
    assert v.fuel_fraction > 0.1
