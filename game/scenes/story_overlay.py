"""What a story flight draws over the flight scene, with the kit (game/ui/kit.py), and Red Dust's storm.

    Overlay(director).draw(ui)       the radio strip, the objectives decal, the key call-outs
                                     (E for the tower, C for the chute, the landing site, or the step's
                                     own: Objective.callout), the hint card, and the storm on the map
    callout_for(objective, vessel, crewed=..., lifted=..., world=..., sites=...)   the call-out for a
                                     step: (key cap or None, what it says); given the story's `sites`, a
                                     descent's landing step is taught key by key (descent.py)
    step_callout(director)           the step in hand's call-out as drawn: (its number, (key cap or None,
                                     what it says), its key drawn pressed), or None (tools/story_smoke.py
                                     flies by it)
    Storm.for_story(story, system)   Red Dust's dust storm: its front comes round Mars to the base as the
                                     clock runs down (STORM IN), drawn as dust in the world

Layout, in logical pixels on the kit's grid: the world tag sits top left and
the clock decal top right (the HUD's); the objectives decal goes under the
tag, the radio strip under the clock, the hint card low in the middle above
the bottom strip. The centre belongs to the world: only call-outs, with their
leaders, point into it; they are printed on small paper plates
(game/ui/callouts.py) so their one ink reads on the dawn sky, the night and
Mars alike. Everything the overlay draws is reserved on the HUD each frame
(``Hud.reserve``): toasts and the labels on the world keep clear of it. The
call-outs in turn keep clear of the HUD's pieces on the window's edges (the
clock, HIGH/LOW and warp decals, the strip, the jar, the key strip) and of the
radio strip, leaders included where a spot allows.
A step's own call-out shows its key only once the key is due (steps.callout_now);
until then the plate has no key and says what it waits for, so a key on a plate
always means "press it now". A descent from orbit (tuning.DESCENTS: Warm Ground's
and Red Dust's) is taught on its landing plate the radio's way, key by key
(game/content/story/descent.py). A leader that has to cross the objectives or the
radio line passes under it (story_plates.Keep), and the landing place's plate sits
on its far side from the lander, its leader clear of the lander's (story_plates).
Colours are theme roles; hot red only for what is acting now (the open abort
window).
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import numpy as np
import pygame

from game.content import strings
from game.content.story import descent, steps, text
from game.input import device as input_device
from game.scenes import key_text, story_plates
from game.scenes import eruption_flight     # Marmalade's plate and edge tag (Warm Ground)
from game.render.particles import SHAPE_PUFF, STORM_DUST, ParticleSystem
from game.sim.orbit import wrap_angle
from game.scenes.story_director import AUTO_RETRY_REASONS, RETRY_KEY_CAP, SKIP_KEY_CAP, auto_retry_left
from game.ui import callouts, fonts, kit

if TYPE_CHECKING:
    from game.scenes.story_director import StoryDirector

# --------------------------------------------------------------------------
# Layout (logical pixels)
# --------------------------------------------------------------------------
MARGIN = 8                    # from the window's edges
TAG_H = 38                    # the HUD's world tag, top left: the objectives go under it
OBJ_W_MAX = 196               # the objectives decal is at most this wide (labels wrap)
OBJ_PAD = 4                   # inside the decals
OBJ_ROW_GAP = 3
OBJ_FIRST_NUMBER = 1          # objectives are numbered like steps on the sheet; their call-outs share the number
RADIO_GAP = 4                 # under the objectives decal
RADIO_W_MAX = 440             # the radio strip wraps to a second line past this width
RADIO_PAD_X, RADIO_PAD_Y = 5, 4
RADIO_NAME_GAP = 6            # name plate to the line
CALLOUT_OFFSET = (34, -54)    # a call-out's plate, from the thing it points at (to its right and above)
PIP_ROOM = 7                  # under a call-out's plate: room for the abort window's pips
CALLOUT_TOP = 70              # call-outs stay below the top row (the world tag, the clock, the chips) ...
CALLOUT_BOTTOM = 96           # ... and this far above the bottom edge (the strip and the lantern)
FUEL_EMPTY = 0.005            # less fuel than this: no throttle call-out
KEY_THROTTLE, KEY_STEER, KEY_FULL = "W", "A", "Z"   # the HINTS_FLIGHT entries (by their key) the call-outs borrow
BRAKE_HINT_ALT_M = 120.0      # landing: below this height (metres above the ground) ...
BRAKE_HINT_FALL = 8.0         # ... and falling faster than this (m/s), the call-out is Z X (full power), not W S
SITE_CLOSE_PX = 24            # the vessel's call-out and the landing place's closer than this: only the vessel's
HUD_EDGE_NEAR = 8             # a HUD piece this close to a window edge is one the call-outs keep clear of (toasts,
                              # in the middle, step out of the call-outs' way instead)
CALLOUT_STEPS = (0, 1, 2, 3)  # more spots for a call-out's plate: the first ones moved away by this many plate heights
SITE_PLATE_PAD = (4, 3, 4)    # the landing place's label plate: sides, above its capitals, below them
CARD_W = 236                  # the hint card
CARD_PAD = 8                  # above and below the card's lines
CARD_PAD_X = 16               # beside them: clear of the sheet's registration marks
CARD_ABOVE_STRIP = 52         # its bottom edge sits this far above the window's bottom
CARD_KEY_GAP, CARD_KEYS_GAP = 4, 12     # key cap to its label; one key to the next
CARD_BAR_W = 40               # the hazard bar that counts down to trying again by itself
PIP = 5                       # the abort window: one square per second left
PIP_GAP = 2
STORM_MAP_PX = 150            # Mars smaller than this radius on screen (logical px): the storm is drawn as lines
STORM_MAP_BANDS = (0.0, 0.25, 0.5, 0.75, 1.0)    # ... at these shares of its height
STORM_LEADER = 12             # the storm's label: leader / arrow length
STORM_TAG_PAD = 3             # inside the edge tag
STORM_TAG_HEIGHT = 0.1        # the edge tag points at the front this far up its height (its foot)
STORM_TAG_BOTTOM = 58         # the edge tag stays this far above the window's bottom (the strip)

# Landing target guidance (land_near objectives: Mars Base, the pad): beacon mast, landing zone brackets,
# trajectory touchdown marker and a subtle purple approach guide from orbit.
GUIDE_STRIP_CLEAR = 46        # guide marks stay above the bottom HUD strip
BEACON_MIN_PX = 24            # logical px: minimum on-screen height of the site's vertical beacon mast
BEACON_MAX_BODY_SHARE = 0.28  # ... never taller than this fraction of the planet's radius on the map
BEACON_HEAD_R = 3             # diamond radius at the top of the beacon mast
ZONE_MIN_HALF_PX = 3          # draw surface landing-zone brackets once half-width reaches this many logical px
ZONE_POST_PX = 6              # logical px height of the [ ] landing-zone boundary posts
ZONE_CAP_PX = 3               # inward tick at the top of each landing-zone post
ZONE_SEGMENTS = 12            # segments along the curved landing-zone ground arc
GUIDE_LEAD_DEG = 55.0         # degrees upstream where the reference orbital descent arc peels off toward the site
GUIDE_SEGMENTS = 28           # segments along the dashed purple reference descent curve
GUIDE_MIN_ALT_M = 20.0        # hide the orbital approach curve once low over the landing strip
IMPACT_MARK_R = 4             # logical px half-size of the predicted surface touchdown mark

# --------------------------------------------------------------------------
# The storm (Red Dust). Its look (colours, sizes, life, rate) is STORM_DUST in game/render/particles.py.
# --------------------------------------------------------------------------
STORM_SITES = {"red_dust": "base"}   # the story whose clock is a storm, and the site the storm comes to
STORM_REACH_DEG = 150.0       # the front starts this far round from the base (a full clock) ...
STORM_SIDE = -1.0             # ... on this side (-1: clockwise, where the lander comes from), and reaches it at 00:00
STORM_DEPTH_DEG = 70.0        # the storm reaches this far behind its front
STORM_HEIGHT_M = 100.0        # the top of the dust above the ground (the low orbit is above it: safe)
STORM_SEED = 11


def _role(name: str) -> tuple[int, int, int]:
    return kit.role(name)


def _hint(key_start: str) -> tuple[str, str] | None:
    """The free-flight key hint whose key starts with this letter (strings.HINTS_FLIGHT)."""
    return next((h for h in strings.HINTS_FLIGHT if h[0].startswith(key_start)), None)


def callout_for(o, v, *, crewed: bool, lifted: bool, world=None, sites=None) -> tuple[str | None, str] | None:
    """The call-out (key cap, what it does) for the step in hand, or None. A step that names its own
    (Objective.callout) shows it: its key once due (steps.callout_now, given the `world`), before that a
    plate with no key (None) and what it waits for (text.CALLOUT_WAITS). Otherwise it is picked by kind:
    E for the tower, C for the chute once flying, the throttle for a landing (Z X when low and falling
    fast) and steering for a climb to orbit, while the player flies with fuel left. `lifted`: the flight
    has lifted off. Without a world, a step's own call-out shows its key. A descent's landing step (the
    story's `sites` given: descent.plan) is taught the radio's way down, key by key, until it is down."""
    if world is not None and descent.plan(o, sites) is not None:
        if v.landed or v.destroyed:
            return None
        key = steps.callout_now(o, world, sites)
        return text.CALLOUTS[key] if key in text.CALLOUTS else (None, steps.wait_label(o, world, sites))
    own_id = getattr(o, "callout", None)
    if own_id is not None and (own_id in text.CALLOUTS or own_id in text.CALLOUT_WAITS):
        if world is None:
            return text.CALLOUTS.get(own_id) or (None, text.CALLOUT_WAITS[own_id])
        key = steps.callout_now(o, world)
        if key is not None and key in text.CALLOUTS:
            return text.CALLOUTS[key]
        label = steps.wait_label(o, world)
        return (None, label) if label else None
    if o.kind == "escape_fired":
        return strings.HINT_ESCAPE
    if o.kind == "chute_open" and not v.landed and lifted:
        return strings.HINT_CHUTE
    if not crewed and not v.landed and v.fuel_fraction > FUEL_EMPTY:
        if o.kind in ("land_near", "land_anywhere"):
            late = v.altitude() < BRAKE_HINT_ALT_M and v.vertical_speed() < -BRAKE_HINT_FALL
            return _hint(KEY_FULL if late else KEY_THROTTLE)     # too fast, too low: all of it, now
        if o.kind == "reach_orbit":
            return _hint(KEY_STEER)
    return None


def step_callout(d: "StoryDirector") -> tuple[int, tuple[str | None, str], bool] | None:
    """The call-out the overlay draws for the step in hand: (its step number, (key cap or None, what it
    says), the key drawn pressed: steps.key_pressed), or None. A ticked steering step whose mode was
    changed again before its burn shows its own call-out again, with its own number (steps.steering_lost)."""
    if d.tracker is None or d.scene is None or d.phase in ("failed", "leaving"):
        return None
    world = d.scene.world
    v = world.vessel
    objectives = list(d.flight.objectives)
    o = next((o for o in objectives if d.tracker.is_active(o)), None)
    if o is None:
        return None
    shown = steps.steering_lost(objectives, o, v) or o
    sites = getattr(getattr(d, "story", None), "sites", None)
    hint = callout_for(shown, v, crewed=d.crewed, lifted=d.liftoff_time is not None, world=world, sites=sites)
    if hint is None:
        return None
    own = shown.callout is not None or descent.plan(shown, sites) is not None
    pressed = hint[0] is not None and own and steps.key_pressed(shown, world, sites)
    return OBJ_FIRST_NUMBER + objectives.index(shown), hint, pressed


class Storm:
    """A dust storm whose front reaches a site when the story clock runs out. Pure geometry plus a
    particle system in the frame of the world it is on (metres from its centre)."""

    def __init__(self, body, site_angle: float) -> None:
        self.body = body
        self.site_angle = site_angle
        self.fraction = 1.0
        self.particles = ParticleSystem(int(STORM_DUST["capacity"]), seed=STORM_SEED)
        self._owed = 0.0
        self._warm = False

    @classmethod
    def for_story(cls, story, system) -> "Storm | None":
        site_name = STORM_SITES.get(story.id)
        site = story.sites.get(site_name) if site_name else None
        if site is None:
            return None
        try:
            body = system.get(site.body)
        except KeyError:
            return None
        return cls(body, site.angle)

    def front_angle(self, fraction: float | None = None) -> float:
        """World angle of the storm's leading edge: STORM_REACH_DEG away at a full clock, the site at 00:00."""
        f = self.fraction if fraction is None else max(0.0, min(1.0, fraction))
        return self.site_angle + STORM_SIDE * math.radians(STORM_REACH_DEG) * f

    def update(self, dt: float, sim_dt: float, clock, t: float) -> None:
        self.fraction = clock.fraction if getattr(clock, "total", 0.0) > 0.0 else 1.0
        if not self._warm:
            self._warm = True
            life = STORM_DUST["life"][1]
            self._emit(int(STORM_DUST["rate"] * life), prewarm=True)
        self._owed += STORM_DUST["rate"] * dt
        n = int(self._owed)
        if n > 0:
            self._owed -= n
            self._emit(n)
        self.particles.update(dt)

    def _emit(self, n: int, prewarm: bool = False) -> None:
        rng = self.particles.rng
        d = STORM_DUST
        front = self.front_angle()
        depth = math.radians(STORM_DEPTH_DEG)
        behind = rng.random(n) ** d["front_bias"] * depth            # most of the dust is in the wall
        ang = front + STORM_SIDE * behind
        h = rng.random(n) ** d["low_bias"] * STORM_HEIGHT_M
        r = np.array([self.body.surface_radius(float(a)) for a in ang]) + h
        x, y = r * np.cos(ang), r * np.sin(ang)
        drift = rng.uniform(d["drift"][0], d["drift"][1], n)          # along the ground, toward the site
        tx, ty = -np.sin(ang) * -STORM_SIDE, np.cos(ang) * -STORM_SIDE
        life = rng.uniform(d["life"][0], d["life"][1], n)
        size = rng.uniform(d["size"][0], d["size"][1], n)
        age = rng.uniform(0.0, 1.0, n) * life if prewarm else 0.0
        self.particles.emit(x, y, tx * drift, ty * drift, life, size, d["c0"], size_end=size * d["size"][2],
                            color_end=d["c1"], drag=d["drag"], additive=False, shape=SHAPE_PUFF,
                            fade_in=d["fade_in"], age=age)

    def draw(self, renderer, t: float) -> None:
        renderer.draw_particles(self.particles, origin=self.body.position_at(t))


class Overlay:
    """Draws a StoryDirector's flight overlay onto the UI surface."""

    def __init__(self, director: "StoryDirector") -> None:
        self.d = director
        self._taken: list[pygame.Rect] = []       # what this overlay drew this frame (call-outs keep clear)
        self._avoid: list[pygame.Rect] = []       # the HUD's edge pieces this frame (call-outs keep clear)
        self._lines: list[pygame.Rect] = []       # what a call-out's leader should not cross (the decals)
        self._reserved: list[pygame.Rect] = []    # what was passed to Hud.reserve last frame
        self._leader: tuple[int, int, int, int] | None = None    # the step's plate's leader this frame

    # ------------------------------------------------------------------ helpers
    @property
    def _app(self):
        """The App (its device and bindings decide the caps drawn); None for a stand-in run."""
        return getattr(getattr(self.d, "run", None), "app", None)

    def _screen(self, pen: kit.Pen, wx: float, wy: float) -> tuple[int, int]:
        sx, sy = self.d.scene.cam.camera.world_to_screen(wx, wy)
        return int(sx) // pen.k, int(sy) // pen.k

    def _on_screen(self, pen: kit.Pen, p: tuple[int, int], margin: int = 0) -> bool:
        return margin <= p[0] < pen.w - margin and margin <= p[1] < pen.h - margin

    def _vessel(self, pen: kit.Pen) -> tuple[int, int] | None:
        world = self.d.scene.world
        v = world.vessel
        if v.destroyed:
            return None
        p = self._screen(pen, *v.world_position(world.time))
        return p if self._on_screen(pen, p) else None

    def _site(self, pen: kit.Pen, site_name: str) -> tuple[int, int] | None:
        """A landing place on screen (None when it is off screen, or not in this world)."""
        p = self._site_point(pen, site_name)
        return p if p is not None and self._on_screen(pen, p, MARGIN) else None

    def _site_point(self, pen: kit.Pen, site_name: str) -> tuple[int, int] | None:
        """A landing place in logical screen pixels, on screen or off it (None when not in this world)."""
        site = self.d.story.sites.get(site_name)
        world = self.d.scene.world
        if site is None:
            return None
        try:
            body = world.system.get(site.body)
        except KeyError:
            return None
        bx, by = body.position_at(world.time)
        r = body.surface_radius(site.angle)
        return self._screen(pen, bx + r * math.cos(site.angle), by + r * math.sin(site.angle))

    # --------------------------------------------------------------------- draw
    def draw(self, ui: pygame.Surface) -> None:
        d = self.d
        if d.scene is None:
            return
        pen = kit.Pen(ui)
        hud = getattr(d.scene, "hud", None)
        self._avoid = self._hud_pieces(pen, hud)      # the HUD's own pieces on the edges (not what we reserved)
        self._landing_guide(pen)                      # behind decals and call-outs: beacon, zone, purple approach
        obj = self._objectives(pen)
        radio = self._radio(pen, obj) if not d.card_up else pygame.Rect(0, 0, 0, 0)   # the card speaks instead
        self._taken = [obj, radio]                    # call-outs keep clear of these
        self._lines = [r for r in (obj, radio) if r.w]     # ... and their leaders of these, where they can
        decals = story_plates.Keep(pen, self._lines)  # ... and where one cannot, it passes under them
        kept = len(self._taken)
        self._storm_map(pen)
        self._callouts(pen)
        if d.card_up:
            self._taken.append(self._card(pen))
        eruption_flight.draw_marks(self, pen)         # Marmalade's plate or edge tag (Warm Ground), after the rest
        decals.restore(self._taken[kept:])            # leaders under the decals; any plate drawn since stays on top
        if hud is not None and hasattr(hud, "occupied") and hasattr(hud, "reserve"):
            hud.reserve(self._taken)                  # toasts and the labels on the world keep clear of them too
            self._reserved = [pygame.Rect(r) for r in self._taken if r.w > 0 and r.h > 0]
        elif hud is not None and hasattr(hud, "reserve"):
            hud.reserve(self._taken)
            self._reserved = [pygame.Rect(r) for r in self._taken if r.w > 0 and r.h > 0]

    def _hud_pieces(self, pen: kit.Pen, hud) -> list[pygame.Rect]:
        """The HUD's pieces this frame (logical rects) that sit on a window edge: the clock column, the
        HIGH/LOW and warp decals, the strip, the jar, the key strip, a title card. Hud.occupied() also
        lists what this overlay reserved last frame (left out here) and the toasts (in the middle: they
        keep clear of the call-outs, not the other way round)."""
        if hud is None or not hasattr(hud, "occupied"):
            return []
        k = pen.k
        mine = {tuple(kit.rect_to_screen(r, k)) for r in self._reserved}
        out = []
        for r in hud.occupied():
            if tuple(r) in mine:
                continue
            lr = pygame.Rect(r.x // k, r.y // k, -(-r.right // k) - r.x // k, -(-r.bottom // k) - r.y // k)
            if lr.left <= HUD_EDGE_NEAR or lr.right >= pen.w - HUD_EDGE_NEAR or lr.bottom >= pen.h - HUD_EDGE_NEAR:
                out.append(lr)
        return out

    def _objectives(self, pen: kit.Pen) -> pygame.Rect:
        """The flight's objectives, numbered like decals, each with its tick box."""
        d = self.d
        if d.tracker is None:
            return pygame.Rect(MARGIN, MARGIN + TAG_H, 0, 0)
        face = fonts.pixel_face(1)
        label_w = OBJ_W_MAX - 2 * OBJ_PAD - kit.text_width("00 ") - kit.TICK - OBJ_PAD
        rows = []
        for i, o in enumerate(d.flight.objectives):
            rows.append((str(OBJ_FIRST_NUMBER + i), face.wrap(key_text.fill(self._app, o.label), label_w),
                         o.id in d.tracker.done,
                         d.tracker.is_active(o)))
        title = d.quest.title.upper()
        widest = max([kit.text_width(title)] + [kit.text_width(line) for r in rows for line in r[1]])
        w = min(OBJ_W_MAX, kit.text_width("00 ") + widest + OBJ_PAD + kit.TICK + 2 * OBJ_PAD)
        line_h = kit.CAP + OBJ_ROW_GAP
        h = OBJ_PAD + kit.CAP + OBJ_ROW_GAP + 2 + sum(len(r[1]) * line_h for r in rows) + OBJ_PAD - OBJ_ROW_GAP
        x, y = MARGIN, MARGIN + TAG_H
        pen.decal(x, y, w, h)
        pen.text(x + OBJ_PAD, y + OBJ_PAD, title, _role("decal_mark"))
        cy = y + OBJ_PAD + kit.CAP + OBJ_ROW_GAP + 2
        num_w = kit.text_width("00 ")
        for number, lines, done, active in rows:
            ink = _role("ink") if active or done else _role("ink_soft")
            pen.text(x + OBJ_PAD, cy, number, _role("decal_mark"))
            for j, line in enumerate(lines):
                pen.text(x + OBJ_PAD + num_w, cy + j * line_h, line, ink)
            pen.tick(x + w - OBJ_PAD - kit.TICK, cy, done, _role("ink"))
            cy += len(lines) * line_h
        return pygame.Rect(x, y, w, h)

    def _radio(self, pen: kit.Pen, obj: pygame.Rect) -> pygame.Rect:
        """The radio strip: ink, under the objectives, the speaker's name plate first. One line, or two
        in a narrow window. Returns the rect it covers."""
        line = self.d.radio.line
        if line is None:
            return pygame.Rect(0, 0, 0, 0)
        name = line.name.upper()
        name_w = kit.text_width(name) + RADIO_NAME_GAP if name else 0
        room = min(RADIO_W_MAX, pen.w - 2 * MARGIN) - 2 * RADIO_PAD_X - name_w
        lines = fonts.pixel_face(1).wrap(line.text, max(60, room))
        text_w = max(kit.text_width(s) for s in lines) - 1
        w = 2 * RADIO_PAD_X + name_w + text_w
        h = 2 * RADIO_PAD_Y + kit.CAP + (len(lines) - 1) * (kit.CAP + kit.READOUT_GAP)
        x = MARGIN
        y = (obj.bottom if obj.h else MARGIN + TAG_H) + RADIO_GAP
        pen.decal(x, y, w, h, fill=_role("ink"), edge=_role("ink_deep"))
        if name:
            pen.text(x + RADIO_PAD_X, y + RADIO_PAD_Y, name, _role("decal"))
        for i, s in enumerate(lines):
            pen.text(x + RADIO_PAD_X + name_w, y + RADIO_PAD_Y + i * (kit.CAP + kit.READOUT_GAP), s, _role("paper"))
        return pygame.Rect(x, y, w, h)

    def _callouts(self, pen: kit.Pen) -> None:
        """Call-outs for the step in hand: the key it needs (its own, or E, C, the throttle, steering:
        callout_for) pointing at the rocket, and where to land pointing at the place. One at a time.
        The open abort window is hot red."""
        d = self.d
        if d.tracker is None or d.phase in ("failed", "leaving"):
            return
        for o in d.flight.objectives:
            if not d.tracker.is_active(o):
                continue
            shown = step_callout(d)
            n, hint, pressed = shown if shown is not None else (0, None, False)
            if hint is not None and hint[0]:          # the key of the device in use (a pad's picture)
                hint = (input_device.swap_key(self._app, hint[0], "flight"), hint[1])
            if hint is not None:                      # ... and its words' key words
                hint = (hint[0], key_text.fill(self._app, hint[1]))
            target = self._vessel(pen)
            drawn = False
            self._leader = None
            if hint is not None and target is not None:
                drawn = True
                left = d.abort_left() if o.kind == "escape_fired" else None
                color = _role("hot") if left is not None else None
                size = callouts.plate_size(hint[0], hint[1])
                x, y = self._near(pen, target, size, pips=left is not None, leader=True)
                cx, cy = callouts.circle_centre(x, y)
                self._leader = (int(cx), int(cy), int(target[0]), int(target[1]))   # the place's keeps clear
                rect = callouts.draw_plate_callout(pen.dest, x, y, n, hint[0], hint[1], pen.k, target=target,
                                                   color=color, pressed=pressed)
                self._taken.append(rect)
                if left is not None:
                    self._pips(pen, rect.x + callouts.PLATE_PAD, rect.bottom + 2, left)
            if o.kind == "land_near" and o.site:
                self._site_callout(pen, o.site, target if drawn else None, lander=target)
            return

    def _site_distance_label(self, site_name: str, base_label: str) -> str:
        """Site name plus ground distance when meaningful ('The base · 1.4 km' or 'The base · 85 m')."""
        site = self.d.story.sites.get(site_name)
        world = self.d.scene.world
        v = world.vessel
        if site is None or v.destroyed or v.body.id != site.body:
            return base_label
        dist_m = abs(wrap_angle(v.up_angle() - site.angle)) * v.body.radius
        if dist_m < 10.0:
            return base_label
        if dist_m >= 1000.0:
            return f"{base_label} · {dist_m / 1000.0:.1f} km"
        return f"{base_label} · {dist_m:.0f} m"

    def _in_world_band(self, pen: kit.Pen, p: tuple[int, int]) -> bool:
        return 0 <= p[0] < pen.w and 0 <= p[1] < pen.h - GUIDE_STRIP_CLEAR

    def _draw_clipped_line(self, pen: kit.Pen, a: tuple[int, int], b: tuple[int, int], color,
                           dashed: bool = False, phase: int = 0) -> None:
        floor = pen.h - GUIDE_STRIP_CLEAR - 1
        if a[1] > floor and b[1] > floor:
            return
        if (a[0] < -64 and b[0] < -64) or (a[0] > pen.w + 64 and b[0] > pen.w + 64):
            return
        if (a[1] < -64 and b[1] < -64):
            return
        x0, y0, x1, y1 = a[0], a[1], b[0], b[1]
        if y0 > floor and y1 <= floor and y0 != y1:
            t = (floor - y0) / (y1 - y0)
            x0, y0 = int(round(x0 + (x1 - x0) * t)), floor
        elif y1 > floor and y0 <= floor and y1 != y0:
            t = (floor - y0) / (y1 - y0)
            x1, y1 = int(round(x0 + (x1 - x0) * t)), floor
        pen.line(x0, y0, x1, y1, color, dashed=dashed, phase=phase)

    def _draw_diamond(self, pen: kit.Pen, cx: int, cy: int, r: int, color) -> None:
        pts = ((cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy))
        for p, q in zip(pts, pts[1:] + pts[:1]):
            self._draw_clipped_line(pen, p, q, color)

    def _landing_guide(self, pen: kit.Pen) -> None:
        """Visual landing guidance for an active `land_near` objective:
        1. Dashed purple approach curve from low orbit down into the target site.
        2. Tall vertical beacon mast with a diamond head at the exact site coordinates.
        3. Curved ground zone + upright [ ] brackets showing the exact `±radius` safe strip.
        4. Live predicted trajectory touchdown mark on the surface (highlights when inside the zone).
        """
        d = self.d
        if d.tracker is None or d.phase in ("failed", "leaving"):
            return
        o = next((obj for obj in d.flight.objectives if d.tracker.is_active(obj)), None)
        if o is None or o.kind != "land_near" or not o.site:
            return
        site = d.story.sites.get(o.site)
        world = d.scene.world
        if site is None:
            return
        try:
            body = world.system.get(site.body)
        except KeyError:
            return
        bx, by = body.position_at(world.time)
        zoom = max(d.scene.cam.camera.zoom, 1e-6)
        purple = _role("guide_line")
        paper = _role("paper")
        ink = _role("ink_deep")

        def at(angle: float, radius: float) -> tuple[int, int]:
            return self._screen(pen, bx + radius * math.cos(angle), by + radius * math.sin(angle))

        v = world.vessel
        r_site = body.surface_radius(site.angle)

        # 1. Dashed purple ideal-descent guide arc (while airborne and approaching)
        if not v.destroyed and not v.landed and v.body.id == body.id:
            delta = wrap_angle(site.angle - v.up_angle())
            along_m = abs(delta) * body.radius
            if v.altitude() > GUIDE_MIN_ALT_M or along_m > max(o.radius, 40.0):
                rx, ry = v.x, v.y
                ang_mom = rx * v.vy - ry * v.vx
                side = 1.0 if ang_mom >= 0.0 else -1.0
                lead = math.radians(GUIDE_LEAD_DEG)
                in_corridor = (0.0 < side * delta <= lead) and v.altitude() < body.low_orbit_altitude * 0.92
                if in_corridor:
                    start_ang = v.up_angle()
                    span = side * delta
                    r_top = math.hypot(v.x, v.y)
                else:
                    top_alt = max(body.low_orbit_altitude, min(v.altitude(), body.low_orbit_altitude * 1.6))
                    r_top = body.radius + top_alt
                    start_ang = site.angle - side * lead
                    span = lead
                pts = []
                for i in range(GUIDE_SEGMENTS + 1):
                    s = i / GUIDE_SEGMENTS
                    ease = 0.5 * (1.0 - math.cos(math.pi * s))
                    r = r_top + (r_site - r_top) * (ease ** 1.35)
                    pts.append(at(start_ang + side * span * s, r))
                for j, (a, b) in enumerate(zip(pts, pts[1:])):
                    self._draw_clipped_line(pen, a, b, purple, dashed=True, phase=j)
                if not in_corridor:
                    # small entry tick where the descent corridor peels off orbit
                    gate_in = at(start_ang, r_top - max(8.0, 4.0 * pen.k / zoom))
                    gate_out = at(start_ang, r_top + max(8.0, 4.0 * pen.k / zoom))
                    self._draw_clipped_line(pen, gate_in, gate_out, purple)

        # 2. ±radius surface landing-zone arc and upright [ ] boundary posts
        if o.radius > 0.0:
            half_ang = o.radius / body.radius
            half_px = o.radius * zoom / pen.k
            if half_px >= ZONE_MIN_HALF_PX:
                arc_pts = []
                for i in range(ZONE_SEGMENTS + 1):
                    f = -1.0 + 2.0 * i / ZONE_SEGMENTS
                    ang = site.angle + f * half_ang
                    arc_pts.append(at(ang, body.surface_radius(ang)))
                for a, b in zip(arc_pts, arc_pts[1:]):
                    self._draw_clipped_line(pen, a, b, purple)
                post_m = ZONE_POST_PX * pen.k / zoom
                cap_ang = min(half_ang * 0.45, (ZONE_CAP_PX * pen.k / zoom) / body.radius)
                for sign in (-1.0, 1.0):
                    edge_ang = site.angle + sign * half_ang
                    r_edge = body.surface_radius(edge_ang)
                    foot = at(edge_ang, r_edge)
                    top_pt = at(edge_ang, r_edge + post_m)
                    inward = at(edge_ang - sign * cap_ang, r_edge + post_m)
                    self._draw_clipped_line(pen, foot, top_pt, paper)
                    self._draw_clipped_line(pen, top_pt, inward, paper)

        # 3. Tall vertical beacon mast rising straight out of the exact landing spot
        mast_m = min(body.radius * BEACON_MAX_BODY_SHARE, max(36.0, BEACON_MIN_PX * pen.k / zoom))
        foot_pt = at(site.angle, r_site)
        tip_pt = at(site.angle, r_site + mast_m)
        self._draw_clipped_line(pen, foot_pt, tip_pt, purple, dashed=True)
        if self._in_world_band(pen, tip_pt):
            self._draw_diamond(pen, tip_pt[0], tip_pt[1], BEACON_HEAD_R, ink)
            self._draw_diamond(pen, tip_pt[0], tip_pt[1], BEACON_HEAD_R - 1, purple)
        if self._in_world_band(pen, foot_pt):
            pen.cross(foot_pt[0], foot_pt[1], paper)

        # 4. Live predicted trajectory touchdown marker on the body's surface
        if not v.destroyed and not v.landed and hasattr(world, "predict"):
            for patch in world.predict():
                if patch.body_id != body.id:
                    continue
                if patch.end == "impact" and patch.end_point is not None:
                    ex, ey = patch.end_point
                    imp_ang = math.atan2(ey, ex)
                    err_m = abs(wrap_angle(imp_ang - site.angle)) * body.radius
                    on_zone = o.radius > 0.0 and err_m <= o.radius
                    ip = self._screen(pen, bx + ex, by + ey)
                    if self._in_world_band(pen, ip):
                        r = IMPACT_MARK_R
                        col = paper if on_zone else purple
                        self._draw_clipped_line(pen, (ip[0] - r, ip[1] - r), (ip[0] + r, ip[1] + r), col)
                        self._draw_clipped_line(pen, (ip[0] - r, ip[1] + r), (ip[0] + r, ip[1] - r), col)
                        if on_zone:
                            self._draw_diamond(pen, ip[0], ip[1], r + 2, purple)
                break

    def _site_callout(self, pen: kit.Pen, site_name: str, vessel: tuple[int, int] | None,
                      lander: tuple[int, int] | None = None) -> None:
        """Where to land: a label on a paper plate with its leader (no step number: the vessel's call-out
        has it) and live ground distance. Off screen, an edge tag points the way, so a landing short of
        the place can hop over. Beside the vessel's own call-out, close up, the plate stays out of the way
        (the surface beacon and brackets remain); on the map it always shows. It goes on the far side of the
        place from the `lander` (on screen), its leader clear of the lander and of the lander's own leader."""
        point = self._site_point(pen, site_name)
        if point is None:
            return
        base_name = text.SITE_NAMES.get(site_name, site_name)
        label = self._site_distance_label(site_name, base_name)
        if not self._on_screen(pen, point, MARGIN):
            rect = self._edge_tag(pen, point, label.upper(), _role("paper"))
            if rect is not None:
                self._taken.append(rect)
            return
        close = vessel is not None and abs(point[0] - vessel[0]) + abs(point[1] - vessel[1]) <= SITE_CLOSE_PX
        if close and not self.d.scene.cam.map_mode:
            return
        side, above, below = SITE_PLATE_PAD
        w, h = kit.text_width(label) - 1 + 2 * side, above + kit.CAP + below
        lines = self._lines
        if lander is not None:
            self._lines = lines + [story_plates.lander_box(lander)]
        x, y = self._near(pen, point, (w, h), left=story_plates.site_left(point, lander), leader=True, edge=True,
                          cross=[self._leader] if self._leader is not None else [])
        self._lines = lines
        plate = pygame.Rect(x, y, w, h)
        sx, sy = story_plates.edge_start(x, y, (w, h), point)
        ex, ey = story_plates.stop_above((sx, sy), point, pen.h - GUIDE_STRIP_CLEAR - 1)   # not into the strip
        if abs(ex - sx) + abs(ey - sy) > kit.ARROW_LEN + 2:
            callouts.draw_cased_arrow(pen.dest, sx, sy, ex, ey, pen.k)
        callouts.draw_plate_text(pen.dest, x + side, y + above, label, pen.k)
        self._taken.append(plate)

    def _near(self, pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], left: bool = False,
              pips: bool = False, leader: bool = False, edge: bool = False, cross=()) -> tuple[int, int]:
        """Where a call-out's plate (``size``) goes for a target: up and to the right of it (left of it with
        `left`), else below it, then those spots moved further away (CALLOUT_STEPS), kept clear of the decals
        already drawn, the HUD's edge pieces, the top row, the strip and the edges. With `leader`, a spot
        whose leader crosses no decal (nor a leader in `cross`) comes first: from the circled number, or from
        the plate's nearest edge (`edge`: a label plate). If nothing is clear, the spot that covers least."""
        dx, dy = CALLOUT_OFFSET
        w, h = size[0], size[1] + (PIP_ROOM if pips else 0)
        sides = (-1, 1) if left else (1, -1)
        blocks = [r for r in self._taken + self._avoid if r.w and r.h]
        spots = []
        for step in CALLOUT_STEPS:
            for up in (True, False):
                for side in sides:
                    x = target[0] - dx - w if side < 0 else target[0] + dx
                    x = max(MARGIN, min(pen.w - w - MARGIN, x))
                    y = target[1] + dy - step * (h + 2) if up else target[1] - dy - h + step * (h + 2)
                    y = max(CALLOUT_TOP, min(pen.h - CALLOUT_BOTTOM, y))
                    if (x, y) not in spots:
                        spots.append((x, y))
        clear = [(x, y) for x, y in spots if pygame.Rect(x, y, w, h).collidelist(blocks) < 0]
        if clear:
            if leader:
                for x, y in clear:
                    cx, cy = story_plates.edge_start(x, y, (w, h), target) if edge else callouts.circle_centre(x, y)
                    seg = (int(cx), int(cy), int(target[0]), int(target[1]))
                    if not any(r.clipline(*seg) for r in self._lines) and \
                            not any(story_plates.crosses(seg, c) for c in cross):
                        return x, y
            return clear[0]

        def covered(spot: tuple[int, int]) -> int:
            box = pygame.Rect(spot[0], spot[1], w, h)
            return sum(box.clip(r).w * box.clip(r).h for r in blocks)
        return min(spots, key=covered)

    def _pips(self, pen: kit.Pen, x: int, y: int, left: float) -> None:
        window = self.d.abort_objective.deadline if self.d.abort_objective is not None else 0.0
        count = int(math.ceil(window - 1e-9))
        lit = int(math.ceil(left - 1e-9))
        for i in range(count):
            fill = _role("hot") if i < lit else _role("paper")
            pen.decal(x + i * (PIP + PIP_GAP), y, PIP, PIP, fill=fill, edge=_role("hot_dark"), notch=False)

    def _card(self, pen: kit.Pen) -> pygame.Rect:
        """The hint card after a failure: what to try, and the keys (fly again; go on without it)."""
        d = self.d
        face = fonts.pixel_face(1)
        hint = key_text.fill(self._app, d.fail_hint)       # its key words, for the device in use
        lines = face.wrap(hint, CARD_W - 2 * CARD_PAD_X)
        keys = [(RETRY_KEY_CAP, text.RETRY_LABEL)]
        if d.beat.skippable:
            keys.append((SKIP_KEY_CAP, text.SKIP_LABEL))
        elif getattr(d, "climb", None) is not None and d.climb.offered():     # the crew fly it (story_climb.py)
            keys.append((SKIP_KEY_CAP, d.climb.offer_label()))
        keys = input_device.swap_caps(self._app, keys, "story_hint")      # the device in use
        auto = d.fail_reason in AUTO_RETRY_REASONS
        caps = [kit.keycap(cap, pen.k).get_width() // pen.k for cap, _ in keys]
        row_w = sum(c + CARD_KEY_GAP + kit.text_width(label) for c, (_, label) in zip(caps, keys))
        row_w += CARD_KEYS_GAP * (len(keys) - 1) + (CARD_KEYS_GAP + CARD_BAR_W if auto else 0)
        w = min(pen.w - 2 * MARGIN, max(CARD_W, row_w + 2 * CARD_PAD_X))
        lines = fonts.pixel_face(1).wrap(hint, w - 2 * CARD_PAD_X)
        line_h = kit.CAP + kit.READOUT_GAP
        h = CARD_PAD + kit.SMALL + 6 + len(lines) * line_h + 4 + kit.KEY_H + CARD_PAD + 4
        x = (pen.w - w) // 2
        y = pen.h - CARD_ABOVE_STRIP - h
        ink = _role("ink")
        pen.sheet(x, y, w, h)
        pen.stencil(x + CARD_PAD_X, y + CARD_PAD, d.quest.title, kit.SMALL, ink)
        ty = y + CARD_PAD + kit.SMALL + 6
        for i, s in enumerate(lines):
            pen.text(x + CARD_PAD_X, ty + i * line_h, s, ink)
        ky = ty + len(lines) * line_h + 4
        kx = x + CARD_PAD_X
        for cap, label in keys:
            r = pen.keycap(kx, ky, cap, ink)
            t = pen.text(r.right + CARD_KEY_GAP, ky + (kit.KEY_H - kit.CAP) // 2, label, ink)
            kx = t.right + CARD_KEYS_GAP
        if auto:                                      # the countdown to trying again by itself: full as the card shows
            frac = auto_retry_left(d.fail_reason, d.timer)
            pen.hazard_bar(x + w - CARD_PAD_X - CARD_BAR_W, ky + 3, CARD_BAR_W, kit.KEY_H - 6, frac)
        return pygame.Rect(x, y, w, h)

    def _storm_map(self, pen: kit.Pen) -> None:
        """The storm as marks. On the map (the world small on screen): its band in lines, solid where it is
        now, dashed the way it is coming, a cross at the site and its name. Close up, while the dust itself
        is off screen: a hazard tag at the edge of the view, its arrow pointing the way it is coming from."""
        storm = self.d.storm
        if storm is None:
            return
        world = self.d.scene.world
        body = storm.body
        bx, by = body.position_at(world.time)
        cx, cy = self._screen(pen, bx, by)
        front = storm.front_angle()
        top = body.radius + STORM_HEIGHT_M
        label = text.CLOCK_OUT_LABELS.get(self.d.story.id, "")

        def at(angle: float, radius: float) -> tuple[int, int]:
            return self._screen(pen, bx + radius * math.cos(angle), by + radius * math.sin(angle))

        if body.radius * self.d.scene.cam.camera.zoom / pen.k >= STORM_MAP_PX:
            rect = self._edge_tag(pen, at(front, body.radius + STORM_HEIGHT_M * STORM_TAG_HEIGHT), label,
                                  _role("hazard"))
            if rect is not None:
                self._taken.append(rect)
            return
        hazard = _role("hazard")
        steps = 24
        depth = math.radians(STORM_DEPTH_DEG) * STORM_SIDE
        for frac in STORM_MAP_BANDS:
            radius = body.radius + STORM_HEIGHT_M * frac
            pts = [at(front + depth * i / steps, radius) for i in range(steps + 1)]
            for a, b in zip(pts, pts[1:]):
                pen.line(a[0], a[1], b[0], b[1], hazard)
        gap = wrap_angle(front - storm.site_angle)
        if abs(gap) > 1e-3:
            pts = [at(storm.site_angle + gap * i / steps, top) for i in range(steps + 1)]
            for j, (a, b) in enumerate(zip(pts, pts[1:])):
                pen.line(a[0], a[1], b[0], b[1], hazard, dashed=True, phase=j)
        sx, sy = at(storm.site_angle, body.radius)
        pen.cross(sx, sy, _role("sky_ink"))
        mid = front + depth / 2.0                     # the label hangs off the middle of the band
        fx, fy = at(mid, top)
        ox, oy = fx - cx, fy - cy
        dist = max(1.0, math.hypot(ox, oy))
        lx, ly = int(fx + ox / dist * STORM_LEADER), int(fy + oy / dist * STORM_LEADER)
        pen.line(fx, fy, lx, ly, hazard)
        w, h = kit.text_width(label) - 1 + 2 * STORM_TAG_PAD, kit.CAP + 2 * STORM_TAG_PAD
        tx = lx if ox >= 0 else lx - w
        ty = ly - h // 2 if abs(ox) >= abs(oy) else (ly if oy >= 0 else ly - h)
        pen.decal(tx, ty, w, h, fill=hazard, edge=_role("ink"))
        pen.text(tx + STORM_TAG_PAD, ty + STORM_TAG_PAD, label, _role("ink"))

    def _edge_tag(self, pen: kit.Pen, front: tuple[int, int], label: str, fill) -> pygame.Rect | None:
        """A decal at the edge of the view, its arrow pointing at something off screen (the storm's front
        in hazard, the landing place in paper). Kept clear of the tags already drawn. Returns its rect, or
        None when the thing is on screen."""
        left, right = MARGIN, pen.w - MARGIN
        top, bottom = CALLOUT_TOP, pen.h - STORM_TAG_BOTTOM
        if left <= front[0] <= right and top <= front[1] <= bottom:
            return None                               # on screen: it shows itself
        cx, cy = pen.w / 2.0, (top + bottom) / 2.0
        dx, dy = front[0] - cx, front[1] - cy
        scale = min((right - cx) / dx if dx > 0 else (left - cx) / dx if dx < 0 else math.inf,
                    (bottom - cy) / dy if dy > 0 else (top - cy) / dy if dy < 0 else math.inf)
        ex, ey = cx + dx * scale, cy + dy * scale     # where the line to the storm leaves the view
        box = 2 * kit.ARROW_LEN + 1                   # the arrowhead inside the tag, pointing at the storm
        w = kit.text_width(label) - 1 + 3 * STORM_TAG_PAD + box
        h = kit.CAP + 2 * STORM_TAG_PAD
        dist = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        x = int(max(left, min(right - w, ex - w / 2 - ux * w / 2)))
        y = int(max(top, min(bottom - h, ey - h / 2 - uy * h / 2)))
        along_x = abs(ux) < abs(uy)                   # on the top or bottom edge: step sideways, else up or down
        for step in (0, 1, -1, 2, -2):
            nx = int(max(left, min(right - w, x + step * (w + 2)))) if along_x else x
            ny = y if along_x else int(max(top, min(bottom - h, y + step * (h + 2))))
            if not any(pygame.Rect(nx, ny, w, h).colliderect(r) for r in self._taken if r.w):
                x, y = nx, ny
                break
        ink = _role("ink")
        pen.decal(x, y, w, h, fill=fill, edge=ink)
        pen.text(x + STORM_TAG_PAD, y + STORM_TAG_PAD, label, ink)
        ax, ay = (math.copysign(1.0, ux), 0.0) if abs(ux) >= abs(uy) else (0.0, math.copysign(1.0, uy))
        step = int(round(math.atan2(ay, ax) / math.tau * kit.ARROW_STEPS)) % kit.ARROW_STEPS   # square to the edge
        tip_x = int(round(x + w - STORM_TAG_PAD - box / 2 + ax * kit.ARROW_LEN / 2))
        tip_y = int(round(y + h / 2 + ay * kit.ARROW_LEN / 2))
        pen.blit(kit.arrowhead(step, pen.k, ink), tip_x - kit.ARROW_LEN, tip_y - kit.ARROW_LEN)
        return pygame.Rect(x, y, w, h)
