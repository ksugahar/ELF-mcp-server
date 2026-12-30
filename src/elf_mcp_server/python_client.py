"""High-level Python client for driving a user-local ELF/MAGIC installation.

Builds on ``product_runner`` (isolated ctypes worker) to provide:
- ``doctor()``: environment and DLL diagnostics
- ``ElfClient``: ergonomic case execution, ``.mai`` text execution,
  parametric sweeps, and output file reading/parsing.

This module contains no product binaries, vendor wrappers, or licenses.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
from typing import Any, Callable, Iterable, Mapping

from .product_runner import case_lock, check_product_case, discover_product, run_product_case


def _mesh_summary(meg_path: Path) -> dict[str, Any] | None:
    """Per element label and group: count and bounding box, in model units, so a placement mistake is visible."""
    from .meg_writer import mesh_hygiene, read_meg

    try:
        mesh = read_meg(meg_path)
    except Exception:  # a summary must never hide a successful compile
        return None
    groups: dict[str, list] = {}
    for element in mesh.elements:
        groups.setdefault(f"{element.label}/mid{element.mid}", []).append(element)
    summary: dict[str, Any] = {}
    for key, elements in groups.items():
        points = [mesh.nodes[n] for e in elements for n in e.nodes]
        low = [round(min(p[i] for p in points), 6) for i in range(3)]
        high = [round(max(p[i] for p in points), 6) for i in range(3)]
        summary[key] = {"elements": len(elements), "bbox_min": low, "bbox_max": high}
    return {"model_unit_scale": mesh.scale, "groups": summary, "hygiene": mesh_hygiene(mesh)}


def _n(value: float) -> str:
    """Format a computed length without binary rounding noise."""
    return f"{value:.10g}"


def _decode_console(data: bytes) -> str:
    """Decode console output of the product tools (Shift-JIS on Japanese Windows)."""
    for encoding in ("utf-8", "cp932"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("cp932", errors="replace")


def doctor(product_home: str = "") -> dict[str, Any]:
    """Diagnose local ELF/MAGIC product installation and Python compatibility."""
    discovery = discover_product(product_home, include_paths=True)
    pointer_bits = struct.calcsize("P") * 8
    issues: list[str] = []

    if pointer_bits != 64:
        issues.append(f"64-bit Python is recommended for ELF600 DLLs (detected {pointer_bits}-bit).")
    if not discovery.get("product_home"):
        issues.append(
            "ELF product home not found. Set ELF_PRODUCT_HOME, ELF600_HOME, or ELF_HOME "
            "to the directory containing bin/."
        )
    solvers = discovery.get("solvers", {})
    for solver_name in ("MAGIC", "ELFIN"):
        info = solvers.get(solver_name, {})
        if not info.get("available"):
            issues.append(f"{solver_name} DLL not found under product bin/.")

    return {
        "ok": len(issues) == 0,
        "python_bits": pointer_bits,
        "discovery": discovery,
        "issues": issues,
    }


@dataclass(frozen=True)
class ElfRunResult:
    """Structured result from an ``ElfClient`` solver run."""

    ok: bool
    solver: str
    case_name: str
    work_dir: Path
    returncode: int | None
    elapsed_s: float | None
    outputs: tuple[str, ...] = field(default_factory=tuple)
    raw: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def output_path(self, suffix: str) -> Path | None:
        """Return the path to a generated output file matching ``suffix`` (e.g. '.flx')."""
        norm = suffix if suffix.startswith(".") else f".{suffix}"
        norm_lower = norm.lower()
        for name in self.outputs:
            if name.lower().endswith(norm_lower):
                candidate = self.work_dir / name
                if candidate.is_file():
                    return candidate
        fallback = self.work_dir / f"{self.case_name}{norm}"
        return fallback if fallback.is_file() else None

    def read_output(self, suffix: str, encoding: str = "utf-8") -> str | None:
        """Read a generated text output file, returning None if not present."""
        path = self.output_path(suffix)
        if path is None:
            return None
        return path.read_text(encoding=encoding, errors="replace")

    def parse_numeric_table(self, suffix: str) -> list[list[float]]:
        """Parse whitespace-separated numeric rows from an output file, skipping non-numeric lines."""
        text = self.read_output(suffix)
        if text is None:
            return []
        rows: list[list[float]] = []
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", "!", "*")):
                continue
            parts = stripped.split()
            try:
                rows.append([float(p) for p in parts])
            except ValueError:
                continue
        return rows

    def parse_summary(self) -> dict[str, Any]:
        """Extract a compact structured summary from common ELF output files (.flx, .frc, .mag, .log)."""
        flx_rows = self.parse_numeric_table(".flx")
        frc_rows = self.parse_numeric_table(".frc")
        mag_rows = self.parse_numeric_table(".mag")
        log_text = self.read_output(".log") or ""
        converged = (
            "converg" in log_text.lower() and "not converg" not in log_text.lower()
        ) if log_text else None
        return {
            "ok": self.ok,
            "case_name": self.case_name,
            "flx_rows": len(flx_rows),
            "flx_last": flx_rows[-1] if flx_rows else None,
            "frc_rows": len(frc_rows),
            "frc_last": frc_rows[-1] if frc_rows else None,
            "mag_rows": len(mag_rows),
            "converged": converged,
        }


class ElfClient:
    """High-level Python client for running ELF/MAGIC cases and parametric sweeps."""

    def __init__(
        self,
        product_home: str = "",
        solver: str = "MAGIC",
        timeout_s: int = 300,
    ) -> None:
        self.product_home = product_home
        self.solver = solver
        self.timeout_s = timeout_s

    def doctor(self) -> dict[str, Any]:
        """Run environment diagnostics for this client's configured ``product_home``."""
        return doctor(self.product_home)

    def check_case(
        self,
        work_dir: str | Path,
        case_name: str,
        *,
        solver: str | None = None,
    ) -> dict[str, Any]:
        """Validate inputs and solver availability for an existing case directory."""
        return check_product_case(
            case_directory=str(work_dir),
            case_name=case_name,
            solver=solver or self.solver,
            product_home=self.product_home,
        )

    def run_case(
        self,
        work_dir: str | Path,
        case_name: str,
        *,
        solver: str | None = None,
        timeout_s: int | None = None,
        confirm_product_execution: bool = False,
        case_locked: bool = False,
    ) -> ElfRunResult:
        """Execute an existing ``<case_name>.mai`` / ``.meg`` in ``work_dir``."""
        resolved_dir = Path(work_dir).resolve()
        chosen_solver = (solver or self.solver).strip().upper()
        raw = run_product_case(
            case_directory=str(resolved_dir),
            case_name=case_name,
            solver=chosen_solver,
            product_home=self.product_home,
            timeout_seconds=self.timeout_s if timeout_s is None else timeout_s,
            confirm_product_execution=confirm_product_execution,
            case_locked=case_locked,
        )
        outputs = tuple(
            item["name"]
            for item in raw.get("fresh_outputs", [])
            if isinstance(item, Mapping) and "name" in item
        )
        stage = raw.get("stage") or {}
        worker = stage.get("worker_result") or {}
        error = None
        if not raw["ok"]:
            reasons = [raw["status"]]
            if raw.get("required_confirmation"):
                reasons.append(raw["required_confirmation"])
            reasons.extend(raw.get("blocking_reasons", ()))
            if stage.get("timed_out"):
                reasons.append("worker timed out")
            if stage.get("exit_code") not in (None, 0):
                reasons.append(f"worker exit code {stage['exit_code']}")
            if worker.get("error_type"):
                reasons.append(worker["error_type"])
            if raw.get("inputs_unchanged") is False:
                reasons.append("case inputs changed")
            if stage and not outputs:
                reasons.append("no fresh outputs")
            error = "; ".join(reasons)
        return ElfRunResult(
            ok=bool(raw.get("ok")),
            solver=chosen_solver,
            case_name=case_name,
            work_dir=resolved_dir,
            returncode=stage.get("exit_code"),
            elapsed_s=stage.get("elapsed_seconds"),
            outputs=outputs,
            raw=raw,
            error=error,
        )

    def compile_iemesh(
        self,
        mei_text: str,
        work_dir: str | Path,
        case_name: str = "case",
        *,
        timeout_s: int | None = None,
        mai_text: str | None = None,
        _solve: Callable[[], ElfRunResult] | None = None,
    ) -> dict[str, Any]:
        """Write ``mei_text`` to ``<case_name>.mei`` and compile ``<case_name>.meg`` via ``mesh750.exe``.

        An existing pair is replaced only when the compilation succeeds; otherwise it is untouched
        and the refused script is kept as ``<case_name>.failed.mei``. ``mai_text`` is installed as
        ``<case_name>.mai`` together with the mesh, so no other process sees a mixed pair.
        """
        resolved_dir = Path(work_dir).resolve()
        resolved_dir.mkdir(parents=True, exist_ok=True)
        mei_path = resolved_dir / f"{case_name}.mei"
        meg_path = resolved_dir / f"{case_name}.meg"

        discovery = discover_product(self.product_home, include_paths=True)
        home_str = discovery.get("product_home")
        if not home_str:
            return {
                "ok": False,
                "meg_path": None,
                "returncode": None,
                "stdout": "",
                "stderr": "",
                "error": "ELF product home not found; cannot locate bin/mesh750.exe.",
            }
        exe_path = Path(home_str) / "bin" / "mesh750.exe"
        if not exe_path.is_file():
            return {
                "ok": False,
                "meg_path": None,
                "returncode": None,
                "stdout": "",
                "stderr": "",
                "error": f"IEmesh executable not found: {exe_path}",
            }

        # compile under another name and swap the pair in at the end, so a failure touches nothing
        trial = resolved_dir / f"{case_name}-{secrets.token_hex(4)}.mei"
        run = None
        try:
            trial.write_text(mei_text, encoding="utf-8")
            if mai_text is not None:
                trial.with_suffix(".mai").write_text(mai_text, encoding="utf-8", newline="\n")
            proc = subprocess.run(
                [str(exe_path), trial.name],
                cwd=str(resolved_dir),
                capture_output=True,
                timeout=self.timeout_s if timeout_s is None else timeout_s,
                check=False,
            )
            proc.stdout = _decode_console(proc.stdout)
            proc.stderr = _decode_console(proc.stderr)
            ok = proc.returncode == 0 and trial.with_suffix(".meg").is_file()
            if ok:
                with case_lock(resolved_dir, case_name, wait_s=1.0):
                    for made, final in ((trial.with_suffix(".meg"), meg_path), (trial, mei_path)):
                        os.replace(made, final)
                    if mai_text is not None:
                        os.replace(trial.with_suffix(".mai"), resolved_dir / f"{case_name}.mai")
                    if _solve is not None:
                        run = _solve()
            else:
                os.replace(trial, resolved_dir / f"{case_name}.failed.mei")
        finally:
            for suffix in (".mei", ".meg", ".meo", ".mai"):
                trial.with_suffix(suffix).unlink(missing_ok=True)
        return {
            "ok": ok,
            "meg_path": meg_path if ok else None,
            "mesh_summary": _mesh_summary(meg_path) if ok else None,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "error": None if ok else f"mesh750.exe failed (returncode={proc.returncode})",
            **({"run": run} if run is not None else {}),
        }

    def run_mai(
        self,
        mai_text: str,
        work_dir: str | Path,
        case_name: str = "case",
        *,
        meg_path: str | Path | None = None,
        solver: str | None = None,
        timeout_s: int | None = None,
        confirm_product_execution: bool = False,
    ) -> ElfRunResult:
        """Write the .mai and copy the optional .meg into the work directory.

        These writes occur even when confirmation is false. Only solver execution
        requires confirmation. A .meg that cannot be read leaves the case as it was.
        """
        resolved_dir = Path(work_dir).resolve()
        resolved_dir.mkdir(parents=True, exist_ok=True)
        with case_lock(resolved_dir, case_name, wait_s=1.0):  # from the inputs to the end of the solve
            trial = resolved_dir / f"{case_name}-{secrets.token_hex(4)}.mai"
            try:
                src_meg = None if meg_path is None else Path(meg_path).resolve(strict=True)
                dst_meg = resolved_dir / f"{case_name}.meg"
                if src_meg not in (None, dst_meg):
                    shutil.copy2(src_meg, trial.with_suffix(".meg"))
                trial.write_text(mai_text, encoding="utf-8", newline="\n")
                if src_meg not in (None, dst_meg):
                    os.replace(trial.with_suffix(".meg"), dst_meg)
                os.replace(trial, resolved_dir / f"{case_name}.mai")
            finally:
                for suffix in (".mai", ".meg"):
                    trial.with_suffix(suffix).unlink(missing_ok=True)
            return self.run_case(
                resolved_dir,
                case_name,
                solver=solver,
                timeout_s=timeout_s,
                confirm_product_execution=confirm_product_execution,
                case_locked=True,
            )

    def sweep(
        self,
        template_mai: str,
        params_list: Iterable[Mapping[str, Any]],
        base_dir: str | Path,
        *,
        meg_path: str | Path | None = None,
        solver: str | None = None,
        timeout_s: int | None = None,
        confirm_product_execution: bool = False,
        case_prefix: str = "case",
    ) -> list[dict[str, Any]]:
        """Format and prepare one case per parameter mapping.

        Each .mai is written and each supplied .meg is copied even when confirmation
        is false. Only solver execution requires confirmation.
        """
        params_list = list(params_list)
        if any("case_name" in params for params in params_list):
            raise ValueError("case_name is generated from case_prefix and cannot be supplied in sweep params")
        root = Path(base_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        results: list[dict[str, Any]] = []
        for idx, params in enumerate(params_list):
            case_name = f"{case_prefix}_{idx:03d}"
            case_dir = root / case_name
            mai_text = template_mai.format(case_name=case_name, **params)
            run_res = self.run_mai(
                mai_text,
                case_dir,
                case_name=case_name,
                meg_path=meg_path,
                solver=solver,
                timeout_s=timeout_s,
                confirm_product_execution=confirm_product_execution,
            )
            results.append(
                {
                    "index": idx,
                    "case_name": case_name,
                    "params": dict(params),
                    "result": run_res,
                }
            )
        return results

    def run_mei_and_mai(
        self,
        mei_text: str,
        mai_text: str,
        work_dir: str | Path,
        case_name: str = "case",
        *,
        solver: str | None = None,
        timeout_s: int | None = None,
        confirm_product_execution: bool = False,
    ) -> ElfRunResult:
        """End-to-end: compile ``mei_text`` -> ``.meg`` via IEmesh, then run ``mai_text``."""
        mesh_res = self.compile_iemesh(
            mei_text,
            work_dir,
            case_name=case_name,
            timeout_s=timeout_s,
            mai_text=mai_text,
            _solve=lambda: self.run_case(
                Path(work_dir).resolve(), case_name, solver=solver, timeout_s=timeout_s,
                confirm_product_execution=confirm_product_execution, case_locked=True),
        )
        if not mesh_res["ok"]:
            return ElfRunResult(
                ok=False,
                solver=(solver or self.solver).strip().upper(),
                case_name=case_name,
                work_dir=Path(work_dir).resolve(),
                returncode=mesh_res["returncode"],
                elapsed_s=None,
                raw=mesh_res,
                error=mesh_res["error"],
            )
        return mesh_res["run"]

    @staticmethod
    def mei_box(
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        *,
        nx: int = 4,
        ny: int = 4,
        nz: int = 4,
        mat: int = 1,
        label: str = "MMB",
    ) -> str:
        """Generate IEmesh lines for a rectangular solid (``AA(BLOCK,...)``; AA solids are centred on the origin)."""
        return (
            f"NB(NAME,{label},{mat})\n"
            f"AA(O,{_n((x0 + x1) / 2)},{_n((y0 + y1) / 2)},{_n((z0 + z1) / 2)})\n"
            f"AA(BLOCK,{_n(x1 - x0)},{_n(y1 - y0)},{_n(z1 - z0)},{nx},{ny},{nz})\n"
        )

    @staticmethod
    def mei_cylinder(
        r: float,
        z0: float,
        z1: float,
        *,
        nr: int = 4,
        ntheta: int = 16,
        nz: int = 4,
        mat: int = 1,
        label: str = "MMB",
    ) -> str:
        """Generate IEmesh lines for a cylinder about the z axis (``AA(CYLSOL,...)``)."""
        return (
            f"NB(NAME,{label},{mat})\n"
            f"AA(O,0,0,{_n((z0 + z1) / 2)})\n"
            f"AA(CYLSOL,{r},{_n(z1 - z0)},{nr},{ntheta},{nz})\n"
        )

    @staticmethod
    def mei_ring(
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        *,
        nr: int = 4,
        ntheta: int = 16,
        nz: int = 4,
        mat: int = 1,
        label: str = "MMB",
    ) -> str:
        """Generate IEmesh lines for a full annulus about the z axis (``AA(ARCH3,...)``)."""
        return (
            f"NB(NAME,{label},{mat})\n"
            f"AA(O,0,0,{_n((z0 + z1) / 2)})\n"
            f"AA(ARCH3,{r_in},{r_out},0,360,{_n(z1 - z0)},{nr},{ntheta},{nz})\n"
        )


class IEmeshBuilder:
    """Composable Python API for building .mei mesh scripts and compiling .meg files."""

    def __init__(self, title: str = "model", *, model: str = "MAGIC", dim: str = "T") -> None:
        self.title = title
        self._lines: list[str] = [f"! {title}", f"MODEL {model.strip().upper()} {dim.strip().upper()}"]

    def box(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        *,
        nx: int = 4,
        ny: int = 4,
        nz: int = 4,
        mat: int = 1,
    ) -> "IEmeshBuilder":
        self._lines.append(ElfClient.mei_box(x0, x1, y0, y1, z0, z1, nx=nx, ny=ny, nz=nz, mat=mat).rstrip("\n"))
        return self

    def cylinder(
        self,
        r: float,
        z0: float,
        z1: float,
        *,
        nr: int = 4,
        ntheta: int = 16,
        nz: int = 4,
        mat: int = 1,
    ) -> "IEmeshBuilder":
        self._lines.append(ElfClient.mei_cylinder(r, z0, z1, nr=nr, ntheta=ntheta, nz=nz, mat=mat).rstrip("\n"))
        return self

    def ring(
        self,
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        *,
        nr: int = 4,
        ntheta: int = 16,
        nz: int = 4,
        mat: int = 1,
    ) -> "IEmeshBuilder":
        self._lines.append(ElfClient.mei_ring(r_in, r_out, z0, z1, nr=nr, ntheta=ntheta, nz=nz, mat=mat).rstrip("\n"))
        return self

    def raw(self, line: str) -> "IEmeshBuilder":
        self._lines.append(line.rstrip("\n"))
        return self

    def build(self) -> str:
        """Render the accumulated .mei script (``SPACE`` and ``STOP`` close it)."""
        return "\n".join([*self._lines, "SPACE", "STOP"]) + "\n"

    def compile(
        self,
        client: ElfClient,
        work_dir: str | Path,
        case_name: str = "case",
        *,
        timeout_s: int | None = None,
    ) -> dict[str, Any]:
        """Compile this .mei script to .meg using ``client.compile_iemesh``."""
        return client.compile_iemesh(self.build(), work_dir, case_name=case_name, timeout_s=timeout_s)


class MaiBuilder:
    """Composable Python API for .mai decks, using only cards the product accepts.

    The solver reads ``<case>.meg`` by itself, so no card names the mesh. Every deck starts with one
    ``SOL MOME`` block (the solution); ``sol`` adds an output block after it and ``output`` its cards.
    """

    def __init__(self, solver: str = "MAGIC", version: str = "3.50", *, cores: int = 4) -> None:
        self.solver = solver.strip().upper()
        if self.solver not in {"MAGIC", "ELFIN"}:
            raise ValueError("solver must be MAGIC or ELFIN")
        self.version = version
        self._pre_lines: list[str] = []
        self._blocks: list[list[str]] = [
            ["SOL MOME", f"  NCPU  {int(cores)}", "  BLAS  8", "  TIME  0  1.0  1.0", "  DMEG"]
        ]

    def _only(self, solver: str, what: str) -> None:
        if self.solver != solver:
            raise ValueError(f"{what} belongs to a {solver} deck")

    def material(self, mid: int, *, mu_r: float = 1000.0) -> "MaiBuilder":
        """Linear magnetic material (MAGIC)."""
        self._only("MAGIC", "material(mu_r)")
        self._pre_lines += [f"  HBUN  {mid}   OE    G", f"  HBSC  {mid}   1.0   1.0",
                            f"  HBCU  {mid}   0.0   0.0", f"  HBCU  {mid}   1.0   {_n(mu_r)}"]
        return self

    def current(self, mid: int, amp: float, *, turns: int = 1) -> "MaiBuilder":
        """Current per turn of a coil material (MAGIC)."""
        self._only("MAGIC", "current")
        self._pre_lines += [f"  COI1  {mid}  0   {turns}   8   8   A", f"  AMP1  {mid}  0   {_n(amp)}"]
        return self

    def potential(self, mid: int, volt: float) -> "MaiBuilder":
        """Potential of an electrode material (ELFIN)."""
        self._only("ELFIN", "potential")
        self._pre_lines.append(f"  VOL1  {mid}  0  {_n(volt)}")
        return self

    def pre_raw(self, line: str) -> "MaiBuilder":
        self._pre_lines.append(f"  {line.strip()}")
        return self

    def sol(self, command: str) -> "MaiBuilder":
        """Start an output block, for example FIEL (field) or FIXA (flux linkage)."""
        self._blocks.append([f"SOL {command.strip().upper()}", "  TIME  0"])
        return self

    def output(self, *cards: str) -> "MaiBuilder":
        """Add cards to the current block, for example DMEG or "FLUM 2"."""
        self._blocks[-1] += [f"  {card.strip()}" for card in cards]
        return self

    def build(self) -> str:
        """Render the complete .mai deck."""
        lines = [f"USE  {self.solver}  {self.version}", "", "PRE", *self._pre_lines, "END"]
        for block in self._blocks:
            lines += ["", *block, "END"]
        return "\n".join(lines) + "\n"


_CORED_COIL_MEI = """MODEL MAGIC T
GSC 0.001
NB(NAME,MMB,1)
AA(O,0,0,10)
AA(CYLSOL,10,30,3,24,6)
NB(NAME,MCL,2)
AA(O,0,0,0)
AA(SQRING,24,24,30,5,2,1)
SPACE
NB(NAME,MCO,3)
AA(O,0,0,30)
AA(DISK,20,4,24)
NB(NAME,MCM,4)
AA(O,0,0,10)
AA(CYLSUR,11,44,5,48,22)
STOP
"""

_PLATES_MEI = """MODEL ELFIN T
GSC 0.001
NB(NAME,ESC,1)
AA(O,0,0,0)
AA(DISK,20,6,24)
NB(NAME,ESC,2)
AA(O,0,0,2)
AA(DISK,20,6,24)
SPACE
NB(NAME,ECO,3)
AA(O,0,0,1)
AA(DISK,10,4,24)
STOP
"""


def suggest_mei_mai_example(goal: str) -> dict[str, Any]:
    """Return a small .mei/.mai pair that solves as given, to edit towards ``goal``.

    Without a matching pair the texts are empty and ``notes`` says where to look.
    """
    text = goal.lower()
    # English words can directly adjoin Japanese particles, as in Hall sensorの出力.
    if re.search(r"(?a:\bhysteresis[\s-]+motors?\b)|ヒステリシス[\s・-]*モ[ー－]?タ", text):
        return _no_starter("hysteresis_motor", "Hysteresis motor", 'search samples for "hysteresis"')
    sensor_goal = re.search(
        r"(?a:\b(?:magnetic[\s-]+sensors?|hall(?:[\s-]+effect)?[\s-]+(?:sensors?|probes?))\b)"
        r"|磁気センサ|ホール\s*(?:効果\s*)?(?:素子|センサ|プローブ)",
        text,
    )
    motor_with_sensor = re.search(r"(?a:\bmotors?\s+with\b)|センサ[ー]?\s*付き\s*モ[ー－]?タ", text)
    if sensor_goal and not motor_with_sensor:
        return _cored_coil("magnetic_sensor", "Field of a coil with an iron core on a sensor plane",
                           "The disk MCO 3 at z = 30 mm is the sensor plane; move it and replace the source.")
    if re.search(r"(?a:\b(?:actuators?|solenoids?)\b)|アクチュエ[ー－]?タ|ソレノイド|電磁石", text):
        return _cored_coil("actuator", "Coil with an off-centre iron plunger",
                           "The plunger sits 10 mm off the coil centre. Workflow static with evaluate returns the "
                           "force on the plunger and the inductance of the coil.")
    if re.search(r"(?a:\b(?:axial|motors?|generators?|rpm)\b)|アキシャル|モ[ー－]?タ|回転|発電機"
                 r"|(?a:\binduced voltage|\bback[\s-]?emf)|誘起電圧|誘導起電力|逆起電力", text):
        from .case_ir import example_case
        from .case_writers import build_case_files

        files = build_case_files(example_case())
        return {
            "kind": "motor",
            "title": "Surface-magnet motor, 8 poles 12 slots, radial flux: starter (MAGIC)",
            "mei_text": files.mei,
            "mai_text": files.mai,
            "sweep": files.sweep,
            "notes": "Run it with workflow torque_sweep and this sweep. To change the geometry, edit the neutral "
                     "description instead (guide section case_description). An axial-flux machine needs its own geometry.",
        }
    if any(k in text for k in ("beam", "顕微鏡", "電子", "粒子", "microscope", "electron", "lens")):
        return _no_starter("beam", "Charged-particle beam (BEAM)",
                           "solve the fields with MAGIC or ELFIN, then read the guide section beam; BEAM runs in the "
                           "ELF product itself, not through elf_run_case")
    if any(k in text for k in ("elfin", "静電", "electrostatic", "volt", "capacitor", "コンデンサ", "電極", "electrode", "電界", "電場")):
        return {
            "kind": "electrostatic",
            "title": "Two disk electrodes, 2 mm apart: starter (ELFIN)",
            "mei_text": _PLATES_MEI,
            "mai_text": MaiBuilder("ELFIN").potential(1, 0.0).potential(2, 1000.0).sol("FIEL").output("DMEG").build(),
            "notes": "Runs with workflow mome_fiel and solver ELFIN. ECO 3 is the evaluation plane between the plates.",
        }
    return _cored_coil("magnetostatic", "Coil with an iron core",
                       "Change the regions, the current and the evaluation plane for the case.")


def _no_starter(kind: str, title: str, where: str) -> dict[str, Any]:
    return {"kind": kind, "title": f"{title}: no starter", "mei_text": "", "mai_text": "",
            "notes": f"No starter for this goal; {where}."}


def _cored_coil(kind: str, title: str, notes: str) -> dict[str, Any]:
    mai = MaiBuilder("MAGIC").material(1, mu_r=1000).current(2, 5.0, turns=100).sol("FIEL").output("DMEG").build()
    return {"kind": kind, "title": f"{title}: starter (MAGIC)", "mei_text": _CORED_COIL_MEI, "mai_text": mai,
            "notes": f"Runs with workflow mome_fiel: 100 turns, 5 A, linear iron, lengths in mm. {notes}",
            "evaluate": {"stress_mids": [4], "inductance": [{"mid": 2, "amp": 5.0}]}}
