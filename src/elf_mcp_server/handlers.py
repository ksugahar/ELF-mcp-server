"""
ELF MCP tool handlers and compatibility self-test

Provides documentation and knowledge for the ELF600 electromagnetic field
analysis suite (MAGIC / ELFIN / BEAM solvers) — file formats, commands,
element types, solver options, and mesh scripting.

Topics:
- .mai file format (analysis/solver control input)
- .mei file format (mesh generation script)
- .meg file format (compiled mesh data)
- MAGIC solver (magnetostatic BEM)
- ELFIN solver (electrostatic BEM)
- BEAM solver (charged particle tracking)
- Element type naming convention
- B-H curve specification
- IPM motor analysis
- Inductance computation (LscLl)
- Magnetization / demagnetization

Usage:
    elf-mcp-server              # Start MCP server (stdio transport)
    elf-mcp-server --selftest   # Run self-test
"""

import json
import re
import sys
from typing import Literal

from . import __version__
from .case_dispatch import add_case_dispatch_tools, hide_legacy_case_tools
from .guards import (
    MaxChars,
    LocalDirectoryPath,
    NonNegativeFloat,
    OptionalProductHome,
    PageOffset,
    PageSize,
    PositiveFloat,
    ProductCaseName,
    ProductRecordWidth,
    ProductTimeout,
    TopK,
    bounded_int,
    page,
)
from .learning_quality import build_balanced_learning_profile
from .mcp_contract import (
    apply_tool_contract,
    build_runtime_contract,
    get_client_connection_state,
)
from .mcp_resources import register_resources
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
from .v44_identity import validate_source_identity
from .v62_identity import validate_source_v62_identity
from .rotating_conductor_contract import rotating_conductor_periodic_contract_gate
from .magnetization_group_contract import magnetization_group_handoff_contract_gate
from .two_winding_frequency_contract import two_winding_frequency_contract_gate
from .conductive_shield_frequency_contract import conductive_shield_frequency_contract_gate
from .beam_trajectory_contract import beam_trajectory_run_contract_gate
from .charged_particle_replay_contract import charged_particle_replay_contract_gate
from .corpus_replay_contract import corpus_replay_contract_gate
from .electrostatic_replay_contract import electrostatic_replay_contract_gate
from .age_torque_replay_contract import age_torque_replay_contract_gate
from .hysteresis_harmonic_replay_contract import hysteresis_harmonic_replay_contract_gate
from .project_feature_inventory_contract import project_feature_inventory_contract_gate
from .nonlinear_magnetic_conductor_contract import (
    nonlinear_magnetic_conductor_validation_gate,
)

