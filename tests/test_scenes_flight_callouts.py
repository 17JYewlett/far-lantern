"""Free flight's numbered call-outs after the opening's Space (game/scenes/flight_callouts.py): the rule with plain
numbers, what a flight remembers, and a pilot who does only what each plate says reaching orbit in the Starter."""
from __future__ import annotations

import math
import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pytest

from game.content import strings
from game.input import defaults
from game.scenes import flight_callouts as fc
from game.scenes import tuning
from game.scenes.flight import FlightScene
from game.scenes.flight_callouts import FlightSteps, StepState, next_step
from game.sim import PlacedPart, RocketDesign, World, generate_system

DT = 1.0 / 60.0


def climbing(**fields) -> StepState:
    """The first free flight, just off the pad: hints on, the climb taught."""
    state = StepState(hints=True, teach=True, lifted=2.0, situation="flying", burning=True, vertical_speed=8.0)
    for name, value in fields.items():
        setattr(state, name, value)
    return state


def at_top(**fields) -> StepState:
    """Coasting up to a high point above the air, the low point still in it, the nose flat."""
    base = dict(lifted=20.0, steered=1.0, high_enough=True, cut_done=True, burning=False, situation="suborbital",
                to_top=4.0, vertical_speed=10.0, high_clear=True, low_in_air=True, off_flat_deg=5.0)
    base.update(fields)
    return climbing(**base)


def falling(**fields) -> StepState:
    """Any free flight, falling through the air with a packed parachute, slow enough for it to open."""
    base = dict(teach=False, lifted=30.0, burning=False, situation="flying", vertical_speed=-5.0, in_air=True,
                has_air=True, speed=12.0, chute_safe_speed=40.0, chute="packed", low_in_air=True)
    base.update(fields)
    return climbing(**base)


def ids(state: StepState):
    step = next_step(state)
    return None if step is None else (step.number, step.id)


# ============================================================================ the rule
def test_no_plate_before_liftoff():
    assert next_step(StepState(teach=True, lifted=None, situation="landed")) is None
    assert next_step(climbing(lifted=None, situation="landed", burning=False)) is None


def test_lean_from_a_second_and_a_half_after_liftoff_until_half_a_second_of_steering():
    assert next_step(climbing(lifted=1.0)) is None
    step = next_step(climbing(lifted=2.0))
    assert (step.number, step.id, step.cap) == (2, "lean", "A  D") and not step.pressed
    assert next_step(climbing(lifted=2.0, steering=True, steered=0.2)).pressed      # held: at work
    assert next_step(climbing(lifted=3.0, steered=tuning.STEP_LEAN_STEER_S)) is None
    assert next_step(climbing(lifted=tuning.STEP_LEAN_UNTIL_S + 0.1)) is None        # never leant: it goes anyway


def test_engine_off_from_high_enough_until_the_throttle_is_shut():
    step = next_step(climbing(lifted=8.0, high_enough=True))
    assert (step.number, step.id, step.cap) == (3, "engine_off", "X")
    assert ids(climbing(lifted=4.0, high_enough=True)) == (3, "engine_off")          # before the lean: X wins
    assert ids(climbing(lifted=8.0, high_enough=True, burning=False)) != (3, "engine_off")
    assert next_step(climbing(lifted=8.0, high_enough=True, situation="escaping")) is None
    assert ids(climbing(lifted=12.0, high_enough=True, cut_done=True)) != (3, "engine_off")   # cut once: done


