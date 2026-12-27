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


def test_flux_linkage_entries_are_validated() -> None:
    request = runner._sweep_request({**SWEEP, "flux_linkage": [{"mid": 5}, {"mid": 6, "nb3": 8, "source_mid": 5}]})
    checked = worker._validate_sweep(request)
    assert checked["flux_linkage"] == [{"mid": 5, "nb3": 4, "source_mid": 0}, {"mid": 6, "nb3": 8, "source_mid": 5}]
    for broken in ([{"mid": 0}], [{"mid": 5, "nb3": 0}], [{"mid": 5, "source_mid": -1}], [{"mid": 5}] * 17, "5"):
        with pytest.raises(ValueError):
            worker._validate_sweep({**request, "flux_linkage": broken})


def test_speed_needs_flux_linkage_and_is_not_sent_to_the_worker(tmp_path) -> None:
    (tmp_path / "c.mai").write_text("USE MAGIC 3.50\n", encoding="utf-8")
    (tmp_path / "c.meg").write_text("x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="add flux_linkage"):
        runner.run_product_case(str(tmp_path), "c", workflow="torque_sweep", sweep={**SWEEP, "speed_rpm": 1000})
    with pytest.raises(ValueError, match="speed_rpm"):
        runner.run_product_case(str(tmp_path), "c", workflow="torque_sweep",
                                sweep={**SWEEP, "flux_linkage": [{"mid": 5}], "speed_rpm": 0})
    assert "speed_rpm" not in runner._sweep_request({**SWEEP, "speed_rpm": 1000})
    plan = runner.run_product_case(str(tmp_path), "c", workflow="torque_sweep", sweep={**SWEEP, "flux_linkage": [{"mid": 5}]})
    assert plan["planned_ctypes_calls"][plan["planned_ctypes_calls"].index("GET_FORT") + 1] == "GET_FLUM"


def test_induced_voltage_is_minus_dpsi_dt(tmp_path) -> None:
    import math

    angles = [0.0, 1.0, 2.0, 3.0]
    psi = [math.cos(math.radians(4 * a)) for a in angles]
    result = {
        "angles_deg": angles, "torque": [0.0] * 4, "force": [[0.0, 0.0, 0.0]] * 4, "torque_component": "z",
        "flux_linkage": {"entries": [{"mid": 5, "nb3": 4, "source_mid": 0}], "values": [[p] for p in psi]},
    }
    columns = runner._flux_columns(result, 600.0)
    omega = 600.0 * 2 * math.pi / 60
    expected = -omega * (psi[2] - psi[0]) / math.radians(2.0)
    assert columns["psi_mid5"] == psi
    assert columns["emf_mid5"][1] == pytest.approx(expected)
    assert runner._flux_columns(result, None) == {"psi_mid5": psi}
    path = tmp_path / "t.csv"
    runner._write_sweep_csv(path, result, columns)
    header, first = path.read_text(encoding="utf-8").splitlines()[:2]
    assert header == "angle_deg,Tz,Fx,Fy,Fz,psi_mid5,emf_mid5"
    assert len(first.split(",")) == 7


def test_emf_is_exact_for_a_quadratic_on_uneven_angles() -> None:
    angles = [0.0, 1.0, 3.0, 4.0]
    result = {"angles_deg": angles, "flux_linkage": {
        "entries": [{"mid": 6, "nb3": 4, "source_mid": 0}], "values": [[a * a] for a in angles]}}
    emf = runner._flux_columns(result, 1000.0)["emf_mid6"]
    per_degree = [-e / 6000.0 for e in emf]  # 1000 rpm = 6000 deg/s
    assert per_degree[1:3] == pytest.approx([2.0, 6.0])


@pytest.mark.parametrize("angles, flux, message", [
    ([5], [{"mid": 6}], "at least two"),
    ([0, 1, 0], [{"mid": 6}], "increase or decrease"),
    ([0, 1], [{"mid": 6}, {"mid": 6, "nb3": 8}], "twice"),
])
def test_bad_flux_requests_fail_before_the_solve(angles, flux, message, tmp_path) -> None:
    sweep = {"rotor_mids": [1], "stress_mids": [9], "angles_deg": angles, "flux_linkage": flux, "speed_rpm": 1000}
    with pytest.raises(ValueError, match=message):
        runner.run_product_case(str(tmp_path), "c", workflow="torque_sweep", sweep=sweep)


def test_torque_only_sweep_does_not_need_the_flux_export() -> None:
    from types import SimpleNamespace

    dll = SimpleNamespace(SET_MOV1=SimpleNamespace(), SET_AMP1=SimpleNamespace(), GET_FORT=SimpleNamespace())
    worker._configure_sweep(dll, flux=False)


def test_nearly_equal_angles_do_not_divide_by_zero() -> None:
    angles = [28.0, 29.0, 29.000000000000004]
    result = {"angles_deg": angles, "flux_linkage": {
        "entries": [{"mid": 6, "nb3": 4, "source_mid": 0}], "values": [[a] for a in angles]}}
    assert len(runner._flux_columns(result, 1000.0)["emf_mid6"]) == 3


def test_repeated_material_ids_are_refused_before_a_run() -> None:
    from elf_mcp_server.product_runner import _sweep_request

    base = {"rotor_mids": [1], "stress_mids": [7, 8], "angles_deg": [0.0]}
    assert _sweep_request(base)["stress_mids"] == [7, 8]
    for change in ({"stress_mids": [7, 8, 8]}, {"rotor_mids": [1, 1]},
                   {"currents": [{"mid": 5, "amp": 1}, {"mid": 5, "amp": 2}]}):
        with pytest.raises(ValueError, match="twice"):
            _sweep_request({**base, **change})


@pytest.mark.parametrize(("stop", "step", "expected"), [(10, 6, [0, 6]), (9.999999, 10, [0]), (1, 0.1, 11), (-9, -3, [0, -3, -6, -9]), (180, 1, 181)])
def test_angle_range_never_passes_its_end(stop, step, expected) -> None:
    from elf_mcp_server.product_runner import _sweep_request

    angles = _sweep_request({"rotor_mids": [1], "stress_mids": [7],
                             "angles_deg": {"start_deg": 0, "stop_deg": stop, "step_deg": step}})["angles_deg"]
    assert len(angles) == expected if isinstance(expected, int) else angles == expected