from .elf_knowledge import get_elf_documentation
from .help_access import list_help_files, search_help, get_help_file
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
from .python_interface_design import (
    build_python_interface_design,
    format_python_interface_design,
)
from .python_api_manual import build_python_api_manual, format_python_api_manual
from .python_facade import (
    build_2d_motor_template,
    build_meg_generation_plan,
    build_induction_motor_slip_sweep_plan,
    build_motor_design_agent_handoff,
    build_motor_design_plan,
    build_motor_demag_margin_plan,
    build_motor_drive_cycle_plan,
    build_motor_dq_axis_map_plan,
    build_motor_efficiency_map_plan,
    build_motor_efficiency_map_from_results,
    build_motor_airgap_harmonics_nvh_plan,
    build_motor_cogging_ripple_plan,
    build_motor_feasibility_study,
    build_motor_loss_model_contract,
    build_motor_manufacturing_tolerance_plan,
    build_motor_market_brief,
    build_motor_material_variation_plan,
    build_motor_mtpa_search_plan,
    build_motor_ngsolve_result_crosscheck,
    build_motor_observable_contract,
    build_motor_operating_point_run_queue,
    build_motor_optimization_study_plan,
    build_motor_optimization_loop,
    build_motor_inverter_pwm_harmonic_plan,
    build_motor_saturation_inductance_map_plan,
    build_motor_rotor_stress_retention_plan,
    build_motor_spec_template,
    build_motor_sweep_matrix,
    build_motor_topology_parameter_plan,
    build_motor_torque_speed_envelope,
    build_motor_thermal_network_plan,
    build_motor_validation_scorecard,
    build_motor_voltage_field_weakening_plan,
    build_motor_winding_layout_plan,
    build_motor_drawing_bom_handoff,
    build_reluctance_motor_design_plan,
    build_run_request_contract,
    parse_run_result_payload,
    parse_run_result_path,
    format_deck_lint,
    format_pm_demag_step_lint,
    format_2d_motor_template,
    format_induction_motor_slip_sweep_plan,
    format_meg_generation_plan,
    format_motor_drawing_bom_handoff,
    format_motor_design_agent_handoff,
    format_motor_demag_margin_plan,
    format_motor_design_plan,
    format_motor_drive_cycle_plan,
    format_motor_dq_axis_map_plan,
    format_motor_efficiency_map_plan,
    format_motor_efficiency_map_result,
    format_motor_airgap_harmonics_nvh_plan,
    format_motor_cogging_ripple_plan,
    format_motor_feasibility_study,
    format_motor_loss_model_contract,
    format_motor_manufacturing_tolerance_plan,
    format_motor_market_brief,
    format_motor_material_variation_plan,
    format_motor_mtpa_search_plan,
    format_motor_ngsolve_result_crosscheck,
    format_motor_observable_contract,
    format_motor_operating_point_run_queue,
    format_motor_optimization_study_plan,
    format_motor_optimization_loop,
    format_motor_inverter_pwm_harmonic_plan,
    format_motor_saturation_inductance_map_plan,
    format_motor_rotor_stress_retention_plan,
    format_motor_topology_parameter_plan,
    format_motor_winding_layout_plan,
    format_reluctance_motor_design_plan,
    format_motor_spec_lint,
    format_motor_sweep_matrix,
    format_motor_torque_speed_envelope,
    format_motor_thermal_network_plan,
    format_motor_validation_scorecard,
    format_motor_voltage_field_weakening_plan,
    format_python_api_schema,
    format_run_request_contract,
    format_run_result_parse,
    format_run_result_path_parse,
    lint_mai_text,
    lint_pm_demag_step_contract,
    python_api_schema,
    validate_motor_spec_dict,
)
from .ngsolve_multiphysics import (
    build_ngsolve_validation_plan,
    build_ngsolve_validation_script,
    build_ngsolve_validation_spec,
    format_ngsolve_validation_plan,
    format_ngsolve_validation_script,
)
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

