"""Where a story flight's plates and leaders go (game/scenes/story_plates.py and its hooks in story_overlay.py).

A leader never strikes through the radio line or the objectives: they are put
back over it (story_plates.Keep), so the caption's pixels are those of a frame
drawn with no call-out at all. The landing place's plate goes on the far side
of the place from the lander, its leader clear of the lander and of the
lander's own leader. Headless: a dummy video driver, no GL.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from game.scenes import story_director as sd  # noqa: E402
from game.scenes import story_overlay as so  # noqa: E402
from game.scenes import story_plates  # noqa: E402
from game.ui import kit  # noqa: E402
from test_story_director import FakeScene, run_at  # noqa: E402

SIZES = [(1024, 576), (1600, 900), (1920, 1080)]


# ============================================================================ geometry
@pytest.mark.parametrize("a, b, want", [
    ((0, 0, 10, 10), (0, 10, 10, 0), True),          # an X
    ((0, 0, 10, 0), (0, 5, 10, 5), False),           # side by side
    ((0, 0, 10, 10), (10, 10, 20, 0), True),         # meeting at an end
    ((0, 0, 4, 4), (6, 6, 10, 10), False),           # in line, apart
    ((0, 0, 10, 0), (5, -5, 5, 5), True),            # a T through the middle
    ((0, 0, 10, 0), (5, 1, 5, 5), False),            # stops short of it
])
def test_crosses(a, b, want):
    assert story_plates.crosses(a, b) is want
    assert story_plates.crosses(b, a) is want


def test_a_label_plates_leader_starts_at_its_nearest_point():
    assert story_plates.edge_start(10, 10, (20, 8), (0, 0)) == (10, 10)
    assert story_plates.edge_start(10, 10, (20, 8), (50, 14)) == (29, 14)
    assert story_plates.edge_start(10, 10, (20, 8), (15, 40)) == (15, 17)


def test_the_place_plate_goes_on_the_far_side_from_the_lander():
    assert story_plates.site_left((100, 50), (140, 20))       # lander to the right: plate to the left
    assert not story_plates.site_left((100, 50), (60, 20))   # lander to the left: plate to the right
    assert story_plates.site_left((100, 50), None)            # no lander on screen: as before (left)
    box = story_plates.lander_box((40, 30))
    assert box.collidepoint(40, 30) and box.w == box.h == 2 * story_plates.LANDER_BOX + 1


def test_a_leader_to_a_place_behind_the_strip_stops_at_its_top():
    assert story_plates.stop_above((100, 100), (140, 140), 300) == (140, 140)     # above the strip: as it was
    assert story_plates.stop_above((100, 100), (200, 300), 200) == (150, 200)     # cut where it meets the strip
    assert story_plates.stop_above((100, 250), (120, 300), 200) == (120, 300)     # starts below: left alone


def test_keep_puts_the_decals_back_over_a_leader():
    pygame.init()
    kit.set_window((1024, 576))
    pen = kit.Pen(pygame.Surface((1024, 576)))
    decal = pygame.Rect(8, 300, 200, 14)
    pen.decal(decal.x, decal.y, decal.w, decal.h)
    before = pygame.surfarray.array3d(pen.dest).copy()
    keep = story_plates.Keep(pen, [decal, pygame.Rect(0, 0, 0, 0)])
    pygame.draw.line(pen.dest, (255, 0, 0), (0, 0), (1023, 575), 4)    # straight through it
    keep.restore()
    after = pygame.surfarray.array3d(pen.dest)
    box = kit.rect_to_screen(decal, pen.k)
    assert np.array_equal(after[box.left:box.right, box.top:box.bottom], before[box.left:box.right, box.top:box.bottom])
    assert not np.array_equal(after, before)                             # the line is there elsewhere


def test_minus_cuts_holes_out_of_a_box():
    box = pygame.Rect(0, 0, 10, 10)
    pieces = story_plates.minus(box, [pygame.Rect(3, 3, 4, 4), pygame.Rect(20, 20, 5, 5)])
    assert sum(p.w * p.h for p in pieces) == 100 - 16
    assert all(box.contains(p) and not p.colliderect(pygame.Rect(3, 3, 4, 4)) for p in pieces)
    assert all(not a.colliderect(b) for i, a in enumerate(pieces) for b in pieces[i + 1:])
    assert story_plates.minus(box, [pygame.Rect(-5, -5, 30, 30)]) == []
    assert story_plates.minus(box, []) == [box]


def test_keep_leaves_a_plate_drawn_since_on_top_of_the_decal():
    """The review of 2026-12-04: a plate with no clear spot (Overlay._near's least-covered one) partly covers a
    decal; putting the whole decal back would hide part of the plate, its key perhaps. Only leaders pass under."""
    pygame.init()
    kit.set_window((1024, 576))
    pen = kit.Pen(pygame.Surface((1024, 576)))
    decal = pygame.Rect(8, 300, 200, 14)
    pen.decal(decal.x, decal.y, decal.w, decal.h)
    before = pygame.surfarray.array3d(pen.dest).copy()
    keep = story_plates.Keep(pen, [decal])
    plate = pygame.Rect(150, 290, 40, 20)                                # over the decal's right end
    pen.dest.fill((0, 200, 0), kit.rect_to_screen(plate, pen.k))
    pygame.draw.line(pen.dest, (255, 0, 0), (0, 600), (500, 640), 4)    # a leader through the decal's left end
    keep.restore([plate])
    after = pygame.surfarray.array3d(pen.dest)
    p = kit.rect_to_screen(plate, pen.k)
    assert (after[p.left:p.right, p.top:p.bottom] == (0, 200, 0)).all()     # the plate is whole
    left = kit.rect_to_screen(pygame.Rect(decal.x, decal.y, plate.x - decal.x, decal.h), pen.k)
    assert np.array_equal(after[left.left:left.right, left.top:left.bottom],
                          before[left.left:left.right, left.top:left.bottom])   # the leader passes under the rest


# ============================================================================ the radio line stays whole
def _overlay_frame(story_id: str, size, callouts):
    """One overlay frame of a story flight with the radio talking. `callouts` replaces the overlay's own
    (None: none at all)."""
    from game.scenes.flight_camera import FlightCamera
    pygame.init()
    kit.set_window(size)
    d = sd.StoryDirector(run_at(story_id, "down"))
    scene = FakeScene(d)
    scene.cam = FlightCamera(size)
    scene.cam.update(0.0, scene.world)
    scene.cam.snap()
    d.radio.play([sd.RadioLine("HALE", "Hale", None, "Good. Cut the engine when the touchdown mark reaches us.",
                               30.0)], now=True)
    d.radio.update(4.0)                                  # typed out in full
    ov = so.Overlay(d)
    if callouts is not None:
        ov._callouts = callouts.__get__(ov)
    else:
        ov._callouts = lambda pen: None
    ui = pygame.Surface(size, pygame.SRCALPHA)
    ov.draw(ui)
    return ui, ov


def _leader_across(self, pen):
    """A call-out whose leader had no clear way: straight across the whole frame, through the radio."""
    so.callouts.draw_cased_arrow(pen.dest, 0, 0, pen.w - 1, pen.h - 1, pen.k)
    so.callouts.draw_cased_arrow(pen.dest, 0, pen.h - 1, pen.w - 1, 0, pen.k)


@pytest.mark.parametrize("size", SIZES)
def test_a_leader_passes_under_the_radio_line_and_the_objectives(size):
    plain, ov = _overlay_frame("io_eruption", size, None)
    crossed, ov2 = _overlay_frame("io_eruption", size, _leader_across)
    assert len(ov._lines) == 2 and [tuple(r) for r in ov._lines] == [tuple(r) for r in ov2._lines]   # both
    k = kit.k_for(size)
    a, b = pygame.surfarray.array3d(plain), pygame.surfarray.array3d(crossed)
    for r in ov._lines:
        box = kit.rect_to_screen(r, k)
        assert np.array_equal(a[box.left:box.right, box.top:box.bottom], b[box.left:box.right, box.top:box.bottom])
    assert not np.array_equal(a, b)


@pytest.mark.parametrize("size", SIZES)
def test_the_real_call_outs_leave_the_caption_as_drawn(size):
    plain, ov = _overlay_frame("red_dust", size, None)
    real, ov2 = _overlay_frame("red_dust", size, so.Overlay._callouts)
    assert len(ov._lines) == 2
    k = kit.k_for(size)
    a, b = pygame.surfarray.array3d(plain), pygame.surfarray.array3d(real)
    for r in ov._lines:
        box = kit.rect_to_screen(r, k)
        assert np.array_equal(a[box.left:box.right, box.top:box.bottom], b[box.left:box.right, box.top:box.bottom])


# ============================================================================ the landing place's plate
def _site_overlay(size=(1024, 576)):
    pygame.init()
    kit.set_window(size)
    pen = kit.Pen(pygame.Surface(size, pygame.SRCALPHA))
    ov = so.Overlay(SimpleNamespace(scene=SimpleNamespace(cam=SimpleNamespace(map_mode=False))))
    ov._taken, ov._avoid, ov._lines = [], [], []
    ov._site_distance_label = lambda name, base: "Camp 120 m"
    return pen, ov


@pytest.mark.parametrize("site, lander", [((250, 200), (330, 150)),    # lander up and to the right
                                          ((250, 200), (170, 150)),    # up and to the left
                                          ((250, 200), (300, 230))])   # lower right, close-ish
def test_the_place_plate_sits_on_the_far_side_and_its_leader_keeps_clear(site, lander):
    pen, ov = _site_overlay()
    ov._site_point = lambda pen_, name: site
    x, y = ov._near(pen, lander, (90, 17), leader=True)                 # the lander's own plate first
    cx, cy = so.callouts.circle_centre(x, y)
    ov._leader = (int(cx), int(cy), lander[0], lander[1])
    ov._taken.append(pygame.Rect(x, y, 90, 17))
    ov._site_callout(pen, "camp", lander, lander=lander)
    plate = ov._taken[-1]
    if lander[0] > site[0]:
        assert plate.right <= site[0]
    else:
        assert plate.left >= site[0]
    seg = (*story_plates.edge_start(plate.x, plate.y, plate.size, site), *site)
    assert not story_plates.lander_box(lander).clipline(*seg)
    assert not story_plates.crosses(seg, ov._leader)
    assert ov._lines == []                                               # the lander's box was only for this plate


def test_without_a_lander_the_place_plate_goes_left_as_before():
    pen, ov = _site_overlay()
    ov._site_point = lambda pen_, name: (250, 200)
    ov._leader = None
    ov._site_callout(pen, "camp", None)
    assert ov._taken[-1].right <= 250


def test_near_with_a_leader_to_keep_clear_of_takes_another_spot():
    pen, ov = _site_overlay()
    target = (250, 200)
    size = (80, 17)
    first = ov._near(pen, target, size, left=True, leader=True, edge=True)
    seg = (*story_plates.edge_start(*first, size, target), *target)
    across = (seg[0] - 5, seg[1] + 5, seg[2] + 5, seg[3] - 5)            # a leader in an X with that one
    assert story_plates.crosses(seg, across)
    second = ov._near(pen, target, size, left=True, leader=True, edge=True, cross=[across])
    assert second != first
    seg2 = (*story_plates.edge_start(*second, size, target), *target)
    assert not story_plates.crosses(seg2, across)
