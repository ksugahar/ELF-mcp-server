"""Hand a confirmed run to an external launcher (a job queue) and read its result later.

ELF_MCP_LAUNCHER is a JSON array: the command that queues another command. The run command is
appended to it, and the launcher must start that command in the folder it was called from.
"{cores}" in an element becomes the largest NCPU value of the deck, "{case_name}" the case.
Without the variable, nothing here is used.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Iterator

from .product_runner import _find_home, _normalize_case_name, check_product_case, run_product_case

LAUNCHER_ENV = "ELF_MCP_LAUNCHER"
_LAUNCH_TIMEOUT_S = 60
_RUN_ID = re.compile(r"[0-9a-f]{12}")
_CORES_CARD = re.compile(r"^[ \t]+NCPU[ \t]+(\d+)", re.MULTILINE | re.IGNORECASE)


def launcher_command() -> list[str] | None:
    """The configured launcher, or None when runs start directly."""
    text = os.environ.get(LAUNCHER_ENV, "").strip()
    if not text:
        return None
    try:
        command = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{LAUNCHER_ENV} must be a JSON array of strings") from exc
    if not isinstance(command, list) or not command or not all(isinstance(a, str) and a for a in command):
        raise ValueError(f"{LAUNCHER_ENV} must be a non-empty JSON array of strings")
    return command


def _pending_file(directory: Path, case: str) -> Path:
    return directory / f"{case}.run.pending.json"


def _result_file(directory: Path, case: str, run_id: str) -> Path:
    return directory / f"{case}.run-{run_id}.json"


_SOLVE, _PENDING = "run.lock", "run.pending.lock"  # one solve at a time; changes of the pending file


@contextlib.contextmanager
def _locked(directory: Path, case: str, kind: str) -> Iterator[None]:
    """Hold <case>.<kind>. The system frees it when the process ends, however it ends."""
    with open(directory / f"{case}.{kind}", "a+b") as stream:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)  # flock, not lockf: also between threads
                break
            except OSError:
                time.sleep(0.05)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def _pending_run_id(pending: Path) -> str:
    """The run that owns the pending file; empty when it is gone or still being written."""
    try:
        return str(json.loads(pending.read_text(encoding="utf-8")).get("run_id", ""))
    except (FileNotFoundError, PermissionError, json.JSONDecodeError):
        return ""


def _release(pending: Path, run_id: str) -> None:
    """Remove the pending file if it still belongs to run_id."""
    with _locked(pending.parent, pending.name.removesuffix(".run.pending.json"), _PENDING):
        _remove_if_owned(pending, run_id)


def _remove_if_owned(pending: Path, run_id: str) -> None:
    for _ in range(50):
        try:
            if json.loads(pending.read_text(encoding="utf-8")).get("run_id") == run_id:
                pending.unlink()
            return
        except PermissionError:  # Windows: a poll has the file open at this moment
            time.sleep(0.1)
        except (FileNotFoundError, json.JSONDecodeError):  # gone, or a newer run is writing its own
            return


def _deck_cores(directory: Path, case: str) -> int:
    text = (directory / f"{case}.mai").read_bytes().decode("cp932", errors="replace")
    values = [int(v) for v in _CORES_CARD.findall(text)]
    if not values or min(values) < 1:
        raise ValueError("the launcher reserves cores: give NCPU >= 1 in the SOL block of the .mai")
    return max(values)


def _job_environment() -> dict[str, str]:
    """The environment for the launcher; the job starts in the case folder, so import paths become absolute."""
    env = dict(os.environ)
    if env.get("PYTHONPATH"):
        env["PYTHONPATH"] = os.pathsep.join(os.path.abspath(p) for p in env["PYTHONPATH"].split(os.pathsep) if p)
    return env


def _directory(case_directory: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(case_directory))).resolve(strict=True)


def submit_run(launcher: list[str], case_directory: str, case_name: str, options: dict[str, Any]) -> dict[str, Any]:
    """Queue the run and return at once with its run_id."""
    checked = run_product_case(case_directory, case_name, **{**options, "confirm_product_execution": False})
    if not options.get("confirm_product_execution"):
        return checked
    if not checked["ready"]:
        return {**checked, "status": "not_ready", "ok": False}
    checked.pop("required_confirmation", None)
    case, directory = checked["case_name"], _directory(case_directory)
    cores = str(_deck_cores(directory, case)) if any("{cores}" in a for a in launcher) else ""
    prefix = [a.replace("{cores}", cores).replace("{case_name}", case) for a in launcher]
    run_id = secrets.token_hex(6)
    pending = _pending_file(directory, case)
    # the job runs in another folder and perhaps another environment: name the checked installation
    home, _ = _find_home(options["product_home"])
    request = {"run_id": run_id, "case_name": case,
               "options": {**options, "product_home": str(Path(home).resolve()) if home else ""},
               "input_state": _input_state(checked)}
    try:
        with _locked(directory, case, _PENDING):
            owner = _pending_run_id(pending)
            if _RUN_ID.fullmatch(owner) and _result_file(directory, case, owner).is_file():
                _remove_if_owned(pending, owner)  # that run finished but could not remove its file
            with open(pending, "x", encoding="utf-8") as stream:
                json.dump(request, stream)
    except FileExistsError:
        raise ValueError(
            f"a run of this case is already queued or running ({pending.name}). Read it with its run_id; "
            "if that job was cancelled, delete the file and submit again"
        ) from None
    reply = {**checked, "ok": True, "run_id": run_id, "execution_mode": "external_launcher"}
    kwargs = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {}
    try:
        done = subprocess.run(
            # -P, not -I: keep the case folder off sys.path, but keep PYTHONPATH and user installs
            [*prefix, sys.executable, "-P", "-m", "elf_mcp_server.launched_run", pending.name, run_id],
            cwd=str(directory), env=_job_environment(), stdin=subprocess.DEVNULL, capture_output=True, timeout=_LAUNCH_TIMEOUT_S,
            check=False, **kwargs)
    except OSError as exc:
        _release(pending, run_id)
        return {**reply, "ok": False, "status": "launch_failed", "launcher_error": f"{type(exc).__name__}: {exc.strerror}"}
    except subprocess.TimeoutExpired:
        return {**reply, "ok": False, "status": "launch_unknown",
                "launcher_error": f"no answer in {_LAUNCH_TIMEOUT_S} s; the job may still start"}
    if done.returncode != 0:
        _release(pending, run_id)
        return {**reply, "ok": False, "status": "launch_failed",
                "launcher_exit_code": done.returncode,
                "launcher_error": (done.stderr.strip() or done.stdout).decode("utf-8", errors="replace")[-2000:]}
    return {**reply, "status": "submitted",
            "launcher_output": done.stdout.decode("utf-8", errors="replace")[-2000:],
            "next_call": f'elf_run_case(case_directory=<same>, case_name="{case}", run_id="{run_id}")'}


def read_run(case_directory: str, case_name: str, run_id: str) -> dict[str, Any]:
    """The reply of a submitted run, or status pending."""
    case, directory = _normalize_case_name(case_name), _directory(case_directory)
    if not _RUN_ID.fullmatch(run_id):
        raise ValueError("run_id must be the 12-digit id returned by elf_run_case")
    pending = _pending_file(directory, case)
    # look at the pending file first: the job writes its result before it removes that file
    waiting = _pending_run_id(pending) == run_id
    result = _result_file(directory, case, run_id)
    if result.is_file():
        return json.loads(result.read_text(encoding="utf-8"))
    if waiting:
        return {"status": "pending", "ok": None, "run_id": run_id, "case_name": case,
                "note": "queued or running; ask the job queue which, and call again later. "
                        f"If the job was cancelled or killed, delete {pending.name}"}
    raise ValueError(f"no run {run_id} of case {case} in this directory")


def _input_state(checked: dict[str, Any]) -> dict[str, list[Any]]:
    """Digest of each input; files over the digest limit are compared by size and time instead."""
    return {row["name"]: [row["bytes"], row["sha256"] or row["modified_ns"]] for row in checked["inputs"]}


def _require_submitted_inputs(checked: dict[str, Any], request: dict[str, Any]) -> None:
    if _input_state(checked) != request["input_state"]:
        raise ValueError("the .mai or .meg changed after the run was submitted; submit it again")


def main(argv: list[str]) -> int:
    """Entry point of the queued command: solve the case and write its result file."""
    pending, run_id = Path(argv[0]).resolve(), argv[1]
    if not _RUN_ID.fullmatch(run_id):
        raise ValueError("invalid run_id")
    name = pending.name.removesuffix(".run.pending.json")
    with _locked(pending.parent, _normalize_case_name(name), _SOLVE):  # a job delivered twice waits, then finds its file gone
        return _solve_request(pending, run_id)


def _solve_request(pending: Path, run_id: str) -> int:
    request = json.loads(pending.read_text(encoding="utf-8")) if pending.is_file() else {}
    if request.get("run_id") != run_id:
        print(f"run {run_id} was withdrawn; nothing was solved", file=sys.stderr)
        return 1
    directory, case = pending.parent, _normalize_case_name(request["case_name"])
    options = request["options"]
    try:
        now = check_product_case(str(directory), case, solver=options["solver"], workflow=options["workflow"],
                                 product_home=options["product_home"], collect_input_errors=True)
        _require_submitted_inputs(now, request)
        result = run_product_case(str(directory), case, **options)
        _require_submitted_inputs(result, request)  # replaced between the check and the solve
    except Exception as exc:  # the caller only sees the result file, so every failure must reach it
        result = {"status": "failed", "ok": False, "case_name": case, "error": f"{type(exc).__name__}: {exc}"}
    target = _result_file(directory, case, run_id)
    part = target.with_suffix(".part")
    part.write_text(json.dumps({**result, "run_id": run_id}), encoding="utf-8")
    os.replace(part, target)
    _release(pending, run_id)
    print(result["status"])
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
