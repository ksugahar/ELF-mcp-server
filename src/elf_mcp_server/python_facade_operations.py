"""Optimization, cross-check, hand-off and operating-point plans."""

from __future__ import annotations

from math import cos, pi, radians, sin
from typing import Any, Mapping, Sequence

from .python_facade_base import (
    _infer_motor_type,
    _infer_objective,
)
from .python_facade_data import (
    INDUCTION_MOTOR_TYPES,
    PM_MOTOR_TYPES,
    RELUCTANCE_MOTOR_TYPES,
)
from .python_facade_design import (
    build_motor_sweep_matrix,
)
from .python_facade_machine import (
    build_motor_topology_parameter_plan,
    build_motor_winding_layout_plan,
)
from .python_facade_results import (
    _coerce_run_result_payloads,
    _safe_float,
    _try_json_loads,
    parse_run_result_payload,
)


def _score_parsed_observables(parsed: Mapping[str, Any], objective: str, target_back_emf: float = 0.0) -> float:
    torque = _safe_float(parsed.get("torque_value"))
    loss = _safe_float(parsed.get("loss_proxy_value"))
    ripple = _safe_float(parsed.get("torque_ripple_value"))
    cogging = _safe_float(parsed.get("cogging_torque_value"))
    efficiency = _safe_float(parsed.get("cycle_efficiency_value"), _safe_float(parsed.get("efficiency_value")))
    back_emf = _safe_float(parsed.get("back_emf_constant_value"))
    objective_key = _infer_objective(objective, "torque_density")
    if objective_key == "efficiency_map" or objective == "cycle_efficiency":
        return 100.0 * efficiency + 0.10 * torque - 0.02 * loss - 0.20 * ripple
    if objective_key == "back_emf_target" and target_back_emf > 0.0:
        return -abs(back_emf - target_back_emf) - 0.10 * ripple - 0.05 * cogging
    if objective_key == "ripple_reduction":
        return torque - 2.0 * ripple - 5.0 * cogging
    if objective_key == "material_reduction":
        return torque + 0.25 * back_emf - 0.02 * loss
    return torque + 0.10 * back_emf - 0.05 * loss - 0.20 * ripple


def build_motor_optimization_loop(
    motor_type: str = "spm",
    objective: str = "torque_density",
    result_payloads: str | Sequence[Any] | Mapping[str, Any] = (),
    budget: int = 9,
    target_back_emf: float = 0.0,
) -> dict[str, Any]:
    """Rank parsed RunResults and propose the next optimization loop actions."""
    family = _infer_motor_type(motor_type, "spm")
    payload_list = _coerce_run_result_payloads(result_payloads)
    parsed_results = [
        parse_run_result_payload(item, case_id=f"candidate_{index + 1}", motor_type=family)
        for index, item in enumerate(payload_list)
    ]
    ranked = []
    for result in parsed_results:
        score = _score_parsed_observables(result["parsed_observables"], objective, target_back_emf)
        penalty = 5.0 * len(result["warnings"])
        if result["status"] == "FAIL":
            penalty += 100.0
        ranked.append(
            {
                "case_id": result["case_id"],
                "status": result["status"],
                "score": round(score - penalty, 8),
                "raw_score_proxy": round(score, 8),
                "warning_count": len(result["warnings"]),
                "parsed_observables": result["parsed_observables"],
            }
        )
    ranked.sort(key=lambda item: item["score"], reverse=True)
    sweep = build_motor_sweep_matrix(family, objective=objective, budget=budget)
    completed = {item["case_id"] for item in ranked}
    next_rows = [
        row for row in sweep["rows"]
        if row["case"] not in completed
    ][: max(int(budget) - len(parsed_results), 0)]
    best = ranked[0] if ranked else {}
    return {
        "schema_version": "elf-python-motor-optimization-loop/v1",
        "motor_type": family,
        "objective": objective,
        "budget": max(int(budget), 1),
        "completed_results": len(parsed_results),
        "ranked_candidates": ranked,
        "best_candidate": best,
        "next_run_rows": next_rows,
        "loop_status": "ready_for_validation" if ranked and not next_rows else "needs_more_runs",
        "promotion_rules": [
            "only PASS/WARN parsed RunResults are ranked",
            "best candidate must pass observable-contract checks before promotion",
            "promote best candidate to NGSolve thermal/NVH/stress crosscheck",
            "do not publish raw product outputs or private run directories",
        ],
        "public_boundary": "Optimization loop ranks normalized observables only; execution remains user-local.",
    }


