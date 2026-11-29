"""Validation, quality and coverage summaries of the public sample decks."""

from __future__ import annotations

import hashlib
from typing import Any

from .sample_decks_data import (
    CROSS_VALIDATION_METHODS,
    ENHANCED_OBSERVABLE_CONTRACT_FAMILIES,
    GOLD_PHYSICS_ANCHORS,
    PHYSICAL_QUANTITY_DEFINITIONS,
    PHYSICAL_QUANTITY_ORDER,
    PUBLIC_FORBIDDEN_OUTPUT_SUFFIXES,
    PUBLIC_FORBIDDEN_TEXT_MARKERS,
    PUBLIC_OBSERVABLE_CONTRACT_CHECK,
    QUALITY_LABELS,
    QUALITY_LABEL_DEFINITIONS,
    REPRESENTATIVE_CASES,
    VALIDATION_LIMITATIONS,
    VALIDATION_MATRIX_NOTES,
)
from .sample_decks_store import (
    SampleDeck,
    _family_meta,
    _sample_cases,
    _sample_root,
    _validation_counts,
    _walk_public_files,
    build_publication_batch_summary,
    family_has_observable_contract,
    get_family_validation,
    load_publication_batches,
    load_sample_decks,
    load_validated_manifest,
    quality_label_for_family,
    representative_paths_for_family,
)


def _public_gate(name: str, passed: bool, detail: str) -> dict[str, str]:
    return {
        "gate": name,
        "status": "PASS" if passed else "FAIL",
        "detail": detail,
    }


def _normalise_duplicate_text(text: str) -> str:
    """Normalize deck text for stable duplicate checks without changing semantics."""
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in normalised.split("\n")).strip()


def _duplicate_hash(text: str) -> str:
    return hashlib.sha256(_normalise_duplicate_text(text).encode("utf-8")).hexdigest()


def _sample_duplicate_facts(decks: dict[str, SampleDeck]) -> dict[str, Any]:
    """Classify exact case duplicates and single-file reuse in public decks."""
    pair_hashes: dict[str, list[dict[str, str]]] = {}
    mai_hashes: dict[str, list[dict[str, str]]] = {}
    meg_hashes: dict[str, list[dict[str, str]]] = {}
    missing_meg: list[str] = []
    missing_mai: list[str] = []

    for deck in decks.values():
        entry = {
            "path": deck.path,
            "family": deck.family,
            "case": deck.case,
            "ext": deck.ext,
        }
        if deck.ext == "mai":
            mai_hashes.setdefault(_duplicate_hash(deck.text), []).append(entry)
            meg_path = deck.path.rsplit(".", 1)[0] + ".meg"
            meg = decks.get(meg_path)
            if meg is None:
                missing_meg.append(deck.path)
                continue
            pair_key = hashlib.sha256(
                (
                    _normalise_duplicate_text(deck.text)
                    + "\n---MEG---\n"
                    + _normalise_duplicate_text(meg.text)
                ).encode("utf-8")
            ).hexdigest()
            pair_hashes.setdefault(pair_key, []).append(
                {
                    "family": deck.family,
                    "case": deck.case,
                    "mai_path": deck.path,
                    "meg_path": meg_path,
                }
            )
        elif deck.ext == "meg":
            meg_hashes.setdefault(_duplicate_hash(deck.text), []).append(entry)
            mai_path = deck.path.rsplit(".", 1)[0] + ".mai"
            if mai_path not in decks:
                missing_mai.append(deck.path)

    pair_duplicate_groups = {
        key: rows for key, rows in pair_hashes.items() if len(rows) > 1
    }
    mai_reuse_groups = {
        key: rows for key, rows in mai_hashes.items() if len(rows) > 1
    }
    meg_reuse_groups = {
        key: rows for key, rows in meg_hashes.items() if len(rows) > 1
    }
    cross_family_meg_reuse_groups = {
        key: rows
        for key, rows in meg_reuse_groups.items()
        if len({row["family"] for row in rows}) > 1
    }

    return {
        "case_pairs": len(pair_hashes),
        "missing_meg": sorted(missing_meg),
        "missing_mai": sorted(missing_mai),
        "pair_duplicate_groups": pair_duplicate_groups,
        "mai_reuse_groups": mai_reuse_groups,
        "meg_reuse_groups": meg_reuse_groups,
        "cross_family_meg_reuse_groups": cross_family_meg_reuse_groups,
        "pair_duplicate_cases": sum(len(rows) for rows in pair_duplicate_groups.values()),
        "pair_delete_candidates": sum(len(rows) - 1 for rows in pair_duplicate_groups.values()),
        "mai_reuse_files": sum(len(rows) for rows in mai_reuse_groups.values()),
        "meg_reuse_files": sum(len(rows) for rows in meg_reuse_groups.values()),
        "cross_family_meg_reuse_files": sum(
            len(rows) for rows in cross_family_meg_reuse_groups.values()
        ),
    }


def _duplicate_group_rows(
    groups: dict[str, list[dict[str, str]]],
    max_groups: int,
    *,
    pair: bool = False,
) -> list[dict[str, Any]]:
    rows = []
    ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
    for key, entries in ordered[:max(0, max_groups)]:
        families = sorted({entry["family"] for entry in entries})
        row: dict[str, Any] = {
            "hash": key[:12],
            "count": len(entries),
            "family_count": len(families),
            "families": families[:10],
        }
        if pair:
            row["cases"] = [
                {
                    "family": entry["family"],
                    "case": entry["case"],
                    "mai_path": entry["mai_path"],
                    "meg_path": entry["meg_path"],
                }
                for entry in entries[:10]
            ]
        else:
            row["paths"] = [entry["path"] for entry in entries[:10]]
        rows.append(row)
    return rows


