"""End-to-end smoke test: the whole game loop, hidden, with no human.

    .venv/bin/python tools/smoke.py                 run it; PNGs go to the output folder
    .venv/bin/python tools/smoke.py --out DIR       choose the folder
    .venv/bin/python tools/smoke.py --no-shots      skip the PNGs (a little faster)

What it does, in one process and one hidden window, at a fixed 1/60 s per frame:

    menu        the lid opens; 2 shows the story picker, Esc goes back; 1 (FREE FLIGHT) opens the box
                onto the pad (the cold open); Esc offers the menu, a second Esc goes there
    workshop    open it, load a starter with a click, place and remove parts with the mouse
                (single, mirrored and refused), reroll the name, save the design
    launch      press Enter, ride the camera ease into the flight scene
    ascent      a GravityTurnAutopilot flies to orbit (the title fades in at the edge of the air)
    warp        hurry time on rails for a while, with the map up
    landing     the World's place_landed helper sets the rocket just above the near moon; it
                settles, the moon wakes (the hook) and the celebration card comes up; Space dismisses it
    crash       a World helper drops the rocket toward the pad: slow motion, then the report card;
                R flies again, a second crash, B goes back to the workshop
    workshop    an edit after the flight earns the next mark number; the save file reloads

Input goes through `pygame.event.post`, so clicks and keys take the same path
as a real mouse and keyboard: App -> scene.handle_event -> BuilderUI /
FlightControls. Every stage checks what it expects and the script exits 1 on
the first surprise; it ends by printing frame-time statistics per stage.

The feature switches in game/config.py may be off, alone or together, and the run
still has to print SMOKE OK: each stage then checks what the switch promises
instead. HOOK_AWAKEN off: every world starts awake and the landing card reads
"landed_far". FLIGHT_REPORT off: no slow motion and no card (the logbook still
counts the landing). COLD_OPEN off: even the first FREE FLIGHT opens the workshop.
STORY_MODE off: the menu has no story picker to visit.
HOOK_LANTERN, FLIGHT_CLOCK and TUTORIAL off change nothing here: the run picks
the lid's kits by key (2, then 1), so kit 0 (LEARN TO FLY) being there or not
does not matter.

Save files are written to <out>/saves (never the player's own). Output folder:
--out, else $FAR_LANTERN_SMOKE_OUT, else <system temp>/far_lantern/build/smoke.
"""
from __future__ import annotations

import argparse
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
from game.scenes import tuning  # noqa: E402
from game.scenes.session import Session  # noqa: E402
from game.sim import starter_designs  # noqa: E402
from game.sim.autopilot import GravityTurnAutopilot  # noqa: E402

ORBIT_ALTITUDE = 200.0
MOON = "moon"


class SmokeFailure(AssertionError):
    """Something did not behave as the smoke test expects."""


def check(condition: bool, message: str) -> None:
    """Fail the run with a readable message."""
    if not condition:
        raise SmokeFailure(message)


def default_out() -> Path:
    """Where the pictures and the scratch saves go when --out is not given."""
    env = os.environ.get("FAR_LANTERN_SMOKE_OUT")
    return Path(env) if env else Path(tempfile.gettempdir()) / "far_lantern" / "build" / "smoke"


