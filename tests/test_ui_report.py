"""The flight card and the story card (game/ui/report.py, game/ui/story_card.py), headless.

Both are pages of the kit's instruction sheet on the pixel grid: every frame
of their motion is a whole-number enlargement (one pixel size, no partial
alpha), the page fits the window at 1280x720, 1024x576 and 1920x1080 however
long the text, the one decal that slides on is the stamp (or the NEW BEST
decal over the old best), and the story card is built from the story engine's
real objects. No window is opened.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game.content import strings  # noqa: E402
from game.content.goals import GoalResult  # noqa: E402
from game.content.report import build_report  # noqa: E402
from game.content.story import stories, text  # noqa: E402
from game.content.story.clock import format_seconds  # noqa: E402
from game.content.story.records import StoryProgress  # noqa: E402
from game.content.story.state import StoryState  # noqa: E402
from game.content.telemetry import FlightSummary  # noqa: E402
from game.ui import ReportCard, fonts, kit, report, style  # noqa: E402
from game.ui.story_card import StoryCard, card_dict  # noqa: E402

SIZES = [(1280, 720), (1024, 576), (1920, 1080)]


@pytest.fixture(autouse=True)
def _fonts():
    pygame.font.init()
    yield
    fonts.set_ui_scale(None)


def _uniform(surf: pygame.Surface, k: int) -> bool:
    rgba = np.dstack([pygame.surfarray.array3d(surf), pygame.surfarray.array_alpha(surf)])
    w, h = surf.get_size()
    blocks = rgba.reshape(w // k, k, h // k, k, 4)
    return bool((blocks == blocks[:, :1, :, :1, :]).all())


def _goal(met=True, tier=2, time=31.4, best_before=37.2, new_best=True):
    best = time if new_best else best_before
    return GoalResult("orbit", "Round Earth", met, time, 60.0, tier if met else 0, best_before, best,
                      new_best and met, (60.0, 40.0, 25.0))


def _reports() -> dict[str, dict]:
    crash = FlightSummary(outcome="crash", cause="impact", body_id="earth", home_id="earth", flight_time=72.0,
                          max_height=2100.0, max_speed=212.0, arrival_speed=48.0, arrival_vertical=40.0,
                          fuel_left=0.0, fuel_ran_out=True, engine_ok=False, left_atmosphere=True,
                          parts_start=9, parts_left=3)
    landed = FlightSummary(outcome="landed", body_id="earth", home_id="earth", flight_time=95.0, max_height=4200.0,
                           max_speed=260.0, arrival_speed=3.0, fuel_left=0.2, left_atmosphere=True,
                           reached_orbit=True, parts_start=6, parts_left=6, has_legs=True)
    adrift = FlightSummary(outcome="adrift", body_id="earth", home_id="earth", flight_time=180.0, max_height=9e4,
                           fuel_left=0.0, fuel_ran_out=True, engine_ok=False, parts_start=5, parts_left=3)
    long_firsts = ["First liftoff", "First time above the air", "First orbit", "First landing in one piece"]
    return {
        "crash": build_report(crash, name="Thoughtful Teaspoon Mk VIII", flight_no=7, firsts=long_firsts,
                              body_name="Earth", goal=_goal(met=False, new_best=False)),
        "landed": build_report(landed, name="Patient Kettle Mk II", flight_no=12, firsts=["First orbit"],
                               body_name="Earth", goal=_goal(new_best=False),
                               splits=[GoalResult("home", "Home again", True, 95.0, 60.0)]),
        "new_best": build_report(landed, name="Brave Sparrow Mk I", flight_no=3, body_name="Earth", goal=_goal()),
        "first_best": build_report(landed, name="Brave Sparrow Mk I", flight_no=3, body_name="Earth",
                                   goal=_goal(best_before=None)),
        "adrift": build_report(adrift, name="Gentle Lantern Mk III", flight_no=21, body_name="Earth",
                               goal=_goal(met=False, new_best=False, best_before=None)),
        "untimed": build_report(crash, name="Small Kettle Mk I", flight_no=1, body_name="Earth"),
        "bare": {"name": "Unnamed"},
    }


def _card(rep: dict) -> ReportCard:
    labels = strings.REPORT_LABELS_LANDED if rep.get("kind") == "landed" else strings.REPORT_LABELS_CRASH
    return ReportCard(labels=labels)


@pytest.mark.parametrize("size", SIZES)
def test_every_flight_card_fits_the_window_on_the_grid(size):
    k = kit.set_window(size)
    lw, lh = kit.logical_size(size, k)
    for name, rep in _reports().items():
        card = _card(rep)
        page = card.layout(rep, size)["page"]
        assert page.left >= style.CARD_MARGIN - 1 and page.right <= lw - style.CARD_MARGIN + 1, name
        assert page.top >= style.CARD_MARGIN - 1 and page.bottom <= lh - style.CARD_MARGIN + 1, name
        for t in (0.12, card.duration(rep, size) - 0.1, 9.0):
            ui = pygame.Surface(size, pygame.SRCALPHA)
            card.draw(ui, rep, t)
            assert _uniform(ui, k), (name, t)
            assert set(np.unique(pygame.surfarray.array_alpha(ui))) <= {0, 255}, (name, t)


def test_the_card_has_settled_after_its_duration():
    size = (1280, 720)
    kit.set_window(size)
    rep = _reports()["landed"]
    card = _card(rep)
    a, b = pygame.Surface(size, pygame.SRCALPHA), pygame.Surface(size, pygame.SRCALPHA)
    card.draw(a, rep, card.duration(rep, size))
    card.draw(b, rep, 60.0)
    assert pygame.image.tobytes(a, "RGBA") == pygame.image.tobytes(b, "RGBA")
    assert card.duration(rep, size) == pytest.approx(style.CARD_SEAL_AT + style.CARD_SEAL_TIME)


def test_the_page_rises_then_one_decal_slides_on():
    size = (1280, 720)
    k = kit.set_window(size)
    rep = _reports()["landed"]
    card = _card(rep)
    lay = card.layout(rep, size)
    page, piece = lay["page"], lay["piece"]
    assert piece is not None and page.contains(piece)          # the stamp lands on the page
    frames = {}
    for t in (0.05, style.CARD_SEAL_AT - 0.01, style.CARD_SEAL_AT + style.CARD_SEAL_TIME * 0.3, 9.0):
        ui = pygame.Surface(size, pygame.SRCALPHA)
        card.draw(ui, rep, t)
        frames[t] = pygame.surfarray.array3d(ui)
    early, ready, sliding, final = frames.values()
    rect = pygame.Rect(piece.x * k, piece.y * k, piece.w * k, piece.h * k)
    sl = (slice(rect.left, rect.right), slice(rect.top, rect.bottom))
    assert not np.array_equal(early, ready)                    # the page was still rising
    assert not np.array_equal(ready[sl], final[sl])            # the stamp was not there yet
    assert not np.array_equal(sliding[sl], final[sl])          # ... and arrives by sliding


def test_a_new_best_slides_the_yellow_decal_over_the_old_best():
    size = (1024, 576)
    k = kit.set_window(size)
    reps = _reports()
    for name in ("new_best", "first_best"):
        rep = reps[name]
        assert rep["goal"]["new_best"]
        card = _card(rep)
        piece = card.layout(rep, size)["piece"]
        before, after = pygame.Surface(size, pygame.SRCALPHA), pygame.Surface(size, pygame.SRCALPHA)
        card.draw(before, rep, style.CARD_SEAL_AT - 0.02)
        card.draw(after, rep, 9.0)
        hazard = np.array(kit.role("hazard"))
        sl = (slice(piece.left * k, piece.right * k), slice(piece.top * k, piece.bottom * k))

        def yellow(surf: pygame.Surface) -> float:
            return float((pygame.surfarray.array3d(surf)[sl] == hazard).all(-1).mean())

        assert yellow(after) > 0.4                     # the NEW BEST decal is in place
        assert yellow(before) < 0.05                   # before it lands the old best shows
    # without a new best the stamp is what slides on, not the yellow decal
    plain = reps["landed"]
    piece = _card(plain).layout(plain, size)["piece"]
    assert piece.size == tuple(s // k for s in report.seal(plain["stamp"], plain["stamp_kind"], k).get_size())


def test_long_text_is_cut_to_fit_never_spilled():
    size = (1024, 576)
    kit.set_window(size)
    rep = dict(_reports()["crash"])
    rep["cause"] = " ".join(["A very long cause that keeps going"] * 8)
    rep["recommendation"] = " ".join(["and a recommendation with many words"] * 8)
    rep["stats"] = [(f"Row {i}", f"{i} m") for i in range(12)]
    page = _card(rep).layout(rep, size)["page"]
    lw, lh = kit.logical_size(size)
    assert page.bottom <= lh and page.right <= lw
    lines = report.wrap(rep["cause"], 120, 3)
    assert len(lines) == 3 and lines[-1].endswith("...")
    assert all(fonts.pixel_face(1).width(line) <= 120 for line in lines)


def test_the_card_keeps_its_interface():
    card = ReportCard((1280, 720), labels={"cause": "X"})
    assert card.labels["cause"] == "X" and card.labels["recommendation"]
    rep = {"name": "Unnamed"}
    card.prepare(rep, (1280, 720))
    ui = pygame.Surface((1280, 720), pygame.SRCALPHA)
    card.draw(ui, rep, 1.0)
    assert card.duration(rep, (1280, 720)) > 0
    assert report.clock_text(37.9) == "00:37" and report.clock_text(None) == "--:--"
    assert report.ease_out(0) == 0 and report.ease_out(1) == 1 and 0.9 < report.ease_out(0.4) < 1


# --------------------------------------------------------------------------- story card
def _finished(story_id: str, ending: str, elapsed: float, left: float, prior: float | None = None):
    story = stories.get(story_id)
    progress = StoryProgress()
    if prior is not None:
        old = StoryState.new(story_id)
        old.ending, old.elapsed, old.finished = story.endings[0], prior, True
        progress.finish(old)
    state = StoryState.new(story_id)
    state.ending, state.elapsed, state.finished = ending, elapsed, True
    state.clock.left = left
    before = progress.record(story_id).best
    new_best = progress.finish(state)
    return card_dict(story, state, progress.record(story_id), new_best=new_best, best_before=before,
                     words=text, fmt=format_seconds)


def test_the_story_card_is_built_from_the_engine():
    held = _finished("frost_morning", "held", 252.4, 41.0)
    assert held["title"] == text.STORY_TITLES["frost_morning"]
    assert held["ending_title"] == text.ENDING_TITLES["held"] and held["ending_line"] == text.ENDING_LINES["held"]
    assert held["ending_kind"] == "ending" and held["new_best"] and held["best_text"] == "04:12"
    assert held["best_before_text"] == "--:--" and held["time_text"] == "04:12"
    assert held["clock_label"] == text.CLOCK_LABELS["frost_morning"] and held["clock_text"] == "00:41"
    assert held["clock_state"] == "warning"
    assert held["endings"] == [(text.ENDING_TITLES["held"], True), (text.ENDING_TITLES["pulled_away"], False),
                               (text.ENDING_TITLES["lost"], False)]      # the lost ending is listed last

    snug = _finished("red_dust", "snug", 298.0, 0.0, prior=221.6)
    assert snug["ending_kind"] == "ending_alt" and not snug["new_best"]
    assert snug["clock_label"] == text.CLOCK_OUT_LABELS["red_dust"] and snug["clock_text"] == "00:00"
    assert snug["clock_state"] == "danger" and snug["best_text"] == "03:42"
    assert [got for _, got in snug["endings"]] == [True, False, True, False]    # rescued, apart, snug, silence

    quicker = _finished("red_dust", "rescued", 200.0, 70.0, prior=221.6)
    assert quicker["new_best"] and quicker["best_before_text"] == "03:42" and quicker["best_text"] == "03:20"


@pytest.mark.parametrize("size", SIZES)
def test_every_ending_card_fits_on_the_grid(size):
    k = kit.set_window(size)
    lw, lh = kit.logical_size(size, k)
    cards = [_finished("frost_morning", "held", 252.4, 41.0),
             _finished("frost_morning", "pulled_away", 287.0, 0.0, 250.0),
             _finished("red_dust", "rescued", 221.6, 48.0, 240.2),
             _finished("red_dust", "snug", 298.0, 0.0, 221.6)]
    sc = StoryCard(size)
    for c in cards:
        lay = sc.layout(c, size)
        assert lay["page"].contains(lay["piece"]) and lay["page"].bottom <= lh and lay["page"].right <= lw
        for t in (0.0, 0.2, 0.5, 9.0):
            ui = pygame.Surface(size, pygame.SRCALPHA)
            sc.draw(ui, c, t)
            assert _uniform(ui, k), (c["ending"], t)
            assert set(np.unique(pygame.surfarray.array_alpha(ui))) <= {0, 255}
    assert sc.duration() == pytest.approx(style.CARD_SEAL_AT + style.CARD_SEAL_TIME)


def test_the_story_card_keys_default_and_can_be_named():
    sc = StoryCard()
    assert sc._hints({}) == [("R", style.LABELS["story_again"]), ("Esc", style.LABELS["story_menu"])]
    assert sc._hints({"hints": [("Enter", "Again")]}) == [("Enter", "Again")]
    c = _finished("red_dust", "rescued", 200.0, 70.0)
    c["hints"] = [("Enter", "Again"), ("Esc", "Menu")]
    ui = pygame.Surface((1280, 720), pygame.SRCALPHA)
    sc.draw(ui, c, 9.0)


@pytest.mark.parametrize("size", SIZES)
def test_a_landing_card_keeps_every_row_at_every_size(size):
    """A goal met on a landing: six parts-list rows, a split and two firsts all fit, even at 1024x576
    (the checklist and the stamp take the room under the instructions)."""
    landed = FlightSummary(outcome="landed", body_id="moon", home_id="earth", flight_time=5.0, max_height=13300.0,
                           max_speed=18.0, arrival_speed=5.2, fuel_left=1.0, parts_start=12, parts_left=12,
                           has_legs=True)
    goal = GoalResult("land_moon", "Land on the Moon", True, 5.0, 1200.0, 3, None, 5.0, True, (1200.0, 900.0, 600.0))
    rep = build_report(landed, name="Tidy Button Mk I", flight_no=1, body_name="the Moon", goal=goal,
                       firsts=["First liftoff", "First landing on the Moon"],
                       splits=[GoalResult("wake", "Wake a world", True, 5.0, 1200.0)])
    assert len(rep["stats"]) == 6
    kit.set_window(size)
    card = _card(rep)
    drawn: list[str] = []
    real = kit.Pen.text

    def spy(pen, x, y, s, color=None, align="left"):
        drawn.append(s)
        return real(pen, x, y, s, color, align)

    kit.Pen.text = spy
    try:
        card._cache.clear()
        card.prepare(rep, size)
    finally:
        kit.Pen.text = real
    for label, _ in rep["stats"]:
        assert label in drawn, (label, size)
    for line in ("Wake a world", "First liftoff", "First landing on the Moon"):
        assert line in drawn, (line, size)
    lw, lh = kit.logical_size(size)
    page = card.layout(rep, size)["page"]
    assert page.top >= style.CARD_MARGIN - 1 and page.bottom <= lh - style.CARD_MARGIN + 1
