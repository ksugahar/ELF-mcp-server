"""Turn a neutral case description (``case_ir``) into ELF/MAGIC ``.mei`` and ``.mai`` text.

Material ids are assigned in part order starting at 1; a ``closed_cylinder_surface`` takes three
(side, top cap, bottom cap). The stress surface is written after ``SPACE`` as MAGIC expects.
The ``.mai`` holds one ``SOL MOME`` step (TIME 0): rotor angles and currents of a sweep are set
through ``elf_run_case(workflow="torque_sweep")`` using the ``sweep`` dictionary returned here.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .case_ir import _MAGNET_DIRECTIONS, validate_case

_NODE_DOF = {"iron": "MMB", "magnet": "MWL", "coil": "MCL", "stress_surface": "MCM"}


def _n(value: float) -> str:
    text = f"{float(value):.10g}"
    return text


@dataclass
class CaseFiles:
    mei: str
    mai: str
    mids: dict[str, list[int]] = field(default_factory=dict)
    sweep: dict[str, Any] | None = None


def _assign_mids(parts: list[dict[str, Any]]) -> dict[str, list[int]]:
    mids: dict[str, list[int]] = {}
    next_mid = 1
    for part in parts:
        width = 3 if part["role"] == "stress_surface" else 1
        mids[part["name"]] = list(range(next_mid, next_mid + width))
        next_mid += width
    return mids


def _pattern_lines(part: dict[str, Any], mid: int) -> list[str]:
    pattern = part.get("pattern")
    if not pattern:
        return []
    return ["VEC(A,Z)", f"SE(ADD,M,{mid},{mid})", f"ME(CPC,{_n(pattern['angle_deg'])},{pattern['count'] - 1})"]


def _solid_lines(part: dict[str, Any], mid: int) -> list[str]:
    shape = part["shape"]
    lines = [f"NB(NAME,{_NODE_DOF[part['role']]},{mid})", "AA(O,0,0,0)"]
    mr, mt, mz = shape["divisions"]
    if shape["kind"] == "cylinder":
        lines.append(f"AA(CYLSOL,{_n(shape['radius'])},{_n(shape['height'])},{mr},{mt},{mz})")
    else:
        lines.append(
            "AA(ARCH3,{},{},{},{},{},{},{},{})".format(
                _n(shape["r_inner"]), _n(shape["r_outer"]), _n(shape["angle_start_deg"]),
                _n(shape["angle_end_deg"]), _n(shape["height"]), mr, mt, mz,
            )
        )
    if part["role"] == "magnet":
        lines += [f"SE(ADD,M,{mid},{mid})", f"TE(WLR,{_MAGNET_DIRECTIONS[part['magnet_direction']]})"]
    return lines + _pattern_lines(part, mid)


def _coil_lines(part: dict[str, Any], mid: int) -> list[str]:
    shape = part["shape"]
    (mr,) = shape["divisions"]
    select = f"SE(ADD,M,{mid},{mid})"
    lines = [
        f"NB(NAME,MCL,{mid})",
        "AA(O,0,0,0)",
        "AA(SQRING,{},{},{},{},{},{})".format(
            _n(shape["inner_axial"]), _n(shape["inner_tangential"]), _n(shape["radial_thickness"]),
            _n(shape["band_thickness"]), _n(shape["corner"]), mr,
        ),
        "VEC(A,Y)", select, "ME(MVC,90)",
        "VEC(A,X)", select, f"ME(MVL,{_n(shape['center_radius'])})",
    ]
    if shape["angle_deg"]:
        lines += ["VEC(A,Z)", select, f"ME(MVC,{_n(shape['angle_deg'])})"]
    return lines + _pattern_lines(part, mid)


def _surface_lines(part: dict[str, Any], mids: list[int]) -> list[str]:
    shape = part["shape"]
    radius, half = _n(shape["radius"]), shape["half_height"]
    around, axial, caps = (shape["divisions"][k] for k in ("around", "axial", "caps_radial"))
    side, top, bottom = mids
    return [
        f"NB(NAME,MCM,{side})", "AA(O,0,0,0)", f"AA(CYLSUR,{radius},{_n(2 * half)},1,{around},{axial})",
        f"NB(NAME,MCM,{top})", f"AA(O,0,0,{_n(half)})", f"AA(DISK,{radius},{caps},{around})",
        f"NB(NAME,MCM,{bottom})", f"AA(O,0,0,{_n(-half)})", f"AA(DISK,{radius},{caps},{around})",
    ]


def _material_lines(material: dict[str, Any], mid: int) -> list[str]:
    head = [f"  HBUN  {mid}   OE    G", f"  HBSC  {mid}   1.0   1.0"]
    if material["kind"] == "linear":
        return head + [f"  HBCU  {mid}   0.0   0.0", f"  HBCU  {mid}   1.0   {_n(material['mu_r'])}"]
    br_gauss = material["br_T"] * 1.0e4
    coercive = br_gauss / material.get("mu_r_recoil", 1.0)
    return head + [f"  HBCU  {mid}  {_n(-coercive)}   0.0", f"  HBCU  {mid}   0.0   {_n(br_gauss)}"]


def build_case_files(case: dict[str, Any], *, cores: int = 4) -> CaseFiles:
    """Return the ``.mei`` and ``.mai`` text, the material ids per part and the sweep request."""
    validate_case(case)
    if isinstance(cores, bool) or not isinstance(cores, int) or not 1 <= cores <= 8:
        raise ValueError("cores must be an integer from 1 to 8")
    parts = case["parts"]
    mids = _assign_mids(parts)
    scale = _n(case["length_unit_m"])

    before_space: list[str] = []
    after_space: list[str] = []
    pre: list[str] = []
    for part in parts:
        ids = mids[part["name"]]
        role = part["role"]
        if role == "stress_surface":
            after_space += _surface_lines(part, ids)
            continue
        before_space += _coil_lines(part, ids[0]) if role == "coil" else _solid_lines(part, ids[0])
        if role == "coil":
            # COI1 NB1 NB2 subdivide the coil section for the field integral: 8 8 and 1 1 gave torques
            # up to 0.75 % apart on the test motor, and 8 8 matched the hand-built reference.
            nb1, nb2 = part.get("section_divisions", (8, 8))
            pre += [f"  COI1  {ids[0]}  0   {part['turns']}   {nb1}   {nb2}   A", f"  AMP1  {ids[0]}  0   0.0", ""]
        else:
            pre += _material_lines(case["materials"][part["material"]], ids[0]) + [""]
    motion = case.get("motion")
    moving: list[int] = []
    if motion:
        origin = " ".join(_n(v) for v in motion["origin"])
        for ref in motion["moving_parts"]:
            moving += mids[ref]
        pre += [f"  ORI1  {mid}  0  {origin}  3" for mid in moving] + [""]

    mei = "\n".join(["MODEL MAGIC T", f"GSC {scale}", *before_space, "SPACE", *after_space, "STOP"]) + "\n"
    mai = "\n".join(
        ["USE  MAGIC  3.50", "", "PRE", *pre, "END", "", "SOL MOME", f"  NCPU  {cores}", "  BLAS  8",
         "  TIME  0  1.0  1.0", "  DMEG", "END"]
    ) + "\n"

    sweep = None
    analysis = case.get("analysis")
    if analysis:
        stress = [p for p in parts if p["name"] == analysis["stress_part"]][0]
        sweep = {
            "rotor_mids": moving,
            "stress_mids": mids[stress["name"]],
            "angles_deg": dict(analysis["angles_deg"]),
            "torque_component": analysis.get("component", "z"),
        }
        excitation = case.get("excitation")
        if excitation:
            sign = excitation["sequence"]
            offset = {"A": 0.0, "B": 120.0 * sign, "C": -120.0 * sign}
            sweep["currents"] = [
                {"mid": mids[p["name"]][0], "amp": excitation["amp_A"], "pole_pairs": excitation["pole_pairs"],
                 "phase_deg": excitation["phase_deg"], "offset_deg": offset[p["phase"]]}
                for p in parts if p["role"] == "coil"
            ]
    return CaseFiles(mei=mei, mai=mai, mids=mids, sweep=sweep)


def write_case(case: dict[str, Any], directory: str | Path, case_name: str, *, cores: int = 4, product_home: str = "") -> dict[str, Any]:
    """Compile the mesh with IEmesh and, when that worked, write ``<case_name>.mai``.

    Returns the material ids, the sweep and the compile report. After a failed compilation an
    earlier case of the same name is left as it was.
    """
    from .product_runner import case_lock
    from .python_client import ElfClient

    files = build_case_files(case, cores=cores)
    work = Path(directory)
    work.mkdir(parents=True, exist_ok=True)
    result = ElfClient(product_home=product_home).compile_iemesh(files.mei, work, case_name)
    if result.get("ok"):
        with case_lock(work, case_name, wait_s=1.0):
            (work / f"{case_name}.mai").write_text(files.mai, encoding="utf-8")
    return {"ok": bool(result.get("ok")), "mids": files.mids, "sweep": files.sweep, "compile": result}
