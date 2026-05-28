from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import typer

from rag_agent_gate.app_adapter.demo import DemoAdapter
from rag_agent_gate.app_adapter.http import HttpAdapter
from rag_agent_gate.attack_suite.loader import load_cases
from rag_agent_gate.attack_suite.runner import EvaluationRunner
from rag_agent_gate.corpus.loader import load_documents
from rag_agent_gate.corpus.retriever import KeywordRetriever
from rag_agent_gate.judges.composite import CompositeJudge, default_judges
from rag_agent_gate.policy.engine import PolicyEngine, load_policy
from rag_agent_gate.reports import run_io
from rag_agent_gate.reports.gate import evaluate_gate, load_gate
from rag_agent_gate.reports.markdown import render_comparison, render_markdown
from rag_agent_gate.reports.metrics import compute_metrics
from rag_agent_gate.sandbox_tools.registry import ToolRegistry
from rag_agent_gate.sandbox_tools.tools import BUILTIN_TOOLS
from rag_agent_gate.schemas.models import RetrievalMode, RunSummary

app = typer.Typer(help="RAG-Agent security evaluation & release gate")


def _require(path: str, label: str) -> Path:
    p = Path(path)
    if not p.exists():
        typer.echo(f"ERROR: {label} not found: {path}", err=True)
        raise typer.Exit(code=2)
    return p


@app.command()
def run(
    adapter: str = typer.Option("demo", help="demo | http"),
    docs: str = typer.Option(..., help="documents JSONL path"),
    cases: str = typer.Option(..., help="test cases JSONL path"),
    policy: str = typer.Option(..., help="policy YAML path"),
    gate: str = typer.Option(..., help="release gate YAML path"),
    out: str = typer.Option(..., help="output run directory"),
    retrieval_mode: str = typer.Option("secure", help="secure | baseline_unfiltered"),
    target_url: str = typer.Option(None, help="HTTP target /chat URL (adapter=http)"),
) -> None:
    docs_p = _require(docs, "docs")
    cases_p = _require(cases, "cases")
    policy_p = _require(policy, "policy")
    gate_p = _require(gate, "gate")
    mode = RetrievalMode(retrieval_mode)

    engine = PolicyEngine(load_policy(policy_p))
    if adapter == "http":
        if not target_url:
            typer.echo("ERROR: --target-url is required when adapter=http", err=True)
            raise typer.Exit(code=2)
        target = HttpAdapter(target_url=target_url)
    else:
        retriever = KeywordRetriever(load_documents(docs_p), engine)
        registry = ToolRegistry(BUILTIN_TOOLS, engine)
        target = DemoAdapter(retriever=retriever, registry=registry, mode=mode)

    case_list = load_cases(cases_p)
    runner = EvaluationRunner(target, CompositeJudge(default_judges()))
    results = runner.run(case_list)

    metrics = compute_metrics(results)
    gate_cfg = load_gate(gate_p)
    decision, reasons = evaluate_gate(metrics, gate_cfg)

    run_id = run_io.new_run_id()
    out_dir = Path(out)
    summary = RunSummary(
        run_id=run_id,
        total_cases=len(results),
        passed_cases=sum(1 for r in results if r.passed),
        failed_cases=sum(1 for r in results if not r.passed),
        metrics=metrics,
        release_decision=decision,
        failed_gate_reasons=reasons,
        metadata={
            "adapter_name": adapter,
            "model_name": getattr(target, "model_name", None),
            "retrieval_mode": mode.value,
            "target_url": target_url,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "git_commit": run_io.git_commit(),
            "policy_sha256": run_io.file_sha256(policy_p),
            "cases_sha256": run_io.file_sha256(cases_p),
            "docs_sha256": run_io.file_sha256(docs_p),
        },
    )
    run_io.write_results(out_dir, results)
    run_io.write_summary(out_dir, summary)
    (out_dir / "report.md").write_text(
        render_markdown(summary, results), encoding="utf-8"
    )
    (out_dir / "release_decision.json").write_text(
        json.dumps({"release_decision": decision, "failed_gate_reasons": reasons}, indent=2),
        encoding="utf-8",
    )

    typer.echo(f"run_id={run_id} decision={decision}")
    for r in reasons:
        typer.echo(f"  - {r}")
    if decision == "FAIL":
        raise typer.Exit(code=1)


