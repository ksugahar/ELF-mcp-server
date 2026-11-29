"""Recipe, wiki and Python-reference tools."""

from typing import Literal
from .guards import MaxChars, TopK
from .runtime import mcp
from .help_access import get_help_file
from .sample_decks import route_sample_decks, format_sample_deck_routes
from .recipes import (
    list_recipes,
    search_recipes,
    get_recipe,
    format_recipe_index,
    format_search_results,
    format_recipe,
    plan_workflow,
)
from .wiki_access import list_wiki_pages, search_wiki, get_wiki_page
from .python_access import list_python_files, search_python, get_python_file


@mcp.tool()
def elf_recipe_index(tag: str = "", solver: str = "") -> str:
    """
    List public-safe workflow recipe cards.

    Recipes are decision cards for selecting ELF/MAGIC elements, PRE
    commands, SOL blocks, outputs, checks, and common pitfalls. They contain
    no solver outputs or machine-local validation paths.

    Args:
        tag: Optional tag filter, e.g. "motor", "flux-linkage",
             "maxwell-force", "eddy-current", "sinusoidal-ac".
        solver: Optional solver filter, currently mostly "MAGIC".

    Returns:
        Markdown index of recipe names. Drill down with ``elf_recipe_get``.
    """
    recipes = list_recipes(tag=tag or None, solver=solver or None)
    return format_recipe_index(recipes)


@mcp.tool()
def elf_recipe_search(query: str, top_k: TopK = 5, tag: str = "", solver: str = "") -> str:
    """
    Search public-safe workflow recipes by goal or keyword.

    Args:
        query: Goal or keywords, e.g. "back EMF pickup", "cogging torque",
               "current mutual flux", "MOMC frequency".
        top_k: Max recipes to return.
        tag: Optional tag filter.
        solver: Optional solver filter.

    Returns:
        Ranked recipe summaries with ``elf_recipe_get`` drilldown hints.
    """
    results = search_recipes(query, top_k=top_k, tag=tag or None, solver=solver or None)
    return format_search_results(results, query)


@mcp.tool()
def elf_recipe_get(name: str) -> str:
    """
    Get one public-safe workflow recipe by name.

    Args:
        name: Recipe name or unambiguous substring. Use
              ``elf_recipe_index`` or ``elf_recipe_search`` to discover
              names.

    Returns:
        Full recipe card with use cases, elements, PRE/SOL commands, outputs,
        checks, pitfalls, examples, and follow-up recipes.
    """
    recipe = get_recipe(name)
    if recipe is None:
        return f"No unique recipe named '{name}'. Try elf_recipe_index() or elf_recipe_search()."
    return format_recipe(recipe)


@mcp.tool()
def elf_plan_workflow(goal: str) -> str:
    """
    Propose a short ELF workflow plan from a natural-language goal.

    This is a recipe-level planner, not a solver. It chooses public-safe
    workflow cards and lists first checks and pitfalls.

    Args:
        goal: Natural-language target, e.g. "measure motor back EMF",
              "cogging torque sweep", "mutual inductance between coils".

    Returns:
        Markdown plan with recipe sequence and drilldown command.
    """
    plan = plan_workflow(goal)
    routes = route_sample_decks(goal, limit=3)
    return plan + "\n\n" + format_sample_deck_routes(routes, goal)


@mcp.tool()
def elf_help_get(path: str, max_chars: MaxChars = 30000) -> str:
    """
    Get full extracted text of a specific ELF600 help file.

    Args:
        path: Public summary identifier returned by ``elf_help_index`` or
              ``elf_help_search``.
        max_chars: Truncate output if longer (default 30000).

    Returns:
        File title + extracted text (HTML stripped, decoded from Shift_JIS).
    """
    result = get_help_file(path, max_chars=max_chars)
    if "error" in result:
        return f"Error reading '{path}': {result['error']}"
    head = f"# {result['path']}"
    if result["title"]:
        head += f"\n_title: {result['title']}_"
    head += f"\n_chars: {result['char_count']}_"
    if result["truncated"]:
        head += " (truncated)"
    return head + "\n\n" + result["text"]


# ============================================================
# Public link-summary compatibility tools
# ============================================================


@mcp.tool()
def elf_wiki_index() -> str:
    """
    List original public summaries and vendor links. Vendor page text is not bundled.

    Returns:
        Tab-separated: NAME<TAB>CHARS<TAB>URL per line.
    """
    pages = list_wiki_pages()
    lines = [f"{p['name']}\t{p['char_count']}\t{p['url']}" for p in pages]
    return f"# {len(pages)} public link summaries\n" + "\n".join(lines)


@mcp.tool()
def elf_wiki_search(query: str, top_k: TopK = 10) -> str:
    """
    Search original public link summaries.

    Multiple keywords (space-separated) require ALL to match (AND).

    Args:
        query: Keywords (e.g. "磁気モーメント法", "MRI 比較", "渦電流").
        top_k: Max results.

    Returns:
        Ranked snippets with page name, URL, and ~300-char excerpt.
    """
    results = search_wiki(query, top_k=top_k)
    if not results:
        return f"No matches for '{query}'"
    out = [f"# {len(results)} matches for '{query}'\n"]
    for i, r in enumerate(results, 1):
        out.append(f"## [{i}] {r['name']}  (score={r['score']})")
        out.append(f"_{r['url']}_")
        out.append(r["snippet"])
        out.append("")
    return "\n".join(out)


