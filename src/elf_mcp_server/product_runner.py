"""Guarded Python/ctypes bridge to a user-local ELF product installation.

The public package contains only orchestration and a small fixed API contract.
It does not contain product DLLs, vendor wrapper source, license material,
product examples, or solver results.  DLL work runs in an isolated Python
worker so a native failure cannot corrupt the long-lived MCP process.
"""
from __future__ import annotations

import contextlib
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from typing import Any, Iterator

from . import static_run
from ._product_worker import _validate_sweep


SCHEMA_VERSION = "elf.product-ctypes-run.v1"
_HOME_ENV_VARS = ("ELF_PRODUCT_HOME", "ELF600_HOME", "ELF_HOME")
_SOLVER_DLLS = {
    "MAGIC": "magh1600.dll",
    "ELFIN": "elfh1300.dll",
}
_CASE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
_INPUT_SUFFIXES = {".mai", ".meg"}
_RESULT_PREFIX = "ELF_MCP_WORKER_RESULT="
_MAX_CAPTURE_CHARS = 60_000
_MAX_HASH_BYTES = 64 * 1024 * 1024
_RUN_LOCK = threading.Lock()
_LOCK_BUSY = {errno.EACCES, errno.EAGAIN, errno.EDEADLK, getattr(errno, "EDEADLOCK", errno.EDEADLK)}


@contextlib.contextmanager
def case_lock(directory: Path, case: str, *, kind: str = "run.lock", wait_s: float | None = None) -> Iterator[None]:
    """Hold <case>.<kind> against other processes; wait_s None waits without limit.

    The system frees the lock when the process ends, however it ends. The empty file stays.
    """
    path = directory / f"{case}.{kind}"
    deadline = None if wait_s is None else time.monotonic() + wait_s
    with open(path, "a+b") as stream:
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
            except OSError as exc:
                if exc.errno not in _LOCK_BUSY:
                    raise OSError(exc.errno, f"cannot lock {path.name}: {exc.strerror}") from exc
                if deadline is not None and time.monotonic() >= deadline:
                    raise ValueError(f"another process is working on this case ({path.name} is locked)") from None
                time.sleep(0.05)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def input_state(checked: dict[str, Any]) -> dict[str, list[Any]]:
    """Digest of each input; files over the digest limit are compared by size and time instead."""
    return {row["name"]: [row["bytes"], row["sha256"] or row["modified_ns"]] for row in checked["inputs"]}


WORKFLOWS = ("mome", "mome_fiel", "torque_sweep", "static")

def _sha256(path: Path) -> str | None:
    if path.stat().st_size > _MAX_HASH_BYTES:
        return None
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def _input_fingerprint(path: Path) -> tuple[int, int, str | None]:
    """Fingerprint an input even when it is too large for the bounded digest."""
    stat = path.stat()
    return stat.st_size, stat.st_mtime_ns, _sha256(path)


def _file_record(
    path: Path,
    *,
    include_path: bool = False,
    include_digest: bool = True,
) -> dict[str, Any]:
    stat = path.stat()
    record: dict[str, Any] = {
        "name": path.name,
        "suffix": path.suffix.lower(),
        "bytes": stat.st_size,
        "modified_ns": stat.st_mtime_ns,
    }
    if include_digest:
        record["sha256"] = _sha256(path)
    if include_path:
        record["path"] = str(path)
    return record


def _normalize_solver(solver: str) -> str:
    value = str(solver).strip().upper()
    if value not in _SOLVER_DLLS:
        raise ValueError("ctypes execution supports solver MAGIC or ELFIN")
    return value


def _normalize_case_name(case_name: str) -> str:
    value = str(case_name).strip()
    if not _CASE_RE.fullmatch(value):
        raise ValueError(
            "case_name must contain 1-64 ASCII letters, digits, underscores, or hyphens "
            "and must start with a letter or digit"
        )
    return value


