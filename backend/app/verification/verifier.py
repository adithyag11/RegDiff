from __future__ import annotations

import json

from groq import Groq

from app.core.config import Settings
from app.models.schemas import ClaimVerification, RetrievedClause

# A handful of sections (e.g. §229.601's exhibit table) run to tens of thousands of
# characters, and graph expansion can return a variable, unpredictable number of clauses.
# Both a per-clause cap and a total budget are needed — either alone can still blow past the
# free tier's tokens-per-minute limit.
_MAX_CLAUSE_CHARS = 2500
_MAX_TOTAL_SOURCE_CHARS = 6000


def _format_sources(retrieved: list[RetrievedClause]) -> str:
    blocks = []
    total = 0
    for r in retrieved:
        c = r.clause
        text = c.text
        if len(text) > _MAX_CLAUSE_CHARS:
            text = text[:_MAX_CLAUSE_CHARS] + " ... (truncated, section continues)"
        block = f"[{c.id}] {c.citation} — {c.heading}\n{text}"
        if total + len(block) > _MAX_TOTAL_SOURCE_CHARS and blocks:
            break
        blocks.append(block)
        total += len(block)
    return "\n\n".join(blocks)


SYSTEM_PROMPT = """You are an independent fact-checker for a regulatory compliance assistant. \
You will be given the ORIGINAL source clauses and a DRAFT ANSWER that was generated from them. \
Do not trust the draft answer's own citations — re-derive them yourself.

Break the draft answer into its individual atomic factual claims. For each claim, decide \
whether it is actually entailed by the source clause text (not just topically related, and \
not merely plausible-sounding). A claim is only "supported" if you can point to the specific \
clause id(s) whose text states it. Be strict: if a claim overgeneralizes, adds a detail not in \
the source, or misstates a condition, mark it unsupported and explain what's wrong. Keep each \
explanation to one short sentence (under 30 words) — brevity matters more than completeness here.

Call report_claims exactly once with every claim you found."""

_TOOL = {
    "type": "function",
    "function": {
        "name": "report_claims",
        "description": "Report the claim-by-claim verification of a draft answer against source clauses.",
        "parameters": {
            "type": "object",
            "properties": {
                "claims": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "claim": {"type": "string"},
                            "supported": {"type": "boolean"},
                            "confidence": {
                                "type": "number",
                                "description": "0.0-1.0 confidence that 'supported' is correct",
                            },
                            "supporting_clause_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "explanation": {"type": "string"},
                        },
                        "required": [
                            "claim",
                            "supported",
                            "confidence",
                            "supporting_clause_ids",
                            "explanation",
                        ],
                    },
                }
            },
            "required": ["claims"],
        },
    },
}


class Verifier:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = Groq(api_key=settings.groq_api_key)

    def verify(
        self, draft_answer: str, retrieved: list[RetrievedClause]
    ) -> list[ClaimVerification]:
        sources = _format_sources(retrieved)
        try:
            completion = self.client.chat.completions.create(
                model=self.settings.groq_model,
                max_tokens=4096,
                tools=[_TOOL],
                tool_choice={"type": "function", "function": {"name": "report_claims"}},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": f"SOURCE CLAUSES:\n{sources}\n\nDRAFT ANSWER:\n{draft_answer}",
                    },
                ],
            )
            message = completion.choices[0].message
            if not message.tool_calls:
                raise ValueError("model returned no tool call")
            args = json.loads(message.tool_calls[0].function.arguments)
            return [ClaimVerification(**c) for c in args["claims"]]
        except Exception:
            # Fail loud in the response, not silent: an empty claims list would make the
            # pipeline's overall_confidence default to 1.0 (fully grounded), which is the
            # opposite of the truth when verification itself broke.
            return [
                ClaimVerification(
                    claim=draft_answer,
                    supported=False,
                    confidence=0.0,
                    supporting_clause_ids=[],
                    explanation="Automated verification failed to run for this answer.",
                )
            ]
