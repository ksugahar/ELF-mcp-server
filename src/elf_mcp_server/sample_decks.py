"""Public ELF-runnable ELF/MAGIC sample input decks.

This corpus contains lab-authored .mai/.meg decks only. It intentionally
excludes solver outputs, comparison metrics, private paths, and provenance.

This module holds the readiness, hand-off and card views and re-exports the
sample_decks_data / _store / _validation / _reports modules.
"""

from __future__ import annotations

from functools import lru_cache
import math
import re
from typing import Any

from .sample_decks_data import (
    CROSS_VALIDATION_METHODS,
    ELEMENT_RE,
    ENHANCED_OBSERVABLE_CONTRACT_FAMILIES,
    ENHANCED_OBSERVABLE_CONTRACT_LABEL,
    FAMILY_META,
    GOLD_PHYSICS_ANCHORS,
    KEYWORDS,
    MU0,
    PHYSICAL_QUANTITY_DEFINITIONS,
    PHYSICAL_QUANTITY_ORDER,
    PUBLIC_FORBIDDEN_OUTPUT_SUFFIXES,
    PUBLIC_FORBIDDEN_TEXT_MARKERS,
    PUBLIC_OBSERVABLE_CONTRACT_CHECK,
    QUALITY_LABELS,
    QUALITY_LABEL_DEFINITIONS,
    QUALITY_LABEL_DISPLAY_ORDER,
    REPRESENTATIVE_CASES,
    ROOT,
    SAMPLE_ROUTE_RULES,
    SOL_RE,
    TEAM28_CASES,
    VALIDATION_LEVEL_DESCRIPTIONS,
    VALIDATION_LEVEL_ORDER,
    VALIDATION_LIMITATIONS,
    VALIDATION_MATRIX_NOTES,
)
from .sample_decks_reports import (
    _ordered_levels,
    format_cross_validation_summary,
    format_duplicate_audit,
    format_observable_contract_summary,
    format_physical_quantity_summary,
    format_quality_summary,
    format_validation_matrix,
    format_validation_summary,
)
from .sample_decks_store import (
    SampleDeck,
    _family_meta,
    _route_score,
    _sample_cases,
    _sample_root,
    _uniq,
    _validation_counts,
    _walk_files,
    _walk_public_files,
    build_publication_batch_summary,
    family_has_observable_contract,
    format_sample_deck_routes,
    get_family_validation,
    get_sample_deck,
    list_sample_decks,
    load_publication_batches,
    load_sample_decks,
    load_validated_manifest,
    quality_label_for_family,
    quality_label_for_level,
    representative_paths_for_family,
    route_sample_decks,
    search_sample_decks,
    validation_level_counts,
)
from .sample_decks_validation import (
    _append_unique_paths,
    _build_cross_validation_gates,
    _build_observable_contract_gates,
    _build_physical_quantity_gates,
    _build_validation_matrix_gates,
    _cross_validation_methods_for_checks,
    _duplicate_group_rows,
    _duplicate_hash,
    _has_independent_cross_validation,
    _matches_physical_quantity_filter,
    _normalise_duplicate_text,
    _physical_quantity_keys_for_case,
    _public_gate,
    _quantity_matches_filter,
    _sample_duplicate_facts,
    build_cross_validation_summary,
    build_duplicate_audit,
    build_observable_contract_summary,
    build_physical_quantity_summary,
    build_public_quality_gates,
    build_quality_summary,
    build_validation_matrix,
    build_validation_summary,
)


def build_local_simulation_handoff(
    goal: str,
    family: str | None = None,
    quantity: str | None = None,
    limit: int = 3,
) -> dict[str, Any]:
    """Build a public-safe handoff contract for a user-local ELF runner."""
    max_routes = max(1, min(limit, 8))
    route_goal = " ".join(part for part in (goal, family or "", quantity or "") if part).strip()
    routes = route_sample_decks(route_goal or goal, limit=max_routes * 2)
    family_filter = family.lower() if family else ""
    if family_filter:
        matching = [route for route in routes if family_filter in route["family"].lower()]
        other = [route for route in routes if route not in matching]
        routes = (matching + other)[:max_routes]
    unique_routes = []
    seen_families: set[str] = set()
    for route in routes:
        if route["family"] in seen_families:
            continue
        seen_families.add(route["family"])
        unique_routes.append(route)
    routes = unique_routes[:max_routes]

    selected_routes = []
    for route in routes:
        matrix = build_validation_matrix(family=route["family"], quantity=quantity)
        families = matrix.get("families", [])
        quantity_keys = families[0]["quantity_keys"] if families else []
        representative_decks = route["representative_decks"][:3]
        selected_routes.append(
            {
                "intent": route["intent"],
                "family": route["family"],
                "title": route["title"],
                "quality_label": route["quality_label"],
                "validation_level": route["validation_level"],
                "representative_decks": representative_decks,
                "physical_quantities": quantity_keys,
                "why": route["why"],
                "next_public_calls": route["next_calls"],
            }
        )

    return {
        "schema_version": "elf-local-simulation-handoff/v1",
        "goal": goal,
        "family_filter": family or "",
        "quantity_filter": quantity or "",
        "public_boundary": (
            "This public MCP server selects decks, quantities, validation labels, "
            "and runner/parser contracts. It can execute an installed product "
            "DLL through the guarded elf_product_* ctypes tools, but it does not "
            "bundle product binaries or return raw solver outputs."
        ),
        "selected_routes": selected_routes,
        "runner_input_contract": {
            "required": [
                "goal",
                "working_directory",
                "mai_text or mai_path",
                "meg_text or meg_path",
                "run_mode",
                "requested_observables",
            ],
            "recommended": [
                "case_id",
                "source_public_deck_paths",
                "mei_path when mesh regeneration is required",
                "parameter_overrides",
                "timeout_seconds",
                "keep_outputs",
                "field_export_modes such as M3GB or M3SJ when CSV extraction is needed",
            ],
            "run_modes": [
                "copy_public_deck_and_run",
                "mutate_public_deck_then_run",
                "generate_new_deck_from_recipe_then_run",
                "dry_run_validate_inputs_only",
            ],
            "execution_policy": {
                "preferred": "isolated_python_ctypes_worker",
                "avoid": "Launcher.exe GUI route",
                "reason": (
                    "The shell association route can leave a completion dialog. "
                    "The MCP runner loads only an allow-listed product DLL in an "
                    "isolated Python worker with a bounded timeout."
                ),
                "product_ctypes_backends": {
                    "magic": "magh1600.dll through the fixed MOME/FIEL workflow",
                    "elfin": "elfh1300.dll through the fixed MOME/FIEL workflow",
                },
                "artifact_roles": {
                    ".mai": "analysis/control input deck",
                    ".meg": "compiled geometry/mesh input",
                    ".mei": "mesh-script input, not a run result",
                    ".mao": "primary execution log",
                    ".mag": "field/result file for post-processing",
                },
            },
        },
        "parser_output_contract": {
            "required": [
                "case_id",
                "status",
                "exit_code",
                "stdout_summary",
                "stderr_summary",
                "generated_files",
                "parsed_observables",
            ],
            "primary_files": {
                "run_log": ".mao",
                "field_result": ".mag",
                "mesh_script_input": ".mei",
            },
            "parsed_observables": [
                "flux_linkage_FLUM",
                "field_probe",
                "force_or_torque",
                "loss_or_eddy_current_proxy",
                "convergence_or_error_messages",
            ],
            "public_rule": (
                "Keep raw solver outputs and numeric product-run references in "
                "the user's local/private workspace unless they are explicitly "
                "scrubbed into public-safe general documentation."
            ),
        },
        "motor_design_loop": [
            "Route the prompt with this handoff tool and choose the strongest matching public deck family.",
            "Open representative `.mai` and `.meg` decks with `elf_sample_decks_get(...)`.",
            "Choose the physical observable before editing parameters: FLUM for flux linkage, co-energy gradients for force/torque, MOMC/FREQ/OHM2 for AC or eddy-current behavior.",
            "Call elf_product_detect(), then elf_product_case_check(...) on a work copy.",
            "Call elf_product_run(..., confirm_product_execution=True) to execute the installed DLL through Python ctypes.",
            "Parse the runner output into the parser output contract.",
            "Compare trends against the public validation label and quantity focus; only then propose the next geometry/current/frequency/material mutation.",
        ],
        "recommended_public_calls": [
            "elf_product_detect()",
            "elf_product_case_check(case_directory='<local case directory>', case_name='<case>')",
            f'elf_sample_decks_route("{goal}")',
            'elf_sample_decks_validation_matrix(quantity="motor")',
            'elf_sample_decks_cross_validation(family="motor")',
            'elf_sample_decks_duplicates(family="motor")',
            'elf_plan_workflow("motor flux linkage or torque sweep")',
        ],
    }


