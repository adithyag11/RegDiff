from __future__ import annotations

from groq import Groq

from app.core.config import Settings
from app.models.schemas import RetrievedClause

SYSTEM_PROMPT = """You are a regulatory compliance assistant answering questions about SEC \
Regulation S-K (17 CFR Part 229). Answer ONLY using the provided source clauses — never rely \
on outside knowledge, even if you believe you know the answer. Every factual sentence must be \
followed by the clause id(s) it comes from in square brackets, e.g. [17-229.10(a)]. If the \
provided clauses do not answer the question, say so explicitly instead of guessing."""


def _format_sources(retrieved: list[RetrievedClause]) -> str:
    blocks = []
    for r in retrieved:
        c = r.clause
        blocks.append(f"[{c.id}] {c.citation} — {c.heading}\n{c.text}")
    return "\n\n".join(blocks)


class Answerer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = Groq(api_key=settings.groq_api_key)

    def answer(self, query: str, retrieved: list[RetrievedClause]) -> str:
        sources = _format_sources(retrieved)
        completion = self.client.chat.completions.create(
            model=self.settings.groq_model,
            max_tokens=2048,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"SOURCE CLAUSES:\n{sources}\n\nQUESTION: {query}",
                },
            ],
        )
        return completion.choices[0].message.content or ""
