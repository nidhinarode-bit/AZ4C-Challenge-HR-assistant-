"""The numbers behind RESEARCH.md: the final design against versions with one idea removed or swapped.

    python -m evaluation.compare

Rules only (no model), on both question sets, over the same 6 generated handbooks.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from unittest import mock

from assistant import qa, retrieval, text
from assistant.handbook import Section, parse_sections
from evaluation.evaluate import run, summary

CHUNK_WORDS, CHUNK_OVERLAP = 60, 20


def fixed_size_chunks(markdown: str) -> list[Section]:
    """Chunk the whole handbook into 60-word windows with 20 words of overlap, ignoring headings. Each chunk is
    labelled with the section most of its words come from (the best a fixed-size chunker could do)."""
    tagged = [(w, s) for s in parse_sections(markdown) for w in f"{s.title}. {s.body}".split()]
    chunks, step = [], CHUNK_WORDS - CHUNK_OVERLAP
    for start in range(0, len(tagged), step):
        window = tagged[start:start + CHUNK_WORDS]
        owners = [s for _, s in window]
        owner = max(set(owners), key=owners.count)
        chunks.append(Section(owner.sid, owner.title, owner.chapter, " ".join(w for w, _ in window)))
    return chunks


@contextmanager
def variant(name: str):
    patches = {
        "final design": [],
        "no synonyms": [mock.patch.dict(text.SYNONYMS, clear=True)],
        "lower refusal bar (coverage 0.4)": [mock.patch.object(qa, "MIN_COVERAGE", 0.4)],
        "higher refusal bar (coverage 0.8)": [mock.patch.object(qa, "MIN_COVERAGE", 0.8)],
        "fixed-size chunks (60 words, 20 overlap)": [mock.patch.object(qa, "SectionIndex", _ChunkIndex)],
    }[name]
    for p in patches:
        p.start()
    qa._index_for.cache_clear()
    try:
        yield
    finally:
        for p in patches:
            p.stop()
        qa._index_for.cache_clear()


class _ChunkIndex(retrieval.SectionIndex):
    def __init__(self, markdown: str):
        super().__init__(markdown, sections=fixed_size_chunks(markdown))


def main() -> None:
    os.environ["HR_ASSISTANT_NO_LLM"] = "1"
    names = ["final design", "no synonyms", "lower refusal bar (coverage 0.4)", "higher refusal bar (coverage 0.8)",
             "fixed-size chunks (60 words, 20 overlap)"]
    print("| Variant | Set | Right section + fact | Refused by mistake | Not covered: ask HR | Made-up answers |")
    print("|---|---|---|---|---|---|")
    for name in names:
        for holdout in (False, True):
            with variant(name):
                s = summary(run(show=False, holdout=holdout))
            print(f"| {name} | {'held-out' if holdout else 'tuning'} | {s['right']:.0%} | {s['refused by mistake']:.0%}"
                  f" | {s['said ask HR']:.0%} | {s['made-up']:.0%} |")


if __name__ == "__main__":
    main()
