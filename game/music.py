"""Music: the six tracks in assets/music, which one plays where, and the now-playing notice.

The plan (the person's, 2026-11-29; Warm Ground's track added 2026-11-30):
    menu, workshop, free flight        Lanterns in the Drift
    Round Before Tea (the tutorial)    Coming Home Through Sunlight
    Frost Morning                      A Vessel Left Behind
    Red Dust                           Crossing the Far Frontier
    Warm Ground (io_eruption)          Seven Stars and You
    a failed flight (crash, adrift),   Drift Toward Stillness
    and Frost Morning's endings and
    its dedication (the credits), and
    an ending that loses a crew
    (Story.lost_endings) to the end
    of that run
    a story with no track of its own   Lanterns in the Drift (STORY_TRACKS has no entry, or its file is
                                       missing)

Frost Morning's ending is decided by the run's beat, not the dialogue's knot: from the
ending beat to the end of the run (the dedication, the card) Drift Toward Stillness
plays and holds, however the ending's knots divert (AFTER_ENDING_FAILURE).

`MusicPlayer` (game/music_player.py, imported here) streams one track at a time with
pygame.mixer.music. Every call is safe without a mixer: a scripted or silent run simply
plays nothing. The App asks `pick_track(app)` every frame and tells the player; a new
track raises the notice (game/ui/now_playing.py). Coming back to a track left less than
RESUME_S ago (the background after a crash and R) carries on where it was left, with no
fresh notice. A story run that starts at its first beat (a new run, or one picked up at
its very start, which replays that scene) tells the player to forget the track it left, so
a story replayed soon after its ending starts its track from the top, announced, while a
paused run picked up again at a later beat carries on.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import pygame

from game.music_player import (  # noqa: F401 - the player and its numbers, read here by the App and tests
    FADE_IN_MS, LENGTH_S, MUSIC_DIR, RESUME_END_S, RESUME_S, ROOT, VOLUME, MusicPlayer)

ART_DIR = MUSIC_DIR / "art"

BACKGROUND = "Lanterns_in_the_Drift"
FAILURE = "Drift_Toward_Stillness"
STORY_TRACKS = {
    "round_before_tea": "Coming_Home_Through_Sunlight",
    "frost_morning": "A_Vessel_Left_Behind",
    "red_dust": "Crossing_the_Far_Frontier",
    "io_eruption": "Seven_Stars_and_You",
}
TITLES = {
    "Lanterns_in_the_Drift": "Lanterns in the Drift",
    "Coming_Home_Through_Sunlight": "Coming Home Through Sunlight",
    "A_Vessel_Left_Behind": "A Vessel Left Behind",
    "Crossing_the_Far_Frontier": "Crossing the Far Frontier",
    "Seven_Stars_and_You": "Seven Stars and You",
    "Drift_Toward_Stillness": "Drift Toward Stillness",
}
ALBUM = "Far Lantern"

# tuning (the player's own, VOLUME, FADE_IN_MS, LENGTH_S and RESUME_S, are in game/music_player.py)
FAILED_KINDS = ("crash", "adrift")
AFTER_ENDING_FAILURE = ("frost_morning",)   # stories whose endings, dedication and card play FAILURE


def title_of(track: str) -> str:
    return TITLES.get(track, track.replace("_", " "))


def _story_id(app: Any) -> str | None:
    scene = getattr(app, "scene", None)
    story = getattr(scene, "story", None)
    sid = getattr(story, "id", None)
    if sid:
        return sid
    flow = getattr(getattr(app, "session", None), "story", None)
    return getattr(getattr(flow, "story", None), "id", None)


def _knot(scene: Any) -> str:
    runner = getattr(getattr(scene, "player", None), "runner", None)
    try:
        return str(getattr(runner, "knot", "") or "")
    except Exception:
        return ""


def _failed(scene: Any) -> bool:
    report = getattr(scene, "report", None)        # the flight report (game/scenes/flight_report.py)
    if report is None or getattr(report, "phase", "idle") == "idle":
        return False
    card = getattr(report, "report", None) or {}
    return card.get("kind") in FAILED_KINDS


_FOUND: dict[str, bool] = {}     # track -> its file is there (looked at once)


def _have(track: str) -> bool:
    if track not in _FOUND:
        try:
            _FOUND[track] = (MUSIC_DIR / f"{track}.mp3").is_file()
        except OSError:
            _FOUND[track] = False
    return _FOUND[track]


def _playable(track: str | None) -> str:
    """The track, or BACKGROUND when there is none or its file is missing (never an error)."""
    return track if track is not None and _have(track) else BACKGROUND


def _run_state(app: Any) -> Any:
    """The story run's StoryState: the story scene's, the director's, or the session's run's."""
    scene = getattr(app, "scene", None)
    state = getattr(scene, "state", None)
    if state is None:
        state = getattr(getattr(scene, "director", None), "state", None)
    if state is None:
        state = getattr(getattr(getattr(app, "session", None), "story", None), "state", None)
    return state


