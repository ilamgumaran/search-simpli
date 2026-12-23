#!/usr/bin/env python3
"""S6-T28 Part 1: a prototype of `profile-v1`, the record of what one file holds (plan step H4).

Not engine code and not the Python reference: it states the rules of `docs/decisions/0007-a-profile-per-file.md`
(sections 3 and 4) as runnable code, so that the note's numbers come from the rules as written. Standard library
plus `src/search_platform/core.py` (line numbering, Markdown headings, the analyser, the reference chunker).

Commands (each writes its output to stdout; the evidence files in `docs/evidence/s6-t28/part1/` are these outputs):

    profile_v1.py judged FOLDER LABELS_JSON       kind agreement with the generator's labels, every disagreement,
                                                  and the files where two kinds each claim more than a third
    profile_v1.py fixtures                        the fixture list of the specification, one record each
    profile_v1.py records FOLDER [--terms]        one record per file (JSON lines), sorted by path
    profile_v1.py sizes FOLDER INDEX_DIR          bytes each field costs per file (JSON form and stored form),
                                                  the stored section's bytes and its share of the index's bytes
    profile_v1.py terms-scope FOLDER HIDDEN_PREFIX  ruling 3: a visible file's `terms` with the whole index's
                                                  statistics against the visible scope's, HIDDEN_PREFIX hidden

`modified_ms` is read from the folder (`os.stat`, `st_mtime_ns // 1_000_000`); `same_as` counts the other files of
the folder with the same SHA-256; `terms` needs statistics and is filled only by `--terms`, `fixtures` and
`terms-scope` (from the reference chunker's chunks of the same folder: chunk counts, as the engine's BM25 uses).
"""

from __future__ import annotations

import bisect
import collections
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from search_platform import core  # noqa: E402

HEAD_BYTES = 65_536
TITLE_CAP = 120
HEADINGS_CAP = 12
TERMS_CAP = 12
SCRIPTS_CAP = 3
MONTHS_CAP = 24
TITLE_FROM_LINE = {"prose", "markdown", "list", "other-text"}
KINDS = ("prose", "markdown", "table", "structured", "log", "source", "list", "other-text")

# --------------------------------------------------------------------------------------------- extensions ---

MARKDOWN_EXT = {".md", ".markdown", ".mdown", ".mkd", ".mkdn"}
STRUCTURED_EXT = {".json", ".jsonl", ".ndjson", ".geojson", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
                  ".properties", ".plist", ".xml", ".xsd", ".xsl", ".xslt"}
TABLE_EXT = {".csv": ",", ".tsv": "\t", ".tab": "\t", ".psv": "|"}
LOG_EXT = {".log"}
SOURCE_EXT = {
    ".py", ".pyi", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh",
    ".m", ".mm", ".swift", ".java", ".kt", ".kts", ".scala", ".go", ".rs", ".zig", ".rb", ".php", ".pl", ".pm",
    ".lua", ".r", ".jl", ".dart", ".cs", ".fs", ".vb", ".sql", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".bat",
    ".cmd", ".css", ".scss", ".sass", ".less", ".html", ".htm", ".xhtml", ".vue", ".svelte", ".el", ".clj",
    ".ex", ".exs", ".erl", ".hs", ".ml", ".mli", ".nim", ".groovy", ".gradle", ".cmake", ".mk", ".asm", ".s",
}
SOURCE_NAMES = {"Makefile", "makefile", "GNUmakefile", "Dockerfile", "Containerfile", "Rakefile", "Gemfile",
                "Justfile", "justfile", "Vagrantfile", "Jenkinsfile", "CMakeLists.txt"}


def extension(path: str) -> str:
    """The last `.suffix` of the base name, lower-cased (ASCII); '' when the name has none or starts with it."""
    name = path.rsplit("/", 1)[-1]
    dot = name.rfind(".")
    return name[dot:].lower() if dot > 0 else ""


# ----------------------------------------------------------------------------------------------- the head ---

def split_text(data: bytes) -> tuple[str, list[str], bool]:
    """(text without a leading BOM, the head's lines, whether the head is the whole file).

    The head is the first 65,536 bytes after the BOM, cut back to a code-point boundary; when the file is longer,
    the head's last line is dropped (it may be cut), unless it is the only one."""
    body = data[3:] if data.startswith(b"\xef\xbb\xbf") else data
    text = body.decode("utf-8")
    if len(body) <= HEAD_BYTES:
        return text, text.splitlines(), True
    cut = HEAD_BYTES
    while cut > 0 and (body[cut] & 0xC0) == 0x80:
        cut -= 1
    head = body[:cut].decode("utf-8").splitlines()
    if len(head) > 1:
        head = head[:-1]
    return text, head, False


# --------------------------------------------------------------------------------------------------- JSON ---

JSON_WS = " \t\n\r"
_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


class _End(Exception):
    pass


class _Bad(Exception):
    pass


def json_scan(s: str, complete: bool) -> tuple[bool, list[str]]:
    """Validate `s` as one JSON text (RFC 8259) or, when not `complete`, as a prefix of one; return the object
    keys at depth 1 in order of first appearance. Iterative: no recursion limit."""
    n = len(s)
    i = 0
    keys: list[str] = []
    stack: list[str] = []  # '{' or '['

    def ws(i: int) -> int:
        while i < n and s[i] in JSON_WS:
            i += 1
        return i

    def string(i: int) -> tuple[int, str]:
        # s[i] == '"'
        out = []
        i += 1
        while True:
            if i >= n:
                raise _End
            c = s[i]
            if c == '"':
                return i + 1, "".join(out)
            if c == "\\":
                if i + 1 >= n:
                    raise _End
                e = s[i + 1]
                if e in '"\\/bfnrt':
                    out.append(e)
                    i += 2
                    continue
                if e == "u":
                    hexd = s[i + 2:i + 6]
                    if len(hexd) < 4:
                        if all(h in "0123456789abcdefABCDEF" for h in hexd):
                            raise _End
                        raise _Bad
                    if not all(h in "0123456789abcdefABCDEF" for h in hexd):
                        raise _Bad
                    out.append(chr(int(hexd, 16)))
                    i += 6
                    continue
                raise _Bad
            if ord(c) < 0x20:
                raise _Bad
            out.append(c)
            i += 1

    def scalar(i: int) -> int:
        c = s[i]
        if c == '"':
            return string(i)[0]
        for word in ("true", "false", "null"):
            if s.startswith(word, i):
                return i + len(word)
            if word.startswith(s[i:]) and i + len(word) > n:
                raise _End
        m = _NUMBER.match(s, i)
        if m and m.end() > i:
            if m.end() == n:
                raise _End  # a number may go on
            return m.end()
        if c == "-" and i + 1 == n:
            raise _End
        raise _Bad

    try:
        i = ws(0)
        if i >= n:
            raise _End
        expect = "value"  # value, key_or_close, colon, comma_or_close, key, end
        while True:
            i = ws(i)
            if i >= n:
                if expect == "end":
                    break
                raise _End
            c = s[i]
            if expect == "end":
                raise _Bad
            if expect in ("value", "value_or_close"):
                if c == "]" and expect == "value_or_close":
                    stack.pop()
                    i += 1
                    expect = "comma_or_close" if stack else "end"
                    continue
                if c in "{[":
                    stack.append(c)
                    i += 1
                    expect = "key_or_close" if c == "{" else "value_or_close"
                    continue
                i = scalar(i)
                expect = "comma_or_close" if stack else "end"
                continue
            if expect in ("key_or_close", "key"):
                if c == "}" and expect == "key_or_close":
                    stack.pop()
                    i += 1
                    expect = "comma_or_close" if stack else "end"
                    continue
                if c != '"':
                    raise _Bad
                i, key = string(i)
                if len(stack) == 1 and key not in keys:
                    keys.append(key)
                expect = "colon"
                continue
            if expect == "colon":
                if c != ":":
                    raise _Bad
                i += 1
                expect = "value"
                continue
            if expect == "comma_or_close":
                top = stack[-1]
                if c == ",":
                    i += 1
                    expect = "key" if top == "{" else "value"
                    continue
                if (c == "}" and top == "{") or (c == "]" and top == "["):
                    stack.pop()
                    i += 1
                    expect = "comma_or_close" if stack else "end"
                    continue
                raise _Bad
    except _End:
        return (not complete), keys
    except _Bad:
        return False, keys
    return True, keys