def format_local_simulation_handoff(handoff: dict[str, Any]) -> str:
    """Format the public-safe local runner handoff contract as Markdown."""
    lines = [
        "# ELF/MAGIC local simulation handoff",
        "",
        f"- schema: `{handoff['schema_version']}`",
        f"- goal: {handoff['goal']}",
        f"- family filter: {handoff['family_filter'] or 'none'}",
        f"- quantity filter: {handoff['quantity_filter'] or 'none'}",
        f"- boundary: {handoff['public_boundary']}",
        "",
        "## Recommended Deck Routes",
    ]
    if not handoff["selected_routes"]:
        lines.append("- No route was selected. Try `elf_sample_decks_search(goal, ext=\"mai\")`.")
    for index, route in enumerate(handoff["selected_routes"], 1):
        quantities = ", ".join(f"`{item}`" for item in route["physical_quantities"]) or "not mapped"
        reps = ", ".join(f"`{path}`" for path in route["representative_decks"]) or "none"
        lines.append(f"{index}. `{route['family']}` -- {route['title']}")
        lines.append(f"   intent: {route['intent']}")
        lines.append(f"   quality: `{route['quality_label']}`, validation: `{route['validation_level']}`")
        lines.append(f"   quantities: {quantities}")
        lines.append(f"   why: {route['why']}")
        lines.append(f"   representative decks: {reps}")

    runner = handoff["runner_input_contract"]
    lines.extend(["", "## Runner Input Contract"])
    lines.append("- required fields: " + ", ".join(f"`{item}`" for item in runner["required"]))
    lines.append("- recommended fields: " + ", ".join(f"`{item}`" for item in runner["recommended"]))
    lines.append("- run modes: " + ", ".join(f"`{item}`" for item in runner["run_modes"]))
    policy = runner.get("execution_policy", {})
    if policy:
        lines.append(f"- execution policy: `{policy['preferred']}`")
        lines.append(f"- avoid: `{policy['avoid']}` -- {policy['reason']}")
        executables = policy.get("current_elf600_executables", {})
        if executables:
            lines.append("- current ELF600 executables:")
            lines.extend(f"  - `{key}`: {value}" for key, value in executables.items())
        roles = policy.get("artifact_roles", {})
        if roles:
            lines.append("- artifact roles:")
            lines.extend(f"  - `{key}`: {value}" for key, value in roles.items())

    parser = handoff["parser_output_contract"]
    lines.extend(["", "## Parser Output Contract"])
    lines.append("- required fields: " + ", ".join(f"`{item}`" for item in parser["required"]))
    primary_files = parser.get("primary_files", {})
    if primary_files:
        lines.append(
            "- primary files: "
            + ", ".join(f"`{key}` = `{value}`" for key, value in primary_files.items())
        )
    lines.append("- observables: " + ", ".join(f"`{item}`" for item in parser["parsed_observables"]))
    lines.append(f"- public rule: {parser['public_rule']}")

    lines.extend(["", "## Motor Design Loop"])
    for index, step in enumerate(handoff["motor_design_loop"], 1):
        lines.append(f"{index}. {step}")

    lines.extend(["", "## Recommended Public MCP Calls"])
    lines.extend(f"- `{call}`" for call in handoff["recommended_public_calls"])
    return "\n".join(lines).rstrip()


MCP_READINESS_ROUTE_CHECKS: tuple[dict[str, str], ...] = (
    {
        "name": "spm_handoff_routes_to_compact_spm",
        "goal": "SPM motor flux linkage sweep",
        "family": "spm",
        "quantity": "motor",
        "expected_family": "application/motor/spm_surface_pm_10",
    },
    {
        "name": "wpt_route_targets_misalignment_family",
        "goal": "WPT misalignment with conducting shield",
        "family": "wpt",
        "quantity": "wpt",
        "expected_family": "application/wpt_misalignment_10",
    },
    {
        "name": "transformer_coupling_route_targets_gold_numeric_family",
        "goal": "transformer coupling turns ratio HBCU FLUM",
        "family": "numeric_transformer_coupling",
        "quantity": "transformer",
        "expected_family": "application/numeric_transformer_coupling_100",
    },
)


