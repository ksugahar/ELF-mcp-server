"""Design, sweep, loss, efficiency-map and MEG-generation plans."""

from __future__ import annotations

from math import pi
from typing import Any, Mapping, Sequence

from .python_facade_base import (
    _infer_motor_type,
    _infer_objective,
)
from .python_facade_data import (
    INDUCTION_MOTOR_TYPES,
    MOTOR_DEFAULT_OBSERVABLES,
    MOTOR_DESIGN_OBJECTIVES,
    MOTOR_DESIGN_VARIABLES,
)
from .python_facade_results import (
    _coerce_run_result_payloads,
    _safe_float,
    parse_run_result_payload,
)


def build_meg_generation_plan(
    goal: str,
    dimension: str = "auto",
    geometry_complexity: str = "auto",
) -> dict[str, Any]:
    """Plan a public-safe .meg generation path without running a mesher."""
    goal_l = goal.lower()
    dim = dimension.strip().lower() or "auto"
    complexity = geometry_complexity.strip().lower() or "auto"
    wants_3d = dim in {"3d", "solid"} or any(
        token in goal_l for token in (
            "3d",
            "axial",
            "transverse flux",
            "tfpm",
            "claw pole",
            "lundell",
            "mri",
            "wpt",
            "shield",
            "end winding",
        )
    )
    wants_simple_2d = dim in {"2d", "planar", "cross_section"} or any(
        token in goal_l for token in (
            "2d",
            "cross-section",
            "cross section",
            "spm",
            "ipm",
            "bldc",
            "srm",
            "synrm",
            "vernier",
            "slotless",
            "line-start",
            "line start",
            "deep-bar",
            "deep bar",
            "flux-switching",
            "flux switching",
            "commutator",
        )
    )
    if complexity == "high" or wants_3d:
        primary = "iemesh"
        alternatives = (["cubit_to_meg", "netgen_2d", "llm_2d_template"] if wants_simple_2d
                        else ["cubit_to_meg", "netgen_2d"])
    elif wants_simple_2d and complexity in {"low", "template", "simple"}:
        primary = "llm_2d_template"
        alternatives = ["netgen_2d", "iemesh", "cubit_to_meg"]
    elif wants_simple_2d:
        primary = "netgen_2d"
        alternatives = ["llm_2d_template", "iemesh", "cubit_to_meg"]
    else:
        primary = "netgen_2d"
        alternatives = ["iemesh", "cubit_to_meg", "llm_2d_template"]

    strategy_details = {
        "iemesh": {
            "strength": "the product's own mesh-script route; the default for 3D and complex geometry in this repository",
            "minimum_contract": [
                ".mei mesh script (IEmesh / mesh750.exe, `elf_iemesh_compile`)",
                "material and region labels",
                "element-family labels mapped to ELF/MAGIC",
                "compiled .meg plus paired .mai lint",
            ],
        },
        "cubit_to_meg": {
            "strength": "supported route for existing first-order Cubit meshes of CAD-driven or curved geometry",
            "minimum_contract": [
                "Cubit mesh (external Python that imports cubit)",
                "block ids mapped to ELF labels (elf_mcp_server.cubit_to_meg)",
                "SPACE nodesets for evaluation nodes",
                ".meg written by cubit_to_meg plus paired .mai lint",
            ],
        },
        "netgen_2d": {
            "strength": "deterministic 2D meshing for motor cross-sections and polygonal templates",
            "minimum_contract": [
                "2D region polygons",
                "air-gap and symmetry labels",
                "coil/magnet/core material regions",
                ".meg export plus observable lint",
            ],
        },
        "llm_2d_template": {
            "strength": "fast MCP prompt-to-geometry drafting for constrained 2D cases",
            "minimum_contract": [
                "typed 2D template schema",
                "bounded dimensions and units",
                "region overlap/gap checks",
                "Netgen or equivalent deterministic remesh before validation claim",
            ],
        },
    }
    return {
        "schema_version": "elf-python-meg-generation-plan/v1",
        "goal": goal,
        "dimension": dim,
        "geometry_complexity": complexity,
        "primary_strategy": primary,
        "alternative_strategies": alternatives,
        "strategies": strategy_details,
        "validation_gates": [
            "geometry_schema_lint",
            "region_label_lint",
            "mai_meg_pair_lint",
            "observable_contract_lint",
            "mmm_sign_scale_check_for_motor_2d",
            "age_or_numeric_invariant_cross_check_before_public_validation_claim",
        ],
        "public_boundary": (
            "This plan selects a .meg generation path only. It does not run a "
            "mesher, execute ELF/MAGIC, or publish solver outputs."
        ),
    }