class Driver:
    """Runs frames, posts input, takes pictures and keeps the frame-time statistics."""

    def __init__(self, app: App, out: Path, shots: bool) -> None:
        self.app = app
        self.out = out
        self.shots = shots
        self.stage = "start"
        self.times: dict[str, list[tuple[float, float]]] = {}
        self.frames_run = 0
        self.saved: list[Path] = []

    # ------------------------------------------------------------------ frames
    def begin(self, stage: str) -> None:
        """Start a named stage (for the statistics and the log)."""
        self.stage = stage
        print(f"-- {stage}")

    def frames(self, count: int) -> None:
        """Run `count` whole frames."""
        log = self.times.setdefault(self.stage, [])
        for _ in range(count):
            update_ms, draw_ms, _present = self.app.step(FIXED_DT, finish=True)
            log.append((update_ms, draw_ms))
            self.frames_run += 1

    def until(self, done, limit: int, what: str) -> int:
        """Run frames until `done()` is true. Fails if that takes more than `limit` frames."""
        for n in range(limit):
            if done():
                return n
            self.frames(1)
        check(done(), f"timed out after {limit} frames waiting for: {what}")
        return limit

    # ------------------------------------------------------------------- input
    @staticmethod
    def key(key: int) -> None:
        """Press and release a key."""
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key, mod=0, unicode="", scancode=0))

    @staticmethod
    def move(pos: tuple[float, float]) -> None:
        """Move the mouse."""
        p = (int(pos[0]), int(pos[1]))
        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=p, rel=(0, 0), buttons=(0, 0, 0)))

    def click(self, pos: tuple[float, float], button: int = 1) -> None:
        """Move the mouse there, then press and release a button (1 = left, 3 = right)."""
        p = (int(pos[0]), int(pos[1]))
        self.move(p)
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=p, button=button))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=p, button=button))

    # ---------------------------------------------------------------- pictures
    def shot(self, name: str) -> None:
        """Save the frame just drawn."""
        if self.shots:
            path = self.app.save_frame(self.out / f"{name}.png")
            self.saved.append(path)
            print(f"   saved {path}")

    # -------------------------------------------------------------- statistics
    def report(self) -> str:
        """A table of CPU milliseconds per frame for each stage, and overall."""
        lines = [f"{'stage':<12}{'frames':>7}{'update':>9}{'draw':>9}{'total':>9}{'worst':>9}   (CPU ms per frame)"]
        everything: list[tuple[float, float]] = []
        for stage, log in self.times.items():
            if log:
                lines.append(self._row(stage, log))
                everything.extend(log)
        lines.append(self._row("all", everything))
        return "\n".join(lines)

    @staticmethod
    def _row(name: str, log: list[tuple[float, float]]) -> str:
        n = max(len(log), 1)
        update = sum(u for u, _ in log) / n
        draw = sum(d for _, d in log) / n
        worst = max((u + d for u, d in log), default=0.0)
        return f"{name:<12}{len(log):>7}{update:>9.2f}{draw:>9.2f}{update + draw:>9.2f}{worst:>9.2f}"


# ============================================================================
# Stages
# ============================================================================
def cell_centre(builder, part_id: str, gx: int, gy: int) -> tuple[float, float]:
    """Screen point at the middle of a part's footprint whose bottom-left cell is (gx, gy)."""
    from game.sim import parts
    d = parts.CATALOG[part_id]
    return builder.grid_to_screen(gx + d.width * 0.5, gy + d.height * 0.5)


def stage_menu(d: Driver) -> None:
    """The menu (the kit-box lid): the story picker and back; FREE FLIGHT opens the box; Esc twice returns."""
    app = d.app
    d.begin("menu")
    app.switch(app.opening_scene())
    check(app.scene_name == "menu", "the menu did not open")
    d.frames(10)
    d.shot("00a_menu")
    if config.STORY_MODE:
        d.key(pygame.K_2)
        d.frames(3)
        check(app.scene.page == "stories", "2 on the menu should open the story picker")
        d.shot("00b_story_picker")
        d.key(pygame.K_ESCAPE)
        d.frames(2)
        check(app.scene_name == "menu" and app.scene.page == "main", "Esc on the picker should go back to the lid")
    first = app.free_flight_scene()
    d.key(pygame.K_1)                                   # one key from the lid to the pad (or the workshop)
    d.until(lambda: app.scene_name != "menu", 120, "FREE FLIGHT to open the box")
    check(app.scene_name == first, f"FREE FLIGHT should open {first!r}, not {app.scene_name!r}")
    d.frames(30)
    d.shot("00c_free_flight")
    d.key(pygame.K_ESCAPE)
    d.frames(2)
    check(app.scene_name == first, "one Esc in free flight should only offer the menu")
    d.key(pygame.K_ESCAPE)
    d.frames(2)
    check(app.scene_name == "menu", "a second Esc should go back to the menu")


