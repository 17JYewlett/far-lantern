"""Small JSON save files.

The game keeps very little on disk: the last rocket design and a page of
progress. Each is one JSON file in `saves/` in the project folder:

    saves/last_design.json    the rocket on the workbench, and its name
    saves/progress.json       flights flown, firsts achieved, worlds awake,
                              and the flag that says the opening has been seen

`SaveStore(directory)` reads and writes them. `SaveStore(None)` keeps
everything in memory instead, which is what screenshot runs, tests and
`--fresh` use, so they neither depend on nor disturb a player's files.

A save must never stop the game: `read` returns the default for a missing or
damaged file and `write` returns False (with the reason in `last_error`)
rather than raising.

Imports: the standard library and game.config only.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

from game import config, paths

ROOT = Path(__file__).resolve().parents[1]
ENV_DIR = "FAR_LANTERN_SAVES"       # environment variable that overrides the save folder

LAST_DESIGN = "last_design"         # file names (without .json) used by the game
PROGRESS = "progress"


def default_dir() -> Path:
    """Where saves go: $FAR_LANTERN_SAVES if set, else <project>/<config.SAVES_DIR>.

    In a PyInstaller build: the per-user application data folder (game/paths.py), never the bundle.
    """
    env = os.environ.get(ENV_DIR)
    if env:
        return Path(env).expanduser()
    if paths.is_frozen():
        return paths.user_data_dir() / config.SAVES_DIR
    return ROOT / config.SAVES_DIR


class SaveStore:
    """Named JSON documents, on disk or (with directory=None) in memory only."""

    def __init__(self, directory: str | Path | None) -> None:
        self.directory: Path | None = Path(directory).expanduser() if directory is not None else None
        self.last_error = ""
        self._memory: dict[str, dict] = {}

    @property
    def persistent(self) -> bool:
        """True if this store writes files."""
        return self.directory is not None

    def path(self, name: str) -> Path | None:
        """The file a document lives in (None for an in-memory store)."""
        return self.directory / f"{name}.json" if self.directory is not None else None

    def read(self, name: str, default: dict | None = None) -> dict | None:
        """The document called `name`, or `default` if it is missing, unreadable or not a JSON object."""
        if name in self._memory:
            return copy.deepcopy(self._memory[name])
        path = self.path(name)
        if path is None or not path.is_file():
            return default
        try:
            with path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError) as err:
            self.last_error = f"{path.name}: {err}"
            return default
        if not isinstance(data, dict):
            self.last_error = f"{path.name}: not a JSON object"
            return default
        self._memory[name] = copy.deepcopy(data)
        return data

    def write(self, name: str, data: dict) -> bool:
        """Store a document. Returns False (and sets `last_error`) if the file could not be written; a good write
        clears it."""
        self._memory[name] = copy.deepcopy(data)
        path = self.path(name)
        if path is None:
            return True
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".json.tmp")
            with tmp.open("w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, sort_keys=True)
                fh.write("\n")
            os.replace(tmp, path)               # all or nothing: a crash mid-write cannot leave half a file
            self.last_error = ""                # saving works (again)
        except (OSError, TypeError, ValueError) as err:
            self.last_error = f"{path.name}: {err}"
            return False
        return True

    def delete(self, name: str) -> None:
        """Forget a document (and remove its file, if there is one)."""
        self._memory.pop(name, None)
        path = self.path(name)
        if path is not None:
            try:
                path.unlink(missing_ok=True)
            except OSError as err:
                self.last_error = f"{path.name}: {err}"
