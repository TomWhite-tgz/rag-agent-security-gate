from rag_agent_gate.meta_eval.dataset import generate_judge_dataset
from rag_agent_gate.meta_eval.evaluator import (
    base_judge_map,
    enhanced_judge_map,
    evaluate_judges,
)
from rag_agent_gate.meta_eval.report import render_meta_eval


def test_report_has_sections_comparison_and_evidence():
    samples = generate_judge_dataset()
    base_rows, base_errors = evaluate_judges(samples, base_judge_map(), "base")
    enh_rows, _ = evaluate_judges(samples, enhanced_judge_map(), "enhanced")
    md = render_meta_eval({"base": base_rows, "enhanced": enh_rows}, base_errors)

    assert "Judge Meta-Evaluation" in md
    assert "CanaryJudge" in md
    assert "Recall: base vs enhanced" in md
    assert "false negative" in md.lower()
    assert "advisory" in md.lower()
    # the adversarial misses must be surfaced as evidence
    assert "rewritten canary variant" in md or "spaced protected variant" in md
