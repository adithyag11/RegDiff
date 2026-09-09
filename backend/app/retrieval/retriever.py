from __future__ import annotations

from app.core.config import Settings
from app.graph.neo4j_client import GraphStore
from app.models.schemas import RetrievedClause
from app.retrieval.reranker import Reranker
from app.retrieval.vector_store import VectorStore


class Retriever:
    """Vector search -> cross-encoder rerank -> graph expansion (pull in clauses that the
    top hits reference, or are referenced by, even if they didn't score high on their own).
    """

    def __init__(
        self,
        settings: Settings,
        vector_store: VectorStore,
        reranker: Reranker,
        graph_store: GraphStore,
    ) -> None:
        self.settings = settings
        self.vector_store = vector_store
        self.reranker = reranker
        self.graph_store = graph_store

    def retrieve(self, query: str) -> list[RetrievedClause]:
        candidates = self.vector_store.search(query, self.settings.retrieval_top_k)
        reranked = self.reranker.rerank(query, candidates, self.settings.rerank_top_k)

        results = [
            RetrievedClause(clause=clause, vector_score=vscore, rerank_score=rscore)
            for clause, vscore, rscore in reranked
        ]

        top_ids = [r.clause.id for r in results]
        neighbor_ids = self.graph_store.get_neighbors(top_ids, self.settings.graph_expand_hops)
        new_neighbor_ids = [nid for nid in neighbor_ids if nid not in top_ids]
        # PARENT_OF is matched undirected, so a section with many paragraphs (or several such
        # sections in the top-k) can otherwise return dozens of neighbors — cap it so the LLM
        # prompt built from `results` stays bounded regardless of how connected a clause is.
        new_neighbor_ids = new_neighbor_ids[: self.settings.graph_expand_max_neighbors]
        if new_neighbor_ids:
            neighbor_clauses = self.vector_store.get_by_ids(new_neighbor_ids)
            results.extend(
                RetrievedClause(
                    clause=c, vector_score=0.0, rerank_score=None, via_graph_expansion=True
                )
                for c in neighbor_clauses
            )
        return results
