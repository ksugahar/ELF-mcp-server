"""Machine-level plans: dq, windings, demagnetization, templates and hand-offs."""

from __future__ import annotations

from math import atan2, cos, degrees, gcd, hypot, pi, radians, sin
from typing import Any, Mapping, Sequence
from .guards import positive_float

from .python_facade_base import (
    _infer_motor_type,
)
from .python_facade_data import (
    DESIGN_AGENT_DELIVERABLES,
    FEASIBILITY_LANES,
    LICENSE_GOVERNANCE_TOPICS,
    MATERIAL_VARIATION_CATALOG,
    MOTOR_DEFAULT_OBSERVABLES,
    MOTOR_DESIGN_VARIABLES,
    MOTOR_TYPES,
    OBSERVABLE_MARKERS,
    PM_MOTOR_TYPES,
    STUDY_TYPES,
    TARGET_MARKET_PROFILES,
)
from .python_facade_design import (
    _linspace,
    build_meg_generation_plan,
    build_motor_design_plan,
    build_motor_sweep_matrix,
)


def _default_dq_parameters(family: str, current_limit_a_peak: float) -> dict[str, float]:
    current = max(float(current_limit_a_peak), 1.0e-9)
    if family in {"spm", "bldc", "slotless_pm", "axial_flux_pm", "linear_pm", "stepper"}:
        return {"ld_h": 1.0e-3, "lq_h": 1.0e-3, "pm_flux_wb": 0.045, "id_min": -0.6 * current, "id_max": 0.0}
    if family in {"ipm", "line_start_pm"}:
        return {"ld_h": 0.75e-3, "lq_h": 1.45e-3, "pm_flux_wb": 0.055, "id_min": -0.9 * current, "id_max": 0.1 * current}
    if family == "pm_assisted_synrm":
        return {"ld_h": 1.8e-3, "lq_h": 0.75e-3, "pm_flux_wb": 0.020, "id_min": 0.0, "id_max": current}
    if family in {"synrm", "srm"}:
        return {"ld_h": 2.0e-3, "lq_h": 0.65e-3, "pm_flux_wb": 0.0, "id_min": 0.0, "id_max": current}
    if family in {"flux_switching_pm", "vernier_pm"}:
        return {"ld_h": 1.1e-3, "lq_h": 1.8e-3, "pm_flux_wb": 0.035, "id_min": -0.5 * current, "id_max": 0.5 * current}
    return {"ld_h": 1.0e-3, "lq_h": 1.2e-3, "pm_flux_wb": 0.02, "id_min": -0.5 * current, "id_max": 0.5 * current}


def _dq_torque_terms(
    pole_pairs: int,
    id_a: float,
    iq_a: float,
    ld_h: float,
    lq_h: float,
    pm_flux_wb: float,
) -> dict[str, float]:
    scale = 1.5 * max(int(pole_pairs), 1)
    pm_torque = scale * pm_flux_wb * iq_a
    reluctance_torque = scale * (ld_h - lq_h) * id_a * iq_a
    total = pm_torque + reluctance_torque
    return {
        "pm_torque_nm_proxy": pm_torque,
        "reluctance_torque_nm_proxy": reluctance_torque,
        "total_torque_nm_proxy": total,
    }


def build_motor_dq_axis_map_plan(
    motor_type: str = "ipm",
    pole_pairs: int = 4,
    current_limit_a_peak: float = 40.0,
    id_min_a: float | None = None,
    id_max_a: float | None = None,
    iq_min_a: float = 0.0,
    iq_max_a: float | None = None,
    id_points: int = 5,
    iq_points: int = 5,
    ld_h: float | None = None,
    lq_h: float | None = None,
    pm_flux_wb: float | None = None,
) -> dict[str, Any]:
    """Build an Id/Iq map plan with PM and reluctance torque decomposition."""
    family = _infer_motor_type(motor_type, "ipm")
    current_limit = max(float(current_limit_a_peak), 1.0e-9)
    defaults = _default_dq_parameters(family, current_limit)
    ld = defaults["ld_h"] if ld_h is None else float(ld_h)
    lq = defaults["lq_h"] if lq_h is None else float(lq_h)
    psi = defaults["pm_flux_wb"] if pm_flux_wb is None else float(pm_flux_wb)
    id_min = defaults["id_min"] if id_min_a is None else float(id_min_a)
    id_max = defaults["id_max"] if id_max_a is None else float(id_max_a)
    iq_max = current_limit if iq_max_a is None else float(iq_max_a)
    ids = _linspace(id_min, id_max, id_points)
    iqs = _linspace(float(iq_min_a), iq_max, iq_points)
    points = []
    for id_index, id_value in enumerate(ids):
        for iq_index, iq_value in enumerate(iqs):
            current_mag = hypot(id_value, iq_value)
            feasible = current_mag <= current_limit + 1.0e-12
            terms = _dq_torque_terms(max(int(pole_pairs), 1), id_value, iq_value, ld, lq, psi)
            current_angle = degrees(atan2(id_value, iq_value)) if current_mag > 0 else 0.0
            points.append(
                {
                    "point_id": f"id{id_index:02d}_iq{iq_index:02d}",
                    "id_a_peak": round(id_value, 8),
                    "iq_a_peak": round(iq_value, 8),
                    "current_a_peak": round(current_mag, 8),
                    "current_angle_deg_from_q_axis": round(current_angle, 8),
                    "feasible_by_current_limit": feasible,
                    **{key: round(value, 10) for key, value in terms.items()},
                    "requested_observables": ["flux_linkage", "torque", "ld_lq", "convergence_status"],
                }
            )
    return {
        "schema_version": "elf-python-motor-dq-axis-map-plan/v1",
        "motor_type": family,
        "pole_pairs": max(int(pole_pairs), 1),
        "current_limit_a_peak": current_limit,
        "dq_parameters": {
            "ld_h": ld,
            "lq_h": lq,
            "pm_flux_wb": psi,
            "torque_formula": "T = 1.5*p*(psi_pm*Iq + (Ld-Lq)*Id*Iq)",
        },
        "axes": {
            "id_a_peak": [round(value, 8) for value in ids],
            "iq_a_peak": [round(value, 8) for value in iqs],
        },
        "operating_points": points,
        "recommended_studies": ["dq_inductance", "static_torque_angle"],
        "parser_keys": [
            "flux_d_wb",
            "flux_q_wb",
            "ld_h",
            "lq_h",
            "torque_value",
            "torque_ripple_value",
            "convergence_status",
        ],
        "quality_gates": [
            "Id/Iq sign convention is written before comparing maps",
            "Ld/Lq perturbation current is small enough for local slope but large enough for parser noise",
            "PM torque and reluctance torque are reported separately",
            "points outside current limit are labeled, not silently removed",
            "MTPA candidates are recomputed after each material or geometry change",
        ],
    }


def build_motor_mtpa_search_plan(
    motor_type: str = "ipm",
    pole_pairs: int = 4,
    current_limit_a_peak: float = 40.0,
    angle_min_deg: float = -80.0,
    angle_max_deg: float = 80.0,
    angle_points: int = 17,
    ld_h: float | None = None,
    lq_h: float | None = None,
    pm_flux_wb: float | None = None,
) -> dict[str, Any]:
    """Build an MTPA current-angle scan using a dq torque proxy."""
    family = _infer_motor_type(motor_type, "ipm")
    current = max(float(current_limit_a_peak), 1.0e-9)
    defaults = _default_dq_parameters(family, current)
    ld = defaults["ld_h"] if ld_h is None else float(ld_h)
    lq = defaults["lq_h"] if lq_h is None else float(lq_h)
    psi = defaults["pm_flux_wb"] if pm_flux_wb is None else float(pm_flux_wb)
    angles = _linspace(float(angle_min_deg), float(angle_max_deg), angle_points)
    rows = []
    best: dict[str, Any] | None = None
    for index, angle in enumerate(angles):
        theta = radians(angle)
        id_value = current * sin(theta)
        iq_value = current * cos(theta)
        terms = _dq_torque_terms(max(int(pole_pairs), 1), id_value, iq_value, ld, lq, psi)
        torque = terms["total_torque_nm_proxy"]
        torque_per_amp = torque / current
        row = {
            "case": f"angle_{index:02d}",
            "current_angle_deg_from_q_axis": round(angle, 8),
            "id_a_peak": round(id_value, 8),
            "iq_a_peak": round(iq_value, 8),
            **{key: round(value, 10) for key, value in terms.items()},
            "torque_per_amp_proxy": round(torque_per_amp, 10),
        }
        rows.append(row)
        if best is None or torque_per_amp > best["torque_per_amp_proxy"]:
            best = row
    return {
        "schema_version": "elf-python-motor-mtpa-search-plan/v1",
        "motor_type": family,
        "pole_pairs": max(int(pole_pairs), 1),
        "current_limit_a_peak": current,
        "dq_parameters": {
            "ld_h": ld,
            "lq_h": lq,
            "pm_flux_wb": psi,
            "torque_formula": "T = 1.5*p*(psi_pm*Iq + (Ld-Lq)*Id*Iq)",
        },
        "angle_axis_deg_from_q_axis": [round(value, 8) for value in angles],
        "rows": rows,
        "best_proxy_point": best or {},
        "local_runner_sequence": [
            "scan current angle at fixed current magnitude",
            "run or interpolate torque and flux linkage for each angle",
            "compute torque_per_amp and voltage/current margins",
            "refine around the best proxy angle",
            "validate final candidate with dq_inductance and static_torque_angle studies",
        ],
        "quality_gates": [
            "current angle convention is explicit",
            "best proxy point is not claimed as final until product/local RunResult confirms torque",
            "voltage margin and thermal labels are attached before map publication",
        ],
    }


