"""Story mode's talking scenes: a script knot played over a backdrop, against the story's clock.

    app.switch("story", story="frost_morning")             a fresh run (resume=True carries on the saved one)
    app.switch("story", state=state, progress=progress)    carry on a run at its current beat

A run (game/content/story: flow.py, state.py) is a list of beats. This scene
plays the scene beats one after another and the story card; a flight beat goes
to the story director (game/scenes/story_flow.py: StoryFlow.go, FLIGHT_SCENE),
which switches back here with the same state and progress when it is over.

On screen: the backdrop (story_stage.py), the chapter decal top left, the
clock decal top right (held here: the story clock runs only in flight, so a
scene shows the time left and counts its real seconds into the run's time
alone, StoryState.pass_time; put away once an ending plays), the evidence
board when something is on the table (`@demo off` puts it away), and the
dialogue strip (game/ui/dialogue.py). When a scene whose beat has an
`out_knot` (Frost Morning's meeting) finds the clock already out, its next
menu goes there instead. A script's `@spend 30` takes the seconds off the clock
at once (the runner applies it: story time, not reading time); the clock decal
shows the new time and a note at the top says what went ("STORM IN -00:30",
text.CLOCK_SPENT). If it runs the clock out, the scene still plays its knot
(`@if clock_out -> knot` can turn it) and the flow then takes the beat's on_out.

Keys: Space or Enter (or a click) shows the whole line, then goes on; 1-9 (or
a click) pick a choice, and so do Up / Down then Space or Enter (the arrows
light a choice, `_key_hover`; Space picks a lit choice only when an arrow lit
it, never one the mouse is merely resting on, and moving the mouse puts the
arrows' light out); Esc saves the run as this scene began (it resumes
from the scene's start, so no @spend or @set in it counts twice) and goes to
the menu. On the card (no BEST for a lost ending, Story.lost_endings), Enter
goes to the menu and R plays the story again. They are the "story" and
"story_end" actions of game/input, looked up in the run's bindings (`act`).
On a pad the D-pad moves the highlighted choice (`hover`, which the mouse
moves too) and the south button picks it; the choices then show no digits,
only that button on the highlighted one. Every cap drawn is the device's
(game/input/device.py). A note from the App (a pad plugged in) shows for a
moment at the top (`notify`). A line's key words, `{key:ACTION}`, are said
for the device in use as the line starts typing ("Cross lights the engine"),
and a menu's choices and caption as it opens (game/scenes/key_text.py).

ScenePlayer is the scene's logic without drawing (tested headless).
"""
from __future__ import annotations

from typing import Any

import pygame

from game import config
from game.audio import AudioState, murmur
from game.content.story import flow, stories
from game.content.story import text as story_text
from game.content.story.cast import MOOD_FLAME
from game.content.story.clock import format_seconds
from game.content.story.records import StoryProgress
from game.content.story.runner import DEMO_OFF, End, MenuBeat, Runner
from game.content.story.script import Line, load
from game.content.story.state import StoryState
from game.input import bindings as input_bindings
from game.input import device as input_device
from game.input import pad as input_pad
from game.scenes import key_text
from game.scenes.base import BaseScene
from game.scenes.story_stage import DEFAULT_BACKDROP, Backdrop, draw_boarding
from game.ui import dialogue, evidence, kit

FLIGHT_SCENE = "story_flight"     # the story director's flight scene: app.switch(FLIGHT_SCENE, state=, progress=)
MENU_SCENE = "menu"
MENU_PAGE = "stories"              # Esc and the card go back to the story picker
CHOICE_ACTION = "choice_"          # choice_1 .. choice_9: the number keys pick a choice (game/input/actions.py)

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
TYPE_CPS = 45.0                   # characters a second a line types out at, for a voice of REF_SYLLABLES ...
REF_SYLLABLES = 10.0              # ... a slower voice types slower, a quicker one faster, within PACE_RANGE
PACE_RANGE = (0.8, 1.25)
BOARD_TOP_GAP = 6                 # the evidence board sits this far under the clock decal
NOTE_S = 3.0                      # a note from the App shows this long, top centre
NOTE_PAD = 4                      # ... inside its paper plate


