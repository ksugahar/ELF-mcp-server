# -*- coding: utf-8 -*-
"""Smoke tests for the public ELF knowledge server."""
import os
import sys
import asyncio
import json
import math
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_server_imports():
    import elf_mcp_server
    from elf_mcp_server import server

    assert server.mcp is not None
    pyproject = os.path.join(os.path.dirname(__file__), "..", "pyproject.toml")
    with open(pyproject, "rb") as f:
        project = tomllib.load(f)["project"]
    assert elf_mcp_server.__version__ == project["version"]


def test_original_public_corpus_loads_without_product_dumps():
    from elf_mcp_server.help_access import list_help_files
    from elf_mcp_server.examples_access import list_examples
    from elf_mcp_server.wiki_access import list_wiki_pages
    from elf_mcp_server.python_access import list_python_files
    assert len(list_help_files()) == 7
    assert len(list_examples()) == 4
    assert len(list_wiki_pages()) == 2
    assert len(list_python_files()) == 3
    package_dir = os.path.join(os.path.dirname(__file__), "..", "src", "elf_mcp_server")
    assert not any(name.endswith("_dump.json") for name in os.listdir(package_dir))


def test_original_example_playbook_cards_public_safe():
    from elf_mcp_server.example_playbook import build_example_cards, format_example_cards
    cards = build_example_cards(limit=100)
    assert len(cards) == 4
    assert sum(1 for c in cards if c["solver"] == "MAGIC") == 2
    text = format_example_cards(cards)
    assert "public/magic/magnetostatic.mai" in text
    assert "public/elfin/electrostatic.mai" in text
    assert "public/beam/trajectory.mai" in text
    assert "C:\\" not in text
    assert "_cross" + "val" not in text


def test_tool_surface_and_no_work_family():
    from elf_mcp_server.server import mcp, elf_agentic_profile, elf_overview
    tools = asyncio.run(mcp.list_tools())
    names = [t.name for t in tools]
    assert len(names) >= 25
    assert "elf_case_check" in names and "elf_case_list" in names
    assert "elf_examples_playbook" in names
    assert "elf_recipe_search" in names
    assert "elf_recipe_get" in names
    assert "elf_plan_workflow" in names
    assert "elf_mcp_readiness" in names
    assert "elf_motor_readiness" in names
    assert "elf_sample_decks_index" in names
    assert "elf_sample_decks_get" in names
    assert "elf_sample_decks_route" in names
    assert "elf_sample_decks_playbook" in names
    assert "elf_sample_decks_validation" in names
    assert "elf_sample_decks_representatives" in names
    assert "elf_sample_decks_quality" in names
    assert "elf_sample_decks_physics" in names
    assert "elf_sample_decks_validation_matrix" in names
    assert "elf_sample_decks_observable_contracts" in names
    assert "elf_sample_decks_cross_validation" in names
    assert "elf_sample_decks_duplicates" in names
    assert "elf_local_simulation_handoff" in names
    assert "elf_public_promotion" in names
    assert "elf_python_team28" in names
    assert "elf_python_interface_design" in names
    assert "elf_python_api_manual" in names
    assert "elf_python_api_schema" in names
    assert "elf_python_motor_spec_lint" in names
    assert "elf_python_deck_lint" in names
    assert "elf_python_pm_demag_step_lint" in names
    assert "elf_python_run_contract" in names
    assert "elf_python_run_result_parse" in names
    assert "elf_python_run_result_parse_path" in names
    assert "elf_python_motor_observable_contract" in names
    assert "elf_python_meg_generation_plan" not in names
    assert "elf_python_2d_motor_template" in names
    assert "elf_agentic_profile" in names
    assert "elf_product_detect" in names
    assert "elf_product_case_check" in names
    assert "elf_product_run" in names
    assert "elf_project_feature_inventory_contract_gate" not in names
    assert "elf_nonlinear_magnetic_conductor_validation_gate" not in names
    overview = elf_overview()
    overview_text = str(overview)
    assert overview["n_tools"] == len(names)
    assert "public_boundary" in overview
    assert "recommended_calls" in overview
    assert "elf_python_interface_design" in overview_text
    assert "COMSOL" not in overview_text
    assert "internal" + ":" not in overview_text
    assert "S:" + "\\" not in overview_text

    profile = elf_agentic_profile()
    profile_text = str(profile)
    assert profile["schema"] == "cae-ai-lab.agentic-mcp-profile.v1"
    assert profile["execution_policy"]["executes_solver"] is True
    assert profile["execution_policy"]["execution_backend"].startswith("isolated Python")
    assert profile["execution_policy"]["ships_solver_outputs"] is False
    assert "runtime_vs_skills" in profile["reference_runtime_pattern"]
    assert "elf_mcp_readiness" in profile["recommended_first_calls"]
    balanced = profile["balanced_learning"]
    assert balanced["policy"] == "equal_capability_gain_v1"
    assert balanced["stage_count"] == 10
    assert len({row["capability_id"] for row in balanced["stages"]}) == 10
    assert set(balanced["workflow_roles"]) == {"detect", "check", "run", "test"}
    assert balanced["self_check"]["status"] == "ok"
    from elf_mcp_server.learning_quality import validate_balanced_learning_profile
    bad = {**balanced, "stages": [dict(row) for row in balanced["stages"]]}
    bad["stages"][3]["negative_control"] = ""
    assert validate_balanced_learning_profile(bad)["status"] == "needs_attention"
    assert "S:" + "\\" not in profile_text
    assert "W:" + "\\" not in profile_text
    assert "C:" + "\\" not in profile_text
    # publish boundary: the private work-examples corpus tools were removed and
    # must never come back into the public package. Public workflow planning is
    # allowed; private work-example corpus tools are not.
    forbidden = ("elf_work", "work_examples", "work_examples_", "elf_examples_work")
    assert not any(any(token in n for token in forbidden) for n in names), names




def test_python_interface_design_public_policy():
    from elf_mcp_server.python_interface_design import (
        build_python_interface_design,
        format_python_interface_design,
    )

    design = build_python_interface_design()
    text = format_python_interface_design(design)
    assert design["schema_version"] == "elf-python-interface-design/v1"
    assert "product_python_is_reference_not_required" in text
    assert "vendor_dll_is_immutable_boundary" in text
    assert "public_api_may_expand_above_product_python" in text
    assert "MotorSpec" in text
    assert "RunRequest / RunResult" in text
    assert "S:" + "\\" not in text
    assert "_cross" + "val" not in text


