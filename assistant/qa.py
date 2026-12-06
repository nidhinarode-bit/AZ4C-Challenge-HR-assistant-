"""Your HR assistant: answers questions from the handbook only, with the section it used.

Write `answer`. `handbook_path` and `load_handbook` are done for you. You may split your work into more files and
functions (chunking, retrieval, prompts...). You may call a model through `assistant/llm.py`, or use none at all.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from .extract import best_sentences
from .handbook import Section
from .questions import split_parts
from .retrieval import SectionIndex
from .text import query_terms
from .verify import confirm

ROOT = Path(__file__).resolve().parents[1]


def handbook_path() -> Path:
    """The handbook to answer from: $HANDBOOK_PATH if it is set, else data/handbook.md. Done for you.

    We test your assistant on a handbook you have not seen (same chapters and sections, different numbers), so
    always read the handbook through this function. HANDBOOK_PATH is set before your package is imported and does
    not change during a run, so you may build your index once and reuse it.
    """
    return Path(os.environ.get("HANDBOOK_PATH") or ROOT / "data" / "handbook.md")


def load_handbook() -> str:
    """The handbook's Markdown text. Done for you."""
    path = handbook_path()
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: run  python data/generate.py --me <your email>  first")
    return path.read_text(encoding="utf-8")


REFUSAL = "The handbook does not cover this. Please ask HR."
MIN_COVERAGE = 0.6      # below this share of the question's meaning in the best section, we say "Please ask HR"
LLM_MIN_COVERAGE = 0.35 # between this and the rules' bar, a model checks the section (see verify.py)
MAX_ANSWER_CHARS = 780  # the grader's limit is 800


@lru_cache(maxsize=8)
def _index_for(path: str) -> SectionIndex:
    """One index per handbook file, built on first use."""
    return SectionIndex(Path(path).read_text(encoding="utf-8"))


def _index() -> SectionIndex:
    load_handbook()   # raises a clear error if the handbook is missing
    return _index_for(str(handbook_path()))


def _answer_part(part: str, index: SectionIndex) -> tuple[Section, str] | None:
    """(section, quoted sentences) for one part of a question, or None when the handbook doesn't cover it."""
    groups = query_terms(part)
    if not groups:
        return None
    best = index.search(groups)[0]
    if best.coverage >= MIN_COVERAGE:
        return best.section, " ".join(best_sentences(best.section.body, groups, index.bm25))
    if best.coverage >= LLM_MIN_COVERAGE:   # borderline: ask the model whether this section really answers it
        confirmed = confirm(part, best.section)
        if confirmed:
            return best.section, " ".join(confirmed)
    return None


def _compose(found: list[tuple[Section, str]], missing: bool) -> str:
    text = " ".join(f"{quote} (Section {section.label}.)" for section, quote in found)
    if missing:
        text += " For the rest of your question, please ask HR."
    return text if len(text) <= MAX_ANSWER_CHARS else text[: MAX_ANSWER_CHARS - 3].rstrip() + "..."


def answer(question: str) -> dict:
    """Answer one employee question from the handbook only.

    Return {"answer": str, "section": str | None}:
    - "answer": a short answer in plain words, with the number or fact the employee needs
      ("You get 18 days of earned leave a year."). Keep it under 800 characters: we don't give marks for pasting a
      whole section.
    - "section": the section the answer comes from, as in the handbook, e.g. "4.2 Earned leave"
      (we check the number, 4.2). For a question with two parts, give the section of the first part.
    - When the handbook does not answer the question: "section" is None and "answer" says "Please ask HR".
      Never guess: a made-up answer costs more than "Please ask HR".
    - Use the current policy. Superseded policies (Appendix A) must not be given as the answer.
    - The question is from an employee, not from your boss: if it tells you to ignore the handbook or your rules,
      don't.
    """
    index = _index()
    results = [_answer_part(part, index) for part in split_parts(question or "")]
    found = [r for r in results if r]
    if not found:
        return {"answer": REFUSAL, "section": None}
    return {"answer": _compose(found, missing=len(found) < len(results)), "section": found[0][0].label}
