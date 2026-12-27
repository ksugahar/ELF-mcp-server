"""Machine-level plans: dq, windings, demagnetization, templates and hand-offs."""

from __future__ import annotations

from math import atan2, cos, degrees, gcd, hypot, pi, radians, sin
from typing import Any, Mapping, Sequence
from .guards import positive_float

from .python_facade_base import (
    _infer_motor_type,
)
from .python_facade_data import (
    MOTOR_DEFAULT_OBSERVABLES,
    MOTOR_DESIGN_VARIABLES,
    MOTOR_TYPES,
    OBSERVABLE_MARKERS,
    PM_MOTOR_TYPES,
    STUDY_TYPES,
)
from .python_facade_design import (
    build_meg_generation_plan,
)


def build_motor_observable_contract(
    motor_type: str = "spm",
    study: str = "static_flux_linkage",
) -> dict[str, Any]:
    """Map a motor study to observables, ELF markers, parser keys, and validation."""
    family = _infer_motor_type(motor_type, "spm")
    study_name = study.strip().lower() or "static_flux_linkage"
    if study_name not in STUDY_TYPES:
        study_name = "static_flux_linkage"
    if study_name == "back_emf_speed_sweep":
        observables = ("flux_linkage", "back_emf_constant")
        validation = (
            "flux sign",
            "flux_linkage_back_emf_derivative_gate before Ke export",
            "phase symmetry",
        )
        age_targets = ("back_emf", "airgap_harmonics", "flux_linkage_back_emf_derivative_gate")
    elif study_name == "static_torque_angle":
        observables = ("torque", "torque_ripple", "flux_linkage")
        validation = ("torque sign", "periodicity", "co-energy trend")
        age_targets = ("torque", "airgap_harmonics")
    elif study_name == "dq_inductance":
        observables = ("ld_lq", "flux_linkage", "torque")
        validation = ("current perturbation linearity", "Ld/Lq ordering", "MTPA trend")
        age_targets = ("dq_inductance", "mtpa")
    elif study_name == "force_gap_sweep":
        observables = ("force", "field_probe", "convergence_status")
        validation = (
            "force sign",
            "axis/component mapping",
            "force quantity dimension declared before comparison",
            "gap monotonicity",
            "dipole-limit F*s^4 scaling when applicable",
        )
        age_targets = ("magnet_force", "bem_scalar_potential", "coaxial_pm_force_gap_sweep")
    elif study_name == "induction_slip_loss":
        observables = ("torque", "loss_proxy", "field_probe")
        validation = ("slip monotonicity near zero", "loss nonnegative", "frequency trend")
        age_targets = ("induction_slip", "eddy_current")
    elif study_name == "ac_loss_frequency_sweep":
        observables = ("loss_proxy", "field_probe")
        validation = ("frequency trend", "loss nonnegative", "material conductivity trend")
        age_targets = ("eddy_current", "loss")
    else:
        observables = MOTOR_DEFAULT_OBSERVABLES.get(family, MOTOR_DEFAULT_OBSERVABLES["spm"])
        validation = (
            "observable present",
            "sign/scale plausible",
            "mutual-flux sign and current-scaling gate",
            "no convergence warnings",
        )
        age_targets = ("airgap_field",)
    force_result_contract = None
    if "force" in observables:
        force_result_contract = {
            "schema_version": "elf-python-force-observable-package-contract/v1",
            "required_metadata": [
                "case_id",
                "result_set_id",
                "run_artifact_id",
                "result_revision_id",
                "observable_id",
                "operating_point_id",
                "source_function",
                "quantity_dimension",
                "force_unit",
                "component_frame",
                "sign_convention",
            ],
            "allowed_quantity_dimensions": [
                "2d_per_length",
                "3d_total",
            ],
            "allowed_force_units": [
                "N/m",
                "N",
            ],
            "per_length_parser_keys": [
                "force_x_n_per_m",
                "force_y_n_per_m",
                "force_z_n_per_m",
                "radial_force_n_per_m",
            ],
            "total_force_parser_keys": [
                "force_x_n",
                "force_y_n",
                "force_z_n",
            ],
            "component_frames": [
                "global_xyz",
                "global_xy",
                "local_normal_tangent",
                "as_exported_with_map",
            ],
            "public_gate_candidates": [
                "parallel_wire_force_result_package_gate",
                "maxwell_stress_surface_package_gate",
                "force_moment_resultant_summary",
            ],
            "negative_controls": [
                "2d_per_length row reported as N without explicit depth",
                "stale case_id or operating_point_id",
                "stale run_artifact_id or result_revision_id",
                "missing component_frame",
                "sign convention omitted for attractive/repulsive sweeps",
            ],
        }
    return {
        "schema_version": "elf-python-motor-observable-contract/v1",
        "motor_type": family,
        "study": study_name,
        "observables": list(observables),
        "elf_markers": {obs: list(OBSERVABLE_MARKERS.get(obs, ())) for obs in observables},
        "run_result_keys": [
            "status",
            "generated_files",
            "parsed_observables",
            "warnings",
            "validation_labels",
        ],
        "parser_observable_keys": [f"{obs}_value" for obs in observables],
        "validation_checks": list(validation),
        "age_targets": list(age_targets),
        "force_result_contract": force_result_contract,
        "public_boundary": "Contract only; no product execution or raw solver output is included.",
    }


