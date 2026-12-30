"""The guide a client reads first, plus the MCP resources and prompt."""
from __future__ import annotations

import re
from typing import Any, Literal

from .elf_knowledge import get_elf_documentation, list_curated_topics
from .search_terms import in_english, rank


CORE = """\
# ELF/MAGIC MCP guide

## How to work
1. `elf_detect` - is the product installed here, and which solvers are available.
2. `elf_inspect` - guide sections, public sample decks, summaries and recipes.
3. Write the `.mai` (and `.mei`) with your own file tools, in a work directory - or describe the
   case by physical intent (guide section `case_description`) and let `elf_build_mesh(case=...)`
   write both.
4. `elf_build_mesh` - compile `.mei` with IEmesh (the standard route) or write `.meg` directly.
5. `elf_check_case` - before every run: input pairing and deck lint.
6. `elf_run_case` - solve with the installed product (needs explicit confirmation);
   `workflow="torque_sweep"` solves once per rotor angle and returns the torque,
   `workflow="static"` returns force and inductance at one position.
   If the reply is `submitted`, the solve went to a job queue: keep the `run_id` and call again
   with it until the status is no longer `pending`.
7. `elf_read_results` - normalized observables (reading files needs `ELF_MCP_RUN_ROOT`, a folder above
   your work directories, in the server environment before it starts); `elf_check_contract` - result consistency.

Batch independent lookups in one `elf_inspect` call. Start from a goal in Japanese or English with
`{"kind": "route", "goal": ...}`; search these sections with `{"kind": "search", "source": "guide", "query": ...}`.

## Rules that cause silent errors
- A coil's current passes through each coil element's cross section. If one coil side is
  split into n equal parallel elements, give AMP1 = I/n and divide the summed FLUM by n.
- The coil element's node order sets the physical current direction. State the intended
  direction when writing `.meg` and check the reported one.
- `THIN <MID> <thickness>` takes metres, not model units.
- MAGIC 3-D solids are hexahedra and wedges; tetrahedra and pyramids are rejected.
- 2-D decks need nodes exactly in the model plane (K: z=0, R: y=0).
- Thin back iron needs a saturating B-H curve; a constant permeability can drift with mesh.
- A coil section's `COI1` NB1 NB2 divisions change the field integral: 8 8 and 1 1 gave torques up
  to 0.75 % apart on the test motor.
- Report the solver's warnings before interpreting any number.

## Boundary
The package ships original summaries and public input decks. It never ships product
binaries or solver outputs; run results stay in your local directory.
"""

CASE_DESCRIPTION = """\
# Neutral case description (schema `elf.case-ir.v0`)

A JSON object by physical intent; `elf_build_mesh(case=...)` turns it into `.mei` and `.mai`.
Lengths are in `length_unit_m` (0.001 = mm), angles in degrees. Unknown keys are errors.

- `materials`: name -> `{"kind": "linear", "mu_r"}` or `{"kind": "permanent_magnet", "br_T", "mu_r_recoil"}`.
- `parts` (in order; material ids are assigned 1, 2, ...; one for each part):
  `name`, `role` (iron | magnet | coil | stress_surface), `material` (iron, magnet), `shape`,
  optional `pattern` {count, angle_deg} (rotational copy about z), `magnet_direction`
  (radial_out | radial_in), `phase` (A | B | C) and `turns` (coil).
  Optional for a coil: `section_divisions` [n1, n2], default [8, 8], the subdivision of the coil section
  in the field and flux integrals. It sets the cost of `flux_linkage`, often the slowest part of a sweep:
  on the example motor [4, 4] read flux 3.4 times faster, with flux linkage within 0.8 % and torque
  within 0.1 % of [8, 8]. Explore with [4, 4] and compute final values with [8, 8].
- shapes: `cylinder` {radius, height, divisions[3]}; `sector` {r_inner, r_outer, angle_start_deg,
  angle_end_deg, height, divisions[3]}; `tooth_coil` {center_radius, angle_deg, inner_tangential,
  inner_axial, radial_thickness, band_thickness, corner, divisions[1]} (a closed ring around a tooth);
  `closed_cylinder_surface` {radius, half_height, divisions {around, axial, caps_radial}} (the MCM
  stress surface in the air gap, outward normals).
- `motion`: {axis "z", origin, moving_parts}; `excitation`: three_phase_synchronous {amp_A,
  pole_pairs, phase_deg, sequence 1 | -1}; `analysis`: torque_sweep {angles_deg {start_deg,
  stop_deg, step_deg}, stress_part, component}.

The reply of `elf_build_mesh` has the material id per part and the `sweep` request for
`elf_run_case(workflow="torque_sweep")`. Find the current phase that maximizes the mean torque with a
short sweep first, and check the phase sequence: the wrong one gives a mean near zero.
"""

_OWN_SECTIONS = {"case_description": ("Neutral case description and the torque sweep it feeds.", CASE_DESCRIPTION)}

_EXTRA_SECTIONS = {
    "local_definitions": "User-local material and particle definitions.",
    "python_client": "Using the ElfClient Python API.",
    "room_runner": "Reusing the matrix across rotation steps.",
    "analysis_methods": "Which analysis method fits which problem.",
}


