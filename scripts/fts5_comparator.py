#!/usr/bin/env python3
"""SQLite FTS5 as a comparator beside `searchd` (S7-T4): the same passages, the same kind of answer, stated not tuned.

    fts5_comparator.py build  FOLDER INDEX [--tokenizer unicode61|tamil-marks] [--sync full|off]
    fts5_comparator.py update INDEX (--folder FOLDER | --changes FILE)
    fts5_comparator.py query  INDEX TEXT [--top-k 10]
    fts5_comparator.py serve  INDEX [--allow-write]     one JSON-RPC request per line on standard input
    fts5_comparator.py start [--splitter]               starts, imports what `query` imports (with --splitter, the splitter too), does nothing
    fts5_comparator.py check  INDEX --engine-index DIR [--searchd PATH] [--reader-limit-bytes N]

and, so that a scorer written for `searchd`'s command line can ask it (nothing in a scorer changes: `--searchd
fts5_comparator.py`): `index FOLDER --out INDEX`, `list-files INDEX --json`, `evidence INDEX QUERY`, `search FOLDER
QUERY --evidence` (the last builds the index in memory for the one request).

Standard library only (Python's `sqlite3`, which must have FTS5). One index is one directory holding one database file,
`passages.sqlite`.

What it is (the reasons are in the task file, docs/tasks/S7-T4.md):

- The passages are the repository's own splitter: `search_platform.core` (the walk's text rules, `file_chunks`,
  `_chunk_id`) with the engine's per-file limit (`MAX_FILE_BYTES`) applied. `check` compares every passage of an index
  with the engine's index of the same folder.
- One FTS5 table over the passage text (`text`); the chunk id, the path and the two line numbers are stored and not
  indexed (`UNINDEXED`), so the path is not searched (the engine's title field is a named difference). Ranking is
  `bm25(passages)` with its default weights.
- A request is cut into words as the engine's analyzer-v2 cuts it (`zig/src/core/analyzer_v2.zig` `tokenize`: NFC; a
  word starts at a letter or digit and continues through letters, digits, marks and ZWJ/ZWNJ; repeated words once) and
  becomes `"w1" OR "w2" OR ...`, each word a quoted string: the engine's lexical mode (`Engine.queryTraced`,
  `lexical_build.resolveTokensTraced`, `postings.SparseScorer`) scores a passage that holds ANY word, by the sum of the
  words' BM25 contributions; it has no phrase operator (a quote is punctuation), and punctuation only separates words.
- Journal mode WAL, `synchronous` FULL (or OFF in the labelled "no sync" variant), `fullfsync` off,
  `checkpoint_fullfsync` off, the default page size and cache size, and a `wal_checkpoint(TRUNCATE)` at the end of every
  build and update, so one database file is what is left on disk.
- Tokenizer: `unicode61` (the default). `tamil-marks` names the Tamil marks as token characters (labelled variant).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

DB_NAME = "passages.sqlite"
TOP_K = 10
COMPLETE_KEY = "complete"  # the row a build writes in its last transaction; every open checks it
BATCH_FILES = 2000  # a build commits after this many files (a bound on the WAL, not a tuning)
TAMIL_MARKS = "".join(chr(c) for c in (0x0B82, *range(0x0BBE, 0x0BC3), *range(0x0BC6, 0x0BC9), *range(0x0BCA, 0x0BCE),
                                       0x0BD7))
TOKENIZERS = {"unicode61": "unicode61", "tamil-marks": "unicode61 tokenchars '%s'" % TAMIL_MARKS}
SYNC = {"full": "FULL", "off": "OFF"}
_CORE = []


def core():
    """`search_platform.core`, imported on first use (a request does not need it)."""
    if not _CORE:
        from search_platform import core as module
        _CORE.append(module)
    return _CORE[0]


# ----------------------------------------------------------------------------------------------------------------
# The database
# ----------------------------------------------------------------------------------------------------------------

def tune(conn: sqlite3.Connection, sync: str) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=%s" % SYNC[sync])
    conn.execute("PRAGMA fullfsync=OFF")
    conn.execute("PRAGMA checkpoint_fullfsync=OFF")


def create(conn: sqlite3.Connection, tokenizer: str, sync: str) -> None:
    conn.execute("CREATE VIRTUAL TABLE passages USING fts5(text, chunk_id UNINDEXED, path UNINDEXED, "
                 "start_line UNINDEXED, end_line UNINDEXED, tokenize = \"%s\")" % TOKENIZERS[tokenizer])
    conn.execute("CREATE TABLE files(path TEXT PRIMARY KEY, size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, "
                 "first_row INTEGER NOT NULL, passages INTEGER NOT NULL) WITHOUT ROWID")
    conn.execute("CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID")
    conn.executemany("INSERT INTO meta VALUES(?, ?)", [("tokenizer", tokenizer), ("sync", sync)])


def db_path(index: Path) -> Path:
    return Path(index) / DB_NAME


def open_index(index: Path, must_exist: bool = True) -> sqlite3.Connection:
    path = db_path(index)
    if must_exist and not path.is_file():
        raise SystemExit("fts5_comparator: no index at %s" % index)
    conn = sqlite3.connect(str(path), isolation_level=None)
    meta = dict(conn.execute("SELECT key, value FROM meta")) if must_exist else {}
    if must_exist and meta.get(COMPLETE_KEY) != "1":
        conn.close()
        raise SystemExit("fts5_comparator: the index at %s is not complete (its build did not finish)" % index)
    tune(conn, meta.get("sync", "full"))
    return conn


def is_complete(index: Path) -> bool:
    """True when the database at `index` holds the row a finished build writes last (S7-T4 ruling 42)."""
    path = db_path(index)
    if not path.is_file():
        return False
    try:
        conn = sqlite3.connect(str(path), isolation_level=None)
    except sqlite3.Error:
        return False
    try:
        return conn.execute("SELECT value FROM meta WHERE key = ?", (COMPLETE_KEY,)).fetchone() == ("1",)
    except sqlite3.Error:
        return False
    finally:
        close_index(conn, index)


def close_index(conn: sqlite3.Connection, index: Path) -> None:
    """Close the connection and leave one file: this platform's SQLite keeps `-wal` and `-shm` after the last close, and
    after a `wal_checkpoint(TRUNCATE)` the first is empty and the second only a lock table, so both are removed."""
    conn.close()
    for suffix in ("-wal", "-shm"):
        try:
            if suffix == "-shm" or os.path.getsize(str(db_path(index)) + suffix) == 0:
                os.remove(str(db_path(index)) + suffix)
        except OSError:
            pass


class Clocks:
    """Two clocks inside a build or an update: Python's work (the walk, the read, the cut) and SQLite's (inserts,
    commits, the checkpoint), in nanoseconds."""

    def __init__(self):
        self.cut = 0
        self.sql = 0
        self.started = time.perf_counter_ns()

    def report(self) -> dict:
        return {"python_cut_ms": round(self.cut / 1e6, 3), "sqlite_ms": round(self.sql / 1e6, 3),
                "inside_ms": round((time.perf_counter_ns() - self.started) / 1e6, 3)}


# ----------------------------------------------------------------------------------------------------------------
# The passages (ruling 15): the repository's splitter
# ----------------------------------------------------------------------------------------------------------------

def cut(relative: str, text: str) -> list:
    """The passages of one file: (chunk_id, path, start_line, end_line, text)."""
    module = core()
    return [(module._chunk_id(relative, start, end, content), relative, start, end, content)
            for start, end, content, _section, _heading, _chunker in module.file_chunks(relative, text)]


def walk_files(root: Path, known: dict):
    """The files the walk reads, as `search_platform.core._walk` selects them (the same hidden-name and ignored-directory
    rule, then `_not_read_kind`), but a file whose size and modification time are the ones in `known` is not opened
    again. Yields (relative, path, size, mtime_ns, kept) for every file seen; `kept` is True for an unchanged file."""
    module = core()
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        parts = path.relative_to(root).parts
        if any(part in module.IGNORED_DIRECTORIES or part.startswith(".") for part in parts):
            continue
        relative = path.relative_to(root).as_posix()
        try:
            st = path.stat()
        except OSError:
            continue
        old = known.get(relative)
        if old is not None and old[0] == st.st_size and old[1] == st.st_mtime_ns:
            yield relative, path, st.st_size, st.st_mtime_ns, True
            continue
        if module._not_read_kind(path, relative) is not None:
            continue
        yield relative, path, st.st_size, st.st_mtime_ns, False


def read_and_cut(path: Path, relative: str, size: int) -> list:
    """The passages of a file on disk; [] for one the engine does not read (over its limit, not UTF-8, unreadable)."""
    if size > core().MAX_FILE_BYTES:
        return []
    try:
        text = path.read_bytes().decode("utf-8")
    except (UnicodeDecodeError, OSError):
        return []
    return cut(relative, text)


def insert_file(conn, relative: str, size: int, mtime_ns: int, rows: list, next_row: int, clocks: Clocks) -> int:
    """Replace nothing: add `rows` (already cut) as rows `next_row` upward and the file's line. Returns the next row."""
    started = time.perf_counter_ns()
    if rows:
        conn.executemany("INSERT INTO passages(rowid, text, chunk_id, path, start_line, end_line) VALUES(?, ?, ?, ?, ?, ?)",
                         [(next_row + i, r[4], r[0], r[1], r[2], r[3]) for i, r in enumerate(rows)])
    conn.execute("INSERT OR REPLACE INTO files VALUES(?, ?, ?, ?, ?)", (relative, size, mtime_ns, next_row, len(rows)))
    clocks.sql += time.perf_counter_ns() - started
    return next_row + len(rows)


