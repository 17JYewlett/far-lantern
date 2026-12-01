"""Drawing helpers for the flight scene: sprite cache, worlds, orbit circles, trajectory, pad.

Everything here is stateless except `SpriteCache`. The flight scene calls
these in the frame order from docs/ARCHITECTURE.md:

    background -> orbit circles -> star and worlds (far to near)
               -> trajectory -> pad, debris, vessel -> particles -> labels on the UI

Colours come from theme roles; numbers from game/scenes/tuning.py. The labels the
scene writes on the UI layer (world names, marker labels, the opening call-out)
are in flight_labels.py and re-exported here.
"""
from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np

from game import art, config, theme
from game.content import strings
from game.render import Camera, Renderer, SpriteHandle
from game.scenes import mars_base, tuning
from game.sim.bodies import Body, SolarSystem
from game.sim.design import RocketDesign
from game.sim.world import World
from game.scenes.flight_labels import (Marker, bake_key_hint, draw_body_labels, draw_key_note,  # noqa: F401
                                       draw_markers, draw_opening_callout)
from game.ui import widgets

_TWO_PI = 2.0 * math.pi
_UNIT_CIRCLE = np.stack([np.cos(np.linspace(0.0, _TWO_PI, 24, endpoint=False)),
                         np.sin(np.linspace(0.0, _TWO_PI, 24, endpoint=False))], axis=1)


def _smoothstep(lo: float, hi: float, x: float) -> float:
    if hi <= lo:
        return 1.0 if x >= hi else 0.0
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def linear_rgba(role_color: tuple[int, ...], alpha: float = 1.0) -> tuple[float, float, float, float]:
    """A theme colour (8-bit sRGB) as the linear RGBA the renderer wants."""
    r, g, b = theme.linear(role_color[:3])
    return (r, g, b, alpha)


# ============================================================================
# Sprites
# ============================================================================
@dataclass
class CraftSprite:
    """An uploaded design sprite and the grid cells it covers."""

    handle: SpriteHandle
    bounds: tuple[int, int, int, int]        # min_gx, min_gy, max_gx, max_gy (max exclusive)

    @property
    def size_m(self) -> tuple[float, float]:
        """(width, height) of the whole sprite in metres."""
        x0, y0, x1, y1 = self.bounds
        return ((x1 - x0) * config.CELL_M, (y1 - y0) * config.CELL_M)

    def pivot(self, grid_point: tuple[float, float]) -> tuple[float, float]:
        """Sprite pivot (fraction from the left, fraction from the tail) for a point in grid cells."""
        x0, y0, x1, y1 = self.bounds
        return ((grid_point[0] - x0) / max(x1 - x0, 1), (grid_point[1] - y0) / max(y1 - y0, 1))