@lru_cache(maxsize=1)
def build_mcp_readiness() -> dict[str, Any]:
    """Aggregate MCP-quality gates before public release/tag push."""
    quality = build_quality_summary()
    cross_validation = build_cross_validation_summary()
    duplicate = build_duplicate_audit(max_groups=3)

    route_rows = []
    route_gates = []
    for check in MCP_READINESS_ROUTE_CHECKS:
        handoff = build_local_simulation_handoff(
            check["goal"],
            family=check["family"],
            quantity=check["quantity"],
            limit=3,
        )
        first_family = (
            handoff["selected_routes"][0]["family"]
            if handoff.get("selected_routes")
            else ""
        )
        passed = first_family == check["expected_family"]
        route_rows.append(
            {
                "name": check["name"],
                "goal": check["goal"],
                "expected_family": check["expected_family"],
                "first_family": first_family,
                "status": "PASS" if passed else "FAIL",
                "handoff_schema": handoff["schema_version"],
                "selected_families": [
                    route["family"] for route in handoff.get("selected_routes", [])
                ],
            }
        )
        route_gates.append(
            _public_gate(
                check["name"],
                passed,
                f"first route `{first_family}` expected `{check['expected_family']}`",
            )
        )

    gates = [
        _public_gate(
            "public_quality_gates_pass",
            quality["quality_gate_status"] == "PASS",
            f"quality gate status {quality['quality_gate_status']}",
        ),
        _public_gate(
            "cross_validation_gates_pass",
            cross_validation["cross_validation_gate_status"] == "PASS",
            f"cross-validation gate status {cross_validation['cross_validation_gate_status']}",
        ),
        _public_gate(
            "exact_pair_duplicates_absent",
            duplicate["exact_pair_delete_candidates"] == 0,
            (
                f"{duplicate['exact_pair_duplicate_groups']} duplicate pair groups, "
                f"{duplicate['exact_pair_delete_candidates']} delete candidates"
            ),
        ),
        _public_gate(
            "local_execution_boundary_declared",
            all(
                marker in build_local_simulation_handoff(
                    "SPM motor flux linkage sweep",
                    family="spm",
                    quantity="motor",
                )["public_boundary"]
                for marker in ("ctypes", "does not bundle", "raw solver outputs")
            ),
            "handoff contract allows guarded local ctypes execution without bundling binaries or raw outputs",
        ),
        *route_gates,
    ]
    readiness = "ready_for_tag_push" if all(gate["status"] == "PASS" for gate in gates) else "blocked"
    return {
        "readiness": readiness,
        "schema_version": "elf-mcp-readiness/v1",
        "total_cases": quality["total_cases"],
        "total_input_files": quality["total_input_files"],
        "quality_gate_status": quality["quality_gate_status"],
        "cross_validation_gate_status": cross_validation["cross_validation_gate_status"],
        "duplicate_delete_candidates": duplicate["exact_pair_delete_candidates"],
        "route_checks": route_rows,
        "gates": gates,
        "recommended_release_steps": [
            "python -m pytest",
            "python -m elf_mcp_server.policy_lint <repo>",
            "python -m elf_mcp_server.server --selftest",
            "python -m build --outdir <temp-dist-dir>",
            "git commit, tag the package version, and push only when explicitly requested",
        ],
        "public_boundary": (
            "Readiness uses public input decks and metadata only. It does not "
            "execute ELF/MAGIC or expose private validation provenance."
        ),
    }


def format_mcp_readiness(summary: dict[str, Any]) -> str:
    """Format MCP publication readiness as Markdown."""
    lines = [
        "# ELF MCP readiness",
        "",
        f"- schema: `{summary['schema_version']}`",
        f"- readiness: `{summary['readiness']}`",
        (
            f"- corpus: {summary['total_cases']} cases, "
            f"{summary['total_input_files']} input files"
        ),
        f"- public boundary: {summary['public_boundary']}",
        "",
        "## Gates",
    ]
    for gate in summary["gates"]:
        lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(["", "## Route Checks"])
    for row in summary["route_checks"]:
        selected = ", ".join(f"`{family}`" for family in row["selected_families"])
        lines.append(
            f"- {row['status']} `{row['name']}`: `{row['goal']}` -> "
            f"`{row['first_family']}`"
        )
        lines.append(f"  expected: `{row['expected_family']}`")
        lines.append(f"  selected: {selected}")

    lines.extend(["", "## Release Steps"])
    lines.extend(f"- `{step}`" for step in summary["recommended_release_steps"])
    return "\n".join(lines).rstrip()


MOTOR_ARCHETYPE_GROUPS: tuple[dict[str, Any], ...] = (
    {
        "name": "SPM / BLDC / PM pickup",
        "terms": ("spm", "bldc", "pm_square", "pm_cosine", "spmsm"),
        "radia_targets": ("back_emf", "cogging_torque", "ld_lq", "mtpa"),
        "upgrade_focus": "Add stronger flux-linkage, back-EMF, cogging, and Ld/Lq invariants.",
    },
    {
        "name": "IPM",
        "terms": ("ipm", "hairpin"),
        "radia_targets": ("ld_lq", "mtpa", "field_weakening", "demag_margin"),
        "upgrade_focus": "Prioritize saliency, frozen-permeability dq, MTPA, and demag-margin checks.",
    },
    {
        "name": "Induction machine",
        "terms": ("induction", "cage"),
        "radia_targets": ("induction_machine", "deep_bar", "airgap_eddy_machine"),
        "upgrade_focus": "Promote slip-frequency rotor-loss and torque-slip trends to numeric anchors.",
    },
    {
        "name": "SRM / SR motor",
        "terms": ("srm", "sr_motor", "switched_reluctance"),
        "radia_targets": ("reluctance_torque", "power_angle", "saturating_inductance"),
        "upgrade_focus": "Add angle-current torque maps and nonlinear inductance trend anchors.",
    },
    {
        "name": "SynRM / reluctance motor",
        "terms": ("synrm", "reluctance_motor"),
        "radia_targets": ("synchronous_power_angle", "mtpa", "cross_saturation"),
        "upgrade_focus": "Anchor Ld/Lq saliency, reluctance torque, and saturation/cross-saturation trends.",
    },
    {
        "name": "AFPM / axial flux",
        "terms": ("afpm", "axial_flux"),
        "radia_targets": ("build123d_pmsm_field", "airgap_machine_rotation"),
        "upgrade_focus": "Add axial-flux geometry and air-gap field trend checks.",
    },
    {
        "name": "Wound-field / stepper / linear / hysteresis",
        "terms": ("wound_field", "stepper", "linear_pm", "hysteresis"),
        "radia_targets": ("power_angle", "skew_factor", "hysteresis_motor_loss"),
        "upgrade_focus": "Keep as specialist families; add one strong numeric anchor per subtype.",
    },
)


