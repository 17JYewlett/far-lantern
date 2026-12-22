"""What outlives a scene: the rocket on the workbench, its name, the logbook.

The App creates one `Session` and every scene reads `app.session`. Without it,
switching between the workshop and a flight would forget the design, restart
the flight numbers and send every woken world back to sleep.

    session.design          the rocket being worked on (a RocketDesign; its .name is kept in step)
    session.name            its NameTag ("Patient Kettle", Mk II)
    session.logbook         flights flown, firsts achieved, the height record
    session.awake           which worlds are awake (Discoveries.to_dict())
    session.records         Be Fast: the personal best for each free-flight goal (game/content/logbook.Records)
    session.stories         story mode across runs: endings reached, best times, the run in progress. Kept as
                            the plain document `StoryProgress.to_dict()` gives (game/content/story/records.py):
                            read it with StoryProgress.from_dict(session.stories), write it back, save_progress()
    session.goal_id         the free-flight goal the player chose to be timed against ("" = the first
                            not yet done, game/content/goals.default_goal)
    session.clock           real seconds since the game started: drives cloud drift, so the sky
                            does not jump when the scene changes
    session.flights         flights begun since the game started (the key hints go after the first
                            few, tuning.HINT_FLIGHTS)
    session.mirror          the workshop's MIRROR switch, kept between visits (not saved)
    session.music_on        the lid's Music row (game/music.py)
    session.title_shown     the big title has had its moment this run
    session.seen_opening    the player has launched at least once, ever: later boots open the workshop
    session.borrowed        the rocket on the workbench was handed over by `--preset` or `--design`, not
                            chosen by the player: `save_design()` writes nothing until an edit, a new
                            name or LAUNCH makes it theirs (so their saved rocket is not replaced)
    session.bindings        which keys and pad buttons do what (game/input/bindings.Bindings; the scenes
                            find it with `bindings.of(app)`), read from saves/controls.json; the
                            Controls page changes it and writes it back with save_controls()

Three small JSON files hold the part that survives quitting (see game/saves.py):

    last_design.json    {"design": RocketDesign.to_dict(), "name": NameTag.to_dict()}
    progress.json       {"seen_opening": bool, "music": bool, "logbook": {...}, "awake": {...},
                         "records": Records.to_dict(), "goal": str, "stories": StoryProgress.to_dict()}
    controls.json       Bindings.to_dict(): {"version": 1, "keyboard": {...}, "playstation": {...},
                         "xbox": {...}, "pictures": "auto"}, only the rows changed from the defaults.
                         Read leniently: an unknown action or a bad input is dropped, its default kept

Screenshot runs, tests and `--fresh` use an in-memory store, so they always
start as a first-time player and never touch a real save.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from game import config, saves
from game.content import Logbook, NameTag
from game.content.logbook import Records, current_goal
from game.content.names import random_base
from game.saves import SaveStore
from game.sim import RocketDesign, starter_designs

if TYPE_CHECKING:
    from game.input.bindings import Bindings

DEFAULT_STARTER = "Starter"
CONTROLS = getattr(saves, "CONTROLS", "controls")       # saves/controls.json: the Controls page's changes


def _default_bindings() -> "Bindings":
    """The default controls. Imported here, not at the top: game/input needs pygame, and this module
    imports without it (tests/test_content_session.py)."""
    from game.input.bindings import Bindings
    return Bindings()


def _saved_bindings(data: dict) -> "Bindings":
    """The controls a save holds, read leniently (Bindings.from_dict); the defaults if it cannot be read.
    game/input is imported only when there is a save to read, for the reason above."""
    from game.input.bindings import Bindings
    try:
        return Bindings.from_dict(data)
    except Exception:  # noqa: BLE001 - a save of the wrong shape must never stop the game
        return Bindings()


@dataclass
class Session:
    """State shared by the scenes for one run of the game."""

    store: SaveStore = field(default_factory=lambda: SaveStore(None))
    rng: random.Random = field(default_factory=random.Random)
    name: NameTag = field(default_factory=NameTag)
    logbook: Logbook = field(default_factory=Logbook)
    design: RocketDesign | None = None
    awake: dict = field(default_factory=dict)
    clock: float = 0.0
    flights: int = 0
    title_shown: bool = False
    seen_opening: bool = False
    mirror: bool = True             # the workshop's MIRROR switch: kept between visits, not saved
    music_on: bool = True           # the lid's Music row (game/music.py); saved in progress.json
    borrowed: bool = False          # the workbench rocket came from --preset / --design and is not the player's yet
    records: Records = field(default_factory=Records)     # Be Fast: the best for each free-flight goal
    goal_id: str = ""               # the free-flight goal being timed ("" = goals.default_goal picks)
    stories: dict = field(default_factory=dict)            # StoryProgress.to_dict(), kept as it is
    story: object | None = None     # the story run being played (story_flow.StoryFlow): not saved; it saves `stories`
    bindings: "Bindings" = field(default_factory=_default_bindings)   # the controls (game/input): saves/controls.json

    # ------------------------------------------------------------------ set-up
    @classmethod
    def start(cls, store: SaveStore | None = None, seed: int | None = None) -> "Session":
        """Begin a session, reading whatever the store holds.

        `seed` makes the generated names repeatable (screenshot runs pass one);
        None means a different name every time.
        """
        store = store if store is not None else SaveStore(None)
        rng = random.Random(seed) if seed is not None else random.Random()
        session = cls(store=store, rng=rng, name=NameTag(base=random_base(rng)))

        # A file that is valid JSON of the wrong shape (a hand edit, another build) must never stop
        # the boot: whatever cannot be used is left out, exactly as an unreadable file is.
        saved = store.read(saves.LAST_DESIGN)
        if saved:
            try:                                # the design and its name load together, or neither is used
                design = RocketDesign.from_dict(saved.get("design") or {})
                if design.parts:
                    name = NameTag.from_dict(saved.get("name"), rng)
                    session.name, session.design = name, design
                    design.name = name.full
            except Exception:  # noqa: BLE001 - a save of the wrong shape must never stop the game
                pass

        progress = store.read(saves.PROGRESS) or {}
        session.seen_opening = bool(progress.get("seen_opening", False))
        session.music_on = bool(progress.get("music", True))
        try:
            session.logbook = Logbook.from_dict(progress.get("logbook"))
        except Exception:  # noqa: BLE001 - as above
            session.logbook = Logbook()
        awake = progress.get("awake")
        ids = awake.get("awake") if isinstance(awake, dict) else None
        session.awake = {"awake": [x for x in ids if isinstance(x, str)]} if isinstance(ids, list) else {}
        try:
            session.records = Records.from_dict(progress.get("records"))
        except Exception:  # noqa: BLE001 - as above
            session.records = Records()
        goal = progress.get("goal", "")
        session.goal_id = current_goal(goal) if isinstance(goal, str) else ""   # an old id: the goal it became
        stories = progress.get("stories")
        session.stories = stories if isinstance(stories, dict) else {}     # its own from_dict checks the rest
        controls = store.read(CONTROLS)
        if controls:
            session.bindings = _saved_bindings(controls)
        return session

    # ------------------------------------------------------------------ design
    def current_design(self) -> RocketDesign:
        """The rocket on the workbench (a starter if nothing has been built yet). Not a copy."""
        if self.design is None or not isinstance(self.design, RocketDesign):
            self.design = starter_designs()[DEFAULT_STARTER]
        self.design.name = self.name.full
        return self.design

    def adopt(self, design: RocketDesign, save: bool = True) -> RocketDesign:
        """Make `design` the rocket on the workbench: name it and (optionally) write it to disk.

        `save=True` also makes the rocket the player's own (it clears `borrowed`).
        A caller that hands over a rocket the player did not choose (`--preset`,
        `--design`) passes `save=False` and then sets `borrowed = True`.
        """
        self.design = design
        design.name = self.name.full
        if save:
            self.borrowed = False
            self.save_design()
        return design

    # -------------------------------------------------------------------- saves
    def save_design(self) -> bool:
        """Write saves/last_design.json. Returns False if the file could not be written.

        Nothing is written while the rocket is `borrowed`: the player's own saved rocket stays as it was.
        """
        if self.design is None or self.borrowed:
            return True
        self.design.name = self.name.full
        return self.store.write(saves.LAST_DESIGN, {"design": self.design.to_dict(), "name": self.name.to_dict()})

    def save_controls(self) -> bool:
        """Write saves/controls.json (the Controls page does, after every change). Returns False if the file
        could not be written. Screenshot runs, tests and --fresh have an in-memory store."""
        to_dict = getattr(self.bindings, "to_dict", None)
        if not callable(to_dict):
            return True
        return self.store.write(CONTROLS, to_dict())

    def save_progress(self) -> bool:
        """Write saves/progress.json. Returns False if the file could not be written."""
        return self.store.write(saves.PROGRESS, {
            "seen_opening": self.seen_opening,
            "music": self.music_on,
            "logbook": self.logbook.to_dict(),
            "awake": self.awake,
            "records": self.records.to_dict(),
            "goal": self.goal_id,
            "stories": self.stories,
        })

    # ----------------------------------------------------------------- stories
    def story_progress(self):
        """Story mode across runs (endings reached, best times, the run to resume), read from `stories`."""
        from game.content.story.records import StoryProgress     # story mode loads only when it is used
        return StoryProgress.from_dict(self.stories)

    def save_story(self, progress) -> bool:
        """Keep story mode's progress (a records.StoryProgress) and write progress.json. Screenshot runs,
        tests and --fresh have an in-memory store, so their story progress never reaches the disk."""
        self.stories = progress.to_dict()
        return self.save_progress()

    def mark_opening_seen(self) -> None:
        """The player has launched: the next boot may open the workshop instead of the pad."""
        if not self.seen_opening:
            self.seen_opening = True
            self.save_progress()

    @property
    def cold_open(self) -> bool:
        """Should a plain start go straight to the pad (a first-time player)?"""
        return bool(config.COLD_OPEN) and not self.seen_opening
