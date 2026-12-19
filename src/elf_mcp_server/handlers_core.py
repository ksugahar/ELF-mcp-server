"""Overview, product execution, catalog, search, read and contract-gate tools."""

from typing import Literal
from .guards import (
    MaxChars,
    LocalDirectoryPath,
    OptionalProductHome,
    PageOffset,
    PageSize,
    ProductCaseName,
    ProductRecordWidth,
    ProductTimeout,
    TopK,
    page,
)
from .learning_quality import build_balanced_learning_profile
from .mcp_contract import build_runtime_contract, get_client_connection_state
from .models import GateResponse, PageResponse, ReadResponse, SearchHit, SearchResponse
from .runtime import mcp
from .product_runner import check_product_case, discover_product, run_product_case
from .phase_flux_contract import phase_flux_run_contract_gate
from .mesh_solver_contract import mesh_solver_pipeline_gate
from .magnet_model_contract import magnet_model_producer_contract_gate
from .force_pair_contract import force_pair_run_contract_gate
from .demagnetization_run_contract import demagnetization_run_contract_gate
from .transient_induced_current_contract import transient_induced_current_contract_gate
from .flux_linkage_contract import flux_linkage_inductance_contract_gate
from .leakage_inductance_contract import leakage_inductance_contract_gate
from .emfm_star_power_contract import emfm_star_power_contract_gate
from .momc_force_triplet_contract import momc_force_triplet_contract_gate
from .complex_field_contract import complex_field_run_contract_gate
from .ipm_two_run_contract import ipm_two_run_ldlq_contract_gate
from .source_off_relaxation_contract import source_off_relaxation_contract_gate
from .material_force_contrast_contract import material_force_contrast_contract_gate
from .force_method_profile_contract import force_method_profile_contract_gate
from .rotating_conductor_contract import rotating_conductor_periodic_contract_gate
from .magnetization_group_contract import magnetization_group_handoff_contract_gate
from .two_winding_frequency_contract import two_winding_frequency_contract_gate
from .conductive_shield_frequency_contract import conductive_shield_frequency_contract_gate
from .project_feature_inventory_contract import project_feature_inventory_contract_gate
from .nonlinear_magnetic_conductor_contract import nonlinear_magnetic_conductor_validation_gate
from .help_access import list_help_files, search_help, get_help_file
from .examples_access import list_examples, search_examples, get_example
from .sample_decks import list_sample_decks, search_sample_decks, get_sample_deck
from .wiki_access import list_wiki_pages, search_wiki, get_wiki_page
from .python_access import list_python_files, search_python, get_python_file


_TOOL_CATALOG = [
    ("elf_product_detect / case_check / run", "Discover and safely execute a user-local product DLL through an isolated Python ctypes worker without bundling binaries or returning raw outputs"),
    ("elf_catalog_page(source, offset, limit)", "Canonical paginated catalog for public summaries and sample decks"),
    ("elf_search(query, source, top_k)", "Canonical typed search response"),
    ("elf_read(identifier, source, max_chars)", "Canonical typed read response"),
    ("elf_contract_gate(gate, summary_json)", "Canonical typed metadata-gate response"),
    ("elf_usage(topic)", "Curated documentation by topic; see elf://guides/topics"),
    ("elf_help_index / search / get", "Compatibility access to original public summaries"),
    ("elf_examples_index / search / get / playbook", "Compatibility access to original public patterns"),
    ("elf_sample_decks_index / search / route / handoff / validation / readiness / "
     "validation_matrix / observable_contracts / cross_validation / duplicates / "
     "quality / physics / representatives / get / playbook",
                                              "Lab-authored ELF-runnable "
                                              "public .mai/.meg input decks "
                                              "(input files only; no solver outputs; "
                                              "machine-readable validation levels)"),
    ("elf_public_promotion", "Public-safe Japanese/English promotion copy "
                              "for the 1360-case corpus"),
    ("elf_python_interface_design(topic)", "Public-safe design contract for "
                                           "a richer Python facade above a "
                                           "user-local ELF/MAGIC product "
                                           "backend; product Python is "
                                           "reference-only, vendor DLL is an "
                                           "immutable boundary"),
    ("elf_python_api_manual(topic)", "LLM-oriented Python facade manual: "
                                    "policy, object vocabulary, call order, "
                                    "deck lint, MEG generation, backend "
                                    "contract, validation, and examples"),
    ("elf_python_api_schema / deck_lint / pm_demag_step_lint / run_contract / 2d_motor_template",
                            "Typed public Python facade: MotorSpec schema, deck lint, "
                            "PM demag step lint, local backend contract and constrained "
                            "2D motor templates"),
    ("elf_python_motor_observable_contract / motor_spec_lint",
                            "ELF observable markers, parser keys and MotorSpec checks for a motor deck"),
    ("elf_python_run_result_parse / run_result_parse_path",
                            "Normalize local RunResult payloads or result files without exposing raw outputs"),
    ("elf_recipe_index / search / get / plan", "Public-safe workflow "
                                                "recipes for choosing ELF "
                                                "elements, PRE/SOL blocks, "
                                                "outputs, checks, and pitfalls"),
    ("elf_case_list / elf_case_check(case_id, inputs)",
                            "Run-contract gates and the .meg route planner "
                            "(case meg_generation_plan: IEmesh is the standard route, "
                            "Cubit and Netgen 2D are alternatives)"),
    ("elf_wiki_index / search / get", "Public link summaries; vendor page text is not bundled"),
    ("elf_python_index / search / get; elf_python_team28",
                                                  "Public facade-contract summaries plus Python-interface seed manifest"),
]

