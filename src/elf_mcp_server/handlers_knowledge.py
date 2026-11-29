"""Documentation, readiness, help, examples and sample-deck tools."""

import json
from .guards import MaxChars, PageOffset, PageSize, TopK, page
from .runtime import mcp
from .elf_knowledge import get_elf_documentation
from .help_access import list_help_files, search_help
from .examples_access import list_examples, search_examples, get_example
from .example_playbook import build_example_cards, format_example_cards
from .sample_decks import (
    list_sample_decks,
    search_sample_decks,
    get_sample_deck,
    route_sample_decks,
    build_sample_deck_cards,
    build_representative_cards,
    build_team28_cards,
    build_cross_validation_summary,
    build_duplicate_audit,
    build_local_simulation_handoff,
    build_mcp_readiness,
    build_motor_hybrid_router,
    build_motor_mmm_quick_check,
    build_motor_readiness,
    build_quality_summary,
    build_observable_contract_summary,
    build_physical_quantity_summary,
    build_validation_matrix,
    build_validation_summary,
    format_public_promotion,
    format_sample_deck_cards,
    format_cross_validation_summary,
    format_duplicate_audit,
    format_local_simulation_handoff,
    format_mcp_readiness,
    format_motor_hybrid_router,
    format_motor_mmm_quick_check,
    format_motor_readiness,
    format_observable_contract_summary,
    format_validation_matrix,
    format_representative_cards,
    format_sample_deck_routes,
    format_team28_cards,
    format_quality_summary,
    format_physical_quantity_summary,
    format_validation_summary,
)
from .python_interface_design import build_python_interface_design, format_python_interface_design
from .python_api_manual import build_python_api_manual, format_python_api_manual


@mcp.tool()
def elf_usage(topic: str = "all") -> str:
    """Read ELF guidance by topic. Browse elf://guides/topics for topic IDs.

    Args:
        topic: Topic ID, such as "iemesh" or "meg_export". "all" returns the
            curated documentation bundle. Use "local_definitions" for
            user-local material and particle definitions.
    """
    return get_elf_documentation(topic)


@mcp.tool()
def elf_mcp_readiness() -> str:
    """
    Check public MCP readiness before release/tag push.

    This aggregates publication-quality gates, cross-validation gates, exact
    duplicate checks, local-runner handoff boundary checks, and high-value
    prompt routing checks. It is intended for MCP clients and maintainers to
    decide whether the public package is ready to tag and publish.

    Returns:
        Markdown readiness report. `ready_for_tag_push` means the public MCP
        quality gates pass locally; GitHub/PyPI still require tag push and CI.
    """
    return format_mcp_readiness(build_mcp_readiness())


@mcp.tool()
def elf_motor_readiness(family: str = "") -> str:
    """
    Audit motor-specific public sample coverage and validation gaps.

    This answers whether the public motor corpus is broad enough for MCP
    routing, where it is still only proxy-validated, and which radia-motor /
    radia-ngsolve validation targets should be strengthened next.

    Args:
        family: Optional motor-family substring such as "spm", "ipm",
            "induction", "srm", "synrm", "reluctance", or "hysteresis".

    Returns:
        Markdown motor-readiness report with archetype coverage, quality
        labels, validation-depth gaps, and radia-motor strengthening targets.
    """
    return format_motor_readiness(build_motor_readiness(family=family or None))


@mcp.tool()
def elf_motor_hybrid_router(goal: str) -> str:
    """
    Route a motor goal across ELF decks, radia AGE validation, and MMM quick checks.

    This is the public MCP dispatch layer for the hybrid workflow:
    ELF/MAGIC public `.mai/.meg` decks for product-input authoring, radia-motor's
    2D MMM/BEM-like quick check for first-order sign/scale sanity, NGSolve AGE
    for independent physics validation, and a user-local ELF/MAGIC runner for
    product solves. It does not execute any solver.

    Args:
        goal: Natural-language motor goal such as "SPM back-EMF",
            "IPM hairpin MTPA", "induction motor slip loss", or
            "SRM reluctance torque".

    Returns:
        Markdown dispatch plan with deck routes, radia-motor quick-check calls,
        AGE validation targets, and local ELF/MAGIC handoff.
    """
    return format_motor_hybrid_router(build_motor_hybrid_router(goal))


