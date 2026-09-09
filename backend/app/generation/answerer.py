from __future__ import annotations

from groq import Groq

from app.core.config import Settings
from app.models.schemas import RetrievedClause

SYSTEM_PROMPT = """You are a regulatory compliance assistant answering questions about SEC \
Regulation S-K (17 CFR Part 229). Answer ONLY using the provided source clauses — never rely \
on outside knowledge, even if you believe you know the answer. Every factual sentence must be \
followed by the clause id(s) it comes from in square brackets, e.g. [17-229.10(a)]. If the \
provided clauses do not answer the question, say so explicitly instead of guessing."""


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


class Answerer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = Groq(api_key=settings.groq_api_key)

    def answer(self, query: str, retrieved: list[RetrievedClause]) -> str:
        sources = _format_sources(retrieved)
        completion = self.client.chat.completions.create(
            model=self.settings.groq_model,
            max_tokens=1024,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"SOURCE CLAUSES:\n{sources}\n\nQUESTION: {query}",
                },
            ],
        )
        return completion.choices[0].message.content or ""