def _lost(app: Any, sid: str | None) -> bool:
    """Is a lost ending (Story.lost_endings) playing, or behind us in this run (the credits, the card)?"""
    try:
        from game.content.story import stories
        story = stories.find(sid)
        lost = getattr(story, "lost_endings", ()) if story is not None else ()
        if not lost:
            return False
        state = _run_state(app)
        if state is None or getattr(state, "story", None) != sid:
            return False
        if state.ending in lost:
            return True
        return story.beat(state.beat).ending in lost
    except Exception:
        return False


@lru_cache(maxsize=None)
def _ending_beats(sid: str) -> frozenset[str]:
    """Every beat at or after an ending beat (Beat.ending): the endings, the dedication, the card."""
    from game.content.story import stories
    story = stories.find(sid)
    if story is None:
        return frozenset()
    seen: set[str] = set()
    todo = [b.id for b in story.beats if b.ending]
    while todo:
        bid = todo.pop()
        if bid not in seen:
            seen.add(bid)
            todo.extend(story.beat(bid).targets())
    return frozenset(seen)


def _at_ending(app: Any, sid: str | None) -> bool | None:
    """Is the run at its ending or past it? None when there is no run to ask."""
    state = _run_state(app)
    if not sid or state is None or getattr(state, "story", None) != sid:
        return None
    try:
        return str(state.beat) in _ending_beats(sid)
    except Exception:
        return None


def _run_starts(app: Any, track: str) -> bool:
    """Is a story run entering its first beat (a talking scene in every story) with a track the App's player
    is not playing yet? That is a new run, or a paused one picked up at its very start, which replays that
    scene from the top. A run picked up at a later beat, or a track coming back within a beat, is not."""
    if getattr(app, "scene_name", "") != "story":
        return False
    player = getattr(app, "music", None)
    if player is None or getattr(player, "track", None) == track:
        return False
    sid = _story_id(app)
    state = _run_state(app)
    if not sid or state is None or getattr(state, "story", None) != sid:
        return False
    try:
        from game.content.story import stories
        return str(state.beat) == stories.find(sid).first_beat.id
    except Exception:
        return False


def pick_track(app: Any) -> str:
    """The track the game should be playing now.

    One side effect: when a story run starts at its first beat it tells the App's player to forget the
    track it left (MusicPlayer.forget), so a replay starts its track from the top, with its notice."""
    track = _pick(app)
    if _run_starts(app, track):
        forget = getattr(getattr(app, "music", None), "forget", None)
        if callable(forget):
            forget()
    return track


def _pick(app: Any) -> str:
    scene = getattr(app, "scene", None)
    name = getattr(app, "scene_name", "")
    if _failed(scene):
        return _playable(FAILURE)
    if name in ("story", "story_flight"):
        sid = _story_id(app)
        if _lost(app, sid):
            return _playable(FAILURE)              # a crew lost: from its ending to the end of the run
        if sid in AFTER_ENDING_FAILURE and name == "story":
            ending = _at_ending(app, sid)
            if ending is None:                     # no run state: the old test, by the dialogue's knot
                knot = _knot(scene)
                ending = knot.startswith("ending") or knot == "credits"
            if ending:
                return _playable(FAILURE)          # the endings and the dedication: Drift Toward Stillness
        return _playable(STORY_TRACKS.get(sid or ""))
    return BACKGROUND


