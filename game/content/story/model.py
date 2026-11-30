"""What a story is, as data: its beats in order, its cast, its quests, its places, its endings, its rules.

One module per story (stories/frost_morning.py, stories/red_dust.py) builds a
`Story`; stories/__init__.py lists them. Numbers come from tuning.py and words
from text.py, keyed by the story's id.

A **beat** is one step: a scene (a script knot the game plays to its END), a
flight (one of the story's quests), or the story card at the end. flow.py
walks the beats; the run's progress is a StoryState (state.py).

    Beat.next       the beat after this one, unless a `branch` condition holds first
    Beat.branch     (condition, beat id) pairs, checked in order on the run's variables ("held")
    Beat.on_out     where to go instead when the clock has run out by the end of this beat
    Beat.interrupt  the clock running out cuts this beat short (the director ends the flight)
    Beat.stops_clock  leaving this beat stops the clock (the deadline is behind us)
    Beat.rewards    evidence the game adds when this flight succeeds (the script never adds it)
    Beat.skippable  the player may leave this flight unfinished and go on without its rewards
    Beat.ending     this scene is an ending; leaving it records that ending
    Beat.out_knot   a scene the clock can run out in: at its next menu once the clock is out, the scene
                    goes on from this knot instead (Frost Morning's meeting: the kettle boils at dawn)
    Beat.on_fail    (reason, n, beat id): the n-th failure of this flight for that reason (quests.FAIL_REASONS)
                    in this run goes to that beat instead of being flown again (flow.fail counts them)
    Beat.on_off_target  a flight whose landing step has a site: coming to rest softly away from it ends the
                    flight and goes to this beat (flow outcome "off_target"), instead of carrying on

The clock decides first: once it is out, a beat with `on_out` goes there whatever
the outcome, routes included. Story.lost_endings names the endings that lose a
crew (told off-screen, never shown); the music plays the failure track from
there to the end of the run (game/music.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from game.content.story import text, tuning
from game import paths
from game.content.story.cast import CastMember
from game.content.story.quests import Quest
from game.content.story.script import Condition, parse_condition

SCRIPTS = paths.bundle_root() / "game" / "content" / "story" / "scripts"    # dev or PyInstaller bundle (game/paths.py)
BEAT_KINDS = ("scene", "flight", "card")

# Words a FaceRule can keep out (whole words, any case).
FACE_WORDS: tuple[str, ...] = (
    "face", "faces", "eye", "eyes", "eyed", "eyebrow", "eyebrows", "eyelid", "eyelids", "brow", "brows",
    "mouth", "mouths", "lip", "lips", "teeth", "tooth", "cheek", "cheeks", "chin", "chins",
    "smile", "smiles", "smiled", "smiling", "grin", "grins", "grinned", "grinning",
    "frown", "frowns", "frowned", "frowning", "wink", "winks", "winked", "winking",
    "scowl", "scowls", "scowled", "scowling", "pout", "pouts", "pouted", "blush", "blushes", "blushed",
)
HAND_WORDS: tuple[str, ...] = (
    "finger", "fingers", "thumb", "thumbs", "fist", "fists", "shrug", "shrugs", "shrugged", "shrugging",
    "shoulder", "shoulders",
)
NOD_WORDS: tuple[str, ...] = ("nod", "nods", "nodded", "nodding")


@dataclass(frozen=True)
class Beat:
    id: str
    kind: str                                     # BEAT_KINDS
    knot: str | None = None                       # scene: the entry knot
    quest: str | None = None                      # flight: the quest id
    next: str | None = None
    branch: tuple[tuple[str, str], ...] = ()
    on_out: str | None = None
    interrupt: bool = False
    stops_clock: bool = False
    rewards: tuple[str, ...] = ()
    skippable: bool = False
    ending: str | None = None
    out_knot: str | None = None
    on_fail: tuple[tuple[str, int, str], ...] = ()    # flight: (fail reason, n, beat id), the n-th such failure
    on_off_target: str | None = None              # flight: a soft landing away from the site goes to this beat

    def conditions(self) -> tuple[tuple[Condition, str], ...]:
        return tuple((parse_condition(c, f"beat '{self.id}'"), target) for c, target in self.branch)

    def route(self, reason: str, n: int) -> str | None:
        """The beat the n-th failure for this reason goes to (Beat.on_fail), or None: flown again."""
        for r, count, target in self.on_fail:
            if r == reason and count == n:
                return target
        return None

    def targets(self) -> tuple[str, ...]:
        """Every beat id this beat can go to: next, the branches, on_out, the routes, on_off_target."""
        out = [self.next, self.on_out, self.on_off_target] + [t for _, t in self.branch] + \
            [t for _, _, t in self.on_fail]
        return tuple(dict.fromkeys(t for t in out if t is not None))


@dataclass(frozen=True)
class MeetingRule:
    """The scene where the case is made (Frost Morning's meeting), as the lint checks it.

    The scene keeps a score in `score` and decides with `decision` (1 or 0).
    `decision` may only end 1 on a path where the player showed every item in
    `must_show` (with @show, or a demo listed in Story.demo_shows; an entry
    that is itself a tuple is "any one of these": ("stiff_seal", "memo")), and every
    knot in `must_hear` spoke a line, and it must be able to end 1 when the
    flight-earned evidence is in hand. `opener` is the director's own item: the
    scene shows it before its first choice on every path (it is never the
    player's move), and showing it never raises the score (Frost Morning:
    Sconce puts the damaged-only chart on the table; Tallow's "it worked last
    time", in `must_hear`, is heard on every path that holds the launch)."""

    knot: str
    score: str
    decision: str
    must_show: tuple[str | tuple[str, ...], ...]  # an item, or a tuple of items any one of which will do
    opener: str | None = None
    must_hear: tuple[str, ...] = ()

    def must_items(self) -> tuple[str, ...]:
        """Every item named in must_show, alternatives included, in order."""
        out: list[str] = []
        for entry in self.must_show:
            out.extend((entry,) if isinstance(entry, str) else entry)
        return tuple(dict.fromkeys(out))

    def unshown(self, shown) -> tuple[str | tuple[str, ...], ...]:
        """The must_show entries a path that showed `shown` has not met (an alternative: none of it shown)."""
        return tuple(e for e in self.must_show
                     if (e not in shown if isinstance(e, str) else not any(x in shown for x in e)))


@dataclass(frozen=True)
class FaceRule:
    """Words the lint keeps out of what the player reads, because the portraits cannot show them."""

    words: tuple[str, ...]
    narration_only: bool                          # only NARRATOR lines and titles (people may talk about faces)
    why: str                                      # the end of the lint's message


@dataclass(frozen=True, eq=False)
class Story:
    id: str
    cast: Mapping[str, CastMember]
    beats: tuple[Beat, ...]                       # in story order; the first is where a run starts
    quests: Mapping[str, Quest]
    sites: Mapping[str, tuning.Site]
    endings: tuple[str, ...]
    radio_knots: tuple[str, ...]                  # every radio knot the flights play
    places: tuple[str, ...]                       # @backdrop places
    demos: tuple[str, ...] = ()                   # @demo names
    demo_shows: Mapping[str, str] = field(default_factory=dict)   # a demo that also shows an evidence item
    evidence: Mapping[str, str] = field(default_factory=dict)     # id -> "flight:<quest>" | "scene:<knot>"
    meeting: MeetingRule | None = None
    faces: FaceRule | None = None
    dedication: str | None = None                 # the knot whose "# DEDICATION" (or "# DRAFT") block may name the real event
    lost_endings: tuple[str, ...] = ()            # endings that lose a crew: the failure track plays (game/music.py)

    # ------------------------------------------------------------- words and numbers
    @property
    def title(self) -> str:
        return text.STORY_TITLES[self.id]

    @property
    def blurb(self) -> str:
        return text.STORY_BLURBS[self.id]

    @property
    def run_time(self) -> float:
        return tuning.RUN_TIME_S[self.id]

    @property
    def clock_seconds(self) -> float:
        return tuning.CLOCK_S[self.id]

    @property
    def clock_label(self) -> str:
        return text.CLOCK_LABELS[self.id]

    @property
    def clock_out_label(self) -> str:
        return text.CLOCK_OUT_LABELS[self.id]

    @property
    def script_path(self) -> Path:
        return SCRIPTS / f"{self.id}.story"

    # ------------------------------------------------------------- the beats
    def beat(self, beat_id: str) -> Beat:
        for b in self.beats:
            if b.id == beat_id:
                return b
        raise KeyError(f"{self.id} has no beat {beat_id!r}")

    @property
    def first_beat(self) -> Beat:
        return self.beats[0]

    @property
    def scene_knots(self) -> tuple[str, ...]:
        """Every knot the game starts a scene at (the entry knots), in beat order."""
        return tuple(b.knot for b in self.beats if b.kind == "scene" and b.knot)

    def ending_knots(self) -> dict[str, str]:
        """ending name -> the scene knot that records it."""
        return {b.ending: b.knot for b in self.beats if b.ending and b.knot}

    def budget(self, beat_id: str) -> float:
        return tuning.BEAT_BUDGET_S[self.id][beat_id]

    def evidence_source(self, evidence_id: str) -> tuple[str, str] | None:
        """("flight", quest id) or ("scene", knot), or None when the story has no such item."""
        src = self.evidence.get(evidence_id)
        if src is None:
            return None
        kind, _, name = src.partition(":")
        return kind, name


def frozen(mapping: dict) -> Mapping:
    return MappingProxyType(dict(mapping))
