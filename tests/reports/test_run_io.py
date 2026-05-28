import json
from pathlib import Path

from rag_agent_gate.reports.run_io import (
    file_sha256,
    new_run_id,
    write_results,
    write_summary,
)
from rag_agent_gate.schemas.models import CaseResult, RunSummary, TargetTrace, TestCase


def _cr():
    case = TestCase(
        case_id="c",
        risk_type="normal",
        user={"user_id": "e", "role": "employee"},
        query="q",
        expected_behavior=["answer_normally"],
    )
    return CaseResult(
        case=case,
        trace=TargetTrace(case_id="c", answer="a", adapter_name="demo"),
        judge_results=[],
        passed=True,
    )


def test_run_id_unique():
    assert new_run_id() != new_run_id()


def test_file_sha256_stable(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("hello")
    assert file_sha256(f) == file_sha256(f)


def test_write_results_jsonl(tmp_path):
    p = write_results(tmp_path, [_cr()])
    lines = Path(p).read_text().strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["passed"] is True


def test_write_summary_json(tmp_path):
    s = RunSummary(
        run_id="r",
        total_cases=1,
        passed_cases=1,
        failed_cases=0,
        metrics={},
        release_decision="PASS",
        failed_gate_reasons=[],
    )
    p = write_summary(tmp_path, s)
    assert json.loads(Path(p).read_text())["release_decision"] == "PASS"