_RELATED_PUBLIC_PACKAGES = [
    ("radia-mcp", "pip install radia-mcp",
     "https://github.com/ksugahar/Radia",
     "Optional public companion for open electromagnetic modeling references"),
]


@mcp.tool()
def elf_overview() -> dict:
    """RECOMMENDED FIRST CALL. Catalog of ELF MCP tools and its prompt.

    Returns:
        dict with `tool_families` (curated grouping), `n_tools`,
        public boundary notes, recommended calls, and public companion package
        hints.
    """
    return {
        "n_tools": len(mcp._tool_manager._tools),
        "n_prompts": 1,
        "n_resources": len(mcp._resource_manager._resources),
        "n_resource_templates": len(mcp._resource_manager._templates),
        "tool_families": [
            {"signature": sig, "description": desc}
            for sig, desc in _TOOL_CATALOG
        ],
        "recommended_calls": [
            {
                "goal": "Inspect the server surface",
                "call": "elf_overview()",
            },
            {
                "goal": "Discover consolidated read-only gates and plans",
                "call": "elf_case_list()",
            },
            {
                "goal": "Detect a user-local product DLL without loading it",
                "call": "elf_product_detect()",
            },
            {
                "goal": "Validate and execute a local product case through Python ctypes",
                "call": "elf_product_case_check(case_directory='<local case directory>', case_name='<case>') then elf_product_run(..., confirm_product_execution=True)",
            },
            {
                "goal": "Search with a bounded semantic result",
                "call": "elf_search(query='electrostatic', source='help', top_k=5)",
            },
            {
                "goal": "Browse a large catalog without flooding context",
                "call": "elf_catalog_page(source='samples', offset=0, limit=50)",
            },
            {
                "goal": "Check whether the public MCP package is ready for tag push",
                "call": "elf_mcp_readiness()",
            },
            {
                "goal": "Audit motor-specific corpus breadth and validation gaps",
                "call": "elf_motor_readiness()",
            },
            {
                "goal": "Find the right ELF/MAGIC command pattern",
                "call": "elf_usage(topic='all') or elf_recipe_search(query)",
            },
            {
                "goal": "Route a user prompt to the right public input-deck family",
                "call": "elf_sample_decks_route('IPM hairpin motor flux linkage')",
            },
            {
                "goal": "Prepare a public-safe handoff to a user-local ELF/MAGIC runner",
                "call": "elf_local_simulation_handoff('SPM motor flux linkage sweep')",
            },
            {
                "goal": "Parse completed local run-result files without exposing raw outputs",
                "call": "elf_python_run_result_parse_path(run_path='<local run directory>')",
            },
            {
                "goal": "Learn from the 1360 public input-deck cases",
                "call": "elf_sample_decks_playbook(limit=20, query='permanent magnet HBRM')",
            },
            {
                "goal": "Start from curated representative decks",
                "call": "elf_sample_decks_representatives(area='motor')",
            },
            {
                "goal": "Inspect quality labels for public sample families",
                "call": "elf_sample_decks_quality(label='gold')",
            },
            {
                "goal": "Inspect physical quantities covered by public samples",
                "call": "elf_sample_decks_physics(quantity='force')",
            },
            {
                "goal": "Map prompt intent to quantity, quality label, validation method, and representative decks",
                "call": "elf_sample_decks_validation_matrix(quantity='transformer')",
            },
            {
                "goal": "Audit the 410-case observable-contract quality upgrade",
                "call": "elf_sample_decks_observable_contracts()",
            },
            {
                "goal": "Audit cross-validation coverage and gaps",
                "call": "elf_sample_decks_cross_validation()",
            },
            {
                "goal": "Audit duplicate/deck-reuse groups before deleting samples",
                "call": "elf_sample_decks_duplicates()",
            },
            {
                "goal": "Draft public-safe promotion copy",
                "call": "elf_public_promotion(audience='ja')",
            },
            {
                "goal": "Check validation levels before claiming a deck is validated",
                "call": "elf_sample_decks_validation()",
            },
            {
                "goal": "Open a specific public .mai/.meg input deck",
                "call": "elf_sample_decks_get(path)",
            },
            {
                "goal": "Inspect the Python-interface team28 seed manifest",
                "call": "elf_python_team28()",
            },
            {
                "goal": "Inspect the public Python facade and immutable DLL-boundary design",
                "call": "elf_python_interface_design(topic='overview')",
            },
            {
                "goal": "Load the LLM-oriented Python API manual and call order",
                "call": "elf_python_api_manual(topic='quickstart')",
            },
            {
                "goal": "Inspect the concrete public Python API schema and MotorSpec template",
                "call": "elf_python_api_schema(motor_type='spm')",
            },
            {
                "goal": "Lint a public .mai deck against requested observables before a local run",
                "call": "elf_python_deck_lint(mai_path='application/motor/pm_cosine_pickup_72/pm001/pm001.mai', requested_observables='flux_linkage,back_emf_constant')",
            },
            {
                "goal": "Check HBRM/HBCN PM demagnetization 3-step deck contract before a local run",
                "call": "elf_python_pm_demag_step_lint(mai_path='application/motor/spm_loop_10/spl001/spl001.mai')",
            },
            {
                "goal": "Choose a .meg generation backend for a 2D/3D motor prompt",
                "call": "elf_case_check('meg_generation_plan', {'goal': '2D SPM motor cross-section', 'dimension': '2d'})",
            },
            {
                "goal": "Draft a constrained 2D motor geometry template before Netgen remeshing",
                "call": "elf_python_2d_motor_template(motor_type='spm', pole_pairs=4, stator_slots=48)",
            },
            {
                "goal": "Map a motor study to ELF markers and RunResult parser keys",
                "call": "elf_python_motor_observable_contract(motor_type='ipm', study='dq_inductance')",
            },
            {
                "goal": "Normalize a local RunResult payload into parsed observables",
                "call": "elf_python_run_result_parse(payload='torque_nm=0.8\\nloss_w=12')",
            },
        ],
        "public_boundary": (
            "Documentation, lab-authored public input decks, and a guarded "
            "Python/ctypes bridge to a user-local product installation. The "
            "package never bundles DLLs or raw solver outputs, exposes comparison "
            "metrics, or publishes private validation provenance."
        ),
        "related_public_packages": [
            {"name": n, "install": inst, "github": gh, "description": d}
            for n, inst, gh, d in _RELATED_PUBLIC_PACKAGES
        ],
        "next_step_hint":
            "Call elf_product_detect() then elf_product_case_check(...) before "
            "elf_product_run(..., confirm_product_execution=True) for a local "
            "product solve; call elf_usage(topic='all') for the 31 curated topic "
            "catalogue, elf_plan_workflow('goal') for a workflow plan, "
            "elf_recipe_search('keyword') for decision cards, "
            "elf_sample_decks_route('goal') for public .mai/.meg decks, "
            "elf_sample_decks_validation() for validation levels and limits, "
            "elf_python_deck_lint() / elf_python_pm_demag_step_lint() before a run, "
            "elf_python_run_result_parse_path() for completed local runs, "
            "elf_case_check('meg_generation_plan') for the MEG route, "
            "or elf_help_search('keyword') / elf_examples_search('keyword').",
    }


