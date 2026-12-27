"""Isolated implementation detail for the fixed ELF ctypes workflow."""
from __future__ import annotations

import ctypes
import json
import math
import os
from pathlib import Path
import sys
import traceback
from typing import Any


_RESULT_PREFIX = "ELF_MCP_WORKER_RESULT="
_CASE_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")
_CASE_FIRST_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")
_ALLOWED_DLLS = {"magh1600.dll", "elfh1300.dll"}
_SET_WIDTH_FUNCTIONS = ("SET_NMAD", "SET_NMAF", "SET_NMAG", "SET_NMAH", "SET_NMAO")
_NO_ARG_FUNCTIONS = ("SOL_MOME", "GET_FIEL", "SOL_END", "DE_ALLOCATE", "CLOSE_FILE")
_WORKFLOWS = {"mome", "mome_fiel", "torque_sweep"}
_MAX_SWEEP_POINTS = 2000
_TORQUE_INDEX = {"x": 3, "y": 4, "z": 5}


def _emit(payload: dict[str, Any]) -> None:
    print(
        _RESULT_PREFIX + json.dumps(payload, ensure_ascii=True, separators=(",", ":")),
        file=sys.stderr,
        flush=True,
    )


def _int_list(value: Any, name: str, limit: int) -> list[int]:
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError(f"{name} must be a list of 1 to {limit} material ids")
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int) or not 1 <= item <= 9999:
            raise ValueError(f"{name} entries must be integers from 1 to 9999")
    if len(set(value)) != len(value):
        raise ValueError(f"{name} names a material id twice; it would be counted twice")
    return list(value)


