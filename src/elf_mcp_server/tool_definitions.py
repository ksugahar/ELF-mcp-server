"""Explicit safety contracts for every public tool."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolContract:
    name: str
    title: str
    read_only: bool
    destructive: bool
    idempotent: bool
    open_world: bool


TOOL_CONTRACTS = {
    contract.name: contract
    for contract in (
        # name, title, read_only, destructive, idempotent, open_world
        ToolContract("elf_detect", "Detect ELF product", True, False, True, True),
        ToolContract("elf_inspect", "Inspect guide and public decks", True, False, True, False),
        ToolContract("elf_check_case", "Check case before a run", True, False, True, True),
        ToolContract("elf_build_mesh", "Build .meg mesh", False, True, False, True),
        ToolContract("elf_run_case", "Run ELF product", False, True, False, True),
        ToolContract("elf_read_results", "Read run results", True, False, True, True),
        ToolContract("elf_check_contract", "Check result contract", True, False, True, False),
    )
}
