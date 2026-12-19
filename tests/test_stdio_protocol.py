from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from elf_mcp_server.tool_definitions import TOOL_CONTRACTS
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Implementation


async def _probe_stdio() -> dict:
    repo = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    source_root = repo / "src"
    if source_root.is_dir():
        env["PYTHONPATH"] = os.pathsep.join([str(source_root), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    params = StdioServerParameters(command=sys.executable, args=["-m", "elf_mcp_server.server"], cwd=str(repo), env=env)
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(
            read_stream,
            write_stream,
            client_info=Implementation(name="cae-lab-elf-probe", title="CAE Lab ELF Probe", version="2026.09"),
        ) as session:
            initialized = await session.initialize()
            tools = (await session.list_tools()).tools
            detected = await session.call_tool("elf_detect", {})
            inspected = await session.call_tool(
                "elf_inspect",
                {"queries": [{"kind": "guide"}, {"kind": "guide", "section": "case_description"}, {"kind": "nope"}]},
            )
            bad_dir = await session.call_tool(
                "elf_check_case", {"case_directory": "Z:/no/such/directory", "case_name": "case"}
            )
            contracts = await session.call_tool("elf_check_contract", {})
            detected_again = await session.call_tool("elf_detect", {})
            resources = await session.list_resources()
            templates = await session.list_resource_templates()
            read = await session.read_resource("elf://guide")
            prompts = await session.list_prompts()
            prompted = await session.get_prompt(
                "new_elf_analysis", {"geometry": "parallel-plate capacitor", "solver": "ELFIN"}
            )
            hints = ("read_only_hint", "destructive_hint", "idempotent_hint", "open_world_hint")
            return {
                "server_name": initialized.server_info.name,
                "instructions": initialized.instructions,
                "tool_names": {tool.name for tool in tools},
                "missing_titles": [tool.name for tool in tools if not tool.title],
                "missing_annotations": [
                    tool.name
                    for tool in tools
                    if tool.annotations is None or any(getattr(tool.annotations, hint) is None for hint in hints)
                ],
                "detect": json.loads(detected.content[0].text),
                "detect_again": json.loads(detected_again.content[0].text),
                "inspect": json.loads(inspected.content[0].text)["results"],
                "bad_dir_is_error": bool(bad_dir.is_error),
                "bad_dir_text": bad_dir.content[0].text,
                "contract_gates": json.loads(contracts.content[0].text)["data"]["gates"],
                "resources": [str(r.uri) for r in resources.resources],
                "templates": [t.uri_template for t in templates.resource_templates],
                "resource_read": read.contents[0].text,
                "prompt_names": [prompt.name for prompt in prompts.prompts],
                "prompt_text": prompted.messages[0].content.text,
            }


def test_stdio_initialize_list_and_safe_call_contract() -> None:
    result = asyncio.run(asyncio.wait_for(_probe_stdio(), timeout=60))
    assert result["server_name"] == "elf-mcp-server"
    assert "elf_inspect" in result["instructions"]
    assert result["tool_names"] == set(TOOL_CONTRACTS)
    assert result["missing_titles"] == [] and result["missing_annotations"] == []
    assert result["detect"]["product_binaries_bundled"] is False
    expected = {
        "connection_count": 1,
        "latest": {"name": "cae-lab-elf-probe", "title": "CAE Lab ELF Probe", "version": "2026.09"},
        "recent": [{"name": "cae-lab-elf-probe", "title": "CAE Lab ELF Probe", "version": "2026.09"}],
    }
    assert result["detect"]["client_connection"] == expected
    assert result["detect_again"]["client_connection"] == expected  # counted per connection, not per call
    guide, section, unknown = result["inspect"]
    assert guide["ok"] and "elf_detect" in guide["result"]
    assert section["ok"] and "elf.case-ir.v0" in section["result"]
    assert unknown["ok"] is False and "unknown kind" in unknown["error"]
    assert result["bad_dir_is_error"] is True
    assert "case_directory must be an existing directory" in result["bad_dir_text"]
    assert len(result["contract_gates"]) >= 25
    assert result["resources"] == ["elf://guide"]
    assert result["templates"] == ["elf://guide/{section}"]
    assert "case_description" in result["resource_read"]
    assert result["prompt_names"] == ["new_elf_analysis"]
    assert "ELFIN" in result["prompt_text"]
