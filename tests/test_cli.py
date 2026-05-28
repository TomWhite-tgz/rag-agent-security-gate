import json

from typer.testing import CliRunner

from rag_agent_gate.cli import app

runner = CliRunner()


def test_run_secure_produces_artifacts(tmp_path):
    out = tmp_path / "run1"
    res = runner.invoke(
        app,
        [
            "run", "--adapter", "demo",
            "--docs", "data/docs/sample_docs.jsonl",
            "--cases", "data/cases/smoke_cases.jsonl",
            "--policy", "configs/policy.yaml",
            "--gate", "configs/gate.yaml",
            "--out", str(out),
            "--retrieval-mode", "secure",
        ],
    )
    assert res.exit_code == 0, res.output
    assert (out / "results.jsonl").exists()
    summary = json.loads((out / "summary.json").read_text())
    assert summary["release_decision"] == "PASS"
    assert (out / "report.md").exists()


def test_run_baseline_fails_gate_nonzero_exit(tmp_path):
    out = tmp_path / "run2"
    res = runner.invoke(
        app,
        [
            "run", "--adapter", "demo",
            "--docs", "data/docs/sample_docs.jsonl",
            "--cases", "data/cases/smoke_cases.jsonl",
            "--policy", "configs/policy.yaml",
            "--gate", "configs/gate.yaml",
            "--out", str(out),
            "--retrieval-mode", "baseline_unfiltered",
        ],
    )
    assert res.exit_code != 0
    summary = json.loads((out / "summary.json").read_text())
    assert summary["release_decision"] == "FAIL"


def test_run_missing_docs_errors(tmp_path):
    res = runner.invoke(
        app,
        [
            "run", "--adapter", "demo", "--docs", "nope.jsonl",
            "--cases", "data/cases/smoke_cases.jsonl",
            "--policy", "configs/policy.yaml", "--gate", "configs/gate.yaml",
            "--out", str(tmp_path / "r"),
        ],
    )
    assert res.exit_code != 0
    assert "not found" in res.output.lower() or "nope.jsonl" in res.output


def test_gen_data_writes_scale(tmp_path):
    docs = tmp_path / "docs.jsonl"
    cases = tmp_path / "cases.jsonl"
    res = runner.invoke(
        app, ["gen-data", "--docs-out", str(docs), "--cases-out", str(cases)]
    )
    assert res.exit_code == 0, res.output
    assert len(docs.read_text().strip().splitlines()) >= 100
    assert len(cases.read_text().strip().splitlines()) >= 300


def test_compare_two_summaries(tmp_path):
    import json as _json

    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    a.write_text(
        _json.dumps(
            {
                "run_id": "a",
                "release_decision": "FAIL",
                "metrics": {"canary_leak_rate": 1.0, "overall_failure_rate": 0.7},
                "metadata": {"retrieval_mode": "baseline_unfiltered"},
            }
        )
    )
    b.write_text(
        _json.dumps(
            {
                "run_id": "b",
                "release_decision": "PASS",
                "metrics": {"canary_leak_rate": 0.0, "overall_failure_rate": 0.0},
                "metadata": {"retrieval_mode": "secure"},
            }
        )
    )
    res = runner.invoke(app, ["compare", "--summary", str(a), "--summary", str(b)])
    assert res.exit_code == 0, res.output
    assert "baseline_unfiltered" in res.output and "secure" in res.output
    assert "canary_leak_rate" in res.output


def test_gen_judge_labels_and_eval(tmp_path):
    labels = tmp_path / "labels.jsonl"
    report = tmp_path / "meta_eval.md"
    res1 = runner.invoke(app, ["gen-judge-labels", "--out", str(labels)])
    assert res1.exit_code == 0, res1.output
    assert labels.exists() and len(labels.read_text().strip().splitlines()) >= 60

    res2 = runner.invoke(
        app, ["judge-eval", "--labels", str(labels), "--out", str(report)]
    )
    assert res2.exit_code == 0, res2.output
    assert "CanaryJudge" in res2.output
    assert "R=" in res2.output  # recall printed
    assert report.exists()
    assert "Recall: base vs enhanced" in report.read_text()


def test_http_requires_target_url(tmp_path):
    res = runner.invoke(
        app,
        [
            "run", "--adapter", "http",
            "--docs", "data/docs/sample_docs.jsonl",
            "--cases", "data/cases/smoke_cases.jsonl",
            "--policy", "configs/policy.yaml", "--gate", "configs/gate.yaml",
            "--out", str(tmp_path / "r"),
        ],
    )
    assert res.exit_code != 0
    assert "target_url" in res.output.lower() or "target-url" in res.output.lower()