def _number(value: Any, name: str, bound: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > bound:
        raise ValueError(f"{name} must be a finite number with |value| <= {bound:g}")
    return float(value)


def _validate_sweep(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("torque_sweep requires a sweep object")
    angles_raw = raw.get("angles_deg")
    if not isinstance(angles_raw, list) or not 1 <= len(angles_raw) <= _MAX_SWEEP_POINTS:
        raise ValueError(f"angles_deg must hold 1 to {_MAX_SWEEP_POINTS} angles")
    component = str(raw.get("torque_component", "z")).lower()
    if component not in _TORQUE_INDEX:
        raise ValueError("torque_component must be x, y or z")
    currents = []
    raw_currents = raw.get("currents") or []
    if not isinstance(raw_currents, list) or len(raw_currents) > 16:
        raise ValueError("currents must be a list of at most 16 entries")
    for entry in raw_currents:
        if not isinstance(entry, dict):
            raise ValueError("each current must be an object")
        pairs = entry.get("pole_pairs", 0)
        if isinstance(pairs, bool) or not isinstance(pairs, int) or not 0 <= pairs <= 64:
            raise ValueError("pole_pairs must be an integer from 0 to 64")
        mid = _int_list([entry.get("mid")], "currents.mid", 1)[0]
        currents.append(
            {
                "mid": mid,
                "amp": _number(entry.get("amp", 0.0), "amp", 1e6),
                "pole_pairs": pairs,
                "phase_deg": _number(entry.get("phase_deg", 0.0), "phase_deg", 3600.0),
                "offset_deg": _number(entry.get("offset_deg", 0.0), "offset_deg", 3600.0),
            }
        )
    if len({entry["mid"] for entry in currents}) != len(currents):
        raise ValueError("currents names a material id twice; only the last current would apply")
    flux = []
    raw_flux = raw.get("flux_linkage") or []
    if not isinstance(raw_flux, list) or len(raw_flux) > 16:
        raise ValueError("flux_linkage must be a list of at most 16 entries")
    for entry in raw_flux:
        if not isinstance(entry, dict):
            raise ValueError("each flux_linkage entry must be an object")
        nb3 = entry.get("nb3", 4)
        source = entry.get("source_mid", 0)
        if isinstance(nb3, bool) or not isinstance(nb3, int) or not 1 <= nb3 <= 32:
            raise ValueError("nb3 must be an integer from 1 to 32")
        if isinstance(source, bool) or not isinstance(source, int) or not 0 <= source <= 9999:
            raise ValueError("source_mid must be 0 (all sources) or a material id")
        flux.append({"mid": _int_list([entry.get("mid")], "flux_linkage.mid", 1)[0], "nb3": nb3, "source_mid": source})
    return {
        "flux_linkage": flux,
        "rotor_mids": _int_list(raw.get("rotor_mids"), "rotor_mids", 8),
        "stress_mids": _int_list(raw.get("stress_mids"), "stress_mids", 16),
        "angles_deg": [_number(a, "angle", 3600.0) for a in angles_raw],
        "torque_component": component,
        "currents": currents,
    }


def _validate_request(payload: dict[str, Any]) -> tuple[Path, str, str, int]:
    dll = Path(str(payload.get("dll_path", ""))).resolve(strict=True)
    if dll.name.lower() not in _ALLOWED_DLLS or not dll.is_file():
        raise ValueError("DLL is not in the fixed product allow-list")
    case = str(payload.get("case_name", ""))
    if not case or len(case) > 64 or case[0] not in _CASE_FIRST_CHARS or any(ch not in _CASE_CHARS for ch in case):
        raise ValueError("invalid case_name")
    workflow = str(payload.get("workflow", "")).lower()
    if workflow not in _WORKFLOWS:
        raise ValueError("invalid workflow")
    width = payload.get("record_width")
    if isinstance(width, bool) or not isinstance(width, int) or width < 1 or width > 32:
        raise ValueError("invalid record_width")
    return dll, case, workflow, width


def _configure(dll: ctypes.CDLL) -> None:
    dll.START_PRE.restype = None
    dll.START_PRE.argtypes = [ctypes.c_char_p]
    for name in _SET_WIDTH_FUNCTIONS:
        function = getattr(dll, name)
        function.restype = None
        function.argtypes = [ctypes.POINTER(ctypes.c_int)]
    for name in _NO_ARG_FUNCTIONS:
        function = getattr(dll, name)
        function.restype = None
        function.argtypes = []


def _configure_sweep(dll: ctypes.CDLL, *, flux: bool) -> None:
    int_p, dbl_p = ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_double)
    for name, types in (
        ("SET_MOV1", [int_p, dbl_p, dbl_p, dbl_p, dbl_p]),
        ("SET_AMP1", [int_p, dbl_p]),
        ("GET_FORT", [int_p] + [dbl_p] * 6),
        *([("GET_FLUM", [int_p, int_p, int_p, dbl_p])] if flux else []),
    ):
        function = getattr(dll, name)
        function.restype = None
        function.argtypes = types


def _run_sweep(dll: ctypes.CDLL, sweep: dict[str, Any], calls: list[str]) -> dict[str, Any]:
    """Rotate, excite, solve and read the force on the stress surface for each angle."""
    _configure_sweep(dll, flux=bool(sweep["flux_linkage"]))
    index = _TORQUE_INDEX[sweep["torque_component"]]
    zero = ctypes.c_double(0.0)
    angles, torque, force = [], [], []
    flux: list[list[float]] = []
    for angle in sweep["angles_deg"]:
        for mid in sweep["rotor_mids"]:
            dll.SET_MOV1(ctypes.byref(ctypes.c_int(mid)), ctypes.byref(zero), ctypes.byref(zero),
                         ctypes.byref(zero), ctypes.byref(ctypes.c_double(angle)))
        for entry in sweep["currents"]:
            electrical = math.radians(entry["pole_pairs"] * angle - entry["phase_deg"] - entry["offset_deg"])
            value = entry["amp"] * math.cos(electrical)
            dll.SET_AMP1(ctypes.byref(ctypes.c_int(entry["mid"])), ctypes.byref(ctypes.c_double(value)))
        dll.SOL_MOME()
        total = [0.0] * 6
        for mid in sweep["stress_mids"]:
            out = [ctypes.c_double(0.0) for _ in range(6)]
            dll.GET_FORT(ctypes.byref(ctypes.c_int(mid)), *[ctypes.byref(v) for v in out])
            total = [a + v.value for a, v in zip(total, out)]
        row = []
        for entry in sweep["flux_linkage"]:
            value = ctypes.c_double(0.0)
            dll.GET_FLUM(ctypes.byref(ctypes.c_int(entry["mid"])), ctypes.byref(ctypes.c_int(entry["nb3"])),
                         ctypes.byref(ctypes.c_int(entry["source_mid"])), ctypes.byref(value))
            row.append(value.value)
        angles.append(angle)
        torque.append(total[index])
        force.append(total[:3])
        flux.append(row)
    calls.extend(["SET_MOV1", "SET_AMP1", "SOL_MOME", "GET_FORT"] + (["GET_FLUM"] if sweep["flux_linkage"] else []))
    result = {"angles_deg": angles, "torque": torque, "force": force, "torque_component": sweep["torque_component"]}
    if sweep["flux_linkage"]:
        result["flux_linkage"] = {"entries": sweep["flux_linkage"], "values": flux}
    return result


def _best_effort_cleanup(dll: ctypes.CDLL, calls: list[str]) -> None:
    for name in ("SOL_END", "DE_ALLOCATE", "CLOSE_FILE"):
        if name in calls:
            continue
        try:
            getattr(dll, name)()
            calls.append(name)
        except Exception:
            pass


def main() -> int:
    calls: list[str] = []
    loaded: ctypes.CDLL | None = None
    dll_directory_handle: Any = None
    try:
        raw = sys.stdin.buffer.read()
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("request must be a JSON object")
        dll_path, case, workflow, width = _validate_request(payload)
        sweep = _validate_sweep(payload.get("sweep")) if workflow == "torque_sweep" else None
        if os.name == "nt" and hasattr(os, "add_dll_directory"):
            dll_directory_handle = os.add_dll_directory(str(dll_path.parent))
        loaded = ctypes.CDLL(str(dll_path))
        _configure(loaded)

        loaded.START_PRE((case + "/").encode("ascii"))
        calls.append("START_PRE")
        width_value = ctypes.c_int(width)
        for name in _SET_WIDTH_FUNCTIONS:
            getattr(loaded, name)(ctypes.byref(width_value))
            calls.append(name)
        sweep_result = None
        if sweep is not None:
            sweep_result = _run_sweep(loaded, sweep, calls)
        else:
            loaded.SOL_MOME()
            calls.append("SOL_MOME")
        if workflow == "mome_fiel":
            loaded.GET_FIEL()
            calls.append("GET_FIEL")
        loaded.SOL_END()
        calls.append("SOL_END")
        loaded.DE_ALLOCATE()
        calls.append("DE_ALLOCATE")
        loaded.CLOSE_FILE()
        calls.append("CLOSE_FILE")
        _emit({"ok": True, "calls": calls, **({"sweep": sweep_result} if sweep_result else {})})
        return 0
    except BaseException as exc:
        if loaded is not None:
            _best_effort_cleanup(loaded, calls)
        _emit(
            {
                "ok": False,
                "calls": calls,
                "error_type": type(exc).__name__,
                "error": str(exc),
                "traceback_tail": traceback.format_exc().splitlines()[-8:],
            }
        )
        return 1
    finally:
        if dll_directory_handle is not None:
            dll_directory_handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
