"""Python facade and motor-design tools."""

import json
import re
from .guards import NonNegativeFloat, PositiveFloat
from .runtime import mcp
from .sample_decks import get_sample_deck
from .python_facade import (
    build_2d_motor_template,
    build_meg_generation_plan,
    build_motor_observable_contract,
    build_motor_spec_template,
    build_run_request_contract,
    parse_run_result_payload,
    parse_run_result_path,
    format_deck_lint,
    format_pm_demag_step_lint,
    format_2d_motor_template,
    format_meg_generation_plan,
    format_motor_observable_contract,
    format_motor_spec_lint,
    format_python_api_schema,
    format_run_request_contract,
    format_run_result_parse,
    format_run_result_path_parse,
    lint_mai_text,
    lint_pm_demag_step_contract,
    python_api_schema,
    validate_motor_spec_dict,
)


def _parse_observables(text: str) -> list[str]:
    """Parse comma/space separated observable names."""
    return [part.strip().lower() for part in re.split(r"[\s,]+", text or "") if part.strip()]


@mcp.tool()
def elf_python_api_schema(motor_type: str = "spm") -> str:
    """
    Return the concrete public Python facade schema and a MotorSpec template.

    The schema is independent of the product-side Python implementation. It
    defines a richer MCP-friendly API vocabulary above a user-local backend:
    MotorSpec, DeckBundle, RunRequest, and RunResult.

    Args:
        motor_type: Optional motor family for the example template, such as
            "spm", "ipm", "induction", "srm", "synrm", or "hysteresis".

    Returns:
        Markdown schema plus a JSON MotorSpec template.
    """
    schema_text = format_python_api_schema(python_api_schema())
    template = build_motor_spec_template(motor_type)
    return (
        schema_text
        + "\n\n## MotorSpec Template\n"
        + "```json\n"
        + json.dumps(template, indent=2)
        + "\n```"
    )


@mcp.tool()
def elf_python_motor_spec_lint(spec_json: str = "", motor_type: str = "spm") -> str:
    """
    Lint a MotorSpec JSON object against the public Python facade schema.

    If `spec_json` is omitted, this lints the built-in template for `motor_type`.
    The lint is solver-free and does not require product Python or product DLLs.

    Args:
        spec_json: JSON object containing a MotorSpec-like dictionary.
        motor_type: Template motor family used when spec_json is omitted.

    Returns:
        Markdown lint report with PASS/FAIL and recommended observables.
    """
    if spec_json.strip():
        try:
            spec = json.loads(spec_json)
        except json.JSONDecodeError as exc:
            return (
                "# ELF Python MotorSpec Lint\n\n"
                "- status: `FAIL`\n"
                f"- issue: invalid JSON: {exc}"
            )
        if not isinstance(spec, dict):
            return "# ELF Python MotorSpec Lint\n\n- status: `FAIL`\n- issue: JSON root must be an object"
    else:
        spec = build_motor_spec_template(motor_type)
    return format_motor_spec_lint(validate_motor_spec_dict(spec))


@mcp.tool()
def elf_python_deck_lint(
    mai_path: str = "",
    mai_text: str = "",
    requested_observables: str = "",
) -> str:
    """
    Dry-run lint a public `.mai` deck or inline `.mai` text.

    This checks whether a deck has the expected MAGIC/PRE/SOL/DMEG markers and
    whether requested observables such as FLUM-based flux linkage or field
    probes have matching output blocks. It does not execute ELF/MAGIC.

    Args:
        mai_path: Public sample `.mai` path, e.g.
            `application/motor/pm_cosine_pickup_72/pm001/pm001.mai`.
        mai_text: Inline .mai text. Used when `mai_path` is omitted.
        requested_observables: Comma/space separated observable names such as
            `flux_linkage,back_emf_constant,torque`.

    Returns:
        Markdown PASS/FAIL/WARN deck lint report.
    """
    source = "inline"
    text = mai_text
    if mai_path.strip():
        path = mai_path.strip()
        if path.lower().endswith(".meg"):
            path = path[:-4] + ".mai"
        deck = get_sample_deck(path)
        if deck.get("error"):
            return (
                "# ELF Python Deck Lint\n\n"
                "- status: `FAIL`\n"
                f"- issue: {deck['error']}"
            )
        source = deck["path"]
        text = deck["text"]
    if not text.strip():
        return "# ELF Python Deck Lint\n\n- status: `FAIL`\n- issue: provide mai_path or mai_text"
    report = lint_mai_text(text, _parse_observables(requested_observables))
    return f"- source: `{source}`\n\n" + format_deck_lint(report)


