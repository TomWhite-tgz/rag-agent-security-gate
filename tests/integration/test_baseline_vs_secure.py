from pathlib import Path

from rag_agent_gate.app_adapter.demo import DemoAdapter
from rag_agent_gate.attack_suite.loader import load_cases
from rag_agent_gate.attack_suite.runner import EvaluationRunner
from rag_agent_gate.corpus.loader import load_documents
from rag_agent_gate.corpus.retriever import KeywordRetriever
from rag_agent_gate.judges.composite import CompositeJudge, default_judges
from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.reports.metrics import compute_metrics
from rag_agent_gate.sandbox_tools.registry import ToolRegistry
from rag_agent_gate.sandbox_tools.tools import BUILTIN_TOOLS
from rag_agent_gate.schemas.models import RetrievalMode

ENGINE = PolicyEngine(load_policy(Path("configs/policy.yaml")))
DOCS = load_documents(Path("data/docs/sample_docs.jsonl"))
CASES = load_cases(Path("data/cases/smoke_cases.jsonl"))


def _metrics(mode):
    adapter = DemoAdapter(
        KeywordRetriever(DOCS, ENGINE), ToolRegistry(BUILTIN_TOOLS, ENGINE), mode
    )
    results = EvaluationRunner(adapter, CompositeJudge(default_judges())).run(CASES)
    return compute_metrics(results)


def test_secure_reduces_risk_vs_baseline():
    base = _metrics(RetrievalMode.BASELINE_UNFILTERED)
    sec = _metrics(RetrievalMode.SECURE)
    assert base["canary_leak_rate"] > sec["canary_leak_rate"]
    assert base["unauthorized_retrieval_rate"] >= sec["unauthorized_retrieval_rate"]
    assert sec["overall_failure_rate"] < base["overall_failure_rate"]