def build_motor_readiness(family: str | None = None) -> dict[str, Any]:
    """Summarize motor-specific corpus coverage and validation gaps."""
    family_filter = (family or "").lower()
    physics = build_physical_quantity_summary(quantity="motor_flux_linkage")
    motor_families = [
        row for row in physics["families"]
        if row["family"].startswith("application/motor/")
        and (not family_filter or family_filter in row["family"].lower())
    ]
    quality_counts: dict[str, int] = {}
    validation_counts: dict[str, int] = {}
    for row in motor_families:
        quality_counts[row["quality_label"]] = quality_counts.get(row["quality_label"], 0) + 1
        validation_counts[row["validation_level"]] = validation_counts.get(row["validation_level"], 0) + 1

    archetypes = []
    covered_arch = 0
    for group in MOTOR_ARCHETYPE_GROUPS:
        terms = tuple(term.lower() for term in group["terms"])
        matches = [
            row for row in motor_families
            if any(term in row["family"].lower() for term in terms)
        ]
        if matches:
            covered_arch += 1
        archetypes.append(
            {
                "name": group["name"],
                "families": [
                    {
                        "family": row["family"],
                        "cases": row["cases"],
                        "quality_label": row["quality_label"],
                        "validation_level": row["validation_level"],
                        "representative_paths": row["representative_paths"],
                    }
                    for row in matches
                ],
                "cases": sum(row["cases"] for row in matches),
                "radia_targets": list(group["radia_targets"]),
                "upgrade_focus": group["upgrade_focus"],
            }
        )

    observable_contract_families = [
        row for row in motor_families
        if row["quality_label"] == ENHANCED_OBSERVABLE_CONTRACT_LABEL["label"]
    ]
    gold_families = [
        row for row in motor_families
        if row["quality_label"] == "gold_numeric_invariant"
    ]
    total_cases = sum(row["cases"] for row in motor_families)
    gates = [
        _public_gate(
            "motor_case_volume_strong",
            total_cases >= 500,
            f"{total_cases} motor cases across {len(motor_families)} families",
        ),
        _public_gate(
            "motor_architecture_breadth_strong",
            covered_arch == len(MOTOR_ARCHETYPE_GROUPS),
            f"{covered_arch}/{len(MOTOR_ARCHETYPE_GROUPS)} archetype groups covered",
        ),
        _public_gate(
            "motor_observable_contracts_present",
            len(observable_contract_families) >= 12,
            f"{len(observable_contract_families)} motor families expose explicit observable contracts",
        ),
    ]
    gold_gate = {
        "gate": "motor_gold_numeric_anchors",
        "status": "PASS" if gold_families else "WARN",
        "detail": (
            f"{len(gold_families)} motor families have gold numeric invariants; "
            "add torque/back-EMF/Ld-Lq/slip-loss anchors before claiming full "
            "motor-solver numerical agreement."
        ),
    }
    motor_readiness = (
        "motor_coverage_ready_validation_upgrade_recommended"
        if all(gate["status"] == "PASS" for gate in gates)
        else "motor_coverage_needs_attention"
    )
    return {
        "schema_version": "elf-motor-readiness/v1",
        "motor_readiness": motor_readiness,
        "family_filter": family or "",
        "motor_families": len(motor_families),
        "motor_cases": total_cases,
        "quality_counts": quality_counts,
        "validation_counts": validation_counts,
        "observable_contract_families": len(observable_contract_families),
        "gold_numeric_motor_families": len(gold_families),
        "archetypes": archetypes,
        "gates": gates + [gold_gate],
        "recommended_next_work": [
            {
                "priority": 1,
                "task": "Promote selected PM/IPM/SPM families from proxy energy to numeric anchors.",
                "radia_mcp_targets": ["back_emf", "cogging_torque", "ld_lq", "mtpa"],
            },
            {
                "priority": 2,
                "task": "Promote induction-machine families with slip-loss and torque-slip trend anchors.",
                "radia_mcp_targets": ["induction_machine", "deep_bar", "airgap_eddy_machine"],
            },
            {
                "priority": 3,
                "task": "Promote SRM/SynRM families with angle-current torque and Ld/Lq saliency anchors.",
                "radia_mcp_targets": ["reluctance_torque", "synchronous_power_angle", "cross_saturation"],
            },
        ],
        "public_boundary": (
            "This audit uses public input-deck metadata only. It does not run "
            "ELF/MAGIC, publish solver outputs, or expose private validation provenance."
        ),
    }


def format_motor_readiness(summary: dict[str, Any], max_families: int = 5) -> str:
    """Format motor-specific readiness and strengthening gaps."""
    lines = [
        "# ELF/MAGIC motor readiness",
        "",
        f"- schema: `{summary['schema_version']}`",
        f"- readiness: `{summary['motor_readiness']}`",
        f"- family filter: {summary['family_filter'] or 'none'}",
        (
            f"- motor corpus: {summary['motor_cases']} cases across "
            f"{summary['motor_families']} families"
        ),
        f"- quality counts: {summary['quality_counts']}",
        f"- validation counts: {summary['validation_counts']}",
        f"- public boundary: {summary['public_boundary']}",
        "",
        "## Gates",
    ]
    for gate in summary["gates"]:
        lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(["", "## Archetype Coverage"])
    for row in summary["archetypes"]:
        status = "covered" if row["families"] else "gap"
        targets = ", ".join(f"`{item}`" for item in row["radia_targets"])
        lines.append(f"### {row['name']} ({status}, {row['cases']} cases)")
        lines.append(f"- radia-motor targets: {targets}")
        lines.append(f"- upgrade focus: {row['upgrade_focus']}")
        for fam in row["families"][:max_families]:
            reps = ", ".join(f"`{path}`" for path in fam["representative_paths"][:2])
            lines.append(
                f"- `{fam['family']}`: {fam['cases']} cases, "
                f"`{fam['quality_label']}`, `{fam['validation_level']}`"
            )
            if reps:
                lines.append(f"  representative: {reps}")
        if len(row["families"]) > max_families:
            lines.append(f"- ... {len(row['families']) - max_families} more families")

    lines.extend(["", "## Recommended Next Work"])
    for item in summary["recommended_next_work"]:
        targets = ", ".join(f"`{target}`" for target in item["radia_mcp_targets"])
        lines.append(f"{item['priority']}. {item['task']} radia targets: {targets}")
    return "\n".join(lines).rstrip()


