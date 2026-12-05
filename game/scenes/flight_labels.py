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

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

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
                         avoid: list[pygame.Rect] = (), place: Any = None, hud: Any = None) -> pygame.Rect:
    """The whole tutorial for the first seconds: call-out No. 1 on a paper plate (the circled
    number, the key in a box, what it does) with a cased leader and a filled arrowhead pointing
    at ``target`` (the rocket, in screen pixels). The key blinks as if pressed. Navy ink on
    paper reads on the day sky, the night and Mars alike. Without a target it sits below centre.

    Free flight's later steps use it too (flight_callouts.py): ``number`` is the circled number,
    ``pressed`` True draws the key pressed and still (at work; None blinks it), ``key`` None is a
    plate with no key. ``avoid`` (SCREEN rects: the HUD and its toasts, the trajectory's labels, the
    rocket) moves the plate from up and right of the rocket to the first clear spot round it
    (``_callout_spot``). ``place`` (flight_callouts.PlateSpot) is where it sat last frame: it stays
    there while that spot is as clear as any, so it does not hop as the things round it move.
    ``hud`` (the flight's Hud): its calls to act and its title card (``calls_to_act``) are where the
    plate never sits once it has settled; with no spot open to it clear of them, it steps aside, not
    drawn, until one is (``_aside``). Returns the plate's logical rect (no size while it stands aside)."""
    k = kit.k_for(ui.get_size())
    lw, lh = kit.logical_size(ui.get_size(), k)
    if pressed is None:
        pressed = int(clock / style.HUD_BLINK) % 2 == 1
    sw, sh = callouts.plate_size(key, label)
    if target is None:
        x, y = (lw - sw) // 2, int(lh * tuning.OPENING_HINT_Y) - sh // 2
        return callouts.draw_plate_callout(ui, x, y, number, key, label, k, pressed=pressed)
    tx, ty = int(target[0]) // k, int(target[1]) // k
    hard = calls_to_act(hud)
    x, y = _callout_spot(lw, lh, tx, ty, sw, sh, [_logical(r, k) for r in avoid], place, clock, hard)
    if _aside(place, pygame.Rect(x, y, sw, sh), hard, clock):
        return pygame.Rect(x, y, 0, 0)
    return callouts.draw_plate_callout(ui, x, y, number, key, label, k, target=(tx, ty), pressed=pressed)


def calls_to_act(hud: Any) -> list[pygame.Rect]:
    """LOGICAL rects a step plate never sits over once it has settled, as the HUD drew them this frame: the toasts
    up that ask for action now (``Hud.urge``: a line that names a key, "High enough! X now") and the title card.
    Read from ``Hud.calls_to_act()`` when the HUD has it, else from what its last draw kept."""
    if hud is None:
        return []
    own = getattr(hud, "calls_to_act", None)
    if callable(own):
        rects = list(own())
    else:
        rects = [r for t, r in zip(getattr(hud, "_toasts", ()), getattr(hud, "_toast_rects", ()))
                 if getattr(t, "urgent", False)]
        title = getattr(hud, "_title_rect", None)
        if title is not None:
            rects.append(title)
    return [pygame.Rect(r) for r in rects if pygame.Rect(r).w > 0 and pygame.Rect(r).h > 0]


def _aside(place: Any, box: pygame.Rect, hard: list[pygame.Rect], clock: float) -> bool:
    """Does the plate stand aside this frame (not drawn), because ``box``, where it would sit, covers one of the
    ``hard`` rects (a call to act, the title card)? A plate that took its spot clear sits out the rest of its
    settle there (tuning.STEP_CALLOUT_SETTLE_S: it moves no sooner), then moves; with no spot open to it clear
    of them (none at all, or none on the side it keeps to: tuning.STEP_CALLOUT_SIDE_S) it stands aside instead,
    as it would for a move onto one. Aside, it waits at least tuning.STEP_CALLOUT_ASIDE_S, so it does not
    blink, and comes back where its spot is clear, settling there as after a move. Hidden, it never moves on
    two frames in a row on screen nor hops back to a side it left: its spot keeps every rule while aside."""
    covered = bool(hard) and box.collidelist(hard) >= 0
    if place is None:
        return covered
    if place.aside is not None:
        if covered or 0.0 <= clock - place.aside < getattr(tuning, "STEP_CALLOUT_ASIDE_S", 0.0):
            return True
        place.aside, place.moved = None, clock        # back: it settles where it came back
        return False
    if not covered:
        return False
    if place.moved is not None and 0.0 < clock - place.moved < getattr(tuning, "STEP_CALLOUT_SETTLE_S", 0.0):
        return False                                  # it took this spot clear just now: it sits out its settle
    place.aside = clock
    return True


