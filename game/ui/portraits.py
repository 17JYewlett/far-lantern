"""Story portraits: who is speaking, as a part hanging in a sprue frame. Pixel art drawn by code.

Frost Morning's lantern-folk are flames in jars and have no faces: their feeling
is the flame (game/content/story/cast.py, MOOD_FLAME: taller, lower, leaning,
guttering, brighter). Red Dust's crew are helmets whose tinted visors hide their
faces, each with its own stickers; a mood tilts and bobs the helmet and the
visor's glint. Mission (Earth, twenty minutes behind) is a radio set with a
dashed line back to a small Earth. The narrator has no portrait.

    rect = draw_portrait(pen, x, y, member, mood, t, talk, number)   # logical px; returns the frame's rect
    draw_runner(pen, x, feet_y, member, t, waving)                     # a tiny crew figure (the boarding demo)

Everything is drawn at logical size with every pixel on or off, then scaled by
the Pen's K. Colours are theme roles (the cast's own role names, and the
tables below); animation runs at FRAME_RATE frames a second, like a sprite.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pygame

from game.ui import kit
from game.ui.draw import blank, disc_mask, paint, poly_mask, ring_mask, upscale

# --------------------------------------------------------------------------
# Tuning (logical pixels)
# --------------------------------------------------------------------------
FRAME_W, FRAME_H = 60, 78            # the sprue frame round a portrait
INNER_W, INNER_H = FRAME_W - 2 * kit.SPRUE_BAR, FRAME_H - 2 * kit.SPRUE_BAR
BACKING = "ink_deep"                 # behind the part: dark, so a flame glows
FRAME_RATE = 10.0                    # animation steps a second (pixel art moves in steps)
FLOOR = INNER_H - 3                  # where a jar stands


@dataclass(frozen=True)
class Jar:
    """A lantern-folk jar, bottom-centred on the floor. Roles are theme role names."""

    w: int
    h: int
    neck: int
    lid_h: int
    lid: str
    band: str
    dent: int = 0             # px pushed in on the right side (Tallow's dented copper)
    soot: int = 0             # rows of dithered soot under the lid
    knob: bool = False
    handle: str = ""          # a travel strap over the lid, in this role
    thermometer: str = ""     # a thermometer on the right side, liquid in this role
    shine: int = 1            # highlight stripes inside the glass
    tag: str = ""             # a paper tag on a string from the neck, in this role (Ember's first flight)
    bail: str = ""            # an old preserving jar's wire clamp over the lid, in this role (Moss)
    moss: str = ""            # dithered moss creeping up the glass from the band, in this role (Moss)
    mend: str = ""            # a strip of tape over an old crack in the glass, in this role (Moss)


JARS: dict[str, Jar] = {
    "lantern": Jar(26, 34, 18, 5, "metal_dark", "metal"),
    "copper_dented": Jar(30, 31, 22, 4, "trim", "trim", dent=2, soot=4),
    "tall_polished": Jar(20, 44, 14, 6, "metal", "hull_alt", knob=True, shine=2),
    "squat_travel": Jar(34, 25, 26, 4, "metal_dark", "metal", handle="trim_alt"),
    "thin_thermometer": Jar(16, 40, 12, 4, "metal", "metal", thermometer="trim"),
    # Ember: a small new jar, bright glass, a fresh painted lid and a first-flight tag on its neck.
    "new_tagged": Jar(20, 30, 14, 4, "trim_alt", "trim", shine=2, tag="paper"),
    # Moss: a wide old preserving jar, wire bail over the lid, moss up its foot, a crack taped long ago.
    "old_mended": Jar(32, 29, 24, 5, "metal_dark", "sprue_dark", shine=0, bail="metal", moss="sprue",
                      mend="paper_rule"),
}
TAG = (7, 5)                         # the tag's width and height
TAG_DROP = 6                         # how far below the neck the tag hangs
TAG_SWAY_HZ = 1.3                    # the tag sways this often (a quick young flame), more while talking
TAG_STRING = "sky_ink_soft"         # the tag's string
# Moss's old crack, pixel by pixel from just inside the glass's top-left corner (the tape goes over it)
MEND_CRACK = ((0, 0), (1, 1), (2, 1), (3, 2), (3, 3), (4, 4), (5, 4), (6, 5), (6, 6), (7, 7))
LID_SHINE = {"metal_dark": "metal", "metal": "hull_alt", "trim": "flame_mid"}   # the lit top row of a lid
GLASS_FILL = "ink"                   # the inside of the glass, a shade lighter than the backing
FLAME_W = 0.45                       # flame width as a share of the jar's width (capped below)
FLAME_W_MAX = 12
FLAME_H = 0.62                       # flame height as a share of the jar's height
CORE, MID = (0.36, 0.42), (0.66, 0.70)   # (width, height) of the inner layers, as shares of the flame
LEAN_PX = 12.0                       # px of tip lean per radian of mood lean
FLICKER = 0.13                       # height wobble at flicker 1 and steadiness 0
TALK_FLICKER = 0.10                  # extra wobble while the line types out
HALO_AT = 1.12                       # brightness above which a dithered glow surrounds the flame

# Helmets: suit, outline and glint roles; stickers per portrait id: (dx, dy, shape, role) from the helmet's top-left.
SUIT, OUTLINE, GLINT = "hull_alt", "metal", "sky_ink"
HELMET_D, VISOR_W, VISOR_H = 30, 22, 12
STICKERS: dict[str, tuple[tuple[int, int, str, str], ...]] = {
    "helmet_pilot": ((3, 9, "bar", "trim"), (24, 9, "dot", "roundel")),
    "helmet_commander": ((3, 8, "chevron", "hazard"), (3, 12, "chevron", "hazard")),
    "helmet_engineer": ((3, 9, "bar", "ink"), (24, 8, "dot", "trim")),
    "helmet_scientist": ((3, 8, "star", "hazard"), (24, 9, "dot", "roundel")),
}
ANTENNA = {"helmet_commander"}       # Rhee's helmet carries a little whip antenna
STICKER_SHAPES = {
    "bar": ((0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1)),
    "dot": ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)),
    "chevron": ((0, 0), (1, 1), (2, 2), (3, 1), (4, 0)),
    "star": ((2, 0), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (1, 3), (3, 3)),
}
RADIO_BOX = (34, 22)
EARTH = ("roundel", "trim_alt")      # the little Earth the radio listens to: sea, land


def _noise(t: float, seed: float) -> float:
    """A smooth repeatable wobble in about -1..1."""
    return (math.sin(t * 7.1 + seed) + 0.6 * math.sin(t * 12.7 + seed * 1.7)
            + 0.3 * math.sin(t * 23.3 + seed * 2.3)) / 1.9


def _seed(member) -> float:
    return float(sum(ord(c) for c in getattr(member, "key", "")) % 97)


# --------------------------------------------------------------------------
# Flames
# --------------------------------------------------------------------------
def flame_mask(cw: int, h: int, fw: float, lean: float) -> np.ndarray:
    """(h, cw) mask of a flame fw wide: a point at row 0, rounded at the base (the last row)."""
    h = max(1, int(h))
    ys = (np.arange(h) + 0.5)[:, None] / h
    xs = np.arange(cw)[None, :] + 0.5
    half = 0.5 * fw * np.sin(np.pi * (0.04 + 0.78 * ys)) ** 0.85
    cx = cw / 2.0 + lean * (1.0 - ys) ** 1.5
    return np.abs(xs - cx) <= np.maximum(half, 0.5)


def draw_flame(s: pygame.Surface, cx: int, base: int, fw: float, fh: float, lean: float, style,
               brightness: float, frame: int) -> None:
    """A three-layer pixel flame standing on (cx, base), in the cast member's FlameStyle roles."""
    cw = int(fw) + 2 * int(abs(lean)) + 6
    x0 = cx - cw // 2
    for (sw, sh), role in (((1.0, 1.0), style.edge), (MID, style.mid), (CORE, style.core)):
        if role == style.core and brightness < 0.85:
            sw, sh = sw * 0.75, sh * 0.75
        h = max(2, int(round(fh * sh)))
        m = flame_mask(cw, h, max(1.0, fw * sw), lean * sh)
        paint(s, m, kit.role(role), x0, base - h)
        if role == style.edge and brightness >= HALO_AT:
            ring = np.zeros_like(m)
            ring[1:] |= m[:-1]
            ring[:-1] |= m[1:]
            ring[:, 1:] |= m[:, :-1]
            ring[:, :-1] |= m[:, 1:]
            ring &= ~m
            yy, xx = np.indices(m.shape)
            paint(s, ring & ((xx + yy + frame) % 2 == 0), kit.role(style.edge), x0, base - h)


