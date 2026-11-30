"""S6-T26 verifier, second pass (rework 1), finding 2: a `warning:` line that
cannot be written never changes the exit code.

    python3 -I probe_stderr2.py <rework searchd> <7dc1621 searchd> <main searchd> <parity work dir> <new scratch dir>

<parity work dir> is probe_parity.py's (its F and ixF, ixF built with
--filename-index). <new scratch dir> must not exist; a copy of F with a binary
file is made there (`search`'s "files not searched" line).

Every CLI form (query, evidence, search, search --evidence, each with and
without --json), every field, six queries (none, one, several warnings, a term
longer than the 1,024-byte stderr buffer, a term longer than a 64 KiB pipe,
1,500 warnings), four stderr forms (a pipe that is read, a file, closed with
2>&-, a pipe whose reader has gone), three binaries. Prints a summary; every
difference is listed.
"""
import itertools
import os
import shutil
import subprocess
import sys
from pathlib import Path

REWORK, FIRST, MAIN = sys.argv[1:4]
P, T = Path(sys.argv[4]), Path(sys.argv[5])
T.mkdir()
G = T / "G"
shutil.copytree(P / "F", G)
(G / "blob.bin").write_bytes(b"\x00\x01\x02binary")

MANY = " ".join("zz" + "".join(t) for t in itertools.islice(itertools.product("bcdfghjklmnp", repeat=3), 1500))
QUERIES = {
    "none": "trip dinosaur",
    "one+": "tomato qqzzxx",
    "several": "tomato qqzzxx dinosuar kkwwvv",
    "term 5,000": "q" * 5000 + " tomato",
    "term 70,000": "q" * 70000 + " tomato",
    "1,500 warnings": MANY,
}
FORMS = (("query",), ("query", "--json"), ("evidence",), ("evidence", "--json"),
         ("search",), ("search", "--json"), ("search", "--evidence"), ("search", "--evidence", "--json"))
MODES = ("pipe", "file", "closed", "no reader")
BINARIES = {"rework": REWORK, "7dc1621": FIRST, "main": MAIN}


def run(argv, mode):
    if mode == "pipe":
        d = subprocess.run(argv, capture_output=True, timeout=600)
        return d.returncode, d.stdout, d.stderr
    if mode == "file":
        path = T / "stderr-file"
        with open(path, "wb") as f:
            d = subprocess.run(argv, stdout=subprocess.PIPE, stderr=f, timeout=600)
        return d.returncode, d.stdout, path.read_bytes()
    if mode == "closed":
        d = subprocess.run(["/bin/sh", "-c", 'exec "$0" "$@" 2>&-', *argv], stdout=subprocess.PIPE, timeout=600)
        return d.returncode, d.stdout, None
    r, w = os.pipe()
    os.close(r)
    try:
        d = subprocess.run(argv, stdout=subprocess.PIPE, stderr=w, timeout=600)
    finally:
        os.close(w)
    return d.returncode, d.stdout, None


def strip_warnings(err: bytes) -> bytes:
    return b"".join(l for l in err.splitlines(keepends=True) if not l.startswith(b"warning: "))


counts, problems = {}, []


def check(name, ok, detail):
    c = counts.setdefault(name, [0, 0])
    c[0] += 1
    if not ok:
        c[1] += 1
        problems.append(f"{name}: {detail}")


exits = {}
for target_name in ("F", "G"):
    for form in FORMS:
        if target_name == "G" and form[0] != "search":
            continue
        where = (P / "ixF") if form[0] != "search" else (P / "F" if target_name == "F" else G)
        for field in ("content", "both", "filename"):
            for qname, q in QUERIES.items():
                case = f"{target_name} {' '.join(form)} {field} [{qname}]"
                argv = [form[0], str(where), q, *form[1:], "--search-field", field, "--top-k", "5"]
                got = {(b, m): run([path, *argv], m) for b, path in BINARIES.items() for m in MODES}
                json = "--json" in form
                for m in MODES:
                    exits.setdefault((target_name, json, m, qname), set()).add(got[("rework", m)][0])
                # Rework: exit and stdout the same whatever stderr is; for G's search the
                # "files not searched" line still exits 1 when stderr cannot be written.
                for m in ("file", "closed", "no reader"):
                    want_code = got[("rework", "pipe")][0]
                    if target_name == "G" and m in ("closed", "no reader"):
                        want_code = got[("main", m)][0]
                    check(f"rework {m}: exit as stderr read" + (" (G: as main)" if target_name == "G" else ""),
                          got[("rework", m)][0] == want_code, f"{case}: {got[('rework', m)][0]} vs {want_code}")
                    check(f"rework {m}: stdout == stderr read", got[("rework", m)][1] == got[("rework", "pipe")][1], case)
                # Rework against main, every stderr form: exit and stdout (json: main has no warnings, so stdout is compared by the parity probe).
                for m in MODES:
                    check(f"rework vs main, {m}: exit", got[("rework", m)][0] == got[("main", m)][0],
                          f"{case}: {got[('rework', m)][0]} vs {got[('main', m)][0]}")
                    if not json:
                        check(f"rework vs main, {m}: stdout", got[("rework", m)][1] == got[("main", m)][1], case)
                # stderr read: rework's == 7dc1621's byte for byte (order unchanged); minus the warning lines == main's.
                for m in ("pipe", "file"):
                    check(f"rework vs 7dc1621, stderr {m}: stderr bytes", got[("rework", m)][2] == got[("7dc1621", m)][2], case)
                    check(f"rework vs main, stderr {m}: stderr minus warning lines",
                          strip_warnings(got[("rework", m)][2]) == got[("main", m)][2], case)
                    if not json:
                        n = got[("rework", m)][2].count(b"\nwarning: ") + got[("rework", m)][2].startswith(b"warning: ")
                        check(f"rework, stderr {m}: has warning lines when the query has warnings (text forms)",
                              (n > 0) == (qname != "none"), f"{case}: {n} lines")
                # --json: nothing changed from 7dc1621, every stderr form.
                if json:
                    for m in MODES:
                        check(f"--json rework vs 7dc1621, {m}: exit, stdout, stderr", got[("rework", m)] == got[("7dc1621", m)], case)
                # 7dc1621, text forms, stderr unwritable: the first pass's finding 2 (shown, not a check of the rework).
                if not json and qname != "none":
                    for m in ("closed", "no reader"):
                        key = f"7dc1621 text form, warned, {m}: exit differs from main (finding 2 as found)"
                        c = counts.setdefault(key, [0, 0])
                        c[0] += 1
                        if got[("7dc1621", m)][0] != got[("main", m)][0]:
                            c[1] += 1

print("binaries: rework, 7dc1621, main; forms", len(FORMS), "x fields 3 x queries", len(QUERIES), "x stderr forms", len(MODES))
print()
for name in sorted(counts):
    total, bad = counts[name]
    if name.startswith("7dc1621"):
        print(f"{total:6d}  {name}: {bad} of {total}")
    else:
        print(f"{total:6d}  {name}: {'0 differences' if bad == 0 else str(bad) + ' DIFFER'}")
print()
print("rework exit codes by (folder, --json, stderr form, query):")
for key in sorted(exits):
    print("  ", key, sorted(exits[key]))
print()
print("problems:", len(problems))
for p in problems:
    print("  ", p[:300])
