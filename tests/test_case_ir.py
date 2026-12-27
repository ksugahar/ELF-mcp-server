"""Neutral case description: validation and .mei/.mai generation (no product needed)."""
from __future__ import annotations

import copy
import re
import json
from pathlib import Path

import pytest

from elf_mcp_server.case_ir import CaseIRError, load_case, validate_case
from elf_mcp_server.case_writers import build_case_files

EXAMPLE = Path(__file__).resolve().parents[1] / "src" / "elf_mcp_server" / "examples" / "motor_8p12s_spm.case.json"


@pytest.fixture()
def case() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_example_validates_and_assigns_material_ids_in_part_order(case) -> None:
    validate_case(case)
    files = build_case_files(case)
    assert files.mids["rotor_core"] == [1]
    assert files.mids["coil_c"] == [8]
    assert files.mids["gap_surface"] == [9, 10, 11]


def test_mei_has_the_expected_commands(case) -> None:
    mei = build_case_files(case).mei.splitlines()
    assert mei[:2] == ["MODEL MAGIC T", "GSC 0.001"]
    assert "AA(CYLSOL,15,30,3,24,3)" in mei
    assert "TE(WLR,3)" in mei and "TE(WLR,-3)" in mei and "TE(WLR,2)" not in mei
    assert "ME(CPC,30,11)" in mei and "ME(CPC,90,3)" in mei
    assert "AA(SQRING,30.4,7.5,5,1.8,1,1)" in mei
    space = mei.index("SPACE")
    assert all(line != "NB(NAME,MCM,9)" for line in mei[:space]) and "NB(NAME,MCM,9)" in mei[space:]
    assert mei[-1] == "STOP"


def test_mai_has_materials_coils_origin_and_one_step(case) -> None:
    mai = build_case_files(case, cores=6).mai
    assert "HBCU  1   1.0   1000" in mai
    assert "HBCU  2  -12000   0.0" in mai and "HBCU  2   0.0   12000" in mai
    assert "COI1  6  0   50   8   8   A" in mai
    assert "ORI1  1  0  0 0 0  3" in mai and "ORI1  3  0  0 0 0  3" in mai
    assert "TIME  0  1.0  1.0" in mai and "NCPU  6" in mai and "BLAS  8" in mai  # BLAS is the precision, not a core count
    with pytest.raises(ValueError):
        build_case_files(case, cores=9)


def test_coil_section_divisions_are_selectable_per_coil(case) -> None:
    coil = next(p for p in case["parts"] if p["name"] == "coil_c")
    coil["section_divisions"] = [4, 2]
    mai = build_case_files(case).mai
    assert "COI1  8  0   50   4   2   A" in mai and "COI1  6  0   50   8   8   A" in mai
    for bad in ([4], [0, 4], [4, 101], 4, [4.5, 4], [True, 4]):
        coil["section_divisions"] = bad
        with pytest.raises(CaseIRError, match="section_divisions"):
            validate_case(case)
    del coil["section_divisions"]
    case["parts"][0]["section_divisions"] = [4, 4]
    with pytest.raises(CaseIRError, match="only coils"):
        validate_case(case)


def test_sweep_request_follows_the_excitation(case) -> None:
    sweep = build_case_files(case).sweep
    assert sweep["rotor_mids"] == [1, 2, 3]
    assert sweep["stress_mids"] == [9, 10, 11]
    offsets = {c["mid"]: c["offset_deg"] for c in sweep["currents"]}
    assert offsets == {6: 0.0, 7: 120.0, 8: -120.0}
    reversed_case = copy.deepcopy(case)
    reversed_case["excitation"]["sequence"] = -1
    offsets = {c["mid"]: c["offset_deg"] for c in build_case_files(reversed_case).sweep["currents"]}
    assert offsets == {6: 0.0, 7: -120.0, 8: 120.0}


@pytest.mark.parametrize(
    "edit, message",
    [
        (lambda c: c.update(schema="other"), "schema"),
        (lambda c: c.update(unexpected=1), "unknown key"),
        (lambda c: c["parts"][1].update(material="core_iron"), "permanent_magnet"),
        (lambda c: c["parts"][1].pop("magnet_direction"), "magnet_direction"),
        (lambda c: c["parts"][5].update(phase="D"), "phase"),
        (lambda c: c["parts"][0].update(phase="A"), "only coils"),
        (lambda c: c["parts"][3]["shape"].update(r_outer=10), "r_outer"),
        (lambda c: c["parts"][1]["pattern"].update(count=1), "count"),
        (lambda c: c["parts"].append(dict(c["parts"][0])), "unique"),
        (lambda c: c["motion"]["moving_parts"].append("nope"), "unknown part"),
        (lambda c: c["analysis"].update(stress_part="rotor_core"), "stress_surface"),
        (lambda c: c.pop("motion"), "needs motion"),
        (lambda c: c["materials"]["core_iron"].update(mu_r=0.5), "at least 1"),
    ],
)
def test_invalid_descriptions_are_refused(case, edit, message) -> None:
    edit(case)
    with pytest.raises(CaseIRError, match=message):
        validate_case(case)


def test_load_case_reports_bad_json() -> None:
    with pytest.raises(CaseIRError, match="not valid JSON"):
        load_case("{")


def test_case_modules_stay_standalone() -> None:
    root = Path(__file__).resolve().parents[1] / "src" / "elf_mcp_server"
    for name in ("case_ir.py", "case_writers.py"):
        source = (root / name).read_text(encoding="utf-8")
        assert "radia_mcp" not in source and "radia-mcp" not in source
        assert not re.search(r"^\s*(import|from)\s+radia\b", source, flags=re.M)
