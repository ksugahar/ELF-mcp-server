"""Loading, lookup, search and routing of the public sample decks."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
import json
import re
from typing import Any
from .guards import bounded_int

from .sample_decks_data import (
    ENHANCED_OBSERVABLE_CONTRACT_FAMILIES,
    ENHANCED_OBSERVABLE_CONTRACT_LABEL,
    FAMILY_META,
    QUALITY_LABELS,
    REPRESENTATIVE_CASES,
    ROOT,
    SAMPLE_ROUTE_RULES,
    VALIDATION_LEVEL_DESCRIPTIONS,
)


@dataclass(frozen=True)
class SampleDeck:
    path: str
    family: str
    case: str
    ext: str
    char_count: int
    text: str


def _sample_root():
    return resources.files("elf_mcp_server").joinpath(ROOT)


@lru_cache(maxsize=1)
def load_validated_manifest() -> dict[str, Any]:
    """Load the public validation manifest for sample deck families."""
    path = _sample_root().joinpath("VALIDATED_MANIFEST.json")
    return json.loads(path.read_text(encoding="ascii"))


@lru_cache(maxsize=1)
def load_publication_batches() -> dict[str, Any]:
    """Load the public 100-case publication checkpoint manifest."""
    path = _sample_root().joinpath("PUBLICATION_BATCHES.json")
    return json.loads(path.read_text(encoding="ascii"))


def _validation_counts(families: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    counts: dict[str, dict[str, Any]] = {}
    for entry in families.values():
        level = entry.get("validation_level") or "unknown"
        bucket = counts.setdefault(
            level,
            {
                "families": 0,
                "cases": 0,
                "input_files": 0,
                "description": VALIDATION_LEVEL_DESCRIPTIONS.get(level, ""),
            },
        )
        bucket["families"] += 1
        bucket["cases"] += int(entry.get("cases", 0))
        bucket["input_files"] += int(entry.get("input_files", 0))
    return counts


def validation_level_counts() -> dict[str, dict[str, Any]]:
    """Return validation-level counts for all public sample families."""
    families = load_validated_manifest().get("families", {})
    return _validation_counts(families)


def build_publication_batch_summary() -> dict[str, Any]:
    """Return public-safe 100-case checkpoint metadata."""
    batches = load_publication_batches()
    return {
        "checkpoint_size": int(batches.get("checkpoint_size", 0)),
        "total_cases": int(batches.get("total_cases", 0)),
        "total_batches": int(batches.get("total_batches", 0)),
        "full_100_case_batches": int(batches.get("full_100_case_batches", 0)),
        "remainder_cases": int(batches.get("remainder_cases", 0)),
        "next_checkpoint_cases": int(batches.get("next_checkpoint_cases", 0)),
        "additional_cases_needed_for_next_100_case_checkpoint": int(
            batches.get("additional_cases_needed_for_next_100_case_checkpoint", 0)
        ),
        "batches": [
            {
                "batch_id": batch.get("batch_id", ""),
                "batch_kind": batch.get("batch_kind", ""),
                "status": batch.get("status", ""),
                "case_count": int(batch.get("case_count", 0)),
                "case_start": int(batch.get("case_start", 0)),
                "case_end": int(batch.get("case_end", 0)),
                "validation_level_counts": dict(batch.get("validation_level_counts", {})),
            }
            for batch in batches.get("batches", [])
        ],
    }


def get_family_validation(family: str) -> dict[str, Any]:
    """Return public validation metadata for one sample family."""
    entry = load_validated_manifest().get("families", {}).get(family)
    if entry is None:
        return {
            "family": family,
            "validation": "unknown",
            "validation_level": "unknown",
            "validation_scope": "No public validation manifest entry found.",
            "checks": [],
            "cases": 0,
            "input_files": 0,
        }
    return {
        "family": family,
        "validation": entry.get("validation", ""),
        "validation_level": entry.get("validation_level", ""),
        "validation_scope": entry.get("validation_scope", ""),
        "checks": list(entry.get("checks", [])),
        "cases": int(entry.get("cases", 0)),
        "input_files": int(entry.get("input_files", 0)),
        "validated_on": entry.get("validated_on", ""),
    }


def quality_label_for_level(level: str) -> dict[str, str]:
    """Return public quality label metadata for a validation level."""
    return QUALITY_LABELS.get(
        level,
        {
            "label": "unlabeled",
            "display": "Unlabeled",
            "meaning": "No public quality label is defined for this validation level.",
            "recommended_use": "Inspect validation metadata before reuse.",
        },
    )


def family_has_observable_contract(family: str) -> bool:
    """Return whether a family belongs to the 410-case observable-contract set."""
    return family in ENHANCED_OBSERVABLE_CONTRACT_FAMILIES


def quality_label_for_family(family: str) -> dict[str, str]:
    """Return public quality label metadata for one sample family."""
    validation = get_family_validation(family)
    if (
        validation.get("validation_level") == "ngsolve_proxy_energy"
        and family_has_observable_contract(family)
    ):
        return dict(ENHANCED_OBSERVABLE_CONTRACT_LABEL)
    return quality_label_for_level(validation["validation_level"])


def _sample_cases() -> list[dict[str, Any]]:
    decks = load_sample_decks()
    cases = []
    for mai in sorted((deck for deck in decks.values() if deck.ext == "mai"), key=lambda d: d.path):
        meg_path = f"{mai.path.rsplit('.', 1)[0]}.meg"
        meg = decks.get(meg_path)
        cases.append(
            {
                "family": mai.family,
                "case": mai.case,
                "mai_path": mai.path,
                "meg_path": meg_path,
                "mai_text": mai.text,
                "meg_text": meg.text if meg else "",
            }
        )
    return cases


def _walk_files(node, prefix: str = "") -> list[tuple[str, Any]]:
    files: list[tuple[str, Any]] = []
    for child in sorted(node.iterdir(), key=lambda p: p.name):
        rel = f"{prefix}/{child.name}" if prefix else child.name
        if child.is_dir():
            files.extend(_walk_files(child, rel))
        elif child.is_file() and child.name.lower().endswith((".mai", ".meg")):
            files.append((rel.replace("\\", "/"), child))
    return files


def _walk_public_files(node, prefix: str = "") -> list[tuple[str, Any]]:
    files: list[tuple[str, Any]] = []
    for child in sorted(node.iterdir(), key=lambda p: p.name):
        rel = f"{prefix}/{child.name}" if prefix else child.name
        if child.is_dir():
            files.extend(_walk_public_files(child, rel))
        elif child.is_file():
            files.append((rel.replace("\\", "/"), child))
    return files


@lru_cache(maxsize=1)
def load_sample_decks() -> dict[str, SampleDeck]:
    """Load bundled public sample decks once and cache them."""
    decks: dict[str, SampleDeck] = {}
    root = _sample_root()
    for rel_path, file_ref in _walk_files(root):
        text = file_ref.read_text(encoding="ascii")
        parts = rel_path.split("/")
        family = "/".join(parts[:-2]) if len(parts) >= 3 else ""
        case = parts[-2] if len(parts) >= 2 else ""
        ext = parts[-1].rsplit(".", 1)[-1].lower()
        decks[rel_path] = SampleDeck(
            path=rel_path,
            family=family,
            case=case,
            ext=ext,
            char_count=len(text),
            text=text,
        )
    return decks


def list_sample_decks(family: str | None = None, case: str | None = None, ext: str | None = None) -> list[dict[str, Any]]:
    """List public sample input decks, optionally filtered."""
    decks = load_sample_decks()
    e = ext.lower().lstrip(".") if ext else None
    out = []
    for deck in decks.values():
        if family and family not in deck.family:
            continue
        if case and case != deck.case:
            continue
        if e and e != deck.ext:
            continue
        out.append(
            {
                "path": deck.path,
                "family": deck.family,
                "case": deck.case,
                "ext": deck.ext,
                "char_count": deck.char_count,
            }
        )
    return sorted(out, key=lambda d: d["path"])


def search_sample_decks(query: str, top_k: int = 10, ext: str | None = None) -> list[dict[str, Any]]:
    """Substring-search public sample deck text and paths."""
    top_k = bounded_int(top_k, name="top_k", minimum=1, maximum=100)
    keywords = [k.strip() for k in query.split() if k.strip()]
    if not keywords:
        return []
    e = ext.lower().lstrip(".") if ext else None
    hits = []
    for deck in load_sample_decks().values():
        if e and deck.ext != e:
            continue
        meta = _family_meta(deck.family)
        haystack = "\n".join(
            [
                deck.path,
                deck.family,
                meta["title"],
                " ".join(meta["tags"]),
                meta["hint"],
                deck.text,
            ]
        )
        lower = haystack.lower()
        scores = [lower.count(kw.lower()) for kw in keywords]
        if not all(score > 0 for score in scores):
            continue
        first = lower.find(keywords[0].lower())
        start = max(0, first - 80)
        end = min(len(haystack), first + 220)
        snippet = haystack[start:end].replace("\n", " | ").strip()
        if start > 0:
            snippet = "..." + snippet
        if end < len(haystack):
            snippet += "..."
        hits.append(
            {
                "path": deck.path,
                "family": deck.family,
                "case": deck.case,
                "ext": deck.ext,
                "score": sum(scores),
                "snippet": snippet,
            }
        )
    hits.sort(key=lambda h: (-h["score"], h["path"]))
    return hits[:top_k]


def _route_score(goal_l: str, words: set[str], rule: dict[str, Any]) -> int:
    score = 0
    for term in rule["terms"]:
        term_l = term.lower()
        if " " in term_l or "-" in term_l or "/" in term_l:
            if term_l in goal_l:
                score += 4
        elif term_l in words:
            score += 3
        elif len(term_l) > 3 and term_l in goal_l:
            score += 1
    return score


def route_sample_decks(goal: str, limit: int = 5) -> list[dict[str, Any]]:
    """Route a natural-language goal to sample families and follow-up calls."""
    limit = bounded_int(limit, name="limit", minimum=1, maximum=12)
    goal_l = goal.lower()
    words = set(re.findall(r"[a-z0-9]+", goal_l))
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for index, rule in enumerate(SAMPLE_ROUTE_RULES):
        score = _route_score(goal_l, words, rule)
        if score > 0:
            scored.append((score, index, rule))
    if not scored:
        scored = [(1, index, rule) for index, rule in enumerate(SAMPLE_ROUTE_RULES[-1:])]
    scored.sort(key=lambda item: (-item[0], item[1]))

    routes: list[dict[str, Any]] = []
    max_routes = max(1, min(limit, 12))
    for score, _index, rule in scored[:max_routes]:
        family = rule["family"]
        meta = _family_meta(family)
        validation = get_family_validation(family)
        quality = quality_label_for_family(family)
        examples = representative_paths_for_family(family, limit=3)
        routes.append(
            {
                "score": score,
                "intent": rule["intent"],
                "family": family,
                "title": meta["title"],
                "tags": list(meta["tags"]),
                "validation_level": validation["validation_level"],
                "validation_scope": validation["validation_scope"],
                "quality_label": quality["label"],
                "quality_display": quality["display"],
                "why": rule["why"],
                "query": rule["query"],
                "recipe": rule["recipe"],
                "representative_decks": examples,
                "next_calls": [
                    f'elf_sample_decks_validation(family="{family.rsplit("/", 1)[-1]}")',
                    f'elf_sample_decks_playbook(limit=10, family="{family.rsplit("/", 1)[-1]}")',
                    f'elf_sample_decks_search("{rule["query"]}", ext="mai")',
                    f'elf_recipe_get("{rule["recipe"]}")',
                ],
            }
        )
    return routes


def format_sample_deck_routes(routes: list[dict[str, Any]], goal: str) -> str:
    """Format goal-to-sample routes for MCP clients."""
    if not routes:
        return f"No sample-deck route found for '{goal}'. Try elf_sample_decks_search(goal, ext='mai')."
    lines = [
        f"# Sample-deck route for: {goal}",
        "",
        "Use the first route as the default seed, then inspect the playbook card and open one representative `.mai` deck.",
        "",
    ]
    for i, route in enumerate(routes, 1):
        lines.append(f"## {i}. {route['intent']}  (score={route['score']})")
        lines.append(f"- family: `{route['family']}`")
        lines.append(f"- title: {route['title']}")
        if route.get("validation_level"):
            lines.append(
                f"- validation: `{route['validation_level']}` - "
                f"{route.get('validation_scope', '')}"
            )
        if route.get("quality_label"):
            lines.append(
                f"- quality: `{route['quality_label']}` ({route.get('quality_display', '')})"
            )
        lines.append(f"- why: {route['why']}")
        lines.append(f"- tags: {', '.join(route['tags'][:10])}")
        lines.append("- next calls:")
        lines.extend(f"  - `{call}`" for call in route["next_calls"])
        if route["representative_decks"]:
            lines.append("- representative decks:")
            lines.extend(f"  - `{path}`" for path in route["representative_decks"])
        lines.append("")
    return "\n".join(lines).rstrip()


def get_sample_deck(rel_path: str, max_chars: int = 60000) -> dict[str, Any]:
    """Get full text of a public sample .mai/.meg deck."""
    max_chars = bounded_int(max_chars, name="max_chars", minimum=256, maximum=60_000)
    decks = load_sample_decks()
    deck = decks.get(rel_path)
    if deck is None and rel_path.startswith("motor/"):
        deck = decks.get(f"application/{rel_path}")
    if deck is None:
        candidates = [p for p in decks if p.endswith("/" + rel_path) or p == rel_path]
        if len(candidates) == 1:
            deck = decks[candidates[0]]
        else:
            return {
                "path": rel_path,
                "error": f"not found (try one of: {candidates[:5]})" if candidates
                else "not found in public sample decks",
            }
    text = deck.text
    truncated = len(text) > max_chars
    if truncated:
        text = text[:max_chars] + f"\n\n[... truncated, full length: {deck.char_count} chars]"
    return {
        "path": deck.path,
        "family": deck.family,
        "case": deck.case,
        "ext": deck.ext,
        "text": text,
        "char_count": deck.char_count,
        "truncated": truncated,
    }


def _uniq(items: list[str]) -> list[str]:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            out.append(item)
            seen.add(item)
    return out


def _family_meta(family: str) -> dict[str, Any]:
    return FAMILY_META.get(
        family,
        {
            "title": family.rsplit("/", 1)[-1] if family else "sample deck",
            "tags": ("sample-deck",),
            "hint": "Use as a public ELF/MAGIC input deck for a local ELF installation.",
        },
    )


def representative_paths_for_family(family: str, limit: int = 3) -> list[str]:
    """Return curated representative .mai paths for a family, with fallback."""
    paths = [
        f"{entry['family']}/{entry['case']}/{entry['case']}.mai"
        for entry in REPRESENTATIVE_CASES
        if entry["family"] == family
    ]
    if not paths:
        paths = [d["path"] for d in list_sample_decks(family=family, ext="mai")]
    return paths[: max(0, limit)]
