from __future__ import annotations

from neo4j import Driver, GraphDatabase

from app.core.config import Settings
from app.models.schemas import Clause


class GraphStore:
    def __init__(self, settings: Settings) -> None:
        self._driver: Driver = GraphDatabase.driver(
            settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
        )

    def close(self) -> None:
        self._driver.close()

    def ensure_constraints(self) -> None:
        with self._driver.session() as session:
            session.run(
                "CREATE CONSTRAINT clause_id IF NOT EXISTS "
                "FOR (c:Clause) REQUIRE c.id IS UNIQUE"
            )

    def upsert_clauses(self, clauses: list[Clause]) -> None:
        with self._driver.session() as session:
            session.execute_write(self._write_clauses, clauses)

    @staticmethod
    def _write_clauses(tx, clauses: list[Clause]) -> None:
        tx.run(
            """
            UNWIND $clauses AS c
            MERGE (n:Clause {id: c.id})
            SET n.citation = c.citation,
                n.heading = c.heading,
                n.level = c.level,
                n.section = c.section,
                n.part = c.part,
                n.as_of = c.as_of,
                n.ingested = true
            """,
            clauses=[c.model_dump() for c in clauses],
        )
        tx.run(
            """
            UNWIND $clauses AS c
            MATCH (child:Clause {id: c.id})
            MATCH (parent:Clause {id: c.parent_id})
            MERGE (parent)-[:PARENT_OF]->(child)
            """,
            clauses=[c.model_dump() for c in clauses if c.parent_id],
        )
        # cross-references: resolve "229.10" style refs to "17-229.10" ids within the
        # same title; create a placeholder node (ingested=false) if not yet loaded.
        tx.run(
            """
            UNWIND $clauses AS c
            UNWIND c.references AS ref
            WITH c, c.title_num + '-' + ref AS target_id
            MERGE (t:Clause {id: target_id})
            ON CREATE SET t.ingested = false, t.section = target_id
            WITH c, t
            MATCH (src:Clause {id: c.id})
            MERGE (src)-[:REFERENCES]->(t)
            """,
            clauses=[c.model_dump() for c in clauses],
        )

    def get_neighbors(self, clause_ids: list[str], hops: int = 1) -> list[str]:
        with self._driver.session() as session:
            result = session.run(
                f"""
                MATCH (c:Clause) WHERE c.id IN $ids
                MATCH (c)-[:REFERENCES|PARENT_OF*1..{hops}]-(n:Clause)
                WHERE n.ingested = true
                RETURN DISTINCT n.id AS id
                """,
                ids=clause_ids,
            )
            return [record["id"] for record in result]
