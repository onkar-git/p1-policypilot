"""Deterministic metadata extraction from file names.

Document IDs look like: POL-001, CPS-SOP-211, JA-114, WI-031, MEMO-2021-08,
OB-2026-21, IA-2021-07, EML-008, CT-2018-01. They are the leading token of the
file name. Versions appear as a ` v<N>` suffix (e.g. "... v4.pdf"); many files
(e.g. emails) have no version.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

# leading token: 2+ uppercase letters, then one or more "-<alnum>" groups
_DOC_ID_RE = re.compile(r"^([A-Z]{2,}(?:-[A-Za-z0-9]+)+)")
# a " v<N>" (or "_v<N>") token, taken as the version suffix
_VERSION_RE = re.compile(r"[ _]v(\d+)", re.IGNORECASE)


def parse_doc_id(file_name: str) -> Optional[str]:
    """Return the document id from the start of the file name, or None."""
    m = _DOC_ID_RE.match(file_name.strip())
    return m.group(1) if m else None


def parse_version(file_name: str) -> Optional[int]:
    """Return the version from a ` v<N>` suffix, or None if absent.

    Uses the last match so a stray 'v2' earlier in a title does not win.
    """
    stem = Path(file_name).stem
    matches = _VERSION_RE.findall(stem)
    return int(matches[-1]) if matches else None


def file_type(path: Path) -> str:
    """Lower-cased file extension without the leading dot (e.g. 'pdf')."""
    return path.suffix.lower().lstrip(".")