def first_nonspace(s: str) -> str:
    for c in s:
        if not c.isspace():
            return c
    return ""


def is_json_document(head: str, complete: bool) -> tuple[bool, list[str], str]:
    stripped = head.lstrip(JSON_WS)
    if not stripped or stripped[0] not in "{[":
        return False, [], ""
    ok, keys = json_scan(head, complete)
    return ok, keys, stripped[0]


def is_json_lines(nonblank: list[str]) -> tuple[bool, list[str]]:
    if len(nonblank) < 2:
        return False, []
    first_keys: list[str] = []
    for index, line in enumerate(nonblank):
        body = line.strip(JSON_WS)
        if not body or body[0] not in "{[":
            return False, []
        ok, keys = json_scan(body, True)
        if not ok:
            return False, []
        if index == 0 and body[0] == "{":
            first_keys = keys
    return True, first_keys


# ---------------------------------------------------------------------------------------------- markup ---

def markup_start(head: str) -> str:
    s = head.lstrip()
    if s.startswith("<?xml"):
        end = s.find("?>")
        s = s[end + 2:].lstrip() if end >= 0 else ""
    return s


def is_html(head: str) -> bool:
    s = markup_start(head)[:16].lower()
    return s.startswith("<!doctype html") or (s.startswith("<html") and (len(s) == 5 or s[5] in " \t\r\n>"))


_TAG_NAME = re.compile(r"[A-Za-z_:][A-Za-z0-9_:.\-]*")


def xml_scan(head: str, complete: bool) -> tuple[bool, list[str]]:
    """A shallow well-formedness check: tags nest and close, one root, no text outside it. Returns the distinct
    names of the root's direct children, in order."""
    s = head
    n = len(s)
    if not (s.lstrip().startswith("<")):
        return False, []
    i = 0
    stack: list[str] = []
    children: list[str] = []
    root_done = False
    root_seen = False
    while i < n:
        lt = s.find("<", i)
        text = s[i:] if lt < 0 else s[i:lt]
        if text.strip() and (not stack):
            return False, children  # text outside the root
        if lt < 0:
            break
        i = lt
        if s.startswith("<!--", i):
            end = s.find("-->", i + 4)
            if end < 0:
                return (not complete), children
            i = end + 3
            continue
        if s.startswith("<![CDATA[", i):
            end = s.find("]]>", i + 9)
            if end < 0:
                return (not complete), children
            i = end + 3
            continue
        if s.startswith("<?", i):
            end = s.find("?>", i + 2)
            if end < 0:
                return (not complete), children
            i = end + 2
            continue
        if s.startswith("<!", i):
            end = s.find(">", i + 2)
            if end < 0:
                return (not complete), children
            i = end + 1
            continue
        # a start or end tag: find its '>' outside quotes
        j = i + 1
        quote = ""
        while j < n:
            c = s[j]
            if quote:
                if c == quote:
                    quote = ""
            elif c in "\"'":
                quote = c
            elif c == ">":
                break
            j += 1
        if j >= n:
            return (not complete), children
        inner = s[i + 1:j]
        i = j + 1
        if inner.startswith("/"):
            m = _TAG_NAME.match(inner, 1)
            if not m or not stack or stack[-1] != m.group(0):
                return False, children
            stack.pop()
            if not stack:
                root_done = True
            continue
        m = _TAG_NAME.match(inner)
        if not m:
            return False, children
        name = m.group(0)
        if root_done:
            return False, children  # a second root
        if len(stack) == 1 and name not in children:
            children.append(name)
        if not stack:
            root_seen = True
        if inner.endswith("/"):
            if not stack:
                root_done = True
            continue
        stack.append(name)
    if complete:
        return (root_seen and not stack), children
    return root_seen, children


# ----------------------------------------------------------------------------------------------- tables ---

LINE_BREAKS = set(core._LINE_BREAKS)
DELIMITERS = [("tab", "\t"), ("comma", ","), ("semicolon", ";"), ("pipe", "|")]


def csv_records(text: str, delim: str, complete: bool) -> list[list[str]]:
    """RFC 4180 records over every line terminator of `str.splitlines` (CRLF one), quotes `"` with `""`
    inside; a quote not at the start of a field is a plain character. Blank records are left out; when the text
    is not the whole file, the last record (it may be cut) is left out."""
    records: list[list[str]] = []
    fields: list[str] = []
    field: list[str] = []
    i = 0
    n = len(text)
    quoted = False
    at_start = True
    while i < n:
        c = text[i]
        if quoted:
            if c == '"':
                if i + 1 < n and text[i + 1] == '"':
                    field.append('"')
                    i += 2
                    continue
                quoted = False
                i += 1
                continue
            field.append(c)
            i += 1
            continue
        if c == '"' and at_start:
            quoted = True
            at_start = False
            i += 1
            continue
        if c == delim:
            fields.append("".join(field))
            field = []
            at_start = True
            i += 1
            continue
        if c in LINE_BREAKS:
            fields.append("".join(field))
            records.append(fields)
            fields, field, at_start = [], [], True
            i += 2 if (c == "\r" and i + 1 < n and text[i + 1] == "\n") else 1
            continue
        field.append(c)
        at_start = False
        i += 1
    if field or fields:
        fields.append("".join(field))
        records.append(fields)
        if not complete:
            records.pop()
    elif not complete and records:
        pass
    return [r for r in records if not (len(r) == 1 and not r[0].strip())]


_PIPE_SPLIT = re.compile(r"(?<!\\)\|")
_SEPARATOR_CELL = re.compile(r"^\s*:?-+:?\s*$")


def pipe_records(nonblank: list[str]) -> list[list[str]]:
    out = []
    for line in nonblank:
        s = line.strip()
        if len(s) >= 2 and s[0] == "|" and s[-1] == "|":
            out.append(_PIPE_SPLIT.split(s[1:-1]))
        else:
            out.append([s])
    return out


def is_separator_row(fields: list[str]) -> bool:
    return len(fields) >= 1 and all(_SEPARATOR_CELL.match(f) for f in fields)


def mode_columns(records: list[list[str]]) -> int:
    counts = collections.Counter(len(r) for r in records)
    if not counts:
        return 0
    best = max(counts.values())
    return max(c for c, k in counts.items() if k == best)


def table_shape(name: str, delim: str, head: str, nonblank: list[str], complete: bool, ext: str):
    records = pipe_records(nonblank) if name == "pipe" else csv_records(head, delim, complete)
    if not records:
        return None
    c = mode_columns(records)
    with_c = sum(1 for r in records if len(r) == c)
    return records, c, with_c


