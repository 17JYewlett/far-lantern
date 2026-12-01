"""Marmalade in a story flight: the story director's hooks, and her plate and edge tag on the overlay.

    flight = attach(director, scene)   # None for a story without her (eruption.VOLCANO_SITES); her cone is
                                       # drawn beside the camp's base, behind the rocket (SpriteCache.beside)
    flight.update(dt)                  # every frame, in every phase: she keeps erupting while the flight holds
    flight.draw(renderer)              # her particles over the world (the director's draw_world)
    draw_marks(overlay, pen)           # her plate, or an edge tag pointing at her (story_overlay.Overlay.draw)

She follows the story clock (eruption.Marmalade.follow). On the frame it runs
out she wakes, and what the flight does then depends on who is flying:

    the descent (LOUD_QUESTS)   the camera is knocked, the ground quakes (ScreenFeel.quake: as strong from
                                orbit as close up), a warm flash, the title MARMALADE / is awake, her rumble;
                                the director holds the flight OUT_HOLD_BY_STORY_S (7 s) before the cut, so
                                all of it is seen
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
from game.scenes import eruption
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
PLATE_APART = 40               # logical px: her plate shows once she is this far from the camp on screen
PLATE_PAD = (4, 3, 4)          # her plate: sides, above its capitals, below them (the camp's plate's)
TAG_PAD = 3                    # inside her edge tag
TAG_BOTTOM = 58                # the edge tag stays this far above the window's bottom (the strip)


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

    def draw_cone(self, renderer, system, t: float, zoom: float, shade: float) -> None:
        self.volcano.draw_cone(renderer, self.scene.sprites, system, t, shade)

    def draw(self, renderer) -> None:
        self.volcano.draw(renderer, self.scene.world.time)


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
    side, above, below = PLATE_PAD
    w, h = kit.text_width(label) - 1 + 2 * side, above + kit.CAP + below
    away_left = camp is None or point[0] <= camp[0]   # her plate on her far side from the camp: leaders never cross
    x, y = _spot(overlay, pen, point, (w, h), away_left)
    plate = pygame.Rect(x, y, w, h)
    sx = max(plate.left, min(plate.right - 1, point[0]))
    sy = max(plate.top, min(plate.bottom - 1, point[1]))
    if abs(point[0] - sx) + abs(point[1] - sy) > kit.ARROW_LEN + 2:
        callouts.draw_cased_arrow(pen.dest, sx, sy, point[0], point[1], pen.k)
    callouts.draw_plate_text(pen.dest, x + side, y + above, label, pen.k,
                             ink=kit.role("hot") if m.awake else None)
    overlay._taken.append(plate)


def _spot(overlay, pen: kit.Pen, target: tuple[int, int], size: tuple[int, int], left: bool) -> tuple[int, int]:
    """Where her plate goes: on one side of her only (above, then below, further out step by step), clear
    of what the overlay has drawn and the HUD's edge pieces; failing that, the overlay's own choice."""
    from game.scenes import story_overlay as so
    dx, dy = so.CALLOUT_OFFSET
    w, h = size
    blocks = [r for r in overlay._taken + overlay._avoid if r.w and r.h]
    for step in so.CALLOUT_STEPS:
        for up in (True, False):
            x = target[0] - dx - w if left else target[0] + dx
            x = max(so.MARGIN, min(pen.w - w - so.MARGIN, x))
            y = target[1] + dy - step * (h + 2) if up else target[1] - dy - h + step * (h + 2)
            y = max(so.CALLOUT_TOP, min(pen.h - so.CALLOUT_BOTTOM, y))
            if pygame.Rect(x, y, w, h).collidelist(blocks) < 0:
                return x, y
    return overlay._near(pen, target, size, left=left)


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
