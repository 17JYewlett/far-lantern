"""The now-playing notice: a small pixel plate at the top right when the track changes.

An achievement-style pop-up on the kit's pixel grid: the album art (shrunk to a few
dozen pixels and scaled up by K, so it reads as pixel art), "NOW PLAYING" and the
track's title, on a dark decal in the top right, stepping clear of any corner piece
already on screen (such as a clock decal, the menu lid's rim, or the workshop sheet).
It holds for HOLD_S and slides away. Drawn by the App onto the UI layer last, over
every scene (game/app.py, game/music.py).
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import pygame

from game.ui import kit

ART = 26              # the cover, in logical pixels
PAD = 4
H = ART + 2 * PAD     # the plate's height (34 logical px)
MARGIN = 6            # default inset from the window's edges
GAP = 6               # minimum gap to neighbouring UI pieces
SLIDE_S = 0.35
HOLD_S = 4.5
LABEL = "NOW PLAYING"


def place(lw: int, lh: int, w: int, h: int, *,
          bounds: pygame.Rect | None = None,
          avoid: Sequence[pygame.Rect] = (),
          gap: int = GAP) -> tuple[int, int] | None:
    """Pick the top-right logical (x, y) inside `bounds` that stays `gap` px clear of `avoid`.

    Hugs the right edge in the upper-right corner (stacking neatly under a top-right clock decal,
    or stepping left of it when a right-hand board is open); returns None when no room remains.
    """
    box = pygame.Rect(MARGIN, MARGIN, lw - 2 * MARGIN, lh - 2 * MARGIN) if bounds is None else pygame.Rect(bounds)
    if box.w < w or box.h < h:
        return None
    padded = [pygame.Rect(r).inflate(2 * gap, 2 * gap) for r in avoid if r.w > 0 and r.h > 0]

    xs = {box.right - w}
    ys = {box.y}
    for r in avoid:
        if r.w <= 0 or r.h <= 0:
            continue
        cx = r.left - gap - w
        if box.x <= cx <= box.right - w:
            xs.add(cx)
        cy = r.bottom + gap
        if box.y <= cy <= box.bottom - h:
            ys.add(cy)

    best: tuple[int, int, int] | None = None
    best_xy: tuple[int, int] | None = None
    top_band = box.y + max(120, lh // 3)
    for y in sorted(ys):
        if y < box.y or y + h > box.bottom or y > top_band:
            continue
        for x in sorted(xs, reverse=True):
            if x < box.x or x + w > box.right:
                continue
            cand = pygame.Rect(x, y, w, h)
            if any(cand.colliderect(p) for p in padded):
                continue
            dy = y - box.y
            dx = (box.right - w) - x
            score = dx * 2 + dy * 3
            rank = (score, dy, dx)
            if best is None or rank < best:
                best = rank
                best_xy = (x, y)
    return best_xy


class NowPlaying:
    def __init__(self) -> None:
        self.title = ""
        self.album = ""
        self.art_path: Path | None = None
        self.t = -1.0                       # seconds since shown; < 0: hidden
        self._art: dict[tuple[str, int], pygame.Surface] = {}
        self._pos: tuple[int, int] | None = None
        self.last_rect: pygame.Rect | None = None   # logical resting rect on the last draw

    @property
    def active(self) -> bool:
        return self.t >= 0.0

    def show(self, title: str, album: str, art_path: Path | None) -> None:
        self.title, self.album, self.art_path = title, album, art_path
        self.t = 0.0
        self._pos = None

    def update(self, dt: float) -> None:
        if self.t >= 0.0:
            self.t += dt
            if self.t > HOLD_S + 2 * SLIDE_S:
                self.t = -1.0
                self._pos = None
                self.last_rect = None

    def _cover(self, k: int) -> pygame.Surface | None:
        if self.art_path is None:
            return None
        key = (str(self.art_path), k)
        s = self._art.get(key)
        if s is None:
            try:
                img = pygame.image.load(str(self.art_path))
                w, h = img.get_size()
                side = min(w, h)
                img = img.subsurface(pygame.Rect((w - side) // 2, (h - side) // 2, side, side)).copy()
                small = pygame.transform.smoothscale(img.convert_alpha() if pygame.display.get_surface() else img,
                                                     (ART, ART))
                s = pygame.transform.scale(small, (ART * k, ART * k))     # nearest: chunky pixels
            except Exception:
                return None
            self._art[key] = s
        return s

    def measure(self, k: int | None = None) -> tuple[int, int]:
        """Logical (w, h) of the current banner."""
        k = kit.current_k() if k is None else k
        title = kit.text(self.title, kit.role("paper"), k)
        label = kit.text(LABEL, kit.role("decal"), k)
        text_w = max(title.get_width(), label.get_width()) // k
        w = PAD + ART + PAD + 2 + text_w + PAD + 2
        return w, H

    def draw(self, ui: pygame.Surface, *,
             bounds: pygame.Rect | None = None,
             avoid: Sequence[pygame.Rect] = (),
             clip_top: int = 0) -> pygame.Rect | None:
        """Draw the banner onto `ui` in the top right, clear of `avoid`. Returns its logical resting rect."""
        if self.t < 0.0:
            self.last_rect = None
            return None
        k = kit.current_k()
        lw, lh = ui.get_width() // k, ui.get_height() // k
        box = pygame.Rect(MARGIN, MARGIN, lw - 2 * MARGIN, lh - 2 * MARGIN) if bounds is None else pygame.Rect(bounds)
        title = kit.text(self.title, kit.role("paper"), k)
        label = kit.text(LABEL, kit.role("decal"), k)
        text_w = max(title.get_width(), label.get_width()) // k
        h = H
        w = PAD + ART + PAD + 2 + text_w + PAD + 2

        padded = [pygame.Rect(r).inflate(2 * GAP, 2 * GAP) for r in avoid if r.w > 0 and r.h > 0]
        target = place(lw, lh, w, h, bounds=box, avoid=avoid)
        if target is None:
            self.last_rect = None
            return None
        if self._pos is None:
            self._pos = target
        elif self._pos != target:
            cur = pygame.Rect(self._pos[0], self._pos[1], w, h)
            if not box.contains(cur) or any(cur.colliderect(p) for p in padded):
                self._pos = target              # step clear at once if a new widget just appeared here
            else:
                # Glide smoothly into a newly freed corner (e.g. when the HUD slides off for the crash card).
                step = 8
                nx = self._pos[0] + max(-step, min(step, target[0] - self._pos[0]))
                ny = self._pos[1] + max(-step, min(step, target[1] - self._pos[1]))
                cand = pygame.Rect(nx, ny, w, h)
                if box.contains(cand) and not any(cand.colliderect(p) for p in padded):
                    self._pos = (nx, ny)

        x_shown, y_shown = self._pos
        self.last_rect = pygame.Rect(x_shown, y_shown, w, h)

        if self.t < SLIDE_S:
            f = 1.0 - (1.0 - self.t / SLIDE_S) ** 2
        elif self.t < SLIDE_S + HOLD_S:
            f = 1.0
        else:
            f = max(0.0, 1.0 - ((self.t - SLIDE_S - HOLD_S) / SLIDE_S) ** 2)

        # Slide down from the top edge when anchored near the top; slide from the right edge when
        # anchored against the right margin below a corner stack; otherwise clip behind the bar above.
        top_cut = max(0, int(clip_top))
        if y_shown <= box.y + 8:
            x = x_shown
            y_hidden = top_cut - h - 2
            y = int(round(y_hidden + (y_shown - y_hidden) * f))
        elif x_shown + w >= lw - 12:
            x_hidden = lw + 2
            x = int(round(x_hidden + (x_shown - x_hidden) * f))
            y = y_shown
            top_cut = 0
        else:
            top_cut = max(top_cut, y_shown - 4)
            x = x_shown
            y_hidden = top_cut - h - 2
            y = int(round(y_hidden + (y_shown - y_hidden) * f))

        prev_clip = ui.get_clip()
        if top_cut > 0:
            ui.set_clip(pygame.Rect(0, top_cut * k, ui.get_width(), max(0, ui.get_height() - top_cut * k)))
        try:
            plate = kit.decal(w, h, k, fill=kit.role("ink"), edge=kit.role("ink_soft"))
            kit.place(ui, plate, x, y, k)
            cover = self._cover(k)
            if cover is not None:
                frame = kit.decal(ART + 2, ART + 2, k, fill=kit.role("paper"), edge=False, notch=False)
                ay = y + (h - ART) // 2
                kit.place(ui, frame, x + PAD - 1, ay - 1, k)
                kit.place(ui, cover, x + PAD, ay, k)
            tx = x + PAD + ART + PAD + 2
            kit.place(ui, label, tx, y + PAD + 1 - kit.CAP_TOP, k)
            kit.place(ui, title, tx, y + PAD + 14 - kit.CAP_TOP, k)
        finally:
            if top_cut > 0:
                ui.set_clip(prev_clip)
        return self.last_rect
