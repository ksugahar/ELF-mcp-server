"""Public ELF/MAGIC Python facade contracts and dry-run lints.

The functions in this module are deliberately solver-free. They define the
public API vocabulary, validate typed request dictionaries, and lint .mai text
before a user-local backend receives a run request. The python_facade_* modules
hold the plans, parsers and formatters; their names are re-exported here.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Mapping, Sequence
import re

from .python_facade_base import (
    DeckBundle,
    MaterialSpec,
    MotorSpec,
    RunRequest,
    RunResult,
    StudySpec,
    WindingSpec,
    _as_sequence,
    _infer_motor_type,
    _infer_objective,
    _issue,
    _positive_number,
)
from .python_facade_data import (
    DESIGN_AGENT_DELIVERABLES,
    FEASIBILITY_LANES,
    INDUCTION_MOTOR_TYPES,
    LICENSE_GOVERNANCE_TOPICS,
    MATERIAL_VARIATION_CATALOG,
    MOTOR_DEFAULT_OBSERVABLES,
    MOTOR_DESIGN_OBJECTIVES,
    MOTOR_DESIGN_VARIABLES,
    MOTOR_TYPES,
    OBSERVABLES,
    OBSERVABLE_MARKERS,
    PM_MOTOR_TYPES,
    RELUCTANCE_MOTOR_TYPES,
    RUN_MODES,
    STUDY_TYPES,
    TARGET_MARKET_PROFILES,
)
from .python_facade_design import (
    LOSS_OBSERVABLE_KEYS,
    _efficiency_from_observables,
    _efficiency_map_quality_gate_results,
    _gate_status,
    _levels_for_variable,
    _linspace,
    _loss_terms_from_observables,
    _nearest_axis_index,
    _total_loss_from_observables,
    build_induction_motor_slip_sweep_plan,
    build_meg_generation_plan,
    build_motor_design_plan,
    build_motor_efficiency_map_from_results,
    build_motor_efficiency_map_plan,
    build_motor_loss_model_contract,
    build_motor_sweep_matrix,
    build_motor_torque_speed_envelope,
)
from .python_facade_format import (
    format_2d_motor_template,
    format_deck_lint,
    format_induction_motor_slip_sweep_plan,
    format_meg_generation_plan,
    format_motor_airgap_harmonics_nvh_plan,
    format_motor_cogging_ripple_plan,
    format_motor_demag_margin_plan,
    format_motor_design_agent_handoff,
    format_motor_design_plan,
    format_motor_dq_axis_map_plan,
    format_motor_drawing_bom_handoff,
    format_motor_drive_cycle_plan,
    format_motor_efficiency_map_plan,
    format_motor_efficiency_map_result,
    format_motor_feasibility_study,
    format_motor_inverter_pwm_harmonic_plan,
    format_motor_loss_model_contract,
    format_motor_manufacturing_tolerance_plan,
    format_motor_market_brief,
    format_motor_material_variation_plan,
    format_motor_mtpa_search_plan,
    format_motor_ngsolve_result_crosscheck,
    format_motor_observable_contract,
    format_motor_operating_point_run_queue,
    format_motor_optimization_loop,
    format_motor_optimization_study_plan,
    format_motor_rotor_stress_retention_plan,
    format_motor_saturation_inductance_map_plan,
    format_motor_spec_lint,
    format_motor_sweep_matrix,
    format_motor_thermal_network_plan,
    format_motor_topology_parameter_plan,
    format_motor_torque_speed_envelope,
    format_motor_validation_scorecard,
    format_motor_voltage_field_weakening_plan,
    format_motor_winding_layout_plan,
    format_pm_demag_step_lint,
    format_python_api_schema,
    format_reluctance_motor_design_plan,
    format_run_request_contract,
    format_run_result_parse,
    format_run_result_path_parse,
)
from .python_facade_machine import (
    _default_dq_parameters,
    _dq_torque_terms,
    _pm_loadline_row,
    _summarize_pm_loadline_risk,
    build_2d_motor_template,
    build_license_governance_note,
    build_motor_airgap_harmonics_nvh_plan,
    build_motor_cogging_ripple_plan,
    build_motor_demag_margin_plan,
    build_motor_design_agent_handoff,
    build_motor_dq_axis_map_plan,
    build_motor_drive_cycle_plan,
    build_motor_feasibility_study,
    build_motor_manufacturing_tolerance_plan,
    build_motor_market_brief,
    build_motor_material_variation_plan,
    build_motor_mtpa_search_plan,
    build_motor_observable_contract,
    build_motor_optimization_study_plan,
    build_motor_thermal_network_plan,
    build_motor_topology_parameter_plan,
    build_motor_voltage_field_weakening_plan,
    build_motor_winding_layout_plan,
    build_reluctance_motor_design_plan,
)
from .python_facade_operations import (
    _axis_values,
    _score_parsed_observables,
    build_motor_drawing_bom_handoff,
    build_motor_inverter_pwm_harmonic_plan,
    build_motor_ngsolve_result_crosscheck,
    build_motor_operating_point_run_queue,
    build_motor_optimization_loop,
    build_motor_rotor_stress_retention_plan,
    build_motor_saturation_inductance_map_plan,
    build_motor_validation_scorecard,
)
from .python_facade_results import (
    FORCE_PER_LENGTH_KEYS,
    FORCE_TOTAL_KEYS,
    RESULT_FILE_SUFFIXES,
    RESULT_PATH_MAX_DIRECTORIES,
    RESULT_PATH_MAX_FILES,
    RESULT_PATH_ROOT_ENV,
    RESULT_TEXT_MAX_BYTES,
    RUN_RESULT_ALLOWED_KEYS,
    _coerce_result_scalar,
    _coerce_run_result_payloads,
    _force_metadata_checks,
    _is_number_like,
    _normalize_force_unit,
    _normalize_observable_key,
    _parse_run_result_text_records,
    _path_parse_failure,
    _read_result_text,
    _resolve_allowed_run_path,
    _safe_float,
    _split_result_table_lines,
    _try_json_loads,
    parse_run_result_path,
    parse_run_result_payload,
)


def build_motor_spec_template(motor_type: str = "spm") -> dict[str, Any]:
    """Return a JSON-compatible MotorSpec template."""
    family = motor_type.strip().lower() or "spm"
    if family not in MOTOR_TYPES:
        family = "spm"
    observables = MOTOR_DEFAULT_OBSERVABLES.get(family, MOTOR_DEFAULT_OBSERVABLES["spm"])
    study_name = "induction_slip_loss" if family in INDUCTION_MOTOR_TYPES else "static_flux_linkage"
    if family in PM_MOTOR_TYPES:
        study_name = "back_emf_speed_sweep"
    if family in {"srm", "synrm", "pm_assisted_synrm", "stepper", "commutator_dc"}:
        study_name = "static_torque_angle"
    spec = MotorSpec(
        motor_type=family,
        pole_pairs=4,
        stator_slots=48,
        rotor_topology=f"{family}_reference_topology",
        airgap_m=1.0e-3,
        stack_length_m=0.05,
        materials=(
            MaterialSpec(name="stator_core", role="laminated_iron", model="bh_curve", mu_r=1000.0),
            MaterialSpec(name="rotor_core", role="rotor_iron", model="bh_curve", mu_r=1000.0),
            MaterialSpec(name="airgap", role="air", model="linear", mu_r=1.0),
        ),
        windings=(
            WindingSpec(name="phase_a", phase="A", turns=50.0, current_a_peak=10.0),
            WindingSpec(name="phase_b", phase="B", turns=50.0, current_a_peak=-5.0),
            WindingSpec(name="phase_c", phase="C", turns=50.0, current_a_peak=-5.0),
        ),
        studies=(StudySpec(name=study_name, observables=tuple(observables)),),
    )
    data = asdict(spec)
    data["recommended_observables"] = list(observables)
    data["design_variables"] = list(MOTOR_DESIGN_VARIABLES.get(family, MOTOR_DESIGN_VARIABLES["spm"]))
    return data


def python_api_schema() -> dict[str, Any]:
    """Return the public facade vocabulary as a JSON-compatible schema."""
    return {
        "schema_version": "elf-python-facade-schema/v1",
        "policy": {
            "product_python_required": False,
            "product_python_role": "reference",
            "vendor_dll_mutable_by_public_package": False,
            "public_facade_can_extend_api": True,
            "solver_execution": "user_local_backend_only",
        },
        "enums": {
            "motor_types": list(MOTOR_TYPES),
            "study_types": list(STUDY_TYPES),
            "observables": list(OBSERVABLES),
            "run_modes": list(RUN_MODES),
            "design_objectives": list(MOTOR_DESIGN_OBJECTIVES),
        },
        "objects": {
            "DesignVariable": [
                "name",
                "unit",
                "default",
                "range",
                "affects",
            ],
            "MotorSpec": [
                "motor_type",
                "pole_pairs",
                "stator_slots",
                "rotor_topology",
                "airgap_m",
                "stack_length_m",
                "materials",
                "windings",
                "studies",
            ],
            "DeckBundle": [
                "case_id",
                "mai_text",
                "meg_text",
                "source_public_deck_paths",
                "validation_label",
                "requested_observables",
            ],
            "RunRequest": [
                "goal",
                "run_mode",
                "deck",
                "requested_observables",
                "timeout_seconds",
                "keep_outputs",
                "privacy_policy",
            ],
            "RunResult": [
                "case_id",
                "status",
                "generated_files",
                "parsed_observables",
                "warnings",
                "validation_labels",
            ],
            "RunResultParser": [
                "case_id",
                "status",
                "parsed_observables",
                "warnings",
                "missing_requested_observables",
            ],
            "RunResultPathParser": [
                "source_label",
                "files_scanned",
                "parsed_results",
                "combined_observables",
                "warnings",
            ],
            "EfficiencyMapResult": [
                "map_axes",
                "eta_grid",
                "total_loss_w_grid",
                "torque_error_nm_grid",
                "best_efficiency_point",
                "coverage",
                "quality_gate_results",
            ],
            "OptimizationLoop": [
                "ranked_candidates",
                "best_candidate",
                "next_run_rows",
                "promotion_rules",
            ],
            "NGSolveResultCrosscheck": [
                "overall_status",
                "run_result_status",
                "lane_checks",
                "next_actions",
            ],
            "DrawingBOMHandoff": [
                "drawing_views",
                "key_dimensions",
                "bom",
                "winding_summary",
                "quality_gates",
            ],
            "OperatingPointRunQueue": [
                "run_rows",
                "requested_observables",
                "parser_keys",
                "quality_gates",
            ],
            "InverterPWMHarmonicPlan": [
                "modulation",
                "switching_frequency_hz",
                "harmonic_rows",
                "required_observables",
                "validation_routes",
            ],
            "SaturationInductanceMapPlan": [
                "current_axis_a_peak",
                "angle_axis_deg_from_q_axis",
                "map_rows",
                "parser_keys",
                "quality_gates",
            ],
            "RotorStressRetentionPlan": [
                "max_speed_rpm",
                "tip_speed_m_s",
                "hoop_stress_mpa_proxy",
                "retention_margin_proxy",
                "ngsolve_follow_up",
            ],
            "MotorValidationScorecard": [
                "overall_status",
                "score",
                "gate_results",
                "promotion_decision",
                "next_actions",
            ],
            "MotorDesignPlan": [
                "goal",
                "motor_type",
                "objective",
                "design_variables",
                "primary_observables",
                "recommended_studies",
                "validation_gates",
            ],
            "SweepMatrix": [
                "active_variables",
                "observables",
                "rows",
                "postprocess_rules",
            ],
            "ObservableContract": [
                "observables",
                "elf_markers",
                "run_result_keys",
                "parser_observable_keys",
                "validation_checks",
                "age_targets",
            ],
        },
    }


def validate_motor_spec_dict(spec: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a MotorSpec-like mapping without needing product code."""
    issues: list[dict[str, str]] = []
    required = python_api_schema()["objects"]["MotorSpec"]
    for field_name in required:
        if field_name not in spec:
            issues.append(_issue("ERROR", field_name, "missing required MotorSpec field"))

    motor_type = str(spec.get("motor_type", "")).strip().lower()
    if motor_type and motor_type not in MOTOR_TYPES:
        issues.append(_issue("ERROR", "motor_type", f"unknown motor type {motor_type!r}"))
    for field_name in ("pole_pairs", "stator_slots", "airgap_m", "stack_length_m"):
        if field_name in spec and not _positive_number(spec, field_name):
            issues.append(_issue("ERROR", field_name, "must be a positive number"))

    studies = _as_sequence(spec.get("studies"))
    if not studies:
        issues.append(_issue("ERROR", "studies", "at least one StudySpec is required"))
    for index, study in enumerate(studies):
        if not isinstance(study, Mapping):
            issues.append(_issue("ERROR", f"studies[{index}]", "study must be an object"))
            continue
        name = str(study.get("name", "")).strip()
        if name and name not in STUDY_TYPES:
            issues.append(_issue("WARN", f"studies[{index}].name", "study is not in the public vocabulary"))
        for obs in _as_sequence(study.get("observables")):
            obs_name = str(obs).strip()
            if obs_name and obs_name not in OBSERVABLES:
                issues.append(
                    _issue("WARN", f"studies[{index}].observables", f"unknown observable {obs_name!r}")
                )

    recommended = MOTOR_DEFAULT_OBSERVABLES.get(motor_type, ())
    return {
        "schema_version": "elf-python-motor-spec-lint/v1",
        "status": "FAIL" if any(i["severity"] == "ERROR" for i in issues) else "PASS",
        "motor_type": motor_type or "unspecified",
        "recommended_observables": list(recommended),
        "issues": issues,
    }