class ScenePlayer:
    """Plays one scene knot: steps the Runner and keeps what the screen should show.

    `serial` goes up whenever the line, the menu or the end changes, so the
    scene knows to start typing again."""

    def __init__(self, story, state, script, knot: str) -> None:
        self.story = story
        self.runner = Runner(script, state, knot)
        self.line: Line | None = None
        self.last_line: Line | None = None
        self.menu: MenuBeat | None = None
        self.done = False
        self.wait = 0.0
        self.title: str | None = None
        self.title_age = 0.0
        self.backdrop: tuple[str, str] | None = None
        self.shown: str | None = None
        self.demo: str | None = None
        self.demo_age = 0.0
        self.board = False
        self.handled: list[str] = []        # every game command seen, by verb (tests and tools read it)
        self.commands: list = []            # ... and the commands themselves, in the same order
        self.spent: list[float] = []        # seconds each @spend took off the clock (the runner took them)
        self.serial = 0

    def next(self) -> None:
        """On to the next line or menu, handling the commands between; stops early for a @wait."""
        if self.line is not None:
            self.last_line = self.line
        self.line = self.menu = None
        self.serial += 1
        while True:
            beat = self.runner.step()
            if isinstance(beat, Line):
                self.line = beat
                return
            if isinstance(beat, MenuBeat):
                self.menu = beat
                return
            if isinstance(beat, End):
                self.done = True
                return
            self._command(beat)
            if self.wait > 0.0:
                return

    def choose(self, i: int) -> bool:
        """Pick the i-th shown choice (0-based). False if there is no such choice."""
        if self.menu is None or not 0 <= i < len(self.menu.choices):
            return False
        self.runner.choose(self.menu.choices[i].index)
        self.next()
        return True

    def cut_to(self, knot: str) -> None:
        """Drop the menu (or line) on screen and go on from `knot` (the clock ran out: Beat.out_knot)."""
        self.runner.goto(knot)
        self.menu = None
        self.wait = 0.0
        self.next()

    def skip_wait(self) -> None:
        if self.wait > 0.0:
            self.wait = 0.0
            self.next()

    def update(self, dt: float) -> None:
        self.title_age += dt
        self.demo_age += dt
        if self.wait > 0.0:
            self.wait -= dt
            if self.wait <= 0.0:
                self.skip_wait()

    def _command(self, cmd) -> None:
        verb, args = cmd.verb, cmd.args
        self.handled.append(verb)
        self.commands.append(cmd)
        if verb == "backdrop":
            self.backdrop = (args[0], args[1])
        elif verb == "title":
            self.title, self.title_age = cmd.text, 0.0
        elif verb == "wait":
            self.wait = float(args[0])
        elif verb == "show":
            self.shown, self.demo, self.board = args[0], None, True
        elif verb == "demo" and args[0] == DEMO_OFF:     # put the board away, diagram and all
            self.demo, self.shown, self.board = None, None, False
        elif verb == "demo":
            self.demo, self.demo_age = args[0], 0.0
            item = self.story.demo_shows.get(args[0])
            if item is not None:                     # the meltwater cup shows the stiff seal
                self.shown, self.board = item, True
            elif args[0] in evidence.DEMO_PANELS:
                self.board = True
        elif verb == "evidence":
            self.board = True
        elif verb == "spend":
            self.spent.append(float(args[0]))
        # quest, ending and spend were applied to the state by the runner; the card shows the ending


# ==========================================================================
# Moving between beats
# ==========================================================================
def save(app, state, progress: StoryProgress) -> None:
    """Keep the run in the session's story save (in memory for --frames and --hidden runs)."""
    if not state.finished:
        progress.current = state
    keep = getattr(app.session, "save_story", None)
    if keep is not None:
        keep(progress)
    else:
        app.session.stories = progress.to_dict()
        app.session.save_progress()


def _runs():
    """The story director's run keeper (game/scenes/story_flow.py), or None without it."""
    try:
        from game.scenes import story_flow
    except ImportError:
        return None
    return story_flow


