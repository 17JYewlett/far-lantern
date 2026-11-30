"""Story dialogue on the bottom decal strip, and the story card. Drawn with the kit, in logical pixels.

    lay = Layout.for_canvas(pen.w, pen.h)
    draw_strip(pen, lay)
    draw_speaker(pen, lay, speaker, mood, t, talk)        # the portrait in its sprue frame + numbered name decal
    draw_text(pen, lay, rows, shown, x)                    # the line typing out
    draw_next_hint(pen, lay, t, key)                       # [SPACE] once the line is out (key: the cap to draw)
    rects = draw_choices(pen, lay, choices, hover, pick)   # instruction call-outs: (1) [1] label; on a pad
                                                           # (pick: its button's cap) no digits, the
                                                           # highlighted choice shows that button
    draw_caption(pen, lay, name, rows, right)              # the line a menu answers, above the strip
    draw_chapter(pen, story_title, title)                  # top left: the story, the scene's title
    draw_title_stamp(pen, title, age)                      # @title's moment, big, over everything
    draw_clock(pen, label, value, state)                   # the stencil clock decal, top right
    draw_card(pen, card, keys)                             # the story card at the end (keys: the caps to draw)

The scene passes the caps of the device in use (a pad's button pictures,
"pad:..."); left out, they are LABELS' keyboard caps.

`Typewriter` is the typing itself (pure: no drawing). Colours are theme roles;
the numbers are the table below; the words are text.py's and the scripts'.
LABELS holds the few short labels story mode had no words for yet; text.py's
STORY_UI_LABELS, when it exists, overrides them (as strings.HUD_LABELS
overrides style.LABELS).
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from game.content.story import text
from game.ui import fonts, kit, portraits, stencil

# --------------------------------------------------------------------------
# Tuning (logical pixels and seconds)
# --------------------------------------------------------------------------
STRIP_H = 80                 # the dialogue strip along the bottom edge
EDGE = 6                     # gap to the canvas edges
PORTRAIT_RISE = 4            # the portrait frame's bottom sits this far above the canvas bottom
TEXT_GAP = 10                # portrait frame to the text column
PAD_TOP = 8                  # strip top edge to the speaker's capitals
NAME_GAP = 6                 # speaker row to the first text row
PITCH = 13                   # text row pitch (caps 10 + descenders, no overlap)
MAX_ROWS = 4
ROLE_GAP = 8                 # name to role on the speaker row
CHOICE_PITCH = 17            # a choice row: circled number, keycap, label
CHOICE_TOP = 6
CAPTION_PAD = 3
TITLE_STAMP_S = 1.8          # @title is stamped big for this long, then sits in the chapter decal
TITLE_Y = 0.16               # ... at this share of the canvas height
BLINK_HZ = 2.0
CROSSES = (0.25, 0.5, 0.75)  # registration crosses on the strip's top edge, as shares of its width
CARD_W, CARD_H = 340, 220    # the story card: width; height at most (it is as tall as its content)
CARD_IN = 14
CARD_KEY_GAP = 4             # a key cap to its label
CARD_KEYS_SPACE = 12         # one key's label to the next key
CARD_KEYS_GAP = 10           # the times to the keys
CARD_RULE_GAP = 5            # the heading to the rule, the rule to the line
CARD_TAG_GAP = 10            # the heading to the story's roundel tag
NEXT_HINT_ROOM = 9           # the next-line key cap's blinking notch and a gap: a narrator line stops this far
                             # short of the cap, which sits at the right end of its first row

# Labels story mode had no words for yet (keycap names are key names, not labels).
LABELS: dict[str, str] = {
    "next_key": "Space",
    "menu": "Back to the menu",
    "menu_key": "Enter",
    "again": "Play it again",
    "again_key": "R",
    "time": "TIME",
    "best": "BEST",
}
LABELS.update(getattr(text, "STORY_UI_LABELS", {}) or {})


def label(key: str) -> str:
    return LABELS[key]


# --------------------------------------------------------------------------
# Typing
# --------------------------------------------------------------------------
class Typewriter:
    """Characters of a line shown so far, at a pace; `finish()` shows the rest. Pure."""

    def __init__(self, length: int, chars_per_s: float) -> None:
        self.length = max(0, int(length))
        self.cps = max(1.0, float(chars_per_s))
        self.shown_f = 0.0

    @property
    def shown(self) -> int:
        return min(self.length, int(self.shown_f))

    @property
    def done(self) -> bool:
        return self.shown >= self.length

    def update(self, dt: float) -> int:
        """Advance; returns the number of characters shown now."""
        if dt > 0.0:
            self.shown_f = min(float(self.length), self.shown_f + dt * self.cps)
        return self.shown

    def finish(self) -> None:
        self.shown_f = float(self.length)


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Layout:
    w: int
    h: int
    strip_top: int
    portrait: pygame.Rect
    text_x: int
    text_right: int

    @classmethod
    def for_canvas(cls, w: int, h: int) -> "Layout":
        top = h - STRIP_H
        p = pygame.Rect(EDGE, h - portraits.FRAME_H - PORTRAIT_RISE, portraits.FRAME_W, portraits.FRAME_H)
        return cls(w, h, top, p, p.right + TEXT_GAP, w - EDGE - 2)

    @property
    def text_w(self) -> int:
        return self.text_right - self.text_x

    @property
    def first_row(self) -> int:
        return self.strip_top + PAD_TOP + kit.CAP + NAME_GAP

    def wrap(self, s: str, narrator: bool = False) -> list[str]:
        """The line wrapped to the text column (a narrator line uses the whole strip, short of the
        next-line key cap at the right end of its first row)."""
        width = narrator_width(self.w) if narrator else self.text_w
        return fonts.pixel_face(1).wrap(s, width)[:MAX_ROWS + 1]


def narrator_width(w: int) -> int:
    """How wide a narrator line may run on a canvas `w` wide: from text_x(narrator) to just short of the
    [SPACE] cap (draw_next_hint) and its notch."""
    cap_w = kit.keycap(label("next_key"), 1).get_width()
    return (w - EDGE - cap_w - NEXT_HINT_ROOM) - text_x_narrator()


def text_x_narrator() -> int:
    return EDGE + 4


@dataclass(frozen=True)
class Speaker:
    """Who is talking: the cast member, its part number, its name plate and role."""

    member: object
    number: str
    name: str
    role: str


# --------------------------------------------------------------------------
# The strip and the line
# --------------------------------------------------------------------------
def draw_strip(pen: kit.Pen, lay: Layout) -> None:
    pen.strip(lay.strip_top, STRIP_H, crosses=tuple(int(lay.w * c) for c in CROSSES))


def draw_speaker(pen: kit.Pen, lay: Layout, sp: Speaker, mood, t: float, talk: float,
                 name_row: bool = True) -> None:
    """The portrait in its sprue frame, and the numbered name decal over the text."""
    tab = sp.number.lstrip("0") or "0"                       # the sprue's tab holds one digit
    portraits.draw_portrait(pen, lay.portrait.x, lay.portrait.y, sp.member, mood, t, talk, tab)
    if not name_row:
        return
    y = lay.strip_top + PAD_TOP
    head = kit.readout_head(sp.number, sp.name.upper(), pen.k)
    r = pen.blit(head, lay.text_x, y - kit.CAP_TOP)
    if sp.role:
        pen.text(r.right + ROLE_GAP, y, sp.role, kit.role("ink_soft"))


def text_x(lay: Layout, narrator: bool) -> int:
    return text_x_narrator() if narrator else lay.text_x


def draw_text(pen: kit.Pen, lay: Layout, rows: list[str], shown: int, x: int, top: int | None = None,
              color=None) -> None:
    """Rows of a line with only the first `shown` characters visible (rows joined by one space)."""
    face = fonts.pixel_face(1)
    col = kit.role("ink") if color is None else color
    y = lay.first_row if top is None else top
    left = shown
    for row in rows[:MAX_ROWS]:
        if left <= 0:
            break
        surf = kit.text(row, col, pen.k)
        n = min(len(row), left)
        w = surf.get_width() if n >= len(row) else face.width(row[:n]) * pen.k
        pen.dest.blit(surf, (x * pen.k, (y - kit.CAP_TOP) * pen.k), pygame.Rect(0, 0, w, surf.get_height()))
        left -= len(row) + 1
        y += PITCH


def draw_next_hint(pen: kit.Pen, lay: Layout, t: float, key: str | None = None) -> None:
    """[SPACE] at the right of the speaker row, with a blinking arrowhead: the line is out, go on. ``key``
    is the cap to draw (a pad's button picture); LABELS' "next_key" when left out. A narrator line wraps
    short of the keyboard's cap, so a picture (no wider) never covers it."""
    cap = kit.keycap(key or label("next_key"), pen.k)
    x = lay.w - EDGE - cap.get_width() // pen.k
    pen.blit(cap, x, lay.strip_top + PAD_TOP - (kit.KEY_H - kit.CAP) // 2)
    if int(t * BLINK_HZ * 2) % 2 == 0:
        pen.notch(x - 5, lay.strip_top + PAD_TOP + kit.CAP // 2 + 1, "down", kit.role("ink"))


def draw_choices(pen: kit.Pen, lay: Layout, choices: list[str], hover: int | None = None,
                 pick: str | None = None) -> list[pygame.Rect]:
    """Instruction call-outs in the strip, one row each: circled number, its key, the label. With ``pick``
    (a pad's button picture that picks the highlighted choice) the digit caps are dropped and only the
    highlighted row shows that button; the labels stay where they were."""
    ink = kit.role("ink")
    rects = []
    for i, s in enumerate(choices):
        y = lay.strip_top + CHOICE_TOP + i * CHOICE_PITCH
        row = pygame.Rect(lay.text_x - 3, y - 1, lay.text_right - lay.text_x + 3, CHOICE_PITCH - 1)
        if i == hover:
            pen.decal(row.x, row.y, row.w, row.h, kit.role("decal_edge"), False)
        pen.blit(kit.circled(i + 1, pen.k, ink), lay.text_x, y)
        kx = lay.text_x + kit.CIRCLE_D + kit.CALLOUT_GAP
        right = kx + kit.keycap(str(i + 1)).get_width()
        if pick is None:
            right = pen.keycap(kx, y, str(i + 1), ink).right
        elif i == hover:
            pen.keycap(kx, y, pick, ink)
        pen.text(right + 5, y + (kit.KEY_H - kit.CAP) // 2, s, ink)
        rects.append(row)
    return rects


def draw_caption(pen: kit.Pen, lay: Layout, name: str, rows: list[str], right: int) -> None:
    """The line a menu answers, kept above the strip on an ink bar: NAME in decal blue, then the text."""
    if not rows:
        return
    h = len(rows) * PITCH + 2 * CAPTION_PAD - (PITCH - kit.CAP)
    w = max(kit.text_width(r) for r in rows) + 2 * CAPTION_PAD + 2
    x, y = lay.text_x - CAPTION_PAD, lay.strip_top - 6 - h
    w = min(w, right - x)
    pen.decal(x, y, w, h, kit.role("ink"), False)
    ty = y + CAPTION_PAD
    for i, row in enumerate(rows):
        pen.text(x + CAPTION_PAD + 1, ty + i * PITCH, row, kit.role("sky_ink"))
    if name:
        nw = kit.text_width(name.upper()) + 2 * CAPTION_PAD
        pen.decal(x, y - kit.CAP - 2 * CAPTION_PAD + 1, nw, kit.CAP + 2 * CAPTION_PAD, kit.role("ink"), False)
        pen.text(x + CAPTION_PAD, y - kit.CAP - CAPTION_PAD + 1, name.upper(), kit.role("decal"))


def caption_rows(lay: Layout, s: str, right: int) -> list[str]:
    return fonts.pixel_face(1).wrap(s, max(60, right - lay.text_x - 2 * CAPTION_PAD - 2))[:MAX_ROWS]


# --------------------------------------------------------------------------
# Chapter, clock
# --------------------------------------------------------------------------
def draw_chapter(pen: kit.Pen, story_title: str, title: str | None) -> pygame.Rect:
    """Top left: the story's name, and under it the scene's title when it has its own."""
    soft, ink = kit.role("ink_soft"), kit.role("ink")
    head = story_title.upper()
    if title and title.upper() == head:
        title = None                                         # "@title Frost Morning" in Frost Morning
    tw = stencil.width(title.upper(), kit.MEDIUM) if title else 0
    w = max(kit.text_width(head), tw) + 2 * kit.CLOCK_PAD + 2
    h = kit.CAP + 2 * kit.CLOCK_PAD + 2 + (kit.CLOCK_GAP + kit.MEDIUM if title else 0)
    r = pen.decal(EDGE, EDGE, w, h)
    pen.text(EDGE + 1 + kit.CLOCK_PAD, EDGE + 1 + kit.CLOCK_PAD, head, soft)
    if title:
        pen.stencil(EDGE + 1 + kit.CLOCK_PAD, EDGE + 1 + kit.CLOCK_PAD + kit.CAP + kit.CLOCK_GAP, title, kit.MEDIUM, ink)
    return r


def draw_title_stamp(pen: kit.Pen, title: str | None, age: float) -> None:
    """@title's moment: stamped big in the upper middle for TITLE_STAMP_S, over everything else."""
    if not title or age >= TITLE_STAMP_S:
        return
    ink = kit.role("ink")
    big = stencil.width(title.upper(), kit.LARGE) + 2 * kit.CLOCK_PAD + 4
    bh = kit.LARGE + 2 * kit.CLOCK_PAD + 4
    x, y = (pen.w - big) // 2, int(pen.h * TITLE_Y)
    pen.decal(x, y, big, bh, kit.role("paper"), ink)
    pen.stencil(x + kit.CLOCK_PAD + 2, y + kit.CLOCK_PAD + 2, title, kit.LARGE, ink)


CLOCK_STATE = {"calm": "normal", "warning": "warning", "danger": "danger", "out": "danger"}


def draw_clock(pen: kit.Pen, label_text: str, value: str, state: str) -> pygame.Rect:
    """The be-fast clock decal, top right (DAWN IN 03:12)."""
    return pen.clock(pen.w - EDGE, EDGE, label_text, value, CLOCK_STATE.get(state, "normal"), align="right")


# --------------------------------------------------------------------------
# The story card
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Card:
    story_title: str
    ending_title: str
    ending_line: str
    time: str
    best: str                     # "": no BEST readout (a lost ending's card)
    new_best: bool


def card_rect(w: int, h: int, content_h: int = CARD_H) -> pygame.Rect:
    """The story card's page, centred: CARD_W wide, as tall as its content (``content_h``)."""
    cw, ch = min(CARD_W, w - 2 * EDGE), min(content_h, h - 2 * EDGE)
    return pygame.Rect((w - cw) // 2, (h - ch) // 2, cw, ch)


def draw_card(pen: kit.Pen, card: Card, keys: list[tuple[str, str]] | None = None) -> pygame.Rect:
    """The end of a run, as a page of the instruction sheet: the ending as the heading, the story's
    name with its roundel on the number line (as the flight card names its world), a rule; the
    ending's line; TIME and BEST (a NEW BEST decal beside them; no BEST when ``best`` is ""); the keys
    right under them. ``keys``: (cap, words) to draw, default LABELS' (Enter, back to the menu; R, play
    it again)."""
    ink, soft = kit.role("ink"), kit.role("ink_soft")
    w = min(CARD_W, pen.w - 2 * EDGE)
    inner = w - 2 * (CARD_IN + 4)
    tag = card.story_title.upper()
    tag_w = kit.ROUNDEL_D + 4 + kit.text_width(tag) - 1
    heading = card.ending_title.upper()
    big = kit.LARGE if stencil.width(heading, kit.LARGE) + CARD_TAG_GAP + tag_w <= inner else kit.MEDIUM
    rows = fonts.pixel_face(1).wrap(card.ending_line, inner)[:3]
    head_h = max(big, kit.ROUNDEL_D)
    keys = keys or card_keys()
    key_rows = _key_rows(keys, inner)
    body = CARD_RULE_GAP + 1 + CARD_RULE_GAP + len(rows) * PITCH + 4 + kit.readout_height()
    h = (CARD_IN - 4) + head_h + body + CARD_KEYS_GAP + len(key_rows) * (kit.KEY_H + 3) - 3 + (CARD_IN - 2)
    r = card_rect(pen.w, pen.h, h)
    pen.sheet(r.x, r.y, r.w, r.h)
    x, y = r.x + CARD_IN + 4, r.y + CARD_IN - 4
    right = x + inner
    pen.stencil(x, y + (head_h - big) // 2, heading, big, ink)
    ty = y + (head_h - kit.CAP) // 2                       # the number line: the story's roundel tag
    t = pen.text(right, ty, tag, ink, align="right")
    pen.roundel(t.x - 4 - kit.ROUNDEL_D, y + (head_h - kit.ROUNDEL_D) // 2)
    y += head_h + CARD_RULE_GAP
    pen.line(x, y, right - 1, y, ink)
    y += 1 + CARD_RULE_GAP
    for row in rows:
        pen.text(x, y, row, ink)
        y += PITCH
    y += 4
    tr = pen.readout(x, y, "", label("time"), card.time, "")
    b = pen.readout(tr.right + 24, y, "", label("best"), card.best, "") if card.best else tr   # "": no BEST
    if card.new_best and card.best:
        stamp = text.CARD_NEW_BEST.upper()
        sw = stencil.width(stamp, kit.SMALL) + 2 * kit.CLOCK_PAD + 2
        sy = y + kit.readout_height() - (kit.SMALL + 2 * kit.CLOCK_PAD + 2)      # on the readouts' baseline
        pen.decal(b.right + 10, sy, sw, kit.SMALL + 2 * kit.CLOCK_PAD + 2, kit.role("hazard"), ink)
        pen.stencil(b.right + 11 + kit.CLOCK_PAD, sy + 1 + kit.CLOCK_PAD, stamp, kit.SMALL, ink)
    y += kit.readout_height() + CARD_KEYS_GAP
    for row in key_rows:
        kx = x
        for key, what in row:
            cap = pen.keycap(kx, y, key, ink)
            lab = pen.text(cap.right + CARD_KEY_GAP, y + (kit.KEY_H - kit.CAP) // 2, what, ink)
            kx = lab.right + CARD_KEYS_SPACE
        y += kit.KEY_H + 3
    return r


def card_keys() -> list[tuple[str, str]]:
    """The story card's keys as the keyboard has them: (cap, words)."""
    return [(label(key), label(what)) for key, what in (("menu_key", "menu"), ("again_key", "again"))]


def _key_rows(keys: list[tuple[str, str]], width: int) -> list[list[tuple[str, str]]]:
    """The card's keys in rows no wider than ``width`` (one row when they fit)."""
    rows: list[list[tuple[str, str]]] = [[]]
    x = 0
    for key, what in keys:
        w = kit.keycap(key).get_width() + CARD_KEY_GAP + kit.text_width(what) - 1
        if rows[-1] and x + CARD_KEYS_SPACE + w > width:
            rows.append([])
            x = 0
        x += (CARD_KEYS_SPACE if rows[-1] else 0) + w
        rows[-1].append((key, what))
    return rows