def build_motor_ngsolve_result_crosscheck(
    run_result_payload: str | Mapping[str, Any],
    ngsolve_result_payload: str | Mapping[str, Any],
    thermal_limit_c: float = 155.0,
    min_nvh_separation: float = 0.15,
    min_stress_margin: float = 1.5,
) -> dict[str, Any]:
    """Cross-check parsed electromagnetic RunResult against NGSolve runtime JSON."""
    run_result = parse_run_result_payload(run_result_payload)
    ngsolve = _try_json_loads(ngsolve_result_payload)
    lane_results = []
    if isinstance(ngsolve, Mapping):
        raw_results = ngsolve.get("results", [])
        if isinstance(raw_results, Mapping):
            raw_results = [raw_results]
        if isinstance(raw_results, Sequence):
            lane_results = [item for item in raw_results if isinstance(item, Mapping)]
    lane_checks = []
    for result in lane_results:
        lane = str(result.get("lane", "")).lower()
        label = "WARN"
        reason = "lane result parsed"
        if lane == "thermal":
            peak = _safe_float(result.get("peak_temperature_c"))
            label = "PASS" if peak <= thermal_limit_c else "FAIL"
            reason = f"peak_temperature_c={peak} limit={thermal_limit_c}"
        elif lane == "nvh":
            separation = _safe_float(result.get("relative_order_separation"))
            label = "PASS" if separation >= min_nvh_separation else "WARN"
            reason = f"relative_order_separation={separation} threshold={min_nvh_separation}"
        elif lane == "stress":
            margin = _safe_float(result.get("yield_margin_proxy"))
            label = "PASS" if margin >= min_stress_margin else "FAIL"
            reason = f"yield_margin_proxy={margin} threshold={min_stress_margin}"
        lane_checks.append(
            {
                "lane": lane,
                "label": label,
                "reason": reason,
                "ngsolve_result": dict(result),
            }
        )
    if not lane_checks:
        overall = "WARN"
    elif any(item["label"] == "FAIL" for item in lane_checks):
        overall = "FAIL"
    elif any(item["label"] == "WARN" for item in lane_checks) or run_result["status"] != "PASS":
        overall = "WARN"
    else:
        overall = "PASS"
    return {
        "schema_version": "elf-python-motor-ngsolve-crosscheck/v1",
        "overall_status": overall,
        "run_result_status": run_result["status"],
        "case_id": run_result["case_id"],
        "parsed_observables": run_result["parsed_observables"],
        "lane_checks": lane_checks,
        "next_actions": [
            "fix any FAIL lane before prototype handoff",
            "route WARN NVH separation back to cogging/ripple and harmonic-order plans",
            "attach PASS lane labels to drawing/BOM handoff without publishing raw private outputs",
        ],
        "public_boundary": "Crosscheck uses normalized RunResult plus NGSolve runtime JSON only.",
    }