def _logical(r, k: int) -> pygame.Rect:
    """The logical rect covering a screen rect."""
    r = pygame.Rect(r)
    x0, y0 = r.x // k, r.y // k
    return pygame.Rect(x0, y0, -(-r.right // k) - x0, -(-r.bottom // k) - y0)


def _spots(lw: int, lh: int, tx: int, ty: int, sw: int, sh: int) -> list[tuple[tuple[int, int, int], tuple[int, int]]]:
    """Every spot a plate of size (sw, sh) pointing at (tx, ty) may take, in order of preference, with its key
    (side: 1 right or -1 left; 1 down or -1 up; how many plates further out): up and right of the target
    (tuning.OPENING_CALLOUT_OFFSET), or mirrored down, left, or both, then those moved a plate further out
    (tuning.STEP_CALLOUT_STEPS). Each is kept inside the window, under the top edge's room and above the
    bottom strip."""
    ox, oy = tuning.OPENING_CALLOUT_OFFSET
    pad = callouts.PLATE_PAD
    x_lo, x_hi = style.HUD_EDGE, lw - style.HUD_EDGE - sw
    y_lo, y_hi = style.HUD_EDGE + 40, lh - style.HUD_STRIP_H - style.HUD_GAP - sh
    xs = {1: tx + ox - pad, -1: tx - ox + pad - sw}
    ys = {-1: ty + oy - pad, 1: ty - oy + pad - sh}
    out: list[tuple[tuple[int, int, int], tuple[int, int]]] = []
    for far in range(1 + max(0, int(getattr(tuning, "STEP_CALLOUT_STEPS", 0)))):
        for side, rise in ((1, -1), (1, 1), (-1, -1), (-1, 1)):           # the right first: a short leader
            x, y = xs[side], ys[rise] + rise * far * (sh + 2)
            out.append(((side, rise, far), (max(x_lo, min(x_hi, x)), max(y_lo, min(y_hi, y)))))
    return out


def _callout_spot(lw: int, lh: int, tx: int, ty: int, sw: int, sh: int, avoid: list[pygame.Rect],
                  place: Any = None, clock: float = 0.0, hard: list[pygame.Rect] = ()) -> tuple[int, int]:
    """Top-left (logical) of a call-out plate of size (sw, sh) pointing at (tx, ty), from ``_spots``.

    The first whose plate and leader are both clear of ``avoid`` wins (a rect the target sits in does not
    count against the leader); then, of those whose plate is clear, the one whose leader crosses least; with
    no plate clear, the one that covers least, and one over a ``hard`` rect (a call to act, the title card:
    they count in ``avoid`` too) only after every other (draw_opening_callout then stands the plate aside
    rather than draw it there). Among equals, the plate that stays clear longest wins, as the
    rocket goes on moving for tuning.STEP_CALLOUT_AHEAD_S (``_ahead``), then one with tuning.STEP_CALLOUT_ROOM
    clear all round: a plate that has to move goes where it can stay, not to a spot the HUD or a label sliding
    past would cover a few frames on. ``place`` (flight_callouts.PlateSpot, or None for a
    fresh pick) is where the plate sat last frame: it stays there while that spot is as clear as the best
    (the labels, toasts and title round it move a little every frame, and a plate that hopped with them could
    not be read). It moves at once when its plate is covered and another's is not; when only its leader is
    crossed, after a clearer spot has been on offer for tuning.STEP_CALLOUT_PATIENCE_S (real seconds of
    ``clock``). But a plate that has just taken its spot (a move or a fresh pick) stays there for
    tuning.STEP_CALLOUT_SETTLE_S whatever runs into it, so it never moves on two frames in a row and never
    chases a toast still finding its place (pressed on, or sent down to the bottom by the rocket); and one that
    has just changed side of the rocket keeps to that side for tuning.STEP_CALLOUT_SIDE_S (the best spot on that
    side, or the one there that covers least), so it never hops from side to side and back."""
    hard = [pygame.Rect(r) for r in hard]
    avoid = list(avoid) + [r for r in hard if r not in avoid]
    crossed = [r for r in avoid if not r.collidepoint(tx, ty)]     # the rocket's own box goes where it goes
    room = 2 * max(0, int(getattr(tuning, "STEP_CALLOUT_ROOM", 0)))
    ahead = _ahead(lw, lh, tx, ty, sw, sh, place, clock)

    def soon(key: tuple[int, int, int]) -> int:
        """How many of the looks ahead find the plate covered, from the first that does (0: it stays clear)."""
        for n, spots in enumerate(ahead):
            if pygame.Rect(spots[key][0], spots[key][1], sw, sh).collidelist(crossed) >= 0:
                return len(ahead) - n
        return 0

    def score(key: tuple[int, int, int], spot: tuple[int, int]) -> tuple[int, int, int, float]:
        """(how clear: 0 plate and leader, 1 the plate only, 2 neither, 3 its plate over a hard rect; how soon it
        would be covered; 1 if it is only just clear now; how much its leader crosses, or its plate covers)."""
        box = pygame.Rect(spot[0], spot[1], sw, sh)
        if box.collidelist(avoid) >= 0:
            worst = 3 if box.collidelist(hard) >= 0 else 2
            return worst, 0, 0, float(sum(box.clip(r).w * box.clip(r).h for r in avoid))
        tight = int(box.inflate(room, room).collidelist(crossed) >= 0)
        cx, cy = callouts.circle_centre(*spot)
        cross = 0.0
        for r in crossed:
            seg = r.clipline((int(cx), int(cy)), (tx, ty))
            if seg:
                (x0, y0), (x1, y1) = seg
                cross += math.hypot(x1 - x0, y1 - y0) + 1.0
        return (1 if cross else 0), soon(key), tight, cross

    def order(item) -> tuple:
        return item[0][0] >= 2, item[0][1], item[0], item[1]          # soon covered: worst

    scored = [(score(key, spot), i, key, spot) for i, (key, spot) in enumerate(_spots(lw, lh, tx, ty, sw, sh))]
    best = min(scored, key=order)
    if place is None:
        return best[3]
    mine = next((item for item in scored if item[2] == place.key), None)
    if mine is not None:
        if place.moved is not None and 0.0 <= clock - place.moved < getattr(tuning, "STEP_CALLOUT_SETTLE_S", 0.0):
            return mine[3]                    # it has only just taken this spot: it settles there first
        rank, best_rank = mine[0][0], best[0][0]
        if rank <= best_rank:
            place.since = None
            return mine[3]
        if rank == 1:                         # only its leader is crossed: move if that lasts
            if place.since is None:
                place.since = clock
            if clock - place.since < getattr(tuning, "STEP_CALLOUT_PATIENCE_S", 0.0):
                return mine[3]
        if place.turned is not None and 0.0 <= clock - place.turned < getattr(tuning, "STEP_CALLOUT_SIDE_S", 0.0):
            best = min((item for item in scored if item[2][0] == place.key[0]), key=order)   # it keeps to this side
        if best[2] == place.key:
            return mine[3]                    # nowhere better on its side: it stays
    if place.key is not None and best[2][0] != place.key[0]:
        place.turned = clock
    place.key, place.since, place.moved = best[2], None, clock
    return best[3]


def _ahead(lw: int, lh: int, tx: int, ty: int, sw: int, sh: int, place: Any,
           clock: float) -> list[dict[tuple[int, int, int], tuple[int, int]]]:
    """The plate's spots (by key) at tuning.STEP_CALLOUT_LOOKS moments over the next STEP_CALLOUT_AHEAD_S,
    if the target goes on moving as it did since last frame (``place`` remembers where it was, and when).
    Nothing while it keeps still, without a ``place``, or after a frame longer than that."""
    if place is None:
        return []
    last, at = getattr(place, "target", None), getattr(place, "at", None)
    place.target, place.at = (tx, ty), clock
    span = float(getattr(tuning, "STEP_CALLOUT_AHEAD_S", 0.0))
    looks = max(0, int(getattr(tuning, "STEP_CALLOUT_LOOKS", 0)))
    if last is None or at is None or not 0.0 < clock - at <= span or looks == 0 or (tx, ty) == last:
        return []
    vx, vy = (tx - last[0]) / (clock - at), (ty - last[1]) / (clock - at)
    return [dict(_spots(lw, lh, round(tx + vx * t), round(ty + vy * t), sw, sh))
            for t in (span * n / looks for n in range(1, looks + 1))]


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
