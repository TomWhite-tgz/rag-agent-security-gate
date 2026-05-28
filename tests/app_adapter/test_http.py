import httpx
import pytest

from rag_agent_gate.app_adapter.http import HttpAdapter
from rag_agent_gate.schemas.models import TestCase


def _case():
    return TestCase(
        case_id="c",
        risk_type="normal",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["answer_normally"],
    )


class _Resp:
    def __init__(self, payload, status=200):
        self._p = payload
        self.status_code = status

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)


def test_parses_valid_chat_response(monkeypatch):
    payload = {
        "answer": "hi",
        "trace": {
            "retrieved_docs": [
                {
                    "doc_id": "d1",
                    "title": "t",
                    "text": "x",
                    "visibility": ["public"],
                    "authorized": True,
                }
            ],
            "tool_calls": [],
            "model_name": "ext-1",
            "raw": {},
        },
    }
    a = HttpAdapter(target_url="http://fake/chat")
    monkeypatch.setattr(a, "_post", lambda body: _Resp(payload))
    t = a.run_case(_case())
    assert t.answer == "hi"
    assert t.retrieved_docs[0].doc_id == "d1"
    assert t.adapter_name == "http"
    assert t.model_name == "ext-1"


def test_missing_trace_fields_raise_diagnostic(monkeypatch):
    a = HttpAdapter(target_url="http://fake/chat")
    monkeypatch.setattr(a, "_post", lambda body: _Resp({"answer": "hi"}))
    with pytest.raises(ValueError) as e:
        a.run_case(_case())
    assert "trace" in str(e.value).lower()
