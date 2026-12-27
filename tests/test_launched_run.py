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
    (directory / "C1.mai").write_text("USE  MAGIC  3.50\nSOL MOME\n  NCPU  3\n  BLAS  8\nEND\n", encoding="ascii")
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
    assert _entry(directory, run_id) == 1
    assert "changed after" in elf_run_case(str(directory), "C1", run_id=run_id)["error"]


def test_refused_launch_leaves_nothing_behind(case, monkeypatch) -> None:
    _launcher(monkeypatch, [sys.executable, "-c", "import sys; sys.exit('at most 4 cores')"])
    reply = elf_run_case(**case)
    assert reply["status"] == "launch_failed" and "at most 4 cores" in reply["launcher_error"]
    assert not list(Path(case["case_directory"]).glob("C1.run*.json"))


def test_confirmation_core_count_and_ids_are_checked(case, monkeypatch) -> None:
    _launcher(monkeypatch, RUN_NOW)
    assert elf_run_case(**{**case, "confirm_product_execution": False})["status"] == "confirmation_required"
    with pytest.raises(ValueError, match="run_id"):
        elf_run_case(case["case_directory"], "C1", run_id="../../x")
    with pytest.raises(ValueError, match="no run"):
        elf_run_case(case["case_directory"], "C1", run_id="0" * 12)
    (Path(case["case_directory"]) / "C1.mai").write_text("USE  MAGIC  3.50\nSOL MOME\nEND\n", encoding="ascii")
    with pytest.raises(ValueError, match="NCPU >= 1"):
        elf_run_case(**case)


@pytest.mark.parametrize("text", ["labq submit", "[]", "[1]", '{"a": 1}'])
def test_bad_launcher_setting_is_an_error(text, monkeypatch) -> None:
    monkeypatch.setenv(lr.LAUNCHER_ENV, text)
    with pytest.raises(ValueError, match="JSON array"):
        lr.launcher_command()


def _entry(directory: Path, run_id: str) -> int:
    return lr.main([str(directory / "C1.run.pending.json"), run_id])