def build_motor_drawing_bom_handoff(
    motor_type: str = "spm",
    rotor_topology: str = "outer_rotor",
    stator_slots: int = 48,
    pole_pairs: int = 4,
    outer_diameter_mm: float = 80.0,
    stack_length_mm: float = 20.0,
    validation_label: str = "needs_local_run",
    run_result_payload: str | Mapping[str, Any] = "",
) -> dict[str, Any]:
    """Build public-safe drawing and BOM handoff content for motor prototypes."""
    family = _infer_motor_type(motor_type, "spm")
    run_result = parse_run_result_payload(run_result_payload, motor_type=family) if run_result_payload else {}
    slots = max(int(stator_slots), 3)
    pp = max(int(pole_pairs), 1)
    topology = build_motor_topology_parameter_plan(
        motor_type=family,
        pole_pairs=pp,
        stator_slots=slots,
        rotor_topology=rotor_topology,
        outer_diameter_mm=outer_diameter_mm,
        stack_length_mm=stack_length_mm,
    )
    winding = build_motor_winding_layout_plan(stator_slots=slots, pole_pairs=pp)
    bom = [
        {"item": "stator_lamination_stack", "quantity": 1, "role": "laminated magnetic core", "spec": "material grade and stack factor TBD by procurement"},
        {"item": "rotor_core_or_hub", "quantity": 1, "role": "rotor magnetic/mechanical path", "spec": rotor_topology},
        {"item": "phase_winding_set", "quantity": 3, "role": "three-phase copper winding", "spec": f"{slots} slots, q={winding['slots_per_pole_per_phase']}"},
        {"item": "shaft_or_mounting_hub", "quantity": 1, "role": "mechanical interface", "spec": "dimension from assembly drawing"},
        {"item": "insulation_and_potting", "quantity": 1, "role": "electrical and thermal support", "spec": "thermal class TBD"},
        {"item": "housing_or_fixture", "quantity": 1, "role": "prototype assembly", "spec": "cooling and mounting mode TBD"},
    ]
    if family in PM_MOTOR_TYPES:
        bom.insert(2, {"item": "permanent_magnets", "quantity": 2 * pp, "role": "field source", "spec": "Br/Hcj grade TBD; demag plan required"})
    if family in INDUCTION_MOTOR_TYPES:
        bom.insert(2, {"item": "rotor_bars_and_end_rings", "quantity": 1, "role": "secondary conductor", "spec": "conductivity and bar geometry TBD"})
    drawing_views = [
        {"view": "assembly_cross_section", "contents": ["stator_yoke", "slots", "airgap", "rotor", "shaft_or_hub"]},
        {"view": "rotor_detail", "contents": ["magnet_or_barrier_or_bar", "retention_or_bridge", "balance_reference"]},
        {"view": "stator_slot_detail", "contents": ["slot_opening", "tooth_width", "winding_layers", "insulation"]},
        {"view": "winding_layout", "contents": ["slot_table", "phase_belts", "coil_pitch"]},
        {"view": "validation_stamp", "contents": ["validation_label", "RunResult status", "NGSolve crosscheck status"]},
    ]
    dimensions = [
        {"name": "outer_diameter_mm", "value": float(outer_diameter_mm), "tolerance": "TBD"},
        {"name": "stack_length_mm", "value": float(stack_length_mm), "tolerance": "TBD"},
        {"name": "stator_slots", "value": slots, "tolerance": "exact count"},
        {"name": "pole_pairs", "value": pp, "tolerance": "exact count"},
        {"name": "airgap_mm", "value": 0.8, "tolerance": "from tolerance plan"},
    ]
    return {
        "schema_version": "elf-python-motor-drawing-bom-handoff/v1",
        "motor_type": family,
        "rotor_topology": rotor_topology,
        "validation_label": validation_label,
        "drawing_views": drawing_views,
        "key_dimensions": dimensions,
        "bom": bom,
        "topology_parameters": topology["parameters"],
        "winding_summary": {
            "slots_per_pole_per_phase": winding["slots_per_pole_per_phase"],
            "coil_pitch_slots": winding["coil_pitch_slots"],
            "winding_factor_proxy": winding["winding_factors"]["fundamental_winding_factor_proxy"],
        },
        "attached_result_summary": {
            "case_id": run_result.get("case_id", ""),
            "status": run_result.get("status", "not_attached"),
            "parsed_observable_keys": sorted(run_result.get("parsed_observables", {}).keys()) if run_result else [],
        },
        "export_intent": [
            "2D DXF sketch from drawing_views",
            "CSV or JSON BOM table",
            "inspection dimension table",
            "validation summary page",
        ],
        "quality_gates": [
            "all dimensions have units and tolerance ownership",
            "BOM material grades are procurement placeholders until approved",
            "drawing package carries validation labels and missing-result warnings",
            "prototype release requires local RunResult and NGSolve crosscheck attachments",
        ],
        "public_boundary": "Drawing/BOM handoff contains design intent only; no private CAD, raw outputs, or supplier-confidential data.",
    }


