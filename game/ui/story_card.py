"""The story card: the last page of a story's instruction sheet.

It closes a story run (Frost Morning, Red Dust) the way the flight card closes
a flight, on the same kit grid and with the same pieces (game/ui/report.py):
the story's title as a box-art label, the clock as it stood when the story
ended (DAWN IN 01:12, or STORM 00:00 in red when it ran out), the ending
reached as a decal seal with its line, the run's TIME and the BEST in
stencil, every ending of the story as a tick box, and the keys.

    card = story_card.card_dict(story, state, progress.record(story.id), new_best=new_best,
                                best_before=best_before, words=text)
    StoryCard(size, labels=...).draw(ui, card, t)      # t: seconds since the card appeared

``card_dict`` reads the story engine's objects (Story, StoryState,
StoryRecord) and its text module without importing them (game/ui never
imports game/content); the scene passes them in. ``draw`` takes the plain dict.

Card keys (all optional except ``title``)::

    title             the story's title: the box-art label ("Frost Morning")
    ending            the ending's id ("held"); ending_title "Held"; ending_line the sentence under it
    ending_kind       "ending" (the story's best ending: a cobalt seal) | "ending_alt" (the other: decal blue)
    time_text         the run's time ("03:12"); best_text the best after this run ("--:--" if none)
    best_before_text  the best before this run (shown until the seal lands, when new_best)
    new_best          bool: at the moment the seal lands the BEST readout turns into the yellow NEW BEST decal
    clock_label       "DAWN IN" (or "DAWN" once out); clock_text "01:12"; clock_state normal | warning | danger
    endings           [(title, reached ever)] in the story's order: tick boxes
    hints             [(key, label)]; default R "Play again", Esc "Back to the menu" (style.LABELS)

Motion: the page rises, then the ending's seal slides on (the one authored
moment). Nothing else moves.
"""
from __future__ import annotations

import pygame

from game import theme
from game.ui import kit, stencil, style
from game.ui.card_parts import (Baked, clock_text, draw_baked, draw_keys, finish, ink, keyed, label_box, page_size,
                                seal, wrap)
from game.ui.draw import blank, upscale

CLOCK_STATE = {"calm": "normal", "normal": "normal", "warning": "warning", "danger": "danger", "out": "danger"}


def _mmss(seconds) -> str:
    """Run times as the story engine shows them: whole seconds, rounded to nearest."""
    if not isinstance(seconds, (int, float)):
        return clock_text(None)
    return clock_text(int(max(0.0, float(seconds)) + 0.5))


def card_dict(story, state, record, *, new_best: bool, best_before: float | None = None, words,
              hints: list[tuple[str, str]] | None = None, fmt=None) -> dict:
    """The story card for a finished run, from the story engine's objects.

    story        game.content.story.model.Story (title, endings, clock_label, clock_out_label)
    state        the finished StoryState (ending, elapsed, clock)
    record       progress.record(story.id), AFTER progress.finish(state) (best, endings)
    new_best     what progress.finish(state) returned
    best_before  record.best read BEFORE progress.finish(state) (None: first run, or unknown)
    words        game.content.story.text (ENDING_TITLES, ENDING_LINES)
    hints        the keys, default R "Play again" and Esc "Back to the menu"
    fmt          seconds -> "MM:SS" (default: whole seconds, nearest; pass clock.format_seconds to match)
    """
    fmt = fmt or _mmss
    ending = state.ending or ""
    titles = getattr(words, "ENDING_TITLES", {})
    clock = state.clock
    total = float(getattr(clock, "total", 0.0) or 0.0)
    out = bool(getattr(clock, "out", False))
    endings = tuple(getattr(story, "endings", ()) or ())
    found = set(getattr(record, "endings", ()) or ()) | ({ending} if ending else set())
    best = getattr(record, "best", None)
    return {
        "title": story.title,
        "ending": ending,
        "ending_title": titles.get(ending, ending.replace("_", " ").title()),
        "ending_line": getattr(words, "ENDING_LINES", {}).get(ending, ""),
        "ending_kind": "ending" if endings and ending == endings[0] else "ending_alt",
        "time_text": fmt(state.elapsed),
        "best_text": fmt(best) if best is not None else clock_text(None),
        "best_before_text": fmt(best_before) if best_before is not None else clock_text(None),
        "new_best": bool(new_best),
        "clock_label": (story.clock_out_label if out else story.clock_label) if total > 0 else "",
        "clock_text": clock.readout() if total > 0 else "",
        "clock_state": CLOCK_STATE.get(str(getattr(clock, "state", "calm")), "normal"),
        "endings": [(titles.get(e, e), e in found) for e in endings],
        "hints": list(hints) if hints is not None else None,
    }