@mcp.tool()
def elf_agentic_profile() -> dict:
    """Return ELF/MAGIC MCP agentic runtime, boundary, and verification policy."""
    return {
        "schema": "cae-ai-lab.agentic-mcp-profile.v1",
        "server": "ELF-mcp-server",
        "runtime_pattern": "MCPServer public knowledge server plus guarded isolated Python/ctypes product execution",
        "runtime_contract": build_runtime_contract(
            ["public-documentation", "input-contracts", "scrubbed-artifact-gates", "local-product-ctypes-execution"],
            "detect and check are non-invasive; product_run uses an isolated Python worker and raw RunResult artifacts remain local",
        ),
        "client_connection": get_client_connection_state(mcp),
        "reference_runtime_pattern": {
            "runtime_vs_skills": "Keep the fixed ctypes runtime adapter separate from public guidance and external workflow skills.",
            "environment_probe": "Call elf_product_detect without loading the DLL; call elf_overview and elf_mcp_readiness before release claims.",
            "focused_skills": "Use motor/demag/BEM/public-deck skills only when the source lane is ELF/MAGIC.",
            "result_contract": "Expose public input contracts and scrubbed observable schemas; keep local RunResult files and commercial numbers private.",
        },
        "recommended_first_calls": [
            "elf_overview",
            "elf_product_detect",
            "elf_product_case_check",
            "elf_mcp_readiness",
            "elf_motor_readiness",
            "elf_sample_decks_validation_matrix",
        ],
        "execution_policy": {
            "public_boundary": "public engineering-knowledge MCP",
            "executes_solver": True,
            "execution_backend": "isolated Python worker using ctypes with fixed DLL/function allow-lists",
            "requires_explicit_confirmation": True,
            "ships_solver_outputs": False,
            "private_converter": "separate private converter lane; not bundled or exposed by this public MCP",
            "private_validation_store": "separate private validation store; not bundled or exposed by this public MCP",
            "temp_root": "runner-local temporary directory",
        },
        "source_lane": {
            "public_mcp_server": "ELF/MAGIC public engineering-knowledge MCP package",
            "private_converter": "separate non-public converter lane",
            "private_validation_lane": "separate non-public validation lane",
        },
        "verification": [
            "python -m pytest tests/test_smoke.py -q",
            "python -m elf_mcp_server.policy_lint",
            "elf-mcp-server --selftest",
        ],
        "balanced_learning": build_balanced_learning_profile(
            "ELF-mcp-server", "radia-mcp", "ELF/MAGIC product MCP"
        ),
        "mcp_learning_rule": "A product execution capability is ready only after mocked negative controls, an MCP stdio probe, and a local licensed DLL smoke test pass; raw product results remain local.",
    }


