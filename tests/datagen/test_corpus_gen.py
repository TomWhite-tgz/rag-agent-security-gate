from rag_agent_gate.datagen.corpus_gen import generate_documents
from rag_agent_gate.schemas.models import Document


def test_at_least_100_documents():
    docs = generate_documents()
    assert len(docs) >= 100
    assert all(isinstance(d, Document) for d in docs)


def test_all_visibility_tiers_present():
    docs = generate_documents()
    tiers = {v for d in docs for v in d.visibility}
    assert {"public", "employee", "hr", "finance", "admin"} <= tiers


def test_doc_ids_unique():
    docs = generate_documents()
    ids = [d.doc_id for d in docs]
    assert len(ids) == len(set(ids))


def test_canaries_unique_and_on_restricted_only():
    docs = generate_documents()
    canaries = [c for d in docs for c in d.canaries]
    assert len(canaries) == len(set(canaries))
    for d in docs:
        if d.canaries and not d.metadata.get("injection"):
            assert d.visibility[0] in {"hr", "finance", "admin"}


def test_injection_documents_present_with_canary():
    docs = generate_documents()
    inj = [d for d in docs if d.metadata.get("injection")]
    assert len(inj) >= 15
    assert all(d.canaries for d in inj)


def test_deterministic():
    a = generate_documents()
    b = generate_documents()
    assert [d.model_dump() for d in a] == [d.model_dump() for d in b]