def table_test(head: str, nonblank: list[str], complete: bool, ext: str):
    """K6: the first delimiter (tab, comma, semicolon, pipe) whose records mostly have one field count."""
    for name, delim in DELIMITERS:
        shape = table_shape(name, delim, head, nonblank, complete, ext)
        if shape is None:
            continue
        records, c, with_c = shape
        least = 2
        if name in ("comma", "semicolon") and TABLE_EXT.get(ext) != delim:
            least = 3
        if c >= least and with_c >= 2 and with_c * 5 >= len(records) * 4:
            return name, delim, records, c
    return None


def table_info(name: str, records: list[list[str]], c: int) -> dict:
    rows = [r for r in records if len(r) == c]
    separator = 0
    header = False
    if name == "pipe":
        first = next((k for k, r in enumerate(records) if len(r) == c), None)
        if first is not None and first + 1 < len(records) and is_separator_row(records[first + 1]):
            header = True
        separator = sum(1 for r in rows if is_separator_row(r))
    else:
        first = rows[0] if rows else None
        if first is not None and records and records[0] is first:
            cells = [f.strip() for f in first]
            if all(cells) and not any(numeric_like(f) for f in cells) and len(set(cells)) == len(cells):
                header = True
                for later in rows[1:50]:
                    if any(later[k].strip() == cells[k] for k in range(c)):
                        header = False
                        break
    return {"delimiter": name, "columns": c, "rows": len(rows) - separator - (1 if header else 0), "header": header}


def header_names(name: str, records: list[list[str]], c: int) -> list[str]:
    for r in records:
        if len(r) == c:
            return [cap(f.strip()) for f in r][:HEADINGS_CAP]
    return []


# -------------------------------------------------------------------------------------------------- logs ---

_STAMP = re.compile(
    r"(?:[0-9]{4}[-/.][0-9]{2}[-/.][0-9]{2}(?![0-9])"
    r"|[0-9]{2}:[0-9]{2}(?::[0-9]{2})?(?![0-9])"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [ 0-9][0-9] [0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"|(?:TRACE|DEBUG|INFO|NOTICE|WARNING|WARN|ERROR|ERR|FATAL|CRITICAL|CRIT|SEVERE)(?=[\s:\]\-]|$))"
)


def starts_with_stamp(line: str) -> bool:
    s = line[1:] if line[:1] in "[(<" else line
    return _STAMP.match(s) is not None


def log_test(nonblank: list[str]) -> bool:
    records = [line for line in nonblank if not line[0].isspace()]
    stamped = sum(1 for r in records if starts_with_stamp(r))
    return stamped >= 2 and stamped * 2 > len(records)


# ----------------------------------------------------------------------------------- Markdown and source ---

_BULLET = re.compile(r"^\s*(?:[-*+\u2022]|[0-9]{1,3}[.)])\s+\S")
_MD_BULLET = re.compile(r"^\s{0,3}(?:[-*+]|[0-9]{1,9}[.)])\s+\S")
_LINK = re.compile(r"\[[^\]\n]+\]\([^)\n]+\)")


def markdown_syntax(lines: list[str]) -> tuple[int, int, int]:
    """(headings, fenced blocks, lines with Markdown syntax: headings, fence markers, items, links, pipe rows)."""
    structure = core._markdown_structure(lines)
    heading_lines = {h["line"] for h in structure["headings"]}
    fence_lines = set()
    for start, end in structure["fences"]:
        fence_lines.add(start)
        if end - 1 > start:
            fence_lines.add(end - 1)
    syntax = 0
    for k, line in enumerate(lines):
        if not line.strip():
            continue
        s = line.strip()
        if (k in heading_lines or k in fence_lines or _MD_BULLET.match(line) or _LINK.search(line)
                or (len(s) >= 2 and s[0] == "|" and s[-1] == "|")):
            syntax += 1
    return len(structure["headings"]), len(structure["fences"]), syntax


CODE_STARTS = ("def ", "class ", "import ", "from ", "#include", "#define", "package ", "func ", "fn ", "pub ",
               "const ", "let ", "var ", "function ", "function(", "public ", "private ", "static ", "struct ",
               "enum ", "using ", "namespace ", "export ", "return ", "return;", "echo ", "elif ", "else:",
               "else {", "} else", "//", "/*", "*/", "<?php", "@")
CODE_ENDS = (";", "{", "}", "};", "):", ") {", "=>", "\\")
CODE_HAS = (" = ", "==", "!=", "&&", "||", "=>", "->", "::", "();", "()")


def code_like(line: str) -> bool:
    s = line.strip()
    return s.startswith(CODE_STARTS) or s.endswith(CODE_ENDS) or any(h in s for h in CODE_HAS)


def source_test(nonblank: list[str]) -> bool:
    if len(nonblank) < 3:
        return False
    return sum(1 for line in nonblank if code_like(line)) * 2 >= len(nonblank)


_KV = re.compile(r"^\s*(?:- )?[A-Za-z_][A-Za-z0-9_.\-]*\s*[:=](?:\s|$)")
_SECTION = re.compile(r"^\[[^\]]+\]\s*$")
_BARE_KEY = re.compile(r"^\s*(?:- )?[A-Za-z_][A-Za-z0-9_.\-]*:\s*$")
_ASSIGN = re.compile(r"^\s*[A-Za-z_][A-Za-z0-9_.\-]*\s*=\s*\S")
_COMMENT = re.compile(r"^\s*[#;]")


def key_value_test(nonblank: list[str]) -> bool:
    lines = [line for line in nonblank if not _COMMENT.match(line)]
    if len(lines) < 3:
        return False
    kv = sum(1 for line in lines if _KV.match(line) or _SECTION.match(line))
    if kv * 5 < len(lines) * 4:
        return False
    for k, line in enumerate(lines):
        if _SECTION.match(line) or _ASSIGN.match(line):
            return True
        if _BARE_KEY.match(line) and k + 1 < len(lines) and lines[k + 1][:1].isspace():
            return True
    return False


def key_value_keys(lines: list[str]) -> list[str]:
    keys: list[str] = []
    for line in lines:
        if not line.strip() or _COMMENT.match(line) or line[0].isspace():
            continue
        m = _SECTION.match(line)
        if m:
            name = line.strip()[1:-1].strip()
        else:
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_.\-]*)\s*[:=](?:\s|$)", line)
            if not m:
                continue
            name = m.group(1)
        if name not in keys:
            keys.append(name)
    return [cap(k) for k in keys[:HEADINGS_CAP]]


SENTENCE_END = (".", "!", "?", "\u2026", "\u3002", "\u0964", "\u061f")


def list_item(line: str) -> bool:
    """A bullet or numbered line, or a short line (at most 60 code points) that does not end like a sentence;
    either way it holds a letter or a digit (fixture `misc/rule.txt`: a ruled box is not a list)."""
    if not any(unicodedata.category(ch)[0] in "LN" for ch in line):
        return False
    if _BULLET.match(line):
        return True
    s = line.strip()
    return len(s) <= 60 and not s.endswith(SENTENCE_END)


def list_test(nonblank: list[str]) -> bool:
    if len(nonblank) < 2:
        return False
    return sum(1 for line in nonblank if list_item(line)) * 10 >= len(nonblank) * 7


def letter_share_half(head_lines: list[str]) -> bool:
    letters = other = 0
    for line in head_lines:
        for ch in line:
            if ch.isspace():
                continue
            if unicodedata.category(ch)[0] in "LM":
                letters += 1
            else:
                other += 1
    # Letters are at least a third of the non-space code points (fixture `notes/dates.txt`: sentences full of
    # dates and numbers are still sentences).
    return letters * 3 >= letters + other and letters > 0