def _axis_values(low: float, high: float, points: int) -> list[float]:
    count = max(int(points), 1)
    if count == 1:
        return [round(float(low), 8)]
    step = (float(high) - float(low)) / float(count - 1)
    return [round(float(low) + step * index, 8) for index in range(count)]


def build_motor_operating_point_run_queue(
    motor_type: str = "spm",
    objective: str = "efficiency_map",
    torque_min_nm: float = 0.05,
    torque_max_nm: float = 1.0,
    torque_points: int = 4,
    speed_min_rpm: float = 500.0,
    speed_max_rpm: float = 12000.0,
    speed_points: int = 5,
    max_rows: int = 20,
) -> dict[str, Any]:
    """Build concrete local-run rows from an efficiency-map style grid."""
    family = _infer_motor_type(motor_type, "spm")
    torque_axis = _axis_values(torque_min_nm, torque_max_nm, torque_points)
    speed_axis = _axis_values(speed_min_rpm, speed_max_rpm, speed_points)
    requested = ["torque", "loss_proxy", "field_probe", "convergence_status"]
    if family in PM_MOTOR_TYPES or family in {"wound_field_sync", "claw_pole"}:
        requested.append("back_emf_constant")
    if family in RELUCTANCE_MOTOR_TYPES:
        requested.append("ld_lq")
    if family in INDUCTION_MOTOR_TYPES:
        requested.extend(["flux_linkage", "loss_proxy"])
    rows = []
    for speed in speed_axis:
        region = "base_speed_or_below" if speed <= max((speed_min_rpm + speed_max_rpm) / 3.0, speed_min_rpm) else "high_speed"
        for torque in torque_axis:
            rows.append(
                {
                    "case_id": f"op_{len(rows) + 1:03d}",
                    "motor_type": family,
                    "objective": objective,
                    "speed_rpm": speed,
                    "torque_nm": torque,
                    "region": region,
                    "requested_observables": requested,
                    "run_mode": "mutate_public_deck_then_run",
                    "parse_into": [
                        "torque_value",
                        "loss_proxy_value",
                        "efficiency_value",
                        "voltage_margin_value",
                        "current_margin_value",
                    ],
                }
            )
            if len(rows) >= max(int(max_rows), 1):
                break
        if len(rows) >= max(int(max_rows), 1):
            break
    return {
        "schema_version": "elf-python-motor-operating-point-run-queue/v1",
        "motor_type": family,
        "objective": objective,
        "torque_axis_nm": torque_axis,
        "speed_axis_rpm": speed_axis,
        "run_rows": rows,
        "requested_observables": requested,
        "parser_keys": [
            "torque_value",
            "loss_proxy_value",
            "efficiency_value",
            "copper_loss_w",
            "iron_loss_w",
            "magnet_loss_w",
            "rotor_loss_w",
            "voltage_margin_value",
            "current_margin_value",
        ],
        "quality_gates": [
            "every run row has explicit speed, torque, objective, and requested observables",
            "do not rank rows with missing torque or loss observables",
            "promote representative low/base/high speed rows to NGSolve thermal/NVH/stress checks",
            "store raw solver outputs only in the user-local workspace",
        ],
        "public_boundary": "Run queue is a public contract only; execution and raw outputs remain user-local.",
    }