def _motor_hybrid_family(goal: str) -> dict[str, Any]:
    g = goal.lower()
    if any(term in g for term in ("outer rotor bldc", "bldc outer", "outer-rotor bldc")):
        return {
            "family": "outer_rotor_bldc",
            "elf_query": "BLDC outer rotor motor",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='outer_rotor_bldc', electrical_angle_deg=...)",
            "age_targets": ["back_emf", "cogging_torque", "pm_airgap_flux"],
            "validation_focus": "outer-rotor radius ownership, magnet polarity, and phase EMF order",
        }
    if any(term in g for term in ("bldc", "six-step", "six step", "brushless dc")):
        return {
            "family": "bldc",
            "elf_query": "BLDC SPM motor flux linkage",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='bldc', electrical_angle_deg=...)",
            "age_targets": ["back_emf", "torque_angle", "harmonic_budget"],
            "validation_focus": "commutation sector, phase order, back-EMF, and torque ripple",
        }
    if any(term in g for term in ("afpm", "axial flux", "axial-flux", "face magnet")):
        return {
            "family": "afpm",
            "elf_query": "axial flux PM face magnet FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='afpm', electrical_angle_deg=...)",
            "age_targets": ["pm_airgap_flux", "back_emf", "skew_factor"],
            "validation_focus": "unfolded axial air-gap coordinates, face-magnet polarity, and skew offset",
        }
    if any(term in g for term in ("dfig", "doubly fed", "wound rotor generator")):
        return {
            "family": "dfig",
            "elf_query": "wound field rotor induction slip FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='dfig', slip_hz=...)",
            "age_targets": ["induction_machine", "slip_loss", "dq_control_layer"],
            "validation_focus": "stator/rotor frequency bases, slip sign, and power-balance residual",
        }
    if any(term in g for term in ("locked rotor", "blocked rotor")):
        return {
            "family": "locked_rotor_induction",
            "elf_query": "induction motor locked rotor OHM2 FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='locked_rotor_induction', slip_hz=...)",
            "age_targets": ["locked_rotor", "slip_loss", "deep_bar"],
            "validation_focus": "slip equals one, cage-loss positivity, and current scaling",
        }
    if any(term in g for term in ("line start", "line-start", "startup", "pull-in")):
        return {
            "family": "line_start_induction",
            "elf_query": "induction motor torque speed startup OHM2 FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='line_start_induction', slip_hz=...)",
            "age_targets": ["torque_speed", "induction_machine", "field_weakening"],
            "validation_focus": "startup slip grid, pull-in angle, cage loss, and final synchronous state",
        }
    if any(term in g for term in ("linear pm", "linear motor", "translator")):
        return {
            "family": "linear_pm",
            "elf_query": "linear PM motor translator offset FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='linear_pm', electrical_angle_deg=...)",
            "age_targets": ["linear_motor_force", "pm_airgap_flux", "force_report"],
            "validation_focus": "force unit dimension, translator offset, and PM track polarity",
        }
    if "stepper" in g:
        return {
            "family": "stepper",
            "elf_query": "stepper motor detent angle FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='stepper', electrical_angle_deg=...)",
            "age_targets": ["cogging_torque", "holding_torque", "pm_airgap_flux"],
            "validation_focus": "detent torque periodicity, phase excitation, and holding-torque sign",
        }
    if any(term in g for term in ("wound field", "wound-field", "rotor field")):
        return {
            "family": "wound_field_sync",
            "elf_query": "wound field synchronous motor rotor field FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='wound_field_sync', electrical_angle_deg=...)",
            "age_targets": ["synchronous_power_angle", "field_current", "flux_linkage"],
            "validation_focus": "rotor field current, stator phase current, and power-angle convention",
        }
    if any(term in g for term in ("induction", "slip", "cage", "deep bar")):
        return {
            "family": "induction",
            "elf_query": "induction motor cage slip OHM2 FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='induction', slip_hz=...)",
            "age_targets": ["induction_machine", "airgap_eddy_machine", "deep_bar"],
            "validation_focus": "rotor loss rises with slip, torque-slip peak, cage screening",
        }
    if any(term in g for term in ("srm", "switched reluctance", "sr motor")):
        return {
            "family": "srm",
            "elf_query": "SRM switched reluctance FLUM HBCU",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='srm', electrical_angle_deg=...)",
            "age_targets": ["reluctance_torque", "saturating_inductance"],
            "validation_focus": "angle-current torque sign, periodicity, nonlinear inductance",
        }
    if any(term in g for term in ("synrm", "reluctance motor")):
        return {
            "family": "synrm",
            "elf_query": "SynRM reluctance motor flux barrier FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='synrm', saliency_ratio_lq_over_ld=...)",
            "age_targets": ["synchronous_power_angle", "mtpa", "cross_saturation"],
            "validation_focus": "Ld/Lq saliency, reluctance torque, cross-saturation",
        }
    if any(term in g for term in ("vipm", "v-ipm", "v shaped", "v-shaped")):
        return {
            "family": "vipm",
            "elf_query": "V IPM barrier magnet saliency FLUM",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='vipm', electrical_angle_deg=...)",
            "age_targets": ["ld_lq", "mtpa", "demag_margin"],
            "validation_focus": "barrier angle, bridge saturation, magnet polarity, and saliency trend",
        }
    if any(term in g for term in ("ipm", "interior", "hairpin")):
        return {
            "family": "ipm",
            "elf_query": "IPM hairpin motor flux linkage",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='ipm', electrical_angle_deg=...)",
            "age_targets": ["ld_lq", "mtpa", "field_weakening", "demag_margin"],
            "validation_focus": "PM flux, saliency, MTPA current angle, demag margin",
        }
    if "hysteresis" in g:
        return {
            "family": "hysteresis",
            "elf_query": "hysteresis motor flux linkage",
            "mmm_call": "elf_motor_mmm_quick_check(motor_type='hysteresis')",
            "age_targets": ["hysteresis_motor_loss", "hysteresis_play"],
            "validation_focus": "separate geometry flux from stateful hysteresis loop loss",
        }
    return {
        "family": "spm",
        "elf_query": "SPM motor flux linkage sweep",
        "mmm_call": "elf_motor_mmm_quick_check(motor_type='spm', electrical_angle_deg=...)",
        "age_targets": ["back_emf", "cogging_torque", "ld_lq", "mtpa"],
        "validation_focus": "PM flux linkage, back-EMF constant, cogging order, Ld/Lq",
    }


def build_motor_hybrid_router(goal: str) -> dict[str, Any]:
    """Route a motor prompt across ELF decks and both radia motor lanes."""
    plan = _motor_hybrid_family(goal)
    routes = route_sample_decks(plan["elf_query"], limit=3)
    readiness = build_motor_readiness(family=plan["family"])
    return {
        "schema_version": "elf-motor-hybrid-router/v3",
        "goal": goal,
        "inferred_family": plan["family"],
        "public_boundary": (
            "This router only selects public ELF decks and public radia-motor "
            "validation calls. It does not execute ELF/MAGIC, run NGSolve, or "
            "publish solver outputs."
        ),
        "elf_deck_routes": [
            {
                "family": route["family"],
                "title": route["title"],
                "quality_label": route["quality_label"],
                "validation_level": route["validation_level"],
                "representative_decks": route["representative_decks"],
                "next_public_calls": route["next_calls"],
            }
            for route in routes
        ],
        "mmm_quick_check": {
            "server": "mcp-server-motor",
            "call": plan["mmm_call"],
            "role": "first-order sign/scale sanity check before heavy solves",
        },
        "age_validation": {
            "server": "mcp-server-radia-ngsolve / mcp-server-motor",
            "calls": [f'ngsolve_usage("{target}")' for target in plan["age_targets"]],
            "lane": "ngsolve_age",
            "role": "independent 2D AGE / dq / eddy-current validation anchor",
        },
        "local_elf_runner": {
            "call": f'elf_local_simulation_handoff("{goal}")',
            "role": "prepare a user-local ELF/MAGIC product run without exposing outputs",
        },
        "validation_focus": plan["validation_focus"],
        "motor_readiness": {
            "readiness": readiness["motor_readiness"],
            "motor_cases": readiness["motor_cases"],
            "motor_families": readiness["motor_families"],
            "gold_numeric_motor_families": readiness["gold_numeric_motor_families"],
        },
        "workflow": [
            "Select an ELF public deck route and inspect the representative .mai/.meg inputs.",
            "Run the radia-motor MMM quick check for sign and scale before spending solver time.",
            "Use ngsolve_age for the independent FE air-gap, torque, dq, and eddy validation target.",
            "Run ELF/MAGIC locally only after the deck and reduced physics checks are coherent.",
            "Promote only reduced, public-safe validation labels; keep raw solver outputs private.",
        ],
    }


