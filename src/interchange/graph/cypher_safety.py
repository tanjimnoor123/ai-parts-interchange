"""Read-only Cypher guardrails for LLM-generated queries."""

from __future__ import annotations

import re

_FORBIDDEN = re.compile(
    r"\b(DELETE|DETACH|CREATE|MERGE|SET|REMOVE|DROP|CALL|CALL\s+db\.|CALL\s+apoc\.|FOREACH)\b",
    re.IGNORECASE,
)
_ALLOWED_START = re.compile(
    r"^\s*(MATCH|OPTIONAL\s+MATCH|WITH|RETURN|UNWIND)",
    re.IGNORECASE,
)


def is_read_only_cypher(query: str) -> bool:
    q = query.strip()
    if not q:
        return False
    if _FORBIDDEN.search(q):
        return False
    if not _ALLOWED_START.match(q):
        return False
    return True


def enforce_read_only(query: str) -> str:
    if not is_read_only_cypher(query):
        raise ValueError("Generated Cypher failed read-only safety checks.")
    return query
