"""Feel: camera shake, flash, the big title, and what each sim event looks and sounds like.

The sim only says what happened (`SimEvent`). `EventReactions` turns each
event into particles, a sound, a toast and a nudge of the camera, and passes
it to the content layer so the hook can react (a world waking, the flame
blowing out). All wording comes from game/content/strings.py.

Gentle by design: shake is a nudge, a crash is a warm poof.
"""
from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

from game import config
from game.content import Discovery, strings
from game.render import Renderer
from game.scenes import key_text, tuning
from game.sim import parts as parts_catalog
from game.sim.events import WARP_DROPS, SimEvent

if TYPE_CHECKING:
    from game.scenes.flight import FlightScene


def say(scene, topic: str, text: str, kind: str = "info", seconds: float = 3.0) -> None:
    """A toast from the flight, under a topic ("liftoff", "crash", "warp", ...).

    In free flight every topic is said. In a story flight the director
    decides (`StoryDirector.allows_toast`): the radio, the objectives and the
    hint card tell that story, so free flight's narration stays quiet and only
    the answers to the player's own key presses get through.

    Its key words ({key:ACTION}) are said for the device in use ("Space", or
    "Cross" on a PlayStation pad: game/scenes/key_text.py). A line that
    names a key asks for it now ("High enough! X now"): it is up on the frame
    it is said, never behind a plain note (`Hud.urge`, game/ui/hud_toasts.py).
    """
    if not text:
        return
    director = getattr(scene, "director", None)
    if director is not None and not director.allows_toast(topic):
        return
    urge = getattr(scene.hud, "urge", None) if "{key:" in text else None
    (urge or scene.hud.toast)(key_text.fill(getattr(scene, "app", None), text), kind, seconds)


class ScreenFeel:
    """Shake, flash and the big fading title. Call `update` then `apply` once per frame."""

    def __init__(self, seed: int = 5) -> None:
        self.trauma = 0.0             # 0..1; shake goes with its square, so small knocks stay small
        self.flash = 0.0              # 0..1
        self.rumble = 0.0             # 0..1 steady engine rumble, set by the scene every frame
        self.title = ""
        self.title_sub = ""
        self.title_alpha = 0.0
        self._title_age: float | None = None
        self._rng = random.Random(seed)
        self._offset = (0.0, 0.0)
        self.quaking = 0.0            # 0..1: the ground shaking (quake); its shake keeps its size at any zoom
        self._quake_offset = (0.0, 0.0)

    def kick(self, amount: float) -> None:
        """Add a knock (0..1)."""
        self.trauma = min(1.0, self.trauma + max(0.0, amount))

    def quake(self, amount: float) -> None:
        """Shake as the ground itself shakes (0..1): strong, slow to die away, and as strong zoomed out as
        close up (a knock's shake fades with the zoom). Warm Ground's volcano waking."""
        self.quaking = min(1.0, self.quaking + max(0.0, amount))

    def flash_to(self, amount: float) -> None:
        """Raise the screen flash to at least `amount` (0..1); it decays by itself."""
        self.flash = max(self.flash, min(1.0, amount))

    def show_title(self, text: str, sub: str = "") -> None:
        """Fade a big title in, hold it, fade it out."""
        self.title, self.title_sub = text, sub
        self._title_age = 0.0

    def update(self, dt: float) -> None:
        """Decay shake and flash, advance the title fade, pick this frame's shake offset."""
        self.trauma = max(0.0, self.trauma - tuning.SHAKE_DECAY * dt)
        self.flash = max(0.0, self.flash - tuning.FLASH_DECAY * dt)
        if self._title_age is not None:
            self._title_age += dt
            fade_in, hold, fade_out = tuning.TITLE_SECONDS
            age = self._title_age
            if age < fade_in:
                self.title_alpha = age / fade_in
            elif age < fade_in + hold:
                self.title_alpha = 1.0
            elif age < fade_in + hold + fade_out:
                self.title_alpha = 1.0 - (age - fade_in - hold) / fade_out
            else:
                self.title_alpha = 0.0
                self._title_age = None
        amp = self.trauma * self.trauma * tuning.SHAKE_MAX_PX + self.rumble * tuning.SHAKE_ENGINE_PX
        if amp > 0.01:
            self._offset = (self._rng.uniform(-1.0, 1.0) * amp, self._rng.uniform(-1.0, 1.0) * amp)
        else:
            self._offset = (0.0, 0.0)
        self._quake_offset = (0.0, 0.0)
        if self.quaking > 0.0:
            self.quaking = max(0.0, self.quaking - tuning.QUAKE_DECAY * dt)
            q = self.quaking * self.quaking * tuning.QUAKE_MAX_PX
            if q > 0.01:
                self._quake_offset = (self._rng.uniform(-1.0, 1.0) * q, self._rng.uniform(-1.0, 1.0) * q)

    def apply(self, renderer: Renderer, zoom: float) -> None:
        """Hand this frame's shake and flash to the renderer. Shake fades out as the view zooms out (a quake's
        does not)."""
        k = max(0.12, min(1.0, zoom / tuning.SHAKE_FULL_ZOOM))
        qx, qy = self._quake_offset
        renderer.shake = (self._offset[0] * k + qx, self._offset[1] * k + qy)
        renderer.flash = self.flash


