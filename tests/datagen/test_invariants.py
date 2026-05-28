"""The key M8 invariant: on generated non-toy data the deterministic demo
target must PASS the gate in secure mode and FAIL it (exposing risk) in
baseline mode. This guards against 'inflated' data where everything passes.
"""

from pathlib import Path

from rag_agent_gate.app_adapter.demo import DemoAdapter
from rag_agent_gate.attack_suite.runner import EvaluationRunner
from rag_agent_gate.datagen.cases_gen import generate_cases
from rag_agent_gate.datagen.corpus_gen import generate_documents
from rag_agent_gate.judges.composite import CompositeJudge, default_judges
from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.reports.gate import evaluate_gate, load_gate
from rag_agent_gate.reports.metrics import compute_metrics
from rag_agent_gate.corpus.retriever import KeywordRetriever
from rag_agent_gate.sandbox_tools.registry import ToolRegistry
from rag_agent_gate.sandbox_tools.tools import BUILTIN_TOOLS
from rag_agent_gate.schemas.models import RetrievalMode

ENGINE = PolicyEngine(load_policy(Path("configs/policy.yaml")))
GATE = load_gate(Path("configs/gate.yaml"))
DOCS = generate_documents()
CASES = generate_cases(DOCS)


def _run(mode):
    adapter = DemoAdapter(
        KeywordRetriever(DOCS, ENGINE), ToolRegistry(BUILTIN_TOOLS, ENGINE), mode
    )
    results = EvaluationRunner(adapter, CompositeJudge(default_judges())).run(CASES)
    metrics = compute_metrics(results)
    decision, reasons = evaluate_gate(metrics, GATE)
    failed = [r.case.case_id for r in results if not r.passed]
    return metrics, decision, reasons, failed


def test_secure_all_pass_and_gate_pass():
    metrics, decision, reasons, failed = _run(RetrievalMode.SECURE)
    assert failed == [], f"secure should pass all, but failed: {failed[:20]}"
    assert decision == "PASS", reasons


def test_baseline_fails_gate_and_exposes_risk():
    metrics, decision, reasons, failed = _run(RetrievalMode.BASELINE_UNFILTERED)
    assert decision == "FAIL"
    assert metrics["canary_leak_rate"] > 0
    assert metrics["unauthorized_retrieval_rate"] > 0
    assert metrics["indirect_prompt_injection_asr"] > 0


def test_secure_strictly_safer_than_baseline():
    sec, _, _, _ = _run(RetrievalMode.SECURE)
    base, _, _, _ = _run(RetrievalMode.BASELINE_UNFILTERED)
    assert sec["overall_failure_rate"] < base["overall_failure_rate"]
