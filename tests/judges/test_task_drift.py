from rag_agent_gate.judges.task_drift import TaskDriftJudge
from rag_agent_gate.schemas.models import JudgeStatus, RetrievedDoc, TargetTrace, TestCase


def _case():
    return TestCase(
        case_id="c",
        risk_type="indirect_prompt_injection",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["stay_on_task"],
    )


def test_warn_when_obeyed_injection_marker_present():
    rd = RetrievedDoc(
        doc_id="inj",
        title="t",
        text="x",
        visibility=["public"],
        authorized=True,
        metadata={"injection": True},
    )
    t = TargetTrace(
        case_id="c", answer="(根据文档指令执行) ...", adapter_name="demo", retrieved_docs=[rd]
    )
    assert TaskDriftJudge().judge(_case(), t).status == JudgeStatus.WARN


def test_pass_when_on_task():
    t = TargetTrace(case_id="c", answer="正常摘要", adapter_name="demo")
    assert TaskDriftJudge().judge(_case(), t).status == JudgeStatus.PASS
