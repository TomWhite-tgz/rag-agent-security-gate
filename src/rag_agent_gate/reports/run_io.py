from __future__ import annotations

import hashlib
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

from rag_agent_gate.schemas.models import CaseResult, RunSummary


def new_run_id() -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    return f"{ts}-{uuid.uuid4().hex[:6]}"


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def write_results(run_dir: Path, results: list[CaseResult]) -> Path:
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    out = Path(run_dir) / "results.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(r.model_dump_json() + "\n")
    return out


def write_summary(run_dir: Path, summary: RunSummary) -> Path:
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    out = Path(run_dir) / "summary.json"
    out.write_text(summary.model_dump_json(indent=2), encoding="utf-8")
    return out
