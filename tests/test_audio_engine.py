"""AudioEngine on SDL's dummy audio driver: it must construct, run and never raise.

No sound is produced and no window is opened.
"""
from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ["SDL_AUDIODRIVER"] = "dummy"       # before pygame's mixer is initialised anywhere in this module

import pygame  # noqa: E402

from game.audio import SOUND_NAMES, AudioEngine, AudioState, tuning  # noqa: E402
from game.audio.engine import encode  # noqa: E402

REQUIRED = ("click", "place", "remove", "error", "launch", "stage", "booster_drop", "touchdown_soft",
            "touchdown_hard", "crash", "awaken", "toast", "relight")

STATES = [
    AudioState(),                                                                      # builder / on the pad
    AudioState(throttle=1.0, air=1.0, landed=False, altitude=5.0, vertical_speed=3.0),
    AudioState(throttle=1.0, air=0.4, dynamic_pressure=1.0, speed=60.0, altitude=40.0, landed=False,
               periapsis_clearance=-1100.0),
    AudioState(throttle=0.6, air=0.02, dynamic_pressure=0.1, altitude=150.0, landed=False, periapsis_clearance=-600.0),
    AudioState(throttle=0.0, air=0.0, altitude=300.0, landed=False, periapsis_clearance=-200.0),
    AudioState(throttle=0.3, air=0.0, altitude=300.0, landed=False, periapsis_clearance=-1.0),
    AudioState(throttle=0.0, air=0.0, altitude=300.0, landed=False, periapsis_clearance=35.0),
    AudioState(air=0.0, altitude=300.0, landed=False, periapsis_clearance=35.0, warp=1000.0),
    AudioState(air=0.0, altitude=300.0, landed=False, periapsis_clearance=35.0, paused=True),
    AudioState(air=0.3, dynamic_pressure=0.8, altitude=30.0, vertical_speed=-20.0, landed=False,
               periapsis_clearance=-900.0, clearance_scale=250.0),
    AudioState(throttle=2.5, air=-1.0, dynamic_pressure=7.0, speed=-3.0, altitude=-10.0, warp=0.0),    # out of range
    AudioState(throttle=math.nan, air=math.inf, dynamic_pressure=math.nan, altitude=math.nan,
               vertical_speed=math.nan, periapsis_clearance=math.nan, warp=math.nan, landed=False),    # garbage
]


@pytest.fixture
def engine():
    eng = AudioEngine()
    yield eng
    eng.shutdown()


def test_engine_constructs_on_the_dummy_driver(engine):
    assert engine.enabled, engine.last_error
    assert pygame.mixer.get_init() == (tuning.SAMPLE_RATE, tuning.SAMPLE_SIZE, tuning.CHANNELS)
    assert engine.master == pytest.approx(tuning.MASTER_VOLUME)
    assert 0.5 <= engine.master <= 0.7                      # "about 0.6"
    assert pygame.mixer.get_num_channels() >= len(tuning.LAYERS) + 1


def test_every_required_sound_is_registered(engine):
    assert set(REQUIRED) <= set(SOUND_NAMES)
    assert set(REQUIRED) <= set(engine.names)


def test_update_with_a_range_of_states_does_not_raise(engine):
    for state in STATES:
        for _ in range(8):
            engine.update(1.0 / 60.0, state)
    for dt in (0.0, -1.0, 5.0, math.nan, 1e-9):
        engine.update(dt, STATES[2])
    assert engine.enabled
    assert engine.last_error == ""


def test_layers_loop_on_their_own_channels(engine):
    engine.update(1.0 / 60.0, AudioState(throttle=1.0, landed=False))
    for i, _name in enumerate(tuning.LAYERS):
        assert pygame.mixer.Channel(i).get_busy()
    for _ in range(40):
        engine.update(1.0 / 60.0, AudioState(throttle=1.0, landed=False))
    engine_channel = pygame.mixer.Channel(tuning.LAYERS.index("engine"))
    assert engine_channel.get_volume() == pytest.approx(tuning.MASTER_VOLUME, abs=0.03)
    assert pygame.mixer.Channel(tuning.LAYERS.index("wind")).get_volume() == 0.0


def test_play_every_name_and_an_unknown_name(engine):
    for name in SOUND_NAMES:
        engine.play(name)
    engine.play("definitely_not_a_sound")
    engine.play("engine")                       # a layer name is not a one-shot
    engine.play("click", volume=0.0)
    engine.play("click", volume=99.0)
    engine.play("click", volume=math.nan)
    engine.play_event("staged")
    engine.play_event("not_an_event")
    assert engine.enabled
    assert engine.last_error == ""


def test_junk_arguments_are_swallowed_not_raised(engine):
    engine.play("click", volume="loud")         # type: ignore[arg-type]
    engine.play(None)                           # type: ignore[arg-type]
    engine.play(["click"])                      # type: ignore[arg-type]
    engine.update(1.0 / 60.0, None)             # type: ignore[arg-type]
    engine.update("soon", AudioState())         # type: ignore[arg-type]
    assert engine.enabled                       # a caller's bug does not switch the sound off...
    assert engine.last_error                    # ...but it is remembered for whoever is debugging
    engine.update(1.0 / 60.0, AudioState(throttle=1.0, landed=False))
    assert pygame.mixer.Channel(0).get_busy()


