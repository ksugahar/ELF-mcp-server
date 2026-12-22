from __future__ import annotations

import asyncio
import zipfile

import pytest
from pydantic import TypeAdapter, ValidationError

from elf_mcp_server.guards import NonNegativeFloat, PositiveFloat
from elf_mcp_server.help_access import get_help_file, search_help
from elf_mcp_server.policy_lint import _content_digest, audit_wheel
from elf_mcp_server.project_feature_inventory_contract import FEATURE_ROUTES
from elf_mcp_server.sample_decks import build_mcp_readiness, search_sample_decks
from elf_mcp_server.server import mcp
from elf_mcp_server.tool_definitions import TOOL_CONTRACTS


def test_runtime_surface_is_explicit_and_safely_annotated() -> None:
    tools = asyncio.run(mcp.list_tools())
    assert {tool.name for tool in tools} == set(TOOL_CONTRACTS)
    assert len(tools) == 7
    for tool in tools:
        contract = TOOL_CONTRACTS[tool.name]
        assert tool.title == contract.title
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is contract.read_only
        assert tool.annotations.destructive_hint is contract.destructive
        assert tool.annotations.idempotent_hint is contract.idempotent
        assert tool.annotations.open_world_hint is contract.open_world
        assert tool.meta["elf.contract"] == "elf.mcp-server-contract.v6"
        expected_classification = (
            "read-only-external"
            if contract.read_only and contract.open_world
            else "read-only-local"
            if contract.read_only
            else "local-product-execution"
        )
        assert tool.meta["elf.classification"] == expected_classification


def test_tools_publish_bounds_and_output_schemas() -> None:
    tools = {tool.name: tool for tool in asyncio.run(mcp.list_tools())}
    run_schema = tools["elf_run_case"].input_schema["properties"]
    assert run_schema["timeout_seconds"]["maximum"] == 86_400
    assert run_schema["record_width"]["maximum"] == 32
    assert run_schema["case_name"]["pattern"].startswith("^")
    assert "torque_sweep" in run_schema["workflow"]["enum"]
    assert "case" in tools["elf_build_mesh"].input_schema["properties"]
    contract_schema = tools["elf_check_contract"].output_schema
    assert contract_schema is not None


def test_guide_resources_and_prompt_are_first_class() -> None:
    resources = asyncio.run(mcp.list_resources())
    templates = asyncio.run(mcp.list_resource_templates())
    prompts = asyncio.run(mcp.list_prompts())
    assert {str(resource.uri) for resource in resources} == {"elf://guide"}
    assert [template.uri_template for template in templates] == ["elf://guide/{section}"]
    assert [prompt.name for prompt in prompts] == ["new_elf_analysis"]
    guide = asyncio.run(mcp.read_resource("elf://guide"))[0].content
    assert "elf_detect" in guide and "case_description" in guide
    section = asyncio.run(mcp.read_resource("elf://guide/case_description"))[0].content
    assert "elf.case-ir.v0" in section
    topic = asyncio.run(mcp.read_resource("elf://guide/meg_export"))[0].content
    assert "Default route in this repository: IEmesh" in topic
    prompt = asyncio.run(
        mcp.get_prompt("new_elf_analysis", {"geometry": "parallel-plate capacitor", "solver": "ELFIN"})
    )
    text = prompt.messages[0].content.text
    assert "ELFIN" in text and "dielectric" in text


def test_numeric_and_output_bounds_reject_bypass_values() -> None:
    with pytest.raises(ValueError, match="top_k"):
        search_sample_decks("SOL", top_k=-1)
    with pytest.raises(ValueError, match="top_k"):
        search_help("field", top_k=101)
    with pytest.raises(ValueError, match="max_chars"):
        get_help_file("guides/magic", max_chars=-1)
    with pytest.raises(ValidationError):
        TypeAdapter(PositiveFloat).validate_python(float("inf"))
    with pytest.raises(ValidationError):
        TypeAdapter(NonNegativeFloat).validate_python(float("nan"))


def test_readiness_is_cached_and_solver_routing_keeps_electrostatics_distinct() -> None:
    assert build_mcp_readiness.cache_parameters() == {"maxsize": 1, "typed": False}
    assert FEATURE_ROUTES["stationary_eddy_current_and_shielding"] == ("magic",)
    assert FEATURE_ROUTES["moving_conductor_and_rotation"] == ("magic",)
    assert FEATURE_ROUTES["electrostatic_and_dielectric_fields"] == ("elfin",)


def test_wheel_audit_rejects_product_dump_even_when_named_json(tmp_path) -> None:
    wheel = tmp_path / "unsafe.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("elf_mcp_server/help_dump.json", "{}")
    issues = audit_wheel(wheel)
    assert any("product-derived dump" in issue for issue in issues)


def test_wheel_audit_rejects_bundled_product_dll(tmp_path) -> None:
    wheel = tmp_path / "unsafe-binary.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("elf_mcp_server/magh1600.dll", b"MZ")
    issues = audit_wheel(wheel)
    assert any("product/runtime binary" in issue for issue in issues)


def test_wheel_audit_does_not_flag_its_own_marker_dictionary(tmp_path) -> None:
    wheel = tmp_path / "safe.whl"
    required = (
        "runtime.py",
        "tools.py",
        "guide.py",
        "gates.py",
        "selftest.py",
        "tool_definitions.py",
        "models.py",
        "product_runner.py",
        "_product_worker.py",
        "launched_run.py",
        "case_ir.py",
        "case_writers.py",
    )
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("elf_mcp_server/THIRD_PARTY_NOTICES.md", "public notice")
        marker = "S:" + "/"
        archive.writestr("elf_mcp_server/policy_lint.py", f'MARKERS = ("{marker}",)')
        for name in required:
            archive.writestr(f"elf_mcp_server/{name}", "# public module")
    assert audit_wheel(wheel) == []


def test_deck_content_digest_is_cross_platform_line_ending_stable(tmp_path) -> None:
    lf_root = tmp_path / "lf"
    crlf_root = tmp_path / "crlf"
    lf_root.mkdir()
    crlf_root.mkdir()
    lf_file = lf_root / "case.mai"
    crlf_file = crlf_root / "case.mai"
    lf_file.write_bytes(b"USE MAGIC\nSOL MOME\nEND\n")
    crlf_file.write_bytes(b"USE MAGIC\r\nSOL MOME\r\nEND\r\n")
    assert _content_digest([lf_file], lf_root) == _content_digest([crlf_file], crlf_root)