def sections() -> dict[str, str]:
    """Return section IDs and one-line descriptions."""
    return {**dict(list_curated_topics()), **_EXTRA_SECTIONS, **{k: v[0] for k, v in _OWN_SECTIONS.items()}}


def guide_text(section: str = "") -> str:
    """Return the core guide with its index, or one section."""
    if not section:
        index = "\n".join(f"- `{key}` - {text}" for key, text in sorted(sections().items()))
        return f"{CORE}\n## Sections\n{index}\n"
    if section not in sections():
        raise ValueError(f"unknown guide section {section!r}; available: {', '.join(sorted(sections()))}")
    if section in _OWN_SECTIONS:
        return _OWN_SECTIONS[section][1]
    return get_elf_documentation(section)


def search_guide(query: str, top_k: int = 10) -> list[dict[str, Any]]:
    """Search the guide sections; read one with {"kind": "guide", "section": id}."""
    texts = {key: guide_text(key) for key in sections() if key != "local_definitions"}
    about = sections()
    return [
        {"path": hit.key, "title": about[hit.key], "score": hit.score, "missing": list(hit.missing)}
        for hit in rank(query, ((key, f"{key.replace('_', ' ')} {about[key]}".lower(), text.lower())
                                for key, text in texts.items()))
    ][:top_k]


# What the tools return themselves, for goals that name a quantity: (terms, answer, guide section).
_QUANTITIES = (
    (("torque", "cogging"), "Torque against rotor angle: elf_run_case(workflow=\"torque_sweep\") returns it from a closed "
     "MCM surface; the starter for a motor is ready to run.", "analysis_methods"),
    (("flux-linkage", "flux linkage", "back-emf", "back emf", "induced voltage"),
     "Flux linkage and induced voltage against angle: elf_run_case(workflow=\"torque_sweep\") with sweep.flux_linkage "
     "and speed_rpm.", "analysis_methods"),
    (("force",), "Force: elf_run_case(workflow=\"static\", evaluate={\"stress_mids\": [...]}) returns it from a closed MCM "
     "surface in the air around the body; the starter for an electromagnet has one.", "force_methods"),
    (("inductance",), "Inductance: elf_run_case(workflow=\"static\", evaluate={\"inductance\": [{\"mid\": ..., \"amp\": ...}]}) "
     "returns the matrix of the listed coils.", "inductance"),
    (("loss",), "Loss: no workflow returns it yet. Prepare the SOL MOMC deck here (guide section sinusoidal) and run it in "
     "the ELF product.", "sinusoidal"),
    (("field",), "Field: elf_run_case(workflow=\"mome_fiel\") evaluates SOL FIEL; summarize the .mag with "
     "elf_read_results.", ""),
)


_ELECTROSTATIC = (
    "Electrostatic field: elf_run_case(solver=\"ELFIN\", workflow=\"mome_fiel\") evaluates SOL FIEL; summarize the .mag "
    "with elf_read_results. Capacitance and electrostatic force are not returned; get them in the ELF product."
)


def plan_quantities(goal: str) -> dict[str, list[str]]:
    """How each quantity named in the goal is obtained with these tools, and the sections to read."""
    text = in_english(goal).lower()
    if re.search(r"electrostatic|elfin|capacit", text) and "motor" not in text:
        named = [(_ELECTROSTATIC, "elfin")]
    else:
        named = [(answer, section) for terms, answer, section in _QUANTITIES
                 if any(re.search(rf"(?<![a-z]){term}", text) for term in terms)]
    ids = [section for _, section in named if section] + [hit["path"] for hit in search_guide(goal, top_k=3)]
    return {"how_to_get": [answer for answer, _ in named], "guide_sections": list(dict.fromkeys(ids))[:4]}


def register_guide(mcp: Any) -> None:
    """Register the guide resources and the analysis prompt."""

    @mcp.resource("elf://guide", name="elf_guide", title="ELF guide", mime_type="text/markdown")
    def guide_resource() -> str:
        return guide_text()

    @mcp.resource("elf://guide/{section}", name="elf_guide_section", title="ELF guide section",
                  mime_type="text/markdown")
    def section_resource(section: str) -> str:
        return guide_text(section)

    @mcp.prompt()
    def new_elf_analysis(geometry: str, solver: Literal["MAGIC", "ELFIN", "BEAM"] = "MAGIC") -> str:
        """Set up a new ELF analysis."""
        steps = {
            "MAGIC": "define coils (MCL), iron and magnets; evaluation contour (MCO) after SPACE",
            "ELFIN": "define conductors (ESC), dielectrics and potentials; contour (ECO) after SPACE",
            "BEAM": "solve the fields with MAGIC or ELFIN first, then define the beam source nodes",
        }
        name = solver.upper()
        if name not in steps:
            raise ValueError("solver must be one of MAGIC, ELFIN, or BEAM")
        if name == "BEAM":
            last = ("write the .mai and run it in the ELF product itself: these tools check and solve\n"
                    "MAGIC and ELFIN cases only.\n")
        else:
            last = "write the .mai, run elf_check_case, and only then elf_run_case.\n"
        return (
            f"Set up a {name} analysis for: {geometry}\n\n"
            "First read the guide: elf_inspect(queries=[{\"kind\": \"guide\"}]).\n"
            f"Then write the .mei mesh script ({steps[name]}), compile it with elf_build_mesh,\n"
            f"{last}"
        )
