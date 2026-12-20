"""torque_sweep workflow: request validation and guards (no product DLL is loaded)."""
from __future__ import annotations

import pytest

from elf_mcp_server import _product_worker as worker
from elf_mcp_server import product_runner as runner

SWEEP = {
    "rotor_mids": [1, 2, 6],
    "stress_mids": [7, 8, 9],
    "angles_deg": {"start_deg": 0, "stop_deg": 10, "step_deg": 5},
    "currents": [{"mid": 5, "amp": 50, "pole_pairs": 4, "phase_deg": 286, "offset_deg": 0}],
}


def test_range_expands_to_explicit_angles() -> None:
    request = runner._sweep_request(SWEEP)
    assert request["angles_deg"] == [0.0, 5.0, 10.0]
    assert request["rotor_mids"] == [1, 2, 6]


def test_range_in_the_wrong_direction_or_too_long_is_refused() -> None:
    with pytest.raises(ValueError, match="toward"):
        runner._sweep_request({**SWEEP, "angles_deg": {"start_deg": 0, "stop_deg": 10, "step_deg": -5}})
    with pytest.raises(ValueError, match="limit"):
        runner._sweep_request({**SWEEP, "angles_deg": {"start_deg": 0, "stop_deg": 5000, "step_deg": 1}})
    with pytest.raises(ValueError, match="needs sweep"):
        runner._sweep_request(None)


def test_worker_validates_every_field() -> None:
    request = runner._sweep_request(SWEEP)
    checked = worker._validate_sweep(request)
    assert checked["torque_component"] == "z"
    assert checked["currents"][0]["pole_pairs"] == 4
    for broken in (
        {**request, "rotor_mids": []},
        {**request, "rotor_mids": [0]},
        {**request, "stress_mids": [True]},
        {**request, "angles_deg": [float("nan")]},
        {**request, "angles_deg": [1.0] * 2001},
        {**request, "torque_component": "w"},
        {**request, "currents": [{"mid": 5, "amp": 1e9}]},
        {**request, "currents": [{"mid": 5, "amp": 1, "pole_pairs": 99}]},
    ):
        with pytest.raises(ValueError):
            worker._validate_sweep(broken)
    assert "torque_sweep" in worker._WORKFLOWS


def test_check_plans_the_sweep_calls_and_run_needs_confirmation(tmp_path) -> None:
    (tmp_path / "c.mai").write_text("USE MAGIC 3.50\n", encoding="utf-8")
    (tmp_path / "c.meg").write_text("x\n", encoding="utf-8")
    check = runner.check_product_case(str(tmp_path), "c", workflow="torque_sweep", collect_input_errors=True)
    assert {"SET_MOV1", "SET_AMP1", "GET_FORT"} <= set(check["planned_ctypes_calls"])
    run = runner.run_product_case(str(tmp_path), "c", workflow="torque_sweep", sweep=SWEEP)
    assert run["status"] == "confirmation_required" and run["ok"] is False
    with pytest.raises(ValueError, match="needs sweep"):
        runner.run_product_case(str(tmp_path), "c", workflow="torque_sweep")


def test_summary_and_table() -> None:
    result = {"angles_deg": [0.0, 1.0, 2.0], "torque": [1.0, 3.0, -1.0], "force": [[0, 0, 0]] * 3, "torque_component": "z"}
    summary = runner._sweep_summary(result)
    assert summary["max"] == {"value": 3.0, "angle_deg": 1.0}
    assert summary["min"] == {"value": -1.0, "angle_deg": 2.0}
    assert summary["mean"] == pytest.approx(1.0)


def test_detect_lists_every_runnable_workflow() -> None:
    from elf_mcp_server.product_runner import WORKFLOWS, discover_product

    assert discover_product()["supported_workflows"] == list(WORKFLOWS)
    assert "torque_sweep" in WORKFLOWS
