"""SQLite FTS5 beside the engine, an arm with its build time counted (S9-T27 ruling 9).

The passages and the query words are those of `scripts/fts5_comparator.py` (the repository's splitter, the engine's
word cut). This module does not use that script's `build` or `close_index`, which remove SQLite's side files: the
harness removes nothing.
"""

from __future__ import annotations

import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fts5_comparator as fts  # noqa: E402
import harness_sampler as hs  # noqa: E402

SETTINGS = {"content": "the table keeps its own copy of the text (content= not set)", "detail": "full (default)",
            "merge": "automerge 4, crisismerge 16 (defaults; no optimize run)", "journal_mode": "WAL",
            "synchronous": "FULL", "fullfsync": "off", "tokenizer": "unicode61",
            "checkpoint": "wal_checkpoint(TRUNCATE) at the end of the build, counted in the build time",
            "scope": "none: this arm knows no labels and does not index paths, so it cannot answer by file name"}


def build(folder: Path, index: Path) -> tuple:
    index.mkdir(parents=True)
    started = time.monotonic()
    connection = sqlite3.connect(str(index / fts.DB_NAME), isolation_level=None)
    fts.tune(connection, "full")
    fts.create(connection, "unicode61", "full")
    report = fts.build_into(connection, folder, fts.Clocks())
    report["seconds"] = time.monotonic() - started
    report["index_bytes"] = sum(size for size, _ in hs.listing(index).values())
    report["sqlite_version"] = sqlite3.sqlite_version
    return connection, report


def search(connection, text: str, top_k: int = 10) -> list:
    return [{"path": r["citation"]["path"], "start_line": r["citation"]["start_line"],
             "end_line": r["citation"]["end_line"], "content": r["content"], "score": r["score"]}
            for r in fts.search(connection, text, top_k)["results"]]
