# RegDiff

A compliance RAG system over SEC Regulation S-K (17 CFR Part 229) that does two things most
RAG demos don't:

1. **Verifies its own answers.** Every generated answer is broken into individual factual
   claims by a second, independent LLM pass that re-checks each claim against the *original*
   source text (not the first pass's own citations) and marks it supported/unsupported with a
   confidence score. Ungrounded claims are surfaced, not hidden.
2. **Detects regulatory change, not just static text.** Because the source (eCFR) can be
   queried "as of" any historical date, RegDiff can diff a regulation between two dates,
   summarize what changed in plain English, and flag which internal company policies (a mock
   corpus, for demo purposes) are semantically related to — and therefore potentially affected
   by — that change.

**Docs:** [Project overview](https://claude.ai/code/artifact/4d5ce9c2-3199-48a4-a818-d0dfd3cb4b2e) (what/why, with real examples) · [Learning guide](https://claude.ai/code/artifact/700b131b-d31c-490c-b8ce-dcb38c9aad2a) (RAG concepts + a full code walkthrough, for anyone new to RAG)

## Why this over a standard RAG chatbot

Generic "chat with your PDFs" RAG is table stakes now. The two features above target the
actual failure modes that make RAG unusable in compliance work specifically:

- **Silent hallucination is disqualifying in compliance**, more than in most RAG use cases — a
  confidently wrong answer about a disclosure requirement isn't a minor UX flaw. The
  verification layer turns "trust me" into a measurable, per-claim grounding score.
- **Regulations change, and the real cost is realizing you're now out of compliance.** Static
  Q&A over a single snapshot ignores that. The change-detection view answers "what changed,
  and does it touch us" instead of "what does this document say".

## Architecture

```
eCFR API (public, versioned by date)
        │
        ▼
  hierarchical parser (part → subpart → section → paragraph)
        │
        ├──────────────► Qdrant (bge-small embeddings, one vector per clause)
        │
        └──────────────► Neo4j (PARENT_OF hierarchy, REFERENCES cross-citations)

query ──► vector search (top 25) ──► cross-encoder rerank (bge-reranker, top 6)
                                              │
                                              ▼
                              graph expansion (pull in referenced/referencing
                              clauses that didn't score high enough to rerank in)
                                              │
                                              ▼
                                    LLM: draft answer with inline citations
                                              │
                                              ▼
                          LLM (independent pass): claim-by-claim verification
                          against original source text → per-claim confidence
```

The graph expansion step is the concrete payoff of GraphRAG over plain vector RAG here: e.g. a
question about cybersecurity incident disclosure pulls in §229.106 by vector similarity, and
the graph then adds §229.1301 (cross-referenced by §229.106) even though it doesn't mention
"cybersecurity" and wouldn't rank in the top-k on embeddings alone.

## Stack

- **Backend:** FastAPI, Python. Embeddings + reranking via `fastembed` (local ONNX, BGE
  models — no separate embedding API key needed). Generation + verification via an LLM
  (Groq's free-tier API by default, using GPT-OSS-120B with tool-calling for structured
  claim verification; swap in Claude/OpenAI by editing `app/generation`, `app/verification`,
  and `app/changes/differ.py` — each is a single thin client class).
- **Vector store:** Qdrant (Docker).
- **Graph store:** Neo4j (Docker).
- **Frontend:** React + TypeScript (Vite).
- **Data source:** [eCFR API](https://www.ecfr.gov/developers/documentation/api/v1) — public,
  no key required, and queryable at any historical date (which is what powers change
  detection).

## Quick start (already set up)

If you've already run first-time setup once (below), `./start.sh` brings up Colima, the
databases, the backend, and the frontend in one shot — safe to re-run, skips anything already
running. `./stop.sh` stops the backend/frontend (add `--all` to also stop the databases).

## First-time setup

Requires Docker (or Colima), Python 3.11+, Node 18+.

```bash
# 1. Start Qdrant + Neo4j
docker compose up -d   # or `docker-compose up -d`

# 2. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in GROQ_API_KEY (free at console.groq.com)

python scripts/ingest.py --part 229 --as-of 2024-01-01   # ~800 clauses, ~1 min
python scripts/ingest_policies.py                         # mock company policy corpus

uvicorn app.main:app --port 8000

# 3. Frontend (separate terminal)
cd frontend
npm install
npm run dev   # http://localhost:5173
```

The "Changes" tab defaults to 2023-08-04 → 2023-09-05, which captures the SEC's real
cybersecurity disclosure rule (§229.106) landing in the eCFR text — a good demo of the change
detector on an actual, recognizable regulatory event rather than synthetic data.

## What's demonstrated, concretely

- **Retrieval quality:** vector search + cross-encoder reranking + graph-based expansion,
  observable per-query in the UI (each source is labeled with its rerank score or "via graph").
- **Groundedness, measured:** the `overall_confidence` score on every answer is literally
  `supported_claims / total_claims` from the independent verification pass — not a vibe, a
  number you can report and improve.
- **Change awareness:** a diff-and-summarize pipeline over a real regulatory amendment, with
  semantic matching against an internal policy corpus to flag downstream impact.

## Possible extensions

- Ingest the parts that Part 229 cross-references (230, 240, 239) so graph expansion resolves
  fully instead of stopping at un-ingested placeholder nodes.
- Replace the mock policy corpus with a real company's actual disclosure documents.
- Track verification confidence over time per query type as a regression suite for retrieval
  quality.
