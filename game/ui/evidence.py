"""The evidence board: an instruction sheet's parts list, with a diagram of the item being shown.

Frost Morning's meeting is won with things put on the table (docs/STORY.md):
Director Sconce opens it with his chart of the damaged flights only, and the
player answers with the scorched test seal in meltwater and Gauge's chart of
every flight. The board is a paper sheet (kit.sheet): a
numbered parts list of what the player holds (the item being shown now gets a
filled arrowhead), and under it a one-ink diagram of that item:

    a chart      temperature across, seal damage up, one square per flight, a
                 dashed line at tomorrow's dawn (dashed is predicted)
    the memo     a clipped, dog-eared slip of paper: MEMO and when, To and From
                 (dropped when the sheet is short), the warning, and "Read:"
                 with the director's initials in his pen (text.MEMO_*)
    a seal demo  three numbered panels that appear one by one, each with a short
                 caption (text.DEMO_CAPTIONS) under a heading (text.DEMO_HEADING):
                 squeeze the seal in a clamp, let go (seal_squeeze: it springs
                 back), or drop it in meltwater (seal_cup: it stays squashed)

    draw_board(pen, rect, story_evidence, held, shown, demo, demo_t)
    board_rect(w, h, top, bottom)     where it goes on a logical canvas
    CHARTS                            the items shown full height (board_rect's "chart"): PLOTS and PAPERS
    diagram_for(shown, demo)          board_rect's diagram for what is on the table ("paper" fits the memo)

Words come from game/content/story/text.py and the chart's data from
evidence.py; numbers are the table below. Logical pixels throughout.
"""
from __future__ import annotations

import numpy as np
import pygame

from game.content.story import evidence as ev
from game.content.story import text, tuning
from game.ui import fonts, kit
from game.ui.draw import blank, paint, upscale

# --------------------------------------------------------------------------
# Tuning (logical pixels)
# --------------------------------------------------------------------------
BOARD_W = 262                 # widest the sheet gets ...
BOARD_SHARE = 0.46            # ... and at most this share of the canvas width
EDGE = 6                      # gap to the canvas edge
INSET = 9                     # text inset from the sheet's edge
HEAD_X = 18                   # the header starts clear of the corner registration marks
ROW = 11                      # parts-list row pitch
FIRST_PART = 21               # the parts list's numbers start here (instruction-sheet style)
DOT = 5                       # a flight on the chart: a DOT x DOT square
DEGREES = "°C"                # after the last temperature tick
CHART_FULL_H = 96             # a chart this tall also gets its axis label
PLOTS = ("chart_all", "chart_damaged")      # drawn by draw_chart
PAPERS = ("memo",)                          # drawn by draw_memo
# Every item shown full height under the parts list: a scene asks board_rect for the "chart" diagram when
# the item on the table is one of these (game/scenes/story.py). The name is older than the memo.
CHARTS = PLOTS + PAPERS
LIST_FULL_H = 170             # a shorter sheet showing a chart lists only the chart
CLEAR = kit.SHEET_INSET + kit.SHEET_MARK + 1   # keep clear of the sheet's bottom registration marks
X_TICKS = (0, 10, 20, 30)     # degrees C labelled along the bottom
PANEL_GAP = 6
PANEL_STEP_S = 0.7            # a demo's panels appear this far apart
SEAL_RING = 2                 # the seal's ring thickness
CLAMP_W = 4
DEMO_PANELS: dict[str, tuple[str, str, str]] = {      # what each panel shows
    "seal_squeeze": ("open", "squeezed", "sprung"),
    "seal_cup": ("squeezed", "drop", "cup"),
    "seal_stiff": ("squeezed", "open_flat", "flat"),
}
DEFAULT_DEMO_HEADING = "Booster joint seal"
DEFAULT_DEMO_CAPTIONS: dict[str, tuple[str, str, str]] = {
    "seal_squeeze": ("Ring", "Pressed", "Rebounds"),
    "seal_cup": ("Pressed", "Ice water", "Stays flat"),
    "seal_stiff": ("Pressed", "Released", "Stays flat"),
}
DEMO_HEAD_H = kit.SMALL + 8   # standalone diagram heading + rule when no evidence list is shown yet
DEMO_CAP_H = kit.CAP + 2      # caption row beneath the three numbered seal panels
DEMO_AREA_H = 64              # the height of a demo's three panels and their captions
MEMO_W = 210                  # the memo slip's width (centred in the diagram area; wider only on a short sheet)
MEMO_MIN_W = 100              # narrower than this, the memo is not drawn
MEMO_TOP_GAP = 4              # at most this far under the parts list's rule (it hangs at the top of a tall sheet)
MEMO_PAD = 5                  # text inset inside the slip
MEMO_ROW = kit.CAP + 3        # the memo's row pitch
MEMO_RULE = 3                 # space either side of a rule across the slip
MEMO_EAR = 7                  # the dog-eared top-right corner
MEMO_SHADOW = 2               # the slip's hard edge on the sheet (no soft shadows)
MEMO_CLIP = (5, 13)           # the paper clip over the slip's top edge: width, height
MEMO_CLIP_OVER = 4            # ... how far it reaches above the slip
MEMO_SQUIGGLE = (0, 1, 1, 0, -1, -1)   # the pen stroke under the initials, a row offset per pixel