class EventReactions:
    """One method per sim event kind. Unknown kinds are ignored."""

    def __init__(self, scene: "FlightScene") -> None:
        self.scene = scene
        self._woke = False            # True while handling an event that also woke a world
        self._lost: list[str] = []    # names of the parts destroyed this frame

    # ----------------------------------------------------------------- helpers
    def _burst(self, kind: str, x: float, y: float, scale: float = 1.0, *, up: float | None = None,
               moving: bool = False, grow: bool = False, tint: tuple[float, float, float] | None = None) -> None:
        """A particle burst at a point relative to the vessel's body."""
        scene = self.scene
        v = scene.world.vessel
        if grow:        # big moments stay visible when the view is zoomed out
            scale *= max(1.0, min(tuning.BURST_MAX_SCALE, scene.icon_scale * tuning.BURST_ICON_GAIN))
        vx, vy = (v.vx, v.vy) if moving else (0.0, 0.0)
        scene.particles.emit_burst(x, y, vx, vy, kind, scale, up=up, tint=tint)

    def _here(self, event: SimEvent) -> bool:
        """Did this happen on the world the vessel is at (the frame the particles live in)?"""
        return event.data.get("body", self.scene.world.vessel.body.id) == self.scene.world.vessel.body.id

    def _body_name(self, body_id: str | None) -> str:
        try:
            return self.scene.world.system.get(body_id).name if body_id else ""
        except KeyError:
            return str(body_id)

    def _dust_tint(self) -> tuple[float, float, float]:
        vis = self.scene.world.vessel.body.visual
        return tuple(0.5 * (a + b) for a, b in zip(vis.color_soil, vis.color_high))

    # ---------------------------------------------------------------- dispatch
    def handle_all(self, events: list[SimEvent]) -> None:
        """React to one frame's events. Losing several parts at once is one toast, and none at all in a crash."""
        if not events:
            return
        self._lost = []
        for event in events:
            self.handle(event)
        if self._lost and not any(e.kind == "crash" for e in events):
            if len(self._lost) == 1:
                text = strings.PART_LOST.format(part=self._lost[0])
            else:
                text = strings.PARTS_LOST.format(count=len(self._lost))
            say(self.scene, "parts", text, "warn", 3.0)
        self._lost = []

    def handle(self, event: SimEvent) -> None:
        """React to one event: the hook first, then the matching `on_<kind>` method below."""
        found = self.scene.discoveries.on_event(event)       # the hook sees every event first
        self._woke = bool(found)
        method = getattr(self, "on_" + event.kind, None)
        if method is not None:
            method(event)
        for discovery in found:
            self.announce(discovery)
        self._woke = False

    def announce(self, found: Discovery) -> None:
        """A world just woke: the hook's big moment."""
        scene = self.scene
        v = scene.world.vessel
        scene.audio.play("awaken")
        say(scene, "awaken", found.line, "discovery", 6.0)
        say(scene, "awaken", strings.awaken_progress(found.awake, found.total), "info", 6.0)
        scene.feel.show_title(found.body_name, strings.AWAKEN_TITLE_SUB)
        scene.feel.flash_to(0.12)
        scene.report.note_woke(found.body_id)         # the flight report mentions it
        scene.session.awake = scene.discoveries.to_dict()
        scene.session.save_progress()                 # a woken world stays awake across flights and boots
        if not found.echo and v.body.id == found.body_id:
            foot = v.grid_to_local(v.com_grid()[0], v.design.bounds()[1])
            self._burst("awaken", foot[0], foot[1], 1.0, up=found.angle, grow=True)

    # ------------------------------------------------------------------ flight
    def on_liftoff(self, e: SimEvent) -> None:
        """Thrust beat weight: rumble, dust off the ground, start the mission clock."""
        scene = self.scene
        v = scene.world.vessel
        scene.audio.play("launch")
        scene.feel.kick(0.35)
        say(scene, "liftoff", strings.LIFTOFF if scene.liftoffs == 0 else strings.LIFTOFF_AGAIN, "info", 2.5)
        scene.liftoffs += 1
        if scene.mission_start is None:
            scene.mission_start = e.time
        foot = v.grid_to_local(v.com_grid()[0], v.design.bounds()[1])
        self._burst("dust", foot[0], foot[1], 1.6, up=v.up_angle(), tint=self._dust_tint())

    def on_fuel_out(self, e: SimEvent) -> None:
        """The running stage is dry: three dull pops, and remind the player of Space if there is a stage left."""
        self.scene.audio.play("fuel_out")
        left = int(e.data.get("stages_left", 0))
        say(self.scene, "fuel", strings.FUEL_OUT_STAGE if left > 0 else strings.FUEL_OUT, "warn", 4.0)

    def on_staged(self, e: SimEvent) -> None:
        """A decoupler fired: a puff at the joint and a small knock."""
        scene = self.scene
        scene.audio.play("stage")
        scene.feel.kick(0.18)
        say(scene, "staged", strings.STAGED, "info", 2.0)
        if self._here(e):
            self._burst("puff", e.data["x"], e.data["y"], 1.4, moving=True)

    def on_booster_dropped(self, e: SimEvent) -> None:
        """A spent booster let go (one event per booster, one toast per pair)."""
        scene = self.scene
        scene.audio.play("booster_drop", 0.8)
        scene.feel.kick(0.10)
        if self._here(e):
            self._burst("puff", e.data["x"], e.data["y"], 1.0, moving=True)
        if e.data.get("side", 1) > 0:                 # one toast for the pair
            say(scene, "staged", strings.BOOSTERS_AWAY, "info", 2.5)

    # ------------------------------------------------- parachute, escape tower, failures
    def on_chute_open(self, e: SimEvent) -> None:
        """A canopy caught the air. Opened by C, the key's own toast said so; opened by itself, say it here
        (free flight only: the topic is not one a story lets through)."""
        scene = self.scene
        scene.audio.play("chute_open")
        scene.feel.kick(0.12)
        if e.data.get("auto", False):
            say(scene, "chute_auto", strings.CHUTE_AUTO_OPEN, "info", 2.5)

    def on_escape_fired(self, e: SimEvent) -> None:
        """The escape motor lit: a crack and a rush, a knock, and a puff where the tower is."""
        scene = self.scene
        scene.audio.play("escape_fire")
        scene.feel.kick(0.3)
        if self._here(e) and "x" in e.data:
            self._burst("puff", e.data["x"], e.data["y"], 1.0, moving=True)

    def on_escape_jettisoned(self, e: SimEvent) -> None:
        """The spent tower let go. When the pod still has a parachute to open, say that it is free now."""
        scene = self.scene
        scene.audio.play("escape_jettison")
        chute = getattr(scene.world, "chute_state", None)
        if callable(chute) and chute() in ("packed", "armed"):
            say(scene, "escape_jettisoned", strings.ESCAPE_JETTISONED, "info", 2.5)

    def on_failure(self, e: SimEvent) -> None:
        """An injected failure (a story's seal leak): the hiss that grows until the stack comes apart."""
        self.scene.audio.play("leak")

    def on_breakup(self, e: SimEvent) -> None:
        """A leaking stack came apart. The rocket's own break-up is a crash (its sound is the crash's); an
        abandoned stack's is a thud in the distance."""
        if not e.data.get("on_vessel", True):
            self.scene.audio.play("touchdown_hard", 0.6)

    def on_atmo_exit(self, e: SimEvent) -> None:
        """Out of the air. The first time, the game's title fades in."""
        scene = self.scene
        say(scene, "air", strings.ATMO_EXIT, "info", 3.0)
        if not scene.title_shown:                     # the title fades in across the curve of the world
            scene.title_shown = True
            scene.feel.show_title(strings.TITLE, strings.TITLE_SUB)

    def on_atmo_enter(self, e: SimEvent) -> None:
        """Back into the air."""
        say(self.scene, "air", strings.ATMO_ENTER, "info", 2.5)

    def on_orbit_reached(self, e: SimEvent) -> None:
        """The path closed into an orbit: a chime and a kind word."""
        scene = self.scene
        scene.audio.play("toast")
        line = strings.ORBIT_REACHED_BURNING if scene.world.vessel.throttle > 0.0 else strings.ORBIT_REACHED
        say(scene, "orbit", line.format(body=self._body_name(e.data.get("body"))), "good", 5.0)

    def on_soi_change(self, e: SimEvent) -> None:
        """A new world has the vessel: re-base the particles and say whose pull we are in."""
        scene = self.scene
        system = scene.world.system
        old, new = system.get(e.data["from"]), system.get(e.data["to"])
        # the particles live in the old body's frame: move them into the new one
        ox, oy = old.position_at(e.time)
        nx, ny = new.position_at(e.time)
        scene.particles.shift(ox - nx, oy - ny)
        scene.prime_title(new.name, strings.AWAKEN_TITLE_SUB)      # in case we land and it wakes
        if new.parent is old:
            say(scene, "soi", strings.SOI_ENTER.format(body=new.name), "discovery", 4.0)
        else:
            say(scene, "soi", strings.SOI_EXIT.format(old=old.name, body=new.name), "info", 4.0)
        scene.audio.play("toast", 0.7)

    def on_warp_dropped(self, e: SimEvent) -> None:
        """Time warp let go by itself: say why."""
        code = e.data.get("reason", "")
        text = strings.warp_dropped(code, e.data.get("message", "") or WARP_DROPS.get(code, ""))
        say(self.scene, "warp", text, "info", 2.5)

    # ------------------------------------------------------------------ ground
    def on_touchdown(self, e: SimEvent) -> None:
        """First contact with the ground: dust where it touched, a knock that grows with speed."""
        scene = self.scene
        speed = float(e.data.get("speed", 0.0))
        if self._here(e):
            self._burst("dust", e.data["x"], e.data["y"], 0.6 + min(2.0, speed * 0.25), up=e.data.get("angle"),
                        tint=self._dust_tint())
        scene.feel.kick(min(0.6, 0.06 * speed))
        if not e.data.get("safe", True):
            scene.audio.play("touchdown_hard", min(1.0, 0.4 + speed * 0.06))
            if not e.data.get("hard", False):         # nothing broke: a firm one, then
                say(scene, "touchdown", strings.HARD_TOUCHDOWN, "warn", 2.5)

    def on_landed(self, e: SimEvent) -> None:
        """At rest on the ground (the content layer may also wake the world on this event)."""
        scene = self.scene
        scene.audio.play("touchdown_soft")
        name = self._body_name(e.data.get("body"))
        if self._woke:
            return                                    # the world waking says it better
        if not e.data.get("upright", True):
            say(scene, "landed", strings.LANDED_TIPPED.format(body=name), "warn", 4.0)
        elif e.data.get("on_pad", False):
            say(scene, "landed", strings.LANDED_PAD, "good", 3.0)
        else:
            say(scene, "landed", strings.LANDED.format(body=name), "good", 4.0)

    def on_tipped_over(self, e: SimEvent) -> None:
        """Over she goes: a thump and a hint that steering can wiggle it upright."""
        scene = self.scene
        scene.audio.play("touchdown_hard", 0.7)
        scene.feel.kick(0.25)
        say(scene, "tipped", strings.TIPPED_OVER, "warn", 4.0)

    def on_part_destroyed(self, e: SimEvent) -> None:
        """A part broke off: sparks and a puff where it was (the toast comes once per frame from handle_all)."""
        scene = self.scene
        scene.audio.play("touchdown_hard", 0.8)
        scene.feel.kick(0.22)
        if self._here(e):
            self._burst("sparks", e.data["x"], e.data["y"], 1.0)
            self._burst("puff", e.data["x"], e.data["y"], 1.2)
        part = parts_catalog.CATALOG.get(e.data.get("part_id", ""))
        if part is not None:
            self._lost.append(part.name)              # announced once per frame by handle_all

    def on_crash(self, e: SimEvent) -> None:
        """The vessel is gone: a warm poof, the flame blows out, and a gentle line with a way back."""
        scene = self.scene
        scene.audio.play("crash")
        if scene.lantern is not None:
            scene.lantern.snuff()
            scene.audio.play("snuff", 0.8)
        scene.feel.kick(0.8)
        scene.feel.flash_to(0.45)
        if self._here(e):
            self._burst("explosion", e.data["x"], e.data["y"], 1.0, up=e.data.get("angle"), grow=True)
        line = strings.crash_line(e.data.get("cause", ""), self._body_name(e.data.get("body")))
        if scene.report.enabled:                      # the report card says the rest, and shows the keys
            say(scene, "crash", line, "danger", 3.0)
        else:
            say(scene, "crash", line, "danger", 6.0)
            say(scene, "crash", strings.CRASH_HINT, "info", 8.0)

    def on_debris_impact(self, e: SimEvent) -> None:
        """A dropped stage came down: dust, and sparks if it hit hard."""
        if not self._here(e):
            return
        x, y = e.data["x"], e.data["y"]
        up = math.atan2(y, x)
        speed = float(e.data.get("speed", 0.0))
        if speed > config.SIM_DEBRIS_REST_SPEED:
            self._burst("sparks", x, y, 0.8)
        self._burst("dust", x, y, 0.8 + min(1.5, speed * 0.05), up=up, tint=self._dust_tint())