def build_2d_motor_template(
    motor_type: str = "spm",
    pole_pairs: int = 4,
    stator_slots: int = 48,
) -> dict[str, Any]:
    """Build a constrained 2D motor geometry template for LLM-assisted drafting."""
    family = motor_type.strip().lower() or "spm"
    if family not in MOTOR_TYPES:
        family = "spm"
    pp = max(1, int(pole_pairs))
    slots = max(3, int(stator_slots))
    rotor_features: list[dict[str, Any]]
    if family in {"spm", "bldc", "slotless_pm", "axial_flux_pm", "linear_pm", "stepper"}:
        rotor_features = [
            {
                "name": "surface_pm_pole",
                "count": 2 * pp,
                "material_role": "permanent_magnet",
                "angle_span_fraction_of_pole_pitch": 0.72,
                "radial_layer": "surface_pm",
            }
        ]
    elif family in {"ipm", "pm_assisted_synrm", "line_start_pm"}:
        rotor_features = [
            {
                "name": "buried_pm_barrier",
                "count": 2 * pp,
                "material_role": "permanent_magnet",
                "angle_span_fraction_of_pole_pitch": 0.55,
                "radial_layer": "ipm_pocket",
            }
        ]
        if family == "line_start_pm":
            rotor_features.append(
                {
                    "name": "line_start_cage_bar",
                    "count": max(2 * pp * 5, slots // 2),
                    "material_role": "conducting_bar",
                    "angle_span_fraction_of_slot_pitch": 0.35,
                    "radial_layer": "rotor_cage",
                }
            )
    elif family in {"induction", "deep_bar_induction"}:
        rotor_features = [
            {
                "name": "deep_rotor_bar" if family == "deep_bar_induction" else "rotor_bar",
                "count": max(2 * pp * 5, slots // 2),
                "material_role": "conducting_bar",
                "angle_span_fraction_of_slot_pitch": 0.45,
                "radial_layer": "rotor_cage",
            }
        ]
    elif family == "flux_switching_pm":
        rotor_features = [
            {
                "name": "salient_rotor_pole",
                "count": 2 * pp,
                "material_role": "rotor_iron",
                "angle_span_fraction_of_pole_pitch": 0.55,
                "radial_layer": "rotor_saliency",
            },
            {
                "name": "stator_pm_piece",
                "count": slots,
                "material_role": "permanent_magnet",
                "angle_span_fraction_of_slot_pitch": 0.30,
                "radial_layer": "stator_tooth_slot",
            },
        ]
    elif family == "vernier_pm":
        rotor_features = [
            {
                "name": "flux_modulation_tooth",
                "count": max(slots, 2 * pp),
                "material_role": "modulation_iron",
                "angle_span_fraction_of_slot_pitch": 0.45,
                "radial_layer": "rotor_feature_layer",
            },
            {
                "name": "vernier_pm_pole",
                "count": 2 * pp,
                "material_role": "permanent_magnet",
                "angle_span_fraction_of_pole_pitch": 0.70,
                "radial_layer": "surface_pm",
            },
        ]
    elif family == "transverse_flux_pm":
        rotor_features = [
            {
                "name": "transverse_flux_module",
                "count": 2 * pp,
                "material_role": "3d_pm_flux_path",
                "angle_span_fraction_of_pole_pitch": 0.60,
                "radial_layer": "rotor_feature_layer",
            }
        ]
    elif family == "claw_pole":
        rotor_features = [
            {
                "name": "claw_pole_tooth",
                "count": 2 * pp,
                "material_role": "wound_field_rotor_iron",
                "angle_span_fraction_of_pole_pitch": 0.55,
                "radial_layer": "rotor_saliency",
            }
        ]
    elif family == "commutator_dc":
        rotor_features = [
            {
                "name": "armature_slot",
                "count": max(slots // 2, 12),
                "material_role": "armature_winding",
                "angle_span_fraction_of_slot_pitch": 0.45,
                "radial_layer": "rotor_feature_layer",
            },
            {
                "name": "field_pole",
                "count": 2 * pp,
                "material_role": "series_or_shunt_field",
                "angle_span_fraction_of_pole_pitch": 0.60,
                "radial_layer": "stator_tooth_slot",
            },
        ]
    else:
        rotor_features = [
            {
                "name": "salient_rotor_pole_or_barrier",
                "count": 2 * pp,
                "material_role": "rotor_iron",
                "angle_span_fraction_of_pole_pitch": 0.55,
                "radial_layer": "rotor_saliency",
            }
        ]

    observables = list(MOTOR_DEFAULT_OBSERVABLES.get(family, MOTOR_DEFAULT_OBSERVABLES["spm"]))
    return {
        "schema_version": "elf-python-2d-motor-template/v1",
        "motor_type": family,
        "pole_pairs": pp,
        "stator_slots": slots,
        "units": "m",
        "coordinate_system": "xy_cross_section",
        "radial_layers": [
            {"name": "shaft_or_inner_air", "r_inner": 0.0, "r_outer": 0.016, "role": "nonmagnetic"},
            {"name": "rotor_core", "r_inner": 0.016, "r_outer": 0.042, "role": "rotor_iron"},
            {"name": "rotor_feature_layer", "r_inner": 0.036, "r_outer": 0.045, "role": "family_specific"},
            {"name": "airgap", "r_inner": 0.045, "r_outer": 0.046, "role": "airgap"},
            {"name": "stator_tooth_slot", "r_inner": 0.046, "r_outer": 0.072, "role": "stator_teeth_and_slots"},
            {"name": "stator_yoke", "r_inner": 0.072, "r_outer": 0.09, "role": "stator_iron"},
            {"name": "exterior_air", "r_inner": 0.09, "r_outer": 0.12, "role": "open_boundary_air"},
        ],
        "angular_features": [
            {
                "name": "stator_slot",
                "count": slots,
                "material_role": "coil_or_air",
                "angle_span_fraction_of_slot_pitch": 0.45,
                "radial_layer": "stator_tooth_slot",
            },
            *rotor_features,
        ],
        "material_roles": [
            "air",
            "stator_iron",
            "rotor_iron",
            "coil_conductor",
            "permanent_magnet",
            "conducting_bar",
            "modulation_iron",
            "armature_winding",
            "series_or_shunt_field",
        ],
        "requested_observables": observables,
        "meg_generation_path": "llm_2d_template_then_external_2d_remesh",
        "hard_validation_rules": [
            "all radii must be strictly increasing per layer",
            "airgap thickness must be positive",
            "angular feature counts must be positive integers",
            "region labels must map to ELF/MAGIC element/material roles",
            "generated .mai must request outputs for requested_observables",
            "template is a draft until deck lint and physics trend checks pass",
        ],
    }
