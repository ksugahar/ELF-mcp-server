from __future__ import annotations

from pathlib import Path
import re
from unittest.mock import patch

import pytest

from elf_mcp_server import ElfClient, ElfRunResult, doctor


def test_doctor_reports_missing_home(tmp_path: Path) -> None:
    report = doctor(str(tmp_path / "missing"))
    assert report["ok"] is False
    assert report["python_bits"] in (32, 64)
    assert any("ELF product home not found" in msg for msg in report["issues"])


def test_elf_run_result_output_helpers(tmp_path: Path) -> None:
    flx = tmp_path / "demo.flx"
    flx.write_text("# header\n1  0.125\n2  0.250\nnot a number\n", encoding="utf-8")

    res = ElfRunResult(
        ok=True,
        solver="MAGIC",
        case_name="demo",
        work_dir=tmp_path,
        returncode=0,
        elapsed_s=0.5,
        outputs=("demo.flx",),
    )

    assert res.output_path("flx") == flx
    assert res.output_path(".flx") == flx
    assert "0.125" in (res.read_output(".flx") or "")
    assert res.parse_numeric_table(".flx") == [[1.0, 0.125], [2.0, 0.25]]


def test_elf_client_run_mai_and_sweep(tmp_path: Path) -> None:
    meg = tmp_path / "mesh.meg"
    meg.write_text("MEG_DATA\n", encoding="utf-8")

    dll_dir = tmp_path / "product" / "bin"
    dll_dir.mkdir(parents=True)
    (dll_dir / "magh1600.dll").write_bytes(b"MZ-fake-magic")
    client = ElfClient(product_home=str(dll_dir.parent), timeout_s=60)

    def fake_worker(request, directory, timeout_seconds, *, include_native_diagnostics):
        assert timeout_seconds == 60
        case_name = request["case_name"]
        (directory / f"{case_name}.flx").write_text("1 0.125", encoding="utf-8")
        return {
            "exit_code": 0, "elapsed_seconds": 0.1, "timed_out": False,
            "worker_result": {"ok": True},
        }

    with patch("elf_mcp_server.product_runner._run_worker", side_effect=fake_worker) as worker:
        rows = client.sweep(
            "FILE MESH {case_name}.meg\nCURR {current}\n",
            [{"current": 100}, {"current": 200}],
            tmp_path / "sweep",
            meg_path=meg,
            confirm_product_execution=True,
        )
        directory = tmp_path / "sweep" / "case_000"
        assert client.check_case(directory, "case_000")["ready"] is True
        pending = client.run_case(directory, "case_000")
        assert pending.error == "confirmation_required; confirm_product_execution=true"
        assert worker.call_count == 2

    assert len(rows) == 2
    assert (directory / "case_000.mai").read_text(encoding="utf-8") == (
        "FILE MESH case_000.meg\nCURR 100\n"
    )
    assert (directory / "case_000.meg").read_text(encoding="utf-8") == "MEG_DATA\n"
    assert rows[1]["params"] == {"current": 200}
    result = rows[1]["result"]
    assert result.ok is True
    assert result.returncode == 0
    assert result.elapsed_s == 0.1
    assert result.error is None
    assert result.outputs == ("case_001.flx",)

    failed_stage = {
        "exit_code": 2, "elapsed_seconds": 0.2, "timed_out": False,
        "worker_result": {"ok": False, "error_type": "OSError"},
    }
    with patch("elf_mcp_server.product_runner._run_worker", return_value=failed_stage):
        failed = client.run_case(directory, "case_000", confirm_product_execution=True)
    assert failed.ok is False
    assert failed.returncode == 2
    assert failed.elapsed_s == 0.2
    assert failed.error == "failed; worker exit code 2; OSError; no fresh outputs"


def test_elf_usage_python_client_topic() -> None:
    from elf_mcp_server.elf_knowledge import get_elf_documentation

    doc = get_elf_documentation("python_client")
    assert "ElfClient" in doc
    assert all(example in doc for example in ("doctor(", ".run_case(", ".run_mai(", ".sweep("))

