"""Input numbers (Stage 7.5). Nothing reads the pad numbers before Stage 7.5b (game/input/pad.py, device.py).

Sticks and triggers report -1..1 (triggers 0..1); these are fractions of full travel.
"""
from __future__ import annotations

DEAD_ZONE = 0.18          # a stick nearer the middle than this is at rest (its drift never steers)
SWITCH_AXIS = 0.5         # a stick or trigger pushed past this switches the key pictures to the pad
LAUNCH_TRIGGER = 0.9      # a trigger pulled past this counts as one press ("pulled fully": RT launches)
