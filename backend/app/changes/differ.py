from __future__ import annotations

import difflib
import json

from groq import Groq

from app.changes.policy_store import PolicyStore
from app.core.config import Settings
from app.ingestion.ecfr_client import ECFRClient
from app.ingestion.parser import parse_part_xml
from app.models.schemas import ChangedClause, ChangeReport, Clause

_SUMMARY_TOOL = {
    "type": "function",
    "function": {
        "name": "report_summary",
        "description": "Plain-English summary, at most 2 short sentences (under 50 words total), of what changed in a regulation section and why it matters to a company that must comply with it.",
        "parameters": {
            "type": "object",
            "properties": {"summary": {"type": "string"}},
            "required": ["summary"],
        },
    },
}


class ChangeDetector:
    def __init__(self, settings: Settings, policy_store: PolicyStore) -> None:
        self.settings = settings
        self.policy_store = policy_store
        self.ecfr = ECFRClient()
        self.llm = Groq(api_key=settings.groq_api_key)

    def detect(self, part: str, from_date: str, to_date: str) -> ChangeReport:
        old = self._fetch_sections(part, from_date)
        new = self._fetch_sections(part, to_date)

        old_ids, new_ids = set(old), set(new)
        added_ids = new_ids - old_ids
        removed_ids = old_ids - new_ids
        modified_ids = [
            i for i in old_ids & new_ids if old[i].text.strip() != new[i].text.strip()
        ]

        changes: list[ChangedClause] = []
        for cid in sorted(added_ids):
            changes.append(self._build_change(cid, "added", None, new[cid]))
        for cid in sorted(removed_ids):
            changes.append(self._build_change(cid, "removed", old[cid], None))
        for cid in sorted(modified_ids):
            changes.append(self._build_change(cid, "modified", old[cid], new[cid]))

        return ChangeReport(part=part, from_date=from_date, to_date=to_date, changes=changes)

    def _fetch_sections(self, part: str, date: str) -> dict[str, Clause]:
        xml_text = self.ecfr.get_full_text_xml(date, self.settings.ecfr_title, part)
        clauses = parse_part_xml(xml_text, self.settings.ecfr_title, date)
        return {c.id: c for c in clauses if c.level == "section"}

    def _build_change(
        self,
        clause_id: str,
        change_type: str,
        old_clause: Clause | None,
        new_clause: Clause | None,
    ) -> ChangedClause:
        citation = (new_clause or old_clause).citation
        summary = self._summarize(change_type, old_clause, new_clause)
        search_text = (new_clause or old_clause).text
        affected = self.policy_store.search_related(search_text)

        return ChangedClause(
            clause_id=clause_id,
            citation=citation,
            change_type=change_type,  # type: ignore[arg-type]
            old_text=old_clause.text if old_clause else None,
            new_text=new_clause.text if new_clause else None,
            summary=summary,
            affected_policy_ids=[p.id for p in affected],
        )

    def _summarize(
        self, change_type: str, old_clause: Clause | None, new_clause: Clause | None
    ) -> str:
        if change_type == "removed":
            return f"Section {old_clause.citation} was removed entirely."

        # Sections can be tens of thousands of characters (e.g. §229.601's exhibit table),
        # which blows past free-tier token-per-minute limits if sent in full. A line-level
        # diff with a little context is both far smaller and a better summarization input.
        old_lines = old_clause.text.splitlines() if old_clause else []
        new_lines = new_clause.text.splitlines() if new_clause else []
        diff_lines = list(
            difflib.unified_diff(old_lines, new_lines, fromfile="old", tofile="new", n=1)
        )
        diff_text = "\n".join(diff_lines)
        MAX_CHARS = 6000
        if len(diff_text) > MAX_CHARS:
            diff_text = diff_text[:MAX_CHARS] + "\n... (diff truncated)"

        parts = [f"Change type: {change_type}", f"UNIFIED DIFF:\n{diff_text}"]

        try:
            completion = self.llm.chat.completions.create(
                model=self.settings.groq_model,
                max_tokens=600,
                tools=[_SUMMARY_TOOL],
                tool_choice={"type": "function", "function": {"name": "report_summary"}},
                messages=[{"role": "user", "content": "\n\n".join(parts)}],
            )
            message = completion.choices[0].message
            if not message.tool_calls:
                raise ValueError("model returned no tool call")
            args = json.loads(message.tool_calls[0].function.arguments)
            return args["summary"]
        except Exception:
            citation = (new_clause or old_clause).citation
            return f"{citation} changed between these two dates (summary generation failed)."
