"""Offline check run by ``elf-mcp-server --selftest``; no product is loaded."""
from __future__ import annotations

import asyncio

from .tool_definitions import TOOL_CONTRACTS
from .tools import elf_check_contract, elf_detect, elf_inspect, mcp


def run_selftest() -> None:
    names = {tool.name for tool in asyncio.run(mcp.list_tools())}
    assert names == set(TOOL_CONTRACTS), names
    assert elf_detect()["product_binaries_bundled"] is False
    replies = elf_inspect([
        {"kind": "guide"},
        {"kind": "search", "query": "flux linkage", "source": "samples", "top_k": 3},
        {"kind": "search", "query": "flux linkage", "source": "help", "top_k": 3},
        {"kind": "mesh_route", "goal": "2D motor cross-section", "dimension": "2d"},
    ])["results"]
    assert all(row["ok"] and row["result"] for row in replies), replies
    assert elf_check_contract().data["gates"]
    print(f"ELF MCP server self-test: {len(names)} tools PASSED")
