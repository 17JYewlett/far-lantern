"""Marmalade in a story flight: the story director's hooks, and her plate and edge tag on the overlay.

    flight = attach(director, scene)   # None for a story without her (eruption.VOLCANO_SITES); her cone is
                                       # drawn beside the camp's base, behind the rocket (SpriteCache.beside)
    flight.update(dt)                  # every frame, in every phase: she keeps erupting while the flight holds
    hold = flight.clock_out(hold, short)   # the clock out: a low lander pulls up through the hold (PullUp), one on
                                       # the ground stays put with its engine off (stay_put; both eruption_hold.py)
    flight.draw(renderer)              # her particles over the world (the director's draw_world), and where she
                                       # is to the HUD before it draws (keep_title_off: its title card keeps off her)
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
screen, a tag at the edge of the view points at her (paper, or hot once she
erupts, like the storm's tag on Red Dust). With her caldera behind one of the
HUD's edge pieces (the bottom strip, the jar: a leader there pointed into the
ALTITUDE readout), the tag sits just past them, above the strip or the jar,
its arrow straight down at her. Either way it keeps clear of the HUD's pieces
(where it goes: eruption_tag.py). Her plate and its leader keep clear of the
labels the flight writes on the world (the trajectory's HIGH and LOW:
world_labels), on her far side from the camp and then on the other; and while
her plate shows, a small box round her caldera is reserved on the HUD
(caldera_box), so those labels step off her. Words: text.MARMALADE_*.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from game.content.story import text
from game.scenes import eruption, eruption_tag, io_volcano, story_plates
from game.scenes.eruption_hold import (  # noqa: F401 (the hold's pieces, kept here by name)
    STAY_PUT_STEERING, PullUp, needs_pull_up, on_the_ground, stay_put)
from game.scenes.eruption_tag import TAG_BOTTOM, TAG_PAD  # noqa: F401 (her tag's numbers, kept by name)
from game.ui import callouts, kit, style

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
PLATE_APART = 40               # logical px: her plate shows once she is this far from the camp on screen
PLATE_PAD = (4, 3, 4)          # her plate: sides, above its capitals, below them (the camp's plate's)
TITLE_CLEAR_UP = 2.0           # erupting, the title card keeps off her cone and the column over it up to this many
                               # times her height above her foot (her_box: at 1024x576 the title stood on her) ...
TITLE_CLEAR_PX = 12            # ... and at least this many logical px round her caldera (she is small zoomed out)
CALDERA_KEEP = 8               # logical px round her caldera that the labels on the world (the trajectory's HIGH
                               # and LOW) keep clear of while her plate points at it: reserved on the HUD, as a
                               # panel is (her leader's arrowhead, kit.ARROW_LEN, its casing and 2 px of air)
LABEL_GAP = 1                  # her plate and its leader keep this far (logical px) from those labels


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
        self.behind = False                    # last frame her caldera was behind a HUD piece (draw_marks: her tag)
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
        self.keep_title_off()

    def keep_title_off(self) -> None:
        """Tell the HUD where she is this frame while she erupts (her_box; nothing while she sleeps or is off
        screen), so its title card ("MARMALADE is awake") is placed off her. draw calls it, and the flight scene
        draws the world (the director's draw_world) before the HUD: told after it, from the overlay, a box she
        had moved into left the card on her for a frame before it jumped across (review, round 1)."""
        cam = getattr(self.scene, "cam", None)
        box = None
        if self.volcano.awake and cam is not None:
            camera = cam.camera
            k = kit.k_for(camera.size)                # the overlay's pen: the same window, the same K

            def to_screen(wx: float, wy: float) -> tuple[int, int]:
                sx, sy = camera.world_to_screen(wx, wy)
                return int(sx) // k, int(sy) // k
            box = her_box(to_screen, kit.logical_size(camera.size, k), self.volcano, self.scene.world)
        _keep_title_off(self.scene, box)


# ==========================================================================
# Her plate and edge tag (drawn by story_overlay.Overlay, on the kit's grid)
# ==========================================================================
def draw_marks(overlay, pen: kit.Pen) -> None:
    """Her plate beside her, or a tag pointing at her: off screen, or with her caldera behind a HUD edge piece
    (eruption_tag.behind, with a margin kept in `flight.behind`, so she does not flicker on a piece's edge). What
    it draws joins the overlay's taken rects (reserved on the HUD with the rest)."""
    from game.scenes import story_overlay as so
    d = overlay.d
    flight = getattr(d, "eruption", None)
    if flight is None or d.scene is None:
        return
    m = flight.volcano
    world = d.scene.world
    point = overlay._screen(pen, *m.caldera_point(world.time))
    label = text.MARMALADE_NAME.upper()
    on_screen = overlay._on_screen(pen, point, so.MARGIN)
    behind = eruption_tag.behind(overlay._avoid, point, getattr(flight, "behind", False)) if on_screen else []
    flight.behind = bool(behind)                      # under the strip, the jar or a HUD decal: a plate's leader
    if behind or not on_screen:                       # would point into its readouts
        rect = _edge_tag(overlay, pen, point, label, m.awake, behind)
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
    calls = getattr(d, "phase", None) not in ("failed", "leaving")    # the step's call-outs and the camp's plate
    x, y = _spot(overlay, pen, point, (w, h), away_left, world_labels(getattr(d.scene, "hud", None)),
                 other=camp is None or not calls,             # her other side only with no camp's plate up
                 cross=getattr(overlay, "_leader", None) if calls else None)
    plate = pygame.Rect(x, y, w, h)
    end = eruption_tag.stop_short(story_plates.edge_start(x, y, (w, h), point), point, overlay._avoid)
    draw_plate(pen.dest, pen.k, plate, end, hot=m.awake)
    overlay._taken.append(plate)
    keep = caldera_box(point)                         # reserved with the rest: the HIGH and LOW labels step off her
    if keep.collidelist(getattr(overlay, "_lines", [])) < 0:
        overlay._taken.append(keep)                   # (not over the radio line: the leader passes under it there)


def caldera_box(point: tuple[int, int]) -> pygame.Rect:
    """The box round her caldera (logical, CALDERA_KEEP each way) that the labels on the world keep clear of
    while her plate points at it: draw_marks adds it to the overlay's rects, which are reserved on the HUD
    (Hud.reserve), and the flight scene's labels step out of what the HUD has reserved, next frame."""
    return pygame.Rect(point[0] - CALDERA_KEEP, point[1] - CALDERA_KEEP, 2 * CALDERA_KEEP + 1, 2 * CALDERA_KEEP + 1)


def world_labels(hud) -> list[pygame.Rect]:
    """The labels the flight scene wrote on the world this frame (the trajectory's HIGH and LOW, where each was
    drawn and where it wanted to be), logical, as it told the HUD (Hud.keep_clear's `labels`). The HUD's own
    Hud.world_labels() when it has one; else read from what keep_clear keeps (its labels follow the vessel and
    its markers, each padded by style.HUD_CLEAR_PAD, taken off again here). [] for a HUD that keeps none."""
    own = getattr(hud, "world_labels", None)
    if callable(own):
        return [pygame.Rect(r) for r in own()]
    kept, hard = getattr(hud, "_clear", None), getattr(hud, "_clear_hard", None)
    if not isinstance(kept, list) or not isinstance(hard, list) or kept[:len(hard)] != hard:
        return []
    pad = 2 * style.HUD_CLEAR_PAD
    return [r.inflate(-pad, -pad) for r in kept[len(hard):] if r.w > pad and r.h > pad]


def her_box(to_screen, size: tuple[int, int], m: "eruption.Marmalade", world) -> pygame.Rect | None:
    """Her on screen, logical: her cone (io_volcano.CONE_M wide), the column over it up to TITLE_CLEAR_UP times
    her height above her foot, and at least TITLE_CLEAR_PX round her caldera; clipped to the window (`size`,
    logical). `to_screen(wx, wy)` maps a world point to logical pixels (the overlay's _screen). None when none
    of it is on screen. The HUD's title card keeps off it while she erupts (Hud.keep_title_off)."""
    half, tall = io_volcano.CONE_M[0] / 2.0, io_volcano.CONE_M[1] * TITLE_CLEAR_UP
    (fx, fy), (ux, uy) = m.ground_point(world.time), m.up
    corners = [to_screen(fx + s * half * -uy + up * ux, fy + s * half * ux + up * uy)
               for s in (-1.0, 1.0) for up in (0.0, tall)]
    cx, cy = to_screen(*m.caldera_point(world.time))
    p = TITLE_CLEAR_PX
    box = pygame.Rect(cx - p, cy - p, 2 * p + 1, 2 * p + 1)
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    box.union_ip(pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    box = box.clip(pygame.Rect(0, 0, *size))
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


def _spot(overlay, pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], left: bool,
          labels: list[pygame.Rect] = (), other: bool = False, cross=None) -> tuple[int, int]:
    """Where her plate goes: on her far side from the camp (`left`; above, then below, further out step by step),
    clear of what the overlay has drawn, the HUD's edge pieces (the title card among them) and the labels on the
    world (`labels`, logical, LABEL_GAP round them: world_labels), the first whose leader to her crosses none of
    them either; with `other` (no camp's plate whose leader hers could cross), then the same on her other side,
    its leader not crossing `cross` (the lander's call-out's leader, if one is up); else the first spot on her
    far side whose plate and leader are clear of all but the labels (one may pass under it, as a label stepped
    off her caldera_box does next frame); else the first clear; failing that, the overlay's own choice."""
    from game.scenes import story_overlay as so
    dx, dy = so.CALLOUT_OFFSET
    w, h = size
    blocks = [r for r in overlay._taken + overlay._avoid if r.w and r.h]
    words = blocks + [pygame.Rect(r).inflate(2 * LABEL_GAP, 2 * LABEL_GAP) for r in labels if r.w and r.h]

    def spots(on_left: bool):
        for step in so.CALLOUT_STEPS:
            for up in (True, False):
                x = target[0] - dx - w if on_left else target[0] + dx
                x = max(so.MARGIN, min(pen.w - w - so.MARGIN, x))
                y = target[1] + dy - step * (h + 2) if up else target[1] - dy - h + step * (h + 2)
                y = max(so.CALLOUT_TOP, min(pen.h - so.CALLOUT_BOTTOM, y))
                yield x, y

    def clear_of(x: int, y: int, rects: list[pygame.Rect], leader=None) -> bool:
        if pygame.Rect(x, y, w, h).collidelist(rects) >= 0:
            return False
        sx, sy = story_plates.edge_start(x, y, (w, h), target)     # where draw_plate starts its leader
        seg = (sx, sy, *target)
        return not any(r.clipline(*seg) for r in rects) and not (leader and story_plates.crosses(seg, leader))

    near = list(spots(left))
    for x, y in near:
        if clear_of(x, y, words):
            return x, y
    if other and words != blocks:                     # a label in the way of each: her other side
        for x, y in spots(not left):
            if clear_of(x, y, words, cross):
                return x, y
    clear = [(x, y) for x, y in near if pygame.Rect(x, y, w, h).collidelist(blocks) < 0]
    for x, y in clear:
        if clear_of(x, y, blocks):
            return x, y
    return clear[0] if clear else overlay._near(pen, target, size, left=left)


def _edge_tag(overlay, pen: kit.Pen, target: tuple[int, int], label: str, hot: bool,
              behind: list[pygame.Rect] = ()) -> pygame.Rect | None:
    """A decal pointing at her (story_overlay's storm tag, in her colours: paper and ink, or the hot red and
    paper once she erupts): at the edge of the view when she is off screen, or just past the HUD pieces she is
    behind (`behind`), clear of what the overlay has drawn and of the HUD's edge pieces (eruption_tag.spot).
    Returns its rect; None, nothing drawn, when no spot is clear."""
    w, h = eruption_tag.tag_size(label)
    blocks = [r for r in overlay._taken + overlay._avoid if r.w and r.h]
    found = eruption_tag.spot(pen, target, (w, h), behind, blocks)
    if found is None:
        return None
    rect, (ax, ay), first = found
    x, y = rect.topleft
    box = 2 * kit.ARROW_LEN + 1                       # the arrowhead's square, at one end of the tag
    fill, ink = (kit.role("hot"), kit.role("paper")) if hot else (kit.role("paper"), kit.role("ink"))
    pen.decal(x, y, w, h, fill=fill, edge=kit.role("ink"))
    pen.text(x + TAG_PAD + (box + TAG_PAD if first else 0), y + TAG_PAD, label, ink)
    step = int(round(math.atan2(ay, ax) / math.tau * kit.ARROW_STEPS)) % kit.ARROW_STEPS
    mid = x + TAG_PAD + box / 2 if first else x + w - TAG_PAD - box / 2
    tip_x = int(round(mid + ax * kit.ARROW_LEN / 2))
    tip_y = int(round(y + h / 2 + ay * kit.ARROW_LEN / 2))
    pen.blit(kit.arrowhead(step, pen.k, ink), tip_x - kit.ARROW_LEN, tip_y - kit.ARROW_LEN)
    return rect
