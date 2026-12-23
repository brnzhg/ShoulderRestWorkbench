"""Settings from workbench.toml."""

import tomllib
from functools import cache
from typing import Any

from . import paths


@cache
def settings() -> dict[str, Any]:
    return tomllib.loads((paths.root() / "workbench.toml").read_text())
