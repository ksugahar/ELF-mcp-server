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
