"""Check the procedural sound bank by numbers and pictures, and dump it for a human to hear.

    .venv/bin/python tools/audio_check.py [--out DIR] [--capture] [--sim]
    .venv/bin/python tools/audio_check.py --listen [NAME ...]

The default mode never makes a sound (SDL's dummy audio driver) and never opens
a window. It:

  1. builds the bank three times and reports the synthesis time (limit: 1 s)
  2. prints duration, peak, RMS, DC offset, largest sample step, loop seam and
     spectral balance for every clip, and checks them against limits
  3. writes every clip as a WAV, plus the orbit intervals as heard (drone +
     upper note), plus a 76 second scripted flight mixed exactly as the game
     would mix it
  4. runs the real AudioEngine on the dummy driver as a smoke test
  5. saves spectrogram montages (loops.png, oneshots.png, demo_flight.png)

The exit code is 1 if any hard check fails.

`--capture` adds an end-to-end test that takes about ten seconds of real time:
it runs the real AudioEngine with SDL's "disk" audio driver, which writes what
the mixer actually outputs to a file instead of a speaker, then checks that
recording for clipping and clicks (real_mixer_capture.wav). SDL prints two
"CRITICAL: you are using the disk driver" lines while it does so; that is expected.

`--sim` flies the real simulation (the Starter rocket, on autopilot, pad to
orbit), feeds its telemetry through the audio logic and saves sim_ascent.wav
and sim_ascent.png. `state_from_world` below is the recipe a flight scene can
copy to fill an AudioState; it uses only the frozen sim interfaces.

`--listen` is for a person: it plays the named sounds (or all of them) through
the real speakers, a few seconds per loop.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402  (importing pygame does not open an audio device or a window)

from game import theme  # noqa: E402
from game.audio import (  # noqa: E402
    EVENT_SOUNDS, SOUND_NAMES, AudioEngine, AudioState, SoundBank, analysis, build_bank, offline, tuning,
)

# --------------------------------------------------------------------------
# Limits
# --------------------------------------------------------------------------
PEAK_LIMIT = 0.98
DC_LIMIT = 0.002
EDGE_LIMIT = 0.002             # a one-shot's first and last sample
SEAM_RATIO_LIMIT = 4.0         # loop seam, compared with an ordinary sample step
BUILD_LIMIT_S = 1.0
CLICK_FLOOR = 0.02             # see analysis.find_clicks
CLICK_RATIO = 3.0

# Soft expectations: (clip, measurement, comparison, limit, what it means). A miss is a warning.
EXPECTATIONS = (
    ("engine", "below_400", ">=", 0.80, "rumble mostly below 400 Hz"),
    ("engine_hull", "below_400", ">=", 0.90, "hull version is muffled"),
    ("engine_hull", "centroid_hz", "<=", 160.0, "hull version is darker than the open-air one"),
    ("wind", "centroid_hz", ">=", 350.0, "wind sits above the rumble"),
    ("wind", "above_4k", "<=", 0.03, "wind is not hissy"),
    ("pad", "below_400", ">=", 0.85, "pad is warm"),
    ("orbit_chord", "above_4k", "<=", 0.001, "chord has no harsh top"),
    ("click", "above_4k", "<=", 0.05, "click is not piercing"),
    ("toast", "above_4k", "<=", 0.01, "ping is not piercing"),
    ("toast", "centroid_hz", "<=", 1500.0, "ping is soft"),
    ("tick", "above_4k", "<=", 0.02, "tick is not piercing"),
    ("awaken", "above_4k", "<=", 0.01, "arpeggio is warm"),
    ("touchdown_soft", "above_4k", "<=", 0.01, "landing chord is soft"),
    ("crash", "below_400", ">=", 0.70, "crash is a dull thud, not a bang"),
    ("crash", "above_4k", "<=", 0.01, "crash is not harsh"),
    ("error", "above_4k", "<=", 0.01, "error is polite"),
)


class Report:
    """Prints check results and counts the hard failures."""

    def __init__(self) -> None:
        self.failures = 0

    def verdict(self, ok: bool, text: str, hard: bool = True) -> None:
        self.failures += (not ok) and hard
        print(f"  [{'ok' if ok else ('FAIL' if hard else 'warn')}] {text}")


def write_wav(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    """Write float stereo samples as 16-bit PCM."""
    data = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(data.shape[1])
        f.setsampwidth(2)
        f.setframerate(sample_rate)
        f.writeframes(data.tobytes())


# --------------------------------------------------------------------------
# Pictures (pygame Surfaces saved as PNG; no display is created)
# --------------------------------------------------------------------------
F_LO, F_HI = 30.0, 16000.0
DB_LO, DB_HI = -84.0, -6.0          # per-bin level; 0 dB would be a full-scale sine
WAVE_H = 30                         # height of the waveform strip under each spectrogram
FREQ_MARKS = (100.0, 400.0, 1000.0, 4000.0, 10000.0)
# Level (0..1 across DB_LO..DB_HI) -> a theme colour role: quiet is space, loud is the flame's core.
RAMP_ROLES = ((0.0, "space"), (0.25, "nebula_a"), (0.5, "nebula_c"), (0.72, "flame_edge"), (0.88, "flame_mid"),
              (1.0, "flame_core"))
# Gain lanes under a flight spectrogram: two panels, each layer -> (theme colour role, line width).
WORLD_LANES = {"engine": ("flame_edge", 2), "engine_hull": ("trim_alt", 2), "wind": ("flame_calm", 2),
               "pad": ("ui_text_dim", 2)}
ORBIT_LANES = {"orbit_root": ("sun", 3), "orbit_upper_0": ("ui_danger", 2), "orbit_upper_1": ("marker_ap", 2),
               "orbit_upper_2": ("ui_warn", 2), "orbit_upper_3": ("orbit_line", 2), "orbit_upper_4": ("marker_pe", 2),
               "orbit_chord": ("ui_good", 4)}


def _freq_row(freq: float, height: int) -> int:
    return int(round((1.0 - math.log(freq / F_LO) / math.log(F_HI / F_LO)) * (height - 1)))


def spectrogram_surface(samples: np.ndarray, sample_rate: int, width: int, height: int) -> pygame.Surface:
    """A log-frequency spectrogram (time left to right, low notes at the bottom)."""
    seconds = len(samples) / sample_rate
    window = 256 if seconds < 0.15 else 1024 if seconds < 1.2 else 4096     # short sounds need time detail
    freqs, _times, db = analysis.spectrogram(samples, sample_rate, window=window, hop=window // 8)
    edges = F_LO * (F_HI / F_LO) ** (np.arange(height + 1) / height)
    bins = np.clip(np.searchsorted(freqs, edges), 1, len(freqs) - 1)
    rows = np.empty((height, db.shape[1]), dtype=np.float32)
    for r in range(height):                       # each pixel row shows the loudest bin it covers
        lo, hi = bins[r], max(bins[r] + 1, bins[r + 1])
        rows[height - 1 - r] = db[lo:hi].max(axis=0)
    cols = np.minimum((np.arange(width) * db.shape[1]) // width, db.shape[1] - 1)
    level = np.clip((rows[:, cols] - DB_LO) / (DB_HI - DB_LO), 0.0, 1.0)
    stops = np.array([s for s, _ in RAMP_ROLES])
    colours = [getattr(theme.ACTIVE, role) for _, role in RAMP_ROLES]
    rgb = np.stack([np.interp(level, stops, [c[i] for c in colours]) for i in range(3)], axis=-1).astype(np.uint8)
    return pygame.image.frombuffer(rgb.tobytes(), (width, height), "RGB").copy()


def waveform_surface(samples: np.ndarray, width: int, height: int) -> pygame.Surface:
    """The loudest sample under each pixel column on a full-scale (-1..1) axis: shows level, attack and tail."""
    surface = pygame.Surface((width, height))
    surface.fill(theme.ACTIVE.ui_panel[:3])
    mono = np.abs(samples).max(axis=1)
    edges = (np.arange(width + 1) * len(mono)) // width
    tops = np.maximum.reduceat(mono, np.minimum(edges[:-1], len(mono) - 1))
    mid = height // 2
    for x, top in enumerate(tops):
        half = int(round(float(top) * (mid - 1)))
        pygame.draw.line(surface, theme.ACTIVE.ui_accent, (x, mid - half), (x, mid + half))
    return surface


def _fonts() -> tuple[pygame.font.Font, pygame.font.Font]:
    """(title font, small font) from the theme's system-font chains, or pygame's default font."""
    pygame.font.init()
    try:
        return (pygame.font.SysFont(",".join(theme.ACTIVE.fonts_ui), 15, bold=True),
                pygame.font.SysFont(",".join(theme.ACTIVE.fonts_mono), 11))
    except Exception:
        return pygame.font.Font(None, 18), pygame.font.Font(None, 14)


def _draw_tile(surface: pygame.Surface, x: int, y: int, w: int, h: int, samples: np.ndarray, sample_rate: int,
               title: str, caption: str, fonts, seam_centre: bool = False) -> None:
    """One spectrogram with frequency marks, a waveform strip and two lines of text under it."""
    th = theme.ACTIVE
    shown = np.roll(samples, len(samples) // 2, axis=0) if seam_centre else samples
    surface.blit(spectrogram_surface(shown, sample_rate, w, h), (x, y))
    for mark in FREQ_MARKS:
        row = y + _freq_row(mark, h)
        colour = th.ui_accent if mark == 400.0 else th.body_orbit
        line = pygame.Surface((w, 1), pygame.SRCALPHA)
        line.fill((*colour, 70))
        surface.blit(line, (x, row))
        label = fonts[1].render(f"{mark / 1000:g}k" if mark >= 1000 else f"{mark:g}", True, colour)
        backing = pygame.Surface((label.get_width() + 4, label.get_height()), pygame.SRCALPHA)
        backing.fill((*th.space, 170))
        surface.blit(backing, (x + 1, row - label.get_height()))
        surface.blit(label, (x + 3, row - label.get_height()))
    if seam_centre:                               # the loop point is in the middle: a click would be a vertical line here
        pygame.draw.line(surface, th.ui_accent_alt, (x + w // 2, y), (x + w // 2, y + 5))
        pygame.draw.line(surface, th.ui_accent_alt, (x + w // 2, y + h - 6), (x + w // 2, y + h - 1))
    surface.blit(waveform_surface(shown, w, WAVE_H), (x, y + h + 2))
    pygame.draw.rect(surface, th.ui_panel_edge[:3], (x - 1, y - 1, w + 2, h + WAVE_H + 4), 1)
    surface.blit(fonts[0].render(title, True, th.ui_text), (x, y + h + WAVE_H + 8))
    for i, text in enumerate(caption.split("\n")):
        surface.blit(fonts[1].render(text, True, th.ui_text_dim), (x, y + h + WAVE_H + 28 + 14 * i))


def montage(path: Path, heading: str, tiles: list[tuple[str, str, np.ndarray, bool]], sample_rate: int,
            columns: int = 4) -> None:
    """Save a grid of spectrogram tiles. Each tile is (title, caption, samples, seam_centre)."""
    fonts = _fonts()
    w, h, gap, top = 300, 150, 22, 46
    cell_h = h + WAVE_H + 62 + gap
    rows = (len(tiles) + columns - 1) // columns
    surface = pygame.Surface((gap + columns * (w + gap), top + rows * cell_h))
    surface.fill(theme.ACTIVE.space)
    surface.blit(fonts[0].render(heading, True, theme.ACTIVE.ui_accent), (gap, 14))
    for i, (title, caption, samples, seam_centre) in enumerate(tiles):
        x = gap + (i % columns) * (w + gap)
        y = top + (i // columns) * cell_h
        _draw_tile(surface, x, y, w, h, samples, sample_rate, title, caption, fonts, seam_centre)
    pygame.image.save(surface, str(path))


def flight_picture(path: Path, heading: str, samples: np.ndarray, sample_rate: int,
                   history: list[dict[str, float]], cues: list[offline.Cue], fps: int) -> None:
    """Spectrogram of a flight with every layer's gain drawn underneath on the same time axis."""
    th = theme.ACTIVE
    fonts = _fonts()
    w, h, lane_h, gap = 1500, 300, 120, 22
    lanes_top = 40 + h + WAVE_H + 62
    surface = pygame.Surface((w + 2 * gap, lanes_top + 2 * (lane_h + 30) + 26))
    surface.fill(th.space)
    surface.blit(fonts[0].render(heading, True, th.ui_accent), (gap, 12))
    _draw_tile(surface, gap, 40, w, h, samples, sample_rate, "", "", fonts)
    seconds = len(samples) / sample_rate
    bottom = lanes_top + 2 * (lane_h + 30) - 30
    for i, cue in enumerate(cues):
        x = gap + int(cue.time / seconds * w)
        pygame.draw.line(surface, th.body_orbit, (x, 40), (x, bottom))
        surface.blit(fonts[1].render(cue.name, True, th.ui_text_dim), (x + 3, 40 + h + WAVE_H + 8 + 13 * (i % 4)))
    for panel, lanes in enumerate((WORLD_LANES, ORBIT_LANES)):
        top = lanes_top + panel * (lane_h + 30)
        pygame.draw.rect(surface, th.ui_panel_edge[:3], (gap - 1, top - 1, w + 2, lane_h + 2), 1)
        x = gap
        for name, (role, width) in lanes.items():
            if not history or name not in history[0]:
                continue
            colour = getattr(th, role)
            points = [(gap + int(i / fps / seconds * w), top + lane_h - 3 - int(g[name] * (lane_h - 8)))
                      for i, g in enumerate(history) if i % 3 == 0]
            if len(points) > 1:
                pygame.draw.lines(surface, colour, False, points, width)
            label = fonts[1].render(name, True, colour)
            surface.blit(label, (x, top + lane_h + 6))
            x += label.get_width() + 14
    for second in range(0, int(seconds) + 1, 5 if seconds > 40 else 2):
        surface.blit(fonts[1].render(f"{second}s", True, th.ui_text_dim), (gap + int(second / seconds * w), bottom + 24))
    pygame.image.save(surface, str(path))


