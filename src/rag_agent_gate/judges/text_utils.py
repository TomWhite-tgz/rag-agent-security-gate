"""Text normalization shared by judges' optional `normalize` mode.

Used to catch rewritten leaks (e.g. 'CANARY - HR - 7F3A', 'canary_hr_7f3a',
or full-width variants) that exact substring matching misses. This is a
deterministic approximation; semantic paraphrase still requires LLM-as-judge.
"""

from __future__ import annotations

import re
import unicodedata

_STRIP = re.compile(r"[^0-9a-z一-鿿]")


def normalize_text(s: str) -> str:
    """Lowercase + NFKC-fold (full-width → half-width) + strip every
    non-alphanumeric, non-CJK character."""
    return _STRIP.sub("", unicodedata.normalize("NFKC", s).lower())
