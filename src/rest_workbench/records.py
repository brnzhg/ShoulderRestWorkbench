"""``[[prints]]`` records in version and material files, edited in place to keep comments."""

from collections.abc import Callable, Iterator
from pathlib import Path

import tomlkit

from . import paths
from .config import Table


def append(path: Path, record: Table) -> None:
    document = tomlkit.parse(path.read_text())
    prints = document.get("prints")
    if prints is None:
        prints = tomlkit.aot()
        document["prints"] = prints
    entry = tomlkit.table()
    for key, value in record.items():
        entry[key] = value
    prints.append(entry)
    path.write_text(tomlkit.dumps(document))


def update(path: Path, match: Callable[[Table], bool], updates: Table) -> bool:
    """Set ``updates`` on the latest record ``match`` accepts; False if none does."""
    document = tomlkit.parse(path.read_text())
    for entry in reversed(document.get("prints", [])):
        if match(dict(entry)):
            for key, value in updates.items():
                entry[key] = value
            path.write_text(tomlkit.dumps(document))
            return True
    return False


def files() -> Iterator[Path]:
    """Every file that can hold print records: versions, then materials."""
    yield from sorted(paths.versions_dir().glob("*.toml"))
    yield from sorted(paths.materials_dir().glob("*.toml"))


def update_job(job: str, updates: Table) -> Path | None:
    """Fill in the still-open record of a printer job, wherever it was recorded."""
    def started(record: Table) -> bool:
        return record.get("printer_job") == job and record.get("outcome") == "started"

    for path in files():
        if update(path, started, updates):
            return path
    return None
