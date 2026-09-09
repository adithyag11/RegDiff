from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: str
    groq_model: str = "openai/gpt-oss-120b"

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "ecfr_clauses"

    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "regdiff-local"

    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = "BAAI/bge-reranker-base"

    ecfr_title: int = 17

    retrieval_top_k: int = 25
    rerank_top_k: int = 6
    graph_expand_hops: int = 1
    graph_expand_max_neighbors: int = 6


@lru_cache
def get_settings() -> Settings:
    return Settings()
