# Ingestion Plan — Component A → B (Day 2)

> **Status:** APPROVED 2026-12-11. Decisions: **markitdown + SQLite + deterministic metadata**.

## Goal
Turn the **364 raw files + the registry** into a clean, **versioned document store**
that later retrieval can filter by **as-of date** and **status**. No embeddings yet
(that is Day 3 — see [`ARCHITECTURE_PLAN.md`](./ARCHITECTURE_PLAN.md)).

## What it produces
A `documents` store — **one row per document version**:

| column | source |
|---|---|
| `doc_id`, `version` | parsed from filename (`POL-001 … v4.pdf`), reconciled with registry |
| `title`, `source_system`, `status`, `effective_date` | registry (`dms_export.csv`) |
| `file_path`, `file_type`, `sha256` | computed during the walk |
| `raw_text`, `char_count` | extracted by the parser |
| `registry_matched`, `notes` | reconciliation flags (mismatch / blank / no registry row) |

## Steps
1. **Scaffolding** — `src/policypilot/` package, `pyproject.toml`, `pytest`, env-based config.
2. **File discovery** — walk `data/corpus/`, classify by extension.
3. **Parse** each file to text (approach = Decision 1).
4. **Metadata extraction** — `doc_id` = leading filename token; `version` = `v<N>`
   suffix (default `1` when absent, e.g. emails); compute `sha256`.
5. **Registry reconciliation** — real CSV parser (titles contain commas); join on
   `path`; rule **documents win over registry**; log every discrepancy/blank in `notes`.
6. **Persist** to the store (format = Decision 2).
7. **`ingest` command** — `python -m policypilot.ingest` → builds the store, prints a
   summary (counts by type, by status, # registry mismatches, # missing dates).

## Tests (test-first)
- Unit: `doc_id`/`version` parsing (incl. no-version email case); registry-reconciliation logic.
- Smoke: one sample file per type parses without error.

## Out of scope for Day 2 (by design)
- Embeddings / vector index → Day 3.
- Applying change releases (UPSERT/RETIRE/DELETE) → Day 6 (schema will already support it).
- `data/real/` regulations (clean markdown w/ version front-matter) → small second pass after corpus works.

---

## Decisions

### Decision 1 — Document parsing `PENDING`
| Option | Trade-off |
|---|---|
| **A. markitdown (unified)** ⭐ recommended | One lib, all 6 types → Markdown; ~5× less code; clean LLM-friendly text; less edge-case control |
| B. Per-type libraries | python-docx / pypdf / BeautifulSoup / openpyxl / python-pptx; full control + learning; more code to write/test/explain |
| C. Heavy-duty (Docling / unstructured / Tika) | Best messy-PDF fidelity; heavy deps (Tika needs Java), slower; overkill here |

### Decision 2 — Store format `PENDING`
| Option | Trade-off |
|---|---|
| **SQLite** ⭐ recommended | SQL-queryable, single file in `build/` (git-ignored), matches the case DB |
| JSONL | Simple, git-diffable; no SQL, slower to filter |
| Parquet | Columnar/analytics; overkill, extra deps |

### Decision 3 — Metadata extraction `RECOMMENDED: Deterministic`
| Option | Trade-off |
|---|---|
| **Deterministic** ⭐ | filename regex + registry; free, reproducible, easy to explain |
| LLM extraction | handles messy/missing cases; costs tokens, non-deterministic |
| Hybrid | deterministic first, LLM only for the ~50 blank-status / missing-date rows (later upgrade) |

## Recommended combo for a fast, explainable warm-up
**markitdown + SQLite + deterministic metadata** (Hybrid as a later upgrade if blanks hurt eval).

## New dependencies (if markitdown chosen)
`markitdown` (pulls its own extractors). If per-type: `python-docx, pypdf, beautifulsoup4, lxml, openpyxl, python-pptx`.