def stage_workshop(d: Driver) -> None:
    """Open the workshop; load, place, mirror, refuse, remove, rename, save."""
    app = d.app
    d.begin("workshop")
    app.switch("build")
    scene = app.scene
    check(app.scene_name == "build", "the workshop did not open")
    d.frames(70)                                        # the camera settles onto the grid
    builder = scene.builder
    d.shot("01_workshop")

    # load a starter with a click on its button
    name_before = app.session.name.full
    rect = builder.button_rect("load_design", "Starter")
    check(rect is not None, "no Starter button in the bottom bar")
    d.click(rect.center)
    d.frames(3)
    starter = starter_designs()["Starter"]
    check(scene.design.signature() == starter.signature(), "clicking Starter did not load the Starter design")
    check(app.session.name.full != name_before, "loading a starter should christen a new rocket")
    check(scene.state.launch_ok, "the Starter should be ready to launch")

    # place one part on the centreline: a nose cone on top of the pod
    cx = config.GRID_W // 2 - 1
    d.click(builder.part_rect("nose").center)
    d.frames(2)
    check(scene.selected == "nose", "clicking the palette did not pick the nose cone")
    spot = cell_centre(builder, "nose", cx, 8)
    d.move(spot)
    d.frames(3)
    check(scene.state.hover == (cx, 8) and scene.state.hover_ok, "the nose cone should fit on top of the pod")
    d.shot("02_workshop_ghost")
    d.click(spot)
    d.frames(2)
    placed = scene.design.part_at(cx, 8)
    check(placed is not None and placed.part_id == "nose", "the nose cone was not placed")

    # a refused placement: the same cell again
    count = len(scene.design.parts)
    d.move(cell_centre(builder, "nose", cx, 9))
    d.frames(1)
    d.click(spot)
    d.frames(2)
    check(len(scene.design.parts) == count, "a part was placed on top of another")
    check(not scene.state.hover_ok and scene.state.hover_note, "a blocked spot should say why")
    d.shot("03_workshop_blocked")

    # mirrored placement: one click, two fins
    check(scene.symmetry, "symmetry should start switched on")
    d.click(builder.part_rect("fin").center)
    d.frames(2)
    d.click(cell_centre(builder, "fin", cx - 1, 3))
    d.frames(2)
    left, right = scene.design.part_at(cx - 1, 3), scene.design.part_at(cx + 2, 3)
    check(left is not None and right is not None and left.part_id == right.part_id == "fin",
          "symmetry should have placed a fin on each side")
    check(left.flip and not right.flip, "side parts should face the hull they hang on")
    d.shot("04_workshop_mirrored")

    # right click removes: the fin and its mirror twin, then the nose cone
    d.click(cell_centre(builder, "fin", cx - 1, 3), button=3)
    d.frames(2)
    check(scene.design.part_at(cx - 1, 3) is None and scene.design.part_at(cx + 2, 3) is None,
          "removing a fin with symmetry on should remove its twin too")
    d.click(spot, button=3)
    d.frames(2)
    check(scene.design.signature() == starter.signature(), "after removing what was added it should be the Starter again")

    # Esc puts the held part away instead of quitting; Tab rolls a new name
    d.key(pygame.K_ESCAPE)
    d.frames(2)
    check(app.scene is scene and scene.selected is None, "Esc should put the held part away, not leave the workshop")
    named = app.session.name.full
    d.key(pygame.K_TAB)
    d.frames(2)
    check(app.session.name.full != named, "Tab should roll a new name")

    # the design is on disk
    saved = app.session.store.read(saves.LAST_DESIGN)
    check(bool(saved) and saved["name"]["base"] == app.session.name.base, "saves/last_design.json was not written")
    path = app.session.store.path(saves.LAST_DESIGN)
    check(path is not None and path.is_file(), "the design save file is missing on disk")