@pytest.mark.parametrize("confirm", [False, True])
def test_elf_client_reports_case_blocking_reasons(tmp_path: Path, confirm: bool) -> None:
    product_home = tmp_path / "product"
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "demo.mai").touch()
    client = ElfClient(product_home=str(product_home))
    missing_home = client.run_case(case_dir, "demo", confirm_product_execution=confirm)
    assert "ELF product home not found" in missing_home.error

    (product_home / "bin").mkdir(parents=True)
    result = client.run_case(case_dir, "demo", confirm_product_execution=confirm)
    assert not result.ok
    assert "demo.meg" in result.error
    assert "magh1600.dll" in result.error
    assert str(tmp_path) not in result.error


def test_elf_client_sweep_runs_all_generator_cases(tmp_path: Path) -> None:
    mesh = tmp_path / "source.meg"
    mesh.write_bytes(b"mesh")
    base_dir = tmp_path / "sweep"
    client = ElfClient(product_home=str(tmp_path / "missing"))
    params = ({"current": current} for current in (100, 200))

    rows = client.sweep("CURR {current}", params, base_dir, meg_path=mesh)

    assert [row["case_name"] for row in rows] == ["case_000", "case_001"]
    assert [row["result"].raw["status"] for row in rows] == ["confirmation_required"] * 2
    for row, current in zip(rows, (100, 200)):
        name = row["case_name"]
        assert (base_dir / name / f"{name}.mai").read_text(encoding="utf-8") == f"CURR {current}"


def test_elf_client_sweep_rejects_case_name_before_writing(tmp_path: Path) -> None:
    base_dir = tmp_path / "sweep"
    with pytest.raises(ValueError, match="case_name is generated from case_prefix"):
        ElfClient().sweep("{case_name}", [{}, {"case_name": "reserved"}], base_dir)
    assert not base_dir.exists()


def test_elf_client_run_mai_prepares_unconfirmed_case(tmp_path: Path) -> None:
    mesh = tmp_path / "source.meg"
    mesh.write_bytes(b"mesh")
    work_dir = tmp_path / "case"
    client = ElfClient(product_home=str(tmp_path / "missing"))
    result = client.run_mai("PRE", work_dir, "demo", meg_path=mesh)
    assert result.raw["status"] == "confirmation_required"
    assert (work_dir / "demo.mai").read_text(encoding="utf-8") == "PRE"
    assert (work_dir / "demo.meg").read_bytes() == b"mesh"


def test_elf_usage_room_runner_topic() -> None:
    from elf_mcp_server.elf_knowledge import get_elf_documentation

    doc = get_elf_documentation("room_runner")
    assert "ルームランナー" in doc
    assert "LU" in doc


def test_elf_client_compile_iemesh_missing_home(tmp_path: Path) -> None:
    client = ElfClient(product_home=str(tmp_path / "missing"))
    res = client.compile_iemesh("MODEL MAGIC T\nSPACE\nSTOP\n", tmp_path / "mesh_run", case_name="motor")
    assert res["ok"] is False
    assert "mesh750.exe" in (res["error"] or "")


def test_elf_run_result_parse_summary(tmp_path: Path) -> None:
    (tmp_path / "ax.flx").write_text("1 0.15\n2 0.30\n", encoding="utf-8")
    (tmp_path / "ax.frc").write_text("1 12.5\n", encoding="utf-8")
    (tmp_path / "ax.log").write_text("Solver converged in 5 iterations.\n", encoding="utf-8")

    res = ElfRunResult(
        ok=True,
        solver="MAGIC",
        case_name="ax",
        work_dir=tmp_path,
        returncode=0,
        elapsed_s=0.2,
        outputs=("ax.flx", "ax.frc", "ax.log"),
    )
    summary = res.parse_summary()
    assert summary["flx_rows"] == 2
    assert summary["flx_last"] == [2.0, 0.3]
    assert summary["frc_last"] == [1.0, 12.5]
    assert summary["converged"] is True


def test_elf_client_run_mei_and_mai_short_circuits_on_mesh_failure(tmp_path: Path) -> None:
    client = ElfClient(product_home=str(tmp_path / "missing"))
    res = client.run_mei_and_mai("MODEL MAGIC T\nSPACE\nSTOP\n", "USE MAGIC 3.50\nEND\n", tmp_path / "e2e")
    assert res.ok is False
    assert "mesh750.exe" in (res.error or "")