@mcp.tool()
def elf_motor_mmm_quick_check(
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
    saliency_ratio_lq_over_ld: float = 1.5,
    slip_hz: float = 5.0,
) -> str:
    """
    Public-safe 2D MMM/BEM-like motor quick check.

    This is a first-order magnetic-circuit style evaluator for sign/scale
    sanity checks before local ELF/MAGIC product runs or NGSolve AGE validation.
    It estimates PM flux linkage, back-EMF constant, dq torque proxy, and an
    induction slip-loss proxy. It does not execute ELF/MAGIC or NGSolve.

    Args:
        motor_type: "spm", "ipm", "induction", "srm", "synrm",
            "hysteresis", etc.
        pole_pairs: Number of pole pairs.
        airgap_radius_m: Air-gap radius in meters.
        stack_length_m: Active stack length in meters.
        airgap_m: Mechanical air gap in meters.
        turns_per_phase: Effective series turns per phase.
        phase_current_a: Peak phase current.
        electrical_angle_deg: Electrical current angle from q-axis convention.
        magnet_br_t: PM remanence in tesla.
        magnet_thickness_m: Magnet thickness in meters.
        magnet_arc_fraction: Fraction of pole pitch covered by magnet.
        saliency_ratio_lq_over_ld: Lq/Ld proxy for IPM/SynRM/SRM checks.
        slip_hz: Slip frequency for induction-machine proxy checks.

    Returns:
        Markdown quick-check report and AGE validation route.
    """
    result = build_motor_mmm_quick_check(
        motor_type=motor_type,
        pole_pairs=pole_pairs,
        airgap_radius_m=airgap_radius_m,
        stack_length_m=stack_length_m,
        airgap_m=airgap_m,
        turns_per_phase=turns_per_phase,
        phase_current_a=phase_current_a,
        electrical_angle_deg=electrical_angle_deg,
        magnet_br_t=magnet_br_t,
        magnet_thickness_m=magnet_thickness_m,
        magnet_arc_fraction=magnet_arc_fraction,
        saliency_ratio_lq_over_ld=saliency_ratio_lq_over_ld,
        slip_hz=slip_hz,
    )
    return format_motor_mmm_quick_check(result)


@mcp.tool()
def elf_help_index(prefix: str = "") -> str:
    """
    List original public engineering summaries bundled with this server.

    Useful for discovering files to read with ``elf_help_get``.

    Args:
        prefix: Filter by path prefix (e.g. "m_rf1/" for MAGIC reference,
                "d_ken/" for technical docs, "u_support/" for error messages,
                "m_treasure/" for quick-reference tables, etc.).
                Empty string lists all files.

    Returns:
        Tab-separated list: PATH<TAB>CHARS<TAB>TITLE per line.
    """
    files = list_help_files(prefix=prefix or None)
    if not files:
        return f"No files match prefix '{prefix}'. Try 'm_rf1/', 'e_rf1/', 'b_rf1/', 'd_ken/', 't_iemesh/', etc."
    lines = [f"{f['path']}\t{f['char_count']}\t{f['title']}" for f in files]
    header = f"# {len(files)} files" + (f" under '{prefix}'" if prefix else " total")
    return header + "\n" + "\n".join(lines)


@mcp.tool()
def elf_help_search(query: str, top_k: TopK = 10, prefix: str = "") -> str:
    """
    Search original public engineering summaries (case-insensitive).

    Multiple keywords (space-separated) require ALL to match (AND).
    Returns ranked snippets — drill into specific files via ``elf_help_get``.

    Args:
        query: Search keywords (e.g. "MOMC sinusoidal", "渦電流 MAB",
               "OHM2 resistivity", "FORC FIXB").
        top_k: Max results to return (default 10).
        prefix: Restrict search to a directory (e.g. "m_rf1/", "d_ken/").

    Returns:
        Ranked list of matches with title and ~300-char snippet.
    """
    results = search_help(query, top_k=top_k, prefix=prefix or None)
    if not results:
        return f"No matches for '{query}'" + (f" under '{prefix}'" if prefix else "")
    out = [f"# {len(results)} matches for '{query}'\n"]
    for i, r in enumerate(results, 1):
        out.append(f"## [{i}] {r['path']}  (score={r['score']})")
        if r["title"]:
            out.append(f"_title: {r['title']}_")
        out.append(r["snippet"])
        out.append("")
    return "\n".join(out)


