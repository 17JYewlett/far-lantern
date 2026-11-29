"""Scenes: one screen of the game each. They wire the modules together.

    base.py            the Scene contract the App calls
    menu.py            the menu ("menu", "stories"): the lid of a model-kit box, FREE FLIGHT or STORY
    session.py         what outlives a scene: the rocket, its name, the logbook (and the save files)
    build.py           the workshop, which is the launch pad
    build_edit.py      placing and removing parts with mirror symmetry (pure)
    flight.py          fly the rocket
    flight_report.py   telemetry, slow motion and the report card after a flight
    flight_camera.py   one continuous zoom from the rocket to the solar system
    flight_view.py     sprite cache, worlds, orbit circles, trajectory, labels
    flight_effects.py  shake, flash, title, and what each sim event looks and sounds like
    hud_feed.py        World -> HudState / AudioState / LanternInput / telemetry Sample
    presets.py         the --preset situations
    story.py           story mode's talking scenes ("story"): dialogue over a backdrop, the clock, the story card
    story_stage.py     the world a story scene plays over (a place at a time of day) and the boarding demo
    build_pad.py       the workshop on a pad: the stick's pointer and the buttons that stand in for the mouse
    key_text.py        key words ({key:ACTION}) in the words of the device in use, after the run's bindings
    controls.py        the Controls page ("controls"): every control in three tabs, and changing them
    controls_rows.py   which rows each Controls tab lists, in which group, and which are fixed
    tuning.py          the scenes' numbers

The App finds scenes by name in `game.app.SCENES` and imports them on first
use. See README.md here.

Nothing is imported at package level on purpose: scenes pull in pygame and
moderngl, and tools that only need `presets.PRESET_NAMES` should not pay for
the rest.
"""