def board_rect(w: int, h: int, top: int, bottom: int, items: int = 0, diagram: str | None = None) -> pygame.Rect:
    """The board's rect on a w x h canvas, on the right, between `top` and `bottom`, sized to what it holds.

    items    how many parts the list shows (0: standalone demo heading when diagram == 'demo', else none)
    diagram  "chart" (it takes the rest of the height), "paper" (the memo's height), "demo" (DEMO_AREA_H
             of panels) or None; diagram_for(shown, demo) picks it"""
    bw = min(BOARD_W, int(w * BOARD_SHARE))
    head = (kit.SMALL + 5 + items * ROW + 8) if items else (DEMO_HEAD_H if diagram == "demo" else 0)
    if diagram == "chart":
        bh = bottom - top
    elif diagram == "paper":
        aw = bw - 2 * INSET - MEMO_SHADOW
        bh = INSET + head + MEMO_CLIP_OVER + memo_height(min(MEMO_W, aw), True) + MEMO_SHADOW + MEMO_TOP_GAP + CLEAR
    else:
        bh = INSET + head + (DEMO_AREA_H if diagram == "demo" else 0) + CLEAR
    return pygame.Rect(w - bw - EDGE, top, bw, max(40, min(bh, bottom - top)))


def diagram_for(shown: str | None, demo: str | None) -> str | None:
    """The board_rect diagram for what is on the table: "demo", "chart", "paper" (the memo) or None.
    (A scene that still asks for "chart" for every CHARTS item gets a full-height board with the memo
    at its top: that works too.)"""
    if demo in DEMO_PANELS:
        return "demo"
    if shown in PAPERS:
        return "paper"
    return "chart" if shown in PLOTS else None


