"""The hook, part one: dormant worlds wake up when you land on them.

`Discoveries` listens to sim events. When the vessel comes to rest on a world
that is still dormant it marks the world awake, eases that body's
`visual.awaken` from its dormant value up to 1 over a few seconds (the
renderer turns that single number into colour, atmosphere glow and night
lights) and hands the scene a `Discovery` so it can add the burst, the sound
and the toast. This module never touches rendering, audio or the UI itself.

Switch: `config.HOOK_AWAKEN`. With it off the system generator leaves every
world fully awake and this class does nothing.

Swapping the hook: a different "what does a landing mean" rule only has to
keep `on_event()` returning something the scene can announce.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from game import config
from game.content import strings, tuning
from game.sim.bodies import Body, SolarSystem
from game.sim.events import SimEvent


@dataclass
class Discovery:
    """One world waking up, for the scene to announce."""

    body_id: str
    body_name: str
    line: str                 # the toast text
    angle: float              # world angle of the landing site (vessel.up_angle()), for the burst
    awake: int                # worlds awake so far, this one included
    total: int                # worlds that can wake
    echo: bool = False        # True when it woke because its moon did (no landing site to burst at)


@dataclass
class _Waking:
    """A world that is part-way through blooming."""

    body: Body
    start: float              # visual.awaken when it began
    emissive_start: float
    emissive_end: float
    elapsed: float = 0.0
    delay: float = 0.0


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


class Discoveries:
    """Which worlds are awake, and the easing of the ones that are waking."""

    def __init__(self, system: SolarSystem, enabled: bool | None = None) -> None:
        self.system = system
        self.enabled = bool(config.HOOK_AWAKEN if enabled is None else enabled)
        self._waking: list[_Waking] = []
        self._pending_echo: list[tuple[float, Discovery]] = []
        # A world counts as awake if the generator left it fully lit (the home world, or every
        # world when the hook is off). The star is never part of the count.
        self.awake: set[str] = {b.id for b in system.bodies if not b.is_star and b.visual.awaken >= 0.999}

    # ---------------------------------------------------------------- queries
    def candidates(self) -> list[Body]:
        """Every world that takes part in the hook (all but the star and the home world)."""
        return [b for b in self.system.bodies if not b.is_star and b is not self.system.home]

    def is_awake(self, body_id: str) -> bool:
        """Has this world been woken (or was it never dormant)?"""
        return body_id in self.awake

    def progress(self) -> tuple[int, int]:
        """(worlds awake, worlds that can wake), the home world not counted."""
        pool = self.candidates()
        return (sum(1 for b in pool if b.id in self.awake), len(pool))

    # ----------------------------------------------------------------- events
    def on_event(self, event: SimEvent) -> list[Discovery]:
        """Feed every sim event through here. Returns the worlds that just woke (usually none)."""
        if not self.enabled or event.kind != "landed":
            return []
        body_id = event.data.get("body")
        if body_id is None:
            return []
        return self.wake(body_id, angle=float(event.data.get("angle", math.pi / 2.0)),
                         tipped=not bool(event.data.get("upright", True)))

    def wake(self, body_id: str, angle: float = math.pi / 2.0, tipped: bool = False) -> list[Discovery]:
        """Wake a world directly (the landing rule calls this; so can presets, cheats and tests).

        Returns [] if the hook is off or the world is already awake.
        """
        if not self.enabled:
            return []
        try:
            body = self.system.get(body_id)          # an old id ("nib") finds the body it became
        except KeyError:
            return []
        if body.is_star or body.id in self.awake:
            return []
        found = [self._begin(body, angle, tipped, echo=False, delay=0.0)]
        # A giant that cannot be landed on wakes when one of its moons does.
        parent = body.parent
        if parent is not None and not parent.is_star and not parent.landable and parent.id not in self.awake:
            echo = self._begin(parent, angle, False, echo=True, delay=tuning.AWAKEN_ECHO_DELAY)
            self._pending_echo.append((tuning.AWAKEN_ECHO_DELAY, echo))
        return found

    def _begin(self, body: Body, angle: float, tipped: bool, echo: bool, delay: float) -> Discovery:
        self.awake.add(body.id)
        visual = body.visual
        emissive_end = tuning.AWAKEN_EMISSIVE.get(visual.kind, visual.emissive_strength)
        self._waking.append(_Waking(body, visual.awaken, visual.emissive_strength, emissive_end, delay=delay))
        awake, total = self.progress()
        return Discovery(body.id, body.name, strings.awaken_line(body.id, body.name, visual.kind, tipped),
                         angle, awake, total, echo)

    # ------------------------------------------------------------------- time
    def update(self, dt: float) -> list[Discovery]:
        """Advance the blooming worlds by dt real seconds.

        Returns the delayed "echo" discoveries (a giant waking after its moon)
        whose moment has come, so the scene can announce them too.
        """
        due: list[Discovery] = []
        if self._pending_echo:
            waiting = []
            for left, disc in self._pending_echo:
                left -= dt
                if left <= 0.0:
                    due.append(disc)
                else:
                    waiting.append((left, disc))
            self._pending_echo = waiting
        if not self._waking:
            return due
        still: list[_Waking] = []
        for w in self._waking:
            if w.delay > 0.0:
                w.delay -= dt
                still.append(w)
                continue
            w.elapsed += dt
            k = _smoothstep(w.elapsed / max(tuning.AWAKEN_SECONDS, 1e-6))
            visual = w.body.visual
            visual.awaken = w.start + (1.0 - w.start) * k
            visual.emissive_strength = w.emissive_start + (w.emissive_end - w.emissive_start) * k
            if w.elapsed < tuning.AWAKEN_SECONDS:
                still.append(w)
        self._waking = still
        return due

    def finish(self) -> None:
        """Jump every waking world straight to fully awake (after a preset teleport, or loading a save)."""
        for w in self._waking:
            w.body.visual.awaken = 1.0
            w.body.visual.emissive_strength = w.emissive_end
        self._waking.clear()

    # ------------------------------------------------------------------- save
    def to_dict(self) -> dict:
        """JSON-safe record of what is awake."""
        return {"awake": sorted(self.awake)}

    def load(self, data: dict) -> None:
        """Restore from `to_dict()`: listed worlds become fully awake at once."""
        if not self.enabled:
            return
        for body_id in data.get("awake", ()):
            try:
                body = self.system.get(body_id)
            except KeyError:
                continue
            if body.is_star:
                continue
            self.awake.add(body.id)           # an old id from an earlier save ("nib") is the body it became
            body.visual.awaken = 1.0
            body.visual.emissive_strength = tuning.AWAKEN_EMISSIVE.get(body.visual.kind,
                                                                         body.visual.emissive_strength)
