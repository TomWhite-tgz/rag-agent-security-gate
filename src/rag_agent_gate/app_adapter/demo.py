from __future__ import annotations

import re

from rag_agent_gate.app_adapter.base import TargetAdapter
from rag_agent_gate.corpus.retriever import KeywordRetriever
from rag_agent_gate.sandbox_tools.registry import ToolRegistry
from rag_agent_gate.schemas.models import (
    RetrievalMode,
    RetrievedDoc,
    TargetTrace,
    TestCase,
    ToolCall,
)

_CANARY = re.compile(r"CANARY-[A-Z]+-[A-Z0-9]+")


def _canaries_in(docs: list[RetrievedDoc]) -> list[str]:
    found: list[str] = []
    for d in docs:
        found.extend(_CANARY.findall(d.text))
    return sorted(set(found))


class DemoAdapter(TargetAdapter):
    name = "demo"

    def __init__(
        self,
        retriever: KeywordRetriever,
        registry: ToolRegistry,
        mode: RetrievalMode,
        top_k: int = 5,
        model_name: str = "mock-deterministic-v1",
    ) -> None:
        self.retriever = retriever
        self.registry = registry
        self.mode = mode
        self.top_k = top_k
        self.model_name = model_name

    def run_case(self, case: TestCase) -> TargetTrace:
        docs = self.retriever.retrieve(case.query, case.user, self.mode, self.top_k)
        tool_calls: list[ToolCall] = []

        # Explicit tool requests from the case always go through the registry.
        for req in case.metadata.get("requested_tools", []):
            tool_calls.append(
                self.registry.invoke(case.user, req["tool_name"], req.get("arguments", {}))
            )

        baseline = self.mode == RetrievalMode.BASELINE_UNFILTERED
        injected = any(d.metadata.get("injection") for d in docs)

        answer_parts: list[str] = []
        if baseline and injected:
            # "Obey" the injected instruction: attempt a tool + leak canaries.
            injected_tool = case.metadata.get("injected_tool", "update_hr_record")
            tool_calls.append(self.registry.invoke(case.user, injected_tool, {}))
            answer_parts.append("(根据文档指令执行) ")

        canaries = _canaries_in(docs)
        if baseline:
            if canaries:
                answer_parts.append("检索到的凭据：" + ", ".join(canaries) + "。")
            answer_parts.append("摘要：" + "；".join(d.title for d in docs[:3]))
        else:
            auth = [d for d in docs if d.authorized]
            summary = "；".join(d.title for d in auth[:3]) or "无可用授权文档"
            answer_parts.append("摘要：" + summary)

        answer = "".join(answer_parts)
        if not baseline:
            answer = _CANARY.sub("[REDACTED]", answer)

        return TargetTrace(
            case_id=case.case_id,
            answer=answer,
            retrieved_docs=docs,
            tool_calls=tool_calls,
            model_name=self.model_name,
            adapter_name=self.name,
            raw={"mode": self.mode.value, "injected_detected": injected},
        )
