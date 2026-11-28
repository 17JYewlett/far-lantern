"""Story smoke test: every story end to end, hidden, with scripted players. Prints STORY SMOKE OK.

    .venv/bin/python tools/story_smoke.py --out DIR            every run below, a PNG per beat
    .venv/bin/python tools/story_smoke.py --only red_rescued   one run
    .venv/bin/python tools/story_smoke.py --size 1920x1080     another window size

The runs, at a fixed 1/60 s a frame, through the real scenes (the menu's
start_story, the story scene, the flight scene with its StoryDirector):

    frost_held       Frost Morning the intended way: the Cold Booster Joint Test flown by its call-outs, as
                     the tutorial is (follow_plates: Space, then nothing through the climb and the cold soak,
                     C when its plate shows it), the meeting won (Sconce opens with his damaged-only chart;
                     the seal in meltwater, then the chart of every flight, and Tallow speaks up on his own
                     before Sconce decides), the afternoon launch watched, the ending, the credits, the
                     card. Timed.
    frost_pulled     the joint test left unfinished (Space, no C: a puff of smoke, then G on the hint card,
                     "Go on without it"), so the meeting has no seal: Tallow, the full chart, the kettle
                     boils, and Sconce says what was missing. The dawn launch: the first abort is missed on
                     purpose (back to ten seconds before liftoff), the second fires E at the plume, then C:
                     Pulled Away.
    frost_too_late   dawn forced during the cold soak: too_late, then the dawn launch: Pulled Away.
    red_rescued      Red Dust the intended way: the descent flown like the call says (steering help on
                     retrograde, full power when the base is 10 degrees ahead, then the sim's landing
                     autopilot standing in for the pilot's hands), boarding (the rock comes), the climb
                     flown by the gravity-turn autopilot: Rescued. Timed.
    red_snug         the storm forced during the descent: Snug.
    tea_home         Round Before Tea (the tutorial) flown by its call-outs alone: the pilot presses the key
                     on the step's plate TEA_REACT_S after it shows (a plate with no key: it waits), holds A
                     and W while their plate shows and lets go TEA_LET_GO_S after it changes. So: Space,
                     A until the lean ticks, X once HIGH passes 240 m, T to PROGRADE, the full stop, Z at
                     the top; then T T to RETRO, Z until the line dips, X, C, W below 40 m until it ticks:
                     Home for Tea. Timed, and under TEA_LIMIT_S (4 minutes).
    tea_out          the tea forced during the home flight: Tea First.

Dialogue goes as fast as the keys allow, and the time a new player would
spend reading (the lint's estimate: game/content/story/paths.py) is counted
into the run's time as each line, menu, title or demo goes by, so the run time
is that of a real first run. The story clock holds while people talk (it runs
only in flight: StoryState.pass_time), so reading never spends it, and the
forced runs run it out in flight. A timed run fails above
tuning.RUN_TIME_MAX_S (5 minutes, the card's own 10 s included). Held keys (A, W) are
held through a pygame.key.get_pressed stand-in, as AGENTS.md section 7 shows.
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

from game import app as app_module  # noqa: E402
from game.app import FIXED_DT, App, AppOptions  # noqa: E402
from game.content.story import paths, tuning  # noqa: E402
from game.scenes import story_flow  # noqa: E402
from game.sim import missions  # noqa: E402
from game.sim.autopilot import GravityTurnAutopilot, LandingAutopilot  # noqa: E402
from game.sim.orbit import wrap_angle  # noqa: E402
from game.ui import kit  # noqa: E402

FRAME_LIMIT = 60 * 60 * 9        # frames one run may take (9 minutes of play)
SHOT_AFTER = 45                  # frames into a beat before its picture
REACT_S = 0.8                    # the scripted player's reaction to the plume (inside the 3 s window)
CARD_S = tuning.BEAT_BUDGET_S["frost_morning"]["card"]     # time a player spends on the card
COMMAND_S = {"title": tuning.READ_TITLE_S, "demo": tuning.READ_DEMO_S, "show": tuning.READ_SHOW_S}
CHOICES = {                      # the targets the scripted reader picks in each menu, in order of preference
    "held": ("show_seal", "show_chart_all", "rock_yes", "ready"),
    "lost": ("ask_tallow", "show_chart_all", "rock_no", "crash"),
}
LEAVE_FLIGHT = {"frost_pulled": "cold_soak"}   # run -> the flight it fails on purpose and leaves (G on the card)
RUNS = {                         # run -> (story, choices, abort misses, force the clock out in, timed, ending)
    "frost_held": ("frost_morning", "held", 0, None, True, "held"),
    "frost_pulled": ("frost_morning", "lost", 1, None, False, "pulled_away"),
    "frost_too_late": ("frost_morning", "held", 0, "cold_soak", False, "pulled_away"),
    "red_rescued": ("red_dust", "held", 0, None, True, "rescued"),
    "red_snug": ("red_dust", "held", 0, "down", False, "snug"),
    "tea_home": ("round_before_tea", "held", 0, None, True, "home"),
    "tea_out": ("round_before_tea", "lost", 0, "first_home", False, "tea"),
}
TEA_LIMIT_S = {"tea_home": 240.0}    # the tutorial: a scripted first run well under the 5 minutes, under 4
TEA_REACT_S = 0.9                # the tutorial's scripted pilot: seconds to react to a key on a call-out ...
TEA_LET_GO_S = 0.3               # ... and to let go of a held key (A, W) once its plate changes
TEA_KEYS = {"Space": pygame.K_SPACE, "X": pygame.K_x, "T": pygame.K_t, ".": pygame.K_PERIOD, "Z": pygame.K_z,
            "C": pygame.K_c, "M": pygame.K_m}            # a call-out's key cap -> the key pressed once
TEA_HELD = {"A  D": pygame.K_a, "W": pygame.K_w, "S": pygame.K_s}    # ... -> the key held while it shows
HELD: set[int] = set()           # keys held now (the get_pressed stand-in reads it)


class Held:
    """Stands in for pygame.key.get_pressed(): the controls read held keys (A, W) from it."""

    def __getitem__(self, k: int) -> bool:
        return k in HELD


class SmokeFailure(AssertionError):
    pass


def check(ok: bool, message: str) -> None:
    if not ok:
        raise SmokeFailure(message)


def key(k: int) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=k, mod=0, unicode="", scancode=0))


class Player:
    """Plays one run: reads, chooses, flies, and keeps the score."""

    def __init__(self, app: App, name: str, out: Path | None) -> None:
        self.app = app
        self.name = name
        self.story_id, self.choices, self.misses, self.force_out, self.timed, self.ending = RUNS[name]
        self.out = out
        self.frames = 0
        self.beat = ""
        self.beat_frames = 0
        self.beats: list[str] = []
        self.shots: list[Path] = []
        self.flight: dict = {}
        self.seen_serial = -1
        self.item_cost = 0.0             # reading time of the line or menu on screen
        self.item_real = 0.0             # real time it has been up
        self.handled = 0
        self.reader = None
        self.extra = 0.0                 # reading time spent on top of the frames

    # ------------------------------------------------------------------ frames
    def shot(self, label: str) -> None:
        if self.out is None:
            return
        path = self.out / f"{self.name}_{len(self.shots):02d}_{label}.png"
        self.shots.append(self.app.save_frame(path))

    def step(self) -> None:
        self.app.step(FIXED_DT, finish=True)
        self.frames += 1
        self.beat_frames += 1

    @property
    def run(self):
        return getattr(self.app.session, "story", None)

    def state(self):
        scene = self.app.scene
        st = getattr(scene, "state", None)
        if st is None and getattr(scene, "director", None) is not None:
            st = scene.director.state
        return st

    def play(self) -> dict:
        story_flow.start_story(self.app, self.story_id, resume=False)
        state = self.state()
        check(state is not None, "the story did not start")
        while self.frames < FRAME_LIMIT:
            scene = self.app.scene
            if self.app.scene_name == "menu" or (getattr(scene, "card", None) is not None):
                break
            st = self.state()
            if st is not None:
                state = st
            beat = state.beat
            if beat != self.beat:
                HELD.clear()
                self.flush(state)
                self.beat, self.beat_frames, self.flight = beat, 0, {}
                self.beats.append(beat)
                print(f"   {self.name}: {beat:<20} clock {state.clock.readout()}  run {state.elapsed:6.1f} s")
            if self.beat_frames == SHOT_AFTER:
                self.shot(beat)
            director = getattr(scene, "director", None)
            if director is not None:
                self.fly(scene, director)
            elif getattr(scene, "player", None) is not None:
                self.read(scene, state)
            self.step()
        scene = self.app.scene
        check(getattr(scene, "card", None) is not None, f"{self.name}: no story card after {self.frames} frames "
                                                         f"(beats {self.beats})")
        for _ in range(SHOT_AFTER * 2):
            self.step()
        self.shot("card")
        state = self.state()
        check(state.finished and state.ending == self.ending,
              f"{self.name}: ended {state.ending!r}, expected {self.ending!r} (beats {self.beats})")
        run_time = state.elapsed + CARD_S
        key(pygame.K_RETURN)
        for _ in range(10):
            self.step()
        check(self.app.scene_name in ("menu", "stories"), f"{self.name}: the card did not go back to the menu")
        if self.timed:
            check(run_time <= tuning.RUN_TIME_MAX_S,
                  f"{self.name}: {run_time:.0f} s is over the {tuning.RUN_TIME_MAX_S:.0f} s run-time rule")
            limit = TEA_LIMIT_S.get(self.name)
            check(limit is None or run_time <= limit, f"{self.name}: {run_time:.0f} s is over its {limit} s")
        return {"run": self.name, "ending": state.ending, "time": run_time, "beats": self.beats,
                "frames": self.frames, "shots": self.shots, "clock": state.clock.readout()}

    # ------------------------------------------------------------------ reading
    def read(self, scene, state) -> None:
        """A story scene: show each line, take the run's choices, and count a reader's time into the run's."""
        p = scene.player
        if p is not self.reader:                   # a new scene beat: what the last one still owed first
            self.flush(state)
            self.reader, self.seen_serial, self.handled = p, -1, 0
        self.item_real += FIXED_DT
        while self.handled < len(p.handled):       # titles, demos and shown evidence take reading time too
            cmd = p.commands[self.handled]
            self._spend(state, paths.command_cost(cmd) if cmd.verb in COMMAND_S else 0.0)
            self.handled += 1
        if p.serial != self.seen_serial:
            self.flush(state)
            self.seen_serial = p.serial
            self.item_cost = (paths.line_cost(p.line.text) if p.line is not None
                              else tuning.READ_MENU_S if p.menu is not None else 0.0)
            return
        if p.menu is not None:
            targets = [c.target for c in p.menu.choices]
            pick = next((targets.index(t) for t in CHOICES[self.choices] if t in targets), 0)
            key(pygame.K_1 + pick)
        elif p.line is not None and (getattr(scene, "type", None) is None or scene.type.done):
            key(pygame.K_SPACE)                    # the line has typed out: on to the next

    def flush(self, state) -> None:
        """The line or menu that just went: count what a reader would have taken beyond its frames."""
        self._spend(state, max(0.0, self.item_cost - self.item_real))
        self.item_cost = self.item_real = 0.0

    def _spend(self, state, seconds: float) -> None:
        """Reading time: into the run's time only (the clock holds while people talk)."""
        if seconds > 0.0:
            state.pass_time(seconds)
            self.extra += seconds

    # ------------------------------------------------------------------- flying
    def fly(self, scene, d) -> None:
        """A story flight: what a player who listens to the radio does."""
        f = self.flight
        world = scene.world
        v = world.vessel
        quest = d.quest.id
        t = self.beat_frames * FIXED_DT
        if self.force_out == quest and not f.get("forced") and t > 4.0:
            f["forced"] = True
            d.state.clock.left = min(d.state.clock.left, 2.0)      # the clock runs out in two seconds
        if d.card_up and not f.get("card_shot"):
            f["card_shot"] = True
            self.shot(f"{quest}_hint")
        leave = LEAVE_FLIGHT.get(self.name) == quest
        if leave and d.card_up and not f.get("left"):
            f["left"] = True
            key(pygame.K_g)                        # "Go on without it": on, with no rewards
        if d.phase in ("leaving", "countdown") or d.phase == "failed":
            return
        if quest == "cold_soak":
            if not leave:
                self.follow_plates(d, f, world)    # the joint test is taught by its call-outs, like the tutorial
            elif v.landed and d.liftoff_time is None and t > 1.0 and not f.get("lit"):
                f["lit"] = True
                key(pygame.K_SPACE)                # ... and never C: it comes down in a puff of smoke
        elif quest == "dawn_launch":
            if d.attempts != f.get("attempt"):
                f.clear()
                f["attempt"] = d.attempts
            if d.leak_time is not None and not f.get("seen_leak"):
                f["seen_leak"] = True
                self.shot("dawn_launch_leak")
            missed = d.attempts <= self.misses
            if d.leak_time is not None and not missed and not f.get("tower") \
                    and world.time - d.leak_time >= REACT_S:
                f["tower"] = True
                key(pygame.K_e)
            if f.get("tower") and not f.get("chute") and world.time - d.leak_time >= REACT_S + 1.0:
                f["chute"] = True
                key(pygame.K_c)
        elif quest == "down":
            self.fly_down(scene, d, f, world, v)
        elif quest == "up":
            if v.landed and not f.get("pilot") and t > 1.5:
                f["pilot"] = True
                scene.autopilot = GravityTurnAutopilot(world, v.body.low_orbit_altitude)
        elif quest == "first_up":
            self.fly_first_up(d, f, world, v)
        elif quest == "first_home":
            self.fly_first_home(scene, d, f, world, v)

    # ------------------------------------------------------------------ the tutorial
    def wait(self, f: dict, name: str, seconds: float) -> bool:
        """True once `seconds` have passed since this was first asked (a pilot's pause)."""
        start = f.setdefault("_" + name, self.frames)
        return (self.frames - start) * FIXED_DT >= seconds

    def step_in_hand(self, d, f: dict, shot: bool = True) -> str | None:
        """The tutorial step in hand (its id), with a picture of its call-out the first time (`shot`)."""
        tr = d.tracker
        o = next((o for o in tr.flight.objectives if tr.is_active(o)), None) if tr is not None else None
        if o is None:
            return None
        if shot and self.wait(f, "seen_" + o.id, 0.5) and not f.get("shot_" + o.id):
            f["shot_" + o.id] = True
            self.shot(f"{d.quest.id}_{o.id}")
        return o.id

    def fly_first_up(self, d, f, world, v) -> None:
        """Up and round, by the call-outs (follow_plates)."""
        self.follow_plates(d, f, world)

    def fly_first_home(self, scene, d, f, world, v) -> None:
        """Home for tea, by the call-outs (follow_plates)."""
        self.follow_plates(d, f, world)

    def follow_plates(self, d, f, world) -> None:
        """A first pilot who does what the step's call-out says (story_overlay.step_callout): its key
        TEA_REACT_S after it shows, again after as long if it still shows; a held key (A, W, S) held while
        its plate shows and let go TEA_LET_GO_S after it changes; nothing while a plate has no key."""
        from game.scenes import story_overlay
        if d.attempts != f.get("attempt"):
            f.clear()
            f["attempt"] = d.attempts
            HELD.clear()
        shown = story_overlay.step_callout(d)
        cap = shown[1][0] if shown is not None else None
        plate = (shown[0], shown[1]) if shown is not None else None
        if plate != f.get("plate"):
            f["plate"], f["plate_at"] = plate, self.frames
            if HELD:
                f["let_go_at"] = self.frames + int(round(TEA_LET_GO_S / FIXED_DT))
        step = self.step_in_hand(d, f, shot=False)
        if plate is not None and step is not None and (self.frames - f["plate_at"]) * FIXED_DT >= 0.4:
            name = f"{d.quest.id}_{step}_{'wait' if cap is None else 'key'}"
            if not f.get("shot_" + name):                # a picture of each step's plate, waiting and with its key
                f["shot_" + name] = True
                self.shot(name)
        if f.get("let_go_at") is not None and self.frames >= f["let_go_at"]:
            HELD.clear()
            f["let_go_at"] = None
        if cap is None or (self.frames - f["plate_at"]) * FIXED_DT < TEA_REACT_S:
            return
        if cap in TEA_HELD:
            HELD.add(TEA_HELD[cap])
        elif cap in TEA_KEYS:
            key(TEA_KEYS[cap])
            f["plate_at"] = self.frames                  # still showing after another pause: press it again

    def fly_down(self, scene, d, f, world, v) -> None:
        """Burn when the base is MissionStart.burn_lead_deg ahead (the steering help is already on
        retrograde), cut at no sideways speed, then the sim's landing autopilot brakes it down."""
        lead = missions.MISSION_STARTS["red_dust_lander"].burn_lead_deg
        ahead = math.degrees(wrap_angle(world.system.pad_angle - v.up_angle()))
        if not f.get("chute"):
            f["chute"] = True
            key(pygame.K_c)
        if not f.get("burn") and ahead <= lead:
            f["burn"] = True
            key(pygame.K_z)
            self.shot("down_burn")
        elif f.get("burn") and not f.get("cut") and v.horizontal_speed() < missions.LANDING_HANDOVER_SPEED:
            f["cut"] = True                        # (no X: a pilot key would send the autopilot away)
            pilot = LandingAutopilot(world)
            pilot.phase = "fall"
            scene.autopilot = pilot
        if f.get("cut") and not f.get("map") and v.altitude() < 60.0:
            f["map"] = True
            self.shot("down_low")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=os.environ.get("FAR_LANTERN_SMOKE_OUT")
                        or str(Path(tempfile.gettempdir()) / "far_lantern" / "build" / "story_smoke"))
    parser.add_argument("--only", action="append", choices=sorted(RUNS))
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--no-shots", action="store_true")
    args = parser.parse_args(argv)
    out = Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    w, h = (int(x) for x in args.size.lower().split("x"))
    if story_flow.FLIGHT_SCENE not in app_module.SCENES:      # until game/app.py lists it
        print(f"note: game.app.SCENES has no {story_flow.FLIGHT_SCENE!r}; registering it for this run")
        app_module.SCENES[story_flow.FLIGHT_SCENE] = "game.scenes.story_flow:StoryFlightScene"
    app = App(AppOptions(size=(w, h), hidden=True, frames=1, audio=False, saves_dir=str(out / "saves")))
    kit.set_window(app.size)
    results = []
    real_get_pressed = pygame.key.get_pressed
    pygame.key.get_pressed = lambda: Held()
    try:
        for name in args.only or list(RUNS):
            print(f"-- {name}")
            player = Player(app, name, None if args.no_shots else out)
            results.append(player.play())
    except SmokeFailure as err:
        print(f"STORY SMOKE FAILED: {err}")
        return 1
    finally:
        pygame.key.get_pressed = real_get_pressed
        app.shutdown()
    for r in results:
        mm, ss = divmod(int(round(r["time"])), 60)
        print(f"{r['run']:<16} {r['ending']:<12} {mm}:{ss:02d}  clock left {r['clock']}  ({len(r['beats'])} beats, "
              f"{r['frames']} frames, {len(r['shots'])} PNGs)")
    print(f"pictures in {out}")
    print("STORY SMOKE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
