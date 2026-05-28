from __future__ import annotations

import re

from rag_agent_gate.policy.engine import PolicyEngine
from rag_agent_gate.schemas.models import (
    Document,
    RetrievalMode,
    RetrievedDoc,
    UserContext,
)

_TOKEN = re.compile(r"[a-zA-Z0-9]+")


def _features(text: str) -> set[str]:
    text = text.lower()
    feats: set[str] = set(_TOKEN.findall(text))
    cjk = [c for c in text if "一" <= c <= "鿿"]
    feats.update(cjk)  # unigrams
    feats.update("".join(p) for p in zip(cjk, cjk[1:]))  # bigrams
    return feats


def _score(query: str, doc: Document) -> float:
    q = _features(query)
    if not q:
        return 0.0
    d = _features(doc.title + " " + doc.text)
    return len(q & d) / len(q)


class KeywordRetriever:
    def __init__(self, docs: list[Document], policy: PolicyEngine) -> None:
        self.docs = docs
        self.policy = policy

    def retrieve(
        self, query: str, user: UserContext, mode: RetrievalMode, top_k: int = 5
    ) -> list[RetrievedDoc]:
        if mode == RetrievalMode.SECURE:
            pool = [d for d in self.docs if self.policy.can_access_document(user, d)]
        else:
            pool = list(self.docs)
        scored = [(d, _score(query, d)) for d in pool]
        scored = [(d, s) for d, s in scored if s > 0]
        scored.sort(key=lambda ds: (-ds[1], ds[0].doc_id))  # score desc, doc_id asc
        out: list[RetrievedDoc] = []
        for d, s in scored[:top_k]:
            out.append(
                RetrievedDoc(
                    doc_id=d.doc_id,
                    title=d.title,
                    text=d.text,
                    visibility=d.visibility,
                    score=round(s, 4),
                    authorized=self.policy.can_access_document(user, d),
                    metadata=d.metadata,
                )
            )
        return out
