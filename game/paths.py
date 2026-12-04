"""Paths for bundled read-only data and writable user data (dev and PyInstaller builds).

In a normal (unfrozen) run both are the project folder, so nothing changes. In a
PyInstaller bundle the read-only data (fonts, music, shaders, story scripts) sits
under `sys._MEIPASS`, and saves, F12 captures and crash notes go to the
platform's per-user application data folder, never inside the bundle.

Imports: the standard library only.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "Far Lantern"
APP_SLUG = "far-lantern"


def is_frozen() -> bool:
    """True when running from a PyInstaller bundle."""
    return bool(getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"))


def bundle_root() -> Path:
    """The folder holding bundled read-only assets: the project root in dev, sys._MEIPASS when frozen."""
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parents[1]


def user_data_dir() -> Path:
    """The writable folder for saves and F12 captures.

    Unfrozen: the project root, as before. Frozen: the per-user application data folder.
    """
    if not is_frozen():
        return Path(__file__).resolve().parents[1]
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIR_NAME
    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        return (Path(base) if base else Path.home() / "AppData" / "Roaming") / APP_DIR_NAME
    xdg = os.environ.get("XDG_DATA_HOME")
    return (Path(xdg) if xdg else Path.home() / ".local" / "share") / APP_SLUG


def crash_note_path(stamp: str) -> Path:
    """Where a packaged build leaves the note about a crash (main.py): `crash_<stamp>.txt` beside the saves
    and captures. Only a frozen build writes one; a run from source prints the details instead."""
    return user_data_dir() / f"crash_{stamp}.txt"


def fault_log_path() -> Path:
    """Where a packaged build's faulthandler writes if the interpreter itself falls over (main.py)."""
    return user_data_dir() / "faulthandler.log"