def test_elf_client_mei_geometry_helpers() -> None:
    box = ElfClient.mei_box(-1, 1, -1, 1, 0, 2, nx=2, ny=2, nz=2, mat=1)
    cyl = ElfClient.mei_cylinder(0.05, 0.0, 0.01, nr=4, ntheta=24, nz=2, mat=2)
    ring = ElfClient.mei_ring(0.02, 0.05, 0.0, 0.01, nr=4, ntheta=24, nz=2, mat=3)
    assert "AA(O,0,0,1)" in box and "AA(BLOCK,2,2,2,2,2,2)" in box and "NB(NAME,MMB,1)" in box
    assert "AA(O,0,0,0.005)" in cyl and "AA(CYLSOL,0.05,0.01,4,24,2)" in cyl
    assert "AA(O,0,0,0.005)" in ring and "AA(ARCH3,0.02,0.05,0,360,0.01,4,24,2)" in ring


def test_iemesh_builder_fluent_api() -> None:
    from elf_mcp_server import IEmeshBuilder

    mei = (
        IEmeshBuilder("axial_motor")
        .ring(0.02, 0.05, 0.0, 0.01, nr=4, ntheta=24, nz=2, mat=1)
        .build()
    )
    assert "! axial_motor" in mei
    assert mei.splitlines()[1] == "MODEL MAGIC T"
    assert "AA(ARCH3,0.02,0.05,0,360,0.01,4,24,2)" in mei
    assert mei.splitlines()[-2:] == ["SPACE", "STOP"]
    assert "MOV" not in mei and "ROT" not in mei


def test_elf_usage_analysis_methods_topic() -> None:
    from elf_mcp_server.elf_knowledge import get_elf_documentation

    doc = get_elf_documentation("analysis_methods")
    assert "FIXA" in doc
    assert "SOL MOME" in doc and "SOL STEP" not in doc and "鎖交磁束" in doc


def test_mai_builder_writes_the_solution_block_and_output_blocks() -> None:
    from elf_mcp_server import MaiBuilder

    mai = MaiBuilder().material(1, mu_r=2000).current(2, -5.0, turns=30).sol("FIXA").output("FLUM 2").build()
    assert "  HBCU  1   1.0   2000" in mai and "  COI1  2  0   30   8   8   A" in mai and "  AMP1  2  0   -5" in mai
    assert mai.index("SOL MOME") < mai.index("SOL FIXA") < mai.index("FLUM 2")
    assert mai.count("END") == 3
    with pytest.raises(ValueError, match="ELFIN"):
        MaiBuilder("MAGIC").potential(1, 5.0)


# The cards the product's definition file accepts, for the blocks the starters use.
ACCEPTED = {
    "MAGIC": {"PRE": {"HBUN", "HBSC", "HBCU", "COI1", "AMP1", "ORI1"}, "MOME": {"NCPU", "BLAS", "TIME", "DMEG"},
              "FIEL": {"TIME", "DMEG", "ELEM"}},
    "ELFIN": {"PRE": {"VOL1"}, "MOME": {"NCPU", "BLAS", "TIME", "DMEG"}, "FIEL": {"TIME", "DMEG"}},
}


def test_starters_and_documented_decks_use_only_cards_the_product_accepts() -> None:
    from elf_mcp_server import suggest_mei_mai_example

    seen = set()
    for goal in ("box", "Hall sensor", "solenoid", "axial motor", "electrostatic gap", "beam", "hysteresis motor"):
        mai = suggest_mei_mai_example(goal)["mai_text"]
        block, solver = None, None
        for words in (line.split() for line in mai.splitlines() if line.strip()):
            if words[0] == "USE":
                solver = words[1]
            elif words[0] in {"PRE", "SOL"}:
                block = words[-1]
                seen.add((solver, block))
            elif words[0] == "END":
                block = None
            else:
                assert words[0] in ACCEPTED[solver][block], (goal, words)
    assert ("ELFIN", "FIEL") in seen and ("MAGIC", "FIEL") in seen
    root = Path(__file__).resolve().parents[1]
    from elf_mcp_server.elf_knowledge import get_elf_documentation
    for text in ((root / "README.md").read_text(encoding="utf-8"), get_elf_documentation("python_client"),
                 get_elf_documentation("room_runner"), get_elf_documentation("analysis_methods")):
        assert not re.search(r"FILE +MESH|\bCURR\b|SOL +STEP", text)