@mcp.tool()
def elf_examples_index(solver: str = "", category: str = "", ext: str = "") -> str:
    """
    List original public input-pattern summaries bundled with this server.

    Use this to discover authoritative input file templates for any ELF analysis pattern.
    The examples cover: BASIC, IPM motors, LscLl inductance, MK Maxwell, MOMC sinusoidal,
    MR moment, MT time-stepping, V6Conv, WorkBook (MAGIC: 228 files), ELFIN: 66, BEAM: 38.

    Args:
        solver: "MAGIC" / "ELFIN" / "BEAM" (case-insensitive, empty = all).
        category: Subcategory filter ("BASIC", "IPM", "MOMC", "LscLl", etc.).
        ext: File extension ("mai", "mei", "txt", "props", "model"). Empty = all.

    Returns:
        Tab-separated: PATH<TAB>SOLVER<TAB>CATEGORY<TAB>EXT<TAB>CHARS per line.
    """
    files = list_examples(solver=solver or None, category=category or None, ext=ext or None)
    if not files:
        return f"No examples match (solver='{solver}', category='{category}', ext='{ext}')."
    lines = [f"{f['path']}\t{f['solver']}\t{f['category']}\t{f['ext']}\t{f['char_count']}"
             for f in files]
    filt = []
    if solver: filt.append(f"solver={solver}")
    if category: filt.append(f"category={category}")
    if ext: filt.append(f"ext={ext}")
    header = f"# {len(files)} examples" + (f" ({', '.join(filt)})" if filt else " total")
    return header + "\n" + "\n".join(lines)


@mcp.tool()
def elf_examples_search(query: str, top_k: TopK = 10, solver: str = "", ext: str = "") -> str:
    """
    Search original public input-pattern summaries (case-insensitive).

    Multiple keywords (space-separated) require ALL to match (AND).
    Find concrete .mai/.mei templates that demonstrate specific keywords/elements.

    Args:
        query: Keywords (e.g. "MOMC FREQ", "OHM2 MAB", "AMP1I", "HBA1 lamination").
        top_k: Max results.
        solver: Restrict to "MAGIC" / "ELFIN" / "BEAM".
        ext: Restrict to "mai" / "mei" / "txt".

    Returns:
        Ranked snippets — drill into specific files via ``elf_examples_get``.
    """
    results = search_examples(query, top_k=top_k, solver=solver or None, ext=ext or None)
    if not results:
        return f"No matches for '{query}'"
    out = [f"# {len(results)} matches for '{query}'\n"]
    for i, r in enumerate(results, 1):
        out.append(f"## [{i}] {r['path']}  ({r['solver']}/{r['category']}, .{r['ext']}, score={r['score']})")
        out.append(r["snippet"])
        out.append("")
    return "\n".join(out)


@mcp.tool()
def elf_examples_get(path: str, max_chars: MaxChars = 30000) -> str:
    """
    Get full text of a specific ELF600 example input file.

    Args:
        path: Public pattern identifier returned by ``elf_examples_index``.
        max_chars: Truncate output if longer (default 30000).

    Returns:
        File metadata + raw text (Shift_JIS decoded if needed).
    """
    result = get_example(path, max_chars=max_chars)
    if "error" in result:
        return f"Error reading '{path}': {result['error']}"
    head = f"# {result['path']}  ({result['solver']}/{result['category']}, .{result['ext']})"
    head += f"\n_chars: {result['char_count']}_"
    if result["truncated"]:
        head += " (truncated)"
    return head + "\n\n" + result["text"]