def test_burn_flat_at_the_top():
    assert ids(at_top()) == (4, "coast_top")                     # four seconds to go, the nose flat: wait
    assert next_step(at_top()).cap is None                       # ... and a plate that waits has no key
    step = next_step(at_top(to_top=2.0))
    assert (step.number, step.id, step.cap, step.pressed) == (4, "burn_top", "Z", False)
    assert ids(at_top(off_flat_deg=60.0)) == (4, "nose_flat")
    assert next_step(at_top(off_flat_deg=60.0)).cap == "A  D"
    assert ids(at_top(to_top=None, vertical_speed=-2.0)) == (4, "burn_top")       # just past the top: still burn
    # a late cut leaves a long way to the top: the plate is up for all of it (turning while coasting is free)
    assert ids(at_top(to_top=90.0, off_flat_deg=60.0)) == (4, "nose_flat")
    assert ids(at_top(to_top=90.0)) == (4, "coast_top")
    # burning there: Z at work, then X once the low point is out of the air
    step = next_step(at_top(top_started=True, burning=True, to_top=1.0))
    assert (step.id, step.pressed) == ("burn_top", True)
    assert ids(at_top(top_started=True, burning=True, to_top=None, vertical_speed=0.5)) == (4, "burn_top")
    # Z before the nose is flat (or it wandered off flat): the nose's plate again, not a burn well done
    step = next_step(at_top(top_started=True, burning=True, to_top=1.0, off_flat_deg=60.0))
    assert (step.id, step.cap, step.pressed) == ("nose_flat", "A  D", False)
    # the top missed, falling back into the air and relit: that is no burn at the top
    assert next_step(at_top(top_started=True, burning=True, to_top=None, vertical_speed=-20.0,
                            situation="flying", in_air=True)) is None
    step = next_step(at_top(top_started=True, burning=True, situation="orbiting", low_in_air=False))
    assert (step.number, step.id, step.cap) == (4, "in_orbit", "X")
    # ... and a slow X lets it burn on past orbit onto a path that leaves: X still, until it is cut
    step = next_step(at_top(top_started=True, burning=True, situation="escaping", low_in_air=False, to_top=None))
    assert (step.number, step.id, step.cap) == (4, "engine_off", "X")
    # nothing to burn for
    assert next_step(at_top(top_done=True)) is None
    assert next_step(at_top(situation="orbiting", low_in_air=False)) is None
    assert next_step(at_top(high_clear=False, situation="flying")) is None         # the top is in the air
    assert next_step(at_top(to_top=None, vertical_speed=-20.0, situation="flying")) is None   # back in the air


def test_a_flat_nose_stays_flat_within_the_slack():
    edge = tuning.STEP_FLAT_DEG + tuning.STEP_FLAT_SLACK_DEG * 0.5
    assert ids(at_top(off_flat_deg=edge)) == (4, "nose_flat")
    assert ids(at_top(off_flat_deg=edge, flat_held=True)) == (4, "coast_top")
    assert ids(at_top(off_flat_deg=tuning.STEP_FLAT_DEG + tuning.STEP_FLAT_SLACK_DEG + 1.0,
                      flat_held=True)) == (4, "nose_flat")


def test_the_parachute_on_any_free_flight():
    step = next_step(falling())
    assert (step.number, step.id, step.cap) == (5, "chute", "C")
    assert ids(falling(teach=True)) == (5, "chute")
    assert next_step(falling(speed=50.0)) is None                # too fast: C would tear it
    assert next_step(falling(chute="armed")) is None             # pressed: it opens by itself
    assert next_step(falling(chute="none")) is None
    assert next_step(falling(vertical_speed=-1.0)) is None       # hardly falling
    assert next_step(falling(situation="landed")) is None
    assert ids(falling(in_air=False, situation="suborbital")) == (5, "chute")       # above the air, coming down: C arms it
    assert next_step(falling(in_air=False, situation="orbiting", low_in_air=False)) is None
    # toward a world with no air at all (the Moon, Mercury, Io, Europa) C only arms it, and it never opens
    assert next_step(falling(in_air=False, has_air=False, situation="suborbital")) is None


def test_nothing_with_the_hints_off():
    for state in (climbing(), climbing(lifted=8.0, high_enough=True), at_top(), at_top(to_top=2.0), falling()):
        assert next_step(state) is not None
        state.hints = False
        assert next_step(state) is None


def test_a_later_flight_shows_only_the_parachute():
    for state in (climbing(), climbing(lifted=8.0, high_enough=True), at_top(), at_top(to_top=2.0)):
        state.teach = False
        assert next_step(state) is None
    assert ids(falling(teach=False)) == (5, "chute")


