# PolicyPilot — Architecture Plan

> **Status:** Living document. We update this as we build. Decisions marked
> `DECIDED` are locked; `OPEN` are still to be made.
> Diagram: [`architecture.drawio`](./architecture.drawio) (open in draw.io / diagrams.net).

---

## 1. Goal in one line
Answer a disputes analyst's question with a **cited, version-correct, date-aware**
answer — using documents + tools — or honestly refuse when the documents don't cover it.

## 2. The five hard requirements that shape every component
These are *why* the architecture is more than "chunk, embed, chat":

| # | Requirement | Architectural consequence |
|---|---|---|
| R1 | **Citations** (doc_id + version + exact quote) | Retriever must return the *source span* verbatim, not a paraphrase; metadata travels with every chunk. |
| R2 | **As-of date** | Every document version carries `effective_date`/`retired_date`; retrieval filters to "in force on as_of". |
| R3 | **Version lifecycle** (active/superseded/expired/retired/deleted) | A version/lineage model, not just a flat doc list. |
| R4 | **Conflict resolution** | When sources disagree, a ranking rule (authority × recency × effective window) decides the winner and explains why. |
| R5 | **Tools over guessing** | Business-day deadlines and case facts come from code/DB, not the LLM. |
| R6 | **Honest refusal** | Agent can return `refused: true` when retrieval confidence/coverage is insufficient. |

---

## 3. Component map

The system splits into an **offline (build-time) pipeline** and an **online (query-time) pipeline**, plus **delivery**.

### Offline — turning raw files into a queryable, versioned index
| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| **A. Ingestion pipeline** | Read all 5 systems & file types (docx, pdf, html, eml, xlsx, pptx); extract text + metadata (`doc_id`, `version`, `status`, dates); reconcile against the registry (docs win on conflict). | `data/corpus/`, `data/registry/dms_export.csv`, `data/real/` | Normalized document records |
| **B. Document store (versioned)** | Hold every document version with its lifecycle status and effective window; model supersedes-lineage. | Ingestion output | Version graph / table |
| **C. Chunking + embedding** | Split documents into citeable spans; embed for vector search; keep exact source text for quotes. | Document store | Chunks + vectors |
| **D. Vector index** | Store vectors + rich metadata (doc_id, version, effective_from/to, status, source_system) for filtered retrieval. | Chunks + vectors | Searchable index |
| **E. Change feed processor** | Apply `changes/release-NN/events.jsonl` **in order** (UPSERT / RETIRE / DELETE); honor future `effective_from`; log what changed. | `changes/release-*/` | Updated store + index, `changes_applied.md` |

### Online — answering a question
| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| **F. API / interface** | `/ask` (question + optional `as_of`), `/health`, small web UI; also a CLI. | HTTP / CLI | JSON answer |
| **G. Agent loop** | Plan → retrieve → call tools → check versions & dates → resolve conflicts → compose cited answer OR refuse. | Question + as_of | Answer + citations |
| **H. Retriever** | Vector search filtered by as-of date + status; returns spans with full citation metadata. | Query, as_of | Candidate cited spans |
| **I. Tools** | `business_day_calculator` (federal holiday calendar) and `sql_query` (read-only over the case DB). Live reg APIs = optional later. | Tool calls | Computed facts |
| **J. Answer composer** | Enforce citation format, apply conflict rule, decide refusal, produce the graded `predictions.jsonl` shape. | Agent output | Final answer JSON |

### Evaluation & delivery
| Component | Responsibility |
|---|---|
| **K. Eval harness** | Run `eval/questions_public.jsonl`; score accuracy by type, citation quality, refusal quality; produce `EVAL_REPORT.md` + `predictions.jsonl`. Used as a **CI gate**. |
| **L. Delivery (CI/CD)** | GitHub Actions: CI on PR (lint, unit tests, 20-question eval gate) → CD on merge (build Docker image, deploy, smoke-test live URL). Secrets in GitHub Secrets. |

---

## 4. Data flow (the two journeys)

**Build-time:** raw files → **(A)** ingest + reconcile → **(B)** versioned store → **(C)** chunk + embed → **(D)** vector index. **(E)** change releases mutate B & D over time.

**Query-time:** user → **(F)** `/ask` with `as_of` → **(G)** agent plans → **(H)** retrieve (date/version-filtered) and/or **(I)** call tools → **(J)** compose cited answer or refuse → response.

---

## 5. Cross-cutting design decisions

| Topic | Decision | Status |
|---|---|---|
| Language | Python 3.11+ | `DECIDED` |
| API framework | FastAPI (`/ask`, `/health`, web UI) | `DECIDED` |
| LLM | Claude (Anthropic API), model via env var | `DECIDED` |
| Retrieval approach | Vector RAG first; knowledge graph as a later level-up | `DECIDED` |
| Embeddings model | local sentence-transformers **vs** hosted API | `OPEN` |
| Vector store | e.g. Chroma / FAISS / sqlite-vec | `OPEN` |
| Conflict-resolution rule | authority tier × effective-window × recency (exact rule TBD) | `OPEN` |
| Refusal threshold | retrieval-score / coverage based | `OPEN` |
| Deploy target | Render / Fly.io / Railway / cloud | `OPEN` |

---

## 6. Build order (mirrors the roadmap days)
1. Ingestion (A) + document store (B)
2. Chunking/embedding (C) + vector index (D) + retriever (H) with as-of filter
3. Agent loop (G) + tools (I) — **test-first** for the business-day calculator
4. Conflict handling + refusal (J); baseline eval (K)
5. Change feed processor (E); re-run eval
6. API + web UI (F)
7. Docker → GitHub Actions CI/CD (L) → deploy

---

## 7. Open questions to revisit
- Embeddings + vector store choice (affects cost, deploy size, quality).
- How strictly to model the version graph (full lineage vs. effective-window lookup).
- Exact conflict-resolution ranking and how to surface "which source wins and why".
- Where refusal is decided (retriever confidence vs. agent judgment).
