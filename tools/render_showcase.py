"""Renderer showcase: draws eight compositions with FAKE data and saves PNGs.

    .venv/bin/python tools/render_showcase.py [--out DIR] [--only pad,orbit] [--no-bench]
                                              [--size 1280x720] [--high-dpi] [--scale 1.0] [--quality 2]
    .venv/bin/python tools/render_showcase.py --check        # geometry self-check, no images

Nothing here touches the simulation: the "solar system" below is a handful of
hand-placed circles, and the rocket is a placeholder sprite drawn in this file.
It exists so the renderer can be judged (and tuned) on its own, and it is also
the smallest complete example of how to drive `game.render`.

The window is always hidden. Output:
    01_pad.png      rocket on the pad, sky above, a HUD flame drawn with screen-space particles
    02_ascent.png   100 m up at 3 px/m, exhaust plume, curved horizon
    03_orbit.png    the whole home world, its halo and terminator, a trajectory, a moon
    04_map.png      system map: tiny bodies, orbit circles, the star
    05_kinds.png    every visual kind, plus terra asleep (awaken 0) and awake (awaken 1)
    06_bursts.png   an explosion burst and an awaken burst
    07_plume_air.png / 08_plume_vacuum.png   the same engine in dense air and in vacuum
and the average frame time of the pad and orbit compositions.

Output folder: --out, else $FAR_LANTERN_RENDER_OUT, else
<system temp>/far_lantern/build/render.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
import time
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

from game import config, theme  # noqa: E402
from game.render import Camera, ParticleSystem, Renderer, create_window  # noqa: E402
from game.visuals import BodyVisual, make_visual  # noqa: E402

T = theme.ACTIVE
TWO_PI = 2.0 * math.pi


# ---------------------------------------------------------------------------
# Fake data
# ---------------------------------------------------------------------------
@dataclass
class FakeBody:
    id: str
    visual: BodyVisual
    pos: tuple[float, float]
    radius: float
    is_star: bool = False
    terrain: np.ndarray | None = None
    orbit: tuple[tuple[float, float], float] | None = None     # (centre, radius) for the map

    def surface(self, angle: float) -> float:
        """Distance from the centre to the ground at a world angle (same lookup as the sim)."""
        if self.terrain is None:
            return self.radius
        n = len(self.terrain)
        u = (angle % TWO_PI) * n / TWO_PI
        i = int(u) % n
        f = u - int(u)
        return self.radius + float(self.terrain[i] * (1 - f) + self.terrain[(i + 1) % n] * f)


def fake_terrain(seed: int, amplitude: float, pad_angle: float | None = math.pi / 2) -> np.ndarray:
    """Rolling hills with a flat shelf for the launch pad."""
    rng = np.random.default_rng(seed)
    n = config.TERRAIN_SAMPLES
    a = np.arange(n) / n * TWO_PI
    h = np.zeros(n)
    for k, amp in ((3, 1.0), (7, 0.55), (13, 0.42), (29, 0.22), (61, 0.12), (127, 0.05)):
        h += amp * np.sin(a * k + rng.uniform(0, TWO_PI))
    h = (h - h.min()) / (h.max() - h.min()) * amplitude
    if pad_angle is not None:
        d = np.abs((a - pad_angle + math.pi) % TWO_PI - math.pi)
        w = np.clip((d - math.radians(1.2)) / math.radians(3.5), 0.0, 1.0)
        w = w * w * (3 - 2 * w)
        level = float(np.interp(pad_angle, a, h))
        h = level + (h - level) * w
    return h.astype(np.float32)


def build_system() -> dict[str, FakeBody]:
    """A toy system. The star sits at the origin; the home world is placed so the pad gets afternoon light."""
    star = FakeBody("star", make_visual("star", 1), (0.0, 0.0), 5200.0, is_star=True)
    home_angle = math.radians(-50.0)
    home_orbit = 62000.0
    home_pos = (home_orbit * math.cos(home_angle), home_orbit * math.sin(home_angle))
    home = FakeBody("home", make_visual("terra", 7, atmosphere_height=220.0), home_pos, 1000.0,
                    terrain=fake_terrain(3, 34.0), orbit=((0.0, 0.0), home_orbit))
    moon_pos = (home_pos[0] + 2050.0, home_pos[1] + 880.0)
    moon = FakeBody("moon", make_visual("moon", 3), moon_pos, 210.0,
                    terrain=fake_terrain(5, 9.0, None), orbit=(home_pos, math.hypot(2050.0, 880.0)))
    bodies = {b.id: b for b in (star, home, moon)}
    for i, (kind, orbit, radius, atm, ang) in enumerate((
            ("lava", 26000.0, 600.0, 90.0, 2.2), ("desert", 43000.0, 800.0, 140.0, 0.6),
            ("gas", 98000.0, 3000.0, 500.0, 2.9), ("ice", 128000.0, 900.0, 120.0, 4.4),
            ("dark", 158000.0, 700.0, 0.0, 1.2))):
        pos = (orbit * math.cos(ang), orbit * math.sin(ang))
        bodies[kind] = FakeBody(kind, make_visual(kind, 11 + i, atmosphere_height=atm), pos, radius,
                                orbit=((0.0, 0.0), orbit))
    return bodies


# ---------------------------------------------------------------------------
# Placeholder rocket sprite (the real ones come from game.art)
# ---------------------------------------------------------------------------
def make_rocket_sprite(ppm: int = config.SPRITE_PPM) -> tuple[pygame.Surface, pygame.Surface, pygame.Surface, tuple[float, float]]:
    """A simple nose-up rocket: (albedo, normal, emissive, size in metres).

    Drawn at 3x and scaled down for clean edges. The normal map treats the hull
    as a cylinder so the sun shades it round.
    """
    wm, hm = 4.0, 10.0
    ss = 3
    w, h = int(wm * ppm) * ss, int(hm * ppm) * ss
    k = ppm * ss                                    # pixels per metre while drawing

    def pt(x: float, y: float) -> tuple[float, float]:
        return (w / 2 + x * k, h - y * k)            # metres (x from the axis, y from the tail) -> pixels

    albedo = pygame.Surface((w, h), pygame.SRCALPHA)
    hull_mask = pygame.Surface((w, h), pygame.SRCALPHA)   # where the round hull is (for normals)
    flat_mask = pygame.Surface((w, h), pygame.SRCALPHA)   # fins and legs: flat normals
    emissive = pygame.Surface((w, h), pygame.SRCALPHA)

    # fins (behind the hull)
    for side in (-1, 1):
        fin = [pt(side * 0.95, 3.4), pt(side * 1.95, 1.1), pt(side * 1.95, 0.35), pt(side * 0.95, 1.2)]
        pygame.draw.polygon(albedo, T.trim, fin)
        pygame.draw.polygon(flat_mask, (255, 255, 255, 255), fin)
    # engine bell
    bell = [pt(-0.55, 1.55), pt(0.55, 1.55), pt(0.85, 0.25), pt(-0.85, 0.25)]
    pygame.draw.polygon(albedo, T.metal_dark, bell)
    pygame.draw.polygon(hull_mask, (255, 255, 255, 255), bell)
    pygame.draw.rect(albedo, T.metal, pygame.Rect(*pt(-0.78, 0.55), 1.56 * k, 0.12 * k))
    # hull
    hull = pygame.Rect(*pt(-1.0, 7.6), 2.0 * k, 6.1 * k)
    pygame.draw.rect(albedo, T.hull, hull, border_radius=int(0.12 * k))
    pygame.draw.rect(hull_mask, (255, 255, 255, 255), hull, border_radius=int(0.12 * k))
    pygame.draw.rect(albedo, T.hull_alt, pygame.Rect(*pt(-1.0, 4.4), 2.0 * k, 2.6 * k))
    pygame.draw.rect(albedo, T.trim_alt, pygame.Rect(*pt(-1.0, 4.75), 2.0 * k, 0.32 * k))
    pygame.draw.rect(albedo, T.metal, pygame.Rect(*pt(-1.0, 1.72), 2.0 * k, 0.22 * k))
    for seam in (4.4, 6.1):
        pygame.draw.rect(albedo, tuple(int(c * 0.82) for c in T.hull), pygame.Rect(*pt(-1.0, seam), 2.0 * k, 0.05 * k))
    # nose: an ogive
    nose = [pt(-1.0, 7.55)]
    for i in range(25):
        t = i / 24
        half = (1.0 - t ** 1.9) ** 0.62
        nose.append(pt(-half, 7.55 + 2.25 * t))
    for i in range(24, -1, -1):
        t = i / 24
        half = (1.0 - t ** 1.9) ** 0.62
        nose.append(pt(half, 7.55 + 2.25 * t))
    pygame.draw.polygon(albedo, T.trim, nose)
    pygame.draw.polygon(hull_mask, (255, 255, 255, 255), nose)
    # porthole
    cx, cy = pt(0.0, 6.75)
    pygame.draw.circle(albedo, T.metal_dark, (cx, cy), 0.50 * k)
    pygame.draw.circle(albedo, T.window_glow, (cx, cy), 0.36 * k)
    pygame.draw.circle(emissive, (*T.window_glow, 255), (cx, cy), 0.36 * k)
    pygame.draw.circle(emissive, (*T.flame_core, 255), (cx, cy + 0.06 * k), 0.15 * k)

    size = (w // ss, h // ss)
    albedo = pygame.transform.smoothscale(albedo, size)
    emissive = pygame.transform.smoothscale(emissive, size)
    hull_a = pygame.surfarray.array_alpha(pygame.transform.smoothscale(hull_mask, size)).T      # (h, w)
    flat_a = pygame.surfarray.array_alpha(pygame.transform.smoothscale(flat_mask, size)).T

    # normals: across each row the hull is a half cylinder
    hh, ww = hull_a.shape
    nx = np.zeros((hh, ww), dtype=np.float32)
    xs = np.arange(ww, dtype=np.float32)
    for row in range(hh):
        cols = np.nonzero(hull_a[row] > 40)[0]
        if len(cols) > 1:
            left, right = cols[0], cols[-1]
            nx[row] = np.clip((xs - (left + right) * 0.5) / max((right - left) * 0.5, 1.0), -0.97, 0.97)
    on_hull = hull_a > 40
    nx = np.where(on_hull, nx, np.where(xs[None, :] < ww / 2, -0.45, 0.45) * (flat_a > 40))
    nz = np.sqrt(np.clip(1.0 - nx * nx, 0.0, 1.0))
    rgb = np.zeros((hh, ww, 3), dtype=np.uint8)
    rgb[:, :, 0] = np.clip((nx * 0.5 + 0.5) * 255, 0, 255)
    rgb[:, :, 1] = 128
    rgb[:, :, 2] = np.clip((nz * 0.5 + 0.5) * 255, 0, 255)
    normal = pygame.image.frombuffer(np.dstack([rgb, np.maximum(hull_a, flat_a)]).tobytes(), (ww, hh), "RGBA").copy()
    return albedo, normal, emissive, (wm, hm)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def lin(color, alpha: float = 1.0) -> tuple[float, float, float, float]:
    r, g, b = theme.linear(color[:3])
    return (r, g, b, alpha)


def font(chain: tuple[str, ...], size: int, bold: bool = False) -> pygame.font.Font:
    """First available system font from a theme fallback chain (never downloads anything)."""
    for name in chain:
        if pygame.font.match_font(name):
            return pygame.font.SysFont(name, size, bold=bold)
    return pygame.font.Font(None, size)


def caption_panel(ui: pygame.Surface, text: str, sub: str, pos: tuple[int, int]) -> pygame.Rect:
    """A translucent caption, to show the UI layer compositing crisply over the frame."""
    f1 = font(T.fonts_display, 22, bold=True)
    f2 = font(T.fonts_ui, 14)
    a = f1.render(text, True, T.ui_text)
    b = f2.render(sub, True, T.ui_text_dim)
    rect = pygame.Rect(pos[0], pos[1], max(a.get_width(), b.get_width()) + 28, a.get_height() + b.get_height() + 18)
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, T.ui_panel, panel.get_rect(), border_radius=10)
    pygame.draw.rect(panel, T.ui_panel_edge, panel.get_rect(), width=1, border_radius=10)
    panel.blit(a, (14, 7))
    panel.blit(b, (14, 9 + a.get_height()))
    ui.blit(panel, rect.topleft)
    return rect


def ellipse_points(a: float, e: float, arg: float, n: int = 160) -> np.ndarray:
    """A Kepler ellipse round the focus at the origin (semi-major axis a, eccentricity e)."""
    th = np.linspace(0.0, TWO_PI, n, endpoint=False)
    r = a * (1 - e * e) / (1 + e * np.cos(th))
    return np.stack([r * np.cos(th + arg), r * np.sin(th + arg)], axis=1)


def circle_points(centre: tuple[float, float], radius: float, n: int = 256) -> np.ndarray:
    th = np.linspace(0.0, TWO_PI, n, endpoint=False)
    return np.stack([centre[0] + radius * np.cos(th), centre[1] + radius * np.sin(th)], axis=1)


class Showcase:
    """Holds the renderer, the fake system and the six compositions."""

    def __init__(self, renderer: Renderer, size: tuple[int, int]) -> None:
        self.r = renderer
        self.size = size
        self.bodies = build_system()
        for b in self.bodies.values():
            if b.terrain is not None:
                renderer.set_terrain(b.id, b.terrain)
        albedo, normal, emissive, self.rocket_size = make_rocket_sprite()
        self.rocket = renderer.create_sprite(albedo, normal, emissive)
        self.ui = pygame.Surface(size, pygame.SRCALPHA)
        self.hud_flame = ParticleSystem(512, seed=4)
        self.plume = ParticleSystem(seed=2)
        self.bursts = ParticleSystem(seed=3)
        self._prepared: str | None = None

    # ------------------------------------------------------------ shared bits
    @property
    def sun(self) -> tuple[float, float]:
        return self.bodies["star"].pos

    def pad_point(self, body: FakeBody, angle: float, altitude: float = 0.0) -> tuple[float, float]:
        rad = body.surface(angle) + altitude
        return (body.pos[0] + rad * math.cos(angle), body.pos[1] + rad * math.sin(angle))

    def draw_system(self, near_first: tuple[str, ...] = ()) -> None:
        """Star first, then worlds, far to near (anything named in near_first is drawn last)."""
        order = [b for b in self.bodies.values() if b.is_star]
        order += [b for b in self.bodies.values() if not b.is_star and b.id not in near_first]
        order += [self.bodies[i] for i in near_first]
        for b in order:
            self.r.draw_body(b.id, b.visual, b.pos, b.radius, is_star=b.is_star)

    def feed_hud_flame(self, centre: tuple[float, float], frames: int = 1) -> None:
        """A tiny flame in UI pixels: proves screen-space particles bloom under the UI."""
        rng = self.hud_flame.rng
        for _ in range(frames):
            n = 3
            self.hud_flame.emit(centre[0] + rng.normal(0, 2.2, n), centre[1] + rng.normal(0, 1.5, n),
                                rng.normal(0, 5, n), rng.uniform(-46, -26, n), rng.uniform(0.35, 0.7, n),
                                rng.uniform(5.0, 8.0, n), (2.6, 1.7, 0.75, 0.85), size_end=1.5,
                                color_end=(1.3, 0.3, 0.06, 0.0))
            self.hud_flame.update(1 / 60)

    # ------------------------------------------------------------ 1. the pad
    def compose_pad(self, t: float) -> None:
        r, home = self.r, self.bodies["home"]
        up = math.pi / 2
        foot = self.pad_point(home, up)
        cam = Camera(foot[0] + 6.0, foot[1] + 13.0, 8.0, size=self.size)
        cam.set_up_direction(up)
        if self._prepared != "pad":
            self._prepared = "pad"
            self.hud_flame.clear()
            self.feed_hud_flame((92.0, self.size[1] - 74.0), 60)
            self.ui.fill((0, 0, 0, 0))
            caption_panel(self.ui, "On the pad", "8 px per metre  /  home world, 1 km radius", (28, 26))
            # the lantern instrument: a ring with a clear middle so the flame shows through
            cx, cy = 92, self.size[1] - 70
            pygame.draw.circle(self.ui, T.ui_panel, (cx, cy), 46)
            pygame.draw.circle(self.ui, (0, 0, 0, 0), (cx, cy), 36)
            pygame.draw.circle(self.ui, T.ui_panel_edge, (cx, cy), 46, width=1)
            pygame.draw.circle(self.ui, (*T.ui_accent, 150), (cx, cy), 36, width=2)
        self.feed_hud_flame((92.0, self.size[1] - 74.0))
        r.begin_frame(cam, t, self.sun)
        r.draw_background()
        self.draw_system(("home",))
        r.draw_sprite(self.rocket, foot, up, self.rocket_size, pivot=(0.5, 0.025))
        r.draw_particles(self.hud_flame, space="screen")
        r.end_frame(self.ui)

    # --------------------------------------------------------- 2. the ascent
    def compose_ascent(self, t: float) -> None:
        r, home = self.r, self.bodies["home"]
        ang = math.pi / 2 - 0.035
        heading = ang - 0.16                         # leaning into the gravity turn
        pos = self.pad_point(home, ang, 100.0)
        vel = (60.0 * math.cos(heading), 60.0 * math.sin(heading))
        nozzle = (pos[0] - home.pos[0] - 0.4 * math.cos(heading), pos[1] - home.pos[1] - 0.4 * math.sin(heading))
        if self._prepared != "ascent":
            self._prepared = "ascent"
            self.plume.clear()
            dt = 1 / 60
            # run the plume for two seconds, moving the nozzle like a climbing rocket
            for i in range(120, 0, -1):
                back = i * dt
                x, y = nozzle[0] - vel[0] * back, nozzle[1] - vel[1] * back
                self.plume.emit_exhaust(x, y, heading + math.pi, vel[0], vel[1], 1.0, air=0.55, size=1.5, dt=dt)
                self.plume.update(dt, gravity=(0.0, -9.0))
            self.ui.fill((0, 0, 0, 0))
            caption_panel(self.ui, "Ascent", "3 px per metre  /  100 m up, plume in thinning air", (28, 26))
        cam = Camera(pos[0], pos[1] - 26.0, 3.0, size=self.size)
        cam.set_up_direction(ang)
        r.begin_frame(cam, t, self.sun)
        r.draw_background()
        self.draw_system(("home",))
        r.draw_sprite(self.rocket, pos, heading, self.rocket_size, pivot=(0.5, 0.45), glow=(1.6, 0.9, 0.35))
        r.draw_particles(self.plume, origin=home.pos)
        r.end_frame(self.ui)

    # ----------------------------------------------------------- 3. in orbit
    def compose_orbit(self, t: float) -> None:
        r, home = self.r, self.bodies["home"]
        cam = Camera(home.pos[0] + 380.0, home.pos[1] + 60.0, 0.235, size=self.size)
        if self._prepared != "orbit":
            self._prepared = "orbit"
            self.ui.fill((0, 0, 0, 0))
            caption_panel(self.ui, "Low orbit", "the whole home world on screen", (28, 26))
        r.begin_frame(cam, t, self.sun)
        r.draw_background()
        self.draw_system(("home",))
        orbit = ellipse_points(1420.0, 0.11, 0.6)
        r.draw_polyline(orbit, lin(T.orbit_line, 0.95), 2.0, closed=True, origin=home.pos)
        # where the craft is, and the two apsides
        craft = (home.pos[0] + orbit[150][0], home.pos[1] + orbit[150][1])
        for idx, col in ((0, T.marker_pe), (80, T.marker_ap)):
            c = (home.pos[0] + orbit[idx][0], home.pos[1] + orbit[idx][1])
            r.draw_polyline(circle_points(c, 46.0, 32), lin(col, 1.0), 2.0, closed=True)
        # the moon's rail, dashed
        moon = self.bodies["moon"]
        r.draw_polyline(circle_points(*moon.orbit, 200), lin(T.body_orbit, 0.55), 1.5, closed=True, dashed=True)
        heading = math.atan2(orbit[151][1] - orbit[149][1], orbit[151][0] - orbit[149][0])
        r.draw_sprite(self.rocket, craft, heading, (self.rocket_size[0] * 11, self.rocket_size[1] * 11))
        r.end_frame(self.ui)

    # ------------------------------------------------------ 4. the system map
    def compose_map(self, t: float) -> None:
        r = self.r
        cam = Camera(4000.0, -6000.0, 0.00212, size=self.size)
        if self._prepared != "map":
            self._prepared = "map"
            self.ui.fill((0, 0, 0, 0))
            caption_panel(self.ui, "System map", "worlds are a few pixels wide, the star still glows", (28, 26))
            f = font(T.fonts_ui, 13)
            for b in self.bodies.values():
                if b.is_star or b.id == "moon":
                    continue
                sx, sy = cam.world_to_screen(*b.pos)
                label = f.render(b.id, True, T.ui_text_dim)
                self.ui.blit(label, (sx + 10, sy - 18))
        r.begin_frame(cam, t, self.sun)
        r.draw_background()
        for b in self.bodies.values():
            if b.orbit is not None and b.id != "moon":
                r.draw_polyline(circle_points(*b.orbit, 400), lin(T.body_orbit, 0.60), 1.5, closed=True)
        self.draw_system()
        home = self.bodies["home"]
        # a transfer arc leaving home: solid, then a dashed "next patch" in the warm colour
        arc = ellipse_points(52000.0, 0.19, math.radians(-50.0) + math.pi, 400)
        r.draw_polyline(arc[200:330], lin(T.orbit_line, 0.95), 2.0, fade=0.75)
        r.draw_polyline(circle_points(home.pos, 2400.0, 48), lin(T.orbit_next, 0.9), 1.5, closed=True, dashed=True)
        r.end_frame(self.ui)

    # ------------------------------------------------- 5. every visual kind
    def compose_kinds(self, t: float) -> None:
        r = self.r
        cols, rows = 5, 2
        cell_w, cell_h = self.size[0] / cols, self.size[1] / rows
        zoom = 0.1
        cam = Camera(0.0, 0.0, zoom, size=self.size)
        entries: list[tuple[str, BodyVisual, float, bool]] = [
            ("star", make_visual("star", 1), 620.0, True),
            ("terra", make_visual("terra", 7, 220.0), 950.0, False),
            ("desert", make_visual("desert", 12, 150.0), 950.0, False),
            ("ice", make_visual("ice", 14, 140.0), 950.0, False),
            ("lava", make_visual("lava", 11, 110.0), 950.0, False),
            ("gas", make_visual("gas", 13, 300.0), 560.0, False),
            ("moon", make_visual("moon", 3), 950.0, False),
            ("dark", replace(make_visual("dark", 15), emissive_strength=1.4), 950.0, False),
            ("terra, awaken 0", replace(make_visual("terra", 21, 220.0), awaken=0.0), 950.0, False),
            ("terra, awaken 1", replace(make_visual("terra", 21, 220.0), awaken=1.0), 950.0, False),
        ]
        if self._prepared != "kinds":
            self._prepared = "kinds"
            self.ui.fill((0, 0, 0, 0))
            f = font(T.fonts_display, 17, bold=True)
            for i, (name, *_rest) in enumerate(entries):
                cx = (i % cols + 0.5) * cell_w
                cy = (i // cols + 1) * cell_h - 26
                label = f.render(name, True, T.ui_text)
                self.ui.blit(label, (cx - label.get_width() / 2, cy))
        # one light for the whole sheet, from the upper left, far enough to be parallel
        r.begin_frame(cam, t, (-4.0e6, 3.2e6))
        r.draw_background()
        for i, (name, visual, radius, is_star) in enumerate(entries):
            sx = (i % cols + 0.5) * cell_w
            sy = (i // cols + 0.46) * cell_h
            wx, wy = cam.screen_to_world(sx, sy)
            r.draw_body(f"kind{i}", visual, (wx, wy), radius, is_star=is_star)
        r.end_frame(self.ui)

    # ------------------------------------------------------------ 6. bursts
    def compose_bursts(self, t: float) -> None:
        r, home = self.r, self.bodies["home"]
        up = math.radians(47.0)                        # the dusk side of the home world
        foot = self.pad_point(home, up)
        cam = Camera(foot[0], foot[1], 7.0, size=self.size)
        cam.set_up_direction(up)
        cam.x, cam.y = cam.screen_to_world(self.size[0] / 2, self.size[1] / 2 - 120)
        left = cam.screen_to_world(self.size[0] * 0.27, self.size[1] * 0.42)
        right_sx = self.size[0] * 0.72
        right_ang = math.atan2(cam.screen_to_world(right_sx, 0)[1] - home.pos[1],
                               cam.screen_to_world(right_sx, 0)[0] - home.pos[0])
        right = self.pad_point(home, right_ang, 0.6)
        if self._prepared != "bursts":
            self._prepared = "bursts"
            p = self.bursts
            p.clear()
            g = (-9.0 * math.cos(up), -9.0 * math.sin(up))
            p.emit_burst(right[0] - home.pos[0], right[1] - home.pos[1], 0.0, 0.0, "awaken", 1.3, up=right_ang)
            for _ in range(36):
                p.update(1 / 60, g)
            p.emit_burst(left[0] - home.pos[0], left[1] - home.pos[1], 0.0, 0.0, "explosion", 1.2, up=up)
            for _ in range(15):
                p.update(1 / 60, g)
            self.ui.fill((0, 0, 0, 0))
            caption_panel(self.ui, "Bursts", "left: explosion at 0.25 s   right: awaken at 0.85 s", (28, 26))
        r.begin_frame(cam, t, self.sun)
        r.draw_background()
        self.draw_system(("home",))
        r.draw_sprite(self.rocket, right, right_ang, self.rocket_size, pivot=(0.5, 0.025))
        r.draw_particles(self.bursts, origin=home.pos)
        r.end_frame(self.ui)

    # -------------------------------------------- 7 and 8. plume close-ups
    def _compose_plume(self, t: float, air: float, key: str, title: str, sub: str) -> None:
        r, home = self.r, self.bodies["home"]
        if air > 0.5:                                  # just off the ground of the home world
            ang = math.pi / 2 + 0.2
            pos = self.pad_point(home, ang, 14.0)
        else:                                          # high above it, in vacuum
            ang = math.pi / 2 - 0.5
            pos = self.pad_point(home, ang, 900.0)
        heading = ang + (0.04 if air > 0.5 else 0.12)
        speed = 5.0 if air > 0.5 else 40.0
        vel = (speed * math.cos(heading), speed * math.sin(heading))
        nozzle = (pos[0] - home.pos[0] - 4.3 * math.cos(heading), pos[1] - home.pos[1] - 4.3 * math.sin(heading))
        if self._prepared != key:
            self._prepared = key
            self.plume.clear()
            dt = 1 / 60
            for i in range(180, 0, -1):
                back = i * dt
                x, y = nozzle[0] - vel[0] * back, nozzle[1] - vel[1] * back
                self.plume.emit_exhaust(x, y, heading + math.pi, vel[0], vel[1], 1.0, air=air, size=1.5, dt=dt)
                # the floor makes exhaust splash sideways across the ground instead of sinking into it
                self.plume.update(dt, gravity=(-9.0 * math.cos(ang), -9.0 * math.sin(ang)),
                                  ground=(0.0, 0.0, home.surface(ang) + 0.3))
            self.ui.fill((0, 0, 0, 0))
            caption_panel(self.ui, title, sub, (28, 26))
        drop = 4.0 if air > 0.5 else 9.0
        cam = Camera(pos[0] - drop * math.cos(heading), pos[1] - drop * math.sin(heading), 11.0, size=self.size)
        cam.set_up_direction(ang)
        r.begin_frame(cam, t, self.sun)
        r.draw_background()
        self.draw_system(("home",))
        r.draw_particles(self.plume, origin=home.pos)
        r.draw_sprite(self.rocket, pos, heading, self.rocket_size, pivot=(0.5, 0.45), glow=(1.8, 1.0, 0.4))
        r.end_frame(self.ui)

    def compose_plume_air(self, t: float) -> None:
        self._compose_plume(t, 1.0, "plume_air", "Plume in dense air", "air = 1.0: a pencil of flame, steam splashing across the ground")

    def compose_plume_vacuum(self, t: float) -> None:
        self._compose_plume(t, 0.0, "plume_vac", "Plume in vacuum", "air = 0.0: the same engine balloons wide, no smoke")

    COMPOSITIONS = (("01_pad", "compose_pad"), ("02_ascent", "compose_ascent"), ("03_orbit", "compose_orbit"),
                    ("04_map", "compose_map"), ("05_kinds", "compose_kinds"), ("06_bursts", "compose_bursts"),
                    ("07_plume_air", "compose_plume_air"), ("08_plume_vacuum", "compose_plume_vacuum"))


# ---------------------------------------------------------------------------
# Self-check (--check): fast assertions that the renderer's geometry is right
# ---------------------------------------------------------------------------
def run_checks(renderer: Renderer, size: tuple[int, int]) -> int:
    """Checks that need a GL context. Returns the number of failures."""
    from game.render import sun_shade
    from game.render.line_pass import build_strip

    failures = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal failures
        failures += 0 if ok else 1
        print(f"  {'ok  ' if ok else 'FAIL'}  {name}{('  (' + detail + ')') if detail else ''}")

    def frame_array() -> np.ndarray:
        return pygame.surfarray.array3d(renderer.read_pixels()).astype(np.int32)      # [x, y, rgb]

    # switch off everything decorative so the measurements are clean
    saved = (config.NEBULA_STRENGTH, config.STAR_DENSITY, config.POST_GRAIN, config.POST_CHROMA, config.POST_LENS_GLOW,
             config.HILLS_ENABLED)
    config.NEBULA_STRENGTH = config.STAR_DENSITY = config.POST_GRAIN = config.POST_CHROMA = config.POST_LENS_GLOW = 0.0
    config.HILLS_ENABLED = False

    # 1. camera maths round-trips, and "up" really is up
    cam = Camera(1234.5, -987.25, 3.7, size=size)
    cam.set_up_direction(2.1)
    sx, sy = cam.world_to_screen(1300.0, -900.0)
    wx, wy = cam.screen_to_world(sx, sy)
    check("camera round trip", abs(wx - 1300.0) < 1e-6 and abs(wy + 900.0) < 1e-6)
    ux, uy = cam.world_to_screen(cam.x + 10 * math.cos(2.1), cam.y + 10 * math.sin(2.1))
    check("set_up_direction points up", abs(ux - size[0] / 2) < 1e-6 and uy < size[1] / 2)

    # 2. the renderer puts a world point exactly where the camera says it is,
    #    even 20,000 km from the origin with the view rotated
    for label, origin in (("near origin", (0.0, 0.0)), ("2e7 m from origin", (2.0e7, -1.3e7))):
        cam = Camera(origin[0] + 40.0, origin[1] - 15.0, 6.0, size=size)
        cam.set_up_direction(0.7)
        target = (origin[0] + 55.5, origin[1] - 3.25)
        dot = ParticleSystem(8)
        dot.emit(target[0] - origin[0], target[1] - origin[1], 0.0, 0.0, 10.0, 0.5, (40.0, 40.0, 40.0, 1.0),
                 color_end=(40.0, 40.0, 40.0, 1.0))
        renderer.begin_frame(cam, 0.0, None)
        renderer.draw_particles(dot, origin=origin)
        renderer.end_frame(None)
        a = frame_array().sum(axis=2)
        out_scale = a.shape[0] / size[0]
        ys, xs = np.nonzero(a.T > a.max() * 0.9)
        px, py = xs.mean() / out_scale, ys.mean() / out_scale
        ex, ey = cam.world_to_screen(*target)
        check(f"world point lands on its pixel, {label}", abs(px + 0.5 - ex) < 1.5 and abs(py + 0.5 - ey) < 1.5,
              f"drawn ({px:.1f}, {py:.1f}) expected ({ex:.1f}, {ey:.1f})")

    # 3. the terrain silhouette is where the sim's lookup says the ground is
    terrain = fake_terrain(9, 30.0, None)
    moon = FakeBody("check_moon", make_visual("moon", 4), (5.0e5, 2.0e5), 400.0, terrain=terrain)
    renderer.set_terrain(moon.id, terrain)
    worst = 0.0
    for ang in (0.3, 1.7, 3.9, 5.5):
        rad = moon.surface(ang)
        ground = (moon.pos[0] + rad * math.cos(ang), moon.pos[1] + rad * math.sin(ang))
        cam = Camera(ground[0], ground[1], 10.0, size=size)
        cam.set_up_direction(ang)
        renderer.begin_frame(cam, 0.0, (moon.pos[0] + 1e6 * math.cos(ang + 0.5), moon.pos[1] + 1e6 * math.sin(ang + 0.5)))
        renderer.draw_body(moon.id, moon.visual, moon.pos, moon.radius)
        renderer.end_frame(None)
        a = frame_array().sum(axis=2)
        col = a[a.shape[0] // 2, :]                           # the pixel column through the screen centre
        lit = np.nonzero(col > col.max() * 0.5)[0]            # half brightness: ignores the bloom above the rim
        edge = lit[0] / (a.shape[1] / size[1]) if len(lit) else -999.0
        worst = max(worst, abs(edge - size[1] / 2))
    check("terrain edge matches the height lookup", worst < 2.0, f"worst error {worst:.2f} px")

    # 4. empty space is the theme's indigo, not black
    renderer.begin_frame(Camera(0.0, 0.0, 1.0, size=size), 0.0, None)
    renderer.draw_background()
    renderer.end_frame(None)
    a = frame_array()
    centre = a[a.shape[0] // 2 - 20: a.shape[0] // 2 + 20, a.shape[1] // 2 - 20: a.shape[1] // 2 + 20].reshape(-1, 3).mean(axis=0)
    want = np.array(T.space, dtype=float)
    check("space is deep indigo", bool(np.all(np.abs(centre - want) < 6.0)) and centre.min() > 3.0,
          f"got {centre.round(1).tolist()} want {list(T.space)}")

    # 5. the UI composites 1:1 on top
    ui = pygame.Surface(size, pygame.SRCALPHA)
    ui.fill((0, 0, 0, 0))
    pygame.draw.rect(ui, (200, 40, 90, 255), pygame.Rect(100, 50, 60, 30))
    renderer.begin_frame(Camera(0.0, 0.0, 1.0, size=size), 0.0, None)
    renderer.end_frame(ui)
    frame = renderer.read_pixels()
    k = frame.get_width() / size[0]
    inside = tuple(frame.get_at((int(130 * k), int(65 * k))))[:3]
    outside = tuple(frame.get_at((int(98 * k), int(48 * k))))[:3]
    check("UI is composited crisp and unflipped", max(abs(inside[i] - (200, 40, 90)[i]) for i in range(3)) <= 2
          and max(outside) < 60, f"inside {inside} outside {outside}")
    (config.NEBULA_STRENGTH, config.STAR_DENSITY, config.POST_GRAIN, config.POST_CHROMA, config.POST_LENS_GLOW,
     config.HILLS_ENABLED) = saved

    # 6. particles: pure numpy bookkeeping
    ps = ParticleSystem(64)
    ps.emit(np.zeros(10), 0.0, 1.0, 0.0, 1.0, 0.5, (1.0, 1.0, 1.0))
    ps.update(0.5)
    check("particles move", ps.count == 10 and abs(ps.pos[0, 0] - 0.5) < 1e-6)
    ps.update(0.6)
    check("particles expire", ps.count == 0)
    ps.emit(np.zeros(100), 0.0, 0.0, 0.0, 1.0, 0.5, (1.0, 1.0, 1.0))
    check("pool never overflows", ps.count == 64)
    ps.clear()
    ps.emit(0.0, 5.0, 0.0, -10.0, 5.0, 0.2, (1.0, 1.0, 1.0))
    for _ in range(60):
        ps.update(1 / 60, ground=(0.0, 0.0, 3.0))
    check("ground stops particles", math.hypot(*ps.pos[0]) >= 3.0 - 1e-6)
    for kind in ("explosion", "dust", "sparks", "puff", "awaken"):
        ps.emit_burst(0.0, 0.0, 0.0, 0.0, kind, up=1.0)
    ps.emit_exhaust(0.0, 0.0, -1.57, 0.0, 0.0, 1.0, air=0.5)
    check("every burst kind emits", ps.count > 0)

    # 7. helpers
    occ = [((0.0, 0.0), 1000.0)]
    check("sun_shade", sun_shade((-1500.0, 0.0), (-1e6, 0.0), occ) == 1.0 and sun_shade((1500.0, 0.0), (-1e6, 0.0), occ) == 0.0)
    strip, length = build_strip(np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]]), False, 2.0)
    check("polyline strip", strip.shape == (6, 4) and abs(length - 20.0) < 1e-6)
    return failures


def default_out() -> Path:
    """Where the pictures go when --out is not given."""
    env = os.environ.get("FAR_LANTERN_RENDER_OUT")
    return Path(env) if env else Path(tempfile.gettempdir()) / "far_lantern" / "build" / "render"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=None, help="folder for the PNGs (default: see the module docstring)")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--only", default="", help="comma-separated names, e.g. pad,orbit")
    ap.add_argument("--no-bench", action="store_true")
    ap.add_argument("--high-dpi", action="store_true", help="use the pygame.Window Retina path")
    ap.add_argument("--scale", type=float, default=None, help="override config.RENDER_SCALE")
    ap.add_argument("--quality", type=int, default=None, help="override config.RENDER_QUALITY (0..2)")
    ap.add_argument("--time", type=float, default=20.0, help="scene time in seconds for the stills")
    ap.add_argument("--check", action="store_true", help="run the renderer self-check instead of saving images")
    args = ap.parse_args()

    size = tuple(int(v) for v in args.size.lower().split("x"))
    if args.scale is not None:
        config.RENDER_SCALE = args.scale
    out = Path(args.out) if args.out else default_out()
    out.mkdir(parents=True, exist_ok=True)

    pygame.init()
    win = create_window(size, hidden=True, high_dpi=args.high_dpi)        # never visible
    ctx = win.ctx
    print(f"GL {ctx.info['GL_VERSION']} on {ctx.info['GL_RENDERER']}")
    print(f"window {win.size}  drawable {win.drawable_size}  render scale {config.RENDER_SCALE}")
    renderer = Renderer(ctx, win.size, win.drawable_size, quality=args.quality)
    renderer.apply_theme(T)
    print(f"internal target {renderer.internal_size}  quality {renderer.quality}")
    if args.check:
        failures = run_checks(renderer, win.size)
        print("self-check passed" if failures == 0 else f"self-check: {failures} FAILED")
        renderer.release()
        pygame.quit()
        return 1 if failures else 0
    show = Showcase(renderer, win.size)

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    for name, method in Showcase.COMPOSITIONS:
        if only and not any(o in name for o in only):
            continue
        compose = getattr(show, method)
        for i in range(3):                     # a few frames so particles and uploads settle
            compose(args.time + i / 60)
        ctx.finish()
        path = out / f"{name}.png"
        pygame.image.save(renderer.read_pixels(), str(path))
        print(f"saved {path}")

    if not args.no_bench:
        frames = 120
        for name, method in (("pad", "compose_pad"), ("orbit", "compose_orbit")):
            compose = getattr(show, method)
            for i in range(10):
                compose(args.time + i / 60)
            ctx.finish()
            start = time.perf_counter()
            for i in range(frames):
                compose(args.time + i / 60)
                ctx.finish()                   # wait for the GPU so this is the true cost of a frame
            ms = (time.perf_counter() - start) * 1000.0 / frames
            print(f"bench {name:6s} {ms:6.2f} ms per frame over {frames} frames at {size[0]}x{size[1]}"
                  f" (internal {renderer.internal_size[0]}x{renderer.internal_size[1]})")
    renderer.release()
    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
