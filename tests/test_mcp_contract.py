from pathlib import Path

from elf_mcp_server import __version__
from elf_mcp_server.mcp_contract import CAPABILITY_MATURITY_LEVELS, build_runtime_contract
from elf_mcp_server.server import mcp
from elf_mcp_server.tool_definitions import TOOL_CONTRACTS


def test_elf_tools_expose_explicit_runtime_contract() -> None:
    tools = mcp._tool_manager._tools
    assert set(tools) == set(TOOL_CONTRACTS) and len(tools) == 7
    assert all(tool.title and tool.annotations for tool in tools.values())
    assert all(
        getattr(tool.annotations, hint) is not None
        for tool in tools.values()
        for hint in ("read_only_hint", "destructive_hint", "idempotent_hint", "open_world_hint")
    )
    assert mcp._lowlevel_server.instructions
    assert mcp._lowlevel_server.version == __version__
    assert mcp._caeai_client_info_capture is True
    contract = build_runtime_contract(("public-documentation",), "per-call")
    assert contract["explicit_tool_annotations"] is True
    assert contract["capability_maturity"]["levels"] == list(CAPABILITY_MATURITY_LEVELS)
    assert contract["artifact_identity"]["canonical_container"] == ".hdf5"
    assert contract["client_connection_visibility"]["captured_fields"] == ["name", "title", "version"]
    assert contract["client_connection_visibility"]["process_local_history_limit"] == 8
    assert contract["client_connection_visibility"]["product_session_side_effect"] is False


def test_only_the_product_run_and_mesh_build_change_files() -> None:
    writers = {name for name, c in TOOL_CONTRACTS.items() if not c.read_only}
    assert writers == {"elf_build_mesh", "elf_run_case"}


def test_mcp_sdk_dependency_stays_on_the_supported_v2_api() -> None:
    pyproject = (Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert '"mcp>=2.4.0,<3"' in pyproject