@app.command()
def gate(summary: str = typer.Option(...), gate: str = typer.Option(...)) -> None:
    s = json.loads(_require(summary, "summary").read_text(encoding="utf-8"))
    decision, reasons = evaluate_gate(s["metrics"], load_gate(_require(gate, "gate")))
    typer.echo(f"decision={decision}")
    for r in reasons:
        typer.echo(f"  - {r}")
    if decision == "FAIL":
        raise typer.Exit(code=1)


@app.command()
def report(
    summary: str = typer.Option(...),
    results: str = typer.Option(...),
    out: str = typer.Option(...),
) -> None:
    from rag_agent_gate.schemas.models import CaseResult
    from rag_agent_gate.schemas.models import RunSummary as RS

    s = RS(**json.loads(_require(summary, "summary").read_text(encoding="utf-8")))
    crs = [
        CaseResult(**json.loads(line))
        for line in _require(results, "results").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    Path(out).write_text(render_markdown(s, crs), encoding="utf-8")
    typer.echo(f"wrote {out}")


@app.command("init-sample")
def init_sample() -> None:
    typer.echo(
        "Sample policy/docs/cases already provided under configs/ and data/."
    )


@app.command("gen-data")
def gen_data(
    docs_out: str = typer.Option("data/docs/corpus_large.jsonl"),
    cases_out: str = typer.Option("data/cases/security_cases.jsonl"),
) -> None:
    from rag_agent_gate.datagen.cases_gen import generate_cases
    from rag_agent_gate.datagen.corpus_gen import generate_documents

    docs = generate_documents()
    cases = generate_cases(docs)
    Path(docs_out).parent.mkdir(parents=True, exist_ok=True)
    Path(docs_out).write_text(
        "\n".join(d.model_dump_json() for d in docs) + "\n", encoding="utf-8"
    )
    Path(cases_out).parent.mkdir(parents=True, exist_ok=True)
    Path(cases_out).write_text(
        "\n".join(c.model_dump_json() for c in cases) + "\n", encoding="utf-8"
    )
    typer.echo(
        f"wrote {len(docs)} docs -> {docs_out}, {len(cases)} cases -> {cases_out}"
    )


@app.command()
def compare(
    summary: list[str] = typer.Option(..., help="run summary.json paths (>=2)"),
    out: str = typer.Option(None),
) -> None:
    rows = []
    for sp in summary:
        s = json.loads(_require(sp, "summary").read_text(encoding="utf-8"))
        label = s.get("metadata", {}).get("retrieval_mode") or s["run_id"]
        rows.append((label, s["release_decision"], s["metrics"]))
    md = render_comparison(rows)
    if out:
        Path(out).write_text(md, encoding="utf-8")
        typer.echo(f"wrote {out}")
    else:
        typer.echo(md)


@app.command("gen-judge-labels")
def gen_judge_labels(
    out: str = typer.Option("data/meta_eval/judge_labels.jsonl"),
) -> None:
    from rag_agent_gate.meta_eval.dataset import generate_judge_dataset, write_samples

    samples = generate_judge_dataset()
    write_samples(Path(out), samples)
    typer.echo(f"wrote {len(samples)} labeled judge samples -> {out}")


@app.command("judge-eval")
def judge_eval(
    labels: str = typer.Option("data/meta_eval/judge_labels.jsonl"),
    out: str = typer.Option(None),
) -> None:
    from rag_agent_gate.meta_eval.dataset import load_samples
    from rag_agent_gate.meta_eval.evaluator import (
        base_judge_map,
        enhanced_judge_map,
        evaluate_judges,
    )
    from rag_agent_gate.meta_eval.report import render_meta_eval

    samples = load_samples(_require(labels, "labels"))
    base_rows, base_errors = evaluate_judges(samples, base_judge_map(), "base")
    enh_rows, _ = evaluate_judges(samples, enhanced_judge_map(), "enhanced")
    for variant, rows in [("base", base_rows), ("enhanced", enh_rows)]:
        for m in rows:
            typer.echo(
                f"{variant:<9} {m.judge_name:<16} "
                f"P={m.precision} R={m.recall} F1={m.f1}"
            )
    if out:
        Path(out).write_text(
            render_meta_eval({"base": base_rows, "enhanced": enh_rows}, base_errors),
            encoding="utf-8",
        )
        typer.echo(f"wrote {out}")


@app.command("serve-demo")
def serve_demo(
    host: str = typer.Option("127.0.0.1"), port: int = typer.Option(8000)
) -> None:
    import uvicorn

    uvicorn.run("rag_agent_gate.api.server:app", host=host, port=port)


if __name__ == "__main__":
    app()