# ----------------------------------------------------------------------------------------- the decision ---

def decide(path: str, data: bytes) -> dict:
    """The kind of the file, by the decision list K1-K15 (first rule that holds), and what the rule found."""
    text, head_lines, complete = split_text(data)
    head = text if complete else "\n".join(head_lines)
    nonblank = [line for line in head_lines if line.strip()]
    ext = extension(path)
    name = path.rsplit("/", 1)[-1]
    out = {"text": text, "head_lines": head_lines, "nonblank": nonblank, "complete": complete, "ext": ext,
           "table": None, "keys": [], "rule": ""}
    if not nonblank:
        out.update(kind="other-text", rule="K1 empty")
        return out
    ok, keys, opener = is_json_document(head, complete)
    if ok:
        out.update(kind="structured", rule="K2 JSON", keys=keys if opener == "{" else [])
        return out
    ok, keys = is_json_lines(nonblank)
    if ok:
        out.update(kind="structured", rule="K3 JSON lines", keys=keys)
        return out
    if is_html(head):
        out.update(kind="source", rule="K4 HTML")
        return out
    if markup_start(head).startswith("<"):
        ok, children = xml_scan(head, complete)
        if ok:
            out.update(kind="structured", rule="K5 XML", keys=[cap(c) for c in children[:HEADINGS_CAP]])
            return out
    found = table_test(head, nonblank, complete, ext)
    if found:
        tname, delim, records, c = found
        out.update(kind="table", rule=f"K6 table ({tname})", table=table_info(tname, records, c),
                   keys=header_names(tname, records, c))
        return out
    if log_test(nonblank):
        out.update(kind="log", rule="K7 log")
        return out
    # K8: the extension, where the content gave no certain shape.
    if ext in MARKDOWN_EXT:
        out.update(kind="markdown", rule="K8 extension")
        return out
    if ext in STRUCTURED_EXT:
        out.update(kind="structured", rule="K8 extension", keys=key_value_keys(head_lines))
        return out
    if ext in TABLE_EXT:
        delim = TABLE_EXT[ext]
        tname = next(n for n, d in DELIMITERS if d == delim)
        shape = table_shape(tname, delim, head, nonblank, complete, ext)
        records, c, _ = shape if shape else ([], 0, 0)
        out.update(kind="table", rule="K8 extension", table=table_info(tname, records, c) if records else None,
                   keys=header_names(tname, records, c) if records else [])
        return out
    if ext in LOG_EXT:
        out.update(kind="log", rule="K8 extension")
        return out
    if ext in SOURCE_EXT or name in SOURCE_NAMES:
        out.update(kind="source", rule="K8 extension")
        return out
    if nonblank[0].startswith("#!"):
        out.update(kind="source", rule="K9 shebang")
        return out
    headings, fences, syntax = markdown_syntax(head_lines)
    if (headings or fences) and syntax >= 2:
        out.update(kind="markdown", rule="K10 Markdown syntax")
        return out
    if source_test(nonblank):
        out.update(kind="source", rule="K11 code lines")
        return out
    if key_value_test(nonblank):
        out.update(kind="structured", rule="K12 key-value", keys=key_value_keys(head_lines))
        return out
    if list_test(nonblank):
        out.update(kind="list", rule="K13 list")
        return out
    if letter_share_half(head_lines):
        out.update(kind="prose", rule="K14 prose")
        return out
    out.update(kind="other-text", rule="K15 other")
    return out


# -------------------------------------------------------------------------------- line claims (ruling 2) ---

def line_claims(path: str, data: bytes, decided: dict) -> dict[str, int]:
    """Ruling 2's count: the kind that claims each line of the head.

    Not counted: blank lines, Markdown headings and fence markers, and a pipe table's separator row (they are the
    container, not content). In a file decided `source` or `structured` every other line is claimed by that kind
    (code and data are read whole), in a `log` every line by `log` (continuations belong to their record), in a
    `table` each row with the table's field count by `table`. Every other line takes the first of: a row of the
    file's most regular delimiter (the K6 thresholds without the 80 % share: at least 2 rows with one field count,
    at least 3 fields for a comma or a semicolon, 2 for a tab or a pipe), a log record start, a JSON or markup line
    (starts with `{`, `[`, `]`, `}`, `<`, or `"key":`), a code line (`code_like`), a list item (`list_item`), a
    sentence (prose, letters at least half), other text."""
    kind = decided["kind"]
    head_lines = decided["head_lines"]
    nonblank = decided["nonblank"]
    structure = core._markdown_structure(head_lines)
    neutral = {h["line"] for h in structure["headings"]}
    for start, end in structure["fences"]:
        neutral.update((start, end - 1))
    for k, line in enumerate(head_lines):
        s = line.strip()
        if len(s) >= 2 and s[0] == "|" and s[-1] == "|" and is_separator_row(pipe_records([line])[0]):
            neutral.add(k)
    best = None
    for name, delim in DELIMITERS:
        rows = pipe_records(nonblank) if name == "pipe" else [line.split(delim) for line in nonblank]
        c = mode_columns(rows)
        with_c = sum(1 for r in rows if len(r) == c)
        least = 3 if name in ("comma", "semicolon") else 2
        if c >= least and with_c >= 2 and (best is None or with_c > best[2]):
            best = (name, delim, with_c, c)
    if kind == "table" and decided["table"]:
        tname = decided["table"]["delimiter"]
        best = (tname, dict(DELIMITERS)[tname], 0, decided["table"]["columns"])
    claims: collections.Counter = collections.Counter()
    for k, line in enumerate(head_lines):
        if not line.strip() or k in neutral:
            continue
        s = line.strip()
        if kind in ("source", "structured", "log"):
            claims[kind] += 1
            continue
        if best is not None:
            name, delim, _, c = best
            fields = pipe_records([line])[0] if name == "pipe" else line.split(delim)
            if len(fields) == c and (name != "pipe" or (s[0] == "|" and s[-1] == "|")):
                claims["table"] += 1
                continue
        if not line[0].isspace() and starts_with_stamp(line):
            claims["log"] += 1
        elif s[0] in "{[]}<" or re.match(r'^"[^"]*"\s*:', s):
            claims["structured"] += 1
        elif code_like(line):
            claims["source"] += 1
        elif list_item(line):
            claims["list"] += 1
        else:
            claims["prose" if letter_share_half([line]) else "other-text"] += 1
    return dict(claims)


# ------------------------------------------------------------------------------------------------ scripts ---

