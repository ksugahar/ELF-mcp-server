"""LLM-oriented API manual for the public ELF/MAGIC Python facade."""
from __future__ import annotations

from typing import Any


TOPICS = (
    "quickstart",
    "objects",
    "llm_call_order",
    "deck_lint",
    "meg_generation",
    "local_backend",
    "validation",
    "examples",
    "all",
)


POLICY_LINES = [
    "Product-side Python is reference material, not a required dependency.",
    "The vendor DLL boundary is immutable product territory.",
    "Gates and plans are called only through elf_case_check(\"<case_id>\", {...}); elf_case_list() lists the case IDs. The former per-case tool names are no longer registered.",
    "The public facade may add typed schemas, deck builders, validators, routers, and result contracts.",
    "The public MCP server may execute an installed product DLL through its fixed Python ctypes workflow; it never bundles DLLs or publishes raw product-run outputs.",
]


OBJECTS: list[dict[str, Any]] = [
    {
        "name": "MotorSpec",
        "purpose": "Describe a motor before choosing a deck or run backend.",
        "fields": [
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
        "llm_rule": "Fill this from the user's prompt first; do not start with a raw .mai edit.",
    },
    {
        "name": "DeckBundle",
        "purpose": "Carry selected or generated .mai/.meg input data plus public quality labels.",
        "fields": [
            "case_id",
            "mai_text",
            "meg_text",
            "source_public_deck_paths",
            "validation_label",
            "requested_observables",
        ],
        "llm_rule": "Always pair .mai and .meg before proposing a local run.",
    },
    {
        "name": "RunRequest",
        "purpose": "Contract sent to a user-local backend that can access the installed product.",
        "fields": [
            "goal",
            "run_mode",
            "deck",
            "requested_observables",
            "timeout_seconds",
            "keep_outputs",
            "privacy_policy",
        ],
        "llm_rule": "Set requested_observables explicitly; they drive parsing and validation.",
    },
    {
        "name": "RunResult",
        "purpose": "Normalized result returned by a local/private backend.",
        "fields": [
            "case_id",
            "status",
            "generated_files",
            "parsed_observables",
            "warnings",
            "validation_labels",
        ],
        "llm_rule": "Report status and warnings before interpreting physics.",
    },
    {
        "name": "RunResultParser",
        "purpose": "Normalize local RunResult JSON or key-value text into parsed observables.",
        "fields": [
            "case_id",
            "status",
            "parsed_observables",
            "warnings",
            "validation_labels",
        ],
        "llm_rule": "Never rank or validate raw text directly; normalize it first.",
    },
    {
        "name": "RunResultPathParser",
        "purpose": "Scan user-local result files or directories and normalize observables without returning raw output text.",
        "fields": [
            "source_label",
            "files_scanned",
            "parsed_results",
            "combined_observables",
            "warnings",
        ],
        "llm_rule": "Use for completed local runs; only file basenames and normalized values may leave the parser.",
    },
]


LLM_CALL_ORDER = [
    {
        "step": 1,
        "call": 'elf_python_api_manual("quickstart")',
        "reason": "Load API policy, object names, and the preferred call order.",
    },
    {
        "step": 4,
        "call": 'elf_python_api_schema("<motor_type>")',
        "reason": "Get the MotorSpec template and enum vocabulary.",
    },
    {
        "step": 8,
        "call": 'elf_case_check("meg_generation_plan", {"goal": "<geometry goal>", "dimension": "2d|3d|auto"})',
        "reason": "Choose Cubit, Netgen 2D, or constrained LLM 2D template path.",
    },
    {
        "step": 9,
        "call": 'elf_python_2d_motor_template("<motor_type>")',
        "reason": "Only for simple 2D drafting before deterministic remeshing.",
    },
    {
        "step": 10,
        "call": 'elf_python_deck_lint(mai_path="<public .mai>", requested_observables="flux_linkage,torque")',
        "reason": "Verify SOL/output markers before handing off to a local runner.",
    },
    {
        "step": 28,
        "call": 'elf_python_run_contract("<goal>", motor_type="<motor_type>", source_public_deck_path="<public .mai>")',
        "reason": "Prepare a backend-neutral RunRequest contract.",
    },
    {
        "step": "28a",
        "call": "elf_product_detect()",
        "reason": "Discover the supported installed product DLL without loading it or accepting an arbitrary binary path.",
    },
    {
        "step": "28b",
        "call": 'elf_product_case_check(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel")',
        "reason": "Validate the local .mai/.meg pair, fixed DLL mapping, workflow, and writable work directory before native execution.",
    },
    {
        "step": "28c",
        "call": 'elf_product_run(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel", confirm_product_execution=True)',
        "reason": "Execute the allow-listed product API through the isolated Python ctypes worker after explicit confirmation.",
    },
    {
        "step": 29,
        "call": 'elf_python_motor_observable_contract(motor_type="<motor_type>", study="<study>")',
        "reason": "Tell the parser and LLM which output markers, keys, and validation checks apply.",
    },
    {
        "step": 30,
        "call": 'elf_python_run_result_parse(payload="<local RunResult JSON or key-value text>", requested_observables="torque,loss_proxy")',
        "reason": "Normalize local/private results into public-safe parsed observables.",
    },
    {
        "step": "30a",
        "call": 'elf_python_run_result_parse_path(run_path="<local run directory>", requested_observables="torque,loss_proxy")',
        "reason": "Normalize completed local result files while withholding raw paths and raw output text.",
    },
    {
        "step": 38,
        "call": 'elf_sample_decks_validation_matrix(quantity="motor")',
        "reason": "Attach public validation labels and independent check expectations.",
    },
]


EXAMPLES = [
    {
        "title": "SPM back-EMF sweep",
        "calls": [
            'elf_python_api_schema("spm")',
            'elf_case_check("meg_generation_plan", {"goal": "2D SPM motor cross-section", "dimension": "2d"})',
            'elf_python_deck_lint(mai_path="application/motor/pm_cosine_pickup_72/pm001/pm001.mai", requested_observables="flux_linkage,back_emf_constant")',
            'elf_python_run_contract("SPM motor back EMF sweep", motor_type="spm", source_public_deck_path="application/motor/pm_cosine_pickup_72/pm001/pm001.mai")',
            'elf_product_detect()',
            'elf_product_case_check(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel")',
            'elf_product_run(case_directory="<work-copy>", case_name="<case>", solver="MAGIC", workflow="mome_fiel", confirm_product_execution=True)',
            'elf_python_run_result_parse(payload="torque_nm=0.82\\nloss_w=12.5\\nefficiency=0.91", case_id="cand_a")',
            'elf_python_run_result_parse_path(run_path="<local run directory>", requested_observables="torque,loss_proxy")',
            'elf_python_motor_observable_contract(motor_type="spm", study="back_emf_speed_sweep")',
        ],
    },
    {
        "title": "IPM torque-angle and Ld/Lq",
        "calls": [
            'elf_python_api_schema("ipm")',
            'elf_python_deck_lint(mai_path="application/motor/ipm_interior_pm_10/ipm001/ipm001.mai", requested_observables="flux_linkage,torque,ld_lq")',
            'elf_python_run_contract("IPM torque angle and Ld Lq", motor_type="ipm")',
            'elf_python_motor_observable_contract(motor_type="ipm", study="dq_inductance")',
        ],
    },
    {
        "title": "SynRM reluctance torque and dq axes",
        "calls": [
            'elf_python_motor_observable_contract(motor_type="synrm", study="dq_inductance")',
        ],
    },
    {
        "title": "Induction motor slip and efficiency map",
        "calls": [
            'elf_python_motor_observable_contract(motor_type="induction", study="induction_slip_loss")',
        ],
    },
    {
        "title": "Advanced motor model coverage",
        "calls": [
            'elf_python_2d_motor_template("<advanced_motor_type>")',
        ],
    },
    {
        "title": "3D WPT or shielded application mesh",
        "calls": [
            'elf_case_check("meg_generation_plan", {"goal": "3D WPT shielded coils", "dimension": "3d"})',
            'elf_local_simulation_handoff("WPT shielded coupling")',
            'elf_sample_decks_validation_matrix(quantity="wpt")',
        ],
    },
]


def build_python_api_manual(topic: str = "quickstart") -> dict[str, Any]:
    """Return a structured LLM-oriented manual topic."""
    key = (topic or "quickstart").strip().lower()
    if key not in TOPICS:
        key = "quickstart"
    data: dict[str, Any] = {
        "schema_version": "elf-python-api-manual/v1",
        "topic": key,
        "policy": POLICY_LINES,
    }
    if key in {"quickstart", "objects", "all"}:
        data["objects"] = OBJECTS
    if key in {"quickstart", "llm_call_order", "all"}:
        data["llm_call_order"] = LLM_CALL_ORDER
    if key in {"quickstart", "deck_lint", "all"}:
        data["deck_lint_rules"] = [
            "MAGIC motor decks should contain USE MAGIC, PRE, primary SOL MOME or MOMC, and DMEG.",
            "Flux linkage, back-EMF, and Ld/Lq requests should map to SOL FIXA plus FLUM.",
            "Field probes should map to SOL FIEL.",
            "Force or torque should map to FORC, FORT, FIXB, or a documented FLUM/co-energy route.",
            "AC or eddy-current loss proxies should map to OHM2, FREQ, or SOL MOMC markers.",
        ]
    if key in {"quickstart", "meg_generation", "all"}:
        data["meg_generation_rules"] = [
            "Use IEmesh as the standard ELF route: compile a .mei script with elf_iemesh_compile.",
            "Cubit mesh export is supported via cubit_to_meg for existing first-order Cubit meshes.",
            "Use Netgen 2D for deterministic motor cross-sections and polygonal regions.",
            "Use constrained LLM 2D templates only as drafts before deterministic remeshing.",
            "A .meg path is not publish-quality until geometry lint, .mai/.meg pairing, observable lint, and physics checks pass.",
        ]
    if key in {"quickstart", "local_backend", "all"}:
        data["local_backend_rules"] = [
            "The public server can discover, validate, and execute a supported installed product DLL through its fixed isolated Python ctypes worker.",
            "Call elf_product_detect, then elf_product_case_check on a work copy, then elf_product_run with confirm_product_execution=True.",
            "Arbitrary DLL paths, native symbols, shell commands, and Python code are not accepted by the product runner.",
            "Raw outputs and numeric product-run references remain local/private unless explicitly scrubbed.",
            "The default MCP response reports bounded status and fresh-file metadata; native diagnostics require an explicit local troubleshooting option.",
        ]
    if key in {"quickstart", "validation", "all"}:
        data["validation_rules"] = [
            "Choose the observable before editing deck parameters.",
            "Choose design variables and sweep rows before preparing run contracts.",
            "Run deck lint before local execution.",
            "Use MMM quick checks for first-order sign and scale.",
            "Use AGE or numeric invariant checks for independent validation routing.",
            "Do not claim absolute agreement from a proxy-energy label.",
        ]
    if key in {"quickstart", "examples", "all"}:
        data["examples"] = EXAMPLES
    return data


def format_python_api_manual(manual: dict[str, Any]) -> str:
    """Format the API manual as compact Markdown for LLM clients."""
    lines = [
        "# ELF/MAGIC Python Facade API Manual",
        "",
        f"- schema: `{manual['schema_version']}`",
        f"- topic: `{manual['topic']}`",
        "",
        "## Policy",
    ]
    lines.extend(f"- {item}" for item in manual["policy"])

    if "objects" in manual:
        lines.extend(["", "## Objects"])
        for obj in manual["objects"]:
            lines.append(f"- `{obj['name']}`: {obj['purpose']}")
            lines.append("  fields: " + ", ".join(f"`{field}`" for field in obj["fields"]))
            lines.append(f"  LLM rule: {obj['llm_rule']}")

    if "llm_call_order" in manual:
        lines.extend(["", "## LLM Call Order"])
        for item in manual["llm_call_order"]:
            lines.append(f"{item['step']}. `{item['call']}`")
            lines.append(f"   reason: {item['reason']}")

    for heading, key in (
        ("Deck Lint Rules", "deck_lint_rules"),
        ("MEG Generation Rules", "meg_generation_rules"),
        ("Local Backend Rules", "local_backend_rules"),
        ("Validation Rules", "validation_rules"),
    ):
        if key in manual:
            lines.extend(["", f"## {heading}"])
            lines.extend(f"- {item}" for item in manual[key])

    if "examples" in manual:
        lines.extend(["", "## Examples"])
        for example in manual["examples"]:
            lines.append(f"### {example['title']}")
            lines.extend(f"- `{call}`" for call in example["calls"])

    return "\n".join(lines).rstrip()
