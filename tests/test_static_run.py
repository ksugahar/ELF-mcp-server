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
    assert check(OUTWARD) == {"status": "closed"}
    assert "inward" in check([face[::-1] for face in OUTWARD])["problems"][0]
    assert "open edges" in check(OUTWARD[1:])["problems"][0]
    assert "counts twice" in check([*OUTWARD, OUTWARD[1]])["problems"][0]
    assert static_run.check_surface(tmp_path / "c.meg", [9])["status"] == "not_checked"


def test_missing_materials_are_named(tmp_path):
    meg, mai = _meg(tmp_path / "c.meg", OUTWARD), tmp_path / "c.mai"
    mai.write_text("PRE\n  COI1  2  0  100  8  8  A\n  AMP1  2  0  5\nEND\n", encoding="ascii")
    ask = lambda **k: static_run.check_materials(mai, meg, static_run.request_static(k, "MAGIC"))  # noqa: E731
    ask(stress_mids=[4], inductance=[{"mid": 2, "amp": 1}])
    with pytest.raises(ValueError, match="stress surface.*5"):
        ask(stress_mids=[5])
    with pytest.raises(ValueError, match="COI1.*3"):
        ask(inductance=[{"mid": 3, "amp": 1}])
    with pytest.raises(ValueError, match="coil.*7"):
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
    assert block["coupling"] == {"2-3": 0.5} and block["largest_asymmetry"] == 0.0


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
