"""Neutral case description for ELF/MAGIC (standard library only).

The description states physical intent, not solver syntax: parts with a role and a material,
magnet directions, coil phases, which parts move, the excitation and the analysis. The writers in
``case_writers`` turn it into ``.mei`` / ``.mai`` text. ELF-mcp is distributed on its own, so this
module neither imports nor requires any other MCP package; the field names follow the common
vocabulary of neutral CAE descriptions (domain material, coil turns and current, symmetry fraction,
provenance) so a converter can be written later without changing this description.

Lengths are in the unit given by ``length_unit_m`` (0.001 = millimetres); angles are in degrees.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

SCHEMA = "elf.case-ir.v0"

_ROLES = {"iron", "magnet", "coil", "stress_surface"}
_SHAPES = {
    "cylinder": {"radius", "height", "divisions"},
    "sector": {"r_inner", "r_outer", "angle_start_deg", "angle_end_deg", "height", "divisions"},
    "tooth_coil": {
        "center_radius", "angle_deg", "inner_tangential", "inner_axial",
        "radial_thickness", "band_thickness", "corner", "divisions",
    },
    "closed_cylinder_surface": {"radius", "half_height", "divisions"},
}
# TE(WLR,SW) aligns magnets radially from an axis: 1 X, 2 Y, 3 Z, 4 origin; minus = toward it.
# A rotor turning about Z needs 3 / -3 (2 aligns from the Y axis and leaves part of a sector axial).
_MAGNET_DIRECTIONS = {"radial_out": 3, "radial_in": -3}
_PHASES = ("A", "B", "C")
_TOP = {"schema", "title", "length_unit_m", "materials", "parts", "motion", "excitation", "analysis", "provenance"}
_PART = {"name", "role", "material", "shape", "pattern", "magnet_direction", "phase", "turns", "section_divisions"}


class CaseIRError(ValueError):
    """The case description is not valid."""


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise CaseIRError(message)


def _number(value: Any, label: str, *, positive: bool = False, bound: float = 1e9) -> float:
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and abs(value) <= bound
    _need(ok, f"{label} must be a finite number")
    if positive:
        _need(value > 0, f"{label} must be positive")
    return float(value)


def _divisions(value: Any, label: str, count: int) -> list[int]:
    ok = isinstance(value, list) and len(value) == count and all(
        isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 400 for v in value
    )
    _need(ok, f"{label} must be a list of {count} integers from 1 to 400")
    return list(value)


def _unknown(keys: set[str], allowed: set[str], where: str) -> None:
    extra = sorted(keys - allowed)
    _need(not extra, f"{where}: unknown key(s) {extra}")


def _check_material(name: str, spec: Any) -> None:
    _need(isinstance(spec, dict) and spec.get("kind") in {"linear", "permanent_magnet"}, f"material {name}: kind must be linear or permanent_magnet")
    if spec["kind"] == "linear":
        _unknown(set(spec), {"kind", "mu_r"}, f"material {name}")
        _need(_number(spec.get("mu_r"), f"material {name}.mu_r", positive=True, bound=1e7) >= 1, f"material {name}.mu_r must be at least 1")
    else:
        _unknown(set(spec), {"kind", "br_T", "mu_r_recoil"}, f"material {name}")
        _number(spec.get("br_T"), f"material {name}.br_T", positive=True, bound=10)
        _need(_number(spec.get("mu_r_recoil", 1.0), f"material {name}.mu_r_recoil", positive=True, bound=100) >= 1, f"material {name}.mu_r_recoil must be at least 1")


def _check_shape(part: str, shape: Any) -> None:
    _need(isinstance(shape, dict) and shape.get("kind") in _SHAPES, f"part {part}: shape.kind must be one of {sorted(_SHAPES)}")
    kind = shape["kind"]
    _unknown(set(shape) - {"kind"}, _SHAPES[kind], f"part {part}.shape")
    numeric = {
        "cylinder": ("radius", "height"),
        "sector": ("r_inner", "r_outer", "angle_start_deg", "angle_end_deg", "height"),
        "tooth_coil": ("center_radius", "angle_deg", "inner_tangential", "inner_axial", "radial_thickness", "band_thickness", "corner"),
        "closed_cylinder_surface": ("radius", "half_height"),
    }[kind]
    for key in numeric:
        _need(key in shape, f"part {part}.shape needs {key}")
        _number(shape[key], f"part {part}.shape.{key}", positive=key not in {"angle_start_deg", "angle_end_deg", "angle_deg", "corner"})
    if kind == "sector":
        _need(shape["r_outer"] > shape["r_inner"], f"part {part}: r_outer must exceed r_inner")
        _need(shape["angle_end_deg"] > shape["angle_start_deg"], f"part {part}: angle_end_deg must exceed angle_start_deg")
        _divisions(shape.get("divisions"), f"part {part}.shape.divisions", 3)
    elif kind == "cylinder":
        _divisions(shape.get("divisions"), f"part {part}.shape.divisions", 3)
    elif kind == "tooth_coil":
        _divisions(shape.get("divisions"), f"part {part}.shape.divisions", 1)
    else:
        spec = shape.get("divisions")
        _need(isinstance(spec, dict) and set(spec) == {"around", "axial", "caps_radial"}, f"part {part}.shape.divisions needs around, axial, caps_radial")
        for key in spec:
            _divisions([spec[key]], f"part {part}.shape.divisions.{key}", 1)


def validate_case(case: Any) -> dict[str, Any]:
    """Return ``case`` if it is valid; raise ``CaseIRError`` with the first problem otherwise."""
    _need(isinstance(case, dict), "the case must be an object")
    _unknown(set(case), _TOP, "case")
    _need(case.get("schema") == SCHEMA, f"schema must be {SCHEMA}")
    _number(case.get("length_unit_m"), "length_unit_m", positive=True, bound=1000)
    materials = case.get("materials")
    _need(isinstance(materials, dict) and materials, "materials must be a non-empty object")
    for name, spec in materials.items():
        _check_material(name, spec)
    parts = case.get("parts")
    _need(isinstance(parts, list) and 1 <= len(parts) <= 64, "parts must hold 1 to 64 entries")
    names: set[str] = set()
    for part in parts:
        _need(isinstance(part, dict), "each part must be an object")
        name = part.get("name")
        _need(isinstance(name, str) and name and name not in names, "part names must be unique non-empty strings")
        names.add(name)
        _unknown(set(part), _PART, f"part {name}")
        role = part.get("role")
        _need(role in _ROLES, f"part {name}: role must be one of {sorted(_ROLES)}")
        _check_shape(name, part.get("shape"))
        kind = part["shape"]["kind"]
        _need((role == "coil") == (kind == "tooth_coil"), f"part {name}: coil parts use shape tooth_coil, and only they do")
        _need((role == "stress_surface") == (kind == "closed_cylinder_surface"), f"part {name}: stress surfaces use closed_cylinder_surface, and only they do")
        if role in {"iron", "magnet"}:
            material = part.get("material")
            _need(material in materials, f"part {name}: material {material!r} is not defined")
            _need((materials[material]["kind"] == "permanent_magnet") == (role == "magnet"), f"part {name}: a magnet needs a permanent_magnet material and iron a linear one")
        else:
            _need("material" not in part, f"part {name}: a {role} part takes no material")
        if role == "magnet":
            _need(part.get("magnet_direction") in _MAGNET_DIRECTIONS, f"part {name}: magnet_direction must be radial_out or radial_in")
        else:
            _need("magnet_direction" not in part, f"part {name}: only magnets take magnet_direction")
        if role == "coil":
            _need(part.get("phase") in _PHASES, f"part {name}: phase must be one of {list(_PHASES)}")
            turns = part.get("turns")
            _need(isinstance(turns, int) and not isinstance(turns, bool) and 1 <= turns <= 100000, f"part {name}: turns must be an integer from 1 to 100000")
            if "section_divisions" in part:
                divisions = _divisions(part["section_divisions"], f"part {name}.section_divisions", 2)
                _need(max(divisions) <= 100, f"part {name}: section_divisions must be at most 100")
        else:
            _need(not {"phase", "turns", "section_divisions"} & set(part), f"part {name}: only coils take phase, turns and section_divisions")
        pattern = part.get("pattern")
        if pattern is not None:
            _need(isinstance(pattern, dict) and set(pattern) == {"count", "angle_deg"}, f"part {name}.pattern needs count and angle_deg")
            _need(isinstance(pattern["count"], int) and not isinstance(pattern["count"], bool) and 2 <= pattern["count"] <= 360, f"part {name}.pattern.count must be an integer from 2 to 360")
            _number(pattern["angle_deg"], f"part {name}.pattern.angle_deg", positive=True, bound=360)
    motion = case.get("motion")
    if motion is not None:
        _need(isinstance(motion, dict) and set(motion) == {"axis", "origin", "moving_parts"}, "motion needs axis, origin and moving_parts")
        _need(motion["axis"] == "z", "motion.axis must be z")
        _need(isinstance(motion["origin"], list) and len(motion["origin"]) == 3, "motion.origin must hold three numbers")
        for value in motion["origin"]:
            _number(value, "motion.origin")
        _need(isinstance(motion["moving_parts"], list) and motion["moving_parts"], "motion.moving_parts must be a non-empty list")
        for ref in motion["moving_parts"]:
            _need(ref in names, f"motion.moving_parts: unknown part {ref!r}")
    excitation = case.get("excitation")
    if excitation is not None:
        _need(isinstance(excitation, dict) and excitation.get("kind") == "three_phase_synchronous", "excitation.kind must be three_phase_synchronous")
        _unknown(set(excitation), {"kind", "amp_A", "pole_pairs", "phase_deg", "sequence"}, "excitation")
        _number(excitation.get("amp_A"), "excitation.amp_A", bound=1e6)
        pairs = excitation.get("pole_pairs")
        _need(isinstance(pairs, int) and not isinstance(pairs, bool) and 1 <= pairs <= 64, "excitation.pole_pairs must be an integer from 1 to 64")
        _number(excitation.get("phase_deg"), "excitation.phase_deg", bound=3600)
        _need(excitation.get("sequence") in (1, -1), "excitation.sequence must be 1 or -1")
        _need(motion is not None, "an excitation that follows the rotor needs motion")
    analysis = case.get("analysis")
    if analysis is not None:
        _need(isinstance(analysis, dict) and analysis.get("kind") == "torque_sweep", "analysis.kind must be torque_sweep")
        _unknown(set(analysis), {"kind", "angles_deg", "stress_part", "component"}, "analysis")
        _need(motion is not None, "a torque sweep needs motion")
        stress = [p for p in parts if p["role"] == "stress_surface"]
        _need(analysis.get("stress_part") in {p["name"] for p in stress}, "analysis.stress_part must name a stress_surface part")
        angles = analysis.get("angles_deg")
        _need(isinstance(angles, dict) and set(angles) == {"start_deg", "stop_deg", "step_deg"}, "analysis.angles_deg needs start_deg, stop_deg and step_deg")
        for key in angles:
            _number(angles[key], f"analysis.angles_deg.{key}", bound=3600)
        _need(analysis.get("component", "z") in {"x", "y", "z"}, "analysis.component must be x, y or z")
    return case


def load_case(source: str) -> dict[str, Any]:
    """Parse and validate a JSON text."""
    try:
        data = json.loads(source)
    except json.JSONDecodeError as exc:
        raise CaseIRError(f"not valid JSON: {exc}") from exc
    return validate_case(data)


def example_case() -> dict[str, Any]:
    """The packaged example: an 8-pole 12-slot surface-magnet motor with three-phase tooth windings."""
    path = Path(__file__).with_name("examples") / "motor_8p12s_spm.case.json"
    return load_case(path.read_text(encoding="utf-8"))