def drop_file(conn, relative: str, clocks: Clocks) -> int:
    """Remove a file's passages and its line; returns how many passages went."""
    started = time.perf_counter_ns()
    row = conn.execute("SELECT first_row, passages FROM files WHERE path = ?", (relative,)).fetchone()
    count = 0
    if row is not None:
        first, count = row
        if count:
            conn.execute("DELETE FROM passages WHERE rowid BETWEEN ? AND ?", (first, first + count - 1))
        conn.execute("DELETE FROM files WHERE path = ?", (relative,))
    clocks.sql += time.perf_counter_ns() - started
    return count


def sql(conn, clocks: Clocks, statement: str, args=()):
    started = time.perf_counter_ns()
    try:
        return conn.execute(statement, args)
    finally:
        clocks.sql += time.perf_counter_ns() - started


def finish(conn, clocks: Clocks) -> None:
    sql(conn, clocks, "COMMIT")
    sql(conn, clocks, "PRAGMA wal_checkpoint(TRUNCATE)").fetchall()


def next_row_of(conn) -> int:
    return conn.execute("SELECT COALESCE(MAX(rowid), 0) + 1 FROM passages").fetchone()[0]


def count_of(conn) -> int:
    return conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0]


def build_into(conn, root: Path, clocks: Clocks) -> dict:
    """Fill an empty index (tables made) from a folder."""
    next_row = 1
    files = read = 0
    sql(conn, clocks, "BEGIN")
    walker = walk_files(root, {})
    while True:
        started = time.perf_counter_ns()
        item = next(walker, None)
        if item is None:
            clocks.cut += time.perf_counter_ns() - started
            break
        relative, path, size, mtime_ns, _kept = item
        rows = read_and_cut(path, relative, size)
        clocks.cut += time.perf_counter_ns() - started
        next_row = insert_file(conn, relative, size, mtime_ns, rows, next_row, clocks)
        files += 1
        read += 1 if rows else 0
        if files % BATCH_FILES == 0:
            sql(conn, clocks, "COMMIT")
            sql(conn, clocks, "BEGIN")
    sql(conn, clocks, "INSERT OR REPLACE INTO meta VALUES(?, ?)", (COMPLETE_KEY, "1"))  # the last row of the last transaction
    finish(conn, clocks)
    return {"files": files, "files_with_passages": read, "passages": next_row - 1}