def build_reluctance_motor_design_plan(
    motor_type: str = "synrm",
    pole_pairs: int = 2,
    stator_slots: int = 36,
    rotor_topology: str = "flux_barrier",
    current_limit_a_peak: float = 40.0,
) -> dict[str, Any]:
    """Build a reluctance-focused motor design plan for SynRM, PMa-SynRM, or SRM."""
    family = _infer_motor_type(motor_type, "synrm")
    if family not in {"synrm", "pm_assisted_synrm", "srm"}:
        family = "synrm"
    variables = list(MOTOR_DESIGN_VARIABLES[family])
    dq_plan = build_motor_dq_axis_map_plan(
        motor_type=family,
        pole_pairs=pole_pairs,
        current_limit_a_peak=current_limit_a_peak,
        id_points=5,
        iq_points=5,
    )
    mtpa = build_motor_mtpa_search_plan(
        motor_type=family,
        pole_pairs=pole_pairs,
        current_limit_a_peak=current_limit_a_peak,
        angle_min_deg=0.0 if family in {"synrm", "pm_assisted_synrm"} else -20.0,
        angle_max_deg=90.0 if family in {"synrm", "pm_assisted_synrm"} else 60.0,
        angle_points=10,
    )
    studies = ["dq_inductance", "static_torque_angle"]
    if family == "pm_assisted_synrm":
        studies.append("back_emf_speed_sweep")
    if family == "srm":
        studies.extend(["turn_on_turn_off_angle_sweep", "aligned_unaligned_inductance"])
    return {
        "schema_version": "elf-python-reluctance-motor-design-plan/v1",
        "motor_type": family,
        "pole_pairs": max(int(pole_pairs), 1),
        "stator_slots": max(int(stator_slots), 1),
        "rotor_topology": rotor_topology,
        "design_variables": variables,
        "saliency_targets": {
            "primary": "maximize |Ld-Lq| while keeping saturation, ripple, and stress labels acceptable",
            "dq_contract": "extract flux_d/flux_q and local Ld/Lq slopes over Id/Iq perturbations",
            "torque_contract": "separate reluctance torque from PM torque; SynRM/SRM should be reluctance-dominant",
        },
        "recommended_studies": studies,
        "dq_axis_map_plan": dq_plan,
        "mtpa_search_plan": mtpa,
        "aligned_unaligned_inductance_checks": [
            "sample aligned rotor position for maximum phase inductance",
            "sample unaligned rotor position for minimum phase inductance",
            "compute saliency ratio L_aligned / L_unaligned",
            "check dL/dtheta sign over the intended positive-torque interval",
            "label negative-torque and commutation overlap regions for SRM control",
        ],
        "observable_contracts": [
            "elf_python_motor_observable_contract(motor_type=\"%s\", study=\"dq_inductance\")" % family,
            "elf_python_motor_observable_contract(motor_type=\"%s\", study=\"static_torque_angle\")" % family,
        ],
        "quality_gates": [
            "Ld/Lq sign convention is documented",
            "aligned and unaligned positions are both sampled for SRM",
            "torque ripple is reported with average torque",
            "negative torque regions are labeled before control-angle recommendations",
            "bridge, barrier, and air-gap geometry changes keep manufacturability labels attached",
        ],
    }


def build_motor_winding_layout_plan(
    stator_slots: int = 48,
    pole_pairs: int = 4,
    phases: int = 3,
    layers: int = 2,
    coil_pitch_slots: int | None = None,
) -> dict[str, Any]:
    """Build a phase-belt winding layout and winding-factor contract."""
    slots = max(int(stator_slots), 3)
    pp = max(int(pole_pairs), 1)
    nph = max(int(phases), 1)
    layer_count = max(int(layers), 1)
    pole_pitch_slots = slots / (2.0 * pp)
    pitch = int(round(pole_pitch_slots)) if coil_pitch_slots is None else max(int(coil_pitch_slots), 1)
    slot_elec_deg = 360.0 * pp / slots
    q = slots / (2.0 * pp * nph)
    beta = radians(slot_elec_deg)
    if abs(sin(beta / 2.0)) < 1.0e-12 or q <= 0:
        distribution_factor = 1.0
    else:
        distribution_factor = abs(sin(q * beta / 2.0) / (q * sin(beta / 2.0)))
    pitch_factor = abs(sin(radians(pitch * slot_elec_deg) / 2.0))
    winding_factor = distribution_factor * pitch_factor
    phase_belts = [
        ("A", "+", 0.0),
        ("C", "-", 60.0),
        ("B", "+", 120.0),
        ("A", "-", 180.0),
        ("C", "+", 240.0),
        ("B", "-", 300.0),
    ]
    slot_table = []
    for slot in range(1, slots + 1):
        angle = ((slot - 1) * slot_elec_deg) % 360.0
        phase, sign, center = min(
            phase_belts,
            key=lambda item: min(abs(angle - item[2]), 360.0 - abs(angle - item[2])),
        )
        slot_table.append(
            {
                "slot": slot,
                "electrical_angle_deg": round(angle, 8),
                "phase": phase,
                "sign": sign,
                "belt_center_deg": center,
                "layer_count": layer_count,
            }
        )
    return {
        "schema_version": "elf-python-motor-winding-layout-plan/v1",
        "stator_slots": slots,
        "pole_pairs": pp,
        "phases": nph,
        "layers": layer_count,
        "slots_per_pole_per_phase": q,
        "slot_electrical_angle_deg": slot_elec_deg,
        "coil_pitch_slots": pitch,
        "pole_pitch_slots": pole_pitch_slots,
        "winding_factors": {
            "distribution_factor_proxy": distribution_factor,
            "pitch_factor_proxy": pitch_factor,
            "fundamental_winding_factor_proxy": winding_factor,
        },
        "slot_table": slot_table,
        "quality_gates": [
            "phase-belt convention is recorded before comparing back-EMF phases",
            "coil pitch is checked against desired harmonic suppression",
            "fractional-slot windings keep q as a rational design label",
            "end-turn length and fill factor are handled by the manufacturing handoff",
        ],
    }


