#!/usr/bin/env python3
"""S6-T28 verifier: can one file make a build slow? Writes each pathological file alone in its own folder, then
times `searchd index <folder> --out <new>` for main's and the head's binaries (3 runs each, the least kept), and
prints the head's record of the file (kind, lines, dates count, months, table).

    python3 -I pathological.py MAIN HEAD WORK

WORK must not exist. All content is invented.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

MB = 1 << 20


def files():
    yield "quotes.csv", b'"' * (8 * MB)
    yield "dates.txt", b"2026-01-01 " * (8 * MB // 11)
    yield "dash-digits.txt", b"1-1-" * (2 * MB)
    yield "slash-digits.txt", b"1/1/" * (2 * MB)
    yield "dot-digits.txt", b"1.1." * (2 * MB)
    yield "month-words.txt", b"March " * (8 * MB // 6)
    yield "month-day.txt", b"March 1, " * (8 * MB // 9)
    yield "day-month.txt", b"12 March " * (8 * MB // 9)
    yield "nested.json", b"[" * (8 * MB)
    yield "nested-obj.json", b'{"a":' * (MB)
    yield "nested.xml", b"<a>" * (2 * MB)
    yield "commas.txt", b"a," * (4 * MB)
    yield "short-lines.txt", b"a\n" * (4 * MB)
    yield "headings.md", b"".join(b"# h%d\n" % (i % 50) for i in range(MB))
    yield "distinct-months.txt", b"".join(b"%04d-%02d-01\n" % (y, m) for y in range(1000, 10000) for m in range(1, 13))
    yield "pipes.txt", b"|" * (8 * MB)
    yield "pipe-rows.md", b"| a | b |\n" * (MB)
    yield "cr-only.txt", b"\r" * (8 * MB)
    yield "currency.txt", b"\xc2\xa31 " * (2 * MB)
    yield "digits.txt", b"1" * (8 * MB)
    yield "spaces.txt", b" " * (8 * MB)
    yield "tamil.txt", ("அ" * (8 * MB // 3)).encode()
    yield "mixed-csv.csv", b"".join(b'"x%d","y\n%d",z\n' % (i, i) for i in range(400000))
    yield "log-stack.log", b"".join(b"2026-01-01 10:00:00 ERROR x\n\tat a.b(C.java:1)\n" for _ in range(200000))


def best(binary, folder, out, runs=3):
    times = []
    for k in range(runs):
        target = out.parent / f"{out.name}-{k}"
        t0 = time.perf_counter()
        done = subprocess.run([binary, "index", str(folder), "--out", str(target)], capture_output=True, timeout=1200)
        times.append(time.perf_counter() - t0)
        if done.returncode != 0:
            return None, done.stderr.decode()[:200]
    return min(times) * 1000, None


def main():
    main_bin, head_bin, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    work.mkdir()
    print(f"{'file':<22} {'MiB':>6} {'main ms':>9} {'head ms':>9} {'added':>8}  record")
    for name, data in files():
        folder = work / name.replace(".", "_")
        folder.mkdir()
        (folder / name).write_bytes(data)
        m, err_m = best(main_bin, folder, work / f"m-{folder.name}")
        h, err_h = best(head_bin, folder, work / f"h-{folder.name}")
        rec = subprocess.run([head_bin, "profile", str(work / f"h-{folder.name}-0"), "r-legacy", name, "--json"],
                             capture_output=True, text=True)
        try:
            p = json.loads(rec.stdout)["profile"]
            summary = {k: p[k] for k in ("kind", "lines")}
            summary.update(dates=p["dates"]["count"], months=len(p["dates"]["months"]),
                           months_more=p["dates"]["months_more"], numbers=p["numbers"], table=p["table"],
                           headings=len(p["headings"]))
        except Exception:  # noqa: BLE001
            summary = (rec.returncode, rec.stdout[:200], rec.stderr[:200])
        added = f"{(h - m):+.0f}" if m is not None and h is not None else "-"
        print(f"{name:<22} {len(data) / MB:>6.1f} {m if m is None else round(m):>9} {h if h is None else round(h):>9} "
              f"{added:>8}  {summary} {err_m or ''} {err_h or ''}", flush=True)


if __name__ == "__main__":
    main()
