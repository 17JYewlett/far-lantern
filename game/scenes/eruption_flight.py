"""Marmalade in a story flight: the story director's hooks, and her plate and edge tag on the overlay.

    flight = attach(director, scene)   # None for a story without her (eruption.VOLCANO_SITES); her cone is
                                       # drawn beside the camp's base, behind the rocket (SpriteCache.beside)
    flight.update(dt)                  # every frame, in every phase: she keeps erupting while the flight holds
    hold = flight.clock_out(hold, short)   # the clock out: a low lander pulls up through the hold (PullUp), one on
                                       # the ground stays put with its engine off (stay_put)
    flight.draw(renderer)              # her particles over the world (the director's draw_world)
    draw_marks(overlay, pen)           # her plate, or an edge tag pointing at her (story_overlay.Overlay.draw)
    draw_box_plate(dest, k, target, bounds, blocks)   # her plate on the story picker's box art (menu.py)

She follows the story clock (eruption.Marmalade.follow). On the frame it runs
out she wakes, and what the flight does then depends on who is flying:

    the descent (LOUD_QUESTS)   the camera is knocked, the ground quakes (ScreenFeel.quake: as strong from
                                orbit as close up), a warm flash, the title MARMALADE / is awake, her rumble;
                                the director holds the flight OUT_HOLD_BY_STORY_S (7 s) before the cut, so
                                all of it is seen. The pilot's hands are off in the hold, so a lander in the
                                air on its way down pulls up by itself (PullUp, as Lark asks) and climbs
                                away: it never comes down in the hold. One whose tank cannot lift it clear
                                gets the director's short hold (OUT_HOLD_S). One touching the ground or standing
                                on it stays put, as Lark says ("Engine off"): its engine is cut and its steering
                                help holds the nose up (stay_put), so it never lifts or tips in the hold
    the climb (any other)       she erupts behind the pilot with no knock, no shake, no flash and no title
                                (the pilot is flying), and without the first blast, whose tall jet would
                                hide a rocket climbing past her; a quieter rumble, and her tag turns hot

Her plate: "MARMALADE" on a paper plate with a leader to her caldera, once she
is far enough from the camp on screen to read apart from it (PLATE_APART), or
whenever she erupts (its words in the hot red then: she is burning now); not
once the climb has lifted off (the step's call-out has the pilot's eye). Off
screen, a tag at the edge of the view points at her (paper, or hot once
she erupts, like the storm's tag on Red Dust). Words: text.MARMALADE_*.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from game.content.story import text
from game.scenes import eruption, io_volcano, story_plates
from game.ui import callouts, kit

if TYPE_CHECKING:
    from game.scenes.story_director import StoryDirector

# --------------------------------------------------------------------------
# Tuning
# --------------------------------------------------------------------------
LOUD_QUESTS = frozenset({"io_down"})   # flights where her waking knocks the camera (the pilot is not landed yet:
                                        # the flight ends there, ending_sheltered). The climb is never one
WAKE_KICK = 0.6                # the camera knock (ScreenFeel.kick: fades with the zoom) ...
WAKE_QUAKE = 1.0               # ... the ground's shake (ScreenFeel.quake: does not) ...
WAKE_FLASH = 0.38              # ... and the warm flash
RUMBLE_VOLUME = 1.0            # her rumble in a loud flight ...
QUIET_RUMBLE_VOLUME = 0.55     # ... and on the climb
# The pull-up: the clock out in a loud flight while the lander is airborne and its path dips under the low orbit.
# The pilot's hands are off in the hold, so it pulls up by itself, as Lark asks ("Pull up, pilot"). Measured
# 2026-12-01 through the real scene (scratch probe): from 3 to 40 m above the ground, sinking 1 to 6 m/s,
# sliding 0 or 4 m/s either way, with the descent's whole tank (12 %) and with 3 % (12 m/s): no touchdown, no lost
# part, no crash in the hold (two 3 % starts get the short hold). With 2 % two starts in 45, and with 1 % (4 m/s)
# twelve, cannot be saved: they set down inside the short hold, softly and upright, nothing lost.
PULL_UP_CLIMB_MS = 5.0         # it climbs at this (vertical m/s). On Io's 1 m/s^2 that coasts on up for 10 s more if
                               # the tank runs dry, so once climbing it stays up through any hold
PULL_UP_GAIN = 3.0             # 1/s: how hard the throttle closes the gap to that climb
PULL_UP_LEAN_FROM_M = 10.0     # climbing, this high above the ground: the nose leans the way it was going round ...
PULL_UP_LEAN_PER_M = 1.5       # ... this many degrees a metre higher ...
PULL_UP_LEAN_DEG = 25.0        # ... at most: it climbs away along its orbit
PULL_UP_TILT_MIN = 0.3         # the nose further from straight up than this (cosine): no throttle until it turns
PULL_UP_MARGIN_MS = 1.0        # the long hold when its delta-v covers its fall, a climb that coasts on past the hold,
                               # and this; else the hold is the director's OUT_HOLD_S (3.5 s): it climbs all the same
                               # while the tank lasts and coasts on up (hovering instead kept it up for less time)
PULL_UP_DRIFT_COST = 0.5       # ... and this much a m/s of sideways drift (its nose starts along its retrograde, so the
                               # first of the burn goes sideways: 1 % of a tank, 4 m/s sideways, ran dry and set down)
STAY_PUT_STEERING = "up"       # the clock out with the lander on the ground: its steering help (the nose straight up;
                               # on its legs the sim lets go, so it settles onto them). RETRO, as the descent flies,
                               # turned it nose-down on a bounce: 4 % of throttle at the touch cartwheeled it twice
PLATE_APART = 40               # logical px: her plate shows once she is this far from the camp on screen
PLATE_PAD = (4, 3, 4)          # her plate: sides, above its capitals, below them (the camp's plate's)
TAG_PAD = 3                    # inside her edge tag
TAG_BOTTOM = 58                # the edge tag stays this far above the window's bottom (the strip)
TITLE_CLEAR_UP = 2.0           # erupting, the title card keeps off her cone and the column over it up to this many
                               # times her height above her foot (her_box: at 1024x576 the title stood on her) ...
TITLE_CLEAR_PX = 12            # ... and at least this many logical px round her caldera (she is small zoomed out)


def attach(director: "StoryDirector", scene) -> "EruptionFlight | None":
    """Marmalade for this story flight (None for a story without her). Her cone joins what stands beside the
    camp's base in the scene's sprite cache, so it is drawn with the base, behind the rocket."""
    story = director.story
    m = eruption.Marmalade.for_story(story.id, story.sites, scene.world.system)
    if m is None:
        return None
    m.warm()                                          # her pictures baked as the flight opens, not as she wakes
    flight = EruptionFlight(director, scene, m)
    beside = story.sites.get(eruption.NEXT_TO.get(story.id, ""))
    if beside is not None and hasattr(scene, "sprites"):
        scene.sprites.beside.setdefault((beside.body, beside.angle), []).append(flight.draw_cone)
    return flight


class EruptionFlight:
    """Marmalade during one story flight: she follows the clock, and her waking is felt (or not)."""

    def __init__(self, director: "StoryDirector", scene, volcano: "eruption.Marmalade") -> None:
        self.director = director
        self.scene = scene
        self.volcano = volcano
        self.loud = director.quest.id in LOUD_QUESTS
        volcano.quiet = not self.loud          # on the climb, no first blast: its tall jet would hide the rocket
        clock = director.state.clock
        if clock.out:                          # (a flight that opens after 00:00: she has been going a while)
            volcano.wake(forward_s=eruption.FORWARD_ON_OPEN_S, blast=self.loud)
        else:
            volcano.follow(clock)

    def update(self, dt: float) -> None:
        if self.volcano.follow(self.director.state.clock):
            self._woke()
        cam = getattr(self.scene, "cam", None)
        zoom = cam.camera.zoom if cam is not None else None
        self.volcano.update(dt, zoom)

    def _woke(self) -> None:
        """00:00: she erupts. Felt in the descent; on the climb only heard."""
        scene = self.scene
        audio = getattr(scene, "audio", None)
        if not self.loud:
            if audio is not None:
                audio.play("rumble", QUIET_RUMBLE_VOLUME)
            return
        feel = getattr(scene, "feel", None)
        if feel is not None:
            feel.kick(WAKE_KICK)
            feel.quake(WAKE_QUAKE)
            feel.flash_to(WAKE_FLASH)
            feel.show_title(text.MARMALADE_TITLE, text.MARMALADE_TITLE_SUB)
        if audio is not None:
            audio.play("rumble", RUMBLE_VOLUME)

    def clock_out(self, hold: float, short: float) -> float:
        """The clock ran out mid-flight and the director holds the flight `hold` seconds before the cut. In a
        loud flight an airborne lander whose path dips under the low orbit pulls up and climbs away through the
        hold (PullUp: the pilot's hands are off then), and one touching the ground or standing on it stays put
        with its engine off, as Lark says (stay_put). Returns the hold to use: `short` when its tank cannot
        lift it clear (PullUp.can_climb), so a lander that will come down anyway is not watched coming down."""
        scene = self.scene
        world = scene.world
        if not self.loud:
            return hold
        if on_the_ground(world):
            stay_put(scene)
            return hold
        if not needs_pull_up(world):
            return hold
        world.set_warp(0)                             # the hold is seen at 1x (and the pull-up flown at it)
        clear = PullUp.can_climb(world, hold)
        scene.autopilot = PullUp(world)               # the flight scene flies it, and its throttle follows
        return hold if clear else min(hold, short)

    def draw_cone(self, renderer, system, t: float, zoom: float, shade: float) -> None:
        self.volcano.draw_cone(renderer, self.scene.sprites, system, t, shade)

    def draw(self, renderer) -> None:
        self.volcano.draw(renderer, self.scene.world.time)


def on_the_ground(world) -> bool:
    """Is the lander, in one piece, touching the ground or standing on it (where a Trigger with airborne=False
    plays: Lark's "Stay put, pilot. Engine off.")?"""
    v = world.vessel
    return not v.destroyed and (v.landed or v.in_contact)


def stay_put(scene) -> None:
    """Lark's "Stay put, pilot. Engine off." for a lander on the ground as she wakes: the engine cut (the pilot's
    hands are off through the hold, so it stays cut) and the steering help on STAY_PUT_STEERING, so a leg's
    bounce turns the nose up, never over: it stands where it touched down until the cut. A landing autopilot
    (a scripted run's) lets go too."""
    world = scene.world
    v = world.vessel
    scene.autopilot = None
    scene.throttle = 0.0
    v.input_throttle = 0.0
    v.sas_mode = STAY_PUT_STEERING
    world.set_warp(0)


def needs_pull_up(world) -> bool:
    """Is the lander airborne (off the ground, in one piece) on a path that dips under its world's low orbit
    (falling toward the ground, or on its way down)? One standing on the ground, in its orbit or leaving the
    world's pull is left as it is."""
    v = world.vessel
    if v.destroyed or v.landed or v.in_contact:
        return False
    o = world.orbit()
    return bool(o.closed) and o.rp - v.body.radius < v.body.low_orbit_altitude


class PullUp:
    """The lander's own pull-up, flown through the vessel's inputs like the sim's autopilots (game/sim/autopilot.py):
    the nose straight up and the throttle holding a steady climb (PULL_UP_CLIMB_MS), then, high enough, a lean
    the way it was going round, so it climbs away along its orbit. A tank that runs dry first leaves it coasting
    on up, or falling back (can_climb says which, for the hold). `done` once it is wrecked (failed) or dry."""

    def __init__(self, world) -> None:
        self.world = world
        self.done = False
        self.failed = False
        self.sign = 1.0 if world.vessel.tangential_speed() >= 0.0 else -1.0

    @staticmethod
    def can_climb(world, hold: float) -> bool:
        """Can its tank stop the fall and keep it off the ground for `hold` seconds? Its delta-v must cover the
        fall, a climb that coasts on (Io's pull) until the hold is over, from this high, and PULL_UP_MARGIN_MS."""
        v = world.vessel
        r = v.radius()
        g = v.body.mu / (r * r) if r > 0.0 else 0.0
        t = max(hold, 1e-6)
        stay = max(0.0, 0.5 * g * t - max(0.0, v.altitude()) / t)
        drift = PULL_UP_DRIFT_COST * abs(v.tangential_speed())     # (the nose starts along its retrograde)
        need = max(0.0, -v.vertical_speed()) + stay + drift + PULL_UP_MARGIN_MS
        return v.delta_v_left() >= need

    def update(self, dt: float) -> None:
        if self.done:
            return
        v = self.world.vessel
        if v.destroyed:
            v.input_throttle = 0.0
            self.done = self.failed = True
            return
        up = v.up_angle()
        vs = v.vertical_speed()
        h = v.altitude()
        lean = 0.0
        if vs >= 0.5 * PULL_UP_CLIMB_MS and h > PULL_UP_LEAN_FROM_M:
            lean = math.radians(min(PULL_UP_LEAN_DEG, PULL_UP_LEAN_PER_M * (h - PULL_UP_LEAN_FROM_M)))
        v.sas_mode = "hold"
        v.hold_angle = up + self.sign * lean
        accel = v.max_thrust / v.mass if v.mass > 0.0 else 0.0
        upward = math.cos(math.remainder(v.angle - up, 2.0 * math.pi))
        if accel <= 0.0 or v.delta_v_left() <= 0.0:
            v.input_throttle = 0.0
            self.done = True                          # dry: it coasts on (up, once it is climbing)
            return
        if upward < PULL_UP_TILT_MIN:
            v.input_throttle = 0.0                    # turn the nose first: thrust now would push it sideways
            return
        r = v.radius()
        g = v.body.mu / (r * r)
        want = g + PULL_UP_GAIN * (PULL_UP_CLIMB_MS - vs)
        v.input_throttle = max(0.0, min(1.0, want / (accel * upward)))


# ==========================================================================
# Her plate and edge tag (drawn by story_overlay.Overlay, on the kit's grid)
# ==========================================================================
def draw_marks(overlay, pen: kit.Pen) -> None:
    """Her plate beside her, or a tag at the edge of the view pointing at her. What it draws joins the
    overlay's taken rects (reserved on the HUD with the rest)."""
    from game.scenes import story_overlay as so
    d = overlay.d
    flight = getattr(d, "eruption", None)
    if flight is None or d.scene is None:
        return
    m = flight.volcano
    world = d.scene.world
    point = overlay._screen(pen, *m.caldera_point(world.time))
    _keep_title_off(d.scene, her_box(overlay, pen, m, world) if m.awake else None)
    label = text.MARMALADE_NAME.upper()
    if not overlay._on_screen(pen, point, so.MARGIN):
        rect = _edge_tag(overlay, pen, point, label, m.awake)
        if rect is not None:
            overlay._taken.append(rect)
        return
    if not flight.loud and d.liftoff_time is not None:
        return                                        # climbing: the pilot's view is the step's call-out's
    camp = overlay._site_point(pen, eruption.NEXT_TO.get(d.story.id, ""))
    if not m.awake and camp is not None and abs(camp[0] - point[0]) + abs(camp[1] - point[1]) < PLATE_APART:
        return                                        # zoomed out: too close to the camp to read apart
    w, h = plate_size()
    away_left = camp is None or point[0] <= camp[0]   # her plate on her far side from the camp: leaders never cross
    x, y = _spot(overlay, pen, point, (w, h), away_left)
    plate = pygame.Rect(x, y, w, h)
    draw_plate(pen.dest, pen.k, plate, point, hot=m.awake)
    overlay._taken.append(plate)


def her_box(overlay, pen: kit.Pen, m: "eruption.Marmalade", world) -> pygame.Rect | None:
    """Her on screen, logical: her cone (io_volcano.CONE_M wide), the column over it up to TITLE_CLEAR_UP times
    her height above her foot, and at least TITLE_CLEAR_PX round her caldera; clipped to the window. None when
    none of it is on screen. The HUD's title card keeps off it while she erupts (Hud.keep_title_off)."""
    half, tall = io_volcano.CONE_M[0] / 2.0, io_volcano.CONE_M[1] * TITLE_CLEAR_UP
    (fx, fy), (ux, uy) = m.ground_point(world.time), m.up
    corners = [overlay._screen(pen, fx + s * half * -uy + up * ux, fy + s * half * ux + up * uy)
               for s in (-1.0, 1.0) for up in (0.0, tall)]
    cx, cy = overlay._screen(pen, *m.caldera_point(world.time))
    p = TITLE_CLEAR_PX
    box = pygame.Rect(cx - p, cy - p, 2 * p + 1, 2 * p + 1)
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    box.union_ip(pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    box = box.clip(pygame.Rect(0, 0, pen.w, pen.h))
    return box if box.w > 0 and box.h > 0 else None


def _keep_title_off(scene, box: pygame.Rect | None) -> None:
    """Tell the HUD where she is this frame, so its title card ("MARMALADE is awake") never covers her (an
    empty list when she is not erupting on screen). A HUD without Hud.keep_title_off is left alone."""
    keep = getattr(getattr(scene, "hud", None), "keep_title_off", None)
    if keep is not None:
        keep([box] if box is not None else [])


def plate_size() -> tuple[int, int]:
    """Her plate's logical size: MARMALADE in the pixel face, PLATE_PAD round it."""
    side, above, below = PLATE_PAD
    return kit.text_width(text.MARMALADE_NAME.upper()) - 1 + 2 * side, above + kit.CAP + below


def draw_plate(dest: pygame.Surface, k: int, plate: pygame.Rect, target: tuple[int, int], hot: bool = False) -> None:
    """Her plate at `plate` (logical, plate_size), a cased leader from its nearest edge to `target` (her caldera)
    when that is far enough off to need one; its words in the hot red while she erupts (`hot`)."""
    side, above, _ = PLATE_PAD
    sx = max(plate.left, min(plate.right - 1, target[0]))
    sy = max(plate.top, min(plate.bottom - 1, target[1]))
    if abs(target[0] - sx) + abs(target[1] - sy) > kit.ARROW_LEN + 2:
        callouts.draw_cased_arrow(dest, sx, sy, target[0], target[1], k)
    callouts.draw_plate_text(dest, plate.x + side, plate.y + above, text.MARMALADE_NAME.upper(), k,
                             ink=kit.role("hot") if hot else None)


def draw_box_plate(dest: pygame.Surface, k: int, target: tuple[int, int], bounds: pygame.Rect,
                   blocks: list[pygame.Rect], away_left: bool = True) -> pygame.Rect | None:
    """Her plate on a picture that is not a flight (the story picker's box art, game/scenes/menu.py): beside her
    caldera `target` (logical), on her far side from the camp (`away_left`) and above it, further up step by step,
    then on the other side; inside `bounds` and clear of `blocks`. Returns the plate's rect, or None (nothing
    drawn) when she is outside `bounds` or no spot is clear."""
    from game.scenes import story_overlay as so
    if not bounds.collidepoint(target):
        return None
    w, h = plate_size()
    dx, dy = so.CALLOUT_OFFSET
    for left in (away_left, not away_left):
        for step in so.CALLOUT_STEPS:
            x = target[0] - dx - w if left else target[0] + dx
            plate = pygame.Rect(x, target[1] + dy - step * (h + 2), w, h)
            if bounds.contains(plate) and plate.collidelist(blocks) < 0:
                draw_plate(dest, k, plate, target)
                return plate
    return None


def _spot(overlay, pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], left: bool) -> tuple[int, int]:
    """Where her plate goes: on one side of her only (above, then below, further out step by step), clear
    of what the overlay has drawn and the HUD's edge pieces (the title card among them), the first whose
    leader to her crosses none of them either; else the first clear; failing that, the overlay's own choice."""
    from game.scenes import story_overlay as so
    dx, dy = so.CALLOUT_OFFSET
    w, h = size
    blocks = [r for r in overlay._taken + overlay._avoid if r.w and r.h]
    clear = []
    for step in so.CALLOUT_STEPS:
        for up in (True, False):
            x = target[0] - dx - w if left else target[0] + dx
            x = max(so.MARGIN, min(pen.w - w - so.MARGIN, x))
            y = target[1] + dy - step * (h + 2) if up else target[1] - dy - h + step * (h + 2)
            y = max(so.CALLOUT_TOP, min(pen.h - so.CALLOUT_BOTTOM, y))
            if pygame.Rect(x, y, w, h).collidelist(blocks) < 0:
                clear.append((x, y))
    for x, y in clear:
        sx, sy = story_plates.edge_start(x, y, (w, h), target)     # where draw_plate starts its leader
        if not any(r.clipline(sx, sy, *target) for r in blocks):
            return x, y
    return clear[0] if clear else overlay._near(pen, target, size, left=left)


def _edge_tag(overlay, pen: kit.Pen, target: tuple[int, int], label: str, hot: bool) -> pygame.Rect | None:
    """A decal at the edge of the view, its arrow pointing at her (story_overlay's storm tag, in her colours:
    paper and ink, or the hot red and paper once she erupts). Kept clear of the tags already drawn."""
    from game.scenes import story_overlay as so
    left, right = so.MARGIN, pen.w - so.MARGIN
    top, bottom = so.CALLOUT_TOP, pen.h - TAG_BOTTOM
    cx, cy = pen.w / 2.0, (top + bottom) / 2.0
    dx, dy = target[0] - cx, target[1] - cy
    if dx == 0 and dy == 0:
        return None
    scale = min((right - cx) / dx if dx > 0 else (left - cx) / dx if dx < 0 else math.inf,
                (bottom - cy) / dy if dy > 0 else (top - cy) / dy if dy < 0 else math.inf)
    ex, ey = cx + dx * scale, cy + dy * scale
    box = 2 * kit.ARROW_LEN + 1
    w = kit.text_width(label) - 1 + 3 * TAG_PAD + box
    h = kit.CAP + 2 * TAG_PAD
    dist = max(1.0, math.hypot(dx, dy))
    ux, uy = dx / dist, dy / dist
    x = int(max(left, min(right - w, ex - w / 2 - ux * w / 2)))
    y = int(max(top, min(bottom - h, ey - h / 2 - uy * h / 2)))
    along_x = abs(ux) < abs(uy)
    for step in (0, 1, -1, 2, -2, 3, -3):
        nx = int(max(left, min(right - w, x + step * (w + 2)))) if along_x else x
        ny = y if along_x else int(max(top, min(bottom - h, y + step * (h + 2))))
        if not any(pygame.Rect(nx, ny, w, h).colliderect(r) for r in overlay._taken if r.w):
            x, y = nx, ny
            break
    fill, ink = (kit.role("hot"), kit.role("paper")) if hot else (kit.role("paper"), kit.role("ink"))
    pen.decal(x, y, w, h, fill=fill, edge=kit.role("ink"))
    pen.text(x + TAG_PAD, y + TAG_PAD, label, ink)
    ax, ay = (math.copysign(1.0, ux), 0.0) if abs(ux) >= abs(uy) else (0.0, math.copysign(1.0, uy))
    step = int(round(math.atan2(ay, ax) / math.tau * kit.ARROW_STEPS)) % kit.ARROW_STEPS
    tip_x = int(round(x + w - TAG_PAD - box / 2 + ax * kit.ARROW_LEN / 2))
    tip_y = int(round(y + h / 2 + ay * kit.ARROW_LEN / 2))
    pen.blit(kit.arrowhead(step, pen.k, ink), tip_x - kit.ARROW_LEN, tip_y - kit.ARROW_LEN)
    return pygame.Rect(x, y, w, h)
