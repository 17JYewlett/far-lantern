"""The workshop UI in Sprue and Decals: sprue, cutting mat, decal sheet, bottom strip.

Layout (logical pixels on the kit's grid, about 640 x 360)::

    [< MENU]            [ PATIENT KETTLE MK II  (die) TAB ]    +-------------+
    +--------+                  +-----------+                  | decal sheet |
    | sprue  |                  | cutting   |  (1)->           | 21 .. 25    |
    | 1 2    |                  |  mat over |                  | 26 NEXT GOAL|
    | ...    |                  |  the pad  |                  | 27 NOTES    |
    | Shift  |                  |  (rocket) |                  | key         |
    +--------+                  +-----------+                  +-------------+
    +-- strip: [STARTER][EXPLORER][HOPPER]  [x] MIRROR M  Clear   [LAUNCH Enter] --+

The scene owns the design. Each frame it fills a ``BuilderState`` and calls
``draw``; each pygame event goes to ``handle_event``, which answers with a
``BuilderAction`` (or None). A pad (game/scenes/build_pad.py) hands
``handle_event`` the mouse events it builds for its pointer, draws the pointer
through ``pointer`` (screen pixels, None: hidden), and asks for what it has no
mouse for with ``act`` ("launch", "mirror", "next_goal", "prev_part",
"next_part"). ``set_labels`` swaps the key caps drawn (a pad's pictures are
not as wide as "Enter") and lays the panels out again. The UI never changes the design itself. Besides
the kinds listed in ``state.BuilderAction``, it answers "menu" (back to the
menu, when ``menu_enabled``) and "pick_goal" (``name`` = a goal id).

Grid coordinates: ``grid_to_screen(gx, gy)`` is the screen position of the grid
POINT (gx, gy). Cell (gx, gy) covers the points [gx, gx+1) x [gy, gy+1), gy=0
is the bottom row and +gy is up the screen (toward the nose). ``grid_rect``,
``cell_px`` and every ``*_rect`` method are in screen pixels; everything is
drawn in logical pixels and scaled by K.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence

import pygame

from game import config
from game.ui import builder_overlay as overlay
from game.ui import builder_sprue as sprue
from game.ui import kit, stencil, style
from game.ui.builder_draw import Faces
from game.ui.builder_sheet import GoalRow, Sheet
from game.ui.state import BuilderAction, BuilderState, PartInfo

IconProvider = Callable[[str, int], pygame.Surface]

# The keys, as data: action id -> keys (the "workshop" actions of game/input/actions.py; the UI never imports
# game/input, so the scene hands its bindings over with set_keys). These are the defaults it starts with.
# "part_N" picks the N-th part on the first sprue; Shift with a slot's first key picks from the second.
SLOTS = 10                    # part_1 .. part_10: keys 1-9, 0
DEFAULT_KEYS: dict[str, tuple[int, ...]] = {
    **{f"part_{n}": (getattr(pygame, f"K_{n % 10}"), getattr(pygame, f"K_KP{n % 10}")) for n in range(1, SLOTS + 1)},
    "launch": (pygame.K_RETURN, pygame.K_KP_ENTER),
    "mirror": (pygame.K_m,),
    "next_goal": (pygame.K_g,),
}

__all__ = ["BuilderUI", "GoalRow"]


@dataclass
class Button:
    """A clickable piece of the workshop, in logical pixels."""

    id: str
    lrect: pygame.Rect
    payload: str | None = None
    k: int = 1
    hover: bool = False
    down: bool = False
    enabled: bool = True

    @property
    def rect(self) -> pygame.Rect:
        """Screen rectangle."""
        return kit.rect_to_screen(self.lrect, self.k)


class BuilderUI:
    """Workshop panels and the build-grid overlay.

    Attributes:
        grid_rect: screen rectangle of the build grid (config.GRID_W x GRID_H cells).
        cell_px: size of one grid cell in screen pixels (a whole number of logical pixels).
        size: the window size this UI was laid out for.
        menu_enabled: show the MENU button (the scene sets it when a menu scene exists).
        reveal: 0..1, how far the panels have slid in from the screen edges (the scene eases it).
    """

    grid_rect: pygame.Rect
    cell_px: int

    def __init__(self, size: tuple[int, int], icon_provider: IconProvider,
                 labels: dict[str, str] | None = None) -> None:
        self.size = (int(size[0]), int(size[1]))
        self.k = kit.k_for(self.size)
        self.W, self.H = kit.logical_size(self.size, self.k)
        self.labels = dict(style.LABELS)
        if labels:
            self.labels.update(labels)
        self.menu_enabled = False
        self.reveal = 1.0                      # 0..1: how far the panels have slid in from the edges
        self.keys: dict[str, tuple[int, ...]] = dict(DEFAULT_KEYS)      # set_keys: the scene's bindings
        self.pointer: tuple[int, int] | None = None   # a pad's pointer, screen pixels (None: not drawn)
        self._icon_provider = icon_provider
        self._parts: list[PartInfo] = []
        self._by_id: dict[str, PartInfo] = {}
        self._order: list[str] = []
        self._icons: dict[str, pygame.Surface] = {}
        self._mouse = (-1, -1)
        self._ml = (-1, -1)                    # the mouse in logical pixels
        self._hover_part: str | None = None
        self._selected: str | None = None
        self._launch_ok = True
        self._last_hover: tuple[int, int] | None = None
        self._nudge = 0.0
        self._time = 0.0
        self._goals: list[GoalRow] = []
        self._goal_id = ""
        self._targets: list[tuple[float, float] | None] = []
        self._note, self._note_left = "", 0.0
        self._design_buttons: list[Button] = []
        self._designs_key: tuple | None = None
        self._layout()
        self._sprue = sprue.layout([], self._sprue_x, self._sprue_y, self._sprue_h)
        self.faces = Faces(self)

    # ------------------------------------------------------------------ layout
    def _layout(self) -> None:
        W, H, M, G = self.W, self.H, style.WS_MARGIN, style.WS_GAP
        k = self.k
        self.compact = H < style.WS_COMPACT_H
        self._strip_y = H - style.WS_STRIP_H
        bottom = self._strip_y - kit.STRIP_OVER - G               # where the side columns end
        sheet = pygame.Rect(W - M - style.WS_SHEET_W, M, style.WS_SHEET_W, bottom - M)
        self.sheet = Sheet(sheet, k, self.labels, self.compact)
        self._menu = Button("menu", pygame.Rect(M, M, 0, style.WS_BUTTON_H), k=k)
        self._sprue_x, self._sprue_y = M, M + style.WS_BUTTON_H + G
        self._sprue_h = bottom - self._sprue_y
        # the grid: as tall as fits under the name label, centred on the screen when the gutters allow
        top = M + style.WS_LABEL_H + G + style.WS_MAT_BAND + 1
        grid_bottom = bottom - style.WS_MAT_BAND
        left = M + sprue.max_width() + style.WS_GUTTER + style.WS_MAT_RULER
        right = sheet.x - style.WS_GUTTER - style.WS_MAT_BAND
        lo, hi = style.WS_CELL
        cell = max(lo, min(hi, (grid_bottom - top) // config.GRID_H, (right - left) // config.GRID_W))
        gw, gh = cell * config.GRID_W, cell * config.GRID_H
        gx = W // 2 - gw // 2
        if gx < left or gx + gw > right:
            gx = left + (right - left - gw) // 2
        self._grid = pygame.Rect(gx, grid_bottom - gh, gw, gh)
        self._cell = cell
        self.cell_px = cell * k
        self.grid_rect = kit.rect_to_screen(self._grid, k)
        self._mat = overlay.mat_rect(self._grid)
        # the strip: LAUNCH on the right, then clear and mirror; the starters take the left
        sy = self._strip_y
        lw = stencil.width(self.labels["launch"].upper(), stencil.MEDIUM) + 12
        key_w = kit.keycap(self.labels["launch_key"], 1).get_width()
        launch = pygame.Rect(W - M - lw - key_w - 4, sy + (style.WS_STRIP_H - style.WS_LAUNCH_H) // 2,
                             lw + key_w + 4, style.WS_LAUNCH_H)
        cw = kit.text_width(self.labels["clear"].upper()) + 10
        clear = pygame.Rect(launch.x - 2 * G - cw, sy + (style.WS_STRIP_H - style.WS_BUTTON_H) // 2,
                            cw, style.WS_BUTTON_H)
        mw = kit.TICK + 4 + kit.text_width(self.labels["mirror"]) + 3 + kit.KEY_H + 6
        mirror = pygame.Rect(clear.x - G - mw, clear.y, mw, style.WS_BUTTON_H)
        self._btn_launch = Button("launch", launch, k=k)
        self._btn_clear = Button("clear", clear, k=k)
        self._btn_sym = Button("toggle_symmetry", mirror, k=k)
        self._starters_right = mirror.x - 2 * G
        self._btn_reroll = Button("reroll_name", pygame.Rect(0, M + 3, 0, style.WS_LABEL_H - 6), k=k)
        self._goal_prev = Button("goal_prev", self.sheet.arrows["prev"], k=k)
        self._goal_next = Button("goal_next", self.sheet.arrows["next"], k=k)

    # ------------------------------------------------------------------- parts
    def set_parts(self, parts: Sequence[PartInfo]) -> None:
        """Give the palette its parts. Call once after construction and again whenever the
        catalogue changes. They are grouped by category (style.CATEGORIES order, the given
        order inside a group); the first ten go on the first sprue."""
        self._parts = list(parts)
        self._by_id = {p.id: p for p in self._parts}
        known = [cat for cat, _ in style.CATEGORIES]
        cats = [c for c in known if any(p.category == c for p in self._parts)]
        cats += [c for c in dict.fromkeys(p.category for p in self._parts) if c not in known]
        self._order = [p.id for c in cats for p in self._parts if p.category == c]
        self._sprue = sprue.layout(self._order, self._sprue_x, self._sprue_y, self._sprue_h)
        px = self._sprue.cell - 3
        self._icons = {}
        for pid in self._order:
            try:
                icon = self._icon_provider(pid, px)          # baked at logical size, scaled by K
            except Exception:  # noqa: BLE001 - a missing icon must never break the workshop
                icon = None
            self._icons[pid] = overlay.pixel_icon(icon, px, self.k)

    def part_rect(self, part_id: str) -> pygame.Rect | None:
        """Screen rectangle of a part's opening on the sprue (for tutorials and tests)."""
        for c in self._sprue.cells:
            if c.part_id == part_id:
                return kit.rect_to_screen(c.rect, self.k)
        return None

    def button_rect(self, button_id: str, name: str | None = None) -> pygame.Rect | None:
        """Screen rectangle of a button (for tutorials and tests).

        button_id is the action it sends: "launch", "clear", "toggle_symmetry",
        "reroll_name", "menu", "goal_prev", "goal_next" or "load_design" (then `name`
        picks which starter). The starter buttons exist once the UI has been drawn
        with a state that lists them.
        """
        for b in self._buttons():
            if b.id == button_id and (name is None or b.payload == name):
                return b.rect
        return None

    # ----------------------------------------------------------- grid mapping
    def grid_to_screen(self, gx: float, gy: float) -> tuple[float, float]:
        """Screen position of grid point (gx, gy). (0, 0) is the bottom-left corner of the grid; +gy goes up."""
        return (self.grid_rect.left + gx * self.cell_px, self.grid_rect.bottom - gy * self.cell_px)

    def grid_to_logical(self, gx: float, gy: float) -> tuple[int, int]:
        """The logical pixel of grid point (gx, gy)."""
        return (int(math.floor(self._grid.left + gx * self._cell)), int(math.floor(self._grid.bottom - gy * self._cell)))

    def screen_to_grid(self, sx: float, sy: float) -> tuple[int, int]:
        """The grid cell under a screen position. Not clamped: use ``in_grid`` to test it."""
        return (int(math.floor((sx - self.grid_rect.left) / self.cell_px)),
                int(math.floor((self.grid_rect.bottom - sy) / self.cell_px)))

    @staticmethod
    def in_grid(gx: int, gy: int) -> bool:
        """True if cell (gx, gy) lies on the build grid."""
        return 0 <= gx < config.GRID_W and 0 <= gy < config.GRID_H

    def footprint_origin(self, sx: float, sy: float, width: int = 1, height: int = 1) -> tuple[int, int]:
        """Bottom-left cell of a width x height footprint centred on the cursor."""
        fx = (sx - self.grid_rect.left) / self.cell_px
        fy = (self.grid_rect.bottom - sy) / self.cell_px
        return (int(math.floor(fx - width / 2.0 + 0.5)), int(math.floor(fy - height / 2.0 + 0.5)))

    def cells_rect(self, gx: int, gy: int, w: int, h: int) -> pygame.Rect:
        """Logical rect of a w x h footprint whose bottom-left cell is (gx, gy)."""
        x, y = self.grid_to_logical(gx, gy + h)
        return pygame.Rect(x, y, w * self._cell, h * self._cell)

    def _selected_size(self) -> tuple[int, int]:
        p = self._by_id.get(self._selected) if self._selected else None
        return (p.width, p.height) if p else (1, 1)

    # ----------------------------------------------------------- the scene's extras
    def set_goals(self, rows: Sequence[GoalRow], chosen: str) -> None:
        """The free-flight goals the picker offers (in order) and the one chosen. No rows hides the picker."""
        self._goals = list(rows)
        self._goal_id = chosen

    def set_note_targets(self, targets: Sequence[tuple[float, float] | None]) -> None:
        """For each of the state's warnings, the grid point its call-out points at (None: no pointer)."""
        self._targets = list(targets)

    def notify(self, text: str, seconds: float = style.WS_NOTE_SECONDS) -> None:
        """A one-line message under the name label for a few seconds."""
        self._note, self._note_left = str(text), float(seconds)

    def _goal(self) -> GoalRow | None:
        for g in self._goals:
            if g.id == self._goal_id:
                return g
        return self._goals[0] if self._goals else None

    def _goal_step(self, step: int) -> BuilderAction | None:
        if not self._goals:
            return None
        ids = [g.id for g in self._goals]
        i = ids.index(self._goal_id) if self._goal_id in ids else 0
        self._goal_id = ids[(i + step) % len(ids)]
        return BuilderAction("pick_goal", name=self._goal_id)

    # ------------------------------------------------------------------ events
    def _buttons(self) -> list[Button]:
        out = [self._btn_launch, self._btn_clear, self._btn_sym, self._btn_reroll, *self._design_buttons]
        if self.menu_enabled:
            out.append(self._menu)
        if len(self._goals) > 1:
            out += [self._goal_prev, self._goal_next]
        return out

    def _update_hover(self) -> None:
        pos = self._ml
        for b in self._buttons():
            b.hover = b.lrect.collidepoint(pos)
        self._hover_part = None
        if self._sprue.rect.collidepoint(pos):
            for c in self._sprue.cells:
                if c.rect.collidepoint(pos):
                    self._hover_part = c.part_id
                    break

    def _set_mouse(self, pos) -> None:
        self._mouse = (int(pos[0]), int(pos[1]))
        self._ml = (kit.to_logical(self._mouse[0], self.k), kit.to_logical(self._mouse[1], self.k))
        self._update_hover()

    def handle_event(self, event) -> BuilderAction | None:
        """Feed one pygame event. Returns what the player asked for, or None.

        Left click: pick a part on the sprue, place it on the grid, press a button.
        Right click: remove the part under the cursor (or put the held part away
        when off the grid). Keys: 1-9 and 0 pick the first sprue's parts, Shift
        with 1-9 the second's; Enter launches, Esc puts the part away, M toggles
        mirroring, G picks the next goal.
        """
        t = event.type
        if t == pygame.MOUSEMOTION:
            self._set_mouse(event.pos)
            cell: tuple[int, int] | None = None
            if self.grid_rect.collidepoint(self._mouse):
                w, h = self._selected_size()
                cell = self.footprint_origin(*self._mouse, w, h)
            if cell != self._last_hover:
                self._last_hover = cell
                if cell is None:
                    return BuilderAction("hover")
                return BuilderAction("hover", gx=cell[0], gy=cell[1])
            return None
        if t == pygame.MOUSEBUTTONDOWN:
            self._set_mouse(event.pos)
            on_grid = self.grid_rect.collidepoint(self._mouse)
            if event.button == 1:
                for b in self._buttons():
                    if b.hover:
                        b.down = True
                        return self._press(b)
                if self._hover_part is not None:
                    return self._select(None if self._hover_part == self._selected else self._hover_part)
                if on_grid and self._selected:
                    w, h = self._selected_size()
                    gx, gy = self.footprint_origin(*self._mouse, w, h)
                    return BuilderAction("place", part_id=self._selected, gx=gx, gy=gy)
            elif event.button == 3:
                if on_grid:
                    gx, gy = self.screen_to_grid(*self._mouse)
                    return BuilderAction("remove", gx=gx, gy=gy)
                if self._selected:
                    return self._select(None)
            return None
        if t == pygame.MOUSEBUTTONUP:
            for b in self._buttons():
                b.down = False
            return None
        if t == pygame.KEYDOWN:
            return self._key(event)
        return None

    def set_labels(self, labels: dict[str, str] | None) -> None:
        """The labels to draw (the built-in ones, then these): the scene passes the key caps of the device in
        use. The panels are laid out again, since a cap's width moves LAUNCH and its neighbours."""
        self.labels = dict(style.LABELS)
        if labels:
            self.labels.update(labels)
        self._layout()
        self.faces = Faces(self)
        self._designs_key = None              # the starters are placed again at the next draw
        self._update_hover()

    def act(self, action: str) -> BuilderAction | None:
        """A "workshop" action with no mouse or key event behind it (a pad's button): "launch", "mirror",
        "next_goal", "prev_part" or "next_part"."""
        if action == "launch":
            return self._press(self._btn_launch)
        if action == "mirror":
            return BuilderAction("toggle_symmetry")
        if action == "next_goal":
            return self._goal_step(1)
        if action in ("prev_part", "next_part") and self._order:
            now = self._selected or self._hover_part
            i = self._order.index(now) if now in self._order else -1
            if i < 0 and action == "prev_part":
                i = 0
            return self._select(self._order[(i + (1 if action == "next_part" else -1)) % len(self._order)])
        return None

    def set_keys(self, keys: dict[str, Sequence[int]]) -> None:
        """Which keys do what, as {action id: keys} (the scene's bindings for its "workshop" actions). Actions
        left out keep their keys; ones the workshop UI does not know are ignored."""
        for action, codes in keys.items():
            self.keys[action] = tuple(codes)

    def _key(self, event) -> BuilderAction | None:
        key = event.key
        shift = bool(getattr(event, "mod", 0) & pygame.KMOD_SHIFT)
        for slot in range(SLOTS):
            codes = self.keys.get(f"part_{slot + 1}", ())
            if key in codes:
                # Shift with the slot's first key (the number row) picks from the second sprue
                i = slot + (style.WS_SPRUE_MAIN if shift and key == codes[0] else 0)
                return self._select(self._order[i]) if i < len(self._order) else None
        if key in self.keys.get("launch", ()):
            return self._press(self._btn_launch)
        if key == pygame.K_ESCAPE and self._selected:
            return self._select(None)            # Esc is the App's: in the game it arrives as on_escape
        if key in self.keys.get("mirror", ()):
            return BuilderAction("toggle_symmetry")
        if key in self.keys.get("next_goal", ()):
            return self._goal_step(1)
        return None

    def _select(self, part_id: str | None) -> BuilderAction:
        self._selected = part_id
        self._last_hover = None          # the footprint size changed: re-announce the hover
        return BuilderAction("select_part", part_id=part_id)

    def _press(self, b: Button) -> BuilderAction | None:
        if b.id == "launch":
            if not self._launch_ok:
                self._nudge = 1.0        # shake the reason instead of launching
                return None
            return BuilderAction("launch")
        if b.id == "load_design":
            return BuilderAction("load_design", name=b.payload)
        if b.id in ("goal_prev", "goal_next"):
            return self._goal_step(-1 if b.id == "goal_prev" else 1)
        return BuilderAction(b.id)

    def update(self, dt: float) -> None:
        """Advance the small animations (optional; draw works without it)."""
        dt = max(0.0, min(0.25, float(dt)))
        self._time += dt
        self._nudge = max(0.0, self._nudge - dt * 3.0)
        self._note_left = max(0.0, self._note_left - dt)

    # -------------------------------------------------------------------- draw
    def draw(self, surface: pygame.Surface, state: BuilderState) -> None:
        """Draw the workshop UI onto a cleared straight-alpha surface. The middle of the
        cutting mat is left open for the GPU-drawn pad and rocket underneath."""
        self._selected = state.selected_part
        self._launch_ok = bool(state.launch_ok)
        self._sync_design_buttons(state.designs)
        self.faces.draw(surface, state)

    def _sync_design_buttons(self, names: Sequence[str]) -> None:
        key = tuple(names)
        if key == self._designs_key:
            return
        self._designs_key = key
        M, G = style.WS_MARGIN, style.WS_GAP
        x = M
        self._design_buttons = []
        y = self._strip_y + (style.WS_STRIP_H - style.WS_BOX_H) // 2
        for name in names:
            w = stencil.width(name.upper(), stencil.SMALL) + 12
            if x + w > self._starters_right:
                break
            self._design_buttons.append(Button("load_design", pygame.Rect(x, y, w, style.WS_BOX_H), name, k=self.k))
            x += w + G
        self._update_hover()
