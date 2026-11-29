"""The now-playing notice: a small pixel plate that slides up when the track changes.

An achievement-style pop-up on the kit's pixel grid: the album art (shrunk to a few
dozen pixels and scaled up by K, so it reads as pixel art), "NOW PLAYING" and the
track's title, on a dark decal at the bottom centre. It holds for HOLD_S and slides
away. Drawn by the App onto the UI layer last, over every scene (game/app.py).
"""

from __future__ import annotations

from pathlib import Path

import pygame

from game.ui import kit

ART = 26              # the cover, in logical pixels
PAD = 4
H = ART + 2 * PAD     # the plate's height
MARGIN_BOTTOM = 30    # over the key strip
SLIDE_S = 0.35
HOLD_S = 4.5
LABEL = "NOW PLAYING"


class NowPlaying:
    def __init__(self) -> None:
        self.title = ""
        self.album = ""
        self.art_path: Path | None = None
        self.t = -1.0                       # seconds since shown; < 0: hidden
        self._art: dict[tuple[str, int], pygame.Surface] = {}

    def show(self, title: str, album: str, art_path: Path | None) -> None:
        self.title, self.album, self.art_path = title, album, art_path
        self.t = 0.0

    def update(self, dt: float) -> None:
        if self.t >= 0.0:
            self.t += dt
            if self.t > HOLD_S + 2 * SLIDE_S:
                self.t = -1.0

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

    def draw(self, ui: pygame.Surface) -> None:
        if self.t < 0.0:
            return
        k = kit.current_k()
        lw, lh = ui.get_width() // k, ui.get_height() // k
        title = kit.text(self.title, kit.role("paper"), k)
        label = kit.text(LABEL, kit.role("decal"), k)
        text_w = max(title.get_width(), label.get_width()) // k
        th = title.get_height() // k
        h = max(ART, 2 * th + 2) + 2 * PAD
        w = PAD + ART + PAD + 2 + text_w + PAD + 2
        x = (lw - w) // 2
        y_shown = lh - MARGIN_BOTTOM - h
        y_hidden = lh + 2
        if self.t < SLIDE_S:
            f = 1.0 - (1.0 - self.t / SLIDE_S) ** 2
        elif self.t < SLIDE_S + HOLD_S:
            f = 1.0
        else:
            f = max(0.0, 1.0 - ((self.t - SLIDE_S - HOLD_S) / SLIDE_S) ** 2)
        y = int(round(y_hidden + (y_shown - y_hidden) * f))
        plate = kit.decal(w, h, k, fill=kit.role("ink"), edge=kit.role("ink_soft"))
        kit.place(ui, plate, x, y, k)
        cover = self._cover(k)
        if cover is not None:
            frame = kit.decal(ART + 2, ART + 2, k, fill=kit.role("paper"), edge=False, notch=False)
            ay = y + (h - ART) // 2
            kit.place(ui, frame, x + PAD - 1, ay - 1, k)
            kit.place(ui, cover, x + PAD, ay, k)
        tx = x + PAD + ART + PAD + 2
        ty = y + (h - (2 * th + 2)) // 2
        kit.place(ui, label, tx, ty, k)
        kit.place(ui, title, tx, ty + th + 2, k)
