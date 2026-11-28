"""The cast's building blocks: portraits, colours (theme roles), murmur voices and moods. Data only.

Each story lists its own cast (stories/<story>.py, `Story.cast`), keyed by the
speaker names its script uses (YOU, TALLOW, ...). A member has a display name
(text.CAST_NAMES), a portrait style id the dialogue UI draws, its colours as
theme role names (game/theme.py; never literal colours), and murmur voice
settings for game/audio's syllable murmur.

Frost Morning's lantern-folk are flames in jars (`FlameStyle`): no faces, so
feeling is shown by the flame, which `MOOD_FLAME` describes per mood. Red
Dust's crew are people in helmets whose tinted visors hide their faces
(`HelmetStyle`): a mood tilts and bobs the helmet instead (`lean` is the tilt,
`height` the bob; the murmur uses `pitch` and `pace` the same way).

NARRATOR is scene-setting text: no portrait, a silent murmur.
"""
from __future__ import annotations

from dataclasses import dataclass

from game.content.story import text

NARRATOR = "NARRATOR"


@dataclass(frozen=True)
class Voice:
    """Murmur settings: a quick run of syllable-like chirps while a line types out."""

    base_hz: float              # centre pitch of the syllables
    syllables_per_s: float      # pace
    spread: float               # pitch wobble between syllables, as a fraction of base_hz
    volume: float = 1.0         # 0 = silent
    radio: bool = False         # heard over the radio (game/audio may band-limit it)


@dataclass(frozen=True)
class FlameStyle:
    """A lantern-folk flame's colours, as theme role names (inner to outer), and the glass's tint role."""

    core: str
    mid: str
    edge: str
    glass: str


@dataclass(frozen=True)
class HelmetStyle:
    """A helmet's colours, as theme role names: the shell, the stripe and stickers, the tinted visor."""

    shell: str
    stripe: str
    visor: str


@dataclass(frozen=True)
class CastMember:
    story: str                  # the story whose script uses this key
    key: str                    # the speaker name in scripts
    portrait: str | None        # portrait style id (the dialogue UI draws one per id); None: no portrait
    voice: Voice
    flame: FlameStyle | None = None
    helmet: HelmetStyle | None = None
    steadiness: float = 0.5     # 0 jumpy flicker .. 1 slow and steady (a resting portrait, before mood)

    @property
    def name(self) -> str:
        return text.CAST_NAMES[self.story][self.key]

    @property
    def role(self) -> str:
        return text.CAST_ROLES[self.story][self.key]

    def theme_roles(self) -> set[str]:
        roles: set[str] = set()
        if self.flame is not None:
            roles.update((self.flame.core, self.flame.mid, self.flame.edge, self.flame.glass))
        if self.helmet is not None:
            roles.update((self.helmet.shell, self.helmet.stripe, self.helmet.visor))
        return roles


def narrator(story: str) -> CastMember:
    """Scene-setting text: no portrait, no voice."""
    return CastMember(story, NARRATOR, None, Voice(base_hz=220.0, syllables_per_s=10.0, spread=0.0, volume=0.0))


@dataclass(frozen=True)
class FlameMood:
    """How a mood changes the portrait and the murmur, relative to the speaker's resting state."""

    height: float = 1.0         # flame height multiplier (a helmet: how high it bobs)
    flicker: float = 1.0        # flicker amount multiplier (a helmet: how much it jiggles)
    brightness: float = 1.0     # glow multiplier (a helmet: the visor's glint)
    lean: float = 0.0           # radians; + leans toward the listener (a helmet: its tilt)
    pitch: float = 1.0          # murmur pitch multiplier
    pace: float = 1.0           # murmur pace multiplier


MOOD_FLAME: dict[str, FlameMood] = {
    "calm": FlameMood(),
    "warm": FlameMood(height=1.05, flicker=0.8, brightness=1.1, lean=0.08, pitch=0.97),
    "worried": FlameMood(height=0.85, flicker=1.6, brightness=0.9, lean=-0.05, pitch=1.04, pace=1.08),
    "firm": FlameMood(height=1.1, flicker=0.5, brightness=1.05, pitch=0.95, pace=0.92),
    "bright": FlameMood(height=1.15, flicker=1.2, brightness=1.25, lean=0.05, pitch=1.08, pace=1.1),
    "small": FlameMood(height=0.65, flicker=1.1, brightness=0.75, lean=-0.1, pitch=1.05, pace=0.9),
    "shaken": FlameMood(height=0.75, flicker=2.2, brightness=0.85, lean=-0.12, pitch=1.06, pace=1.15),
    "glad": FlameMood(height=1.2, flicker=1.0, brightness=1.3, lean=0.1, pitch=1.06, pace=1.05),
    "tired": FlameMood(height=0.8, flicker=0.6, brightness=0.8, lean=-0.04, pitch=0.92, pace=0.85),
    "proud": FlameMood(height=1.25, flicker=0.7, brightness=1.2, lean=0.04, pitch=0.98, pace=0.95),
}
MOODS: tuple[str, ...] = tuple(MOOD_FLAME)


def theme_roles(members) -> set[str]:
    """Every theme role name a cast uses (a test checks they exist in game.theme.ACTIVE)."""
    roles: set[str] = set()
    for m in members:
        roles |= m.theme_roles()
    return roles
