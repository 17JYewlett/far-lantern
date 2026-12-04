"""What the flight scene writes on the world, on the UI layer: world names, the high and
low point labels, the opening call-out and the one-line key note.

All of it is in the kit's pixel style (``game/ui/kit.py``), on its grid: marks
drawn straight on the world are sky ink with a 1 px deep-ink outline
(``hud_parts.sky_text``), so they read on the bright day sky, the night side,
the map and Mars. Positions arrive in screen pixels (from the camera) and are
snapped down onto the grid. Numbers are in game/scenes/tuning.py; words in
game/content/strings.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import pygame

from game import config
from game.render import Camera
from game.scenes import tuning
from game.ui import hud_parts as parts
from game.ui import callouts, kit, style
from game.ui.draw import blank, upscale


def _smoothstep(lo: float, hi: float, x: float) -> float:
    if hi <= lo:
        return 1.0 if x >= hi else 0.0
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


# ============================================================================
# World names on the map
# ============================================================================
def draw_body_labels(ui: pygame.Surface, cam: Camera, bodies: list, avoid: list[pygame.Rect] = ()) -> None:
    """Name labels beside worlds that are small on screen (the map). Awake worlds
    are named in sky ink, sleeping ones in the softer sky ink. A label is shown
    or not (no fading): it appears once its world is small enough. A label that
    would sit under the HUD (``avoid``, screen rects) or across a label already
    written moves to the world's left, and is left out when that side is covered
    too. Planets and moons are named before the star, so in a crowded middle the
    star's name is the one left out (the star is plain to see, and the HUD's world
    tag names it when it is the one you are round)."""
    w, h = cam.size
    k = kit.k_for(cam.size)
    blocked = list(avoid)
    for item in sorted(bodies, key=lambda item: item.body.is_star):
        body = item.body
        show = 1.0 - _smoothstep(tuning.BODY_LABEL_FADE_PX, tuning.BODY_LABEL_MAX_PX, item.radius_px)
        if body.parent is not None and not body.parent.is_star:
            # a moon whose whole orbit is a smudge would only clutter its planet's label
            show *= _smoothstep(tuning.RING_MIN_PX, tuning.RING_MIN_PX * 2.0, body.orbit_radius * cam.zoom)
        if show < 0.5 or not (0.0 <= item.sx <= w and 0.0 <= item.sy <= h):
            continue
        lit = max(0.0, min(1.0, body.visual.awaken)) >= 0.5
        text = parts.sky_text(body.name.upper(), k, soft=not lit)
        minimum = config.STAR_MIN_RADIUS_PX if body.is_star else config.BODY_MIN_RADIUS_PX
        reach = max(item.radius_px, minimum)
        y = kit.snap(item.sy - text.get_height() * 0.5, k)
        sides = (kit.snap(item.sx + reach + tuning.BODY_LABEL_GAP_PX, k),
                 kit.snap(item.sx - reach - tuning.BODY_LABEL_GAP_PX - text.get_width(), k))
        x = next((sx for sx in sides
                  if pygame.Rect(sx, y, text.get_width(), text.get_height()).collidelist(blocked) < 0), None)
        if x is not None:                    # both sides covered: the world's own disc will do
            ui.blit(text, (x, y))
            blocked.append(pygame.Rect(x, y, text.get_width(), text.get_height()))


# ============================================================================
# Trajectory labels
# ============================================================================
@dataclass
class Marker:
    """A label to draw on the UI at a projected point."""

    sx: float
    sy: float
    text: str
    color: tuple[int, int, int]
    away: tuple[float, float] | None = None     # screen direction from the world's centre to the point (picks the
                                                # label's side); None for a label that keeps its place (MEET)


@lru_cache(maxsize=256)
def _marker_text(s: str, color: tuple[int, int, int], k: int) -> pygame.Surface:
    return upscale(parts.outlined(kit.text(s, color, 1)), k)


def draw_markers(ui: pygame.Surface, cam: Camera, markers: list[Marker],
                 avoid: list[pygame.Rect] = ()) -> list[pygame.Rect]:
    """Labels for the trajectory markers, beside their rings, outlined in deep ink.

    Each label tries a short list of places round its ring, starting on the
    side that faces away from the world (so it is not printed across the world
    or along the path), and takes the first that is inside the window and
    clear of the labels already placed and of the HUD (``avoid``, screen rects).
    The MEET label keeps its place and is placed first; the others step round it.
    Returns screen rects for the HUD to keep clear of (``Hud.keep_clear``): where each label
    was drawn and where it would go with no HUD in the way, so a toast never takes that place.
    """
    if not markers:
        return []
    k = kit.k_for(cam.size)
    gap = tuning.MARKER_RADIUS_PX + tuning.MARKER_LABEL_GAP_PX
    edge = tuning.MARKER_LABEL_EDGE_PX
    w, h = cam.size
    inside = pygame.Rect(edge, edge, w - 2 * edge, h - 2 * edge)
    taken: list[pygame.Rect] = []
    wanted: list[pygame.Rect] = []
    blocked = list(avoid)
    for m in sorted(markers, key=lambda m: m.away is not None):
        text = _marker_text(m.text, tuple(int(c) for c in m.color[:3]), k)
        tw, th = text.get_width(), text.get_height()
        right = (int(m.sx + gap), int(m.sy - th * 0.5))
        left = (int(m.sx - gap - tw), int(m.sy - th * 0.5))
        above = (int(m.sx - tw * 0.5), int(m.sy - gap - th))
        below = (int(m.sx - tw * 0.5), int(m.sy + gap))
        if m.away is None:
            spots = [right, left]
        else:
            dx, dy = m.away
            if abs(dy) > abs(dx):       # above or below the world (screen +y is down)
                spots = [above, right, left, below] if dy < 0.0 else [right, left, below, above]
            else:
                spots = [right, above, below, left] if dx >= 0.0 else [left, above, below, right]
        rects = [pygame.Rect(x, y, tw, th) for x, y in spots]
        free = [r for r in rects if inside.contains(r) and r.collidelist(taken) < 0]
        if free:
            wanted.append(free[0])
        pick = next((r for r in free if r.collidelist(blocked) < 0), None)
        if pick is None:
            if blocked and free:
                continue                     # every place left is under the HUD: the ring alone will do
            pick = free[0] if free else rects[0]
        taken.append(pick)
        ui.blit(text, (pick.x // k * k, pick.y // k * k))
    return taken + [r for r in wanted if r not in taken]


# ============================================================================
# The opening call-out and the key note
# ============================================================================
def draw_opening_callout(ui: pygame.Surface, target: tuple[float, float] | None, key: str | None, label: str,
                         clock: float, number: int = 1, pressed: bool | None = None,
                         avoid: list[pygame.Rect] = ()) -> pygame.Rect:
    """The whole tutorial for the first seconds: call-out No. 1 on a paper plate (the circled
    number, the key in a box, what it does) with a cased leader and a filled arrowhead pointing
    at ``target`` (the rocket, in screen pixels). The key blinks as if pressed. Navy ink on
    paper reads on the day sky, the night and Mars alike. Without a target it sits below centre.

    Free flight's later steps use it too (flight_callouts.py): ``number`` is the circled number,
    ``pressed`` True draws the key pressed and still (at work; None blinks it), ``key`` None is a
    plate with no key. ``avoid`` (SCREEN rects: the HUD and its toasts, the trajectory's labels, the
    rocket) moves the plate from up and right of the rocket to the first clear spot round it
    (``_callout_spot``). Returns the plate's logical rect."""
    k = kit.k_for(ui.get_size())
    lw, lh = kit.logical_size(ui.get_size(), k)
    if pressed is None:
        pressed = int(clock / style.HUD_BLINK) % 2 == 1
    sw, sh = callouts.plate_size(key, label)
    if target is None:
        x, y = (lw - sw) // 2, int(lh * tuning.OPENING_HINT_Y) - sh // 2
        return callouts.draw_plate_callout(ui, x, y, number, key, label, k, pressed=pressed)
    tx, ty = int(target[0]) // k, int(target[1]) // k
    x, y = _callout_spot(lw, lh, tx, ty, sw, sh, [_logical(r, k) for r in avoid])
    return callouts.draw_plate_callout(ui, x, y, number, key, label, k, target=(tx, ty), pressed=pressed)


