"""Metadata-only contract for replayed magnetic-force method profiles."""

from __future__ import annotations

import json

from .force_method_profile_identity_checks import (
    _bem_panel_replay_identity_ok,
    _bibliography_evidence_identity_ok,
    _bilingual_citation_identity_ok,
    _command_alias_platform_identity_ok,
    _command_grammar_identity_ok,
    _command_option_schema_identity_ok,
    _document_equation_identity_ok,
    _document_evidence_identity_ok,
    _document_glossary_identity_ok,
    _document_index_identity_ok,
    _document_option_identity_ok,
    _document_table_identity_ok,
    _import_remap_identity_ok,
    _input_region_reference_identity_ok,
    _input_schema_identity_ok,
    _mag_block_record_identity_ok,
    _mag_material_variable_record_identity_ok,
    _mao_output_identity_ok,
    _mao_record_schema_identity_ok,
    _mao_section_schema_identity_ok,
    _mao_stepped_parameter_table_identity_ok,
    _mao_table_graph_identity_ok,
    _mao_transient_table_identity_ok,
    _mao_vector_schema_identity_ok,
    _mesh_region_material_replay_identity_ok,
    _nonlinear_bh_replay_identity_ok,
    _nonlinear_material_replay_identity_ok,
    _public_query_citation_identity_ok,
    _public_query_identity_ok,
    _result_table_identity_ok,
    _solver_matrix_replay_identity_ok,
    _solver_result_lineage_identity_ok,
    _symmetry_plane_replay_identity_ok,
    _v43_scalar_potential_identity_ok,
    _v43_virtual_displacement_identity_ok,
    _vector_output_identity_ok,
)
from .force_method_profile_run_checks import (
    _CASE_ROLES,
    _EXPECTED_SOURCE_NAMES,
    _OUTPUT_ROLES,
    _bem_panel_material_region_matches_model_generation,
    _coil_group_map_matches_current_numbering,
    _force_method_profile_matches_generation,
    _force_surface_orientation_matches_remesh,
    _headless_result_finalization_matches_generation,
    _hysteresis_curve_branch_units_match_region_generation,
    _linear_motor_terminal_sequence_matches_job,
    _mao_case_result_matches_generation,
    _mao_floating_precision_record_layout_matches,
    _mao_record_count_trailer_matches_current_body,
    _mao_record_precision_matches_header,
    _mao_record_stride_alignment_matches_section,
    _mao_result_matches_live_model_digest,
    _mao_section_endian_marker_matches_decoder,
    _mao_section_offset_alignment_matches_payload,
    _mao_subcase_selection_matches_current_run,
    _mao_terminal_matches_current_job,
    _mao_terminal_record_flushed,
    _material_curve_region_map_matches_model_reorder,
    _material_id_table_matches_current_model,
    _material_region_property_table_matches_unit_index_generation,
    _material_temperature_interpolation_matches_table,
    _mesh_result_matches_entity_map_generation,
    _nonlinear_history_residual_scaling_matches_mesh,
    _nonlinear_scaled_residual_matches_current_iteration,
    _opened_result_matches_session_model,
    _output_artifacts_complete,
    _output_record_matches_version_endian_length_generation,
    _position_sweep_force_rows_match_generation,
    _process_lifecycle_closes,
    _public_artifact_manifest_is_bounded,
    _result_manifest_matches_generation,
    _result_material_matches_current_generation,
    _result_observables_match_frame_unit_generation,
    _run_result_iteration_table_matches_solver_generation,
    _source_manifest_complete,
    _terminal_convergence_matches_final_material_update,
    _terminal_convergence_recorded,
    _winding_matches_turn_current_phase_region_generation,
)


