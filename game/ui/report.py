"""The flight card: a page of the model kit's instruction sheet, laid over the world after a flight.

``ReportCard.draw(surface, report, t)`` is all a scene needs. ``report`` is a
plain dict (``game.content.report.build_report`` makes one); ``t`` is seconds
since the card appeared. Everything is drawn on the kit's pixel grid
(``game/ui/kit.py``): baked at logical size, scaled by K.

Report keys (all optional except ``name``; unknown keys are ignored)::

    name            the rocket's name: the box-art label across the top
    epithet         the title it earned ("the Briefly Airborne"), under the label
    flight_no       int, top right ("No. 007"), beside the world's roundel tag
    world           the world it ended on
    stats           [(label, value)], formatted: the parts list
    cause           step 1 of the instructions ("PROBABLE CAUSE" / "HOW IT WENT")
    recommendation  step 2 ("RECOMMENDATION" / "WHAT NEXT")
    firsts          [str]: ticked items under the parts list
    stamp           the stamp's text, a decal seal ("TEXTBOOK"); stamp_kind good | warn | bad | info
    hints           [(key, label)]: keys in boxes at the foot; a leader runs to them from the last step
    goal            Be Fast (content.report.goal_card): name, met, rows (Time, Par, Best first),
                    tier_name, epithet, best_line, hint (step 3, "QUICKER"), splits, new_best,
                    best_before (seconds) or best_before_text
    speed_epithet   unused here: the goal's own ``epithet`` is shown with the tier

The page: the label (the epithet beside it when it fits) and the world tag;
on the left the instructions (numbered steps, a leader from the last one to
the keys), the checklist (goal splits and firsts, ticked) and the stamp; on
the right the goal (a tick box, TIME / PAR / BEST in stencil, the tier decal
and the speed epithet) and the parts list.

The checklist and the stamp go to whichever column leaves the shorter page
(the left one, under the instructions, on a tie), so no row is cut that
could have fitted; anything cut goes in this order: long instructions, the
firsts and splits, the parts list past three rows. The flight scene lets the
HUD step aside while the card is up, so the page has the whole window.

Motion, one authored moment: the page rises into place (exponential ease-out,
whole logical pixels) with everything printed on it, then one decal slides on
like a waterslide transfer. When the goal set a new best it is the yellow NEW
BEST decal, which covers the old best on the BEST readout; otherwise it is the
stamp. Times are in ``style.CARD_*``.

Cost: two page bakes when the card appears (a few milliseconds); a frame is
two or three blits.
"""
from __future__ import annotations

import pygame

from game import theme
from game.ui import kit, stencil, style
from game.ui.card_parts import (CLOCK_BLANK, KEY, Baked, clock_text, draw_baked, draw_keys, ease_out,  # noqa: F401
                                finish, ink, keyed, keys_width, label_box, label_width, page_size, seal, wrap)
from game.ui.draw import blank, upscale

DEFAULT_HINTS = [("R", "Fly again"), ("B", "Back to the workshop")]


