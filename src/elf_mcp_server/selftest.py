"""Compatibility self-test run by ``elf-mcp-server --selftest``."""

from .help_access import list_help_files
from .examples_access import list_examples
from .sample_decks import list_sample_decks
from .wiki_access import list_wiki_pages
from .python_access import list_python_files

# Register the tool groups in the public order even if this module is imported first.
from . import (
    handlers_core,
    handlers_knowledge,
    handlers_motor,
    handlers_gates,
    handlers_reference,
)  # noqa: F401
from .handlers_core import (
    elf_product_detect,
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
    elf_python_2d_motor_template,
    elf_python_api_schema,
    elf_python_deck_lint,
    elf_python_meg_generation_plan,
    elf_python_motor_observable_contract,
    elf_python_motor_spec_lint,
    elf_python_pm_demag_step_lint,
    elf_python_run_contract,
    elf_python_run_result_parse,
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
)


def run_selftest() -> None:
    print("ELF MCP server self-test:")

    product = elf_product_detect()
    assert product["schema_version"] == "elf.product-ctypes-run.v1"
    assert product["execution_mode"] == "isolated_python_ctypes_worker"
    assert product["product_binaries_bundled"] is False
    assert "product_home" not in product

    # 1. Curated topics
    print("[1/16] elf_usage topics:")
    readiness = elf_mcp_readiness()
    assert "ready_for_tag_push" in readiness
    assert "S:" + "\\" not in readiness
    motor_readiness = elf_motor_readiness()
    assert "motor_coverage_needs_attention" in motor_readiness
    assert "452 cases across 17 families" in motor_readiness
    assert "motor_gold_numeric_anchors" in motor_readiness
    assert "WARN" in motor_readiness
    assert "radia-motor targets" in motor_readiness
    assert "S:" + "\\" not in motor_readiness
    python_design = elf_python_interface_design()
    assert "ELF/MAGIC Python Interface Design" in python_design
    assert "product_python_is_reference_not_required" in python_design
    assert "vendor_dll_is_immutable_boundary" in python_design
    assert "public_api_may_expand_above_product_python" in python_design
    assert "S:" + "\\" not in python_design
    api_manual = elf_python_api_manual()
    assert "ELF/MAGIC Python Facade API Manual" in api_manual
    assert "LLM Call Order" in api_manual
    assert "elf_python_deck_lint" in api_manual
    assert "Cubit mesh export" in api_manual
    assert "Netgen 2D" in api_manual
    assert "Product-side Python is reference material" in api_manual
    assert "S:" + "\\" not in api_manual
    api_schema = elf_python_api_schema("spm")
    assert "ELF Python Facade Schema" in api_schema
    assert '"motor_type": "spm"' in api_schema
    assert "`product_python_required`: `False`" in api_schema
    spec_lint = elf_python_motor_spec_lint(motor_type="ipm")
    assert "status: `PASS`" in spec_lint
    assert "ld_lq" in spec_lint
    deck_lint = elf_python_deck_lint(
        mai_path="application/motor/pm_cosine_pickup_72/pm001/pm001.mai",
        requested_observables="flux_linkage,back_emf_constant",
    )
    assert "status: `PASS`" in deck_lint
    assert "FLUM: `True`" in deck_lint
    pm_demag_lint = elf_python_pm_demag_step_lint(
        mai_text="USE MAGIC 3.50\nPRE 1 2\nHBRM 1 1.05 1.2\nHBCN 1 0 1\nHBCN 1 1 1\nHBCN 1 2 1\nEND\nSOL MOME\nEND"
    )
    assert "PM Demag Step Lint" in pm_demag_lint
    assert "status: `PASS`" in pm_demag_lint
    run_contract = elf_python_run_contract(
        goal="SPM motor back EMF sweep",
        motor_type="spm",
        source_public_deck_path="application/motor/pm_cosine_pickup_72/pm001/pm001.mai",
    )
    assert "keep_raw_outputs_user_local" in run_contract
    assert "RunRequest Contract" in run_contract
    parsed_run_result = elf_python_run_result_parse(
        payload="torque_nm=0.82\nloss_w=12.5\nefficiency=0.91\nLd_h=0.001\nLq_h=0.0018",
        case_id="cand_a",
        motor_type="spm",
        requested_observables="torque,loss_proxy",
    )
    assert "ELF Python RunResult Parser" in parsed_run_result
    assert "torque_value" in parsed_run_result
    assert "ld_lq_value" in parsed_run_result
    observable_contract = elf_python_motor_observable_contract(
        motor_type="ipm",
        study="dq_inductance",
    )
    assert "ELF Python Motor Observable Contract" in observable_contract
    assert "ld_lq_value" in observable_contract
    assert "MTPA trend" in observable_contract
    meg_plan = elf_python_meg_generation_plan(
        goal="2D SPM motor cross-section",
        dimension="2d",
    )
    assert "MEG Generation Plan" in meg_plan
    assert "netgen_2d" in meg_plan
    assert "llm_2d_template" in meg_plan
    template_2d = elf_python_2d_motor_template(
        motor_type="spm",
        pole_pairs=4,
        stator_slots=48,
    )
    assert "ELF Python 2D Motor Template" in template_2d
    assert "llm_2d_template_then_netgen_2d_remesh" in template_2d
    assert "template is a draft" in template_2d
    topics = [
        "overview", "mai_format", "mei_format", "meg_format",
        "magic", "elfin", "beam", "element_types", "bh_curves",
        "sol_commands", "mei_commands", "ipm_motor", "motor_radia_bridge",
        "inductance", "spm_back_emf_comparison",
        "magnetization", "examples", "meg_export",
        "treasure_box", "sinusoidal", "anisotropy", "sted",
        "meshing", "convergence", "force_methods", "errors",
        "iemesh", "tools", "licensing", "python_api",
        "live_drive", "force_gap_contract",
        "multiport_inductance_comparison",
    ]
    for t in topics:
        result = elf_usage(t)
        assert len(result) > 50, f"Topic '{t}' too short"
    print(f"  {len(topics)} topics OK")

    # 2. Help index
    print("[2/16] elf_help_index:")
    idx = elf_help_index()
    n_files = len(list_help_files())
    assert n_files == 7, f"Expected 7 original summaries, got {n_files}"
    assert "guides/magic" in idx
    print(f"  {n_files} original summaries indexed")
    idx_guides = elf_help_index("guides/")
    assert "guides/elfin" in idx_guides, "guides/ filter missed ELFIN summary"
    print("  guides/ filter OK")

    # 3. Help search
    print("[3/16] elf_help_search:")
    for q in ["magnetic", "electrostatic", "trajectory", "materials"]:
        r = elf_help_search(q, top_k=5)
        assert "No matches" not in r, f"Query '{q}' had no matches"
    print(f"  4 queries OK")

    # 4. Help get
    print("[4/16] elf_help_get:")
    for p in ["guides/magic", "guides/elfin", "guides/beam"]:
        r = elf_help_get(p)
        assert "Error reading" not in r, f"Failed to read {p}"
        assert len(r) > 100, f"{p} returned too little"
    print(f"  3 files OK")

    # 5. Examples index
    print("[5/16] elf_examples_index:")
    all_idx = elf_examples_index()
    n_ex = len(list_examples())
    assert n_ex == 4, f"Expected 4 original patterns, got {n_ex}"
    magic_idx = elf_examples_index(solver="MAGIC")
    assert "public/magic/" in magic_idx, "MAGIC filter missed public patterns"
    mai_idx = elf_examples_index(ext="mai")
    n_mai = len(list_examples(ext="mai"))
    assert n_mai == 4, f"Expected 4 .mai patterns, got {n_mai}"
    print(f"  {n_ex} examples ({n_mai} .mai), filters OK")

    # 6. Examples search
    print("[6/16] elf_examples_search:")
    for q in ["MOMC", "ELFIN", "BEAM", "PRE"]:
        r = elf_examples_search(q, top_k=5)
        assert "No matches" not in r, f"Query '{q}' had no matches"
    print(f"  4 queries OK")

    # 7. Examples get
    print("[7/16] elf_examples_get:")
    for p in ["public/magic/ac_conductor.mai"]:
        r = elf_examples_get(p)
        assert "Error reading" not in r, f"Failed to read {p}"
        assert "MOMC" in r or "PRE" in r, f"{p} missing expected MAGIC keyword"
    print(f"  1 file OK")

    print("[8/16] elf_examples_playbook:")
    pb = elf_examples_playbook()
    assert pb.count("\n## ") == 4, "Expected 4 original playbook cards"
    magic_pb = elf_examples_playbook(limit=120, solver="MAGIC")
    assert "2 cards" in magic_pb, "Expected 2 original MAGIC cards"
    electrostatic_pb = elf_examples_playbook(limit=20, feature="electrostatic")
    assert "ELFIN" in electrostatic_pb, "Electrostatic filter missed ELFIN pattern"
    print("  4-card original playbook + filters OK")

    # 9. Public sample decks
    print("[9/16] elf_sample_decks tools:")
    sd_page = elf_sample_decks_index(limit=100)
    assert sd_page.startswith("# 100 of ")
    sd = "\n".join(deck["path"] for deck in list_sample_decks())
    assert "application/motor/pm_cosine_pickup_72/pm001/pm001.mai" in sd
    assert "application/motor/pm_cosine_pickup_72/pm001/pm001.meg" in sd
    assert "application/motor/spm_surface_pm_10/spm001/spm001.mai" in sd
    assert "application/motor/srm_switched_reluctance_10/srm001/srm001.mai" in sd
    assert "application/motor/induction_cage_10/im001/im001.mai" in sd
    assert "application/motor/ipm_interior_pm_10/ipm001/ipm001.mai" in sd
    assert "application/motor/wound_field_sync_10/wfs001/wfs001.mai" in sd
    assert "application/motor/axial_flux_pm_10/afm001/afm001.mai" in sd
    assert "application/motor/linear_pm_motor_10/lpm001/lpm001.mai" in sd
    assert "application/motor/stepper_motor_10/stm001/stm001.mai" in sd
    assert "application/transformer_core_pickup_12/tf001/tf001.mai" in sd
    assert "application/mri_gradient_shield_12/mri001/mri001.mai" in sd
    assert "application/wpt_coupled_coils_10/wpt001/wpt001.mai" in sd
    assert "application/wpt_loop_10/wpl001/wpl001.mai" in sd
    assert "application/mri_loop_10/mrl001/mrl001.mai" in sd
    assert "application/motor/sr_motor_loop_10/srl001/srl001.mai" in sd
    assert "application/motor/spm_loop_10/spl001/spl001.mai" in sd
    assert "application/ih_induction_heating_10/ihl001/ihl001.mai" in sd
    assert "application/motor/reluctance_motor_10/ryl001/ryl001.mai" in sd
    assert "application/motor/hysteresis_motor_10/hyl001/hyl001.mai" in sd
    assert "application/transformer_loop_10/tfl001/tfl001.mai" in sd
    assert "application/accelerator_magnet_10/acl001/acl001.mai" in sd
    assert "application/actuator_plunger_10/atl001/atl001.mai" in sd
    assert "application/maglev_bearing_10/mvl001/mvl001.mai" in sd
    assert "application/magnetic_separator_10/msl001/msl001.mai" in sd
    assert "application/eddy_current_brake_10/ebl001/ebl001.mai" in sd
    assert "application/ndt_eddy_probe_10/ndl001/ndl001.mai" in sd
    assert "application/magnetic_gear_10/mgl001/mgl001.mai" in sd
    assert "application/voice_coil_10/vcl001/vcl001.mai" in sd
    assert "application/relay_solenoid_10/rsl001/rsl001.mai" in sd
    assert "application/hall_sensor_fixture_10/hsl001/hsl001.mai" in sd
    assert "application/electromagnetic_clutch_10/ecl001/ecl001.mai" in sd
    assert "application/wpt_misalignment_10/wpm001/wpm001.mai" in sd
    assert "application/mri_gradient_sequence_10/mgs001/mgs001.mai" in sd
    assert "application/transformer_leakage_10/tlg001/tlg001.mai" in sd
    assert "application/ih_susceptor_ring_10/ihr001/ihr001.mai" in sd
    assert "application/accelerator_corrector_10/acm001/acm001.mai" in sd
    assert "application/numeric_validation_anchors_10/nva001/nva001.mai" in sd
    assert "application/numeric_flum_law_64/nfl001/nfl001.mai" in sd
    assert "application/numeric_inductance_energy_100/nie001/nie001.mai" in sd
    assert "application/numeric_force_torque_100/nft001/nft001.mai" in sd
    assert "application/numeric_ac_loss_100/nal001/nal001.mai" in sd
    assert "application/numeric_magnetic_circuit_100/nmc001/nmc001.mai" in sd
    assert "application/numeric_permanent_magnet_100/npm001/npm001.mai" in sd
    assert "application/numeric_transformer_coupling_100/ntc001/ntc001.mai" in sd
    assert len(list_sample_decks(ext="mai")) == 1360, "Expected 1360 public .mai decks"
    sd_search = elf_sample_decks_search("HBCN FLUM", top_k=5, ext="mai")
    assert "pm001.mai" in sd_search and "No sample deck matches" not in sd_search
    sd_spm_search = elf_sample_decks_search("SPM HBRM FLUM", top_k=5, ext="mai")
    assert "application/motor/spm_surface_pm_10" in sd_spm_search
    sd_srm_search = elf_sample_decks_search("SRM reluctance FLUM", top_k=5, ext="mai")
    assert "application/motor/srm_switched_reluctance_10" in sd_srm_search
    sd_im_search = elf_sample_decks_search("induction motor cage OHM2 FLUM", top_k=5, ext="mai")
    assert "application/motor/induction_cage_10" in sd_im_search
    sd_loop13_wound_search = elf_sample_decks_search("Loop13 wound-field synchronous FLUM", top_k=5, ext="mai")
    assert "application/motor/wound_field_sync_10" in sd_loop13_wound_search
    sd_loop13_stepper_search = elf_sample_decks_search("Loop13 stepper motor detent FLUM", top_k=5, ext="mai")
    assert "application/motor/stepper_motor_10" in sd_loop13_stepper_search
    sd_loop13_wpt_search = elf_sample_decks_search("Loop13 WPT misalignment OHM2", top_k=5, ext="mai")
    assert "application/wpt_misalignment_10" in sd_loop13_wpt_search
    sd_loop13_mri_search = elf_sample_decks_search("Loop13 MRI gradient sequence OHM2", top_k=5, ext="mai")
    assert "application/mri_gradient_sequence_10" in sd_loop13_mri_search
    sd_route = elf_sample_decks_route("IPM hairpin motor flux linkage", limit=3)
    assert "elf_sample_decks_playbook" in sd_route
    sd_spm_route = elf_sample_decks_route("SPM motor flux linkage sweep", limit=3)
    assert "application/motor/spm_surface_pm_10" in sd_spm_route.split("## 2.", 1)[0]
    sd_wpt_route = elf_sample_decks_route("WPT misalignment with conducting shield", limit=2)
    assert "application/wpt_misalignment_10" in sd_wpt_route
    sd_outer_route = elf_sample_decks_route("BLDC outer rotor motor", limit=2)
    sd_transformer_static_route = elf_sample_decks_route("single phase transformer static", limit=2)
    sd_ccore_route = elf_sample_decks_route("benchmark C-core magnet", limit=2)
    sd_numeric_route = elf_sample_decks_route("numeric validation anchor FLUM invariant", limit=2)
    assert "application/numeric_validation_anchors_10" in sd_numeric_route
    sd_flum_law_route = elf_sample_decks_route("FLUM law current linearity superposition", limit=2)
    assert "application/numeric_flum_law_64" in sd_flum_law_route
    sd_inductance_route = elf_sample_decks_route("inductance co-energy FLUM turn scaling", limit=2)
    assert "application/numeric_inductance_energy_100" in sd_inductance_route
    sd_force_route = elf_sample_decks_route("force torque co-energy gradient", limit=2)
    assert "application/numeric_force_torque_100" in sd_force_route
    sd_ac_loss_search = elf_sample_decks_search("AC loss frequency square OHM2", top_k=5, ext="mai")
    assert "application/numeric_ac_loss_100" in sd_ac_loss_search
    sd_ac_loss_route = elf_sample_decks_route("AC loss frequency square OHM2", limit=2)
    assert "application/numeric_ac_loss_100" in sd_ac_loss_route
    sd_magnetic_circuit_search = elf_sample_decks_search("magnetic circuit air gap HBCU", top_k=5, ext="mai")
    assert "application/numeric_magnetic_circuit_100" in sd_magnetic_circuit_search
    sd_magnetic_circuit_route = elf_sample_decks_route("magnetic circuit air gap HBCU", limit=2)
    assert "application/numeric_magnetic_circuit_100" in sd_magnetic_circuit_route
    sd_permanent_magnet_search = elf_sample_decks_search("permanent magnet HBRM polarity FLUM", top_k=5, ext="mai")
    assert "application/numeric_permanent_magnet_100" in sd_permanent_magnet_search
    sd_permanent_magnet_route = elf_sample_decks_route("permanent magnet HBRM polarity FLUM", limit=2)
    assert "application/numeric_permanent_magnet_100" in sd_permanent_magnet_route
    sd_transformer_coupling_search = elf_sample_decks_search("transformer coupling turns ratio HBCU FLUM", top_k=5, ext="mai")
    assert "application/numeric_transformer_coupling_100" in sd_transformer_coupling_search
    sd_transformer_coupling_route = elf_sample_decks_route("transformer coupling turns ratio HBCU FLUM", limit=2)
    assert "application/numeric_transformer_coupling_100" in sd_transformer_coupling_route
    sd_app_search = elf_sample_decks_search("MRI OHM2 FREQ", top_k=5, ext="mai")
    assert "application/mri" in sd_app_search
    sd_wpt_search = elf_sample_decks_search("WPT MOMC FLUM", top_k=5, ext="mai")
    assert "application/wpt" in sd_wpt_search
    sd_wpt_loop_search = elf_sample_decks_search("Loop10 WPT MOMC FLUM", top_k=5, ext="mai")
    assert "application/wpt_loop_10" in sd_wpt_loop_search
    sd_mri_loop_search = elf_sample_decks_search("Loop10 MRI OHM2 FREQ", top_k=5, ext="mai")
    assert "application/mri_loop_10" in sd_mri_loop_search
    sd_sr_loop_search = elf_sample_decks_search("SR-motor reluctance FLUM", top_k=5, ext="mai")
    assert "application/motor/sr_motor_loop_10" in sd_sr_loop_search
    sd_spm_loop_search = elf_sample_decks_search("Loop10 SPM HBRM FLUM", top_k=5, ext="mai")
    assert "application/motor/spm_loop_10" in sd_spm_loop_search
    sd_ih_search = elf_sample_decks_search("IH induction-heating MOMC", top_k=5, ext="mai")
    assert "application/ih_induction_heating_10" in sd_ih_search
    sd_reluctance_search = elf_sample_decks_search("reluctance motor synchronous saliency", top_k=5, ext="mai")
    assert "application/motor/reluctance_motor_10" in sd_reluctance_search
    sd_hysteresis_search = elf_sample_decks_search("hysteresis motor high-coercivity", top_k=5, ext="mai")
    assert "application/motor/hysteresis_motor_10" in sd_hysteresis_search
    sd_transformer_loop_search = elf_sample_decks_search("Loop10 transformer FLUM", top_k=5, ext="mai")
    assert "application/transformer_loop_10" in sd_transformer_loop_search
    sd_accelerator_search = elf_sample_decks_search("accelerator electromagnet FLUM", top_k=5, ext="mai")
    assert "application/accelerator_magnet_10" in sd_accelerator_search
    sd_actuator_search = elf_sample_decks_search("Loop11 actuator plunger FLUM", top_k=5, ext="mai")
    assert "application/actuator_plunger_10" in sd_actuator_search
    sd_maglev_search = elf_sample_decks_search("Loop11 maglev bearing FLUM", top_k=5, ext="mai")
    assert "application/maglev_bearing_10" in sd_maglev_search
    sd_separator_search = elf_sample_decks_search("Loop11 magnetic separator FLUM", top_k=5, ext="mai")
    assert "application/magnetic_separator_10" in sd_separator_search
    sd_brake_search = elf_sample_decks_search("Loop11 eddy-current brake OHM2", top_k=5, ext="mai")
    assert "application/eddy_current_brake_10" in sd_brake_search
    sd_ndt_search = elf_sample_decks_search("Loop11 NDT eddy-current probe OHM2", top_k=5, ext="mai")
    assert "application/ndt_eddy_probe_10" in sd_ndt_search
    sd_gear_search = elf_sample_decks_search("Loop12 magnetic gear HBCN FLUM", top_k=5, ext="mai")
    assert "application/magnetic_gear_10" in sd_gear_search
    sd_voice_search = elf_sample_decks_search("Loop12 voice-coil actuator FLUM", top_k=5, ext="mai")
    assert "application/voice_coil_10" in sd_voice_search
    sd_relay_search = elf_sample_decks_search("Loop12 relay solenoid FLUM", top_k=5, ext="mai")
    assert "application/relay_solenoid_10" in sd_relay_search
    sd_hall_search = elf_sample_decks_search("Loop12 Hall-sensor fixture FLUM", top_k=5, ext="mai")
    assert "application/hall_sensor_fixture_10" in sd_hall_search
    sd_clutch_search = elf_sample_decks_search("Loop12 electromagnetic clutch OHM2", top_k=5, ext="mai")
    assert "application/electromagnetic_clutch_10" in sd_clutch_search
    sd_get = elf_sample_decks_get("application/motor/pm_cosine_pickup_72/pm001/pm001.mai")
    assert "HBCN 1 0 1" in sd_get and "HBCN 2 0 2" in sd_get
    sd_get_legacy = elf_sample_decks_get("motor/pm_cosine_pickup_72/pm001/pm001.mai")
    assert "application/motor/pm_cosine_pickup_72/pm001/pm001.mai" in sd_get_legacy
    sd_pb = elf_sample_decks_playbook(limit=28, family="pm_square")
    assert sd_pb.count("\n## ") == 28, "Expected 28 sample deck playbook cards"
    sd_app_pb = elf_sample_decks_playbook(limit=20, family="transformer_core_pickup_12")
    assert sd_app_pb.count("\n## ") == 12, "Expected 12 transformer sample cards"
    sd_loop_pb = elf_sample_decks_playbook(limit=20, family="accelerator_magnet_10")
    assert sd_loop_pb.count("\n## ") == 10, "Expected 10 accelerator sample cards"
    sd_loop11_pb = elf_sample_decks_playbook(limit=20, family="actuator_plunger_10")
    assert sd_loop11_pb.count("\n## ") == 10, "Expected 10 actuator sample cards"
    sd_loop12_pb = elf_sample_decks_playbook(limit=20, family="magnetic_gear_10")
    assert sd_loop12_pb.count("\n## ") == 10, "Expected 10 magnetic-gear sample cards"
    sd_numeric_pb = elf_sample_decks_playbook(limit=20, family="numeric_validation")
    assert sd_numeric_pb.count("\n## ") == 10, "Expected numeric validation anchor cards"
    sd_flum_law_pb = elf_sample_decks_playbook(limit=70, family="numeric_flum_law")
    assert sd_flum_law_pb.count("\n## ") == 64, "Expected numeric FLUM law cards"
    sd_inductance_pb = elf_sample_decks_playbook(limit=110, family="numeric_inductance_energy")
    assert sd_inductance_pb.count("\n## ") == 100, "Expected numeric inductance energy cards"
    sd_force_pb = elf_sample_decks_playbook(limit=110, family="numeric_force_torque")
    assert sd_force_pb.count("\n## ") == 100, "Expected numeric force torque cards"
    sd_ac_loss_pb = elf_sample_decks_playbook(limit=110, family="numeric_ac_loss")
    assert sd_ac_loss_pb.count("\n## ") == 100, "Expected numeric AC loss cards"
    sd_magnetic_circuit_pb = elf_sample_decks_playbook(limit=110, family="numeric_magnetic_circuit")
    assert sd_magnetic_circuit_pb.count("\n## ") == 100, "Expected numeric magnetic circuit cards"
    sd_permanent_magnet_pb = elf_sample_decks_playbook(limit=110, family="numeric_permanent_magnet")
    assert sd_permanent_magnet_pb.count("\n## ") == 100, "Expected numeric permanent magnet cards"
    sd_transformer_coupling_pb = elf_sample_decks_playbook(limit=110, family="numeric_transformer_coupling")
    assert sd_transformer_coupling_pb.count("\n## ") == 100, "Expected numeric transformer coupling cards"
    sd_validation = elf_sample_decks_validation()
    assert "1360 cases" in sd_validation
    assert "ngsolve_proxy_energy" in sd_validation
    assert "ngsolve_numeric_invariant" in sd_validation
    assert "not a full absolute field/force/torque/loss agreement suite" in sd_validation
    assert "100-case publication checkpoints" in sd_validation
    assert "40 additional validated cases would make the next optional increment" in sd_validation
    sd_numeric_validation = elf_sample_decks_validation(family="numeric_validation")
    assert "application/numeric_validation_anchors_10" in sd_numeric_validation
    assert "analytic_flux_invariants_passed" in sd_numeric_validation
    sd_flum_law_validation = elf_sample_decks_validation(family="numeric_flum_law")
    assert "application/numeric_flum_law_64" in sd_flum_law_validation
    assert "64 cases" in sd_flum_law_validation
    sd_inductance_validation = elf_sample_decks_validation(family="numeric_inductance_energy")
    assert "application/numeric_inductance_energy_100" in sd_inductance_validation
    assert "100 cases" in sd_inductance_validation
    sd_force_validation = elf_sample_decks_validation(family="numeric_force_torque")
    assert "application/numeric_force_torque_100" in sd_force_validation
    assert "100 cases" in sd_force_validation
    sd_ac_loss_validation = elf_sample_decks_validation(family="numeric_ac_loss")
    assert "application/numeric_ac_loss_100" in sd_ac_loss_validation
    assert "100 cases" in sd_ac_loss_validation
    sd_magnetic_circuit_validation = elf_sample_decks_validation(family="numeric_magnetic_circuit")
    assert "application/numeric_magnetic_circuit_100" in sd_magnetic_circuit_validation
    assert "100 cases" in sd_magnetic_circuit_validation
    sd_permanent_magnet_validation = elf_sample_decks_validation(family="numeric_permanent_magnet")
    assert "application/numeric_permanent_magnet_100" in sd_permanent_magnet_validation
    assert "100 cases" in sd_permanent_magnet_validation
    sd_transformer_coupling_validation = elf_sample_decks_validation(family="numeric_transformer_coupling")
    assert "application/numeric_transformer_coupling_100" in sd_transformer_coupling_validation
    assert "100 cases" in sd_transformer_coupling_validation
    sd_quality = elf_sample_decks_quality()
    assert "Publication Quality Gates (PASS)" in sd_quality
    assert "paired_mai_meg" in sd_quality
    assert "manifest_matches_files" in sd_quality
    assert "gold_numeric_invariant" in sd_quality
    assert "silver_observable_contract" in sd_quality
    assert "silver_proxy_energy" in sd_quality
    sd_gold_quality = elf_sample_decks_quality(label="gold")
    assert "application/numeric_transformer_coupling_100" in sd_gold_quality
    sd_observable_quality = elf_sample_decks_quality(label="observable")
    assert "410 cases" in sd_observable_quality
    assert "application/motor/pm_square_2pole_pickup_100" in sd_observable_quality
    sd_observable_contracts = elf_sample_decks_observable_contracts()
    assert "Observable Contract Gates (PASS)" in sd_observable_contracts
    assert "public_observable_contract_passed" in sd_observable_contracts
    assert "application/wpt_misalignment_10" in sd_observable_contracts
    sd_physics = elf_sample_decks_physics()
    assert "Physical Quantity Gates (PASS)" in sd_physics
    assert "flux_linkage" in sd_physics
    assert "gold_physics_anchor_coverage" in sd_physics
    sd_force_physics = elf_sample_decks_physics(quantity="force")
    assert "force_torque_gradient" in sd_force_physics
    assert "application/numeric_force_torque_100" in sd_force_physics
    sd_validation_matrix = elf_sample_decks_validation_matrix()
    assert "Validation Matrix Gates (PASS)" in sd_validation_matrix
    assert "transformer_coupling" in sd_validation_matrix
    assert "application/numeric_transformer_coupling_100/ntc001/ntc001.mai" in sd_validation_matrix
    sd_transformer_matrix = elf_sample_decks_validation_matrix(quantity="transformer", label="gold")
    assert "application/numeric_transformer_coupling_100" in sd_transformer_matrix
    assert "ngsolve_numeric_invariants_passed" in sd_transformer_matrix
    sd_cross_validation = elf_sample_decks_cross_validation()
    assert "Cross-Validation Gates (PASS)" in sd_cross_validation
    assert "No family is missing independent NGSolve cross-validation" in sd_cross_validation
    assert "ngsolve_proxy_energy_positive" in sd_cross_validation
    assert "ngsolve_numeric_invariants_passed" in sd_cross_validation
    sd_gold_cross_validation = elf_sample_decks_cross_validation(level="ngsolve_numeric_invariant")
    assert "674 cases" in sd_gold_cross_validation
    assert "application/numeric_transformer_coupling_100" in sd_gold_cross_validation
    sd_motor_readiness = elf_motor_readiness(family="ipm")
    assert "ELF/MAGIC motor readiness" in sd_motor_readiness
    assert "IPM" in sd_motor_readiness
    assert "ld_lq" in sd_motor_readiness
    sd_duplicates = elf_sample_decks_duplicates()
    assert "Duplicate Gates (PASS)" in sd_duplicates
    assert "No exact pair duplicates were found" in sd_duplicates
    sd_handoff = elf_local_simulation_handoff(
        "SPM motor flux linkage sweep",
        family="spm",
        quantity="motor",
    )
    assert "ELF/MAGIC local simulation handoff" in sd_handoff
    assert "Runner Input Contract" in sd_handoff
    assert "application/motor/spm_surface_pm_10" in sd_handoff
    assert "Python ctypes" in sd_handoff
    assert "does not bundle" in sd_handoff
    sd_representatives = elf_sample_decks_representatives()
    assert "why representative" in sd_representatives
    sd_motor_representatives = elf_sample_decks_representatives(area="motor")
    sd_promotion = elf_public_promotion(audience="ja")
    assert "1360" in sd_promotion and "品質ラベル" in sd_promotion
    sd_invariant_validation = elf_sample_decks_validation(level="ngsolve_numeric_invariant")
    assert "674 cases" in sd_invariant_validation
    assert "application/numeric_validation_anchors_10" in sd_invariant_validation
    assert "application/numeric_flum_law_64" in sd_invariant_validation
    assert "application/numeric_inductance_energy_100" in sd_invariant_validation
    assert "application/numeric_force_torque_100" in sd_invariant_validation
    assert "application/numeric_ac_loss_100" in sd_invariant_validation
    assert "application/numeric_magnetic_circuit_100" in sd_invariant_validation
    assert "application/numeric_permanent_magnet_100" in sd_invariant_validation
    assert "application/numeric_transformer_coupling_100" in sd_invariant_validation
    sd_loop13_motor_pb = elf_sample_decks_playbook(limit=50, query="Loop13 motor")
    assert sd_loop13_motor_pb.count("\n## ") == 50, "Expected Loop13 motor sample cards"
    assert "wound_field_sync_10" in sd_loop13_motor_pb
    sd_loop13_app_pb = elf_sample_decks_playbook(limit=20, query="Loop13 WPT misalignment")
    assert "wpt_misalignment_10" in sd_loop13_app_pb
    assert "Python-interface seed manifest" not in sd_pb, "Normal sample playbook must not claim team28"
    handoff_text = sd_handoff
    private_markers = (
        "C:" + "\\temp",
        "C:" + "\\tmp",
        "S:" + "\\",
        "W:" + "\\",
        "_cross" + "val",
    )
    forbidden_corpus_output_markers = (".mao", ".mat", ".mac")
    assert "isolated_python_ctypes_worker" in handoff_text
    assert ".mao" in handoff_text
    assert ".mag" in handoff_text
    assert ".mei" in handoff_text
    print("  1360-case .mai/.meg sample deck corpus OK")

    # 10. Recipe tools
    print("[10/16] elf_recipe tools:")
    ri = elf_recipe_index()
    assert "passive_flum_pickup" in ri and "maxwell_torque_surface" in ri
    rs = elf_recipe_search("back EMF pickup", top_k=3)
    assert "passive_flum_pickup" in rs
    rg = elf_recipe_get("mutual_flux_current_pickup")
    assert "FLUM <pickup_mid>" in rg and "AMP1" in rg
    rp = elf_plan_workflow("cogging torque sweep")
    assert "maxwell_torque_surface" in rp
    recipe_text = ri + rs + rg + rp
    private_markers = ("C:" + "\\temp", "_cross" + "val")
    print("  recipe index/search/get/plan OK")

    # 11-13. Wiki tools
    print("[11/16] elf_wiki_index:")
    wi = elf_wiki_index()
    n_w = len(list_wiki_pages())
    assert n_w == 2, f"Expected 2 original link summaries, got {n_w}"
    assert "public-boundary" in wi
    print(f"  {n_w} public link summaries")

    print("[12/16] elf_wiki_search:")
    for q in ["public", "solver", "product"]:
        r = elf_wiki_search(q, top_k=3)
        assert "No matches" not in r, f"Wiki query '{q}' had no matches"
    print(f"  3 queries OK")

    print("[13/16] elf_wiki_get:")
    for p in ["public-boundary", "workflow-selection"]:
        r = elf_wiki_get(p)
        assert "Error reading" not in r, f"Failed to read wiki '{p}'"
        assert len(r) > 100
    print(f"  2 pages OK")

    # 14-16. Python interface tools
    print("[14/16] elf_python_index:")
    pi = elf_python_index()
    n_p = len(list_python_files())
    assert n_p == 3, f"Expected 3 facade summaries, got {n_p}"
    schema_only = elf_python_index(ext="schema")
    assert "facade/MotorSpec" in schema_only and "facade/RunResult" in schema_only
    print(f"  {n_p} facade summaries (schema filter OK)")

    print("[15/16] elf_python_search:")
    for q in ["MotorSpec", "RunRequest", "RunResult"]:
        r = elf_python_search(q, top_k=3)
        assert "No matches" not in r, f"Python query '{q}' had no matches"
    print(f"  3 queries OK")

    print("[16/16] elf_python_get:")
    for p in ["facade/MotorSpec", "facade/RunRequest", "facade/RunResult"]:
        r = elf_python_get(p)
        assert "Error reading" not in r, f"Failed to read python '{p}'"
    team28 = elf_python_team28()
    assert "Python-interface seed manifest" in team28
    assert "normal ELF GUI/CLI" in team28
    assert "outside this documentation MCP server" in team28
    assert team28.count("\n## ") == 28, "Expected 28 Python-interface team28 cards"
    print(f"  3 files + Python-interface team28 OK")

    print("PASSED")
