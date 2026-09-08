"""Parses eCFR full-text XML into hierarchical Clause objects.

Chunking strategy: one Clause per SECTION (e.g. "17 CFR 229.10"), which is eCFR's natural
citable unit and a good RAG chunk size (typically a paragraph to a page). We additionally
split top-level lettered paragraphs ("(a)", "(b)", ...) into their own child Clauses so the
retriever and the verification layer can cite at sub-section granularity when the source
text has it.
"""

from __future__ import annotations

import html
import json
import re

from lxml import etree

from app.models.schemas import Clause

_TOP_LEVEL_PARA_RE = re.compile(r"^\((?P<label>[a-z])\)\s+")
_XREF_RE = re.compile(
    r"(?:§{1,2}|section|sections)\s*"
    r"(?P<nums>\d+\.\d+[a-zA-Z]*(?:\s*(?:,|and|through|-)\s*\d+\.\d+[a-zA-Z]*)*)",
    re.IGNORECASE,
)


def _hierarchy_meta(elem: etree._Element) -> dict:
    raw = elem.get("hierarchy_metadata", "{}")
    return json.loads(html.unescape(raw))


def _elem_text(elem: etree._Element) -> str:
    return "".join(elem.itertext()).strip()


def extract_references(text: str) -> list[str]:
    refs: set[str] = set()
    for m in _XREF_RE.finditer(text):
        nums = re.split(r"\s*(?:,|and|through|-)\s*", m.group("nums"))
        refs.update(n.strip() for n in nums if n.strip())
    return sorted(refs)


def parse_part_xml(xml_text: str, title_num: int, as_of: str) -> list[Clause]:
    root = etree.fromstring(xml_text.encode("utf-8"))
    clauses: list[Clause] = []

    part_div = root if root.get("TYPE") == "PART" else root.find(".//*[@TYPE='PART']")
    if part_div is None:
        return clauses
    part_num = part_div.get("N", "")

    for section in part_div.iter():
        if section.get("TYPE") != "SECTION":
            continue
        meta = _hierarchy_meta(section)
        section_num = section.get("N", "")
        head_elem = section.find("HEAD")
        heading = _elem_text(head_elem) if head_elem is not None else section_num
        citation = meta.get("citation", f"{title_num} CFR {section_num}")

        paragraphs = [
            _elem_text(p) for p in section.findall("P") if _elem_text(p)
        ]
        full_text = "\n".join(paragraphs)
        section_id = f"{title_num}-{section_num}"

        clauses.append(
            Clause(
                id=section_id,
                title_num=title_num,
                part=part_num,
                section=section_num,
                citation=citation,
                heading=heading,
                text=full_text,
                parent_id=f"{title_num}-part-{part_num}",
                level="section",
                as_of=as_of,
                references=extract_references(full_text),
            )
        )

        current_label: str | None = None
        current_lines: list[str] = []

        def flush() -> None:
            if current_label is None or not current_lines:
                return
            para_text = "\n".join(current_lines)
            para_citation = f"{citation}({current_label})"
            clauses.append(
                Clause(
                    id=f"{section_id}({current_label})",
                    title_num=title_num,
                    part=part_num,
                    section=section_num,
                    citation=para_citation,
                    heading=f"{heading} ({current_label})",
                    text=para_text,
                    parent_id=section_id,
                    level="paragraph",
                    as_of=as_of,
                    references=extract_references(para_text),
                )
            )

        for p_text in paragraphs:
            m = _TOP_LEVEL_PARA_RE.match(p_text)
            if m:
                flush()
                current_label = m.group("label")
                current_lines = [p_text]
            elif current_label is not None:
                current_lines.append(p_text)
        flush()

    return clauses