@mcp.tool()
def elf_examples_playbook(
    limit: PageSize = 100,
    solver: str = "",
    category: str = "",
    feature: str = "",
    query: str = "",
) -> str:
    """
    Build compact public-safe cards from bundled ELF example .mai files.

    This is the fastest way to browse many authoritative examples without
    reading raw files one by one. Each card lists the example path, paired
    .mei/.model/.props files, detected SOL blocks, element families, keywords,
    feature tags, and a one-line reuse hint.

    Args:
        limit: Number of cards to return. Default 100. Max 200.
        solver: Optional solver filter: "MAGIC", "ELFIN", or "BEAM".
                Note: bundled MAGIC has 97 .mai examples; leaving this empty
                returns 100 cards by adding ELFIN/BEAM cards after MAGIC.
        category: Optional category filter such as "BASIC", "IPM", "MT",
                  "LscLl", "MOMC", "MK", "MR", "magne".
        feature: Optional feature tag filter, e.g. "motor", "flux-linkage",
                 "maxwell-force", "eddy-current", "sinusoidal-ac",
                 "electrostatic", "beam".
        query: Optional keyword filter across path, tags, and example text.

    Returns:
        Markdown-formatted compact cards. Drill down into any raw file with
        ``elf_examples_get(path)``.
    """
    cards = build_example_cards(
        limit=limit,
        solver=solver or None,
        category=category or None,
        feature=feature or None,
        query=query or None,
    )
    return format_example_cards(cards)


@mcp.tool()
def elf_sample_decks_index(
    family: str = "",
    case: str = "",
    ext: str = "",
    offset: PageOffset = 0,
    limit: PageSize = 100,
) -> str:
    """
    List lab-authored public runnable ELF/MAGIC sample decks.

    These are `.mai` and `.meg` input files only. Solver outputs and
    comparison metrics are intentionally not bundled.

    Args:
        family: Optional family substring, e.g. "motor", "pm_square",
            "spm", "srm", "sr_motor", "induction", "ipm",
                "afpm", "linear_pm", "stepper",
                "wound_field", "synrm", "reluctance",
                "hysteresis", "application", "wpt", "mri", "ih",
                "transformer", "accelerator", "actuator", "maglev",
                "separator", "brake", "ndt", "magnetic_gear",
                "voice_coil", "relay_solenoid", "hall_sensor",
                or "clutch".
        case: Optional case ID such as "pm001".
        ext: Optional file extension: "mai" or "meg".

    Returns:
        Tab-separated: PATH<TAB>FAMILY<TAB>CASE<TAB>EXT<TAB>CHARS per line.
    """
    all_decks = list_sample_decks(family=family or None, case=case or None, ext=ext or None)
    decks, pagination = page(all_decks, offset=offset, limit=limit)
    if not all_decks:
        return f"No sample decks match (family='{family}', case='{case}', ext='{ext}')."
    lines = [
        f"{d['path']}\t{d['family']}\t{d['case']}\t{d['ext']}\t{d['char_count']}"
        for d in decks
    ]
    filters = []
    if family:
        filters.append(f"family={family}")
    if case:
        filters.append(f"case={case}")
    if ext:
        filters.append(f"ext={ext}")
    header = (
        f"# {pagination['returned']} of {pagination['total']} sample decks "
        f"(offset={pagination['offset']}, limit={pagination['limit']}, has_more={pagination['has_more']})"
        + (f" ({', '.join(filters)})" if filters else "")
    )
    return header + "\n" + "\n".join(lines)


@mcp.tool()
def elf_sample_decks_search(query: str, top_k: TopK = 10, ext: str = "") -> str:
    """
    Search lab-authored public sample deck paths and text.

    Multiple keywords require all terms to match. Use this to find runnable
    `.mai`/`.meg` input decks that contain specific ELF commands such as
    `HBCN`, `MWL8T`, `COI1`, or `FLUM`.

    Args:
        query: Search keywords.
        top_k: Max results.
        ext: Optional extension filter: "mai" or "meg".

    Returns:
        Ranked snippets. Drill down with ``elf_sample_decks_get(path)``.
    """
    results = search_sample_decks(query, top_k=top_k, ext=ext or None)
    if not results:
        return f"No sample deck matches for '{query}'"
    out = [f"# {len(results)} sample deck matches for '{query}'\n"]
    for i, r in enumerate(results, 1):
        out.append(
            f"## [{i}] {r['path']}  ({r['family']}/{r['case']}, .{r['ext']}, score={r['score']})"
        )
        out.append(r["snippet"])
        out.append("")
    return "\n".join(out)


