"""Slice and print built parts with the ``p1s`` command (https://github.com/brnzhg/p1s).

p1s drives Bambu Studio and the printer. This module picks the files and the
profile for a part, and ties each slice to the build it came from.
"""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import paths
from .build import Build, job_name

PARTS = {
    "rest": [("rest_stl", 1)],
    "legs": [("leg_stl", 2)],
    "coupon": [("coupon_stl", 1), ("leg_stl", 1)],
}
"""Each printable group: build files and how many copies of each go on the plate.

The coupon's build (``build_coupon``) holds its own leg, so one short print
tests the leg, rod and cavity together.
"""


def p1s(*args: str, capture: bool = False) -> subprocess.CompletedProcess[str]:
    """Run p1s; its messages go to the terminal, and with ``capture`` its output is returned."""
    try:
        return subprocess.run(
            ["p1s", *args], stdout=subprocess.PIPE if capture else None, text=True, check=False,
        )
    except FileNotFoundError as error:
        raise RuntimeError("p1s is not installed; see https://github.com/brnzhg/p1s") from error


def p1s_json(*args: str) -> dict[str, Any]:
    done = p1s(*args, "--json", capture=True)
    if done.returncode != 0:
        raise RuntimeError(f"p1s {args[0]} failed")
    result: dict[str, Any] = json.loads(done.stdout)
    return result


def profile_path(name: str) -> Path:
    path = paths.slicer_dir() / f"{name}.toml"
    if not path.is_file():
        available = sorted(p.stem for p in paths.slicer_dir().glob("*.toml"))
        raise ValueError(f"No slicer profile {name!r}; available: {available}")
    return path


@dataclass(frozen=True)
class SliceResult:
    part: str
    profile: str
    output: Path
    summary: dict[str, Any]


def slice_part(built: Build, part: str, profile: str) -> SliceResult:
    if part not in PARTS:
        raise ValueError(f"Unknown part {part!r}; choose from {sorted(PARTS)}")
    models = [str(built.file(key)) for key, copies in PARTS[part] for _ in range(copies)]
    version, material = built.manifest["version"], built.manifest["material"]["name"]
    work = built.directory / "slice" / f"{part}-{profile}"
    summary = p1s_json(
        "slice", *models, "--profile", str(profile_path(profile)),
        "--name", job_name(version, material, part), "--output", str(work),
    )
    summary |= {
        "version": version, "part": part, "material": material,
        "fingerprint": built.manifest["fingerprint"],
    }
    (work / "slice.json").write_text(json.dumps(summary, indent=2) + "\n")
    return SliceResult(part, profile, work / summary["gcode_3mf"], summary)


def latest_slice(built: Build, part: str) -> SliceResult | None:
    """The most recent slice of a part, if it matches the current build."""
    candidates = sorted(
        (built.directory / "slice").glob(f"{part}-*/slice.json"),
        key=lambda p: p.stat().st_mtime,
    )
    if not candidates:
        return None
    summary = json.loads(candidates[-1].read_text())
    if summary.get("fingerprint") != built.manifest["fingerprint"]:
        return None
    output = candidates[-1].parent / summary["gcode_3mf"]
    return SliceResult(part, summary["profile"], output, summary) if output.is_file() else None
