"""After the flight: a moment of slow motion, then the report card.

`FlightReport` sits beside `EventReactions` in the flight scene. It feeds the
content layer's `FlightRecorder` every frame, and when a flight ends it asks
`game.content.report` what happened and shows the answer on `game.ui.ReportCard`.

    idle     flying, or standing on the pad; the recorder is running
    slowmo   a crash just happened: the world runs at config.SLOW_MO_SCALE for a
             little over a second (the puff of smoke blooms slowly), then the card
    wait     a landing just happened: the moment (and a waking world's title)
             gets some room before the card slides up
    card     the card is up

There is one more way a flight ends. A first-timer who simply holds the
throttle leaves the home world for good with dry tanks, and would otherwise
drift for minutes with nothing to do. After a few seconds of that the card
comes up by itself ("adrift"), with the same real hint and the same keys.
The same card comes for a player who cut the engine on the way out without
ever reaching orbit, and for a dry-tank lob whose top is more than a minute
away (`FlightReport._is_lost` has the exact rules).

Keys while the card is up (the "flight_card" actions, game/input/actions.py,
asked before the flight's own): R flies the same rocket again at once
(`card_again`) and B goes to the workshop (`card_workshop`); on the keyboard
both are the flight scene's ordinary keys too, so they also work during the
slow motion. After a landing the card is a celebration: Space or Enter
(`card_carry_on`) puts it away and the flight carries on; lifting off does the
same. The "adrift" card can be put away the same way, to keep watching the view.

Be Fast: this class also owns the flight's `GoalTracker` (game/content/goals.py),
which runs the clock from the liftoff off the pad, times every goal met, keeps
the personal bests in `session.records` and says so in a toast (the goal at
liftoff, the splits, "made it" and the next goal: game/scenes/flight_goals.py,
`self.words`). The card is told which goal it is about (`goal` in the report
dict). The scene reads the clock with `clock_face()` and the candle with
`candle`. Story mode shows its
countdown instead with `use_clock(clock, label)`: the goals stand down and the
face and the candle are the countdown's. The story director spends that clock
itself (it needs the moments `spend` returns).

Switch: `config.FLIGHT_REPORT`. With it off this class still keeps the
logbook (flight numbers, firsts) but never slows time or draws a card. The
clock has its own switch (`config.FLIGHT_CLOCK`) and runs either way.
Pacing numbers are in game/scenes/tuning.py.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from game import config
from game.content import FlightRecorder, build_report, strings
from game.content.goals import ClockFace, GoalResult, GoalTracker, countdown_face
from game.input import bindings as input_bindings
from game.input import device as input_device
from game.input import pad as input_pad
from game.input.defaults import KEYBOARD as _DEFAULT_KEYS
from game.scenes import hud_feed, key_text, tuning
from game.scenes.flight_goals import GoalToasts
from game.sim.events import SimEvent
from game.ui import ReportCard
from game.ui import style as ui_style

if TYPE_CHECKING:
    from game.scenes.flight import FlightScene

DISMISS_KEYS = _DEFAULT_KEYS["card_carry_on"]     # the default keys of `card_carry_on` (tests read them)
AIRBORNE_ALTITUDE = 2.0       # metres clear of the ground before a later landing counts as "a landing"


class FlightReport:
    """The recorder, the slow motion and the card for one flight scene."""

    def __init__(self, scene: "FlightScene") -> None:
        self.scene = scene
        self.enabled = bool(config.FLIGHT_REPORT)
        system = scene.system
        self.names = {b.id: b.name for b in system.bodies}
        self.recorder = FlightRecorder(home_id=system.home.id)
        self.goals = GoalTracker(system, records=scene.session.records, names=self.names)
        self.story_clock: object | None = None    # story mode's countdown (game/content/story/clock.Clock)
        self.story_label = ""
        size = scene.app.size if scene.app is not None else config.WINDOW_SIZE
        self.size = (int(size[0]), int(size[1]))
        self.cards = {
            "crash": ReportCard(self.size, labels=strings.REPORT_LABELS_CRASH),
            "landed": ReportCard(self.size, labels=strings.REPORT_LABELS_LANDED),
        }
        self.phase = "idle"
        self.report: dict | None = None       # the card being shown, or about to be
        self.flight_no = 0                    # 0 until this flight has been given a number
        self._timer = 0.0                     # real seconds in the current phase
        self._delay = 0.0
        self._prepared = False
        self._airborne = False                # has it been properly off the ground since the last card?
        self._open = False                    # is there a flight the logbook has not been told about?
        self._adrift = 0.0                    # real seconds spent leaving for good with nothing to burn
        self._adrift_told = False             # the adrift card has had its turn this flight
        self.words = GoalToasts(self)         # what the goals say in toasts (flight_goals.py)
        self.begin()

    # ------------------------------------------------------------------ flights
    def begin(self) -> None:
        """A rocket is standing ready (the scene opened, or R): close the old record, start a new one."""
        self.close()
        world = self.scene.world
        v = world.vessel
        world.time_scale = 1.0
        self.recorder.reset(parts=len(v.design.parts), has_legs=v.has_legs())
        self.goals.begin(self.scene.session.goal_id, asleep=self._asleep(),
                         armed=world.on_pad() and not v.destroyed and self.story_clock is None)
        self.phase = "idle"
        self.report = None
        self.flight_no = 0
        self._timer = 0.0
        self._prepared = False
        self._airborne = False
        self._open = False
        self._adrift = 0.0
        self._adrift_told = False
        self.words.begin()

    def close(self) -> None:
        """The flight is being abandoned: let the logbook keep what it achieved (no card)."""
        if self._open:
            self.scene.session.logbook.claim(self.recorder.summary(), self.names)
            self.scene.session.save_progress()
            self._open = False

    def _asleep(self) -> list[str]:
        """The worlds still asleep, which a "wake a world" goal can be."""
        discoveries = getattr(self.scene, "discoveries", None)
        return [b.id for b in self.scene.system.bodies if not b.is_star and b.landable
                and not (discoveries.is_awake(b.id) if discoveries is not None else b.visual.awaken >= 0.999)]

    def use_clock(self, clock: object | None, label: str = "") -> None:
        """Story mode: show this countdown (labelled "DAWN IN", say) instead of timing goals. The caller
        spends it. None hands back to the goals from the next `begin()` (the next rocket on the pad). A story
        lets through only toasts that answer keys: each newer one replaces the one up at once (`Hud.read_s`)."""
        self.story_clock, self.story_label = clock, label
        if clock is not None:
            self.goals.begin(armed=False)
        hud = getattr(self.scene, "hud", None)
        if hasattr(hud, "read_s"):
            hud.read_s = 0.0 if clock is not None else ui_style.TOAST_MIN_READ_S

    def clock_face(self) -> ClockFace:
        """What the clock decal shows this frame (empty when this flight is not timed)."""
        if self.story_clock is not None:
            return countdown_face(self.story_clock, self.story_label)
        return self.goals.face()

    @property
    def candle(self) -> float | None:
        """The candle left, 0..1, for the flame; None when this flight is not timed (the plain flame)."""
        return self.clock_face().candle if self.story_clock is not None else self.goals.candle

    def _timed(self, results: list[GoalResult]) -> None:
        """Goals were met: say so (flight_goals.GoalToasts.timed), and keep the bests."""
        if not results:
            return
        self.words.timed(results)
        self.scene.session.save_progress()

    def _number(self) -> int:
        """This flight's number, issued the first time it is needed."""
        if self.flight_no <= 0:
            self.flight_no = self.scene.session.logbook.begin_flight()
        return self.flight_no

    @property
    def showing(self) -> bool:
        """Is the card on screen?"""
        return self.phase == "card" and self.report is not None

    @property
    def busy(self) -> bool:
        """Is a report on screen or on its way (slow motion, or the pause after a landing)?"""
        return self.phase != "idle"

    # ------------------------------------------------------------------- events
    def handle(self, events: list[SimEvent]) -> None:
        """This frame's sim events, after the scene's other reactions have seen them."""
        for event in events:
            self.recorder.note(event)
            self._timed(self.goals.note(event))
            if event.kind == "liftoff":
                self._on_liftoff()
            elif event.kind == "crash":
                self._on_crash()
            elif event.kind == "landed":
                self._on_landed()

    def note_woke(self, body_id: str) -> None:
        """The hook says this landing woke a world (called by EventReactions.announce)."""
        self.recorder.note_woke(body_id)
        self._timed(self.goals.note_woke(body_id))

    def _on_liftoff(self) -> None:
        scene = self.scene
        session = scene.session
        if self.flight_no <= 0:
            self._number()
            session.flights += 1
            session.name.note_flight(scene.design.signature())
            session.save_design()             # the name tag (and "it has flown") lives with the design; a
                                              # borrowed --preset / --design rocket is not written (session.py)
            session.mark_opening_seen()
            session.save_progress()
        self._open = True
        self.words.liftoff()                  # the goal, said at the first liftoff while it has no best
        if self.phase in ("wait", "card") and (self.report is None or self.report.get("kind") == "landed"):
            self.dismiss()                    # the player chose to fly on

    def _make(self) -> dict:
        """Ask the content layer for the card, and let the logbook keep what the flight achieved."""
        session = self.scene.session
        summary = self.recorder.summary()
        firsts = session.logbook.claim(summary, self.names)
        self._open = False
        report = build_report(summary, name=self.scene.design.name, flight_no=self._number(), firsts=firsts,
                              body_name=self.names.get(summary.body_id, summary.body_id),
                              goal=self.goals.card_result(), splits=self.goals.splits(),
                              all_awake=not self._asleep())
        session.save_progress()
        return report

    def _on_crash(self) -> None:
        self.report = self._make()            # even with the card off, the logbook is kept
        if not self.enabled:
            self.report = None
            return
        self.phase = "slowmo"
        self._timer = 0.0
        self._prepared = False
        self.scene.world.time_scale = config.SLOW_MO_SCALE

    def _on_landed(self) -> None:
        if self.phase != "idle" or not self._airborne:
            return                            # a wiggle upright, or a card is already on its way
        summary = self.recorder.summary()
        real_flight = (summary.flight_time >= tuning.REPORT_MIN_FLIGHT_SECONDS
                       and (summary.max_height >= tuning.REPORT_MIN_HEIGHT or not summary.at_home))
        if not real_flight:
            return
        self._airborne = False
        if not self.enabled:
            self._make()
            return
        self.phase = "wait"
        self._timer = 0.0
        self._prepared = False
        self.report = None
        self._delay = tuning.REPORT_AWAKEN_DELAY if summary.body_id in self.recorder.woke else tuning.REPORT_LANDING_DELAY

    # ------------------------------------------------------------------- update
    def update(self, dt: float) -> None:
        """Once per frame, after the world has stepped. dt is real seconds."""
        scene = self.scene
        world = scene.world
        v = world.vessel
        self._timed(self.goals.update(world.time))
        self.words.update(dt)
        if not v.destroyed:
            sample = hud_feed.telemetry_sample(world)
            self.recorder.record(sample)
            if not sample.grounded and sample.altitude > AIRBORNE_ALTITUDE:
                self._airborne = True
                self._open = True
            if self.phase == "idle":
                self._watch_adrift(dt, sample.engine_ok)
                if self._adrift_told and not self.goals.ended:
                    self.goals.end(world.time)        # drifting away for good: the flight is over
        if self.phase == "idle":
            return
        self._timer += dt
        if self.phase == "slowmo":
            self._prepare()                   # bake the card while the slow motion hides the cost
            if self._timer >= tuning.REPORT_SLOWMO_SECONDS:
                world.time_scale = 1.0
                self._show()
        elif self.phase == "wait":
            if self.report is None and self._timer >= self._delay - 0.1:
                self.report = self._make()
            self._prepare()
            if self._timer >= self._delay and self.report is not None:
                self._show()

    def _watch_adrift(self, dt: float, engine_ok: bool) -> None:
        """Nothing left to do but drift: after a while, call the flight over (the "adrift" card)."""
        if self._adrift_told or not self.enabled:
            return
        self._adrift = self._adrift + dt if self._is_lost(engine_ok) else 0.0
        if self._adrift >= tuning.REPORT_ADRIFT_SECONDS:
            self._adrift_told = True
            self.recorder.mark_adrift(self.scene.world.time)
            self.report = self._make()
            self._prepare()
            self._show()

    def _is_lost(self, engine_ok: bool) -> bool:
        """Is the vessel drifting round (or away from) the home world, engine silent, with nothing to wait for?

        Leaving for good counts in two cases. With dry tanks and no stage left
        only an arrival is a plan (a path that enters a moon's pull and then
        hits it or stays): a fly-past, or a meeting after the home world has
        been left, is still drifting. With fuel left but the engine cut on a
        flight that never reached orbit, any meeting with a moon on the way out
        is a plan, because there is something to brake with.

        The third case is not an escape at all: a dry-tank lob so high that its
        top is still more than tuning.REPORT_ADRIFT_LOB_SECONDS away.
        """
        world = self.scene.world
        v = world.vessel
        if v.thrust_now > 0.0 or v.body is not world.system.home:
            return False
        dry = not engine_ok and v.stages_left == 0
        situation = world.situation()
        if situation == "escaping":
            gave_up = v.input_throttle <= 0.0 and not self.recorder.orbits
            if not (dry or gave_up):
                return False
            patches = world.predict()
            if not patches or patches[0].end != "encounter":
                return True
            if not dry:
                return False
            return not (len(patches) > 1 and patches[1].end in ("impact", "closed"))
        if situation == "suborbital" and dry and v.vertical_speed() > 0.0:
            patches = world.predict()
            first = patches[0] if patches else None
            if first is None or first.time_to_ap is None:
                return False
            return first.start_time + first.time_to_ap - world.time > tuning.REPORT_ADRIFT_LOB_SECONDS
        return False

    def _card(self) -> ReportCard:
        """The card object for the report in hand (an "adrift" report uses the crash card's headings)."""
        kind = self.report.get("kind") if self.report is not None else "crash"
        return self.cards.get(kind, self.cards["crash"])

    def _prepare(self) -> None:
        if not self._prepared and self.report is not None:
            self._card().prepare(self._shown(), self.size)     # as it will be drawn (the device's keys and words)
            self._prepared = True

    def _show(self) -> None:
        self.phase = "card"
        self._timer = 0.0
        self.scene.hud.clear_toasts()
        self.scene.audio.play("toast", 0.6)
        input_pad.latch(self.scene.app)       # a button held as the card opens does not press it

    def dismiss(self) -> None:
        """Put the card away (or cancel one that was on its way) and carry on."""
        if self.phase == "card":
            input_pad.latch(self.scene.app)   # ... nor, held as it closes, the flight's
        self.phase = "idle"
        self.report = None
        self._prepared = False
        self.scene.world.time_scale = 1.0

    # -------------------------------------------------------------------- input
    def _bindings(self) -> input_bindings.Bindings:
        return input_bindings.of(getattr(self.scene, "app", None))

    def handle_event(self, event: pygame.event.Event) -> bool:
        """An event while the card may be up. Returns True if the card used it up (the flight must not see it)."""
        action = self._bindings().pressed(event, "flight_card")
        if action is not None and self.act(action):
            return True
        if self._bindings().pressed(event, "flight") is not None:
            self._answer()                    # the flight answers this press: its toast comes up at once
        return False

    def _answer(self) -> None:
        """The player pressed something: what is said now answers it and comes up at once (Hud.answering)."""
        getattr(getattr(self.scene, "hud", None), "answering", lambda: None)()

    def key_down(self, key: int) -> bool:
        """A key press. Returns True if the card used it up (the flight controls must not see it)."""
        action = self._bindings().key_action(key, "flight_card")
        return self.act(action) if action is not None else False

    def act(self, action: str) -> bool:
        """One "flight_card" action. Returns True if the card used it up."""
        if not self.showing or self.report is None:
            return False
        if action == "card_again":
            self.scene.restart()              # what R does in flight too: the same rocket, back on the pad
            return True
        if action == "card_workshop":
            self.scene.to_workshop()
            return True
        if self.report.get("kind") == "crash":
            return False                      # nothing to carry on with after a crash
        if action == "card_carry_on":
            if self._timer >= tuning.REPORT_KEY_GRACE:
                self.dismiss()
                self.scene.audio.play("click")
            return True                       # never let Space stage the lander from under a card
        return False

    def on_escape(self) -> bool:
        """Esc backs out of a card instead of quitting the game. Returns True if it was used up.

        A celebration (or the "adrift" card) is simply put away; after a crash
        there is nothing to go back to but the workshop.
        """
        if not self.showing or self.report is None:
            self._answer()                    # the App says "Esc again for the menu": it comes up at once
            return False
        if self.report.get("kind") == "crash":
            self.scene.to_workshop()
        else:
            self.dismiss()
        return True

    # --------------------------------------------------------------------- draw
    def draw(self, ui: pygame.Surface) -> None:
        """Draw the card over the HUD, if it is up, with the keys (or pad buttons) of the device in use."""
        if self.showing and self.report is not None:
            shown = self._shown()
            card = self._card()
            card.prepare(shown, self.size)    # baked once per device: the card caches by its content
            card.draw(ui, shown, self._timer)

    def _shown(self) -> dict:
        """The report in hand with its key caps swapped for the device in use (content/report.py builds it
        with the keyboard's: strings.REPORT_HINTS_*), and its key words said for it (the recommendation and
        the goal's hint: "Space lets go of a dry stage", key_text.py)."""
        report, app = self.report, self.scene.app
        shown = dict(report)
        hints = report.get("hints")
        if hints:
            now = input_device.swap_caps(app, [tuple(h) for h in hints], "flight_card")
            if now != [tuple(h) for h in hints]:
                shown["hints"] = now
        for key in ("cause", "recommendation"):
            if isinstance(report.get(key), str):
                shown[key] = key_text.fill(app, report[key])
        goal = report.get("goal")
        if isinstance(goal, dict) and isinstance(goal.get("hint"), str):
            shown["goal"] = {**goal, "hint": key_text.fill(app, goal["hint"])}
        return shown if shown != report else report
