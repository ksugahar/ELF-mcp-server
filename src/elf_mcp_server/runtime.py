"""Small MCP runtime core; the tools live in tools.py."""
from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError


SERVER_NAME = "elf-mcp-server"
SERVER_INSTRUCTIONS = (
    "Work with the ELF/MAGIC electromagnetic analysis product: look up public guidance and "
    "sample decks, build meshes, check inputs, run an installed product and read its results.\n"
    "Read the guide first, every session: elf_inspect(queries=[{\"kind\": \"guide\"}]) returns how "
    "to work here, the rules that cause silent errors, and an index of sections.\n"
    "Order: elf_detect, elf_inspect, write the deck with your own file tools (or describe the case "
    "neutrally and let elf_build_mesh write both files), elf_build_mesh, elf_check_case, "
    "elf_run_case, elf_read_results, elf_check_contract.\n"
    "elf_run_case needs explicit confirmation and writes result files into the case directory; "
    "workflow torque_sweep returns torque against rotor angle, workflow static force and inductance. "
    "Product binaries are never bundled and raw results stay local."
)


# mcp 2.x hides the text of unexpected exceptions from clients; invalid input and a missing case
# file are expected failures whose message the caller needs, so they are raised as ToolError.
_EXPECTED_FAILURES = (ValueError, FileNotFoundError, NotADirectoryError)


def _expected_failures_as_tool_errors(fn: Callable[..., Any]) -> Callable[..., Any]:
    if inspect.iscoroutinefunction(fn):

        @functools.wraps(fn)
        async def wrapped_async(*args: Any, **kwargs: Any) -> Any:
            try:
                return await fn(*args, **kwargs)
            except _EXPECTED_FAILURES as exc:
                raise ToolError(str(exc)) from exc

        return wrapped_async

    @functools.wraps(fn)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except _EXPECTED_FAILURES as exc:
            raise ToolError(str(exc)) from exc

    return wrapped


class ElfServer(MCPServer):
    """MCPServer whose tools report invalid input to the client instead of hiding it."""

    def tool(self, *args: Any, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        register = super().tool(*args, **kwargs)

        def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
            register(_expected_failures_as_tool_errors(fn))
            return fn

        return decorator


def create_runtime() -> MCPServer:
    return ElfServer(SERVER_NAME, instructions=SERVER_INSTRUCTIONS)


mcp = create_runtime()
