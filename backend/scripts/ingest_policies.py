"""Ingests the mock company policy corpus into its own Qdrant collection.

Usage: python scripts/ingest_policies.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.changes.policy_store import PolicyStore
from app.core.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    store = PolicyStore(settings)
    store.ensure_collection()
    policies = store.load_default_policies()
    store.upsert_policies(policies)
    print(f"Ingested {len(policies)} mock company policies")