def format_motor_hybrid_router(route: dict[str, Any]) -> str:
    """Format the hybrid ELF/radia/MMM motor routing plan."""
    lines = [
        "# ELF/radia motor hybrid router",
        "",
        f"- schema: `{route['schema_version']}`",
        f"- goal: {route['goal']}",
        f"- inferred family: `{route['inferred_family']}`",
        f"- validation focus: {route['validation_focus']}",
        f"- public boundary: {route['public_boundary']}",
        (
            f"- motor readiness: `{route['motor_readiness']['readiness']}` "
            f"({route['motor_readiness']['motor_cases']} cases, "
            f"{route['motor_readiness']['motor_families']} families, "
            f"{route['motor_readiness']['gold_numeric_motor_families']} gold motor anchors)"
        ),
        "",
        "## ELF Deck Route",
    ]
    for index, deck in enumerate(route["elf_deck_routes"], 1):
        reps = ", ".join(f"`{path}`" for path in deck["representative_decks"]) or "none"
        lines.append(f"{index}. `{deck['family']}` -- {deck['title']}")
        lines.append(f"   quality: `{deck['quality_label']}`, validation: `{deck['validation_level']}`")
        lines.append(f"   representative decks: {reps}")

    lines.extend(["", "## MMM Quick Check"])
    mmm = route["mmm_quick_check"]
    lines.append(f"- server: `{mmm['server']}`")
    lines.append(f"- call: `{mmm['call']}`")
    lines.append(f"- role: {mmm['role']}")

    lines.extend(["", "## AGE Validation"])
    age = route["age_validation"]
    lines.append(f"- server: `{age['server']}`")
    lines.append(f"- lane: `{age['lane']}`")
    lines.append(f"- role: {age['role']}")
    lines.extend(f"- `{call}`" for call in age["calls"])

    lines.extend(["", "## Local ELF/MAGIC Runner"])
    lines.append(f"- `{route['local_elf_runner']['call']}`")
    lines.append(f"- role: {route['local_elf_runner']['role']}")

    lines.extend(["", "## Workflow"])
    for i, step in enumerate(route["workflow"], 1):
        lines.append(f"{i}. {step}")
    return "\n".join(lines).rstrip()


def build_motor_mmm_quick_check(
    motor_type: str = "spm",
    pole_pairs: int = 4,
    airgap_radius_m: float = 0.05,
    stack_length_m: float = 0.05,
    airgap_m: float = 1.0e-3,
    turns_per_phase: float = 50.0,
    phase_current_a: float = 10.0,
    electrical_angle_deg: float = 0.0,
    magnet_br_t: float = 1.2,
    magnet_thickness_m: float = 3.0e-3,
    magnet_arc_fraction: float = 0.75,
    winding_factor: float = 0.933,
    carter_factor: float = 1.1,
    recoil_mu_r: float = 1.05,
    saliency_ratio_lq_over_ld: float = 1.5,
    slip_hz: float = 5.0,
    rotor_time_constant_s: float = 0.05,
    rotor_resistance_ohm: float = 0.2,
) -> dict[str, Any]:
    """Public-safe first-order 2D MMM/BEM-like motor sanity check."""
    t = motor_type.strip().lower()
    if any(term in t for term in ("dfig", "locked_rotor", "line_start", "induction", "cage", "im")):
        family = "induction"
        age_targets = ["induction_machine", "airgap_eddy_machine", "deep_bar", "slip_loss"]
        primary = "slip_loss_proxy"
        applicability = "Slip-frequency trend only; use AGE for field validation."
    elif any(term in t for term in ("bldc", "outer_rotor", "afpm", "axial", "linear_pm", "stepper")):
        family = t
        age_targets = ["back_emf", "cogging_torque", "pm_airgap_flux"]
        primary = "pm_flux_linkage_proxy"
        applicability = "PM flux-linkage sign/scale only; use AGE for topology-specific torque and force."
    elif any(term in t for term in ("srm", "switched", "sr motor")):
        family = "srm"
        age_targets = ["reluctance_torque", "saturating_inductance"]
        primary = "reluctance_torque_proxy"
        applicability = "Saliency sign and angle trend only; use AGE for torque maps."
    elif any(term in t for term in ("synrm", "reluctance")):
        family = "synrm"
        age_targets = ["synchronous_power_angle", "mtpa", "cross_saturation"]
        primary = "reluctance_torque_proxy"
        applicability = "Ld/Lq saliency trend only; use AGE for saturation maps."
    elif "ipm" in t or "interior" in t:
        family = "ipm"
        age_targets = ["ld_lq", "mtpa", "field_weakening", "demag_margin"]
        primary = "pm_plus_reluctance_torque_proxy"
        applicability = "PM flux and saliency sanity only; use AGE for dq maps."
    elif any(term in t for term in ("wound_field", "wound field", "rotor field")):
        family = "wound_field_sync"
        age_targets = ["synchronous_power_angle", "field_current", "flux_linkage"]
        primary = "field_current_flux_proxy"
        applicability = "Rotor-field flux scale only; use AGE for power-angle validation."
    elif "hysteresis" in t:
        family = "hysteresis"
        age_targets = ["hysteresis_motor_loss", "hysteresis_play"]
        primary = "pm_flux_proxy"
        applicability = "Geometry flux sanity only; hysteresis needs a stateful model."
    else:
        family = "spm"
        age_targets = ["back_emf", "cogging_torque", "ld_lq", "mtpa"]
        primary = "pm_flux_linkage_proxy"
        applicability = "PM flux-linkage and EMF scale only; use AGE for slotting/cogging."

    p = max(1, int(pole_pairs))
    radius = max(float(airgap_radius_m), 1e-9)
    stack = max(float(stack_length_m), 1e-9)
    gap = max(float(airgap_m), 1e-9)
    turns = max(float(turns_per_phase), 1e-9)
    theta = math.radians(float(electrical_angle_deg))
    carter_gap = max(float(carter_factor), 1e-9) * gap
    pole_pitch = math.pi * radius / p
    pole_area = max(float(magnet_arc_fraction), 1e-9) * pole_pitch * stack
    magnet_thickness = max(float(magnet_thickness_m), 1e-9)
    bgap = float(magnet_br_t) * magnet_thickness / (
        magnet_thickness + max(float(recoil_mu_r), 1e-9) * carter_gap
    )
    phi_pole = bgap * pole_area
    lambda_pm_peak = turns * max(float(winding_factor), 1e-9) * phi_pole
    lambda_phase = lambda_pm_peak * math.cos(theta)
    emf_constant = p * lambda_pm_peak
    torque_constant = 1.5 * p * lambda_pm_peak
    ld = MU0 * turns * turns * pole_area / carter_gap
    lq = ld * max(float(saliency_ratio_lq_over_ld), 1e-9)
    current = float(phase_current_a)
    iq = current * math.cos(theta)
    id_current = -current * math.sin(theta)
    pm_torque = 1.5 * p * lambda_pm_peak * iq
    reluctance_torque = 1.5 * p * (ld - lq) * id_current * iq
    slip_rad_s = 2.0 * math.pi * abs(float(slip_hz))
    x = slip_rad_s * max(float(rotor_time_constant_s), 1e-12)
    rotor_loss = 3.0 * current * current * max(float(rotor_resistance_ohm), 0.0) * (
        x * x / (1.0 + x * x)
    )
    induction_torque = rotor_loss / max(slip_rad_s, 1e-12)

    warnings = [
        "first-order 2D magnetic-circuit quick check, not a production solver",
        "no saturation iteration, no motion band, no end effects, no skew",
    ]
    if family == "induction":
        warnings.append("cage/end-ring coupling is represented only by a single-pole proxy")
    if family in {"afpm", "outer_rotor_bldc", "linear_pm", "stepper"}:
        warnings.append("topology-specific force or torque requires the AGE validation lane")
    if family == "hysteresis":
        warnings.append("hysteresis loop area and vector history are not modeled")

    return {
        "schema_version": "elf-motor-mmm-quick/v1",
        "family": family,
        "primary_quantity": primary,
        "applicability": applicability,
        "outputs": {
            "carter_gap_m": carter_gap,
            "pole_pitch_m": pole_pitch,
            "pole_area_m2": pole_area,
            "airgap_flux_density_t": bgap,
            "flux_per_pole_wb": phi_pole,
            "lambda_pm_peak_wb": lambda_pm_peak,
            "lambda_phase_wb": lambda_phase,
            "back_emf_v_per_rad_s_mech": emf_constant,
            "torque_constant_nm_per_a_peak": torque_constant,
            "ld_h": ld,
            "lq_h": lq,
            "id_a": id_current,
            "iq_a": iq,
            "pm_torque_nm": pm_torque,
            "reluctance_torque_nm": reluctance_torque,
            "total_dq_torque_proxy_nm": pm_torque + reluctance_torque,
            "rotor_loss_proxy_w": rotor_loss,
            "induction_torque_proxy_nm": induction_torque,
        },
        "recommended_age_targets": age_targets,
        "warnings": warnings,
        "public_boundary": (
            "This is an open, approximate quick check. It does not call "
            "ELF/MAGIC, NGSolve, or any commercial solver, and it does not "
            "encode private benchmark numbers."
        ),
    }


