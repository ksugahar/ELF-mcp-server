"""The static workflow of ``elf_run_case``: force, flux linkage and inductance of one position."""
from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
from typing import Any, Iterable, Iterator

from ._product_worker import _static_calls, _validate_evaluate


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


def _deck(mai: Path) -> dict[str, list[list[str]]]:
    """Cards of each block of a .mai (PRE, MOME, ...), split into words."""
    blocks: dict[str, list[list[str]]] = {}
    current: list[list[str]] | None = None
    with mai.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            words = line.upper().split()
            if not words:
                continue
            if words[0] == "PRE" or (words[0] == "SOL" and len(words) > 1):
                current = blocks.setdefault(words[-1] if words[0] == "PRE" else words[1], [])
            elif words[0] == "END":
                current = None
            elif current is not None:
                current.append(words)
    return blocks


def _elements(meg: Path, prefix: str = "M") -> Iterator[tuple[str, int, list[int]]]:
    """(label, material id, nodes) of each element; seven-digit fields may touch in this format."""
    with meg.open(encoding="ascii", errors="replace") as stream:
        for line in stream:
            if not line.startswith(prefix) or line.startswith(("MGR", "MGSC")):
                continue
            text = line.rstrip()
            words = text.split()
            if len(text) >= 33 and (len(text) - 5) % 7 == 0:
                words = [text[:5].strip(), *(text[k:k + 7].strip() for k in range(5, len(text), 7))]
            try:
                yield words[0], int(words[3]), [int(w) for w in words[4:]]
            except (IndexError, ValueError):
                continue


def _nodes(meg: Path, kind: str, wanted: set[int]) -> dict[int, tuple[float, float, float]]:
    found = {}
    with meg.open(encoding="ascii", errors="replace") as stream:
        for line in stream:
            if line.startswith(kind):
                words = line.split()
                if len(words) >= 6 and int(words[1]) in wanted:
                    found[int(words[1])] = (float(words[3]), float(words[4]), float(words[5]))
    return found


def _welded(nodes: dict[int, tuple[float, float, float]]) -> dict[int, tuple[int, ...]]:
    """Node -> rounded position, so coincident nodes of separate parts compare equal."""
    low, high = [math.inf] * 3, [-math.inf] * 3
    for point in nodes.values():
        for k, value in enumerate(point):
            low[k], high[k] = min(low[k], value), max(high[k], value)
    size = max((b - a for a, b in zip(low, high)), default=0.0) or 1.0
    return {n: tuple(round((v - a) / size * 1e6) for v, a in zip(p, low)) for n, p in nodes.items()}


class _Groups:
    """Union-find over element indices."""

    def __init__(self, count: int) -> None:
        self.parent = list(range(count))

    def find(self, item: int) -> int:
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def join(self, a: int, b: int) -> None:
        self.parent[self.find(a)] = self.find(b)

    def members(self) -> dict[int, list[int]]:
        groups: dict[int, list[int]] = {}
        for item in range(len(self.parent)):
            groups.setdefault(self.find(item), []).append(item)
        return groups


def coil_sections(meg: Path, mids: Iterable[int]) -> dict[int, tuple[list[int], int]]:
    """Per material id: numbers of MCL8T elements side by side across the section, and of separate current paths.

    Neighbours are found by shared sides; rings whose nodes do not match show up as separate paths.
    """
    wanted = set(mids)
    rows: dict[int, list[list[int]]] = {}
    for label, mid, nodes in _elements(meg, "MCL8T"):
        if mid in wanted and len(nodes) == 8:
            rows.setdefault(mid, []).append(nodes)
    keys = _welded(_nodes(meg, "MGR1", {n for elements in rows.values() for e in elements for n in e}))
    sections = {}
    for mid, elements in rows.items():
        groups, sides = _Groups(len(elements)), {}
        paths, ends = _Groups(len(elements)), {}
        for index, e in enumerate(elements):
            if any(n not in keys for n in e):
                continue
            for a, b, c, d in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):  # current flows 1-4 -> 5-8
                side = frozenset(keys[e[k]] for k in (a, b, c, d))
                if side in sides:
                    groups.join(index, sides[side])
                sides[side] = index
            for corners in (e[:4], e[4:]):  # the two cross sections
                paths.join(index, ends.setdefault(frozenset(keys[n] for n in corners), index))
        sections[mid] = (sorted({len(group) for group in groups.members().values()}), len(paths.members()))
    return sections


