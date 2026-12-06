"""A hint card that flies the flight again by itself stays up long enough to read (game/scenes/story_director.py,
AUTO_RETRY_READ_S): Frost Morning's missed abort and a landing site gone by in orbit (Warm Ground's camp, Red
Dust's base). Its countdown bar runs from full, as the card shows, to empty, as the flight restarts.

Headless: real worlds, the story director with test_story_director's stand-in flight scene, no window, no GL.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pytest  # noqa: E402

from game.content import key_words  # noqa: E402
from game.content.story import text  # noqa: E402
from game.input.bindings import Bindings  # noqa: E402
from game.scenes import story_director as sd  # noqa: E402
from test_story_director import DT, FakeScene, abort_pilot, fly, fly_until, run_at  # noqa: E402

DEVICES = ("keyboard", "playstation", "xbox")


def hints_for(reason: str) -> list[str]:
    """Every hint a card for this failure can show: the general one, each quest's own (by step too) and, for a
    missed abort, the one after HINT_AFTER_MISSES."""
    out = [text.FAIL_HINTS[reason]]
    for hints in text.QUEST_FAIL_HINTS.values():
        out += [h for key, h in hints.items() if key == reason or key.startswith(reason + ":")]
    if reason == "missed":
        out.append(text.FAIL_HINT_AGAIN)
    return out


def said(hint: str, device: str) -> str:
    return key_words.fill(hint, key_words.words(device, Bindings().cap))


@pytest.mark.parametrize("reason", sd.AUTO_RETRY_REASONS)
def test_every_card_that_retries_by_itself_is_up_long_enough_to_read_on_every_device(reason):
    read = sd.AUTO_RETRY_READ_S[reason]
    assert sd.auto_retry_after(reason) == pytest.approx(sd.FAIL_CARD_AFTER_S + read)
    hints = hints_for(reason)
    assert len(hints) >= 2                                   # the general one and a quest's own
    for hint in hints:
        for device in DEVICES:
            line = said(hint, device)
            assert sd.line_seconds(line) <= read, (device, line)    # the game's own reading pace


def test_a_card_that_waits_for_a_key_has_no_retry_time_and_no_bar():
    for reason in ("crashed", "part_lost", "off_target", "too_fast", "adrift", None):
        assert reason not in sd.AUTO_RETRY_REASONS
        assert sd.auto_retry_after(reason) is None and sd.auto_retry_left(reason, 3.0) is None


@pytest.mark.parametrize("reason", sd.AUTO_RETRY_REASONS)
def test_the_countdown_bar_runs_from_full_as_the_card_shows_to_empty_as_it_restarts(reason):
    after = sd.auto_retry_after(reason)
    shows = sd.FAIL_CARD_AFTER_S
    assert sd.auto_retry_left(reason, 0.0) == 1.0           # the puff of smoke: no card yet, the bar not begun
    assert sd.auto_retry_left(reason, shows) == pytest.approx(1.0)
    assert sd.auto_retry_left(reason, (shows + after) / 2.0) == pytest.approx(0.5)
    assert sd.auto_retry_left(reason, after) == pytest.approx(0.0)
    assert sd.auto_retry_left(reason, after + 5.0) == 0.0


def _card_frames(d, scene, pilot=None) -> list[tuple[float, float]]:
    """Fly on with nobody pressing anything until the card has gone by itself: (timer, bar) for each frame the
    card was up."""
    frames = []
    while d.phase == "failed":
        if d.card_up:
            frames.append((d.timer, sd.auto_retry_left(d.fail_reason, d.timer)))
        assert not fly(d, scene, DT, pilot)
    return frames


def _check_card(frames, hint: str) -> None:
    up = frames[-1][0] - frames[0][0] + DT
    assert up >= max(sd.line_seconds(said(hint, device)) for device in DEVICES)      # read before it goes
    bars = [bar for _, bar in frames]
    assert bars[0] == pytest.approx(1.0, abs=DT) and bars[-1] == pytest.approx(0.0, abs=2 * DT)
    assert all(a >= b for a, b in zip(bars, bars[1:]))      # it only ever runs down


@pytest.mark.parametrize("story_id", ["io_eruption", "red_dust"])
def test_a_landing_place_gone_by_is_read_then_flown_again_by_itself(story_id):
    run = run_at(story_id, "down")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    fly_until(d, scene, lambda d: d.phase == "failed", 60.0)          # nobody touches a key: it goes by
    assert d.fail_reason == "passed"
    hint = d.fail_hint
    _check_card(_card_frames(d, scene), hint)
    assert d.attempts == 2 and d.phase == "flying"


def test_frost_mornings_last_chance_card_is_read_then_back_ten_seconds_by_itself():
    run = run_at("frost_morning", "dawn_launch")
    d = sd.StoryDirector(run)
    scene = FakeScene(d)
    pilot = abort_pilot(miss_first=True)
    fly_until(d, scene, lambda d: d.phase == "failed", sd.COUNTDOWN_S + 10.0, pilot)
    assert d.fail_reason == "missed" and d.fail_hint == text.QUEST_FAIL_HINTS["dawn_launch"]["missed"]
    _check_card(_card_frames(d, scene, pilot), d.fail_hint)
    assert d.attempts == 2 and d.phase == "countdown"