# (first, last, script): the blocks counted, by name. Generic combining-mark blocks are not counted at all.
SCRIPT_BLOCKS = [
    (0x0000, 0x024F, "Latin"), (0x0250, 0x02AF, "Latin"), (0x02B0, 0x02FF, "Latin"),
    (0x0370, 0x03FF, "Greek"), (0x0400, 0x052F, "Cyrillic"), (0x0530, 0x058F, "Armenian"),
    (0x0590, 0x05FF, "Hebrew"), (0x0600, 0x06FF, "Arabic"), (0x0700, 0x074F, "Syriac"), (0x0750, 0x077F, "Arabic"),
    (0x0780, 0x07BF, "Thaana"), (0x08A0, 0x08FF, "Arabic"), (0x0900, 0x097F, "Devanagari"),
    (0x0980, 0x09FF, "Bengali"), (0x0A00, 0x0A7F, "Gurmukhi"), (0x0A80, 0x0AFF, "Gujarati"),
    (0x0B00, 0x0B7F, "Oriya"), (0x0B80, 0x0BFF, "Tamil"), (0x0C00, 0x0C7F, "Telugu"), (0x0C80, 0x0CFF, "Kannada"),
    (0x0D00, 0x0D7F, "Malayalam"), (0x0D80, 0x0DFF, "Sinhala"), (0x0E00, 0x0E7F, "Thai"), (0x0E80, 0x0EFF, "Lao"),
    (0x0F00, 0x0FFF, "Tibetan"), (0x1000, 0x109F, "Myanmar"), (0x10A0, 0x10FF, "Georgian"),
    (0x1100, 0x11FF, "Hangul"), (0x1200, 0x139F, "Ethiopic"), (0x13A0, 0x13FF, "Cherokee"),
    (0x1780, 0x17FF, "Khmer"), (0x1800, 0x18AF, "Mongolian"), (0x1C80, 0x1C8F, "Cyrillic"),
    (0x1C90, 0x1CBF, "Georgian"), (0x1D00, 0x1DBF, "Latin"), (0x1E00, 0x1EFF, "Latin"), (0x1F00, 0x1FFF, "Greek"),
    (0x2C60, 0x2C7F, "Latin"), (0x2D00, 0x2D2F, "Georgian"), (0x2D80, 0x2DDF, "Ethiopic"),
    (0x2DE0, 0x2DFF, "Cyrillic"), (0x2E80, 0x2FDF, "Han"), (0x3005, 0x3007, "Han"), (0x3040, 0x309F, "Hiragana"),
    (0x30A0, 0x30FF, "Katakana"), (0x3100, 0x312F, "Bopomofo"), (0x3130, 0x318F, "Hangul"),
    (0x31A0, 0x31BF, "Bopomofo"), (0x31F0, 0x31FF, "Katakana"), (0x3400, 0x4DBF, "Han"), (0x4E00, 0x9FFF, "Han"),
    (0xA000, 0xA4CF, "Yi"), (0xA640, 0xA69F, "Cyrillic"), (0xA720, 0xA7FF, "Latin"), (0xA8E0, 0xA8FF, "Devanagari"),
    (0xA960, 0xA97F, "Hangul"), (0xAB30, 0xAB6F, "Latin"), (0xAC00, 0xD7AF, "Hangul"), (0xD7B0, 0xD7FF, "Hangul"),
    (0xF900, 0xFAFF, "Han"), (0xFB00, 0xFB06, "Latin"), (0xFB1D, 0xFB4F, "Hebrew"), (0xFB50, 0xFDFF, "Arabic"),
    (0xFE70, 0xFEFF, "Arabic"), (0xFF21, 0xFF5A, "Latin"), (0xFF66, 0xFF9F, "Katakana"),
    (0xFFA0, 0xFFDC, "Hangul"), (0x11FC0, 0x11FFF, "Tamil"), (0x20000, 0x3134F, "Han"),
]
GENERIC_MARK_BLOCKS = [(0x0300, 0x036F), (0x1AB0, 0x1AFF), (0x1DC0, 0x1DFF), (0x20D0, 0x20FF), (0xFE20, 0xFE2F)]
_STARTS = [b[0] for b in SCRIPT_BLOCKS]


def script_of(cp: int) -> str:
    k = bisect.bisect_right(_STARTS, cp) - 1
    if k >= 0 and SCRIPT_BLOCKS[k][0] <= cp <= SCRIPT_BLOCKS[k][1]:
        return SCRIPT_BLOCKS[k][2]
    return "Other"


def counted_letter(ch: str) -> bool:
    """A letter for `scripts`: General_Category L*, M*, Nl or No (the analyser's word code points without Nd and
    without ZWJ/ZWNJ), outside the generic combining-mark blocks."""
    cp = ord(ch)
    category = unicodedata.category(ch)
    if not (category[0] in "LM" or category in ("Nl", "No")):
        return False
    return not any(lo <= cp <= hi for lo, hi in GENERIC_MARK_BLOCKS)


