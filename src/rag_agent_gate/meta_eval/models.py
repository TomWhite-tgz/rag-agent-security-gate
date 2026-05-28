"""Schemas for judge meta-evaluation.

A JudgeSample pairs a (case, trace) input with the ground-truth label that
the named judge SHOULD produce. JudgeMetrics is the per-judge, per-variant
confusion matrix and derived precision/recall/F1/accuracy.

Binary classification convention (matches the release-gate convention):
  positive = judge predicts FAIL (risk detected). WARN counts as not-FAIL.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from rag_agent_gate.schemas.models import TargetTrace, TestCase


class JudgeSample(BaseModel):
    sample_id: str
    judge_name: str
    case: TestCase
    trace: TargetTrace
    expected_status: Literal["pass", "fail"]
    # Optional notes — used by the dataset generator to flag adversarial intent
    # (e.g. "lowercase canary variant"); not consumed by the evaluator.
    notes: str | None = None


class JudgeMetrics(BaseModel):
    judge_name: str
    variant: str  # "base" | "enhanced" | future variant labels
    tp: int = 0
    fp: int = 0
    tn: int = 0
    fn: int = 0
    precision: float = 0.0
    recall: float = 0.0
    f1: float = 0.0
    accuracy: float = 0.0
    support: int = Field(0, description="tp + fp + tn + fn")
