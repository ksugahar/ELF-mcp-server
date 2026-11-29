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
    ("elf_python_api_schema / motor_spec_lint / deck_lint / pm_demag_step_lint / run_contract / "
     "meg_generation_plan / 2d_motor_template",
                            "Typed public Python facade: MotorSpec schema, "
                            "deck lint, PM demag step lint, local backend contract, MEG "
                            "generation routing across Cubit, Netgen 2D, "
                            "and constrained LLM 2D motor templates"),
    ("elf_python_motor_design_plan / motor_sweep_matrix / motor_observable_contract",
                            "Motor-design API layer: design variables, "
                            "objectives, sweep/DOE rows, ELF observable "
                            "markers, parser keys, and validation targets"),
    ("elf_python_motor_efficiency_map_plan / motor_efficiency_map_from_results / "
     "loss_model_contract / "
     "torque_speed_envelope / induction_slip_sweep_plan",
                            "Motor-design API layer for efficiency maps, "
                            "numeric eta grids from parsed RunResults, "
                            "loss-term accounting, torque-speed envelopes, "
                            "and IM slip sweeps"),
    ("elf_python_motor_operating_point_run_queue / "
     "motor_inverter_pwm_harmonic_plan / "
     "motor_saturation_inductance_map_plan",
                            "Motor execution-planning API layer for concrete "
                            "operating-point run rows, inverter/PWM harmonic "
                            "loss and ripple screening, and saturated Ld/Lq "
                            "current maps"),
    ("elf_python_motor_dq_axis_map_plan / mtpa_search_plan / "
     "reluctance_design_plan",
                            "Motor-design API layer for Id/Iq maps, "
                            "PM-vs-reluctance torque decomposition, MTPA "
                            "searches, SynRM/PMa-SynRM saliency, and SRM "
                            "aligned/unaligned inductance planning"),
    ("elf_python_motor_winding_layout_plan / topology_parameter_plan / "
     "demag_margin_plan / drive_cycle_plan / optimization_study_plan",
                            "Motor-design API layer for phase-belt winding "
                            "layout, topology-specific geometry variables, "
                            "PM demagnetization margin screening, weighted "
                            "drive-cycle points, and constrained candidate "
                            "ranking"),
    ("elf_python_motor_voltage_field_weakening_plan / cogging_ripple_plan / "
     "airgap_harmonics_nvh_plan / thermal_network_plan / "
     "manufacturing_tolerance_plan / material_variation_plan / feasibility_study",
                            "Motor-design API layer for voltage/current "
                            "limits, field weakening, cogging and torque "
                            "ripple, air-gap harmonic NVH orders, reduced "
                            "thermal networks, manufacturing robustness, "
                            "material sensitivity, and feasibility gates"),
    ("elf_python_run_result_parse / run_result_parse_path / "
     "motor_optimization_loop / "
     "motor_ngsolve_result_crosscheck / motor_drawing_bom_handoff / "
     "motor_rotor_stress_retention_plan / motor_validation_scorecard",
                            "Closed-loop motor design API layer: normalize "
                            "local RunResult payloads or user-local result "
                            "files, rank candidates, "
                            "cross-check NGSolve runtime JSON, and prepare "
                            "rotor-stress, drawing/BOM, and validation "
                            "scorecard handoffs without exposing raw private "
                            "outputs"),
    ("elf_python_motor_market_brief / motor_design_agent_handoff",
                            "Spec-to-design-agent layer for robotics/drone "
                            "and servo markets: user spec intake, GUI-free "
                            "licensed-backend handoff, required NGSolve "
                            "NVH/thermal/stress routing, "
                            "drawing/BOM/prototype deliverables"),
    ("elf_python_ngsolve_validation_plan / validation_script",
                            "Executable open-validation implementation for "
                            "motor thermal, NVH, and mechanical stress checks: "
                            "builds NGSolve lane jobs and runnable Python "
                            "scripts from parsed observables and public specs"),
    ("elf_recipe_index / search / get / plan", "Public-safe workflow "
                                                "recipes for choosing ELF "
                                                "elements, PRE/SOL blocks, "
                                                "outputs, checks, and pitfalls"),
    ("elf_project_feature_inventory_contract_gate", "Metadata-only gate for a normalized whole-project feature inventory, route ownership, and digest identity"),
    ("elf_nonlinear_magnetic_conductor_validation_gate", "Metadata-only, observable-specific convergence gate for same-region nonlinear magnetic conductors"),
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
                "goal": "Route motor work across ELF deck, radia AGE validation, and MMM quick check",
                "call": "elf_motor_hybrid_router('IPM hairpin motor flux linkage and MTPA')",
            },
            {
                "goal": "Run a public-safe 2D MMM/BEM-like motor quick check",
                "call": "elf_motor_mmm_quick_check(motor_type='SPM')",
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
                "goal": "Build a numeric efficiency map from parsed RunResults",
                "call": "elf_python_motor_efficiency_map_from_results(result_payloads_json='<JSON list>')",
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
                "goal": "Prepare a public motor deck for independent AGE and VIM review lanes",
                "call": "elf_motor_dual_solver_review_packet()",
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
                "call": "elf_python_meg_generation_plan(goal='2D SPM motor cross-section', dimension='2d')",
            },
            {
                "goal": "Draft a constrained 2D motor geometry template before Netgen remeshing",
                "call": "elf_python_2d_motor_template(motor_type='spm', pole_pairs=4, stator_slots=48)",
            },
            {
                "goal": "Plan motor design variables, studies, observables, and validation gates",
                "call": "elf_python_motor_design_plan(goal='IPM torque density and Ld/Lq')",
            },
            {
                "goal": "Build a deterministic DOE/sweep matrix for motor design",
                "call": "elf_python_motor_sweep_matrix(motor_type='spm', objective='back_emf_target', budget=9)",
            },
            {
                "goal": "Build an Id/Iq map with PM and reluctance torque decomposition",
                "call": "elf_python_motor_dq_axis_map_plan(motor_type='ipm')",
            },
            {
                "goal": "Search MTPA current angle candidates",
                "call": "elf_python_motor_mtpa_search_plan(motor_type='ipm')",
            },
            {
                "goal": "Plan SynRM/PMa-SynRM/SRM reluctance motor design",
                "call": "elf_python_reluctance_motor_design_plan(motor_type='pm_assisted_synrm')",
            },
            {
                "goal": "Start an advanced motor model: BLDC, line-start PM, deep-bar IM, flux-switching, Vernier, transverse-flux, slotless, claw-pole, or commutator",
                "call": "elf_python_motor_design_plan(goal='six-step BLDC torque ripple')",
            },
            {
                "goal": "Build a phase-belt winding layout and winding-factor proxy",
                "call": "elf_python_motor_winding_layout_plan(stator_slots=48, pole_pairs=4)",
            },
            {
                "goal": "Choose topology-specific geometry variables and constraints",
                "call": "elf_python_motor_topology_parameter_plan(motor_type='ipm', rotor_topology='inner_rotor')",
            },
            {
                "goal": "Screen PM demagnetization margin before high-current field weakening",
                "call": "elf_python_motor_demag_margin_plan(motor_type='spm', temperature_c=120)",
            },
            {
                "goal": "Plan voltage limits and field-weakening operating points",
                "call": "elf_python_motor_voltage_field_weakening_plan(motor_type='ipm', dc_bus_v=48)",
            },
            {
                "goal": "Plan cogging torque and torque-ripple reduction",
                "call": "elf_python_motor_cogging_ripple_plan(stator_slots=48, pole_pairs=4)",
            },
            {
                "goal": "Route air-gap harmonics into NVH force-order validation",
                "call": "elf_python_motor_airgap_harmonics_nvh_plan(stator_slots=48, pole_pairs=4)",
            },
            {
                "goal": "Build a motor efficiency-map operating grid",
                "call": "elf_python_motor_efficiency_map_plan(motor_type='spm')",
            },
            {
                "goal": "Turn map axes into concrete local-run operating rows",
                "call": "elf_python_motor_operating_point_run_queue(motor_type='spm')",
            },
            {
                "goal": "Plan inverter/PWM harmonic rows for AC loss and ripple screening",
                "call": "elf_python_motor_inverter_pwm_harmonic_plan(motor_type='spm', switching_frequency_hz=20000)",
            },
            {
                "goal": "Plan saturated Ld/Lq maps over current amplitude and current angle",
                "call": "elf_python_motor_saturation_inductance_map_plan(motor_type='ipm')",
            },
            {
                "goal": "Attach weighted drive-cycle points to an efficiency map",
                "call": "elf_python_motor_drive_cycle_plan(target_market='robot_drone')",
            },
            {
                "goal": "Plan a constrained motor optimization study",
                "call": "elf_python_motor_optimization_study_plan(motor_type='spm', objective='cycle_efficiency')",
            },
            {
                "goal": "Build a reduced thermal network before NGSolve thermal validation",
                "call": "elf_python_motor_thermal_network_plan(total_loss_w=25)",
            },
            {
                "goal": "Plan manufacturing tolerance robustness studies",
                "call": "elf_python_motor_manufacturing_tolerance_plan(motor_type='spm', airgap_mm=0.8)",
            },
            {
                "goal": "Plan material sensitivity studies",
                "call": "elf_python_motor_material_variation_plan(motor_type='spm', focus='all')",
            },
            {
                "goal": "Build a feasibility gate for prototype or small-lot motor work",
                "call": "elf_python_motor_feasibility_study(goal='outer-rotor drone motor')",
            },
            {
                "goal": "Define motor loss terms for efficiency-map postprocessing",
                "call": "elf_python_motor_loss_model_contract(motor_type='spm')",
            },
            {
                "goal": "Clip map points with a torque-speed envelope",
                "call": "elf_python_motor_torque_speed_envelope(motor_type='spm')",
            },
            {
                "goal": "Plan an induction-motor slip sweep",
                "call": "elf_python_induction_slip_sweep_plan(pole_pairs=2, supply_frequency_hz=50)",
            },
            {
                "goal": "Map a motor study to ELF markers and RunResult parser keys",
                "call": "elf_python_motor_observable_contract(motor_type='ipm', study='dq_inductance')",
            },
            {
                "goal": "Normalize a local RunResult payload into parsed observables",
                "call": "elf_python_run_result_parse(payload='torque_nm=0.8\\nloss_w=12')",
            },
            {
                "goal": "Rank parsed candidate results and choose next optimization rows",
                "call": "elf_python_motor_optimization_loop(motor_type='spm', objective='cycle_efficiency')",
            },
            {
                "goal": "Cross-check local RunResult observables against NGSolve runtime JSON",
                "call": "elf_python_motor_ngsolve_result_crosscheck(run_result_payload='{}', ngsolve_result_payload='{}')",
            },
            {
                "goal": "Prepare drawing/BOM prototype handoff after validation labels",
                "call": "elf_python_motor_drawing_bom_handoff(motor_type='spm', validation_label='needs_local_run')",
            },
            {
                "goal": "Screen high-speed rotor stress and retention before prototype release",
                "call": "elf_python_motor_rotor_stress_retention_plan(motor_type='spm', max_speed_rpm=12000)",
            },
            {
                "goal": "Combine parsed results, NGSolve lanes, and handoff labels into a promotion scorecard",
                "call": "elf_python_motor_validation_scorecard(run_result_payload='{}', ngsolve_result_payload='{}')",
            },
            {
                "goal": "Build a robotics/drone SPM spec-intake brief",
                "call": "elf_python_motor_market_brief(target_market='robot_drone', motor_type='spm', rotor_topology='outer_rotor')",
            },
            {
                "goal": "Prepare a spec-to-design-agent handoff for users who do not operate analysis software",
                "call": "elf_python_motor_design_agent_handoff(goal='outer-rotor drone SPM motor', target_market='robot_drone')",
            },
            {
                "goal": "Build required NGSolve thermal/NVH/stress validation jobs",
                "call": "elf_python_ngsolve_validation_plan(goal='outer-rotor drone SPM motor')",
            },
            {
                "goal": "Generate a runnable NGSolve validation script",
                "call": "elf_python_ngsolve_validation_script(goal='outer-rotor drone SPM motor', lane='all')",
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
            "elf_mcp_readiness() for release-quality gates, "
            "elf_motor_readiness() for motor-specific coverage and validation gaps, "
            "elf_motor_hybrid_router('goal') for ELF/radia/MMM motor dispatch, "
            "elf_motor_mmm_quick_check(motor_type='spm') for quick sign/scale checks, "
            "elf_recipe_search('keyword') for decision cards, or "
            "elf_sample_decks_playbook() for ELF-runnable public .mai/.meg decks, "
            "elf_sample_decks_representatives() for curated first-stop decks, "
            "elf_sample_decks_quality() for quality labels, "
            "elf_sample_decks_physics() for physical-quantity coverage, "
            "elf_local_simulation_handoff('goal') for public-safe local runner contracts, "
            "elf_sample_decks_validation_matrix() for quantity-to-validation routing, "
            "elf_sample_decks_observable_contracts() for the 410-case observable-contract audit, "
            "elf_sample_decks_cross_validation() for cross-validation gaps, "
            "elf_sample_decks_duplicates() before deleting apparent duplicates, "
            "elf_sample_decks_validation() for public validation levels and limits, "
            "elf_public_promotion() for public-safe promotion copy, "
            "elf_python_team28() for the Python-interface team28 seed manifest, "
            "elf_python_interface_design() for the public Python facade contract, "
            "elf_python_api_manual() for the LLM-oriented API manual, "
            "elf_python_api_schema() / elf_python_deck_lint() / "
            "elf_python_pm_demag_step_lint() / "
            "elf_python_run_contract() for concrete Python facade contracts, "
            "elf_python_meg_generation_plan() for Cubit/Netgen/LLM 2D MEG routing, "
            "elf_python_2d_motor_template() for constrained 2D motor drafting, "
            "elf_python_motor_design_plan() / elf_python_motor_sweep_matrix() / "
            "elf_python_motor_observable_contract() for design-variable APIs, "
            "elf_python_motor_efficiency_map_plan() / "
            "elf_python_motor_loss_model_contract() / "
            "elf_python_motor_torque_speed_envelope() / "
            "elf_python_induction_slip_sweep_plan() for motor-design maps, "
            "loss models, envelopes, and IM slip sweeps, "
            "elf_python_motor_operating_point_run_queue() / "
            "elf_python_motor_inverter_pwm_harmonic_plan() / "
            "elf_python_motor_saturation_inductance_map_plan() for concrete "
            "operating rows, PWM harmonic screening, and saturated Ld/Lq maps, "
            "elf_python_motor_dq_axis_map_plan() / elf_python_motor_mtpa_search_plan() / "
            "elf_python_reluctance_motor_design_plan() for Id/Iq maps, "
            "MTPA, SynRM, PMa-SynRM, and SRM reluctance design, "
            "elf_python_motor_winding_layout_plan() / "
            "elf_python_motor_topology_parameter_plan() / "
            "elf_python_motor_demag_margin_plan() / "
            "elf_python_motor_drive_cycle_plan() / "
            "elf_python_motor_optimization_study_plan() for winding, "
            "topology, demag, drive-cycle, and optimization design-suite APIs, "
            "elf_python_motor_voltage_field_weakening_plan() / "
            "elf_python_motor_cogging_ripple_plan() / "
            "elf_python_motor_airgap_harmonics_nvh_plan() / "
            "elf_python_motor_thermal_network_plan() / "
            "elf_python_motor_manufacturing_tolerance_plan() / "
            "elf_python_motor_material_variation_plan() / "
            "elf_python_motor_feasibility_study() for production-style "
            "motor design gates, "
            "elf_python_run_result_parse() / elf_python_motor_optimization_loop() / "
            "elf_python_motor_ngsolve_result_crosscheck() / "
            "elf_python_motor_drawing_bom_handoff() / "
            "elf_python_motor_rotor_stress_retention_plan() / "
            "elf_python_motor_validation_scorecard() for closed-loop "
            "RunResult parsing, candidate ranking, validation reconciliation, "
            "rotor stress screening, scorecards, and prototype handoff, "
            "elf_python_motor_market_brief() / elf_python_motor_design_agent_handoff() "
            "for spec-to-design-agent workflows, "
            "elf_python_ngsolve_validation_plan() / elf_python_ngsolve_validation_script() "
            "for required open NGSolve multiphysics validation implementation, "
            "elf_help_search('keyword') / "
            "elf_examples_search('keyword') for raw access, or "
            "elf_examples_playbook(limit=100) for compact example cards.",
    }


@mcp.tool()
def elf_agentic_profile() -> dict:
    """Return ELF/MAGIC MCP agentic runtime, boundary, and verification policy."""
    return {
        "schema": "cae-ai-lab.agentic-mcp-profile.v1",
        "server": "ELF-mcp-server",
        "runtime_pattern": "FastMCP public knowledge server plus guarded isolated Python/ctypes product execution",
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
    workflow: Literal["mome", "mome_fiel"] = "mome_fiel",
    record_width: ProductRecordWidth = 8,
    timeout_seconds: ProductTimeout = 900,
    confirm_product_execution: bool = False,
    include_native_diagnostics: bool = False,
    product_home: OptionalProductHome = "",
    include_paths: bool = False,
) -> dict:
    """Execute a user-local product DLL through an isolated Python ctypes worker.

    This call writes or replaces product result files in ``case_directory``.
    Set ``confirm_product_execution=true`` only after calling
    ``elf_product_case_check``. The MCP response contains bounded process
    metadata, never raw solver-result contents. Native console text is omitted
    unless ``include_native_diagnostics`` is explicitly enabled for local
    troubleshooting.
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