def _jar(s: pygame.Surface, jar: Jar, glass: str, mood, t: float, talk: float, frame: int, member) -> None:
    cx = INNER_W // 2 - (2 if jar.thermometer else 0)
    x0, y0 = cx - jar.w // 2, FLOOR - jar.h
    body = pygame.Rect(x0, y0, jar.w, jar.h)
    glass_c, fill_c = kit.role(glass), kit.role(GLASS_FILL)
    s.fill(fill_c, body)
    pygame.draw.rect(s, glass_c, body, 1)
    if jar.dent:                                            # a dent in the right side
        dy = y0 + jar.h // 2 - 3
        s.fill(kit.role(BACKING), (body.right - jar.dent, dy, jar.dent, 6))
        s.fill(glass_c, (body.right - jar.dent - 1, dy, 1, 6))
        s.fill(glass_c, (body.right - jar.dent, dy - 1, jar.dent, 1))
        s.fill(glass_c, (body.right - jar.dent, dy + 6, jar.dent, 1))
    for corner in ((x0, y0), (body.right - 1, y0), (x0, body.bottom - 1), (body.right - 1, body.bottom - 1)):
        s.set_at(corner, kit.role(BACKING))
    for i in range(jar.shine):                              # highlights down the glass
        s.fill(glass_c, (x0 + 2 + 2 * i, y0 + 4, 1, jar.h - 10 - 3 * i))
    for row in range(jar.soot):                             # sooty glass under the lid
        for x in range(x0 + 1 + (row % 2), body.right - 1, 2):
            s.set_at((x, y0 + 1 + row), kit.role(glass))
    s.fill(kit.role(jar.band), (x0 + 1, body.bottom - 4, jar.w - 2, 3))
    if jar.moss:                                            # moss up the foot, thicker on the left
        mc = kit.role(jar.moss)
        for x in range(x0 + 1, body.right - 1):
            reach = max(0, 4 - (x - x0) // 4) + (1 if (x * 7) % 5 == 0 else 0)
            for dy in range(reach):
                if (x + dy) % 2 == 0 or dy == 0:
                    s.set_at((x, body.bottom - 5 - dy), mc)
    # neck and lid
    nx = cx - jar.neck // 2
    s.fill(glass_c, (nx, y0 - 3, jar.neck, 3))
    s.fill(fill_c, (nx + 1, y0 - 2, jar.neck - 2, 2))
    lid = pygame.Rect(nx - 1, y0 - 3 - jar.lid_h, jar.neck + 2, jar.lid_h)
    s.fill(kit.role(jar.lid), lid)
    s.fill(kit.role("metal_dark"), (lid.x, lid.bottom - 1, lid.w, 1))
    s.fill(kit.role(LID_SHINE.get(jar.lid, jar.lid)), (lid.x + 1, lid.y, lid.w - 2, 1))
    if jar.knob:
        s.fill(kit.role(jar.lid), (cx - 2, lid.y - 2, 4, 2))
    if jar.handle:
        hc = kit.role(jar.handle)
        s.fill(hc, (lid.x + 2, lid.y - 6, lid.w - 4, 1))
        s.fill(hc, (lid.x + 2, lid.y - 6, 1, 6))
        s.fill(hc, (lid.right - 3, lid.y - 6, 1, 6))
    if jar.bail:                                            # the wire clamp: hinged at the neck, over the lid
        bc = kit.role(jar.bail)
        top = lid.y - 2
        pygame.draw.line(s, bc, (nx - 2, y0 - 1), (cx - 3, top))
        pygame.draw.line(s, bc, (nx + jar.neck + 1, y0 - 1), (cx + 2, top))
        s.fill(bc, (cx - 3, top, 6, 1))
    if jar.tag:                                             # the first-flight tag, swaying on its string
        sway = 1 if math.sin(t * math.tau * TAG_SWAY_HZ * (1.0 + talk)) > 0.3 else 0
        tw, th = TAG
        knot = (nx + jar.neck - 1, y0 - 2)
        tx, ty = nx + jar.neck + 1 + sway, y0 - 2 + TAG_DROP
        pygame.draw.line(s, kit.role(TAG_STRING), knot, (tx, ty))
        s.fill(kit.role(jar.tag), (tx, ty, tw, th))
        s.set_at((tx + tw - 1, ty), kit.role(BACKING))      # a clipped corner
        s.set_at((tx + tw - 1, ty + th - 1), kit.role(BACKING))
        s.set_at((tx + 1, ty + 1), kit.role(jar.band))       # its eyelet
        s.fill(kit.role(jar.lid), (tx + 3, ty + 2, 3, 1))    # a word too small to read
    if jar.thermometer:                                     # Gauge's thermometer: low, it is cold
        tx = body.right + 2
        s.fill(kit.role(glass), (tx, y0 + 2, 3, jar.h - 8))
        s.fill(kit.role(GLASS_FILL), (tx + 1, y0 + 3, 1, jar.h - 10))
        s.fill(kit.role(jar.thermometer), (tx + 1, body.bottom - 12, 1, 6))
        paint(s, disc_mask(5), kit.role(jar.thermometer), tx - 1, body.bottom - 7)
    # the flame, on its wick
    base = body.bottom - 5
    s.fill(kit.role("metal"), (cx, base, 1, 1))
    style = member.flame
    steady = float(getattr(member, "steadiness", 0.5))
    seed = _seed(member)
    amp = (1.0 - steady) * 0.8 + 0.2
    wob = _noise(t, seed) * amp * mood.flicker
    fh = jar.h * FLAME_H * mood.height * (1.0 + FLICKER * wob + TALK_FLICKER * talk * abs(_noise(t * 1.7, seed + 5)))
    fh = min(fh, base - (y0 + 2))
    fw = min(jar.w * FLAME_W, FLAME_W_MAX) * (0.9 + 0.1 * mood.brightness)
    lean = mood.lean * LEAN_PX + 1.2 * wob * mood.flicker
    draw_flame(s, cx, base, fw, fh, lean, style, mood.brightness, frame)
    if jar.mend:                                            # an old crack in the glass, taped over long ago
        gc = kit.role(glass)
        for dx, dy in MEND_CRACK:
            s.set_at((x0 + 2 + dx, y0 + 3 + dy), gc)
        s.fill(kit.role(jar.mend), (x0 + 3, y0 + 5, 5, 3))


# --------------------------------------------------------------------------
# Helmets and the radio
# --------------------------------------------------------------------------
def _sticker(s: pygame.Surface, x: int, y: int, shape: str, role: str) -> None:
    c = kit.role(role)
    for dx, dy in STICKER_SHAPES[shape]:
        s.set_at((x + dx, y + dy), c)


def _helmet(s: pygame.Surface, member, mood, t: float, talk: float, frame: int) -> None:
    style = member.helmet
    seed = _seed(member)
    tilt = int(round(mood.lean * 16))
    jig = int(round(_noise(t, seed) * 0.8 * (mood.flicker - 0.8))) if mood.flicker > 1.3 else 0
    bob = int(round(abs(math.sin(t * math.tau * 3.0)) * talk * 1.5 * mood.height))
    bob += 1 if (frame // 12) % 2 else 0                    # breathing
    # shoulders (a trapezoid), then the neck ring
    sh = blank(INNER_W, 16)
    pts = [(9, 0), (INNER_W - 9, 0), (INNER_W - 2, 16), (2, 16)]
    paint(sh, poly_mask(INNER_W, 16, pts), kit.role(SUIT))
    s.blit(sh, (0, INNER_H - 16))
    s.fill(kit.role(OUTLINE), (12, INNER_H - 16, INNER_W - 24, 1))
    hx = (INNER_W - HELMET_D) // 2 + tilt + jig
    hy = INNER_H - 16 - HELMET_D + 3 - bob
    s.fill(kit.role(OUTLINE), (INNER_W // 2 - 7, hy + HELMET_D - 2, 14, 3 + bob))
    paint(s, disc_mask(HELMET_D), kit.role(style.shell), hx, hy)
    paint(s, ring_mask(HELMET_D), kit.role(OUTLINE), hx, hy)
    # the stripe over the crown, clipped to the shell
    stripe = np.zeros((HELMET_D, HELMET_D), bool)
    stripe[1:10, HELMET_D // 2 - 2:HELMET_D // 2 + 2] = True
    paint(s, stripe & disc_mask(HELMET_D) & ~ring_mask(HELMET_D), kit.role(style.stripe), hx, hy)
    for dx, dy, shape, role in STICKERS.get(member.portrait, ()):
        _sticker(s, hx + dx, hy + dy, shape, role)
    if member.portrait in ANTENNA:
        s.fill(kit.role(OUTLINE), (hx + 5, hy - 5, 1, 7))
        s.fill(kit.role(style.stripe), (hx + 4, hy - 7, 3, 2))
    # the visor: tinted, turned a little with the tilt; the glint grows with brightness
    vx = hx + (HELMET_D - VISOR_W) // 2 + (1 if tilt > 0 else -1 if tilt < 0 else 0)
    vy = hy + 12
    visor = pygame.Rect(vx, vy, VISOR_W, VISOR_H)
    s.fill(kit.role(OUTLINE), visor)
    s.fill(kit.role(style.visor), visor.inflate(-2, -2))
    for c in ((visor.x, visor.y), (visor.right - 1, visor.y), (visor.x, visor.bottom - 1),
              (visor.right - 1, visor.bottom - 1)):
        s.set_at(c, kit.role(style.shell))
    glint = 2 + int(round(2 * max(0.0, mood.brightness - 0.8) / 0.5))
    for i in range(glint):
        s.set_at((visor.x + 3 + i, visor.y + 2 + glint - 1 - i), kit.role(GLINT))
    s.set_at((visor.right - 4, visor.bottom - 3), kit.role(GLINT))


def _radio(s: pygame.Surface, member, t: float, talk: float, frame: int) -> None:
    bw, bh = RADIO_BOX
    x0, y0 = (INNER_W - bw) // 2, FLOOR - bh
    box = pygame.Rect(x0, y0, bw, bh)
    s.fill(kit.role("metal_dark"), box)
    pygame.draw.rect(s, kit.role("metal"), box, 1)
    for y in range(y0 + 3, box.bottom - 3, 2):              # the speaker grille
        for x in range(x0 + 3 + (y // 2) % 2, x0 + 20, 2):
            s.set_at((x, y), kit.role("metal"))
    paint(s, ring_mask(9), kit.role("hull_alt"), x0 + 22, y0 + 6)
    s.fill(kit.role("hull_alt"), (x0 + 26, y0 + 8, 1, 3))
    ax = box.right - 5                                       # the antenna and its light
    s.fill(kit.role("metal"), (ax, y0 - 20, 1, 20))
    on = talk > 0.0 and (frame // 3) % 2 == 0
    s.fill(kit.role("hot" if on else "ink_soft"), (ax - 1, y0 - 23, 3, 3))
    sea, land = EARTH                                        # Earth, far off, and the late signal from it
    paint(s, disc_mask(9), kit.role(sea), 3, 6)
    s.fill(kit.role(land), (5, 8, 3, 2))
    s.fill(kit.role(land), (8, 11, 2, 2))
    for i, (x, y) in enumerate(zip(range(13, ax - 2), np.linspace(12, y0 - 22, max(1, ax - 15)))):
        if (i + frame) % 5 < 3:
            s.set_at((x, int(y)), kit.role("sky_ink_soft"))


# --------------------------------------------------------------------------
# Public
# --------------------------------------------------------------------------
def figure(member, mood, t: float, talk: float = 0.0) -> pygame.Surface:
    """The part inside the frame at logical size (INNER_W x INNER_H), on its dark backing."""
    s = blank(INNER_W, INNER_H)
    s.fill(kit.role(BACKING))
    tq = math.floor(t * FRAME_RATE) / FRAME_RATE
    frame = int(tq * FRAME_RATE)
    pid = getattr(member, "portrait", None)
    if pid in JARS and getattr(member, "flame", None) is not None:
        _jar(s, JARS[pid], member.flame.glass, mood, tq, talk, frame, member)
    elif getattr(member, "helmet", None) is not None:
        _helmet(s, member, mood, tq, talk, frame)
    elif pid == "radio":
        _radio(s, member, tq, talk, frame)
    return s


def draw_portrait(pen: kit.Pen, x: int, y: int, member, mood, t: float, talk: float = 0.0,
                  number: str | None = None) -> pygame.Rect:
    """A speaker in a sprue frame with its part number on the tab, top-left at logical (x, y)."""
    b = kit.SPRUE_BAR
    pen.blit(upscale(figure(member, mood, t, talk), pen.k), x + b, y + b)
    pen.sprue(x, y, FRAME_W, FRAME_H, number=number, gates="lr")
    return pygame.Rect(x, y, FRAME_W, FRAME_H)


RUNNER_W, RUNNER_H = 6, 11


def draw_runner(pen: kit.Pen, x: int, feet: int, member, t: float, waving: bool = False) -> None:
    """A tiny crew member (helmet, suit, legs) with its feet at logical (x, feet), running a two-step cycle."""
    s = blank(RUNNER_W + 2, RUNNER_H)
    style = member.helmet
    step = int(t * 8.0) % 2
    paint(s, disc_mask(5), kit.role(style.shell), 1, 0)
    s.fill(kit.role(style.visor), (3, 1, 3, 2))
    s.fill(kit.role(SUIT), (1, 5, 5, 3))
    s.fill(kit.role(style.stripe), (1, 5, 5, 1))
    for lx, reach in (((1, 3), (4, 2)) if step else ((2, 2), (4, 3))):
        s.fill(kit.role(SUIT), (lx, 8, 1, reach))
    if waving:
        up = int(t * 5.0) % 2
        s.fill(kit.role(SUIT), (6, 2 + up, 1, 4 - up))
    pen.blit(upscale(s, pen.k), x - RUNNER_W // 2, feet - RUNNER_H)
