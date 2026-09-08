from __future__ import annotations

from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import Settings
from app.models.schemas import Clause


class VectorStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = QdrantClient(url=settings.qdrant_url)
        self.embedder = TextEmbedding(model_name=settings.embedding_model)
        self._dim = len(next(self.embedder.embed(["dim probe"])))

    def ensure_collection(self) -> None:
        if self.client.collection_exists(self.settings.qdrant_collection):
            return
        self.client.create_collection(
            collection_name=self.settings.qdrant_collection,
            vectors_config=qmodels.VectorParams(size=self._dim, distance=qmodels.Distance.COSINE),
        )

    def upsert_clauses(self, clauses: list[Clause]) -> None:
        texts = [f"{c.heading}\n{c.text}" for c in clauses]
        vectors = list(self.embedder.embed(texts))
        points = [
            qmodels.PointStruct(
                id=_stable_point_id(c.id),
                vector=vector.tolist(),
                payload=c.model_dump(),
            )
            for c, vector in zip(clauses, vectors)
        ]
        self.client.upsert(collection_name=self.settings.qdrant_collection, points=points)

    def get_by_ids(self, clause_ids: list[str]) -> list[Clause]:
        if not clause_ids:
            return []
        points = self.client.retrieve(
            collection_name=self.settings.qdrant_collection,
            ids=[_stable_point_id(cid) for cid in clause_ids],
        )
        return [Clause(**p.payload) for p in points]

    def search(self, query: str, top_k: int) -> list[tuple[Clause, float]]:
        query_vector = next(self.embedder.embed([query])).tolist()
        results = self.client.query_points(
            collection_name=self.settings.qdrant_collection,
            query=query_vector,
            limit=top_k,
        ).points
        return [(Clause(**r.payload), r.score) for r in results]


def _stable_point_id(clause_id: str) -> int:
    import hashlib

    return int(hashlib.sha1(clause_id.encode()).hexdigest()[:16], 16)