def test_one_shots_never_take_a_layer_channel(engine):
    engine.update(1.0 / 60.0, AudioState())
    layer_sounds = [pygame.mixer.Channel(i).get_sound() for i in range(len(tuning.LAYERS))]
    for round_index in range(4):                # more plays than there are one-shot channels
        for name in SOUND_NAMES:
            engine.play(name)
        time.sleep(tuning.ONESHOT_MIN_GAP_S + 0.01)
    assert [pygame.mixer.Channel(i).get_sound() for i in range(len(tuning.LAYERS))] == layer_sounds


def test_set_master_is_clamped_and_glides(engine):
    engine.set_master(5.0)
    assert engine.master == 1.0
    engine.set_master(-2.0)
    assert engine.master == 0.0
    engine.set_master(math.nan)
    assert engine.master == 0.0
    engine.set_master("x")                      # type: ignore[arg-type]
    engine.set_master(0.5)
    channel = pygame.mixer.Channel(tuning.LAYERS.index("engine"))
    volumes = []
    for _ in range(90):
        engine.update(1.0 / 60.0, AudioState(throttle=1.0, landed=False))
        volumes.append(channel.get_volume())
    assert volumes[-1] == pytest.approx(0.5, abs=0.02)
    assert max(b - a for a, b in zip(volumes, volumes[1:])) < 0.1      # no jump: it eased in


def test_stop_all_then_update_restarts_the_layers(engine):
    engine.update(1.0 / 60.0, AudioState(throttle=1.0, landed=False))
    engine.play("launch")
    engine.stop_all()
    engine.update(1.0 / 60.0, AudioState())     # during the fade: must not raise or restart early
    time.sleep(tuning.STOP_FADE_MS / 1000.0 + 0.1)
    engine.update(1.0 / 60.0, AudioState())
    assert pygame.mixer.Channel(0).get_busy()
    engine.stop_all()
    engine.stop_all()                           # twice in a row is fine


def test_disabled_engine_is_a_silent_no_op():
    pygame.mixer.quit()
    engine = AudioEngine(enabled=False)
    assert not engine.enabled
    assert pygame.mixer.get_init() is None      # it did not even start the mixer
    engine.update(1.0 / 60.0, AudioState(throttle=1.0))
    for name in (*SOUND_NAMES, "nope"):
        engine.play(name)
    engine.play_event("crash")
    engine.set_master(0.3)
    engine.stop_all()
    engine.shutdown()
    assert engine.names == ()
    assert pygame.mixer.get_init() is None


def test_engine_goes_quiet_if_the_mixer_cannot_start(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise pygame.error("no audio device")

    monkeypatch.setattr(pygame.mixer, "init", refuse)
    engine = AudioEngine()
    assert not engine.enabled
    assert "no audio device" in engine.last_error
    engine.update(1.0 / 60.0, AudioState(throttle=1.0))
    engine.play("click")
    engine.set_master(0.2)
    engine.stop_all()
    engine.shutdown()


def test_engine_survives_the_mixer_being_closed_under_it():
    engine = AudioEngine()
    assert engine.enabled
    engine.update(1.0 / 60.0, AudioState(throttle=1.0, landed=False))
    pygame.mixer.quit()                         # what pygame.quit() does at shutdown
    for _ in range(3):
        engine.update(1.0 / 60.0, AudioState(throttle=0.2, landed=False))
        engine.play("click")
        engine.stop_all()
        engine.set_master(0.4)
    assert not engine.enabled
    engine.shutdown()


def test_engine_takes_over_a_mixer_that_was_already_open():
    pygame.mixer.quit()
    pygame.mixer.init(22050, -16, 1, 2048)      # someone called pygame.init() first, with other settings
    engine = AudioEngine()
    try:
        assert engine.enabled
        assert pygame.mixer.get_init() == (tuning.SAMPLE_RATE, tuning.SAMPLE_SIZE, tuning.CHANNELS)
    finally:
        engine.shutdown()


def test_encode_handles_the_formats_a_mixer_might_give_us():
    import numpy as np

    samples = np.array([[0.5, -0.5], [2.0, -2.0], [0.0, 0.25]], dtype=np.float32)
    stereo16 = np.frombuffer(encode(samples, -16, 2), dtype="<i2").reshape(-1, 2)
    assert stereo16.tolist() == [[16383, -16383], [32767, -32767], [0, 8191]]       # scaled and clipped
    assert len(encode(samples, -16, 1)) == 3 * 2                                    # mono mixdown
    assert len(encode(samples, 32, 2)) == 3 * 2 * 4                                 # float mixer
    with pytest.raises(ValueError):
        encode(samples, 8, 2)