def build(folder: Path, index: Path, tokenizer: str = "unicode61", sync: str = "full") -> dict:
    clocks = Clocks()
    index = Path(index)
    index.mkdir(parents=True, exist_ok=True)
    if db_path(index).exists():
        raise SystemExit("fts5_comparator: %s already holds an index" % index)
    conn = sqlite3.connect(str(db_path(index)), isolation_level=None)
    try:
        started = time.perf_counter_ns()
        tune(conn, sync)
        create(conn, tokenizer, sync)
        clocks.sql += time.perf_counter_ns() - started
        report = build_into(conn, Path(folder), clocks)
    finally:
        close_index(conn, index)
    report.update(clocks.report())
    report.update({"tokenizer": tokenizer, "sync": sync})
    return report


# ----------------------------------------------------------------------------------------------------------------
# Updates
# ----------------------------------------------------------------------------------------------------------------

def update_from_folder(conn, root: Path, clocks: Clocks) -> dict:
    """Bring the index up to date by walking the folder: a file new to the table is added, one whose size or
    modification time differs is cut again, one no longer there is removed (a rename is a removal and an addition)."""
    known = {p: (s, m) for p, s, m in conn.execute("SELECT path, size, mtime_ns FROM files")}
    sql(conn, clocks, "BEGIN")
    next_row = next_row_of(conn)
    seen = set()
    added = changed = removed = 0
    walker = walk_files(Path(root), known)
    while True:
        started = time.perf_counter_ns()
        item = next(walker, None)
        if item is None:
            clocks.cut += time.perf_counter_ns() - started
            break
        relative, path, size, mtime_ns, kept = item
        seen.add(relative)
        if kept:
            clocks.cut += time.perf_counter_ns() - started
            continue
        rows = read_and_cut(path, relative, size)
        clocks.cut += time.perf_counter_ns() - started
        drop_file(conn, relative, clocks)
        next_row = insert_file(conn, relative, size, mtime_ns, rows, next_row, clocks)
        if relative in known:
            changed += 1
        else:
            added += 1
    for relative in sorted(set(known) - seen):
        drop_file(conn, relative, clocks)
        removed += 1
    finish(conn, clocks)
    return {"added": added, "changed": changed, "removed": removed}