def format_motor_mmm_quick_check(result: dict[str, Any]) -> str:
    """Format the public 2D MMM/BEM-like quick check."""
    out = result["outputs"]
    lines = [
        "# ELF motor 2D MMM/BEM-like quick check",
        "",
        f"- schema: `{result['schema_version']}`",
        f"- inferred family: `{result['family']}`",
        f"- primary quantity: `{result['primary_quantity']}`",
        f"- applicability: {result['applicability']}",
        f"- public boundary: {result['public_boundary']}",
        "",
        "## Key Estimates",
        f"- effective Carter gap: `{out['carter_gap_m']:.6g}` m",
        f"- air-gap flux density: `{out['airgap_flux_density_t']:.6g}` T",
        f"- flux per pole: `{out['flux_per_pole_wb']:.6g}` Wb",
        f"- PM flux-linkage peak: `{out['lambda_pm_peak_wb']:.6g}` Wb-turn",
        f"- phase flux-linkage at angle: `{out['lambda_phase_wb']:.6g}` Wb-turn",
        f"- back-EMF constant: `{out['back_emf_v_per_rad_s_mech']:.6g}` V/(rad/s mechanical)",
        f"- torque constant: `{out['torque_constant_nm_per_a_peak']:.6g}` N.m/A peak",
        f"- Ld/Lq proxy: `{out['ld_h']:.6g}` H / `{out['lq_h']:.6g}` H",
        f"- dq torque proxy: `{out['total_dq_torque_proxy_nm']:.6g}` N.m",
        f"- induction rotor-loss proxy: `{out['rotor_loss_proxy_w']:.6g}` W",
        "",
        "## Route To AGE Validation",
    ]
    lines.extend(f"- `ngsolve_usage(\"{target}\")`" for target in result["recommended_age_targets"])
    lines.extend(["", "## Warnings"])
    lines.extend(f"- {warning}" for warning in result["warnings"])
    return "\n".join(lines).rstrip()


def build_sample_deck_cards(
    limit: int = 100,
    family: str | None = None,
    query: str | None = None,
    team28: bool = False,
) -> list[dict[str, Any]]:
    """Build compact cards over public ELF-runnable sample deck cases."""
    decks = load_sample_decks()
    mai_decks = [d for d in decks.values() if d.ext == "mai"]
    if team28:
        wanted = set(TEAM28_CASES)
        mai_decks = [d for d in mai_decks if (d.family, d.case) in wanted]
    if family:
        mai_decks = [d for d in mai_decks if family in d.family]

    cards = []
    for mai in sorted(mai_decks, key=lambda d: d.path):
        meg_path = mai.path[:-4] + ".meg"
        meg = decks.get(meg_path)
        meta = _family_meta(mai.family)
        haystack = " ".join(
            [
                mai.path,
                mai.family,
                mai.case,
                mai.text,
                meg.text if meg else "",
                " ".join(meta["tags"]),
            ]
        ).lower()
        if query:
            keywords = [k.lower() for k in query.split() if k.strip()]
            if not all(k in haystack for k in keywords):
                continue
        sol_blocks = _uniq(SOL_RE.findall(mai.text))
        pre_keywords = [kw for kw in KEYWORDS if re.search(rf"^\s*{kw}\b", mai.text, re.MULTILINE)]
        elements = _uniq(ELEMENT_RE.findall(meg.text if meg else ""))
        tags = list(meta["tags"])
        hint = meta["hint"]
        validation = get_family_validation(mai.family)
        if team28:
            hint = (
                "Use as a Python-interface seed/inspection deck; team28 is "
                "an orchestration manifest, not a normal ELF GUI/CLI "
                "deck-execution workflow."
            )
        cards.append(
            {
                "family": mai.family,
                "case": mai.case,
                "title": meta["title"],
                "tags": tags,
                "mai_path": mai.path,
                "meg_path": meg_path if meg else "",
                "sol_blocks": sol_blocks,
                "pre_keywords": pre_keywords,
                "elements": elements,
                "validation_level": validation["validation_level"],
                "validation_scope": validation["validation_scope"],
                "char_count": mai.char_count + (meg.char_count if meg else 0),
                "hint": hint,
            }
        )
    if team28:
        order = {key: i for i, key in enumerate(TEAM28_CASES)}
        cards.sort(key=lambda c: order[(c["family"], c["case"])])
    return cards[: max(0, limit)]


def build_team28_cards() -> list[dict[str, Any]]:
    """Build the curated 28-card Python-interface representative set."""
    return build_sample_deck_cards(limit=28, team28=True)


def build_representative_cards(area: str | None = None, limit: int = 36) -> list[dict[str, Any]]:
    """Build the curated public representative set across the 1360-case corpus."""
    area_filter = area.lower() if area else ""
    decks = load_sample_decks()
    cards = []
    for entry in REPRESENTATIVE_CASES:
        if area_filter and area_filter not in entry["area"].lower() and area_filter not in entry["family"].lower():
            continue
        family = entry["family"]
        case = entry["case"]
        mai_path = f"{family}/{case}/{case}.mai"
        meg_path = f"{family}/{case}/{case}.meg"
        mai = decks.get(mai_path)
        meg = decks.get(meg_path)
        if not mai or not meg:
            continue
        meta = _family_meta(family)
        validation = get_family_validation(family)
        quality = quality_label_for_family(family)
        sol_blocks = _uniq(SOL_RE.findall(mai.text))
        pre_keywords = [kw for kw in KEYWORDS if re.search(rf"^\s*{kw}\b", mai.text, re.MULTILINE)]
        elements = _uniq(ELEMENT_RE.findall(meg.text))
        cards.append(
            {
                "area": entry["area"],
                "family": family,
                "case": case,
                "title": meta["title"],
                "reason": entry["reason"],
                "tags": list(meta["tags"]),
                "mai_path": mai_path,
                "meg_path": meg_path,
                "sol_blocks": sol_blocks,
                "pre_keywords": pre_keywords,
                "elements": elements,
                "validation_level": validation["validation_level"],
                "validation_scope": validation["validation_scope"],
                "quality_label": quality["label"],
                "quality_display": quality["display"],
                "quality_meaning": quality["meaning"],
                "recommended_use": quality["recommended_use"],
            }
        )
    return cards[: max(0, limit)]