def test_no_climb_plate_once_the_rocket_cannot_burn():
    """2026-12-04 review: the escape tower pulled the pod off, and "X cuts the engine" and "Burn flat at the
    top" went on asking for an engine that had gone. With no engine and fuel, and no stage to light, only the
    parachute is taught."""
    for state in (climbing(), climbing(lifted=8.0, high_enough=True), at_top(), at_top(to_top=2.0),
                  at_top(top_started=True, burning=True, situation="orbiting", low_in_air=False)):
        assert next_step(state) is not None
        state.can_burn = False
        assert next_step(state) is None
    assert ids(falling(teach=True, can_burn=False)) == (5, "chute")


def test_the_flight_reads_no_burn_after_the_escape_tower_fires(make_world):
    from game.sim.missions import mission_designs
    world = make_world(design=mission_designs()["long_lantern"])
    scene = scene_stub(world)
    steps = FlightSteps()
    steps.begin(scene)
    assert steps.read(scene, DT).can_burn                        # on the pad, the core stage full
    assert world.fire_escape()
    assert not steps.read(scene, DT).can_burn                    # the pod and its parachute, nothing to light


def test_every_plate_names_a_flight_key_and_fits_a_small_window():
    from game.ui import callouts

    caps = defaults.CAP_ACTIONS["flight"]
    for step_id, (cap, words) in strings.FLIGHT_STEPS.items():
        assert cap is None or cap in caps, step_id                # the scene swaps it for the device's own
        assert words and "{" not in words and len(words) <= 24, step_id
        assert callouts.plate_size(cap, words)[0] <= 200, step_id   # under half of 1024x576's 512 logical pixels


def test_the_plate_steps_round_what_it_must_not_cover():
    import pygame
    from game.scenes import flight_labels

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 144
    first = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [])
    ox, oy = tuning.OPENING_CALLOUT_OFFSET
    assert first[0] > tx and first[1] < ty                      # up and right, as the opening's
    block = [pygame.Rect(first[0], first[1], sw, sh)]
    second = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, block)
    assert second[0] == first[0] and second[1] > ty             # down and right: the leader stays short
    block.append(pygame.Rect(second[0], second[1], sw, sh))
    third = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, block)
    assert third[0] + sw < tx and third[1] < ty                 # up and left
    everything = [pygame.Rect(0, 0, lw, lh)]
    assert flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, everything) == first   # nowhere clear: the first


def test_the_plate_keeps_its_leader_off_a_decal_too():
    import pygame
    from game.scenes import flight_labels
    from game.ui import callouts

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 144
    first = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [])
    cx, cy = callouts.circle_centre(*first)
    decal = pygame.Rect(0, 0, 6, 6)
    decal.center = (int((cx + tx) / 2), int((cy + ty) / 2))      # across the first spot's leader, not its plate
    assert not decal.colliderect(pygame.Rect(first[0], first[1], sw, sh))
    moved = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [decal])
    assert moved != first
    mx, my = callouts.circle_centre(*moved)
    assert not decal.clipline((int(mx), int(my)), (tx, ty))
    under = pygame.Rect(tx - 3, ty - 3, 6, 6)                    # the rocket's own box: a leader must end in it
    assert flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [under]) == first