def _candidate_homes(product_home: str = "") -> list[tuple[Path, str]]:
    if product_home.strip():
        expanded = os.path.expandvars(os.path.expanduser(product_home.strip()))
        return [(Path(expanded), "explicit")]

    candidates: list[tuple[Path, str]] = []
    for variable in _HOME_ENV_VARS:
        value = os.environ.get(variable, "").strip()
        if value:
            candidates.append((Path(os.path.expandvars(os.path.expanduser(value))), f"env:{variable}"))
    if os.name == "nt":
        drive = os.environ.get("SystemDrive", "").strip()
        if drive:
            candidates.append((Path(drive + os.sep) / "ELF600", "windows-default"))
    return candidates


def _find_home(product_home: str = "") -> tuple[Path | None, str]:
    for candidate, source in _candidate_homes(product_home):
        try:
            resolved = candidate.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        if resolved.is_dir() and (resolved / "bin").is_dir():
            return resolved, source
    return None, "not-found"


def _allowed_dll(home: Path, name: str) -> Path | None:
    try:
        bin_dir = (home / "bin").resolve(strict=True)
        resolved = (bin_dir / name).resolve(strict=True)
    except (OSError, RuntimeError):
        return None
    if not resolved.is_file() or not resolved.is_relative_to(bin_dir):
        return None
    return resolved


def discover_product(product_home: str = "", *, include_paths: bool = False) -> dict[str, Any]:
    """Discover fixed, allow-listed DLLs without loading the product."""
    home, source = _find_home(product_home)
    if home is None:
        return {
            "schema_version": SCHEMA_VERSION,
            "status": "not_found",
            "available": False,
            "home_source": source,
            "configuration": {
                "preferred_environment_variable": _HOME_ENV_VARS[0],
                "explicit_product_home_supported": True,
            },
            "execution_mode": "isolated_python_ctypes_worker",
            "product_binaries_bundled": False,
            "supported_workflows": list(WORKFLOWS),
        }

    solvers: dict[str, dict[str, Any]] = {}
    for solver, dll_name in _SOLVER_DLLS.items():
        dll = _allowed_dll(home, dll_name)
        solvers[solver] = {
            "available": dll is not None,
            "dll": (
                _file_record(dll, include_path=include_paths, include_digest=False)
                if dll
                else {"name": dll_name}
            ),
        }
    response: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "status": "ready" if any(row["available"] for row in solvers.values()) else "incomplete",
        "available": any(row["available"] for row in solvers.values()),
        "home_source": source,
        "solvers": solvers,
        "execution_mode": "isolated_python_ctypes_worker",
        "product_binaries_bundled": False,
        "supported_workflows": list(WORKFLOWS),
        "safeguards": [
            "fixed DLL and function allow-list",
            "isolated Python worker process",
            "case-name and input-pair validation",
            "no eval, arbitrary Python, shell, or arbitrary native symbol access",
            "explicit execution confirmation",
            "bounded timeout and diagnostics",
            "raw solver files remain in the caller-selected local directory",
        ],
    }
    if include_paths:
        response["product_home"] = str(home)
    return response


def _safe_case_file(directory: Path, case_name: str, suffix: str) -> Path:
    candidate = directory / f"{case_name}{suffix}"
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError(f"required case file is missing: {candidate.name}") from exc
    if not resolved.is_file() or not resolved.is_relative_to(directory):
        raise ValueError(f"case file must be a regular file inside case_directory: {candidate.name}")
    return resolved