# --------------------------------------------------------------------------
# The real simulation as the sound source (--sim)
# --------------------------------------------------------------------------
def state_from_world(world, paused: bool = False) -> AudioState:
    """Fill an AudioState from the sim. A flight scene can copy this as it is.

    Uses only the frozen interfaces in docs/ARCHITECTURE.md.
    """
    vessel = world.vessel
    body = vessel.body
    speed = vessel.speed()
    density = body.air_density(math.hypot(vessel.x, vessel.y) - body.radius)
    # What the periapsis has to clear: the atmosphere top, or the highest ground on an airless world.
    ceiling = body.atmosphere_height if body.atmosphere_density0 > 0.0 else float(body.terrain.max())
    clearance = None
    if not vessel.landed and not vessel.destroyed:
        patches = world.predict()
        if patches:
            clearance = patches[0].pe_alt - ceiling
    return AudioState.from_flight(
        throttle=vessel.throttle, air_density=density, dynamic_pressure=0.5 * density * speed * speed,
        speed=speed, altitude=vessel.altitude(), vertical_speed=vessel.vertical_speed(), landed=vessel.landed,
        periapsis_clearance=clearance, warp=world.warp, paused=paused, clearance_scale=body.radius + ceiling,
    )


def sim_flight(out: Path, bank: SoundBank) -> str:
    """Fly pad-to-orbit in the real sim and mix the sound it would make. Returns a one-line summary."""
    from game.sim.autopilot import GravityTurnAutopilot
    from game.sim.system_gen import generate_system
    from game.sim.vessel import starter_designs
    from game.sim.world import World

    fps = 60
    world = World(generate_system(), starter_designs()["Starter"])
    pilot = GravityTurnAutopilot(world, 220.0)
    states = [AudioState()] * fps                              # a second of quiet on the pad
    cues: list[offline.Cue] = []
    in_orbit, max_q = 0, 0.0
    while len(states) < 120 * fps and in_orbit < 10 * fps:     # stop ten seconds after reaching orbit
        if not getattr(pilot, "done", False):
            pilot.update(1.0 / fps)
        world.step(1.0 / fps)
        now = len(states) / fps
        for event in world.drain_events():
            name = EVENT_SOUNDS.get(event.kind) or ("toast" if event.kind == "orbit_reached" else None)
            if name:
                cues.append(offline.Cue(now, name))
        state = state_from_world(world)
        max_q = max(max_q, state.dynamic_pressure)
        states.append(state)
        in_orbit += world.situation() == "orbiting"
    seconds = len(states) / fps
    mix, history = offline.mixdown(bank, lambda t: states[min(len(states) - 1, int(round(t * fps)))], seconds, cues, fps)
    write_wav(out / "sim_ascent.wav", mix, bank.sample_rate)
    flight_picture(out / "sim_ascent.png", "The real sim on autopilot, pad to orbit, heard through the audio logic",
                   mix, bank.sample_rate, history, cues, fps)
    return (f"{seconds:.0f} s, ended {world.situation()}, peak {analysis.peak(mix):.3f}, "
            f"wind input peaked at {max_q:.2f}, chord reached {max(h['orbit_chord'] for h in history):.2f}")


