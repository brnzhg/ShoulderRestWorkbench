"""Material profiles: what changes with the filament, kept apart from fitting the rest.

A material file, ``materials/<name>.toml``, holds:

- ``description`` and optionally ``notes``.
- ``[slicer]``: the slicer profile (``slicer/<name>.toml``) for each printable
  part: ``rest``, ``legs`` and optionally ``coupon`` (default: the rest's, so
  the coupon's cavity prints as the rest's does).
- ``[fit]``: clearances that depend on the filament, as design tables. Only
  ``[fit.legs.leg]`` (with ``[fit.legs.leg.kun]``), ``[fit.legs.cavity]`` and
  ``[fit.legs.rod_retention]`` are allowed.
- ``[coupon]``: ``wall`` (mm beyond the leg's housing guide) for fit coupons.
- ``[[prints]]``: fit-coupon prints, with feedback on how the leg, rod and
  cavity fit.

A build applies a material's fit under the version's own design: library
defaults, then the material, then the version. Versions should leave
clearances to materials. A material never switches rod retention on; the
version decides whether a rest has it, and the material only sizes it.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import paths, records, settings
from .config import Table, deep_merge, flatten

FIT_TABLES = {"leg", "cavity", "rod_retention"}
PARTS = ("rest", "legs", "coupon")
KEYS = {"description", "notes", "slicer", "fit", "coupon", "prints"}


@dataclass(frozen=True)
class Material:
    name: str
    path: Path
    data: Table

    @property
    def description(self) -> str:
        return str(self.data.get("description", ""))

    @property
    def fit(self) -> Table:
        return dict(self.data.get("fit", {}))

    @property
    def prints(self) -> list[Table]:
        return list(self.data.get("prints", []))

    @property
    def coupon_wall(self) -> float:
        return float(self.data.get("coupon", {}).get("wall", 1.0))

    def profile(self, part: str) -> str:
        """The slicer profile this material uses for a printable part."""
        slicer = self.data.get("slicer", {})
        if part == "coupon":
            return str(slicer.get("coupon", slicer.get("rest", "")))
        if part not in slicer:
            raise ValueError(f"Material {self.name!r} names no slicer profile for {part!r} in [slicer]")
        return str(slicer[part])

    def coupon_label(self) -> str:
        """The next coupon's engraving, C1, C2, ... by coupon prints recorded so far."""
        return f"C{len(self.prints) + 1}"


def _check(name: str, data: Table) -> None:
    unknown = set(data) - KEYS
    if unknown:
        raise ValueError(f"Material {name}: unknown keys {sorted(unknown)}")
    slicer = data.get("slicer", {})
    if set(slicer) - set(PARTS):
        raise ValueError(f"Material {name}: [slicer] takes {list(PARTS)}")
    fit = data.get("fit", {})
    if set(fit) - {"legs"} or set(fit.get("legs", {})) - FIT_TABLES:
        raise ValueError(
            f"Material {name}: [fit] takes only legs.leg, legs.cavity and legs.rod_retention tables"
        )
    if set(data.get("coupon", {})) - {"wall"}:
        raise ValueError(f"Material {name}: [coupon] takes only wall")


def load(name: str | None = None) -> Material:
    """A material by name; the workbench default when ``name`` is None."""
    name = name or default_name()
    path = paths.materials_dir() / f"{name}.toml"
    if not path.is_file():
        available = sorted(p.stem for p in paths.materials_dir().glob("*.toml"))
        raise ValueError(f"No material {name!r}; available: {available}")
    data = tomllib.loads(path.read_text())
    _check(name, data)
    return Material(name, path, data)


def all_materials() -> list[Material]:
    return [load(path.stem) for path in sorted(paths.materials_dir().glob("*.toml"))]


def default_name() -> str:
    name = settings.settings().get("materials", {}).get("default")
    if not name:
        raise ValueError("Set a default material in workbench.toml: [materials] default = \"...\"")
    return str(name)


def apply_fit(design: Table, fit: Table) -> Table:
    """A version's merged design with a material's fit beneath it."""
    merged = deep_merge(fit, design)
    if "rod_retention" in fit.get("legs", {}) and design.get("legs", {}).get("rod_retention", False) is False:
        merged["legs"]["rod_retention"] = False
    return merged


def fit_values(fit: Table, design: Table) -> dict[str, Any]:
    """The values in effect for every key a material's fit sets, flattened."""
    effective = flatten(design)
    return {key: effective.get(key) for key in flatten(fit) if key in effective}


def overridden(fit: Table, own_design: Table) -> list[str]:
    """Fit keys a version sets itself, so the material does not apply."""
    return sorted(set(flatten(fit)) & set(flatten(own_design)))


def record_print(name: str, record: Table) -> None:
    records.append(load(name).path, record)
