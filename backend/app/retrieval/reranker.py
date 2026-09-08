from __future__ import annotations

from fastembed.rerank.cross_encoder import TextCrossEncoder

from app.core.config import Settings
from app.models.schemas import Clause


class Reranker:
    def __init__(self, settings: Settings) -> None:
        self.model = TextCrossEncoder(model_name=settings.reranker_model)

    def rerank(
        self, query: str, candidates: list[tuple[Clause, float]], top_k: int
    ) -> list[tuple[Clause, float, float]]:
        if not candidates:
            return []
        docs = [f"{c.heading}\n{c.text}" for c, _ in candidates]
        scores = list(self.model.rerank(query, docs))
        scored = [
            (clause, vector_score, float(rerank_score))
            for (clause, vector_score), rerank_score in zip(candidates, scores)
        ]
        scored.sort(key=lambda x: x[2], reverse=True)
        return scored[:top_k]