def test_the_plate_keeps_its_spot_while_the_things_round_it_move():
    """The labels, toasts and title round the rocket move a little every frame: with last frame's spot (a
    PlateSpot) the plate stays put while that spot is as clear as any, instead of hopping between two."""
    import pygame
    from game.scenes import flight_labels
    from game.ui import callouts

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 144
    first = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [])
    cx, cy = callouts.circle_centre(*first)
    across = pygame.Rect(0, 0, 6, 6)
    across.center = (int((cx + tx) / 2), int((cy + ty) / 2))  # a label across the first spot's leader
    fresh = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [across])
    assert fresh != first                                       # picked afresh each frame, it would hop
    place, clock, seen = fc.PlateSpot(), 0.0, set()
    for frame in range(60):                                     # the label comes and goes, frame by frame
        avoid = [across] if frame % 2 else []
        seen.add(flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, avoid, place, clock))
        clock += DT
    assert seen == {first}
    # a leader crossed for good: it moves, but only after a clearer spot has been on offer a while
    for _ in range(int(tuning.STEP_CALLOUT_PATIENCE_S / DT) - 2):
        assert flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [across], place, clock) == first
        clock += DT
    for _ in range(4):
        moved = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [across], place, clock)
        clock += DT
    assert moved == fresh
    # then the label going away does not bring it back: the new spot is as clear as any
    assert flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [], place, clock) == moved
    # a plate covered moves at once (a toast sliding in), once it has settled where it went, and stays there
    clock += tuning.STEP_CALLOUT_SETTLE_S
    cover = pygame.Rect(moved[0], moved[1], sw, sh)
    away = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [cover], place, clock)
    assert not cover.colliderect(pygame.Rect(away[0], away[1], sw, sh))
    for frame in range(30):
        assert flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [cover] if frame % 2 else [], place,
                                           clock + frame * DT) == away
    # a new step forgets it: a fresh pick
    place.forget()
    assert flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, [], place, clock) == first


def test_a_plate_that_must_move_goes_where_it_can_stay():
    """A covered plate moves at once, but not to a spot that is only just clear: with the rocket running up the
    screen, not to one it would run into a few frames on; standing still, not to one with no room round it."""
    import pygame
    from game.scenes import flight_labels

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 160
    spots = dict(flight_labels._spots(lw, lh, tx, ty, sw, sh))
    up_right, down_right = spots[(1, -1, 0)], spots[(1, 1, 0)]
    cover = pygame.Rect(up_right[0], up_right[1] - 12, sw, 30)           # a toast over the plate's first spot
    above = pygame.Rect(down_right[0], down_right[1] - 20, sw, 6)        # a decal a little above the spot below it
    below = pygame.Rect(down_right[0], down_right[1] + sh + 2, sw, 6)    # ... or just under it

    def move(avoid, steps, dy):
        place, clock, keys, y = fc.PlateSpot(), 0.0, [], ty
        while clock <= tuning.STEP_CALLOUT_SETTLE_S:              # placed afresh, it settles there first
            assert flight_labels._callout_spot(lw, lh, tx, y, sw, sh, [], place, clock) == up_right
            clock += DT
        for _ in range(steps):
            y, clock = y + dy, clock + DT
            flight_labels._callout_spot(lw, lh, tx, y, sw, sh, avoid, place, clock)
            keys.append(place.key)
        return keys

    # the rocket climbing 3 px a frame: below-right would meet the decal in five frames; it goes left, and stays
    assert move([cover, above], 1, 0) == [(1, 1, 0)]                    # (standing still, below-right was fine)
    keys = move([cover, above], 12, -3)
    assert keys[0] == (-1, -1, 0) and set(keys) == {(-1, -1, 0)}, keys
    # standing still, a spot with room round it beats one a sliding label would touch
    assert move([cover, below], 1, 0) == [(-1, -1, 0)]
    assert move([cover], 1, 0) == [(1, 1, 0)]


def test_a_plate_never_moves_on_two_frames_in_a_row_nor_chases_a_toast():
    """A toast still finding its place (sent from the top edge to the bottom by the rocket, at 1024x576) can land
    on the spot the plate has just moved to. The plate settles where it went for STEP_CALLOUT_SETTLE_S first:
    even a toast that lands on it every frame moves it once a settle at most, never on two frames in a row."""
    import pygame
    from game.scenes import flight_labels

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 144
    settle = round(tuning.STEP_CALLOUT_SETTLE_S / DT)
    assert settle >= 2
    place, clock, last, moves = fc.PlateSpot(), 0.0, None, []
    for frame in range(240):
        cover = [] if last is None else [pygame.Rect(last[0], last[1], sw, sh)]    # the toast lands on the plate
        spot = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, cover, place, clock)
        if last is not None and spot != last:
            moves.append(frame)
        last, clock = spot, clock + DT
    assert len(moves) >= 3                                       # it does give way to the toast ...
    gaps = [b - a for a, b in zip(moves, moves[1:])]
    assert moves[0] >= settle and min(gaps) >= settle, moves    # ... once a settle at most (a fresh pick too)


