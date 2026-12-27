"""Access public Python-facade summaries through the legacy API.

Vendor wrappers, configuration files, error tables, and binaries are not
bundled or redistributed.

Functions:
    load_python_dump()              -> dict[str, dict]
    list_python_files(ext=None)     -> list of file metadata
    search_python(query, top_k=10)  -> ranked snippets
    get_python_file(rel_path, ...)  -> full text
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from .guards import bounded_int
from .search_terms import rank, snippet
from .public_corpus import PYTHON


@lru_cache(maxsize=1)
def load_python_dump() -> dict[str, dict[str, Any]]:
    return PYTHON


def list_python_files(ext: str | None = None) -> list[dict[str, Any]]:
    dump = load_python_dump()
    out = []
    for path, meta in sorted(dump.items()):
        if ext and meta.get("ext", "") != ext.lower().lstrip("."):
            continue
        out.append({
            "path": path,
            "ext": meta.get("ext", ""),
            "char_count": meta.get("char_count", 0),
        })
    return out


def search_python(query: str, top_k: int = 10, ext: str | None = None) -> list[dict[str, Any]]:
    top_k = bounded_int(top_k, name="top_k", minimum=1, maximum=100)
    dump = load_python_dump()
    rows = [
        (path, path.lower(), meta.get("text", "").lower())
        for path, meta in dump.items()
        if (not ext or meta.get("ext", "") == ext.lower().lstrip("."))
    ]
    hits = [
        {
            "path": hit.key,
            "ext": dump[hit.key].get("ext", ""),
            "score": hit.score,
            "missing": list(hit.missing),
            "snippet": snippet(dump[hit.key].get("text", ""), 0, " | "),
        }
        for hit in rank(query, rows)
    ]
    return hits[:top_k]


def get_python_file(rel_path: str, max_chars: int = 30000) -> dict[str, Any]:
    max_chars = bounded_int(max_chars, name="max_chars", minimum=256, maximum=60_000)
    dump = load_python_dump()
    meta = dump.get(rel_path)
    if not meta:
        candidates = [p for p in dump if p.endswith(rel_path) or rel_path in p]
        if len(candidates) == 1:
            rel_path = candidates[0]
            meta = dump[rel_path]
        else:
            return {
                "path": rel_path,
                "error": f"not found (similar: {candidates[:5]})" if candidates
                         else "not found in the public facade corpus (use elf_inspect (search, source python))",
            }
    text = meta.get("text", "")
    truncated = len(text) > max_chars
    if truncated:
        text = text[:max_chars] + f"\n\n[... truncated, full length: {meta.get('char_count', 0)} chars]"
    return {
        "path": rel_path,
        "ext": meta.get("ext", ""),
        "text": text,
        "char_count": meta.get("char_count", 0),
        "truncated": truncated,
    }
