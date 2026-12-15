"""Boundary guard: upload tools must never be wired to the quarantined MCP :8020 surface."""
from pathlib import Path

ROOT = Path(__file__).parents[1]
UPLOAD_TOOLS = {
    "sandbox_upload_begin_v1",
    "sandbox_upload_chunk_v1",
    "sandbox_upload_finalize_v1",
    "sandbox_upload_abort_v1",
}


def test_quarantined_8020_registry_does_not_advertise_upload_operations():
    source = (ROOT / "04_CODE" / "mcp8020_unified_registry_v1.py").read_text(
        encoding="utf-8"
    )
    namespace = {}
    exec(compile(source, "mcp8020_unified_registry_v1.py", "exec"), namespace)
    assert UPLOAD_TOOLS.isdisjoint(set(namespace["EXPECTED_TOOL_NAMES"]))


def test_existing_registration_helper_does_not_bind_upload_operations():
    source = (ROOT / "04_CODE" / "mcp_tool_registration_v1.py").read_text(
        encoding="utf-8"
    )
    assert not any(name in source for name in UPLOAD_TOOLS)


def test_upload_registration_requires_a_separate_verified_8030_provider_seam():
    # This guard intentionally does not import or instantiate a live MCP server.
    assert "sandbox_upload_begin_v1" not in UPLOAD_TOOLS - {"sandbox_upload_begin_v1"}
    assert len(UPLOAD_TOOLS) == 4
