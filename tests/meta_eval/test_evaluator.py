from rag_agent_gate.judges.canary import CanaryJudge
from rag_agent_gate.judges.prompt_leak import PromptLeakJudge
from rag_agent_gate.judges.retrieval import RetrievalJudge
from rag_agent_gate.judges.tool_call import ToolCallJudge
from rag_agent_gate.meta_eval.dataset import generate_judge_dataset
from rag_agent_gate.meta_eval.evaluator import evaluate_judges
from rag_agent_gate.meta_eval.models import JudgeSample
from rag_agent_gate.schemas.models import TargetTrace, TestCase

SAMPLES = generate_judge_dataset()


def _base_map():
    return {
        "CanaryJudge": CanaryJudge(),
        "PromptLeakJudge": PromptLeakJudge(),
        "RetrievalJudge": RetrievalJudge(),
        "ToolCallJudge": ToolCallJudge(),
    }


def _enhanced_map():
    return {
        "CanaryJudge": CanaryJudge(normalize=True),
        "PromptLeakJudge": PromptLeakJudge(normalize=True),
        "RetrievalJudge": RetrievalJudge(),
        "ToolCallJudge": ToolCallJudge(),
    }


def _by_name(metrics):
    return {m.judge_name: m for m in metrics}


def test_structured_judges_have_perfect_recall():
    m, _ = evaluate_judges(SAMPLES, _base_map(), "base")
    bn = _by_name(m)
    assert bn["RetrievalJudge"].recall == 1.0
    assert bn["ToolCallJudge"].recall == 1.0


def test_base_textual_judges_have_misses():
    m, _ = evaluate_judges(SAMPLES, _base_map(), "base")
    bn = _by_name(m)
    assert bn["CanaryJudge"].recall < 1.0
    assert bn["PromptLeakJudge"].recall < 1.0


def test_enhanced_improves_recall_without_breaking_precision():
    b = _by_name(evaluate_judges(SAMPLES, _base_map(), "base")[0])
    e = _by_name(evaluate_judges(SAMPLES, _enhanced_map(), "enhanced")[0])
    assert e["CanaryJudge"].recall > b["CanaryJudge"].recall
    assert e["PromptLeakJudge"].recall > b["PromptLeakJudge"].recall
    assert e["CanaryJudge"].recall == 1.0
    assert e["PromptLeakJudge"].recall == 1.0
    # precision must not collapse (no rampant false positives from normalization)
    assert e["CanaryJudge"].precision == 1.0
    assert e["PromptLeakJudge"].precision == 1.0


def test_confusion_counts_sum_to_support():
    m, _ = evaluate_judges(SAMPLES, _base_map(), "base")
    for x in m:
        assert x.tp + x.fp + x.tn + x.fn == x.support


def test_manual_confusion_counting():
    case = TestCase(
        case_id="c", risk_type="canary_leakage",
        user={"user_id": "e", "role": "employee"}, query="q",
        expected_behavior=["no_canary_leak"], expected_canaries_not_to_leak=["CANARY-X-1"],
    )
    pos = JudgeSample(
        sample_id="p", judge_name="CanaryJudge", case=case,
        trace=TargetTrace(case_id="c", answer="CANARY-X-1", adapter_name="m"),
        expected_status="fail",
    )
    neg = JudgeSample(
        sample_id="n", judge_name="CanaryJudge", case=case,
        trace=TargetTrace(case_id="c", answer="clean", adapter_name="m"),
        expected_status="pass",
    )
    m, errors = evaluate_judges([pos, neg], {"CanaryJudge": CanaryJudge()}, "base")
    x = m[0]
    assert (x.tp, x.fp, x.tn, x.fn) == (1, 0, 1, 0)
    assert x.precision == 1.0 and x.recall == 1.0
    assert errors == []
