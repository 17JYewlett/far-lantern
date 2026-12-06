"""Pad smoke test: the game played with a controller, hidden, from posted controller events only.

    .venv/bin/python tools/pad_smoke.py --out DIR                  a PlayStation pad, 1280x720
    .venv/bin/python tools/pad_smoke.py --out DIR --style xbox --size 1600x900
    .venv/bin/python tools/pad_smoke.py --out DIR --no-shots

No real controller is needed: the run plugs in a synthetic one (a
CONTROLLERDEVICEADDED event carrying a name) and posts its button and axis
events, which take the same path as a real pad's: App -> pads and the last
device -> scene.handle_event. A scripted run never starts SDL's controller
support. One hidden window, a fixed 1/60 s a frame:

    menu        the pad is plugged in (its note shows); the D-pad moves to FREE FLIGHT, Cross / A opens it
    flight      on the pad, Cross / A lights the engine; the left stick steers, LT / L2 eases the throttle;
                Options / Menu is Esc: the first press pauses (the world waits under the pause plate, with the
                pad's pictures), and Cross / A carries on without staging (config.PAUSE off: it offers the menu)
    card        a crash brings the card; Circle / B goes to the workshop
    workshop    the pointer shows; R1 / RB picks a part, the stick points at the grid, Cross / A places it,
                Circle / B takes it off again, and again puts the held part away
    dialogue    Frost Morning's meeting: Cross / A advances a line, the D-pad moves the choice, Cross / A picks
    story       Round Before Tea's first flight: its call-out shows the pad's button; Cross / A lights the engine
    end card    the story card with the pad's buttons
    unplug      the pad is pulled out: the keyboard has it again, and a note says so

Every stage checks what it expects; the first surprise prints PAD SMOKE FAILED
and exits 1. It ends with PAD SMOKE OK. PNGs (with the pad's pictures) and the
scratch saves go to --out (never the player's saves/), else
<system temp>/far_lantern/build/pad_smoke.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from game import config, saves  # noqa: E402
from game.app import FIXED_DT, App, AppOptions  # noqa: E402
from game.content import strings  # noqa: E402
from game.input import tuning as input_tuning  # noqa: E402
from game.input.pad import AXIS_FULL, BUTTON_OF  # noqa: E402
from game.sim import parts  # noqa: E402

NAMES = {"playstation": "DualSense Wireless Controller", "xbox": "Xbox Series X Controller"}
INSTANCE = 4
LX, LY = pygame.CONTROLLER_AXIS_LEFTX, pygame.CONTROLLER_AXIS_LEFTY
L2 = pygame.CONTROLLER_AXIS_TRIGGERLEFT


class PadSmokeFailure(AssertionError):
    """Something did not behave as expected."""


def check(condition: bool, message: str) -> None:
    if not condition:
        raise PadSmokeFailure(message)


def default_out() -> Path:
    return Path(tempfile.gettempdir()) / "far_lantern" / "build" / "pad_smoke"


class Driver:
    """Frames, a synthetic pad, pictures."""

    def __init__(self, app: App, out: Path, shots: bool, style: str) -> None:
        self.app, self.out, self.shots, self.style = app, out, shots, style
        self.stage = "start"
        self.frames_run = 0

    def begin(self, stage: str) -> None:
        self.stage = stage
        print(f"-- {stage}")

    def frames(self, count: int) -> None:
        for _ in range(count):
            self.app.step(FIXED_DT)
            self.frames_run += 1

    def until(self, done, limit: int, what: str) -> None:
        for _ in range(limit):
            if done():
                return
            self.frames(1)
        check(done(), f"timed out after {limit} frames waiting for: {what}")

    def shot(self, name: str) -> None:
        if self.shots:
            path = self.app.save_frame(self.out / f"{self.style}_{name}.png")
            print(f"   saved {path}")

    # ------------------------------------------------------------------ the pad
    @staticmethod
    def post(kind: int, **attrs) -> None:
        pygame.event.post(pygame.event.Event(kind, instance_id=INSTANCE, **attrs))

    def plug(self) -> None:
        self.post(pygame.CONTROLLERDEVICEADDED, device_index=0, name=NAMES[self.style])

    def unplug(self) -> None:
        self.post(pygame.CONTROLLERDEVICEREMOVED)

    def press(self, name: str, frames: int = 2) -> None:
        """A button down, a frame, up."""
        self.post(pygame.CONTROLLERBUTTONDOWN, button=BUTTON_OF[name])
        self.frames(1)
        self.post(pygame.CONTROLLERBUTTONUP, button=BUTTON_OF[name])
        self.frames(frames)

    def axis(self, code: int, value: float) -> None:
        self.post(pygame.CONTROLLERAXISMOTION, axis=code, value=int(max(-1.0, min(1.0, value)) * AXIS_FULL))

    def stick(self, x: float, y: float) -> None:
        self.axis(LX, x)
        self.axis(LY, y)

    def point_at(self, target: tuple[float, float], pointer, limit: int = 600) -> None:
        """Steer the workshop's pointer onto a screen point with the left stick, slowing as it nears."""
        dz = input_tuning.DEAD_ZONE
        h = self.app.size[1]
        for _ in range(limit):
            px, py = pointer()
            dx, dy = target[0] - px, target[1] - py
            dist = math.hypot(dx, dy)
            if dist < 2.0:
                break
            from game.scenes import build_pad          # the speed the pointer moves at
            per_frame = dist / 3.0
            m = (per_frame * 60.0 / (build_pad.POINTER_SPEED * h)) ** (1.0 / build_pad.POINTER_CURVE)
            m = max(0.04, min(1.0, m))
            lean = dz + m * (1.0 - dz)
            self.stick(dx / dist * lean, dy / dist * lean)
            self.frames(1)
        self.stick(0.0, 0.0)
        self.frames(1)
        px, py = pointer()
        check(math.hypot(target[0] - px, target[1] - py) < 4.0, f"the pointer did not reach {target}")