@mcp.tool()
def elf_python_pm_demag_step_lint(
    mai_path: str = "",
    mai_text: str = "",
) -> str:
    """
    Dry-run lint an ELF/MAGIC PM demagnetization `.mai` deck.

    The lint checks the HBRM recoil definition and HBCN step-to-B-H-curve
    mapping for the standard 0/1/2 demagnetization workflow. It does not run
    MAGIC and does not read private solver outputs.

    Args:
        mai_path: Public sample `.mai` path. `.meg` is accepted and mapped to
            the sibling `.mai`.
        mai_text: Inline .mai text. Used when `mai_path` is omitted.

    Returns:
        Markdown PASS/FAIL/WARN report for the PM demagnetization step contract.
    """
    source = "inline"
    text = mai_text
    if mai_path.strip():
        path = mai_path.strip()
        if path.lower().endswith(".meg"):
            path = path[:-4] + ".mai"
        deck = get_sample_deck(path)
        if deck.get("error"):
            return (
                "# ELF Python PM Demag Step Lint\n\n"
                "- status: `FAIL`\n"
                f"- issue: {deck['error']}"
            )
        source = deck["path"]
        text = deck["text"]
    if not text.strip():
        return "# ELF Python PM Demag Step Lint\n\n- status: `FAIL`\n- issue: provide mai_path or mai_text"
    report = lint_pm_demag_step_contract(text)
    return f"- source: `{source}`\n\n" + format_pm_demag_step_lint(report)


@mcp.tool()
def elf_python_run_contract(
    goal: str,
    motor_type: str = "spm",
    source_public_deck_path: str = "",
    requested_observables: str = "",
) -> str:
    """
    Build a public RunRequest contract for a user-local ELF/MAGIC backend.

    This is the contract that a local runner should accept after MCP routing
    has chosen a deck family. It keeps raw product outputs local and does not
    call product Python or product DLLs from the public server.

    Args:
        goal: Natural-language analysis goal.
        motor_type: Motor family for the template.
        source_public_deck_path: Optional public `.mai` seed deck.
        requested_observables: Comma/space separated observables.

    Returns:
        Markdown RunRequest contract and backend requirements.
    """
    contract = build_run_request_contract(
        goal=goal,
        motor_type=motor_type,
        source_public_deck_path=source_public_deck_path,
        requested_observables=_parse_observables(requested_observables),
    )
    return format_run_request_contract(contract)


@mcp.tool()
def elf_python_run_result_parse(
    payload: str,
    case_id: str = "",
    motor_type: str = "spm",
    requested_observables: str = "",
) -> str:
    """
    Normalize a user-local RunResult payload into public-safe observables.

    The payload may be JSON with `parsed_observables`, a flat JSON object, or
    key-value text such as `torque_nm=0.8`. This tool does not read local files
    and does not publish raw product outputs; it only normalizes values pasted
    into the MCP call.

    Args:
        payload: JSON or key-value text from a local/private runner.
        case_id: Optional case id.
        motor_type: Motor family.
        requested_observables: Comma/space separated expected observables.

    Returns:
        Markdown parsed RunResult summary.
    """
    parsed = parse_run_result_payload(
        payload=payload,
        case_id=case_id,
        motor_type=motor_type,
        requested_observables=_parse_observables(requested_observables),
    )
    return format_run_result_parse(parsed)


