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
_WORKFLOWS = {"mome", "mome_fiel", "torque_sweep", "static"}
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
    for entry in _entries(raw, "currents", frozenset({"mid", "amp", "pole_pairs", "phase_deg", "offset_deg"})):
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
    return {
        "flux_linkage": _validate_flux(raw),
        "rotor_mids": _int_list(raw.get("rotor_mids"), "rotor_mids", 8),
        "stress_mids": _int_list(raw.get("stress_mids"), "stress_mids", 16),
        "angles_deg": [_number(a, "angle", 3600.0) for a in angles_raw],
        "torque_component": component,
        "currents": currents,
    }


def _entries(raw: dict[str, Any], key: str, allowed: frozenset[str]) -> list[dict[str, Any]]:
    """An optional list of at most 16 objects with known keys only."""
    value = raw.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > 16:
        raise ValueError(f"{key} must be a list of at most 16 entries")
    for entry in value:
        if not isinstance(entry, dict):
            raise ValueError(f"each {key} entry must be an object")
        unknown = sorted(map(str, set(entry) - allowed))
        if unknown:
            raise ValueError(f"{key} has unknown keys: {', '.join(unknown)}; it takes {', '.join(sorted(allowed))}")
    return value


def _nb3(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 32:
        raise ValueError("nb3 must be an integer from 1 to 32")
    return value


def _validate_flux(raw: dict[str, Any]) -> list[dict[str, int]]:
    flux = []
    for entry in _entries(raw, "flux_linkage", frozenset({"mid", "nb3", "source_mid"})):
        nb3 = _nb3(entry.get("nb3", 4))
        source = entry.get("source_mid", 0)
        if isinstance(source, bool) or not isinstance(source, int) or not 0 <= source <= 9999:
            raise ValueError("source_mid must be 0 (all sources) or a material id")
        flux.append({"mid": _int_list([entry.get("mid")], "flux_linkage.mid", 1)[0], "nb3": nb3, "source_mid": source})
    if len({(e["mid"], e["source_mid"]) for e in flux}) != len(flux):
        raise ValueError("flux_linkage names the same mid and source_mid twice; run it again to compare nb3")
    return flux


def _validate_evaluate(raw: Any) -> dict[str, Any]:
    """Check the request of the static workflow."""
    if not isinstance(raw, dict):
        raise ValueError("static requires an evaluate object")
    unknown = set(raw) - {"stress_mids", "currents", "flux_linkage", "inductance"}
    if unknown:
        raise ValueError(f"evaluate has unknown keys: {', '.join(sorted(map(str, unknown)))}")
    coils: dict[str, list[dict[str, Any]]] = {"currents": [], "inductance": []}
    for key, rows in coils.items():
        extra = {"nb3", "sections"} if key == "inductance" else set()
        for entry in _entries(raw, key, frozenset({"mid", "amp"} | extra)):
            if "mid" not in entry or "amp" not in entry:
                raise ValueError(f"each {key} entry needs mid and amp")
            row = {"mid": _int_list([entry["mid"]], f"{key}.mid", 1)[0], "amp": _number(entry["amp"], "amp", 1e6)}
            if key == "inductance":
                if row["amp"] == 0.0:
                    raise ValueError("inductance.amp must not be zero; it is the test current of the coil")
                row["nb3"] = _nb3(entry.get("nb3", 4))
                sections = entry.get("sections", 1)
                if isinstance(sections, bool) or not isinstance(sections, int) or not 1 <= sections <= 10000:
                    raise ValueError("sections must be an integer from 1 to 10000")
                row["sections"] = sections
            rows.append(row)
        if len({row["mid"] for row in rows}) != len(rows):
            raise ValueError(f"{key} names a material id twice")
    stress = raw.get("stress_mids")
    checked = {
        "stress_mids": _int_list(stress, "stress_mids", 16) if stress not in (None, []) else [],
        "flux_linkage": _validate_flux(raw),
        **coils,
    }
    if not (checked["stress_mids"] or checked["flux_linkage"] or checked["inductance"]):
        raise ValueError("evaluate asks for nothing; give stress_mids, flux_linkage or inductance")
    return checked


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


def _configure_sweep(dll: ctypes.CDLL, *, flux: bool, names: frozenset[str] | None = None) -> None:
    int_p, dbl_p = ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_double)
    for name, types in (
        ("SET_MOV1", [int_p, dbl_p, dbl_p, dbl_p, dbl_p]),
        ("SET_AMP1", [int_p, dbl_p]),
        ("GET_FORT", [int_p] + [dbl_p] * 6),
        *([("GET_FLUM", [int_p, int_p, int_p, dbl_p])] if flux else []),
    ):
        if names is not None and name not in names:
            continue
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


