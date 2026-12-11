"""The versioned document store (SQLite). One row per document version.

Schema is designed so change releases (Day 6) can later UPSERT / RETIRE / DELETE
versions and so retrieval can filter by status and effective_date (as-of logic).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    file_path        TEXT PRIMARY KEY,
    doc_id           TEXT,
    version          INTEGER,
    title            TEXT,
    source_system    TEXT,
    status           TEXT,
    effective_date   TEXT,
    owner            TEXT,
    last_modified    TEXT,
    file_type        TEXT,
    sha256           TEXT,
    char_count       INTEGER,
    raw_text         TEXT,
    registry_matched INTEGER,
    notes            TEXT,
    ingested_at      TEXT
);
CREATE INDEX IF NOT EXISTS idx_documents_doc_id ON documents(doc_id);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
"""

_COLUMNS = [
    "file_path", "doc_id", "version", "title", "source_system", "status",
    "effective_date", "owner", "last_modified", "file_type", "sha256",
    "char_count", "raw_text", "registry_matched", "notes", "ingested_at",
]


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)


def upsert(conn: sqlite3.Connection, record: dict) -> None:
    placeholders = ", ".join("?" for _ in _COLUMNS)
    cols = ", ".join(_COLUMNS)
    values = [record.get(c) for c in _COLUMNS]
    conn.execute(
        f"INSERT OR REPLACE INTO documents ({cols}) VALUES ({placeholders})",
        values,
    )