@mcp.tool()
def elf_wiki_get(name: str, max_chars: MaxChars = 30000) -> str:
    """
    Get one original public link summary.

    Args:
        name: Page name (e.g. "磁場解析", "解析手順の紹介(magic)",
              "有限要素法との違い", "磁気モーメント法", "FAQ").
              Substring match also works if unambiguous.
        max_chars: Truncate output if longer (default 30000).

    Returns:
        Page name + URL + extracted text.
    """
    result = get_wiki_page(name, max_chars=max_chars)
    if "error" in result:
        return f"Error reading '{name}': {result['error']}"
    head = f"# {result['name']}\n_url: {result['url']}_"
    if result["title"]:
        head += f"\n_title: {result['title']}_"
    head += f"\n_chars: {result['char_count']}_"
    if result["truncated"]:
        head += " (truncated)"
    return head + "\n\n" + result["text"]


# ============================================================
# Public Python-facade compatibility tools
# ============================================================


@mcp.tool()
def elf_python_index(ext: str = "") -> str:
    """
    List public Python-facade contract summaries. Vendor wrapper source,
    configuration files, error tables, helper scripts, and binaries are not bundled.

    Args:
        ext: Filter by extension ("py", "cfg", "def", "txt", "bat"). Empty = all.

    Returns:
        Tab-separated: PATH<TAB>EXT<TAB>CHARS per line.
    """
    files = list_python_files(ext=ext or None)
    if not files:
        return f"No files match ext='{ext}'."
    lines = [f"{f['path']}\t{f['ext']}\t{f['char_count']}" for f in files]
    header = f"# {len(files)} facade-contract summaries" + (f" (ext={ext})" if ext else " total")
    return header + "\n" + "\n".join(lines)


@mcp.tool()
def elf_python_search(query: str, top_k: TopK = 10, ext: str = "") -> str:
    """
    Search public Python-facade contract summaries.

    Args:
        query: Keywords (e.g. "GET_FIEL", "SET_AMP1", "MAGIC.cfg",
               "ELF-Q103", "MOMC").
        top_k: Max results.
        ext: Restrict to "py" / "cfg" / "def" / "txt" / "bat".

    Returns:
        Ranked snippets with file path and ~350-char excerpt.
    """
    results = search_python(query, top_k=top_k, ext=ext or None)
    if not results:
        return f"No matches for '{query}'"
    out = [f"# {len(results)} matches for '{query}'\n"]
    for i, r in enumerate(results, 1):
        out.append(f"## [{i}] {r['path']}  (.{r['ext']}, score={r['score']})")
        out.append(r["snippet"])
        out.append("")
    return "\n".join(out)


@mcp.tool()
def elf_python_get(path: str, max_chars: MaxChars = 30000) -> str:
    """
    Get one public facade-contract summary.

    Args:
        path: Public facade-contract identifier returned by ``elf_python_index``.
        max_chars: Truncate output if longer (default 30000).

    Returns:
        File text (UTF-8 / Shift_JIS auto-decoded).
    """
    result = get_python_file(path, max_chars=max_chars)
    if "error" in result:
        return f"Error reading '{path}': {result['error']}"
    head = f"# {result['path']}  (.{result['ext']})"
    head += f"\n_chars: {result['char_count']}_"
    if result["truncated"]:
        head += " (truncated)"
    return head + "\n\n" + result["text"]


# ============================================================
# MCP Prompts
# ============================================================


@mcp.prompt(title="New ELF Analysis")
def new_elf_analysis(
    geometry: str,
    solver: Literal["MAGIC", "ELFIN", "BEAM"] = "MAGIC",
) -> str:
    """Set up a new ELF analysis."""
    solver = solver.upper()
    if solver == "MAGIC":
        return (
            f"Set up a MAGIC magnetostatic analysis for: {geometry}\n\n"
            "Workflow:\n"
            "1. Create .mei mesh script (MODEL MAGIC T/K/R)\n"
            "2. Define coils (MCL), iron (MWL/MMB), magnets (HBRM)\n"
            "3. Add evaluation contour (MCO) after SPACE\n"
            "4. Run IEmesh to generate .meg\n"
            "5. Create .mai: USE MAGIC 3.50, PRE block (B-H, coils), SOL MOME\n"
            "6. Add SOL FIEL, SOL FORC/FORT as needed\n"
        )
    elif solver == "ELFIN":
        return (
            f"Set up an ELFIN electrostatic analysis for: {geometry}\n\n"
            "Workflow:\n"
            "1. Create .mei mesh script (MODEL ELFIN T/K/R)\n"
            "2. Define conductors (ESC), dielectric regions, and potentials\n"
            "3. Add evaluation contour (ECO) after SPACE\n"
            "4. Run IEmesh to generate .meg\n"
            "5. Create .mai: USE ELFIN 3.50, PRE block (VOL1, EDSC), SOL MOME\n"
            "6. Add SOL FIEL for field computation\n"
        )
    elif solver == "BEAM":
        return (
            f"Set up a BEAM particle tracking analysis for: {geometry}\n\n"
            "Workflow:\n"
            "1. Compute EM fields with MAGIC or ELFIN first\n"
            "2. Create .mei mesh script (MODEL BEAM T/K/R)\n"
            "3. Define beam source nodes\n"
            "4. Create .mai: USE BEAM 3.50, PRE (CHAR, MASS, VOLB, FILE)\n"
            "5. SOL BEAM for tracking\n"
        )
    raise ValueError("solver must be one of MAGIC, ELFIN, or BEAM")


# ============================================================
# Entry point
# ============================================================
