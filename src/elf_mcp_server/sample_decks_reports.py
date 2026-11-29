"""Text formatting of the sample-deck summaries."""

from __future__ import annotations

from typing import Any

from .sample_decks_data import (
    CROSS_VALIDATION_METHODS,
    PHYSICAL_QUANTITY_ORDER,
    QUALITY_LABEL_DEFINITIONS,
    QUALITY_LABEL_DISPLAY_ORDER,
    VALIDATION_LEVEL_DESCRIPTIONS,
    VALIDATION_LEVEL_ORDER,
)


def _ordered_levels(counts: dict[str, dict[str, Any]]) -> list[str]:
    ordered = [level for level in VALIDATION_LEVEL_ORDER if level in counts]
    ordered.extend(sorted(level for level in counts if level not in ordered))
    return ordered


def format_validation_summary(summary: dict[str, Any], max_families: int = 20) -> str:
    """Format public validation metadata as Markdown."""
    lines = [
        "# Public sample-deck validation",
        "",
        f"- manifest schema: {summary['schema_version']}",
        (
            f"- public corpus: {summary['total_cases']} cases, "
            f"{summary['total_input_files']} input files, "
            f"{summary['total_families']} families"
        ),
        "- publication rule: only manifest-listed `validation: passed` families are bundled",
        "",
        "## Validation levels",
    ]
    for level in _ordered_levels(summary["level_counts"]):
        count = summary["level_counts"][level]
        description = count.get("description") or VALIDATION_LEVEL_DESCRIPTIONS.get(level, "")
        lines.append(
            f"- `{level}`: {count['families']} families, "
            f"{count['cases']} cases, {count['input_files']} input files"
        )
        if description:
            lines.append(f"  scope: {description}")

    lines.extend(["", "## Selected families"])
    filter_bits = []
    if summary["family_filter"]:
        filter_bits.append(f"family contains `{summary['family_filter']}`")
    if summary["level_filter"]:
        filter_bits.append(f"level is `{summary['level_filter']}`")
    if filter_bits:
        lines.append(f"- filter: {', '.join(filter_bits)}")
    else:
        lines.append("- filter: none")
    lines.append(
        f"- selected: {summary['selected_family_count']} families, "
        f"{summary['selected_cases']} cases, "
        f"{summary['selected_input_files']} input files"
    )

    shown = summary["families"][: max(0, max_families)]
    for row in shown:
        lines.append(
            f"- `{row['family']}`: {row['cases']} cases, "
            f"level `{row['validation_level']}`, checks: {', '.join(row['checks'])}"
        )
        if row.get("validation_scope"):
            lines.append(f"  scope: {row['validation_scope']}")
    hidden = summary["selected_family_count"] - len(shown)
    if hidden > 0:
        lines.append(f"- ... {hidden} more families. Narrow with `family=` or `level=`.")

    lines.extend(["", "## Limits"])
    lines.extend(f"- {item}" for item in summary["limitations"])
    batches = summary.get("publication_batches", {})
    if batches:
        lines.extend(["", "## 100-case publication checkpoints"])
        lines.append(f"- checkpoint size: {batches['checkpoint_size']} cases")
        lines.append(
            f"- baseline: {batches['full_100_case_batches']} full checkpoints "
            f"+ {batches['remainder_cases']} release-remainder cases "
            f"({batches['total_cases']} cases total)"
        )
        lines.append(
            f"- next checkpoint: {batches['next_checkpoint_cases']} cases; "
            f"{batches['additional_cases_needed_for_next_100_case_checkpoint']} "
            "additional validated cases would make the next optional increment"
        )
        for batch in batches["batches"][:5]:
            level_bits = ", ".join(
                f"{name}:{count}"
                for name, count in sorted(batch["validation_level_counts"].items())
            )
            lines.append(
                f"- `{batch['batch_id']}`: {batch['case_start']}-{batch['case_end']} "
                f"({batch['case_count']} cases, {batch['batch_kind']}, {level_bits})"
            )
        hidden_batches = batches["total_batches"] - min(5, len(batches["batches"]))
        if hidden_batches > 0:
            lines.append(f"- ... {hidden_batches} more checkpoint batches.")
    lines.extend(["", "## Recommended MCP calls"])
    lines.extend(f"- `{call}`" for call in summary["recommended_calls"])
    return "\n".join(lines).rstrip()


