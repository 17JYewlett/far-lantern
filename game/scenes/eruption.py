"""Marmalade, the volcano next door to Warm Ground's camp: her stage on the story clock, and her eruption.

    m = Marmalade.for_story("io_eruption", story.sites, system)    # None for a story without her
    m.warm()                        # bake her three pictures now (io_volcano), not at the moment she wakes
    woke = m.follow(clock)          # the stage from the clock (stage_for); True on the call she wakes (00:00)
    m.wake(forward_s=0.0, blast=True)   # her eruption starts now (follow calls it, with blast=not m.quiet);
                                    # forward_s: it began that long ago; blast: the first tall jet with it
    m.update(dt, zoom)              # puffs, glow or eruption; zoom (px a metre) sizes the particles to read
    m.settle(seconds, zoom)         # run her forward as she is (the box art opens with puffs in the air)
    m.draw_cone(renderer, cache, system, t, shade); m.draw(renderer, t)    # behind the rocket; particles over it

She stands IO_VENT_FROM_CAMP_M from the camp (game/content/story/tuning.py,
IO_SITES["vent"]), drawn only: game/scenes/io_volcano.py draws her cone, and
nothing here touches the ground or the sim. The clock decides how she looks
(stage_for): "asleep" with a lazy sulphur puff now and then while there is
more than CLOCK_WARN_S left, "stirring" in the last minute (her caldera glows,
harder puffs and embers, heat rising from 0 to 1), "awake" at 00:00: a shock
ring, lava bombs on slow arcs (Io pulls at 1 m/s^2), a first blast that throws
a tall jet up at once and dies away by 9 s (so the moment reads from orbit),
then a column and the gold umbrella of a fountain dome, on and on. The particle recipes are the
MARMALADE_* tables in game/render/particles.py; the systems live in Io's frame
(metres from its centre) and fall toward its centre, and their sizes grow
as the view widens so she reads from orbit too (MARMALADE_SYSTEMS).

What happens around her (the knock, the title, the rumble) is the caller's:
the flight's in game/scenes/eruption_flight.py, the story scenes' in
game/scenes/story_stage.py. Pure but for drawing: tested headless.
"""
from __future__ import annotations

import math

import numpy as np

from game.render import particles as P
from game.render.particles import ParticleSystem
from game.scenes import io_volcano

VOLCANO_SITES: dict[str, str] = {"io_eruption": "vent"}    # a story with a volcano, and its site (Story.sites)
NEXT_TO: dict[str, str] = {"io_eruption": "camp"}          # ... and the site she stands next to (the far side of it
                                                           # is where she throws her bombs: MARMALADE_* "away")
SEED = 31
FORWARD_STEP_S = 0.1               # wake(forward_s): the eruption is run forward in steps this long
FORWARD_ON_OPEN_S = 20.0           # a flight that opens after 00:00 (a resumed climb) finds her this far into it
GROUND_SINK_M = 0.2                # her particles stop this far under the ground at her foot (they splash there)
CONE_CLEAR_M = 2.0                 # on_her: a rocket at rest this close to her skirt counts as on her (a landed
                                   # start there is moved to its site: story_director.landing_place)
SYSTEM_ORDER = ("soft", "fine", "fixed")     # drawn in this order: the haze, the dots over it, the rings


def stage_for(left: float, total: float, warn_at: float) -> str:
    """Her stage at this much clock left: "asleep", "stirring" (at or under warn_at) or "awake" (00:00).
    A story with no clock (total 0) keeps her asleep."""
    if total <= 0.0:
        return "asleep"
    if left <= 0.0:
        return "awake"
    return "stirring" if left <= warn_at else "asleep"


def heat_for(left: float, total: float, warn_at: float) -> float:
    """How hot her last minute is: 0 until warn_at, rising to 1 at 00:00 (1 once awake)."""
    if total <= 0.0 or warn_at <= 0.0:
        return 0.0
    if left <= 0.0:
        return 1.0
    return max(0.0, min(1.0, 1.0 - left / warn_at))


