"""Pads (game/input/pad.py, device.py, Stage 7.5b), from synthetic controller events: events to PadState and
dead zones, the last device used, a hold across a scene change, hot-plug, the workshop's pointer, and the
stick and triggers in flight. No real controller and no window."""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game.app import App  # noqa: E402
from game.content import strings  # noqa: E402
from game.input import device as input_device  # noqa: E402
from game.input import tuning  # noqa: E402
from game.input.bindings import Bindings  # noqa: E402
from game.input.pad import BUTTON_OF, Pads, family  # noqa: E402
from game.scenes.build_pad import BuildPad  # noqa: E402
from game.scenes.flight_controls import FlightControls  # noqa: E402

FULL = 32767


def added(name: str, iid: int = 7) -> pygame.event.Event:
    return pygame.event.Event(pygame.CONTROLLERDEVICEADDED, device_index=0, instance_id=iid, name=name)


def button(name: str, down: bool = True, iid: int = 7) -> pygame.event.Event:
    kind = pygame.CONTROLLERBUTTONDOWN if down else pygame.CONTROLLERBUTTONUP
    return pygame.event.Event(kind, instance_id=iid, button=BUTTON_OF[name])


def axis(code: int, value: float, iid: int = 7) -> pygame.event.Event:
    return pygame.event.Event(pygame.CONTROLLERAXISMOTION, instance_id=iid, axis=code, value=int(value * FULL))


@pytest.fixture(autouse=True)
def _pygame():
    pygame.init()
    pygame.event.clear()
    yield


def feed(pads: Pads, *events) -> list:
    """Hand events to the pads as the App does (once each), returning what each pressed."""
    out = []
    for e in events:
        pads.handle(e)
        out.append(pads.press_of(e))
    return out


def test_family_names():
    assert family("DualSense Wireless Controller") == family("PS4 Controller") == "playstation"
    assert family("Xbox Series X Controller") == family("XInput Controller") == "xbox"
    assert family("8BitDo Pro 2") == family("") == "generic"


def test_events_make_the_state_with_dead_zones_and_fresh_presses():
    pads = Pads()
    assert pads.handle(added("PS5 Controller")) == ("ready", "PS5 Controller")
    (fam, state), = pads.pads()
    assert fam == "playstation"
    assert feed(pads, button("south")) == [("playstation", "south")]
    assert state.value("south") == 1.0 and pads.press_of(button("south")) is not None
    feed(pads, button("south", down=False))
    assert state.value("south") == 0.0
    # a stick drifting inside its dead zone is at rest; past it, it leans 0..1 and presses past SWITCH_AXIS
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, -0.15)) == [None]
    assert state.value("lstick_left") == 0.0 and pads.stick("lstick") == (0.0, 0.0)
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, -0.4)) == [None]
    assert 0.0 < state.value("lstick_left") < 0.5 and state.value("lstick_right") == 0.0
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, -0.8)) == [("playstation", "lstick_left")]
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, -0.9)) == [None]          # still leaning: no new press
    # a trigger counts as a press only pulled fully
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 0.6)) == [None]
    assert state.value("r2") > 0.4
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, tuning.LAUNCH_TRIGGER + 0.05)) == [("playstation", "r2")]
    b = Bindings()
    b.pad = pads
    assert b.amount("throttle_up") > 0.9 and b.amount("steer_left") > 0.8
    assert b.pressed(button("south"), "flight") == "stage"


def test_the_last_device_used_wins_and_only_real_use_switches():
    pads, dev = Pads(), input_device.Device()
    for e in (added("Xbox One Controller"), button("north")):
        pads.handle(e)
        dev.observe(e, pads)
    assert dev.current == "xbox"
    for e in (pygame.event.Event(pygame.MOUSEMOTION, pos=(5, 5), rel=(3, 0), buttons=(0, 0, 0)),):
        dev.observe(e, pads)
    assert dev.current == "xbox"                                  # a bumped mouse does not switch
    dev.observe(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w, mod=0, unicode="w"), pads)
    assert dev.current == "keyboard"                              # any key switches straight back
    drift = axis(pygame.CONTROLLER_AXIS_LEFTY, 0.3)
    pads.handle(drift)
    dev.observe(drift, pads)
    assert dev.current == "keyboard"                              # a drifting stick does not switch
    push = axis(pygame.CONTROLLER_AXIS_LEFTY, 0.7)
    pads.handle(push)
    dev.observe(push, pads)
    assert dev.current == "xbox"
    dev.observe(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(5, 5), button=1), pads)
    assert dev.current == "keyboard"
    assert input_device.picture("pad:south", "playstation") == "pad:playstation:south"
    assert input_device.picture("pad:r2  pad:l2", "generic") == "pad:xbox:r2  pad:xbox:l2"


def test_a_hold_across_a_scene_change_is_not_pressed_until_let_go():
    pads = Pads()
    b = Bindings()
    b.pad = pads
    feed(pads, added("Xbox Controller"), axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 1.0), button("south"))
    assert b.amount("throttle_up") == 1.0
    pads.latch()                                                  # what App.switch does
    assert b.amount("throttle_up") == 0.0 and b.amount("stage") == 0.0
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 0.95)) == [None]
    assert b.amount("throttle_up") == 0.0                         # still held: still not pressed
    feed(pads, axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 0.0), button("south", down=False))
    assert feed(pads, axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 1.0)) == [("xbox", "r2")]
    assert b.amount("throttle_up") == 1.0
    assert feed(pads, button("south")) == [("xbox", "south")]