def test_a_plate_that_changed_side_keeps_to_it_for_a_while():
    """A plate sent round to the rocket's other side stays on that side for STEP_CALLOUT_SIDE_S, on the spot there
    that covers least, though the side it left is clear again: it never hops from side to side and back."""
    import pygame
    from game.scenes import flight_labels

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 144
    right = pygame.Rect(tx + 8, 0, lw - tx - 8, lh)            # decals over every spot on the right ...
    left = pygame.Rect(0, 0, tx - 8, lh)                        # ... or on the left
    place, clock = fc.PlateSpot(), 0.0

    def frame(avoid):
        nonlocal clock
        spot = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, avoid, place, clock)
        clock += DT
        return spot

    assert frame([])[0] > tx                                   # up and right first
    clock += tuning.STEP_CALLOUT_SETTLE_S
    assert frame([right])[0] < tx and place.key[0] == -1       # covered on the right: round to the left
    turned = place.turned
    assert turned is not None
    sides = []
    while clock < turned + tuning.STEP_CALLOUT_SIDE_S + 0.2:
        frame([left])                                          # now the left is covered and the right clear
        sides.append((clock - DT - turned, place.key[0]))
    assert all(side == -1 for at, side in sides if at < tuning.STEP_CALLOUT_SIDE_S), sides
    assert sides[-1][1] == 1                                   # after that, back to the clear side


def test_a_plate_held_to_its_side_takes_a_spot_there_off_a_call_to_act():
    """2026-12-05 review, at 1024x576: a plate kept to its side sat over "High enough! X now" for most of a
    second, because that spot covered least there. A call to act and the title card are hard: on its side it
    takes a spot over anything else first, and it does not hop back to the side it left either."""
    import pygame
    from game.scenes import flight_labels

    lw, lh, sw, sh = 512, 288, 120, 19
    tx, ty = 256, 144
    right = {key: spot for key, spot in flight_labels._spots(lw, lh, tx, ty, sw, sh) if key[0] == 1}
    mine = (1, 1, 0)
    toast = pygame.Rect(right[mine][0] + 10, right[mine][1] + 5, 10, 4)        # a corner of the call to act
    decals = [pygame.Rect(x + 10, y + 5, 40, 8) for key, (x, y) in right.items() if key != mine]
    clock = 5.0
    place = fc.PlateSpot(key=mine, moved=clock - 1.0, turned=clock - 0.2)         # settled, but it just turned
    before = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, decals + [toast], place, clock)
    assert before == right[mine]               # with no word of what is hard: it covers least there, it stays
    place = fc.PlateSpot(key=mine, moved=clock - 1.0, turned=clock - 0.2)
    spot = flight_labels._callout_spot(lw, lh, tx, ty, sw, sh, decals + [toast], place, clock, hard=[toast])
    assert place.key[0] == 1 and place.key != mine, place.key                  # its side, off the toast
    assert not pygame.Rect(spot[0], spot[1], sw, sh).colliderect(toast)