def site_of(story_id: str, sites) -> tuple[str, float] | None:
    """(body, world angle) of a story's volcano from its sites (Story.sites), or None."""
    name = VOLCANO_SITES.get(story_id)
    site = sites.get(name) if name else None
    return (site.body, site.angle) if site is not None else None


def on_her(story_id: str, sites, body_id: str, angle: float, radius: float) -> bool:
    """Is this place (body, world angle, on a world `radius` metres round) on a story's volcano: within half
    her width (io_volcano.CONE_M) and CONE_CLEAR_M more of her vent, along the ground? A landed flight never
    starts there (story_director: the climb starts at the camp instead), or her column would stream through
    the rocket's nose."""
    where = site_of(story_id, sites)
    if where is None or where[0] != body_id:
        return False
    along = abs(math.remainder(float(angle) - where[1], 2.0 * math.pi)) * float(radius)
    return along <= io_volcano.CONE_M[0] / 2.0 + CONE_CLEAR_M


class Marmalade:
    """One volcano on one world: her stage, her heat and her particles."""

    def __init__(self, body, angle: float, away_side: float = 1.0, seed: int = SEED) -> None:
        self.body = body
        self.angle = float(angle)
        self.away = 1.0 if away_side >= 0.0 else -1.0      # +1: her far side from the camp is counter-clockwise
        self.stage = "asleep"
        self.heat = 0.0
        self.age: float | None = None        # seconds since she woke (None: not yet)
        self.blast = True                    # her waking has the first blast (wake)
        self.quiet = False                   # follow() wakes her without it (a climbing rocket is near)
        self.zoom = P.MARMALADE_REF_ZOOM
        self.rng = np.random.default_rng(seed)
        self.systems = {name: ParticleSystem(int(spec["capacity"]), seed=seed + i)
                        for i, (name, spec) in enumerate(P.MARMALADE_SYSTEMS.items())}
        self._grow = {name: 1.0 for name in self.systems}
        self._owed: dict[int, float] = {}
        self._bursts: list[tuple[float, dict]] = []      # (seconds until, layer) of the waking still to come
        self._uploaded: list = []                         # the sprite caches her pictures are already in
        ground = body.surface_radius(self.angle)
        self.ground_r = ground
        up = (math.cos(self.angle), math.sin(self.angle))
        self.up = up
        lift = ground + io_volcano.caldera_height_m()
        self.vent = (up[0] * lift, up[1] * lift)             # her caldera, metres from the world's centre

    def warm(self) -> None:
        """Bake her three pictures now (cached; about 50 ms the first time), so the moment she wakes never
        waits for one. The first draw_cone uploads all three."""
        io_volcano.warm(self.body.radius)

    @classmethod
    def for_story(cls, story_id: str, sites, system) -> "Marmalade | None":
        """Her, for a story that has her (VOLCANO_SITES), on its world in `system`; else None."""
        where = site_of(story_id, sites)
        if where is None:
            return None
        try:
            body = system.get(where[0])
        except KeyError:
            return None
        side = 1.0
        beside = sites.get(NEXT_TO.get(story_id, ""))
        if beside is not None:
            side = math.copysign(1.0, math.remainder(where[1] - beside.angle, 2.0 * math.pi))
        return cls(body, where[1], away_side=side)

    # ------------------------------------------------------------------ the clock
    def follow(self, clock) -> bool:
        """Take her stage and heat from the story clock. True on the call she wakes (and wake() has run)."""
        total = float(getattr(clock, "total", 0.0))
        left = float(getattr(clock, "left", 0.0))
        warn = float(getattr(clock, "warn_at", 0.0))
        self.heat = heat_for(left, total, warn)
        stage = stage_for(left, total, warn)
        if stage == "awake" and self.age is None:
            self.wake(blast=not self.quiet)
            return True
        if self.age is None:
            self.stage = stage
        return False

    def wake(self, forward_s: float = 0.0, blast: bool = True) -> None:
        """She erupts: the waking burst now, then the eruption on and on. `forward_s`: it began that long ago
        (a scene that opens after 00:00), so the dome is already up. `blast` False leaves out the first blast
        (the MARMALADE_ERUPTION layers with "until"): the tall jet would hide a rocket climbing past her."""
        if self.age is not None:
            return
        self.stage = "awake"
        self.heat = 1.0
        self.age = 0.0
        self.blast = blast
        self._bursts = [(float(layer.get("delay", 0.0)), layer) for layer in P.MARMALADE_WAKES]
        steps = int(max(0.0, forward_s) / FORWARD_STEP_S)
        for _ in range(steps):
            self.update(FORWARD_STEP_S, self.zoom)

    def settle(self, seconds: float, zoom: float | None = None) -> None:
        """Run her forward `seconds` as she is (a picture that opens with her puffs already in the air)."""
        for _ in range(int(max(0.0, seconds) / FORWARD_STEP_S)):
            self.update(FORWARD_STEP_S, zoom)

    @property
    def awake(self) -> bool:
        return self.age is not None

    # ------------------------------------------------------------------ frames
    def update(self, dt: float, zoom: float | None = None) -> None:
        """Emit for this frame and move every particle (Io's pull toward its centre, a floor at her foot)."""
        if zoom is not None and zoom > 0.0:
            self._set_zoom(zoom)
        if dt <= 0.0:
            return
        if self.age is None:
            layers = P.MARMALADE_ASLEEP if self.stage == "asleep" else P.MARMALADE_STIRRING
            scale = 1.0 if self.stage == "asleep" else 0.35 + 0.65 * self.heat
            for layer in layers:
                self._stream(layer, dt, scale)
        else:
            self.age += dt
            due = [(t, layer) for t, layer in self._bursts if t <= self.age]
            self._bursts = [(t, layer) for t, layer in self._bursts if t > self.age]
            for _, layer in due:
                self._emit(layer, int(layer["n"]))
            period, share = P.MARMALADE_PULSE
            pulse = 1.0 + share * math.sin(2.0 * math.pi * self.age / period)
            for layer in P.MARMALADE_ERUPTION:
                start = float(layer.get("delay", 0.0))
                if self.age < start:
                    continue
                ramp = min(1.0, (self.age - start) / max(float(layer.get("ramp", 0.0)), 1e-6))
                until = layer.get("until")
                if until is not None:                # the first blast dies away
                    fade_from, stop = until
                    if self.age >= stop or not self.blast:
                        continue
                    ramp *= 1.0 - max(0.0, self.age - fade_from) / max(stop - fade_from, 1e-6)
                self._stream(layer, dt, ramp * pulse)
        mu = self.body.mu
        floor = (0.0, 0.0, self.ground_r - GROUND_SINK_M)
        for p in self.systems.values():
            n = p.count
            if n:
                pos = p.pos[:n]
                r2 = pos[:, 0] ** 2 + pos[:, 1] ** 2
                k = (-mu * dt / (r2 * np.sqrt(r2))).astype(np.float32) * p.grav[:n]
                p.vel[:n, 0] += k * pos[:, 0]
                p.vel[:n, 1] += k * pos[:, 1]
            p.update(dt, ground=floor)

    def _stream(self, layer: dict, dt: float, scale: float) -> None:
        key = id(layer)
        owed = self._owed.get(key, 0.0) + float(layer["rate"]) * max(0.0, scale) * dt
        n = int(owed)
        self._owed[key] = owed - n
        if n > 0:
            self._emit(layer, n)

    def _emit(self, layer: dict, n: int) -> None:
        """n particles of one layer, born at her caldera and thrown out along her up (MARMALADE_* tables)."""
        rng = self.rng
        system = self.systems[layer.get("grow", "soft")]
        grow = self._grow[layer.get("grow", "soft")]
        lo, hi = layer["cone"]
        off = np.radians(rng.uniform(lo, hi, n))
        away = float(layer.get("away", 0.5))
        side = np.where(rng.random(n) < away, self.away, -self.away)       # +: counter-clockwise of her up
        ang = self.angle + side * off
        speed = rng.uniform(layer["speed"][0], layer["speed"][1], n)
        dx, dy = np.cos(ang), np.sin(ang)
        vx, vy = dx * speed, dy * speed
        life = rng.uniform(layer["life"][0], layer["life"][1], n)
        if layer.get("land"):                        # a share of its own flight: up and back to her foot
            g = self.body.mu / max(self.ground_r, 1.0) ** 2
            flight = 2.0 * speed * np.cos(off) / max(g, 1e-6) + 0.5
            life = life * flight
        s_lo, s_hi, s_mul = layer["size"]
        size = rng.uniform(s_lo, s_hi, n) * grow
        c0 = np.broadcast_to(np.asarray(layer["c0"], np.float32), (n, 4)).copy()
        c0[:, :3] *= rng.uniform(0.88, 1.08, (n, 1)).astype(np.float32)
        x = self.vent[0] + rng.uniform(-0.4, 0.4, n) * -self.up[1]
        y = self.vent[1] + rng.uniform(-0.4, 0.4, n) * self.up[0]
        system.emit(x, y, vx, vy, life, size, c0, size_end=size * s_mul, color_end=layer["c1"],
                    drag=layer.get("drag", 0.0), additive=layer.get("additive", True),
                    gravity=layer.get("gravity", 0.0), shape=layer.get("shape", P.SHAPE_DISC),
                    fade_in=layer.get("fade_in", 0.0), streak=layer.get("streak", 0.0))

    def _set_zoom(self, zoom: float) -> None:
        """Grow (or shrink back) every system's particles for a view `zoom` px a metre (MARMALADE_SYSTEMS)."""
        self.zoom = zoom
        for name, p in self.systems.items():
            spec = P.MARMALADE_SYSTEMS[name]
            want = max(1.0, min(spec["most"], (P.MARMALADE_REF_ZOOM / zoom) ** spec["grow"]))
            have = self._grow[name]
            if abs(want - have) > 1e-3 * have:
                ratio = want / have
                n = p.count
                p.size0[:n] *= ratio
                p.size1[:n] *= ratio
                self._grow[name] = want

    # ------------------------------------------------------------------- draw
    def ground_point(self, t: float) -> tuple[float, float]:
        """Her foot, in world coordinates at sim time t."""
        bx, by = self.body.position_at(t)
        return bx + self.up[0] * self.ground_r, by + self.up[1] * self.ground_r

    def caldera_point(self, t: float) -> tuple[float, float]:
        bx, by = self.body.position_at(t)
        return bx + self.vent[0], by + self.vent[1]

    def draw_cone(self, renderer, cache, system, t: float, shade: float = 1.0) -> None:
        """Her cone at her stage (io_volcano.draw_cone), behind the rocket. The first call uploads all three
        of her pictures into the cache, so waking later never waits for an upload."""
        if cache not in self._uploaded:
            io_volcano.warm(self.body.radius, cache)
            self._uploaded.append(cache)
        io_volcano.draw_cone(renderer, cache, system, t, self.body.id, self.angle, self.stage, shade)

    def draw(self, renderer, t: float) -> None:
        """Her particles (puffs, glow, eruption), over the world."""
        origin = self.body.position_at(t)
        for name in SYSTEM_ORDER:
            p = self.systems[name]
            if p.count:
                renderer.draw_particles(p, origin=origin)

    def particle_count(self) -> int:
        return sum(p.count for p in self.systems.values())