def apply_changes(conn, request: dict, clocks: Clocks) -> dict:
    """The harness's change list (`{"changes": [{"op", "root_id", "path", "content_base64"}]}`): `add` and `change`
    carry the file's new content, `remove` names a path. One transaction."""
    sql(conn, clocks, "BEGIN")
    next_row = next_row_of(conn)
    added = changed = removed = 0
    for change in request.get("changes", []):
        relative, op = change["path"], change["op"]
        known = conn.execute("SELECT 1 FROM files WHERE path = ?", (relative,)).fetchone() is not None
        if op == "remove":
            if known:
                drop_file(conn, relative, clocks)
                removed += 1
            continue
        if op not in ("add", "change"):
            sql(conn, clocks, "ROLLBACK")
            raise ValueError("unknown change op: %s" % op)
        started = time.perf_counter_ns()
        data = base64.b64decode(change["content_base64"])
        rows = []
        if len(data) <= core().MAX_FILE_BYTES:
            try:
                rows = cut(relative, data.decode("utf-8"))
            except UnicodeDecodeError:
                rows = []
        clocks.cut += time.perf_counter_ns() - started
        drop_file(conn, relative, clocks)
        next_row = insert_file(conn, relative, len(data), 0, rows, next_row, clocks)
        if known:
            changed += 1
        else:
            added += 1
    finish(conn, clocks)
    return {"added": added, "changed": changed, "removed": removed}


def run_update(index: Path, folder=None, request=None) -> dict:
    clocks = Clocks()
    conn = open_index(index)
    try:
        report = update_from_folder(conn, folder, clocks) if folder is not None else apply_changes(conn, request, clocks)
        report["passages"] = count_of(conn)
    finally:
        close_index(conn, index)
    report.update(clocks.report())
    return report


# ----------------------------------------------------------------------------------------------------------------
# A request
# ----------------------------------------------------------------------------------------------------------------

def _is_letter_or_digit(c: str) -> bool:
    return unicodedata.category(c)[0] in "LN"


def _is_continue(c: str) -> bool:
    return _is_letter_or_digit(c) or unicodedata.category(c) in ("Mn", "Mc")


def request_words(text: str) -> list:
    """A request's words as the engine's analyzer-v2 cuts them (without the case fold, which FTS5 does): NFC, variation
    selectors dropped; a word starts at a letter or digit, continues through letters, digits, marks (Mn, Mc) and a
    ZWJ or ZWNJ that is followed by more of the run; every other character ends it. Each word once."""
    text = unicodedata.normalize("NFC", text)
    chars = [c for c in text if not (0xFE00 <= ord(c) <= 0xFE0F or 0xE0100 <= ord(c) <= 0xE01EF)]
    words, seen, i, n = [], set(), 0, len(chars)
    while i < n:
        if not _is_letter_or_digit(chars[i]):
            i += 1
            continue
        j = i + 1
        while j < n:
            if _is_continue(chars[j]) or (chars[j] in "‌‍" and j + 1 < n and _is_continue(chars[j + 1])):
                j += 1
            else:
                break
        word = "".join(chars[i:j])
        if word.casefold() not in seen:
            seen.add(word.casefold())
            words.append(word)
        i = j
    return words