# ============================================================================
# Stages
# ============================================================================
def stage_menu(d: Driver) -> None:
    app = d.app
    d.begin("menu")
    d.frames(20)
    check(app.scene_name == "menu", "a plain start should open on the menu")
    d.plug()
    d.frames(3)
    check(app.pads.connected == 1, "the pad should be connected")
    check(app.device == "keyboard", "plugging a pad in should not switch the pictures by itself")
    check(app.scene._note == strings.PAD_READY.format(name=NAMES[d.style]), "the menu should say the pad is ready")
    scene = app.scene
    for _ in range(len(scene.items()) + 1):
        if scene.items()[scene.selected].id == "free":
            break
        d.press("dpad_down")
    check(scene.items()[scene.selected].id == "free", "the D-pad should reach FREE FLIGHT")
    check(app.device == d.style, f"a pad's button should switch the pictures to {d.style}, not {app.device}")
    d.frames(5)
    d.shot("01_menu")
    d.press("south")
    d.until(lambda: app.scene_name == "flight", 240, "FREE FLIGHT opening the pad")


def stage_flight(d: Driver) -> None:
    app = d.app
    scene = app.scene
    d.begin("flight")
    d.frames(60)
    d.shot("02_pad_callout")
    d.press("south")
    check(scene.throttle > 0.9, "Cross / A should light the engine")
    d.until(lambda: scene.liftoffs > 0, 300, "liftoff")
    d.frames(20)
    d.stick(-0.8, 0.0)
    d.frames(10)
    check(scene.steer > 0.5, f"the stick leaning left should steer left (steer {scene.steer:.2f})")
    d.shot("03_flight_strip")
    d.stick(0.0, 0.0)
    d.frames(2)
    check(scene.steer == 0.0, "a centred stick should not steer")
    before = scene.throttle
    d.axis(L2, 0.7)
    d.frames(20)
    d.axis(L2, 0.0)
    d.frames(1)
    check(scene.throttle < before, "LT / L2 should ease the throttle")
    d.press("start")
    if not getattr(config, "PAUSE", True):
        check(app.esc_offered > 0.0, "Options / Menu should be Esc: the first press offers the menu")
        return
    check(app.paused and app.scene is scene, "Options / Menu should be Esc: the first press pauses the flight")
    held, parts = scene.world.time, len(scene.world.vessel.design.parts)
    d.frames(30)
    check(scene.world.time == held, "the world should wait while the flight is paused")
    d.shot("03b_paused")
    d.press("south")
    check(not app.paused, "Cross / A should carry on")
    check(len(scene.world.vessel.design.parts) == parts, "the press that carries on should not also stage")
    d.frames(2)
    check(scene.world.time > held, "the world should go on again")


