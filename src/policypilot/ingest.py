"""Ingestion orchestrator and CLI.

Run with:  python -m policypilot.ingest

Walks the corpus, extracts text + metadata, reconciles against the registry,
and writes one row per document version into the SQLite store. Prints a summary.
"""
from __future__ import annotations

import hashlib
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from . import config, store
from .metadata import file_type, parse_doc_id, parse_version
from .parse import extract_text
from .registry import load_registry, reconcile


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def discover(corpus_dir: Path) -> list[Path]:
    return sorted(p for p in corpus_dir.rglob("*") if p.is_file())


def run() -> dict:
    registry = load_registry(config.REGISTRY_CSV)
    files = discover(config.CORPUS_DIR)

    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = store.connect(config.DB_PATH)
    store.init(conn)
    conn.execute("DELETE FROM documents")  # full rebuild each run

    by_type: Counter = Counter()
    by_status: Counter = Counter()
    unmatched = mismatches = missing_dates = parse_errors = 0

    for i, path in enumerate(files, 1):
        rel = path.relative_to(config.CORPUS_DIR).as_posix()
        meta = reconcile(rel, parse_doc_id(path.name), parse_version(path.name), registry)

        try:
            text = extract_text(path)
        except Exception as exc:  # keep going; record the failure
            text = ""
            parse_errors += 1
            suffix = f"parse error: {exc.__class__.__name__}"
            meta["notes"] = f"{meta['notes']}; {suffix}" if meta["notes"] else suffix

        record = {
            "file_path": rel,
            "file_type": file_type(path),
            "sha256": sha256_of(path),
            "char_count": len(text),
            "raw_text": text,
            "ingested_at": datetime.now(timezone.utc).isoformat(),
            **meta,
        }
        store.upsert(conn, record)

        by_type[record["file_type"]] += 1
        by_status[meta["status"] or "(blank)"] += 1
        if not meta["registry_matched"]:
            unmatched += 1
        if "mismatch" in meta["notes"]:
            mismatches += 1
        if meta["effective_date"] is None:
            missing_dates += 1

        if i % 50 == 0:
            print(f"  ... {i}/{len(files)} files", file=sys.stderr)

    conn.commit()
    conn.close()

    summary = {
        "total_files": len(files),
        "by_type": dict(by_type),
        "by_status": dict(by_status),
        "unmatched_in_registry": unmatched,
        "identity_mismatches": mismatches,
        "missing_effective_dates": missing_dates,
        "parse_errors": parse_errors,
        "db_path": str(config.DB_PATH),
    }
    _print_summary(summary)
    return summary


def _print_summary(s: dict) -> None:
    print("\n=== Ingestion summary ===")
    print(f"Total files ingested : {s['total_files']}")
    print(f"By file type         : {s['by_type']}")
    print(f"By status            : {s['by_status']}")
    print(f"Not in registry      : {s['unmatched_in_registry']}")
    print(f"Identity mismatches  : {s['identity_mismatches']}")
    print(f"Missing eff. dates   : {s['missing_effective_dates']}")
    print(f"Parse errors         : {s['parse_errors']}")
    print(f"Store written to     : {s['db_path']}")


if __name__ == "__main__":
    run()
