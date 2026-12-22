"""elf_run_case through an external launcher: submit, pending, result, failures."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from elf_mcp_server import launched_run as lr
from elf_mcp_server.tools import elf_run_case

RUN_NOW = [sys.executable, "-c", "import subprocess,sys; subprocess.call(sys.argv[2:]); print('cores', sys.argv[1])", "{cores}"]
QUEUE_ONLY = [sys.executable, "-c", "print('job 7')"]


@pytest.fixture
def case(tmp_path: Path) -> dict:
    home = tmp_path / "product" / "bin"
    home.mkdir(parents=True)
    (home / "magh1600.dll").write_bytes(b"MZ-fake")
    directory = tmp_path / "case dir"
    directory.mkdir()
    (directory / "C1.mai").write_text("USE  MAGIC  3.50\nSOL MOME\n  NCPU  2\n  BLAS  3\nEND\n", encoding="ascii")
    (directory / "C1.meg").write_text("BOOK MEP 3.50\nEND\n", encoding="ascii")
    return {"case_directory": str(directory), "case_name": "C1", "workflow": "mome",
            "product_home": str(home.parent), "confirm_product_execution": True}


def _launcher(monkeypatch, command) -> None:
    monkeypatch.setenv(lr.LAUNCHER_ENV, json.dumps(command))


def test_run_goes_through_the_launcher_and_is_read_by_run_id(case, monkeypatch) -> None:
    _launcher(monkeypatch, RUN_NOW)
    sent = elf_run_case(**case)
    assert (sent["status"], sent["ok"]) == ("submitted", True)
    assert "cores 3" in sent["launcher_output"]
    done = elf_run_case(case["case_directory"], "C1", run_id=sent["run_id"])
    # the fake DLL cannot be loaded, so the real worker must report a failed run
    assert done["status"] == "failed" and done["stage"]["exit_code"] != 0 and done["run_id"] == sent["run_id"]
    assert not (Path(case["case_directory"]) / "C1.run.pending.json").exists()


def test_queued_run_is_pending_and_blocks_a_second_one(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    run_id = elf_run_case(**case)["run_id"]
    assert elf_run_case(case["case_directory"], "C1", run_id=run_id)["status"] == "pending"
    with pytest.raises(ValueError, match="already queued"):
        elf_run_case(**case)


def test_changed_input_is_refused_by_the_job(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    run_id = elf_run_case(**case)["run_id"]
    directory = Path(case["case_directory"])
    (directory / "C1.meg").write_text("BOOK MEP 3.50\n\nEND\n", encoding="ascii")
    assert lr.main([str(directory / "C1.run.pending.json")]) == 1
    assert "changed after" in elf_run_case(str(directory), "C1", run_id=run_id)["error"]


def test_refused_launch_leaves_nothing_behind(case, monkeypatch) -> None:
    _launcher(monkeypatch, [sys.executable, "-c", "import sys; sys.exit('at most 4 cores')"])
    reply = elf_run_case(**case)
    assert reply["status"] == "launch_failed" and "at most 4 cores" in reply["launcher_error"]
    assert not list(Path(case["case_directory"]).glob("C1.run*"))


def test_confirmation_core_count_and_ids_are_checked(case, monkeypatch) -> None:
    _launcher(monkeypatch, RUN_NOW)
    assert elf_run_case(**{**case, "confirm_product_execution": False})["status"] == "confirmation_required"
    with pytest.raises(ValueError, match="run_id"):
        elf_run_case(case["case_directory"], "C1", run_id="../../x")
    with pytest.raises(ValueError, match="no run"):
        elf_run_case(case["case_directory"], "C1", run_id="0" * 12)
    (Path(case["case_directory"]) / "C1.mai").write_text("USE  MAGIC  3.50\nSOL MOME\nEND\n", encoding="ascii")
    with pytest.raises(ValueError, match="NCPU and BLAS"):
        elf_run_case(**case)


@pytest.mark.parametrize("text", ["labq submit", "[]", "[1]", '{"a": 1}'])
def test_bad_launcher_setting_is_an_error(text, monkeypatch) -> None:
    monkeypatch.setenv(lr.LAUNCHER_ENV, text)
    with pytest.raises(ValueError, match="JSON array"):
        lr.launcher_command()