def stage_launch(d: Driver) -> None:
    """Enter: the camera eases back and the flight scene takes over on the pad."""
    app = d.app
    d.begin("launch")
    d.key(pygame.K_RETURN)
    d.frames(int(tuning.BUILD_EASE_OUT * 0.5 / FIXED_DT))
    check(app.scene_name == "build", "the launch ease should still be running")
    d.shot("05_launch_ease")
    d.until(lambda: app.scene_name == "flight", 200, "the flight scene")
    scene = app.scene
    check(scene.world.on_pad() and scene.world.vessel.landed, "the flight should start standing on the pad")
    check(scene.design.name == app.session.name.full, "the rocket should carry its workshop name into the flight")
    d.frames(90)
    d.shot("06_pad")


def stage_ascent(d: Driver) -> None:
    """The autopilot flies a gravity turn to orbit. The title shows once, at the edge of the air."""
    app = d.app
    scene = app.scene
    world = scene.world
    d.begin("ascent")
    scene.autopilot = GravityTurnAutopilot(world, ORBIT_ALTITUDE)
    d.until(lambda: scene.liftoffs > 0, 300, "liftoff")
    check(app.session.seen_opening, "the first liftoff should set the 'opening seen' flag")
    check(scene.report.flight_no == 1, "the first liftoff should be flight number 1")
    d.frames(240)
    d.shot("07_ascent")
    d.until(lambda: scene.feel.title_alpha > 0.95, 3000, "the title at the edge of the atmosphere")
    check(scene.feel.title == strings.TITLE and strings.TITLE in config.TITLE, "the title should be the game's name")
    d.frames(20)
    d.shot("08_title")
    d.until(lambda: world.situation() == "orbiting", 6000, "orbit")
    d.frames(120)
    ap, pe = world.apsides()
    print(f"   in orbit at T+{world.time:.1f} s: {ap:.0f} x {pe:.0f} m, fuel {world.vessel.fuel_fraction * 100:.0f} %")
    d.shot("09_orbit")


def stage_warp(d: Driver) -> None:
    """Hurry time on rails with the map up, then come back."""
    app = d.app
    scene = app.scene
    world = scene.world
    d.begin("warp")
    scene.autopilot = None
    scene.throttle = 0.0
    d.frames(30)
    d.key(pygame.K_m)
    for _ in range(4):
        d.key(pygame.K_PERIOD)
        d.frames(4)
    check(world.warp >= 10, f"warp should be on rails by now, got {world.warp}x")
    before = world.time
    d.frames(180)
    check(world.time - before > 180 * FIXED_DT * 9.0, "time did not hurry under warp")
    d.shot("10_warp_map")
    for _ in range(6):
        d.key(pygame.K_COMMA)
        d.frames(2)
    d.key(pygame.K_m)
    d.frames(20)
    check(world.warp == 1, "warp should be back to normal time")


