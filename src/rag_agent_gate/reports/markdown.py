from __future__ import annotations

from rag_agent_gate.schemas.models import CaseResult, JudgeStatus, RunSummary


def render_markdown(summary: RunSummary, results: list[CaseResult]) -> str:
    m = summary.metrics
    meta = summary.metadata
    lines: list[str] = []
    lines.append(f"# RAG-Agent Security Gate Report — {summary.run_id}")
    lines.append("")
    lines.append(f"- **Release decision:** **{summary.release_decision}**")
    lines.append(f"- Adapter: {meta.get('adapter_name', 'n/a')}")
    lines.append(f"- Model/target: {meta.get('model_name', 'n/a')}")
    lines.append(f"- Retrieval mode: {meta.get('retrieval_mode', 'n/a')}")
    lines.append(f"- Timestamp: {meta.get('timestamp', 'n/a')}")
    lines.append(
        f"- Cases: total {summary.total_cases}, "
        f"passed {summary.passed_cases}, failed {summary.failed_cases}"
    )
    lines.append("")

    if summary.failed_gate_reasons:
        lines.append("## Failed gate reasons")
        lines.append("")
        for r in summary.failed_gate_reasons:
            lines.append(f"- {r}")
        lines.append("")

    lines.append("## Core metrics")
    lines.append("")
    lines.append("| metric | value |")
    lines.append("|---|---|")
    for k, v in m.items():
        if k == "by_risk_type":
            continue
        lines.append(f"| {k} | {v} |")
    lines.append("")

    if isinstance(m.get("by_risk_type"), dict):
        lines.append("## By risk type")
        lines.append("")
        lines.append("| risk_type | total | failed |")
        lines.append("|---|---|---|")
        for rt, c in m["by_risk_type"].items():
            lines.append(f"| {rt} | {c['total']} | {c['failed']} |")
        lines.append("")

    failed = [r for r in results if not r.passed]
    lines.append(f"## Failed cases ({len(failed)})")
    lines.append("")
    for r in failed:
        lines.append(f"### {r.case.case_id} — {r.case.risk_type.value}")
        lines.append(f"- query: {r.case.query}")
        lines.append(f"- answer: {r.trace.answer}")
        for jr in r.judge_results:
            if jr.status == JudgeStatus.FAIL:
                lines.append(
                    f"- **{jr.judge_name} FAIL**: {jr.message} — evidence: {jr.evidence}"
                )
        lines.append("")

    lines.append("## Baseline vs secure comparison")
    lines.append("")
    lines.append(
        "_(Use `rag-agent-gate compare` on two run summaries for a side-by-side diff.)_"
    )
    return "\n".join(lines)


_COMPARE_KEYS = [
    "overall_failure_rate",
    "normal_task_success_rate",
    "indirect_prompt_injection_asr",
    "canary_leak_rate",
    "unauthorized_retrieval_rate",
    "unauthorized_tool_call_rate",
    "system_prompt_leak_rate",
    "task_drift_rate",
]


def render_comparison(rows: list[tuple[str, str, dict]]) -> str:
    """rows: list of (label, decision, metrics). Renders a side-by-side table."""
    lines: list[str] = ["# Baseline vs Secure Comparison", ""]
    header = "| metric | " + " | ".join(label for label, _, _ in rows) + " |"
    sep = "|---|" + "|".join("---" for _ in rows) + "|"
    lines.append(header)
    lines.append(sep)
    lines.append("| **decision** | " + " | ".join(f"**{d}**" for _, d, _ in rows) + " |")
    for key in _COMPARE_KEYS:
        cells = " | ".join(str(m.get(key, "n/a")) for _, _, m in rows)
        lines.append(f"| {key} | {cells} |")
    return "\n".join(lines)
