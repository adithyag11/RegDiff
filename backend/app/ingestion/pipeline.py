from __future__ import annotations

from app.core.config import Settings
from app.graph.neo4j_client import GraphStore
from app.ingestion.ecfr_client import ECFRClient
from app.ingestion.parser import parse_part_xml
from app.retrieval.vector_store import VectorStore


def ingest_part(settings: Settings, part: str, as_of: str) -> int:
    ecfr = ECFRClient()
    xml_text = ecfr.get_full_text_xml(as_of, settings.ecfr_title, part)
    ecfr.close()

    clauses = parse_part_xml(xml_text, settings.ecfr_title, as_of)

    vector_store = VectorStore(settings)
    vector_store.ensure_collection()
    vector_store.upsert_clauses(clauses)

    graph_store = GraphStore(settings)
    graph_store.ensure_constraints()
    graph_store.upsert_clauses(clauses)
    graph_store.close()

    return len(clauses)