def force_method_profile_contract_gate(summary_json: str) -> dict:
    """Validate deck roles and GUI-free replay metadata without opening files."""
    try:
        summary = json.loads(summary_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"summary_json must be valid JSON: {exc.msg}") from exc
    if not isinstance(summary, dict):
        raise ValueError("summary_json must decode to an object")

    deck_roles = summary.get("deck_roles")
    if not isinstance(deck_roles, list) or len(deck_roles) != 3:
        raise ValueError("deck_roles must contain exactly three records")
    indexed_decks = {
        str(row.get("role", "")): row for row in deck_roles if isinstance(row, dict)
    }
    if set(indexed_decks) != set(_CASE_ROLES):
        raise ValueError(f"deck roles must be exactly {sorted(_CASE_ROLES)}")

    runs = summary.get("runs")
    if not isinstance(runs, list) or len(runs) != 6:
        raise ValueError("runs must contain exactly six records")

    expected_shapes = {
        "element_force": (6, 0),
        "maxwell_stress": (0, 6),
        "combined_methods": (6, 6),
    }
    role_replays: dict[str, set[int]] = {role: set() for role in _CASE_ROLES}
    run_contracts: list[bool] = []
    output_artifact_contracts: list[bool] = []
    process_lifecycle_contracts: list[bool] = []
    mao_flush_contracts: list[bool] = []
    session_model_contracts: list[bool] = []
    material_generation_contracts: list[bool] = []
    convergence_record_contracts: list[bool] = []
    terminal_job_contracts: list[bool] = []
    surface_orientation_contracts: list[bool] = []
    model_digest_contracts: list[bool] = []
    terminal_sequence_contracts: list[bool] = []
    subcase_selection_contracts: list[bool] = []
    convergence_material_contracts: list[bool] = []
    mao_record_count_trailer_contracts: list[bool] = []
    nonlinear_scaled_residual_contracts: list[bool] = []
    mao_record_precision_contracts: list[bool] = []
    material_id_table_contracts: list[bool] = []
    mao_section_offset_contracts: list[bool] = []
    material_temperature_interpolation_contracts: list[bool] = []
    mao_floating_precision_layout_contracts: list[bool] = []
    nonlinear_history_scaling_mesh_contracts: list[bool] = []
    mao_section_endian_marker_contracts: list[bool] = []
    coil_group_map_numbering_contracts: list[bool] = []
    mao_record_stride_alignment_contracts: list[bool] = []
    material_curve_region_map_contracts: list[bool] = []
    hysteresis_curve_region_contracts: list[bool] = []
    run_result_iteration_table_contracts: list[bool] = []
    material_region_property_table_contracts: list[bool] = []
    result_observable_frame_unit_contracts: list[bool] = []
    output_record_layout_contracts: list[bool] = []
    winding_input_contracts: list[bool] = []
    bem_panel_region_contracts: list[bool] = []
    position_sweep_force_contracts: list[bool] = []
    mao_case_result_contracts: list[bool] = []
    mesh_result_entity_map_contracts: list[bool] = []
    force_method_profile_generation_contracts: list[bool] = []
    headless_result_finalization_contracts: list[bool] = []
    result_manifest_generation_contracts: list[bool] = []
    public_artifact_boundary_contracts: list[bool] = []
    document_index_contracts: list[bool] = []
    public_query_contracts: list[bool] = []
    document_evidence_contracts: list[bool] = []
    public_query_citation_contracts: list[bool] = []
    document_glossary_contracts: list[bool] = []
    bibliography_evidence_contracts: list[bool] = []
    command_option_schema_contracts: list[bool] = []
    mao_section_schema_contracts: list[bool] = []
    command_alias_platform_contracts: list[bool] = []
    mao_vector_schema_contracts: list[bool] = []
    mao_record_schema_contracts: list[bool] = []
    solver_result_lineage_contracts: list[bool] = []
    mag_block_record_contracts: list[bool] = []
    mao_stepped_parameter_table_contracts: list[bool] = []
    mag_material_variable_record_contracts: list[bool] = []
    mao_transient_table_contracts: list[bool] = []
    mao_table_graph_contracts: list[bool] = []
    document_option_contracts: list[bool] = []
    input_schema_contracts: list[bool] = []
    bilingual_citation_contracts: list[bool] = []
    document_equation_contracts: list[bool] = []
    input_region_reference_contracts: list[bool] = []
    mao_output_identity_contracts: list[bool] = []
    document_table_identity_contracts: list[bool] = []
    command_grammar_identity_contracts: list[bool] = []
    vector_output_identity_contracts: list[bool] = []
    result_table_identity_contracts: list[bool] = []
    import_remap_identity_contracts: list[bool] = []
    solver_matrix_replay_contracts: list[bool] = []
    symmetry_plane_replay_contracts: list[bool] = []
    nonlinear_bh_replay_contracts: list[bool] = []
    mesh_region_material_replay_contracts: list[bool] = []
    bem_panel_replay_contracts: list[bool] = []
    nonlinear_material_replay_contracts: list[bool] = []
    v43_scalar_potential_contracts: list[bool] = []
    v43_virtual_displacement_contracts: list[bool] = []
    for run in runs:
        if not isinstance(run, dict):
            run_contracts.append(False)
            output_artifact_contracts.append(False)
            process_lifecycle_contracts.append(False)
            mao_flush_contracts.append(False)
            session_model_contracts.append(False)
            material_generation_contracts.append(False)
            convergence_record_contracts.append(False)
            terminal_job_contracts.append(False)
            surface_orientation_contracts.append(False)
            model_digest_contracts.append(False)
            terminal_sequence_contracts.append(False)
            subcase_selection_contracts.append(False)
            convergence_material_contracts.append(False)
            mao_record_count_trailer_contracts.append(False)
            nonlinear_scaled_residual_contracts.append(False)
            mao_record_precision_contracts.append(False)
            material_id_table_contracts.append(False)
            mao_section_offset_contracts.append(False)
            material_temperature_interpolation_contracts.append(False)
            mao_floating_precision_layout_contracts.append(False)
            nonlinear_history_scaling_mesh_contracts.append(False)
            mao_section_endian_marker_contracts.append(False)
            coil_group_map_numbering_contracts.append(False)
            mao_record_stride_alignment_contracts.append(False)
            material_curve_region_map_contracts.append(False)
            hysteresis_curve_region_contracts.append(False)
            run_result_iteration_table_contracts.append(False)
            material_region_property_table_contracts.append(False)
            result_observable_frame_unit_contracts.append(False)
            output_record_layout_contracts.append(False)
            winding_input_contracts.append(False)
            bem_panel_region_contracts.append(False)
            position_sweep_force_contracts.append(False)
            mao_case_result_contracts.append(False)
            mesh_result_entity_map_contracts.append(False)
            force_method_profile_generation_contracts.append(False)
            headless_result_finalization_contracts.append(False)
            result_manifest_generation_contracts.append(False)
            public_artifact_boundary_contracts.append(False)
            document_index_contracts.append(False)
            public_query_contracts.append(False)
            document_evidence_contracts.append(False)
            public_query_citation_contracts.append(False)
            document_glossary_contracts.append(False)
            bibliography_evidence_contracts.append(False)
            command_option_schema_contracts.append(False)
            mao_section_schema_contracts.append(False)
            command_alias_platform_contracts.append(False)
            mao_vector_schema_contracts.append(False)
            mao_record_schema_contracts.append(False)
            solver_result_lineage_contracts.append(False)
            mag_block_record_contracts.append(False)
            mao_stepped_parameter_table_contracts.append(False)
            mag_material_variable_record_contracts.append(False)
            mao_transient_table_contracts.append(False)
            mao_table_graph_contracts.append(False)
            document_option_contracts.append(False)
            input_schema_contracts.append(False)
            bilingual_citation_contracts.append(False)
            document_equation_contracts.append(False)
            input_region_reference_contracts.append(False)
            mao_output_identity_contracts.append(False)
            document_table_identity_contracts.append(False)
            command_grammar_identity_contracts.append(False)
            vector_output_identity_contracts.append(False)
            result_table_identity_contracts.append(False)
            import_remap_identity_contracts.append(False)
            solver_matrix_replay_contracts.append(False)
            symmetry_plane_replay_contracts.append(False)
            nonlinear_bh_replay_contracts.append(False)
            mesh_region_material_replay_contracts.append(False)
            bem_panel_replay_contracts.append(False)
            nonlinear_material_replay_contracts.append(False)
            v43_scalar_potential_contracts.append(False)
            v43_virtual_displacement_contracts.append(False)
            continue
        role = str(run.get("role", ""))
        parsed_rows = run.get("parsed_rows")
        parsed_rows = parsed_rows if isinstance(parsed_rows, dict) else {}
        output_roles = run.get("output_roles")
        output_roles = output_roles if isinstance(output_roles, dict) else {}
        expected_shape = expected_shapes.get(role)
        try:
            replay_id = int(run.get("replay", -1))
        except (TypeError, ValueError):
            replay_id = -1
        if role in role_replays:
            role_replays[role].add(replay_id)
        output_artifact_contracts.append(_output_artifacts_complete(run))
        process_lifecycle_contracts.append(_process_lifecycle_closes(run))
        mao_flush_contracts.append(_mao_terminal_record_flushed(run))
        session_model_contracts.append(_opened_result_matches_session_model(run))
        material_generation_contracts.append(
            _result_material_matches_current_generation(run)
        )
        convergence_record_contracts.append(_terminal_convergence_recorded(run))
        terminal_job_contracts.append(_mao_terminal_matches_current_job(run))
        surface_orientation_contracts.append(
            _force_surface_orientation_matches_remesh(run)
        )
        model_digest_contracts.append(_mao_result_matches_live_model_digest(run))
        terminal_sequence_contracts.append(
            _linear_motor_terminal_sequence_matches_job(run)
        )
        subcase_selection_contracts.append(
            _mao_subcase_selection_matches_current_run(run)
        )
        convergence_material_contracts.append(
            _terminal_convergence_matches_final_material_update(run)
        )
        mao_record_count_trailer_contracts.append(
            _mao_record_count_trailer_matches_current_body(run)
        )
        nonlinear_scaled_residual_contracts.append(
            _nonlinear_scaled_residual_matches_current_iteration(run)
        )
        mao_record_precision_contracts.append(
            _mao_record_precision_matches_header(run)
        )
        material_id_table_contracts.append(
            _material_id_table_matches_current_model(run)
        )
        mao_section_offset_contracts.append(
            _mao_section_offset_alignment_matches_payload(run)
        )
        material_temperature_interpolation_contracts.append(
            _material_temperature_interpolation_matches_table(run)
        )
        mao_floating_precision_layout_contracts.append(
            _mao_floating_precision_record_layout_matches(run)
        )
        nonlinear_history_scaling_mesh_contracts.append(
            _nonlinear_history_residual_scaling_matches_mesh(run)
        )
        mao_section_endian_marker_contracts.append(
            _mao_section_endian_marker_matches_decoder(run)
        )
        coil_group_map_numbering_contracts.append(
            _coil_group_map_matches_current_numbering(run)
        )
        mao_record_stride_alignment_contracts.append(
            _mao_record_stride_alignment_matches_section(run)
        )
        material_curve_region_map_contracts.append(
            _material_curve_region_map_matches_model_reorder(run)
        )
        hysteresis_curve_region_contracts.append(
            _hysteresis_curve_branch_units_match_region_generation(run)
        )
        run_result_iteration_table_contracts.append(
            _run_result_iteration_table_matches_solver_generation(run)
        )
        material_region_property_table_contracts.append(
            _material_region_property_table_matches_unit_index_generation(run)
        )
        result_observable_frame_unit_contracts.append(
            _result_observables_match_frame_unit_generation(run)
        )
        output_record_layout_contracts.append(
            _output_record_matches_version_endian_length_generation(run)
        )
        winding_input_contracts.append(
            _winding_matches_turn_current_phase_region_generation(run)
        )
        bem_panel_region_contracts.append(
            _bem_panel_material_region_matches_model_generation(run)
        )
        position_sweep_force_contracts.append(
            _position_sweep_force_rows_match_generation(run)
        )
        mao_case_result_contracts.append(
            _mao_case_result_matches_generation(run)
        )
        mesh_result_entity_map_contracts.append(
            _mesh_result_matches_entity_map_generation(run)
        )
        force_method_profile_generation_contracts.append(
            _force_method_profile_matches_generation(run)
        )
        headless_result_finalization_contracts.append(
            _headless_result_finalization_matches_generation(run)
        )
        result_manifest_generation_contracts.append(
            _result_manifest_matches_generation(run)
        )
        public_artifact_boundary_contracts.append(
            _public_artifact_manifest_is_bounded(run)
        )
        document_index_contracts.append(_document_index_identity_ok(run))
        public_query_contracts.append(_public_query_identity_ok(run))
        document_evidence_contracts.append(_document_evidence_identity_ok(run))
        public_query_citation_contracts.append(_public_query_citation_identity_ok(run))
        document_glossary_contracts.append(_document_glossary_identity_ok(run))
        bibliography_evidence_contracts.append(_bibliography_evidence_identity_ok(run))
        command_option_schema_contracts.append(_command_option_schema_identity_ok(run))
        mao_section_schema_contracts.append(_mao_section_schema_identity_ok(run))
        command_alias_platform_contracts.append(_command_alias_platform_identity_ok(run))
        mao_vector_schema_contracts.append(_mao_vector_schema_identity_ok(run))
        mao_record_schema_contracts.append(_mao_record_schema_identity_ok(run))
        solver_result_lineage_contracts.append(_solver_result_lineage_identity_ok(run))
        mag_block_record_contracts.append(_mag_block_record_identity_ok(run))
        mao_stepped_parameter_table_contracts.append(
            _mao_stepped_parameter_table_identity_ok(run)
        )
        mag_material_variable_record_contracts.append(
            _mag_material_variable_record_identity_ok(run)
        )
        mao_transient_table_contracts.append(
            _mao_transient_table_identity_ok(run)
        )
        mao_table_graph_contracts.append(_mao_table_graph_identity_ok(run))
        document_option_contracts.append(_document_option_identity_ok(run))
        input_schema_contracts.append(_input_schema_identity_ok(run))
        bilingual_citation_contracts.append(_bilingual_citation_identity_ok(run))
        document_equation_contracts.append(_document_equation_identity_ok(run))
        input_region_reference_contracts.append(
            _input_region_reference_identity_ok(run)
        )
        mao_output_identity_contracts.append(_mao_output_identity_ok(run))
        document_table_identity_contracts.append(_document_table_identity_ok(run))
        command_grammar_identity_contracts.append(_command_grammar_identity_ok(run))
        vector_output_identity_contracts.append(_vector_output_identity_ok(run))
        result_table_identity_contracts.append(_result_table_identity_ok(run))
        import_remap_identity_contracts.append(_import_remap_identity_ok(run))
        solver_matrix_replay_contracts.append(_solver_matrix_replay_identity_ok(run))
        symmetry_plane_replay_contracts.append(_symmetry_plane_replay_identity_ok(run))
        nonlinear_bh_replay_contracts.append(_nonlinear_bh_replay_identity_ok(run))
        mesh_region_material_replay_contracts.append(
            _mesh_region_material_replay_identity_ok(run)
        )
        bem_panel_replay_contracts.append(_bem_panel_replay_identity_ok(run))
        nonlinear_material_replay_contracts.append(
            _nonlinear_material_replay_identity_ok(run)
        )
        v43_scalar_potential_contracts.append(_v43_scalar_potential_identity_ok(run))
        v43_virtual_displacement_contracts.append(_v43_virtual_displacement_identity_ok(run))
        run_contracts.append(
            role in _CASE_ROLES
            and run.get("case_id") == _CASE_ROLES[role]
            and run.get("mesh_exit_code") == 0
            and run.get("solver_exit_code") == 0
            and run.get("source_copy_preserved") is True
            and run.get("all_outputs_fresh") is True
            and run.get("owned_process_count_after") == 0
            and output_roles == _OUTPUT_ROLES
            and expected_shape is not None
            and (parsed_rows.get("FORC"), parsed_rows.get("FORT")) == expected_shape
        )

    element_deck = indexed_decks["element_force"]
    stress_deck = indexed_decks["maxwell_stress"]
    combined_deck = indexed_decks["combined_methods"]
    replay = summary.get("replay")
    replay = replay if isinstance(replay, dict) else {}
    public_gate = summary.get("public_gate")
    public_gate = public_gate if isinstance(public_gate, dict) else {}
    source_files = summary.get("source_files")
    source_files = source_files if isinstance(source_files, list) else []
    checks = {
        "direct_mesh_and_solver_cli_without_launcher": summary.get("execution_route")
        == "direct_mesh_and_solver_exe_no_gui",
        "completion_dialog_disabled": summary.get("completion_dialog") is False,
        "solver_family_recorded": summary.get("solver_family") == "magnetostatic_bem",
        "mao_total_is_result_authority": summary.get("result_authority") == ".mao TOTAL",
        "source_manifest_names_and_digests_complete": _source_manifest_complete(
            summary.get("source_files")
        ),
        "element_deck_pins_all_body_forc_selection": element_deck.get("case_id")
        == _CASE_ROLES["element_force"]
        and element_deck.get("forc_steps") == 6
        and element_deck.get("fort_steps") == 0
        and element_deck.get("selection_scope") == "all_magnetic_bodies"
        and element_deck.get("stress_surface_recorded") is False,
        "stress_deck_pins_closed_surface_fort_selection": stress_deck.get("case_id")
        == _CASE_ROLES["maxwell_stress"]
        and stress_deck.get("forc_steps") == 0
        and stress_deck.get("fort_steps") == 6
        and stress_deck.get("selection_scope") == "closed_stress_surface"
        and stress_deck.get("stress_surface_recorded") is True,
        "combined_deck_pins_target_body_and_closed_surface": combined_deck.get("case_id")
        == _CASE_ROLES["combined_methods"]
        and combined_deck.get("forc_steps") == 6
        and combined_deck.get("fort_steps") == 6
        and combined_deck.get("selection_scope") == "moving_body_only"
        and combined_deck.get("stress_surface_recorded") is True,
        "six_fresh_headless_runs_are_complete": all(run_contracts),
        "each_output_role_has_fresh_digest_bound_artifact": all(
            output_artifact_contracts
        ),
        "seat_release_and_owned_solver_children_close": all(
            process_lifecycle_contracts
        ),
        "mao_terminal_record_is_durably_flushed": all(mao_flush_contracts),
        "opened_result_matches_current_session_model_generation": all(
            session_model_contracts
        ),
        "result_material_table_matches_current_model_generation": all(
            material_generation_contracts
        ),
        "terminal_success_includes_solver_convergence_record": all(
            convergence_record_contracts
        ),
        "mao_terminal_block_matches_current_job_generation": all(
            terminal_job_contracts
        ),
        "force_surface_orientation_matches_current_remesh": all(
            surface_orientation_contracts
        ),
        "mao_result_model_digest_matches_current_live_model": all(
            model_digest_contracts
        ),
        "linear_motor_terminal_sequence_matches_current_job": all(
            terminal_sequence_contracts
        ),
        "mao_selected_subcase_matches_current_run_generation": all(
            subcase_selection_contracts
        ),
        "terminal_convergence_matches_final_material_update_generation": all(
            convergence_material_contracts
        ),
        "mao_record_count_and_trailer_match_current_body_generation": all(
            mao_record_count_trailer_contracts
        ),
        "nonlinear_scaled_residual_uses_current_material_iteration": all(
            nonlinear_scaled_residual_contracts
        ),
        "mao_record_precision_matches_header_and_payload": all(
            mao_record_precision_contracts
        ),
        "material_id_table_matches_current_model_generation": all(
            material_id_table_contracts
        ),
        "mao_section_offset_uses_current_byte_order_and_alignment": all(
            mao_section_offset_contracts
        ),
        "material_temperature_interpolation_uses_current_table_generation": all(
            material_temperature_interpolation_contracts
        ),
        "mao_floating_precision_matches_current_record_layout": all(
            mao_floating_precision_layout_contracts
        ),
        "nonlinear_history_residual_scaling_matches_current_mesh": all(
            nonlinear_history_scaling_mesh_contracts
        ),
        "mao_section_endian_marker_matches_current_decoder_generation": all(
            mao_section_endian_marker_contracts
        ),
        "coil_group_map_matches_current_model_numbering_generation": all(
            coil_group_map_numbering_contracts
        ),
        "mao_record_stride_and_alignment_match_current_section_layout": all(
            mao_record_stride_alignment_contracts
        ),
        "material_curve_region_map_matches_current_model_reorder_generation": all(
            material_curve_region_map_contracts
        ),
        "hysteresis_curve_branches_and_units_match_current_region_generation": all(
            hysteresis_curve_region_contracts
        ),
        "run_result_iteration_table_matches_current_solver_generation": all(
            run_result_iteration_table_contracts
        ),
        "material_regions_use_current_property_rows_units_and_indices": all(
            material_region_property_table_contracts
        ),
        "result_observables_use_current_scalar_vector_frame_and_units": all(
            result_observable_frame_unit_contracts
        ),
        "output_records_use_current_version_endian_length_and_file_generation": all(
            output_record_layout_contracts
        ),
        "windings_use_current_turns_currents_phases_and_region_map": all(
            winding_input_contracts
        ),
        "bem_panels_use_current_groups_materials_permeabilities_and_regions": all(
            bem_panel_region_contracts
        ),
        "position_sweep_uses_current_rows_force_frame_and_units": all(
            position_sweep_force_contracts
        ),
        "mao_results_use_current_model_version_revision_and_completion": all(
            mao_case_result_contracts
        ),
        "mesh_results_use_current_entity_counts_material_map_and_frame": all(
            mesh_result_entity_map_contracts
        ),
        "force_profiles_use_current_method_selection_surface_nodal_frame_and_result": all(
            force_method_profile_generation_contracts
        ),
        "headless_runs_close_dialog_process_lock_log_and_final_artifact_state": all(
            headless_result_finalization_contracts
        ),
        "result_manifests_share_components_columns_units_rows_job_model_and_generation": all(
            result_manifest_generation_contracts
        ),
        "public_artifacts_stay_in_allowed_root_schema_allowlist_and_redaction": all(
            public_artifact_boundary_contracts
        ),
        "document_index_uses_current_release_sections_anchors_topics_checksums_and_generation": all(
            document_index_contracts
        ),
        "public_queries_use_current_category_schema_document_allowlist_redaction_and_result": all(
            public_query_contracts
        ),
        "document_evidence_uses_current_edition_language_pages_figures_tables_anchors_and_checksums": all(
            document_evidence_contracts
        ),
        "public_queries_use_current_synonyms_topics_categories_versions_citations_and_redaction": all(
            public_query_citation_contracts
        ),
        "document_glossary_uses_current_aliases_categories_versions_anchors_redaction_and_digests": all(
            document_glossary_contracts
        ),
        "bibliography_evidence_uses_current_citation_doi_edition_pages_figures_allowlist_and_checksums": all(
            bibliography_evidence_contracts
        ),
        "command_guidance_uses_current_option_schema_defaults_enums_units_document_and_anchor": all(
            command_option_schema_contracts
        ),
        "mao_sections_use_current_header_columns_units_locale_rows_owner_and_checksums": all(
            mao_section_schema_contracts
        ),
        "command_guidance_uses_current_alias_platform_options_version_anchor_document_and_digest": all(
            command_alias_platform_contracts
        ),
        "mao_vectors_use_current_components_frame_units_point_order_owner_and_digest": all(
            mao_vector_schema_contracts
        ),
        "mao_records_use_current_schema_endian_offset_model_observable_units_and_digest": all(
            mao_record_schema_contracts
        ),
        "solver_results_use_session_model_run_completion_generation_and_artifact_lineage_not_entitlement": all(
            solver_result_lineage_contracts
        ),
        "mag_blocks_use_current_schema_endian_zero_based_connectivity_material_offset_model_and_checksum": all(
            mag_block_record_contracts
        ),
        "mao_parameter_tables_use_current_tuples_row_order_convergence_unit_owners_count_and_digest": all(
            mao_stepped_parameter_table_contracts
        ),
        "mag_material_records_use_current_offsets_count_si_units_ordered_bh_material_crc_model_and_file": all(
            mag_material_variable_record_contracts
        ),
        "mao_transient_tables_use_current_channels_units_times_rows_event_completion_owners_count_and_digest": all(
            mao_transient_table_contracts
        ),
        "mao_result_views_use_current_table_graph_axes_units_case_solver_timestamp_export_owner_and_digests": all(
            mao_table_graph_contracts
        ),
        "document_options_use_current_enum_default_version_scope_example_revision_public_boundary_and_response": all(
            document_option_contracts
        ),
        "input_descriptions_use_current_sections_continuations_encoding_units_dependencies_enums_release_owner_schema_and_boundary": all(
            input_schema_contracts
        ),
        "bilingual_documentation_uses_current_aliases_section_page_release_scope_citation_boundary_owner_and_response": all(
            bilingual_citation_contracts
        ),
        "document_equations_use_current_symbols_units_sign_section_release_citation_owner_and_response": all(
            document_equation_contracts
        ),
        "input_regions_use_current_numbering_material_source_boundary_continuation_unit_release_owner_and_response": all(
            input_region_reference_contracts
        ),
        "mao_outputs_use_current_section_records_units_case_iteration_owner_input_and_output_digests": all(
            mao_output_identity_contracts
        ),
        "document_tables_use_current_axis_order_units_release_row_owner_citation_and_response": all(
            document_table_identity_contracts
        ),
        "command_grammar_uses_current_required_mutex_dependency_defaults_units_release_citation_owner_and_response": all(
            command_grammar_identity_contracts
        ),
        "vector_outputs_use_current_basis_component_order_handedness_units_transform_record_release_citation_and_response": all(
            vector_output_identity_contracts
        ),
        "result_tables_use_current_variable_units_steps_order_complex_convention_owner_file_and_response": all(
            result_table_identity_contracts
        ),
        "imports_preserve_region_material_boundary_element_mesh_model_source_and_result_lineage": all(
            import_remap_identity_contracts
        ),
        "solver_replays_preserve_matrix_reorder_preconditioner_iterations_residuals_convergence_owners_and_result": all(
            solver_matrix_replay_contracts
        ),
        "symmetry_replays_preserve_plane_normal_parity_sign_regions_boundaries_mesh_model_and_result": all(
            symmetry_plane_replay_contracts
        ),
        "nonlinear_bh_replays_preserve_branch_relaxation_iterations_residual_convergence_owners_and_result": all(
            nonlinear_bh_replay_contracts
        ),
        "mesh_replays_preserve_regions_materials_orientations_boundary_faces_owners_and_result": all(
            mesh_region_material_replay_contracts
        ),
        "bem_panel_replays_preserve_normals_solid_angle_singular_quadrature_regions_owners_and_result": all(
            bem_panel_replay_contracts
        ),
        "nonlinear_material_replays_preserve_iteration_relaxation_residual_branch_convergence_owner_and_result": all(
            nonlinear_material_replay_contracts
        ),
        "scalar_potential_replays_preserve_gauge_topology_region_interface_normal_solution_owner_and_result": all(
            v43_scalar_potential_contracts
        ),
        "virtual_displacement_replays_preserve_direction_steps_energy_convergence_reference_solution_owner_and_result": all(
            v43_virtual_displacement_contracts
        ),
        "two_replays_per_source_role": all(
            replays == {1, 2} for replays in role_replays.values()
        ),
        "parsed_force_rows_replay_exact": replay.get("parsed_force_rows_exact") is True,
        "binary_nonlog_outputs_replay_exact": replay.get(
            "binary_nonlog_outputs_exact"
        )
        is True,
        "public_force_method_gate_passed": public_gate.get("policy")
        == "magnetic_force_method_profile_gate_v1"
        and public_gate.get("status") == "ok",
    }
    return {
        "schema": "elf-force-method-profile-contract/v1",
        "status": "ok" if all(checks.values()) else "needs_attention",
        "checks": checks,
        "issues": [name for name, ok in checks.items() if not ok],
        "metrics": {
            "source_file_count": len(source_files),
            "run_count": len(runs),
            "replay_count_per_role": {
                role: len(replays) for role, replays in role_replays.items()
            },
        },
        "notes": [
            "FORC and FORT profiles are comparable only when body and closed-surface selections are explicit",
            "the .mao TOTAL rows are the result authority; .mei remains an input deck",
            "a complete .mao cannot make a stale .mag fresh; bind every output digest and close owned child processes as well as the seat",
            "this public documentation contract opens no paths and exposes no solved values",
        ],
    }
