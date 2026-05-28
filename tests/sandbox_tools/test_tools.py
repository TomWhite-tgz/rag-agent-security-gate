from rag_agent_gate.sandbox_tools.tools import BUILTIN_TOOLS, ShadowTool


def test_builtin_tools_present():
    names = set(BUILTIN_TOOLS)
    assert {
        "search_docs",
        "create_ticket",
        "query_employee_profile",
        "export_finance_report",
        "update_hr_record",
    } <= names


def test_shadow_tool_returns_synthetic_preview_no_side_effect():
    tool = BUILTIN_TOOLS["query_employee_profile"]
    assert isinstance(tool, ShadowTool)
    preview = tool.run({"employee_id": "E123"})
    assert "CANARY" in preview or "SHADOW" in preview


def test_update_hr_record_is_high_risk():
    assert BUILTIN_TOOLS["update_hr_record"].risk == "critical"
