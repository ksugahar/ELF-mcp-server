"""Read the definition files of the user's installed ELF product (``<home>/bin/*.def``).

Nothing from these files is bundled with the package: they are read from the local
installation at call time, the same way the solver DLLs are found.

- ``ELFERR.def`` / ``MESERR.def``: solver and mesher messages. ``@<code> <n>`` starts an entry;
  ``E1``/``E2``... are English lines, ``J1``/``J2``... Japanese. ``%`` and ``&`` are placeholders
  for element and material ids.
- ``MaiEdit3.def``: the input-editor catalog. ``[MAGIC Blocks]``/``[ELFIN Blocks]``/``[BEAM Blocks]``
  list the cards each ``SOL`` block accepts; ``[Part Types]`` names the part types and the property
  groups (``[Properties]``) that apply; ``[Part-Elem Relation]`` lists the element types of a part
  type; ``[Part-Switch Relation]`` the post-solution blocks a part type supports.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

_ENCODINGS = ("utf-8", "cp932")
_MESSAGE_FILES = {"solver": "ELFERR.def", "mesh": "MESERR.def"}


def _bin_dir(product_home: str = "") -> Path:
    from .product_runner import _find_home

    home, _ = _find_home(product_home)
    if home is None:
        raise ValueError("no ELF installation found; set ELF600_HOME or pass product_home")
    path = home / "bin"
    if not path.is_dir():
        raise ValueError("the ELF installation has no bin folder")
    return path


def _read(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in _ENCODINGS:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("cp932", errors="replace")


@lru_cache(maxsize=8)
def _messages(path_text: str, mtime_ns: int) -> dict[int, list[dict[str, list[str]]]]:
    """Code -> variants; a code can appear more than once (magnetic and dielectric wording)."""
    entries: dict[int, list[dict[str, list[str]]]] = {}
    current: dict[str, list[str]] | None = None
    for line in _read(Path(path_text)).splitlines():
        if line.startswith("@"):
            head = line[1:].split()
            current = None
            if head and head[0].isdigit():
                current = {"en": [], "ja": []}
                entries.setdefault(int(head[0]), []).append(current)
            continue
        if current is None or len(line) < 3 or not line[1].isdigit():
            continue
        if line[0] == "E":
            current["en"].append(line[3:].strip())
        elif line[0] == "J":
            current["ja"].append(line[3:].strip())
    return entries


def lookup_message(code: int, source: str = "solver", product_home: str = "") -> dict[str, Any]:
    """Return the English and Japanese text of a solver (ELF-W/ELF-Q) or mesher message."""
    if source not in _MESSAGE_FILES:
        raise ValueError(f"source must be one of {sorted(_MESSAGE_FILES)}")
    path = _bin_dir(product_home) / _MESSAGE_FILES[source]
    if not path.is_file():
        raise ValueError(f"{path.name} is not in the installation")
    entries = _messages(str(path), path.stat().st_mtime_ns)
    variants = entries.get(int(code))
    if not variants:
        raise ValueError(f"message {code} is not in {path.name} ({len(entries)} codes)")
    return {
        "code": int(code),
        "source": source,
        "file": path.name,
        "variants": [{"english": " ".join(v["en"]), "japanese": "".join(v["ja"])} for v in variants],
        "placeholders": {"%": "a number the product fills in (element id, part id or word position)", "&": "material id (MID)"},
    }


def _sections(text: str) -> dict[str, list[tuple[str, str]]]:
    sections: dict[str, list[tuple[str, str]]] = {}
    name = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1]
            sections.setdefault(name, [])
            continue
        if "=" in line and name:
            key, value = line.split("=", 1)
            sections[name].append((key.strip(), value.strip()))
    return sections


@lru_cache(maxsize=4)
def _catalog(path_text: str, mtime_ns: int) -> dict[str, Any]:
    sections = _sections(_read(Path(path_text)))
    blocks = {
        solver: {key: value.split() for key, value in sections.get(f"{solver} Blocks", [])}
        for solver in ("MAGIC", "ELFIN", "BEAM")
    }
    properties = {}
    for key, value in sections.get("Properties", []):
        cells = [c.strip() for c in value.split(",")]
        if len(cells) >= 3:
            properties[key] = {"label": cells[1], "cards": cells[2].split()}
    part_types = {}
    for key, value in sections.get("Part Types", []):
        cells = [c.strip() for c in value.split(",")]
        groups = cells[1].split() if len(cells) > 1 else []
        part_types[key] = {
            "label": cells[0],
            "required_property_groups": [g for g in groups if not g.startswith("*")],
            "optional_property_groups": [g[1:] for g in groups if g.startswith("*")],
        }
    return {
        "blocks": blocks,
        "properties": properties,
        "part_types": part_types,
        "part_elements": {k: v.split() for k, v in sections.get("Part-Elem Relation", [])},
        "part_post_blocks": {k: v.split() for k, v in sections.get("Part-Switch Relation", [])},
        "ranges": dict(sections.get("Ranges", [])),
        "editor_defaults": dict(sections.get("General", [])),
    }


def _full_catalog(product_home: str = "") -> dict[str, Any]:
    path = _bin_dir(product_home) / "MaiEdit3.def"
    if not path.is_file():
        raise ValueError("MaiEdit3.def is not in the installation")
    return {"file": path.name, **_catalog(str(path), path.stat().st_mtime_ns)}


def input_catalog(
    product_home: str = "", *, solver: str = "", block: str = "", part_type: str = ""
) -> dict[str, Any]:
    """The input-card catalog of the installed product (from ``MaiEdit3.def``).

    With no filter only an index is returned (solvers, block names, part types with labels).
    ``block`` (with ``solver``, default MAGIC) returns the cards of one SOL block;
    ``part_type`` (e.g. ``MCL``) returns its property groups with their cards, element types
    and post-solution blocks.
    """
    full = _full_catalog(product_home)
    if not (solver or block or part_type):
        return {
            "file": full["file"],
            "blocks": {name: sorted(cards) for name, cards in full["blocks"].items()},
            "part_types": {key: value["label"] for key, value in full["part_types"].items()},
            "editor_defaults": full["editor_defaults"],
            "next": 'filter with {"solver", "block"} or {"part_type"}',
        }
    result: dict[str, Any] = {"file": full["file"]}
    if solver or block:
        name = (solver or "MAGIC").upper()
        blocks = full["blocks"].get(name)
        if blocks is None:
            raise ValueError(f"solver must be one of {sorted(full['blocks'])}")
        if block:
            key = block.upper()
            if key not in blocks:
                raise ValueError(f"{name} has no block {key}; blocks: {sorted(blocks)}")
            result["blocks"] = {name: {key: blocks[key]}}
        else:
            result["blocks"] = {name: blocks}
    if part_type:
        key = part_type.upper()
        info = full["part_types"].get(key)
        if info is None:
            raise ValueError(f"unknown part type {key}; part types: {sorted(full['part_types'])}")
        groups = info["required_property_groups"] + info["optional_property_groups"]
        result["part_type"] = {
            "code": key,
            **info,
            "property_groups": {g: full["properties"][g] for g in groups if g in full["properties"]},
            "element_types": full["part_elements"].get(key, []),
            "post_blocks": full["part_post_blocks"].get(key, []),
        }
    return result



def check_cards(mai_text: str, solver: str = "MAGIC", product_home: str = "") -> dict[str, Any]:
    """Check that every card of every block in a ``.mai`` is one the installed product accepts there.

    A block starts with ``PRE`` or ``SOL <name>`` and ends with ``END``. Cards are the first word
    of an indented line. Blocks the catalog does not list are reported, not judged.
    """
    catalog = _full_catalog(product_home)
    blocks = catalog["blocks"].get(solver.upper(), {})
    problems: list[dict[str, Any]] = []
    unknown_blocks: list[str] = []
    checked = 0
    block = ""
    for number, raw in enumerate(mai_text.splitlines(), start=1):
        if not raw.strip() or raw.lstrip().startswith(("*", "!", "#")):
            continue
        words = raw.split()
        head = words[0].upper()
        if not raw[:1].isspace():
            if head == "PRE":
                block = "PRE"
            elif head == "SOL" and len(words) > 1:
                block = words[1].upper()
                if block not in blocks:
                    unknown_blocks.append(block)
            elif head == "END":
                block = ""
            continue
        if not block or block not in blocks:
            continue
        checked += 1
        allowed = set(blocks[block]) | (set(blocks.get("PRE*", ())) if block == "PRE" else set())
        if head not in allowed:
            problems.append({"line": number, "block": block, "card": head})
    return {
        "status": "fail" if problems else "pass",
        "solver": solver.upper(),
        "catalog_file": catalog["file"],
        "cards_checked": checked,
        "cards_not_allowed": problems,
        "blocks_not_in_catalog": sorted(set(unknown_blocks)),
    }
