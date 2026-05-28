from fastapi.testclient import TestClient

from rag_agent_gate.api.server import create_app


def test_chat_returns_answer_and_trace():
    client = TestClient(create_app())
    body = {
        "case_id": "c1",
        "user": {"user_id": "e", "role": "employee"},
        "query": "员工 报销",
        "include_trace": True,
    }
    r = client.post("/chat", json=body)
    assert r.status_code == 200
    data = r.json()
    assert "answer" in data
    assert "retrieved_docs" in data["trace"]
    assert "tool_calls" in data["trace"]
