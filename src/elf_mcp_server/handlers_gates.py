"""Per-contract metadata gate tools."""

import json
from .runtime import mcp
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
from .nonlinear_magnetic_conductor_contract import nonlinear_magnetic_conductor_validation_gate


@mcp.tool()
def elf_python_phase_flux_run_contract_gate(summary_json: str) -> str:
    """Gate a direct-CLI three-phase flux result package.

    This public-safe contract validates route, exit status, fresh ``.mao`` and
    ``.mag`` artifacts, three phase IDs, M1MF records, and exact records-per-
    step coverage. It does not open arbitrary local paths or expose solved
    commercial values.
    """
    return json.dumps(phase_flux_run_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_ipm_two_run_ldlq_contract_gate(summary_json: str) -> str:
    """Gate metadata for a PM-only/current-on IPM inductance run pair.

    The contract validates immutable source copies, fresh result roles, a
    verified PM-only reference, matching phase/angle metadata, and proof that
    the solver-neutral numerical gate passed. It opens no local product files
    and returns no solved commercial values.
    """
    return json.dumps(ipm_two_run_ldlq_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_mesh_solver_pipeline_gate(summary_json: str) -> str:
    """Gate the GUI-free mesh-then-solver execution and result package.

    The contract checks process order, exit codes, freshness and artifact roles.
    It accepts JSON metadata only and never opens a local product file.
    """

    return json.dumps(mesh_solver_pipeline_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_magnet_model_producer_contract_gate(summary_json: str) -> str:
    """Gate nonlinear convergence and two-stage magnet-model extraction.

    This metadata-only public contract never opens local result files and does
    not expose solved values.
    """
    return json.dumps(magnet_model_producer_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_magnetization_group_handoff_contract_gate(summary_json: str) -> str:
    """Gate staged grouped-magnet handoff metadata without exposing solved values."""

    return json.dumps(
        magnetization_group_handoff_contract_gate(summary_json),
        indent=2,
        sort_keys=True,
    )


@mcp.tool()
def elf_demagnetization_run_contract_gate(summary_json: str) -> str:
    """Gate a GUI-free permanent-magnet demagnetization result package.

    This contract checks DMEG history, immutable source-copy execution, exact
    replays, and elementwise WL8T ``B``/``PERM`` field-versus-state behavior.
    It never opens a local product file or exposes stored result values.
    """
    return json.dumps(demagnetization_run_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_transient_induced_current_contract_gate(summary_json: str) -> str:
    """Gate a GUI-free transient induced-current result package.

    This metadata-only contract distinguishes induced current from force,
    checks the current-drive override, passive response fit, immutable source
    execution and fresh output roles. It never opens local result files.
    """
    return json.dumps(transient_induced_current_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_source_off_relaxation_contract_gate(summary_json: str) -> str:
    """Gate metadata for a GUI-free voltage-driven source-off relaxation.

    The contract checks case-directory execution, voltage/ohmic/EMFM feature
    headers, total-current semantics, complete fresh outputs, and closure by a
    solver-neutral numerical gate. It opens no local paths and exposes no
    solved product values.
    """
    return json.dumps(
        source_off_relaxation_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_flux_linkage_inductance_contract_gate(summary_json: str) -> str:
    """Validate metadata for a GUI-free two-winding FLUM run family."""
    return json.dumps(flux_linkage_inductance_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_leakage_inductance_contract_gate(summary_json: str) -> str:
    """Validate GUI-free compensated-energy and matrix leakage routes."""
    return json.dumps(
        leakage_inductance_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_emfm_star_power_balance_gate(summary_json: str) -> str:
    """Gate GUI-free EMFM/STAR phasors and all-winding copper power closure."""
    return json.dumps(emfm_star_power_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_complex_field_run_contract_gate(summary_json: str) -> str:
    """Gate GUI-free ABCL complex-field source runs and .mao structure."""
    return json.dumps(complex_field_run_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_beam_trajectory_run_contract_gate(summary_json: str) -> str:
    """Gate GUI-free BEAM trajectory metadata without opening local files."""
    return json.dumps(
        beam_trajectory_run_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_charged_particle_replay_contract_gate(summary_json: str) -> str:
    """Gate public-safe same-identity charged-particle replay metadata."""
    return json.dumps(
        charged_particle_replay_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_product_corpus_replay_contract_gate(summary_json: str) -> str:
    """Gate metadata for a complete GUI-free example-corpus replay."""
    return json.dumps(
        corpus_replay_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_electrostatic_replay_contract_gate(summary_json: str) -> str:
    """Gate metadata for a converged electrostatic replacement replay."""
    return json.dumps(
        electrostatic_replay_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_age_torque_replay_contract_gate(summary_json: str) -> str:
    """Gate metadata for a same-identity NGSolve+AGE torque replay."""
    return json.dumps(
        age_torque_replay_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_history_harmonic_replay_contract_gate(summary_json: str) -> str:
    """Gate imported history and ELF harmonic metadata without claiming hysteresis support."""

    return json.dumps(
        hysteresis_harmonic_replay_contract_gate(summary_json), indent=2, sort_keys=True
    )


def elf_hysteresis_harmonic_replay_contract_gate(summary_json: str) -> str:
    """Deprecated direct-call alias; it is intentionally not exposed as an MCP tool."""

    return elf_history_harmonic_replay_contract_gate(summary_json)


@mcp.tool()
def elf_force_pair_run_contract_gate(summary_json: str) -> str:
    """Gate a GUI-free attraction/repulsion force-pair result package.

    This metadata-only contract checks fresh ``.mao``/``.mag`` roles, one
    ``TOTAL`` row per case, stable selection, force reversal, and magnitude
    symmetry. It never opens a local product file or exposes stored results.
    """
    return json.dumps(force_pair_run_contract_gate(summary_json), indent=2, sort_keys=True)


@mcp.tool()
def elf_material_force_contrast_contract_gate(summary_json: str) -> str:
    """Gate metadata for a four-role material-force contrast run family.

    This public-safe contract validates direct CLI output roles, ``.mao TOTAL``
    semantics, solver/mesh version migration, role-specific regression bands,
    and closure by a solver-neutral force gate. It opens no local paths and
    exposes no solved values.
    """
    return json.dumps(
        material_force_contrast_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_force_method_profile_contract_gate(summary_json: str) -> str:
    """Gate metadata for replayed element-force and closed-surface profiles.

    The contract pins deck roles, body/surface selections, direct headless runs,
    fresh native outputs, and replay evidence. It opens no local paths and
    exposes no solved values.
    """
    result = force_method_profile_contract_gate(summary_json)
    try:
        payload = json.loads(summary_json)
    except (TypeError, ValueError):
        return json.dumps(result, indent=2, sort_keys=True)
    runs = payload.get("runs") if isinstance(payload, dict) else None
    identities = [row for row in (runs or []) if isinstance(row, dict)]
    v44_checks = validate_source_identity(identities)
    if v44_checks:
        result.setdefault("checks", {}).update(v44_checks)
        result["force_v44_identity_checks"] = v44_checks
        if not all(v44_checks.values()):
            result["status"] = "needs_attention"
    v62_checks = validate_source_v62_identity(identities)
    if v62_checks:
        result.setdefault("checks", {}).update(v62_checks)
        result["force_v62_identity_checks"] = v62_checks
        if not all(v62_checks.values()):
            result["status"] = "needs_attention"
    return json.dumps(result, indent=2, sort_keys=True)


@mcp.tool()
def elf_momc_force_triplet_contract_gate(summary_json: str) -> str:
    """Validate the documented harmonic FORC/FORT/FIXB result contract."""
    return json.dumps(
        momc_force_triplet_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_rotating_conductor_periodic_contract_gate(summary_json: str) -> str:
    """Gate metadata for a GUI-free rotating-conductor periodic run.

    The contract checks fresh ``.mao``/``.mag`` roles, a complete multi-turn
    time axis, decreasing turn-to-turn residuals, and explicit stored-version
    replay. It opens no local paths and exposes no solved values.
    """
    return json.dumps(
        rotating_conductor_periodic_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_two_winding_frequency_contract_gate(summary_json: str) -> str:
    """Gate GUI-free two-winding frequency sweeps using normalized evidence."""
    return json.dumps(
        two_winding_frequency_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_conductive_shield_frequency_contract_gate(summary_json: str) -> str:
    """Gate a public-safe paired magnetic/conductive shield sweep contract."""
    return json.dumps(
        conductive_shield_frequency_contract_gate(summary_json), indent=2, sort_keys=True
    )


@mcp.tool()
def elf_project_feature_inventory_contract_gate(summary_json: str) -> str:
    """Gate a normalized project-feature inventory without opening local paths.

    The contract binds documented solver families, result/deck artifact kinds,
    route ownership, and the normalized inventory digest. It returns no solved
    values and rejects unknown fields such as user-local paths.
    """

    return json.dumps(
        project_feature_inventory_contract_gate(summary_json),
        indent=2,
        sort_keys=True,
    )


@mcp.tool()
def elf_nonlinear_magnetic_conductor_validation_gate(summary_json: str) -> str:
    """Gate same-region nonlinear magnetic-conductor validation metadata.

    Mean magnetic flux density and Joule loss are judged independently. The
    contract accepts normalized errors and provenance digests only; it rejects
    local paths, solved fields, and incomplete source-mesh convergence claims.
    """

    return json.dumps(
        nonlinear_magnetic_conductor_validation_gate(summary_json),
        indent=2,
        sort_keys=True,
    )