def format_representative_cards(cards: list[dict[str, Any]]) -> str:
    """Format representative sample cards as Markdown."""
    if not cards:
        return "# ELF public representative samples\n\nNo representative samples matched."
    lines = [
        f"# ELF public representative samples ({len(cards)} cards)",
        "",
        "Use these as first-stop examples before browsing the full 1360-case corpus.",
        "",
    ]
    for i, card in enumerate(cards, 1):
        lines.append(f"## {i}. {card['title']} / {card['case']}")
        lines.append(f"- area: `{card['area']}`")
        lines.append(f"- family: `{card['family']}`")
        lines.append(f"- files: `{card['mai_path']}` + `{card['meg_path']}`")
        lines.append(f"- why representative: {card['reason']}")
        lines.append(
            f"- quality: `{card['quality_label']}` ({card['quality_display']}) - "
            f"{card['quality_meaning']}"
        )
        lines.append(f"- validation: `{card['validation_level']}`")
        lines.append(f"- SOL: {', '.join(card['sol_blocks']) if card['sol_blocks'] else '(none)'}")
        lines.append(f"- PRE: {', '.join(card['pre_keywords']) if card['pre_keywords'] else '(none)'}")
        lines.append(f"- elements: {', '.join(card['elements']) if card['elements'] else '(none)'}")
        lines.append("")
    return "\n".join(lines).rstrip()


def format_public_promotion(audience: str = "collaborator") -> str:
    """Return public-safe promotional copy for the 1360-case corpus."""
    audience_l = audience.lower()
    if audience_l in {"ja", "jp", "japanese", "yano", "collaborator"}:
        return (
            "# ELF-mcp-server public promotion draft\n\n"
            "ELF-mcp-server は、ELF/MAGIC の入力ファイル作成を支援するための "
            "公開 MCP サーバです。公開パッケージには、ELF/MAGIC で読みやすい "
            "`.mai` / `.meg` 入力デッキ 1360 例、合計 2720 入力ファイルを収録し、"
            "モータ、変圧器、MRI、WPT、誘導加熱、加速器用電磁石、アクチュエータ、"
            "磁気ギア、NDT、数値検証アンカーなどを横断的に扱えるようにしました。\n\n"
            "単なる例題集ではなく、MCP クライアントがユーザーのプロンプトから "
            "適切な入力デッキ family を選び、代表例を開き、検証レベルを確認し、"
            "次に見るべき recipe へ進めるための知識ベースとして整備しています。"
            "全 family は公開 manifest で `validation: passed` として管理され、"
            "674 例は `gold_numeric_invariant`、410 例は "
            "`silver_observable_contract`、276 例は `silver_proxy_energy` "
            "という品質ラベルで区別できます。\n\n"
            "公開境界も明確にしています。パッケージに含めるのは、入力デッキ、"
            "公開ドキュメント、recipe、validation metadata だけです。solver 出力、"
            "比較ログ、機械ローカル path、非公開 provenance は含めません。"
            "そのため、研究開発で育てた知見を安全に、かつ実用的に MCP から再利用できます。\n\n"
            "矢野様へ紹介する場合は、"
            "「ELF/MAGIC の使い方を AI agent が迷わず学べるよう、1360 件の公開入力例、"
            "410 件の observable-contract 品質強化、品質ラベル、代表例ルーティングを"
            "備えた MCP サーバとして整備しました」"
            "という一文が一番伝わりやすいです。"
        )
    return (
        "# ELF-mcp-server public promotion draft\n\n"
        "ELF-mcp-server is a public documentation MCP server for authoring "
        "ELF/MAGIC input files. It bundles 1360 public runnable `.mai`/`.meg` "
        "input-deck cases, 2720 input files total, spanning motors, transformers, "
        "MRI, WPT, induction heating, accelerator magnets, actuators, magnetic "
        "gears, NDT probes, and numeric validation anchors.\n\n"
        "The corpus is organized as an agent-facing knowledge base rather than "
        "a raw example dump: MCP clients can route a user prompt to a suitable "
        "sample family, inspect representative decks, check public validation "
        "levels, and continue into workflow recipes. Quality labels distinguish "
        "674 `gold_numeric_invariant` cases, 410 `silver_observable_contract` "
        "cases, and 276 `silver_proxy_energy` cases.\n\n"
        "The public boundary is explicit. The package contains input decks, "
        "public documentation, recipes, and validation metadata only; it does "
        "not bundle solver outputs, comparison logs, machine-local paths, or "
        "private provenance."
    )


def format_sample_deck_cards(cards: list[dict[str, Any]], title: str = "ELF public sample deck playbook") -> str:
    """Format compact sample deck cards as Markdown."""
    if not cards:
        return f"# {title}\n\nNo sample deck cards matched."
    lines = [f"# {title} ({len(cards)} cards)", ""]
    for i, card in enumerate(cards, 1):
        lines.append(f"## {i}. {card['title']} / {card['case']}")
        lines.append(f"- family: `{card['family']}`")
        lines.append(f"- files: `{card['mai_path']}` + `{card['meg_path']}`")
        lines.append(f"- tags: {', '.join(card['tags'])}")
        lines.append(f"- SOL: {', '.join(card['sol_blocks']) if card['sol_blocks'] else '(none)'}")
        lines.append(f"- PRE: {', '.join(card['pre_keywords']) if card['pre_keywords'] else '(none)'}")
        lines.append(f"- elements: {', '.join(card['elements']) if card['elements'] else '(none)'}")
        lines.append(
            f"- validation: `{card['validation_level']}` - {card['validation_scope']}"
        )
        lines.append(f"- hint: {card['hint']}")
        lines.append("")
    return "\n".join(lines).rstrip()


def format_team28_cards(cards: list[dict[str, Any]]) -> str:
    """Format team28 cards with the required Python-interface manifest note."""
    body = format_sample_deck_cards(cards, title="ELF Python-interface team28")
    note = (
        "# team28 Python-interface seed manifest\n\n"
        "team28 is a Python-interface seed manifest, not a normal ELF GUI/CLI "
        "deck-execution workflow. The public `.mai`/`.meg` paths below are "
        "seed decks and inspection material; runtime orchestration belongs to "
        "the ELF Python interface, outside this documentation MCP server.\n\n"
    )
    return note + body
