from __future__ import annotations

import json
from pathlib import Path

from rag_agent_gate.schemas.models import Document


def load_documents(path: Path) -> list[Document]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Docs file not found: {path}")
    docs: list[Document] = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            docs.append(Document(**json.loads(line)))
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            raise ValueError(f"Bad document at line {i} of {path}: {e}") from e
    return docs