# Importing these modules registers their tools; the order is the public tool order.
from .handlers_core import (
    _RELATED_PUBLIC_PACKAGES,
    _STRUCTURED_GATES,
    _TOOL_CATALOG,
    _catalog_rows,
    elf_agentic_profile,
    elf_catalog_page,
    elf_contract_gate,
    elf_overview,
    elf_product_case_check,
    elf_product_detect,
    elf_product_run,
    elf_read,
    elf_search,
)
from .handlers_knowledge import (
    elf_examples_get,
    elf_examples_index,
    elf_examples_playbook,
    elf_examples_search,
    elf_help_index,
    elf_help_search,
    elf_local_simulation_handoff,
    elf_mcp_readiness,
    elf_motor_dual_solver_review_packet,
    elf_motor_hybrid_router,
    elf_motor_mmm_quick_check,
    elf_motor_readiness,
    elf_public_promotion,
    elf_python_api_manual,
    elf_python_interface_design,
    elf_python_team28,
    elf_sample_decks_cross_validation,
    elf_sample_decks_duplicates,
    elf_sample_decks_get,
    elf_sample_decks_index,
    elf_sample_decks_observable_contracts,
    elf_sample_decks_physics,
    elf_sample_decks_playbook,
    elf_sample_decks_quality,
    elf_sample_decks_representatives,
    elf_sample_decks_route,
    elf_sample_decks_search,
    elf_sample_decks_validation,
    elf_sample_decks_validation_matrix,
    elf_usage,
)
from .handlers_motor import (
    _parse_observables,
    elf_python_2d_motor_template,
    elf_python_api_schema,
    elf_python_deck_lint,
    elf_python_induction_slip_sweep_plan,
    elf_python_meg_generation_plan,
    elf_python_motor_airgap_harmonics_nvh_plan,
    elf_python_motor_cogging_ripple_plan,
    elf_python_motor_demag_margin_plan,
    elf_python_motor_design_agent_handoff,
    elf_python_motor_design_plan,
    elf_python_motor_dq_axis_map_plan,
    elf_python_motor_drawing_bom_handoff,
    elf_python_motor_drive_cycle_plan,
    elf_python_motor_efficiency_map_from_results,
    elf_python_motor_efficiency_map_plan,
    elf_python_motor_feasibility_study,
    elf_python_motor_inverter_pwm_harmonic_plan,
    elf_python_motor_loss_model_contract,
    elf_python_motor_manufacturing_tolerance_plan,
    elf_python_motor_market_brief,
    elf_python_motor_material_variation_plan,
    elf_python_motor_mtpa_search_plan,
    elf_python_motor_ngsolve_result_crosscheck,
    elf_python_motor_observable_contract,
    elf_python_motor_operating_point_run_queue,
    elf_python_motor_optimization_loop,
    elf_python_motor_optimization_study_plan,
    elf_python_motor_rotor_stress_retention_plan,
    elf_python_motor_saturation_inductance_map_plan,
    elf_python_motor_spec_lint,
    elf_python_motor_sweep_matrix,
    elf_python_motor_thermal_network_plan,
    elf_python_motor_topology_parameter_plan,
    elf_python_motor_torque_speed_envelope,
    elf_python_motor_validation_scorecard,
    elf_python_motor_voltage_field_weakening_plan,
    elf_python_motor_winding_layout_plan,
    elf_python_ngsolve_validation_plan,
    elf_python_ngsolve_validation_script,
    elf_python_pm_demag_step_lint,
    elf_python_reluctance_motor_design_plan,
    elf_python_run_contract,
    elf_python_run_result_parse,
    elf_python_run_result_parse_path,
)
from .handlers_gates import (
    elf_age_torque_replay_contract_gate,
    elf_beam_trajectory_run_contract_gate,
    elf_charged_particle_replay_contract_gate,
    elf_complex_field_run_contract_gate,
    elf_conductive_shield_frequency_contract_gate,
    elf_demagnetization_run_contract_gate,
    elf_electrostatic_replay_contract_gate,
    elf_emfm_star_power_balance_gate,
    elf_flux_linkage_inductance_contract_gate,
    elf_force_method_profile_contract_gate,
    elf_force_pair_run_contract_gate,
    elf_history_harmonic_replay_contract_gate,
    elf_hysteresis_harmonic_replay_contract_gate,
    elf_ipm_two_run_ldlq_contract_gate,
    elf_leakage_inductance_contract_gate,
    elf_magnet_model_producer_contract_gate,
    elf_magnetization_group_handoff_contract_gate,
    elf_material_force_contrast_contract_gate,
    elf_mesh_solver_pipeline_gate,
    elf_momc_force_triplet_contract_gate,
    elf_nonlinear_magnetic_conductor_validation_gate,
    elf_product_corpus_replay_contract_gate,
    elf_project_feature_inventory_contract_gate,
    elf_python_phase_flux_run_contract_gate,
    elf_rotating_conductor_periodic_contract_gate,
    elf_source_off_relaxation_contract_gate,
    elf_transient_induced_current_contract_gate,
    elf_two_winding_frequency_contract_gate,
)
from .handlers_reference import (
    elf_help_get,
    elf_plan_workflow,
    elf_python_get,
    elf_python_index,
    elf_python_search,
    elf_recipe_get,
    elf_recipe_index,
    elf_recipe_search,
    elf_wiki_get,
    elf_wiki_index,
    elf_wiki_search,
    new_elf_analysis,
)
from .selftest import run_selftest