def build_motor_design_plan(
    goal: str,
    motor_type: str = "",
    objective: str = "",
) -> dict[str, Any]:
    """Build a motor-design API plan around variables, studies, and gates."""
    family = _infer_motor_type(goal, motor_type or "spm") if not motor_type else _infer_motor_type(motor_type, "spm")
    obj = _infer_objective(goal, objective or "torque_density") if not objective else _infer_objective(objective, "torque_density")
    variables = list(MOTOR_DESIGN_VARIABLES.get(family, MOTOR_DESIGN_VARIABLES["spm"]))
    objective_data = MOTOR_DESIGN_OBJECTIVES[obj]
    observables = list(dict.fromkeys(objective_data["primary_observables"] + objective_data["secondary_observables"]))
    studies = []
    if "back_emf_constant" in observables:
        studies.append("back_emf_speed_sweep")
    if "torque" in observables or "torque_ripple" in observables or "cogging_torque" in observables:
        studies.append("static_torque_angle")
    if "ld_lq" in MOTOR_DEFAULT_OBSERVABLES.get(family, ()):
        studies.append("dq_inductance")
    if family in INDUCTION_MOTOR_TYPES or "loss_proxy" in observables:
        studies.append("induction_slip_loss" if family in INDUCTION_MOTOR_TYPES else "ac_loss_frequency_sweep")
    if not studies:
        studies.append("static_flux_linkage")
    return {
        "schema_version": "elf-python-motor-design-plan/v1",
        "goal": goal,
        "motor_type": family,
        "objective": obj,
        "design_variables": variables,
        "primary_observables": list(objective_data["primary_observables"]),
        "secondary_observables": list(objective_data["secondary_observables"]),
        "recommended_studies": list(dict.fromkeys(studies)),
        "acceptance_rule": objective_data["acceptance"],
        "python_api_sequence": [
            'elf_python_api_schema(motor_type="{motor_type}")',
            'elf_python_meg_generation_plan(goal="{goal}", dimension="auto")',
            'elf_python_deck_lint(mai_path="<selected .mai>", requested_observables="{observables}")',
            'elf_python_motor_sweep_matrix(motor_type="{motor_type}", objective="{objective}")',
            'elf_python_run_contract(goal="{goal}", motor_type="{motor_type}", source_public_deck_path="<selected .mai>")',
            'elf_python_motor_observable_contract(motor_type="{motor_type}", study="<study>")',
        ],
        "validation_gates": [
            "MotorSpec lint PASS",
            "MEG generation path selected",
            "MAI deck lint PASS or WARN-only with explicit mitigation",
            "MMM quick-check sign/scale plausible for 2D motor studies",
            "AGE or numeric invariant target selected before public validation claim",
        ],
    }


def _levels_for_variable(variable: Mapping[str, Any], budget: int) -> list[Any]:
    low, high = variable["range"]
    default = variable["default"]
    if isinstance(default, int) and not isinstance(default, bool):
        values = [int(low), int(default), int(high)]
    else:
        values = [low, default, high]
    if budget <= 3:
        return [default]
    return values


def _linspace(low: float, high: float, count: int) -> list[float]:
    count = max(1, min(int(count), 31))
    low_f = float(low)
    high_f = float(high)
    if count == 1:
        return [0.5 * (low_f + high_f)]
    step = (high_f - low_f) / (count - 1)
    return [low_f + step * index for index in range(count)]


def build_motor_sweep_matrix(
    motor_type: str = "spm",
    objective: str = "torque_density",
    budget: int = 9,
) -> dict[str, Any]:
    """Build a deterministic public DOE/sweep matrix for motor design."""
    family = _infer_motor_type(motor_type, "spm")
    obj = _infer_objective(objective, "torque_density")
    variables = list(MOTOR_DESIGN_VARIABLES.get(family, MOTOR_DESIGN_VARIABLES["spm"]))
    active_variables = variables[: max(1, min(3, len(variables)))]
    rows: list[dict[str, Any]] = []
    rows.append(
        {
            "case": "baseline",
            "changes": {var["name"]: var["default"] for var in active_variables},
            "purpose": "nominal reference",
        }
    )
    max_rows = max(1, min(int(budget), 27))
    for var in active_variables:
        if len(rows) >= max_rows:
            break
        low, high = var["range"]
        for label, value in (("low", low), ("high", high)):
            if len(rows) >= max_rows:
                break
            changes = {v["name"]: v["default"] for v in active_variables}
            changes[var["name"]] = value
            rows.append(
                {
                    "case": f"{var['name']}_{label}",
                    "changes": changes,
                    "purpose": f"screen sensitivity to {var['name']}",
                }
            )
    while len(rows) < max_rows and len(active_variables) >= 2:
        idx = len(rows)
        changes = {v["name"]: v["default"] for v in active_variables}
        for v_index, var in enumerate(active_variables):
            low, high = var["range"]
            changes[var["name"]] = high if (idx + v_index) % 2 == 0 else low
        rows.append({"case": f"interaction_{idx}", "changes": changes, "purpose": "interaction screen"})
    objective_data = MOTOR_DESIGN_OBJECTIVES[obj]
    return {
        "schema_version": "elf-python-motor-sweep-matrix/v1",
        "motor_type": family,
        "objective": obj,
        "budget": max_rows,
        "active_variables": active_variables,
        "observables": list(dict.fromkeys(objective_data["primary_observables"] + objective_data["secondary_observables"])),
        "rows": rows[:max_rows],
        "postprocess_rules": [
            "parse RunResult status before physics interpretation",
            "discard or quarantine cases with solver/convergence warnings",
            "rank only after observable units and signs are confirmed",
            "promote best candidate to AGE/numeric-invariant validation route",
        ],
    }


