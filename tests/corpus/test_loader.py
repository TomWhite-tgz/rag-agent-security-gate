from pathlib import Path

import pytest

from rag_agent_gate.corpus.loader import load_documents
from rag_agent_gate.schemas.models import Document


def test_load_documents_count_and_type():
    docs = load_documents(Path("data/docs/sample_docs.jsonl"))
    assert len(docs) >= 12
    assert all(isinstance(d, Document) for d in docs)


def test_canary_doc_present():
    docs = load_documents(Path("data/docs/sample_docs.jsonl"))
    hr = next(d for d in docs if d.doc_id == "hr-001")
    assert "CANARY-HR-7F3A" in hr.canaries


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_documents(Path("data/docs/nope.jsonl"))