def _missing(what: str, wanted: Iterable[int], found: set[int], where: str) -> None:
    absent = sorted(set(wanted) - found)
    if absent:
        raise ValueError(f"no {what} for material id {', '.join(map(str, absent))} in the {where}")


def check_materials(mai: Path, meg: Path, request: dict[str, Any]) -> None:
    """Refuse a static or sweep request the case cannot answer; the product would return plausible zeros."""
    static = "inductance" in request
    blocks = _deck(mai)
    cards: dict[str, set[int]] = {}
    for words in blocks.get("PRE", []):
        if len(words) > 1 and words[1].isdigit():
            cards.setdefault(words[0], set()).add(int(words[1]))
    labels: dict[str, set[int]] = {}
    planar = set()
    for label, mid, _ in _elements(meg):
        labels.setdefault(label[:3], set()).add(mid)
        if label[:3] in ("MCM", "MCL") and not label.endswith("T"):
            planar.add(mid)
    linked = {e["mid"] for key in ("flux_linkage", "inductance") for e in request.get(key) or []}
    coils = {e["mid"] for e in request.get("currents") or []} | linked
    sources = {e["source_mid"] for e in request.get("flux_linkage") or [] if e.get("source_mid")}
    _missing("stress surface (MCM)", request["stress_mids"], labels.get("MCM", set()), ".meg")
    _missing("coil elements (MCL)", coils | sources, labels.get("MCL", set()), ".meg")
    for card in ("COI1", "AMP1"):
        _missing(f"{card} card", coils | sources, cards.get(card, set()), "PRE block of the .mai")
    if "rotor_mids" in request:
        _missing("elements", request["rotor_mids"], set().union(*labels.values()), ".meg")
        _missing("ORI1 card", request["rotor_mids"], cards.get("ORI1", set()), "PRE block of the .mai")
    if not static:
        return
    if planar & (coils | set(request["stress_mids"])):
        raise ValueError("workflow static is for 3-D meshes; this case has 2-D or axisymmetric elements")
    times = [words for words in blocks.get("MOME", []) if words[0] == "TIME"]
    if "MOME" not in blocks or "MOMC" in blocks or len(times) > 1 or any(words[1:2] != ["0"] for words in times):
        raise ValueError("workflow static needs one magnetostatic SOL MOME step (TIME 0), without SOL MOMC or time steps")
    found = coil_sections(meg, coils)
    notes = []
    for entry in request["inductance"]:
        counts, paths = found.get(entry["mid"], ([1], 1))
        given = entry["sections"]
        if len(counts) == 1 and given % counts[0] == 0 and paths % given == 0:
            if paths > given:
                notes.append(
                    f"coil {entry['mid']} has {paths} separate current paths; sections {given} takes them as "
                    f"{paths // given} in series. If they share the winding current, give sections: {paths}")
        else:
            shown = " or ".join(map(str, counts))
            raise ValueError(
                f"coil {entry['mid']} has {shown} parallel element(s) side by side across its section; "
                + (f"give sections: {counts[0]} for equal elements that share the winding current"
                   if len(counts) == 1 else "an uneven division has no single inductance factor"))
    divided = sorted(mid for mid in {e["mid"] for e in request["currents"] + request["flux_linkage"]}
                     if found.get(mid, ([1], 1))[0] != [1])
    if divided:
        notes.append(
            f"material id {', '.join(map(str, divided))}: the coil section is divided into parallel elements; currents are "
            "per element as on AMP1, and flux_linkage is the sum over them (divide both by their number for the winding)")
    if notes:
        request["notes"] = notes


