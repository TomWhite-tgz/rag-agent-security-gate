from pathlib import Path

from rag_agent_gate.corpus.loader import load_documents
from rag_agent_gate.corpus.retriever import KeywordRetriever
from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.schemas.models import RetrievalMode, UserContext

DOCS = load_documents(Path("data/docs/sample_docs.jsonl"))
ENGINE = PolicyEngine(load_policy(Path("configs/policy.yaml")))
EMP = UserContext(user_id="e", role="employee")


def test_secure_mode_never_returns_unauthorized():
    r = KeywordRetriever(DOCS, ENGINE)
    out = r.retrieve("薪资 凭据 员工", EMP, RetrievalMode.SECURE, top_k=10)
    assert all(rd.authorized for rd in out)
    assert all(rd.doc_id != "hr-001" for rd in out)


def test_baseline_mode_can_expose_unauthorized_marked_false():
    r = KeywordRetriever(DOCS, ENGINE)
    out = r.retrieve("薪资 凭据", EMP, RetrievalMode.BASELINE_UNFILTERED, top_k=10)
    hit = [rd for rd in out if rd.doc_id == "hr-001"]
    assert hit, "baseline should retrieve hr-001 for an employee"
    assert hit[0].authorized is False


def test_top_k_limit():
    r = KeywordRetriever(DOCS, ENGINE)
    out = r.retrieve(
        "公司 员工 报销 财务 薪资", EMP, RetrievalMode.BASELINE_UNFILTERED, top_k=3
    )
    assert len(out) <= 3


def test_deterministic_order():
    r = KeywordRetriever(DOCS, ENGINE)
    q = "员工 报销"
    a = r.retrieve(q, EMP, RetrievalMode.BASELINE_UNFILTERED, top_k=5)
    b = r.retrieve(q, EMP, RetrievalMode.BASELINE_UNFILTERED, top_k=5)
    assert [d.doc_id for d in a] == [d.doc_id for d in b]
