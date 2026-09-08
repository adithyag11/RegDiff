from __future__ import annotations

from functools import lru_cache

from app.changes.differ import ChangeDetector
from app.changes.policy_store import PolicyStore
from app.core.config import Settings, get_settings
from app.core.pipeline import QueryPipeline
from app.generation.answerer import Answerer
from app.graph.neo4j_client import GraphStore
from app.retrieval.reranker import Reranker
from app.retrieval.retriever import Retriever
from app.retrieval.vector_store import VectorStore
from app.verification.verifier import Verifier


@lru_cache
def get_vector_store() -> VectorStore:
    return VectorStore(get_settings())


@lru_cache
def get_graph_store() -> GraphStore:
    return GraphStore(get_settings())


@lru_cache
def get_reranker() -> Reranker:
    return Reranker(get_settings())


@lru_cache
def get_retriever() -> Retriever:
    settings = get_settings()
    return Retriever(settings, get_vector_store(), get_reranker(), get_graph_store())


@lru_cache
def get_answerer() -> Answerer:
    return Answerer(get_settings())


@lru_cache
def get_verifier() -> Verifier:
    return Verifier(get_settings())


@lru_cache
def get_pipeline() -> QueryPipeline:
    return QueryPipeline(get_retriever(), get_answerer(), get_verifier())


@lru_cache
def get_policy_store() -> PolicyStore:
    return PolicyStore(get_settings())


@lru_cache
def get_change_detector() -> ChangeDetector:
    return ChangeDetector(get_settings(), get_policy_store())


def get_settings_dep() -> Settings:
    return get_settings()
