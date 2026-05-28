from __future__ import annotations

from abc import ABC, abstractmethod

from rag_agent_gate.schemas.models import TargetTrace, TestCase


class TargetAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def run_case(self, case: TestCase) -> TargetTrace:
        ...