def match_expression(text: str):
    """The MATCH expression of a request: each word a quoted string, joined by OR; None for a request with no word."""
    words = request_words(text)
    if not words:
        return None
    return " OR ".join('"%s"' % w.replace('"', '""') for w in words)


def search(conn, text: str, top_k: int = TOP_K) -> dict:
    """The answer to a request, from the text stored in the index: up to `top_k` passages in rank order, each with the
    chunk id, the citation (path, first and last line), the text and a score (the negated bm25: larger is better)."""
    if top_k < 1:
        raise ValueError("top_k must be at least 1, not %d" % top_k)
    expression = match_expression(text)
    results = []
    if expression is not None:
        rows = conn.execute("SELECT chunk_id, path, start_line, end_line, text, bm25(passages) FROM passages "
                            "WHERE passages MATCH ? ORDER BY bm25(passages), rowid LIMIT ?", (expression, top_k))
        results = [{"chunk_id": cid, "citation": {"path": path, "start_line": start, "end_line": end},
                    "content": content, "score": -rank} for cid, path, start, end, content, rank in rows]
    return {"tool": "search_knowledge", "query": text, "match": expression, "results": results}


# ----------------------------------------------------------------------------------------------------------------
# serve
# ----------------------------------------------------------------------------------------------------------------

def handle(conn, line: bytes, allow_write: bool, index: Path):
    """One request line to one response document (a dict). A line that is not a JSON object, an unknown method and a
    request that fails each get an error answer; the session goes on (S7-T4 ruling 42)."""
    identifier = None
    try:
        request = json.loads(line)
        if not isinstance(request, dict):
            raise ValueError("a request is a JSON object")
        identifier = request.get("id")
        method, params = request.get("method"), request.get("params") or {}
        if method == "search_knowledge":
            result = search(conn, params["query"], int(params.get("top_k", TOP_K)))
        elif method == "apply_changes":
            if not allow_write:
                raise PermissionError("writes are not allowed: start with --allow-write")
            result = apply_changes(conn, params, Clocks())
        else:
            return {"jsonrpc": "2.0", "id": identifier, "error": {"code": -32601, "message": "unknown method: %s" % method}}
    except Exception as error:  # noqa: BLE001 - any failure of one request is its answer, the session goes on
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        return {"jsonrpc": "2.0", "id": identifier, "error": {"code": -32000, "message": "%s: %s" % (type(error).__name__, error)}}
    return {"jsonrpc": "2.0", "id": identifier, "result": result}


def serve(index: Path, allow_write: bool) -> int:
    conn = open_index(index)
    if allow_write:
        core()  # a session that takes writes loads the splitter when it starts, not at its first write
    out = sys.stdout.buffer
    try:
        for line in sys.stdin.buffer:
            if not line.strip():
                continue
            out.write((json.dumps(handle(conn, line, allow_write, index), ensure_ascii=False,
                                  separators=(",", ":")) + "\n").encode("utf-8"))
            out.flush()
    finally:
        close_index(conn, index)
    return 0


# ----------------------------------------------------------------------------------------------------------------
# check (ruling 15): the comparator's passages against the engine's index, whole
# ----------------------------------------------------------------------------------------------------------------

def comparator_rows(index: Path):
    conn = open_index(index)
    try:
        yield from conn.execute("SELECT chunk_id, path, start_line, end_line, text FROM passages")
    finally:
        close_index(conn, index)


def engine_records_by_reader(engine_index: Path) -> dict:
    """The engine's passages by `index_size_budget.load_index`: id -> (path, start, end, text)."""
    import index_size_budget
    loaded = index_size_budget.load_index(Path(engine_index))
    records = loaded["documents"][1]
    out = {}
    for r in records:
        text = r["text"]
        out[r["id"] if isinstance(r["id"], str) else r["id"].decode("ascii")] = (
            r["path"] if isinstance(r["path"], str) else r["path"].decode("utf-8"), r["start"], r["end"],
            text if isinstance(text, str) else text.decode("utf-8"))
    return out


