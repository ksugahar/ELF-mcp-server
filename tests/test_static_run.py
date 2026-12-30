"""static workflow: request checks, surface check and report (no product DLL is loaded)."""
from __future__ import annotations

import pytest

from elf_mcp_server import _product_worker as worker
from elf_mcp_server import product_runner as runner
from elf_mcp_server import static_run
from elf_mcp_server.case_ir import example_case
from elf_mcp_server.case_writers import build_case_files
from elf_mcp_server.python_client import suggest_mei_mai_example

CUBE = {1: (0, 0, 0), 2: (1, 0, 0), 3: (1, 1, 0), 4: (0, 1, 0), 5: (0, 0, 1), 6: (1, 0, 1), 7: (1, 1, 1), 8: (0, 1, 1)}
OUTWARD = [(1, 4, 3, 2), (5, 6, 7, 8), (1, 2, 6, 5), (2, 3, 7, 6), (3, 4, 8, 7), (4, 1, 5, 8)]


def _meg(path, faces, mid=4):
    lines = ["BOOK  MEP  3.50"]
    lines += [f"MGR2 {n} 0 {x} {y} {z}" for n, (x, y, z) in CUBE.items()]
    lines += ["MCL8T 1 0 2 1 2 3 4 5 6 7 8"]
    lines += [f"MCM4T {i} 0 {mid} " + " ".join(map(str, face)) for i, face in enumerate(faces, 1)]
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


@pytest.mark.parametrize("evaluate, message", [
    (None, "needs evaluate"),
    ({}, "asks for nothing"),
    ({"stress": [4]}, "unknown keys"),
    ({"inductance": [{"mid": 2}]}, "mid and amp"),
    ({"inductance": [{"mid": 2, "amp": 0}]}, "must not be zero"),
    ({"inductance": [{"mid": 2, "amp": 1}, {"mid": 2, "amp": 2}]}, "twice"),
    ({"stress_mids": [4, 4]}, "twice"),
    ({"flux_linkage": [{"mid": 2, "nb3": 99}]}, "nb3"),
    ({"stress_mids": [4], "currents": [{"mid": 2, "amp": float("nan")}]}, "finite"),
])
def test_bad_requests_are_refused(evaluate, message):
    with pytest.raises(ValueError, match=message):
        static_run.request_static(evaluate, "MAGIC")


def test_only_magic():
    with pytest.raises(ValueError, match="MAGIC only"):
        static_run.request_static({"stress_mids": [4]}, "ELFIN")


def test_surface_check(tmp_path):
    check = lambda faces: static_run.check_surface(_meg(tmp_path / "c.meg", faces), [4])  # noqa: E731
    assert check(OUTWARD) == {"status": "closed", "bodies": 1}
    assert "inward" in check([face[::-1] for face in OUTWARD])["problems"][0]
    assert "open edges" in check(OUTWARD[1:])["problems"][0]
    assert "counts twice" in check([*OUTWARD, OUTWARD[1]])["problems"][0]
    assert static_run.check_surface(tmp_path / "c.meg", [9])["status"] == "not_checked"


def test_missing_materials_are_named(tmp_path):
    meg, mai = _meg(tmp_path / "c.meg", OUTWARD), tmp_path / "c.mai"
    mai.write_text("PRE\n COI1 2 0 100 8 8 A\n AMP1 2 0 5\nEND\nSOL MOME\n TIME 0\n COI1 3 0\nEND\n", encoding="ascii")
    ask = lambda **k: static_run.check_materials(mai, meg, static_run.request_static(k, "MAGIC"))  # noqa: E731
    ask(stress_mids=[4], inductance=[{"mid": 2, "amp": 1}])
    with pytest.raises(ValueError, match="stress surface.*5"):
        ask(stress_mids=[5])
    with pytest.raises(ValueError, match="coil elements.*3"):
        ask(inductance=[{"mid": 3, "amp": 1}])
    with pytest.raises(ValueError, match="coil elements.*7"):
        ask(flux_linkage=[{"mid": 7}])


