"""What the flight view puts on screen, headless: marker labels, the map's smallest worlds, a woken moon.

No window and no renderer: labels are drawn onto a recorder that only notes
where each one went, and the map check reads the camera's numbers.
"""
from __future__ import annotations

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")    # never a window from a test
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from game import config  # noqa: E402
from game.render import Camera  # noqa: E402
from game.scenes import tuning as scene_tuning  # noqa: E402
from game.scenes.flight_camera import FlightCamera  # noqa: E402
from game.scenes.flight_view import Marker, draw_markers  # noqa: E402

SIZE = (1280, 720)
COLOR = (240, 190, 120)


class _Recorder:
    """Stands in for the UI surface: remembers the rectangle of every blit."""

    def __init__(self) -> None:
        self.rects: list[pygame.Rect] = []

    def blit(self, surf: pygame.Surface, pos) -> None:
        self.rects.append(pygame.Rect(int(pos[0]), int(pos[1]), surf.get_width(), surf.get_height()))


@pytest.fixture(scope="module")
def cam():
    pygame.font.init()
    return Camera(size=SIZE)


def _place(cam, *markers: Marker) -> list[pygame.Rect]:
    ui = _Recorder()
    draw_markers(ui, cam, list(markers))
    return ui.rects


# ------------------------------------------------------------------------- marker labels
def test_label_on_a_left_limb_goes_outward(cam):
    (r,) = _place(cam, Marker(300.0, 360.0, "HIGH 200 m", COLOR, away=(-340.0, 0.0)))
    assert r.right <= 300                          # left of the ring, not printed across the world


def test_label_on_a_right_limb_stays_right(cam):
    (r,) = _place(cam, Marker(980.0, 360.0, "LOW 200 m", COLOR, away=(340.0, 0.0)))
    assert r.left >= 980


def test_label_over_the_top_goes_above(cam):
    (r,) = _place(cam, Marker(640.0, 260.0, "HIGH 69 m", COLOR, away=(0.0, -300.0)))
    assert r.bottom <= 260                         # above the ring, off the path running through it
    assert r.left < 640 < r.right


def test_label_keeps_inside_the_window(cam):
    (r,) = _place(cam, Marker(1270.0, 360.0, "HIGH 13.1 km", COLOR, away=(400.0, 0.0)))
    assert pygame.Rect(0, 0, *SIZE).contains(r)


def test_meet_label_keeps_its_place_and_the_others_step_round_it(cam):
    meet = Marker(625.0, 203.0, "MEET THE MOON", COLOR)                 # away=None: placed first, as given
    high = Marker(615.0, 222.0, "HIGH 13.1 km", COLOR, away=(-20.0, -140.0))
    rects = _place(cam, high, meet)
    meet_rect, high_rect = rects                   # MEET is drawn first whatever the list order
    assert meet_rect.left >= 625                   # to the right of its point, as it always was
    assert not meet_rect.colliderect(high_rect)


# ------------------------------------------------------------------------- the map's smallest worlds
def test_moons_get_their_full_marker_glow_on_the_default_map(make_world):
    """body_pass ramps a world's marker glow in as (1 - r_px / min_px) * 2: full once the true
    disc is under half of BODY_MIN_RADIUS_PX. On the default map every moon of the home world (Earth
    has one, the Moon) must be there, or a background star outshines the first landing target."""
    world = make_world("Starter")
    world.place_in_orbit(world.system.home.id, scene_tuning.PRESET_ORBIT_ALTITUDE)
    fc = FlightCamera(SIZE)
    fc.map_mode = True
    fc.update(0.0, world)
    for moon in world.system.home.children:
        r_px = moon.radius * fc.camera.zoom
        glow = min(1.0, (1.0 - r_px / config.BODY_MIN_RADIUS_PX) * 2.0)
        assert glow == pytest.approx(1.0), (moon.id, r_px)


# ------------------------------------------------------------------------- a woken moon
needs_hook = pytest.mark.skipif(not config.HOOK_AWAKEN, reason="config.HOOK_AWAKEN is off")