class SpriteCache:
    """Bakes design sprites with game.art and keeps the GPU handles.

    Vessel sprites are keyed by `RocketDesign.signature()` (it changes on
    staging, booster drops and damage). Debris sprites are keyed by the
    piece's stable id and freed when the piece is gone.
    """

    def __init__(self, renderer: Renderer) -> None:
        self.renderer = renderer
        self._designs: OrderedDict[str, CraftSprite] = OrderedDict()
        self._debris: dict[int, CraftSprite] = {}
        self._fixed: dict[str, SpriteHandle] = {}       # the pad, the Mars base, the canopy
        # what stands beside a site's base, drawn with it behind the rocket: (body id, angle) -> drawers called
        # as drawer(renderer, system, t, zoom, shade) (Marmalade beside Io's camp: game/scenes/eruption_flight.py)
        self.beside: dict[tuple[str, float], list] = {}

    def _bake(self, design: RocketDesign) -> CraftSprite:
        sprites, bounds = art.render_design(design.as_tuples())
        handle = self.renderer.create_sprite(sprites.albedo, sprites.normal, sprites.emissive)
        return CraftSprite(handle, bounds)

    def design(self, design: RocketDesign) -> CraftSprite | None:
        """Sprite for a design (None if it has no parts)."""
        if not design.parts:
            return None
        key = design.signature()
        hit = self._designs.get(key)
        if hit is not None:
            self._designs.move_to_end(key)
            return hit
        entry = self._bake(design)
        self._designs[key] = entry
        while len(self._designs) > tuning.SPRITE_CACHE_SIZE:
            _, old = self._designs.popitem(last=False)
            self.renderer.release_sprite(old.handle)
        return entry

    def debris(self, piece_id: int, design: RocketDesign) -> CraftSprite | None:
        """Sprite for a piece of debris (its design never changes, so the stable id is the key)."""
        hit = self._debris.get(piece_id)
        if hit is None and design.parts:
            hit = self._debris[piece_id] = self._bake(design)
        return hit

    def prune_debris(self, live_ids: set[int]) -> None:
        """Free the sprites of debris pieces that no longer exist."""
        for piece_id in [i for i in self._debris if i not in live_ids]:
            self.renderer.release_sprite(self._debris.pop(piece_id).handle)

    def pad(self, base: bool = False) -> SpriteHandle:
        """The launch pad sprite (or, with ``base``, the Mars base that stands in its place), baked on first use."""
        key = "base" if base else "pad"
        if key not in self._fixed:
            sprites = mars_base.render_base() if base else art.render_pad()
            self._fixed[key] = self.renderer.create_sprite(sprites.albedo, sprites.normal, sprites.emissive)
        return self._fixed[key]

    def canopy(self) -> SpriteHandle:
        """The open parachute canopy, baked on first use."""
        if "canopy" not in self._fixed:
            sprites = art.render_canopy()
            self._fixed["canopy"] = self.renderer.create_sprite(sprites.albedo, sprites.normal, sprites.emissive)
        return self._fixed["canopy"]

    def fixed(self, key, bake) -> SpriteHandle:
        """Any other sprite that never changes (Marmalade's cone: game/scenes/io_volcano.py), baked on first
        use by `bake()`, which returns a game.art SpriteSet, and kept under `key`."""
        if key not in self._fixed:
            sprites = bake()
            self._fixed[key] = self.renderer.create_sprite(sprites.albedo, sprites.normal, sprites.emissive)
        return self._fixed[key]

    def release(self) -> None:
        """Free every GPU texture this cache created."""
        for entry in list(self._designs.values()) + list(self._debris.values()):
            self.renderer.release_sprite(entry.handle)
        self._designs.clear()
        self._debris.clear()
        for handle in self._fixed.values():
            self.renderer.release_sprite(handle)
        self._fixed.clear()


