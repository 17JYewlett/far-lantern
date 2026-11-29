"""The theme-dependent layer: the hook, the discoveries and every player-facing string.

Anything that depends on the jam theme or on the chosen hook lives here, so
swapping the hook means replacing files in this folder and nothing else.

    strings.py       every sentence the player reads
    discoveries.py   dormant worlds wake when you land on them   (config.HOOK_AWAKEN)
    lantern.py       the pilot is a living flame in a jar          (config.HOOK_LANTERN)
    report.py        the flight report: cause rules, stamps, the card      (config.FLIGHT_REPORT)
    telemetry.py     what the report knows about a flight: samples, recorder, summary
    logbook.py       firsts and records across flights
    names.py         generated rocket names with a mark number
    key_words.py     key words: "{key:stage} lights the engine." said for the device in use ("Space", "Cross")
    tuning.py        the hook's and the report's numbers

A sentence names a key as a key word, {key:ACTION}; a str.format template doubles
the braces, {{key:ACTION}}, so the key word survives the format (key_words.py).

Imports allowed here: game.config, game.theme, game.visuals, sim types, and the
pure action list game/input/actions.py (key_words.py; never the rest of game/input).
Nothing in this package imports pygame, moderngl, the renderer, the UI or the
audio, so it can be tested headless. See README.md in this folder.
"""
from game.content import strings, tuning
from game.content.discoveries import Discoveries, Discovery
from game.content.lantern import LanternFlame, LanternInput, danger_score
from game.content.logbook import Logbook
from game.content.names import NameTag
from game.content.report import build_report
from game.content.telemetry import FlightRecorder, FlightSummary, Sample

__all__ = ["strings", "tuning", "Discoveries", "Discovery", "LanternFlame", "LanternInput", "danger_score",
           "NameTag", "FlightRecorder", "FlightSummary", "Logbook", "Sample", "build_report"]