# --------------------------------------------------------------------------
# The chart
# --------------------------------------------------------------------------
def draw_chart(pen: kit.Pen, r: pygame.Rect, chart_id: str) -> None:
    """Seal damage against launch-morning temperature for one chart, inside r (the parts list names it)."""
    ink, soft = kit.role("ink"), kit.role("ink_soft")
    (t0, t1), (d0, d1) = ev.chart_range()
    labels = text.DAMAGE_LABELS
    label_w = max(kit.text_width(s) for s in labels) + 3
    room = r.h >= CHART_FULL_H                               # room for the axis's own label under the ticks
    px0, px1 = r.x + label_w, r.right - kit.text_width(" " + DEGREES) - 6
    fx = int(round(px0 + (tuning.LAUNCH_AIR_C["dawn"] - t0) / (t1 - t0) * (px1 - px0)))
    note = fonts.pixel_face(1).wrap(text.CHART_FORECAST_LABEL, r.right - fx - 3)
    top = r.y + len(note) * (kit.CAP + 3) + 1                # rows above the plot for the forecast's label
    bottom = r.bottom - (kit.CAP + 5) * (2 if room else 1)
    if bottom - top < 2 * kit.CAP or px1 - px0 < 40:
        return

    def sx(c: float) -> int:
        return int(round(px0 + (c - t0) / (t1 - t0) * (px1 - px0)))

    def sy(d: float) -> int:
        return int(round(bottom - (d - d0) / max(d1 - d0, 1) * (bottom - top)))

    pen.line(px0, top, px0, bottom, ink)
    pen.line(px0, bottom, px1, bottom, ink)
    every = (bottom - top) / max(d1 - d0, 1) >= kit.CAP + 2      # room for every damage label?
    for d in range(d0, d1 + 1):
        y = sy(d)
        pen.line(px0 - 2, y, px0, y, ink)
        if every or d in (d0, d1):
            pen.text(px0 - 3, y - kit.CAP // 2, labels[d], ink, align="right")
    for i, c in enumerate(X_TICKS):
        if t0 <= c <= t1:
            x = sx(c)
            pen.line(x, bottom, x, bottom + 2, ink)
            tr = pen.text(x, bottom + 4, str(c), ink, align="center")
            if i == len(X_TICKS) - 1:
                pen.text(tr.right + 3, bottom + 4, DEGREES, soft)
    if room:
        pen.text((px0 + px1) // 2, bottom + 4 + kit.CAP + 4, text.CHART_X_LABEL, soft, align="center")
    pen.line(fx, r.y, fx, bottom - 1, ink, dashed=True)     # tomorrow at dawn: predicted, so dashed
    for i, row in enumerate(note):                           # above the plot: no flight is ever there
        pen.text(fx + 3, r.y + i * (kit.CAP + 3), row, soft)
    for f in ev.chart_points(chart_id):
        x, y = sx(f.temp_c), sy(f.damage)
        pen.dest.fill(ink, ((x - DOT // 2) * pen.k, (y - DOT // 2) * pen.k, DOT * pen.k, DOT * pen.k))


# --------------------------------------------------------------------------
# The memo
# --------------------------------------------------------------------------
def _memo_slip(w: int, h: int) -> pygame.Surface:
    """The memo's paper at logical size: edge, hard shadow, header band, dog-eared corner and paper clip.
    The slip's top-left is at (0, MEMO_CLIP_OVER) on the returned surface (the clip reaches above it)."""
    over, sh, ear = MEMO_CLIP_OVER, MEMO_SHADOW, MEMO_EAR
    s = blank(w + sh, h + sh + over)
    paper, rule, edge = kit.role("paper"), kit.role("paper_rule"), kit.role("ink_soft")
    s.fill(rule, (sh, over + sh, w, h))                              # the hard edge, down and to the right
    s.fill(paper, (0, over, w, h))
    pygame.draw.rect(s, edge, (0, over, w, h), 1)
    band = kit.SMALL + 2 * MEMO_RULE
    s.fill(rule, (1, over + 1, w - 2, band))                         # the header band
    s.fill(edge, (1, over + 1 + band, w - 2, 1))
    clear = (0, 0, 0, 0)
    s.fill(clear, (w, over, sh, ear + sh))                           # no hard edge beside the folded corner
    for i in range(ear):                                             # the top-right corner, folded down:
        for j in range(i, ear):
            s.set_at((w - ear + j, over + i), clear)                 # cut away above the fold ...
        for j in range(i + 1):
            s.set_at((w - ear + j, over + i), paper)                 # ... and the flap below it (its back)
    for i in range(ear):                                             # the fold and the flap's two edges
        for p in ((w - ear + i, over + i), (w - ear, over + i), (w - ear + i, over + ear - 1)):
            s.set_at(p, edge)
    cw, ch = MEMO_CLIP                                               # the paper clip, top left
    cx = MEMO_PAD + 2
    s.fill(edge, (cx + 1, 0, cw - 2, 1))
    s.fill(edge, (cx + 1, ch - 1, cw - 2, 1))
    s.fill(edge, (cx, 1, 1, ch - 2))
    s.fill(edge, (cx + cw - 1, 1, 1, ch - 2))
    s.fill(edge, (cx + cw // 2, 3, 1, ch - 6))                       # its inner loop
    return s


def memo_height(w: int, header: bool = True) -> int:
    """The memo slip's height at width w (logical px), with or without its To and From rows."""
    body = fonts.pixel_face(1).wrap(text.MEMO_BODY, w - 2 * MEMO_PAD - 2)
    h = 1 + kit.SMALL + 2 * MEMO_RULE + 1 + MEMO_RULE                 # the header band and the space under it
    if header:
        h += 2 * MEMO_ROW + MEMO_RULE + 1
    return h + len(body) * MEMO_ROW + MEMO_RULE + MEMO_ROW + 2 + MEMO_PAD


def draw_memo(pen: kit.Pen, r: pygame.Rect) -> None:
    """Tallow's memo from last winter inside r: who it is to and from, the warning, and the director's
    initials where he signed it as read. When r is short the slip widens first (the warning takes fewer
    rows), then the To and From rows go; nothing is drawn when even the warning and the initials do not
    fit. The slip is centred across r, at its top (MEMO_TOP_GAP)."""
    ink, soft, pen_ink = kit.role("ink"), kit.role("ink_soft"), kit.role("roundel")
    room = r.h - MEMO_CLIP_OVER - MEMO_SHADOW
    widest = r.w - MEMO_SHADOW
    tries = [(min(MEMO_W, widest), True), (widest, True), (min(MEMO_W, widest), False), (widest, False)]
    fits = [(w, header) for w, header in tries if w >= MEMO_MIN_W and memo_height(w, header) <= room]
    if not fits:
        return
    w, header = fits[0]
    h = memo_height(w, header)
    x, top = r.x + (widest - w) // 2, r.y + min((room - h) // 2, MEMO_TOP_GAP)
    pen.blit(upscale(_memo_slip(w, h), pen.k), x, top)
    y0 = top + MEMO_CLIP_OVER
    tx, right = x + MEMO_PAD + 1, x + w - MEMO_PAD - 1
    band = kit.SMALL + 2 * MEMO_RULE
    clip_right = x + MEMO_PAD + 2 + MEMO_CLIP[0] + 3
    hr = pen.stencil(clip_right, y0 + 1 + MEMO_RULE, text.MEMO_HEADING.upper(), kit.SMALL, ink)
    when_x = right - MEMO_EAR + 2
    if when_x - kit.text_width(text.MEMO_WHEN) > hr.right + MEMO_PAD:     # when it was written, if it clears
        pen.text(when_x, y0 + 1 + (band - kit.CAP) // 2 + 1, text.MEMO_WHEN, soft, align="right")
    y = y0 + 1 + band + 1 + MEMO_RULE
    if header:
        pen.text(tx, y, text.MEMO_TO, soft)
        pen.text(tx, y + MEMO_ROW, text.MEMO_FROM, soft)
        y += 2 * MEMO_ROW
        pen.line(tx, y, right, y, kit.role("paper_rule"))
        y += MEMO_RULE + 1
    for row in fonts.pixel_face(1).wrap(text.MEMO_BODY, w - 2 * MEMO_PAD - 2):
        pen.text(tx, y, row, ink)
        y += MEMO_ROW
    y += MEMO_RULE
    rr = pen.text(tx, y, text.MEMO_READ, soft)
    ir = pen.text(rr.right + 4, y, text.MEMO_INITIALS, pen_ink)
    sy = ir.bottom + 2                                               # his pen stroke under the initials
    for i in range(ir.w + 4):
        dy = MEMO_SQUIGGLE[i % len(MEMO_SQUIGGLE)]
        pen.dest.fill(pen_ink, ((ir.x - 1 + i) * pen.k, (sy + dy) * pen.k, pen.k, pen.k))


# --------------------------------------------------------------------------
# The seal demos
# --------------------------------------------------------------------------
def _ellipse_ring(w: int, h: int, t: int) -> np.ndarray:
    ys, xs = np.mgrid[0:h, 0:w]
    a, b = w / 2.0, h / 2.0
    nx, ny = (xs + 0.5 - a), (ys + 0.5 - b)
    outer = (nx / a) ** 2 + (ny / b) ** 2 <= 1.0
    ai, bi = max(a - t, 0.5), max(b - t, 0.5)
    inner = (nx / ai) ** 2 + (ny / bi) ** 2 <= 1.0
    return outer & ~inner


def _panel(kind: str, w: int, h: int) -> pygame.Surface:
    """One panel of a seal demo at logical size: a one-ink drawing on transparent paper."""
    s = blank(w, h)
    ink, soft, water = kit.role("ink"), kit.role("ink_soft"), kit.role("decal")
    cx, cy = w // 2, h // 2 + 3
    d = min(w, h) // 2
    round_ring = _ellipse_ring(d, d, SEAL_RING)
    flat_ring = _ellipse_ring(d + d // 2, max(5, d // 2), SEAL_RING)
    def put(mask: np.ndarray, x: int, y: int) -> None:
        paint(s, mask, ink, x - mask.shape[1] // 2, y - mask.shape[0] // 2)
    def arrow(x0: int, y0: int, x1: int, y1: int) -> None:
        kit.draw_arrow(s, x0, y0, x1, y1, 1, ink)
    if kind in ("open", "squeezed", "sprung", "open_flat"):
        ring = flat_ring if kind in ("squeezed", "open_flat") else round_ring
        put(ring, cx, cy)
        half = ring.shape[0] // 2 + (1 if kind == "squeezed" else 4)
        pw = flat_ring.shape[1] + 4
        for y in (cy - half - CLAMP_W, cy + half + (ring.shape[0] % 2)):     # the clamp's two jaws
            s.fill(soft, (cx - pw // 2, y, pw, CLAMP_W))
        top, bot = cy - half - CLAMP_W - 1, cy + half + CLAMP_W + 1
        if kind == "squeezed":                                # pressed together: arrows in
            arrow(cx, max(0, top - 7), cx, top)
            arrow(cx, min(h - 1, bot + 7), cx, bot)
        elif kind == "sprung":                                # sprang back: arrows out
            arrow(cx, top, cx, max(0, top - 7))
            arrow(cx, bot, cx, min(h - 1, bot + 7))
    elif kind in ("drop", "cup", "flat"):
        if kind != "flat":                                    # the cup of meltwater with ice in it
            cup = pygame.Rect(cx - d, cy, 2 * d, h - cy - 2)
            s.fill(water, (cup.x + 1, cup.y + 3, cup.w - 2, cup.h - 4))
            pygame.draw.lines(s, ink, False, [cup.topleft, cup.bottomleft, cup.bottomright, cup.topright])
            for ix in (cup.x + 3, cup.right - 8):
                pygame.draw.rect(s, ink, (ix, cup.bottom - 7, 5, 5), 1)
        fh = flat_ring.shape[0]
        y = cy - fh // 2 - 7 if kind == "drop" else (cy + 5 if kind == "cup" else cy)
        put(flat_ring, cx, y)
        if kind == "drop":
            arrow(cx, y + fh // 2 + 1, cx, cy + 2)
    return s


def draw_demo(pen: kit.Pen, r: pygame.Rect, demo: str, demo_t: float) -> None:
    """Three numbered panels inside r with plain captions beneath each; panel n appears PANEL_STEP_S after n-1."""
    kinds = DEMO_PANELS.get(demo)
    if not kinds:
        return
    captions = (getattr(text, "DEMO_CAPTIONS", None) or DEFAULT_DEMO_CAPTIONS).get(demo, ("", "", ""))
    has_caps = any(captions) and r.h >= 36
    pw = (r.w - 2 * PANEL_GAP) // 3
    ph = r.h - (DEMO_CAP_H if has_caps else 0)
    for i, kind in enumerate(kinds):
        if demo_t < i * PANEL_STEP_S:
            break
        x = r.x + i * (pw + PANEL_GAP)
        pen.blit(upscale(_panel(kind, pw, ph - kit.CIRCLE_D // 2), pen.k), x, r.y + kit.CIRCLE_D // 2)
        pen.blit(kit.circled(i + 1, pen.k, kit.role("ink")), x, r.y)
        if has_caps and i < len(captions) and captions[i]:
            pen.text(x + pw // 2, r.bottom - kit.CAP, captions[i], kit.role("ink_soft"), align="center")
        if i < 2:
            pen.notch(x + pw + PANEL_GAP // 2, r.y + ph // 2, "right", kit.role("ink_soft"))


# --------------------------------------------------------------------------
# The board
# --------------------------------------------------------------------------
def draw_board(pen: kit.Pen, r: pygame.Rect, story_evidence, held, shown: str | None,
               demo: str | None, demo_t: float) -> None:
    """The sheet: header, parts list (when anything is held) and the diagram of what is shown.

    story_evidence  the story's evidence ids in order (they set the part numbers)
    held            the ids the run holds (state.evidence)
    shown           the id on the table now (a chart or the memo: CHARTS), or None
    demo            a seal demo playing now, or None"""
    ink = kit.role("ink")
    pen.sheet(r.x, r.y, r.w, r.h)
    items = [e for e in story_evidence if e in held]
    if shown in items and shown in CHARTS and demo not in DEMO_PANELS and r.h < LIST_FULL_H:
        items = [shown]                                      # a short sheet lists only the part on the table
    y = r.y + INSET
    if items:
        pen.stencil(r.x + HEAD_X, y - 2, text.EVIDENCE_BOARD_TITLE.upper(), kit.SMALL, ink)
        y += kit.SMALL + 5
        for e in items:
            n = FIRST_PART + list(story_evidence).index(e)
            x = r.x + INSET + kit.ARROW_LEN + 3
            if e == shown:
                kit.draw_arrow(pen.dest, x - kit.ARROW_LEN - 6, y + kit.CAP // 2, x - 3, y + kit.CAP // 2,
                               pen.k, ink)
            nr = pen.text(x, y, str(n), kit.role("decal_mark"))
            pen.text(nr.right + 4, y, ev.EVIDENCE[e].title, ink)
            y += ROW
        y += 2
        pen.line(r.x + INSET, y, r.right - INSET - 1, y, kit.role("paper_rule"))
        y += 6
    elif demo in DEMO_PANELS:
        heading = getattr(text, "DEMO_HEADING", DEFAULT_DEMO_HEADING)
        pen.stencil(r.x + HEAD_X, y - 2, str(heading).upper(), kit.SMALL, ink)
        y += kit.SMALL + 3
        pen.line(r.x + INSET, y, r.right - INSET - 1, y, kit.role("paper_rule"))
        y += 5
    area = pygame.Rect(r.x + INSET, y, r.w - 2 * INSET, r.bottom - CLEAR - y)
    if demo in DEMO_PANELS:
        draw_demo(pen, pygame.Rect(area.x, area.y, area.w, min(area.h, DEMO_AREA_H)), demo, demo_t)
    elif shown in PAPERS:
        draw_memo(pen, area)
    elif shown in PLOTS:
        draw_chart(pen, area, shown)
