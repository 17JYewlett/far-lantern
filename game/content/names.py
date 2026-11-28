"""Rocket names: a gentle adjective, a humble noun and a mark number.

    Patient Kettle Mk I

The name is generated, never typed. The die button in the workshop (or Tab)
rolls a new one. The mark number goes up by one the first time a design is
changed after it has flown, so a rocket that keeps coming back to the
workshop becomes "Patient Kettle Mk IV" by itself.

`NameTag` is the whole state: three small fields, JSON-safe through
`to_dict` / `from_dict`. The word lists are in game/content/strings.py
(`NAME_ADJECTIVES`, `NAME_NOUNS`), so a writer can change them without reading
this file.

Nothing here imports pygame or the sim: a design is identified by the string
`RocketDesign.signature()` gives, and this module only compares those strings.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from game.content import strings

_ROMAN = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
          (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))


def roman(number: int) -> str:
    """1 -> "I", 4 -> "IV", 14 -> "XIV". Numbers below 1 are treated as 1."""
    n = max(1, int(number))
    out = []
    for value, letters in _ROMAN:
        while n >= value:
            out.append(letters)
            n -= value
    return "".join(out)


def random_base(rng: random.Random | None = None, avoid: str = "") -> str:
    """A fresh "Adjective Noun" pair, different from `avoid` whenever the lists allow it."""
    rng = rng or random
    adjectives, nouns = strings.NAME_ADJECTIVES, strings.NAME_NOUNS
    base = avoid
    for _ in range(8):
        base = strings.NAME_FORMAT.format(adjective=rng.choice(adjectives), noun=rng.choice(nouns))
        if base != avoid:
            break
    return base


def full_name(base: str, mark: int) -> str:
    """ "Patient Kettle", 2 -> "Patient Kettle Mk II"."""
    return strings.NAME_WITH_MARK.format(base=base, mark=roman(mark))


@dataclass
class NameTag:
    """A rocket's name and how it changes over time.

    base    "Patient Kettle"
    mark    1, 2, 3 ... shown as Mk I, Mk II, Mk III
    flown   the design signature that last flew under this name, or None if the
            design has been changed (or has never flown) since the mark last went up
    """

    base: str = ""
    mark: int = 1
    flown: str | None = None

    def __post_init__(self) -> None:
        if not self.base:
            self.base = random_base()
        self.mark = max(1, int(self.mark))

    @property
    def full(self) -> str:
        """The name as shown everywhere: "Patient Kettle Mk II"."""
        return full_name(self.base, self.mark)

    # ---------------------------------------------------------------- changes
    def reroll(self, rng: random.Random | None = None) -> str:
        """Roll a new adjective and noun. The mark number is kept: it counts versions, not names."""
        self.base = random_base(rng, avoid=self.base)
        return self.full

    def rename(self, rng: random.Random | None = None) -> str:
        """A brand-new rocket (a starter was loaded, the grid was cleared): new words, back to Mk I."""
        self.base = random_base(rng, avoid=self.base)
        self.mark = 1
        self.flown = None
        return self.full

    def note_flight(self, signature: str) -> None:
        """Remember that this design has flown. The next change to it earns a new mark."""
        self.flown = signature

    def note_edit(self, signature: str) -> bool:
        """Tell the tag what the design looks like now.

        Returns True if that bumped the mark: the design has flown and is no
        longer the design that flew. Later edits do nothing until it flies again.
        """
        if self.flown is None or signature == self.flown:
            return False
        self.mark += 1
        self.flown = None
        return True

    # ------------------------------------------------------------------- save
    def to_dict(self) -> dict:
        """JSON-safe copy."""
        return {"base": self.base, "mark": self.mark, "flown": self.flown}

    @classmethod
    def from_dict(cls, data: dict | None, rng: random.Random | None = None) -> "NameTag":
        """Restore from `to_dict()`. Missing or broken data gives a fresh name."""
        data = data if isinstance(data, dict) else {}
        base = data.get("base")
        if not isinstance(base, str) or not base.strip():
            base = random_base(rng)
        try:
            mark = int(data.get("mark", 1))
        except (TypeError, ValueError):
            mark = 1
        flown = data.get("flown")
        return cls(base=base, mark=mark, flown=flown if isinstance(flown, str) else None)