def test_python_facade_schema_lint_and_generation_plan(tmp_path, monkeypatch):
    from elf_mcp_server.python_api_manual import build_python_api_manual, format_python_api_manual
    from elf_mcp_server.python_facade import (
        build_meg_generation_plan,
        build_motor_observable_contract,
        build_motor_spec_template,
        build_2d_motor_template,
        build_run_request_contract,
        parse_run_result_payload,
        parse_run_result_path,
        format_pm_demag_step_lint,
        format_motor_observable_contract,
        format_run_result_parse,
        format_run_result_path_parse,
        lint_mai_text,
        lint_pm_demag_step_contract,
        MOTOR_TYPES,
        python_api_schema,
        validate_motor_spec_dict,
    )
    from elf_mcp_server.sample_decks import get_sample_deck

    schema = python_api_schema()
    assert schema["policy"]["product_python_required"] is False
    assert schema["policy"]["product_python_role"] == "reference"
    assert schema["policy"]["vendor_dll_mutable_by_public_package"] is False
    assert schema["policy"]["public_facade_can_extend_api"] is True
    advanced_motor_types = [
        "pm_assisted_synrm",
        "bldc",
        "line_start_pm",
        "deep_bar_induction",
        "flux_switching_pm",
        "vernier_pm",
        "transverse_flux_pm",
        "slotless_pm",
        "claw_pole",
        "commutator_dc",
    ]
    for motor_type in advanced_motor_types:
        assert motor_type in MOTOR_TYPES
        assert motor_type in schema["enums"]["motor_types"]
        advanced_template = build_motor_spec_template(motor_type)
        assert advanced_template["motor_type"] == motor_type
        assert validate_motor_spec_dict(advanced_template)["status"] == "PASS"
        assert advanced_template["design_variables"]
        advanced_2d = build_2d_motor_template(motor_type, pole_pairs=4, stator_slots=48)
        assert advanced_2d["motor_type"] == motor_type
        assert advanced_2d["angular_features"]

    template = build_motor_spec_template("ipm")
    lint = validate_motor_spec_dict(template)
    assert lint["status"] == "PASS"
    assert "ld_lq" in lint["recommended_observables"]

    deck = get_sample_deck("application/motor/pm_cosine_pickup_72/pm001/pm001.mai")
    deck_lint = lint_mai_text(deck["text"], ["flux_linkage", "back_emf_constant"])
    assert deck_lint["status"] == "PASS"
    assert deck_lint["detected"]["has_flum"] is True
    assert deck_lint["detected"]["has_hbrm"] is True
    assert deck_lint["detected"]["has_hbcn"] is True

    demag_lint = lint_pm_demag_step_contract(
        "\n".join(
            [
                "USE MAGIC 3.50",
                "PRE 3 2",
                "HBRM 1 1.05 1.20",
                "HBRM 2 1.05 1.00",
                "HBRM 3 1.05 0.90",
                "HBCN 7 0 1",
                "HBCN 7 1 2",
                "HBCN 7 2 3",
                "END",
                "SOL MOME",
                "END",
            ]
        )
    )
    assert demag_lint["status"] == "PASS"
    assert len(demag_lint["detected"]["hbrm_rows"]) == 3
    assert len(demag_lint["detected"]["hbcn_rows"]) == 3
    assert demag_lint["detected"]["complete_three_step_mids"] == [7]
    assert demag_lint["detected"]["missing_recoil_curves"] == []
    demag_lint_text = format_pm_demag_step_lint(demag_lint)
    assert "PM Demag Step Lint" in demag_lint_text
    assert "complete material ids: `7`" in demag_lint_text

    contract = build_run_request_contract(
        goal="SPM motor back EMF sweep",
        motor_type="spm",
        source_public_deck_path=deck["path"],
    )
    assert contract["run_request"]["privacy_policy"] == "keep_raw_outputs_user_local"
    assert contract["run_request"]["source_public_deck_paths"] == [deck["path"]]

    parsed_result = parse_run_result_payload(
        "torque_nm=0.82\nloss_w=12.5\nefficiency=0.91\nLd_h=0.001\nLq_h=0.0018",
        case_id="cand_a",
        motor_type="spm",
        requested_observables=["torque", "loss_proxy"],
    )
    assert parsed_result["schema_version"] == "elf-python-run-result-parse/v1"
    assert parsed_result["parsed_observables"]["torque_value"] == 0.82
    assert parsed_result["parsed_observables"]["loss_proxy_value"] == 12.5
    assert abs(parsed_result["parsed_observables"]["ld_lq_value"]["saliency_ratio"] - 1.8) < 1e-12
    parsed_text = format_run_result_parse(parsed_result)
    assert "RunResult Parser" in parsed_text
    assert "torque_value" in parsed_text

    force_result = parse_run_result_payload(
        {
            "case_id": "force_ref",
            "parsed_observables": {
                "force_x_n_per_m": -4.0e-4,
                "force_y_n_per_m": 0.0,
                "force_unit": "N/m",
                "quantity_dimension": "2d_per_length",
            },
        },
        motor_type="linear_pm",
        requested_observables=["force"],
    )
    assert force_result["parsed_observables"]["force_x_n_per_m"] == -4.0e-4
    assert force_result["parsed_observables"]["force_unit"] == "N/m"
    assert force_result["parsed_observables"]["quantity_dimension"] == "2d_per_length"
    assert force_result["status"] == "PASS"
    assert force_result["missing_requested_observables"] == []
    assert force_result["force_metadata_checks"]["unit_dimension_consistent"] is True

    bad_force_result = parse_run_result_payload(
        {
            "case_id": "force_bad_unit",
            "parsed_observables": {
                "force_x_n_per_m": -4.0e-4,
                "force_unit": "N",
                "quantity_dimension": "2d_per_length",
            },
        },
        motor_type="linear_pm",
        requested_observables=["force"],
    )
    assert bad_force_result["status"] == "WARN"
    assert bad_force_result["force_metadata_checks"]["unit_dimension_consistent"] is False
    assert any("does not match quantity_dimension" in item for item in bad_force_result["warnings"])

    run_dir = tmp_path / "completed_run"
    run_dir.mkdir()
    result_csv = run_dir / "map_results.csv"
    result_csv.write_text(
        "\n".join(
            [
                "point_id,speed_rpm,requested_torque_nm,torque_nm,loss_w,voltage_margin_v,current_margin_a",
                "s00_t00,1000,0.1,0.1,1.0,12.0,5.0",
                "s00_t01,1000,0.2,0.2,2.0,10.0,4.0",
                "s01_t00,2000,0.1,0.1,1.5,9.0,3.5",
                "s01_t01,2000,0.2,0.2,4.0,8.0,2.5",
            ]
        ),
        encoding="utf-8",
    )
    result_mah = run_dir / "case_summary.mah"
    result_mah.write_text(
        "\n".join(
            [
                "case_id mah_summary",
                "point_id s01_t00",
                "speed_rpm 2000",
                "requested_torque_nm 0.1",
                "torque_nm 0.1",
                "copper_loss_w 1.0",
                "iron_loss_w 0.5",
            ]
        ),
        encoding="utf-8",
    )
    result_maf = run_dir / "force_table.maf"
    result_maf.write_text(
        "\n".join(
            [
                "case_id point_id speed_rpm requested_torque_nm torque_z_nm loss_total_w force_x_n",
                "maf_summary s00_t01 1000 0.2 0.2 2.0 0.0",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv("ELF_MCP_RUN_ROOT", raising=False)
    denied_path = parse_run_result_path(str(run_dir), motor_type="spm")
    assert denied_path["status"] == "FAIL"
    assert denied_path["source_label"] == "run_path"
    assert denied_path["files_scanned"] == []
    assert "ELF_MCP_RUN_ROOT" in denied_path["warnings"][0]

    monkeypatch.setenv("ELF_MCP_RUN_ROOT", str(tmp_path))
    parsed_path = parse_run_result_path(
        str(run_dir),
        motor_type="spm",
        requested_observables=["torque", "loss_proxy"],
    )
    assert parsed_path["schema_version"] == "elf-python-run-result-path-parse/v1"
    assert parsed_path["status"] == "PASS"
    assert set(parsed_path["files_scanned"]) == {"case_summary.mah", "force_table.maf", "map_results.csv"}
    assert len(parsed_path["parsed_results"]) == 6
    assert "torque_value" in parsed_path["combined_observables"]
    assert any(result["case_id"] == "mah_summary" for result in parsed_path["parsed_results"])
    assert any(result["case_id"] == "maf_summary" for result in parsed_path["parsed_results"])
    parsed_path_text = format_run_result_path_parse(parsed_path)
    assert "RunResult Path Parser" in parsed_path_text
    assert "map_results.csv" in parsed_path_text
    assert "case_summary.mah" in parsed_path_text
    assert "force_table.maf" in parsed_path_text
    assert str(run_dir) not in parsed_path_text

    secret_json = tmp_path / "not_a_run_result.json"
    secret_json.write_text(
        json.dumps({"api_token": "SHOULD_NOT_LEAK", "torque_nm": 1.23}),
        encoding="utf-8",
    )
    secret_path = parse_run_result_path(str(secret_json), motor_type="spm")
    secret_text = format_run_result_path_parse(secret_path)
    assert secret_path["combined_observables"] == {}
    assert secret_path["parsed_results"] == []
    assert secret_path["status"] == "WARN"
    assert "api_token" not in str(secret_path)
    assert "SHOULD_NOT_LEAK" not in str(secret_path)
    assert "api_token" not in secret_text
    assert "SHOULD_NOT_LEAK" not in secret_text
    assert "ignored JSON file without RunResult schema" in secret_text

    outside_root = tmp_path.parent / f"{tmp_path.name}_outside"
    outside_root.mkdir()
    outside_result = outside_root / "result.json"
    outside_result.write_text(
        json.dumps({"schema_version": "RunResult/v1", "torque_nm": 9.9}),
        encoding="utf-8",
    )
    denied_outside = parse_run_result_path(str(outside_result), motor_type="spm")
    assert denied_outside["status"] == "FAIL"
    assert denied_outside["source_label"] == "run_path"
    assert denied_outside["files_scanned"] == []
    assert "outside configured ELF_MCP_RUN_ROOT" in denied_outside["warnings"][0]
    assert "9.9" not in str(denied_outside)


    omega_1000 = 2.0 * math.pi * 1000.0 / 60.0
    p_out = 0.2 * omega_1000





















    ngsolve_runtime = {
        "schema_version": "elf-ngsolve-runtime-result/v1",
        "results": [
            {"lane": "thermal", "peak_temperature_c": 92.0, "temperature_rise_c": 67.0},
            {"lane": "nvh", "relative_order_separation": 0.25, "order_frequency_hz": 800.0},
            {"lane": "stress", "yield_margin_proxy": 2.1},
        ],
    }











    observable_contract = build_motor_observable_contract("ipm", "dq_inductance")
    assert observable_contract["study"] == "dq_inductance"
    assert "ld_lq" in observable_contract["observables"]
    assert "ld_lq_value" in observable_contract["parser_observable_keys"]
    assert "mtpa" in observable_contract["age_targets"]
    force_contract = build_motor_observable_contract("linear_pm", "force_gap_sweep")
    assert force_contract["study"] == "force_gap_sweep"
    assert "force" in force_contract["observables"]
    assert "force_value" in force_contract["parser_observable_keys"]
    assert "SOL FORC|SOL FORT|SOL FIXB" in force_contract["elf_markers"]["force"]
    assert force_contract["force_result_contract"]["schema_version"] == "elf-python-force-observable-package-contract/v1"
    assert "quantity_dimension" in force_contract["force_result_contract"]["required_metadata"]
    assert "result_set_id" in force_contract["force_result_contract"]["required_metadata"]
    assert "run_artifact_id" in force_contract["force_result_contract"]["required_metadata"]
    assert "result_revision_id" in force_contract["force_result_contract"]["required_metadata"]
    assert "observable_id" in force_contract["force_result_contract"]["required_metadata"]
    assert "N/m" in force_contract["force_result_contract"]["allowed_force_units"]
    assert "parallel_wire_force_result_package_gate" in force_contract["force_result_contract"]["public_gate_candidates"]
    assert "maxwell_stress_surface_package_gate" in force_contract["force_result_contract"]["public_gate_candidates"]
    assert "stale run_artifact_id or result_revision_id" in force_contract["force_result_contract"]["negative_controls"]
    assert "dipole-limit F*s^4 scaling when applicable" in force_contract["validation_checks"]
    assert "force quantity dimension declared before comparison" in force_contract["validation_checks"]
    assert "coaxial_pm_force_gap_sweep" in force_contract["age_targets"]
    force_contract_text = format_motor_observable_contract(force_contract)
    assert "Force Result Package" in force_contract_text
    assert "2d_per_length" in force_contract_text
    assert "parallel_wire_force_result_package_gate" in force_contract_text
    assert "maxwell_stress_surface_package_gate" in force_contract_text
    flux_contract = build_motor_observable_contract("spm", "static_flux_linkage")
    assert "mutual-flux sign and current-scaling gate" in flux_contract["validation_checks"]
    back_emf_contract = build_motor_observable_contract("spm", "back_emf_speed_sweep")
    assert "flux_linkage_back_emf_derivative_gate before Ke export" in back_emf_contract["validation_checks"]
    assert "flux_linkage_back_emf_derivative_gate" in back_emf_contract["age_targets"]
    assert "flux_linkage_back_emf_derivative_gate" in format_motor_observable_contract(back_emf_contract)




    plan_2d = build_meg_generation_plan("2D SPM motor cross-section", dimension="2d")
    assert plan_2d["primary_strategy"] == "netgen_2d"
    assert "llm_2d_template" in plan_2d["alternative_strategies"]
    plan_3d = build_meg_generation_plan("3D WPT shielded coils", dimension="3d")
    assert plan_3d["primary_strategy"] == "iemesh"

    template_2d = build_2d_motor_template("spm", pole_pairs=4, stator_slots=48)
    assert template_2d["schema_version"] == "elf-python-2d-motor-template/v1"
    assert template_2d["meg_generation_path"] == "llm_2d_template_then_netgen_2d_remesh"
    assert any(feature["name"] == "surface_pm_pole" for feature in template_2d["angular_features"])
    assert any("template is a draft" in rule for rule in template_2d["hard_validation_rules"])

    manual = format_python_api_manual(build_python_api_manual("quickstart"))
    assert "ELF/MAGIC Python Facade API Manual" in manual
    assert "LLM Call Order" in manual
    assert "elf_python_deck_lint" in manual
    assert "Cubit mesh export" in manual
    assert "Netgen 2D" in manual
    assert "Product-side Python is reference material" in manual
    assert "elf_product_detect()" in manual
    assert "elf_product_case_check" in manual
    assert "elf_product_run" in manual
    assert "confirm_product_execution=True" in manual
    assert "isolated Python ctypes worker" in manual
    assert "prepares RunRequest only" not in manual
    assert "S:" + "\\" not in manual


def test_public_sample_decks_are_runnable_inputs_only():
    from elf_mcp_server.sample_decks import (
        build_sample_deck_cards,
        build_publication_batch_summary,
        build_cross_validation_summary,
        build_duplicate_audit,
        build_local_simulation_handoff,
        build_mcp_readiness,
        build_motor_readiness,
        build_quality_summary,
        build_observable_contract_summary,
        build_physical_quantity_summary,
        build_validation_matrix,
        build_representative_cards,
        build_team28_cards,
        build_validation_summary,
        format_public_promotion,
        format_cross_validation_summary,
        format_duplicate_audit,
        format_local_simulation_handoff,
        format_mcp_readiness,
        format_motor_readiness,
        format_observable_contract_summary,
        format_physical_quantity_summary,
        format_quality_summary,
        format_validation_matrix,
        format_representative_cards,
        format_validation_summary,
        format_team28_cards,
        list_sample_decks,
        route_sample_decks,
        format_sample_deck_routes,
        search_sample_decks,
        get_sample_deck,
    )
    decks = list_sample_decks()
    assert len(decks) == 2720
    assert sum(1 for d in decks if d["ext"] == "mai") == 1360
    assert sum(1 for d in decks if d["ext"] == "meg") == 1360
    assert any(d["path"] == "application/motor/pm_cosine_pickup_72/pm001/pm001.mai" for d in decks)
    assert any(d["path"] == "application/motor/spm_surface_pm_10/spm001/spm001.mai" for d in decks)
    assert any(d["path"] == "application/motor/srm_switched_reluctance_10/srm001/srm001.mai" for d in decks)
    assert any(d["path"] == "application/motor/induction_cage_10/im001/im001.mai" for d in decks)
    assert any(
        d["path"] == "application/numeric_validation_anchors_10/nva001/nva001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_flum_law_64/nfl001/nfl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_inductance_energy_100/nie001/nie001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_force_torque_100/nft001/nft001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_ac_loss_100/nal001/nal001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_magnetic_circuit_100/nmc001/nmc001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_permanent_magnet_100/npm001/npm001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/numeric_transformer_coupling_100/ntc001/ntc001.mai"
        for d in decks
    )
    assert any(d["path"] == "application/motor/ipm_interior_pm_10/ipm001/ipm001.mai" for d in decks)
    assert any(d["path"] == "application/motor/wound_field_sync_10/wfs001/wfs001.mai" for d in decks)
    assert any(d["path"] == "application/motor/axial_flux_pm_10/afm001/afm001.mai" for d in decks)
    assert any(d["path"] == "application/motor/linear_pm_motor_10/lpm001/lpm001.mai" for d in decks)
    assert any(d["path"] == "application/motor/stepper_motor_10/stm001/stm001.mai" for d in decks)
    assert any(d["path"] == "application/wpt_loop_10/wpl001/wpl001.mai" for d in decks)
    assert any(d["path"] == "application/mri_loop_10/mrl001/mrl001.mai" for d in decks)
    assert any(d["path"] == "application/motor/sr_motor_loop_10/srl001/srl001.mai" for d in decks)
    assert any(d["path"] == "application/motor/spm_loop_10/spl001/spl001.mai" for d in decks)
    assert any(
        d["path"] == "application/ih_induction_heating_10/ihl001/ihl001.mai"
        for d in decks
    )
    assert any(d["path"] == "application/motor/reluctance_motor_10/ryl001/ryl001.mai" for d in decks)
    assert any(d["path"] == "application/motor/hysteresis_motor_10/hyl001/hyl001.mai" for d in decks)
    assert any(
        d["path"] == "application/transformer_loop_10/tfl001/tfl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/accelerator_magnet_10/acl001/acl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/actuator_plunger_10/atl001/atl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/maglev_bearing_10/mvl001/mvl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/magnetic_separator_10/msl001/msl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/eddy_current_brake_10/ebl001/ebl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/ndt_eddy_probe_10/ndl001/ndl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/transformer_core_pickup_12/tf001/tf001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/mri_gradient_shield_12/mri001/mri001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/wpt_coupled_coils_10/wpt001/wpt001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/magnetic_gear_10/mgl001/mgl001.mai"
        for d in decks
    )
    assert any(d["path"] == "application/voice_coil_10/vcl001/vcl001.mai" for d in decks)
    assert any(
        d["path"] == "application/relay_solenoid_10/rsl001/rsl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/hall_sensor_fixture_10/hsl001/hsl001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/electromagnetic_clutch_10/ecl001/ecl001.mai"
        for d in decks
    )
    assert any(d["path"] == "application/wpt_misalignment_10/wpm001/wpm001.mai" for d in decks)
    assert any(
        d["path"] == "application/mri_gradient_sequence_10/mgs001/mgs001.mai"
        for d in decks
    )
    assert any(
        d["path"] == "application/transformer_leakage_10/tlg001/tlg001.mai"
        for d in decks
    )
    assert any(d["path"] == "application/ih_susceptor_ring_10/ihr001/ihr001.mai" for d in decks)
    assert any(
        d["path"] == "application/accelerator_corrector_10/acm001/acm001.mai"
        for d in decks
    )
    manifest_path = os.path.join(
        os.path.dirname(__file__),
        "..",
        "src",
        "elf_mcp_server",
        "public_samples",
        "VALIDATED_MANIFEST.json",
    )
    with open(manifest_path, encoding="ascii") as f:
        manifest = json.load(f)
    assert manifest["total_cases"] == 1360
    assert manifest["total_input_files"] == 2720
    assert len(manifest["families"]) == 48
    assert all(v["validation"] == "passed" for v in manifest["families"].values())
    assert all(v["validation_level"] for v in manifest["families"].values())
    levels = {v["validation_level"] for v in manifest["families"].values()}
    assert levels == {"ngsolve_proxy_energy", "ngsolve_numeric_invariant"}
    assert "ngsolve_proxy_energy_positive" in manifest["families"][
        "application/motor/wound_field_sync_10"
    ]["checks"]
    numeric_manifest = manifest["families"]["application/numeric_validation_anchors_10"]
    assert numeric_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in numeric_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in numeric_manifest["checks"]
    flum_law_manifest = manifest["families"]["application/numeric_flum_law_64"]
    assert flum_law_manifest["cases"] == 64
    assert flum_law_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in flum_law_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in flum_law_manifest["checks"]
    inductance_manifest = manifest["families"]["application/numeric_inductance_energy_100"]
    assert inductance_manifest["cases"] == 100
    assert inductance_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in inductance_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in inductance_manifest["checks"]
    force_manifest = manifest["families"]["application/numeric_force_torque_100"]
    assert force_manifest["cases"] == 100
    assert force_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in force_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in force_manifest["checks"]
    ac_loss_manifest = manifest["families"]["application/numeric_ac_loss_100"]
    assert ac_loss_manifest["cases"] == 100
    assert ac_loss_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in ac_loss_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in ac_loss_manifest["checks"]
    magnetic_circuit_manifest = manifest["families"]["application/numeric_magnetic_circuit_100"]
    assert magnetic_circuit_manifest["cases"] == 100
    assert magnetic_circuit_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in magnetic_circuit_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in magnetic_circuit_manifest["checks"]
    permanent_magnet_manifest = manifest["families"]["application/numeric_permanent_magnet_100"]
    assert permanent_magnet_manifest["cases"] == 100
    assert permanent_magnet_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in permanent_magnet_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in permanent_magnet_manifest["checks"]
    transformer_coupling_manifest = manifest["families"]["application/numeric_transformer_coupling_100"]
    assert transformer_coupling_manifest["cases"] == 100
    assert transformer_coupling_manifest["validation_level"] == "ngsolve_numeric_invariant"
    assert "analytic_flux_invariants_passed" in transformer_coupling_manifest["checks"]
    assert "ngsolve_numeric_invariants_passed" in transformer_coupling_manifest["checks"]
    validation_summary = build_validation_summary()
    assert validation_summary["total_cases"] == 1360
    assert validation_summary["total_input_files"] == 2720
    assert validation_summary["total_families"] == 48
    assert validation_summary["level_counts"]["ngsolve_proxy_energy"]["families"] == 40
    assert validation_summary["level_counts"]["ngsolve_proxy_energy"]["cases"] == 686
    assert validation_summary["level_counts"]["ngsolve_numeric_invariant"]["families"] == 8
    assert validation_summary["level_counts"]["ngsolve_numeric_invariant"]["cases"] == 674
    publication_batches = build_publication_batch_summary()
    assert publication_batches["checkpoint_size"] == 100
    assert publication_batches["total_cases"] == 1360
    assert publication_batches["total_batches"] == 14
    assert publication_batches["full_100_case_batches"] == 13
    assert publication_batches["remainder_cases"] == 60
    assert publication_batches["next_checkpoint_cases"] == 1400
    assert publication_batches["additional_cases_needed_for_next_100_case_checkpoint"] == 40
    validation_text = format_validation_summary(validation_summary)
    assert "1360 cases" in validation_text
    assert "ngsolve_proxy_energy" in validation_text
    assert "not a full absolute field/force/torque/loss agreement suite" in validation_text
    assert "100-case publication checkpoints" in validation_text
    assert "40 additional validated cases would make the next optional increment" in validation_text
    quality_summary = build_quality_summary()
    assert quality_summary["label_counts"]["gold_numeric_invariant"]["cases"] == 674
    assert quality_summary["label_counts"]["silver_observable_contract"]["cases"] == 410
    assert quality_summary["label_counts"]["silver_proxy_energy"]["cases"] == 276
    assert quality_summary["quality_gate_status"] == "PASS"
    assert all(gate["status"] == "PASS" for gate in quality_summary["quality_gates"])
    assert {gate["gate"] for gate in quality_summary["quality_gates"]} >= {
        "paired_mai_meg",
        "exact_sample_pairs_unique",
        "manifest_matches_files",
        "publication_batches_cover_cases",
        "public_boundary_text",
        "no_solver_output_files",
        "application_hierarchy",
        "observable_contract_target_is_410_cases",
        "observable_contract_markers_pass",
    }
    quality_text = format_quality_summary(quality_summary)
    assert "Publication Quality Gates (PASS)" in quality_text
    assert "paired_mai_meg" in quality_text
    assert "manifest_matches_files" in quality_text
    assert "physical_quantity_case_coverage" in quality_text
    assert "gold_physics_anchor_coverage" in quality_text
    assert "gold_numeric_invariant" in quality_text
    assert "silver_observable_contract" in quality_text
    assert "silver_proxy_energy" in quality_text
    gold_quality_text = format_quality_summary(build_quality_summary(label="gold"))
    assert "application/numeric_transformer_coupling_100" in gold_quality_text
    enhanced_quality_text = format_quality_summary(build_quality_summary(label="observable"))
    assert "410 cases" in enhanced_quality_text
    assert "application/motor/pm_square_2pole_pickup_100" in enhanced_quality_text
    observable_contract_summary = build_observable_contract_summary()
    assert observable_contract_summary["observable_contract_gate_status"] == "PASS"
    assert observable_contract_summary["enhanced_cases"] == 410
    assert observable_contract_summary["enhanced_family_count"] == 19
    assert observable_contract_summary["failed_case_count"] == 0
    observable_contract_text = format_observable_contract_summary(observable_contract_summary)
    assert "Observable Contract Gates (PASS)" in observable_contract_text
    assert "public_observable_contract_passed" in observable_contract_text
    assert "application/wpt_misalignment_10" in observable_contract_text
    physics_summary = build_physical_quantity_summary()
    assert physics_summary["physical_gate_status"] == "PASS"
    assert all(gate["status"] == "PASS" for gate in physics_summary["physical_gates"])
    assert physics_summary["quantity_counts"]["flux_linkage"]["cases"] == 1360
    assert physics_summary["quantity_counts"]["flux_linkage"]["gold_cases"] == 674
    assert physics_summary["quantity_counts"]["motor_flux_linkage"]["cases"] == 452
    assert physics_summary["quantity_counts"]["force_torque_gradient"]["gold_cases"] == 100
    assert physics_summary["quantity_counts"]["ac_loss"]["gold_cases"] == 100
    assert physics_summary["quantity_counts"]["permanent_magnet_flux"]["gold_cases"] == 100
    assert physics_summary["quantity_counts"]["transformer_coupling"]["gold_cases"] == 100
    physics_text = format_physical_quantity_summary(physics_summary)
    assert "Physical Quantity Gates (PASS)" in physics_text
    assert "flux_linkage" in physics_text
    assert "transformer_coupling" in physics_text
    force_physics = build_physical_quantity_summary(quantity="force")
    assert force_physics["quantity_counts"]["force_torque_gradient"]["gold_cases"] == 100
    assert any(
        row["family"] == "application/numeric_force_torque_100"
        for row in force_physics["families"]
    )
    cross_validation_summary = build_cross_validation_summary()
    assert cross_validation_summary["cross_validation_gate_status"] == "PASS"
    assert all(
        gate["status"] == "PASS"
        for gate in cross_validation_summary["cross_validation_gates"]
    )
    assert cross_validation_summary["gaps"]["families_without_independent_cross_validation"] == 0
    assert cross_validation_summary["gaps"]["cases_without_independent_cross_validation"] == 0
    assert cross_validation_summary["method_counts"]["ngsolve_proxy_energy_positive"]["cases"] == 686
    assert cross_validation_summary["method_counts"]["ngsolve_numeric_invariants_passed"]["cases"] == 674
    assert cross_validation_summary["method_counts"]["analytic_flux_invariants_passed"]["cases"] == 674
    cross_validation_text = format_cross_validation_summary(cross_validation_summary)
    assert "Cross-Validation Gates (PASS)" in cross_validation_text
    assert "No family is missing independent NGSolve cross-validation" in cross_validation_text
    assert "Silver-To-Gold Upgrade Candidates" in cross_validation_text
    duplicate_audit = build_duplicate_audit()
    assert duplicate_audit["audit_gate_status"] == "PASS"
    assert duplicate_audit["delete_recommendation"] == "no_public_deck_deletion_recommended"
    assert duplicate_audit["exact_pair_duplicate_groups"] == 0
    assert duplicate_audit["exact_pair_delete_candidates"] == 0
    assert duplicate_audit["mai_reuse_groups"] >= 1
    assert duplicate_audit["meg_reuse_groups"] >= 1
    assert any(
        gate["gate"] == "exact_sample_pairs_unique" and gate["status"] == "PASS"
        for gate in duplicate_audit["gates"]
    )
    duplicate_text = format_duplicate_audit(duplicate_audit)
    assert "No exact pair duplicates were found" in duplicate_text
    assert "MCP Collapse Candidates" in duplicate_text
    handoff = build_local_simulation_handoff(
        "SPM motor flux linkage sweep",
        family="spm",
        quantity="motor",
    )
    assert handoff["schema_version"] == "elf-local-simulation-handoff/v1"
    assert handoff["selected_routes"]
    assert handoff["selected_routes"][0]["family"] == "application/motor/spm_surface_pm_10"
    assert handoff["selected_routes"][0]["representative_decks"]
    assert "mai_text or mai_path" in handoff["runner_input_contract"]["required"]
    assert (
        handoff["runner_input_contract"]["execution_policy"]["preferred"]
        == "isolated_python_ctypes_worker"
    )
    assert (
        handoff["runner_input_contract"]["execution_policy"]["avoid"]
        == "Launcher.exe GUI route"
    )
    assert handoff["parser_output_contract"]["primary_files"]["run_log"] == ".mao"
    assert handoff["parser_output_contract"]["primary_files"]["mesh_script_input"] == ".mei"
    assert "flux_linkage_FLUM" in handoff["parser_output_contract"]["parsed_observables"]
    handoff_text = format_local_simulation_handoff(handoff)
    assert "Python ctypes" in handoff_text
    assert "does not bundle" in handoff_text
    assert "Runner Input Contract" in handoff_text
    assert "isolated_python_ctypes_worker" in handoff_text
    assert "primary files" in handoff_text
    assert ".mao" in handoff_text
    assert ".mag" in handoff_text
    assert ".mei" in handoff_text
    forbidden_private_markers = (
        "C:" + "\\temp",
        "C:" + "\\tmp",
        "S:" + "\\",
        "W:" + "\\",
        "_cross" + "val",
    )
    assert not any(marker in handoff_text for marker in forbidden_private_markers)
    linear_handoff = build_local_simulation_handoff(
        "linear PM motor thrust FLUM",
        family="linear",
        quantity="motor",
    )
    assert linear_handoff["selected_routes"][0]["family"] == "application/motor/linear_pm_motor_10"
    linear_handoff_text = format_local_simulation_handoff(linear_handoff)
    assert "isolated_python_ctypes_worker" in linear_handoff_text
    assert ".mao" in linear_handoff_text
    assert ".mag" in linear_handoff_text
    assert ".mei" in linear_handoff_text
    assert not any(marker in linear_handoff_text for marker in forbidden_private_markers)

    motor_replay_families = (
        "application/motor/spm_surface_pm_10",
        "application/motor/ipm_interior_pm_10",
        "application/motor/induction_cage_10",
        "application/motor/srm_switched_reluctance_10",
        "application/motor/axial_flux_pm_10",
    )
    for family_name in motor_replay_families:
        family_decks = list_sample_decks(family=family_name, ext=".mai")
        assert len(family_decks) >= 5
        assert all(row["path"].startswith(family_name + "/") for row in family_decks[:5])
        exact_hits = search_sample_decks(family_name, top_k=3)
        assert exact_hits
        assert exact_hits[0]["family"] == family_name

    assert "Motor Design Loop" in handoff_text
    readiness = build_mcp_readiness()
    assert readiness["readiness"] == "ready_for_tag_push"
    assert all(gate["status"] == "PASS" for gate in readiness["gates"])
    assert any(
        row["name"] == "spm_handoff_routes_to_compact_spm"
        and row["first_family"] == "application/motor/spm_surface_pm_10"
        for row in readiness["route_checks"]
    )
    readiness_text = format_mcp_readiness(readiness)
    assert "ready_for_tag_push" in readiness_text
    assert "Release Steps" in readiness_text
    assert "S:" + "\\" not in readiness_text
    motor_readiness = build_motor_readiness()
    assert motor_readiness["motor_readiness"] == "motor_coverage_needs_attention"
    assert motor_readiness["motor_cases"] == 452
    assert motor_readiness["motor_families"] == 17
    assert motor_readiness["quality_counts"]["silver_observable_contract"] == 9
    assert motor_readiness["quality_counts"]["silver_proxy_energy"] == 8
    assert motor_readiness["validation_counts"]["ngsolve_proxy_energy"] == 17
    assert motor_readiness["gold_numeric_motor_families"] == 0
    assert any(
        gate["gate"] == "motor_gold_numeric_anchors" and gate["status"] == "WARN"
        for gate in motor_readiness["gates"]
    )
    assert any(
        row["name"] == "IPM" and row["families"]
        for row in motor_readiness["archetypes"]
    )
    motor_readiness_text = format_motor_readiness(motor_readiness)
    assert "452 cases across 17 families" in motor_readiness_text
    assert "radia-motor targets" in motor_readiness_text
    assert "S:" + "\\" not in motor_readiness_text
    wide_routes = {
        "BLDC outer rotor motor": "outer_rotor_bldc",
        "axial flux PM face magnet": "afpm",
        "DFIG slip power": "dfig",
        "locked rotor induction current": "locked_rotor_induction",
        "line start pull-in torque": "line_start_induction",
        "stepper motor detent": "stepper",
        "linear PM translator force": "linear_pm",
        "wound field synchronous rotor field": "wound_field_sync",
    }
    matrix_summary = build_validation_matrix()
    assert matrix_summary["validation_matrix_gate_status"] == "PASS"
    assert all(
        gate["status"] == "PASS"
        for gate in matrix_summary["validation_matrix_gates"]
    )
    assert matrix_summary["selected_family_count"] == matrix_summary["total_families"]
    assert matrix_summary["quantities"]["transformer_coupling"]["gold_cases"] == 100
    assert "ngsolve_numeric_invariants_passed" in matrix_summary["quantities"]["transformer_coupling"]["validation_methods"]
    matrix_text = format_validation_matrix(matrix_summary)
    assert "Validation Matrix Gates (PASS)" in matrix_text
    assert "transformer_coupling" in matrix_text
    assert "application/numeric_transformer_coupling_100/ntc001/ntc001.mai" in matrix_text
    transformer_matrix = build_validation_matrix(quantity="transformer", label="gold")
    assert transformer_matrix["selected_family_count"] >= 1
    assert any(
        row["family"] == "application/numeric_transformer_coupling_100"
        for row in transformer_matrix["families"]
    )
    representatives = build_representative_cards()
    assert len(representatives) == 28
    assert representatives[0]["quality_label"] == "silver_observable_contract"
    representative_text = format_representative_cards(representatives)
    assert "why representative" in representative_text
    assert "application/numeric_transformer_coupling_100/ntc001/ntc001.mai" in representative_text
    motor_representatives = build_representative_cards(area="motor")
    promotion_ja = format_public_promotion("ja")
    assert "1360" in promotion_ja
    assert "品質ラベル" in promotion_ja
    assert "solver 出力" in promotion_ja
    promotion_en = format_public_promotion("en")
    assert "1360 public runnable" in promotion_en
    numeric_summary = build_validation_summary(family="numeric_validation")
    assert numeric_summary["selected_family_count"] == 1
    assert numeric_summary["families"][0]["family"] == "application/numeric_validation_anchors_10"
    numeric_text = format_validation_summary(numeric_summary)
    assert "analytic_flux_invariants_passed" in numeric_text
    flum_law_summary = build_validation_summary(family="numeric_flum_law")
    assert flum_law_summary["selected_family_count"] == 1
    assert flum_law_summary["families"][0]["family"] == "application/numeric_flum_law_64"
    assert flum_law_summary["families"][0]["cases"] == 64
    inductance_summary = build_validation_summary(family="numeric_inductance_energy")
    assert inductance_summary["selected_family_count"] == 1
    assert inductance_summary["families"][0]["family"] == "application/numeric_inductance_energy_100"
    assert inductance_summary["families"][0]["cases"] == 100
    force_summary = build_validation_summary(family="numeric_force_torque")
    assert force_summary["selected_family_count"] == 1
    assert force_summary["families"][0]["family"] == "application/numeric_force_torque_100"
    assert force_summary["families"][0]["cases"] == 100
    ac_loss_summary = build_validation_summary(family="numeric_ac_loss")
    assert ac_loss_summary["selected_family_count"] == 1
    assert ac_loss_summary["families"][0]["family"] == "application/numeric_ac_loss_100"
    assert ac_loss_summary["families"][0]["cases"] == 100
    magnetic_circuit_summary = build_validation_summary(family="numeric_magnetic_circuit")
    assert magnetic_circuit_summary["selected_family_count"] == 1
    assert magnetic_circuit_summary["families"][0]["family"] == "application/numeric_magnetic_circuit_100"
    assert magnetic_circuit_summary["families"][0]["cases"] == 100
    permanent_magnet_summary = build_validation_summary(family="numeric_permanent_magnet")
    assert permanent_magnet_summary["selected_family_count"] == 1
    assert permanent_magnet_summary["families"][0]["family"] == "application/numeric_permanent_magnet_100"
    assert permanent_magnet_summary["families"][0]["cases"] == 100
    transformer_coupling_summary = build_validation_summary(family="numeric_transformer_coupling")
    assert transformer_coupling_summary["selected_family_count"] == 1
    assert transformer_coupling_summary["families"][0]["family"] == "application/numeric_transformer_coupling_100"
    assert transformer_coupling_summary["families"][0]["cases"] == 100
    hits = search_sample_decks("HBCN FLUM", ext="mai")
    assert hits
    assert hits[0]["path"].endswith(".mai")
    transformer_hits = search_sample_decks("transformer FLUM", ext="mai")
    assert transformer_hits
    transformer_coupling_hits = search_sample_decks("transformer coupling turns ratio HBCU FLUM", ext="mai")
    assert transformer_coupling_hits
    assert transformer_coupling_hits[0]["path"].startswith("application/numeric_transformer_coupling_100")
    mri_hits = search_sample_decks("MRI OHM2 FREQ", ext="mai")
    assert mri_hits
    assert mri_hits[0]["path"].startswith("application/mri")
    im_hits = search_sample_decks("induction motor cage OHM2 FLUM", top_k=20, ext="mai")
    assert im_hits
    assert any(h["path"].startswith("application/motor/induction_cage_10") for h in im_hits)
    spm_hits = search_sample_decks("SPM HBRM FLUM", top_k=20, ext="mai")
    assert spm_hits
    assert any(h["path"].startswith("application/motor/spm_surface_pm_10") for h in spm_hits)
    srm_hits = search_sample_decks("SRM reluctance FLUM", top_k=20, ext="mai")
    assert srm_hits
    assert any(h["path"].startswith("application/motor/srm_switched_reluctance_10") for h in srm_hits)
    spm_route = route_sample_decks("SPM motor flux linkage sweep", limit=3)
    assert spm_route[0]["family"] == "application/motor/spm_surface_pm_10"
    numeric_hits = search_sample_decks("numeric validation anchor current scaling FLUM", ext="mai")
    assert numeric_hits
    assert numeric_hits[0]["path"].startswith("application/numeric_validation_anchors_10")
    flum_law_hits = search_sample_decks("FLUM law superposition", ext="mai")
    assert flum_law_hits
    assert flum_law_hits[0]["path"].startswith("application/numeric_flum_law_64")
    inductance_hits = search_sample_decks("inductance co-energy FLUM turn scaling", ext="mai")
    assert inductance_hits
    assert inductance_hits[0]["path"].startswith("application/numeric_inductance_energy_100")
    force_hits = search_sample_decks("force torque co-energy gradient", ext="mai")
    assert force_hits
    assert force_hits[0]["path"].startswith("application/numeric_force_torque_100")
    ac_loss_hits = search_sample_decks("AC loss frequency square OHM2", ext="mai")
    assert ac_loss_hits
    assert ac_loss_hits[0]["path"].startswith("application/numeric_ac_loss_100")
    magnetic_circuit_hits = search_sample_decks("magnetic circuit air gap HBCU", ext="mai")
    assert magnetic_circuit_hits
    assert magnetic_circuit_hits[0]["path"].startswith("application/numeric_magnetic_circuit_100")
    permanent_magnet_hits = search_sample_decks("permanent magnet HBRM polarity FLUM", ext="mai")
    assert permanent_magnet_hits
    assert permanent_magnet_hits[0]["path"].startswith("application/numeric_permanent_magnet_100")
    route = route_sample_decks("I want an IPM hairpin motor flux linkage deck", limit=3)
    assert route
    route_text = format_sample_deck_routes(route, "IPM hairpin motor flux linkage")
    assert "elf_sample_decks_playbook" in route_text
    wpt_route = route_sample_decks("WPT misalignment with a conducting shield", limit=2)
    assert wpt_route[0]["family"] == "application/wpt_misalignment_10"
    outer_route = route_sample_decks("BLDC outer rotor motor", limit=2)
    transformer_static_route = route_sample_decks("single phase transformer static", limit=2)
    ccore_route = route_sample_decks("benchmark C-core magnet", limit=2)
    numeric_route = route_sample_decks("numeric validation anchor FLUM invariant", limit=2)
    assert numeric_route[0]["family"] == "application/numeric_validation_anchors_10"
    flum_law_route = route_sample_decks("FLUM law current linearity superposition", limit=2)
    assert flum_law_route[0]["family"] == "application/numeric_flum_law_64"
    inductance_route = route_sample_decks("inductance co-energy FLUM turn scaling", limit=2)
    assert inductance_route[0]["family"] == "application/numeric_inductance_energy_100"
    force_route = route_sample_decks("force torque co-energy gradient", limit=2)
    assert force_route[0]["family"] == "application/numeric_force_torque_100"
    ac_loss_route = route_sample_decks("AC loss frequency square OHM2", limit=2)
    assert ac_loss_route[0]["family"] == "application/numeric_ac_loss_100"
    magnetic_circuit_route = route_sample_decks("magnetic circuit air gap HBCU", limit=2)
    assert magnetic_circuit_route[0]["family"] == "application/numeric_magnetic_circuit_100"
    permanent_magnet_route = route_sample_decks("permanent magnet HBRM polarity FLUM", limit=2)
    assert permanent_magnet_route[0]["family"] == "application/numeric_permanent_magnet_100"
    transformer_coupling_route = route_sample_decks("transformer coupling turns ratio HBCU FLUM", limit=2)
    assert transformer_coupling_route[0]["family"] == "application/numeric_transformer_coupling_100"
    wound_route = route_sample_decks("wound-field synchronous motor rotor field", limit=2)
    assert wound_route[0]["family"] == "application/motor/wound_field_sync_10"
    stepper_route = route_sample_decks("stepper motor detent angle", limit=2)
    assert stepper_route[0]["family"] == "application/motor/stepper_motor_10"
    wpt_hits = search_sample_decks("WPT MOMC FLUM", ext="mai")
    assert wpt_hits
    assert wpt_hits[0]["path"].startswith("application/wpt_coupled_coils_10")
    wpt_loop_hits = search_sample_decks("Loop10 WPT MOMC FLUM", ext="mai")
    assert wpt_loop_hits
    assert wpt_loop_hits[0]["path"].startswith("application/wpt_loop_10")
    mri_loop_hits = search_sample_decks("Loop10 MRI OHM2 FREQ", ext="mai")
    assert mri_loop_hits
    assert mri_loop_hits[0]["path"].startswith("application/mri_loop_10")
    sr_loop_hits = search_sample_decks("SR-motor reluctance FLUM", ext="mai")
    assert sr_loop_hits
    assert sr_loop_hits[0]["path"].startswith("application/motor/sr_motor_loop_10")
    spm_loop_hits = search_sample_decks("Loop10 SPM HBRM FLUM", ext="mai")
    assert spm_loop_hits
    assert spm_loop_hits[0]["path"].startswith("application/motor/spm_loop_10")
    ih_hits = search_sample_decks("IH induction-heating MOMC", ext="mai")
    assert ih_hits
    assert ih_hits[0]["path"].startswith("application/ih_induction_heating_10")
    reluctance_hits = search_sample_decks("reluctance motor synchronous saliency", ext="mai")
    assert reluctance_hits
    assert reluctance_hits[0]["path"].startswith("application/motor/reluctance_motor_10")
    hysteresis_hits = search_sample_decks("hysteresis motor high-coercivity", ext="mai")
    assert hysteresis_hits
    assert hysteresis_hits[0]["path"].startswith("application/motor/hysteresis_motor_10")
    transformer_loop_hits = search_sample_decks("Loop10 transformer FLUM", ext="mai")
    assert transformer_loop_hits
    assert transformer_loop_hits[0]["path"].startswith("application/transformer_loop_10")
    accelerator_hits = search_sample_decks("accelerator electromagnet FLUM", ext="mai")
    assert accelerator_hits
    assert accelerator_hits[0]["path"].startswith("application/accelerator_magnet_10")
    actuator_hits = search_sample_decks("Loop11 actuator plunger FLUM", ext="mai")
    assert actuator_hits
    assert actuator_hits[0]["path"].startswith("application/actuator_plunger_10")
    maglev_hits = search_sample_decks("Loop11 maglev bearing FLUM", ext="mai")
    assert maglev_hits
    assert maglev_hits[0]["path"].startswith("application/maglev_bearing_10")
    separator_hits = search_sample_decks("Loop11 magnetic separator FLUM", ext="mai")
    assert separator_hits
    assert separator_hits[0]["path"].startswith("application/magnetic_separator_10")
    brake_hits = search_sample_decks("Loop11 eddy-current brake OHM2", ext="mai")
    assert brake_hits
    assert brake_hits[0]["path"].startswith("application/eddy_current_brake_10")
    ndt_hits = search_sample_decks("Loop11 NDT eddy-current probe OHM2", ext="mai")
    assert ndt_hits
    assert ndt_hits[0]["path"].startswith("application/ndt_eddy_probe_10")
    gear_hits = search_sample_decks("Loop12 magnetic gear HBCN FLUM", ext="mai")
    assert gear_hits
    assert gear_hits[0]["path"].startswith("application/magnetic_gear_10")
    voice_hits = search_sample_decks("Loop12 voice-coil actuator FLUM", ext="mai")
    assert voice_hits
    assert voice_hits[0]["path"].startswith("application/voice_coil_10")
    relay_hits = search_sample_decks("Loop12 relay solenoid FLUM", ext="mai")
    assert relay_hits
    assert relay_hits[0]["path"].startswith("application/relay_solenoid_10")
    hall_hits = search_sample_decks("Loop12 Hall-sensor fixture FLUM", ext="mai")
    assert hall_hits
    assert hall_hits[0]["path"].startswith("application/hall_sensor_fixture_10")
    clutch_hits = search_sample_decks("Loop12 electromagnetic clutch OHM2", ext="mai")
    assert clutch_hits
    assert clutch_hits[0]["path"].startswith("application/electromagnetic_clutch_10")
    pm001 = get_sample_deck("application/motor/pm_cosine_pickup_72/pm001/pm001.mai")
    pm001_legacy = get_sample_deck("motor/pm_cosine_pickup_72/pm001/pm001.mai")
    assert pm001_legacy["path"] == "application/motor/pm_cosine_pickup_72/pm001/pm001.mai"
    text = pm001["text"]
    assert "USE  MAGIC" in text
    assert "HBCN 1 0 1" in text
    assert "HBCN 2 0 2" in text
    assert "FLUM  49" in text
    cards = build_sample_deck_cards(limit=1360)
    assert len(cards) == 1360
    spm_cards = build_sample_deck_cards(limit=20, family="spm_surface_pm_10")
    assert len(spm_cards) == 10
    assert "spm" in spm_cards[0]["tags"]
    assert "MWL8T" in spm_cards[0]["elements"]
    srm_cards = build_sample_deck_cards(limit=20, family="srm_switched_reluctance_10")
    assert len(srm_cards) == 10
    assert "srm" in srm_cards[0]["tags"]
    assert "MMB8T" in srm_cards[0]["elements"]
    induction_cards = build_sample_deck_cards(limit=20, family="induction_cage_10")
    assert len(induction_cards) == 10
    assert "induction" in induction_cards[0]["tags"]
    assert "MAB8T" in induction_cards[0]["elements"]
    transformer_cards = build_sample_deck_cards(limit=20, family="transformer_core_pickup_12")
    assert len(transformer_cards) == 12
    assert "transformer" in transformer_cards[0]["tags"]
    mri_cards = build_sample_deck_cards(limit=20, family="mri_gradient_shield_12")
    assert len(mri_cards) == 12
    assert "MAB8T" in mri_cards[0]["elements"]
    wpt_cards = build_sample_deck_cards(limit=20, family="wpt_coupled_coils_10")
    assert len(wpt_cards) == 10
    assert "wpt" in wpt_cards[0]["tags"]
    assert "MCL8T" in wpt_cards[0]["elements"]
    expected_family_lengths = {
        "application/numeric_flum_law_64": 64,
        "application/numeric_inductance_energy_100": 100,
        "application/numeric_force_torque_100": 100,
        "application/numeric_ac_loss_100": 100,
        "application/numeric_magnetic_circuit_100": 100,
        "application/numeric_permanent_magnet_100": 100,
        "application/numeric_transformer_coupling_100": 100,
    }
    loop_family_checks = [('application/wpt_loop_10', 'wpt', 'MCL8T'),
     ('application/mri_loop_10', 'mri', 'MAB8T'),
     ('application/motor/sr_motor_loop_10', 'sr-motor', 'MMB8T'),
     ('application/motor/spm_loop_10', 'spm', 'MWL8T'),
     ('application/ih_induction_heating_10', 'ih', 'MAB8T'),
     ('application/motor/reluctance_motor_10', 'reluctance', 'MMB8T'),
     ('application/motor/hysteresis_motor_10', 'hysteresis', 'MMB8T'),
     ('application/transformer_loop_10', 'transformer', 'MCL8T'),
     ('application/accelerator_magnet_10', 'accelerator', 'MMB8T'),
     ('application/actuator_plunger_10', 'actuator', 'MMB8T'),
     ('application/maglev_bearing_10', 'maglev', 'MMB8T'),
     ('application/magnetic_separator_10', 'separator', 'MWL8T'),
     ('application/eddy_current_brake_10', 'brake', 'MAB8T'),
     ('application/ndt_eddy_probe_10', 'ndt', 'MAB8T'),
     ('application/magnetic_gear_10', 'magnetic-gear', 'MWL8T'),
     ('application/voice_coil_10', 'voice-coil', 'MCL8T'),
     ('application/relay_solenoid_10', 'relay', 'MMB8T'),
     ('application/hall_sensor_fixture_10', 'hall-sensor', 'MWL8T'),
     ('application/electromagnetic_clutch_10', 'clutch', 'MAB8T'),
     ('application/motor/ipm_interior_pm_10', 'ipm', 'MWL8T'),
     ('application/motor/wound_field_sync_10', 'wound-field', 'MCL8T'),
     ('application/motor/axial_flux_pm_10', 'afpm', 'MWL8T'),
     ('application/motor/linear_pm_motor_10', 'linear-pm', 'MWL8T'),
     ('application/motor/stepper_motor_10', 'stepper', 'MWL8T'),
     ('application/wpt_misalignment_10', 'misalignment', 'MAB8T'),
     ('application/mri_gradient_sequence_10', 'gradient-sequence', 'MAB8T'),
     ('application/transformer_leakage_10', 'leakage', 'MMB8T'),
     ('application/ih_susceptor_ring_10', 'susceptor', 'MAB8T'),
     ('application/accelerator_corrector_10', 'corrector', 'MMB8T'),
     ('application/numeric_validation_anchors_10', 'numeric-validation', 'MCL8T'),
     ('application/numeric_flum_law_64', 'flum-law', 'MCL8T'),
     ('application/numeric_inductance_energy_100', 'inductance', 'MCL8T'),
     ('application/numeric_force_torque_100', 'force', 'MCL8T'),
     ('application/numeric_ac_loss_100', 'ac-loss', 'MAB8T'),
     ('application/numeric_magnetic_circuit_100', 'magnetic-circuit', 'MMB8T'),
     ('application/numeric_permanent_magnet_100', 'permanent-magnet', 'MWL8T'),
     ('application/numeric_transformer_coupling_100', 'transformer-coupling', 'MMB8T')]
    for family, tag, element in loop_family_checks:
        family_cards = build_sample_deck_cards(limit=120, family=family)
        expected_len = expected_family_lengths.get(family, 10)
        assert len(family_cards) == expected_len
        assert tag in family_cards[0]["tags"]
        assert element in family_cards[0]["elements"]
    team28 = build_team28_cards()
    assert len(team28) == 28
    team28_text = format_team28_cards(team28)
    assert "Python-interface seed manifest" in team28_text
    assert "normal ELF GUI/CLI" in team28_text
    assert "outside this documentation MCP server" in team28_text
    assert "pm_square_2pole_pickup_100" in team28_text
    combined = "\n".join(get_sample_deck(d["path"])["text"] for d in decks)
    forbidden = (
        "C:" + "\\temp",
        "S:" + "\\",
        "_cross" + "val",
        ".mag",
        ".mao",
        ".mat",
        ".mac",
    )
    assert not any(token in combined for token in forbidden)


def test_public_policy_lint_passes():
    from pathlib import Path

    from elf_mcp_server.policy_lint import (
        SAMPLE_OUTPUT_SUFFIXES,
        run_policy_lint,
    )

    repo = Path(__file__).resolve().parents[1]
    assert ".mag" in SAMPLE_OUTPUT_SUFFIXES
    assert ".mao" in SAMPLE_OUTPUT_SUFFIXES
    assert run_policy_lint(repo) == []


def test_source_native_loop_policy_public_safe():
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    doc = (repo / "docs" / "SOURCE_NATIVE_LOOP_POLICY.md").read_text(encoding="utf-8")
    assert "source_native_example" in doc
    assert "public sample decks" in doc
    assert "public validation level" in doc
    assert "Product/private solver replay remains outside" in doc
    assert "Learning Closure Gate" in doc
    assert "result_artifact_id" in doc
    assert "verification.source_tool" in doc
    forbidden = ("S:" + "\\", "C:" + "\\temp", "_cross" + "val")
    assert not any(marker in doc for marker in forbidden)


def test_usage_topic_nonempty():
    from elf_mcp_server.elf_knowledge import get_elf_documentation
    assert len(get_elf_documentation("overview")) > 100


def test_force_gap_contract_topic_public_safe():
    from elf_mcp_server.elf_knowledge import get_elf_documentation

    doc = get_elf_documentation("force_gap_contract")
    assert "coaxial_pm_force_gap_sweep_gate" in doc
    assert "gap_m" in doc
    assert "force_N" in doc
    assert "result_set_id" in doc
    assert "observable_id" in doc
    assert "quantity_dimension" in doc
    assert "N/m" in doc
    assert "SOL FORT" in doc
    assert "1/g^4" in doc
    assert "product result files" in doc
    assert "S:" + "\\" not in doc
    assert "C:" + "\\temp" not in doc
    assert "_cross" + "val" not in doc


def test_maxwell_stress_surface_package_topic_public_safe():
    from elf_mcp_server.elf_knowledge import get_elf_documentation

    doc = get_elf_documentation("maxwell_stress_surface_package")
    assert "maxwell_stress_surface_package_gate" in doc
    assert "stress_surface_id" in doc
    assert "result_set_id" in doc
    assert "observable_id" in doc
    assert "fort_z_force" in doc
    assert "package `axis`" in doc
    assert "closed_surface" in doc
    assert "normal_orientation" in doc
    assert "expected_normal_orientation" in doc
    assert "formulation_id" in doc
    assert "kernel_family" in doc
    assert "singular_treatment" in doc
    assert "expects a formulation or kernel" in doc
    assert "sign_convention" in doc
    assert "quantity_dimension" in doc
    assert "N/m" in doc
    assert "SOL FORT" in doc
    assert "product result files" in doc
    assert "S:" + "\\" not in doc
    assert "C:" + "\\temp" not in doc
    assert "_cross" + "val" not in doc


def test_motor_radia_bridge_topic_public_safe():
    from elf_mcp_server.elf_knowledge import get_elf_documentation
    doc = get_elf_documentation("motor_radia_bridge")
    assert "air-gap field" in doc
    assert "MCL8T" in doc
    assert "MCM4T" in doc
    assert "M1MF" in doc
    assert "SOL FORT" in doc
    assert "SOL FIXA" in doc
    assert "passive pickup coil" in doc
    assert "FLUM <pickup_mid>" in doc
    assert "PM-only pickup examples" in doc
    assert "S:" + "\\" not in doc
    assert "C:" + "\\temp" not in doc
    assert "_cross" + "val" not in doc


def test_recipe_tools_public_safe():
    from elf_mcp_server.recipes import (
        list_recipes,
        search_recipes,
        get_recipe,
        format_recipe,
        plan_workflow,
    )
    recipes = list_recipes(tag="motor")
    assert any(r.name == "passive_flum_pickup" for r in recipes)
    assert any(r.name == "maxwell_torque_surface" for r in recipes)
    matches = search_recipes("back EMF pickup", top_k=3)
    assert matches
    assert matches[0][1].name == "passive_flum_pickup"
    recipe = get_recipe("mutual_flux_current_pickup")
    text = format_recipe(recipe)
    plan = plan_workflow("cogging torque sweep")
    combined = text + plan
    assert "FLUM <pickup_mid>" in combined
    assert "maxwell_torque_surface" in combined
    assert "C:\\" not in combined
    assert "_cross" + "val" not in combined
