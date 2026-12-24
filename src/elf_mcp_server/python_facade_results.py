"""RunResult payload and result-path parsing."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

import csv
import json
import os
import re

from .mag_reader import summarize_mag_file
from .python_facade_base import (
    _infer_motor_type,
)


def _safe_float(value: Any, fallback: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _try_json_loads(payload: Any) -> Any:
    if not isinstance(payload, str):
        return payload
    stripped = payload.strip()
    if not stripped:
        return {}
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        return payload


def _normalize_observable_key(key: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", key.strip().lower()).strip("_")
    aliases = {
        "torque": "torque_value",
        "torque_nm": "torque_value",
        "torque_z_nm": "torque_value",
        "moment_nm": "torque_value",
        "moment_z_nm": "torque_value",
        "mome_nm": "torque_value",
        "mome_z_nm": "torque_value",
        "average_torque_nm": "torque_value",
        "avg_torque_nm": "torque_value",
        "torque_ripple": "torque_ripple_value",
        "torque_ripple_percent": "torque_ripple_value",
        "cogging": "cogging_torque_value",
        "cogging_torque": "cogging_torque_value",
        "cogging_torque_nm": "cogging_torque_value",
        "flux": "flux_linkage_value",
        "flux_linkage": "flux_linkage_value",
        "flux_linkage_wb": "flux_linkage_value",
        "back_emf": "back_emf_constant_value",
        "back_emf_constant": "back_emf_constant_value",
        "back_emf_constant_v_per_krpm": "back_emf_constant_value",
        "bemf": "back_emf_constant_value",
        "ld": "ld_value_h",
        "ld_h": "ld_value_h",
        "l_d_h": "ld_value_h",
        "lq": "lq_value_h",
        "lq_h": "lq_value_h",
        "l_q_h": "lq_value_h",
        "loss": "loss_proxy_value",
        "loss_w": "loss_proxy_value",
        "loss_total_w": "loss_proxy_value",
        "total_loss": "loss_proxy_value",
        "total_loss_w": "loss_proxy_value",
        "loss_proxy": "loss_proxy_value",
        "copper_loss_w": "copper_loss_w",
        "iron_loss_w": "iron_loss_w",
        "magnet_loss_w": "magnet_loss_w",
        "rotor_loss_w": "rotor_loss_w",
        "inverter_loss_w": "inverter_loss_w",
        "mechanical_loss_w": "mechanical_loss_w",
        "mech_loss_w": "mechanical_loss_w",
        "efficiency": "efficiency_value",
        "efficiency_percent": "efficiency_value",
        "eta": "efficiency_value",
        "eta_percent": "efficiency_value",
        "cycle_efficiency": "cycle_efficiency_value",
        "case": "case_id",
        "case_id": "case_id",
        "id": "case_id",
        "point": "point_id",
        "point_id": "point_id",
        "operating_point": "point_id",
        "speed_rpm": "speed_rpm",
        "rotor_speed_rpm": "speed_rpm",
        "target_speed_rpm": "requested_speed_rpm",
        "requested_speed_rpm": "requested_speed_rpm",
        "command_speed_rpm": "requested_speed_rpm",
        "target_torque_nm": "requested_torque_nm",
        "requested_torque_nm": "requested_torque_nm",
        "command_torque_nm": "requested_torque_nm",
        "mechanical_power_w": "mechanical_power_w",
        "output_power_w": "mechanical_power_w",
        "shaft_power_w": "mechanical_power_w",
        "input_power_w": "input_power_w",
        "power_in_w": "input_power_w",
        "pin_w": "input_power_w",
        "electrical_input_power_w": "input_power_w",
        "force_x_n": "force_x_n",
        "force_y_n": "force_y_n",
        "force_z_n": "force_z_n",
        "force_x_n_per_m": "force_x_n_per_m",
        "force_y_n_per_m": "force_y_n_per_m",
        "force_z_n_per_m": "force_z_n_per_m",
        "radial_force_n_per_m": "radial_force_n_per_m",
        "force_unit": "force_unit",
        "force_units": "force_unit",
        "quantity_dimension": "quantity_dimension",
        "phase_current_a_peak": "phase_current_a_peak",
        "phase_current_a_rms": "phase_current_a_rms",
        "voltage_margin": "voltage_margin_value",
        "voltage_margin_v": "voltage_margin_value",
        "current_margin": "current_margin_value",
        "current_margin_a": "current_margin_value",
        "peak_temperature_c": "peak_temperature_c",
        "temperature_rise_c": "temperature_rise_c",
        "peak_stress_mpa": "peak_stress_mpa",
        "yield_margin": "yield_margin_proxy",
        "yield_margin_proxy": "yield_margin_proxy",
        "relative_order_separation": "relative_order_separation",
    }
    return aliases.get(cleaned, cleaned)


FORCE_PER_LENGTH_KEYS = (
    "force_x_n_per_m",
    "force_y_n_per_m",
    "force_z_n_per_m",
    "radial_force_n_per_m",
)

FORCE_TOTAL_KEYS = (
    "force_x_n",
    "force_y_n",
    "force_z_n",
)

RUN_RESULT_ALLOWED_KEYS = {
    "torque_value",
    "torque_ripple_value",
    "cogging_torque_value",
    "flux_linkage_value",
    "back_emf_constant_value",
    "ld_value_h",
    "lq_value_h",
    "ld_lq_value",
    "loss_proxy_value",
    "copper_loss_w",
    "iron_loss_w",
    "magnet_loss_w",
    "rotor_loss_w",
    "inverter_loss_w",
    "mechanical_loss_w",
    "efficiency_value",
    "cycle_efficiency_value",
    "case_id",
    "point_id",
    "speed_rpm",
    "requested_speed_rpm",
    "requested_torque_nm",
    "mechanical_power_w",
    "input_power_w",
    "force_x_n",
    "force_y_n",
    "force_z_n",
    "force_x_n_per_m",
    "force_y_n_per_m",
    "force_z_n_per_m",
    "radial_force_n_per_m",
    "force_unit",
    "quantity_dimension",
    "phase_current_a_peak",
    "phase_current_a_rms",
    "voltage_margin_value",
    "current_margin_value",
    "peak_temperature_c",
    "temperature_rise_c",
    "peak_stress_mpa",
    "yield_margin_proxy",
    "relative_order_separation",
    "field_probe_value",
    "convergence_status_value",
}


def _normalize_force_unit(value: Any) -> str:
    unit = str(value or "").strip().lower()
    unit = unit.replace(" ", "").replace("-", "_")
    unit = unit.replace("newtons", "n").replace("newton", "n")
    unit = unit.replace("per_meter", "per_m")
    return unit


def _force_metadata_checks(parsed: Mapping[str, Any], require_explicit: bool = False) -> dict[str, Any]:
    """Check whether normalized force rows keep dimensional meaning explicit."""

    per_length_keys = [key for key in FORCE_PER_LENGTH_KEYS if key in parsed]
    total_keys = [key for key in FORCE_TOTAL_KEYS if key in parsed]
    has_force_keys = bool(per_length_keys or total_keys)
    quantity_dimension = str(parsed.get("quantity_dimension") or "").strip().lower()
    force_unit = _normalize_force_unit(parsed.get("force_unit"))
    allowed_units = {
        "2d_per_length": {"n/m", "n_per_m"},
        "3d_total": {"n"},
    }
    issues = []
    if (require_explicit and has_force_keys) or quantity_dimension or force_unit:
        if not quantity_dimension:
            issues.append("missing quantity_dimension for force observable")
        elif quantity_dimension not in allowed_units:
            issues.append(f"unsupported quantity_dimension: {quantity_dimension}")
        if not force_unit:
            issues.append("missing force_unit for force observable")
        if quantity_dimension in allowed_units and force_unit and force_unit not in allowed_units[quantity_dimension]:
            issues.append(
                f"force_unit {force_unit} does not match quantity_dimension {quantity_dimension}"
            )
        if per_length_keys and quantity_dimension == "3d_total":
            issues.append("per-length force keys cannot be marked as 3d_total")
        if total_keys and quantity_dimension == "2d_per_length":
            issues.append("total-force keys cannot be marked as 2d_per_length")
        if per_length_keys and total_keys:
            issues.append("do not mix per-length and total-force keys in one observable row")

    return {
        "schema_version": "elf-python-force-unit-dimension-check/v1",
        "per_length_keys": per_length_keys,
        "total_force_keys": total_keys,
        "quantity_dimension": quantity_dimension or None,
        "force_unit": force_unit or None,
        "unit_dimension_consistent": not issues,
        "issues": issues,
        "allowed_quantity_dimensions": sorted(allowed_units),
    }


def parse_run_result_payload(
    payload: str | Mapping[str, Any],
    case_id: str = "",
    motor_type: str = "spm",
    requested_observables: Sequence[str] = (),
) -> dict[str, Any]:
    """Parse a public-safe normalized RunResult from JSON or key-value text."""
    data = _try_json_loads(payload)
    family = _infer_motor_type(motor_type, "spm")
    parsed: dict[str, Any] = {}
    warnings: list[str] = []
    generated_files: list[str] = []
    ignored_field_count = 0
    status = "PASS"
    resolved_case_id = case_id or "local_case"

    if isinstance(data, Mapping):
        resolved_case_id = str(data.get("case_id") or data.get("id") or resolved_case_id)
        status = str(data.get("status") or status).upper()
        raw_generated = data.get("generated_files", ())
        if isinstance(raw_generated, str):
            generated_files = [raw_generated]
        elif isinstance(raw_generated, Sequence):
            generated_files = [str(item) for item in raw_generated]
        raw_warnings = data.get("warnings", ())
        if isinstance(raw_warnings, str):
            warnings.append(raw_warnings)
        elif isinstance(raw_warnings, Sequence):
            warnings.extend(str(item) for item in raw_warnings)
        raw_observables = data.get("parsed_observables", data.get("observables", data))
        if isinstance(raw_observables, Mapping):
            for key, value in raw_observables.items():
                if key in {"schema_version", "case_id", "status", "generated_files", "warnings", "validation_labels"}:
                    continue
                norm_key = _normalize_observable_key(str(key))
                if norm_key not in RUN_RESULT_ALLOWED_KEYS:
                    ignored_field_count += 1
                    continue
                parsed[norm_key] = value
    else:
        text = str(data)
        for line in text.splitlines():
            if re.search(r"\b(warn|warning|failed|convergence)\b", line, re.IGNORECASE):
                warnings.append(line.strip())
            match = re.match(
                r"\s*([A-Za-z][A-Za-z0-9_ ./%+-]*)\s*[:=]\s*"
                r"([-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)",
                line,
            )
            if not match:
                continue
            key = _normalize_observable_key(match.group(1))
            if key not in RUN_RESULT_ALLOWED_KEYS:
                ignored_field_count += 1
                continue
            parsed[key] = _safe_float(match.group(2))

    if ignored_field_count:
        warnings.append(
            f"ignored {ignored_field_count} non-observable field(s) from local result payload"
        )

    if "ld_value_h" in parsed and "lq_value_h" in parsed:
        parsed["ld_lq_value"] = {
            "ld_h": _safe_float(parsed["ld_value_h"]),
            "lq_h": _safe_float(parsed["lq_value_h"]),
            "saliency_ratio": _safe_float(parsed["lq_value_h"]) / max(_safe_float(parsed["ld_value_h"]), 1.0e-18),
        }
    if "efficiency_value" in parsed and _safe_float(parsed["efficiency_value"]) > 1.0:
        parsed["efficiency_value"] = _safe_float(parsed["efficiency_value"]) / 100.0
    if "cycle_efficiency_value" in parsed and _safe_float(parsed["cycle_efficiency_value"]) > 1.0:
        parsed["cycle_efficiency_value"] = _safe_float(parsed["cycle_efficiency_value"]) / 100.0
    if warnings and status == "PASS":
        status = "WARN"

    requested = [str(item).strip().lower() for item in requested_observables if str(item).strip()]
    missing = []
    for observable in requested:
        expected_key = f"{observable}_value"
        if observable == "ld_lq":
            expected_key = "ld_lq_value"
        if observable == "force":
            if not any(key in parsed for key in FORCE_PER_LENGTH_KEYS + FORCE_TOTAL_KEYS):
                missing.append(observable)
            continue
        if observable == "loss_proxy":
            expected_key = "loss_proxy_value"
            if not any(
                key in parsed
                for key in (
                    "loss_proxy_value",
                    "copper_loss_w",
                    "iron_loss_w",
                    "magnet_loss_w",
                    "rotor_loss_w",
                    "inverter_loss_w",
                    "mechanical_loss_w",
                    "input_power_w",
                )
            ):
                missing.append(observable)
            continue
        if expected_key not in parsed:
            missing.append(observable)
    if missing:
        warnings.append("missing requested observables: " + ", ".join(missing))
        if status == "PASS":
            status = "WARN"
    force_metadata = _force_metadata_checks(parsed, require_explicit="force" in requested)
    if force_metadata["issues"]:
        warnings.extend(force_metadata["issues"])
        if status == "PASS":
            status = "WARN"

    return {
        "schema_version": "elf-python-run-result-parse/v1",
        "case_id": resolved_case_id,
        "motor_type": family,
        "status": status,
        "generated_files": generated_files,
        "parsed_observables": parsed,
        "warnings": warnings,
        "validation_labels": [
            "local_private_payload_normalized",
            "public_observable_contract_parser",
        ],
        "missing_requested_observables": missing,
        "force_metadata_checks": force_metadata,
        "public_boundary": (
            "Parsed normalized observables only. Raw product output text and "
            "private run directories remain user-local."
        ),
    }


_QUEUE_FILE = re.compile(r"\.run(?:-[0-9a-f]{12}|\.pending)\.json$")
RESULT_FILE_SUFFIXES = {".json", ".csv", ".txt", ".log", ".out", ".mah", ".maf", ".mag"}

RESULT_TEXT_MAX_BYTES = 2_000_000

RESULT_PATH_MAX_FILES = 100

RESULT_PATH_MAX_DIRECTORIES = 200

RESULT_PATH_ROOT_ENV = "ELF_MCP_RUN_ROOT"


def _is_number_like(value: Any) -> bool:
    try:
        float(str(value).strip())
        return True
    except (TypeError, ValueError):
        return False


def _coerce_result_scalar(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    stripped = value.strip()
    if not stripped:
        return ""
    if _is_number_like(stripped):
        return _safe_float(stripped)
    return stripped


def _split_result_table_lines(text: str, source_name: str) -> list[dict[str, Any]]:
    """Extract row dictionaries from simple CSV or whitespace result tables."""
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith(("#", "*", "//"))
    ]
    if not lines:
        return []

    if any("," in line for line in lines[:5]):
        rows = [row for row in csv.reader(lines) if row]
    else:
        rows = [re.split(r"\s+", line) for line in lines]
    rows = [[cell.strip() for cell in row] for row in rows if any(cell.strip() for cell in row)]
    if not rows:
        return []

    key_value_rows = []
    key_value_candidate = all(
        len(row) == 2 and re.search(r"[A-Za-z]", row[0]) and not _is_number_like(row[0])
        for row in rows
    )
    if key_value_candidate and rows[0][0].lower() in {"key", "name", "observable"}:
        rows_for_key_values = rows[1:]
    else:
        rows_for_key_values = rows
    if key_value_candidate:
        for row in rows_for_key_values:
            key_value_rows.append((row[0], row[1]))
    if key_value_rows:
        return [{key: _coerce_result_scalar(value) for key, value in key_value_rows}]

    header_index = -1
    for index, row in enumerate(rows[:10]):
        if len(row) >= 2 and any(re.search(r"[A-Za-z]", cell) for cell in row):
            header_index = index
            break
    if header_index < 0:
        return []

    headers = [cell or f"col_{index}" for index, cell in enumerate(rows[header_index])]
    parsed_rows = []
    for row_index, row in enumerate(rows[header_index + 1 :], start=1):
        if len(row) < 2:
            continue
        values = {}
        for col_index, header in enumerate(headers):
            if col_index >= len(row):
                continue
            value = row[col_index].strip()
            if not value:
                continue
            values[header] = _coerce_result_scalar(value)
        if values:
            values.setdefault("case_id", f"{Path(source_name).stem}_row_{row_index:03d}")
            parsed_rows.append(values)
    return parsed_rows


def _parse_run_result_text_records(text: str, source_name: str) -> list[Any]:
    data = _try_json_loads(text)
    if isinstance(data, Mapping):
        for key in ("results", "run_results", "cases", "rows"):
            nested = data.get(key)
            if isinstance(nested, Sequence) and not isinstance(nested, str):
                return list(nested)
        schema = str(data.get("schema_version", "")).strip().lower()
        if schema.startswith("elf-python-run-result") or "parsed_observables" in data:
            return [data]
        return []
    if isinstance(data, Sequence) and not isinstance(data, str):
        safe_records = [
            item
            for item in data
            if isinstance(item, Mapping)
            and (
                str(item.get("schema_version", "")).strip().lower().startswith("elf-python-run-result")
                or "parsed_observables" in item
            )
        ]
        return safe_records if len(safe_records) == len(data) else []
    table_rows = _split_result_table_lines(text, source_name)
    if table_rows:
        return table_rows
    return [text]


def _read_result_text(path: Path) -> tuple[str, str]:
    size = path.stat().st_size
    if size > RESULT_TEXT_MAX_BYTES:
        return "", f"{path.name}: skipped because file is larger than {RESULT_TEXT_MAX_BYTES} bytes"
    return path.read_text(encoding="utf-8", errors="replace"), ""


def _path_parse_failure(motor_type: str, warning: str) -> dict[str, Any]:
    return {
        "schema_version": "elf-python-run-result-path-parse/v1",
        "source_label": "run_path",
        "motor_type": _infer_motor_type(motor_type, "spm"),
        "status": "FAIL",
        "files_scanned": [],
        "parsed_results": [],
        "combined_observables": {},
        "warnings": [warning],
        "validation_labels": ["local_result_path_parse_denied"],
        "public_boundary": (
            "Local file parsing is disabled unless the server owner configures "
            f"{RESULT_PATH_ROOT_ENV}; paths outside that root are denied."
        ),
    }


def _resolve_allowed_run_path(run_path: str, motor_type: str) -> tuple[Path | None, dict[str, Any] | None]:
    root_text = os.environ.get(RESULT_PATH_ROOT_ENV, "").strip()
    if not root_text:
        return None, _path_parse_failure(
            motor_type,
            f"local path parsing is disabled; configure {RESULT_PATH_ROOT_ENV} before starting the server",
        )
    try:
        root = Path(root_text).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        return None, _path_parse_failure(
            motor_type,
            f"configured {RESULT_PATH_ROOT_ENV} is unavailable",
        )
    if not root.is_dir():
        return None, _path_parse_failure(
            motor_type,
            f"configured {RESULT_PATH_ROOT_ENV} is not a directory",
        )

    raw_path = Path(run_path).expanduser()
    candidate = raw_path if raw_path.is_absolute() else root / raw_path
    try:
        path = candidate.resolve(strict=False)
        path.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        return None, _path_parse_failure(
            motor_type,
            f"run_path is outside configured {RESULT_PATH_ROOT_ENV}",
        )
    return path, None


def parse_run_result_path(
    run_path: str,
    motor_type: str = "spm",
    requested_observables: Sequence[str] = (),
    max_files: int = 20,
) -> dict[str, Any]:
    """Parse files below the server-owner configured result root."""
    family = _infer_motor_type(motor_type, "spm")
    path, denied = _resolve_allowed_run_path(run_path, family)
    if denied is not None:
        return denied
    assert path is not None
    warnings: list[str] = []
    if not path.exists():
        return {
            "schema_version": "elf-python-run-result-path-parse/v1",
            "source_label": path.name or "run_path",
            "motor_type": family,
            "status": "FAIL",
            "files_scanned": [],
            "parsed_results": [],
            "combined_observables": {},
            "warnings": ["run_path does not exist"],
            "validation_labels": ["local_result_path_parse_failed"],
            "public_boundary": "No raw local path or product output text is returned.",
        }

    try:
        limit = min(max(int(max_files), 1), RESULT_PATH_MAX_FILES)
    except (TypeError, ValueError):
        limit = 20

    if path.is_file():
        candidates = [path]
    else:
        candidates = []
        directories_seen = 0
        for directory, directory_names, file_names in os.walk(path, followlinks=False):
            directories_seen += 1
            if directories_seen > RESULT_PATH_MAX_DIRECTORIES:
                warnings.append(
                    f"directory scan stopped at {RESULT_PATH_MAX_DIRECTORIES} directories"
                )
                break
            directory_names.sort()
            file_names.sort()
            for file_name in file_names:
                item = (Path(directory) / file_name).resolve(strict=False)
                try:
                    item.relative_to(path)
                except ValueError:
                    continue
                if _QUEUE_FILE.search(file_name):  # replies of queued elf_run_case calls, not solver results
                    continue
                if item.is_file() and item.suffix.lower() in RESULT_FILE_SUFFIXES:
                    candidates.append(item)
                    if len(candidates) >= limit:
                        break
            if len(candidates) >= limit:
                break
    candidates = candidates[:limit]

    parsed_results: list[dict[str, Any]] = []
    mag_results: list[dict[str, Any]] = []
    files_scanned: list[str] = []
    for candidate in candidates:
        files_scanned.append(candidate.name)
        if candidate.suffix.lower() == ".mag":
            summary = summarize_mag_file(candidate)
            warnings.extend(f"{candidate.name}: {w}" for w in summary["warnings"])
            mag_results.append(summary)
            continue
        text, warning = _read_result_text(candidate)
        if warning:
            warnings.append(warning)
            continue
        records = _parse_run_result_text_records(text, candidate.name)
        if (
            not records
            and candidate.suffix.lower() == ".json"
            and _try_json_loads(text) is not None
        ):
            warnings.append(
                f"{candidate.name}: ignored JSON file without RunResult schema or result container"
            )
            continue
        for index, record in enumerate(records, start=1):
            parsed = parse_run_result_payload(
                record,
                case_id=f"{candidate.stem}_{index:03d}",
                motor_type=family,
                requested_observables=requested_observables,
            )
            parsed["source_file"] = candidate.name
            for warning in parsed.get("warnings", []):
                warnings.append(f"{candidate.name}: {warning}")
            parsed_results.append(parsed)

    combined_observables: dict[str, Any] = {}
    for parsed in parsed_results:
        for key, value in parsed.get("parsed_observables", {}).items():
            combined_observables.setdefault(key, value)

    if any(result["status"] == "FAIL" for result in parsed_results):
        status = "FAIL"
    elif warnings or any(result["status"] == "WARN" for result in parsed_results):
        status = "WARN"
    elif parsed_results or any(m["steps"] for m in mag_results):
        status = "PASS"
    else:
        status = "WARN"
        warnings.append("no parseable result records found")

    return {
        "schema_version": "elf-python-run-result-path-parse/v1",
        "source_label": path.name or "run_path",
        "motor_type": family,
        "status": status,
        "files_scanned": files_scanned,
        "parsed_results": parsed_results,
        "combined_observables": combined_observables,
        "mag_results": mag_results,
        "warnings": warnings,
        "validation_labels": [
            "local_result_files_scanned",
            "raw_output_text_withheld",
            "public_observable_contract_parser",
        ],
        "public_boundary": (
            "The parser reads user-local files but returns only normalized "
            "observables, file basenames, and warnings. Raw paths and raw "
            "product output text stay local."
        ),
    }