def check_product_case(
    case_directory: str,
    case_name: str,
    *,
    solver: str = "MAGIC",
    workflow: str = "mome_fiel",
    product_home: str = "",
    include_paths: bool = False,
    collect_input_errors: bool = False,
) -> dict[str, Any]:
    """Validate a local DLL-backed case without loading or executing the DLL."""
    solver_name = _normalize_solver(solver)
    workflow_name = str(workflow).strip().lower()
    if workflow_name not in WORKFLOWS:
        raise ValueError("workflow must be mome, mome_fiel, torque_sweep or static")
    case = _normalize_case_name(case_name)
    try:
        directory = Path(os.path.expandvars(os.path.expanduser(case_directory))).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("case_directory must be an existing directory") from exc
    if not directory.is_dir():
        raise ValueError("case_directory must be an existing directory")

    inputs = []
    blocking_reasons = []
    for suffix in (".mai", ".meg"):
        try:
            inputs.append(_safe_case_file(directory, case, suffix))
        except ValueError as exc:
            if not collect_input_errors:
                raise
            blocking_reasons.append(str(exc))
    discovery = discover_product(product_home, include_paths=include_paths)
    solver_row = discovery.get("solvers", {}).get(solver_name, {})
    if discovery["status"] == "not_found":
        blocking_reasons.append("ELF product home not found")
    elif not solver_row.get("available"):
        blocking_reasons.append(f"{solver_name} solver DLL unavailable: {_SOLVER_DLLS[solver_name]}")
    if workflow_name == "static" and solver_name != "MAGIC":
        blocking_reasons.append("workflow static runs with solver MAGIC only")
    ready = not blocking_reasons
    response: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "status": "ready" if ready else "not_ready",
        "ready": ready,
        "blocking_reasons": blocking_reasons,
        "solver": solver_name,
        "workflow": workflow_name,
        "case_name": case,
        "case_directory_name": directory.name,
        "planned_ctypes_calls": (
            ["START_PRE", "SET_MOV1", "SET_AMP1", "SOL_MOME", "GET_FORT", "SOL_END", "DE_ALLOCATE", "CLOSE_FILE"]
            if workflow_name == "torque_sweep"
            else ["START_PRE", "SET_AMP1", "SOL_MOME", "GET_FORT", "GET_FLUM", "SOL_END", "DE_ALLOCATE", "CLOSE_FILE"]
            if workflow_name == "static"
            else ["START_PRE", "SOL_MOME", "GET_FIEL", "SOL_END", "DE_ALLOCATE", "CLOSE_FILE"]
            if workflow_name == "mome_fiel"
            else ["START_PRE", "SOL_MOME", "SOL_END", "DE_ALLOCATE", "CLOSE_FILE"]
        ),
        "inputs": [_file_record(path, include_path=include_paths) for path in inputs],
        "product": discovery,
        "writes_local_outputs": True,
        "raw_outputs_returned_by_mcp": False,
    }
    if include_paths:
        response["case_directory"] = str(directory)
    return response


def _snapshot_case(directory: Path, case: str) -> dict[str, tuple[int, int]]:
    snapshot: dict[str, tuple[int, int]] = {}
    for path in directory.glob(f"{case}.*"):
        if not path.is_file():
            continue
        stat = path.stat()
        snapshot[path.name] = (stat.st_size, stat.st_mtime_ns)
    return snapshot