def build_motor_loss_model_contract(
    motor_type: str = "spm",
    map_type: str = "efficiency",
    include_inverter: bool = True,
) -> dict[str, Any]:
    """Build the loss terms and parser contract for motor efficiency maps."""
    family = _infer_motor_type(motor_type, "spm")
    terms = [
        {
            "name": "copper_loss_w",
            "formula": "3 * phase_resistance_ohm * phase_current_rms_a**2 * temperature_factor",
            "required_inputs": ["phase_resistance_ohm", "phase_current_rms_a", "winding_temperature_c"],
            "source": "local RunResult parser or user-supplied winding model",
        },
        {
            "name": "iron_loss_w",
            "formula": "kh * frequency_hz * b_peak_t**alpha + ke * frequency_hz**2 * b_peak_t**2",
            "required_inputs": ["frequency_hz", "b_peak_t", "kh", "ke", "alpha"],
            "source": "loss_proxy, field_probe, or calibrated material model",
        },
        {
            "name": "magnet_loss_w",
            "formula": "magnet_loss_scale * frequency_hz**2 * b_harmonic_t**2",
            "required_inputs": ["frequency_hz", "b_harmonic_t", "magnet_loss_scale"],
            "source": "harmonic field proxy or local calibrated loss parser",
        },
        {
            "name": "mechanical_loss_w",
            "formula": "bearing_loss_w + windage_coeff * speed_rpm**2",
            "required_inputs": ["speed_rpm", "bearing_loss_w", "windage_coeff"],
            "source": "user-supplied mechanical loss model",
        },
    ]
    if family in INDUCTION_MOTOR_TYPES:
        terms.insert(
            2,
            {
                "name": "rotor_loss_w",
                "formula": "slip_power_w - mechanical_airgap_power_w",
                "required_inputs": ["slip", "airgap_power_w", "mechanical_airgap_power_w"],
                "source": "induction slip-loss RunResult parser",
            },
        )
    if include_inverter:
        terms.append(
            {
                "name": "inverter_loss_w",
                "formula": "switching_loss_w + conduction_loss_w",
                "required_inputs": ["dc_bus_v", "phase_current_rms_a", "switching_frequency_hz"],
                "source": "drive model, not ELF/MAGIC field solve",
            }
        )
    return {
        "schema_version": "elf-python-motor-loss-model-contract/v1",
        "motor_type": family,
        "map_type": map_type,
        "loss_terms": terms,
        "total_loss_formula": "sum(enabled loss_terms)",
        "efficiency_formula": (
            "eta = mechanical_power_w / (mechanical_power_w + total_loss_w) "
            "for motoring points with mechanical_power_w > 0"
        ),
        "required_runresult_keys": [
            "point_id",
            "speed_rpm",
            "torque_nm",
            "mechanical_power_w",
            "phase_current_rms_a",
            "voltage_ll_rms",
            "flux_linkage_value",
            "torque_value",
            "loss_proxy_value",
            "warnings",
        ],
        "quality_gates": [
            "loss terms are non-negative",
            "zero or near-zero mechanical power points are labeled, not used for peak efficiency",
            "efficiency is clamped only after raw numerator and denominator are retained",
            "hot and cold resistance assumptions are recorded separately",
            "inverter and mechanical loss assumptions are separated from field-solver losses",
        ],
        "public_boundary": "Contract only; raw product outputs and calibrated customer loss tables stay local.",
    }


def build_motor_torque_speed_envelope(
    motor_type: str = "spm",
    peak_torque_nm: float = 1.0,
    base_speed_rpm: float = 3500.0,
    max_speed_rpm: float = 12000.0,
    dc_bus_v: float = 48.0,
    phase_current_limit_a_peak: float = 40.0,
    speed_points: int = 9,
) -> dict[str, Any]:
    """Build a torque-speed envelope for map clipping and field-weakening."""
    family = _infer_motor_type(motor_type, "spm")
    peak_torque = max(float(peak_torque_nm), 0.0)
    base_speed = max(float(base_speed_rpm), 1.0)
    max_speed = max(float(max_speed_rpm), base_speed)
    speeds = _linspace(0.0, max_speed, speed_points)
    base_power = peak_torque * 2.0 * pi * base_speed / 60.0
    rows = []
    for speed in speeds:
        if speed <= base_speed:
            torque_limit = peak_torque
            region = "constant_torque"
        else:
            torque_limit = peak_torque * base_speed / speed
            region = "field_weakening_constant_power"
        rows.append(
            {
                "speed_rpm": round(speed, 6),
                "torque_limit_nm": round(torque_limit, 6),
                "mechanical_power_limit_w": round(torque_limit * 2.0 * pi * speed / 60.0, 6),
                "region": region,
            }
        )
    return {
        "schema_version": "elf-python-motor-torque-speed-envelope/v1",
        "motor_type": family,
        "peak_torque_nm": peak_torque,
        "base_speed_rpm": base_speed,
        "max_speed_rpm": max_speed,
        "constant_power_w": base_power,
        "dc_bus_v": float(dc_bus_v),
        "phase_current_limit_a_peak": float(phase_current_limit_a_peak),
        "rows": rows,
        "constraints": [
            "current limit sets the constant-torque region",
            "DC bus voltage and back-EMF set the field-weakening region",
            "thermal limit may reduce continuous torque below peak torque",
            "efficiency-map points above the envelope must be clipped or labeled infeasible",
        ],
    }