def build_motor_inverter_pwm_harmonic_plan(
    motor_type: str = "spm",
    modulation: str = "svpwm",
    switching_frequency_hz: float = 20000.0,
    fundamental_frequency_hz: float = 400.0,
    dc_bus_v: float = 48.0,
    phase_current_a_rms: float = 10.0,
    max_sideband_order: int = 3,
) -> dict[str, Any]:
    """Plan PWM/current harmonic rows for loss and NVH follow-up."""
    family = _infer_motor_type(motor_type, "spm")
    modulation_key = (modulation or "svpwm").strip().lower()
    current_peak = _safe_float(phase_current_a_rms) * (2.0 ** 0.5)
    base_orders = [1, 5, 7, 11, 13]
    rows = []
    for order in base_orders:
        attenuation = 1.0 if order == 1 else 1.0 / float(order)
        rows.append(
            {
                "kind": "time_harmonic_current",
                "order": order,
                "frequency_hz": round(float(fundamental_frequency_hz) * order, 8),
                "phase_current_a_rms_proxy": round(float(phase_current_a_rms) * attenuation, 8),
                "expected_effect": "fundamental torque" if order == 1 else "torque ripple and AC loss",
            }
        )
    for sideband in range(1, max(int(max_sideband_order), 1) + 1):
        for sign in (-1, 1):
            frequency = float(switching_frequency_hz) + sign * sideband * float(fundamental_frequency_hz)
            if frequency <= 0:
                continue
            rows.append(
                {
                    "kind": "switching_sideband",
                    "order": f"fsw{sign:+d}{sideband}fe",
                    "frequency_hz": round(frequency, 8),
                    "phase_current_a_rms_proxy": round(float(phase_current_a_rms) / (10.0 * sideband), 8),
                    "expected_effect": "eddy-current, magnet, and acoustic sideband screening",
                }
            )
    return {
        "schema_version": "elf-python-motor-inverter-pwm-harmonic-plan/v1",
        "motor_type": family,
        "modulation": modulation_key,
        "switching_frequency_hz": float(switching_frequency_hz),
        "fundamental_frequency_hz": float(fundamental_frequency_hz),
        "dc_bus_v": float(dc_bus_v),
        "phase_current_a_rms": float(phase_current_a_rms),
        "phase_current_a_peak_proxy": round(current_peak, 8),
        "harmonic_rows": rows,
        "required_observables": [
            "loss_proxy",
            "torque_ripple",
            "field_probe",
            "convergence_status",
        ],
        "parser_keys": [
            "copper_loss_w",
            "iron_loss_w",
            "magnet_loss_w",
            "inverter_loss_w",
            "torque_ripple_value",
        ],
        "validation_routes": [
            "AC loss frequency sweep for high-frequency rows",
            "air-gap harmonic NVH plan for torque/force orders",
            "thermal network update with separated inverter and electromagnetic losses",
        ],
        "quality_gates": [
            "separate sinusoidal fundamental results from PWM sideband screening",
            "report switching frequency, modulation, bus voltage, and current units with every row",
            "do not merge inverter loss into electromagnetic loss without an explicit loss term",
        ],
        "public_boundary": "PWM plan contains public operating contracts only; waveform files and raw outputs remain local.",
    }


def build_motor_saturation_inductance_map_plan(
    motor_type: str = "ipm",
    pole_pairs: int = 4,
    current_limit_a_peak: float = 60.0,
    current_points: int = 4,
    angle_points: int = 7,
    ld_unsat_h: float | None = None,
    lq_unsat_h: float | None = None,
    pm_flux_wb: float | None = None,
) -> dict[str, Any]:
    """Build a current-amplitude and angle map for saturated Ld/Lq tracking."""
    family = _infer_motor_type(motor_type, "ipm")
    pp = max(int(pole_pairs), 1)
    limit = max(float(current_limit_a_peak), 1.0e-9)
    current_axis = _axis_values(limit / max(int(current_points), 1), limit, current_points)
    angle_axis = _axis_values(-70.0, 70.0, angle_points)
    ld0 = float(ld_unsat_h) if ld_unsat_h is not None else (0.00075 if family in RELUCTANCE_MOTOR_TYPES else 0.0012)
    lq0 = float(lq_unsat_h) if lq_unsat_h is not None else (0.00155 if family in RELUCTANCE_MOTOR_TYPES else 0.0012)
    psi = float(pm_flux_wb) if pm_flux_wb is not None else (0.045 if family in PM_MOTOR_TYPES else 0.0)
    rows = []
    for current in current_axis:
        saturation = min((current / limit) ** 1.4, 1.0)
        ld = ld0 * (1.0 - 0.22 * saturation)
        lq = lq0 * (1.0 - 0.10 * saturation)
        for angle in angle_axis:
            id_axis = -current * sin(radians(angle))
            iq_axis = current * cos(radians(angle))
            torque = 1.5 * pp * (psi * iq_axis + (ld - lq) * id_axis * iq_axis)
            rows.append(
                {
                    "case_id": f"sat_{len(rows) + 1:03d}",
                    "current_a_peak": round(current, 8),
                    "angle_deg_from_q_axis": round(angle, 8),
                    "id_axis_a_peak": round(id_axis, 8),
                    "iq_axis_a_peak": round(iq_axis, 8),
                    "ld_h_proxy": round(ld, 12),
                    "lq_h_proxy": round(lq, 12),
                    "saliency_ratio_proxy": round(lq / max(ld, 1.0e-18), 8),
                    "torque_nm_proxy": round(torque, 8),
                }
            )
    return {
        "schema_version": "elf-python-motor-saturation-inductance-map-plan/v1",
        "motor_type": family,
        "pole_pairs": pp,
        "current_limit_a_peak": limit,
        "current_axis_a_peak": current_axis,
        "angle_axis_deg_from_q_axis": angle_axis,
        "unsaturated_reference": {
            "ld_h": ld0,
            "lq_h": lq0,
            "pm_flux_wb": psi,
        },
        "map_rows": rows,
        "parser_keys": [
            "ld_value_h",
            "lq_value_h",
            "ld_lq_value",
            "torque_value",
            "flux_linkage_value",
            "field_probe",
        ],
        "quality_gates": [
            "track Ld and Lq as functions of current amplitude, not only one nominal point",
            "separate PM torque and reluctance torque in postprocessing",
            "flag any row with missing convergence status before MTPA or field-weakening use",
            "promote high-current negative-Id rows to demagnetization checks",
        ],
        "public_boundary": "Saturation map is a planning and parsing contract; nonlinear solve outputs remain local.",
    }