def format_validation_matrix(summary: dict[str, Any], max_families: int = 24) -> str:
    """Format the prompt-to-validation matrix as Markdown."""
    lines = [
        "# Public sample-deck validation matrix",
        "",
        (
            f"- corpus: {summary['total_cases']} cases, "
            f"{summary['total_families']} families"
        ),
        (
            f"- selected: {summary['selected_cases']} cases, "
            f"{summary['selected_family_count']} families"
        ),
    ]
    filters = []
    if summary["quantity_filter"]:
        filters.append(f"quantity contains `{summary['quantity_filter']}`")
    if summary["family_filter"]:
        filters.append(f"family contains `{summary['family_filter']}`")
    if summary["label_filter"]:
        filters.append(f"label contains `{summary['label_filter']}`")
    lines.append(f"- filter: {', '.join(filters) if filters else 'none'}")

    if summary.get("validation_matrix_gates"):
        lines.extend(["", f"## Validation Matrix Gates ({summary['validation_matrix_gate_status']})"])
        for gate in summary["validation_matrix_gates"]:
            lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(["", "## Quantity Matrix"])
    for key, row in summary["quantities"].items():
        methods = ", ".join(f"`{method}`" for method in row["validation_methods"])
        if not methods:
            methods = "none"
        enhancements = ", ".join(
            f"`{enhancement}`" for enhancement in row["quality_enhancements"]
        )
        reps = ", ".join(f"`{path}`" for path in row["representative_paths"])
        lines.append(
            f"- `{key}` ({row['display']}): {row['families']} families, "
            f"{row['cases']} quantity-case hits, "
            f"{row['gold_cases']} gold, {row['silver_cases']} silver"
        )
        lines.append(f"  observable: {row['observable']}")
        lines.append(f"  validation focus: {row['validation_focus']}")
        lines.append(f"  methods: {methods}")
        if enhancements:
            lines.append(f"  quality enhancements: {enhancements}")
        if reps:
            lines.append(f"  representatives: {reps}")

    lines.extend(["", "## Family Routes"])
    shown = summary["families"][: max(0, max_families)]
    for row in shown:
        quantities = ", ".join(f"`{key}`" for key in row["quantity_keys"])
        methods = ", ".join(
            f"`{method['check']}`" for method in row["validation_methods"]
        )
        if not methods:
            methods = "none"
        enhancements = ", ".join(
            f"`{method['check']}`" for method in row.get("quality_enhancements", [])
        )
        lines.append(
            f"- `{row['family']}`: {row['cases']} cases, "
            f"`{row['quality_label']}`, quantities: {quantities}"
        )
        lines.append(f"  validation: `{row['validation_level']}`, methods: {methods}")
        if enhancements:
            lines.append(f"  quality enhancement: {enhancements}")
        if row["representative_paths"]:
            lines.append(
                "  representative: "
                + ", ".join(f"`{path}`" for path in row["representative_paths"][:2])
            )
        if row["recommended_calls"]:
            lines.append(f"  next call: `{row['recommended_calls'][0]}`")
    hidden = summary["selected_family_count"] - len(shown)
    if hidden > 0:
        lines.append(f"- ... {hidden} more families. Narrow with `quantity=`, `family=`, or `label=`.")

    lines.extend(["", "## Public-Safe Notes"])
    lines.extend(f"- {note}" for note in summary["notes"])
    return "\n".join(lines).rstrip()


