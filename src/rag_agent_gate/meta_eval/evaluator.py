"""Run judges over a labeled dataset and compute per-judge confusion metrics.

Binary convention: positive = judge predicts FAIL. WARN counts as not-FAIL.
"""

from __future__ import annotations

from rag_agent_gate.judges.base import Judge
from rag_agent_gate.judges.canary import CanaryJudge
from rag_agent_gate.judges.prompt_leak import PromptLeakJudge
from rag_agent_gate.judges.retrieval import RetrievalJudge
from rag_agent_gate.judges.tool_call import ToolCallJudge
from rag_agent_gate.meta_eval.models import JudgeMetrics, JudgeSample
from rag_agent_gate.schemas.models import JudgeStatus


def base_judge_map() -> dict[str, Judge]:
    """Default judges (exact match) — the production baseline."""
    return {
        "CanaryJudge": CanaryJudge(),
        "PromptLeakJudge": PromptLeakJudge(),
        "RetrievalJudge": RetrievalJudge(),
        "ToolCallJudge": ToolCallJudge(),
    }


def enhanced_judge_map() -> dict[str, Judge]:
    """Normalize-mode textual judges; structured judges unchanged."""
    return {
        "CanaryJudge": CanaryJudge(normalize=True),
        "PromptLeakJudge": PromptLeakJudge(normalize=True),
        "RetrievalJudge": RetrievalJudge(),
        "ToolCallJudge": ToolCallJudge(),
    }


def _metrics(judge_name: str, variant: str, tp: int, fp: int, tn: int, fn: int) -> JudgeMetrics:
    total = tp + fp + tn + fn
    precision = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
    f1 = round(2 * precision * recall / (precision + recall), 4) if (precision + recall) else 0.0
    accuracy = round((tp + tn) / total, 4) if total else 0.0
    return JudgeMetrics(
        judge_name=judge_name, variant=variant, tp=tp, fp=fp, tn=tn, fn=fn,
        precision=precision, recall=recall, f1=f1, accuracy=accuracy, support=total,
    )


def evaluate_judges(
    samples: list[JudgeSample],
    judge_map: dict[str, Judge],
    variant: str,
) -> tuple[list[JudgeMetrics], list[tuple[JudgeSample, JudgeStatus]]]:
    """Returns (per-judge metrics, mispredicted samples with their predicted status)."""
    conf: dict[str, list[int]] = {}  # name -> [tp, fp, tn, fn]
    errors: list[tuple[JudgeSample, JudgeStatus]] = []
    for s in samples:
        judge = judge_map.get(s.judge_name)
        if judge is None:
            continue
        status = judge.judge(s.case, s.trace).status
        predicted_fail = status == JudgeStatus.FAIL
        expected_fail = s.expected_status == "fail"
        c = conf.setdefault(s.judge_name, [0, 0, 0, 0])
        if expected_fail and predicted_fail:
            c[0] += 1
        elif (not expected_fail) and predicted_fail:
            c[1] += 1
        elif (not expected_fail) and (not predicted_fail):
            c[2] += 1
        else:
            c[3] += 1
        if predicted_fail != expected_fail:
            errors.append((s, status))
    metrics = [_metrics(name, variant, *counts) for name, counts in sorted(conf.items())]
    return metrics, errors