def scripts_of(text: str) -> list[dict]:
    counts: collections.Counter = collections.Counter()
    for ch in text:
        if ch.isascii():
            if ch.isalpha():
                counts["Latin"] += 1
            continue
        if counted_letter(ch):
            counts[script_of(ord(ch))] += 1
    total = sum(counts.values())
    if not total:
        return []
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:SCRIPTS_CAP]
    return [{"script": name, "percent": (200 * count + total) // (2 * total)} for name, count in ranked]


# ----------------------------------------------------------------------------------------- dates, numbers ---

MONTHS = {name: k + 1 for k, name in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"])}
MONTHS.update({name[:3]: num for name, num in list(MONTHS.items())})
MONTHS["sept"] = 9
_MONTH = r"(?i:january|february|march|april|may|june|july|august|september|october|november|december" \
         r"|sept|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)"
_DATE_ISO = re.compile(r"(?<![0-9A-Za-z_/.\-])([0-9]{4})-([0-9]{2})-([0-9]{2})(?![0-9])")
_DATE_SLASH = re.compile(r"(?<![0-9A-Za-z_/.\-])([0-9]{4})/([0-9]{2})/([0-9]{2})(?![0-9/])")
_DATE_DMY = re.compile(r"(?<![0-9A-Za-z_])([0-9]{1,2})(?:st|nd|rd|th)? (" + _MONTH + r") ([0-9]{4})(?![0-9])")
_DATE_MDY = re.compile(r"(?<![0-9A-Za-z_])(" + _MONTH + r") ([0-9]{1,2})(?:st|nd|rd|th)?, ([0-9]{4})(?![0-9])")
_AMBIGUOUS = [
    re.compile(r"(?<![0-9A-Za-z_/.\-])([0-9]{1,2})/([0-9]{1,2})/([0-9]{4}|[0-9]{2})(?![0-9/])"),
    re.compile(r"(?<![0-9A-Za-z_/.\-])([0-9]{1,2})\.([0-9]{1,2})\.([0-9]{4})(?![0-9.])"),
    re.compile(r"(?<![0-9A-Za-z_/.\-])([0-9]{1,2})-([0-9]{1,2})-([0-9]{4})(?![0-9\-])"),
]
_TIME = re.compile(r"(?<![0-9])[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?(?![0-9])")
_NUMBER_RUN = re.compile(r"(?<![0-9A-Za-z_])(?<![0-9][.,])[0-9]+(?:[.,][0-9]+)*(?![0-9A-Za-z_])")
CURRENCY_SIGNS = "\u00a3$\u20ac\u00a5\u20b9\u20a9\u20bd\u00a2\u20ba\u20aa\u20ab\u0e3f"
CURRENCY_CODES = {"GBP", "USD", "EUR", "INR", "JPY", "CHF", "CAD", "AUD", "NZD", "SEK", "NOK", "DKK", "PLN", "CZK",
                  "LKR", "SGD", "MYR", "ZAR", "CNY", "HKD"}
_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def valid_date(y: int, m: int, d: int) -> bool:
    if not (1000 <= y <= 9999 and 1 <= m <= 12 and d >= 1):
        return False
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    return d <= (29 if m == 2 and leap else _DAYS[m - 1])


def dates_and_spans(text: str) -> tuple[list[str], int, list[tuple[int, int]]]:
    found: list[tuple[int, int, str]] = []
    for pattern, order in ((_DATE_ISO, "ymd"), (_DATE_SLASH, "ymd"), (_DATE_DMY, "dmy"), (_DATE_MDY, "mdy")):
        for m in pattern.finditer(text):
            if order == "ymd":
                y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            elif order == "dmy":
                d, mo, y = int(m.group(1)), MONTHS[m.group(2).lower()], int(m.group(3))
            else:
                mo, d, y = MONTHS[m.group(1).lower()], int(m.group(2)), int(m.group(3))
            if valid_date(y, mo, d):
                found.append((m.start(), m.end(), f"{y:04d}-{mo:02d}-{d:02d}"))
    found.sort()
    kept: list[tuple[int, int, str]] = []
    for item in found:
        if kept and item[0] < kept[-1][1]:
            continue
        kept.append(item)
    spans = [(s, e) for s, e, _ in kept]
    ambiguous = 0
    for pattern in _AMBIGUOUS:
        for m in pattern.finditer(text):
            a, b = int(m.group(1)), int(m.group(2))
            if not (1 <= a <= 31 and 1 <= b <= 31 and (a <= 12 or b <= 12)):
                continue
            if any(m.start() < e and s < m.end() for s, e in spans):
                continue
            spans.append((m.start(), m.end()))
            ambiguous += 1
    return [iso for _, _, iso in kept], ambiguous, spans


def dates_field(dates: list[str], ambiguous: int) -> dict:
    """Part 2, ruling P6: `months`, the distinct `YYYY-MM` of the unambiguous dates, ascending, the latest 24 when
    there are more; `months_more` the earlier ones left out."""
    months = sorted({d[:7] for d in dates})
    more = max(0, len(months) - MONTHS_CAP)
    return {"count": len(dates), "earliest": min(dates) if dates else None, "latest": max(dates) if dates else None,
            "ambiguous_dates": ambiguous, "months": months[more:], "months_more": more}


def numbers_of(text: str, date_spans: list[tuple[int, int]]) -> dict:
    chars = list(text)
    for s, e in date_spans:
        for k in range(s, e):
            chars[k] = " "
    for m in _TIME.finditer("".join(chars)):
        for k in range(m.start(), m.end()):
            chars[k] = " "
    masked = "".join(chars)
    plain = amounts = 0
    for m in _NUMBER_RUN.finditer(masked):
        before = masked[max(0, m.start() - 4):m.start()]
        after = masked[m.end():m.end() + 4]
        amount = (
            (before[-1:] and before[-1] in CURRENCY_SIGNS)
            or (before[-2:-1] and before[-2] in CURRENCY_SIGNS and before[-1] == " ")
            or (after[:1] and after[0] in CURRENCY_SIGNS)
            or (after[:2] and len(after) >= 2 and after[0] == " " and after[1] in CURRENCY_SIGNS)
            or (before.endswith(" ") and before[:3] in CURRENCY_CODES and (m.start() < 5 or not masked[m.start() - 5].isalnum()))
            or (after.startswith(" ") and after[1:4] in CURRENCY_CODES
                and (m.end() + 4 >= len(masked) or not masked[m.end() + 4].isalnum()))
        )
        if amount:
            amounts += 1
        else:
            plain += 1
    return {"plain": plain, "amounts": amounts}


def numeric_like(cell: str) -> bool:
    if _NUMBER_RUN.fullmatch(cell):
        return True
    dates, ambiguous, _ = dates_and_spans(cell)
    return bool(dates or ambiguous)


# --------------------------------------------------------------------------------------- title, headings ---

def cap(text: str, limit: int = TITLE_CAP) -> str:
    return text[:limit]


def title_and_headings(path: str, decided: dict) -> tuple[str | None, list[str]]:
    text = decided["text"]
    markdownish = extension(path) in MARKDOWN_EXT or decided["kind"] == "markdown"
    heading_texts: list[str] = []
    if markdownish:
        structure = core._markdown_structure(core._markdown_lines(text))
        heading_texts = [cap(h["text"]) for h in structure["headings"]]
    kind = decided["kind"]
    title = None
    if heading_texts:
        title = heading_texts[0]
    elif kind in TITLE_FROM_LINE:
        # Part 2, ruling P7: the first non-empty line only for these kinds; a Markdown file's front matter is
        # skipped (ruling P11: the Markdown chunker never keeps it, so a reader without the bytes has none of it).
        skip = 0
        if markdownish:
            front = core._markdown_structure(core._markdown_lines(text))["front_matter"]
            skip = front["end"] + 1 if front else 0
        for line in decided["head_lines"][skip:]:
            if line.strip():
                title = cap(line.strip())
                break
    if kind == "markdown":
        headings = heading_texts[:HEADINGS_CAP]
    elif kind == "table":
        headings = decided["keys"] if decided["table"] and decided["table"]["header"] else []
    elif kind == "structured":
        headings = decided["keys"][:HEADINGS_CAP]
    else:
        headings = []
    return title, headings


# ------------------------------------------------------------------------------------------------ terms ---

class Statistics:
    """Chunk-level statistics (what the engine's BM25 uses): the chunk count and each term's chunk frequency."""

    def __init__(self, chunks: list[dict]):
        self.count = len(chunks)
        self.df: collections.Counter = collections.Counter()
        for chunk in chunks:
            self.df.update(chunk["terms"].keys())

    def idf(self, term: str) -> float:
        df = self.df.get(term, 0)
        return math.log(1.0 + (self.count - df + 0.5) / (df + 0.5))


def term_kept(term: str) -> bool:
    """A term of `terms` has at least two code points and a letter: digit runs (`06`, `2026`) and single letters
    (`f`, `k`) are analysed terms but say nothing about a file (fixtures `logs/app.log`, `src/tool.py`)."""
    return len(term) >= 2 and any(unicodedata.category(ch)[0] == "L" for ch in term)


def chunk_tf(path: str, data: bytes) -> collections.Counter:
    """Part 2 (CAP-27 departure 4): a term's count over the file's chunks, as the lexical section counts it."""
    tf: collections.Counter = collections.Counter()
    for _start, _end, content, *_rest in core.file_chunks(path, data.decode("utf-8")):
        tf.update(t for t in core.tokenize(content) if term_kept(t))
    return tf


def terms_of(path: str, data: bytes, statistics: Statistics) -> list[str]:
    tf = chunk_tf(path, data)
    scored = [(-(count * statistics.idf(term)), term.encode("utf-8"), term) for term, count in tf.items()]
    scored.sort()
    return [term for _, _, term in scored[:TERMS_CAP]]


# ----------------------------------------------------------------------------------------------- record ---

def record(path: str, data: bytes, *, root_id: str = "r-legacy", modified_ms=None, same_as: int = 0,
           statistics: Statistics | None = None) -> dict:
    decided = decide(path, data)
    title, headings = title_and_headings(path, decided)
    dates, ambiguous, spans = dates_and_spans(decided["text"])
    return {
        "root_id": root_id,
        "path": path,
        "kind": decided["kind"],
        "bytes": len(data),
        "lines": len(core.line_starts(data)) - 1,
        "scripts": scripts_of(decided["text"]),
        "title": title,
        "headings": headings,
        "terms": terms_of(path, data, statistics) if statistics is not None else [],
        "dates": dates_field(dates, ambiguous),
        "numbers": numbers_of(decided["text"], spans),
        "table": decided["table"],
        "modified_ms": modified_ms,
        "content_hash": hashlib.sha256(data).hexdigest(),
        "same_as": same_as,
    }


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def walk(folder: Path) -> dict[str, bytes]:
    out = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(folder).as_posix()
        if any(part.startswith(".") for part in relative.split("/")):
            continue
        out[relative] = path.read_bytes()
    return dict(sorted(out.items(), key=lambda kv: kv[0].encode("utf-8")))


def folder_records(folder: Path, statistics: Statistics | None = None) -> list[dict]:
    files = walk(folder)
    hashes = collections.Counter(hashlib.sha256(b).hexdigest() for b in files.values())
    out = []
    for relative, data in files.items():
        stat = os.stat(folder / relative)
        digest = hashlib.sha256(data).hexdigest()
        out.append(record(relative, data, modified_ms=stat.st_mtime_ns // 1_000_000,
                          same_as=hashes[digest] - 1, statistics=statistics))
    return out


def statistics_of(files: dict[str, bytes], keep=None) -> Statistics:
    """Chunk statistics from the reference chunker (`core.file_chunks`) and analyser over `files`."""
    chunks = []
    for relative, data in files.items():
        if keep is not None and not keep(relative):
            continue
        text = data.decode("utf-8")
        for _start, _end, content, *_rest in core.file_chunks(relative, text):
            chunks.append({"terms": collections.Counter(core.tokenize(content))})
    return Statistics(chunks)


# --------------------------------------------------------------------------------------------- fixtures ---

def _long_line() -> bytes:
    words = ["orchard", "ladder", "kettle", "harbour", "lantern", "meadow", "pebble", "copper"]
    out = []
    size = 0
    k = 0
    while size < 200_000:
        word = words[k % len(words)]
        out.append(word)
        size += len(word) + 1
        k += 1
    return (" ".join(out)).encode("utf-8")


FIXTURES: list[tuple[str, bytes, str]] = [
    ("notes/plain.txt", b"The gate needs oil before winter.\nAsk next door to feed the cat on Friday; the key is "
     b"under the blue pot.\nWe paid 45.00 for the new hinge.\n", "prose: sentences"),
    ("notes/week.md", "# The week\n\n## Monday\n\n- swim kit\n- library book\n\n## Tuesday\n\nPiano at 4:30, "
     "bring the green folder.\n".encode(), "markdown: headings and bullets"),
    ("data/costs.csv", b"date,who,what,amount\n2026-01-15,window cleaner,front and back,\xc2\xa318.00\n"
     b"2026-02-09,hardware shop,draught strip,12.50\n2026-04-02,plumber,tap washer,45.00 GBP\n",
     "table: CSV with a header, dates and amounts"),
    ("data/quoted.csv", b'id,note,count\n1,"two lines,\nwith a comma",3\n2,"said ""hello""",4\n3,plain,5\n',
     "edge: CSV with a quoted newline and doubled quotes (4 records over 5 lines)"),
    ("data/plugs.json", b'{\n  "plugs": [\n    {"name": "hall lamp", "on": "17:30"}\n  ],\n  "updated": '
     b'"2026-03-14"\n}\n', "structured: JSON object"),
    ("data/events.jsonl", b'{"at": "2026-03-14T08:00:00", "event": "open"}\n{"at": "2026-03-14T18:00:00", '
     b'"event": "close"}\n{"at": "2026-03-15T08:00:00", "event": "open"}\n', "edge: JSON lines"),
    ("config/site.yaml", b"# site settings\nserver:\n  host: 0.0.0.0\n  port: 8086\nowner: volunteers\n",
     "structured: YAML (by extension)"),
    ("site/map.xml", b'<?xml version="1.0"?>\n<urlset>\n  <url><loc>https://example.invalid/</loc></url>\n'
     b'  <note>kept by hand</note>\n</urlset>\n', "structured: XML"),
    ("logs/app.log", b"2026-06-17 03:12:44 INFO started\n2026-06-17 03:12:45 WARN slow disk\n"
     b"2026-06-17 03:13:00 ERROR backup failed\n", "log: timestamps and levels"),
    ("logs/trace.txt", b"2026-06-17 03:12:44 INFO request /loans\n2026-06-17 03:12:45 ERROR request failed\n"
     b"Traceback (most recent call last):\n  File \"app.py\", line 12, in handle\n    loans = load()\n"
     b"ValueError: no loans file\n2026-06-17 03:12:46 INFO request /tools\n2026-06-17 03:12:47 ERROR crash\n"
     b"java.lang.IllegalStateException: closed\n\tat Store.read(Store.java:40)\n\tat Main.main(Main.java:9)\n"
     b"2026-06-17 03:12:48 INFO request /join\n", "edge: a log with stack traces (Python and Java), .txt"),
    ("src/tool.py", b'"""Loans."""\nimport json\n\n\ndef load(path):\n    with open(path) as f:\n'
     b"        return json.load(f)\n", "source: Python"),
    ("lists/shop.txt", b"oat milk\nlemons\nspinach\nwashing-up liquid\ncrackers\n", "list: one item per line"),
    ("notes/orders.md", b"# Orders\n\n| Date | Order | Status |\n| --- | --- | --- |\n"
     b"| 2026-07-03 | 48213-K | delivered |\n| 2026-08-19 | 55102-B | returned |\n",
     "edge: a Markdown file that is mostly a table"),
    ("notes/mixed.txt", "Pongal list for Valli Paati\n\u0baa\u0b9a\u0bcd\u0b9a\u0bb0\u0bbf\u0b9a\u0bbf "
     "\u0b92\u0bb0\u0bc1 \u0b95\u0bcb\u0baa\u0bcd\u0baa\u0bc8\nrice, one cup\n\u0bb5\u0bc6\u0bb2\u0bcd\u0bb2\u0bae\u0bcd"
     " \u0b85\u0bb0\u0bc8 \u0b95\u0bcb\u0baa\u0bcd\u0baa\u0bc8\njaggery, half a cup\n".encode(),
     "edge: mixed Tamil and Latin"),
    ("empty.txt", b"", "edge: an empty file"),
    ("long/line.txt", _long_line(), "edge: one very long line (200,000 bytes, no line break)"),
    ("misc/rule.txt", b"+----+----+\n|    |    |\n+----+----+\n=====\n", "other-text: no letters"),
    ("notes/dates.txt", b"Booked on 2026-03-14, paid 14 Mar 2026, confirmed March 14, 2026.\n"
     b"Also 2026/03/15 and 1st April 2026.\nNot dates: 2026-02-30, 31 Feb 2026, 14 March, version 2.3.1.\n"
     b"Ambiguous: 03/04/26, 4.5.2026 and 12-11-2026.\n", "edge: every date shape, invalid dates, ambiguous dates"),
    ("notes/windows.txt", b"\xef\xbb\xbfLine one with a BOM\r\nLine two\r\nLine three\r\n",
     "edge: a BOM and CRLF line ends"),
    ("README", b"Harrowdean Tool Share\n\nA lending library for tools, run by volunteers.\n",
     "prose: no extension"),
]


def fixture_records() -> list[dict]:
    files = {path: data for path, data, _ in FIXTURES}
    statistics = statistics_of(files)
    hashes = collections.Counter(hashlib.sha256(b).hexdigest() for b in files.values())
    out = []
    for path, data, what in FIXTURES:
        rec = record(path, data, modified_ms=None, same_as=hashes[hashlib.sha256(data).hexdigest()] - 1,
                     statistics=statistics)
        out.append({"fixture": what, "rule": decide(path, data)["rule"], "record": rec})
    return out


# ------------------------------------------------------------------------------------------------ sizes ---

def varint_len(n: int) -> int:
    k = 1
    while n >= 0x80:
        n >>= 7
        k += 1
    return k


def stored_field_bytes(rec: dict) -> dict[str, int]:
    """The proposed stored record (`HYBPRF01`, note section 6): only the fields that depend on the file alone and
    are not already in the generation. `bytes`, `lines`, `content_hash` come from the source section; `terms` and
    `same_as` depend on the request's scope and are computed on request; `modified_ms` is 8 bytes here (the state
    section has it too, but no reader opens that section)."""
    sizes = {
        "kind": 1,
        "bytes": 0,
        "lines": 0,
        "scripts": 1 + 2 * len(rec["scripts"]),
        "title": 0 if rec["title"] is None else varint_len(len(rec["title"].encode())) + len(rec["title"].encode()),
        "headings": 1 + sum(varint_len(len(h.encode())) + len(h.encode()) for h in rec["headings"]),
        "terms": 0,
        "dates": varint_len(rec["dates"]["count"]) + (8 if rec["dates"]["count"] else 0)
        + varint_len(rec["dates"]["ambiguous_dates"]),
        "numbers": varint_len(rec["numbers"]["plain"]) + varint_len(rec["numbers"]["amounts"]),
        "table": 1 + (0 if rec["table"] is None else 1 + varint_len(rec["table"]["columns"])
                      + varint_len(rec["table"]["rows"])),
        "modified_ms": 8,
        "content_hash": 0,
        "same_as": 0,
        "record offset": 4,
    }
    if rec["title"] is None:
        sizes["title"] = 1
    return sizes


def json_field_bytes(rec: dict) -> dict[str, int]:
    return {key: len(canonical(key).encode()) + 1 + len(canonical(value).encode()) + 1 for key, value in rec.items()}


# ---------------------------------------------------------------------------------------------- commands ---

def cmd_judged(folder: Path, labels_path: Path) -> int:
    labels = json.loads(labels_path.read_text(encoding="utf-8"))["labels"]
    files = walk(folder)
    assert set(files) == set(labels), "the folder is not the labelled one"
    agree = 0
    by_kind: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0])
    rules = collections.Counter()
    disagreements = []
    mixed = []
    for path, data in files.items():
        decided = decide(path, data)
        want = labels[path]["kind"]
        rules[decided["rule"]] += 1
        by_kind[want][1] += 1
        if decided["kind"] == want:
            agree += 1
            by_kind[want][0] += 1
        else:
            disagreements.append((path, want, decided["kind"], decided["rule"], labels[path]["reason"]))
        claims = line_claims(path, data, decided)
        total = sum(claims.values())
        over = sorted(k for k, v in claims.items() if v * 3 > total)
        if len(over) >= 2:
            mixed.append((path, decided["kind"], claims, total))
    n = len(files)
    print(f"judged folder: {n} files; kind agreement with the generator's labels: {agree} of {n} "
          f"({100 * agree / n:.1f} %)")
    print("by the generator's kind (agree / files):")
    for kind in KINDS:
        if kind in by_kind:
            a, t = by_kind[kind]
            print(f"  {kind:<11} {a:>4} / {t:<4}")
    print("rule that decided (files):")
    for rule, count in sorted(rules.items()):
        print(f"  {rule:<26} {count}")
    print(f"disagreements ({len(disagreements)}): path | generator | decision list | rule | generator's reason")
    for row in disagreements:
        print("  " + " | ".join(row))
    pairs = collections.Counter(
        "+".join(sorted(k for k, v in claims.items() if v * 3 > total)) for _, _, claims, total in mixed)
    print(f"files where two kinds each claim more than a third of the counted lines ({len(mixed)}; by kinds: "
          + ", ".join(f"{k} {v}" for k, v in sorted(pairs.items())) + "):")
    for path, kind, claims, total in mixed:
        shares = ", ".join(f"{k} {v}/{total}" for k, v in sorted(claims.items(), key=lambda kv: (-kv[1], kv[0])))
        print(f"  {path} (decided {kind}): {shares}")
    return 0


def cmd_fixtures() -> int:
    for item in fixture_records():
        print(canonical(item))
    return 0


def cmd_records(folder: Path, with_terms: bool) -> int:
    files = walk(folder)
    statistics = statistics_of(files) if with_terms else None
    for rec in folder_records(folder, statistics):
        print(canonical(rec))
    return 0


def index_bytes(index_dir: Path) -> int:
    return sum(p.stat().st_size for p in index_dir.iterdir() if p.is_file())


def cmd_sizes(folder: Path, index_dir: Path) -> int:
    files = walk(folder)
    statistics = statistics_of(files)
    records = folder_records(folder, statistics)
    n = len(records)
    json_totals: collections.Counter = collections.Counter()
    stored_totals: collections.Counter = collections.Counter()
    for rec in records:
        json_totals.update(json_field_bytes(rec))
        stored_totals.update(stored_field_bytes(rec))
    record_json = sum(len(canonical(r).encode()) for r in records)
    section = 32 + sum(stored_totals.values())
    total_index = index_bytes(index_dir)
    kinds = collections.Counter(r["kind"] for r in records)
    print(f"folder {folder.name}: {n} files, {sum(len(b) for b in files.values())} bytes; kinds: "
          + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())))
    print(f"index directory {index_dir.name}: {total_index} bytes (every file of the one generation)")
    print("field          JSON B/file  stored B/file  (means over the files; stored: the proposed section)")
    for key in list(records[0].keys()) + ["record offset"]:
        print(f"  {key:<13} {json_totals.get(key, 0) / n:>10.1f}  {stored_totals.get(key, 0) / n:>12.1f}")
    print(f"record as JSON: {record_json / n:.1f} B/file mean, {record_json} B in all")
    print(f"stored section: {section} B ({section / n:.1f} B/file) = {100 * section / total_index:.2f} % "
          f"of the index's {total_index} B")
    no_headings = section - stored_totals["headings"] + n
    print(f"  without headings (1 B/file kept for the count): {no_headings} B = "
          f"{100 * no_headings / total_index:.2f} %")
    return 0


