"""Configuration - all paths come from environment variables with sane defaults.

Per CLAUDE.md: config via environment variables only, no hardcoded secrets.
"""
from __future__ import annotations

import os
from pathlib import Path

# repo root = .../src/policypilot/config.py -> parents[2]
ROOT = Path(__file__).resolve().parents[2]

CORPUS_DIR = Path(os.environ.get("POLICYPILOT_CORPUS", ROOT / "data" / "corpus"))
REGISTRY_CSV = Path(os.environ.get("POLICYPILOT_REGISTRY", ROOT / "data" / "registry" / "dms_export.csv"))
DB_PATH = Path(os.environ.get("POLICYPILOT_DB", ROOT / "build" / "policypilot.db"))