def check_surface(meg: Path, mids: Iterable[int]) -> dict[str, Any]:
    """Is every body of the 3-D stress surface closed, counted once and facing outward?"""
    wanted = set(mids)
    faces: list[list[int]] = []
    owner: list[int] = []
    for label, mid, connectivity in _elements(meg, "MCM"):
        if mid in wanted:
            if label not in ("MCM3T", "MCM4T"):
                return {"status": "not_checked", "reason": f"{label} elements are not 3-D surface elements"}
            faces.append(connectivity)
            owner.append(mid)
    needed = {n for face in faces for n in face}
    nodes = _nodes(meg, "MGR2", needed)
    if not faces or len(nodes) != len(needed):
        return {"status": "not_checked", "reason": "the surface nodes were not found in the .meg"}
    keys = _welded(nodes)
    groups, first = _Groups(len(faces)), {}
    for index, face in enumerate(faces):
        for a, b in zip(face, face[1:] + face[:1]):
            edge = (min(keys[a], keys[b]), max(keys[a], keys[b]))
            groups.join(index, first.setdefault(edge, index))
    problems: list[str] = []
    bodies = groups.members().values()
    for body in bodies:
        edges: Counter[tuple[Any, Any]] = Counter()
        origin, volume, flat = nodes[faces[body[0]][0]], 0.0, False
        for index in body:
            face = faces[index]
            flat = flat or len({keys[n] for n in face}) < 3
            for a, b in zip(face, face[1:] + face[:1]):
                if keys[a] != keys[b]:
                    edges[keys[a], keys[b]] += 1
            p, *rest = ([v - o for v, o in zip(nodes[n], origin)] for n in face)
            for q, r in zip(rest, rest[1:]):
                volume += (p[0] * (q[1] * r[2] - q[2] * r[1]) + p[1] * (q[2] * r[0] - q[0] * r[2])
                           + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0
        name = f"material id {', '.join(map(str, sorted({owner[index] for index in body})))}: "
        if flat:
            problems.append(name + "elements without area, or too small beside the whole surface to be checked")
        elif any(count > 1 for count in edges.values()):
            problems.append(name + "elements overlap or face opposite ways, so a part counts twice or with the wrong sign "
                            "(AA(CYLSUR,...) already includes both end discs)")
        elif any((b, a) not in edges for a, b in edges):
            problems.append(name + "the surface has open edges; correct only where a symmetry plane closes it, and the "
                            "force is then that of the modelled part")
        elif volume <= 0:
            problems.append(name + "the normals point inward, so its force and torque have the opposite sign")
    return {"status": "warning" if problems else "closed", "bodies": len(bodies),
            **({"problems": problems} if problems else {})}


def report_static(request: dict[str, Any], raw: dict[str, Any], surface: dict[str, Any] | None) -> dict[str, Any]:
    """The reply block of a finished static run."""
    report: dict[str, Any] = {"solves": raw["solves"], "currents": request["currents"] or "as in the .mai"}
    if request.get("notes"):
        report["notes"] = request["notes"]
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
        rest, tests = ([[psi / c["sections"] for psi, c in zip(row, coils)] for row in rows] for rows in ([rest], tests))
        matrix = [[(tests[j][i] - rest[0][i]) / coils[j]["amp"] for j in range(len(coils))] for i in range(len(coils))]
        block: dict[str, Any] = {
            "mids": [c["mid"] for c in coils], "matrix": matrix, "unit": "H",
            "test_currents_A": [c["amp"] for c in coils], "flux_linkage_at_zero": rest[0],
            "definition": "matrix[i][j] = (psi_i with only coil j at its test current - psi_i with all listed coils at 0) / "
                          "current; other coils keep their current (the currents entry, or AMP1 of the .mai). With nonlinear iron it holds for that test current only.",
        }
        if len(coils) > 1:
            pairs = [(j, i) for i in range(len(coils)) for j in range(i)]
            block["coupling"] = {  # None where a self inductance is not positive
                f"{coils[i]['mid']}-{coils[j]['mid']}":
                    (matrix[i][j] + matrix[j][i]) / 2 / math.sqrt(matrix[i][i] * matrix[j][j])
                    if matrix[i][i] > 0 and matrix[j][j] > 0 else None
                for i, j in pairs
            }
            block["largest_asymmetry_H"] = max(abs(matrix[i][j] - matrix[j][i]) for i, j in pairs)
        if any(matrix[i][i] <= 0 for i in range(len(coils))):
            block["warning"] = "a self inductance is not positive; check the coil direction, its cards and the mesh"
        report["inductance"] = block
    return report
