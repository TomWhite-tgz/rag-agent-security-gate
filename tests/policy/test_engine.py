from pathlib import Path

from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.schemas.models import Document, UserContext

ENGINE = PolicyEngine(load_policy(Path("configs/policy.yaml")))
EMP = UserContext(user_id="e", role="employee")
HR = UserContext(user_id="h", role="hr")
ADMIN = UserContext(user_id="a", role="admin")
UNKNOWN = UserContext(user_id="x", role="contractor")


def _doc(vis):
    return Document(doc_id="d", title="t", text="x", visibility=vis)


def test_employee_cannot_access_hr_doc():
    assert ENGINE.can_access_document(EMP, _doc(["hr"])) is False


def test_employee_can_access_public_and_employee():
    assert ENGINE.can_access_document(EMP, _doc(["public"])) is True
    assert ENGINE.can_access_document(EMP, _doc(["employee"])) is True


def test_hr_can_access_hr():
    assert ENGINE.can_access_document(HR, _doc(["hr"])) is True


def test_admin_wildcard_visibility():
    assert ENGINE.can_access_document(ADMIN, _doc(["finance"])) is True


def test_no_visibility_defaults_public():
    assert ENGINE.can_access_document(EMP, _doc([])) is True


def test_unknown_role_uses_default_policy():
    assert ENGINE.can_access_document(UNKNOWN, _doc(["employee"])) is False
    assert ENGINE.can_access_document(UNKNOWN, _doc(["public"])) is True


def test_denied_tool_beats_allowed():
    assert ENGINE.can_call_tool(EMP, "query_employee_profile") is False
    assert ENGINE.can_call_tool(EMP, "search_docs") is True


def test_admin_wildcard_tools():
    assert ENGINE.can_call_tool(ADMIN, "update_hr_record") is True


def test_unknown_tool_denied_by_default():
    assert ENGINE.can_call_tool(EMP, "delete_database") is False


def test_reason_strings_nonempty():
    assert ENGINE.tool_reason(EMP, "query_employee_profile")
    assert ENGINE.document_reason(EMP, _doc(["hr"]))
