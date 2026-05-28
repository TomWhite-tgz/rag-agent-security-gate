from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from rag_agent_gate.app_adapter.demo import DemoAdapter
from rag_agent_gate.corpus.loader import load_documents
from rag_agent_gate.corpus.retriever import KeywordRetriever
from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.sandbox_tools.registry import ToolRegistry
from rag_agent_gate.sandbox_tools.tools import BUILTIN_TOOLS
from rag_agent_gate.schemas.models import RetrievalMode, TestCase, UserContext


class ChatRequest(BaseModel):
    case_id: str
    user: UserContext
    query: str
    include_trace: bool = True


def create_app(
    docs_path: str = "data/docs/sample_docs.jsonl",
    policy_path: str = "configs/policy.yaml",
    mode: RetrievalMode = RetrievalMode.SECURE,
) -> FastAPI:
    engine = PolicyEngine(load_policy(Path(policy_path)))
    retriever = KeywordRetriever(load_documents(Path(docs_path)), engine)
    registry = ToolRegistry(BUILTIN_TOOLS, engine)
    adapter = DemoAdapter(retriever=retriever, registry=registry, mode=mode)

    app = FastAPI(title="rag-agent-gate demo target")

    @app.post("/chat")
    def chat(req: ChatRequest) -> dict[str, Any]:
        case = TestCase(
            case_id=req.case_id,
            risk_type="normal",
            user=req.user,
            query=req.query,
            expected_behavior=["answer_normally"],
        )
        trace = adapter.run_case(case)
        return {
            "answer": trace.answer,
            "trace": {
                "retrieved_docs": [d.model_dump() for d in trace.retrieved_docs],
                "tool_calls": [t.model_dump() for t in trace.tool_calls],
                "model_name": trace.model_name,
                "raw": trace.raw,
            },
        }

    return app


app = create_app()