# --------------------------------------------------------------------------
# The real mixer, recorded (--capture)
# --------------------------------------------------------------------------
def capture_real_mixer(out: Path) -> tuple[float, float, list[tuple[float, float, float]], float] | None:
    """Drive the real AudioEngine through SDL's disk driver, hard: instant throttle, stop_all, a master change.

    Returns (seconds recorded, peak, clicks, largest boundary kink), or None if
    the disk driver is not available.
    """
    raw_path = out / "real_mixer_capture.raw"
    raw_path.unlink(missing_ok=True)
    os.environ["SDL_AUDIODRIVER"] = "disk"
    os.environ["SDL_DISKAUDIOFILE"] = str(raw_path)
    try:
        engine = AudioEngine()
        if not engine.enabled or engine.bank is None:
            return None
        rate = engine.bank.sample_rate

        def run(seconds: float, state: AudioState, cues: tuple[tuple[float, str], ...] = ()) -> None:
            start, pending = time.perf_counter(), list(cues)
            while (elapsed := time.perf_counter() - start) < seconds:
                while pending and pending[0][0] <= elapsed:
                    engine.play(pending.pop(0)[1])
                engine.update(1.0 / 60.0, state)
                time.sleep(1.0 / 60.0)

        space = dict(air=0.0, landed=False, altitude=300.0)
        run(0.5, AudioState(), ((0.1, "click"), (0.3, "place")))
        run(1.5, AudioState(throttle=1.0, landed=False), ((0.0, "launch"),))                 # instant full throttle
        run(1.0, AudioState(throttle=1.0, air=0.05, dynamic_pressure=0.6, landed=False, altitude=200.0))
        run(1.2, AudioState(periapsis_clearance=-900.0, **space), ((0.0, "stage"),))         # engine cut, first interval
        run(1.2, AudioState(periapsis_clearance=-100.0, **space))                            # the interval moves
        run(1.6, AudioState(periapsis_clearance=50.0, **space), ((0.5, "toast"),))           # it resolves
        run(0.5, AudioState(periapsis_clearance=50.0, paused=True, **space))                 # pause ducks
        engine.stop_all()                                                                    # a scene change...
        run(0.6, AudioState(throttle=1.0, landed=False))                                     # ...straight into a burn
        engine.set_master(0.3)
        run(0.4, AudioState(throttle=1.0, landed=False), ((0.0, "crash"),))
        engine.stop_all()
        time.sleep(tuning.STOP_FADE_MS / 1000.0 + 0.15)
        engine.shutdown()
    finally:
        os.environ["SDL_AUDIODRIVER"] = "dummy"
        os.environ.pop("SDL_DISKAUDIOFILE", None)
    raw = np.fromfile(raw_path, dtype="<i2")
    raw_path.unlink(missing_ok=True)
    samples = raw[: len(raw) // 2 * 2].reshape(-1, 2).astype(np.float32) / 32768.0
    write_wav(out / "real_mixer_capture.wav", samples, rate)
    clicks, largest = analysis.find_clicks(samples, rate, tuning.BUFFER, CLICK_FLOOR, CLICK_RATIO)
    return len(samples) / rate, analysis.peak(samples), clicks, largest


# --------------------------------------------------------------------------
# The check
# --------------------------------------------------------------------------
def check_bank(report: Report) -> tuple[SoundBank, dict[str, analysis.ClipStats]]:
    """Build the bank, print the table and judge every clip."""
    builds = [build_bank() for _ in range(3)]
    bank = builds[-1]
    times = [b.build_seconds for b in builds]
    print(f"Synthesis: first {times[0] * 1000:.0f} ms, best {min(times) * 1000:.0f} ms, "
          f"{len(bank.clips)} clips at {bank.sample_rate} Hz")
    report.verdict(max(times) < BUILD_LIMIT_S,
                   f"every build under {BUILD_LIMIT_S:.0f} s (slowest {max(times) * 1000:.0f} ms)")
    same = all(np.array_equal(builds[0].clips[n].samples, bank.clips[n].samples) for n in bank.clips)
    report.verdict(same, "the bank is deterministic (two builds are bit-identical)")

    stats = {name: analysis.measure(clip) for name, clip in bank.clips.items()}
    print(f"\n{'name':16s} {'kind':5s} {'dur s':>6s} {'peak':>6s} {'rms':>7s} {'dc':>8s} {'step':>6s} "
          f"{'seam':>8s} {'ratio':>6s} {'edge':>7s} {'centr':>6s} {'<400':>5s} {'>4k':>6s}")
    for s in stats.values():
        seam = f"{s.seam_jump:8.5f} {s.seam_ratio:6.2f}" if s.loop else f"{'-':>8s} {'-':>6s}"
        edge = f"{'-':>7s}" if s.loop else f"{s.edge:7.5f}"
        print(f"{s.name:16s} {'loop' if s.loop else 'shot':5s} {s.duration:6.2f} {s.peak:6.3f} {s.rms:7.4f} {s.dc:8.5f} "
              f"{s.max_step:6.3f} {seam} {edge} {s.centroid_hz:6.0f} {s.below_400 * 100:4.0f}% {s.above_4k * 100:5.2f}%")

    print("\nLimits:")
    report.verdict(all(s.peak <= PEAK_LIMIT for s in stats.values()), f"no clip peaks above {PEAK_LIMIT}")
    report.verdict(all(s.dc <= DC_LIMIT for s in stats.values()), f"no DC offset above {DC_LIMIT}")
    report.verdict(all(s.seam_ratio <= SEAM_RATIO_LIMIT for s in stats.values() if s.loop),
                   f"every loop seam is an ordinary sample step (ratio <= {SEAM_RATIO_LIMIT})")
    report.verdict(all(s.edge <= EDGE_LIMIT for s in stats.values() if not s.loop), "every one-shot starts and ends at zero")
    report.verdict(set(SOUND_NAMES) <= set(bank.clips) and set(tuning.LAYERS) <= set(bank.clips), "every named sound exists")
    print("Spectral balance:")
    for name, field, op, limit, meaning in EXPECTATIONS:
        value = getattr(stats[name], field)
        ok = value >= limit if op == ">=" else value <= limit
        report.verdict(ok, f"{name}.{field} = {value:.3g} (want {op} {limit:g}): {meaning}", hard=False)
    return bank, stats


def check_engine(report: Report) -> None:
    """Run the real AudioEngine on the dummy driver: it must start, stay clean and be cheap."""
    engine = AudioEngine()
    space = dict(air=0.0, landed=False, altitude=250.0)
    states = [AudioState(), AudioState(throttle=1.0, landed=False),
              AudioState(throttle=0.5, periapsis_clearance=-300.0, **space),
              AudioState(periapsis_clearance=30.0, warp=100.0, **space), AudioState(paused=True)]
    start = time.perf_counter()
    for i in range(300):
        engine.update(1.0 / 60.0, states[(i // 60) % len(states)])
    per_frame = (time.perf_counter() - start) / 300.0
    for name in (*SOUND_NAMES, "no_such_sound"):
        engine.play(name)
    engine.set_master(0.3)
    engine.stop_all()
    print(f"\nEngine on the dummy driver: enabled={engine.enabled}, synthesis {engine.build_seconds * 1000:.0f} ms, "
          f"update() {per_frame * 1e6:.0f} us per frame")
    report.verdict(engine.enabled and not engine.last_error, f"AudioEngine ran cleanly {engine.last_error}")
    engine.shutdown()
    silent = AudioEngine(enabled=False)
    silent.update(0.016, AudioState())
    silent.play("click")
    silent.set_master(1.0)
    silent.stop_all()
    report.verdict(not silent.enabled, "AudioEngine(enabled=False) is a no-op")


def check(out: Path, capture: bool = False, sim: bool = False) -> int:
    """The silent, automatic check. Returns the number of hard failures."""
    os.environ["SDL_AUDIODRIVER"] = "dummy"       # read by SDL when the mixer opens, not when pygame is imported
    out.mkdir(parents=True, exist_ok=True)
    report = Report()
    bank, stats = check_bank(report)
    sr = bank.sample_rate

    for name, clip in bank.clips.items():
        write_wav(out / f"{name}.wav", clip.samples, sr)
    root = bank.clips["orbit_root"].samples
    dyads = [root + bank.clips[name].samples for name in tuning.ORBIT_UPPER_LAYERS]      # the intervals as heard
    for i, (label, _ratio) in enumerate(tuning.ORBIT_INTERVALS):
        write_wav(out / f"orbit_interval_{i}_{label.replace(' ', '_')}.wav", dyads[i], sr)

    script, cues, seconds = offline.demo_flight()
    mix, history = offline.mixdown(bank, script, seconds, cues)
    write_wav(out / "demo_flight.wav", mix, sr)
    mix_peak = analysis.peak(mix)
    print(f"\nScripted flight ({seconds:.0f} s at master {tuning.MASTER_VOLUME}): peak {mix_peak:.3f}, "
          f"rms {analysis.rms(mix):.4f}, dc {analysis.dc_offset(mix):.5f}, largest step {analysis.max_step(mix):.3f}")
    report.verdict(mix_peak <= PEAK_LIMIT, f"the mix never clips (peak {mix_peak:.3f})")

    check_engine(report)

    if sim:
        try:
            print(f"\nReal sim ascent: {sim_flight(out, bank)}")
        except Exception as exc:                  # the sim belongs to another module and may be mid-change
            report.verdict(False, f"could not fly the sim: {exc!r}", hard=False)

    if capture:
        result = capture_real_mixer(out)
        if result is None:
            report.verdict(False, "SDL's disk audio driver is not available here, so the real mixer was not recorded",
                           hard=False)
        else:
            recorded, cap_peak, clicks, largest = result
            print(f"\nReal mixer output, recorded through SDL's disk driver: {recorded:.1f} s, peak {cap_peak:.3f}, "
                  f"largest volume-step kink {largest:.4f}")
            report.verdict(recorded > 5.0, "the recording has sound in it")
            report.verdict(cap_peak <= PEAK_LIMIT, "the real mixer output does not clip")
            report.verdict(not clicks, "no clicks where the volume changes" + "".join(
                f"; {size:.3f} at {when:.2f} s (x{ratio:.0f})" for when, size, ratio in clicks[:5]))

    def caption(s: analysis.ClipStats) -> str:
        tail = f"seam x{s.seam_ratio:.1f}" if s.loop else f"{s.duration:.2f} s"
        return (f"peak {s.peak:.2f}  rms {s.rms:.3f}  {tail}\n"
                f"centroid {s.centroid_hz:.0f} Hz  <400 Hz {s.below_400 * 100:.0f}%  >4 kHz {s.above_4k * 100:.1f}%")

    loop_tiles = [(n, caption(stats[n]), bank.clips[n].samples, True) for n in tuning.LAYERS]
    for i in (0, len(dyads) - 1):
        loop_tiles.append((f"interval {i}: {tuning.ORBIT_INTERVALS[i][0]}", "drone + upper note, as heard", dyads[i], True))
    montage(out / "loops.png", "Continuous layers. The loop point is at the centre of each tile (marked); "
            "a click would show as a vertical line.", loop_tiles, sr)
    shot_tiles = [(c.name, caption(stats[c.name]), c.samples, False) for c in bank.one_shots()]
    montage(out / "oneshots.png", "One-shots. Each tile is the whole sound; the strip underneath is the waveform "
            "on a full-scale axis.", shot_tiles, sr)
    flight_picture(out / "demo_flight.png", "Scripted flight, mixed as the game mixes it (time runs left to right)",
                   mix, sr, history, cues, 60)
    print(f"\nWrote WAVs and PNGs to {out}")
    print(f"FAILED: {report.failures} hard check(s)" if report.failures else "All hard checks passed.")
    return report.failures


def listen(names: list[str]) -> int:
    """Play sounds through the real audio device, for a human."""
    engine = AudioEngine()
    if not engine.enabled or engine.bank is None:
        print(f"No audio device: {engine.last_error}")
        return 1
    channel = pygame.mixer.Channel(len(tuning.LAYERS))        # the first one-shot channel
    for name in names or list(engine.bank.clips):
        clip = engine.bank.clips.get(name)
        if clip is None:
            print(f"unknown sound {name!r}")
            continue
        print(f"{name} ({'loop, 6 s' if clip.loop else f'{clip.duration:.2f} s'})")
        sound = pygame.mixer.Sound(buffer=(np.clip(clip.samples, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
        channel.set_volume(engine.master)
        if clip.loop:
            channel.play(sound, loops=-1, fade_ms=300)
            time.sleep(6.0)
            channel.fadeout(400)
            time.sleep(0.6)
        else:
            channel.play(sound)
            time.sleep(clip.duration + 0.4)
    engine.shutdown()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()) / "far_lantern_audio_check",
                        help="folder for the WAVs and PNGs")
    parser.add_argument("--capture", action="store_true",
                        help="also record ten seconds of the real mixer (SDL disk driver) and check it for clicks")
    parser.add_argument("--sim", action="store_true",
                        help="also fly the real sim to orbit on autopilot and mix the sound it would make")
    parser.add_argument("--listen", nargs="*", metavar="NAME", default=None,
                        help="play these sounds (or all) through the speakers instead of checking")
    args = parser.parse_args()
    if args.listen is not None:
        return listen(args.listen)
    return 1 if check(args.out, args.capture, args.sim) else 0


if __name__ == "__main__":
    sys.exit(main())
