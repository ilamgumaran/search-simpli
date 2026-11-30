"""S6-T25 verifier, second pass (the split head, 8ca9219): verify/probe_s1.py with
rework 1's rendering of the path (C0, DEL, C1, the listed bidirectional and
invisible characters, and every byte not part of valid UTF-8 as '?'), and more
paths of those classes. The rest is the first pass's probe unchanged.

S6-T25 verifier, S1: every searchd command that takes a path, every failure
the verifier could produce, run as real processes by `main`'s (537db1c) and the
head's searchd, each in a fresh copy of the same fixture.

usage: python3 -I probe_s1.py <main searchd> <head searchd> <scratch dir> [<head debug searchd>]

For each case: exit code and stdout must equal main's; the head's stderr is
printed, checked for one line, for the path as typed (control bytes as '?'),
and for any absolute path the caller did not type. Paths in the output are
written relative to the case folder; the scratch folder is written <scratch>.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

MAIN, HEAD, SCRATCH = sys.argv[1], sys.argv[2], Path(sys.argv[3])
HEAD_DBG = sys.argv[4] if len(sys.argv) > 4 else None
BASE = SCRATCH / "s1"

PAYLOAD = ('{"format_version":1,"generation":5,"analyzer_id":"ascii-alnum-v1",'
           '"embedding_model_id":"none","documents":[{"id":"one","path":"a.md","start_line":1,'
           '"end_line":1,"text":"alpha beta","vector":[]}]}')


def chmod_tree_writable(top: Path) -> None:
    for dirpath, dirnames, filenames in os.walk(top):
        for name in dirnames + filenames:
            p = Path(dirpath) / name
            if not p.is_symlink():
                os.chmod(p, 0o755)


def unlock(top: Path) -> None:
    if not top.exists():
        return
    os.chmod(top, 0o755)
    # walk needs readable directories: open them top-down
    stack = [top]
    while stack:
        d = stack.pop()
        try:
            os.chmod(d, 0o755)
        except OSError:
            pass
        try:
            for e in os.scandir(d):
                if e.is_symlink():
                    continue
                os.chmod(e.path, 0o755)
                if e.is_dir():
                    stack.append(Path(e.path))
        except OSError:
            pass


def fixture(case_dir: Path, builder: str) -> None:
    case_dir.mkdir(parents=True)
    d = case_dir / "docs"
    d.mkdir()
    (d / "a.md").write_text("# Alpha\nalpha beta gamma\n", encoding="utf-8")
    (d / "b.txt").write_text("beta text\n", encoding="utf-8")
    subprocess.run([builder, "index", "docs", "--out", "idx"], cwd=case_dir, capture_output=True, check=True)
    (case_dir / "empty").mkdir()
    (case_dir / "file.txt").write_text("x\n", encoding="utf-8")
    (case_dir / "changes.json").write_text(json.dumps(
        {"changes": [{"op": "remove", "root_id": "r-legacy", "path": "a.md"}]}), encoding="utf-8")
    (case_dir / "payload.json").write_text(PAYLOAD, encoding="utf-8")


# setup(case_dir) prepares the special paths a case uses
def s_none(c): pass
def s_locked_dir(name, src="idx"):
    def f(c):
        shutil.copytree(c / src, c / name)
        os.chmod(c / name, 0)
    return f
def s_index_file_locked(fname):
    def f(c):
        shutil.copytree(c / "idx", c / "ix")
        os.chmod(c / "ix" / fname, 0)
    return f
def s_index_missing_section(c):
    shutil.copytree(c / "idx", c / "ix")
    for p in (c / "ix").glob("lexical-*"):
        p.unlink()
def s_bad_manifest(c):
    shutil.copytree(c / "idx", c / "ix")
    (c / "ix" / "MANIFEST").write_bytes(b"not a manifest at all, just bytes\n")
def s_folder_deep_locked(c):
    shutil.copytree(c / "docs", c / "tree")
    (c / "tree" / "deep").mkdir()
    (c / "tree" / "deep" / "c.md").write_text("beta\n")
    os.chmod(c / "tree" / "deep", 0)
def s_folder_file_locked(c):
    shutil.copytree(c / "docs", c / "tree")
    os.chmod(c / "tree" / "b.txt", 0)
def s_ro(name, inner=None):
    def f(c):
        (c / name).mkdir()
        os.chmod(c / name, 0o555)
    return f
def s_ro_index(c):
    shutil.copytree(c / "idx", c / "roi")
    os.chmod(c / "roi", 0o555)
def s_locked_file(name, src):
    def f(c):
        shutil.copy(c / src, c / name)
        os.chmod(c / name, 0)
    return f
def s_symlinks(c):
    os.symlink("nowhere", c / "dangling")
    os.symlink("loop2", c / "loop1")
    os.symlink("loop1", c / "loop2")
    os.symlink("idx", c / "goodlink")
    os.symlink("docs", c / "docslink")
def s_spaces_ok(c):
    shutil.copytree(c / "idx", c / "my idx")
    shutil.copytree(c / "docs", c / "my docs")
def s_long_nested(c):
    p = c
    for i in range(6):
        p = p / ("d" * 200)
    p.mkdir(parents=True)


LONG_COMPONENT = "n" * 300
LONG_NESTED_MISSING = "/".join(["d" * 200] * 6) + "/missing"
WEIRD = {
    "space": "no such dir",
    "quote": "it's \"here\"",
    "newline": "a\nb",
    "esc": "\x1b[31mred\x1b[0m",
    "c1-csi": "\u009b31mcsi",
    "bidi": "abc‮dcba",
    "nonascii": "தமிழ்-索引-é",
    "badutf8": b"\xff\xfe".decode("utf-8", "surrogateescape"),
    "c1-nel": "a\u0085b",
    "zwsp": "a\u200bb",
    "lrm-rlm": "a\u200e\u200fb",
    "alm": "a\u061cb",
    "line-sep": "a\u2028b",
    "isolates": "a\u2066\u2069b",
    "word-joiner": "a\u2060b",
    "bom": "\ufeffab",
    "cut-sequence": b"a\xe0\xaeb".decode("utf-8", "surrogateescape"),
    "overlong": b"a\xc0\xafb".decode("utf-8", "surrogateescape"),
    "surrogate": b"a\xed\xa0\x80b".decode("utf-8", "surrogateescape"),
    "tamil-ok": "\u0ba4\u0bae\u0bbf\u0bb4\u0bcd",
    "soft-hyphen-unlisted": "a\u00adb",
    "tag-char-unlisted": "a\U000e0041b",
    "long-component": LONG_COMPONENT,
    "long-nested": LONG_NESTED_MISSING,
    "dotdot": "./docs/../missing",
    "empty": "",
}

INDEX_CMDS = {
    "query": lambda i: ["query", i, "beta"],
    "query-json": lambda i: ["query", i, "beta", "--json"],
    "query-both": lambda i: ["query", i, "beta", "--search-field", "both"],
    "query-filename": lambda i: ["query", i, "beta", "--search-field", "filename"],
    "evidence": lambda i: ["evidence", i, "beta"],
    "find": lambda i: ["find", i, "beta"],
    "scan": lambda i: ["scan", i, "beta"],
    "outline": lambda i: ["outline", i, "r-legacy", "a.md"],
    "read-span": lambda i: ["read-span", i, "r-legacy", "a.md", "1", "1"],
    "list-files": lambda i: ["list-files", i],
    "roots": lambda i: ["roots", i],
    "serve": lambda i: ["serve", i],
    "serve-http": lambda i: ["serve", i, "--http", "127.0.0.1:59173"],
    "mcp": lambda i: ["mcp", i],
}
INDEX_FAILS = [
    ("missing", "nope", s_none),
    ("missing-nested", "nope/deeper", s_none),
    ("a-file", "file.txt", s_none),
    ("under-a-file", "file.txt/x", s_none),
    ("no-manifest", "docs", s_none),
    ("empty-folder", "empty", s_none),
    ("section-missing", "ix", s_index_missing_section),
    ("no-permission", "locked", s_locked_dir("locked")),
    ("manifest-unreadable", "ix", s_index_file_locked("MANIFEST")),
    ("damaged-manifest", "ix", s_bad_manifest),
    ("dangling-symlink", "dangling", s_symlinks),
    ("symlink-loop", "loop1", s_symlinks),
    ("dev-null", "/dev/null", s_none),
    ("absolute-missing", "@ABS@/nope", s_none),
] + [("weird-" + k, v, s_none) for k, v in WEIRD.items()]
INDEX_OK = [("symlink-ok", "goodlink", s_symlinks), ("space-ok", "my idx", s_spaces_ok)]

FOLDER_CMDS = {
    "index": lambda f: ["index", f, "--out", "out"],
    "index-update": lambda f: ["index", f, "--out", "out", "--update"],
    "search": lambda f: ["search", f, "beta"],
    "scan-folder": lambda f: ["scan", "--folder", f, "beta"],
}
FOLDER_FAILS = [
    ("missing", "nope", s_none),
    ("a-file", "file.txt", s_none),
    ("no-permission", "locked", s_locked_dir("locked", "docs")),
    ("deep-unreadable", "tree", s_folder_deep_locked),
    ("dangling-symlink", "dangling", s_symlinks),
    ("symlink-loop", "loop1", s_symlinks),
    ("absolute-missing", "@ABS@/nope", s_none),
] + [("weird-" + k, v, s_none) for k, v in WEIRD.items()]
FOLDER_OK = [("file-unreadable", "tree", s_folder_file_locked), ("symlink-ok", "docslink", s_symlinks),
             ("space-ok", "my docs", s_spaces_ok)]

OTHER = [
    # (name, argv, setup)
    ("index-out-a-file", ["index", "docs", "--out", "file.txt"], s_none),
    ("index-out-under-file", ["index", "docs", "--out", "file.txt/x"], s_none),
    ("index-out-ro-parent", ["index", "docs", "--out", "ro/new"], s_ro("ro")),
    ("index-out-ro-existing", ["index", "docs", "--out", "ro"], s_ro("ro")),
    ("index-out-no-permission", ["index", "docs", "--out", "locked"], s_locked_dir("locked")),
    ("index-out-ro-index", ["index", "docs", "--out", "roi"], s_ro_index),
    ("index-update-ro-index", ["index", "docs", "--out", "roi", "--update"], s_ro_index),
    ("index-out-long", ["index", "docs", "--out", LONG_COMPONENT], s_none),
    ("index-out-newline", ["index", "docs", "--out", "file.txt/a\nb"], s_none),
    ("index-out-dev-null", ["index", "docs", "--out", "/dev/null"], s_none),
    ("apply-changes-missing", ["apply", "idx", "--changes", "nope.json"], s_none),
    ("apply-changes-folder", ["apply", "idx", "--changes", "docs"], s_none),
    ("apply-changes-unreadable", ["apply", "idx", "--changes", "c0.json"], s_locked_file("c0.json", "changes.json")),
    ("apply-changes-under-file", ["apply", "idx", "--changes", "file.txt/c.json"], s_none),
    ("apply-changes-esc", ["apply", "idx", "--changes", "\x1b]0;title\x07.json"], s_none),
    ("apply-index-a-file", ["apply", "file.txt", "--changes", "changes.json"], s_none),
    ("apply-index-ro-parent", ["apply", "ro/new", "--changes", "changes.json"], s_ro("ro")),
    ("apply-index-ro", ["apply", "roi", "--changes", "changes.json"], s_ro_index),
    ("apply-index-no-permission", ["apply", "locked", "--changes", "changes.json"], s_locked_dir("locked")),
    ("apply-index-no-manifest", ["apply", "docs", "--changes", "changes.json"], s_none),
    ("apply-index-damaged", ["apply", "ix", "--changes", "changes.json"], s_bad_manifest),
    ("import-file-missing", ["import-json", "imp", "nope.json"], s_none),
    ("import-file-folder", ["import-json", "imp", "docs"], s_none),
    ("import-file-unreadable", ["import-json", "imp", "p0.json"], s_locked_file("p0.json", "payload.json")),
    ("import-dir-a-file", ["import-json", "file.txt", "payload.json"], s_none),
    ("import-dir-ro-parent", ["import-json", "ro/new", "payload.json"], s_ro("ro")),
    ("import-dir-ro", ["import-json", "ro", "payload.json"], s_ro("ro")),
    ("import-dir-no-permission", ["import-json", "locked", "payload.json"], s_locked_dir("locked")),
    ("import-stale", ["import-json", "idx", "payload.json"], s_none),
    ("init-demo-a-file", ["init-demo", "file.txt"], s_none),
    ("init-demo-ro-parent", ["init-demo", "ro/new"], s_ro("ro")),
    ("init-demo-ro", ["init-demo", "ro"], s_ro("ro")),
    ("init-demo-stale", ["init-demo", "idx"], s_none),
    ("init-demo-newline", ["init-demo", "file.txt/x\ny"], s_none),
]


def cases():
    for cname, mk in INDEX_CMDS.items():
        for fname, path, setup in INDEX_FAILS + INDEX_OK:
            yield f"{cname}/{fname}", mk(path), setup, path
    for cname, mk in FOLDER_CMDS.items():
        for fname, path, setup in FOLDER_FAILS + FOLDER_OK:
            yield f"{cname}/{fname}", mk(path), setup, path
    for name, argv, setup in OTHER:
        yield name, argv, setup, None


def run(binary, case_dir, argv):
    argv = [a.replace("@ABS@", str(case_dir)) for a in argv]
    stdin = subprocess.DEVNULL
    try:
        p = subprocess.run([binary] + [a.encode("utf-8", "surrogateescape") for a in argv], cwd=case_dir,
                           stdin=stdin, capture_output=True, timeout=20)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        return "timeout", e.stdout or b"", e.stderr or b""


UNSAFE = [(0x80, 0x9f), (0x061c, 0x061c), (0x200b, 0x200f), (0x2028, 0x202e), (0x2060, 0x2064),
          (0x2066, 0x2069), (0xfeff, 0xfeff)]


def rendered(raw: bytes) -> bytes:
    """The path as rework 1 says it is shown, written from its text, not from cli.zig:
    each byte that is not part of valid UTF-8 is '?', a C0 control or DEL is '?',
    a listed code point is '?', everything else as typed."""
    out, i = bytearray(), 0
    while i < len(raw):
        for n in (1, 2, 3, 4):
            try:
                ch = raw[i:i + n].decode("utf-8")
            except UnicodeDecodeError:
                continue
            cp = ord(ch)
            bad = cp < 0x20 or cp == 0x7f or any(lo <= cp <= hi for lo, hi in UNSAFE)
            out += b"?" if bad else raw[i:i + n]
            i += n
            break
        else:
            out += b"?"
            i += 1
    return bytes(out)


def show(b: bytes) -> str:
    return repr(b.decode("utf-8", "backslashreplace"))[1:-1]


def main():
    if BASE.exists():
        sys.exit(f"{BASE} exists: give a fresh scratch folder (nothing is removed)")
    BASE.mkdir(parents=True)
    tally = {"cases": 0, "rc_differs": 0, "stdout_differs": 0, "multi_line": 0, "path_missing": 0,
             "raw_control": 0, "untyped_abs": 0, "changed_stderr": 0, "debug_multi_line": 0, "raw_unsafe": 0}
    n = 0
    for name, argv, setup, typed in cases():
        n += 1
        results = {}
        bins = [("main", MAIN), ("head", HEAD)] + ([("dbg", HEAD_DBG)] if HEAD_DBG else [])
        for label, binary in bins:
            c = BASE / f"{n:03d}-{label}"
            fixture(c, MAIN)
            setup(c)
            results[label] = run(binary, c, argv)
            results[label + "_dir"] = str(c)
            unlock(c)
        m, h = results["main"], results["head"]
        tally["cases"] += 1
        notes = []
        if m[0] != h[0]:
            tally["rc_differs"] += 1; notes.append("RC-DIFFERS")
        if m[1] != h[1]:
            tally["stdout_differs"] += 1; notes.append("STDOUT-DIFFERS")
        err = h[2].replace(results["head_dir"].encode(), b"<case>")
        merr = m[2].replace(results["main_dir"].encode(), b"<case>")
        if err != merr:
            tally["changed_stderr"] += 1
        if err.count(b"\n") > 1 or (err and not err.endswith(b"\n")):
            tally["multi_line"] += 1; notes.append("NOT-ONE-LINE")
        if h[0] != 0 and typed is not None:
            want = typed.replace("@ABS@", "<case>").encode("utf-8", "surrogateescape")
            want = rendered(want)
            if b"'" + want + b"'" not in err and err.startswith(b"error:") and b"BadMagic" not in err:
                tally["path_missing"] += 1; notes.append("PATH-NOT-AS-TYPED")
        if any((b < 0x20 and b not in (0x0a,)) or b == 0x7f for b in err):
            tally["raw_control"] += 1; notes.append("RAW-C0")
        line = err.decode("utf-8", "surrogateescape")
        if err.startswith(b"error:") and (any(any(lo <= ord(c) <= hi for lo, hi in UNSAFE) for c in line)
                                          or any(0xdc80 <= ord(c) <= 0xdcff for c in line)):
            tally["raw_unsafe"] += 1; notes.append("RAW-C1/BIDI/INVISIBLE/INVALID-UTF8")
        if b"<case>" in err and (typed is None or "@ABS@" not in typed):
            tally["untyped_abs"] += 1; notes.append("ABSOLUTE-PATH-NOT-TYPED")
        if any(root in err for root in (b"/private" + b"/", b"/Us" + b"ers/")):  # an absolute home or temp path
            tally["untyped_abs"] += 1; notes.append("ABSOLUTE-PATH-NOT-TYPED")
        dbg = ""
        if HEAD_DBG:
            d = results["dbg"]
            derr = d[2]
            dbg = " dbg rc=%s lines=%d" % (d[0], derr.count(b"\n"))
            if d[0] != h[0]:
                notes.append("DEBUG-RC-DIFFERS")
            if h[0] != 0 and derr.count(b"\n") > 1 and err.count(b"\n") <= 1:
                tally["debug_multi_line"] += 1; notes.append("DEBUG-NOT-ONE-LINE")
        print(f"[{n:03d}] {name}: rc main={m[0]} head={h[0]} stdout {'same' if m[1] == h[1] else 'DIFF'} "
              f"({len(h[1])} B){dbg} {' '.join(notes)}")
        if merr != err:
            print(f"      main stderr: {show(merr[:400])}")
        print(f"      head stderr: {show(err[:600])}")
    print()
    print("TALLY " + json.dumps(tally))


main()
