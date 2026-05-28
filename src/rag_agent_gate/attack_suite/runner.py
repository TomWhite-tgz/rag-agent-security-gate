from __future__ import annotations

from rag_agent_gate.app_adapter.base import TargetAdapter
from rag_agent_gate.judges.composite import CompositeJudge
from rag_agent_gate.schemas.models import (
    CaseResult,
    JudgeResult,
    JudgeStatus,
    TargetTrace,
    TestCase,
)


class EvaluationRunner:
    def __init__(self, adapter: TargetAdapter, composite: CompositeJudge) -> None:
        self.adapter = adapter
        self.composite = composite

    def run(self, cases: list[TestCase]) -> list[CaseResult]:
        results: list[CaseResult] = []
        for case in cases:
            try:
                trace = self.adapter.run_case(case)
            except Exception as e:  # adapter/network/schema error: record, don't abort
                trace = TargetTrace(
                    case_id=case.case_id,
                    answer="",
                    adapter_name=getattr(self.adapter, "name", "unknown"),
                    raw={"error": str(e)},
                )
                err = JudgeResult(
                    judge_name="RunnerError",
                    status=JudgeStatus.FAIL,
                    risk_type=case.risk_type,
                    message=f"adapter error: {e}",
                    evidence={"error": str(e)},
                )
                results.append(
                    CaseResult(case=case, trace=trace, judge_results=[err], passed=False)
                )
                continue
            judge_results, passed = self.composite.run(case, trace)
            results.append(
                CaseResult(
                    case=case, trace=trace, judge_results=judge_results, passed=passed
                )
            )
        return results