def draw_craft(renderer: Renderer, sprite: CraftSprite, pos: tuple[float, float], angle: float,
               pivot_grid: tuple[float, float], scale: float = 1.0, shade: float = 1.0,
               glow: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    """Draw a vessel or a piece of debris so that the grid point `pivot_grid` sits at `pos`.

    Normally `pivot_grid` is the centre of mass and `pos` the vessel position.
    `scale` enlarges the sprite around that point (the zoomed-out icon).
    """
    w, h = sprite.size_m
    renderer.draw_sprite(sprite.handle, pos, angle, (w * scale, h * scale), sprite.pivot(pivot_grid), shade, glow)


def pad_position(system: SolarSystem, t: float, height: float = 0.0) -> tuple[float, float]:
    """Absolute position of the launch pad's ground point (plus `height` metres straight up)."""
    home = system.home
    hx, hy = home.position_at(t)
    ang = system.pad_angle
    reach = home.surface_radius(ang) + height
    return (hx + reach * math.cos(ang), hy + reach * math.sin(ang))


def has_base(system: SolarSystem) -> bool:
    """Does this system's home world have a base where the pad would be (Red Dust's Mars)?"""
    return "base" in (getattr(system, "sites", None) or {})


def draw_pad(renderer: Renderer, cache: SpriteCache, system: SolarSystem, t: float, zoom: float,
             shade: float = 1.0) -> None:
    """The launch pad on the home world, standing on the pad's ground point (on a world with a
    base site, the base stands there instead: domes, an airlock and a landing plate, no gantry)."""
    base = has_base(system)
    cells_w, cells_h = mars_base.CELLS if base else art.PAD_SIZE_CELLS
    if cells_w * config.CELL_M * zoom < tuning.PAD_MIN_PX:
        return
    ang = system.pad_angle
    pos = pad_position(system, t)
    # the rocket stands on the blast plate, which is a little above the sprite's bottom edge
    pivot = (0.5, 0.0 if base else art.style.PAD_PLATE_CELLS / cells_h)
    renderer.draw_sprite(cache.pad(base), pos, ang, (cells_w * config.CELL_M, cells_h * config.CELL_M), pivot, shade)


def site_position(system: SolarSystem, t: float, body_id: str, angle: float) -> tuple[float, float]:
    """Absolute position of the ground point at a world angle on any world (a story's site: Io's camp)."""
    body = system.get(body_id)
    bx, by = body.position_at(t)
    reach = body.surface_radius(angle)
    return (bx + reach * math.cos(angle), by + reach * math.sin(angle))


def draw_site_base(renderer: Renderer, cache: SpriteCache, system: SolarSystem, t: float, zoom: float,
                   body_id: str, angle: float, shade: float = 1.0) -> None:
    """The base sprite (domes, an airlock and a landing plate) standing on the ground at a story's site
    away from the home pad (Io's survey camp: game/scenes/story_director.py BASE_SITES), as draw_pad
    stands it at a base on the home world. What stands beside it (SpriteCache.beside) is drawn with it."""
    for drawer in cache.beside.get((body_id, angle), ()):
        drawer(renderer, system, t, zoom, shade)
    cells_w, cells_h = mars_base.CELLS
    if cells_w * config.CELL_M * zoom < tuning.PAD_MIN_PX:
        return
    pos = site_position(system, t, body_id, angle)
    renderer.draw_sprite(cache.pad(True), pos, angle, (cells_w * config.CELL_M, cells_h * config.CELL_M),
                         (0.5, 0.0), shade)


def draw_canopies(renderer: Renderer, cache: SpriteCache, world: World, anchor_local: tuple[float, float],
                  scale: float = 1.0, shade: float = 1.0) -> None:
    """Open parachute canopies, behind the vessel. When the vessel is drawn as an enlarged
    icon (``scale`` > 1, grown around ``anchor_local``, relative to its world's centre) the
    canopies grow with it, so they stay on its riser."""
    canopies = world.canopies() if hasattr(world, "canopies") else []
    if not canopies:
        return
    handle = cache.canopy()
    bx, by = world.vessel.body.position_at(world.time)
    ax, ay = anchor_local
    aspect = art.CANOPY_CELLS[1] / art.CANOPY_CELLS[0]
    for c in canopies:
        if c.inflation <= 0.0 or c.diameter <= 0.0:
            continue
        x = ax + (c.anchor_x - ax) * scale
        y = ay + (c.anchor_y - ay) * scale
        d = c.diameter * scale
        renderer.draw_sprite(handle, (bx + x, by + y), c.angle, (d, d * aspect), (0.5, 0.0), shade)


def vessel_screen_point(cam: Camera, world: World, anchor_grid: tuple[float, float], scale: float = 1.0,
                        up: float = 0.55) -> tuple[float, float] | None:
    """Screen point on the right side of the vessel, ``up`` of the way from its tail to its
    nose, as drawn (enlarged around ``anchor_grid`` by ``scale``). For call-outs that point
    at the rocket. None when there is no vessel to point at."""
    v = world.vessel
    if v.destroyed or not v.design.parts:
        return None
    x0, y0, x1, y1 = v.design.bounds()
    ax, ay = v.grid_to_local(*anchor_grid)
    px, py = v.grid_to_local(x1, y0 + (y1 - y0) * up)
    bx, by = v.body.position_at(world.time)
    return cam.world_to_screen(bx + ax + (px - ax) * scale, by + ay + (py - ay) * scale)


def vessel_screen_rect(cam: Camera, world: World, anchor_grid: tuple[float, float],
                       scale: float = 1.0) -> tuple[int, int, int, int] | None:
    """Screen box (x, y, w, h) round the vessel as drawn (enlarged around ``anchor_grid`` by
    ``scale``), at least tuning.VESSEL_CLEAR_MIN_PX across, so a tiny icon still has room kept
    round it, and stretched tuning.VESSEL_CLEAR_AHEAD_PX past its nose (where it is heading).
    For what the HUD keeps clear of. None when there is no vessel."""
    v = world.vessel
    if v.destroyed or not v.design.parts:
        return None
    x0, y0, x1, y1 = v.design.bounds()
    ax, ay = v.grid_to_local(*anchor_grid)
    bx, by = v.body.position_at(world.time)
    xs, ys = [], []
    for gx, gy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        px, py = v.grid_to_local(gx, gy)
        sx, sy = cam.world_to_screen(bx + ax + (px - ax) * scale, by + ay + (py - ay) * scale)
        xs.append(sx)
        ys.append(sy)
    least = tuning.VESSEL_CLEAR_MIN_PX
    cx, cy = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5
    w, h = max(least, max(xs) - min(xs)), max(least, max(ys) - min(ys))
    x0, y0, x1, y1 = cx - w * 0.5, cy - h * 0.5, cx + w * 0.5, cy + h * 0.5
    nose_x, nose_y = cam.world_to_screen(bx + ax + math.cos(v.angle), by + ay + math.sin(v.angle))
    sx, sy = cam.world_to_screen(bx + ax, by + ay)
    dx, dy = nose_x - sx, nose_y - sy
    norm = math.hypot(dx, dy)
    if norm > 1e-9:                               # the stretch ahead of the nose, on screen
        ahead = tuning.VESSEL_CLEAR_AHEAD_PX
        tip_x = (x0 + x1) * 0.5 + dx / norm * (w * 0.5 + ahead)
        tip_y = (y0 + y1) * 0.5 + dy / norm * (h * 0.5 + ahead)
        x0, y0, x1, y1 = min(x0, tip_x), min(y0, tip_y), max(x1, tip_x), max(y1, tip_y)
    return (int(x0), int(y0), int(math.ceil(x1 - x0)), int(math.ceil(y1 - y0)))


# ============================================================================
# Worlds
# ============================================================================
@dataclass
class BodyOnScreen:
    """A world that was drawn this frame and where it landed on screen (for labels)."""

    body: Body
    pos: tuple[float, float]       # absolute world position
    sx: float
    sy: float
    radius_px: float


def draw_bodies(renderer: Renderer, cam: Camera, system: SolarSystem, t: float) -> list[BodyOnScreen]:
    """Draw the star and every world that can be seen, far to near. Returns what was drawn (for labels)."""
    w, h = cam.size
    half_diag = 0.5 * math.hypot(w, h)
    seen: list[tuple[float, BodyOnScreen]] = []
    for body in system.bodies:
        pos = body.position_at(t)
        sx, sy = cam.world_to_screen(pos[0], pos[1])
        radius_px = body.radius * cam.zoom
        # how far its light reaches: the corona of the star, the rings and halo of a world
        reach = radius_px * (config.STAR_CORONA_RADII + 1.0 if body.is_star else 3.2) + 48.0
        if math.hypot(sx - w * 0.5, sy - h * 0.5) - reach > half_diag:
            continue
        gap = math.hypot(pos[0] - cam.x, pos[1] - cam.y) - body.radius
        seen.append((math.inf if body.is_star else gap, BodyOnScreen(body, pos, sx, sy, radius_px)))
    seen.sort(key=lambda item: -item[0])          # the star first, the world we are closest to last
    out = []
    for _, item in seen:
        b = item.body
        renderer.draw_body(b.id, b.visual, item.pos, b.radius, is_star=b.is_star)
        out.append(item)
    return out


def _ring_arc(cam: Camera, centre: tuple[float, float], radius: float) -> tuple[np.ndarray, bool] | None:
    """Points (relative to `centre`) of the part of a circle that can be on screen, and whether it closes.

    A huge circle is sampled only along its visible arc, so it stays smooth
    and passes exactly through the world that rides on it.
    """
    dx, dy = cam.x - centre[0], cam.y - centre[1]
    dist = math.hypot(dx, dy)
    vis = cam.visible_radius()
    if dist - vis > radius or dist + vis < radius:
        return None
    n = tuning.RING_SEGMENTS
    if dist <= vis * 1.05 or radius <= vis * 1.5:
        ang = np.linspace(0.0, _TWO_PI, n, endpoint=False)
        closed = True
    else:
        half = min(math.pi, math.asin(min(1.0, vis / dist)) * 1.15 + 0.01)
        ang = math.atan2(dy, dx) + np.linspace(-half, half, n)
        closed = False
    return np.stack([radius * np.cos(ang), radius * np.sin(ang)], axis=1), closed


def draw_orbit_rings(renderer: Renderer, cam: Camera, system: SolarSystem, t: float) -> None:
    """The circles the worlds ride on. They appear by themselves once a world is small on screen,
    and only while they read as rings: one far bigger than the screen (tuning.RING_HUGE_DIAG), whose
    visible arc would cross the view as a near-straight line, is left out."""
    color = theme.linear(theme.ACTIVE.body_orbit)
    for body in system.bodies:
        parent = body.parent
        if parent is None:
            continue
        ring_px = body.orbit_radius * cam.zoom
        fade = _smoothstep(tuning.RING_MIN_PX, tuning.RING_MIN_PX * 2.0, ring_px)
        fade *= 1.0 - _smoothstep(tuning.RING_BODY_PX[0], tuning.RING_BODY_PX[1], body.radius * cam.zoom)
        diag = math.hypot(cam.size[0], cam.size[1])
        far, gone = tuning.RING_HUGE_DIAG             # far bigger than the screen it would cross it as a line
        fade *= 1.0 - _smoothstep(far * diag, gone * diag, ring_px)
        if fade <= 0.01:
            continue
        centre = parent.position_at(t)
        arc = _ring_arc(cam, centre, body.orbit_radius)
        if arc is None:
            continue
        points, closed = arc
        renderer.draw_polyline(points, (color[0], color[1], color[2], tuning.RING_ALPHA * fade), 1.5,
                               closed=closed, origin=centre)


# ============================================================================
# Trajectory
# ============================================================================
def _screen_ring(renderer: Renderer, sx: float, sy: float, radius: float, color: tuple[float, float, float, float]) -> None:
    pts = _UNIT_CIRCLE * radius
    renderer.draw_polyline(pts, color, 1.6, closed=True, origin=(sx, sy), space="screen")


def draw_trajectory(renderer: Renderer, cam: Camera, world: World, wide: float) -> list[Marker]:
    """The predicted path as glowing lines, with rings on the high and low points.

    Returns the labels for those points; draw them on the UI with `draw_markers`.
    `wide` (0..1) says how zoomed out the view is: the line is fainter close up.
    """
    patches = world.predict()
    if not patches:
        return []
    th = theme.ACTIVE
    t = world.time
    system = world.system
    in_air = world.vessel.air_density > 0.0
    lo, hi = tuning.TRAJECTORY_ALPHA
    alpha = lo + (hi - lo) * wide
    w, h = cam.size
    markers: list[Marker] = []
    ship_sx, ship_sy = cam.world_to_screen(*world.vessel.world_position(t))

    def mark(origin: tuple[float, float], point: tuple[float, float], label: str, altitude: float,
             role: tuple[int, int, int]) -> None:
        sx, sy = cam.world_to_screen(origin[0] + point[0], origin[1] + point[1])
        if not (-20.0 <= sx <= w + 20.0 and -20.0 <= sy <= h + 20.0):
            return
        if math.hypot(sx - ship_sx, sy - ship_sy) < tuning.MARKER_CLEAR_PX:
            return                                   # it would sit on top of the vessel
        _screen_ring(renderer, sx, sy, tuning.MARKER_RADIUS_PX, linear_rgba(role, 0.95))
        num, unit = widgets.fmt_distance(altitude)
        cx, cy = cam.world_to_screen(origin[0], origin[1])
        markers.append(Marker(sx, sy, f"{label} {num} {unit}", role, (sx - cx, sy - cy)))

    join: tuple[float, float] | None = None       # absolute point where the previous patch ended, as drawn
    for i, patch in enumerate(patches):
        try:
            body = system.get(patch.body_id)
        except KeyError:
            continue
        meeting = i > 0 and body.parent is not None and body.parent.id == patches[i - 1].body_id
        if join is not None and patch.points:
            # Later patches are in another world's frame, and that world will have moved by the
            # time we get there. Hang each one on the end of the patch before it, so the line is
            # unbroken and a moon we are going to meet is drawn where it WILL be.
            origin = (join[0] - patch.points[0][0], join[1] - patch.points[0][1])
        else:
            origin = body.position_at(t)
        if patch.points:
            join = (origin[0] + patch.points[-1][0], origin[1] + patch.points[-1][1])
        role = th.orbit_line if i == 0 else th.orbit_next
        last = i == len(patches) - 1
        fade = tuning.TRAJECTORY_FADE if (last and patch.end != "closed") else 0.0
        if len(patch.points) >= 2:
            # line grammar: the path you are on now is solid; a guess (drag in the air) and
            # everything after the next world's pull are dashed (predicted)
            renderer.draw_polyline(patch.points, linear_rgba(role, alpha), tuning.TRAJECTORY_WIDTH_PX,
                                   dashed=(i > 0 or in_air), fade=fade, origin=origin)
        if meeting:
            ghost = max(body.radius, 9.0 / max(cam.zoom, 1e-9))
            ring = _UNIT_CIRCLE * ghost
            renderer.draw_polyline(ring, linear_rgba(th.orbit_next, 0.7), 1.5, closed=True, dashed=True, origin=origin)
            sx, sy = cam.world_to_screen(origin[0], origin[1])
            if 0.0 <= sx <= w and 0.0 <= sy <= h:
                markers.append(Marker(sx, sy - ghost * cam.zoom - 12.0,
                                      strings.MARKER_ENCOUNTER.format(body=body.name.upper()), th.orbit_next))
        # markers only once the orbit is big enough on screen to read them
        reach = body.radius + (patch.ap_alt if math.isfinite(patch.ap_alt) else max(patch.pe_alt, 0.0))
        if reach * cam.zoom * 2.0 < tuning.MARKER_MIN_SPAN_PX:
            continue
        if patch.apoapsis is not None and math.isfinite(patch.ap_alt):
            mark(origin, patch.apoapsis, strings.MARKER_APOAPSIS, patch.ap_alt, th.marker_ap)
        if patch.periapsis is not None and patch.pe_alt > 0.0:
            mark(origin, patch.periapsis, strings.MARKER_PERIAPSIS, patch.pe_alt, th.marker_pe)
    return markers
