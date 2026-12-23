"""`profile-v1`: what one file holds (S6-T28 Part 2, plan step H4; CAP-27; ADR 0007 sections 2 to 4).

The Python reference of `zig/src/core/profile.zig`. Both give the same record for the same bytes, byte for byte
in JSON (`terms` on the f64 footing BM25 has; CAP-27 NFR-22). The rules:

- `kind`, by the decision list K1-K15 over the file's first 65,536 bytes (`decide`);
- `bytes`, `lines` (the engine's numbering), `scripts` (a table of 69 Unicode block ranges), `title` (ruling P7),
  `headings` (ruling P5), `dates` (with `months`, ruling P6), `numbers`, `table`: the fields of the file alone
  (`fields`), stored by every build in the engine's `profile-N.hybprf`;
- `terms` and `same_as`, computed on request over the request's visible scope (`top_terms`; ruling P4);
- `modified_ms` from the walk, `content_hash` from the retained bytes.

"Whitespace" is `str.isspace()`'s set, a "letter" General_Category L*, a "number" N* (Nd, Nl, No), a "mark"
Mn or Mc (the analyser's marks); month names and the other date and number shapes are ASCII.
"""

from __future__ import annotations

import bisect
import collections
import hashlib
import heapq
import math
import re
import unicodedata
from typing import Callable, Iterable

from . import core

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
    """The last `.suffix` of the base name, lower-cased (ASCII letters only); '' when the name has none or starts
    with it."""
    name = path.rsplit("/", 1)[-1]
    dot = name.rfind(".")
    return name[dot:].translate(_ASCII_LOWER) if dot > 0 else ""


_ASCII_LOWER = {c: c + 32 for c in range(ord("A"), ord("Z") + 1)}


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
                    unit = int(hexd, 16)
                    i += 6
                    if 0xD800 <= unit <= 0xDBFF:
                        low = s[i + 2:i + 6] if s[i:i + 2] == "\\u" else ""
                        if len(low) == 4 and all(h in "0123456789abcdefABCDEF" for h in low) \
                                and 0xDC00 <= int(low, 16) <= 0xDFFF:
                            unit = 0x10000 + ((unit - 0xD800) << 10) + (int(low, 16) - 0xDC00)
                            i += 6
                        else:
                            unit = 0xFFFD
                    elif 0xDC00 <= unit <= 0xDFFF:
                        unit = 0xFFFD
                    out.append(chr(unit))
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
    s = markup_start(head)[:16].translate(_ASCII_LOWER)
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
        # Rework 2, ruling T1: the header is the first row of c fields when it
        # is not itself a separator row and the next record is one; so the
        # header is never among the separators and rows is never negative.
        first = next((k for k, r in enumerate(records) if len(r) == c), None)
        if (
            first is not None
            and not is_separator_row(records[first])
            and first + 1 < len(records)
            and is_separator_row(records[first + 1])
        ):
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


