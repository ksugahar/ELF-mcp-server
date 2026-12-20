"""Summarize an ELF/MAGIC ``.mag`` result file (text ``BOOK MAP`` format).

Layout read here:

- ``UNIT <tag> <unit> <scale>`` lines name every result quantity and its unit.
- ``*SOL <name>`` starts a solution block (``PRE``, ``MOME``, ``FIEL`` ...).
- ``TIME <step> <t> <dt>`` starts a time step inside the block.
- After ``TIME``, a result record is ``<tag> <id> 0 <material id> 0 <values...>``:
  one value for a scalar, three for a vector. ``M3EG``/``M3GG``/``M3PG`` are the evaluation
  positions (m), not field values.
- ``BOOK END`` ends the data; the table after it is a record count.
- A ``FORT`` block (closed stress surface, one block per surface material) carries per surface
  element its centre ``M3ETG`` (m), traction ``M3ET`` (N/m**2) and area ``M1ES`` (m**2). The
  reader integrates them into force sum(T*S) and torque about the origin sum(r x T*S) per
  material, and ``surface_totals`` adds the blocks of one time step.

Element and node records (``MGR1``, ``MMB8T`` ...) are counted, not returned.
Only aggregates are returned (counts, per-material extrema and sums), never raw lines.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Iterable

_POSITION_TAGS = {"M3EG", "M3GG", "M3PG"}
# Integral quantities (force, flux, current, turns, loss): a sum per material is meaningful.
_SUMMED_PREFIXES = ("M3EF", "M3PF", "M3GF", "M1MF", "M1MA", "M1MJ", "M1EW")
_MAX_MATERIALS = 200
_SURFACE_TAGS = {"M3ETG": "r", "M3ET": "t", "M1ES": "s"}


def _num(text: str) -> float | None:
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


class _Stat:
    __slots__ = ("count", "width", "min_norm", "max_norm", "sum_norm", "total")

    def __init__(self, width: int) -> None:
        self.count = 0
        self.width = width
        self.min_norm = math.inf
        self.max_norm = 0.0
        self.sum_norm = 0.0
        self.total = [0.0] * width

    def add(self, values: list[float]) -> None:
        norm = abs(values[0]) if self.width == 1 else math.sqrt(sum(v * v for v in values))
        self.count += 1
        self.min_norm = min(self.min_norm, norm)
        self.max_norm = max(self.max_norm, norm)
        self.sum_norm += norm
        for k, value in enumerate(values):
            self.total[k] += value

    def report(self, summed: bool) -> dict[str, Any]:
        out: dict[str, Any] = {
            "count": self.count,
            "min_abs" if self.width == 1 else "min_norm": self.min_norm,
            "max_abs" if self.width == 1 else "max_norm": self.max_norm,
            "mean_abs" if self.width == 1 else "mean_norm": self.sum_norm / self.count,
        }
        if summed:
            out["sum"] = self.total[0] if self.width == 1 else list(self.total)
        return out


def summarize_mag_lines(lines: Iterable[str]) -> dict[str, Any]:
    """Summarize the lines of one ``.mag`` file."""
    units: dict[str, str] = {}
    header: dict[str, Any] = {}
    structure: dict[str, int] = {}
    steps: list[dict[str, Any]] = []
    solution = ""
    current: dict[str, dict[int, _Stat]] | None = None
    current_step: dict[str, Any] | None = None
    warnings: list[str] = []
    skipped = 0
    surface: dict[tuple[int, int], dict[str, list[float]]] = {}

    def surface_integrals() -> dict[str, Any]:
        per_mid: dict[int, dict[str, Any]] = {}
        incomplete = 0
        for (_, mid), rec in surface.items():
            if not all(k in rec for k in ("r", "t", "s")) or len(rec["r"]) != 3 or len(rec["t"]) != 3:
                incomplete += 1
                continue
            (x, y, z), (tx, ty, tz), area = rec["r"], rec["t"], rec["s"][0]
            fx, fy, fz = tx * area, ty * area, tz * area
            acc = per_mid.setdefault(mid, {"elements": 0, "area": 0.0, "force": [0.0, 0.0, 0.0],
                                           "torque": [0.0, 0.0, 0.0]})
            acc["elements"] += 1
            acc["area"] += area
            for k, v in enumerate((fx, fy, fz)):
                acc["force"][k] += v
            for k, v in enumerate((y * fz - z * fy, z * fx - x * fz, x * fy - y * fx)):
                acc["torque"][k] += v
        if incomplete:
            warnings.append(f"{incomplete} stress-surface element(s) lacked position, traction or area")
        return {str(mid): per_mid[mid] for mid in sorted(per_mid)}

    def close_step() -> None:
        if current_step is None or current is None:
            return
        quantities: dict[str, Any] = {}
        for tag, by_mid in current.items():
            summed = tag.startswith(_SUMMED_PREFIXES)
            entry: dict[str, Any] = {"unit": units.get(tag, ""), "position": tag in _POSITION_TAGS}
            mids = sorted(by_mid)
            entry["materials"] = {str(mid): by_mid[mid].report(summed) for mid in mids[:_MAX_MATERIALS]}
            if len(mids) > _MAX_MATERIALS:
                entry["materials_truncated"] = len(mids) - _MAX_MATERIALS
            quantities[tag] = entry
        current_step["quantities"] = quantities
        if surface:
            current_step["surface_integrals"] = surface_integrals()
            surface.clear()
        steps.append(current_step)

    for raw in lines:
        parts = raw.split()
        if not parts:
            continue
        tag = parts[0]
        if tag == "BOOK":
            if len(parts) > 1 and parts[1] == "END":
                break
            header["book"] = " ".join(parts[1:])
            continue
        if tag == "SOLV":
            header["solver"] = parts[1] if len(parts) > 1 else ""
            header["version"] = parts[2] if len(parts) > 2 else ""
            continue
        if tag == "UNIT" and len(parts) >= 3:
            units[parts[1]] = parts[2]
            continue
        if tag == "*SOL":
            close_step()
            current, current_step = None, None
            solution = parts[1] if len(parts) > 1 else ""
            continue
        if tag == "TIME" and len(parts) >= 3:
            close_step()
            current = {}
            current_step = {"solution": solution, "step": int(_num(parts[1]) or 0),
                            "time": _num(parts[2]), "quantities": {}}
            continue
        if current is not None and tag in _SURFACE_TAGS and len(parts) >= 6:
            values = [_num(p) for p in parts[5:]]
            ident, mid = _num(parts[1]), _num(parts[3])
            if ident is not None and mid is not None and all(v is not None for v in values):
                surface.setdefault((int(ident), int(mid)), {})[_SURFACE_TAGS[tag]] = values  # type: ignore[assignment]
        if current is not None and tag in units and len(parts) >= 6:
            values = [_num(p) for p in parts[5:]]
            mid = _num(parts[3])
            if mid is None or any(v is None for v in values) or len(values) not in (1, 3):
                skipped += 1
                continue
            stat = current.setdefault(tag, {}).setdefault(int(mid), _Stat(len(values)))
            if stat.width != len(values):
                skipped += 1
                continue
            stat.add(values)  # type: ignore[arg-type]
            continue
        if tag in units or tag.startswith("*"):
            continue
        if tag[:1].isalpha():
            structure[tag] = structure.get(tag, 0) + 1
    close_step()
    if skipped:
        warnings.append(f"skipped {skipped} malformed result record(s)")
    if not steps:
        warnings.append("no TIME step with result records found")
    totals: dict[tuple[str, int], dict[str, Any]] = {}
    for step in steps:
        for item in step.get("surface_integrals", {}).values():
            acc = totals.setdefault((step["solution"], step["step"]), {
                "solution": step["solution"], "step": step["step"], "time": step["time"],
                "elements": 0, "area": 0.0, "force": [0.0, 0.0, 0.0], "torque": [0.0, 0.0, 0.0]})
            acc["elements"] += item["elements"]
            acc["area"] += item["area"]
            for k in range(3):
                acc["force"][k] += item["force"][k]
                acc["torque"][k] += item["torque"][k]
    return {
        "schema_version": "elf-mag-summary/v1",
        "solver": header.get("solver", ""),
        "solver_version": header.get("version", ""),
        "book": header.get("book", ""),
        "units": units,
        "structure_counts": structure,
        "steps": steps,
        "surface_totals": list(totals.values()),
        "warnings": warnings,
    }


def summarize_mag_file(path: Path) -> dict[str, Any]:
    """Summarize ``path``; the file is streamed, so large results are fine."""
    with path.open(encoding="ascii", errors="replace") as handle:
        summary = summarize_mag_lines(handle)
    summary["source_file"] = path.name
    return summary
