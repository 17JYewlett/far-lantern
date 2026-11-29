"""Input: one table of controls for the keyboard and the PlayStation and Xbox pads.

    actions.py    the action ids and the contexts they belong to (pure: no pygame)
    defaults.py   every action's default keys and pad buttons, the App's own reserved inputs, and the
                  map from each default key cap the player reads to the action it stands for
    bindings.py   Bindings: pressed(event, context), held(action), cap(action, device), rebind,
                  to_dict / from_dict; `of(app)` finds the run's table (app.session.bindings)
    pad.py        Pads: the PlayStation and Xbox controllers, read from controller events only
                  (app.pads; tests and tools/pad_smoke.py post synthetic ones), and the latch
    device.py     the last device used (app.tracker; app.device for the scenes) and the caps to draw
                  for it: cap(app, action), swap_caps(app, hints, context), picture(cap, device)
    tuning.py     dead zones and thresholds for the pads

The player changes the bindings on the Controls page (game/scenes/controls.py);
the session saves them in saves/controls.json (Bindings.to_dict, read back
leniently with Bindings.from_dict).

An action is a named thing the player does (`stage`, `steer_left`, `map`,
`card_again`, `story_retry`). The scenes ask "was `stage` pressed?" instead of
naming keys. Esc, F3 and F12 stay the App's keys, never actions.

Who may import what: `game/scenes` (and tools and tests) import any of it;
`game/content` imports only `actions.py`; `game/ui` never imports it (keys reach
`BuilderUI` as data, `BuilderUI.set_keys`). This file imports nothing, so
`import game.input.actions` never loads pygame.
"""