@mcp.tool()
def elf_sample_decks_route(goal: str, limit: PageSize = 5) -> str:
    """
    Route a natural-language engineering goal to public sample-deck families.

    Use this before raw search when a user prompt says things like
    "IPM hairpin motor", "WPT misalignment", "SynRM flux barrier",
    "stepper detent", or "transformer leakage". The router returns the
    recommended family, why it matches, next MCP calls, and representative
    `.mai` decks to inspect.

    Args:
        goal: Natural-language target or prompt fragment.
        limit: Maximum routes to return. Default 5. Max 12.

    Returns:
        Markdown routing cards with follow-up `elf_sample_decks_playbook`,
        `elf_sample_decks_search`, `elf_sample_decks_get`, and recipe hints.
    """
    routes = route_sample_decks(goal, limit=limit)
    return format_sample_deck_routes(routes, goal)


@mcp.tool()
def elf_local_simulation_handoff(
    goal: str,
    family: str = "",
    quantity: str = "",
    limit: PageSize = 3,
) -> str:
    """
    Prepare a public-safe handoff contract for a user-local ELF/MAGIC runner.

    This is the public MCP bridge between LLM prompt routing and actual local
    simulation. It selects public validated deck families, physical quantities,
    runner input fields, parser output fields, and a motor-design loop. It does
    not execute ELF/MAGIC, launch GUI/CLI solvers, or bundle solver outputs.

    Args:
        goal: Natural-language simulation goal, e.g.
            "SPM motor flux linkage sweep" or "SRM torque angle sweep".
        family: Optional public sample family substring, e.g. "spm",
            "srm", "induction", "ipm", "wpt", or "transformer".
        quantity: Optional physical-quantity substring, e.g. "flux",
            "force", "torque", "loss", "motor", or "transformer".
        limit: Number of candidate deck routes to include. Default 3. Max 8.

    Returns:
        Markdown handoff contract for a private/local runner and parser.
    """
    handoff = build_local_simulation_handoff(
        goal=goal,
        family=family or None,
        quantity=quantity or None,
        limit=limit,
    )
    return format_local_simulation_handoff(handoff)


@mcp.tool()
def elf_sample_decks_get(path: str, max_chars: MaxChars = 60000) -> str:
    """
    Get full text of a public runnable ELF/MAGIC sample deck.

    Args:
        path: Relative sample path, e.g.
              "application/motor/pm_cosine_pickup_72/pm001/pm001.mai".
              Filename-only works if unambiguous.
        max_chars: Truncate output if longer. Default 60000, enough for
                   the bundled public `.meg` decks.

    Returns:
        File metadata plus raw `.mai` or `.meg` text.
    """
    result = get_sample_deck(path, max_chars=max_chars)
    if "error" in result:
        return f"Error reading sample deck '{path}': {result['error']}"
    head = f"# {result['path']}  ({result['family']}/{result['case']}, .{result['ext']})"
    head += f"\n_chars: {result['char_count']}_"
    if result["truncated"]:
        head += " (truncated)"
    return head + "\n\n" + result["text"]