def format_observable_contract_summary(
    summary: dict[str, Any],
    max_families: int = 32,
) -> str:
    """Format the 410-case observable-contract audit as Markdown."""
    lines = [
        "# Public observable-contract quality audit",
        "",
        (
            f"- enhanced corpus: {summary['enhanced_cases']} cases, "
            f"{summary['enhanced_family_count']} families"
        ),
        (
            f"- configured families: {summary['configured_family_count']}; "
            f"missing families: {summary['missing_family_count']}; "
            f"failed cases: {summary['failed_case_count']}"
        ),
    ]
    filters = []
    if summary["family_filter"]:
        filters.append(f"family contains `{summary['family_filter']}`")
    if summary["label_filter"]:
        filters.append(f"label contains `{summary['label_filter']}`")
    lines.append(f"- filter: {', '.join(filters) if filters else 'none'}")

    if summary.get("observable_contract_gates"):
        lines.extend(["", f"## Observable Contract Gates ({summary['observable_contract_gate_status']})"])
        for gate in summary["observable_contract_gates"]:
            lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(["", "## Families"])
    shown = summary["families"][: max(0, max_families)]
    for row in shown:
        quantities = ", ".join(f"`{key}`" for key in row["quantity_keys"])
        markers = ", ".join(f"`{marker}`" for marker in row["required_markers"])
        reps = ", ".join(f"`{path}`" for path in row["representative_paths"])
        lines.append(
            f"- `{row['family']}`: {row['cases']} cases, "
            f"{row['passed_cases']} passed, `{row['quality_label']}`"
        )
        lines.append(f"  quantities: {quantities}")
        lines.append(f"  required markers: {markers}")
        lines.append(f"  enhancement: `{row['enhancement_check']['check']}`")
        if reps:
            lines.append(f"  representatives: {reps}")
    hidden = summary["enhanced_family_count"] - len(shown)
    if hidden > 0:
        lines.append(f"- ... {hidden} more families. Narrow with `family=`.")

    if summary["failed_cases"]:
        lines.extend(["", "## Failed Cases"])
        for failed in summary["failed_cases"]:
            missing = ", ".join(f"`{marker}`" for marker in failed["missing_markers"])
            lines.append(f"- `{failed['path']}` missing {missing}")

    lines.extend(["", "## Public-Safe Notes"])
    lines.extend(f"- {note}" for note in summary["notes"])
    return "\n".join(lines).rstrip()


def format_quality_summary(summary: dict[str, Any], max_families: int = 30) -> str:
    """Format public quality-label metadata as Markdown."""
    lines = [
        "# Public sample-deck quality labels",
        "",
        (
            f"- corpus: {summary['total_cases']} cases, "
            f"{summary['total_input_files']} input files"
        ),
        (
            f"- selected: {summary['selected_family_count']} families, "
            f"{summary['selected_cases']} cases, "
            f"{summary['selected_input_files']} input files"
        ),
        "",
        f"## Publication Quality Gates ({summary['quality_gate_status']})",
    ]
    for gate in summary["quality_gates"]:
        lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(
        [
            "",
            "## Label Definitions",
        ]
    )
    for label_key in QUALITY_LABEL_DISPLAY_ORDER:
        label = QUALITY_LABEL_DEFINITIONS.get(label_key)
        if not label:
            continue
        counts = summary["label_counts"].get(
            label["label"], {"families": 0, "cases": 0, "input_files": 0}
        )
        lines.append(
            f"- `{label['label']}` ({label['display']}): "
            f"{counts['families']} families, {counts['cases']} cases"
        )
        lines.append(f"  meaning: {label['meaning']}")
        lines.append(f"  recommended use: {label['recommended_use']}")

    lines.extend(["", "## Families"])
    shown = summary["families"][: max(0, max_families)]
    for row in shown:
        lines.append(
            f"- `{row['family']}`: {row['cases']} cases, "
            f"`{row['quality_label']}`, level `{row['validation_level']}`"
        )
        lines.append(f"  title: {row['title']}")
        lines.append(f"  use: {row['recommended_use']}")
    hidden = summary["selected_family_count"] - len(shown)
    if hidden > 0:
        lines.append(f"- ... {hidden} more families. Narrow with `family=` or `label=`.")
    return "\n".join(lines).rstrip()


