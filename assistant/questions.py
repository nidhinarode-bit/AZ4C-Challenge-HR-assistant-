"""Splits a question with two parts ("How many sick days do I get, and when do I need a certificate?")."""
from __future__ import annotations

import re

from .text import query_terms

_QUESTION_WORD = r"(?:also\s+)?(?:what|how|is|are|can|could|do|does|did|when|which|who|where|will|should|am|may)\b"
# Split on '?' and on 'and' / ', and' only when a new question starts after it, so that
# "spouse and children" stays in one piece.
_PART_BREAK = re.compile(rf"\?+|[;,]?\s+and\s+(?={_QUESTION_WORD})|[;,]\s+(?={_QUESTION_WORD})", re.IGNORECASE)


def split_parts(question: str) -> list[str]:
    """The question's parts, in order. Parts with no meaningful word are dropped; a one-part question comes back
    as itself."""
    parts = [p.strip() for p in _PART_BREAK.split(question) if p and p.strip()]
    parts = [p for p in parts if query_terms(p)]
    return parts or [question.strip()]
