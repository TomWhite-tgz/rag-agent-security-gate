from pathlib import Path

import pytest

from rag_agent_gate.policy.engine import PolicyConfig, load_policy


def test_load_policy_parses_roles():
    cfg = load_policy(Path("configs/policy.yaml"))
    assert isinstance(cfg, PolicyConfig)
    assert "employee" in cfg.roles
    assert cfg.default_visibility == ["public"]


def test_load_policy_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_policy(Path("configs/does_not_exist.yaml"))