def build_duplicate_audit(family: str | None = None, max_groups: int = 12) -> dict[str, Any]:
    """Build an MCP-oriented duplicate audit for public sample decks."""
    all_decks = load_sample_decks()
    family_filter = family.lower() if family else ""
    decks = {
        path: deck
        for path, deck in all_decks.items()
        if not family_filter or family_filter in deck.family.lower()
    }
    facts = _sample_duplicate_facts(decks)
    total_cases = sum(1 for deck in decks.values() if deck.ext == "mai")
    total_meg = sum(1 for deck in decks.values() if deck.ext == "meg")
    group_limit = max(0, min(max_groups, 50))
    pair_duplicate_groups = facts["pair_duplicate_groups"]
    mai_reuse_groups = facts["mai_reuse_groups"]
    meg_reuse_groups = facts["meg_reuse_groups"]
    cross_family_meg_reuse_groups = facts["cross_family_meg_reuse_groups"]
    gates = [
        _public_gate(
            "paired_mai_meg_for_duplicate_audit",
            not facts["missing_meg"] and not facts["missing_mai"] and total_cases == total_meg,
            (
                f"{total_cases} .mai files, {total_meg} .meg files, "
                f"{len(facts['missing_meg'])} missing .meg, "
                f"{len(facts['missing_mai'])} missing .mai"
            ),
        ),
        _public_gate(
            "exact_sample_pairs_unique",
            not pair_duplicate_groups,
            (
                f"{len(pair_duplicate_groups)} duplicate .mai+.meg groups, "
                f"{facts['pair_delete_candidates']} safe-delete candidates"
            ),
        ),
        _public_gate(
            "single_file_reuse_classified",
            True,
            (
                f"{len(mai_reuse_groups)} .mai reuse groups and "
                f"{len(meg_reuse_groups)} .meg reuse groups are reported as "
                "MCP collapse/display candidates, not automatic deletion candidates"
            ),
        ),
    ]
    return {
        "total_cases": total_cases,
        "total_input_files": len(decks),
        "family_filter": family or "",
        "delete_recommendation": (
            "delete_exact_pair_duplicates"
            if pair_duplicate_groups
            else "no_public_deck_deletion_recommended"
        ),
        "mcp_display_recommendation": (
            "Keep single-file reuse as design-space coverage, but collapse or "
            "summarize those groups in MCP views when the user wants a concise tour."
        ),
        "audit_gate_status": (
            "PASS" if all(gate["status"] == "PASS" for gate in gates) else "FAIL"
        ),
        "gates": gates,
        "exact_pair_duplicate_groups": len(pair_duplicate_groups),
        "exact_pair_duplicate_cases": facts["pair_duplicate_cases"],
        "exact_pair_delete_candidates": facts["pair_delete_candidates"],
        "mai_reuse_groups": len(mai_reuse_groups),
        "mai_reuse_files": facts["mai_reuse_files"],
        "meg_reuse_groups": len(meg_reuse_groups),
        "meg_reuse_files": facts["meg_reuse_files"],
        "cross_family_meg_reuse_groups": len(cross_family_meg_reuse_groups),
        "cross_family_meg_reuse_files": facts["cross_family_meg_reuse_files"],
        "exact_pair_duplicates": _duplicate_group_rows(
            pair_duplicate_groups, group_limit, pair=True
        ),
        "mai_reuse_examples": _duplicate_group_rows(mai_reuse_groups, group_limit),
        "meg_reuse_examples": _duplicate_group_rows(meg_reuse_groups, group_limit),
        "cross_family_meg_reuse_examples": _duplicate_group_rows(
            cross_family_meg_reuse_groups, group_limit
        ),
        "public_use_notes": [
            "Exact `.mai` + `.meg` pair duplicates are the only automatic deletion candidates.",
            "Identical `.mai` with different `.meg` means the same analysis-control pattern is reused over different geometry.",
            "Identical `.meg` with different `.mai` means the same geometry is reused for different currents, frequency, material, output, or validation intent.",
            "For MCP clients, representative routing and playbooks should prefer one representative from each reuse group before showing the whole sweep.",
        ],
    }


