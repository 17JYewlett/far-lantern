"""Story smoke test: every story end to end, hidden, with scripted players. Prints STORY SMOKE OK.

    .venv/bin/python tools/story_smoke.py --out DIR            every run, a PNG per beat
    .venv/bin/python tools/story_smoke.py --only red_rescued   one run (give --only again for more)
    .venv/bin/python tools/story_smoke.py --size 1920x1080     another window size

The runs live beside this file, one module per story (tools/story_runs/:
frost_morning.py, red_dust.py, round_before_tea.py; a new story adds its own
<id>.py and nothing else). Each module lists its runs (RUNS, a spec.Run each:
the choices, what goes wrong on purpose, the ending), its choice preferences
(CHOICES) and how its flights are flown (FLYING, quest id -> function);
tools/story_runs/__init__.py says how to write one, with examples. Today's
seven: frost_held, frost_pulled, frost_too_late, red_rescued, red_snug,
tea_home, tea_out.

Every run is played at a fixed 1/60 s a frame, through the real scenes (the
menu's start_story, the story scene, the flight scene with its StoryDirector),
by the generic Player below: it reads every line, picks the run's choices,
takes a picture per beat, forces the clock out where the run says, crashes a
flight on purpose (the sim's own crash) where it says, answers a hint card
with R (or G for a flight it leaves; the abort's own auto-retry needs no key),
and hands each flight to its story's FLYING function.

Dialogue goes as fast as the keys allow, and the time a new player would
spend reading (the lint's estimate: game/content/story/paths.py) is counted
into the run's time as each line, menu, title or demo goes by, so the run time
is that of a real first run. The story clock holds while people talk (it runs
only in flight: StoryState.pass_time), so reading never spends it, and the
forced runs run it out in flight. A timed run fails above
tuning.RUN_TIME_MAX_S (5 minutes, the card's own 10 s included), and above
its own limit_s when it has one (tea_home: 4 minutes). Held keys (A, W) are
held through a pygame.key.get_pressed stand-in, as AGENTS.md section 7 shows.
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
for _path in (ROOT, ROOT / "tools"):             # the game, and the runs (tools/story_runs)
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import pygame  # noqa: E402

import story_runs  # noqa: E402
from game import app as app_module  # noqa: E402
from game.app import FIXED_DT, App, AppOptions  # noqa: E402
from game.content.story import paths, tuning  # noqa: E402
from game.scenes import story_flow  # noqa: E402
from game.scenes.story_director import AUTO_RETRY_REASONS  # noqa: E402
from game.ui import kit  # noqa: E402
from story_runs.spec import HELD, Held, key  # noqa: E402

FRAME_LIMIT = 60 * 60 * 9        # frames one run may take (9 minutes of play)
SHOT_AFTER = 45                  # frames into a beat before its picture
CARD_S = tuning.BEAT_BUDGET_S["frost_morning"]["card"]     # time a player spends on the card (else its story's)
COMMAND_S = {"title": tuning.READ_TITLE_S, "demo": tuning.READ_DEMO_S, "show": tuning.READ_SHOW_S}
CLOCK_OUT_AFTER_S = 4.0          # Run.clock_out: this far into the flight ...
CLOCK_OUT_LEFT_S = 2.0           # ... the clock is set to run out this much later
CRASH_AFTER_S = 1.0              # Run.crash: seconds after liftoff (after the start, from orbit) it crashes
TEA_REACT_S = 0.9                # the call-out pilot (follow_plates): seconds to react to a key on a call-out ...
TEA_LET_GO_S = 0.3               # ... and to let go of a held key (A, W) once its plate changes
TEA_KEYS = {"Space": pygame.K_SPACE, "X": pygame.K_x, "T": pygame.K_t, ".": pygame.K_PERIOD, "Z": pygame.K_z,
            "C": pygame.K_c, "M": pygame.K_m}            # a call-out's key cap -> the key pressed once
TEA_HELD = {"A  D": pygame.K_a, "W": pygame.K_w, "S": pygame.K_s}    # ... -> the key held while it shows
RUNS = story_runs.all_runs()     # run name -> (its story's StoryRuns, its spec.Run), in play order


class SmokeFailure(AssertionError):
    pass


def check(ok: bool, message: str) -> None:
    if not ok:
        raise SmokeFailure(message)


class Player:
    """Plays one run: reads, chooses, flies (the story's FLYING functions), and keeps the score."""

    def __init__(self, app: App, name: str, out: Path | None) -> None:
        self.app = app
        self.name = name
        self.runs, self.spec = RUNS[name]          # its story's StoryRuns, and its spec.Run
        self.story_id = self.runs.story
        self.prefs = story_runs.preferences(self.runs, self.spec)
        self.timed, self.ending = self.spec.timed, self.spec.ending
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

    def off_target(self, quest: str) -> bool:
        """Does this run land the flight away from its site on purpose (Run.off_target)?"""
        return quest in self.spec.off_target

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
        run_time = state.elapsed + tuning.BEAT_BUDGET_S.get(self.story_id, {}).get("card", CARD_S)
        key(pygame.K_RETURN)
        for _ in range(10):
            self.step()
        check(self.app.scene_name in ("menu", "stories"), f"{self.name}: the card did not go back to the menu")
        if self.timed:
            check(run_time <= tuning.RUN_TIME_MAX_S,
                  f"{self.name}: {run_time:.0f} s is over the {tuning.RUN_TIME_MAX_S:.0f} s run-time rule")
            limit = self.spec.limit_s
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
            pick = next((targets.index(t) for t in self.prefs if t in targets), 0)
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
        """A story flight: what every run does (the clock forced out, a hint card answered, a crash on
        purpose), then the story's own pilot for this quest (FLYING)."""
        f = self.flight
        spec = self.spec
        quest = d.quest.id
        t = self.beat_frames * FIXED_DT
        if d.attempts != f.get("attempt"):         # a retry: this attempt's notes start afresh
            if "attempt" in f:
                HELD.clear()
            f.clear()
            f["attempt"] = d.attempts
        if spec.clock_out in (quest, d.beat.id) and not f.get("forced") and t > CLOCK_OUT_AFTER_S:
            f["forced"] = True
            d.state.clock.left = min(d.state.clock.left, CLOCK_OUT_LEFT_S)     # the clock runs out soon
        if d.card_up and not f.get("card_shot"):
            f["card_shot"] = True
            self.shot(f"{quest}_hint")
        climb = getattr(d, "climb", None)
        handing = quest in spec.hand_over and climb is not None and climb.offered()
        leave = quest in spec.leave or handing
        if leave and d.card_up and not f.get("left"):
            f["left"] = True
            key(pygame.K_g)                        # "Go on without it", or "Let Hale fly it" (the crew fly it)
        elif not leave and d.card_up and d.fail_reason not in AUTO_RETRY_REASONS and not f.get("retried"):
            f["retried"] = True
            key(pygame.K_r)                        # strike a match: the same flight again
        if d.phase in ("leaving", "countdown") or d.phase == "failed":
            return
        if self.crash(scene, d, f, t):
            return
        fly = self.runs.flying.get(quest)
        if fly is not None:
            fly(self, scene, d, f, t)

    def crash(self, scene, d, f, t) -> bool:
        """Run.crash: crash this attempt on purpose, CRASH_AFTER_S after liftoff (after the start for a
        flight that starts in orbit), by the sim's own crash (what an impact calls). True when it did."""
        if d.attempts > self.spec.crash.get(d.quest.id, 0) or f.get("crashed"):
            return False
        world = scene.world
        if d.liftoff_time is not None:
            since = world.time - d.liftoff_time
        elif d.flight.start.kind == "orbit":
            since = t
        else:
            return False                           # the pilot lights the engine first
        if since < CRASH_AFTER_S:
            return False
        f["crashed"] = True
        world._crash("impact", max(world.vessel.speed(), 20.0))
        return True

    # ------------------------------------------------------------------ by the call-outs
    def wait(self, f: dict, name: str, seconds: float) -> bool:
        """True once `seconds` have passed since this was first asked (a pilot's pause)."""
        start = f.setdefault("_" + name, self.frames)
        return (self.frames - start) * FIXED_DT >= seconds

    def step_in_hand(self, d, f: dict, shot: bool = True) -> str | None:
        """The step in hand (its id), with a picture of its call-out the first time (`shot`)."""
        tr = d.tracker
        o = next((o for o in tr.flight.objectives if tr.is_active(o)), None) if tr is not None else None
        if o is None:
            return None
        if shot and self.wait(f, "seen_" + o.id, 0.5) and not f.get("shot_" + o.id):
            f["shot_" + o.id] = True
            self.shot(f"{d.quest.id}_{o.id}")
        return o.id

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