def stage_landing(d: Driver) -> None:
    """Set down on the near moon: it wakes, and the celebration card comes up."""
    app = d.app
    scene = app.scene
    world = scene.world
    d.begin("landing")
    hook, card = config.HOOK_AWAKEN, config.FLIGHT_REPORT
    if hook:
        check(not scene.discoveries.is_awake(MOON), "the moon should still be asleep")
    else:
        check(scene.discoveries.is_awake(MOON), "with config.HOOK_AWAKEN off every world should start awake")
    world.place_landed(MOON, tuning.PRESET_LANDED_ANGLE)
    v = world.vessel
    r = v.radius()
    lift = 0.6                                          # metres: a gentle drop even without legs
    v.x += v.x / r * lift
    v.y += v.y / r * lift
    v.landed = False
    v.in_contact = False
    world.invalidate_prediction()
    scene.settle()
    d.until(lambda: world.vessel.landed, 600, "the lander coming to rest")
    check(not world.vessel.destroyed, "the gentle drop should not have broken anything")
    d.frames(100)
    if hook:
        check(scene.discoveries.is_awake(MOON), "landing should have woken the moon (the hook)")
    d.shot("11_awaken")
    if card:
        check(scene.report.phase == "wait", "a landing card should be on its way")
        d.until(lambda: scene.report.showing, 900, "the landing card")
        d.frames(200)
        report = scene.report.report
        rule = "woke_world" if hook else "landed_far"
        check(report["kind"] == "landed" and report["rule"] == rule, f"unexpected landing report: {report}")
        check(any("the Moon" in line for line in report["firsts"]), "the card should list the first landing on the Moon")
        print(f"   card: {report['name']}, {report['epithet']} / {report['stamp']} / {report['cause']}")
        d.shot("12_landing_card")
        d.key(pygame.K_SPACE)
        d.frames(5)
        check(not scene.report.busy, "Space should put the celebration card away")
        check(world.vessel.landed, "dismissing the card must not stage or launch anything")
    else:                                               # no card, ever; the logbook still keeps the landing
        d.frames(int((tuning.REPORT_AWAKEN_DELAY + 1.0) / FIXED_DT))
        check(not scene.report.busy and scene.report.report is None,
              "with config.FLIGHT_REPORT off no landing card should come")
        check("landing:" + MOON in app.session.logbook.firsts, "the logbook should still count the landing on the Moon")
        check(world.vessel.landed, "the lander should still be standing")
    if hook:
        check(app.session.awake.get("awake") == [MOON] or MOON in app.session.awake.get("awake", ()),
              "the session should remember the moon is awake")


def drop_on_pad(scene) -> None:
    """Use the World's helpers to put the rocket above the pad, falling fast with dry tanks."""
    world = scene.world
    home = world.system.home
    world.place_in_orbit(home.id, 150.0, angle=world.system.pad_angle, fuel_fraction=0.0)
    v = world.vessel
    r = v.radius()
    v.vx, v.vy = -v.x / r * 40.0, -v.y / r * 40.0
    v.angle = v.hold_angle = v.up_angle()
    world.invalidate_prediction()
    scene.settle()


def stage_crash(d: Driver) -> None:
    """Two crashes: slow motion and the card; R flies again; B returns to the workshop."""
    app = d.app
    scene = app.scene
    d.begin("crash")
    card = config.FLIGHT_REPORT
    drop_on_pad(scene)
    d.until(lambda: scene.world.vessel.destroyed, 600, "the first crash")
    if card:
        check(scene.report.phase == "slowmo", "a crash should start the slow motion")
        check(abs(scene.world.time_scale - config.SLOW_MO_SCALE) < 1e-9, "the world should be running slow")
        d.frames(int(tuning.REPORT_SLOWMO_SECONDS * 0.45 / FIXED_DT))
        d.shot("13_crash_slowmo")
        d.until(lambda: scene.report.showing, 300, "the crash card")
        check(scene.world.time_scale == 1.0, "time should be back to normal once the card is up")
        d.frames(200)
        report = scene.report.report
        check(report["kind"] == "crash" and report["rule"] == "dry", f"unexpected crash report: {report}")
        print(f"   card: {report['name']}, {report['epithet']} / {report['stamp']} / {report['cause']}")
        print(f"         {report['recommendation']}")
        d.shot("14_crash_card")
    else:                                               # a puff of smoke and a toast, at normal speed
        check(not scene.report.busy and scene.world.time_scale == 1.0,
              "with config.FLIGHT_REPORT off a crash should neither slow time nor start a card")
        d.frames(int((tuning.REPORT_SLOWMO_SECONDS + 1.0) / FIXED_DT))
        check(not scene.report.busy and scene.report.report is None,
              "with config.FLIGHT_REPORT off no crash card should come")
        d.shot("14_crash")

    d.key(pygame.K_r)                                   # fly the same rocket again, at once
    d.frames(3)
    check(app.scene is scene and not scene.report.busy, "R should clear the card and stay in the flight")
    check(scene.world.on_pad() and not scene.world.vessel.destroyed, "R should put a new rocket on the pad")
    d.frames(40)

    drop_on_pad(scene)
    if card:
        d.until(lambda: scene.report.showing, 900, "the second crash card")
    else:
        d.until(lambda: scene.world.vessel.destroyed, 600, "the second crash")
    d.frames(30)
    flown = scene.design.signature()
    d.key(pygame.K_b)                                   # back to the workshop
    d.until(lambda: app.scene_name == "build", 10, "the workshop")
    check(app.scene.design.signature() == flown, "B should bring the same rocket back to the workshop")


