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
    tuning.py        the hook's and the report's numbers

Imports allowed here: game.config, game.theme, game.visuals and sim types.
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
