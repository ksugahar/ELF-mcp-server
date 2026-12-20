"""The .mag reader summarizes result records per solution step and material."""
from __future__ import annotations

from elf_mcp_server.mag_reader import summarize_mag_lines
from elf_mcp_server.python_facade_results import parse_run_result_path

MAG = """BOOK    MAP    3.50
SOLV    MAGIC         16.0000000000000  20260318
UNIT    M3EG   M       1.0000000000000
UNIT    M3EB   T       1.0000000000000
UNIT    M1MA   A       1.0000000000000
UNIT    M3EF   N       1.0000000000000
MGSC                   1.0000000000000
*SOL    MOME
MMB8T          1       0       1       1       2       3       4       5       6       7       8
TIME           0          0.000000000000E+00  1.000000000000E+00
M1MA           0       0       3       0  2.0000000E+00
M3EG           1       0       1       0  1.0E-02  0.0E+00  0.0E+00
M3EB           1       0       1       0  3.0E+00  4.0E+00  0.0E+00
M3EB           2       0       1       0  0.0E+00  0.0E+00  1.0E+00
M3EF           1       0       2       0  1.0E+00  0.0E+00  0.0E+00
M3EF           2       0       2       0  2.0E+00  1.0E+00  0.0E+00
*SOL    FIEL
TIME           0          0.000000000000E+00  1.000000000000E+00
BOOK    END
  1 M3EB       2       0       1       0       1       0       1       0
"""


def test_summary_per_step_and_material() -> None:
    summary = summarize_mag_lines(MAG.splitlines())
    assert summary["solver"] == "MAGIC" and summary["units"]["M3EB"] == "T"
    assert summary["structure_counts"]["MMB8T"] == 1
    mome = summary["steps"][0]
    assert mome["solution"] == "MOME" and mome["step"] == 0
    b = mome["quantities"]["M3EB"]["materials"]["1"]
    assert b["count"] == 2 and b["max_norm"] == 5.0 and b["min_norm"] == 1.0
    assert "sum" not in b
    force = mome["quantities"]["M3EF"]["materials"]["2"]
    assert force["sum"] == [3.0, 1.0, 0.0]
    assert mome["quantities"]["M1MA"]["materials"]["3"]["sum"] == 2.0
    assert mome["quantities"]["M3EG"]["position"] is True
    assert summary["steps"][1]["quantities"] == {}


def test_result_path_reads_mag_under_the_run_root(tmp_path, monkeypatch) -> None:
    (tmp_path / "case.mag").write_text(MAG, encoding="ascii")
    monkeypatch.setenv("ELF_MCP_RUN_ROOT", str(tmp_path))
    result = parse_run_result_path(str(tmp_path))
    assert result["status"] == "PASS"
    assert result["mag_results"][0]["source_file"] == "case.mag"
    assert "BOOK" not in str(result["mag_results"][0]["steps"])


FORT = """UNIT    M3ET   N/M**2  1.0000000000000
UNIT    M1ES   M**2    1.0000000000000
*SOL    FORT
TIME           0          0.000000000000E+00  1.000000000000E+00
MCM3T          1       0       9       1       3       2
M3ETG          1       0       9       0  1.0E+00  0.0E+00  0.0E+00
M3ET           1       0       9       0  0.0E+00  2.0E+00  0.0E+00
M1ES           1       0       9       0  5.0E-01
*SOL    FORT
TIME           0          0.000000000000E+00  1.000000000000E+00
M3ETG          1       0      10       0  0.0E+00  1.0E+00  0.0E+00
M3ET           1       0      10       0  3.0E+00  0.0E+00  0.0E+00
M1ES           1       0      10       0  1.0E+00
BOOK    END
"""


def test_stress_surface_force_and_torque() -> None:
    summary = summarize_mag_lines(FORT.splitlines())
    first = summary["steps"][0]["surface_integrals"]["9"]
    assert first["force"] == [0.0, 1.0, 0.0] and first["torque"] == [0.0, 0.0, 1.0]
    (total,) = summary["surface_totals"]
    assert total["elements"] == 2
    assert total["force"] == [3.0, 1.0, 0.0]
    assert total["torque"] == [0.0, 0.0, -2.0]