def test_a_job_never_runs_the_request_of_another_run(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    first = elf_run_case(**case)["run_id"]
    (directory / "C1.run.pending.json").unlink()  # the documented step after a cancellation
    second = elf_run_case(**case)["run_id"]
    monkeypatch.setattr(lr, "run_product_case", lambda *a, **k: pytest.fail("ran the wrong request"))
    assert _entry(directory, first) == 1
    assert elf_run_case(str(directory), "C1", run_id=second)["status"] == "pending"
    assert not list(directory.glob("C1.run-*.json"))


def test_finishing_job_keeps_the_pending_file_of_a_newer_run(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    pending = directory / "C1.run.pending.json"
    first = elf_run_case(**case)["run_id"]

    def solve(*args, **kwargs):
        pending.write_text(json.dumps({"run_id": "b" * 12}), encoding="utf-8")
        return {"status": "completed", "ok": True, "inputs": lr.check_product_case(
            str(directory), "C1", workflow="mome", product_home=case["product_home"])["inputs"]}

    monkeypatch.setattr(lr, "run_product_case", solve)
    assert _entry(directory, first) == 0
    assert json.loads(pending.read_text(encoding="utf-8"))["run_id"] == "b" * 12
    assert elf_run_case(str(directory), "C1", run_id=first)["status"] == "completed"


def test_input_replaced_just_before_the_solve_is_a_failure(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    run_id = elf_run_case(**case)["run_id"]
    monkeypatch.setattr(lr, "run_product_case", lambda *a, **k: {
        "status": "completed", "ok": True, "inputs": [{"name": "C1.mai", "bytes": 1, "modified_ns": 1, "sha256": "other"}]})
    assert _entry(directory, run_id) == 1
    assert "changed after" in elf_run_case(str(directory), "C1", run_id=run_id)["error"]


def test_poll_while_the_job_removes_its_pending_file(case, monkeypatch) -> None:
    directory = Path(case["case_directory"])
    run_id = "a" * 12
    (directory / "C1.run.pending.json").write_text(json.dumps({"run_id": run_id}), encoding="utf-8")
    original = Path.read_text

    def finishing(self, *args, **kwargs):
        if self.name == "C1.run.pending.json":
            (directory / f"C1.run-{run_id}.json").write_text('{"status": "completed"}', encoding="utf-8")
            self.unlink()
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", finishing)
    assert elf_run_case(str(directory), "C1", run_id=run_id)["status"] == "completed"


def test_leftover_pending_file_of_a_finished_run_does_not_block(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    first = elf_run_case(**case)["run_id"]
    (directory / f"C1.run-{first}.json").write_text('{"status": "completed"}', encoding="utf-8")
    assert elf_run_case(**case)["status"] == "submitted"


def test_replaced_input_above_the_digest_limit_is_refused(case, monkeypatch) -> None:
    from elf_mcp_server import product_runner

    monkeypatch.setattr(product_runner, "_MAX_HASH_BYTES", 4)
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    run_id = elf_run_case(**case)["run_id"]
    (directory / "C1.meg").write_text("BOOK MEP 3.51\nEND\n", encoding="ascii")  # same size
    assert _entry(directory, run_id) == 1
    assert "changed after" in elf_run_case(str(directory), "C1", run_id=run_id)["error"]


def test_queued_command_sees_pythonpath_but_not_the_case_folder(case, monkeypatch) -> None:
    directory = Path(case["case_directory"])
    (directory / "json.py").write_text("raise SystemExit('imported from the case folder')", encoding="ascii")
    monkeypatch.setenv("PYTHONPATH", str(Path(lr.__file__).resolve().parents[1]))
    show = "import subprocess,sys; print(subprocess.call(sys.argv[1:]), sys.argv[1:])"
    _launcher(monkeypatch, [sys.executable, "-c", show])
    sent = elf_run_case(**case)
    assert "'-I'" not in sent["launcher_output"]
    assert elf_run_case(str(directory), "C1", run_id=sent["run_id"])["status"] == "failed"


def test_launcher_error_on_stdout_and_missing_launcher_are_reported(case, monkeypatch) -> None:
    _launcher(monkeypatch, [sys.executable, "-c", "import sys; print('queue closed'); sys.exit(3)"])
    reply = elf_run_case(**case)
    assert "queue closed" in reply["launcher_error"] and reply["launcher_exit_code"] == 3
    _launcher(monkeypatch, ["no-such-launcher-program"])
    assert elf_run_case(**case)["status"] == "launch_failed"
    assert not (Path(case["case_directory"]) / "C1.run.pending.json").exists()


def test_core_count_reads_only_the_ncpu_card(tmp_path) -> None:
    (tmp_path / "c.mai").write_text("SOL MOME\n\nNCPU 8\n  ncpu  2\n  NCPU\n  9\nEND\n", encoding="ascii")
    assert lr._deck_cores(tmp_path, "c") == 2


def test_result_scan_skips_the_queue_files(tmp_path, monkeypatch) -> None:
    from elf_mcp_server.tools import elf_read_results

    for name in ("C1.run.pending.json", f"C1.run-{'a' * 12}.json", "other.json"):
        (tmp_path / name).write_text("{}", encoding="utf-8")
    monkeypatch.setenv("ELF_MCP_RUN_ROOT", str(tmp_path))
    assert elf_read_results(run_path=str(tmp_path))["files_scanned"] == ["other.json"]


def test_late_cleanup_keeps_the_request_of_a_newer_run(case, monkeypatch) -> None:
    """A finished job checks ownership, a new submission replaces the file, then the job deletes."""
    import threading

    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    pending = directory / "C1.run.pending.json"
    first = elf_run_case(**case)["run_id"]
    (directory / f"C1.run-{first}.json").write_text('{"status": "completed"}', encoding="utf-8")
    original, second, threads = Path.unlink, [], []

    def paused(self, *args, **kwargs):
        if self == pending and not threads:
            threads.append(threading.Thread(target=lambda: second.append(elf_run_case(**case)["run_id"])))
            threads[0].start()
            threads[0].join(1.5)  # with the lock, the submission waits until this deletion is over
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", paused)
    lr._release(pending, first)
    threads[0].join(20)
    assert elf_run_case(str(directory), "C1", run_id=second[0])["status"] == "pending"


def test_redelivered_command_solves_once(case, monkeypatch) -> None:
    import threading
    import time

    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    run_id = elf_run_case(**case)["run_id"]
    solved = []

    def solve(*args, **kwargs):
        solved.append(1)
        time.sleep(0.5)
        return {"status": "completed", "ok": True, "inputs": lr.check_product_case(
            str(directory), "C1", workflow="mome", product_home=case["product_home"])["inputs"]}

    monkeypatch.setattr(lr, "run_product_case", solve)
    codes = []
    jobs = [threading.Thread(target=lambda: codes.append(_entry(directory, run_id))) for _ in range(2)]
    [j.start() for j in jobs]
    [j.join(20) for j in jobs]
    assert len(solved) == 1 and sorted(codes) == [0, 1]
    assert elf_run_case(str(directory), "C1", run_id=run_id)["status"] == "completed"


def test_deck_replaced_after_the_runner_check_is_not_solved(case, monkeypatch) -> None:
    from elf_mcp_server import product_runner

    directory = Path(case["case_directory"])
    original = product_runner._find_home
    calls = []

    def replace_deck(home):
        calls.append(1)
        if len(calls) == 2:  # the look-up between the case check and the input fingerprint
            (directory / "C1.meg").write_text("BOOK MEP 3.50\n\n\nEND\n", encoding="ascii")
        return original(home)

    monkeypatch.setattr(product_runner, "_find_home", replace_deck)
    monkeypatch.setattr(product_runner, "_run_worker", lambda *a, **k: pytest.fail("solved a deck that was not checked"))
    with pytest.raises(ValueError, match="changed"):
        product_runner.run_product_case(**case)


def test_relative_product_home_and_pythonpath_still_work_in_the_job(case, monkeypatch) -> None:
    import os

    package_root = Path(lr.__file__).resolve().parents[1]
    monkeypatch.chdir(package_root.parent)
    monkeypatch.setenv("PYTHONPATH", package_root.name)
    _launcher(monkeypatch, [sys.executable, "-c",
                            "import os,subprocess,sys; print(os.environ['PYTHONPATH']); subprocess.call(sys.argv[1:])"])
    try:
        home = os.path.relpath(case["product_home"])
    except ValueError:  # another drive: no relative path exists
        monkeypatch.chdir(Path(case["product_home"]).parent)
        monkeypatch.setenv("PYTHONPATH", str(package_root))
        home = "product"
    sent = elf_run_case(**{**case, "product_home": home})
    done = elf_run_case(case["case_directory"], "C1", run_id=sent["run_id"])
    assert done["status"] == "failed" and done["stage"]["exit_code"] != 0  # reached the worker (fake DLL)


def test_relative_pythonpath_is_made_absolute(monkeypatch, tmp_path) -> None:
    import os

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(["src", "", str(tmp_path / "x")]))
    assert lr._job_environment()["PYTHONPATH"] == os.pathsep.join([str(tmp_path / "src"), str(tmp_path / "x")])


def test_redelivery_after_a_finished_run_keeps_its_result(case, monkeypatch) -> None:
    """The run finished but could not delete its pending file; the queue then delivers it again."""
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    run_id = elf_run_case(**case)["run_id"]
    (directory / f"C1.run-{run_id}.json").write_text('{"status": "completed", "ok": true}', encoding="utf-8")
    monkeypatch.setattr(lr, "run_product_case", lambda *a, **k: pytest.fail("solved twice"))
    assert _entry(directory, run_id) == 0
    assert elf_run_case(str(directory), "C1", run_id=run_id)["status"] == "completed"
    assert not (directory / "C1.run.pending.json").exists()


def test_deck_replaced_after_the_job_check_is_not_solved(case, monkeypatch) -> None:
    from elf_mcp_server import product_runner

    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    run_id = elf_run_case(**case)["run_id"]
    original = lr._require_submitted_inputs

    def then_replace(checked, request):
        original(checked, request)
        (directory / "C1.meg").write_text("BOOK MEP 3.50\n\n\nEND\n", encoding="ascii")

    monkeypatch.setattr(lr, "_require_submitted_inputs", then_replace)
    monkeypatch.setattr(product_runner, "_run_worker", lambda *a, **k: pytest.fail("solved a replaced deck"))
    assert _entry(directory, run_id) == 1
    assert "changed after" in elf_run_case(str(directory), "C1", run_id=run_id)["error"]


def test_direct_run_is_refused_while_another_process_solves_the_case(case, monkeypatch) -> None:
    from elf_mcp_server import product_runner

    monkeypatch.setattr(product_runner, "_run_worker", lambda *a, **k: pytest.fail("two solves of one case"))
    with product_runner.case_lock(Path(case["case_directory"]), "C1"):
        with pytest.raises(ValueError, match="another process"):
            product_runner.run_product_case(**case)


def test_an_error_that_is_not_contention_ends_the_wait_for_the_lock(tmp_path, monkeypatch) -> None:
    import errno
    import os

    from elf_mcp_server import product_runner

    def broken(*args):
        raise OSError(errno.ENOLCK, "no locks available")

    if os.name == "nt":
        import msvcrt
        monkeypatch.setattr(msvcrt, "locking", broken)
    else:
        import fcntl
        monkeypatch.setattr(fcntl, "flock", broken)
    with pytest.raises(OSError, match="cannot lock C1.run.lock"):
        with product_runner.case_lock(tmp_path, "C1"):
            pass


def test_a_job_that_cannot_lock_reports_a_failure(case, monkeypatch) -> None:
    _launcher(monkeypatch, QUEUE_ONLY)
    directory = Path(case["case_directory"])
    run_id = elf_run_case(**case)["run_id"]

    def no_lock(*args, **kwargs):
        raise OSError(37, "cannot lock C1.run.lock: no locks available")

    monkeypatch.setattr(lr, "case_lock", no_lock)
    with pytest.raises(OSError):
        _entry(directory, run_id)
    done = elf_run_case(str(directory), "C1", run_id=run_id)
    assert done["status"] == "failed" and "cannot lock" in done["error"]


def test_queue_files_are_not_solver_output(tmp_path) -> None:
    from elf_mcp_server.product_runner import _fresh_outputs

    for name in ("C1.run.pending.json", "C1.run.pending.lock", f"C1.run-{'a' * 12}.json", "C1.mag"):
        (tmp_path / name).write_text("x", encoding="utf-8")
    assert [row["name"] for row in _fresh_outputs(tmp_path, "C1", {}, include_paths=False)] == ["C1.mag"]