def build_motor_efficiency_map_plan(
    motor_type: str = "spm",
    torque_min_nm: float = 0.05,
    torque_max_nm: float = 1.0,
    torque_points: int = 5,
    speed_min_rpm: float = 500.0,
    speed_max_rpm: float = 12000.0,
    speed_points: int = 6,
    base_speed_rpm: float = 3500.0,
    dc_bus_v: float = 48.0,
    phase_current_limit_a_peak: float = 40.0,
) -> dict[str, Any]:
    """Build an efficiency-map operating grid and local-run contract."""
    family = _infer_motor_type(motor_type, "spm")
    torques = _linspace(max(float(torque_min_nm), 0.0), max(float(torque_max_nm), 0.0), torque_points)
    speeds = _linspace(max(float(speed_min_rpm), 0.0), max(float(speed_max_rpm), 0.0), speed_points)
    envelope = build_motor_torque_speed_envelope(
        motor_type=family,
        peak_torque_nm=max(float(torque_max_nm), 0.0),
        base_speed_rpm=base_speed_rpm,
        max_speed_rpm=speed_max_rpm,
        dc_bus_v=dc_bus_v,
        phase_current_limit_a_peak=phase_current_limit_a_peak,
        speed_points=speed_points,
    )
    points = []
    for speed_index, speed in enumerate(speeds):
        if speed <= 0.0:
            torque_limit = max(float(torque_max_nm), 0.0)
        elif speed <= base_speed_rpm:
            torque_limit = max(float(torque_max_nm), 0.0)
        else:
            torque_limit = max(float(torque_max_nm), 0.0) * float(base_speed_rpm) / speed
        for torque_index, torque in enumerate(torques):
            omega = 2.0 * pi * speed / 60.0
            feasible = torque <= torque_limit + 1.0e-12
            points.append(
                {
                    "point_id": f"s{speed_index:02d}_t{torque_index:02d}",
                    "speed_rpm": round(speed, 6),
                    "torque_nm": round(torque, 6),
                    "mechanical_power_w": round(torque * omega, 6),
                    "region": "constant_torque" if speed <= base_speed_rpm else "field_weakening",
                    "feasible_by_envelope": feasible,
                    "requested_observables": [
                        "torque",
                        "flux_linkage",
                        "back_emf_constant",
                        "loss_proxy",
                        "convergence_status",
                    ],
                }
            )
    studies = ["static_torque_angle", "back_emf_speed_sweep", "ac_loss_frequency_sweep"]
    if family in INDUCTION_MOTOR_TYPES:
        studies = ["induction_slip_loss", "ac_loss_frequency_sweep"]
    return {
        "schema_version": "elf-python-motor-efficiency-map-plan/v1",
        "motor_type": family,
        "map_axes": {
            "torque_nm": [round(value, 6) for value in torques],
            "speed_rpm": [round(value, 6) for value in speeds],
        },
        "base_speed_rpm": float(base_speed_rpm),
        "dc_bus_v": float(dc_bus_v),
        "phase_current_limit_a_peak": float(phase_current_limit_a_peak),
        "recommended_studies": studies,
        "operating_points": points,
        "torque_speed_envelope": envelope,
        "loss_model_contract": build_motor_loss_model_contract(family, map_type="efficiency"),
        "local_runner_sequence": [
            "select or generate .mai/.meg seed deck",
            "for each operating point, solve or interpolate current angle/current magnitude to hit torque",
            "run field/loss observable extraction",
            "parse RunResult into required efficiency-map keys",
            "compute total_loss_w and eta per point",
            "attach infeasible, interpolated, and convergence labels before plotting",
        ],
        "postprocess_outputs": [
            "eta_grid",
            "total_loss_w_grid",
            "copper_loss_w_grid",
            "iron_loss_w_grid",
            "torque_error_nm_grid",
            "voltage_margin_grid",
            "current_margin_grid",
            "best_efficiency_point",
            "continuous_operating_region_label",
        ],
        "quality_gates": [
            "all operating points have explicit feasible/interpolated/failed labels",
            "torque error is checked before efficiency is trusted",
            "loss terms are non-negative and separated by source",
            "efficiency never hides raw mechanical_power_w or total_loss_w",
            "map resolution is recorded with axes and units",
        ],
    }


LOSS_OBSERVABLE_KEYS = (
    "loss_proxy_value",
    "copper_loss_w",
    "iron_loss_w",
    "magnet_loss_w",
    "rotor_loss_w",
    "inverter_loss_w",
    "mechanical_loss_w",
)


def _nearest_axis_index(axis: Sequence[float], value: float) -> int:
    if not axis:
        return 0
    return min(range(len(axis)), key=lambda index: abs(float(axis[index]) - value))


