# CLAUDE.md — PolicyPilot

Instructions for Claude Code when working in this repo. Read this before making changes.

## What this is
PolicyPilot is an **agentic RAG assistant** for Harborline Bank's Card & Payment
Disputes team (US **Regulation E** and **Regulation Z**). An analyst asks a
dispute question; PolicyPilot answers with **citations**, respects an **as-of
date**, resolves conflicts between document versions, applies change releases,
uses **tools** (business-day calculator, SQL over the case database), and
**refuses honestly** when the documents do not cover the question.

This is the DataSense AI Launchpad **warm-up** project. It must ship like a
product: a public `/ask` API, Docker, and GitHub Actions CI/CD.

## Golden rules (never violate)
1. **Cite everything.** Every answer cites `doc_id`, document `version`, and an
   **exact quote** that appears **word-for-word** in that version. No quote, no claim.
2. **Respect the as-of date.** Answer using only document versions and regulation
   text that were *in force on the as-of date*. Never use a version that was
   superseded, retired, expired, or not yet effective on that date.
3. **Refuse honestly.** If the documents do not cover the question, set
   `"refused": true` and say so in plain words. Never invent an answer.
4. **Documents are the source of truth**, not the registry (`dms_export.csv`) —
   the registry is a real-world export and is sometimes wrong or incomplete.
5. **Never commit secrets.** No API keys, tokens, or credentials in the repo or
   git history. Config comes from **environment variables** only; in CI/CD,
   secrets live in **GitHub Secrets**.
6. **Use tools, don't guess.** Deadlines go through the business-day calculator
   (federal holiday calendar); case facts come from SQL over the case database.

## Stack
- **Language:** Python (3.11+)
- **API:** FastAPI — endpoints `/ask`, `/health`, plus a small web UI
- **LLM:** Claude (Anthropic API); model configurable via env var
- **Retrieval:** vector RAG first (cited, version- and date-aware); knowledge
  graph is a later level-up, not a day-one requirement
- **Embeddings / vector store:** TODO (decide when we build ingestion)
- **Case DB:** start with `data/db/harborline_disputes.sqlite`
- **Tests:** pytest

## How to run / test / deploy
> Fill these in as each piece is built. These are the intended canonical commands.
- Install deps:   `TODO`
- Ingest corpus:  `TODO`  (reads data/corpus, data/registry, data/real)
- Apply changes:  `TODO`  (applies changes/release-* in order)
- Ask a question: `TODO`  (CLI, takes a question + optional --as-of date)
- Run API:        `TODO`  (serves /ask and /health)
- Run tests:      `TODO`  (pytest)
- Run eval:       `TODO`  (scores eval/questions_public.jsonl)
- Build Docker:   `TODO`
- Deploy:         `TODO`  (CD on merge to main via GitHub Actions)

## Data (all in-repo — see docs/DATA_GUIDE.md)
- `data/corpus/` — 364 bank docs (docx, pdf, html, eml, xlsx, pptx) from 5 systems, incl. archived/old versions
- `data/registry/dms_export.csv` — doc registry: `doc_id`, `version`, `status`, `effective_date`, ... (imperfect)
- `data/db/` — case database (sqlite / csv / postgres); 8,182 dispute cases, holidays table, etc.
- `changes/release-NN_*/` — change releases: `events.jsonl` (UPSERT/RETIRE/DELETE) + `files/`; apply in order; `effective_from` can be in the future
- `data/real/` — versioned Reg E / Reg Z / Reg CC text + CFPB guidance/enforcement + holidays
- `eval/questions_public.jsonl` — 117 labeled questions, 10 types (fact, document_detail, as_of, deadline_calc, conflict, database, unanswerable, multi_hop, report_detail, decision_detail)

## Output contract (graded)
Write `submission/predictions.jsonl` — one JSON object per question in
`eval/questions_public.jsonl`:
```json
{"id": "Q002", "answer": "...", "as_of": "YYYY-MM-DD",
 "citations": [{"doc_id": "CPS-SOP-211", "version": 2, "quote": "exact sentence from the document"}],
 "reg_refs": ["12 CFR 1005.11(c)(2)"], "refused": false}
```
- `quote` must appear verbatim in the cited version.
- Unanswerable questions: `"refused": true` with a brief reason in `answer`.

## Planned project layout
> Target structure; create as we build. Keep app code under `src/`.
```
src/policypilot/      # ingestion, index/retrieval, agent loop, tools, api
tests/                # pytest; test-first for business-day calc + as-of logic
submission/           # predictions.jsonl, ARCHITECTURE.md, EVAL_REPORT.md, changes_applied.md
.github/workflows/    # CI (lint, tests, eval gate) + CD (build, deploy, smoke test)
Dockerfile
```
Do not touch `data/`, `changes/`, or `eval/questions_public.jsonl` — those are the given dataset.

## Workflow expectations
- Use **plan mode** for each component (ingestion, retrieval, agent, tools, API,
  workflows). Present the plan; the human reviews and approves before you build.
- **Test-first** for the business-day calculator and the version/as-of logic —
  write the tests, then the code.
- Keep every change consistent with the Golden rules above.
- The human must be able to **explain every line** of the Dockerfile and the
  GitHub Actions workflows — favor clarity over cleverness there.

## Engineering principles
- **KISS / YAGNI.** Build the simplest thing that satisfies the tests and the
  brief. Don't add config, abstraction, or layers until something actually
  needs them. Don't build for the 117 public questions — build for the problem.
- **Readable over clever.** Code is read far more than written. Clear names
  (doc_id, version, as_of), small single-purpose functions, obvious control flow.
- **Match the codebase.** Follow the style, naming, and structure already present.
- **Small, reviewable changes.** One logical change per commit/PR. Every PR
  must pass CI (lint, tests, eval gate) before merging — no direct pushes to main.
- **Test the risky logic first.** Business-day calculator and version/as-of
  logic get tests before code (also noted in Workflow).
- **Fail loudly, honestly.** Prefer clear errors over silent wrong behavior —
  mirrors the product rule of refusing rather than guessing.