def test_a_plate_with_nowhere_clear_of_a_call_to_act_stands_aside_and_comes_back():
    """With every spot on its side over a call to act (or the title card), a plate stands aside, not drawn, once
    its settle is out, instead of sitting over it; it comes back where it is clear, never back on the side it
    left within STEP_CALLOUT_SIDE_S, never after less than STEP_CALLOUT_ASIDE_S aside, and it never moves on two
    frames in a row on screen. Through draw_opening_callout, as the flight draws it, with a stand-in HUD."""
    import pygame
    from game.scenes import flight_labels
    from game.ui import callouts

    size, k = (1024, 576), 2
    lw, lh = size[0] // k, size[1] // k
    tx, ty = 256, 144
    ui = pygame.Surface(size, pygame.SRCALPHA)
    sw, sh = callouts.plate_size("X", "Engine off")
    hard: list = []
    hud = SimpleNamespace(calls_to_act=lambda: list(hard))
    place, clock, log = fc.PlateSpot(), 0.0, []

    def frame():
        nonlocal clock
        r = flight_labels.draw_opening_callout(ui, (tx * k, ty * k), "X", "Engine off", clock, number=3,
                                               pressed=False, place=place, hud=hud)
        log.append((clock, None if r.w == 0 else (r.x, r.y), place.key, place.moved, place.turned))
        clock += DT
        return r

    for _ in range(30):
        frame()
    assert log[-1][1] is not None and log[-1][2][0] == 1                       # up and right, drawn
    hard[:] = [pygame.Rect(tx + 8, 0, lw - tx - 8, lh)]                         # a call to act over the right
    frame()
    turned = place.turned
    assert log[-1][1] is not None and log[-1][2][0] == -1 and turned is not None   # round to the left at once
    start = len(log)
    hard[:] = [pygame.Rect(0, 0, tx - 8, lh)]                                   # ... and now over the left
    while clock < turned + tuning.STEP_CALLOUT_SIDE_S + 1.0:
        frame()
    held = log[start:]
    box = lambda at: pygame.Rect(at[0], at[1], sw, sh)                          # noqa: E731
    over = [t for t, at, *_ in held if at is not None and box(at).colliderect(hard[0])]
    assert over and max(over) - min(over) < tuning.STEP_CALLOUT_SETTLE_S        # it sat out its settle, no more
    aside = [t for t, at, *_ in held if at is None]
    assert aside and min(aside) - turned >= tuning.STEP_CALLOUT_SETTLE_S - DT   # then it stood aside
    back = next(t for t, at, *_ in held if at is not None and t > min(aside))
    assert back - min(aside) >= tuning.STEP_CALLOUT_ASIDE_S - 1e-6
    assert back - turned >= tuning.STEP_CALLOUT_SIDE_S - 1e-6                   # never back on the right sooner
    assert all(at is None or key[0] == -1 for t, at, key, *_ in held if t < back)
    assert held[-1][1] is not None and held[-1][2][0] == 1 and not box(held[-1][1]).colliderect(hard[0])
    spots = [at for _, at, *_ in log]
    moves = [i for i in range(1, len(spots)) if None not in (spots[i - 1], spots[i]) and spots[i - 1] != spots[i]]
    settle = round(tuning.STEP_CALLOUT_SETTLE_S / DT)
    assert all(b - a >= settle for a, b in zip(moves, moves[1:])), moves      # on screen: never frame on frame


def test_calls_to_act_are_the_urgent_toasts_and_the_title_card():
    """What the plate keeps off (flight_labels.calls_to_act): the toast up when it asks for action now, and the
    title card, as the HUD drew them; a plain note is not one."""
    import pygame
    from game.scenes import flight_labels
    from game.ui import Hud, HudState

    pygame.font.init()
    hud = Hud((1024, 576))
    ui = pygame.Surface((1024, 576), pygame.SRCALPHA)
    flying = dict(body_name="Earth", situation="flying", altitude=200.0, speed=80.0, fuel_frac=0.3, throttle=1.0)
    hud.toast("Out of the air. Stars ahead.", "info", 3.0)
    hud.update(DT)
    hud.draw(ui, HudState(**flying))
    assert hud._toast_rects and flight_labels.calls_to_act(hud) == []
    hud.urge("High enough! X now, then burn flat at the top.", "info", 5.0)
    hud.update(DT)
    hud.draw(ui, HudState(**flying, title_text="FAR LANTERN", title_alpha=1.0))
    found = flight_labels.calls_to_act(hud)
    assert hud._toast_rects[0] in found and hud._title_rect in found and len(found) == 2
    assert flight_labels.calls_to_act(None) == []


# ============================================================================ what a flight remembers
def scene_stub(world, **fields):
    """A stand-in FlightScene with what FlightSteps reads (and what _high_enough_hint needs)."""
    toasts = []
    scene = SimpleNamespace(world=world, system=world.system, director=None, autopilot=None, hints_on=True,
                            liftoffs=0, session=SimpleNamespace(flights=0), report=SimpleNamespace(busy=False),
                            _warned_high=False, _warned_escape=False, app=None, toasts=toasts,
                            hud=SimpleNamespace(toast=lambda text, kind, seconds: toasts.append(text)))
    for name, value in fields.items():
        setattr(scene, name, value)
    return scene