def whole_rows(text: str, table: dict) -> dict:
    """Rework 2, ruling T4: `rows` over the whole file, the table's shape (delimiter, columns, header) as the head
    gave it: the whole text's records with c fields, less the separator rows and the header. A head that is the
    whole text gives the same records."""
    name, c, header = table["delimiter"], table["columns"], table["header"]
    if name == "pipe":
        records = pipe_records([line for line in text.splitlines() if line.strip()])
    else:
        records = csv_records(text, dict(DELIMITERS)[name], True)
    rows = [r for r in records if len(r) == c]
    separator = sum(1 for r in rows if is_separator_row(r)) if name == "pipe" else 0
    return dict(table, rows=len(rows) - separator - (1 if header else 0))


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
            category = unicodedata.category(ch)
            if category[0] == "L" or category in ("Mn", "Mc"):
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
    if not (category[0] == "L" or category in ("Mn", "Mc", "Nl", "No")):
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
    shares = [{"script": name, "percent": (200 * count + total) // (2 * total)} for name, count in ranked]
    # Rework 2, ruling T7: never above 100 in all; at 101 the last listed share that was rounded up loses one.
    if sum(share["percent"] for share in shares) > 100:
        for share, (_, count) in reversed(list(zip(shares, ranked))):
            if 100 * count < share["percent"] * total:
                share["percent"] -= 1
                break
    return shares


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
_DATE_DMY = re.compile(r"(?<![0-9A-Za-z_])([0-9]{1,2})(?:st|nd|rd|th)? (" + _MONTH + r") ([0-9]{4})(?![0-9])", re.ASCII)
_DATE_MDY = re.compile(r"(?<![0-9A-Za-z_])(" + _MONTH + r") ([0-9]{1,2})(?:st|nd|rd|th)?, ([0-9]{4})(?![0-9])", re.ASCII)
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
    # Rework 2, ruling T2: a candidate is taken when it overlaps no span taken
    # before it (the dates, then the earlier separators' candidates). The
    # spans taken so far are kept sorted and apart (`blocked`), and one
    # separator's matches come in order without overlapping one another, so a
    # pointer that only moves forward finds the one span a match could
    # overlap: linear, where testing every span was quadratic (F2).
    blocked = list(spans)
    ambiguous = 0
    for pattern in _AMBIGUOUS:
        taken: list[tuple[int, int]] = []
        j = 0
        for m in pattern.finditer(text):
            a, b = int(m.group(1)), int(m.group(2))
            if not (1 <= a <= 31 and 1 <= b <= 31 and (a <= 12 or b <= 12)):
                continue
            while j < len(blocked) and blocked[j][1] <= m.start():
                j += 1
            if j < len(blocked) and blocked[j][0] < m.end():
                continue
            taken.append((m.start(), m.end()))
        spans.extend(taken)
        ambiguous += len(taken)
        blocked = list(heapq.merge(blocked, taken))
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
            or (before.endswith(" ") and before[:3] in CURRENCY_CODES and (m.start() < 5 or not _alnum(masked[m.start() - 5])))
            or (after.startswith(" ") and after[1:4] in CURRENCY_CODES
                and (m.end() + 4 >= len(masked) or not _alnum(masked[m.end() + 4])))
        )
        if amount:
            amounts += 1
        else:
            plain += 1
    return {"plain": plain, "amounts": amounts}


def _alnum(ch: str) -> bool:
    """A letter or a number (General_Category L* or N*)."""
    return unicodedata.category(ch)[0] in "LN"


def numeric_like(cell: str) -> bool:
    if _NUMBER_RUN.fullmatch(cell):
        return True
    dates, ambiguous, _ = dates_and_spans(cell)
    return bool(dates or ambiguous)


# --------------------------------------------------------------------------------------- title, headings ---

def cap(text: str, limit: int = TITLE_CAP) -> str:
    """At most `limit` code points. Rework 2, ruling T7: the cut never parts a letter from the marks (Mn, Mc) that
    follow it: while the code point just after the cut is a mark, the cut moves back one."""
    i = min(limit, len(text))
    while 0 < i < len(text) and unicodedata.category(text[i]) in ("Mn", "Mc"):
        i -= 1
    return text[:i]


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
        headings = [cap(k) for k in decided["keys"][:HEADINGS_CAP]]
    else:
        headings = []
    return title, headings



# ------------------------------------------------------------------------------------------------ terms ---

def term_kept(term: str) -> bool:
    """A term of `terms` has at least two code points and a letter: digit runs (`06`, `2026`) and single letters
    say nothing about a file."""
    return len(term) >= 2 and any(unicodedata.category(ch)[0] == "L" for ch in term)


def idf(count: int, df: int) -> float:
    """BM25's inverse document frequency, in f64 (`core._bm25_scores`)."""
    return math.log(1.0 + (count - df + 0.5) / (df + 0.5))


def top_terms(tf: dict[str, int], count: int, df: Callable[[str], int], limit: int = TERMS_CAP) -> list[str]:
    """The `limit` kept terms of highest tf x idf, ties by the term's UTF-8 bytes. `count` and `df` are the
    request's visible scope's chunk count and document frequency (ruling P4)."""
    scored = [(-(n * idf(count, df(term))), term.encode("utf-8"), term) for term, n in tf.items() if term_kept(term)]
    scored.sort()
    return [term for _, _, term in scored[:limit]]


# ------------------------------------------------------------------------------------------------ record ---

def fields(path: str, data: bytes) -> dict:
    """The fields of the file alone, as the engine stores them (`profile-N.hybprf`), in record order."""
    decided = decide(path, data)
    title, headings = title_and_headings(path, decided)
    dates, ambiguous, spans = dates_and_spans(decided["text"])
    return {
        "kind": decided["kind"],
        "bytes": len(data),
        "lines": len(core.line_starts(data)) - 1,
        "scripts": scripts_of(decided["text"]),
        "title": title,
        "headings": headings,
        "dates": dates_field(dates, ambiguous),
        "numbers": numbers_of(decided["text"], spans),
        "table": whole_rows(decided["text"], decided["table"]) if decided["table"] else None,
    }


def record(root_id: str, path: str, stored: dict, *, terms: list[str], modified_ms: int | None,
           content_hash: str | None, same_as: int) -> dict:
    """One `profile-v1` record, keys in the contract's order."""
    return {
        "root_id": root_id, "path": path, "kind": stored["kind"], "bytes": stored["bytes"],
        "lines": stored["lines"], "scripts": stored["scripts"], "title": stored["title"],
        "headings": stored["headings"], "terms": terms, "dates": stored["dates"], "numbers": stored["numbers"],
        "table": stored["table"], "modified_ms": modified_ms, "content_hash": content_hash, "same_as": same_as,
    }


def content_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------------------------------------- the folder ---

FOLDER_TERMS_CAP = 20


def folder_summary(entries: Iterable[dict], tf: dict[str, int], count: int, df: Callable[[str], int]) -> dict:
    """`folder_profile`'s counts over profiled entries, each `{"root_id", "path", "fields", "content_hash"}`,
    in (root, path) order; `tf` the scope's term counts summed over its chunks."""
    entries = list(entries)
    kinds = {kind: 0 for kind in KINDS}
    scripts: collections.Counter = collections.Counter()
    folders: collections.Counter = collections.Counter()
    dated = 0
    earliest = latest = None
    hashes: collections.Counter = collections.Counter()
    for entry in entries:
        f = entry["fields"]
        kinds[f["kind"]] += 1
        if f["scripts"]:
            scripts[f["scripts"][0]["script"]] += 1
        first = entry["path"].split("/", 1)[0] if "/" in entry["path"] else ""
        folders[(entry["root_id"], first)] += 1
        if f["dates"]["count"]:
            dated += 1
            if earliest is None or f["dates"]["earliest"] < earliest:
                earliest = f["dates"]["earliest"]
            if latest is None or f["dates"]["latest"] > latest:
                latest = f["dates"]["latest"]
        if entry["content_hash"] is not None:
            hashes[entry["content_hash"]] += 1
    copies = {h: n for h, n in hashes.items() if n > 1}
    return {
        "files": len(entries),
        "kinds": kinds,
        "scripts": [{"script": name, "files": n}
                    for name, n in sorted(scripts.items(), key=lambda kv: (-kv[1], kv[0].encode("utf-8")))],
        "folders": [{"root_id": root_id, "folder": folder, "files": n}
                    for (root_id, folder), n in sorted(folders.items(),
                                                       key=lambda kv: (kv[0][0].encode("utf-8"),
                                                                       kv[0][1].encode("utf-8")))],
        "dates": {"files": dated, "earliest": earliest, "latest": latest},
        "terms": top_terms(tf, count, df, FOLDER_TERMS_CAP),
        "copies": {"files": sum(copies.values()), "groups": len(copies)},
    }
