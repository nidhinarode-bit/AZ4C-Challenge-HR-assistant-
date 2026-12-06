"""Okapi BM25, written out in full so every number in a ranking can be explained."""
from __future__ import annotations

import math
from collections import Counter


class BM25:
    """Ranks documents (lists of tokens) for a query.

    score(q, d) = sum over query terms t of  idf(t) * tf(t, d) * (k1 + 1) / (tf(t, d) + k1 * (1 - b + b * |d| / avgdl))
    k1 limits how much repeating a word helps; b controls how much long documents are penalised.
    """

    def __init__(self, documents: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.term_counts = [Counter(doc) for doc in documents]
        self.lengths = [len(doc) for doc in documents]
        self.avg_length = sum(self.lengths) / max(len(documents), 1)
        doc_freq = Counter(term for doc in documents for term in set(doc))
        n = len(documents)
        self.idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5)) for t, df in doc_freq.items()}
        self.max_idf = math.log(1 + (n + 0.5) / 0.5)   # what a word found in no document would get

    def term_score(self, term: str, index: int) -> float:
        tf = self.term_counts[index].get(term, 0)
        if not tf:
            return 0.0
        norm = self.k1 * (1 - self.b + self.b * self.lengths[index] / self.avg_length)
        return self.idf[term] * tf * (self.k1 + 1) / (tf + norm)

    def score(self, groups: list[list[str]], index: int) -> float:
        """Query score for one document. Each group (a word and its synonyms) counts once: its best term."""
        return sum(max(self.term_score(t, index) for t in group) for group in groups)

    def rank(self, groups: list[list[str]]) -> list[tuple[int, float]]:
        """(document index, score), best first."""
        scores = [(i, self.score(groups, i)) for i in range(len(self.term_counts))]
        return sorted(scores, key=lambda pair: pair[1], reverse=True)

    def weight(self, group: list[str]) -> float:
        """How informative a word group is: the idf of its rarest known term, or the maximum if none is known."""
        known = [self.idf[t] for t in group if t in self.idf]
        return max(known) if known else self.max_idf