@needs_hook
def test_a_woken_moon_lights_its_veins_and_a_sleeping_one_stays_plain():
    from game.content import Discoveries, tuning
    from game.sim import generate_system

    system = generate_system()
    hook = Discoveries(system, enabled=True)
    moons = [b for b in system.bodies if b.parent is not None and not b.parent.is_star]   # the Moon, Io, Europa
    veined = [m for m in moons if m.visual.kind == "moon"]                                # the Moon
    assert veined and len(moons) >= 2
    for m in veined:
        assert m.visual.emissive_strength == 0.0          # dormant: no glow at all
        assert m.visual.emissive_style == 2 and max(m.visual.emissive_color) > 0.0
    first = system.get("moon")
    other = system.get("io")                       # a moon of Jupiter, asleep and plain
    assert first in veined and other in moons and other.visual.emissive_strength == 0.0
    asleep = {m.id: m.visual.emissive_strength for m in moons if m is not first}
    hook.wake(first.id)
    for _ in range(int(tuning.AWAKEN_SECONDS * 60) + 120):
        hook.update(1.0 / 60.0)
    assert first.visual.emissive_strength == pytest.approx(tuning.AWAKEN_EMISSIVE["moon"])
    assert tuning.AWAKEN_EMISSIVE["moon"] > 0.0
    assert other.visual.emissive_strength == 0.0
    assert {m.id: m.visual.emissive_strength for m in moons if m is not first} == asleep   # the others as they were
    assert [m.id for m in moons if hook.is_awake(m.id)] == [first.id]                # and still asleep
    assert all(m.visual.awaken < 0.5 for m in moons if m is not first)              # and still look it

    again = generate_system()                      # a moon remembered awake in progress.json
    Discoveries(again, enabled=True).load(hook.to_dict())
    assert again.get(first.id).visual.emissive_strength == pytest.approx(tuning.AWAKEN_EMISSIVE["moon"])


# ------------------------------------------------------------------------- labels keep clear of the HUD
def test_a_marker_label_steps_out_from_under_the_hud(cam):
    sheet = pygame.Rect(0, 100, 290, 300)                          # the hint sheet, say, at the left edge
    (r,) = [x for x in _place_avoiding(cam, [sheet], Marker(300.0, 360.0, "HIGH 200 m", COLOR, away=(-340.0, 0.0)))]
    assert not r.colliderect(sheet)


def _place_avoiding(cam, avoid, *markers):
    ui = _Recorder()
    draw_markers(ui, cam, list(markers), avoid)
    return ui.rects


def test_marker_labels_land_on_the_pixel_grid(cam):
    from game.ui import kit
    k = kit.k_for(SIZE)
    (r,) = _place(cam, Marker(301.0, 363.0, "LOW 12 m", COLOR, away=(340.0, 0.0)))
    assert r.x % k == 0 and r.y % k == 0


def test_a_world_name_moves_left_of_its_world_when_the_hud_covers_the_right():
    from types import SimpleNamespace
    from game.scenes.flight_labels import draw_body_labels
    body = SimpleNamespace(name="Europa", parent=None, is_star=False, orbit_radius=0.0,
                           visual=SimpleNamespace(awaken=1.0))
    item = SimpleNamespace(body=body, sx=400.0, sy=300.0, radius_px=4.0)
    cam = SimpleNamespace(size=SIZE, zoom=1.0)
    ui = _Recorder()
    draw_body_labels(ui, cam, [item])
    assert ui.rects and ui.rects[0].left > 400
    ui = _Recorder()
    draw_body_labels(ui, cam, [item], [pygame.Rect(390, 250, 300, 100)])
    assert ui.rects and ui.rects[0].right < 400


# ------------------------------------------------------------------------- Red Dust's base
def test_the_base_stands_where_the_pad_would_on_red_dust_only():
    from game.sim import generate_system
    from game.scenes.flight_view import has_base
    assert has_base(generate_system(system="red_dust"))
    assert not has_base(generate_system())