def _active_upper_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("*"):
            continue
        lines.append(re.sub(r"\s+", " ", stripped.upper()))
    return lines


def lint_mai_text(mai_text: str, requested_observables: Sequence[str] = ()) -> dict[str, Any]:
    """Dry-run lint public .mai text against requested observables."""
    upper_text = "\n".join(_active_upper_lines(mai_text))
    issues: list[dict[str, str]] = []
    if "USE MAGIC" not in upper_text:
        issues.append(_issue("ERROR", "mai_text", "expected USE MAGIC for motor/product magnetics deck"))
    if not re.search(r"(^|\n)PRE\b", upper_text):
        issues.append(_issue("ERROR", "mai_text", "missing PRE block"))
    if not re.search(r"(^|\n)SOL MOM[EC]\b", upper_text):
        issues.append(_issue("ERROR", "mai_text", "missing primary SOL MOME or SOL MOMC block"))
    if "DMEG" not in upper_text:
        issues.append(_issue("WARN", "mai_text", "DMEG marker not found; generated .meg/.mag linkage may be unclear"))

    normalized_observables = [str(o).strip().lower() for o in requested_observables if str(o).strip()]
    for observable in normalized_observables:
        if observable not in OBSERVABLES:
            issues.append(_issue("WARN", "requested_observables", f"unknown observable {observable!r}"))
            continue
        markers = OBSERVABLE_MARKERS.get(observable, ())
        for pattern in markers:
            if not re.search(pattern, upper_text):
                issues.append(
                    _issue(
                        "WARN",
                        observable,
                        f"observable may need marker matching {pattern!r}",
                    )
                )

    return {
        "schema_version": "elf-python-mai-lint/v1",
        "status": "FAIL" if any(i["severity"] == "ERROR" for i in issues) else "PASS",
        "requested_observables": normalized_observables,
        "detected": {
            "sol_blocks": re.findall(r"(^|\n)SOL\s+([A-Z0-9]+)", upper_text),
            "has_flum": "FLUM" in upper_text,
            "has_field_output": "SOL FIEL" in upper_text,
            "has_force_output": any(token in upper_text for token in ("SOL FORC", "SOL FORT", "SOL FIXB")),
            "has_ac_markers": any(token in upper_text for token in ("FREQ", "OHM2", "SOL MOMC")),
            "has_hbrm": "HBRM" in upper_text,
            "has_hbcn": "HBCN" in upper_text,
        },
        "issues": issues,
    }


