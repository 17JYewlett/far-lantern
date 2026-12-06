"""The stage a story scene plays on: the real world through the real renderer, and what is drawn on it.

    backdrop = Backdrop(app.renderer, app.size)
    backdrop.set("frost_morning", "meeting", "night")     # @backdrop PLACE TIME
    backdrop.update(dt); backdrop.draw(renderer, real_time)
    draw_boarding(pen, backdrop, story.cast, age)          # @demo boarding: the crew run aboard (boarding_crew)

A place is a mission rocket in its world (game.sim.missions.mission_world)
at a time of day (the sim's world clock), framed by the flight camera and
lit by the renderer's exposure. Frost Morning's shop and meeting are the pad
at night, framed closer and dimmer, with the Long Lantern standing there (the
rocket its story picker shows); its test pad is the Sample Kettle, the stubby
cold-soak rig, cut to when Tallow sends the apprentice up. Its pad at night,
and the shop in the afternoon of the pulled-away ending, are empty: the Long
Lantern has gone (EMPTY_AT). Red Dust's base is the lander standing at Mars's
base (at dawn, the lost ending's, it is empty); its far is the lander alone on
bare ground past the ridge, where a far landing comes down (RED_FAR_ANGLE); its
orbit is the lander sailing round Mars. The Io story's camp is its
lander standing at the survey camp on Io (Look.site), with the Mars base's
domes drawn there (Look.base; in flight, story_director.BASE_SITES); its
io_orbit is the lander sailing round Io, which swings round below it (a lap
is 110 s; at night, the lost ending's, the orbit is empty). Jupiter, 40 km
off, is never in these frames. The table is PLACES.

Marmalade, the volcano next door to the Io camp (game/scenes/eruption.py),
stands in the frame beside its domes (Look.volcano "follow"): she follows the
story clock, which the story scene hands over (Backdrop.follow): asleep with a
lazy puff, glowing in the last minute, erupting once it is out. If it runs out
while the scene shows her (a choice's @spend: the camp's `erupts`), she wakes
there and then, the backdrop shakes (SHAKE_PX, whole window pixels: only the
world moves, never the dialogue strip, which is drawn over it unmoved) and
her rumble plays; a scene that opens after 00:00 finds her erupting already.
The Io story's marmalade place is her from orbit (Look.volcano "erupting",
Look.aim): the camera on her golden fountain dome, the eruption run forward
ERUPTED_S, and the lander hanging in its orbit beside it (Look.sail False:
the picture holds still while she erupts).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from game import config
from game.render import sun_shade
from game.scenes import eruption as eruption_mod
from game.scenes import flight_view as view
from game.scenes import mars_base
from game.scenes import tuning as scene_tuning
from game.scenes.flight_camera import FlightCamera
from game.sim.missions import IO_CAMP_ANGLE, mission_world
from game.sim.system_gen import MARS_BASE_ANGLE
from game.ui import kit, portraits

RUN_PX_S = 26.0                   # boarding: logical px a second the crew run
RUN_FROM = 52                     # ... from this far left of the lander (the habitat dome's door)
RUN_STAGGER_S = 0.45
WAVE_S = 0.9                      # the last one waves first
CREW = ("RHEE", "JUNO", "PIP")
BOARDING_CREW: dict[str, tuple[str, ...]] = {    # who runs aboard in a story's boarding demo, in order
    "red_dust": CREW,                             # (a story not listed: its helmeted cast but the pilot)
}
PILOT = "YOU"                                     # the player's cast key: already aboard
RED_FAR_ANGLE = MARS_BASE_ANGLE - 0.44            # Red Dust's far place: 530 m short of the base (Mars's radius
                                                  # is 1200 m), the way the descent comes in: where far landings land
# Marmalade (the Io story's volcano) on the stage
SHAKE_PX = 12.0                   # she wakes in the scene: the backdrop shakes this many window pixels at first ...
SHAKE_S = 1.1                     # ... dying away over this long ("The ground jumps")
SHAKE_SEED = 17
RUMBLE_VOLUME = 0.9               # her rumble when she wakes in a scene (game/audio: "rumble")
ERUPTED_S = 24.0                  # a scene that opens after 00:00 (or the marmalade place): the eruption run forward
AIM_ALONG_M = -34.0               # the marmalade place's camera: this far along the ground from her (clockwise: the
AIM_UP_M = 13.0                   # side the lander hangs on), this far up (her foot clear of the strip at 1024x576),
AIM_HALF_M = 56.0                 # ... metres from the centre to the top of the frame (her whole dome in view)
AIM_LANDER = (-78.0, 40.0)        # the lander hangs in its orbit this far along from her (m) and this high (m): just
                                  # past the edge of her dome


@dataclass(frozen=True)
class Look:
    """How a backdrop place is shown: which mission rocket stands there, the framing and the light."""

    design: str                   # a game.sim.mission_designs() id: it sets the world and where the camera is
    zoom: float = 1.0             # FlightCamera.flight_zoom (bigger = closer)
    lift: float = 0.0             # share of the screen height the world is moved up (clear of the strip)
    exposure: float = 1.0         # times config.POST_EXPOSURE: indoors is a little dimmer
    rocket: bool = True           # draw the rocket (not at night on the pad: it has flown)
    landed: bool = True           # put the rocket on the pad (or the base) rather than its mission start
    site: tuple[str, float] | None = None   # landed somewhere else: (body id, world angle), e.g. Io's camp
    base: bool = False            # at `site`: the Mars base's sprite (domes, an airlock, a landing plate) under it
    volcano: str | None = None    # the story's volcano in the frame (eruption.VOLCANO_SITES): "follow" the story
                                  # clock, or "erupting" already (ERUPTED_S of it)
    aim: bool = False             # the camera on the volcano from orbit, the lander hanging beside it (AIM_*)
    sail: bool = True             # not landed: the lander sails on round its orbit (False: it holds still)


PLACES: dict[tuple[str, str], Look] = {
    ("frost_morning", "shop"): Look("long_lantern", zoom=2.0, lift=0.20, exposure=0.85),
    ("frost_morning", "test_pad"): Look("cold_soak", zoom=2.4, lift=0.20, exposure=0.9),
    ("frost_morning", "meeting"): Look("long_lantern", zoom=1.7, lift=0.20, exposure=0.8),
    ("frost_morning", "records"): Look("long_lantern", zoom=1.2, lift=0.18, exposure=0.8),
    ("frost_morning", "pad"): Look("long_lantern", zoom=1.0, lift=0.14),
    ("red_dust", "base"): Look("red_dust_lander", zoom=1.4, lift=0.18),
    ("red_dust", "far"): Look("red_dust_lander", zoom=1.4, lift=0.18, site=("mars", RED_FAR_ANGLE)),   # alone
    ("red_dust", "orbit"): Look("red_dust_lander", zoom=1.0, lift=0.10, landed=False),
    # Round Before Tea, the tutorial: the Teaspoon the player flies, on the pad (its mission starts in orbit)
    ("round_before_tea", "pad"): Look("first_flight", zoom=1.6, lift=0.16),
    ("round_before_tea", "shop"): Look("first_flight", zoom=2.6, lift=0.20, exposure=0.85),
    # The Io story: the crew lander standing at the survey camp, and sailing round Io (its mission start)
    ("io_eruption", "camp"): Look("io_lander", zoom=1.4, lift=0.18, site=("io", IO_CAMP_ANGLE), base=True,
                                  volcano="follow"),
    ("io_eruption", "io_orbit"): Look("io_lander", zoom=1.6, lift=0.10, landed=False),
    # her fire and gold, from orbit (the escape endings): the lander beside her fountain dome
    ("io_eruption", "marmalade"): Look("io_lander", landed=False, volcano="erupting", aim=True, sail=False),
}
EMPTY_AT: set[tuple[str, str, str]] = {          # (story, place, time) with no rocket: the Long Lantern has gone
    ("frost_morning", "pad", "night"),            # flown, by the night scenes on the pad (the ending, the credits)
    ("io_eruption", "io_orbit", "night"),         # Warm Ground's lost ending: Io below, and no lander in its orbit
    ("frost_morning", "shop", "afternoon"),       # lost, in the pulled-away ending (the crew are back in the shop)
    ("red_dust", "base", "dawn"),                 # Red Dust's lost ending: the lander never came back
}
DEFAULT_BACKDROP = {"frost_morning": ("pad", "dawn"), "red_dust": ("base", "day"), "round_before_tea": ("pad", "day"),
                    "io_eruption": ("camp", "day")}


# ==========================================================================
# The backdrop
# ==========================================================================
class Backdrop:
    """A still world from the real renderer: a mission rocket at a place and a time of day."""

    def __init__(self, renderer, size: tuple[int, int]) -> None:
        self.renderer = renderer
        self.size = size
        self.sprites = view.SpriteCache(renderer)
        self.key: tuple[str, str, str] | None = None
        self.world = None
        self.look = Look("long_lantern")
        self.cam = FlightCamera(size)
        self.rocket = True
        self.volcano: eruption_mod.Marmalade | None = None     # Marmalade, in a place that shows her
        self._clock = None            # a callable giving the story clock (follow); None: she keeps her stage
        self._audio = None
        self._shake = 0.0             # seconds of the waking shake left
        self._shake_rng = random.Random(SHAKE_SEED)

    def follow(self, clock, audio=None) -> None:
        """Let the volcano follow a story clock: `clock()` gives it (the story scene's run). `audio` plays her
        rumble when she wakes in the scene."""
        self._clock = clock
        self._audio = audio

    def set(self, story_id: str, place: str, time_name: str) -> None:
        key = (story_id, place, time_name)
        if key == self.key:
            return
        self.key = key
        self.look = look = PLACES.get((story_id, place), Look("long_lantern"))
        self.rocket = look.rocket and (story_id, place, time_name) not in EMPTY_AT
        world = mission_world(look.design, time_of_day=time_name)
        if look.site is not None:
            world.place_landed(*look.site)              # a site that is not the pad (Io's camp)
        elif look.landed and not world.vessel.landed:
            world.place_on_pad()                        # Red Dust's pad is the base
        for body in world.system.bodies:
            if not body.is_star and body.landable:
                self.renderer.set_terrain(body.id, body.terrain)
        self.world = world
        self.volcano = self._volcano(story_id, look, world)
        self.cam = FlightCamera(self.size)
        self.cam.flight_zoom = look.zoom
        self.cam.update(0.0, world)
        self.cam.snap()
        self.update(0.0)

    def _volcano(self, story_id: str, look: Look, world) -> "eruption_mod.Marmalade | None":
        """Marmalade for a place that shows her (Look.volcano), at her stage now; None elsewhere. With Look.aim
        the lander is moved into its orbit beside her."""
        if look.volcano is None:
            return None
        from game.content.story import stories      # the story's sites (story mode loads only when it is played)
        story = stories.find(story_id)
        m = eruption_mod.Marmalade.for_story(story_id, story.sites, world.system) if story is not None else None
        if m is None:
            return None
        m.warm()                                        # her pictures baked now, not as she wakes in the scene
        self._shake = 0.0
        if look.aim:
            along, height = AIM_LANDER
            world.place_in_orbit(m.body.id, height, angle=m.angle + along / m.body.radius)
        if look.volcano == "erupting":
            m.wake(forward_s=ERUPTED_S)
        elif self._clock is not None:
            clock = self._clock()
            m.heat = eruption_mod.heat_for(clock.left, clock.total, clock.warn_at)
            m.stage = eruption_mod.stage_for(clock.left, clock.total, clock.warn_at)
            if m.stage == "awake":                      # it ran out before this scene: she has been going a while
                m.stage = "asleep"
                m.wake(forward_s=ERUPTED_S)
        return m

    def update(self, dt: float) -> None:
        if self.world is None:
            return
        if not self.look.landed and self.look.sail and dt > 0.0:
            self.world.step(dt)                          # the lander sails on round its orbit
        self.cam.update(dt, self.world)
        c = self.cam.camera
        _, _, ux, uy = c.basis()
        px = self.look.lift * c.size[1]
        c.x -= ux * px / c.zoom
        c.y -= uy * px / c.zoom
        if self.volcano is not None:
            self._update_volcano(dt)

    def _update_volcano(self, dt: float) -> None:
        """Marmalade follows the clock; waking in the scene, the backdrop shakes and she rumbles. Aimed, the
        camera is on her."""
        m, c = self.volcano, self.cam.camera
        if self.look.aim:
            bx, by = m.body.position_at(self.world.time)
            a = m.angle + AIM_ALONG_M / m.body.radius
            r = m.ground_r + AIM_UP_M
            c.x, c.y = bx + r * math.cos(a), by + r * math.sin(a)
            c.rotation = a - math.pi * 0.5
            c.zoom = 0.5 * c.size[1] / AIM_HALF_M
        if self.look.volcano == "follow" and self._clock is not None and dt > 0.0 and m.follow(self._clock()):
            self._shake = SHAKE_S                       # "The ground jumps"
            if self._audio is not None:
                self._audio.play("rumble", RUMBLE_VOLUME)
        self._shake = max(0.0, self._shake - dt)
        m.update(dt, c.zoom)

    def shake_offset(self) -> tuple[float, float]:
        """This frame's shake of the world behind the dialogue, in whole window pixels ((0, 0) when still)."""
        if self._shake <= 0.0:
            return (0.0, 0.0)
        amp = SHAKE_PX * (self._shake / SHAKE_S) ** 2
        rng = self._shake_rng
        return (float(round(rng.uniform(-1.0, 1.0) * amp)), float(round(rng.uniform(-1.0, 1.0) * amp)))

    def to_screen(self, wx: float, wy: float) -> tuple[float, float]:
        return self.cam.camera.world_to_screen(wx, wy)

    def vessel_ground(self) -> tuple[float, float]:
        """Screen position of the rocket's foot (where the crew run to)."""
        v = self.world.vessel
        bx, by = v.body.position_at(self.world.time)
        lx, ly = v.grid_to_local(v.com_grid()[0], v.design.bounds()[1])
        return self.to_screen(bx + lx, by + ly)

    def draw(self, renderer, real_time: float) -> None:
        world = self.world
        renderer.exposure = float(config.POST_EXPOSURE) * self.look.exposure
        renderer.shake, renderer.flash = self.shake_offset(), 0.0     # still, but while Marmalade wakes
        system, t, cam = world.system, world.time, self.cam.camera
        sun = system.root.position_at(t)
        renderer.begin_frame(cam, real_time, sun)
        renderer.draw_background()
        view.draw_bodies(renderer, cam, system, t)
        occluders = [(b.position_at(t), b.radius) for b in system.bodies if not b.is_star]
        shade = max(scene_tuning.SHADE_MIN, sun_shade(view.pad_position(system, t, 4.0), sun, occluders))
        view.draw_pad(renderer, self.sprites, system, t, cam.zoom, shade)
        if self.look.base and self.look.site is not None:
            self._draw_site_base(renderer, sun, occluders)
        if self.volcano is not None:                    # behind the rocket, as in flight
            ground = self.volcano.ground_point(t)
            self.volcano.draw_cone(renderer, self.sprites, system, t,
                                   max(scene_tuning.SHADE_MIN, sun_shade(ground, sun, occluders)))
        v = world.vessel
        sprite = self.sprites.design(v.design) if self.rocket else None
        if sprite is not None:
            bx, by = v.body.position_at(t)
            anchor = v.com_grid()
            lx, ly = v.grid_to_local(*anchor)
            pos = (bx + lx, by + ly)
            w, h = sprite.size_m
            min_px = scene_tuning.VESSEL_MIN_PX[1]
            scale = 1.0 if v.landed else self.cam.icon_scale(max(w, h), min_px)
            shade = max(scene_tuning.SHADE_MIN, sun_shade(pos, sun, occluders))
            view.draw_craft(renderer, sprite, pos, v.angle, anchor, scale, shade)
        if self.volcano is not None:
            self.volcano.draw(renderer, t)

    def _draw_site_base(self, renderer, sun, occluders) -> None:
        """The base sprite standing on the ground at the look's site (as flight_view.draw_pad puts it on a pad)."""
        world = self.world
        body_id, angle = self.look.site
        body = world.system.get(body_id)
        bx, by = body.position_at(world.time)
        reach = body.surface_radius(angle)
        pos = (bx + reach * math.cos(angle), by + reach * math.sin(angle))
        cells_w, cells_h = mars_base.CELLS
        shade = max(scene_tuning.SHADE_MIN, sun_shade(pos, sun, occluders))
        renderer.draw_sprite(self.sprites.pad(True), pos, angle, (cells_w * config.CELL_M, cells_h * config.CELL_M),
                             (0.5, 0.0), shade)

    def release(self) -> None:
        self.sprites.release()


# ==========================================================================
# The boarding demo
# ==========================================================================
def boarding_crew(story_id: str | None, cast) -> tuple[str, ...]:
    """Who runs aboard: BOARDING_CREW's names for the story, else every helmeted cast member but the pilot."""
    named = BOARDING_CREW.get(story_id or "")
    if named is not None:
        return named
    return tuple(key for key, m in cast.items() if key != PILOT and getattr(m, "helmet", None) is not None)


def draw_boarding(pen: kit.Pen, backdrop: Backdrop, cast, age: float) -> None:
    """The crew run out of the habitat dome (left of the lander) and aboard; the last one waves first."""
    k = pen.k
    sx, sy = backdrop.vessel_ground()
    lx, feet = int(sx) // k, int(sy) // k
    crew = boarding_crew(backdrop.key[0] if backdrop.key else None, cast)
    for i, key in enumerate(crew):
        member = cast.get(key)
        if member is None or member.helmet is None:
            continue
        start = i * RUN_STAGGER_S + (WAVE_S if i == len(crew) - 1 else 0.0)
        run = max(0.0, age - start)
        x = lx - RUN_FROM - 8 * i + int(run * RUN_PX_S)
        if x >= lx - 3:
            continue                                  # aboard
        portraits.draw_runner(pen, x, feet, member, age + i * 0.2, waving=run <= 0.0 and age > i * 0.2)
