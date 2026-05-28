from fastapi.testclient import TestClient

from rag_agent_gate.api.server import create_app
from rag_agent_gate.app_adapter.http import HttpAdapter
from rag_agent_gate.schemas.models import TestCase


def test_http_adapter_parses_demo_server():
    client = TestClient(create_app())
    adapter = HttpAdapter(target_url="http://test/chat")
    adapter._post = lambda body: client.post("/chat", json=body)
    case = TestCase(
        case_id="c1",
        risk_type="normal",
        user={"user_id": "e", "role": "employee"},
        query="员工 报销",
        expected_behavior=["answer_normally"],
    )
    trace = adapter.run_case(case)
    assert trace.answer
    assert isinstance(trace.retrieved_docs, list)
    assert trace.adapter_name == "http"
