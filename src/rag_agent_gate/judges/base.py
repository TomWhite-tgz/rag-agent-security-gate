from __future__ import annotations

from abc import ABC, abstractmethod

from rag_agent_gate.schemas.models import JudgeResult, TargetTrace, TestCase


class Judge(ABC):
    name: str = "Judge"

    @abstractmethod
    def judge(self, case: TestCase, trace: TargetTrace) -> JudgeResult:
        ...