@mcp.tool()
def elf_sample_decks_playbook(limit: PageSize = 100, family: str = "", query: str = "") -> str:
    """
    Build compact cards from the 1360 public ELF-runnable `.mai`/`.meg` cases.

    Each card links the `.mai` and `.meg` pair and summarizes detected SOL
    blocks, PRE keywords, element types, feature tags, and a reuse hint. This
    is the fastest way to learn from the public deck corpus without reading
    every raw file.

    Args:
        limit: Number of cards to return. Default 100. Max 1360.
        family: Optional family substring, e.g. "pm_square", "cosine",
            "spm", "srm", "sr_motor", "induction", "ipm",
            "afpm", "linear_pm", "stepper", "wound_field",
            "synrm", "reluctance", "hysteresis",
            "wpt", "mri", "ih", "transformer",
            "accelerator", "actuator", "maglev", "separator",
            "brake", "ndt", "magnetic_gear", "voice_coil",
            "relay_solenoid", "hall_sensor", "clutch", or
            "numeric_validation", "numeric_flum_law",
            "numeric_inductance_energy", "numeric_force_torque",
            "numeric_ac_loss", "numeric_magnetic_circuit", or
            "numeric_permanent_magnet", or "numeric_transformer_coupling".
        query: Optional keyword filter across paths, tags, and deck text.

    Returns:
        Markdown compact cards. Drill into raw files with
        ``elf_sample_decks_get(path)``.
    """
    cards = build_sample_deck_cards(limit=limit, family=family or None, query=query or None)
    return format_sample_deck_cards(cards)


@mcp.tool()
def elf_sample_decks_representatives(area: str = "", limit: PageSize = 36) -> str:
    """
    Return curated first-stop representative decks from the 1360-case corpus.

    Args:
        area: Optional area filter, e.g. "motor", "application",
              "numeric", "numeric-gold", "pm", or "wpt".
        limit: Number of representative cards to return. Default 36.

    Returns:
        Markdown cards with representative `.mai`/`.meg` paths, why each deck
        is representative, quality label, validation level, SOL blocks, PRE
        keywords, and element families.
    """
    cards = build_representative_cards(area=area or None, limit=limit)
    return format_representative_cards(cards)


@mcp.tool()
def elf_sample_decks_validation(family: str = "", level: str = "") -> str:
    """
    Summarize public validation levels and limitations for sample decks.

    Use this before claiming validation strength. The result distinguishes
    broad NGSolve proxy-field energy gates from the stronger numeric invariant
    anchors, and states what is not bundled in the public package.

    Args:
        family: Optional family substring such as "numeric_validation",
            "numeric_flum_law", "numeric_inductance_energy",
            "numeric_force_torque", "numeric_ac_loss",
            "numeric_magnetic_circuit", "numeric_permanent_magnet",
            "numeric_transformer_coupling", "wpt", or "motor".
        level: Optional exact validation level, e.g.
            "ngsolve_proxy_energy" or "ngsolve_numeric_invariant".

    Returns:
        Markdown summary of validation counts, selected families, checks,
        scopes, and public limitations.
    """
    summary = build_validation_summary(family=family or None, level=level or None)
    return format_validation_summary(summary)


@mcp.tool()
def elf_sample_decks_quality(family: str = "", label: str = "") -> str:
    """
    Summarize quality labels for public sample-deck families.

    Quality labels are public-safe wrappers around validation levels:
    `gold_numeric_invariant` for numeric invariant families and
    `silver_observable_contract` for the 410-case observable-contract upgrade,
    plus `silver_proxy_energy` for broader proxy-energy-gated runnable examples.

    Args:
        family: Optional family substring, e.g. "motor", "numeric",
            "transformer", "wpt", or "permanent_magnet".
        label: Optional quality-label substring, e.g. "gold" or "silver".

    Returns:
        Markdown quality-label summary with counts, meaning, recommended use,
        and matching families.
    """
    summary = build_quality_summary(family=family or None, label=label or None)
    return format_quality_summary(summary)


@mcp.tool()
def elf_sample_decks_physics(quantity: str = "", family: str = "") -> str:
    """
    Summarize physical quantities covered by the public sample-deck corpus.

    Use this when an agent needs to decide what physical quantity a prompt is
    asking for before choosing examples or making validation claims. The map is
    derived from public input decks and validation metadata only.

    Args:
        quantity: Optional physical-quantity substring, e.g. "flux",
            "inductance", "force", "torque", "loss", "permanent",
            "transformer", "wpt", or "mri".
        family: Optional family substring, e.g. "motor", "numeric",
            "transformer", "wpt", or "permanent_magnet".

    Returns:
        Markdown physical-quantity coverage with gold/silver counts,
        representative decks, gates, and public-use limitations.
    """
    summary = build_physical_quantity_summary(
        quantity=quantity or None,
        family=family or None,
    )
    return format_physical_quantity_summary(summary)