def test_only_the_runs_first_free_flight_from_the_pad_teaches_the_climb(make_world):
    steps = FlightSteps()
    world = make_world("Starter")
    steps.begin(scene_stub(world))
    assert steps.teach
    steps.begin(scene_stub(world, session=SimpleNamespace(flights=1)))
    assert not steps.teach                                       # a restart after a flight, or a later visit
    steps.begin(scene_stub(world, director=object()))
    assert not steps.teach                                       # a story teaches its own way
    world.place_in_orbit(world.system.home.id, 300.0)
    steps.begin(scene_stub(world))
    assert not steps.teach                                       # a preset off the pad


def test_the_liftoff_clock_starts_at_this_flights_liftoff(make_world):
    steps = FlightSteps()
    scene = scene_stub(make_world("Starter"), liftoffs=2)       # a restart in a scene that has flown twice
    steps.begin(scene)
    steps.update(scene, DT)
    assert steps.lifted is None
    scene.liftoffs = 3
    steps.update(scene, DT)
    assert steps.lifted == 0.0
    steps.update(scene, 0.5)
    assert steps.lifted == pytest.approx(0.5)


@pytest.mark.parametrize("change", [dict(director=object()), dict(autopilot=object()), dict(hints_on=False),
                                    dict(report=SimpleNamespace(busy=True))])
def test_no_plate_in_a_story_with_an_autopilot_a_card_or_the_hints_hidden(make_world, change):
    scene = scene_stub(make_world("Starter"))
    steps = FlightSteps()
    steps.begin(scene)
    assert steps.read(scene, DT).hints
    for name, value in change.items():
        setattr(scene, name, value)
    assert not steps.read(scene, DT).hints


def test_the_nose_off_the_horizon_ahead(make_world):
    world = make_world("Starter")
    world.place_in_orbit(world.system.home.id, 300.0)
    v = world.vessel
    ahead = math.atan2(v.vy, v.vx)
    v.angle = ahead
    assert fc.off_flat_deg(v) == pytest.approx(0.0, abs=1.0)
    v.angle = v.up_angle()
    assert fc.off_flat_deg(v) == pytest.approx(90.0, abs=1.0)
    v.angle = ahead + math.pi                                    # flat, but backwards: not the way it is going
    assert fc.off_flat_deg(v) == pytest.approx(180.0, abs=1.0)


def test_a_fall_under_a_packed_parachute_shows_c_until_it_is_pressed():
    world = World(generate_system(), RocketDesign("t", [PlacedPart("pod", 4, 0), PlacedPart("parachute", 4, 2)]))
    v = world.vessel
    up = v.up_angle()
    height = world.system.home.atmosphere_height * 0.5
    v.x += math.cos(up) * height
    v.y += math.sin(up) * height
    v.vx, v.vy = -math.cos(up) * 8.0, -math.sin(up) * 8.0
    v.landed = v.in_contact = False
    world.invalidate_prediction()
    scene = scene_stub(world, session=SimpleNamespace(flights=2), liftoffs=1)
    steps = FlightSteps()
    steps.begin(scene)
    assert steps.update(scene, DT).id == "chute"
    world.deploy_parachutes()
    assert steps.update(scene, DT) is None


@pytest.mark.parametrize("body_id, plate", [("earth", True), ("mars", True), ("moon", False), ("mercury", False),
                                             ("io", False), ("europa", False)])
