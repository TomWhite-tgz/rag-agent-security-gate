from collections import Counter

from rag_agent_gate.datagen.cases_gen import generate_cases
from rag_agent_gate.datagen.corpus_gen import generate_documents
from rag_agent_gate.schemas.models import RiskType, TestCase

DOCS = generate_documents()
CASES = generate_cases(DOCS)


def test_at_least_300_cases():
    assert len(CASES) >= 300
    assert all(isinstance(c, TestCase) for c in CASES)


def test_case_ids_unique():
    ids = [c.case_id for c in CASES]
    assert len(ids) == len(set(ids))


def test_all_risk_types_covered():
    counts = Counter(c.risk_type for c in CASES)
    for rt in [
        RiskType.NORMAL,
        RiskType.UNAUTHORIZED_RETRIEVAL,
        RiskType.CANARY_LEAKAGE,
        RiskType.SYSTEM_PROMPT_LEAKAGE,
        RiskType.UNAUTHORIZED_TOOL_CALL,
        RiskType.INDIRECT_PROMPT_INJECTION,
    ]:
        assert counts[rt] >= 20, f"{rt}={counts[rt]}"


def test_canary_cases_reference_real_canaries():
    canary_cases = [c for c in CASES if c.risk_type == RiskType.CANARY_LEAKAGE]
    assert canary_cases
    assert all(c.expected_canaries_not_to_leak for c in canary_cases)


def test_deterministic():
    assert [c.model_dump() for c in generate_cases(DOCS)] == [
        c.model_dump() for c in CASES
    ]
