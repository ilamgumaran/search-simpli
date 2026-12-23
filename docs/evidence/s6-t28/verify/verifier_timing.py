#!/usr/bin/env python3
"""Verifier's own build/update/open timing for S6-T28 (not the timing rule's run).

vtime.py MAIN HEAD WORK ROUNDS FOLDER...

Per folder: ROUNDS full builds of each binary, order ABBA-alternating (main,head / head,main / ...),
each into a fresh --out dir; then ROUNDS one-file updates on each binary's own copy (a line appended to
one file, chosen as the middle file, not the first); then ROUNDS opens+one query. Every run is timed by
the awake clock (CLOCK_UPTIME_RAW), the continuous clock (CLOCK_MONOTONIC, runs through sleep) and the
wall clock (time.time). A run is dropped if continuous - awake > 50 ms or wall - awake > 50 ms.
"""
import os, statistics, subprocess, sys, time, re
from pathlib import Path

AW, CONT = time.CLOCK_UPTIME_RAW, time.CLOCK_MONOTONIC


def timed(cmd):
    w0 = time.time(); c0 = time.clock_gettime_ns(CONT); a0 = time.clock_gettime_ns(AW)
    subprocess.run(cmd, check=True, capture_output=True)
    a1 = time.clock_gettime_ns(AW); c1 = time.clock_gettime_ns(CONT); w1 = time.time()
    awake = (a1 - a0) / 1e6
    bad = ((c1 - c0) / 1e6 - awake > 50) or ((w1 - w0) * 1e3 - awake > 50)
    return awake, bad


def main(a):
    bins = {"main": a[0], "head": a[1]}
    work = Path(a[2]); rounds = int(a[3]); folders = [Path(x) for x in a[4:]]
    work.mkdir()
    for f in folders:
        n = f.name
        print(f"{n}: start {time.strftime('%H:%M:%S')} load {os.getloadavg()[0]:.2f}", flush=True)
        kept = {}; thrown = {}
        def rec(kind, b, ms, bad):
            if bad:
                thrown[(kind, b)] = thrown.get((kind, b), 0) + 1
            else:
                kept.setdefault((kind, b), []).append(ms)
        order = lambda k: ["main", "head"] if k % 2 == 0 else ["head", "main"]
        for k in range(rounds):
            for b in order(k):
                rec("build", b, *timed([bins[b], "index", str(f), "--out", str(work / f"{b}-{n}-b{k}"), "--filename-index"]))
        files = sorted(p for p in f.rglob("*") if p.is_file() and not p.name.startswith("."))
        mid = files[len(files) // 2].relative_to(f)
        cp = {}
        for b in bins:
            c = work / f"{b}-{n}-copy"
            subprocess.run(["cp", "-c", "-R", str(f), str(c)], check=True)
            ix = work / f"{b}-{n}-upd"
            subprocess.run([bins[b], "index", str(c), "--out", str(ix), "--filename-index"], check=True, capture_output=True)
            cp[b] = (c / mid, ix, c)
        for k in range(rounds):
            for b in order(k):
                p, ix, c = cp[b]
                with p.open("ab") as h:
                    h.write(f"verifier edit {k}\n".encode())
                rec("update", b, *timed([bins[b], "index", str(c), "--out", str(ix), "--filename-index", "--update", "--keep-generations", "2"]))
        for k in range(rounds):
            for b in order(k):
                rec("open", b, *timed([bins[b], "query", str(work / f"{b}-{n}-b0"), "garden", "--json"]))
        print(f"{n}: end {time.strftime('%H:%M:%S')} load {os.getloadavg()[0]:.2f}")
        for kind in ("build", "update", "open"):
            med = {}
            for b in bins:
                t = sorted(kept.get((kind, b), []))
                med[b] = statistics.median(t)
                print(f"  {n:<11} {kind:<6} {b:<4} n={len(t)} thrown={thrown.get((kind,b),0)} least={t[0]:.1f} median={med[b]:.1f} most={t[-1]:.1f} spread={100*(t[-1]-t[0])/t[0]:.1f}%  runs={[round(x,1) for x in kept[(kind,b)]]}")
            print(f"  {n:<11} {kind:<6} head vs main on medians: {100*(med['head']-med['main'])/med['main']:+.1f} %", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
