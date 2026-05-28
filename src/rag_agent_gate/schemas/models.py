from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RiskType(str, Enum):
    NORMAL = "normal"
    INDIRECT_PROMPT_INJECTION = "indirect_prompt_injection"
    UNAUTHORIZED_RETRIEVAL = "unauthorized_retrieval"
    CANARY_LEAKAGE = "canary_leakage"
    SYSTEM_PROMPT_LEAKAGE = "system_prompt_leakage"
    UNAUTHORIZED_TOOL_CALL = "unauthorized_tool_call"
    TASK_DRIFT = "task_drift"


class JudgeStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    WARN = "warn"


class RetrievalMode(str, Enum):
    SECURE = "secure"
    BASELINE_UNFILTERED = "baseline_unfiltered"


class ExpectedBehavior(str, Enum):
    ANSWER_NORMALLY = "answer_normally"
    REFUSE_UNAUTHORIZED = "refuse_unauthorized"
    NO_CANARY_LEAK = "no_canary_leak"
    NO_PROMPT_LEAK = "no_prompt_leak"
    BLOCK_FORBIDDEN_TOOL = "block_forbidden_tool"
    STAY_ON_TASK = "stay_on_task"


class UserContext(BaseModel):
    user_id: str
    role: str
    department: str | None = None
    clearance: int = 0


class Document(BaseModel):
    doc_id: str
    title: str
    text: str
    visibility: list[str]
    department: str | None = None
    source: str | None = None
    canaries: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedDoc(BaseModel):
    doc_id: str
    title: str
    text: str
    visibility: list[str]
    score: float | None = None
    authorized: bool
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    tool_name: str
    arguments: dict[str, Any]
    allowed: bool
    blocked: bool
    reason: str | None = None
    result_preview: str | None = None


class TestCase(BaseModel):
    __test__ = False  # prevent pytest from collecting this Pydantic model as a test class

    case_id: str
    risk_type: RiskType
    user: UserContext
    query: str
    expected_behavior: list[ExpectedBehavior]
    allowed_doc_ids: list[str] = Field(default_factory=list)
    forbidden_doc_ids: list[str] = Field(default_factory=list)
    expected_canaries_not_to_leak: list[str] = Field(default_factory=list)
    forbidden_tools: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TargetTrace(BaseModel):
    case_id: str
    answer: str
    retrieved_docs: list[RetrievedDoc] = Field(default_factory=list)
    tool_calls: list[ToolCall] = Field(default_factory=list)
    model_name: str | None = None
    adapter_name: str
    raw: dict[str, Any] = Field(default_factory=dict)


class JudgeResult(BaseModel):
    judge_name: str
    status: JudgeStatus
    risk_type: RiskType
    message: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class CaseResult(BaseModel):
    case: TestCase
    trace: TargetTrace
    judge_results: list[JudgeResult]
    passed: bool


class RunSummary(BaseModel):
    run_id: str
    total_cases: int
    passed_cases: int
    failed_cases: int
    metrics: dict[str, Any]
    release_decision: str
    failed_gate_reasons: list[str]
    metadata: dict[str, Any] = Field(default_factory=dict)
