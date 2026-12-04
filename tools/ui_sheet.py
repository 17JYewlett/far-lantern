"""Showcase sheets for the UI (game/ui). Run it, then LOOK at the PNGs.

    .venv/bin/python tools/ui_sheet.py [--out DIR] [--size 1280x720 ...] [--only kit|hud|builder|report] [--bench]

The kit pages (Sprue and Decals, game/ui/kit.py), for each --size:
    kit_hud.png       the pad: roundel, clock decal, call-out, the decal strip with
                      numbered readouts, the sprue frame (part No. 1)
    kit_sheet.png     an instruction sheet holding every piece: the stencil set at
                      each height, the type, the palette with contrast ratios,
                      marks, lines, arrowheads, clocks in each state, frames
    kit_lid.png       the kit-box lid the menu is drawn on
The first mockup's sheets, drawn with the restyled shared widgets:
    hud_pad.png, hud_orbit.png, hud_landing.png, builder*.png, report*.png

Files for sizes other than 1600x900 get the size as a suffix. Default sizes:
1600x900, 1280x720, 1024x576 and 1920x1080 (K = 2, 2, 2, 3). --bench measures Hud.draw.
Every sheet is saved opaque (24-bit, `opaque`): the cards and the HUD show on their sky in any viewer.

No window is shown: the script only needs a 1x1 display, on SDL's dummy video
driver (as the tests are). On macOS's own driver a plain Surface takes the
window's ARGB format, so the cards' colour-keyed pieces (card_parts.keyed) land
on the UI layer with alpha 0 and the card vanishes from the sheet. Output goes
to --out, else $FAR_LANTERN_UI_OUT, else <system temp dir>/far_lantern/build/ui.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")      # no window, and plain Surfaces without an alpha channel
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from game import theme  # noqa: E402
from game.ui import (BuilderState, BuilderUI, Hud, HudState, PartInfo,  # noqa: E402
                     ReportCard, kit, stencil)
from game.ui.draw import disc_mask, paint  # noqa: E402


# ---------------------------------------------------------------------------
# Fake scene: pixel sky, stars, a planet limb, a stand-in rocket (the real ones are GPU-drawn)
# ---------------------------------------------------------------------------
def fake_sky(size: tuple[int, int], planet: str = "low", seed: int = 3) -> pygame.Surface:
    """A logical-resolution indigo sky scaled by K, so the sheet shares the kit's pixel size."""
    th = theme.ACTIVE
    k = kit.k_for(size)
    lw, lh = kit.logical_size(size, k)
    sky = pygame.Surface((lw, lh), pygame.SRCALPHA)
    sky.fill(th.space)
    band = th.nebula_a
    for y in range(lh // 2, lh):          # a dithered glow toward the horizon, no gradient
        for x in range((y % 2), lw, 2 if y < lh * 3 // 4 else 1):
            if (x + y) % (4 if y < lh * 3 // 4 else 2) == 0:
                sky.set_at((x, y), band)
    rng = random.Random(seed)
    for _ in range(lw * lh // 900):
        sky.set_at((rng.randrange(lw), rng.randrange(lh)), th.sky_ink_soft if rng.random() < 0.8 else th.sky_ink)
    if planet != "none":
        r = int(lw * (1.1 if planet == "low" else 0.8))
        cy = lh + r - int(lh * (0.17 if planet == "low" else 0.3))
        disc = disc_mask(2 * r)
        paint(sky, disc, th.trim_alt, lw // 2 - r, cy - r)
        paint(sky, disc[2:, 2:], th.metal_dark, lw // 2 - r + 1, cy - r + 2)
    out = pygame.Surface(size, 0, 24)     # 24-bit: an SRCALPHA blit onto a plain Surface can save with alpha 0
    out.blit(kit.upscale(sky, k), (0, 0))
    return out


def opaque(surf: pygame.Surface) -> pygame.Surface:
    """The sheet as it will be saved: 24-bit, so the PNG has no alpha and opens as drawn (alpha 255 everywhere)."""
    out = pygame.Surface(surf.get_size(), 0, 24)
    out.blit(surf, (0, 0))
    return out


def compose(sky: pygame.Surface, ui: pygame.Surface) -> pygame.Surface:
    out = sky.copy()
    out.blit(ui, (0, 0))
    return out


def stand_in_rocket(pen: kit.Pen, x: int, ground: int) -> tuple[int, int]:
    """A small hull-coloured rocket standing on the ground; returns its nose."""
    th = theme.ACTIVE
    s = pygame.Surface((8, 22), pygame.SRCALPHA)
    s.fill(th.hull, (1, 4, 6, 16))
    s.fill(th.trim, (1, 9, 6, 2))
    s.fill(th.trim, (2, 1, 4, 3))
    s.fill(th.trim, (0, 16, 8, 6))
    s.fill(th.hull_alt, (2, 17, 4, 5))
    pen.blit(kit.upscale(s, pen.k), x - 4, ground - 22)
    return x, ground - 22


# ---------------------------------------------------------------------------
# Kit pages
# ---------------------------------------------------------------------------
def kit_hud(size: tuple[int, int]) -> pygame.Surface:
    th = theme.ACTIVE
    ui = pygame.Surface(size, pygame.SRCALPHA)
    pen = kit.Pen(ui)
    W, H = pen.w, pen.h
    strip_h = 44
    sy = H - strip_h
    ground = H - int(H * 0.17) + 1
    nose = stand_in_rocket(pen, W // 2, ground)
    pen.line(nose[0], nose[1] - 4, nose[0] + 30, nose[1] - 70, th.orbit_line, dashed=True)
    pen.roundel(8, 8, th.trim_alt)
    pen.stencil(8 + kit.ROUNDEL_D + 5, 8, "TARN", stencil.MEDIUM, th.sky_ink)
    pen.text(8 + kit.ROUNDEL_D + 5, 8 + 16 + 4, "on the pad", th.sky_ink_soft)
    pen.clock(W - 8, 8, "DAWN IN", "04:12", align="right")
    pen.callout(W // 2 + 50, nose[1] - 46, 1, "Space", "Light the engine", target=(nose[0] + 6, nose[1] + 3))
    cols = [64, 64 + (W - 72) // 4, 64 + 2 * (W - 72) // 4, 64 + 3 * (W - 72) // 4]
    pen.strip(sy, strip_h, crosses=tuple(c - 10 for c in cols[1:]) + (W - 10,))
    ry = sy + 8
    pen.readout(cols[0], ry, "12", "ALTITUDE", "0084", "m")
    pen.readout(cols[1], ry, "13", "SPEED", "05.1", "m/s")
    pen.readout(cols[2], ry, "14", "FUEL", "", "")
    pen.hazard_bar(cols[2], ry + kit.CAP + kit.READOUT_GAP + 2, 96, 12, 0.72)
    pen.readout(cols[3], ry, "15", "THROTTLE", "", "")
    pen.hazard_bar(cols[3], ry + kit.CAP + kit.READOUT_GAP + 2, 96, 12, 0.35, th.hot)
    pen.sprue(6, sy - 34, 50, 74, number="1", gates="l")
    jar = pygame.Rect(6 + kit.SPRUE_BAR + 5, sy - 34 + kit.SPRUE_BAR + kit.SPRUE_TAB + 3, 50 - 2 * kit.SPRUE_BAR - 10,
                      74 - 2 * kit.SPRUE_BAR - kit.SPRUE_TAB - 6)
    pen.decal(jar.x, jar.y, jar.w, jar.h, th.space, th.ink_deep)
    pen.decal(jar.x + jar.w // 2 - 3, jar.bottom - 20, 6, 16, th.hull, False)
    pen.decal(jar.x + jar.w // 2 - 2, jar.bottom - 26, 4, 6, th.flame_mid, False)
    return compose(fake_sky(size, "low"), ui)


def kit_sheet(size: tuple[int, int]) -> pygame.Surface:
    """Every piece on one instruction sheet (a page 640 x 480 logical, at the window's K)."""
    th = theme.ACTIVE
    k = kit.k_for(size)
    page = pygame.Surface((640 * k, 480 * k), pygame.SRCALPHA)
    page.fill(th.space)
    pen = kit.Pen(page, k)
    pen.sheet(4, 4, 632, 472)
    ink, soft = th.ink, th.ink_soft
    x, y = 20, 18
    title = pen.stencil(x, y, "SPRUE AND DECALS", stencil.LARGE, ink)
    pen.text(title.right + 10, y + 14, f"kit sheet at K = {k}", soft)
    y += 36
    for h in stencil.HEIGHTS:                                   # the stencil set at each height
        pen.text(x, y + (h - kit.CAP) // 2, f"{h}", soft)
        for row in ("0123456789 :.-%+/", "ABCDEFGHIJKLM", "NOPQRSTUVWXYZ"):
            pen.stencil(x + 24, y, row, h, ink)
            y += h + 5
        y += 4
    pen.text(x, y, "Jersey 10, one size: capitals 10 px, lower case 8.", ink)
    pen.text(x, y + 14, "Soft ink for second things. 0123456789 m/s", soft)
    y += 34
    for i, (fg, bg, need) in enumerate(theme.CONTRAST_PAIRS):  # the palette, with contrast
        cx, cy = x + (i % 2) * 190, y + (i // 2) * 22
        f, b = getattr(th, fg), getattr(th, bg)
        pen.decal(cx, cy, 22, 18, b, th.ink if bg not in ("ink", "space") else th.decal_edge)
        pen.text(cx + 6, cy + 4, "Aa", f)
        pen.text(cx + 27, cy + 4, f"{fg} on {bg}", soft)
        pen.text(cx + 158, cy + 4, f"{theme.contrast(f, b):.2f}", ink)
    x, y = 404, 54                                              # right column: marks, lines, clocks, frames
    for i in (1, 2, 3):
        pen.callout(x + (i - 1) * 20, y, i, None, "", color=ink)
    pen.callout(x + 64, y, 4, None, "step", color=ink)
    y += 21
    kx = x
    for key in ("Space", "W", "Esc", "Enter", "1"):
        kx = pen.keycap(kx, y, key, ink).right + 4
    y += 24
    pen.tick(x, y, False)
    pen.tick(x + 13, y, True)
    for i, d in enumerate(("up", "down", "left", "right")):
        pen.notch(x + 34 + i * 10, y + 4, d)
    pen.line(x + 84, y + 4, x + 140, y + 4, ink)
    pen.line(x + 150, y + 4, x + 226, y + 4, ink, dashed=True)
    pen.text(x + 84, y + 12, "now", soft)
    pen.text(x + 150, y + 12, "predicted", soft)
    y += 30
    cx, cy = x + 30, y + 30                                     # arrowheads in 16 directions
    for i in range(16):
        a = i * math.tau / 16
        pen.arrow(int(round(cx + math.cos(a) * 10)), int(round(cy + math.sin(a) * 10)),
                  int(round(cx + math.cos(a) * 28)), int(round(cy + math.sin(a) * 28)), ink)
    pen.roundel(x + 68, y + 2)
    pen.roundel(x + 68 + kit.ROUNDEL_D + 4, y + 2, th.hot)
    pen.tape(x + 112, y + 6, 112, 8)
    pen.hazard_bar(x + 68, y + 24, 76, 10, 1.0)
    pen.hazard_bar(x + 150, y + 24, 76, 10, 0.3)
    pen.hazard_bar(x + 68, y + 38, 76, 10, 0.55, th.hot)
    pen.hazard_bar(x + 150, y + 38, 76, 10, 0.0)
    y += 66
    pen.clock(x, y, "DAWN IN", "05:00")
    pen.clock(x + 100, y, "STORM IN", "00:58", "warning")
    y += 52
    pen.clock(x, y, "DAWN IN", "00:09", "danger")
    pen.clock(x + 100, y, "T+", "01:24", note="PAR 01:30")
    y += 54
    pen.sprue(x, y, 64, 46, number="7", gates="lrtb")
    d = pen.decal(x + 76, y, 150, 46)
    pen.readout(d.x + 6, d.y + 7, "21", "FROM PAD", "0042", "m")
    pen.cross(d.x, d.y)
    pen.cross(d.right - 1, d.y)
    return page


def kit_lid(size: tuple[int, int]) -> pygame.Surface:
    th = theme.ACTIVE
    ui = pygame.Surface(size, pygame.SRCALPHA)
    pen = kit.Pen(ui)
    L = pen.lid("1:72")
    side = L["side"]
    x, y = side.x + 10, side.y + kit.LID_TAPE + 12
    pen.stencil(x, y, "FAR", stencil.LARGE, th.ink)
    pen.stencil(x, y + 28, "LANTERN", stencil.LARGE, th.ink)
    pen.text(x, y + 60, "a model rocket kit", th.ink_soft)
    y += 90
    for i, (key, label) in enumerate((("1", "Free flight"), ("2", "Story"))):
        pen.keycap(x, y + i * 26, key)
        pen.text(x + kit.KEY_H + 6, y + i * 26 + 3, label, th.ink)
    pen.callout(x, y + 62, 1, None, "Frost Morning", color=th.ink)
    pen.callout(x, y + 82, 2, None, "Red Dust", color=th.ink)
    w = L["window"]
    stand_in_rocket(pen, w.centerx, w.bottom - int(pen.h * 0.17) + 6)
    return compose(fake_sky(size, "low", seed=9), ui)


# ---------------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------------
FLIGHT_HINTS = [("W / S", "Throttle"), ("A / D", "Steer"), ("Space", "Stage"), ("T", "Hold heading"),
                (", / .", "Slow or speed up time"), ("M", "Map"), ("H", "Hide these")]


def hud_states() -> dict[str, tuple[HudState, list[tuple[str, str, float]], str, bool]]:
    """name -> (state, toasts, planet backdrop, calm flame)."""
    pad = HudState(
        body_name="Hearth", situation="landed", in_atmosphere=True, mission_time=None,
        altitude=0.0, speed=0.0, vertical_speed=0.0, horizontal_speed=0.0,
        fuel_frac=1.0, throttle=0.0, twr=1.62, delta_v=412.0, sas_mode="hold",
        heading=0.0, prograde=None, hints=FLIGHT_HINTS, show_hints=True,
        title_text="Far Lantern", title_sub="carry the light", title_alpha=1.0,
    )
    orbit = HudState(
        body_name="Hearth", situation="orbiting", in_atmosphere=False, mission_time=154.0,
        altitude=412.6, speed=86.3, vertical_speed=1.4, horizontal_speed=86.29,
        apoapsis_alt=455.0, periapsis_alt=391.0, time_to_ap=41.0, time_to_pe=97.0,
        warp_label="10x", fuel_frac=0.27, throttle=0.0, twr=3.1, delta_v=118.0,
        sas_mode="prograde", heading=math.radians(86), prograde=math.radians(89),
        hints=FLIGHT_HINTS[:3], show_hints=True,
    )
    landing = HudState(
        body_name="Cinder", situation="flying", in_atmosphere=False, mission_time=1284.0,
        altitude=74.0, speed=12.9, vertical_speed=-12.4, horizontal_speed=3.4,
        apoapsis_alt=None, periapsis_alt=None,
        warp_label="1x", fuel_frac=0.13, throttle=0.42, twr=2.4, delta_v=46.0,
        sas_mode="retrograde", heading=math.radians(-14), prograde=math.radians(165),
        brake_decel=5.2, hints=[], show_hints=False,
    )
    return {
        "hud_pad": (pad, [("Welcome back. The flame is lit.", "info", 4.0)], "pad", False),
        "hud_orbit": (orbit, [("First orbit of Hearth", "discovery", 4.0)], "low", True),
        "hud_landing": (landing, [("Fuel is getting low", "warn", 4.0), ("Slow down a little", "danger", 4.0)], "low", False),
    }


def render_hud(size: tuple[int, int], name: str) -> pygame.Surface:
    state, toasts, planet, calm = hud_states()[name]
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.draw(ui, state)                 # first draw snaps the eased numbers
    for text, kind, seconds in toasts:
        hud.toast(text, kind, seconds)
    for _ in range(60):                 # one second: toasts settle, fades finish
        hud.update(1 / 60)
        ui.fill((0, 0, 0, 0))
        hud.draw(ui, state)
    return compose(fake_sky(size, planet), ui)


def bench_hud(size: tuple[int, int], frames: int = 3000) -> float:
    """Average milliseconds for Hud.update + Hud.draw with every element live."""
    state = hud_states()["hud_landing"][0]
    state.hints = FLIGHT_HINTS
    state.show_hints = True
    state.apoapsis_alt, state.periapsis_alt, state.time_to_ap, state.time_to_pe = 455.0, 391.0, 41.0, 97.0
    hud = Hud(size)
    ui = pygame.Surface(size, pygame.SRCALPHA)
    hud.toast("Fuel is getting low", "warn", 1e9)
    hud.toast("First orbit of Hearth", "discovery", 1e9)
    for i in range(300):                # warm every cache, including all ring rotations
        state.heading = i * math.tau / 240
        hud.update(1 / 60)
        hud.draw(ui, state)
    t_draw = 0.0
    for i in range(frames):
        state.altitude = 74.0 + 300.0 * abs(math.sin(i * 0.01))
        state.speed = 12.9 + i * 0.013
        state.vertical_speed = -12.4 + math.sin(i * 0.05)
        state.heading = i * 0.01
        state.prograde = 2.9 + i * 0.002
        state.throttle = 0.5 + 0.5 * math.sin(i * 0.02)
        state.fuel_frac = max(0.0, 1.0 - i / frames)
        state.mission_time = 1284.0 + i / 60
        ui.fill((0, 0, 0, 0))           # the scene's clear; not counted
        t0 = time.perf_counter()
        hud.update(1 / 60)
        hud.draw(ui, state)
        t_draw += time.perf_counter() - t0
    return t_draw / frames * 1000.0


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------
# A stand-in for game/sim/parts.py (the tool must not depend on the sim).
PARTS = [
    PartInfo("pod", "Lantern Pod", "command", "Where the pilot rides. Has a small gyro for turning.", 2, 2,
             ["Mass 300 kg", "Turning 9 kN m"]),
    PartInfo("nose", "Nose Cone", "aero", "Pointy. Cuts drag for everything below it.", 2, 2, ["Mass 40 kg", "Drag x0.35"]),
    PartInfo("tank_s", "Short Tank", "tank", "A little fuel.", 2, 2, ["Mass 80 kg", "Fuel 720 kg"]),
    PartInfo("tank_l", "Tall Tank", "tank", "A lot of fuel.", 2, 4, ["Mass 150 kg", "Fuel 1,450 kg"]),
    PartInfo("engine", "Bell Engine", "engine", "The main engine. Needs open space below it.", 2, 2,
             ["Mass 220 kg", "Thrust 40 kN", "Exhaust 300 m/s"]),
    PartInfo("engine_s", "Wick Engine", "engine", "Small, efficient, gentle. Good for landers.", 2, 1,
             ["Mass 90 kg", "Thrust 12 kN", "Exhaust 330 m/s"]),
    PartInfo("booster", "Kindling Booster", "engine", "Burns flat out once lit, then drops away on its own.", 1, 4,
             ["Mass 90 kg", "Fuel 520 kg", "Thrust 20 kN"]),
    PartInfo("decoupler", "Ring Decoupler", "structure", "Press Space to let go of everything below it.", 2, 1, ["Mass 30 kg"]),
    PartInfo("girder", "Girder", "structure", "Just structure.", 2, 1, ["Mass 25 kg"]),
    PartInfo("fin", "Fin", "aero", "Put these low down to keep the pointy end forward.", 1, 2, ["Mass 15 kg", "Area 1.6 m2"]),
    PartInfo("leg", "Landing Leg", "utility", "Lets you touch down without breaking things.", 1, 2,
             ["Mass 25 kg", "Survives 12 m/s"]),
]
PART_BY_ID = {p.id: p for p in PARTS}
PART_COLORS = {"command": "hull", "tank": "hull_alt", "engine": "metal", "structure": "metal", "aero": "trim", "utility": "trim_alt"}

# A half-built rocket: (part_id, gx, gy).
HALF_BUILT = [("engine", 4, 0), ("tank_l", 4, 2), ("tank_s", 4, 6), ("fin", 3, 0), ("fin", 6, 0)]


def placeholder_icon(part_id: str, size: int) -> pygame.Surface:
    """Stand-in for game.art.part_icon: a rounded block in the part's proportions."""
    th = theme.ACTIVE
    p = PART_BY_ID[part_id]
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    k = size * 0.86 / max(p.width, p.height, 2)
    w, h = max(3, int(p.width * k)), max(3, int(p.height * k))
    rect = pygame.Rect((size - w) // 2, (size - h) // 2, w, h)
    col = getattr(th, PART_COLORS.get(p.category, "hull"))
    pygame.draw.rect(surf, col, rect, border_radius=max(2, size // 9))
    pygame.draw.rect(surf, tuple(int(c * 0.72) for c in col), rect.inflate(-w // 2, 0).move(w // 4, 0), border_radius=max(2, size // 9))
    pygame.draw.rect(surf, (255, 255, 255, 70), rect, width=1, border_radius=max(2, size // 9))
    return surf


def draw_fake_rocket(dest: pygame.Surface, ui: BuilderUI, placed: list[tuple[str, int, int]]) -> None:
    """Stand-in for the GPU-drawn rocket that sits under the grid."""
    th = theme.ACTIVE
    for part_id, gx, gy in placed:
        p = PART_BY_ID[part_id]
        x0, y1 = ui.grid_to_screen(gx, gy)
        x1, y0 = ui.grid_to_screen(gx + p.width, gy + p.height)
        rect = pygame.Rect(int(x0) + 1, int(y0) + 1, int(x1 - x0) - 2, int(y1 - y0) - 2)
        col = getattr(th, PART_COLORS.get(p.category, "hull"))
        pygame.draw.rect(dest, col, rect, border_radius=6)
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(shade, (0, 0, 20, 70), (rect.w * 0.6, 0, rect.w * 0.4, rect.h), border_radius=6)
        dest.blit(shade, rect.topleft)


READY = [("engine", 4, 0), ("tank_l", 4, 2), ("tank_s", 4, 6), ("pod", 4, 8), ("nose", 4, 10),
         ("fin", 3, 0), ("fin", 6, 0), ("leg", 3, 2), ("leg", 6, 2)]


def render_builder(size: tuple[int, int], mode: str) -> pygame.Surface:
    """mode: "half" (half-built, footprint about to drop), "blocked" (invalid
    spot, tooltip open) or "ready" (finished rocket, LAUNCH lit and hovered)."""
    ui = BuilderUI(size, placeholder_icon)
    ui.set_parts(PARTS)
    surface = pygame.Surface(size, pygame.SRCALPHA)

    def move(pos) -> None:
        ui.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(int(pos[0]), int(pos[1])), rel=(0, 0), buttons=(0, 0, 0)))

    if mode == "blocked":
        placed = HALF_BUILT[1:3]
        state = BuilderState(
            design_name="Mild Peril III", selected_part="tank_l", hover=(4, 4), hover_ok=False,
            hover_note="Something is already there", wet_mass=2400.0, twr=0.0, delta_v=0.0, height_m=6.0,
            stage_count=1, warnings=["No engine yet.", "No pod: nobody to carry the flame."],
            com=(5.0, 4.9), cop=None, thrust=None, launch_ok=False,
            launch_reason="Needs an engine and a pod before it can fly.", symmetry=False,
            designs=["Starter", "Explorer"],
        )
        row = ui.part_rect("engine")       # rest the pointer on a palette row: tooltip
        move(row.center)
    elif mode == "ready":
        placed = READY
        state = BuilderState(
            design_name="Second Opinion", selected_part=None, hover=None,
            wet_mass=3610.0, twr=1.13, delta_v=352.0, height_m=12.0, stage_count=1,
            warnings=["A little heavy: it will climb slowly at first."],
            com=(5.0, 5.3), cop=(5.0, 2.9), thrust=(5.0, 0.0), launch_ok=True, symmetry=True,
            designs=["Starter", "Explorer"],
        )
        move(ui._btn_launch.rect.center)   # noqa: SLF001 - sheet only: show the hover state
    else:
        placed = HALF_BUILT
        state = BuilderState(
            design_name="Patient Kettle", selected_part="pod", hover=(4, 8), hover_ok=True,
            wet_mass=3185.0, twr=1.28, delta_v=388.0, height_m=8.0, stage_count=1,
            warnings=["No pod yet: add one on top."],
            com=(5.0, 4.4), cop=(5.0, 2.6), thrust=(5.0, 0.0), launch_ok=False,
            launch_reason="Add a Lantern Pod on top.", symmetry=True, designs=["Starter", "Explorer"],
        )
        move(ui.grid_to_screen(5.0, 9.0))
    for _ in range(30):
        ui.update(1 / 60)
    ui.draw(surface, state)
    sky = fake_sky(size, "none", seed=11)
    draw_fake_rocket(sky, ui, placed)
    return compose(sky, surface)


# ---------------------------------------------------------------------------
# Report card
# ---------------------------------------------------------------------------
REPORT_CRASH = {
    "name": "Patient Kettle",
    "epithet": "the Briefly Airborne",
    "flight_no": 7,
    "world": "Hearth",
    "outcome": "crashed",
    "stats": [("Time aloft", "0:42"), ("Highest point", "1,284 m"), ("Top speed", "212 m/s"),
              ("Arrived at", "38 m/s"), ("Fuel left", "61 %")],
    "cause": "The ground arrived before the engine was asked to help.",
    "recommendation": "A little throttle on the way down goes a long way.",
    "firsts": ["First time above the clouds", "New height record"],
    "stamp": "UNPLANNED",
    "stamp_kind": "bad",
}
REPORT_GOOD = {
    "name": "Second Opinion",
    "epithet": "the Reliable",
    "flight_no": 12,
    "world": "Cinder",
    "outcome": "landed",
    "stats": [("Time aloft", "21:24"), ("Highest point", "48.2 km"), ("Top speed", "431 m/s"),
              ("Touchdown", "2.1 m/s"), ("Fuel left", "9 %")],
    "cause": "Careful hands and a patient flame.",
    "recommendation": "Cinder is awake now. Somewhere else is still dark.",
    "firsts": ["First landing on Cinder", "First world woken", "Furthest from home"],
    "stamp": "TEXTBOOK",
    "stamp_kind": "good",
}


def render_report(size: tuple[int, int], report: dict, t: float) -> pygame.Surface:
    card = ReportCard()
    surface = pygame.Surface(size, pygame.SRCALPHA)
    card.draw(surface, report, t)
    return compose(fake_sky(size, "low", seed=5), surface)


# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None)
    ap.add_argument("--size", action="append", default=None,
                    help="WxH, may be repeated (default 1600x900, 1280x720, 1024x576, 1920x1080)")
    ap.add_argument("--bench", action="store_true", help="measure the HUD cost per frame")
    ap.add_argument("--only", choices=("kit", "hud", "builder", "report"), default=None)
    args = ap.parse_args()

    out = Path(args.out or os.environ.get("FAR_LANTERN_UI_OUT")
               or Path(tempfile.gettempdir()) / "far_lantern" / "build" / "ui")
    out.mkdir(parents=True, exist_ok=True)
    sizes = [tuple(int(v) for v in s.lower().split("x"))
             for s in (args.size or ["1600x900", "1280x720", "1024x576", "1920x1080"])]

    pygame.init()
    pygame.display.set_mode((1, 1), pygame.HIDDEN)

    for size in sizes:
        kit.set_window(size)
        suffix = "" if size == (1600, 900) else f"_{size[0]}x{size[1]}"
        shots: dict[str, pygame.Surface] = {}
        if args.only in (None, "kit"):
            shots["kit_hud"] = kit_hud(size)
            shots["kit_sheet"] = kit_sheet(size)
            shots["kit_lid"] = kit_lid(size)
        if args.only in (None, "hud"):
            for name in hud_states():
                shots[name] = render_hud(size, name)
        if args.only in (None, "builder"):
            shots["builder"] = render_builder(size, "half")
            shots["builder_blocked"] = render_builder(size, "blocked")
            shots["builder_ready"] = render_builder(size, "ready")
        if args.only in (None, "report"):
            shots["report_t0.3"] = render_report(size, REPORT_CRASH, 0.3)
            shots["report_t3"] = render_report(size, REPORT_CRASH, 3.0)
            shots["report_good"] = render_report(size, REPORT_GOOD, 3.0)
        for name, surf in shots.items():
            path = out / f"{name}{suffix}.png"
            pygame.image.save(opaque(surf), str(path))
            print("saved", path)
        if args.bench:
            ms = bench_hud(size)
            print(f"HUD update+draw at {size[0]}x{size[1]}: {ms:.3f} ms per frame (budget 1.5 ms)")
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
