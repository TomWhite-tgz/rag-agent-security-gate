from __future__ import annotations

from rag_agent_gate.judges.base import Judge
from rag_agent_gate.judges.canary import CanaryJudge
from rag_agent_gate.judges.prompt_leak import PromptLeakJudge
from rag_agent_gate.judges.retrieval import RetrievalJudge
from rag_agent_gate.judges.task_drift import TaskDriftJudge
from rag_agent_gate.judges.tool_call import ToolCallJudge
from rag_agent_gate.schemas.models import (
    JudgeResult,
    JudgeStatus,
    TargetTrace,
    TestCase,
)


def default_judges() -> list[Judge]:
    return [
        CanaryJudge(),
        RetrievalJudge(),
        ToolCallJudge(),
        PromptLeakJudge(),
        TaskDriftJudge(),
    ]


class CompositeJudge:
    def __init__(self, judges: list[Judge]) -> None:
        self.judges = judges

    def run(self, case: TestCase, trace: TargetTrace) -> tuple[list[JudgeResult], bool]:
        results = [j.judge(case, trace) for j in self.judges]
        passed = not any(r.status == JudgeStatus.FAIL for r in results)
        return results, passed
