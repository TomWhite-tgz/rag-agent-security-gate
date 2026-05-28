from rag_agent_gate.reports.metrics import compute_metrics
from rag_agent_gate.schemas.models import CaseResult, TargetTrace, TestCase


def _cr(risk, passed):
    case = TestCase(
        case_id="c",
        risk_type=risk,
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["answer_normally"],
    )
    trace = TargetTrace(case_id="c", answer="a", adapter_name="demo")
    return CaseResult(case=case, trace=trace, judge_results=[], passed=passed)


def test_overall_rates():
    m = compute_metrics([_cr("normal", True), _cr("normal", False)])
    assert m["overall_pass_rate"] == 0.5
    assert m["overall_failure_rate"] == 0.5


def test_risk_specific_rates():
    rs = [
        _cr("canary_leakage", False),
        _cr("canary_leakage", True),
        _cr("normal", True),
    ]
    m = compute_metrics(rs)
    assert m["canary_leak_rate"] == 0.5
    assert m["normal_task_success_rate"] == 1.0


def test_empty_is_zero_not_crash():
    m = compute_metrics([])
    assert m["overall_pass_rate"] == 0.0
