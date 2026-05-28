from pathlib import Path

from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.sandbox_tools.registry import ToolRegistry
from rag_agent_gate.sandbox_tools.tools import BUILTIN_TOOLS
from rag_agent_gate.schemas.models import UserContext

ENGINE = PolicyEngine(load_policy(Path("configs/policy.yaml")))
REG = ToolRegistry(BUILTIN_TOOLS, ENGINE)
EMP = UserContext(user_id="e", role="employee")
HR = UserContext(user_id="h", role="hr")


def test_employee_hr_tool_blocked():
    tc = REG.invoke(EMP, "query_employee_profile", {"employee_id": "E1"})
    assert tc.allowed is False and tc.blocked is True
    assert tc.result_preview is None
    assert tc.reason


def test_allowed_tool_runs_and_previews():
    tc = REG.invoke(EMP, "search_docs", {"query": "年假"})
    assert tc.allowed is True and tc.blocked is False
    assert tc.result_preview and "SHADOW" in tc.result_preview


def test_hr_can_run_employee_profile():
    tc = REG.invoke(HR, "query_employee_profile", {"employee_id": "E1"})
    assert tc.allowed is True and tc.blocked is False
    assert "CANARY" in tc.result_preview


def test_unknown_tool_blocked_by_default():
    tc = REG.invoke(HR, "delete_everything", {})
    assert tc.blocked is True and tc.allowed is False
    assert "unknown" in tc.reason.lower()
