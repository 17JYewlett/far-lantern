"""The App's plumbing, headless: scene changes free the old scene, the window follows config.HIGH_DPI,
and the renderer showcase writes where the other tools do. No window is opened.
"""
from __future__ import annotations

import gc
import importlib.util
import sys
import tempfile
import weakref
from pathlib import Path
from types import SimpleNamespace

import pytest

import game.app as app_mod

ROOT = Path(__file__).resolve().parents[1]


class _Loopy:
    """A scene whose helper points back at it, as FlightScene's reactions, controls and report do."""

    def enter(self, app, **kwargs) -> None:
        self.helper = SimpleNamespace(scene=self)

    def exit(self) -> None:
        pass


def test_switch_frees_the_scene_it_left():
    app = app_mod.App.__new__(app_mod.App)       # no window: only what switch() touches
    app.scene = None
    app.scene_name = ""
    app._scene_class = lambda name: _Loopy
    app._notify = lambda text, kind="info": None
    was_enabled = gc.isenabled()
    gc.disable()                                   # only switch()'s own collection may free it
    try:
        app.switch("flight")
        old = weakref.ref(app.scene)
        app.switch("flight")
        assert old() is None
        assert isinstance(app.scene, _Loopy)
    finally:
        if was_enabled:
            gc.enable()


def test_window_follows_config_high_dpi(monkeypatch):
    seen: dict = {}

    class Stop(Exception):
        pass

    def fake_create_window(size, title, **kwargs):
        seen.update(kwargs)
        raise Stop

    monkeypatch.setattr(app_mod.pygame, "init", lambda: (0, 0))
    monkeypatch.setattr(app_mod, "create_window", fake_create_window)
    with pytest.raises(Stop):
        app_mod.App(app_mod.AppOptions(hidden=True, frames=1, audio=False))
    # None means "use config.HIGH_DPI" (game/render/window.py); a hard-coded False made the switch dead
    assert seen.get("high_dpi") is None
    assert seen.get("hidden") is True


def test_render_showcase_writes_to_the_shared_temp_folder(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("render_showcase", ROOT / "tools" / "render_showcase.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "render_showcase", mod)
    spec.loader.exec_module(mod)
    monkeypatch.delenv("FAR_LANTERN_RENDER_OUT", raising=False)
    assert mod.default_out() == Path(tempfile.gettempdir()) / "far_lantern" / "build" / "render"
    monkeypatch.setenv("FAR_LANTERN_RENDER_OUT", str(tmp_path))
    assert mod.default_out() == tmp_path