def build_motor_rotor_stress_retention_plan(
    motor_type: str = "spm",
    rotor_topology: str = "outer_rotor",
    max_speed_rpm: float = 12000.0,
    rotor_outer_radius_mm: float = 36.0,
    bridge_thickness_mm: float = 1.0,
    sleeve_thickness_mm: float = 0.0,
    rotor_density_kg_m3: float = 7800.0,
    yield_strength_mpa: float = 450.0,
) -> dict[str, Any]:
    """Build high-speed rotor stress and retention screening gates."""
    family = _infer_motor_type(motor_type, "spm")
    radius_m = max(float(rotor_outer_radius_mm), 1.0e-9) / 1000.0
    omega = 2.0 * pi * max(float(max_speed_rpm), 0.0) / 60.0
    tip_speed = omega * radius_m
    hoop = float(rotor_density_kg_m3) * omega * omega * radius_m * radius_m / 1.0e6
    bridge_factor = max(float(bridge_thickness_mm), 0.1) / 1.0
    sleeve_factor = 1.0 + max(float(sleeve_thickness_mm), 0.0) / 2.0
    margin = float(yield_strength_mpa) * bridge_factor * sleeve_factor / max(hoop, 1.0e-9)
    if margin >= 2.0:
        label = "green"
    elif margin >= 1.2:
        label = "amber"
    else:
        label = "red"
    return {
        "schema_version": "elf-python-motor-rotor-stress-retention-plan/v1",
        "motor_type": family,
        "rotor_topology": rotor_topology,
        "max_speed_rpm": float(max_speed_rpm),
        "rotor_outer_radius_mm": float(rotor_outer_radius_mm),
        "bridge_thickness_mm": float(bridge_thickness_mm),
        "sleeve_thickness_mm": float(sleeve_thickness_mm),
        "tip_speed_m_s": round(tip_speed, 8),
        "hoop_stress_mpa_proxy": round(hoop, 8),
        "retention_margin_proxy": round(margin, 8),
        "risk_label": label,
        "required_observables": [
            "speed_rpm",
            "peak_stress_mpa",
            "yield_margin_proxy",
            "convergence_status",
        ],
        "ngsolve_follow_up": [
            "axisymmetric or 3D rotor stress solve at max_speed_rpm",
            "bridge and magnet-retention stress concentration check",
            "thermal expansion sensitivity if sleeve or adhesive is present",
        ],
        "quality_gates": [
            "do not approve high-speed operation from electromagnetic results alone",
            "red or amber margin must update topology parameters before prototype handoff",
            "attach NGSolve stress lane PASS label to drawing/BOM validation stamp",
        ],
        "public_boundary": "Stress plan is a screening contract; detailed CAD, material certs, and solver outputs remain local.",
    }


