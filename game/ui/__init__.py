"""User interface: HUD, workshop panels and the flight report card.

Pure pygame Surfaces. This package never imports ``game.sim`` or
``game.render``: scenes fill the plain dataclasses in ``game.ui.state`` and get
``BuilderAction`` objects back. See ``game/ui/README.md``.

    from game.ui import Hud, HudState, BuilderUI, BuilderState, BuilderAction, PartInfo, ReportCard
"""
from game.ui.state import BuilderAction, BuilderState, HudState, PartInfo
from game.ui.hud import Hud
from game.ui.builder import BuilderUI
from game.ui.report import ReportCard
from game.ui.widgets import clear_caches

__all__ = [
    "Hud",
    "HudState",
    "BuilderUI",
    "BuilderState",
    "BuilderAction",
    "PartInfo",
    "ReportCard",
    "clear_caches",
]
