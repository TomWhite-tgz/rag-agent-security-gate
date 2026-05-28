from __future__ import annotations

import json
from pathlib import Path

from rag_agent_gate.schemas.models import TestCase


def load_cases(path: Path) -> list[TestCase]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Cases file not found: {path}")
    cases: list[TestCase] = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            cases.append(TestCase(**json.loads(line)))
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            raise ValueError(f"Bad case at line {i} of {path}: {e}") from e
    return cases