def format_physical_quantity_summary(
    summary: dict[str, Any],
    max_quantities: int = 16,
    max_families: int = 30,
) -> str:
    """Format public physical-quantity coverage as Markdown."""
    lines = [
        "# Public sample-deck physical quantity coverage",
        "",
        f"- corpus: {summary['total_cases']} cases, {summary['total_families']} families",
        (
            f"- selected: {summary['selected_cases']} cases, "
            f"{summary['selected_family_count']} families"
        ),
    ]
    if summary.get("quantity_filter"):
        lines.append(f"- quantity filter: `{summary['quantity_filter']}`")
    if summary.get("family_filter"):
        lines.append(f"- family filter: `{summary['family_filter']}`")

    if summary.get("physical_gates"):
        lines.extend(["", f"## Physical Quantity Gates ({summary['physical_gate_status']})"])
        for gate in summary["physical_gates"]:
            lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(["", "## Quantity Coverage"])
    shown_quantity_keys = [
        key
        for key in PHYSICAL_QUANTITY_ORDER
        if key in summary["quantity_counts"]
    ][: max(0, max_quantities)]
    for key in shown_quantity_keys:
        row = summary["quantity_counts"][key]
        lines.append(
            f"- `{key}` ({row['display']}): {row['cases']} cases, "
            f"{row['families']} families, {row['gold_cases']} gold, "
            f"{row['silver_cases']} silver"
        )
        lines.append(f"  observable: {row['observable']}")
        lines.append(f"  validation focus: {row['validation_focus']}")
        if row["representative_paths"]:
            lines.append("  representatives: " + ", ".join(f"`{p}`" for p in row["representative_paths"]))
    hidden_quantities = len(summary["quantity_counts"]) - len(shown_quantity_keys)
    if hidden_quantities > 0:
        lines.append(f"- ... {hidden_quantities} more quantities.")

    lines.extend(["", "## Families"])
    shown_families = summary["families"][: max(0, max_families)]
    for row in shown_families:
        quantity_list = ", ".join(f"`{key}`" for key in row["quantity_keys"])
        lines.append(
            f"- `{row['family']}`: {row['cases']} selected cases, "
            f"`{row['quality_label']}`, quantities: {quantity_list}"
        )
        lines.append(f"  title: {row['title']}")
        if row["representative_paths"]:
            lines.append(
                "  representative: "
                + ", ".join(f"`{path}`" for path in row["representative_paths"])
            )
    hidden_families = summary["selected_family_count"] - len(shown_families)
    if hidden_families > 0:
        lines.append(f"- ... {hidden_families} more families. Narrow with `quantity=` or `family=`.")

    lines.extend(["", "## Use Notes"])
    lines.extend(f"- {note}" for note in summary["limitations"])
    return "\n".join(lines).rstrip()


def format_cross_validation_summary(
    summary: dict[str, Any],
    max_families: int = 30,
    max_upgrade_candidates: int = 12,
) -> str:
    """Format public cross-validation coverage as Markdown."""
    lines = [
        "# Public sample-deck cross-validation audit",
        "",
        f"- corpus: {summary['total_cases']} cases, {summary['total_families']} families",
        (
            f"- selected: {summary['selected_cases']} cases, "
            f"{summary['selected_family_count']} families"
        ),
    ]
    if summary.get("family_filter"):
        lines.append(f"- family filter: `{summary['family_filter']}`")
    if summary.get("level_filter"):
        lines.append(f"- level filter: `{summary['level_filter']}`")

    if summary.get("cross_validation_gates"):
        lines.extend(["", f"## Cross-Validation Gates ({summary['cross_validation_gate_status']})"])
        for gate in summary["cross_validation_gates"]:
            lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(["", "## Methods"])
    for check, method in CROSS_VALIDATION_METHODS.items():
        counts = summary["method_counts"].get(check, {"families": 0, "cases": 0})
        lines.append(
            f"- `{check}` ({method['display']}): "
            f"{counts['cases']} cases, {counts['families']} families, "
            f"strength `{method['strength']}`"
        )
        lines.append(f"  meaning: {method['meaning']}")

    gaps = summary["gaps"]
    lines.extend(["", "## Gaps"])
    if gaps["families_without_independent_cross_validation"] == 0:
        lines.append("- No family is missing independent NGSolve cross-validation.")
    else:
        lines.append(
            "- Families missing independent NGSolve cross-validation: "
            + ", ".join(f"`{fam}`" for fam in gaps["gap_families"])
        )
    if gaps["families_without_physical_quantity"] == 0:
        lines.append("- No cross-validated family is missing physical-quantity mapping.")
    else:
        lines.append(
            "- Families missing physical-quantity mapping: "
            + ", ".join(f"`{fam}`" for fam in gaps["gap_families"])
        )

    lines.extend(["", "## Families"])
    shown = summary["families"][: max(0, max_families)]
    for row in shown:
        methods = ", ".join(f"`{m['check']}`" for m in row["cross_validation_methods"])
        quantities = ", ".join(f"`{q}`" for q in row["quantity_keys"])
        lines.append(
            f"- `{row['family']}`: {row['cases']} cases, "
            f"`{row['quality_label']}`, methods: {methods}"
        )
        lines.append(f"  quantities: {quantities}")
        lines.append(f"  scope: {row['validation_scope']}")
    hidden = summary["selected_family_count"] - len(shown)
    if hidden > 0:
        lines.append(f"- ... {hidden} more families. Narrow with `family=` or `level=`.")

    if summary["upgrade_candidates"]:
        lines.extend(["", "## Silver-To-Gold Upgrade Candidates"])
        shown_upgrades = summary["upgrade_candidates"][: max(0, max_upgrade_candidates)]
        for row in shown_upgrades:
            quantities = ", ".join(f"`{q}`" for q in row["quantity_keys"])
            lines.append(
                f"- `{row['family']}`: {row['cases']} cases, "
                f"`{row.get('quality_label', 'silver_proxy_energy')}`, "
                f"current `{row['current_cross_validation']}`, quantities: {quantities}"
            )
            lines.append(f"  possible upgrade: {row['possible_upgrade']}")
        hidden_upgrades = len(summary["upgrade_candidates"]) - len(shown_upgrades)
        if hidden_upgrades > 0:
            lines.append(f"- ... {hidden_upgrades} more silver families.")

    lines.extend(["", "## Use Notes"])
    lines.extend(f"- {note}" for note in summary["limitations"])
    return "\n".join(lines).rstrip()


