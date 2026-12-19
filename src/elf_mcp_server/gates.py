"""Metadata-only contracts for checking the results of a local product run.

Every contract the package ships is listed here; elf_check_contract is the one door to them."""
from __future__ import annotations

import json

from .age_torque_replay_contract import age_torque_replay_contract_gate
from .beam_trajectory_contract import beam_trajectory_run_contract_gate
from .charged_particle_replay_contract import charged_particle_replay_contract_gate
from .complex_field_contract import complex_field_run_contract_gate
from .corpus_replay_contract import corpus_replay_contract_gate
from .electrostatic_replay_contract import electrostatic_replay_contract_gate
from .emfm_star_power_contract import emfm_star_power_contract_gate
from .force_method_profile_contract import force_method_profile_contract_gate as _force_method_profile_gate
from .hysteresis_harmonic_replay_contract import hysteresis_harmonic_replay_contract_gate
from .ipm_two_run_contract import ipm_two_run_ldlq_contract_gate
from .magnet_model_contract import magnet_model_producer_contract_gate
from .magnetization_group_contract import magnetization_group_handoff_contract_gate
from .material_force_contrast_contract import material_force_contrast_contract_gate
from .momc_force_triplet_contract import momc_force_triplet_contract_gate
from .project_feature_inventory_contract import project_feature_inventory_contract_gate
from .rotating_conductor_contract import rotating_conductor_periodic_contract_gate
from .source_off_relaxation_contract import source_off_relaxation_contract_gate
from .conductive_shield_frequency_contract import conductive_shield_frequency_contract_gate
from .demagnetization_run_contract import demagnetization_run_contract_gate
from .flux_linkage_contract import flux_linkage_inductance_contract_gate
from .force_pair_contract import force_pair_run_contract_gate
from .leakage_inductance_contract import leakage_inductance_contract_gate
from .mesh_solver_contract import mesh_solver_pipeline_gate
from .nonlinear_magnetic_conductor_contract import nonlinear_magnetic_conductor_validation_gate
from .phase_flux_contract import phase_flux_run_contract_gate
from .transient_induced_current_contract import transient_induced_current_contract_gate
from .two_winding_frequency_contract import two_winding_frequency_contract_gate
from .v44_identity import validate_source_identity
from .v62_identity import validate_source_v62_identity


def force_method_profile_contract_gate(summary_json: str) -> dict:
    """Replayed element-force and closed-surface profiles, with the stored-version identity checks."""
    result = _force_method_profile_gate(summary_json)
    try:
        payload = json.loads(summary_json)
    except (TypeError, ValueError):
        return result
    runs = payload.get("runs") if isinstance(payload, dict) else None
    identities = [row for row in (runs or []) if isinstance(row, dict)]
    for key, check in (("force_v44_identity_checks", validate_source_identity), ("force_v62_identity_checks", validate_source_v62_identity)):
        checks = check(identities)
        if checks:
            result.setdefault("checks", {}).update(checks)
            result[key] = checks
            if not all(checks.values()):
                result["status"] = "needs_attention"
    return result


GATES = {
    "mesh_solver_pipeline": (mesh_solver_pipeline_gate, "IEmesh then solver: stage order, fresh outputs and input pairing"),
    "phase_flux": (phase_flux_run_contract_gate, "Phase flux-linkage run: phases, signs and balance"),
    "flux_linkage_inductance": (flux_linkage_inductance_contract_gate, "Flux linkage and inductance from a family of runs"),
    "leakage_inductance": (leakage_inductance_contract_gate, "Leakage inductance closure of coupled windings"),
    "two_winding_frequency": (two_winding_frequency_contract_gate, "Two-winding frequency sweep"),
    "force_pair": (force_pair_run_contract_gate, "Force pair: action-reaction and output completeness"),
    "demagnetization_run": (demagnetization_run_contract_gate, "Magnet demagnetization history and replay"),
    "transient_induced_current": (transient_induced_current_contract_gate, "Transient induced-current run"),
    "conductive_shield_frequency": (conductive_shield_frequency_contract_gate, "Conductive shield frequency sweep"),
    "nonlinear_magnetic_conductor": (
        nonlinear_magnetic_conductor_validation_gate,
        "Convergence of a nonlinear magnetic conductor, judged per observable",
    ),
    "age_torque_replay": (age_torque_replay_contract_gate, 'Validate metadata without exposing solver paths or numeric results'),
    "beam_trajectory_run": (beam_trajectory_run_contract_gate, 'Validate ownership, accounting, and magnetic-work invariants'),
    "charged_particle_replay": (charged_particle_replay_contract_gate, 'Validate source-run metadata without exposing product trajectories'),
    "complex_field_run": (complex_field_run_contract_gate, 'complex field run'),
    "electrostatic_replay": (electrostatic_replay_contract_gate, 'Validate convergence and identity metadata without solved values'),
    "emfm_star_power_balance": (emfm_star_power_contract_gate, 'Validate immutable execution metadata and EMFM/STAR phasor identities'),
    "force_method_profile": (force_method_profile_contract_gate, 'Validate deck roles and GUI-free replay metadata without opening files'),
    "hysteresis_harmonic_replay": (hysteresis_harmonic_replay_contract_gate, 'Validate imported history scope and a public-safe replacement superset'),
    "ipm_two_run_ldlq": (ipm_two_run_ldlq_contract_gate, 'ipm two run ldlq'),
    "magnet_model_producer": (magnet_model_producer_contract_gate, 'Validate metadata only; never opens local product paths or result files'),
    "magnetization_group_handoff": (magnetization_group_handoff_contract_gate, 'Validate staged source dependencies and scrubbed assembled-run metadata'),
    "material_force_contrast": (material_force_contrast_contract_gate, 'Validate output roles, version drift policy, and public force closure'),
    "momc_force_triplet": (momc_force_triplet_contract_gate, 'Validate source identity, result roles, and public force closure metadata'),
    "product_corpus_replay": (corpus_replay_contract_gate, 'Validate metadata only; never open product files or return solved values'),
    "project_feature_inventory": (project_feature_inventory_contract_gate, 'Validate normalized feature coverage without opening user-local paths'),
    "rotating_conductor_periodic": (rotating_conductor_periodic_contract_gate, 'rotating conductor periodic'),
    "source_off_relaxation": (source_off_relaxation_contract_gate, 'Validate source/result metadata without opening product files or paths'),
}
