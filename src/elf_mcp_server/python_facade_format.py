"""Text formatting of the Python facade results."""

from __future__ import annotations

from dataclasses import field
from typing import Any, Mapping
import json


def format_python_api_schema(schema: Mapping[str, Any]) -> str:
    """Format the public schema as Markdown."""
    lines = [
        "# ELF Python Facade Schema",
        "",
        f"- schema: `{schema['schema_version']}`",
        "## Policy",
    ]
    for key, value in schema["policy"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Enums"])
    for key, values in schema["enums"].items():
        lines.append(f"- `{key}`: " + ", ".join(f"`{v}`" for v in values))
    lines.extend(["", "## Objects"])
    for key, values in schema["objects"].items():
        lines.append(f"- `{key}`: " + ", ".join(f"`{v}`" for v in values))
    return "\n".join(lines).rstrip()


def format_motor_spec_lint(report: Mapping[str, Any]) -> str:
    """Format a MotorSpec lint report."""
    lines = [
        "# ELF Python MotorSpec Lint",
        "",
        f"- schema: `{report['schema_version']}`",
        f"- status: `{report['status']}`",
        f"- motor type: `{report['motor_type']}`",
        "- recommended observables: "
        + ", ".join(f"`{item}`" for item in report["recommended_observables"]),
        "",
        "## Issues",
    ]
    if report["issues"]:
        for issue in report["issues"]:
            lines.append(f"- `{issue['severity']}` `{issue['field']}`: {issue['message']}")
    else:
        lines.append("- none")
    return "\n".join(lines).rstrip()


def format_deck_lint(report: Mapping[str, Any]) -> str:
    """Format a .mai dry-run lint report."""
    detected = report["detected"]
    sol_blocks = [item[1] if isinstance(item, tuple) else str(item) for item in detected["sol_blocks"]]
    lines = [
        "# ELF Python Deck Lint",
        "",
        f"- schema: `{report['schema_version']}`",
        f"- status: `{report['status']}`",
        "- requested observables: "
        + (", ".join(f"`{item}`" for item in report["requested_observables"]) or "none"),
        "",
        "## Detected Markers",
        "- SOL blocks: " + (", ".join(f"`{item}`" for item in sol_blocks) or "none"),
        f"- FLUM: `{detected['has_flum']}`",
        f"- field output: `{detected['has_field_output']}`",
        f"- force output: `{detected['has_force_output']}`",
        f"- AC markers: `{detected['has_ac_markers']}`",
        "",
        "## Issues",
    ]
    if report["issues"]:
        for issue in report["issues"]:
            lines.append(f"- `{issue['severity']}` `{issue['field']}`: {issue['message']}")
    else:
        lines.append("- none")
    return "\n".join(lines).rstrip()


def format_pm_demag_step_lint(report: Mapping[str, Any]) -> str:
    """Format a PM demagnetization HBRM/HBCN lint report."""

    detected = report["detected"]
    lines = [
        "# ELF Python PM Demag Step Lint",
        "",
        f"- schema: `{report['schema_version']}`",
        f"- status: `{report['status']}`",
        "- complete material ids: "
        + (", ".join(f"`{mid}`" for mid in detected["complete_three_step_mids"]) or "none"),
        "- HBRM curves: "
        + (", ".join(f"`{row['curve_id']}`" for row in detected["hbrm_rows"]) or "none"),
        "- HBCN rows: " + str(len(detected["hbcn_rows"])),
        "",
        "## Contract",
    ]
    lines.extend(f"- {item}" for item in report["contract"])
    lines.extend(["", "## Issues"])
    if report["issues"]:
        for issue in report["issues"]:
            lines.append(f"- `{issue['severity']}` `{issue['field']}`: {issue['message']}")
    else:
        lines.append("- none")
    return "\n".join(lines).rstrip()


def format_run_request_contract(contract: Mapping[str, Any]) -> str:
    """Format a local backend run-request contract."""
    request = contract["run_request"]
    lines = [
        "# ELF Python RunRequest Contract",
        "",
        f"- schema: `{contract['schema_version']}`",
        f"- goal: {contract['goal']}",
        f"- run mode: `{request['run_mode']}`",
        "- source public decks: "
        + (", ".join(f"`{item}`" for item in request["source_public_deck_paths"]) or "none"),
        "- requested observables: "
        + ", ".join(f"`{item}`" for item in request["requested_observables"]),
        f"- privacy policy: `{request['privacy_policy']}`",
        "",
        "## Backend Requirements",
    ]
    lines.extend(f"- {item}" for item in contract["backend_requirements"])
    lines.extend(["", "## MotorSpec Template"])
    template = contract["motor_spec_template"]
    lines.append(f"- motor type: `{template['motor_type']}`")
    lines.append(f"- pole pairs: `{template['pole_pairs']}`")
    lines.append(f"- stator slots: `{template['stator_slots']}`")
    lines.append(f"- air gap: `{template['airgap_m']}` m")
    lines.append(f"- stack length: `{template['stack_length_m']}` m")
    return "\n".join(lines).rstrip()


def format_run_result_parse(parsed: Mapping[str, Any]) -> str:
    """Format parsed RunResult observables."""
    lines = [
        "# ELF Python RunResult Parser",
        "",
        f"- schema: `{parsed['schema_version']}`",
        f"- case id: `{parsed['case_id']}`",
        f"- motor type: `{parsed['motor_type']}`",
        f"- status: `{parsed['status']}`",
        f"- boundary: {parsed['public_boundary']}",
        "",
        "## Parsed Observables",
    ]
    if parsed["parsed_observables"]:
        for key, value in parsed["parsed_observables"].items():
            lines.append(f"- `{key}`: `{value}`")
    else:
        lines.append("- none")
    lines.extend(["", "## Warnings"])
    if parsed["warnings"]:
        lines.extend(f"- {item}" for item in parsed["warnings"])
    else:
        lines.append("- none")
    lines.extend(["", "## Validation Labels"])
    lines.extend(f"- `{item}`" for item in parsed["validation_labels"])
    return "\n".join(lines).rstrip()


def format_run_result_path_parse(parsed: Mapping[str, Any]) -> str:
    """Format a user-local run-result path parse summary."""
    lines = [
        "# ELF Python RunResult Path Parser",
        "",
        f"- schema: `{parsed['schema_version']}`",
        f"- source label: `{parsed['source_label']}`",
        f"- motor type: `{parsed['motor_type']}`",
        f"- status: `{parsed['status']}`",
        f"- parsed results: `{len(parsed['parsed_results'])}`",
        f"- boundary: {parsed['public_boundary']}",
        "",
        "## Files Scanned",
    ]
    if parsed["files_scanned"]:
        lines.extend(f"- `{item}`" for item in parsed["files_scanned"])
    else:
        lines.append("- none")
    lines.extend(["", "## Combined Observables"])
    if parsed["combined_observables"]:
        for key, value in parsed["combined_observables"].items():
            lines.append(f"- `{key}`: `{value}`")
    else:
        lines.append("- none")
    lines.extend(["", "## Parsed Cases"])
    if parsed["parsed_results"]:
        for result in parsed["parsed_results"][:30]:
            source = result.get("source_file", "inline")
            keys = ", ".join(f"`{key}`" for key in result.get("parsed_observables", {}).keys())
            lines.append(
                f"- `{result['case_id']}` from `{source}` status `{result['status']}`: "
                + (keys or "no observables")
            )
    else:
        lines.append("- none")
    if len(parsed["parsed_results"]) > 30:
        lines.append(f"- ... {len(parsed['parsed_results']) - 30} more cases omitted")
    lines.extend(["", "## Warnings"])
    if parsed["warnings"]:
        lines.extend(f"- {item}" for item in parsed["warnings"])
    else:
        lines.append("- none")
    lines.extend(["", "## Validation Labels"])
    lines.extend(f"- `{item}`" for item in parsed["validation_labels"])
    return "\n".join(lines).rstrip()


def format_motor_optimization_loop(loop: Mapping[str, Any]) -> str:
    """Format an optimization loop state."""
    lines = [
        "# ELF Python Motor Optimization Loop",
        "",
        f"- schema: `{loop['schema_version']}`",
        f"- motor type: `{loop['motor_type']}`",
        f"- objective: `{loop['objective']}`",
        f"- budget: `{loop['budget']}`",
        f"- completed results: `{loop['completed_results']}`",
        f"- loop status: `{loop['loop_status']}`",
        f"- boundary: {loop['public_boundary']}",
        "",
        "## Ranked Candidates",
    ]
    if loop["ranked_candidates"]:
        for item in loop["ranked_candidates"]:
            lines.append(
                f"- `{item['case_id']}` status `{item['status']}`, score `{item['score']}`, "
                f"warnings `{item['warning_count']}`"
            )
    else:
        lines.append("- none yet")
    lines.extend(["", "## Next Run Rows"])
    if loop["next_run_rows"]:
        for row in loop["next_run_rows"]:
            lines.append(f"- `{row['case']}`: {row['purpose']}")
    else:
        lines.append("- none; promote best candidate to validation")
    lines.extend(["", "## Promotion Rules"])
    lines.extend(f"- {item}" for item in loop["promotion_rules"])
    return "\n".join(lines).rstrip()


def format_motor_ngsolve_result_crosscheck(crosscheck: Mapping[str, Any]) -> str:
    """Format an NGSolve crosscheck summary."""
    lines = [
        "# ELF Python Motor NGSolve Result Crosscheck",
        "",
        f"- schema: `{crosscheck['schema_version']}`",
        f"- overall status: `{crosscheck['overall_status']}`",
        f"- RunResult status: `{crosscheck['run_result_status']}`",
        f"- case id: `{crosscheck['case_id']}`",
        f"- boundary: {crosscheck['public_boundary']}",
        "",
        "## Lane Checks",
    ]
    if crosscheck["lane_checks"]:
        for item in crosscheck["lane_checks"]:
            lines.append(f"- `{item['lane']}`: `{item['label']}` - {item['reason']}")
    else:
        lines.append("- no NGSolve lane results parsed")
    lines.extend(["", "## Parsed Observable Keys"])
    keys = sorted(crosscheck["parsed_observables"].keys())
    if keys:
        lines.extend(f"- `{key}`" for key in keys)
    else:
        lines.append("- none")
    lines.extend(["", "## Next Actions"])
    lines.extend(f"- {item}" for item in crosscheck["next_actions"])
    return "\n".join(lines).rstrip()


def format_motor_drawing_bom_handoff(handoff: Mapping[str, Any]) -> str:
    """Format drawing and BOM handoff."""
    lines = [
        "# ELF Python Motor Drawing / BOM Handoff",
        "",
        f"- schema: `{handoff['schema_version']}`",
        f"- motor type: `{handoff['motor_type']}`",
        f"- rotor topology: `{handoff['rotor_topology']}`",
        f"- validation label: `{handoff['validation_label']}`",
        f"- boundary: {handoff['public_boundary']}",
        "",
        "## Drawing Views",
    ]
    for view in handoff["drawing_views"]:
        lines.append(f"- `{view['view']}`: " + ", ".join(f"`{item}`" for item in view["contents"]))
    lines.extend(["", "## Key Dimensions"])
    for dim in handoff["key_dimensions"]:
        lines.append(f"- `{dim['name']}`: `{dim['value']}` ({dim['tolerance']})")
    lines.extend(["", "## BOM"])
    for item in handoff["bom"]:
        lines.append(f"- `{item['item']}` x{item['quantity']}: {item['role']} - {item['spec']}")
    lines.extend(["", "## Winding Summary"])
    for key, value in handoff["winding_summary"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Attached Result Summary"])
    for key, value in handoff["attached_result_summary"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Export Intent"])
    lines.extend(f"- {item}" for item in handoff["export_intent"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in handoff["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_operating_point_run_queue(queue: Mapping[str, Any]) -> str:
    """Format operating-point run rows."""
    lines = [
        "# ELF Python Motor Operating-Point Run Queue",
        "",
        f"- schema: `{queue['schema_version']}`",
        f"- motor type: `{queue['motor_type']}`",
        f"- objective: `{queue['objective']}`",
        f"- run rows: `{len(queue['run_rows'])}`",
        f"- boundary: {queue['public_boundary']}",
        "",
        "## Requested Observables",
        ", ".join(f"`{item}`" for item in queue["requested_observables"]),
        "",
        "## Run Rows",
    ]
    for row in queue["run_rows"][:20]:
        lines.append(
            f"- `{row['case_id']}` speed `{row['speed_rpm']}` rpm, "
            f"torque `{row['torque_nm']}` Nm, region `{row['region']}`"
        )
    lines.extend(["", "## Parser Keys"])
    lines.extend(f"- `{item}`" for item in queue["parser_keys"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in queue["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_inverter_pwm_harmonic_plan(plan: Mapping[str, Any]) -> str:
    """Format inverter/PWM harmonic rows."""
    lines = [
        "# ELF Python Motor Inverter / PWM Harmonic Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- modulation: `{plan['modulation']}`",
        f"- switching frequency: `{plan['switching_frequency_hz']}` Hz",
        f"- fundamental frequency: `{plan['fundamental_frequency_hz']}` Hz",
        f"- phase current peak proxy: `{plan['phase_current_a_peak_proxy']}` A",
        f"- boundary: {plan['public_boundary']}",
        "",
        "## Harmonic Rows",
    ]
    for row in plan["harmonic_rows"]:
        lines.append(
            f"- `{row['kind']}` `{row['order']}`: `{row['frequency_hz']}` Hz, "
            f"Irms proxy `{row['phase_current_a_rms_proxy']}` - {row['expected_effect']}"
        )
    lines.extend(["", "## Required Observables"])
    lines.extend(f"- `{item}`" for item in plan["required_observables"])
    lines.extend(["", "## Parser Keys"])
    lines.extend(f"- `{item}`" for item in plan["parser_keys"])
    lines.extend(["", "## Validation Routes"])
    lines.extend(f"- {item}" for item in plan["validation_routes"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_saturation_inductance_map_plan(plan: Mapping[str, Any]) -> str:
    """Format saturated Ld/Lq map planning rows."""
    lines = [
        "# ELF Python Motor Saturation Inductance Map Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- pole pairs: `{plan['pole_pairs']}`",
        f"- current limit: `{plan['current_limit_a_peak']}` A peak",
        f"- rows: `{len(plan['map_rows'])}`",
        f"- boundary: {plan['public_boundary']}",
        "",
        "## Unsaturated Reference",
    ]
    for key, value in plan["unsaturated_reference"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Sample Rows"])
    for row in plan["map_rows"][:12]:
        lines.append(
            f"- `{row['case_id']}` I `{row['current_a_peak']}` A, "
            f"angle `{row['angle_deg_from_q_axis']}` deg, "
            f"Ld `{row['ld_h_proxy']}`, Lq `{row['lq_h_proxy']}`, "
            f"saliency `{row['saliency_ratio_proxy']}`, "
            f"torque proxy `{row['torque_nm_proxy']}`"
        )
    lines.extend(["", "## Parser Keys"])
    lines.extend(f"- `{item}`" for item in plan["parser_keys"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_rotor_stress_retention_plan(plan: Mapping[str, Any]) -> str:
    """Format rotor stress and retention screening plan."""
    lines = [
        "# ELF Python Motor Rotor Stress / Retention Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- rotor topology: `{plan['rotor_topology']}`",
        f"- max speed: `{plan['max_speed_rpm']}` rpm",
        f"- tip speed: `{plan['tip_speed_m_s']}` m/s",
        f"- hoop stress proxy: `{plan['hoop_stress_mpa_proxy']}` MPa",
        f"- retention margin proxy: `{plan['retention_margin_proxy']}`",
        f"- risk label: `{plan['risk_label']}`",
        f"- boundary: {plan['public_boundary']}",
        "",
        "## Required Observables",
    ]
    lines.extend(f"- `{item}`" for item in plan["required_observables"])
    lines.extend(["", "## NGSolve Follow-Up"])
    lines.extend(f"- {item}" for item in plan["ngsolve_follow_up"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_validation_scorecard(scorecard: Mapping[str, Any]) -> str:
    """Format a validation promotion scorecard."""
    lines = [
        "# ELF Python Motor Validation Scorecard",
        "",
        f"- schema: `{scorecard['schema_version']}`",
        f"- overall status: `{scorecard['overall_status']}`",
        f"- score: `{scorecard['score']}`",
        f"- promotion decision: `{scorecard['promotion_decision']}`",
        f"- case id: `{scorecard['case_id']}`",
        f"- crosscheck status: `{scorecard['crosscheck_status']}`",
        f"- boundary: {scorecard['public_boundary']}",
        "",
        "## Gate Results",
    ]
    for gate in scorecard["gate_results"]:
        lines.append(
            f"- `{gate['gate']}`: `{gate['label']}` ({gate['points']} pts) - {gate['detail']}"
        )
    lines.extend(["", "## Parsed Observable Keys"])
    if scorecard["parsed_observable_keys"]:
        lines.extend(f"- `{item}`" for item in scorecard["parsed_observable_keys"])
    else:
        lines.append("- none")
    lines.extend(["", "## Next Actions"])
    lines.extend(f"- {item}" for item in scorecard["next_actions"])
    return "\n".join(lines).rstrip()


def format_motor_design_plan(plan: Mapping[str, Any]) -> str:
    """Format a motor design API plan."""
    lines = [
        "# ELF Python Motor Design Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- goal: {plan['goal']}",
        f"- motor type: `{plan['motor_type']}`",
        f"- objective: `{plan['objective']}`",
        "- primary observables: " + ", ".join(f"`{item}`" for item in plan["primary_observables"]),
        "- secondary observables: " + ", ".join(f"`{item}`" for item in plan["secondary_observables"]),
        "- recommended studies: " + ", ".join(f"`{item}`" for item in plan["recommended_studies"]),
        f"- acceptance rule: {plan['acceptance_rule']}",
        "",
        "## Design Variables",
    ]
    for var in plan["design_variables"]:
        low, high = var["range"]
        lines.append(
            f"- `{var['name']}` [{var['unit']}]: default `{var['default']}`, "
            f"range `{low}` to `{high}`, affects "
            + ", ".join(f"`{item}`" for item in var["affects"])
        )
    lines.extend(["", "## Python API Sequence"])
    lines.extend(
        f"- `{call.format(goal=plan['goal'], motor_type=plan['motor_type'], objective=plan['objective'], observables=','.join(plan['primary_observables']))}`"
        for call in plan["python_api_sequence"]
    )
    lines.extend(["", "## Validation Gates"])
    lines.extend(f"- {gate}" for gate in plan["validation_gates"])
    return "\n".join(lines).rstrip()


def format_motor_sweep_matrix(matrix: Mapping[str, Any]) -> str:
    """Format a deterministic motor sweep matrix."""
    lines = [
        "# ELF Python Motor Sweep Matrix",
        "",
        f"- schema: `{matrix['schema_version']}`",
        f"- motor type: `{matrix['motor_type']}`",
        f"- objective: `{matrix['objective']}`",
        f"- budget: `{matrix['budget']}`",
        "- observables: " + ", ".join(f"`{item}`" for item in matrix["observables"]),
        "",
        "## Active Variables",
    ]
    for var in matrix["active_variables"]:
        low, high = var["range"]
        lines.append(f"- `{var['name']}` [{var['unit']}], default `{var['default']}`, range `{low}` to `{high}`")
    lines.extend(["", "## Rows"])
    for row in matrix["rows"]:
        changes = ", ".join(f"`{k}`={v}" for k, v in row["changes"].items())
        lines.append(f"- `{row['case']}`: {changes}; {row['purpose']}")
    lines.extend(["", "## Postprocess Rules"])
    lines.extend(f"- {rule}" for rule in matrix["postprocess_rules"])
    return "\n".join(lines).rstrip()


def format_motor_loss_model_contract(contract: Mapping[str, Any]) -> str:
    """Format a motor loss-model contract."""
    lines = [
        "# ELF Python Motor Loss Model Contract",
        "",
        f"- schema: `{contract['schema_version']}`",
        f"- motor type: `{contract['motor_type']}`",
        f"- map type: `{contract['map_type']}`",
        f"- total loss formula: {contract['total_loss_formula']}",
        f"- efficiency formula: {contract['efficiency_formula']}",
        f"- boundary: {contract['public_boundary']}",
        "",
        "## Loss Terms",
    ]
    for term in contract["loss_terms"]:
        lines.append(f"### {term['name']}")
        lines.append(f"- formula: `{term['formula']}`")
        lines.append("- required inputs: " + ", ".join(f"`{item}`" for item in term["required_inputs"]))
        lines.append(f"- source: {term['source']}")
    lines.extend(["", "## Required RunResult Keys"])
    lines.extend(f"- `{key}`" for key in contract["required_runresult_keys"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {gate}" for gate in contract["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_torque_speed_envelope(envelope: Mapping[str, Any]) -> str:
    """Format a motor torque-speed envelope."""
    lines = [
        "# ELF Python Motor Torque-Speed Envelope",
        "",
        f"- schema: `{envelope['schema_version']}`",
        f"- motor type: `{envelope['motor_type']}`",
        f"- peak torque: `{envelope['peak_torque_nm']}` Nm",
        f"- base speed: `{envelope['base_speed_rpm']}` rpm",
        f"- max speed: `{envelope['max_speed_rpm']}` rpm",
        f"- constant power: `{envelope['constant_power_w']}` W",
        f"- DC bus: `{envelope['dc_bus_v']}` V",
        f"- current limit: `{envelope['phase_current_limit_a_peak']}` A peak",
        "",
        "## Envelope Rows",
    ]
    for row in envelope["rows"]:
        lines.append(
            f"- `{row['speed_rpm']}` rpm -> `{row['torque_limit_nm']}` Nm, "
            f"`{row['mechanical_power_limit_w']}` W, `{row['region']}`"
        )
    lines.extend(["", "## Constraints"])
    lines.extend(f"- {item}" for item in envelope["constraints"])
    return "\n".join(lines).rstrip()


def format_motor_efficiency_map_plan(plan: Mapping[str, Any]) -> str:
    """Format an efficiency-map operating plan."""
    axes = plan["map_axes"]
    feasible = sum(1 for point in plan["operating_points"] if point["feasible_by_envelope"])
    total = len(plan["operating_points"])
    lines = [
        "# ELF Python Motor Efficiency Map Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        "- torque axis [Nm]: " + ", ".join(f"`{value}`" for value in axes["torque_nm"]),
        "- speed axis [rpm]: " + ", ".join(f"`{value}`" for value in axes["speed_rpm"]),
        f"- base speed: `{plan['base_speed_rpm']}` rpm",
        f"- DC bus: `{plan['dc_bus_v']}` V",
        f"- current limit: `{plan['phase_current_limit_a_peak']}` A peak",
        f"- feasible points by envelope: `{feasible}/{total}`",
        "- recommended studies: " + ", ".join(f"`{item}`" for item in plan["recommended_studies"]),
        "",
        "## Operating Points",
    ]
    for point in plan["operating_points"][:60]:
        label = "ok" if point["feasible_by_envelope"] else "clip"
        lines.append(
            f"- `{point['point_id']}` {point['speed_rpm']} rpm, "
            f"{point['torque_nm']} Nm, {point['mechanical_power_w']} W, "
            f"`{point['region']}`, `{label}`"
        )
    if len(plan["operating_points"]) > 60:
        lines.append(f"- ... {len(plan['operating_points']) - 60} more points omitted")
    lines.extend(["", "## Local Runner Sequence"])
    lines.extend(f"- {item}" for item in plan["local_runner_sequence"])
    lines.extend(["", "## Postprocess Outputs"])
    lines.extend(f"- `{item}`" for item in plan["postprocess_outputs"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_efficiency_map_result(result: Mapping[str, Any]) -> str:
    """Format a numeric efficiency map generated from RunResults."""
    axes = result["map_axes"]
    coverage = result["coverage"]
    best = result.get("best_efficiency_point") or {}
    lines = [
        "# ELF Python Motor Efficiency Map Result",
        "",
        f"- schema: `{result['schema_version']}`",
        f"- motor type: `{result['motor_type']}`",
        f"- status: `{result['status']}`",
        "- torque axis [Nm]: " + ", ".join(f"`{value}`" for value in axes["torque_nm"]),
        "- speed axis [rpm]: " + ", ".join(f"`{value}`" for value in axes["speed_rpm"]),
        f"- filled points: `{coverage['filled_points']}/{coverage['total_points']}`",
        f"- feasible filled points: `{coverage['feasible_filled_points']}/{coverage['feasible_total_points']}`",
        f"- boundary: {result['public_boundary']}",
        "",
        "## Best Efficiency Point",
    ]
    if best:
        lines.extend(
            [
                f"- point: `{best['point_id']}`",
                f"- case: `{best['case_id']}`",
                f"- speed: `{best['speed_rpm']}` rpm",
                f"- torque: `{best['torque_nm']}` Nm",
                f"- eta: `{best['efficiency']}`",
                f"- total loss: `{best['total_loss_w']}` W",
                f"- loss source: `{best['loss_source']}`",
                f"- voltage margin: `{best.get('voltage_margin_v')}` V",
                f"- current margin: `{best.get('current_margin_a')}` A",
            ]
        )
    else:
        lines.append("- none")
    lines.extend(["", "## Eta Grid"])
    header = "speed_rpm \\ torque_nm | " + " | ".join(str(value) for value in axes["torque_nm"])
    lines.append(header)
    lines.append(" | ".join(["---"] * (len(axes["torque_nm"]) + 1)))
    for speed, row in zip(axes["speed_rpm"], result["eta_grid"]):
        rendered = ["missing" if value is None else str(value) for value in row]
        lines.append(f"{speed} | " + " | ".join(rendered))
    lines.extend(["", "## Result Points"])
    if result["result_points"]:
        for point in result["result_points"][:60]:
            lines.append(
                f"- `{point['point_id']}` case `{point['case_id']}`: "
                f"eta `{point['efficiency']}`, loss `{point['total_loss_w']}`, "
                f"voltage margin `{point.get('voltage_margin_v')}`, "
                f"current margin `{point.get('current_margin_a')}`, "
                f"status `{point['map_status']}`"
            )
    else:
        lines.append("- none")
    if len(result["result_points"]) > 60:
        lines.append(f"- ... {len(result['result_points']) - 60} more points omitted")
    lines.extend(["", "## Quality Gate Results"])
    if result.get("quality_gate_results"):
        for gate in result["quality_gate_results"]:
            lines.append(
                f"- `{gate['gate']}`: `{gate['status']}` "
                f"(metric `{gate['metric']}`, threshold `{gate['threshold']}`) - {gate['reason']}"
            )
    else:
        lines.append("- none")
    lines.extend(["", "## Warnings"])
    if result["warnings"]:
        lines.extend(f"- {item}" for item in result["warnings"])
    else:
        lines.append("- none")
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in result["quality_gates"])
    return "\n".join(lines).rstrip()


def format_induction_motor_slip_sweep_plan(plan: Mapping[str, Any]) -> str:
    """Format an induction-motor slip sweep plan."""
    lines = [
        "# ELF Python Induction Motor Slip Sweep Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- pole pairs: `{plan['pole_pairs']}`",
        f"- supply frequency: `{plan['supply_frequency_hz']}` Hz",
        f"- synchronous speed: `{plan['synchronous_speed_rpm']}` rpm",
        "- recommended studies: " + ", ".join(f"`{item}`" for item in plan["recommended_studies"]),
        "",
        "## Slip Points",
    ]
    for point in plan["operating_points"]:
        lines.append(
            f"- `{point['point_id']}` slip `{point['slip']}` -> "
            f"rotor `{point['rotor_speed_rpm']}` rpm, slip frequency "
            f"`{point['slip_frequency_hz']}` Hz"
        )
    lines.extend(["", "## Parser Keys"])
    lines.extend(f"- `{key}`" for key in plan["run_contract"]["parser_keys"])
    lines.extend(["", "## Derived Quantities"])
    for item in plan["operating_points"][0]["derived_quantities"]:
        lines.append(f"- `{item}`")
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_dq_axis_map_plan(plan: Mapping[str, Any]) -> str:
    """Format an Id/Iq axis map plan."""
    params = plan["dq_parameters"]
    feasible = sum(1 for point in plan["operating_points"] if point["feasible_by_current_limit"])
    total = len(plan["operating_points"])
    lines = [
        "# ELF Python Motor DQ Axis Map Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- pole pairs: `{plan['pole_pairs']}`",
        f"- current limit: `{plan['current_limit_a_peak']}` A peak",
        f"- Ld: `{params['ld_h']}` H",
        f"- Lq: `{params['lq_h']}` H",
        f"- PM flux: `{params['pm_flux_wb']}` Wb",
        f"- torque formula: `{params['torque_formula']}`",
        "- decomposition: PM and reluctance torque terms are reported separately",
        f"- feasible points by current limit: `{feasible}/{total}`",
        "- recommended studies: " + ", ".join(f"`{item}`" for item in plan["recommended_studies"]),
        "",
        "## Axes",
        "- Id [A peak]: " + ", ".join(f"`{value}`" for value in plan["axes"]["id_a_peak"]),
        "- Iq [A peak]: " + ", ".join(f"`{value}`" for value in plan["axes"]["iq_a_peak"]),
        "",
        "## Points",
    ]
    for point in plan["operating_points"][:60]:
        label = "ok" if point["feasible_by_current_limit"] else "clip"
        lines.append(
            f"- `{point['point_id']}` Id `{point['id_a_peak']}`, Iq `{point['iq_a_peak']}`, "
            f"Trel `{point['reluctance_torque_nm_proxy']}`, Tpm `{point['pm_torque_nm_proxy']}`, "
            f"T `{point['total_torque_nm_proxy']}`, `{label}`"
        )
    if len(plan["operating_points"]) > 60:
        lines.append(f"- ... {len(plan['operating_points']) - 60} more points omitted")
    lines.extend(["", "## Parser Keys"])
    lines.extend(f"- `{key}`" for key in plan["parser_keys"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_mtpa_search_plan(plan: Mapping[str, Any]) -> str:
    """Format an MTPA current-angle search plan."""
    params = plan["dq_parameters"]
    best = plan["best_proxy_point"]
    lines = [
        "# ELF Python Motor MTPA Search Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- pole pairs: `{plan['pole_pairs']}`",
        f"- current limit: `{plan['current_limit_a_peak']}` A peak",
        f"- Ld/Lq/PM flux: `{params['ld_h']}` H / `{params['lq_h']}` H / `{params['pm_flux_wb']}` Wb",
        f"- torque formula: `{params['torque_formula']}`",
        f"- best proxy angle: `{best.get('current_angle_deg_from_q_axis', '')}` deg from q-axis",
        f"- best proxy torque-per-amp: `{best.get('torque_per_amp_proxy', '')}`",
        "",
        "## Angle Rows",
    ]
    for row in plan["rows"]:
        lines.append(
            f"- `{row['case']}` angle `{row['current_angle_deg_from_q_axis']}` deg, "
            f"Id `{row['id_a_peak']}`, Iq `{row['iq_a_peak']}`, "
            f"Trel `{row['reluctance_torque_nm_proxy']}`, Tpm `{row['pm_torque_nm_proxy']}`, "
            f"T/A `{row['torque_per_amp_proxy']}`"
        )
    lines.extend(["", "## Local Runner Sequence"])
    lines.extend(f"- {item}" for item in plan["local_runner_sequence"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_reluctance_motor_design_plan(plan: Mapping[str, Any]) -> str:
    """Format a SynRM/SRM reluctance-focused design plan."""
    lines = [
        "# ELF Python Reluctance Motor Design Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- pole pairs: `{plan['pole_pairs']}`",
        f"- stator slots: `{plan['stator_slots']}`",
        f"- rotor topology: `{plan['rotor_topology']}`",
        "- recommended studies: " + ", ".join(f"`{item}`" for item in plan["recommended_studies"]),
        "",
        "## Saliency Targets",
    ]
    for key, value in plan["saliency_targets"].items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(["", "## Design Variables"])
    for var in plan["design_variables"]:
        low, high = var["range"]
        lines.append(
            f"- `{var['name']}` [{var['unit']}]: default `{var['default']}`, "
            f"range `{low}` to `{high}`, affects "
            + ", ".join(f"`{item}`" for item in var["affects"])
        )
    lines.extend(["", "## DQ / MTPA Summary"])
    lines.append(
        f"- dq points: `{len(plan['dq_axis_map_plan']['operating_points'])}`; "
        f"MTPA best angle: `{plan['mtpa_search_plan']['best_proxy_point'].get('current_angle_deg_from_q_axis', '')}` deg"
    )
    lines.extend(["", "## Observable Contracts"])
    lines.extend(f"- `{item}`" for item in plan["observable_contracts"])
    lines.extend(["", "## Aligned / Unaligned Inductance Checks"])
    lines.extend(f"- {item}" for item in plan["aligned_unaligned_inductance_checks"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_winding_layout_plan(plan: Mapping[str, Any]) -> str:
    """Format winding layout and winding factor plan."""
    wf = plan["winding_factors"]
    lines = [
        "# ELF Python Motor Winding Layout Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- slots / pole pairs / phases: `{plan['stator_slots']}` / `{plan['pole_pairs']}` / `{plan['phases']}`",
        f"- q slots/pole/phase: `{plan['slots_per_pole_per_phase']}`",
        f"- slot electrical angle: `{plan['slot_electrical_angle_deg']}` deg",
        f"- coil pitch: `{plan['coil_pitch_slots']}` slots",
        f"- winding factor proxy: `{wf['fundamental_winding_factor_proxy']}`",
        "",
        "## Slot Table",
    ]
    for row in plan["slot_table"][:72]:
        lines.append(
            f"- slot `{row['slot']}`: {row['electrical_angle_deg']} deg, "
            f"phase `{row['phase']}{row['sign']}`, layers `{row['layer_count']}`"
        )
    if len(plan["slot_table"]) > 72:
        lines.append(f"- ... {len(plan['slot_table']) - 72} more slots omitted")
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_topology_parameter_plan(plan: Mapping[str, Any]) -> str:
    """Format topology parameter plan."""
    lines = [
        "# ELF Python Motor Topology Parameter Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- pole pairs / slots: `{plan['pole_pairs']}` / `{plan['stator_slots']}`",
        f"- rotor topology: `{plan['rotor_topology']}`",
        f"- outer diameter: `{plan['outer_diameter_mm']}` mm",
        f"- stack length: `{plan['stack_length_mm']}` mm",
        "",
        "## Parameters",
    ]
    for var in plan["parameters"]:
        low, high = var["range"]
        lines.append(
            f"- `{var['name']}`: default `{var['default']}`, range `{low}` to `{high}`, affects "
            + ", ".join(f"`{item}`" for item in var["affects"])
        )
    lines.extend(["", "## Geometry Regions"])
    lines.extend(f"- `{item}`" for item in plan["geometry_regions"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_demag_margin_plan(plan: Mapping[str, Any]) -> str:
    """Format PM demagnetization margin plan."""
    lines = [
        "# ELF Python Motor Demag Margin Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- temperature: `{plan['temperature_c']}` C",
        f"- hot Br proxy: `{plan['br_hot_t_proxy']}` T",
        f"- Hcj: `{plan['hcj_ka_m']}` kA/m",
        f"- hot Hcj proxy: `{plan.get('hcj_hot_ka_m')}` kA/m",
        f"- hot Hknee proxy: `{plan.get('h_knee_hot_a_per_m')}` A/m",
        f"- negative Id: `{plan['id_min_a_peak']}` A peak",
        f"- margin proxy: `{plan['margin_proxy']}`",
        f"- risk label: `{plan['risk_label']}`",
        "",
        "## Required Observables",
    ]
    lines.extend(f"- `{item}`" for item in plan["required_observables"])
    lines.extend(["", "## Sweep Axes"])
    lines.extend(f"- `{item}`" for item in plan["sweep_axes"])
    if plan.get("loadline_sweep"):
        summary = plan["loadline_summary"]
        lines.extend(
            [
                "",
                "## Load-Line Sweep",
                f"- magnet length: `{summary['magnet_len_m']}` m",
                f"- iron path: `{summary['iron_path_m']}` m",
                f"- safe prefix count: `{summary.get('safe_prefix_count')}`",
                f"- first unsafe gap: `{summary['first_unsafe_gap_m']}` m",
                f"- largest safe gap: `{summary.get('largest_safe_gap_m')}` m",
                f"- minimum demag margin: `{summary['minimum_demag_margin_A_per_m']}` A/m",
                f"- load-line risk label: `{summary.get('risk_label')}`",
            ]
        )
        for row in plan["loadline_sweep"]:
            lines.append(
                f"- gap `{row['gap_m']}` m: Bgap `{row['B_gap_T']}` T, "
                f"Hm `{row['H_m_A_per_m']}` A/m, margin `{row['demag_margin_A_per_m']}` A/m, "
                f"safe `{row['safe_against_knee']}`"
            )
        lines.append("")
        lines.append("## Load-Line Quality Checks")
        lines.extend(f"- `{key}`: `{value}`" for key, value in summary["checks"].items())
    if plan.get("elf_step_contract"):
        contract = plan["elf_step_contract"]
        reference = contract.get("slot46_reference", {})
        recoil_reference = contract.get("slot102_reference", {})
        lines.extend(
            [
                "",
                "## ELF/MAGIC Step Contract",
                f"- lint tool: `{contract['lint_tool']}`",
                f"- HBRM role: {contract['required_hbrm_role']}",
                f"- HBCN role: {contract['required_hbcn_role']}",
                "- required HBCN steps: "
                + ", ".join(f"`{step}`" for step in contract["required_hbcn_steps"]),
                f"- metadata gate: `{contract.get('metadata_gate')}`",
                f"- radia-ngsolve gate: `{contract['radia_ngsolve_gate']}`",
                f"- load-line gate: `{contract.get('loadline_gate')}`",
                "- observable keys: "
                + ", ".join(f"`{key}`" for key in contract["recommended_observable_keys"]),
                f"- reference first unsafe gap: `{reference.get('first_unsafe_gap_m')}` m",
                f"- reference safe prefix count: `{reference.get('safe_prefix_count')}`",
                f"- reference minimum demag margin: `{reference.get('minimum_demag_margin_A_per_m')}` A/m",
                f"- recoil reference irreversible: `{recoil_reference.get('irreversible_demag')}`",
                f"- recoil reference ratio: `{recoil_reference.get('recoil_remanence_ratio_proxy')}`",
            ]
        )
    if plan.get("fault_current_screening"):
        fault = plan["fault_current_screening"]
        lines.extend(
            [
                "",
                "## Fault-Current Demag Screening",
                f"- schema: `{fault['schema_version']}`",
                f"- negative Id: `{fault['negative_id_a_peak']}` A peak",
                f"- negative Id is demag direction: `{fault['negative_id_is_demag_direction']}`",
                f"- demag field proxy: `{fault['demag_field_proxy_ka_m']}` kA/m",
                f"- screening rule: {fault['screening_rule']}",
                "- radia-ngsolve gates: "
                + ", ".join(f"`{gate}`" for gate in fault["recommended_radia_ngsolve_gates"]),
                "- observable keys: "
                + ", ".join(f"`{key}`" for key in fault["recommended_observable_keys"]),
                f"- ELF step contract: {fault['elf_step_contract']}",
            ]
        )
    if plan.get("bem_source_balance_contract"):
        balance = plan["bem_source_balance_contract"]
        lines.extend(
            [
                "",
                "## PM BEM Source Balance Contract",
                f"- schema: `{balance['schema_version']}`",
                f"- metadata gate: `{balance['metadata_gate']}`",
                f"- balance gate: `{balance['balance_gate']}`",
                f"- surface source density: `{balance['surface_source_density']}`",
                f"- normal convention: `{balance['normal_convention']}`",
                f"- signed charge proxy: `{balance['signed_charge_proxy']}`",
                f"- source balance unit: `{balance['source_balance_unit']}`",
                f"- signed charge balance relative tolerance: `{balance['signed_charge_balance_rel_tol']}`",
                "- required row keys: "
                + ", ".join(f"`{key}`" for key in balance["required_row_keys"]),
                "- required summary keys: "
                + ", ".join(f"`{key}`" for key in balance["required_summary_keys"]),
                "- negative controls: "
                + ", ".join(f"`{item}`" for item in balance["negative_controls"]),
            ]
        )
    if plan.get("run_result_loadline_handoff"):
        handoff = plan["run_result_loadline_handoff"]
        lines.extend(
            [
                "",
                "## RunResult Load-Line Handoff",
                f"- schema: `{handoff['schema_version']}`",
                "- parser tools: "
                + ", ".join(f"`{tool}`" for tool in handoff["parser_tools"]),
                f"- row identity: `{handoff['row_identity']}`",
                "- required normalized columns: "
                + ", ".join(f"`{key}`" for key in handoff["required_normalized_columns"]),
                f"- metadata gate: `{handoff['metadata_gate']}`",
                f"- load-line gate: `{handoff['loadline_gate']}`",
                f"- recoil-step gate: `{handoff['recoil_step_gate']}`",
                f"- notebook policy: {handoff['notebook_policy']}",
                "- negative controls: "
                + ", ".join(f"`{item}`" for item in handoff["negative_controls"]),
            ]
        )
    if plan.get("demag_package_handoff"):
        package = plan["demag_package_handoff"]
        lines.extend(
            [
                "",
                "## Demag Package Handoff",
                f"- schema: `{package['schema_version']}`",
                f"- package gate: `{package['package_gate']}`",
                "- row identity: "
                + ", ".join(f"`{key}`" for key in package["row_identity"]),
                "- required artifacts: "
                + ", ".join(f"`{key}`" for key in package["required_artifacts"]),
                "- required RunResult columns: "
                + ", ".join(f"`{key}`" for key in package["required_run_result_columns"]),
                "- source gates: "
                + ", ".join(
                    f"`{kind}` -> `{gate}`"
                    for kind, gate in package["source_gates"].items()
                ),
                "- negative controls: "
                + ", ".join(f"`{item}`" for item in package["negative_controls"]),
            ]
        )
    if plan.get("demag_margin_screening_package"):
        package = plan["demag_margin_screening_package"]
        lines.extend(
            [
                "",
                "## Demag Margin Screening Package",
                f"- schema: `{package['schema_version']}`",
                f"- package gate: `{package['package_gate']}`",
                "- row identity: "
                + ", ".join(f"`{key}`" for key in package["row_identity"]),
                "- step identity keys: "
                + ", ".join(f"`{key}`" for key in package["step_identity_keys"]),
                f"- step identity contract: {package['step_identity_contract']}",
                "- required artifacts: "
                + ", ".join(f"`{key}`" for key in package["required_artifacts"]),
                "- source gates: "
                + ", ".join(
                    f"`{kind}` -> `{gate}`"
                    for kind, gate in package["source_gates"].items()
                ),
                "- required fault observables: "
                + ", ".join(f"`{key}`" for key in package["required_fault_observables"]),
                "- field-probe identity keys: "
                + ", ".join(f"`{key}`" for key in package["field_probe_identity_keys"]),
                f"- field-probe identity contract: {package['field_probe_identity_contract']}",
                "- field-probe output identity keys: "
                + ", ".join(
                    f"`{key}`" for key in package["field_probe_output_identity_keys"]
                ),
                (
                    "- field-probe output identity contract: "
                    f"{package['field_probe_output_identity_contract']}"
                ),
                "- required BEM source-balance summary keys: "
                + ", ".join(
                    f"`{key}`" for key in package["required_bem_source_balance_summary_keys"]
                ),
                f"- notebook policy: {package['notebook_policy']}",
                "- negative controls: "
                + ", ".join(f"`{item}`" for item in package["negative_controls"]),
            ]
        )
    lines.extend(["", "## Load-Line Checks"])
    lines.extend(f"- {item}" for item in plan["loadline_checks"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_drive_cycle_plan(plan: Mapping[str, Any]) -> str:
    """Format drive-cycle operating point plan."""
    lines = [
        "# ELF Python Motor Drive Cycle Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- target market: `{plan['target_market']}`",
        f"- rated torque: `{plan['rated_torque_nm']}` Nm",
        f"- peak torque: `{plan['peak_torque_nm']}` Nm",
        f"- base speed: `{plan['base_speed_rpm']}` rpm",
        f"- max speed: `{plan['max_speed_rpm']}` rpm",
        "",
        "## Operating Points",
    ]
    for point in plan["operating_points"]:
        lines.append(
            f"- `{point['point_id']}`: {point['speed_rpm']} rpm, "
            f"{point['torque_nm']} Nm, weight `{point['weight']}`, "
            f"{point['mechanical_power_w']} W"
        )
    lines.extend(["", "## Weighted Outputs"])
    lines.extend(f"- `{item}`" for item in plan["weighted_outputs"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_optimization_study_plan(plan: Mapping[str, Any]) -> str:
    """Format constrained motor optimization study plan."""
    lines = [
        "# ELF Python Motor Optimization Study Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- objective: `{plan['objective']}`",
        f"- target market: `{plan['target_market']}`",
        f"- budget: `{plan['budget']}`",
        "",
        "## Design Variables",
    ]
    for var in plan["design_variables"]:
        low, high = var["range"]
        lines.append(f"- `{var['name']}`: default `{var['default']}`, range `{low}` to `{high}`")
    lines.extend(["", "## Constraints"])
    lines.extend(f"- {item}" for item in plan["constraints"])
    lines.extend(["", "## Ranking Outputs"])
    lines.extend(f"- `{item}`" for item in plan["ranking_outputs"])
    lines.extend(["", "## Workflow"])
    lines.extend(f"- {item}" for item in plan["workflow"])
    return "\n".join(lines).rstrip()


def format_motor_voltage_field_weakening_plan(plan: Mapping[str, Any]) -> str:
    """Format a voltage-limit and field-weakening plan."""
    lines = [
        "# ELF Python Motor Voltage / Field-Weakening Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- pole pairs: `{plan['pole_pairs']}`",
        f"- DC bus: `{plan['dc_bus_v']}` V",
        f"- current limit: `{plan['current_limit_a_peak']}` A peak",
        f"- phase voltage limit proxy: `{plan['v_phase_peak_limit']}` V peak",
        "",
        "## Speed Rows",
    ]
    for row in plan["rows"]:
        lines.append(
            f"- `{row['speed_rpm']}` rpm: Vproxy `{row['voltage_proxy_v_peak']}`, "
            f"margin `{row['voltage_margin_v_peak']}`, Idfw `{row['required_negative_id_a_peak_proxy']}`, "
            f"`{row['region']}`"
        )
    lines.extend(["", "## Required Observables"])
    lines.extend(f"- `{item}`" for item in plan["required_observables"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_cogging_ripple_plan(plan: Mapping[str, Any]) -> str:
    """Format a cogging/ripple reduction plan."""
    lines = [
        "# ELF Python Motor Cogging / Ripple Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- slots / poles: `{plan['stator_slots']}` / `{plan['poles']}`",
        f"- cogging order mechanical: `{plan['cogging_order_mechanical']}`",
        f"- cogging period slots: `{plan['cogging_period_slots']}`",
        "- harmonic orders: " + ", ".join(f"`{item}`" for item in plan["harmonic_orders"]),
        "",
        "## Mitigation Variables",
    ]
    for var in plan["mitigation_variables"]:
        low, high = var["range"]
        lines.append(
            f"- `{var['name']}`: default `{var['default']}`, range `{low}` to `{high}`, affects "
            + ", ".join(f"`{item}`" for item in var["affects"])
        )
    lines.extend(["", "## Parser Keys"])
    lines.extend(f"- `{item}`" for item in plan["parser_keys"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_airgap_harmonics_nvh_plan(plan: Mapping[str, Any]) -> str:
    """Format an air-gap harmonic and NVH plan."""
    lines = [
        "# ELF Python Motor Airgap Harmonics / NVH Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- slots / pole pairs: `{plan['stator_slots']}` / `{plan['pole_pairs']}`",
        "- mechanical force orders: " + ", ".join(f"`{item}`" for item in plan["mechanical_force_orders"]),
        "",
        "## Speed Rows",
    ]
    for row in plan["speed_rows"]:
        lines.append(
            f"- `{row['label']}` `{row['speed_rpm']}` rpm: electrical `{row['electrical_frequency_hz']}` Hz, "
            f"slot-pass `{row['slot_pass_frequency_hz']}` Hz"
        )
        for item in row["force_order_frequencies_hz"]:
            lines.append(f"  - order `{item['order']}` -> `{item['frequency_hz']}` Hz")
    lines.extend(["", "## Required Observables"])
    lines.extend(f"- `{item}`" for item in plan["required_observables"])
    lines.extend(["", "## NGSolve Follow-Up"])
    lines.extend(f"- {item}" for item in plan["ngsolve_follow_up"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_thermal_network_plan(plan: Mapping[str, Any]) -> str:
    """Format a reduced thermal network plan."""
    lines = [
        "# ELF Python Motor Thermal Network Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- target market: `{plan['target_market']}`",
        f"- total loss: `{plan['total_loss_w']}` W",
        f"- ambient: `{plan['ambient_c']}` C",
        f"- cooling h: `{plan['cooling_h_w_m2k']}` W/m^2/K",
        "",
        "## Nodes",
    ]
    for node in plan["nodes"]:
        lines.append(
            f"- `{node['node']}`: loss `{node['loss_w']}` W, "
            f"rise `{node['temperature_rise_c_proxy']}` C, temp `{node['temperature_c_proxy']}` C"
        )
    lines.extend(["", "## Required Inputs"])
    lines.extend(f"- `{item}`" for item in plan["required_inputs"])
    lines.extend(["", "## NGSolve Follow-Up"])
    lines.extend(f"- {item}" for item in plan["ngsolve_follow_up"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_manufacturing_tolerance_plan(plan: Mapping[str, Any]) -> str:
    """Format a manufacturing tolerance plan."""
    lines = [
        "# ELF Python Motor Manufacturing Tolerance Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- airgap: `{plan['airgap_mm']}` mm",
        f"- production intent: `{plan['production_intent']}`",
        "",
        "## Tolerance Variables",
    ]
    for var in plan["tolerance_variables"]:
        low, high = var["range"]
        lines.append(
            f"- `{var['name']}`: default `{var['default']}`, range `{low}` to `{high}`, affects "
            + ", ".join(f"`{item}`" for item in var["affects"])
        )
    lines.extend(["", "## DOE Rows"])
    for row in plan["doe_rows"][:16]:
        changes = ", ".join(f"`{key}`={value}" for key, value in row["changes"].items())
        lines.append(f"- `{row['case']}`: {changes}")
    if len(plan["doe_rows"]) > 16:
        lines.append(f"- ... {len(plan['doe_rows']) - 16} more rows omitted")
    lines.extend(["", "## Required Observables"])
    lines.extend(f"- `{item}`" for item in plan["required_observables"])
    lines.extend(["", "## Quality Gates"])
    lines.extend(f"- {item}" for item in plan["quality_gates"])
    return "\n".join(lines).rstrip()


def format_motor_material_variation_plan(plan: Mapping[str, Any]) -> str:
    """Format a material variation plan."""
    lines = [
        "# ELF Python Motor Material Variation Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- focus: `{plan['focus']}`",
        "",
        "## Variables",
    ]
    for var in plan["variables"]:
        low, high = var["range"]
        lines.append(
            f"- `{var['group']}.{var['name']}` [{var['unit']}]: default `{var['default']}`, "
            f"range `{low}` to `{high}`, affects "
            + ", ".join(f"`{item}`" for item in var["affects"])
        )
    lines.extend(["", "## Recommended Observables"])
    lines.extend(f"- `{item}`" for item in plan["recommended_observables"])
    lines.extend(["", "## Study Rules"])
    lines.extend(f"- {item}" for item in plan["study_rules"])
    return "\n".join(lines).rstrip()


def format_motor_feasibility_study(plan: Mapping[str, Any]) -> str:
    """Format a motor feasibility study plan."""
    lines = [
        "# ELF Python Motor Feasibility Study",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- goal: {plan['goal']}",
        f"- target market: `{plan['target_market']}`",
        f"- motor type: `{plan['motor_type']}`",
        f"- production intent: `{plan['production_intent']}`",
        f"- design objective: `{plan['design_objective']}`",
        "",
        "## Lanes",
    ]
    for lane in plan["lanes"]:
        lines.append(f"- `{lane['lane']}`: {lane['question']}")
        lines.append("  observables: " + ", ".join(f"`{item}`" for item in lane["observables"]))
    lines.extend(["", "## Extra Quality Gates"])
    lines.extend(f"- {item}" for item in plan["extra_quality_gates"])
    lines.extend(["", "## MCP Can Do"])
    lines.extend(f"- {item}" for item in plan["mcp_can_do"])
    lines.extend(["", "## MCP Cannot Claim Alone"])
    lines.extend(f"- {item}" for item in plan["mcp_cannot_claim_alone"])
    lines.append("")
    lines.append(f"Boundary: {plan['public_boundary']}")
    return "\n".join(lines).rstrip()


def format_motor_observable_contract(contract: Mapping[str, Any]) -> str:
    """Format a motor observable contract."""
    lines = [
        "# ELF Python Motor Observable Contract",
        "",
        f"- schema: `{contract['schema_version']}`",
        f"- motor type: `{contract['motor_type']}`",
        f"- study: `{contract['study']}`",
        "- observables: " + ", ".join(f"`{item}`" for item in contract["observables"]),
        f"- boundary: {contract['public_boundary']}",
        "",
        "## ELF Markers",
    ]
    for obs, markers in contract["elf_markers"].items():
        lines.append(f"- `{obs}`: " + (", ".join(f"`{m}`" for m in markers) or "no marker rule"))
    lines.extend(["", "## Parser Keys"])
    lines.append("- RunResult keys: " + ", ".join(f"`{item}`" for item in contract["run_result_keys"]))
    lines.append("- Observable keys: " + ", ".join(f"`{item}`" for item in contract["parser_observable_keys"]))
    lines.extend(["", "## Validation Checks"])
    lines.extend(f"- {check}" for check in contract["validation_checks"])
    force_contract = contract.get("force_result_contract")
    if force_contract:
        lines.extend(["", "## Force Result Package"])
        lines.append(
            "- allowed quantity dimensions: "
            + ", ".join(f"`{item}`" for item in force_contract["allowed_quantity_dimensions"])
        )
        lines.append(
            "- allowed force units: "
            + ", ".join(f"`{item}`" for item in force_contract["allowed_force_units"])
        )
        lines.append(
            "- required metadata: "
            + ", ".join(f"`{item}`" for item in force_contract["required_metadata"])
        )
        lines.append(
            "- public gate candidates: "
            + ", ".join(f"`{item}`" for item in force_contract["public_gate_candidates"])
        )
        lines.extend(f"- negative control: {item}" for item in force_contract["negative_controls"])
    lines.extend(["", "## AGE Targets"])
    lines.extend(f"- `{target}`" for target in contract["age_targets"])
    return "\n".join(lines).rstrip()


def format_motor_market_brief(brief: Mapping[str, Any]) -> str:
    """Format a motor market brief."""
    lines = [
        "# ELF Python Motor Market Brief",
        "",
        f"- schema: `{brief['schema_version']}`",
        f"- target market: `{brief['target_market']}` ({brief['display']})",
        f"- motor type: `{brief['motor_type']}`",
        f"- rotor topology: `{brief['rotor_topology']}`",
        f"- recommended objective: `{brief['recommended_objective']}`",
        "",
        "## Spec Intake Fields",
    ]
    lines.extend(f"- `{field}`" for field in brief["spec_intake_fields"])
    lines.extend(["", "## Design Priorities"])
    lines.extend(f"- `{item}`" for item in brief["design_priorities"])
    lines.extend(["", "## Preferred Topologies"])
    lines.extend(f"- `{item}`" for item in brief["preferred_topologies"])
    lines.extend(["", "## Recommended First Calls"])
    lines.extend(f"- `{call}`" for call in brief["recommended_first_calls"])
    lines.extend(["", "## User Experience Policy"])
    lines.extend(f"- {item}" for item in brief["user_experience_policy"])
    return "\n".join(lines).rstrip()


def format_motor_design_agent_handoff(handoff: Mapping[str, Any]) -> str:
    """Format a spec-to-design-agent handoff."""
    brief = handoff["brief"]
    lines = [
        "# ELF Python Motor Design Agent Handoff",
        "",
        f"- schema: `{handoff['schema_version']}`",
        f"- goal: {handoff['goal']}",
        f"- market: `{brief['target_market']}` ({brief['display']})",
        f"- motor type: `{brief['motor_type']}`",
        f"- rotor topology: `{brief['rotor_topology']}`",
        f"- objective: `{handoff['design_plan']['objective']}`",
        f"- boundary: {handoff['public_boundary']}",
        "",
        "## Spec Values",
    ]
    for key, value in handoff["spec_values"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Missing Spec Fields"])
    if handoff["missing_spec_fields"]:
        lines.extend(f"- `{field}`" for field in handoff["missing_spec_fields"])
    else:
        lines.append("- none")
    lines.extend(["", "## Deliverables"])
    for item in handoff["deliverables"]:
        scope = "public" if item["public"] else "local/private"
        lines.append(f"- `{item['name']}` ({scope}): {item['description']}")
    lines.extend(["", "## Analysis Routing"])
    for lane, steps in handoff["analysis_routing"].items():
        lines.append(f"### {lane}")
        if isinstance(steps, Mapping):
            for key, value in steps.items():
                lines.append(f"- `{key}`: {value}")
        else:
            lines.extend(f"- {step}" for step in steps)
    lines.extend(["", "## Manufacturing Handoff"])
    for key, items in handoff["manufacturing_handoff"].items():
        lines.append(f"### {key}")
        lines.extend(f"- {item}" for item in items)
    lines.extend(["", "## Next MCP Calls"])
    lines.append(
        f"- `elf_python_motor_design_plan(\"{handoff['goal']}\", motor_type=\"{brief['motor_type']}\", objective=\"{handoff['design_plan']['objective']}\")`"
    )
    lines.append(
        f"- `elf_python_meg_generation_plan(\"{handoff['goal']}\", dimension=\"{handoff['meg_generation_plan']['dimension']}\")`"
    )
    lines.append(
        f"- `elf_python_motor_sweep_matrix(motor_type=\"{brief['motor_type']}\", objective=\"{handoff['design_plan']['objective']}\", budget=9)`"
    )
    lines.append(
        f"- `elf_python_motor_observable_contract(motor_type=\"{brief['motor_type']}\", study=\"{handoff['observable_contract']['study']}\")`"
    )
    return "\n".join(lines).rstrip()


def format_meg_generation_plan(plan: Mapping[str, Any]) -> str:
    """Format a public .meg generation plan."""
    lines = [
        "# ELF Python MEG Generation Plan",
        "",
        f"- schema: `{plan['schema_version']}`",
        f"- goal: {plan['goal']}",
        f"- dimension: `{plan['dimension']}`",
        f"- geometry complexity: `{plan['geometry_complexity']}`",
        f"- primary strategy: `{plan['primary_strategy']}`",
        "- alternatives: " + ", ".join(f"`{item}`" for item in plan["alternative_strategies"]),
        f"- boundary: {plan['public_boundary']}",
        "",
        "## Strategy Details",
    ]
    for name, item in plan["strategies"].items():
        lines.append(f"- `{name}`: {item['strength']}")
        lines.append("  contract: " + ", ".join(f"`{part}`" for part in item["minimum_contract"]))
    lines.extend(["", "## Validation Gates"])
    lines.extend(f"- `{gate}`" for gate in plan["validation_gates"])
    return "\n".join(lines).rstrip()


def format_2d_motor_template(template: Mapping[str, Any]) -> str:
    """Format the constrained 2D motor template."""
    lines = [
        "# ELF Python 2D Motor Template",
        "",
        f"- schema: `{template['schema_version']}`",
        f"- motor type: `{template['motor_type']}`",
        f"- pole pairs: `{template['pole_pairs']}`",
        f"- stator slots: `{template['stator_slots']}`",
        f"- generation path: `{template['meg_generation_path']}`",
        "- requested observables: "
        + ", ".join(f"`{item}`" for item in template["requested_observables"]),
        "",
        "## Radial Layers",
    ]
    for layer in template["radial_layers"]:
        lines.append(
            f"- `{layer['name']}`: `{layer['r_inner']}` to `{layer['r_outer']}` m, role `{layer['role']}`"
        )
    lines.extend(["", "## Angular Features"])
    for feature in template["angular_features"]:
        lines.append(
            f"- `{feature['name']}`: count `{feature['count']}`, role `{feature['material_role']}`, "
            f"layer `{feature['radial_layer']}`"
        )
    lines.extend(["", "## Hard Validation Rules"])
    lines.extend(f"- {rule}" for rule in template["hard_validation_rules"])
    lines.extend(["", "## JSON Template", "```json"])
    import json

    lines.append(json.dumps(template, indent=2))
    lines.append("```")
    return "\n".join(lines).rstrip()