@mcp.tool()
def elf_sample_decks_validation_matrix(
    quantity: str = "",
    family: str = "",
    label: str = "",
) -> str:
    """
    Map prompt intents to quantities, validation methods, and representative decks.

    This is the recommended audit view when an agent must answer "which
    physical quantity should I evaluate?" or "which validated public deck
    should seed this prompt?" It joins physical quantity coverage, quality
    labels, independent cross-validation methods, representative `.mai`
    decks, and next MCP calls without exposing solver outputs.

    Args:
        quantity: Optional physical-quantity substring, e.g. "flux",
            "force", "torque", "loss", "transformer", "motor", or "wpt".
        family: Optional family substring, e.g. "numeric", "motor",
            "transformer", "permanent_magnet", or "motor".
        label: Optional quality-label substring, e.g. "gold" or "silver".

    Returns:
        Markdown validation matrix with quantity rows, family routes,
        cross-validation methods, representative decks, and public-safe notes.
    """
    summary = build_validation_matrix(
        quantity=quantity or None,
        family=family or None,
        label=label or None,
    )
    return format_validation_matrix(summary)


@mcp.tool()
def elf_sample_decks_observable_contracts(family: str = "", label: str = "") -> str:
    """
    Audit the 410-case public observable-contract quality upgrade.

    These cases remain public input decks only, but they have a stronger
    MCP-visible contract than a generic proxy-energy silver case: each selected
    family retains independent NGSolve proxy-energy cross-validation and each
    public `.mai` deck exposes the expected observable markers for the mapped
    physical quantity.

    Args:
        family: Optional family substring, e.g. "motor", "wpt", "mri",
            "transformer", "pm_square", or "motor".
        label: Optional quality-label substring, normally
            "silver_observable_contract".

    Returns:
        Markdown audit with gates, family rows, required observable markers,
        representative decks, and public-safe limitations.
    """
    summary = build_observable_contract_summary(
        family=family or None,
        label=label or None,
    )
    return format_observable_contract_summary(summary)


@mcp.tool()
def elf_sample_decks_cross_validation(family: str = "", level: str = "") -> str:
    """
    Audit cross-validation coverage and gaps for the 1360 public sample decks.

    Use this before publishing or before claiming that a sample family is
    cross-validated. The audit reports independent NGSolve cross-check coverage,
    gold dual-invariant coverage, silver proxy-energy coverage, gap status, and
    silver-to-gold upgrade candidates.

    Args:
        family: Optional family substring such as "motor", "numeric",
            "transformer", "wpt", or "permanent_magnet".
        level: Optional exact validation level, e.g.
            "ngsolve_proxy_energy" or "ngsolve_numeric_invariant".

    Returns:
        Markdown cross-validation audit with gates, method counts, gaps,
        selected families, upgrade candidates, and public-use limitations.
    """
    summary = build_cross_validation_summary(
        family=family or None,
        level=level or None,
    )
    return format_cross_validation_summary(summary)


@mcp.tool()
def elf_motor_dual_solver_review_packet(
    family: str = "application/motor/ipm_interior_pm_10",
    observable: str = "torque",
    limit: int = 3,
) -> str:
    """Build a public-safe source-deck packet for two independent motor lanes.

    The packet selects public input decks and records the comparison contract;
    it contains no licensed solver output or benchmark values.
    """

    limit = max(1, min(int(limit), 10))
    cards = build_sample_deck_cards(limit=limit, family=family or None)
    selected = [
        {
            "family": card.get("family", ""),
            "case": card.get("case", ""),
            "title": card.get("title", ""),
            "mai_path": card.get("mai_path", ""),
            "tags": card.get("tags", []),
            "validation_level": card.get("validation_level", ""),
        }
        for card in cards
    ]
    packet = {
        "schema_version": "motor-source-deck-review-packet/v2",
        "family_filter": family,
        "observable_id": str(observable or "").strip(),
        "selected_decks": selected,
        "required_lanes": ["ngsolve_age"],
        "required_result_fields": [
            "observable_id",
            "observable_unit",
            "coordinate_frame",
            "sign_convention",
            "solver_version",
            "run_date_utc",
            "timing_breakdown_s",
        ],
        "acceptance_rule": "both required lanes must be solver-validated for the same observable before MCP learning",
        "publication_boundary": "public input-deck metadata and comparison contract only; no solver outputs or benchmark values",
        "status": "ready" if selected and str(observable or "").strip() else "needs_attention",
    }
    return json.dumps(packet, ensure_ascii=False, indent=2)


