"""Contact sheets for the procedural part art (game/art). Run it, then LOOK at the PNGs.

    .venv/bin/python tools/parts_sheet.py [--out DIR] [--ppm 32 64]

Writes, for each ppm:
    parts_ppm<N>.png      every part: albedo on dark, albedo on mid-grey, normal map, emissive map, lit preview
    rockets_ppm<N>.png    reference rockets: albedo, normal, emissive, lit from the left, lit from the right
    pad_ppm<N>.png        the launch pad: maps, lit, and a lit scene with a rocket standing on it
and once:
    parts_ppm32_x3.png    the 32 ppm sheet magnified 3x (nearest neighbour) for pixel peeping
    icons.png             part_icon() at several sizes on a UI-panel-coloured strip

It also runs a few sanity checks on the frozen art contract (sizes, alpha,
unit normals, mirrored flips) and exits non-zero if one fails.

No window is opened and no GL context is needed. Output goes to --out, else to
$FAR_LANTERN_ART_OUT, else to <system temp dir>/far_lantern/build/art.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pygame

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from game import art, theme  # noqa: E402
from game.art.preview import layers_from_sprites  # noqa: E402
from game.art.spriteset import Layers, surface_to_array  # noqa: E402
from game.sim import parts as catalog  # noqa: E402
from game.sim.missions import mission_designs  # noqa: E402

# --- reference rockets: (part_id, gx, gy, flip). gy = 0 is the tail, +gy is toward the nose. -----
SIMPLE = [
    ("engine", 0, 0, False),
    ("tank_l", 0, 2, False),
    ("pod", 0, 6, False),
    ("fin", 2, 0, False),
    ("fin", -1, 0, True),
]
TWO_STAGE = [
    ("engine", 0, 0, False),
    ("tank_l", 0, 2, False),
    ("decoupler", 0, 6, False),
    ("engine_s", 0, 7, False),
    ("tank_s", 0, 8, False),
    ("pod", 0, 10, False),
    ("leg", 2, 7, False),
    ("leg", -1, 7, True),
    ("booster", 2, 1, False),
    ("booster", -1, 1, True),
    ("fin", 3, 1, False),
    ("fin", -2, 1, True),
]
# Not asked for, but it puts the remaining parts (nose, girder) into a composed rocket too.
SOUNDING = [
    ("engine", 0, 0, False),
    ("tank_s", 0, 2, False),
    ("girder", 0, 4, False),
    ("tank_s", 0, 5, False),
    ("nose", 0, 7, False),
    ("fin", 2, 2, False),
    ("fin", -1, 2, True),
]
# The mission rockets (game/sim/missions.py): every part added for the stories, composed as flown.
MISSIONS = [(mid, d.as_tuples()) for mid, d in mission_designs().items()]
ROCKETS = [("simple", SIMPLE), ("two-stage", TWO_STAGE), ("sounding", SOUNDING)] + MISSIONS

LIGHT_LEFT = (-0.55, 0.52, 0.65)
LIGHT_RIGHT = (0.55, 0.52, 0.65)
MID_GREY = (128, 128, 128)
NORMAL_BG = (40, 40, 48)
PAD = 10


def default_out_dir() -> Path:
    env = os.environ.get("FAR_LANTERN_ART_OUT")
    return Path(env) if env else Path(tempfile.gettempdir()) / "far_lantern" / "build" / "art"


def load_font(size: int) -> pygame.font.Font:
    """First available font from the theme's UI chain, else pygame's default."""
    pygame.font.init()
    for name in theme.ACTIVE.fonts_ui:
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def on_bg(surface: pygame.Surface, bg: tuple[int, int, int], margin: int = 6) -> pygame.Surface:
    """The surface alpha-blended over a flat background, with a margin."""
    w, h = surface.get_size()
    out = pygame.Surface((w + 2 * margin, h + 2 * margin))
    out.fill(bg)
    out.blit(surface, (margin, margin))
    return out


def opaque(surface: pygame.Surface, bg: tuple[int, int, int], margin: int = 6) -> pygame.Surface:
    """RGB of the surface where it has alpha, the background elsewhere (shows a map's raw values)."""
    a = surface_to_array(surface)
    mask = (a[..., 3:4] > 0.5 / 255.0).astype(np.float32)
    rgb = a[..., :3] * mask + np.float32(bg) / 255.0 * (1.0 - mask)
    flat = pygame.image.frombytes((np.rint(rgb * 255)).astype(np.uint8).tobytes(), surface.get_size(), "RGB")
    return on_bg(flat, bg, margin)


def sheet(rows: list[tuple[str, list[pygame.Surface]]], headers: list[str], title: str) -> pygame.Surface:
    """Lay out labelled rows of images in aligned columns."""
    font, small = load_font(18), load_font(14)
    text, dim = theme.ACTIVE.ui_text, theme.ACTIVE.ui_text_dim
    label_w = max([small.size(label)[0] for label, _ in rows] + [60]) + PAD
    ncols = max(len(cells) for _, cells in rows)
    col_w = [max([cells[i].get_width() for _, cells in rows if i < len(cells)] + [small.size(headers[i])[0] if i < len(headers) else 0])
             for i in range(ncols)]
    row_h = [max(cell.get_height() for cell in cells) for _, cells in rows]
    top = PAD + font.get_height() + PAD + small.get_height() + 6
    width = PAD + label_w + sum(col_w) + PAD * ncols + PAD
    height = top + sum(row_h) + PAD * len(rows) + PAD
    out = pygame.Surface((width, height))
    out.fill((22, 24, 40))
    out.blit(font.render(title, True, text), (PAD, PAD))
    x = PAD + label_w
    for i in range(ncols):
        if i < len(headers):
            out.blit(small.render(headers[i], True, dim), (x, PAD + font.get_height() + PAD))
        x += col_w[i] + PAD
    y = top
    for (label, cells), h in zip(rows, row_h):
        out.blit(small.render(label, True, text), (PAD, y + (h - small.get_height()) // 2))
        x = PAD + label_w
        for i, cell in enumerate(cells):
            out.blit(cell, (x, y + (h - cell.get_height()) // 2))
            x += col_w[i] + PAD
        y += h + PAD
    return out


def five_views(sprites: art.SpriteSet, right_too: bool = False) -> list[pygame.Surface]:
    """Albedo on dark, albedo on grey, normal, emissive, lit (and optionally lit from the right)."""
    space = theme.ACTIVE.space
    views = [
        on_bg(sprites.albedo, space),
        on_bg(sprites.albedo, MID_GREY),
        opaque(sprites.normal, NORMAL_BG),
        opaque(sprites.emissive, (0, 0, 0)),
        on_bg(art.lit_preview(sprites, LIGHT_LEFT), space),
    ]
    if right_too:
        views.append(on_bg(art.lit_preview(sprites, LIGHT_RIGHT), space))
    return views


def parts_sheet(ppm: int) -> pygame.Surface:
    rows = []
    for pid in catalog.PALETTE_ORDER:
        part = catalog.CATALOG[pid]
        rows.append((f"{pid}  {part.width}x{part.height}", five_views(art.render_part(pid, ppm))))
    # one flipped side part, to show the mirror (and its normal map) is right
    rows.append(("fin (flip)", five_views(art.render_part("fin", ppm, flip=True))))
    return sheet(rows, ["albedo / space", "albedo / grey", "normal", "emissive", "lit, light upper-left"],
                 f"Far Lantern parts at {ppm} px per cell")


def rockets_sheet(ppm: int) -> pygame.Surface:
    space = theme.ACTIVE.space
    rows = []
    for name, design in ROCKETS:
        sprites, bounds = art.render_design(design, ppm)
        cells = [
            on_bg(sprites.albedo, space),
            opaque(sprites.normal, NORMAL_BG),
            opaque(sprites.emissive, (0, 0, 0)),
            on_bg(art.lit_preview(sprites, LIGHT_LEFT), space),
            on_bg(art.lit_preview(sprites, LIGHT_RIGHT), space),
        ]
        rows.append((f"{name}  {bounds}", cells))
    canopy = art.render_canopy(ppm)
    rows.append((f"open canopy  {canopy.size}", [
        on_bg(canopy.albedo, space), opaque(canopy.normal, NORMAL_BG), opaque(canopy.emissive, (0, 0, 0)),
        on_bg(art.lit_preview(canopy, LIGHT_LEFT), space), on_bg(art.lit_preview(canopy, LIGHT_RIGHT), space)]))
    return sheet(rows, ["albedo", "normal", "emissive", "lit from the left", "lit from the right"],
                 f"Reference rockets at {ppm} px per cell (render_design)")


def pad_scene(ppm: int) -> art.SpriteSet:
    """The pad with the simple rocket standing on it, composed for a lit preview."""
    pad = layers_from_sprites(art.render_pad(ppm))
    rocket_sprites, (min_gx, min_gy, max_gx, max_gy) = art.render_design(SIMPLE, ppm)
    rocket = layers_from_sprites(rocket_sprites)
    cells_w, cells_h = art.PAD_SIZE_CELLS[0], max(art.PAD_SIZE_CELLS[1], max_gy - min_gy) + 1
    scene = Layers.blank(cells_w * ppm, cells_h * ppm)
    scene.over(pad, 0, cells_h * ppm - pad.size[1])
    axis = 1.0 - min_gx                       # the stack's centre line, in cells from the rocket image's left edge
    scene.over(rocket, int((cells_w / 2 - axis) * ppm), cells_h * ppm - rocket.size[1])
    scene.renormalise()
    return scene.to_sprites()


def pad_sheet(ppm: int) -> pygame.Surface:
    space = theme.ACTIVE.space
    pad = art.render_pad(ppm)
    scene = pad_scene(ppm)
    rows = [
        ("maps", [on_bg(pad.albedo, space), opaque(pad.normal, NORMAL_BG), opaque(pad.emissive, (0, 0, 0))]),
        ("lit", [on_bg(art.lit_preview(pad, LIGHT_LEFT), space), on_bg(art.lit_preview(pad, LIGHT_RIGHT), space),
                 on_bg(art.lit_preview(scene, LIGHT_LEFT), space)]),
    ]
    return sheet(rows, ["albedo  |  lit from the left", "normal  |  lit from the right", "emissive  |  with a rocket"],
                 f"Launch pad at {ppm} px per cell (render_pad)")


def icons_sheet() -> pygame.Surface:
    panel = theme.ACTIVE.ui_panel[:3]
    rows = []
    for size in (40, 56, 72, 96):
        cells = [on_bg(art.part_icon(pid, size), panel, 4) for pid in catalog.PALETTE_ORDER]
        rows.append((f"{size} px", cells))
    return sheet(rows, list(catalog.PALETTE_ORDER), "Builder palette icons (part_icon)")


def magnified(surface: pygame.Surface, k: int) -> pygame.Surface:
    return pygame.transform.scale(surface, (surface.get_width() * k, surface.get_height() * k))


def run_checks(ppms: list[int]) -> list[str]:
    """Check the frozen art contract. Returns a list of failure messages (empty = all good)."""
    fails: list[str] = []
    for ppm in ppms:
        for pid, part in catalog.CATALOG.items():
            s = art.render_part(pid, ppm)
            want = (part.width * ppm, part.height * ppm)
            for name in ("albedo", "normal", "emissive"):
                surf = getattr(s, name)
                if surf.get_size() != want:
                    fails.append(f"{pid}@{ppm}: {name} is {surf.get_size()}, expected {want}")
                if not surf.get_flags() & pygame.SRCALPHA:
                    fails.append(f"{pid}@{ppm}: {name} has no per-pixel alpha")
            albedo, normal = surface_to_array(s.albedo), surface_to_array(s.normal)
            if albedo[..., 3].max() < 0.99:
                fails.append(f"{pid}@{ppm}: albedo is never opaque")
            n = normal[..., :3] * 2.0 - 1.0
            length = np.linalg.norm(n, axis=-1)[albedo[..., 3] > 0.5]
            if length.size and (abs(length - 1.0) > 0.03).any():
                fails.append(f"{pid}@{ppm}: normals are not unit length (min {length.min():.3f}, max {length.max():.3f})")
            if (n[..., 2][albedo[..., 3] > 0.5] <= 0.0).any():
                fails.append(f"{pid}@{ppm}: a normal faces away from the viewer")
            f = art.render_part(pid, ppm, flip=True)
            fn = surface_to_array(f.normal)[:, ::-1, :3] * 2.0 - 1.0
            if np.abs(fn[..., 0] + n[..., 0]).max() > 0.02 or np.abs(fn[..., 1:] - n[..., 1:]).max() > 0.02:
                fails.append(f"{pid}@{ppm}: flipped normal map is not a proper mirror")
            if np.abs(surface_to_array(f.albedo)[:, ::-1] - albedo).max() > 1.5 / 255.0:
                fails.append(f"{pid}@{ppm}: flipped albedo is not a mirror")
        pad = art.render_pad(ppm)
        want = (art.PAD_SIZE_CELLS[0] * ppm, art.PAD_SIZE_CELLS[1] * ppm)
        if pad.size != want:
            fails.append(f"pad@{ppm}: size {pad.size}, expected {want}")
        if surface_to_array(pad.emissive)[..., :3].max() < 0.5:
            fails.append(f"pad@{ppm}: the lamp does not glow")
        for name, design in ROCKETS:
            sprites, (x0, y0, x1, y1) = art.render_design(design, ppm)
            if sprites.size != ((x1 - x0) * ppm, (y1 - y0) * ppm):
                fails.append(f"{name}@{ppm}: sprite size {sprites.size} does not match bounds {(x0, y0, x1, y1)}")
    # glow lives where it should
    lit = {pid: float(surface_to_array(art.render_part(pid, 32).emissive)[..., :3].max()) for pid in catalog.CATALOG}
    for pid in ("pod", "engine", "engine_s", "booster"):
        if lit[pid] < 0.3:
            fails.append(f"{pid}: expected an emissive glow, max is {lit[pid]:.2f}")
    for pid in ("tank_s", "tank_l", "nose", "decoupler", "girder", "fin", "leg", "parachute", "canister", "escape_tower"):
        if lit[pid] > 0.01:
            fails.append(f"{pid}: emissive should be black, max is {lit[pid]:.2f}")
    for size in (32, 64, 96):
        for pid in catalog.CATALOG:
            if art.part_icon(pid, size).get_size() != (size, size):
                fails.append(f"icon {pid}@{size}: wrong size")
    for ppm in ppms:
        canopy = art.render_canopy(ppm)
        want = (int(art.CANOPY_CELLS[0] * ppm), int(art.CANOPY_CELLS[1] * ppm))
        if canopy.size != want:
            fails.append(f"canopy@{ppm}: size {canopy.size}, expected {want}")
        if surface_to_array(canopy.albedo)[..., 3].max() < 0.99:
            fails.append(f"canopy@{ppm}: never opaque")
    empty, bounds = art.render_design([], 32)
    if bounds != (0, 0, 0, 0) or empty.size != (1, 1):
        fails.append("empty design should give a 1x1 sprite and zero bounds")
    return fails


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=None, help="output directory")
    parser.add_argument("--ppm", type=int, nargs="+", default=[32, 64], help="resolutions to render")
    parser.add_argument("--no-checks", action="store_true", help="skip the contract checks")
    args = parser.parse_args()
    out = args.out or default_out_dir()
    out.mkdir(parents=True, exist_ok=True)

    written = []

    def save(surface: pygame.Surface, name: str) -> None:
        path = out / name
        pygame.image.save(surface, str(path))
        written.append(path)

    for ppm in args.ppm:
        parts = parts_sheet(ppm)
        save(parts, f"parts_ppm{ppm}.png")
        if ppm == 32:
            save(magnified(parts, 3), "parts_ppm32_x3.png")
        save(rockets_sheet(ppm), f"rockets_ppm{ppm}.png")
        save(pad_sheet(ppm), f"pad_ppm{ppm}.png")
    save(icons_sheet(), "icons.png")
    for path in written:
        print("wrote", path)

    if args.no_checks:
        return 0
    fails = run_checks(args.ppm)
    for line in fails:
        print("CHECK FAILED:", line)
    print(f"contract checks: {'all passed' if not fails else str(len(fails)) + ' failed'}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
