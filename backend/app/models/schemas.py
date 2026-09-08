from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class Clause(BaseModel):
    """A single addressable unit of regulatory text (a section or a lettered/numbered paragraph within one)."""

    id: str  # e.g. "17-229.10(a)(1)" — stable citation-derived id
    title_num: int
    part: str  # e.g. "229"
    section: str  # e.g. "229.10"
    citation: str  # human-readable, e.g. "17 CFR 229.10(a)(1)"
    heading: str
    text: str
    parent_id: str | None
    level: Literal["part", "subpart", "section", "paragraph"]
    as_of: str  # ISO date this text is valid as of (eCFR version date)
    references: list[str] = []  # citations this clause's text points to, extracted by regex


class RetrievedClause(BaseModel):
    clause: Clause
    vector_score: float
    rerank_score: float | None = None
    via_graph_expansion: bool = False


class Citation(BaseModel):
    clause_id: str
    citation: str
    quote: str


class ClaimVerification(BaseModel):
    claim: str
    supported: bool
    confidence: float
    supporting_clause_ids: list[str]
    explanation: str


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    claims: list[ClaimVerification]
    overall_confidence: float
    retrieved: list[RetrievedClause]


class ChangedClause(BaseModel):
    clause_id: str
    citation: str
    change_type: Literal["added", "removed", "modified"]
    old_text: str | None
    new_text: str | None
    summary: str | None = None
    affected_policy_ids: list[str] = []


class ChangeReport(BaseModel):
    part: str
    from_date: str
    to_date: str
    changes: list[ChangedClause]


class CompanyPolicy(BaseModel):
    id: str
    title: str
    text: str