def check_by_reader(index: Path, engine_index: Path) -> dict:
    engine = engine_records_by_reader(engine_index)
    engine_count = len(engine)
    mine = differ = only_mine = 0
    examples = []
    for cid, path, start, end, text in comparator_rows(index):
        mine += 1
        theirs = engine.pop(cid, None)
        if theirs is None:
            only_mine += 1
            examples.append({"id": cid, "problem": "not in the engine's index"})
        elif theirs != (path, start, end, text):
            differ += 1
            examples.append({"id": cid, "problem": "path, lines or text differ"})
    return {"way": "load_index", "comparator_passages": mine, "engine_passages": engine_count,
            "only_in_comparator": only_mine, "only_in_engine": len(engine), "differ": differ,
            "equal": mine == engine_count and not only_mine and not engine and not differ, "examples": examples[:5]}


def check_by_serve(index: Path, engine_index: Path, searchd: Path) -> dict:
    """Where the reader would hold too much: `list_sources` for the count, `read_chunk` of every id of the comparator."""
    import subprocess
    proc = subprocess.Popen([str(searchd), "serve", str(engine_index)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    counter = [0]

    def call(method, params):
        counter[0] += 1
        proc.stdin.write((json.dumps({"jsonrpc": "2.0", "id": counter[0], "method": method, "params": params},
                                     ensure_ascii=False) + "\n").encode("utf-8"))
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())

    mine = differ = missing = duplicates = 0
    seen = set()
    examples = []
    try:
        engine_count, cursor = 0, None
        while True:
            page = call("list_sources", {"cursor": cursor} if cursor else {}).get("result", {})
            engine_count += sum(item.get("chunks", 0) for item in page.get("sources", page.get("files", [])))
            cursor = page.get("next_cursor")
            if not cursor:
                break
        for cid, path, start, end, text in comparator_rows(index):
            mine += 1
            if cid in seen:  # one passage held twice (counts per id, S7-T4 ruling 42)
                duplicates += 1
                examples.append({"id": cid, "problem": "held more than once"})
                continue
            seen.add(cid)
            answer = call("read_chunk", {"chunk_id": cid})
            result = answer.get("result")
            if not result:
                missing += 1
                examples.append({"id": cid, "problem": "read_chunk refused"})
                continue
            cite = result.get("citation", {})
            if (cite.get("path"), cite.get("start_line"), cite.get("end_line"), result.get("content")) != (path, start, end, text):
                differ += 1
                examples.append({"id": cid, "problem": "path, lines or text differ"})
    finally:
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=60)
        except Exception:  # noqa: BLE001
            os.killpg(proc.pid, 9)
            proc.wait()
        proc.stdout.close()
    return {"way": "list_sources+read_chunk", "comparator_passages": mine, "engine_passages": engine_count,
            "only_in_comparator": missing, "only_in_engine": max(0, engine_count - len(seen) + missing), "differ": differ,
            "duplicates": duplicates, "distinct_ids": len(seen),
            "equal": len(seen) == engine_count and mine == engine_count and not missing and not differ and not duplicates,
            "examples": examples[:5]}


def run_check(index: Path, engine_index: Path, searchd, reader_limit: int) -> dict:
    sections = sum(p.stat().st_size for p in Path(engine_index).iterdir()
                   if p.name.startswith(("documents-", "source-")) and p.is_file())
    if sections > reader_limit and searchd is not None:
        report = check_by_serve(index, engine_index, Path(searchd))
    else:
        report = check_by_reader(index, engine_index)
    report["reader_limit_bytes"] = reader_limit
    report["documents_and_source_bytes"] = sections
    return report


# ----------------------------------------------------------------------------------------------------------------
# The command line
# ----------------------------------------------------------------------------------------------------------------

