"""Entry point of the ELF MCP server."""
from __future__ import annotations

import sys

from .tools import mcp


def main() -> None:
    if "--selftest" in sys.argv:
        from .selftest import run_selftest

        run_selftest()
        return
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
