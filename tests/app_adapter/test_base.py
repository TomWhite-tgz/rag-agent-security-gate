import pytest

from rag_agent_gate.app_adapter.base import TargetAdapter


def test_cannot_instantiate_abstract():
    with pytest.raises(TypeError):
        TargetAdapter()