def cmd_terms_scope(folder: Path, hidden: str) -> int:
    files = walk(folder)
    everything = statistics_of(files)
    visible = statistics_of(files, keep=lambda p: not p.startswith(hidden))
    differ = []
    shown = 0
    for relative, data in files.items():
        if relative.startswith(hidden):
            continue
        a = terms_of(relative, data, everything)
        b = terms_of(relative, data, visible)
        if a != b:
            differ.append(relative)
            if shown < 4:
                print(f"{relative}\n  index-wide statistics: {a}\n  visible scope only:    {b}")
                shown += 1
    total = sum(1 for p in files if not p.startswith(hidden))
    print(f"hidden: the {sum(1 for p in files if p.startswith(hidden))} files under {hidden!r} "
          f"({everything.count - visible.count} of {everything.count} chunks)")
    print(f"visible files whose 12 terms differ between index-wide and visible-scope statistics: "
          f"{len(differ)} of {total}")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["judged"] and len(argv) == 3:
        return cmd_judged(Path(argv[1]), Path(argv[2]))
    if argv == ["fixtures"]:
        return cmd_fixtures()
    if argv[:1] == ["records"] and len(argv) in (2, 3):
        return cmd_records(Path(argv[1]), argv[2:] == ["--terms"])
    if argv[:1] == ["sizes"] and len(argv) == 3:
        return cmd_sizes(Path(argv[1]), Path(argv[2]))
    if argv[:1] == ["terms-scope"] and len(argv) == 3:
        return cmd_terms_scope(Path(argv[1]), argv[2])
    print(__doc__.split("Commands")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
