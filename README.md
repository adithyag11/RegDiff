<div align="center">

# RegDiff

**Compliance Q&A over SEC Regulation S-K that checks its own answers, and shows what changed in the regulation between any two dates and which company policies the change touches.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-vector%20search-DC244C)
![Neo4j](https://img.shields.io/badge/Neo4j-citation%20graph-4581C3?logo=neo4j&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript%20%2B%20Vite-61DAFB?logo=react&logoColor=black)
![Groq](https://img.shields.io/badge/LLM-GPT--OSS--120B%20on%20Groq-F55036)

[What's different](#whats-different) · [How it works](#how-it-works) · [Demo](#try-the-demo) · [Setup](#setup) · [API](#api)

</div>

## What's different

"Chat with your documents" RAG is everywhere. In compliance, two of its failure modes are disqualifying, and RegDiff is built around both:

| Failure mode | Why it matters in compliance | What RegDiff does |
| --- | --- | --- |
| **Confident hallucination** | A wrong answer about a disclosure rule is a legal risk, not a UX flaw | A second, independent LLM pass splits every answer into claims and re-checks each one against the **original regulation text**, not the first pass's citations. Unsupported claims are shown, not hidden |
| **Regulations change** | The real cost is realising you're out of compliance | The eCFR can be queried *as of* any date, so RegDiff diffs a regulation between two dates, summarises each change in plain English and flags the internal policies it likely affects |

Every answer carries an **`overall_confidence`** score that is exactly `supported claims ÷ total claims` from the verification pass. That makes it a number you can track and improve, not a vibe.

## How it works

**Answering a question**

```mermaid
flowchart TB
    subgraph ingest["Ingestion (once per regulation version)"]
        direction LR
        E["eCFR API<br/>versioned by date"] --> P["Hierarchical parser<br/>part → subpart → section → paragraph"]
        P --> QD[("Qdrant<br/>one bge-small vector per clause")]
        P --> NJ[("Neo4j<br/>PARENT_OF hierarchy<br/>REFERENCES citations")]
    end
    U(["Question"]) --> V["Vector search · top 25"]
    QD --> V
    V --> R["Cross-encoder rerank · bge-reranker-base · top 6"]
    R --> G["Graph expansion · 1 hop, ≤ 6 neighbours"]
    NJ --> G
    G --> A["LLM drafts an answer with inline citations"]
    A --> C["Independent LLM pass checks every claim against the source text"]
    C --> O(["Answer · citations · per-claim verdicts · overall_confidence"])
```

**Detecting a change**

```mermaid
flowchart LR
    D1["Regulation part<br/>as of date A"] --> X["Section-by-section<br/>diff"]
    D2["Regulation part<br/>as of date B"] --> X
    X --> S["Plain-English summary<br/>of each change"]
    S --> M["Match against company<br/>policies in Qdrant"]
    M --> O(["Changed clauses +<br/>policies likely affected"])
```

**Why the graph earns its place.** A question about cybersecurity incident disclosure finds §229.106 by vector similarity. The graph then adds §229.1301, which §229.106 cross-references, even though it never mentions "cybersecurity" and would not rank in the top results on embeddings alone. That is the concrete payoff of GraphRAG over plain vector RAG here.

**Built to stay within free-tier limits.** Graph expansion is capped at 6 neighbours, and prompts are held to 2,500 characters per clause and 6,000 in total. These budgets were added after broadly connected queries pulled in dozens of clauses and exceeded the LLM's tokens-per-minute limit. When generation does fail, the UI explains why instead of showing a raw HTTP error.

## Try the demo

The **Changes** tab opens on **2023-08-04 → 2023-09-05**. That window captures the SEC's cybersecurity disclosure rule (§229.106) arriving in the eCFR text, a real and recognisable regulatory event rather than synthetic data. RegDiff summarises the change and matches it against a mock corpus of 12 company policies (cosine similarity ≥ 0.45, top 3 per change).

Each retrieved source in the **Query** view is labelled with its rerank score or **"via graph"**, so you can see exactly why every clause is in the answer.

## Setup

Needs Docker (or Colima), Python 3.11+ and Node 18+.

```bash
# 1. Databases: Qdrant + Neo4j
docker compose up -d

# 2. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                     # add GROQ_API_KEY (free at console.groq.com)
python scripts/ingest.py --part 229 --as-of 2024-01-01   # ~800 clauses, about a minute
python scripts/ingest_policies.py                         # mock company policies
uvicorn app.main:app --port 8000

# 3. Frontend (second terminal)
cd frontend && npm install && npm run dev                 # http://localhost:5173
```

After the first setup, `./start.sh` brings up Colima, the databases, the backend and the frontend in one go and skips anything already running. `./stop.sh` stops the app; add `--all` to stop the databases too.

Embeddings and reranking run locally through `fastembed` (ONNX BGE models), so no embedding API key is needed. Generation, verification and change summaries each sit behind one thin client class (`app/generation`, `app/verification`, `app/changes/differ.py`), so switching LLM provider is a small change.

## API

| Method | Route | Returns |
| --- | --- | --- |
| `POST` | `/api/query` | `answer`, `citations`, per-claim `claims` (`supported`, `confidence`, supporting clause ids, explanation), `overall_confidence`, and every `retrieved` clause with its vector score, rerank score and `via_graph_expansion` flag |
| `POST` | `/api/changes` | For a part and two dates: every added, removed or modified clause with old and new text and a plain-English summary |
| `GET` | `/api/health` | Liveness check |

<details>
<summary><b>Project structure</b></summary>

```
backend/app/
  ingestion/     eCFR client, hierarchical parser, ingest pipeline
  retrieval/     Qdrant vector store, retriever, cross-encoder reranker
  graph/         Neo4j client: hierarchy + cross-reference expansion
  generation/    answer drafting with inline citations
  verification/  independent claim-by-claim verifier (structured tool calls)
  changes/       date-to-date differ, policy matching
  core/          settings, query pipeline
  api/           FastAPI routes
backend/scripts/ ingest.py, ingest_policies.py
backend/data/    mock_company_policies.json
frontend/src/    React + TypeScript: QueryView, Answer, ChangesView
docker-compose.yml   Neo4j 5.26 + Qdrant 1.12
start.sh / stop.sh   one-command local launch
```

</details>

## Next steps

- Ingest the parts that Part 229 cross-references (230, 239, 240), so graph expansion resolves fully instead of stopping at placeholder nodes.
- Replace the mock policy corpus with a real company's disclosure documents.
- Track verification confidence per query type over time, as a regression suite for retrieval quality.

## Author

**Adithya Girish**, B.Tech Computer Science (AI/ML), SRM Institute of Science and Technology

[LinkedIn](https://linkedin.com/in/adithya-girish-372109337) · [Portfolio](https://adithyagirishportfolio.vercel.app) · [Email](mailto:adithyagirish52@gmail.com)