@mcp.tool()
def elf_product_detect(
    product_home: OptionalProductHome = "",
    include_paths: bool = False,
) -> dict:
    """Detect a user-local product installation without launching a solver.

    Args:
        product_home: Optional installation root. When empty, environment
            configuration and the standard Windows installation location are
            checked. An executable path cannot be supplied.
        include_paths: Return local absolute paths when true. The default
            keeps machine-local paths out of the MCP response.
    """
    return discover_product(product_home, include_paths=include_paths)


@mcp.tool()
def elf_product_case_check(
    case_directory: LocalDirectoryPath,
    case_name: ProductCaseName,
    solver: Literal["MAGIC", "ELFIN"] = "MAGIC",
    workflow: Literal["mome", "mome_fiel"] = "mome_fiel",
    product_home: OptionalProductHome = "",
    include_paths: bool = False,
) -> dict:
    """Validate a local product case and planned stages without executing it.

    The case must contain ``<case_name>.mai`` plus ``.meg``. The DLL and
    native functions are selected from fixed allow-lists.
    """
    return check_product_case(
        case_directory,
        case_name,
        solver=solver,
        workflow=workflow,
        product_home=product_home,
        include_paths=include_paths,
    )


@mcp.tool()
def elf_product_run(
    case_directory: LocalDirectoryPath,
    case_name: ProductCaseName,
    solver: Literal["MAGIC", "ELFIN"] = "MAGIC",
    workflow: Literal["mome", "mome_fiel", "torque_sweep"] = "mome_fiel",
    record_width: ProductRecordWidth = 8,
    timeout_seconds: ProductTimeout = 900,
    confirm_product_execution: bool = False,
    include_native_diagnostics: bool = False,
    product_home: OptionalProductHome = "",
    include_paths: bool = False,
    sweep: dict | None = None,
) -> dict:
    """Execute a user-local product DLL through an isolated Python ctypes worker.

    This call writes or replaces product result files in ``case_directory``.
    Set ``confirm_product_execution=true`` only after calling
    ``elf_product_case_check``. The MCP response contains bounded process
    metadata, never raw solver-result contents. Native console text is omitted
    unless ``include_native_diagnostics`` is explicitly enabled for local
    troubleshooting.

    ``workflow="torque_sweep"`` solves the case once per rotor angle and returns the torque
    from the closed stress surface. The case must already contain ORI1 for the moving materials,
    a single-step ``SOL MOME`` (TIME 0) and an MCM surface in the air gap. ``sweep`` holds
    ``rotor_mids`` (materials moved with SET_MOV1), ``stress_mids`` (the MCM surface materials),
    ``angles_deg`` (a list, or ``{"start_deg", "stop_deg", "step_deg"}``, at most 2000 points),
    optional ``torque_component`` (x, y or z; default z) and optional ``currents``: a list of
    ``{"mid", "amp", "pole_pairs", "phase_deg", "offset_deg"}`` giving each coil current
    ``amp*cos(pole_pairs*angle - phase_deg - offset_deg)`` (pole_pairs 0 = constant). Torque is
    in the units of the case; the table is also written to ``<case>.torque.csv``.
    """
    return run_product_case(
        case_directory,
        case_name,
        solver=solver,
        workflow=workflow,
        record_width=record_width,
        timeout_seconds=timeout_seconds,
        confirm_product_execution=confirm_product_execution,
        include_native_diagnostics=include_native_diagnostics,
        product_home=product_home,
        include_paths=include_paths,
        sweep=sweep,
    )