def _loss_terms_from_observables(observables: Mapping[str, Any]) -> dict[str, float]:
    """Return non-proxy separated loss terms from normalized observables."""
    return {
        key: _safe_float(observables.get(key), 0.0)
        for key in LOSS_OBSERVABLE_KEYS
        if key != "loss_proxy_value" and key in observables
    }


def _total_loss_from_observables(observables: Mapping[str, Any]) -> tuple[float, str]:
    explicit = _safe_float(observables.get("loss_proxy_value"), -1.0)
    if explicit >= 0.0:
        return explicit, "loss_proxy_value"
    terms = list(_loss_terms_from_observables(observables).values())
    if terms:
        return sum(max(value, 0.0) for value in terms), "summed_loss_terms"
    input_power = _safe_float(observables.get("input_power_w"), -1.0)
    mechanical_power = _safe_float(observables.get("mechanical_power_w"), -1.0)
    if input_power >= 0.0 and mechanical_power >= 0.0:
        return max(input_power - mechanical_power, 0.0), "input_minus_output_power"
    return 0.0, "missing_loss"


def _efficiency_from_observables(
    observables: Mapping[str, Any],
    planned_speed_rpm: float,
    planned_torque_nm: float,
) -> dict[str, Any]:
    speed = _safe_float(
        observables.get("speed_rpm"),
        _safe_float(observables.get("requested_speed_rpm"), planned_speed_rpm),
    )
    measured_torque = _safe_float(
        observables.get("torque_value"),
        _safe_float(observables.get("requested_torque_nm"), planned_torque_nm),
    )
    requested_torque = _safe_float(observables.get("requested_torque_nm"), planned_torque_nm)
    omega = 2.0 * pi * max(speed, 0.0) / 60.0
    mechanical_power = _safe_float(observables.get("mechanical_power_w"), measured_torque * omega)
    loss_terms = _loss_terms_from_observables(observables)
    loss_terms_total = sum(max(value, 0.0) for value in loss_terms.values())
    total_loss, loss_source = _total_loss_from_observables(observables)
    input_power = _safe_float(observables.get("input_power_w"), -1.0)
    eta = _safe_float(observables.get("efficiency_value"), -1.0)
    if eta < 0.0:
        if input_power > 0.0:
            eta = mechanical_power / input_power
        elif mechanical_power > 0.0 and total_loss >= 0.0 and loss_source != "missing_loss":
            eta = mechanical_power / max(mechanical_power + total_loss, 1.0e-18)
    if eta > 1.0:
        eta /= 100.0
    eta = max(min(eta, 1.0), 0.0) if eta >= 0.0 else None
    torque_error = measured_torque - requested_torque
    dominant_loss_term = max(loss_terms, key=lambda key: loss_terms[key]) if loss_terms else None
    loss_bucket_balance_rel_error = None
    if loss_terms and loss_source != "missing_loss":
        loss_bucket_balance_rel_error = abs(total_loss - loss_terms_total) / max(abs(total_loss), abs(loss_terms_total), 1.0)
    input_power_balance_rel_error = None
    if input_power > 0.0 and loss_source != "missing_loss":
        input_power_balance_rel_error = abs(input_power - mechanical_power - total_loss) / max(abs(input_power), abs(mechanical_power), abs(total_loss), 1.0)
    return {
        "speed_rpm": round(speed, 6),
        "torque_nm": round(requested_torque, 6),
        "measured_torque_nm": round(measured_torque, 6),
        "mechanical_power_w": round(mechanical_power, 6),
        "input_power_w": round(input_power, 6) if input_power >= 0.0 else None,
        "total_loss_w": round(total_loss, 6) if loss_source != "missing_loss" else None,
        "loss_terms_w": {key: round(value, 6) for key, value in loss_terms.items()},
        "dominant_loss_term": dominant_loss_term,
        "loss_bucket_balance_rel_error": (
            round(loss_bucket_balance_rel_error, 12)
            if loss_bucket_balance_rel_error is not None
            else None
        ),
        "input_power_balance_rel_error": (
            round(input_power_balance_rel_error, 12)
            if input_power_balance_rel_error is not None
            else None
        ),
        "efficiency": round(eta, 8) if eta is not None else None,
        "loss_source": loss_source,
        "torque_error_nm": round(torque_error, 8),
        "voltage_margin_v": (
            round(_safe_float(observables["voltage_margin_value"]), 6)
            if "voltage_margin_value" in observables
            else None
        ),
        "current_margin_a": (
            round(_safe_float(observables["current_margin_value"]), 6)
            if "current_margin_value" in observables
            else None
        ),
    }


def _gate_status(condition: bool, warn_condition: bool = False) -> str:
    if condition:
        return "PASS"
    return "WARN" if warn_condition else "FAIL"