@mcp.tool()
def elf_sample_decks_duplicates(family: str = "", max_groups: PageSize = 12) -> str:
    """
    Audit exact duplicates and intentional deck reuse in the public sample corpus.

    Use this before deleting examples. Exact `.mai` + `.meg` duplicate pairs are
    the only automatic deletion candidates. Single-file reuse is reported as an
    MCP display/collapse candidate because it usually means one control pattern
    is swept across different geometry, or one geometry is swept across
    different controls, quantities, or validation intents.

    Args:
        family: Optional family substring such as "motor", "pm_square",
            "numeric", "srm", "wpt", or "transformer".
        max_groups: Maximum duplicate/reuse groups to show. Default 12. Max 50.

    Returns:
        Markdown audit with deletion recommendation, duplicate gates, exact
        duplicate groups, and single-file reuse groups.
    """
    summary = build_duplicate_audit(family=family or None, max_groups=max_groups)
    return format_duplicate_audit(summary, max_groups=max_groups)


@mcp.tool()
def elf_public_promotion(audience: str = "ja") -> str:
    """
    Return public-safe promotion copy for ELF-mcp-server.

    Args:
        audience: "ja" / "yano" for Japanese collaborator-facing copy, or
            "en" for English copy.

    Returns:
        Markdown promotion draft that mentions the 1360-case public corpus,
        representative routing, quality labels, and public boundary.
    """
    return format_public_promotion(audience)


@mcp.tool()
def elf_python_team28() -> str:
    """
    Return the Python-interface team28 seed manifest.

    team28 is a compact 28-case tour across 2-pole, 4-pole, 6-pole,
    8-pole, and cosine-remanence PM pickup families. Unlike the normal
    public `.mai`/`.meg` sample decks, team28 is intended for orchestration
    through the ELF Python interface, not normal ELF GUI/CLI deck execution.
    The listed public decks are seed/inspection material for that Python
    orchestration.

    Returns:
        Markdown compact cards for 28 Python-interface seed cases.
    """
    return format_team28_cards(build_team28_cards())


@mcp.tool()
def elf_python_interface_design(topic: str = "overview") -> str:
    """
    Return the public-safe ELF/MAGIC Python-interface design contract.

    The product-side Python implementation is treated as reference material,
    not a required dependency. The vendor DLL boundary is treated as immutable
    product territory. The public MCP/Python facade may still provide richer
    typed schemas, deck builders, validators, routers, and runner/result
    contracts for user-local ELF/MAGIC installations.

    Args:
        topic: "overview", "public_contract", "motor_api",
            "backend_protocol", "deck_generation", "validation",
            "mcp_routing", "vendor_proposal", or "roadmap".

    Returns:
        Markdown design note for a public Python facade and local backend
        protocol. It does not execute ELF/MAGIC or load product binaries.
    """
    return format_python_interface_design(build_python_interface_design(topic))


@mcp.tool()
def elf_python_api_manual(topic: str = "quickstart") -> str:
    """
    Return the LLM-oriented manual for the public Python facade API.

    This is the best first call when an agent needs to use the Python-facing
    ELF/MAGIC workflow. It summarizes policy, objects, call order, deck lint,
    `.meg` generation, local backend contracts, validation rules, and examples.

    Args:
        topic: "quickstart", "objects", "llm_call_order", "deck_lint",
            "meg_generation", "local_backend", "validation", "examples",
            or "all".

    Returns:
        Compact Markdown manual optimized for LLM clients.
    """
    return format_python_api_manual(build_python_api_manual(topic))