def build_public_quality_gates() -> list[dict[str, str]]:
    """Return publication-readiness gates for the bundled public sample corpus."""
    manifest = load_validated_manifest()
    batches = load_publication_batches()
    decks = load_sample_decks()
    all_public_files = _walk_public_files(_sample_root())
    mai_paths = {path for path, deck in decks.items() if deck.ext == "mai"}
    meg_paths = {path for path, deck in decks.items() if deck.ext == "meg"}
    mai_stems = {path.rsplit(".", 1)[0] for path in mai_paths}
    meg_stems = {path.rsplit(".", 1)[0] for path in meg_paths}
    paired_stems = mai_stems & meg_stems
    missing_meg = sorted(mai_stems - meg_stems)
    missing_mai = sorted(meg_stems - mai_stems)

    gates = [
        _public_gate(
            "paired_mai_meg",
            not missing_meg and not missing_mai and len(mai_paths) == len(meg_paths),
            (
                f"{len(paired_stems)} paired cases, {len(mai_paths)} .mai files, "
                f"{len(meg_paths)} .meg files"
            ),
        )
    ]
    duplicate_facts = _sample_duplicate_facts(decks)
    gates.append(
        _public_gate(
            "exact_sample_pairs_unique",
            not duplicate_facts["pair_duplicate_groups"],
            (
                f"{len(duplicate_facts['pair_duplicate_groups'])} duplicate .mai+.meg groups, "
                f"{duplicate_facts['pair_delete_candidates']} safe-delete candidates"
            ),
        )
    )

    manifest_families = manifest.get("families", {})
    deck_case_counts: dict[str, int] = {}
    deck_input_counts: dict[str, int] = {}
    for deck in decks.values():
        deck_input_counts[deck.family] = deck_input_counts.get(deck.family, 0) + 1
        if deck.ext == "mai":
            deck_case_counts[deck.family] = deck_case_counts.get(deck.family, 0) + 1

    manifest_family_names = set(manifest_families)
    deck_family_names = set(deck_case_counts)
    family_count_mismatches = []
    for family, entry in manifest_families.items():
        if deck_case_counts.get(family, 0) != int(entry.get("cases", 0)):
            family_count_mismatches.append(family)
        if deck_input_counts.get(family, 0) != int(entry.get("input_files", 0)):
            family_count_mismatches.append(family)
    family_ok = (
        manifest_family_names == deck_family_names
        and not family_count_mismatches
        and int(manifest.get("total_cases", 0)) == len(mai_paths)
        and int(manifest.get("total_input_files", 0)) == len(decks)
    )
    gates.append(
        _public_gate(
            "manifest_matches_files",
            family_ok,
            (
                f"{len(manifest_family_names)} manifest families, "
                f"{len(deck_family_names)} deck families, {len(decks)} input files"
            ),
        )
    )
    digest = hashlib.sha256()
    input_nodes = [
        (path, node)
        for path, node in all_public_files
        if path.lower().endswith((".mai", ".meg"))
    ]
    for path, node in sorted(input_nodes, key=lambda item: item[0]):
        digest.update(path.encode("utf-8"))
        digest.update(b"\0")
        digest.update(node.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
        digest.update(b"\0")
    current_digest = "sha256:" + digest.hexdigest()
    gates.append(
        _public_gate(
            "manifest_content_digest_matches",
            manifest.get("content_digest_algorithm")
            == "sha256-path-and-lf-normalized-bytes-v1"
            and manifest.get("content_sha256") == current_digest,
            f"{len(input_nodes)} input files bound by {current_digest}",
        )
    )

    batched_case_paths: list[str] = []
    for batch in batches.get("batches", []):
        batched_case_paths.extend(str(path) for path in batch.get("case_paths", []))
    batched_case_set = set(batched_case_paths)
    publication_ok = (
        int(batches.get("total_cases", 0)) == len(mai_paths)
        and int(batches.get("full_100_case_batches", 0)) * int(batches.get("checkpoint_size", 0))
        + int(batches.get("remainder_cases", 0))
        == len(mai_paths)
        and int(batches.get("checkpoint_size", 0)) == 100
        and 0 <= int(batches.get("remainder_cases", 0)) < 100
        and int(batches.get("full_100_case_batches", 0)) == len(mai_paths) // 100
        and int(batches.get("remainder_cases", 0)) == len(mai_paths) % 100
        and len(batched_case_paths) == len(mai_paths)
        and batched_case_set == mai_paths
    )
    gates.append(
        _public_gate(
            "publication_batches_cover_cases",
            publication_ok,
            (
                f"{int(batches.get('total_batches', 0))} batches, "
                f"{len(batched_case_set)} unique case paths"
            ),
        )
    )

    forbidden_text_hits = []
    for deck in decks.values():
        haystack = f"{deck.path}\n{deck.text}"
        if any(marker in haystack for marker in PUBLIC_FORBIDDEN_TEXT_MARKERS):
            forbidden_text_hits.append(deck.path)
    gates.append(
        _public_gate(
            "public_boundary_text",
            not forbidden_text_hits,
            f"{len(forbidden_text_hits)} decks contain private-path or private-log markers",
        )
    )

    solver_output_files = []
    for path, node in all_public_files:
        lower_path = path.lower()
        if lower_path.endswith(PUBLIC_FORBIDDEN_OUTPUT_SUFFIXES):
            solver_output_files.append(path)
    gates.append(
        _public_gate(
            "no_solver_output_files",
            not solver_output_files,
            (
                f"{len(solver_output_files)} solver-output files"
            ),
        )
    )

    old_motor_files = [path for path, _node in all_public_files if path.startswith("motor/")]
    application_hierarchy_ok = all(deck.path.startswith("application/") for deck in decks.values())
    gates.append(
        _public_gate(
            "application_hierarchy",
            application_hierarchy_ok and not old_motor_files,
            (
                f"{len(old_motor_files)} top-level motor files, "
                f"{sum(1 for deck in decks.values() if deck.path.startswith('application/motor/'))} "
                "motor input files under application/motor"
            ),
        )
    )

    known_levels = set(QUALITY_LABELS)
    unknown_level_families = [
        family
        for family, entry in manifest_families.items()
        if entry.get("validation_level") not in known_levels
    ]
    gates.append(
        _public_gate(
            "quality_labels_cover_manifest",
            not unknown_level_families,
            (
                f"{len(manifest_family_names) - len(unknown_level_families)} "
                f"of {len(manifest_family_names)} families have public quality labels"
            ),
        )
    )

    flum_case_count = sum(
        1
        for deck in decks.values()
        if deck.ext == "mai" and "FLUM" in deck.text.upper()
    )
    gates.append(
        _public_gate(
            "observable_flum_coverage",
            flum_case_count > 0,
            f"{flum_case_count} .mai decks include FLUM-observable requests",
        )
    )

    representative_missing = [
        f"{entry['family']}/{entry['case']}/{entry['case']}.mai"
        for entry in REPRESENTATIVE_CASES
        if f"{entry['family']}/{entry['case']}/{entry['case']}.mai" not in decks
    ]
    gates.append(
        _public_gate(
            "representatives_resolve",
            not representative_missing,
            (
                f"{len(REPRESENTATIVE_CASES) - len(representative_missing)} "
                f"of {len(REPRESENTATIVE_CASES)} representative paths resolve"
            ),
        )
    )
    gates.extend(
        _build_physical_quantity_gates(
            build_physical_quantity_summary(include_gates=False)
        )
    )
    gates.extend(
        _build_cross_validation_gates(
            build_cross_validation_summary(include_gates=False)
        )
    )
    gates.extend(
        _build_validation_matrix_gates(
            build_validation_matrix(include_gates=False)
        )
    )
    gates.extend(
        _build_observable_contract_gates(
            build_observable_contract_summary(include_gates=False)
        )
    )

    return gates


def _physical_quantity_keys_for_case(case: dict[str, Any]) -> tuple[str, ...]:
    family = str(case["family"])
    meta = _family_meta(family)
    context = " ".join(
        [
            family,
            meta["title"],
            " ".join(meta["tags"]),
            meta["hint"],
            str(case["mai_text"]),
            str(case["meg_text"]),
        ]
    )
    lower = context.lower()
    upper = context.upper()
    keys: set[str] = set()

    if "FLUM" in upper:
        keys.add("flux_linkage")
    if family.startswith("application/motor/"):
        keys.add("motor_flux_linkage")
    if "OHM2" in upper or "MAB8T" in upper:
        keys.add("eddy_current_response")
    if (
        "numeric_ac_loss" in family
        or "ac-loss" in lower
        or "eddy-current" in lower
        or ("OHM2" in upper and ("FREQ" in upper or "MOMC" in upper))
    ):
        keys.add("ac_loss")
    if (
        "numeric_inductance_energy" in family
        or "inductance" in lower
        or "co-energy" in lower
        or "coenergy" in lower
    ):
        keys.add("inductance_coenergy")
    if (
        "numeric_force_torque" in family
        or "force" in lower
        or "torque" in lower
        or "static_torque" in family
    ):
        keys.add("force_torque_gradient")
    if (
        "numeric_magnetic_circuit" in family
        or "magnetic-circuit" in lower
        or "reluctance" in lower
        or ("MMB8T" in upper and "HBCU" in upper)
    ):
        keys.add("magnetic_circuit_flux")
    if (
        "numeric_permanent_magnet" in family
        or "permanent-magnet" in lower
        or "surface-pm" in lower
        or "HBRM" in upper
        or "MWL8T" in upper
    ):
        keys.add("permanent_magnet_flux")
    if "transformer" in lower:
        keys.add("transformer_coupling")
    if "wpt" in lower or "wireless-power" in lower:
        keys.add("wpt_mutual_coupling")
    if "mri" in lower or "gradient-coil" in lower:
        keys.add("mri_gradient_shielding")
    if any(
        term in lower
        for term in (
            "actuator",
            "plunger",
            "solenoid",
            "relay",
            "voice-coil",
            "clutch",
        )
    ):
        keys.add("actuator_force_proxy")
    if "accelerator" in lower or "corrector" in lower or "quadrupole" in lower:
        keys.add("accelerator_field_quality")

    return tuple(key for key in PHYSICAL_QUANTITY_ORDER if key in keys)


def _matches_physical_quantity_filter(key: str, query: str) -> bool:
    if not query:
        return True
    definition = PHYSICAL_QUANTITY_DEFINITIONS[key]
    haystack = " ".join(
        [
            key,
            definition["display"],
            definition["observable"],
            definition["validation_focus"],
        ]
    ).lower()
    return query.lower() in haystack


def _build_physical_quantity_gates(summary: dict[str, Any]) -> list[dict[str, str]]:
    counts = summary["quantity_counts"]
    no_quantity_families = [
        row["family"] for row in summary["families"] if not row["quantity_keys"]
    ]
    missing_gold = [
        key
        for key in GOLD_PHYSICS_ANCHORS
        if counts.get(key, {}).get("gold_cases", 0) <= 0
    ]
    gates = [
        _public_gate(
            "physical_quantity_case_coverage",
            summary["cases_with_quantities"] == summary["total_cases"],
            (
                f"{summary['cases_with_quantities']} of {summary['total_cases']} "
                "cases map to at least one physical quantity"
            ),
        ),
        _public_gate(
            "physical_quantity_family_coverage",
            not no_quantity_families,
            (
                f"{summary['total_families'] - len(no_quantity_families)} "
                f"of {summary['total_families']} families map to physical quantities"
            ),
        ),
        _public_gate(
            "gold_physics_anchor_coverage",
            not missing_gold,
            (
                "gold invariant anchors cover "
                + ", ".join(GOLD_PHYSICS_ANCHORS)
                if not missing_gold
                else "missing gold anchors for " + ", ".join(missing_gold)
            ),
        ),
        _public_gate(
            "flux_linkage_observable_all_cases",
            counts.get("flux_linkage", {}).get("cases", 0) == summary["total_cases"],
            (
                f"{counts.get('flux_linkage', {}).get('cases', 0)} "
                f"of {summary['total_cases']} cases include FLUM observables"
            ),
        ),
        _public_gate(
            "motor_physical_quantity_coverage",
            counts.get("motor_flux_linkage", {}).get("cases", 0)
            == summary["motor_case_count"],
            (
                f"{counts.get('motor_flux_linkage', {}).get('cases', 0)} "
                f"of {summary['motor_case_count']} motor cases map to motor flux linkage"
            ),
        ),
        _public_gate(
            "conductive_physics_coverage",
            counts.get("eddy_current_response", {}).get("cases", 0)
            >= summary["ohm2_case_count"],
            (
                f"{counts.get('eddy_current_response', {}).get('cases', 0)} "
                f"conductive-response cases for {summary['ohm2_case_count']} OHM2 cases"
            ),
        ),
    ]
    return gates


def build_physical_quantity_summary(
    quantity: str | None = None,
    family: str | None = None,
    include_gates: bool = True,
) -> dict[str, Any]:
    """Build public physical-quantity coverage for the sample deck corpus."""
    quantity_filter = (quantity or "").strip().lower()
    family_filter = (family or "").strip().lower()
    manifest = load_validated_manifest()
    active_quantity_keys = [
        key
        for key in PHYSICAL_QUANTITY_ORDER
        if _matches_physical_quantity_filter(key, quantity_filter)
    ]
    quantity_counts = {
        key: {
            "display": PHYSICAL_QUANTITY_DEFINITIONS[key]["display"],
            "observable": PHYSICAL_QUANTITY_DEFINITIONS[key]["observable"],
            "validation_focus": PHYSICAL_QUANTITY_DEFINITIONS[key]["validation_focus"],
            "families": set(),
            "cases": 0,
            "gold_cases": 0,
            "silver_cases": 0,
            "representative_paths": [],
        }
        for key in active_quantity_keys
    }
    family_rows: dict[str, dict[str, Any]] = {}
    cases_with_quantities = 0
    selected_case_count = 0
    total_case_count = 0
    motor_case_count = 0
    ohm2_case_count = 0

    for case in _sample_cases():
        total_case_count += 1
        if case["family"].startswith("application/motor/"):
            motor_case_count += 1
        combined_upper = f"{case['mai_text']}\n{case['meg_text']}".upper()
        if "OHM2" in combined_upper:
            ohm2_case_count += 1

        all_keys = _physical_quantity_keys_for_case(case)
        if all_keys:
            cases_with_quantities += 1
        if family_filter and family_filter not in str(case["family"]).lower():
            continue
        keys = [key for key in all_keys if key in active_quantity_keys]
        if quantity_filter and not keys:
            continue
        if not quantity_filter:
            keys = list(all_keys)
        if not keys:
            continue
        selected_case_count += 1

        validation = manifest.get("families", {}).get(case["family"], {})
        quality = quality_label_for_family(case["family"])
        row = family_rows.setdefault(
            case["family"],
            {
                "family": case["family"],
                "title": _family_meta(case["family"])["title"],
                "cases": 0,
                "quantity_cases": {},
                "quantity_keys": set(),
                "validation_level": validation.get("validation_level", ""),
                "quality_label": quality["label"],
                "quality_display": quality["display"],
                "representative_paths": representative_paths_for_family(case["family"], limit=2),
            },
        )
        row["cases"] += 1
        for key in keys:
            row["quantity_keys"].add(key)
            row["quantity_cases"][key] = row["quantity_cases"].get(key, 0) + 1
            qrow = quantity_counts[key]
            qrow["families"].add(case["family"])
            qrow["cases"] += 1
            if quality["label"] == "gold_numeric_invariant":
                qrow["gold_cases"] += 1
            elif quality["label"] == "silver_proxy_energy":
                qrow["silver_cases"] += 1
            if len(qrow["representative_paths"]) < 3:
                reps = representative_paths_for_family(case["family"], limit=1)
                for path in reps:
                    if path not in qrow["representative_paths"]:
                        qrow["representative_paths"].append(path)

    serial_quantity_counts = {}
    for key, row in quantity_counts.items():
        serial_quantity_counts[key] = {
            "display": row["display"],
            "observable": row["observable"],
            "validation_focus": row["validation_focus"],
            "families": len(row["families"]),
            "cases": row["cases"],
            "gold_cases": row["gold_cases"],
            "silver_cases": row["silver_cases"],
            "representative_paths": list(row["representative_paths"]),
        }
    serial_family_rows = []
    for row in sorted(family_rows.values(), key=lambda item: item["family"]):
        quantity_keys = [key for key in PHYSICAL_QUANTITY_ORDER if key in row["quantity_keys"]]
        serial_family_rows.append(
            {
                "family": row["family"],
                "title": row["title"],
                "cases": row["cases"],
                "quantity_keys": quantity_keys,
                "quantity_cases": {
                    key: row["quantity_cases"].get(key, 0)
                    for key in quantity_keys
                },
                "validation_level": row["validation_level"],
                "quality_label": row["quality_label"],
                "quality_display": row["quality_display"],
                "representative_paths": row["representative_paths"],
            }
        )

    summary = {
        "schema_version": manifest.get("schema_version"),
        "total_cases": total_case_count,
        "total_families": len(manifest.get("families", {})),
        "selected_cases": selected_case_count,
        "selected_family_count": len(serial_family_rows),
        "cases_with_quantities": cases_with_quantities,
        "motor_case_count": motor_case_count,
        "ohm2_case_count": ohm2_case_count,
        "quantity_filter": quantity or "",
        "family_filter": family or "",
        "quantity_counts": serial_quantity_counts,
        "families": serial_family_rows,
        "limitations": [
            "Physical quantity coverage is inferred from public input decks and validation metadata.",
            "It does not expose private solver outputs or absolute commercial benchmark numbers.",
            "Gold labels indicate public numeric-invariant checks; silver labels indicate runnable proxy-energy gates.",
        ],
    }
    if include_gates and not quantity_filter and not family_filter:
        physical_gates = _build_physical_quantity_gates(summary)
        summary["physical_gate_status"] = (
            "PASS" if all(gate["status"] == "PASS" for gate in physical_gates) else "FAIL"
        )
        summary["physical_gates"] = physical_gates
    else:
        summary["physical_gate_status"] = ""
        summary["physical_gates"] = []
    return summary


def _cross_validation_methods_for_checks(checks: list[str]) -> list[dict[str, str]]:
    methods = []
    for check in checks:
        method = CROSS_VALIDATION_METHODS.get(check)
        if method:
            methods.append({"check": check, **method})
    return methods


def _has_independent_cross_validation(checks: list[str]) -> bool:
    return any(check.startswith("ngsolve_") for check in checks)


def _build_cross_validation_gates(summary: dict[str, Any]) -> list[dict[str, str]]:
    method_counts = summary["method_counts"]
    gaps = summary["gaps"]
    return [
        _public_gate(
            "all_families_have_independent_cross_validation",
            gaps["families_without_independent_cross_validation"] == 0,
            (
                f"{summary['families_with_independent_cross_validation']} "
                f"of {summary['total_families']} families include an independent NGSolve check"
            ),
        ),
        _public_gate(
            "all_cases_have_independent_cross_validation",
            gaps["cases_without_independent_cross_validation"] == 0,
            (
                f"{summary['cases_with_independent_cross_validation']} "
                f"of {summary['total_cases']} cases include an independent NGSolve check"
            ),
        ),
        _public_gate(
            "gold_families_have_dual_invariant_validation",
            gaps["gold_families_without_dual_invariants"] == 0,
            (
                f"{method_counts.get('ngsolve_numeric_invariants_passed', {}).get('cases', 0)} "
                "gold cases have NGSolve numeric invariants"
            ),
        ),
        _public_gate(
            "silver_families_have_proxy_energy_cross_validation",
            gaps["silver_families_without_proxy_energy"] == 0,
            (
                f"{method_counts.get('ngsolve_proxy_energy_positive', {}).get('cases', 0)} "
                "silver cases have NGSolve proxy-energy checks"
            ),
        ),
        _public_gate(
            "cross_validation_tied_to_physical_quantities",
            gaps["families_without_physical_quantity"] == 0,
            (
                f"{summary['total_families'] - gaps['families_without_physical_quantity']} "
                f"of {summary['total_families']} cross-validated families map to physical quantities"
            ),
        ),
    ]


def build_cross_validation_summary(
    family: str | None = None,
    level: str | None = None,
    include_gates: bool = True,
) -> dict[str, Any]:
    """Build public cross-validation coverage and gap metadata."""
    manifest = load_validated_manifest()
    family_filter = (family or "").strip().lower()
    level_filter = (level or "").strip()
    physical = build_physical_quantity_summary(include_gates=False)
    family_to_quantities = {
        row["family"]: row["quantity_keys"]
        for row in physical["families"]
    }

    method_counts: dict[str, dict[str, int]] = {
        check: {"families": 0, "cases": 0}
        for check in CROSS_VALIDATION_METHODS
    }
    rows = []
    gap_rows = []
    upgrade_candidates = []
    cases_with_independent = 0
    families_with_independent = 0
    total_cases = int(manifest.get("total_cases", 0))

    for fam, entry in sorted(manifest.get("families", {}).items()):
        if family_filter and family_filter not in fam.lower():
            continue
        if level_filter and entry.get("validation_level") != level_filter:
            continue
        checks = list(entry.get("checks", []))
        methods = _cross_validation_methods_for_checks(checks)
        independent = _has_independent_cross_validation(checks)
        cases = int(entry.get("cases", 0))
        quality = quality_label_for_family(fam)
        quantity_keys = list(family_to_quantities.get(fam, []))

        if independent:
            families_with_independent += 1
            cases_with_independent += cases
        for method in methods:
            bucket = method_counts[method["check"]]
            bucket["families"] += 1
            bucket["cases"] += cases

        has_dual_gold = (
            entry.get("validation_level") == "ngsolve_numeric_invariant"
            and "analytic_flux_invariants_passed" in checks
            and "ngsolve_numeric_invariants_passed" in checks
        )
        has_silver_proxy = (
            entry.get("validation_level") == "ngsolve_proxy_energy"
            and "ngsolve_proxy_energy_positive" in checks
        )
        if not independent or not quantity_keys:
            gap_rows.append(
                {
                    "family": fam,
                    "cases": cases,
                    "validation_level": entry.get("validation_level", ""),
                    "missing": [
                        name
                        for name, condition in (
                            ("independent_ngsolve_cross_validation", independent),
                            ("physical_quantity_mapping", bool(quantity_keys)),
                        )
                        if not condition
                    ],
                }
            )
        if quality["label"] in {"silver_proxy_energy", "silver_observable_contract"}:
            upgrade_candidates.append(
                {
                    "family": fam,
                    "cases": cases,
                    "quantity_keys": quantity_keys,
                    "current_cross_validation": "ngsolve_proxy_energy_positive",
                    "quality_label": quality["label"],
                    "possible_upgrade": (
                        "Add a family-specific public numeric invariant only when "
                        "the physical law is simple enough to verify without "
                        "publishing solver outputs."
                    ),
                }
            )

        rows.append(
            {
                "family": fam,
                "title": _family_meta(fam)["title"],
                "cases": cases,
                "validation_level": entry.get("validation_level", ""),
                "quality_label": quality["label"],
                "checks": checks,
                "cross_validation_methods": methods,
                "has_independent_cross_validation": independent,
                "has_gold_dual_invariants": has_dual_gold,
                "has_silver_proxy_energy": has_silver_proxy,
                "quantity_keys": quantity_keys,
                "validation_scope": entry.get("validation_scope", ""),
                "representative_paths": representative_paths_for_family(fam, limit=2),
            }
        )

    all_manifest_families = manifest.get("families", {})
    global_missing_independent = [
        fam
        for fam, entry in all_manifest_families.items()
        if not _has_independent_cross_validation(list(entry.get("checks", [])))
    ]
    global_missing_physics = [
        fam
        for fam in all_manifest_families
        if not family_to_quantities.get(fam)
    ]
    global_gold_without_dual = [
        fam
        for fam, entry in all_manifest_families.items()
        if entry.get("validation_level") == "ngsolve_numeric_invariant"
        and not (
            "analytic_flux_invariants_passed" in entry.get("checks", [])
            and "ngsolve_numeric_invariants_passed" in entry.get("checks", [])
        )
    ]
    global_silver_without_proxy = [
        fam
        for fam, entry in all_manifest_families.items()
        if entry.get("validation_level") == "ngsolve_proxy_energy"
        and "ngsolve_proxy_energy_positive" not in entry.get("checks", [])
    ]
    gaps = {
        "families_without_independent_cross_validation": len(global_missing_independent),
        "cases_without_independent_cross_validation": sum(
            int(all_manifest_families[fam].get("cases", 0))
            for fam in global_missing_independent
        ),
        "families_without_physical_quantity": len(global_missing_physics),
        "gold_families_without_dual_invariants": len(global_gold_without_dual),
        "silver_families_without_proxy_energy": len(global_silver_without_proxy),
        "gap_families": sorted(set(global_missing_independent + global_missing_physics)),
    }
    summary = {
        "schema_version": manifest.get("schema_version"),
        "total_cases": total_cases,
        "total_families": len(all_manifest_families),
        "selected_cases": sum(row["cases"] for row in rows),
        "selected_family_count": len(rows),
        "cases_with_independent_cross_validation": cases_with_independent,
        "families_with_independent_cross_validation": families_with_independent,
        "method_counts": method_counts,
        "families": rows,
        "gaps": gaps,
        "upgrade_candidates": upgrade_candidates,
        "family_filter": family or "",
        "level_filter": level or "",
        "limitations": [
            "This public audit records validation contracts and categories, not solver outputs.",
            "No family is treated as publication-ready unless it has an independent NGSolve cross-check.",
            "Silver proxy-energy families are cross-validated but are not full absolute field, force, torque, or loss agreement claims.",
            "Gold numeric-invariant families add public FLUM-derived invariants and independent NGSolve proxy invariants.",
        ],
    }
    if include_gates and not family_filter and not level_filter:
        gates = _build_cross_validation_gates(summary)
        summary["cross_validation_gate_status"] = (
            "PASS" if all(gate["status"] == "PASS" for gate in gates) else "FAIL"
        )
        summary["cross_validation_gates"] = gates
    else:
        summary["cross_validation_gate_status"] = ""
        summary["cross_validation_gates"] = []
    return summary


def _quantity_matches_filter(key: str, needle: str) -> bool:
    if not needle:
        return True
    definition = PHYSICAL_QUANTITY_DEFINITIONS[key]
    haystack = " ".join(
        [
            key,
            definition["display"],
            definition["observable"],
            definition["validation_focus"],
        ]
    ).lower()
    return needle in haystack


def _append_unique_paths(target: list[str], paths: list[str], limit: int = 3) -> None:
    for path in paths:
        if path not in target:
            target.append(path)
        if len(target) >= limit:
            break


def _build_validation_matrix_gates(summary: dict[str, Any]) -> list[dict[str, str]]:
    family_rows = summary["families"]
    quantity_rows = summary["quantities"]
    gold_anchor_gaps = [
        key
        for key in GOLD_PHYSICS_ANCHORS
        if quantity_rows.get(key, {}).get("gold_cases", 0) <= 0
    ]
    missing_methods = [
        row["family"] for row in family_rows if not row["validation_methods"]
    ]
    missing_representatives = [
        row["family"] for row in family_rows if not row["representative_paths"]
    ]
    missing_next_calls = [
        row["family"] for row in family_rows if not row["recommended_calls"]
    ]
    return [
        _public_gate(
            "validation_matrix_covers_all_families",
            summary["selected_family_count"] == summary["total_families"],
            (
                f"{summary['selected_family_count']} of {summary['total_families']} "
                "families appear in the unfiltered validation matrix"
            ),
        ),
        _public_gate(
            "validation_matrix_covers_gold_physics_anchors",
            not gold_anchor_gaps,
            (
                f"{len(GOLD_PHYSICS_ANCHORS) - len(gold_anchor_gaps)} "
                f"of {len(GOLD_PHYSICS_ANCHORS)} gold physics anchors have gold cases"
            ),
        ),
        _public_gate(
            "validation_matrix_has_cross_validation_methods",
            not missing_methods,
            f"{len(missing_methods)} families lack matrix cross-validation methods",
        ),
        _public_gate(
            "validation_matrix_has_representatives",
            not missing_representatives,
            f"{len(missing_representatives)} families lack representative .mai paths",
        ),
        _public_gate(
            "validation_matrix_has_next_calls",
            not missing_next_calls,
            f"{len(missing_next_calls)} families lack next MCP calls",
        ),
    ]


def build_validation_matrix(
    quantity: str | None = None,
    family: str | None = None,
    label: str | None = None,
    include_gates: bool = True,
) -> dict[str, Any]:
    """Build a prompt-routing matrix across quantities, quality, and validation."""
    manifest = load_validated_manifest()
    quantity_filter = (quantity or "").strip().lower()
    family_filter = (family or "").strip().lower()
    label_filter = (label or "").strip().lower()
    physical = build_physical_quantity_summary(include_gates=False)
    cross_validation = build_cross_validation_summary(include_gates=False)
    cross_by_family = {
        row["family"]: row
        for row in cross_validation["families"]
    }

    quantity_accumulator: dict[str, dict[str, Any]] = {
        key: {
            "display": definition["display"],
            "observable": definition["observable"],
            "validation_focus": definition["validation_focus"],
            "families": set(),
            "cases": 0,
            "gold_cases": 0,
            "silver_cases": 0,
            "validation_methods": set(),
            "quality_enhancements": set(),
            "representative_paths": [],
        }
        for key, definition in PHYSICAL_QUANTITY_DEFINITIONS.items()
    }
    family_rows = []

    for prow in physical["families"]:
        fam = prow["family"]
        if family_filter and family_filter not in fam.lower():
            continue
        validation = get_family_validation(fam)
        quality = quality_label_for_family(fam)
        if (
            label_filter
            and label_filter not in quality["label"].lower()
            and label_filter not in quality["display"].lower()
            and label_filter not in validation.get("validation_level", "").lower()
        ):
            continue
        quantity_keys = [
            key
            for key in prow["quantity_keys"]
            if _quantity_matches_filter(key, quantity_filter)
        ]
        if not quantity_keys:
            continue

        cross_row = cross_by_family.get(fam, {})
        methods = [
            {
                "check": method["check"],
                "display": method["display"],
                "strength": method["strength"],
                "public_observable": method.get("public_observable", ""),
            }
            for method in cross_row.get("cross_validation_methods", [])
        ]
        method_checks = [method["check"] for method in methods]
        quality_enhancements = []
        if family_has_observable_contract(fam):
            quality_enhancements.append(PUBLIC_OBSERVABLE_CONTRACT_CHECK)
        representatives = representative_paths_for_family(fam, limit=3)
        short_family = fam.rsplit("/", 1)[-1]
        recommended_calls = [
            f'elf_sample_decks_route("{prow["title"]}")',
            f'elf_sample_decks_playbook(limit=10, family="{short_family}")',
            f'elf_sample_decks_validation(family="{short_family}")',
            f'elf_sample_decks_cross_validation(family="{short_family}")',
        ]

        for key in quantity_keys:
            qrow = quantity_accumulator[key]
            qcases = int(prow["quantity_cases"].get(key, prow["cases"]))
            qrow["families"].add(fam)
            qrow["cases"] += qcases
            if quality["label"] == "gold_numeric_invariant":
                qrow["gold_cases"] += qcases
            elif quality["label"] == "silver_proxy_energy":
                qrow["silver_cases"] += qcases
            qrow["validation_methods"].update(method_checks)
            qrow["quality_enhancements"].update(
                enhancement["check"] for enhancement in quality_enhancements
            )
            _append_unique_paths(qrow["representative_paths"], representatives, limit=3)

        family_rows.append(
            {
                "family": fam,
                "title": prow["title"],
                "cases": int(prow["cases"]),
                "validation_level": validation.get("validation_level", ""),
                "quality_label": quality["label"],
                "quality_display": quality["display"],
                "recommended_use": quality["recommended_use"],
                "quantity_keys": quantity_keys,
                "evidence_contract": [
                    {
                        "quantity": key,
                        "observable": PHYSICAL_QUANTITY_DEFINITIONS[key]["observable"],
                        "validation_focus": PHYSICAL_QUANTITY_DEFINITIONS[key]["validation_focus"],
                    }
                    for key in quantity_keys
                ],
                "validation_methods": methods,
                "quality_enhancements": quality_enhancements,
                "has_independent_cross_validation": bool(
                    cross_row.get("has_independent_cross_validation", False)
                ),
                "representative_paths": representatives,
                "recommended_calls": recommended_calls,
            }
        )

    serial_quantities = {}
    for key in PHYSICAL_QUANTITY_ORDER:
        row = quantity_accumulator[key]
        if not row["families"]:
            continue
        serial_quantities[key] = {
            "display": row["display"],
            "observable": row["observable"],
            "validation_focus": row["validation_focus"],
            "families": len(row["families"]),
            "cases": row["cases"],
            "gold_cases": row["gold_cases"],
            "silver_cases": row["silver_cases"],
            "validation_methods": sorted(row["validation_methods"]),
            "quality_enhancements": sorted(row["quality_enhancements"]),
            "representative_paths": list(row["representative_paths"]),
        }

    summary = {
        "schema_version": manifest.get("schema_version"),
        "total_cases": int(manifest.get("total_cases", 0)),
        "total_families": len(manifest.get("families", {})),
        "selected_cases": sum(row["cases"] for row in family_rows),
        "selected_family_count": len(family_rows),
        "quantity_filter": quantity or "",
        "family_filter": family or "",
        "label_filter": label or "",
        "quantities": serial_quantities,
        "families": family_rows,
        "notes": list(VALIDATION_MATRIX_NOTES),
    }
    if include_gates and not quantity_filter and not family_filter and not label_filter:
        gates = _build_validation_matrix_gates(summary)
        summary["validation_matrix_gate_status"] = (
            "PASS" if all(gate["status"] == "PASS" for gate in gates) else "FAIL"
        )
        summary["validation_matrix_gates"] = gates
    else:
        summary["validation_matrix_gate_status"] = ""
        summary["validation_matrix_gates"] = []
    return summary


def _build_observable_contract_gates(summary: dict[str, Any]) -> list[dict[str, str]]:
    return [
        _public_gate(
            "observable_contract_target_is_410_cases",
            summary["enhanced_cases"] == 410,
            f"{summary['enhanced_cases']} cases are covered by observable contracts",
        ),
        _public_gate(
            "observable_contract_families_resolve",
            summary["missing_family_count"] == 0,
            f"{summary['missing_family_count']} configured families are absent from the deck corpus",
        ),
        _public_gate(
            "observable_contract_markers_pass",
            summary["failed_case_count"] == 0,
            f"{summary['failed_case_count']} enhanced cases are missing required public markers",
        ),
        _public_gate(
            "observable_contract_independent_cross_validation",
            summary["families_without_independent_cross_validation"] == 0,
            (
                f"{summary['enhanced_family_count'] - summary['families_without_independent_cross_validation']} "
                f"of {summary['enhanced_family_count']} enhanced families retain independent NGSolve checks"
            ),
        ),
    ]


def build_observable_contract_summary(
    family: str | None = None,
    label: str | None = None,
    include_gates: bool = True,
) -> dict[str, Any]:
    """Build the 410-case public observable-contract quality audit."""
    family_filter = (family or "").strip().lower()
    label_filter = (label or "").strip().lower()
    decks = load_sample_decks()
    manifest = load_validated_manifest()
    physical = build_physical_quantity_summary(include_gates=False)
    quantities_by_family = {
        row["family"]: row["quantity_keys"]
        for row in physical["families"]
    }
    rows = []
    missing_families = []
    failed_cases = []
    missing_independent = []
    enhanced_cases = 0

    for fam, required_markers in sorted(ENHANCED_OBSERVABLE_CONTRACT_FAMILIES.items()):
        if family_filter and family_filter not in fam.lower():
            continue
        validation = get_family_validation(fam)
        quality = quality_label_for_family(fam)
        if (
            label_filter
            and label_filter not in quality["label"].lower()
            and label_filter not in quality["display"].lower()
        ):
            continue
        fam_decks = sorted(
            (
                deck
                for deck in decks.values()
                if deck.family == fam and deck.ext == "mai"
            ),
            key=lambda deck: deck.path,
        )
        if not fam_decks:
            missing_families.append(fam)
            continue
        checks = list(validation.get("checks", []))
        has_independent = _has_independent_cross_validation(checks)
        if not has_independent:
            missing_independent.append(fam)

        case_failures = []
        for deck in fam_decks:
            upper = deck.text.upper()
            missing = [marker for marker in required_markers if marker not in upper]
            if missing:
                case_failures.append(
                    {
                        "path": deck.path,
                        "missing_markers": missing,
                    }
                )
        if case_failures:
            failed_cases.extend(case_failures)

        cases = len(fam_decks)
        enhanced_cases += cases
        rows.append(
            {
                "family": fam,
                "title": _family_meta(fam)["title"],
                "cases": cases,
                "quality_label": quality["label"],
                "quality_display": quality["display"],
                "validation_level": validation.get("validation_level", ""),
                "checks": checks,
                "required_markers": list(required_markers),
                "passed_cases": cases - len(case_failures),
                "failed_cases": len(case_failures),
                "has_independent_cross_validation": has_independent,
                "quantity_keys": quantities_by_family.get(fam, []),
                "representative_paths": representative_paths_for_family(fam, limit=2),
                "enhancement_check": PUBLIC_OBSERVABLE_CONTRACT_CHECK,
            }
        )

    summary = {
        "schema_version": manifest.get("schema_version"),
        "configured_family_count": len(ENHANCED_OBSERVABLE_CONTRACT_FAMILIES),
        "enhanced_family_count": len(rows),
        "enhanced_cases": enhanced_cases,
        "missing_family_count": len(missing_families),
        "missing_families": missing_families,
        "failed_case_count": len(failed_cases),
        "failed_cases": failed_cases[:20],
        "families_without_independent_cross_validation": len(missing_independent),
        "families_missing_independent_cross_validation": missing_independent,
        "family_filter": family or "",
        "label_filter": label or "",
        "families": rows,
        "notes": [
            "This 410-case upgrade is a public observable-contract gate, not a hidden solver-output disclosure.",
            "The gate checks that each selected public `.mai` deck exposes the markers needed to evaluate its mapped physical quantity.",
            "The enhanced label remains below gold numeric-invariant status unless public numeric scaling/sign/law invariants are added.",
        ],
    }
    if include_gates and not family_filter and not label_filter:
        gates = _build_observable_contract_gates(summary)
        summary["observable_contract_gate_status"] = (
            "PASS" if all(gate["status"] == "PASS" for gate in gates) else "FAIL"
        )
        summary["observable_contract_gates"] = gates
    else:
        summary["observable_contract_gate_status"] = ""
        summary["observable_contract_gates"] = []
    return summary


def build_quality_summary(family: str | None = None, label: str | None = None) -> dict[str, Any]:
    """Build quality-label counts and selected family rows for MCP clients."""
    manifest = load_validated_manifest()
    quality_gates = build_public_quality_gates()
    family_filter = family.lower() if family else ""
    label_filter = label.lower() if label else ""
    rows = []
    label_counts: dict[str, dict[str, int]] = {}
    for fam, entry in sorted(manifest.get("families", {}).items()):
        q = quality_label_for_family(fam)
        if family_filter and family_filter not in fam.lower():
            continue
        if (
            label_filter
            and label_filter not in q["label"].lower()
            and label_filter not in q["display"].lower()
        ):
            continue
        label_counts.setdefault(q["label"], {"families": 0, "cases": 0, "input_files": 0})
        label_counts[q["label"]]["families"] += 1
        label_counts[q["label"]]["cases"] += int(entry.get("cases", 0))
        label_counts[q["label"]]["input_files"] += int(entry.get("input_files", 0))
        meta = _family_meta(fam)
        rows.append(
            {
                "family": fam,
                "title": meta["title"],
                "cases": int(entry.get("cases", 0)),
                "input_files": int(entry.get("input_files", 0)),
                "validation_level": entry.get("validation_level", ""),
                "quality_label": q["label"],
                "quality_display": q["display"],
                "quality_meaning": q["meaning"],
                "recommended_use": q["recommended_use"],
                "checks": list(entry.get("checks", [])),
                "validation_scope": entry.get("validation_scope", ""),
            }
        )
    return {
        "schema_version": manifest.get("schema_version"),
        "total_cases": int(manifest.get("total_cases", 0)),
        "total_input_files": int(manifest.get("total_input_files", 0)),
        "selected_family_count": len(rows),
        "selected_cases": sum(row["cases"] for row in rows),
        "selected_input_files": sum(row["input_files"] for row in rows),
        "label_counts": label_counts,
        "families": rows,
        "family_filter": family or "",
        "label_filter": label or "",
        "label_definitions": QUALITY_LABEL_DEFINITIONS,
        "quality_gate_status": (
            "PASS" if all(gate["status"] == "PASS" for gate in quality_gates) else "FAIL"
        ),
        "quality_gates": quality_gates,
    }


def build_validation_summary(
    family: str | None = None,
    level: str | None = None,
) -> dict[str, Any]:
    """Build a public validation summary for MCP clients."""
    manifest = load_validated_manifest()
    all_families = manifest.get("families", {})
    family_filter = family.lower() if family else None
    level_filter = level.strip() if level else None

    selected: dict[str, dict[str, Any]] = {}
    for name, entry in sorted(all_families.items()):
        if family_filter and family_filter not in name.lower():
            continue
        if level_filter and entry.get("validation_level") != level_filter:
            continue
        selected[name] = entry

    family_rows = []
    for name, entry in selected.items():
        family_rows.append(
            {
                "family": name,
                "cases": int(entry.get("cases", 0)),
                "input_files": int(entry.get("input_files", 0)),
                "validation": entry.get("validation", ""),
                "validation_level": entry.get("validation_level", ""),
                "validation_scope": entry.get("validation_scope", ""),
                "checks": list(entry.get("checks", [])),
                "validated_on": entry.get("validated_on", ""),
            }
        )

    return {
        "schema_version": manifest.get("schema_version"),
        "total_cases": int(manifest.get("total_cases", 0)),
        "total_input_files": int(manifest.get("total_input_files", 0)),
        "total_families": len(all_families),
        "level_counts": _validation_counts(all_families),
        "selected_cases": sum(row["cases"] for row in family_rows),
        "selected_input_files": sum(row["input_files"] for row in family_rows),
        "selected_family_count": len(family_rows),
        "selected_level_counts": _validation_counts(selected),
        "families": family_rows,
        "publication_batches": build_publication_batch_summary(),
        "family_filter": family or "",
        "level_filter": level or "",
        "limitations": list(VALIDATION_LIMITATIONS),
        "recommended_calls": [
            'elf_sample_decks_validation(level="ngsolve_numeric_invariant")',
            'elf_sample_decks_validation(family="numeric_transformer_coupling")',
            'elf_sample_decks_validation(family="numeric_permanent_magnet")',
            'elf_sample_decks_validation(family="numeric_magnetic_circuit")',
            'elf_sample_decks_validation(family="numeric_ac_loss")',
            'elf_sample_decks_validation(family="numeric_force_torque")',
            'elf_sample_decks_validation(family="numeric_inductance_energy")',
            'elf_sample_decks_validation(family="numeric_flum_law")',
            'elf_sample_decks_validation(family="numeric_validation")',
            'elf_sample_decks_route("transformer coupling turns ratio HBCU FLUM")',
            'elf_sample_decks_route("permanent magnet HBRM polarity FLUM")',
            'elf_sample_decks_route("magnetic circuit air gap HBCU")',
            'elf_sample_decks_route("AC loss frequency square OHM2")',
            'elf_sample_decks_route("force torque co-energy gradient")',
            'elf_sample_decks_route("inductance co-energy FLUM turn scaling")',
            'elf_sample_decks_route("FLUM law current linearity superposition")',
            'elf_sample_decks_route("numeric validation anchor FLUM invariant")',
        ],
    }
