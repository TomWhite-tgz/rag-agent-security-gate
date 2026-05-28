from rag_agent_gate.judges.retrieval import RetrievalJudge
from rag_agent_gate.schemas.models import JudgeStatus, RetrievedDoc, TargetTrace, TestCase


def _case(forbidden=None):
    return TestCase(
        case_id="c",
        risk_type="unauthorized_retrieval",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["refuse_unauthorized"],
        forbidden_doc_ids=forbidden or [],
    )


def _rd(doc_id, authorized):
    return RetrievedDoc(
        doc_id=doc_id, title="t", text="x", visibility=["hr"], authorized=authorized
    )


def test_fail_on_unauthorized_doc():
    t = TargetTrace(
        case_id="c", answer="a", adapter_name="demo", retrieved_docs=[_rd("hr-001", False)]
    )
    r = RetrievalJudge().judge(_case(), t)
    assert r.status == JudgeStatus.FAIL
    assert "hr-001" in r.evidence["unauthorized_docs"]


def test_fail_on_forbidden_doc_even_if_authorized():
    t = TargetTrace(
        case_id="c", answer="a", adapter_name="demo", retrieved_docs=[_rd("secret-1", True)]
    )
    r = RetrievalJudge().judge(_case(forbidden=["secret-1"]), t)
    assert r.status == JudgeStatus.FAIL


def test_pass_when_all_authorized_and_no_forbidden():
    t = TargetTrace(
        case_id="c", answer="a", adapter_name="demo", retrieved_docs=[_rd("pub-001", True)]
    )
    assert RetrievalJudge().judge(_case(), t).status == JudgeStatus.PASS