class _LinearCoils:
    """Two coupled coils and a magnet; force is the square of the first current."""

    def __init__(self):
        self.amp, self.solved = {2: 5.0, 3: 0.0}, None
        for name in ("SET_AMP1", "SOL_MOME", "GET_FORT", "GET_FLUM"):
            setattr(self, name, self._wrap(getattr(self, f"_{name.lower()}")))

    @staticmethod
    def _wrap(function):
        def call(*args):
            return function(*[a._obj for a in args])
        return call

    def _set_amp1(self, mid, amp):
        self.amp[mid.value] = amp.value

    def _sol_mome(self):
        self.solved = dict(self.amp)

    def _get_fort(self, mid, *out):
        out[2].value = self.solved[2] ** 2

    def _get_flum(self, mid, nb3, source, out):
        own, other = mid.value, 5 - mid.value
        out.value = 0.5 + {2: 4.0, 3: 1.0}[own] * self.solved[own] + 1.0 * self.solved[other]


def test_force_and_inductance_from_one_request():
    request = static_run.request_static(
        {"stress_mids": [4], "flux_linkage": [{"mid": 2}], "currents": [{"mid": 2, "amp": 3}],
         "inductance": [{"mid": 2, "amp": 2}, {"mid": 3, "amp": 10}]}, "MAGIC")
    raw = worker._run_static(_LinearCoils(), request, calls := [])
    assert calls == ["SET_AMP1", "SOL_MOME", "GET_FORT", "GET_FLUM"] and raw["solves"] == 4
    report = static_run.report_static(request, raw, {"status": "closed"})
    assert report["force"]["force"] == [0.0, 0.0, 9.0]
    assert report["flux_linkage"] == {"psi_mid2": 12.5}
    block = report["inductance"]
    assert block["matrix"] == [[4.0, 1.0], [1.0, 1.0]]  # the magnet's 0.5 Wb is gone
    assert block["coupling"] == {"2-3": 0.5} and block["largest_asymmetry_H"] == 0.0


def test_deck_currents_are_used_when_none_are_given():
    request = static_run.request_static({"stress_mids": [4]}, "MAGIC")
    dll = _LinearCoils()
    assert worker._run_static(dll, request, [])["surfaces"][0][2] == 25.0


def test_plan_and_confirmation(tmp_path):
    (tmp_path / "c.mai").write_text("USE MAGIC 3.50\n", encoding="ascii")
    _meg(tmp_path / "c.meg", OUTWARD)
    reply = runner.run_product_case(str(tmp_path), "c", workflow="static", evaluate={"stress_mids": [4]})
    assert reply["status"] == "confirmation_required"
    assert reply["planned_ctypes_calls"] == ["START_PRE", "SOL_MOME", "GET_FORT", "SOL_END", "DE_ALLOCATE", "CLOSE_FILE"]


def test_written_surfaces_are_single_closed_cylinders():
    mei = build_case_files(example_case()).mei
    assert mei.count("AA(CYLSUR,") == 1 and "AA(DISK," not in mei
    starter = suggest_mei_mai_example("電磁石の吸引力")
    static_run.request_static(starter["evaluate"], "MAGIC")
    assert "NB(NAME,MCM,4)" in starter["mei_text"]


def _files(tmp_path, meg_lines, mai="PRE\n COI1 2 0 9 8 8 A\n AMP1 2 0 5\nEND\nSOL MOME\n TIME 0\nEND\n"):
    (tmp_path / "c.mai").write_text(mai, encoding="ascii")
    (tmp_path / "c.meg").write_text("\n".join(meg_lines) + "\n", encoding="ascii")
    return tmp_path / "c.mai", tmp_path / "c.meg"