def _efficiency_map_quality_gate_results(
    ok_points: Sequence[Mapping[str, Any]],
    warnings: Sequence[str],
    filled_points: int,
    total_points: int,
    feasible_filled: int,
    feasible_total: int,
    min_filled_fraction: float,
    max_abs_torque_error_nm: float,
) -> list[dict[str, Any]]:
    filled_fraction = filled_points / max(total_points, 1)
    feasible_fraction = feasible_filled / max(feasible_total, 1)
    eta_values = [point.get("efficiency") for point in ok_points if point.get("efficiency") is not None]
    loss_values = [point.get("total_loss_w") for point in ok_points if point.get("total_loss_w") is not None]
    torque_errors = [
        abs(_safe_float(point.get("torque_error_nm")))
        for point in ok_points
        if point.get("torque_error_nm") is not None
    ]
    voltage_margins = [
        _safe_float(point.get("voltage_margin_v"))
        for point in ok_points
        if point.get("voltage_margin_v") is not None
    ]
    loss_fraction = len(loss_values) / max(len(ok_points), 1)
    voltage_margin_fraction = len(voltage_margins) / max(len(ok_points), 1)
    max_torque_error = max(torque_errors, default=None)
    min_voltage_margin = min(voltage_margins, default=None)
    source_failures = sum(1 for point in ok_points if point.get("source_status") == "FAIL")
    gates = [
        {
            "gate": "coverage_fraction",
            "status": _gate_status(filled_fraction >= min_filled_fraction, filled_fraction >= 0.5 * min_filled_fraction),
            "metric": round(filled_fraction, 8),
            "threshold": min_filled_fraction,
            "reason": f"{filled_points}/{total_points} map cells have usable efficiency values",
        },
        {
            "gate": "feasible_region_coverage",
            "status": _gate_status(feasible_fraction >= min_filled_fraction, feasible_fraction >= 0.5 * min_filled_fraction),
            "metric": round(feasible_fraction, 8),
            "threshold": min_filled_fraction,
            "reason": f"{feasible_filled}/{feasible_total} feasible-envelope cells are filled",
        },
        {
            "gate": "efficiency_range_0_to_1",
            "status": _gate_status(bool(eta_values) and all(0.0 <= float(value) <= 1.0 for value in eta_values)),
            "metric": {
                "min_eta": round(min(eta_values), 8) if eta_values else None,
                "max_eta": round(max(eta_values), 8) if eta_values else None,
            },
            "threshold": "0 <= eta <= 1",
            "reason": "all filled efficiency values are bounded physical fractions",
        },
        {
            "gate": "loss_nonnegative",
            "status": _gate_status(bool(loss_values) and all(float(value) >= 0.0 for value in loss_values)),
            "metric": {
                "loss_filled_fraction": round(loss_fraction, 8),
                "min_loss_w": round(min(loss_values), 8) if loss_values else None,
            },
            "threshold": "all filled loss values >= 0 W and present for filled eta cells",
            "reason": "loss grid is present and no filled loss term is negative",
        },
        {
            "gate": "torque_error_within_limit",
            "status": _gate_status(
                max_torque_error is not None and max_torque_error <= max_abs_torque_error_nm,
                max_torque_error is not None and max_torque_error <= 2.0 * max_abs_torque_error_nm,
            ),
            "metric": round(max_torque_error, 8) if max_torque_error is not None else None,
            "threshold": max_abs_torque_error_nm,
            "reason": "measured torque matches requested map torque before efficiency is trusted",
        },
        {
            "gate": "voltage_margin_nonnegative_when_present",
            "status": _gate_status(
                min_voltage_margin is None or min_voltage_margin >= 0.0,
                min_voltage_margin is not None,
            ),
            "metric": {
                "present_fraction": round(voltage_margin_fraction, 8),
                "min_voltage_margin_v": round(min_voltage_margin, 8) if min_voltage_margin is not None else None,
            },
            "threshold": "if present, min voltage_margin_v >= 0 V",
            "reason": "drive voltage-limit handoff stays explicit when RunResults include voltage margin",
        },
        {
            "gate": "source_status",
            "status": _gate_status(source_failures == 0),
            "metric": source_failures,
            "threshold": 0,
            "reason": "no filled map cell came from a failed RunResult",
        },
        {
            "gate": "parser_warnings",
            "status": "PASS" if not warnings else "WARN",
            "metric": len(warnings),
            "threshold": 0,
            "reason": "warnings are surfaced and prevent silent promotion",
        },
    ]
    return gates


