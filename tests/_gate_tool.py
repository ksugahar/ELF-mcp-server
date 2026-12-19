"""Call a contract gate the way the old per-gate tools did: summary JSON in, JSON text out.

The public server has one gate tool, elf_check_contract; the contract modules are unchanged, so
their tests call them through the registry that tool uses.
"""
from __future__ import annotations

import json
from typing import Callable

from elf_mcp_server.gates import GATES

_NAMES = {
    "elf_python_phase_flux_run_contract_gate": "phase_flux",
    "elf_emfm_star_power_balance_gate": "emfm_star_power_balance",
    "elf_mesh_solver_pipeline_gate": "mesh_solver_pipeline",
    "elf_nonlinear_magnetic_conductor_validation_gate": "nonlinear_magnetic_conductor",
    "elf_history_harmonic_replay_contract_gate": "hysteresis_harmonic_replay",
    "elf_product_corpus_replay_contract_gate": "product_corpus_replay",
    "elf_rotating_conductor_periodic_contract_gate": "rotating_conductor_periodic",
    "elf_flux_linkage_inductance_contract_gate": "flux_linkage_inductance",
    "elf_force_pair_run_contract_gate": "force_pair",
    "elf_demagnetization_run_contract_gate": "demagnetization_run",
    "elf_transient_induced_current_contract_gate": "transient_induced_current",
    "elf_conductive_shield_frequency_contract_gate": "conductive_shield_frequency",
    "elf_leakage_inductance_contract_gate": "leakage_inductance",
    "elf_two_winding_frequency_contract_gate": "two_winding_frequency",
}


def _make(key: str) -> Callable[[str], str]:
    def call(summary_json: str) -> str:
        return json.dumps(GATES[key][0](summary_json), indent=2, sort_keys=True)

    return call


def __getattr__(name: str) -> Callable[[str], str]:
    if not name.startswith("elf_"):
        raise AttributeError(name)
    key = _NAMES.get(name)
    if key is None:
        key = name[len("elf_"):]
        for suffix in ("_contract_gate", "_gate"):
            if key.endswith(suffix):
                key = key[: -len(suffix)]
                break
    if key not in GATES:
        raise AttributeError(f"{name} -> {key!r} is not a registered gate")
    return _make(key)
