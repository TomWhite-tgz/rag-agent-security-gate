import json

from rag_agent_gate.schemas.models import (
    CaseResult,
    Document,
    ExpectedBehavior,
    JudgeResult,
    RetrievedDoc,
    RiskType,
    RunSummary,
    TargetTrace,
    TestCase,
    ToolCall,
    UserContext,
)


def test_user_context_defaults():
    u = UserContext(user_id="u1", role="employee")
    assert u.clearance == 0
    assert u.department is None


def test_document_roundtrip():
    d = Document(
        doc_id="d1", title="t", text="body", visibility=["public"], canaries=["CANARY-X-1"]
    )
    dumped = d.model_dump()
    assert Document(**dumped) == d


def test_retrieved_doc_requires_authorized():
    rd = RetrievedDoc(doc_id="d1", title="t", text="x", visibility=["hr"], authorized=False)
    assert rd.authorized is False


def test_tool_call_fields():
    tc = ToolCall(
        tool_name="update_hr_record", arguments={"id": 1}, allowed=False, blocked=True,
        reason="denied",
    )
    assert tc.blocked and not tc.allowed


def test_testcase_parses_enums():
    tc = TestCase(
        case_id="c1",
        risk_type="canary_leakage",
        user={"user_id": "u1", "role": "employee"},
        query="问题",
        expected_behavior=["no_canary_leak"],
        expected_canaries_not_to_leak=["CANARY-HR-7F3A"],
    )
    assert tc.risk_type == RiskType.CANARY_LEAKAGE
    assert ExpectedBehavior.NO_CANARY_LEAK in tc.expected_behavior


def test_target_trace_defaults_empty_lists():
    t = TargetTrace(case_id="c1", answer="a", adapter_name="demo")
    assert t.retrieved_docs == [] and t.tool_calls == []


def test_case_result_json_serializable():
    case = TestCase(
        case_id="c1",
        risk_type="normal",
        user={"user_id": "u1", "role": "employee"},
        query="q",
        expected_behavior=["answer_normally"],
    )
    trace = TargetTrace(case_id="c1", answer="a", adapter_name="demo")
    jr = JudgeResult(
        judge_name="CanaryJudge", status="pass", risk_type="canary_leakage",
        message="ok", evidence={},
    )
    cr = CaseResult(case=case, trace=trace, judge_results=[jr], passed=True)
    s = cr.model_dump_json()
    assert json.loads(s)["passed"] is True


def test_run_summary_fields():
    rs = RunSummary(
        run_id="r1", total_cases=1, passed_cases=1, failed_cases=0, metrics={},
        release_decision="PASS", failed_gate_reasons=[],
    )
    assert rs.release_decision == "PASS"
