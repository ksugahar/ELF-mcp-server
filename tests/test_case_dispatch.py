from __future__ import annotations

import asyncio

from elf_mcp_server.case_dispatch import CASE_TOOL_NAMES
from elf_mcp_server.handlers import mcp
from elf_mcp_server.tool_definitions import TOOL_CONTRACTS


def test_case_catalog_and_dispatch_errors(monkeypatch):
    tools = {tool.name: tool for tool in mcp._tool_manager.list_tools()}
    list_cases = tools["elf_case_list"].fn
    run_case = tools["elf_case_check"].fn
    listing = list_cases()
    assert "legacy_tools_listed" not in listing
    assert listing["total_cases"] == len(CASE_TOOL_NAMES)
    assert not set(CASE_TOOL_NAMES) & set(tools)
    assert all("legacy_tool" not in case for case in listing["cases"])
    assert "elf_contract_gate" not in CASE_TOOL_NAMES
    assert all(TOOL_CONTRACTS[name].read_only for name in CASE_TOOL_NAMES)

    missing = asyncio.run(run_case("not-a-case"))
    assert missing == {
        "ok": False,
        "case_id": "not-a-case",
        "result": None,
        "error": {
            "code": "unknown_case_id",
            "message": "Call elf_case_list() to see available case IDs.",
        },
    }
    old_name = asyncio.run(run_case("elf_python_motor_mtpa_search_plan"))
    assert old_name["error"]["code"] == "unknown_case_id"
    invalid = asyncio.run(run_case("meg_generation_plan", {"bogus": 1}))
    assert set(invalid) == set(missing)
    assert invalid["case_id"] == "meg_generation_plan"
    assert invalid["error"] == {"code": "invalid_inputs", "message": "Unexpected inputs: bogus"}


def test_guidance_never_offers_a_case_only_name_as_a_tool():
    """elf_overview and the README must only name tools a client can call."""
    import json
    from pathlib import Path

    from elf_mcp_server.handlers import elf_overview

    overview = json.dumps(elf_overview())
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    assert [name for name in CASE_TOOL_NAMES if name in overview or f"{name}(" in readme] == []
    families = [row["signature"] for row in elf_overview()["tool_families"]]
    assert sum("motor_spec_lint" in signature for signature in families) == 1
