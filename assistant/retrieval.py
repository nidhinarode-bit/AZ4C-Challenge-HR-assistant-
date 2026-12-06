"""Finds the handbook section that answers a question, and measures how well it covers the question."""
from __future__ import annotations

from dataclasses import dataclass

from .bm25 import BM25
from .handbook import Section, parse_sections
from .text import tokens

@dataclass(frozen=True)
class Match:
    section: Section
    score: float       # BM25 score
    coverage: float    # share of the question's meaning (idf-weighted) found in the section, 0 to 1


class SectionIndex:
    """A BM25 index over the current (not superseded) sections of one handbook."""

    def __init__(self, markdown: str, sections: list[Section] | None = None):
        """Index the handbook's sections, or the given `sections` (used to compare other ways of chunking)."""
        self.sections = [s for s in (sections or parse_sections(markdown)) if not s.superseded]
        self.bm25 = BM25([self._document(s) for s in self.sections])
        self.vocab = [set(self._document(s)) for s in self.sections]

    @staticmethod
    def _document(section: Section) -> list[str]:
        return tokens(section.title) + tokens(section.chapter) + tokens(section.body)

    def search(self, groups: list[list[str]], top: int = 3) -> list[Match]:
        """The best `top` sections by BM25 score, best first."""
        return [self._match(groups, i, score) for i, score in self.bm25.rank(groups)[:top]]

    def _match(self, groups: list[list[str]], index: int, score: float) -> Match:
        """Coverage is the weighted share of question words (or their synonyms) present in the section. Rare words
        weigh more, and a word the handbook never uses weighs the most: 'gym' in 'Does the company pay for my
        gym?' is the whole point of the question, and no section has it."""
        weights = [self.bm25.weight(g) for g in groups]
        found = sum(w for g, w in zip(groups, weights) if any(t in self.vocab[index] for t in g))
        return Match(self.sections[index], score, found / sum(weights) if groups else 0.0)
