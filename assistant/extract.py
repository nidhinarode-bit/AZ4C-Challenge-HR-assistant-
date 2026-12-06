"""Picks the sentences of a section that answer the question, so the reply is short and quotes the handbook."""
from __future__ import annotations

import re

from .bm25 import BM25
from .text import stem, words

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z₹\d])")
_LIST_MARK = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")
_FACT = re.compile(r"\d|\b(?:january|february|march|april|may|june|july|august|september|october|november|"
                   r"december|monday|tuesday|wednesday|thursday|friday)\b", re.IGNORECASE)
SECOND_SENTENCE_RATIO = 0.75   # a second sentence is added if it scores at least this share of the best
FACT_BONUS = 0.5               # most questions ask for a number, a month or a day
EXAMPLE_PENALTY = 1.5         # worked examples quote made-up cases, not the rule itself


def sentences(body: str) -> list[str]:
    """Split a section body into quotable units: sentences, list items and table rows."""
    units = []
    for line in body.splitlines():
        line = _LIST_MARK.sub("", line).strip()
        if line:
            units += [s.strip() for s in _SENTENCE_END.split(line) if s.strip()]
    return units


def best_sentences(body: str, groups: list[list[str]], bm25: BM25) -> list[str]:
    """The sentences that best answer the question, in handbook order:
    - the best-scoring sentence (on a tie, the earlier one: handbooks state the rule before its details);
    - a second one if it scores nearly as well;
    - if neither holds a fact (number, month, day), the best sentence that does."""
    units = sentences(body)
    if not units:
        return []
    ranked = sorted(range(len(units)), key=lambda i: (-_score(units[i], groups, bm25), i))
    best = _score(units[ranked[0]], groups, bm25)
    chosen = [i for i in ranked[:2] if _score(units[i], groups, bm25) >= best * SECOND_SENTENCE_RATIO]
    if not any(_FACT.search(units[i]) for i in chosen):
        with_fact = [i for i in ranked if _FACT.search(units[i])]
        chosen += with_fact[:1]
    return [units[i] for i in sorted(set(chosen))]


def _score(unit: str, groups: list[list[str]], bm25: BM25) -> float:
    unit_terms = {stem(w) for w in words(unit)}
    matched = sum(bm25.weight(g) for g in groups if any(t in unit_terms for t in g))
    bonus = FACT_BONUS if _FACT.search(unit) else 0.0
    penalty = EXAMPLE_PENALTY if unit.startswith("Example") else 0.0
    return matched + bonus - penalty