def envelope(answer: dict) -> dict:
    """What a scorer written for `searchd evidence` reads: `results`, each with `citation` and `content`."""
    return {"results": answer["results"]}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__.split("\n\n")[0], file=sys.stderr)
        return 2
    command, rest = argv[0], argv[1:]
    parser = argparse.ArgumentParser(prog="fts5_comparator.py " + command)
    if command == "start":
        if "--splitter" in rest:  # the start cell with the splitter imported (S7-T4 ruling 39)
            core()
        return 0
    if command in ("build", "index"):
        parser.add_argument("folder", type=Path)
        parser.add_argument("index", type=Path, nargs="?")
        parser.add_argument("--out", type=Path, default=None)
        parser.add_argument("--tokenizer", choices=sorted(TOKENIZERS), default="unicode61")
        parser.add_argument("--sync", choices=sorted(SYNC), default="full")
        parser.add_argument("--filename-index", action="store_true")
        args = parser.parse_args(rest)
        target = args.out or args.index
        if target is None:
            parser.error("an index directory is needed")
        print(json.dumps(build(args.folder, target, args.tokenizer, args.sync)))
        return 0
    if command == "update":
        parser.add_argument("index", type=Path)
        parser.add_argument("--folder", type=Path)
        parser.add_argument("--changes", type=Path)
        parser.add_argument("--json", action="store_true")
        args = parser.parse_args(rest)
        if (args.folder is None) == (args.changes is None):
            parser.error("exactly one of --folder and --changes")
        request = json.loads(args.changes.read_text(encoding="utf-8")) if args.changes else None
        print(json.dumps(run_update(args.index, args.folder, request)))
        return 0
    if command == "query":
        parser.add_argument("index", type=Path)
        parser.add_argument("text")
        parser.add_argument("--top-k", type=int, default=TOP_K)
        args = parser.parse_args(rest)
        conn = open_index(args.index)
        try:
            print(json.dumps(search(conn, args.text, args.top_k), ensure_ascii=False))
        finally:
            close_index(conn, args.index)
        return 0
    if command == "evidence":
        parser.add_argument("index", type=Path)
        parser.add_argument("text")
        parser.add_argument("--top-k", type=int, default=TOP_K)
        parser.add_argument("--search-field", default="both")
        args = parser.parse_args(rest)
        conn = open_index(args.index)
        try:
            print(json.dumps(envelope(search(conn, args.text, args.top_k)), ensure_ascii=False))
        finally:
            close_index(conn, args.index)
        return 0
    if command == "search":
        parser.add_argument("folder", type=Path)
        parser.add_argument("text")
        parser.add_argument("--top-k", type=int, default=TOP_K)
        parser.add_argument("--search-field", default="both")
        parser.add_argument("--evidence", action="store_true")
        args = parser.parse_args(rest)
        conn = sqlite3.connect(":memory:", isolation_level=None)
        clocks = Clocks()
        create(conn, "unicode61", "full")
        build_into(conn, args.folder, clocks)
        print(json.dumps(envelope(search(conn, args.text, args.top_k)), ensure_ascii=False))
        return 0
    if command == "list-files":
        parser.add_argument("index", type=Path)
        parser.add_argument("--json", action="store_true")
        parser.add_argument("--page-size", type=int, default=100)
        parser.add_argument("--cursor", default=None)
        args = parser.parse_args(rest)
        conn = open_index(args.index)
        try:
            after = args.cursor or ""
            rows = conn.execute("SELECT path, passages FROM files WHERE passages > 0 AND path > ? ORDER BY path LIMIT ?",
                                (after, args.page_size + 1)).fetchall()
        finally:
            close_index(conn, args.index)
        page = rows[:args.page_size]
        print(json.dumps({"files": [{"path": p, "status": "indexed", "chunks": n} for p, n in page],
                          "next_cursor": page[-1][0] if len(rows) > args.page_size else None}, ensure_ascii=False))
        return 0
    if command == "serve":
        parser.add_argument("index", type=Path)
        parser.add_argument("--allow-write", action="store_true")
        args = parser.parse_args(rest)
        return serve(args.index, args.allow_write)
    if command == "check":
        parser.add_argument("index", type=Path)
        parser.add_argument("--engine-index", type=Path, required=True)
        parser.add_argument("--searchd", type=Path, default=None)
        parser.add_argument("--reader-limit-bytes", type=int, default=64 * 1024 * 1024)
        args = parser.parse_args(rest)
        print(json.dumps(run_check(args.index, args.engine_index, args.searchd, args.reader_limit_bytes)))
        return 0
    print("fts5_comparator: unknown command %s" % command, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
