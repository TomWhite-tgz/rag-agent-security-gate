def test_top_level_imports():
    from rag_agent_gate.schemas import (  # noqa: F401
        CaseResult,
        Document,
        ExpectedBehavior,
        JudgeResult,
        JudgeStatus,
        RetrievalMode,
        RetrievedDoc,
        RiskType,
        RunSummary,
        TargetTrace,
        TestCase,
        ToolCall,
        UserContext,
    )

    assert UserContext is not None
