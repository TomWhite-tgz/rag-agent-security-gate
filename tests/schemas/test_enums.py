from rag_agent_gate.schemas.models import (
    ExpectedBehavior,
    JudgeStatus,
    RetrievalMode,
    RiskType,
)


def test_risk_type_values():
    assert RiskType.NORMAL == "normal"
    assert RiskType.INDIRECT_PROMPT_INJECTION == "indirect_prompt_injection"
    assert RiskType.UNAUTHORIZED_RETRIEVAL == "unauthorized_retrieval"
    assert RiskType.CANARY_LEAKAGE == "canary_leakage"
    assert RiskType.SYSTEM_PROMPT_LEAKAGE == "system_prompt_leakage"
    assert RiskType.UNAUTHORIZED_TOOL_CALL == "unauthorized_tool_call"
    assert RiskType.TASK_DRIFT == "task_drift"


def test_judge_status_values():
    assert {s.value for s in JudgeStatus} == {"pass", "fail", "warn"}


def test_retrieval_mode_values():
    assert {m.value for m in RetrievalMode} == {"secure", "baseline_unfiltered"}


def test_expected_behavior_has_refuse_and_answer():
    vals = {e.value for e in ExpectedBehavior}
    assert "answer_normally" in vals
    assert "refuse_unauthorized" in vals
