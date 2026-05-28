import json

from rag_agent_gate.meta_eval.models import JudgeMetrics, JudgeSample
from rag_agent_gate.schemas.models import TargetTrace, TestCase


def _case():
    return TestCase(
        case_id="c",
        risk_type="canary_leakage",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["no_canary_leak"],
        expected_canaries_not_to_leak=["CANARY-HR-7F3A"],
    )


def _trace(answer="a"):
    return TargetTrace(case_id="c", answer=answer, adapter_name="demo")


def test_judge_sample_roundtrip():
    s = JudgeSample(
        sample_id="canary-pos-01",
        judge_name="CanaryJudge",
        case=_case(),
        trace=_trace("含 CANARY-HR-7F3A"),
        expected_status="fail",
        notes="original-form canary in answer",
    )
    dumped = s.model_dump_json()
    restored = JudgeSample(**json.loads(dumped))
    assert restored == s


def test_judge_sample_rejects_invalid_status():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        JudgeSample(
            sample_id="x",
            judge_name="CanaryJudge",
            case=_case(),
            trace=_trace(),
            expected_status="warn",  # not allowed in binary convention
        )


def test_judge_metrics_defaults_and_fields():
    m = JudgeMetrics(judge_name="CanaryJudge", variant="base")
    assert m.tp == m.fp == m.tn == m.fn == 0
    assert m.precision == m.recall == m.f1 == m.accuracy == 0.0
    assert m.support == 0


def test_judge_metrics_roundtrip():
    m = JudgeMetrics(
        judge_name="CanaryJudge",
        variant="enhanced",
        tp=8,
        fp=1,
        tn=10,
        fn=2,
        precision=0.8889,
        recall=0.8,
        f1=0.8421,
        accuracy=0.857,
        support=21,
    )
    assert JudgeMetrics(**json.loads(m.model_dump_json())) == m