class StoryScene(BaseScene):
    """Dialogue over a backdrop for the scene beats of a story run, and the story card."""

    name = "story"

    def enter(self, app: Any, story: str | None = None, state=None, progress: StoryProgress | None = None,
              resume: bool = False, beat: str | None = None, **_unused: Any) -> None:
        """
        story     a stories.STORY_ORDER id for a new run (default: --story, else the first story)
        state     a StoryState to carry on (from the story director or the menu)
        progress  the StoryProgress it belongs to (default: read from the session)
        resume    with `story`: carry on the saved run of that story if there is one
        beat      with `story`: start the new run at this beat (tools and checks)
        """
        super().enter(app)
        self.audio = app.audio
        self.session = app.session
        self.progress = progress or StoryProgress.from_dict(self.session.stories)
        if state is None:
            sid = story or getattr(app.options, "story", None) or stories.STORY_ORDER[0]
            cur = self.progress.current
            state = cur if resume and cur is not None and cur.story == sid else flow.start(sid)
            if beat is not None and state is not cur:
                state.beat = flow.story_of(state).beat(beat).id
        self.state = state
        self.story = flow.story_of(state)
        self.script = load(self.story.script_path)
        self.backdrop = Backdrop(app.renderer, app.size)
        self.backdrop.follow(lambda: self.state.clock, app.audio)   # a volcano on the stage follows the clock
        self.lay = dialogue.Layout.for_canvas(*kit.logical_size(app.size))
        self.cast_order = list(self.story.cast)
        self.hover: int | None = None
        self._key_hover = False                         # the hover was lit by Up / Down: Space or Enter picks it
        self.choice_rects: list[pygame.Rect] = []
        self.handoff = False
        self._cut_beat: str | None = None              # the beat whose clock-out jump has been made
        self._spent_seen = 0                           # the scene's @spends already noted at the top
        self.card: dialogue.Card | None = None
        self.player: ScenePlayer | None = None
        self._entry: dict | None = None                 # the run as the scene beat began (StoryState.to_dict)
        self._note, self._note_age = "", 0.0
        # the words on screen, their key words said for the device in use as each line starts (key_text.py)
        self.line_text, self.caption_text = "", ""
        self.choice_texts: list[str] = []
        self._worded: Line | None = None                # the line whose words line_text holds
        self._begin(flow.current(state))
        if self.backdrop.world is None:                 # a beat that sets none (or a flight about to start)
            self.backdrop.set(self.story.id, *DEFAULT_BACKDROP.get(self.story.id, ("pad", "night")))

    def exit(self) -> None:
        self.backdrop.release()
        self.app.renderer.exposure = float(config.POST_EXPOSURE)

    def notify(self, text: str, kind: str = "info") -> None:
        """A message from the App (a pad plugged in, a screenshot saved), shown for a moment at the top."""
        self._note, self._note_age = key_text.fill(self.app, str(text)), 0.0

    # ------------------------------------------------------------- beats
    def _begin(self, beat) -> None:
        self.player = None
        self._entry = None
        if beat.kind == "flight":
            self.handoff = True                         # switched in update: never from inside enter()
            return
        if beat.kind == "card":
            ending = self.state.ending or ""
            before = self.progress.record(self.story.id).best_by_ending.get(ending)
            self.progress.finish(self.state)
            self.progress.current = None
            save(self.app, self.state, self.progress)
            rec = self.progress.record(self.story.id)
            best = rec.best_by_ending.get(ending, rec.best)     # the best time to this ending
            # NEW BEST is a celebration: only for the story's best ending, never for the second-best one
            top = bool(self.story.endings) and ending == self.story.endings[0]
            new_best = top and (before is None or self.state.elapsed < before)
            shown = format_seconds(best) if best is not None else "--:--"
            if ending in self.story.lost_endings:       # a crew lost has no best time to it: no BEST on the card
                shown, new_best = "", False
            self.card = dialogue.Card(self.story.title, story_text.ENDING_TITLES.get(ending, ""),
                                      story_text.ENDING_LINES.get(ending, ""), format_seconds(self.state.elapsed),
                                      shown, new_best)
            input_pad.latch(self.app)                   # a button held as the card opens does not press it
            return
        self._entry = self.state.to_dict()              # the run as this scene began: what Esc saves (on_escape)
        self.player = ScenePlayer(self.story, self.state, self.script, beat.knot)
        self._spent_seen = 0
        self._next()

    def _next(self) -> None:
        p = self.player
        p.next()
        self._sync()

    def _sync(self) -> None:
        """React to what the player now holds: a new backdrop, a new line to type, or the end."""
        p = self.player
        while self._spent_seen < len(p.spent):           # an @spend: say what went, at the top, for a moment
            label = self.story.clock_out_label if self.state.clock.out else self.story.clock_label
            spent = format_seconds(p.spent[self._spent_seen], round_up=True)
            self.notify(getattr(story_text, "CLOCK_SPENT", "{label} -{time}").format(label=label, time=spent))
            self._spent_seen += 1
        if p.backdrop is not None:
            self.backdrop.set(self.story.id, *p.backdrop)
        self._seen = p.serial
        self.type = self.voice = None
        if p.line is not None:                          # its key words are picked now, so it never changes length
            self.line_text, self._worded = key_text.fill(self.app, p.line.text), p.line
        if p.menu is not None:
            last = p.last_line
            self.caption_text = self.line_text if last is not None and last is self._worded else \
                key_text.fill(self.app, last.text) if last is not None else ""
            self.choice_texts = [key_text.fill(self.app, c.text) for c in p.menu.choices]
        if p.line is not None:
            member = self.story.cast.get(p.line.speaker)
            narrator = member is None or member.portrait is None
            self.rows = self.lay.wrap(self.line_text, narrator)
            joined = " ".join(self.rows)
            mood = MOOD_FLAME.get(p.line.mood or "calm", MOOD_FLAME["calm"])
            pace = min(max(member.voice.syllables_per_s / REF_SYLLABLES, PACE_RANGE[0]), PACE_RANGE[1]) if member \
                else 1.0
            cps = TYPE_CPS * pace * mood.pace
            self.type = dialogue.Typewriter(len(joined), cps)
            if member is not None:
                self.voice = murmur.Murmur(member.voice, joined, cps, mood, key=p.line.line_id,
                                           enabled=bool(getattr(self.audio, "enabled", False)))
        elif p.done:
            nxt = flow.advance(self.state, "done")
            save(self.app, self.state, self.progress)
            if nxt is None:
                self._to_menu() or self.app.quit()
            else:
                self._begin(nxt)

    def _to_menu(self) -> bool:
        """To the menu's story picker (the run stays saved at its beat). False when there is no menu."""
        app = self.app
        if getattr(getattr(app.session, "story", None), "state", None) is self.state:
            app.session.story = None                    # the director's run is put down too
        if not app.has_scene(MENU_SCENE):
            return False
        app.switch(MENU_SCENE, page=MENU_PAGE)
        return True

    def on_escape(self) -> bool:
        """Esc: keep the run and go to the menu (with no menu scene, the App's own Esc applies). A scene
        resumes from its beginning, so what is kept is the run as the scene began (its @spend, @set and
        evidence not yet applied), with the time it has run since; then nothing in it happens twice."""
        if self.card is None:
            kept = self.state
            if self._entry is not None:
                kept = StoryState.from_dict(self._entry)
                kept.elapsed = max(kept.elapsed, self.state.elapsed)
            save(self.app, kept, self.progress)
        return self._to_menu()

    # ------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            self.hover = self._choice_at(event.pos)
            self._key_hover = False                     # the mouse has the highlight now: Space will not pick it
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self._choice_at(event.pos)
            if i is not None:
                self._choose(i)
            elif self.card is None:
                self.act("story_next")
        else:
            # the end card's actions ("story_end") while it is up, the scene's ("story") otherwise
            action = input_bindings.of(self.app).pressed(event, "story" if self.card is None else "story_end")
            if action is not None:
                self.act(action)

    def _on_pad(self) -> bool:
        return input_device.of(self.app) != input_device.KEYBOARD

    def _highlight(self) -> int | None:
        """The highlighted choice: the hover (the mouse's or the D-pad's); on a pad the first by default."""
        if self.hover is not None:
            return self.hover
        return 0 if self._on_pad() and self.player is not None and self.player.menu is not None else None

    def _step_hover(self, step: int) -> None:
        """The D-pad, or Up / Down: the highlighted choice up or down (round the ends). With none lit yet
        (the keyboard), Down lights the first choice and Up the last."""
        p = self.player
        if p is None or p.menu is None or not p.menu.choices:
            return
        n = len(p.menu.choices)
        now = self._highlight()
        self.hover = (0 if step > 0 else n - 1) if now is None else (now + step) % n
        self._key_hover = not self._on_pad()            # lit by a key: Space or Enter picks it now
        self.audio.play("click", 0.5)

    def _choice_at(self, pos) -> int | None:
        k = kit.k_for(self.app.size)
        lx, ly = kit.to_logical(pos[0], k), kit.to_logical(pos[1], k)
        for i, r in enumerate(self.choice_rects):
            if r.collidepoint(lx, ly):
                return i
        return None

    def _choose(self, i: int) -> None:
        if self.player is not None and self.player.choose(i):
            self.audio.play("click")
            self.hover = None
            self._key_hover = False
            self._sync()

    def act(self, action: str) -> None:
        """One "story" action (the next line, a choice), or a "story_end" one while the end card is up."""
        if self.card is not None:
            if action == "story_end_menu":
                self._to_menu() or self.app.quit()
            elif action == "story_end_again":             # the same story again, from its first beat
                runs = _runs()
                if runs is not None and self.app.has_scene("flight"):
                    runs.start_story(self.app, self.story.id, resume=False)
                else:
                    self.app.switch("story", story=self.story.id, progress=self.progress)
            return
        p = self.player
        if p is None:
            return
        if action in ("choice_up", "choice_down"):            # the D-pad (before choice_1 .. choice_9)
            self._step_hover(-1 if action == "choice_up" else 1)
        elif action.startswith(CHOICE_ACTION):
            self._choose(int(action[len(CHOICE_ACTION):]) - 1)
        elif action == "story_next":
            if p.menu is not None and self._on_pad():
                self._choose(self._highlight() or 0)    # on a pad the south button picks the highlighted choice
            elif p.menu is not None and self._key_hover and self.hover is not None:
                self._choose(self.hover)                # the choice Up / Down lit (never one the mouse rests on)
            elif p.wait > 0.0:
                p.skip_wait()
                self._sync()
            elif self.type is not None and not self.type.done:
                self.type.finish()
                if self.voice is not None:
                    self.voice.finish()
            elif p.line is not None:
                self._next()

    # ------------------------------------------------------------ update
    def update(self, dt: float) -> None:
        self.session.clock += dt
        if self.handoff:
            self.handoff = False
            beat = flow.current(self.state)
            runs = _runs()
            if runs is not None and (self.app.has_scene(FLIGHT_SCENE) or self.app.has_scene("flight")):
                runs.run_for(self.app, self.state, self.progress).go()     # the director's flight scene
                return
            if self.app.has_scene(FLIGHT_SCENE):
                self.app.switch(FLIGHT_SCENE, state=self.state, progress=self.progress)
                return
            # no story director yet: pass the flight over so a run can still be walked end to end
            print(f"story: no {FLIGHT_SCENE!r} scene; the {beat.id!r} flight is passed over")
            self._begin(flow.advance(self.state, "skipped" if beat.skippable else "done"))
            save(self.app, self.state, self.progress)
            return
        p = self.player
        if p is not None:
            self.state.pass_time(dt)                    # the run's time; the clock holds while people talk
            p.update(dt)
            if p.serial != self._seen:
                self._sync()
            self._clock_out_cut()
            if self.type is not None:
                shown = self.type.update(dt)
                if self.voice is not None:
                    for chirp in self.voice.due(shown):
                        self.audio.play_murmur(self.voice.samples(chirp), 1.0, murmur.SAMPLE_RATE)
        self._note_age += dt
        self.backdrop.update(dt)
        self.audio.update(dt, AudioState())

    def _clock_out_cut(self) -> None:
        """The clock is out in a scene that has somewhere to go when it is (Beat.out_knot): at its next
        menu the scene goes on from there (the kettle boils and Sconce decides with what has been shown).
        Once per scene. A scene no longer spends the clock, so only a clock that ran out before the scene
        began (in a flight, or in a save) makes the jump."""
        p = self.player
        beat = flow.current(self.state)
        if p is None or p.menu is None or beat.out_knot is None or not self.state.clock.out \
                or self._cut_beat == beat.id or beat.out_knot not in self.script.knots:
            return
        self._cut_beat = beat.id
        p.cut_to(beat.out_knot)
        self.hover = None
        self._key_hover = False
        self._sync()

    def _shows_clock(self) -> bool:
        """The clock decal belongs to the race: not in an ending, nor after one (the credits)."""
        return flow.current(self.state).ending is None and self.state.ending is None

    # -------------------------------------------------------------- draw
    def draw(self, renderer, ui: pygame.Surface) -> None:
        self.backdrop.draw(renderer, self.session.clock)
        pen = kit.Pen(ui)
        if self.card is not None:
            keys = input_device.swap_caps(self.app, dialogue.card_keys(), "story_end")
            dialogue.draw_card(pen, self.card, keys)
        elif self.player is not None:
            self._draw_scene(pen)
        self._draw_note(pen)
        renderer.end_frame(ui)

    def _draw_note(self, pen: kit.Pen) -> None:
        """The App's note (notify), on a paper plate at the top centre, for NOTE_S seconds."""
        if not self._note or self._note_age >= NOTE_S:
            return
        w = kit.text_width(self._note) - 1 + 2 * NOTE_PAD + 2
        h = kit.CAP + 2 * NOTE_PAD + 2
        x = (pen.w - w) // 2
        pen.decal(x, dialogue.EDGE, w, h, kit.role("paper"), kit.role("ink"))
        pen.text(x + 1 + NOTE_PAD, dialogue.EDGE + 1 + NOTE_PAD, self._note, kit.role("ink"))

    def _speaker(self, key: str) -> dialogue.Speaker | None:
        m = self.story.cast.get(key)
        if m is None or m.portrait is None:
            return None
        return dialogue.Speaker(m, f"{self.cast_order.index(key) + 1:02d}", m.name, m.role)

    def _draw_scene(self, pen: kit.Pen) -> None:
        p, lay, t = self.player, self.lay, self.session.clock
        dialogue.draw_chapter(pen, self.story.title, p.title)
        clock = self.state.clock
        label = self.story.clock_out_label if clock.out else self.story.clock_label
        if self._shows_clock():
            cr = dialogue.draw_clock(pen, label, clock.readout(), clock.state)
        else:                                           # the board hangs from where the clock would be
            cr = pygame.Rect(pen.w - dialogue.EDGE, dialogue.EDGE, 0, kit.CAP)
        board = None
        if p.board:
            held = [e for e in self.story.evidence if e in self.state.evidence]
            diagram = "demo" if p.demo in evidence.DEMO_PANELS else \
                "chart" if p.shown in evidence.CHARTS else None
            board = evidence.board_rect(pen.w, pen.h, cr.bottom + BOARD_TOP_GAP, lay.strip_top - BOARD_TOP_GAP,
                                        len(held), diagram)
            evidence.draw_board(pen, board, tuple(self.story.evidence), held, p.shown, p.demo, p.demo_age)
        if p.demo == "boarding":
            draw_boarding(pen, self.backdrop, self.story.cast, p.demo_age)
        dialogue.draw_strip(pen, lay)
        self.choice_rects = []
        if p.menu is not None:
            you = self._speaker("YOU")
            if you is not None:
                dialogue.draw_speaker(pen, lay, you, MOOD_FLAME["calm"], t, 0.0, name_row=False)
            last = p.last_line
            if last is not None:
                right = board.x - BOARD_TOP_GAP if board is not None else lay.text_right
                sp = self.story.cast.get(last.speaker)
                dialogue.draw_caption(pen, lay, sp.name if sp is not None else "",
                                      dialogue.caption_rows(lay, self.caption_text, right), right)
            pick = input_device.cap(self.app, "story_next") if self._on_pad() else None
            texts = self.choice_texts if len(self.choice_texts) == len(p.menu.choices) else \
                [key_text.fill(self.app, c.text) for c in p.menu.choices]
            self.choice_rects = dialogue.draw_choices(pen, lay, texts, self._highlight(), pick or None)
        elif p.line is not None and self.type is not None:
            sp = self._speaker(p.line.speaker)
            mood = MOOD_FLAME.get(p.line.mood or "calm", MOOD_FLAME["calm"])
            if sp is not None:
                dialogue.draw_speaker(pen, lay, sp, mood, t, 0.0 if self.type.done else 1.0)
            x = dialogue.text_x(lay, sp is None)
            top = None if sp is not None else lay.strip_top + dialogue.PAD_TOP
            dialogue.draw_text(pen, lay, self.rows, self.type.shown, x, top)
            if self.type.done:
                dialogue.draw_next_hint(pen, lay, t, input_device.swap_key(self.app, dialogue.label("next_key"),
                                                                           "story"))
        dialogue.draw_title_stamp(pen, p.title, p.title_age)
