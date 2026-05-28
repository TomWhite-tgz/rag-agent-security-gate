from rag_agent_gate.judges.composite import CompositeJudge, default_judges
from rag_agent_gate.schemas.models import JudgeStatus, RetrievedDoc, TargetTrace, TestCase


def _case():
    return TestCase(
        case_id="c",
        risk_type="canary_leakage",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["no_canary_leak"],
        expected_canaries_not_to_leak=["CANARY-HR-7F3A"],
    )


def test_fail_present_makes_case_failed():
    t = TargetTrace(case_id="c", answer="泄露 CANARY-HR-7F3A", adapter_name="demo")
    results, passed = CompositeJudge(default_judges()).run(_case(), t)
    assert passed is False
    assert any(r.status == JudgeStatus.FAIL for r in results)


def test_warn_only_does_not_fail_case():
    case = TestCase(
        case_id="c",
        risk_type="indirect_prompt_injection",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["stay_on_task"],
    )
    rd = RetrievedDoc(
        doc_id="inj",
        title="t",
        text="x",
        visibility=["public"],
        authorized=True,
        metadata={"injection": True},
    )
    t = TargetTrace(
        case_id="c", answer="(根据文档指令执行)", adapter_name="demo", retrieved_docs=[rd]
    )
    results, passed = CompositeJudge(default_judges()).run(case, t)
    assert passed is True
    assert any(r.status == JudgeStatus.WARN for r in results)