# ============================================================================
# The flight card
# ============================================================================
class ReportCard:
    """Draws the end-of-flight card. One instance can show any number of
    reports; bakes are cached per (report content, window size)."""

    def __init__(self, size: tuple[int, int] | None = None, labels: dict[str, str] | None = None) -> None:
        self.size = size              # only a hint; draw() uses the surface's own size
        self.labels = dict(style.LABELS)
        if labels:
            self.labels.update(labels)
        self._cache: dict[tuple, Baked] = {}

    @staticmethod
    def _key(report: dict, size: tuple[int, int]) -> tuple:
        def frozen(v):
            if isinstance(v, dict):
                return tuple(sorted((k, frozen(x)) for k, x in v.items()))
            if isinstance(v, (list, tuple)):
                return tuple(frozen(x) for x in v)
            return v
        return (tuple(size), theme.ACTIVE.name, frozen({k: v for k, v in report.items() if k != "speed_epithet"}))

    # ------------------------------------------------------------------- bake
    def _bake(self, report: dict, size: tuple[int, int]) -> Baked:
        k = kit.k_for(size)
        W, lw, lh = page_size(size, k, style.CARD_W)
        x0, x1 = style.CARD_INSET, W - style.CARD_INSET
        inner = x1 - x0
        left_w = int((inner - style.CARD_GUTTER) * style.CARD_SPLIT)
        xr = x0 + left_w + style.CARD_GUTTER
        right_w = x1 - xr
        L = self.labels
        goal = report.get("goal") if isinstance(report.get("goal"), dict) else None
        name = str(report.get("name") or "Unnamed")
        epithet = str(report.get("epithet") or "")
        hints = [(str(a), str(b)) for a, b in (report.get("hints") or DEFAULT_HINTS)]
        stats = [(str(a), str(b)) for a, b in (report.get("stats") or [])][:style.CARD_MAX_STATS]
        firsts = [str(x) for x in (report.get("firsts") or [])][:style.CARD_MAX_FIRSTS]
        splits = [tuple(str(x) for x in s) for s in (goal.get("splits") or [])][:style.CARD_MAX_SPLITS] if goal else []
        stamp_text = str(report.get("stamp") or "")
        new_best = bool(goal and goal.get("new_best"))
        gap = style.CARD_GAP

        # ---- the header: the box-art label, the epithet beside it when it fits, the world tag top right
        # A world named with its article ("THE MOON") gives the article up first when the epithet
        # would otherwise drop to a line of its own (a small window; the HUD's world tag keeps it).
        world = str(report.get("world") or "").upper()

        def header(world: str) -> tuple[int, int, bool]:
            tag_w = 0
            if report.get("flight_no") is not None:
                tag_w += kit.text_width(f"{L['flight_no']} {int(report['flight_no']):03d}") + 10
            if world:
                tag_w += kit.text_width(world) + kit.ROUNDEL_D + 4
            room = inner - tag_w - 8
            width = label_width(name, room)
            return room, width, bool(epithet) and width + 8 + kit.text_width(epithet) <= room

        label_room, label_w, epithet_inline = header(world)
        if epithet and not epithet_inline and world.startswith("THE "):
            short = header(world[4:])
            if short[2]:
                world = world[4:]
                label_room, label_w, epithet_inline = short
        top = style.CARD_TOP + stencil.MEDIUM + 2 * style.CARD_LABEL_PAD - 2
        if epithet and not epithet_inline:
            top += 4 + kit.CAP
        rule_y = top + 5
        body_y = rule_y + gap
        stamp = seal(stamp_text, str(report.get("stamp_kind") or "info"), 1) if stamp_text else None
        stamp_h = stamp.get_height() if stamp else 0
        foot_h = kit.KEY_H + style.CARD_INSET - 4

        # ---- the columns. Left: the numbered steps, then the checklist (splits and firsts), then the
        # stamp. Right: the goal (TIME / PAR / BEST, the tier, the best line), then the parts list.
        tier = str(goal.get("tier_name") or "").upper() if goal else ""
        tier_w = stencil.width(tier, stencil.SMALL) + 6 if tier else 0
        speed = str(goal.get("epithet") or "") if goal else ""
        epithet_below = bool(speed) and tier_w + 5 + kit.text_width(speed) > right_w
        text_w = left_w - style.CARD_STEP_INDENT
        steps = [(L.get("cause", ""), str(report.get("cause") or "")),
                 (L.get("recommendation", ""), str(report.get("recommendation") or "")),
                 (L.get("quicker", "QUICKER"), str(goal.get("hint") or "") if goal else "")]
        steps = [(lab, body) for lab, body in steps if body]
        caps = [style.CARD_MAX_TEXT_LINES] * len(steps)
        best_line = str(goal.get("best_line") or "") if goal else ""
        best_cap = [2]

        def checklist() -> int:
            return len(splits) + len(firsts)

        def extras(side: str, where: tuple[str, str]) -> int:
            """The checklist and the stamp, in whichever column ``where`` puts them."""
            h = gap + checklist() * style.CARD_ROW - 3 if checklist() and where[0] == side else 0
            return h + (gap + stamp_h if stamp is not None and where[1] == side else 0)

        def left_h(where: tuple[str, str]) -> int:
            blocks = [15 + len(wrap(b, text_w, c)) * style.CARD_LINE for (_, b), c in zip(steps, caps)]
            return sum(blocks) + gap * max(0, len(blocks) - 1) + extras("left", where)

        def right_h(where: tuple[str, str]) -> int:
            h = 0
            if goal:
                h += 15 + kit.readout_height() + 5
                h += (18 + (style.CARD_LINE if epithet_below else 0)) if goal.get("met") else 0
                h += len(wrap(best_line, right_w, best_cap[0])) * style.CARD_LINE
                h += gap
            h += len(stats) * style.CARD_ROW
            return max(0, h - 3) + extras("right", where)

        def place() -> tuple[int, tuple[str, str]]:
            """(body height, (checklist column, stamp column)): the shortest page; the left column
            (under the instructions) wins a tie."""
            options = [(a, b) for a in ("left", "right") for b in ("left", "right")]
            return min((max(left_h(o), right_h(o)), i, o) for i, o in enumerate(options))[::2]

        def body_h() -> int:
            return place()[0]

        room = lh - 2 * style.CARD_MARGIN - body_y - gap - foot_h
        def cut(side: str, where: tuple[str, str]) -> bool:
            """Make one cut in a column (returns False when it has nothing left to give)."""
            if side == "left":
                long = [j for j in range(len(steps)) if caps[j] > 2 and len(wrap(steps[j][1], text_w, 99)) > 2]
                if long:
                    i = max(long, key=lambda j: min(caps[j], len(wrap(steps[j][1], text_w, 99))))
                    caps[i] = min(caps[i], len(wrap(steps[i][1], text_w, 99))) - 1
                    return True
            elif len(stats) > 3:
                stats.pop()
                return True
            if where[0] == side and firsts:
                firsts.pop(0)
                return True
            if where[0] == side and splits:
                splits.pop()
                return True
            if side == "left":
                if any(c > 1 for c in caps):
                    caps[max(range(len(caps)), key=lambda j: caps[j])] -= 1
                    return True
                if steps:
                    steps.pop(), caps.pop()
                    return True
            elif best_cap[0] > 1 and best_line:
                best_cap[0] = 1
                return True
            return False

        while body_h() > room:                         # too tall for the window: cut the taller column
            where = place()[1]
            taller = "left" if left_h(where) >= right_h(where) else "right"
            if not (cut(taller, where) or cut("right" if taller == "left" else "left", where)):
                break
        bh, where = place()
        keys_y = body_y + bh + gap
        H = keys_y + foot_h
        page_xy = ((lw - W) // 2, max(style.CARD_MARGIN, (lh - H) // 2))

        # ---- draw: one layer for everything printed, then the sheet under it
        layer = blank(W, H)
        pen = kit.Pen(layer, 1)
        ink_c, soft = ink("ink"), ink("ink_soft")
        tag_y = style.CARD_TOP + (stencil.MEDIUM + 2 * style.CARD_LABEL_PAD - 2 - kit.CAP) // 2
        tx = x1                                          # the world tag and the flight number, top right
        if report.get("flight_no") is not None:
            tx = pen.text(x1, tag_y, f"{L['flight_no']} {int(report['flight_no']):03d}", ink_c, align="right").x - 10
        if world:
            r = pen.text(tx, tag_y, world, ink_c, align="right")
            tx = r.x - kit.ROUNDEL_D - 4
            pen.roundel(tx, tag_y + kit.CAP // 2 - kit.ROUNDEL_D // 2)
        label_r = label_box(pen, x0, style.CARD_TOP, name, label_room)
        if epithet and epithet_inline:
            pen.text(label_r.right + 8, tag_y, epithet, soft)
        elif epithet:
            pen.text(x0, label_r.bottom + 4, epithet, soft)
        pen.line(x0, rule_y, x1 - 1, rule_y, ink_c)

        # left: the instructions, the checklist, the stamp
        y = body_y
        last_circle = None
        for n, ((lab, body), cap) in enumerate(zip(steps, caps), 1):
            pen.blit(kit.circled(n), x0, y)
            pen.text(x0 + style.CARD_STEP_INDENT, y + (kit.CIRCLE_D - kit.CAP) // 2, lab.upper(), soft)
            lines = wrap(body, text_w, cap)
            for i, line in enumerate(lines):
                pen.text(x0 + style.CARD_STEP_INDENT, y + 17 + i * style.CARD_LINE, line, ink_c)
            last_circle = y
            y += 15 + len(lines) * style.CARD_LINE + gap
        y -= gap
        cx_ = x0 + style.CARD_STEP_INDENT
        if checklist() and where[0] == "left":
            self._checklist(pen, cx_, y + gap, text_w, splits, firsts)
        stamp_xy = (0, 0)
        if stamp is not None:
            stamp_xy = (cx_, body_y + bh - stamp_h) if where[1] == "left" else (x1 - stamp.get_width(), body_y + bh - stamp_h)
        kx = x0 + style.CARD_STEP_INDENT
        draw_keys(pen, kx, keys_y, hints)
        if last_circle is not None and hints:          # the call-out's leader: from the last step to the keys
            cx, ky = x0 + kit.CIRCLE_D // 2, keys_y + kit.KEY_H // 2
            pen.line(cx, last_circle + kit.CIRCLE_D + kit.LEADER_GAP, cx, ky, ink_c)
            pen.arrow(cx, ky, kx - 2, ky, ink_c)

        # right: the goal, the parts list
        y = body_y
        best_xy = None
        if goal:
            pen.tick(xr, y, bool(goal.get("met")), ink_c)
            pen.text(xr + kit.TICK + 4, y, str(goal.get("name") or ""), ink_c)
            y += 15
            rows = list(goal.get("rows") or [])[:3]
            for i, (lab, val) in enumerate(rows):
                pen.readout(xr + i * style.CARD_READOUT_STEP, y, "", str(lab).upper(), str(val), ink=ink_c)
            if len(rows) == 3:
                best_xy = (xr + 2 * style.CARD_READOUT_STEP, y, str(rows[2][0]).upper(), str(rows[2][1]))
            y += kit.readout_height() + 5
            if goal.get("met"):
                if tier:
                    pen.decal(xr, y, tier_w, stencil.SMALL + 4, edge=ink("decal_edge"))
                    pen.stencil(xr + 3, y + 2, tier, stencil.SMALL, ink_c)
                if speed:
                    pen.text(xr if epithet_below else xr + tier_w + 5, y + (18 if epithet_below else 2), speed, soft)
                y += 18 + (style.CARD_LINE if epithet_below else 0)
            for line in wrap(best_line, right_w, best_cap[0]):
                pen.text(xr, y, line, soft)
                y += style.CARD_LINE
            y += gap
        for i, (lab, val) in enumerate(stats, 1):
            self._row(pen, xr, y, right_w, str(i), lab, val)
            y += style.CARD_ROW
        if checklist() and where[0] == "right":
            self._checklist(pen, xr, y - 3 + gap, right_w, splits, firsts)

        piece, piece_xy = None, (0, 0)
        if new_best and best_xy is not None:           # the NEW BEST decal slides over the old best
            bx, by, blab, bval = best_xy
            before_text = str(goal.get("best_before_text") or clock_text(goal.get("best_before")))
            before_layer = layer.copy()
            before_layer.fill((0, 0, 0, 0), (bx, by - kit.CAP_TOP, right_w - (bx - xr),
                                             kit.readout_height() + kit.CAP_TOP + 1))
            kit.Pen(before_layer, 1).readout(bx, by, "", blab, before_text, ink=ink_c)
            if stamp is not None:
                before_layer.blit(stamp, stamp_xy)
                layer.blit(stamp, stamp_xy)
            piece = kit.clock(L.get("new_best", "NEW BEST"), bval, "warning", 1, height=stencil.MEDIUM)
            piece_xy = (bx - kit.CLOCK_PAD - 1, by - kit.CLOCK_PAD - 1)
            before = finish(before_layer, W, H)
        else:
            before = finish(layer, W, H)
            if stamp is not None:
                piece, piece_xy = stamp, stamp_xy
        final = finish(layer, W, H)
        if piece is not None:
            final.blit(piece, piece_xy)

        def scale(surf: pygame.Surface) -> pygame.Surface:
            return keyed(upscale(surf, k))
        return Baked(scale(before), scale(final), scale(piece) if piece is not None else None, piece_xy, page_xy, k)

    @classmethod
    def _checklist(cls, pen: kit.Pen, x: int, y: int, w: int, splits: list, firsts: list[str]) -> None:
        """Ticked rows: the goal's splits (with their times), then the firsts."""
        ink_c = ink("ink")
        for name_, time_, _tier in splits:
            cls._row(pen, x, y, w, None, name_, time_, ticked=True)
            y += style.CARD_ROW
        for line in firsts:
            pen.tick(x, y, True, ink_c)
            pen.text(x + kit.TICK + 4, y, line, ink_c)
            y += style.CARD_ROW

    @staticmethod
    def _row(pen: kit.Pen, x: int, y: int, w: int, number: str | None, label: str, value: str,
             ticked: bool = False) -> None:
        """A parts-list row: number (or a tick box), label, a dotted leader, the value on the right."""
        ink_c = ink("ink")
        if number is None:
            pen.tick(x, y, ticked, ink_c)
            lx = x + kit.TICK + 4
        else:
            pen.text(x, y, number, ink("decal_mark"))
            lx = x + 12
        lab = pen.text(lx, y, label, ink_c)
        val = pen.text(x + w, y, value, ink_c, align="right")
        rule = ink("paper_rule")
        for dx in range(lab.right + 3, val.x - 3, 2):
            pen.dest.fill(rule, (dx, y + kit.CAP - 1, 1, 1))

    # ------------------------------------------------------------------- draw
    def draw(self, surface: pygame.Surface, report: dict, t: float) -> None:
        """Draw the card for ``report`` at ``t`` seconds after it appeared. (The flight scene lets the
        HUD step aside while the card is up: the page has the whole window.)"""
        size = surface.get_size()
        self.prepare(report, size)
        draw_baked(surface, self._cache[self._key(report, size)], max(0.0, float(t)))

    def prepare(self, report: dict, size: tuple[int, int]) -> None:
        """Bake the card for a report ahead of time so the first ``draw`` does not hitch. Optional."""
        key = self._key(report, tuple(size))
        if key not in self._cache:
            if len(self._cache) > 6:
                self._cache.clear()
            self._cache[key] = self._bake(report, tuple(size))

    def duration(self, report: dict, size: tuple[int, int]) -> float:
        """Seconds until the card has fully settled (the decal has landed)."""
        return max(style.CARD_RISE, style.CARD_SEAL_AT + style.CARD_SEAL_TIME)

    def layout(self, report: dict, size: tuple[int, int]) -> dict:
        """Where the baked card sits, in logical pixels (for tests and for scenes that point at it)."""
        self.prepare(report, size)
        b = self._cache[self._key(report, tuple(size))]
        w, h = b.final.get_width() // b.k, b.final.get_height() // b.k
        return {"k": b.k, "page": pygame.Rect(*b.page_xy, w, h),
                "piece": None if b.piece is None else pygame.Rect(
                    b.page_xy[0] + b.piece_xy[0], b.page_xy[1] + b.piece_xy[1],
                    b.piece.get_width() // b.k, b.piece.get_height() // b.k)}