# ------------------------------------------------------------------ placement
def _logical_rect(screen_rect: pygame.Rect, k: int) -> pygame.Rect:
    x0, y0 = screen_rect.x // k, screen_rect.y // k
    x1, y1 = -(-screen_rect.right // k), -(-screen_rect.bottom // k)
    return pygame.Rect(x0, y0, max(0, x1 - x0), max(0, y1 - y0))


def now_playing_space(app: Any, lw: int, lh: int, k: int) -> tuple[pygame.Rect | None, list[pygame.Rect], int] | None:
    """Return `(bounds, avoid, clip_top)` in logical pixels for the active scene, or None to hide."""
    from game.ui import dialogue, evidence, kit, stencil, style

    scene = getattr(app, "scene", None)
    name = getattr(app, "scene_name", "")
    if scene is None:
        return None, [], 0

    if name == "controls":
        return None                             # the Controls decal sheet covers the whole window

    if name in ("menu", "stories"):
        m_ui = getattr(scene, "ui", None)
        slide = float(getattr(scene, "slide", 0.0))
        if m_ui is not None and slide < 0.95:
            off = int(getattr(m_ui, "_offset", 0))
            win = m_ui.window.move(-off, 0)
            left = max(6, win.x + 6)
            right = min(lw - 6, win.right - 6)
            if right <= left:
                return None, [], 0
            bounds = pygame.Rect(left, win.y + 6, right - left, max(0, win.h - 12))
            areas = getattr(m_ui, "_areas", ())
            avoid = [_logical_rect(a.move(-off * k, 0), k) for a in areas[4:]]
            return bounds, avoid, win.y
        return None, [], 0

    if name == "story":
        avoid: list[pygame.Rect] = []
        if getattr(scene, "card", None) is not None:
            cw = min(dialogue.CARD_W, lw - 2 * dialogue.EDGE)
            ch = min(190, lh - 2 * dialogue.EDGE)
            avoid.append(pygame.Rect((lw - cw) // 2, (lh - ch) // 2, cw, ch))
        else:
            p = getattr(scene, "player", None)
            story = getattr(scene, "story", None)
            if story is not None:
                head = story.title.upper()
                sub = p.title if p is not None and p.title and p.title.upper() != head else None
                tw = stencil.width(sub.upper(), kit.MEDIUM) if sub else 0
                chw = max(kit.text_width(head), tw) + 2 * kit.CLOCK_PAD + 2
                chh = kit.CAP + 2 * kit.CLOCK_PAD + 2 + (kit.CLOCK_GAP + kit.MEDIUM if sub else 0)
                avoid.append(pygame.Rect(dialogue.EDGE, dialogue.EDGE, chw, chh))
                shows_clock = getattr(scene, "_shows_clock", None)
                if callable(shows_clock) and shows_clock():
                    clk = scene.state.clock
                    lbl = story.clock_out_label if clk.out else story.clock_label
                    ckw, ckh = kit.clock_size(lbl, clk.readout())
                    cr = pygame.Rect(lw - dialogue.EDGE - ckw, dialogue.EDGE, ckw, ckh)
                    avoid.append(cr)
                else:
                    cr = pygame.Rect(lw - dialogue.EDGE, dialogue.EDGE, 0, kit.CAP)
                if p is not None and p.board:
                    held = [e for e in story.evidence if e in scene.state.evidence]
                    diag = ("demo" if p.demo in evidence.DEMO_PANELS
                            else "chart" if p.shown in evidence.CHARTS else None)
                    avoid.append(evidence.board_rect(
                        lw, lh, cr.bottom + 6, lh - dialogue.STRIP_H - 6, len(held), diag))
            if p is not None and p.title and p.title_age < dialogue.TITLE_STAMP_S:
                big = stencil.width(p.title.upper(), kit.LARGE) + 2 * kit.CLOCK_PAD + 4
                bh = kit.LARGE + 2 * kit.CLOCK_PAD + 4
                avoid.append(pygame.Rect((lw - big) // 2, int(lh * dialogue.TITLE_Y), big, bh))
            avoid.append(pygame.Rect(0, lh - dialogue.STRIP_H - 24, lw, dialogue.STRIP_H + 24))
        note = getattr(scene, "_note", "")
        if note and getattr(scene, "_note_age", 99.0) < 3.0:
            nw = kit.text_width(note) - 1 + 10
            avoid.append(pygame.Rect((lw - nw) // 2, dialogue.EDGE, nw, kit.CAP + 10))
        return pygame.Rect(dialogue.EDGE, dialogue.EDGE, lw - 2 * dialogue.EDGE, lh - 2 * dialogue.EDGE), avoid, 0

    if name in ("flight", "story_flight"):
        avoid = []
        hud = getattr(scene, "hud", None)
        own = getattr(getattr(app, "now_playing", None), "last_rect", None)
        if hud is not None and getattr(scene, "hud_visible", True) and getattr(scene, "_card_cover", 0.0) < 1.0:
            for r in getattr(hud, "_occ", ()):
                if own is None or r != own:
                    avoid.append(pygame.Rect(r))
        director = getattr(scene, "director", None)
        overlay = getattr(director, "_overlay", None) if director is not None else None
        if overlay is not None:
            avoid.extend(pygame.Rect(r) for r in getattr(overlay, "_taken", ()) if r.w > 0 and r.h > 0)
        rep = getattr(scene, "report", None)
        if rep is not None and getattr(rep, "showing", False) and rep.report is not None:
            kind = "crash" if rep.report.get("kind") in FAILED_KINDS else "landed"
            card_ui = rep.cards.get(kind)
            if card_ui is not None:
                baked = card_ui._cache.get(card_ui._key(rep.report, ui_size := (lw * k, lh * k)))
                if baked is None and card_ui._cache:
                    baked = next(iter(card_ui._cache.values()))
                if baked is not None:
                    cw, ch = baked.final.get_width() // baked.k, baked.final.get_height() // baked.k
                    avoid.append(pygame.Rect(baked.page_xy[0], baked.page_xy[1], cw, ch))
        e = style.HUD_EDGE
        return pygame.Rect(e, e, lw - 2 * e, lh - 2 * e), avoid, 0

    if name == "build":
        bui = getattr(scene, "builder", None) or getattr(scene, "ui", None)     # BuildScene.builder (BuilderUI)
        if bui is not None:
            m = style.WS_MARGIN
            avoid = [
                pygame.Rect(bui.sheet.rect),
                pygame.Rect(bui._sprue.rect),
                pygame.Rect(bui._mat),
                pygame.Rect(0, bui._strip_y - 2, lw, lh - bui._strip_y + 2),
            ]
            if getattr(bui, "menu_enabled", False):
                avoid.append(pygame.Rect(bui._menu.lrect))
            lr = getattr(getattr(bui, "faces", None), "label_rect", None)
            if lr is not None and lr.w > 0:
                avoid.append(pygame.Rect(lr))
            if getattr(bui, "_note_left", 0.0) > 0.0 and getattr(bui, "_note", ""):
                nw = kit.text_width(bui._note) + 12
                cx = lr.centerx if lr is not None and lr.w > 0 else lw // 2
                ny = (lr.bottom if lr is not None and lr.w > 0 else 32) + 4
                avoid.append(pygame.Rect(cx - nw // 2, ny, nw, kit.CAP + 8))
            return pygame.Rect(m, m, lw - 2 * m, lh - 2 * m), avoid, 0

    return None, [], 0


def _retire_stale(app: Any, np_ui: Any) -> None:
    """A notice for a track that has stopped (music turned off, or a track resumed unannounced took its place)
    slides away now."""
    from game.ui import now_playing

    music = getattr(app, "music", None)
    track = getattr(music, "track", None)
    if track and (np_ui.title != title_of(track) or not getattr(music, "on", True)):
        np_ui.t = max(np_ui.t, now_playing.SLIDE_S + now_playing.HOLD_S)


def hold_notice(np_ui: Any, dt: float) -> None:
    """A frame while the game is held (App.step, in place of `np_ui.update`): the notice finishes sliding in or
    out, but its time on show waits for the game, as the HUD's toasts do (Hud.settle)."""
    from game.ui import now_playing

    t = getattr(np_ui, "t", -1.0)
    if 0.0 <= t < now_playing.SLIDE_S:
        np_ui.t = min(now_playing.SLIDE_S, t + max(0.0, dt))
    elif t > now_playing.SLIDE_S + now_playing.HOLD_S:
        np_ui.update(dt)


class _NoticeRect(pygame.Rect):
    """The notice's place on the flight HUD's reserved list (Hud._reserved), marked as the notice's own."""


def _reserve_notice(app: Any, rect: pygame.Rect | None) -> None:
    """Reserve the notice's logical `rect` on a flight's HUD, so its toasts, the labels on the world and the
    pause plate keep clear of it: in place of last frame's (its place changes as the HUD round it does, gliding
    8 px a step, and every place it took would stay reserved for good where no other layer resets the list).
    None takes it away. At most one notice place is ever reserved."""
    if getattr(app, "scene_name", "") not in ("flight", "story_flight"):
        return
    hud = getattr(getattr(app, "scene", None), "hud", None)
    reserved = getattr(hud, "_reserved", None)
    if not isinstance(reserved, list):
        return
    reserved[:] = [r for r in reserved if not isinstance(r, _NoticeRect)]
    if rect is not None:
        reserved.append(_NoticeRect(rect))


def draw_now_playing(app: Any, ui: pygame.Surface) -> None:
    """Draw `app.now_playing` in the top right clear of the scene's own UI, and reserve it on the HUD."""
    from game.ui import kit

    np_ui = getattr(app, "now_playing", None)
    if np_ui is None or not np_ui.active:
        _reserve_notice(app, None)
        return
    _retire_stale(app, np_ui)
    k = kit.current_k()
    lw, lh = ui.get_width() // k, ui.get_height() // k
    space = now_playing_space(app, lw, lh, k)
    if space is None:
        np_ui.last_rect = None
        _reserve_notice(app, None)
        return
    bounds, avoid, clip_top = space
    rect = np_ui.draw(ui, bounds=bounds, avoid=avoid, clip_top=clip_top)
    _reserve_notice(app, rect)