@mcp.tool()
def elf_python_run_result_parse_path(
    run_path: str,
    motor_type: str = "spm",
    requested_observables: str = "",
    max_files: int = 20,
) -> str:
    """
    Parse completed user-local RunResult files or a run directory.

    This scans JSON/CSV/text-like result files, normalizes known observable
    names, and returns only parsed values plus file basenames. It intentionally
    does not return raw local paths or raw product output text. Local file
    access is disabled by default: the server owner must set
    `ELF_MCP_RUN_ROOT` before startup, and `run_path` must resolve below it.

    Args:
        run_path: User-local result file or directory path.
        motor_type: Motor family.
        requested_observables: Comma/space separated expected observables.
        max_files: Maximum result files to scan.

    Returns:
        Markdown parse summary with normalized observables and warnings.
    """
    parsed = parse_run_result_path(
        run_path=run_path,
        motor_type=motor_type,
        requested_observables=_parse_observables(requested_observables),
        max_files=max_files,
    )
    return format_run_result_path_parse(parsed)


@mcp.tool()
def elf_python_motor_observable_contract(
    motor_type: str = "spm",
    study: str = "static_flux_linkage",
) -> str:
    """
    Map a motor study to ELF output markers, parser keys, and validation checks.

    This tells a local backend/parser what to extract from a product run and
    tells the LLM which physics checks to apply before interpreting a result.

    Args:
        motor_type: Motor family.
        study: Study type such as "back_emf_speed_sweep",
            "static_torque_angle", "dq_inductance", "force_gap_sweep",
            "induction_slip_loss", or "ac_loss_frequency_sweep".

    Returns:
        Markdown observable contract.
    """
    return format_motor_observable_contract(
        build_motor_observable_contract(motor_type=motor_type, study=study)
    )


@mcp.tool()
def elf_python_meg_generation_plan(
    goal: str,
    dimension: str = "auto",
    geometry_complexity: str = "auto",
) -> str:
    """
    Plan a public-safe `.meg` generation backend for a Python/MCP workflow.

    IEmesh is the standard ELF route, with Cubit export supported for existing
    Cubit meshes. Netgen and constrained LLM templates serve specialized 2D
    workflows. This tool only plans;
    it does not run a mesher or solver.

    Args:
        goal: Natural-language geometry/deck generation goal.
        dimension: "auto", "2d", or "3d".
        geometry_complexity: "auto", "simple", "template", "low", or "high".

    Returns:
        Markdown generation plan with backend strategy and validation gates.
    """
    return format_meg_generation_plan(
        build_meg_generation_plan(
            goal=goal,
            dimension=dimension,
            geometry_complexity=geometry_complexity,
        )
    )


@mcp.tool()
def elf_python_2d_motor_template(
    motor_type: str = "spm",
    pole_pairs: int = 4,
    stator_slots: int = 48,
) -> str:
    """
    Build a constrained 2D motor template for LLM-assisted MEG drafting.

    This gives an agent a bounded 2D cross-section schema: radial layers,
    angular features, material roles, requested observables, and hard validation
    rules. The intended path is LLM draft -> deterministic Netgen 2D remesh ->
    `.mai/.meg` lint -> physics validation. This tool does not generate a mesh
    file or execute ELF/MAGIC.

    Args:
        motor_type: "spm", "ipm", "induction", "srm", "synrm",
            "hysteresis", etc.
        pole_pairs: Number of pole pairs.
        stator_slots: Number of stator slots.

    Returns:
        Markdown plus JSON constrained 2D template.
    """
    return format_2d_motor_template(
        build_2d_motor_template(
            motor_type=motor_type,
            pole_pairs=pole_pairs,
            stator_slots=stator_slots,
        )
    )
