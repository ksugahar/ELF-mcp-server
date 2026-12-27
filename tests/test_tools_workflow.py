"""The 7 public tools end to end without a product: neutral case -> files, checks, errors."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from elf_mcp_server.tools import (
    elf_build_mesh,
    elf_check_case,
    elf_check_contract,
    elf_inspect,
    elf_run_case,
)

EXAMPLE = Path(__file__).resolve().parents[1] / "src" / "elf_mcp_server" / "examples" / "motor_8p12s_spm.case.json"


@pytest.fixture()
def case() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_build_mesh_from_a_neutral_case_returns_files_ids_and_sweep(case) -> None:
    reply = elf_build_mesh(case=case)
    assert reply["ok"] is True
    assert reply["mids"]["gap_surface"] == [9, 10, 11]
    assert reply["mei"].startswith("MODEL MAGIC T") and "ORI1  1  0  0 0 0  3" in reply["mai"]
    assert reply["sweep"]["stress_mids"] == [9, 10, 11]
    assert len(reply["sweep"]["currents"]) == 3


def test_build_mesh_rejects_mixed_inputs_and_bad_cases(case) -> None:
    with pytest.raises(ValueError, match="case alone"):
        elf_build_mesh(case=case, mei_text="MODEL MAGIC T")
    broken = dict(case, schema="other")
    with pytest.raises(ValueError, match="schema"):
        elf_build_mesh(case=broken)


def test_run_case_needs_confirmation_and_a_sweep_for_torque(tmp_path) -> None:
    (tmp_path / "c.mai").write_text("USE MAGIC 3.50\n", encoding="utf-8")
    (tmp_path / "c.meg").write_text("x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="needs sweep"):
        elf_run_case(str(tmp_path), "c", workflow="torque_sweep")
    reply = elf_run_case(
        str(tmp_path), "c", workflow="torque_sweep",
        sweep={"rotor_mids": [1], "stress_mids": [2], "angles_deg": [0.0]},
    )
    assert reply["status"] == "confirmation_required"
    check = elf_check_case(str(tmp_path), "c", workflow="torque_sweep")
    assert "GET_FORT" in check["case"]["planned_ctypes_calls"]


def test_inspect_batches_queries_and_isolates_failures() -> None:
    rows = elf_inspect([{"kind": "guide", "section": "case_description"}, {"kind": "read", "source": "help"}])["results"]
    assert rows[0]["ok"] and "tooth_coil" in rows[0]["result"]
    assert rows[1]["ok"] is False and "'id'" in rows[1]["error"]
    with pytest.raises(ValueError, match="queries"):
        elf_inspect([])


def test_check_contract_lists_every_gate_and_rejects_an_unknown_one() -> None:
    listing = elf_check_contract()
    assert listing.status == "PASS" and len(listing.data["gates"]) >= 25
    with pytest.raises(ValueError, match="unknown gate"):
        elf_check_contract(gate="nope", summary_json="{}")
    with pytest.raises(ValueError, match="exactly two records"):
        elf_check_contract(gate="force_pair", summary_json="{}")


def test_registered_tools_turn_input_errors_into_tool_errors(tmp_path) -> None:
    from elf_mcp_server.server import mcp

    tool = mcp._tool_manager.get_tool("elf_run_case")
    with pytest.raises(ToolError, match="needs sweep"):
        tool.fn(case_directory=str(tmp_path), case_name="c", workflow="torque_sweep")


def test_local_case_given_through_a_variable_is_linted_too(tmp_path, monkeypatch) -> None:
    from elf_mcp_server.tools import elf_check_case

    (tmp_path / "C1.mai").write_text("USE  MAGIC  3.50\nPRE\nEND\nSOL MOME\nEND\n", encoding="ascii")
    (tmp_path / "C1.meg").write_text("BOOK MEP 3.50\nEND\n", encoding="ascii")
    monkeypatch.setenv("MY_ELF_RUN", str(tmp_path))
    assert "deck_lint" in elf_check_case(case_directory="$MY_ELF_RUN", case_name="C1")


def test_search_results_carry_the_id_that_read_expects() -> None:
    from elf_mcp_server.tools import elf_inspect

    hit = elf_inspect([{"kind": "search", "query": "magnet", "top_k": 1}])["results"][0]["result"][0]
    assert elf_inspect([{"kind": "read", "id": hit["id"]}])["results"][0]["ok"]
    for source in ("wiki", "help", "examples", "python"):
        for hit in elf_inspect([{"kind": "search", "query": "magnet", "source": source}])["results"][0]["result"][:1]:
            assert elf_inspect([{"kind": "read", "id": hit["id"], "source": source}])["results"][0]["ok"], source