def _bars(count, shift=1.0):
    """count hexes side by side in y, current along z."""
    lines, node = [], 1
    for k in range(count):
        y = k * shift
        corners = [(0, y), (1, y), (1, y + 1), (0, y + 1)]
        for i, (x, yy) in enumerate(corners * 2):
            lines.append(f"MGR1 {node + i} 0 {x} {yy} {i // 4}")
        lines.append(f"MCL8T {k + 1} 0 2 " + " ".join(str(node + i) for i in range(8)))
        node += 8
    return lines


def test_parallel_coil_elements_need_their_number(tmp_path):
    ask = lambda n: static_run.request_static({"inductance": [{"mid": 2, "amp": 6, "sections": n}]}, "MAGIC")  # noqa: E731
    mai, meg = _files(tmp_path, _bars(3))
    assert static_run.coil_sections(meg, [2]) == {2: ([3], 3)}
    with pytest.raises(ValueError, match="give sections: 3"):
        static_run.check_materials(mai, meg, ask(1))
    static_run.check_materials(mai, meg, ask(3))
    mai, meg = _files(tmp_path, _bars(3, shift=5.0))  # separate paths: series or parallel is the caller's knowledge
    assert static_run.coil_sections(meg, [2]) == {2: ([1], 3)}
    series, parallel = ask(1), ask(3)
    static_run.check_materials(mai, meg, series)
    static_run.check_materials(mai, meg, parallel)
    assert "3 separate current paths" in series["notes"][0] and "notes" not in parallel
    with pytest.raises(ValueError, match="sections"):
        static_run.check_materials(mai, meg, ask(2))
    raw = {"solves": 2, "inductance_tests": [[0.0], [36.0]]}
    assert static_run.report_static(ask(3), raw, None)["inductance"]["matrix"] == [[2.0]]  # 36 / 3 / 6


@pytest.mark.parametrize("sol", [
    "SOL MOMC\n TIME 0\nEND\n", "SOL MOME\n TIME 0\n TIME 1 1.0 1.0\nEND\n", "SOL MOME\n TIME 4 0.001 1.0\nEND\n", "",
])
def test_static_refuses_other_analyses(tmp_path, sol):
    mai, meg = _files(tmp_path, _bars(1), "PRE\n COI1 2 0 9 8 8 A\n AMP1 2 0 5\nEND\n" + sol)
    with pytest.raises(ValueError, match="one magnetostatic SOL MOME"):
        static_run.check_materials(mai, meg, static_run.request_static({"flux_linkage": [{"mid": 2}]}, "MAGIC"))


def test_static_refuses_planar_meshes(tmp_path):
    mai, meg = _files(tmp_path, ["MCM2K 1 0 4 1 2"])
    with pytest.raises(ValueError, match="3-D"):
        static_run.check_materials(mai, meg, static_run.request_static({"stress_mids": [4]}, "MAGIC"))


def test_each_body_of_a_surface_is_checked(tmp_path):
    lines, element = [], 1
    for body, (scale, faces) in enumerate([(10.0, OUTWARD), (1.0, [f[::-1] for f in OUTWARD])]):
        for n, (x, y, z) in CUBE.items():
            lines.append(f"MGR2 {n + 8 * body} 0 {x * scale + 50 * body} {y * scale} {z * scale}")
        for face in faces:
            lines.append(f"MCM4T {element} 0 {4 + body} " + " ".join(str(n + 8 * body) for n in face))
            element += 1
    found = static_run.check_surface(_files(tmp_path, lines)[1], [4, 5])
    assert found["bodies"] == 2 and len(found["problems"]) == 1
    assert found["problems"][0].startswith("material id 5: the normals point inward")


def test_touching_seven_digit_fields_are_read(tmp_path):
    line = "MCM4T" + "".join(f"{v:7d}" for v in (1000000, 0, 4, 1000001, 1000002, 1000003, 1000004))
    meg = _files(tmp_path, [line])[1]
    assert list(static_run._elements(meg)) == [("MCM4T", 4, [1000001, 1000002, 1000003, 1000004])]