def build_motor_topology_parameter_plan(
    motor_type: str = "spm",
    pole_pairs: int = 4,
    stator_slots: int = 48,
    rotor_topology: str = "outer_rotor",
    outer_diameter_mm: float = 80.0,
    stack_length_mm: float = 20.0,
) -> dict[str, Any]:
    """Build topology-specific geometry variables and constraints."""
    family = _infer_motor_type(motor_type, "spm")
    od = max(float(outer_diameter_mm), 1.0)
    stack = max(float(stack_length_mm), 1.0)
    common = [
        {"name": "airgap_mm", "default": 0.8, "range": (0.3, 2.0), "affects": ("torque", "loss", "manufacturing")},
        {"name": "stack_length_mm", "default": stack, "range": (0.5 * stack, 1.5 * stack), "affects": ("torque", "mass", "thermal")},
        {"name": "stator_tooth_width_fraction", "default": 0.45, "range": (0.25, 0.70), "affects": ("saturation", "slot_area")},
        {"name": "slot_opening_fraction", "default": 0.20, "range": (0.05, 0.45), "affects": ("cogging", "winding_insertability")},
    ]
    family_vars: dict[str, list[dict[str, Any]]] = {
        "spm": [
            {"name": "magnet_arc_fraction", "default": 0.75, "range": (0.55, 0.95), "affects": ("back_emf", "cogging")},
            {"name": "magnet_thickness_mm", "default": 2.5, "range": (1.0, 6.0), "affects": ("flux", "demag_margin")},
            {"name": "retaining_sleeve_thickness_mm", "default": 0.3, "range": (0.0, 1.5), "affects": ("stress", "airgap")},
        ],
        "ipm": [
            {"name": "barrier_count", "default": 2, "range": (1, 4), "affects": ("Ld_Lq", "stress")},
            {"name": "bridge_thickness_mm", "default": 1.2, "range": (0.5, 3.0), "affects": ("leakage", "stress")},
            {"name": "magnet_v_angle_deg", "default": 120.0, "range": (80.0, 155.0), "affects": ("reluctance_torque", "demag")},
        ],
        "pm_assisted_synrm": [
            {"name": "barrier_count", "default": 3, "range": (1, 5), "affects": ("Ld_Lq", "ripple")},
            {"name": "assist_magnet_depth_mm", "default": 2.0, "range": (0.4, 6.0), "affects": ("back_emf", "demag")},
            {"name": "rib_thickness_mm", "default": 1.0, "range": (0.4, 3.0), "affects": ("stress", "leakage")},
        ],
        "bldc": [
            {"name": "magnet_arc_fraction", "default": 0.80, "range": (0.55, 0.95), "affects": ("trapezoidal_emf", "cogging")},
            {"name": "hall_sensor_advance_deg", "default": 0.0, "range": (-20.0, 30.0), "affects": ("six_step_commutation", "ripple")},
            {"name": "skew_fraction", "default": 0.0, "range": (0.0, 1.0), "affects": ("cogging", "average_torque")},
        ],
        "line_start_pm": [
            {"name": "cage_bar_count", "default": max(stator_slots // 2, 12), "range": (12, 96), "affects": ("starting_torque", "ripple")},
            {"name": "pm_arc_fraction", "default": 0.55, "range": (0.25, 0.85), "affects": ("synchronizing_torque", "back_emf")},
            {"name": "barrier_bridge_mm", "default": 1.2, "range": (0.5, 3.0), "affects": ("stress", "leakage")},
        ],
        "synrm": [
            {"name": "barrier_count", "default": 3, "range": (1, 5), "affects": ("Ld_Lq", "ripple")},
            {"name": "barrier_arc_fraction", "default": 0.55, "range": (0.25, 0.85), "affects": ("saliency", "stress")},
            {"name": "rib_thickness_mm", "default": 1.0, "range": (0.4, 3.0), "affects": ("stress", "leakage")},
        ],
        "srm": [
            {"name": "stator_pole_arc_fraction", "default": 0.45, "range": (0.25, 0.70), "affects": ("aligned_inductance", "ripple")},
            {"name": "rotor_pole_arc_fraction", "default": 0.42, "range": (0.20, 0.70), "affects": ("torque", "negative_torque")},
            {"name": "yoke_thickness_fraction", "default": 0.20, "range": (0.10, 0.40), "affects": ("saturation", "mass")},
        ],
        "induction": [
            {"name": "rotor_bar_count", "default": max(2 * stator_slots // 3, 12), "range": (12, 96), "affects": ("torque_ripple", "starting_torque")},
            {"name": "rotor_bar_depth_mm", "default": 8.0, "range": (3.0, 20.0), "affects": ("skin_effect", "rotor_loss")},
            {"name": "end_ring_area_scale", "default": 1.0, "range": (0.5, 2.0), "affects": ("rotor_loss", "thermal")},
        ],
        "deep_bar_induction": [
            {"name": "outer_bar_depth_mm", "default": 4.0, "range": (1.5, 10.0), "affects": ("starting_torque", "skin_effect")},
            {"name": "inner_bar_depth_mm", "default": 12.0, "range": (4.0, 30.0), "affects": ("rated_efficiency", "rotor_loss")},
            {"name": "bar_neck_width_fraction", "default": 0.35, "range": (0.15, 0.70), "affects": ("leakage", "breakdown_torque")},
        ],
        "flux_switching_pm": [
            {"name": "stator_pm_arc_fraction", "default": 0.45, "range": (0.20, 0.70), "affects": ("flux_switching", "torque")},
            {"name": "rotor_pole_arc_fraction", "default": 0.50, "range": (0.25, 0.75), "affects": ("cogging", "torque_ripple")},
            {"name": "stator_pm_bridge_mm", "default": 1.0, "range": (0.4, 3.0), "affects": ("leakage", "stress")},
        ],
        "vernier_pm": [
            {"name": "modulation_pole_count", "default": 18, "range": (6, 72), "affects": ("gear_ratio", "torque_density")},
            {"name": "modulation_tooth_width_fraction", "default": 0.45, "range": (0.20, 0.75), "affects": ("airgap_harmonics", "ripple")},
            {"name": "pm_arc_fraction", "default": 0.75, "range": (0.45, 0.95), "affects": ("back_emf", "cogging")},
        ],
        "transverse_flux_pm": [
            {"name": "module_count", "default": 3, "range": (1, 12), "affects": ("torque_density", "3d_flux")},
            {"name": "claw_overlap_fraction", "default": 0.55, "range": (0.20, 0.85), "affects": ("leakage", "torque")},
            {"name": "axial_gap_mm", "default": 1.0, "range": (0.5, 3.0), "affects": ("torque", "manufacturing")},
        ],
        "slotless_pm": [
            {"name": "coil_span_fraction", "default": 0.80, "range": (0.45, 0.98), "affects": ("winding_factor", "copper_loss")},
            {"name": "airgap_mm", "default": 2.0, "range": (0.8, 6.0), "affects": ("torque", "thermal")},
            {"name": "support_tube_thickness_mm", "default": 1.0, "range": (0.2, 3.0), "affects": ("mechanical_gap", "heat_path")},
        ],
        "claw_pole": [
            {"name": "claw_overlap_fraction", "default": 0.55, "range": (0.25, 0.85), "affects": ("leakage", "airgap_harmonics")},
            {"name": "pole_tip_taper_fraction", "default": 0.25, "range": (0.0, 0.60), "affects": ("noise", "voltage_waveform")},
            {"name": "rotor_field_window_fraction", "default": 0.35, "range": (0.15, 0.70), "affects": ("field_current", "thermal")},
        ],
        "commutator_dc": [
            {"name": "brush_advance_deg", "default": 0.0, "range": (-20.0, 30.0), "affects": ("commutation", "torque_ripple")},
            {"name": "commutator_segment_count", "default": 24, "range": (8, 96), "affects": ("torque_ripple", "manufacturing")},
            {"name": "series_field_window_fraction", "default": 0.35, "range": (0.10, 0.70), "affects": ("starting_torque", "field_loss")},
        ],
    }
    return {
        "schema_version": "elf-python-motor-topology-parameter-plan/v1",
        "motor_type": family,
        "pole_pairs": max(int(pole_pairs), 1),
        "stator_slots": max(int(stator_slots), 3),
        "rotor_topology": rotor_topology,
        "outer_diameter_mm": od,
        "stack_length_mm": stack,
        "parameters": common + family_vars.get(family, family_vars["spm"]),
        "geometry_regions": [
            "stator_yoke",
            "stator_teeth",
            "slot_copper_or_air",
            "airgap",
            "rotor_core",
            "magnet_or_barrier_or_bar",
            "shaft_or_hub",
        ],
        "quality_gates": [
            "all dimensions carry units",
            "airgap and bridge/rib dimensions are never negative after mutation",
            "region labels map to deck/material roles",
            "manufacturing tolerance labels are attached before prototype handoff",
        ],
    }


def _pm_loadline_row(
    br_t: float,
    h_knee_a_per_m: float,
    magnet_len_m: float,
    gap_m: float,
    iron_path_m: float,
    iron_mu_r: float,
    mu_rec: float,
) -> dict[str, Any]:
    mu0 = 4.0e-7 * pi
    reluctance_length = gap_m + iron_path_m / (mu_rec * iron_mu_r)
    pc = float("inf") if reluctance_length == 0.0 else magnet_len_m / reluctance_length
    b_gap = br_t if pc == float("inf") else br_t * pc / (pc + mu_rec)
    h_m = (b_gap - br_t) / (mu0 * mu_rec)
    margin = h_m - h_knee_a_per_m
    return {
        "gap_m": gap_m,
        "B_gap_T": b_gap,
        "H_m_A_per_m": h_m,
        "permeance_coefficient": pc,
        "demag_margin_A_per_m": margin,
        "safe_against_knee": margin >= 0.0,
    }


def _summarize_pm_loadline_risk(
    rows: Sequence[Mapping[str, Any]],
    axis_key: str = "gap_m",
    amber_margin_a_per_m: float = 1.0e5,
) -> dict[str, Any]:
    """Summarize load-line rows without exposing product-run provenance."""
    rows = list(rows)
    if not rows:
        return {
            "schema_version": "elf-python-pm-loadline-risk-summary/v1",
            "axis_key": axis_key,
            "row_count": 0,
            "safe_prefix_count": 0,
            "first_unsafe_index": None,
            "first_unsafe_axis_value": None,
            "minimum_demag_margin_A_per_m": None,
            "first_unsafe_gap_m": None,
            "largest_safe_gap_m": None,
            "risk_label": "unknown",
            "checks": {
                "safe_region_is_prefix": True,
                "margin_monotone_decreasing": True,
                "margin_monotone_nonincreasing": True,
            },
        }
    margins = [float(row["demag_margin_A_per_m"]) for row in rows]
    safe = [bool(row.get("safe_against_knee", margin >= 0.0)) for row, margin in zip(rows, margins)]
    first_unsafe = next((idx for idx, flag in enumerate(safe) if not flag), None)
    minimum_index = min(range(len(margins)), key=margins.__getitem__)
    safe_prefix_count = first_unsafe if first_unsafe is not None else len(rows)
    min_margin = margins[minimum_index]
    risk_label = "red" if min_margin < 0.0 else ("amber" if min_margin <= amber_margin_a_per_m else "green")
    summary = {
        "schema_version": "elf-python-pm-loadline-risk-summary/v1",
        "axis_key": axis_key,
        "row_count": len(rows),
        "safe_prefix_count": safe_prefix_count,
        "all_safe_against_knee": all(safe),
        "first_unsafe_index": first_unsafe,
        "first_unsafe_axis_value": rows[first_unsafe].get(axis_key) if first_unsafe is not None else None,
        "minimum_margin_index": minimum_index,
        "minimum_margin_axis_value": rows[minimum_index].get(axis_key),
        "minimum_demag_margin_A_per_m": min_margin,
        "risk_label": risk_label,
        "checks": {
            "safe_region_is_prefix": all(not safe[i] or safe[i - 1] for i in range(1, len(safe))),
            "margin_monotone_decreasing": all(a > b for a, b in zip(margins, margins[1:])),
            "margin_monotone_nonincreasing": all(a >= b for a, b in zip(margins, margins[1:])),
        },
    }
    if axis_key == "gap_m":
        summary["first_unsafe_gap_m"] = summary["first_unsafe_axis_value"]
        summary["largest_safe_gap_m"] = rows[safe_prefix_count - 1].get(axis_key) if safe_prefix_count > 0 else None
    return summary


def build_motor_demag_margin_plan(
    motor_type: str = "spm",
    temperature_c: float = 120.0,
    br_20c_t: float = 1.2,
    br_temp_coeff_pct_per_k: float = -0.11,
    hcj_ka_m: float = 900.0,
    hcj_temp_coeff_pct_per_k: float = -0.45,
    id_min_a_peak: float = -40.0,
    magnet_len_m: float = 0.004,
    gaps_m: Sequence[float] = (0.0005, 0.001, 0.002, 0.004, 0.008),
    iron_path_m: float = 0.08,
    iron_mu_r: float = 1000.0,
    mu_rec: float = 1.05,
) -> dict[str, Any]:
    """Build a PM demagnetization margin contract."""
    br_20c_t = positive_float(br_20c_t, name="br_20c_t")
    hcj_ka_m = positive_float(hcj_ka_m, name="hcj_ka_m")
    magnet_len_m = positive_float(magnet_len_m, name="magnet_len_m")
    gaps_m = tuple(positive_float(gap, name="gaps_m item") for gap in gaps_m)
    if not gaps_m:
        raise ValueError("gaps_m must contain at least one positive gap")
    iron_path_m = positive_float(iron_path_m, name="iron_path_m")
    iron_mu_r = positive_float(iron_mu_r, name="iron_mu_r")
    mu_rec = positive_float(mu_rec, name="mu_rec")
    family = _infer_motor_type(motor_type, "spm")
    temp = float(temperature_c)
    br_hot = float(br_20c_t) * (1.0 + float(br_temp_coeff_pct_per_k) * (temp - 20.0) / 100.0)
    hcj_hot_ka_m = float(hcj_ka_m) * (1.0 + float(hcj_temp_coeff_pct_per_k) * (temp - 20.0) / 100.0)
    h_knee_hot_a_per_m = -1000.0 * hcj_hot_ka_m
    demag_field_proxy_ka_m = abs(float(id_min_a_peak)) * 2.0
    margin = hcj_hot_ka_m / max(demag_field_proxy_ka_m, 1.0e-9)
    loadline_rows = [
        _pm_loadline_row(
            br_t=br_hot,
            h_knee_a_per_m=h_knee_hot_a_per_m,
            magnet_len_m=float(magnet_len_m),
            gap_m=float(gap),
            iron_path_m=float(iron_path_m),
            iron_mu_r=float(iron_mu_r),
            mu_rec=float(mu_rec),
        )
        for gap in gaps_m
    ]
    loadline_margins = [row["demag_margin_A_per_m"] for row in loadline_rows]
    loadline_risk = _summarize_pm_loadline_risk(loadline_rows, axis_key="gap_m")
    loadline_checks = dict(loadline_risk["checks"])
    loadline_checks["B_gap_monotone_decreasing"] = all(
        a["B_gap_T"] > b["B_gap_T"] for a, b in zip(loadline_rows, loadline_rows[1:])
    )
    fault_current_screening = {
        "schema_version": "elf-python-motor-fault-current-demag-screening/v1",
        "negative_id_a_peak": float(id_min_a_peak),
        "negative_id_is_demag_direction": float(id_min_a_peak) <= 0.0,
        "demag_field_proxy_ka_m": demag_field_proxy_ka_m,
        "screening_rule": (
            "short-circuit and field-weakening negative-Id rows use the same "
            "HBRM/HBCN recoil-step and field_probe demag-margin contract as the "
            "temperature/gap load-line sweep"
        ),
        "recommended_radia_ngsolve_gates": [
            "short_circuit_operating_point",
            "field_weakening_speed_capability",
            "pm_recoil_demag_step_summary",
            "pm_temperature_demag_sweep_summary",
        ],
        "recommended_observable_keys": [
            "id_A_peak",
            "iq_A_peak",
            "d_axis_demag_fraction",
            "current_ratio_to_characteristic",
            "field_probe",
            "demag_margin_A_per_m",
            "safe_against_knee",
            "irreversible_demag",
            "recoil_remanence_ratio_proxy",
        ],
        "elf_step_contract": "carry fault rows through HBCN steps 0/1/2 before claiming irreversible-demag safety",
    }
    if margin >= 3.0:
        label = "green"
    elif margin >= 1.5:
        label = "amber"
    else:
        label = "red"
    if loadline_risk["risk_label"] == "red":
        label = "red"
    elif label == "green" and loadline_risk["risk_label"] == "amber":
        label = "amber"
    bem_source_balance_contract = {
        "schema_version": "elf-python-pm-bem-source-balance-contract/v1",
        "metadata_gate": "pm_bem_surface_normal_metadata_gate",
        "balance_gate": "pm_bem_surface_source_balance_gate",
        "surface_source_density": "sigma_m = M dot n",
        "normal_convention": "outward_from_magnet",
        "expected_normal_convention": "outward_from_magnet",
        "source_convention": "sigma_m_equals_m_dot_n",
        "signed_charge_proxy": "sum_i area_i * dot(M_i, n_i)",
        "source_balance_unit": "area_weighted_m_dot_n",
        "signed_charge_balance_rel_tol": 1.0e-9,
        "required_row_keys": [
            "surface_name",
            "area_m2",
            "normal_unit_vector",
            "magnetization_A_per_m",
            "surface_source_artifact_id",
            "magnetization_source_id",
            "material_id",
            "material_name",
        ],
        "required_summary_keys": [
            "surface_mesh_id",
            "surface_mesh_digest",
            "surface_row_count",
            "source_balance_artifact_id",
            "source_balance_digest",
            "source_convention",
            "expected_surface_source_artifact_id",
            "expected_magnetization_source_id",
            "expected_material_id",
            "expected_material_name",
            "total_area_m2",
            "normal_convention",
            "source_balance_unit",
            "signed_charge_balance_abs",
            "signed_charge_balance_rel_tol",
        ],
        "negative_controls": [
            "inward normal",
            "normal_convention not outward_from_magnet",
            "non-unit normal",
            "missing magnetization vector",
            "duplicate surface name",
            "open surface",
            "missing surface_mesh_id",
            "stale surface_mesh_digest",
            "wrong surface_row_count",
            "missing source_balance_artifact_id",
            "stale source_balance_digest",
            "wrong source_convention",
            "stale surface_source_artifact_id",
            "missing magnetization_source_id",
            "stale material_name",
            "missing total_area_m2",
            "missing source_balance_unit",
        ],
        "public_boundary": "metadata and balance contract only; no licensed product field values",
    }
    run_result_loadline_handoff = {
        "schema_version": "elf-python-run-result-loadline-handoff/v1",
        "parser_tools": [
            "elf_python_run_result_parse",
            "elf_python_run_result_parse_path",
        ],
        "row_identity": "case_id",
        "required_normalized_columns": [
            "case_id",
            "temperature_C",
            "gap_m",
            "B_gap_T",
            "H_pm_A_per_m",
            "H_knee_A_per_m",
            "recoil_mu_r",
            "safe_against_knee",
        ],
        "metadata_gate": "pm_loadline_metadata_gate",
        "loadline_gate": "pm_temperature_demag_sweep_summary",
        "recoil_step_gate": "pm_recoil_demag_step_summary",
        "notebook_policy": (
            "A local RunResult row is not a load-line notebook row until H/B/"
            "temperature units, demag sign convention, magnetization axis, knee "
            "reference, and recoil permeability are explicit."
        ),
        "negative_controls": [
            "missing case_id",
            "missing H_pm_A_per_m",
            "wrong h_field_unit",
            "missing recoil_mu_r",
            "safe_against_knee not consistent with demag_margin_A_per_m",
        ],
        "public_boundary": "contract only; local product result values stay user-local",
    }
    demag_package_handoff = {
        "schema_version": "elf-python-demag-package-handoff/v1",
        "package_gate": "pm_demag_package_identity_gate",
        "row_identity": ["case_id", "magnet_id"],
        "required_artifacts": [
            "run_result",
            "loadline_metadata",
            "bem_surface",
            "recoil_steps",
        ],
        "required_run_result_columns": [
            "H_pm_A_per_m",
            "H_knee_A_per_m",
            "safe_against_knee",
        ],
        "source_gates": {
            "run_result": "elf_python_run_result_parse_path",
            "loadline_metadata": "pm_loadline_metadata_gate",
            "bem_surface": "pm_bem_surface_normal_metadata_gate",
            "recoil_steps": "pm_recoil_demag_three_step_gate",
        },
        "negative_controls": [
            "missing case_id",
            "stale magnet_id",
            "missing H_knee_A_per_m",
            "missing safe_against_knee",
            "recoil steps missing step 2",
        ],
        "public_boundary": "identity and gate contract only; product field values stay user-local",
    }
    demag_margin_screening_package = {
        "schema_version": "elf-python-demag-margin-screening-package/v1",
        "package_gate": "pm_demag_margin_screening_package_gate",
        "manifest_gate": "pm_demag_margin_screening_package_gate",
        "row_identity": ["case_id", "magnet_id", "temperature_C"],
        "material_state_keys": [
            "Br_T",
            "H_knee_A_per_m",
            "recoil_mu_r",
        ],
        "material_state_identity_keys": [
            "material_state_artifact_id",
            "material_state_digest",
        ],
        "material_state_contract": (
            "If any demag-margin artifact records hot magnet material state, "
            "all load-line, fault-current, BEM source-balance, and demag-package "
            "artifacts must record the same Br_T, H_knee_A_per_m, and recoil_mu_r. "
            "For ELF/MAGIC HBRM/HBCN demag workflows, also carry the material-state "
            "artifact id and digest so stale B-H/recoil step files cannot be joined "
            "to a fresh field-probe table."
        ),
        "step_identity_keys": [
            "load_step_id",
            "fault_step_id",
            "demag_step_id",
        ],
        "step_identity_contract": (
            "When the package combines load-line screening, negative-Id/fault "
            "screening, and HBRM/HBCN demag evaluation, preserve the load, fault, "
            "and demag step ids.  Matching case_id/magnet_id/temperature_C is not "
            "sufficient if a row came from a stale solver step or manifest."
        ),
        "required_artifacts": [
            "loadline_sweep",
            "fault_current_screening",
            "bem_source_balance",
            "demag_package",
        ],
        "source_gates": {
            "loadline_sweep": "pm_temperature_demag_sweep_summary",
            "fault_current_screening": "fault_current_demag_screening",
            "bem_source_balance": "pm_bem_surface_source_balance_gate",
            "demag_package": "pm_demag_package_identity_gate",
        },
        "bem_source_balance_identity_keys": [
            "source_balance_artifact_id",
            "source_balance_digest",
            "source_convention",
        ],
        "bem_source_balance_identity_contract": (
            "The BEM source-balance row is itself an artifact.  Keep the "
            "source-balance artifact id, digest, and source convention "
            "(sigma_m = M dot n for the outward normal convention) with the "
            "demag-margin package before accepting any downstream field-probe "
            "or load-line row."
        ),
        "required_fault_observables": [
            "field_probe",
            "demag_margin_A_per_m",
            "recoil_remanence_ratio_proxy",
        ],
        "field_probe_identity_keys": [
            "field_probe_id",
            "field_probe_family",
            "observation_region_id",
            "field_probe_geometry_digest",
            "field_probe_point_xyz_m",
            "observation_component",
            "field_axis_convention",
            "field_sign_convention",
            "field_probe_method",
            "averaging_rule",
        ],
        "field_probe_identity_contract": (
            "A field_probe observable is solver-ready only when tied to a stable "
            "probe id, observable family, magnet observation region, demag-axis "
            "field component, probe geometry digest, representative probe point, "
            "field-axis convention, sign convention, probe/export method, and "
            "spatial averaging rule."
        ),
        "field_probe_output_identity_keys": [
            "field_probe_output_artifact_id",
            "field_probe_output_digest",
            "field_probe_output_path",
        ],
        "field_probe_output_identity_contract": (
            "The field_probe observation identity is not enough for notebook "
            "promotion.  The exported probe table/result artifact id, digest, "
            "and path must be recorded so stale demag-margin rows cannot reuse "
            "an old output table."
        ),
        "required_bem_source_balance_summary_keys": [
            "surface_mesh_id",
            "surface_mesh_digest",
            "surface_row_count",
            "source_balance_artifact_id",
            "source_balance_digest",
            "source_convention",
            "total_area_m2",
            "normal_convention",
            "expected_bem_normal_convention",
            "source_balance_unit",
            "signed_charge_balance_abs",
            "signed_charge_balance_rel_tol",
        ],
        "negative_controls": [
            "stale temperature_C",
            "fault row with positive Id but marked as demag",
            "missing field_probe",
            "stale field_probe_id",
            "wrong field_probe_family",
            "stale field_probe_geometry_digest",
            "missing field_probe_point_xyz_m",
            "wrong observation_component",
            "wrong field_axis_convention",
            "wrong field_sign_convention",
            "wrong field_probe_method",
            "missing field_probe_method",
            "missing averaging_rule",
            "stale field_probe_output_artifact_id",
            "stale field_probe_output_digest",
            "missing field_probe_output_path",
            "stale material_state_artifact_id",
            "stale material_state_digest",
            "missing material_state_artifact_id",
            "stale fault_step_id",
            "missing demag_step_id",
            "missing BEM balance tolerance",
            "missing BEM surface mesh id",
            "stale BEM surface mesh digest",
            "wrong BEM surface row count",
            "missing BEM source-balance artifact id",
            "stale BEM source-balance digest",
            "wrong BEM source convention",
            "missing BEM surface area",
            "missing BEM normal convention",
            "wrong BEM normal convention",
            "missing BEM source unit",
            "missing BEM balance residual value",
            "demag package missing recoil_steps",
            "stale magnet_id",
            "stale Br_T/H_knee_A_per_m/recoil_mu_r material state",
            "one artifact missing material_state while others include it",
            "load-line sweep without minimum_demag_margin_A_per_m or risk label",
        ],
        "slot166_reference": {
            "case_id": "demag_case_166",
            "magnet_id": "pm_spm_A",
            "temperature_C": temp,
            "radia_ngsolve_gate": "pm_demag_margin_screening_package_gate",
            "field_probe_id": "elf_slot286_field_probe_pm_spm_A_demag_axis_v1",
            "field_probe_family": "elf_demag_margin_field_probe",
            "observation_region_id": "pm_spm_A_volume",
            "field_probe_geometry_digest": "sha256:elf_slot326_field_probe_volume_pm_spm_A",
            "field_probe_point_xyz_m": [0.028, 0.0, 0.0],
            "observation_component": "H_parallel_demag_axis",
            "field_axis_convention": "magnetization_axis_positive",
            "field_sign_convention": "negative_h_parallel_is_demag",
            "field_probe_method": "elf_volume_average_h_parallel_probe",
            "averaging_rule": "volume_average",
            "field_probe_output_artifact_id": "elf_slot294_field_probe_table_pm_spm_A_v1",
            "field_probe_output_digest": "sha256:elf_slot294_field_probe_table_pm_spm_A",
            "surface_mesh_id": "bem_surface_mesh_pm_spm_A_v1",
            "surface_mesh_digest": "sha256:bem_surface_mesh_pm_spm_A_v1",
            "surface_row_count": 6,
            "source_balance_artifact_id": "bem_source_balance_pm_spm_A_v1",
            "source_balance_digest": "sha256:bem_source_balance_pm_spm_A_v1",
            "source_convention": "sigma_m_equals_m_dot_n",
            "material_state_artifact_id": "elf_slot334_pm_spm_A_hbrm_hbcn_state_v1.json",
            "material_state_digest": "sha256:elf_slot334_pm_spm_A_hbrm_hbcn_state_v1",
            "load_step_id": "elf_slot342_loadline_hot_120c_v1",
            "fault_step_id": "elf_slot342_negative_id_fault_step_v1",
            "demag_step_id": "elf_slot342_hbcn_demag_step2_v1",
            "rejected_controls": [
                "stale temperature_C",
                "positive Id marked as demag",
                "stale field_probe_id",
                "wrong field_probe_family",
                "stale field_probe_geometry_digest",
                "missing field_probe_point_xyz_m",
                "wrong observation_component",
                "wrong field_axis_convention",
                "wrong field_sign_convention",
                "missing averaging_rule",
                "stale field_probe_output_artifact_id",
                "stale field_probe_output_digest",
                "missing field_probe_output_path",
                "stale BEM source-balance artifact id",
                "stale BEM source-balance digest",
                "wrong BEM source convention",
                "stale material_state_artifact_id",
                "stale material_state_digest",
                "stale fault_step_id",
                "missing demag_step_id",
                "missing BEM balance tolerance",
                "demag package missing recoil_steps",
            ],
        },
        "notebook_policy": (
            "Do not promote a demag-margin notebook row until load-line, "
            "fault-current, BEM source-balance, and demag-package artifacts "
            "share case_id, magnet_id, temperature_C, and any recorded hot "
            "material-state tuple, material-state artifact id/digest, BEM "
            "source-balance artifact id/digest/source convention, plus the field-probe "
            "family, field-probe observation identity, field-probe geometry identity, "
            "field-axis/sign convention, and field-probe output artifact identity when "
            "fault-current rows provide a probe.  Carry load/fault/demag step ids "
            "when rows are promoted from solver-step manifests."
        ),
        "public_boundary": "screening contract only; licensed product field values stay user-local",
    }
    return {
        "schema_version": "elf-python-motor-demag-margin-plan/v1",
        "motor_type": family,
        "temperature_c": temp,
        "br_hot_t_proxy": br_hot,
        "hcj_ka_m": float(hcj_ka_m),
        "hcj_hot_ka_m": hcj_hot_ka_m,
        "h_knee_hot_a_per_m": h_knee_hot_a_per_m,
        "id_min_a_peak": float(id_min_a_peak),
        "demag_field_proxy_ka_m": demag_field_proxy_ka_m,
        "margin_proxy": margin,
        "risk_label": label,
        "loadline_sweep": loadline_rows,
        "loadline_summary": {
            "magnet_len_m": float(magnet_len_m),
            "iron_path_m": float(iron_path_m),
            "iron_mu_r": float(iron_mu_r),
            "mu_rec": float(mu_rec),
            "safe_prefix_count": loadline_risk["safe_prefix_count"],
            "first_unsafe_index": loadline_risk["first_unsafe_index"],
            "first_unsafe_gap_m": loadline_risk["first_unsafe_gap_m"],
            "largest_safe_gap_m": loadline_risk.get("largest_safe_gap_m"),
            "minimum_demag_margin_A_per_m": min(loadline_margins) if loadline_margins else None,
            "risk_label": loadline_risk["risk_label"],
            "risk_summary": loadline_risk,
            "checks": loadline_checks,
        },
        "elf_step_contract": {
            "schema_version": "elf-python-pm-demag-hbrm-hbcn-contract/v1",
            "lint_tool": "elf_python_pm_demag_step_lint",
            "required_hbrm_role": "HBRM defines each recoil/knee curve used by a PM demag step",
            "required_hbcn_role": "HBCN maps material id and step number to the HBRM curve",
            "required_hbcn_steps": [0, 1, 2],
            "recommended_observable_keys": [
                "gap_m",
                "B_gap_T",
                "H_m_A_per_m",
                "step0_H_A_per_m",
                "step1_H_A_per_m",
                "step2_H_A_per_m",
                "H_knee_A_per_m",
                "demag_margin_A_per_m",
                "safe_against_knee",
                "irreversible_demag",
                "recoil_remanence_ratio_proxy",
            ],
            "metadata_gate": "pm_loadline_metadata_gate",
            "radia_ngsolve_gate": "pm_recoil_demag_step_summary",
            "loadline_gate": "pm_temperature_demag_sweep_summary",
            "slot46_reference": {
                "first_unsafe_gap_m": loadline_risk["first_unsafe_gap_m"],
                "safe_prefix_count": loadline_risk["safe_prefix_count"],
                "minimum_demag_margin_A_per_m": min(loadline_margins) if loadline_margins else None,
                "risk_label": loadline_risk["risk_label"],
            },
            "slot102_reference": {
                "step_fields_A_per_m": {"0": -2.0e5, "1": -6.0e5, "2": -3.0e5},
                "H_knee_A_per_m": -5.0e5,
                "irreversible_demag": True,
                "recoil_remanence_ratio_proxy": 0.8,
            },
        },
        "fault_current_screening": fault_current_screening,
        "bem_source_balance_contract": bem_source_balance_contract,
        "run_result_loadline_handoff": run_result_loadline_handoff,
        "demag_package_handoff": demag_package_handoff,
        "demag_margin_screening_package": demag_margin_screening_package,
        "required_observables": [
            "field_probe",
            "flux_linkage",
            "back_emf_constant",
            "convergence_status",
        ],
        "sweep_axes": [
            "temperature_c",
            "negative_id_a_peak",
            "magnet_thickness_mm",
            "magnet_grade_or_hcj",
        ],
        "loadline_checks": [
            "run pm_loadline_metadata_gate before parsing B_gap/H_m/H_knee rows so H units and demag sign are explicit",
            "run pm_bem_surface_normal_metadata_gate before magnetic-charge BEM assembly so outward normals and M dot n signs are explicit",
            "run pm_bem_surface_source_balance_gate so closed PM surface signed source proxy sum_i area_i*(M dot n) is near zero before BEM assembly",
            "record BEM source-balance summary keys surface_mesh_id, surface_mesh_digest, surface_row_count, source_balance_artifact_id, source_balance_digest, source_convention, total_area_m2, normal_convention, source_balance_unit, signed_charge_balance_abs, and signed_charge_balance_rel_tol before demag-margin notebook promotion",
            "record BEM source row identity keys surface_source_artifact_id, magnetization_source_id, material_id, and material_name before accepting sigma_m = M dot n rows",
            "estimate permeance coefficient Pc from magnet length, effective gap, and iron path before the run",
            "record B_gap and H_m=(B_gap-Br)/(mu0*mu_rec) and compare H_m with the irreversible-demag knee",
            "lint PM recoil/knee steps with HBRM/HBCN before running a demag sweep",
            "run pm_recoil_demag_step_summary on steps 0/1/2 before accepting step-2 recovery",
            "promote parsed RunResult rows through run_result_loadline_handoff before showing load-line notebooks",
            "bundle RunResult, load-line metadata, BEM surface metadata, and recoil steps through pm_demag_package_identity_gate before demag notebook promotion",
            "bundle load-line sweep, negative-Id fault screening, BEM source balance, and demag package through pm_demag_margin_screening_package_gate before demag-margin notebook promotion",
            "when a hot material state is recorded, keep Br_T, H_knee_A_per_m, and recoil_mu_r identical across the package",
            "map short-circuit and field-weakening negative-Id rows to the same field_probe and HBCN demag-step contract",
            "record field_probe_output_artifact_id, field_probe_output_digest, and field_probe_output_path for the exported probe table before accepting demag-margin screening rows",
            "treat load-line margin as an upper-bound precheck; product/local field results must confirm the worst magnet element",
        ],
        "quality_gates": [
            "hot Br and Hcj assumptions are recorded",
            "load-line table metadata declares columns, H/B/temperature units, magnetization axis, knee reference, and demag sign convention",
            "PM BEM surface rows declare outward_from_magnet normals and have zero closed-surface signed-charge proxy",
            "PM BEM surface source balance gate passes: sum_i area_i*(M dot n) is near zero for each closed magnet",
            "PM BEM source-balance summary records surface area, normal convention, source unit, absolute balance residual, and relative tolerance",
            "permeance-coefficient load-line precheck is recorded before claiming demag safety",
            "HBRM/HBCN step contract is complete for every PM material id used in a demag sweep",
            "step-2 recovery is checked by a recoil-remanence ratio gate after any knee crossing",
            "RunResult load-line rows have case_id, H/B/temperature units, knee reference, recoil_mu_r, and demag sign convention",
            "RunResult/load-line/BEM/recoil artifacts share case_id and magnet_id before demag notebook use",
            "load-line sweep, fault-current screening, BEM source balance, and demag package share case_id, magnet_id, and temperature_C before demag-margin notebook use",
            "load-line sweep, fault-current screening, BEM source balance, and demag package share the same Br_T/H_knee_A_per_m/recoil_mu_r material state when recorded",
            "field-probe rows record output artifact id, digest, and path before any notebook or LLM handoff reads the demag-margin value",
            "negative d-axis current cases are separated from nominal MTPA cases",
            "irreversible demag claim requires local validated field results",
            "magnet supplier grade data stays separate from public examples unless licensed for publication",
        ],
    }


def build_motor_drive_cycle_plan(
    target_market: str = "robot_drone",
    rated_torque_nm: float = 0.6,
    peak_torque_nm: float = 1.2,
    base_speed_rpm: float = 3500.0,
    max_speed_rpm: float = 12000.0,
) -> dict[str, Any]:
    """Build operating points and weights for drive-cycle evaluation."""
    market = (target_market or "robot_drone").strip().lower()
    if market == "industrial_servo":
        raw_points = [
            ("idle_hold", 0.20, 0.0, 0.15),
            ("rated_move", 1.00, 0.7, 0.45),
            ("accel_peak", 0.65, 1.0, 0.20),
            ("field_weakening", 1.00, 0.35, 0.20),
        ]
    else:
        raw_points = [
            ("idle_spin", 0.20, 0.05, 0.10),
            ("hover", 0.45, 0.45, 0.50),
            ("climb", 0.70, 0.75, 0.25),
            ("burst", 1.00, 1.00, 0.15),
        ]
    points = []
    for name, speed_scale, torque_scale, weight in raw_points:
        torque_ref = peak_torque_nm if torque_scale > 0.9 else rated_torque_nm
        speed = max_speed_rpm * speed_scale if speed_scale > 0.9 else base_speed_rpm * speed_scale
        torque = torque_ref * torque_scale
        points.append(
            {
                "point_id": name,
                "speed_rpm": round(speed, 6),
                "torque_nm": round(torque, 6),
                "weight": weight,
                "mechanical_power_w": round(torque * 2.0 * pi * speed / 60.0, 6),
            }
        )
    return {
        "schema_version": "elf-python-motor-drive-cycle-plan/v1",
        "target_market": market,
        "rated_torque_nm": float(rated_torque_nm),
        "peak_torque_nm": float(peak_torque_nm),
        "base_speed_rpm": float(base_speed_rpm),
        "max_speed_rpm": float(max_speed_rpm),
        "operating_points": points,
        "weighted_outputs": [
            "cycle_efficiency",
            "weighted_total_loss_w",
            "peak_temperature_input_w",
            "worst_voltage_margin",
            "worst_current_margin",
        ],
        "quality_gates": [
            "weights sum to one or are normalized before scoring",
            "run drive_cycle_weighted_efficiency_gate on normalized result rows before ranking cycle_efficiency",
            "peak and continuous points are labeled separately",
            "efficiency map interpolation records nearest solved points",
            "thermal/NVH/stress follow-up uses weighted and worst-case points",
        ],
    }


def build_motor_optimization_study_plan(
    motor_type: str = "spm",
    objective: str = "cycle_efficiency",
    budget: int = 48,
    target_market: str = "robot_drone",
) -> dict[str, Any]:
    """Build a constrained motor optimization plan."""
    family = _infer_motor_type(motor_type, "spm")
    variables = list(MOTOR_DESIGN_VARIABLES.get(family, MOTOR_DESIGN_VARIABLES["spm"]))
    topology = build_motor_topology_parameter_plan(motor_type=family)
    selected = variables[:3] + topology["parameters"][:3]
    return {
        "schema_version": "elf-python-motor-optimization-study-plan/v1",
        "motor_type": family,
        "objective": objective,
        "target_market": target_market,
        "budget": max(int(budget), 1),
        "design_variables": selected,
        "constraints": [
            "torque target is met at required operating points",
            "current and voltage limits are not violated",
            "efficiency-map feasible labels are respected",
            "demag risk label is not red for PM machines",
            "thermal/NVH/stress validation plans are attached before prototype handoff",
            "manufacturing variables remain inside tolerance-ready ranges",
        ],
        "ranking_outputs": [
            "objective_value",
            "constraint_violation_count",
            "best_efficiency_point",
            "cycle_efficiency",
            "torque_ripple_label",
            "material_cost_proxy",
            "validation_readiness_label",
        ],
        "workflow": [
            "build topology parameter plan",
            "build winding layout plan",
            "build efficiency map plan and drive-cycle plan",
            "run DOE or optimizer over selected variables",
            "parse local RunResult into map/loss/dq contracts",
            "rank candidates with explicit constraint labels",
            "promote finalists to NGSolve thermal/NVH/stress validation",
        ],
    }


def build_motor_voltage_field_weakening_plan(
    motor_type: str = "ipm",
    pole_pairs: int = 4,
    dc_bus_v: float = 48.0,
    current_limit_a_peak: float = 40.0,
    speed_min_rpm: float = 500.0,
    speed_max_rpm: float = 12000.0,
    speed_points: int = 7,
    ld_h: float | None = None,
    lq_h: float | None = None,
    pm_flux_wb: float | None = None,
) -> dict[str, Any]:
    """Build a voltage-limit and field-weakening design contract."""
    family = _infer_motor_type(motor_type, "ipm")
    pp = max(int(pole_pairs), 1)
    current_limit = max(float(current_limit_a_peak), 0.0)
    vdc = max(float(dc_bus_v), 1.0)
    v_phase_peak_limit = vdc / (3.0 ** 0.5)
    dq_plan = build_motor_dq_axis_map_plan(
        motor_type=family,
        pole_pairs=pp,
        current_limit_a_peak=current_limit,
        id_points=3,
        iq_points=3,
        ld_h=ld_h,
        lq_h=lq_h,
        pm_flux_wb=pm_flux_wb,
    )
    params = dq_plan["dq_parameters"]
    ld = max(float(params["ld_h"]), 1.0e-9)
    lq = max(float(params["lq_h"]), 1.0e-9)
    psi = float(params["pm_flux_wb"])
    speeds = _linspace(max(float(speed_min_rpm), 0.0), max(float(speed_max_rpm), 0.0), speed_points)
    rows = []
    for speed in speeds:
        omega_m = 2.0 * pi * speed / 60.0
        omega_e = omega_m * pp
        emf_proxy_v = abs(omega_e * psi)
        q_axis_reactance_v = abs(omega_e * lq * current_limit)
        voltage_proxy_v = hypot(emf_proxy_v, q_axis_reactance_v)
        margin_v = v_phase_peak_limit - voltage_proxy_v
        required_negative_id = 0.0
        if margin_v < 0.0 and omega_e > 0.0 and psi > 0.0:
            required_negative_id = min(current_limit, max(0.0, (voltage_proxy_v - v_phase_peak_limit) / (omega_e * ld)))
        rows.append(
            {
                "speed_rpm": round(speed, 6),
                "electrical_frequency_hz": round(speed * pp / 60.0, 6),
                "emf_proxy_v_peak": round(emf_proxy_v, 6),
                "q_axis_reactance_proxy_v_peak": round(q_axis_reactance_v, 6),
                "voltage_proxy_v_peak": round(voltage_proxy_v, 6),
                "voltage_limit_v_peak": round(v_phase_peak_limit, 6),
                "voltage_margin_v_peak": round(margin_v, 6),
                "required_negative_id_a_peak_proxy": round(required_negative_id, 6),
                "region": "field_weakening_required" if required_negative_id > 0 else "voltage_margin_ok",
            }
        )
    return {
        "schema_version": "elf-python-motor-voltage-field-weakening-plan/v1",
        "motor_type": family,
        "pole_pairs": pp,
        "dc_bus_v": vdc,
        "current_limit_a_peak": current_limit,
        "v_phase_peak_limit": v_phase_peak_limit,
        "dq_parameters": params,
        "rows": rows,
        "required_observables": [
            "back_emf_constant",
            "flux_linkage",
            "ld_lq",
            "voltage_margin_proxy",
            "current_margin_proxy",
        ],
        "quality_gates": [
            "voltage limit convention is documented before comparing maps",
            "back-EMF constant is confirmed from local parsed flux linkage",
            "negative Id candidates also pass demag margin screening",
            "field-weakening points are linked to efficiency and thermal checks",
        ],
    }


def build_motor_cogging_ripple_plan(
    motor_type: str = "spm",
    stator_slots: int = 48,
    pole_pairs: int = 4,
    magnet_arc_fraction: float = 0.75,
    skew_fraction: float = 0.0,
) -> dict[str, Any]:
    """Build a cogging torque and torque-ripple reduction contract."""
    family = _infer_motor_type(motor_type, "spm")
    slots = max(int(stator_slots), 3)
    poles = 2 * max(int(pole_pairs), 1)
    cogging_period_slots = slots // gcd(slots, poles)
    cogging_order_mech = slots * poles // gcd(slots, poles)
    mitigation_variables = [
        {"name": "magnet_arc_fraction", "default": float(magnet_arc_fraction), "range": (0.55, 0.95), "affects": ("cogging_torque", "back_emf_constant")},
        {"name": "slot_opening_fraction", "default": 0.20, "range": (0.05, 0.45), "affects": ("cogging_torque", "winding_insertability")},
        {"name": "skew_fraction", "default": float(skew_fraction), "range": (0.0, 1.0), "affects": ("cogging_torque", "torque_ripple", "average_torque")},
        {"name": "current_angle_deg", "default": 0.0, "range": (-80.0, 80.0), "affects": ("torque_ripple", "efficiency")},
    ]
    harmonic_orders = sorted({poles, slots, abs(slots - poles), slots + poles, cogging_order_mech, 2 * cogging_order_mech})
    return {
        "schema_version": "elf-python-motor-cogging-ripple-plan/v1",
        "motor_type": family,
        "stator_slots": slots,
        "poles": poles,
        "cogging_order_mechanical": cogging_order_mech,
        "cogging_period_slots": cogging_period_slots,
        "harmonic_orders": harmonic_orders,
        "mitigation_variables": mitigation_variables,
        "recommended_studies": [
            "static_torque_angle",
            "cogging_torque",
            "back_emf_speed_sweep",
        ],
        "parser_keys": [
            "average_torque_nm",
            "torque_ripple_percent",
            "cogging_torque_peak_to_peak_nm",
            "back_emf_thd_proxy",
        ],
        "quality_gates": [
            "open-circuit cogging and loaded torque ripple are reported separately",
            "torque-angle sampling covers an integer cogging period",
            "average torque loss is reported with every ripple mitigation",
            "airgap harmonic orders are passed to NVH validation",
        ],
    }


def build_motor_airgap_harmonics_nvh_plan(
    motor_type: str = "spm",
    stator_slots: int = 48,
    pole_pairs: int = 4,
    base_speed_rpm: float = 3500.0,
    max_speed_rpm: float = 12000.0,
) -> dict[str, Any]:
    """Build air-gap harmonic and NVH force-order routing."""
    family = _infer_motor_type(motor_type, "spm")
    slots = max(int(stator_slots), 3)
    pp = max(int(pole_pairs), 1)
    poles = 2 * pp
    cogging_order = slots * poles // gcd(slots, poles)
    mechanical_orders = sorted({poles, slots, abs(slots - poles), slots + poles, cogging_order})
    speed_rows = []
    for label, speed in (("base", float(base_speed_rpm)), ("max", float(max_speed_rpm))):
        mech_hz = max(speed, 0.0) / 60.0
        speed_rows.append(
            {
                "label": label,
                "speed_rpm": speed,
                "electrical_frequency_hz": round(mech_hz * pp, 6),
                "slot_pass_frequency_hz": round(mech_hz * slots, 6),
                "force_order_frequencies_hz": [
                    {"order": order, "frequency_hz": round(order * mech_hz, 6)}
                    for order in mechanical_orders
                ],
            }
        )
    return {
        "schema_version": "elf-python-motor-airgap-harmonics-nvh-plan/v1",
        "motor_type": family,
        "stator_slots": slots,
        "pole_pairs": pp,
        "mechanical_force_orders": mechanical_orders,
        "speed_rows": speed_rows,
        "required_observables": [
            "airgap_flux_density_harmonics",
            "radial_force_order_proxy",
            "torque_ripple",
            "cogging_torque",
        ],
        "ngsolve_follow_up": [
            "modal separation check at listed force-order frequencies",
            "structural-acoustic proxy when force order approaches a mode",
            "stress check for skew or sleeve changes used to reduce harmonics",
        ],
        "quality_gates": [
            "force orders are tied to speed and slot/pole combination",
            "orders near known structural modes are flagged before prototype handoff",
            "NVH claims require NGSolve modal/order validation after local electromagnetic parsing",
        ],
    }


def build_motor_thermal_network_plan(
    target_market: str = "robot_drone",
    total_loss_w: float = 25.0,
    ambient_c: float = 25.0,
    cooling_h_w_m2k: float = 35.0,
) -> dict[str, Any]:
    """Build a reduced thermal-network plan for motor design scoring."""
    market = (target_market or "robot_drone").strip().lower()
    loss = max(float(total_loss_w), 0.0)
    cooling = max(float(cooling_h_w_m2k), 1.0)
    nodes = [
        {"node": "winding", "loss_fraction": 0.45, "thermal_resistance_k_per_w": 1.2},
        {"node": "stator_core", "loss_fraction": 0.25, "thermal_resistance_k_per_w": 0.8},
        {"node": "rotor_or_magnet", "loss_fraction": 0.15, "thermal_resistance_k_per_w": 1.6},
        {"node": "case_or_air", "loss_fraction": 0.15, "thermal_resistance_k_per_w": 35.0 / cooling},
    ]
    for node in nodes:
        node_loss = loss * node["loss_fraction"]
        node["loss_w"] = round(node_loss, 6)
        node["temperature_rise_c_proxy"] = round(node_loss * node["thermal_resistance_k_per_w"], 6)
        node["temperature_c_proxy"] = round(float(ambient_c) + node["temperature_rise_c_proxy"], 6)
    return {
        "schema_version": "elf-python-motor-thermal-network-plan/v1",
        "target_market": market,
        "total_loss_w": loss,
        "ambient_c": float(ambient_c),
        "cooling_h_w_m2k": cooling,
        "nodes": nodes,
        "required_inputs": [
            "copper_loss_w",
            "iron_loss_w",
            "magnet_or_rotor_loss_w",
            "mechanical_loss_w",
            "duty_cycle_or_drive_cycle_weights",
        ],
        "ngsolve_follow_up": [
            "convert loss terms to heat-source regions",
            "solve H1 heat equation with cooling boundary",
            "compare worst node temperature against material and magnet limits",
        ],
        "quality_gates": [
            "thermal network is used as screening only",
            "loss fractions are replaced by parsed/local loss terms when available",
            "continuous and peak duty points are evaluated separately",
            "NGSolve thermal validation is required before prototype thermal claims",
        ],
    }


def build_motor_manufacturing_tolerance_plan(
    motor_type: str = "spm",
    airgap_mm: float = 0.8,
    production_intent: str = "prototype_small_lot",
) -> dict[str, Any]:
    """Build a manufacturing tolerance and robustness DOE contract."""
    family = _infer_motor_type(motor_type, "spm")
    gap = max(float(airgap_mm), 0.05)
    intent = (production_intent or "prototype_small_lot").strip().lower()
    if intent not in {"concept", "prototype_small_lot", "mass_production"}:
        intent = "prototype_small_lot"
    scale = 1.0 if intent == "prototype_small_lot" else (0.5 if intent == "concept" else 1.5)
    variables = [
        {"name": "airgap_offset_mm", "default": 0.0, "range": (-0.10 * scale, 0.10 * scale), "affects": ("cogging_torque", "torque_ripple", "radial_force")},
        {"name": "eccentricity_mm", "default": 0.0, "range": (0.0, min(0.25 * gap, 0.20 * scale)), "affects": ("unbalanced_force", "airgap_harmonics")},
        {"name": "magnet_arc_error_deg", "default": 0.0, "range": (-1.5 * scale, 1.5 * scale), "affects": ("back_emf_constant", "cogging_torque")},
        {"name": "slot_opening_error_mm", "default": 0.0, "range": (-0.05 * scale, 0.05 * scale), "affects": ("cogging_torque", "manufacturing_fit")},
        {"name": "stack_length_error_mm", "default": 0.0, "range": (-0.20 * scale, 0.20 * scale), "affects": ("torque", "thermal_mass")},
    ]
    rows = [{"case": "nominal", "changes": {var["name"]: var["default"] for var in variables}}]
    for var in variables:
        low, high = var["range"]
        rows.append({"case": f"{var['name']}_low", "changes": {var["name"]: low}})
        rows.append({"case": f"{var['name']}_high", "changes": {var["name"]: high}})
    return {
        "schema_version": "elf-python-motor-manufacturing-tolerance-plan/v1",
        "motor_type": family,
        "airgap_mm": gap,
        "production_intent": intent,
        "tolerance_variables": variables,
        "doe_rows": rows,
        "required_observables": [
            "back_emf_constant",
            "torque",
            "torque_ripple",
            "cogging_torque",
            "airgap_harmonics",
            "force_order_proxy",
        ],
        "quality_gates": [
            "nominal design is frozen before tolerance DOE",
            "worst-case and one-at-a-time tolerance effects are separated",
            "unbalanced-force/eccentricity cases route to NVH and stress validation",
            "prototype handoff includes inspection dimensions and tolerance labels",
        ],
    }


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


def build_motor_market_brief(
    target_market: str = "robot_drone",
    motor_type: str = "",
    rotor_topology: str = "",
) -> dict[str, Any]:
    """Build a market/application brief for motor-design agents."""
    market_key = (target_market or "robot_drone").strip().lower()
    profile = TARGET_MARKET_PROFILES.get(market_key, TARGET_MARKET_PROFILES["robot_drone"])
    family = _infer_motor_type(motor_type or profile["default_motor_type"], profile["default_motor_type"])
    topology = (rotor_topology or profile["default_rotor_topology"]).strip().lower()
    if topology not in {"outer_rotor", "inner_rotor", "linear", "axial_flux"}:
        topology = profile["default_rotor_topology"]
    objective = "back_emf_target" if family in PM_MOTOR_TYPES else "torque_density"
    if market_key == "robot_drone":
        objective = "ripple_reduction" if "low_ripple" in profile["design_priorities"] else objective
    return {
        "schema_version": "elf-python-motor-market-brief/v1",
        "target_market": market_key,
        "display": profile["display"],
        "motor_type": family,
        "rotor_topology": topology,
        "spec_intake_fields": profile["spec_fields"],
        "design_priorities": profile["design_priorities"],
        "preferred_topologies": profile["preferred_topologies"],
        "recommended_objective": objective,
        "recommended_first_calls": [
            f'elf_python_motor_design_plan("<goal>", motor_type="{family}", objective="{objective}")',
            f'elf_python_meg_generation_plan("<geometry goal>", dimension="2d")',
            f'elf_python_2d_motor_template("{family}")',
            f'elf_python_motor_sweep_matrix(motor_type="{family}", objective="{objective}", budget=9)',
            f'elf_python_motor_observable_contract(motor_type="{family}", study="static_torque_angle")',
        ],
        "user_experience_policy": [
            "End users provide specifications and review drawings/results; they do not need to operate analysis software directly.",
            "The public MCP runner may execute a supported user-local product DLL through an isolated Python ctypes worker after explicit confirmation.",
            "Raw product outputs stay in the selected local work directory; the MCP response is bounded metadata by default.",
        ],
    }


def build_motor_design_agent_handoff(
    goal: str,
    target_market: str = "robot_drone",
    motor_type: str = "spm",
    rotor_topology: str = "outer_rotor",
    continuous_torque_nm: float = 0.0,
    base_speed_rpm: float = 0.0,
    dc_bus_v: float = 0.0,
    outer_diameter_mm: float = 0.0,
    stack_length_mm: float = 0.0,
    cooling_mode: str = "natural_air",
) -> dict[str, Any]:
    """Build a full spec-to-design-agent handoff for motor workflows."""
    brief = build_motor_market_brief(target_market, motor_type, rotor_topology)
    family = brief["motor_type"]
    objective = brief["recommended_objective"]
    design_plan = build_motor_design_plan(goal, motor_type=family, objective=objective)
    dimension = "2d" if rotor_topology in {"outer_rotor", "inner_rotor"} else "3d"
    meg_plan = build_meg_generation_plan(goal, dimension=dimension)
    sweep = build_motor_sweep_matrix(family, objective=objective, budget=9)
    primary_study = design_plan["recommended_studies"][0]
    observable_contract = build_motor_observable_contract(family, primary_study)
    spec_values = {
        "continuous_torque_nm": continuous_torque_nm,
        "base_speed_rpm": base_speed_rpm,
        "dc_bus_v": dc_bus_v,
        "outer_diameter_mm": outer_diameter_mm,
        "stack_length_mm": stack_length_mm,
        "cooling_mode": cooling_mode,
    }
    missing = [key for key, value in spec_values.items() if value in {0, 0.0, ""}]
    ngsolve_multiphysics_route = {
        "nvh": "required NGSolve harmonic/structural-acoustic validation after torque ripple, cogging, and force-order proxies are known",
        "thermal": "required NGSolve thermal validation using loss proxies, duty-cycle data, cooling mode, and material assumptions after local RunResult parsing",
        "stress": "required NGSolve mechanical stress validation for rotor speed, bridge/sleeve margin, magnet retention, shaft, and hub risks",
        "preferred_validation": "public quick checks first, then AGE/numeric electromagnetic trend checks, then NGSolve NVH/thermal/stress validation, then local/private product run comparison",
    }
    return {
        "schema_version": "elf-python-motor-design-agent-handoff/v1",
        "goal": goal,
        "brief": brief,
        "spec_values": spec_values,
        "missing_spec_fields": missing,
        "design_plan": design_plan,
        "meg_generation_plan": meg_plan,
        "sweep_matrix": sweep,
        "observable_contract": observable_contract,
        "deliverables": DESIGN_AGENT_DELIVERABLES,
        "analysis_routing": {
            "elf_magic_local_backend": [
                "author or mutate public .mai/.meg decks",
                "run product solver only in a user-local licensed environment",
                "parse RunResult observables and warnings",
            ],
            "open_validation_backend": [
                "MMM sign/scale quick check",
                "AGE or numeric invariant route for independent trend validation",
                "required NGSolve NVH / thermal / stress validation after observables are parsed",
            ],
            "ngsolve_multiphysics": ngsolve_multiphysics_route,
        },
        "manufacturing_handoff": {
            "drawing_intent": [
                "2D cross-section with rotor/stator/slot/magnet/coil region labels",
                "critical dimensions with units and tolerances to be filled by downstream CAD",
                "magnet polarity and winding phase labels",
            ],
            "bom_intent": [
                "magnet grade placeholder",
                "laminated steel placeholder",
                "coil wire/current density placeholder",
                "shaft/hub/back-iron material placeholder",
            ],
            "prototype_gate": [
                "spec completeness",
                "deck lint PASS",
                "sweep matrix complete",
                "observable contract selected",
                "NGSolve NVH/thermal/stress validation plan selected",
                "validation labels attached",
            ],
        },
        "public_boundary": (
            "This is an agent handoff contract. It does not execute licensed "
            "software, expose product internals, or include raw solver outputs."
        ),
    }


def build_motor_feasibility_study(
    goal: str,
    target_market: str = "robot_drone",
    motor_type: str = "spm",
    production_intent: str = "prototype_small_lot",
) -> dict[str, Any]:
    """Build a feasibility/QA study plan for prototype and small-lot production."""
    brief = build_motor_market_brief(target_market, motor_type, "")
    family = brief["motor_type"]
    objective = brief["recommended_objective"]
    design_plan = build_motor_design_plan(goal, motor_type=family, objective=objective)
    selected_lanes = FEASIBILITY_LANES
    if production_intent not in {"concept", "prototype_small_lot", "mass_production"}:
        production_intent = "prototype_small_lot"
    extra_gates = []
    if production_intent == "mass_production":
        extra_gates = [
            "statistical tolerance and supplier variation plan",
            "thermal/NVH/stress sign-off by accountable downstream reviewers",
            "manufacturing inspection and traceability plan",
        ]
    elif production_intent == "prototype_small_lot":
        extra_gates = [
            "prototype drawing/BOM review",
            "local product-run smoke plus independent trend validation",
            "NGSolve thermal/NVH/stress risk register before procurement",
        ]
    else:
        extra_gates = [
            "concept sign/scale validation",
            "missing spec questions before procurement",
        ]
    return {
        "schema_version": "elf-python-motor-feasibility-study/v1",
        "goal": goal,
        "target_market": brief["target_market"],
        "motor_type": family,
        "production_intent": production_intent,
        "design_objective": objective,
        "lanes": selected_lanes,
        "design_variables": design_plan["design_variables"],
        "extra_quality_gates": extra_gates,
        "mcp_can_do": [
            "normalize specifications",
            "route to public decks and Python facade schemas",
            "prepare local backend RunRequest contracts",
            "define observable parser keys and validation gates",
            "prepare material-variation, required NGSolve NVH/thermal/stress, drawing, BOM, and prototype handoffs",
        ],
        "mcp_cannot_claim_alone": [
            "mass-production warranty",
            "final mechanical stress sign-off",
            "final thermal/NVH qualification",
            "product-license rights or customer contractual permission",
        ],
        "public_boundary": (
            "Feasibility plan only. Product execution, raw run outputs, final "
            "warranty, and contractual sign-off remain local/private or governed "
            "by the parties' agreement."
        ),
    }


def build_motor_material_variation_plan(
    motor_type: str = "spm",
    focus: str = "all",
) -> dict[str, Any]:
    """Build a public material variation plan for motor design studies."""
    family = _infer_motor_type(motor_type, "spm")
    focus_key = (focus or "all").strip().lower()
    if focus_key in {"pm", "permanent_magnet"}:
        focus_key = "magnet"
    groups = MATERIAL_VARIATION_CATALOG
    if focus_key != "all":
        groups = {focus_key: MATERIAL_VARIATION_CATALOG.get(focus_key, ())}
    rows = []
    for group, variables in groups.items():
        for variable in variables:
            rows.append({"group": group, **variable})
    observables = list(MOTOR_DEFAULT_OBSERVABLES.get(family, MOTOR_DEFAULT_OBSERVABLES["spm"]))
    if "loss_proxy" not in observables:
        observables.append("loss_proxy")
    if "field_probe" not in observables:
        observables.append("field_probe")
    return {
        "schema_version": "elf-python-motor-material-variation/v1",
        "motor_type": family,
        "focus": focus_key,
        "variables": rows,
        "recommended_observables": observables,
        "study_rules": [
            "vary one material group at a time before interaction studies",
            "keep geometry fixed for first material sensitivity sweep",
            "record hot/cold or supplier-grade assumptions explicitly",
            "do not claim material qualification from proxy checks alone",
        ],
    }


def build_license_governance_note(
    collaboration_mode: str = "joint_research",
) -> dict[str, Any]:
    """Build a public-safe license/governance note for MCP + product backends."""
    mode = (collaboration_mode or "joint_research").strip().lower()
    if mode not in {"joint_research", "customer_project", "internal_lab", "public_demo"}:
        mode = "joint_research"
    mode_rules = {
        "joint_research": [
            "write down which party may run the licensed backend",
            "write down ownership and publication rules for generated design data",
            "separate public MCP improvements from private product-run outputs",
        ],
        "customer_project": [
            "confirm product-license terms before using a backend for paid prototype work",
            "keep customer specs and run outputs out of the public repository",
            "deliver scrubbed design artifacts only after customer approval",
        ],
        "internal_lab": [
            "keep license seats and run logs inside the lab/private workspace",
            "promote only generic API/schema improvements to public MCP",
        ],
        "public_demo": [
            "use public sample decks and synthetic specs only",
            "do not imply product execution rights or performance warranty",
        ],
    }
    return {
        "schema_version": "elf-python-license-governance/v1",
        "collaboration_mode": mode,
        "topics": LICENSE_GOVERNANCE_TOPICS,
        "mode_rules": mode_rules[mode],
        "public_boundary": (
            "This is not legal advice. It is an engineering governance checklist "
            "for separating public MCP code from licensed product execution and "
            "private project data."
        ),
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
        "meg_generation_path": "llm_2d_template_then_netgen_2d_remesh",
        "hard_validation_rules": [
            "all radii must be strictly increasing per layer",
            "airgap thickness must be positive",
            "angular feature counts must be positive integers",
            "region labels must map to ELF/MAGIC element/material roles",
            "generated .mai must request outputs for requested_observables",
            "template is a draft until deck lint and physics trend checks pass",
        ],
    }