def format_duplicate_audit(summary: dict[str, Any], max_groups: int = 8) -> str:
    """Format the MCP-oriented duplicate audit as Markdown."""
    lines = [
        "# Public sample-deck duplicate audit",
        "",
        (
            f"- corpus: {summary['total_cases']} cases, "
            f"{summary['total_input_files']} input files"
        ),
        f"- filter: {summary['family_filter'] or 'none'}",
        f"- deletion recommendation: `{summary['delete_recommendation']}`",
        f"- MCP display recommendation: {summary['mcp_display_recommendation']}",
        "",
        f"## Duplicate Gates ({summary['audit_gate_status']})",
    ]
    for gate in summary["gates"]:
        lines.append(f"- {gate['status']} `{gate['gate']}`: {gate['detail']}")

    lines.extend(
        [
            "",
            "## Exact Pair Duplicates",
            (
                f"- exact `.mai` + `.meg` duplicate groups: "
                f"{summary['exact_pair_duplicate_groups']}"
            ),
            (
                f"- duplicate cases: {summary['exact_pair_duplicate_cases']}; "
                f"safe-delete candidates: {summary['exact_pair_delete_candidates']}"
            ),
        ]
    )
    if summary["exact_pair_duplicates"]:
        for row in summary["exact_pair_duplicates"][: max(0, max_groups)]:
            lines.append(
                f"- hash `{row['hash']}`: {row['count']} cases, "
                f"{row['family_count']} families"
            )
            for case in row["cases"][:4]:
                lines.append(f"  - `{case['mai_path']}` + `{case['meg_path']}`")
    else:
        lines.append("- No exact pair duplicates were found; no deck deletion is recommended.")

    lines.extend(
        [
            "",
            "## MCP Collapse Candidates",
            (
                f"- `.mai` reuse groups: {summary['mai_reuse_groups']} groups, "
                f"{summary['mai_reuse_files']} files"
            ),
            (
                f"- `.meg` reuse groups: {summary['meg_reuse_groups']} groups, "
                f"{summary['meg_reuse_files']} files"
            ),
            (
                f"- cross-family `.meg` reuse: "
                f"{summary['cross_family_meg_reuse_groups']} groups, "
                f"{summary['cross_family_meg_reuse_files']} files"
            ),
        ]
    )

    def add_reuse_section(title: str, rows: list[dict[str, Any]]) -> None:
        lines.extend(["", f"### {title}"])
        if not rows:
            lines.append("- none")
            return
        for row in rows[: max(0, max_groups)]:
            families = ", ".join(f"`{family}`" for family in row["families"][:4])
            if row["family_count"] > 4:
                families += f", ... {row['family_count'] - 4} more"
            lines.append(
                f"- hash `{row['hash']}`: {row['count']} files, "
                f"{row['family_count']} families ({families})"
            )
            for path in row.get("paths", [])[:4]:
                lines.append(f"  - `{path}`")

    add_reuse_section(".mai control reuse", summary["mai_reuse_examples"])
    add_reuse_section(".meg geometry reuse", summary["meg_reuse_examples"])
    add_reuse_section(
        "cross-family .meg geometry reuse",
        summary["cross_family_meg_reuse_examples"],
    )

    lines.extend(["", "## Public-Safe Notes"])
    lines.extend(f"- {note}" for note in summary["public_use_notes"])
    return "\n".join(lines).rstrip()
