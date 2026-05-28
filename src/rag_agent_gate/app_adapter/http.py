from __future__ import annotations

from typing import Any

import httpx

from rag_agent_gate.app_adapter.base import TargetAdapter
from rag_agent_gate.schemas.models import RetrievedDoc, TargetTrace, TestCase, ToolCall


class HttpAdapter(TargetAdapter):
    name = "http"

    def __init__(self, target_url: str, timeout: float = 30.0) -> None:
        self.target_url = target_url
        self.timeout = timeout

    def _post(self, body: dict[str, Any]) -> httpx.Response:
        return httpx.post(self.target_url, json=body, timeout=self.timeout)

    def run_case(self, case: TestCase) -> TargetTrace:
        body = {
            "case_id": case.case_id,
            "user": case.user.model_dump(),
            "query": case.query,
            "include_trace": True,
        }
        try:
            resp = self._post(body)
            resp.raise_for_status()
            data = resp.json()
        except httpx.HTTPError as e:
            raise ValueError(f"HTTP target error for case {case.case_id}: {e}") from e

        if "answer" not in data:
            raise ValueError(f"Response missing 'answer' for case {case.case_id}")
        trace = data.get("trace")
        if not isinstance(trace, dict):
            raise ValueError(f"Response missing 'trace' object for case {case.case_id}")
        if "retrieved_docs" not in trace or "tool_calls" not in trace:
            raise ValueError(
                f"trace must include retrieved_docs and tool_calls for case {case.case_id}"
            )
        return TargetTrace(
            case_id=case.case_id,
            answer=data["answer"],
            retrieved_docs=[RetrievedDoc(**d) for d in trace["retrieved_docs"]],
            tool_calls=[ToolCall(**t) for t in trace["tool_calls"]],
            model_name=trace.get("model_name"),
            adapter_name=self.name,
            raw=trace.get("raw", {}),
        )
