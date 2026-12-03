"""Machine-local settings from workbench.toml."""

import tomllib
from functools import cache
from pathlib import Path
from typing import Any

from . import paths


@cache
def settings() -> dict[str, Any]:
    return tomllib.loads((paths.root() / "workbench.toml").read_text())


def slicer_command() -> list[str]:
    return list(settings()["slicer"]["command"])


def slicer_gui_command() -> list[str]:
    return list(settings()["slicer"]["gui"])


def slicer_profiles_dir() -> Path:
    return Path(settings()["slicer"]["profiles"]).expanduser()