def lint_pm_demag_step_contract(mai_text: str) -> dict[str, Any]:
    """Lint the ELF/MAGIC PM demagnetization 3-step HBRM/HBCN contract.

    This is a public, solver-free preflight.  It checks whether active `.mai`
    lines declare recoil data with `HBRM` and whether at least one material id
    has `HBCN` assignments for steps 0, 1, and 2.
    """

    upper_lines = _active_upper_lines(mai_text)
    hbrm_rows: list[dict[str, Any]] = []
    hbcn_rows: list[dict[str, Any]] = []
    issues: list[dict[str, str]] = []
    for line in upper_lines:
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "HBRM" and len(parts) >= 4:
            try:
                hbrm_rows.append({
                    "curve_id": int(float(parts[1])),
                    "recoil_mu": float(parts[2]),
                    "bmax_t": float(parts[3]),
                })
            except ValueError:
                issues.append(_issue("ERROR", "HBRM", f"could not parse HBRM line: {line}"))
        elif parts[0] == "HBRM":
            issues.append(_issue("ERROR", "HBRM", f"HBRM requires curve_id recoil_mu Bmax: {line}"))
        if parts[0] == "HBCN" and len(parts) >= 4:
            try:
                hbcn_rows.append({
                    "mid": int(float(parts[1])),
                    "step": int(float(parts[2])),
                    "curve_id": int(float(parts[3])),
                })
            except ValueError:
                issues.append(_issue("ERROR", "HBCN", f"could not parse HBCN line: {line}"))
        elif parts[0] == "HBCN":
            issues.append(_issue("ERROR", "HBCN", f"HBCN requires MID STEP curve_id: {line}"))

    steps_by_mid: dict[int, set[int]] = {}
    curves_by_mid_step: dict[str, int] = {}
    for row in hbcn_rows:
        steps_by_mid.setdefault(row["mid"], set()).add(row["step"])
        curves_by_mid_step[f"{row['mid']}:{row['step']}"] = row["curve_id"]
    complete_mids = [
        mid for mid, steps in sorted(steps_by_mid.items())
        if {0, 1, 2}.issubset(steps)
    ]
    hbrm_curves = {row["curve_id"] for row in hbrm_rows}
    hbcn_curves = {row["curve_id"] for row in hbcn_rows}
    missing_recoil_curves = sorted(curve for curve in hbcn_curves if curve not in hbrm_curves)
    if not hbrm_rows:
        issues.append(_issue("ERROR", "HBRM", "missing HBRM recoil definition for PM demagnetization"))
    if not hbcn_rows:
        issues.append(_issue("ERROR", "HBCN", "missing HBCN per-step B-H curve assignment"))
    if not complete_mids:
        issues.append(_issue("ERROR", "HBCN", "no material id has all steps 0, 1, and 2 assigned"))
    if missing_recoil_curves:
        issues.append(
            _issue(
                "WARN",
                "HBRM/HBCN",
                "HBCN references curves without HBRM recoil rows: "
                + ", ".join(str(curve) for curve in missing_recoil_curves),
            )
        )

    return {
        "schema_version": "elf-python-pm-demag-step-lint/v1",
        "status": "FAIL" if any(i["severity"] == "ERROR" for i in issues) else "PASS",
        "detected": {
            "hbrm_rows": hbrm_rows,
            "hbcn_rows": hbcn_rows,
            "complete_three_step_mids": complete_mids,
            "missing_recoil_curves": missing_recoil_curves,
            "curves_by_mid_step": curves_by_mid_step,
        },
        "contract": [
            "step 0: nominal/no opposing field",
            "step 1: opposing field or shifted temperature curve applied",
            "step 2: field/temperature removed and recoil remanence ratio inherited",
            "HBRM supplies recoil_mu and Bmax for the B-H curve",
            "HBCN maps material id and step to the B-H curve used by that step",
            "map steps 0/1/2 to radia-ngsolve pm_recoil_demag_step_summary before claiming recovery",
        ],
        "issues": issues,
    }


