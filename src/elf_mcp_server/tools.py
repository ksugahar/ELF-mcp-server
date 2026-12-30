"""The public tools: one tool per step of working with the product."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from .product_defs import check_cards, input_catalog, lookup_message
from . import __version__
from . import meg_writer as mw
from .examples_access import get_example, search_examples
from .case_writers import build_case_files, write_case
from .gates import GATES
from .guards import (
    LocalDirectoryPath,
    OptionalProductHome,
    ProductCaseName,
    ProductRecordWidth,
    ProductTimeout,
    bounded_int,
)
from .guide import guide_text, plan_quantities, register_guide, search_guide
from .help_access import get_help_file, search_help
from .launched_run import _directory, launcher_command, read_run, submit_run
from .mcp_contract import apply_tool_contract, get_client_connection_state
from .models import GateResponse
from .product_runner import check_request, check_product_case, discover_product, run_product_case
from .python_access import get_python_file, search_python
from .python_client import ElfClient, suggest_mei_mai_example
from .python_facade import lint_mai_text, lint_pm_demag_step_contract
from .python_facade_design import build_meg_generation_plan
from .python_facade_results import parse_run_result_path, parse_run_result_payload
from .recipes import format_recipe, get_recipe, plan_workflow, rank_recipes
from .runtime import mcp
from .search_terms import MAX_QUERY
from .sample_decks_store import (
    get_family_validation,
    get_sample_deck,
    route_sample_decks,
    search_sample_decks,
)
from .wiki_access import get_wiki_page, search_wiki


MAX_QUERIES = 20
Source = Literal["samples", "help", "examples", "recipes", "wiki", "python"]
_SEARCH = {
    "guide": search_guide,
    "samples": search_sample_decks,
    "help": search_help,
    "examples": search_examples,
    "wiki": search_wiki,
    "python": search_python,
}
_READ = {
    "samples": get_sample_deck,
    "help": get_help_file,
    "examples": get_example,
    "wiki": get_wiki_page,
    "python": get_python_file,
}


def _required(query: dict[str, Any], key: str) -> str:
    value = query.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{query.get('kind')!r} query needs {key!r} as text")
    if len(value) > MAX_QUERY:
        raise ValueError(f"{key!r} has {len(value)} characters; the limit is {MAX_QUERY}")
    return value.strip()


def _answer(query: dict[str, Any]) -> Any:
    kind = query.get("kind")
    if kind == "guide":
        return guide_text(str(query.get("section", "")))
    if kind == "search":
        text, source = _required(query, "query"), str(query.get("source", "samples"))
        top_k = bounded_int(query.get("top_k", 10), name="top_k", minimum=1, maximum=50)
        if source == "recipes":
            return [{"id": r.name, "title": r.title, "score": hit.score, "missing": list(hit.missing)}
                    for hit, r in rank_recipes(text, top_k=top_k)]
        if source not in _SEARCH:
            raise ValueError(f"unknown source {source!r}")
        key = "name" if source == "wiki" else "path"  # what read takes as id
        return [{"id": row[key], **row} for row in _SEARCH[source](text, top_k=top_k)]
    if kind == "read":
        identifier, source = _required(query, "id"), str(query.get("source", "samples"))
        max_chars = bounded_int(query.get("max_chars", 30_000), name="max_chars", minimum=256, maximum=60_000)
        if source == "recipes":
            recipe = get_recipe(identifier)
            if recipe is None:
                raise ValueError(f"unknown recipe {identifier!r}")
            return format_recipe(recipe)
        if source == "guide":
            return guide_text(identifier)
        if source not in _READ:
            raise ValueError(f"unknown source {source!r}")
        row = _READ[source](identifier, max_chars=max_chars)
        if "error" in row:
            raise ValueError(str(row["error"]))
        return row
    if kind == "route":
        goal = _required(query, "goal")
        quantities, decks = plan_quantities(goal), route_sample_decks(goal, limit=3)
        # a named quantity picks the recipe; without one the kind of device does
        device = "" if quantities["how_to_get"] or not decks else decks[0]["recipe"]
        return {**quantities, "plan": plan_workflow(goal, device), "sample_decks": decks}
    if kind == "mesh_route":
        return build_meg_generation_plan(
            _required(query, "goal"),
            dimension=str(query.get("dimension", "auto")),
            geometry_complexity=str(query.get("geometry_complexity", "auto")),
        )
    if kind == "starter":
        return suggest_mei_mai_example(_required(query, "goal"))
    if kind == "validation":
        return get_family_validation(_required(query, "family"))
    if kind == "message":
        code = bounded_int(query.get("code"), name="code", minimum=0, maximum=99_999)
        return lookup_message(code, str(query.get("source", "solver")), str(query.get("product_home", "")))
    if kind == "cards":
        return input_catalog(
            str(query.get("product_home") or ""),
            solver=str(query.get("solver") or "").strip(),
            block=str(query.get("block") or "").strip(),
            part_type=str(query.get("part_type") or "").strip(),
        )
    raise ValueError(
        f"unknown kind {kind!r}; use guide, search, read, route, mesh_route, starter, validation, message or cards"
    )


@mcp.tool()
def elf_detect(product_home: OptionalProductHome = "", include_paths: bool = False) -> dict:
    """Detect a user-local ELF installation without loading or launching anything.

    The reply also lists the bounded clientInfo of this server process's connections.
    """
    return {**discover_product(product_home, include_paths=include_paths), "client_connection": get_client_connection_state(mcp)}


@mcp.tool()
def elf_inspect(queries: list[dict[str, Any]]) -> dict:
    """Read-only lookups, batched. Read the guide first: [{"kind": "guide"}].

    Each query is an object with a "kind":
      guide      {"section": optional}
      search     {"query", "source": samples|guide|help|examples|recipes|wiki|python, "top_k"}
                 Japanese or English; "missing" lists the words a result does not have
      read       {"id", "source", "max_chars"}   (id as returned by search)
      route      {"goal"}  -> how to get the quantity, guide sections, plan and sample decks
      mesh_route {"goal", "dimension": 2d|3d|auto}  -> how to build the .meg
      starter    {"goal"}  -> starter .mei/.mai templates (edit before running)
      validation {"family"} -> validation level of a sample-deck family
      message    {"code", "source": solver|mesh} -> text of an ELF-W/ELF-Q or mesher message
      cards      {} -> index of blocks and part types; {"solver", "block"} -> cards of one SOL
                 block; {"part_type"} -> its property cards, element types, post blocks
    message and cards read the definition files of the local installation; nothing is bundled.
    One failing query does not stop the others.
    """
    if not queries or len(queries) > MAX_QUERIES:
        raise ValueError(f"queries must hold 1 to {MAX_QUERIES} objects")
    results = []
    for query in queries:
        try:
            results.append({"kind": query.get("kind"), "ok": True, "result": _answer(query)})
        except (ValueError, KeyError, TypeError, OSError) as exc:
            results.append({"kind": query.get("kind"), "ok": False, "error": str(exc)})
    return {"results": results}


@mcp.tool()
def elf_check_case(
    case_directory: str = "",
    case_name: str = "",
    solver: Literal["MAGIC", "ELFIN"] = "MAGIC",
    workflow: Literal["mome", "mome_fiel", "torque_sweep", "static"] = "mome_fiel",
    sample_deck: str = "",
    mai_text: str = "",
    requested_observables: list[str] | None = None,
    product_home: OptionalProductHome = "",
    include_paths: bool = False,
    sweep: dict | None = None,
    evaluate: dict | None = None,
) -> dict:
    """Check inputs before a run without executing anything.

    Give a local case (case_directory + case_name), a public sample_deck path,
    or mai_text. A local case is checked for its .mai/.meg pair and planned
    stages; the .mai is linted against requested_observables, and the permanent
    magnet demagnetization step contract is checked when the deck uses it. With a local
    installation, every card is also checked against the cards its SOL block accepts.
    With the sweep or evaluate request of the planned run, its material ids, cards, coil
    sections and stress surface are checked against the files (request_check).
    """
    report: dict[str, Any] = {}
    text = mai_text
    if case_directory or case_name:
        if not (case_directory and case_name):
            raise ValueError("case_directory and case_name go together")
        report["case"] = check_product_case(
            case_directory, case_name, solver=solver, workflow=workflow,
            product_home=product_home, include_paths=include_paths, collect_input_errors=True,
        )
        if (workflow == "static" and evaluate is not None) or (workflow == "torque_sweep" and sweep is not None):
            report["request_check"] = check_request(
                case_directory, case_name, solver=solver, workflow=workflow, sweep=sweep, evaluate=evaluate)
        deck = _directory(case_directory) / f'{report["case"]["case_name"]}.mai'  # as check_product_case resolved them
        if not text and deck.is_file():
            text = deck.read_text(encoding="utf-8", errors="replace")[:1_000_000]
    elif sample_deck:
        row = get_sample_deck(sample_deck, max_chars=60_000)
        if "error" in row:
            raise ValueError(str(row["error"]))
        text = text or str(row.get("text", ""))
    if not text and "case" not in report:
        raise ValueError("give case_directory and case_name, sample_deck, or mai_text")
    if text:
        report["deck_lint"] = lint_mai_text(text, requested_observables or ())
        try:
            report["card_check"] = check_cards(text, solver, product_home)
        except ValueError as exc:
            report["card_check"] = {"status": "skipped", "reason": str(exc)}
        if any(word in text.upper() for word in ("HBRM", "HBCN")):
            report["demagnetization_steps"] = lint_pm_demag_step_contract(text)
    return report


@mcp.tool()
def elf_build_mesh(
    work_dir: str = "",
    case_name: str = "case",
    mei_text: str = "",
    nodes: dict[str, list[float]] | None = None,
    blocks: list[dict] | None = None,
    dim: str = "T",
    scale: float = 0.001,
    symmetry: list[str] | None = None,
    space_nodes: list[list[float]] | None = None,
    coil_axes: dict[str, object] | None = None,
    orient_coils: bool = False,
    overwrite: bool = False,
    product_home: OptionalProductHome = "",
    case: dict[str, Any] | None = None,
    cores: int = 4,
) -> dict:
    """Build <case_name>.meg: from a neutral case description, IEmesh script text, or nodes and blocks.

    Neutral description (case): a JSON object by physical intent (schema
    "elf.case-ir.v0": materials, parts with role iron/magnet/coil/stress_surface,
    magnet directions, coil phase and turns, moving parts, three-phase excitation,
    torque sweep). With work_dir, the mesh is compiled with IEmesh and
    <case_name>.mai is written; the reply carries the material id of every part
    and the "sweep" request for elf_run_case(workflow="torque_sweep"). Without
    work_dir the .mei/.mai text is returned and nothing is written. Read the
    guide section "case_description" for the fields.

    IEmesh (standard route): give mei_text and work_dir; <case_name>.mei is
    written and compiled with the installed mesh tool.

    Direct writing (no product needed): give nodes {"<id>": [x, y, z]} and
    blocks [{"prefix": "MMB", "shape": "hex8", "connectivity": [[...]],
    "group_id": 1}]. Shapes: line2 tri3 quad4 tet4 wedge6 hex8 pyramid5
    (MAGIC 3-D solids such as MMB and MWL take hex8 and wedge6 only).
    dim: T (3-D), K (2-D, z=0), R (axisymmetric, y=0). Without work_dir only a
    summary is returned. MCL8T current flows node 1 -> node 5; coil_axes
    {"<MID>": [x, y, z]} or {"<MID>": {"circulate": {"axis": "+z", "center":
    [x, y, z]}}} states the intended direction (mismatch is an error, or the
    nodes are rotated when orient_coils is true).
    An existing .mei or .meg is replaced only when overwrite is true.
    """
    if case is not None:
        if mei_text or nodes or blocks:
            raise ValueError("give case alone, or mei_text, or nodes and blocks")
    elif bool(mei_text) == bool(nodes or blocks):
        raise ValueError("give either case, mei_text, or nodes and blocks")
    if not case_name or Path(case_name).name != case_name or case_name.startswith("."):
        raise ValueError("case_name must be a plain file stem")
    if case is not None:
        files = build_case_files(case, cores=cores)
        if not work_dir:
            return {"ok": True, "mids": files.mids, "sweep": files.sweep, "mei": files.mei, "mai": files.mai}
        existing = [
            p.name for p in (Path(work_dir) / f"{case_name}{suffix}" for suffix in (".mei", ".mai", ".meg")) if p.exists()
        ]
        if existing and not overwrite:
            return {"ok": False, "error": f"{', '.join(existing)} exists; set overwrite to replace"}
        written = write_case(case, work_dir, case_name, cores=cores, product_home=product_home)
        return json.loads(json.dumps(written, default=str))
    target = Path(work_dir) / f"{case_name}.meg" if work_dir else None
    if mei_text:
        if target is None:
            raise ValueError("work_dir is required for IEmesh")
        existing = [p.name for p in (target, target.with_suffix(".mei")) if p.exists()]
        if existing and not overwrite:
            return {"ok": False, "error": f"{', '.join(existing)} exists; set overwrite to replace"}
        result = ElfClient(product_home=product_home).compile_iemesh(
            mei_text=mei_text, work_dir=work_dir, case_name=case_name)
        return {**result, "meg_path": str(result["meg_path"]) if result.get("meg_path") else None}
    try:
        mesh = mw.blocks_to_mesh(
            {int(key): value for key, value in (nodes or {}).items()},
            [
                mw.MegBlock(str(b["prefix"]).upper(), str(b["shape"]), b["connectivity"], int(b.get("group_id", 1)))
                for b in (blocks or [])
            ],
            dim.upper(), scale=scale, symmetry=symmetry or (), space_nodes=space_nodes or (),
        )
        axes = {int(k): (v if isinstance(v, (dict, str)) else tuple(v)) for k, v in (coil_axes or {}).items()}
        if axes and orient_coils:
            mesh = mw.orient_coil_current(mesh, axes)
        coils = mw.check_coil_directions(mesh, axes)
        written = str(mw.write_meg(mesh, target, overwrite=overwrite)) if target else None
    except (mw.MegError, KeyError, TypeError, ValueError) as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return {
        "ok": True,
        "dim": mesh.dim,
        "nodes": len(mesh.nodes),
        "elements": len(mesh.elements),
        "space_nodes": len(mesh.space_nodes),
        "labels": sorted({element.label for element in mesh.elements}),
        "coil_directions": {str(mid): row for mid, row in coils.items()},
        "meg_path": written,
    }


@mcp.tool()
def elf_run_case(
    case_directory: LocalDirectoryPath,
    case_name: ProductCaseName,
    solver: Literal["MAGIC", "ELFIN"] = "MAGIC",
    workflow: Literal["mome", "mome_fiel", "torque_sweep", "static"] = "mome_fiel",
    record_width: ProductRecordWidth = 8,
    timeout_seconds: ProductTimeout = 900,
    confirm_product_execution: bool = False,
    include_native_diagnostics: bool = False,
    product_home: OptionalProductHome = "",
    include_paths: bool = False,
    sweep: dict | None = None,
    evaluate: dict | None = None,
    run_id: str = "",
) -> dict:
    """Solve a local case with the installed product in an isolated worker.

    Writes or replaces product result files in case_directory. Set
    confirm_product_execution=true only after elf_check_case. The reply carries
    process metadata, never raw result contents.

    workflow="torque_sweep" solves the case once per rotor angle and returns the
    torque from a closed stress surface (MCM) in the air gap. The case needs ORI1
    for the moving materials, one SOL MOME step (TIME 0) and the MCM surface;
    elf_build_mesh(case=...) returns the matching sweep request. sweep holds
    rotor_mids, stress_mids, angles_deg (a list, or {start_deg, stop_deg, step_deg};
    at most 2000 points), optional torque_component (x, y or z) and optional
    currents [{mid, amp, pole_pairs, phase_deg, offset_deg}] giving each coil
    current amp*cos(pole_pairs*angle - phase_deg - offset_deg). Torque is in the
    units of the case; the table is also written to <case_name>.torque.csv.
    Optional flux_linkage [{mid, nb3=4, source_mid=0}] reads each coil's flux linkage
    (GET_FLUM; source_mid 0 = all sources, otherwise only that coil's contribution)
    at every angle; with speed_rpm the induced voltage e = -dPsi/dt is added
    (three-point differences weighted by the angle steps; the angles must only increase
    or decrease, at least two, and a fine sweep is more accurate;
    the first and last angles are one-sided and less accurate).

    workflow="static" returns force and inductance at one position. evaluate holds any of
    stress_mids (closed MCM surface: force in N and torque about the origin in N m),
    inductance [{mid, amp, nb3=4, sections=1}] (matrix in H, one solve per coil at its test
    current amp plus one at zero), flux_linkage [{mid, nb3=4, source_mid=0}], and optional currents
    [{mid, amp}] (default: the AMP1 cards of the .mai) for the force, the flux linkage and as the
    bias of coils not listed in inductance. sections is the number of equal parallel elements
    across the coil section; amp is then the winding current (a wrong number is refused).
    It needs a 3-D mesh and one SOL MOME step at TIME 0.
    Coils need COI1 and AMP1 cards. AA(CYLSUR,...) alone is a closed surface; surface_check in
    the reply warns when a surface is open, counted twice or facing inward.

    Where the server is configured with a job queue (ELF_MCP_LAUNCHER), the reply is
    status "submitted" with a run_id, and the solve runs later. Call again with the same
    case_directory and case_name plus run_id: status "pending", or the finished reply.
    """
    if run_id:
        return read_run(case_directory, case_name, run_id)
    options = dict(
        solver=solver, workflow=workflow, record_width=record_width, timeout_seconds=timeout_seconds,
        confirm_product_execution=confirm_product_execution,
        include_native_diagnostics=include_native_diagnostics, product_home=product_home,
        include_paths=include_paths, sweep=sweep, evaluate=evaluate,
    )
    launcher = launcher_command()
    if launcher:
        return submit_run(launcher, case_directory, case_name, options)
    return run_product_case(case_directory, case_name, **options)


@mcp.tool()
def elf_read_results(
    run_path: str = "",
    payload: str = "",
    requested_observables: list[str] | None = None,
    case_id: str = "",
    motor_type: str = "spm",
    max_files: int = 20,
) -> dict:
    """Turn run results into normalized observables.

    Give payload (JSON or key=value text), or run_path to a result file or
    directory. A .mag file is summarized per solution step, quantity and material
    (unit, count, extrema; sums for forces, currents and flux); stress-surface (FORT)
    blocks are integrated into force and torque about the origin. Reading from disk is off
    unless ELF_MCP_RUN_ROOT names a result
    directory before the server starts; paths outside it are rejected.
    """
    if bool(run_path) == bool(payload):
        raise ValueError("give either run_path or payload")
    observables = requested_observables or ()
    if payload:
        return parse_run_result_payload(
            payload, case_id=case_id, motor_type=motor_type, requested_observables=observables)
    return parse_run_result_path(
        run_path, motor_type=motor_type, requested_observables=observables, max_files=max_files)


@mcp.tool()
def elf_check_contract(gate: str = "", summary_json: str = "") -> GateResponse:
    """Check run-result metadata against a contract. Without gate, list the gates."""
    if not gate:
        listing = {name: text for name, (_, text) in GATES.items()}
        return GateResponse(gate="*", status="PASS", checks={}, data={"gates": listing})
    if gate not in GATES:
        raise ValueError(f"unknown gate {gate!r}; available: {', '.join(sorted(GATES))}")
    result = GATES[gate][0](summary_json)
    raw_status = str(result.get("status", "")).lower()
    status = "PASS" if raw_status in {"ok", "pass", "passed", "validated"} else "FAIL"
    errors = [str(item) for item in result.get("errors", result.get("issues", []))]
    if status == "FAIL" and not errors:
        errors = [f"gate returned status={raw_status or 'unknown'}"]
    return GateResponse(
        gate=gate,
        status=status,
        checks={str(k): bool(v) for k, v in result.get("checks", {}).items()},
        warnings=[str(item) for item in result.get("warnings", [])],
        errors=errors,
        data=result,
    )


register_guide(mcp)
apply_tool_contract(mcp, server_name="elf-mcp-server", version=__version__)