def _set_current(dll: ctypes.CDLL, mid: int, amp: float) -> None:
    dll.SET_AMP1(ctypes.byref(ctypes.c_int(mid)), ctypes.byref(ctypes.c_double(amp)))


def _linkage(dll: ctypes.CDLL, mid: int, nb3: int, source: int = 0) -> float:
    value = ctypes.c_double(0.0)
    dll.GET_FLUM(ctypes.byref(ctypes.c_int(mid)), ctypes.byref(ctypes.c_int(nb3)),
                 ctypes.byref(ctypes.c_int(source)), ctypes.byref(value))
    return value.value


def _static_calls(request: dict[str, Any]) -> list[str]:
    """Product functions a static request needs, in order of first use."""
    return [
        *(["SET_AMP1"] if request["currents"] or request["inductance"] else []),
        "SOL_MOME",
        *(["GET_FORT"] if request["stress_mids"] else []),
        *(["GET_FLUM"] if request["flux_linkage"] or request["inductance"] else []),
    ]


def _run_static(dll: ctypes.CDLL, request: dict[str, Any], calls: list[str]) -> dict[str, Any]:
    """Solve once for force and flux linkage, then once per coil (and once at zero) for inductance."""
    names = _static_calls(request)
    _configure_sweep(dll, flux="GET_FLUM" in names, names=frozenset(names))
    result: dict[str, Any] = {"solves": 0}
    for entry in request["currents"]:  # also the bias of the inductance solves
        _set_current(dll, entry["mid"], entry["amp"])
    if request["stress_mids"] or request["flux_linkage"]:
        dll.SOL_MOME()
        result["solves"] += 1
        surfaces = []
        for mid in request["stress_mids"]:
            out = [ctypes.c_double(0.0) for _ in range(6)]
            dll.GET_FORT(ctypes.byref(ctypes.c_int(mid)), *[ctypes.byref(v) for v in out])
            surfaces.append([v.value for v in out])
        result["surfaces"] = surfaces
        result["flux"] = [_linkage(dll, e["mid"], e["nb3"], e["source_mid"]) for e in request["flux_linkage"]]
    coils = request["inductance"]
    if coils:
        tests = []
        for excited in [None, *range(len(coils))]:
            for index, coil in enumerate(coils):
                _set_current(dll, coil["mid"], coil["amp"] / coil["sections"] if index == excited else 0.0)
            dll.SOL_MOME()
            result["solves"] += 1
            tests.append([_linkage(dll, coil["mid"], coil["nb3"]) for coil in coils])
        result["inductance_tests"] = tests
    calls.extend(names)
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
        static = _validate_evaluate(payload.get("evaluate")) if workflow == "static" else None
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
        sweep_result = static_result = None
        if sweep is not None:
            sweep_result = _run_sweep(loaded, sweep, calls)
        elif static is not None:
            static_result = _run_static(loaded, static, calls)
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
        _emit({"ok": True, "calls": calls, **({"sweep": sweep_result} if sweep_result else {}),
               **({"static": static_result} if static_result else {})})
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