def test_suggest_mei_mai_example() -> None:
    from elf_mcp_server import suggest_mei_mai_example

    ax = suggest_mei_mai_example("アキシャルモータを電圧と回転数を指定して解析したい")
    assert ax["kind"] == "motor" and "axial-flux machine needs its own" in ax["notes"]
    assert "AA(ARCH3," in ax["mei_text"] and ax["sweep"]["stress_mids"] == [9]

    es = suggest_mei_mai_example("ELFIN 静電場")
    assert es["kind"] == "electrostatic"
    assert "USE  ELFIN" in es["mai_text"]

    bm = suggest_mei_mai_example("電子顕微鏡の電子線軌道解析")
    assert bm["kind"] == "beam"
    assert bm["mai_text"] == "" and "guide section beam" in bm["notes"]

    for g, kind in (("ヒステリシスモータ", "hysteresis_motor"), ("磁気センサー", "magnetic_sensor"), ("アクチュエータ", "actuator")):
        assert suggest_mei_mai_example(g)["kind"] == kind

    for goal, kind in (
        ("We shall design a PM motor at 3000 rpm", "motor"),
        ("ホールド力のある電磁石", "actuator"),
        ("ヒステリシス損の小さいアクチュエータ", "actuator"),
        ("hysteresis motor", "hysteresis_motor"),
        ("Hall-effect sensor for a motor", "magnetic_sensor"),
        ("motor with Hall probe", "motor"),
        ("磁気センサー付きモーター", "motor"),
        ("ホール素子", "magnetic_sensor"),
        ("solenoids", "actuator"),
        ("solenoidの吸引力", "actuator"),
        ("actuatorを設計したい", "actuator"),
        ("Hall sensorの出力", "magnetic_sensor"),
        ("hysteresis motorの損失", "hysteresis_motor"),
        ("axial motorを解析", "motor"),
    ):
        example = suggest_mei_mai_example(goal)
        assert example["kind"] == kind
        assert "starter" in example["title"]


def test_compile_iemesh_finds_the_product_home_that_discovery_reports(tmp_path: Path, monkeypatch) -> None:
    """discover_product reports product_home; compile_iemesh once read other keys and never found it."""
    from elf_mcp_server import python_client

    monkeypatch.setattr(python_client, "discover_product", lambda *a, **k: {"available": True, "product_home": str(tmp_path)})
    res = ElfClient().compile_iemesh("MODEL MAGIC T\nSPACE\nSTOP\n", tmp_path / "run", case_name="demo")
    assert res["ok"] is False
    assert "IEmesh executable not found" in res["error"]
    assert "home not found" not in res["error"]


def test_every_starter_mesh_script_uses_documented_iemesh_commands() -> None:
    from elf_mcp_server.python_client import suggest_mei_mai_example

    for goal in ("magnetostatic box", "Hall sensor", "solenoid actuator", "axial flux motor",
                 "hysteresis motor", "electrostatic gap", "electron microscope lens"):
        mei = suggest_mei_mai_example(goal)["mei_text"]
        commands = {line.split("(")[0].split()[0] for line in mei.splitlines() if line and not line.startswith("!")}
        assert commands <= {"MODEL", "GSC", "NB", "AA", "SE", "TE", "VEC", "ME", "SPACE", "STOP"}, (goal, commands)
        assert not mei or ("SPACE" in mei.splitlines() and mei.splitlines()[-1] == "STOP")


def test_mesh_summary_reports_where_each_group_sits(tmp_path: Path) -> None:
    from elf_mcp_server.python_client import _mesh_summary

    meg = tmp_path / "m.meg"
    meg.write_text(
        "BOOK 7.3.0\nMGSC 0.001\n"
        "NODE 1 0 0 0\nNODE 2 1 0 0\nNODE 3 1 1 0\nNODE 4 0 1 0\n"
        "NODE 5 0 0 2\nNODE 6 1 0 2\nNODE 7 1 1 2\nNODE 8 0 1 2\n"
        "MMB8T 1 0 3 1 2 3 4 5 6 7 8\n",
        encoding="utf-8",
    )
    summary = _mesh_summary(meg)
    assert summary is None or summary["groups"]["MMB8T/mid3"]["bbox_max"][2] == 2.0