def _logical(r, k: int) -> pygame.Rect:
    """The logical rect covering a screen rect."""
    r = pygame.Rect(r)
    x0, y0 = r.x // k, r.y // k
    return pygame.Rect(x0, y0, -(-r.right // k) - x0, -(-r.bottom // k) - y0)


def _callout_spot(lw: int, lh: int, tx: int, ty: int, sw: int, sh: int,
                  avoid: list[pygame.Rect]) -> tuple[int, int]:
    """Top-left (logical) of a call-out plate of size (sw, sh) pointing at (tx, ty): up and right of it
    (tuning.OPENING_CALLOUT_OFFSET), or mirrored down, left, or both, then those moved a plate further out
    (tuning.STEP_CALLOUT_STEPS). The first whose plate and leader are both clear of ``avoid`` wins (a rect
    the target sits in does not count against the leader); then the first whose plate is clear; with none
    clear, the one that covers least. Each is kept inside the window, under the top edge's room and above
    the bottom strip."""
    ox, oy = tuning.OPENING_CALLOUT_OFFSET
    pad = callouts.PLATE_PAD
    x_lo, x_hi = style.HUD_EDGE, lw - style.HUD_EDGE - sw
    y_lo, y_hi = style.HUD_EDGE + 40, lh - style.HUD_STRIP_H - style.HUD_GAP - sh
    right, left = tx + ox - pad, tx - ox + pad - sw
    up, down = ty + oy - pad, ty - oy + pad - sh
    spots: list[tuple[int, int]] = []
    for step in range(1 + max(0, int(getattr(tuning, "STEP_CALLOUT_STEPS", 0)))):
        far = step * (sh + 2)
        for x, y in ((right, up - far), (right, down + far), (left, up - far), (left, down + far)):
            spot = (max(x_lo, min(x_hi, x)), max(y_lo, min(y_hi, y)))     # the right first: a short leader
            if spot not in spots:
                spots.append(spot)
    plate_clear = [spot for spot in spots if pygame.Rect(spot[0], spot[1], sw, sh).collidelist(avoid) < 0]
    crossed = [r for r in avoid if not r.collidepoint(tx, ty)]

    def leader_clear(spot: tuple[int, int]) -> bool:
        cx, cy = callouts.circle_centre(*spot)
        return not any(r.clipline((int(cx), int(cy)), (tx, ty)) for r in crossed)
    for spot in plate_clear:
        if leader_clear(spot):
            return spot
    if plate_clear:
        return plate_clear[0]

    def covered(spot: tuple[int, int]) -> int:
        box = pygame.Rect(spot[0], spot[1], sw, sh)
        return sum(box.clip(r).w * box.clip(r).h for r in avoid)
    return min(spots, key=covered)


@lru_cache(maxsize=8)
def key_note(key: str, text: str, k: int) -> pygame.Surface:
    """One line on a decal: a key in a box and what it does (the 'H brings it back' note)."""
    P = style.HUD_PAD
    cap = parts.small_key(key, 1)
    t = kit.text(text, kit.role("ink"), 1)
    w = P + cap.get_width() + 5 + t.get_width() - 1 + P
    h = P + style.HUD_KEY_H + P
    s = blank(w, h)
    s.blit(kit.decal(w, h, 1), (0, 0))
    s.blit(cap, (P, P))
    s.blit(t, (P + cap.get_width() + 5, P + (style.HUD_KEY_H - kit.CAP) // 2 - kit.CAP_TOP))
    return upscale(s, k)


def draw_key_note(ui: pygame.Surface, key: str, text: str) -> None:
    """The key note centred where the opening call-out would sit without a target."""
    k = kit.k_for(ui.get_size())
    lw, lh = kit.logical_size(ui.get_size(), k)
    surf = key_note(key, text, k)
    sw, sh = surf.get_width() // k, surf.get_height() // k
    ui.blit(surf, ((lw - sw) // 2 * k, (int(lh * tuning.OPENING_HINT_Y) - sh // 2) * k))


def bake_key_hint(key: str, text: str, size: tuple[int, int]) -> pygame.Surface:
    """The key note as a Surface for a window ``size`` (the earlier name; see ``key_note``)."""
    return key_note(key, text, kit.k_for(size))
