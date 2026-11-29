"""Dataclasses and small shared helpers of the Python facade."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence
import re

from .python_facade_data import (
    MOTOR_DESIGN_OBJECTIVES,
    MOTOR_TYPES,
)


@dataclass(frozen=True)
class MaterialSpec:
    name: str
    role: str
    model: str = "linear"
    mu_r: float | None = None
    conductivity_s_per_m: float | None = None
    br_t: float | None = None


@dataclass(frozen=True)
class WindingSpec:
    name: str
    phase: str
    turns: float
    current_a_peak: float = 0.0
    slot_group: str = ""


@dataclass(frozen=True)
class StudySpec:
    name: str
    observables: tuple[str, ...] = ("flux_linkage",)
    sweep_parameter: str = ""
    sweep_values: tuple[float, ...] = ()


@dataclass(frozen=True)
class MotorSpec:
    motor_type: str
    pole_pairs: int
    stator_slots: int
    rotor_topology: str
    airgap_m: float
    stack_length_m: float
    materials: tuple[MaterialSpec, ...]
    windings: tuple[WindingSpec, ...]
    studies: tuple[StudySpec, ...]


@dataclass(frozen=True)
class DeckBundle:
    case_id: str
    mai_text: str
    meg_text: str = ""
    source_public_deck_paths: tuple[str, ...] = ()
    validation_label: str = ""
    requested_observables: tuple[str, ...] = ()


@dataclass(frozen=True)
class RunRequest:
    goal: str
    run_mode: str
    deck: DeckBundle
    requested_observables: tuple[str, ...]
    timeout_seconds: int = 300
    keep_outputs: bool = True
    privacy_policy: str = "keep_raw_outputs_user_local"


@dataclass(frozen=True)
class RunResult:
    case_id: str
    status: str
    generated_files: tuple[str, ...] = ()
    parsed_observables: Mapping[str, Any] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    validation_labels: tuple[str, ...] = ()


def _issue(severity: str, field: str, message: str) -> dict[str, str]:
    return {"severity": severity, "field": field, "message": message}


def _as_sequence(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Sequence):
        return list(value)
    return [value]


def _positive_number(spec: Mapping[str, Any], field_name: str) -> bool:
    try:
        return float(spec.get(field_name, 0.0)) > 0.0
    except (TypeError, ValueError):
        return False


def _infer_motor_type(goal: str, fallback: str = "spm") -> str:
    goal_l = goal.lower()
    normalized_goal = re.sub(r"[^a-z0-9]+", "_", goal_l).strip("_")
    for name in sorted(MOTOR_TYPES, key=len, reverse=True):
        if re.search(rf"(?:^|_){re.escape(name)}(?:_|$)", normalized_goal):
            return name
    aliases = {
        "pm-assisted": "pm_assisted_synrm",
        "pm assisted": "pm_assisted_synrm",
        "pma synrm": "pm_assisted_synrm",
        "pmasynrm": "pm_assisted_synrm",
        "bldc": "bldc",
        "six-step": "bldc",
        "six step": "bldc",
        "trapezoidal": "bldc",
        "line-start": "line_start_pm",
        "line start": "line_start_pm",
        "lspm": "line_start_pm",
        "deep-bar": "deep_bar_induction",
        "deep bar": "deep_bar_induction",
        "double-cage": "deep_bar_induction",
        "double cage": "deep_bar_induction",
        "flux switching": "flux_switching_pm",
        "switched flux": "flux_switching_pm",
        "vernier": "vernier_pm",
        "flux modulation": "vernier_pm",
        "transverse flux": "transverse_flux_pm",
        "tfpm": "transverse_flux_pm",
        "slotless": "slotless_pm",
        "coreless": "slotless_pm",
        "claw pole": "claw_pole",
        "lundell": "claw_pole",
        "commutator": "commutator_dc",
        "brushed dc": "commutator_dc",
        "universal motor": "commutator_dc",
        "surface": "spm",
        "pm motor": "spm",
        "permanent magnet": "spm",
        "hairpin": "ipm",
        "buried": "ipm",
        "cage": "induction",
        "slip": "induction",
        "reluctance": "synrm",
        "switched": "srm",
    }
    for token, family in aliases.items():
        if token in goal_l:
            return family
    return fallback if fallback in MOTOR_TYPES else "spm"


def _infer_objective(goal: str, fallback: str = "torque_density") -> str:
    goal_l = goal.lower()
    if any(token in goal_l for token in ("back emf", "bemf", "emf", "voltage constant")):
        return "back_emf_target"
    if any(token in goal_l for token in ("efficiency", "loss", "map")):
        return "efficiency_map"
    if any(token in goal_l for token in ("ripple", "cogging", "noise")):
        return "ripple_reduction"
    if any(token in goal_l for token in ("magnet volume", "cost", "material", "reduce")):
        return "material_reduction"
    return fallback if fallback in MOTOR_DESIGN_OBJECTIVES else "torque_density"