@pytest.mark.parametrize("evaluate, message", [
    ({"flux_linkage": [{"mid": 2, "source_mdi": 3}]}, "source_mdi"),
    ({"stress_mids": [4], "currents": {}}, "must be a list"),
    ({"stress_mids": [4], "currents": False}, "must be a list"),
    ({"flux_linkage": [{"mid": 2, "nb3": 1}, {"mid": 2, "nb3": 8}]}, "twice"),
])
def test_nested_mistakes_are_refused(evaluate, message):
    with pytest.raises(ValueError, match=message):
        static_run.request_static(evaluate, "MAGIC")


def test_bias_current_reaches_the_inductance_with_or_without_a_force_request():
    seen = []
    for extra in ({}, {"stress_mids": [4]}):
        dll = _LinearCoils()
        request = static_run.request_static(
            {"currents": [{"mid": 3, "amp": 20}], "inductance": [{"mid": 2, "amp": 1}], **extra}, "MAGIC")
        worker._run_static(dll, request, [])
        seen.append(dll.solved)
    assert seen == [{2: 1.0, 3: 20.0}] * 2


def test_negative_self_inductance_has_no_coupling():
    request = static_run.request_static({"inductance": [{"mid": 2, "amp": 1}, {"mid": 3, "amp": 1}]}, "MAGIC")
    raw = {"solves": 3, "inductance_tests": [[0.0, 0.0], [-1.0, 0.5], [0.25, 1.0]]}
    block = static_run.report_static(request, raw, None)["inductance"]
    assert block["coupling"] == {"2-3": None} and block["largest_asymmetry_H"] == 0.25 and "not positive" in block["warning"]


def test_old_three_id_sweep_is_refused(tmp_path):
    mai, meg = _files(tmp_path, ["MCM4T 1 0 9 1 2 3 4", "MMB8T 1 0 1 1 2 3 4 5 6 7 8"], "PRE\n ORI1 1 0 0 0 0 3\nEND\n")
    sweep = {"rotor_mids": [1], "stress_mids": [9, 10, 11], "angles_deg": [0.0]}
    reply = runner.check_request(str(tmp_path), "c", solver="MAGIC", workflow="torque_sweep", sweep=sweep)
    assert reply["status"] == "error" and "10, 11" in reply["error"]
    assert runner.check_request(str(tmp_path), "c", solver="MAGIC", workflow="torque_sweep",
                                sweep={**sweep, "stress_mids": [9]})["status"] == "ok"


def test_elfin_is_not_ready_for_static(tmp_path):
    _files(tmp_path, _bars(1))
    check = runner.check_product_case(str(tmp_path), "c", solver="ELFIN", workflow="static", collect_input_errors=True)
    assert not check["ready"] and any("MAGIC only" in reason for reason in check["blocking_reasons"])


def test_the_worker_accepts_the_checked_request(tmp_path, monkeypatch):
    """The parent normalizes the request, may add notes, and the worker checks it again."""
    _files(tmp_path, _bars(2, shift=5.0))
    dll = tmp_path / "magh1600.dll"
    dll.write_bytes(b"x")
    monkeypatch.setattr(runner, "discover_product", lambda *a, **k: {
        "status": "ready", "available": True, "solvers": {"MAGIC": {"available": True, "dll": {"path": str(dll)}}}})

    def fake(request, *args, **kwargs):
        checked = worker._validate_evaluate(request["evaluate"])
        (tmp_path / "c.mao").write_text("done", encoding="ascii")
        return {"exit_code": 0, "timed_out": False, "elapsed_seconds": 0.1, "stdout_bytes": 0, "stderr_bytes": 0,
                "worker_result": {"ok": True, "calls": [], "static": worker._run_static(_LinearCoils(), checked, [])}}

    monkeypatch.setattr(runner, "_run_worker", fake)
    reply = runner.run_product_case(str(tmp_path), "c", workflow="static", confirm_product_execution=True,
                                    evaluate={"inductance": [{"mid": 2, "amp": 1}]})
    assert reply["ok"] and "2 separate current paths" in reply["static"]["notes"][0]
