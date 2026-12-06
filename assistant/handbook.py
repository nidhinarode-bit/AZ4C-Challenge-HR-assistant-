"""Splits the handbook's Markdown into numbered sections, one search document per section."""
from __future__ import annotations

import re
from dataclasses import dataclass

_CHAPTER = re.compile(r"^##\s+(?:\d+\.\s+)?(.+?)\s*$")
_SECTION = re.compile(r"^###\s+([A-Z]?\d*\.\d+)\s+(.+?)\s*$")
_TABLE_RULE = re.compile(r"^\|?\s*-{3,}")


@dataclass(frozen=True)
class Section:
    sid: str        # "4.2"
    title: str      # "Earned leave"
    chapter: str    # "Kinds of leave"
    body: str       # the section's text, tables turned into sentences

    @property
    def label(self) -> str:
        """What we show the employee and the grader: '4.2 Earned leave'."""
        return f"{self.sid} {self.title}"

    @property
    def superseded(self) -> bool:
        """Appendix A holds old policies that must never be given as the answer."""
        return self.sid.startswith("A.")


def parse_sections(markdown: str) -> list[Section]:
    """Every '### <id> <title>' block, with the text up to the next heading. Chapter intros and the contents list
    are not sections, so they are not returned."""
    sections: list[Section] = []
    chapter, current, lines = "", None, []

    def close() -> None:
        if current:
            sections.append(Section(current[0], current[1], chapter, _flatten_tables(lines)))

    for line in markdown.splitlines():
        if line.startswith("### ") and (m := _SECTION.match(line)):
            close()
            current, lines = (m.group(1), m.group(2)), []
        elif line.startswith("## ") and (m := _CHAPTER.match(line)):
            close()
            chapter, current, lines = m.group(1), None, []
        elif current:
            lines.append(line)
    close()
    return sections


def _flatten_tables(lines: list[str]) -> str:
    """Turn each Markdown table row into a sentence that keeps its column names, so a row can be quoted on its
    own: '| G2 | ... | ₹900 |' -> 'Grade: G2; Daily allowance: ₹900.'"""
    out, header = [], None
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|"):
            header = None
            out.append(line)
        elif _TABLE_RULE.match(stripped.lstrip("|").strip()) or set(stripped) <= set("|- "):
            continue
        elif header is None:
            header = _cells(stripped)
        else:
            pairs = [f"{h}: {c}" for h, c in zip(header, _cells(stripped))]
            out.append("; ".join(pairs) + ".")
    return "\n".join(out).strip()


def _cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]