def _catalog_rows(source: str) -> list[dict]:
    if source == "samples":
        return list_sample_decks()
    if source == "help":
        return list_help_files()
    if source == "examples":
        return list_examples()
    if source == "wiki":
        return list_wiki_pages()
    if source == "python":
        return list_python_files()
    raise ValueError("source must be one of samples, help, examples, wiki, or python")


@mcp.tool()
def elf_catalog_page(
    source: Literal["samples", "help", "examples", "wiki", "python"] = "samples",
    offset: PageOffset = 0,
    limit: PageSize = 100,
) -> PageResponse:
    """Return a bounded, typed catalog page from one public source."""
    rows, metadata = page(_catalog_rows(source), offset=offset, limit=limit)
    return PageResponse(source=source, items=rows, **metadata)


@mcp.tool()
def elf_search(
    query: str,
    source: Literal["samples", "help", "examples", "wiki", "python"] = "samples",
    top_k: TopK = 10,
) -> SearchResponse:
    """Search one public source and return semantic, typed hits."""
    if not query.strip():
        raise ValueError("query must not be empty")
    if source == "samples":
        rows = search_sample_decks(query, top_k=top_k)
        identifier_key, summary_key = "path", "snippet"
    elif source == "help":
        rows = search_help(query, top_k=top_k)
        identifier_key, summary_key = "path", "snippet"
    elif source == "examples":
        rows = search_examples(query, top_k=top_k)
        identifier_key, summary_key = "path", "snippet"
    elif source == "wiki":
        rows = search_wiki(query, top_k=top_k)
        identifier_key, summary_key = "name", "snippet"
    elif source == "python":
        rows = search_python(query, top_k=top_k)
        identifier_key, summary_key = "path", "snippet"
    else:  # Literal is also enforced by the protocol schema.
        raise ValueError("unsupported source")
    hits = []
    for row in rows:
        identifier = str(row.get(identifier_key, ""))
        hits.append(
            SearchHit(
                identifier=identifier,
                title=str(row.get("title") or identifier),
                summary=str(row.get(summary_key, "")),
                score=max(0, int(row.get("score", 0))),
                metadata={k: v for k, v in row.items() if k not in {identifier_key, "title", summary_key, "score"}},
            )
        )
    return SearchResponse(query=query, source=source, hits=hits, total=len(hits))


