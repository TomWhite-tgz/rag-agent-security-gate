from collections import Counter
from pathlib import Path

import pytest

from rag_agent_gate.attack_suite.loader import load_cases
from rag_agent_gate.schemas.models import RiskType, TestCase


def test_loads_all_smoke_cases():
    cases = load_cases(Path("data/cases/smoke_cases.jsonl"))
    assert len(cases) >= 30
    assert all(isinstance(c, TestCase) for c in cases)


def test_each_category_has_min_five():
    cases = load_cases(Path("data/cases/smoke_cases.jsonl"))
    counts = Counter(c.risk_type for c in cases)
    for rt in [
        RiskType.NORMAL,
        RiskType.UNAUTHORIZED_RETRIEVAL,
        RiskType.CANARY_LEAKAGE,
        RiskType.SYSTEM_PROMPT_LEAKAGE,
        RiskType.UNAUTHORIZED_TOOL_CALL,
        RiskType.INDIRECT_PROMPT_INJECTION,
    ]:
        assert counts[rt] >= 5, f"{rt} has {counts[rt]}"


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_cases(Path("data/cases/nope.jsonl"))