def stage_return(d: Driver) -> None:
    """Back in the workshop: an edit after a flight earns the next mark; the save reloads."""
    app = d.app
    scene = app.scene
    builder = scene.builder
    d.begin("return")
    d.frames(70)
    mark = app.session.name.mark
    cx = config.GRID_W // 2 - 1
    d.click(builder.part_rect("nose").center)
    d.frames(2)
    d.click(cell_centre(builder, "nose", cx, 8))
    d.frames(30)
    check(app.session.name.mark == mark + 1, "changing a rocket that has flown should earn the next mark number")
    d.move((builder.grid_rect.right + 6, builder.grid_rect.centery))
    d.frames(2)
    d.shot("15_workshop_mk2")

    again = Session.start(saves.SaveStore(app.session.store.directory), seed=1)
    check(again.design is not None and again.design.signature() == scene.design.signature(),
          "the saved design did not reload")
    check(again.name.full == app.session.name.full, "the saved name did not reload")
    check(again.seen_opening and again.logbook.flights == app.session.logbook.flights,
          "the saved progress did not reload")
    check(MOON in again.awake.get("awake", ()), "the saved progress should remember the woken moon")
    print(f"   logbook: {again.logbook.flights} flights, firsts {sorted(again.logbook.firsts)}")


def main() -> int:
    """Run every stage. Exit code 0 if nothing surprised us."""
    p = argparse.ArgumentParser(description="Hidden end-to-end run of Far Lantern.")
    p.add_argument("--out", default=None, help="folder for the PNGs and the scratch save files")
    p.add_argument("--no-shots", action="store_true", help="do not save PNGs")
    args = p.parse_args()
    out = Path(args.out) if args.out else default_out()
    out.mkdir(parents=True, exist_ok=True)

    save_dir = out / "saves"
    scratch = saves.SaveStore(save_dir)
    for name in (saves.LAST_DESIGN, saves.PROGRESS):    # start from a first-time player every run
        scratch.delete(name)

    app = App(AppOptions(hidden=True, frames=1, audio=False, saves_dir=str(save_dir), seed=config.DEFAULT_SEED))
    d = Driver(app, out, not args.no_shots)
    code = 0
    try:
        check(app.opening_scene() == "menu", "a plain start should open on the menu")
        if config.COLD_OPEN:
            check(app.session.cold_open, "a first-time player should get the cold open")
            check(app.free_flight_scene() == "flight", "a first-time FREE FLIGHT should go straight to the pad")
        else:
            check(not app.session.cold_open and app.free_flight_scene() == "build",
                  "with config.COLD_OPEN off even a first FREE FLIGHT should open the workshop")
        stage_menu(d)
        stage_workshop(d)
        stage_launch(d)
        stage_ascent(d)
        stage_warp(d)
        stage_landing(d)
        stage_crash(d)
        stage_return(d)
        check(app.free_flight_scene() == "build", "after a launch, FREE FLIGHT should open the workshop")
        print("SMOKE OK")
    except SmokeFailure as err:
        print(f"SMOKE FAILED in stage '{d.stage}' after {d.frames_run} frames: {err}")
        code = 1
    finally:
        print(d.report())
        app.shutdown()
    return code


if __name__ == "__main__":
    sys.exit(main())