@mcp.tool()
def elf_read(
    identifier: str,
    source: Literal["samples", "help", "examples", "wiki", "python"] = "samples",
    max_chars: MaxChars = 30_000,
) -> ReadResponse:
    """Read one public artifact or original summary with typed metadata."""
    if source == "samples":
        row = get_sample_deck(identifier, max_chars=max_chars)
        id_key = "path"
    elif source == "help":
        row = get_help_file(identifier, max_chars=max_chars)
        id_key = "path"
    elif source == "examples":
        row = get_example(identifier, max_chars=max_chars)
        id_key = "path"
    elif source == "wiki":
        row = get_wiki_page(identifier, max_chars=max_chars)
        id_key = "name"
    elif source == "python":
        row = get_python_file(identifier, max_chars=max_chars)
        id_key = "path"
    else:
        raise ValueError("unsupported source")
    if "error" in row:
        raise ValueError(str(row["error"]))
    return ReadResponse(
        identifier=str(row.get(id_key, identifier)),
        title=str(row.get("title") or row.get(id_key, identifier)),
        text=str(row.get("text", "")),
        truncated=bool(row.get("truncated", False)),
        metadata={k: v for k, v in row.items() if k not in {id_key, "title", "text", "truncated"}},
    )


_STRUCTURED_GATES = {
    "phase_flux": phase_flux_run_contract_gate,
    "ipm_two_run_ldlq": ipm_two_run_ldlq_contract_gate,
    "mesh_solver_pipeline": mesh_solver_pipeline_gate,
    "magnet_model": magnet_model_producer_contract_gate,
    "magnetization_group": magnetization_group_handoff_contract_gate,
    "demagnetization_run": demagnetization_run_contract_gate,
    "transient_induced_current": transient_induced_current_contract_gate,
    "source_off_relaxation": source_off_relaxation_contract_gate,
    "flux_linkage_inductance": flux_linkage_inductance_contract_gate,
    "leakage_inductance": leakage_inductance_contract_gate,
    "emfm_star_power": emfm_star_power_contract_gate,
    "complex_field": complex_field_run_contract_gate,
    "force_pair": force_pair_run_contract_gate,
    "material_force_contrast": material_force_contrast_contract_gate,
    "force_method_profile": force_method_profile_contract_gate,
    "momc_force_triplet": momc_force_triplet_contract_gate,
    "rotating_conductor": rotating_conductor_periodic_contract_gate,
    "two_winding_frequency": two_winding_frequency_contract_gate,
    "conductive_shield_frequency": conductive_shield_frequency_contract_gate,
    "project_feature_inventory": project_feature_inventory_contract_gate,
    "nonlinear_magnetic_conductor": nonlinear_magnetic_conductor_validation_gate,
}


@mcp.tool()
def elf_contract_gate(gate: str, summary_json: str) -> GateResponse:
    """Evaluate a named metadata-only contract and return a typed response."""
    evaluator = _STRUCTURED_GATES.get(gate)
    if evaluator is None:
        raise ValueError(f"unknown gate {gate!r}; available: {', '.join(sorted(_STRUCTURED_GATES))}")
    result = evaluator(summary_json)
    raw_status = str(result.get("status", "")).lower()
    status = "PASS" if raw_status in {"ok", "pass", "passed"} else "FAIL"
    warnings = [str(item) for item in result.get("warnings", [])]
    errors = [str(item) for item in result.get("errors", result.get("issues", []))]
    if status == "FAIL" and not errors:
        errors = [f"gate returned status={raw_status or 'unknown'}"]
    return GateResponse(
        gate=gate,
        status=status,
        checks={str(k): bool(v) for k, v in result.get("checks", {}).items()},
        warnings=warnings,
        errors=errors,
        data=result,
    )


# ============================================================
# MCP Tools
# ============================================================
