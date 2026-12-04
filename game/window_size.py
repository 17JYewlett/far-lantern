"""The window's size: the largest tested size that fits the player's screen.

    choose_window_size((1512, 982), config.WINDOW_SIZES, config.WINDOW_FIT_MARGIN)   -> (1280, 720)

A plain start (`main.py` with no `--size`) opens at `config.WINDOW_SIZE`,
1600x900, when it fits the screen with room to spare for the menu bar, the
title bar and the Dock or taskbar (`config.WINDOW_FIT_MARGIN`). On a smaller
screen (a 14-inch MacBook Pro's 1512 points, a MacBook Air's 1440 or 1470, a
1366x768 laptop) it opens at the largest of `config.WINDOW_SIZES` that does
fit, and at the smallest of them when none does. Every listed size is one the
interface is checked at, so the pixel grid stays whole (DECISIONS entries 49
and 73). `--size`, scripts and tests never change size: only the App asks,
when `AppOptions.fit_window` is on.

Pure: no pygame. The App reads the screen (`pygame.display.get_desktop_sizes`).
"""
from __future__ import annotations

from typing import Iterable

Size = tuple[int, int]


def fits(size: Size, desktop: Size, margin: Size = (0, 0)) -> bool:
    """Does a window this size, plus the margin, fit on the desktop?"""
    return size[0] + margin[0] <= desktop[0] and size[1] + margin[1] <= desktop[1]


def choose_window_size(desktop: Size, sizes: Iterable[Size], margin: Size = (0, 0),
                       preferred: Size | None = None) -> Size:
    """The preferred size when it fits the desktop with the margin; otherwise the largest listed size that
    fits; otherwise the smallest listed size. With no sizes listed, the preferred size (or the desktop's)."""
    listed = sorted({(int(w), int(h)) for w, h in sizes}, key=lambda s: s[0] * s[1], reverse=True)
    if preferred is not None:
        preferred = (int(preferred[0]), int(preferred[1]))
        if fits(preferred, desktop, margin) or not listed:
            return preferred
    for size in listed:
        if fits(size, desktop, margin):
            return size
    if listed:
        return listed[-1]
    return (int(desktop[0]), int(desktop[1]))