def _fresh_outputs(
    directory: Path,
    case: str,
    before: dict[str, tuple[int, int]],
    *,
    include_paths: bool,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(directory.glob(f"{case}.*"), key=lambda item: item.name.lower()):
        if not path.is_file() or path.suffix.lower() in _INPUT_SUFFIXES:
            continue
        if path.name[len(case):].startswith((".run.", ".run-")):  # lock and queue files, not results
            continue
        stat = path.stat()
        if before.get(path.name) != (stat.st_size, stat.st_mtime_ns):
            rows.append(_file_record(path, include_path=include_paths))
    return rows


def _parse_worker_result(stdout: str) -> dict[str, Any] | None:
    for line in reversed(stdout.splitlines()):
        if line.startswith(_RESULT_PREFIX):
            try:
                value = json.loads(line[len(_RESULT_PREFIX) :])
            except json.JSONDecodeError:
                return None
            return value if isinstance(value, dict) else None
    return None


def _run_worker(
    request: dict[str, Any],
    directory: Path,
    timeout_seconds: int,
    *,
    include_native_diagnostics: bool,
) -> dict[str, Any]:
    worker = Path(__file__).with_name("_product_worker.py")
    kwargs: dict[str, Any] = {}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    started = time.perf_counter()
    try:
        completed = subprocess.run(
            [sys.executable, str(worker)],
            cwd=str(directory),
            input=json.dumps(request).encode("utf-8"),
            stdout=subprocess.PIPE if include_native_diagnostics else subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=timeout_seconds,
            check=False,
            shell=False,
            **kwargs,
        )
    except subprocess.TimeoutExpired as exc:
        result: dict[str, Any] = {
            "exit_code": None,
            "timed_out": True,
            "elapsed_seconds": round(time.perf_counter() - started, 6),
            "stdout_bytes": len(exc.stdout or b"") if include_native_diagnostics else None,
            "stderr_bytes": len(exc.stderr or b""),
            "worker_result": None,
        }
        if include_native_diagnostics:
            result["stdout_tail"] = (exc.stdout or b"").decode("utf-8", errors="replace")[-_MAX_CAPTURE_CHARS:]
            result["stderr_tail"] = (exc.stderr or b"").decode("utf-8", errors="replace")[-_MAX_CAPTURE_CHARS:]
        return result
    stdout = (completed.stdout or b"").decode("utf-8", errors="replace")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    result = {
        "exit_code": completed.returncode,
        "timed_out": False,
        "elapsed_seconds": round(time.perf_counter() - started, 6),
        "stdout_bytes": len(completed.stdout) if completed.stdout is not None else None,
        "stderr_bytes": len(completed.stderr),
        "worker_result": _parse_worker_result(stderr),
    }
    if include_native_diagnostics:
        result["stdout_tail"] = stdout[-_MAX_CAPTURE_CHARS:]
        result["stderr_tail"] = stderr[-_MAX_CAPTURE_CHARS:]
    return result


_MAX_SWEEP_POINTS = 2000


def _sweep_request(sweep: dict[str, Any] | None) -> dict[str, Any]:
    """Turn the caller's sweep description into the explicit list the worker validates."""
    if not isinstance(sweep, dict):
        raise ValueError(
            "workflow torque_sweep needs sweep={rotor_mids, stress_mids, angles_deg | {start_deg, stop_deg, step_deg}, "
            "currents (optional)}"
        )
    request = {key: value for key, value in sweep.items() if key not in {"angles_deg", "speed_rpm"}}
    angles = sweep.get("angles_deg")
    if isinstance(angles, dict):
        try:
            start, stop, step = (float(angles[key]) for key in ("start_deg", "stop_deg", "step_deg"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("angles_deg range needs start_deg, stop_deg and step_deg") from exc
        if step == 0 or (stop - start) / step < 0:
            raise ValueError("step_deg must move from start_deg toward stop_deg")
        steps = (stop - start) / step
        reaches_stop = abs(steps - round(steps)) <= 1e-9 * max(1.0, steps)  # rounding only
        count = (round(steps) if reaches_stop else math.floor(steps)) + 1
        if count > _MAX_SWEEP_POINTS:
            raise ValueError(f"the sweep has {count} points; the limit is {_MAX_SWEEP_POINTS}")
        angles = [start + index * step for index in range(count)]
        if reaches_stop:
            angles[-1] = stop
    request["angles_deg"] = angles
    flux = request.get("flux_linkage")
    if isinstance(flux, list):
        keys = [(e.get("mid"), e.get("source_mid", 0)) for e in flux if isinstance(e, dict)]
        if any(key in keys[:index] for index, key in enumerate(keys)):
            raise ValueError("flux_linkage names the same mid and source_mid twice; run a second sweep to compare nb3")
    if sweep.get("speed_rpm") is not None and isinstance(angles, list):
        if len(angles) < 2:
            raise ValueError("speed_rpm needs at least two swept angles")
        try:
            steps = [b - a for a, b in zip(angles, angles[1:])]
            ordered = all(d > 0 for d in steps) or all(d < 0 for d in steps)
        except TypeError as exc:
            raise ValueError("angles_deg must hold numbers") from exc
        if not ordered:
            raise ValueError("speed_rpm needs angles that only increase or decrease")
    _validate_sweep(request)  # the worker checks again; here the caller learns it before anything is queued
    return request


def _flux_columns(result: dict[str, Any], speed_rpm: float | None) -> dict[str, list[float]]:
    """Flux linkage per coil, and the induced voltage e = -dPsi/dt when a speed is given.

    dPsi/dtheta uses three-point differences weighted by the angle steps (central differences on
    even steps, one-sided at the ends); _sweep_request made sure the angles are ordered; dtheta/dt = speed_rpm * 2 pi / 60 rad/s.
    """
    block = result.get("flux_linkage")
    if not block:
        return {}
    columns: dict[str, list[float]] = {}
    angles = result["angles_deg"]
    steps = [math.radians(b - a) for a, b in zip(angles, angles[1:])]
    omega = None if speed_rpm is None else speed_rpm * 2.0 * math.pi / 60.0
    for index, entry in enumerate(block["entries"]):
        label = f"mid{entry['mid']}" + (f"_from{entry['source_mid']}" if entry["source_mid"] else "")
        psi = [row[index] for row in block["values"]]
        columns[f"psi_{label}"] = psi
        if omega is not None and len(psi) >= 2:
            emf = []
            slopes = [(psi[k + 1] - psi[k]) / steps[k] for k in range(len(steps))]
            for k in range(len(psi)):
                if k in (0, len(psi) - 1):
                    slope = slopes[0] if k == 0 else slopes[-1]
                else:
                    before, after = steps[k - 1], steps[k]
                    slope = (after * slopes[k - 1] + before * slopes[k]) / (before + after)
                emf.append(-omega * slope)
            columns[f"emf_{label}"] = emf
    return columns


def _write_sweep_csv(path: Path, result: dict[str, Any], extra: dict[str, list[float]]) -> None:
    component = result["torque_component"]
    lines = [",".join([f"angle_deg,T{component},Fx,Fy,Fz", *extra])]
    for k, (angle, torque, force) in enumerate(zip(result["angles_deg"], result["torque"], result["force"])):
        cells = [f"{angle:.6f}", f"{torque:.9e}", *(f"{f:.9e}" for f in force), *(f"{v[k]:.9e}" for v in extra.values())]
        lines.append(",".join(cells))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _sweep_summary(result: dict[str, Any]) -> dict[str, Any]:
    torque = result["torque"]
    angles = result["angles_deg"]
    peak, valley = max(range(len(torque)), key=torque.__getitem__), min(range(len(torque)), key=torque.__getitem__)
    return {
        "points": len(torque),
        "torque_component": result["torque_component"],
        "mean": sum(torque) / len(torque),
        "max": {"value": torque[peak], "angle_deg": angles[peak]},
        "min": {"value": torque[valley], "angle_deg": angles[valley]},
        "unit": "model units of the case (not converted)",
    }


def check_request(
    case_directory: str, case_name: str, *, solver: str, workflow: str,
    sweep: dict[str, Any] | None = None, evaluate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Check a sweep or evaluate request against the .mai and .meg without running anything."""
    directory = Path(os.path.expandvars(os.path.expanduser(case_directory))).resolve(strict=True)
    case = _normalize_case_name(case_name)
    try:
        mai, meg = (_safe_case_file(directory, case, suffix) for suffix in (".mai", ".meg"))
        static = workflow == "static"
        request = static_run.request_static(evaluate, solver) if static else _sweep_request(sweep)
        static_run.check_materials(mai, meg, request)
    except ValueError as exc:
        return {"status": "error", "error": str(exc)}
    return {
        "status": "ok",
        **({"planned_ctypes_calls": static_run.planned_calls(request)} if static else {}),
        **({"notes": request["notes"]} if request.get("notes") else {}),
        **({"surface_check": static_run.check_surface(meg, request["stress_mids"])} if request["stress_mids"] else {}),
    }


def run_product_case(
    case_directory: str,
    case_name: str,
    *,
    solver: str = "MAGIC",
    workflow: str = "mome_fiel",
    record_width: int = 8,
    timeout_seconds: int = 900,
    confirm_product_execution: bool = False,
    include_native_diagnostics: bool = False,
    product_home: str = "",
    include_paths: bool = False,
    sweep: dict[str, Any] | None = None,
    expected_inputs: dict[str, list[Any]] | None = None,
    case_locked: bool = False,
    evaluate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the fixed DLL workflow through an isolated Python ctypes worker.

    ``workflow="torque_sweep"`` solves the case once per angle: it moves ``sweep["rotor_mids"]``
    with SET_MOV1 (the case must define ORI1 for them), sets coil currents with SET_AMP1 and sums
    GET_FORT over ``sweep["stress_mids"]``. See the ``sweep`` keys in ``_sweep_request``.

    ``workflow="static"`` returns what ``evaluate`` asks for at one position: force and torque on
    ``stress_mids``, ``flux_linkage`` and the ``inductance`` matrix (see ``static_run``).

    One process solves a case at a time (``<case>.run.lock``); ``case_locked`` says the caller holds
    that lock. ``expected_inputs`` (from ``input_state``) refuses a deck replaced since it was checked.
    """
    for value, name, low, high in (
        (record_width, "record_width", 1, 32),
        (timeout_seconds, "timeout_seconds", 1, 86_400),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < low or value > high:
            raise ValueError(f"{name} must be an integer between {low} and {high}")

    sweep_request = _sweep_request(sweep) if str(workflow).strip().lower() == "torque_sweep" else None
    static_request = static_run.request_static(evaluate, solver) if str(workflow).strip().lower() == "static" else None
    speed_rpm = None
    if sweep_request is not None and isinstance(sweep, dict) and sweep.get("speed_rpm") is not None:
        speed = sweep["speed_rpm"]
        if isinstance(speed, bool) or not isinstance(speed, (int, float)) or not math.isfinite(speed) or not 0 < abs(speed) <= 1e6:
            raise ValueError("speed_rpm must be a non-zero finite number with |value| <= 1e6")
        if not sweep_request.get("flux_linkage"):
            raise ValueError("speed_rpm gives the induced voltage of flux_linkage coils; add flux_linkage")
        speed_rpm = float(speed)
    check = check_product_case(
        case_directory,
        case_name,
        solver=solver,
        workflow=workflow,
        product_home=product_home,
        include_paths=include_paths,
        collect_input_errors=True,
    )
    if sweep_request and sweep_request.get("flux_linkage") and "GET_FORT" in check["planned_ctypes_calls"]:
        calls = check["planned_ctypes_calls"]
        calls.insert(calls.index("GET_FORT") + 1, "GET_FLUM")
    if static_request:
        check["planned_ctypes_calls"] = static_run.planned_calls(static_request)
    if not confirm_product_execution:
        return {
            **check,
            "status": "confirmation_required",
            "ok": False,
            "required_confirmation": "confirm_product_execution=true",
        }
    if not check["ready"]:
        return {**check, "status": "not_ready", "ok": False}

    case = check["case_name"]
    directory = Path(os.path.expandvars(os.path.expanduser(case_directory))).resolve(strict=True)
    home, _ = _find_home(product_home)
    if home is None:
        return {**check, "status": "not_ready", "ok": False, "ready": False,
                "blocking_reasons": ["ELF product home not found"]}
    dll = _allowed_dll(home, _SOLVER_DLLS[check["solver"]])
    if dll is None:
        return {**check, "status": "not_ready", "ok": False, "ready": False,
                "blocking_reasons": [f"Solver DLL unavailable: {_SOLVER_DLLS[check['solver']]}"]}

    with _RUN_LOCK, contextlib.nullcontext() if case_locked else case_lock(directory, case, wait_s=1.0):
        input_before = {
            suffix: _input_fingerprint(_safe_case_file(directory, case, suffix))
            for suffix in (".mai", ".meg")
        }
        checked = {row["suffix"]: (row["bytes"], row["modified_ns"], row["sha256"]) for row in check["inputs"]}
        if checked != input_before:
            raise ValueError("the .mai or .meg changed while the case was being checked; run it again")
        if expected_inputs is not None and input_state(check) != expected_inputs:
            raise ValueError("the .mai or .meg changed after the run was submitted; submit it again")
        meg = directory / f"{case}.meg"
        details = static_request or sweep_request
        if details:
            static_run.check_materials(directory / f"{case}.mai", meg, details)
        stress_mids = (details or {}).get("stress_mids")
        surface = static_run.check_surface(meg, stress_mids) if stress_mids else None
        before = _snapshot_case(directory, case)
        request = {
            "schema_version": SCHEMA_VERSION,
            "dll_path": str(dll),
            "case_name": case,
            "workflow": check["workflow"],
            "record_width": record_width,
        }
        if sweep_request is not None:
            request["sweep"] = sweep_request
        if static_request is not None:
            request["evaluate"] = {key: value for key, value in static_request.items() if key != "notes"}
        stage = _run_worker(
            request,
            directory,
            timeout_seconds,
            include_native_diagnostics=include_native_diagnostics,
        )

        sweep_result = static_result = None
        if isinstance(stage.get("worker_result"), dict):
            sweep_result = stage["worker_result"].get("sweep")
            static_result = stage["worker_result"].get("static")
        if not include_native_diagnostics and isinstance(stage.get("worker_result"), dict):
            worker_public = stage["worker_result"]
            stage["worker_result"] = {
                key: worker_public[key]
                for key in ("ok", "calls", "error_type")
                if key in worker_public
            }

        input_after = {
            suffix: _input_fingerprint(_safe_case_file(directory, case, suffix))
            for suffix in (".mai", ".meg")
        }
        inputs_unchanged = input_before == input_after
        flux_columns: dict[str, list[float]] = {}
        if sweep_result and not stage["timed_out"]:
            flux_columns = _flux_columns(sweep_result, speed_rpm)
            _write_sweep_csv(directory / f"{case}.torque.csv", sweep_result, flux_columns)
        fresh = _fresh_outputs(directory, case, before, include_paths=include_paths)
        worker_result = stage.get("worker_result") or {}
        ok = bool(
            not stage["timed_out"]
            and stage["exit_code"] == 0
            and worker_result.get("ok") is True
            and inputs_unchanged
            and fresh
        )
        sweep_report = (
            {
                "summary": _sweep_summary(sweep_result),
                "angles_deg": sweep_result["angles_deg"],
                "torque": sweep_result["torque"],
                **({"flux_linkage": {k: v for k, v in flux_columns.items() if k.startswith("psi_")},
                    "induced_voltage": {k: v for k, v in flux_columns.items() if k.startswith("emf_")} or None,
                    "flux_unit": "Wb x turns in the units of the case (FLUM sums the coil's elements)",
                    "induced_voltage_note": (
                        f"e = -dPsi/dt at {speed_rpm:g} rpm, three-point differences weighted by the angle steps, "
                        "one-sided at the first and last angles"
                        if speed_rpm is not None else "give sweep.speed_rpm to get e = -dPsi/dt"
                    )} if flux_columns else {}),
                "surface_check": surface,
                "table_file": f"{case}.torque.csv",
            }
            if ok and sweep_result
            else None
        )
        return {
            **check,
            "status": "completed" if ok else "failed",
            "ok": ok,
            "execution_mode": "isolated_python_ctypes_worker",
            **({"torque_sweep": sweep_report} if sweep_report else {}),
            **({"static": static_run.report_static(static_request, static_result, surface)}
               if ok and static_request and static_result else {}),
            "stage": stage,
            "inputs_unchanged": inputs_unchanged,
            "fresh_outputs": fresh,
            "raw_outputs_returned_by_mcp": False,
            "next_call": (
                ("elf_read_results(run_path=<same local directory>)"
                 + ("" if os.environ.get("ELF_MCP_RUN_ROOT", "").strip()
                    else "; set ELF_MCP_RUN_ROOT to a folder above it before the server starts, or read the files yourself"))
                if ok
                else "inspect the bounded worker diagnostics and correct the local case"
            ),
        }
