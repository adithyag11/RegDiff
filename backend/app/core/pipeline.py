from __future__ import annotations

import re

from app.generation.answerer import Answerer
from app.models.schemas import Citation, QueryResponse, RetrievedClause
from app.retrieval.retriever import Retriever
from app.verification.verifier import Verifier

# Tolerant of typographic substitutions some models make despite being told to emit plain
# "[id]" (observed with Groq's gpt-oss models): CJK-style lenticular/angle brackets instead of
# "[" "]", non-ASCII dash variants (non-breaking hyphen, en dash, ...) instead of "-", and
# multiple ids packed into one bracket ("[id1; id2; id3]") instead of one bracket each.
_OPEN = r"[\[【❨⟦《]"
_CLOSE = r"[\]】❩⟧》]"
_DASH = r"[-‐‑‒–—]"
_ID_RE = re.compile(r"([0-9]+)" + _DASH + r"([0-9]+(?:\.[0-9A-Za-z]+)*(?:\([a-z0-9]+\))*)")
_BRACKET_RE = re.compile(_OPEN + r"([^\[\]【】❨❩⟦⟧《》]+)" + _CLOSE)
_ASCII_CITATION_RE = re.compile(r"\[([0-9]+-[0-9]+(?:\.[0-9A-Za-z]+)*(?:\([a-z0-9]+\))*)\]")


def _normalize_bracket(match: re.Match) -> str:
    ids = _ID_RE.findall(match.group(1))
    if not ids:
        return match.group(0)
    return "".join(f"[{a}-{b}]" for a, b in ids)


class QueryPipeline:
    def __init__(self, retriever: Retriever, answerer: Answerer, verifier: Verifier) -> None:
        self.retriever = retriever
        self.answerer = answerer
        self.verifier = verifier

    def run(self, query: str) -> QueryResponse:
        retrieved = self.retriever.retrieve(query)
        draft = self.answerer.answer(query, retrieved)
        claims = self.verifier.verify(draft, retrieved)

        draft = _BRACKET_RE.sub(_normalize_bracket, draft)
        citations = self._extract_citations(draft, retrieved)
        overall_confidence = (
            sum(1 for c in claims if c.supported) / len(claims) if claims else 1.0
        )

        return QueryResponse(
            answer=draft,
            citations=citations,
            claims=claims,
            overall_confidence=overall_confidence,
            retrieved=retrieved,
        )

    @staticmethod
    def _extract_citations(
        draft: str, retrieved: list[RetrievedClause]
    ) -> list[Citation]:
        by_id = {r.clause.id: r.clause for r in retrieved}
        seen: set[str] = set()
        citations = []
        for match in _ASCII_CITATION_RE.finditer(draft):
            cid = match.group(1)
            if cid in seen or cid not in by_id:
                continue
            seen.add(cid)
            clause = by_id[cid]
            citations.append(
                Citation(
                    clause_id=cid,
                    citation=clause.citation,
                    quote=clause.text[:280],
                )
            )
        return citations