class StoryCard:
    """Draws the end-of-story card. Bakes are cached per (card content, window size)."""

    def __init__(self, size: tuple[int, int] | None = None, labels: dict[str, str] | None = None) -> None:
        self.size = size
        self.labels = dict(style.LABELS)
        if labels:
            self.labels.update(labels)
        self._cache: dict[tuple, Baked] = {}

    def _hints(self, card: dict) -> list[tuple[str, str]]:
        hints = card.get("hints")
        if hints:
            return [(str(a), str(b)) for a, b in hints]
        return [("R", self.labels["story_again"]), ("Esc", self.labels["story_menu"])]

    @staticmethod
    def _key(card: dict, size: tuple[int, int]) -> tuple:
        def frozen(v):
            if isinstance(v, (list, tuple)):
                return tuple(frozen(x) for x in v)
            return v
        return (tuple(size), theme.ACTIVE.name, tuple(sorted((k, frozen(v)) for k, v in card.items())))

    # ------------------------------------------------------------------- bake
    def _bake(self, card: dict, size: tuple[int, int]) -> Baked:
        k = kit.k_for(size)
        W, lw, lh = page_size(size, k, style.STORY_CARD_W)
        x0, x1 = style.CARD_INSET, W - style.CARD_INSET
        gap = style.CARD_GAP
        L = self.labels
        ink_c, soft = ink("ink"), ink("ink_soft")
        hints = self._hints(card)

        layer = blank(W, lh)
        pen = kit.Pen(layer, 1)
        head_h = stencil.LARGE + 2 * style.CARD_LABEL_PAD - 2
        clock = None
        if card.get("clock_label"):
            clock = kit.clock(str(card["clock_label"]), str(card.get("clock_text") or "00:00"),
                              str(card.get("clock_state") or "normal"), 1)
            pen.blit(clock, x1 - clock.get_width(), style.CARD_TOP)
            head_h = max(head_h, clock.get_height())
        room = (x1 - x0) - (clock.get_width() + 10 if clock is not None else 0)
        label_box(pen, x0, style.CARD_TOP, str(card.get("title") or ""), room, (stencil.LARGE, stencil.MEDIUM))
        rule_y = style.CARD_TOP + head_h + 5
        pen.line(x0, rule_y, x1 - 1, rule_y, ink_c)

        # the ending: its seal (the piece that slides on) and its line beside it
        y = rule_y + gap
        piece = seal(str(card.get("ending_title") or ""), str(card.get("ending_kind") or "ending"), 1, stencil.LARGE)
        piece_xy = (x0, y)
        tx = x0 + piece.get_width() + 12
        lines = wrap(str(card.get("ending_line") or ""), x1 - tx, 4)
        ty = y + max(0, (piece.get_height() - len(lines) * style.CARD_LINE) // 2) + 1
        for i, line in enumerate(lines):
            pen.text(tx, ty + i * style.CARD_LINE, line, ink_c)
        y += max(piece.get_height(), len(lines) * style.CARD_LINE) + gap + 2

        # the run's time and the best; the endings found
        pen.readout(x0, y, "", L["story_time"], str(card.get("time_text") or clock_text(None)), ink=ink_c)
        bx = x0 + style.CARD_READOUT_STEP
        new_best = bool(card.get("new_best"))
        best_now = str(card.get("best_text") or clock_text(None))
        before_best = str(card.get("best_before_text") or clock_text(None)) if new_best else best_now
        endings = [(str(a), bool(b)) for a, b in (card.get("endings") or [])]
        if endings:
            ex = x1 - max(kit.text_width(t) for t, _ in endings) - kit.TICK - 4
            ex = min(ex, x1 - kit.text_width(L["story_endings"]))
            pen.text(ex, y, L["story_endings"], soft)
            for i, (title, got) in enumerate(endings):
                ey = y + kit.CAP + kit.READOUT_GAP + i * style.CARD_ROW
                pen.tick(ex, ey, got, ink_c)
                pen.text(ex + kit.TICK + 4, ey, title, ink_c)
        rows_h = max(kit.readout_height(), kit.CAP + kit.READOUT_GAP + len(endings) * style.CARD_ROW - 3)
        keys_y = y + rows_h + gap + 4
        H = keys_y + kit.KEY_H + style.CARD_INSET - 4
        draw_keys(pen, x0, keys_y, hints)

        before_layer = layer.copy()
        kit.Pen(before_layer, 1).readout(bx, y, "", L["story_best"], before_best, ink=ink_c)
        if new_best:
            pen.blit(kit.clock(L.get("new_best", "NEW BEST"), best_now, "warning", 1, height=stencil.MEDIUM),
                     bx - kit.CLOCK_PAD - 1, y - kit.CLOCK_PAD - 1)
        else:
            pen.readout(bx, y, "", L["story_best"], best_now, ink=ink_c)
        H = min(H, lh - 2 * style.CARD_MARGIN)
        page_xy = ((lw - W) // 2, max(style.CARD_MARGIN, (lh - H) // 2))
        final = finish(layer, W, H)
        final.blit(piece, piece_xy)
        return Baked(*(keyed(upscale(x, k)) for x in (finish(before_layer, W, H), final, piece)), piece_xy, page_xy, k)

    # ------------------------------------------------------------------- draw
    def draw(self, surface: pygame.Surface, card: dict, t: float) -> None:
        """Draw the story card at ``t`` seconds after it appeared."""
        size = surface.get_size()
        self.prepare(card, size)
        draw_baked(surface, self._cache[self._key(card, size)], max(0.0, float(t)))

    def prepare(self, card: dict, size: tuple[int, int]) -> None:
        """Bake ahead of time (optional): the first ``draw`` then costs two blits."""
        key = self._key(card, tuple(size))
        if key not in self._cache:
            if len(self._cache) > 6:
                self._cache.clear()
            self._cache[key] = self._bake(card, tuple(size))

    def duration(self, card: dict | None = None, size: tuple[int, int] | None = None) -> float:
        """Seconds until the card has settled (the seal has landed)."""
        return max(style.CARD_RISE, style.CARD_SEAL_AT + style.CARD_SEAL_TIME)

    def layout(self, card: dict, size: tuple[int, int]) -> dict:
        """Where the baked card sits, in logical pixels (tests, or a scene pointing at it)."""
        self.prepare(card, size)
        b = self._cache[self._key(card, tuple(size))]
        return {"k": b.k, "page": pygame.Rect(*b.page_xy, b.final.get_width() // b.k, b.final.get_height() // b.k),
                "piece": pygame.Rect(b.page_xy[0] + b.piece_xy[0], b.page_xy[1] + b.piece_xy[1],
                                     b.piece.get_width() // b.k, b.piece.get_height() // b.k)}