def build_motor_validation_scorecard(
    run_result_payload: str | Mapping[str, Any],
    ngsolve_result_payload: str | Mapping[str, Any] = "{}",
    required_observables: Sequence[str] = ("torque", "loss_proxy", "efficiency"),
    drawing_bom_payload: str | Mapping[str, Any] = "",
) -> dict[str, Any]:
    """Combine normalized results and validation lanes into one promotion scorecard."""
    run_result = parse_run_result_payload(
        run_result_payload,
        requested_observables=required_observables,
    )
    crosscheck = build_motor_ngsolve_result_crosscheck(run_result, ngsolve_result_payload)
    drawing = _try_json_loads(drawing_bom_payload) if drawing_bom_payload else {}
    parsed_keys = set(run_result["parsed_observables"].keys())
    required = [str(item).strip().lower() for item in required_observables if str(item).strip()]
    gate_results = []

    def add_gate(name: str, label: str, detail: str, points: int) -> None:
        gate_results.append({"gate": name, "label": label, "detail": detail, "points": points})

    add_gate(
        "run_result_status",
        run_result["status"],
        f"RunResult status is {run_result['status']}",
        20 if run_result["status"] == "PASS" else 8 if run_result["status"] == "WARN" else 0,
    )
    missing = run_result["missing_requested_observables"]
    add_gate(
        "required_observables",
        "PASS" if not missing else "WARN",
        "all required observables parsed" if not missing else "missing: " + ", ".join(missing),
        20 if not missing else 8,
    )
    lane_labels = [item["label"] for item in crosscheck["lane_checks"]]
    if not lane_labels:
        add_gate("ngsolve_lanes", "WARN", "no NGSolve lane results attached", 5)
    elif any(label == "FAIL" for label in lane_labels):
        add_gate("ngsolve_lanes", "FAIL", "one or more NGSolve lanes failed", 0)
    elif any(label == "WARN" for label in lane_labels):
        add_gate("ngsolve_lanes", "WARN", "one or more NGSolve lanes need attention", 14)
    else:
        add_gate("ngsolve_lanes", "PASS", "all attached NGSolve lanes passed", 25)
    has_loss_split = any(key in parsed_keys for key in {"copper_loss_w", "iron_loss_w", "magnet_loss_w", "rotor_loss_w"})
    add_gate(
        "loss_separation",
        "PASS" if has_loss_split else "WARN",
        "loss terms are separated" if has_loss_split else "only aggregate loss parsed",
        12 if has_loss_split else 5,
    )
    drawing_status = "not_attached"
    if isinstance(drawing, Mapping):
        drawing_status = str(drawing.get("validation_label") or drawing.get("status") or drawing_status)
    add_gate(
        "prototype_handoff",
        "PASS" if drawing_status not in {"", "not_attached", "needs_local_run"} else "WARN",
        f"drawing/BOM status: {drawing_status}",
        10 if drawing_status not in {"", "not_attached", "needs_local_run"} else 3,
    )
    score = sum(item["points"] for item in gate_results)
    if any(item["label"] == "FAIL" for item in gate_results):
        overall = "FAIL"
    elif score >= 75 and all(item["label"] == "PASS" for item in gate_results[:3]):
        overall = "PASS"
    else:
        overall = "WARN"
    promotion = "promote_to_release_candidate" if overall == "PASS" else "continue_validation_loop"
    return {
        "schema_version": "elf-python-motor-validation-scorecard/v1",
        "overall_status": overall,
        "score": score,
        "promotion_decision": promotion,
        "case_id": run_result["case_id"],
        "parsed_observable_keys": sorted(parsed_keys),
        "gate_results": gate_results,
        "crosscheck_status": crosscheck["overall_status"],
        "next_actions": [
            "fill missing observables before ranking" if missing else "rank candidate against objective",
            "attach NGSolve thermal/NVH/stress lanes before prototype release" if not lane_labels else "review any WARN/FAIL NGSolve lane",
            "separate losses for efficiency-map and thermal claims" if not has_loss_split else "propagate separated losses to thermal network",
            "attach drawing/BOM validation label before external handoff",
        ],
        "public_boundary": "Scorecard uses normalized labels and observables only; raw solver output and private provenance stay local.",
    }
