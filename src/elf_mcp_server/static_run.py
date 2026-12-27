"""The static workflow of ``elf_run_case``: force, flux linkage and inductance of one position."""
from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
import re
from typing import Any, Iterable

from ._product_worker import _static_calls, _validate_evaluate

_NODE_RE = re.compile(r"MGR(\d)\Z")


def request_static(evaluate: dict[str, Any] | None, solver: str) -> dict[str, Any]:
    """The checked worker request, or a ValueError that says what to give."""
    if str(solver).strip().upper() != "MAGIC":
        raise ValueError("workflow static runs with solver MAGIC only")
    if not isinstance(evaluate, dict):
        raise ValueError(
            "workflow static needs evaluate={stress_mids: [mid] for force, inductance: [{mid, amp}], "
            "flux_linkage: [{mid}], currents: [{mid, amp}] (optional)}; at least one of the first three"
        )
    return _validate_evaluate(evaluate)


def planned_calls(request: dict[str, Any]) -> list[str]:
    return ["START_PRE", *_static_calls(request), "SOL_END", "DE_ALLOCATE", "CLOSE_FILE"]


def check_materials(mai: Path, meg: Path, request: dict[str, Any]) -> None:
    """Refuse material ids the case does not have; the product would answer with zeros."""
    cards: dict[str, set[int]] = {"COI1": set(), "AMP1": set()}
    with mai.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            words = line.split()
            if len(words) > 1 and words[0].upper() in cards and words[1].isdigit():
                cards[words[0].upper()].add(int(words[1]))
    driven = {e["mid"] for key in ("currents", "inductance") for e in request[key]}
    for card, mids in cards.items():
        missing = sorted(driven - mids)
        if missing:
            raise ValueError(f"no {card} card in the .mai for material id {', '.join(map(str, missing))}")
    linked = {e["mid"] for key in ("flux_linkage", "inductance") for e in request[key]}
    linked |= {e["source_mid"] for e in request["flux_linkage"] if e["source_mid"]}
    found: dict[str, set[int]] = {"MCM": set(), "MCL": set()}
    with meg.open(encoding="ascii", errors="replace") as stream:
        for line in stream:
            if line[:3] in found:
                words = line.split()
                if len(words) > 3 and words[3].isdigit():
                    found[line[:3]].add(int(words[3]))
    for label, wanted, what in (("MCM", set(request["stress_mids"]), "stress surface"), ("MCL", linked, "coil")):
        missing = sorted(wanted - found[label])
        if missing:
            raise ValueError(f"the .meg has no {what} ({label}) with material id {', '.join(map(str, missing))}")


def check_surface(meg: Path, mids: Iterable[int]) -> dict[str, Any]:
    """Is the 3-D stress surface of ``mids`` closed, counted once and facing outward?"""
    wanted = set(mids)
    nodes: dict[int, tuple[float, float, float]] = {}
    faces: list[list[int]] = []
    with meg.open(encoding="ascii", errors="replace") as stream:
        for line in stream:
            words = line.split()
            if not words:
                continue
            if words[0].startswith("MCM") and len(words) > 3 and words[3].isdigit() and int(words[3]) in wanted:
                if words[0] not in ("MCM3T", "MCM4T"):
                    return {"status": "not_checked", "reason": f"{words[0]} elements are not 3-D surface elements"}
                faces.append([int(w) for w in words[4:]])
            elif (match := _NODE_RE.match(words[0])) and match.group(1) == "2" and len(words) >= 6:
                nodes[int(words[1])] = (float(words[3]), float(words[4]), float(words[5]))
    if not faces or any(n not in nodes for face in faces for n in face):
        return {"status": "not_checked", "reason": "the surface nodes were not found in the .meg"}
    size = max(max(axis) - min(axis) for axis in zip(*(nodes[n] for face in faces for n in face))) or 1.0
    keys = {n: tuple(round(v / size * 1e6) for v in nodes[n]) for face in faces for n in face}
    edges: Counter[tuple[Any, Any]] = Counter()
    volume = 0.0
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            if keys[a] != keys[b]:
                edges[keys[a], keys[b]] += 1
        p = nodes[face[0]]
        for i in range(1, len(face) - 1):
            q, r = nodes[face[i]], nodes[face[i + 1]]
            volume += (p[0] * (q[1] * r[2] - q[2] * r[1]) + p[1] * (q[2] * r[0] - q[0] * r[2])
                       + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0
    problems = []
    if any(count > 1 for count in edges.values()):
        problems.append("elements overlap or face opposite ways, so a part counts twice or with the wrong sign "
                        "(AA(CYLSUR,...) already includes both end discs)")
    if any((b, a) not in edges for a, b in edges):
        problems.append("the surface has open edges; correct only where a symmetry plane closes it, and the force is "
                        "then that of the modelled part")
    if not problems and volume <= 0:
        problems.append("the normals point inward, so force and torque have the opposite sign")
    return {"status": "warning" if problems else "closed", **({"problems": problems} if problems else {})}


def report_static(request: dict[str, Any], raw: dict[str, Any], surface: dict[str, Any] | None) -> dict[str, Any]:
    """The reply block of a finished static run."""
    report: dict[str, Any] = {"solves": raw["solves"], "currents": request["currents"] or "as in the .mai"}
    if request["stress_mids"]:
        total = [math.fsum(row[k] for row in raw["surfaces"]) for k in range(6)]
        report["force"] = {
            "force": total[:3], "torque_about_origin": total[3:], "unit": "N, N m",
            "per_surface": {str(mid): row for mid, row in zip(request["stress_mids"], raw["surfaces"])},
            "surface_check": surface,
        }
    if request["flux_linkage"]:
        report["flux_linkage"] = {
            f"psi_mid{e['mid']}" + (f"_from{e['source_mid']}" if e["source_mid"] else ""): value
            for e, value in zip(request["flux_linkage"], raw["flux"])
        }
        report["flux_unit"] = "Wb, summed over the turns"
    coils = request["inductance"]
    if coils:
        rest, *tests = raw["inductance_tests"]
        matrix = [[(tests[j][i] - rest[i]) / coils[j]["amp"] for j in range(len(coils))] for i in range(len(coils))]
        block: dict[str, Any] = {
            "mids": [c["mid"] for c in coils], "matrix": matrix, "unit": "H",
            "test_currents_A": [c["amp"] for c in coils], "flux_linkage_at_zero": rest,
            "definition": "matrix[i][j] = (psi_i with only coil j at its test current - psi_i with all listed coils at 0) / "
                          "current; other coils keep their current. With nonlinear iron it holds for that test current only.",
        }
        if len(coils) > 1:
            pairs = [(i, j) for i in range(len(coils)) for j in range(i)]
            scale = {(i, j): math.sqrt(abs(matrix[i][i] * matrix[j][j])) for i, j in pairs}
            block["coupling"] = {
                f"{coils[j]['mid']}-{coils[i]['mid']}": (matrix[i][j] + matrix[j][i]) / 2 / scale[i, j]
                for i, j in pairs if scale[i, j]
            }
            block["largest_asymmetry"] = max(
                (abs(matrix[i][j] - matrix[j][i]) / scale[i, j] for i, j in pairs if scale[i, j]), default=None)
        report["inductance"] = block
    return report