def build_run_request_contract(
    goal: str,
    motor_type: str = "spm",
    source_public_deck_path: str = "",
    requested_observables: Sequence[str] = (),
) -> dict[str, Any]:
    """Build a JSON-compatible public contract for a user-local backend."""
    family = motor_type.strip().lower() or "spm"
    if family not in MOTOR_TYPES:
        family = "spm"
    observables = [str(o).strip().lower() for o in requested_observables if str(o).strip()]
    if not observables:
        observables = list(MOTOR_DEFAULT_OBSERVABLES.get(family, MOTOR_DEFAULT_OBSERVABLES["spm"]))
    return {
        "schema_version": "elf-python-run-request-contract/v1",
        "goal": goal,
        "policy": python_api_schema()["policy"],
        "motor_spec_template": build_motor_spec_template(family),
        "run_request": {
            "goal": goal,
            "run_mode": "copy_public_deck_and_run" if source_public_deck_path else "dry_run_validate_inputs_only",
            "source_public_deck_paths": [source_public_deck_path] if source_public_deck_path else [],
            "requested_observables": observables,
            "timeout_seconds": 300,
            "keep_outputs": True,
            "privacy_policy": "keep_raw_outputs_user_local",
        },
        "backend_requirements": [
            "discover product runtime without hard-coded public paths",
            "validate .mai/.meg pair before execution",
            "capture structured status and warnings",
            "parse observables into RunResult",
            "keep raw outputs local unless explicitly scrubbed",
        ],
    }