def test_hot_plug_with_a_fake_pad_tells_the_player_and_hands_back_to_the_keyboard():
    said = []
    fake = SimpleNamespace(pads=Pads(), tracker=input_device.Device(), _notify=lambda t, k="info": said.append(t),
                           scene=None)
    fake.session = SimpleNamespace(bindings=Bindings())
    fake.press_escape = lambda: said.append("ESC")
    fake._pad_note = lambda note: App._pad_note(fake, note)
    for e in (added("DualShock 4", iid=3), button("west", iid=3)):
        App._handle_event(fake, e)
    assert said == [strings.PAD_READY.format(name="DualShock 4")]
    assert App.device.fget(fake) == "playstation"
    fake.session.bindings.pictures = "xbox"                       # the Controls page's choice
    assert App.device.fget(fake) == "xbox"
    App._handle_event(fake, button("start", iid=3))               # Options is Esc, not the scene's
    assert said[-1] == "ESC"
    App._handle_event(fake, pygame.event.Event(pygame.CONTROLLERDEVICEREMOVED, instance_id=3))
    assert said[-1] == strings.PAD_GONE and fake.tracker.current == "keyboard" and fake.pads.connected == 0


def test_options_on_the_lid_asks_once_before_quitting():
    """A pad's Options / Menu is Esc: on the lid one press only says so (in the pad's own words), a second
    within ESC_AGAIN_S quits. Pressing Start on a title is a reflex; it must not close the game."""
    app = App.__new__(App)
    app.options = SimpleNamespace(scripted=True, seed=None)
    app.session = SimpleNamespace(bindings=Bindings())
    app.pads, app.tracker = Pads(), input_device.Device()
    app.pads.handle(added("Xbox Series X Controller", iid=5))
    notes: list[str] = []
    app.scene = SimpleNamespace(notify=lambda text, kind="info": notes.append(text), on_escape=lambda: False,
                                handle_event=lambda event: None)
    app.scene_name, app.esc_offered, app.running = "menu", 0.0, True
    app._classes = {}
    App._handle_event(app, button("start", iid=5))
    assert app.running and notes == ["The Menu button again to quit."]     # (a scripted run saves nothing)
    App._handle_event(app, button("start", down=False, iid=5))
    App._handle_event(app, button("start", iid=5))
    assert not app.running


def test_the_workshop_pointer_hands_its_own_events_over_without_posting_them():
    pads = Pads()
    feed(pads, added("Xbox Controller"))
    bindings = Bindings()
    bindings.pad = pads
    got = []
    builder = SimpleNamespace(grid_rect=pygame.Rect(400, 200, 300, 300), pointer=None,
                              handle_event=lambda e: got.append(e) or None, act=lambda a: None,
                              set_labels=lambda labels: None)
    app = SimpleNamespace(device="xbox", session=SimpleNamespace(bindings=bindings))
    scene = SimpleNamespace(app=app, builder=builder, size=(1280, 720), _apply=lambda a: None,
                            set_parts=lambda: None)
    pad = BuildPad(scene)
    dev = input_device.Device()
    dev.current = "xbox"
    start = pad.point
    feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, 1.0))
    pad.update(0.1)
    assert pad.point[0] > start[0] and builder.pointer == pad.point
    for e in (button("south"), button("south", down=False)):
        feed(pads, e)
        assert pad.handle_event(e)
    kinds = [e.type for e in got]
    assert kinds == [pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP]
    assert got[1].button == 1 and got[1].pos == pad.point
    assert not pygame.event.peek([pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP])   # never posted
    for e in pygame.event.get():            # what the App's tracker sees: none of the pointer's own events
        dev.observe(e, pads)
    assert dev.current == "xbox"


def test_the_stick_steers_by_how_far_and_a_pad_takes_over_from_the_autopilot():
    pads = Pads()
    bindings = Bindings()
    bindings.pad = pads
    took = []
    scene = SimpleNamespace(app=SimpleNamespace(session=SimpleNamespace(bindings=bindings)), steer=0.0,
                            throttle=0.0, cam=SimpleNamespace(zoom_input=0.0), autopilot=object(),
                            take_over=lambda: took.append(True))
    controls = FlightControls(scene)
    feed(pads, added("Xbox Controller"), axis(pygame.CONTROLLER_AXIS_LEFTX, -0.1))
    controls.update(0.1)
    assert scene.steer == 0.0 and not took                       # a drifting stick does nothing
    feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, -0.6))
    controls.update(0.1)
    assert 0.0 < scene.steer < 1.0 and took                      # stick left: steer left (positive), partly
    feed(pads, axis(pygame.CONTROLLER_AXIS_LEFTX, 0.0), axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 0.5))
    controls.update(1.0)
    half = scene.throttle
    feed(pads, axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT, 1.0))
    scene.throttle = 0.0
    controls.update(1.0)
    assert scene.steer == 0.0 and 0.0 < half < scene.throttle    # a harder pull, a faster throttle
