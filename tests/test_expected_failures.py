"""Under mcp 2.x invalid input must reach the client as a ToolError, not be hidden."""
from __future__ import annotations

import asyncio

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from elf_mcp_server.runtime import _expected_failures_as_tool_errors
from elf_mcp_server.server import mcp


def test_wrapper_turns_expected_failures_into_tool_errors() -> None:
    def bad(value: int) -> int:
        raise ValueError("value must be positive")

    async def bad_async() -> None:
        raise FileNotFoundError("case file is missing")

    with pytest.raises(ToolError, match="value must be positive"):
        _expected_failures_as_tool_errors(bad)(1)
    with pytest.raises(ToolError, match="case file is missing"):
        asyncio.run(_expected_failures_as_tool_errors(bad_async)())


def test_wrapper_keeps_unexpected_errors_and_the_signature() -> None:
    def crash(value: int) -> int:
        raise RuntimeError("bug")

    wrapped = _expected_failures_as_tool_errors(crash)
    with pytest.raises(RuntimeError):
        wrapped(1)
    assert wrapped.__name__ == "crash" and wrapped.__wrapped__ is crash


def test_registered_product_tool_reports_a_missing_directory_to_the_client() -> None:
    tool = mcp._tool_manager.get_tool("elf_product_case_check")
    with pytest.raises(ToolError, match="case_directory"):
        tool.fn(case_directory="Z:/no/such/directory", case_name="case")