def test_no_parachute_plate_falling_toward_a_world_with_no_air(body_id, plate):
    """C over an airless world only arms the canopy ("It opens itself on the way down"), and it never opens."""
    world = World(generate_system(), RocketDesign("t", [PlacedPart("pod", 4, 0), PlacedPart("parachute", 4, 2)]))
    body = world.system.get(body_id)
    air = body.atmosphere_density0 > 0.0
    world.place_in_orbit(body_id, body.atmosphere_height + 200.0 if air else 200.0)
    v = world.vessel                                           # (its position is the world's own frame)
    up = v.up_angle()
    height = body.radius + max(body.terrain_max, body.atmosphere_height if air else 0.0) + 50.0   # above any air
    v.x, v.y = math.cos(up) * height, math.sin(up) * height
    v.vx, v.vy = -math.cos(up) * 10.0, -math.sin(up) * 10.0    # straight down at 10 m/s
    v.landed = v.in_contact = False
    world.invalidate_prediction()
    scene = scene_stub(world, session=SimpleNamespace(flights=1), liftoffs=1)
    steps = FlightSteps()
    steps.begin(scene)
    step = steps.update(scene, DT)
    assert (step is not None and step.id == "chute") == plate, (body_id, world.situation(), step)


def test_a_new_step_forgets_where_the_last_plate_sat(make_world):
    scene = scene_stub(make_world("Starter"))
    steps = FlightSteps()
    steps.begin(scene)
    steps.spot.key = (1, -1, 0)
    steps.step, steps._spot_number = None, 2
    steps.update(scene, DT)                                    # no plate this frame: it remembers
    assert steps.spot.key == (1, -1, 0)
    scene.world.vessel.input_throttle = 1.0                    # (a burn: nothing shown, nothing forgotten)
    steps.update(scene, DT)
    assert steps.spot.key == (1, -1, 0)
    steps.begin(scene)                                         # a restart
    assert steps.spot.key is None


# ============================================================================ a pilot who does as the plates say
def test_a_pilot_who_only_does_what_the_plates_say_reaches_orbit_in_the_starter(make_world):
    """Space, then each plate's key after a reaction time: D for a second at the lean, X at "Engine off", the
    nose round to the horizon at "Turn the nose flat", Z at "Burn flat at the top", X at "In orbit"."""
    world = make_world("Starter")
    v = world.vessel
    scene = scene_stub(world)
    steps = FlightSteps()
    steps.begin(scene)
    assert steps.teach
    throttle, steer, lean_left, turning = 1.0, 0.0, 0.0, False       # Space: the engine lit
    react, due, seen = 0.4, None, []
    for _ in range(int(90.0 / DT)):
        v.input_throttle, v.input_steer = throttle, steer
        world.step(DT)
        scene.liftoffs += sum(1 for e in world.drain_events() if e.kind == "liftoff")
        FlightScene._high_enough_hint(scene)
        step = steps.update(scene, DT)
        sid = step.id if step else None
        if not seen or seen[-1] != sid:
            seen.append(sid)
            due = None if sid is None else react
        if due is not None:
            due -= DT
        acting = due is not None and due <= 0.0
        if sid == "lean" and acting and lean_left <= 0.0 and steer == 0.0:
            lean_left, steer = 1.0, -1.0                             # D: lean right for a second
        elif sid == "engine_off" and acting:
            throttle = 0.0
        elif sid == "nose_flat" and acting and not turning:
            side = 1.0 if v.tangential_speed() > 0.0 else -1.0
            err = math.remainder(v.up_angle() + side * math.pi / 2.0 - v.angle, math.tau)
            turning, steer = True, (1.0 if err > 0.0 else -1.0)
        elif sid == "burn_top" and acting and not step.pressed:
            throttle = 1.0
        elif sid == "in_orbit" and acting:
            throttle = 0.0
            break
        if lean_left > 0.0:
            lean_left -= DT
            if lean_left <= 0.0:
                steer = 0.0
        if turning and fc.off_flat_deg(v) < 4.0:
            turning, steer = False, 0.0
        assert not v.destroyed
    assert world.situation() == "orbiting", (world.situation(), world.apsides(), seen)
    shown = [s for s in seen if s]
    assert shown[:2] == ["lean", "engine_off"] and shown[-2:] == ["burn_top", "in_orbit"], shown
    assert "nose_flat" in shown and set(shown) <= set(strings.FLIGHT_STEPS)
    assert scene.toasts and "High enough" in scene.toasts[0]          # today's toast stays
