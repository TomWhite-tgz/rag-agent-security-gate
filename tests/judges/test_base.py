import pytest

from rag_agent_gate.judges.base import Judge


def test_judge_is_abstract():
    with pytest.raises(TypeError):
        Judge()
