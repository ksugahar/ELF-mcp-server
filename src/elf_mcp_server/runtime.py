"""Small MCP runtime core; domain handlers live in separate modules."""
from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError


SERVER_NAME = "elf-mcp-server"
SERVER_TITLE = "ELF MCP Server"
SERVER_INSTRUCTIONS = (
    "This public server provides documentation, input contracts, and guarded execution of a "
    "user-local product DLL through Python ctypes. Start with elf_overview; call "
    "elf_product_detect and elf_product_case_check before elf_product_run. Product binaries "
    "are never bundled, execution requires explicit confirmation, and raw result files stay local."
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
