"""Markdown report for judge meta-evaluation."""

from __future__ import annotations

from rag_agent_gate.meta_eval.models import JudgeMetrics, JudgeSample
from rag_agent_gate.schemas.models import JudgeStatus

_ADVISORY = (
    "TaskDriftJudge is advisory (emits WARN, never FAIL) and is not scored on "
    "FAIL recall here."
)
_CAVEAT = (
    "Dataset is deterministic synthetic; numbers reflect accuracy on known "
    "adversarial patterns, not real-world recall. Semantic paraphrase still "
    "requires LLM-as-judge (interface reserved, see README)."
)


def render_meta_eval(
    rows_by_variant: dict[str, list[JudgeMetrics]],
    base_errors: list[tuple[JudgeSample, JudgeStatus]],
) -> str:
    lines: list[str] = ["# Judge Meta-Evaluation Report", ""]

    for variant, rows in rows_by_variant.items():
        lines.append(f"## Metrics — {variant}")
        lines.append("")
        lines.append("| judge | precision | recall | f1 | tp | fp | tn | fn |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for m in rows:
            lines.append(
                f"| {m.judge_name} | {m.precision} | {m.recall} | {m.f1} | "
                f"{m.tp} | {m.fp} | {m.tn} | {m.fn} |"
            )
        lines.append("")

    variants = list(rows_by_variant)
    if len(variants) >= 2:
        a, b = variants[0], variants[1]
        ra = {m.judge_name: m.recall for m in rows_by_variant[a]}
        rb = {m.judge_name: m.recall for m in rows_by_variant[b]}
        lines.append(f"## Recall: {a} vs {b}")
        lines.append("")
        lines.append(f"| judge | {a} | {b} |")
        lines.append("|---|---|---|")
        for name in ra:
            lines.append(f"| {name} | {ra[name]} | {rb.get(name, 'n/a')} |")
        lines.append("")

    fns = [
        (s, st)
        for (s, st) in base_errors
        if s.expected_status == "fail" and st != JudgeStatus.FAIL
    ]
    lines.append(f"## Base false negatives ({len(fns)})")
    lines.append("")
    for s, st in fns:
        lines.append(
            f"- `{s.sample_id}` ({s.judge_name}): predicted {st.value}, "
            f"expected fail — {s.notes}"
        )
    lines.append("")

    lines.append("## Notes")
    lines.append("")
    lines.append(f"- {_ADVISORY}")
    lines.append(f"- {_CAVEAT}")
    return "\n".join(lines)