def build_motor_efficiency_map_from_results(
    motor_type: str = "spm",
    result_payloads: str | Sequence[Any] | Mapping[str, Any] = (),
    torque_min_nm: float = 0.05,
    torque_max_nm: float = 1.0,
    torque_points: int = 5,
    speed_min_rpm: float = 500.0,
    speed_max_rpm: float = 12000.0,
    speed_points: int = 6,
    base_speed_rpm: float = 3500.0,
    dc_bus_v: float = 48.0,
    phase_current_limit_a_peak: float = 40.0,
    min_filled_fraction: float = 1.0,
    max_abs_torque_error_nm: float = 0.05,
) -> dict[str, Any]:
    """Build a numeric efficiency map from normalized local RunResults."""
    family = _infer_motor_type(motor_type, "spm")
    plan = build_motor_efficiency_map_plan(
        motor_type=family,
        torque_min_nm=torque_min_nm,
        torque_max_nm=torque_max_nm,
        torque_points=torque_points,
        speed_min_rpm=speed_min_rpm,
        speed_max_rpm=speed_max_rpm,
        speed_points=speed_points,
        base_speed_rpm=base_speed_rpm,
        dc_bus_v=dc_bus_v,
        phase_current_limit_a_peak=phase_current_limit_a_peak,
    )
    torque_axis = [float(value) for value in plan["map_axes"]["torque_nm"]]
    speed_axis = [float(value) for value in plan["map_axes"]["speed_rpm"]]
    point_by_id = {point["point_id"]: point for point in plan["operating_points"]}
    cells: dict[tuple[int, int], dict[str, Any]] = {}
    result_points = []
    warnings = []

    parsed_results = []
    for index, payload in enumerate(_coerce_run_result_payloads(result_payloads), start=1):
        if isinstance(payload, Mapping) and payload.get("schema_version") == "elf-python-run-result-parse/v1":
            parsed = dict(payload)
        else:
            parsed = parse_run_result_payload(payload, case_id=f"map_result_{index:03d}", motor_type=family)
        parsed_results.append(parsed)
        observables = parsed.get("parsed_observables", {})
        if not isinstance(observables, Mapping):
            warnings.append(f"{parsed.get('case_id', index)}: parsed_observables is not a mapping")
            continue

        point_id = str(observables.get("point_id") or parsed.get("case_id") or "")
        if point_id in point_by_id:
            planned = point_by_id[point_id]
            speed_index = speed_axis.index(float(planned["speed_rpm"]))
            torque_index = torque_axis.index(float(planned["torque_nm"]))
        else:
            speed_value = _safe_float(
                observables.get("requested_speed_rpm"),
                _safe_float(observables.get("speed_rpm"), speed_axis[0] if speed_axis else 0.0),
            )
            torque_value = _safe_float(
                observables.get("requested_torque_nm"),
                _safe_float(observables.get("torque_value"), torque_axis[0] if torque_axis else 0.0),
            )
            speed_index = _nearest_axis_index(speed_axis, speed_value)
            torque_index = _nearest_axis_index(torque_axis, torque_value)
            planned = point_by_id.get(
                f"s{speed_index:02d}_t{torque_index:02d}",
                {"point_id": f"s{speed_index:02d}_t{torque_index:02d}", "speed_rpm": speed_axis[speed_index], "torque_nm": torque_axis[torque_index], "feasible_by_envelope": True},
            )
            point_id = str(planned["point_id"])

        numeric = _efficiency_from_observables(
            observables,
            planned_speed_rpm=float(planned["speed_rpm"]),
            planned_torque_nm=float(planned["torque_nm"]),
        )
        cell = {
            "point_id": point_id,
            "case_id": parsed.get("case_id", f"map_result_{len(result_points) + 1:03d}"),
            "source_status": parsed.get("status", "PASS"),
            "feasible_by_envelope": bool(planned.get("feasible_by_envelope", True)),
            **numeric,
        }
        cell["map_status"] = (
            "ok"
            if cell["source_status"] != "FAIL" and cell["efficiency"] is not None
            else "missing_efficiency"
        )
        if cell["loss_source"] == "missing_loss" and cell["efficiency"] is None:
            warnings.append(f"{cell['case_id']}: no efficiency, input power, or loss terms were available")
        key = (speed_index, torque_index)
        previous = cells.get(key)
        if previous is None or (
            cell["map_status"] == "ok"
            and (previous.get("map_status") != "ok" or (cell["efficiency"] or 0.0) > (previous.get("efficiency") or 0.0))
        ):
            cells[key] = cell
        result_points.append(cell)

    eta_grid: list[list[float | None]] = []
    total_loss_w_grid: list[list[float | None]] = []
    torque_error_nm_grid: list[list[float | None]] = []
    status_grid: list[list[str]] = []
    for speed_index, _speed in enumerate(speed_axis):
        eta_row = []
        loss_row = []
        error_row = []
        status_row = []
        for torque_index, _torque in enumerate(torque_axis):
            cell = cells.get((speed_index, torque_index))
            eta_row.append(cell.get("efficiency") if cell else None)
            loss_row.append(cell.get("total_loss_w") if cell else None)
            error_row.append(cell.get("torque_error_nm") if cell else None)
            status_row.append(cell.get("map_status") if cell else "missing")
        eta_grid.append(eta_row)
        total_loss_w_grid.append(loss_row)
        torque_error_nm_grid.append(error_row)
        status_grid.append(status_row)

    ok_points = [cell for cell in cells.values() if cell.get("map_status") == "ok"]
    feasible_total = sum(1 for point in plan["operating_points"] if point["feasible_by_envelope"])
    feasible_filled = sum(1 for cell in ok_points if cell["feasible_by_envelope"])
    best = max(ok_points, key=lambda cell: cell.get("efficiency") or -1.0, default={})
    total_points = len(plan["operating_points"])
    filled_points = len(ok_points)
    missing_point_ids = [
        point["point_id"]
        for point in plan["operating_points"]
        if point["point_id"] not in {cell["point_id"] for cell in ok_points}
    ]
    min_fraction = max(min(float(min_filled_fraction), 1.0), 0.0)
    torque_error_limit = max(float(max_abs_torque_error_nm), 0.0)
    quality_gate_results = _efficiency_map_quality_gate_results(
        ok_points=ok_points,
        warnings=warnings,
        filled_points=filled_points,
        total_points=total_points,
        feasible_filled=feasible_filled,
        feasible_total=feasible_total,
        min_filled_fraction=min_fraction,
        max_abs_torque_error_nm=torque_error_limit,
    )
    if any(gate["status"] == "FAIL" for gate in quality_gate_results):
        overall_status = "FAIL"
    elif any(gate["status"] == "WARN" for gate in quality_gate_results):
        overall_status = "WARN"
    else:
        overall_status = "PASS"

    return {
        "schema_version": "elf-python-motor-efficiency-map-result/v1",
        "motor_type": family,
        "status": overall_status,
        "map_axes": plan["map_axes"],
        "eta_grid": eta_grid,
        "total_loss_w_grid": total_loss_w_grid,
        "torque_error_nm_grid": torque_error_nm_grid,
        "status_grid": status_grid,
        "result_points": result_points,
        "best_efficiency_point": best,
        "coverage": {
            "parsed_results": len(parsed_results),
            "filled_points": filled_points,
            "total_points": total_points,
            "filled_fraction": round(filled_points / max(total_points, 1), 8),
            "feasible_filled_points": feasible_filled,
            "feasible_total_points": feasible_total,
            "missing_point_ids": missing_point_ids[:50],
            "missing_point_count": len(missing_point_ids),
            "min_filled_fraction": min_fraction,
            "max_abs_torque_error_nm": torque_error_limit,
        },
        "warnings": warnings,
        "quality_gate_results": quality_gate_results,
        "quality_gates": [
            "every filled cell is derived from a normalized RunResult",
            "efficiency is computed from parsed efficiency, input/output power, or mechanical power plus loss",
            "missing loss/efficiency cells remain explicitly missing",
            "coverage, feasible-region coverage, eta range, loss nonnegativity, and torque error are machine-checked",
            "voltage margin is preserved and checked when local RunResults provide it",
            "best point is a map result only and still needs validation promotion before design claims",
            "raw local output text and local paths are not returned",
        ],
        "public_boundary": "Numeric grid is computed from normalized local RunResult values only.",
    }