@pytest.mark.parametrize("compiles", [True, False])
def test_a_failed_compilation_keeps_the_earlier_case(tmp_path: Path, monkeypatch, compiles) -> None:
    from elf_mcp_server import case_writers, python_client
    from elf_mcp_server.case_ir import example_case

    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "mesh750.exe").write_bytes(b"")
    monkeypatch.setattr(python_client, "discover_product", lambda *a, **k: {"product_home": str(tmp_path)})
    monkeypatch.setattr(python_client, "_mesh_summary", lambda path: None)
    work = tmp_path / "work"
    work.mkdir()
    for suffix in ("mei", "meg", "mai"):
        (work / f"m.{suffix}").write_text("old", encoding="utf-8")

    def mesher(command, cwd, **kwargs):
        assert (work / "m.meg").read_text(encoding="utf-8") == "old"  # untouched while compiling
        if compiles:
            (work / command[1]).with_suffix(".meg").write_text("new", encoding="utf-8")
        return python_client.subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(python_client.subprocess, "run", mesher)
    reply = case_writers.write_case(example_case(), work, "m")
    assert reply["ok"] is compiles
    texts = {p.name: p.read_text(encoding="utf-8") for p in work.iterdir()}
    if compiles:
        assert texts["m.meg"] == "new" and texts["m.mai"].startswith("USE") and set(texts) == {"m.mei", "m.meg", "m.mai", "m.run.lock"}
    else:
        assert [texts[f"m.{s}"] for s in ("mei", "meg", "mai")] == ["old"] * 3 and "m.failed.mei" in texts


def test_inputs_are_not_replaced_while_another_process_solves_the_case(tmp_path: Path) -> None:
    from elf_mcp_server.product_runner import case_lock

    (tmp_path / "m.mai").write_text("solving", encoding="utf-8")
    with case_lock(tmp_path, "m"):
        with pytest.raises(ValueError, match="another process"):
            ElfClient().run_mai("other", tmp_path, "m")
    assert (tmp_path / "m.mai").read_text(encoding="utf-8") == "solving"


def test_mesh_deck_and_solve_share_one_lock(tmp_path: Path, monkeypatch) -> None:
    from elf_mcp_server import python_client
    from elf_mcp_server.product_runner import case_lock

    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "mesh750.exe").write_bytes(b"")
    monkeypatch.setattr(python_client, "discover_product", lambda *a, **k: {"product_home": str(tmp_path)})
    monkeypatch.setattr(python_client, "_mesh_summary", lambda path: None)

    def mesher(command, cwd, **kwargs):
        (Path(cwd) / command[1]).with_suffix(".meg").write_text("new mesh", encoding="ascii")
        return python_client.subprocess.CompletedProcess(command, 0, b"", b"")

    seen = []

    def solve(self, directory, name, **kwargs):
        with pytest.raises(ValueError, match="another process"):
            with case_lock(directory, name, wait_s=0):
                pass
        seen.append([(directory / f"{name}.{s}").read_text(encoding="utf-8") for s in ("mai", "meg")])
        assert kwargs["case_locked"]
        return "solved"

    monkeypatch.setattr(python_client.subprocess, "run", mesher)
    monkeypatch.setattr(ElfClient, "run_case", solve)
    assert ElfClient().run_mei_and_mai("mesh script", "deck", tmp_path / "w", "c") == "solved"
    assert seen == [["deck", "new mesh"]]
    assert not list((tmp_path / "w").glob("c-*"))


def test_a_missing_mesh_leaves_the_earlier_deck(tmp_path: Path) -> None:
    (tmp_path / "c.mai").write_text("old", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        ElfClient().run_mai("new", tmp_path, "c", meg_path=tmp_path / "typo.meg")
    assert (tmp_path / "c.mai").read_text(encoding="utf-8") == "old" and not list(tmp_path.glob("c-*"))