def test_the_base_sprite_is_drawn_round_its_landing_plate():
    from game.scenes import mars_base
    sprites = mars_base.render_base(16)
    w, h = sprites.size
    assert (w, h) == (mars_base.CELLS[0] * 16, mars_base.CELLS[1] * 16)
    mask = pygame.mask.from_surface(sprites.albedo)
    # the plate in the middle is low: nothing stands above it where the lander goes
    cx = w // 2
    tall = [y for y in range(h) for x in range(cx - 8, cx + 8) if mask.get_at((x, y))]
    assert min(tall) > h - 4, "something stands where the lander lands"
    assert mask.count() > w * h * 0.05     # and there is a base round it


# ------------------------------------------------------------------------- the opening call-out
def test_the_opening_call_out_points_at_its_target():
    from game.scenes.flight_labels import draw_opening_callout
    from game.ui import kit
    ui = pygame.Surface(SIZE, pygame.SRCALPHA)
    target = (640.0, 420.0)
    draw_opening_callout(ui, target, "Space", "Light the engine", 0.0)
    k = kit.k_for(SIZE)
    tx, ty = int(target[0]) // k * k, int(target[1]) // k * k
    assert ui.get_at((tx, ty))[3] == 255                       # the arrowhead's tip is on the target
    box = pygame.mask.from_surface(ui).get_bounding_rects()[0]
    assert box.right > target[0] and box.top < target[1]        # the call-out sits up and to the right


# ------------------------------------------------------------------------- what the HUD keeps clear of
def test_marker_labels_report_where_they_are_and_where_they_want_to_be(cam):
    """draw_markers returns the label rects, and also the place a label gave up to the HUD, so a toast
    that keeps clear of them leaves that place free for it on the next frame."""
    m = Marker(640.0, 200.0, "HIGH 451 m", COLOR, away=(0.0, -300.0))
    free = draw_markers(_Recorder(), cam, [m])
    assert len(free) == 1
    covered = [free[0].inflate(4, 4)]                  # a toast sits where the label wanted to go
    rects = draw_markers(_Recorder(), cam, [m], covered)
    assert free[0] in rects                            # still reported, so the toast steps off it


class _Lines:
    """Stands in for the renderer: remembers the origin of every polyline (an orbit ring's centre)."""

    def __init__(self) -> None:
        self.origins: list[tuple[float, float]] = []

    def draw_polyline(self, points, color, width, closed=False, origin=(0.0, 0.0), **_kw) -> None:
        self.origins.append(tuple(origin))


def _rings_seen(system, cam) -> set[str]:
    from game.scenes.flight_view import draw_orbit_rings
    lines = _Lines()
    draw_orbit_rings(lines, cam, system, 0.0)
    seen = set()
    for body in system.bodies:
        if body.parent is not None and body.parent.position_at(0.0) in lines.origins:
            seen.add(body.parent.id)
    return seen


def test_the_map_has_no_straight_line_for_the_home_worlds_own_orbit(system):
    """On the map round the home world its own path round the star is far bigger than the screen: it
    would cross the view as a near-straight line, so it is left out; the moons' rings stay."""
    home = system.home
    cam = Camera(size=SIZE)
    cam.x, cam.y = home.position_at(0.0)
    import math as _m
    diag = _m.hypot(*SIZE)
    cam.zoom = 2.62 * diag / home.orbit_radius           # the default map framing (the home ring at 2.6 diagonals)
    seen = _rings_seen(system, cam)
    assert home.id in seen                               # the moons' rings, concentric to the home world
    assert home.parent.id not in seen                    # no ring centred on the star


def test_a_ring_that_reads_as_a_ring_is_kept(system):
    """Zoomed out to the whole system, the worlds' paths round the star are rings again."""
    home = system.home
    cam = Camera(size=SIZE)
    cam.x, cam.y = home.parent.position_at(0.0)
    import math as _m
    cam.zoom = 0.4 * _m.hypot(*SIZE) / home.orbit_radius
    assert home.parent.id in _rings_seen(system, cam)