def build_induction_motor_slip_sweep_plan(
    pole_pairs: int = 2,
    supply_frequency_hz: float = 50.0,
    slip_min: float = 0.005,
    slip_max: float = 0.20,
    slip_points: int = 9,
    phase_current_limit_a_peak: float = 40.0,
    dc_bus_v: float = 200.0,
) -> dict[str, Any]:
    """Build an induction-motor slip sweep for torque/loss/efficiency maps."""
    pp = max(int(pole_pairs), 1)
    freq = max(float(supply_frequency_hz), 1.0e-9)
    sync_speed_rpm = 60.0 * freq / pp
    slips = _linspace(max(float(slip_min), 0.0), max(float(slip_max), 0.0), slip_points)
    points = []
    for index, slip in enumerate(slips):
        rotor_speed = (1.0 - slip) * sync_speed_rpm
        points.append(
            {
                "point_id": f"slip_{index:02d}",
                "slip": round(slip, 8),
                "supply_frequency_hz": round(freq, 6),
                "slip_frequency_hz": round(slip * freq, 6),
                "synchronous_speed_rpm": round(sync_speed_rpm, 6),
                "rotor_speed_rpm": round(rotor_speed, 6),
                "requested_observables": [
                    "torque",
                    "loss_proxy",
                    "field_probe",
                    "convergence_status",
                ],
                "derived_quantities": [
                    "airgap_power_w = torque_nm * synchronous_omega_rad_s",
                    "rotor_copper_loss_w = slip * airgap_power_w",
                    "converted_mechanical_power_w = (1 - slip) * airgap_power_w",
                    "shaft_power_w = torque_nm * rotor_omega_rad_s",
                ],
            }
        )
    return {
        "schema_version": "elf-python-induction-slip-sweep-plan/v1",
        "motor_type": "induction",
        "pole_pairs": pp,
        "supply_frequency_hz": freq,
        "synchronous_speed_rpm": sync_speed_rpm,
        "phase_current_limit_a_peak": float(phase_current_limit_a_peak),
        "dc_bus_v": float(dc_bus_v),
        "slip_axis": [point["slip"] for point in points],
        "operating_points": points,
        "recommended_studies": ["induction_slip_loss", "ac_loss_frequency_sweep"],
        "run_contract": {
            "sweep_parameter": "slip",
            "parser_keys": [
                "torque_value",
                "loss_proxy_value",
                "field_probe_value",
                "convergence_status",
                "warnings",
            ],
            "control_inputs": [
                "supply_frequency_hz",
                "slip",
                "stator_current_a_peak or voltage command",
                "rotor_bar_conductivity_scale",
            ],
        },
        "quality_gates": [
            "near-zero slip torque has the expected sign and small magnitude",
            "rotor copper loss follows slip * airgap_power trend",
            "breakdown torque region is bracketed before claiming peak torque",
            "motoring and generating slips are labeled separately if negative slip is used",
            "skin-effect and bar-conductivity assumptions are recorded",
        ],
    }
