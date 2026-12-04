"""A crash leaves a note (main.py, game/paths.py): a packaged build writes crash_<time>.txt beside its saves and
says so in a box; a run from source prints it and writes nothing; a scripted run lets the error through. The
game never runs here: game.app.run is replaced, and the box is caught."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

import game.app as app_mod
import main
from game import paths
from game.content import strings

ROOT = Path(__file__).resolve().parents[1]


class Boom(RuntimeError):
    pass


@pytest.fixture
def boxes(monkeypatch):
    """Catch the message box (never shown in a test) and keep faulthandler as pytest set it."""
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(main, "_FAULT_LOG", None)
    import faulthandler
    monkeypatch.setattr(faulthandler, "enable", lambda *a, **k: shown.append(("faulthandler", "")))
    import pygame
    monkeypatch.setattr(pygame.display, "message_box", lambda title, body=None, **k: shown.append((title, body)))
    yield shown
    if main._FAULT_LOG is not None:
        main._FAULT_LOG.close()


@pytest.fixture
def frozen(monkeypatch, tmp_path):
    """A pretend PyInstaller build whose home folder is a scratch folder."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(ROOT), raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    assert paths.is_frozen()
    return tmp_path


def raising(err: Exception):
    def run(options):
        raise err
    return run


def test_a_packaged_build_leaves_a_note_and_says_where(monkeypatch, boxes, frozen):
    err = Boom("the lantern went out")
    err.add_note("Far Lantern: in the scene 'flight' after 12 frames")
    monkeypatch.setattr(app_mod, "run", raising(err))
    before = set(ROOT.iterdir())
    assert main.main([]) == 1
    notes = list(frozen.rglob("crash_*.txt"))
    assert len(notes) == 1 and notes[0].parent == paths.user_data_dir()
    text = notes[0].read_text(encoding="utf-8")
    assert "Boom: the lantern went out" in text and "Traceback" in text
    assert "in the scene 'flight'" in text and "Computer:" in text and "Options:" in text
    titles = [t for t, _ in boxes if t != "faulthandler"]
    assert titles == [strings.CRASH_TITLE]
    body = next(b for t, b in boxes if t == strings.CRASH_TITLE)
    assert body.startswith(strings.CRASH_BODY) and str(notes[0]) in body
    assert ("faulthandler", "") in boxes                       # the low-level log is on in a packaged build
    assert set(ROOT.iterdir()) == before                       # nothing written into the project


def test_no_opengl_says_so(monkeypatch, boxes, frozen):
    monkeypatch.setattr(app_mod, "run", raising(app_mod.NoOpenGL("could not open an OpenGL 3.3 window")))
    assert main.main([]) == 1
    body = next(b for t, b in boxes if t == strings.CRASH_TITLE)
    assert body.startswith(strings.CRASH_NO_GL)


def test_from_source_it_prints_and_writes_nothing(monkeypatch, boxes, capsys, tmp_path):
    monkeypatch.setattr(app_mod, "run", raising(Boom("from source")))
    monkeypatch.setenv("HOME", str(tmp_path))
    before = set(ROOT.iterdir())
    assert main.main([]) == 1
    assert "Boom: from source" in capsys.readouterr().err
    body = next(b for t, b in boxes if t == strings.CRASH_TITLE)
    assert body.endswith(strings.CRASH_NOTE_TERMINAL)
    assert not list(tmp_path.rglob("crash_*.txt")) and set(ROOT.iterdir()) == before
    assert ("faulthandler", "") not in boxes


def test_a_scripted_run_lets_the_error_through(monkeypatch, boxes, frozen):
    monkeypatch.setattr(app_mod, "run", raising(Boom("in a tool")))
    with pytest.raises(Boom):
        main.main(["--frames", "5", "--hidden"])
    assert not [t for t, _ in boxes if t != "faulthandler"] and not list(frozen.rglob("crash_*.txt"))


def test_a_bad_flag_is_still_a_usage_error_and_the_game_never_starts(monkeypatch, boxes):
    started = []
    monkeypatch.setattr(app_mod, "run", lambda options: started.append(options) or 0)
    for argv in (["--design", "Nope"], ["--scene", "story_flight"]):
        with pytest.raises(SystemExit) as stop:
            main.main(argv)
        assert stop.value.code == 2
    assert not started and not [t for t, _ in boxes if t != "faulthandler"]
    assert main.main(["--design", "explorer"]) == 0 and started[-1].design == "explorer"   # any case


def test_a_value_error_in_the_first_frame_of_a_packaged_build_is_a_crash(monkeypatch, boxes, frozen):
    """A ValueError before the first frame (in App() or a numpy shape in the first draw) is no bad flag: the
    flags were all checked before the game started, so it leaves a note and a box like any crash."""
    err = ValueError("operands could not be broadcast together with shapes (3,) (4,)")
    err.add_note("Far Lantern: in the scene '(none yet)' after 0 frames")
    monkeypatch.setattr(app_mod, "run", raising(err))
    assert main.main([]) == 1
    notes = list(frozen.rglob("crash_*.txt"))
    assert len(notes) == 1 and "ValueError: operands could not be broadcast" in notes[0].read_text("utf-8")
    assert [t for t, _ in boxes if t != "faulthandler"] == [strings.CRASH_TITLE]


def test_a_value_error_in_a_scripted_run_goes_through_with_its_traceback(monkeypatch, boxes):
    monkeypatch.setattr(app_mod, "run", raising(ValueError("a value went wrong")))
    with pytest.raises(ValueError):
        main.main(["--frames", "5", "--hidden"])
    assert not [t for t, _ in boxes if t != "faulthandler"]


def test_the_crash_note_path_sits_beside_the_saves(frozen):
    path = paths.crash_note_path("20261203_101500")
    assert path.name == "crash_20261203_101500.txt" and path.parent == paths.user_data_dir()
    assert paths.fault_log_path().parent == paths.user_data_dir()