def drop_on_pad(scene) -> None:
    """Put the rocket above the pad, falling fast with dry tanks (as tools/smoke.py does)."""
    world = scene.world
    world.place_in_orbit(world.system.home.id, 150.0, angle=world.system.pad_angle, fuel_fraction=0.0)
    v = world.vessel
    r = v.radius()
    v.vx, v.vy = -v.x / r * 40.0, -v.y / r * 40.0
    v.angle = v.hold_angle = v.up_angle()
    world.invalidate_prediction()
    scene.settle()


def stage_card(d: Driver) -> None:
    app = d.app
    scene = app.scene
    d.begin("card")
    drop_on_pad(scene)
    d.until(lambda: scene.world.vessel.destroyed, 600, "the crash")
    if config.FLIGHT_REPORT:
        d.until(lambda: scene.report.showing, 400, "the crash card")
        d.frames(60)
        hints = scene.report._shown().get("hints") or []
        check(hints and all(cap.startswith("pad:") for cap, _ in hints), f"the card should show pad buttons: {hints}")
        d.shot("04_card")
        d.press("east")
    else:
        app.scene.to_workshop()
    d.until(lambda: app.scene_name == "build", 120, "Circle / B going to the workshop")


def stage_workshop(d: Driver) -> None:
    app = d.app
    scene = app.scene
    builder = scene.builder
    d.begin("workshop")
    d.frames(90)
    check(builder.pointer is not None, "the workshop should show the pad's pointer")
    check(builder.labels["launch_key"].startswith("pad:"), "LAUNCH should show the pad's button")
    d.press("r1")
    part = scene.selected
    check(part is not None, "R1 / RB should pick a part")
    d.press("r1")
    check(scene.selected not in (None, part), "R1 / RB again should pick the next part")
    part = scene.selected
    w = parts.CATALOG[part].width
    spot = next(((gx, gy) for gy in range(2, config.GRID_H) for gx in range(config.GRID_W)
                 if scene.design.can_place(part, gx, gy)[0] and gx + w <= config.GRID_W // 2), None)
    check(spot is not None, f"no free spot for {part}")
    pd = parts.CATALOG[part]
    target = builder.grid_to_screen(spot[0] + pd.width * 0.5, spot[1] + pd.height * 0.5)
    d.point_at(target, lambda: scene.pad.point)
    count = len(scene.design.parts)
    d.press("south", frames=5)
    check(len(scene.design.parts) > count, f"Cross / A should place the {part} at {spot}")
    d.frames(10)
    d.shot("05_workshop")
    d.press("east")
    check(len(scene.design.parts) == count, "Circle / B should remove the part under the pointer")
    d.press("east")
    check(scene.selected is None, "Circle / B on an empty spot should put the held part away")


def stage_dialogue(d: Driver) -> None:
    app = d.app
    d.begin("dialogue")
    app.switch("story", story="frost_morning", beat="meeting")
    scene = app.scene
    d.frames(30)
    p = scene.player
    check(p is not None and p.line is not None, "the meeting should open on a line")
    serial = p.serial
    d.press("south")                                  # the whole line
    d.press("south")                                  # the next one
    check(p.serial > serial, "Cross / A should advance a line")
    d.until(lambda: scene.type is not None and scene.type.done, 600, "a line typed out")
    d.frames(10)
    d.shot("06_story_line")
    for _ in range(60):
        if p.menu is not None:
            break
        d.press("south", frames=3)
    check(p.menu is not None and len(p.menu.choices) > 1, "the meeting should come to a choice")
    d.frames(10)
    d.press("dpad_down", frames=5)
    check(scene.hover == 1, f"the D-pad should move the highlighted choice (hover {scene.hover})")
    d.shot("07_story_choices")
    serial = p.serial
    d.press("south", frames=5)
    check(p.serial > serial, "Cross / A should pick the highlighted choice")


def stage_story_flight(d: Driver) -> None:
    app = d.app
    d.begin("story")
    app.switch("story", story="round_before_tea", beat="up")
    d.until(lambda: app.scene_name == "story_flight", 60, "the tutorial's first flight")
    scene = app.scene
    d.frames(90)
    from game.scenes import story_overlay
    shown = story_overlay.step_callout(scene.director)
    check(shown is not None and shown[1][0] == "Space", f"the first step should be the engine's call-out: {shown}")
    d.shot("08_story_callout")
    d.press("south")
    d.until(lambda: scene.liftoffs > 0, 300, "the tutorial's liftoff")
    d.frames(40)
    d.shot("09_story_lean")


def stage_end_card(d: Driver) -> None:
    app = d.app
    d.begin("end card")
    app.switch("story", story="round_before_tea", beat="card")
    d.frames(30)
    check(app.scene.card is not None, "the story card should be up")
    d.shot("10_story_card")


def stage_unplug(d: Driver) -> None:
    app = d.app
    d.begin("unplug")
    d.unplug()
    d.frames(3)
    check(app.pads.connected == 0 and app.device == "keyboard", "pulling the pad out should hand back to the keyboard")
    check(app.scene._note == strings.PAD_GONE, "a note should say the keyboard has it now")
    d.shot("11_unplugged")


def main() -> int:
    p = argparse.ArgumentParser(description="Hidden run of Far Lantern played with a synthetic controller.")
    p.add_argument("--out", default=None, help="folder for the PNGs and the scratch save files")
    p.add_argument("--style", choices=sorted(NAMES), default="playstation", help="which pad to plug in")
    p.add_argument("--size", default="1280x720", help="window size, WxH")
    p.add_argument("--no-shots", action="store_true", help="do not save PNGs")
    args = p.parse_args()
    out = Path(args.out) if args.out else default_out()
    out.mkdir(parents=True, exist_ok=True)
    w, h = (int(v) for v in args.size.lower().split("x"))
    save_dir = out / "saves"
    scratch = saves.SaveStore(save_dir)
    for name in (saves.LAST_DESIGN, saves.PROGRESS):       # a first-time player every run
        scratch.delete(name)
    if not getattr(config, "CONTROLLER", True):
        print("config.CONTROLLER is off: no pads to test")
        print("PAD SMOKE OK")
        return 0
    # pause=True: a scripted run pauses only when it asks (game/pause.py); the window's focus never does here
    app = App(AppOptions(size=(w, h), hidden=True, frames=1, audio=False, saves_dir=str(save_dir),
                         seed=config.DEFAULT_SEED, pause=True, pause_away=False))
    d = Driver(app, out, not args.no_shots, args.style)
    code = 0
    try:
        app.begin()
        stage_menu(d)
        stage_flight(d)
        stage_card(d)
        stage_workshop(d)
        stage_dialogue(d)
        stage_story_flight(d)
        stage_end_card(d)
        stage_unplug(d)
        print(f"{d.frames_run} frames")
        print("PAD SMOKE OK")
    except PadSmokeFailure as err:
        print(f"PAD SMOKE FAILED in stage '{d.stage}' after {d.frames_run} frames: {err}")
        code = 1
    finally:
        app.shutdown()
    return code


if __name__ == "__main__":
    sys.exit(main())
