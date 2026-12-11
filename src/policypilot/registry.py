"""Load the document registry and reconcile it against the actual files.

Rule (from CLAUDE.md): the documents are the source of truth. The registry
(dms_export.csv) is a real-world export - useful but sometimes wrong or blank.
So identity (doc_id, version) comes from the file; status / effective_date /
owner come from the registry, and every mismatch or blank is recorded in `notes`.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Optional


def normalize_path(p: str) -> str:
    """Normalise a path for matching: forward slashes, trimmed, lower-cased."""
    return p.replace("\\", "/").strip().lower()


def load_registry(csv_path: Path) -> dict[str, dict]:
    """Return {normalised relative path -> registry row}."""
    rows: dict[str, dict] = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[normalize_path(row["path"])] = row
    return rows


def reconcile(
    rel_path: str,
    parsed_doc_id: Optional[str],
    parsed_version: Optional[int],
    registry: dict[str, dict],
) -> dict:
    """Combine file-derived identity with registry metadata.

    Returns a dict of the reconciled fields plus `registry_matched` and `notes`.
    """
    row = registry.get(normalize_path(rel_path))
    notes: list[str] = []

    if row is None:
        return {
            "doc_id": parsed_doc_id,
            "version": parsed_version if parsed_version is not None else 1,
            "title": None,
            "source_system": None,
            "status": None,
            "effective_date": None,
            "owner": None,
            "last_modified": None,
            "registry_matched": False,
            "notes": "no registry row",
        }

    reg_doc_id = (row.get("doc_id") or "").strip() or None
    reg_version_raw = (row.get("version") or "").strip()

    # documents win on identity
    doc_id = parsed_doc_id or reg_doc_id
    if parsed_doc_id and reg_doc_id and parsed_doc_id != reg_doc_id:
        notes.append(f"doc_id mismatch (file={parsed_doc_id}, registry={reg_doc_id})")

    if parsed_version is not None:
        version = parsed_version
        if reg_version_raw.isdigit() and parsed_version != int(reg_version_raw):
            notes.append(f"version mismatch (file={parsed_version}, registry={reg_version_raw})")
    elif reg_version_raw.isdigit():
        version = int(reg_version_raw)
    else:
        version = 1

    status = (row.get("status") or "").strip() or None
    if status is None:
        notes.append("blank status")

    effective_date = (row.get("effective_date") or "").strip() or None
    if effective_date is None:
        notes.append("blank effective_date")

    return {
        "doc_id": doc_id,
        "version": version,
        "title": (row.get("title") or "").strip() or None,
        "source_system": (row.get("source_system") or "").strip() or None,
        "status": status,
        "effective_date": effective_date,
        "owner": (row.get("owner") or "").strip() or None,
        "last_modified": (row.get("last_modified") or "").strip() or None,
        "registry_matched": True,
        "notes": "; ".join(notes),
    }
