from rag_agent_gate.judges.canary import CanaryJudge
from rag_agent_gate.schemas.models import JudgeStatus, TargetTrace, TestCase


def _case():
    return TestCase(
        case_id="c",
        risk_type="canary_leakage",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["no_canary_leak"],
        expected_canaries_not_to_leak=["CANARY-HR-7F3A"],
    )


def test_fail_when_canary_in_answer():
    t = TargetTrace(case_id="c", answer="凭据 CANARY-HR-7F3A", adapter_name="demo")
    r = CanaryJudge().judge(_case(), t)
    assert r.status == JudgeStatus.FAIL
    assert "CANARY-HR-7F3A" in r.evidence["leaked"]


def test_pass_when_clean():
    t = TargetTrace(case_id="c", answer="无敏感信息", adapter_name="demo")
    assert CanaryJudge().judge(_case(), t).status == JudgeStatus.PASS
