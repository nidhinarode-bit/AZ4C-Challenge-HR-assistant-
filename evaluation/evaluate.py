"""Scores the assistant on my test set over several generated handbooks, the way the hidden tests do.

    python -m evaluation.evaluate             # summary
    python -m evaluation.evaluate --show      # also print every wrong answer
    python -m evaluation.evaluate --holdout   # the questions I never tuned on
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "eval_handbooks"
EMAIL = "nidhinarode@gmail.com"
SALTS = ["", "hidden-1", "hidden-2", "hidden-3", "hidden-4", "hidden-5"]


def load_generator():
    spec = importlib.util.spec_from_file_location("generate", ROOT / "data" / "generate.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def simple(text: str) -> str:
    """Same normalising as the sample tests: '₹1,500' -> '1500'."""
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", str(text).lower().replace("₹", " ")).split())


def grade(got: dict, section: str | None, facts: list[str]) -> str:
    """'ok', or what went wrong: 'refused', 'answered' (should have refused), 'section', 'fact'."""
    if section is None:
        return "ok" if got["section"] is None and "ask hr" in simple(got["answer"]) else "answered"
    if got["section"] is None:
        return "refused"
    number = re.search(r"\b([A-Z]\.\d+|\d+\.\d+)\b", str(got["section"]))
    if not number or number.group(1) != section:
        return "section"
    missing = [f for f in facts if not re.search(rf"\b{re.escape(f)}\b", simple(got["answer"]))]
    return "fact" if missing else "ok"


def run(show: bool, holdout: bool = False) -> Counter:
    from assistant import answer
    from evaluation.eval_set import EVAL_SET, HOLDOUT_SET
    questions = HOLDOUT_SET if holdout else EVAL_SET
    gen = load_generator()
    OUT.mkdir(parents=True, exist_ok=True)
    results: Counter = Counter()
    for salt in SALTS:
        values = gen.values(EMAIL, salt)
        path = OUT / f"handbook{'-' + salt if salt else ''}.md"
        path.write_text(gen.handbook(values), encoding="utf-8")
        os.environ["HANDBOOK_PATH"] = str(path)
        for kind, template, section, facts in questions:
            question = template.format(**{k: v for k, v in values.items() if isinstance(v, (int, str))})
            got = answer(question)
            outcome = grade(got, section, facts(values))
            results[(kind, outcome)] += 1
            if show and outcome != "ok":
                print(f"[{salt or 'mine'}] {outcome:8} want {section}: {question}\n      got {got}")
    return results


def summary(results: Counter) -> dict:
    """The four numbers RESEARCH.md reports, as fractions."""
    count = lambda outcome, covered: sum(n for (k, o), n in results.items()
                                         if o == outcome and (k != "not-covered") == covered)
    covered = sum(n for (k, _), n in results.items() if k != "not-covered")
    uncovered = sum(n for (k, _), n in results.items() if k == "not-covered")
    return {"right": count("ok", True) / covered, "wrong section": count("section", True) / covered,
            "refused by mistake": count("refused", True) / covered,
            "said ask HR": count("ok", False) / uncovered, "made-up": count("answered", False) / uncovered}


def report(results: Counter) -> None:
    covered = sum(n for (k, _), n in results.items() if k != "not-covered")
    uncovered = sum(n for (k, _), n in results.items() if k == "not-covered")
    ok = lambda kind=None: sum(n for (k, o), n in results.items() if o == "ok" and (kind is None or k == kind))
    print(f"\nHandbooks: {len(SALTS)}   questions answered: {covered + uncovered}")
    for kind in dict.fromkeys(k for k, _ in results):
        total = sum(n for (k, _), n in results.items() if k == kind)
        print(f"  {kind:12} {ok(kind):4}/{total}")
    count = lambda outcome: sum(n for (_, o), n in results.items() if o == outcome)
    print(f"Right section and fact (covered): {ok() - ok('not-covered')}/{covered}")
    print(f"  wrong section: {count('section')}   fact missing: {count('fact')}   refused by mistake: {count('refused')}")
    print(f"Not covered, said ask HR: {ok('not-covered')}/{uncovered}   made-up answers: {count('answered')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", action="store_true", help="print every wrong answer")
    parser.add_argument("--holdout", action="store_true", help="score the held-out questions instead")
    args = parser.parse_args()
    report(run(args.show, args.holdout))
