from __future__ import annotations

import json
from pathlib import Path

from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import Settings
from app.models.schemas import CompanyPolicy

COLLECTION = "company_policies"
DEFAULT_POLICIES_PATH = Path(__file__).resolve().parents[2] / "data" / "mock_company_policies.json"


class PolicyStore:
    def __init__(self, settings: Settings) -> None:
        self.client = QdrantClient(url=settings.qdrant_url)
        self.embedder = TextEmbedding(model_name=settings.embedding_model)

    def load_default_policies(self) -> list[CompanyPolicy]:
        raw = json.loads(DEFAULT_POLICIES_PATH.read_text())
        return [CompanyPolicy(**p) for p in raw]

    def ensure_collection(self) -> None:
        if self.client.collection_exists(COLLECTION):
            return
        dim = len(next(self.embedder.embed(["dim probe"])))
        self.client.create_collection(
            collection_name=COLLECTION,
            vectors_config=qmodels.VectorParams(size=dim, distance=qmodels.Distance.COSINE),
        )

    def upsert_policies(self, policies: list[CompanyPolicy]) -> None:
        texts = [f"{p.title}\n{p.text}" for p in policies]
        vectors = list(self.embedder.embed(texts))
        points = [
            qmodels.PointStruct(
                id=i,
                vector=vector.tolist(),
                payload=p.model_dump(),
            )
            for i, (p, vector) in enumerate(zip(policies, vectors))
        ]
        self.client.upsert(collection_name=COLLECTION, points=points)

    def search_related(self, text: str, top_k: int = 3, score_threshold: float = 0.45):
        query_vector = next(self.embedder.embed([text])).tolist()
        results = self.client.query_points(
            collection_name=COLLECTION,
            query=query_vector,
            limit=top_k,
            score_threshold=score_threshold,
        ).points
        return [CompanyPolicy(**r.payload) for r in results]