def _use_utf8_stdout() -> None:
    """Force stdout/stderr to UTF-8 (cp932 Japanese consoles can't encode em-dashes etc).

    No-op if the streams don't expose ``reconfigure``. Never raises.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass


register_resources(mcp)


@mcp.tool(
    name="elf_iemesh_compile",
    title="ELF IEmesh Compile",
)
def elf_iemesh_compile(
    mei_text: str,
    work_dir: str,
    case_name: str = "case",
    product_home: str = "",
) -> str:
    """Write <case_name>.mei and compile <case_name>.meg via local mesh750.exe."""
    from .python_client import ElfClient

    res = ElfClient(product_home=product_home).compile_iemesh(
        mei_text=mei_text,
        work_dir=work_dir,
        case_name=case_name,
    )
    payload = {**res, "meg_path": str(res["meg_path"]) if res.get("meg_path") else None}
    return json.dumps(payload, ensure_ascii=False)


@mcp.tool(
    name="elf_meg_write",
    title="ELF MEG Write",
)
def elf_meg_write(
    nodes: dict[str, list[float]],
    blocks: list[dict],
    dim: str = "T",
    out_path: str = "",
    scale: float = 0.001,
    symmetry: list[str] | None = None,
    space_nodes: list[list[float]] | None = None,
    overwrite: bool = False,
    coil_axes: dict[str, object] | None = None,
    orient_coils: bool = False,
) -> str:
    """Write an ELF/MAGIC .meg deck from a neutral mesh (pure Python, no Cubit).

    nodes: {"<id>": [x, y, z]}. blocks: [{"prefix": "MMB", "shape": "hex8",
    "connectivity": [[...]], "group_id": 1}]; shapes line2 tri3 quad4 tet4
    wedge6 hex8 pyramid5 (pyramid becomes a degenerate 8-node hex in 3D).
    dim: T (3D), K (2D, z=0), R (axisymmetric, y=0, XZ plane). Without
    out_path nothing is written and only a summary is returned. An existing
    file is never replaced unless overwrite is true.
    MCL8T coils: the positive current flows node 1 -> node 5, so the node
    order is the current direction. coil_axes {"<MID>": [x, y, z]} states the
    required direction (a mismatch is an error, or with orient_coils the nodes
    are rotated to it); the result lists each coil MID's actual direction.
    A ring coil's turns need a direction per element: {"<MID>": {"circulate":
    {"axis": "+z", "center": [x, y, z]}}} means counter-clockwise about that axis.
    """
    from . import meg_writer as mw

    try:
        mesh = mw.blocks_to_mesh(
            {int(k): v for k, v in nodes.items()},
            [
                mw.MegBlock(
                    str(b["prefix"]).upper(),
                    str(b["shape"]),
                    b["connectivity"],
                    int(b.get("group_id", 1)),
                )
                for b in blocks
            ],
            dim.upper(),
            scale=scale,
            symmetry=symmetry or (),
            space_nodes=space_nodes or (),
        )
        axes = {int(k): (v if isinstance(v, (dict, str)) else tuple(v)) for k, v in (coil_axes or {}).items()}
        if axes and orient_coils:
            mesh = mw.orient_coil_current(mesh, axes)
        coils = mw.check_coil_directions(mesh, axes)
        written = None
        if out_path:
            if not out_path.lower().endswith(".meg"):
                raise mw.MegError("out_path must end with .meg")
            written = str(mw.write_meg(mesh, out_path, overwrite=overwrite))
    except (mw.MegError, KeyError, TypeError, ValueError) as exc:
        return json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"},
                          ensure_ascii=False)
    return json.dumps({
        "ok": True,
        "dim": mesh.dim,
        "nodes": len(mesh.nodes),
        "elements": len(mesh.elements),
        "space_nodes": len(mesh.space_nodes),
        "labels": sorted({e.label for e in mesh.elements}),
        "coil_directions": {str(m): r for m, r in coils.items()},
        "written": written,
    }, ensure_ascii=False)


@mcp.tool(
    name="elf_suggest_example",
    title="ELF Suggest .mei/.mai Example",
)
def elf_suggest_example(goal: str) -> str:
    """Suggest a starter .mei/.mai template pair that requires case-specific setup before running."""
    from .python_client import suggest_mei_mai_example

    return json.dumps(suggest_mei_mai_example(goal), ensure_ascii=False)


_hidden_case_tools = add_case_dispatch_tools(mcp)

apply_tool_contract(mcp, server_name="elf-mcp-server", version=__version__)

hide_legacy_case_tools(mcp, _hidden_case_tools)


def main():
    if "--selftest" in sys.argv:
        _use_utf8_stdout()
        run_selftest()
        return

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
