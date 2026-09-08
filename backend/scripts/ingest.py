"""Ingests one eCFR part (as of a given date) into Qdrant + Neo4j.

Usage: python scripts/ingest.py --part 229 --as-of 2024-01-01
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.ingestion.pipeline import ingest_part

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--part", default="229")
    parser.add_argument("--as-of", default="2024-01-01")
    args = parser.parse_args()

    settings = get_settings()
    count = ingest_part(settings, args.part, args.as_of)
    print(f"Ingested {count} clauses from 17 CFR Part {args.part} as of {args.as_of}")
